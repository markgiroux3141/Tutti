"""What decides the register at the nearly-shut point (docs/woodwind/OBOE_REED_RESPONSE_PLAN.md,
"After R2"). R0's three features on the reed (R1, R2) leave E4-E5 jumping to the octave or the
twelfth, with or without the lag: the register is not the reed's response. Two candidates outside
the reed:

1. ``imp``: the bore's upper peaks. Bb3 (every hole shut) matches five measured Howarths to
   1.9 kHz, but against the Strasser (B3-G4, Benade 1970 via Plitnik & Strong 1979) and a YOB-441
   (Almeida et al. 2016 Fig. 7, every key open) the model's peaks above ~1 kHz stand high re the
   first: the open-hole lattice. The hooked engine (``oboe_reed_edge``: ``hr`` the open holes'
   radiation resistance, ``hf`` the walls' loss per corner) driven by a flow impulse at the
   staple's top (``GOD_Q``), cut where the measurements were made, against all three.
2. ``airway``: the player's mouth and tract in series with the reed (see that command).

The closed loop runs through ``oboe_reed_response.py r2 --variants ...`` (the hooks parse there).
Probes only: nothing in the engine, the instrument or its config changes.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "woodwind"))
sys.path.insert(0, str(ROOT))

import oboe_reed_edge as ore  # noqa: E402

from tutti.woodwind import air  # noqa: E402
from tutti.woodwind import double_reed as dr  # noqa: E402
from tutti.woodwind import oboe as ob  # noqa: E402
from tutti.woodwind import oboe_design as od  # noqa: E402

OUT = ROOT / "reports" / "woodwind" / "oboe" / "reed_response"
LOW_BODY = ROOT / "reports" / "woodwind" / "oboe" / "low_body"
FS = air.FS_SIM
NL = chr(10)
PS_CSV = ROOT / "data" / "datasheets" / "plitnik_strong_1979_measured.csv"
MM_CSV = ROOT / "data" / "datasheets" / "mamou_mani_2012_fig10_peaks.csv"
FIG7_CSV = ROOT / "data" / "datasheets" / "almeida_2016_fig7.csv"
MM_VOLUME_M3 = 253e-9  # Mamou-Mani et al. 2012's coupler (the reed's volume), as oboe_low_body
PS_NOTES = ("B3", "C4", "D4", "E4", "F4", "G4")
IMP_VARIANTS = ("today", "hr:0.5", "hr:0.25", "hr:0.1", "hf:3", "hf:8", "hf:20", "hf:2,2,2")
BANDS = ((150, 1200), (1200, 2000), (2000, 3000))


def const_ctl(note: str | None, seconds: float):
    """Controls held still: the note's fingering (None: every key released), no breath, no
    tongue, the embouchure arrays at their held values."""
    geo = od.main_oboe()
    m = ob.midi_of(note or "C5")
    ctl = ore.held(geo, m, 1, ore.MF, 1.8)
    n = int(seconds * FS)
    i = int(1.0 * FS)
    if note is None:
        keys = geo.keys()
        h = dr.hole_heights(keys, np.zeros((1, keys.n_controls)))[0]
        area = air.hole_area(h[None, :], np.asarray(geo.hole_b_m))[0]
    else:
        area = np.asarray(ctl.hole_area_m2)[i]
    kw = {}
    for f in dataclasses.fields(ctl):
        v = getattr(ctl, f.name)
        if isinstance(v, np.ndarray) and v.ndim >= 1 and v.shape[0] == ctl.mouth_pa.size:
            kw[f.name] = np.repeat(v[i : i + 1], n, axis=0)
    kw["hole_area_m2"] = np.repeat(area[None, :], n, axis=0)
    kw["mouth_pa"] = np.zeros(n)
    kw["tongue"] = np.zeros(n)
    return dataclasses.replace(ctl, **kw)


def td_z(note: str | None, variant: str, volume_m3: float, seconds: float = 0.5):
    """(f, Z_in at the staple's top, the cut's radius): the hooked engine's tube from a flow
    impulse there, the reed's channel cut off and ``volume_m3`` in front (the coupler)."""
    from oboe_darkness import _cut_at

    hooks, fac = ore.parse_variant(variant)
    if fac:
        raise ValueError(f"imp takes tube hooks only: {variant}")
    geo = od.main_oboe()
    bore, r0 = _cut_at(geo.bore(), ob.STAPLE_AT_M + 1e-4)
    reed = dataclasses.replace(geo.reed(), volume_m3=volume_m3)
    ctl = const_ctl(note, seconds)
    n = ctl.mouth_pa.size
    amp = 1e-9
    u = np.zeros(n)
    u[0] = amp
    keep = dr.SMOOTH_S, dr.HOLE_VISCOUS
    if geo.smooth_s is not None:
        dr.SMOOTH_S = geo.smooth_s
    if geo.hole_viscous is not None:
        dr.HOLE_VISCOUS = geo.hole_viscous
    try:
        out = ore.edge_simulate(bore, ctl, reed, hooks | {"GOD_Q": u})
    finally:
        dr.SMOOTH_S, dr.HOLE_VISCOUS = keep
    f = np.fft.rfftfreq(n, 1 / FS)
    return f, np.fft.rfft(out["mouthpiece"]) / np.fft.rfft(u), r0


