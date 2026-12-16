"""A hand's own fingerings, chosen as a player finds them: by playing.

``horn_notes.py chart`` takes, per note, the valve combination whose resonance is nearest the
note. The stopped horn's resonances are not a harmonic series, and a note is played under its
resonance (the stopped notes of that chart sit about 30 c flat with either lip); the lips with
the longer channel have less room above the note, so they stay flat there, and a stopped note
far under its place flickers on the steepened bore (HORN_PLAN.md "The stopped horn with the
horn's lips"). A hornist finds stopped fingerings by ear. This script does that: every valve
combination with a resonance in ``WINDOW_C`` of the note is played on a grid of lip tensions
and breaths (the linear bore), and the note takes the fingering with a place to play in tune
at the most breaths, then the one nearest pitch, then the fewer valves. A place is where the
dynamics' path would put the note: the tension nearest pitch that keeps the path's margin to
its slot's edges (``horn_dynamics.guarded``, ``GUARD``). Counting the slot's last steady
tension as a place chose fingerings whose resonance sits on the note, which these lips reach
only at the slot's top: with the margin kept the stopped D4, D sharp 4 and F4 played 25-40 c
flat and the line went flat as it rose (the user's ear, 2026-12-15).

The trials are on the linear bore; loud, the steepened bore shows a second oscillation the
linear one does not, and a picked fingering can have no steady tension there (the dynamics'
path then ends at mf: the stopped B4, D5 and E5 on the double horn). ``loud`` plays such a
note's best fingerings on the steepened bore at the loud breaths, and the pick then takes the
first of its order that has a place at them.

    uv run python scripts/brass/horn_chart.py play --hand stopped --lip horn
    uv run python scripts/brass/horn_chart.py pick --hand stopped --lip horn   # writes the chart
    uv run python scripts/brass/horn_chart.py loud pick --hand stopped --lip horn  # after a path
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import horn_dynamics as hd  # noqa: E402
import horn_notes as hn  # noqa: E402

from tutti.brass import horn  # noqa: E402
from tutti.brass import horn_lab as lab  # noqa: E402
from tutti.brass import lip_soft as ls  # noqa: E402

# design: a resonance this far from the note is tried (the notes of the nearest-resonance chart
# play about 30 c under their resonance, and inside the slot's margin 50 c and more: the window
# reaches well above the note)
WINDOW_C = (-20.0, 125.0)
# Under E2 a note's own F side fingering has its second resonance about a semitone under the
# note (the fourth, sixth and eighth on the note's harmonics): the window reaches it.
LOW_WINDOW_C = -130.0
RYS = tuple(round(0.95 + 0.025 * k, 3) for k in range(17))  # the opening's resonance / the note
XS = (0.4, 0.63, 1.0, 1.6, 2.5)  # x the hand's mf breath: the stopped path's own
PLACE_C = 25.0  # a place to play: the path's tension within this of the note
GUARD = 0.025  # the margin of these lips' path (``horn_dynamics.py path --guard 0.025``)
FAR_C = 60.0  # a breath without a place counts as this far off
TIE_C = 3.0  # fingerings this close in pitch: the fewer valves
LOUD_XS = (1.6, 2.5)  # the breaths tried on the steepened bore (``loud``): f and ff
LOUD_TRIES = 4  # design: the fingerings of a note tried there, in the pick's order
# A hand that plays the horn's own chart elsewhere (the normal hand) keeps that fingering on
# the double horn where it has a place at as many breaths as the best and lies within this of
# its pitch (design: a player keeps the fingering they know unless another is clearly better
# in tune)
KEEP_C = 5.0


def played_file(hand: str) -> Path:
    return hn.OUT / f"chart_played_{hand}{lab.lip_tag()}.json"


def peaks_of(hand: str, slide_m: float, workers: int) -> dict:
    """Per fingering its resonances (Hz, MOhm, number), as ``horn_notes.chart``: the B flat
    side's, and the F side's where the hand plays the double horn (``lab.DOUBLE``)."""
    geo = lab.geo_for(hand, slide_m)
    rad = lab.rad_for(geo, hn.HANDS[hand])
    lab.ready(geo, rad, workers=workers)
    return hn.resonances_of(geo, rad)


def candidates(peaks: dict, m: int) -> list[dict]:
    """The fingerings to try on a note: every resonance inside ``WINDOW_C``, and the nearest."""
    every = sorted(
        (
            {"valves": list(combo), "resonance_hz": round(fr, 1), "partial": n,
             "cents": round(horn.cents(fr, horn.hz(m)), 1), "mohm": round(z, 1)}
            for combo, pk in peaks.items()
            for fr, z, n in pk
        ),
        key=lambda c: abs(c["cents"]),
    )  # fmt: skip
    lo = LOW_WINDOW_C if m < horn.LOWEST else WINDOW_C[0]
    return [c for k, c in enumerate(every)
            if k == 0 or lo <= c["cents"] <= WINDOW_C[1]]  # fmt: skip


def key_of(valves) -> str:
    return horn.keys_of(valves)


def n_keys(valves) -> int:
    """The keys a fingering presses: the valves and the thumb (not the F side's extra loops,
    which go with them)."""
    return sum(1 for k in valves if k <= horn.THUMB)


def _cell(args):
    hand, slide_m, m, valves, ry, x, lip = args
    if lab.LIP_NAME != lip:  # a pool started before the lips were chosen
        raise RuntimeError(f"the worker plays the lip {lab.LIP_NAME!r}, the job asks {lip!r}")
    geo = lab.geo_for(hand, slide_m)
    rad = lab.rad_for(geo, hn.HANDS[hand])
    r = lab.held(m, ry, hd.breath_of(hand, m, x), seconds=1.0, geo=geo, rad=rad, bands=False,
                 fingers={m: tuple(valves)}, hand=hand)  # fmt: skip
    keep = {k: r.get(k) for k in ("speaks", "cents", "cyc_sd_db", "alt_db", "rad_db")}
    keep["steady"] = bool(ls.steady(r))
    return m, key_of(valves), ry, x, keep


def _loud_cell(args):
    """A trial cell on the steepened bore, as the dynamics' path plays its own."""
    hand, slide_m, m, valves, ry, x, lip = args
    if lab.LIP_NAME != lip:
        raise RuntimeError(f"the worker plays the lip {lab.LIP_NAME!r}, the job asks {lip!r}")
    geo = lab.geo_for(hand, slide_m)
    rad = lab.rad_for(geo, hn.HANDS[hand])
    r = lab.held(m, ry, hd.breath_of(hand, m, x), seconds=1.2, nl=1.0, geo=geo, rad=rad,
                 bands=False, fingers={m: tuple(valves)}, hand=hand)  # fmt: skip
    keep = {k: r.get(k) for k in ("speaks", "cents", "cyc_sd_db", "alt_db", "rad_db")}
    keep["steady"] = bool(ls.steady(r))
    return m, key_of(valves), ry, x, keep


