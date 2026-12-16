# ruff: noqa: E501  (the tables' prints)
"""The clarinet's soft end, step 1: start, then settle (docs/woodwind/CLARINET_RANGE_HANDOFF.md;
the player's ``Habits.soft_db``, ``clarinet_player.softened`` / ``settled``, the table
``config/woodwind/clarinet_settle.json`` from ``scripts/woodwind/clarinet_soft_probe.py sweep`` and
``settle-table``).

    uv run python scripts/woodwind/clarinet_soft_end.py notes     # every note at pp and p, three seeds
    uv run python scripts/woodwind/clarinet_soft_end.py slurs     # the break's slurs at pp and p
    uv run python scripts/woodwind/clarinet_soft_end.py range     # pp and p through the session
    uv run python scripts/woodwind/clarinet_soft_end.py listen    # the listening set

``notes``: each note held 2.5 s, tongued, at pp and p, played as today (``PLAIN``) and with the soft
end (``SOFT``), seeds 1-3, judged as a whole note from 0.5 s after its beat to its release: its
level (dB re today's pp of the same seed), its pitch (c re equal temperament, A 440), death (a 20 ms
frame 10 dB under the note's median) and flips (a 0.1 s frame out of the note's register).
``slurs``: ``clarinet_break.py``'s slurs (its pairs: up and down across the break, between the
clarion's vents, leaps) at pp and p, both players, five seeds: how many land (within 50 c, its
``measure``) and the join's hole. ``range``: the chromatic scale held through the session
(``clarinet_evenness.ours``: the sound power of the take's 18 channels) at pp and p with ``SOFT``
frozen into ``player.json`` for the run (frozen back after), beside today's measured pp to fff
(reports/woodwind/clarinet/evening/levels.json, evened). ``listen``: see ``listen``.

-> reports/woodwind/clarinet/soft_end/ (``notes.json``, ``slurs.json``, ``range.json``, listen/)
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from tutti.core import common  # noqa: E402
from tutti.core.common import REPO  # noqa: E402
from tutti.rooms import levels as room_levels  # noqa: E402
from tutti.woodwind import air, player_spec, study  # noqa: E402
from tutti.woodwind import clarinet as cl  # noqa: E402
from tutti.woodwind import clarinet_player as cp  # noqa: E402

FS = air.FS_SIM
OUT = REPO / "reports" / "woodwind" / "clarinet" / "soft_end"
LISTEN = OUT / "listen"
# design: about the chalumeau's reach under pp (8-11 dB, config/woodwind/clarinet_settle.json);
# each note capped at its own floor (the throat 5-8, the clarion 3.5-6)
SOFT_DB = 8.0
SOFT = replace(cp.PLAIN, soft_db=SOFT_DB)  # the player since 2026-12-16 (PLAIN)
# "today": the player before the soft end (the study's comparison, its stored results)
PLAYERS = {"today": replace(cp.PLAIN, soft_db=0.0), "soft": SOFT}
DYN = {"pp": 0.0, "p": 0.12}
SEEDS = (1, 2, 3)
HELD_S = 2.5
ONSET_S = 0.2


def _pitch_frames(x: np.ndarray, midi: int, a: int, b: int) -> np.ndarray:
    f0 = air.hz(midi)
    w = int(0.1 * FS)
    out = []
    for i in range(a, b - w + 1, w):
        s = x[i : i + w]
        z = np.flatnonzero((s[:-1] <= 0) & (s[1:] > 0))
        if len(z) < 10:
            out.append(np.nan)
            continue
        fr = z + (-s[z]) / (s[z + 1] - s[z])
        hz = FS / np.median(np.diff(fr))
        out.append(hz if 0.7 * f0 < hz < 1.4 * f0 else np.nan)
    return np.array(out)


def _note_job(job: tuple) -> dict:
    midi, dyn, seed, who = job
    perf = cp.controls([cp.Note(midi, ONSET_S, HELD_S, vel=DYN[dyn])], PLAYERS[who], seed=seed)
    out = cl.simulate(cl.tune(verbose=False), perf.ctl)
    r = np.asarray(out["radiated"], float)
    x = np.asarray(out["mouthpiece"], float)
    off = perf.keys[0][1]
    a, b = int((ONSET_S + 0.5) * FS), int((off - 0.05) * FS)
    w = int(0.02 * FS)
    k = (b - a) // w
    fr = 10 * np.log10(np.mean(r[a : a + k * w].reshape(k, w) ** 2, axis=1) + 1e-30)
    hz = _pitch_frames(x, midi, a, b)
    c = 1200 * np.log2(hz / air.hz(midi))
    return {
        "midi": midi,
        "dyn": dyn,
        "seed": seed,
        "who": who,
        "level_db": float(10 * np.log10(np.mean(r[a:b] ** 2) + 1e-30)),
        "cents": float(np.nanmedian(c)) if np.any(np.isfinite(c)) else None,
        "dead": bool(fr.min() < np.median(fr) - 10.0),
        "flip": bool(np.any(~np.isfinite(c))),
    }


def notes(workers: int) -> None:
    cl.tune(verbose=False)
    jobs = [(m, d, s, w) for m in cl.NOTES for d in DYN for s in SEEDS for w in PLAYERS]
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_note_job, jobs, chunksize=2))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "notes.json").write_text(
        json.dumps({"soft_db": SOFT_DB, "rows": rows}, indent=0) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    notes_table()


def notes_table() -> None:
    d = json.loads((OUT / "notes.json").read_text(encoding="utf-8"))
    by = {(r["midi"], r["dyn"], r["seed"], r["who"]): r for r in d["rows"]}
    ms = sorted({r["midi"] for r in d["rows"]})
    print(
        f"soft_db {d['soft_db']}; level re today's pp (same seed), pitch c re ET (median of seeds), lost (dead/flip of 3)"
    )
    print("note  |  today pp      soft pp           |  today p       soft p")
    lost = {k: 0 for k in ("today pp", "soft pp", "today p", "soft p")}
    drop = {"pp": [], "p": []}
    moved = {"pp": [], "p": []}
    for m in ms:
        cells = []
        for dyn in DYN:
            for who in PLAYERS:
                rs = [by[(m, dyn, s, who)] for s in SEEDS]
                ref = [by[(m, "pp", s, "today")]["level_db"] for s in SEEDS]
                lv = np.median([r["level_db"] - f for r, f in zip(rs, ref, strict=True)])
                cs = [r["cents"] for r in rs if r["cents"] is not None]
                c = np.median(cs) if cs else np.nan
                bad = sum(r["dead"] or r["flip"] for r in rs)
                lost[f"{who} {dyn}"] += bad
                cells.append(f"{lv:+6.1f} {c:+6.1f}c{'!' * bad:3}")
                if who == "soft":
                    today = [by[(m, dyn, s, "today")] for s in SEEDS]
                    drop[dyn].append(
                        lv - np.median([t["level_db"] - f for t, f in zip(today, ref, strict=True)])
                    )
                    tc = [t["cents"] for t in today if t["cents"] is not None]
                    if cs and tc:
                        moved[dyn].append(c - np.median(tc))
        print(f"{cl.name_of(m + cl.WRITTEN_SHIFT):5} | " + "  ".join(cells))
    for dyn in DYN:
        dr, mv = np.array(drop[dyn]), np.array(moved[dyn])
        print(f"{dyn}: softer by a median {-np.median(dr):.1f} dB ({-dr.max():.1f}-{-dr.min():.1f}); "
              f"pitch moved a median {np.median(mv):+.1f} c ({mv.min():+.1f} to {mv.max():+.1f})")  # fmt: skip
    print("lost takes:", lost)


def _slur_job(job: tuple) -> dict:
    import clarinet_break as cb

    kind, wa, wb, dyn, seed, who = job
    cb.PLAYER.update(PLAYERS)
    a, b = (cl.midi_of(w) - cl.WRITTEN_SHIFT for w in (wa, wb))
    out = cl.simulate(cl.tune(verbose=False), cb.slur_controls(a, b, DYN[dyn], seed, who))
    return {"kind": kind, "from": wa, "to": wb, "dyn": dyn, "seed": seed, "who": who} | cb.measure(
        out, a, b
    )


def slurs(workers: int) -> None:
    import clarinet_break as cb

    cl.tune(verbose=False)
    jobs = [(k, wa, wb, d, s, w) for k, pairs in cb.PAIRS.items() for wa, wb in pairs for d in DYN for s in cb.SEEDS for w in PLAYERS]  # fmt: skip
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_slur_job, jobs, chunksize=2))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "slurs.json").write_text(
        json.dumps({"soft_db": SOFT_DB, "rows": rows}, indent=0) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    slurs_table()


def slurs_table() -> None:
    d = json.loads((OUT / "slurs.json").read_text(encoding="utf-8"))
    rows = d["rows"]
    kinds = sorted({r["kind"] for r in rows})
    print(f"soft_db {d['soft_db']}: slurs landed (of all), the join's median hole (dB)")
    for kind in kinds:
        cells = []
        for dyn in DYN:
            for who in PLAYERS:
                rs = [r for r in rows if r["kind"] == kind and r["dyn"] == dyn and r["who"] == who]
                land = sum(r["lands"] for r in rs)
                hole = np.median([r["hole_db"] for r in rs])
                cells.append(f"{who} {dyn}: {land:3}/{len(rs):3} {hole:6.1f}")
        print(f"{kind:28} " + " | ".join(cells))


@contextmanager
def frozen(h: cp.Habits):
    """``player.json`` frozen with ``PLAIN`` as ``h`` for a block (the session plays it); frozen
    back after."""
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


def range_(dyns: tuple[str, ...] = ("pp", "p")) -> None:
    import clarinet_evenness as ce

    ev = json.loads(
        (REPO / "reports/woodwind/clarinet/evening/levels.json").read_text(encoding="utf-8")
    )
    today = {k: {int(m): float(x) for m, x in v.items()} for k, v in ev["evened_lw_db"].items()}
    soft = {}
    with tempfile.TemporaryDirectory() as tmp, frozen(SOFT):
        for dyn in dyns:
            soft[dyn] = ce.ours(dyn, Path(tmp))
            print(f"soft {dyn} played", flush=True)
    players = room_levels.WEINZIERL_2018["clarinet"]  # (max, min, ff_av, pp_av)
    ms = sorted(today["ff"])
    rng_today = np.array([today["ff"][m] - today["pp"][m] for m in ms])
    rng_soft = np.array([today["ff"][m] - soft["pp"][m] for m in ms])
    p_ff_today = np.array([today["ff"][m] - today["p"][m] for m in ms])
    p_ff_soft = np.array([today["ff"][m] - soft["p"][m] for m in ms]) if "p" in soft else None
    res = {
        "soft_db": SOFT_DB,
        "today": today,
        "soft": {k: {str(m): x for m, x in v.items()} for k, v in soft.items()},
        "players_range_db": players[2] - players[3],
        "range_today": {
            "median": float(np.median(rng_today)),
            "min": float(rng_today.min()),
            "max": float(rng_today.max()),
        },
        "range_soft": {
            "median": float(np.median(rng_soft)),
            "min": float(rng_soft.min()),
            "max": float(rng_soft.max()),
        },
        "ff_minus_p_today": float(np.median(p_ff_today)),
        "ff_minus_p_soft": None if p_ff_soft is None else float(np.median(p_ff_soft)),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "range.json").write_text(
        json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"pp to ff through the session (sound power): today a median {res['range_today']['median']:.1f} dB "
          f"({rng_today.min():.1f}-{rng_today.max():.1f}), soft {res['range_soft']['median']:.1f} "
          f"({rng_soft.min():.1f}-{rng_soft.max():.1f}); Weinzierl's players {res['players_range_db']:.0f}")  # fmt: skip
    print(f"p to ff: today {res['ff_minus_p_today']:.1f} dB, soft {res['ff_minus_p_soft']:.1f}")
    for m in ms:
        print(
            f"{cl.name_of(m + cl.WRITTEN_SHIFT):5} pp {today['pp'][m]:6.1f} -> {soft['pp'][m]:6.1f}   p {today['p'][m]:6.1f} -> {soft['p'][m]:6.1f}   ff {today['ff'][m]:6.1f}"
        )


# --- the listening set ---------------------------------------------------------------------------


def _w(names: str) -> list[int]:
    return [cl.midi_of(n) - cl.WRITTEN_SHIFT for n in names.split()]


def phrases() -> dict[str, list[cp.Note]]:
    """Invented phrases that isolate the soft end (written pitches)."""
    out = {}
    # a soft held note per register, tongued, 3 s each with a rest between
    held = []
    for k, m in enumerate(_w("E3 G3 C4 G4 A4 C5 E5 G5 C6")):
        held.append(cp.Note(m, 0.3 + 4.0 * k, 3.0, vel=0.0))
    out["01_pp_held_per_register"] = held
    # a p line in the clarion, slurred in twos and fours, a tongued restart each bar (Adagio-like)
    beat = 0.75
    line, t = [], 0.3
    bars = ["C6 B5 A5 G5", "F5 E5 D5 E5", "G5 F5 E5 D5", "C5 D5 E5 C5"]
    for bar in bars:
        for i, m in enumerate(_w(bar)):
            line.append(cp.Note(m, t, beat, slurred=i > 0, vel=0.12))
            t += beat
        t += beat
    out["02_p_line_clarion"] = line
    # the same line at pp
    out["03_pp_line_clarion"] = [replace(n, vel=0.0) for n in line]
    # swells pp -> ff -> pp on a held note, chalumeau and clarion
    sw = []
    for k, m in enumerate(_w("G3 G5")):
        sw.append(
            cp.Note(m, 0.3 + 7.0 * k, 6.0, vel=0.0, shape=((0.0, 0.0), (0.5, 0.85), (1.0, 0.0)))
        )
    out["04_swell_pp_ff_pp"] = sw
    # a soft chalumeau line, slurred
    low, t = [], 0.3
    for i, m in enumerate(_w("C4 D4 E4 F4 G4 F4 E4 D4 C4")):
        low.append(cp.Note(m, t, 0.6, slurred=i > 0, vel=0.0))
        t += 0.6
    out["05_pp_line_chalumeau"] = low
    return out


def _listen_job(job: tuple) -> dict:
    from tutti.woodwind import audit

    name, who, seed = job
    line = phrases()[name]
    perf = cp.controls(line, PLAYERS[who], seed=seed)
    out = cl.simulate(cl.tune(verbose=False), perf.ctl)
    notes_ = [(n.midi, n.onset_s, off) for n, (_on, off) in zip(perf.line, perf.keys, strict=True)]
    summary = audit.summary(audit.audit(out["radiated"], FS, notes_))
    return {
        "name": name,
        "who": who,
        "seed": seed,
        "y": study.to48(out["radiated"]) if seed == 1 else None,
        "audit": summary,
    }


def _write(path: Path, x: np.ndarray, gain: float) -> None:
    import soundfile as sf
    from scipy import signal

    x = signal.sosfilt(
        signal.butter(2, 20 / (common.FS / 2), "highpass", output="sos"), np.asarray(x, dtype=float)
    )
    fade = int(0.02 * common.FS)
    x[:fade] *= np.linspace(0, 1, fade)
    x[-fade:] *= np.linspace(1, 0, fade)
    sf.write(path, (x * gain).astype(np.float32), common.FS)


def listen(workers: int) -> None:
    """Each phrase as played today (``_today``) and with the soft end (``_soft``), seed 1, at ONE
    gain per phrase (today's take at -20 LUFS): the files keep their levels against each other, so
    the soft end is heard as softer. Screened by the audit over three seeds."""
    LISTEN.mkdir(parents=True, exist_ok=True)
    cl.tune(verbose=False)
    jobs = [(n, w, s) for n in phrases() for w in PLAYERS for s in SEEDS]
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_listen_job, jobs, chunksize=1))
    got = {(r["name"], r["who"]): r["y"] for r in rows if r["y"] is not None}
    screen = {}
    for name in phrases():
        g = common.loudness_gain(got[(name, "today")])
        for who in PLAYERS:
            _write(LISTEN / f"{name}_{who}.wav", got[(name, who)], g)
        screen[name] = {
            who: [r["audit"] for r in rows if r["name"] == name and r["who"] == who]
            for who in PLAYERS
        }
    (OUT / "listen.json").write_text(
        json.dumps(screen, indent=1, default=str) + "\n", encoding="utf-8", newline="\n"
    )
    for name, s in screen.items():
        for who, aud in s.items():
            print(f"{name:28} {who:6} " + " | ".join(json.dumps(a, default=str)[:140] for a in aud))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument(
        "step", choices=("notes", "notes-table", "slurs", "slurs-table", "range", "listen")
    )
    ap.add_argument("--workers", type=int, default=14)
    a = ap.parse_args()
    if a.step == "notes":
        notes(a.workers)
    elif a.step == "notes-table":
        notes_table()
    elif a.step == "slurs":
        slurs(a.workers)
    elif a.step == "slurs-table":
        slurs_table()
    elif a.step == "range":
        range_()
    else:
        listen(a.workers)


if __name__ == "__main__":
    main()
