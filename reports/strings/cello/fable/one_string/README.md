# One string, bow force against bow speed: pick the cleanest

Made 2026-12-07 at the user's suggestion (`scripts/strings/fable_cello_grid.py`). One short phrase
on one string, played at a fixed bow force and bow speed, for every pair on a grid, on the D and
the G string, with the two friction laws. All files -20 LUFS, 48 kHz, dry.

**The phrase** (D string: D E F# G, then A G F# E, then D; the G string's is the same a fifth
lower): four notes on separate bows (each one a start from the string), four notes slurred in one
bow, then the open string held for a second. No vibrato. The bow is 72 mm from the bridge.

## The files

`<string>_<law>_v<speed in cm/s>_f<force in tenths of a newton>.wav`, for example
`D_s08_v28_f17.wav`: the D string, the "s08" friction law, 0.28 m/s, 1.7 N.

- string: `D`, `G`
- law: `default` (the cello's law today) or `s08` (the law of the Bach take you liked best)
- speed: 15, 28, 45 cm/s (a real cellist's mean on these strings is 30-36)
- force: 0.6, 1.0, 1.7, 2.7, 4.0 N (a real cellist's mean is 1.7-1.9)

**Ladders** for a quick first pass: `<string>_<law>_v<speed>_ladder.wav` plays the five forces in
rising order, half a second apart (about 28 s each, 12 files). Find the best step in a ladder,
then open that step's own file.

## What would help most

- Per string and law: which file is cleanest, and is it clean enough?
- Whether any file at all sounds like a competent player on every note. If none does, that is an
  answer too: the fault is then not in which force and speed the player picks.
- If the notes on separate bows and the slurred notes differ (one group clean, the other not),
  say which.

## The measures, to set against your ear afterwards

Each cell: notes that settle within 0.1 s (of 9) / notes holding a proper tone once settled
(of 9) / the pitch once settled, median. My measures ranked the Bach takes wrongly once already,
so your picks decide; the point of the table is to see which number follows your ear.

### D string, law `default`

| speed | 0.6 N | 1.0 N | 1.7 N | 2.7 N | 4.0 N |
|---|---|---|---|---|---|
| 0.15 m/s | 5 / 7 / +1 c | 7 / 9 / -7 c | 6 / 6 / -29 c | 1 / 0 / -22 c | 0 / 0 / - |
| 0.28 m/s | 3 / 4 / +6 c | 7 / 8 / +5 c | 8 / 9 / -4 c | 7 / 8 / -25 c | 2 / 1 / -36 c |
| 0.45 m/s | 5 / 3 / +10 c | 4 / 8 / +6 c | 6 / 9 / +3 c | 8 / 8 / -4 c | 5 / 8 / -12 c |

### D string, law `s08`

| speed | 0.6 N | 1.0 N | 1.7 N | 2.7 N | 4.0 N |
|---|---|---|---|---|---|
| 0.15 m/s | 4 / 3 / +6 c | 5 / 7 / +3 c | 8 / 9 / -7 c | 9 / 8 / -22 c | 5 / 5 / -56 c |
| 0.28 m/s | 3 / 1 / +13 c | 5 / 1 / +6 c | 6 / 8 / +4 c | 6 / 8 / +1 c | 8 / 8 / -9 c |
| 0.45 m/s | 2 / 1 / +13 c | 1 / 0 / - | 5 / 2 / +8 c | 7 / 5 / +5 c | 7 / 6 / -0 c |

### G string, law `default`

| speed | 0.6 N | 1.0 N | 1.7 N | 2.7 N | 4.0 N |
|---|---|---|---|---|---|
| 0.15 m/s | 4 / 6 / -2 c | 7 / 9 / -7 c | 6 / 9 / -20 c | 4 / 4 / -40 c | 1 / 0 / - |
| 0.28 m/s | 4 / 4 / -0 c | 7 / 8 / -0 c | 6 / 9 / -5 c | 8 / 8 / -12 c | 5 / 7 / -34 c |
| 0.45 m/s | 1 / 0 / - | 4 / 4 / -1 c | 5 / 6 / +1 c | 7 / 8 / -1 c | 5 / 9 / -6 c |

### G string, law `s08`

| speed | 0.6 N | 1.0 N | 1.7 N | 2.7 N | 4.0 N |
|---|---|---|---|---|---|
| 0.15 m/s | 6 / 3 / -1 c | 4 / 5 / -1 c | 4 / 6 / -10 c | 9 / 9 / -16 c | 7 / 8 / -32 c |
| 0.28 m/s | 3 / 0 / - | 5 / 4 / -3 c | 5 / 6 / -5 c | 5 / 8 / -8 c | 7 / 8 / -11 c |
| 0.45 m/s | 0 / 0 / +8 c | 1 / 0 / +8 c | 1 / 0 / - | 0 / 1 / -3 c | 4 / 4 / -2 c |

## Limits

- The force and speed named are medians over the phrase. The player's own shapes are kept and
  scaled (the rise of each attack, the bow changes, less force on stopped notes), so a faster
  file also starts each note with a faster acceleration.
- The body is the corrected one of the study (not the default), each file through its fixed
  balance curve, so the tone is not the question here.
- One take per cell (seed 7).
