# ruff: noqa: E501  (the tables' prints)
"""The oboe's tube refitted to the deep reed's played pitch (docs/woodwind/OBOE_DEEP_REED_PLAN.md
"The tube"): the loop that designed the oboe (``oboe_design_study.run_converge``: play every note,
move each note's resonance target by its played error, refit the tube on its input impedance),
with the deep reed as the player. The bassoon needed the same (LEDGER B-207: the pitch follows the
tube's peak, so the tube is refitted to the damped lip).

The main oboe's tube was designed around the lumped reed, which pulls each note by its own
amount (the frozen tube's resonances sit +50 c at A#3 and C4, +80..+100 c at G5-B5, and the lumped
reed with its per-note embouchure pulls them down). The deep reed plays near the resonance, so
those notes are sharp at every embouchure. Nothing in the instrument changes: the refitted tube is
a file in reports/woodwind/oboe/deep_reed/tubes/ that ``oboe_shell_play.py --tube`` reads.

Each note is tuned at its home embouchure, lips at 5 mm. The first homes (``--homes window``,
the tubes ds-a, ds-b): the pad at 3-7 mm where the note is whole there, else at 5-9 mm; a note's
pitch the median over a 3 x 3 window of lip force and breath. Those maps' starts were kicked by a
numerical blast (LEDGER O-165); from clean starts the note's region is wide only at one place of
the pad per register (O-166), so the homes are those places (``--homes region``, the default:
``HOME_PAD_MM``), and a note's pitch is the median over every whole note of a 6 x 6 grid of lip
force and breath: the in-tune notes then sit in the middle of the region, away from its edges.

    uv run python scripts/woodwind/oboe_shell_tune.py played [--tube NAME]     # the survey
    uv run python scripts/woodwind/oboe_shell_tune.py tune --name ds-c --start ds-b3 --iters 4
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import oboe_shell_play as osp  # noqa: E402

from tutti.woodwind import oboe as ob  # noqa: E402
from tutti.woodwind import oboe_design as od  # noqa: E402

OUT = osp.OUT
TUBES = OUT / "tubes"
# the home embouchures, lips at 5 mm (design: chosen from the maps, O-161 / O-163): the pad, the
# forces per lip (N), in the order tried
HOMES = (("pad3-7_c1.4e5", (2.2, 2.4, 2.6)), ("pad5-9_c1.4e5", (2.0, 2.4, 2.8)))
BREATHS_PA = (5e3, 6e3, 7e3)
MIN_WHOLE = 5  # of the window's 9: a note is at home where at least this many are whole notes
# The region homes: the pad's place (mm from the tip) where each note's whole-note region is
# widest from clean starts. design: chosen from the clean map's counts (reports/woodwind/oboe/
# deep_reed/README.md, O-166): the low register near the tip, the top further back.
HOME_PAD_MM = {"A#3": 0.5, "B3": 0.5, "C4": 0.5, "C#4": 1, "D4": 1, "D#4": 1, "E4": 1, "F4": 2,
               "F#4": 2, "G4": 2, "G#4": 3, "A4": 3, "A#4": 3, "B4": 3, "C5": 3, "C#5": 3, "D5": 3,
               "D#5": 3, "E5": 3, "F5": 3, "F#5": 4, "G5": 4, "G#5": 4, "A5": 4, "A#5": 5, "B5": 5,
               "C6": 5}  # fmt: skip
# (G#4, A4 at 3 mm and G#5, A5 at 4 mm, one step from their widest: at 2 and 5 mm the tube's fit
# left their octaves 37-49 c wide, ds-c; both places are regions without another regime)


def home_variant(note: str) -> str:
    a = HOME_PAD_MM[note]
    return f"pad{a:g}-{a + 4:g}_c1.4e5"


REGION_FORCES_N = (2.0, 2.2, 2.4, 2.6, 2.8, 3.0)
REGION_BREATHS_PA = (3e3, 4e3, 5e3, 6e3, 7e3, 8e3)
REGION_MIN_WHOLE = 3
HOMES_KIND = "region"
STEP = 0.8  # each round moves a note's target by this share of its played error (the study's)
MAX_STEP_C = 40.0
DUR_S = 1.0
# the fit's steps per round (numerical: a round's fit left to converge ran past 20 minutes at the
# bounds; the next round refits anyway)
MAX_NFEV = 25


# The single-note experiment's reed for every note (LEDGER O-172, O-173; ``--homes note``): the
# light long lip contact, 0.05 cm3 at the reed's top, 8 substeps, each run tongued with the breath
# 50 % higher behind the tongue. design: chosen on D4 by the harmonics and the user's ear.
NOTE_SETUP = {"variant": "pad2-10_c35000", "lump_m3": 5e-8, "var": {"substeps": 8}, "accent": 0.5,
              "noise": 0.0, "lip_mm": 5.0, "blade": None}  # fmt: skip
NOTE_FORCES_N = (2.0, 2.2, 2.4, 2.6, 2.8, 3.0)
NOTE_BREATHS_PA = (2e3, 3e3, 4e3, 5e3, 6e3, 7e3)


def played_note(tube: str | None, jobs: int, setups: dict | None = None) -> dict:
    """The same with ``oboe_shell_note``'s runs (``NOTE_SETUP``, or a note's own in ``setups``)."""
    import oboe_shell_note as osn

    notes = [ob.name_of(m) for m in ob.NOTES]
    jobs_ = [NOTE_SETUP | (setups or {}).get(n, {}) | {"note": n, "force_n": f, "pm_pa": p, "tube": tube}
             for n in notes for f in NOTE_FORCES_N for p in NOTE_BREATHS_PA]  # fmt: skip
    rows = osn.run(jobs_, jobs)
    out: dict = {}
    for n in notes:
        rs = [r for r in rows if r["note"] == n and "error" not in r]
        ws = [r for r in rs if r.get("state") == "note" and r.get("whole")]
        cs = [r["cents"] for r in ws]
        hi = sum(1 for r in rs if r.get("state") not in ("note", "silent"))
        lv = [r["level_db"] for r in ws]
        row = {"variant": rs[0]["variant"] if rs else None, "whole": len(cs), "other": hi,
               "range_db": float(max(lv) - min(lv)) if lv else None}  # fmt: skip
        if len(cs) < REGION_MIN_WHOLE:
            out[n] = row | {"cents": None, "spread_c": None}
        else:
            out[n] = row | {"cents": float(np.median(cs)), "spread_c": float(max(cs) - min(cs))}
    return out


def played(tube: str | None, jobs: int) -> dict:
    """{note: {"cents", "variant", "whole", "spread_c"}} at each note's home (cents None: no
    home plays it)."""
    notes = [ob.name_of(m) for m in ob.NOTES]
    opts = {"tube": tube}
    if HOMES_KIND == "note":
        return played_note(tube, jobs)
    if HOMES_KIND == "region":
        return played_region(tube, jobs)
    jobs_ = [(n, f, p, v, osp.LIP_X_MM, DUR_S, 0, None, opts)
             for n in notes for v, fs in HOMES for f in fs for p in BREATHS_PA]  # fmt: skip
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(osp.one, jobs_, chunksize=4))
    out: dict = {}
    for n in notes:
        best = None
        for v, _ in HOMES:
            cs = [r["cents"] for r in rows if r["note"] == n and r["variant"] == v
                  and r.get("state") == "note" and r.get("whole")]  # fmt: skip
            if len(cs) >= MIN_WHOLE:
                best = (v, cs)
                break
            if len(cs) >= 2 and (best is None or len(cs) > len(best[1])):
                best = (v, cs)
        if best is None:
            out[n] = {"cents": None, "variant": None, "whole": 0, "spread_c": None}
        else:
            out[n] = {"cents": float(np.median(best[1])), "variant": best[0], "whole": len(best[1]),
                      "spread_c": float(max(best[1]) - min(best[1]))}  # fmt: skip
    return out


def played_region(tube: str | None, jobs: int) -> dict:
    """The same, at the region homes: the median over the home's whole notes."""
    notes = [ob.name_of(m) for m in ob.NOTES]
    jobs_ = [(n, f, p, home_variant(n), osp.LIP_X_MM, DUR_S, 0, None, {"tube": tube})
             for n in notes for f in REGION_FORCES_N for p in REGION_BREATHS_PA]  # fmt: skip
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(osp.one, jobs_, chunksize=4))
    out: dict = {}
    for n in notes:
        rs = [r for r in rows if r["note"] == n and "error" not in r]
        cs = [r["cents"] for r in rs if r.get("state") == "note" and r.get("whole")]
        hi = sum(1 for r in rs if r.get("state") not in ("note", "silent"))
        var = home_variant(n)
        if len(cs) < REGION_MIN_WHOLE:
            out[n] = {
                "cents": None,
                "variant": var,
                "whole": len(cs),
                "spread_c": None,
                "other": hi,
            }
        else:
            out[n] = {"cents": float(np.median(cs)), "variant": var, "whole": len(cs),
                      "spread_c": float(max(cs) - min(cs)), "other": hi}  # fmt: skip
    return out


