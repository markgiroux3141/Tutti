"""The tuba's fingerings, chosen as a player finds them: by playing (TUBA_PLAN.md "T6";
``scripts/brass/horn_chart.py``'s method on the tuba with its compensating valves).

    .venv/Scripts/python.exe scripts/brass/tuba_chart.py play     # ~45 min on 12 workers
    .venv/Scripts/python.exe scripts/brass/tuba_chart.py pick     # writes the chart
    .venv/Scripts/python.exe scripts/brass/tuba_chart.py slide    # the main slide, read off it

Every fingering of the four keys (on the compensating tube, ``tuba_horn.Tube``) with a resonance
inside the window of a note (``WINDOW_C``; the second and third resonances, which these lips pull
far, a wider one) is played on a grid of the lips' tensions x breaths (the linear bore, the lip
of ``tuba_horn``, the bell's solution as the load, the main slide ``SLIDE_M``). At each breath
the note's place is where the dynamics' path would play it: the pitch's zero between steady
tensions or the steady one nearest pitch, kept ``GUARD`` from the slot's edges where the pitch
allows (``horn_dynamics.zero_of`` / ``guarded``). The note takes the fingering with a place
within ``PLACE_C`` at the most breaths, then the nearest pitch (``TIE_C``), then the fewest keys;
the chart's own fingering (``tuba.CHART``) is kept where it is within ``KEEP_C`` of the best.

The breaths are x ``tuba_lab.breath_mf_pa`` (a unit of pressure only: the dynamics are set by
sound power, TUBA_TOP_FABLE.md), from a tubist's pp to past his ff on every note.

``slide``: the main slide's pull that puts the places at the players' mf of the notes on
resonances 2, 3, 4, 6 and 8 (the B flats and Fs a tubist tunes on) in tune in the mean, read off
the trials at 0.619 c a mm (TUBA_PLAN.md "T3"), with the middles of their steady bands beside it
(``tuba_notes.py slide``'s rule).

-> reports/brass/tuba2/t6/chart_played.json, config/brass/tuba_chart.json
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

import fable_tuba_lip as fl  # noqa: E402
import horn_dynamics as hd  # noqa: E402
import tuba_comp  # noqa: E402

from tutti.brass import lip_soft as ls  # noqa: E402
from tutti.brass import tuba  # noqa: E402
from tutti.brass import tuba_bore as tb  # noqa: E402
from tutti.brass import tuba_horn as th  # noqa: E402
from tutti.brass import tuba_lab as lab  # noqa: E402
from tutti.brass import tuba_radiation as tr  # noqa: E402
from tutti.brass.brass import hz  # noqa: E402

OUT = ROOT / "reports" / "brass" / "tuba2" / "t6"
CHART = ROOT / "config" / "brass" / "tuba_chart.json"
SLIDE_M = fl.SLIDE_M  # the write-up's first pass (TUBA_TOP_FABLE.md section 4); ``slide`` checks it
NOTES = tuple(range(tuba.midi_of("B0"), tuba.midi_of("F4") + 1))
KEYS = tuple(c for n in range(5) for c in itertools.combinations((1, 2, 3, 4), n))
# design: the window of a fingering's resonance re the note that is tried (the write-up's lip
# plays a held note 0-60 c under its resonance on the upper resonances; the second and third
# lie 30-125 c off equal temperament with the valves, tuba_comp.py show, and the lips pull them)
WINDOW_C = (-40.0, 130.0)
LOW_WINDOW_C = (-160.0, 160.0)  # resonances 2 and 3
RYS = tuple(round(0.95 + 0.025 * k, 3) for k in range(15))  # the opening's resonance / the note
# design: the resonances a tubist plays on (a B flat tuba's written range ends about its 12th)
TOP_RESONANCE = 12
N_TRY = 4  # the fingerings tried on a note, nearest resonance first, besides the chart's own
XS = (0.1, 0.2, 0.4, 0.8, 1.6)  # x tuba_lab.breath_mf_pa: a tubist's pp to past his ff
SECONDS = 2.0
GUARD = 0.025  # the dynamics' path's margin (``horn_dynamics.py path --guard``)
PLACE_C = 20.0  # a place to play: the path's tension within this of the note (design)
FAR_C = 60.0  # a breath without a place counts as this far off
TIE_C = 3.0  # fingerings this close in pitch: the fewer keys
KEEP_C = 5.0  # the chart's own fingering kept within this of the best (design: the horn's)
CPM = 0.619  # cents a mm of the main slide's pull (TUBA_PLAN.md "T3")
TUNE_ON = (2, 3, 4, 6, 8)

_PLAYED: dict = {}


def tube(slide_m: float = SLIDE_M) -> th.Tube:
    t = tb.frozen()
    return th.Tube(t.bore, t.loops_m, tuba_comp.frozen_comp(), slide_m)


def played(slide_m: float = SLIDE_M):
    """(the tube, its horn, its radiation), the bell's load prepared once in this process."""
    if slide_m not in _PLAYED:
        t = tube(slide_m)
        horn = t.horn()
        rad = tb.rad_of(horn)
        tr.prepare(horn, rad)
        _PLAYED[slide_m] = (t, horn, rad)
    return _PLAYED[slide_m]


