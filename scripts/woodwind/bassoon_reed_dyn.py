"""The reed lab's design checks (docs/fable/HANDOFF_REED_LAB.md -> docs/fable/REED_LAB_DESIGN.md):
cheap runs that rank the hypotheses before anything is built. Nothing here changes the bassoon.

``map``: the memoryless reed (today's: Grothe's static law, Bernoulli) over its two dimensionless
numbers at Bn1's breath. gamma_m = pm / pM (how far the breath is toward closing the reed) and
zeta = Zc S0 sqrt(2 / (rho pM)) (the embouchure's flow against the bore's). Per note and dynamic:
pM' = pm / gamma_m and S0' = x S0 sqrt(pM' / pM), so zeta' = x zeta_today. The question: is there
any (gamma_m, zeta) where a reed with a Grothe-form static law holds a never-shut, in-register pp
of a real pp's level and darkness on our tube? Dalmont, Gilbert & Kergomard 2000 p. 26: "with a
very tight embouchure a direct bifurcation can be observed with a saxophone".

``two``: the two-rate reed. Grothe's static law kept exactly; fast motion meets a stiffer reed. A
relaxing branch beside the spring (a Zener solid; the oboe's hook ``ve``, anchored at the static
law): restoring pressure a k (z - S), z' = (S - z) / tau, k = pM / (gamma S0). Slow (>> tau): static
law. Fast (<< tau): the stiffness x (1 + a), and (``keep_fr``) the mass x (1 + a) so the fast
resonance stays the measured one. It is the lumped form of a blade held by a lip that is a body
(a dashpot and a mass under the blade: Gazengel et al. 2007's human lips, 5.8-29 N s/m): the blade
at the lip follows slowly, the tip beyond it at once. ``open``: the static opening at the breath,
x today's S0 (``bassoon_reed_lab.nearly_shut``: pM lowered, the rest compliance kept).
The patch is ``bassoon_reed.simulate``'s source with a few lines changed (``check``: a = 0 is bit
for bit ``bassoon_reed.simulate``).

``h1`` (a variant's prefix, with or without the two-rate keys): the reed's mass on the slit's
height, not on its area. Grothe 2014 p. 73-74, Fig. 4.12: "as the reed closes, the contact points
between upper and lower reed blade converge and the width w of the reed channel diminishes"; a
lens that keeps its curvature while its height h falls has S ~ h^(3/2), his kappa. So x = h / h0 is
a linear oscillator (x'' + g x' = -(w^2 / pM) (dp - pM (1 - x)), the hard contact at x = 0) and
S = S0 x^gamma: the same static law and the same resonance at rest, but the area lands on zero
with no slope (hypothesis: the lumped form of a blade closing from its corners inward).

``l<Hz>_q<Q>`` (with ``a``): the slow branch follows the reed through a damped mass in place of
the first-order relaxation, z'' + (w_l / Q) z' + w_l^2 (z - S) = 0: the lip as a body with its own
resonance, holding the blade by its inertia above it (``reed_lip_bar.py``: on Avanzini & van
Walstijn's reed it is the lip's mass that holds the blade, not its damping).

``v<x>``: the volume lump x x (the retune). ``s<x>_c<ms>``: the embouchure starts at the static
opening x and closes to the variant's own over ``c`` ms after the tongue lets go (the attack;
provisional: model knowledge). ``p<x>``: the tongued attack's breath overshoot x x.

The magic cushion (2026-12-07, the user: invent the force that stops the reed slamming, physics
aside, and hear it; no source, no mechanism claimed). ``w<x>[_n<n>][_k1]``: a wall, an opening
pressure pM (x S0 / S)^n on the blades (capped at 8 pM; ``k1``: only while the reed closes).
``b<g>[_f<x>][_e<n>][_d0]``: a brake, the reed's damping + g x its own x (x S0 / S)^n, only while
it closes (``d0``: both ways). Both act on today's reed (area form) and are off under the tongue.
``j<x>``: a floor under the flow's area, sqrt(S^2 + (x S0)^2): the reed may shut, the air still
passes (off under the tongue).
The hysteresis as friction (2026-12-07; sourced, behind the variant's name). Grothe 2014 p. 85,
Fig. 4.20 (b): under rising pressure the lipped reed's closing pressure is higher than under
falling by "approximately 1 kPa" for any embouchure, "possibly due to friction between the
lateral contact areas of the reed blades". Our law is his falling branch (Fig. 4.22, reed_lab/
README.md). ``x<kPa>``: Coulomb friction with sticking (Karnopp's form, implicit: it can at
most stop the blades within a step) of D / 2 el(S) (el the law's 1 - (S / S0)^(1 / gamma), in
[0, 1]: the contacts grow as the reed closes; none wide open), plus a spring of the same D / 2
el(S), so that the quasi-static closing branch is (pM + D) el(S) and the opening branch is our
law, both of his branches (``H0``: the spring off, the branches pM +- D / 2 about our law;
``X1``: the friction D / 2 at every opening). ``L<x>``: Grothe's residual flow (Eq. 4.29) x x
(``BassoonReed.leak_scale``).
The attack: ``p<x>`` the breath's overshoot x x (``y<ms>``: falling over that long, 250 ms
today), ``u<ms>`` the tongue's release over that long
(4 ms today), ``r<ms>`` no tongue, the breath rising over that long. ``i1``: the reed starts
where the tongue holds it (today it starts open and the tongue shuts it at time 0: a click
before the note, 10-16 dB brighter than a dark note's held sound). ``m<ms>``: the wall grows
from nothing over that long once the tongue has let go (the note starts as today's reed).

Judged as ``bassoon_reed_lab.py``: whole notes, the reed's shut share and swing (in today's S0),
the reed pressure's rms / pm, the level re main's ff, the energy above 1 / 2 kHz against TinySOL.

    uv run python scripts/woodwind/bassoon_reed_dyn.py check
    uv run python scripts/woodwind/bassoon_reed_dyn.py map [--notes ...] [--dyns pp] [--jobs 8]
    uv run python scripts/woodwind/bassoon_reed_dyn.py two [--variants ...]
    uv run python scripts/woodwind/bassoon_reed_dyn.py summary map|two
    uv run python scripts/woodwind/bassoon_reed_dyn.py strip     # the closing across the width
    uv run python scripts/woodwind/bassoon_reed_dyn.py lips      # the lip as a body, from sources
    uv run python scripts/woodwind/bassoon_reed_dyn.py params    # today's gamma_m and zeta
    uv run python scripts/woodwind/bassoon_reed_dyn.py fric      # the friction's static branches

Writes reports/woodwind/bassoon/reed_lab/dyn_{map,two,strip}.json.
"""