def show(pl: dict) -> tuple[float, int, int]:
    cs = [v["cents"] for v in pl.values() if v["cents"] is not None]
    rms = float(np.sqrt(np.mean(np.square(cs)))) if cs else float("nan")
    within = sum(1 for c in cs if abs(c) <= 15)
    if HOMES_KIND in ("region", "note"):
        print(
            " ".join(
                f"{n}:{'-' if v['cents'] is None else format(v['cents'], '+.0f')}/{v['whole']}/{v['other']}"
                for n, v in pl.items()
            )
        )
        print(f"  (cents / whole notes / other regimes, of {len(REGION_FORCES_N) * len(REGION_BREATHS_PA)}) "
              f"{len(cs)} of {len(pl)} at home, rms {rms:.1f} c, {within} within 15 c")  # fmt: skip
        return rms, len(cs), within
    print(" ".join(f"{n}:{'-' if v['cents'] is None else format(v['cents'], '+.0f')}{'' if v['variant'] is None else ('a' if v['variant'].startswith('pad3') else 'b')}"
                   for n, v in pl.items()))  # fmt: skip
    print(
        f"  {len(cs)} of {len(pl)} at home, rms {rms:.1f} c, {within} within 15 c (a: pad 3-7, b: pad 5-9)"
    )
    return rms, len(cs), within


