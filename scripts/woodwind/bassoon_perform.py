"""The bassoon played with moving fingers (docs/woodwind/BASSOON_TUNING_HANDOFF.md T6): a list of
notes and times turned into per-sample hole areas, breath, tongue and embouchure, played on the
deep reed with the chimneys following the covers (``bassoon_reed.simulate(chimneys=True)``,
chimney_cells).

The fingers and keys (``air.py``'s kinetics, imported, not edited: Almeida, Chow, Smith & Wolfe
2009, key motions ~10 ms, fingers in one transition tens of ms apart, intermediate fingerings
heard):

- each control (a key, or a finger) moves when its state differs between two fingerings: pressing
  speeds into the hole (``air.FINGER_CLOSE_S``), releasing speeds away (``FINGER_OPEN_S``), each
  control late by its own bias (drawn once, ``FINGER_BIAS_S``) and a jitter per move
  (``FINGER_JITTER_S``, ``FINGER_SPEED_SPREAD``); seeded per take (``rng(seed, ...)``);
- a finger's hole: the curtain under it (2 pi b h, h up to ``air.FINGER_UP_M``) plus the share it
  leaves uncovered while it rests (a half hole: bassoon.hole_fractions's shares); between two
  covers it rolls (the share moves, the finger stays down, over FINGER_OPEN_S);
- a key's pad: the curtain under it, lifted ``clarinet.PAD_LIFT_B`` x b, at least
  ``PAD_LIFT_MIN_M`` (provisional: the clarinet's, model knowledge);
- every hole lands softly (``fingers.soft_landing``, the clarinet's seal, 0.5 ms);
- the whisper key's release from A3 up is a key move like any other (the first register's lock:
  W held down, as ``hole_fractions``).

The breath and the embouchure (each note's from T4's table, else the note's ff reference's):
slurred notes move the breath and the lips over ``air.LEGATO_BREATH_S`` (30 ms, a raised cosine as
air.perform's breath; provisional); the lips through ``ShellReed.set_lip_press`` (the reed is built
once, for the first note's lip force: another note's force is the press that gives it, calibrated
on the build). A tongued note: the tongue stops the reed ``TONGUE_GAP_S`` before it, the fingers
move in the gap, the tongue lets go at the note (``double_reed``'s tongue times).

    uv run python scripts/woodwind/bassoon_perform.py check      # T6's tests in miniature
"""

from __future__ import annotations

import math
import os
import sys
from dataclasses import dataclass
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import numpy as np  # noqa: E402

from tutti.core.common import rng  # noqa: E402
from tutti.woodwind import air  # noqa: E402
from tutti.woodwind import bassoon as bn  # noqa: E402

FINGERS = ("L1", "L2", "L3", "R1", "R2", "R3")
TONGUE_GAP_S = 0.06  # a tongued note's stop before the next (provisional: model knowledge)
EMB_EVERY = 48  # the lips' levers updated every this many samples (the practising player's)
PRESS_N_M_EST = 2200.0  # a press's lip force per m, to rank the notes' firmness (press_per_newton
# measured 2127-2239 N/m on D3 / E3's builds)


def pad_lift_m(b: float) -> float:
    from tutti.woodwind import clarinet as cl

    return max(cl.PAD_LIFT_B * b, cl.PAD_LIFT_MIN_M)


def control_state(note: str, spec: dict | None = None) -> dict[str, float]:
    """Each key's press (0 / 1) and each finger's cover (0 up .. 1 down; a half hole's share) in
    the note's fingering (the spec's alternate if it names one)."""
    import bassoon_tune as bt

    keys = bt.keys_of(spec)
    fing = ((spec or {}).get("fingerings") or {}).get(note) or bn.fingering(note)
    pressed, cover = bn._pressed(fing)
    for f, v in (((spec or {}).get("covers") or {}).get(note) or {}).items():  # T3's tuned covers
        if f in cover and 0 < cover[f] < 1:
            cover[f] = float(v)
    if note in bn.CHART and not (spec or {}).get("no_lock"):
        pressed |= {"W"}
    st = {k: (1.0 if k in pressed else 0.0) for k, (s, _) in keys.items() if s != "F"}
    for f in FINGERS:
        st[f] = float(cover.get(f, 0.0))
    return st


