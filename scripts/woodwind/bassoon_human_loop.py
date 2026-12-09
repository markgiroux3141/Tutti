"""The bassoon beyond the artificial mouth (docs/woodwind/BASSOON_HUMAN_PP_HANDOFF.md): H2, the
player as a closed loop, H3, the breath as a real source, and H4's cane reed. All on the deep seam
reed on the tube (``bassoon_shell_onset.SEAM``, ``bassoon_shell_play``'s ``simulate``), here with
two hooks in the loop: the mouth pressure per step comes from a source (the player's controller,
or a vocal tract fed from the lungs through the glottis), and after each step the source sees the
pressure and the flow it made. Nothing here changes the bassoon.

H2, the player (``Player``): senses the sound's level (the radiated pressure, from the flow out of
the bore and holes, or the reed's vibration felt in the lips: the mouthpiece pressure's AC), late by
a reaction latency and smoothed over an integration time, and moves only the breath, within Fuks &
Sundberg's ranges for the note, through a muscle's bandwidth. A PI law on the level's error in dB.
Its numbers:

- latency: auditory 0.12 s (provisional: model knowledge, the voice's compensating responses to
  shifted auditory feedback start after ~100-150 ms: Burnett et al. 1998 JASA 103 for pitch,
  Bauer et al. 2006 JASA 119 for loudness; not in cache); felt (the lips') 0.04 s (provisional:
  model knowledge, perioral reflexes, ~20-50 ms).
- integration: 0.05 s (provisional: model knowledge, a reflex's level estimate; loudness's own
  integration is ~0.1-0.2 s).
- the breath's bandwidth: 5 Hz (Fuks 1998 thesis, Paper II: intense vibrato is a 10-20 cm H2O
  pressure undulation from the expiratory muscles; its rate ~5 Hz is provisional: model knowledge,
  no open bassoon vibrato rate, cache/woodwind/sources/bassoon/player/README.md "Gaps").
- the breath's range: 0.7 x Bn1's pp to Bn1's ff for the note (Fuks & Sundberg 1999 Table VIII;
  0.7: Bn2's and the crescendo's termination pressures run below Bn1's pp, Fuks 1996).
- gains: design (swept, ``--kp`` / ``--ki``).

    uv run python scripts/woodwind/bassoon_human_loop.py player --notes E2   # ~3 min a note
    uv run python scripts/woodwind/bassoon_human_loop.py tract --glottis-mm2 5   # ~70 s a note

Writes reports/woodwind/bassoon/human/h2_player.json.
"""

from __future__ import annotations
import __future__ as _future

import argparse
import inspect
import json
import math
import os
import sys
import textwrap
import time
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import bassoon_b3 as b3  # noqa: E402
import bassoon_human as hu  # noqa: E402
import bassoon_pp_probe as ppp  # noqa: E402
import bassoon_reed_dyn as rd  # noqa: E402
import bassoon_reed_to_room as r2r  # noqa: E402
import bassoon_shell_onset as so  # noqa: E402
import bassoon_shell_play as sp  # noqa: E402  (installs the shell's simulate; replaced below)

from tutti.woodwind import bassoon_reed as br  # noqa: E402
from tutti.woodwind.air import COURANT, FS_SIM, RHO, C  # noqa: E402

OUT = hu.OUT
_HOOK: dict = {"source": None}


def _patched():
    """``bassoon_reed.simulate`` with the shell's reed (as ``bassoon_shell_play``) and the source's
    hooks: the mouth pressure per step from ``_HOOK['source'].pm(i, mouth_i)``, and after the step
    ``.after(i, p0, q_reed, flow_out)`` (the first node's pressure, the reed's volume flow, the flow
    out of the bell and holes)."""
    src = textwrap.dedent(inspect.getsource(rd._ORIGINAL))
    start = "        force = -(w2 / k_r) * (dpc - pm_r * _elastic(s, s0, inv_gamma))\n"
    end = "        s_prev, s = s, s_new\n"
    pm_line = "        pm = pm_arr[i]\n"
    p0_line = "        p[0] = base + kp0 * qr\n"
    flow_line = "        elif se > 1e-13 and dq != 0:\n"
    for a in (start, end, pm_line, p0_line, flow_line):
        if src.count(a) != 1:
            raise RuntimeError(f"bassoon_reed.simulate changed: {a.strip()!r} not found once")
    i, j = src.index(start), src.index(end) + len(end)
    src = (
        src[:i]
        + "        s_new, u_swept = _DEEP['reed'].step(dpc, tg)\n"
        + "        s_prev, s = s, s_new\n"
        + src[j:]
    )
    src = src.replace(
        pm_line,
        "        _src = _HOOK['source']\n"
        "        pm = pm_arr[i] if _src is None else _src.pm(i, pm_arr[i])\n",
    )
    src = src.replace(
        p0_line,
        p0_line + "        if _src is not None:\n"
        "            _src.after(i, p[0], qr, bell_out + u.sum())\n",
    )
    # the gap's film (ShellReed.film_rows > 0): its own flow law in place of Bernoulli's at the tip
    src = src.replace(
        flow_line,
        "        elif getattr(_DEEP['reed'], 'film_rows', 0):\n"
        "            qr, dpc = _DEEP['reed'].film_flow(pm, base, kp0)\n" + flow_line,
    )
    ns = dict(vars(br))
    ns["_DEEP"] = sp._DEEP
    ns["_HOOK"] = _HOOK
    code = compile(src, "<shell simulate, hooked>", "exec", flags=_future.annotations.compiler_flag)
    exec(code, ns)  # noqa: S102 (our own source, two lines hooked)
    return ns["simulate"]


br.simulate = _patched()

# ---- H2: the player --------------------------------------------------------------------------

