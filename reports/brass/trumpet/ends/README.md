# The trumpet's two ends: what is missing, and the bound (2026-12-13)

The record is docs/brass/TRUMPET_PLAN.md "The two ends' physics". This folder is
`scripts/brass/trumpet_ends.py`'s output.

| file | what it holds |
|---|---|
| `throat.json` | held notes at Fletcher & Tarnopolsky's GC's own pressures and past his top, with the mouthpiece throat's loss K rho / 2 (U / S)^2 for K off, 0, 0.15, 0.3, 0.66: level, air, pitch, spectrum |
| `starts.json` | the Philharmonia trumpeter's starts by dynamic (time from -30 to -6 dB of the held level, the start's overshoot) and ours from the listening files |
| `attacks.json` | what a player could do at a start (the tongue's release, a push or kick of air, the lips' rest opening): loud and soft notes |
| `bound.json` | f, ff, fff inside the bound on seven notes and an invented fanfare: level, breath, spectrum |
| `draws.json` | single soft notes over eight of the player's draws, with and without the soft floor and the draws' bound |

`listen/` (each file at -20 LUFS, dry and `_plate`; heard at the trumpet's listening point,
45 deg off the bell's axis, since 2026-12-13: the takes first heard here, "the bound is fine",
were 1 m in front of the bell, where the tables' levels are still measured):

| files | what they are |
|---|---|
| `bound_<note>_f_ff_fff.wav` | one note at f, ff and the bounded fff in a row at their true relative levels. E3, B♭3, F4, B♭4, D5, F5, B♭5 |
| `bound_fanfare_f_ff_fff.wav` | an invented fanfare at the three |

The bound: no note is asked for more than 3 dB over the measured player's ff, nor for more
than his loudest note (112.1 dB(A) at 1 m). fff is + 2.7 to + 3.1 dB over ff to D5, + 0.9 on
F5 and + 0.3 on B♭5.

What the study answers: the lips don't saturate at ff (two theses filmed them; the engine's
option stays off); the mouthpiece throat's loss is real and missing, bends the level's curve
toward the measured player's and takes the impossible air away, but does not darken the loud
tone (not adopted: the user's call, with the numbers in the plan); our loud starts spike
about 3 dB over a player's for 10 ms (open); our soft starts are a player's.

Re-run: `uv run python scripts/brass/trumpet_ends.py throat`, `starts`, `attacks`, `bound`,
`draws`, `table`. `starts` reads reports/brass/trumpet/extremes/listen/ (rendered on the axis
at 1 m, before the listening point moved: `starts.json` is those takes').