def short_notes(hand: str) -> list[int]:
    """The notes whose fitted path has a breath without a steady tension."""
    path = hd.load(f"path_{hand}")["notes"]
    return [int(m) for m, rows in path.items() if not all(r["steady"] for r in rows)]


def step_loud(hand: str, slide_m: float, workers: int, notes) -> None:
    """The loud breaths on the steepened bore, for the ``LOUD_TRIES`` best fingerings of each
    note (the pick's order, on the linear trials): kept in the played file as each
    fingering's ``loud`` cells, which ``pick`` then reads."""
    res = json.loads(played_file(hand).read_text(encoding="utf-8"))
    notes = short_notes(hand) if not notes else list(notes)
    print(f"loud: {[horn.name_of(m) for m in notes]}", flush=True)
    jobs = []
    for m in notes:
        order = ranked(
            list(res["notes"][str(m)].values()),
            loud=False,
            home=home_of(hand, m),
            close=m < horn.LOWEST,
        )
        for _s, e in order[:LOUD_TRIES]:
            cells = e.setdefault("loud", {})
            jobs += [(hand, slide_m, m, tuple(e["valves"]), ry, x, lab.LIP_NAME)
                     for ry in RYS for x in LOUD_XS if f"{ry}|{x}" not in cells]  # fmt: skip
    print(f"{len(jobs)} cells on the steepened bore", flush=True)
    with ProcessPoolExecutor(workers) as ex:
        for m, key, ry, x, keep in ex.map(_loud_cell, jobs, chunksize=2):
            res["notes"][str(m)][key]["loud"][f"{ry}|{x}"] = keep
    played_file(hand).write_text(json.dumps(res, indent=1, default=float), encoding="utf-8",
                                 newline="\n")  # fmt: skip


