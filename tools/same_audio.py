"""Compare WAV pairs sample for sample: `uv run python tools/same_audio.py A1 B1 [A2 B2 ...]`.

Headers are ignored (libsndfile's PEAK chunk carries a timestamp, so equal audio never has
equal bytes). Exit 1 when any pair differs; prints the largest difference."""

import sys

import numpy as np
import soundfile as sf

ok = True
for a, b in zip(sys.argv[1::2], sys.argv[2::2], strict=True):
    x, fx = sf.read(a, dtype="float32", always_2d=True)
    y, fy = sf.read(b, dtype="float32", always_2d=True)
    same = fx == fy and x.shape == y.shape and np.array_equal(x, y)
    if not same and x.shape == y.shape:
        d = np.abs(x.astype(float) - y.astype(float)).max()
    else:
        d = None
    print("SAME" if same else f"DIFF (max {d})", a.rsplit("/", 1)[-1])
    ok &= same
sys.exit(0 if ok else 1)
