"""The horn's player on phrases (docs/brass/HORN_PLAN.md "The player"): lip slurs, every note at
every dynamic, listening files.

    slurs   lip slurs between the open horn's partials, up and down, soft to loud: does each
            slurred note land, and how soon (with and without the lips' reach under the note,
            and with the player's random part)
    check   every note held at pp .. ff through the player: the level against its target, the
            pitch, the steadiness
    listen  the listening set (reports/brass/horn/player/listen/)

    uv run python scripts/brass/horn_phrases.py STEP [--hand normal] [--lip NAME] [--workers 6]

-> reports/brass/horn/player/<step>_<hand>.json (another lip than the first:
<step>_<hand>_<NAME>.json; ``listen --out lips/listen`` names each take by its lips)
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

import horn_dynamics as hd  # noqa: E402
import horn_notes as hn  # noqa: E402

from tutti.brass import horn  # noqa: E402
from tutti.brass import horn_lab as lab  # noqa: E402
from tutti.brass import horn_player as hp  # noqa: E402
from tutti.brass import lip_soft as ls  # noqa: E402
from tutti.brass.brass import FS_SIM, hz  # noqa: E402
from tutti.brass.horn_player import LineNote  # noqa: E402

OUT = ROOT / "reports" / "brass" / "horn" / "player"
LISTEN = "player/listen"  # the player's listening set, under reports/brass/horn/
DYNS = ("pp", "p", "mf", "f", "ff")
LAND_C = 40.0  # a slurred note has landed once it stays within this of its pitch


def save(name: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(
        json.dumps(obj, indent=1, default=float), encoding="utf-8", newline="\n"
    )


def f0_track(y: np.ndarray, near_hz: float, t0: float, t1: float, step: float = 0.01,
             win: float = 0.03):  # fmt: skip
    """The pitch (Hz) every ``step`` from ``t0`` to ``t1``: the autocorrelation's first strong
    peak (the shortest period within 15 % of the strongest: a longer one is the same tone's
    second period) from a minor sixth under ``near_hz`` to a minor sixth over it, so a note
    hanging on a neighbouring partial is read there (nan where there is no sound)."""
    out = []
    lo, hi = int(FS_SIM / (1.6 * near_hz)), int(FS_SIM / (near_hz / 1.6))
    for t in np.arange(t0, t1, step):
        seg = y[int(t * FS_SIM) : int((t + win) * FS_SIM)]
        seg = seg - seg.mean() if seg.size else seg
        if seg.size < hi + 2 or np.sqrt(np.mean(seg**2)) < 1.0:
            out.append(float("nan"))
            continue
        sp = np.fft.rfft(seg, 2 * seg.size)
        ac = np.fft.irfft(sp * np.conj(sp))[: seg.size]
        ac = ac / np.maximum(seg.size - np.arange(seg.size), 1)  # unbiased
        seg_ac = ac[lo:hi]
        strong = np.flatnonzero(
            (seg_ac >= 0.85 * seg_ac.max())
            & (seg_ac >= np.roll(seg_ac, 1))
            & (seg_ac >= np.roll(seg_ac, -1))
        )
        k = lo + int(strong[0] if strong.size else np.argmax(seg_ac))
        a, b, c = ac[k - 1], ac[k], ac[k + 1]
        d = a - 2 * b + c
        out.append(FS_SIM / (k + (0.5 * (a - c) / d if d else 0.0)))
    return np.array(out)


def landing(y: np.ndarray, midi: int, t0: float, t1: float) -> dict:
    """A slurred note from its written onset ``t0`` to its end ``t1``: when it lands (stays
    within LAND_C of its pitch to the end, s after the onset; None: never), its pitch after."""
    step = 0.01
    tr = f0_track(y, hz(midi), t0, t1 - 0.04, step)
    c = 1200 * np.log2(tr / hz(midi))
    ok = np.isfinite(c) & (np.abs(c) < LAND_C)
    bad = np.flatnonzero(~ok)
    k = 0 if bad.size == 0 else int(bad[-1]) + 1
    track = [None if not np.isfinite(v) else round(float(v)) for v in c[::2]]
    if k >= len(c) - 5:
        far = c[np.isfinite(c)]
        return {"lands_s": None, "cents": round(float(np.median(far)), 1) if far.size else None,
                "track": track}  # fmt: skip
    return {"lands_s": round(k * step, 3), "cents": round(float(np.median(c[k:])), 1),
            "track": track}  # fmt: skip


# --- lip slurs -----------------------------------------------------------------------------

_OPEN = {2: "A#2", 3: "F3", 4: "A#3", 5: "D4", 6: "F4", 8: "A#4", 9: "C5", 10: "D5"}
SLUR_PAIRS = ((2, 3), (3, 4), (4, 5), (5, 6), (6, 8), (8, 9), (9, 10),
              (2, 4), (3, 5), (3, 6), (4, 6), (4, 8), (5, 8), (6, 10))  # fmt: skip
SLUR_VELS = {"p": 0.2, "mf": 0.5, "f": 0.75}


def slur_pairs(hand: str) -> tuple[tuple[int, int], ...]:
    """The lip slurs a hand has: the pairs whose two notes its chart plays on the open horn as
    those partials. The normal hand on the double horn plays D4 with the first two valves (the
    open horn's fifth partial is flat), so it has no lip slur to or from the fifth partial."""
    rows = hp.Follow(hand).rows

    def is_open(part: int) -> bool:
        r = rows.get(horn.midi_of(_OPEN[part]))
        return r is not None and not r["valves"] and r.get("partial") == part

    return tuple(pq for pq in SLUR_PAIRS if is_open(pq[0]) and is_open(pq[1]))


SLUR_PLAYERS = {
    "rule": (hp.PLAIN, (1,)),  # the horn's slurs, nothing random
    # the trumpet player's slurs: 60 c past every note going up, straight to the note going down
    "trumpet": (
        replace(hp.PLAIN, slur_under_cents=0.0, slur_reach=False, slur_practised=False),
        (1,),
    ),  # fmt: skip
    "player": (hp.Habits(), (1, 2)),
}


def _slur_line(lo: int, hi: int, vel: float) -> list[LineNote]:
    a, b = horn.midi_of(_OPEN[lo]), horn.midi_of(_OPEN[hi])
    seq = (a, b, a, b, a)  # up, down, up, down
    return [LineNote(m, 0.1 + 0.5 * k, 0.5, k > 0, vel) for k, m in enumerate(seq)]


def lip_check(lip: str) -> None:
    if lab.LIP_NAME != lip:  # a pool started before the lips were chosen
        raise RuntimeError(f"the worker plays the lip {lab.LIP_NAME!r}, the job asks {lip!r}")


def _slur_job(args):
    hand, who, seed, lo, hi, dyn, lip = args
    lip_check(lip)
    habits, _seeds = SLUR_PLAYERS[who]
    line = _slur_line(lo, hi, SLUR_VELS[dyn])
    sim = hp.play(line, hand, habits, seed)
    y = np.asarray(sim["mouthpiece"])
    played = hp.tp.timed(line, habits, seed)
    rows = []
    for k in range(1, len(played)):
        n = played[k]
        r = landing(y, n.midi, n.onset_s, n.onset_s + n.dur_s)
        r["dir"] = "up" if n.midi > played[k - 1].midi else "down"
        rows.append(r)
    return who, seed, lo, hi, dyn, rows


def step_slurs(hand: str, workers: int) -> None:
    lab.ready(hp.geo_of(hand), hp.rad_of(hand), workers=4)
    jobs = [(hand, who, s, lo, hi, d, lab.LIP_NAME) for who, (_h, seeds) in SLUR_PLAYERS.items()
            for s in seeds for lo, hi in slur_pairs(hand) for d in SLUR_VELS]  # fmt: skip
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_slur_job, jobs, chunksize=2))
    res = [{"who": w, "seed": s, "lo": lo, "hi": hi, "dyn": d, "notes": rows}
           for w, s, lo, hi, d, rows in got]  # fmt: skip
    save(f"slurs_{hand}{lab.lip_tag()}", res)
    show_slurs(hand)


