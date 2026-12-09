# Cello con sordino: listen (step 4)

All files are -20 LUFS, dry, seed 7. The phrase is the C-major line, slurred in pairs.

| file | what |
|---|---|
| `listen/model_open_f.wav` / `listen/model_muted_f.wav` | the phrase at f, without and with the mute |
| `listen/model_open_p.wav` / `listen/model_muted_p.wav` | the same at p |
| `listen/real_con-sord_C2_{forte,piano}.wav` | the Philharmonia cellist's con sordino phrases (his only two) |

Each pair is loudness-matched, so the mute's loss of level is gone. **Listen for the colour:** veiled,
nasal, the presence (2-2.5 kHz) taken out.

**The mute** (`cello.MUTE_KG` 2 g, `MUTE_F_HZ` 2.8 kHz, `MUTE_Q` 6): the violin's model, a mass on a
compliant clip on the bridge's top (`body.with_mute`).
- Fitted through the body (`scripts/strings/cello_mute.py`, `fit.json`) to his con sordino notes against
  his ordinary ones: 42 notes cut from the two phrases, in third octaves, both relative to 400-1250 Hz.
- Rms 1.78 dB over 630 Hz - 8 kHz. Without a mute it is 2.72; a rigid mass gives 2.92 or more.
- The optimum is shallow: 1.5-2 g, 2.5-2.8 kHz, Q 6-9 all score within 0.05 dB.
- 2 g is a fit, not a maker's weight (design: fitted).

**On the renders** (muted re open, third octaves re 400-1250 Hz, dB):

| band (Hz) | 1250 | 1600 | 2000 | 2500 | 3150 | 4000 | 5000 | 6300 | 8000 |
|---|---|---|---|---|---|---|---|---|---|
| his | -0.2 | +0.7 | -4.5 | -4.4 | +2.2 | +1.9 | +4.3 | +3.7 | +2.6 |
| ours, f | -1.3 | -2.5 | -3.0 | -5.5 | +1.1 | +2.2 | +1.3 | +1.0 | +0.7 |
| ours, p | -1.1 | -2.5 | -3.0 | -5.3 | +0.9 | +2.2 | +1.5 | +1.0 | +0.8 |

- The dip is his, a little lower (ours starts at 1.6 kHz).
- His 5-8 kHz rise is ours at a third of the size. No clip on the bridge gives it. It is likely how he
  bows muted (nearer the bridge, to get the sound back), not the mute itself; not fitted.
