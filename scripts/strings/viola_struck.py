"""The viola's struck and snapped notes (docs/strings/VIOLA_PLAN.md VA7 groups 5-6): the vertical
polarization (``viola.simulate``'s board, the body's vertical answer fitted to Maestre 2013's
measured viola, ``viola.struck_bow``) against the Philharmonia violist.

``snap-ref`` / ``snap``: his 11 snap pizzicatos (all ff) re his ordinary pizzicato at the nearest
pitch within 2 semitones (``violin_snap``'s measures: ``violin_col_legno.measure``, the snap re the
pizz: the first 250 ms's level, the peak, the centroid, the first 10 ms above 4 kHz), then ours
the same way on his pitches -> reports/strings/viola/struck/snap_reference.json, snap_<tag>.json.

``battuto-ref`` / ``battuto``: his one col legno battuto take (a C3 phrase at mf, ~75 strikes,
most of them faint and pitchless): its strong strikes (within 8 dB of the loudest, 0.15 s or more
to the next) measured as strokes (``stroke``: the first 100 ms's level re his détaché strokes',
the fall to -10 dB, the centroid over 5-60 ms, the 2.5-10 kHz band over 0-3 / 4-14 / 15-30 ms re
the first 100 ms), then ours: strikes on the pitches his strong strikes hold, each beside our
détaché note there -> reports/strings/viola/struck/battuto_reference.json, battuto_<tag>.json.

``listen``: the snaps and the battuto figure beside his, -20 LUFS -> .../struck/listen/.

``--set NAME=VALUE``: ``viola.PROFILE`` entries (``SNAP_PULL``, ``BATTUTO_SPEED``, ...) or
``viola.NAME`` / ``struck_bow.NAME`` constants, set in every job.

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/viola_struck.py
        snap-ref|snap|battuto-ref|battuto|listen [--set ...] [--tag NAME] [--workers 4]
"""

from __future__ import annotations

import argparse
import ast
import dataclasses
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
for p in (ROOT, Path(__file__).resolve().parent):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import tutti.strings.viola.viola  # noqa: E402, F401  (registers philharmonia.ANALYSIS["viola"])

OUT = ROOT / "reports" / "strings" / "viola" / "struck"
FS = 48000
DYN_ORDER = ("pianissimo", "piano", "mezzo-piano", "mezzo-forte", "forte", "fortissimo")
DYN_VEL = {"mezzo-forte": 0.5, "forte": 0.7, "fortissimo": 0.9}
SEED = 7


def _f0(m: int) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


def _med(rows: list[dict], k: str) -> float | None:
    v = [r[k] for r in rows if r.get(k) is not None]
    return round(float(np.median(v)), 3) if v else None


_ORIG: dict = {}  # (module, name) -> the value before any job set it


def apply_sets(sets: list[str]) -> None:
    """``NAME=VALUE`` (a ``viola.PROFILE`` key or a ``player`` constant), ``viola.NAME=``,
    ``struck_bow.NAME=``; the first value of each kept in ``_ORIG``."""
    from tutti.strings.viola import viola as va
    from tutti.strings.violin import player
    from tutti.strings.violin import struck_bow as sb

    _ORIG.setdefault(("profile", None), dict(va.PROFILE))
    for kv in sets:
        k, v = kv.split("=", 1)
        val = ast.literal_eval(v)
        mod, name = {"viola": (va, k[6:]), "struck_bow": (sb, k[11:])}.get(
            k.split(".", 1)[0], (None, k)
        )
        if mod is not None:
            name, _, field = name.partition(".")  # ``viola.BOARD.r_n_s_m2``: a dataclass's field
            if not hasattr(mod, name):
                raise AttributeError(k)
            _ORIG.setdefault((mod.__name__, name), getattr(mod, name))
            if field:
                val = dataclasses.replace(getattr(mod, name), **{field: val})
            setattr(mod, name, val)
        elif k in va.PROFILE or hasattr(player, k):
            va.PROFILE[k] = val
        else:
            raise AttributeError(k)