def save(name: str, u: np.ndarray, targets: dict, extra: dict) -> None:
    TUBES.mkdir(parents=True, exist_ok=True)
    doc = {"u": [float(x) for x in u], "targets_c": {str(k): round(float(v), 2) for k, v in targets.items()},
           "source": "design: optimized (oboe_shell_tune.py: oboe_design.design on the main oboe, the "
                     "targets moved by the deep reed's played pitch at each note's home embouchure)"} | extra  # fmt: skip
    (TUBES / f"{name}.json").write_text(json.dumps(doc, indent=1), encoding="utf-8", newline="\n")


# The passive second resonance's targets in a refit (cents re twice the first). None: 0 for every
# note, ``oboe_design.design``'s default (the rounds ds-*, dn-a*). A number: every note keeps the
# main tube's own, and the first register's are at least this sharp. Why: on the deep reed a
# note's playable width follows it (G4: +46 c, 61 of 121 whole notes on the main tube; +13 c, 25
# on dn-a2, whose refit pulled it to 0; LEDGER O-174).
HARM2_MIN_C: float | None = None


def harm2_targets(base, u_main: np.ndarray) -> dict | None:
    if HARM2_MIN_C is None:
        return None
    pas = od.passive(od.from_vector(u_main, base))
    out = {}
    for m in ob.NOTES:
        h = pas[m].harm2_c
        if h is None:
            out[m] = None
        elif od.register(m) == 1:
            out[m] = max(float(h), HARM2_MIN_C)
        else:
            out[m] = float(h)
    return out


