# The noise between the trumpet's harmonics (2026-12-17)

The record is docs/brass/TRUMPET_PLAN.md "The noise between the harmonics". This folder is
`scripts/brass/trumpet_second.py`'s output. It started from gap 2 of the plan's "Status", the
"second oscillation on the loud top notes", a candidate for what the user hears as
"synthesized" in the loud dynamic.

**Adopted by ear (the user, 2026-12-17, on `listen/`: "after breath sounds better, let's adopt it").** `_after_breath` is the
trumpet since: `trumpet_lab.LIP` has the contact timed and `trumpet_player.Habits` the fitted
breath noise. The files in `listen/` are heard: kept. The horn, the trombone and the tuba play
the lip and the breath noise as they were (`trumpet_lab.LIP_WIDE`, `horn_player.Habits`).

## What was found

It was not a second oscillation. Every trumpet note sat on a broadband noise floor, with
nothing random in the player, and the loud top notes had the most of it. The cause was
numerical: the lips touch and part between two samples, and what changes at that moment (the
contact's spring and damping, the closed channel's force) was switched at the next whole
sample. That is up to a sample late, differently in every cycle, so the lips got a small
pseudo-random kick twice a cycle. A top note's cycle has the fewest samples (103 on B♭5) and
a loud note has the largest pressure at closure, so the kick was largest there.

The fix (`lips.Lip.contact_timed`, Python and Rust; 1 on the trumpet's lip, 0 elsewhere): each
of those terms
acts for the share of the step the lips touch.

What lies between the harmonics, re the whole note, at the listening point (dB; held notes
through the player, nothing random but its breath noise; `trumpet_loud.py`'s measure, the
players from its `refs.json`):

| at ff | before | the contact timed | Iowa's ff | the Philharmonia's fortissimo |
|---|---|---|---|---|
| B♭4 | -36.0 | -45.5 | -35.2 | -34.5 |
| D5 | -32.1 | -46.6 | -35.2 | -30.4 |
| F5 | -28.8 | -46.6 | -37.5 | -34.0 |
| B♭5 | -25.7 | -45.9 | -37.6 | -36.2 |

On the bell's axis the same four notes go from -31.5 / -27.2 / -23.2 / -20.0 to -42.3 / -42.7
/ -42.1 / -40.9 dB. The harmonics themselves do not move (the 4-8 kHz band on F5: -18.4 dB re
the whole before, -18.3 after).

Nothing needs fitting again. Every note held from pp to ff on today's fits (`range.json`): the
level within 0.1-0.3 dB of GC's (worst +0.5), the pitch 0.6-1.8 c rms (worst +6.4, as before),
the same two notes unsteady (A5 at pp, A3 at ff).

**The breath's noise.** With the numerical noise gone, a held note is 8-11 dB cleaner than a
real player's at ff, and 3-7 dB cleaner at pp and mf. A real trumpet has the air's turbulence
there. The player has always had a breath noise, but its size was the clarinet's (0.3 % of the
mouth pressure) and it was buried. Sized to the two players (`breath.json`): 0.6 % from pp to
mf, growing in proportion to the breath past 1.5 x 7 Pa/Hz x f (1.1-1.6 % at ff). Ours less the
players' between the harmonics, medians over E3-F4 / B♭4-B♭5:

| | before | timed, today's breath noise | timed, the breath noise sized |
|---|---|---|---|
| pp | -4.4 / +1.5 dB | -5.7 / -3.0 | +0.2 / +2.3 |
| mf | -2.8 / +0.1 | -6.0 / -6.8 | -0.1 / -0.8 |
| ff | -6.8 / +3.8 | -14.8 / -10.8 | -1.4 / +1.0 |

(Before, the low notes at ff were 7 dB cleaner than the players and the top notes 4 dB
noisier: the numerical noise had the wrong balance over the range as well.)

## For the ear: `listen/`

Six takes, each one performance played three ways (the same notes, timing and gestures), at
-20 LUFS. `<take>_<way>.wav` is dry, `<take>_<way>_plate.wav` has the plate.

| way | what it is |
|---|---|
| `_before` | the trumpet until 2026-12-17 (`LIP_WIDE`, the breath noise 0.003) |
| `_after` | the lips' contact timed inside the step: the numerical noise gone |
| `_after_breath` | the same, with the breath's noise at the two players' size: **the trumpet since** |

| take | what to listen for |
|---|---|
| `held_top_ff` | D5, F5, G5, B♭5 held at ff: the symptom alone. The grit or fizz around the note in `_before` |
| `top_scale_f` | B♭4 up to B♭5 and back at f, tongued |
| `fanfare_ff` | an invented fanfare at ff (accents up the chord to F5) |
| `la_rejouissance` | Handel, at ff |
| `ave_maria_climax` | Gounod, the climb to the loud top |
| `ave_maria_opening` | Gounod, the soft opening: does the soft tone lose or gain anything |

The dry files show the difference most plainly. Screened: the same notes land in all three
ways (the one fanfare note that reads off pitch is the third triplet B♭3, 0.12 s long, in all
three).

The questions were: is `_after` better than `_before` on the loud takes, and is
`_after_breath` better or worse than `_after` (more real, or just noisier)? The user:
"after breath sounds better, let's adopt it".

## Files

- `lines.json`: each top note at f and ff, the lines between the harmonics per signal.
- `cells_now_nl1.json`, `cells_k03_nl1.json`, `cells_k066_nl1.json`: D5, F5, B♭5 over breath x
  lip tension, without and with the mouthpiece throat's loss (K 0.3, 0.66). The noise was
  everywhere on the grid; the throat's loss lowered it 5-10 dB at ff and did not remove it.
- `range.json`: every note at pp to ff, the contact on whole samples and timed.
- `breath.json`: the breath noise's sweep.
- `listen.json`: the listening set's screen.
