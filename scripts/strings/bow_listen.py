"""Listening files for the cello's and the bass's starts (docs/strings/BOWING_RANGE_PLAN.md
"The cello's and the bass's hard notes"): invented phrases of notes from rest on the low strings,
each played as the player plays today and with a studied start, every file at -20 LUFS.

- ``starts``: today's start against one weighted-start rule per string and dynamic
  (``PRACTISED``, from ``bow_practice.py``'s grid): the bow set on the string at the force its
  acceleration asks, eased to the note's force once at speed (``weigh_starts``);
- ``rehearse``: today's start against a rehearsed passage: each note's start tried a few ways
  (``REHEARSE``), the string's slips read, each note keeping its best gesture.

Also the per-note screen the other listening scripts use (``note_measures``: the periods and ms
of slipping before one slip a period, the time to speak, the start's pitch against the held
pitch, the held note's level and share between the harmonics).

    uv run python scripts/strings/bow_listen.py rehearse --inst cello
    uv run python scripts/strings/bow_listen.py starts --inst bass --phrases long_p

-> reports/strings/bowing/listen/starts/<inst>_<phrase>_{today,rehearsed,weighted}.wav; the
notes' measures in reports/strings/bowing/starts/rehearsed_<inst>.json and listen_<inst>.json.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bow_practice as bp  # noqa: E402
import bow_study as bs  # noqa: E402

from tutti.core.common import FS as FS_OUT  # noqa: E402
from tutti.core.common import loudness_gain  # noqa: E402

FS = 96_000
OUT = bs.OUT / "listen"
K = bp.K


def events_of(notes: list[tuple[float, float, int, float]]):
    """(start s, length s, midi, velocity) -> the player's events."""
    from tutti.woodwind.air import Event

    ev = []
    for t, d, midi, vel in notes:
        ev += [Event(t, midi, True, vel), Event(t + d, midi, False)]
    return sorted(ev, key=lambda e: e.t_s)


def bow_starts_from_rest(ctl, min_rest_s: float = 0.04) -> list[int]:
    """The samples where the bow moves off after standing at least ``min_rest_s``."""
    moving = np.abs(ctl.bow_v_m_s) > 1e-7
    on = np.flatnonzero(moving[1:] & ~moving[:-1]) + 1
    n = int(min_rest_s * FS)
    return [int(i) for i in on if i >= n and not moving[i - n : i].any()]


def ramp_of(v: np.ndarray, i_on: int) -> tuple[float, int]:
    """(the start's acceleration over its first 20 ms, the sample where the ramp ends: the
    acceleration under 0.3 of that)."""
    step = int(0.005 * FS)
    a0 = float(v[i_on + 4 * step] / (4 * step / FS))
    j = i_on + 4 * step
    while j + step < v.size and (v[j + step] - v[j]) / (step / FS) > 0.3 * a0:
        j += step
    return a0, j