def _fresh(sets: list[str]) -> None:
    """A pool's worker keeps module state: every earlier job's settings undone, then ``sets``
    (the viola's caches kept: they key on what they depend on)."""
    import importlib

    from tutti.strings.viola import viola as va
    from tutti.strings.violin import player

    for (mod, name), v in _ORIG.items():
        if mod == "profile":
            va.PROFILE.clear()
            va.PROFILE.update(v)
        else:
            setattr(sys.modules[mod], name, v)
    importlib.reload(player)
    apply_sets(sets)


def _play(ev, dur: float, **spans) -> np.ndarray:
    from tutti.strings.viola import viola as va

    ctl = va.perform(ev, dur, seed=SEED, **spans)
    return va.to_wav(np.asarray(va.simulate(ctl)["radiated"], float), FS).astype(float)


# -- snap pizzicato


SNAP_REL = (
    "level_0_250ms_dbfs",
    "peak_dbfs",
    "centroid_20_150ms_harm",
    "hi_0_3ms_db",
    "above_4k_0_10ms",
)


def _rel(a: dict, b: dict) -> dict:
    out = {}
    for k in SNAP_REL:
        if a.get(k) is None or b.get(k) is None:
            continue
        if k in ("centroid_20_150ms_harm", "above_4k_0_10ms"):
            out[f"{k}_ratio"] = round(a[k] / max(b[k], 1e-6), 3)
        else:
            out[f"{k}_re_pizz"] = round(a[k] - b[k], 1)
    return out


def snap_reference() -> dict:
    import violin_col_legno as vc
    import violin_snap as vsn

    from tutti.strings.violin import philharmonia as ph

    pz = {(s.midi, s.dynamic): s for s in ph.samples("pizz-normal", instrument="viola")}
    per = []
    for s in ph.samples("snap-pizz", instrument="viola"):
        a = vc.measure(vc._mono48(*ph.load(s)), _f0(s.midi))
        row = {"midi": s.midi, "dynamic": s.dynamic, "snap": a}
        cands = [k for k in pz if abs(k[0] - s.midi) <= 2]
        if cands:
            i = DYN_ORDER.index(s.dynamic)
            key = min(cands, key=lambda k: (abs(DYN_ORDER.index(k[1]) - i), abs(k[0] - s.midi)))
            b = vc.measure(vc._mono48(*ph.load(pz[key])), _f0(key[0]))
            row.update({"pizz_key": list(key), "pizz": b, **_rel(a, b)})
        per.append(row)
    rel_keys = sorted({k for r in per for k in r if k.endswith(("_re_pizz", "_ratio"))})
    res = {
        "n": len(per),
        "median": {k: _med([r["snap"] for r in per], k) for k in vsn.KEYS},
        "median_re_pizz": {k: _med(per, k) for k in rel_keys},
        "per_note": per,
    }
    print(json.dumps({k: res[k] for k in ("n", "median", "median_re_pizz")}, indent=1))
    _write("snap_reference", res)
    return res


def _snap_job(job: tuple) -> dict:
    midi, dyn, kind, sets = job
    import violin_col_legno as vc

    from tutti.woodwind.air import Event

    _fresh(sets)
    ev = [Event(0.15, midi, True, DYN_VEL[dyn]), Event(0.9, midi, False)]
    x = _play(ev, 1.1, **{kind: [(0.0, 2.0)]})
    return {"midi": midi, "dynamic": dyn, "kind": kind, **vc.measure(x, _f0(midi))}


