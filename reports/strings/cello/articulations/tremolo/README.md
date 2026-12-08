# Cello tremolo: listen (step 2)

All files are -20 LUFS, dry, seed 7. `model_*` are invented phrases on our cello; `real_*` are the
Philharmonia cellist's tremolo phrases (his only tremolo files: one at mp, five at ff).

| file | what |
|---|---|
| `model_tremolo_ff.wav` | G2 D3 A3 E4 D4 A3 D3 G2, unmeasured tremolo, ff |
| `model_tremolo_mp.wav` | the same at mp |
| `model_ordinary_ff.wav` | the same notes bowed normally, ff (what the tremolo darkens / roughens from) |
| `real_tremolo_C2_mezzo-piano.wav` | his mp phrase |
| `real_tremolo_{C3,G2,D4}_fortissimo.wav` | three of his ff phrases |

**Listen for:**
- the stroke rate against his;
- how much rougher and darker the tremolo is than the ordinary take, and whether that change
  matches the change from his ordinary notes to his tremolo.

**What changed from the violin's tremolo** (`cello.PROFILE`):
- The rate is his: 11.75 strokes a second at mp, 12.56 at ff. The mp figure rests on one phrase.
- The force is x 0.6 the note's (the violin's x 3).

**Against his ordinary notes at the same pitches** (66 pairs):

| | his tremolo | ours |
|---|---|---|
| floor between the harmonics | +20.0 dB | +21.2 |
| h1 | -2.97 dB | -3.05 |
| centroid | x 1.29 | x 1.19 |
| swing | 6.82 dB | 6.87 |

The violin's x 3 gave a floor of +33.6 dB.

**Texture** (rough frames): ours 0.62-0.80, his 0.70-0.95.
