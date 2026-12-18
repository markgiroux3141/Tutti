"""The candidate: the tuba's player with a lip slur up played as a release and a restart
(docs/fable/TUBA_SLURS_FABLE.md). A wrapper around ``tuba_player``: nothing of the player, the
lip or the engine is edited, and with ``Release.which`` "none" the controls are
``tuba_player.controls``' to the sample.

**The gesture** (``Release``; found by ``fable_tuba_slur.py release | soft`` and
``fable_tuba_push.py``): on a slur up the lips do not glide to the new note's tension. They
tighten ``release_c`` cents over the *old* note's own tension within ``lip_s`` (where no
partial near the old note has a growing mode any more: the lips stop feeding it, the opening
shrinks to a third and the breath through it damps the tube's ring), stay ``dwell_s``, and
relax to the new note's own tension over ``settle_s``, the breath going to the new note's with
a ``push`` over it when soft. The old partial is let go, and the new note starts as a note
starts from rest. The candidate (``RELEASE``) plays it on every slur up, by the lips or the
valves, and behind the tongue on tongued notes up inside a line to mf.

What this stands on (the write-up's section 2): measured upward lip slurs on horns are a
collapse of the lips' opening for 5-15 cycles and a restart, 80-100 ms between the steady
notes, with a dip in the sound (Logie et al., DAGA 2009; Logie, Chick, Stevenson & Campbell,
CFA 2010: "the aperture decreases significantly before settling"). The sizes are design:
optimized on this model, none a measurement.

    screen   ``tuba_phrases.py slurs``' screen (26 pairs a b a, 8 lines slurred and tongued, at
             p, mf, f) through this player -> screen_release.json, beside T7's counts
    listen   the listening set: today's player against this one (-20 LUFS)
    pairs    two-note lip slurs up and down at pp, p, mf, f, as played (steepened): landing,
             dip -> pairs_release.json

    .venv/Scripts/python.exe scripts/brass/fable_tuba_release.py STEP [--workers 10] [--nl 1]

-> reports/brass/tuba2/fable_slurs/
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

from tutti.brass import brass, tuba  # noqa: E402
from tutti.brass import horn_player as hp  # noqa: E402
from tutti.brass import tuba_horn as th  # noqa: E402
from tutti.brass import tuba_player as tp  # noqa: E402
from tutti.brass.brass import FS_SIM  # noqa: E402
from tutti.brass.trumpet_player import LineNote  # noqa: E402

OUT = ROOT / "reports" / "brass" / "tuba2" / "fable_slurs"
VELS = {"pp": 0.0, "p": 0.2, "mf": 0.5, "f": 0.75, "ff": 1.0}
LAND_C = 40.0


@dataclass(frozen=True)
class Release:
    """The release's sizes, each a value or (velocities, values) read at the note's velocity."""

    # "lip": slurs up on one tube; "up": every slur up; "all": tongued notes up inside a line
    # too (the lips over the old note behind the tongue's stop, relaxing as it opens; the
    # breath is the tongue's own); "none": the player's
    which: str = "lip"
    release_c: float | tuple = 1100.0  # the lips over the old note's own tension, cents
    lip_s: float = 0.02  # ... reached within
    dwell_s: float | tuple = 0.035  # ... held
    settle_s: float | tuple = 0.05  # ... to the new note's own tension over
    push: float | tuple = 0.3  # the breath over the note's own as the lips settle
    push_s: float = 0.06  # ... eased back over
    min_room: float = 1.3  # the note must last this x the gesture, or the player's own slur
    # a tongued note's own sizes (None: the slur's) and the loudest velocity that gets it
    tongue_release_c: float | None = None
    tongue_dwell_s: float | None = None
    tongue_max_vel: float = 1.0

    def at(self, name: str, vel: float) -> float:
        v = getattr(self, name)
        if isinstance(v, tuple):
            return float(np.interp(vel, v[0], v[1]))
        return float(v)


# The sizes by dynamic (velocity: pp 0, p 0.2, mf 0.5): ``fable_tuba_slur.py release | soft``
# found the lips' part; the breath's push is the least that lands the seven lip slurs as played
# (reports/brass/tuba2/fable_slurs/push.txt: at mf and f none is needed, at p 0.3, at pp 0.6;
# more lands sooner and leaves an accent of 5-10 dB on the new note).
BY_DYNAMIC = (0.0, 0.2, 0.5)
RELEASE = Release(dwell_s=(BY_DYNAMIC, (0.05, 0.05, 0.035)),
                  settle_s=(BY_DYNAMIC, (0.08, 0.08, 0.05)),
                  push=(BY_DYNAMIC, (0.6, 0.3, 0.0)))  # fmt: skip
# The candidate: every slur up, and tongued notes up inside a line to mf (louder, a tongued
# note lands by itself and the release sends it a partial high: the linear screen).
LIP_SLURS = RELEASE
RELEASE = replace(LIP_SLURS, which="all", tongue_max_vel=0.6)
PLAYERS = {
    "today": Release(which="none"),
    "release": RELEASE,
    "release_lip": LIP_SLURS,  # lip slurs only
    "release_slurs": replace(LIP_SLURS, which="up"),  # every slur up, no tongued note
    "release_tongued_f": replace(LIP_SLURS, which="all"),  # tongued notes at f too
    "tongued_no_dwell": replace(RELEASE, tongue_dwell_s=0.0),
    "tongued_700": replace(RELEASE, tongue_release_c=700.0, tongue_max_vel=1.0),
    "flat": Release(),
}  # one size at every dynamic (the first screen's)
NONE = PLAYERS["today"]


def _ramp(t: np.ndarray, a: float, b: float) -> np.ndarray:
    x = np.clip((t - a) / max(b - a, 1e-9), 0.0, 1.0)
    return 0.5 - 0.5 * np.cos(np.pi * x)


SHORT = ("stacc", "stmo", "marc", "nonleg")


def released(line: list[LineNote], h: tp.Habits, seed: int, rel: Release) -> dict[int, tuple]:
    """{note index: (kind, the lips' rise's start s, the dwell's start s, the player's own
    lips settled by s)} of the notes that get the release: "slur", slurred (or soft-tongued) up
    from a sounding note (on one tube for "lip"), and for "all" also "tongue", tongued up
    inside a line (no rest before it, the note before not cut short)."""
    if rel.which == "none":
        return {}
    out = {}
    with tuba.engine(), tp.playing() as follow:
        played = tp.tp.timed(line, h, seed)
        hs = tp.tp._note_habits(h, played, seed)
        gl = hp.glides(played, h, hs)
        for k, g in enumerate(gl):
            if k == 0:
                continue
            note, last = played[k], played[k - 1]
            if note.midi <= last.midi or "tr" in note.art.split():
                continue
            length = rel.lip_s + rel.at("dwell_s", note.vel) + rel.at("settle_s", note.vel)
            if note.dur_s < rel.min_room * length:
                continue
            if g is not None and g[2] == "slur":
                same = list(follow.row(last.midi)["keys"]) == list(follow.row(note.midi)["keys"])
                if rel.which == "lip" and not same:
                    continue
                t0 = float(g[0])
                out[k] = ("slur", t0, t0 + rel.lip_s, float(g[0] + g[1] + h.slur_settle_s))
            elif g is None and rel.which == "all":
                gap = note.onset_s - (last.onset_s + last.dur_s)
                if gap > tp.tp.REST_S or set(last.art.split()) & set(SHORT):
                    continue
                if note.vel > rel.tongue_max_vel:
                    continue
                t_on = note.onset_s - h.lead_s
                out[k] = ("tongue", t_on - h.breath_on_s - rel.lip_s, t_on,
                          t_on + hs[k].settle_s)  # fmt: skip
    return out


def controls(line: list[LineNote], seconds: float | None = None,
             habits: tp.Habits | None = None, seed: int = 1,
             rel: Release = RELEASE) -> brass.Controls:  # fmt: skip
    """``tuba_player.controls`` with the release on the notes ``released`` names: their lips'
    track through the slur replaced by the gesture, the breath's ease at the slur taken out
    (``slur_ease`` 0 as the note's own value) and the push put in."""
    # the player before the release was adopted into it (2026-12-17): this wrapper adds it
    h = replace(habits or tp.Habits(), release=None)
    seconds = tp.tp.seconds_of(line) if seconds is None else seconds
    marks = released(line, h, seed, rel)
    if not marks:
        return tp.controls(line, seconds, h, seed)
    line2 = [
        replace(n, own=(*(o for o in n.own if o[0] != "slur_ease"), ("slur_ease", 0.0)))
        if k in marks and marks[k][0] == "slur" else n for k, n in enumerate(line)
    ]  # fmt: skip
    ctl = tp.controls(line2, seconds, h, seed)
    t = np.arange(ctl.lip_hz.size) / FS_SIM
    lips = ctl.lip_hz.copy()
    breath = ctl.mouth_pa.copy()
    for k, (kind, t0, t_dwell, t_own) in marks.items():
        vel = line[k].vel
        ta = t0 + rel.lip_s
        dwell = rel.at("dwell_s", vel)
        cents = rel.at("release_c", vel)
        if kind == "tongue":
            dwell = dwell if rel.tongue_dwell_s is None else rel.tongue_dwell_s
            cents = cents if rel.tongue_release_c is None else rel.tongue_release_c
        tb = t_dwell + dwell
        tc = tb + rel.at("settle_s", vel)
        la = float(ctl.lip_hz[max(int(t0 * FS_SIM) - 1, 0)])
        lb = float(ctl.lip_hz[min(int(max(t_own, tc) * FS_SIM) + 1, lips.size - 1)])
        up = la * 2 ** (cents / 1200)
        s1, s2 = _ramp(t, t0, ta), _ramp(t, tb, tc)
        g = la * (up / la) ** s1 * (lb / up) ** s2
        sel = (t >= t0) & (t < max(tc, t_own))
        lips[sel] = g[sel]
        if kind != "slur":
            continue  # a tongued note's breath is the tongue's
        # the breath: the old note's until the lips relax, the new note's as they do, the push
        pa = float(breath[max(int(t0 * FS_SIM) - 1, 0)])
        pb = float(breath[min(int(tc * FS_SIM), breath.size - 1)])
        in_gesture = (t >= t0) & (t < tc)
        breath[in_gesture] = (pa + (pb - pa) * s2)[in_gesture]
        push = rel.at("push", vel)
        if push:
            breath *= 1.0 + push * s2 * (1.0 - _ramp(t, tc, tc + rel.push_s))
    ctl.lip_hz = lips
    ctl.mouth_pa = breath
    return ctl


def play(line: list[LineNote], habits: tp.Habits | None = None, seed: int = 1,
         seconds: float | None = None, nl: float = 1.0,
         rel: Release = RELEASE) -> dict:  # fmt: skip
    """The line played (``tuba_player.play`` with the release)."""
    ctl = controls(line, seconds, habits, seed, rel)
    t, horn, rad = tp.played()
    return th.simulate(t, ctl, nl=nl, radiation=rad, horn=horn)


# --- the screen ----------------------------------------------------------------------------------


def _screen_job(args):
    import tuba_phrases as ph

    names, dyn, slurred, step, nl, which = args
    rel = PLAYERS[which]
    line = [LineNote(tuba.midi_of(n), 0.1 + step * k, step - (0.0 if slurred else 0.06),
                     slurred and k > 0, ph.VELS[dyn]) for k, n in enumerate(names)]  # fmt: skip
    if slurred:
        line = [LineNote(n.midi, n.onset_s, step, n.slurred, n.vel) for n in line]
    sim = play(line, tp.PLAIN, 1, nl=nl, rel=rel)
    y = np.asarray(sim["mouthpiece"])
    played = tp.tp.timed(line, tp.PLAIN, 1)
    rows = [ph.landing(y, x.midi, x.onset_s, x.onset_s + x.dur_s) for x in played[1:]]
    return {"notes": list(names), "dyn": dyn, "slurred": slurred, "step_s": step, "nl": nl,
            "player": which, "lands_s": [r["lands_s"] for r in rows],
            "cents": [r["cents"] for r in rows]}  # fmt: skip


def counts(got: list[dict]) -> None:
    kinds = (("pairs a b a, slurred", lambda r: r["step_s"] == 0.6),
             ("lines, slurred", lambda r: r["step_s"] == 0.5 and r["slurred"]),
             ("lines, tongued", lambda r: r["step_s"] == 0.5 and not r["slurred"]))  # fmt: skip
    for name, sel in kinds:
        mine = [r for r in got if sel(r)]
        if not mine:
            continue
        n = sum(len(r["cents"]) for r in mine)
        ok = sum(1 for r in mine for c in r["cents"] if c is not None and abs(c) < LAND_C)
        ls = [x for r in mine for x, c in zip(r["lands_s"], r["cents"], strict=True)
              if x is not None and c is not None and abs(c) < LAND_C]  # fmt: skip
        print(
            f"== {name}: {ok} of {n} notes within {LAND_C:.0f} c; landing median "
            f"{np.median(ls):.2f} s, 90th percentile {np.percentile(ls, 90):.2f} s",
            flush=True,
        )
        for r in mine:
            if any(c is None or abs(c) >= LAND_C for c in r["cents"]):
                print(f"   {'-'.join(r['notes']):40s} {r['dyn']:2s} "
                      f"{[None if c is None else round(c) for c in r['cents']]} {r['lands_s']}",
                      flush=True)  # fmt: skip


def step_screen(workers: int, nl: float, which: str, only: str = "") -> None:
    import tuba_phrases as ph

    have = set(tp.Follow().rows)
    pairs = [p for p in ph.PAIRS if all(tuba.midi_of(n) in have for n in p)]
    lines = [n for n in ph.LINES if all(tuba.midi_of(x) in have for x in n)]
    jobs = [((a, b, a), d, True, 0.6, nl, which) for a, b in pairs for d in ph.VELS]
    jobs += [(n, d, s, 0.5, nl, which) for s in (True, False) for n in lines for d in ph.VELS]
    if only == "tongued":
        jobs = [j for j in jobs if not j[2]]
    print(f"{len(jobs)} takes (nl {nl}, the player: {which})", flush=True)
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_screen_job, jobs, chunksize=1))
    OUT.mkdir(parents=True, exist_ok=True)
    name = f"screen_{which}" + ("" if nl else "_linear") + (f"_{only}" if only else "")
    (OUT / f"{name}.json").write_text(json.dumps(got, indent=1, default=float), encoding="utf-8",
                                      newline="\n")  # fmt: skip
    counts(got)


