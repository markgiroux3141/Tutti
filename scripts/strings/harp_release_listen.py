"""The release pass's listening set (docs/strings/HARP_DARKER_RICHER_HANDOFF.md, leads A + B): the
finger before (the depth pass: a sharp pad edge, the string leaving in one step; grips 2 / 5 / 8 N)
against after (the fingertip's rounded end and the refitted grips, ``finger.Pad`` /
``finger.DYNAMICS``), per register, then the real notes. Every excerpt at -28 LUFS, each matched
on its own (the dynamics are heard as timbre; the unmatched level steps are in the manifest).

- ``old_new_<string>_<note>.wav`` (E1 / B1 / E3 / B3 / E5 / B5 / B6 on strings 42 / 38 / 28 / 24 /
  14 / 10 / 3): old p | new p | old mf | new mf | old f | new f | VCSL mf | VCSL f | RWC P | M | F
  (VCSL and RWC when they have the note).

    uv run python scripts/strings/harp_release_listen.py [strings...]   (~15 min, all registers)
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")  # a busy machine's threaded BLAS crawls

import dataclasses  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

from tutti.core.common import REPO  # noqa: E402
from tutti.strings.harp import coupled as hc  # noqa: E402
from tutti.strings.harp import finger as hf  # noqa: E402
from tutti.strings.harp import strings as hs  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_attacks as ha  # noqa: E402  (the real notes, cached; the attack's measures)
import harp_depth_listen as hd  # noqa: E402  (the depth pass's measures)
import harp_radiation_listen as h4  # noqa: E402  (HP4's cut, partial balance, T60s)
import harp_string_listen as h1  # noqa: E402  (HP1's loudness and writer)

OUT = REPO / "reports" / "strings" / "harp" / "release" / "listen"
h1.OUT = OUT
LEAD_S = 0.05
OLD_PAD = dataclasses.replace(hf.Pad(), tip_radius_m=0.0)
OLD_DYNAMICS = {  # the depth pass's gestures (d826a7d), kept here for the A/B only
    "p": dataclasses.replace(hf.Gesture(), grip_n=2.0, slide_m=0.4e-3),
    "mf": dataclasses.replace(hf.Gesture(), grip_n=5.0, slide_m=0.8e-3),
    "f": dataclasses.replace(hf.Gesture(), grip_n=8.0, slide_m=1.2e-3),
}


def note(string: str, g: hf.Gesture, pad: hf.Pad, seconds: float) -> tuple[np.ndarray, dict]:
    perf = hc.perform([hc.FingerAt(LEAD_S, string, g, pad)], seconds + 0.4)
    w = perf.windows[0][2]
    rel = {k: w.release[k] for k in ("displacement_m", "speed_m_s", "slip_s")}
    return h4.cut(hc.sound(perf), seconds), rel


def register_file(string: str, name: str, seconds: float) -> dict:
    f0 = hs.string(string).frequency_hz
    parts, steps, raw = [], [], {}

    def add(what: str, y: np.ndarray | None, key: str, extra: dict | None = None) -> None:
        if y is None:
            return
        raw[key] = hd.rms(y)
        parts.append(h1.matched(y))
        steps.append({"what": what, **hd.measures(y, f0), **(extra or {})})

    for dyn in ("p", "mf", "f"):
        y, rel = note(string, OLD_DYNAMICS[dyn], OLD_PAD, seconds)
        add(f"old (depth pass) {dyn}", y, f"old_{dyn}", {"release": rel})
        y, rel = note(string, hf.DYNAMICS[dyn], hf.Pad(), seconds)
        add(f"new (rounded end) {dyn}", y, f"new_{dyn}", {"release": rel})
    for dyn in ("mf", "f"):
        y = ha.vcsl(name, dyn)
        add(f"VCSL {name} {dyn}", None if y is None else h4.cut(y, seconds), f"vcsl_{dyn}")
    for dyn in ("P", "M", "F"):
        y = ha.rwc(string, dyn)
        add(f"RWC Horngacher {name} {dyn}", None if y is None else h4.cut(y, seconds), f"rwc_{dyn}")

    def db(a: str, b: str) -> float | None:
        return h4.db(raw[a] / raw[b]) if a in raw and b in raw else None

    x = np.concatenate([p for y in parts for p in (y, hd.gap())])
    return h1.write(
        f"old_new_{string}_{name}",
        x,
        {
            "string": string,
            "note": name,
            "f0_hz": f0,
            "order": [st["what"] for st in steps],
            "level_steps_unmatched_db": {
                "old_mf_minus_p": db("old_mf", "old_p"),
                "old_f_minus_p": db("old_f", "old_p"),
                "new_mf_minus_p": db("new_mf", "new_p"),
                "new_f_minus_p": db("new_f", "new_p"),
                "new_mf_minus_old_mf": db("new_mf", "old_mf"),
                "rwc_M_minus_P": db("rwc_M", "rwc_P"),
                "rwc_F_minus_P": db("rwc_F", "rwc_P"),
                "vcsl_f_minus_mf": db("vcsl_f", "vcsl_mf"),
            },
            "steps": steps,
        },
    )


def main() -> None:
    only = set(sys.argv[1:])
    t_all = time.time()
    path = OUT / "manifest.json"
    man = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"files": []}
    for string, name, seconds in h4.REGISTERS:
        if only and string not in only:
            continue
        t0 = time.time()
        entry = register_file(string, name, seconds)
        man["files"] = [f for f in man["files"] if f["file"] != entry["file"]] + [entry]
        man["lufs"] = h1.LUFS
        path.write_text(json.dumps(man, indent=1), encoding="utf-8", newline="\n")
        print(f"{string} {name}: {time.time() - t0:.0f} s", flush=True)
    print(f"all: {time.time() - t_all:.0f} s")


if __name__ == "__main__":
    main()
