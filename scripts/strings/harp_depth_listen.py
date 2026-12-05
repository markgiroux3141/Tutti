"""The depth pass's listening set (step 4, docs/strings/HARP_STRING_DEPTH_BUILD_HANDOFF.md): the
harp after the losses (W&LA's air x 2(d + 0.2)), gut at 1320 kg/m3, the wound strings' fitted
core and eta_long, plucked by the finger (``finger.py``, option C), through HP4's radiation (the
box) at the listening microphone. Every excerpt at -28 LUFS, each matched on its own (the
dynamics are heard as timbre; their unmatched level steps are in the manifest).

- ``notes_<string>_<note>.wav``, one register each (E1 / E3 / E5 on strings 42 / 28 / 14): the
  finger at p, mf, f; VCSL's same note at mf and f (when it has them); RWC's Horngacher (192)
  at P, M, F.
- ``notes_26_A3.wav``: string 26 (Ab3) a semitone up (its A pedal as a tension: the disc's
  shortening is not modelled), the finger at p and f, against TU Berlin's anechoic A3 probes
  (pp, ff): the fair reference for the precursor and the noise.
- ``repeated.wav``: an invented phrase of repeated notes (B3 x 4 at 0.45 s, E5 x 4 at 0.3 s,
  E1 x 3 at 0.6 s): each finger lands on its still-ringing string.
- ``old_new_10_B5.wav`` / ``old_new_3_B6.wav``: HP4's model at mf (its listening file, before the
  depth pass), the depth pass's finger at mf, then VCSL mf and RWC M.
- ``landing.wav``: the finger's landing, struck at 0.1 m/s (before 2026-12-05) against placed
  at 4 mm/s (now), on B3 and B5 at mf.

    uv run python scripts/strings/harp_depth_listen.py     (~30-45 min; RWC split cached by
                                                             harp_attacks.py)
    uv run python scripts/strings/harp_depth_listen.py landing    (that file alone, ~1 min)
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
import soundfile as sf  # noqa: E402

from tutti.core.common import FS, REPO  # noqa: E402
from tutti.strings.harp import coupled as hc  # noqa: E402
from tutti.strings.harp import finger as hf  # noqa: E402
from tutti.strings.harp import strings as hs  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_attacks as ha  # noqa: E402  (the real notes, cached; the attack's measures)
import harp_radiation_listen as h4  # noqa: E402  (HP4's cut, partial balance, T60s)
import harp_string_listen as h1  # noqa: E402  (HP1's loudness and writer)

OUT = REPO / "reports" / "strings" / "harp" / "depth" / "listen"
h1.OUT = OUT  # after h4's import, which points it at HP4's folder
HP4_LISTEN = REPO / "reports" / "strings" / "harp" / "hp4" / "listen"
LEAD_S = 0.05  # each gesture starts here (its approach and pull come before the sound)
REGISTERS = h4.REGISTERS  # 42 E1, 38 B1, 28 E3, 24 B3, 14 E5, 10 B5, 3 B6, with seconds


def gap() -> np.ndarray:
    return h4.gap()


def finger_note(string: str, dyn: str, seconds: float, tuning=hc.HARP_TUNING) -> np.ndarray:
    perf = hc.perform([hc.FingerAt(LEAD_S, string, hf.DYNAMICS[dyn])], seconds + 0.4, tuning=tuning)
    return h4.cut(hc.sound(perf), seconds)


def measures(x: np.ndarray, f0: float) -> dict:
    a = ha.measure(x, f0, FS)
    keep = ("hf_share_0_30ms", "hf_share_30_300ms", "precursor_ms", "precursor_db_re_peak")
    return {**h4.measures(x, f0), **{k: a[k] for k in keep}}


def rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(x**2)))


def register_file(string: str, note: str, seconds: float) -> dict:
    f0 = hs.string(string).frequency_hz
    parts, steps, raw = [], [], {}

    def add(what: str, y: np.ndarray | None, key: str) -> None:
        if y is None:
            return
        raw[key] = rms(y)
        parts.append(h1.matched(y))
        steps.append({"what": what, **measures(y, f0)})

    for dyn in ("p", "mf", "f"):
        add(f"finger {dyn}", finger_note(string, dyn, seconds), f"model_{dyn}")
    for dyn in ("mf", "f"):
        y = ha.vcsl(note, dyn)
        add(f"VCSL {note} {dyn}", None if y is None else h4.cut(y, seconds), f"vcsl_{dyn}")
    for dyn in ("P", "M", "F"):
        y = ha.rwc(string, dyn)
        add(f"RWC Horngacher {note} {dyn}", None if y is None else h4.cut(y, seconds), f"rwc_{dyn}")
    x = np.concatenate([p for y in parts for p in (y, gap())])
    return h1.write(
        f"notes_{string}_{note}",
        x,
        {
            "string": string,
            "note": note,
            "f0_hz": f0,
            "order": [st["what"] for st in steps],
            "level_steps_unmatched": _steps(raw),
            "steps": steps,
        },
    )


def _steps(raw: dict) -> dict:
    def db(a: str, b: str) -> float | None:
        return h4.db(raw[a] / raw[b]) if a in raw and b in raw else None

    return {
        "model_f_minus_p_db": db("model_f", "model_p"),
        "model_mf_minus_p_db": db("model_mf", "model_p"),
        "rwc_F_minus_P_db": db("rwc_F", "rwc_P"),
        "rwc_M_minus_P_db": db("rwc_M", "rwc_P"),
        "vcsl_f_minus_mf_db": db("vcsl_f", "vcsl_mf"),
    }


def a3_file() -> dict:
    """String 26 (Ab3) up a semitone against TU Berlin's anechoic A3 (pp, ff)."""
    lab, seconds = "26", 4.0
    cents = dict(hc.HARP_TUNING.cents).get(lab, 0.0) + 100.0
    tuning = hc.Tuning.scattered(0, fixed=((lab, cents),))
    f0 = tuning.string(lab).frequency_hz
    parts, steps, raw = [], [], {}
    for dyn in ("p", "f"):
        y = finger_note(lab, dyn, seconds, tuning)
        raw[f"model_{dyn}"] = rms(y)
        parts.append(h1.matched(y))
        steps.append({"what": f"finger {dyn}", **measures(y, f0)})
    for dyn in ("pp", "ff"):
        y = h4.cut(ha.tu_berlin(dyn), seconds)
        raw[f"tub_{dyn}"] = rms(y)
        parts.append(h1.matched(y))
        steps.append({"what": f"TU Berlin A3 {dyn} (anechoic)", **measures(y, f0)})
    x = np.concatenate([p for y in parts for p in (y, gap())])
    return h1.write(
        "notes_26_A3",
        x,
        {
            "string": lab,
            "note": "A3 (string 26, Ab3, +100 cents: the pedal as a tension)",
            "f0_hz": f0,
            "order": [st["what"] for st in steps],
            "level_steps_unmatched": {
                "model_f_minus_p_db": h4.db(raw["model_f"] / raw["model_p"]),
                "tub_ff_minus_pp_db": h4.db(raw["tub_ff"] / raw["tub_pp"]),
            },
            "steps": steps,
        },
    )


