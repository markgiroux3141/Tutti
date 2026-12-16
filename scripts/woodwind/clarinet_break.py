# ruff: noqa: E501  (the tables' prints)
"""The clarinet's break: why a slur into another register opens a hole, and what closes it
(docs/woodwind/CLARINET_DEEP_REED_PLAN.md, C-013 on).

Today's clarinet joins notes inside a register with a 2 dB dip, but a slur across the break (or
between the clarion's two vents) falls 14-31 dB for 30-105 ms (C-005). The shell reed had the same
hole (C-012), so it is the tube's or the player's. Here:

- ``players``: what recorded clarinettists do. URMP's clarinet parts (separate tracks, annotated
  notes): every joined pair of notes, the level's lowest point at the join, by where the pair sits
  (inside a register, across the break).
- ``run``: our slurs, two notes each, over the pairs below, three dynamics and five seeds, played
  by variants of the player: the fingers as they are, all at once, the register key ahead of or
  behind the fingers, the breath pushed through the join. Nothing in the instrument changes.
  A second round orders the fingers by rule (``RULES``); a third plays the slurs through the
  player itself (``PLAYER``: ``tutti/woodwind/clarinet_player.py``'s habits).
- ``table``: the counts.
- ``listen``: invented slurred phrases across the break, today's fingers and the rule's
  (reports/woodwind/clarinet/break/listen/, -20 LUFS), screened over five seeds.
- ``k622``: K. 622's takes (without the tongue, and as printed) with and without the rule: the
  notes in tune, the audit, the joins' holes.

    uv run python scripts/woodwind/clarinet_break.py players
    uv run python scripts/woodwind/clarinet_break.py run [--jobs 10] [--variants today ideal ...]
    uv run python scripts/woodwind/clarinet_break.py table

Writes reports/woodwind/clarinet/break/ (players.json, rows.json).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import clarinet_k622_gentle as g  # noqa: E402

from tutti.core import common  # noqa: E402
from tutti.core.common import rng  # noqa: E402
from tutti.woodwind import air, fingers, study  # noqa: E402
from tutti.woodwind import clarinet as cl  # noqa: E402
from tutti.woodwind import clarinet_player as cp  # noqa: E402

FS = air.FS_SIM
OUT = ROOT / "reports/woodwind/clarinet/break"
SAMPLES = ROOT / "real instrument samples"
BREAK = cl.midi_of("B4")  # written: the clarion starts here
UPPER = cl.midi_of("G5")  # written: the upper vent's notes start here

# written pairs, slurred from the first to the second
PAIRS = {
    "up across the break": (("G4", "B4"), ("G4", "C5"), ("A4", "C5"), ("A#4", "B4"), ("G4", "F5"), ("F4", "C5"), ("E3", "B4")),
    "down across the break": (("C5", "G4"), ("B4", "A4"), ("F5", "G4"), ("C5", "E4")),
    "between the clarion's vents": (("C6", "D5"), ("A5", "C5"), ("D5", "A5"), ("F#5", "G5"), ("G5", "F5")),
    "inside a register": (("E4", "G4"), ("C4", "E3"), ("C5", "E5"), ("E5", "C5"), ("G5", "A5"), ("A5", "G5")),
}  # fmt: skip
VELS = {"p": 0.12, "mf": 0.25, "f": 0.6}
SEEDS = (1, 2, 3, 4, 5)
T1, T2, END = 0.05, 0.85, 1.55  # the first note's key, the second's, the release
HOLE_DB = g.HOLE_DB

# name: (fingers all at once, the register key's lead over the fingers s, the breath's push,
# the push's length s)
VARIANTS = {
    "today": (False, 0.0, 0.0, 0.0),
    "ideal": (True, 0.0, 0.0, 0.0),
    "reg+15": (False, 0.015, 0.0, 0.0),
    "reg+30": (False, 0.030, 0.0, 0.0),
    "reg-15": (False, -0.015, 0.0, 0.0),
    "reg-30": (False, -0.030, 0.0, 0.0),
    "push15": (False, 0.0, 0.15, 0.08),
    "push30": (False, 0.0, 0.30, 0.08),
    "push30long": (False, 0.0, 0.30, 0.15),
    "ideal+push30": (True, 0.0, 0.30, 0.08),
}
# The second round: the register key by a rule (the last control down going up, the first up
# going down, by this many seconds), the fingers "tight" (no control's own lateness: every one
# starts within the jitter of the key time), the right hand ahead or behind.
RULES = {
    "rule15": {"rule_s": 0.015},
    "rule20": {"rule_s": 0.020},
    "rule30": {"rule_s": 0.030},
    "rule45": {"rule_s": 0.045},
    "tight": {"tight": True},
    "tight+rule15": {"tight": True, "rule_s": 0.015},
    "tight+rule20": {"tight": True, "rule_s": 0.020},
    "tight+rule30": {"tight": True, "rule_s": 0.030},
    "rh+15": {"hand_s": 0.015},
    "rh-15": {"hand_s": -0.015},
    "tight+rule20+push15": {"tight": True, "rule_s": 0.020, "push": 0.15},
}
# The third round: the same slurs played by the player (tutti/woodwind/clarinet_player.py), its
# habits as they are and with the practised crossing, and the right hand's rule between the
# clarion's vents (lifting first going up, landing last going down).
PLAYER = {
    "player": cp.UNPRACTISED,
    "crossing": replace(cp.UNPRACTISED, break_tight=True, break_rule_s=0.02, break_push=0.15),
    "hand15": replace(cp.UNPRACTISED, vent_hand_s=0.015),
    "hand30": replace(cp.UNPRACTISED, vent_hand_s=0.030),
    "tight+hand15": replace(cp.UNPRACTISED, break_tight=True, vent_hand_s=0.015),
    "tight+hand30": replace(cp.UNPRACTISED, break_tight=True, vent_hand_s=0.030),
    "crossing+hand15": replace(
        cp.UNPRACTISED, break_tight=True, break_rule_s=0.02, break_push=0.15, vent_hand_s=0.015
    ),
    "crossing+hand30": replace(
        cp.UNPRACTISED, break_tight=True, break_rule_s=0.02, break_push=0.15, vent_hand_s=0.030
    ),
    "practised": cp.UNEVEN,  # the player (crossing+hand15, and the brush at a wide leap down)
}


# --- the fingers, with the register key's own time ---------------------------------------------


def pressed_tracks(events: list[air.Event], seconds: float, seed: int, lead_s: dict[int, float] | None = None, tight: bool = False) -> np.ndarray:  # fmt: skip
    """``air.perform``'s controls (n x controls, 0 up .. 1 down), draw for draw, with each
    control's moves ``lead_s[k]`` earlier (negative: later). With no lead it is ``air.perform``'s
    own (``same_as_perform`` checks)."""
    kw = cl.KEYWORK
    n = int(round(seconds * FS))
    playable = [e for e in events if kw.fingering(e.midi) is not None]
    first = next((e.midi for e in playable if e.on), None)
    rest = kw.fingering(first) if first else np.zeros(kw.n_controls)
    tracks = [air._Track(n, float(rest[k])) for k in range(kw.n_controls)]
    gen = rng(seed, kw.rng_name)
    bias = gen.uniform(0.0, air.FINGER_BIAS_S, kw.n_controls)
    if tight:
        bias = np.zeros(kw.n_controls)
    target = np.asarray(rest, dtype=float).copy()
    held: list[int] = []
    lead_s = lead_s or {}

    def move_to(t: float, midi: int) -> None:
        nonlocal target
        new = np.asarray(kw.fingering(midi), dtype=float)
        for k in np.flatnonzero(new != target):
            press = new[k] > 0
            delay = max(0.0, bias[k] + air.FINGER_JITTER_S * gen.standard_normal())
            base = air.FINGER_CLOSE_S if press else air.FINGER_OPEN_S
            dur = base * max(0.3, 1 + air.FINGER_SPEED_SPREAD * gen.standard_normal())
            tracks[k].ramp(t + delay - lead_s.get(int(k), 0.0), dur, new[k], "press" if press else "release")  # fmt: skip
        target = new

    for e in sorted(playable, key=lambda e: (e.t_s, e.on)):
        if e.on:
            held = [h for h in held if h != e.midi] + [e.midi]
            move_to(e.t_s, e.midi)
        else:
            was = held[-1] if held else None
            held = [h for h in held if h != e.midi]
            if e.midi == was and held:
                move_to(e.t_s, held[-1])
    return np.stack([tr.a for tr in tracks], axis=1)


def with_fingers(ctl: air.Controls, pressed: np.ndarray) -> air.Controls:
    h = air.hole_heights(cl.KEYWORK, pressed)
    area = fingers.soft_landing(air.hole_area(h, np.asarray(cl.HOLE_B)))
    return replace(ctl, hole_area_m2=area, hole_h_m=h)


def same_as_perform() -> None:
    ev = air.legato_phrase([(cl.midi_of(w) - cl.WRITTEN_SHIFT, 0.3) for w in ("G4", "C5", "E4", "B4", "A5")], vel=0.3)  # fmt: skip
    ctl = cl.perform(ev, 1.8, seed=3)
    mine = with_fingers(ctl, pressed_tracks(ev, 1.8, 3))
    assert np.array_equal(mine.hole_area_m2, ctl.hole_area_m2)
    print("pressed_tracks is air.perform's, sample for sample")


# --- one slur ---------------------------------------------------------------------------------


def slur_controls(a: int, b: int, vel: float, seed: int, variant: str) -> air.Controls:
    if variant in PLAYER:
        line = [cp.Note(a, T1, T2 - T1, vel=vel),
                cp.Note(b, T2, END - T2, slurred=True, vel=vel, own=(("length", 1.0),))]  # fmt: skip
        return cp.controls(line, PLAYER[variant], seed=seed, tail_s=0.15).ctl
    ev = [air.Event(T1, a, True, vel), air.Event(T2, b, True, vel), air.Event(T2 + 0.01, a, False), air.Event(END, b, False)]  # fmt: skip
    if variant in RULES:
        r = RULES[variant]
        ideal, push, push_s = False, r.get("push", 0.0), 0.08
        reg = cl.CI["Reg"]
        fa, fb = cl.fingering(a), cl.fingering(b)
        leads: dict[int, float] = {}
        if r.get("rule_s") and fa[reg] != fb[reg]:  # last down going up, first up going down
            leads[reg] = -r["rule_s"] if fb[reg] > fa[reg] else r["rule_s"]
        if r.get("hand_s"):
            leads |= {cl.CI[c]: r["hand_s"] for c in cl.RH_DOWN}
        ctl = cl.perform(ev, END + 0.15, seed=seed)
        ctl = with_fingers(ctl, pressed_tracks(ev, END + 0.15, seed, leads, r.get("tight", False)))
    else:
        ideal, lead, push, push_s = VARIANTS[variant]
        ctl = cl.perform(ev, END + 0.15, seed=seed, ideal=ideal)
        if lead:
            ctl = with_fingers(ctl, pressed_tracks(ev, END + 0.15, seed, {cl.CI["Reg"]: lead}))
    if push:
        t = np.arange(ctl.mouth_pa.size) / FS
        x = np.clip((t - (T2 - 0.02)) / push_s, 0.0, 1.0)
        bump = np.where((t >= T2 - 0.02) & (x < 1), np.sin(np.pi * x) ** 2, 0.0)
        ctl = replace(ctl, mouth_pa=ctl.mouth_pa * (1 + push * bump))
    return ctl


def measure(out: dict, a: int, b: int) -> dict:
    """The join's lowest level re the old note's (``clarinet_k622_gentle.joins``' measure, the
    window to 250 ms), the time under HOLE_DB, when the new note comes within 3 dB of its settled
    level, and its pitch once settled."""
    fs = common.FS
    y = study.to48(out["radiated"])
    env = g.envelope(y, fs, min(air.hz(a), air.hz(b)))
    before = float(np.median(env[int((T2 - 0.08) * fs) : int((T2 - 0.02) * fs)]))
    after = float(np.median(env[int((T2 + 0.45) * fs) : int((T2 + 0.65) * fs)]))
    seg = env[int((T2 - 0.02) * fs) : int((T2 + 0.25) * fs)]
    rel = 20 * np.log10(np.maximum(seg, 1e-12) / max(before, 1e-12))
    rel2 = 20 * np.log10(
        np.maximum(env[int(T2 * fs) : int((T2 + 0.6) * fs)], 1e-12) / max(after, 1e-12)
    )
    k0 = int(np.argmin(rel2[: int(0.25 * fs)]))
    up = np.flatnonzero(rel2[k0:] > -3.0)
    c = g.cents(out["mouthpiece"], b, T2 + 0.45, T2 + 0.65)
    return {
        "hole_db": round(float(rel.min()), 1),
        "under_ms": round(1e3 * float(np.sum(rel < HOLE_DB)) / fs),
        "arrive_ms": None if up.size == 0 else round(1e3 * (k0 + up[0]) / fs),
        "step_db": round(20 * math.log10(max(after, 1e-12) / max(before, 1e-12)), 1),
        "cents": c,
        "lands": c is not None and abs(c) <= 50,
    }


def _job(job: tuple) -> dict:
    kind, wa, wb, dyn, seed, variant = job
    a, b = (cl.midi_of(w) - cl.WRITTEN_SHIFT for w in (wa, wb))
    out = cl.simulate(cl.tune(verbose=False), slur_controls(a, b, VELS[dyn], seed, variant))
    return {"kind": kind, "from": wa, "to": wb, "dyn": dyn, "seed": seed, "variant": variant} | measure(out, a, b)  # fmt: skip


def run(variants: list[str], jobs: int, name: str) -> None:
    cl.tune(verbose=False)
    same_as_perform()
    want = [(kind, wa, wb, d, s, v) for kind, pairs in PAIRS.items() for wa, wb in pairs for d in VELS for s in SEEDS for v in variants]  # fmt: skip
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(_job, want, chunksize=4))
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    old = [r for r in old if r["variant"] not in variants]
    path.write_text(json.dumps(old + rows), encoding="utf-8", newline="\n")
    table(name)


def table(name: str, by_pair: bool = False, only: list[str] | None = None, only_kind: str = "") -> None:  # fmt: skip
    rows = json.loads((OUT / f"{name}.json").read_text(encoding="utf-8"))
    variants = [v for v in dict.fromkeys(r["variant"] for r in rows) if only is None or v in only]
    print(
        "per kind and variant: holes (under -12 dB) of slurs | median lowest dB | median ms under | median ms to within 3 dB of the new note | landed"
    )
    for kind in PAIRS:
        print(kind)
        for v in variants:
            sel = [r for r in rows if r["kind"] == kind and r["variant"] == v]
            if not sel:
                continue
            holes = [r for r in sel if r["hole_db"] < HOLE_DB]
            arr = [r["arrive_ms"] for r in sel if r["arrive_ms"] is not None]
            print(f"   {v:20s} {len(holes):3d} of {len(sel):3d} | {np.median([r['hole_db'] for r in sel]):6.1f} | "
                  f"{np.median([r['under_ms'] for r in sel]):4.0f} | {np.median(arr):4.0f} | {sum(r['lands'] for r in sel)}")  # fmt: skip
    if by_pair:
        print(
            "per pair, the median lowest dB / ms under -12 dB / landed of 15, by variant (all dynamics and seeds)"
        )
        for kind, pairs in PAIRS.items():
            if only_kind and kind != only_kind:
                continue
            print(kind)
            for wa, wb in pairs:
                cells = []
                for v in variants:
                    sel = [r for r in rows if (r["from"], r["to"], r["variant"]) == (wa, wb, v)]
                    if sel:
                        cells.append(f"{v} {np.median([r['hole_db'] for r in sel]):.0f}/{np.median([r['under_ms'] for r in sel]):.0f}/{sum(r['lands'] for r in sel)}")  # fmt: skip
                print(f"   {wa:>3s}->{wb:3s} " + "  ".join(cells))


# --- the recorded players -----------------------------------------------------------------------


def _where(wa: int, wb: int) -> str:
    if (wa < BREAK) != (wb < BREAK):
        return "up across the break" if wb > wa else "down across the break"
    if wa >= BREAK and (wa < UPPER) != (wb < UPPER):
        return "between the clarion's vents"
    return "inside a register"


def players() -> None:
    """URMP's clarinet parts: every pair of notes whose second starts within 30 ms of the first's
    annotated end, the join measured as ours. Tongued and slurred joins are not told apart, so
    the shallow end of each class is the slurs'."""
    import soundfile as sf
    from scipy import signal

    res: dict = {"pieces": [], "classes": {}}
    pooled: dict[str, list[dict]] = {}
    for folder in sorted((SAMPLES / "URMP_woodwinds" / "Dataset").glob("*_cl*")):
        for notes_path in sorted(folder.glob("Notes_*_cl_*.txt")):
            wav = folder / notes_path.name.replace("Notes_", "AuSep_").replace(".txt", ".wav")
            x, fs = sf.read(wav)
            x = x.mean(axis=1) if x.ndim > 1 else x
            if fs != common.FS:
                x = signal.resample_poly(x, common.FS, fs)
            fs = common.FS
            notes = [tuple(float(v) for v in ln.split()) for ln in notes_path.read_text(encoding="utf-8").splitlines() if ln.strip()]  # fmt: skip
            env = g.envelope(x, fs, min(n[1] for n in notes))
            count = 0
            for (t0, f0, d0), (t1, f1, d1) in zip(notes, notes[1:], strict=False):
                wa = round(69 + 12 * math.log2(f0 / 440.0)) + cl.WRITTEN_SHIFT
                wb = round(69 + 12 * math.log2(f1 / 440.0)) + cl.WRITTEN_SHIFT
                if wa == wb or t1 - (t0 + d0) > 0.03 or d0 < 0.1 or d1 < 0.1:
                    continue
                b0 = max(t1 - 0.08, t0 + 0.3 * d0)
                before = float(np.median(env[int(b0 * fs) : int((t1 - 0.02) * fs)]))
                seg = env[int((t1 - 0.02) * fs) : int((t1 + min(0.15, d1)) * fs)]
                rel = 20 * np.log10(np.maximum(seg, 1e-12) / max(before, 1e-12))
                pooled.setdefault(_where(wa, wb), []).append({
                    "piece": folder.name, "from": cl.name_of(wa), "to": cl.name_of(wb), "t_s": t1,
                    "hole_db": round(float(rel.min()), 1),
                    "under_ms": round(1e3 * float(np.sum(rel < HOLE_DB)) / fs)})  # fmt: skip
                count += 1
            res["pieces"].append({"piece": folder.name, "joins": count})
    print(
        "URMP's clarinettists, joined pairs: n | lowest dB: 10th / 25th / median / 75th percentile (shallow first) | share under -12 dB | of those, median ms under"
    )
    for kind in PAIRS:
        v = pooled.get(kind, [])
        if not v:
            continue
        h = np.array([r["hole_db"] for r in v])
        deep = [r["under_ms"] for r in v if r["hole_db"] < HOLE_DB]
        q = np.percentile(h, [90, 75, 50, 25])
        res["classes"][kind] = {"n": len(v), "lowest_db_p90_p75_p50_p25": q.round(1).tolist(),
                                "share_under": round(len(deep) / len(v), 3),
                                "under_ms_median": float(np.median(deep)) if deep else None, "rows": v}  # fmt: skip
        print(f"   {kind:28s} {len(v):4d} | {q[0]:5.1f} / {q[1]:5.1f} / {q[2]:5.1f} / {q[3]:5.1f} | {100 * len(deep) / len(v):3.0f} % | "
              + (f"{np.median(deep):.0f}" if deep else "-"))  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "players.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