# --- two-note slurs as played --------------------------------------------------------------------

PAIRS = (("D3", "F3"), ("A#3", "C4"), ("A#2", "D3"), ("F3", "A#3"), ("C4", "D4"),
         ("A#1", "F2"), ("F2", "A#2"))  # fmt: skip
NOTE_S = 0.7


def _pair_job(args):
    import fable_tuba_slur as fs
    import tuba_phrases as ph

    a, b, dyn, up, nl, which = args
    rel = PLAYERS[which]
    seq = (a, b) if up else (b, a)
    line = [LineNote(tuba.midi_of(n), 0.1 + NOTE_S * k, NOTE_S, k > 0, VELS[dyn])
            for k, n in enumerate(seq)]  # fmt: skip
    sim = play(line, tp.PLAIN, 1, nl=nl, rel=rel)
    t0 = 0.1 + NOTE_S
    r = ph.landing(np.asarray(sim["mouthpiece"]), line[1].midi, t0, t0 + NOTE_S)
    env = fs.envelope_db(np.asarray(sim["radiated"]), t0 - 0.25, t0 + NOTE_S - 0.05)
    before, after = float(np.median(env[:20])), float(np.median(env[-30:]))
    k = 50 + int(round((r["lands_s"] or 0.0) / 0.005))  # the envelope's 5 ms steps
    return {"from": seq[0], "to": seq[1], "dyn": dyn, "up": up, "nl": nl, "player": which,
            "lands_s": r["lands_s"], "cents": r["cents"],
            "dip_db": round(min(before, after) - float(env[30:110].min()), 1),
            "step_db": round(after - before, 1),
            "over_db": round(float(env[k : k + 40].max()) - after, 1)}  # fmt: skip


