"""The oboe's reed alone, constraints relaxed, aimed at the real reed's closing edge.

Probes only: nothing in the engine, the instrument or its config changes
(docs/woodwind/OBOE_EMITTER_HANDOFF.md). ``double_reed.simulate``'s source with hooks in its reed
lines (every hook off = the reference to the last bit, ``check``), run on the main oboe's held
notes; each run scored with ``oboe_emitter``'s tools against the real players' flows
(``emitter.json``, ``pulses.json``). Results in ``reports/woodwind/oboe_edge/`` (README.md there).

    uv run python scripts/woodwind/oboe_reed_edge.py check
    uv run python scripts/woodwind/oboe_reed_edge.py refs
    uv run python scripts/woodwind/oboe_reed_edge.py screen --notes A#3 --variants today lp:0.1 ...
        [--seeds 1 2 3] [--words] [--out NAME.json --append]
    uv run python scripts/woodwind/oboe_reed_edge.py listen --notes A#3 --variants label=variant ...

A hook ramps in after the note speaks with ``@t0-t1`` (s), e.g. ``ks:3.0+pm:0.8+dm:2@0.2-0.45``.

A variant is ``+``-joined hooks, each ``name:v1,v2,...`` (``today``: none):

- ``lp:tau_ms`` (c, non-physical): a first-order low-pass on the slit's flow area inside the loop;
- ``dp:tau_ms`` (b): the reed driven by a low-passed pressure difference (it can't follow a step);
- ``fr:x`` / ``dm:x`` (b): the reed's resonance x (more mass: the static law kept) / its damping x;
- ``sq:g_ref,h_ref[,g_max]`` (b, physical form): squeeze-film damping on the closing blades,
  g = g_ref (h_ref / h)^3 per s, h = S / S0_tip, capped at g_max (default 2e6 1/s);
- ``sc:k,at[,n,g]`` (a): a soft progressive contact from S = at x S0_tip: extra stiffness
  k x w_r^2 x (pen^n) S_c (pen the share of S_c closed; n 2 default), damping g x pen;
- ``nw:1``: the hard contact at S = 0 off (with ``sc``: no wall);
- ``vol:x`` (d): the reed's lumped volume x (a smoother pressure at the reed; moves the pitch);
- ``pm:x`` / ``ks:x`` / ``br:x`` / ``sm:x``: the beating pressure, the area stiffness, the breath,
  the closure's smoothing x;
- ``vs:l_mm[,share]``: the slit's Poiseuille resistance in series with Bernoulli (``share`` of its
  drop on the reed); ``ji:l_mm``: the jet's inertia (unsteady Bernoulli over a length l);
- ``ch:l_mm,area_mm2[,vol_share]`` (d): the reed's channel as a duct ahead of the staple;
- ``lx:factor,l_mm`` (d): the bore's wall loss x factor over its first l_mm (the staple).
- ``lk:share``: the reed's leak (docs/woodwind/OBOE_LEAK_HANDOFF.md): a constant area share x S0
  (S0 = p_M / k_s, the cell's slit at rest, per sample) in parallel with the slit, in the flow
  line only (q = (se + S_lk) sqrt(2 dp / rho), the staple's recovery on the total); never in the
  reed's force or contact, nor in ``out["reed"]`` (the slit alone). A tongue on the tip seals it
  (x (1 - tongue), as ``double_reed.side_area``). Not ramped by ``@t0-t1``: the reed's own.
  Source: Almeida, Vergez & Causse 2007 Sec. III / Fig. 13 (no lips): the shut reed passes
  ~9 % of its peak flow, 27 ml/s at 46 kPa = ~0.10 mm^2 = ~0.03 x the bare reed's S0
  (``data/datasheets/almeida_2007_fig13.csv``); 0.01-0.05 brackets the lips sealing part of it
  (provisional: model knowledge, no lipped reed's leak is measured).
- ``wf:hw_um,lw_mm[,hr_um,block,cap,sq,rup]``: the water film between the blades (reed-deep D0):
  films hw_um thick over the tip's last lw_mm; adhesion x cap, squeeze x sq, the slit's
  share blocked while bridged, roughness floor hr_um, rupture at rup x the bridging gap.
- ``xl:depth[,knee]`` (R1 of docs/woodwind/OBOE_REED_HANDOFF.md, non-physical: the user's
  shallow-reed experiment): a depth limiter on what the air sees. The reed moves as it likes; the
  flow line sees S0_tip - L tanh((S0_tip - s) / L) below rest, L = depth x S0_tip (``knee`` n > 0:
  the n-norm x / (1 + x^n)^(1/n) for tanh, harder as n grows), then the closure's smoothing as
  today. The reed's force and contact lines are untouched; ``out["reed"]`` stays the reed's own
  slit, ``out["air"]`` is the limited one. Ramped by ``@t0-t1``.
- ``xs:alpha`` (R1, non-physical): the reed's motion scaled for the air, S0_tip + alpha (s -
  S0_tip), every swing shrunk; as ``xl`` otherwise (with ``xl``: the limiter first).

The closing's physics (docs/woodwind/OBOE_CLOSING_HANDOFF.md C3; scripts/woodwind/oboe_closing.py):

- ``fa:share`` (a): where the closing force acts. ``share`` of the blade sees the staple's
  recovered pressure p_r instead of the constriction's p_c: the reed is driven by
  dpc - share x C_P rho q|q| / (2 S_c^2) (last step's flow). Ramped by ``@t0-t1``.
- ``an:n`` (b): the slit's shape. Two curved blades make a lens whose width shrinks as the tip
  closes: below rest the air sees S0_tip (s / S0_tip)^n of the tip's deflection s (in area
  units, the reed's own oscillator, its force law untouched); at and above rest s (the
  lens fully formed). Then the closure's smoothing as today. Ramped by ``@t0-t1``.
- ``sd:area_mm2,p_kpa`` (c'): the blades' sides as a second, stiff slit in parallel (the
  engine's measured closure, ``double_reed.side_area``, in absolute terms): area x
  max(1 - dpc / p, 0), quasi-static, a tongue shuts it. Almeida, Vergez & Causse 2007 Fig. 13
  (bare reed, no lips): 0.26 mm^2 closing at ~80 kPa (``double_reed.MEASURED_*``: share 0.078 of
  the bare S0 3.37 mm^2, stiffness 29.7 k_s). ``sdr:share,pfac``: the same relative to the
  lipped cell, share x S0 closing at pfac x p_M (the measured closure: 0.078, 2.31).
  Ramped by ``@t0-t1``.
- ``pw:beta`` (D1 of docs/woodwind/OBOE_DYNAMICS_PLAN.md): the power-law stiffness of Almeida,
  Vergez, Causse & Rodet 2004 (ISMA Nara, Eq. 8: dp = 2.85e5 |z - H|^0.4, the flow blocked, the
  loading branch), closing at the cell's p_M: below rest the restoring force is w_r^2 S0 x^beta,
  x = 1 - S / S0, so statically 1 - S / S0 = (dp / p_M)^(1 / beta) (stiff near rest, softer
  toward closure: the opposite shape to ``kp``). Linear under x = 0.02 (numerics: finite
  stiffness at rest, x 10.5 at beta 0.4). Ramped by ``@t0-t1``.
- ``cp:x``: the staple's pressure recovery ``double_reed.C_P`` (0.8) set to x; the 2004 paper's
  Psi = -2 (pr = p + rho / 2 Psi (q / S_ra)^2, fitted to its quasi-static characteristic) is
  ``cp:2`` if S_ra is the constriction's S_c (4 mm^2; Psi = -C_P (S_ra / S_c)^2, provisional
  mapping: the paper's S_ra is an average over the reed). Not ramped.
- ``kp:kappa`` (c): the measured closing law as the reed's stiffness. Grothe (bassoon reed,
  optical, every embouchure; reports/woodwind/oboe/closing/C2_inventory.md) measured
  S = S0 (1 - dp / p_M)^kappa, kappa 1.5 +- 0.05; Almeida 2007 Fig. 13 fits 1.36-2.11. Below rest
  the restoring force w_r^2 (S - S0) becomes -w_r^2 S0 (1 - (S / S0)^(1 / kappa)), so the static
  law is exactly that; its stiffness grows without bound toward closure (the blades meeting from
  the corners). S / S0 floors at 1e-3 in the power (numerics: the stiffness stays finite; the
  contact at 0 as today). Ramped by ``@t0-t1``.

The reed's lag (docs/woodwind/OBOE_REED_RESPONSE_PLAN.md R2;
scripts/woodwind/oboe_reed_response.py):

- ``ve:k0[,a1,tau1_ms,a2,tau2_ms,...]``: a viscoelastic reed, the generalized Maxwell (Zener)
  solid in area units. The static spring w_r^2 (S - S0) x k0, plus branches w_r^2 a_j (S - z_j)
  with z_j' = (S - z_j) / tau_j: at DC (relaxed) the stiffness is k0 (the static law closes at
  k0 x p_M), in the band k0 + sum a_j, and between them the opening lags the drop (the real
  reed's 15-35 deg, ``oboe_behaviour.py response``). The resonance's mass and the drive
  (w_r^2 / k_s) are the cell's. z_j start at the reed's rest and follow S (exact first-order
  steps). Ramped by ``@t0-t1``. Sizes: ``design: fitted to R0`` (``oboe_reed_response.py
  design``); the loss itself is the lips' tissue and the wet cane's (sources in the plan).

The register's probes (the plan's "After R2"; scripts/woodwind/oboe_register.py):

- ``hr:x``: the open holes' radiation resistance x (the parallel R = rho c / A of each hole's
  radiation, with its outer end correction's mass): x < 1 radiates more above the cutoff, a
  stand-in for the lattice's external interaction a 1D model leaves out (Lefebvre, Scavone &
  Kergomard 2013: 3-7 dB above the cutoff). Not ramped. Closed holes don't radiate (A ~ 0).
- ``tr:1[,vowel]``: the player's airway in series with the reed (``tutti/woodwind/tract.py``:
  Fritz & Wolfe 2005's model, Story 2018's adult male tract for /ɔ/; the clarinettists' measured
  tract, provisional for an oboist). The lungs hold the mean mouth pressure, so it adds only the
  acoustic load; ``out["mouth"]`` the mouth's pressure.
- ``hf:x`` / ``hf:x150,x700,x3000``: the walls' loss terms per corner x (``air.loss_terms``;
  one value: the 3 kHz corner only, a loss mostly above ~1.5 kHz). Not ramped.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "woodwind"))

from tutti.woodwind import air  # noqa: E402
from tutti.woodwind import double_reed as dr  # noqa: E402
from tutti.woodwind import oboe as ob  # noqa: E402
from tutti.woodwind import oboe_design as od  # noqa: E402

OUT = ROOT / "reports" / "woodwind" / "oboe_edge"
EMIT = ROOT / "reports" / "woodwind" / "oboe_emitter"
FS = air.FS_SIM
MF = 2 / 3
HELD_S = 1.8
A0, A1 = 0.6, 1.6  # the analysed stretch (s)
SILENT_DB = -30.0  # the held stretch's radiated level (dB re 1 Pa at 1 m) under which it is silent
NL = chr(10)

# Every hook's "off" value: the reference to the last bit.
HOOKS_OFF = {
    "LP_TAU": 0.0,
    "DP_TAU": 0.0,
    "SQ_G": 0.0,
    "SQ_H": 0.1,
    "SQ_GMAX": 2e6,
    "SC_K": 0.0,
    "SC_AT": 0.1,
    "SC_N": 2.0,
    "SC_G": 0.0,
    "NO_WALL": 0.0,
    "VISC_K": 0.0,
    "VISC_SHARE": 0.5,
    "JI_L": 0.0,
    "RAMP_T": None,
    "LX_F": 1.0,
    "LX_L": 0.0,
    "LK_SHARE": 0.0,  # the reed's leak, x S0 (0: off)
    # the water film (reed-deep spike D0, docs/woodwind/REED_MOUTH_DEEP_PLAN.md): WF_HW 0 = off
    "WF_HW": 0.0,
    "WF_LW": 1e-3,
    "WF_LMAX": 3e-3,
    "WF_HR": 2e-6,
    "WF_RUP": 2.0,
    "WF_BLOCK": 1.0,
    "WF_CAP": 1.0,
    "WF_SQ": 1.0,
    # the shallow reed (docs/woodwind/OBOE_REED_HANDOFF.md R1): what the flow line sees
    "XL_D": 0.0,  # the depth limiter's depth x S0_tip (0: off)
    "XL_N": 0.0,  # its knee: 0 tanh, n > 0 the n-norm x / (1 + x^n)^(1/n) (larger: harder)
    "XS_A": 1.0,  # the motion's scale for the air (1: off)
    # the hand of God (scripts/woodwind/oboe_god.py; non-physical): None = off
    "GOD_Q": None,  # the reed's flow prescribed per sample (m^3/s): no reed, no flow law
    "GOD_S": None,  # the slit's area the air sees prescribed per sample (m^2); the flow law live
    "GOD_PUPPET": None,  # an object: step(i, s, se, p_staple) -> the area the air sees
    # the closing (docs/woodwind/OBOE_CLOSING_HANDOFF.md C3)
    "FA_SHARE": 0.0,  # (a) the blade's share seeing the recovered pressure (0: off)
    "AN_N": 1.0,  # (b) the lens: the air's area ~ deflection^n below rest (1: off)
    "SD_A": 0.0,  # (c') the sides' slit, m^2 at rest (0: off)
    "SD_P": 1.0,  # its closing pressure, Pa
    "SDR_SHARE": 0.0,  # (c') the sides relative to the cell: x S0 (0: off)
    "SDR_PFAC": 1.0,  # their closing pressure x p_M
    "KP_K": 1.0,  # (c) the closing law's exponent as a stiffness (1: off)
    # the 2004 paper's power-law stiffness (docs/woodwind/OBOE_DYNAMICS_PLAN.md D1): 0 = off
    "PW_B": 0.0,
    # the viscoelastic reed (docs/woodwind/OBOE_REED_RESPONSE_PLAN.md R2): the static spring x VE_K0
    # plus relaxation branches VE_A[j] (x the spring) with times VE_TAU[j] (s); () and 1: off
    "VE_K0": 1.0,
    "VE_A": (),
    "VE_TAU": (),
    # the register's probes (docs/woodwind/OBOE_REED_RESPONSE_PLAN.md "After R2"): the open holes'
    # radiation resistance x HR_X, the walls' loss terms x HF_X per corner (LOSS_CORNERS_HZ order)
    "HR_X": 1.0,
    "HF_X": (1.0, 1.0, 1.0),
    # the player's airway (tutti/woodwind/tract.py, Fritz & Wolfe 2005's model): None = off
    "TRACT": None,
}


def air_opening(s: float, s0_tip: float, rf: float, depth: float, knee: float, alpha: float):
    """The opening the flow line sees for the reed's own ``s`` (R1, non-physical probes): the
    depth limiter, S0_tip - L lim((S0_tip - s) / L), L = depth x S0_tip, below rest only
    (lim = tanh, or the n-norm with ``knee`` n); then every swing about S0_tip x ``alpha``; the
    lot ramped in by ``rf``."""
    sa = s
    if depth > 0 and s < s0_tip:
        ll = depth * s0_tip
        x = (s0_tip - s) / ll
        lim = math.tanh(x) if knee <= 0 else x / (1 + x**knee) ** (1 / knee)
        sa = s0_tip - ll * lim
    if alpha != 1.0:
        sa = s0_tip + alpha * (sa - s0_tip)
    return s + rf * (sa - s)


MU_AIR = 1.81e-5  # Pa s, air at 20 C (any table)
SLIT_W_M = 5.5e-3  # the tip's slit, Almeida et al. 2002 Fig. 11: 5.3-5.9 mm (oboe_source.SLIT_W_M)
# The water film between the blades (the hook ``wf``). A film WF_HW thick on each blade's inner face
# over the tip's last WF_LW; when the mean gap h = S / SLIT_W falls under 2 WF_HW the films bridge,
# the liquid spreading over L_f = 2 WF_HW WF_LW / h (<= WF_LMAX) as the gap shrinks. The bridge
# pulls the blades together with Laplace's pressure 2 gamma / h over SLIT_W x L_f (contact
# angle 0 on wet cane: provisional) and resists their motion as Reynolds' squeeze film,
# F = mu L_f^3 dS/dt / h^3 (both ends open; it is also Stefan's adhesion on opening); it ruptures
# once h > WF_RUP x 2 WF_HW
# and blocks WF_BLOCK of the slit's flow while it stands. h floors at WF_HR, the cane's roughness
# (provisional, model knowledge: 2-5 um). Forces enter the area law as the uniform pressure giving
# the same tip deflection: WF_G Pa per N, a load over the tip's last 1 mm on ``oboe_blade.Beam``
# (kappa fitted to Almeida's k_s; 1.80e4 at 0.5 mm, 1.65e4 at 2 mm).
WF_GAMMA = 0.072  # N/m, water at 25 C (CRC Handbook); saliva is lower (provisional)
WF_MU = 1.0e-3  # Pa s, water at 20 C (CRC Handbook); 0.72e-3 at 35 C
# Pa / N: design: computed (oboe_blade.Beam, kappa 20.787, load over the tip's last 1 mm)
WF_G = 1.75e4


def visc_k(l_m: float) -> float:
    """A slit of width w, height se / w, length l: Poiseuille's R = 12 mu l w^2 / se^3."""
    return 12 * MU_AIR * l_m * SLIT_W_M**2


