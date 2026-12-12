"""T8 (docs/woodwind/BASSOON_TUNING_HANDOFF.md): the tuned bassoon's listening files, at -20 LUFS
(tutti.core.common.finish), screened by describe.py before the ear.

- ``slurs``: T7's takes (bassoon_slurs.py run), chimneys on and off.
- ``scale``: B-flat 1 to D5 at ff, tongued notes of 0.6 s with moving fingers (bassoon_perform), on
  the tuned tube (T5's table) or the replica (the Petersen fit, the ff references' embouchure:
  T1's player). A deep-reed run is ~2 min per second of sound, so the scale is played in phrases
  of SCALE_CHUNK notes, each one reed with its notes' presses calibrated on it
  (bassoon_perform.calibrate_many: the tuned tube's notes toward 0 c, the replica's toward their
  own T1 pitch), joined at the tongue's stops.
- ``arpeggio``: a slow slurred arpeggio over the first two registers on the tuned tube.
- ``tinysol``: TinySOL's ff notes B-flat 1 to D5 (as recorded, the '-N-N' files), 0.6 s each.

    uv run python scripts/woodwind/bassoon_listen.py scale --tube tuned --jobs 12
    uv run python scripts/woodwind/bassoon_listen.py slurs
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import numpy as np  # noqa: E402

TUNING = ROOT / "reports/woodwind/bassoon/tuning"
LISTEN = TUNING / "listen"
TUNED = ROOT / "config/woodwind/bassoon_tuned.json"  # the tuned instrument (spec, embouchure)
SCALE_CHUNK = 6
NOTE_S, FIRST_S, GAP_S = 0.6, 0.8, 0.06
ARPEGGIO = ["C2", "G2", "C3", "E3", "G3", "C4", "G3", "E3", "C3", "G2", "C2"]
ARP_S = 0.5


def _setup(tube: str):
    if tube == "tuned":
        doc = json.loads(TUNED.read_text(encoding="utf-8"))
        return doc["spec"], doc["embouchure"], None
    t1 = json.loads((TUNING / "t1_baseline_summary.json").read_text(encoding="utf-8"))
    targets = {n: d["played_c"] for n, d in t1.items() if d.get("played_c") is not None}
    return None, None, targets


def _chunks(notes: list[str], size: int = SCALE_CHUNK) -> list[list[str]]:
    return [notes[i : i + size] for i in range(0, len(notes), size)]


def _phrase(args: tuple) -> dict:
    import bassoon_perform as bp

    notes, spec, embs, cal, tongued, note_s, chim = args
    ts = [0.0] + [FIRST_S + note_s * k for k in range(len(notes) - 1)]
    pairs = list(zip(notes, ts, strict=True))
    nts = [bp.Note(n, t, tongued=tongued and k > 0) for k, (n, t) in enumerate(pairs)]
    dur = ts[-1] + (FIRST_S if len(notes) == 1 else note_s + 0.2)
    r = bp.perform(nts, dur, spec=spec, embs=embs, chimneys=chim,
                   presses=bp.presses_for(notes, embs, cal))  # fmt: skip
    return {"notes": notes, "times": ts, "rad": np.asarray(r["radiated"], float),
            "fs": r["fs_rad"], "ref": r.get("reed_built_for")}  # fmt: skip


def _screen(y: np.ndarray, fs: float, notes: list[str], starts: list[float], ends: list[float]):
    import bassoon_b3 as b3

    from tutti.woodwind import describe as ds

    out = []
    for n, a, b in zip(notes, starts, ends, strict=True):
        d = ds.describe(y, fs, b3.midi(n), a, b)
        out.append(f"{n:4s} {a:6.2f}s  {ds.sentence(d)}")
    return out


def scale(tube: str, n_jobs: int, chunk: int = SCALE_CHUNK) -> None:
    """``chunk`` 1: each note alone on its own reed with its own embouchure, as T5's bar measured
    it (a phrase's one reed can't give each note its lips' force: the lips' force is built in)."""
    import bassoon_perform as bp

    from tutti.core.common import finish
    from tutti.woodwind import bassoon as bn

    spec, embs, targets = _setup(tube)
    chunks = _chunks(list(bn.FULL_RANGE), chunk)
    name = f"scale_{tube}" if chunk == SCALE_CHUNK else f"scale_{tube}_chunk{chunk}"
    cal = bp.calibrate_many(chunks, spec, embs, n_jobs, LISTEN / f"press_cal_{name[6:]}.json",
                            targets, plays=3)  # fmt: skip
    with ProcessPoolExecutor(n_jobs) as ex:
        takes = list(ex.map(_phrase, [(c, spec, embs, cal, True, NOTE_S, True) for c in chunks]))
    fs = takes[0]["fs"]
    parts, notes, starts, ends, t = [], [], [], [], 0.0
    for tk in takes:
        y = tk["rad"]
        fade = int(0.03 * fs)
        y[-fade:] *= np.linspace(1, 0, fade)
        parts += [y, np.zeros(int(GAP_S * fs))]
        for k, n in enumerate(tk["notes"]):
            a = tk["times"][k]
            b = tk["times"][k + 1] if k + 1 < len(tk["notes"]) else y.size / fs
            notes.append(n)
            starts.append(t + a)
            ends.append(t + b)
        t += y.size / fs + GAP_S
    x = np.concatenate(parts)
    lines = _screen(x, fs, notes, starts, ends)
    finish("listen", name, _to48k(x, fs), root=TUNING)
    (LISTEN / f"{name}_screen.txt").write_text("\n".join(lines) + "\n", encoding="utf-8",
                                                    newline="\n")  # fmt: skip
    print("\n".join(lines))


def _to48k(x: np.ndarray, fs: float) -> np.ndarray:
    from scipy import signal

    from tutti.core.common import FS

    if abs(fs - FS) < 1:
        return x
    from fractions import Fraction

    q = Fraction(FS / fs).limit_denominator(1000)
    return signal.resample_poly(x, q.numerator, q.denominator)


def arpeggio(n_jobs: int) -> None:
    import bassoon_perform as bp

    from tutti.core.common import finish

    spec, embs, _ = _setup("tuned")
    cal = bp.calibrate_many([ARPEGGIO], spec, embs, n_jobs, LISTEN / "press_cal_arpeggio.json")
    with ProcessPoolExecutor(2) as ex:
        takes = list(ex.map(_phrase, [(ARPEGGIO, spec, embs, cal, False, ARP_S, c)
                                      for c in (True, False)]))  # fmt: skip
    for tk, c in zip(takes, ("chim", "nochim"), strict=True):
        y, fs = tk["rad"], tk["fs"]
        ts = tk["times"] + [y.size / fs]
        lines = _screen(y, fs, ARPEGGIO, ts[:-1], ts[1:])
        finish("listen", f"arpeggio_{c}", _to48k(y, fs), root=TUNING)
        path = LISTEN / f"arpeggio_{c}_screen.txt"
        path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        print(c, "\n".join(lines))


def slurs() -> None:
    from tutti.core.common import finish

    src = TUNING / "slurs"
    for f in sorted(src.glob("*_harm.npz")):
        d = np.load(f)
        finish("listen", "slur_" + f.name.replace("_harm.npz", ""),
               _to48k(np.asarray(d["rad"], float), float(d["fs_rad"])), root=TUNING)  # fmt: skip


def tinysol() -> None:
    import bassoon_b3 as b3

    from tutti.core.common import finish
    from tutti.woodwind import bassoon as bn

    parts, fs0 = [], None
    for n in bn.FULL_RANGE:
        got = b3.tinysol_full(n, "ff")
        if got is None:
            continue
        x, fs = got
        fs0 = fs0 or fs
        x = x[: int(NOTE_S * fs)] if x.size > NOTE_S * fs else x
        fade = int(0.02 * fs)
        x = x.copy()
        x[-fade:] *= np.linspace(1, 0, fade)
        parts += [x, np.zeros(int(GAP_S * fs))]
    finish("listen", "scale_tinysol", _to48k(np.concatenate(parts), fs0), root=TUNING)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["scale", "arpeggio", "slurs", "tinysol"])
    ap.add_argument("--tube", choices=["tuned", "replica"], default="tuned")
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--chunk", type=int, default=SCALE_CHUNK,
                    help="notes per reed (1: each note on its own reed, as T5's bar)")  # fmt: skip
    a = ap.parse_args()
    if a.cmd == "scale":
        scale(a.tube, a.jobs, a.chunk)
    elif a.cmd == "arpeggio":
        arpeggio(a.jobs)
    elif a.cmd == "slurs":
        slurs()
    else:
        tinysol()


if __name__ == "__main__":
    main()