def key_of(keys) -> str:
    return "".join(str(k) for k in keys) or "0"


def peaks(slide_m: float = SLIDE_M) -> dict[str, list[float]]:
    """Each fingering's resonances (Hz, the pedal's first), the solved bell as the end."""
    t = tube(slide_m)
    f = np.arange(15.0, 420.0, 0.5)
    return {key_of(k): numbered([float(x) for x in tb.resonances(t.horn(), th.keys_down(k, t), f)])
            for k in KEYS}  # fmt: skip


def numbered(rs: list[float]) -> list[float]:
    """The resonances indexed by their harmonic number (item n-1 is resonance n): on the longest
    fingerings (34, 134, 234, 1234) the pedal lies under the scan's 15 Hz, so the first peak
    found is the second; the number is read off the spacing of the next six, and a pedal not
    found is 0.0."""
    sp = float(np.median(np.diff(rs[2:8])))
    lead = max(0, round(rs[0] / sp) - 1)
    return [0.0] * lead + [round(x, 2) for x in rs]


def candidates(pk: dict, m: int) -> list[dict]:
    """The fingerings to try on a note: each resonance (2 to ``TOP_RESONANCE``) inside the
    window, the nearest of a fingering's when two are; the ``N_TRY`` nearest, and the chart's
    own fingering."""
    out = {}
    for key, rs in pk.items():
        for n, fr in enumerate(rs, start=1):
            if n < 2 or n > TOP_RESONANCE:
                continue
            c = 1200 * math.log2(fr / hz(m))
            lo, hi = LOW_WINDOW_C if n <= 3 else WINDOW_C
            if lo <= c <= hi and (key not in out or abs(c) < abs(out[key]["cents"])):
                out[key] = {"keys": [int(ch) for ch in key if ch != "0"], "partial": n,
                            "resonance_hz": round(fr, 1), "cents": round(c, 1)}  # fmt: skip
    every = sorted(out.values(), key=lambda e: abs(e["cents"]))
    home = home_of(m)
    return [e for k, e in enumerate(every) if k < N_TRY or key_of(e["keys"]) == home]


def _cell(args):
    slide_m, m, keys, ry = args
    t, horn, rad = played(slide_m)
    rows = []
    for x in XS:
        r = th.held(m, ry, x * lab.breath_mf_pa(m), t, seconds=SECONDS, radiation=rad,
                    keys=keys, bands=False)  # fmt: skip
        keep = {k: r.get(k) for k in ("speaks", "cents", "comb_c", "cyc_sd_db", "alt_db",
                                      "rad_db", "closed")}  # fmt: skip
        keep["steady"] = bool(r.get("speaks")) and bool(ls.steady(r))
        rows.append(keep)
    return m, key_of(keys), ry, rows


def played_file() -> Path:
    return OUT / "chart_played.json"


def save(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, default=float), encoding="utf-8", newline="\n")


