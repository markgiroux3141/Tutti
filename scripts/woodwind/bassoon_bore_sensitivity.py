"""Where along the bassoon's bore the octave's peak is made (the user, 2026-12-10: "the sensitivity
map to see if there's a geometry that puts the octave below the note, and if this allows us to
reach a pp state for that note").

The onset bisection (bassoon_onset_bisect.py) found the deep reed's onset soft where the note's
impedance peak leads (test tubes t0 / t25 C3, the octave's -10 / -7 dB re the note's) and a jump
with hysteresis where it doesn't (t50 E2 +0.5 dB; main's C3 +2 dB, which goes to the octave from
1.5 kPa). The bassoon's bore makes its octave peak taller than its first on every low note (ours
+4.5 dB on Bb1; Grothe 2014 Fig. 2.14's measured bassoon +6.3 dB), and the holes' size barely moves
it (x 0.5 .. 2 radius: +-0.5 dB). Which part of the bore does?

A local bump of the radius (x (1 + a exp(-((x - x0) / w)^2 / 2)), w 25 mm, a +-10 %) at each place
x0 along main's bore (from the bocal's input; the reed's channel untouched), main's fingerings,
the reed's volume as ``bassoon_hb.tube``: the input impedance's peaks tracked from the unbumped
tube's, and per bump the change of

- the note's peak frequency (cents),
- the octave's peak re the note's (dB; negative: the note gains),
- the twelfth's (the third peak) re the note's,
- peaks 4-8 (the formant's region for the low notes; B-177: lose them, lose the nasal mids).

Linear: the passive tube only.

    uv run python scripts/woodwind/bassoon_bore_sensitivity.py --jobs 2

Writes reports/woodwind/bassoon/bore_design/sensitivity.json.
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

import bassoon_b3 as b3  # noqa: E402

from tutti.woodwind import bassoon as bn  # noqa: E402
from tutti.woodwind import bassoon_reed as br  # noqa: E402
from tutti.woodwind import bore_impedance as bi  # noqa: E402
from tutti.woodwind.bassoon_design import main_bassoon  # noqa: E402

OUT = ROOT / "reports/woodwind/bassoon/bore_design"
NOTES = ["A#1", "C2", "E2", "G2", "C3", "D3"]
FREQS = np.arange(30.0, 1700.0, 0.25)
DX_M = 0.002  # the bumped profile's knots
WIDTH_M = 0.025
AMPS = (0.1, -0.1)
N_PEAKS = 8


def base_bore():
    """main's bore (reed=True) on dense knots, and the bocal's input's x on it."""
    body = main_bassoon()
    bore = body.bore(reed=True)
    shift = bore.hole_x_m[0] - body.holes[0].x_m
    xs = np.unique(np.concatenate([np.arange(0.0, bore.length_m, DX_M), bore.profile_x_m,
                                   [bore.length_m]]))  # fmt: skip
    return bore, xs, bore.radius(xs), shift, body


def bumped(x0_m: float, amp: float, bore, xs, r, shift):
    """The bore with the bump at x0 (from the bocal's input)."""
    if amp == 0.0:
        return bore
    g = amp * np.exp(-0.5 * ((xs - (x0_m + shift)) / WIDTH_M) ** 2)
    g[xs < shift] = 0.0  # the reed's channel untouched
    return replace(bore, profile_x_m=tuple(xs), profile_r_m=tuple(r * (1 + g)))


def reed_volume(note: str, body) -> float:
    m = b3.midi(note)
    reed = br.with_grothe_veq(br.embouchure(b3.lip_force_n(m, "pp", "paired")),
                              body.reed_channel_m3())  # fmt: skip
    return reed.volume_m3 + br.pump_volume_m3(reed)


def z_of(bore, note: str, body, vol: float) -> np.ndarray:
    area = np.zeros((1, len(body.holes)))
    for h in bn.open_holes(note):
        area[0, h] = math.pi * body.holes[h].b_m ** 2
    return np.abs(bi.input_impedance(bore, area, FREQS, reed_volume_m3=vol,
                                     wall=b3.WALLS["engine"])[0])  # fmt: skip