LATENCY_S = {"radiated": 0.12, "reed": 0.04}  # provisional (module docstring)
INTEGRATION_S = 0.05
BREATH_BW_HZ = 5.0
CTRL_EVERY = 48  # the controller's update: every 0.5 ms
E_CLIP_DB = 6.0  # the heard error's clip (design: an ear doesn't hear "how silent"; no windup)


class Player:
    """The breath from a PI law on the sensed level's error (dB), late, smoothed, band-limited and
    held within [p_lo, p_hi]. Before ``t_on_s`` the attack's breath (the tongued start) passes
    through; the controller takes over from there, bumplessly."""

    def __init__(self, target_db: float, p_lo: float, p_hi: float, t_on_s: float, sense: str,
                 kp_pa_db: float, ki_pa_dbs: float, listen_only: bool = False) -> None:  # fmt: skip
        self.target_db = target_db
        self.p_lo, self.p_hi = p_lo, p_hi
        self.i_on = int(t_on_s * FS_SIM)
        self.sense = sense
        self.kp, self.ki = kp_pa_db, ki_pa_dbs
        self.listen_only = listen_only
        self.dtc = CTRL_EVERY / FS_SIM
        self.a_pow = 1.0 / (INTEGRATION_S * FS_SIM)
        self.a_bw = 1.0 - math.exp(-2 * math.pi * BREATH_BW_HZ * self.dtc)
        self.a_hp = 1.0 - math.exp(-2 * math.pi * 20.0 * 1.0 / FS_SIM)  # the felt AC's high-pass
        self.delay: deque = deque([-200.0] * max(1, round(LATENCY_S[sense] / self.dtc)))
        self.pow = 1e-20
        self.flow_prev = 0.0
        self.p0_lp = 0.0
        self.p_act = None
        self.p_base = 0.0
        self.integ = 0.0
        self.last_ff = 0.0
        self.trace: list[tuple[float, float, float]] = []

    def pm(self, i: int, mouth: float) -> float:
        self.last_ff = mouth
        if i < self.i_on or self.listen_only:
            return mouth
        if self.p_act is None:  # the handover
            self.p_act = mouth
            self.p_base = max(mouth, self.p_lo)  # a breath start: from the floor of the range
        return self.p_act

    def after(self, i: int, p0: float, q: float, flow: float) -> None:
        if self.sense == "radiated":
            x = (flow - self.flow_prev) * FS_SIM * RHO / (4 * math.pi)
            self.flow_prev = flow
        else:
            self.p0_lp += self.a_hp * (p0 - self.p0_lp)
            x = p0 - self.p0_lp
        self.pow += self.a_pow * (x * x - self.pow)
        if i % CTRL_EVERY:
            return
        lv = 10 * math.log10(self.pow + 1e-30)
        self.delay.append(lv)
        heard = self.delay.popleft()
        pm_now = self.p_act if self.p_act is not None else self.last_ff
        self.trace.append((i / FS_SIM, lv, pm_now))
        if self.p_act is None or self.listen_only:
            return
        e = min(max(self.target_db - heard, -E_CLIP_DB), E_CLIP_DB)
        p_cmd = self.p_base + self.kp * e + self.integ
        # anti-windup: no integration that pushes further out of the range
        if not ((p_cmd >= self.p_hi and e > 0) or (p_cmd <= self.p_lo and e < 0)):
            self.integ += self.ki * e * self.dtc
        p_cmd = min(max(p_cmd, self.p_lo), self.p_hi)
        self.p_act += self.a_bw * (p_cmd - self.p_act)


# ---- H3: the breath as a real source -----------------------------------------------------------
#
# The lungs at a pressure, the glottis (a Bernoulli orifice, nearly closed), the vocal tract (a duct
# from the glottis to the reed with yielding walls). Sources (read 2026-12-08):
# - Wolfe, Almeida, Chen, George, Hanna, Smith, "The player-wind instrument interaction" (SMAC,
#   web: https://www.phys.unsw.edu.au/jw/reprints/SMACinteraction.pdf), Sec. 3.5 and Fig. 4: the
#   tract measured at the sealed lips; "a rigid cylinder, 170 mm long and closed at the glottis"
#   gives maxima near 1, 2, 3 kHz; the tissue's mass against the air's spring (~100 ml) a maximum
#   near 200 Hz, the tissue's mass on its own elasticity a minimum near 20 Hz; with the lips sealed
#   on an instrument "an acoustic maximum between about 200 and 400 Hz", peaks of "several M"
#   (MPa s m^-3) with the jaw low and the tongue neutral.
# - Chen, Smith & Wolfe 2011, JASA 129, 415-426 (web: https://www.phys.unsw.edu.au/jw/reprints/
#   SaxJASA.pdf): saxophonists' tracts while playing the standard range, peaks 0.4-10 MPa s m^-3
#   (2.5 MPa at 240 Hz, 6.0 at 1020 Hz in Fig. 4; ~8 near 200 Hz in Fig. 9), resonances 500-1100
#   Hz; "Expert wind players are reported to play with their glottis almost closed (Mukai, 1992)".
# No bassoon or oboe player's tract was found measured: the saxophonists' stands in (provisional).

