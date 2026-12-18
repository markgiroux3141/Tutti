# The trombone's three gaps: an outside opinion

Claude Fable 5.2, 2026-12-17, answering `docs/fable/HANDOFF_TROMBONE_GAPS.md`. Branch `trombone`.
**Nothing outside `docs/fable/` was changed**: no engine, player, config or stored fit. The
checks are scripts in `docs/fable/trombone_gaps/` (each writes a JSON and a log beside itself;
the commands are in "What was run"). They build the player's own controls, may rewrite them or
the player's table in memory, and play them through the Rust loop on the steepened bore, on the
placed fit. Unless a seed is named a take is the player with nothing random
(`trombone_player.PLAIN`), **one draw each**. Every change proposed here is the user's call.

## In short

1. **C. The 88H's resonance 8 is the drawing's miss, not our code's.** Our model of Braden's
   drawing agrees with his own model of it to 2.8 c rms and misses his measurement where his
   does: resonance 5 by +31 c, 8 by +27. No widening, bow or added length explains both, and I
   found no sourced value to change. From resonance 3 to 10 today's bore is nearer the
   measured instrument than the drawing is (7.2 against 15.6 c rms). **Keep today's bore; no
   refit as it stands.** A and B are answered on it.
2. **B. The start is not at fault; the rows are.** The soft D5, E5 and F5 sit in a band
   between 0.36 and 0.48 x the mf breath where the note's period doubles (lines at half and at
   1.5 x the note). The held start gives the same state; the fit's reading cannot see it,
   and the steepened grid has no breath between 0.3 and 0.45 x to route around it. Moved off
   the band each row has a window of 37 to 75 c through the player. D5 has no clean note
   between 95.6 and 99.0 dB. About 400 takes, the fit only.
3. **A. The joins.**
   - The two slurs to G4 at mf miss because, with the slur's 30 % ease, the reaches that land
     are a run under 100 c wide, and it moves by that much from one take to another: the
     practised 250 c lands in the practice's take and goes a partial over in the join's. The
     slur's ceiling in the window was that reach.
   - One gesture for every joined note between partials (the lips 250 c past the note going up;
     175 c under it going down at pp and p, 150 c from mp; no dwell; the air eased 0.8 and not
     bounded by the softest breath; all design), with the lips' draw bounded as below, lands
     **76 of 76 joins with nothing random and in each of three draws**, against today's
     71 / 70 / 72 / 73. Played that way the slur from below reads the slot, and it should
     bound the window.
   - **Its cost is a deeper join**: a slur's energy index 0.46 against today's 0.57 and
     Lisboa's bass trombonists' 0.59; at mf a slur dips 16 dB where it dipped 9. That is the ear's
     to judge before anything is fitted to it.
   - The soft-tongued descent to G4 falls a partial from the 20 ms the lips are held under
     the note; without the hold it lands at any dip.
   - In the draws, the part that takes a join out at p is the lips' random draw resting on its
     bound, 10 c inside the tongued floor. It is worth 1-2 c of pitch. A bound of 30 c
     restores five of six with today's gesture, and every tongued join in the draws.

## Gap C. The 88H's resonance 8 (asked first: it does not change A or B)

### 7. Yes: the miss is in the measured bore's drawing, as the 5th's is

