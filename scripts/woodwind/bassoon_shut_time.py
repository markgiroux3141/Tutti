"""How long the deep reed stays shut, and how often it closes, against Ishibashi & Idogawa 1985's
measured G2 (B-193; the top's hunt after B-192).

B-161 found the deep reed's G2 closing at the measured speed but shut twice as long and closing ~2.3
times a period (his once). A pulse open for less of the period is narrower, so carries more high
harmonics: does the shut time, or the extra closings, track the top's excess note by note?

The traces: the bare deep reed's tip profile (``reports/woodwind/bassoon/mesh/profile_27x15_*.npz``,
bassoon_mesh.py's runs of bassoon_soft_seal's bare reed at the default 27 x 15 grid, the last 0.8 s;
each tip vertex's gap), the slit's area S(t) as the gaps' integral across the tip. The measures are
bassoon_corners.edges' (Fig. 8's: v = 1 - S / S_max per pulse; close, open, foot, w50, w90), plus
the closings a period (pulses / f0) and the share of the period fully shut (S under 1 % of its 99th
percentile). The excess: the same bare reed's radiated clip minus TinySOL
(``sphere/film_vs_sphere.json``, B-192's re-render, the sustain's partials per band).

    uv run python scripts/woodwind/bassoon_shut_time.py
"""

import json
from pathlib import Path

import bassoon_corners as bc
import bassoon_sphere as bs
import numpy as np

from tutti.woodwind.air import FS_SIM

ROOT = Path(__file__).resolve().parents[2]
BASSOON = ROOT / "reports/woodwind/bassoon"
NOTES = ("C2", "E2", "G2", "C3", "D3")
DYNS = ("pp", "ff")
OUT = BASSOON / "corners/shut_time.json"
TOP = ("2-4k", "4-8k", "8-16k")


def area(path: Path) -> np.ndarray:
    d = np.load(path)
    g = np.clip(np.asarray(d["gaps"], float), 0.0, None)
    return np.trapezoid(g, d["y"], axis=1)


def main() -> None:
    exc = {
        (r["note"], r["dyn"]): r["bare-TinySOL"]
        for r in json.loads((BASSOON / "sphere/film_vs_sphere.json").read_text(encoding="utf-8"))[
            "rows"
        ]
        if "bare-TinySOL" in r
    }
    rows = []
    print("Ishibashi G2 (loud / soft): close 0.24-0.26 / 0.42-0.45, open 0.14-0.60 / 0.26, "
          "w50 1.47 / 1.29-1.34, w90 0.60-1.09 / 0.61-0.63 ms; one closing a period")  # fmt: skip
    print("note dyn | f0     | closings/T shut%T | close  open  foot   w50   w90 ms | w50%T w90%T "
          "| bare-TinySOL 2-4k 4-8k 8-16k")  # fmt: skip
    for note in NOTES:
        for dyn in DYNS:
            p = BASSOON / f"mesh/profile_27x15_{note}_{dyn}.npz"
            if not p.exists():
                continue
            s = area(p)
            s = s[s.size // 4 :]  # the sustain: the last 0.6 s
            f0 = bs.f_nom(note)
            e = bc.edges(s / np.percentile(s, 99), FS_SIM)
            shut = float(np.mean(s < 0.01 * np.percentile(s, 99)))
            row = {"note": note, "dyn": dyn, "f0_hz": f0, "shut_share": shut}
            if e:
                row |= e
                row["closings_per_period"] = e["pulses_per_s"] / f0
            row["excess"] = exc.get((note, dyn))
            rows.append(row)
            t_ms = 1e3 / f0
            x = row["excess"] or {}
            if e:
                print(f"{note:4} {dyn}  | {f0:6.1f} | {row['closings_per_period']:9.2f} "
                      f"{100 * shut:5.1f} | {e['close_ms']:5.2f} {e['open_ms']:5.2f} "
                      f"{e['foot_ms']:5.2f} {e['w50_ms']:5.2f} {e['w90_ms']:5.2f}    | "
                      f"{100 * e['w50_ms'] / t_ms:5.1f} {100 * e['w90_ms'] / t_ms:5.1f} | "
                      + " ".join(f"{x.get(k, float('nan')):+6.1f}" for k in TOP))  # fmt: skip
            else:
                print(f"{note:4} {dyn}  | {f0:6.1f} | no pulses (never shut)")
    OUT.write_text(json.dumps({"rows": rows}, indent=1), encoding="utf-8", newline="\n")
    print(OUT)


if __name__ == "__main__":
    main()
