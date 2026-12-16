# ruff: noqa: E501  (the tables' prints)
"""The clarinet's lip, played (step 4-5 of docs/woodwind/CLARINET_LIP_HANDOFF.md, 2026-12-16).

The player with the practised lip (``PLAIN``, ``Habits.lip`` 1 since 2026-12-16 by ear; the table
config/woodwind/clarinet_lip.json from scripts/woodwind/clarinet_lip_map.py) against the player
before it (``BEFORE``, the embouchure alone: the files' ``_today``) on invented phrases that
isolate the clarion's pitch.

    uv run python scripts/woodwind/clarinet_lip.py screen     # each held note's pitch, 3 seeds
    uv run python scripts/woodwind/clarinet_lip.py listen     # the A / B files at -20 LUFS each
    uv run python scripts/woodwind/clarinet_lip.py evening    # the lipped evening, ~20 min
    uv run python scripts/woodwind/clarinet_lip.py evening2   # its second pass, ~10 min

-> reports/woodwind/clarinet/lip/screen.json, listen/, listen.json
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np

from tutti.core import common
from tutti.core.common import REPO
from tutti.woodwind import air, study
from tutti.woodwind import clarinet as cl
from tutti.woodwind import clarinet_player as cp

FS = air.FS_SIM
OUT = REPO / "reports" / "woodwind" / "clarinet" / "lip"
LISTEN = OUT / "listen"
# The player as it was before the lip (its files are `_today`, as heard) and with it (the rule
# since 2026-12-16).
BEFORE = replace(cp.PLAIN, lip=0.0)
PLAYERS = {"today": BEFORE, "lip": cp.PLAIN}
SEEDS = (1, 2, 3)
JUDGE_FROM_S = 0.4  # s after a note's beat: its lip has arrived (hold 0.12 + ease 0.2, design)
MIN_HELD_S = 0.55  # a note judged if its key is down this long (design: 0.15 s of it judged)


def _w(names: str) -> list[int]:
    return [cl.midi_of(n) - cl.WRITTEN_SHIFT for n in names.split()]


def phrases() -> dict[str, list[cp.Note]]:
    """Invented phrases that isolate the clarion's pitch (written pitches)."""
    out = {}
    beat = 0.75
    # the four flat / sharp notes held at p (written C6 A#5 A5 G5 = concert A#5 G#5 G5 F5): each
    # tongued, then the four slurred down and up
    line, t = [], 0.3
    for m in _w("C6 A#5 A5 G5"):
        line.append(cp.Note(m, t, 2 * beat, vel=0.12))
        t += 3 * beat
    for i, m in enumerate(_w("C6 A#5 A5 G5 A5 A#5 C6")):
        line.append(cp.Note(m, t, 2 * beat, slurred=i > 0, vel=0.12))
        t += 2 * beat
    out["01_p_held_clarion_top"] = line
    # the soft end's p line in the clarion (clarinet_soft_end.py's 02), slurred in fours
    line, t = [], 0.3
    for bar in ("C6 B5 A5 G5", "F5 E5 D5 E5", "G5 F5 E5 D5", "C5 D5 E5 C5"):
        for i, m in enumerate(_w(bar)):
            line.append(cp.Note(m, t, beat, slurred=i > 0, vel=0.12))
            t += beat
        t += beat
    out["02_p_line_clarion"] = line
    # a swell pp -> ff -> pp on written C6 (concert A#5), then on written A5
    sw = []
    for k, m in enumerate(_w("C6 A5")):
        sw.append(
            cp.Note(m, 0.3 + 7.0 * k, 6.0, vel=0.0, shape=((0.0, 0.0), (0.5, 0.85), (1.0, 0.0)))
        )
    out["03_swell_pp_ff_pp_clarion"] = sw
    # slurs from the chalumeau into the clarion and back at p, held at each end
    line, t = [], 0.3
    for i, m in enumerate(_w("C4 G4 E5 C6 E5 G4 C4")):
        line.append(cp.Note(m, t, 1.2 if i in (0, 3, 6) else 0.6, slurred=i > 0, vel=0.12))
        t += 1.2 if i in (0, 3, 6) else 0.6
    t += 0.6
    for i, m in enumerate(_w("F3 C5 A5 C5 F3")):
        line.append(cp.Note(m, t, 1.2, slurred=i > 0, vel=0.12))
        t += 1.2
    out["04_slur_chalumeau_clarion_p"] = line
    # the same top notes held at f
    out["05_f_held_clarion_top"] = [replace(n, vel=0.6) for n in out["01_p_held_clarion_top"]]
    return out