def show_slurs(hand: str) -> None:
    res = json.loads((OUT / f"slurs_{hand}{lab.lip_tag()}.json").read_text(encoding="utf-8"))
    for who in SLUR_PLAYERS:
        print(f"== {who}: slurred notes landed / of, the median time to land (ms); the misses")
        for direction in ("up", "down"):
            for dyn in SLUR_VELS:
                rows = [(r, n) for r in res if r["who"] == who and r["dyn"] == dyn
                        for n in r["notes"] if n["dir"] == direction]  # fmt: skip
                ok = [n["lands_s"] for _r, n in rows if n["lands_s"] is not None]
                miss = [f"{_OPEN[r['lo']]}-{_OPEN[r['hi']]}/s{r['seed']} ({n['cents']})"
                        for r, n in rows if n["lands_s"] is None]  # fmt: skip
                med = f"{1e3 * float(np.median(ok)):4.0f}" if ok else "   ."
                print(f"  {direction:4s} {dyn:2s}: {len(ok):3d} / {len(rows):3d}, {med} ms; "
                      f"{miss[:10]}", flush=True)  # fmt: skip


# --- where a slur lands: the scan behind the slur rules ----------------------------------------

# cents re the note's own tension: where the lips arrive on a slur up, how far under they go on
# a slur down (one value for every pair, in place of ``horn_player.reach_cents`` / ``under_cents``)
SCAN_REACH = (-80.0, -40.0, 0.0, 20.0, 40.0, 60.0, 80.0, 100.0, 130.0, 160.0)
SCAN_UNDER = (0.0, 50.0, 100.0, 150.0, 200.0, 300.0)


