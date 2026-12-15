# The bowed strings' bowing: the soft and loud ends, the starts, the bow's inertia

A study session (2026-12-14), then its adoption. **Heard and adopted: the soft steps (ppp
and a softest step) on all four instruments, fff on the viola and the cello, the rehearsal
as a pass the composer asks for: "Adopted" below.** The study itself changed no package
file: its scripts rewrite the player's bow controls after `perform` and before `simulate`,
and the sections after "Adopted" are the study as it was run.

**The asks (the user, 2026-12-14):** tilted bowing that exposes less hair for pp and ppp, and
anything else that extends the dynamic range; the cello's and the bass's notes that are hard to
sound or scratchy, by a technique a real player uses, judged on the string's vibration pattern
and not only the audio; the bow's inertia and bounce, used naturally; A / B listening files.
Nothing a player could not do.

## Adopted (the user, 2026-12-14; built 2026-12-14/15)

The verdicts on the listening files: "the soft variants are good, we should slot all of them
in, even if the lowest are just used for interesting effects"; "the loud up to fff is worth
having, but fff+ is too much"; "I do like rehearsal", but as "a thing we turn on conditionally
in the composer app when we need to clean up a passage", unless there is a cheaper way than
several takes; the softest notes' pitch drift "is fine ... if it becomes a problem we can
revisit". Wired in the Python player and the Rust player (bit for bit,
`tests/strings/test_strings_rust_player.py`).

### The map's steps past pp and ff