# --- K. 622 with the rule ------------------------------------------------------------------------

RULE = "practised"  # the PLAYER habits heard against today's
K622_SEEDS = (1, 2, 3)


def _k622_job(job: tuple) -> dict:
    """One K. 622 take, without the tongue (``clarinet_k622_gentle``) or as printed
    (``clarinet_mozart_k622``'s take), the slurs into another register by ``name``'s habits."""
    import clarinet_mozart_k622 as k

    from tutti.woodwind import audit

    style, key, seed, name = job
    h = None if name == "player" else PLAYER[name]
    geo = cl.tune(verbose=False)
    if style == "gentle":
        ctl, phr, *_ = g.controls(key, seed, crossing=h)
    else:
        # the lengths these takes were heard with (the fitted marks came after: C-017)
        k.RELEASE, k.SWELLS, k.MARKS = "tongue", False, False
        k.use_clarinet("now")
        played = k.perform(key)
        ev = k.events(played)
        seconds = max(e.t_s for e in ev) + 0.6
        ctl = cl.perform(ev, seconds, seed=seed, law="players", releases=k.breath_ends(played, key))
        ctl = k.with_dynamics(ctl, played, key, "breath")
        if h is not None:
            ctl = cp.crossings(ctl, ev, seconds, seed, h)
        phr = []
        for q in played:  # the printed slurs: a note and those slurred on from it
            if q.slurred_in and phr:
                phr[-1].append(q)
            else:
                phr.append([q])
    out = cl.simulate(geo, ctl)
    played = [q for ph in phr for q in ph]
    y = study.to48(out["radiated"])
    notes = [(q.midi, q.t_s, q.t_s + q.dur_s) for q in played if q.dur_s > 0.08]
    summary = audit.summary(audit.audit(out["radiated"], FS, notes))
    rows = k.check(played, out["mouthpiece"])
    env = g.envelope(y, common.FS, min(air.hz(q.midi) for q in played))
    joined = g.joins(env, common.FS, phr)
    moves = [(a, q) for ph in phr for a, q in zip(ph, ph[1:], strict=False) if a.midi != q.midi]
    for j, (a, q) in zip(joined, moves, strict=True):
        j["kind"] = _where(a.midi + cl.WRITTEN_SHIFT, q.midi + cl.WRITTEN_SHIFT)
    res = {
        "style": style, "key": key, "seed": seed, "variant": name, "notes": len(rows),
        "in_tune": sum(r["result"] == "ok" for r in rows), "not_ok": [r for r in rows if r["result"] != "ok"],
        "cents_abs_median": float(np.median([abs(r["cents"]) for r in rows if "cents" in r])),
        "audit": summary, "joins": joined,
    }  # fmt: skip
    if seed == 1 and (style, key) in K622_LISTEN:
        _write(
            LISTEN / f"{K622_LISTEN[style, key]}_{'today' if name == 'player' else 'rule'}.wav", y
        )
    return res