PHRASE = (  # (string, first gesture start s, count, spacing s, dynamic): invented
    ("24", 0.05, 4, 0.45, "mf"),
    ("14", 2.2, 4, 0.30, "mf"),
    ("42", 3.8, 3, 0.60, "f"),
)


def repeated_file() -> dict:
    events = [
        hc.FingerAt(t0 + k * dt, lab, hf.DYNAMICS[dyn])
        for lab, t0, count, dt, dyn in PHRASE
        for k in range(count)
    ]
    seconds = 7.5
    perf = hc.perform(events, seconds)
    y = hc.sound(perf)
    rel = [
        {
            "string": lab,
            "start_s": round(ts, 3),
            "release_s": round(ts + w.seconds, 3),
            "D_mm": round(1e3 * w.release["displacement_m"], 2),
            "V_m_s": round(w.release["speed_m_s"], 2),
        }
        for ts, lab, w in perf.windows
    ]
    return h1.write(
        "repeated",
        h1.matched(y),
        {"phrase": "B3 x 4 at 0.45 s, E5 x 4 at 0.3 s (mf), E1 x 3 at 0.6 s (f)", "fingers": rel},
    )


def old_new_file(string: str, note: str, seconds: float) -> dict:
    f0 = hs.string(string).frequency_hz
    x_old, fs = sf.read(HP4_LISTEN / f"notes_{string}_{note}.wav")
    assert fs == FS
    old = ha.split_on_gaps(x_old)[1]  # HP4's order: model p, mf, f, VCSL ..., RWC ...
    parts = [
        ("HP4 model mf (before the depth pass)", h4.cut(old, seconds)),
        ("depth pass, finger mf", finger_note(string, "mf", seconds)),
    ]
    y = ha.vcsl(note, "mf")
    if y is not None:
        parts.append((f"VCSL {note} mf", h4.cut(y, seconds)))
    y = ha.rwc(string, "M")
    if y is not None:
        parts.append((f"RWC Horngacher {note} M", h4.cut(y, seconds)))
    x = np.concatenate([p for _, y in parts for p in (h1.matched(y), gap())])
    return h1.write(
        f"old_new_{string}_{note}",
        x,
        {
            "string": string,
            "note": note,
            "order": [w for w, _ in parts],
            "steps": [{"what": w, **measures(y, f0)} for w, y in parts],
        },
    )


