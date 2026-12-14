# ruff: noqa: E501  (the tables' prints)
"""Reading the oboe deep reed's maps (docs/woodwind/OBOE_DEEP_REED_PLAN.md): what
``oboe_shell_play.py grid`` wrote, against real oboists and today's oboe.

    uv run python scripts/woodwind/oboe_shell_map.py refs --notes A#3 D4 A4     # the references
    uv run python scripts/woodwind/oboe_shell_map.py table map1                 # cents / level
    uv run python scripts/woodwind/oboe_shell_map.py tone map1 [--cents 15]     # bands re players

``refs`` writes reports/woodwind/oboe/deep_reed/reference.json: per note and dynamic (pp, mf, ff)
the held middle's level and band shares of Iowa MIS's oboist (levels on the file's scale: the
steps between dynamics are what matter), the Philharmonia oboist (bands only: the files are
normalized), and today's oboe (``oboe_design.main_oboe()`` at velocity 0, 2/3, 1; the same
radiation and units as the deep reed's renders).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import oboe_shell_play as osp  # noqa: E402

from tutti.woodwind import oboe as ob  # noqa: E402

OUT = osp.OUT
REF = OUT / "reference.json"
DYNS = ("pp", "mf", "ff")
VEL = {"pp": 0.0, "mf": 2 / 3, "ff": 1.0}
TODAY_S = 1.2


def _level(x: np.ndarray) -> float:
    return round(20 * math.log10(float(np.std(x)) + 1e-12), 2)


def _ref_job(note: str) -> tuple[str, dict]:
    import oboe_behaviour as ob_b
    import oboe_dynamics as odyn

    m = ob.midi_of(note)
    row: dict = {"iowa": {}, "phil": {}, "today": {}}
    for dyn in DYNS:
        x, _oct = ob_b.iowa_held(dyn, m)
        if x is not None:
            row["iowa"][dyn] = {"level_db": _level(x), "bands_db": osp.band_db(x, 44100.0)}
        got = ob_b.phil_held_and_whole(m, dyn)
        if got is not None:
            seg, _y, fs, _name = got
            seg = seg.mean(axis=1) if seg.ndim > 1 else seg
            row["phil"][dyn] = {"bands_db": osp.band_db(seg, fs)}
        out = odyn._simulate(odyn._ctl(m, TODAY_S, VEL[dyn]))
        rad = osp.to48(np.asarray(out["radiated"], float))
        seg = rad[int(osp.BODY_S * osp.common.FS) :]
        row["today"][dyn] = {"level_db": _level(seg), "bands_db": osp.band_db(seg, osp.common.FS)}
    return note, row


def refs(notes: list[str], jobs: int) -> dict:
    have = json.loads(REF.read_text(encoding="utf-8")) if REF.exists() else {}
    todo = [n for n in notes if n not in have]
    if todo:
        with ProcessPoolExecutor(min(jobs, len(todo))) as ex:
            for note, row in ex.map(_ref_job, todo):
                have[note] = row
        REF.write_text(json.dumps(have, indent=1), encoding="utf-8", newline="\n")
    return have


def load(name: str) -> list[dict]:
    rows = json.loads((OUT / f"{name}.json").read_text(encoding="utf-8"))["rows"]
    return [r for r in rows if "error" not in r]


def _groups(rows: list[dict]) -> dict:
    by: dict = defaultdict(list)
    for r in rows:
        by[(r["variant"], r["lip_mm"], r["note"])].append(r)
    return by


def _cell(rs: list[dict]) -> str:
    """One point's draws: cents / level when every draw is a whole note, else the states."""
    if not rs:
        return "."
    if all(r["state"] == "note" and r["whole"] for r in rs):
        c = float(np.median([r["cents"] for r in rs]))
        lv = float(np.median([r["level_db"] for r in rs]))
        return f"{c:+4.0f}/{lv:+3.0f}"
    short = {"silent": "-", "octave": "oct", "twelfth": "12th", "double": "dbl"}
    names = sorted(
        {
            short.get(r["state"], r["state"][:4])
            if not (r["state"] == "note" and r["whole"])
            else "ok"
            for r in rs
        }
    )
    return ",".join(names)