def snap(sets: list[str], tag: str, workers: int) -> dict:
    import violin_snap as vsn

    his = json.loads((OUT / "snap_reference.json").read_text(encoding="utf-8"))
    pairs = sorted({(r["midi"], r["dynamic"]) for r in his["per_note"]})
    jobs = [(m, d, k, sets) for m, d in pairs for k in ("snap", "pizz")]
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_snap_job, jobs))
    ours = {(r["midi"], r["dynamic"], r["kind"]): r for r in rows}
    rel = [_rel(ours[(m, d, "snap")], ours[(m, d, "pizz")]) for m, d in pairs]
    res = {
        "set": sets,
        "median": {
            k: {"his": his["median"][k], "ours": _med([ours[(m, d, "snap")] for m, d in pairs], k)}
            for k in vsn.KEYS
        },
        "median_re_pizz": {
            k: {"his": v, "ours": _med(rel, k)} for k, v in his["median_re_pizz"].items()
        },
        "per_note": rows,
    }
    _print(res, ("median", "median_re_pizz"))
    _write(f"snap_{tag}", res)
    return res


# -- col legno battuto

HI_BAND = (2500.0, 10000.0)
STRONG_DB = 8.0  # strong strikes: within this of the phrase's loudest
MIN_GAP_S = 0.15
BATTUTO_KEYS = (
    "level_100ms_re_detache_db",
    "fall10_s",
    "centroid_5_60ms_hz",
    "hi_0_3ms_db",
    "hi_4_14ms_db",
    "hi_15_30ms_db",
    "aper",
)


def stroke(x: np.ndarray, on: int) -> dict:
    """A strike's measures from its onset (48 kHz)."""
    import viola_staccato as vs

    from tutti.strings.violin import philharmonia as ph

    y = x[on : on + int(0.3 * FS)]
    t, db = ph.envelope_db(y, FS, win_s=0.003, hop_s=0.0005)
    k = int(np.argmax(db[: int(0.03 / 0.0005)]))
    below = np.nonzero(db[k:] < db[k] - 10.0)[0]
    fall = float(t[k + below[0]] - t[k]) if below.size else None
    z = y[int(0.005 * FS) : int(0.06 * FS)]
    p = np.abs(np.fft.rfft(z * np.hanning(z.size), 1 << 14)) ** 2
    f = np.fft.rfftfreq(1 << 14, 1 / FS)
    band = (f > 60.0) & (f < 12000.0)
    b, a = signal.butter(4, HI_BAND, "bandpass", fs=FS)
    h = signal.lfilter(b, a, y)
    ref = np.mean(y[: int(0.1 * FS)] ** 2) + 1e-30
    hi = {}
    for name, (t0, t1) in {"hi_0_3ms_db": (0, 3), "hi_4_14ms_db": (4, 14),
                           "hi_15_30ms_db": (15, 30)}.items():  # fmt: skip
        seg = h[int(t0 * 1e-3 * FS) : int(t1 * 1e-3 * FS)]
        hi[name] = round(float(10 * np.log10(np.mean(seg**2) / ref + 1e-30)), 1)
    f0, aper = vs.yin(y[int(0.01 * FS) : int(0.12 * FS)], FS)
    return {
        "level_100ms_dbfs": round(float(10 * np.log10(ref)), 2),
        "peak_db": round(float(db[k]), 2),
        "fall10_s": None if fall is None else round(fall, 4),
        "centroid_5_60ms_hz": round(float((f[band] * p[band]).sum() / p[band].sum()), 1),
        "f0_hz": round(float(f0), 1),
        "aper": round(float(aper), 3),
        **hi,
    }


def rises(x: np.ndarray) -> tuple[list[int], list[float]]:
    """The strokes' onsets (``viola_staccato.onsets``, the dip before the rise, moved to the rise
    itself: 1 ms before the 5 ms envelope comes within 15 dB of the next 80 ms's peak) and those
    peaks (dB)."""
    import viola_staccato as vs

    from tutti.strings.violin import philharmonia as ph

    t, db = ph.envelope_db(x, FS, win_s=0.003, hop_s=0.0005)
    ons, pk = [], []
    for o in vs.onsets(x, FS):
        i0 = int(o / FS / 0.0005)
        w = db[i0 : i0 + int(0.08 / 0.0005)]
        if w.size == 0:
            continue
        rise = int(np.nonzero(w > w.max() - 15.0)[0][0])
        ons.append(max(int((i0 + rise) * 0.0005 * FS) - int(0.001 * FS), 0))
        pk.append(float(w.max()))
    return ons, pk