from __future__ import annotations
import __future__ as _future

import argparse
import dataclasses
import inspect
import json
import math
import os
import sys
import textwrap
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402
from scipy import signal  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import bassoon_b3 as b3  # noqa: E402
import bassoon_pp_probe as ppp  # noqa: E402
import bassoon_reed_lab as lab  # noqa: E402
import bassoon_reed_to_room as r2r  # noqa: E402
from bassoon_pp_god import refine_f0  # noqa: E402

from tutti.woodwind import bassoon_reed as br  # noqa: E402
from tutti.woodwind.air import FS_SIM  # noqa: E402

OUT = lab.OUT
FS_RAD = lab.FS_RAD
NOTES = ("C2", "E2", "G2", "A#2", "C#3", "F3")  # E2, G2, C#3: TinySOL has pp and ff

# The two-rate reed's settings, read by the patched simulate (set per run, in the worker).
ZN = {"a": 0.0, "tau_s": 1.0, "keep_fr": True, "hc": False, "lip_hz": 0.0, "lip_q": 1.0,
      "glide": None, "wall_f": 0.0, "wall_n": 3.0, "wall_c": False, "brake_g": 0.0,
      "brake_s": 0.15, "brake_n": 3.0, "brake_c": True, "floor": 0.0, "shut0": False,
      "wall_ms": 0.0, "wall_t0": 0.0, "fric_d": 0.0, "fric_h": True, "fric_c": False}  # fmt: skip
_OVER_PA = b3.dr.ATTACK_OVER_PA  # the tongued attack's breath overshoot (the oboe's player)
_MOVE_S, _RISE_S = b3.dr.TONGUE_MOVE_S, b3.RISE_S  # the tongue's release, the breath attack
_FALL_S = b3.dr.ATTACK_FALL_S  # the overshoot's fall
_ORIGINAL = br.simulate


def _patched():
    src = textwrap.dedent(inspect.getsource(_ORIGINAL))
    edits = (
        (
            "    s = s_prev = s0\n",
            "    s = s_prev = s0\n"
            "    zn_z = s0\n"
            "    zn_a = _ZN['a']\n"
            "    zn_k = 1 - math.exp(-dt / _ZN['tau_s'])\n"
            "    zn_m = 1 + zn_a if _ZN['keep_fr'] else 1.0\n"
            "    zn_hc = _ZN['hc']\n"
            "    zn_x = zn_xp = zn_zx = 1.0\n"
            "    zn_wl2 = (2 * math.pi * _ZN['lip_hz']) ** 2\n"
            "    zn_gl = 2 * math.pi * _ZN['lip_hz'] / _ZN['lip_q']\n"
            "    zn_v = zn_vx = 0.0\n"
            "    zn_wf, zn_wn, zn_wc = _ZN['wall_f'], _ZN['wall_n'], _ZN['wall_c']\n"
            "    zn_bg, zn_bs = _ZN['brake_g'], _ZN['brake_s']\n"
            "    zn_bn, zn_bc = _ZN['brake_n'], _ZN['brake_c']\n"
            "    zn_jf = _ZN['floor']\n"
            "    zn_wm, zn_w0 = _ZN['wall_ms'] * 1e-3, _ZN['wall_t0']\n"
            "    zn_xd, zn_xh, zn_xc = 0.5 * _ZN['fric_d'], _ZN['fric_h'], _ZN['fric_c']\n"
            "    zn_xo = zn_xf = 0.0\n"
            "    if _ZN['shut0'] and ctl.tongue[0] > 0:\n"
            "        for _ in range(40):\n"
            "            s = (reed.gamma * s0 * _elastic(s, s0, inv_gamma)\n"
            "                 / (ctl.tongue[0] * dr.CONTACT_STIFFNESS))\n"
            "        s_prev = zn_z = s\n"
            "        zn_x = zn_xp = zn_zx = (s / s0) ** inv_gamma\n",
        ),
        (
            "        se = s * s / (s + sm * s0) if s > 0 else 0.0\n",
            "        se = s * s / (s + sm * s0) if s > 0 else 0.0\n"
            "        if zn_jf > 0:\n"
            "            se = math.sqrt(se * se + (zn_jf * s0) ** 2 * (1 - tg) ** 2)\n",
        ),
        (
            "        g = g_reed\n",
            "        g = g_reed\n"
            "        if zn_bg > 0 and s > 0 and (s < s_prev or not zn_bc):\n"
            "            g += zn_bg * g_reed * min((zn_bs * s0 / s) ** zn_bn, 1e6)\n",
        ),
        (
            "        s_new = (2 * s - (1 - hg) * s_prev + dt * dt * force) / (1 + hg)\n",
            "        s_new = (2 * s - (1 - hg) * s_prev + dt * dt * force) / (1 + hg)\n"
            "        if zn_hc:\n"
            "            zn_f = -(w2 / (zn_m * pm_r)) * (\n"
            "                dpc - pm_r * (1.0 - zn_x) - zn_a * pm_r * (zn_zx - zn_x) - zn_cush\n"
            "            )\n"
            "            if zn_x < 0:\n"
            "                zn_f -= w2_c * zn_x\n"
            "            if tg > 0:\n"
            "                zn_f -= tg * w2_c * zn_x\n"
            "            zn_xn = (2 * zn_x - (1 - hg) * zn_xp + dt * dt * zn_f) / (1 + hg)\n"
            "            zn_xp, zn_x = zn_x, zn_xn\n"
            "            if zn_wl2 > 0:\n"
            "                zn_vx += dt * (zn_wl2 * (zn_x - zn_zx) - zn_gl * zn_vx)\n"
            "                zn_zx += dt * zn_vx\n"
            "            else:\n"
            "                zn_zx += zn_k * (zn_x - zn_zx)\n"
            "            s_new = s0 * zn_x**reed.gamma if zn_x > 0 else s0 * zn_x\n"
            "        if zn_xf > 0:\n"
            "            zn_dl = dt * dt * (w2 / (zn_m * k_r)) * zn_xf / (1 + hg)\n"
            "            if s_new > s:\n"
            "                s_new = max(s_new - zn_dl, s)\n"
            "            elif s_new < s:\n"
            "                s_new = min(s_new + zn_dl, s)\n",
        ),
        (
            "force = -(w2 / k_r) * (dpc - pm_r * _elastic(s, s0, inv_gamma))",
            "zn_cush = 0.0\n"
            "        if zn_wf > 0 and tg < 1 and (s < s_prev or not zn_wc):\n"
            "            zn_wfe = zn_wf\n"
            "            if zn_wm > 0:\n"
            "                zn_wfe *= min(max((i * dt - zn_w0) / zn_wm, 0.0), 1.0)\n"
            "            zn_cush = (1 - tg) * pm_r * (\n"
            "                min((zn_wfe * s0 / s) ** zn_wn, 8.0) if s > 0 else 8.0\n"
            "            )\n"
            "        if zn_xd > 0:\n"
            "            zn_el = min(max(_elastic(s, s0, inv_gamma), 0.0), 1.0)\n"
            "            zn_xf = zn_xd * (1.0 if zn_xc else zn_el)\n"
            "            zn_xo = zn_xd * zn_el if zn_xh else 0.0\n"
            "        force = -(w2 / (zn_m * k_r)) * (\n"
            "            dpc - pm_r * _elastic(s, s0, inv_gamma) - zn_a * k_r * (zn_z - s)\n"
            "            - zn_cush - zn_xo\n"
            "        )",
        ),
        (
            "        s_prev, s = s, s_new\n",
            "        s_prev, s = s, s_new\n"
            "        if zn_wl2 > 0:\n"
            "            zn_v += dt * (zn_wl2 * (s - zn_z) - zn_gl * zn_v)\n"
            "            zn_z += dt * zn_v\n"
            "        else:\n"
            "            zn_z += zn_k * (s - zn_z)\n",
        ),
    )
    for old, new in edits:
        if src.count(old) != 1:
            raise RuntimeError(f"bassoon_reed.simulate changed: {old!r} found {src.count(old)} x")
        src = src.replace(old, new)
    ns = dict(vars(br))
    ns["_ZN"] = ZN
    code = compile(src, "<two-rate simulate>", "exec", flags=_future.annotations.compiler_flag)
    exec(code, ns)  # noqa: S102 (our own source, three lines changed)
    return ns["simulate"]