def table(rows: list[dict]) -> None:
    by = _groups(rows)
    order = {n: i for i, n in enumerate(dict.fromkeys(r["note"] for r in rows))}
    for key in sorted(by, key=lambda k: (k[0], k[1], order[k[2]])):
        rs = by[key]
        fs = sorted({r["force_n"] for r in rs})
        ps = sorted({r["pm_pa"] for r in rs})
        print(
            f"\n{key[2]} {key[0]} lips at {key[1]:g} mm  (cents / level dB; rows: N per lip; columns: kPa)"
        )
        print("       | " + "  ".join(f"{p / 1e3:8.2f}" for p in ps))
        for f in fs:
            cells = [_cell([r for r in rs if r["force_n"] == f and r["pm_pa"] == p]) for p in ps]
            print(f"  {f:4.2f} | " + "  ".join(f"{c:>8s}" for c in cells))


def tone(rows: list[dict], cents: float, jobs: int) -> None:
    """Per note and pad: the in-tune whole notes from soft to loud, each band's share against the
    Iowa oboist's at the dynamic whose share of the range it sits at (soft third pp, loud third
    ff), and the references' own rows."""
    notes = list(dict.fromkeys(r["note"] for r in rows))
    ref = refs(notes, jobs)
    names = " ".join(f"{b:>6s}" for b in osp.BAND_NAMES)
    by = _groups(rows)
    order = {n: i for i, n in enumerate(notes)}
    for note in notes:
        print(f"\n=== {note} ===   {'':30s} level | {names}")
        for src in ("iowa", "phil", "today"):
            for dyn in DYNS:
                r = ref[note][src].get(dyn)
                if r:
                    lv = f"{r['level_db']:6.1f}" if "level_db" in r else "      "
                    print(
                        f"  {src:5s} {dyn:2s} {'':27s} {lv} | "
                        + " ".join(f"{v:6.1f}" for v in r["bands_db"])
                    )
        for key in sorted((k for k in by if k[2] == note), key=lambda k: (k[0], k[1], order[k[2]])):
            ok = [
                r
                for r in by[key]
                if r["state"] == "note" and r["whole"] and abs(r["cents"]) <= cents
            ]
            ok.sort(key=lambda r: r["level_db"])
            for r in ok:
                print(f"  {key[0]:18s} F {r['force_n']:4.2f} {r['pm_pa'] / 1e3:4.1f} kPa {r['cents']:+4.0f} c {r['level_db']:6.1f} | "
                      + " ".join(f"{v:6.1f}" for v in r["bands_db"]))  # fmt: skip
            if ok:
                print(
                    f"  {key[0]:18s} range {ok[-1]['level_db'] - ok[0]['level_db']:.1f} dB over {len(ok)} points within {cents:g} c"
                )


def in_tune(rs: list[dict], cents: float) -> list[dict]:
    ok = [r for r in rs if r["state"] == "note" and r["whole"] and abs(r["cents"]) <= cents]
    return sorted(ok, key=lambda r: r["level_db"])


TOP = (6, 7)  # BANDS' 4-8 kHz and 8-16 kHz
MID = (2, 3)  # 1-1.5 and 1.5-2 kHz