def peaks(f, zdb, fmin=150.0, fmax=3000.0, prom=2.0) -> list[tuple[float, float]]:
    from scipy.signal import find_peaks

    pk, _ = find_peaks(zdb, prominence=prom)
    return [(float(f[i]), float(zdb[i])) for i in pk if fmin < f[i] < fmax]


def measured_ps() -> dict:
    """The Strasser's curves (the digitized envelope's middle), per note: (f, dB)."""
    rows = np.genfromtxt(PS_CSV, delimiter=",", names=True, dtype=None, encoding="utf-8")
    out = {}
    for n in PS_NOTES:
        sel = rows[rows["note"] == n]
        mid = (np.asarray(sel["upper_db"], float) + np.asarray(sel["lower_db"], float)) / 2
        out[n] = (np.asarray(sel["f_hz"], float), mid)
    return out


def match(meas: list, model: list, tol: float = 0.08) -> list[tuple[float, float, float]]:
    """Each measured peak with the nearest model peak within ``tol`` (relative):
    (f, measured, model)."""
    out = []
    for fm, zm in meas:
        c = [(abs(fo / fm - 1), zo) for fo, zo in model if abs(fo / fm - 1) < tol]
        if c:
            out.append((fm, zm, min(c)[1]))
    return out


def _imp_job(args) -> dict:
    variant, what = args
    import os

    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    if what == "A#3":  # absolute, through the coupler (Mamou-Mani)
        f, z, _r0 = td_z("A#3", variant, MM_VOLUME_M3)
        zdb = 20 * np.log10(np.abs(z) / 1e6)  # dB re 1 MOhm
    elif what == "open":  # every key released, dB re Z_c at the cut (Almeida 2016 Fig. 7)
        f, z, r0 = td_z(None, variant, 0.0)
        zdb = 20 * np.log10(np.abs(z) / (air.RHO * air.C / (math.pi * r0 * r0)))
    else:  # the shape, re the strongest peak (the Strasser, no reed)
        f, z, _r0 = td_z(what, variant, 0.0)
        zdb = 20 * np.log10(np.abs(z))
    pk = peaks(f, zdb)
    return {"variant": variant, "what": what, "peaks": [(round(a, 1), round(b, 2)) for a, b in pk]}


