"""The tuba's T3 (docs/brass/TUBA_PLAN.md "T3"): the lips' tension per note at mf, on the tube
the loop plays (the bore refitted on the solved bell, ``tuba_bore.frozen``) with the bell's
solution as its load (``tuba_radiation``), against the two tubists.

    uv run python scripts/brass/tuba_notes.py table --lip trumpet   # note x tension x breath
    uv run python scripts/brass/tuba_notes.py compare --lip trumpet # the picks vs the players
    uv run python scripts/brass/tuba_notes.py slide --lip tuba      # the main slide's pull
    uv run python scripts/brass/tuba_notes.py table --lip tuba --slide 0.0123  # then on it

``table`` is ``horn_notes.py table``'s method: every note of ``tuba.CHART`` x 17 tensions (the
opening's resonance over the note, 0.95-1.35) x three breaths (0.6 / 1 / 1.7 x
``tuba_lab.breath_mf_pa``, provisional), a note held 2 s and read over its last half, on the
linear bore; the pick per note is ``horn_notes.pick``'s rule (steady at the soft and the mf breath
and closest to pitch at mf, its neighbours steady too). ``compare``: the picks' pitch and the
radiated harmonics (the sound power as one signal) against TinySOL's and Iowa's tubists at mf
(``reports/brass/tuba2/t0/reader.json``): the fundamental under the strongest harmonic, and each
note's harmonics 1-8 against the nearer player's.

``slide`` is ``horn_notes.py slide``'s rule: the pull that puts the middles of the steady bands
(where a player's lips sit) of the notes on resonances 2, 3, 4, 6 and 8 (the B flats and Fs a
tubist tunes on, every valve combination) in tune in the mean; the 5th resonance's notes stay
flat, as on any brass. A table played on a pulled slide is ``table_<lip>_slide``.

The lips (``LIPS``): "trumpet", the trumpet's wider door lip as it was (``trumpet_lab.LIP_WIDE``,
each value's source there); "wide", the horn's low register's lesson carried over (HORN_PLAN.md "The
low register's embouchure": the horn's lip, its channel 3.5 mm, with the opening as wide as the
mouthpiece's cup, the PT-50's 33 mm, and half the mass; design, scaled from the horn's 17.5 mm).

-> reports/brass/tuba2/t3/table_<lip>[_slide].json, compare_<lip>[_slide].json, slide_<lip>.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

from tutti.brass import lip_soft as ls  # noqa: E402
from tutti.brass import lips, trumpet_lab, tuba  # noqa: E402
from tutti.brass import tuba_bore as tb  # noqa: E402
from tutti.brass import tuba_lab as lab  # noqa: E402
from tutti.brass import tuba_radiation as tr  # noqa: E402

OUT = ROOT / "reports" / "brass" / "tuba2" / "t3"
T0 = ROOT / "reports" / "brass" / "tuba2" / "t0" / "reader.json"
RYS = tuple(round(0.95 + 0.025 * k, 3) for k in range(17))  # the opening's resonance / the note
BREATHS = (0.6, 1.0, 1.7)  # soft, mf and loud: x the provisional mf (tuba_lab.breath_mf_pa)
SECONDS = 2.0
CUP_W_M = 33e-3  # the PT-50's cup (tuba.CUP_R_M x 2, published)
LIPS: dict[str, lips.Lip] = {
    "trumpet": trumpet_lab.LIP_WIDE,
    "wide": replace(
        trumpet_lab.LIP_WIDE,
        thick_m=3.5e-3,
        width_m=CUP_W_M,
        mu_hz=0.5 * trumpet_lab.LIP_WIDE.mu_hz,
    ),  # fmt: skip
    # Round 2c's lip (tuba_lips.py "sw08+th2+m035"; TUBA_PLAN.md "T3"): the trumpet's lip with the
    # opening as wide as the cup (33 mm), the mass x 0.35 of its law and the outward resonance at
    # 0.8 x its place; the channel the trumpet's 2 mm. Design: optimized (the sweep, its file).
    "tuba": replace(
        trumpet_lab.LIP_WIDE,
        width_m=CUP_W_M,
        mu_hz=0.35 * trumpet_lab.LIP_WIDE.mu_hz,
        swing_ratio=0.8 * trumpet_lab.LIP_WIDE.swing_ratio,
    ),
}
TUNE_ON = (2, 3, 4, 6, 8)  # the resonances a tubist tunes the main slide on (B flats and Fs)

_PLAYED: dict = {}


def played(slide_m: float = 0.0):
    """(the tube, its horn, its radiation) the loop plays with the main slide pulled
    ``slide_m``, the bell's load prepared once in this process (``radiation``'s cache, where
    ``lips.simulate`` looks)."""
    if slide_m not in _PLAYED:
        tube = replace(tb.frozen(), slide_m=slide_m)
        horn = tube.horn()
        rad = tb.rad_of(horn)
        tr.prepare(horn, rad)
        _PLAYED[slide_m] = (tube, horn, rad)
    return _PLAYED[slide_m]


def tag(lip_name: str, slide_m: float) -> str:
    return lip_name if slide_m == 0.0 else f"{lip_name}_slide"


def _cell(args):
    lip_name, m, ry, slide_m = args
    tube, _horn, rad = played(slide_m)
    rows = []
    for b in BREATHS:
        r = lab.held(m, ry, b * lab.breath_mf_pa(m), seconds=SECONDS, geo=tube,
                     lip=LIPS[lip_name], radiation=rad)  # fmt: skip
        rows.append(r)
    return m, ry, rows


def pick(cells: list) -> dict:
    """``horn_notes.pick``: the tension steady at the soft and the mf breath and closest to
    pitch at mf, its grid neighbours steady too (``secure``); the mf breath's alone where no
    tension is steady soft (``soft_steady`` false)."""

    def holds(x) -> bool:
        return bool(x.get("speaks")) and bool(ls.steady(x)) and abs(x["cents"]) < 60.0

    mf = [holds(r[1]) for _ry, r in cells]
    soft = [mf[k] and holds(r[0]) for k, (_ry, r) in enumerate(cells)]
    ok = soft if any(soft) else mf
    best = None
    for k, (ry, r) in enumerate(cells):
        if not ok[k]:
            continue
        secure = 0 < k < len(cells) - 1 and ok[k - 1] and ok[k + 1]
        cost = abs(r[1]["cents"]) + 0.5 * abs(r[0]["cents"]) + (0.0 if secure else 30.0)
        if best is None or cost < best[0]:
            best = (cost, ry, r, secure)
    if best is None:
        return {"ratio": None}
    _c, ry, r, secure = best
    return {
        "ratio": ry,
        "cents": r[1]["cents"],
        "comb_c": r[1]["comb_c"],
        "cents_soft": r[0]["cents"],
        "cents_loud": r[2].get("cents"),
        "loud_steady": bool(r[2].get("speaks")) and bool(ls.steady(r[2])),
        "soft_steady": any(soft),
        "secure": secure,
        "rad_db": [x.get("rad_db") for x in r],
        "h1_under_db": r[1].get("h1_under_db"),
        "rad_h_db": r[1].get("rad_h_db"),
        "closed": r[1].get("closed"),
    }


def table(lip_name: str, workers: int, notes=tuba.NOTES, slide_m: float = 0.0) -> dict:
    played(slide_m)  # the bell's load fitted once before the pool
    jobs = [(lip_name, m, ry, slide_m) for m in notes for ry in RYS]
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_cell, jobs, chunksize=2))
    out = {}
    for m in notes:
        cells = [(ry, r) for mm, ry, r in rows if mm == m]
        out[tuba.name_of(m)] = {**pick(cells), "midi": m}
        out[tuba.name_of(m)]["cells"] = [
            {"ratio": ry, "rows": [{k: v for k, v in x.items() if k != "out"} for x in r]}
            for ry, r in cells
        ]
        v = {k: w for k, w in out[tuba.name_of(m)].items() if k not in ("cells", "rad_h_db")}
        print(f"  {tuba.name_of(m):4s}: {v}", flush=True)
    save(f"table_{tag(lip_name, slide_m)}.json",
         {"lip": lip_name, "slide_m": slide_m, "breaths": BREATHS, "notes": out})  # fmt: skip
    return out


def save(name: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(obj, indent=1), encoding="utf-8", newline="\n")
    print(f"-> {OUT / name}", flush=True)


def band_middles(table_name: str) -> dict[str, float]:
    """Per note, the played pitch (cents) at the middle of the band of tensions that holds the
    note at mf (``horn_notes.band_middles``): where a player's lips sit."""
    d = json.loads((OUT / f"table_{table_name}.json").read_text(encoding="utf-8"))
    out = {}
    for name, row in d["notes"].items():
        ok = [c["rows"][1]["cents"] for c in row["cells"]
              if c["rows"][1].get("speaks") and ls.steady(c["rows"][1])
              and abs(c["rows"][1]["cents"]) < 60.0]  # fmt: skip
        if ok:
            out[name] = float(ok[len(ok) // 2])
    return out


def slide(lip_name: str) -> dict:
    """The main slide's pull that puts the band middles on ``TUNE_ON`` in tune in the mean (a U
    slide: a pull of d adds 2 d to the tube's length L, -1200 / ln 2 x 2 d / L cents)."""
    d = json.loads((OUT / f"table_{lip_name}.json").read_text(encoding="utf-8"))
    tube, horn, _rad = played(float(d.get("slide_m", 0.0)))
    length_m = float(horn.main.x_m[-1])
    c_per_m = 1200.0 / np.log(2.0) * 2.0 / length_m
    mid = band_middles(lip_name)
    on = {n: v for n, v in mid.items() if tuba.CHART[tuba.midi_of(n)][1] in TUNE_ON}
    c = np.array(list(on.values()))
    by: dict[int, list[float]] = {}
    for n, v in mid.items():
        by.setdefault(tuba.CHART[tuba.midi_of(n)][1], []).append(v)
    res = {
        "lip": lip_name,
        "table_slide_m": tube.slide_m,
        "length_m": round(length_m, 4),
        "cents_per_mm": round(c_per_m / 1000.0, 3),
        "notes": int(c.size),
        "cents_mean": round(float(c.mean()), 1),
        "cents_sd": round(float(c.std()), 1),
        "slide_m": round(tube.slide_m + float(c.mean()) / c_per_m, 4),
        "by_resonance": {n: round(float(np.mean(v)), 1) for n, v in sorted(by.items())},
        "middles_c": {n: round(v, 1) for n, v in mid.items()},
    }
    print(json.dumps({k: v for k, v in res.items() if k != "middles_c"}, indent=1))
    save(f"slide_{lip_name}.json", res)
    return res


def compare(lip_name: str) -> dict:
    """The picks against the two tubists at mf (``lip_name``: a table's name, ``tuba_slide``)."""
    t = json.loads((OUT / f"table_{lip_name}.json").read_text(encoding="utf-8"))["notes"]
    pl = json.loads(T0.read_text(encoding="utf-8"))["notes"]
    rows, held, cents, inband, h_miss = {}, 0, [], [], []
    for name, r in t.items():
        ts, io = pl["tinysol_mf"].get(name), pl["iowa_mf"].get(name)
        if r.get("ratio") is None:
            rows[name] = {"holds": False}
            continue
        held += 1
        cents.append(r["cents"])
        ref = [p for p in (ts, io) if p and p.get("agree")]
        row = {
            "holds": True,
            "ratio": r["ratio"],
            "cents": r["cents"],
            "h1_under_db": r["h1_under_db"],
        }
        if ref:
            lo = min(p["h1_under_db"] for p in ref)
            hi = max(p["h1_under_db"] for p in ref)
            row["players_h1_under_db"] = [round(lo, 1), round(hi, 1)]
            h1 = r["h1_under_db"]
            miss = max(h1 - (hi + 3), 0.0) + min(h1 - (lo - 3), 0.0)
            row["h1_outside_db"] = round(miss, 1)  # + ours weaker, - ours stronger
            inband.append(miss == 0.0)
            ours = np.array(r["rad_h_db"][:8])
            rms = [float(np.sqrt(np.mean((ours - np.array(p["rad_h_db"][:8])) ** 2))) for p in ref]
            row["h1_8_rms_db_nearer_player"] = round(min(rms), 1)
            h_miss.append(min(rms))
        rows[name] = row
    c = np.array(cents)
    summary = {
        "lip": lip_name,
        "notes_held": f"{held} / {len(t)}",
        "cents_mean": round(float(c.mean()), 1),
        "cents_sd": round(float(c.std()), 1),
        "cents_within_10": int(np.sum(np.abs(c) <= 10)),
        "h1_within_players_3db": f"{sum(inband)} / {len(inband)}",
        "h1_8_rms_db_median": round(float(np.median(h_miss)), 1),
    }
    print(json.dumps(summary, indent=1))
    for name, row in rows.items():
        print(f"  {name:4s} {row}")
    out = {"summary": summary, "notes": rows}
    save(f"compare_{lip_name}.json", out)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("cmd", choices=("table", "compare", "slide"))
    ap.add_argument("--lip", default="trumpet", choices=sorted(LIPS))
    ap.add_argument("--slide", type=float, default=0.0, help="the main slide's pull, m")
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--notes", nargs="*", help="note names (default: the chart)")
    a = ap.parse_args()
    if a.cmd == "table":
        notes = [tuba.midi_of(n) for n in a.notes] if a.notes else tuba.NOTES
        table(a.lip, a.workers, notes, a.slide)
    elif a.cmd == "slide":
        slide(a.lip)
    else:
        compare(tag(a.lip, a.slide))


if __name__ == "__main__":
    main()