def _held_cents(out: dict, perf) -> list[dict]:
    """Each held note's median pitch (cents re ET, 0.1 s frames) from ``JUDGE_FROM_S`` after its
    beat to its key's release - 0.05 s."""
    x = np.asarray(out["mouthpiece"], float)
    rows = []
    for n, (_on, off) in zip(perf.line, perf.keys, strict=True):
        if off - n.onset_s < MIN_HELD_S:
            continue
        a, b = int((n.onset_s + JUDGE_FROM_S) * FS), int((off - 0.05) * FS)
        f0 = 440 * 2 ** ((n.midi - 69) / 12)
        w = int(0.1 * FS)
        hz = np.array([air.pitch_hz(x[i : i + w], FS, f0) for i in range(a, b - w + 1, w)])
        c = 1200 * np.log2(hz / f0)
        rows.append(
            {
                "midi": n.midi,
                "onset_s": round(n.onset_s, 3),
                "vel": round(n.vel, 3),
                "cents": round(float(np.nanmedian(c)), 1),
            }  # fmt: skip
        )
    return rows


def _job(job: tuple) -> dict:
    from tutti.woodwind import audit

    name, who, seed = job
    perf = cp.controls(phrases()[name], PLAYERS[who], seed=seed)
    out = cl.simulate(cl.tune(verbose=False), perf.ctl)
    notes_ = [(n.midi, n.onset_s, off) for n, (_on, off) in zip(perf.line, perf.keys, strict=True)]
    return {
        "name": name,
        "who": who,
        "seed": seed,
        "y": study.to48(out["radiated"]) if seed == 1 else None,
        "audit": audit.summary(audit.audit(out["radiated"], FS, notes_)),
        "held": _held_cents(out, perf),
    }


def _write(path: Path, x: np.ndarray) -> None:
    import soundfile as sf
    from scipy import signal

    x = signal.sosfilt(
        signal.butter(2, 20 / (common.FS / 2), "highpass", output="sos"), np.asarray(x, dtype=float)
    )
    fade = int(0.02 * common.FS)
    x[:fade] *= np.linspace(0, 1, fade)
    x[-fade:] *= np.linspace(1, 0, fade)
    sf.write(path, (x * common.loudness_gain(x)).astype(np.float32), common.FS)


def run(workers: int, write: bool) -> None:
    cl.tune(verbose=False)
    jobs = [(n, w, s) for n in phrases() for w in PLAYERS for s in SEEDS]
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_job, jobs, chunksize=1))
    screen = {}
    for name in phrases():
        screen[name] = {}
        for who in PLAYERS:
            rs = [r for r in rows if r["name"] == name and r["who"] == who]
            held = [[h["cents"] for h in r["held"]] for r in rs]
            screen[name][who] = {
                "audit": [r["audit"] for r in rs],
                "held": rs[0]["held"],
                "cents_by_seed": held,
            }
            if write:
                y = next(r["y"] for r in rs if r["y"] is not None)
                LISTEN.mkdir(parents=True, exist_ok=True)
                _write(LISTEN / f"{name}_{who}.wav", y)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "screen.json").write_text(
        json.dumps(screen, indent=1, default=str) + "\n", encoding="utf-8", newline="\n"
    )
    for name, s in screen.items():
        print(f"\n{name}")
        for who, d in s.items():
            c = np.array(d["cents_by_seed"], float)
            med = np.median(c, axis=0)
            notes_ = " ".join(
                f"{cl.name_of(h['midi'])}{m:+.0f}" for h, m in zip(d["held"], med, strict=True)
            )
            over = int(np.sum(np.abs(med) > 15))
            faults = {k: sum(a["faults"][k] for a in d["audit"]) for k in d["audit"][0]["faults"]}
            faults = {k: v for k, v in faults.items() if v} or "none"
            print(
                f"  {who:6} |c| median {np.median(np.abs(med)):4.1f}, max {np.max(np.abs(med)):4.1f}, over 15 c: {over}  audit faults over the seeds: {faults}\n         {notes_}"
            )


# --- the evening on the lipped player ----------------------------------------------------------


def frozen(h: cp.Habits):
    """``player.json`` frozen with ``PLAIN`` as ``h`` for a block (the session plays it); frozen
    back after (clarinet_soft_end.py's)."""
    from contextlib import contextmanager

    from tutti.woodwind import player_spec

    @contextmanager
    def block():
        plain = cp.PLAIN
        try:
            cp.PLAIN = h
            player_spec.path("clarinet").write_text(
                player_spec._text(player_spec.build("clarinet")), encoding="utf-8", newline="\n"
            )
            yield
        finally:
            cp.PLAIN = plain
            player_spec.freeze("clarinet")

    return block()


