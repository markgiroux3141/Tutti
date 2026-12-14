"""The oboe (the deep reed with its per-note player, scripts/woodwind/oboe_shell_phrase.py and
oboe_shell_k314.py): its practised data and the tracks it builds, without playing a take."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "woodwind"))

import oboe_shell_k314 as k  # noqa: E402
import oboe_shell_phrase as osph  # noqa: E402
import oboe_shell_play as osp  # noqa: E402

from tutti.woodwind import oboe as ob  # noqa: E402

TRACKS = ("lip", "breath", "tongue")


def test_every_note_of_the_chart_and_d6_has_a_line_in_tune():
    lines = k.all_lines()
    assert set(lines) == {ob.name_of(m) for m in ob.NOTES} | {"D6"}
    for nm, ln in lines.items():
        assert len(ln) >= 2, nm
        assert all(abs(q["cents"]) <= osph.CENTS for q in ln), nm
        lv = [q["level_db"] for q in ln]
        assert lv == sorted(lv) and lv[-1] - lv[0] >= 8.0, nm  # soft to loud, a real range
        # louder is more breath under a looser lip, with no gap in lip force
        assert all(
            b["pm_pa"] >= a["pm_pa"] and b["force_n"] <= a["force_n"]
            for a, b in zip(ln, ln[1:], strict=False)
        ), nm
        assert all(
            a["force_n"] - b["force_n"] <= osph.FORCE_GAP_N + 1e-9
            for a, b in zip(ln, ln[1:], strict=False)
        ), nm


def test_the_tube_fingers_d6_with_the_first_finger_lifted():
    geo = osp.geo_of(osph.TUBE)
    d6 = dict(geo.extra)[ob.midi_of("D6")]
    assert set(d6) == {"L2", "L3", "R2", "C"}
    assert dict(osp.geo_of(None).extra)[ob.midi_of("D6")] != d6  # the earlier oboe's is half-holed


def test_the_velocity_is_a_dynamic_that_rises_to_the_top():
    v = np.linspace(0.0, 1.0, 21)
    d = k.dyn_of(v)
    assert d[0] == 0.0 and abs(d[-1] - k.DYN_TOP) < 1e-12 and np.all(np.diff(d) > 0)
    assert 0.65 * k.DYN_TOP < k.dyn_of(0.3) < 0.8 * k.DYN_TOP  # most of the range lies below 0.3


def test_every_passage_builds_tracks_in_time_order_inside_the_maps():
    lines = k.all_lines()
    practice = osph.practice_of(k.TUBE)
    for passage in ("39-47", "32-47", "82-90"):
        items, meta = k.items_of(passage, lines, practice)
        top = {nm: osph.tops(nm, k.MAP) for nm in {i[0] for i in items}}
        sp = osph.spec(passage, items, k.TUBE, lines, 0, osph.MOVE_S, top, None)
        for key in TRACKS:
            t = [q[0] for q in sp[key]]
            assert all(b >= a - 1e-12 for a, b in zip(t, t[1:], strict=False)), (passage, key)
        assert min(v for _, v in sp["lip"]) >= 1.7 and max(v for _, v in sp["lip"]) <= 3.0
        assert max(v for _, v in sp["tongue"]) <= osp.TONGUE_TOUCH + 1e-12
        # a note that is not slurred on is stopped by the tongue; the fingers never go back in time
        assert sum(m["stopped"] for m in meta) > len(meta) // 2
        ts = [t for _, t in sp["notes"]]
        assert ts == sorted(ts)
        for v in sp["vibrato"]:
            assert v["t1"] - v["t0"] >= k.VIB_MIN_S - 1e-9
            assert 0.0 <= v["breath"] <= k.VIB_BREATH_MAX and 0.0 <= v["lip_n"] <= k.VIB_LIP_MAX_N


def test_bar_42s_c6_after_the_grace_is_tongued_and_a_c6_from_a_settled_note_is_brushed():
    lines = k.all_lines()
    practice = osph.practice_of(k.TUBE)
    items, meta = k.items_of("32-47", lines, practice)
    c6 = [(it, m) for it, m in zip(items, meta, strict=True) if it[0] == "C6" and m["bar"] == 42]
    assert c6 and c6[0][0][3] == "t" and "ghost" not in c6[0][0][4]
    below = [  # slurred up into C6 from a settled note: bar 37's, from B5
        it
        for prev, it in zip(items, items[1:], strict=False)
        if it[0] == "C6" and it[3] == "s" and ob.midi_of(prev[0]) < ob.midi_of("C6")
    ]
    assert below and all(it[4].get("ghost") for it in below)


def test_a_stop_a_rest_and_a_shape_in_a_phrase():
    lines = {nm: osph.line(nm, osph.MAP) for nm in ("G4", "A4")}
    items = [
        ("G4", 1.0, 0.5, "t", {"sound_s": 0.5, "shape": [(0.0, 0.5), (0.5, 0.8)]}),
        ("A4", 0.5, 0.5, "t", {"sound_s": 0.3}),
    ]
    sp = osph.spec("x", items, osph.TUBE, lines, 0, osph.MOVE_S, None, None)
    breath = np.array(sp["breath"])
    # the breath is let down in the rest (0.5 s of silence) and is up again under the tongue
    assert np.any((breath[:, 0] > 0.55) & (breath[:, 0] < 0.95) & (breath[:, 1] == 0.0))
    assert sp["notes"][1][1] == 1.0 - osph.KEY_LEAD_S  # the fingers before the tongue lets go
    # the crescendo inside the first note: the breath rises along its line
    inside = breath[(breath[:, 0] > 0.15) & (breath[:, 0] < 0.47), 1]
    assert inside[-1] > inside[0]
    # the tongue comes back on the reed at each stop
    tongue = np.array(sp["tongue"])
    assert np.sum(np.isclose(tongue[:, 0], 0.5 + osph.STOP_ON_S)) == 1