def step_play(hand: str, slide_m: float, workers: int) -> None:
    peaks = peaks_of(hand, slide_m, min(workers, 4))
    try:
        res = json.loads(played_file(hand).read_text(encoding="utf-8"))
    except FileNotFoundError:
        res = {"slide_m": slide_m, "notes": {}}
    if abs(res["slide_m"] - slide_m) > 1e-9:
        raise SystemExit(f"{played_file(hand).name} is for the slide at {res['slide_m']} m")
    jobs = []
    for m in lab.notes_for(hand):
        note = res["notes"].setdefault(str(m), {})
        seen = set()
        for c in candidates(peaks, m):
            key = key_of(c["valves"])
            ent = note.setdefault(key, {**c, "cells": {}})
            if key in seen:  # two of a fingering's resonances in the window: one play, named
                continue  # by the nearer
            seen.add(key)
            jobs += [(hand, slide_m, m, tuple(c["valves"]), ry, x, lab.LIP_NAME)
                     for ry in RYS for x in XS if f"{ry}|{x}" not in ent["cells"]]  # fmt: skip
    print(f"{len(jobs)} cells on the linear bore", flush=True)

    def keep_file() -> None:
        played_file(hand).write_text(json.dumps(res, indent=1, default=float), encoding="utf-8",
                                     newline="\n")  # fmt: skip

    with ProcessPoolExecutor(workers) as ex:
        for k, (m, key, ry, x, keep) in enumerate(ex.map(_cell, jobs, chunksize=4), 1):
            res["notes"][str(m)][key]["cells"][f"{ry}|{x}"] = keep
            if k % 1000 == 0:  # a long play is kept as it goes
                keep_file()
                print(f"  {k} of {len(jobs)}", flush=True)
    keep_file()
    step_pick(hand, write=False)


def place_c(cells: dict, x: float) -> float | None:
    """How near pitch the note is played at a breath (``place_cents`` without its sign)."""
    v = place_cents(cells, x)
    return None if v is None else abs(v)


def place_cents(cells: dict, x: float) -> float | None:
    """Cents from the note where the dynamics' path would play it at a breath, on the linear
    bore: the pitch's zero between steady tensions or the steady one nearest pitch
    (``horn_dynamics.zero_of``), moved to keep ``GUARD`` to the slot's edges where the pitch
    allows (``horn_dynamics.guarded``); None without a steady tension."""
    cs = [(ry, {"cents": c["cents"], "lw": c["rad_db"], "steady": c["steady"]})
          for ry in RYS for c in (cells[f"{ry}|{x}"],)]  # fmt: skip
    z = hd.zero_of(cs)
    return None if z is None else float(hd.guarded(cs, z, GUARD)[1])


def score(ent: dict) -> tuple[int, float]:
    """(the breaths with a place within ``PLACE_C``, the mean distance from pitch)."""
    at = [place_c(ent["cells"], x) for x in XS]
    n = sum(1 for v in at if v is not None and v <= PLACE_C)
    return n, float(np.mean([FAR_C if v is None else min(v, FAR_C) for v in at]))


def loud_places(ent: dict) -> list[float | None]:
    """Per loud breath the place on the steepened bore (cents), None without one."""
    return [place_cents(ent["loud"], x) for x in LOUD_XS]


def loud_n(ent: dict) -> int:
    return sum(1 for v in loud_places(ent) if v is not None and abs(v) <= PLACE_C)


def home_of(hand: str, m: int) -> str | None:
    """The fingering the hand already plays the note with (the horn's B flat chart), None
    for a hand whose chart is only its own (the stopped horn) and for a note the chart lacks."""
    if hand in hn.OWN_CHART or m not in horn.CHART:
        return None
    return key_of(horn.CHART[m][0])


def ranked(ents: list[dict], loud: bool = True, home: str | None = None,
           close: bool = False) -> list[tuple[tuple[int, float], dict]]:  # fmt: skip
    """A note's fingerings, best first: the most breaths with a place on the linear trials,
    the nearest pitch (``TIE_C``), the fewest keys (``close``: the nearest resonance instead: a
    note under E2, whose slot on a resonance a semitone over it is a quarter as wide: C sharp 2
    holds 0.975-1.05 x on F1 at mf, 1.025-1.325 x on F12). ``home``: the fingering kept where it is
    within ``KEEP_C`` of the best. ``loud``: where the loud breaths were tried on the
    steepened bore (``step_loud``), the fingerings tried come first, those with a place at
    the most loud breaths before the others."""
    rest, out = [(score(e), e) for e in ents], []
    while rest:
        top = max(s[0] for s, _e in rest)
        near = min(s[1] for s, _e in rest if s[0] == top)
        best = min(
            ((s, e) for s, e in rest if s[0] == top and s[1] <= near + TIE_C),
            key=lambda t: (abs(t[1]["cents"]) if close else n_keys(t[1]["valves"]), t[0][1]),
        )
        out.append(best)
        rest = [t for t in rest if t[1] is not best[1]]
    kept = [t for t in out if home is not None and key_of(t[1]["valves"]) == home]
    if kept and kept[0][0][0] == out[0][0][0] and kept[0][0][1] <= out[0][0][1] + KEEP_C:
        out = kept + [t for t in out if t is not kept[0]]
    if loud and any("loud" in e for _s, e in out):
        out.sort(key=lambda t: -loud_n(t[1]) if "loud" in t[1] else 1)  # stable: the order kept
    return out


