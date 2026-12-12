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

## The second session (2026-12-11, B-205 to B-214): the range, the loud end, the tube

docs/woodwind/BASSOON_LIP_HANDOFF.md's steps 0-3. In the model, one run a point (tongued, 1.5 s),
unheard; nothing is a default. The pad is B-203's (3-11 mm behind the tip, Gazengel's 1.4e5 Pa s/m)
unless named; `Fx<k>` is the lip's force as a share of the note's pp force.

**What plays.** Every note B♭1-C#4 holds a whole note with the damped lip at Fx0.7-0.9 and 3-4 kPa
(B-206, B-208, B-210). On E2-C#3 the bare reed at the same lip and breath plays the octave or
higher: the pad holds the note. On A#1-D#2 the bare reed plays the note 10-31 c sharp with 4-8 kHz
at +11..+25 dB over TinySOL's ff, and the pad takes 7-21 dB off it.

**What tunes it.** Not the lip's force or the pad's damping (B-207: a little firmer is the octave
or the reed held shut). The pitch follows the tube's peak: the pull (played minus peak) changes by
a median 4 c between tubes (B-209; the bare reed's moved 40 c), so the tube's fit to played pitch
(`scripts/woodwind/bassoon_lip_tune.py`) converges in one round.

| tube | what it is | in tune (15 c) | tone |
|---|---|---|---|
| main | the Petersen fit | 10 of 20 (the best embouchure a note) | the reference of B-203 |
| tuned | `config/woodwind/bassoon_tuned.json` (fitted to the bare reed at ff) | 11 of 20; D3's loud note meets the ff target | chimneys on: 2-4 kHz 7-25 dB under TinySOL's ff at medium |
| `lip-r1` | refitted to the damped lip inside the replica's bounds (B-213) | 12 of 20 at one embouchure each | within 2-5 dB of the tuned tube's |
| `lip-s2` | the same with Petersen's measured holes freed (B-214; design: optimized) | **23 of 28** (19 of 20 low, 4 of 8 above on a coarse grid) | 6-10 dB darker at 4-8 kHz |

**The table on `lip-s2`** (the pick: lip force share, kPa, cents; level in the runs' dB):

| note | lip, kPa | cents | level | note | lip, kPa | cents | level |
|---|---|---|---|---|---|---|---|
| A#1 | Fx0.9, 4 | **-23** | -20.1 | C3 | Fx0.8, 3 | +4 | -23.3 |
| B1 | Fx0.7, 3 | -4 | -22.5 | C#3 | Fx0.8, 4 | -3 | -15.7 |
| C2 | Fx0.8, 3 | +2 | -19.5 | D3 | Fx0.75, 4 | +2 | -19.1 |
| C#2 | Fx0.8, 3.5 | +3 | -18.1 | D#3 | Fx0.75, 4 | +3 | -14.7 |
| D2 | Fx0.8, 4.5 | +6 | -15.0 | E3 | Fx0.8, 4.5 | +4 | -19.6 |
| D#2 | Fx0.8, 4 | -1 | -16.3 | F3 | Fx0.75, 4 | +3 | -16.3 |
| E2 | Fx0.9, 3 | -10 | -19.1 | F#3 | Fx0.7, 4 | -8 | -17.8 |
| F2 | Fx0.8, 3.5 | +1 | -16.0 | G3 | Fx0.7, 4 | -11 | -16.9 |
| F#2 | Fx0.8, 3 | -2 | -19.3 | G#3 | Fx0.8, 4 | **-17** | -21.5 |
| G2 | Fx0.8, 3 | -3 | -16.3 | A3 | Fx0.8, 4 | +8 | -22.5 |
| G#2 | Fx0.8, 4 | -5 | -20.4 | A#3 | Fx0.8, 4 | +14 | -19.9 |
| A2 | Fx0.9, 4 | -13 | -20.4 | B3 | Fx0.8, 4 | **+20** | -27.3 |
| A#2 | Fx0.75, 3 | -2 | -17.9 | C4 | Fx0.8, 4 | **-17** | -23.8 |
| B2 | Fx0.8, 3.5 | -1 | -24.1 | C#4 | Fx0.9, 4 | **+20** | -23.7 |

**What doesn't, and why.**

- **A#1**: 23-30 c flat at every lip and breath on every tube. Its peak is that flat; all holes are
  closed, so only the bore's length moves it, and the fit has no lever for that.
- **G#3, B3, C4, C#4**: 17-20 c off, each between two grid points 60-80 c apart (0.1 of lip force).
  Not trimmed.
- **B1, C2**: one in-tune point each; 0.5 kPa more is the octave, 0.5 kPa less silence.
- **G#2**: a 0.2-0.4 s squeak before the note at every breath tried.
- From C3 up the pitch moves 40-50 c per kPa of breath, so a note is in tune only where lip and
  breath move together.

**The loud end** (the target: 1-1.4 and 1.4-2 kHz within 4 dB of TinySOL's ff, 2-4 and 4-8 kHz no
more than +6 dB, 15 c, 6 dB over the damped lip's pp). More breath under a looser lip (B-211), then
the pad's place x damping x force x breath (B-212):

- **D3 (the tuned tube) meets it at five points**: Fx0.75 at 4-4.25 kPa and Fx0.6 at 5.5-6 kPa, -12
  to +5 c, 7-10 dB over its pp. Its bare control at Fx0.6, 6 kPa is 40 c flat with 2-4 / 4-8 / 8-16
  kHz at +12 / +9 / +16 dB.
- **C3 (main's tube)**: `pad6-14_c3.1e5_F3` at 5 kPa, +1 c, 14.5 dB over its pp, the mids -3.1 /
  -3.7 dB, 2-4 kHz +8.2 dB (2.2 dB past the mark). The pad keeps the bare reed's mids and takes
  5 / 11 / 8 dB off 2-4 / 4-8 / 8-16 kHz. Over its 38 whole notes 1.4-2 kHz and 2-4 kHz trade along
  one line: the pad's place and damping are one dial.
- **G2 (the tuned tube)**: F3 at 5 kPa, +2 c, 7.8 dB over its pp, 1-1.4 kHz -7.2 dB (3.2 dB past
  the mark).
- On `lip-s2` the same embouchures are darker: D3's loud note is 4.2 dB from the mark (1-1.4 kHz
  -8.2, 4-8 kHz -14.2 dB).
- The breath has a ceiling: one step above the loud note the padded reed is blown shut.

**The pp on `lip-s2`**: C3 1.6 kPa -2 c, D3 2.2 kPa +0 c, G2 2.0 kPa +5 c, at -30.8 / -25.7 / -21.3
dB; 2-8 kHz +5 / +10 / +11 dB over TinySOL's pp at worst (B-204: +13..+22). pp to loud in tune:
C3 12.4, D3 9.3, G2 8.1 dB (TinySOL 17.3).

**Listening** (`listen_range/<note>/`, -20 LUFS, ours without the first 60 ms; README.txt there
lists each clip's source and describer screen):

- every note: `1_TinySOL_ff`, `2_damped_lip_medium` (on `lip-s2`, the table above), `3_TinySOL_pp`;
- C3, G2, D3 also: `4_old_ff` (B-203's), `5_damped_lip_loud_tuned_tube` (C3: `_main_tube`),
  `6_damped_lip_loud` (on `lip-s2`), `7_damped_lip_pp`, `8_no_damping_same_lip_as_6` (D3 only),
  `9_damped_lip_medium_inbounds_tube` (`lip-r1`).
- The describer reads G2 and up as the note; everything under G2 as "below", TinySOL's included.
  G#2's clip starts with a 0.38 s squeak; C3's `6` with 0.4 s of warble; D3's `8` is "in-between".

**Speed.** A run is ~4 min alone; a round of 14 on 8 cores ~4.7 min on cached reed builds, 10-12
min when each lip force needs a new build. B-205 made the wrapper 1.8 x faster with identical
audio (the pad's log every 8th step, SciPy's LU without input checks). (The Python loop's times:
see the next section.)

## The loop in Rust (2026-12-11, B-215): the same notes ~15 x faster, and a run is one draw

The user: "let's do the rust port at least to the state where our experimentation gets cheaper".
`crates/tutti-woodwind/src/shell.rs` steps the reduced reed with the pad and the tube
(`tutti/woodwind/depth/shell_rust.py` packs a built reed; the builds stay in Python);
`bassoon_lip_follow.py --engine rust` is the default, `--engine python` the reference. No physics
and no default changed.

| a 1.5 s tongued note, 8 cores | Python loop | Rust loop |
|---|---|---|
| alone, reed cached | 148 s | 8.4 s (the loop 5-7 s) |
| alone, a new lip force (a reed build, ~12.5 s) | 148 s + the build | 21 s |
| in a batch of 8, per run | 20-25 s | 1.3-1.8 s |

**Agreement.** Step for step to round-off (1e-9 from the reference's state; 8e-13 over 6000 steps
on the real reed). Whole notes: a seeded sample of 100 of the 1005 stored Python runs, each run
three times in Rust (`agree --sample 100 --draws 3`, `agree.json`):

- 79 rows are one state in all three draws, and all 79 are Python's state; over them the pitch
  differs by a median 2e-4 c (95 % 0.8 c), the level by 0.002 dB, the worst band by 0.0 dB (95 %
  1.5 dB);
- 21 rows are in more than one state within Rust's own draws (9 of 18 bare rows, 9 of 77 padded,
  3 of 5 with the whole lip damped).

**A tongued run is one draw.** The k-th draw's breath is x (1 + k e-13), what round-off does. Two
runs of one engine (Python against Python too) agree to 1e-12 until the tongue lets go, differ by
1e-3 within 0.5-3 ms and by order one at ~20 ms: the start is thrown differently, and a point
with two states (note / octave / silent) keeps the one it lands in. A steady padded note comes
back to the same pitch to 1e-5 c. So the tables above, one run a point, hold where the point is
steady, and every boundary in them (a note's window, the octave 0.5 kPa above) is where it is
not. `steady` draws any point several times (`steady.json`):

- `listen_range/`'s 41 points, eight draws each: 40 a whole note every time, 38 at one pitch to
  0.1 c. C#2's pick is a whole note at -35.6..+3.4 c (two pitches); C3's loud note on main's tube
  (`5_...`) breaks to the octave once in eight.
- In the stored grid: D3 `pad6-14_c3.1e5_Fx0.6` at 6 kPa on the tuned tube (the octave in 1 of
  3), G2, B1, F#2 at Fx0.9 and 4 kPa.

Not ported: the lip as a body, the film, the wall shunt (refused), the soft-seal `run` path
(Python). Not built: the lip's force as a run-time input (a force is a reed build), so still no
crescendo inside a note, slur or phrase.

## Files

- the Rust loop (B-215): `agree.json` (the sample's rows, Python's state and each Rust draw's),
  `steady.json` (points drawn several times, keys `<note>[@<tube>]:<variant>@<breath Pa>`).
- second session: `tubes/lip-*.json` (the refitted tubes: spec, embouchures, fit), `tubes/loop_*.json`,
  `pull.json` (B-209), `picks_lip-s2.json`, `picks_listen_range.json`, `refs/<note>/TinySOL_*.wav`,
  `listen_range/`, `logs/s*.log`; `onset.json` keys `<note>[@<tube>]:<variant>`, clips in
  `onset/<note>[_<tube>]/`.

- `linear_E2_ff.json`, `linear_E2_pp.json`: the small-signal response and modes per variant.
- `lipD_<variant>_<note>_pp.npz`: the response for the HB tools.
- `round2.json`, `round2/`: weaker pads at the standard pp / ff (B-199).
- `onset.json`, `onset/`: every breath ladder (keys `<note>:<variant>`), one clip per whole note.
- `smoke.json`, `smoke/`: the one-way lip on E2 (B-196).
- `logs/`: each batch's printed table.
