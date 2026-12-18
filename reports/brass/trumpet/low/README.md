# The trumpet's low notes: their loud tone and their fundamental (2026-12-18)

The record is docs/brass/TRUMPET_PLAN.md "The low notes' source". This folder is
`scripts/brass/trumpet_low.py`'s output. It takes up gaps 1 and 3 of the plan's "Status": E3-F4
at f and ff are short of the recorded players' 2-16 kHz, and their fundamental is too strong at
every dynamic.

**Heard (2026-12-18): "wide_light sounds better". The low register is refitted on it, by the
note ("Adopted: the refit", below). The throat's loss is not done (it would not help). The
phrase set `join/listen/` was heard and the refit adopted ("let's adopt wide").** Both
listening sets are kept.

## What was found

1. **It is one fault, and it is in the mouthpiece.** On E3-F4 the pressure in our mouthpiece is
   a flat top at the blowing pressure with a broad trough (a quarter of the cycle), so its
   harmonics fall fast: at mf and ff the 3rd is 8-18 dB under the fundamental, the 5th and up
   24 dB and more. The bell's transfer is as it should be (it rises about 20 dB from the
   fundamental to the 6th harmonic). The lips shut 7-9 % of the cycle, as measured players' do, so the closed share
   is not the lever. At the listening point the fundamental is 11-26 dB over Iowa's
   trumpeter's and 1-19 dB over the Philharmonia's (re the whole note), and at ff the 2-8 kHz
   bands are 2-22 dB short of both.
