"""The pad under everything else the left hand does (docs/strings/FINGER_PLAN.md "Checks against
reality"): slides, shifts, harmonics, trills, left-hand and ordinary pizzicato, double stops,
vibrato and the careful lift, each played with today's finger and with the pad
(the instrument's ``FINGER_MODEL``), the player's variation off.

    OPENBLAS_NUM_THREADS=1 uv run python scripts/strings/finger_pad_arts.py [--jobs 6] [--only a,b]
        [--instrument violin|viola|cello|bass]

The cases are written on the instrument's four open strings (the violin's G D A E; the bass's in
fourths, so its "fifth" is a fourth), the larger instruments' slower (``SLOW``); the bass without
its C extension (the pad isn't built for it). Per case: each probed note's pitch (cents re equal
temperament: the spectrum's peak near the note) and level in its window, and the level of named
stretches (a slide, a tail). Writes reports/strings/gestures/finger/pad/arts/<case>_<model>.wav
(the violin; the others under pad/<instrument>/arts/; -20 LUFS) and arts.json.
"""

from __future__ import annotations

import argparse
import json
import math
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pyloudnorm as pyln
import soundfile as sf

from tutti.score import REPO

PAD = REPO / "reports" / "strings" / "gestures" / "finger" / "pad"
LUFS = -20.0
OPEN_MIDI = {
    "violin": (55, 62, 69, 76),
    "viola": (48, 55, 62, 69),
    "cello": (36, 43, 50, 57),
    "bass": (28, 33, 38, 43),
}
SLOW = {"violin": 1.0, "viola": 1.0, "cello": 1.25, "bass": 1.6}  # the cases' times x this


def _out(instrument: str):
    return PAD / "arts" if instrument == "violin" else PAD / instrument / "arts"


def _module(instrument: str):
    """The instrument's module, its switches set for these checks."""
    import importlib

    path = {"violin": "violin.violin", "cello": "violin.cello"}.get(
        instrument, f"{instrument}.{instrument}"
    )
    return importlib.import_module(f"tutti.strings.{path}")


def _scaled(case: tuple, k: float) -> tuple:
    """A case with every time x k (the larger instruments speak slower)."""
    notes, sec, kw, probes, stretches = case
    kw = dict(kw)
    for key in ("strokes", "pizz", "lh_pizz"):
        if key in kw:
            kw[key] = [(k * a, k * b) for a, b in kw[key]]
    if "slides" in kw:
        kw["slides"] = [k * t for t in kw["slides"]]
    if "gliss" in kw:
        kw["gliss"] = [(k * t, v) for t, v in kw["gliss"]]
    for key in ("articulations", "trills", "chords", "hgliss"):
        if key in kw:
            kw[key] = [(k * a, k * b, *rest) for a, b, *rest in kw[key]]
    return (
        [(k * a, k * b, m, v) for a, b, m, v in notes],
        k * sec,
        kw,
        [(label, k * a, k * b, m) for label, a, b, m in probes],
        [(label, k * a, k * b) for label, a, b in stretches],
    )


