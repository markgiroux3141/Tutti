# Cello staccato: listen (step 2)

All files are -20 LUFS, dry, seed 7.

| file | what |
|---|---|
| `model_staccato.wav` | the C-major phrase in staccato eighths, each its own bow, 0.44 s apart (his spacing), mf |
| `model_detache.wav` | the same unmarked, 0.54 s apart (his détaché) |
| `real_staccato_{C3,G2,D4,A3}_mezzo-forte.wav` | his staccato phrases |
| `real_detache_C3_mezzo-forte.wav` | his détaché |

**Listen for:**
- the length of each note and how it stops;
- what rings between the notes;
- the start of each stroke.

**What changed from the violin's staccato** (`cello.PROFILE`):
- **The bow's stop** takes 0.15 s (the violin's 0.1). The envelope's error against his (peak to the
  next note) went from 3.35 to 3.01 dB.
- **Each stroke starts from rest** as an attack at the cello's acceleration (`REST_TURN_ATTACK`). Before,
  it went through the legato bow change at the violinists' 7.6 m/s^2. Strokes in Helmholtz (8 notes x 6
  strokes) went from a median of 0.17 to 1.0, and this phrase from 2 to 14 of 14 notes.

**A known miss:** the open strings ring after the stop.
- Ours is -15 to -20 dB at the next note; his is -24 to -34.
- In the model the resting bow damps too little: the hair is a lossless spring.
- Damping it would change the bow on every note, so that is your call.
- It is also why our texture is rougher: 0.49 rough frames against his 0.17-0.34.