TRACT_LEN_M = 0.170  # Wolfe et al. (SMAC) Sec. 3.5
TRACT_VOL_M3 = 100e-6  # Wolfe et al. (SMAC) Sec. 3.5
WALL_MAX_HZ = 200.0  # the walls' maximum (tissue mass x air spring), Wolfe et al. Fig. 4
WALL_MIN_HZ = 80.0  # the walls' minimum (tissue mass x tissue spring): Wolfe et al. Fig. 4 has it
# near 20 Hz, the tissue 100 x the air's compliance: 140 ml at 2 kPa, more than the tract holds,
# and a ~0.5 s pole with the glottis that the breath can't settle in a note. A player's tensed
# walls (provisional: model knowledge): 80 Hz, 6 x the air's, ~9 ml at 2 kPa; the 200 Hz maximum
# kept
WALL_PEAK_PA_S_M3 = 4e6  # the ~200 Hz peak's height: design, inside Chen 2011's 2.5-8 MPa s m^-3
DUCT_LOSS = 6.0  # the duct's boundary-layer loss x a smooth tube's (design: its ~1 kHz peak inside
# Chen 2011's 1-10 MPa s m^-3 for a nearly closed glottis; a real tract's walls are soft and rough)
GLOTTIS_M2 = 5e-6  # provisional: "almost closed" (Mukai 1992 via Chen 2011); 5 mm^2 is what gives
# Chen's magnitudes here (2.3 MPa s m^-3 at 204 Hz, 3.6 at 1.03 kHz at a 0.1 L/s mean flow; 15 mm^2
# matches the duct, its peaks ~1 MPa); swept 5-50 mm^2
LUNG_TRACK_HZ = 2.0  # the player holds the mouth pressure's mean on the breath's target through the
# lungs (provisional: model knowledge, the expiratory muscles' slow regulation; Fuks 1998 Paper V:
# players sense the blowing pressure itself)
LUNG_TRIM = 1.0  # the integrator's rate re LUNG_TRACK_HZ (0.5: slower to settle, -2 % overshoot)


class Tract:
    """The duct (``n`` cells, staggered pressure / volume flow, as the bore's) from the glottis
    (node n, fed from the lungs through a Bernoulli orifice, solved implicitly with its node) to the
    mouth at the reed (node 0, whose outflow is the reed's flow). Each node's wall a mass-spring-
    damper branch (the totals giving WALL_MAX_HZ / WALL_MIN_HZ with the air's compliance). The
    duct's loss a series resistance per cell. ``pm(i, target)``: the mouth pressure for step i; the
    lungs follow the target through LUNG_TRACK_HZ so the mouth's mean stays on it."""

    def __init__(self, glottis_m2: float = GLOTTIS_M2, dt: float = 1.0 / FS_SIM) -> None:
        self.dt = dt
        self.n = n = max(8, int(TRACT_LEN_M * COURANT / (C * dt)))  # dx >= c dt / COURANT
        dx = TRACT_LEN_M / n
        self.s = TRACT_VOL_M3 / TRACT_LEN_M
        vol = np.full(n + 1, self.s * dx)
        vol[0] /= 2
        vol[-1] /= 2
        self.kp = dt * RHO * C * C / vol
        self.ku = dt * self.s / (RHO * dx)
        # the duct's loss: a smooth tube's boundary layer at 1 kHz (r = sqrt(rho mu omega / 2) x
        # perimeter / S^2 per length), scaled
        r_m = math.sqrt(self.s / math.pi)
        r_bl = math.sqrt(RHO * 1.8e-5 * 2 * math.pi * 1000 / 2) * 2 * math.pi * r_m / self.s**2
        self.r_cell = DUCT_LOSS * r_bl * dx
        c_air = TRACT_VOL_M3 / (RHO * C * C)
        l_w = 1.0 / ((2 * math.pi * WALL_MAX_HZ) ** 2 * c_air)
        ct_w = 1.0 / ((2 * math.pi * WALL_MIN_HZ) ** 2 * l_w)
        r_w = math.sqrt(l_w / c_air) ** 2 / WALL_PEAK_PA_S_M3  # parallel resonance: Z_max = L/(C R)
        f = vol / vol.sum()
        self.l_w, self.ct_w, self.r_w = l_w / f, ct_w * f, r_w / f
        self.a_g = 0.5 * RHO / glottis_m2**2
        self.reset()

    def reset(self) -> None:
        n = self.n
        self.p = np.zeros(n + 1)
        self.u = np.zeros(n)  # flow from node k + 1 toward node k (toward the mouth), m^3/s
        self.uw = np.zeros(n + 1)
        self.xw = np.zeros(n + 1)
        self.p_lung = 0.0
        self.mouth_lp = 0.0
        self.q_out = 0.0
        self.ug = 0.0
        self.p_held = 0.0
        self.q_lp = 0.0
        self.trim = 0.0

    def step(self, p_lung: float, q_out: float) -> float:
        """One step: the lungs' pressure, the flow out of the mouth into the reed; returns the
        mouth's pressure (node 0)."""
        dt, p = self.dt, self.p
        # (rho dx / S) U' = dp - r_cell U, implicit in the loss
        self.u = (self.u + self.ku * (p[1:] - p[:-1])) / (1 + self.ku * self.r_cell)
        # the walls (semi-implicit): p - p_held = L u' + R u + x / Ct. The muscles hold the walls
        # against the breath's intended pressure (p_held, the target): a player doesn't puff the
        # cheeks, and the passive 20 Hz spring alone would take ~140 ml at 2 kPa (more than the
        # tract) through the glottis, an RC of ~1.7 s. The tissue's passive mechanics see the
        # rest (provisional: model knowledge; the measured impedances are small-signal)
        self.uw += dt * (p - self.p_held - self.r_w * self.uw - self.xw / self.ct_w) / self.l_w
        self.xw += dt * self.uw
        div = np.zeros_like(p)
        div[:-1] += self.u  # into node k from k + 1
        div[1:] -= self.u
        div[0] -= q_out
        div -= self.uw
        base = p + self.kp * div
        # the glottis into node n, implicit: p_n' = base_n + kp_n ug, ug from p_lung - p_n'
        d = p_lung - base[-1]
        k = self.kp[-1]
        ug = math.copysign(2 * abs(d) / (k + math.sqrt(k * k + 4 * self.a_g * abs(d))), d)
        base[-1] += k * ug
        self.ug = ug
        self.p = base
        return float(base[0])

    def pm(self, i: int, target: float) -> float:
        a = 1.0 - math.exp(-2 * math.pi * LUNG_TRACK_HZ * self.dt)
        self.mouth_lp += a * (self.p[0] - self.mouth_lp)
        b = 1.0 - math.exp(-2 * math.pi * BREATH_BW_HZ * self.dt)  # the breath's own bandwidth
        self.q_lp += b * (self.q_out - self.q_lp)
        # the lungs: the target plus the glottis's drop for the reed's mean flow (the effort the
        # flow needs), trimmed by an integrator on the mouth's error
        self.trim += a * LUNG_TRIM * (target - self.p[0])
        self.p_lung = self.a_g * self.q_lp * abs(self.q_lp) + self.trim
        self.p_held = target
        return self.step(max(target + self.p_lung, 0.0), self.q_out)

    def after(self, i: int, p0: float, q: float, flow: float) -> None:
        self.q_out = q

    def impedance(self, freqs_hz: np.ndarray, glottis_dc_m3s: float = 1e-4) -> np.ndarray:
        """The tract's input impedance at the mouth (Pa s / m^3), small signal: the glottis's
        differential resistance at the mean flow glottis_dc_m3s, the lungs a pressure source.
        A transfer-matrix chain of the same cells (lumped: series inertance and loss, shunt
        compliance and wall) as the time stepping."""
        out = []
        dx = TRACT_LEN_M / self.n
        r_g = 2 * self.a_g * glottis_dc_m3s  # d(dp)/dU of a U^2
        vol = RHO * C * C * self.dt / self.kp
        for f in np.asarray(freqs_hz, float):
            w = 2 * math.pi * f
            z = r_g  # looking from node n toward the lungs
            for k in range(self.n, -1, -1):
                y = 1j * w * vol[k] / (RHO * C * C)
                y += 1.0 / (1j * w * self.l_w[k] + self.r_w[k] + 1.0 / (1j * w * self.ct_w[k]))
                z = 1.0 / (y + 1.0 / z)
                if k > 0:
                    z = z + 1j * w * RHO * dx / self.s + self.r_cell
            out.append(z)
        return np.array(out)