def evening() -> None:
    """clarinet_evening.py's measure and table on the lipped player (``PLAIN`` with ``even`` 0)
    -> ``clarinet_lip.json``'s "evening"; then the lipped player evened, against today's evened
    levels (reports/woodwind/clarinet/evening/levels.json) -> evening_levels.json here."""
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import clarinet_evening as ev

    with frozen(replace(cp.PLAIN, even=0.0)):
        meas = ev.measure("lipped, not evened")
    t = ev.table(ev.ints(meas))
    d = json.loads(cp.LIP.read_text(encoding="utf-8"))
    d["evening"] = {
        "vels": t["vels"],
        "add": {str(m): r for m, r in t["add"].items()},
        "source": "scripts/woodwind/clarinet_lip.py evening: clarinet_evening.py's measure and "
        "table on the lipped player (Habits.lip 1, the evening off)",
    }
    cp.LIP.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8", newline="\n")
    cp._LIP.clear()
    with frozen(cp.PLAIN):
        evened = ev.measure("lipped, evened")
    today = json.loads(
        (REPO / "reports/woodwind/clarinet/evening/levels.json").read_text(encoding="utf-8")
    )
    res = {
        "measured_lw_db": meas,
        "measured_stats": ev.stats(ev.ints(meas)),
        "evened_lw_db": evened,
        "evened_stats": ev.stats(ev.ints(evened)),
        "today_evened_stats": today["evened_stats"],
    }
    (OUT / "evening_levels.json").write_text(
        json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    for dyn in res["evened_stats"]:
        a, b = today["evened_stats"][dyn], res["evened_stats"][dyn]
        print(
            f"{dyn:4} today evened: off line rms {a['off_line_rms_db']:.2f} max {a['off_line_max_db']:.2f} mean {a['mean_db']:.1f}"
            f" | lipped evened: rms {b['off_line_rms_db']:.2f} max {b['off_line_max_db']:.2f} mean {b['mean_db']:.1f}"
        )


# The evening's second pass: each note's velocity moved by its miss from its neighbours' line as
# evened once, over the level's slope in velocity there (the measured, not evened, levels between
# the two dynamics around the velocity played), at least SLOPE_MIN dB a unit and at most STEP_MAX
# of velocity (design: the first pass's adds reach 0.1-0.3; a step bounded to a third of that).
SLOPE_MIN_DB = 10.0
STEP_MAX = 0.1


def evening2() -> None:
    """A second pass of the lipped evening from evening_levels.json's first (``measured_lw_db``,
    ``evened_lw_db``): the table moved, the player measured evened again, and the pass kept only
    where it is more even (the off-line rms summed over the dynamics), else the first restored."""
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import clarinet_evening as ev

    path = OUT / "evening_levels.json"
    res = json.loads(path.read_text(encoding="utf-8"))
    meas, ev1 = ev.ints(res["measured_lw_db"]), ev.ints(res["evened_lw_db"])
    d = json.loads(cp.LIP.read_text(encoding="utf-8"))
    first = d["evening"]
    vels = [float(v) for v in first["vels"]]
    dyns = list(ev.DYNAMICS)
    assert [ev.DYNAMICS[k] for k in dyns] == vels
    lines = {k: ev.neighbours(ev1[k]) for k in dyns}
    add2 = {}
    for m_s, row in first["add"].items():
        m = int(m_s)
        lv = np.maximum.accumulate([meas[k][m] for k in dyns])
        new = []
        for j, k in enumerate(dyns):
            played = min(max(vels[j] + row[j], 0.0), 1.0)
            i = int(np.clip(np.searchsorted(vels, played) - 1, 0, len(vels) - 2))
            slope = max((lv[i + 1] - lv[i]) / (vels[i + 1] - vels[i]), SLOPE_MIN_DB)
            miss = lines[k][m] - ev1[k][m]
            step = float(np.clip(miss / slope, -STEP_MAX, STEP_MAX))
            new.append(round(row[j] + step, 4))
        add2[m_s] = new
    d["evening_pass1"] = first
    d["evening"] = {
        "vels": vels,
        "add": add2,
        "source": first["source"] + "; a second pass (scripts/woodwind/clarinet_lip.py evening2: "
        f"each note moved by its miss from the line evened once over the level's slope, at least "
        f"{SLOPE_MIN_DB:g} dB a unit, at most {STEP_MAX:g}; design)",
    }
    cp.LIP.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8", newline="\n")
    with frozen(cp.PLAIN):
        ev2 = ev.measure("lipped, evened twice")
    s1, s2 = res["evened_stats"], ev.stats(ev.ints(ev2))
    total1 = sum(s1[k]["off_line_rms_db"] for k in dyns)
    total2 = sum(s2[k]["off_line_rms_db"] for k in dyns)
    keep = total2 < total1
    if not keep:
        d["evening"] = first
        d.pop("evening_pass1")
        cp.LIP.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8", newline="\n")
    from tutti.woodwind import player_spec

    player_spec.freeze("clarinet")
    res["evened2_lw_db"] = ev2
    res["evened2_stats"] = s2
    res["evened2_kept"] = keep
    path.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n")
    for k in dyns:
        a, b = s1[k], s2[k]
        print(f"{k:4} once: rms {a['off_line_rms_db']:.2f} max {a['off_line_max_db']:.2f} "
              f"mean {a['mean_db']:.1f} | twice: rms {b['off_line_rms_db']:.2f} "
              f"max {b['off_line_max_db']:.2f} mean {b['mean_db']:.1f}")  # fmt: skip
    print(f"off-line rms summed: once {total1:.2f}, twice {total2:.2f}: "
          f"{'the second pass kept' if keep else 'the first pass restored'}")  # fmt: skip


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("screen", "listen", "evening", "evening2"))
    ap.add_argument("--workers", type=int, default=12)
    a = ap.parse_args()
    if a.cmd == "evening":
        evening()
    elif a.cmd == "evening2":
        evening2()
    else:
        run(a.workers, a.cmd == "listen")