def _scan_job(args):
    hand, lo, hi, dyn, reach, under, nl, lip, over = args
    lip_check(lip)
    a, b = horn.midi_of(_OPEN[lo]), horn.midi_of(_OPEN[hi])
    line = [LineNote(m, 0.1 + 0.5 * k, 0.5, k > 0, SLUR_VELS[dyn]) for k, m in enumerate((a, b, a))]
    habits = replace(hp.PLAIN, **dict(over))
    old = hp.reach_cents, hp.under_cents
    hp.reach_cents = lambda _h, _follow, _p0, _note: reach
    hp.under_cents = lambda _h, _p: under
    try:
        sim = hp.play(line, hand, habits, 1, nl=nl)
    finally:
        hp.reach_cents, hp.under_cents = old
    y = np.asarray(sim["mouthpiece"])
    played = hp.tp.timed(line, habits, 1)
    rows = [landing(y, n.midi, n.onset_s, n.onset_s + n.dur_s) for n in played[1:]]
    with hp.playing(hand) as follow:  # the two notes' own tensions (the scan's zero)
        own = [float(follow.lip_follow(m, follow.over(m, SLUR_VELS[dyn]))) * follow.row(m)["ratio"]
               for m in (b, a)]  # fmt: skip
    notes = [{"lands_s": r["lands_s"], "cents": r["cents"], "tension": round(t, 5)}
             for r, t in zip(rows, own, strict=True)]  # fmt: skip
    return lo, hi, dyn, reach, under, notes


def scan_file(hand: str, tag: str) -> Path:
    return OUT / f"slur_scan_{hand}{lab.lip_tag()}{'_' + tag if tag else ''}.json"


def step_scan(hand: str, workers: int, nl: float, pairs=None, reach=None, under=None,
              over: dict | None = None, tag: str = "") -> None:  # fmt: skip
    """Each lip slur up and back down with one arrival for every pair, over ``reach`` x
    ``under`` (``nl`` 0: the linear bore, a tenth of the time). ``over``: habits other than
    ``horn_player.PLAIN``'s (the breath's dip in a slur, the slur's time)."""
    lab.ready(hp.geo_of(hand), hp.rad_of(hand), workers=4)
    pairs = list(pairs or slur_pairs(hand))
    reach, under = list(reach or SCAN_REACH), list(under or SCAN_UNDER)
    key = tuple(sorted((over or {}).items()))
    jobs = [(hand, lo, hi, d, r, u, nl, lab.LIP_NAME, key) for lo, hi in pairs for d in SLUR_VELS
            for r in reach for u in under]  # fmt: skip
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_scan_job, jobs, chunksize=4))
    res = [{"lo": lo, "hi": hi, "dyn": d, "reach": r, "under": u, "notes": rows}
           for lo, hi, d, r, u, rows in got]  # fmt: skip
    scan_file(hand, tag).write_text(
        json.dumps({"nl": nl, "habits": over or {}, "pairs": pairs, "reach": reach,
                    "under": under, "takes": res}, indent=0, default=float),
        encoding="utf-8", newline="\n")  # fmt: skip
    show_scan(hand, tag)


def show_scan(hand: str, tag: str = "") -> None:
    """Per pair and dynamic: the arrivals at which the slur up lands (whatever the slur down
    does after it), and the depths at which the slur down lands, counted over the takes whose
    slur up landed. The tensions are the scan's own (the lips' resonance over the note)."""
    d = json.loads(scan_file(hand, tag).read_text(encoding="utf-8"))
    pairs = [tuple(p) for p in d.get("pairs", SLUR_PAIRS)]
    reach, under = d.get("reach", SCAN_REACH), d.get("under", SCAN_UNDER)
    print(f"{hand}, lips {lab.LIP_NAME}, nl {d['nl']}, habits {d.get('habits', {})}: up = the "
          "arrivals (c re the note's tension) that land; down = the depths under the lower note "
          "that land")  # fmt: skip
    for lo, hi in pairs:
        for dyn in SLUR_VELS:
            takes = [t for t in d["takes"] if (t["lo"], t["hi"], t["dyn"]) == (lo, hi, dyn)]
            up = [r for r in reach
                  if any(t["reach"] == r and t["notes"][0]["lands_s"] is not None
                         for t in takes)]  # fmt: skip
            down = []
            for u in under:
                got = [t["notes"][1]["lands_s"] is not None for t in takes
                       if t["under"] == u and t["notes"][0]["lands_s"] is not None]  # fmt: skip
                if got:
                    down.append(f"{u:.0f}:{sum(got)}/{len(got)}")
            t_hi, t_lo = takes[0]["notes"][0]["tension"], takes[0]["notes"][1]["tension"]
            print(f"  {_OPEN[lo]:>3s}-{_OPEN[hi]:<3s} {dyn:2s} (tensions {t_lo:.3f} / {t_hi:.3f}):"
                  f" up {[int(r) for r in up]} | down {' '.join(down)}", flush=True)  # fmt: skip


# --- the practised lip slurs ---------------------------------------------------------------

# What is tried on each slur (design): the share the breath dips through it (the player's 0.3,
# none, and 0.6: the Philharmonia hornist's legato joins dip a median 16 dB, 6 dB under for
# 50 ms, reports/brass/horn/lips/legato_ref.json) x where the lips arrive, cents re the note's
# own tension (going down: how far under it they go).
PRACTISE_EASE = (0.3, 0.6, 0.0)  # in the order of preference at a tie
PRACTISE_REACH = (-80.0, -40.0, 0.0, 40.0, 80.0, 120.0, 160.0, 200.0, 240.0, 280.0)
PRACTISE_UNDER = (0.0, 50.0, 100.0, 150.0, 200.0, 300.0)