# The flow's solve with the slit's viscosity (R_v = VISC_K / se^3 in series) and the jet's inertia
# (unsteady Bernoulli: rho l dv/dt = dp - rho / 2 v|v| g - R_v se v, U = se v, the jet's velocity
# v a state that a shut slit resets): both implicit with the staple's node, as the reference's.
_SOLVE_OLD = NL.join([
    "        if se > 1e-13 and d != 0:",
    "            inv_s2 = 1.0 / (se * se)",
    "            gq = max(inv_s2 - inv_sc2, RECOVERY_FLOOR * inv_s2) if d > 0 else inv_s2",
    "            aa = 0.5 * RHO * gq",
    "            qr = math.copysign("
    "2 * abs(d) / (kp0 + math.sqrt(kp0 * kp0 + 4 * aa * abs(d))), d)",
    "            dpc = 0.5 * RHO * qr * abs(qr) * inv_s2",
    "        else:",
    "            qr = 0.0",
    "            dpc = d",
]) + NL  # fmt: skip
_SOLVE_NEW = NL.join([
    "        rv = VISC_K * rf / (se * se * se) if VISC_K > 0 and se > 1e-13 else 0.0",
    "        jl = JI_L * rf",
    "        if jl > 0:",
    "            if se > 1e-13:",
    "                cc = d + RHO * jl * v_jet / dt",
    "                g_ = max(1.0 - inv_sc2 * se * se, RECOVERY_FLOOR) if cc > 0 else 1.0",
    "                aa = 0.5 * RHO * g_",
    "                bb = RHO * jl / dt + (kp0 + rv + kpm_) * se",
    "                v_jet = math.copysign("
    "2 * abs(cc) / (bb + math.sqrt(bb * bb + 4 * aa * abs(cc))), cc)",
    "                qr = se * v_jet",
    "                dpc = 0.5 * RHO * v_jet * abs(v_jet) + VISC_SHARE * rv * qr",
    "            else:",
    "                v_jet = 0.0",
    "                qr = 0.0",
    "                dpc = d",
    "        elif se > 1e-13 and d != 0:",
    "            inv_s2 = 1.0 / (se * se)",
    "            gq = max(inv_s2 - inv_sc2, RECOVERY_FLOOR * inv_s2) if d > 0 else inv_s2",
    "            aa = 0.5 * RHO * gq",
    "            kk = kp0 + rv + kpm_",
    "            qr = math.copysign("
    "2 * abs(d) / (kk + math.sqrt(kk * kk + 4 * aa * abs(d))), d)",
    "            dpc = 0.5 * RHO * qr * abs(qr) * inv_s2 + VISC_SHARE * rv * qr",
    "        else:",
    "            qr = 0.0",
    "            dpc = d",
]) + NL  # fmt: skip


