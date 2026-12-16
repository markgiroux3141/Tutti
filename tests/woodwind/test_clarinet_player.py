"""The clarinet's player (``tutti.woodwind.clarinet_player``): the controls only, no sound."""

from dataclasses import replace

import numpy as np
import pytest

from tutti.woodwind import air
from tutti.woodwind import clarinet as cl
from tutti.woodwind import clarinet_player as cp

FS = air.FS_SIM


def _line(names, art="", spacing=0.3, **kw):
    return [
        cp.Note(cl.midi_of(n) - cl.WRITTEN_SHIFT, 0.3 + spacing * k, spacing, art=art, **kw)
        for k, n in enumerate(names)
    ]


def test_a_plain_line_is_clarinet_perform():
    # slurs across the break and between the vents, without the practised crossing
    line = _line(["G4", "C5", "E4", "B4", "A5"])
    line[1] = replace(line[1], slurred=True)
    line[4] = replace(line[4], slurred=True)
    perf = cp.controls(line, cp.UNPRACTISED, seed=3)
    ev = cp.events(list(perf.line), list(perf.keys))
    ref = cl.perform(ev, perf.seconds, seed=3, law="players")
    for name in ("mouth_pa", "tongue", "hole_area_m2"):
        assert np.array_equal(getattr(perf.ctl, name), getattr(ref, name)), name
    # the player itself, where no slur goes into another register
    line = _line(["G4", "C5", "E5", "B4", "A5"])
    line[2] = replace(line[2], slurred=True)
    perf = cp.controls(line, cp.UNEVEN, seed=3)
    ev = cp.events(list(perf.line), list(perf.keys))
    ref = cl.perform(ev, perf.seconds, seed=3, law="players")
    for name in ("mouth_pa", "tongue", "hole_area_m2"):
        assert np.array_equal(getattr(perf.ctl, name), getattr(ref, name)), name
    assert cp.PLAIN == cp.Habits() and cp.PLAIN.break_rule_s > 0 and cp.PLAIN.leap_dab > 0
    assert cp.PLAIN.even == 1 and cp.UNEVEN.even == 0 and cp.UNPRACTISED.even == 0


def test_lengths_follow_the_marks():
    h = cp.PLAIN
    for art, share in (("", h.detached), ("stacc", h.stacc), ("nonleg", cp.nonleg_share(0.3))):
        line = _line(["C4", "C4", "C4"], art)
        keys = cp.key_times(line, h)
        assert keys[1][1] - line[1].onset_s == pytest.approx(share * 0.3)
    keys = cp.key_times(_line(["C4", "C4"], "stmo"), h)
    assert keys[0][1] - 0.3 == pytest.approx(h.stmo_s)
    keys = cp.key_times(_line(["C4", "C4"], "ten"), h)
    assert 0.3 + 0.3 - keys[0][1] == pytest.approx(h.ten_contact_s - air.TONGUE_DELAY_S)
    line = _line(["C4", "D4", "E4"])
    line[1] = replace(line[1], slurred=True)
    keys = cp.key_times(line, h)
    assert keys[0][1] == pytest.approx(line[1].onset_s + cp.SLUR_OVERLAP_S)  # joined
    assert keys[1][1] - line[1].onset_s == pytest.approx(h.slur_last * 0.3)  # the slur's last
    own = [replace(n, own=(("length", 0.33),)) for n in _line(["C4", "C4"])]
    assert cp.key_times(own, h)[0][1] - 0.3 == pytest.approx(0.33 * 0.3)


def test_the_tongue_stops_a_tongued_note_and_dabs_a_legato_one():
    line = _line(["C4", "D4", "E4"])
    line[1] = replace(line[1], art="leg")
    perf = cp.controls(line, seed=1)
    tongue = perf.ctl.tongue
    i1, i2 = (int(round(n.onset_s * FS)) for n in line[1:])
    dab = tongue[i1 - int(0.03 * FS) : i1 + 1].max()
    assert dab == pytest.approx(cp.PLAIN.leg_depth, abs=0.02)  # a lean, not a stop
    assert tongue[i2 - int(0.02 * FS) : i2].max() == 1.0  # the next note is tongued
    assert (
        perf.ctl.mouth_pa[i1 - int(0.03 * FS) : i1].min()
        > 0.9 * perf.ctl.mouth_pa[i1 - int(0.1 * FS)]
    )


