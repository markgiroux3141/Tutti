# The Serenade at four channels a player against nine (SO4, 2026-12-15)

docs/rooms/SECOND_ORDER_PLAN.md "SO4". The recording as adopted (the mid pair, the detailed room,
one player a part, bars 1-15 with the edits' swell and breath), each player's directions at
first order (W X Y Z) or second order (nine channels, SO3's leans), everything else the same.

    uv run python scripts/rooms/serenade.py --ab      # the takes (kept per order) and the two files
    uv run python scripts/rooms/serenade_so4.py       # the screen -> screen.json

## The files (for the ear)

- `serenade_mid_detailed_o1.wav`: four channels a player (today's route)
- `serenade_mid_detailed_o2.wav`: nine channels a player

Each at -20 LUFS (`scene.render`'s gain per mix: o1 -10.43 dB, o2 -9.76 dB, so o2's pair picks
up 0.7 dB less loudness before the match). `render_o1.json` / `render_o2.json` the summaries,
`takes_o1/` / `takes_o2/` the takes (`<part>_wxyz.wav` 4 or 9 channels), `times.json` the times,
`screen.json` the numbers below.

## Same and not the same

- **Each part's listening take (`<part>.wav`) is the same to the sample at both orders**: the
  order moves only the directions, so the two recordings are one performance heard two ways.
- **o1 is not today's `serenade_mid_detailed.wav`** (made 2026-12-14). The violins' and the
  bass's takes are today's to the sample; **the viola's and the cello's are other
  performances** (from their first note; 0.1 and 0.2 s longer). Bisected on the viola: `tutti` built at
  443e8a2 plays today's take to the sample, at f9b7cc0 (the bowing work, 2026-12-15) o1's take
  to the sample. Not the fff step alone (with the score's five `\fff` made `\ff` the two builds
  still differ); the commit also moved the viola's and the cello's planners (its message). Not
  narrowed further; the cello's change is assumed the same cause (not built). SO3 moved nothing
  audible. **So any Serenade rendered today has another viola and cello than the one heard**;
  the heard files stay as they are.

## The times (not idle)

The French horn's 6-worker batch ran throughout (`free_cores` 2 of 8).

| | takes (5 parts, 2 at a time) | the room (detailed, 3 pairs) |
|---|---|---|
| four channels | 283 s (vn 49-51, va 99, vc 93, cb 136 s) | 211 s (the tail at the mics 1 min 55 s) |
| nine channels | 433 s (vn 90-94, va 149, vc 157, cb 191 s) | 407 s (the tail at the mics 4 min 14 s) |

Idle, after the adoption (the Serenade made again at nine): steady/'s takes 138 s, five at a
time (four channels idle: 107 s, ROOM_SPEED_HANDOFF.md), the basic room's diffuse tail 65 s.

Nine: the takes x 1.5 here (SO3's single notes, lightly loaded: 10-24 %), the room x 1.9 (SO1's
estimate x 2.2). The loaded machine makes the takes' ratio a poor measure; the room's is the
tail's 45 sources against 20.

## The screen

**Levels per octave at the pair** (dB SPL at the microphone, before the file's gain) and the
**pair's correlation** per band (zero lag; lower is wider):

| octave | o1 L / R dB SPL | o2 L / R | o2 - o1 | corr o1 -> o2 |
|---|---|---|---|---|
| 125 Hz | 71.1 / 73.8 | 71.0 / 73.4 | -0.2 / -0.4 | +0.24 -> +0.25 |
| 250 Hz | 72.7 / 73.3 | 69.8 / 70.1 | -2.9 / -3.2 | +0.44 -> +0.36 |
| 500 Hz | 75.1 / 74.5 | 74.3 / 73.8 | -0.8 / -0.7 | -0.09 -> -0.09 |
| 1 kHz | 68.1 / 68.1 | 68.1 / 68.2 | -0.0 / +0.1 | +0.13 -> +0.04 |
| 2 kHz | 69.8 / 69.4 | 69.8 / 69.5 | -0.0 / +0.1 | -0.33 -> -0.28 |
| 4 kHz | 62.9 / 63.6 | 62.4 / 63.0 | -0.5 / -0.5 | +0.08 -> +0.15 |
| 8 kHz | 48.1 / 47.7 | 47.2 / 46.8 | -0.9 / -0.9 | +0.03 -> +0.03 |
| all | | | | +0.25 -> +0.24 |

In the files (both at -20 LUFS) o2 is 0.7 dB up on these: 250 Hz -2.3 dB, 1-2 kHz +0.7, the
rest within 0.3. **The 250 Hz octave is the viola's and the cello's**: each part's level at the
pair, o1 -> o2, the viola 125 / 250 / 500 Hz -2.2 / -3.7 / -1.2 dB (SO3 fitted its 250 Hz octave
the largest random order-2 share, 1.6), the cello -0.5 / -1.8 / -2.8, the violins -0.4..-0.6 at
250-500 Hz, the bass +0.8 at 250 Hz. The width hardly moves (0.25 -> 0.24 over the band; 250 Hz
and 1 kHz a little wider, 4 kHz a little narrower).

**The direct sound against the room** per part at each microphone, dB (the room's response cut
to its first arrival, -1..+2.5 ms, against the rest, each played by the part's channels; over
the whole take, and its first second):

| part | mic | all | 125-500 Hz | 1-2 kHz | 4-16 kHz | first s, all |
|---|---|---|---|---|---|---|
| vn1 | L (4.61 m) | -3.8 -> -4.9 | -4.8 -> -6.1 | -1.9 -> -3.0 | -0.3 -> -2.0 | -0.3 -> -0.1 |
| vn1 | R (4.9 m) | -3.5 -> -3.8 | -4.7 -> -4.4 | -1.6 -> -2.7 | -0.4 -> -2.5 | -0.5 -> -0.6 |
| vn2 | L (5.25 m) | -4.9 -> -4.1 | -7.7 -> -5.8 | -1.9 -> -2.2 | +0.1 -> -1.8 | -3.1 -> -2.1 |
| vn2 | R (5.35 m) | -4.8 -> -3.7 | -7.2 -> -4.9 | -2.1 -> -2.4 | -1.0 -> -2.9 | -3.3 -> -1.3 |
| va | L (5.35 m) | -3.5 -> -2.8 | -3.8 -> -2.0 | -2.9 -> -3.9 | -1.9 -> -2.3 | -3.6 -> -3.4 |
| va | R (5.25 m) | -3.9 -> -3.7 | -4.6 -> -3.6 | -2.8 -> -4.0 | -1.5 -> -1.6 | -1.6 -> -2.3 |
| vc | L (5.11 m) | -2.5 -> -2.3 | -2.5 -> -2.4 | -2.6 -> -1.6 | +1.5 -> +1.3 | +3.4 -> +1.5 |
| vc | R (4.84 m) | -4.5 -> -5.4 | -4.8 -> -6.0 | -1.4 -> -0.6 | +1.5 -> +0.8 | +1.6 -> +0.0 |
| cb | L (6.17 m) | -4.8 -> -4.7 | -4.6 -> -4.1 | -1.0 -> -2.2 | -0.1 -> -0.1 | -4.0 -> -3.1 |
| cb | R (5.78 m) | -7.0 -> -7.2 | -5.6 -> -5.8 | -6.5 -> -7.2 | -2.7 -> -2.6 | -2.5 -> -2.6 |

Mostly within 1-2 dB either way, part by part and microphone by microphone (the random leans
point each mode somewhere else). One pattern: **the violins' top (4-16 kHz) is 1.7-2.1 dB more
room than direct at nine** (the order-2 part spreads their top's power away from the pair's
line); the second violins' low octaves 1.9-2.3 dB more direct.

## What to listen for

- **The lower strings' body**: at nine the viola and the cello give the pair less of their
  250-500 Hz (the viola up to 3.7 dB): thinner and further back, or cleaner?
- **The violins' brightness from the room**: their top reaches the pair more through the room
  at nine: softer, more blended, or dull?
- **The image's width**: measured nearly the same; whether the players' places read differently.
- The bass behind the cello: nearly unchanged in the numbers.

## Verdict

The user (2026-12-15): **"nine sounds better, let's adopt it"**. Every room render is nine
channels a player (`ensemble.takes`, `serenade.py`); the Serenade's recordings made again at
nine (reports/rooms/serenade/), the first-order ones in ../first_order/.
