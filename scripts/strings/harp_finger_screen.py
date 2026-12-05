"""Screen the finger's attacks per register against the real ones (the depth pass's step 3
check, docs/strings/HARP_STRING_DEPTH_BUILD_HANDOFF.md): one note per string at p / mf / f
(``finger.DYNAMICS``), measured with ``harp_attacks.measure`` exactly as the real notes were
(reports/strings/harp/depth/attacks.json). Levels are the sound's own (Pa, unnormalized: the
p-to-f steps are the check); no listening files.

    uv run python scripts/strings/harp_finger_screen.py [rad]   # rad: box (default) / hp2

Output: reports/strings/harp/depth/finger_screen.json. ~30 s a note.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_attacks as ha  # noqa: E402

from tutti.strings.harp import coupled as hc  # noqa: E402
from tutti.strings.harp import finger as hf  # noqa: E402
from tutti.strings.harp import strings as hs  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "reports" / "strings" / "harp" / "depth" / "finger_screen.json"
NOTES = (
    ("42", "E1"),
    ("38", "B1"),
    ("28", "E3"),
    ("24", "B3"),
    ("14", "E5"),
    ("10", "B5"),
    ("3", "B6"),
)
LEAD_S = 0.05  # the gesture starts here; the measure finds the onset itself
SECONDS = 1.2


def main() -> None:
    rad = sys.argv[1] if len(sys.argv) > 1 else "box"
    out = {}
    for lab, name in NOTES:
        s = hs.string(lab)
        for dyn, g in hf.DYNAMICS.items():
            t0 = time.time()
            perf = hc.perform([hc.FingerAt(LEAD_S, lab, g)], SECONDS)
            y = hc.sound(perf, rad=rad)
            m = ha.measure(y, s.frequency_hz, perf.fs)
            w = perf.windows[0][2]
            m["release"] = {
                k: w.release[k]
                for k in ("displacement_m", "speed_m_s", "kinetic_share_triangles", "slip_s")
            }
            m["window_s"] = w.seconds
            out[f"{lab} {name} {dyn}"] = m
            print(
                f"{lab:>2} {name} {dyn:2s}: hf 0-30 {m['hf_share_0_30ms']:.3f} 30-300"
                f" {m['hf_share_30_300ms']:.3f} | level {m['level_dbfs_first_s']:6.1f} dB"
                f" | precursor {m['precursor_ms']:.1f} ms | partials 2-8"
                f" {[round(p, 1) for p in m['partials_db_re_1'][1:]]}"
                f" | D {1e3 * w.release['displacement_m']:.1f} mm V {w.release['speed_m_s']:.2f}"
                f" | {time.time() - t0:.0f} s",
                flush=True,
            )
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