@dataclass
class Note:
    note: str
    t_s: float  # when the fingers start for it (the first: when the breath starts)
    tongued: bool = False


def finger_tracks(notes: list[Note], n: int, spec: dict | None, seed: int, ideal: bool = False):
    """Per control a track: keys' press, fingers' cover share s and height h (m)."""
    first = control_state(notes[0].note, spec)
    keys_t = {k: air._Track(n, v) for k, v in first.items() if k not in FINGERS}
    s_t = {f: air._Track(n, first[f]) for f in FINGERS}
    h_t = {f: air._Track(n, 0.0 if first[f] > 0 else air.FINGER_UP_M) for f in FINGERS}
    g = rng(seed, "bassoon fingers")
    names = list(first)
    bias = dict(zip(names, g.uniform(0.0, air.FINGER_BIAS_S, len(names)), strict=True))
    state = dict(first)
    for nt in notes[1:]:
        new = control_state(nt.note, spec)
        t = nt.t_s - (TONGUE_GAP_S * 0.5 if nt.tongued else 0.0)
        for k in names:
            a, b = state[k], new[k]
            if a == b:
                continue
            press = b > a
            if ideal:
                delay, dur = 0.0, 3e-4
            else:
                delay = max(0.0, bias[k] + air.FINGER_JITTER_S * g.standard_normal())
                base = air.FINGER_CLOSE_S if press else air.FINGER_OPEN_S
                dur = base * max(0.3, 1 + air.FINGER_SPEED_SPREAD * g.standard_normal())
            t0 = t + delay
            if k not in FINGERS:
                keys_t[k].ramp(t0, dur, b, "press" if press else "release")
            elif a > 0 and b > 0:  # a roll: the finger stays down, the covered share moves
                s_t[k].ramp(t0, air.FINGER_OPEN_S if ideal is False else dur, b, "cos")
            elif b == 0:  # lifted off, the share it covered goes with it
                h_t[k].ramp(t0, dur, air.FINGER_UP_M, "release")
            else:  # put down from the air: the share it will cover, then the landing
                i0 = int(round(t0 * air.FS_SIM))
                s_t[k].a[i0:] = b
                h_t[k].ramp(t0, dur, 0.0, "press")
        state = new
    return keys_t, s_t, h_t


def hole_areas(body, notes: list[Note], n: int, spec: dict | None = None, seed: int = 1,
               ideal: bool = False, soft: bool = True) -> np.ndarray:  # fmt: skip
    """(n, holes): each hole's open area from the moving controls (max over a hole's controls)."""
    import bassoon_tune as bt

    from tutti.woodwind import fingers as fg

    keys_t, s_t, h_t = finger_tracks(notes, n, spec, seed, ideal)
    area = np.zeros((n, len(body.holes)))
    for name, (standing, xs) in bt.keys_of(spec).items():
        for x in xs:
            i = bn.hole_index(x)
            b = body.holes[i].b_m
            full = math.pi * b**2
            if standing == "F":
                a = np.minimum(full, (1 - s_t[name].a) * math.pi * b**2
                               + 2 * math.pi * b * h_t[name].a)  # fmt: skip
            else:
                v = keys_t[name].a
                h = pad_lift_m(b) * (1 - v if standing == "O" else v)
                a = np.minimum(full, 2 * math.pi * b * h)
            area[:, i] = np.maximum(area[:, i], a)
    return fg.soft_landing(area) if soft else area