K622_LISTEN = {
    ("gentle", "I_b134-140"): "06_k622_I_b134-140_no_tongue",
    ("gentle", "II_b1-8"): "07_k622_II_b1-8_no_tongue",
    ("printed", "I_b57-64"): "08_k622_I_b57-64_as_printed",
}


def k622(jobs: int, names: tuple[str, ...] = ("player", RULE)) -> None:
    import clarinet_mozart_k622 as k

    cl.tune(verbose=False)
    LISTEN.mkdir(parents=True, exist_ok=True)
    want = [("gentle", key, seed, n) for key in g.PASSAGES for seed in K622_SEEDS for n in names]
    want += [("printed", key, seed, n) for key in k.PASSAGES for seed in K622_SEEDS for n in names]
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(_k622_job, want))
    (OUT / "k622.json").write_text(json.dumps(rows, indent=1), encoding="utf-8", newline="\n")
    k622_table()


def k622_table() -> None:
    rows = json.loads((OUT / "k622.json").read_text(encoding="utf-8"))
    names = list(dict.fromkeys(r["variant"] for r in rows))
    print(
        "K. 622, per style and variant over the passages and seeds: notes in tune | audit faults | median abs cents | joins | holes | by kind: holes of joins, median lowest dB, median ms under of the holes"
    )
    for style in ("gentle", "printed"):
        for n in names:
            sel = [r for r in rows if r["style"] == style and r["variant"] == n]
            joins = [j for r in sel for j in r["joins"]]
            holes = [j for j in joins if j["hole_db"] < HOLE_DB]
            cells = []
            for kind in PAIRS:
                jk = [j for j in joins if j["kind"] == kind]
                hk = [j for j in jk if j["hole_db"] < HOLE_DB]
                if jk:
                    cells.append(
                        f"{kind}: {len(hk)} of {len(jk)}, {np.median([j['hole_db'] for j in jk]):.1f} dB"
                        + (f", {np.median([j['under_ms'] for j in hk]):.0f} ms" if hk else "")
                    )
            print(f"   {style:8s} {n:18s} {sum(r['in_tune'] for r in sel)} of {sum(r['notes'] for r in sel)} | {sum(r['audit'].get('notes_faulted', 0) for r in sel)} | "
                  f"{np.median([r['cents_abs_median'] for r in sel]):.1f} | {len(joins)} | {len(holes)}")  # fmt: skip
            for c in cells:
                print(f"        {c}")
    print("per passage (all seeds): holes today -> with the rule; notes not in tune")
    for style in ("gentle", "printed"):
        for key in dict.fromkeys(r["key"] for r in rows if r["style"] == style):
            cells = []
            for n in names:
                sel = [r for r in rows if (r["style"], r["key"], r["variant"]) == (style, key, n)]
                holes = sum(j["hole_db"] < HOLE_DB for r in sel for j in r["joins"])
                bad = sum(r["notes"] - r["in_tune"] for r in sel)
                cells.append(f"{n}: {holes} holes, {bad} not in tune")
            print(f"   {style:8s} {key:12s} " + " | ".join(cells))


