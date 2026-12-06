"""The reference atlas (docs/strings/HARP_REFERENCE_ANALYSIS_HANDOFF.md, step 1): every reference
note and every model note through the same analyser (tutti/strings/harp/analysis.py).

Sources:
- ``tub_front``: TU Berlin's anechoic Horngacher (A = 443 Hz), pp / ff, microphone 2 (azimuth
  36, 10.8 deg above the horizon: on the board's normal, Pa at 2.1 m);
- ``tub_all``: the same notes, all 32 microphones averaged in energy (a sound-power reading);
- ``rwc``: RWC 192 (a Horngacher, a room), normal-long, P / M / F, the 47 strings in flat tuning;
- ``vcsl``: VCSL's concert harp (a room), mf / f;
- ``model``: the model's notes (scripts/strings/harp_reference_render.py), p / mf / f, Pa at the
  listening microphone (anechoic, 2.1 m).

Each source's notes are written to reports/strings/harp/reference/atlas/<source>.json (the Note
dicts, with the string each note maps to). Run per source:

    python scripts/strings/harp_reference_atlas.py tub_front tub_all rwc vcsl model
    (~2-3 s a note; TU Berlin's 32 channels ~5 s)
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")

import json  # noqa: E402
import math  # noqa: E402
import re  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402

from tutti.core.common import FS, REPO  # noqa: E402
from tutti.strings.harp import analysis as an  # noqa: E402
from tutti.strings.harp import strings as hs  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_attacks as ha  # noqa: E402
import harp_reference_render as hr_  # noqa: E402

OUT = REPO / "reports" / "strings" / "harp" / "reference" / "atlas"
TUB = (
    ha.MAIN
    / "cache/sources/harp/references/tu_berlin_2017/v2_audio/1_Recordings/Double_action_harp_modern"
)
TUB_FRONT_CH = 1  # microphone 2 (Table 1: azimuth 36, elevation 79.2 from the top)
NAMES = ["c", "ck", "d", "dk", "e", "f", "fk", "g", "gk", "a", "ak", "b"]
LETTERS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def midi_of(name: str) -> int:
    """TU Berlin's note names: c4, dk4 (k = sharp, 'Kreuz')."""
    m = re.fullmatch(r"([a-g]k?)(\d)", name)
    return 12 * (int(m.group(2)) + 1) + NAMES.index(m.group(1))


def note_name(midi: int) -> str:
    return f"{LETTERS[midi % 12]}{midi // 12 - 1}"


def strings_table() -> list[dict]:
    """label, flat-tuning frequency (A = 440), material, the midi note it sounds."""
    out = []
    for s in hs.load()["strings"]:
        hstr = hs.string(s["label"])
        midi = 69 + 12 * math.log2(hstr.frequency_hz / 440.0)
        out.append(
            {
                "label": hstr.label,
                "f_hz": hstr.frequency_hz,
                "material": hstr.material,
                "midi": int(round(midi)),
                "name": note_name(int(round(midi))),
            }
        )
    return out


STRINGS = strings_table()
BY_MIDI = {s["midi"]: s for s in STRINGS}


def string_for(midi: int) -> dict:
    """The string a pitch sounds on in flat tuning (exact), else the nearest (in_tuning False)."""
    if midi in BY_MIDI:
        return {**BY_MIDI[midi], "in_tuning": True}
    s = min(STRINGS, key=lambda s: abs(s["midi"] - midi))
    return {**s, "in_tuning": False}


def trim(d: dict) -> dict:
    """The Note dict, numbers rounded (the atlas is read by people too)."""

    def r(v):
        if isinstance(v, float):
            return None if not math.isfinite(v) else round(v, 5)
        if isinstance(v, dict):
            return {k: r(x) for k, x in v.items()}
        if isinstance(v, (list, tuple)):
            return [r(x) for x in v]
        return v

    return r(d)


def analyse_entry(x, fs, f0, meta, **kw) -> dict:
    note = an.analyse(x, fs, f0, **kw)
    return {**meta, "note": trim(note.to_dict())}


# --- the sources ---------------------------------------------------------------------------------


def tub(dyn: str, all_channels: bool):
    for wav in sorted((TUB / f"Double_action_harp_modern_et_{dyn}").glob("*.wav")):
        name = wav.stem.rsplit("_", 1)[1]
        midi = midi_of(name)
        x, fs = sf.read(wav, dtype="float32", always_2d=True)
        x = x.T.astype(float)
        if not all_channels:
            x = x[TUB_FRONT_CH]
        f0 = 443.0 * 2 ** ((midi - 69) / 12)
        st = string_for(midi)
        meta = {
            "dyn": dyn,
            "midi": midi,
            "name": note_name(midi),
            "string": st["label"],
            "in_tuning": st["in_tuning"],
            "material": st["material"],
        }
        yield x, fs, f0, meta


def rwc(dyn: str):
    notes = ha.rwc_notes(dyn)
    for i, x in enumerate(notes):
        s = STRINGS[46 - i]  # ascending from string 45
        meta = {
            "dyn": dyn,
            "midi": s["midi"],
            "name": s["name"],
            "string": s["label"],
            "in_tuning": True,
            "material": s["material"],
        }
        yield x, float(FS), s["f_hz"] * 2 ** (8 / 1200), meta  # RWC ~ A 442


def vcsl(dyn: str):
    for path in sorted(ha.VCSL.glob(f"KSHarp_*_{dyn}1.wav")):
        name = path.stem.split("_")[1]
        m = re.fullmatch(r"([A-G]#?)(\d)", name)
        if not m:
            continue
        midi = 12 * (int(m.group(2)) + 1) + LETTERS.index(m.group(1))
        x, fs = sf.read(path, always_2d=True)
        st = string_for(midi)
        meta = {
            "dyn": dyn,
            "midi": midi,
            "name": name,
            "string": st["label"],
            "in_tuning": st["in_tuning"],
            "material": st["material"],
        }
        yield x.mean(axis=1), float(fs), 440.0 * 2 ** ((midi - 69) / 12), meta


def model(dyn: str):
    for s in STRINGS:
        p = hr_.path(s["label"], dyn)
        if not p.is_file():
            continue
        x = np.load(p).astype(float)
        meta = {
            "dyn": dyn,
            "midi": s["midi"],
            "name": s["name"],
            "string": s["label"],
            "in_tuning": True,
            "material": s["material"],
        }
        yield x, float(FS), s["f_hz"], meta


SOURCES = {
    "tub_front": lambda: [e for d in ("pp", "ff") for e in tub(d, False)],
    "tub_all": lambda: (e for d in ("pp", "ff") for e in tub(d, True)),
    "rwc": lambda: (e for d in ("P", "M", "F") for e in rwc(d)),
    "vcsl": lambda: (e for d in ("mf", "f") for e in vcsl(d)),
    "model": lambda: (e for d in ("p", "mf", "f") for e in model(d)),
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for src in sys.argv[1:] or list(SOURCES):
        t0 = time.time()
        entries = []
        for x, fs, f0, meta in SOURCES[src]():
            entries.append(analyse_entry(x, fs, f0, meta))
        (OUT / f"{src}.json").write_text(
            json.dumps({"source": src, "notes": entries}, indent=0), encoding="utf-8", newline="\n"
        )
        print(f"{src}: {len(entries)} notes, {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