def base_peaks(z: np.ndarray, f_note: float) -> list[float]:
    """The note's peak (the tallest within a fifth of its pitch) and the next N_PEAKS - 1 up."""
    db = 20 * np.log10(z)
    k = np.flatnonzero((db[1:-1] > db[:-2]) & (db[1:-1] > db[2:])) + 1
    k = k[db[k] > db.max() - 40]
    near = [i for i in k if abs(1200 * math.log2(FREQS[i] / f_note)) < 700]
    i1 = max(near, key=lambda i: db[i])
    up = [i for i in k if FREQS[i] > FREQS[i1] * 1.3][: N_PEAKS - 1]
    return [float(FREQS[i]) for i in [i1, *up]]


def track(z: np.ndarray, fk: list[float]) -> list[tuple[float, float]]:
    """Each base peak's nearest maximum within +-6 %: (f, dB)."""
    db = 20 * np.log10(z)
    out = []
    for f in fk:
        j = np.flatnonzero(np.abs(FREQS / f - 1) < 0.06)
        i = j[np.argmax(db[j])]
        out.append((float(FREQS[i]), float(db[i])))
    return out


def measures(pk: list[tuple[float, float]]) -> dict:
    (f1, d1), (_, d2), (_, d3) = pk[0], pk[1], pk[2]
    return {"f1_hz": f1, "oct_db": d2 - d1, "twelfth_db": d3 - d1,
            "formant_db": float(np.mean([d for _, d in pk[3:]])) - d1,
            "peaks": pk}  # fmt: skip


def one(args: tuple) -> dict:
    note, x0, amp = args
    bore, xs, r, shift, body = base_bore()
    vol = reed_volume(note, body)
    fk = base_peaks(z_of(bore, note, body, vol), b3.hz(b3.midi(note)))
    m = measures(track(z_of(bumped(x0, amp, bore, xs, r, shift), note, body, vol), fk))
    return {"note": note, "x0_m": x0, "amp": amp, **m}


def report(rows: list[dict]) -> None:
    base = {r["note"]: r for r in rows if r["amp"] == 0.0}
    print("base: note  f1 Hz  octave / twelfth / peaks 4-8 re the note's peak, dB")
    for n, b in base.items():
        print(f"      {n:4} {b['f1_hz']:6.1f}  {b['oct_db']:+5.1f} / {b['twelfth_db']:+5.1f} / "
              f"{b['formant_db']:+5.1f}")  # fmt: skip
    for amp in AMPS:
        print(f"\nradius {amp:+.0%} bump at x (m from the bocal's input): change of the octave re "
              "the note dB | the note's cents | peaks 4-8 re the note dB")  # fmt: skip
        notes = list(base)
        print("   x   " + "".join(f"| {n:^19}" for n in notes))
        xs = sorted({r["x0_m"] for r in rows if r["amp"] == amp})
        for x in xs:
            cells = []
            for n in notes:
                r = next(q for q in rows if q["note"] == n and q["amp"] == amp and q["x0_m"] == x)
                b = base[n]
                dc = 1200 * math.log2(r["f1_hz"] / b["f1_hz"])
                cells.append(f"{r['oct_db'] - b['oct_db']:+5.1f} {dc:+5.0f}c "
                             f"{r['formant_db'] - b['formant_db']:+5.1f}")  # fmt: skip
            print(f"  {x:4.2f} " + "".join(f"| {c:19}" for c in cells))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", nargs="?", default="run", choices=["run", "report"])
    ap.add_argument("--notes", nargs="+", default=NOTES)
    ap.add_argument("--step", type=float, default=0.06, help="m between bump places")
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()
    path = OUT / "sensitivity.json"
    if a.cmd == "report":
        report(json.loads(path.read_text(encoding="utf-8"))["rows"])
        return
    t0 = time.perf_counter()
    places = np.round(np.arange(0.0, 2.45, a.step), 3)
    tasks = [(n, 0.0, 0.0) for n in a.notes]
    tasks += [(n, float(x), amp) for n in a.notes for x in places for amp in AMPS]
    with ProcessPoolExecutor(max_workers=a.jobs) as ex:
        rows = list(ex.map(one, tasks, chunksize=4))
    OUT.mkdir(parents=True, exist_ok=True)
    meta = {"width_m": WIDTH_M, "amps": AMPS, "dx_m": DX_M, "elapsed_s": time.perf_counter() - t0}
    path.write_text(json.dumps({"meta": meta, "rows": rows}, default=float), encoding="utf-8",
                    newline="\n")  # fmt: skip
    report(rows)
    print(f"[{time.perf_counter() - t0:.0f} s]")


if __name__ == "__main__":
    main()
