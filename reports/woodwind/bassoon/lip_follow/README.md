# The lip that follows the reed (2026-12-10 / 11)

The user's idea: "when we have soft lips pushing on the reed, does the lip pressure persist and damp
the reed through it's entire motion? ... the lips will move as well to follow the reed, always
touching it and damping it throughout it's entire motion. There might even be some other interesting
dynamics to do with the inertia of the lips and the interplay of that and the intertia of the reed."

The record is [docs/woodwind/double_reed/LEDGER.md](../../../../docs/woodwind/double_reed/LEDGER.md),
rows B-195 to B-204. The tool is
[scripts/woodwind/bassoon_lip_follow.py](../../../../scripts/woodwind/bassoon_lip_follow.py) (a
wrapper; the deep reed's engine is untouched). Nothing here is a default.

## What was found

1. **The model's lip followed the blade but damped nothing** (B-195). It is a spring glued to the
   blade, with no loss and no inertia on the blade. A measured human lip's damping (Gazengel et al.
   2007, Table 1, on a clarinet mouthpiece) spread over an 8 mm pad is 20-100 x the reed's whole own
   loss.
2. **Laid on the blade, that damping makes the reed two-rate** (B-197): 1.9-3.3 x stiffer for fast
   motion than for slow, a small lag, and the reed's 2 kHz resonance gone. This is the reed lab's
   unsourced design, from a sourced value. It overturns V8's "no sourced lip makes the shell
   two-rate" (B-069: V8 put the lip's mass behind a cushion).
3. **At the old embouchures it doesn't play** (B-198): silent at the ff lip forces, octaves at the
   pp ones. Grothe's artificial-mouth lip forces don't fit a damped lip.
4. **The control the top's hunt lacked** (B-202): the bare reed's 4-8 kHz excess over TinySOL falls
   4-13 dB when the lip's force rises from Grothe's ff value (0.17-0.58 N on C2 / E2) to 3-4.7 N.
5. **Where the damped lip sits is the lever** (B-203). With the pad 3-11 mm behind the tip (the
   first try was 6-14 mm) every note's 4-8 kHz lands within +8 dB of TinySOL's ff, in tune:

   | note | lip force, breath | cents | 1.4-2 k | 2-4 k | 4-8 k | 8-16 k | the old ff's 4-8 k |
   |---|---|---|---|---|---|---|---|
   | C2 | 3 N, 3 kPa | -6 | -4.6 | -8.8 | **+2.9** | -4.2 | +22.2 |
   | E2 | 3 N, 4 kPa | -3 | -2.9 | -1.0 | **+7.9** | +3.4 | +25.8 |
   | G2 | 4.7 N, 4 kPa | -15 | -6.3 | -5.8 | **+0.8** | -10.8 | +12.3 (its octave) |
   | C3 | 4 N, 4 kPa | -7 | -14.4 | -0.5 | **-0.1** | -6.3 | +17.3 |
   | D3 | 5 N, 4 kPa | -10 | -10.0 | +3.3 | **+1.7** | -8.0 | +17.2 |

   (dB over TinySOL's ff, the sustain's partials per band re < 500 Hz.) On E2 the excess goes +16,
   +15, +8, 0 dB as the pad moves from 6 to 1.5 mm behind the tip, and the note softens and darkens.
6. **The pp** (B-201, B-204): with that lip at each note's pp force, five of five tongued pp notes
   hold (the bare reed 1 of 5), four within 11 c, 8-40 dB darker than the soft seal's above 4 kHz.
   C3 doesn't shut and sits 11-17 dB under its louder notes. From a gentle start the onset is still a
   jump.
7. **The lip's inertia** (B-197, B-200): alone it puts lightly damped resonances at 125-545 Hz;
   with the damping it moves the bands 1-3 dB and flattens the pitch. Not a lever on the top.
8. **A lip that can let go** (B-196): at ff the glued lip pulls the blade back (up to 3.8 x its rest
   force on C2); a one-way lip changes no band by more than 1 dB on E2.

## What is not shown