def dials(rows: list[dict], cents: float, jobs: int) -> None:
    """One line per embouchure (pad, lips' place) and note: the in-tune whole notes' count and
    level range, and the soft and loud ends' top bands against the Iowa oboist's pp and ff
    (dB over his share: + is brighter than the player)."""
    notes = list(dict.fromkeys(r["note"] for r in rows))
    ref = refs(notes, jobs)
    by = _groups(rows)
    order = {n: i for i, n in enumerate(notes)}
    print(
        f"in tune: whole notes within {cents:g} c; soft / loud: level dB, then 4-8 kHz and 8-16 kHz re Iowa's pp / ff"
    )
    summary: dict = defaultdict(list)
    for key in sorted(by, key=lambda k: (k[1], k[0], order[k[2]])):
        ok = in_tune(by[key], cents)
        n_whole = sum(1 for r in by[key] if r["state"] == "note" and r["whole"])
        if not ok:
            print(f"lips {key[1]:g} mm {key[0]:18s} {key[2]:4s} | none in tune ({n_whole} whole)")
            continue
        lo, hi = ok[0], ok[-1]
        io = ref[key[2]]["iowa"]

        def over(r, dyn, io=io):
            if dyn not in io:
                return [float("nan")] * 2
            return [r["bands_db"][i] - io[dyn]["bands_db"][i] for i in TOP]

        a, b = over(lo, "pp"), over(hi, "ff")
        rng = hi["level_db"] - lo["level_db"]
        summary[(key[1], key[0])].append((rng, a, b, len(ok), n_whole))
        print(f"lips {key[1]:g} mm {key[0]:18s} {key[2]:4s} | {len(ok):3d} of {n_whole:3d} whole | range {rng:5.1f} dB | "
              f"soft {lo['level_db']:6.1f} (F {lo['force_n']:.1f}, {lo['pm_pa'] / 1e3:.1f} kPa) {a[0]:+5.1f} {a[1]:+5.1f} | "
              f"loud {hi['level_db']:6.1f} (F {hi['force_n']:.1f}, {hi['pm_pa'] / 1e3:.1f} kPa) {b[0]:+5.1f} {b[1]:+5.1f}")  # fmt: skip
    print(
        "\nmedians over the notes: range | soft 4-8k, 8-16k re pp | loud 4-8k, 8-16k re ff | in tune / whole"
    )
    for key, v in sorted(summary.items()):
        med = lambda xs: float(np.nanmedian(xs))  # noqa: E731
        print(f"lips {key[0]:g} mm {key[1]:18s} ({len(v)} notes) | {med([x[0] for x in v]):5.1f} | "
              f"{med([x[1][0] for x in v]):+5.1f} {med([x[1][1] for x in v]):+5.1f} | "
              f"{med([x[2][0] for x in v]):+5.1f} {med([x[2][1] for x in v]):+5.1f} | "
              f"{sum(x[3] for x in v)} / {sum(x[4] for x in v)}")  # fmt: skip


def line_of(rs: list[dict], cents: float) -> list[dict]:
    """A note's in-tune line at one embouchure: per lip force (the level's dial) the breath whose
    whole note is nearest its pitch, kept if within ``cents``; soft to loud. A point with draws
    counts only if every draw is a whole note (its numbers: the draws' medians)."""
    pts: dict = defaultdict(list)
    for r in rs:
        pts[(r["force_n"], r["pm_pa"])].append(r)
    best: dict = {}
    for (f, p), ds in pts.items():
        if not all(d["state"] == "note" and d["whole"] for d in ds):
            continue
        c = float(np.median([d["cents"] for d in ds]))
        if abs(c) > cents:
            continue
        row = {"force_n": f, "pm_pa": p, "cents": c, "draws": len(ds),
               "level_db": float(np.median([d["level_db"] for d in ds])),
               "bands_db": [float(v) for v in np.median([d["bands_db"] for d in ds], axis=0)],
               "shut": float(np.median([d["shut"] for d in ds]))}  # fmt: skip
        if f not in best or abs(c) < abs(best[f]["cents"]):
            best[f] = row
    return sorted(best.values(), key=lambda r: r["level_db"])