_REED_LINE = "        # The reed, from the constriction's pressure difference at step i." + NL
# The player's airway (the hook ``tr``): air.simulate's tract, line for line, at the oboe's reed.
_TR_SETUP = """    if TRACT is not None:  # the airway: the bore's scheme on its areas
        at = np.asarray(TRACT.area_m2)
        nt = at.size
        vol_t = at * dx
        vol_t[0] /= 2
        vol_t[-1] /= 2
        kpt = dt * RHO * C * C / vol_t
        at_half = 0.5 * (at[1:] + at[:-1])
        scale_t = LOSS_REF_RADIUS_M / np.sqrt(at_half / math.pi)
        a0_t = COURANT * alpha0 * dx * scale_t
        c0_t = (1 - a0_t) / (1 + a0_t)
        c1_t = COURANT / (RHO * C / at_half * (1 + a0_t))
        c2_t = 2 * COURANT * dx * alpha_k[:, None] * scale_t[None, :] / (1 + a0_t)[None, :]
        wm_t, wr_t, wk_t = tract_wall_constants()
        wall_a = tract_wall_area(TRACT)
        k_hold = 1 - math.exp(-2 * math.pi * TRACT.hold_hz * dt)
        pt = np.zeros(nt)
        qt = np.zeros(nt - 1)
        mt = np.zeros((len(LOSS_CORNERS_HZ), nt - 1))
        wv = np.zeros(nt)
        wy = np.zeros(nt)
        ug = ug_lp = 0.0
    kpm_ = 0.0
    out_mouth = np.zeros(ctl.mouth_pa.size)
"""
_TR_STEP = """        if TRACT is not None:  # the airway's flows and walls at step i
            dqt = qt - mt
            mt += km * dqt
            qt *= c0_t
            qt -= c1_t * (pt[1:] - pt[:-1])
            qt -= (c2_t * dqt).sum(axis=0)
            ug = (TRACT.glottis_l * ug / dt + pm_arr[i] - pt[0] + TRACT.glottis_r * ug_lp) / (
                TRACT.glottis_l / dt + TRACT.glottis_r)
            ug_lp += k_hold * (ug - ug_lp)
            wv = (wv + dt / wm_t * (pt - wk_t * wy)) / (1 + dt * wr_t / wm_t)
            wy += dt * wv
            u_wall = wall_a * wv
"""
_TR_MOUTH = """        if TRACT is not None:  # the mouth node loses the reed's flow, implicit too
            pt[0] += kpt[0] * (ug - qt[0] - u_wall[0])
            pt[1:-1] -= kpt[1:-1] * (qt[1:] - qt[:-1] + u_wall[1:-1])
            base_m = pt[-1] + kpt[-1] * (qt[-1] - u_wall[-1])
            kpm_ = kpt[-1]
            d = base_m - base
        else:
            d = pm - base
"""