# H4: the reed in wet cane at the seam's stiffness. Obataya 1999 (J Wood Sci 45:106-112, Tables 1
# and 3; doi 10.1007/BF01192326, open at jwoodscience.springeropen.com): wet cane E_L 5.82 GPa,
# tan delta_L 0.0084, density 1078 kg/m^3 (189 % moisture). The bending stiffness E t^3 kept at
# the seam's fit (E 1.671 GPa, thickness x 1.1392 on Ewell's measured cane profile): thickness x
# (1.671 / 5.82)^(1/3). The loss stays the measured reed's (eta = 1 / Qr = 0.23: cane's own 0.008 is
# ~1/25 of it).
CANE = {"e_long_gpa": 5.82, "thick_scale": 1.1392 * (1.671 / 5.82) ** (1 / 3), "rho": 1078.0}
# The theory (Grand et al. 1997; Dalmont, Gilbert & Kergomard 2000 / 2005): the onset's direction
# depends on the losses. Cane's own adds ~0.01 to the reed's 0.23, so the loss is swept far past it
# (x 2, x 4: design, a bound): if no loss turns the onset direct, cane's can't.
ETA = 1 / br.GROTHE_QR
# A player's reed: one of Ewell & Williams 2002's eight measured reeds (their thickness fields) in
# place of the mean, the material kept. Ewell's own verdicts at pp (data/datasheets/
# ewell_2002_reeds.csv): #44 Sharrow "Wonderful pianissimo control", #46 Weisberg "Emphasizes
# control in the softer dynamics ... thin corners", #35 Bettez "Full pianissimo sound with
# resistance", #43 Estill "Little core to the sound at pianissimo".
# A cane reed as measured: Ewell's thicknesses unscaled, wet cane's E_L and density (Obataya 1999).
# Its bending stiffness E t^3 is 5.82 / (1.671 x 1.1392^3) = 2.4 x the fitted plastic reed's.
CANE_TRUE = {"e_long_gpa": 5.82, "thick_scale": 1.0, "rho": 1078.0}
REEDS = {"seam": {}, "cane": CANE, "cane_true": CANE_TRUE, "eta2": {"eta": 2 * ETA},
         "eta4": {"eta": 4 * ETA},
         **{f"ewell{k}": {"reeds": [k]} for k in (35, 43, 44, 46)}}  # fmt: skip
# The gap's film (ShellReed.film_rows; option A, 2026-12-08): the first 4 rows (~4 mm from the tip),
# the air's viscosity x 1 (real) to x 1000 (the principle, exaggerated), the squeeze on or off
REEDS.update({f"film_mu{x}": {"film_rows": 4, "film_mu_x": float(x)} for x in (1, 10, 100, 1000)})
REEDS.update({f"film_mu{x}_nosq": {"film_rows": 4, "film_mu_x": float(x), "film_squeeze": False}
              for x in (1, 100)})  # fmt: skip
# The overbite (the user's embouchure video, 2026-12-08; Grothe 2012): the lower lip at 10.75 mm,
# the upper on the upper blade ob mm further from the tip at a share of the lower's force, both
# pressed to the rig's rest slit (sp.build). ob -4..12 mm, share 0.25-1: provisional (the video:
# "the top lip slightly in front of your bottom lip", the lower "the primary support"; no measured
# offset)
REEDS.update({f"ob{ob}s{round(sh * 100)}": {"overbite_mm": float(ob), "upper_share": sh}
              for ob in (-4, 0, 4, 8, 12) for sh in (0.25, 0.5, 1.0)})  # fmt: skip
