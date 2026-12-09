# Cello natural harmonics: listen (step 4)

All files are -20 LUFS, dry, seed 7.

| file | what |
|---|---|
| `listen/model_natural.wav` | natural harmonics: C3, G3, D4, A4 (each string's octave), G4 (the G's 4th partial), E5, A5 (the A's 3rd and 4th) |
| `listen/real_harmonic_*.wav` | the Philharmonia cellist's harmonics (C4, E4, A4, E5, A5; mf) |

**Listen for:**
- each harmonic speaking at its pitch, pure;
- no growl of the open string under it.

**The baseline's "C3 and G3 don't speak" was the measure, not the cello.**
- The spectra show both clean: the open string's fundamental is 74-84 dB down, the odd partials 59-64
  dB down.
- `philharmonia.harmonicity` read them in 0.1 s windows. That window smears each partial over ±20 Hz,
  wider than the ±3 % band (±3.9 Hz at C3).
- For the cello the window is now at least 100 periods (`ANALYSIS["cello"].harm_cycles`). The violin
  is unchanged.
- With it, every natural harmonic speaks: 100 % of windows (E5 88 %).
- His own figure, re-measured the same way, is 89.6 % (77.1 % before).
- His harmonics against his ordinary notes: centroid x 0.86.

**Not built here:** artificial harmonics. The cello's need the thumb (stopped two octaves under,
touched a fourth above); the baseline's speak, but at a violinist's stretch.