class EmbTrack:
    """The deep reed with its lips moving (installed as bassoon_shell_play._DEEP's reed): per sample
    the presses (m) and the bodies' k, c, applied every EMB_EVERY samples."""

    def __init__(self, reed, press_lo, press_up, k_b, c_b):
        self.reed = reed
        self.tr = (press_lo, press_up, k_b, c_b)
        self.i = 0
        self.last = None  # the first note's levers applied at the first step (the build's note
        # may be another: the phrase's firmest)

    def __getattr__(self, name):
        return getattr(self.reed, name)

    def reset(self) -> None:
        self.reed.reset()

    def step(self, dp_pa: float, tongue: float = 0.0):
        i = self.i
        if i % EMB_EVERY == 0:
            j = min(i, self.tr[0].size - 1)
            cur = tuple(float(x[j]) for x in self.tr)
            if cur != self.last:
                if self.last is None or cur[2:] != self.last[2:]:
                    self.reed.set_lip_body(k_b=cur[2], c_b=cur[3])
                self.reed.set_lip_press(np.array(cur[:2]))
                self.last = cur
        self.i = i + 1
        return self.reed.step(dp_pa, tongue)


def press_per_newton(sr, settle_s: float = 0.03) -> float:
    """The build's lip force per press (N/m): each lip's force at rest (dp 0) after settling,
    pressed by 0 and by 100 um."""
    fs = []
    for p in (0.0, 100e-6):
        sr.reset()
        sr.set_lip_press(np.array([p, p]))
        for _ in range(int(settle_s / sr.dt)):
            sr.step(0.0, 0.0)
        fs.append(float(np.mean(sr.lip_force_n())))
    sr.reset()
    sr.set_lip_press(np.array([0.0, 0.0]))
    return (fs[1] - fs[0]) / 100e-6


def emb_of(note: str, table: dict | None):
    import bassoon_tuning as tu

    e = (table or {}).get(note)
    if e is None:
        return tu.default_emb(note)
    return tu.Emb(**e) if isinstance(e, dict) else e


def phrase_ref(notes: list[str], embs: dict | None) -> str:
    """The note whose lips the phrase's reed is built for: the firmest (its lip force plus its
    press at PRESS_N_M_EST), so every other note eases off it."""
    import bassoon_b3 as b3

    def firm(n):
        e = emb_of(n, embs)
        return b3.lip_force_n(b3.midi(n), e.lips, "paired") + PRESS_N_M_EST * e.press_lo_um * 1e-6

    return max(notes, key=firm)


def calibrate(note: str, ref: str, spec: dict | None, embs: dict | None, plays: int = 4,
              target_c: float = 0.0) -> dict:  # fmt: skip
    """The note's press on the reed built for ``ref``'s lips (the phrase's one reed), found by
    playing it there: a secant toward ``target_c`` from the force-as-press estimate (a built-in lip
    force and a press don't trade one for one: D3 on E3's build at the estimate sat 42 c flat).
    The player's own practice of a phrase; returns the best whole play's press and cents."""
    from dataclasses import asdict, replace

    import bassoon_b3 as b3
    import bassoon_tuning as tu

    e_x, e_r = emb_of(note, embs), emb_of(ref, embs)
    if note == ref:
        return {"press_um": e_x.press_lo_um, "cents": None, "plays": 0}
    pm = b3.breath_pa(b3.midi(note), "ff") if e_x.pm_pa is None else e_x.pm_pa
    d_lip = (b3.lip_force_n(b3.midi(note), e_x.lips, "paired")
             - b3.lip_force_n(b3.midi(ref), e_r.lips, "paired"))  # fmt: skip
    p = e_x.press_lo_um + d_lip / PRESS_N_M_EST * 1e6
    pts, rows = [], []
    for _ in range(plays):
        e = replace(e_x, lips=e_r.lips, pm_pa=pm, press_lo_um=p, press_up_um=p)
        r = tu.job((note, asdict(e), spec, True, f"cal {ref} {p:+.0f}", None, ref))
        rows.append({"press_um": p, "cents": r["cents"], "whole": r["whole"]})
        if r["whole"] and r["cents"] is not None:
            pts.append((p, r["cents"] - target_c))
            if abs(r["cents"] - target_c) <= 5:
                break
        if len(pts) >= 2:
            (p1, c1), (p2, c2) = sorted(pts, key=lambda q: abs(q[1]))[:2]
            s = (c2 - c1) / (p2 - p1) if abs(p2 - p1) > 1 and abs(c2 - c1) > 1 else 0.1
            p = p1 - c1 / max(s, 0.02)
        elif pts:
            p = pts[0][0] - pts[0][1] / 0.1
        else:  # lost: ease off toward the build
            p = 0.5 * p
        p = float(np.clip(p, -1200.0, 500.0))
    best = min(pts, key=lambda q: abs(q[1])) if pts else (rows[0]["press_um"], None)
    cents = None if best[1] is None else best[1] + target_c
    return {"press_um": best[0], "cents": cents, "target_c": target_c, "plays": len(rows),
            "tried": rows}  # fmt: skip


