"""Snap (Bartók) pizzicato on the double bass (docs/strings/BASS_PLAN.md "Snap pizzicato"): the
Philharmonia bassist's snaps against his ordinary pizzicato, then the model's the same way; the
violin's method (scripts/strings/violin_snap.py, ``violin_col_legno.measure``).

His snaps are one fortissimo phrase (E1_phrase_fortissimo_snap-pizz), the same melody as his forte
pizzicato phrase (E1_phrase_forte_pizz-normal). The notes are found by pitch
(``bass_articulations._notes_of``, 0.3 s or longer) and paired by pitch (within a semitone) and
place (within 0.4 s); each is measured from its own onset over 0.7 s, snap re pizzicato.

``reference`` -> reports/strings/bass/articulations/snap/reference.json.
``model``: our snap (vel 0.9) and pizzicato (vel 0.7, as the violin's ``DYN_VEL``) on his pitches,
the pull ``player.SNAP_PULL`` x ``--pull`` (the bass's ``bass.SNAP_PULL`` with 1), the same
measures -> snap/<tag>.json. ``listen``: his snap notes, ours, our pizzicato -> snap/listen/.

    OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe scripts/strings/bass_snap.py
        reference | model [--pull X ...] | listen [--pull X]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "reports" / "strings" / "bass" / "articulations" / "snap"
FS = 48000
INST = "double-bass"
SEG_S = 0.7
VEL = {"snap": 0.9, "pizz": 0.7}
KEYS = (
    "level_0_250ms_dbfs",
    "peak_dbfs",
    "decay_db_s",
    "centroid_20_150ms_harm",
    "above_4k_0_10ms",
    "hi_0_3ms_db",
    "hi_4_14ms_db",
)


def _f0(m: int) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


def _rel(a: dict, b: dict) -> dict:
    out = {}
    for k in ("level_0_250ms_dbfs", "peak_dbfs", "centroid_20_150ms_harm", "hi_0_3ms_db",
              "above_4k_0_10ms", "decay_db_s"):  # fmt: skip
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


def _phrase(tech: str, dyn: str) -> list[tuple[float, int, np.ndarray]]:
    import bass_articulations as ba
    import violin_col_legno as vc

    from tutti.strings.violin import philharmonia as ph

    s = next(s for s in ph.samples(tech, dyn, instrument=INST) if s.length == "phrase")
    x = vc._mono48(*ph.load(s))
    out = []
    for a, b, m in ba._notes_of(x, FS, _f0(s.midi)):
        if b - a < 0.3:
            continue
        i0 = max(int((a - 0.15) * FS), 0)
        out.append((float(a), int(m), x[i0 : i0 + int((SEG_S + 0.15) * FS)]))
    return out


def reference() -> dict:
    import violin_col_legno as vc

    snaps, pizz = _phrase("snap-pizz", "fortissimo"), _phrase("pizz-normal", "forte")
    per = []
    for t, m, x in snaps:
        cands = [(abs(tp - t), mp, xp) for tp, mp, xp in pizz if abs(mp - m) <= 1]
        cands = [c for c in cands if c[0] < 0.4]
        if not cands:
            continue
        _d, mp, xp = min(cands, key=lambda c: c[0])
        a, b = vc.measure(x, _f0(m)), vc.measure(xp, _f0(mp))
        per.append({"t_s": round(t, 2), "midi": m, "pizz_midi": mp, "snap": a, "pizz": b,
                    **_rel(a, b)})  # fmt: skip
    rel_keys = sorted({k for r in per for k in r if k.endswith(("_re_pizz", "_ratio"))})
    res = {
        "n": len(per),
        "midis": [r["midi"] for r in per],
        "median": {k: _med([r["snap"] for r in per], k) for k in KEYS},
        "median_re_pizz": {k: _med(per, k) for k in rel_keys},
        "per_note": per,
    }
    print(json.dumps({k: res[k] for k in ("n", "midis", "median", "median_re_pizz")}, indent=1))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "reference.json").write_text(
        json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    return res


def _render(
    midis: list[int], kind: str, pull: float, gap_s: float, angle_deg: float | None = None
) -> np.ndarray:
    from tutti.strings.bass import bass as db
    from tutti.woodwind.air import Event

    ev = []
    for k, m in enumerate(midis):
        ev += [Event(0.2 + k * gap_s, m, True, VEL[kind]), Event(0.2 + (k + 0.9) * gap_s, m, False)]
    dur = 0.2 + len(midis) * gap_s + 0.5
    saved = dict(db.PROFILE)
    db.PROFILE["SNAP_PULL"] = tuple((v, y * pull) for v, y in saved["SNAP_PULL"])
    if angle_deg is not None:
        db.PROFILE["SNAP_ANGLE_RAD"] = float(np.radians(angle_deg))
    if os.environ.get("BASS_SNAP_RELEASE_S"):  # a study's pinch opening (s), the pool's workers too
        db.PROFILE["SNAP_RELEASE_S"] = float(os.environ["BASS_SNAP_RELEASE_S"])
    try:
        ctl = db.perform(ev, dur, seed=7, **{kind: [(0.0, dur + 1.0)]})
    finally:
        db.PROFILE.clear()
        db.PROFILE.update(saved)
    return db.to_wav(np.asarray(db.simulate(ctl)["radiated"], float), FS)


def _job(job: tuple) -> dict:
    midi, kind, pull, angle = job
    import violin_col_legno as vc

    x = _render([midi], kind, pull, 1.0, angle)
    return {"midi": midi, "kind": kind, "pull": (pull, angle), **vc.measure(x, _f0(midi))}


def model(pulls: list[float], workers: int, angles: list[float | None] = (None,)) -> dict:
    """``pulls`` x ``angles`` (degrees from the bowing plane; None the bass's default)."""
    his = json.loads((OUT / "reference.json").read_text(encoding="utf-8"))
    midis = sorted(set(his["midis"]))
    jobs = [(m, "pizz", 1.0, None) for m in midis] + [
        (m, "snap", p, a) for p in pulls for a in angles for m in midis
    ]
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_job, jobs))
    pz = {r["midi"]: r for r in rows if r["kind"] == "pizz"}
    res = {"his": {"median": his["median"], "median_re_pizz": his["median_re_pizz"]}, "pulls": {}}
    for p in pulls:
        for a in angles:
            sn = [r for r in rows if r["kind"] == "snap" and r["pull"] == (p, a)]
            rel = [_rel(r, pz[r["midi"]]) for r in sn]
            key = f"{p}" if a is None else f"{p}_{a:g}deg"
            res["pulls"][key] = {
                "median": {k: _med(sn, k) for k in KEYS},
                "median_re_pizz": {k: _med(rel, k) for k in his["median_re_pizz"]},
                "per_note": sn,
            }
            print(f"pull x {p}, angle {a}")
            for k, v in his["median_re_pizz"].items():
                print(f"  {k:38s} his {v!s:>8}  ours {res['pulls'][key]['median_re_pizz'][k]!s:>8}")
    res["pizz"] = list(pz.values())
    OUT.mkdir(parents=True, exist_ok=True)
    tag = "pulls_" + "_".join(str(p) for p in pulls)
    if angles != (None,):
        tag += "_angles_" + "_".join(str(a) for a in angles)
    (OUT / f"{tag}.json").write_text(
        json.dumps(res, indent=1, default=str) + "\n", encoding="utf-8", newline="\n"
    )
    return res