- The notes in 5 are soft to medium: 5-13 dB under the bare reed's loud ones, with the 1-2 kHz
  formant 8-14 dB under TinySOL's ff on C3, G2, D3. A loud note with a damped lip is not built.
- 2-8 kHz at pp is still +4..+22 dB over TinySOL's pp; E2's pp is bright throughout; D3 is flat.
- One run each; no seeds, no phrases, no slurs. Tongued 1.5 s notes.
- The pad's values are a clarinet player's lip spread over a guessed 8 mm; only the damping's place
  was moved (the static lip stayed at Grothe's 10.75 mm).
- No per-file verdict on the clips is recorded. The user on the result (2026-12-11): "this is extremely promising, definitely the best result yet".

Next, by the user's order (more notes sounding, then the ff's mids):
[docs/woodwind/BASSOON_LIP_HANDOFF.md](../../../../docs/woodwind/BASSOON_LIP_HANDOFF.md).

## Listening (`listen/<note>/`, all at -20 LUFS)

Our clips lose their first 60 ms (the simulation's start click, a known fault) with a 20 ms fade-in.

| file | what |
|---|---|
| `1_old_ff.wav` | the reed as it was, at the standard ff (G2's is its octave) |
| `2_firm_lip_no_damping.wav` | the same reed at a firm lip (3-4.7 N), no damping |
| `3_damped_lip_6mm.wav` | the measured lip's damping 6-14 mm behind the tip (C2, E2, C3, D3) |
| `4_damped_lip_3mm.wav` | the same damping 3-11 mm behind the tip: the table above |
| `5_damped_lip_1.5mm.wav` | 1.5-9.5 mm behind the tip (E2, C3): darker and softer, flat |
| `6_damped_lip_3mm_soft.wav` | the lip of 4 at the pp lip force and a low breath |
| `7_TinySOL_ff.wav`, `8_TinySOL_pp.wav` | the players |

Which run each is (lip force, breath; the sources are in `onset/<note>/` and `round2/<note>/`):

| note | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|
| C2 | 3 N, 3 kPa | 3 N, 3 kPa | 3 N, 3 kPa | | 4.01 N, 2.4 kPa |
| E2 | 4.24 N, 4 kPa | 3 N, 4 kPa | 3 N, 4 kPa | 3 N, 3.5 kPa | 4.24 N, 2.2 kPa |
| G2 | 4.7 N, 4 kPa | | 4.7 N, 4 kPa | | 5.10 N, 2 kPa |
| C3 | 3 N, 5 kPa | 3 N, 4 kPa | 4 N, 4 kPa | 4 N, 4 kPa | 6.02 N, 1.6 kPa |
| D3 | 4 N, 5 kPa | 4 N, 5 kPa | 5 N, 4 kPa | | 5.38 N, 1.9 kPa |

All tongued, 1.5 s, the damping 1.4e5 Pa s/m (Gazengel's middle lip over the pad).

The describer's screen (`scripts/woodwind/sound_describe.py listen/<note> --midi <n>`; it can't judge
C2 / E2, where it calls TinySOL "below" too):

- G2: `2` is a run of squeaks, not a clean note; `4` and `6` are the note (`4` speaks late, 0.31 s).
- C3: `1` squeaks for 0.34 s, `2` starts on its octave; `3` to `6` are the note from 0.03-0.10 s.
- D3: `2` is "in-between"; `4` warbles for 0.44 s, then the note; `3` and `6` are the note.
- E2: `3` holds the octave for 0.34 s inside the note.

## Files

- `linear_E2_ff.json`, `linear_E2_pp.json`: the small-signal response and modes per variant.
- `lipD_<variant>_<note>_pp.npz`: the response for the HB tools.
- `round2.json`, `round2/`: weaker pads at the standard pp / ff (B-199).
- `onset.json`, `onset/`: every breath ladder (keys `<note>:<variant>`), one clip per whole note.
- `smoke.json`, `smoke/`: the one-way lip on E2 (B-196).
- `logs/`: each batch's printed table.