def strong(x: np.ndarray) -> list[int]:
    """The strong strikes' onsets: within ``STRONG_DB`` of the loudest, ``MIN_GAP_S`` to the
    next."""
    ons, pk = rises(x)
    top = max(pk)
    out = []
    for i, (o, v) in enumerate(zip(ons, pk, strict=True)):
        nxt = ons[i + 1] if i + 1 < len(ons) else x.size
        if v > top - STRONG_DB and (nxt - o) / FS >= MIN_GAP_S:
            out.append(o)
    return out


def _detache_level(x: np.ndarray) -> list[float]:
    return [stroke(x, o)["level_100ms_dbfs"] for o in rises(x)[0]]


def battuto_reference() -> dict:
    import violin_col_legno as vc

    from tutti.strings.violin import philharmonia as ph

    (s,) = ph.samples("arco-col-legno-battuto", instrument="viola")
    x = vc._mono48(*ph.load(s))
    rows = [{"t_s": round(o / FS, 3), **stroke(x, o)} for o in strong(x)]
    det = []
    for d in ph.samples("arco-detache", "mezzo-forte", instrument="viola"):
        det += _detache_level(vc._mono48(*ph.load(d)))
    ref = float(np.median(det))
    for r in rows:
        r["level_100ms_re_detache_db"] = round(r["level_100ms_dbfs"] - ref, 2)
    pitched = [r["f0_hz"] for r in rows if r["aper"] < 0.5]
    res = {
        "file": s.path.name,
        "strikes": len(rows),
        "detache_strokes": len(det),
        "detache_level_100ms_dbfs": round(ref, 2),
        "median": {k: _med(rows, k) for k in BATTUTO_KEYS},
        "pitched_f0_hz": pitched,
        "per_strike": rows,
    }
    print(json.dumps({k: v for k, v in res.items() if k != "per_strike"}, indent=1))
    _write("battuto_reference", res)
    return res


# the pitches his strong strikes hold (``battuto_reference``'s pitched f0s: ~130-400 Hz, the C, G
# and D strings' low positions)
BATTUTO_NOTES = (48, 53, 55, 57, 59, 62, 64, 67)
GAP_S = 0.6


def _battuto_job(job: tuple) -> dict:
    midi, kind, sets = job
    from tutti.woodwind.air import Event

    _fresh(sets)
    if kind == "battuto":
        ev = [Event(0.1, midi, True, 0.5), Event(0.6, midi, False)]
        x = _play(ev, 0.8, battuto=[(0.0, 2.0)])
    else:  # a détaché note, its own bow
        ev = [Event(0.1, midi, True, 0.5), Event(1.0, midi, False)]
        x = _play(ev, 1.2)
    ons = rises(x)[0]
    on = ons[0] if ons else int(0.1 * FS)
    return {"midi": midi, "kind": kind, **stroke(x, on)}


def battuto(sets: list[str], tag: str, workers: int) -> dict:
    his = json.loads((OUT / "battuto_reference.json").read_text(encoding="utf-8"))
    jobs = [(m, k, sets) for m in BATTUTO_NOTES for k in ("battuto", "detache")]
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_battuto_job, jobs))
    det = float(np.median([r["level_100ms_dbfs"] for r in rows if r["kind"] == "detache"]))
    mine = [r for r in rows if r["kind"] == "battuto"]
    for r in mine:
        r["level_100ms_re_detache_db"] = round(r["level_100ms_dbfs"] - det, 2)
    res = {
        "set": sets,
        "median": {k: {"his": his["median"][k], "ours": _med(mine, k)} for k in BATTUTO_KEYS},
        "per_note": rows,
    }
    _print(res, ("median",))
    _write(f"battuto_{tag}", res)
    return res


