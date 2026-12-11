# G3: the attack's drift, by ear (2026-12-11)

`scripts/strings/gestures_listen.py` (docs/strings/GESTURES_PLAN.md G3). One invented phrase per
instrument, from its lowest open string up a major scale (`_work/<instrument>.ly`, mf, 80 a
quarter, 16.5 s):
- bar 1: four separate bows (the first from rest, then bow changes);
- bar 2: a half note, a rest, the open string again from rest;
- bar 3: four staccato notes, each from rest;
- bars 4-5: two halves, a whole note on the open string.

Every take is loudness-matched at -20 LUFS and played by the Rust player at seed 1.

| file | attack_x per note |
|---|---|
| `a_degree0` | all 1: today's player |
| `b_degree0.5_seed1`, `c_degree0.5_seed2` | half the measured spread, two draws |
| `d_degree1_seed1`, `e_degree1_seed2` | the measured spread (bow changes: the CNSM violinist's quartiles, an upper bound) |
| `f_all_slower_x0.5` | every bow start at half the rule's acceleration |
| `g_all_faster_x2` | every bow start at twice it |

The draws per note (the same on every instrument: the same addresses and seeds; `plan_<take>.json`
has each note's reason):

| take | x per note (13 notes) |
|---|---|
| b | 0.98 0.93 0.38 1.57 1.28 1.27 1.18 1.26 0.94 1.17 0.97 0.69 1.47 |
| c | 1.11 1.63 0.94 0.83 1.79 1.02 1.24 1.05 1.04 1.01 1.22 0.77 1.14 |
| d | 0.97 0.86 0.15 2.47 1.65 1.62 1.40 1.58 0.89 1.37 0.95 0.47 2.15 |
| e | 1.24 2.64 0.88 0.68 3.20 1.03 1.54 1.11 1.07 1.03 1.48 0.60 1.31 |

Notes 1, 6 and 8-11 start from rest; the others are bow changes. The strings' limits apply on top:
the cello's C may only be slower, and the bass's E and A only faster.

## Screen (`screen.json`)

A note's time to speak is measured as its 10 ms RMS reaching half its peak. It reads only on starts
from rest; on bow changes the note before still rings and it reads 0.

- **Violin, starts from rest** (ms, notes 1 / 6 / 9-11):
  - today: 138 / 131 / 116-170;
  - x 0.5: 205 / 243 / 160-223;
  - x 2: 90 / 75 / 63-107.
- **Viola:** the same direction; x 0.5 is 99-114 ms, x 2 is 48-93 ms.
- **Cello:** the C (notes 1, 6, 13) doesn't move. At mf its start already takes the player's longest
  ramp (`ATTACK_MAX_S` 0.4 s: the C's own x 0.46 gives 0.41 s), so a slower factor is capped and a
  faster one is refused by the limit. The G and D strings' starts move little on this measure; the
  ear decides.
- **Bass:** the whole phrase lies on the E and A strings. "All slower" was clamped to x 1 everywhere
  and was sample-identical to `a`, so it was deleted.
  - A finding: the last whole note (the open E) speaks at 230 ms today but at 547 ms in `e` (x 1.31)
    and 399 ms in `g` (x 2). On the bass's E a faster start is slower to speak too, so the E's
    limit may need to be a narrow window, not "only faster".
- **To hear:** whether degree 0.5 or 1 sounds natural or erratic; whether the x 0.15 / x 2.5 bow
  changes (take `d`, notes 3-4) are too much; the bass's last E in `e` and `g`.