def edge_src() -> str:
    """``double_reed.simulate``'s source with the hooks (HOOKS_OFF: off) inserted. ``RAMP_T``
    (t0, t1) s: every hook's strength ramps in linearly from 0 at t0 to full at t1 (None: full
    throughout)."""
    import inspect

    src = inspect.getsource(dr.simulate)
    reps = [
        ("    kp0 = float(kp[0])" + NL,
         "    kp0 = float(kp[0])" + NL
         + "    se_lp = 0.0" + NL + "    dpc_f = 0.0" + NL + "    v_jet = 0.0" + NL
         + "    wf_b = 0" + NL + "    qr = 0.0" + NL
         + "    r_t0, r_t1 = RAMP_T if RAMP_T is not None else (-1.0, 0.0)" + NL),
        ("        # The reed, from the constriction's pressure difference at step i." + NL,
         "        # The reed, from the constriction's pressure difference at step i." + NL
         + "        rf = min(max((i * dt - r_t0) / (r_t1 - r_t0), 0.0), 1.0)" + NL),
        ("        force = -(w2 / ks) * dpc - w2 * (s - s0_tip)" + NL,
         "        if DP_TAU > 0 and rf > 0:" + NL
         + "            dpc_f += (1 - math.exp(-dt / (DP_TAU * rf))) * (dpc - dpc_f)" + NL
         + "        else:" + NL + "            dpc_f = dpc" + NL
         + "        if FA_SHARE > 0:" + NL
         + "            dpc_f = dpc_f - FA_SHARE * rf * 0.5 * RHO * qr * abs(qr) * inv_sc2" + NL
         + "        force = -(w2 / ks) * dpc_f - w2 * (s - s0_tip)" + NL
         + "        if KP_K != 1.0 and s < s0_tip:" + NL
         + "            sr_ = max(s / s0_tip, 1e-3)" + NL
         + "            force += rf * w2 * ((s - s0_tip) + s0_tip * (1.0 - sr_ ** (1.0 / KP_K)))"
         + NL
         + "        if PW_B > 0.0 and s < s0_tip:" + NL
         + "            x_ = 1.0 - s / s0_tip" + NL
         + "            g_ = x_**PW_B if x_ > 0.02 else 0.02**PW_B * x_ / 0.02" + NL
         + "            force += rf * w2 * ((s - s0_tip) + s0_tip * g_)" + NL
         + "        if VE_K0 != 1.0:" + NL
         + "            force += rf * w2 * (1.0 - VE_K0) * (s - s0_tip)" + NL
         + "        for j_ in range(ve_n):" + NL
         + "            force -= rf * w2 * VE_A[j_] * (s - ve_z[j_])" + NL),
        ("        s_prev, s = s, s_new" + NL,
         "        s_prev, s = s, s_new" + NL
         + "        for j_ in range(ve_n):" + NL
         + "            ve_z[j_] += ve_c[j_] * (s - ve_z[j_])" + NL),
        ("    s = s_prev = float(s0_arr[0]) * (1.0 - SIDE_SHARE)" + NL,
         "    s = s_prev = float(s0_arr[0]) * (1.0 - SIDE_SHARE)" + NL
         + "    ve_n = len(VE_A)" + NL
         + "    ve_z = [s] * ve_n" + NL
         + "    ve_c = [1.0 - math.exp(-dt / t_) for t_ in VE_TAU]" + NL),
        ("        if s < 0:" + NL + "            force -= w2_c * s" + NL
         + "            g += g_c" + NL,
         "        if s < 0 and NO_WALL == 0:" + NL + "            force -= w2_c * s" + NL
         + "            g += g_c" + NL
         + "        if SC_K > 0:" + NL
         + "            sc_ = SC_AT * s0_tip" + NL
         + "            if s < sc_:" + NL
         + "                pen_ = (sc_ - s) / sc_" + NL
         + "                force += rf * w2 * SC_K * sc_ * pen_ ** SC_N" + NL
         + "                g += rf * SC_G * pen_" + NL
         + "        if SQ_G > 0:" + NL
         + "            hn_ = max(s / s0_tip, 1e-6)" + NL
         + "            g += rf * min(SQ_G * (SQ_H / hn_) ** 3, SQ_GMAX)" + NL
         + "        if WF_HW > 0 and rf > 0:" + NL
         + "            hw_ = max(s / SLIT_W_M, WF_HR)" + NL
         + "            if wf_b == 0 and hw_ < 2 * WF_HW:" + NL
         + "                wf_b = 1" + NL
         + "            elif wf_b == 1 and hw_ > WF_RUP * 2 * WF_HW:" + NL
         + "                wf_b = 0" + NL
         + "            if wf_b:" + NL
         + "                lf_ = min(2 * WF_HW * WF_LW / hw_, WF_LMAX)" + NL
         + "                force -= (rf * WF_CAP * (w2 / ks) * WF_G" + NL
         + "                          * (2 * WF_GAMMA / hw_) * SLIT_W_M * lf_)" + NL
         + "                g += rf * WF_SQ * (w2 / ks) * WF_G * WF_MU * lf_ ** 3 / hw_ ** 3" + NL),
        ("        if SIDE_SHARE > 0:" + NL + "            se += side_area(s0, dpc, ks, tg)" + NL,
         "        if SIDE_SHARE > 0:" + NL + "            se += side_area(s0, dpc, ks, tg)" + NL
         + "        if SD_A > 0:" + NL
         + "            se += rf * SD_A * max(1.0 - dpc / SD_P, 0.0) * max(1.0 - tg, 0.0)" + NL
         + "        if SDR_SHARE > 0:" + NL
         + "            se += rf * SDR_SHARE * s0 * max(1.0 - dpc / (SDR_PFAC * s0 * ks), 0.0)"
         + " * max(1.0 - tg, 0.0)" + NL
         + "        if LP_TAU > 0 and rf > 0:" + NL
         + "            se_lp += (1 - math.exp(-dt / (LP_TAU * rf))) * (se - se_lp)" + NL
         + "            se = se_lp" + NL
         + "        else:" + NL + "            se_lp = se" + NL
         + "        if wf_b:" + NL + "            se *= 1.0 - rf * WF_BLOCK" + NL
         + "        se_slit = se" + NL
         + "        if LK_SHARE > 0:" + NL
         + "            se = se + LK_SHARE * s0 * max(1.0 - tg, 0.0)" + NL),
        (_SOLVE_OLD, _SOLVE_NEW),
        ("        out_s[i] = max(se, 0.0)" + NL,
         "        if XL_D > 0 or XS_A != 1.0:" + NL
         + "            out_s[i] = max(se_own, 0.0)" + NL
         + "        else:" + NL
         + "            out_s[i] = max(se_slit, 0.0)" + NL
         + "        out_air[i] = max(se_slit, 0.0)" + NL),
        ("        se = s * s / (s + sm * s0) if s > 0 else 0.0" + NL,
         "        se = s * s / (s + sm * s0) if s > 0 else 0.0" + NL
         + "        se_own = se" + NL
         + "        if XL_D > 0 or XS_A != 1.0:" + NL
         + "            sa_ = air_opening(s, s0_tip, rf, XL_D, XL_N, XS_A)" + NL
         + "            se = sa_ * sa_ / (sa_ + sm * s0) if sa_ > 0 else 0.0" + NL
         + "        if AN_N != 1.0 and 0 < s < s0_tip:" + NL
         + "            sa_ = s + rf * (s0_tip * (s / s0_tip) ** AN_N - s)" + NL
         + "            se = sa_ * sa_ / (sa_ + sm * s0)" + NL
         + "        if GOD_S is not None:" + NL
         + "            se = GOD_S[i]" + NL
         + "        if GOD_PUPPET is not None:" + NL
         + "            se = GOD_PUPPET.step(i, s, se, p[0])" + NL),
        ("        p[0] = base + kp0 * qr" + NL,
         "        if GOD_Q is not None:" + NL
         + "            qr = GOD_Q[i]" + NL
         + "            dpc = d - kp0 * qr" + NL
         + "        p[0] = base + kp0 * qr" + NL),
        ("    out_s = np.zeros(n)" + NL, "    out_s = np.zeros(n)" + NL
         + "    out_air = np.zeros(n)" + NL),
        ('"reed": out_s, "flow": out_q}',
         '"reed": out_s, "flow": out_q, "air": out_air, "mouth": out_mouth}'),
        ("    g_rad = 1.0 / (ah / (RHO * C) + dt / l_out)" + NL,
         "    g_rad = 1.0 / (ah / (RHO * C * HR_X) + dt / l_out)" + NL),
        ("    alpha0, alpha_k = loss_terms()" + NL,
         "    alpha0, alpha_k = loss_terms()" + NL
         + "    alpha_k = alpha_k * np.asarray(HF_X, dtype=float)" + NL),
        ("    n = ctl.mouth_pa.size" + NL, _TR_SETUP + "    n = ctl.mouth_pa.size" + NL),
        (_REED_LINE, _TR_STEP + _REED_LINE),
        ("        d = pm - base" + NL, _TR_MOUTH),
        ("        out_flow[i] = bell_out + u.sum()" + NL,
         "        if TRACT is not None:" + NL
         + "            pt[-1] = base_m - kpm_ * qr" + NL
         + "            out_mouth[i] = pt[-1]" + NL
         + "        out_flow[i] = bell_out + u.sum()" + NL),
        ("    scale = LOSS_REF_RADIUS_M / r_half" + NL,
         "    scale = LOSS_REF_RADIUS_M / r_half" + NL
         + "    if LX_F != 1.0:" + NL
         + "        scale = scale * np.where(x_node[:-1] + dx / 2 < LX_L, LX_F, 1.0)" + NL),
    ]  # fmt: skip
    for a, b in reps:
        assert src.count(a) == 1, a
        src = src.replace(a, b)
    return src