_SIM = _patched()


def _simulate(bore, ctl, reed, **kw):
    """The patched reed; with ``ZN['glide']`` = (S0, pM, t0 s, dur s) the embouchure starts
    there and closes to ``reed``'s over a raised cosine (``bassoon_reed.simulate``'s
    ``reed_track``)."""
    g = ZN["glide"]
    if g is not None and kw.get("reed_track") is None:
        s0_a, pm_a, t0, dur = g
        n = ctl.mouth_pa.size
        u = b3._ramp(np.arange(n) / FS_SIM, t0, dur)
        kw["reed_track"] = {
            "s0_m2": s0_a + (reed.s0_m2 - s0_a) * u,
            "p_m_pa": pm_a + (reed.p_m_pa - pm_a) * u,
            "f_hz": np.full(n, reed.f_hz),
            "q": np.full(n, reed.q),
        }
    return _SIM(bore, ctl, reed, **kw)


br.simulate = _simulate  # every process: b3.play calls br.simulate


def _grid_map() -> dict[str, dict]:
    v: dict[str, dict] = {"base": {}}
    for g in (0.25, 0.35, 0.45, 0.55, 0.65):
        for x in (1.0, 0.6, 0.4, 0.28, 0.2):
            v[f"g{g:g}_z{x:g}"] = {"gamma_m": g, "zeta_x": x}
    return v


def _grid_two() -> dict[str, dict]:
    v: dict[str, dict] = {"base": {}}
    for a in (1.0, 2.0, 4.0):
        for tau in (50.0, 2.0, 0.5):
            for x in (None, 0.3, 0.2, 0.12):
                name = f"a{a:g}_t{tau:g}" + ("" if x is None else f"_o{x:g}")
                v[name] = {"a": a, "tau_ms": tau, **({} if x is None else {"open": x})}
    return v


GRIDS = {"map": _grid_map(), "two": _grid_two()}


def spec_of(name: str) -> dict:
    """A variant's settings from its name: 'base'; 'g<gamma_m>_z<zeta x>' (the map);
    'a<a>_t<tau ms>[_o<static opening x S0>]' (the two-rate reed)."""
    spec: dict = {}
    if name == "base":
        return spec
    keys = {"g": "gamma_m", "z": "zeta_x", "a": "a", "t": "tau_ms", "o": "open", "h": "hc",
            "l": "lip_hz", "q": "lip_q", "v": "lump", "s": "start", "c": "close_ms",
            "p": "over", "w": "wall_f", "n": "wall_n", "k": "wall_c", "b": "brake_g",
            "f": "brake_s", "e": "brake_n", "d": "brake_c", "j": "floor",
            "u": "tongue_ms", "r": "rise_ms", "i": "shut0", "m": "wall_ms",
            "y": "fall_ms", "x": "fric_kpa", "H": "fric_h", "X": "fric_c",
            "L": "leak"}  # fmt: skip
    for part in name.split("_"):
        spec[keys[part[0]]] = float(part[1:])
    return spec


