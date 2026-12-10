"""The bass body's bridge mobility against the measured basses (docs/strings/BASS_PLAN.md "The
body"): per third octave, the model's peak |Y| (s/kg) against GBA08 Fig. 7's (a large 5-string
bass standing on a stage floor, 20-500 Hz, absolute), and above it the shape re T1 against A82
Fig. 4's Dallinger bass (relative only). The readings are a digitizer's off the printed curves
(+-1 dB); several draws of the statistical modes shown.

    uv run python scripts/strings/bass_body_check.py
"""

from __future__ import annotations

import numpy as np

# GBA08 Fig. 7 (green, standing on the pliant floor), band peak in dB (10 log10, re 1 s/kg)
GBA08_PEAK = {20: -31.7, 25: -30.4, 31.5: -30.3, 40: -27.7, 50: -24.5, 63: -21.6, 80: -19.9,
              100: -17.9, 125: -21.8, 160: -22.5, 200: -20.5, 250: -19.8, 315: -21.8, 400: -20.9,
              500: -20.9}  # fmt: skip
# A82 Fig. 4 (SD bass), band peak re its own reference line (10 dB/div); T1 the 100 Hz band
A82_PEAK = {63: -5, 80: -4, 100: 4, 125: -7, 160: -8, 200: -11, 250: -11, 315: -5, 400: -7,
            500: -7, 630: -7, 800: -13, 1000: -18, 1250: -17, 1600: -22, 2000: -28}  # fmt: skip


def main() -> None:
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import body as bd

    f = np.geomspace(18, 2500, 6000)
    for unit in (1, 2, 3):
        b = bd.state_space(db.BODY, bd.unit_modes(db.BODY, unit))
        y = np.abs(bd.admittance(b, f))
        rows = []
        for c, ref in GBA08_PEAK.items():
            m = (f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))
            rows.append((c, round(10 * np.log10(y[m].max()), 1), ref))
        d = np.array([r[1] - r[2] for r in rows])
        print(f"unit {unit}: GBA08 bands model - real: rms {np.sqrt(np.mean(d**2)):.1f} dB (10log)")
        print("  ", " ".join(f"{c}:{mo:+.1f}/{re:+.1f}" for c, mo, re in rows))
        t1 = None
        out = []
        for c, ref in A82_PEAK.items():
            m = (f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))
            v = 20 * np.log10(y[m].max())
            if c == 100:
                t1 = v
            out.append((c, v, ref))
        rel = [(c, round(v - t1, 1), ref - 4) for c, v, ref in out]
        print("   A82 shape re T1 (model / SD, 20 log):", " ".join(f"{c}:{a:+.0f}/{r:+.0f}" for c, a, r in rel))


if __name__ == "__main__":
    main()