def lines(rows: list[dict], cents: float, jobs: int, save: str | None) -> dict:
    """Every note's in-tune line per embouchure, its range, and the ends' bands against the Iowa
    oboist's pp and ff; then per note the widest range over the embouchures (the pad's place as
    the third dial: each end from the pad that reaches furthest)."""
    notes = list(dict.fromkeys(r["note"] for r in rows))
    ref = refs(notes, jobs)
    by = _groups(rows)
    embs = sorted({(k[0], k[1]) for k in by})
    out: dict = {}
    print(
        f"in-tune lines (whole notes within {cents:g} c, one breath per lip force); top = 4-8 k, 8-16 k re Iowa's pp / ff\n"
    )
    for emb in embs:
        print(f"--- {emb[0]}, lips at {emb[1]:g} mm")
        rngs = []
        for note in notes:
            ln = line_of(by.get((emb[0], emb[1], note), []), cents)
            out.setdefault(note, {})[f"{emb[0]}@{emb[1]:g}"] = ln
            if not ln:
                print(f"  {note:4s} none")
                continue
            lo, hi = ln[0], ln[-1]
            io = ref[note]["iowa"]
            a = (
                [lo["bands_db"][i] - io["pp"]["bands_db"][i] for i in TOP]
                if "pp" in io
                else [float("nan")] * 2
            )
            b = (
                [hi["bands_db"][i] - io["ff"]["bands_db"][i] for i in TOP]
                if "ff" in io
                else [float("nan")] * 2
            )
            rngs.append(hi["level_db"] - lo["level_db"])
            path = " ".join(
                f"{p['force_n']:.1f}N/{p['pm_pa'] / 1e3:.1f}k({p['cents']:+.0f}c,{p['level_db']:.0f})"
                for p in ln
            )
            print(
                f"  {note:4s} {len(ln)} pts, range {rngs[-1]:5.1f} dB | soft top {a[0]:+5.1f} {a[1]:+5.1f} | loud top {b[0]:+5.1f} {b[1]:+5.1f} | {path}"
            )
        if rngs:
            print(
                f"  median range {float(np.median(rngs)):.1f} dB over {len(rngs)} of {len(notes)} notes"
            )
    print("\n--- every embouchure together (the pad's place as a dial)")
    rngs = []
    for note in notes:
        every = [(p, e) for e, ln in out[note].items() for p in ln]
        if not every:
            print(f"  {note:4s} none")
            continue
        lo = min(every, key=lambda x: x[0]["level_db"])
        hi = max(every, key=lambda x: x[0]["level_db"])
        io = ref[note]["iowa"]
        span = (
            (io["ff"]["level_db"] - io["pp"]["level_db"])
            if ("pp" in io and "ff" in io)
            else float("nan")
        )
        rngs.append(hi[0]["level_db"] - lo[0]["level_db"])
        print(
            f"  {note:4s} range {rngs[-1]:5.1f} dB (Iowa pp to ff {span:5.1f}) | soft {lo[0]['level_db']:6.1f} {lo[1]:22s} | loud {hi[0]['level_db']:6.1f} {hi[1]}"
        )
    if rngs:
        print(f"  median range {float(np.median(rngs)):.1f} dB")
    if save:
        (OUT / f"{save}.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("refs", "table", "tone", "dials", "lines"))
    ap.add_argument("--save", default=None)
    ap.add_argument("name", nargs="?")
    ap.add_argument("--notes", nargs="+", default=["A#3", "D4", "G4", "A4", "C5", "E5", "A5", "D6"])
    ap.add_argument("--cents", type=float, default=15.0)
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    if a.cmd == "refs":
        ref = refs(a.notes, a.jobs)
        for n in a.notes:
            for src in ("iowa", "phil", "today"):
                for dyn, r in ref[n][src].items():
                    print(n, src, dyn, r.get("level_db", ""), r["bands_db"])
    elif a.cmd == "table":
        table(load(a.name))
    elif a.cmd == "dials":
        dials(load(a.name), a.cents, a.jobs)
    elif a.cmd == "lines":
        lines(load(a.name), a.cents, a.jobs, a.save)
    else:
        tone(load(a.name), a.cents, a.jobs)


if __name__ == "__main__":
    main()