def _cases(instrument: str = "violin") -> dict:
    """name -> (notes [(t0, t1, midi, velocity)], seconds, perform's arguments,
    probes [(label, a_s, b_s, midi)], stretches [(label, a_s, b_s)])."""
    G, D, A, E = OPEN_MIDI[instrument]  # the four open strings, low to high
    out = {}
    two = [(0.1, 0.91, D + 2, 0.5), (0.9, 1.8, D + 7, 0.5)]
    probes = [("from", 0.4, 0.7, D + 2), ("to", 1.3, 1.75, D + 7)]
    out["slide"] = (
        two,
        2.2,
        dict(only_string=1, strokes=[(0.1, 1.8)], slides=[0.9]),
        probes,
        [("before", 0.4, 0.7), ("slide", 0.78, 0.9), ("after", 1.3, 1.75)],
    )
    out["gliss"] = (
        two,
        2.2,
        dict(only_string=1, strokes=[(0.1, 1.8)], slides=[0.9], gliss=[(0.9, 5.0)]),
        probes,
        [("before", 0.3, 0.5), ("slide", 0.65, 0.9), ("after", 1.3, 1.75)],
    )
    steps = (2, 4, 5, 7, 9, 11, 12, 14)
    seq = [(0.1 + 0.3 * k, 0.1 + 0.3 * (k + 1), E + s, 0.5) for k, s in enumerate(steps)]
    out["shift"] = (
        seq,
        0.1 + 0.3 * len(steps) + 0.5,
        dict(strokes=[(t0, t1) for t0, t1, _m, _v in seq]),
        [
            (f"top+{s}", t0 + 0.12, t0 + 0.28, m)
            for (t0, _t1, m, _v), s in zip(seq, steps, strict=True)
        ],
        [],
    )
    seq = [(0.1, 0.6, A + 12, 0.5), (0.7, 1.2, E + 19, 0.6), (1.3, 1.8, D + 29, 0.6)]
    out["harmonics"] = (
        seq,
        2.3,
        dict(
            articulations=[(0.1, 0.6, "harmonic"), (0.7, 1.2, "harmonic"), (1.3, 1.8, "artificial")]
        ),
        [
            ("natural, 3rd string's octave", 0.3, 0.58, A + 12),
            ("natural, top string's twelfth", 0.9, 1.18, E + 19),
            ("artificial, 2nd string", 1.5, 1.78, D + 29),
        ],
        [],
    )
    out["hgliss"] = (
        [(0.1, 1.2, G + 12, 0.5)],
        1.7,
        dict(hgliss=[(0.1, 1.2, G + 12, G + 19)]),
        [],
        [("gliss", 0.3, 1.1)],
    )
    out["trill"] = (
        [(0.15, 1.15, A + 1, 0.4)],
        1.5,
        dict(trills=[(0.15, 1.15, A + 3, None)]),
        [("main", 0.4, 1.1, A + 1), ("auxiliary", 0.4, 1.1, A + 3)],
        [("trill", 0.4, 1.1)],
    )
    seq = [(0.4, 0.7, D + 2, 0.6), (1.3, 1.6, D + 4, 0.6), (2.2, 2.5, D, 0.6)]
    out["lh_pizz"] = (
        seq,
        3.4,
        dict(pizz=[(0.0, 3.4)], lh_pizz=[(0.0, 3.4)]),
        [(f"pluck {k}", t0 + 0.03, t0 + 0.3, m) for k, (t0, _t1, m, _v) in enumerate(seq)],
        [],
    )
    plucked = (D + 2, D + 4, A + 2, E + 2)
    seq = [(0.4 + 0.9 * k, 0.7 + 0.9 * k, m, 0.6) for k, m in enumerate(plucked)]
    out["pizz"] = (
        seq,
        4.2,
        dict(pizz=[(0.0, 4.2)]),
        [(f"pluck {k}", t0 + 0.03, t0 + 0.3, m) for k, (t0, _t1, m, _v) in enumerate(seq)],
        [(f"ring {k}", t0 + 0.2, t0 + 0.45) for k, (t0, _t1, _m, _v) in enumerate(seq)],
    )
    for name, ms in (("double_fifth", (D + 2, A + 2)), ("double_third", (D + 8, A + 5))):
        out[name] = (
            [(0.2, 1.3, m, 0.5) for m in ms],
            1.7,
            dict(chords=[(0.2, 1.3, tuple(sorted(ms)))]),
            [("lower", 0.6, 1.25, ms[0]), ("upper", 0.6, 1.25, ms[1])],
            [],
        )
    out["vibrato"] = (
        [(0.1, 1.7, D + 4, 0.5)],
        2.1,
        dict(vibrato=True),
        [("note", 0.8, 1.6, D + 4)],
        [],
    )
    out["lift"] = (
        [(0.1, 0.7, D + 2, 0.6)],
        1.7,
        {},
        [("note", 0.35, 0.65, D + 2)],
        [("note", 0.35, 0.65), ("tail", 1.0, 1.3)],
    )
    return {name: _scaled(case, SLOW[instrument]) for name, case in out.items()}


def _hz(midi: int) -> float:
    return 440.0 * 2 ** ((midi - 69) / 12)


def _tone(y: np.ndarray, fs: int, a_s: float, b_s: float, f: float) -> tuple[float, float]:
    """(cents re f, level dB) of the spectrum's peak within 80 c of f in y[a:b]."""
    seg = y[int(a_s * fs) : int(b_s * fs)]
    win = np.hanning(seg.size)
    nfft = 1 << int(math.ceil(math.log2(16 * seg.size)))
    s = np.abs(np.fft.rfft(seg * win, nfft)) * 2 / win.sum()
    fr = np.fft.rfftfreq(nfft, 1 / fs)
    sel = np.flatnonzero((fr > f * 2 ** (-80 / 1200)) & (fr < f * 2 ** (80 / 1200)))
    i = sel[np.argmax(s[sel])]
    return 1200 * math.log2(fr[i] / f), 20 * math.log10(s[i] + 1e-12)