# -- listening


SNAP_LISTEN = (48, 51, 55, 58, 63, 67, 76)  # C3 D#3 G3 A#3 D#4 G4 E5: his snaps' range
FIGURE = (48, 48, 55, 55, 62, 62, 69, 69, 67, 64, 60, 55, 48, 48, 48, 48)  # invented, 132 bpm


def _listen_take(job: tuple) -> tuple[str, np.ndarray]:
    name, sets = job
    from tutti.woodwind.air import Event

    _fresh(sets)
    ev = []
    if name == "battuto_figure":
        step = 60 / 132 / 2
        for k, m in enumerate(FIGURE):
            ev += [Event(0.2 + k * step, m, True, 0.5), Event(0.2 + (k + 0.9) * step, m, False)]
        dur = 0.2 + len(FIGURE) * step + 1.0
        return name, _play(ev, dur, battuto=[(0.0, dur + 1.0)])
    for k, m in enumerate(SNAP_LISTEN):
        ev += [Event(0.2 + k * GAP_S, m, True, 0.9), Event(0.2 + (k + 0.95) * GAP_S, m, False)]
    dur = 0.2 + len(SNAP_LISTEN) * GAP_S + 0.6
    kind = "snap" if name == "snap_notes" else "pizz"
    return name, _play(ev, dur, **{kind: [(0.0, dur + 1.0)]})


def _real_notes(tech: str, notes: tuple[int, ...]) -> np.ndarray:
    import cello_col_legno_ref as ref
    import violin_col_legno as vc

    from tutti.strings.violin import philharmonia as ph

    by = {s.midi: s for s in ph.samples(tech, "fortissimo", instrument="viola")}
    out = np.zeros(int((0.2 + len(notes) * GAP_S + 0.6) * FS))
    for k, m in enumerate(notes):
        near = min(by, key=lambda mm, m=m: abs(mm - m))
        x = vc._mono48(*ph.load(by[near]))
        x = x[max(ref.onset(x, FS) - int(0.002 * FS), 0) :][: int(GAP_S * FS)]
        a = int((0.2 + k * GAP_S) * FS)
        out[a : a + x.size] += x
    return out


def listen(sets: list[str], workers: int) -> None:
    import fable_cello_listen as li
    import violin_col_legno as vc

    from tutti.strings.violin import philharmonia as ph

    out = OUT / "listen"
    out.mkdir(parents=True, exist_ok=True)
    li.OUT = out
    names = ["snap_notes", "pizz_notes", "battuto_figure"]
    with ProcessPoolExecutor(workers) as ex:
        for name, x in ex.map(_listen_take, [(n, sets) for n in names]):
            li.write(name, x)
            print(name)
    li.write("real_snap_notes", _real_notes("snap-pizz", SNAP_LISTEN))
    li.write("real_pizz_notes", _real_notes("pizz-normal", SNAP_LISTEN))
    (s,) = ph.samples("arco-col-legno-battuto", instrument="viola")
    li.write("real_battuto_phrase", vc._mono48(*ph.load(s)))


def _print(res: dict, secs: tuple[str, ...]) -> None:
    for sec in secs:
        print(sec)
        for k, v in res[sec].items():
            print(f"  {k:34s} his {v['his']!s:>8}  ours {v['ours']!s:>8}")


def _write(name: str, res: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(
        json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("snap-ref", "snap", "battuto-ref", "battuto", "listen"))
    ap.add_argument("--set", nargs="*", default=[])
    ap.add_argument("--tag", default="defaults")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    if a.what == "snap-ref":
        snap_reference()
    elif a.what == "snap":
        snap(a.set, a.tag, a.workers)
    elif a.what == "battuto-ref":
        battuto_reference()
    elif a.what == "battuto":
        battuto(a.set, a.tag, a.workers)
    else:
        listen(a.set, a.workers)


if __name__ == "__main__":
    main()
