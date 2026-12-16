"""The adopted fit plays the low phrases as they were heard with the wide trial lip: under_e2 and
low_loud through the player (seed 1), written as the listening takes are, against the heard
takes' sources in reports/brass/horn/lowlip/work_wide/ by samples.

    python adopt_same.py -> prints the largest difference per take
"""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))
OUT = ROOT / "reports" / "brass" / "horn" / "lowlip" / "join" / "work"
HEARD = ROOT / "reports" / "brass" / "horn" / "lowlip" / "work_wide"
NAMES = ("under_e2", "under_e2_slur", "low_loud")


def job(name):
    import horn_notes as hn
    import horn_phrases as ph

    from tutti.brass import horn_player as hp

    hp.lab.use_lip("horn")
    sim = hp.play(ph.PHRASES[name], "normal", hp.Habits(), 1)
    hn.write(f"{name}_adopted_same", sim["radiated"], out=OUT)
    return name


if __name__ == "__main__":
    import numpy as np
    import soundfile as sf

    with ProcessPoolExecutor(3) as ex:
        list(ex.map(job, NAMES))
    for name in NAMES:
        a, _ = sf.read(OUT / f"{name}_adopted_same.wav")
        b, _ = sf.read(HEARD / f"{name}_hand_normal_player_lips_wide.wav")
        same = a.shape == b.shape and bool(np.array_equal(a, b))
        diff = float(np.max(np.abs(a - b))) if a.shape == b.shape else float("nan")
        print(f"{name}: the same samples {same}; largest difference {diff:.3g} "
              f"(peak {float(np.max(np.abs(b))):.3f})")  # fmt: skip