def step_pairs(workers: int, nl: float) -> None:
    jobs = [(a, b, d, up, nl, w) for w in ("today", "release") for a, b in PAIRS
            for d in ("pp", "p", "mf", "f") for up in (True, False)]  # fmt: skip
    print(f"{len(jobs)} takes (nl {nl})", flush=True)
    with ProcessPoolExecutor(workers) as ex:
        got = list(ex.map(_pair_job, jobs, chunksize=1))
    OUT.mkdir(parents=True, exist_ok=True)
    name = "pairs_release" + ("" if nl else "_linear")
    (OUT / f"{name}.json").write_text(json.dumps(got, indent=1, default=float), encoding="utf-8",
                                      newline="\n")  # fmt: skip
    print("slur        dyn   today: lands s (c), dip dB, over dB    release: the same")
    key = lambda r: (r["from"], r["to"], r["dyn"], r["up"])  # noqa: E731
    new = {key(r): r for r in got if r["player"] == "release"}
    for r in got:
        if r["player"] != "today":
            continue
        n = new[key(r)]
        print(f"{r['from']:>3s} -> {r['to']:<3s}  {r['dyn']:2s}   {r['lands_s']!s:>5} "
              f"({r['cents']!s:>6}) {r['dip_db']:5.1f} {r['over_db']:5.1f}        "
              f"{n['lands_s']!s:>5} ({n['cents']!s:>6}) {n['dip_db']:5.1f} {n['over_db']:5.1f}",
              flush=True)  # fmt: skip


