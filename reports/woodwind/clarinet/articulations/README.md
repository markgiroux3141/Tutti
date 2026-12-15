# The clarinet's marks, by name (2026-12-14)

The clarinet's articulations lived in scripts (the K. 622 script's lengths and trills, the no-tongue
player, the wander). They are now a player module, `tutti/woodwind/clarinet_player.py`: a line of
`Note`s, each with its marks, goes in; the engine's controls come out (`controls(line, habits, seed)`).
Nothing in the instrument changed, and a line with no marks is `clarinet.perform`'s, sample for sample
(`tests/woodwind/test_clarinet_player.py`, 11 tests). Ledger: C-015, C-016 in
docs/woodwind/CLARINET_DEEP_REED_PLAN.md. Script: `scripts/woodwind/clarinet_articulations.py` (`refs`,
`fit`, `flutter`, `attack`, `show`, `listen`).

**The user on this set and the break's (2026-12-14): "the listen files sound good".** `listen/` holds the ten files (each -20 LUFS; where the recorded player
has a file for the mark, his comes first, then ours on the same note, low register then high).

## The marks

| Mark | What the player does | Size | Source |
|---|---|---|---|
| (none) | tongued, the key held 85 % of the note | 0.85 | design (the bench's tongued notes, C-003) |
| `ten` | full length, the tongue on the reed 37 ms before the next note | 37 ms | Pamies-Vila et al. 2018, Table 1 (portato) |
| `nonleg` | detached: 92 % at the fitted spacing, the 29 ms gap it leaves held at other lengths (a fast note keeps 80 %) | 0.92 at 0.366 s | fitted to the Philharmonia clarinettist; the gap in time is design (after Pamies-Vila 2018) |
| `stacc` | 55 % | 0.55 | fitted |
| `stmo` | staccatissimo: the key held 80 ms whatever the note's length | 80 ms | fitted |
| `leg` | tongued slur: the note joined, the tongue brushing the reed for 40 ms | depth 0.05 | fitted |
| slur | joined by the fingers alone | | as before |
| `acc`, `sfz` | the breath over the note's own at the start, then let go (40 ms held, 120 ms down) | +0.15 / +0.35 velocity | design; Li et al. 2016 blow accents ~15 % over |
| `fp` | starts at the note's dynamic, falls to p | to velocity 0.10 | design |
| `flz` | flutter-tongue: the breath swings 30 % each way at 41.5 Hz | 41.5 Hz | rate fitted (9 files); depth see below |
| `tr`, `tr1` | trill (whole tone, semitone): the note 0.17 s, then 5.75 cycles a second, 52 % on the upper note | | fitted (27 trill files) |
| `breath` | started by the breath alone, no tongue, on the beat by a practised lead | rise 0.25 s | design (the no-tongue K. 622 takes, heard) |
| `taper` | ended by the breath | | Pamies-Vila 2018's technique II, as before |

A note can also carry a dynamic inside it (`shape`), and its own value for any size (`own`).

## Against the recorded player (`show.json`; 9 notes, 3 seeds each, his files' rate)

Ours over his, the time the note stays above half its level, and the depth of the gap between notes:

| Mark | Time above half level | Gap between notes |
|---|---|---|
| staccato | x 0.93 | ours 8 dB deeper (his -42 dB) |
| staccatissimo | x 0.87 | ours 14 dB deeper (his -48 dB) |
| non legato | x 1.04 | the same (-0.1 dB; his -18 dB) |
| tongued slur | x 1.09 | the same (+0.4 dB; his -14 dB) |

- **Trills**: his 27 files measure 5.75 cycles a second (median), the main note first for 0.17 s, 52 % of
  the time on the upper note; ours are written out at those values.
- **Flutter**: his 9 files pulse at 41.5 Hz (median; 39-46), the level swinging 50 % (42-76 %). Ours pulses
  at that rate; with the breath swinging 30 % each way the level swings 27-42 % from D4 up and only
  11-19 % in the low chalumeau. A deeper swing does not fix that: at 40 % a soft clarion note drops 10 dB.
  **Ours is about half as deep as his, a quarter in the low register.**
- The first flutter (the breath only dipping) lost 8-9 dB of level and left a blip of plain tone at the
  note's end; the breath now swings about the note's own pressure, through the release.

## What is short of the player

- **Short notes in the clarion start late.** From written B4 up our tongued note rises in 66-186 ms where
  his takes 14-29 ms (the chalumeau's 36-83 ms against his 35-71 is a player's). So a clarion staccato is
  shorter and later than his on some notes (sounding A4 x 0.70, the others x 0.91-1.04; staccatissimo
  x 0.53-0.87). This is the instrument's slow clarion start (C-003), not the mark's size.
- **A stronger tongued attack does not fix that** (`attack.json`, C-016): the breath 35, 50 or 70 % over
  the note's own behind the tongue, held 30 or 60 ms, leaves the clarion's rise at 62-200 ms and shortens
  the note further (x 0.76-0.84). What is left is the instrument's (the reed's damping, the vents, a tuned
  mouth): the user's call.
- **Accents, sforzando and forte-piano have no recording behind them** (none is on disk): design sizes,
  for the ear.
- Not built: double tonguing, glissando and bends (they need a lip the engine does not have), slap tongue,
  subtone, vibrato (none of 467 recorded notes has one).

## The screen of the listening files (`screen.json`, three seeds each)

Every note in tune (the worst 14 c, in the high trill); no audit fault except the low fluttered
note, flagged "aperiodic" on each seed. The same audit flags the recorded player's own flutter files, with
as much energy between the harmonics (-13 dB against our -14): it is the flutter, not a fault.
Staccatissimo notes are too short for the audit; their measures are in the table above.

| File | What |
|---|---|
| `01_staccato_...` | his staccato phrase then ours, sounding D4; then both again on E5 |
| `02_staccatissimo_...` | the same for staccatissimo |
| `03_nonlegato_...` | non legato |
| `04_tongued_slur_...` | the tongued slur |
| `05_flutter_...` | flutter-tongue |
| `06_trill_...` | a whole-tone trill on D4 (his, ours), then a semitone trill on F5 (his, ours) |
| `07_plain_accent_sforzando_fortepiano_...` | ours only: one note four times, plain, accented, sfz, fp; low then high |
| `08_tongued_then_breath_start_and_taper_...` | ours only: a tongued note stopped by the tongue, then one begun and ended by the breath |
| `09_phrase_with_marks_clarion` | an invented phrase with the marks in context (breath start and swell, slur, staccato eighths, accent, tenuto, fp, trill, non legato, tapered end) |
| `10_phrase_with_marks_chalumeau` | the same phrase an octave lower, in the low register |
