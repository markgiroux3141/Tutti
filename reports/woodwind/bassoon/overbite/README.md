# The embouchure's shape: the overbite, the lips' corners, the gap's film (2026-12-08)

The user's questions during the human-pp work (docs/woodwind/BASSOON_HUMAN_PP_HANDOFF.md), each a
switch defaulting to today's behaviour. Why none of these can fix the pp alone, and what can, is in
../hb/README.md: with a quasi-static reed the tallest impedance peak starts first whatever the static law,
and all three here change the static law.

## The overbite (`bassoon_shell_play.overbite_lips` / `overbite_at_h`; var `overbite_mm`, `upper_share`)

The user's embouchure video: the lower lip "the primary support", the top lip "just simply covering",
"slightly in front of your bottom lip"; Grothe 2012: "The overbite results in a parallel offset which
provides a finer control on the reed slit at the tip", and "the usage of an upper lip will provide
additional damping". The lower lip at 10.75 mm on the lower blade at the note's force, the upper on the
upper blade ob mm further from the tip at a share of it, both scaled to the rig's rest slit (E2, pp:
h 0.408 mm). The offset and share are provisional (no measured values).
`bassoon_overbite_statics.py E2 <ob> 0.25,0.5,1.0` -> `statics_E2_ob*.txt`:

| ob mm | lips N (share 0.25 / 0.5 / 1) | 10 % of the slit at kPa | gamma |
|---|---|---|---|
| rig (one lip) | 3.87 | 4.25 | 1.22 |
| -4 | 2.0+0.2 / 1.3+0.5 / (no match) | 5.50-5.75 | 1.16-1.23 |
| 0 | 2.6+0.3 / 2.0+0.8 / 1.4+1.4 | 5.00-5.25 | 1.20-1.28 |
| 4 | 3.2+0.5 / 2.8+1.2 / 2.2+2.2 | 4.75 | 1.24-1.29 |
| 8, 12 | as the rig | 4.25-4.50 | 1.24-1.34 |

The upper lip near the lower one stiffens the reed against the pressure (it closes at 5-5.75 kPa against
4.25) at the same opening with less total force; from 8 mm it is the rig. On the tube (E2, ob 0, share
0.5, `bassoon_human_loop.py tract --reed ob0s50`): a note at 1.2 / 1.8 kPa, swing 1.54-1.57 pm, +14-16 dB
over TinySOL's brightness above 1 kHz: as the rig.

## The lips' corners squeezing the sides (the user's question; `bassoon_side_squeeze.py E2 match large`)

An inward in-plane load on both rails under the lips (7.5-14 mm), E2 at the pp lip force. The rest slit
held (the lip re-set) and the large-deflection energy on: 0-8 N a side moves the slit's 10 % closing
from 4.0 to 4.5-5.0 kPa, and the lip must press 4.1 -> 15.3 N to keep the slit. Without re-setting the
lip, 1 N a side opens the slit 60 %. No pp lever.

## The gap's viscous film (`ShellReed.film_rows`; ../film/)

The real viscosity (`film_mu1`): the reed stops shutting (open_min 0.04-0.11) but the onset still jumps
and the low notes stay +11..+18 dB too bright. Exaggerated (x10-1000) the shell's film is numerically
unstable (NaN, swings of 38-4947 pm: `film/onset_film_mu*.txt`); the sweep was stopped. Not pursued: a
static change (../hb/README.md section 2).