def imp(a) -> None:
    """The model's peaks per variant against the three measurements: per band, the mean of
    (model - measured) dB (the Strasser: re each curve's strongest peak; Bb3: absolute, MOhm;
    every key open: re Z_c)."""
    from multiprocessing import get_context

    whats = ["A#3", "open", *PS_NOTES]
    jobs = [(v, w) for v in a.variants for w in whats]
    with get_context("spawn").Pool(a.workers) as pool:
        rows = pool.map(_imp_job, jobs)
    ps = measured_ps()
    meas = {}
    for n, (f, zdb) in ps.items():
        pk = peaks(f, zdb, prom=2.5)
        top = max(z for _f, z in pk)
        meas[n] = [(ff, z - top) for ff, z in pk]
    mm = np.loadtxt(MM_CSV, delimiter=",", skiprows=1)
    meas["A#3"] = [(float(ff), 20 * math.log10(z)) for ff, z in mm]
    f7 = np.loadtxt(FIG7_CSV, delimiter=",", skiprows=1)
    meas["open"] = peaks(f7[:, 0], f7[:, 1], fmin=250.0, prom=2.5)
    res = {}
    for r in rows:
        mod = r["peaks"]
        if r["what"] in PS_NOTES:
            top = max(z for _f, z in mod)
            mod = [(ff, z - top) for ff, z in mod]
        m = match(meas[r["what"]], mod)
        bands = {}
        for lo, hi in BANDS:
            d = [zo - zm for ff, zm, zo in m if lo <= ff < hi]
            bands[f"{lo}-{hi}"] = round(float(np.mean(d)), 1) if d else None
        res.setdefault(r["variant"], {})[r["what"]] = {"bands": bands, "pairs": m}
    (OUT / "imp.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline=NL)
    print("model - measured, dB, per band (150-1200 / 1200-2000 / 2000-3000 Hz)")
    print(f"{'variant':12s}" + "".join(f"{w:>22s}" for w in whats))
    for v in a.variants:
        cells = []
        for w in whats:
            b = res[v][w]["bands"]
            cells.append("/".join("  - " if x is None else f"{x:+4.1f}" for x in b.values()))
        print(f"{v:12s}" + "".join(f"{c:>22s}" for c in cells))


# --- R0 through a viscous slit: is "nearly shut" the flow law's? ---------------------------------

# The slit's narrow zone (m): the closing report's C2 row 4, 1-5 mm (provisional: model knowledge);
# 0.5 mm brackets a sharp tip. The width: ``oboe_reed_edge.SLIT_W_M`` (Almeida 2002 Fig. 11).
VISC_L_M = (0.0, 0.5e-3, 1e-3, 2e-3, 4e-3)


def flow_of(s_m2: np.ndarray, dp_pa: np.ndarray) -> np.ndarray:
    """The flow ``oboe_god.required_opening`` was solved for (its law, exactly inverted)."""
    inv_sc2 = dr.C_P / (dr.S_C_M2 * dr.S_C_M2)
    q = np.zeros(s_m2.size)
    ok = (s_m2 > 0) & (dp_pa > 0)
    q[ok] = np.sqrt(2 * dp_pa[ok] / dr.RHO / (1 / s_m2[ok] ** 2 - inv_sc2))
    return q


def opening_viscous(q: np.ndarray, dp_pa: np.ndarray, l_m: float) -> np.ndarray:
    """The opening that passes q at dp through Bernoulli (with the staple's recovery) and the
    slit's Poiseuille drop in series, 12 mu l w^2 q / S^3 (``oboe_reed_edge.visc_k``): bisection
    (the drop falls monotonically with S below the constriction's S_c / sqrt(C_P))."""
    inv_sc2 = dr.C_P / (dr.S_C_M2 * dr.S_C_M2)
    kv = ore.visc_k(l_m)
    s = np.zeros(q.size)
    hi0 = 0.999 * dr.S_C_M2 / math.sqrt(dr.C_P)
    for i in np.flatnonzero((q > 0) & (dp_pa > 0)):
        lo, hi = 1e-13, hi0
        for _ in range(80):
            mid = math.sqrt(lo * hi)
            g = 0.5 * dr.RHO * q[i] ** 2 * (1 / mid**2 - inv_sc2) + kv * q[i] / mid**3 - dp_pa[i]
            if g > 0:
                lo = mid
            else:
                hi = mid
        s[i] = math.sqrt(lo * hi)
    return s


def reinvert(a) -> None:
    """Every inverted cell (Iowa through our body, op gain) re-solved for the opening with the
    slit's viscosity: the operating point (mean / peak / shut x today's S0, the mean gap) and
    R0's response bands, per slit length."""
    import oboe_behaviour as ob_b

    inv = json.loads((ob_b.OUT / "inversion.json").read_text("utf-8"))
    res = {}
    for l_m in VISC_L_M:
        regs: dict = {}
        resp = []
        for r in inv.values():
            if "op" not in r:
                continue
            s_b = np.asarray(r["op"]["shape_s0"]) * r["s0_mm2"] * 1e-6
            dp = (r["mouth_kpa"] - np.asarray(r["op"]["p_staple_kpa"])) * 1e3
            q = flow_of(s_b, dp)
            s = s_b if l_m == 0 else opening_viscous(q, dp, l_m)
            s0 = r["s0_mm2"] * 1e-6
            m = r["midi"]
            reg = "Bb3-E4" if m <= 64 else "F4-B4" if m <= 71 else "C5-B5" if m <= 83 else "C6-D6"
            regs.setdefault((r["dyn"], reg), []).append(
                (s.mean() / s0, s.max() / s0, float(np.mean(s < ob_b.SHUT * s0)),
                 s.mean() / ore.SLIT_W_M * 1e6))  # fmt: skip
            resp.append(ob_b.apparent_response(s * 1e6, dp / 1e3, r["f0_hz"])
                        | {"midi": m, "dyn": r["dyn"]})  # fmt: skip
        key = f"l={l_m * 1e3:g}mm"
        res[key] = {
            "operating": {f"{d} {g}": [round(float(np.median([v[k] for v in vs])), 3)
                                       for k in range(4)] for (d, g), vs in sorted(regs.items())},
            "bands": ob_b.band_table(resp),
        }  # fmt: skip
        print(f"== slit {key}: per dynamic and register, median mean / peak (x S0), shut, gap um")
        for k, v in res[key]["operating"].items():
            print(f"   {k:12s} {v[0]:.2f} / {v[1]:.2f}  shut {v[2]:.2f}  gap {v[3]:.0f}")
        print("   bands: " + "  ".join(f"{b['band_hz'][0]}-{b['band_hz'][1]}: {b['H_db']:+.1f}/"
                                      f"{b['phase_deg']:.0f} S{b['S_rel_db']:+.1f}"
                                      for b in res[key]["bands"][:6]))  # fmt: skip
    (OUT / "reinvert.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline=NL)


def best(a) -> None:
    """Per note, the runs (``oboe_reed_response.py r2`` files) that hold the note's own register
    (the describer's "note" only, within ``--cents``), ranked by |h1 - Iowa mf|: h1, the top and
    the 1-2 kHz share vs Iowa (dB), the operating point; and how many notes have any such run with
    |h1 - Iowa| <= ``--h1``."""
    import oboe_behaviour as ob_b
    import oboe_reed_response as rr

    spec = ob_b.load_spec()["notes"]
    rows = [r for f in a.src for r in json.loads((OUT / f).read_text("utf-8"))]
    notes = list(dict.fromkeys(r["note"] for r in rows))
    found = 0
    for n in notes:
        iw = spec[n]["iowa"]["mf"]
        ok = []
        for r in rows:
            m = r["meas"]
            if r["note"] != n or not m.get("speaks") or m["cents"] is None:
                continue
            if set(m["words"]) <= {"note"} and abs(m["cents"]) <= a.cents:
                ok.append((abs(m["h1_db"] - iw["h1_db"]), r))
        ok.sort(key=lambda t: t[0])
        found += bool(ok and ok[0][0] <= a.h1)
        print(f"== {n}: {len(ok)} of {sum(1 for r in rows if r['note'] == n)} hold the register")
        for _d, r in ok[: a.top]:
            m, op = r["meas"], r["operating"]
            dh1, dtop = m["h1_db"] - iw["h1_db"], m["top_db"] - iw["top_db"]
            d12 = m["bands"]["1-2k"] - iw["bands"]["1-2k"]
            print(
                f"   {rr.r2_label(r):42s} {m['cents']:+4.0f}c  h1 {dh1:+5.1f}  top {dtop:+5.1f}"
                f"  1-2k {d12:+5.1f}  mean {op['mean_s0']:.2f} shut {op['shut']:.2f}"
            )
    print(f"notes with a run that holds and has |h1 - Iowa| <= {a.h1} dB: {found} of {len(notes)}")


# Option 3 (the plan's "After R2"): the lag as heard. The gentlest band-kept lag that holds 8 of 9
# R1 notes at today's p_M (o4.json): DC x 0.65 (closes 8.4 kPa), one branch 0.35 at 0.8 ms (in band
# the reed's compliance as today's); design: fitted to R0's lag (oboe_reed_response.py design).
LAG_SPEC = "ve:0.65,0.35,0.8"
LISTEN_NOTES = ("A#3", "E4", "G4", "A4", "C5")


def _listen_job(args):
    kind, item, which = args
    import os

    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    import oboe_behaviour as ob_b

    hooks = {} if which == "today" else ore.parse_variant(LAG_SPEC)[0]
    if kind == "held":
        out, _c = ob_b.held_run(item, ob_b.VELS["mf"], hooks=hooks)
        return kind, item, which, out["radiated"], None
    import oboe_mozart_k314 as k314

    from tutti.woodwind import vibrato

    geo = od.main_oboe()
    played = k314.perform(False, item)
    ev = k314.events(played)
    seconds = max(e.t_s for e in ev) + 0.6
    ctl = od.perform(geo, ev, seconds, seed=1, ideal=False)
    ctl = k314.with_dynamics(ctl, played, item, "lips", geo)
    ctl = vibrato.apply(ctl, [(p.t_s, p.t_s + p.dur_s) for p in played], vibrato.Vibrato(), 1)
    keep = dr.SMOOTH_S, dr.HOLE_VISCOUS
    if geo.smooth_s is not None:
        dr.SMOOTH_S = geo.smooth_s
    if geo.hole_viscous is not None:
        dr.HOLE_VISCOUS = geo.hole_viscous
    try:
        y = ore.edge_simulate(geo.bore(), ctl, geo.reed(), hooks)["radiated"]
    finally:
        dr.SMOOTH_S, dr.HOLE_VISCOUS = keep
    return kind, item, which, y, [(p.t_s, p.dur_s, p.midi) for p in played]


def listen(a) -> None:
    """-20 LUFS files (dry, gitignored) into reed_response/listen/: held notes at mf, today's
    and the lag's, beside Iowa and Philharmonia; the three K. 314 passages, today's and the
    lag's (the same player, seed 1, both on the Python reference), with their in-tune counts."""
    from multiprocessing import get_context

    import oboe_behaviour as ob_b
    from clarinet_depth import write_wav
    from oboe_blade import write_references

    d = OUT / "listen"
    d.mkdir(parents=True, exist_ok=True)
    jobs = [("held", n, w) for n in LISTEN_NOTES for w in ("today", "lag")]
    jobs += [("k314", p, w) for p in a.passages for w in ("today", "lag")]
    res = {}
    with get_context("spawn").Pool(min(a.workers, len(jobs))) as pool:
        for kind, item, which, y, notes in pool.imap_unordered(_listen_job, jobs):
            tag = "a_today" if which == "today" else "b_lag"
            name = item.replace("#", "s")
            if kind == "held":
                write_wav(d / f"{name}_mf_{tag}.wav", y[int(0.05 * FS) :])
            else:
                write_wav(d / f"k314_b{name}_{tag}.wav", y)
                r = ob_b.k314_notes(y, notes)
                res[f"{item} {which}"] = r
                print(f"K. 314 {item} {which}: in tune {r['in_tune']}/{r['of']}  off {r['off']}")
    write_references(d, list(LISTEN_NOTES), dyns=("mf",))
    (OUT / "listen_k314.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline=NL)


TRANSFER_NOTES = ("A#3", "C4", "E4", "G4", "A4", "C5", "E5", "A5", "C6")


def harmonics_of(x: np.ndarray, f0: float, n_h: int) -> np.ndarray:
    """|X| at k f0 (k = 1..n_h), Hann-windowed DFT on the exact frequencies (f0 refined by the
    strongest of +-30 c around it)."""
    w = np.hanning(x.size)
    t = np.arange(x.size) / FS
    xw = (x - x.mean()) * w

    def amp(f):
        return abs(np.sum(xw * np.exp(-2j * math.pi * f * t)))

    cands = f0 * 2 ** (np.linspace(-30, 30, 61) / 1200)
    f0 = float(cands[int(np.argmax([amp(c) for c in cands]))])
    return np.array([amp(k * f0) for k in range(1, n_h + 1)]), f0


def _transfer_job(note: str) -> dict:
    import os

    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    import oboe_behaviour as ob_b

    out, _c = ob_b.held_run(note, ob_b.VELS["mf"])
    i0, i1 = int(0.9 * FS), int(1.9 * FS)
    f0 = ob_b.hz(ob.midi_of(note))
    n_h = int(4000 // f0)
    p_in, f0r = harmonics_of(out["mouthpiece"][i0:i1], f0, n_h)
    p_out, _ = harmonics_of(out["radiated"][i0:i1], f0r, n_h)
    t_db = 20 * np.log10(p_out / p_in)
    return {"note": note, "f0": f0r, "f": (f0r * np.arange(1, n_h + 1)).tolist(),
            "T_db": (t_db - t_db[0]).tolist(),
            "p_in_db": (20 * np.log10(p_in / p_in[0])).tolist(),
            "p_out_db": (20 * np.log10(p_out / p_out[0])).tolist()}  # fmt: skip


def slope(f: np.ndarray, t_db: np.ndarray, m: np.ndarray) -> float:
    """dB per octave, least squares on log2 f, over the mask (nan under two points)."""
    return float(np.polyfit(np.log2(f[m]), t_db[m], 1)[0]) if m.sum() >= 2 else float("nan")


def transfer(a) -> None:
    """Today's radiation transfer per held note at mf: the radiated harmonics over the staple's
    (internal) pressure harmonics, dB re the fundamental's; its slope below and above ~1.3 kHz
    (dB / octave, least squares on log f)."""
    from multiprocessing import get_context

    with get_context("spawn").Pool(a.workers) as pool:
        rows = pool.map(_transfer_job, TRANSFER_NOTES)
    for r in rows:
        f, t = np.asarray(r["f"]), np.asarray(r["T_db"])
        lo = f < 1300
        r["slope_below"] = round(slope(f, t, lo), 1)
        r["slope_above"] = round(slope(f, t, ~lo & (f < 4000)), 1)
        cells = "  ".join(f"{fk:.0f}:{tk:+.0f}" for fk, tk in zip(f[:8], t[:8], strict=False))
        print(f"{r['note']:4s} T re h1 (dB): {cells}   slope < 1.3k {r['slope_below']:+.1f}"
              f" dB/oct, above {r['slope_above']:+.1f}")  # fmt: skip
    (OUT / "transfer.json").write_text(json.dumps(rows, indent=1), encoding="utf-8", newline=NL)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split(NL)[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("imp")
    p.add_argument("--variants", nargs="+", default=list(IMP_VARIANTS))
    p.add_argument("--workers", type=int, default=14)
    sub.add_parser("reinvert")
    p = sub.add_parser("best")
    p.add_argument("--src", nargs="+", required=True)
    p.add_argument("--cents", type=float, default=35.0)
    p.add_argument("--h1", type=float, default=3.0)
    p.add_argument("--top", type=int, default=4)
    p = sub.add_parser("listen")
    p.add_argument("--passages", nargs="+", default=["39-47", "32-47", "82-90"])
    p.add_argument("--workers", type=int, default=14)
    p = sub.add_parser("transfer")
    p.add_argument("--workers", type=int, default=9)
    a = ap.parse_args()
    cmds = {"imp": imp, "reinvert": reinvert, "best": best, "listen": listen, "transfer": transfer}
    cmds[a.cmd](a)


if __name__ == "__main__":
    main()
