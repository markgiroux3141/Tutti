# ruff: noqa: E501  (the tables' prints)
"""K. 622's printed passages with the player's fitted marks and the practised crossing, each beside
the take as it has been (docs/woodwind/CLARINET_DEEP_REED_PLAN.md, C-017).

The user (2026-12-14, on the break's and the marks' listening sets: "the listen files sound good"):
"do any of these articulations apply to our mozart clips? If so we should regenerate so I can hear
them". What applies to these bars as printed:

- the practised crossing (``clarinet_player``'s habits) at every slur into another register;
- the fitted staccato on the printed dots (55 % of the note; the takes had 45 %);
- the fitted non legato on every unmarked note (a 29 ms gap whatever the note's length, a fast note
  keeping 80 % as before; the takes had 80-88 % of the note in the Allegro and the Rondo, 92 % in the
  Adagio: so eighths and longer notes are held longer, sixteenths are as they were).

Unchanged: the notes, the tempi, the dynamics and hairpins, the slurs' last notes (70 %), the portato
(already Pamies-Vila's 37 ms), the Adagio's trill (period practice: from the upper note, accelerating;
its 4.2-6.7 cycles a second bracket the recorded player's 5.75), the grace notes. Not printed in these
bars: accents, sforzando, forte-piano, flutter, staccatissimo.

    uv run python scripts/woodwind/clarinet_k622_marks.py [--jobs 10]

Writes reports/woodwind/mozart_k622/marks/ (screen.json; listen/: seed 1 of each passage, ``_before``
and ``_marks``, -20 LUFS). Three seeds are screened: the pitch check, the audit, the joins' holes.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import clarinet_break as br  # noqa: E402
import clarinet_k622_gentle as g  # noqa: E402
import clarinet_mozart_k622 as k  # noqa: E402

from tutti.core import common  # noqa: E402
from tutti.woodwind import air, audit, study  # noqa: E402
from tutti.woodwind import clarinet as cl  # noqa: E402
from tutti.woodwind import clarinet_player as cp  # noqa: E402

OUT = study.ROOT / k.NAME / "marks"
LISTEN = OUT / "listen"
ORDER = ("I_b57-64", "I_b134-140", "II_b1-8", "II_b43-51", "II_b92-98", "III_b0-8")
SEEDS = (1, 2, 3)


def played_of(key: str, marks: bool) -> list[k.Played]:
    k.RELEASE, k.SWELLS, k.MARKS = "tongue", False, marks
    return k.perform(key)


def _job(job: tuple) -> dict:
    key, seed, marks = job
    k.use_clarinet("now")
    geo = cl.tune(verbose=False)
    played = played_of(key, marks)
    ev = k.events(played)
    seconds = max(e.t_s for e in ev) + 0.6
    ctl = cl.perform(ev, seconds, seed=seed, law="players", releases=k.breath_ends(played, key))
    ctl = k.with_dynamics(ctl, played, key, "breath")
    if marks:
        ctl = cp.crossings(ctl, ev, seconds, seed, cp.PLAIN)
    out = cl.simulate(geo, ctl)
    y = study.to48(out["radiated"])
    notes = [(q.midi, q.t_s, q.t_s + q.dur_s) for q in played if q.dur_s > 0.08]
    summary = audit.summary(audit.audit(out["radiated"], air.FS_SIM, notes))
    rows = k.check(played, out["mouthpiece"])
    phr: list[list[k.Played]] = []
    for q in played:  # the printed slurs: a note and those slurred on from it
        if q.slurred_in and phr:
            phr[-1].append(q)
        else:
            phr.append([q])
    env = g.envelope(y, common.FS, min(air.hz(q.midi) for q in played))
    joined = g.joins(env, common.FS, phr)
    if seed == SEEDS[0]:
        n = ORDER.index(key) + 1
        br._write(LISTEN / f"{n}_k622_{key}_{'marks' if marks else 'before'}.wav", y)
    return {
        "key": key, "seed": seed, "marks": marks, "seconds": round(seconds, 1), "notes": len(rows),
        "in_tune": sum(r["result"] == "ok" for r in rows), "not_ok": [r for r in rows if r["result"] != "ok"],
        "cents_abs_median": float(np.median([abs(r["cents"]) for r in rows if "cents" in r])),
        "audit": summary, "joins": len(joined), "holes": [j for j in joined if j["hole_db"] < g.HOLE_DB],
    }  # fmt: skip


def what_changes(key: str) -> dict:
    """Per passage: the dotted notes, the unmarked notes whose length moves (and by how much), the
    slurs into another register (the crossing's), the wide leaps down (the tongue's brush)."""
    a, b = played_of(key, False), played_of(key, True)
    dots = sum("." in m for bar in k.PASSAGES[key].bars for _p, _n, m in bar)
    moved = [
        (1e3 * (q.dur_s - p.dur_s))
        for p, q in zip(a, b, strict=True)
        if abs(q.dur_s - p.dur_s) > 1e-6
    ]
    slurs = cp.slurs(k.events(b))
    kinds = [cp.crossing(x, y) for _t, x, y in slurs]
    return {
        "notes": len(a), "dots": dots, "lengths_moved": len(moved),
        "longer_ms_median": round(float(np.median(moved)), 0) if moved else 0.0,
        "slurs": len(slurs), "across_the_break": kinds.count("break"), "between_the_vents": kinds.count("vents"),
        "brushed_leaps": sum(cp.leap_down(x, y, cp.PLAIN.leap_dab_semitones) for _t, x, y in slurs),
    }  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--jobs", type=int, default=10)
    a = ap.parse_args()
    cl.tune(verbose=False)
    import shutil

    if LISTEN.exists():
        shutil.rmtree(LISTEN)
    LISTEN.mkdir(parents=True)
    changes = {key: what_changes(key) for key in ORDER}
    want = [(key, seed, marks) for key in ORDER for seed in SEEDS for marks in (False, True)]
    with ProcessPoolExecutor(a.jobs) as ex:
        rows = list(ex.map(_job, want))
    (OUT / "screen.json").write_text(
        json.dumps({"changes": changes, "takes": rows}, indent=1), encoding="utf-8", newline="\n"
    )
    print("per passage: what the marks change")
    for key, c in changes.items():
        print(f"   {key:11s} {c['notes']:3d} notes | dots {c['dots']} | lengths moved {c['lengths_moved']} (median {c['longer_ms_median']:+.0f} ms) | "
              f"slurs {c['slurs']}: across the break {c['across_the_break']}, between the vents {c['between_the_vents']}, brushed leaps {c['brushed_leaps']}")  # fmt: skip
    print(
        "per passage over three seeds, before -> with the marks: notes in tune | audit faults | median abs cents | holes at slurs"
    )
    for key in ORDER:
        cells = []
        for marks in (False, True):
            sel = [r for r in rows if r["key"] == key and r["marks"] == marks]
            cells.append(f"{sum(r['in_tune'] for r in sel)} of {sum(r['notes'] for r in sel)} | {sum(r['audit'].get('notes_faulted', 0) for r in sel)} | "
                         f"{np.median([r['cents_abs_median'] for r in sel]):.1f} | {sum(len(r['holes']) for r in sel)} of {sum(r['joins'] for r in sel)}")  # fmt: skip
        print(f"   {key:11s} {cells[0]}  ->  {cells[1]}")
    for r in rows:
        for bad in r["not_ok"]:
            print(
                f"   not ok: {r['key']} seed {r['seed']} marks {r['marks']}: bar {bad['bar']} {bad['written_a']} {bad['result']} {bad.get('cents', '')}"
            )
        if r["marks"]:
            for j in r["holes"]:
                print(
                    f"   hole left: {r['key']} seed {r['seed']}: bar {j['bar']} {j['from']} -> {j['to']} {j['hole_db']} dB, {j['under_ms']} ms"
                )
    print(f"done -> {LISTEN}")


if __name__ == "__main__":
    main()
