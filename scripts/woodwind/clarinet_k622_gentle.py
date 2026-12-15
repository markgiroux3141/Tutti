"""Mozart's K. 622 on today's clarinet without the tongue (the user, 2026-12-14: "a quick one from
the clarinet concerto played lyrically, and the slow intro to the second movement to show soft
legato. Try to connect and start the notes very gently without tonguing").

    uv run python scripts/woodwind/clarinet_k622_gentle.py probe     # the starts and the pulses
    uv run python scripts/woodwind/clarinet_k622_gentle.py render    # the takes and their screen

The scores, the tempi and the phrase arcs are ``clarinet_mozart_k622.py``'s. What changes is the
player, and only in this script (``clarinet.py`` and ``air.py`` are untouched):

- **The tongue never touches the reed.** ``ctl.tongue`` is 0 throughout.
- **A phrase** is the notes between two written rests. Inside it every note is joined to the
  next by the fingers alone, the breath carrying on (the printed slurs' breaks, the staccato dots
  and the detached notes are all played legato: the "lyrical" reading asked for).
- **A phrase starts by the breath:** the fingers are set ``FINGERS_AHEAD_S`` early, then the mouth
  pressure rises as a raised cosine over ``START_S`` to the note's own, with no overshoot. The
  note appears when the pressure passes its threshold, so the breath starts ahead of the beat by
  the time this note at this dynamic takes to reach half its level (``lead``: measured per note and
  dynamic on single notes over ``SEEDS``, the median; a player's practised start). At p that is
  0.3-0.6 s, more than a short rest holds, so a phrase takes the gentlest of ``KINDS`` whose lead
  fits the silence before it: the others rise faster and blow 10 or 20 % over the note's pressure
  for a moment.
- **A phrase ends by the breath** (``clarinet.breath_release``: Pamies-Vila et al. 2018's
  technique II, the mouth pressure falling over the note's last 0.25 s), the last note held
  ``LAST_SHARE`` of its written value.
- **A repeated note** (the same pitch twice inside a phrase: the fingers can't mark it) is one
  key held, marked by a short dip of the breath ending on the beat (``PULSE_S``, ``PULSE_TO``).
- The dynamics inside notes are the phrase arcs and hairpins as before, read with the clarinet's
  own breath law (inside ``clarinet.air_reed()``).

``START_S``, ``KINDS``, ``FINGERS_AHEAD_S``, ``LAST_SHARE``, ``PULSE_S`` and ``PULSE_TO`` are design
values (no measurement of a clarinettist's breath attack is in hand); ``probe`` shows what each
does.

Writes reports/woodwind/mozart_k622/gentle/ (dry + plate at -20 LUFS, spectrograms, ``screen.json``,
``probe.json``, ``README.md``).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import replace
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy import ndimage, signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import clarinet_human as hu  # noqa: E402
import clarinet_mozart_k622 as k  # noqa: E402

from tutti.core import common  # noqa: E402
from tutti.woodwind import air, audit, loudness, study  # noqa: E402
from tutti.woodwind import clarinet as cl  # noqa: E402
from tutti.woodwind import clarinet_player as cp  # noqa: E402
from tutti.woodwind import dynamics as dy  # noqa: E402

FS = air.FS_SIM
OUT = study.ROOT / k.NAME / "gentle"
PASSAGES = ("II_b1-8", "I_b134-140", "I_b57-64")
SWELLS = ("II_b1-8",)  # the Adagio's subtle swells on its long notes (the K. 622 script's)
SEEDS = (1, 2, 3)
SHIFT_S = 0.7  # room before the first beat for the breath's start
# design: the breath's rise at a phrase's start (a raised cosine, no overshoot)
START_S = 0.25
# design: the fingers are on their holes this long before the breath starts
FINGERS_AHEAD_S = 0.08
# design: a phrase's last note, of its written value, before the breath lets it go
LAST_SHARE = 0.92
# design: a start with less room than the gentle one's lead: a faster rise, over the note's
# pressure by a share, held and let back (the tongued attack's ``clarinet.ATTACK_OVER`` is 0.20)
QUICK_S = 0.10
OVER_HOLD_S = 0.05
OVER_FALL_S = 0.15
# the ways to start, gentlest first, as (the rise time, the overshoot); ``probe`` on seven notes at
# p: to half level 310-590 / 140-340 / 120-190 ms, the level's own overshoot 0.1-0.5 / 0.2-2.9 /
# 2.2-5.2 dB
KINDS = {"gentle": (START_S, 0.0), "soft": (QUICK_S, 0.10), "quick": (QUICK_S, 0.20)}
# design: a repeated note's mark, a dip of the mouth pressure this long, ending on the beat, down
# to this share of the note's softest breath (``probe`` measures the level's dip it makes)
PULSE_S = 0.10
PULSE_TO = 0.93
ONSET_SHARE = 0.5  # a note "has started" where its envelope passes this share of its level
LEADS = OUT / "leads.json"


# --- the reading -------------------------------------------------------------------------


def rests(key: str) -> tuple[list[tuple[float, float]], float]:
    """The written rests as (start, end) on ``k.perform``'s clock, and the passage's end."""
    ps = k.PASSAGES[key]
    t, out = 0.3, []
    for bi, bar in enumerate(ps.bars):
        s16 = 60.0 / ps.tempo[ps.first_bar + bi] / 4
        for pitch, n16, marks in bar:
            if "g" in marks:
                continue
            d = float(n16) * s16
            if pitch == "r":
                if out and abs(out[-1][1] - t) < 1e-9:
                    out[-1] = (out[-1][0], t + d)
                else:
                    out.append((t, t + d))
            t += d
    return out, t


def phrases(key: str) -> list[list[k.Played]]:
    """The passage as phrases (the notes between written rests), every note joined to the next,
    the slur starts' accents taken off, the times moved ``SHIFT_S`` later."""
    k.SWELLS = key in SWELLS
    played = k.perform(key)
    rs, end = rests(key)
    out, cur = [], []
    for i, p in enumerate(played):
        cur.append(p)
        nxt = played[i + 1] if i + 1 < len(played) else None
        rest = next(
            (r for r in rs if r[0] > p.t_s - 1e-9 and (nxt is None or r[1] <= nxt.t_s + 1e-9)),
            None,
        )
        if nxt is not None and rest is None:
            continue
        stop = rest[0] if rest is not None else end
        notes = []
        for j, q in enumerate(cur):
            last = j == len(cur) - 1
            t1 = q.t_s + LAST_SHARE * (stop - q.t_s) if last else cur[j + 1].t_s
            vel = q.vel - (0.03 if "(" in q.marks else 0.0)
            notes.append(
                replace(q, t_s=q.t_s + SHIFT_S, dur_s=t1 - q.t_s, vel=vel, slurred_in=j > 0)
            )
        out.append(notes)
        cur = []
    return out


