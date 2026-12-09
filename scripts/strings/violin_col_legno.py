"""Col legno battuto on the violin (docs/strings/VIOLIN_PLAN.md "Col legno"; the cello's,
docs/strings/CELLO_PLAN.md "Col legno"): the Philharmonia violinist's battuto notes against his
ordinary notes, then the model's the same way.

``reference``: his 0.25 s battuto notes (piano 21, pianissimo 21) and his ordinary 0.25 s notes at
the same dynamic (the nearest pitch within 2 semitones): ``cello_col_legno_ref.measure`` (the
envelope, the decay, the centroid, h1, the first 10 ms above 4 kHz), the boom (A0's band, 255-300
Hz, re the strongest of the first 7 harmonics over 0-150 ms; notes with a harmonic within 240-315
Hz left out) and the high band's envelope (2.5-10 kHz over 0-3 / 4-14 / 15-30 ms re the first 250
ms's whole level, the cello's "rasp" measure) -> reports/strings/violin/col_legno/reference.json.

``model``: our battuto on his pitches at his dynamics (``player.BATTUTO_*``, ``violin`` struck bow
and vertical body) and our 0.25 s ordinary note there, the same measures; ``--set NAME=VALUE``
sets ``player`` / ``violin`` / ``struck_bow`` constants (``player.BATTUTO_SPEED=...``) in every job
-> reports/strings/violin/col_legno/<tag>.json.

``listen``: ``battuto_notes`` (G3 D4 A4 E5 B5 at p, 0.6 s apart) beside ``real_battuto_notes``
(his, the nearest pitches), ``battuto_figure`` (an invented p figure of eighths at 132 bpm over
the four strings), -20 LUFS -> reports/strings/violin/col_legno/listen/.

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe
        scripts/strings/violin_col_legno.py reference|model|listen [--set ...] [--tag NAME]
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import signal

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "strings" / "violin" / "col_legno"
FS = 48000
DYN_VEL = {"pianissimo": 0.2, "piano": 0.3}
A0_BAND = (255.0, 300.0)
HI_BAND = (2500.0, 10000.0)
KEYS = (
    "env_10ms_db",
    "env_50ms_db",
    "env_100ms_db",
    "env_200ms_db",
    "decay_db_s",
    "centroid_20_150ms_harm",
    "h1_re_max_db",
    "above_4k_0_10ms",
    "boom_db",
    "hi_0_3ms_db",
    "hi_4_14ms_db",
    "hi_15_30ms_db",
)


def _f0(m: int) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


def _mono48(x: np.ndarray, fs: float) -> np.ndarray:
    x = np.asarray(x, float)
    x = x.mean(1) if x.ndim > 1 else x
    if int(fs) != FS:
        x = signal.resample_poly(x, FS, int(fs))
    return x


def boom_db(y: np.ndarray, f0: float) -> float | None:
    """A0's band re the strongest of the first 7 harmonics over 0-150 ms (None if a harmonic
    falls near the band)."""
    if any(240.0 < k * f0 < 315.0 for k in range(1, 8)):
        return None
    z = y[: int(0.15 * FS)]
    p = np.abs(np.fft.rfft(z * np.hanning(z.size), 1 << 15)) ** 2
    f = np.fft.rfftfreq(1 << 15, 1 / FS)
    hk = max(p[np.abs(f - k * f0) < 0.1 * f0].max() for k in range(1, 8))
    return float(10 * np.log10(p[(f > A0_BAND[0]) & (f < A0_BAND[1])].max() / hk))


def hi_band(y: np.ndarray) -> dict:
    """The 2.5-10 kHz band's level over 0-3 / 4-14 / 15-30 ms re the first 250 ms's whole level."""
    b, a = signal.butter(4, HI_BAND, "bandpass", fs=FS)
    h = signal.lfilter(b, a, y)
    ref = np.mean(y[: int(0.25 * FS)] ** 2) + 1e-30
    out = {}
    bands = {"hi_0_3ms_db": (0, 3), "hi_4_14ms_db": (4, 14), "hi_15_30ms_db": (15, 30)}
    for name, (t0, t1) in bands.items():
        seg = h[int(t0 * 1e-3 * FS) : int(t1 * 1e-3 * FS)]
        out[name] = round(float(10 * np.log10(np.mean(seg**2) / ref + 1e-30)), 1)
    return out


def measure(x: np.ndarray, f0: float) -> dict:
    import cello_col_legno_ref as ref

    r = ref.measure(x, FS, f0)
    y = x[ref.onset(x, FS) :]
    bm = boom_db(y, f0)
    r["boom_db"] = None if bm is None else round(bm, 1)
    r.update(hi_band(y))
    return r


def _med(rows: list[dict], k: str) -> float | None:
    v = [r[k] for r in rows if r.get(k) is not None]
    return round(float(np.median(v)), 3) if v else None


def reference() -> dict:
    from tutti.strings.violin import philharmonia as ph

    ords: dict = {}
    for dyn in DYN_VEL:
        for s in ph.samples("arco-normal", dyn):
            if s.length == "025":
                ords.setdefault(dyn, {})[s.midi] = s
    per = []
    for dyn in DYN_VEL:
        for s in ph.samples("arco-col-legno-battuto", dyn):
            if s.length != "025":
                continue
            f0 = _f0(s.midi)
            b = measure(_mono48(*ph.load(s)), f0)
            row = {"midi": s.midi, "dynamic": dyn, "battuto": b}
            near = min(ords[dyn], key=lambda m, mm=s.midi: abs(m - mm))
            if abs(near - s.midi) <= 2:
                o = measure(_mono48(*ph.load(ords[dyn][near])), _f0(near))
                row["ordinary"] = o
                row["level_re_ordinary_db"] = round(
                    b["level_0_250ms_dbfs"] - o["level_0_250ms_dbfs"], 1
                )
            per.append(row)
    res = {"per_note": per, "median": {}}
    for dyn in DYN_VEL:
        rows = [r for r in per if r["dynamic"] == dyn]
        med = {k: _med([r["battuto"] for r in rows], k) for k in KEYS}
        med["level_re_ordinary_db"] = _med(rows, "level_re_ordinary_db")
        med["n"] = len(rows)
        res["median"][dyn] = med
        print(dyn, med)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "reference.json").write_text(
        json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    return res


def apply_sets(sets: list[str]) -> None:
    """``module.NAME=VALUE`` (module player, violin, struck_bow) set in this process."""
    from tutti.strings.violin import player
    from tutti.strings.violin import struck_bow as sb
    from tutti.strings.violin import violin as vn

    mods = {"player": player, "violin": vn, "struck_bow": sb}
    for kv in sets:
        k, v = kv.split("=", 1)
        mod, name = k.split(".", 1)
        if not hasattr(mods[mod], name):
            raise AttributeError(k)
        setattr(mods[mod], name, ast.literal_eval(v))


def _job(job: tuple) -> dict:
    midi, dyn, kind, sets = job
    apply_sets(sets)  # every job: a pool's worker keeps the last one's
    from tutti.strings.violin import violin as vn
    from tutti.woodwind.air import Event

    vel = DYN_VEL[dyn]
    if kind == "battuto":
        ev = [Event(0.1, midi, True, vel), Event(0.8, midi, False)]
        ctl = vn.perform(ev, 1.0, seed=7, battuto=[(0.0, 2.0)])
    else:  # his ordinary 0.25 s note
        ev = [Event(0.1, midi, True, vel), Event(0.35, midi, False)]
        ctl = vn.perform(ev, 1.0, seed=7)
    x = vn.to_wav(np.asarray(vn.simulate(ctl)["radiated"], float), FS)
    return {"midi": midi, "dynamic": dyn, "kind": kind, **measure(x, _f0(midi))}


def model(sets: list[str], tag: str, workers: int) -> dict:
    his = json.loads((OUT / "reference.json").read_text(encoding="utf-8"))
    pairs = sorted({(r["midi"], r["dynamic"]) for r in his["per_note"]})
    jobs = [(m, d, k, sets) for m, d in pairs for k in ("battuto", "ordinary")]
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_job, jobs))
    ours = {(r["midi"], r["dynamic"], r["kind"]): r for r in rows}
    res: dict = {"set": sets, "median": {}}
    for dyn in DYN_VEL:
        mine = [ours[(m, d, "battuto")] for m, d in pairs if d == dyn]
        lv = [
            ours[(m, d, "battuto")]["level_0_250ms_dbfs"]
            - ours[(m, d, "ordinary")]["level_0_250ms_dbfs"]
            for m, d in pairs
            if d == dyn
        ]
        med = {k: {"his": his["median"][dyn][k], "ours": _med(mine, k)} for k in KEYS}
        med["level_re_ordinary_db"] = {
            "his": his["median"][dyn]["level_re_ordinary_db"],
            "ours": round(float(np.median(lv)), 1),
        }
        res["median"][dyn] = med
        print(dyn)
        for k, v in med.items():
            print(f"  {k:24s} his {v['his']!s:>8}  ours {v['ours']!s:>8}")
    res["per_note"] = rows
    (OUT / f"{tag}.json").write_text(
        json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    return res


LISTEN_NOTES = (55, 62, 69, 76, 83)  # G3 D4 A4 E5 B5
GAP_S = 0.6
# the figure: eighths at 132 bpm over the four strings (invented)
FIGURE = (55, 55, 62, 62, 69, 69, 76, 76, 74, 71, 67, 62, 55, 55, 55, 55)


def _listen_take(job: tuple) -> tuple[str, np.ndarray]:
    name, sets = job
    apply_sets(sets)
    from tutti.strings.violin import violin as vn
    from tutti.woodwind.air import Event

    if name == "battuto_figure":
        step = 60 / 132 / 2
        ev = []
        for k, m in enumerate(FIGURE):
            ev += [Event(0.2 + k * step, m, True, 0.3), Event(0.2 + (k + 0.9) * step, m, False)]
        dur = 0.2 + len(FIGURE) * step + 1.0
    else:
        ev = []
        for k, m in enumerate(LISTEN_NOTES):
            ev += [Event(0.2 + k * GAP_S, m, True, 0.3), Event(0.2 + (k + 0.95) * GAP_S, m, False)]
        dur = 0.2 + len(LISTEN_NOTES) * GAP_S + 0.6
    ctl = vn.perform(ev, dur, seed=7, battuto=[(0.0, dur + 1.0)])
    return name, vn.to_wav(np.asarray(vn.simulate(ctl)["radiated"], float), FS)


def real_notes() -> np.ndarray:
    import cello_col_legno_ref as ref

    from tutti.strings.violin import philharmonia as ph

    by = {s.midi: s for s in ph.samples("arco-col-legno-battuto", "piano") if s.length == "025"}
    out = np.zeros(int((0.2 + len(LISTEN_NOTES) * GAP_S + 0.6) * FS))
    for k, m in enumerate(LISTEN_NOTES):
        near = min(by, key=lambda mm, m=m: abs(mm - m))
        x = _mono48(*ph.load(by[near]))
        x = x[max(ref.onset(x, FS) - int(0.002 * FS), 0) :][: int(GAP_S * FS)]
        a = int((0.2 + k * GAP_S) * FS)
        out[a : a + x.size] += x
    return out


def listen(sets: list[str], workers: int, out: Path) -> None:
    import fable_cello_listen as li

    out.mkdir(parents=True, exist_ok=True)
    li.OUT = out
    with ProcessPoolExecutor(workers) as ex:
        for name, x in ex.map(_listen_take, [("battuto_notes", sets), ("battuto_figure", sets)]):
            li.write(name, x)
            print(name)
    li.write("real_battuto_notes", real_notes())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("reference", "model", "listen"))
    ap.add_argument("--set", nargs="*", default=[])
    ap.add_argument("--tag", default="defaults")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    if a.what == "reference":
        reference()
    elif a.what == "model":
        model(a.set, a.tag, a.workers)
    else:
        listen(a.set, a.workers, Path(a.out) if a.out else OUT / "listen")


if __name__ == "__main__":
    main()
