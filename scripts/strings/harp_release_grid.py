"""The release pass's fit data (docs/strings/HARP_DARKER_RICHER_HANDOFF.md, leads A + B).

- ``grid``: the fingertip's end radius R x the grip (the slide growing with the grip, 0.4 mm at
  2 N plus 0.133 mm a newton), one note through the box per cell, measured as the real notes are
  (the share above 2 kHz in the first 30 ms and 30-300 ms, the 0-300 ms centroid, the level,
  partials 2-8) with the release's numbers -> ``grip_grid_<tag>.json``;
- ``real``: the same measures on VCSL / RWC's notes -> ``real_refs.json``.

    uv run python scripts/strings/harp_release_grid.py grid 1,1.5,2,3 2,3,4,5,6.5,8,10 10,3 a
    uv run python scripts/strings/harp_release_grid.py grid 1,1.5,2,3 2,3,4,5,6.5,8,10 14,30 b
    uv run python scripts/strings/harp_release_grid.py real

~5 s a cell after the coupled modes' build (~1-2 min a process); the two grids ~10 min side by
side. Then ``harp_release_fit.py``.
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")

import dataclasses  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

from tutti.core.common import FS, REPO  # noqa: E402
from tutti.strings.harp import coupled as hc  # noqa: E402
from tutti.strings.harp import finger as hf  # noqa: E402
from tutti.strings.harp import strings as hs  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_attacks as ha  # noqa: E402

OUT = REPO / "reports" / "strings" / "harp" / "release"
REAL_NOTES = {"3": "B6", "10": "B5", "14": "E5", "17": "B4", "24": "B3", "28": "E3", "30": None,
              "38": "B1", "42": "E1"}  # fmt: skip


def centroid(x: np.ndarray, fs: float, f0: float, t_s: float = 0.3) -> float:
    """The power spectrum's centroid over ``t_s`` from the onset (10 % of the peak), > f0 / 2."""
    on = int(np.argmax(np.abs(x) > 0.1 * np.max(np.abs(x))))
    seg = x[on : on + int(t_s * fs)]
    seg = seg * np.hanning(seg.size)
    sp = np.abs(np.fft.rfft(seg, 1 << 16)) ** 2
    f = np.fft.rfftfreq(1 << 16, 1 / fs)
    band = f > 0.5 * f0
    return float((f[band] * sp[band]).sum() / sp[band].sum())


def slide_for(grip_n: float) -> float:
    return 1e-3 * (0.4 + (grip_n - 2.0) * 0.4 / 3.0)


def measure(y: np.ndarray, f0: float) -> dict:
    a = ha.measure(y, f0, FS)
    return {
        "hf": a["hf_share_0_30ms"],
        "hf2": a["hf_share_30_300ms"],
        "cen": round(centroid(y, FS, f0)),
        "lvl": a["level_dbfs_first_s"],
        "p2_8": [round(p, 1) for p in a["partials_db_re_1"][1:8]],
    }


def grid(radii: list[float], grips: list[float], labels: list[str], tag: str) -> None:
    res = {}
    for lab in labels:
        f0 = hs.string(lab).frequency_hz
        for r_mm in radii:
            pad = dataclasses.replace(hf.Pad(), tip_radius_m=r_mm * 1e-3)
            for grip in grips:
                t0 = time.time()
                g = dataclasses.replace(hf.Gesture(), grip_n=grip, slide_m=slide_for(grip))
                perf = hc.perform([hc.FingerAt(0.05, lab, g, pad)], 1.3)
                m = measure(hc.sound(perf), f0)
                w = perf.windows[0][2]
                m.update(
                    D_mm=round(w.release["displacement_m"] * 1e3, 3),
                    V=round(w.release["speed_m_s"], 3),
                    slip_ms=round(w.release["slip_s"] * 1e3, 2),
                    kin=round(w.release["kinetic_share_triangles"], 3),
                    ang=round(w.release["angle_deg"], 1),
                )
                res[f"{lab} R{r_mm} g{grip}"] = m
                print(f"{lab:>2} R {r_mm} g {grip}: {m} ({time.time() - t0:.0f} s)", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"grip_grid_{tag}.json").write_text(
        json.dumps(res, indent=1), encoding="utf-8", newline="\n"
    )


def real() -> None:
    out = {}
    for lab, name in REAL_NOTES.items():
        f0 = hs.string(lab).frequency_hz
        srcs = [(f"VCSL {d}", ha.vcsl(name, d)) for d in ("mf", "f")] if name else []
        srcs += [(f"RWC {d}", ha.rwc(lab, d)) for d in ("P", "M", "F")]
        for k, y in srcs:
            if y is not None:
                out[f"{lab} {k}"] = m = measure(y[: int(1.5 * FS)], f0)
                print(f"{lab:>2} {name} {k}: {m}", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "real_refs.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")


def main() -> None:
    if sys.argv[1] == "grid":
        floats = [[float(v) for v in a.split(",")] for a in sys.argv[2:4]]
        grid(floats[0], floats[1], sys.argv[4].split(","), sys.argv[5])
    else:
        real()


if __name__ == "__main__":
    main()