def keys(phr: list[list[k.Played]], leads: list[float]) -> tuple[list[air.Event], list[float]]:
    """The key events (a repeated pitch is one key held; a joined note's key goes down 10 ms
    before the last comes up) and each phrase's breath start."""
    ev: list[air.Event] = []
    starts: list[float] = []
    last_off = 0.0
    for notes, lead in zip(phr, leads, strict=True):
        runs: list[list[k.Played]] = []
        for p in notes:
            if runs and runs[-1][-1].midi == p.midi:
                runs[-1].append(p)
            else:
                runs.append([p])
        a = max(notes[0].t_s - lead, last_off + 0.02 + FINGERS_AHEAD_S)
        off = last_off
        for r, run in enumerate(runs):
            on = a - FINGERS_AHEAD_S if r == 0 else run[0].t_s
            if r + 1 < len(runs):
                off = runs[r + 1][0].t_s + 0.01
            else:
                off = run[-1].t_s + run[-1].dur_s
            ev += [air.Event(on, run[0].midi, True, run[0].vel), air.Event(off, run[0].midi, False)]
        last_off = off
        starts.append(a)
    return ev, starts


def shapes(phr: list[list[k.Played]], key: str) -> list[dy.Shaped]:
    """Each note's dynamic (the arc through it, its hairpin), against the velocity its key was
    pressed with (a repeated note's is the first's)."""
    arc = dy.arc_knots([(a + SHIFT_S, b + SHIFT_S, v0, v1) for a, b, v0, v1 in k.bar_arc(key)])
    out = []
    for notes in phr:
        base, prev = 0.0, None
        for p in notes:
            s = dy.curve(p.t_s, p.t_s + p.dur_s, p.midi, p.vel, arc, p.marks)
            if prev is not None and prev.midi == p.midi:
                s = replace(s, vel=base)
            else:
                base = p.vel
            prev = p
            out.append(s)
    return out


