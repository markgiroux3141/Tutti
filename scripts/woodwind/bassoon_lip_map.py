"""The damped lip's map with draws: the dynamics in tune and the tube's tone
(docs/woodwind/double_reed/LEDGER.md B-216 on; NEXT_STEPS "after the Rust port", steps 2 and 3).

A tongued run is one draw (B-215), so every point here is run several times in Rust, the k-th's
breath x (1 + k e-13). Rows hold numbers only (no clips): the state, the pitch, the radiated
level, the bands (bassoon_seal_vs_sphere.clip_bands' measure on the same clip) and the screen.
Written to reports/woodwind/bassoon/lip_follow/map/<tube>.json; a rerun skips what is there.

    uv run python scripts/woodwind/bassoon_lip_map.py hybrid               # tubes/lip-h*.json
    uv run python scripts/woodwind/bassoon_lip_map.py run --tube lip-s2 --notes C3 D3 \
        --fx 0.6 0.7 0.8 0.9 1.0 --breaths 2 3 4 5 6 [--draws 3] [--pad pad3-11_c1.4e5]
    uv run python scripts/woodwind/bassoon_lip_map.py run --tube lip-s2 --emb lip-s2 --draws 3
    uv run python scripts/woodwind/bassoon_lip_map.py run --points D3:pad3-11_c1.4e5_F2.9:4.5
    uv run python scripts/woodwind/bassoon_lip_map.py tone --tubes lip-r1 lip-s2 lip-h1 --emb lip-s2
    uv run python scripts/woodwind/bassoon_lip_map.py grid --tube lip-s2 --notes C3
    uv run python scripts/woodwind/bassoon_lip_map.py line --tube lip-s2 [--plan line.json]
    uv run python scripts/woodwind/bassoon_lip_map.py back --tube lip-t2 --lines line_lip-t2.json
    uv run python scripts/woodwind/bassoon_lip_map.py listen --tube lip-u1 --lines line_lip-u1.json

``hybrid``: lip-s2 with one group of its changes put back to lip-r1's (which of the loosened
levers costs the top, B-214's open question). ``tone``: the same embouchures on several tubes.
``grid``: a note's map (the pitch and level per lip force and breath). ``line``: per note the
in-tune line from soft to loud, read off the grid by interpolation (``--plan``: its points as a
list to run with draws). ``back``: the loud end with the pad further back (B-219). ``listen``: the
line by ear, soft / medium / loud per note beside TinySOL's pp and ff (lip_follow/listen_line/).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import bassoon_lip_follow as lf  # noqa: E402

OUT = lf.OUT / "map"
TUBES = lf.OUT / "tubes"
PAD = "pad3-11_c1.4e5"  # B-203's pad
MEASURED = (6, 7, 12, 15, 16, 24)  # Petersen 2021 Table II's holes that lip-s2 moved (B-214)
ALL_NOTES = ["A#1", "B1", "C2", "C#2", "D2", "D#2", "E2", "F2", "F#2", "G2", "G#2", "A2", "A#2",
             "B2", "C3", "C#3", "D3", "D#3", "E3", "F3", "F#3", "G3", "G#3", "A3", "A#3", "B3",
             "C4", "C#4"]  # fmt: skip
# the map's band: per lip force (x the note's pp force) the breaths (kPa) that can sound. Read off
# the pilot's full rectangle on C2, G2, C3, D3, A3 (lip-s2): under it silence, over it the reed
# blown shut; the firmer the lip, the lower the band
BAND = {1.2: (0.75, 3.0), 1.1: (1.0, 3.5), 1.0: (1.0, 4.0), 0.9: (1.5, 4.5), 0.8: (2.0, 5.5),
        0.7: (2.5, 6.0), 0.6: (3.0, 6.5), 0.5: (3.5, 7.0), 0.4: (4.0, 8.0)}  # fmt: skip
BREATHS_KPA = (0.75, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0)
FAULTS = ("squeak", "warble", "octave", "twelfth", "double", "off-pitch")  # describe.py's words
KEPT = ("whole", "regimes", "cents", "open_min", "closed", "prms_over_pm", "state", "final_rel",
        "lip_n", "elapsed_s")  # fmt: skip


def bands_of(clip: np.ndarray, note: str, fs: int) -> dict:
    """bassoon_seal_vs_sphere.clip_bands on an array (the sustain: 0.4 s to the end - 0.1 s)."""
    import bassoon_sphere as bs

    x = clip[int(0.4 * fs) : clip.size - int(0.1 * fs)]
    sp = bs.spectrum(x[:, None])[:, 0]
    f = np.fft.rfftfreq(x.size, 1 / fs)
    b = bs.bands(f, sp, bs.find_f0(f, sp, bs.f_nom(note)))
    return {k: round(float(b[k]["db"]), 1) for k in bs.NAMES}


def point(args: tuple) -> dict:
    """One draw of one point, measured in the worker."""
    note, variant, pm_pa, tube, k, dur = args
    import bassoon_onset_listen as ol

    from tutti.core.common import FS

    out = {"note": note, "variant": variant, "tube": tube, "pm_pa": pm_pa, "draw": k,
           "dur_s": dur}  # fmt: skip
    opts = {"audio": True, "tongue": True}
    r = lf.onset_one((variant, ("step", f"{tube}:{note}", pm_pa * (1 + k * lf.NUDGE), dur, opts)))
    if "error" in r:
        return out | {"error": r["error"]}
    out |= {q: r.get(q) for q in KEPT}
    x = np.asarray(r["radiated"], float)
    out["level_db"] = float(20 * np.log10(np.std(x[int(0.5 * r["fs_rad"]) :]) + 1e-12))
    out["screen"] = ol._screen(r, note)
    if r.get("whole"):
        try:
            out["bands_db"] = bands_of(ol._clip(r), note, FS)
        except Exception as exc:  # noqa: BLE001 (a clip the band measure can't read)
            out["bands_error"] = repr(exc)
    return out


def force_of(note: str, variant: str) -> float:
    """The lip's force a variant asks for on a note (N, as onset_one sets it)."""
    import bassoon_b3 as b3

    spec = lf.parse(variant)
    pp = b3.lip_force_n(b3.midi(note), "pp", "paired")
    if spec["force_x"] is not None:
        return round(spec["force_x"] * pp, 2)
    return pp if spec["force"] is None else spec["force"]


