# Listening set: is the roughness in the spectrum's balance?

Made 2026-12-07 for docs/fable/CELLO_TONE_FABLE.md. Nothing here was rendered anew: every file is
a filter on a note that already existed. All files are dry, 48 kHz, at -20 LUFS.

The question for your ear: when the model's notes are given a real cello's balance between low
and high partials, is the roughness gone? The measurements say the noise between the partials is
already at Iowa's level or under it, and that what differs is the balance. Only your ear can say
whether that balance is what you hear as rough.

## The files

Held notes: `a2_sulC`, `e3_sulG`, `open_d`, `b3_sulD`. Each is 0.6-1.6 s of the steady part (Iowa's
note is its middle half, so the model's is cut to the same length: no attacks here).

| file | what it is |
|---|---|
| `<note>_1_iowa` | the real cello (Iowa MIS, mf) |
| `<note>_2_model` | the model on today's defaults |
| `<note>_3_model_curve` | the model through **one fixed curve**, the same for every note and phrase |
| `<note>_4_model_as_iowa` | the model with this note's own balance set to Iowa's |
| `<note>_5_iowa_as_model` | Iowa's note with the model's balance (the swap the other way) |
| `<note>_6_body_v2` | the body with the two sourced corrections (below), its radiation law refitted |
| `<note>_7_body_v2_curve` | the same through its own fixed curve |

Phrases (the current takes in `../listen/`, rendered 2026-12-07): `bach_1007`, `scale_c`,
`legato_tenor`, `open_strings`, each as `_2_model` (as it is) and `_3_model_curve` (the same fixed
curve).

Pictures: `correction_curve.png` (the fixed curve), `admittance.png` (the model's bridge admittance
against the sources' printed peaks).

## How to listen

1. **The swap.** `open_d_1_iowa`, `open_d_2_model`, `open_d_4_model_as_iowa`,
   `open_d_5_iowa_as_model`; then the same four for `a2_sulC`.
   - If 4 sounds smooth and 5 sounds as rough as the model: the roughness you hear is the balance.
     The fix is the body's radiation (option B in the document).
   - If 4 is still rough and 5 is still smooth: it is not the balance. Then it is in the bowing
     itself, where the remaining measured differences are the pitch's steadiness and a slow
     flutter (option D).
   - In between: both.
2. **The fixed curve.** `_2_model` against `_3_model_curve` on the notes and on the four phrases.
   This is roughly what option B would give. The curve was fitted on Iowa's held mf notes, so the
   phrases test whether it holds on music it was not fitted to.
3. **The corrected body.** `_6_body_v2` against `_2_model`. Expect little change in tone: these
   corrections are about what the string feels (how easily notes speak), not the balance.

## The Bach's note starts (added after the first listening)

Five takes of bars 1-4, each through its body's fixed curve so the balance is out of the way and
the starts are what differs (`scripts/strings/fable_cello_starts_listen.py`; seed 7).

| file | body | bowing | clean starts (within 50 ms) | pitch once settled |
|---|---|---|---|---|
| `bach_starts_1_now` | defaults | rosin x 0.25, bow at 43 mm | 25 % | +5 c |
| `bach_starts_2_bow72` | defaults | rosin x 1, bow at 72 mm | 47 % | -1 c |
| `bach_starts_3_body_bow72` | corrected | rosin x 1, bow at 72 mm | 64 % | -8 c |
| `bach_starts_4_body_w18force` | corrected | the same, with a real cellist's forces | 78 % | **-19 c** (a tenth of the notes -46 c) |
| `bach_starts_5_body_w18force_s08` | corrected | the same, friction law "w03_s08" | 52 % | -7 c |

What to listen for: whether 3 is less of a struggle than 1 (the stopgap, option F); whether 4's
starts sound right and its pitch sour (the model's window is too narrow: quick starts cost the
pitch); whether 5 holds its pitch. None of them is a fix. The fix is option E in the document.

`bach_starts_1_now` is the same take as `bach_1007_3_model_curve`. On the corrected body the
strings were not re-tuned by the bow, so they can sit a few cents from each other. The first
note of every stroke (the open G) starts late in all five.

## The Bach inside the range picked on one string (added after the grid)

The corrected body, the bow at 72 mm, the rosin's grain x 1, every string's force inside the
1.0-1.7 N the user picked in `one_string/`. Seed 7, through the body's fixed curve.

| file | forces G / D / A | bow change | notes that never speak | the open G at each stroke speaks |
|---|---|---|---|---|
| `bach_range_1_force_in_range` | 1.4 / 1.2 / 1.1 N | 7.6 m/s^2 (the model's, a violinist's) | 12 % | 0 of 14 |
| `bach_range_2_gentle_change_2` | the same | 2 m/s^2 | 5 % | 9 of 14 |
| `bach_range_3_gentle_change_1` | the same | 1 m/s^2 | 3 % | 12 of 14 |
| `bach_range_4_more_force_change_2` | 1.6 / 1.35 / 1.25 N | 2 m/s^2 | 3 % | 12 of 14 |

What to listen for: the first note of each half bar (the open G after the bow turns). In 1 it
plays the octave; in 2-4 it mostly speaks, late. All four are 10-14 c flat in the median. The
second note of the piece is the same in all four (below).

## The second note alone: `note2/`

The Bach's first bar only (two half bars), the bowing of `bach_range_1`
(`scripts/strings/fable_cello_note2.py`). The second note is the open D, landed on by a bow
already moving, and it starts on the octave above.

| file | what | the first D on the octave for | its pitch after |
|---|---|---|---|
| `bar1_1_fault_whole_note` | the bow not slowed at crossings (27 cm/s) | the whole note (224 ms) | never drops |
| `bar1_2_in_range` | `bach_range_1`'s bowing (14 cm/s, 1.3 N) | 73 ms | -20 c |
| `bar1_3_more_force` | 1.7 N | 40 ms | -60 c |

File 1 is the fault at full length, to check it is the sound meant. Not a wolf note: a rigid
body does the same (the document, "The second note").

The user heard file 1 as the best of the three. So the whole Bach that way:

| file | bowing | within 50 ms | Helmholtz after | pitch |
|---|---|---|---|---|
| `bach_range_1_force_in_range` (above) | crossings slowed to 14 cm/s | 71 % | 85 % | -10 c |
| `bach_fullspeed_1_in_range` | the same forces, the bow not slowed (28 cm/s) | 48 % | 72 % | -0.5 c |
| `bach_fullspeed_2_gentle_change_2` | ... and the bow change at 2 m/s^2 | 44 % | 73 % | -0.5 c |
| `bach_fullspeed_3_less_force` | not slowed, G 1.1 / D 0.9 / A 0.8 N | 37 % | 60 % | +2 c |

The measures call the full-speed takes worse. If the ear calls them better, the measures are
not what to steer by. The user: "fullspeed immediately sounds a million times better".

Two controls, to say which part does it:

| file | what |
|---|---|
| `bach_fullspeed_4_default_body` | `bach_fullspeed_1`'s bowing on the default body (the wolf and the bridge not corrected) |
| `bach_fullspeed_5_defaults_only_not_slowed` | the defaults (43 mm, G at 3.2 N, rosin x 0.25) with only the bow not slowed |

If 4 is as good as 1, the bowing can be adopted without the body's correction. If 5 is as good,
one value does it (the measures say not: most notes on the octave). The user on 4: "this one
sounds good to me".

## The cellist's bowing on the other phrases: `bowing_*`

Before that bowing becomes a default. The default body, seed 7, each through the fixed curve.

- `bach_fullspeed_6_default_body_low_rosin`: `bach_fullspeed_4` with the rosin's grain left at
  x 0.25 (the user's earlier choice for held notes). Is it as good as 4? The user: "the low
  rosin is a bit smoother": x 0.25 stays the default, and **this file is the approved take**
  (`docs/fable/HANDOFF_CELLO_BOWING_ADOPT.md`). Like every Bach file here it is heard through
  the fixed curve below, which the instrument does not have yet.
- `bowing_<phrase>_1_now` (the defaults), `_2_cellist` (the new bowing, grain x 0.25),
  `_3_cellist_rosin1` (grain x 1), for `open_strings`, `scale_c`, `legato_tenor`,
  `dynamics_g2` (the open G from pp to ff and back).

What to listen for: that 2 is no worse than 1 anywhere; the open C (the first note of
`open_strings`, the bottom of `scale_c`), which gets 1.6 N in place of 5.3 N and may be slow to
speak; and whether 3's grain is wanted on held notes.

## What the fixed curve is

One gain per third octave, fitted so that the model's 53 mf notes come as near Iowa's as any
curve can bring them, each note at its own level (`scripts/strings/fable_cello_source.py`). In dB,
positive where the model radiates too little:

| Hz | 63 | 80 | 100 | 125 | 160 | 200 | 250 | 315 | 400 | 500 | 630 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| dB | +8.4 | -1.5 | +17.2 | +11.3 | +2.3 | +16.6 | -0.8 | +10.9 | +2.7 | -4.2 | +6.3 |

| Hz | 800 | 1k | 1.25k | 1.6k | 2k | 2.5k | 3.15k | 4k | 5k | 6.3k | 8k |
|---|---|---|---|---|---|---|---|---|---|---|---|
| dB | +7.4 | -3.7 | -1.0 | -1.4 | +6.4 | +2.7 | -6.0 | -11.0 | -4.8 | -3.6 | -3.5 |

It is applied with zero phase, limited to +-20 dB, held flat outside 63 Hz-8 kHz.

## What the numbers say about these files

Each note's distance from Iowa's balance: the rms, over the third-octave bands from 200 Hz to
8 kHz that hold a partial, of the level differences, the note's own level removed
(`listen.json`).

| note | 2 model | 3 curve | 4 as Iowa | 5 Iowa as model | 6 body v2 | 7 v2 curve |
|---|---|---|---|---|---|---|
| a2_sulC | 6.8 | 3.5 | 0.9 | 6.0 | 7.2 | 4.0 |
| e3_sulG | 8.9 | 5.0 | 1.6 | 7.7 | 9.5 | 4.9 |
| open_d | 10.5 | 6.9 | 3.4 | 7.8 | 8.5 | 5.7 |
| b3_sulD | 6.4 | 5.6 | 2.5 | 5.5 | 5.0 | 5.1 |

For scale: the Philharmonia's cello is a median 5.2 dB from Iowa's on the same measure.

The swap is not exact on the open D (3.4 dB left): the model's hole at 300-320 Hz is deeper than
the 20 dB the filter is allowed. Its file 4 still has too little below 500 Hz.

## The corrected body (files 6, 7)

Set at runtime by `scripts/strings/fable_cello_probe.py` (variant `v2`), no default changed:
- the wolf mode's peak at the bridge at -25.0 dB re 1 m/(s N) (Zhang & Woodhouse 2014, Table II,
  the cello held by a player), where the defaults give -11.9 dB; the mode's mass becomes 0.304 kg;
- the bridge top's mass 4.5 g (read off the admittance above the bridge's resonance in Zhang &
  Woodhouse 2014 Fig. 6 and Mansour 2016 Fig. 2.13a: 4-5.7 g), where the defaults have 16 g;
- no wolf eliminator; A0's mode kept as it is;
- the radiation law refitted to Iowa's mf notes (53 notes).
The in-situ tuning by the bow was off for these notes, so their pitch can sit a few cents away.

## To make them again

```sh
cd "D:/Claude Code Projects/Tutti-cello"
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=.
.venv/Scripts/python.exe scripts/strings/fable_cello_probe.py v0 all     # ~3 min, cached
.venv/Scripts/python.exe scripts/strings/fable_cello_probe.py v2 all     # ~3 min, cached
.venv/Scripts/python.exe scripts/strings/fable_cello_source.py --variants v0 --png
.venv/Scripts/python.exe scripts/strings/fable_cello_source.py --variants v2
.venv/Scripts/python.exe scripts/strings/fable_cello_listen.py
```