# --- the breath --------------------------------------------------------------------------


def _rise(n: int) -> np.ndarray:
    return 0.5 - 0.5 * np.cos(np.pi * np.arange(n) / max(n, 1))


def breath_only(
    ctl: air.Controls,
    starts: list[tuple[float, float, float]],
    ends: list[float],
    pulses: list[tuple[float, float]],
) -> air.Controls:
    """``ctl`` with the tongue off the reed throughout and the mouth pressure nothing between
    phrases. ``starts``: per phrase (the breath's start, its rise time, its overshoot): the
    pressure rises to 1 + overshoot times the note's, holds OVER_HOLD_S and falls back over
    OVER_FALL_S. ``ends``: each phrase's end. ``pulses``: (the beat, the pressure the dip
    reaches, Pa), the dip PULSE_S long and ending on the beat."""
    n = ctl.mouth_pa.size
    env = np.ones(n)
    prev = 0.0
    for (a, rise_s, over), e in zip(starts, ends, strict=True):
        i0, ia = int(round(prev * FS)), min(int(round(a * FS)), n)
        nr = int(round(rise_s * FS))
        ib = min(ia + nr, n)
        env[i0:ia] = 0.0
        env[ia:ib] = ((1 + over) * _rise(nr))[: ib - ia]
        if over:
            ic = min(ib + int(round(OVER_HOLD_S * FS)), n)
            nf = int(round(OVER_FALL_S * FS))
            id_ = min(ic + nf, n)
            env[ib:ic] = 1 + over
            env[ic:id_] = (1 + over * (1 - _rise(nf)))[: id_ - ic]
        prev = e
    env[min(int(round(prev * FS)), n) :] = 0.0
    mouth = ctl.mouth_pa * env
    for t, to_pa in pulses:
        i1 = min(int(round(t * FS)), n)
        i0 = max(i1 - int(round(PULSE_S * FS)), 0)
        now = float(np.median(mouth[i0:i1]))
        dip = min(max(1 - to_pa / max(now, 1e-9), 0.0), 0.5)
        mouth[i0:i1] *= 1 - dip * np.sin(np.pi * np.arange(i1 - i0) / max(i1 - i0, 1)) ** 2
    return replace(ctl, mouth_pa=mouth, tongue=np.zeros(n))


def softest_pa(midi: int) -> float:
    """The note's softest breath on the clarinet's law (its pp, velocity 0)."""
    with cl.air_reed():
        return loudness.clarinet_players_gamma(midi, 0.0) * air.REED_CLOSING_PA


