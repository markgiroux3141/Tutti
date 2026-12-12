"""The tube refitted to the damped lip's played pitch (docs/woodwind/double_reed/LEDGER.md B-209
on): the maker's loop of the tuning study (bassoon_tune.fit_tube, tuning/README.md T2) with the
lip that follows the reed (bassoon_lip_follow.py) as the player. Each note keeps one embouchure,
chosen for holding its note, not for its pitch; the tube's bocal, reed seat and provisional holes
move until that embouchure plays in tune. The damped lip's pull (played minus the tube's passive
peak) stays put from tube to tube (B-209), which is what the loop needs.

A tube is reports/woodwind/bassoon/lip_follow/tubes/lip-<name>.json ({"source", "spec",
"embouchure", "fit", ...}); ``bassoon_lip_follow.py onset --tube lip-<name>`` plays on it. No
default is touched: the tuned instrument (config/woodwind/bassoon_tuned.json) is where it starts.

    uv run python scripts/woodwind/bassoon_lip_tune.py emb --tube tuned       # the embouchures
    uv run python scripts/woodwind/bassoon_lip_tune.py loop --start tuned --name r --rounds 3
    uv run python scripts/woodwind/bassoon_lip_tune.py report --tube lip-r3   # played cents
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import bassoon_b3 as b3  # noqa: E402
import bassoon_lip_follow as lf  # noqa: E402
import bassoon_tune as bt  # noqa: E402

from tutti.woodwind import bassoon_tuned as btd  # noqa: E402

OUT = lf.OUT
TUBES = OUT / "tubes"
PUMPS = ROOT / "reports/woodwind/bassoon/tuning/pumps.json"
LOW = ["A#1", "B1", "C2", "C#2", "D2", "D#2", "E2", "F2", "F#2", "G2", "G#2", "A2", "A#2", "B2",
       "C3", "C#3", "D3", "D#3", "E3", "F3"]  # fmt: skip
LIKE = "pad3-11_c1.4e5_Fx"  # B-203's pad at a share of the note's pp lip force
MAX_CENTS = 150.0  # a whole note further than this from its nominal is another state
FX_CENTRE = 0.8  # the middle of the lip forces the grids ran (B-206, B-208)
# the loosened fit (--all-holes, --hole-x, --bocal): design: optimized, past the replica's bounds
# hold_ht: the chimneys held at their start ("measured": Petersen's Table II holes', whose
# shortening cost lip-s2 its 4-8 kHz, B-216; "all": every hole's)
LOOSE = {"all_holes": False, "hole_x": 1.0, "hold_ht": None}
SOURCE = ("design: optimized (played pitch with the damped lip, bassoon_lip_follow.py's pad 3-11 "
          "mm behind the tip at Gazengel 2007's 1.4e5 Pa s/m, one embouchure a note; the maker's "
          "loop of scripts/woodwind/bassoon_tune.py on the tuned instrument's bocal, reed seat and "
          "provisional holes; scripts/woodwind/bassoon_lip_tune.py)")  # fmt: skip


def spec_of(tube: str) -> dict:
    if tube == "tuned":
        return btd.load()["spec"]
    return json.loads((TUBES / f"{tube}.json").read_text(encoding="utf-8"))["spec"]


def _fx(variant: str) -> float:
    return float(variant.split("Fx")[1].split("_")[0])


def rows_of(data: dict, note: str, tube: str, like: str = LIKE) -> dict[tuple[str, int], dict]:
    """{(variant, breath Pa): the tongued row} of a note on a tube."""
    pre = lf.key_of(note, "", tube)
    out = {}
    for key, rows in data.items():
        if key.startswith(pre) and like in key[len(pre) :]:
            for r in rows:
                if r.get("tongue") and "error" not in r:
                    out[(key[len(pre) :], round(r["pm_pa"]))] = r
    return out


def _whole(r: dict | None) -> bool:
    return bool(r and r.get("whole") and r.get("cents") is not None
                and abs(r["cents"]) <= MAX_CENTS)  # fmt: skip


def choose_embouchures(tube: str, notes: list[str]) -> dict[str, dict]:
    """Per note the embouchure that holds its note best on ``tube``'s grid, whatever its pitch:
    the whole note with the most whole-note neighbours (the next lip force at the same breath, the
    next breath at the same force), then a clean screen, then the lip force nearest the grid's
    middle, then the louder."""
    data = json.loads((OUT / "onset.json").read_text(encoding="utf-8"))
    out = {}
    for n in notes:
        rows = rows_of(data, n, tube)
        fxs = sorted({_fx(v) for v, _ in rows})
        pms = sorted({p for _, p in rows})
        by = {(_fx(v), p): (v, r) for (v, p), r in rows.items()}
        best = None
        for (fx, pm), (v, r) in by.items():
            if not _whole(r):
                continue
            i, j = fxs.index(fx), pms.index(pm)
            nb = [(fxs[k], pm) for k in (i - 1, i + 1) if 0 <= k < len(fxs)]
            nb += [(fx, pms[k]) for k in (j - 1, j + 1) if 0 <= k < len(pms)]
            n_ok = sum(_whole(by.get(q, (None, None))[1]) for q in nb)
            scr = r.get("screen", "")
            clean = "squeak" not in scr and "warble" not in scr and "in-between" not in scr
            score = (n_ok, clean, -abs(fx - FX_CENTRE), r["level_db"])
            if best is None or score > best[0]:
                best = (score, {"variant": v, "pm_pa": float(pm), "lip_n": r.get("lip_n"),
                                "cents_on_start": r["cents"], "whole_neighbours": n_ok,
                                "screen": scr})  # fmt: skip
        if best:
            out[n] = best[1]
    return out


def measure(tube: str, emb: dict[str, dict]) -> dict[str, dict]:
    """Each note's played cents at its embouchure on ``tube`` (onset.json), its passive peak there
    (chimneys on, the tube's reed seat) and the pull; None where it didn't hold a whole note."""
    data = json.loads((OUT / "onset.json").read_text(encoding="utf-8"))
    pumps = json.loads(PUMPS.read_text(encoding="utf-8"))
    spec = spec_of(tube)
    notes = list(emb)
    played = {}
    for n in notes:
        r = rows_of(data, n, tube).get((emb[n]["variant"], round(emb[n]["pm_pa"])))
        played[n] = r
    f_ref = {n: b3.hz(b3.midi(n)) * 2 ** (played[n]["cents"] / 1200)
             for n in notes if _whole(played[n])}  # fmt: skip
    tp = bt.target_peaks(spec, notes, f_ref, pumps)
    out = {}
    for n in notes:
        r = played[n]
        ok = _whole(r)
        out[n] = {"played_c": r["cents"] if ok else None, "peak_c": tp[n]["cents_re_nom"],
                  "pull_c": r["cents"] - tp[n]["cents_re_nom"] if ok else None,
                  "regimes": (r or {}).get("regimes"), "level_db": (r or {}).get("level_db"),
                  "screen": (r or {}).get("screen", "not run" if r is None else "")}  # fmt: skip
    return out


def pulls_filled(meas: dict[str, dict], fallback: dict[str, float] | None) -> dict[str, float]:
    """The pull per note: measured, else the last round's, else its neighbours' (by semitone)."""
    have = {n: m["pull_c"] for n, m in meas.items() if m["pull_c"] is not None}
    ms = np.array([b3.midi(n) for n in have])
    vs = np.array(list(have.values()))
    order = np.argsort(ms)
    out = {}
    for n in meas:
        if n in have:
            out[n] = float(have[n])
        elif fallback and n in fallback:
            out[n] = float(fallback[n])
        else:
            out[n] = float(np.interp(b3.midi(n), ms[order], vs[order]))
    return out


def _c(v: float | None) -> str:
    return "   -- " if v is None else f"{v:+6.0f}"


def show(tube: str, meas: dict[str, dict], emb: dict[str, dict]) -> dict:
    cs = [m["played_c"] for m in meas.values() if m["played_c"] is not None]
    n_in = sum(abs(c) <= lf.IN_TUNE_C for c in cs)
    rms = float(np.sqrt(np.mean(np.square(cs)))) if cs else float("nan")
    print(f"{tube}: {len(cs)} of {len(meas)} hold a whole note, {n_in} within "
          f"{lf.IN_TUNE_C:g} c, rms {rms:.1f} c")  # fmt: skip
    print("note variant                   kPa | played   peak   pull | screen")
    for n, m in meas.items():
        e = emb[n]
        print(f"{n:4} {e['variant']:25} {e['pm_pa'] / 1e3:3.1f} | {_c(m['played_c'])} "
              f"{_c(m['peak_c'])} {_c(m['pull_c'])} | {m['screen'][:60]}")  # fmt: skip
    return {"whole": len(cs), "in_tune": n_in, "rms_c": rms}


def replay(tube: str, emb: dict[str, dict], jobs: int, dur_s: float = 1.5) -> None:
    pts = [(n, e["variant"], e["pm_pa"]) for n, e in emb.items()]
    lf.onset([], [], [], dur_s, jobs, True, tube, pts, False)


def write_tube(name: str, spec: dict, emb: dict, extra: dict) -> Path:
    TUBES.mkdir(parents=True, exist_ok=True)
    path = TUBES / f"{name}.json"
    text = json.dumps({"source": SOURCE, "spec": spec, "embouchure": emb, **extra}, indent=1,
                      default=float)  # fmt: skip
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text + "\n")
    return path


def fit_step(tube: str, new: str, pulls: dict[str, float], emb: dict, tier: str) -> None:
    """One fit: ``tube``'s spec moved so each note's peak sits at its nominal less its pull;
    written as tubes/<new>.json (kept if it is already there from the same start and pulls)."""
    path = TUBES / f"{new}.json"
    if path.exists():
        old = json.loads(path.read_text(encoding="utf-8"))
        used = old.get("pulls_used_c", {})
        same = all(abs(used.get(n, 1e9) - p) < 0.05 for n, p in pulls.items())
        if old.get("start") == tube and old.get("tier") == tier and same:
            print(f"\n{new}: the stored fit (the same start, tier and pulls)", flush=True)
            return
    pumps = json.loads(PUMPS.read_text(encoding="utf-8"))
    spec0 = spec_of(tube)
    targets = {n: b3.hz(b3.midi(n)) * 2 ** (-p / 1200) for n, p in pulls.items()}
    holes = None
    if LOOSE["all_holes"]:  # the measured holes too (the user, 2026-12-11: any geometry may move)
        holes = sorted(set().union(*(bt.fractions(n, spec0) for n in targets)) - {0})
    params = bt.free_params(tier, list(targets), spec0, holes)
    if LOOSE["hole_x"] != 1.0:  # the holes' bounds wider by this factor each way
        w = float(np.log(LOOSE["hole_x"]))
        params = [replace(q, lo=q.lo - w, hi=q.hi + w) if q.name[:2] in ("hb", "ht") else q
                  for q in params]  # fmt: skip
    if LOOSE["hold_ht"]:

        def held(q) -> bool:
            if not q.name.startswith("ht:"):
                return False
            src = bt.bn.HOLES[int(q.name[3:])].source
            return LOOSE["hold_ht"] == "all" or src.startswith("Petersen 2021 Table II")

        params = [q for q in params if not held(q)]
    fit = bt.fit_tube(targets, pumps, params, spec0)
    print(f"\n{new} ({tier}, {len(params)} parameters): the peaks' rms miss "
          f"{fit['play_rms_c']:.1f} c, Petersen {fit['petersen_rms_c']:.1f} c, "
          f"{fit['nfev']} evaluations, {fit['elapsed_s']:.0f} s; bocal "
          f"{fit['spec'].get('bocal_dl_m', 0) * 1e3:+.1f} mm, Veq "
          f"{fit['spec'].get('veq_m3', float('nan')) * 1e6:.2f} cm3, bell "
          f"{fit['spec'].get('bell_dl_m', 0) * 1e3:+.1f} mm", flush=True)  # fmt: skip
    worst = sorted(fit["play_resid_c"].items(), key=lambda kv: -abs(kv[1]))[:6]
    print("  the peaks furthest from their targets: "
          + ", ".join(f"{n} {c:+.0f} c" for n, c in worst), flush=True)  # fmt: skip
    kept = {q: fit[q] for q in ("play_resid_c", "play_rms_c", "petersen_rms_c", "params")}
    at_bound = [q.name for q, v in zip(params, fit["params"].values(), strict=True)
                if min(v - q.lo, q.hi - v) < 1e-3 * max(1.0, abs(q.hi - q.lo))]  # fmt: skip
    print("  at a bound: " + (" ".join(at_bound) or "none"), flush=True)
    loose = dict(LOOSE) | {"bocal_dl_mm": list(bt.BOCAL_DL_MM), "at_bound": at_bound}
    write_tube(new, fit["spec"], emb, {"start": tube, "tier": tier, "pulls_used_c": pulls,
                                       "fit": kept, "bounds": loose})  # fmt: skip


def loop(start: str, name: str, rounds: int, notes: list[str], tier: str, jobs: int,
         fit_only: bool = False, emb_from: str | None = None) -> None:  # fmt: skip
    """Fit, replay, re-measure, refit. Round k writes tubes/lip-<name><k>.json. ``fit_only``:
    the first fit alone (no plays). ``emb_from``: the tube whose grid chose the embouchures
    (default the start's); a note that doesn't hold on the start takes its pull from there."""
    emb = choose_embouchures(emb_from or start, notes)
    first = None
    if emb_from and emb_from != start:
        first = pulls_filled(measure(emb_from, emb), None)
    missing = [n for n in notes if n not in emb]
    if missing:
        print("no whole note on the start tube (left out of the fit):", " ".join(missing))
    tube, meas = start, None
    meas = measure(tube, emb)
    stats = show(tube, meas, emb)
    pulls = pulls_filled(meas, first)
    hist = [{"tube": tube, "stats": stats, "measured": meas}]
    for k in range(1, rounds + 1):
        new = f"lip-{name}{k}"
        fit_step(tube, new, pulls, emb, tier)
        if fit_only:
            return
        replay(new, emb, jobs)
        tube = new
        meas = measure(tube, emb)
        stats = show(tube, meas, emb)
        hist.append({"tube": tube, "stats": stats, "measured": meas})
        pulls = pulls_filled(meas, pulls)
        text = json.dumps({"start": start, "tier": tier, "rounds": hist}, indent=1, default=float)
        with open(TUBES / f"loop_{name}.json", "w", encoding="utf-8", newline="\n") as f:
            f.write(text + "\n")
        if stats["in_tune"] == len(meas):
            break


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("cmd", choices=["emb", "fit", "loop", "report", "replay"])
    ap.add_argument("--tube", default="tuned", help="emb / report / replay: the tube")
    ap.add_argument("--start", default="tuned", help="loop: the tube it starts from")
    ap.add_argument("--name", default="r", help="loop: round k is tubes/lip-<name><k>.json")
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--tier", default="holes", choices=["global", "holes", "bell"],
                    help="bell: only the bore's length past the last hole")  # fmt: skip
    ap.add_argument("--notes", nargs="+", default=LOW)
    ap.add_argument("--emb-from", default=None,
                    help="report / replay: the tube whose grid chose the embouchures (default: "
                    "the tube file's own, or the tube's grid)")  # fmt: skip
    ap.add_argument("--jobs", type=int, default=14)
    ap.add_argument("--all-holes", action="store_true",
                    help="fit / loop: free every open hole, the measured ones too")  # fmt: skip
    ap.add_argument("--hole-x", type=float, default=1.0,
                    help="fit / loop: the holes' bounds wider by this factor")  # fmt: skip
    ap.add_argument("--bocal", type=float, nargs=2, default=None, metavar=("LO_MM", "HI_MM"),
                    help="fit / loop: the bocal's change allowed (default -15 15)")  # fmt: skip
    ap.add_argument("--hold-chimneys", choices=["measured", "all"], default=None,
                    help="fit / loop: chimneys the fit may not move")  # fmt: skip
    a = ap.parse_args()
    LOOSE.update(all_holes=a.all_holes, hole_x=a.hole_x, hold_ht=a.hold_chimneys)
    if a.bocal:
        bt.BOCAL_DL_MM = tuple(a.bocal)
    if a.cmd in ("loop", "fit"):
        loop(a.start, a.name, a.rounds, a.notes, a.tier, a.jobs, a.cmd == "fit", a.emb_from)
        return
    path = TUBES / f"{a.tube}.json"
    if a.emb_from:
        emb = choose_embouchures(a.emb_from, a.notes)
    elif a.cmd != "emb" and path.exists():
        saved = json.loads(path.read_text(encoding="utf-8"))["embouchure"]
        emb = {n: saved[n] for n in a.notes if n in saved}
    else:
        emb = choose_embouchures(a.tube, a.notes)
    if a.cmd == "replay":
        replay(a.tube, emb, a.jobs)
    show(a.tube, measure(a.tube, emb), emb)


if __name__ == "__main__":
    main()