def render(job: tuple[str, str, str, tuple]) -> dict:
    instrument, name, model, sets = job
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    from scipy.signal import resample_poly

    from tutti.strings.violin import engine as en
    from tutti.strings.violin import pad as pd
    from tutti.woodwind.air import Event, yin_track

    vn = _module(instrument)
    vn.FINGER_MODEL = model  # every job sets its switches (a process pool keeps modules)
    pd.VERTICAL_BODY = False
    for key, value in sets:  # a study's settings of ``pad`` (--set)
        setattr(pd, key, value)
    notes, sec, kw, probes, stretches = _cases(instrument)[name]
    ev = []
    for t0, t1, m, v in notes:
        ev += [Event(t0, m, True, v), Event(t1, m, False, v)]
    ev.sort(key=lambda e: (e.t_s, e.on))
    kw = dict(kw)
    vib = kw.pop("vibrato", False)
    row = {"instrument": instrument, "case": name, "model": model}
    try:
        ctl = vn.perform(ev, sec, seed=1, vibrato=vib, natural=False, **kw)
        out = vn.simulate(ctl)
    except Exception as e:  # a case the instrument's player or engine refuses: reported
        return {**row, "error": f"{type(e).__name__}: {e}"}
    x = np.asarray(out["radiated"], dtype=float)
    y = resample_poly(x, 48_000, en.FS_SIM)
    row.update(finite=bool(np.isfinite(y).all()), probes={})
    row["peak"] = float(np.abs(y).max())
    for label, a, b, m in probes:
        c, lv = _tone(y, 48_000, a, b, _hz(m))
        row["probes"][label] = {"cents": round(c, 1), "level_db": round(lv, 1)}
    row["stretches"] = {
        label: round(
            10 * math.log10(float(np.mean(y[int(a * 48_000) : int(b * 48_000)] ** 2)) + 1e-20), 1
        )
        for label, a, b in stretches
    }
    if name == "vibrato":
        (_label, a, b, m) = probes[0]
        _t, f0, _r = yin_track(
            y[int(a * 48_000) : int(b * 48_000)], 48_000, fmin=0.8 * _hz(m), fmax=1.25 * _hz(m)
        )
        f0 = f0[np.isfinite(f0)]
        c = 1200 * np.log2(f0 / _hz(m))
        row["vibrato"] = {
            "swing_cents": round(float(np.percentile(c, 95) - np.percentile(c, 5)), 1),
            "mean_cents": round(float(c.mean()), 1),
        }
    if "finger_n" in out:
        fn = out["finger_n"]
        row["board_n_max"] = round(float(fn[:, :, 1].max()), 2)
    if "tension_n" in out:
        row["tension_rise_max_pct"] = round(
            100 * float((out["tension_n"].max(axis=0) / np.asarray(vn.tensions_n())).max()), 3
        )
    meter = pyln.Meter(48_000)
    z = pyln.normalize.loudness(y, meter.integrated_loudness(y), LUFS)
    dest = _out(instrument)
    dest.mkdir(parents=True, exist_ok=True)
    if not sets:
        sf.write(dest / f"{name}_{model}.wav", z.astype(np.float32), 48_000, subtype="FLOAT")
    return row


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--only", default="")
    ap.add_argument("--instrument", default="violin", choices=list(OPEN_MIDI))
    ap.add_argument("--set", action="append", default=[], help="pad.NAME=value (not saved)")
    args = ap.parse_args()
    names = [s for s in args.only.split(",") if s] or list(_cases(args.instrument))
    sets = tuple((k, float(v)) for k, v in (q.split("=") for q in args.set))
    jobs = [(args.instrument, n, m, sets) for n in names for m in ("press", "pad")]
    with ProcessPoolExecutor(args.jobs) as ex:
        rows = list(ex.map(render, jobs))
    path = _out(args.instrument) / ("arts_study.json" if sets else "arts.json")
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    kept = {(r["case"], r["model"]): r for r in old}
    kept.update({(r["case"], r["model"]): r for r in rows})
    path.write_text(
        json.dumps(list(kept.values()), indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    for a, b in zip(rows[0::2], rows[1::2], strict=True):
        if "error" in a or "error" in b:
            print(f"\n{a['case']}  press: {a.get('error', 'ok')}   pad: {b.get('error', 'ok')}")
            continue
        print(f"\n{a['case']}  (finite {a['finite']} / {b['finite']}; pad: board "
              f"{b.get('board_n_max')} N, tension +{b.get('tension_rise_max_pct')} %)")  # fmt: skip
        for label, p in a["probes"].items():
            q = b["probes"][label]
            print(
                f"   {label:14s} press {p['cents']:+6.1f} c {p['level_db']:6.1f} dB"
                f"   pad {q['cents']:+6.1f} c {q['level_db']:6.1f} dB"
                f"   ({q['cents'] - p['cents']:+5.1f} c, {q['level_db'] - p['level_db']:+5.1f} dB)"
            )
        for label, lv in a["stretches"].items():
            print(f"   [{label:12s}] press {lv:6.1f} dB   pad {b['stretches'][label]:6.1f} dB"
                  f"   ({b['stretches'][label] - lv:+5.1f} dB)")  # fmt: skip
        if "vibrato" in a:
            print(f"   vibrato press {a['vibrato']}   pad {b['vibrato']}")


if __name__ == "__main__":
    main()