_COMPILED = None


def edge_simulate(bore, ctl, reed, hooks: dict, player=None) -> dict:
    """The patched reference with ``hooks`` (missing: off); ``player``: ``double_reed.simulate``'s
    (None: none, as before)."""
    global _COMPILED
    if _COMPILED is None:
        _COMPILED = compile(edge_src(), "<edge simulate>", "exec")
    ns = dict(vars(dr))
    ns.update(HOOKS_OFF)
    from tutti.woodwind import tract as tr_

    ns.update(SLIT_W_M=SLIT_W_M, WF_GAMMA=WF_GAMMA, WF_MU=WF_MU, WF_G=WF_G, air_opening=air_opening)
    ns.update(tract_wall_constants=tr_.wall_constants, tract_wall_area=tr_.wall_area_m2)
    ns.update(hooks)
    exec(_COMPILED, ns)
    if player is None:
        return ns["simulate"](bore, ctl, reed)
    return ns["simulate"](bore, ctl, reed, player=player)


def parse_variant(name: str) -> tuple[dict, dict]:
    """A variant's name -> (hooks, control factors)."""
    hooks, fac = {}, {}
    if name == "today":
        return hooks, fac
    name, _, ramp_s = name.partition("@")
    if ramp_s:
        t0, t1 = (float(x) for x in ramp_s.split("-"))
        hooks["RAMP_T"] = (t0, t1)
    for part in name.split("+"):
        key, _, vals = part.partition(":")
        v = [float(x) for x in vals.split(",")] if vals and key != "tr" else []
        if key == "lp":
            hooks["LP_TAU"] = v[0] * 1e-3
        elif key == "dp":
            hooks["DP_TAU"] = v[0] * 1e-3
        elif key == "sq":
            hooks["SQ_G"], hooks["SQ_H"] = v[0], v[1]
            if len(v) > 2:
                hooks["SQ_GMAX"] = v[2]
        elif key == "sc":
            hooks["SC_K"], hooks["SC_AT"] = v[0], v[1]
            if len(v) > 2:
                hooks["SC_N"] = v[2]
            if len(v) > 3:
                hooks["SC_G"] = v[3]
        elif key == "nw":
            hooks["NO_WALL"] = v[0] if v else 1.0
        elif key == "vs":
            hooks["VISC_K"] = visc_k(v[0] * 1e-3)
            if len(v) > 1:
                hooks["VISC_SHARE"] = v[1]
        elif key == "lx":
            hooks["LX_F"], hooks["LX_L"] = v[0], v[1] * 1e-3
        elif key == "ji":
            hooks["JI_L"] = v[0] * 1e-3
        elif key == "lk":
            hooks["LK_SHARE"] = v[0]
        elif key == "xl":
            hooks["XL_D"] = v[0]
            if len(v) > 1:
                hooks["XL_N"] = v[1]
        elif key == "xs":
            hooks["XS_A"] = v[0]
        elif key == "fa":
            hooks["FA_SHARE"] = v[0]
        elif key == "kp":
            hooks["KP_K"] = v[0]
        elif key == "pw":
            hooks["PW_B"] = v[0]
        elif key == "cp":  # the staple's recovery coefficient (double_reed.C_P, 0.8)
            hooks["C_P"] = v[0]
        elif key == "tr":
            # tr:1 (Story's adult male tract for the vowel /ɔ/, as the clarinet's), tr:1,<vowel>
            from tutti.woodwind import tract as tr_

            hooks["TRACT"] = tr_.from_story(vals.split(",")[1] if "," in vals else "ɔ")
        elif key == "hr":
            hooks["HR_X"] = v[0]
        elif key == "hf":
            # hf:x (the 3 kHz corner) or hf:x150,x700,x3000
            hooks["HF_X"] = (1.0, 1.0, v[0]) if len(v) == 1 else tuple(v)
        elif key == "ve":
            # ve:k0[,a1,tau1_ms,a2,tau2_ms,...]
            hooks["VE_K0"] = v[0]
            hooks["VE_A"] = tuple(v[1::2])
            hooks["VE_TAU"] = tuple(x * 1e-3 for x in v[2::2])
            if len(hooks["VE_A"]) != len(hooks["VE_TAU"]):
                raise ValueError(f"ve wants k0 then (a, tau_ms) pairs: {name!r}")
        elif key == "an":
            hooks["AN_N"] = v[0]
        elif key == "sd":
            hooks["SD_A"], hooks["SD_P"] = v[0] * 1e-6, v[1] * 1e3
        elif key == "sdr":
            hooks["SDR_SHARE"], hooks["SDR_PFAC"] = v[0], v[1]
        elif key == "wf":
            # wf:hw_um,lw_mm[,hr_um,block,cap,sq,rup]
            hooks["WF_HW"], hooks["WF_LW"] = v[0] * 1e-6, v[1] * 1e-3
            for k_, x_, sc_ in zip(("WF_HR", "WF_BLOCK", "WF_CAP", "WF_SQ", "WF_RUP"), v[2:],
                                   (1e-6, 1.0, 1.0, 1.0, 1.0), strict=False):  # fmt: skip
                hooks[k_] = x_ * sc_
        elif key == "ch":
            fac["ch"] = (v[0] * 1e-3, v[1] * 1e-6, v[2] if len(v) > 2 else 1.0)
        elif key in ("fr", "dm", "pm", "ks", "br", "vol", "sm"):
            fac[key] = v[0]
        else:
            raise ValueError(f"unknown hook {key!r} in {name!r}")
    return hooks, fac


