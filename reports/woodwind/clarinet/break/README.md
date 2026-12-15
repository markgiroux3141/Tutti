# The clarinet's break: the hole in a slur, and the note that stays on its twelfth (2026-12-14)

Two faults at slurs into another register, both on today's clarinet, both the **player's fingers and
tongue, not the tube's vents and not the reed's** (the shell reed had the same hole, C-012):

1. **Slurring up across the break opens a hole**: the level falls 14-31 dB for 30-105 ms (C-005).
2. **Slurring down across the break by a wide leap does not land**: at mf and f the low note stays on the
   upper note's twelfth (the old "E4 squeak", wider than it was known to be).

A practised crossing in the player (`tutti/woodwind/clarinet_player.py`; **the player's default since
2026-12-14, C-018**: `PLAIN`; `UNPRACTISED` is the player without it, this study's "today") closes most
of the first and nearly all of the second. Nothing in the instrument changed; no
cache-keyed file was edited. **The user on this set and the marks' (2026-12-14): "the listen files sound good"**; `listen/` has each phrase as today's player
plays it and with the rule (`_today` / `_rule`, -20 LUFS, seed 1). Ledger: C-013, C-014 in
docs/woodwind/CLARINET_DEEP_REED_PLAN.md. Script: `scripts/woodwind/clarinet_break.py`.

## The practised crossing

At a slur into another register (and only there; every other note is sample for sample what it was):

| Habit | Value | What |
|---|---|---|
| `break_tight` | on | the fingers start together: no finger's own lateness (today each control is late by its own 0-10 ms), only the 3 ms jitter |
| `break_rule_s` | 20 ms | the register key is the last control down going up, the first up going down |
| `vent_hand_s` | 15 ms | between the clarion's two vents (written G5 up uses the upper one) the right hand lifts first going up, lands last going down |
| `break_push` | 15 % | the breath over the note's own through the join, for 80 ms |
| `leap_dab` | 0.3, from 9 semitones | at a leap down across the break of a major sixth or more, the tongue brushes the reed for 40 ms as the fingers move |

All design values, sized on the slurs below (three dynamics, five seeds each). No measurement of a
clarinettist's finger order is in hand.

## What recorded players do (`players.json`)

URMP's clarinet parts, every joined pair of notes (814; tongued and slurred are not told apart, so the
shallow end of each class is the slurs'). The level's lowest point at the join, re the note before:

| Where | n | shallowest tenth | quarter | median | under -12 dB |
|---|---|---|---|---|---|
| up across the break | 40 | -7.7 dB | -14.5 | -19.9 | 80 % (34 ms) |
| down across the break | 39 | -4.0 | -6.2 | -13.0 | 51 % |
| between the clarion's vents | 16 | -2.4 | -4.9 | -13.4 | 56 % |
| inside a register | 719 | -3.2 | -9.9 | -14.5 | 65 % |

Real players dip more going up across the break too. With the rule ours sits between their shallowest
tenth and quarter (a median -11.9 dB); it is not cleaner than a player's slur.

## Ours: the hole (`rows.json`; 22 slurs, p / mf / f, five seeds: 330 a variant)

Holes (under -12 dB) of slurs | the median's lowest point | median time under -12 dB:

| | today | fingers at once | register key 30 ms early | 30 ms late | by the rule, 20 ms | fingers tight + rule | **the practised crossing** |
|---|---|---|---|---|---|---|---|
| up across the break (105) | 89, -18.6 dB, 59 ms | 75, -13.7, 23 | 89, -26.0, 80 | 71, -13.2, 21 | 80, -14.4, 31 | 65, -13.2, 26 | **51, -11.9 dB, 0 ms** |
| down across the break (60) | 5; 50 land | 0; 60 land | 0; 58 land | 15; 50 land | 0; 57 land | 0; 60 land | **0; 60 land** |
| between the clarion's vents (75) | 30, -6.2 | 20, -3.4 | 30, -6.2 | 30, -6.2 | 30, -6.2 | 30, -7.8 | **16, -4.2** |
| inside a register (90) | 0, -2.3 | 0, -1.5 | 0 | 0 | 0 | 0 | **0, -2.3** |

- Going up, the register key down early is the worst order and late the best; going down it is the
  reverse (the rule: last down, first up). The breath's push alone does little (30 %: 78 holes of 105); the right hand's order does nothing across the break and is what fixes the vents' pairs
  (C6 to D5 from -27 dB for 49 ms to -15 dB for 12 ms; A5 to C5 from -19 dB for 46 ms to -11 dB, never
  under -12).
- **Not moved by the player:** G4 to written B4 (under -12 dB for 164-225 ms, with the rule and without) and A#4 to
  B4 (-14 dB, 43 ms). That is written B4's slow vent, the known `lvre` candidate: the tube's, the user's
  call.

## Ours: the leap down that stays on the twelfth (`leaps.json`)

30 slurs down across the break, 6-20 semitones wide, each from a held note and from a note just arrived
at, p / mf / f, five seeds: 900 a variant. Landed on the note:

| | all | p | mf | f |
|---|---|---|---|---|
| today | 442 of 900 | 268 of 300 | 80 of 300 | 94 of 300 |
| the fingers' order and the push, no brush | 701 of 900 | 269 | 201 | 231 |
| **the practised crossing** | **898 of 900** | 300 | 299 | 299 |

- The fingers' order alone lands every leap up to a minor sixth (209 of 210) and loses the wide ones
  (an octave or more: a third land); a dip of the breath helps at mf and not at f.
- **The tongue's brush is what lands them**: at every leap, 0.1 deep 883 of 900, 0.2 deep 895, 0.3 deep
  899 (leaving 20 ms after the fingers start is worse: 800 / 867 / 896). It costs a dip of 13-14 dB for
  5-11 ms at the join (a tongued slur's size), so it is used only from 9 semitones, where the fingers
  alone start to fail (200 of 210 at 9, 220 of 270 at 10-11, 72 of 210 from an octave).
- A light tongue on a wide slur down is what players are taught (provisional: model knowledge, no
  measurement in hand).

## K. 622 with the rule (`k622.json`; three seeds a passage)

| | notes in tune | audit faults | holes at joins, today | with the rule |
|---|---|---|---|---|
| without the tongue (3 passages) | 501 of 501 both | 0 | 24 of 465 | 7 |
| as printed (6 passages) | 984 of 984 both | 0 | 12 of 633 | 5 |

Up across the break 18 of 18 joins were holes without the tongue (a median -20.9 dB, 70 ms) and 3 of 18
with the rule (-11.3 dB); as printed 9 of 9 and 2 of 9. The holes left: G4 to B4 (the vent, above),
C6 to D5 (12-16 dB for 2-14 ms, from 27 dB for 100 ms), G4 to C5 on some seeds (13 dB for 11-21 ms).
K. 622 has no wide slur down across the break, so the brush never plays there.

## The listening files (`listen/`, `listen.json`; five seeds screened, seed 1 written)

| File | What | Today (5 seeds) | With the rule |
|---|---|---|---|
| `01_slurs_up_across_the_break` | seven slurred pairs up: G4-B4, G4-C5, A4-C5, A#4-B4, G4-F5, F4-C5, E3-B4 (written) | 23 of 30 crossings are holes, -17.5 dB | 6 of 30, -10.8 dB |
| `02_slurs_down_across_the_break` | seven pairs down: C5-G4, B4-A4, F5-G4, C5-E4, E5-E4, C5-C4, F5-D4 | 20 of 35 land on the wrong note | 0 wrong; 5 brush dips of 10 ms |
| `03_scale_across_the_break_slurred` | E4 up to F5 and back, slurred | 4 of 10 holes | 1 of 10 |
| `04_arpeggio_across_the_break_slurred` | C4 E4 G4 C5 E5 G5 and back | 5 of 20 | 2 of 20 |
| `05_back_and_forth_across_the_break` | G4-C5, G4-B4, A4-C5, G4-F5 back and forth, ending F5-E4 | 35 of 70 holes; the last note wrong on every seed | 10 of 70; no wrong note |
| `06_k622_I_b134-140_no_tongue` | the quick passage, every note joined | 5 holes a seed | 1 |
| `07_k622_II_b1-8_no_tongue` | the Adagio's opening | 2 a seed | 1-2, 2-14 ms each |
| `08_k622_I_b57-64_as_printed` | the solo's first theme as printed | 1 a seed | 0 |

In file 02 today's take has four wrong notes (seed 1: C5-E4, E5-E4, C5-C4, F5-D4 each land a twelfth
high). The seed-1 files with the rule have no hole except C5-C4's brush (13 dB for 9 ms) and, in file 05,
G4-B4 (14 dB for 50 ms: the vent).