def _cal_job(args: tuple) -> tuple[str, dict]:
    ref, note, spec, embs, target, plays = args
    return f"{ref}|{note}", calibrate(note, ref, spec, embs, plays, target)


def calibrate_many(phrases: list[list[str]], spec: dict | None, embs: dict | None, n_jobs: int,
                   cache: Path, targets: dict[str, float] | None = None,
                   plays: int = 4) -> dict:  # fmt: skip
    """Every phrase's notes calibrated on its reed (``calibrate``, in parallel), cached in
    ``cache`` by 'ref|note' (cleared when the spec, the table or the targets change)."""
    import json
    from concurrent.futures import ProcessPoolExecutor

    import bassoon_practice_live as pl
    import bassoon_shell_play as sp

    # the reed's substeps too: presses found on the crackling reed (1) don't carry over
    sub = int(pl.SEAM.get("dt_sub", sp.DT_SUB))
    key = json.dumps({"spec": spec, "embs": embs, "targets": targets, "dt_sub": sub},
                     sort_keys=True, default=str)  # fmt: skip
    have = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
    if have.get("_key") != key:
        have = {"_key": key}
    pairs = sorted({(phrase_ref(ns, embs), n) for ns in phrases for n in ns})
    need = [(r, n, spec, embs, (targets or {}).get(n, 0.0), plays) for r, n in pairs
            if f"{r}|{n}" not in have]  # fmt: skip
    if need:
        with ProcessPoolExecutor(n_jobs) as ex:
            for k, v in ex.map(_cal_job, need):
                have[k] = v
                print(f"cal {k}: press {v['press_um']:+.0f} um -> {v['cents']} c "
                      f"[{v['plays']} plays]", flush=True)  # fmt: skip
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(have, indent=1), encoding="utf-8", newline="\n")
    return have


def presses_for(notes: list[str], embs: dict | None, cal: dict) -> dict[str, float]:
    ref = phrase_ref(notes, embs)
    return {n: cal[f"{ref}|{n}"]["press_um"] for n in notes}