def with_channel(bore, reed, l_m: float, a_m2: float, vol_share: float = 1.0):
    """(d) The reed's channel as a duct: ``l_m`` of area ``a_m2`` ahead of the staple (its last 40 %
    tapering into the staple's top), the lumped volume reduced by ``vol_share`` x the duct's own
    volume (the lumped volume stands in for the channel's compliance)."""
    import dataclasses

    r_ch = math.sqrt(a_m2 / math.pi)
    xs = (0.0, 0.6 * l_m) + tuple(x + l_m for x in bore.profile_x_m)
    rs = (r_ch, r_ch) + tuple(bore.profile_r_m)
    duct_v = a_m2 * 0.6 * l_m + 0.4 * l_m * math.pi * (r_ch**2 + r_ch * rs[2] + rs[2] ** 2) / 3
    nb = dataclasses.replace(
        bore,
        length_m=bore.length_m + l_m,
        profile_x_m=xs,
        profile_r_m=rs,
        hole_x_m=tuple(x + l_m for x in bore.hole_x_m),
    )
    vol = max(reed.volume_m3 - vol_share * duct_v, 1e-9)
    return nb, dataclasses.replace(reed, volume_m3=vol)


def held(geo, m: int, seed: int = 1, vel: float = MF, seconds: float = HELD_S):
    """``oboe_darkness.held_ctl`` with the seed free: a tongued note held ``seconds`` (1.8 s),
    every embouchure array filled."""
    ev = [air.Event(0.05, m, True, vel), air.Event(seconds - 0.1, m, False)]
    ctl = od.perform(geo, ev, seconds, seed=seed)
    n = ctl.mouth_pa.size
    for k, f in (
        ("reed_hz", lambda: geo.embouchure_at(m, vel)),
        ("p_m_pa", lambda: geo.lip_pressure_at(m, vel)),
        ("damping_s", lambda: geo.damping_at(m, vel)),
        ("smooth_s", lambda: geo.smoothing_at(m, vel)),
        ("k_s_pa_m2", lambda: geo.stiffness_at(m)),
    ):
        if getattr(ctl, k) is None:
            setattr(ctl, k, np.full(n, f()))
    for k in ("reed_hz", "p_m_pa", "damping_s", "smooth_s", "k_s_pa_m2", "mouth_pa"):
        setattr(ctl, k, np.array(getattr(ctl, k), dtype=float))
    return ctl


def run(note: str, variant: str, seed: int = 1, vel: float = MF,
        seconds: float = HELD_S, player=None) -> tuple[dict, object, object]:  # fmt: skip
    """One held note with a variant: (out, ctl, the reed's rest opening S0 m^2)."""
    import dataclasses

    hooks, fac = parse_variant(variant)
    geo = od.main_oboe()
    m = ob.midi_of(note)
    ctl = held(geo, m, seed, vel, seconds)
    n = ctl.mouth_pa.size
    t0, t1 = hooks.get("RAMP_T") or (-1.0, 0.0)
    u = np.clip((np.arange(n) / FS - t0) / (t1 - t0), 0.0, 1.0)
    for k, attr in (("fr", "reed_hz"), ("dm", "damping_s"), ("pm", "p_m_pa"), ("ks", "k_s_pa_m2"),
                    ("br", "mouth_pa"), ("sm", "smooth_s")):  # fmt: skip
        if k in fac:
            setattr(ctl, attr, getattr(ctl, attr) * fac[k] ** u)
    reed = geo.reed()
    if "vol" in fac:
        reed = dataclasses.replace(reed, volume_m3=reed.volume_m3 * fac["vol"])
    bore = geo.bore()
    if "ch" in fac:
        bore, reed = with_channel(bore, reed, *fac["ch"])
    keep = dr.SMOOTH_S, dr.HOLE_VISCOUS
    if geo.smooth_s is not None:
        dr.SMOOTH_S = geo.smooth_s
    if geo.hole_viscous is not None:
        dr.HOLE_VISCOUS = geo.hole_viscous
    try:
        out = edge_simulate(bore, ctl, reed, hooks, player)
    finally:
        dr.SMOOTH_S, dr.HOLE_VISCOUS = keep
    s0 = float(np.median(ctl.p_m_pa / ctl.k_s_pa_m2))
    return out, ctl, s0


# --- scoring ----------------------------------------------------------------------------------


def _r(v, nd=2):
    return None if v is None or not np.isfinite(v) else round(float(v), nd)


def lufs(x: np.ndarray) -> float:
    import pyloudnorm
    from scipy import signal

    y = signal.resample_poly(x, 1, 2)
    return float(pyloudnorm.Meter(48000).integrated_loudness(y))


def top_of(power: np.ndarray, fk: np.ndarray) -> float:
    return 10 * np.log10(power[fk >= 4000].sum() / power.sum())


def mid_of(power: np.ndarray, fk: np.ndarray) -> float:
    return 10 * np.log10(power[(fk >= 1500) & (fk < 4000)].sum() / power.sum())