def practice_file(hand: str) -> Path:
    return OUT / f"slur_practice_{hand}{lab.lip_tag()}.json"


def _practise_job(args):
    hand, lo, hi, dyn, up, ease, value, nl, lip = args
    lip_check(lip)
    a, b = horn.midi_of(_OPEN[lo]), horn.midi_of(_OPEN[hi])
    seq = (a, b) if up else (b, a)  # the first note tongued, the second slurred from it
    line = [LineNote(m, 0.1 + 0.5 * k, 0.5, k > 0, SLUR_VELS[dyn]) for k, m in enumerate(seq)]
    habits = replace(hp.PLAIN, slur_ease=ease, slur_practised=False)
    old = hp.reach_cents, hp.under_cents
    hp.reach_cents = lambda _h, _follow, _p0, _note: value
    hp.under_cents = lambda _h, _p: value
    try:
        sim = hp.play(line, hand, habits, 1, nl=nl)
    finally:
        hp.reach_cents, hp.under_cents = old
    n = hp.tp.timed(line, habits, 1)[1]
    r = landing(np.asarray(sim["mouthpiece"]), n.midi, n.onset_s, n.onset_s + n.dur_s)
    with hp.playing(hand) as follow:  # the note's own tension: the scan's zero
        own = float(follow.lip_follow(n.midi, follow.over(n.midi, n.vel))) \
            * follow.row(n.midi)["ratio"]  # fmt: skip
    return {"lo": lo, "hi": hi, "dyn": dyn, "up": up, "ease": ease, "value": value,
            "lands_s": r["lands_s"], "cents": r["cents"], "tension": round(own, 5)}  # fmt: skip


def step_practise(hand: str, workers: int, nl: float, dyns=None, pairs=None) -> None:
    """Each lip slur between open partials, up and down, at every ease x arrival (``nl`` 0: the
    linear bore). ``dyns``, ``pairs``: only these dynamics and pairs are played again (the
    others kept)."""
    lab.ready(hp.geo_of(hand), hp.rad_of(hand), workers=4)
    dyns = list(dyns or SLUR_VELS)
    pairs = [pq for pq in slur_pairs(hand) if not pairs or pq in pairs]
    try:
        kept = [t for t in json.loads(practice_file(hand).read_text(encoding="utf-8"))["takes"]
                if t["dyn"] not in dyns or (t["lo"], t["hi"]) not in pairs]  # fmt: skip
    except FileNotFoundError:
        kept = []
    jobs = [(hand, lo, hi, d, up, e, v, nl, lab.LIP_NAME) for lo, hi in pairs
            for d in dyns
            for up in (True, False) for e in PRACTISE_EASE
            for v in (PRACTISE_REACH if up else PRACTISE_UNDER)]  # fmt: skip
    print(f"{len(jobs)} slurs", flush=True)
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_practise_job, jobs, chunksize=4))
    for t in got:
        t["nl"] = nl
    practice_file(hand).write_text(json.dumps({"takes": kept + got}, indent=0, default=float),
                                   encoding="utf-8", newline="\n")  # fmt: skip
    step_practice_table(hand)


