# Cello spiccato, sautillé, ricochet: listen (step 5)

All files are -20 LUFS, dry, seed 7, mf.

| file | what |
|---|---|
| `listen/model_spiccato_repeated.wav` | repeated eighths at his spacing (0.41 s): D3, A3, G2, D3, four each |
| `listen/model_spiccato.wav` | the C-major line in spiccato eighths |
| `listen/model_sautille.wav` | sixteenths at 96 bpm (6.4 a second), the line twice |
| `listen/model_ricochet.wav` | ricochet, four notes a throw at 4 a beat |
| `listen/real_spiccato_{C2,D3,A3,A4}_mezzo-forte.wav` | the Philharmonia cellist's spiccato: chromatic wedges from the named note, 0.41 s apart |
| `ab/*_A_peak2.wav` / `ab/*_B_peak1.wav` | the same takes, A as adopted, B with half the landing force |

**Listen for:** short, light strokes, the bow leaving the string. Is A scratchy beside him, and is B
better or too soft?

**The bow** is the cello's (80 g, sourced), with its balance, inertia and hair tension the violin bow's
scaled (provisional). Its bounce is ~11 % under the violin bow's. The strokes land 0.26 m from the frog
(the rule's new floor; faster notes move toward the tip). Measured on 8 of his pitches:
- the attack is 52 ms (his 57);
- each contact is 59 ms (Askenfelt & Guettler's 40-60);
- the colour against the ordinary note is x 0.93 (his x 0.925).

**A against B** (the floor between the harmonics re the harmonics: his spiccato -39.6 dB, quartiles
-47 to -28):

| | floor | attack | envelope rms vs his |
|---|---|---|---|
| A, the landing 2 x the sustained force (Demoucron's violin sautillé) | -25.7 dB | 52 ms | 6.7 dB |
| B, 1 x | -33.9 dB | 65 ms | 8.5 dB |

B is 8 dB cleaner but its attack is slower than his. A stays the default until you've heard them.
`ab/` has no ricochet B: ricochet doesn't use this force.

**Known misses:**
- **The tail.** After the bow leaves, the string rings on: -13 dB at the next note, his -26. Our
  staccato has the same excess. The free string decays too slowly, stopped notes worst: plucked, our
  stopped notes ring x 2.1 Iowa's T20. Step 6 refits this (the finger's damping), which moves the tone.
- **Ricochet:** every bounce classifies raucous, and 3 of 16 notes get no contact.
- **Sautillé** at 6.4 a second: mostly raucous or multiple slipping.