2. **The lever is the lips' mass and width** (a pilot of 27 trial lips on E3, B flat 3 and F4
   at mf and ff, each retuned: `lips_pilot1.json`). Half the mass, the opening as wide as the
   cup's rim (16.5 mm for 10), a sharper opening law and a softer contact enrich the note;
   the lips' damping, the swing's length and the lever do little. The softer contact (the
   tuba's) keeps the lips shut 13-21 % of the cycle, twice what is measured: set aside.
3. **At the same loudness and pitch** (`level_eq1.json`, `level_eq3.json`: the breath lowered
   until the level at the listening point is today's), re today's lip, dB:

   | | the fundamental's share | 2-4 kHz | 4-8 kHz | the breath |
   |---|---|---|---|---|
   | half the mass, mf (E3 G3 B flat 3 D4 F4) | -3.6 -3.6 -2.7 -2.1 -2.5 | +4 +4 +12 +5 +7 | +1 +3 +18 +11 +18 | x 0.58-0.70 |
   | half the mass, ff | -3.2 -3.0 -2.8 -1.8 -2.4 | +13 +9 +7 +2 +3 | +5 +2 +8 +5 +9 | x 0.63-0.76 |
   | **wide and half the mass, mf** | -5.0 -4.3 -3.9 -3.1 -3.1 | +8 +9 +15 +6 +7 | +4 +6 +17 +13 +21 | x 0.48-0.61 |
   | **wide and half the mass, ff** | -5.4 -4.4 -3.8 -3.5 -3.2 | +17 +12 +7 +3 +3 | +15 +10 +9 +11 +10 | x 0.51-0.67 |
   | what the players ask at ff (today's lip less Iowa's / the Philharmonia's) | 11-19 / 5-10 less | 1-17 / 3-19 more | 3-14 / 5-18 more | |

   The wide, light lip gives the low notes most of the loud top the recordings ask for, and a
   quarter to a half of the fundamental's excess.
4. **Its cost: the breath.** It plays today's loudness at half to two thirds of today's
   blowing pressure, and today's pressures are the measured trumpeter's (Fletcher &
   Tarnopolsky's GC on F3: 1.6 kPa at his softest, 4.4 kPa at his ff; ours on E3 1.2 and 4.7).
   Today's lip has the opposite fault: it passes 1.0 l/s on E3 at ff where a trumpeter's air
   is 0.1-0.6.
5. **With the mouthpiece throat's loss** (real and missing from the model: TRUMPET_PLAN.md "The
   two ends' physics"; K 0.66, `level_eq2.json`) the wide, light lip needs 0.74 / 0.83 / 0.93 of
   today's pressure at ff on E3 / B flat 3 / F4, passes 0.7-1.0 l/s, and keeps its tone
   (2-4 kHz +17 / +7 / +3 dB, 4-8 kHz +14 / +7 / +8). At mf the throat's loss does nothing
   (the flow is small), so the mf breath stays at 0.5-0.65 of today's: under the measured
   trumpeter's softest pressure, where the model already speaks too easily (gap 8).

## For the ear: `listen/`

E3, G3, B flat 3, D4, F4 held in turn, at mf and at ff, each file at -20 LUFS.
`held_<dynamic>_<lip>.wav` is dry, `..._plate.wav` has the plate. Every note of the trial lips
is within 1.2 c and 0.6 dB of today's (`listen.json`), so only the tone differs.

| lip | what it is |
|---|---|
| `today` | the trumpet as it is |
| `light` | the lips' mass halved |
| `wide_light` | the mass halved and the opening as wide as the cup's rim (the horn's low register's lesson) |

Each note's brightness (the spectrum's centroid, Hz; E3 G3 B flat 3 D4 F4):

| | mf | ff |
|---|---|---|
| `today` | 396 425 572 683 731 | 697 771 902 1118 1022 |
| `light` | 544 601 755 905 912 | 956 943 1107 1287 1195 |
| `wide_light` | 605 688 836 993 1000 | 1046 1054 1206 1387 1284 |
| Iowa's trumpeter | 1391 1368 1361 1393 1389 | 1384 1435 1395 1464 1470 |
| the Philharmonia's (forte, fortissimo) | 1039 1094 987 1416 1574 | 1106 1212 1112 1454 1846 |

The question: does `light` or `wide_light` sound more like a trumpet's low register than
`today`, at ff and at mf? Held notes only (plain starts, no player): a trial lip has no fitted
tensions yet, so it cannot play a phrase.

## If one is chosen (written before the choice)

The low register is fitted again on that lip, by the note as the horn's low register was
(`horn_lab.embouchure_of`: the lip's width and mass by the note, moved inside a line by the
Rust loop's embouchure input; the join to today's lip above F4 in a few steps): the tension
table, the breath's map and the lips' path for E3 to about A4, then the player's tables. The
notes above are untouched. Whether the throat's loss goes in with it (an engine option in
Python and Rust, and the whole range's breath map fitted again) is a separate call.

## Adopted: the refit (2026-12-18)

The record is docs/brass/TRUMPET_PLAN.md "The low register's embouchure". The lips go by the
note (`trumpet_lab.embouchure_of`): up to F4 the wide, light lips, from B flat 4 the lip's own,
F sharp 4 to A4 in steps. The tension table, the level and map, and the lips' path were fitted
again for concert E3 to A4. The fit before is kept as `*_narrow.json`, and `--fit narrow`
plays it.

**Against the players** (`now_wide.json` against `now.json`; E3, G3, B flat 3, D4, F4 through
the player at the listening point; ours less Iowa's and the Philharmonia's, the mean, dB):

| | the fundamental | 1-2 kHz | 2-4 kHz | 4-8 kHz | 8-16 kHz |
|---|---|---|---|---|---|
| pp, before / now | +13.1 / +10.7 | -12.8 / -6.5 | -9.3 / -1.2 | -2.5 / +4.8 | +3.3 / +10.2 |
| mf | +22.0 / +18.8 | -10.9 / -7.7 | -19.1 / -12.5 | -21.6 / -11.1 | -1.6 / +8.6 |
| f | +10.9 / +7.4 | -4.3 / -1.3 | -17.0 / -9.3 | -20.4 / -13.4 | -17.6 / -9.3 |
| ff | +12.6 / +9.2 | -1.9 / -0.7 | -9.9 / -3.3 | -14.2 / -7.5 | -9.0 / -6.7 |

Every note holds pp to ff within 0.5 dB of GC's level, and none is off pitch. The player's
pitch draws spread the low notes 13 c rms at mf (before 9; URMP's trumpeters 10-12) until
each note on the light lips took `trumpet_lab.draw_x` of them (the one-width fit's slope over
today's): 9.1 c since.

## For the ear: `join/listen/`

Invented phrases across the join, `<phrase>_narrow.wav` (the fit before) against
`<phrase>_wide.wav` (the refit). Each is at -20 LUFS, dry, with `_plate` beside it.

| phrase | what it is |
|---|---|
| `arpeggio_mf` | F3 to D5, slurred up and tongued down, at mf |
| `call_ff` | a fanfare on B flat 3, F4, D4, B flat 4 at ff, the first note accented |
| `melody_p` | a lyrical line, E3 to D4, at p (soft-tongued) |
| `join_scale_mp` | F4 to C5 slurred up, tongued down, at mp |
| `swell_pp_ff` | B flat 3 and F3 swelling from pp to ff and back |

The screen (`phrases.json`): the fit before loses the arpeggio's last F3; the refit plays every
note on pitch. Both flag F sharp 4 and B4 in the scale; the refit's B flat 4 in the arpeggio
wavers as it arrives. To listen for: the low notes' brightness, the join at F4 to B flat 4, and
the soft notes' hiss above 8 kHz (9-10 dB over the players at pp and mf).

## Files

- `now.json`: today's low notes through the player, harmonic by harmonic, at the listening
  point and in the cup.
- `lips_pilot1.json`: the 27 trial lips at today's breath over a ladder of tensions.
- `level_eq1.json`: ten of them over breath x tension (the tone at today's level).
- `level_eq2.json`: with the mouthpiece throat's loss (K 0.3, 0.66, 1.0).
- `level_eq3.json`, `listen.json`: the listening set's five notes and where each was played.
- `now_wide.json`: the refit's low notes, as `now.json`.
- `phrases.json`: the phrase set's notes, on pitch and steady, for each fit.