def weigh_starts(inst: str, ctl, notes, spec, ease_s: float = 0.12) -> list:
    """Starts from rest in ``ctl`` rewritten in place. ``spec``: per string, or a function of
    (string, the start's time s) giving, a start's gesture: None (the player's own), or
    (c, a_x): the weighted start, the force max(F, K F + c a Z / (f0 beta)), or
    ("fx", force x, a_x): the start's force as a factor of the note's. The force holds from
    10 ms before the bow moves until it is at speed and eases to the note's over ``ease_s``; the
    bow's acceleration is ``a_x`` times the player's. Returns each rewritten start's figures."""
    m = bs.module(inst)
    om, z = bs.open_midi(inst), m.impedances()
    v = np.abs(ctl.bow_v_m_s)
    sign = np.sign(ctl.bow_v_m_s)
    new_v = ctl.bow_v_m_s.copy()
    g = np.ones(v.size)
    done = []
    for i_on in bow_starts_from_rest(ctl):
        a0, i_sp = ramp_of(v, i_on)
        s = int(np.argmax(ctl.bow_force_n[i_on + 1]))
        f_note = float(ctl.bow_force_n[i_on + 1, s])
        t_on = i_on / FS
        sp = spec(s, t_on) if callable(spec) else spec[s]
        if f_note <= 0 or sp is None:
            continue
        midi = min(notes, key=lambda nt: abs(nt[0] - t_on))[2]
        f0 = 440.0 * 2 ** ((midi - 69) / 12)
        beta = float(ctl.bow_x_m[i_sp]) / (m.LENGTH_M * 2 ** (-(midi - om[s]) / 12))
        a_x = float(sp[-1])
        a = a_x * a0
        if sp[0] == "fx":
            fx = float(sp[1])
        else:
            fx = max(f_note, K * f_note + sp[0] * a * z[s] / (f0 * beta)) / f_note
        if a_x != 1.0:
            # the even ramp at the new acceleration, joined to the player's speed where they meet
            still = v[i_on:] <= 1e-7
            i_stop = i_on + int(np.argmax(still)) if still.any() else v.size
            n_ramp = int(math.ceil(v[i_sp] / a * FS))
            j = min(max(i_sp, i_on + n_ramp), i_stop)
            t = (np.arange(i_on, j) - i_on) / FS
            line_ = a * t
            plateau = np.where(np.arange(i_on, j) < i_sp, v[i_sp], v[i_on:j])
            new_v[i_on:j] = (sign[i_sp] or 1.0) * np.minimum(line_, plateau)
            i_sp = min(i_on + n_ramp, j)
        ne = max(int(ease_s * FS), 1)
        gi = np.ones(v.size)
        gi[max(i_on - int(0.01 * FS), 0) : i_sp] = fx
        e = np.arange(ne) / ne
        seg = fx + (1.0 - fx) * (0.5 - 0.5 * np.cos(np.pi * e))
        end = min(i_sp + ne, v.size)
        gi[i_sp:end] = seg[: end - i_sp]
        g = g * gi
        done.append({"t": round(t_on, 3), "midi": midi, "string": s, "accel": round(a, 2),
                     "force_n": round(f_note, 2), "start_n": round(fx * f_note, 2)})  # fmt: skip
    ctl.bow_v_m_s = new_v
    ctl.bow_force_n = ctl.bow_force_n * g[:, None]
    return done


def note_measures(out: dict, ctl, notes) -> list[dict]:
    """Per note of a take: the string's start (periods and ms of slips before one slip a period
    holds for 8 periods), the sound's time to 3 dB under the note's held level, the start's pitch
    (the first 150 ms after it speaks) against the held pitch, the held level and its share
    between the harmonics."""
    rows = []
    v = np.abs(ctl.bow_v_m_s)
    x = out["radiated"]
    for t, d, midi, vel in notes:
        f0 = 440.0 * 2 ** ((midi - 69) / 12)
        i0, i1 = int(t * FS), int((t + d) * FS)
        mv = np.flatnonzero(v[max(i0 - int(0.05 * FS), 0) : i1] > 1e-7)
        if mv.size == 0:
            rows.append({"t": t, "midi": midi, "kind": "no bow"})
            continue
        i_on = max(i0 - int(0.05 * FS), 0) + int(mv[0])
        s = int(np.argmax(ctl.bow_force_n[min(i_on + int(0.1 * FS), i1 - 1)]))
        hold = slice(i0 + int(0.5 * (i1 - i0)), i1 - int(0.03 * FS))
        vb = float(np.median(v[hold]))
        sg = np.sign(np.median(ctl.bow_v_m_s[hold])) or 1.0
        v_now = np.maximum(v[i_on:i1], 0.05 * vb)
        st = bs.slip_starts(out["slip"][i_on:i1, s] * sg / v_now, 1.0) + i_on
        period = FS / f0
        r = {"t": t, "midi": midi, "vel": vel, "string": s}
        if st.size < 10:
            r.update({"kind": "silent", "pre_periods": None, "pre_ms": None})
        else:
            iv = np.diff(st) / period
            ok = np.abs(iv - 1.0) < 0.1
            k_h = next((k for k in range(iv.size - 7) if ok[k : k + 8].all()), None)
            if k_h is None:
                r.update({"kind": "never", "pre_periods": None, "pre_ms": None})
            else:
                pp = float((st[k_h] - st[0]) / period)
                r.update({"kind": "clean" if pp <= 1.5 else "slips", "pre_periods": round(pp, 1),
                          "pre_ms": round(1000 * (st[k_h] - st[0]) / FS)})  # fmt: skip
        w, hop = int(0.02 * FS), int(0.002 * FS)
        idx = np.arange(i_on, i1 - w, hop)
        lv = np.array([10 * math.log10(float(np.mean(x[i : i + w] ** 2)) + 1e-30) for i in idx])
        held = float(np.median(lv[idx > hold.start]))
        up = np.flatnonzero(lv >= held - 3.0)
        r["speak_ms"] = round(1000 * (idx[up[0]] - i_on) / FS) if up.size else None
        r["over_db"] = round(float(lv.max() - held), 1)
        r["level_db"] = round(held - 20 * math.log10(bs.P_REF), 1)
        fh, ph = bs.spectrum(out["bridge_n"][hold], FS)
        g_hold = bs.comb_f0(fh, ph, f0)
        tx = bs.texture(*bs.spectrum(x[hold], FS), f0)
        r["off_pct"] = round(100 * tx["off"], 2)
        r["cents"] = round(1200 * math.log2(g_hold / f0), 1)
        if up.size:
            a = int(idx[up[0]])
            b = min(a + int(0.15 * FS), i1)
            y = signal.resample_poly(out["bridge_n"][a:b], 1, 4)
            sp = np.abs(np.fft.rfft(y * np.hanning(y.size), 16 * y.size)) ** 2
            ff = np.fft.rfftfreq(16 * y.size, 4 / FS)
            g_start = bs.comb_f0(ff, sp, g_hold, 60.0)
            r["start_cents"] = round(1200 * math.log2(g_start / g_hold), 1)
        rows.append(r)
    return rows


