"""How long the Python reference loop takes on the tuba (for a wrapper prototype's budget)."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

import tuba_notes as tn  # noqa: E402

from tutti.brass import tuba  # noqa: E402
from tutti.brass import tuba_lab as lab  # noqa: E402

d = json.loads((tn.OUT / "table_tuba_slide.json").read_text(encoding="utf-8"))
tube, _horn, rad = tn.played(float(d["slide_m"]))
m = tuba.midi_of("F3")
ctl = lab.controls(m, d["notes"]["F3"]["ratio"], 0.4 * lab.breath_mf_pa(m), 0.25)
for eng in ("rust", "python"):
    t = time.time()
    out = lab.simulate(tube, ctl, tn.LIPS["tuba"], radiation=rad, engine=eng)
    print(eng, round(time.time() - t, 2), "s for 0.25 s;", out["mouthpiece"].size, "steps")
