# Cello sul tasto, sul ponticello, flautando: listen (step 4)

All files are -20 LUFS, dry, seed 7. The phrase is the C-major line, slurred in pairs.

| file | what |
|---|---|
| `model_ordinary_p.wav` / `model_tasto_p.wav` / `model_flautando_p.wav` | at p: ordinary, sul tasto, flautando |
| `model_ordinary_ff.wav` / `model_ponticello_ff.wav` | at ff: ordinary, sul ponticello |
| `real_sul-tasto_{C2,C5}_piano.wav` | the Philharmonia cellist's sul tasto phrases (C2 is the melody his colour files share) |
| `real_sul-ponticello_C2_fortissimo.wav` | his only sul ponticello phrase |

**Listen for:**
- tasto: softer-edged and veiled, not duller in pitch;
- ponticello: glassy, the upper partials over a thin fundamental;
- flautando: light, airy, flute-like.

**The fits** (`cello.PROFILE`; `cello_articulations.py notes` at his pitches and dynamics, against his
own ordinary notes, `colour.json`):

| | centroid | h1 | floor between the harmonics |
|---|---|---|---|
| **sul tasto**, 0.11 m (the fingerboard's end) | x 0.98 | +0.19 dB | +5.2 dB |
| his (2 phrases, p): median (quartiles) | x 1.05 (0.92-1.18) | -0.58 dB | +2.5 dB (-0.2 to 5.9) |
| **sul ponticello**, 6 mm, the note's force | x 1.51 | -18.2 dB | +0.3 dB |
| his (1 phrase, ff): median (quartiles) | x 1.79 (1.40-2.34) | -12.6 dB (-26.7 to -5.5) | +2.5 dB (-0.2 to 7.6) |
| **flautando**, at the tasto distance (the violin's force x 0.5, speed x 1.5) | x 0.93 | +0.48 dB | -3.3 dB |

All of the tasto and ponticello figures sit inside his quartiles. The violin's distances got:
- tasto at 62 mm: x 1.00 and floor -2.6 dB, no darker than ordinary (the cello's ordinary place is
  72 mm);
- ponticello at 8 mm with force x 2: x 1.31, darker than his.

He has no flautando file.

**Motion:**
- Ponticello's notes all slip more than once a period. That is the nature of the stroke near the bridge,
  and his has the same upper-partial sound.
- Flautando: 6 of 14 notes in Helmholtz (the light, fast bow).
- Tasto: 14 of 14.