def write(path: Path, x96: np.ndarray) -> None:
    y = signal.resample_poly(x96, FS_OUT, FS)
    y = y * loudness_gain(y)
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(path, y.astype(np.float32), FS_OUT)


def table(name: str, rows: list[dict]) -> None:
    print(f"\n{name}")
    print("   t    note  str  vel  before (periods / ms)  speak ms  over dB  start c  level dB"
          "  off %  cents")  # fmt: skip
    for r in rows:
        if "speak_ms" not in r:
            print(f"  {r['t']:5.2f} {bs_name(r['midi']):5s} {r['kind']}")
            continue
        pre = "   -  /  - "
        if r["pre_periods"] is not None:
            pre = f"{r['pre_periods']:5.1f} / {r['pre_ms']:3d}"
        print(f"  {r['t']:5.2f} {bs_name(r['midi']):5s} {r['string']:2d}  {r['vel']:.2f}  "
              f"{r['kind']:6s} {pre}      {r['speak_ms'] or -1:5d}  {r['over_db']:6.1f}  "
              f"{r.get('start_cents', float('nan')):6.1f}  {r['level_db']:7.1f}  "
              f"{r['off_pct']:5.2f} {r['cents']:6.1f}")  # fmt: skip


def bs_name(midi: int) -> str:
    return "C C# D D# E F F# G G# A A# B".split()[midi % 12] + str(midi // 12 - 1)


# ------------------------------------------------------------------ starts
def line(pitches, length, gap, vel, t0=0.3):
    out, t = [], t0
    for p in pitches:
        out.append((round(t, 3), length, p, vel))
        t += length + gap
    return out, t


START_PHRASES = {
    # (name, pitches, note length s, rest s, velocity): notes from rest on the two low strings
    "cello": (
        ("long_mf", (36, 40, 43, 45, 38, 41, 47, 48), 0.9, 0.3, 0.5),
        ("long_p", (36, 40, 43, 45, 38, 41, 47, 48), 0.9, 0.3, 0.3),
        ("short_mf", (36, 38, 40, 41, 43, 45, 47, 48, 43, 40, 36), 0.32, 0.16, 0.5),
        ("long_f", (36, 40, 43, 45, 38, 41, 47, 48), 0.9, 0.3, 0.7),
    ),
    "bass": (
        ("long_mf", (28, 31, 33, 35, 29, 36, 38, 40), 1.0, 0.3, 0.5),
        ("long_p", (28, 31, 33, 35, 29, 36, 38, 40), 1.0, 0.3, 0.3),
        ("short_mf", (28, 30, 31, 33, 35, 36, 38, 40, 38, 33, 28), 0.4, 0.18, 0.5),
        ("long_f", (28, 31, 33, 35, 29, 36, 38, 40), 1.0, 0.3, 0.7),
    ),
}


# The starts as practised on ``bow_practice.py``'s grid (three notes a string, two seeds): per
# dynamic and string (c, the acceleration x the player's own), None the player's start as it is.
# The bass's accelerations are x its 4 m/s^2 (its light, fast start per string, ``START_STRING``,
# off on the strings that have an entry). design: the grid's best cell by the periods before one
# slip a period (reports/strings/bowing/starts/practice_<inst>.json)
PRACTISED = {
    "cello": {
        "p": ((13.0, 2.0), (13.0, 2.0), (13.0, 2.0), (13.0, 2.0)),
        "mf": ((9.0, 2.0), (9.0, 2.0), (6.0, 2.0), (6.0, 2.0)),
        "f": ((6.0, 2.0), (6.0, 1.0), (9.0, 1.0), None),
    },
    "bass": {
        "p": (None, (7.0, 0.25), (3.5, 0.5), (5.0, 0.5)),
        "mf": ((5.0, 0.5), (3.5, 1.0), (3.5, 1.0), (3.5, 1.0)),
        "f": (None, None, None, None),
    },
}


def dynamic_of(vel: float) -> str:
    return "p" if vel <= 0.35 else ("mf" if vel <= 0.6 else "f")


@contextmanager
def own_starts_only(inst: str, spec):
    """The player's start per string (the bass's ``START_STRING``) kept on the strings whose
    ``spec`` is None, off on the others (the weighted start replaces it there)."""
    prof = getattr(bs.module(inst), "PROFILE", None)
    if prof is None or prof.get("START_STRING") is None or spec is None:
        yield
        return
    saved = prof["START_STRING"]
    prof["START_STRING"] = tuple(
        own if sp is None else (1.0, 1.0) for own, sp in zip(saved, spec, strict=True)
    )
    try:
        yield
    finally:
        prof["START_STRING"] = saved


def _start_take(job: tuple) -> tuple:
    inst, phrase, variant, seed = job
    name, pitches, length, gap, vel = next(p for p in START_PHRASES[inst] if p[0] == phrase)
    notes, end = line(pitches, length, gap, vel)
    m = bs.module(inst)
    spec = None if variant == "today" else PRACTISED[inst][dynamic_of(vel)]
    with own_starts_only(inst, spec):
        ctl = m.perform(events_of(notes), end + 0.6, seed=seed, natural=True, vibrato=False)
    done = [] if spec is None else weigh_starts(inst, ctl, notes, spec)
    out = m.simulate(ctl)
    rows = note_measures(out, ctl, notes)
    path = OUT / "starts" / f"{inst}_{phrase}_{variant}.wav"
    write(path, out["radiated"])
    return path.name, rows, done


def starts(args) -> None:
    from concurrent.futures import ProcessPoolExecutor

    jobs = [
        (args.inst, p[0], v, args.seed)
        for p in START_PHRASES[args.inst]
        if not args.phrases or p[0] in args.phrases
        for v in ("today", "weighted")
        if v == "today" or any(PRACTISED[args.inst][dynamic_of(p[4])])
    ]
    res = {}
    with ProcessPoolExecutor(args.workers) as ex:
        for name, rows, done in ex.map(_start_take, jobs):
            res[name] = {"notes": rows, "starts": done}
            table(name, rows)
    path = bs.OUT / "starts" / f"listen_{args.inst}.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    old.update(res)
    path.write_text(json.dumps(old, indent=1), encoding="utf-8", newline="\n")


# ------------------------------------------------------------------ the rehearsal
# A start is sensitive (on a real cello too: Lampis et al. 2024's diagrams are speckled, a start
# within 20 periods counted as playable), so no one gesture is clean on every note. A player
# practises a passage: here each note's start is tried a few ways, the string's slips are read,
# and the note keeps the gesture whose start was shortest. The gestures: the player's own, and
# the weighted start at two forces and two accelerations (the bass: its start per string off,
# then plain, light and fast as its ``START_STRING``, and weighted). design: the candidates
REHEARSE = {
    "cello": (None, (6.0, 1.0), (10.0, 1.0), (6.0, 2.0), (10.0, 2.0)),
    "bass": (None, ("fx", 0.5, 2.0), (3.5, 0.5), (3.5, 1.0), (5.0, 1.0), (3.5, 2.0)),
}


def start_score(r: dict, length_s: float) -> float:
    """A note's start, lower the better: the ms of slipping before one slip a period (never: the
    note's length), plus the start's pitch past 10 c (2 ms a cent) and the overshoot past 3 dB
    (20 ms a dB), plus 40 ms for each 1 % between the harmonics past 1 % in the held note."""
    if "speak_ms" not in r:
        return 1e6
    pre = 1000 * length_s if r["pre_ms"] is None else r["pre_ms"]
    sc = abs(r.get("start_cents", 0.0))
    return float(pre + 2.0 * max(sc - 10.0, 0.0) + 20.0 * max(r["over_db"] - 3.0, 0.0)
                 + 40.0 * max(r["off_pct"] - 1.0, 0.0))  # fmt: skip


def _rehearse_take(job: tuple):
    inst, phrase, seed, spec_by_note, label = job
    name, pitches, length, gap, vel = next(p for p in START_PHRASES[inst] if p[0] == phrase)
    notes, end = line(pitches, length, gap, vel)
    m = bs.module(inst)
    plain = (None,) * 4 if label == "today" else ((1.0, 1.0),) * 4
    with own_starts_only(inst, plain):
        ctl = m.perform(events_of(notes), end + 0.6, seed=seed, natural=True, vibrato=False)
    if label != "today":

        def spec(s, t_on):
            k = min(range(len(notes)), key=lambda i: abs(notes[i][0] - t_on))
            return spec_by_note[k]

        weigh_starts(inst, ctl, notes, spec)
    out = m.simulate(ctl)
    rows = note_measures(out, ctl, notes)
    return label, rows, (out["radiated"] if label in ("today", "rehearsed") else None)


def rehearse(args) -> None:
    from concurrent.futures import ProcessPoolExecutor

    inst = args.inst
    cands = REHEARSE[inst]
    res = {}
    for ph in START_PHRASES[inst]:
        if args.phrases and ph[0] not in args.phrases:
            continue
        n, length = len(ph[1]), ph[2]
        jobs = [(inst, ph[0], args.seed, (None,) * n, "today")] + [
            (inst, ph[0], args.seed, (c,) * n, f"cand{k}") for k, c in enumerate(cands)
        ]
        with ProcessPoolExecutor(min(args.workers, len(jobs))) as ex:
            got = {label: (rows, x) for label, rows, x in ex.map(_rehearse_take, jobs)}
        scores = np.array(
            [[start_score(r, length) for r in got[f"cand{k}"][0]] for k in range(len(cands))]
        )
        pick = scores.argmin(axis=0)
        chosen = tuple(cands[k] for k in pick)
        label, rows, x = _rehearse_take((inst, ph[0], args.seed, chosen, "rehearsed"))
        today = got["today"][0]
        write(OUT / "starts" / f"{inst}_{ph[0]}_today.wav", got["today"][1])
        write(OUT / "starts" / f"{inst}_{ph[0]}_rehearsed.wav", x)
        table(f"{inst}_{ph[0]}_today.wav", today)
        table(f"{inst}_{ph[0]}_rehearsed.wav", rows)
        s_today = [start_score(r, length) for r in today]
        s_reh = [start_score(r, length) for r in rows]
        print("  each note's gesture:", [("own" if c is None else c) for c in chosen])
        print(f"  the start's score (ms), median / worst: today {np.median(s_today):.0f} / "
              f"{max(s_today):.0f}, rehearsed {np.median(s_reh):.0f} / {max(s_reh):.0f}; as "
              f"predicted from the tries {np.median(scores.min(axis=0)):.0f} / "
              f"{scores.min(axis=0).max():.0f}")  # fmt: skip
        res[f"{inst}_{ph[0]}"] = {
            "today": today, "rehearsed": rows, "gestures": [repr(c) for c in chosen],
            "score_today": s_today, "score_rehearsed": s_reh,
            "score_tries": scores.tolist(),
        }  # fmt: skip
    path = bs.OUT / "starts" / f"rehearsed_{inst}.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    old.update(res)
    path.write_text(json.dumps(old, indent=1), encoding="utf-8", newline="\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("study", choices=("starts", "rehearse"))
    ap.add_argument("--inst", required=True, choices=("violin", "viola", "cello", "bass"))
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--phrases", nargs="*", default=[])
    args = ap.parse_args()
    {"starts": starts, "rehearse": rehearse}[args.study](args)


if __name__ == "__main__":
    sys.exit(main())
