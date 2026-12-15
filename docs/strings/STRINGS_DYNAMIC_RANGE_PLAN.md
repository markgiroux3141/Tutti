# The bowed strings' dynamic range

A brainstorm (2026-12-14). Nothing is built, measured or decided here; every option is the user's
call.

**Measured since (2026-12-14, [BOWING_RANGE_PLAN.md](BOWING_RANGE_PLAN.md)):** the players' figure
is Weinzierl 2018's "as soft / as loud as possible" on single notes; the string plays 11-15 dB
under today's pp with a slower, lighter bow toward and over the fingerboard's end (options 1-2
below, with the force brought down), a tilted bow is no lever in the model (option 3), and the
loud end has 2-5 dB on the viola and the cello only. **Adopted by ear (2026-12-14): ppp and a
softest step (pppp) on all four, fff on the viola and the cello**, as steps of each
instrument's map past pp and ff (`player.DYNAMICS_SOFT` / `DYNAMICS_LOUD`, Python and Rust;
BOWING_RANGE_PLAN.md "Adopted"): from the softest step to ff the ladders span 27-30 dB. Where
pp itself sits is still open.

**The question (the user, 2026-12-14):** our string instruments span about 15-17 dB from pp to ff
where actual players span about 23-35 dB. Is it known, and how could the gap close?

**The short answer:** it is known, and the earlier verdict was "the map is right", because the
range was judged against Iowa's held notes (16-17 dB), not against 23-35 dB. The body and the
radiation are linear, so the range is the player's map of bow speed and bow place. Closing the gap
means widening what the player asks for, and checking that the string still plays there.

## Open before anything else

Where the two figures come from: which instruments, which measure (dB SPL, dB(A), LUFS), which
players, and whether 23-35 dB is held pp against held ff on one note, or extremes (ppp to fff, or
a performance with its note tails). The answer picks the options below: extremes point at options
1, 2 and 5; held notes point at option 4.

## What the record says

- **Violin** (VIOLIN_PLAN.md "The dynamic range", 2026-11-30): held notes pp -> f 12.3 dB, pp ->
  ff 15.9 dB; Iowa's pp -> ff on the same notes 16.6 dB. Iowa's pp -> ff on the Méditation's notes
  is 17-23 dB. The levels follow 20 log (v / beta) as Schoonderwaldt's Fig. 2.16. Nothing was
  changed.
- **Cello** (CELLO_PLAN.md, the tone set of session 5): pp -> mf 11.3 dB (Iowa 12.5), mf -> ff
  5.1 dB (Iowa 4.7).
- **Viola** (VIOLA_PLAN.md "The loud bow"): pp -> mf +10 dB, mf -> ff +3 dB. The references
  disagree: pp -> mf Iowa 1996 +2.5..+6, Iowa 2012 +10..+14, TinySOL +8..+9; mf -> ff the Iowas
  +2..+6, TinySOL +9.
- **Bass:** no level steps found in BASS_PLAN.md; to measure.

So against Iowa's held notes there is no gap on the violin and the cello. Against 23-35 dB there
is one of 6-20 dB.

## Why it sits at 15-17 dB