# "<reed>/h": the player sets the embouchure to the reed: the lip force that gives the seam's rest
# slit (at the lip's place, no pressure) at the note's own force, in place of that force
REEDS.update({f"{k}/h": dict(v, match_h=True) for k, v in list(REEDS.items()) if k != "seam"})


def _var(reed: str) -> tuple[dict, float]:
    var = dict(so.SEAM, **REEDS[reed])
    var.pop("match_h", None)
    return var, var.pop("k_lip")


def player_lip_n(lip_n: float, reed: str) -> float:
    """The lip force on ``reed`` for the note's force ``lip_n`` (Grothe's, fitted on the seam): the
    same for every reed, or with "/h" the force giving the seam's rest slit."""
    if not REEDS[reed].get("match_h"):
        return lip_n
    import bassoon_reed_seam as seam

    base, k_lip = _var("seam")
    var, _ = _var(reed)
    lip = sp.Lip(sp.X_LIP_M, sp.rs.LIP_R_M, k_lip)
    ps, _ = sp.rig_reed(seam.GRID, k_lip, base)
    z = sp.set_force(ps, lip, lip_n)
    h = ps.solve(np.zeros(ps.sym.ndof), [(lip, z)])["h_m"]
    pv, _ = sp.rig_reed(seam.GRID, k_lip, var)
    _, st = seam.set_h(pv, lip, h)
    return float(st["lip_n"][0])


def _setup(note: str, lip_n: float, reed: str = "seam"):
    var, k_lip = _var(reed)
    sr = sp.build(lip_n, False, k_lip=k_lip, var=var)
    sr.reset()
    sp._DEEP["reed"] = sr
    channel = b3.main_bassoon().reed_channel_m3()
    pump = RHO * C * C * abs(sr.vol_compliance_m3_pa)
    lump = max(br.GROTHE_VEQ_M3 - channel - pump, 0.0)
    return sr, {"s0_m2": sr.flow_area_rest, "volume_m3": lump}


def judge(r: dict, note: str, sr, lip_n: float, t0_s: float) -> dict:
    """The held part (from t0_s): per 0.25 s window the regime and cents; over the whole of it the
    radiated level, its wobble (dB std of 50 ms windows), the brightness, the shut share."""
    import bassoon_reed_check as chk
    from scipy import signal

    m = b3.midi(note)
    today = br.embouchure(lip_n)
    fs_rad = FS_SIM / 2
    rad = np.asarray(r["radiated"][int(t0_s * fs_rad) :], float)
    s = np.asarray(r["reed_s0_full"][int(t0_s * FS_SIM) :], float) * sr.flow_area_rest / today.s0_m2
    mp = signal.decimate(np.asarray(r["mouthpiece_full"][int(t0_s * FS_SIM) :], float), b3.DEC,
                         ftype="fir")  # fmt: skip
    fs_d = FS_SIM / b3.DEC
    w = int(0.25 * fs_d)
    regimes, cents = [], []
    for k in range(0, mp.size - w + 1, w):
        seg = mp[k : k + w] - mp[k : k + w].mean()
        f0, _ = chk.harmonic_f0(seg, fs_d, fmin=0.6 * b3.hz(m))
        c = 1200 * math.log2(f0 / b3.hz(m)) if math.isfinite(f0) and f0 > 0 else math.nan
        regimes.append(b3.regime(c))
        cents.append(c)
    w50 = int(0.05 * fs_rad)
    lv = [20 * math.log10(float(np.std(rad[k : k + w50])) + 1e-20)
          for k in range(0, rad.size - w50 + 1, w50)]  # fmt: skip
    out = {
        "regimes": regimes,
        "whole": all(g == "note" for g in regimes),
        "cents": float(np.nanmedian(cents)) if regimes else None,
        "cents_sd": float(np.nanstd(cents)) if regimes else None,
        "level_db": 20 * math.log10(float(np.std(rad)) + 1e-20),
        "wobble_db": float(np.std(lv)),
        "closed": float(np.mean(s < b3.CLOSED_REL)),
        "open_min": float(s.min()),
    }
    if out["whole"]:
        f0r = r2r.f0_of(rad, fs_rad, b3.hz(m))
        out["tilt"] = r2r.band_tilt(rad, fs_rad, f0r)
        out.update(ppp.hf_measures(rad, fs_rad, f0r))
    return out


