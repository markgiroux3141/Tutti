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


def test_ishibashi_1985_reed_motion():
    """Ishibashi & Idogawa 1985 Figs. 8 and 12 (docs/woodwind/BASSOON_REED_CORNERS_HANDOFF.md):
    the G2 pulses one period apart, the flanks and the spectra as the text reads them."""
    rows = _rows("ishibashi_1985_fig8_fig12.csv")
    by = defaultdict(list)
    for r in rows:
        by[(r["figure"], r["panel"], r["kind"].split("_")[0])].append(
            (float(r["x"]), float(r["y"]), r["kind"])
        )
    for panel in ("G2_loud", "G2_soft"):
        rise = by[("8", panel, "rise")]
        pulses = sorted({k.split("_")[-1] for _x, _y, k in rise})
        assert len(pulses) == 2
        t50 = [
            np.median([x for x, y, k in rise if k.endswith(p) and abs(y - 0.5) < 0.012])
            for p in pulses
        ]
        period = abs(t50[1] - t50[0])
        assert 1 / 100.0 < period * 1e-3 < 1 / 97.5  # G2 98 Hz, tuned 0..+2 Hz (p. 755)
        for x, y, _k in rise + by[("8", panel, "fall")]:
            assert -0.02 <= y <= 1.02 and 0.0 <= x <= 20.0
        # the reed is open most of the period and shuts in a short pulse (p. 755, 3.3 (2))
        upper = [y for _x, y, _k in by[("8", panel, "upper")]]
        assert 0.1 < np.median(upper) < 0.4
    for panel in ("C2_opening", "C2_pressure", "E2_opening", "E2_pressure"):
        e = np.array([(x, y) for x, y, _k in by[("12", panel, "envelope")]])
        assert e[:, 0].min() < 300 and e[:, 0].max() > 4500
        assert e[:, 1].max() == 0.0 and e[:, 1].min() > -70  # the frames span ~69 dB
    # the openings fall ~45 dB by 2-3 kHz (read off the figure: ~4.5 ticks), and faster than
    # the pressures above 2 kHz at both notes
    for note in ("C2", "E2"):
        e = np.array([(x, y) for x, y, _k in by[("12", f"{note}_opening", "envelope")]])
        assert -50 < np.mean(e[(e[:, 0] > 2000) & (e[:, 0] < 3000), 1]) < -40
    for note in ("C2", "E2"):
        o = np.array([(x, y) for x, y, _k in by[("12", f"{note}_opening", "envelope")]])
        p = np.array([(x, y) for x, y, _k in by[("12", f"{note}_pressure", "envelope")]])
        hi = lambda a: a[a[:, 0] > 2000, 1].mean()  # noqa: E731
        assert hi(o) < hi(p) - 5


def test_grothe_amengual_2019_reed_to_room():
    """Grothe & Amengual Gari 2019 Fig. 3 (vector paths): all ten curves over 40 Hz-1.4 kHz, Bb1's
    admittance dips at its resonances (~58 Hz first), and the reed-to-room transfer rising with
    frequency (the paper: the low harmonics strongly attenuated)."""
    by = defaultdict(list)
    for r in _rows("grothe_2019_fig3.csv"):
        by[(r["note"], r["quantity"], r["room"])].append((float(r["f_hz"]), float(r["db"])))
    want = {(n, q, rm) for n in ("Bb1", "F3") for q in ("hsr", "hr") for rm in ("anechoic", "room")}
    want |= {("Bb1", "hs_inv", "both"), ("F3", "hs_inv", "both")}
    assert set(by) == want
    for k, v in by.items():
        f, db = np.array(sorted(v)).T
        assert f.min() < 45 and f.max() > 1300, k
        lo, hi = (0, 60) if k[1] == "hs_inv" else (-100, -40)
        assert lo <= db.min() and db.max() <= hi, k
    f, db = np.array(sorted(by[("Bb1", "hs_inv", "both")])).T
    first_dip = f[(f > 45) & (f < 90)][np.argmin(db[(f > 45) & (f < 90)])]
    assert 50 < first_dip < 62
    f, db = np.array(sorted(by[("Bb1", "hsr", "anechoic")])).T
    assert np.mean(db[(f > 900) & (f < 1400)]) - np.mean(db[(f > 80) & (f < 120)]) > 15


def test_grothe_2021_bassoonist_bb1():
    """DAGA 2021 Fig. 3 (vector stems): a bassoonist's Bb1 in the room, every partial 1-380 on
    k x 58 Hz (the caption), within the axes; the strongest near the bassoon's first formant
    (Grothe 2014: ~540 Hz), the fundamental weak (his Fig. 5.17's text: the first harmonic isn't
    the strongest below G2)."""
    rows = _rows("grothe_2021_fig3.csv")
    k = np.array([int(r["harmonic"]) for r in rows])
    f = np.array([float(r["f_hz"]) for r in rows])
    db = np.array([float(r["db_spl"]) for r in rows])
    assert list(k) == list(range(1, 381))
    assert np.max(np.abs(1200 * np.log2(f / (58.0 * k)))) < 1.0
    assert -20.01 <= db.min() and db.max() <= 80.01
    assert 400 < f[np.argmax(db)] < 700
    assert db[0] < db[1] - 20


def test_grothe_2014_fig5_17_spectra():
    """Grothe 2014 Fig. 5.17: 41 notes Bb1-D5 in both panels, levels within -24..0 dB re each note's
    strongest; the text (p. 113): the reed pressure's first harmonic is usually the strongest,
    exceptions only below G2."""
    by = defaultdict(dict)
    for r in _rows("grothe_2014_fig5_17_spectra.csv"):
        by[(r["panel"], int(r["midi"]))][int(r["harmonic"])] = float(r["db"])
    for panel in ("reed", "sound"):
        notes = sorted(m for p, m in by if p == panel)
        assert notes == list(range(34, 75))
        for m in notes:
            lv = by[(panel, m)]
            assert set(lv) <= set(range(1, 11))
            assert -24.01 <= min(lv.values()) and max(lv.values()) > -0.6, (panel, m)
    first = [by[("reed", m)].get(1, -99) > -0.6 for m in range(43, 75)]
    assert np.mean(first) > 0.9
