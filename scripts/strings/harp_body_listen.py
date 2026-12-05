"""HP2's listening set: the harp's body (docs/strings/HARP_PLAN.md, HP2).

Writes reports/strings/harp/hp2/listen/ (git-ignored renders; the manifest is tracked):

- ``knock``: the body knocked (a knuckle's 0.5 ms half-sine) on the rib at strings 40, 30, 20 and
  10, each step matched to -28 LUFS; their relative levels are in the manifest;
- ``ref_knock``: the real harp knocked (Commons harp techniques, Klopfen.ogg, public domain);
- ``s30_rigid_body``: string 30 (C#3) on a rigid end (HP1's force on the board) then on the body
  (the body's sound), then VCSL's C3 mf: three parts, each at -28 LUFS;
- ladders, each step the strings 40, 30 and 16 plucked in turn, the step matched to -28 LUFS
  (colour and balance, not level): ``ladder_thickness`` (the board's thickness, 0.7-1.4 x
  Bell's 10 -> 3 mm), ``ladder_taper`` (its bass / treble ratio, 2-5), ``ladder_holes`` (the
  holes' area, 0.5-1.5 x). Each moves one value from the calibrated body; the others stay.

The sound is provisional: the board's strips and the holes as monopoles at a microphone 1 m in
front (``body.BodyModes.pressure``); the radiation proper is HP4, the strings and the body joined
both ways (sympathy) is HP3.

    uv run python scripts/strings/harp_body_listen.py
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

from tutti.core.common import FS, REPO
from tutti.strings.harp import body as hb
from tutti.strings.harp import strings as hs

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_string_listen as h1  # noqa: E402  (HP1's measures, loudness and writer)

OUT = REPO / "reports" / "strings" / "harp" / "hp2" / "listen"
h1.OUT = OUT  # the writer's folder
COMMONS = h1.REFS.parent / "Commons harp techniques"
GAP_S = 0.4
NOTE_S = 1.6  # each note of a ladder step
LADDER_STRINGS = ("40", "30", "16")


def knock_stats(y: np.ndarray) -> dict:
    n = min(y.size, int(0.3 * FS))
    seg = y[:n]
    sp = np.abs(np.fft.rfft(seg * np.hanning(n))) ** 2
    f = np.fft.rfftfreq(n, 1 / FS)
    bands = {}
    for lo, hi in ((30, 200), (200, 500), (500, 1000), (1000, 2000), (2000, 5000), (5000, 20000)):
        bands[f"{lo}-{hi}"] = round(
            10 * math.log10(np.sum(sp[(f >= lo) & (f < hi)]) / np.sum(sp)), 1
        )
    hop = FS // 100
    env = np.array([np.max(np.abs(y[i : i + hop])) for i in range(0, y.size - hop, hop)])
    db = 20 * np.log10(env / env.max() + 1e-12)
    below = np.nonzero(db[int(np.argmax(env)) :] < -30)[0]
    return {
        "centroid_hz": round(float(np.sum(f * sp) / np.sum(sp)), 1),
        "band_share_db": bands,
        "to_minus_30_db_s": float(below[0] / 100) if below.size else None,
    }


def knock_file(b: hb.BodyModes) -> dict:
    parts, steps = [], []
    for lab in ("40", "30", "20", "10"):
        s = hs.string(lab)
        y = hb.knock(b, s.index, seconds=1.5)
        steps.append(
            {
                "at_string": lab,
                "position_m": s.position_m,
                "level_dbfs_raw_pa": round(20 * math.log10(np.sqrt(np.mean(y**2))), 1),
                **knock_stats(y),
            }
        )
        parts.append(h1.matched(y))
    gap = np.zeros(int(GAP_S * FS))
    x = np.concatenate([p for y in parts for p in (y, gap)])
    return h1.write(
        "knock",
        x,
        {
            "note": "a knuckle's knock (0.5 ms, 20 N) on the rib at strings 40, 30, 20, 10; "
            "each matched to -28 LUFS (level_dbfs_raw_pa: their levels before)",
            "steps": steps,
        },
    )


def ref_knock() -> dict:
    x, fs = sf.read(COMMONS / "Klopfen.ogg", always_2d=True)
    x = x.mean(axis=1)
    x = signal.sosfiltfilt(
        signal.butter(2, 20 / (fs / 2), "high", output="sos"), x
    )  # its DC offset
    g = math.gcd(int(fs), FS)
    x = signal.resample_poly(x, FS // g, int(fs) // g)
    x = x[int(1.6 * FS) : int(3.6 * FS)]
    x[-int(0.02 * FS) :] *= np.linspace(1, 0, int(0.02 * FS))
    y = h1.matched(x)
    return h1.write(
        "ref_knock",
        y,
        {
            "source": "Wikimedia Commons, 'Daniel Musiklexikon', public domain: "
            "Klopfen.ogg (knocking on the harp), 1.6-3.6 s; high-passed at 20 Hz (a DC offset)",
            "first_knock": knock_stats(x),
        },
    )


def rigid_vs_body(b: hb.BodyModes) -> dict:
    s = hs.string("30")
    rigid, rel = hs.pluck(s, hs.Pluck(), seconds=4.0)
    body, _ = hb.pluck_on_body(s, hs.Pluck(), b, seconds=4.0)
    ref, fs = sf.read(h1.REFS / "KSHarp_C3_mf3.wav", always_2d=True)
    ref = ref.mean(axis=1)
    if fs != FS:
        g = math.gcd(int(fs), FS)
        ref = signal.resample_poly(ref, FS // g, int(fs) // g)
    on = int(np.argmax(np.abs(ref) > 10 ** (-50 / 20) * np.max(np.abs(ref))))
    ref = ref[max(on - int(0.01 * FS), 0) :][: int(4.0 * FS)]
    ref[-int(0.02 * FS) :] *= np.linspace(1, 0, int(0.02 * FS))
    gap = np.zeros(int(GAP_S * FS))
    x = np.concatenate([h1.matched(rigid), gap, h1.matched(body), gap, h1.matched(ref)])
    m = s.modes()
    extra = hb.body_sigma(s, m, b)
    return h1.write(
        "s30_rigid_body",
        x,
        {
            "note": "string 30 (C#3, 138.6 Hz), 5 N: on a rigid end (the board's force), "
            "on the body (its sound), "
            "then VCSL C3 mf (a semitone below; the discs are HP5); each at -28 LUFS",
            "rigid": h1.stats(s, rigid),
            "body": h1.stats(s, body),
            "vcsl_c3_mf": {
                "t60_s_measured": {k: h1.partial_t60_s(ref, k * 130.81) for k in range(1, 7)},
                "centroid_hz": h1.centroid_hz(ref),
            },
            "t60_s_model_rigid": [round(v, 1) for v in (hs.DECAY_NEPERS / m.sigma[:6]).tolist()],
            "t60_s_model_on_body": [
                round(v, 1) for v in (hs.DECAY_NEPERS / (m.sigma[:6] + extra[:6])).tolist()
            ],
            "release_mm": 1e3 * rel.displacement_m,
        },
    )


def t1_a0(free: hb.Free) -> dict:
    b = hb.modes(free, hb.Setup(), 0, hb.Options(whole_body=False, stat_to_hz=0.0))
    i, j = np.nonzero(b.kind == "board")[0][:2]
    return {
        "T1_hz": round(float(b.f_hz[i]), 1),
        "A0_hz": round(float(b.f_hz[j]), 1),
        "T1_zeta": round(float(b.zeta[i]), 4),
        "A0_zeta": round(float(b.zeta[j]), 4),
    }


def ladder(name: str, field: str, values: list, note: str) -> dict:
    base = hb.Free.from_config()
    gap = np.zeros(int(GAP_S * FS))
    short = np.zeros(int(0.15 * FS))
    parts, steps = [], []
    for v in values:
        free = replace(base, **{field: v})
        b = hb.modes(free)
        notes, meas = [], {}
        for lab in LADDER_STRINGS:
            s = hs.string(lab)
            y, _ = hb.pluck_on_body(s, hs.Pluck(), b, seconds=NOTE_S)
            notes.append(y)
            meas[lab] = {
                "centroid_hz": round(h1.centroid_hz(y), 1),
                "rms_db_raw_pa": round(10 * math.log10(np.mean(y**2)), 1),
            }
        step = np.concatenate([p for y in notes for p in (y, short)])
        parts.append(h1.matched(step))
        steps.append({field: v, **t1_a0(free), "notes": meas})
    x = np.concatenate([p for y in parts for p in (y, gap)])
    return h1.write(
        name, x, {"ladder": field, "note": note, "strings": list(LADDER_STRINGS), "steps": steps}
    )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    b = hb.modes()
    items = [
        knock_file(b),
        ref_knock(),
        rigid_vs_body(b),
        ladder(
            "ladder_thickness",
            "thickness_scale",
            [0.7, 0.85, 1.0, 1.2, 1.4],
            "the board's thickness, a scale on Bell's 10 -> 3 mm (1.0 the replica); "
            "strings 40, 30, 16",
        ),
        ladder(
            "ladder_taper",
            "taper_ratio",
            [2.0, 2.67, 10.0 / 3.0, 4.0, 5.0],
            "the board's taper: bass over treble thickness at the same mean (3.33 = Bell's 10 / 3)",
        ),
        ladder(
            "ladder_holes",
            "holes_area_scale",
            [0.5, 0.75, 1.0, 1.25, 1.5],
            "the five holes' area, a scale on Le Carrou's Table I (A0 moves; 1.0 the replica)",
        ),
    ]
    (OUT / "manifest.json").write_text(
        json.dumps(items, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    for it in items:
        print(it["file"], f"{it['seconds']:.1f} s", it.get("lowered_db", ""))


if __name__ == "__main__":
    main()