def score(out: dict, s0: float, note: str, a0: float = A0) -> dict:
    """The run's held stretch: does it speak and at what pitch / level; its flow's closing edge
    (``fit_pulse``'s fall and softening, ``shape_stats``' steepest fall and flat bottom), the shut
    share, the radiated top (the 4-16 kHz share of the harmonics, frame-wise f0)."""
    from oboe_emitter import align, coherent, fit_pulse, period, shape_stats

    m = ob.midi_of(note)
    f_note = air.hz(m)
    n_h = int(16_000 // f_note)
    i0, i1 = int(a0 * FS), int(A1 * FS)
    rad = out["radiated"][i0:i1]
    flow = out["flow"][i0:i1]
    rms = float(np.sqrt(np.mean(rad**2)))
    if not np.isfinite(rms) or 20 * np.log10(rms + 1e-30) < SILENT_DB:
        return {"speaks": False, "level_db": _r(20 * np.log10(rms + 1e-30), 1)}
    # the pitch, unconstrained (YIN over the stretch): the register it plays in
    _t, fy, _e = air.yin_track(rad, FS, fmin=0.4 * f_note, fmax=2.6 * f_note)
    voiced = np.isfinite(fy)
    f_yin = float(np.median(fy[voiced])) if voiced.any() else float("nan")
    guess = f_yin if np.isfinite(f_yin) and abs(1200 * math.log2(f_yin / f_note)) < 150 else f_note
    uf, f0s = coherent(flow, FS, guess, n_h)
    pr, _ = coherent(rad, FS, guess, n_h)
    f0 = float(np.median(f0s))
    fk = f0 * np.arange(1, n_h + 1)
    u_pow = np.mean(np.abs(uf) ** 2, axis=0)
    p_pow = np.mean(np.abs(pr) ** 2, axis=0)
    # the spectrum's strongest peak below 1.2 kHz vs f0 (a capture or an octave reads here)
    seg = rad - rad.mean()
    sp = np.abs(np.fft.rfft(seg * np.hanning(seg.size)))
    fr = np.fft.rfftfreq(seg.size, 1 / FS)
    band = (fr > 0.6 * f_note) & (fr < 1200)
    f_peak = float(fr[band][np.argmax(sp[band])])
    u_ac = period(align(uf))
    fit = fit_pulse(u_pow, f0)
    reed = out["reed"][i0:i1]
    air_s = out["air"][i0:i1] if "air" in out else reed
    # coherence: how much of the radiated power is the frozen period (a warble / breaks lower it)
    k_ = np.arange(1, n_h + 1)
    rot = pr * np.exp(-1j * k_[None, :] * np.angle(pr[:, :1]))
    coh = float(np.sum(np.abs(rot.mean(axis=0)) ** 2) / np.sum(p_pow))
    return {
        "speaks": True,
        "f0": _r(f0, 2),
        "cents": _r(1200 * math.log2(f_yin / f_note), 1) if np.isfinite(f_yin) else None,
        "voiced": _r(float(voiced.mean()), 2),
        "f_peak": _r(f_peak, 1),
        "level_db": _r(20 * np.log10(rms), 2),
        # level measures that don't count the top: the radiated harmonics under 1 kHz, the flow's
        # fundamental, and the loudness (K-weighted, ITU-R BS.1770 via pyloudnorm, at 48 kHz)
        "low_db": _r(10 * np.log10(p_pow[fk < 1000].sum() + 1e-30), 2),
        "h1_flow_db": _r(10 * np.log10(u_pow[0] + 1e-30) + 120, 2),
        "lufs": _r(lufs(rad), 2),
        "top": _r(top_of(p_pow, fk), 1),
        "mid": _r(mid_of(p_pow, fk), 1),
        "flow_top": _r(top_of(u_pow, fk), 1),
        "fall_ms": fit["fall_ms"],
        "ta_ms": fit["ta_ms"],
        "fit_misfit_db": fit["rms_db"],
        "tp": fit["tp"],
        **shape_stats(u_ac),
        "shut": _r(float(np.mean(reed < 0.02 * s0)), 3),
        "reed_min": _r(float(np.percentile(reed, 1) / s0), 3),
        # what the flow line sees (the air hooks ``xl`` / ``xs``; else the slit as the reed's)
        "air_shut": _r(float(np.mean(air_s < 0.02 * s0)), 3),
        "air_min": _r(float(np.percentile(air_s, 1) / s0), 3),
        "coherence": _r(coh, 3),
    }


def references(notes) -> dict:
    """The players' scores from last session's files plus their radiated top by ``score``'s
    measure (Iowa mf / Philharmonia mf, frame-wise f0)."""
    from oboe_emitter import coherent
    from oboe_emitter import references as refs

    em = json.loads((EMIT / "emitter.json").read_text("utf-8"))
    pu = json.loads((EMIT / "pulses.json").read_text("utf-8"))
    res = {}
    for note in notes:
        m = ob.midi_of(note)
        f_note = air.hz(m)
        n_h = int(16_000 // f_note)
        row = {}
        rr = refs(note, m)
        for who in ("model", "iowa_mf", "iowa_ff", "phil_mf", "phil_ff"):
            e = em.get(note, {}).get(who)
            p = pu.get(note, {}).get(who)
            if e is None or p is None:
                continue
            r = {"fall_ms": p["pulse"]["fall_ms"], "ta_ms": p["pulse"]["ta_ms"]} | e["shape"]
            if who in rr:
                x, fs = rr[who]
                pr, f0r = coherent(x, fs, f_note, n_h)
                fk = float(np.median(f0r)) * np.arange(1, n_h + 1)
                pw = np.mean(np.abs(pr) ** 2, axis=0)
                r["top"] = _r(top_of(pw, fk), 1)
                r["mid"] = _r(mid_of(pw, fk), 1)
            row[who] = r
        res[note] = row
    return res


def window_start(variant: str) -> float:
    """The analysed stretch starts at A0, or 0.25 s after a ramp's end."""
    _n, _, r = variant.partition("@")
    return max(A0, float(r.split("-")[1]) + 0.25) if r else A0


def describe_words(out: dict, note: str) -> list[str]:
    from tutti.woodwind import describe as ds

    d = ds.describe(out["radiated"], FS, ob.midi_of(note), 0.0, HELD_S - 0.15)
    return sorted({s["word"] for s in d["segments"]})


def _job(args) -> dict:
    note, variant, seed, words = args
    try:
        out, _ctl, s0 = run(note, variant, seed)
        row = {"note": note, "variant": variant, "seed": seed} | score(
            out, s0, note, window_start(variant)
        )
        if words and row.get("speaks"):
            row["words"] = describe_words(out, note)
    except Exception as e:  # noqa: BLE001 (a probe: report and go on)
        row = {"note": note, "variant": variant, "seed": seed, "error": repr(e)}
    return row


def _pool_map(jobs, workers: int):
    from multiprocessing import get_context

    with get_context("spawn").Pool(workers, initializer=_init_worker) as pool:
        yield from pool.imap_unordered(_job, jobs)


def _init_worker():
    import os

    os.environ["OPENBLAS_NUM_THREADS"] = "1"


FMT_KEYS = (
    "cents",
    "voiced",
    "level_db",
    "low_db",
    "h1_flow_db",
    "lufs",
    "top",
    "mid",
    "flow_top",
    "fall_ms",
    "ta_ms",
    "steepest_fall",
    "near_min",
    "shut",
    "reed_min",
    "coherence",
)


def fmt_row(r: dict) -> str:
    if "error" in r:
        return f"  {r['variant']:34s} s{r['seed']} ERROR {r['error'][:80]}"
    if not r.get("speaks"):
        return f"  {r['variant']:34s} s{r['seed']} SILENT {r.get('level_db')}"
    cells = " ".join(f"{k.split('_')[0][:5]} {r[k]}" for k in FMT_KEYS if r.get(k) is not None)
    w = r.get("words")
    return f"  {r['variant']:34s} s{r['seed']} {cells}" + (f" {w}" if w else "")


def screen(a) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    seeds = a.seeds
    jobs = [(n, v, s, a.words) for n in a.notes for v in a.variants for s in seeds]
    path = OUT / a.out
    old = json.loads(path.read_text("utf-8")) if path.exists() and a.append else []
    rows = []
    for row in _pool_map(jobs, a.workers):
        rows.append(row)
        print(f"{row['note']:4s}" + fmt_row(row), flush=True)
    keyed = {(r["note"], r["variant"], r["seed"]): r for r in old}
    keyed.update({(r["note"], r["variant"], r["seed"]): r for r in rows})
    path.write_text(json.dumps(list(keyed.values()), indent=1), "utf-8")


def refs_cmd(a) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    res = references(a.notes)
    for note, row in res.items():
        print(f"== {note}")
        for who, r in row.items():
            print(f"  {who:8s} " + " ".join(f"{k} {v}" for k, v in r.items()))
    (OUT / "references.json").write_text(json.dumps(res, indent=1), "utf-8")


TABLE_KEYS = ("cents", "h1_flow_db", "lufs", "top", "mid", "fall_ms", "steepest_fall", "near_min",
              "shut", "coherence", "voiced")  # fmt: skip


def table(a) -> None:
    """A screen's JSON as a markdown table: per note and variant, the median over seeds (the
    range where the seeds spread), the describer's words, and the players' rows (``refs``)."""
    rows = json.loads((OUT / a.src).read_text("utf-8"))
    refs = json.loads((OUT / "references.json").read_text("utf-8"))
    hdr = ["note", "variant", "speaks", *(k.split("_")[0] for k in TABLE_KEYS), "words"]
    lines = ["| " + " | ".join(hdr) + " |", "|" + "---|" * len(hdr)]
    seen = []
    for r in rows:
        if (r["note"], r["variant"]) not in seen:
            seen.append((r["note"], r["variant"]))
    for note in dict.fromkeys(n for n, _v in seen):
        for who in ("iowa_mf", "phil_mf"):
            p = refs.get(note, {}).get(who, {})
            cells = [str(p.get(k, "")) for k in TABLE_KEYS]
            lines.append(f"| {note} | *{who}* | | " + " | ".join(cells) + " | |")
        for n_, v in seen:
            if n_ != note:
                continue
            grp = [r for r in rows if r["note"] == note and r["variant"] == v]
            ok = [r for r in grp if r.get("speaks")]
            cells = []
            for k in TABLE_KEYS:
                xs = sorted(r[k] for r in ok if r.get(k) is not None)
                if not xs:
                    cells.append("")
                    continue
                med = round(float(np.median(xs)), 3)
                spread = xs[-1] - xs[0]
                big = spread > max(0.1 * abs(med), {"cents": 3, "lufs": 1, "top": 1.5}.get(k, 0))
                cells.append(f"{med:g} ({xs[0]:g}..{xs[-1]:g})" if big else f"{med:g}")
            words = sorted({w for r in ok for w in r.get("words", [])})
            lines.append(f"| {note} | {v} | {len(ok)}/{len(grp)} | " + " | ".join(cells)
                         + f" | {' '.join(words)} |")  # fmt: skip
    print(NL.join(lines))


def check(a) -> None:
    """Every hook off (and each hook at a value that can't act) = the reference, to the last bit."""
    from tutti.woodwind import reed_rust  # noqa: F401  (the engines' build check)

    geo = od.main_oboe()
    for note in a.notes:
        m = ob.midi_of(note)
        ctl = held(geo, m)
        ref = od.simulate(geo, ctl, engine="python")
        out, _c, _s = run(note, "today")
        d = max(float(np.max(np.abs(ref[k] - out[k]))) for k in ("flow", "radiated", "reed"))
        print(f"{note}: hooks off vs double_reed.simulate, max |diff| {d:.3g}")
        assert d == 0.0


def listen(a) -> None:
    """-20 LUFS files of whole notes (attack, held, release): today's, each variant's, Iowa and
    Philharmonia mf beside them."""
    from clarinet_depth import write_wav
    from oboe_blade import write_references

    lst = OUT / a.dir
    for note in a.notes:
        tag = note.replace("#", "s")
        for k, spec in enumerate(["today=today", *a.variants]):
            label, _, v = spec.partition("=")
            if not v:
                label, v = v.replace(":", "").replace(",", "_").replace("+", "__"), label
            out, _c, _s = run(note, v)
            write_wav(lst / f"{tag}_{k}_{label}.wav", out["radiated"][int(0.05 * FS) :])
            print(f"  wrote {tag}_{k}_{label}.wav  ({v})", flush=True)
        write_references(lst, [note], dyns=("mf",))


# An invented phrase that isolates the low notes (reed_phrases' groups): tongued up, slurred down.
LOW_PHRASE = [
    [("A#3", 0.6, "t"), ("C4", 0.6, "t"), ("D4", 0.6, "t"), ("E4", 0.6, "t")],
    [("E4", 0.5, "s"), ("D4", 0.5, "s"), ("C4", 0.5, "s"), ("A#3", 1.2, "s")],
]


def phrase(a) -> None:
    """``LOW_PHRASE`` at mf with each variant (flow-side hooks only: no control factors), the
    describer's words per note, -20 LUFS files in ``listen/`` (``--dir``)."""
    from clarinet_depth import write_wav
    from reed_phrases import controls, schedule

    from tutti.woodwind import describe as ds

    lst = OUT / a.dir
    ev, notes, _sw, seconds = schedule("oboe", LOW_PHRASE, MF)
    for k, spec in enumerate(["today=today", *a.variants]):
        label, _, v = spec.partition("=")
        hooks, fac = parse_variant(v)
        if fac:
            raise ValueError(f"phrase takes flow-side hooks only, not {sorted(fac)}")
        geo, ctl = controls("oboe", ev, seconds, a.seed, [])
        keep = dr.SMOOTH_S, dr.HOLE_VISCOUS
        if geo.smooth_s is not None:
            dr.SMOOTH_S = geo.smooth_s
        if geo.hole_viscous is not None:
            dr.HOLE_VISCOUS = geo.hole_viscous
        try:
            out = edge_simulate(geo.bore(), ctl, geo.reed(), hooks)
        finally:
            dr.SMOOTH_S, dr.HOLE_VISCOUS = keep
        x = out["radiated"]
        words = []
        for m, t0, t1, _kind in notes:
            d = ds.describe(x, FS, m, t0, t1)
            words.append(f"{ob.name_of(m)}:" + "/".join(sorted({s["word"] for s in d["segments"]})))
        write_wav(lst / f"phrase_{k}_{label}.wav", x)
        print(f"  phrase_{k}_{label}.wav  ({v})  " + " ".join(words), flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split(NL)[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("check")
    p.add_argument("--notes", nargs="+", default=["A#3"])
    p = sub.add_parser("refs")
    p.add_argument("--notes", nargs="+", default=["A#3", "C4", "D4", "E4"])
    for name in ("screen",):
        p = sub.add_parser(name)
        p.add_argument("--notes", nargs="+", default=["A#3"])
        p.add_argument("--variants", nargs="+", default=["today"])
        p.add_argument("--seeds", nargs="+", type=int, default=[1])
        p.add_argument("--words", action="store_true")
        p.add_argument("--workers", type=int, default=12)
        p.add_argument("--out", default="screen.json")
        p.add_argument("--append", action="store_true")
    p = sub.add_parser("listen")
    p.add_argument("--notes", nargs="+", default=["A#3"])
    p.add_argument("--variants", nargs="+", default=[])
    p.add_argument("--dir", default="listen", help="relative to oboe_edge/")
    p = sub.add_parser("table")
    p.add_argument("--src", default="screen.json", help="a screen's JSON, relative to oboe_edge/")
    p = sub.add_parser("phrase")
    p.add_argument("--variants", nargs="+", default=[])
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--dir", default="listen", help="relative to oboe_edge/")
    a = ap.parse_args()
    cmds = {"check": check, "refs": refs_cmd, "screen": screen, "listen": listen, "table": table,
            "phrase": phrase}  # fmt: skip
    cmds[a.cmd](a)


if __name__ == "__main__":
    main()
