# ruff: noqa: E501  (the tables' prints)
"""Phrases on the oboe's deep reed, note by note (the user, 2026-12-13: "keep going with this
idea and build out more": each note with its own practised embouchure, and its own reed and
tube trims where it needs them, the changes between notes interpolated).

Every note has a line: lip force and breath from soft to loud, read from its map
(``oboe_shell_note.py grid``: tongued accent starts, 8 substeps): in each row of lip force the
middle of the band of whole notes that starts above silence, where it is in tune. A
phrase is one take on the run-time reed (``oboe_shell_live.take``): a tongued note starts on its
line with the breath higher behind the tongue, a slur moves the lips and the breath with the
fingers. Nothing here changes a default.

    uv run python scripts/woodwind/oboe_shell_phrase.py lines --notes D4 E4 F#4 G4 A4
    uv run python scripts/woodwind/oboe_shell_phrase.py listen --names five --out listen1
    uv run python scripts/woodwind/oboe_shell_phrase.py retune --name dn-f1

Since 2026-12-14 this player on the tube ``dn-e1`` with the maps ``n7`` is the project's oboe (the
user: "it's now better than the original oboe"; LEDGER O-182): ``TUBE`` and ``MAP`` below, the
command line's defaults.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import oboe_shell_live as osl  # noqa: E402
import oboe_shell_note as osn  # noqa: E402
import oboe_shell_play as osp  # noqa: E402
import oboe_shell_tune as ost  # noqa: E402

from tutti.core import common  # noqa: E402
from tutti.woodwind import oboe as ob  # noqa: E402
from tutti.woodwind import oboe_design as od  # noqa: E402

OUT = osn.OUT
SETUP = ost.NOTE_SETUP
TUBE, MAP = "dn-e1", "n7"  # the oboe: its tube and its notes' maps (heard, adopted: O-182)
CENTS = 15.0
# a line's soft end is at most this far under its loud end (the Iowa oboist's 13-18; 14 until
# the maps reached looser lips and 10 kPa, O-180)
RANGE_DB = 18.0
FORCE_GAP_N = 0.35  # a line does not cross a gap in lip force wider than this
MOVE_S = 0.03  # a slur's lips and breath move over this, with the fingers
# a line's knot in a band of an even number of cells: "middle" between the two middle cells,
# "cell" the lower one (the lines of listen1 / range1, heard)
KNOT = "middle"
ACCENT = SETUP["accent"]
ACCENT_S = osp.ACCENT_S
TOUCH_S = 0.022  # a tongued note inside a phrase: the tongue on the reed this long before it
STOP_ON_S = osp.TONGUE_ON_S
_FLOW0 = osp.flow_reed


def _dir(note: str) -> Path:
    return OUT / note.replace("#", "s")


def bands(note: str, name: str) -> tuple[list[float], dict, list[tuple[float, int, int]]] | None:
    """The note's map read by rows of lip force: (the breaths, the cells, [(force, k0, k1)]): in
    each row the first run of whole notes above silence in breath, from breath k0 to k1 (a run
    reached through the octave, or an island past it, is not where a tongued note starts)."""
    paths = [q for q in (_dir(note) / f"{nm}.json" for nm in name.split(",")) if q.exists()]
    if not paths:
        return None
    path = paths[0]  # the first of the names that the note has
    rows = [r for r in json.loads(path.read_text(encoding="utf-8")) if "error" not in r]
    breaths = sorted({r["pm_pa"] for r in rows})
    cell = {(r["force_n"], r["pm_pa"]): r for r in rows}

    def whole(f, p):
        r = cell.get((f, p))
        return bool(r and r.get("state") == "note" and r.get("whole"))

    out = []
    for f in sorted({r["force_n"] for r in rows}):
        k0 = next(
            (
                k
                for k, p in enumerate(breaths)
                if cell.get((f, p), {}).get("state") not in ("silent", "lost")  # lost: it died
            ),
            None,
        )
        if k0 is None or not whole(f, breaths[k0]):
            continue
        k1 = k0
        while k1 + 1 < len(breaths) and whole(f, breaths[k1 + 1]):
            k1 += 1
        out.append((f, k0, k1))
    return breaths, cell, out


def band_cents(note: str, name: str) -> float | None:
    """The note's pitch where it is played: the median over the rows of lip force of the cents at
    the band's middle (in tune or not). None: no map, or fewer than three rows with a band."""
    bd = bands(note, name)
    if bd is None or len(bd[2]) < 3:
        return None
    breaths, cell, rows = bd
    return float(
        np.median([cell[(f, breaths[k0 + (k1 - k0) // 2])]["cents"] for f, k0, k1 in rows])
    )


def line(note: str, name: str) -> list[dict] | None:
    """The note's practised line, soft to loud: [{force_n, pm_pa, level_db, cents, room, under}]."""
    bd = bands(note, name)
    if bd is None:
        return None
    breaths, cell, rows = bd
    knots = []
    for f, k0, k1 in rows:
        mid = k0 + (k1 - k0) // 2  # the band's middle, the lower one of two
        ok = [k for k in range(k0, k1 + 1) if abs(cell[(f, breaths[k])]["cents"]) <= CENTS]
        if not ok:
            continue
        k = min(ok, key=lambda j: (abs(j - mid), j))
        r = cell[(f, breaths[k])]
        q = {"force_n": f, "pm_pa": breaths[k], "level_db": r["level_db"], "cents": r["cents"],
             "room": k1 - k, "under": k - k0}  # fmt: skip
        if KNOT == "middle" and (k1 - k0) % 2 and k == mid and mid + 1 in ok:
            # a band of an even number of cells: between its two middle cells (the lower one sat
            # one cell from silence: C#4's repeated tongued notes died there, O-178)
            r2 = cell[(f, breaths[mid + 1])]
            q = {"force_n": f, "pm_pa": 0.5 * (breaths[mid] + breaths[mid + 1]),
                 "level_db": 0.5 * (r["level_db"] + r2["level_db"]), "cents": 0.5 * (r["cents"] + r2["cents"]),
                 "room": k1 - mid - 0.5, "under": mid - k0 + 0.5}  # fmt: skip
        knots.append(q)
    knots.sort(key=lambda q: q["level_db"])
    out = []
    for q in knots:  # louder with more breath and a looser lip, one way
        if not out or (
            q["pm_pa"] >= out[-1]["pm_pa"]
            and q["force_n"] <= out[-1]["force_n"]
            and q["level_db"] > out[-1]["level_db"] + 0.3
        ):
            out.append(q)
    if not out:
        return None
    # no moving across lip forces the note has no knot at: the line is the longest stretch
    # without such a gap (A#5's loud end jumped 2.3 -> 1.7 N and played 106 c flat between, O-180)
    runs = [[out[0]]]
    for q in out[1:]:
        if runs[-1][-1]["force_n"] - q["force_n"] > FORCE_GAP_N:
            runs.append([])
        runs[-1].append(q)
    out = max(runs, key=lambda r: r[-1]["level_db"] - r[0]["level_db"])
    return [q for q in out if q["level_db"] >= out[-1]["level_db"] - RANGE_DB]


def scale(lines: dict) -> tuple[float, float]:
    """The dynamic 0..1 as a level (dB), the same for every note: the medians of the lines' soft
    and loud ends (``oboe_shell_live.level_scale``'s rule)."""
    lns = [ln for ln in lines.values() if ln]
    return (
        float(np.median([ln[0]["level_db"] for ln in lns])),
        float(np.median([ln[-1]["level_db"] for ln in lns])),
    )


def at(ln: list[dict], d: float, sc: tuple[float, float]) -> tuple[float, float]:
    """(lip force N, breath Pa) at the dynamic d in 0..1 on the common scale, along the note's
    line (linear in the level; a note cannot play softer or louder than its line)."""
    lv = np.array([q["level_db"] for q in ln])
    want = float(np.clip(sc[0] + float(np.clip(d, 0.0, 1.0)) * (sc[1] - sc[0]), lv[0], lv[-1]))
    return (
        float(np.interp(want, lv, [q["force_n"] for q in ln])),
        float(np.interp(want, lv, [q["pm_pa"] for q in ln])),
    )


LAND_HOLD_S = 0.10  # a landing place is held this long (the bassoon player's placing, B-226)
LAND_S = 0.12  # then left for the note's own over this
LEAP_SEMIS = 5  # a slur down by this much or more is a leap: it takes the note's practised arrival
# a note the tongue stops (an arrival's "sound_s"): the next note's fingers are set this long before
# its tongue lets go (the practised tongued leap's 20 ms, O-178); a silence longer than REST_S lets
# the breath down and raises it again over REST_RISE_S behind the tongue (design: chosen)
KEY_LEAD_S = 0.02
REST_S = 0.25
REST_RISE_S = 0.04
# a note's own dynamic curve (an arrival's "shape"): followed along its line from SHAPE_AT_S after
# its start, reached over SHAPE_S (the bassoon player's placing, B-226), a point every SHAPE_STEP_S
SHAPE_AT_S = 0.10
SHAPE_S = 0.12
SHAPE_STEP_S = 0.04


def practice_of(tube: str | None) -> dict | None:
    """The practised arrivals on a tube (``oboe_shell_gesture.py``'s counts over draws), or None."""
    p = OUT / "gesture" / f"practice_{tube}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def gesture_of(prev: str | None, nm: str, art: str, practice: dict | None) -> dict:
    """A note's arrival as practised: a slur down by LEAP_SEMIS or more takes the note's own
    gesture, from its octave(s) above ("octave") or from another note ("leap"); a slur up into a
    note with an entry (C6) takes that; a tongued leap down takes the table's "tongued_leap" (the
    fingers down before the tongue lets go); any other tongued note or slur is plain."""
    # a tongued note's own accent, where the table has one (the half-hole notes: O-180)
    own = {"acc": practice["accent"][nm]} if practice and nm in practice.get("accent", {}) else {}
    if prev is None:
        return own
    semis = ob.midi_of(prev) - ob.midi_of(nm)
    if art == "t":
        leap = practice.get("tongued_leap", {}) if practice and semis >= LEAP_SEMIS else {}
        return own | dict(leap)
    push = {"acc": ACCENT} if art == "a" else {}
    if not practice:
        return push
    if semis >= LEAP_SEMIS:
        kind = "octave" if semis % 12 == 0 else "leap"
        own = practice["down"].get(nm, {}).get(kind)
        if own is None and ob.midi_of(nm) <= ob.midi_of(practice["default_to"]):
            own = practice["default"][kind]
        return dict(own) if own is not None else push
    if semis < 0 and nm in practice.get("up", {}):
        return dict(practice["up"][nm])
    return push


def tops(note: str, mapname: str) -> tuple[list[float], list[float]] | None:
    """The top of the note's band (the last breath of the first run of whole notes above silence,
    Pa) per lip force of its map, the forces rising."""
    bd = bands(note, mapname)
    if bd is None:
        return None
    breaths, _, rows = bd
    rows = sorted(rows)
    return [f for f, _, _ in rows], [breaths[k1] for _, _, k1 in rows]


def spec(
    name: str,
    items: list[tuple],
    tube: str | None,
    lines: dict,
    draw: int = 0,
    move_s: float = MOVE_S,
    top: dict | None = None,
    practice: dict | None = None,
) -> dict:
    """``items``: [(note, seconds, dynamic 0..1, "t" tongued | "s" slurred | "a" slurred with a
    push of the breath (the tongued note's accent without the tongue))], or with a fifth
    entry, the arrival's options; without it they are the practised ones (``gesture_of``).
    An arrival's options:

    cell        (lip force N, breath Pa) the note is held at, in place of its line at the dynamic
    under_top   the note held at its line's lip force with the breath this far (Pa) under the
                top of its band there, in place of the line's breath
    land        a dynamic on the note's line to land at, held LAND_HOLD_S, left over LAND_S
    land_cell   the same as a cell
    land_top    land at the note's own lip force with the breath this far (Pa) under the top of
                its band there (``tops``; negative: over it)
    acc, acc_s, acc_hold_s   the breath's accent (x 1 + acc), held, then let down over acc_s
                (a tongued note's default: the setup's; a slur's: none)
    land_hold_s, land_s   the landing's own times (LAND_HOLD_S, LAND_S)
    rel_s       the tongue lets go this long after the fingers' time (0.002)
    touch, tongue_move_s   the tongue's force (x the setup's touch) and its time to leave
    touch_s     the tongue is on the reed this long before the fingers' time
    move_s, lead_s   a slur's lips and breath move over move_s, centred lead_s before the fingers
    ghost, ghost_s, ghost_at_s   a slur with the tongue brushing the reed (0..1 of a touch) for
                ghost_s, centred ghost_at_s after the fingers' time; the accent from its end
    dip, dip_s  a slur's breath x (1 - dip) at the arrival for dip_s, before the accent
    sound_s     the tongue stops the note this long after its start (the rest of its time is
                silence; the note after it is tongued, its fingers set under the tongue)
    shape       [(seconds from the note's start, dynamic 0..1)]: the dynamic inside the note,
                followed along its line (linear between the points)
    vib         the note's vibrato: {rate_hz, breath, lip_n, ...} (``oboe_shell_live.take``)
    """
    touch = osp.TONGUE_TOUCH
    sc = scale(lines)
    notes, lip, breath, tongue, vibs = [], [], [], [], []
    t, last = 0.0, None
    stop_t, rested = None, False  # the tongue stopped the note before; the breath was let down
    for k, it in enumerate(items):
        nm, dur, d, art = it[:4]
        g = it[4] if len(it) > 4 else gesture_of(items[k - 1][0] if k else None, nm, art, practice)
        f, p = g["cell"] if "cell" in g else at(lines[nm], d, sc)
        if "under_top" in g:
            p = float(np.interp(f, *top[nm])) - float(g["under_top"])
        if "land_cell" in g:
            fl, pl = g["land_cell"]
        elif "land_top" in g:
            fl, pl = f, float(np.interp(f, *top[nm])) - float(g["land_top"])
        elif "land" in g:
            fl, pl = at(lines[nm], g["land"], sc)
        else:
            fl, pl = f, p
        tongued = k == 0 or art == "t"
        acc = float(g.get("acc", ACCENT if tongued else 0.0))
        acc_s, hold = float(g.get("acc_s", ACCENT_S)), float(g.get("acc_hold_s", 0.0))
        if k == 0:
            notes.append((nm, 0.0))
            lip.append((0.0, fl))
            breath += osl.breath_start(pl * (1 + acc), 0.0)
            tongue += osl.tongued_start()
            t_acc = osp.TONGUE_AT_S
        elif stop_t is not None:  # the tongue is on the reed since the stop: it lets go on the beat
            if not tongued:
                raise ValueError(f"{name}: {nm} is slurred from a stopped note")
            notes.append((nm, max(t - KEY_LEAD_S, stop_t + 0.005)))
            ta, tb = (t - 0.01 - REST_RISE_S, t - 0.01) if rested else (t - 0.02, t)
            t_acc = t + 0.002
            tongue += [(t_acc, touch), (t_acc + float(g.get("tongue_move_s", osp.TONGUE_MOVE_S)), 0.0)]  # fmt: skip
            lip += [(ta, last[0]), (tb, fl)]
            breath += [(ta, 0.0 if rested else last[1]), (tb, pl * (1 + acc))]
        else:
            notes.append((nm, t))
            if tongued:
                ta, tb = t - 0.02, t
                t_acc = t + float(g.get("rel_s", 0.002))
                on = float(g.get("touch_s", TOUCH_S))
                tch = touch * float(g.get("touch", 1.0))
                tongue += [(t - on - STOP_ON_S, 0.0), (t - on, tch), (t_acc, tch),
                           (t_acc + float(g.get("tongue_move_s", osp.TONGUE_MOVE_S)), 0.0)]  # fmt: skip
            else:
                mv, lead = float(g.get("move_s", move_s)), float(g.get("lead_s", 0.0))
                ta, tb = t - lead - mv / 2, t - lead + mv / 2
                t_acc = tb
                if g.get("ghost"):
                    gs = float(g.get("ghost_s", 0.012))
                    tg = t + float(g.get("ghost_at_s", 0.0))
                    tongue += [(tg - gs / 2 - 0.004, 0.0), (tg - gs / 2, touch * g["ghost"]),
                               (tg + gs / 2, touch * g["ghost"]), (tg + gs / 2 + 0.004, 0.0)]  # fmt: skip
                    t_acc = max(tb, tg + gs / 2)
            lip += [(ta, last[0]), (tb, fl)]
            breath.append((ta, last[1]))
            if not tongued and g.get("dip"):
                ds = float(g.get("dip_s", 0.03))
                breath += [(tb, pl * (1 - g["dip"])), (tb + ds, pl * (1 - g["dip"]))]
                t_acc = tb + ds + 0.02
                breath.append((t_acc, pl * (1 + acc)))
            else:
                breath.append((tb, pl * (1 + acc)))
        if acc or hold:
            breath += [(t_acc + hold, pl * (1 + acc)), (t_acc + hold + acc_s, pl)]
        if (fl, pl) != (f, p):
            t0 = max(t + float(g.get("land_hold_s", LAND_HOLD_S)), breath[-1][0])
            ls = float(g.get("land_s", LAND_S))
            lip += [(t0, fl), (t0 + ls, f)]
            breath += [(t0, pl), (t0 + ls, p)]
        end = t + float(g.get("sound_s", dur))
        if "shape" in g:
            st, sd = (np.asarray(v, float) for v in zip(*g["shape"], strict=True))
            t0 = max(t + SHAPE_AT_S, lip[-1][0] + 1e-3, breath[-1][0] + 1e-3)
            for tu in np.arange(t0, end - 0.03, SHAPE_STEP_S):
                w = 0.5 - 0.5 * np.cos(np.pi * min((tu - t0) / SHAPE_S, 1.0))
                f, p = at(lines[nm], d + (float(np.interp(tu - t, st, sd)) - d) * w, sc)
                lip.append((float(tu), f))
                breath.append((float(tu), p))
        if g.get("vib"):
            vibs.append({"t0": t, "t1": end} | dict(g["vib"]))
        stop_t, rested = None, False
        if "sound_s" in g:
            tongue += [(end, 0.0), (end + STOP_ON_S, touch)]
            stop_t = end
            rested = k + 1 < len(items) and dur - float(g["sound_s"]) > REST_S
            if rested:
                breath += [(end + 0.02, p), (end + 0.10, 0.0)]
        last = (f, p)
        t += dur
    if stop_t is None:
        breath += [(t, last[1]), (t + 0.08, 0.0)]
    else:
        breath += [(stop_t + 0.02, last[1]), (stop_t + 0.10, 0.0)]
    for nm_, tr in (("lip", lip), ("breath", breath), ("tongue", tongue)):
        tt = [q[0] for q in tr]
        if any(b < a - 1e-12 for a, b in zip(tt, tt[1:], strict=False)):
            raise ValueError(
                f"{name}: the {nm_}'s track goes back in time (a note too short for its gesture)"
            )
    return {"name": name, "notes": notes, "dur_s": t + 0.15, "tube": tube, "variant": SETUP["variant"],
            "draw": draw, "lip": lip, "breath": breath, "tongue": tongue, "items": items,
            **({"vibrato": vibs} if vibs else {})}  # fmt: skip


def take(sp: dict) -> dict:
    """The take on the run-time reed with the setup's substeps and reed volume (set on every job)."""
    osp.SUBSTEPS = SETUP["var"]["substeps"]
    osp.flow_reed = lambda sr, lump_m3=0.0: _FLOW0(sr, SETUP["lump_m3"])  # noqa: ARG005
    return osl.take(sp)


def judge(r: dict, items: list[tuple]) -> list[dict]:
    """Per note, from 60 ms in: the share of frames on the note, the median cents, the level."""
    fr = osl.frames(r)
    out, t = [], 0.0
    for nm, dur, d, art, *_ in items:
        lead = (
            osp.TONGUE_AT_S if t == 0.0 else 0.0
        )  # the first note sounds from the tongue's release
        k = [
            i
            for i, tt in enumerate(fr["t"])
            if t + lead + min(0.06, 0.4 * dur) <= tt < t + dur - 0.01
        ]
        labs = [fr["label"][i] for i in k]
        waver = None
        if dur >= WAVER_MIN_S:  # the level from 0.2 s in, its trend taken out: 5-95 % (dB)
            kk = [i for i in k if fr["t"][i] >= t + lead + 0.2]
            lv = fr["level_db"][kk]
            lv = lv - np.polyval(np.polyfit(fr["t"][kk], lv, 1), fr["t"][kk])
            waver = float(np.percentile(lv, 95) - np.percentile(lv, 5))
        hz = 440.0 * 2 ** ((ob.midi_of(nm) - 69) / 12)
        f0 = fr["f0"][k]
        c = 1200 * np.log2(f0[np.isfinite(f0)] / hz) if len(k) else np.array([])
        out.append({"note": nm, "art": art, "dyn": d, "share": labs.count("note") / max(len(labs), 1),
                    "cents": float(np.median(c)) if c.size else None, "level_db": float(np.median(fr["level_db"][k])) if k else None,
                    "top": max(set(labs), key=labs.count) if labs else "none", "waver_db": waver})  # fmt: skip
        t += dur
    return out


UP = ("D4", "E4", "F#4", "G4", "A4")
SCALE = UP + UP[-2::-1]
PHRASES = {
    "slurred_mf": [(n, 0.4, 0.5, "s") for n in SCALE[:-1]] + [("D4", 0.9, 0.5, "s")],
    "tongued_mf": [(n, 0.4, 0.5, "t") for n in SCALE[:-1]] + [("D4", 0.9, 0.5, "t")],
    "slurred_soft": [(n, 0.4, 0.1, "s") for n in SCALE[:-1]] + [("D4", 0.9, 0.1, "s")],
    "slurred_loud": [(n, 0.4, 0.9, "s") for n in SCALE[:-1]] + [("D4", 0.9, 0.9, "s")],
    "swell": [(n, 0.5, d, "s") for n, d in zip(SCALE, (0.1, 0.3, 0.5, 0.7, 0.9, 0.7, 0.5, 0.3, 0.1), strict=True)] + [("D4", 0.8, 0.1, "s")],
    "leaps": [("D4", 0.5, 0.5, "s"), ("A4", 0.5, 0.5, "s"), ("E4", 0.5, 0.5, "s"), ("G4", 0.5, 0.5, "s"), ("D4", 0.5, 0.5, "s"), ("F#4", 0.5, 0.5, "s"), ("A4", 0.5, 0.5, "s"), ("D4", 0.9, 0.5, "s")],
    "mixed": [("D4", 0.4, 0.5, "t"), ("E4", 0.4, 0.5, "s"), ("F#4", 0.4, 0.5, "s"), ("G4", 0.4, 0.6, "t"), ("A4", 0.6, 0.7, "s"), ("G4", 0.3, 0.6, "t"), ("F#4", 0.3, 0.5, "t"), ("E4", 0.3, 0.4, "t"), ("D4", 0.9, 0.3, "s")],
}  # fmt: skip
# each note alone, soft, medium, loud (the tone and the dynamics against today's oboe and Iowa)
ALL = tuple(ob.name_of(m) for m in ob.NOTES)
PHRASES |= {f"levels_{n.replace('#', 's')}": [(n, 1.2, 0.1, "t"), (n, 1.2, 0.5, "t"), (n, 1.2, 0.95, "t")] for n in ALL}  # fmt: skip


def updown(notes: tuple, dur: float, dyn: float, art: str, last: float = 0.9) -> list[tuple]:
    """Up the notes and back, the last one held."""
    seq = notes + notes[-2::-1]
    return [(n, dur, dyn, art) for n in seq[:-1]] + [(seq[-1], last, dyn, art)]


def _seq(notes: str, dur: float, dyn: float, art: str, last: float = 0.9) -> list[tuple]:
    ns = notes.split()
    return [(n, dur, dyn, art) for n in ns[:-1]] + [(ns[-1], last, dyn, art)]


LOW = ALL[: ALL.index("F4") + 1]  # A#3 .. F4: the narrow notes
FIRST = ALL[: ALL.index("C5") + 1]
C_MAJOR = ("C4", "D4", "E4", "F4", "G4", "A4", "B4", "C5")
D_MAJOR_2 = ("D5", "E5", "F#5", "G5", "A5", "B5")
TOP = ALL[ALL.index("C5") :]
PHRASES |= {
    # the first register (the low notes' narrow band; every chromatic neighbour)
    "low_slurred_mf": updown(LOW, 0.35, 0.5, "s"),
    "low_tongued_mf": updown(LOW, 0.35, 0.5, "t"),
    "low_slurred_soft": updown(LOW, 0.35, 0.15, "s"),
    "low_slurred_loud": updown(LOW, 0.35, 0.9, "s"),
    "low_leaps": _seq("D4 A#3 C4 F4 B3 E4 C#4 A#3 D#4 B3 D4", 0.45, 0.5, "s"),
    "chromatic_slurred": updown(FIRST, 0.25, 0.5, "s"),
    "cmajor_slurred": updown(C_MAJOR, 0.35, 0.5, "s"),
    "cmajor_tongued": updown(C_MAJOR, 0.35, 0.5, "t"),
    "cmajor_swell": [(n, 0.45, d, "s") for n, d in zip(C_MAJOR + C_MAJOR[-2::-1], (0.1, 0.2, 0.35, 0.5, 0.65, 0.8, 0.9, 0.95, 0.9, 0.8, 0.65, 0.5, 0.35, 0.2, 0.1), strict=True)],
    "first_arpeggio": _seq("C4 E4 G4 C5 G4 E4 C4 A#3 D4 F4 A#4 F4 D4 A#3", 0.4, 0.5, "s"),
    "first_melody": [("G4", 0.6, 0.4, "t"), ("E4", 0.3, 0.4, "s"), ("F4", 0.3, 0.45, "s"), ("G4", 0.6, 0.5, "t"), ("C5", 0.9, 0.7, "s"),
                     ("B4", 0.3, 0.6, "t"), ("A4", 0.3, 0.55, "s"), ("G4", 0.3, 0.5, "s"), ("F4", 0.3, 0.45, "s"), ("E4", 0.6, 0.4, "t"),
                     ("D4", 0.3, 0.35, "s"), ("C4", 1.2, 0.3, "s")],
    # the break and the second register
    "break_slurred": _seq("A4 B4 C5 C#5 D5 C#5 C5 B4 C5 D5 E5 D5 C5 A4", 0.4, 0.5, "s"),
    "break_tongued": _seq("A4 B4 C5 C#5 D5 C#5 C5 B4 C5 D5 E5 D5 C5 A4", 0.4, 0.5, "t"),
    "octaves": _seq("D4 D5 E4 E5 F#4 F#5 G4 G5 A4 A5 G5 G4 D5 D4", 0.45, 0.5, "s"),
    "second_slurred": updown(D_MAJOR_2, 0.35, 0.5, "s"),
    "second_tongued": updown(D_MAJOR_2, 0.35, 0.5, "t"),
    "second_soft": updown(D_MAJOR_2, 0.35, 0.15, "s"),
    "second_loud": updown(D_MAJOR_2, 0.35, 0.9, "s"),
    "top_chromatic": updown(TOP, 0.25, 0.5, "s"),
    "two_octaves": updown(("D4", "F#4", "A4", "D5", "F#5", "A5", "C6"), 0.4, 0.5, "s"),
    # leaps down into the low register (O-178: each lands by its practised arrival), up to C6
    "leaps_slurred": _seq("G4 C4 A4 D4 E5 E4 D5 B3 G5 G4 A5 E4 C5 F4 A4 A#3", 0.4, 0.5, "s"),
    "leaps_tongued": _seq("G4 C4 A4 D4 E5 E4 D5 B3 G5 G4 A5 E4 C5 F4 A4 A#3", 0.4, 0.5, "t"),
    "leaps_soft": _seq("G4 C4 A4 D4 E5 E4 D5 B3 G5 G4 A5 E4 C5 F4 A4 A#3", 0.4, 0.15, "s"),
    "leaps_loud": _seq("G4 C4 A4 D4 E5 E4 D5 B3 G5 G4 A5 E4 C5 F4 A4 A#3", 0.4, 0.9, "s"),
    "to_c6": _seq("A5 C6 B5 C6 G5 C6 A5", 0.45, 0.5, "s"),
}  # fmt: skip


def _push_down(items: list[tuple], semis: int = 5) -> list[tuple]:
    """The same phrase, a slur that leaps down by ``semis`` or more played with the breath's push."""
    out = [items[0]]
    for prev, it in zip(items, items[1:], strict=False):
        down = ob.midi_of(prev[0]) - ob.midi_of(it[0]) >= semis
        out.append((it[0], it[1], it[2], "a") if down and it[3] == "s" else it)
    return out


PHRASES |= {
    f"{n}_push": _push_down(PHRASES[n])
    for n in ("octaves", "two_octaves", "low_leaps", "first_arpeggio")
}
SETS = {
    "five": ("slurred_mf", "tongued_mf", "slurred_soft", "slurred_loud", "swell", "leaps", "mixed"),
    "low": ("low_slurred_mf", "low_tongued_mf", "low_slurred_soft", "low_slurred_loud", "low_leaps"),
    "first": ("chromatic_slurred", "cmajor_slurred", "cmajor_tongued", "cmajor_swell", "first_arpeggio", "first_melody"),
    "break": ("break_slurred", "break_tongued", "octaves"),
    "second": ("second_slurred", "second_tongued", "second_soft", "second_loud", "top_chromatic", "two_octaves"),
    "jumps": ("leaps_slurred", "leaps_tongued", "leaps_soft", "leaps_loud", "to_c6"),
}  # fmt: skip
PRACTISED = True  # a phrase's leaps take the tube's practised arrivals, where it has a table
WAVER_MIN_S = 0.8  # a note this long is read for a level waver (the soft D4's 8.5 Hz beat, 2 dB)
WAVER_DB = 1.0


def _job(args: tuple) -> dict:
    kind, name, tube, mapname, draw, sub, move_s = args
    import soundfile as sf

    d = OUT / "phrase" / sub
    d.mkdir(parents=True, exist_ok=True)
    items = PHRASES[name]
    if kind == "today":
        x = osl.today(items)
        sf.write(
            d / f"{name}_today.wav", (x * common.loudness_gain(x)).astype(np.float32), common.FS
        )
        return {"kind": kind, "name": name, "edges_db": osl.edges_db(x, items, 0.1)}
    lines = {nm: line(nm, mapname) for nm in {i[0] for i in items}}
    if not all(lines.values()):
        return {
            "kind": kind,
            "name": name,
            "error": "no line for " + " ".join(sorted(n for n, v in lines.items() if not v)),
        }
    top = {nm: tops(nm, mapname) for nm in lines}
    r = take(
        spec(name, items, tube, lines, draw, move_s, top, practice_of(tube) if PRACTISED else None)
    )
    x = np.asarray(r["radiated"], float)
    wav = f"{name}{'' if not draw else f'_d{draw}'}.wav"
    sf.write(d / wav, (x * common.loudness_gain(x)).astype(np.float32), common.FS)
    from tutti.woodwind import describe

    screen, t = [], 0.0
    for nm, dur, *_ in items:  # the describer per note, on the note's own stretch
        try:
            words = describe.sentence(
                describe.describe(x, common.FS, ob.midi_of(nm), t, t + dur - 0.02)
            )
        except Exception as exc:  # noqa: BLE001 (the screen is a reading)
            words = repr(exc)
        screen.append(f"{nm}: {words}")
        t += dur
    peak = float(np.max(np.abs(x[: int(0.1 * common.FS)]))) / (
        float(np.std(x[int(0.2 * common.FS) :])) + 1e-12
    )
    return {"kind": kind, "name": name, "draw": draw, "wav": wav, "notes": judge(r, items), "elapsed_s": r["elapsed_s"],
            "edges_db": osl.edges_db(x, items), "start_peak_re_rms": peak, "screen": screen,
            "mouthpiece_max_kpa": float(np.max(np.abs(r["mouthpiece"]))) / 1e3}  # fmt: skip


def show_lines(notes: list[str], mapname: str) -> dict:
    lines = {}
    for nm in notes:
        ln = line(nm, mapname)
        lines[nm] = ln
        if ln is None:
            print(f"{nm}: no line")
            continue
        print(f"{nm}: {len(ln)} knots, {ln[0]['level_db']:.1f} to {ln[-1]['level_db']:.1f} dB ({ln[-1]['level_db'] - ln[0]['level_db']:.1f}); "
              + " ".join(f"{q['force_n']:g}N/{q['pm_pa'] / 1e3:g}kPa/{q['cents']:+.0f}c/{q['under']}-{q['room']}" for q in ln))  # fmt: skip
    return lines


def listen(
    names: list[str],
    tube: str | None,
    mapname: str,
    draws: int,
    sub: str,
    jobs: int,
    with_today: bool,
    move_s: float = MOVE_S,
) -> None:
    jobs_ = [("deep", nm, tube, mapname, k, sub, move_s) for nm in names for k in range(draws)]
    if with_today:
        jobs_ += [("today", nm, tube, mapname, 0, sub, move_s) for nm in names]
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(_job, jobs_))
    out = [
        f"Phrases on the deep reed, tube {tube or 'the main tube'}, lines from the maps '{mapname}' (oboe_shell_phrase.py); every file at -20 LUFS.",
        "",
    ]
    for r in rows:
        ed = r.get("edges_db") or [0.0]
        clicks = (
            f"note changes' click measure median {np.median(ed):.0f} dB, worst {max(ed):.0f} dB"
        )
        if "error" in r:
            out.append(f"{r['name']}: {r['error']}")
            continue
        if r["kind"] == "today":
            out.append(f"{r['name']}_today.wav: the same phrase on today's oboe; {clicks}")
            continue
        per = " ".join(
            f"{q['note']}{q['art']}:{'-' if q['cents'] is None else format(q['cents'], '+.0f')}c/{q['share']:.2f}"
            for q in r["notes"]
        )
        bad = [
            q
            for q in r["notes"]
            if q["cents"] is None or abs(q["cents"]) > CENTS or q["share"] < 0.8
        ]
        out.append(
            f"{r['wav']}: {len(r['notes']) - len(bad)} of {len(r['notes'])} notes on pitch ({CENTS:g} c, 0.8 of the frames); {per}; levels {' '.join(format(q['level_db'], '.0f') for q in r['notes'])} dB; {clicks}; start peak {r['start_peak_re_rms']:.1f} x rms, mouthpiece max {r['mouthpiece_max_kpa']:.0f} kPa; {r['elapsed_s']:.0f} s"
        )
        out += [
            f"    {q['note']} at dynamic {q['dyn']:g}: the level wavers {q['waver_db']:.1f} dB"
            for q in r["notes"]
            if (q.get("waver_db") or 0.0) > WAVER_DB
        ]
        out += [
            f"    {w}"
            for w in r["screen"]
            if not w.split(": ", 1)[1].startswith("note (") or "," in w
        ]
    text = "\n".join(out) + "\n"
    print(text)
    d = OUT / "phrase" / sub
    (d / "README.txt").write_text(text, encoding="utf-8", newline="\n")
    (d / "rows.json").write_text(json.dumps(rows, indent=1), encoding="utf-8", newline="\n")


RETUNE_STEP = 0.8  # of a note's played error, per refit (the tuner's)
RETUNE_DEAD_C = 4.0  # a note this near its pitch at its band's middle is held where it is
RETUNE_NFEV = 100


def retune(name: str, start: str | None, mapname: str, free: str = "holes") -> None:
    """The tube refitted (``oboe_design.residuals``, least squares inside the design's bounds) so
    that each mapped note is in tune at its band's middle: its resonance's target moved by
    ``RETUNE_STEP`` x its pitch there; the other notes' resonances and every note's second
    resonance held where the start tube has them. ``free``: "holes" moves the tone holes only (the
    bore and the bell stay the start tube's: with them free the refit ``dn-d1`` bought A5's and
    A#5's pitch with the bell and D4 came out 8 dB brighter at 1.8-2 kHz, LEDGER O-176), "all"
    the design's 50 variables."""
    from scipy.optimize import least_squares

    base = od.main_oboe()
    if start:
        u0 = np.asarray(
            json.loads((ost.TUBES / f"{start}.json").read_text(encoding="utf-8"))["u"], float
        )
    else:
        u0 = np.asarray(
            json.loads(Path(od.MAIN_CONFIG).read_text(encoding="utf-8"))["tube"]["u"], float
        )
    pas = od.passive(od.from_vector(u0, base))
    targets, h2, moved = {}, {}, {}
    for m in ob.NOTES:
        n = ob.name_of(m)
        h2[m] = pas[m].harm2_c
        if pas[m].played_c is None:
            targets[m] = 0.0
            continue
        c = band_cents(n, mapname)
        targets[m] = pas[m].played_c
        if c is not None and abs(c) > RETUNE_DEAD_C:
            targets[m] -= RETUNE_STEP * c
            moved[n] = c
    print(
        "moved (the pitch at the band's middle, c): "
        + " ".join(f"{n}:{c:+.0f}" for n, c in moved.items())
    )
    u0 = np.clip(u0, -1.0, 1.0)
    n_fix = 0 if free == "all" else od.BORE_POINTS + od.BELL_POINTS
    idx = np.arange(n_fix, u0.size)

    def res(v: np.ndarray) -> np.ndarray:
        w = u0.copy()
        w[idx] = v
        return od.residuals(w, base, targets, False, h2)

    sol = least_squares(res, u0[idx], bounds=(-np.ones(idx.size), np.ones(idx.size)), diff_step=2e-3,
                        x_scale=1.0, max_nfev=RETUNE_NFEV)  # fmt: skip
    u = u0.copy()
    u[idx] = sol.x
    print(
        f"free: {free} ({idx.size} variables); the largest move {float(np.max(np.abs(u - u0))):.2f} of a variable's half range"
    )
    new = od.passive(od.from_vector(u, base), targets)
    print("the resonances' moves (c): " + " ".join(
        f"{ob.name_of(m)}:{new[m].played_c - pas[m].played_c:+.0f}" for m in ob.NOTES if new[m].played_c is not None and pas[m].played_c is not None))  # fmt: skip
    miss = [abs(new[m].played_c - targets[m]) for m in ob.NOTES if new[m].played_c is not None]
    print(f"the fit's misses: rms {float(np.sqrt(np.mean(np.square(miss)))):.1f} c, worst {max(miss):.1f} c; "
          f"at a bound: {int(np.sum(np.abs(u) > 0.999))} of {u.size}")  # fmt: skip
    ost.save(
        name, u, targets, {"from": start or "main", "map": mapname, "moved_c": moved, "free": free}
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("lines", "listen", "retune"))
    ap.add_argument("--name", default=None, help="retune: the new tube's name")
    ap.add_argument("--free", choices=("holes", "all"), default="holes", help="retune: what moves")
    ap.add_argument("--tube", default=TUBE)
    ap.add_argument("--map", default=MAP)
    ap.add_argument("--notes", nargs="+", default=None, help="lines: the notes (default: all)")
    ap.add_argument("--names", nargs="+", default=list(SETS["five"]),
                    help="phrases by name, a set's name (five, low, first, break, second, jumps), or levels:<note>,<note> / levels:all")  # fmt: skip
    ap.add_argument("--draws", type=int, default=1)
    ap.add_argument("--out", default="listen")
    ap.add_argument("--no-today", action="store_true")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--move", type=float, default=MOVE_S, help="a slur's embouchure move (s)")
    a = ap.parse_args()
    names = []
    for nm in a.names:
        if nm in SETS:
            names += SETS[nm]
        elif nm.startswith("levels:"):
            who = ALL if nm == "levels:all" else nm[7:].split(",")
            names += [f"levels_{n.replace('#', 's')}" for n in who]
        else:
            names.append(nm)
    a.names = names
    if a.cmd == "lines":
        show_lines(a.notes or list(ALL), a.map)
    elif a.cmd == "retune":
        retune(a.name, a.tube, a.map, a.free)
    else:
        listen(a.names, a.tube, a.map, a.draws, a.out, a.jobs, not a.no_today, a.move)


if __name__ == "__main__":
    main()
