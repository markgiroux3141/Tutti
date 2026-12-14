# The loud trumpet's tone against real players' (2026-12-13)

The record is docs/brass/TRUMPET_PLAN.md "The loud tone". This folder is
`scripts/brass/trumpet_loud.py`'s output. The user: the soft dynamic "sounds more realistic and
fuller than the loud dynamic which sounds a bit thinner and more synthesized".

**Adopted (the user, 2026-12-13): "45 degrees sounds much better for all dynamics, let's adopt
it."** The trumpet is now heard 45 degrees off the bell's axis at 5 ft (`trumpet_lab.RAD`,
`radiation.POINTS["off_45"]`). The fits and the levels stay on the axis, where their sources
measured (`trumpet_lab.RAD_AXIS`, the fit scripts' `FT_POINT`); the horn, the lips and the
player run sample for sample as before. The ff's balance over the register is **not
adopted** (the user, 2026-12-13: "I can't tell much difference between the balanced fanfare and the regular one").

## What was found

Ours was heard exactly on the bell's axis (5 ft, anechoic), the one place where a trumpet's top
is strongest. Against Iowa's ff and the Philharmonia trumpeter's fortissimo, on the notes from
B♭4 up, ours there has 14 dB more at 4-8 kHz and 20 dB more at 8-16 kHz, and 9 dB more between
the harmonics. The bell's own pattern (the BEM solution the model already radiates through,
checked against BYU's measured trumpet to 2.1 kHz) falls off the axis by:

| off the axis | 1-2 kHz | 2-4 kHz | 4-8 kHz | 8-16 kHz |
|---|---|---|---|---|
| 30 deg | -1.2 dB | -3.6 | -8.7 | -9.5 |
| 40 deg | -2.1 | -6.1 | -12.3 | -15.0 |
| **45 deg (adopted)** | -2.6 | -7.4 | -14.1 | -17.5 |
| 50 deg | -3.2 | -8.8 | -15.9 | -19.6 |
| all round (a room's reverberant field) | -5.1 | -10.1 | -14.2 | -14.5 |

Heard 40-50 deg off the axis, the top notes sit on both recordings at ff, f and mf (the miss
over the four bands 1.5-3 dB; on the axis 8-11 dB). The low notes are another matter: they are
a little dark at ff already on the axis, and the recorded player's ff rises 4.7 dB an octave
up the range where ours (fitted to one very loud measured player, GC of Fletcher &
Tarnopolsky) rises 8.

Ours against the recordings, on the axis and at the adopted point (rms miss of the 1-2, 2-4,
4-8 and 8-16 kHz shares, medians over the notes; E3-F4 / B♭4-B♭5):

| ours against | on the axis (before) | 45 deg (adopted) | 45 deg, the ff balanced |
|---|---|---|---|
| Iowa ff | 5.0 / 10.8 dB | 8.1 / 3.0 | 5.3 / 1.8 |
| Philharmonia fortissimo | 7.1 / 9.9 | 16.3 / 1.9 | 14.9 / 2.9 |
| Philharmonia forte | 3.7 / 8.2 | 8.8 / 2.4 | 7.3 / 5.4 |
| Philharmonia mf (ours mf) | 7.6 / 9.6 | 10.7 / 2.6 | the same (nothing changes under ff) |
| Philharmonia pp (ours pp) | 11.8 / 17.0 | 5.5 / 7.0 | the same |

The top notes land on every recording. The low notes at f and ff are now further from them:
at ff 8 / 11 / 7 dB short of Iowa's at 2-4 / 4-8 / 8-16 kHz, and the Philharmonia trumpeter's
low fortissimo is brassier than anything ours does inside the loud bound. The axis had hidden
that behind the top's excess; it is open below.

## Listen

The comparison the user heard (`listen/`, -20 LUFS) was one performance per excerpt
(`la_rejouissance`, `ave_maria_climax`, `fanfare_ff`, `ave_maria_opening`; the player's drift
at 1) from five points: the axis, 30 deg, 45 deg, all round, a seat in a room; and the three
loud ones again with the ff balanced. 45 deg was chosen and is what every trumpet render now
is; the balance made no audible difference. The folder is empty since: the other points' and
the balanced takes went with their verdicts, and the 45 deg takes when the drift's degree
was set at half (they played at 1). The trumpet as it is now: reports/brass/trumpet/classics/.
`trumpet_loud.py listen [--balance]` makes the comparison again.

## Open

- The low notes' loud brassiness: at 45 deg E3-F4 at ff are 8-25 dB short of the recorded
  players' upper bands. The balanced ff (the low notes up to 3 dB up, the top up to 3 dB
  down) was not told apart by ear, so the level is not the lever: the source is.
- From D5 up at ff a weak second oscillation rides the note (lines 0.65 of the way between
  the harmonics, there with every random part off; the nonlinear bore raises them): between
  the harmonics ours is -25 to -17 dB re the whole on the axis against the players' -35.
  Off the axis most of it goes with the top (what lies between the harmonics on B♭4-B♭5 is
  +1 to +6 dB over the players' at 45 deg, +6 to +11 on the axis). No lip tension within
  60 c clears it on D5 and F5.
- The low notes have too much fundamental at every dynamic (E3 at ff: -12 dB re the whole
  against the players' -17 to -30), the old "h1 excess".
- The Philharmonia trumpeter uses a vibrato on loud top notes (the pitch moves 8-14 c sd on
  D5-B♭5 at fortissimo); ours plays it only where marked.

Re-run: `uv run python scripts/brass/trumpet_loud.py refs ours table angles where listen`,
then `angles where listen --balance`.