def controls(
    key: str, seed: int, wander: hu.Wander | None = None, crossing: cp.Habits | None = cp.PLAIN
):
    """The passage's controls: each phrase started the gentlest way whose lead fits the silence
    before it (else the quickest, as early as the silence allows). ``wander``: a player's
    unsteadiness (``clarinet_human.Wander``); None or degree 0: none, the take as before.
    ``crossing``: the player's habits at a slur into another register
    (``clarinet_player.crossings``; the player's own since 2026-12-14, C-018); None: the fingers
    as they were before it (the takes first heard)."""
    phr = phrases(key)
    alive = wander is not None and wander.degree > 0
    if alive:
        phr = hu.humanized(phr, wander, seed)
    g = common.rng(seed, "clarinet-human-starts")
    table = lead_table()
    leads, kinds, rises = [], [], []
    prev_end = None
    for p in phr:
        room = math.inf if prev_end is None else p[0].t_s - prev_end - 0.02 - FINGERS_AHEAD_S
        fits = [c for c in KINDS if lead_of(table, c, p[0].midi, p[0].vel) <= room]
        kind = fits[0] if fits else list(KINDS)[-1]
        lead, rise = lead_of(table, kind, p[0].midi, p[0].vel), KINDS[kind][0]
        if alive:  # the start's own draw: when the breath begins and how fast it rises
            lead = max(lead + hu.draw(g, wander.degree * wander.lead_s), 0.05)
            rise *= math.exp(hu.draw(g, wander.degree * wander.rise_log))
        kinds.append(kind)
        leads.append(lead)
        rises.append(rise)
        prev_end = p[-1].t_s + p[-1].dur_s
    ev, at = keys(phr, leads)
    ends = [p[-1].t_s + p[-1].dur_s for p in phr]
    seconds = ends[-1] + 0.6
    ctl = cl.perform(ev, seconds, seed=seed, attack=False, releases="breath")
    sh = shapes(phr, key)
    if alive:
        first = set(np.cumsum([0] + [len(p) for p in phr[:-1]]).tolist())
        sh = hu.wandered(sh, wander, seed, seconds, first)
    with cl.air_reed():
        ctl = dy.apply(ctl, sh, loudness.clarinet_players_gamma, None, air.LEGATO_BREATH_S)
    pulses = []
    for p in phr:
        for a, q in zip(p, p[1:], strict=False):
            if a.midi == q.midi:
                dip = 1 - PULSE_TO
                if alive:
                    dip *= math.exp(hu.draw(g, wander.degree * wander.pulse_log))
                pulses.append((q.t_s, (1 - dip) * softest_pa(q.midi)))
    starts = [(a, r, KINDS[kind][1]) for a, r, kind in zip(at, rises, kinds, strict=True)]
    ctl = breath_only(ctl, starts, ends, pulses)
    if crossing is not None:
        ctl = cp.crossings(ctl, ev, seconds, seed, crossing)
    return ctl, phr, at, kinds, [t for t, _ in pulses], seconds


def held_take(midi: int, vel: float, hold_s: float, seed: int, wander: hu.Wander | None = None):
    """One note started and ended by the breath, held ``hold_s`` from 0.4 s, with ``wander``:
    the engine's outputs."""
    a = 0.4
    ev = [air.Event(a - FINGERS_AHEAD_S, midi, True, vel), air.Event(a + hold_s, midi, False)]
    seconds = a + hold_s + 0.4
    ctl = cl.perform(ev, seconds, seed=seed, attack=False, releases="breath")
    sh = [dy.curve(a, a + hold_s, midi, vel)]
    if wander is not None and wander.degree > 0:
        sh = hu.wandered(sh, wander, seed, seconds, {0})
    with cl.air_reed():
        ctl = dy.apply(ctl, sh, loudness.clarinet_players_gamma, None, air.LEGATO_BREATH_S)
    ctl = breath_only(ctl, [(a, START_S, 0.0)], [a + hold_s], [])
    return cl.simulate(cl.tune(verbose=False), ctl)


# --- measures ----------------------------------------------------------------------------


def envelope(x: np.ndarray, fs: float, f_low_hz: float) -> np.ndarray:
    """The upper envelope (the bench's, ``clarinet_tonguing.envelope``)."""
    w = max(int(round(2 * fs / f_low_hz)), int(0.002 * fs))
    return ndimage.uniform_filter1d(ndimage.maximum_filter1d(np.abs(x), w), w)