# --- the listening set -------------------------------------------------------------------------


def _beats(names, beat_s: float, vel: float) -> list[LineNote]:
    return [LineNote(tuba.midi_of(n), 0.1 + beat_s * k, beat_s, k > 0, vel)
            for k, n in enumerate(names)]  # fmt: skip


LISTEN = {
    # the handoff's two, at p and mf
    "d3_f3_d3": (("D3", "F3", "D3", "F3", "D3"), 0.7),
    "bb2_d3_f3_bb3": (("A#2", "D3", "F3", "A#3", "F3", "D3", "A#2"), 0.6),
    # the other pair that never landed, and the open horn's call
    "bb3_c4_bb3": (("A#3", "C4", "A#3", "C4", "A#3"), 0.7),
    "call": (("A#1", "F2", "A#2", "D3", "F3", "A#3", "F3", "D3", "A#2", "F2", "A#1"), 0.5),
    # slurs by the valves: the scale whose C3 and D3 hung under the note
    "scale": (("F2", "G2", "A2", "A#2", "C3", "D3", "D#3", "F3"), 0.5),
}


def _listen_job(args):
    import horn_notes as hn
    import tuba_phrases as ph

    name, dyn, which = args
    names, beat = LISTEN[name]
    line = _beats(names, beat, VELS[dyn])
    rel = PLAYERS[which]
    sim = play(line, tp.PLAIN, 1, rel=rel)
    info = hn.write(f"{name}_{dyn}_{which}", tp.heard(sim, "power"), out=OUT / "listen")
    y = np.asarray(sim["mouthpiece"])
    rows = [ph.landing(y, n.midi, n.onset_s, n.onset_s + n.dur_s) for n in line[1:]]
    info["notes"] = [tuba.name_of(n.midi) for n in line[1:]]
    info["lands_s"] = [r["lands_s"] for r in rows]
    info["cents"] = [r["cents"] for r in rows]
    return info


def step_listen(workers: int) -> None:
    jobs = [(n, d, w) for n in LISTEN for d in ("p", "mf") for w in ("today", "release")]
    with ProcessPoolExecutor(min(workers, len(jobs))) as ex:
        infos = list(ex.map(_listen_job, jobs, chunksize=1))
    for i in infos:
        print(f"{i['take']}: lands {i['lands_s']} cents {i['cents']}", flush=True)
    (OUT / "listen" / "listen.json").write_text(json.dumps(infos, indent=1, default=float),
                                                encoding="utf-8", newline="\n")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("step", choices=("screen", "listen", "pairs"))
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--nl", type=float, default=1.0)
    ap.add_argument("--player", default="release", choices=sorted(PLAYERS))
    ap.add_argument("--only", default="", choices=("", "tongued"))
    a = ap.parse_args()
    if a.step == "screen":
        step_screen(a.workers, a.nl, a.player, a.only)
    elif a.step == "pairs":
        step_pairs(a.workers, a.nl)
    else:
        step_listen(a.workers)


if __name__ == "__main__":
    main()