OLD_LANDING = {"land_speed_m_s": 0.1, "gap_m": 0.5e-3}  # the finger's landing before 2026-12-05


def landing_file() -> dict:
    """The finger's landing, struck (before) against placed (now), on B3 and B5 at mf: the
    landing was a click before the note (the user heard the finger; the real harps have none)."""
    parts = []
    for string, note in (("24", "B3"), ("10", "B5")):
        f0 = hs.string(string).frequency_hz
        for what, g in (
            ("struck", dataclasses.replace(hf.DYNAMICS["mf"], **OLD_LANDING)),
            ("placed", hf.DYNAMICS["mf"]),
        ):
            perf = hc.perform([hc.FingerAt(LEAD_S, string, g)], 2.4)
            w = perf.windows[0][2]
            parts.append((f"{note} {what}", h4.cut(hc.sound(perf), 2.0), f0, w))
    x = np.concatenate([p for _, y, _, _ in parts for p in (h1.matched(y), gap())])
    return h1.write(
        "landing",
        x,
        {
            "order": [w for w, _, _, _ in parts],
            "steps": [
                {
                    "what": what,
                    "landed_to_release_s": w.seconds - w.landed_s,
                    **measures(y, f0),
                }
                for what, y, f0, w in parts
            ],
        },
    )


def main() -> None:
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    if sys.argv[1:] == ["landing"]:  # this file alone, merged into the manifest
        man = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
        files = [f for f in man["files"] if f["file"] != "landing.wav"] + [landing_file()]
        (OUT / "manifest.json").write_text(
            json.dumps({**man, "files": files}, indent=1, default=float) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        print(f"landing: {time.time() - t0:.0f} s")
        return
    files = []
    for string, note, seconds in REGISTERS:
        files.append(register_file(string, note, seconds))
        print(f"{string} {note}: {time.time() - t0:.0f} s", flush=True)
    files.append(a3_file())
    print(f"A3: {time.time() - t0:.0f} s", flush=True)
    files.append(repeated_file())
    print(f"repeated: {time.time() - t0:.0f} s", flush=True)
    for string, note, seconds in (("10", "B5", 3.0), ("3", "B6", 3.0)):
        files.append(old_new_file(string, note, seconds))
    files.append(landing_file())
    (OUT / "manifest.json").write_text(
        json.dumps({"lufs": h1.LUFS, "files": files}, indent=1, default=float) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"done in {time.time() - t0:.0f} s -> {OUT}")


if __name__ == "__main__":
    main()
