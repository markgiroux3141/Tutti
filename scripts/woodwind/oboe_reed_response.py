"""The physical reed aimed at the real reed's measured response.

Plan: docs/woodwind/OBOE_REED_RESPONSE_PLAN.md. The behavioural reed (oboe_behaviour.py, B0-B3)
was falsified by ear: a prescribed opening sounds synthesized, so the reed must be physical. What
it left is a measurement (``oboe_behaviour.py response``): per harmonic, the opening the real reed
makes per unit drop, from the inversion of Iowa through our body (86 cells). Below ~1.7 kHz it is
flat (|S/dp| -25 to -28 dB re 1 mm^2/kPa, IQR 3-5 dB), lagging ~15-35 deg, on every note and
dynamic. Today's reed has the same compliance within ~4 dB but no lag and a resonance's phase turn
at 1.3-2.2 kHz, and it works far more open (mean 0.23-0.72 of S0 against the real 0.06-0.22).

R1 (``r1``): today's reed moved toward that with the knobs it already has, per note, from the
first sample: the beating pressure p_M x (S0 shrinks with it, the compliance kept: the operating
point), the resonance x (a stiffer reed: flat further up) and the damping as a Q. Held notes at mf
on the Python reference (hooks off), scored on the B0 spec (``oboe_behaviour.score_note``) and
read for the register.

Probes only: nothing in the engine, the instrument or its config changes.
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
sys.path.insert(0, str(ROOT))

import oboe_behaviour as ob_b  # noqa: E402

OUT = ROOT / "reports" / "woodwind" / "oboe" / "reed_response"
NL = chr(10)
R1_NOTES = ("A#3", "C4", "E4", "G4", "A4", "C5", "E5", "A5", "C6")
R1_PM = (
    1.0,
    0.6,
)  # p_M x: 0.6 puts the closing near the real reed's local ~7-8 kPa (response.json)
R1_FR = (
    1.0,
    1.5,
    2.0,
)  # resonance x (design: swept; flat to 1.7 kHz asks for a resonance above it)
R1_Q = (None, 1.0, 0.5)  # None: today's damping (1/s); else damping = 2 pi f_r / Q (design: swept)


def variant_ctl(ctl, pm: float, fr: float, q: float | None):
    """Today's held-note controls with the reed's cell moved (copies)."""
    from dataclasses import replace

    f_r = np.asarray(ctl.reed_hz, float) * fr
    damp = np.asarray(ctl.damping_s, float) if q is None else 2 * math.pi * f_r / q
    return replace(ctl, p_m_pa=np.asarray(ctl.p_m_pa, float) * pm, reed_hz=f_r, damping_s=damp)


def _r1_job(args) -> dict:
    note, pm, fr, q = args
    import os

    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    import oboe_god as god
    import oboe_reed_edge as ore

    from tutti.woodwind import oboe as ob
    from tutti.woodwind import oboe_design as od

    m = ob.midi_of(note)
    base = ore.held(od.main_oboe(), m, 1, ob_b.VELS["mf"], ob_b.HELD_S)
    ctl = variant_ctl(base, pm, fr, q)
    out, _c = ob_b.held_run(note, ob_b.VELS["mf"], ctl=ctl)
    meas = ob_b.measure_model(out["radiated"], m)
    row = {"note": note, "pm": pm, "fr": fr, "q": q, "meas": meas}
    i0, i1 = int(0.86 * ob_b.FS_SIM), int(1.94 * ob_b.FS_SIM)
    row["level_db"] = ob_b._r(
        20 * math.log10(float(np.sqrt(np.mean(out["radiated"][i0:i1] ** 2))) + 1e-30), 2
    )
    if meas.get("speaks"):
        row["score"] = ob_b.score_note(meas, note, "mf")
        ph = ob_b.clock_phase_q(out["mouthpiece"], ob_b.hz(m))
        s = god.fold_clock(np.asarray(out["reed"], float), ph) * 1e6
        p = god.fold_clock(out["mouthpiece"], ph) / 1e3
        s0 = float(np.median(ctl.p_m_pa[i0:i1] / ctl.k_s_pa_m2[i0:i1])) * 1e6
        mouth = float(np.median(ctl.mouth_pa[i0:i1])) / 1e3
        resp = ob_b.apparent_response(s, mouth - p, ob_b.hz(m))
        row["operating"] = {
            "mean_s0": ob_b._r(float(s.mean() / s0), 3),
            "shut": ob_b._r(float(np.mean(s < ob_b.SHUT * s0)), 3),
            "mean_mm2": ob_b._r(float(s.mean()), 3),
        }
        row["response"] = {
            "f": resp["f"].tolist(),
            "H_db": np.round(20 * np.log10(np.abs(resp["H"])), 1).tolist(),
            "H_deg": np.round(np.degrees(np.angle(resp["H"])), 0).tolist(),
            "S_rel_db": np.round(resp["S_rel_db"], 1).tolist(),
        }
    return row


def label(r: dict) -> str:
    q = "today" if r["q"] is None else f"{r['q']:g}"
    return f"pm{r['pm']:g} fr{r['fr']:g} Q{q}"


def r1(a) -> None:
    from multiprocessing import get_context

    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(n, pm, fr, q) for n in a.notes for pm in R1_PM for fr in R1_FR for q in R1_Q]
    with get_context("spawn").Pool(a.workers) as pool:
        rows = list(pool.imap_unordered(_r1_job, jobs))
    order = {n: i for i, n in enumerate(a.notes)}
    rows.sort(key=lambda r: (label(r), order[r["note"]]))
    (OUT / "r1.json").write_text(json.dumps(rows, indent=1), encoding="utf-8", newline=NL)
    summarize(rows, a.notes)


def summarize(rows: list[dict], notes) -> None:
    """Per variant: the notes in their register and in tune, the B0 checks passed, the top and
    the 1-2 kHz share vs Iowa, the level vs today, the opening's 1.3-1.7 kHz harmonics re h1."""
    spec = ob_b.load_spec()["notes"]
    today = {r["note"]: r for r in rows if r["pm"] == 1.0 and r["fr"] == 1.0 and r["q"] is None}
    by = {}
    for r in rows:
        by.setdefault(label(r), []).append(r)
    print(
        "variant            plays  B0 pass  top-Iowa  1-2k-Iowa  h1-Iowa  level-today  S@1.3-1.7k"
    )
    for lab, rs in by.items():
        plays, ps, of, dtop, d12, dh1, dlev, sf = 0, 0, 0, [], [], [], [], []
        for r in rs:
            mm = r["meas"]
            iw = spec[r["note"]]["iowa"]["mf"]
            if not mm.get("speaks"):
                continue
            ok = abs(mm["cents"]) <= ob_b.IN_TUNE_C and set(mm["words"]) <= {"note"}
            plays += ok
            ps += r["score"]["pass"]
            of += r["score"]["of"]
            if ok:
                dtop.append(mm["top_db"] - iw["top_db"])
                d12.append(mm["bands"]["1-2k"] - iw["bands"]["1-2k"])
                dh1.append(mm["h1_db"] - iw["h1_db"])
                dlev.append(r["level_db"] - today[r["note"]]["level_db"])
                f = np.asarray(r["response"]["f"])
                w = (f >= 1300) & (f < 1700)
                if w.any():
                    sf.append(float(np.max(np.asarray(r["response"]["S_rel_db"])[w])))

        def med(x):
            return f"{np.median(x):+6.1f}" if x else "   -  "

        print(f"{lab:18s} {plays:2d}/{len(rs):<2d}  {ps:3d}/{of:<3d}  {med(dtop)}    {med(d12)}    "
              f"{med(dh1)}   {med(dlev)}      {med(sf)}")  # fmt: skip
    print("(real reed, mf: the opening's 1.3-1.7 kHz harmonics re h1 +5.8 dB; today -6.2)")
    print("per note (top-Iowa / cents / words) for the variants that play most:")
    best = sorted(by, key=lambda k: -sum(
        1 for r in by[k] if r["meas"].get("speaks") and abs(r["meas"]["cents"]) <= ob_b.IN_TUNE_C
        and set(r["meas"]["words"]) <= {"note"}))[:6]  # fmt: skip
    for lab in best:
        cells = []
        for n in notes:
            r = next(x for x in by[lab] if x["note"] == n)
            mm = r["meas"]
            if not mm.get("speaks"):
                cells.append(f"{n} sil")
                continue
            iw = spec[n]["iowa"]["mf"]
            cells.append(f"{n} {mm['top_db'] - iw['top_db']:+.0f}/{mm['cents']:+.0f}/"
                         f"{','.join(mm['words'])}")  # fmt: skip
        print(f"  {lab}: " + "  ".join(cells))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split(NL)[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("r1")
    p.add_argument("--notes", nargs="*", default=list(R1_NOTES))
    p.add_argument("--workers", type=int, default=14)
    p = sub.add_parser("summary")
    p.add_argument("--notes", nargs="*", default=list(R1_NOTES))
    a = ap.parse_args()
    if a.cmd == "r1":
        r1(a)
    else:
        summarize(json.loads((OUT / "r1.json").read_text("utf-8")), a.notes)


if __name__ == "__main__":
    main()
