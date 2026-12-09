"""The practised pp for the ear (reports/woodwind/bassoon/hb/README.md section 9): per note,
TinySOL's pp, then ours (the practising player's held end, or its replay eased in from mf), each
clip at -20 LUFS, 0.4 s apart:

    uv run python scripts/woodwind/bassoon_practice_listen.py live_D3_s1_held live_D3_s1_replay_r1

-> reports/woodwind/bassoon/practice/listen/<note>_<clips>.wav (TinySOL first, then each clip)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import bassoon_reed_dyn_listen as dl  # noqa: E402
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402

from tutti.core.common import FS, loudness_gain  # noqa: E402

OUT = ROOT / "reports/woodwind/bassoon/practice"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("clips", nargs="+", help="wav stems in reports/woodwind/bassoon/practice")
    ap.add_argument("--dur-s", type=float, default=3.0)
    a = ap.parse_args()
    (OUT / "listen").mkdir(parents=True, exist_ok=True)
    note = a.clips[0].split("_")[1]
    ts = dl._tinysol(note, "pp", a.dur_s)
    parts = [] if ts is None else [ts * loudness_gain(ts)]
    for c in a.clips:
        x, fs = sf.read(OUT / f"{c}.wav")
        if fs != FS:
            raise ValueError(f"{c}: {fs} Hz")
        x = dl._fade(np.asarray(x[-int(a.dur_s * FS) :], float))
        parts.append(x * loudness_gain(x))
    y = dl._join(parts)
    name = f"{note}_tinysol_then_" + "_".join(c.replace(f"live_{note}_", "") for c in a.clips)
    sf.write(OUT / "listen" / f"{name}.wav", y.astype(np.float32), FS)
    print(OUT / "listen" / f"{name}.wav")


if __name__ == "__main__":
    main()