def tune(name: str, iters: int, jobs: int, start: str | None) -> None:
    base = od.main_oboe()
    cfg = json.loads(Path(od.MAIN_CONFIG).read_text(encoding="utf-8"))
    h2 = harm2_targets(base, np.asarray(cfg["tube"]["u"], float))
    if start:
        u = np.asarray(
            json.loads((TUBES / f"{start}.json").read_text(encoding="utf-8"))["u"], float
        )
    else:
        u = np.asarray(cfg["tube"]["u"], float)
    log = []
    best = None
    tube = start
    t0 = time.perf_counter()
    for it in range(iters + 1):
        geo = od.from_vector(u, base)
        pas = od.passive(geo)
        pl = played(tube, jobs)
        print(
            f"\n{name} round {it} ({tube or 'the main tube'}), {time.perf_counter() - t0:.0f} s",
            flush=True,
        )
        rms, n_home, within = show(pl)
        log.append({"round": it, "tube": tube, "rms_c": rms, "at_home": n_home, "within_15": within,
                    "played": pl, "passive_c": {ob.name_of(m): pas[m].played_c for m in ob.NOTES},
                    "harm2_c": {ob.name_of(m): pas[m].harm2_c for m in ob.NOTES},
                    "wrong_ratio": {ob.name_of(m): pas[m].wrong_ratio for m in ob.NOTES}})  # fmt: skip
        score = (-(within), rms + 5.0 * (len(pl) - n_home))
        if best is None or score < best[0]:
            best = (score, it, u.copy(), tube)
        (OUT / f"tune_{name}.json").write_text(
            json.dumps(log, indent=1), encoding="utf-8", newline="\n"
        )
        if it == iters:
            break
        targets = {}
        for m in ob.NOTES:
            now = pas[m].played_c
            c = pl[ob.name_of(m)]["cents"]
            if now is None:
                targets[m] = 0.0
            elif c is None:
                targets[m] = now
            else:
                targets[m] = now - STEP * float(np.clip(c, -MAX_STEP_C, MAX_STEP_C))
        _, u = od.design(base, targets, u0=u, verbose=False, max_nfev=MAX_NFEV, harm2_c=h2)
        tube = f"{name}{it + 1}"
        save(
            tube, u, targets, {"round": it + 1, "from": start or "main", "harm2_min_c": HARM2_MIN_C}
        )
        print(f"  refitted -> {tube}: |u| max {float(np.max(np.abs(u))):.3f}, at a bound: "
              f"{int(np.sum(np.abs(u) > 0.999))} of {u.size}", flush=True)  # fmt: skip
    print(f"\nbest: round {best[1]} ({best[3] or 'the main tube'})")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("played", "tune"))
    ap.add_argument("--tube", default=None)
    ap.add_argument("--name", default="ds-a")
    ap.add_argument("--iters", type=int, default=5)
    ap.add_argument("--start", default=None)
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--homes", choices=("region", "window", "note"), default="region")
    ap.add_argument("--harm2-min", type=float, default=None, help="see HARM2_MIN_C")
    ap.add_argument("--wrong-max", type=float, default=None,
                    help="the first register's octave resonance re the note's, at most (oboe_design.WRONG_MAX[1], 2.0)")  # fmt: skip
    a = ap.parse_args()
    global HOMES_KIND, HARM2_MIN_C
    HOMES_KIND = a.homes
    HARM2_MIN_C = a.harm2_min
    if a.wrong_max is not None:  # the fit runs in this process
        od.WRONG_MAX = od.WRONG_MAX | {1: a.wrong_max}
    if a.cmd == "played":
        show(played(a.tube, a.jobs))
    else:
        tune(a.name, a.iters, a.jobs, a.start)


if __name__ == "__main__":
    main()
