# The finger's landing, by ear (2026-12-11)

`scripts/strings/finger_landing_listen.py`. The user: the finger's landing "sounds pretty quick in
all the samples". One invented phrase per instrument (violin, cello, bass) on its second string, mf.
It has three parts:
1. a slur up five notes and back down: hammer-ons going up, and lifts coming down as a control;
2. the same five notes with separate bows;
3. a slow slur, two half notes a whole step apart.

Each instrument is rendered with the finger's press taking 4, 8 (today's), 16, 32 and 64 ms
(`player.FINGER_CLOSE_S`, from the first touch to the stop). Everything else is today's.

- `<instrument>/close_XXms.wav`: the listening files (vibrato and the human variation on, at -20
  LUFS).
- `_plain/<instrument>/`: the same takes with vibrato and the variation off, made for the
  measurement (`screen_plain.json`); they are also the cleanest to hear the joins.

## What was measured

Landings are numbered 1-9. Landings 1-4 are the slur's way up: on the violin landing 4 (and on the
bass landing 3) is a crossing to the next open string, not a finger. Landings 5-8 are the separate
bows, and 9 is the slow slur. "Held" is the time from the landing until the pitch stays within 30
cents of the new note for 30 ms; the plain takes, in ms.

| | 4 ms | 8 ms (today) | 16 ms | 32 ms | 64 ms |
|---|---|---|---|---|---|
| violin, landings 1-3 | 42 / 32 / 12 | 44 / 38 / 14 | 46 / 40 / 16 | 50 / 46 / 20 | 52 / 50 / 32 |
| violin, the slow slur | 42 | 42 | 44 | 52 | 68 |
| cello, landings 2-3 | 156 / 10 | 152 / 14 | 152 / 18 | 156 / 18 | 162 / 28 |
| bass, landings 1-2 | 80 / 68 | 82 / 68 | 88 / 68 | 80 / 88 | 62 / 84 |

**Slower, to find where it breaks (the violin only, the user's ask):** 100, 250 and 500 ms (`--close
100,250,500`). In the plain takes:

| | 100 ms | 250 ms | 500 ms |
|---|---|---|---|
| landings 1-3, held (ms) | 56 / 66 / 44 | 94 / 144 / 102 | 176 / 222 / 180 |
| the slow slur, held (ms) | 102 | 168 | 296 |
| the dip in the first 60 ms after a hammer-on | -8..-10 dB over ~35 ms | -4..-13 dB | none (the finger has barely touched yet) |

How it plays at each length:
- The press is quadratic: the finger only damps the string until 71 % of the landing, then clamps it.
- At 100 ms the damped join becomes a clear dip.
- At 250 ms the new pitch arrives a third of the way into a 0.3 s note.
- At 500 ms the landing is longer than the slurred notes: the old pitch rings on through most of
  each note and the new one arrives as the next begins. The run smears.

- Up to 64 ms the landing time moves the model's sound little: 4 -> 64 ms delays the new pitch by ~10-25
  ms, and the level dips at the changes barely move. A slower finger here is a slightly longer
  damped join, not a different kind of change.
- Seen on the way, not about the finger:
  - the cello's slurred landings 1 and 4 take 150-250 ms to settle whatever the finger (a slow
    slurred change on the cello);
  - the bass's slurred crossing to the open D dips 16-24 dB for 60 ms.

## The measurements behind it

Kazennikov & Wiesendanger 2009 (Motor Control 13, 297-309; 200 Hz motion capture; 6 amateurs,
4 professionals; separate bows):
- **The finger landing:** it reaches the string **before** the bow reversal: -26 +- 17 ms on one
  string with no shift, -35 +- 27 ms with a shift; -29 +- 9 ms without a string change, -41 +- 13
  ms with one (Table 1; each player's spread 4-30 ms, a few larger).
- **A lift** (the next note lower on the string): **after** the reversal, +29 +- 15 ms, and
  +45..+51 ms in the string-change task.
- Professionals and amateurs didn't differ.

Baader, Kazennikov & Wiesendanger 2005 (Cognitive Brain Research 23, 436-443; 100 Hz; 6 players):
- The finger's velocity peaks at the impact and stops abruptly: a tap.
- Slow placements happen in descending runs, a finger going down under a higher one that is still
  sounding: it sets the pitch, not the onset.
- The finger-bow timing's spread is ~20 ms SD and doesn't change with tempo.

Neither paper measured the landing's own length (their cameras are too slow).

Our player puts the finger down 0-8 ms **after** its bow change (`FINGER_BIAS_S`,
`FINGER_JITTER_S` 3 ms), where the players are ~30 ms **before**, with a 10-30 ms spread. Their
lifts come ~30-50 ms after the bow change, where ours come at it.