def perform(notes: list[Note], dur_s: float, body=None, spec: dict | None = None,
            embs: dict | None = None, seed: int = 1, chimneys: bool = True,
            ideal: bool = False, ramp_s: float | None = None,
            presses: dict[str, float] | None = None) -> dict:  # fmt: skip
    """The phrase on the chosen instrument: the first note tongued (b3.attack), then each note
    slurred or tongued. ``embs``: {note: Emb or its dict} (T4's), else the ff reference's.
    ``presses``: {note: um} each note's press on the phrase's reed (``calibrate``), in place of
    the force-as-press estimate."""
    import bassoon_b3 as b3
    import bassoon_tuning as tu

    from tutti.woodwind import double_reed as dr

    fs = air.FS_SIM
    n = int(dur_s * fs)
    body = body or tu.body_of(spec)
    if body is None:
        from tutti.woodwind.bassoon_design import main_bassoon

        body = main_bassoon()
    area = hole_areas(body, notes, n, spec, seed, ideal)
    # the reed is built for the phrase's firmest lips (each note's lip force plus its press, at
    # PRESS_N_M_EST), so every other note eases off it: a press past ~+500 um saturates the lips and
    # kills the note (T1's trim range; D3 -> E3 died at +591 um, E3 -> D3 at -572 um played)
    ref = phrase_ref([nt.note for nt in notes], embs)
    e_ref = emb_of(ref, embs)
    e0 = emb_of(notes[0].note, embs)
    sr, lip0 = tu.build_reed(ref, e_ref)
    k_press = press_per_newton(sr)
    ramp = air.LEGATO_BREATH_S if ramp_s is None else ramp_s
    t = np.arange(n) / fs
    # each note's breath and lips as step targets, ramped
    pm_t = air._Track(n, 0.0)
    lo_t = air._Track(n, 0.0)
    up_t = air._Track(n, 0.0)
    k_t = air._Track(n, sr._kb if e0.k_lip_n_m is None else e0.k_lip_n_m)
    c_t = air._Track(n, 2 * sr._cu if e0.c_lip_ns_m is None else e0.c_lip_ns_m)
    tongue = np.zeros(n)
    mouth = np.zeros(n)
    rows = []
    for q, nt in enumerate(notes):
        e = emb_of(nt.note, embs)
        m = b3.midi(nt.note)
        pm = b3.breath_pa(m, "ff") if e.pm_pa is None else e.pm_pa
        lip_n = b3.lip_force_n(m, e.lips, "paired")
        if presses and nt.note in presses:  # calibrated on this reed
            plo = pup = presses[nt.note] * 1e-6
        else:
            extra = (lip_n - lip0) / k_press  # the force of this note's lips, as a press
            plo, pup = (e.press_lo_um * 1e-6 + extra, e.press_up_um * 1e-6 + extra)
        kb = sr._kb if e.k_lip_n_m is None else e.k_lip_n_m
        cb = 2 * sr._cu if e.c_lip_ns_m is None else e.c_lip_ns_m
        rows.append({"note": nt.note, "t_s": nt.t_s, "pm_pa": pm, "press_m": [plo, pup],
                     "lip_n": lip_n})  # fmt: skip
        if q == 0:
            mouth_a, tongue_a = b3.attack(t - nt.t_s, pm, "tongued")
            i0 = int(nt.t_s * fs)
            mouth[i0:] = mouth_a[: n - i0]
            tongue[:i0] = 1.0
            tongue[i0:] = tongue_a[: n - i0]
            pm_t.a[:] = pm
            for tr, v in ((lo_t, plo), (up_t, pup), (k_t, kb), (c_t, cb)):
                tr.a[:] = v
            continue
        ts = nt.t_s - (TONGUE_GAP_S if nt.tongued else 0.0)
        pm_t.ramp(ts, ramp, pm)
        for tr, v in ((lo_t, plo), (up_t, pup), (k_t, kb), (c_t, cb)):
            tr.ramp(ts, ramp, v)
        if nt.tongued:  # the tongue on the reed in the gap, off at the note
            on = int(ts * fs)
            off = int(nt.t_s * fs)
            mv = int(dr.TONGUE_MOVE_S * fs)
            tongue[on : on + mv] = np.maximum(tongue[on : on + mv], np.linspace(0, 1, mv))
            tongue[on + mv : off] = 1.0
            tongue[off : off + mv] = np.linspace(1, 0, mv)
    # the first note's attack (its overshoot), then the breath track from the first change on
    if len(notes) > 1:
        i1 = int((notes[1].t_s - (TONGUE_GAP_S if notes[1].tongued else 0.0)) * fs)
        mouth[i1:] = pm_t.a[i1:]

    def hook(reed):
        return EmbTrack(reed, lo_t.a, up_t.a, k_t.a, c_t.a)

    one = len(notes) == 1  # a single note: play_tuned's own path (bit for bit with the trim)
    r = tu.play_tuned(notes[0].note if one else ref, body, e0 if one else e_ref,
                      chimneys=chimneys, area=area, mouth=(mouth, tongue),
                      reed_hook=None if one else hook)  # fmt: skip
    r["reed_built_for"] = notes[0].note if one else ref
    r["notes"] = rows
    r["area"] = area[:: b3.DEC].astype(np.float32)
    r["k_press_n_m"] = k_press
    return r


if __name__ == "__main__":
    print(__doc__)
