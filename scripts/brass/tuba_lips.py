"""The tuba's T3, round 2 (docs/brass/TUBA_PLAN.md "T3"): the lip's values one at a time around
the wide lip (``tuba_notes.LIPS["wide"]``), on the notes round 1 left wrong and a few that are
right, as ``horn_lips.py soft`` swept the horn's.

    uv run python scripts/brass/tuba_lips.py sweep [--variants ...]
    uv run python scripts/brass/tuba_lips.py show

Each variant: ``NOTES`` x 13 tensions (1.0-1.3 x the note) x the soft and the mf breath (0.6 / 1
x ``tuba_lab.breath_mf_pa``), a note held 2 s, read over its last half, on the tube the loop plays.
Read per variant:

- **the bottom** (F#1, G1, G#1, C2, C#2: round 1's fundamental 7-15 dB too strong where the
  players agree): at each note's pick (``tuba_notes.pick``'s rule on the mf breath) the
  fundamental's distance outside the two players' band +-3 dB (``h1_out_db``, negative: ours
  stronger), the mean of the five;
- **the flat notes' reach** (B2, D3, G3, C#4: round 1's steady band ends 16-30 c under the
  note): the highest steady pitch at mf within -100..+60 c (``top_c``), the mean of the four;
- **the controls** (A#1, F2, A#2, F3): held at mf within 10 c (``in_tune``);
- the level at the mf pick against the wide lip's (``d_db``), and the notes held.

-> reports/brass/tuba2/t3/lips/<variant>.json, sweep.json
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

import tuba_notes as tn  # noqa: E402

from tutti.brass import lip_soft as ls  # noqa: E402
from tutti.brass import lips, tuba  # noqa: E402
from tutti.brass import tuba_lab as lab  # noqa: E402

OUT = ROOT / "reports" / "brass" / "tuba2" / "t3" / "lips"
WIDE = tn.LIPS["wide"]
BOTTOM = ("F#1", "G1", "G#1", "C2", "C#2")
FLAT = ("B2", "D3", "G3", "C#4")
CONTROL = ("A#1", "F2", "A#2", "F3")
NOTES = BOTTOM + FLAT + CONTROL
RYS = tuple(round(1.0 + 0.025 * k, 3) for k in range(13))
BREATHS = (0.6, 1.0)

# One value at a time around the wide lip (design ranges: the horn's sweep's, HORN_PLAN.md "The
# horn's lips"; the trumpet's values' sources in trumpet_lab).
VARIANTS: dict[str, dict] = {
    "wide": {},
    "width_25": {"width_m": 25e-3},
    "width_40": {"width_m": 40e-3},
    "mass_035": {"mu_hz": 0.35 * WIDE.mu_hz / 0.5},
    "mass_070": {"mu_hz": 0.70 * WIDE.mu_hz / 0.5},
    "thick_2": {"thick_m": 2.0e-3},
    "thick_5": {"thick_m": 5.0e-3},
    "q_3": {"q": 3.0},
    "q_5": {"q": 5.0},
    "qswing_12": {"q_swing": 1.2},
    "qswing_24": {"q_swing": 2.4},
    "eye_0375": {"smooth_m": 0.375e-3},
    "eye_15": {"smooth_m": 1.5e-3},
    "swing_x08": {"swing_ratio": 0.8 * WIDE.swing_ratio},
    "swing_x12": {"swing_ratio": 1.2 * WIDE.swing_ratio},
    "contact_q05": {"contact_q": 0.5},
    "contact_q3": {"contact_q": 3.0},
    "open_06": {"swing_open": 0.6},
    "open_12": {"swing_open": 1.2},
    "lever_025": {"lever": 0.25},
    "lever_075": {"lever": 0.75},
}
# Round 2b: the four that moved both the bottom and the reach the right way, two together, then
# all four.
_GOOD = {"cq3": VARIANTS["contact_q3"], "sw08": VARIANTS["swing_x08"],
         "th2": VARIANTS["thick_2"], "m035": VARIANTS["mass_035"]}  # fmt: skip
_PAIRS = (("cq3", "sw08"), ("cq3", "th2"), ("cq3", "m035"), ("sw08", "th2"), ("sw08", "m035"),
          ("th2", "m035"))  # fmt: skip
for _a, _b in _PAIRS:
    VARIANTS[f"{_a}+{_b}"] = {**_GOOD[_a], **_GOOD[_b]}
VARIANTS["all4"] = {k: v for g in _GOOD.values() for k, v in g.items()}
# Round 2c: the three without the contact's Q (the value the horn's sources argue against), and
# all four with each lever a step further.
VARIANTS["sw08+th2+m035"] = {**_GOOD["sw08"], **_GOOD["th2"], **_GOOD["m035"]}
VARIANTS["all4_cq5"] = {**VARIANTS["all4"], "contact_q": 5.0}
VARIANTS["all4_sw07"] = {**VARIANTS["all4"], "swing_ratio": 0.7 * WIDE.swing_ratio}
VARIANTS["all4_m025"] = {**VARIANTS["all4"], "mu_hz": 0.25 * WIDE.mu_hz / 0.5}


def lip_of(name: str) -> lips.Lip:
    return replace(WIDE, **VARIANTS[name])


def _cell(args):
    name, note, ry = args
    tube, _h, rad = tn.played()
    m = tuba.midi_of(note)
    rows = [lab.held(m, ry, b * lab.breath_mf_pa(m), seconds=tn.SECONDS, geo=tube,
                     lip=lip_of(name), radiation=rad) for b in BREATHS]  # fmt: skip
    return note, ry, [{k: v for k, v in r.items() if k != "out"} for r in rows]


def _players() -> dict:
    pl = json.loads(tn.T0.read_text(encoding="utf-8"))["notes"]
    out = {}
    for n in NOTES:
        ref = [p[n] for p in (pl["tinysol_mf"], pl["iowa_mf"]) if n in p and p[n].get("agree")]
        if ref:
            out[n] = (min(p["h1_under_db"] for p in ref), max(p["h1_under_db"] for p in ref))
    return out


def steady_ok(r: dict) -> bool:
    return bool(r.get("speaks")) and bool(ls.steady(r))


def judge(cells: dict, players: dict) -> dict:
    per = {}
    for n in NOTES:
        cs = sorted(cells[n], key=lambda c: c[0])
        # tuba_notes.pick wants (ry, [soft, mf, loud]); no loud row here: repeat the mf one
        p = tn.pick([(ry, [rows[0], rows[1], rows[1]]) for ry, rows in cs])
        row = {"ratio": p.get("ratio"), "cents": p.get("cents"), "h1": p.get("h1_under_db"),
               "rad_db": (p.get("rad_db") or [None, None])[1]}  # fmt: skip
        tops = [rows[1]["cents"] for _ry, rows in cs
                if steady_ok(rows[1]) and -100 < rows[1]["cents"] < 60]  # fmt: skip
        row["top_c"] = max(tops) if tops else None
        if n in players and row["h1"] is not None:
            lo, hi = players[n]
            h1 = row["h1"]
            row["h1_out_db"] = round(max(h1 - (hi + 3), 0.0) + min(h1 - (lo - 3), 0.0), 1)
        per[n] = row
    bottom = [per[n].get("h1_out_db") for n in BOTTOM if per[n].get("h1_out_db") is not None]
    reach = [min(per[n]["top_c"], 0.0) if per[n]["top_c"] is not None else -100.0 for n in FLAT]
    ctrl = [per[n]["cents"] is not None and abs(per[n]["cents"]) <= 10 for n in CONTROL]
    return {
        "held": sum(per[n]["ratio"] is not None for n in NOTES),
        "bottom_h1_out_db": round(float(np.mean(bottom)), 1) if bottom else None,
        "flat_reach_c": round(float(np.mean(reach)), 1),
        "controls_in_tune": f"{sum(ctrl)} / {len(ctrl)}",
        "notes": per,
    }


def sweep(names: list[str], workers: int) -> None:
    tn.played()
    players = _players()
    OUT.mkdir(parents=True, exist_ok=True)
    for name in names:
        path = OUT / f"{name}.json"
        if path.exists():
            print(f"{name}: kept", flush=True)
            continue
        jobs = [(name, n, ry) for n in NOTES for ry in RYS]
        with ProcessPoolExecutor(workers) as ex:
            res = list(ex.map(_cell, jobs, chunksize=2))
        cells = {n: [(ry, rows) for nn, ry, rows in res if nn == n] for n in NOTES}
        j = judge(cells, players)
        j["lip"] = {k: getattr(lip_of(name), k) for k in VARIANTS[name]} or "wide"
        j["cells"] = {n: [{"ratio": ry, "rows": rows} for ry, rows in cells[n]] for n in NOTES}
        path.write_text(json.dumps(j, indent=1), encoding="utf-8", newline="\n")
        print(f"{name}: held {j['held']}/{len(NOTES)} bottom {j['bottom_h1_out_db']} dB "
              f"reach {j['flat_reach_c']} c controls {j['controls_in_tune']}",
              flush=True)  # fmt: skip
    show()


def show() -> None:
    base = json.loads((OUT / "wide.json").read_text(encoding="utf-8"))
    rows = []
    for name in VARIANTS:
        path = OUT / f"{name}.json"
        if not path.exists():
            continue
        j = json.loads(path.read_text(encoding="utf-8"))
        d = [
            j["notes"][n]["rad_db"] - base["notes"][n]["rad_db"]
            for n in NOTES
            if j["notes"][n]["rad_db"] is not None and base["notes"][n]["rad_db"] is not None
        ]
        rows.append({"variant": name, "held": j["held"], "bottom_h1_out_db": j["bottom_h1_out_db"],
                     "flat_reach_c": j["flat_reach_c"], "controls_in_tune": j["controls_in_tune"],
                     "d_db": round(float(np.mean(d)), 1) if d else None,
                     "bottom_h1": [j["notes"][n]["h1"] for n in BOTTOM],
                     "flat_top_c": [j["notes"][n]["top_c"] for n in FLAT]})  # fmt: skip
    for r in rows:
        print(r)
    (OUT.parent / "lips_sweep.json").write_text(json.dumps(rows, indent=1), encoding="utf-8",
                                                newline="\n")  # fmt: skip


POINTS = ("axis_1m", "iowa", "off_45", "side_90", "front_135", "power")


def points(variant: str) -> None:
    """Is the bottom's strong fundamental the listening point's? Each of ``BOTTOM`` and B flat 1
    played once at mf at its pick in ``variant``'s sweep, the flow out of the cut heard at each of
    the bell's points (``radiation.POINTS``) and in the mouthpiece; the fundamental under the
    strongest harmonic at each, against the two players'."""
    from dataclasses import replace as dc_replace

    from tutti.brass import radiation
    from tutti.brass import tuba_radiation as tr
    from tutti.brass.brass import FS_SIM, hz

    tube, horn, rad = tn.played()
    j = json.loads((OUT / f"{variant}.json").read_text(encoding="utf-8"))
    players = _players()
    out = {}
    for n in (*BOTTOM, "A#1"):
        m = tuba.midi_of(n)
        ry = j["notes"][n]["ratio"] if n in j["notes"] else 1.15
        r = lab.held(m, ry, lab.breath_mf_pa(m), seconds=tn.SECONDS, geo=tube, lip=lip_of(variant),
                     radiation=rad, keep=True)  # fmt: skip
        sim = r.pop("out")
        f0 = hz(m) * 2 ** (r["cents"] / 1200)
        a = int(0.5 * tn.SECONDS * FS_SIM)
        row = {"ratio": ry, "cents": r["cents"], "players": players.get(n)}
        cup = sim["mouthpiece"][a:]
        row["cup"] = round(lab.h1_under_db(lab.tone(cup, FS_SIM, f0)), 1)
        for p in POINTS:
            if p not in radiation.POINTS:
                continue
            rp = dc_replace(rad, point=p)
            tr.prepare(horn, rp)
            y = tr.heard(horn, sim, rp)[a:]
            row[p] = round(lab.h1_under_db(lab.tone(y, FS_SIM, f0)), 1)
        out[n] = row
        print(n, row, flush=True)
    (OUT.parent / f"points_{variant}.json").write_text(json.dumps(out, indent=1),
                                                       encoding="utf-8", newline="\n")  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("cmd", choices=("sweep", "show", "points"))
    ap.add_argument("--variant", default="sw08+th2+m035")
    ap.add_argument("--variants", nargs="*")
    ap.add_argument("--workers", type=int, default=12)
    a = ap.parse_args()
    if a.cmd == "sweep":
        sweep(a.variants or list(VARIANTS), a.workers)
    elif a.cmd == "points":
        points(a.variant)
    else:
        show()


if __name__ == "__main__":
    main()
