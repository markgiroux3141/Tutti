"""The wound strings' longitudinal loss (``eta_long``) against the real recordings' ceiling: the
depth pass's step 2b (docs/strings/HARP_STRING_DEPTH_BUILD_HANDOFF.md).

Each of strings 34 / 38 / 41 / 42 / 45 is plucked once (HP1's pluck, 5 N) without the axial
force; the axial force is then recomputed with eta_long at each of ``ETAS`` and the sound's
first and second longitudinal peaks, its largest off-series peak and its share above 2 kHz are
printed. The real ceiling is ``reports/strings/harp/depth/measure_bass.json``'s off-series peaks
(``harp_depth_measure.py bass``). ~100 s a string.

    uv run python scripts/strings/harp_eta_long_scan.py [rad]   # rad: hp2 (default) / box

Output: reports/strings/harp/depth/eta_long_scan.txt (by hand: redirect stdout).
"""

from __future__ import annotations

import math
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_attacks as ha  # noqa: E402
import harp_depth_measure as hd  # noqa: E402

from tutti.strings.harp import coupled as hc  # noqa: E402
from tutti.strings.harp import strings as hs  # noqa: E402

ETAS = (0.002, 0.01, 0.025, 0.05, 0.1)
STRINGS = ("34", "38", "41", "42", "45")


def main() -> None:
    rad = sys.argv[1] if len(sys.argv) > 1 else "hp2"
    cfg = hs.load()
    for lab in STRINGS:
        t0 = time.time()
        s = hs.string(lab)
        d = s.core_diameter_m
        f_l = math.sqrt(s.youngs_modulus_pa * math.pi * d * d / 4 / s.mu) / (2 * s.length_m)
        perf = hc.perform([hc.PluckAt(0.0, lab, hs.Pluck(force_n=5.0))], 1.6, axial=False)
        _, _, c, amp = perf.segments[0]
        n = perf.forces.shape[1]
        tt = np.arange(n) / perf.fs
        sel = np.ones(n, dtype=bool)
        row = next(r for r in cfg["strings"] if r["label"] == lab)
        old = row.get("eta_long")
        out = [("no axial", hc.sound(perf, axial=False, rad=rad))]
        for eta in ETAS:
            row["eta_long"] = eta  # hs.string reads the loaded config afresh
            ax = np.zeros_like(perf.axial)
            hc._axial(c, amp, sel, tt, ax)
            p2 = hc.Performance(perf.forces, ax, perf.segments, perf.fs)
            out.append((f"eta {eta}", hc.sound(p2, rad=rad)))
        row["eta_long"] = old
        print(
            f"string {lab}: f0 {s.frequency_hz:.1f}, first longitudinal {f_l:.1f} Hz"
            f" ({time.time() - t0:.0f} s)",
            flush=True,
        )
        nn = np.arange(1, 60)
        fp = nn * s.frequency_hz * np.sqrt(1 + s.inharmonicity() * nn * nn)
        for tag, y in out:
            spec, f = hd.spectrum_db(y, 0.0, 1.0)
            half = 0.2 * s.frequency_hz
            strongest = max(hd._peak(spec, f, fk - half, fk + half)[1] for fk in fp if fk < 3000)
            at_l = hd._peak(spec, f, f_l - 4, f_l + 4)[1] - strongest
            at_2l = hd._peak(spec, f, 2 * f_l - 6, 2 * f_l + 6)[1] - strongest
            top = hd.off_series(y, s.frequency_hz, s.inharmonicity())["off_series_peaks"][0]
            a = ha.measure(y, s.frequency_hz)
            print(
                f"   {tag:10s} L1 {at_l:6.1f} dB  L2 {at_2l:6.1f} dB  off-series max"
                f" {top['db_re_strongest']:6.1f} dB at {top['f_hz']:.0f} Hz"
                f"  | hf 0-30 ms {a['hf_share_0_30ms']:.3f}, 30-300 {a['hf_share_30_300ms']:.3f}",
                flush=True,
            )


if __name__ == "__main__":
    main()
