"""The harp's fingers and thumb, the first listening set (docs/strings/HARP_FINGERS_HANDOFF.md F1).

Each finger its own pluck (``finger.FINGERS``: 1 the thumb, 2 the forefinger, 3 the middle, 4 the
ring finger; their sources ``scripts/strings/harp_finger_sources.py``), the left hand the right's
mirror (``finger.fingered``), the player's ``Habits.fingers``. Invented phrases (the project's
rule: phrases that isolate the difference):

- ``note<string>_<dyn>``: the same note five times, 2 s apart, by today's pooled finger, then the
  thumb, the forefinger, the middle and the ring finger (the right hand; the player's rules exactly,
  no drift, so only the finger differs). Strings 38 (B1, low), 30 (C#3: Chadefaux's string) and
  10 (B5, high), at p, mf and f. The whole file at -28 LUFS, so the fingers' own levels stay.
- ``scale_<today|fingers>``: a right-hand scale up and down an octave (strings 24-17), eighths at
  120 a minute, the player's drift (1): one finger for every note, against a harpist's fingering
  (up 4 3 2 1 4 3 2 1, the fingers passing under the thumb; down 1 2 3 4 1 2 3 4).
- ``thumbs<string>_mf``: the thumb's direction, the least sourced part of it: today's finger, the
  thumb (its pad and the fingers' mirror), the thumb's pad pulling as the fingers do (``1u``, a
  study variant, not one of the player's fingers), on strings 30 and 10 at mf.
- ``arpeggio_lh_<today|fingers>``: a left-hand broken chord, strings 38 36 34 31 up and back,
  4 3 2 1 2 3 4, twice, the same way; the fingers' take is also the left hand's mirror.

Every file -28 LUFS (``harp_string_listen.LUFS``). The renders are cached by name in
``cache/harp/fingers/``; a file the user has heard is not written over (``--force`` to).

    python scripts/strings/harp_fingers_listen.py [NAME ...] [--jobs 6] [--list]
        -> reports/strings/harp/fingers/listen/<name>.wav, .png, and index.json

Parked (the user heard no difference worth it, 2026-12-16): the fingers' code is
reports/strings/harp/fingers/fingers_f1.patch; ``git apply`` it before running this.
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")

import argparse  # noqa: E402
import dataclasses  # noqa: E402
import json  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_string_listen as h1  # noqa: E402

from tutti.core.common import FS, REPO  # noqa: E402
from tutti.strings.harp import coupled as hc  # noqa: E402
from tutti.strings.harp import finger as hf  # noqa: E402
from tutti.strings.harp import player as hp  # noqa: E402

OUT = REPO / "reports" / "strings" / "harp" / "fingers" / "listen"
CACHE = REPO / "cache" / "harp" / "fingers"
TUNING = hc.HARP_TUNING
ORDER = ("", "1", "2", "3", "4")  # today's pooled finger, then the thumb to the ring finger
FINGER_NAMES = {
    "": "today",
    "1": "thumb",
    "2": "index",
    "3": "middle",
    "4": "ring",
    "1u": "thumb_unmirrored",
}
# the study's variant: the thumb's pad pulling the fingers' way (registered here only)
hf.FINGERS.setdefault("1u", dataclasses.replace(hf.FINGERS["1"], mirror=False))
SPACING_S = 2.0
EIGHTH_S = 0.25


def _midi(lab: str) -> int:
    return TUNING.midi(lab)


def notes_of(name: str) -> tuple[list[hp.Note], hp.Habits]:
    if name.startswith(("note", "thumbs")):
        lab, dyn = name.removeprefix("note").removeprefix("thumbs").split("_")
        order = ORDER if name.startswith("note") else ("", "1", "1u")
        ns = [
            hp.Note(i * SPACING_S, _midi(lab), "right", dyn, finger=f) for i, f in enumerate(order)
        ]
        return ns, hp.Habits(drift=0.0, fingers=True)
    take = name.rsplit("_", 1)[1]
    fingers = take == "fingers"
    if name.startswith("scale"):
        up = [str(s) for s in range(24, 16, -1)]  # strings 24 .. 17, rising
        path = up + up[-2::-1]
        fing = ["4", "3", "2", "1"] * 2 + ["2", "3", "4", "1", "2", "3", "4"]
        ns = [
            hp.Note(i * EIGHTH_S, _midi(lab), "right", "mf", finger=f if fingers else "")
            for i, (lab, f) in enumerate(zip(path, fing, strict=True))
        ]
    else:  # the left hand's broken chord, twice
        strs = ["38", "36", "34", "31", "34", "36", "38"]
        fing = ["4", "3", "2", "1", "2", "3", "4"]
        ns = [
            hp.Note((k * 8 + i) * EIGHTH_S, _midi(lab), "left", "mf", finger=f if fingers else "")
            for k in range(2)
            for i, (lab, f) in enumerate(zip(strs, fing, strict=True))
        ]
    return ns, hp.Habits(drift=1.0, fingers=fingers)


NAMES = [f"note{s}_{d}" for s in ("38", "30", "10") for d in ("p", "mf", "f")] + [
    "scale_today",
    "scale_fingers",
    "arpeggio_lh_today",
    "arpeggio_lh_fingers",
    "thumbs30_mf",
    "thumbs10_mf",
]


def render(name: str, force: bool) -> None:
    ns, hab = notes_of(name)
    CACHE.mkdir(parents=True, exist_ok=True)
    npy = CACHE / f"{name}.npy"
    t0 = time.time()
    pl = hp.plan(ns, TUNING, hab, seed=1, fs=FS)
    if npy.exists() and not force:
        y = np.load(npy)
    else:
        perf = hc.perform(pl.events, pl.seconds, fs=FS, tuning=TUNING)
        y = hc.sound(perf).astype(np.float32)
        np.save(npy, y)
    h1.OUT = OUT
    rec = h1.write(
        name,
        h1.matched(y.astype(float)),
        {
            "lufs": h1.LUFS,
            "habits": dataclasses.asdict(hab),
            "seed": 1,
            "render_s": round(time.time() - t0, 1),
            "notes": pl.notes,
            "merged": pl.merged,
        },
    )
    (OUT / f"{name}.json").write_text(json.dumps(rec, indent=1), encoding="utf-8", newline="\n")
    print(f"{name}: {rec['render_s']} s", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    names = a.names or NAMES
    if a.list:
        print("\n".join(names))
        return
    todo = [n for n in names if a.force or not (OUT / f"{n}.wav").exists()]
    if a.jobs > 1 and len(todo) > 1:
        procs: list = []
        for n in todo:
            while len([p for p in procs if p.poll() is None]) >= a.jobs:
                time.sleep(2)
            procs.append(subprocess.Popen([sys.executable, __file__, n]))
        for p in procs:
            p.wait()
        return
    for n in todo:
        render(n, a.force)


if __name__ == "__main__":
    main()