def step_play(workers: int, notes=NOTES, slide_m: float = SLIDE_M) -> None:
    pk = peaks(slide_m)
    try:
        res = json.loads(played_file().read_text(encoding="utf-8"))
    except FileNotFoundError:
        res = {"slide_m": slide_m, "xs": XS, "rys": RYS, "peaks": pk, "notes": {}}
    if abs(res["slide_m"] - slide_m) > 1e-9:
        raise SystemExit(f"{played_file().name} is for the slide at {res['slide_m']} m")
    res["peaks"] = pk
    for note in res["notes"].values():  # entries stored before ``numbered``: relabel them
        for key, ent in note.items():
            n = 1 + int(np.argmin([abs(r - ent["resonance_hz"]) for r in pk[key]]))
            ent["partial"] = n
    jobs = []
    for m in notes:
        note = res["notes"].setdefault(str(m), {})
        for c in candidates(pk, m):
            ent = note.setdefault(key_of(c["keys"]), {**c, "cells": {}})
            ent.update(c)  # the cells are tensions re the note, not the resonance
            jobs += [(slide_m, m, tuple(c["keys"]), ry) for ry in RYS
                     if str(ry) not in ent["cells"]]  # fmt: skip
    print(f"{len(jobs)} tensions x {len(XS)} breaths on the linear bore", flush=True)
    with ProcessPoolExecutor(workers) as ex:
        for k, (m, key, ry, rows) in enumerate(ex.map(_cell, jobs, chunksize=2), 1):
            res["notes"][str(m)][key]["cells"][str(ry)] = rows
            if k % 200 == 0:
                save(played_file(), res)
                print(f"  {k} of {len(jobs)}", flush=True)
    save(played_file(), res)
    step_pick(write=False)


def cells_at(ent: dict, x: float) -> list[tuple[float, dict]]:
    j = XS.index(x)
    return [(ry, {"cents": rows[j]["cents"], "lw": rows[j]["rad_db"], "steady": rows[j]["steady"]})
            for ry in RYS if (rows := ent["cells"].get(str(ry))) is not None]  # fmt: skip


def place_cents(ent: dict, x: float) -> float | None:
    """Cents from the note where the dynamics' path would play it at a breath (None: no steady
    tension)."""
    cs = cells_at(ent, x)
    z = hd.zero_of(cs)
    return None if z is None else float(hd.guarded(cs, z, GUARD)[1])


def score(ent: dict) -> tuple[int, float]:
    at = [place_cents(ent, x) for x in XS]
    n = sum(1 for v in at if v is not None and abs(v) <= PLACE_C)
    return n, float(np.mean([FAR_C if v is None else min(abs(v), FAR_C) for v in at]))


def home_of(m: int) -> str | None:
    e = tuba.CHART.get(m)
    return None if e is None else key_of(e[0])


def ranked(ents: list[dict], home: str | None) -> list[tuple[tuple[int, float], dict]]:
    rest, out = [(score(e), e) for e in ents], []
    while rest:
        top = max(s[0] for s, _e in rest)
        near = min(s[1] for s, _e in rest if s[0] == top)
        best = min(((s, e) for s, e in rest if s[0] == top and s[1] <= near + TIE_C),
                   key=lambda t: (len(t[1]["keys"]), t[0][1]))  # fmt: skip
        out.append(best)
        rest = [t for t in rest if t[1] is not best[1]]
    kept = [t for t in out if home is not None and key_of(t[1]["keys"]) == home]
    if kept and kept[0][0][0] == out[0][0][0] and kept[0][0][1] <= out[0][0][1] + KEEP_C:
        out = kept + [t for t in out if t is not kept[0]]
    return out


def step_pick(write: bool = True) -> dict:
    res = json.loads(played_file().read_text(encoding="utf-8"))
    notes, moved = {}, 0
    for m in NOTES:
        ents = list(res["notes"].get(str(m), {}).values())
        if not ents:
            continue
        home = home_of(m)
        order = ranked(ents, home)
        (n, off), best = order[0]
        moved += home is not None and key_of(best["keys"]) != home
        notes[str(m)] = {"name": tuba.name_of(m),
                         **{k: best[k] for k in ("keys", "partial", "resonance_hz", "cents")},
                         "played": {"breaths": n, "of": len(XS), "off_c": round(off, 1),
                                    "places_c": [None if (v := place_cents(best, x)) is None
                                                 else round(v, 1) for x in XS]},
                         "chart": home}  # fmt: skip
        txt = ", ".join(
            f"{key_of(e['keys'])} r{e['partial']} ({e['cents']:+.0f}): {s[0]}/{len(XS)} ["
            + " ".join("." if (v := place_cents(e, x)) is None else f"{v:+.0f}" for x in XS)
            + "]"
            for s, e in sorted(((score(e), e) for e in ents), key=lambda t: t[1]["cents"])
        )
        mark = "" if home is None or key_of(best["keys"]) == home else f" (chart {home})"
        print(f"  {tuba.name_of(m):4s} -> {key_of(best['keys']):4s} {n}/{len(XS)} {off:4.0f} c"
              f"{mark} | {txt}")  # fmt: skip
    full = sum(1 for v in notes.values() if v["played"]["breaths"] == len(XS))
    print(f"{full} of {len(notes)} notes have a place at every breath; {moved} notes move from "
          "tuba.CHART's fingering")  # fmt: skip
    if write:
        save(CHART, {"about": "The tuba's fingerings chosen by playing (scripts/brass/"
                     "tuba_chart.py pick): keys 1-4, the compensating loops going with 4 "
                     "(tutti/brass/tuba_horn.py).", "slide_m": res["slide_m"],
                     "notes": notes})  # fmt: skip
        print(f"-> {CHART}")
    return notes