LISTEN = (28, 31, 34, 38, 43, 49)  # his phrase's E1 G1 A#1 D2 G2 C#3
GAP_S = 0.9


def _listen_take(job: tuple) -> tuple[str, np.ndarray]:
    kind, pull, midis = job
    return f"{kind}_notes", _render(list(midis), kind, pull, GAP_S)


def listen(pull: float, workers: int) -> None:
    import fable_cello_listen as li

    out = OUT / "listen"
    out.mkdir(parents=True, exist_ok=True)
    li.OUT = out
    snaps = _phrase("snap-pizz", "fortissimo")
    found = {mm for _t, mm, _x in snaps}
    midis = [m for m in LISTEN if m in found] or sorted(found)[:6]  # his notes' own pitches
    with ProcessPoolExecutor(workers) as ex:
        for name, x in ex.map(_listen_take, [("snap", pull, midis), ("pizz", 1.0, midis)]):
            li.write(f"2_ours_{name}", x)
    y = np.zeros(int((0.2 + len(midis) * GAP_S + 0.5) * FS))
    for k, m in enumerate(midis):
        x = next(x for _t, mm, x in snaps if mm == m)
        a = int((0.2 + k * GAP_S) * FS)
        x = x[: min(x.size, y.size - a)]
        y[a : a + x.size] += x
    li.write("1_his_snap_notes", y)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("reference", "model", "listen"))
    ap.add_argument("--pull", type=float, nargs="*", default=[1.0])
    ap.add_argument("--angle", type=float, nargs="*", default=None, help="model: degrees")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    if a.what == "reference":
        reference()
    elif a.what == "model":
        model(a.pull, a.workers, tuple(a.angle) if a.angle else (None,))
    else:
        listen(a.pull[0], a.workers)


if __name__ == "__main__":
    main()
