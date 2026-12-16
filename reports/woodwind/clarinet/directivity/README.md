# The clarinet toward every side against TU Berlin's (SO2 / WR2, 2026-12-15)

`so2.json` from `uv run python scripts/woodwind/clarinet_directivity.py` (~15 min; `--report`
prints the tables, `--notes N` every n-th note for a quick look). The method, the numbers and the
options: docs/rooms/SECOND_ORDER_PLAN.md "SO2's outcome".

Per dynamic (pp, ff) and third octave (250 Hz to 10 kHz): TU Berlin's pattern (Clarinet_modern,
order 4, held "Bell aiming at Mic#06") and eight of ours, each with its loudest direction (angle
from the bell), its loudest over the mean and its quietest tenth under the mean (dB), its
correlation with TU Berlin's (dB over 2 000 directions) and with TU Berlin's part symmetric about
the bell; the ceiling (that part against the whole); the bell's share of our power; the share of
TU Berlin's quietest tenth behind the player. `checks`: per take, the order-2 kernel against the
untruncated field's quadrature, and the order-0 projection against W.

The patterns: `line` the model's own far field (no truncation), `o1` / `o2` the four and nine
channels as built, `ls2` / `ls4` the model cut at order 2 / 4 by least squares, `bell` the model
with our bell's BEM pattern (an option), `bellA2` that at nine channels about the bore's middle
(option A), `bellB2` the bell and the holes as two sources at order 2 each (option B).

Verdict: fails. Ours stands ~1 dB over its mean, TU Berlin's 8-12 dB; the bell's BEM pattern
closes 2.5-8 kHz to within ~3 dB; below 2 kHz the player's body. Nothing audible changed.

## SO2b: option B as built (2026-12-15)

`so2b.json` from the same script (its default `--out` since): every pattern above plus `B2`, the
frozen clarinet's two room sources (`config/woodwind/clarinet/instrument.json` `rooms`:
`tutti.woodwind.directions.room_channels`) on the rings, each put at its centre along the axis and
summed coherently (a far microphone in a free field), and `B2pw` the same with the two sources'
powers added (`bellB2`'s way). Per band, new: `abeam_over_mean_db` for every pattern (the
directions within ~6 deg of square to the bell's axis, over the mean) and
`abeam_two_vs_today_db` (the two sources heard 1 m abeam of the bore's middle in a free field,
against today's sound there).

Means over the bands (loudest over the mean / quietest tenth under the mean, dB; r):

| | TU Berlin | today's line | bellB2 (the estimate) | B2 (as built) | ceiling r |
|---|---|---|---|---|---|
| pp 250 Hz-2 kHz | 8.0 / 12.2 | 1.4 / 2.3, r 0.24 | 1.8 / 1.1, r 0.29 | 1.7 / 1.8, r 0.24 | 0.48 |
| pp 2.5-8 kHz | 12.0 / 18.7 | 2.7 / 1.3, r 0.29 | 7.0 / 11.6, r 0.55 | 7.0 / 11.7, r 0.54 | 0.67 |
| ff 250 Hz-2 kHz | 8.3 / 14.4 | 1.3 / 1.6, r 0.19 | 1.7 / 1.0, r 0.20 | 1.5 / 1.3, r 0.19 | 0.35 |
| ff 2.5-8 kHz | 11.9 / 17.5 | 3.2 / 1.5, r 0.16 | 7.0 / 11.5, r 0.43 | 7.2 / 11.6, r 0.42 | 0.48 |

Abeam over the mean at 2.5-8 kHz: TU Berlin -4.7 (pp) / -3.2 (ff) dB, B2 -5.7 / -5.6, today's
line -0.3 / -0.3. The two sources at today's listening point: -0.2 / -0.3 dB under 2 kHz, -9.0 /
-9.1 dB at 2.5-8 kHz (single bands -17 to -2.4). Verdict: as estimated; what is left is the
player's body (73-77 % of TU Berlin's quietest tenth above 2.5 kHz lies behind the player).
