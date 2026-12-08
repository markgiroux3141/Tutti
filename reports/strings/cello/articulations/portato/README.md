# Cello portato / louré: listen (step 2)

All files are -20 LUFS, dry, seed 7.

| file | what |
|---|---|
| `model_portato.wav` | the C-major phrase, dots under slurs of four (a louré) |
| `model_legato.wav` | the same slurs without dots |

The Philharmonia cellist has no portato files, so there is no real file here.

**Listen for:**
- each dotted note set apart by a swell and ebb of the bow, the bow not stopping;
- no tick at the slurs' changes.

**The louré is the violin's:** the bow slows to 0.8 of its speed at each dot (`PORTATO_MIN_SPEED`,
your call on the violin, session 17). It plays 12 of 14 notes in Helmholtz; the legato take plays
13 of 14. The slur's last dot now restarts from rest (`REST_TURN_ATTACK`, as the staccato).
Texture: 0.28 rough frames, the legato take 0.36.