def player_one(args: tuple) -> dict:
    """One note: an ff run listened to (the sensed and the radiated ff level), then the player
    holding ``offset_db`` under it from a tongued start at ``start_dyn``'s breath."""
    note, offset_db, sense, kp, ki, start_dyn, lip_dyn, lip_scale, dur_s, t_on_s = args
    m = b3.midi(note)
    lip_n = b3.lip_force_n(m, lip_dyn, "paired") * lip_scale
    p_lo = 0.7 * b3.breath_pa(m, "pp")
    p_hi = b3.breath_pa(m, "ff")
    res: dict = {"note": note, "offset_db": offset_db, "sense": sense, "kp": kp, "ki": ki,
                 "start_dyn": start_dyn, "lip_dyn": lip_dyn, "lip_scale": lip_scale,
                 "lip_n": lip_n, "p_lo": p_lo, "p_hi": p_hi}  # fmt: skip
    # the ff, listened to: its sensed level is the player's reference
    lip_ff = b3.lip_force_n(m, "ff", "paired")
    sr, kw = _setup(note, lip_ff)
    ear = Player(0.0, p_lo, p_hi, 0.0, sense, 0.0, 0.0, listen_only=True)
    _HOOK["source"] = ear
    r = b3.play(note, "ff", lip_n=lip_ff, dur_s=1.5, full=True, reed_kw=kw, veq=False)
    _HOOK["source"] = None
    ff = judge(r, note, sr, lip_ff, b3.BODY_S)
    tr = np.array(ear.trace)
    sensed_ff = float(np.median(tr[tr[:, 0] > b3.BODY_S, 1]))
    res["ff"] = ff
    res["sensed_ff_db"] = sensed_ff
    # the player
    sr, kw = _setup(note, lip_n)
    pl = Player(sensed_ff + offset_db, p_lo, p_hi, 0.0 if start_dyn == "below" else t_on_s, sense,
                kp, ki)  # fmt: skip
    _HOOK["source"] = pl
    t0 = time.perf_counter()
    if start_dyn == "below":  # a breath start under the player's control from the first sample
        r = b3.play(note, "pp", lip_n=lip_n, dur_s=dur_s, kind="breath", full=True, reed_kw=kw,
                    veq=False)  # fmt: skip
    else:  # b3's tongued attack at start_dyn's breath, the player from t_on_s
        r = b3.play(note, start_dyn, lip_n=lip_n, dur_s=dur_s, full=True, reed_kw=kw, veq=False)
    _HOOK["source"] = None
    res["elapsed_s"] = time.perf_counter() - t0
    held_from = dur_s - 1.5
    res["held"] = judge(r, note, sr, lip_n, held_from)
    res["held"]["re_ff_db"] = res["held"]["level_db"] - ff["level_db"]
    tr = np.array(pl.trace)
    tail = tr[tr[:, 0] > held_from]
    res["held"]["pm_mean_pa"] = float(tail[:, 2].mean())
    res["held"]["pm_sd_pa"] = float(tail[:, 2].std())
    res["held"]["sensed_db"] = float(np.median(tail[:, 1]))
    res["trace"] = tr[::10].round(4).tolist()  # every 5 ms
    return res


def growth_one(args: tuple) -> dict:
    """The onset's growth at a fixed breath (H2's question: can a player's loop catch it?): a
    breath start (b3's 30 ms rise, no tongue) to pm_pa at the note's pp lip, the radiated level
    heard with no latency; the growth in dB/s while it rises from 50 to 10 dB under where it
    settles, and where it settles (re the seam's own ff: ``sensed_ff_db``)."""
    note, pm_pa, sensed_ff = args
    m = b3.midi(note)
    b3.breath_pa = lambda _m, _d, _p=pm_pa: _p  # this worker's runs only
    lip_n = b3.lip_force_n(m, "pp", "paired")
    sr, kw = _setup(note, lip_n)
    ear = Player(0.0, 0.0, 1e9, 0.0, "radiated", 0.0, 0.0, listen_only=True)
    ear.delay = deque([-200.0])
    _HOOK["source"] = ear
    r = b3.play(note, "pp", lip_n=lip_n, dur_s=2.0, kind="breath", full=True, reed_kw=kw, veq=False)
    _HOOK["source"] = None
    tr = np.array(ear.trace)
    t, lv = tr[:, 0], tr[:, 1]
    final = float(np.median(lv[t > 1.5]))
    out = {"note": note, "pm_pa": pm_pa, "final_re_ff_db": final - sensed_ff}
    lo, hi = np.flatnonzero(lv > final - 50), np.flatnonzero(lv > final - 10)
    sounds = final > -100 and lo.size and hi.size and hi[0] > lo[0]
    out["growth_db_s"] = float(40.0 / (t[hi[0]] - t[lo[0]])) if sounds else None
    out["onset_s"] = float(t[hi[0]]) if sounds else None
    out["judge"] = judge(r, note, sr, lip_n, 1.5)
    return out


def growth(notes: list[str], pm_kpa: list[float], jobs: int) -> None:
    """``growth_one`` over notes x breaths; each note's sensed ff from ``player``'s runs
    (below_ear)."""
    d = json.loads((OUT / "h2_player.json").read_text(encoding="utf-8"))
    ff = {r["note"]: r["sensed_ff_db"] for r in d["below_ear"]}  # the ear's units
    tasks = [(n, p * 1e3, ff[n]) for n in notes for p in pm_kpa]
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        rows = list(ex.map(growth_one, tasks))
    d["growth"] = rows
    (OUT / "h2_player.json").write_text(json.dumps(d, indent=1, default=float), encoding="utf-8",
                                        newline="\n")  # fmt: skip
    print("note pm kPa | growth dB/s  e-fold ms | onset s | settles re ff | regime  shut  min")
    for r in rows:
        j, g = r["judge"], r["growth_db_s"]
        reg = "note" if j["whole"] else "/".join(dict.fromkeys(j["regimes"]))
        ef = 8.686 / g * 1e3 if g else float("nan")
        print(f"{r['note']:4} {r['pm_pa'] / 1e3:5.2f} | {g or float('nan'):8.0f}  {ef:8.1f}  | "
              f"{r['onset_s'] or float('nan'):6.2f}  | {r['final_re_ff_db']:+7.1f}       | "
              f"{reg[:8]:8} {j['closed']:.2f} {j['open_min']:.2f}")  # fmt: skip


def player(notes: list[str], offsets: list[float], sense: str, kp: float, ki: float,
           start_dyn: str, lip_dyn: str, lip_scales: list[float], dur_s: float, t_on_s: float,
           jobs: int, tag: str) -> None:  # fmt: skip
    tasks = [(n, o, sense, kp, ki, start_dyn, lip_dyn, ls, dur_s, t_on_s)
             for n in notes for o in offsets for ls in lip_scales]  # fmt: skip
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        rows = list(ex.map(player_one, tasks))
    print(f"[{time.perf_counter() - t0:.0f} s]")
    path = OUT / "h2_player.json"
    d = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    d[tag] = rows
    path.write_text(json.dumps(d, indent=1, default=float), encoding="utf-8", newline="\n")
    player_report(tag)