def step_pick(hand: str, write: bool = True) -> None:
    res = json.loads(played_file(hand).read_text(encoding="utf-8"))
    notes, moved = {}, 0
    for m in lab.notes_for(hand):
        ents = list(res["notes"][str(m)].values())
        marks = [(score(e), e) for e in ents]
        order = ranked(ents, home=home_of(hand, m), close=m < horn.LOWEST)
        (n, off), best = order[0]
        nearest = min(ents, key=lambda e: abs(e["cents"]))
        moved += best is not nearest
        notes[m] = {k: best[k] for k in ("valves", "resonance_hz", "partial", "cents", "mohm")}
        notes[m]["played"] = {"breaths": n, "of": len(XS), "off_c": round(off, 1)}
        if "loud" in best:  # the steepened bore's loud breaths chose among the best
            first = ranked(ents, loud=False, home=home_of(hand, m), close=m < horn.LOWEST)[0][1]
            notes[m]["played"]["loud"] = {
                "places_c": [None if v is None else round(v, 1) for v in loud_places(best)],
                "tried": [key_of(e["valves"]) for _s, e in order if "loud" in e],
                "linear_pick": key_of(first["valves"]),
            }
            print(f"  {horn.name_of(m):4s} loud (the steepened bore at "
                  f"{' and '.join(str(x) for x in LOUD_XS)} x mf): "
                  + ", ".join(f"{key_of(e['valves'])} {loud_n(e)}/{len(LOUD_XS)} ["
                              + " ".join("." if v is None else f"{v:+.0f}" for v in loud_places(e))
                              + "]" for _s, e in order if "loud" in e))  # fmt: skip
        txt = ", ".join(
            f"{key_of(e['valves'])} ({e['cents']:+.0f} c): {s[0]}/{len(XS)} {s[1]:.0f} c ["
            + " ".join(
                "." if (v := place_cents(e["cells"], x)) is None else f"{v:+.0f}" for x in XS
            )
            + "]"
            for s, e in sorted(marks, key=lambda t: t[1]["cents"])
        )
        flag = "" if best is nearest else f"  (the nearest resonance: {key_of(nearest['valves'])})"
        print(f"  {horn.name_of(m):4s} -> {key_of(best['valves']):3s} {n}/{len(XS)} "
              f"{off:4.0f} c{flag} | {txt}")  # fmt: skip
    full = sum(1 for v in notes.values() if v["played"]["breaths"] == len(XS))
    print(f"{hand}, lips {lab.LIP_NAME}: {full} of {len(notes)} notes have a place at every "
          f"breath; {moved} notes take another fingering than the nearest resonance's")  # fmt: skip
    if write:
        hn.save(hn.chart_file(hand).stem,
                {"slide_m": res["slide_m"], "rule": "played (scripts/brass/horn_chart.py)",
                 "notes": notes})  # fmt: skip
        print(f"wrote {hn.chart_file(hand).name}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("steps", nargs="+", choices=("play", "loud", "pick"))
    ap.add_argument("--notes", nargs="*", type=int,
                    help="loud: the notes (default: those whose path misses a breath)")  # fmt: skip
    ap.add_argument("--hand", default="stopped", choices=sorted(hn.HANDS))
    ap.add_argument("--lip", choices=sorted(lab.LIPS), help="the lips (horn_lab.LIPS)")
    ap.add_argument("--slide", type=float, help="the main slide's pull, m (the lips' own)")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    lab.use_lip(a.lip)
    if a.hand not in hn.OWN_CHART and a.hand not in lab.DOUBLE.get(lab.LIP_NAME, ()):
        raise SystemExit(f"the {a.hand} hand plays the horn's own chart with the lips "
                         f"{lab.LIP_NAME!r} (a chart is picked for the stopped horn and for a "
                         f"hand on the double horn)")  # fmt: skip
    slide_m = lab.GEO.slide_m if a.slide is None else a.slide
    for step in a.steps:
        if step == "play":
            step_play(a.hand, slide_m, a.workers)
        elif step == "loud":
            step_loud(a.hand, slide_m, a.workers, a.notes)
        else:
            step_pick(a.hand)


if __name__ == "__main__":
    main()