def _key(r: dict) -> tuple:
    return (r["note"], r["variant"], round(r["pm_pa"]), r["draw"])


def load(tube: str) -> list[dict]:
    path = OUT / f"{tube}.json"
    return json.loads(path.read_text(encoding="utf-8"))["rows"] if path.exists() else []


def save(tube: str, rows: list[dict]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = sorted(rows, key=lambda r: (ALL_NOTES.index(r["note"]) if r["note"] in ALL_NOTES
                                       else 99, r["variant"], r["pm_pa"], r["draw"]))  # fmt: skip
    tmp = OUT / f"{tube}.json.tmp"
    tmp.write_text(json.dumps({"tube": tube, "rows": rows}, indent=1, default=float),
                   encoding="utf-8", newline="\n")  # fmt: skip
    tmp.replace(OUT / f"{tube}.json")


def run(tube: str, points: list[tuple[str, str, float]], draws: int, jobs: int, dur: float,
        redo: bool = False) -> None:  # fmt: skip
    """Every point x draw not yet in map/<tube>.json. The first wave is one run per lip force
    (a new force is a reed build, ~12.5 s, and nothing stops two workers building the same one),
    the rest follow on the cached builds."""
    rows = load(tube)
    have = set() if redo else {_key(r) for r in rows if "error" not in r}
    todo = [(n, v, float(p), tube, k, dur) for n, v, p in points for k in range(draws)
            if (n, v, round(p), k) not in have]  # fmt: skip
    if not todo:
        print("nothing to run: every point is in the map")
        return
    first: dict[float, tuple] = {}
    for t in todo:
        first.setdefault(round(force_of(t[0], t[1]), 4), t)
    waves = [list(first.values()), [t for t in todo if t not in set(first.values())]]
    print(f"{len(todo)} runs on {tube} ({len(first)} lip forces first), {dur:g} s tongued",
          flush=True)  # fmt: skip
    t0 = time.perf_counter()
    done = 0
    kept = {_key(r): r for r in rows}
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        for wave in waves:
            for fut in as_completed([ex.submit(point, t) for t in wave]):
                r = fut.result()
                kept[_key(r)] = r
                done += 1
                c = r.get("cents")
                regs = "/".join(dict.fromkeys(r.get("regimes") or ["-"]))
                print(f"[{time.perf_counter() - t0:5.0f} s {done}/{len(todo)}] {r['note']:4} "
                      f"{r['variant']:26} {r['pm_pa'] / 1e3:5.2f} kPa #{r['draw']}: "
                      f"{r.get('error', regs)}{'*' if r.get('whole') else ''}"
                      f"{'' if c is None else f' {c:+.0f} c'} "
                      f"{r.get('level_db', float('nan')):+.1f} dB", flush=True)  # fmt: skip
                if done % 100 == 0:
                    save(tube, list(kept.values()))
    save(tube, list(kept.values()))
    print(f"done in {time.perf_counter() - t0:.0f} s", flush=True)


# ---- the points drawn together -------------------------------------------------------------


def gathered(rows: list[dict]) -> dict[tuple[str, str, int], dict]:
    """{(note, variant, breath Pa): the point's draws as one record}: how many draws, how many
    whole notes, whether every draw is the same whole note (``steady``: all whole, the pitch
    within 3 c), the whole notes' mean pitch, level and bands, and the outcomes."""
    from collections import Counter

    by: dict[tuple, list[dict]] = {}
    for r in rows:
        if "error" not in r:
            by.setdefault((r["note"], r["variant"], round(r["pm_pa"])), []).append(r)
    out = {}
    for key, rs in by.items():
        whole = [r for r in rs if r.get("whole") and r.get("cents") is not None]
        kinds = Counter("".join(x[0] for x in (r.get("regimes") or ["-"]))
                        + ("*" if r.get("whole") else "") for r in rs)  # fmt: skip
        g = {"n": len(rs), "whole": len(whole), "outcomes": dict(kinds),
             "lip_n": rs[0].get("lip_n"), "pm_pa": float(key[2])}  # fmt: skip
        if whole:
            cs = [r["cents"] for r in whole]
            g["cents"] = float(np.mean(cs))
            g["cents_spread"] = float(max(cs) - min(cs))
            g["level_db"] = float(np.mean([r["level_db"] for r in whole]))
            g["closed"] = float(np.mean([r["closed"] or 0.0 for r in whole]))
            bs_ = [r["bands_db"] for r in whole if r.get("bands_db")]
            if bs_:
                g["bands_db"] = {k: float(np.mean([b[k] for b in bs_])) for k in bs_[0]}
            scr = [r.get("screen", "") for r in whole]
            # a clean note: no squeak, warble or other regime in the screen. "in-between" (the
            # fundamental 10 dB under the 2nd harmonic: the oboe's mark) is not a fault here:
            # TinySOL's bassoon has h1 14-23 dB under h2 on F#3-A3 (B-218)
            g["clean"] = not any(w in s for s in scr for w in FAULTS)
            g["held"] = all(r.get("state") != "decays" for r in whole)
            g["screen"] = scr[0]
        g["steady"] = len(whole) == len(rs) and g.get("cents_spread", 99.0) <= 3.0
        out[key] = g
    return out


def tinysol(notes: list[str]) -> dict[str, dict]:
    """{'<note>:<dyn>': bands} (onset.json's store, made where missing)."""
    data = json.loads((lf.OUT / "onset.json").read_text(encoding="utf-8")).get("_tinysol", {})
    import bassoon_sphere as bs

    for n in notes:
        for d in ("pp", "ff"):
            if f"{n}:{d}" not in data:
                b = lf.tinysol_ref(n, d)
                if b is not None:
                    data[f"{n}:{d}"] = {k: round(b[k]["db"], 1) for k in bs.NAMES}
    return data


# ---- step 3: which of the loosened levers costs the top -------------------------------------


def _tube(name: str) -> dict:
    return json.loads((TUBES / f"{name}.json").read_text(encoding="utf-8"))


def hybrid() -> None:
    """lip-s2 with one group of its changes put back to lip-r1's: h1 the reed seat (Veq), h2 the
    bocal, h3 Petersen's measured holes (radius and chimney), h4 every chimney, h5 every radius,
    h6 hole 16 alone, h7 the measured holes' chimneys alone, h8 their radii alone."""
    s2, r1 = _tube("lip-s2"), _tube("lip-r1")
    hs, hr = s2["spec"]["holes"], r1["spec"]["holes"]

    def holes(pick) -> dict:
        out = {}
        for i, (b, t) in hs.items():
            rb, rt = hr.get(i, [1.0, 1.0])
            back_b, back_t = pick(int(i))
            out[i] = [rb if back_b else b, rt if back_t else t]
        return out

    made = {
        "lip-h1": ("the reed seat (Veq) back to lip-r1's", {"veq_m3": r1["spec"]["veq_m3"]}),
        "lip-h2": ("the bocal back to lip-r1's", {"bocal_dl_m": r1["spec"]["bocal_dl_m"]}),
        "lip-h3": ("Petersen's measured holes back to Table II",
                   {"holes": holes(lambda i: (i in MEASURED, i in MEASURED))}),
        "lip-h4": ("every chimney back to lip-r1's", {"holes": holes(lambda i: (False, True))}),
        "lip-h5": ("every radius back to lip-r1's", {"holes": holes(lambda i: (True, False))}),
        "lip-h6": ("hole 16 back to Table II", {"holes": holes(lambda i: (i == 16, i == 16))}),
        "lip-h7": ("the measured holes' chimneys back to Table II",
                   {"holes": holes(lambda i: (False, i in MEASURED))}),
        "lip-h8": ("the measured holes' radii back to Table II",
                   {"holes": holes(lambda i: (i in MEASURED, False))}),
    }  # fmt: skip
    for name, (what, change) in made.items():
        d = {"source": f"a test tube, not an instrument: lip-s2 with {what} "
                       "(scripts/woodwind/bassoon_lip_map.py hybrid; LEDGER B-216)",
             "spec": s2["spec"] | change, "embouchure": s2["embouchure"], "start": "lip-s2",
             "changed": what}  # fmt: skip
        with open(TUBES / f"{name}.json", "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(d, indent=1, default=float) + "\n")
        print(f"{name}: lip-s2 with {what}")


def emb_points(name: str, notes: list[str] | None) -> list[tuple[str, str, float]]:
    e = _tube(name)["embouchure"]
    return [(n, e[n]["variant"], float(e[n]["pm_pa"])) for n in (notes or list(e)) if n in e]


def tone(tubes: list[str], points: list[tuple[str, str, float]]) -> None:
    """The same embouchures on several tubes: the pitch, the level and the bands minus TinySOL's
    ff (the draws' mean over the whole notes; '!' a point that is not the same note every draw)."""
    ts = tinysol([n for n, _, _ in points])
    maps = {t: gathered(load(t)) for t in tubes}
    shown = ("1-1.4k", "1.4-2k", "2-4k", "4-8k", "8-16k")
    print("ours minus TinySOL's ff, dB (the sustain's partials per band re < 500 Hz); "
          "cents, level dB")  # fmt: skip
    print(f"{'note':5}{'tube':9}| cents  level | " + " ".join(f"{b:>6}" for b in shown))
    mean: dict[str, list] = {t: [] for t in tubes}
    for n, v, p in points:
        ref = ts.get(f"{n}:ff")
        for t in tubes:
            g = maps[t].get((n, v, round(p)))
            if not g or not g.get("bands_db") or not ref:
                print(f"{n:5}{t:9}| {'no whole note' if g else 'not run'}"
                      + (f" {g['outcomes']}" if g else ""))  # fmt: skip
                continue
            d = [g["bands_db"][k] - ref[k] for k in shown]
            if g["steady"]:
                mean[t].append(d)
            print(f"{n:5}{t:9}| {g['cents']:+5.0f} {g['level_db']:+6.1f} | "
                  + " ".join(f"{x:+6.1f}" for x in d)
                  + ("" if g["steady"] else f"  ! {g['outcomes']}"))  # fmt: skip
        print()
    print("the mean over the steady points:")
    for t in tubes:
        if mean[t]:
            m = np.mean(mean[t], axis=0)
            print(f"     {t:9}| {len(mean[t]):2} points   | " + " ".join(f"{x:+6.1f}" for x in m))


# ---- step 2: the map and the in-tune line ---------------------------------------------------


def _fx(variant: str) -> float | None:
    return lf.parse(variant)["force_x"]


def grid(tube: str, notes: list[str], pad: str) -> None:
    """A note's map: per lip force (rows) and breath (columns) the pitch and level; '.' silent,
    letters the other regimes, '?' draws that disagree."""
    g = gathered(load(tube))
    for n in notes:
        pts = {k: v for k, v in g.items() if k[0] == n and k[1].startswith(pad + "_F")}
        if not pts:
            continue
        pms = sorted({k[2] for k in pts})
        vs = sorted({k[1] for k in pts}, key=lambda v: force_of(n, v))
        print(f"\n{n} on {tube}: cents / level dB per lip force (N) and breath (kPa)")
        print(f"{'':16}" + "".join(f"{p / 1e3:>11.2f}" for p in pms))
        for v in vs:
            cells = []
            for p in pms:
                q = pts.get((n, v, p))
                if q is None:
                    cells.append(f"{'':11}")
                elif q["whole"] == q["n"]:
                    mark = "" if q["steady"] else "?"
                    cells.append(f"{q['cents']:+5.0f}{q['level_db']:+5.0f}{mark:1}")
                elif q["whole"]:
                    cells.append(f"{q['cents']:+5.0f}?{q['whole']}/{q['n']}  ")
                else:
                    kind = max(q["outcomes"], key=q["outcomes"].get)
                    cells.append(f"{('.' if set(kind) <= {'n'} else kind[:4]):>10} ")
            print(f"{v[len(pad) + 1 :]:7} {force_of(n, v):5.2f} N " + "".join(cells))


IN_TUNE_C = lf.IN_TUNE_C
ON_LINE_C = 5.0  # a point this near its pitch is on the line: its breath needs no new point
MAX_GAP_X = 0.25  # a crossing is read between whole notes no further apart than this x the
# note's pp lip force
TINYSOL_RANGE_DB = 17.3  # TinySOL's pp to ff (the human target H0)


def note_points(g: dict, note: str, pad: str) -> list[dict]:
    """A note's points of one pad: the gathered records with their lip force (N) and variant."""
    out = []
    for (n, v, _p), q in g.items():
        if n == note and v.startswith(pad + "_F"):
            out.append(q | {"variant": v, "force_n": force_of(note, v)})
    return out


def plan_of(g: dict, note: str, pad: str) -> list[tuple[str, str, float]]:
    """The points to run next for a note's in-tune line: at each breath with no point within
    ON_LINE_C, the lip force where the pitch crosses zero between the two nearest whole notes that
    bracket it (linear, to 0.01 N). Run them and plan again: each pass halves the bracket or
    lands the point (a secant per breath)."""
    import bassoon_b3 as b3

    pp = b3.lip_force_n(b3.midi(note), "pp", "paired")
    out = []
    pts = note_points(g, note, pad)
    for pm in sorted({q["pm_pa"] for q in pts}):
        row = sorted((q for q in pts if q["pm_pa"] == pm and q["whole"] == q["n"]),
                     key=lambda q: q["force_n"])  # fmt: skip
        if any(abs(q["cents"]) <= ON_LINE_C and q["steady"] for q in row):
            continue
        best = None
        for a, b in zip(row[:-1], row[1:], strict=True):
            if a["cents"] * b["cents"] > 0 or b["force_n"] - a["force_n"] > MAX_GAP_X * pp:
                continue
            if b["force_n"] - a["force_n"] < 0.015:
                continue
            w = a["cents"] / (a["cents"] - b["cents"])
            f = round(a["force_n"] + w * (b["force_n"] - a["force_n"]), 2)
            if f in (round(a["force_n"], 2), round(b["force_n"], 2)):  # a midpoint instead
                f = round(0.5 * (a["force_n"] + b["force_n"]), 2)
            gap = b["force_n"] - a["force_n"]
            if best is None or gap < best[0]:
                best = (gap, f)
        if best:
            out.append((note, f"{pad}_F{best[1]:g}", pm))
    return out


def plan_breath(g: dict, note: str, pad: str,
                max_gap_pa: float = 505.0) -> list[tuple[str, str, float]]:  # fmt: skip
    """The same along the breath, which needs no reed build: per lip force, the breath where the
    pitch crosses zero between two neighbouring whole notes (no further apart than ``max_gap_pa``,
    0.5 kPa), to 10 Pa, unless a point of that force is already within ON_LINE_C between them."""
    out = []
    pts = note_points(g, note, pad)
    for v in sorted({q["variant"] for q in pts}):
        row = sorted((q for q in pts if q["variant"] == v and q["whole"] == q["n"]),
                     key=lambda q: q["pm_pa"])  # fmt: skip
        for a, b in zip(row[:-1], row[1:], strict=True):
            gap = b["pm_pa"] - a["pm_pa"]
            if a["cents"] * b["cents"] > 0 or gap > max_gap_pa or gap < 45.0:
                continue
            if min(abs(a["cents"]), abs(b["cents"])) <= ON_LINE_C:
                continue
            w = a["cents"] / (a["cents"] - b["cents"])
            pm = round((a["pm_pa"] + w * gap) / 10.0) * 10.0
            if min(pm - a["pm_pa"], b["pm_pa"] - pm) < 20.0:
                pm = round(0.5 * (a["pm_pa"] + b["pm_pa"]) / 10.0) * 10.0
            out.append((note, v, pm))
    return out


GAP_DB = 6.0  # a step in level wider than this between neighbouring points breaks the line
# the lip's place as a dial (B-219, B-221): the pad's leading edge 3 (B-203's), 3.75, 4.5, 5.25,
# 6 and 7.5 mm behind the tip (the last: the pad under the static lip, 7.5-14 mm), 8 mm long
PLACE_PADS = (PAD, "pad3.75-11.75_c1.4e5", "pad4.5-12.5_c1.4e5", "pad5.25-13.25_c1.4e5",
              "pad6-14_c1.4e5", "pad7.5-15.5_c1.4e5")  # fmt: skip
BACK_PADS = PLACE_PADS[1:]  # the lip further from the tip
PLACE_GAP_PA = 1050.0  # the place grid's breaths are 1 kPa apart


def on_line(pts: list[dict], draws: int = 2) -> list[dict]:
    """The points that count: within IN_TUNE_C, the same clean held whole note in every draw."""
    return [q for q in pts if q["steady"] and q["n"] >= draws and abs(q["cents"]) <= IN_TUNE_C
            and q.get("clean") and q.get("held")]  # fmt: skip


def back(tube: str, notes: list[str], lines_file: str) -> dict[str, dict]:
    """The loud end with the lip further back (BACK_PADS): per note the loudest point on the
    line of each pad, the bands against TinySOL's ff, and the range from the standard pad's
    softest to the loudest of any pad."""
    g = gathered(load(tube))
    lines = json.loads((OUT / lines_file).read_text(encoding="utf-8"))["lines"]
    ts = tinysol(notes)
    shown = ("1-1.4k", "1.4-2k", "2-4k", "4-8k")
    print("note | the loudest on the line per pad: lip N, kPa, cents, level [minus TinySOL's ff: "
          + " ".join(shown) + "] | range, the standard pad -> with the place a dial")  # fmt: skip
    out, both = {}, []
    for n in notes:
        v = lines.get(n)
        cells, best = [], None
        for pad in (PAD, *BACK_PADS):
            pts = on_line(note_points(g, n, pad), 3)
            if not pts:
                cells.append(f"{'--':>50}")
                continue
            q = max(pts, key=lambda q: q["level_db"])
            d = _minus(q, ts.get(f"{n}:ff"), shown)
            cells.append(f"{q['force_n']:4.2f} {q['pm_pa'] / 1e3:3.1f} {q['cents']:+4.0f} "
                         f"{q['level_db']:+6.1f} [{d}]")  # fmt: skip
            if pad != PAD and (best is None or q["level_db"] > best["level_db"]):
                best = q
        if not v:
            continue
        soft = min(q["level_db"] for q in v["points"])
        loud = max(q["level_db"] for q in v["points"])
        tot = max(loud, best["level_db"]) - soft if best else loud - soft
        both.append(tot)
        if best and best["level_db"] > loud:
            out[n] = {"variant": best["variant"], "force_n": best["force_n"],
                      "pm_pa": best["pm_pa"], "cents": best["cents"],
                      "level_db": best["level_db"], "bands_db": best.get("bands_db"),
                      "range_db": tot}  # fmt: skip
        print(f"{n:4} | " + " | ".join(cells) + f" | {v['range_db']:5.1f} -> {tot:5.1f}")
    if both:
        print(f"the range with the lip's place as a dial: median {np.median(both):.1f} dB, "
              f"{min(both):.1f} to {max(both):.1f} ({len(out)} of {len(both)} notes louder "
              "in tune with the lip further back)")  # fmt: skip
    return out


def pad_mm(pad: str) -> float:
    """A pad's leading edge behind the tip (mm)."""
    return float(pad[3:].split("-")[0])


def plan_place(g: dict, note: str, pad: str, draws: int) -> list[tuple[str, str, float]]:
    """The place map's next points: each lip force's crossing along the breath (the grid's
    neighbours, 1 kPa apart, then the brackets they leave) and the points already within
    IN_TUNE_C that have fewer than ``draws`` draws."""
    out = plan_breath(g, note, pad, PLACE_GAP_PA)
    out += [(note, q["variant"], q["pm_pa"]) for q in note_points(g, note, pad)
            if q["whole"] == q["n"] < draws and abs(q["cents"]) <= IN_TUNE_C]  # fmt: skip
    return list(dict.fromkeys(out))


def steady_share(g: dict, notes: list[str], pad: str, draws: int) -> tuple[int, int]:
    """Of a pad's points drawn ``draws`` times whose whole notes are within IN_TUNE_C: how many,
    and how many are the same whole note in every draw."""
    n = ok = 0
    for note in notes:
        for q in note_points(g, note, pad):
            if q["n"] >= draws and q["whole"] and abs(q["cents"]) <= IN_TUNE_C:
                n += 1
                ok += bool(q["steady"])
    return ok, n


def place(tube: str, notes: list[str], plan: str | None, save: str | None, draws: int,
          others: list[str]) -> None:  # fmt: skip
    """The lip's place as a third dial: per note the in-tune line of each pad (soft to loud), the
    range with the place free against the standard pad's, the loud end's bands against TinySOL's
    ff, and per pad how steady the in-tune points are."""
    g = gathered(load(tube))
    ts = tinysol(notes)
    shown = ("1-1.4k", "1.4-2k", "2-4k", "4-8k")
    mms = [pad_mm(p) for p in PLACE_PADS]
    print(
        f"the lip's place on {tube}: per pad (edge {' / '.join(f'{m:g}' for m in mms)} mm behind "
        f"the tip) the in-tune line's points and its soft..loud level (dB); >= {draws} draws"
    )
    print(
        "note | " + " | ".join(f"{m:g} mm: n soft..loud" for m in mms) + " | range: standard -> "
        "any place | the loud end: mm, lip N, kPa, cents | minus TinySOL's ff: " + " ".join(shown)
    )
    todo, out, std_r, all_r, gain = [], {}, [], [], {}
    for n in notes:
        per, union, cells = {}, [], []
        for pad in PLACE_PADS:
            todo += plan_place(g, n, pad, draws)
            on = sorted(on_line(note_points(g, n, pad), draws), key=lambda q: q["level_db"])
            per[pad] = on
            union += [q | {"pad": pad} for q in on]
            cells.append(f"{len(on):2} {on[0]['level_db']:+6.1f}..{on[-1]['level_db']:+6.1f}"
                         if on else f"{'--':>17}")  # fmt: skip
        if not union:
            print(f"{n:4} | " + " | ".join(cells) + " | none")
            out[n] = None
            continue
        union.sort(key=lambda q: q["level_db"])
        dial = stretch(union)
        lo, hi = dial[0], dial[-1]
        rng = hi["level_db"] - lo["level_db"]
        std = stretch(per[PAD])
        r0 = std[-1]["level_db"] - std[0]["level_db"] if std else float("nan")
        all_r.append(rng)
        if std:
            std_r.append(r0)
            gain[n] = (hi["level_db"] - std[-1]["level_db"], lo["level_db"] - std[0]["level_db"])
        print(f"{n:4} | " + " | ".join(cells) + f" | {r0:5.1f} -> {rng:5.1f} | "
              f"{pad_mm(hi['pad']):4.2f} {hi['force_n']:5.2f} {hi['pm_pa'] / 1e3:4.2f} "
              f"{hi['cents']:+4.0f} | {_minus(hi, ts.get(f'{n}:ff'), shown)}")  # fmt: skip

        def rec(q: dict) -> dict:
            return {"pad": q.get("pad"), "variant": q["variant"], "force_n": q["force_n"],
                    "pm_pa": q["pm_pa"], "cents": q["cents"], "level_db": q["level_db"],
                    "closed": q.get("closed"), "bands_db": q.get("bands_db"), "draws": q["n"],
                    "screen": q.get("screen")}  # fmt: skip

        out[n] = {
            "range_db": rng,
            "standard_range_db": r0,
            "dial": [rec(q) for q in dial],
            "pads": {pad: [rec(q | {"pad": pad}) for q in on] for pad, on in per.items()},
        }
    if all_r:
        print(
            f"{len(all_r)} of {len(out)} notes have a line; the range with the place free: median "
            f"{np.median(all_r):.1f} dB, {min(all_r):.1f} to {max(all_r):.1f}; the standard pad "
            f"alone: median {np.median(std_r):.1f} dB (TinySOL's pp to ff {TINYSOL_RANGE_DB:g})"
        )
        up = [v[0] for v in gain.values()]
        down = [v[1] for v in gain.values()]
        print(
            f"the loud end moves {np.median(up):+.1f} dB (median; {sum(u > 1 for u in up)} of "
            f"{len(up)} notes by more than 1 dB), the soft end {np.median(down):+.1f} dB"
        )
        loud = [out[n]["dial"][-1] for n in out if out[n]]
        d = {
            k: [
                q["bands_db"][k] - ts[f"{n}:ff"][k]
                for n, q in zip([n for n in out if out[n]], loud, strict=True)
                if q.get("bands_db") and ts.get(f"{n}:ff")
            ]
            for k in shown
        }
        print(
            "the loud end minus TinySOL's ff, median: "
            + ", ".join(f"{k} {np.median(v):+.1f}" for k, v in d.items() if v)
        )
    print("steady: the points within the tuning window that are the same whole note in every draw")
    for pad in PLACE_PADS:
        ok, m = steady_share(g, notes, pad, draws)
        lines_ = sum(1 for n in out if out[n] and out[n]["pads"][pad])
        print(
            f"  {pad_mm(pad):4.2f} mm on {tube}: {ok} of {m}"
            + (f" ({100 * ok / m:.0f} %)" if m else "")
            + f"; {lines_} notes with a line"
        )
    for t in others:
        ok, m = steady_share(gathered(load(t)), notes, PAD, draws)
        print(
            f"  {pad_mm(PAD):4.2f} mm on {t}: {ok} of {m}"
            + (f" ({100 * ok / m:.0f} %)" if m else "")
        )
    if save:
        text = json.dumps({"tube": tube, "pads": list(PLACE_PADS), "lines": out}, indent=1,
                          default=float)  # fmt: skip
        (OUT / save).write_text(text, encoding="utf-8", newline="\n")
    if plan:
        todo = list(dict.fromkeys(todo))
        (OUT / plan).write_text(json.dumps(todo, indent=1), encoding="utf-8", newline="\n")
        print(f"{len(todo)} points planned ({plan}): run --plan {plan}")


def stretch(on: list[dict]) -> list[dict]:
    """The widest run of the line's points (sorted by level) with no step over GAP_DB."""
    best, cur = [], []
    for q in on:
        if cur and q["level_db"] - cur[-1]["level_db"] > GAP_DB:
            cur = []
        cur.append(q)
        if not best or cur[-1]["level_db"] - cur[0]["level_db"] > (
            best[-1]["level_db"] - best[0]["level_db"]
        ):
            best = list(cur)
    return best


def _end(q: dict) -> str:
    return f"{q['pm_pa'] / 1e3:4.1f} {q['force_n']:5.2f} {q['cents']:+4.0f} {q['level_db']:+6.1f}"


def _minus(q: dict, ref: dict | None, shown: tuple) -> str:
    b = q.get("bands_db")
    if not (ref and b):
        return " " * 23
    return " ".join(f"{b[k] - ref[k]:+5.1f}" for k in shown)


def line(tube: str, notes: list[str], pad: str, plan: str | None, save: str | None,
         by: str = "breath") -> None:  # fmt: skip
    """Per note the in-tune line: the points within IN_TUNE_C that are the same clean whole note
    in every draw, from the softest to the loudest, with the range in dB, the pitch's spread and
    the ends' bands against TinySOL's pp and ff."""
    g = gathered(load(tube))
    ts = tinysol(notes)
    shown = ("1-1.4k", "1.4-2k", "2-4k", "4-8k")
    todo, out = [], {}
    print(f"the in-tune line on {tube} (pad {pad}): points within {IN_TUNE_C:g} c, the same "
          f"whole note in every draw (>= 2 draws), soft to loud")  # fmt: skip
    print("note  points | soft: kPa lip N cents level | loud: kPa lip N cents level | range dB "
          f"(no step over {GAP_DB:g} dB; with gaps) | soft - TinySOL pp | loud - TinySOL ff: "
          + " ".join(shown))  # fmt: skip
    for n in notes:
        pts = note_points(g, n, pad)
        if not pts:
            continue
        on = on_line(pts)
        todo += plan_breath(g, n, pad) if by == "breath" else plan_of(g, n, pad)
        if not on:
            print(f"{n:5} none")
            out[n] = None
            continue
        on.sort(key=lambda q: q["level_db"])
        full = on[-1]["level_db"] - on[0]["level_db"]
        on = stretch(on)
        lo, hi = on[0], on[-1]
        rng = hi["level_db"] - lo["level_db"]
        print(
            f"{n:5} {len(on):6} | {_end(lo)} | {_end(hi)} | {rng:6.1f} {full:5.1f} | "
            f"{_minus(lo, ts.get(f'{n}:pp'), shown)} | {_minus(hi, ts.get(f'{n}:ff'), shown)}"
        )
        out[n] = {"range_db": rng, "range_with_gaps_db": full, "points": [
            {"variant": q["variant"], "force_n": q["force_n"], "pm_pa": q["pm_pa"],
             "cents": q["cents"], "level_db": q["level_db"], "closed": q.get("closed"),
             "bands_db": q.get("bands_db"), "draws": q["n"], "screen": q.get("screen")}
            for q in on]}  # fmt: skip
    have = [v["range_db"] for v in out.values() if v]
    if have:
        print(f"{len(have)} of {len(out)} notes have a line; the range's median "
              f"{np.median(have):.1f} dB, {min(have):.1f} to {max(have):.1f} "
              f"(TinySOL's pp to ff {TINYSOL_RANGE_DB:g})")  # fmt: skip
    if save:
        text = json.dumps({"tube": tube, "pad": pad, "lines": out}, indent=1, default=float)
        (OUT / save).write_text(text, encoding="utf-8", newline="\n")
    if plan:
        (OUT / plan).write_text(json.dumps(todo, indent=1), encoding="utf-8", newline="\n")
        print(f"{len(todo)} points planned ({plan}): run --plan {plan}")


def listen(tube: str, notes: list[str], lines_file: str, sub: str, dur: float, jobs: int,
           back_tube: str | None = None) -> None:  # fmt: skip
    """The line by ear. Per note three of its points (the softest, the loudest, the one nearest
    the middle level) replayed with their clips kept (bassoon_lip_follow.onset), then
    bassoon_lip_follow.listen's set under lip_follow/<sub>/<note>/: TinySOL's pp, ours soft /
    medium / loud (each at -20 LUFS), TinySOL's ff, and ``6_ours_soft_to_loud_true_levels``: the
    three in a row at the levels they were played at (the file as a whole at -20 LUFS)."""
    import soundfile as sf

    from tutti.core.common import FS, loudness_gain

    lines = json.loads((OUT / lines_file).read_text(encoding="utf-8"))["lines"]
    chosen: dict[str, list[dict]] = {}
    for n in notes:
        pts = (lines.get(n) or {}).get("points") or []
        if len(pts) < 2:
            continue
        pts = sorted(pts, key=lambda q: q["level_db"])
        mid_db = 0.5 * (pts[0]["level_db"] + pts[-1]["level_db"])
        mid = min(pts[1:-1] or pts, key=lambda q: abs(q["level_db"] - mid_db))
        chosen[n] = [pts[0], mid, pts[-1]]
    further = back(tube, list(chosen), lines_file)
    if back_tube:  # a note without further-back points on this tube takes the other's
        g_own = gathered(load(tube))
        own = {n for n in chosen if any(note_points(g_own, n, pad) for pad in BACK_PADS)}
        other = back(back_tube, [n for n in chosen if n not in own], lines_file)
        further = other | further
    todo = list(dict.fromkeys(
        [(n, q["variant"], q["pm_pa"]) for n, qs in chosen.items() for q in qs]
        + [(n, q["variant"], q["pm_pa"]) for n, q in further.items()]))  # fmt: skip
    os.environ["TUTTI_SHELL_ENGINE"] = lf.ENGINE = "rust"
    lf.gauss()
    lf.onset([], [], [], dur, jobs, True, tube, todo, False)
    data = json.loads((lf.OUT / "onset.json").read_text(encoding="utf-8"))
    picks, notes_txt = {}, []
    for n, qs in chosen.items():
        files = {"1_TinySOL_pp": "tinysol:pp"}
        ladder = []
        named = list(zip(("2_ours_soft", "3_ours_medium", "4_ours_loud"), qs, strict=True))
        if n in further:
            named.append(("7_ours_loud_lip_further_back", further[n]))
        for name, q in named:
            rows = data.get(lf.key_of(n, q["variant"], tube), [])
            r = next((r for r in rows if r.get("tongue") and abs(r["pm_pa"] - q["pm_pa"]) <= 0.5
                      and abs(r.get("dur_s", 0) - dur) < 1e-6), None)  # fmt: skip
            src = f"onset/{lf.folder(n, tube)}/{q['variant']}_{q['pm_pa'] / 1e3:.2f}kPa_t.wav"
            if r is None or not r.get("whole") or not (lf.OUT / src).exists():
                notes_txt.append(f"{n} {name}: not a whole note at {dur:g} s "
                                 f"({q['variant']}, {q['pm_pa'] / 1e3:g} kPa)")  # fmt: skip
                continue
            files[name] = src
            if name[0] != "7":
                ladder.append((src, r["level_db"]))
            notes_txt.append(f"{n} {name}: {q['variant']} at {q['pm_pa'] / 1e3:g} kPa, "
                             f"{r['cents']:+.0f} c, level {r['level_db']:+.1f} dB")  # fmt: skip
        files["5_TinySOL_ff"] = "tinysol:ff"
        picks[n] = files
        chosen[n] = ladder  # type: ignore[assignment]
    path = OUT / f"picks_{sub}.json"
    path.write_text(json.dumps(picks, indent=1), encoding="utf-8", newline="\n")
    lf.listen(path, sub)
    cut, fade, gap = int(lf.LISTEN_CUT_S * FS), int(lf.LISTEN_FADE_S * FS), int(0.3 * FS)
    for n, ladder in chosen.items():
        if len(ladder) < 2:
            continue
        parts = []
        for src, level_db in ladder:  # each clip back at the level it was played at
            x, _ = sf.read(lf.OUT / src)
            x = x[cut:].copy()
            x[:fade] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(fade) / fade)
            rms = float(np.std(x[int(0.4 * FS) :])) + 1e-12
            parts += [x * (10 ** (level_db / 20) / rms), np.zeros(gap)]
        y = np.concatenate(parts[:-1])
        y = y * loudness_gain(y)
        out = lf.OUT / sub / lf.folder(n) / "6_ours_soft_to_loud_true_levels.wav"
        sf.write(out, y.astype(np.float32), FS)
    with open(lf.OUT / sub / "README.txt", "a", encoding="utf-8", newline="\n") as f:
        f.write("\nThe points (bassoon_lip_map.py listen; the in-tune line of " + lines_file
                + f" on {tube}, replayed {dur:g} s):\n" + "\n".join(notes_txt)
                + "\n6_ours_soft_to_loud_true_levels.wav: 2, 3, 4 in a row at the levels they "
                "were played at, the file as a whole at -20 LUFS.\n")  # fmt: skip
    print("\n".join(notes_txt))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "cmd", choices=["hybrid", "run", "tone", "grid", "line", "listen", "back", "place"]
    )
    ap.add_argument("--lines", default=None, help="listen: the lines' JSON (line --save)")
    ap.add_argument("--out", default="listen_line", help="listen: the folder's name")
    ap.add_argument("--back-tube", default=None,
                    help="listen: the tube whose map has the further-back pads")  # fmt: skip
    ap.add_argument("--plan", default=None,
                    help="line: write the next points (under map/); run: read them")  # fmt: skip
    ap.add_argument("--save", default=None, help="line: the lines' JSON (under map/)")
    ap.add_argument("--by", choices=["breath", "force"], default="breath",
                    help="line --plan: the next points along the breath (no reed build) or "
                    "along the lip force")  # fmt: skip
    ap.add_argument("--tube", default="lip-s2")
    ap.add_argument("--tubes", nargs="+", default=[])
    ap.add_argument("--notes", nargs="+", default=None)
    ap.add_argument("--pad", default=PAD)
    ap.add_argument("--fx", type=float, nargs="+", default=[], help="lip forces x the pp force")
    ap.add_argument("--breaths", type=float, nargs="+", default=[], help="kPa")
    ap.add_argument("--points", nargs="+", default=[], help="NOTE:VARIANT:KPA")
    ap.add_argument("--emb", default=None, help="the embouchures of this tube's file")
    ap.add_argument("--draws", type=int, default=3)
    ap.add_argument("--dur", type=float, default=1.5)
    ap.add_argument("--jobs", type=int, default=14)
    ap.add_argument("--redo", action="store_true")
    ap.add_argument("--band", action="store_true",
                    help="run: BAND's lip forces and breaths, --notes (default all)")  # fmt: skip
    ap.add_argument("--whole-only", action="store_true",
                    help="run: only the points the map already has as a whole note (more "
                    "draws where they matter)")  # fmt: skip
    a = ap.parse_args()
    if a.cmd == "hybrid":
        hybrid()
        return
    pts = [(n, v, float(p) * 1e3) for n, v, p in (s.split(":") for s in a.points)]
    if a.emb:
        pts += emb_points(a.emb, a.notes)
    pts += [(n, f"{a.pad}_Fx{x:g}", p * 1e3) for n in (a.notes or []) for x in a.fx
            for p in a.breaths]  # fmt: skip
    if a.band:
        pts += [(n, f"{a.pad}_Fx{x:g}", p * 1e3) for n in (a.notes or ALL_NOTES)
                for x, (lo, hi) in BAND.items() for p in BREATHS_KPA if lo <= p <= hi]  # fmt: skip
    if a.cmd == "line":
        line(a.tube, a.notes or ALL_NOTES, a.pad, a.plan, a.save, a.by)
        return
    if a.cmd == "back":
        back(a.tube, a.notes or ALL_NOTES, a.lines)
        return
    if a.cmd == "place":
        place(a.tube, a.notes or ALL_NOTES, a.plan, a.save, a.draws, a.tubes)
        return
    if a.cmd == "listen":
        listen(a.tube, a.notes or ALL_NOTES, a.lines, a.out, a.dur, a.jobs, a.back_tube)
        return
    if a.cmd == "run" and a.plan:
        todo = json.loads((OUT / a.plan).read_text(encoding="utf-8"))
        pts += [(n, v, float(p)) for n, v, p in todo if not a.notes or n in a.notes]
    if a.cmd == "run":
        os.environ["TUTTI_SHELL_ENGINE"] = lf.ENGINE = "rust"
        lf.gauss()
        for t in a.tubes or [a.tube]:
            mine = pts
            if a.whole_only:
                g = gathered(load(t))
                mine = [(n, v, p) for (n, v, p), q in g.items() if q["whole"]
                        and (not a.notes or n in a.notes)]  # fmt: skip
            run(t, mine, a.draws, a.jobs, a.dur, a.redo)
    elif a.cmd == "tone":
        tone(a.tubes or [a.tube], pts)
    elif a.cmd == "grid":
        grid(a.tube, a.notes or ALL_NOTES, a.pad)


if __name__ == "__main__":
    main()
