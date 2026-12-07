"""The player's data for the reed on the bassoon (docs/woodwind/BASSOON_PLAN.md B3), digitized from
Grothe 2015 Figs. 3-4 and Grothe's thesis Figs. 5.28 / 2.14: complete, and in line with what the
papers' text says about them."""

import csv
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/datasheets"


def _rows(name: str) -> list[dict]:
    with open(DATA / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_grothe_2015_complete_and_as_the_text_says():
    rows = _rows("grothe_2015_fig3_fig4.csv")
    cells = defaultdict(set)
    for r in rows:
        cells[(r["quantity"], r["stat"])].add((int(r["midi"]), r["bassoon"]))
    # every note Bb1-D5 x five bassoons, mean / min / max, four quantities
    assert len(cells) == 12 and all(len(v) == 41 * 5 for v in cells.values())
    v = defaultdict(list)
    for r in rows:
        v[(r["quantity"], r["stat"])].append((int(r["midi"]), float(r["value"])))
    flow = [x for _m, x in v[("flow_m3s", "max")]]
    assert 4.0e-4 < max(flow) < 4.6e-4  # p. 67: "up to 4.5e-4 m3/s for C2"
    low = [x for m, x in v[("flow_m3s", "mean")] if m <= 40]
    assert 1.8e-4 < np.mean(low) < 2.6e-4  # p. 67: Bb1-E2 "q = 2e-4"
    pr = [x for k in ("min", "max") for _m, x in v[("pr_rms_pa", k)]]
    assert 0.6e3 < min(pr) and max(pr) < 9.1e3  # Table 1: 1-9 kPa
    lip = [x for k in ("min", "max") for _m, x in v[("lip_n", k)]]
    assert -0.01 < min(lip) and max(lip) < 7.0  # Table 1: 0-7 N
    by = defaultdict(dict)  # min <= mean <= max per note and bassoon
    for r in rows:
        by[(r["quantity"], r["midi"], r["bassoon"])][r["stat"]] = float(r["value"])
    for d in by.values():
        assert d["min"] - 1e-9 <= d["mean"] <= d["max"] + 1e-9


def test_grothe_2014_intonation_and_impedance():
    rows = _rows("grothe_2014_fig5_28_intonation.csv")
    assert [int(r["midi"]) for r in rows] == list(range(34, 75))
    dots = {r["note"]: float(r["dot_c"]) for r in rows}
    assert all(-50 < c < 50 for c in dots.values())
    assert dots["D2"] > 15 and dots["D4"] < -30  # the figure's extremes (p. 126)
    for r in rows:
        assert float(r["whisker_lo_c"]) <= float(r["dot_c"]) <= float(r["whisker_hi_c"])
    lit = {r["note"]: r["literature"] for r in rows if r["literature"]}
    assert lit["D2"] == "sharp" and lit["D4"] == "flat" and len(lit) == 14
    z = _rows("grothe_2014_fig2_14_impedance.csv")
    for fing in ("A#1", "F3"):
        f = np.array(
            [float(r["f_hz"]) for r in z if r["fingering"] == fing and r["curve"] == "exp"]
        )
        m = np.array(
            [float(r["z_pa_s_m3"]) for r in z if r["fingering"] == fing and r["curve"] == "exp"]
        )
        assert f.min() < 60 and f.max() > 2400  # the panel's span
        assert 1e6 <= m.min() and m.max() < 2e8  # the log axis 1e6 .. ~1.8e8