Our model of the drawing agrees with Braden's own model of it and misses his measurement where
his does (`c1_where.py`: `trombone.GEO_88H` through the transfer matrices with the wall's
dispersion, loaded by the cached boundary-element bell; the equivalent fundamental pitch re
resonance 4, cents; his three rows are Fig. 8.4's):

| resonance | 2 | 3 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|
| his measurement | -64.0 | -3.8 | +34.3 | +18.3 | +15.2 | +23.8 | +27.2 | +37.2 |
| his spherical-wave model of the drawing | -68.9 | +4.6 | +6.8 | +18.9 | +7.4 | -1.4 | +24.1 | +39.2 |
| his 11-mode model of it | -70.5 | +3.5 | +8.2 | +19.9 | +7.3 | -0.5 | +25.1 | +38.3 |
| ours of it | -65.5 | +6.0 | +3.5 | +14.1 | +4.9 | -3.4 | +25.6 | +42.3 |
| ours minus his spherical | +3.4 | +1.4 | -3.3 | -4.8 | -2.5 | -2.0 | +1.5 | +3.1 |
| the measurement minus his spherical | +4.9 | -8.4 | **+27.5** | -0.6 | +7.8 | **+25.2** | +3.1 | -2.0 |
| the measurement minus ours | +1.5 | -9.8 | **+30.8** | +4.2 | +10.3 | **+27.2** | +1.6 | -5.1 |

- **Ours against his spherical-wave model: 2.8 c rms over resonances 2-10.** Ours against the
  measurement: 14.7 c rms. His model misses the measurement by the same amounts at the same
  resonances: 5 and 8 by 25-31 c, 7 and 3 by 8-10 c.
- He says so himself: his models and the measurement show "discrepancies of up to 40c, most
  notably for peak 5" (thesis 8.3, p. 97). He lists the possible causes without settling them
  (the BIAS head, no baffle, the drawing at the bends and the leadpipe, the wall-loss model,
  the bends left out of the model) and closes: "until this discrepancy is resolved, or at least
  reduced, the required design tolerance is unattainable" (9.3).
- **The heights say the same.** Our peaks over his 11-mode model's (Fig. 8.3): +0.7, +1.0, +1.0,
  +0.6, 0.0, -0.7, -1.8, -2.2, -2.0 dB on resonances 2-10. The 9th peak's -3.4 dB against the
  measurement is -2.2 dB from our provisional 11 cm³ mouthpiece against his and -1.1 dB his own
  model's miss. It is the mouthpiece, not the tube.

So the pass should hold our code to **his model of the drawing** (it passes: 2.8 c rms, heights
within 2.2 dB) and should not ask the drawing for the measured resonances 5, 7 and 8.

### 8. It is not ours, and no one place in the drawing explains it

- **No single widening or narrowing does it** (`c1_where.py`: the radius x 1.03 over 10 cm, every
  5 cm along the bore, sized freely to the measurement-minus-ours). The best place, 0.80-0.85 m
  from the rim (in the slide, before its bow at 0.96 m), still leaves 9.9 of the 14.7 c rms. It
  raises resonance 2 with 5 and 8, so it buys them with the one resonance the drawing has
  right.
- **The slide's bow is not it** (`c2_bores.py`). With Smyth & Scott's measured bow radius
  (7.4 mm over 17.7 cm, another trombone's) in place of Table 5.1's plain 6.95 mm, resonances 5
  and 8 go further under: -38 and -40 c against the drawing's -31 and -27 (7.2 mm: -35, -35).
- **A length the drawing leaves out is not it** (`c3_length.py`: 2, 4 and 8 cm of the neckpipe's
  bore added, as a rotary valve's passage would be; the neckpipe is a cylinder, so the place
  does not matter). Resonances 5 and 8 go to -32 / -28, -34 / -29 and -37 / -30 c, and
  resonance 2 to -5, -9 and -16.
- The leadpipe's taper and the mouthpiece were covered by the handoff's own table (no front
  inside the bounds passes).

I found no sourced value to change. The three models of this drawing (his two and ours) agree
with each other and not with the instrument, which is what he reported.

### 9. Not worth a refit as it stands

Against the measured instrument (`c2_bores.py`; offsets from the measured equivalent fundamental
pitch re resonance 4, cents; the rms over 3-10, the playing register above the second partial):

| bore | cup cm³ | 2 | 3 | 5 | 6 | 7 | 8 | 9 | 10 | rms 3-10 | rms 2-10 | dB over the measured peaks 6-10 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| today's | 5.7 | **+44** | +5 | +7 | +4 | -8 | -13 | -9 | -1 | **7.2** | 16.2 | +4.2 +3.9 +5.1 +3.3 +3.4 |
| today's, the bowl mouthpiece at 8 | 8.0 | +37 | +2 | +7 | +11 | +5 | -1 | +4 | +14 | 7.1 | 14.1 | +1.2 +0.9 +2.3 +0.5 +0.7 |
| today's, at 9 | 9.0 | +38 | +2 | +5 | +10 | +7 | -1 | +5 | +17 | 7.8 | 14.5 | +0.7 +0.2 +1.4 -0.7 -0.4 |
| today's, at 10 | 10.0 | +38 | +3 | +2 | +9 | +8 | +0 | +7 | +21 | 9.0 | 15.3 | +0.0 -0.6 +0.5 -1.9 -1.5 |
| the 88H's drawing | 11.0 | **-2** | +10 | -31 | -4 | -10 | -27 | -2 | +5 | **15.6** | 14.7 | -0.2 +0.2 -1.5 -3.4 -1.9 |

- **The drawing wins one resonance and loses the register.** It has resonance 2 (-2 c against
  today's +44). From 3 to 10 it is twice as far from the instrument as today's bore (15.6
  against 7.2 c rms), and its two large misses sit on the partials the top's joins use: 8 is
  A4, G sharp 4 and A sharp 4.
- **The heights are the cup's, on either bore.** Today's bore with the first answer's bowl
  mouthpiece at 8-9 cm³ (popping at 568-550 Hz) has peaks 6-10 within +2.3 / -0.7 dB of the
  measured ones and resonances 3-9 within 11 c; resonance 10 goes to +14 / +17 c and
  resonance 2 stays at +37. From 10 cm³ the 9th and 10th peaks fall 1.5-4 dB under and
  resonance 10 goes to +21 c and more. That is a second, smaller candidate than the 88H, and it
  is still the whole refit (about 4 h on 12 workers), because the bore's code keys every fit.
- So: **keep today's bore.** What the 88H would have bought is resonance 2 (the first
  answer's problem 3), at the price of 5 and 8. If the user wants one refit, the cup at 8-9 cm³ on
  today's bore is the one I would price first, and only after A and B are settled on today's
  fit: it lowers peaks 6-10 by 3 dB, which moves every top slot the windows were read in.

Gaps A and B are therefore answered on today's bore.

## Gap B. The soft D5, E5 and F5

### 5. The start does nothing: the rows sit in a band where the note's period doubles

`b1_start.py` played the four rows from silence with the player's start and with each of its
parts changed in turn: no scoop, the lips still, the breath rising with the tongue, a 4 ms
tongue, the lab's held start (`trombone_lab.controls`: the breath over 20 ms with a 10 ms
tongue, the lips still), a scoop from above, and the linear bore. **Every one gives the same
state, the held start included**:

| row | the period | the strongest lines in the cup (Hz, dB re 1 Pa) |
|---|---|---|
| D5, 0.25 | -1216 c | **583.3 at 55.6**, 872.2 at 35.8, 291.7 at 33.7 |
| E5, 0.25 | -1206 c | **655.5 at 55.8**, 986.1 at 32.8, 327.8 at 27.8 |
| F5, 0 and 0.25 | -1193 c | **700.0 at 56.5**, 1402.7 at 29.9, 1052.7 at 28.7 (350.0 at 28.8 held) |

- The note's own line is the strongest by 20 dB and more. Beside it stand a line at half its
  frequency and one at 1.5 x, 22-28 dB under it. That is a period-doubled note: the right
  note with a subharmonic, not a note an octave down.
- **The two readings are one state.** `lip_soft.measure` reads the line near the note and calls
  it in tune (the held D5's line is at 580.5 Hz, the -18 c of summary_nl.json). The window's
  autocorrelation reads the doubled period and calls it -1200 c. Nothing differs between the
  held start and the player's.
- It is not the steepened bore (the linear bore gives the same lines within 0.5 dB) and not the
  scoop (`no_scoop` and `lips_still` are the player's take to 0.1 c).
- The half-frequency line sits on a tall resonance each time: D5 is partial 10 and its half is
  partial 5 (291.7 Hz); E5 and F5 are partial 12 and their half is partial 6.
- The controls beside them are clean: for D sharp 5 at 0.25 and D5 at mf the three strongest
  lines are the note's own harmonics, with every start.
- **A caution for gap A's window data:** a reading near -1196 c (A4 at pp from +37.5 c of raise)
  is this doubling, not a fall of a partial.

So the answer to "the scoop, the breath's rise, or the steepened bore" is none of them. The
fault is in the rows.

### 6. Each row has a window of 37-75 c once it is moved off the band

**The band** (`b2_map.py`, summarized by `b2_bands.py`): each note from silence with the
player's own start, its breath and lips set by hand, 243 cells. The lips are in cents of
tension re the row before the window (path_nl_floor.json); "clean" is the period within 30 c
and the half-frequency line at least 30 dB under the note's; the level is sound power.

| breath x the mf law | D5 (row at 0.422, 0 c; target 97.8 dB) | E5 (row at 0.401, 0 c; 97.9 dB) | F5 (row at 0.45, 0 c; 93.6 and 98.0 dB) |
|---|---|---|---|
| 0.30 | clean -50..-25 (82.5-89.9 dB) | clean -50..0 (90.9-94.3) | silent |
| 0.33 | clean -75..-25 (92.9-94.7) | clean -50..+50 (87.8-97.0) | clean -100..-25 (92.1-97.7) |
| 0.36 | doubled -75..-50; clean -25..0 (94.8-95.6) | doubled -75..0; clean +25..+50 (93.6-96.4) | clean -75..0 (94.8-98.6) |
| 0.39 | doubled -50..0; **no clean cell** | doubled -75..+25; clean +50 (97.8) | doubled -100..-75; clean -50..0 (95.5-99.6) |
| 0.42 | clean -50 (98.7); **doubled -25..+25** | clean -50..-25; **doubled 0..+50** | doubled -100..-25; clean 0 (99.4) |
| 0.45 | clean -50..0 (99.2-99.8); doubled +25 | clean -50..+25 (101.1-102.2) | clean -100..-75; **doubled -50..0** |
| 0.48 | clean -25..+50 (99.5-100.4) | clean -50..+50 (101.7-103.1) | clean -100..-25; doubled 0 |
| 0.60 | clean -50..+75 (102.4-104.0) | clean -50..+100 | clean -50..+25 (105.2-106.4) |

- The doubling is a band that crosses each slot on a slant, between about 0.36 and 0.48 x the
  mf breath. Today's three rows (in bold) lie in it. From 0.60 x up there is none.
- **Why the rows landed there.** The steepened grid has the breaths 0.3, 0.45 and 0.6
  (`trombone_dynamics.BREATHS_NL`) and the path reaches a level by going between them, so a
  p row comes out at 0.40-0.45 x. And the grid's reading (`lip_soft.measure`, the line near the
  note) cannot see a doubled period, so nothing marked those cells.
- **What it sounds like** (`b4_heard.py`: the four rows as stored, 1.2 s, the radiated sound).
  The half-frequency line is 36-43 dB under the note's, but the line at 1.5 x the note is
  only 15-27 dB under it (D5: -14.8 dB, over its own second harmonic at -19.9). On the clean
  controls (D sharp 5 at 0.25, D5 at mf) both are 51-68 dB under. So the stored rows sound the
  right note with a fifth over it: a split tone, not an octave drop.

**The window through the player** (`b3_window.py`). A candidate row is put in the player's
table in memory (its breath, its lips, a floor and room of 25 c for the scoop's bound) and the
window's own four joins are played at raises of -37.5 to +37.5 c. For E5 and F5 the neighbour
below is D5, played on its candidate (0.50 x):

| row | the candidate (breath x, lips re the row, ratio) | window of the three bounds | the slur from below | sound power in it | the row's target |
|---|---|---|---|---|---|
| D5, 0.25 | 0.45, -25 c, 1.2761 | -19..+37.5 (**56 c**, open above) | lands from 0 c up | 99.0-99.6 dB | 97.8 |
| D5, 0.25 | 0.50, +12.5 c, 1.3041 | -37.5..+37.5 (**75 c**, open both ways) | lands -25..+12.5 | 100.1-101.1 | 97.8 |
| D5, 0.25 | 0.33, -50 c, 1.2578 | -6..+31 (**37.5 c**; a doubled cell just under it) | lands from 0 c up | 92.8-94.1 | 97.8 |
| D5, 0.25 | 0.36, -12.5 c, 1.2854 | 12.5 c | | 95.6 | fails |
| E5, 0.25 | 0.36, +37.5 c, 1.3285 | -31..+19 (**50 c**; the cell at -37.5 c is in pitch with its half line at -28 dB, `d` in the log: left out) | lands over all of it | 93.9-97.1 | 97.9 |
| E5, 0.25 | 0.50, +12.5 c, 1.3094 | -37.5..+37.5 (**75 c**, open both ways) | lands over all of it | 102.3-103.3 | 97.9 |
| F5, 0 and 0.25 | 0.36, -37.5 c, 1.3426 | -37.5..+37.5 (**75 c**, open both ways) | lands over all of it | 89.7-98.6 | 93.6, 98.0 |
| F5 | 0.50, -25 c, 1.3523 | 12.5 c | | 100.6 | fails |

- **E5 and F5 have a clean p at their targets** (E5's loudest clean cell is 0.8 dB under
  its). F5's window at 0.36 x spans 89.7 dB (the lips
  at its top) to 98.6 dB (at its bottom), so both its rows fit in it and its softest note goes
  from 7.2 dB over TU Berlin's trombonist's pp to under it.
- **D5 has no clean note between about 95.6 and 99.0 dB**: at 0.39 x no cell of the map is
  clean. Its p row can sit 1.2-1.8 dB over its target (0.45 x, 56 c of window) or 4 dB under
  it (0.33 x, 37.5 c). I would take the first.
- D5 is 17-23 c flat in every clean soft cell, whatever the lips do. That is its position
  (3.9 cm out), not its lips: the lips cannot tune it here, the slide can.

**The cheapest change that gives the four rows their windows:**

1. In the path's fit, a cell whose period is doubled is not the note: read the period as the
   window does (`_acf_cents`), or the half-frequency line, beside `lip_soft.measure`.
2. For D5, E5 and F5 add the breaths 0.33, 0.36, 0.39, 0.42 and 0.48 x to the steepened grid
   (three notes x five breaths x the grid's ratios: about 250 takes from silence, 10 min on
   12 workers by the handoff's 17 s a take).
3. Then `window` and `path --nl --window` as they are, on those three notes (4 rows x 4 joins
   x 9 raises: 144 takes).

No engine or player change. **What it does not cure:** the player goes from row to row along the
breath, so a D5 swelled from pp to mf still crosses the band between about 0.36 and 0.42 x, and
E5 and F5 cross it between 0.39 and 0.48 x. More rows cannot route around it on D5 (no clean
cell at 0.39 x). I found no source that says a tenor's soft D5 to F5 does or does not split
this way, so I cannot call the band right or wrong; the half-frequency partner is the 5th or
6th resonance, the tallest on the horn, and the measured 88H has resonances 5 and 10 as near
an octave as ours (3 c apart against our 6). If the user hears it as a fault in a swell,
that is a lip question for another handoff. So a tenor's top at p can have its windows; this
is not his sharp pp.

## Gap A. The joins at the top and the slur's reach

### What a join between partials is on this instrument (`a1_gesture.py`)

Both partials hold with the lips on either note's row. With the lips taken straight to the new
row and nothing else, E4 to G4 stays on E4's partial (-224 c at p, -205 at mf) and A4 to G4
soft-tongued at p stays on A4 (+204 c) with the lips 161 c under A4's own row. So a joined
note has to leave the old note's basin, and there are two ways: throw the lips past the note
(the reach), or let the air fall until the old note dies and the new one starts where the
lips are (the ease).

`a1_gesture.py` switches the player's own reach off and writes the gesture on its controls:
the lips to the reach over the slur's 40 ms, a dwell there, back over 40 ms, with the air eased
a share. The run of reaches that land, no dwell (the grid is 50 c on the first two joins,
100 c on the others; "leg" rows are the soft-tongued join at 0 / 150 / 300 c):

| slur up | dyn | the air eased 0.3 (the player's slur) | 0.6 | 0.8 |
|---|---|---|---|---|
| E4 to G4 (one position) | p | 200-350 | 250-350 | 50-350 |
| | mf | **200 only** | 50-350 | 0-350 |
| G4 to G sharp 4 (the slide 11 cm out) | p | 50-350 | 0-350 | 0-350 |
| | mf | **100-200** | 0-200 and 350 | 0-350 |
| F4 to G4 | p | 200-300 | 200-300 | leg: 300 |
| | mf | **200 only** (300 a partial over) | 100-300 | leg: 0-300 |
| G4 to A4 | p | 200-300 | 200-300 | leg: 300 |
| | mf | 200-300 | 100-300 | leg: 0-300 |
| D4 to F4 | p | 300 | 100-300 | leg: 0-300 |
| | mf | 200-300 | 100-300 | leg: 0-300 |

| join down | dyn | under the note 20 ms (the player's), eased 0.3 | the same, 0.6 | no dwell |
|---|---|---|---|---|
| A4 to G4 slurred | p | 150-200 | 150-200 | |
| | mf | **150 only** (100 stays up, 200 falls a partial) | 50-100 | |
| G4 to E4 slurred | p / mf | 0-150 / 50-200 | 0-150 / 0-200 | |
| G4 to F4 slurred | p / mf | 0-150 / 100-200 | 0-200 / 0-200 | |
| A4 to G4 soft-tongued | p | | | the player's ease: stays on A4 at 0-150; eased 0.8: 150 |
| | mf | | | **0-150, either ease** |

What it says:

- **With the player's 30 % ease the run that lands at mf is under 100 c wide** on E4 to G4,
  F4 to G4 and A4 to G4. The practice (its grid 0, 40, 80, 150, 250, 350 c) found one landing
  point for E4 to G4 at mf, 250 c, and the table took it (practise_margin.log). In the joins'
  take, whose second note is 0.6 s where the practice's is 0.8 s, 250 c goes a partial over
  and only 200 c lands. A run that narrow moves by its own width between two takes of one
  slur: that is the "one-point island" and the two slurred misses at mf. The landing follows
  the throw's peak, so raising the row 25 c does what 25 c more reach does: the slur's ceiling
  in the window was the reach.
- **One pair of partials has different runs.** 7 to 8 lands at 200-300 c on G4 to A4 and at
  100-200 c on G4 to G sharp 4 at mf, so a table keyed by partials cannot hold both.
- **With the air eased 0.6-0.8 and no dwell the runs are 200-350 c wide**, and at 0.8 the reach
  hardly matters at mf.
- **A dwell at the reach cuts the run from above.** At mf E4 to G4 with 40 ms at the reach goes
  a partial over from 200 c at every ease (G4 to G sharp 4 from 150 c). Going down, the
  player's 20 ms under the note with a soft tongue's deep ease is what drops A4 to G4 a
  partial: without the dwell it lands at any reach from 0 to 150 c at mf.

### The rule that lands them (`a3_rules.py`)

One gesture for every joined note between partials, slurred or soft-tongued: **the lips thrown
past the note going up and under it going down, no dwell, the air eased 0.8 and not bounded by
the note's softest breath.** It was played with two sets of sizes:

- **R2**, what the grids pointed to: 300 c up, 150 c down. The tables below are R2's unless
  they say otherwise.
- **R5**, after the draws showed both of R2's sizes at an edge (question 4): **250 c up; 175 c
  down at pp and p, 150 c at mp and mf.** This is the one I would put forward.

Every size is design: found by playing. The gesture is written on the player's controls in
memory at the glide's own start; nothing else of the player changes. Over the handoff's 76
joins (`trombone_play.JOINS` at pp, p, mp, mf; seeds 1-3 are the player's draws):

| rule | nothing random | seed 1 | seed 2 | seed 3 |
|---|---|---|---|---|
| the player today (`a3_rules.py --rule today --check` gives the stored joins to 0.1 c) | 71 of 76 | 70 | 72 | 73 |
| 150 c both ways, eased 0.8 (R1) | 73 (G4 to A4 and F4 to G4 fall short at p) | | | |
| 300 c up, 150 c down, eased 0.8 (R2) | 76 | 74 | 74 | 76 |
| the same eased 0.7 (R3) | 76 | | | |
| the same eased 0.6 (R4) | 76 (A4 to G4 at p +27 c) | | | |
| R2 with the lips' draw kept 30 c inside the slot (R2b, question 4) | 76 | 76 | 74 | 74 |
| **the sizes centred, the same 30 c (R5)** | **76** | **76** | **76** | **76** |

All five joins of the handoff's table land with either set: E4 to G4 and F4 to G4 slurred at
mf at +3 and +4 c, E4 to G4 soft-tongued at p at +10, A4 to G4 soft-tongued at mp and mf at +7
and +4. With R5 the worst of the 304 takes is 15 c off (E4 to G4 slurred at p, seed 2).
Eased 0.6 the 76 land too, but G4 to G sharp 4 (not among the 76) goes a partial over at
250-300 c of reach at mf, so 0.8 is the one I can stand behind.

**Its cost is the join's depth** (the same takes, read as Lisboa read a legato transition, on
the sound power; medians of the joins between partials that land):

| | pp | p | mp | mf | all |
|---|---|---|---|---|---|
| today, slurs: energy index (dip dB) | 0.48 (-13.4) | 0.55 (-13.1) | 0.60 (-11.5) | 0.75 (-8.8) | 0.57, 98 ms |
| today, soft-tongued | 0.48 (-13.2) | 0.55 (-15.4) | 0.50 (-18.6) | 0.51 (-19.3) | 0.51, 107 ms |
| R2, slurs | 0.35 (-18.5) | 0.43 (-21.2) | 0.47 (-19.6) | 0.50 (-20.6) | 0.46, 99 ms |
| R2, soft-tongued | 0.32 (-18.8) | 0.43 (-22.1) | 0.49 (-20.4) | 0.51 (-19.9) | 0.46, 105 ms |
| R5, slurs | 0.37 (-16.5) | 0.43 (-18.7) | 0.49 (-19.0) | 0.52 (-16.3) | 0.46, 97 ms |
| R5, soft-tongued | 0.34 (-18.6) | 0.44 (-20.8) | 0.48 (-19.3) | 0.53 (-17.3) | 0.46, 96 ms |
| R4 (eased 0.6), slurs | 0.38 (-17.4) | 0.48 (-17.9) | 0.51 (-15.1) | 0.53 (-15.6) | 0.49, 99 ms |
| Lisboa's bass trombonists | | | | | slide legato 0.59, 98 ms; on the valve 0.66, 60 ms |

(`a3_rules.py`'s own summary lines also count the slur on one partial, A sharp 4 to
G sharp 4, whose join is the slide's: the rule's slurs 0.47 and 91 ms there.)

- From mp up the rule's soft-tongued joins are today's (0.48-0.53 against 0.50-0.51).
- **A slur at mf becomes as deep as a soft tongue** (0.75 to 0.50-0.52; the dip from 9 dB to
  16-21 dB), and every join at pp and p is deeper than today's (0.32-0.44 against 0.48-0.55).
- The joins' length is the measured one with any of them (96-107 ms; Lisboa's 98).
- So the rule buys the landings with the sound of the join. Whether a lip slur at mf may dip
  that far is the ear's. If it may not, the next thing to try is the ease by the dynamic: 0.8
  at pp and p, where the rows have the least room under them, and 0.6 with 200 c at mf, where
  every slur of the grids lands (E4 to G4 50-350 c, G4 to G sharp 4 0-200, the others 100-300).
  That one I did not run over the 76.

### 1. Yes, on both edges, once the slur is played so that its reach does not decide it

`a1_gesture.py --set ceil`: the window's own slur from below (the chart's neighbour a partial
under) with the rule's gesture (R2's 300 c), the arriving row raised -50 to +75 c **re the
placed row**. Beside it the stored window's slur (today's gesture), turned to the same zero:

| note, from | dyn | today's gesture lands | the rule's gesture lands |
|---|---|---|---|
| F4, from D4 | p | from -6 c up | -50..+75 (all) |
| | mf | (within the three bounds) | -50..+75 (all) |
| G4, from F4 | p | -25..0 | -50..+25; a partial over from +50 |
| | mf | 28 c **under** the placed row and lower | -50..+25; over from +50 |
| G sharp 4, from G4 | p | (within the three bounds) | -50..+75 (all) |
| | mf | **nowhere** from the placed row's -37 c up | -50..+25; over from +50 |
| A4, from G4 | p | from -22 c up | -25..+75; short at -50 |
| | mf | -53..+22 | -50..+75 (all) |

(The left column is `window_nl.json`'s `below_s`, its raises less the row's `place_c`; the
grids' steps are 12.5-25 c there and 25 c here.)

- With the rule's gesture the slur lands over 75 c or more of raise on all four notes, the
  placed rows inside it with 25 c or more to spare each side. What it then reads is the
  slot: at mf the reach hardly decides the landing (0-350 c all land on E4 to G4 and G4 to
  G sharp 4), so the confound is gone. **Read that way, put `below_s` in `WINDOW_BOUNDS`.**
  Its ceiling lies between +25 and +50 c over the placed rows of G4 (p and mf) and of
  G sharp 4 at mf. That is above G4's
  window at p (the three bounds end at +19 c) and takes 10-35 c off the open tops of G4 and
  G sharp 4 at mf (+47 and +62 c, the grid's end). Centred again (`window_place` takes the
  window's middle), G4's mf row would move about 5 c down and G sharp 4's about 12 c. With
  R5's 250 c the ceiling was not read; the throw's peak is 50 c lower, so I expect it higher.
- **With today's gesture the slur should bound the floor and not the ceiling.** Its floor is
  real and at p it is the tightest edge: F4 slurred from D4 lands only from 6 c under the placed
  row, where the three bounds give 56 c. That is the listening set's F4 at -260 c (question 4).
  Its ceiling is the reach's, as the handoff suspected.

### 2. By direction only, if the air does the work; by the pair of notes if it may not

- With the rule's ease one reach up and one down land every pair tried (R5: 250 c up; 175 c
  down at pp and p, 150 c from mp): partials 5-6, 6-7, 7-8, 8-7 and 7-6, in one position and
  with the slide moving either way, pp to mf, in four draws. The table keyed by partials is
  not needed for them.
- The scope is what was played: joins among D4 to A4 (partials 5 to 8), pp to mf. Not f and
  ff, and not the table's low pairs (B flat 2 to F3 and up), whose slots are wider; I would
  leave those on the practised table until they are played this way.
- If the ear rejects the deeper join, the reach has to be keyed **by the pair of notes** (G4 to
  A4 and G4 to G sharp 4 differ by 100 c on one pair of partials) and practised on a 25 c grid,
  keeping the middle of the run. At mf the run is under 100 c on three joins, so that leaves
  25-50 c either side and no room for the random part: I would expect it to miss in draws.

### 3. No dwell under the note, and an ease the softest breath does not bound

- **At mp and mf: the 20 ms under the note.** A soft-tongued note is a glide of kind "slur"
  to the player (`horn_player.glides`), so it gets the practised dip under the note (150-175 c)
  and `slur_under_hold_s` on top of its deep ease. The air comes back while the lips are still
  under G4 and the note starts on partial 6. With no dwell A4 to G4 lands at any dip from 0 to
  150 c (+3 c).
- **At p: the ease's bound.** `_owned` keeps the bottom of a soft tongue's dip at 0.8 of the
  note's softest breath, so at p the ease is about 0.5 and the old note never lets go: A4 to
  G4 stays on A4 at 0, 75 and 150 c under with no dwell (today's dwell is what brings it down at
  p). Eased 0.8 it lands at 150 c.
- With the rule (150 c under, no dwell, eased 0.8) A4 to G4 soft-tongued lands at +11, +11, +7
  and +4 c from pp to mf, and the plain slur at +12, +12, +7, +4. In one draw 150 c under does
  not bring A4 down at p and 200 c does (question 4), so R5 goes 175 c under at pp and p:
  +8, +10, +7, +4 and +10, +10, +8, +4, and +2 to +12 c in the three draws.
- The bound was there so that a soft note is not lost in its own dip. In the 76 joins with R5
  no note is lost at pp or p, with nothing random or in the three draws.

### 4. The lips' draw, sitting on a bound that is the tongued floor less 10 c

`a2_draws.py` replayed the seven stored joins that land with nothing random and miss in a draw,
with each random part alone, then every part but one, then with bounds:

| join (p) and seed | what restores it when taken out of the full draw | the lips' draw |
|---|---|---|
| F4 to G4 tongued, 1 | the lips, the level, the onsets, the attack, the gestures or the slide (any one) | -10 c |
| G4 to A4 tongued, 1 | the lips, or the gestures (the tongue's stop 28.2 for 30 ms) | -22 c |
| G4 to A4 tongued, 2 | the lips, or the gestures (27.7 ms) | -15 c |
| D4 to F4 slurred, 3 | **the lips only** (they alone take it out: -260 c) | -19.5 c |
| F4 to G4 slurred, 1 | any one part | -10 c |
| G4 to A4 soft-tongued, 1 | the lips, the level, the onsets or the breath | -22 c |
| G4 to A4 soft-tongued at pp, 2 | nothing (with nothing random it is -30.1 c: A4's pp row has 12.5 c under it) | -2.5 c |

- **The lips' draw is the one part that is in every miss**: taking it out restores six of six
  (the seventh is the pp row's own margin). Alone it takes out one. In the others it needs a
  second part, most often the tongue's stop 2 ms short or the level 0.7-0.9 dB down.
- **It sits on its bound, not on its size.** `horn_player.in_slot` lets the draw go to the
  note's floor less 10 c (`lip_draw_room_cents`). With the three random sizes halved the lips are
  in the same place on four of the six (G4 to A4: 291.5 c both ways) and only D4 to F4 comes back.
- **The floor it is bounded by is too generous, twice.** It was read with nothing else random,
  so the last 10 c have to carry the level's draw, the stop's draw and the half step of the
  ladder (6 c). And it was read without the slur, whose floor at p is the higher one (F4: 6 c
  under the row, not 56).
- **It buys nothing that can be heard.** At the top the pitch follows the lips by about
  0.08 c a cent (F4 at p from silence: -3 to +8 c over 125 c of raise). A draw of 10-22 c of
  tension is 1-2 c of pitch.

**The cheapest bound:** `lip_draw_room_cents` 10 -> 30 on the rows the window placed (F4 up).
On the seven: it restores five of the six (`room30`; 20 c restores four and leaves F4 to G4
slurred at -56 c). The sixth, D4 to F4 slurred, is F4's floor read without the slur: with the
rule's gesture the slur lands 50 c and more under the row, and with today's gesture `below_s`
has to bound the floor (question 1). The same value bounds the tongued onset's scoop and the
slur's dip (`_owned`), which is why I would keep it to the placed rows: below F4 it would take
the scoop off notes whose takes have been heard.

**The rule in draws** (`a3_rules.py --seeds 3`, `a4_left.py`):

- R2 with the 30 c bound (R2b) lands 76 / 76 / 74 / 74 of the 76, against today's
  71 / 70 / 72 / 73. The four it loses are two joins, each slurred and soft-tongued: F4 to
  G4 at mf in seed 2 (a partial over) and A4 to G4 at p in seed 3 (it stays on A4).
- `a4_left.py` played those four takes again with one thing changed (cents off the note):

| take | as R2b | up 200 / 250 c | down 200 / 250 c | no lips' draw | no level's draw | no slide's error | no onsets' draw | the bound 50 c | the bound 10 c (R2) |
|---|---|---|---|---|---|---|---|---|---|
| F4 to G4 slurred, mf, seed 2 | +194 | **+3 / +3** | | +6 | +4 | +192 | +3 | +5 | +3 |
| the same soft-tongued | +194 | **+3 / +3** | | +6 | +3 | +192 | +2 | +195 | +193 |
| A4 to G4 slurred, p, seed 3 | +200 | | **+11 / +9** | +203 | +201 | +26 | +18 | +195 | +16 |
| the same soft-tongued | +200 | | **+9 / +9** | +194 | +202 | +197 | +200 | +201 | +10 |

- **What is left is the rule's sizes at an edge, not a draw.** No random part is in all
  four, and no bound cures them (50 c leaves three, 10 c leaves one). A reach of 200 or 250 c up
  lands both takes at mf, and 200 or 250 c under lands both at p. 300 c is the top of F4 to
  G4's run at mf (question 1's ceiling), and 150 c the bottom of A4 to G4's at p (the one
  reach of 0, 75 and 150 c that landed).
- **With the sizes centred (R5) all 76 land in all four draws.**
- **The bound does its work on the tongued joins, which the gesture does not touch.** R2
  with the player's 10 c lands 76 / 74 / 74 / 76. Three of its four misses are tongued
  notes at p, F4 to G4 in seed 1 and G4 to A4 in seeds 1 and 2: the takes today's player loses
  (the table above). With 30 c every tongued join lands in every draw (R2b and R5). The
  fourth is F4 to G4 soft-tongued at mf in seed 2, the reach's edge again.
- So the two changes are separate and both are needed: the gesture for the slurred and
  soft-tongued joins, the bound for the tongued ones.

## The order I would work in

1. **Gap B's rows** (the fit only; about 400 takes, under 20 min): the doubling test in the
   path's fit, the five breaths for D5, E5 and F5, then `window` and `path --nl --window` on
   them. It stands on its own and removes four rows the player cannot use today.
2. **The join's gesture, by ear, before anything is fitted to it.** A listening set of the
   handoff's own joins at p and mf with today's gesture, the rule (R5) eased 0.8 and the
   same eased 0.6, at one loudness. The question for the ear is one: may a lip slur at mf dip as
   far as a soft tongue?
3. **If it may:** the rule in the player for the joins among D4 to A4, `below_s` read
   with it into `WINDOW_BOUNDS` (two rows move, 5 and 12 c), then `lip_draw_room_cents` 30 on
   the placed rows, then the 76 joins with draws.
4. **If it may not:** `below_s` bounding the window's floor only (F4 at p moves up), the reach
   keyed by the pair of notes on a 25 c grid, the same bound on the lips' draw, and the two
   slurs to G4 at mf accepted as fragile.
5. **The user's call, last:** one refit with the cup at 8-9 cm³ on today's bore (about 4 h).
   Gaps A and B would be read again on it, so not before they are settled.

Not proposed: the 88H as the bore; any change to the lips, the engine or the wall loss; a
gesture fitted to one join.

## What was run

All with `OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe docs/fable/trombone_gaps/<script>`;
each writes the JSON of its name beside it (`common.py` holds the helpers), and the logs kept
there are the runs behind the tables. A join's take is two notes of 0.6 s on the steepened
bore through the Rust loop; 3 to 6 workers beside another session's batch.

| script | what | cost |
|---|---|---|
| `c1_where.py` | our 88H against Braden's two models and his measurement; one widening scanned along the bore | seconds (transfer matrices, the cached bell) |
| `c2_bores.py` | today's bore with the bowl mouthpiece at 8-12 cm³, the 88H with a wider bow, against the measured resonances and peak heights | seconds |
| `c3_length.py` | 2, 4 and 8 cm of neckpipe added to the 88H | seconds |
| `b1_start.py` | the four rows and two controls from silence, each start variant | 96 takes |
| `b2_map.py` (`--breaths`, `--raises` add cells), `b2_bands.py` | D5, E5, F5 over breath and lips; the band per breath | 243 takes |
| `b3_window.py` (`--only D5c,D5d`) | eight candidate rows through the window's four joins at seven raises | 196 takes |
| `b4_heard.py` | the four stored rows and two controls, the lines in the cup and in the radiated sound | 6 takes |
| `a1_gesture.py --set up1 / up2 / down1 / leg_up / leg_down / ceil` | a join's reach, dwell and ease written by hand; the window's slur with the rule's gesture | 438 takes (192, 48, 80, 48, 24, 46) |
| `a2_draws.py` (`--without`, `--variants`) | seven joins that miss in a draw: each random part alone, all but one, four bounds | 77 + 56 + 28 takes |
| `a3_rules.py --check` | ten stored joins replayed (the same to 0.1 c) | 10 takes |
| `a3_rules.py --rule today / R1 / R2 / R3 / R4 --seeds 0` | a rule from `a3_rules_more.json` over the 76 joins, with Lisboa's measure of each | 76 takes each |
| `a3_rules.py --rule R2b / R5 --seeds 3`, `--rule R2 --seeds 3` | the rule in the player's draws, with and without the 30 c bound | 304 + 304 + 228 takes |
| `a4_left.py` | the four takes R2b loses, one size or one random part changed | 44 takes |

Limits:

- One draw a take. The handoff's own count says a plain take is one draw too: the same code
  gives 71 of 76 here and in the stored table, but a join that lands by 5 c is not a margin.
- Gap A was played on joins among D4 to A4 (partials 5 to 8) from pp to mf. Nothing at f or
  ff, nothing below D4, every note 0.6 s long.
- Every size of the rule (250 c, 175 and 150 c, no dwell, 0.8) and the bound (30 c) is
  design: found by playing here, and R5's reaches were centred on the same 76 joins they are
  then counted on. No measurement of a trombonist's lips or air through a slur was found.
- The join's depth was read on the sound power as one signal, as `trombone_play.joins` reads
  it; Lisboa's players are bass trombonists, so 0.59 is a guide and not a target to the
  second decimal.
- Gap B's band was mapped from silence. A swell through it was not played.
- Gap C's checks are linear (the input impedance). The cup at 8-9 cm³ was not played.
- A first run of `c3_length.py` asked the lab for the lengthened bore's bell and so started a
  new boundary-element solve, against the handoff's rule. It was stopped after about ten
  minutes; no solution was written to the cache. The script now cuts the changed bore at the
  88H's own cached bell.

## Sources

- Braden, "Bore optimisation and impedance modelling of brass musical instruments", PhD thesis,
  Edinburgh 2006 (`cache/brass/sources/trombone/`, `data/datasheets/braden_2006_trombones.json`):
  Table 5.1 (the 88H's drawing), Fig. 8.3 and 8.4 (peak heights and the equivalent fundamental
  pitch, measured and modelled), section 8.3 (the quoted discrepancy), 9.3 (the closing
  quote), read here in the text file.
- Smyth & Scott, EURASIP J. Adv. Signal Process. 2011, as tabulated by Willemsen, Bilbao,
  Ducceschi & Serafin, DAFx 2021, Table 1 (the crook's 7.4 mm over 17.7 cm), as cited in
  TROMBONE_PLAN.md "Sources"; not re-read.
- Lisboa, Loureiro et al., "The effect of the valve on the quality of note transition in
  legato", SMC 2023 (bass trombonists: slide transitions 98 ms, energy index 0.59; on the valve
  60 ms, 0.66), as cited in TROMBONE_PLAN.md and measured by `trombone_play.joins`; not re-read.
- TU Berlin anechoic microphone array database, tenor trombone
  (`reports/brass/trombone/tuberlin.json`): the rows' targets and his pp.
- The handoff's own data: `reports/brass/trombone/dynamics/window_nl.json`,
  `path_nl_floor.json`, `summary_nl.json`, the stored joins behind its tables.
- The first answer, `docs/fable/TROMBONE_ENDS_FABLE.md`: the provisional bowl mouthpiece
  (`trombone.bowl_mm`) used in `c2_bores.py`.
- Not found: a measurement of a trombonist's lips or mouth pressure through a lip slur, or of
  a tenor's soft D5 to F5 with or without a subharmonic. Nothing was fetched from the web for
  this answer.
