"""Snap (Bartók) pizzicato on the violin (docs/strings/VIOLIN_PLAN.md "Snap pizzicato"): the
Philharmonia violinist's snap notes against his ordinary pizzicato, then the model's the same way.

``reference``: his 0.25 s snap notes (forte 10, fortissimo 2) and his ordinary 0.25 s pizzicato
at the same pitch (within 2 semitones) and the nearest dynamic: ``violin_col_legno.measure`` (the
envelope, the decay, the centroid, h1, the first 10 ms above 4 kHz, the 2.5-10 kHz band over 0-3 /
4-14 / 15-30 ms re the first 250 ms), each snap re its pizzicato -> reports/strings/violin/snap/
reference.json.

``model``: our snap and our pizzicato on his pitches at his dynamics (``player.SNAP_PULL``,
``violin.BOARD``), the same measures; ``--set module.NAME=VALUE`` (``violin_col_legno.apply_sets``)
-> reports/strings/violin/snap/<tag>.json.

``listen``: ``snap_notes`` (G3 C#4 A#4 E5 B5 at f, 0.6 s apart) beside ``pizz_notes`` (the same,
ordinary pizzicato) and ``real_snap_notes`` (his, the nearest pitches), -20 LUFS ->
reports/strings/violin/snap/listen/.

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe
        scripts/strings/violin_snap.py reference|model|listen [--set ...] [--tag NAME]
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "strings" / "violin" / "snap"
FS = 48000
DYN_VEL = {"mezzo-forte": 0.5, "forte": 0.7, "fortissimo": 0.9}
DYN_ORDER = ("piano", "mezzo-piano", "mezzo-forte", "forte", "fortissimo")
KEYS = (
    "env_10ms_db",
    "env_50ms_db",
    "env_100ms_db",
    "env_200ms_db",
    "decay_db_s",
    "centroid_20_150ms_harm",
    "h1_re_max_db",
    "above_4k_0_10ms",
    "hi_0_3ms_db",
    "hi_4_14ms_db",
    "hi_15_30ms_db",
)
# measured re the note's own pizzicato
REL = (
    "level_0_250ms_dbfs",
    "peak_dbfs",
    "centroid_20_150ms_harm",
    "hi_0_3ms_db",
    "above_4k_0_10ms",
)


def _f0(m: int) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


def _rel(a: dict, b: dict) -> dict:
    out = {}
    for k in REL:
        if a.get(k) is None or b.get(k) is None:
            continue
        if k in ("centroid_20_150ms_harm", "above_4k_0_10ms"):
            out[f"{k}_ratio"] = round(a[k] / max(b[k], 1e-6), 3)
        else:
            out[f"{k}_re_pizz"] = round(a[k] - b[k], 1)
    return out


def _med(rows: list[dict], k: str) -> float | None:
    v = [r[k] for r in rows if r.get(k) is not None]
    return round(float(np.median(v)), 3) if v else None


def reference() -> dict:
    import violin_col_legno as vc

    from tutti.strings.violin import philharmonia as ph

    pz = {(s.midi, s.dynamic): s for s in ph.samples("pizz-normal") if s.length == "025"}
    per = []
    for s in ph.samples("snap-pizz"):
        f0 = _f0(s.midi)
        a = vc.measure(vc._mono48(*ph.load(s)), f0)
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
        "median": {k: _med([r["snap"] for r in per], k) for k in KEYS},
        "median_re_pizz": {k: _med(per, k) for k in rel_keys},
        "per_note": per,
    }
    print(json.dumps({k: res[k] for k in ("n", "median", "median_re_pizz")}, indent=1))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "reference.json").write_text(
        json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    return res


def _job(job: tuple) -> dict:
    midi, dyn, kind, sets = job
    import violin_col_legno as vc

    vc.apply_sets(sets)  # every job: a pool's worker keeps the last one's
    from tutti.strings.violin import violin as vn
    from tutti.woodwind.air import Event

    ev = [Event(0.15, midi, True, DYN_VEL[dyn]), Event(0.9, midi, False)]
    ctl = vn.perform(ev, 1.1, seed=7, **{kind: [(0.0, 2.0)]})
    x = vn.to_wav(np.asarray(vn.simulate(ctl)["radiated"], float), FS)
    return {"midi": midi, "dynamic": dyn, "kind": kind, **vc.measure(x, _f0(midi))}


def model(sets: list[str], tag: str, workers: int) -> dict:
    his = json.loads((OUT / "reference.json").read_text(encoding="utf-8"))
    pairs = sorted({(r["midi"], r["dynamic"]) for r in his["per_note"]})
    jobs = [(m, d, k, sets) for m, d in pairs for k in ("snap", "pizz")]
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_job, jobs))
    ours = {(r["midi"], r["dynamic"], r["kind"]): r for r in rows}
    rel = [_rel(ours[(m, d, "snap")], ours[(m, d, "pizz")]) for m, d in pairs]
    res = {
        "set": sets,
        "median": {
            k: {"his": his["median"][k], "ours": _med([ours[(m, d, "snap")] for m, d in pairs], k)}
            for k in KEYS
        },
        "median_re_pizz": {
            k: {"his": v, "ours": _med(rel, k)} for k, v in his["median_re_pizz"].items()
        },
        "per_note": rows,
    }
    for sec in ("median", "median_re_pizz"):
        print(sec)
        for k, v in res[sec].items():
            print(f"  {k:34s} his {v['his']!s:>8}  ours {v['ours']!s:>8}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{tag}.json").write_text(
        json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    return res


LISTEN_NOTES = (55, 61, 70, 76, 83)  # G3 C#4 A#4 E5 B5
GAP_S = 0.6


def _listen_take(job: tuple) -> tuple[str, np.ndarray]:
    name, sets = job
    import violin_col_legno as vc

    vc.apply_sets(sets)
    from tutti.strings.violin import violin as vn
    from tutti.woodwind.air import Event

    ev = []
    for k, m in enumerate(LISTEN_NOTES):
        ev += [Event(0.2 + k * GAP_S, m, True, 0.7), Event(0.2 + (k + 0.95) * GAP_S, m, False)]
    dur = 0.2 + len(LISTEN_NOTES) * GAP_S + 0.6
    kind = "snap" if name == "snap_notes" else "pizz"
    ctl = vn.perform(ev, dur, seed=7, **{kind: [(0.0, dur + 1.0)]})
    return name, vn.to_wav(np.asarray(vn.simulate(ctl)["radiated"], float), FS)


def real_notes() -> np.ndarray:
    import cello_col_legno_ref as ref
    import violin_col_legno as vc

    from tutti.strings.violin import philharmonia as ph

    by = {s.midi: s for s in ph.samples("snap-pizz", "forte")}
    out = np.zeros(int((0.2 + len(LISTEN_NOTES) * GAP_S + 0.6) * FS))
    for k, m in enumerate(LISTEN_NOTES):
        near = min(by, key=lambda mm, m=m: abs(mm - m))
        x = vc._mono48(*ph.load(by[near]))
        x = x[max(ref.onset(x, FS) - int(0.002 * FS), 0) :][: int(GAP_S * FS)]
        a = int((0.2 + k * GAP_S) * FS)
        out[a : a + x.size] += x
    return out


def listen(sets: list[str], workers: int, out: Path) -> None:
    import fable_cello_listen as li

    out.mkdir(parents=True, exist_ok=True)
    li.OUT = out
    with ProcessPoolExecutor(workers) as ex:
        for name, x in ex.map(_listen_take, [("snap_notes", sets), ("pizz_notes", sets)]):
            li.write(name, x)
            print(name)
    li.write("real_snap_notes", real_notes())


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