def step_slide() -> None:
    """The main slide's pull read off the trials (see the module's docstring)."""
    res = json.loads(played_file().read_text(encoding="utf-8"))
    chart = json.loads(CHART.read_text(encoding="utf-8"))["notes"]
    rows = []
    for m_s, v in chart.items():
        if v["partial"] not in TUNE_ON:
            continue
        m = int(m_s)
        ent = res["notes"][m_s][key_of(v["keys"])]
        # the breath at the players' mf: their sound power (fable_tuba_lip.lp_db) on the rows
        # nearest pitch, interpolated over the log of the breath
        target = fl.lp_db(m, "mf")
        places, lws = [], []
        for x in XS:
            cs = cells_at(ent, x)
            z = hd.zero_of(cs)
            if z is None:
                places.append(None)
                lws.append(None)
                continue
            g = hd.guarded(cs, z, GUARD)
            places.append(g[1])
            lws.append(g[2])
        pts = [(math.log(x), p, w) for x, p, w in zip(XS, places, lws, strict=True)
               if p is not None and w is not None]  # fmt: skip
        mid = None
        for (_xa, pa, la), (_xb, pb, lb) in zip(pts, pts[1:], strict=False):
            if la <= target <= lb and lb > la:
                t = (target - la) / (lb - la)
                mid = pa + t * (pb - pa)
        # the steady band's middle at the nearest breath to mf
        bands = []
        for x in XS:
            st = [ry for ry, c in cells_at(ent, x) if c["steady"] and abs(c["cents"]) < 60]
            if st:
                cs = dict(cells_at(ent, x))
                rmid = 0.5 * (min(st) + max(st))
                near = min(st, key=lambda r: abs(r - rmid))
                bands.append(cs[near]["cents"])
        rows.append((tuba.name_of(m), key_of(v["keys"]), v["partial"], mid,
                     float(np.median(bands)) if bands else None))  # fmt: skip
    for r in rows:
        print(f"  {r[0]:4s} {r[1]:4s} r{r[2]}: place at mf "
              f"{'-' if r[3] is None else f'{r[3]:+.1f}'} c, band middles "
              f"{'-' if r[4] is None else f'{r[4]:+.1f}'} c")  # fmt: skip
    mf = [r[3] for r in rows if r[3] is not None]
    mids = [r[4] for r in rows if r[4] is not None]
    print(f"mean place at mf {np.mean(mf):+.1f} c over {len(mf)} notes -> pull "
          f"{np.mean(mf) / CPM:+.1f} mm; band middles {np.mean(mids):+.1f} c -> "
          f"{np.mean(mids) / CPM:+.1f} mm (positive: pull the slide out)")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("steps", nargs="+", choices=("play", "pick", "slide", "peaks"))
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--notes", nargs="*")
    a = ap.parse_args()
    notes = tuple(tuba.midi_of(n) for n in a.notes) if a.notes else NOTES
    for step in a.steps:
        if step == "play":
            step_play(a.workers, notes)
        elif step == "pick":
            step_pick()
        elif step == "slide":
            step_slide()
        else:
            pk = peaks()
            for m in notes:
                print(tuba.name_of(m), [(key_of(c["keys"]), c["partial"], c["cents"])
                                        for c in candidates(pk, m)])  # fmt: skip


if __name__ == "__main__":
    main()
