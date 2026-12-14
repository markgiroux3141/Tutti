# ruff: noqa: E501
"""The deep-reed oboe's gestures at a note's arrival, tried one at a time and counted over draws.

``oboe_shell_phrase.py`` plays a note change one way (a slur: lips and breath to the next note's
over 30 ms with the fingers; a tongued note: the tongue's touch and the breath's accent). Four
arrivals fail there (LEDGER O-177): tongued low notes that start and die, the half-hole notes'
start, a slur down an octave into E4 / D4, C6 from A5. Here an arrival takes options, and an
experiment plays the same short phrases with each option set over several draws:

    tongue    the low notes tongued between other notes, the accent's size / length / timing
    arrive    a slur from a held note to a cell (lip force, breath) of the next: what holds there
    slur      a slur between two notes with a gesture (a push, a landing place, a lead)

Nothing here is a default. An arrival's options are the phrase player's (``oboe_shell_phrase.spec``);
what held here is its practised table (``practice_<tube>.json``).

    uv run --no-sync python scripts/woodwind/oboe_shell_gesture.py tongue --out t1 --draws 3 --jobs 10
    uv run --no-sync python scripts/woodwind/oboe_shell_gesture.py arrive --pairs E5:E4 D5:D4 --out a1
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import oboe_shell_live as osl  # noqa: E402
import oboe_shell_phrase as osph  # noqa: E402
import oboe_shell_play as osp  # noqa: E402

from tutti.core import common  # noqa: E402
from tutti.woodwind import oboe as ob  # noqa: E402

OUT = osph.OUT / "gesture"
TUBE, MAP = "dn-e1", "n6"
SPEAK_FRAMES = 5  # a note speaks from the first of this many frames in a row on it (10 ms each)


def arrivals(r: dict, items: list[tuple]) -> list[dict]:
    """Per note, from its time: when it speaks (the first SPEAK_FRAMES frames in a row on the
    note), how long before that it sounded another regime, the share on the note from 60 ms in,
    whether its last 0.15 s are on the note, cents and level over the frames on the note."""
    fr = osl.frames(r)
    out, t = [], 0.0
    for k, (nm, dur, d, art, *_) in enumerate(items):
        lead = osp.TONGUE_AT_S if k == 0 else 0.0
        idx = [i for i, tt in enumerate(fr["t"]) if t + lead <= tt < t + dur - 0.01]
        labs = [fr["label"][i] for i in idx]
        speak = None
        for j in range(len(labs) - SPEAK_FRAMES + 1):
            if all(lb == "note" for lb in labs[j : j + SPEAK_FRAMES]):
                speak = float(fr["t"][idx[j]] - t - lead)
                break
        upto = len(labs) if speak is None else int(round(speak / 0.01))
        wrong = sum(lb not in ("note", "lost", "silent", "none") for lb in labs[:upto]) * 0.01
        body = [
            lb
            for i, lb in zip(idx, labs, strict=True)
            if fr["t"][i] >= t + lead + min(0.06, 0.4 * dur)
        ]
        tail = [lb for i, lb in zip(idx, labs, strict=True) if fr["t"][i] >= t + dur - 0.16]
        on = [
            i for i, lb in zip(idx, labs, strict=True) if lb == "note" and np.isfinite(fr["f0"][i])
        ]
        hz = 440.0 * 2 ** ((ob.midi_of(nm) - 69) / 12)
        ends = max(set(tail), key=tail.count) if tail else "none"
        out.append({"note": nm, "art": art, "dyn": d, "speak_s": speak, "wrong_s": wrong,
                    "share": body.count("note") / max(len(body), 1),
                    "held": bool(tail) and tail.count("note") >= 0.8 * len(tail), "ends": ends,
                    "cents": float(np.median(1200 * np.log2(fr["f0"][on] / hz))) if on else None,
                    "level_db": float(np.median(fr["level_db"][on])) if on else None,
                    "labels": "".join("n" if lb == "note" else "." if lb == "silent" else "x" if lb == "lost" else lb[0] for lb in labs)})  # fmt: skip
        t += dur
    return out


def _job(args: tuple) -> dict:
    sub, name, items, tube, mapname, draw, tag, wav = args
    lines = {nm: osph.line(nm, mapname) for nm in {i[0] for i in items}}
    try:
        top = {nm: osph.tops(nm, mapname) for nm in lines}
        r = osph.take(
            osph.spec(name, items, tube, lines, draw, top=top, practice=osph.practice_of(tube))
        )
    except Exception as exc:  # noqa: BLE001 (a cell the reed's table cannot reach is a row, not a crash)
        return {"name": name, "tag": tag, "draw": draw, "error": repr(exc)}
    x = np.asarray(r["radiated"], float)
    if wav:
        import soundfile as sf

        d = OUT / sub
        d.mkdir(parents=True, exist_ok=True)
        sf.write(
            d / f"{name}_d{draw}.wav", (x * common.loudness_gain(x)).astype(np.float32), common.FS
        )
    return {"name": name, "tag": tag, "draw": draw, "items": [list(i) for i in items],
            "notes": arrivals(r, items), "elapsed_s": r["elapsed_s"]}  # fmt: skip


def run(sub: str, jobs_: list[tuple], jobs: int) -> list[dict]:
    d = OUT / sub
    d.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(_job, jobs_))
    (d / "rows.json").write_text(json.dumps(rows, indent=1), encoding="utf-8", newline="\n")
    return rows


# ---- the tongued low notes --------------------------------------------------------------------

TONGUE_NOTES = ("A#3", "B3", "C4", "C#4")
TONGUE_VARIANTS = {
    "base": {},
    "acc25": {"acc": 0.25},
    "acc80": {"acc": 0.8},
    "hold60": {"acc_hold_s": 0.06},
    "acc25_long": {"acc": 0.25, "acc_s": 0.15},
    "late20": {"rel_s": 0.02},
    "land90_acc25": {"land": 0.9, "acc": 0.25},
    "top": {"land_top": 0.0, "acc": 0.0},
    "top_acc25": {"land_top": 0.0, "acc": 0.25},
    "top_acc50": {"land_top": 0.0, "acc": 0.5},
    "under250": {"land_top": 250.0, "acc": 0.0},
    "under250_acc25": {"land_top": 250.0, "acc": 0.25},
    "over250": {"land_top": -250.0, "acc": 0.0},
    # the fingers down before the tongue lets go (the touch as long as the base's)
    "fingers_first": {"touch_s": 0.004, "rel_s": 0.02},
    "fingers_first28": {"touch_s": -0.004, "rel_s": 0.028},
    "touch60": {"touch": 1.5},
    "touch25": {"touch": 0.625},
    "quick": {"tongue_move_s": 0.002},
    "mid125": {"under_top": 125.0},
    "quick_touch": {"touch": 1.5, "tongue_move_s": 0.002},
    "mid125_quick": {"under_top": 125.0, "touch": 1.5, "tongue_move_s": 0.002},
}


def tongue_items(x: str, g: dict, dyn: float, ctx: str) -> list[tuple]:
    if ctx == "rep":
        seq = [x] * 6
    else:  # between other notes: "chg" the low notes' neighbours, or the notes named ("C5,E5,B4,A4")
        a, b, c, d = ("D4", "E4", "D4", "F4") if ctx == "chg" else ctx.split(",")
        seq = [a, x, b, x, c, x, d, x]
    return [
        (n, 0.3 if k + 1 < len(seq) else 0.5, dyn, "t", g if n == x else {})
        for k, n in enumerate(seq)
    ]


def tongue(
    sub: str,
    notes: list[str],
    variants: list[str],
    dyn: float,
    ctxs: list[str],
    draws: int,
    jobs: int,
    tube: str,
    mapname: str,
    wav: bool,
) -> None:
    jobs_ = []
    for x in notes:
        for v in variants:
            for ctx in ctxs:
                for k in range(draws):
                    nm = f"{x.replace('#', 's')}_{ctx.replace(',', '-').replace('#', 's')}_{v}"
                    jobs_.append(
                        (
                            sub,
                            nm,
                            tongue_items(x, TONGUE_VARIANTS[v], dyn, ctx),
                            tube,
                            mapname,
                            k,
                            (x, v, ctx),
                            wav,
                        )
                    )
    rows = run(sub, jobs_, jobs)
    out = [
        f"Tongued low notes at dynamic {dyn:g}, tube {tube}, maps {mapname}: starts that hold (the note's last 0.15 s on the note) of all starts, per variant",
        "",
    ]
    for v in variants:
        tot = [0, 0]
        per = []
        for x in notes:
            st = [
                q
                for r in rows
                if "error" not in r and r["tag"][0] == x and r["tag"][1] == v
                for q in r["notes"]
                if q["note"] == x
            ]
            ok = sum(q["held"] and q["share"] >= 0.8 for q in st)
            sp = [q["speak_s"] for q in st if q["speak_s"] is not None]
            per.append(f"{x} {ok}/{len(st)} ({np.median(sp) * 1e3 if sp else float('nan'):.0f} ms)")
            tot[0] += ok
            tot[1] += len(st)
        out.append(
            f"{v:14s} {tot[0]:3d} of {tot[1]:3d}   "
            + "  ".join(per)
            + f"   {json.dumps(TONGUE_VARIANTS[v])}"
        )
    err = [r for r in rows if "error" in r]
    out += [f"error: {r['name']} d{r['draw']}: {r['error']}" for r in err]
    text = "\n".join(out) + "\n"
    print(text)
    (OUT / sub / "README.txt").write_text(text, encoding="utf-8", newline="\n")


# ---- a slur's arrival, cell by cell -----------------------------------------------------------

FORCES = (2.0, 2.2, 2.4, 2.6, 2.8, 3.0)


def arrive(
    sub: str,
    pairs: list[str],
    dyn: float,
    breaths: list[float],
    draws: int,
    jobs: int,
    tube: str,
    mapname: str,
    g: dict,
    hold_s: float,
) -> None:
    """From the first note held at its dynamic, a slur to each cell of the second: what holds."""
    jobs_ = []
    for pr in pairs:
        hi, lo = pr.split(":")
        for f in FORCES:
            for p in breaths:
                for k in range(draws):
                    items = [
                        (hi, 0.45, dyn, "t", {}),
                        (lo, hold_s, dyn, "s", {**g, "cell": (f, p)}),
                    ]
                    jobs_.append(
                        (
                            sub,
                            f"{hi}_{lo}".replace("#", "s") + f"_{f:g}_{p:g}",
                            items,
                            tube,
                            mapname,
                            k,
                            (pr, f, p),
                            False,
                        )
                    )
    rows = run(sub, jobs_, jobs)
    out = [f"A slur's arrival per cell (the first note at dynamic {dyn:g}, tube {tube}, maps {mapname}; options {json.dumps(g)}).",
           "Per cell: N the note holds to its end (digit: how long before it speaks, x 0.1 s), o octave, t twelfth, . silent, x a sound that is none of them, ? other; one letter a draw; * the note's line passes here.", ""]  # fmt: skip
    for pr in pairs:
        lo = pr.split(":")[1]
        ln = osph.line(lo, mapname) or []
        out.append(f"{pr}     breath kPa: " + " ".join(f"{p / 1e3:5.2f}" for p in breaths))
        for f in FORCES:
            cells = []
            for p in breaths:
                s = ""
                for r in rows:
                    if r["tag"] != (pr, f, p) and r["tag"] != [pr, f, p]:
                        continue
                    if "error" in r:
                        s += "!"
                        continue
                    q = r["notes"][1]
                    if q["held"] and q["speak_s"] is not None:
                        s += str(min(int(q["speak_s"] / 0.1), 9))
                    else:
                        s += {
                            "octave": "o",
                            "twelfth": "t",
                            "lost": "x",
                            "silent": ".",
                            "note": "n",
                        }.get(q["ends"], "?")
                star = (
                    "*"
                    if any(
                        abs(q["force_n"] - f) < 0.05 and abs(q["pm_pa"] - p) < 0.26e3 for q in ln
                    )
                    else " "
                )
                cells.append(f"{s + star:>5s}")
            out.append(f"   {f:3.1f} N           " + " ".join(cells))
        out.append("")
    text = "\n".join(out) + "\n"
    print(text)
    (OUT / sub / "README.txt").write_text(text, encoding="utf-8", newline="\n")


# ---- a slur with a gesture --------------------------------------------------------------------

SLUR_VARIANTS = {
    "practised": None,  # the phrase player's own arrival (the tube's practised table)
    "base": {},
    "push": {"acc": 0.5},
    "land_loud": {"land": 0.95},
    "land_loud_push": {"land": 0.95, "acc": 0.5},
    "land_soft": {"land": 0.1},
    "lead30": {"lead_s": 0.03},
    "lag30": {"lead_s": -0.03},
    "slow100": {"move_s": 0.1},
    "dip_push": {"dip": 0.5, "dip_s": 0.03, "acc": 0.5},
    "ghost_push": {"ghost": 0.5, "acc": 0.5},
    "top": {"land_top": 0.0},
    "under250": {"land_top": 250.0},
    "over250": {"land_top": -250.0},
    "top_push25": {"land_top": 0.0, "acc": 0.25},
    "top_lead30": {"land_top": 0.0, "lead_s": 0.03},
    "slow150": {"move_s": 0.15},
    "lag100": {"move_s": 0.1, "lead_s": -0.05},
    "lag150": {"move_s": 0.15, "lead_s": -0.075},
    "top_glide": {"land_top": 0.0, "land_hold_s": 0.0, "land_s": 0.1},
    "top_glide30": {"land_top": 0.0, "land_hold_s": 0.03, "land_s": 0.1},
    "ghost_push25": {"ghost": 0.5, "acc": 0.25},
    "tongued": {"art": "t"},
    # the note played at its band's top (where an arrival catches), not landed there and left
    "u0": {"under_top": 0.0},
    "u125": {"under_top": 125.0},
    "u0_ff_t": {"art": "t", "touch_s": 0.004, "rel_s": 0.02, "under_top": 0.0},
    "u125_ff_t": {"art": "t", "touch_s": 0.004, "rel_s": 0.02, "under_top": 125.0},
    # the fingers down before the tongue lets go
    "tongued_ff": {"art": "t", "touch_s": 0.004, "rel_s": 0.02},
    "tongued_ff28": {"art": "t", "touch_s": -0.004, "rel_s": 0.028},
    "g75_20_at20": {"ghost": 0.75, "ghost_s": 0.02, "ghost_at_s": 0.02, "acc": 0.5},
    "g50_20_at20": {"ghost": 0.5, "ghost_s": 0.02, "ghost_at_s": 0.02, "acc": 0.5},
    "g75_12_at20": {"ghost": 0.75, "ghost_s": 0.012, "ghost_at_s": 0.02, "acc": 0.5},
    # a legato tongue: the tongue brushes the reed at the fingers' time, the breath pushed
    "g100_12": {"ghost": 1.0, "ghost_s": 0.012, "acc": 0.5},
    "g100_20": {"ghost": 1.0, "ghost_s": 0.02, "acc": 0.5},
    "g75_20": {"ghost": 0.75, "ghost_s": 0.02, "acc": 0.5},
    "g50_20": {"ghost": 0.5, "ghost_s": 0.02, "acc": 0.5},
    "top_glide_push25": {"land_top": 0.0, "land_hold_s": 0.0, "land_s": 0.1, "acc": 0.25},
    "push80": {"acc": 0.8},
    "push_hold": {"acc": 0.5, "acc_hold_s": 0.06},
    "firm": {"land_cell": (3.0, 3600.0)},
    "firm_push": {"land_cell": (3.0, 3600.0), "acc": 0.5},
}


def slur(
    sub: str,
    pairs: list[str],
    variants: dict,
    dyn: float,
    draws: int,
    jobs: int,
    tube: str,
    mapname: str,
    wav: bool,
    hold_s: float,
    draw0: int = 0,
) -> None:
    jobs_ = []
    for pr in pairs:
        hi, lo = pr.split(":")
        for v, g in variants.items():
            for k in range(draw0, draw0 + draws):
                if g is None:
                    lo_it = (lo, hold_s, dyn, "s")
                else:  # "art": "t" plays the arrival tongued, with the other options
                    lo_it = (
                        lo,
                        hold_s,
                        dyn,
                        g.get("art", "s"),
                        {k_: v_ for k_, v_ in g.items() if k_ != "art"},
                    )
                items = [(hi, 0.45, dyn, "t", {}), lo_it]
                jobs_.append(
                    (
                        sub,
                        f"{hi}_{lo}".replace("#", "s") + f"_{v}",
                        items,
                        tube,
                        mapname,
                        k,
                        (pr, v),
                        wav,
                    )
                )
    rows = run(sub, jobs_, jobs)
    out = [
        f"A slur with a gesture at dynamic {dyn:g}, tube {tube}, maps {mapname}. Per pair and variant, a draw each: the note holds (time to speak ms / another regime before it ms / cents), or what it ends as.",
        "",
    ]
    for v, g in variants.items():
        out.append(f"{v}   {json.dumps(g)}")
        n_ok = n_all = 0
        for pr in pairs:
            cells = []
            for r in rows:
                if tuple(r["tag"]) != (pr, v):
                    continue
                n_all += 1
                if "error" in r:
                    cells.append("error")
                    continue
                q = r["notes"][1]
                if q["held"] and q["speak_s"] is not None:
                    n_ok += 1
                    cells.append(
                        f"{q['speak_s'] * 1e3:.0f}/{q['wrong_s'] * 1e3:.0f}/{q['cents']:+.0f}c"
                    )
                else:
                    cells.append(f"ends {q['ends']}")
            out.append(f"    {pr:9s} " + "   ".join(cells))
        out.append(f"    holds {n_ok} of {n_all}")
        out.append("")
    text = "\n".join(out) + "\n"
    print(text)
    (OUT / sub / "README.txt").write_text(text, encoding="utf-8", newline="\n")


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("cmd", choices=["tongue", "arrive", "slur"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--tube", default=TUBE)
    ap.add_argument("--map", default=MAP)
    ap.add_argument("--notes", nargs="*", default=list(TONGUE_NOTES))
    ap.add_argument("--variants", nargs="*", default=None)
    ap.add_argument("--ctx", nargs="*", default=["chg"])
    ap.add_argument("--pairs", nargs="*", default=["E5:E4", "D5:D4"])
    ap.add_argument(
        "--breaths", nargs=3, type=float, default=[2.0, 7.0, 0.5], help="kPa: from, to, step"
    )
    ap.add_argument("--dyn", type=float, default=0.5)
    ap.add_argument("--draws", type=int, default=3)
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--hold", type=float, default=0.7, help="the arrival note's length, s")
    ap.add_argument("--opts", default="{}", help="arrive: the slur's options, JSON")
    ap.add_argument("--wav", action="store_true")
    ap.add_argument("--draw0", type=int, default=0, help="slur: the first draw (held-out draws)")
    a = ap.parse_args()
    if a.cmd == "tongue":
        tongue(
            a.out,
            a.notes,
            a.variants or list(TONGUE_VARIANTS),
            a.dyn,
            a.ctx,
            a.draws,
            a.jobs,
            a.tube,
            a.map,
            a.wav,
        )
    elif a.cmd == "arrive":
        b0, b1, db = a.breaths
        breaths = [round(1e3 * (b0 + db * k), 1) for k in range(int(round((b1 - b0) / db)) + 1)]
        arrive(
            a.out,
            a.pairs,
            a.dyn,
            breaths,
            a.draws,
            a.jobs,
            a.tube,
            a.map,
            json.loads(a.opts),
            a.hold,
        )
    else:
        vs = {v: SLUR_VARIANTS[v] for v in (a.variants or list(SLUR_VARIANTS))}
        slur(a.out, a.pairs, vs, a.dyn, a.draws, a.jobs, a.tube, a.map, a.wav, a.hold, a.draw0)


if __name__ == "__main__":
    main()
