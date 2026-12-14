# How a loud note comes in (2026-12-14)

The user, on the Serenade's opening in the room: the violins' and violas' attacks are abrupt;
"have it swell into these powerful notes a little more gradually" (the cellos and the bass are
fine). `uv run python scripts/strings/attack_swell_listen.py`: the Serenade's first three bars
(violin I's and the viola's own notes, f, the takes' seeds) played dry, no room, six ways. Each
file is at -20 LUFS.

## The ear (2026-12-14)

**"I do like 6. I think the very first note of the piece though should keep it's accent, it's
just about smoothing the rest out and not having it so choppy sounding. And when the theme
returns the second time, this part should be softer and smoother as well."**

So the swell of file 6 is how the Serenade's violins and viola play (the first note left as
printed): generated edits beside the score (`scripts/rooms/serenade_edits.py` ->
data/scores/tchaikovsky/serenade_strings/opening.edits.ly; reports/rooms/serenade/). The
softer return was played once and taken back by the user (the softer bars are later in the
score). On the Serenade played with file 6's swell: "The descending notes in the beginning
sound good at this swell, but then there's some notes that ascend a bit faster so thosed notes
should probably attack a little faster": the rule since, a quicker note comes in quicker
(docs/strings/GESTURES_PLAN.md). The files passed over (2-5) are deleted; 1 and 6 are kept as
the before and after. The script still plays all six.

## What was compared

Three things make a note's start, each a field the score can set per note:

- **the printed accents** (the first three notes): the bow's force x 1.6 at the start and the
  level raised over the first 0.15 s;
- **how fast the bow comes into the note** (`attack_x`): at f the player's rule is 4 m/s^2 from
  rest and 7.6 m/s^2 at a bow change (the measured median of a violinist's changes);
- **the level through the note** (`level` points): the player's own dynamic, so the bow's
  speed, force and place move together; here each note starts at mp and reaches f.

| `violin_<file>.wav`, `viola_<file>.wav` | what |
|---|---|
| `1_as_it_is` | the Serenade's first take: accents, the player's own bow |
| `2_no_accents` (deleted) | the three accents taken off, nothing else |
| `3_bow_half_as_fast` (deleted) | no accents, every note's bow at half the acceleration |
| `4_bow_a_quarter_as_fast` (deleted) | no accents, a quarter of the acceleration |
| `5_swell_120ms` (deleted) | no accents, every note from mp up to f in 0.12 s |
| **`6_swell_240ms`, chosen** | no accents, every long note from mp up to f in 0.24 s (the eighths in 0.12 s) |

In 5 and 6 the level falls back to mp over each note's last 30 ms, into the bow change.

## The numbers

`rise.json`: per long note, the time from its written start until the take's envelope reaches
half and 90 % of the note's own level. Only the first note starts from silence; at a bow
change the note before still rings, so a 0 means the level never fell under the mark.

| | the first note: to half / to 90 %, ms | the other long notes: to 90 %, ms |
|---|---|---|
| violin 1 | 54 / 74 | 96, 0, 0 |
| violin 2 | 54 / 87 | 107, 0, 0 |
| violin 3 | 89 / 148 | 90, 0, 80 |
| violin 4 | 148 / 270 | 143, 0, 155 |
| violin 5 | 123 / 197 | 149, 100, 146 |
| violin 6 | 147 / 221 | 166, 201, 216 |
| viola 1 | 27 / 48 | 47, 0, 0, 92 |
| viola 2 | 45 / 91 | 0, 0, 0, 100 |
| viola 3 | 54 / 73 | 0, 0, 0, 102 |
| viola 4 | 72 / 135 | 0, 0, 0, 172 |
| viola 5 | 58 / 88 | 111, 100, 194, 109 |
| viola 6 | 71 / 113 | 229, 227, 300, 170 |

The slower bow changes the first note most and the bow changes little (the level does not dip
at them); the swell is on every note.

## Not built

The swell is edits on one score. As a rule of the player (a loud long note on the violin and
the viola starts under its level and grows into it) it would be a planner's gesture like
`attack_x`: the rule, a drift, a per-note override (docs/strings/GESTURES_PLAN.md). The user's
call.
