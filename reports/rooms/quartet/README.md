# A string quartet in the scoring stage (2026-12-14)

The room's first test (docs/rooms/ROOM_PLAN.md): `uv run python scripts/rooms/quartet.py`.
The piece is an invented sketch (data/scores/sketches/quartet_room.ly, 21 bars at 72): each
player alone with the same phrase (bars 1-8: violin I, violin II, viola, cello), a chorale
(9-14), two short chords with a bar of silence after each (15-18), plucked notes walking across
the players and back (19-20), a soft last chord.

The room: config/rooms/scoring_stage.yaml (28.2 x 16.1 x 12.2 m, about 2.2 s). The players sit
on an arc 1.5 m from its middle (9.0, 8.05), each facing the middle; from the microphones'
side, left to right: violin I, violin II, viola, cello. A clean recording: ideal microphones,
no circuit. Each file is at -20 LUFS by one gain of its own (`render.json`).

## The files

| file | what |
|---|---|
| `quartet_ortf.wav` | two cardioids 17 cm apart, 110 degrees between them, 1.8 m in front of the middle, 2.4 m up |
| `quartet_ortf__vn1.wav`, `__vn2`, `__va`, `__vc` | each player alone through that pair, at the pair's gain (they sum to it) |
| `quartet_omnis.wav` | two omnis 0.6 m apart at the same place |
| `quartet_far_omnis.wav` | two omnis 2 m apart, 9 m from the quartet, 3.5 m up: mostly the room |
| `quartet_ortf_every_side_alike.wav` | the first, each instrument sending its sound toward the top in every direction (no directions) |
| `turned_toward.wav`, `turned_away.wav` | violin I's own phrase through the cardioids, facing them and with its back to them, one gain for both |

The takes (`takes/`, 48 kHz): `<part>.wav` the listening take, `<part>_wxyz.wav` its four
channels in pascals at 1 m. 60-78 s to compute a violin or viola part, 264 s the cello's (its
sound rings across four rests, so it is played as one piece after trying shorter ones).

## What to listen for

1. `quartet_ortf.wav`: is it a quartet in a large room? Where does each player sit (bars 1-8,
   19-20)? Is the balance a quartet's (the chorale)? The tail after the chords (bars 15-18).
2. `quartet_ortf` against `quartet_omnis`: the image (the cardioids') against the room's size
   (the omnis').
3. `quartet_far_omnis`: the room itself.
4. `quartet_ortf` against `quartet_ortf_every_side_alike`: what the directions add.
5. `turned_toward` against `turned_away`.
6. The room's field a step at a time: `field/README.md` (the first four of ROOM_PLAN.md's
   "Ways to make it more real").

## The numbers

The room, measured as a hall is (`room.json`): T30 2.24 / 2.18 / 2.13 s at 500 Hz / 1 kHz /
2 kHz against the published "about 2.2 s", 2.37-2.48 s at 125-250 Hz ("rising slightly"),
1.76 s at 4 kHz. Critical distance 2.9 m.

Levels at the main pair's left and right cardioid, dB SPL over the whole piece (`render.json`):

| | violin I | violin II | viola | cello | all |
|---|---|---|---|---|---|
| left | 58.9 | 60.4 | 65.4 | 64.0 | 68.9 |
| right | 57.2 | 59.1 | 65.8 | 66.4 | 69.8 |

The viola and the cello are 5-7 dB over the violins. Each instrument is set to players' sound
power at ff (the levels below), and on this piece's own phrase at mf the takes' sound powers
are violin I 83.7 dB, violin II 80.0, viola 86.9, cello 86.3. Nobody here listens to the
others and balances, as a quartet does.

Where each player sits between the channels (the left channel over the right, and how late the
right is in the player's loudest second; in a free field a source 30 degrees left of this pair
gives about + 4 dB and + 0.24 ms):

| | violin I | violin II | viola | cello |
|---|---|---|---|---|
| left over right, dB | + 1.7 | + 1.3 | - 0.5 | - 2.4 |
| right late, ms | + 0.23 | + 0.08 | - 0.08 | - 0.12 |

In order from left to right; the level differences are about half the free field's (the pair is
at 2-2.8 m from the players, near the critical distance: half of what it hears is the room).

The directions. Turning the violinist's back to the pair: the same level within 0.8 dB over
the phrase, but per octave band, facing it over turned away: 0 / - 1.1 / + 1.0 / + 5.5 / + 4.0
/ - 2.8 dB at 250 Hz / 500 / 1k / 2k / 4k / 8k. A violin is the same every way in the bass
and directional from about 1 kHz; half of what the pair hears is the room, which hears every
side. With the directions against every side alike, the whole quartet is 0.9 dB softer at the
pair, and against that its octave bands move by 0.5 dB or less up to 2 kHz, - 1.1 dB at 4 kHz
and - 3.3 dB at 8 kHz.

## What the first run found

**The instruments were not on one scale.** Before any level was set, the cello's take was
10-17 dB over the others (sound power from the takes' channels: cello 85 dB at mf, violins
71-75, viola 68-71) and the recording was a cello with three faint instruments. Each instrument
had been fitted to its own recordings, never against the others. Each now has one gain to
players' measured sound power at ff (Weinzierl et al. 2018; docs/rooms/ROOM_PLAN.md "Levels":
violin + 9.4 dB, viola + 19.2, cello + 1.5, bass + 5.2). The first set here used provisional
forte values (the viola 4.4 dB lower beside the violins than now); these files are the
second, on the measured ones.