def player_report(tag: str) -> None:
    rows = json.loads((OUT / "h2_player.json").read_text(encoding="utf-8"))[tag]
    ts = hu.tinysol()
    print("note  off  lip | ff whole | held: regime       re ff  wobble  c_sd | shut  min | "
          "pm kPa (sd)  [lo hi] | >1k re TS pp  1-1.4k re TS pp")  # fmt: skip
    for r in rows:
        h, n = r["held"], r["note"]
        reg = "note" if h["whole"] else "/".join(dict.fromkeys(h["regimes"]))
        tp = ts.get((n, "pp"))
        b1 = h["above_1k_db"] - tp["above_1k_db"] if tp and "above_1k_db" in h else math.nan
        bt = h["tilt"][1] - tp["tilt"][1] if tp and "tilt" in h else math.nan
        print(
            f"{n:4} {r['offset_db']:+4.0f} {r['lip_scale']:4.2f} | {str(r['ff']['whole']):5}    | "
            f"{reg[:16]:16} {h['re_ff_db']:+6.1f}  {h['wobble_db']:5.2f}  "
            f"{h['cents_sd'] or 0:4.0f} | "
            f"{h['closed']:.2f} {h['open_min']:5.2f} | {h['pm_mean_pa'] / 1e3:5.2f} "
            f"({h['pm_sd_pa'] / 1e3:4.2f}) [{r['p_lo'] / 1e3:4.2f} {r['p_hi'] / 1e3:4.2f}] | "
            f"{b1:+6.1f}        {bt:+6.1f}"
        )


def tract_one(args: tuple) -> dict:
    """One note with the tract as the source: b3's tongued attack at the dynamic's breath (Fuks's
    Bn1, the mouth pressure he measured) as the mouth pressure's target, held through the lungs;
    or, with ``pm_pa``, that breath (the onset sweep, the note's pp lip)."""
    note, dyn, glottis_m2, pm_pa, reed = args
    m = b3.midi(note)
    lip_dyn = "pp" if pm_pa is not None else dyn
    if pm_pa is not None:
        b3.breath_pa = lambda _m, _d, _p=pm_pa: _p  # this worker's runs only
    lip_n = player_lip_n(b3.lip_force_n(m, lip_dyn, "paired"), reed)
    sr, kw = _setup(note, lip_n, reed)
    src = Tract(glottis_m2) if glottis_m2 else None
    _HOOK["source"] = src
    r = b3.play(note, dyn if pm_pa is None else "pp", lip_n=lip_n, full=True, reed_kw=kw, veq=False)
    _HOOK["source"] = None
    out = judge(r, note, sr, lip_n, b3.BODY_S)
    pm = b3.breath_pa(m, dyn)
    i0 = int(b3.BODY_S * FS_SIM)
    probe = np.asarray(r["probe_full"][i0:], float)
    out.update(note=note, dyn=dyn, reed=reed, glottis_mm2=glottis_m2 * 1e6 if glottis_m2 else 0.0,
               pm_pa=pm, lip_n=lip_n, prms_over_pm=float(np.std(probe)) / pm,
               sounds=float(np.std(probe)) > 0.02 * pm)  # fmt: skip
    if src is not None:
        out["lung_pa"] = pm + src.p_lung
        out["mouth_mean_pa"] = src.mouth_lp
    return out


def _tract_safe(args: tuple) -> dict:
    """``tract_one``, a failure reported with its task instead of ending the batch."""
    import traceback

    try:
        return tract_one(args)
    except Exception as exc:  # noqa: BLE001 (reported per task)
        return {"task": list(args), "error": f"{exc!r} | {traceback.format_exc(limit=-2)}"}


def tract(notes: list[str], dyns: list[str], glottis_mm2: list[float], pm_kpa: list[float] | None,
          jobs: int, tag: str, reed: str = "seam") -> None:  # fmt: skip
    if pm_kpa:
        tasks = [(n, "pp", g * 1e-6, p * 1e3, reed) for g in glottis_mm2 for n in notes
                 for p in pm_kpa]  # fmt: skip
    else:
        tasks = [(n, d, g * 1e-6, None, reed) for g in glottis_mm2 for n in notes for d in dyns]
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        rows = list(ex.map(_tract_safe, tasks))
    print(f"[{time.perf_counter() - t0:.0f} s]")
    for r in rows:
        if "error" in r:
            print(f"FAILED {r['task']}: {r['error']}")
    rows = [r for r in rows if "error" not in r]
    path = OUT / "h3_tract.json"
    d = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    d[tag] = rows
    path.write_text(json.dumps(d, indent=1, default=float), encoding="utf-8", newline="\n")
    tract_report(tag)


