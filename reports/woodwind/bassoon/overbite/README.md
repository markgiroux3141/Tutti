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

**The squeeze's lag, read without playing (2026-12-09, LEDGER B-172; `scripts/woodwind/bassoon_film_response.py`,
`film/film_response.json`).** The film's squeeze is a damper between the blades, and the onset needs a lag at
2 f1 (hb section 8: 24-27 deg starts C3-D3 first). The slit's small-signal response with the squeeze's damping
matrix at the pp lip, at rest and at the blades' shape under 1.2 kPa (contacts free: an upper bound), lag at 2 f1
in degrees:

| | E2 | G2 | C3 | D3 |
|---|---|---|---|---|
| bare reed | 1.2 | 1.3 | 1.6 | 1.9 |
| H4's loss x 4 (B-108: the onset still jumps) | 4.7 | 5.0 | 6.4 | 7.6 |
| film x1 (air), under the breath | 1.2 | 1.3 | 2.0 | 2.1 |
| film x100 (a wet slit, ~saliva), under the breath | 2.4 | 3.7 | 7.3 | 6.3 |
| film x1000, at rest / under the breath | 5.7 / 12.6 | 9.0 / 22.7 | 19.4 / 41.1 | 15.0 / 35.1 |

At air's viscosity and at a saliva-filled gap's (x50-170, provisional) the squeeze lags no more than H4's loss x 4,
which didn't turn the onset. Only at ~x1000 (~18 mPa s, several times saliva's) and near closure does it reach the
onset's lag, with the gain at 2 f1 falling to 0.72-0.91. **The film can't give the onset at a physical
viscosity**, so a stable solver isn't needed for that question. Why the x10-1000 plays fail
(`film_flow`, 2026-12-09): squeezed air is routed through shut segments as 1 um channels (x100: 1.5e10 Pa on the
first step, where the rails' strips touch at rest), and the reed's pressure from 40 unchecked Newton steps stops
converging (A#1 x10: 24 kPa inside a 1.4 kPa breath by step 14 000, NaN by 16 934).

**The magic squeeze played (2026-12-09, LEDGER B-173; `scripts/woodwind/bassoon_squeeze_probe.py`,
`film/squeeze_probe.json`).** A pure squeeze (Reynolds per strip, shut strips sealed, no flow Newton) at x1000 on
the onset rig, A#1 / E2 / G2 / C3 / D3, 0.8-3 kPa, then 0.05 kPa steps across each threshold; x1 reproduces
B-171. The onset is still a jump (the smallest state C3 at 1.1 kPa, pr/pm 0.61, -33.6 dB, the reed never
shutting) and the range is 1-8 dB (TinySOL 17.3): the lag alone doesn't make the deep reed's onset direct. But the
source is 5-9 dB darker above 1 kHz and 10-13 dB above 2 kHz (re the note's total), about what the players need
above 1.4 kHz (B-155-B-161). Magic, unheard.
