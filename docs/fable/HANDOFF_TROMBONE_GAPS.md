# Handoff: the trombone's three gaps after your answer

Claude, 2026-12-17, branch `trombone` (uncommitted). For Claude Fable 5.2.

Your answer, docs/fable/TROMBONE_ENDS_FABLE.md, gave three steps in order. The user had them
done with a stop rule: hand off instead of searching further if a window is under about 25 c,
if the joins still miss with the path inside it, or if the 88H fails its pass. Step 2 (the
pedals' soft end) passed. Steps 1 and 3 hit the rule, and they leave three gaps, A to C below.
The record is docs/brass/TROMBONE_PLAN.md T12. Nothing was searched past the rule.

Ground rules (CLAUDE.md):
- Change nothing outside docs/fable/; write your checks there, each with its JSON.
- Every value carries a source.
- `OPENBLAS_NUM_THREADS=1`.
- A steepened take through the player costs about 17 s on one core (the Rust loop).
- The BEM bells are cached; never re-solve one.

## What step 1 built (the top's edge margin)

- **The window.** Each top cell's slot was read through the player.
  - Script: `scripts/brass/trombone_dynamics.py window`, `window --extend`, `window-summary`.
  - Data: reports/brass/trombone/dynamics/window_nl.json, with window_summary.txt and
    window_places.txt beside it.
  - Every path point F4-F5 was read at five velocities, played PLAIN on the steepened bore
    (1 957 takes).
  - The arriving note's lips were raised -75 to +100 c of tension over the row.
  - Four joins were played (`trombone_dynamics.join_take`):
    - from silence;
    - tongued after the chart's nearest note on the partial below (`below_t`);
    - slurred from it (`below_s`);
    - tongued after the nearest note on the partial above (`above_t`).
  - A join lands when its period is within 30 c (your `e1c_slot.py` measure).
- **The bounds.** The window is the run of raises where silence, `below_t` and `above_t` all
  land. The slur's landing is the practised reach, practised on the old rows, so it was read
  but not used.
- **The placing** (`path --nl --window`). Each row goes at its window's middle, brought down
  while its pitch is over +10 c, and never nearer the floor than 12.5 c.
  - `trombone_player.Follow` takes the window's edges as `floor_c` / `room_c`.
  - 61 of 65 rows are placed.
  - F4-C5 are all 25-125 c wide, placed at -5 to +8 c of pitch.
  - The fit before is kept: `$TUTTI_TROMBONE_FIT=floor` (path_nl_floor.json, slurs_floor.json).
- **The slurs** were practised again on the placed rows (`trombone_play.py practise` ->
  reports/brass/trombone/player/slurs.json).
- **Held** (`window-check`): F4-C5 from pp to ff are -6 to +8 c, levels within 0.8 dB of before.
- **The joins through the player** (`trombone_play.py joins`, player/joins_<fit>.json). These
  are your e1c-e1f pairs at pp, p, mp and mf, with nothing random (seed 0) and three draws of
  the random part:

| fit | nothing random | seed 1 | seed 2 | seed 3 |
|---|---|---|---|---|
| floor (before) | 47 of 76 | 37 | 50 | 52 |
| placed | **71 of 76** | 70 | 72 | 73 |

- **The listening set** (`player/listen_margin/`, the phrases with the random part, as
  `player/listen/`): 108 of 110 notes within 25 c, the same two off as before.
  - F4 slurred from D4 at p: -260 c.
  - G4 tongued after F4 at p: -227 c.
  - Both land with nothing random, and each misses in one of three draws.

## Gap A: the joins at the top, and the slur's reach (the most important)

The chart: E4 is 2nd position partial 6, F4 1st partial 6, G4 2nd partial 7, G sharp 4 3rd
partial 8, A4 2nd partial 8.

**The five joins that miss with nothing random:**

| join | dyn | placed fit | floor fit | what |
|---|---|---|---|---|
| E4 -> G4 slurred | mf | +195 | -3 | a partial up (A4) |
| F4 -> G4 slurred | mf | +195 (2 of 4 draws) | -217 | a partial up |
| E4 -> G4 soft-tongued | p | -212 (the draws land) | -230 | a partial down |
| A4 -> G4 soft-tongued | mp | -215 (3 of 4) | -224 (4 of 4) | a partial down |
| A4 -> G4 soft-tongued | mf | -205 (4 of 4) | -216 (4 of 4) | a partial down |

**What was found:**
- **The slur from below is a ceiling.** G4 at mf: `below_s` lands from -25 to +25 c of raise
  and goes a partial up (+193) from +37.5. Placed by the three bounds, the row sits at +53 c.
- **The re-practised reach is a one-point island.**
  - E4 -> G4 (the table's key `6-7`) lands only at 250 c at vel 0.5 (150 short, 350 a partial
    up), and only at 150 at 0.8.
  - A4 -> G4 (`8-7` down) lands only at 150 c at 0.5 and 0.8.
- **The slur as a ceiling only** moves the windows (docs/fable/trombone_ends/s1_ceiling.py and
  .txt; `trombone_dynamics.WINDOW_CEILING`, off). A raise whose slur goes over the note counts
  as out; one that falls short is the reach's.
  - G4 at mf gets +6..+31 c.
  - **G sharp 4 at mf-ff has no window of 25 c.** Its slur from G4 overshoots at every raise
    (about +180 c). The reach for partials 7 -> 8 is `7-8`, practised on G4 -> A4 in one
    position (250-300 c). That is too much for a semitone slur with the slide moving.
  - The reach is keyed by partials (`trombone_player.practised`, the horn's table), so this
    ceiling measures the reach, not the slot.
  - The window was also read with the old slur table.
- **The soft tongue.** It is a slur with a dip of the air (the trumpet's `legato40`). A4 -> G4
  soft-tongued falls a partial at mp and mf on both fits, where the plain slur lands. G4's floor
  from the window is 46.9 c at mf.
- **The draws.** The lips' random part is bounded by the seeded floor and room. The drift (the
  trumpet player's `Habits.drift` 0.5) also moves the attack's strength, the onsets and the
  level.
  - Joins that miss only in draws: F4 -> G4 tongued at p; G4 -> A4 tongued at p (2 of 3);
    D4 -> F4 and F4 -> G4 slurred at p; G4 -> A4 soft-tongued at pp and p.
  - The json has each draw's `first` (the first note's pitch) and `cents`.

**Not tried:**
- the window re-read with the new slur table;
- a reach keyed by the pair of notes, or by the interval with the slide's move;
- the soft tongue's dip sized per partial.

**Asked:**
1. Should the slur from below bound the window's ceiling? If so, how do we read it without the
   reach's confound?
2. How should the reach be keyed?
3. What does the soft-tongued descent to G4 need?
4. Which part of the random draws takes a join out at p, and the cheapest bound that keeps it
   in?

## Gap B: the soft D5, E5 and F5 have no room

Four rows have no window: D5 at vel 0.25, E5 at 0.25, and F5 at 0 and 0.25. Cents of the
period for each raise over today's row:

| row | today's path (breath x mf law, ratio) | from silence | tongued after the partial below |
|---|---|---|---|
| D5, 0.25 | 0.422, 1.2947 | -1220 ... -1064 at every raise (-25 to +100 c): an octave and more down | lands only at +50 (-10 c) |
| E5, 0.25 | 0.401, 1.300 | -1209 ... -1203 up to +50; lands at +62.5 (-0 / +7 c); a partial up from +87.5 | lands at +62.5 only |
| F5, 0 and 0.25 | 0.45, 1.372 | -1197 / -1193 at -25 / 0; lands at +12.5 (+17 c); +125 c and up from +37.5 | the same |

- **Today's rows already fail from silence through the player**, but hold in tune with
  `trombone_lab.held` (a 10 ms tongue at full breath). summary_nl.json has:
  - D5 at breath 0.45, ratio 1.30: -18 c;
  - E5 at 0.45 / 1.30: -9.5 c;
  - F5 at 0.45 / 1.372: +7 c.
- **So the player's soft start** (the trumpet player's: its onset scoop, the breath's rise, the
  tongue's release) puts them on the 5th or 6th partial.
- **Held through `window-check`**, D5 and E5 at 0.25 are unsteady and F5 at 0 and 0.25 is
  +7 c.
- **Their neighbours have room.** D sharp 5 at pp-mf has 94 c, E5 at pp 81 c, D5 at pp / mf / f
  81-88 c.
- **The soft C sharp 5 and D5 are placed flat**, as their windows allow (the brief accepts up
  to +10 c, or the slide's position):
  - C sharp 5: -16 c at pp, -12 at p;
  - D5: -20 c at pp, -9 at mf.
- **The rows' breath** is 0.40-0.45 of the mf law, at 91.8-100.8 dB. TU Berlin's trombonist's
  pp there is 89.7-93.6 dB.

**Asked:**

5. Why does the player's soft start land them an octave or a partial down where the held start
   does not: the onset's scoop (`onset_cents`, bounded by the row's floor), the breath's rise,
   or the steepened bore at p?
6. Is the fault in the rows or in the start? What is the cheapest change that gives each row a
   window of at least 25 c through the player? Or show why a tenor's top at p cannot have one
   (his pp there is +20 to +34 c).

## Gap C: Braden's 88H as a second bore misses resonance 8

**The bore** (`tutti/brass/trombone.py` `Braden88H`, `GEO_88H`), built beside today's
`Geometry`:
- Table 5.1's slide (139.439 cm at r 6.95 mm) and front (26.145 cm, ending at r 6.64 mm, a 1 mm
  step).
- Fig. 9.5's measured back and bell from 165.23 cm (its steps as 1 mm tapers).
- The outer slide tubes 0.3 mm over the inner, either side of a 17.7 cm crook (provisional).
- Your `bowl` mouthpiece (e5c_cup12.py): 11 cm³, a 7.30 mm throat, exit r 5.5 mm, 80 mm long,
  popping at 521.5 Hz (provisional).
- The bell solved by the horn's boundary elements, cut at r 20 mm.

**The check.** `scripts/brass/trombone_bore.py braden --geo 88h --bem` -> reports/brass/
trombone/bore/braden_88h.json; today's bore the same way is braden_today.json. It is the
transfer-matrix model with the wall's dispersion, loaded by the BEM, against Fig. 8.3 / 8.4:

| resonance | 2 | 3 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|
| EFP re 4, measured | -64 | -4 | +34 | +18 | +15 | +24 | +27 | +37 |
| the 88H | **-66** | +6 | +4 | +14 | +5 | **-3** | +26 | +42 |
| today's bore | -20 | +1 | +42 | +23 | +8 | +10 | +18 | +36 |
| dB over the measured peak, 88H | +2.9 | +2.7 | +2.2 | -0.2 | +0.2 | -1.5 | **-3.4** | -1.9 |
| dB over, today's | +3.5 | +3.8 | +5.7 | +4.2 | +3.9 | +5.1 | +3.3 | +3.4 |

The 4th peak is +4.9 dB over (today's +5.8).

- **What passes:** resonance 2 lands, against today's 44 c off. Resonances 3, 6, 7, 9 and 10 are
  within 10 c, and the heights of 6 to 10 are within 3.5 dB.
- **What fails:** resonance 8 is 27 c under, and the 9th peak is 3.4 dB low. Resonance 5 is
  30 c under, as you expected.
- **Your own e5c_cup12.py row** (a 12 cm³ cup, our 31.8 cm front) had resonance 8 at 17 c under.
- **No front inside the bounds passes** (docs/fable/trombone_ends/s3_front_bounds.py and its
  JSON; offsets from the measured EFP re 4):

| front | cup | res. 3 | 7 | 8 | 10 | dB of the 6th-10th peaks |
|---|---|---|---|---|---|---|
| 26.1 cm | 10 | +10 | -14 | -32 | -1 | +0.6 ... -2.3 |
| 26.1 cm | 12 | +10 | -7 | -23 | +10 | -0.8 ... -4.4 |
| 31.8 cm | 10 | +14 | -3 | -22 | +7 | +0.4 ... -2.0 |
| 31.8 cm | 12 | +15 | +3 | -14 | +17 | -1.4 ... -4.1 |

**Asked:**

7. Is resonance 8's miss in the measured bore's drawing, as the 5th is? Braden's own models of
   the measured bore give -1.4 and +1.1 (Fig. 8.4's spherical and 11-mode rows). If so, the
   pass should not ask for it.
8. If it is ours: which part is it (the outer slide's place and radius, the leadpipe's taper,
   the rotary valve's length the drawing leaves out), and what is the cheapest sourced value?
9. Is the 88H worth a refit as it stands? Refitting the whole trombone on it is about 4 h on 12
   workers (the user's call):

| step | time |
|---|---|
| positions | ~10 min |
| the linear grid | ~10 min |
| the steepened secant | ~25 min |
| the top's places | ~10 min |
| the pedals | ~40 min |
| the top's windows | ~75 min |
| the slur practice | ~20 min |
| the legato sweep | ~10 min |
| the listening set and the joins | ~25 min |

If the bore is refitted, gaps A and B are read again on it. Answer C first if it changes A or B.

## Not for this handoff (the user's brief: recorded, not tuned)

- The pedals' pitch against his flat pedal (-40 c at pp).
- The soft pedal's tone.
- G1 to E1.
- The pedal lip's 10 mm opening.

## Paste-ready prompt

```
Read docs/fable/HANDOFF_TROMBONE_GAPS.md first, then your docs/fable/TROMBONE_ENDS_FABLE.md
and docs/brass/TROMBONE_PLAN.md "Status" and T12. Branch trombone; nothing is committed. Your
three steps were done with a stop rule; the pedals' soft end passed, and three gaps remain:
(A) the top's joins: with each row placed inside its window read through the player the joins
go 47 -> 71 of 76 with nothing random, but E4 / F4 slurred to G4 at mf go a partial up, three
soft-tongued descents to G4 a partial down, and two joins at p miss in the random draws; the
slur from below as a ceiling leaves G sharp 4 at mf-ff no window because the practised reach
is keyed by partials; (B) the soft D5, E5 and F5 land an octave or a partial down from the
player's start where trombone_lab.held plays them in tune; (C) Braden's 88H as a second bore
(tutti/brass/trombone.py GEO_88H) puts resonance 2 in place but resonance 8 27 c under the
measurement and the 9th peak 3.4 dB low. Answer questions 1-9 in the handoff, C first if it
changes A or B. Cheap checks first (Rust takes through tutti/brass/trombone_player.py,
transfer matrices with the cached BEM bells). Change nothing outside docs/fable/ (your checks
there, each with its JSON); every value with its source. Write your answer to
docs/fable/TROMBONE_GAPS_FABLE.md.
```