- `player.DYNAMICS_SOFT` and `DYNAMICS_LOUD` (each instrument's own in its `PROFILE`): steps
  as factors (speed, force, place) on pp's bowing and on the bowing at `DYNAMICS_LOUD_REF`
  (0.85, the style's ff). The map is log-linear between the steps and held past the outer one;
  `None` is the map carried on as before (the violin's and the bass's loud end: no clean step
  was found there). Inside pp to ff every take is what it was, to the bit.
- The steps are this study's (design: read from the sweeps, heard as the ladders): ppp at
  velocity 0.12 and the softest at 0.05 on all four, fff at 0.95 on the viola (the bow at
  0.55 of ff's place) and the cello (the bow 1.4 x ff's speed). fff+ is not built.
- A start from rest under pp leans: the start's force is the geometric mean of pp's and the
  note's, eased to the note's over `SOFT_LEAN_EASE_S` (0.25 s) once the bow is at speed, and
  the start's acceleration follows the speed (the same time to speed). Without it the softest
  notes did not start.
- The style's levels (`config/styles/strings/default.json`): `pppp` 0.05, `ppp` 0.12, `fff`
  0.95. `ppppp` has no level.

Median level of the ladder's notes, dB (`bow_range_listen.py map`, the player's own map, no
control rewritten; `listen/range/<inst>_map_soft_ladder.wav`, `_map_loud_ladder.wav`,
`_map_soft_legato.wav`):

| | mf | pp | ppp | pppp | ff | fff |
|---|---|---|---|---|---|---|
| Violin | 64.4 | 55.8 | 49.6 | 44.7 | 72.2 | 73.3 (as before) |
| Viola | 57.5 | 46.4 | 39.9 | 33.5 | 62.6 | 66.1 |
| Cello | 77.5 | 67.3 | 60.9 | 54.3 | 83.3 | 85.2 |
| Bass | 74.1 | 65.2 | 58.1 | 50.3 | 80.5 | 81.5 (as before) |

pp to the softest step is 11-15 dB on all four. Slurred (a new check: notes joined, two to a
bow) every note sounds at every step: violin 55.6 / 48.0 / 44.5, viola 46.7 / 39.7 / 33.6,
cello 67.3 / 60.9 / 54.2, bass 65.0 / 58.0 / 49.4 (pp / ppp / pppp). The cello's C3 on the G
and G3 on the D are 10-14 dB under their neighbours there, as they are at mf ("Seen on the
way"): not the steps'.

Not done: the room's `source_levels.json` is anchored at ff (velocity 0.85), which did not
move on any instrument, so it was not re-run. Our pp is still 6-20 dB over a player's softest
(ROOM_PLAN.md); from the softest step to ff the ladders now span 27-30 dB (Weinzierl's players:
23-35 dB from pp to ff), the lower part of it as marks of their own.

### A start's weight: `start_x`

A note's field beside `attack_x` (the score vocabulary, every bowed string's manifest, the
lowering, `tutti.score.plan.starts_of`; the player's input `starts=[(onset, start_x)]`,
Python and Rust): the start-from-rest force over the note's, eased to the note's over
`START_EASE_S` once the bow is at speed. It takes the place of the string's own start
(`START_STRING`, the bass) and of the soft lean, and with it the note's `attack_x` is taken as
given (outside `ATTACK_X_RANGE`: a weighted start is what makes a fast or a slow bow speak).
On the cello, the viola and the bass the instrument's lean per string
(`_force_by_dynamic`) reads a heavier start as a louder note and adds to it (a `start_x` of 2
on the cello's C is 2.75 on the string); on the top string and on the violin it is exact. The
rehearsal solves for the weight it wants.

### The rehearsal: a pass asked for, kept as pins

`crates/tutti-session/src/rehearse.rs`, `config/strings/rehearse.json` (the gestures and the
score, with sources); `tutti rehearse FILE [--notes I..J] [--write]`; in the composer's window
the chip "rehearse starts" (the range, else the selected notes, else the part).

- Each note that starts from rest (the bow stood 40 ms; not a chord, not under 0.15 s, no
  `attack_x` or `start_x` of the user's, not a stroke with its own bite) is tried with the
  player's own start and the instrument's gestures, each in a whole take of its piece, side by
  side in threads. The weighted start's force is max(F, 0.7 F + c a T / (2 x f0^2)), which is
  the study's c a Z0 / (f0 beta) with the bow x from the bridge.
- Each try's starts are read from the string: the ms of slipping before one slip a period
  holds for 8 periods, the start's pitch from the periods' own length, the level's overshoot,
  the held half's irregular periods (the study's score without its spectra). A gesture
  replaces the player's own only where its try was 10 ms better.
- The kept gestures are written on the notes as `start_x` and `attack_x` (one undo step; in a
  part the grid can't edit, the part's `\edits` lines). **So it is paid once**: every later
  render plays them in one take, and they are part of the score.
- The pieces tried are the ones a render of the whole part plays (cuts, seeds, lead-in),
  whatever notes were asked for. The take with every kept gesture was not one of the tries, so
  it is played once more and measured: the report's "now" is that take.

On the two test phrases (`data/scores/sketches/{cello,bass}_starts.ly`: eight notes from rest
on the two low strings, the session's defaults; `listen/rehearse/<inst>_starts_{today,
rehearsed}.wav`, `starts/session_<inst>_starts.json`), the start's score, median / worst:

| | today | best of the tries | the rehearsed take | takes | time |
|---|---|---|---|---|---|
| Cello | 56 / 174 ms | 46 / 74 | 52 / 90 | 6 | 37 s for 10.8 s of music |
| Bass | 190 / 2362 ms | 48 / 184 | 102 / 244 | 7 | 95 s for 11.8 s |

The bass gains most (two notes that slipped for half a second speak in 0.2 s). On the cello
the worst start is halved and the median hardly moves: three notes that kept the player's own
start came out 16-31 ms worse than in their try, because a start depends on what the string
still holds from the note before. That is the limit of trying in whole takes.

**A cheaper and exact way (not built; the plan is
[START_FORK_PLAN.md](START_FORK_PLAN.md), written 2026-12-15 at the user's word, with what
it rests on checked and one fact against it: a thermal bow's kernel is chosen by the whole
take's bow speed, which a pinned start can move).** Run the take once and fork the
engine at each start from rest: keep the engine's state there, play the first 0.3-0.4 s of
the note with each gesture, keep the best and go on from it. Each start is then tried in the
take it will be played in (no draw between try and take, no last take to check), and the cost
is one take plus about 0.4 s a gesture a start (the cello phrase: about 2.5 takes of work
where today's pass is 6; a passage of long slurs with a few starts: little over one take).
It needs the engine's loop (`engine::run`) as a state that can be copied, with the same
samples as today (a refactor of the Rust engine against its bit-for-bit tests, no physics
changed), and a score that reads the first 0.4 s only.

## Status (the study)

| Topic | Result | For the ear |
|---|---|---|
| Soft end | The string plays 11-15 dB under today's pp on all four instruments with a slower, lighter bow toward and over the fingerboard's end. The limit was the player's map, not the string. | `listen/range/<inst>_soft_ladder.wav`, `_fade.wav`, `_soft_alone_*.wav` |
| Tilted bow | No lever in the model: at equal bowing the level is the same within 0.1 dB, the tone 0.6-1.9 dB brighter above 2 kHz, and no softer bowing becomes playable. | `listen/range/{cello,violin}_tilt_{flat,tilted}.wav` |
| Loud end | Little room. Viola + 3 to + 5 dB, cello + 2 to + 3 dB (faster bow, or nearer the bridge); violin and bass: no clean step above ff. More force only adds roughness. | `listen/range/{viola,cello}_loud_ladder.wav` |
| Starts, cello and bass | The model has Guettler's band of clean starts, on the cello's G where Lampis measured it on a real cello. The player starts under it on the low strings. One rule does not clean every note (nor on a real cello); a rehearsal pass that picks each note's start from the string's slips does: slipping before the note 72 -> 18 ms (cello mf), 162 -> 93 ms (bass mf), 400 -> 83 ms (bass short notes). | `listen/starts/<inst>_<phrase>_{today,rehearsed}.wav` |
| Bow's inertia on the cello | No measurable gain. | `listen/hand/` |
| Bow's bounce | Already used (spiccato's place on the hair, ricochet). No new use found worth a build. | none |

All paths are under `reports/strings/bowing/`. Every WAV is at -20 LUFS. A ladder file holds
its dynamics side by side, so the steps are heard as played and the softest step is quiet; the
`alone` files hold one step each at -20 LUFS, for its tone.

## The tools

- `scripts/strings/bow_study.py` (+ `bow_study_report.py`): one held note with the bow's speed,
  force and place moved by factors and a share of the hair ribbon on the string, read on the
  string (slips a period, the regularity of the bridge force's periods, pitch, the fundamental's
  share) and on the sound (level, the share of power between the harmonics, the share above
  2 kHz). `scan`: every note of each string, pp / mf / ff, three seeds. `soft` / `loud`: the
  sweeps from the player's pp (velocity 0.2) and ff (0.85), the note already speaking when the
  bowing glides to the factors (a player reaching an extreme from a note that sounds).
- `scripts/strings/bow_starts.py` (+ `bow_starts_report.py`): a note from rest; the string's
  slips counted against the bow's speed at the time; the periods and ms of slipping before one
  slip a period holds; the sound's time to speak. `diagram`: Guettler's diagram, the start's
  force against the bow's acceleration.
- `scripts/strings/bow_practice.py`: the weighted start's grid (strings, dynamics, seeds).
- `scripts/strings/bow_listen.py`: phrases with a per-note screen (`note_measures`); `rehearse`.
- `scripts/strings/bow_range_listen.py`: the dynamics ladders, the fade, the tilt pair.
- `scripts/strings/bow_hand_listen.py`: the cello with the bow's inertia.

A "clean" held note (`bow_study.clean`): one slip a period, under 2 % of the sound's power
between the harmonics, within 25 c, the fundamental present. The earlier record's warning stands
(slip counts alone passed notes the ear rejected: CELLO_PLAN.md "Smoothness", BASS_TONE_FABLE.md
round 3; on the cello the time to Helmholtz motion ranked the ear backwards three times), so
every screen here also reads the sound, and the ear is final.

## The dynamic range

### What the players' figure is

Weinzierl et al. 2018 (`tutti/rooms/levels.py`): single notes "as soft as possible" and "as loud
as possible". Players span 35 dB (violin), 31 (viola), 23 (cello), 26 (bass); our pp to ff spans
14.9 / 16.1 / 16.6 / 14.8 dB. Their figure is an extreme's, so the comparison is our softest
and loudest bowing, not pp and ff as the map has them.

### The soft end (`soft` sweeps, three notes an instrument)

The level follows 20 log (speed / distance from the bridge), as the record says: half the speed
is -6 dB, 1.5 x the distance -3.7 dB. The force has to come down with them (Schelleng's upper
limit falls as speed / distance): at the note's pp force a far, slow bow is raucous; at 0.2-0.35
of it every note is clean. The cello's table (level re the player's pp / clean notes of 3):

| speed x, place x | force x 1.0 | x 0.6 | x 0.35 | x 0.2 | x 0.12 | x 0.08 |
|---|---|---|---|---|---|---|
| 1.0, 1.0 | 0.0 / 3 | -0.3 / 3 | -1.1 / 3 | -4.1 / 1 | -7.0 / 1 | -8.2 / 1 |
| 0.7, 1.5 | -7.0 / 2 | -6.9 / 3 | -7.2 / 3 | -8.3 / 3 | -9.8 / 3 | -13.0 / 2 |
| 0.5, 1.5 | -10.0 / 0 | -9.9 / 3 | -10.1 / 3 | -11.1 / 3 | -12.3 / 3 | -15.0 / 3 |
| 0.5, 2.2 | -13.6 / 0 | -12.9 / 1 | -12.6 / 2 | -12.9 / 3 | -14.7 / 3 | -16.2 / 3 |
| 0.35, 2.2 | -16.7 / 0 | -16.2 / 1 | -15.8 / 1 | -15.8 / 3 | -16.9 / 3 | -18.2 / 3 |

The softest bowing with all three notes clean: cello -18 dB (the grid's corner, so its floor
is lower still), violin -19, viola -17, bass -14; with two notes of three, -20 to -22.

### The steps for the ear (`bow_range_listen.STEPS`, design: read from the sweeps)

Factors on the player's pp bowing (speed, distance from the bridge, force); a step's notes start
with a lean (the force the factor's square root until the bow is at speed, eased to the factor
over 0.25 s). The phrase: five notes from rest, one take, seed 1; median level per step.

| | pp (today) | ppp | pppp | the players' range re ours |
|---|---|---|---|---|
| Violin | 55.8 dB | 48.0 (-7.8): 0.7, 1.5, 0.6 | 44.6 (-11.2): 0.5, 1.5, 0.35 | 35 vs 14.9 |
| Viola | 46.4 | 39.8 (-6.6): 0.7, 1.5, 0.6 | 33.7 (-12.7): 0.35, 1.5, 0.6 | 31 vs 16.1 |
| Cello | 67.3 | 61.0 (-6.3): 0.7, 1.5, 0.35 | 54.3 (-13.0): 0.5, 2.2, 0.2 | 23 vs 16.6 |
| Bass | 65.2 | 58.1 (-7.1): 0.7, 1.5, 0.35 | 50.3 (-14.9): 0.35, 1.5, 0.2 | 26 vs 14.8 |

Every note of every step sounds. The new steps' starts are no worse than pp's own (the lean:
the cello's pppp starts in 0-4 periods where today's pp takes 7-60; the viola's pp starts take
70-130 periods, 0.3-0.5 s, its ppp's 10-55). One note fades from pp to the softest step and
back (`_fade.wav`): -12 to -17 dB (one viola note -7) and back within 0-3 dB.

**Can a player bow it?** Bow speeds 3-13 cm/s (a 65 cm bow lasts 5-20 s). The bow at 60-90 mm
(violin), 60 mm (viola), 111-163 mm (cello), 170 mm (bass) from the bridge: toward and over the
fingerboard's end, the flautando / sul tasto place. Forces: ppp 0.05-0.25 N on the violin, viola
and cello, 0.5-1.1 N on the bass; pppp 0.04-0.14 N (bass 0.3-0.6 N). Schoonderwaldt's violinists'
soft attacks used 0.05-0.4 N (thesis Fig. 4.1, in `player.py`'s comment), so ppp is inside the
measured forces and pppp's lightest notes (0.04-0.05 N on the violin's and viola's upper
strings) are at their lower edge. provisional: no measurement of a player's softest sustained
force was found this session.

**Faults seen:** at pppp some notes drift 15-30 c (cello E3 +29, C3 -19; bass E2 +24, C2 -28;
viola E4 +22); a player's finger would correct it, the model's does not. One violin ppp note is
rough (G4 6.6 % between the harmonics).

**With the steps the range is about** (our pp to ff, plus the steps; different measures added,
so approximate): violin 26 dB (players 35), viola 26-34 (31), cello 25-33 (23), bass 22-30 (26).
The cello passes its players already at ppp + fff; the violin stays 9 dB short.

### The tilted bow (`share` in the sweeps; `engine.Controls.bow_contact`)

The source: Schoonderwaldt, Guettler and Askenfelt, "Effect of the width of the bow hair on the
violin string spectrum", SMAC 03 (web: https://knutsacoustics.com/files/bow-width-smac03-.pdf):
a tilted bow has a narrower contact, 2-4 dB more above partial 11, fewer partial slips and wider
margins for Helmholtz motion; it does not itself make the tone softer. The model's tilt is a
share of the ribbon's contact points carrying the force (4 points at most; 2 on the violin's E
and the cello's A, so a quarter and a half ribbon are the same there).

A quarter ribbon against the whole one at the same speed, place and force (pp sweeps):

| | clean in both | only flat | only tilted | between the harmonics | above 2 kHz | level |
|---|---|---|---|---|---|---|
| Violin | 119 | 34 | 6 | +3.3 dB | +0.6 dB | +0.13 dB |
| Viola | 125 | 17 | 7 | +2.6 | +1.0 | -0.01 |
| Cello | 152 | 12 | 7 | +1.0 | +1.9 | +0.09 |
| Bass | 97 | 12 | 8 | +0.6 | +1.8 | +0.09 |

So in the model the tilt is a small brightening (the source's direction and about its size)
and loses a few bowings; it does not reach a softer sound. The ladder's phrase tilted measures
the flat one's levels within 0.2 dB on the cello (67.5 / 60.3 / 54.4 against 67.5 / 60.4 /
54.6) and within 1.2 dB on the violin (55.7 / 48.7 / 46.3 against 56.8 / 48.6 / 45.1).
What a player gains from the tilt at pp is control of a light force on fewer, softer hairs; the
model's bow has no such difficulty. Not built: a graded tilt (the force falling across the
ribbon with every hair on, Pitteroff & Woodhouse 1998): an engine change in Python and Rust, and
nothing here says it would change the verdict.

### The loud end (`loud` sweeps)

More force adds nothing but roughness on every instrument (x 2 force: 5-40 % between the
harmonics). The levers are the bow's speed and place:

| | ff (today) | fff | a further step |
|---|---|---|---|
| Viola | 62.6 dB | 65.7 (+3.1): place x 0.55 | 67.9 (+5.3): speed x 1.4, place x 0.55, force x 1.4 |
| Cello | 83.1 | 85.2 (+2.1): speed x 1.4 | 86.5 (+3.4): speed x 2 (E3 37 c sharp, one note never settles) |
| Violin | 72.2 | none: place x 0.55 gave -1.3 dB in the phrase (+ 2.6 on held notes); with speed and force x 1.4 too, + 1.8 with notes that never settle | |
| Bass | 80.5 | none: 0.0 dB | |

The viola's ff is bowed 28 mm from the bridge where the violin's is at 15-22 mm, which is why it
has room. The loud steps' notes all sound but settle late (50-280 periods of irregular slips on
the viola: starting near the bridge is the narrow end of Guettler's wedge).

### If the ear likes them

It did: "Adopted" above (ppp, the softest step, fff on the viola and the cello; fff+ not
built). Where pp itself should sit (the players' "as soft as possible" is 6-20 dB under our
pp) is still the user's call.

## The cello's and the bass's hard notes

### Where the trouble is (`scan`)

Held notes, judged after the start: the cello plays 79 / 80 notes at pp, 79 / 80 at mf, 76 / 80
at ff (median 0.01-0.4 % between the harmonics; the ff faults D#3 on C, B3 on D, D5 and D#5 on
A at 2.2-2.8 %). The bass plays 80 / 80 at pp and mf; at ff its upper positions are rough (A
14 / 20, D 16 / 20, G 13 / 20 notes, 2-16 %) at bow forces of 5-20 N. So on both the held tone is
mostly right and **the trouble is the start**: the string slips several times a period for
0.1-0.5 s before it settles, and a short note is mostly that.

### The start's physics, and what the model does

Guettler 2002: a clean start needs the bow's acceleration matched to its force; too much
acceleration for the force gives several slips a period (loose), too much force prolonged
periods (creaky); the limit acceleration goes as force x f0 x beta / Z, so low, heavy strings
need more force or less acceleration. Lampis, Mayer and Chatziioannou 2024 measured the diagram
on a real cello's G with a robot arm: a wedge whose clean band runs from about 1.5 N at 0.5
m/s^2 to 4 N at 2.3 m/s^2 (beta 0.079), speckled inside ("there is not a clear area where
perfect transients are gathered"), any start within 20 periods counted as playable, and nothing
playable under about 1 N.

The model's diagrams (`bow_starts.py diagram`, mf, 12 accelerations x 7 forces): the same wedge
on every string of both instruments except the bass's open E (5-11 periods at best everywhere).
On the cello's G the clean band is about 1.0 N + 1.0 N per m/s^2 at beta 0.105, where Lampis's
is about 0.7 + 1.6 at beta 0.079 (the band turns toward more acceleration as beta grows, as in
their Fig. 9). The band's slope from string to string follows Z / (f0 beta) within a factor of
two (cello C : G : D : A measured 1 : 0.5 : 0.13 : 0.06, the rule 1 : 0.46 : 0.16 : 0.11).

The player starts at the note's own force. On the cello's G at mf that is 1.4 N at 1.7 m/s^2,
half the band's force: 18 periods of several slips, 0.2 s to speak. The bass's earlier sweeps
(BASS_PLAN.md "Clean starts per string") went from 0.5 to 1.25 of the note's force and chose a
light, fast start (`START_STRING`); the band lies at 1.4-2.8 x the note's force, which was not
tried there.

### The weighted start

The bow set on the string at F = max(F_note, 0.7 F_note + c a Z / (f0 beta)), moved off at an
even acceleration a, the force eased to the note's over 0.12 s once the bow is at speed. This is
how a note is started from the string with weight, and Guettler's "soft tones with short
buildup" (a high force first, quickly reduced). c is design (the diagrams give 5-10 on the
cello, 4-7 on the bass).

The grid (`bow_practice.py`: three notes a string, pp / mf / f, two seeds, the periods before
one slip a period): the gain is real but uneven.

- Cello: best at twice the player's acceleration. G mf: clean 6 of 6, 66 ms to speak (today 3.7
  periods, 145 ms). C mf: 1.6 periods, 153 ms (4.2, 298). pp on the C, G and D: 5-17 periods
  where today takes 15-39, speaking twice as fast (the A unchanged).
- Bass: D mf 2.2 periods, 71 ms (today 11, 170); G mf clean 6 of 6, 59 ms (3.6, 103); A mf 3.7,
  88 ms (10, 233); pp on A, D, G clean or near. The open E: little helps; f: nothing helps.
- Too much force is as bad as too little, the best c differs by string and dynamic, and a
  given note's start varies from seed to seed as much as between gestures.

In phrases one rule for all notes is a wash at mf and f (some notes 12 -> 0 periods, others
5 -> 9), clearly better at p (cello: 30 -> 2, 22 -> 6, 20 -> 1 periods; speaking in 80-150 ms
against 210-360), and the heavier start pulls the first 0.15 s 10-30 c flat (the flattening
under bow force; today's starts -6 to +2 c). Those one-rule takes are not kept.

### The rehearsal (`bow_listen.py rehearse`)

A start is a draw on a real cello too, and a player practises a passage. Here each note's start
is tried a few ways in whole-take renders (the player's own; the weighted start at two forces
and two accelerations; on the bass also the plain start and its light, fast one), the string's
slips are read, and each note keeps the gesture whose start scored best (the ms of slipping,
with penalties for a start more than 10 c off, an overshoot past 3 dB and a rough held note).
Then the take is rendered once more with each note's gesture.

The start's score (about the ms of slipping before the note), median / worst over the phrase:

| Phrase | Cello today | rehearsed | Bass today | rehearsed |
|---|---|---|---|---|
| long notes, mf | 72 / 174 | 18 / 133 | 162 / 448 | 93 / 198 |
| long notes, p | 101 / 464 | 68 / 198 | 91 / 322 | 5 / 66 |
| short notes, mf | 118 / 432 | 105 / 357 | 400 / 842 | 83 / 435 |
| long notes, f | 77 / 330 | 36 / 124 | 367 / 1055 | 123 / 405 |

The final take is not quite the tries' best note by note (the cello's mf median 18 where the
tries promised 6): a start also depends a little on what was played before it. The chosen
starts are 1-14 c flat in their first 0.15 s on the cello's mf phrase (today -6 to +1). It
costs seven or eight renders of the passage.

**The ear liked it, as a pass asked for ("Adopted" above: `start_x`, the session's rehearsal).** What this section proposed: the gesture per note already has a home (`attack_x`, GESTURES_PLAN.md:
a rule, a drift, a per-note override); the weighted start adds a start force beside it
(`player.py`, the Rust player, the score format's field), and the rehearsal becomes a planner
pass that writes the overrides. It is a practised passage, not a rule: an edit earlier in a
piece changes the draws. The user's call. Caveat from the record: slip measures have misled
before, and the weighted start's flat first 0.15 s is the kind of thing the ear caught on the
cello ("steer by the pitch held after the start").

## The bow's inertia and bounce

- **The bounce is already in use.** Spiccato's place on the hair is chosen so the bow's own
  bounce runs 2.5 Hz above the note rate (Askenfelt & Guettler 1998), its force pulse is the
  bow's on the hair and string, and ricochet is thrown and left to bounce on the bow's weight
  (`player.bounce_pulse`, `bounced_bow`, `ricochet_bow`). `SPICC_ROLL` (the hairs landing one by
  one, a tilted landing) exists and was studied (off since violin session 13).
- **A landing as a clean start:** a bow that lands moving has its speed first and its force
  rising from nothing, the loose side of Guettler's wedge; the bass's round 8 tried landing
  starts and they were worse. The weighted start above is the opposite gesture, and the one that
  measures cleaner.
- **The bow's inertia along the stroke** (`engine.Hand`, the bass's default since 2026-12-10):
  on the cello (0.34 kg held by 300 N/m, critically damped; design: the bass's hand scaled by
  the bow's mass) nothing systematic: on long mf notes 6 of 8 starts are cleaner and the first
  much worse (11 -> 39 periods); on short notes and at p as many get worse as better. Files in
  `listen/hand/` if wanted; not proposed.
- Not tried: a closed-loop bounce (`engine.Bounce` with a landing speed), which needs an engine
  change for the landing's impulse; nothing measured here points at it.

## Seen on the way (not pursued)

- The cello's C3 on the G string is 6-12 dB under its neighbours at every dynamic (68 dB at mf
  where G2 and E3 are 80), and G3 on the D 4-7 dB under.
- The viola's pp starts take 70-130 periods (0.3-0.5 s) to settle; its mf to ff step is 4.8 dB.
- The bass's ff forces are 9-20 N, its mf 3-8 N; at f its A string often never settles within
  a 1 s note though the sound's measure stays clean.
- Stopped notes read 10-25 c off on several instruments at pp and mf (cello D2 +18, bass F1
  +22, violin B4 -22).
- Three cases of `tests/strings/test_strings_rust_plan.py` fail on main without this work
  (checked 2026-12-15 with the changes stashed, the same numbers): the planners on every piece
  for the viola and the cello (`violin_bach.bariolage`'s `sul E` has no string there:
  `fingering.schedule_notes` raises), and the timing service against Python on
  `violin_bach.opening` (0.31 s) and `violin_bach.bariolage3` (0.36 s). Not looked into.

## Open calls (the user's)

Answered 2026-12-14: the soft steps adopted, all of them; fff adopted on the viola and the
cello, fff+ not; the rehearsal liked, as a pass asked for per passage; the softest notes'
pitch drift fine as it is ("if it becomes a problem we can revisit").

Open:

1. The rehearsal by forking the engine at each start: the plan is
   [START_FORK_PLAN.md](START_FORK_PLAN.md) (its step F0 is cheap checks with no engine
   change). Whether to build it is the user's call.
2. The rehearsed takes by ear in the window (`listen/rehearse/`): the starts' flat first
   0.15 s was this study's caveat; the session's score charges a start more than 10 c off.
3. The violin's and the viola's gestures are the cello's (provisional: neither was
   studied).
4. Where pp itself sits against a player's softest.

## Sources

- Guettler K, *The bowed string: on the development of Helmholtz motion ...*, PhD, KTH 2002;
  Guettler & Askenfelt 1997 (acceptance limits); his onset-transient note
  (cache/sources/bowed_strings/shared/, .../double_bass/).
- Lampis A, Mayer A, Chatziioannou V, "Assessing playability limits of bowed-string transients
  using experimental measurements", Acta Acustica 8, 44, 2024 (cache/sources/bowed_strings/shared/).
- Schoonderwaldt E, Guettler K, Askenfelt A, "Effect of the width of the bow hair on the violin
  string spectrum", SMAC 03 (web: https://knutsacoustics.com/files/bow-width-smac03-.pdf).
- Weinzierl S et al., JASA 144 (3), 2018, Table I (`tutti/rooms/levels.py`).
- Askenfelt A, Guettler K, "The bouncing bow", CASJ 1998 (the player's bounce model).
- The data: reports/strings/bowing/ (`scan/`, `soft/`, `loud/`, `starts/`, `range/`, `logs/`).
