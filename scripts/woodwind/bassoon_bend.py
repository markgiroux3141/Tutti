"""Does the bassoon's folding move its resonances? (the user, 2026-12-10: "is our bassoon a
straight tube, or is it bend ... like a real bassoon? Would there be any effect on resonance
between these two configurations?" and "we could do it just for completeness and to rule it
out").

Our tube is straight: one 1D bore along the centreline (``bassoon.Body.bore``). A real bassoon bends
twice: the bocal's gentle crook, and the boot's U-turn (the wing's and the boot's narrow bore down,
the boot's wide bore and the long joint up, joined at the boot's foot). At our frequencies (the
bore 4-40 mm wide, the 8th peak of a low note ~40 cm long) a bend acts as a small change of the
effective length plus a small local impedance change (Keefe & Benade 1983; Felix, Dalmont &
Nederveen 2012: a few cents at most for realistic bends, more on the higher resonances; provisional:
model knowledge, the papers not re-read). No measured U-turn's dimensions are in hand, so each
mechanism is swept over a generous range at the turn's plausible places:

- ``cavity``: the foot's chamber, an extra volume V (2 / 5 / 10 cm^3; the bore there holds ~3.6 cm^3
  per cm) spread over 20 mm (raised cosine);
- ``length``: the effective length changed by dL at the turn (+-10 / +-20 mm: the inner and outer
  walls' paths of a U of ~20 mm centreline radius differ by ~+-35 mm);
- ``narrow``: the flow's constriction round a sharp turn, the radius x (1 - a) over 20 mm (a 10 /
  20 %);
- ``bocal``: the crook's bend as dL +-5 / +-10 mm at its middle.

The turn's place: between the boot's narrow bore's last profile knot (1.121 m from the bocal's
input) and its wide bore's first holes (1.238 m): 1.15 / 1.20 / 1.25 m (provisional: model
knowledge, from the Fig. 7 hole map and the Graz list's boot diameters).

Per variant and note (A#1 C2 E2 G2 C3 D3, main's fingerings, the reed's volume as
bassoon_bore_sensitivity.py): the note's peak (cents), the octave's and the twelfth's peaks re the
note's (dB), peaks 4-8 re the note's, and the octave peak's harmonicity (cents re 2 f1). Linear, the
passive tube only.

    uv run python scripts/woodwind/bassoon_bend.py --jobs 2

Writes reports/woodwind/bassoon/bore_design/bend.json.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import bassoon_bore_sensitivity as bs  # noqa: E402

OUT = ROOT / "reports/woodwind/bassoon/bore_design"
SPAN_M = 0.020
TURNS_M = (1.15, 1.20, 1.25)
BOCAL_MID_M = 0.164
VARIANTS: list[tuple[str, float, float]] = [("base", 0.0, 0.0)]
VARIANTS += [("cavity", x, v) for x in TURNS_M for v in (2e-6, 5e-6, 10e-6)]
VARIANTS += [("length", x, d) for x in TURNS_M for d in (-0.02, -0.01, 0.01, 0.02)]
VARIANTS += [("narrow", x, a) for x in TURNS_M for a in (0.1, 0.2)]
VARIANTS += [("bocal", BOCAL_MID_M, d) for d in (-0.01, -0.005, 0.005, 0.01)]


def window(xs: np.ndarray, xc: float) -> np.ndarray:
    """A raised cosine SPAN_M wide at xc (peak 1; its integral SPAN_M / 2)."""
    u = (xs - xc) / SPAN_M
    return np.where(np.abs(u) < 0.5, 0.5 * (1 + np.cos(2 * math.pi * u)), 0.0)


def bent(kind: str, x0: float, val: float, bore, xs, r, shift):
    """The bore with the bend's variant at x0 (m from the bocal's input)."""
    xc = x0 + shift
    if kind == "base":
        return bore
    if kind == "cavity":
        ds = val / (SPAN_M / 2) * window(xs, xc)  # extra area, integral = V
        r_new = np.sqrt(r * r + ds / math.pi)
        return replace(bore, profile_x_m=tuple(xs), profile_r_m=tuple(r_new))
    if kind == "narrow":
        r_new = r * (1 - val * window(xs, xc))
        return replace(bore, profile_x_m=tuple(xs), profile_r_m=tuple(r_new))
    # length / bocal: insert (val > 0) a straight piece at xc, or remove (val < 0) the bore past it
    rc = float(np.interp(xc, xs, r))
    keep = xs <= xc
    tail = xs > xc + max(-val, 0.0)
    px = np.concatenate([xs[keep], [xc + max(val, 0.0)] if val > 0 else [], xs[tail] + val])
    pr = np.concatenate([r[keep], [rc] if val > 0 else [], r[tail]])
    hx = tuple(h + val if h > xc else h for h in bore.hole_x_m)
    return replace(bore, length_m=bore.length_m + val, profile_x_m=tuple(px),
                   profile_r_m=tuple(pr), hole_x_m=hx)  # fmt: skip


def one(args: tuple) -> dict:
    note, kind, x0, val = args
    bore, xs, r, shift, body = bs.base_bore()
    vol = bs.reed_volume(note, body)
    fk = bs.base_peaks(bs.z_of(bore, note, body, vol), bs.b3.hz(bs.b3.midi(note)))
    pk = bs.track(bs.z_of(bent(kind, x0, val, bore, xs, r, shift), note, body, vol), fk)
    m = bs.measures(pk)
    m["harm_c"] = 1200 * math.log2(pk[1][0] / (2 * pk[0][0]))
    return {"note": note, "kind": kind, "x0_m": x0, "val": val, **m}


def label(kind: str, x0: float, val: float) -> str:
    if kind == "cavity":
        return f"cavity {val * 1e6:4.0f} cm3 @{x0:.2f}"
    if kind == "narrow":
        return f"narrow {val:4.0%}    @{x0:.2f}"
    return f"{kind:6} {val * 1e3:+4.0f} mm   @{x0:.2f}"


def report(rows: list[dict]) -> None:
    notes = list(dict.fromkeys(r["note"] for r in rows))
    base = {r["note"]: r for r in rows if r["kind"] == "base"}
    print("base: note  f1 Hz  octave / twelfth / peaks 4-8 re the note, dB | "
          "octave's harmonicity c")  # fmt: skip
    for n in notes:
        b = base[n]
        print(f"      {n:4} {b['f1_hz']:6.1f}  {b['oct_db']:+5.1f} / {b['twelfth_db']:+5.1f} / "
              f"{b['formant_db']:+5.1f} | {b['harm_c']:+5.0f}")  # fmt: skip
    print("\nchange per variant: note c | octave dB | twelfth dB | octave's harmonicity c")
    print(" " * 26 + "".join(f"| {n:^23}" for n in notes))
    worst = {"c": 0.0, "oct": 0.0, "tw": 0.0, "harm": 0.0}
    for kind, x0, val in VARIANTS[1:]:
        cells = []
        for n in notes:
            q = next(r for r in rows if r["note"] == n and r["kind"] == kind and r["x0_m"] == x0
                     and r["val"] == val)  # fmt: skip
            b = base[n]
            d = {
                "c": 1200 * math.log2(q["f1_hz"] / b["f1_hz"]),
                "oct": q["oct_db"] - b["oct_db"],
                "tw": q["twelfth_db"] - b["twelfth_db"],
                "harm": q["harm_c"] - b["harm_c"],
            }
            for k in worst:
                worst[k] = max(worst[k], abs(d[k]))
            cells.append(f"{d['c']:+4.0f} {d['oct']:+5.2f} {d['tw']:+5.2f} {d['harm']:+4.0f}")
        print(f"  {label(kind, x0, val):24}" + "".join(f"| {c:23}" for c in cells))
    print(
        f"\nlargest change over all variants and notes: note {worst['c']:.0f} c, octave "
        f"{worst['oct']:.2f} dB, twelfth {worst['tw']:.2f} dB, harmonicity {worst['harm']:.0f} c"
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", nargs="?", default="run", choices=["run", "report"])
    ap.add_argument("--notes", nargs="+", default=bs.NOTES)
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()
    path = OUT / "bend.json"
    if a.cmd == "report":
        report(json.loads(path.read_text(encoding="utf-8"))["rows"])
        return
    t0 = time.perf_counter()
    tasks = [(n, *v) for n in a.notes for v in VARIANTS]
    with ProcessPoolExecutor(max_workers=a.jobs) as ex:
        rows = list(ex.map(one, tasks, chunksize=4))
    OUT.mkdir(parents=True, exist_ok=True)
    meta = {"span_m": SPAN_M, "turns_m": TURNS_M, "bocal_mid_m": BOCAL_MID_M,
            "elapsed_s": time.perf_counter() - t0}  # fmt: skip
    path.write_text(json.dumps({"meta": meta, "rows": rows}, default=float), encoding="utf-8",
                    newline="\n")  # fmt: skip
    report(rows)
    print(f"[{time.perf_counter() - t0:.0f} s]")


if __name__ == "__main__":
    main()
