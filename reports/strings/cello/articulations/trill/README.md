# Cello trills: listen (step 2)

All files are -20 LUFS, dry, seed 7.

| file | what |
|---|---|
| `model_trills.wav` | at mp, ending on a held C3: F#2 (whole tone), D3, E3 to F3 (half), G3, A3 to Bb3 (half), G4 |
| `real_major-trill_*`, `real_minor-trill_F3_*` | the Philharmonia cellist's trills (1 s each; F#2 at p) |

**Listen for:**
- the trill's speed;
- how clean each change of note is (the finger's hammer and lift);
- the low F#2: the two notes are only ~5 Hz apart there.

**The fit:** `TRILL_RATE` 14.0 notes a second.
- His 18 readable trills: median 13.98 (quartiles 13.44-15.24).
- Ours reads 13.72 on 13 notes.

**A known difference:** his notes change over ~14 ms, ours over ~8 ms.
- The finger's closing and opening times set ours. Every note change shares them, so a refit would
  move the tone everywhere. That is your call.

**Texture** (rough frames): ours 0.49, his 0.57-0.94.
