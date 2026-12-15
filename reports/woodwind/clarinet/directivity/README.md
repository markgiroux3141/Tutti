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