def onset(env: np.ndarray, fs: float, a_s: float, b_s: float) -> dict:
    """In [a, b]: where the envelope first passes ONSET_SHARE of its level there (the median of
    the window's last third), and its rise from 10 to 90 % of that level."""
    i0, i1 = int(a_s * fs), min(int(b_s * fs), env.size)
    seg = env[i0:i1]
    top = float(np.median(seg[2 * seg.size // 3 :]))
    if top <= 0:
        return {"t_s": None}

    def first(share: float) -> float | None:
        idx = np.flatnonzero(seg >= share * top)
        return None if idx.size == 0 else a_s + idx[0] / fs

    th, t10, t90 = first(ONSET_SHARE), first(0.1), first(0.9)
    over = float(seg.max() / top)
    return {
        "t_s": th,
        "rise_ms": None if t10 is None or t90 is None else round(1e3 * (t90 - t10), 1),
        "over_db": round(20 * math.log10(max(over, 1e-9)), 1),
    }


HOLE_DB = -12.0  # a join is "a hole" where the level falls this far under the note before it


def joins(env: np.ndarray, fs: float, phr: list[list[k.Played]]) -> list[dict]:
    """Every join between two different notes of a phrase: the level's lowest point from 20 ms
    before the fingers move to 150 ms after (or the new note's end), re the old note's level over
    its last 60 ms before that, and how long it stays under HOLE_DB."""
    out = []
    for ph in phr:
        for a, q in zip(ph, ph[1:], strict=False):
            if a.midi == q.midi:
                continue
            t = q.t_s
            b0 = max(t - 0.08, a.t_s + 0.3 * a.dur_s)
            before = float(np.median(env[int(b0 * fs) : int((t - 0.02) * fs)]))
            seg = env[int((t - 0.02) * fs) : int((t + min(0.15, q.dur_s)) * fs)]
            rel = 20 * np.log10(np.maximum(seg, 1e-12) / max(before, 1e-12))
            out.append({
                "bar": q.bar, "from": a.written, "to": q.written,
                "hole_db": round(float(rel.min()), 1),
                "under_ms": round(1e3 * float(np.sum(rel < HOLE_DB)) / fs),
            })  # fmt: skip
    return out


def cents(mouthpiece: np.ndarray, midi: int, a_s: float, b_s: float) -> float | None:
    x = signal.resample_poly(mouthpiece[int(a_s * FS) : int(b_s * FS)], 1, 2)
    if x.size < 0.05 * FS / 2:
        return None
    _, f0, _ = air.yin_track(x, FS / 2, fmin=110, fmax=2700, frame_s=0.02, hop_s=0.005)
    if not np.any(np.isfinite(f0)):
        return None
    return round(1200 * math.log2(float(np.nanmedian(f0)) / air.hz(midi)), 1)


# --- the probe: a breath start and a pulse on single notes ------------------------------------


def _probe_job(job) -> dict:
    name, vel, rise_s, over, pulse_to, seed = job
    midi = cl.midi_of(name) - cl.WRITTEN_SHIFT
    geo = cl.tune(verbose=False)
    a, hold, pulse_t = 0.2, 1.8, 0.2 + 1.3
    ev = [
        air.Event(a - FINGERS_AHEAD_S, midi, True, vel),
        air.Event(a + hold, midi, False),
    ]
    seconds = a + hold + 0.4
    ctl = cl.perform(ev, seconds, seed=seed, attack=False, releases="breath")
    pulses = [(pulse_t, pulse_to * softest_pa(midi))] if pulse_to else []
    ctl = breath_only(ctl, [(a, rise_s, over)], [a + hold], pulses)
    out = cl.simulate(geo, ctl)
    y = study.to48(out["radiated"])
    env = envelope(y, common.FS, air.hz(midi))
    o = onset(env, common.FS, a, a + 1.1)
    row = {
        "note": name, "midi": midi, "vel": vel, "rise_s": rise_s, "over": over,
        "pulse_to": pulse_to, "seed": seed,
        "lead_ms": None if o["t_s"] is None else round(1e3 * (o["t_s"] - a), 1),
        "rise_ms": o["rise_ms"], "over_db": o["over_db"],
        "cents": cents(out["mouthpiece"], midi, a + 0.8, a + 1.15),
    }  # fmt: skip
    if pulse_to:
        fs = common.FS
        before = float(np.median(env[int((pulse_t - 0.4) * fs) : int((pulse_t - 0.2) * fs)]))
        low = float(env[int((pulse_t - 0.15) * fs) : int((pulse_t + 0.1) * fs)].min())
        after = float(np.median(env[int((pulse_t + 0.15) * fs) : int((pulse_t + 0.25) * fs)]))
        row["pulse_db"] = round(20 * math.log10(max(low, 1e-12) / before), 1)
        row["after_db"] = round(20 * math.log10(max(after, 1e-12) / before), 1)
        row["cents_after"] = cents(out["mouthpiece"], midi, pulse_t + 0.1, pulse_t + 0.28)
    return row


def _med(rows: list[dict], key: str) -> float | None:
    v = [r[key] for r in rows if r.get(key) is not None]
    return None if not v else round(float(np.median(v)), 1)


PROBE_NOTES = ("G3", "D4", "G4", "C5", "F5", "A5", "C6")
PROBE_STARTS = ((0.25, 0.0), (0.10, 0.0), (0.10, 0.10), (0.10, 0.20), (0.10, 0.30))
PROBE_PULSES = (0.97, 0.93, 0.89)


def probe(workers: int) -> None:
    """Breath starts (the rise time and the overshoot) and pulses (the pressure the dip reaches,
    of the note's softest) on single notes over the registers, SEEDS each."""
    jobs = [(n, v, r, o, 0.0, sd) for n in PROBE_NOTES for v in (0.12, 0.2)
            for r, o in PROBE_STARTS for sd in SEEDS]  # fmt: skip
    jobs += [(n, v, START_S, 0.0, to, sd) for n in PROBE_NOTES for v in (0.12, 0.2, 0.3)
             for to in PROBE_PULSES for sd in SEEDS]  # fmt: skip
    cl.tune()
    with Pool(workers) as p:
        rows = p.map(_probe_job, jobs)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "probe.json").write_text(json.dumps(rows, indent=1), encoding="utf-8", newline="\n")
    print(
        "breath starts (rise s + overshoot): ms to half level / rise 10-90 % ms / the level's"
        " overshoot dB, medians of the seeds; ! a seed silent or off its note"
    )
    for n in PROBE_NOTES:
        for v in (0.12, 0.2):
            cells = []
            for r, o in PROBE_STARTS:
                sel = [x for x in rows if (x["note"], x["vel"], x["rise_s"], x["over"],
                                           x["pulse_to"]) == (n, v, r, o, 0.0)]  # fmt: skip
                bad = sum(x["lead_ms"] is None or x["cents"] is None or abs(x["cents"]) > 50
                          for x in sel)  # fmt: skip
                cells.append(
                    f"{r:.2f}+{o:.1f}: {_med(sel, 'lead_ms'):.0f} / "
                    f"{_med(sel, 'rise_ms'):.0f} / {_med(sel, 'over_db')}{' !' * bad}"
                )
            print(f"  {n:3s} vel {v:.2f}   " + "   ".join(cells))
    print(
        "pulses (the dip's pressure, of the note's softest): the level's dip / the level after"
        " (dB), cents after"
    )
    for n in PROBE_NOTES:
        for v in (0.12, 0.2, 0.3):
            cells = []
            for to in PROBE_PULSES:
                sel = [x for x in rows if (x["note"], x["vel"], x["pulse_to"]) == (n, v, to)]
                cells.append(f"{to:.2f}: {_med(sel, 'pulse_db')} / {_med(sel, 'after_db')}"
                             f" ({_med(sel, 'cents_after')} c)")  # fmt: skip
            print(f"  {n:3s} vel {v:.2f}   " + "   ".join(cells))


# --- the practised starts ------------------------------------------------------------------


def _lead_job(job) -> tuple[str, int, float, float | None]:
    kind, midi, vel, seed = job
    name = cl.name_of(midi + cl.WRITTEN_SHIFT)
    r = _probe_job((name, vel, *KINDS[kind], 0.0, seed))
    ok = r["cents"] is not None and abs(r["cents"]) <= 50
    return kind, midi, vel, r["lead_ms"] if ok else None


def lead_table() -> dict[str, float]:
    return json.loads(LEADS.read_text(encoding="utf-8")) if LEADS.exists() else {}


def _lead_key(kind: str, midi: int, vel: float) -> str:
    return f"{kind}:{midi}:{round(vel, 2):.2f}"


def lead_of(table: dict[str, float], kind: str, midi: int, vel: float) -> float:
    """The practised lead (s) of a phrase starting on this note at this velocity, started this
    way; the start's own rise time where none is stored."""
    return table.get(_lead_key(kind, midi, vel), KINDS[kind][0])


def practise(workers: int) -> None:
    """Every phrase start of PASSAGES as a single note from silence, both ways, over SEEDS: the
    median time from the breath's start to half level is that start's lead."""
    notes = sorted({(p[0].midi, round(p[0].vel, 2)) for key in PASSAGES for p in phrases(key)})
    want = [(kind, m, v) for kind in KINDS for m, v in notes]
    table = lead_table()
    todo = [w for w in want if _lead_key(*w) not in table]
    if todo:
        cl.tune()
        with Pool(workers) as p:
            res = p.map(_lead_job, [(*w, s) for w in todo for s in SEEDS])
        for w in todo:
            got = [x[3] for x in res if x[:3] == w and x[3] is not None]
            if len(got) == len(SEEDS):
                table[_lead_key(*w)] = round(float(np.median(got)) / 1e3, 4)
            else:
                print(f"   {w[0]} {cl.name_of(w[1] + cl.WRITTEN_SHIFT)} vel {w[2]}: {len(got)} of "
                      f"{len(SEEDS)} starts spoke; no lead stored", flush=True)  # fmt: skip
        OUT.mkdir(parents=True, exist_ok=True)
        LEADS.write_text(json.dumps(table, indent=1), encoding="utf-8", newline="\n")
    for m, v in notes:
        print(f"   start {cl.name_of(m + cl.WRITTEN_SHIFT)} vel {v:.2f}: lead gentle "
              f"{1e3 * lead_of(table, 'gentle', m, v):.0f} ms, quick "
              f"{1e3 * lead_of(table, 'quick', m, v):.0f} ms", flush=True)  # fmt: skip


# --- the takes ----------------------------------------------------------------------------


def _gentle_job(job):
    key, seed, *rest = job
    geo = cl.tune(verbose=False)
    ctl, phr, starts, kinds, pulses, seconds = controls(key, seed, rest[0] if rest else None)
    out = cl.simulate(geo, ctl)
    played = [p for ph in phr for p in ph]
    y = study.to48(out["radiated"])
    notes = [(p.midi, p.t_s, p.t_s + p.dur_s) for p in played if p.dur_s > 0.08]
    summary = audit.summary(audit.audit(out["radiated"], FS, notes))
    rows = k.check(played, out["mouthpiece"])
    env = envelope(y, common.FS, min(air.hz(p.midi) for p in played))
    begun = []
    for ph, a, kind in zip(phr, starts, kinds, strict=True):
        p = ph[0]
        o = onset(env, common.FS, a, p.t_s + min(max(p.dur_s, 0.25), 0.6))
        begun.append({
            "bar": p.bar, "written": p.written, "vel": round(p.vel, 2), "start": kind,
            "breath_ahead_ms": round(1e3 * (p.t_s - a)),
            "late_ms": None if o["t_s"] is None else round(1e3 * (o["t_s"] - p.t_s)),
            "rise_ms": o["rise_ms"], "over_db": o["over_db"],
        })  # fmt: skip
    marked = []
    fs = common.FS
    for t in pulses:  # the level's lowest point at the mark, re the level 120-250 ms after it
        after = float(np.median(env[int((t + 0.12) * fs) : int((t + 0.25) * fs)]))
        low = float(env[int((t - PULSE_S) * fs) : int((t + 0.06) * fs)].min())
        marked.append(round(20 * math.log10(max(low, 1e-12) / max(after, 1e-12)), 1))
    return key, seed, y, rows, summary, begun, marked, joins(env, fs, phr), seconds


def _printed_job(job):
    key, seed = job
    take, _key, y, rows, seconds, summary = k._render(
        (f"{key}_as_printed", seed, key, "breath", "now", "tongue", False)
    )
    k.SWELLS = False
    played = k.perform(key)
    slurs: list[list[k.Played]] = []
    for q in played:  # the printed slurs: a note and those slurred on from it
        if q.slurred_in and slurs:
            slurs[-1].append(q)
        else:
            slurs.append([q])
    env = envelope(y, common.FS, min(air.hz(q.midi) for q in played))
    return key, seed, y, rows, summary, joins(env, common.FS, slurs), seconds


def render(workers: int) -> None:
    practise(workers)
    cl.tune()
    jobs = [(key, seed) for key in PASSAGES for seed in SEEDS]
    with Pool(workers) as p:
        res = p.map(_gentle_job, jobs)
        ref = p.map(_printed_job, [(key, 1) for key in PASSAGES])
    screen: dict = {}
    for key, seed, y, rows, summary, begun, marked, joined, seconds in res:
        bad = [r for r in rows if r["result"] != "ok"]
        screen[f"{key}_gentle_seed{seed}"] = {
            "seconds": round(seconds, 1), "notes": len(rows), "in_tune": len(rows) - len(bad),
            "not_ok": bad, "audit": summary, "starts": begun, "repeated_note_dips_db": marked,
            "joins": len(joined), "holes": [j for j in joined if j["hole_db"] < HOLE_DB],
            "join_median_db": round(float(np.median([j["hole_db"] for j in joined])), 1),
        }  # fmt: skip
        print(
            f"{key} gentle seed {seed}: {len(rows) - len(bad)} of {len(rows)} in tune; audit "
            f"{summary.get('notes_faulted')} of {summary.get('audited')} faulted",
            flush=True,
        )
        for r in bad:
            print(f"   bar {r['bar']} {r['written_a']}: {r['result']} {r.get('cents', '')}")
        for b in begun:
            print(f"   start bar {b['bar']} {b['written']} vel {b['vel']} {b['start']}: breath "
                  f"{b['breath_ahead_ms']} ms ahead, half level {b['late_ms']} ms after the beat,"
                  f" rise {b['rise_ms']} ms, over {b['over_db']} dB", flush=True)  # fmt: skip
        if marked:
            print(f"   repeated notes' dips: {marked} dB", flush=True)
        holes = [j for j in joined if j["hole_db"] < HOLE_DB]
        print(
            f"   joins: {len(joined)}, the median's lowest point "
            f"{np.median([j['hole_db'] for j in joined]):.1f} dB, holes {len(holes)}",
            flush=True,
        )
        for j in holes:
            print(f"      bar {j['bar']} {j['from']} -> {j['to']}: {j['hole_db']} dB, "
                  f"{j['under_ms']} ms under {HOLE_DB:.0f} dB", flush=True)  # fmt: skip
        if seed == SEEDS[0]:
            common.finish("gentle", f"k622_{key}_gentle", y, root=study.ROOT / k.NAME)
    for key, seed, y, rows, summary, joined, seconds in ref:
        bad = [r for r in rows if r["result"] != "ok"]
        holes = [j for j in joined if j["hole_db"] < HOLE_DB]
        screen[f"{key}_as_printed_seed{seed}"] = {
            "seconds": round(seconds, 1), "notes": len(rows), "in_tune": len(rows) - len(bad),
            "not_ok": bad, "audit": summary, "slurred_joins": len(joined), "holes": holes,
        }  # fmt: skip
        print(
            f"{key} as printed: {len(rows) - len(bad)} of {len(rows)} in tune; audit "
            f"{summary.get('notes_faulted')} of {summary.get('audited')} faulted",
            flush=True,
        )
        print(f"   slurred joins: {len(joined)}, holes {len(holes)}", flush=True)
        for j in holes:
            print(f"      bar {j['bar']} {j['from']} -> {j['to']}: {j['hole_db']} dB, "
                  f"{j['under_ms']} ms under {HOLE_DB:.0f} dB", flush=True)  # fmt: skip
        common.finish("gentle", f"k622_{key}_as_printed", y, root=study.ROOT / k.NAME)
    (OUT / "screen.json").write_text(json.dumps(screen, indent=1), encoding="utf-8", newline="\n")
    print(f"done -> {OUT}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=("probe", "practise", "render"))
    ap.add_argument("--workers", type=int, default=10)
    args = ap.parse_args()
    {"probe": probe, "practise": practise, "render": render}[args.what](args.workers)


if __name__ == "__main__":
    main()