def test_accents_raise_the_breath_at_the_start_only():
    plain = cp.controls(_line(["C5"], spacing=0.8), seed=1).ctl.mouth_pa
    for art in ("acc", "sfz"):
        m = cp.controls(_line(["C5"], art, spacing=0.8), seed=1).ctl.mouth_pa
        early, late = int(0.33 * FS), int(0.8 * FS)
        assert m[early] > 1.02 * plain[early], art
        assert m[late] == pytest.approx(plain[late], rel=1e-9), art
    fp = cp.controls(_line(["C5"], "fp", spacing=0.8, vel=0.6), seed=1).ctl.mouth_pa
    loud = cp.controls(_line(["C5"], spacing=0.8, vel=0.6), seed=1).ctl.mouth_pa
    assert fp[int(0.8 * FS)] < 0.85 * loud[int(0.8 * FS)]


def test_flutter_pulses_the_breath():
    m = cp.controls(_line(["C5"], "flz", spacing=1.0), seed=1).ctl.mouth_pa
    seg = m[int(0.5 * FS) : int(1.0 * FS)]
    assert (seg.max() - seg.min()) / (2 * np.median(seg)) == pytest.approx(
        cp.PLAIN.flz_depth, abs=0.03
    )
    spec = np.abs(np.fft.rfft(seg - seg.mean()))
    assert np.fft.rfftfreq(seg.size, 1 / FS)[np.argmax(spec)] == pytest.approx(
        cp.PLAIN.flz_hz, abs=2.0
    )


def test_a_trill_is_written_out_and_ends_on_its_note():
    note = cp.Note(60, 0.3, 1.0, art="tr1")
    out = cp.trilled(note)
    assert out[0].midi == 60 and out[-1].midi == 60
    assert {n.midi for n in out} == {60, 61}
    assert all(n.slurred for n in out[1:])
    assert out[-1].onset_s + out[-1].dur_s == pytest.approx(1.3)
    assert cp.trilled(cp.Note(60, 0.3, 1.0, art="tr"))[1].midi == 62
    # between the clarion's vents the upper note's key is held less by the right hand's rule
    # twice over (the hand starts the note early and ends it late), so its share sounds as fitted
    f5 = cp.Note(cl.midi_of("F#5") - cl.WRITTEN_SHIFT, 0.3, 1.0, art="tr1")
    assert cp.crossing(f5.midi, f5.midi + 1) == "vents"
    a, b = cp.trilled(f5), cp.trilled(f5, cp.UNPRACTISED)
    assert a[1].dur_s == pytest.approx(b[1].dur_s - 2 * cp.PLAIN.vent_hand_s)
    assert a[1].onset_s == pytest.approx(b[1].onset_s + cp.PLAIN.vent_hand_s)
    assert a[-1].onset_s + a[-1].dur_s == pytest.approx(1.3)


def test_a_breath_start_keeps_the_tongue_off_and_a_taper_ends_by_the_breath():
    line = [cp.Note(67, 0.6, 1.0, vel=0.12, art="breath taper", own=(("breath_lead_s", 0.3),))]
    ctl = cp.controls(line, seed=1).ctl
    assert ctl.tongue[: int(1.44 * FS)].max() == 0.0
    assert ctl.mouth_pa[int(0.25 * FS)] == 0.0
    assert 0 < ctl.mouth_pa[int(0.4 * FS)] < ctl.mouth_pa[int(0.8 * FS)]
    assert ctl.mouth_pa[int(1.44 * FS)] < 0.2 * ctl.mouth_pa[int(0.9 * FS)]