def reed_kw(spec: dict, note: str, dyn: str) -> tuple[dict, br.BassoonReed]:
    m = b3.midi(note)
    today = br.embouchure(b3.lip_force_n(m, dyn, "paired"))
    pm = b3.breath_pa(m, dyn)
    kw: dict = {}
    if "gamma_m" in spec:
        p_m = pm / spec["gamma_m"]
        kw.update(p_m_pa=p_m, s0_m2=spec["zeta_x"] * today.s0_m2 * math.sqrt(p_m / today.p_m_pa))
    if "open" in spec:
        r = lab.nearly_shut(today, pm, spec["open"])
        kw.update(p_m_pa=r.p_m_pa, s0_m2=r.s0_m2)
    for k in ("f_hz", "q"):
        if k in spec:
            kw[k] = spec[k]
    if "leak" in spec:  # Grothe 2014 Eq. 4.29's residual flow x leak
        kw["leak_scale"] = spec["leak"]
    if "lump" in spec:  # the volume lump x lump (b3.play(veq=False) then keeps it)
        used = dataclasses.replace(today, **kw)
        channel = b3.main_bassoon().reed_channel_m3()
        kw["volume_m3"] = spec["lump"] * br.with_grothe_veq(used, channel).volume_m3
    return kw, today


def prepare(variant: str, note: str, dyn: str) -> tuple[dict, br.BassoonReed]:
    """Sets the patched reed for a variant (in this process) and returns ``b3.play``'s keywords
    and today's reed. ``s<x>_c<ms>``: the embouchure starts at the static opening x (x today's
    S0) and closes to the variant's own over ``close_ms`` once the tongue has let go
    (provisional: model knowledge, no source: a player starts a soft note with the reed freer)."""
    spec = spec_of(variant)
    kw, today = reed_kw(spec, note, dyn)
    b3.dr.ATTACK_OVER_PA = _OVER_PA * spec.get("over", 1.0)  # ``p<x>``: the overshoot x x
    # ``u<ms>``: the tongue lets go over that long; ``r<ms>``: no tongue, the breath rises so
    b3.dr.TONGUE_MOVE_S = spec["tongue_ms"] * 1e-3 if "tongue_ms" in spec else _MOVE_S
    b3.RISE_S = spec["rise_ms"] * 1e-3 if "rise_ms" in spec else _RISE_S
    b3.dr.ATTACK_FALL_S = spec["fall_ms"] * 1e-3 if "fall_ms" in spec else _FALL_S  # ``y<ms>``
    glide = None
    if "start" in spec:
        r = lab.nearly_shut(today, b3.breath_pa(b3.midi(note), dyn), spec["start"])
        t0 = b3.dr.TONGUE_DELAY_S + b3.dr.TONGUE_MOVE_S
        glide = (r.s0_m2, r.p_m_pa, t0, spec.get("close_ms", 100.0) * 1e-3)
    ZN.update(a=spec.get("a", 0.0), tau_s=spec.get("tau_ms", 1e3) * 1e-3,
              keep_fr=spec.get("keep_fr", True), hc=bool(spec.get("hc", 0)),
              lip_hz=spec.get("lip_hz", 0.0), lip_q=spec.get("lip_q", 1.0),
              glide=glide, wall_f=spec.get("wall_f", 0.0), wall_n=spec.get("wall_n", 3.0),
              wall_c=bool(spec.get("wall_c", 0)), brake_g=spec.get("brake_g", 0.0),
              brake_s=spec.get("brake_s", 0.15), brake_n=spec.get("brake_n", 3.0),
              brake_c=bool(spec.get("brake_c", 1)),
              floor=spec.get("floor", 0.0), shut0=bool(spec.get("shut0", 0)),
              wall_ms=spec.get("wall_ms", 0.0),
              wall_t0=b3.dr.TONGUE_DELAY_S + b3.dr.TONGUE_MOVE_S,
              fric_d=spec.get("fric_kpa", 0.0) * 1e3, fric_h=bool(spec.get("fric_h", 1)),
              fric_c=bool(spec.get("fric_c", 0)))  # fmt: skip
    kind = "breath" if "rise_ms" in spec else "tongued"
    return {"reed_kw": kw or None, "veq": "lump" not in spec, "kind": kind}, today


def attack_shape(x: np.ndarray, fs: float) -> dict:
    """The attack against the held note (20 ms frames; held: the medians from 0.8 s on). 'att_db':
    the loudest frame of the first 0.4 s re the held level (an overshoot). 'att_hf_db': the same
    above 1 kHz re the held level above 1 kHz (a bright start). 'tick_db': how much brighter than
    the held note the first 60 ms of sound are (the share above 1 kHz re the held share, its
    largest frame: the tongue's tick)."""
    x = np.asarray(x, float)
    xh = signal.sosfilt(signal.butter(4, 1000, "high", fs=fs, output="sos"), x)
    hop = int(0.02 * fs)

    def lv(y: np.ndarray) -> np.ndarray:
        return np.array([10 * math.log10(float(np.mean(y[k : k + hop] ** 2)) + 1e-30)
                         for k in range(0, y.size - hop, hop)])  # fmt: skip

    a, h = lv(x), lv(xh)
    k0 = int(0.8 / 0.02)
    ra, rh = float(np.median(a[k0:-2])), float(np.median(h[k0:-2]))
    on = np.flatnonzero(a > ra - 30)
    i = int(on[0]) if on.size else 0
    return {
        "att_db": float(a[i : i + 20].max() - ra),
        "att_hf_db": float(h[i : i + 15].max() - rh),
        "tick_db": float(((h - a)[i : i + 3]).max() - (rh - ra)),
    }


