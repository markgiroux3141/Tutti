# Cello pizzicato: listen (step 6)

All files are -20 LUFS, dry, seed 7.

| file | what |
|---|---|
| `listen/model_walking_mf.wav` | a walking line in C, quarters at 100 bpm, mf |
| `listen/model_melody_p.wav` | a slower melody in G / D at p |
| `listen/model_left_hand.wav` | left-hand pizzicato (+) on open strings between bowed notes |
| `listen/real_pizz-normal_C2_{piano,fortissimo}.wav` | the Philharmonia cellist's two pizzicato phrases (a melody C2-A3) |

**Listen for:** the pluck's attack (its snap and brightness) and how long each note rings.

**Measured against him** (`scripts/strings/cello_pizz_phil.py`: his phrases' own pitches at his
spacing, note by note, ours minus his, medians):

| | first 100 ms shape, rms 630 Hz-8 kHz | 6.3 / 8 kHz | level 0.3 s after the peak | 0.6 s |
|---|---|---|---|---|
| ff (23 notes) | 4.7 dB | -9.0 / -9.2 dB | +11.2 dB (his -22.7) | +20.6 dB (his -37.5) |
| p (24 notes) | 6.9 dB | -12.2 / -16.8 dB | +6.8 dB (his -19.1) | +8.9 dB (his -29.4) |

- **The top** (6-8 kHz) is dark. The pluck's place (0.09-0.16 m) and its fingertip's slip (0.8-1.6 ms)
  don't reach it; each moves 1.6-3 kHz first. It is likely the real fingertip's click as it leaves the
  string, which the model doesn't make. Not refitted.
- **The ring** lasts about twice his. His notes fall ~60 dB/s, the same as his spiccato's tails. On Iowa's
  single notes ours ring x 1.35 (open) and x 1.68 (stopped) in T20. Our spiccato and staccato tails share
  this. The cause is the free string's loss: the finger's damping (stopped notes) or the string's own
  loss (all). Either moves the bowed tone, so it is the user's call.

**Left-hand pizzicato** (the violin's `lh_pizz`, `LH_PIZZ_FORCE` 0.6 provisional): the open strings
plucked by the left hand ring as plucks, the bowed notes between them in Helmholtz. Neither reference set
records one.

The older folder `reports/strings/cello/pizz/listen/` (open strings, the walking line, a pp -> ff
ladder, Iowa's C string) is still unheard too.