def tract_report(tag: str) -> None:
    rows = json.loads((OUT / "h3_tract.json").read_text(encoding="utf-8"))[tag]
    ts = hu.tinysol()
    print("note dyn glot | pm kPa lung | regime        c   | shut  min | prms/pm | level  re ff | "
          ">1k re TS  1-1.4k re TS")  # fmt: skip
    ff = {(r["note"], r["glottis_mm2"]): r["level_db"] for r in rows
          if r["dyn"] == "ff" and r["whole"]}  # fmt: skip
    for r in rows:
        reg = "note" if r["whole"] else ("silent" if not r["sounds"] else
                                         "/".join(dict.fromkeys(r["regimes"])))  # fmt: skip
        t = ts.get((r["note"], r["dyn"]))
        b1 = r["above_1k_db"] - t["above_1k_db"] if t and "above_1k_db" in r else math.nan
        bt = r["tilt"][1] - t["tilt"][1] if t and "tilt" in r else math.nan
        lf = ff.get((r["note"], r["glottis_mm2"]))
        print(
            f"{r['note']:4} {r['dyn']:3} {r['glottis_mm2']:4.0f} | {r['pm_pa'] / 1e3:5.2f} "
            f"{r.get('lung_pa', r['pm_pa']) / 1e3:5.2f} | {reg[:12]:12} {r['cents'] or 0:+5.0f} | "
            f"{r['closed']:.2f} {r['open_min']:5.2f} | {r['prms_over_pm']:5.2f}   | "
            f"{r['level_db']:6.1f} {r['level_db'] - lf if lf else math.nan:+6.1f} | "
            f"{b1:+6.1f}    {bt:+6.1f}"
        )
    # H0's measures, the seam's whole notes at pp and ff
    for g in sorted({r["glottis_mm2"] for r in rows}):
        by = {(r["note"], r["dyn"]): r for r in rows if r["glottis_mm2"] == g and r["whole"]}
        both = [n for n in hu.NOTES if (n, "pp") in by and (n, "ff") in by]
        if not both:
            continue
        lv = [by[(n, "pp")]["level_db"] - by[(n, "ff")]["level_db"] for n in both]
        gr = [by[(n, "ff")]["tilt"][1] - by[(n, "pp")]["tilt"][1] for n in both]
        b1 = [by[(n, "pp")]["above_1k_db"] - ts[(n, "pp")]["above_1k_db"] for n in both
              if (n, "pp") in ts]  # fmt: skip
        print(f"glottis {g:.0f} mm2: whole pp {sum(1 for k in by if k[1] == 'pp')}, "
              f"mf {sum(1 for k in by if k[1] == 'mf')}, ff {sum(1 for k in by if k[1] == 'ff')}; "
              f"pp re ff {np.median(lv):+.1f} dB, 1-1.4k growth {np.median(gr):+.1f}, "
              f"pp >1k re TS {np.median(b1):+.1f} (n {len(both)})")  # fmt: skip


def _rig_one(name: str) -> dict:
    """The rig's checks (bassoon_reed_seam.full: V1 the lip's slit and pressures, Fig. 4.12, V3 the
    lip's closing force, V4 the lipped reed's resonance) on one H4 reed, as the playing reed builds
    it (the seam, its stiff cushion)."""
    import bassoon_reed_seam as seam

    var, k_lip = _var(name)
    pair, _ = sp.rig_reed(seam.GRID, k_lip, var)
    return {"reed": name, **seam.full(pair.sym.blade, k_lip)}


def h4_rig(names: list[str], jobs: int) -> None:
    import bassoon_reed_seam as seam

    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        rows = list(ex.map(_rig_one, names))
    print(f"[{time.perf_counter() - t0:.0f} s]")
    path = OUT / "h4_rig.json"
    d = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for r in rows:
        d[r["reed"]] = r
        seam.show_full(r["reed"], r)
    path.write_text(json.dumps(d, indent=1, default=float), encoding="utf-8", newline="\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "cmd", choices=["player", "player-report", "growth", "tract", "tract-report", "h4-rig"]
    )
    ap.add_argument("--dyns", nargs="+", default=["pp", "mf", "ff"])
    ap.add_argument("--glottis-mm2", type=float, nargs="+", default=[5.0],
                    help="0: no tract (the rig's ideal mouth)")  # fmt: skip
    ap.add_argument(
        "--pm-kpa", type=float, nargs="+", help="tract: an onset sweep at these breaths"
    )
    ap.add_argument("--reed", choices=sorted(REEDS), default="seam", help="tract: the reed (H4)")
    ap.add_argument("--reeds", nargs="+", choices=sorted(REEDS),
                    default=["seam", "cane", "ewell35", "ewell43", "ewell44", "ewell46"],
                    help="h4-rig: the reeds")  # fmt: skip
    ap.add_argument("--notes", nargs="+", default=["A#1", "E2", "G2", "C3"])
    ap.add_argument("--offsets", type=float, nargs="+", default=[-14.0],
                    help="the target re the note's sensed ff (dB); H0: pp -11..-17")  # fmt: skip
    ap.add_argument("--sense", choices=["radiated", "reed"], default="radiated")
    ap.add_argument("--kp", type=float, default=30.0, help="Pa per dB")
    ap.add_argument("--ki", type=float, default=150.0, help="Pa per dB per s")
    ap.add_argument("--start", default="mf",
                    help="the tongued attack's breath (b3's dynamic), or 'below': a breath start "
                    "under the player")  # fmt: skip
    ap.add_argument("--lip", default="pp", help="the lip force's dynamic (b3 'paired')")
    ap.add_argument("--lip-scales", type=float, nargs="+", default=[1.0])
    ap.add_argument("--dur-s", type=float, default=3.5)
    ap.add_argument("--t-on-s", type=float, default=0.3, help="the player takes over")
    ap.add_argument("--jobs", type=int, default=14)
    ap.add_argument("--tag", default="base")
    a = ap.parse_args()
    if a.cmd == "player":
        player(a.notes, a.offsets, a.sense, a.kp, a.ki, a.start, a.lip, a.lip_scales, a.dur_s,
               a.t_on_s, a.jobs, a.tag)  # fmt: skip
    elif a.cmd == "player-report":
        player_report(a.tag)
    elif a.cmd == "growth":
        growth(a.notes, a.pm_kpa, a.jobs)
    elif a.cmd == "tract":
        tract(a.notes, a.dyns, a.glottis_mm2, a.pm_kpa, a.jobs, a.tag, a.reed)
    elif a.cmd == "h4-rig":
        h4_rig(a.reeds, a.jobs)
    else:
        tract_report(a.tag)


if __name__ == "__main__":
    main()