def rise_s(x: np.ndarray, fs: float) -> float:
    """The onset's length: from the level first passing 30 dB under the held level to the last
    time, in the note's first half, it is more than 3 dB under it (5 ms frames, the power smoothed
    over 25 ms; the held level: the median over the frames within 20 dB of the loudest). The first
    passing of -3 dB is not used: the tongue's blip reaches it at once on a note that then builds
    for a second (2026-12-07: it read 0.01 s on such notes). A note still building at its
    middle reads half its length."""
    hop = int(0.005 * fs)
    x = np.asarray(x, float)
    pw = np.array([float(np.mean(x[k : k + hop] ** 2)) for k in range(0, x.size - hop, hop)])
    lv = 10 * np.log10(np.convolve(pw, np.ones(5) / 5, mode="same") + 1e-30)
    ref = float(np.median(lv[lv > lv.max() - 20]))
    on, up = np.flatnonzero(lv > ref - 30), np.flatnonzero(lv > ref - 3)
    if not on.size or not up.size:
        return float("nan")
    a = int(on[0])
    low = np.flatnonzero(lv[a : a + (int(up[-1]) - a) // 2] < ref - 3)
    return float((low[-1] + 1) * 0.005) if low.size else 0.0


def one(args: tuple[str, str, str, str]) -> dict:
    grid, variant, note, dyn = args
    pk, today = prepare(variant, note, dyn)
    t0 = time.perf_counter()
    r = b3.play(note, dyn, full=True, **pk)
    a = b3.analyse(r)
    m = b3.midi(note)
    pm = b3.breath_pa(m, dyn)
    i0 = int(b3.BODY_S * FS_SIM)
    s = np.asarray(r["reed_s0_full"][i0:], float) * r["reed"]["s0_m2"] / today.s0_m2
    rad = np.asarray(r["radiated"][int(b3.BODY_S * FS_RAD) :], float)
    used = br.BassoonReed(**r["reed"])
    row = {
        "variant": variant,
        "note": note,
        "dyn": dyn,
        "pm_kpa": pm / 1e3,
        "pM_kpa": used.p_m_pa / 1e3,
        "pM_today_kpa": today.p_m_pa / 1e3,
        "s0_over_today": used.s0_m2 / today.s0_m2,
        "gamma_m": pm / used.p_m_pa,
        "zeta_x": used.s0_m2 / today.s0_m2 * math.sqrt(today.p_m_pa / used.p_m_pa),
        "static_open": float(used.static_area(pm)) / today.s0_m2,
        "regimes": a["regimes"],
        "whole": all(g == "note" for g in a["regimes"]),
        "sounds": a["pr_rms_pa"] > 0.02 * pm,
        "cents": a["cents"],
        "closed": float(np.mean(s < b3.CLOSED_REL)),
        "open_min": float(s.min()),
        "open_mean": float(s.mean()),
        "open_p95": float(np.percentile(s, 95)),
        "prms_over_pm": a["pr_rms_pa"] / a["pm_pa"],
        "level_db": 20 * math.log10(float(np.std(rad)) + 1e-12),
        "rise_s": rise_s(r["radiated"], FS_RAD),
        **attack_shape(r["radiated"], FS_RAD),
        "flow_ml_s": a["flow_m3s"] * 1e6,
        "elapsed_s": time.perf_counter() - t0,
    }
    if row["whole"]:
        f0 = r2r.f0_of(rad, FS_RAD, b3.hz(m))
        row.update(ppp.hf_measures(rad, FS_RAD, refine_f0(rad, FS_RAD, f0, span_c=20.0)))
    return row


def show(rows: list[dict]) -> None:
    ts = lab.tinysol_refs()
    ffl = lab.ff_levels()
    print("TinySOL per note (re its ff dB; > 1 kHz; > 2 kHz):")
    for (note, dyn), ref in sorted(ts.items(), key=lambda kv: (b3.midi(kv[0][0]), kv[0][1])):
        if note in {r["note"] for r in rows} and dyn in {r["dyn"] for r in rows}:
            print(f"  {note:4s} {dyn}: {ref.get('re_ff_db', float('nan')):6.1f}  "
                  f"{ref['above_1k_db']:6.1f}  {ref['above_2k_db']:6.1f}")  # fmt: skip
    print("\nvariant        note dyn | gam   zx  | regime     c   | shut  min  mean  p95 (x S0 "
          "today) | prms/pm | re ff | >1k (re TS) >2k (re TS)")  # fmt: skip
    for r in rows:
        ref = ts.get((r["note"], r["dyn"]), {})
        reg = "note" if r["whole"] else ("silent" if not r["sounds"] else
                                         "/".join(dict.fromkeys(r["regimes"])))  # fmt: skip
        line = (
            f"{r['variant']:14s} {r['note']:4s} {r['dyn']} | {r['gamma_m']:.2f} {r['zeta_x']:.2f} "
            f"| {reg[:10]:10s} {r['cents'] if r['cents'] is not None else float('nan'):+5.0f} "
            f"| {r['closed']:.2f} {r['open_min']:5.2f} {r['open_mean']:5.2f} {r['open_p95']:5.2f} "
            f"| {r['prms_over_pm']:5.2f} | {r['level_db'] - ffl[r['note']]:+6.1f}"
        )
        if "above_1k_db" in r:
            d1 = r["above_1k_db"] - ref["above_1k_db"] if ref else float("nan")
            d2 = r["above_2k_db"] - ref["above_2k_db"] if ref else float("nan")
            line += f" | {r['above_1k_db']:6.1f} ({d1:+5.1f}) {r['above_2k_db']:6.1f} ({d2:+5.1f})"
        print(line)


def _med(v: list) -> float:
    v = [x for x in v if x is not None and math.isfinite(x)]
    return float(np.median(v)) if v else float("nan")


def table(rows: list[dict]) -> None:
    """Medians per variant and dynamic over the notes played (whole notes for the measures)."""
    ts = lab.tinysol_refs()
    ffl = lab.ff_levels()
    print("variant          dyn | whole | |c|  | shut  min  mean (x S0 today) | prms/pm | re main "
          "ff (TinySOL) | > 1 kHz re TS | > 2 kHz re TS")  # fmt: skip
    for v in dict.fromkeys(r["variant"] for r in rows):
        for d in dict.fromkeys(r["dyn"] for r in rows):
            rd = [r for r in rows if r["variant"] == v and r["dyn"] == d]
            w = [r for r in rd if r["whole"]]
            if not rd:
                continue
            ref = [ts[(r["note"], d)] for r in w if (r["note"], d) in ts]
            d1 = [r["above_1k_db"] - ts[(r["note"], d)]["above_1k_db"] for r in w
                  if (r["note"], d) in ts]  # fmt: skip
            d2 = [r["above_2k_db"] - ts[(r["note"], d)]["above_2k_db"] for r in w
                  if (r["note"], d) in ts]  # fmt: skip
            cents = _med([abs(r["cents"]) for r in w])
            shut, lo, mean, prms = (
                _med([r[k] for r in w]) for k in ("closed", "open_min", "open_mean", "prms_over_pm")
            )
            level = _med([r["level_db"] - ffl[r["note"]] for r in w])
            ts_level = _med([x.get("re_ff_db") for x in ref])
            print(
                f"{v:16s} {d}  | {len(w):2d}/{len(rd):2d} | {cents:4.0f} | {shut:.2f} {lo:5.2f} "
                f"{mean:5.2f} | {prms:5.2f} | {level:+6.1f} ({ts_level:+5.1f}) | {_med(d1):+5.1f} "
                f"| {_med(d2):+5.1f}"
            )


def run(grid: str, variants: list[str], jobs: int, notes: list[str], dyns: list[str]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"dyn_{grid}.json"
    old = json.loads(path.read_text(encoding="utf-8"))["rows"] if path.exists() else []
    tasks = [(grid, v, n, d) for n in notes for d in dyns for v in variants]
    keep = {(t[1], t[2], t[3]) for t in tasks}
    t0 = time.perf_counter()
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(one, tasks))
    el = time.perf_counter() - t0
    print(f"{len(rows)} runs in {el:.0f} s ({el * jobs / max(len(rows), 1):.1f} s a run a worker)")
    rows = [r for r in old if (r["variant"], r["note"], r["dyn"]) not in keep] + rows
    path.write_text(json.dumps({"rows": rows}, indent=1, default=float), encoding="utf-8",
                    newline="\n")  # fmt: skip
    done = [r for r in rows if (r["variant"], r["note"], r["dyn"]) in keep]
    show(done)
    table(done)


def check() -> None:
    """a = 0 through the patch against ``bassoon_reed.simulate`` (bit for bit), and a > 0 slow
    against the static law (the reed at rest under a steady breath)."""
    ZN.update(a=0.0, tau_s=1.0, keep_fr=True, glide=None, wall_f=0.0, brake_g=0.0, floor=0.0,
              shut0=False, wall_ms=0.0, fric_d=0.0)  # fmt: skip
    got = b3.play("G2", "pp", dur_s=0.3, full=True)
    br.simulate = _ORIGINAL
    ref = b3.play("G2", "pp", dur_s=0.3, full=True)
    br.simulate = _simulate
    d = max(float(np.max(np.abs(got[k] - ref[k]))) for k in ("mouthpiece_full", "reed_s0_full"))
    print(f"a = 0 against bassoon_reed.simulate, G2 pp 0.3 s: max |diff| {d:g}")
    assert d == 0.0


# Ewell & Williams 2002 (data/datasheets/ewell_2002_tables.csv), eight cane reeds, both blades, the
# stations 1-2 mm from the tip: thickness re the centre line's at the columns between (2, 4) and at
# the edges (1, 5): means 0.73 and 0.59; the reeds' extremes at the edges 0.43 and 0.68
# (docs/woodwind/REED_LAB_HANDOFF.md). The columns' places across the width are not printed:
# provisional: model knowledge (taken at 0, 1/2 and 1 of the half width).
STRIP_PROFILES = {
    "uniform": (1.0, 1.0),
    "ewell_mean": (0.73, 0.59),
    "ewell_thin": (0.65, 0.43),
    "ewell_thick": (0.80, 0.68),
}
VISIBLE_H = 0.03  # Grothe 2014 p. 80: slit heights under ~0.03 mm (of ~1 mm) go undetected


def strip_closing(mid: float, edge: float, n: int = 400, steps: int = 240) -> dict:
    """One strip across the tip between the two rails, closing under a uniform pressure: a beam
    in cross-grain bending (stiffness ~ t(y)^3), pinned where the blades meet (y = +-w), against
    the reed's plane of symmetry (the other blade, its mirror), a parabolic rest gap (Grothe 2014
    Eq. 4.1b). Units: w = 1, the rest gap's height 1, the centre's bending stiffness 1; the
    pressure in units of D h / w^4. Returns the area law and where the gap shuts first."""
    y = np.linspace(-1.0, 1.0, n + 1)
    dy = y[1] - y[0]
    t = np.interp(np.abs(y), (0.0, 0.5, 1.0), (1.0, mid, edge))
    d = t**3
    g0 = 1.0 - y * y
    b = np.zeros((n - 1, n - 1))  # curvature at the interior nodes from the interior deflections
    idx = np.arange(n - 1)
    b[idx, idx] = -2.0
    b[idx[:-1], idx[:-1] + 1] = 1.0
    b[idx[1:], idx[1:] - 1] = 1.0
    b /= dy * dy
    k = b.T @ (d[1:-1, None] * dy * b)
    gi = g0[1:-1]
    kpen = 1e7
    s0 = float(np.sum(gi) * dy)
    p_touch = None
    rows = []
    active = np.zeros(n - 1, bool)
    p_scale = 24 / 5  # the uniform strip's centre touches at p = 24 D h / (5 w^4)
    for p in np.linspace(0.0, 6.0 * p_scale, steps + 1):
        for _ in range(200):
            a = k + np.diag(kpen * dy * active)
            u = np.linalg.solve(a, p * dy * np.ones(n - 1) + kpen * dy * active * gi)
            new = u > gi
            if np.array_equal(new, active):
                break
            active = new
        g = np.clip(gi - u, 0.0, None)
        area = float(np.sum(g) * dy)
        if p_touch is None and active.any():
            first = np.abs(y[1:-1][active])
            p_touch = {"p": float(p), "at_y": float(first.min()), "area": area / s0}
        seen = g > VISIBLE_H
        rows.append({
            "p": float(p), "area": area / s0, "visible": float(np.sum(g[seen]) * dy) / s0,
            "hidden": float(np.sum(g[~seen]) * dy) / s0,
            "open_width": float(np.sum(g > 1e-6) * dy) / 2.0,
            # Poiseuille's conductance re a slit of the full width and the same area (>= 1)
            "visc_gain": float(np.sum(g**3) * dy * 2.0**2 / max(area, 1e-12) ** 3),
        })  # fmt: skip
    ar = np.array([r["area"] for r in rows])
    pp = np.array([r["p"] for r in rows])
    # pM as Grothe's fit reads it: the law S0 (1 - p / pM)^kappa through the upper 70 % of the area
    m = (ar > 0.3) & (ar < 0.97)
    best = (1e9, 0.0, 0.0)
    for kap in np.arange(0.8, 3.01, 0.02):
        z = 1 - ar[m] ** (1 / kap)  # = p / pM
        pm_fit = float(np.sum(pp[m] ** 2) / np.sum(pp[m] * z))
        err = float(np.sqrt(np.mean((ar[m] - np.clip(1 - pp[m] / pm_fit, 0, None) ** kap) ** 2)))
        best = min(best, (err, float(kap), pm_fit))
    _, kap, pm_fit = best
    law = np.clip(1 - pp / pm_fit, 0, None) ** kap
    near = np.argmin(np.abs(pp - pm_fit))
    at12 = np.argmin(np.abs(pp - 1.2 * pm_fit))
    return {
        "first_contact": p_touch, "kappa": kap, "pM": pm_fit,
        "excess_max": float(np.max(ar - law)), "excess_at_pM": float(ar[near] - law[near]),
        "area_at_1.2pM": float(ar[at12]), "hidden_at_pM": rows[near]["hidden"],
        "visc_gain_at_4pct": float(rows[int(np.argmin(np.abs(ar - 0.04)))]["visc_gain"]),
        "open_width_at_4pct": float(rows[int(np.argmin(np.abs(ar - 0.04)))]["open_width"]),
        "curve": rows,
    }  # fmt: skip


def strip() -> None:
    """The closing's order across the width: Grothe's hidden side gaps against Ewell's thin
    corners. Writes dyn_strip.json."""
    res = {}
    print("profile (mid, edge re centre) | first contact at |y|/w, area left | kappa | excess over "
          "the law: max, at pM | area at 1.2 pM | hidden (< 3 % h) at pM | at 4 % area: open "
          "width / w, Poiseuille gain")  # fmt: skip
    for name, (mid, edge) in STRIP_PROFILES.items():
        r = strip_closing(mid, edge)
        res[name] = r
        fc = r["first_contact"]
        print(f"{name:12s} ({mid:.2f}, {edge:.2f}) | {fc['at_y']:.2f}, {fc['area']:.3f} | "
              f"{r['kappa']:.2f} | {r['excess_max']:.3f}, {r['excess_at_pM']:.3f} | "
              f"{r['area_at_1.2pM']:.3f} | {r['hidden_at_pM']:.3f} | "
              f"{r['open_width_at_4pct']:.2f}, {r['visc_gain_at_4pct']:.1f}")  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "dyn_strip.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


# Gazengel et al. 2007 (ISMA) Table 1, "LIP" (the plate's mass removed): mass (g), damping (N s/m),
# compliance (um/N) at small / medium / high tension, a human lower lip and their glycerin lip.
GAZENGEL_LIPS = {
    "human small": (6.3, 5.8, 300.0),
    "human medium": (2.0, 13.0, 55.0),
    "human high": (2.0, 29.0, 11.0),
    "glycerin small": (1.8, 0.7, 1400.0),
    "glycerin medium": (2.8, 1.15, 434.0),
    "glycerin high": (2.6, 2.7, 163.0),
}
# Grothe 2014 p. 83-84: the reed's slit stiffness under the lip (force at the lip per slit
# narrowing, the linear part) at the lip 7 and 12 mm from the tip.
BLADE_K_N_M = (2500.0, 6500.0)


def lips() -> None:
    """The lip as a body under the blade, from the sources' numbers: a mass, a dashpot and a
    spring (Gazengel's plate, its area not the blade's: an order of magnitude) beside the
    blade's own stiffness at the lip. Relaxation at a held tip c / (k_lip + k_blade); the pair's
    natural frequency and Q; and the lip's static yield k_blade / (k_blade + k_lip) (the share
    of the lip-point's free motion left under the lip: the slow compliance scales with it)."""
    print("lip              blade N/mm | tau ms | f0 Hz |  Q   | static yield")
    for name, (m_g, c, comp) in GAZENGEL_LIPS.items():
        k_l = 1e6 / comp
        for k_b in BLADE_K_N_M:
            k = k_l + k_b
            f0 = math.sqrt(k / (m_g * 1e-3)) / (2 * math.pi)
            q = math.sqrt(k * m_g * 1e-3) / c
            print(f"{name:16s} {k_b / 1e3:5.1f}      | {c / k * 1e3:5.2f}  | {f0:5.0f} | "
                  f"{q:4.2f} | {k_b / k:5.2f}")  # fmt: skip


def params() -> None:
    """Today's paired embouchures in the memoryless reed's two numbers (gamma_m, zeta)."""
    from tutti.woodwind.air import RHO, C
    from tutti.woodwind.bassoon_design import main_bassoon

    r0 = float(main_bassoon().bore(reed=True).radius(0.0))
    zc = RHO * C / (math.pi * r0 * r0)
    print(f"bore entry radius {r0 * 1e3:.2f} mm, Zc {zc / 1e6:.1f} MOhm")
    print("note dyn lip N  S0 mm2  pM kPa  pm kPa  gamma_m  zeta  S(pm)/S0")
    for note in ("A#1", "C2", "F2", "A#2", "D3", "F3"):
        m = b3.midi(note)
        for dyn in ("pp", "mf", "ff"):
            lip = b3.lip_force_n(m, dyn, "paired")
            reed = br.embouchure(lip)
            pm = b3.breath_pa(m, dyn)
            zeta = zc * reed.s0_m2 * math.sqrt(2 / (RHO * reed.p_m_pa))
            s0, p_m = reed.s0_m2, reed.p_m_pa
            print(f"{note:4s} {dyn}  {lip:5.2f}  {s0 * 1e6:6.2f}  {p_m / 1e3:6.2f}  "
                  f"{pm / 1e3:6.2f}  {pm / p_m:7.2f}  {zeta:4.2f}  "
                  f"{float(reed.static_area(pm)) / s0:8.2f}")  # fmt: skip


GROTHE_HYST_PA = 1000.0  # Grothe 2014 p. 85, Fig. 4.20 (b): pM rising - pM falling, ~1 kPa


def fric_branches(d_pa: float = GROTHE_HYST_PA, pm_pa: float = 6000.0, steps: int = 20000) -> dict:
    """The friction's quasi-static branches, the reed alone (the same update as the patch: the
    spring's half and the implicit Coulomb step) under a drop that rises from 0 to 1.6 pM and falls
    back, slowly (heavily damped). Returns the drop at which each branch closes (S < 1e-3 S0) or
    reopens, and the opening against our law at half the drop on each branch."""
    reed = br.embouchure(4.0)
    s0, g_ = reed.s0_m2, 1.0 / reed.gamma
    k_r = pm_pa / (reed.gamma * s0)
    w2 = (2 * math.pi * 400.0) ** 2  # a slow reed: quasi-static at this ramp
    gd = 2 * math.sqrt(w2)  # critically damped
    dt = 1e-5
    xd = 0.5 * d_pa
    dps = np.concatenate([np.linspace(0, 1.6, steps), np.linspace(1.6, 0, steps)]) * pm_pa
    s = s_prev = s0
    out = []
    for dp in dps:
        el = min(max(br._elastic(s, s0, g_), 0.0), 1.0)
        force = -(w2 / k_r) * (dp - pm_pa * br._elastic(s, s0, g_) - xd * el)
        if s < 0:
            force -= dr_contact(w2) * s
        hg = 0.5 * gd * dt
        s_new = (2 * s - (1 - hg) * s_prev + dt * dt * force) / (1 + hg)
        dl = dt * dt * (w2 / k_r) * xd * el / (1 + hg)
        if s_new > s:
            s_new = max(s_new - dl, s)
        elif s_new < s:
            s_new = min(s_new + dl, s)
        s_prev, s = s, s_new
        out.append(s)
    so = np.asarray(out) / s0
    up, down = so[:steps], so[steps:]
    dpu, dpd = dps[:steps], dps[steps:]
    close_up = float(dpu[np.argmax(up < 1e-3)])
    open_down = float(dpd[np.argmax(down > 1e-3)])
    law = lambda dp: max(1 - dp / pm_pa, 0.0) ** reed.gamma  # noqa: E731
    half = 0.5 * pm_pa
    return {
        "pM_pa": pm_pa,
        "D_pa": d_pa,
        "closes_rising_pa": close_up,
        "reopens_falling_pa": open_down,
        "difference_pa": close_up - open_down,
        "rising_at_half_pM": float(np.interp(half, dpu, up)),
        "falling_at_half_pM": float(np.interp(half, dpd[::-1], down[::-1])),
        "law_at_half_pM": law(half),
        "rising_law_at_half_pM": max(1 - half / (pm_pa + d_pa), 0.0) ** reed.gamma,
    }


def dr_contact(w2: float) -> float:
    return b3.dr.CONTACT_STIFFNESS * w2


def fric() -> None:
    for pm in (3000.0, 6000.0, 10000.0):
        r = fric_branches(pm_pa=pm)
        print(
            f"pM {pm:6.0f} Pa: closes rising at {r['closes_rising_pa']:6.0f} Pa, reopens at "
            f"{r['reopens_falling_pa']:6.0f} (difference {r['difference_pa']:5.0f}; Grothe ~1000); "
            f"S / S0 at pM / 2: rising {r['rising_at_half_pM']:.3f} (law at pM + D "
            f"{r['rising_law_at_half_pM']:.3f}), falling {r['falling_at_half_pM']:.3f} (our law "
            f"{r['law_at_half_pM']:.3f})"
        )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=[*GRIDS, "summary", "check", "strip", "lips", "params", "fric"])
    ap.add_argument("grid", nargs="?", default="map")
    ap.add_argument("--variants", nargs="+")
    ap.add_argument("--notes", nargs="+", default=list(NOTES))
    ap.add_argument("--dyns", nargs="+", default=["pp"])
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--brief", action="store_true", help="summary: the medians only")
    a = ap.parse_args()
    if a.cmd == "check":
        check()
        return
    if a.cmd == "strip":
        strip()
        return
    if a.cmd == "lips":
        lips()
        return
    if a.cmd == "params":
        params()
        return
    if a.cmd == "fric":
        fric()
        return
    if a.cmd == "summary":
        rows = json.loads((OUT / f"dyn_{a.grid}.json").read_text(encoding="utf-8"))["rows"]
        rows = [r for r in rows if not a.variants or r["variant"] in a.variants]
        rows = [r for r in rows if r["note"] in a.notes and r["dyn"] in a.dyns]
        if not a.brief:
            show(rows)
        table(rows)
        return
    run(a.cmd, a.variants or list(GRIDS[a.cmd]), a.jobs, a.notes, a.dyns)


if __name__ == "__main__":
    main()