def practice_pick(takes: list[dict], values) -> dict | None:
    """Of one slur at one dynamic: the ease with the longest run of neighbouring arrivals that
    land (a tie: ``PRACTISE_EASE``'s order), and the run's middle."""
    best = None
    for rank, ease in enumerate(PRACTISE_EASE):
        ok = [any(t["ease"] == ease and t["value"] == v and t["lands_s"] is not None
                  for t in takes) for v in values]  # fmt: skip
        k = 0
        while k < len(ok):
            if not ok[k]:
                k += 1
                continue
            j = k
            while j + 1 < len(ok) and ok[j + 1]:
                j += 1
            mid = 0.5 * (values[k + (j - k) // 2] + values[k + (j - k + 1) // 2])
            cand = (j - k + 1, -rank, mid, ease, [values[k], values[j]])
            if best is None or cand[:2] > best[:2]:
                best = cand
            k = j + 1
    if best is None:
        return None
    return {"ease": best[3], "value": best[2], "lands": best[4], "run": best[0]}


def step_practice_table(hand: str) -> None:
    """The practised slurs' table from the takes -> ``horn_player.slurs_path()``: the arrival
    kept as the lips' resonance over the note's frequency, so it holds when a note's own
    tension is refitted."""
    takes = json.loads(practice_file(hand).read_text(encoding="utf-8"))["takes"]
    table: dict = {"up": {}, "down": {}}
    print(f"{hand}, lips {lab.LIP_NAME}: per slur and dynamic the ease, the arrival (c re the "
          "note's tension; down: under it), the arrivals that land with that ease")  # fmt: skip
    for lo, hi in slur_pairs(hand):
        for up in (True, False):
            key = f"{lo}-{hi}" if up else f"{hi}-{lo}"
            row = {"vels": [], "ease": [], "ratio": [], "cents": [], "lands": []}
            txt = []
            for dyn, vel in SLUR_VELS.items():
                mine = [t for t in takes
                        if (t["lo"], t["hi"], t["dyn"], t["up"]) == (lo, hi, dyn, up)]  # fmt: skip
                got = (
                    practice_pick(mine, PRACTISE_REACH if up else PRACTISE_UNDER) if mine else None
                )
                if got is None:
                    txt.append(f"{dyn}: none lands")
                    continue
                c = got["value"] if up else -got["value"]
                row["vels"].append(vel)
                row["ease"].append(got["ease"])
                row["ratio"].append(round(mine[0]["tension"] * 2 ** (c / 1200), 5))
                row["cents"].append(c)
                row["lands"].append(got["lands"])
                txt.append(f"{dyn}: ease {got['ease']:.1f} {c:+5.0f} c "
                           f"({got['lands'][0]:.0f} to {got['lands'][1]:.0f})")  # fmt: skip
            a, b = (_OPEN[lo], _OPEN[hi]) if up else (_OPEN[hi], _OPEN[lo])
            print(f"  {a:>3s} -> {b:<3s} ({key:>4s}): " + " | ".join(txt), flush=True)
            if row["vels"]:
                table["up" if up else "down"][key] = row
    path = hp.slurs_path()
    d = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"hands": {}}
    d["lip"] = lab.LIP_NAME
    d["source"] = ("design: practised (scripts/brass/horn_phrases.py practise: each lip slur "
                   "between open partials at p, mf, f, the ease and the arrival in the middle "
                   "of the longest run that lands)")  # fmt: skip
    d["hands"][hand] = table
    path.write_text(json.dumps(d, indent=1, default=float), encoding="utf-8", newline="\n")
    print(f"-> {path}")


# --- every note at every dynamic -------------------------------------------------------------


def _check_job(args):
    hand, m, dyn, lip = args
    lip_check(lip)
    line = [LineNote(m, 0.2, 1.2, False, hp.DYNAMICS[dyn])]
    sim = hp.play(line, hand, hp.PLAIN, 1, seconds=1.7)
    r = lab.measure(sim, m, 0.6, 1.3, bands=False)
    with hp.playing(hand) as f:
        want = f.level_dba(m, hp.DYNAMICS[dyn])
    return m, dyn, {"speaks": r.get("speaks"), "cents": r.get("cents"),
                    "steady": bool(ls.steady(r)), "lw": round(r["rad_db"] + hd.LW_DB, 2),
                    "want_lw": round(want, 2)}  # fmt: skip


def step_check(hand: str, workers: int) -> None:
    lab.ready(hp.geo_of(hand), hp.rad_of(hand), workers=4)
    notes = sorted(hp.Follow(hand).rows)
    with ProcessPoolExecutor(workers) as ex:
        jobs = [(hand, m, d, lab.LIP_NAME) for m in notes for d in DYNS]
        got = list(ex.map(_check_job, jobs, chunksize=2))
    res: dict = {}
    for m, d, r in got:
        res.setdefault(str(m), {})[d] = r
    save(f"check_{hand}{lab.lip_tag()}", res)
    show_check(hand)


def show_check(hand: str) -> None:
    res = json.loads((OUT / f"check_{hand}{lab.lip_tag()}.json").read_text(encoding="utf-8"))
    print(f"{hand}: per dynamic, the level re its target (median, worst), the pitch (rms, "
          "worst), notes off pitch or silent, notes unsteady")  # fmt: skip
    for d in DYNS:
        err, cents, off, uns = [], [], [], []
        for m, by in res.items():
            r = by[d]
            name = horn.name_of(int(m))
            if not r["speaks"] or r["cents"] is None or abs(r["cents"]) > 60:
                off.append(name)
                continue
            err.append(r["lw"] - r["want_lw"])
            cents.append(r["cents"])
            if not r["steady"]:
                uns.append(name)
        print(f"  {d:3s} level {np.median(err):+5.1f} dB (worst {max(err, key=abs):+5.1f}), "
              f"pitch {np.sqrt(np.mean(np.square(cents))):4.1f} c rms (worst "
              f"{max(cents, key=abs):+5.1f}); off {len(off)} of {len(res)} {off}; unsteady "
              f"{len(uns)} {uns}", flush=True)  # fmt: skip
    rng = [by["ff"]["lw"] - by["pp"]["lw"] for by in res.values()
           if by["ff"]["speaks"] and by["pp"]["speaks"]]  # fmt: skip
    lw = {d: [by[d]["lw"] for by in res.values() if by[d]["speaks"]] for d in ("pp", "mf", "ff")}
    print(f"  pp to ff: median {np.median(rng):.1f} dB ({min(rng):.1f} to {max(rng):.1f}); "
          f"sound power pp mean {np.mean(lw['pp']):.1f} dB, mf {np.mean(lw['mf']):.1f}, ff "
          f"{np.mean(lw['ff']):.1f} (loudest {max(lw['ff']):.1f}); measured players "
          f"(Weinzierl 2018): pp 85, ff 112, loudest 114")  # fmt: skip


# --- listening -------------------------------------------------------------------------------


def phrase(rows, beat_s: float, vel: float = 0.5, t0: float = 0.1, gap_s: float = 0.0):
    """(note name or None for a rest, beats, marks) rows as a line: "~" in the marks slurs the
    note from the one before; "<dB" a dynamic re the line's; the rest are the player's marks."""
    out, t = [], t0
    for name, beats, marks in rows:
        d = beats * beat_s
        if name is not None:
            words = marks.split()
            db = sum(float(w[1:]) for w in words if w.startswith("<"))
            art = " ".join(w for w in words if w != "~" and not w.startswith("<"))
            out.append(LineNote(horn.midi_of(name), t, d - gap_s, "~" in words, vel, db, art))
        t += d
    return out


_CALL = ("F3", "A#3", "D4", "F4", "D4", "A#3", "F3")
# An invented melody (concert pitch, B flat major, 66 beats a minute): slurred pairs, a leap
# up to a long note, a fall back through the partials.
_MELODY = (
    ("F3", 1, ""), ("A#3", 1, "~"), ("D4", 1.5, "~"), ("C4", 0.5, "~"),
    ("A#3", 1, ""), ("F4", 2.5, "~"), (None, 0.5, ""),
    ("D#4", 1, ""), ("D4", 1, "~"), ("C4", 1, "~"), ("G3", 1, "~"),
    ("A#3", 1.5, ""), ("C4", 0.5, "~"), ("D4", 1, "~"), ("F3", 1, "~"), ("A#3", 3, ""),
)  # fmt: skip
# An invented fanfare, loud and tongued: repeated notes, accents, a held top note.
_FANFARE = (
    ("F3", 0.5, "stacc"), ("F3", 0.25, "stacc"), ("F3", 0.25, "stacc"), ("A#3", 1, "acc"),
    ("A#3", 0.5, "stacc"), ("D4", 0.5, "stacc"), ("F4", 2, "acc"), (None, 0.5, ""),
    ("D4", 0.5, "stacc"), ("F4", 0.5, "stacc"), ("A#4", 0.5, "acc"), ("F4", 0.5, ""),
    ("D4", 0.5, ""), ("A#3", 0.5, ""), ("F3", 2, "acc"),
)  # fmt: skip


def _swell(name: str) -> list[LineNote]:
    # one note from soft to loud and back: the lips following the breath
    return [LineNote(horn.midi_of(name), 0.1, 4.0, False, 0.5, 0.0, "",
                     ((0.0, -12.0), (0.5, 11.0), (1.0, -12.0)))]  # fmt: skip


def _terraced(name: str) -> list[LineNote]:
    m = horn.midi_of(name)
    return [LineNote(m, 0.1 + 1.5 * k, 1.3, False, hp.DYNAMICS[d]) for k, d in
            enumerate(("pp", "p", "mf", "f", "ff"))]  # fmt: skip


_SOFT_TOP = ("F4", "G4", "A4", "A#4", "C5", "A#4", "G4", "F4")
_FIFTH = ("A#3", "B3", "C4", "C#4", "D4", "D#4", "D4", "C#4", "C4", "B3", "A#3")
_LOW = ("A#2", "A2", "G#2", "G2", "F#2", "F2", "G2", "A#2")
_TOP = ("A#4", "C5", "D5", "D#5", "E5", "F5", "D#5", "D5", "A#4")
_UNDER = ("E2", "D#2", "D2", "C#2", "C2", "B1", "C2", "D2", "E2")
# The join of the low register's embouchure with the rest (HORN_PLAN.md "The low register's
# embouchure": wide to B2, a step a semitone over C3 to D sharp 3, the lip's own from E3):
# every semitone across it, a scale through it, lip slurs across it on the open horn's two
# sides, and an invented low line (a fourth horn's: long notes, a leap, a slurred fall).
_JOIN = ("G#2", "A2", "A#2", "B2", "C3", "C#3", "D3", "D#3", "E3", "F3", "F#3", "G3")
_JOIN_SCALE = ("F2", "G2", "A2", "A#2", "C3", "D3", "D#3", "F3", "G3", "A3", "A#3")
_JOIN_ARP = ("A#2", "F3", "A#3", "F3", "A#2", "F2", "C3", "F3", "C3", "F2")
_LOW_LINE = (
    ("F3", 1, ""), ("C3", 1, "~"), ("A#2", 2, "~"), ("F2", 1.5, ""), ("G2", 0.5, "~"),
    ("A2", 1, "~"), ("A#2", 1, "~"), ("C3", 2, ""), ("D3", 1, "~"), ("D#3", 1, "~"),
    ("F3", 1.5, "~"), ("D3", 0.5, "~"), ("A#2", 1, ""), ("C3", 1, "~"), ("F2", 3, ""),
)  # fmt: skip


def _there_and_back(names) -> tuple:
    return (*names, *reversed(names[:-1]))


PHRASES = {
    # the first set's slurred call (two of its seven notes did not land there)
    "slur_call": hp.line_of(hn.slurred(_CALL, 0.55)),
    "call": phrase([(n, 1, "") for n in _CALL], 0.5, gap_s=0.05),
    "melody": phrase(_MELODY, 60 / 66),
    "fanfare": phrase(_FANFARE, 60 / 96, vel=0.8),
    "swell_f3": _swell("F3"),
    "swell_f4": _swell("F4"),
    "terraced_a3": _terraced("A#3"),
    "terraced_f4": _terraced("F4"),
    # the soft upper-middle register, where the first lips' notes alternate between periods
    # (HORN_PLAN.md "The horn's lips"): long notes at p, tongued, and the same line slurred
    "soft_top": phrase([(n, 1, "") for n in _SOFT_TOP], 0.9, vel=hp.DYNAMICS["p"], gap_s=0.06),
    "soft_top_slur": phrase(
        [(n, 1, "~" if k else "") for k, n in enumerate(_SOFT_TOP)], 0.8, vel=hp.DYNAMICS["p"]
    ),  # fmt: skip
    # the notes the F side is for with the normal hand (HORN_PLAN.md "The normal hand on the
    # double horn"): the B flat side's fifth resonance's notes (B3 to D4, flat there), its
    # lowest notes loud (flat at ff), its top (sharp)
    "fifth_line": phrase([(n, 1, "") for n in _FIFTH], 0.7, gap_s=0.05),
    "low_loud": phrase([(n, 1, "") for n in _LOW], 0.8, vel=hp.DYNAMICS["ff"], gap_s=0.08),
    "top_line": phrase([(n, 1, "") for n in _TOP], 0.7, vel=hp.DYNAMICS["f"], gap_s=0.06),
    # the notes under E2 (the F side's second resonance; HORN_PLAN.md "The notes under E2"):
    # long notes down to B1 and back, tongued at mf, p and f, and slurred
    "under_e2": phrase([(n, 1, "") for n in _UNDER], 1.0, gap_s=0.1),
    "under_e2_soft": phrase([(n, 1, "") for n in _UNDER], 1.0, vel=hp.DYNAMICS["p"], gap_s=0.1),
    "under_e2_loud": phrase([(n, 1, "") for n in _UNDER], 1.0, vel=hp.DYNAMICS["f"], gap_s=0.1),
    "under_e2_slur": phrase([(n, 1, "~" if k else "") for k, n in enumerate(_UNDER)], 1.0),
    # the low register's join (above)
    "join_steps": phrase([(n, 1, "") for n in _there_and_back(_JOIN)], 0.6, gap_s=0.06),
    "join_steps_soft": phrase(
        [(n, 1, "") for n in _there_and_back(_JOIN)], 0.6, vel=hp.DYNAMICS["p"], gap_s=0.06
    ),  # fmt: skip
    "join_steps_loud": phrase(
        [(n, 1, "") for n in _there_and_back(_JOIN)], 0.6, vel=hp.DYNAMICS["f"], gap_s=0.06
    ),  # fmt: skip
    "join_steps_slur": phrase(
        [(n, 1, "~" if k else "") for k, n in enumerate(_there_and_back(_JOIN))], 0.6
    ),
    "join_scale": phrase([(n, 1, "") for n in _there_and_back(_JOIN_SCALE)], 0.5, gap_s=0.05),
    "join_scale_slur": phrase(
        [(n, 1, "~" if k else "") for k, n in enumerate(_there_and_back(_JOIN_SCALE))], 0.5
    ),
    "join_arp_slur": phrase(
        [(n, 1, "~" if k not in (0, 5) else "") for k, n in enumerate(_JOIN_ARP)], 0.7
    ),  # fmt: skip
    "low_line": phrase(_LOW_LINE, 60 / 60),
}
# The players a phrase is rendered with: the horn's player, and the same with nothing random
# (every note made the same way).
PLAYERS = {"player": hp.Habits(), "even": hp.PLAIN}
# The bells a hand can be heard through beside its own: the stopped hand with a leak that
# loses sound (horn_leak.py; the playing tables are the stopped hand's).
BELLS = {"leak": ("stopped", replace(lab.HAND_STOPPED, gap_m=0.5e-3))}


SHORT_MARKS = {"stacc", "stmo", "marc", "nonleg", "acc", "sfz", "fp"}


def screen(sim: dict, line: list[LineNote]) -> list[dict]:
    """Each note's pitch and steadiness over its middle (the screen before the ear)."""
    rows = []
    for n in line:
        if n.dur_s < 0.2:
            continue
        # a short or marked note is read over its first 0.1 s of sound (it stops, or its
        # level moves, inside the longer window: the fanfare's notes were flagged for that)
        short = n.dur_s < 0.45 or bool(set(n.art.split()) & SHORT_MARKS)
        t0, t1 = ((n.onset_s + 0.05, n.onset_s + 0.15) if short
                  else (n.onset_s + 0.35 * n.dur_s, n.onset_s + 0.9 * n.dur_s))  # fmt: skip
        r = lab.measure(sim, n.midi, t0, t1, bands=False)
        rows.append({"note": horn.name_of(n.midi), "t": round(n.onset_s, 2), "short": short,
                     "speaks": r.get("speaks"), "cents": r.get("cents"),
                     "cyc_sd_db": r.get("cyc_sd_db"), "alt_db": r.get("alt_db")})  # fmt: skip
    return rows


def _listen_job(args):
    hand, name, who, seed, bell, lip, out = args
    lip_check(lip)
    line = PHRASES[name]
    habits = PLAYERS[who]
    rad = None
    if bell:
        rad = lab.rad_for(hp.geo_of(hand), BELLS[bell][1])
    sim = hp.play(line, hand, habits, seed, rad=rad)
    take = f"{name}_hand_{hand}_{who}" + (f"_{bell}" if bell else "")
    # a set that compares lips has each take named by its lips; so has any take that isn't
    # the first lips' (the player's first set, player/listen/, is theirs and has no lip in
    # its names: a take with the horn's own lips must not be written over it)
    if out != LISTEN or lab.lip_tag(lip):
        take += f"_lips_{lip}"
    info = hn.write(take, sim["radiated"], out=OUT.parent / out)
    info["notes"] = screen(sim, hp.tp.timed(line, habits, seed))
    return info


def step_listen(hands, phrases, players, bells, seed: int, workers: int,
                out: str = "player/listen") -> None:  # fmt: skip
    """``out``: the set's folder under reports/brass/horn/ (its screen beside it, <out>.json)."""
    jobs = []
    lip = lab.LIP_NAME
    for hand in hands:
        lab.ready(hp.geo_of(hand), hp.rad_of(hand), workers=4)
        jobs += [(hand, p, w, seed, "", lip, out) for p in phrases for w in players]
    for bell in bells:
        hand, h = BELLS[bell]
        lab.ready(hp.geo_of(hand), lab.rad_for(hp.geo_of(hand), h), workers=3)
        jobs += [(hand, p, w, seed, bell, lip, out) for p in phrases for w in players]
    with ProcessPoolExecutor(min(workers, len(jobs))) as ex:
        infos = list(ex.map(_listen_job, jobs))
    for info in infos:
        bad = [r for r in info["notes"] if not r["speaks"] or abs(r["cents"]) > 40
               or (r["cyc_sd_db"] > 0.5 and not r.get("short")) or r["alt_db"] > 0.5]  # fmt: skip
        print(f"{info['take']}: {info['seconds']} s, {len(info['notes'])} notes, "
              f"{len(bad)} flagged {bad}", flush=True)  # fmt: skip
    screen_file = OUT.parent / f"{out}.json"
    try:
        old = json.loads(screen_file.read_text(encoding="utf-8"))
    except FileNotFoundError:
        old = []
    new = {i["take"] for i in infos}
    screen_file.write_text(
        json.dumps([i for i in old if i["take"] not in new] + infos, indent=1, default=float),
        encoding="utf-8", newline="\n",
    )  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("step", choices=("slurs", "scan", "practise", "table", "check", "listen",
                                     "show", "show_scan"))  # fmt: skip
    ap.add_argument("--nl", type=float, default=0.0, help="scan: 1 for the steepened bore")
    ap.add_argument("--pairs", default="", help="scan, practise: partial pairs, as 5-6,8-9")
    ap.add_argument("--reach", default="", help="scan: the arrivals, cents")
    ap.add_argument("--under", default="", help="scan: the depths, cents")
    ap.add_argument("--habit", action="append", default=[], help="scan: name=value")
    ap.add_argument("--tag", default="", help="scan: the file's tag")
    ap.add_argument("--dyns", default="", help="practise: only these dynamics, as p,mf")
    ap.add_argument("--hand", default="normal")
    ap.add_argument("--hands", default="normal")
    ap.add_argument("--phrases", default=",".join(PHRASES))
    ap.add_argument("--players", default="player")
    ap.add_argument("--bells", default="")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--lip", choices=sorted(lab.LIPS), help="the lips (horn_lab.LIPS)")
    ap.add_argument("--out", default=LISTEN, help="listen: the set's folder in reports/brass/horn")
    a = ap.parse_args()
    lab.use_lip(a.lip)  # before any pool: the workers read it at import
    if a.step == "slurs":
        step_slurs(a.hand, a.workers)
    elif a.step == "scan":
        step_scan(
            a.hand, a.workers, a.nl,
            [tuple(int(v) for v in p.split("-")) for p in a.pairs.split(",") if p],
            [float(v) for v in a.reach.split(",") if v],
            [float(v) for v in a.under.split(",") if v],
            {h.split("=")[0]: float(h.split("=")[1]) for h in a.habit}, a.tag,
        )  # fmt: skip
    elif a.step == "practise":
        step_practise(
            a.hand, a.workers, a.nl, [d for d in a.dyns.split(",") if d],
            [tuple(int(v) for v in p.split("-")) for p in a.pairs.split(",") if p],
        )  # fmt: skip
    elif a.step == "table":
        step_practice_table(a.hand)
    elif a.step == "show_scan":
        show_scan(a.hand, a.tag)
    elif a.step == "check":
        step_check(a.hand, a.workers)
    elif a.step == "show":
        show_slurs(a.hand)
        show_check(a.hand)
    else:
        step_listen(a.hands.split(","), a.phrases.split(","), a.players.split(","),
                    [b for b in a.bells.split(",") if b], a.seed, a.workers, a.out)  # fmt: skip


if __name__ == "__main__":
    main()