The bridge force of a bowed string in Helmholtz motion goes as the bow's speed v over beta (the
bow's distance from the bridge as a share of the speaking length). The body and the radiation are
linear, so the level is 20 log (v / beta) plus a constant. The force changes the tone (the
corner's rounding), not the level.

The player's map (`tutti/strings/violin/player.py` `DYNAMICS_POINTS`) is Schoonderwaldt's three
measured points (pp, mf, f: three violinists' sustained détaché half notes) and a provisional ff.
Those are comfortable strokes, not a player's extremes.

The violin's map at the composer's levels (`config/styles/strings/default.json`), by arithmetic
on the map with a steady bow; not measured from renders, and the bow plan slows long strokes:

| mark | velocity | speed m/s | beta | v / beta | dB re pp |
|---|---|---|---|---|---|
| (the map's end) | 0 | 0.134 | 0.22 (clipped from 0.236) | 0.61 | -4.3 |
| ppp | 0.12 | 0.160 | 0.201 | 0.80 | -2.0 |
| pp | 0.2 | 0.18 | 0.18 | 1.00 | 0 |
| mf | 0.5 | 0.28 | 0.12 | 2.33 | +7.4 |
| f | 0.7 | 0.30 | 0.075 | 4.00 | +12.0 |
| ff | 0.85 | 0.372 | 0.063 | 5.87 | +15.4 |
| (the map's ff point) | 0.9 | 0.40 | 0.06 | 6.67 | +16.5 |
| fff | 0.95 | 0.430 | 0.057 | 7.58 | +17.6 |
| (the map's end) | 1 | 0.462 | 0.054 | 8.60 | +18.7 |

- pp -> ff as the composer writes them: 15.4 dB. ppp -> fff: 19.6 dB. Velocity 0 -> 1: 23.0 dB.
- The studies disagree on ff's velocity: 0.9 in `violin_anchor.py`, 0.85 in the composer's style
  and `violin_tchaikovsky.py`, 0.8 in `cello_tone.py`, `viola_tone.py`, `bass_tone.py` and
  `scripts/scores/ly_audio.py`. On the violin's map 0.8 is +14.3 dB re pp, 0.9 is +16.5.
- The viola, the cello and the bass derive their maps from this one (`cello.LOUD_FORCE`, each
  instrument's `BETA_RANGE` and bow place): the same arithmetic is owed for each.

## Options

Each is an idea, not a finding. The values in them are illustrations unless a source is named.

### 1. Check the marks first (cheap, no model change)

- Render held notes at every mark of the composer's style on all four instruments and measure the
  steps in the measure the 23-35 dB figure uses.
- Settle one velocity for ff across the studies and the composer.
- Decide what ppp and fff are. Today they add 2.0 and 2.2 dB to the two ends.

### 2. Sourced extremes for the map

- Schoonderwaldt's players used beta 0.03-0.3 (the comment on `player.BETA_RANGE`). Our ff stops
  at 0.06 and `BETA_RANGE` caps the soft end at 0.22.
- An ff at beta 0.04 and 0.5 m/s has v / beta 12.5: +21.9 dB re pp, 5.5 dB over the map's ff
  point (illustration).
- A ppp at 0.07 m/s and beta 0.25 has v / beta 0.28: -11 dB re pp (illustration).
- Needed: measured bowing at the extremes. Candidates to look up: Schoonderwaldt's thesis for
  ranges beyond Fig. 2.14, Askenfelt 1989 (bowing parameters in violin playing), the CNSM motion
  capture already on disk (`cnsm.bowing`: v / beta per excerpt, 1.8-5.5 m/s) for what players do
  in loud repertoire.
- The viola's precedent: its ff never came near the bridge because `BETA_RANGE` clipped the map
  (VIOLA_PLAN.md "The loud bow"). Check each instrument's clip at ff and fff.

### 3. Loud by duration

- A stroke of speed v and length T uses v T of hair. The violin's bow is 0.65 m
  (`player.BOW_LENGTH_M`, provisional: model knowledge), so 0.40 m/s lasts 1.6 s.
- A long ff is therefore made near the bridge with force, or by changing bow sooner; a short ff
  note can be made by speed. Schoonderwaldt's f sixteenth notes reach 1.25-1.7 N (the map's
  comment).
- A rule to measure: how often players change bow on long loud notes (URMP, Iowa's ff note
  lengths against its pp ones). Players learn rules, not recordings.
- `BOW_PLAN` today slows long strokes and moves the bow toward the bridge, at a cost of 1.2-1.6 dB
  in the Méditation.

### 4. The window near the bridge (the physics lever)

- A louder ff needs Helmholtz motion to hold at a small beta under 2-3 N. Schelleng's maximum
  force goes as v / beta, his minimum as v / beta squared, so the window narrows toward the
  bridge.
- The cello's loud forces were already past the thermal bow's window: `cello.LOUD_FORCE` 0.65
  after the user heard scratch (ff's energy between the harmonics 9 -> 0.65 %).
- The check: each instrument's playable window at beta 0.03-0.06 against Schoonderwaldt's measured
  limits (the violin's S08 protocol exists). If ours is narrower than a real string's, that is a
  fault of the friction law or the bow, and fixing it is physics, not a reshaped control.
- The bass's picks from its fable rounds (the rosin's own grip, the hair carrying waves, the bow
  with inertia) may widen the window. They are not defaults yet.
- Costs to watch: scratch (`scripts/strings/cello_texture.py`, the energy between the harmonics
  against Iowa), flattening under force (the viola's ff held 7-60 c flat before its fix), the
  share of Helmholtz notes.

### 5. The soft end as another way of playing

- A real ppp is a slow bow over the fingerboard with the bow tilted: fewer hairs touch, so the
  minimum force falls. The tilt is not modelled on the violin, the viola or the cello (the ribbon
  is 10 mm, flat). The bass tried a tilted edge and plays flat (`bass.RIBBON_WIDTH_M`'s comment).
- Sul tasto and flautando exist as marks (`TASTO_X_M`, `FLAUT_*`, the composer's
  `bow_place_shape` and `bow_press_shape`). The idea: the softest dynamics drift there by rule,
  as players do.
- Al niente: the level curve taking the bow's speed toward zero and the bow off the string. The
  score format knows `niente`; what the player does with it is unchecked.
- An orchestral ppp is often muted. The mutes exist.

### 6. Measure loudness, not only level

- A louder note is brighter, so the range in dB(A) or LUFS is wider than in plain dB. Compare
  ours and the players' in the same measure.
- The violin's brightness per dynamic was within a few dB of Iowa's after the anchor's fix
  (VIOLIN_PLAN.md "The anchor"), so this is more likely a matter of the measure than a fault.

### 7. Normalization

- A take is rendered at -20 LUFS. Inside a take the dynamics are kept; between takes they are
  not. If each instrument's take of an ensemble is normalized on its own before the mix, the
  ensemble's dynamics flatten. A check for the room track.

### Not proposed

- A gain on velocity after the instrument. It widens the number without the change of tone that
  makes loud sound loud.
- Going past a player. The trumpet's loud end was bounded at a player's after the steps past it
  were heard as fake; the target is measured human playing and no further.

## A possible order

1. The user's answer on the two figures.
2. Option 1 on all four instruments (held notes only, on an idle machine; its time to be
   estimated from the takes' measured rates), in that measure, beside Iowa, TinySOL and the
   Philharmonia players.
3. If a gap stands: option 2's sources, then option 4's window check before any map point moves.
4. Options 3 and 5 as player rules, each heard on invented phrases, loudness-matched.

## Sources

- Schoonderwaldt, "The player and the bowed string" (JASA 126, 2009) and his KTH thesis 2009,
  Fig. 2.14 and 2.16: the map's points and the level's law, as cited in `player.py` and
  VIOLIN_PLAN.md.
- Iowa MIS, TinySOL: the level steps quoted from the instruments' plans.
- The 15-17 dB and 23-35 dB figures: the user's, source to be named.
- Not looked up for this note: the dynamic ranges in Meyer, "Acoustics and the Performance of
  Music", and Askenfelt 1989's bowing ranges. Both would bear on the 23-35 dB figure.