# --- the listening set ---------------------------------------------------------------------------

LISTEN = OUT / "listen"
BEAT_S = 0.3


def _line(names: list[str], beats: list[float] | float, vel: float = 0.25, t0: float = 0.2, phrase: int | None = None) -> list[cp.Note]:  # fmt: skip
    """A slurred line of written notes; ``phrase``: a new tongued start every this many notes,
    after a rest of two beats."""
    beats = [beats] * len(names) if isinstance(beats, (int, float)) else beats
    out, t = [], t0
    for i, (w, b) in enumerate(zip(names, beats, strict=True)):
        first = i == 0 or (phrase is not None and i % phrase == 0)
        if first and i:
            t += 2 * BEAT_S
        last = i == len(names) - 1 or (phrase is not None and (i + 1) % phrase == 0)
        out.append(cp.Note(cl.midi_of(w) - cl.WRITTEN_SHIFT, t, b * BEAT_S, slurred=not first, vel=vel,
                           own=(("length", 0.9),) if last else ()))  # fmt: skip
        t += b * BEAT_S
    return out


def _pairs(kind: str, extra: tuple = ()) -> list[cp.Note]:
    names = [w for pair in PAIRS[kind] + extra for w in pair]
    return _line(names, [2.0, 3.0] * (len(names) // 2), phrase=2)


SCALE = ["E4", "F4", "G4", "A4", "B4", "C5", "D5", "E5", "F5", "E5", "D5", "C5", "B4", "A4", "G4", "F4", "E4"]  # fmt: skip
ARPEGGIO = ["C4", "E4", "G4", "C5", "E5", "G5", "E5", "C5", "G4", "E4", "C4"]
TURN = ["G4", "C5", "G4", "C5", "G4", "B4", "A4", "C5", "A4", "C5", "G4", "F5", "G4", "F5", "E4"]


def phrases() -> dict[str, list[cp.Note]]:
    return {
        "01_slurs_up_across_the_break": _pairs("up across the break"),
        "02_slurs_down_across_the_break": _pairs(
            "down across the break", (("E5", "E4"), ("C5", "C4"), ("F5", "D4"))
        ),
        "03_scale_across_the_break_slurred": _line(SCALE, [1.0] * 16 + [3.0]),
        "04_arpeggio_across_the_break_slurred": _line(ARPEGGIO, [1.0] * 10 + [3.0]),
        "05_back_and_forth_across_the_break": _line(TURN, [1.5] * 14 + [3.0]),
    }


def _write(path: Path, x: np.ndarray) -> None:
    """At -20 LUFS, high-passed at 20 Hz, the ends faded."""
    import soundfile as sf
    from scipy import signal

    x = signal.sosfilt(
        signal.butter(2, 20 / (common.FS / 2), "highpass", output="sos"), np.asarray(x, dtype=float)
    )
    fade = int(0.02 * common.FS)
    x[:fade] *= np.linspace(0, 1, fade)
    x[-fade:] *= np.linspace(1, 0, fade)
    sf.write(path, (x * common.loudness_gain(x)).astype(np.float32), common.FS)


def _listen_job(job: tuple) -> dict:
    from tutti.woodwind import audit

    name, variant, seed = job
    line = phrases()[name]
    perf = cp.controls(line, PLAYER[variant], seed=seed)
    out = cl.simulate(cl.tune(verbose=False), perf.ctl)
    y = study.to48(out["radiated"])
    fs = common.FS
    env = g.envelope(y, fs, min(air.hz(n.midi) for n in line))
    joins = []
    for a, q in zip(line, line[1:], strict=False):
        if not q.slurred:
            continue
        t = q.onset_s
        before = float(
            np.median(
                env[int(max(t - 0.08, a.onset_s + 0.3 * a.dur_s) * fs) : int((t - 0.02) * fs)]
            )
        )
        seg = env[int((t - 0.02) * fs) : int((t + min(0.15, q.dur_s)) * fs)]
        rel = 20 * np.log10(np.maximum(seg, 1e-12) / max(before, 1e-12))
        c = g.cents(out["mouthpiece"], q.midi, t + 0.5 * q.dur_s, t + 0.95 * q.dur_s)
        joins.append({"from": cl.name_of(a.midi + cl.WRITTEN_SHIFT), "to": cl.name_of(q.midi + cl.WRITTEN_SHIFT),
                      "kind": cp.crossing(a.midi, q.midi), "hole_db": round(float(rel.min()), 1),
                      "under_ms": round(1e3 * float(np.sum(rel < HOLE_DB)) / fs), "cents": c})  # fmt: skip
    notes = [(n.midi, n.onset_s, off) for n, (_on, off) in zip(perf.line, perf.keys, strict=True)]
    summary = audit.summary(audit.audit(out["radiated"], FS, notes))
    if seed == 1:
        _write(LISTEN / f"{name}_{'today' if variant == 'player' else 'rule'}.wav", y)
    return {"phrase": name, "variant": variant, "seed": seed, "joins": joins, "audit": summary}


def listen(jobs: int) -> None:
    """The invented phrases, today's fingers and the rule's, seed 1 written, five seeds screened."""
    import shutil

    cl.tune(verbose=False)
    if LISTEN.exists():
        shutil.rmtree(LISTEN)
    LISTEN.mkdir(parents=True)
    want = [(name, v, seed) for name in phrases() for v in ("player", RULE) for seed in SEEDS]
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(_listen_job, want))
    (OUT / "listen.json").write_text(json.dumps(rows, indent=1), encoding="utf-8", newline="\n")
    print(
        "the phrases over five seeds: joins into another register: holes | median lowest dB | median ms under of the holes; notes off by > 50 c; audit faults"
    )
    for name in phrases():
        for v in ("player", RULE):
            sel = [r for r in rows if r["phrase"] == name and r["variant"] == v]
            cross = [j for r in sel for j in r["joins"] if j["kind"]]
            holes = [j for j in cross if j["hole_db"] < HOLE_DB]
            off = sum(j["cents"] is None or abs(j["cents"]) > 50 for r in sel for j in r["joins"])
            print(f"   {name:40s} {v:10s} {len(holes):3d} of {len(cross):3d} | {np.median([j['hole_db'] for j in cross]):6.1f} | "
                  + (f"{np.median([j['under_ms'] for j in holes]):4.0f}" if holes else "   -") + f" | off {off} | faulted {sum(r['audit'].get('notes_faulted', 0) for r in sel)}")  # fmt: skip


# --- leaps down across the break: the note that stays on its twelfth ------------------------------

# written: (from, to); each also reached in passing (a short G4 slurred up to it first)
LEAPS = (("F5", "E4"), ("C5", "E4"), ("F5", "G4"), ("E5", "E4"), ("D5", "E4"), ("F5", "D4"), ("C5", "C4"), ("G5", "E4"), ("B4", "E4"),
         ("C5", "E3"), ("C5", "G3"), ("C5", "F4"), ("C5", "F#4"),
         # where the brush starts to be needed: leaps of 8-11 semitones
         ("C#5", "F4"), ("D5", "F#4"), ("B4", "D#4"), ("B4", "D4"), ("C5", "D#4"), ("C#5", "E4"), ("D5", "F4"),
         ("B4", "C#4"), ("C5", "D4"), ("E5", "F#4"), ("B4", "C4"), ("C5", "C#4"), ("E5", "F4"),
         ("E5", "G4"), ("F5", "G#4"), ("F#5", "G4"), ("F#5", "A4"))  # fmt: skip
FINGERS = replace(cp.UNEVEN, leap_dab=0.0)  # the fingers' order and the push, no brush
LEAP_HABITS = {
    "today": cp.UNPRACTISED,
    "practised": cp.UNEVEN,
    "fingers": FINGERS,
    "rule30": replace(FINGERS, break_rule_s=0.03),
    "rule45": replace(FINGERS, break_rule_s=0.045),
    "nopush": replace(FINGERS, break_push=0.0),
    "dip15": replace(FINGERS, break_push=-0.15),
    "dip30": replace(FINGERS, break_push=-0.30),
    "dip30long": replace(FINGERS, break_push=-0.30, break_push_s=0.15),
} | {  # the brush at every leap down, whatever its width
    f"dab{d}{'+20' if after else ''}": replace(
        FINGERS, leap_dab=d, leap_dab_after_s=after, leap_dab_semitones=1
    )
    for d in (0.05, 0.1, 0.2, 0.3)
    for after in (0.0, 0.02)
}


def _leap_job(job: tuple) -> dict:
    wa, wb, passing, dyn, seed, name = job
    a, b = (cl.midi_of(w) - cl.WRITTEN_SHIFT for w in (wa, wb))
    vel = VELS[dyn]
    if passing:
        line = [cp.Note(cl.midi_of("G4") - cl.WRITTEN_SHIFT, 0.05, 0.45, vel=vel), cp.Note(a, 0.5, 0.45, slurred=True, vel=vel)]  # fmt: skip
    else:
        line = [cp.Note(a, 0.05, 0.9, vel=vel)]
    t2 = 0.95
    line.append(cp.Note(b, t2, 0.8, slurred=True, vel=vel, own=(("length", 1.0),)))
    out = cl.simulate(
        cl.tune(verbose=False), cp.controls(line, LEAP_HABITS[name], seed=seed, tail_s=0.15).ctl
    )
    early = g.cents(out["mouthpiece"], b, t2 + 0.10, t2 + 0.25)
    late = g.cents(out["mouthpiece"], b, t2 + 0.50, t2 + 0.75)
    fs = common.FS
    env = g.envelope(study.to48(out["radiated"]), fs, air.hz(b))
    before = float(np.median(env[int((t2 - 0.08) * fs) : int((t2 - 0.02) * fs)]))
    rel = 20 * np.log10(
        np.maximum(env[int((t2 - 0.06) * fs) : int((t2 + 0.25) * fs)], 1e-12) / max(before, 1e-12)
    )
    return {"from": wa, "to": wb, "passing": passing, "dyn": dyn, "seed": seed, "variant": name, "cents_early": early, "cents": late,
            "hole_db": round(float(rel.min()), 1), "under_ms": round(1e3 * float(np.sum(rel < HOLE_DB)) / fs),
            "lands": late is not None and abs(late) <= 50, "lands_early": early is not None and abs(early) <= 50}  # fmt: skip


def leaps(jobs: int, names: list[str] | None = None) -> None:
    cl.tune(verbose=False)
    names = names or list(LEAP_HABITS)
    want = [(wa, wb, ps, d, s, n) for wa, wb in LEAPS for ps in (False, True) for d in VELS for s in SEEDS for n in names]  # fmt: skip
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(_leap_job, want, chunksize=4))
    path = OUT / "leaps.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    old = [r for r in old if r["variant"] not in names]
    path.write_text(json.dumps(old + rows), encoding="utf-8", newline="\n")
    leaps_table()


