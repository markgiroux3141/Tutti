"""Each note's own (Hopf) threshold under a tabulated response: argv note file ..."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bassoon_hb as hb  # noqa: E402

for job in sys.argv[1:]:
    note, f = job.split("=")
    tb = hb.tube(note)
    law = hb.law_of("grothe", tb.reed)
    d = hb.response("file:" + f)
    th = [t for t in hb.mode_thresholds(tb, law, d, 6) if np.isfinite(t[2]) and t[1] > 20]
    print(note, Path(f).stem, " ".join(f"{t[0]:.0f}Hz:{t[2]:.3f}" for t in th), flush=True)
