"""The trumpet's player: a line of notes turned into the breath, tongue, lips and pistons
(docs/brass/TRUMPET_PLAN.md, "TP5. The player"; brass.py's ``perform`` is left alone).

What a trumpeter does that ``brass.perform`` doesn't, each measured on real players
(``scripts/brass/trumpet_performance_measure.py``: URMP's trumpet parts, PHENICX-Anechoic's) and each
amount set by ``scripts/brass/trumpet_player_bench.py`` so the rendered notes measure as theirs do
(``Habits``' comments say which target each one meets):

- **The attack**: the breath builds behind the sealed tongue, the tongue opens over
  ``tongue_release_s`` (``brass.perform``: 4 ms, an attack rising in 5 ms where players' rise in
  10-15 ms), ``lead_s`` ahead of the written onset so the note sounds on time;
- **the lips find the note**: a tongued note starts with the lips ``onset_cents`` off its tension
  and settling over ``settle_s`` (players come in a few cents flat and settle in ~50-65 ms; the
  model, with the lips set exactly, starts 11-36 c sharp);
- **the ending**: before a rest the breath falls over ``breath_release_s`` with the tongue open
  (players release over ~40-45 ms dry; ``brass.perform`` closes the tongue in 4 ms), the tongue
  sealing only after;
- **detached notes within a line**: each sounds ``sounding_share`` of its spacing, the tongue
  sealing in the gap (``brass.perform``: the gap the score's);
- **slurs**: the lips retune over ``slur_s``;
- **an unsteady player**: the breath wanders slowly (``breath_wander``, a low-passed noise under
  ``wander_hz``, relative) and each note's support is a little off (``breath_scatter``, drawn per
  note), so the pitch wanders and scatters as players' do (~4 c, ~10 c). On the breath, not the
  lips: the horn holds the pitch against the lips' tension (the bench: 20 c of lip-tension noise
  gave 0.3 c of pitch, a per-note lip offset of 15 c left the spread unchanged), and the pitch
  follows the breath (40-70 c over a crescendo, TRUMPET_HANDOFF.md);
- **long notes swell** by ``swell_db`` in the middle (a messa di voce, lyrical playing);
- **the pistons** as ``brass.perform`` moves them (a lateness per piston, jitter per move, each
  stroke's speed spread: its sources);
- **the lips follow the breath** (``lips_follow_breath``; ``trumpet_lab.lip_follow``): each note's
  tension for its level, so pp to ff is in tune and the intonation's draws are sized in pitch;
- **the marks** (``LineNote.art``, ``MARKS``; docs/brass/TRUMPET_PLAN.md "Articulations"): short
  notes cut at a share of their spacing, tenuto and the tongued slur as a soft tongue (the slur's
  path with the air dipped), accents and shapes on the breath, the flutter as the tongue's roll,
  the vibrato on the lips, trills and tremolos as slurred alternations (``trill``), fast tonguing
  with a shorter stop; each fitted to the Philharmonia trumpeter where he plays it
  (``scripts/brass/trumpet_articulations.py``).

- **a player's drift** (``Habits.drift``, ``DRIFT``; docs/brass/TRUMPET_PLAN.md "A player's
  drift"): no gesture is made the same twice. Each note's gestures are the habits with a draw
  of a set size on each (the attack's speed and scoop, the note's length, the tongue's stop, a
  slur's dip, the swell, an accent's size, the vibrato), its onset is a little early or late,
  its level a little off, and the level and the pitch wander slowly over seconds. A note can
  carry its own value for any habit (``LineNote.own``), which is played exactly.

Every random draw comes from ``seed`` through ``tutti.core.common.rng``.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
from scipy import signal

from tutti.brass import brass, horn_embouchure
from tutti.brass import lips as lip_engine
from tutti.brass import trumpet_lab as lab
from tutti.brass.brass import FS_SIM
from tutti.core.common import rng
from tutti.woodwind.air import _Track


@dataclass(frozen=True)
class Habits:
    """A trumpeter's habits (seconds, cents, dB). Defaults: set by scripts/brass/trumpet_player_bench.py
    (reports/brass/trumpet/player_bench/) against the measured targets (docs/brass/TRUMPET_PLAN.md,
    TP5's table; URMP and PHENICX-Anechoic through tutti.performance.articulation)."""

    # The attack: the tongue opening over 12 ms (scripts/brass/trumpet_join_bench.py, 2026-12-03, on
    # the door lip: the rise 13-14 ms, URMP 15 / PHENICX 10; with the stop below the joins' noise
    # between the harmonics -25 / -26 dB, 8 ms -24 / -25; design: calibrated)
    tongue_release_s: float = 0.012
    tongue_close_s: float = 0.004  # brass.perform's TONGUE_MOVE_S (provisional)
    # Each tongued note starts this early, so its -20 dB point falls on the written onset (the
    # model's sound starts ~20 ms after the release; design: calibrated, error 0 ms)
    lead_s: float = 0.02
    breath_on_s: float = 0.02  # brass.perform's BREATH_ON_S (the attack's rise ignores it)
    breath_lead_s: float = 0.02  # the breath built behind the tongue (rising with it: no change)
    # The lips start under the note and settle (players come in a few cents flat and settle in
    # ~50-65 ms). The model's horn locks the pitch at once whatever the lips: -30 c moves the
    # first 30 ms from +7 to +2 c, settle_s changes nothing (design: toward the measured)
    onset_cents: float = -30.0
    settle_s: float = 0.05
    # The ending's taper (players: ~47 ms dry). The model's lips stop abruptly at threshold, so
    # the measured ending stays ~20 ms for any taper 4-70 ms (a lip-model property, the plan's
    # TP5): kept at the players' figure (provisional)
    breath_release_s: float = 0.04
    sounding_share: float = 0.91  # URMP articulated: detached notes sound 0.91 of their spacing
    # A detached note within a line: the tongue's stop (sealed) before it opens again, at least
    # this long (0: only the sounding share's gap). 30 ms (scripts/brass/trumpet_join_bench.py,
    # 2026-12-03; docs/brass/TRUMPET_PLAN.md "The door lip adopted"): the joins' dip -24 dB, the dry
    # players' (PHENICX-Anechoic) -26 (URMP's booth fills theirs to -10 / -14); their noise between
    # the harmonics -25 / -26 dB (the 4 ms seal of before: -18 / -17; dry players -22, URMP -31).
    # A tongue's portato contact lasts 25.5 ms on the alto saxophone (Hofmann & Goebl 2014); no
    # trumpet measurement found (design: calibrated).
    stop_s: float = 0.030
    # ... and the pistons moving inside it, arriving this long before the tongue opens (None:
    # they start breath_on_s before it, under the old note: 8-16 kHz bursts +5 to +7 dB at the
    # joins, inside the stop +2 / +3; URMP +1.4-2.1). Their strokes are brass.VALVE_* (provisional:
    # no measured trumpet piston timing was found). Design: calibrated.
    valve_margin_s: float | None = 0.002
    # The lips' retune over a slur. 40 ms (was 65; scripts/brass/trumpet_slur_study.py,
    # docs/brass/TRUMPET_PLAN.md TP5 "Upward lip slurs"): with 65 ms an upward lip slur's new partial
    # spoke ~55 ms in and was still building through note_health's window (the ascending notes'
    # cycle sd 0.9-1.3 dB at p / mf, the descending 0.3-0.5); with 40 ms 0.2-0.33 against
    # 0.1-0.14, and the sound's slur, 10 -> 90 % as URMP's were measured, 31 ms on the lip slurs
    # (upward 35; was 43) with a 2.8 dB dip (was 2.0): URMP 36-41.5 ms median, q25-q75 26-66, the
    # dip 2.5-3.1. Valve slurs 14.5 ms (was 20). Design: calibrated.
    slur_s: float = 0.04
    # ... at most this share of the note it leaves. 0: always slur_s. On fast slurred runs a 65 ms
    # glide leaves the model's lips mistuned for most of a 0.12 s note, and with the steepening
    # that turned to hiss (8-24 kHz +7-16 dB on the study phrase; bench 2026-12-03). 0.33 was
    # URMP's sound (a slur after a note under 0.2 s takes a median 0.33 of it), but this is the
    # lips' move, and the horn's new partial speaks after it: at 0.33 the study phrase's lip trill
    # (0.08 s notes) switched up ~30 ms in and read 50-90 c flat over the note's middle; 0.2
    # (16 ms) lands it on six seeds (scripts/brass/trumpet_slur_study.py, docs/brass/TRUMPET_PLAN.md TP5
    # "Upward lip slurs"; 0.15 the same; design: calibrated).
    slur_share: float = 0.2
    # The breath eased through a slur by this share and back over its length: players' slurs dip
    # 2.5-3 dB (URMP); the model's lips give none (they glide without a dip), and kept at full
    # pressure, upward slurs spiked the cup to 25-59 kPa (the steepening's hiss). 0.3 gives the
    # study phrase's slurs a 2.7 dB dip (players 2.5-3.1), the cup <= 23 kPa and its top back to
    # brass.perform's (8-24 kHz within 0.3 dB; design: calibrated). 0: none.
    slur_ease: float = 0.3
    legato_breath_s: float = brass.LEGATO_BREATH_S
    # The breath's slow wander: 10 % rms under 2.5 Hz gives the pitch 3.9 c rms and the level
    # 0.7 dB (URMP 3.8-4.0 c, 1.1-1.4 dB in their hall), but its peaks lift the nonlinear bore's
    # 8-16 kHz by ~5 dB on the study phrase, where the top is already too bright against Iowa: 5 %
    # (about 2 c, 0.35 dB; design: a compromise, half the players' wander)
    breath_wander: float = 0.05
    wander_hz: float = 2.5
    # The breath's noise: the air's turbulence as a noise on the mouth pressure under 2 kHz,
    # relative rms, growing with the breath: x (the breath over ``breath_noise_over`` x 7 Pa/Hz
    # x f, at least 1) ^ ``breath_noise_loud``. Design: fitted to what lies between the
    # harmonics of Iowa's and the Philharmonia trumpeter's held notes at pp, mf and ff (ours
    # within 2.3 dB of theirs; scripts/brass/trumpet_second.py breath, docs/brass/TRUMPET_PLAN.md
    # "The noise between the harmonics"; the user, 2026-12-17: "after breath sounds better").
    # None with ``breath_noise_loud`` 0: brass.BREATH_NOISE (0.003, the clarinet's fit), the
    # player until 2026-12-17 and still the horn's, the trombone's and the tuba's.
    breath_noise: float | None = 0.006
    breath_noise_loud: float = 1.0
    breath_noise_over: float = 1.5
    # Per-note support: not needed (the model's own spread across 12 notes, 15 c, is already
    # over players' 10-12 c)
    breath_scatter: float = 0.0
    swell_db: float = 0.8  # URMP lyrical: long notes +0.8 dB in the middle (articulated +0.2)
    swell_min_s: float = 0.6  # the analyzer's (articulation.SWELL_MIN_S)
    # A tongued note within a line: how far the tongue closes in the gap (1: a full seal, the
    # air stopped; under 1: a legato "da" tongue that only dips the breath, the lips buzzing
    # on; URMP's lyrical parts are 45 % legato-tongued, docs/brass/TRUMPET_PLAN.md TP5). A start
    # after a rest is always sealed.
    tongue_depth: float = 1.0
    # An upward slur across partials: the lips firmed this far past the new note's tension (cents
    # of the opening's resonance) over the slur, then settled back over slur_settle_s. On the door
    # lip a slur straight to the new tension can stay on the partial below (the E5 -> G5 slur at mf
    # hung 75 c over E5, scripts/brass/trumpet_door_checks.py slurs). Provisional: model knowledge (a
    # player lips up past the note); no measurement found. Set by trumpet_door_checks.py.
    slur_overshoot_cents: float = 60.0  # 30 still hung at mf, 60 and 100 land at p / mf / f
    slur_settle_s: float = 0.04
    # The intonation: on the door lip the pitch follows the lips' tension, not the breath (the
    # breath's wander gives 0.2-0.6 c), so a player's note-to-note spread and slow wander are on
    # the tension: per note a normal draw (cents of the opening's resonance, sd) and a slow
    # wander under wander_hz (cents rms). Set by scripts/brass/trumpet_player_bench.py against URMP's
    # 10-12 c spread and ~4 c wander.
    # (the bench, 2026-12-03: scatter 20 / 40 / 70 c -> a spread of 4.3 / 7.3 / 9.5 c; 50 c,
    # under the players' to keep each note well inside its steady window of about +-0.0125 in
    # ratio; wander 20 / 40 c -> 2.9 / 5.6 c: 30 c)
    lip_scatter_cents: float = 50.0
    lip_wander_cents: float = 30.0
    # The draws are bounded: a note's draw, and its draw with the wander on it, stay within
    # lip_draw_max_cents of tension (narrowed as the draws are). Design: 2 sd of the scatter; a
    # player hears a note leaving its slot and holds it, and the pitch's answer to the tension
    # grows past the slot's middle. Unbounded, the tail made notes no player of URMP's 10-12 c
    # spread plays: a fast ff G5 of La Rejouissance drew + 106 c (scatter + 64, wander + 42)
    # and sounded 50 c sharp and 5 dB over its twins (scripts/brass/trumpet_classics.py), and
    # single pp / p notes landed on the partial above (scripts/brass/trumpet_ends.py draws).
    # 0: unbounded.
    lip_draw_max_cents: float = 100.0
    # At a note's softest the player holds on. The lips' path ends where the note stops being
    # steady (under it the upper notes double their period: the pitch an octave low), and from
    # Bb4 up it ends at pp, so a pp note there sat on the edge: with the draws at full size 3 of
    # 16 pp Bb4s and C5s started an octave low (one for the whole note; a pp Bb4 of Gounod's
    # Ave Maria did, scripts/brass/trumpet_classics.py), none of 40 with 10 % more breath. So
    # within floor_span (share of the softest steady breath, trumpet_lab.breath_floor_pa) the
    # lips' draws shrink to floor_share at the floor itself, and the breath's wander doesn't
    # take a note under its floor. Design: a player at his softest supports the note (no
    # measurement of a player's steadiness at pp was found); set by
    # scripts/brass/trumpet_ends.py draws. floor_share 1: off.
    floor_span: float = 0.10
    floor_share: float = 0.3
    # The fingers on the pistons: a press, a release (the spring's), each finger's own lateness
    # (drawn once per take, up to valve_bias_s), a jitter per move and each stroke's speed spread.
    # brass.VALVE_* (provisional: model knowledge, after Almeida et al. 2009 on flute keys; no
    # measured trumpet piston timing was found, docs/brass/TRUMPET_PLAN.md "The joins, predicted
    # before measuring"); the trumpet's own here so a study can move them without touching
    # brass.py (the tuba's fits key on its source).
    valve_press_s: float = brass.VALVE_PRESS_S
    valve_release_s: float = brass.VALVE_RELEASE_S
    valve_bias_s: float = brass.VALVE_BIAS_S
    valve_jitter_s: float = brass.VALVE_JITTER_S
    valve_speed_spread: float = brass.VALVE_SPEED_SPREAD
    # In a slur the fingers start at the note's onset, each by its lateness (None), or are timed
    # so their mean mid-stroke falls this long after the onset; the lips' retune starts
    # slur_lip_start_s after the onset (docs/brass/TRUMPET_LEGATO_PLAN.md L4).
    slur_valve_mid_s: float | None = None
    slur_lip_start_s: float = 0.0
    # Under a legato tongue (a depth under 1) the fingers start breath_on_s before the tongue
    # opens (None), or their mean mid-stroke falls this long after it opens (negative: inside
    # the tongue's dip).
    legato_valve_mid_s: float | None = None
    # A legato-tongued note's own lead (None: lead_s, which is sized for a note started from a
    # sealed tongue; the lips never stop under a legato tongue, so the note is there at once).
    legato_lead_s: float | None = None
    # --- Articulations: the marks of LineNote.art (MARKS below), each fitted to the Philharmonia
    # trumpeter's exercises by scripts/brass/trumpet_articulations.py (docs/brass/TRUMPET_PLAN.md
    # "Articulations": his numbers and ours side by side).
    # How long a marked note is blown, as a share of its spacing to the next note, never under
    # short_min_s. The sound is about 20 ms shorter than the breath (it starts ~20 ms after the
    # tongue opens), so the shares are his sounding shares plus that: his staccato sounds 119 ms
    # of a 407 ms spacing (ours 119 of 409), his staccatissimo 124 of 457 (ours 126 of 459), his
    # nonlegato 0.69 of the spacing. Provisional as a share: he plays one tempo, so a share and
    # a fixed length can't be told apart (his double-tongued notes sound 79 ms).
    # short_min_s: no marked note is blown shorter than his shortest notes, the double-tongued
    # ones' 79 ms of sound (0.10 s of breath). It was 0.06 (design), and the staccato
    # sixteenths of Tchaikovsky's Danse napolitaine at p (0.163 s apart) came out as 30-40 ms
    # pips 9-12 dB under the line (scripts/brass/trumpet_classics.py); his staccato at 0.41 s
    # is over the floor and unchanged.
    stacc_share: float = 0.34
    stmo_share: float = 0.315
    nonleg_share: float = 0.74
    marc_share: float = (
        0.75  # provisional: model knowledge (a marcato note is accented and separated)
    )
    short_min_s: float = 0.10
    # The soft tongue ("da"): a tongued note inside a line whose tongue only dips the air. The
    # lips buzz on, so it is played as a slur is (the lips retune as the fingers move) with the
    # breath eased by this share and back: the tongue as a fast valve on the air (a closing in
    # 4-20 ms, any release) put 6-8 dB of 8-16 kHz burst on the join whatever the fingers did,
    # where the eased breath has the players' +1 to +3 dB (docs/brass/TRUMPET_LEGATO_PLAN.md
    # "The soft tongue"). Fitted to the Philharmonia trumpeter's joins measured as ours
    # (scripts/brass/trumpet_legato.py refs): his tenuto has a hole of 14.5 ms and dips 17 dB
    # (0.6: 12 ms, 16 dB), his tongued slur 37 ms and 22 dB (0.8: 21 ms, 21 dB).
    # legato_ease: every unmarked tongued note inside a line (None: the tongue stops the air).
    ten_ease: float = 0.6
    leg_ease: float = 0.8
    legato_ease: float | None = None
    # a soft-tongued note starts this early, so its dip's bottom is on the written onset
    # (design: the slur's change is centred 20 ms after its start)
    soft_lead_s: float = 0.02
    # The tongue's stop inside a line is at most stop_share of the spacing (design: stop_s's
    # 30 ms down to a spacing of 0.15 s), and under fast_spacing_s (double and triple tonguing)
    # fast_stop_share of it, fitted to the Philharmonia trumpeter's double tonguing
    # (scripts/brass/trumpet_articulations.py): at 10.5 notes a second his notes sound 0.84 of
    # the spacing and dip 14 dB, t and k alike within 0.3 dB (ours at 0.20: 0.80 and 20 dB,
    # 0.15: 0.85 and 18 dB, 0.12: 0.89 and 15 dB). How far the tongue closes doesn't move the
    # dip (0.8-1: 20-21 dB). The fast notes soft-tongued instead (0.85: sounds 0.98, dips
    # 12 dB, the other side of his) were heard beside it; the user chose the short stop
    # (2026-12-13).
    stop_share: float = 0.2
    fast_spacing_s: float = 0.14
    fast_stop_share: float = 0.12
    # Accents, on the breath: the attack this many dB over the note's level, held hold_s, then
    # falling to the level over decay_s. Provisional: model knowledge (an accent is about a
    # dynamic step, +6 dB; sfz two; fp a forte attack on a piano note); no measured trumpet
    # accents were found. Heard 2026-12-13 (the user: "accents sound good").
    accent_db: float = 6.0
    accent_hold_s: float = 0.04
    accent_decay_s: float = 0.12
    sfz_db: float = 10.0
    sfz_decay_s: float = 0.18
    fp_db: float = 12.0
    fp_hold_s: float = 0.06
    fp_decay_s: float = 0.10
    # A trill's alternations ("tr", written by trill()): the embouchure is set once (the main
    # note's intonation draw, no reach past the upper note), the breath eased by trill_ease at
    # each change (his trills dip 4.8 dB at a change).
    trill_ease: float = 0.3
    # Flutter-tonguing: the tongue's roll, closing flutter_depth of the way flutter_hz times a
    # second (his: 27 Hz).
    flutter_hz: float = 27.7
    flutter_depth: float = 0.2
    # Vibrato ("vib"): the pitch moved vibrato_cents (peak) at vibrato_hz by the lips' tension
    # (the tension it takes on each note and breath from trumpet_lab.lip_slope), from
    # vibrato_delay_s into the note, over vibrato_rise_s. URMP's lyrical trumpeters: 4.1 c rms
    # (5.8 c peak) at 4.0 Hz on 16 % of long notes (docs/brass/TRUMPET_PLAN.md TP5 "What real
    # trumpeters do"), so it plays only where marked. The delay and rise: provisional, model
    # knowledge (a vibrato starts after the note has settled).
    vibrato_hz: float = 4.0
    vibrato_cents: float = 5.8
    vibrato_delay_s: float = 0.25
    vibrato_rise_s: float = 0.3
    # The lips follow the breath: the tension that keeps each note in tune and steady at its
    # dynamic (config "dynamics", scripts/brass/trumpet_dynamics.py). False: one tension per note.
    lips_follow_breath: bool = True
    # --- A player's drift (docs/brass/TRUMPET_PLAN.md "A player's drift"). ``drift`` is the
    # degree: 0 plays the habits above exactly on every note (and bit for bit as before the
    # drift was built: ``EXACT``, what a study of a rule plays), 1 the amounts of ``DRIFT`` and
    # of the fields below. The default is the degree heard as right (the user, 2026-12-13, on
    # the real phrases at 0 / 0.5 / 1 / 1.5: "half works, anything more than that is too much
    # drift"). ``drift_sd``: a gesture's own amount in place of ``DRIFT``'s ((habit, sd), ...).
    drift: float = 0.5
    drift_sd: tuple[tuple[str, float], ...] = ()
    # The onset: early or late by a draw, its sd a share of the shorter spacing to a
    # neighbouring note, at most onset_drift_max_s. URMP's trumpeters against their scores (the
    # Air, the Arioso, Jesu; reports/brass/trumpet_pieces/): the intervals' noise is 5.8-8.6 %
    # (robust) with a lag-1 correlation of -0.42 to -0.62, the mark of independent onset
    # errors, each then 4-6 % of the interval. Those three pieces played with the drift and
    # measured the same way (scripts/brass/trumpet_pieces.py --drift 1): at 0.05 the noise was
    # 4.5-6.9 %, at 0.06 it is 4.4-7.9 %. The cap is design (no reference for long notes:
    # 6 % of a 1.5 s note is 90 ms).
    onset_drift: float = 0.06
    onset_drift_max_s: float = 0.030
    # The level: a draw per note (dB, sd) and a slow wander (dB rms, correlated over
    # slow_drift_s). URMP's trumpeters, each note's level re its pitch's mean: 1.4-1.9 dB rms
    # about the phrase's smooth contour and the contour itself 1.1-1.7 dB rms; the notes'
    # levels' lag-1 correlation +0.3. Ours on those pieces, measured the same way: 1.2-1.3 dB
    # about the contour, the contour 0.8-1.1 dB (without the drift 0.3-0.7).
    level_drift_db: float = 1.0
    level_slow_db: float = 1.2
    # The attack's strength: a tongued note's breath starts over or under the note's level by
    # a draw (dB, sd), held and let go as an accent is (accent_hold_s, accent_decay_s): the air
    # behind the tongue is never the same twice. Design: the tongue's own speed hardly moves
    # the attack (its drift of 25 % left the measured rise's spread at 18 %, URMP's 32-35 %),
    # and no measurement of the attack's level against the note's was found.
    attack_drift_db: float = 1.0
    # ... and no softer than drift_soft_room_db under GC's pp: neither draw takes a note,
    # or its start, further under his softest than that (a note written softer keeps its
    # level and drifts only louder). Design, by the failure it stops: at drift 1.5 a pp G4
    # of 0.3 s drawn 3.5 dB under pp with a start 1.1 dB under that sounded the octave below
    # throughout (scripts/brass/trumpet_drift.py listen); at 2.35 and 0.76 dB it spoke. A
    # player at his softest has that little room: ppp is pp - 4 dB and slow to sound.
    drift_soft_room_db: float = 2.0
    # The pitch's slow wander, cents of pitch (the lips move it by the note's slope): URMP's
    # notes' pitch errors have a lag-1 correlation of +0.20 to +0.27 on a spread of 10-11 c,
    # so about 5 c of it lasts over several notes. 3 c, since the notes' own draws already
    # spread the pitch as the players' (9-11 c on the three pieces against their 9-10) and
    # at 5 c the wander took it to 11-13 c.
    pitch_slow_cents: float = 3.0
    slow_drift_s: float = 6.0  # design: about two bars


# Lyrical playing: detached notes sound 0.97 of their spacing (URMP's lyrical parts, the same
# measure as Habits' 0.91; on the annotations, the lyrical parts not played as pieces here
# (Nocturne, Pavane, Chorale 1-2) sound 0.98 of their spacing, as do the Air, Jesu and Arioso
# themselves: 0.98; the articulated parts 0.93), the rest as Habits (the swell is already the
# lyrical parts'). For scripts/brass/trumpet_pieces.py.
# Since 2026-12-13 a lyrical line's tongued notes are soft-tongued (legato_ease 0.4: the air
# dips and the lips buzz on, no hole between the notes), on fingers of 20 / 30 ms up to 3 ms
# apart with the stroke's middle 20 ms into the slur, and a slur's own dip shallower (0.15):
# docs/brass/TRUMPET_LEGATO_PLAN.md's `legato40`, the user's pick by ear of 0.4 / 0.6 / 0.8
# ("the smoothest"); the tongue that stopped the air left a hole of 31 ms, 28 dB deep.
LYRICAL = Habits(
    sounding_share=0.97,
    legato_ease=0.4,
    slur_ease=0.15,
    slur_valve_mid_s=0.020,
    valve_press_s=0.020,
    valve_release_s=0.030,
    valve_bias_s=0.003,
    valve_jitter_s=0.001,
)
# The habits played exactly, with no drift: what a study of a rule or of the instrument plays,
# so that its result is the rule's and not a draw's (the player's other random parts, the
# breath's waver and the lips' scatter, are separate habits).
EXACT = Habits(drift=0.0)
LYRICAL_EXACT = replace(LYRICAL, drift=0.0)


# A player's drift: the habits that are a gesture made anew on every note, each with the draw
# it shares, how the draw acts ("x": a factor, the sd of its log; "+": added, the sd in the
# habit's unit), the amount at ``Habits.drift`` 1 and the range the gesture stays in. A gesture
# that is off (0 or None) stays off. Each draw is a normal one cut at 2 sd.
# Measured where it says so: URMP's 22 trumpet parts through tutti.performance.articulation
# (scripts/brass/trumpet_drift.py refs: each part's robust spread and its note-to-note part,
# the medians over the parts; these hold the measure's own noise and the music's intent, so
# they are upper bounds and the amounts sit at or under them). The rest is design until heard.
DRIFT: dict[str, tuple[str, str, float, float, float]] = {
    # the attack's rise: URMP 32-35 % note to note (on a 5 ms hop: noisy)
    "tongue_release_s": ("attack", "x", 0.25, 0.005, 0.040),
    # where the lips start a tongued note: URMP's scoop 14-17 c note to note
    "onset_cents": ("scoop", "+", 10.0, -60.0, -5.0),
    "settle_s": ("settle", "x", 0.25, 0.015, 0.150),
    # the ending's release: URMP 17-30 %
    "breath_release_s": ("release", "x", 0.20, 0.015, 0.120),
    # a detached note's share of its spacing: URMP 6-7 points note to note
    "sounding_share": ("length", "+", 0.04, 0.60, 0.99),
    # the marked short notes' lengths (design: no reference at more than one tempo)
    "stacc_share": ("short", "x", 0.10, 0.10, 0.95),
    "stmo_share": ("short", "x", 0.10, 0.10, 0.95),
    "nonleg_share": ("short", "x", 0.06, 0.10, 0.95),
    "marc_share": ("short", "x", 0.06, 0.10, 0.95),
    # the tongue's stop between tongued notes (design)
    "stop_s": ("stop", "x", 0.20, 0.006, 0.080),
    "stop_share": ("stop", "x", 0.20, 0.04, 0.45),
    "fast_stop_share": ("stop", "x", 0.20, 0.04, 0.45),
    # the air's dip in a slur and under a soft tongue: URMP's slurs' dips 0.8 dB note to note
    "slur_ease": ("ease", "+", 0.04, 0.02, 0.90),
    "legato_ease": ("ease", "+", 0.05, 0.05, 0.95),
    "ten_ease": ("ease", "+", 0.05, 0.05, 0.95),
    "leg_ease": ("ease", "+", 0.05, 0.05, 0.95),
    # a long note's swell: URMP 1.1 dB note to note
    "swell_db": ("swell", "+", 0.8, -1.5, 4.0),
    # the accents (design: no measured accents were found)
    "accent_db": ("accent", "+", 1.5, 1.0, 14.0),
    "sfz_db": ("accent", "+", 1.5, 1.0, 16.0),
    "fp_db": ("accent", "+", 1.5, 1.0, 18.0),
    "accent_decay_s": ("decay", "x", 0.20, 0.03, 0.5),
    "sfz_decay_s": ("decay", "x", 0.20, 0.03, 0.5),
    "fp_decay_s": ("decay", "x", 0.20, 0.03, 0.5),
    # the vibrato: URMP's vibrato notes' rate 0.4-0.5 Hz and depth 0.8-1.0 c rms note to note
    "vibrato_hz": ("vibrato rate", "+", 0.3, 3.0, 7.0),
    "vibrato_cents": ("vibrato depth", "x", 0.20, 0.5, 30.0),
    "vibrato_delay_s": ("vibrato delay", "x", 0.30, 0.02, 1.5),
    # the flutter's roll (the Philharmonia trumpeter's: 27.3-29.2 Hz over his files)
    "flutter_hz": ("flutter", "x", 0.03, 15.0, 40.0),
}
DRIFT_CUT_SD = 2.0


@dataclass
class LineNote:
    """A note of a line (concert MIDI): its onset and its written length (seconds), whether it
    is slurred from the note before, a dynamic re the line's level (dB), its marks (``art``:
    ``MARKS``, space separated) and the level's shape inside it (``shape``: (share of its length,
    dB re its own level) points, e.g. a crescendo ((0, 0), (1, 8)); empty: the player's own
    swell on long notes). ``own``: this note's own value for any of the player's gestures
    (``DRIFT``'s habits; (habit, value), ...), played exactly: over the rule and its drift."""

    midi: int
    onset_s: float
    dur_s: float
    slurred: bool = False
    vel: float = 0.5
    dyn_db: float = 0.0
    art: str = ""
    shape: tuple[tuple[float, float], ...] = ()
    own: tuple[tuple[str, float], ...] = ()


# The marks a note can carry (LineNote.art):
#   ten     tenuto: its full length, a soft tongue
#   leg     legato-tongued (a "tongued slur"): the tongue dips the breath, the lips buzz on
#   nonleg  detached, shorter than the default
#   stacc   staccato        stmo  staccatissimo
#   acc     accent (>)      marc  marcato (^): accented and separated
#   sfz     sforzando       fp    forte-piano
#   flz     flutter-tongued
#   vib     with vibrato
MARKS = ("ten", "leg", "nonleg", "stacc", "stmo", "acc", "marc", "sfz", "fp", "flz", "vib", "tr")


def from_phrase(notes) -> list[LineNote]:
    """``study.Phrase.notes`` ((onset, length, midi, velocity, slurred into it)) as a line."""
    return [LineNote(int(m), float(s), float(d), bool(lg), float(v)) for s, d, m, v, lg in notes]


# A trill as the Philharmonia trumpeter plays it (scripts/brass/trumpet_articulations.py refs,
# 13 semitone trills at forte): 7.4 cycles a second (7.0 over the first changes, 7.6 over the
# last), the main note held 0.11 s first, the upper note 0.47 of each cycle.
TRILL_HZ = 7.4
TRILL_START_S = 0.11
TRILL_UPPER_SHARE = 0.47


def trill(
    note: LineNote, interval: int = 1, rate_hz: float = TRILL_HZ, start_s: float = TRILL_START_S,
    upper_share: float = TRILL_UPPER_SHARE,
) -> list[LineNote]:  # fmt: skip
    """``note`` trilled with the note ``interval`` semitones above (a tremolo: a wider
    interval): the main note for ``start_s``, then slurred alternations at ``rate_hz`` cycles a
    second, ending on the main note. The first note keeps ``note``'s attack; marks and shape
    are not carried (a trilled note's level is its own)."""
    period = 1.0 / rate_hz
    cycles = int((note.dur_s - start_s) / period)
    if cycles < 1:
        return [note]
    out = [LineNote(note.midi, note.onset_s, start_s, note.slurred, note.vel, note.dyn_db)]
    t = note.onset_s + start_s
    for _ in range(cycles):
        up, down = upper_share * period, (1 - upper_share) * period
        out.append(LineNote(note.midi + interval, t, up, True, note.vel, note.dyn_db, "tr"))
        out.append(LineNote(note.midi, t + up, down, True, note.vel, note.dyn_db, "tr"))
        t += period
    out[-1].dur_s = note.onset_s + note.dur_s - out[-1].onset_s
    return out


# marks that start a note with the tongue's stop, whatever the line's habit
HARD = ("stacc", "stmo", "nonleg", "marc", "acc", "sfz", "fp")
SHORT_REST_S = 0.05  # ... after a note its mark cuts short (design)
REST_S = 0.12  # a gap this long after a note's written end is a rest (the breath released)
WANDER_RATE_HZ = 200.0


def _draws(seed: int, name: str, count: int) -> np.ndarray:
    """``count`` normal draws cut at DRIFT_CUT_SD, from their own stream."""
    z = rng(seed, f"trumpet player drift {name}").standard_normal(count)
    return np.clip(z, -DRIFT_CUT_SD, DRIFT_CUT_SD)


def _slow(seed: int, name: str, t_s: np.ndarray, span_s: float) -> np.ndarray:
    """A slow wander of unit variance sampled at the times ``t_s``: white draws smoothed by a
    Gaussian of ``span_s`` (as the interpretation's tempo drift, tutti.performance.rules)."""
    raw = rng(seed, f"trumpet player drift {name}").standard_normal(len(t_s))
    kern = np.exp(-0.5 * ((t_s[:, None] - t_s[None, :]) / span_s) ** 2)
    return (kern @ raw) / np.sqrt(np.sum(kern**2, axis=1))


def timed(line: list[LineNote], habits: Habits | None = None, seed: int = 1) -> list[LineNote]:
    """The line as the player times it: each onset early or late by its draw
    (``Habits.onset_drift``), the gap to the next note kept where the notes join (a note
    before a rest ends where it was written to). ``controls`` plays this line; a script that
    measures the played notes reads their onsets here. Without drift: the line itself. A
    trill's alternations keep their own time."""
    h = habits or Habits()
    if not (h.drift and h.onset_drift) or not line:
        return line
    z = _draws(seed, "onset", len(line))
    on = np.array([note.onset_s for note in line])
    ends = on + np.array([note.dur_s for note in line])
    new = on.copy()
    for k, note in enumerate(line):
        if "tr" in note.art.split():
            continue
        near = [on[j + 1] - on[j] for j in (k - 1, k) if 0 <= j < len(line) - 1]
        spacing = min(near) if near else note.dur_s
        sd = min(h.onset_drift * spacing, h.onset_drift_max_s)
        new[k] = on[k] + h.drift * sd * z[k]
    new = np.maximum.accumulate(np.maximum(new, min(on[0], 0.06)))
    out = []
    for k, note in enumerate(line):
        end = ends[k]
        if k + 1 < len(line):
            gap = on[k + 1] - ends[k]
            # joined notes keep their gap; a rest stays a rest
            end = new[k + 1] - gap if gap <= REST_S else min(end, new[k + 1] - REST_S - 1e-3)
        out.append(replace(note, onset_s=float(new[k]), dur_s=float(max(end - new[k], 0.02))))
    return out


def _note_habits(h: Habits, line: list[LineNote], seed: int) -> list[Habits]:
    """Each note's habits: the rule, its drift (``DRIFT`` at the degree ``Habits.drift``), the
    note's own values over both."""
    if not h.drift and not any(note.own for note in line):
        return [h] * len(line)
    table = dict(DRIFT)
    for name, sd in h.drift_sd:
        table[name] = (table[name][0], table[name][1], sd, *table[name][3:])
    z = {key: _draws(seed, key, len(line)) for key in dict.fromkeys(v[0] for v in table.values())}
    out = []
    for k, note in enumerate(line):
        vals: dict[str, float] = {}
        if h.drift:
            for name, (key, kind, sd, lo, hi) in table.items():
                rule = getattr(h, name)
                if not rule:  # a gesture that is off stays off
                    continue
                d = h.drift * sd * float(z[key][k])
                vals[name] = min(max(rule * np.exp(d) if kind == "x" else rule + d, lo), hi)
        for name, _value in note.own:
            if name not in DRIFT:
                raise ValueError(f"a note's own {name!r} is not one of the gestures (DRIFT)")
        vals.update(dict(note.own))
        out.append(replace(h, **vals) if vals else h)
    return out


def controls(
    line: list[LineNote], chart: brass.Chart, seconds: float, habits: Habits | None = None,
    seed: int = 1, moves: list | None = None,
) -> brass.Controls:  # fmt: skip
    """The controls for the line (concert pitches; the chart gives each note's valves and lip
    tension, as for ``brass.perform``; ``habits`` default: ``Habits()``). ``moves``: a list
    given is filled with each note's (the note whose embouchure it is played with, the
    lips' move into it from, to; s), for ``simulate``. The controls are the same either way."""
    h = habits or Habits()
    line = timed(line, h, seed)
    hs = _note_habits(h, line, seed)
    n = int(round(seconds * FS_SIM))
    g = rng(seed, "trumpet player")
    first = chart.note(line[0].midi)
    pistons = [_Track(n, float(first[0][k])) for k in range(chart.n_valves)]
    breath = _Track(n, 0.0)
    tongue = _Track(n, 1.0)
    lips = _Track(n, first[1])
    # The three fingers' draws from the player's stream; a piston past them (the third slide's
    # kick, trumpet_lab.Kicked) from its own, so a line without a kicked note plays bit for bit
    # as on the three-valve horn and the other draws stay where they were.
    gk = rng(seed, "trumpet player kick")
    bias = g.uniform(0.0, h.valve_bias_s, min(chart.n_valves, 3))
    if chart.n_valves > 3:
        bias = np.append(bias, gk.uniform(0.0, h.valve_bias_s, chart.n_valves - 3))
    target = np.asarray(first[0], dtype=float).copy()
    scatter = 1 + (g.normal(0.0, h.breath_scatter, len(line)) if h.breath_scatter else 0.0)
    scatter = np.broadcast_to(scatter, (len(line),))
    lip_draw = g.normal(0.0, h.lip_scatter_cents, len(line)) if h.lip_scatter_cents else None
    if lip_draw is not None and h.lip_draw_max_cents:
        lip_draw = np.clip(lip_draw, -h.lip_draw_max_cents, h.lip_draw_max_cents)
    lip_off = np.ones(len(line)) if lip_draw is None else 2 ** (lip_draw / 1200)
    idx = {id(note): k for k, note in enumerate(line)}
    # the level's drift: each note's draw and the slow wander where the note starts (dB)
    onsets = np.array([note.onset_s for note in line])
    lvl = np.zeros(len(line))
    if h.drift and h.level_drift_db:
        lvl += h.drift * h.level_drift_db * _draws(seed, "level", len(line))
    if h.drift and h.level_slow_db:
        lvl += h.drift * h.level_slow_db * _slow(seed, "level slow", onsets, h.slow_drift_s)

    def dyn(note: LineNote) -> float:
        return note.dyn_db + float(lvl[idx[id(note)]])

    attack = np.zeros(len(line))  # each tongued start's breath re the note's level (dB)
    if h.drift and h.attack_drift_db:
        attack = h.drift * h.attack_drift_db * _draws(seed, "attack level", len(line))

    if h.drift and (np.any(lvl < 0) or np.any(attack < 0)):
        # ... neither under the room a player has below his pp (drift_soft_room_db)
        for k, note in enumerate(line):
            lo, hi = lab.level_dba(note.midi, 0.0), lab.level_dba(note.midi, 1.0)
            vel = min(max(note.vel, 0.0), 1.0)
            written = lab.level_dba(note.midi, vel) - lo + (note.vel - vel) * (hi - lo)
            written += note.dyn_db  # dB over his pp
            least = min(written, -h.drift_soft_room_db)
            lvl[k] = max(lvl[k], least - written)
            attack[k] = max(attack[k], min(0.0, least - written - lvl[k]))

    def pa(note: LineNote, db: float = 0.0) -> float:
        # the breath for the note's level: its velocity and dynamic (and a swell's dB) through
        # the trumpet's breath map (trumpet_lab.breath_pa: Fletcher & Tarnopolsky's levels)
        base = lab.breath_pa(note.midi, note.vel, dyn(note) + db, h.lips_follow_breath)
        return base * float(scatter[idx[id(note)]])

    def narrow(note: LineNote) -> float:
        """The share of the intonation's draws a note takes. The spread and the wander were set
        in the lips' tension at mf against players' pitch (URMP), and the pitch answers the
        tension more steeply when loud (trumpet_lab.lip_slope: x 2-3 at ff), so a loud note's
        draws are narrowed by its slope at mf over its slope at its own breath and its pitch
        spreads as at mf (design: the players' spread is of the pitch they hear; unnarrowed the
        ff scattered 21 c rms, worst +44 c, scripts/brass/trumpet_dynamics.py check). Never
        widened; 1 without the lips' path. A note on another embouchure than the lip's own
        takes ``trumpet_lab.draw_x`` of them (the pitch spread of the lips they were sized on)."""
        if not (h.lips_follow_breath and lab.follows()):
            return 1.0
        k_hz = brass.BREATH_K_PA_HZ * brass.hz(note.midi)
        here = lab.lip_slope(note.midi, lab.breath_pa(note.midi, note.vel, dyn(note)) / k_hz)
        ref = lab.lip_slope(note.midi, lab.breath_pa(note.midi, lab.DYNAMICS["mf"]) / k_hz)
        return min(1.0, ref / max(here, 0.05)) * lab.draw_x(note.midi)

    floored = h.floor_share < 1.0 and h.lips_follow_breath and lab.follows()

    def hold(note: LineNote) -> float:
        """The share of the lips' draws a note keeps this near its softest steady breath
        (floor_share at it, all of them from floor_span over it)."""
        if not floored:
            return 1.0
        over = lab.breath_pa(note.midi, note.vel, dyn(note)) / lab.breath_floor_pa(note.midi) - 1
        return h.floor_share + (1 - h.floor_share) * min(max(over / h.floor_span, 0.0), 1.0)

    narrows = np.array([narrow(note) * hold(note) for note in line])
    if np.any(narrows < 1.0):
        lip_off = np.where(narrows < 1.0, lip_off**narrows, lip_off)
    if h.drift and h.pitch_slow_cents and h.lips_follow_breath and lab.follows():
        # the pitch's slow wander: cents of pitch, so of tension by each note's slope; held
        # back at a note's softest as the draws are, and inside the draws' bound with them
        slow = h.drift * h.pitch_slow_cents * _slow(seed, "pitch slow", onsets, h.slow_drift_s)
        for k, note in enumerate(line):
            k_hz = brass.BREATH_K_PA_HZ * brass.hz(note.midi)
            slope = lab.lip_slope(note.midi, lab.breath_pa(note.midi, note.vel, dyn(note)) / k_hz)
            cents = 1200 * np.log2(lip_off[k]) + slow[k] / max(slope, 0.05) * hold(note)
            if h.lip_draw_max_cents:
                top = h.lip_draw_max_cents * narrows[k]
                cents = min(max(cents, -top), top)
            lip_off[k] = 2 ** (cents / 1200)

    def valves_to(t: float, valves: np.ndarray, arrive: float | None = None) -> None:
        """The pistons toward ``valves``: each finger starting at ``t`` plus its lateness
        (``arrive``: timed so the fingers' mean stroke is that share done at ``t``, 1 its end,
        0.5 its middle; each finger's lateness about that mean)."""
        nonlocal target
        new = np.asarray(valves, dtype=float)
        for k in np.flatnonzero(new != target):
            press = new[k] > 0
            gg = g if k < 3 else gk
            late = bias[k] + h.valve_jitter_s * gg.standard_normal()
            base = h.valve_press_s if press else h.valve_release_s
            dur = base * max(0.3, 1 + h.valve_speed_spread * gg.standard_normal())
            if arrive is not None:
                start = t - arrive * dur + late - 0.5 * h.valve_bias_s
            else:
                start = t + max(0.0, late)
            pistons[k].ramp(start, dur, new[k], "press" if press else "release")
        target = new

    def tongue_of(k: int) -> tuple[float, float]:
        """How the tongue starts note ``k`` inside a line: (how far it closes, its stop)."""
        spacing = line[k].onset_s - line[k - 1].onset_s
        hn = hs[k]
        share = hn.fast_stop_share if spacing < h.fast_spacing_s else hn.stop_share
        return h.tongue_depth, min(hn.stop_s, share * spacing)

    def soft_of(k: int) -> float | None:
        """A tongued note inside a line as a soft tongue: the share its air dips (None: the
        tongue stops the air: a note with a hard mark, or after a note cut short)."""
        marks = line[k].art.split()
        if cut_t is not None or any(m in marks for m in HARD):
            return None
        if "ten" in marks:
            return hs[k].ten_ease
        if "leg" in marks:
            return hs[k].leg_ease
        return hs[k].legato_ease

    def sounds_s(k: int) -> float | None:
        """A marked note's sounding length (None: the line's share, cut at the next note)."""
        note = line[k]
        marks = note.art.split()
        hn = hs[k]
        share = (hn.stmo_share if "stmo" in marks else hn.stacc_share if "stacc" in marks
                 else hn.marc_share if "marc" in marks
                 else hn.nonleg_share if "nonleg" in marks else None)  # fmt: skip
        if share is None:
            return None
        spacing = line[k + 1].onset_s - note.onset_s if k + 1 < len(line) else note.dur_s
        return min(max(share * min(spacing, note.dur_s), h.short_min_s), note.dur_s)

    def accent_of(k: int, marks: list[str]) -> tuple[float, float, float] | None:
        """A marked attack on the breath: (dB over the note's level, held s, decay s)."""
        hn = hs[k]
        if "fp" in marks:
            return hn.fp_db, h.fp_hold_s, hn.fp_decay_s
        if "sfz" in marks:
            return hn.sfz_db, h.accent_hold_s, hn.sfz_decay_s
        if "acc" in marks or "marc" in marks:
            return hn.accent_db, h.accent_hold_s, hn.accent_decay_s
        return None

    def shape_to(note: LineNote, t0: float, t1: float) -> None:
        """The level's shape inside the note written on the breath from ``t0`` to ``t1`` (even
        in dB between its points; the breath for each level from the map)."""
        i0, i1 = int(round(t0 * FS_SIM)), min(int(round(t1 * FS_SIM)), n)
        if i1 - i0 < 2:
            return
        pts = sorted(note.shape)
        share = (np.arange(i0, i1) / FS_SIM - note.onset_s) / note.dur_s
        knots = np.linspace(share[0], share[-1], 24)
        db = np.interp(knots, [q[0] for q in pts], [q[1] for q in pts])
        pas = np.log([max(pa(note, float(d)), 1e-3) for d in db])
        seg = np.exp(np.interp(share, knots, pas))
        # joined to what the breath is doing at t0 (the attack's ramp) over 20 ms
        nj = min(int(0.02 * FS_SIM), i1 - i0)
        w = np.linspace(0.0, 1.0, nj)
        seg[:nj] = (1 - w) * breath.a[i0 : i0 + nj] + w * seg[:nj]
        breath.a[i0:i1] = seg
        breath.a[i1:] = seg[-1]

    sounding = False
    anchor_off = 1.0
    anchor_midi = line[0].midi
    emb: list[tuple[int, float, float]] = []  # per note: its embouchure's note, the move
    lip_own = np.ones(len(line))  # each note's draw as played (a trill's notes: its first's)
    cut_t = None  # the note before's own sounding end, where its mark sets one
    starts: list[float] = []  # per note: from when the lips are this note's
    rolls: list[tuple[float, float, int]] = []  # flutter-tongued stretches (and their note)
    vibs: list[tuple[float, float, int, int]] = []
    for k, note in enumerate(line):
        hn = hs[k]  # this note's gestures: the habits with its drift and its own values
        marks = note.art.split()
        valves, f_nom = chart.note(note.midi)
        if "tr" in marks:  # a trill's notes: the embouchure of the note it started on
            f_l = f_nom * anchor_off
        else:
            anchor_off = float(lip_off[k])
            anchor_midi = note.midi
            f_l = f_nom * anchor_off
        lip_own[k] = anchor_off
        nxt = line[k + 1] if k + 1 < len(line) else None
        end = note.onset_s + note.dur_s
        short = sounds_s(k)
        if short is not None:
            end = note.onset_s + short
        # a note cut short by its mark ends on the breath wherever the gap leaves room for it
        # (one kind of ending for any share: the tongue's cut sounded 25 ms longer)
        rest_after = nxt is None or nxt.onset_s - end > (REST_S if short is None else SHORT_REST_S)
        t_on = note.onset_s - h.lead_s
        acc = None
        soft = soft_of(k) if sounding and not note.slurred else None
        if (note.slurred or soft is not None) and sounding:
            # the slur: the lips retune as the valves move, the breath to the new note's (a
            # soft-tongued note the same, started soft_lead_s early, its air dipped further)
            t0 = note.onset_s if soft is None else note.onset_s - h.soft_lead_s
            ease = h.trill_ease if "tr" in marks else hn.slur_ease if soft is None else soft
            if h.slur_valve_mid_s is None:
                valves_to(t0, valves)
            else:
                valves_to(t0 + h.slur_valve_mid_s, valves, arrive=0.5)
            spacing = note.onset_s - line[k - 1].onset_s
            slur = min(h.slur_s, h.slur_share * spacing) if h.slur_share else h.slur_s
            up = note.midi > line[k - 1].midi
            # The lips find the new partial at its own tension (past it on an upward slur), then
            # settle where this note's intonation draw puts them, inside the partial's slot: the
            # draw (lip_scatter_cents, sd 50 c) taken into the slur itself took the lips out of
            # the partial's window (draws of +74 to +91 c: the partial above; -68 c under the
            # overshoot: the partial below), where a tongued note, already speaking, holds against
            # the same draws. The study phrase over six seeds: 38 of 384 notes off by 50 c before,
            # 3 with this and slur_share 0.2 (docs/brass/TRUMPET_PLAN.md TP5 "Upward lip slurs")
            t_lip = t0 + h.slur_lip_start_s
            starts.append(t_lip)
            emb.append((anchor_midi, t_lip, t_lip + slur))
            if h.slur_overshoot_cents and up and "tr" not in marks:
                lips.ramp(t_lip, slur, f_nom * 2 ** (h.slur_overshoot_cents / 1200))
            else:
                lips.ramp(t_lip, slur, f_nom)
            lips.ramp(t_lip + slur, h.slur_settle_s, f_l)
            if ease:
                breath.ramp(t0, 0.5 * slur, pa(note) * (1 - ease))
                breath.ramp(t0 + 0.5 * slur, slur, pa(note))
            else:
                breath.ramp(t0, h.legato_breath_s, pa(note))
            t_shape = t0 + 1.5 * slur
        else:
            depth, stop = tongue_of(k) if sounding else (1.0, h.stop_s)
            sealed = sounding and depth >= 1.0
            if sounding and depth < 1.0 and h.legato_lead_s is not None:
                t_on = note.onset_s - h.legato_lead_s
            if sounding:  # a tongued note in the line: the tongue closes in the gap
                prev = line[k - 1]
                gap_t = cut_t
                if gap_t is None:
                    gap_t = prev.onset_s + hs[k - 1].sounding_share * (note.onset_s - prev.onset_s)
                shut = min(gap_t, t_on - stop - h.tongue_close_s)
                tongue.ramp(shut, h.tongue_close_s, depth)
            # the breath toward the note's level (from breath_lead_s before the tongue opens:
            # built behind the sealed tongue when breath_lead_s >= breath_on_s), the release
            acc = accent_of(k, marks)
            if acc is None and attack[k]:
                acc = (float(attack[k]), h.accent_hold_s, hn.accent_decay_s)
            first_db = note.shape[0][1] if note.shape and note.shape[0][0] <= 0 else 0.0
            breath.ramp(t_on - h.breath_lead_s, h.breath_on_s,
                        pa(note, first_db + (acc[0] if acc else 0.0)))  # fmt: skip
            if sealed and h.valve_margin_s is not None:
                # the pistons inside the tongue's stop: arriving valve_margin_s before it opens
                valves_to(t_on - h.valve_margin_s, valves, arrive=1.0)
            elif sounding and depth < 1.0 and h.legato_valve_mid_s is not None:
                valves_to(t_on + h.legato_valve_mid_s, valves, arrive=0.5)
            else:
                valves_to(t_on - h.breath_on_s, valves)
            if sounding and depth < 1.0:
                # a legato tongue: the lips buzz on, retuning to the new note as in a slur
                spacing = note.onset_s - line[k - 1].onset_s
                slur = min(h.slur_s, h.slur_share * spacing) if h.slur_share else h.slur_s
                lips.ramp(t_on, slur, f_l)
                starts.append(t_on)
                emb.append((anchor_midi, t_on, t_on + slur))
            else:
                lips.ramp(t_on - h.breath_on_s, 3e-4, f_l * 2 ** (hn.onset_cents / 1200))
                lips.ramp(t_on, hn.settle_s, f_l)
                starts.append(t_on - h.breath_on_s)
                t_set = t_on - h.breath_on_s
                emb.append((anchor_midi, t_set - EMBOUCHURE_SET_S, t_set))
            tongue.ramp(t_on, hn.tongue_release_s, 0.0, "release")
            sounding = True
            t_shape = note.onset_s + 0.02
            if acc:
                breath.ramp(note.onset_s + acc[1], acc[2], pa(note, first_db))
                t_shape = note.onset_s + acc[1] + acc[2]
        if note.shape:
            shape_to(note, t_shape, end)
        elif hn.swell_db and note.dur_s >= h.swell_min_s and short is None:
            # a messa di voce: the breath up toward the middle and back (after the onset ramps)
            mid = note.onset_s + 0.5 * note.dur_s
            breath.ramp(note.onset_s + 0.1 * note.dur_s, mid - note.onset_s - 0.1 * note.dur_s,
                        pa(note, hn.swell_db))  # fmt: skip
            breath.ramp(mid, 0.4 * note.dur_s, pa(note))
        if "flz" in marks:
            rolls.append((note.onset_s + 0.02, end, k))
        if "vib" in marks:
            vibs.append((note.onset_s, end, note.midi, k))
        cut_t = None
        if rest_after:
            # the ending: the breath released, the tongue sealing once it's down
            breath.ramp(end - hn.breath_release_s, hn.breath_release_s, 0.0)
            tongue.ramp(end + 0.01, h.tongue_close_s, 1.0)
            sounding = False
        elif short is not None:
            cut_t = end
    for t0, t1, k in rolls:  # the flutter: the tongue's roll over what the line's tongue does
        i0, i1 = int(t0 * FS_SIM), min(int(t1 * FS_SIM), n)
        roll = 0.5 - 0.5 * np.cos(2 * np.pi * hs[k].flutter_hz * np.arange(i1 - i0) / FS_SIM)
        tongue.a[i0:i1] = np.maximum(tongue.a[i0:i1], h.flutter_depth * roll)
    mouth = breath.a
    noise = signal.sosfilt(
        signal.butter(2, 2000 / (FS_SIM / 2), output="sos"),
        rng(seed, "trumpet player breath").standard_normal(n),
    )
    noise /= max(float(np.sqrt(np.mean(noise**2))), 1e-30)

    def per_note(vals: np.ndarray) -> np.ndarray:
        """A value per note as a track: each note's from when the lips are its own, the steps
        eased over 5 ms each way."""
        out = np.ones(n)
        edges = [int(max(t0, 0.0) * FS_SIM) for t0 in starts] + [n]
        edges[0] = 0
        for k in range(len(line)):
            out[edges[k] : max(edges[k + 1], edges[k])] = vals[k]
        w = int(0.005 * FS_SIM)
        return np.convolve(np.pad(out, w, mode="edge"), np.ones(2 * w + 1) / (2 * w + 1), "valid")

    noise_rel = brass.BREATH_NOISE if h.breath_noise is None else h.breath_noise
    if h.breath_noise_loud:
        # ... growing with the breath over the note's own scale (7 Pa/Hz x f)
        over = breath.a / (7.0 * per_note(np.array([brass.hz(note.midi) for note in line])))
        loud = np.maximum(over / h.breath_noise_over, 1.0) ** h.breath_noise_loud
        mouth = mouth * (1 + noise_rel * loud * noise)
    else:
        mouth = mouth * (1 + noise_rel * noise)

    if h.breath_wander:
        # drawn at WANDER_RATE_HZ and interpolated (a 1-2.5 Hz filter at the sample rate is
        # numerically degenerate: its zero-phase edges swamped the normalization, 2026-12-03)
        nl = int(seconds * WANDER_RATE_HZ) + 2
        w = signal.sosfiltfilt(
            signal.butter(2, h.wander_hz / (WANDER_RATE_HZ / 2), output="sos"),
            rng(seed, "trumpet player wander").standard_normal(nl),
        )
        w /= max(float(np.sqrt(np.mean(w**2))), 1e-30)
        w = np.interp(np.arange(n) / FS_SIM, np.arange(nl) / WANDER_RATE_HZ, w)
        wandered = mouth * np.maximum(1 + h.breath_wander * w, 0.0)
        if floored:
            # ... never under a note's softest steady breath, where the player means to be at
            # it or over it (the attack's rise, the release and the rests are as they were)
            floor = per_note(np.array([lab.breath_floor_pa(note.midi) for note in line]))
            wandered = np.where(
                breath.a >= floor, np.maximum(wandered, np.minimum(mouth, floor)), wandered
            )
        mouth = wandered
    lip_hz = lips.a

    if h.lip_wander_cents:
        nl = int(seconds * WANDER_RATE_HZ) + 2
        w = signal.sosfiltfilt(
            signal.butter(2, h.wander_hz / (WANDER_RATE_HZ / 2), output="sos"),
            rng(seed, "trumpet player lip wander").standard_normal(nl),
        )
        w /= max(float(np.sqrt(np.mean(w**2))), 1e-30)
        w = np.interp(np.arange(n) / FS_SIM, np.arange(nl) / WANDER_RATE_HZ, w)
        if np.any(narrows < 1.0):  # a loud note's wander narrowed as its scatter (narrow)
            w = w * per_note(narrows)
        cents = h.lip_wander_cents * w
        if h.lip_draw_max_cents:  # the note's draw and the wander together stay in the bound
            own = per_note(1200 * np.log2(lip_own))
            top = h.lip_draw_max_cents * per_note(narrows)
            cents = np.clip(own + cents, -top, top) - own
        lip_hz = lip_hz * 2 ** (cents / 1200)
    if h.vibrato_cents and vibs:
        t = np.arange(n) / FS_SIM
        cents = np.zeros(n)
        for t0, t1, midi, k in vibs:
            i0, i1 = int(t0 * FS_SIM), min(int(t1 * FS_SIM), n)
            if i1 - i0 < 2:
                continue
            hn = hs[k]
            rise = np.clip((t[i0:i1] - t0 - hn.vibrato_delay_s) / h.vibrato_rise_s, 0.0, 1.0)
            # the tension that moves the pitch that far, at the note's breath
            over = float(np.median(breath.a[i0:i1])) / (7.0 * brass.hz(midi))
            depth = hn.vibrato_cents / max(lab.lip_slope(midi, over), 0.05)
            cents[i0:i1] = depth * rise * np.sin(2 * np.pi * hn.vibrato_hz * (t[i0:i1] - t0))
        lip_hz = lip_hz * 2 ** (cents / 1200)
    if h.lips_follow_breath and lab.follows():
        # the lips follow the breath: each note's tension for its level (trumpet_lab.lip_follow),
        # read off the breath as the player means it (before its noise and wander)
        follow = np.ones(n)
        edges = [int(max(t0, 0.0) * FS_SIM) for t0 in starts] + [n]
        edges[0] = 0
        for k, note in enumerate(line):
            i0, i1 = edges[k], max(edges[k + 1], edges[k])
            follow[i0:i1] = lab.lip_follow(note.midi, breath.a[i0:i1] / (7.0 * brass.hz(note.midi)))
        w = int(0.005 * FS_SIM)
        follow = np.convolve(
            np.pad(follow, w, mode="edge"), np.ones(2 * w + 1) / (2 * w + 1), "valid"
        )
        lip_hz = lip_hz * follow
    valves = np.stack([t.a for t in pistons], axis=1)
    if moves is not None:
        moves.extend(emb)
    return brass.Controls(mouth, tongue.a, lip_hz, valves)


# Where two notes of a line have different embouchures (trumpet_lab.embouchure_of: the low
# register's wider, lighter lips) and the lips don't glide between them (a note tongued from
# the breath's start), the embouchure is set over this long, ending where the lips take the
# note's tension (the horn's horn_player.EMBOUCHURE_SET_S; design). Into a slurred or
# legato-tongued note it moves with the lips' glide.
EMBOUCHURE_SET_S = 0.02


def embouchure(moves: list[tuple[int, float, float]], n: int):
    """The lips' width (m) and mass law (``Lip.mu_hz``) through a take from ``controls``'
    ``moves``: one (width_m, mu_hz) where every note has the same, else two tracks of ``n``
    samples at FS_SIM."""
    vals = [lab.embouchure_of(m) for m, _t0, _t1 in moves]
    if len(set(vals)) <= 1:
        return vals[0] if vals else (lab.LIP.width_m, lab.LIP.mu_hz)
    ts, ws, ms = [0.0], [vals[0][0]], [vals[0][1]]
    for k in range(1, len(moves)):
        if vals[k] == vals[k - 1]:
            continue
        t0 = max(moves[k][1], ts[-1])
        t1 = max(moves[k][2], t0 + 1.0 / FS_SIM)
        ts += [t0, t1]
        ws += [vals[k - 1][0], vals[k][0]]
        ms += [vals[k - 1][1], vals[k][1]]
    t = np.arange(n) / FS_SIM
    return np.interp(t, ts, ws), np.interp(t, ts, ms)


def simulate(
    horn: brass.Horn, ctl: brass.Controls, moves: list[tuple[int, float, float]],
    net: brass.Network | None = None, nl: float = 0.0, radiation=None,
    engine: str | None = None, lip: lip_engine.Lip | None = None,
) -> dict:  # fmt: skip
    """``lips.simulate`` with each note's own lips (``trumpet_lab.lip_for``): the one lip
    where the line has one embouchure (from B flat 4 up ``trumpet_lab.LIP``, the take as it
    was), the two as tracks where it crosses between them (``horn_embouchure.simulate``, the
    Rust loop's ``embouchure``). ``moves``: ``controls``' for this line. ``lip``: the lip the
    embouchure is set on (a study's variant of ``trumpet_lab.LIP``; its width and mass law are
    the note's)."""
    base = lab.LIP if lip is None else lip
    emb = embouchure(moves, ctl.lip_hz.size)
    if isinstance(emb[0], float):
        own = (lab.LIP.width_m, lab.LIP.mu_hz)
        one = base if emb == own else replace(base, width_m=emb[0], mu_hz=emb[1])
        return lip_engine.simulate(horn, ctl, one, net, engine=engine, nl=nl, radiation=radiation)
    return horn_embouchure.simulate(
        horn, ctl, base, emb[0], emb[1], net, engine=engine, nl=nl, radiation=radiation
    )


def seconds_of(line: list[LineNote], tail_s: float = 0.4) -> float:
    return max(n.onset_s + n.dur_s for n in line) + tail_s