def test_the_fingers_are_ordered_only_at_a_crossing():
    line = _line(["G4", "C5", "E5"])
    line = [line[0]] + [replace(n, slurred=True) for n in line[1:]]
    off = cp.UNPRACTISED
    base = cp.controls(line, off, seed=2)
    ev = cp.events(list(base.line), list(base.keys))
    # with nothing to order, the player's finger tracks are air.perform's
    hts = air.hole_heights(cl.KEYWORK, cp.pressed_tracks(ev, base.seconds, 2, off))
    assert np.array_equal(hts, base.ctl.hole_h_m)
    led = cp.controls(line, replace(off, break_rule_s=0.02), seed=2).ctl
    i1, i2 = (int(round(n.onset_s * FS)) for n in line[1:])
    w = int(0.06 * FS)
    assert not np.array_equal(base.ctl.hole_area_m2[i1 : i1 + w], led.hole_area_m2[i1 : i1 + w])
    assert np.array_equal(base.ctl.hole_area_m2[i2 - 100 :], led.hole_area_m2[i2 - 100 :])
    reg = cl.CI["Reg"]
    tracks = cp.pressed_tracks(ev, base.seconds, 2, replace(off, break_rule_s=0.02))
    plain = cp.pressed_tracks(ev, base.seconds, 2, off)
    late = np.argmax(tracks[:, reg] > 0.5) - np.argmax(plain[:, reg] > 0.5)
    assert late == pytest.approx(0.02 * FS, abs=2)  # going up, the register key is last
    assert cp.crossing(*(cl.midi_of(w) - 2 for w in ("G4", "C5"))) == "break"
    assert cp.crossing(*(cl.midi_of(w) - 2 for w in ("D5", "A5"))) == "vents"
    assert cp.crossing(*(cl.midi_of(w) - 2 for w in ("C5", "E5"))) == ""


def test_the_push_is_only_at_a_crossing():
    line = _line(["G4", "C5", "E5"], spacing=0.5)
    line = [line[0]] + [replace(n, slurred=True) for n in line[1:]]
    base = cp.controls(line, cp.UNPRACTISED, seed=2).ctl.mouth_pa
    pushed = cp.controls(line, replace(cp.UNPRACTISED, break_push=0.15), seed=2).ctl.mouth_pa
    i1, i2 = (int(round(n.onset_s * FS)) for n in line[1:])
    k = i1 + int(0.02 * FS)
    assert pushed[k] == pytest.approx(1.15 * base[k], rel=0.01)
    assert np.array_equal(pushed[i2 - 2000 :], base[i2 - 2000 :])


def test_the_tongue_brushes_the_reed_only_at_a_wide_leap_down():
    # written F5 -> E4 (13 semitones down across the break), then C5 -> E4 (8: the fingers do it)
    line = _line(["F5", "E4", "C5", "E4"], spacing=0.5)
    line = [line[0]] + [replace(n, slurred=True) for n in line[1:]]
    base = cp.controls(line, cp.UNPRACTISED, seed=2).ctl.tongue
    brushed = cp.controls(line, seed=2)  # the player: the brush from 9 semitones
    i1, i3 = (int(round(line[k].onset_s * FS)) for k in (1, 3))
    w = int(0.05 * FS)
    assert brushed.ctl.tongue[i1 - w : i1 + w].max() == pytest.approx(0.3, abs=0.01)
    assert base[i1 - w : i1 + w].max() == 0.0
    assert np.array_equal(brushed.ctl.tongue[i3 - w :], base[i3 - w :])
    written = [cl.midi_of(w) - 2 for w in ("F5", "E4", "C5", "G4")]
    assert cp.leap_down(written[0], written[1], 9)
    assert not cp.leap_down(written[2], written[1], 9)
    assert not cp.leap_down(written[1], written[0], 9)  # up: the fingers and the breath


def test_non_legato_leaves_the_same_gap_at_any_length():
    h = cp.PLAIN
    assert cp.nonleg_share(h.nonleg_at_s) == pytest.approx(h.nonleg)
    gap = (1 - h.nonleg) * h.nonleg_at_s
    for dur in (0.25, 0.5, 1.2):
        assert dur * (1 - cp.nonleg_share(dur)) == pytest.approx(gap)
    assert cp.nonleg_share(0.1) == h.nonleg_min
    line = [cp.Note(60, 0.3, 1.2, art="nonleg"), cp.Note(60, 1.5, 0.3)]
    on, off = cp.key_times(line)[0]
    assert 1.5 - off == pytest.approx(gap)


def test_an_unknown_mark_is_refused():
    with pytest.raises(ValueError):
        cp.controls(_line(["C4"], "wobble"))
