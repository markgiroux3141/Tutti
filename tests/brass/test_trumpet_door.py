"""The door lip adopted (docs/brass/TRUMPET_PLAN.md "The door lip adopted"): the frozen tables, the
breath's mapping, the played-note checks."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from tutti.brass import trumpet as tr
from tutti.brass import trumpet_lab as lab
from tutti.brass import trumpet_tension as tension
from tutti.brass.brass import FS_SIM, hz

ROOT = Path(__file__).resolve().parents[2]


def test_the_config_is_the_fit_and_covers_the_trumpet():
    out = subprocess.run([sys.executable, str(ROOT / "scripts" / "brass" / "trumpet_door_fit.py"),
                          "write", "--check"], capture_output=True, text=True)  # fmt: skip
    assert out.returncode == 0, out.stdout + out.stderr
    cfg = lab.config()
    assert cfg["slide_m"] == pytest.approx(lab.GEO.slide_m)
    assert cfg["kick_m"] == pytest.approx(lab.GEO.kick_m)
    assert cfg["lip"] == json.loads(json.dumps(lab.LIP.__dict__))
    tab = tension.table()
    assert set(tab) == set(tr.NOTES) and all(v["ratio"] for v in tab.values())
    cents = [v["cents"] for v in tab.values()]
    assert np.sqrt(np.mean(np.square(cents))) < 8.0  # one tension per note, in tune at mf


def test_the_breath_follows_the_dynamics_and_inverts():
    for m in tr.NOTES:
        pa = [lab.breath_pa(m, lab.DYNAMICS[d]) for d in ("pp", "p", "mp", "mf", "f", "ff")]
        assert all(b >= a for a, b in zip(pa, pa[1:], strict=False)), (m, pa)
        assert pa[-1] > 1.5 * pa[0], (m, pa)
        assert lab.breath_pa(m, lab.DYNAMICS["mf"], 3.0) >= pa[3]
    m = 67
    vel, db = lab.dynamic_of(m, 1.5)
    assert lab.breath_pa(m, vel, db) == pytest.approx(1.5 * 7.0 * hz(m), rel=0.02)
    # the level the map aims at is GC's: rising with the velocity, pp under ff by 15-35 dB
    assert 15.0 < lab.level_dba(m, 1.0) - lab.level_dba(m, 0.0) < 35.0


def test_the_lips_follow_the_breath_over_gcs_whole_range():
    # docs/brass/TRUMPET_PLAN.md "The dynamic range": per note the tension against the breath
    out = subprocess.run([sys.executable, str(ROOT / "scripts" / "brass" / "trumpet_dynamics.py"),
                          "write", "--check"], capture_output=True, text=True)  # fmt: skip
    assert out.returncode == 0, out.stdout + out.stderr
    cfg = lab.config()
    assert lab.follows()
    moved = []
    for m in tr.NOTES:
        d = cfg["dynamics"][str(m)]
        t = cfg["breath"][str(m)]["target_dba"]
        # GC's pp and ff are on the path (the table's one tension stopped short of both)
        assert d["dba"][0] <= t[0] + 0.5 and d["dba"][-1] >= t[-1], m
        assert all(b > a for a, b in zip(d["dba"], d["dba"][1:], strict=False)), m
        assert all(b > a for a, b in zip(d["over"], d["over"][1:], strict=False)), m
        k = 7.0 * hz(m)
        pp, mf, ff = (lab.breath_pa(m, lab.DYNAMICS[x]) / k for x in ("pp", "mf", "ff"))
        assert d["over"][0] <= pp < mf < ff <= d["over"][-1], m
        moved.append(1200 * np.log2(lab.lip_follow(m, mf)))
        # without the follow the map is the table's own
        row = cfg["breath"][str(m)]
        assert lab.breath_pa(m, 0.0, follow=False) == pytest.approx(row["door_over"][0] * k) \
            or lab.breath_pa(m, 0.0, follow=False) > row["door_over"][0] * k  # fmt: skip
    # at mf the lips stay about where the table put them (the pieces as they were)
    assert abs(float(np.median(moved))) < 5.0 and max(abs(c) for c in moved) < 70.0
    # the low notes' lips slacken by more than a semitone from pp to ff
    lo, hi = (lab.lip_follow(53, lab.breath_pa(53, v) / (7.0 * hz(53))) for v in (0.0, 1.0))
    assert 1200 * np.log2(lo / hi) > 100.0


def test_ppp_and_fff_carry_gcs_range_on_along_the_path():
    cfg = lab.config()
    for m in tr.NOTES:
        d = cfg["dynamics"][str(m)]
        k = 7.0 * hz(m)
        ppp, pp, ff, fff = (
            lab.breath_pa(m, lab.DYNAMICS[x]) / k for x in ("ppp", "pp", "ff", "fff")
        )
        assert d["over"][0] - 1e-9 <= ppp <= pp < ff <= fff <= d["over"][-1] + 1e-9, m
    # fff asks 6 dB over ff and is held at a player's loudest: 3 dB over GC's ff and no more
    # than his loudest note (LOUD_*); a velocity outside 0-1 is its dB past the range's end
    row = cfg["breath"]["58"]
    span = row["target_dba"][-1] - row["target_dba"][0]
    assert 5.0 < 0.25 * span < 8.0
    assert lab.LOUD_OVER_FF_DB == 3.0 and row["target_dba"][-1] + 3.0 < lab.LOUD_MAX_DBA
    assert lab.breath_pa(58, 1.25) == pytest.approx(lab.breath_pa(58, 1.0, 3.0))
    assert lab.breath_pa(58, 1.0, 2.0) < lab.breath_pa(58, 1.25) == lab.breath_pa(58, 2.0)
    assert lab.breath_pa(58, -0.15) == pytest.approx(lab.breath_pa(58, 0.0, -0.15 * span))
    # the top notes are at his loudest already: B flat 5 has under 1 dB left over its ff
    top = cfg["breath"]["82"]["target_dba"][-1]
    assert 0.0 < lab.LOUD_MAX_DBA - top < 1.0
    assert lab.breath_pa(82, 1.25) == pytest.approx(lab.breath_pa(82, 1.0, lab.LOUD_MAX_DBA - top))
    # ppp is softer than pp on the low and middle notes; D5's path ends at its pp
    assert lab.breath_pa(58, -0.15) < 0.9 * lab.breath_pa(58, 0.0)
    assert lab.breath_pa(74, -0.15) == pytest.approx(lab.breath_pa(74, 0.0), rel=0.02)


def test_note_health_reads_steady_and_beating_notes():
    t = np.arange(int(0.8 * FS_SIM)) / FS_SIM
    f0 = 392.0
    tone = sum(0.5**k * np.sin(2 * np.pi * (k + 1) * f0 * t) for k in range(8))
    beat = tone * (1 + 0.3 * np.sin(2 * np.pi * 67.0 * t))
    notes = [(0.0, 67, 0.8)]
    steady = tension.note_health(tone, FS_SIM, notes)[0]
    beating = tension.note_health(beat, FS_SIM, notes)[0]
    assert steady["steady"] and steady["cyc_sd_db"] < 0.05 and steady["on_pitch"] > 0.9
    assert not beating["steady"] and beating["cyc_sd_db"] > 1.0


def test_the_third_slide_kick_is_only_where_it_is_pressed():
    # docs/brass/TRUMPET_PLAN.md TP5 "The third slide": unpressed, the kick leaves the horn's input
    # impedance the three-valve horn's (radiation.without_casing); pressed, it lowers 1-2-3's
    # resonances; only B3 (written C#4) presses it
    from dataclasses import replace

    from tutti.brass import lip_soft as ls

    three = replace(lab.GEO, kick_m=0.0)
    assert lab.n_valves(lab.GEO) == 4 and lab.n_valves(three) == 3
    for m in tr.NOTES:
        v = lab.note(lab.GEO, m)[0]
        assert v[3] == (1.0 if m in lab.KICK_NOTES else 0.0), m
    for m in (58, 64):  # open, and valve 2
        z, z3 = ls.impedance(m, geo=lab.GEO), ls.impedance(m, geo=three)
        assert np.max(np.abs(z - z3) / np.abs(z3)) < 1e-9
    p, p3 = ls.peaks(ls.impedance(59, geo=lab.GEO)), ls.peaks(ls.impedance(59, geo=three))
    assert p[2][0] < p3[2][0] * 2 ** (-10 / 1200)  # B3's own (third) resonance lowered