def leaps_table() -> None:
    rows = json.loads((OUT / "leaps.json").read_text(encoding="utf-8"))
    names = list(dict.fromkeys(r["variant"] for r in rows))
    print(
        "slurs down: landed on the note 0.5 s after the fingers (within 0.1-0.25 s) of 15 (3 dynamics x 5 seeds); held first note / reached in passing"
    )
    names = [n for n in LEAP_HABITS if n in names]
    print("   " + " " * 10 + "  ".join(f"{n:>15s}" for n in names))
    for wa, wb in LEAPS:
        cells = []
        for n in names:
            c = []
            for ps in (False, True):
                sel = [
                    r
                    for r in rows
                    if (r["from"], r["to"], r["passing"], r["variant"]) == (wa, wb, ps, n)
                ]
                c.append(
                    f"{sum(r['lands'] for r in sel):2d}({sum(r['lands_early'] for r in sel):2d})"
                )
            cells.append(" / ".join(c))
        print(f"   {wa:>3s}->{wb:3s}  " + "  ".join(f"{c:>15s}" for c in cells))
    print(
        "   the join's lowest dB re the upper note / ms under -12 dB, medians over the slurs that landed"
    )
    for n in names:
        sel = [r for r in rows if r["variant"] == n and r["lands"] and "hole_db" in r]
        if sel:
            print(
                f"   {n:>14s}  {np.median([r['hole_db'] for r in sel]):6.1f} dB  {np.median([r['under_ms'] for r in sel]):4.0f} ms  (n {len(sel)})"
            )
    print("   by dynamic, all pairs, landed of " + str(len(LEAPS) * 2 * len(SEEDS)))
    for d in VELS:
        print(
            f"   {d:>10s}  "
            + "  ".join(
                f"{sum(r['lands'] for r in rows if r['dyn'] == d and r['variant'] == n):>15d}"
                for n in names
            )
        )
    print("   by the leap's width (semitones), landed of slurs: " + " | ".join(names))
    width = {(wa, wb): cl.midi_of(wa) - cl.midi_of(wb) for wa, wb in LEAPS}
    for lo, hi in ((6, 8), (9, 9), (10, 11), (12, 20)):
        cells = []
        for n in names:
            sel = [r for r in rows if r["variant"] == n and lo <= width[r["from"], r["to"]] <= hi]
            cells.append(f"{sum(r['lands'] for r in sel)} of {len(sel)}")
        print(f"   {lo:2d}-{hi:2d}  " + " | ".join(cells))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)  # fmt: skip
    ap.add_argument(
        "cmd",
        choices=(
            "players",
            "run",
            "table",
            "check",
            "listen",
            "k622",
            "k622table",
            "leaps",
            "leapstable",
        ),
    )
    ap.add_argument("--variants", nargs="+", default=list(VARIANTS))
    ap.add_argument("--only", nargs="+", default=None, help="table: these variants")
    ap.add_argument("--jobs", type=int, default=10)
    ap.add_argument("--name", default="rows")
    ap.add_argument("--pairs", action="store_true", help="table: per pair too")
    ap.add_argument("--kind", default="", help="table: the pairs of this kind only")
    a = ap.parse_args()
    if a.cmd == "players":
        players()
    elif a.cmd == "run":
        run(a.variants, a.jobs, a.name)
    elif a.cmd == "listen":
        listen(a.jobs)
    elif a.cmd == "k622":
        k622(a.jobs)
    elif a.cmd == "k622table":
        k622_table()
    elif a.cmd == "leaps":
        leaps(a.jobs, a.only)
    elif a.cmd == "leapstable":
        leaps_table()
    elif a.cmd == "check":
        cl.tune(verbose=False)
        same_as_perform()
    else:
        table(a.name, a.pairs, a.only, a.kind)


if __name__ == "__main__":
    main()
