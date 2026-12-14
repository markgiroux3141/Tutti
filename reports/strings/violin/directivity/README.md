# The violin heard from every side (DM0-DM2)

docs/strings/VIOLIN_DIRECTIVITY_PLAN.md, built 2026-12-14 in the worktree `Tutti-directivity`
(branch `directivity`, on main since 2026-12-14). Nothing is a default and no existing render changes: the reference
direction is today's sound to round-off (2.5e-15 of the peak on the listening take).

## What was built

- `tutti/strings/violin/directivity.py` (a new file: no hashed cache moves): each body mode's
  lean (`leans`), the closed-form pressure toward any direction (`radiativity`), the four channels
  W, X, Y, Z from a take's bridge force through the engine's own body step (`channels`; ~4 s for
  15 s of sound), `toward` / `walk`, and the player's hold (`hold`, TU Berlin's).
- `config/strings/violin/directivity.json`: the fitted law (DM1).
- `scripts/strings/digitize_weinreich_1997.py` -> `data/datasheets/weinreich_1997_fig4.csv` (his
  four violins' neck / top ratio, from the scan's pixels; `..._trace.png` shows the trace over the
  scan); `data/datasheets/bissinger_2008_fig7.csv` (D per band, by eye from the scan's pixels).
- `scripts/strings/violin_directivity.py` (`screen`, `fit`, `save`), `violin_directivity_listen.py`
  (DM2), `tests/strings/test_violin_directivity.py` (7 tests).

## Two changes to the plan's design (both found by the screen)

1. **A lean scales with the mode's mass, as its area does.** The plan sized the random lean by
   the rms area of the modes around it. A mode's area is its shape's integral times
   sqrt(m / M) (`body.with_areas`: light at the bridge = strongly driven, its plates move less
   per bridge displacement), and so is its lean. Without it the light, loud modes got leans far
   larger than their areas: the neck came out 18 dB over the top.
2. **The random lean's top part is drawn given the area.** Toward u0 the area A is pinned
   (today's sound). Drawn independently of A, the random part had no variance toward u0 and four
   times its variance toward the back: the back came out louder than the top (D 0.8-1.0, against
   Bissinger's 1.3-1.6; the pattern anti-correlated with TU Berlin's, r down to -0.33). The fix is
   the joint normal law conditioned on the sum: the lean's u0 part takes the share rho^2 of A plus
   a noise of variance sigma^2 (1 - rho^2). u0 is still exactly today's sound; on average every
   direction is equal. It needs rho <= 1: the lean's u0 part can't carry more than the level
   recorded there.

## The fit (DM1)

rho_inf, f_t and the onset on a grid (`fit.json`), beta per band fitted to Bissinger's average D
for each, then on 33 units and smoothed from 875 Hz up. **Result: rho_inf 0.6, f_t 800 Hz, onset
n = 3** (design: fitted). The onset is steeper than a small source's law (n = 1): Weinreich's
violins stay all-round to ~800 Hz and then swing fully within an octave; with n = 1 the 300-600
Hz band swings 6-16 dB against his 3.6.

| check (`screen_fitted.json`, units 53 and 1-8) | real | model |
| --- | --- | --- |
| Weinreich neck / top, spread p10-p90, 300-600 Hz | 3.6 dB (4 violins 3.2-4.5) | 3.5 (median of 9) |
| 600-1000 Hz | 15.6 (8.7-19.7) | 15.6 |
| 1-2 kHz | 21.3 (15.1-26.5) | 17.5 |
| 2-4 kHz | 20.9 (18.1-23.8) | 18.6 |
| 4-5 kHz | 14.6 (13.2-25.7) | 15.2 |
| swings: crossings of the median per octave, 0.6-4 kHz | 11-16 | 8-14 |
| Bissinger D, 625 Hz-2.4 kHz | 1.19-1.41 | 1.15-1.45 |
| D, 2.6-3.6 kHz | 1.47-1.61 | 1.19-1.38 (short) |
| D, 400 Hz | 0.98 | 1.13 |
| TU Berlin's played violin: pattern correlation, 1.2-4 kHz | - | +0.14 to +0.36 |
| TU Berlin's D, 2-4 kHz (a player behind the back) | 1.6-2.0 | 1.26-1.37 |
| TU Berlin's D, 5-12 kHz (beta held above 4 kHz here) | 1.3-2.7 | inside |

Known gaps, reported and not tuned away:
- **Fewer swings than a real violin** (crossings ~25 % fewer): the fitted body's modes above
  1.6 kHz are 70-140 Hz apart where a violin's are ~44 Hz (Weinreich): the vector fit lumps
  neighbours.
- **D short at 3-4 kHz:** the random leans add the same power to both half-spheres; beta at its
  cap (1, a cardioid) can't lift D past ~1.4 there. Inside Bissinger's single violins (1.24-2.18).
- **Averaging four violins** smooths ours more than his (1-2 kHz spread 6.7 against his 15.0;
  his Fig. 6): our units share the Stoppani's modes, only the leans and the tail differ.
- **Weinreich's median neck / top at 2-4 kHz is +0.2 dB, ours -3.9** (the shared lean); TU
  Berlin's played violin has -2.6 to -6.3 per partial: the sources disagree.
- **First order only:** the pattern changes smoothly with angle. Real directivity above ~2 kHz
  changes over finer angles (second order is the plan's next step if this sounds too smooth).
- **No player:** the player's body shadows the back and the right; TU Berlin's data include it,
  ours doesn't.

## The listening set (DM2): `listen/`

One take (seed 7): a slow scale A4-E6 up the A and E strings with vibrato, then a held D5 (2.4 s)
and a held A5 (3 s); direct sound only, 1 m, each file at -20 LUFS. The player holds the violin as
TU Berlin's violinist did (the top facing up and toward the front right, the scroll forward left).

| file | where the listener is | level re top (before matching) | octave bands re top, 1 / 2 / 4 / 8 kHz |
| --- | --- | --- | --- |
| `01_top_today` | out of the top plate: **today's sound** | 0 | 0 / 0 / 0 / 0 |
| `02_audience_front` | straight ahead of the player | +0.5 dB | +0.6 / +1.7 / -1.2 / -5.6 |
| `03_audience_left45` | 45 deg to the player's left (the scroll's side) | -0.6 | -1.0 / +0.1 / -3.3 / -5.9 |
| `04_audience_right45` | 45 deg to the player's right | 0.0 | -0.2 / +0.3 / -1.8 / -4.2 |
| `05_neck` | along the neck past the scroll | -0.9 | -1.5 / -0.6 / -4.0 / -5.7 |
| `06_player_right` | 90 deg to the player's right | -1.4 | -4.0 / -3.5 / -4.5 / -3.1 |
| `07_back` | out of the violin's back (no player in the way) | -2.1 | -0.9 / -7.6 / -4.2 / -9.3 |
| `08_walk_around` | once round the player, from the front to the left, ~16 s | -1.5 | - |
| `09_pair_directional` | a spaced pair, 2 m ahead, 1.2 m apart (stereo) | - | - |
| `10_pair_allround` | the same pair, the violin all-round (today's: both channels equal) | - | - |

Below ~1 kHz every direction is within ~1 dB of the top (all-round, as measured). Off the top the
sound is darker above 2-4 kHz, like the trumpet's 45 degrees but milder and different note to
note: from the front to 45 deg left the 2-5 kHz band changes by -0.9 to +7.5 dB from note to note
(`listen/bands.json`); between the pair's two microphones by -3.0 to +1.6 dB (their
correlation 0.984; the all-round pair's is 1). The held notes' level wobble from vibrato:
D5 2.9-3.4 dB, A5 5.7-7.5 dB, depending on direction.

**The question for the ear:** does it sound like the same violin heard from another side, or like
an effect? And the pair: does the directional one sound less like a loudspeaker than the
all-round one?

## DM3: every take keeps its directions

`violin_meditation.play` (the take writer of the repertoire scripts and `violin_ensemble.py take`)
saves beside `radiated` the bridge forces the take is made of, in `<take>_signals.npz`
(`directivity.take_arrays`): the take's base, and each render spliced over it (a mute put on in a
rest, col legno tratto's passages) with its splice weight and the mute on the body; and the body it
played on (the measured violin, the unit). `radiated` is unchanged: no existing render moves.
`directivity.load_take` / `take_channels` remake the four channels per layer, splice them as the
sound was spliced, and check the reference direction against the saved sound (the Air's take
below: 8.3e-8 of its peak, the float32 storage). `scripts/strings/violin_directivity_take.py`
renders any take `toward` a direction (the room's, the player's hold), on a `walk` round the player,
or into the spaced `pair`, each at -20 LUFS beside the take's own sound (`<take>_top`), in the
take's folder's `directions/`. A test (`test_a_saved_take_replays_its_layers`) splices an open and a
muted layer and refuses a wrong body.

Not yet: struck and snapped notes (the body's vertical drive isn't saved: refused), the other
instruments' takes (saved, `unit` -1: DM6), takes written elsewhere (the composer app's takes are
Rust's: the Rust port's four output rows), and takes rendered before this (render them again).
`violin_ensemble.py take` has `--unit` (the player's own violin), `--bars` and `--tag` for this.

## DM4: four violins, each its own (`section/`)

`scripts/strings/violin_directivity_section.py`: the Air's violin I, its first phrase (bars 1-6,
~37 s), four players on the section's shared clock (`violin_ensemble.py`, seeds 1000-1003), each
on their own violin: units 53 (the Stoppani's own draw) and 1, 2, 3 (the radiation fit's own
units), each with its unit's leans. Free field, no room. Two desks 1.1 m apart, partners 0.8 m
apart (provisional), each player holding the violin as TU Berlin's violinist, turned by their own
yaw and roll (sd 8 deg, provisional; drawn: yaw -6.9 to -0.3 deg, roll 0.7 to 2.8 deg and player
1's 10.5), a spaced pair of omnis 3 m in front of the first desk, 1.2 m apart; each path its delay and
1 / r. The takes: 93-96 % of notes in Helmholtz motion, 82-93 % settled within 90 ms.

| file | what |
| --- | --- |
| `01_section_directional` | the four, each heard from its own side at each microphone |
| `02_section_allround` | the same four takes, every direction its reference sound, the same paths |

Both at -20 LUFS. Before matching the directional mix is 0.4 LU quieter. Its spectrum against the
all-round one (left / right): 250 Hz 0.0 / -0.1 dB, 500 Hz -0.4 / -0.2, 1 kHz -1.3 / -1.1, 2 kHz
-0.9 / -0.6, 4 kHz -1.7 / -1.0, 8 kHz -5.5 / -4.7: the front of a violin is darker than its top, as
in DM2. **The spread between the microphones hardly changes**: the L/R coherence per octave
0.68 / 0.29 / 0.76 / 0.53 / 0.31 / 0.41 (250 Hz-8 kHz) directional against 0.69 / 0.33 / 0.69 /
0.56 / 0.31 / 0.48 all-round: four players at different distances already make a spaced pair's
channels unlike. What the directions add here is each violin's own level and colour toward the
pair (re its own reference sound: +0.5 dB for player 0 to -3.2 dB for player 2, `summary.json`
`players`). The four
violins differ before any direction too (each unit's reference sound re unit 53, octave bands:
up to +3.6 dB at 500 Hz-2 kHz, -3.7 dB at 250 Hz, -4.5 dB at 8 kHz).

**The question for the ear:** does the directional section sound less like four loudspeakers than
the all-round one, and is the darker front right? If the difference is too subtle to prefer, the
room (DM5) is where the directions should matter most: its reflections leave each violin in other
directions.

Reproduce: `... violin_directivity_section.py render --jobs 2` (four takes, ~3 min each on one
core), then `... mix` (~1 min).

Reproduce: `PYTHONPATH=. uv run python scripts/strings/violin_directivity.py fit`, `... save
"<note>"`, `... screen`, then `OPENBLAS_NUM_THREADS=1 PYTHONPATH=. uv run python
scripts/strings/violin_directivity_listen.py` (the take's bridge force is cached in
`cache/strings/violin/directivity/`; ~1 min with it, the take itself ~1 min more).
