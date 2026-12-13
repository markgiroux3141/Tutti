# The lip that follows the reed (2026-12-10 / 11)

The user's idea: "when we have soft lips pushing on the reed, does the lip pressure persist and damp
the reed through it's entire motion? ... the lips will move as well to follow the reed, always
touching it and damping it throughout it's entire motion. There might even be some other interesting
dynamics to do with the inertia of the lips and the interplay of that and the intertia of the reed."

The record is [docs/woodwind/double_reed/LEDGER.md](../../../../docs/woodwind/double_reed/LEDGER.md),
rows B-195 to B-224 (the first session's B-195 to B-204 first; later sessions below). The tool is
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

## The third session (2026-12-11, B-216 to B-220): the top back, the map with draws, the dynamics in tune

The user: "commit and go ahead with 2 and 3" (the map of lip x breath per note with draws; the
loosened tube's lost top). The tool is
[scripts/woodwind/bassoon_lip_map.py](../../../../scripts/woodwind/bassoon_lip_map.py); every point
counted below is three tongued draws in Rust. In the model, unheard, nothing a default.

### What cost the top (B-216), and the tubes that keep it (B-217, B-220)

`lip-s2` with one group of its changes put back to `lip-r1`'s (`tubes/lip-h1..h8.json`), five notes
(D3, G2, C3, F2, A#2) at one embouchure each, the mean of ours minus TinySOL's ff:

| tube | 1-1.4 k | 1.4-2 k | 2-4 k | 4-8 k | 8-16 k |
|---|---|---|---|---|---|
| tuned (main's bounds) | -6.8 | -6.5 | -7.5 | **-3.4** | -9.1 |
| `lip-r1` | -7.5 | -7.9 | -7.0 | **-4.4** | -9.6 |
| `lip-s2` (the measured holes freed) | -8.8 | -10.2 | -5.1 | **-10.3** | -1.5 |
| `lip-s2`, the measured holes' chimneys put back (h7) | | | | **-4.4** | |
| `lip-t2` (refitted, those chimneys held) | -9.2 | -11.6 | -6.5 | **-3.7** | -1.1 |

Only the measured holes' chimneys matter: the fit had shortened holes 6 and 7's 31 mm closed chimneys
to 17-18 mm. Putting back the radii, the provisional holes, the bocal or the reed seat alone leaves
4-8 kHz at -9.4..-12.6 dB. The reed-seat volume is not a lever at all on this reed (its lump is zero:
the channel and the blades' pumping exceed it).

- **`lip-t2`** (`bassoon_lip_tune.py loop --start lip-r1 ... --hold-chimneys measured`, 38 parameters):
  17 of 20 notes within 15 c at B-213's fixed embouchures (rms 10.0 c), 4-8 kHz back. Out: A#1 -30 c,
  A2 -24 c, E2 (the octave at that embouchure).
- **`lip-u1`** = `lip-t2` with the bell 29.9 mm shorter (a new one-parameter tier, `--tier bell`;
  `bassoon_tuned`'s optional `bell_dl_m`): A#1's peak -27 -> -3 c, played -6..+8 c; nothing else moves.

Both are design: optimized, not replicas.

### The map (B-218)

28 notes x the lip force at 0.4-1.4 of the note's pp force x the breath in 0.5 kPa steps, then every
sounding point twice more, then the points where the pitch crosses zero: 5,190 runs, 2,474 points
(`map/lip-t2.json`). Of 1,198 points drawn three times 1,133 are a whole note at one pitch every
time, 22 land on more than one pitch, 43 are whole in some draws only.

- The lip sets the level (-1.4 to -1.8 dB per +0.1 of the pp force), the breath barely.
- The pitch: below C3 +11 c per +0.1 of lip force, +9 c per kPa; from C3 up +46 c and +48 c.
- A point is **on the line** if its three draws are whole notes at one pitch within 15 c, with no
  fault word and none decaying. **Every note has a line** (392 points, a median 13.5 a note).

The line's range, dB (the widest stretch with no step over 6 dB; TinySOL's pp to ff is 17.3):

| | | | | | | | |
|---|---|---|---|---|---|---|---|
| A#1 9.3 | B1 4.8 | C2 10.5 | C#2 10.7 | D2 5.7 | D#2 9.5 | E2 14.4 | F2 9.5 |
| F#2 10.5 | G2 14.8 | G#2 9.4 | A2 9.0 | A#2 15.0 | B2 11.0 | C3 11.4 | C#3 13.2 |
| D3 15.0 | D#3 12.2 | E3 13.3 | F3 9.9 | F#3 10.4 | G3 7.9 | G#3 7.5 | A3 8.7 |
| A#3 17.7 | B3 9.5 | C4 9.5 | C#4 13.7 | | | | |

**A median 10.4 dB; 22 notes 9 dB or more, 9 notes 12 dB or more.**

- **The law** (392 points, all notes): breath kPa = 8.39 - 5.77 x (lip force / the note's pp force),
  rms 0.72 kPa; level re the note's loudest = 7.03 - 14.21 x the same share, rms 2.1 dB. Soft is a
  firm lip (x 1.0-1.3) at 1.5-2.5 kPa, loud a loose one (x 0.4-0.6) at 4.5-7 kPa.
- **The soft end is a pp**: minus TinySOL's pp at 1-1.4 / 1.4-2 / 2-4 / 4-8 kHz a median -4.2 / -2.6 /
  +1.5 / +5.2 dB. **The loud end is not an ff**: minus TinySOL's ff -3.9 / -8.4 / -7.3 / -7.1 dB, and
  the line is about 7 dB short.
- Short lines: B1 (one diagonal, 4 points), D2 (firm-lip points 11-32 c sharp), G3, G#3, A2 (in tune
  only on firm lips: its peak is 24 c short).
- The describer's "in-between" (h1 10 dB under h2) is not a fault on a bassoon: TinySOL's F#3-A3 have
  h1 14-23 dB under h2. The line's test uses the fault words only.

### The lip's place, the loud end's dial (B-219, a pilot)

The pad's front edge 4.5 and 6 mm behind the tip (3 mm is the standard), on A#1-B2, the lip at 0.4-0.6
of the pp force, 4-7 kPa, three draws: 20-50 c sharper and 2-5 dB louder at the same lip and breath.
The standard pad's loud points sit 8-15 c flat, so these land in tune.

| note | range, standard -> with the place | the loud note minus TinySOL's ff, 1-1.4 / 1.4-2 / 2-4 / 4-8 kHz |
|---|---|---|
| A#1 (`lip-u1`) | 9.3 -> 11.5 | -0.8 / -2.0 / +1.9 / -4.1 |
| C2 | 10.5 -> 12.8 | +5.1 / +2.3 / -1.2 / +10.3 |
| C#2 | 10.7 -> 15.9 | +7.7 / -6.9 / -1.1 / +10.5 |
| D2 | 5.7 -> 8.2 | +2.5 / +6.4 / -1.9 / +11.0 |
| D#2 | 9.5 -> 13.5 | -1.5 / +7.0 / +9.6 / +7.2 |
| F2 | 9.5 -> 11.7 | -5.4 / +5.6 / +6.1 / +6.2 |
| F#2 | 10.5 -> 14.7 | +4.1 / +1.0 / +5.6 / +3.0 |
| G#2 | 9.4 -> 17.9 | -1.6 / +1.1 / -1.0 / -2.8 |

The low half's median 10.0 -> 13.9 dB. No gain on B1, E2, G2, A2, A#2, B2. **It is less steady**: of
the points drawn three times at 4.5 mm 68 of 95 are one whole note every time, at 6 mm 35 of 65
(standard: 1,133 of 1,198). Several loud notes overshoot at 4-8 kHz: the place wants to be a
continuous dial, not two values.

### Listening (`listen_line/<note>/`, on `lip-u1`, 2.5 s replays, -20 LUFS)

`1_TinySOL_pp`, `2_ours_soft`, `3_ours_medium`, `4_ours_loud`, `5_TinySOL_ff`,
`6_ours_soft_to_loud_true_levels` (2, 3, 4 in a row at their played levels), and on the eight notes
above `7_ours_loud_lip_further_back`. `README.txt` lists each clip's point and screen. All 92 points
are whole notes at 2.5 s; outside 15 c there: A#1 loud -22, G2 loud -16, A#2 loud -16, G#3 medium +17.
A fault word in the screen: F#2 soft (a squeak flickers), G#2 medium (a 0.15 s squeak at the start),
A2 soft (a 0.17 s warble). Unheard.

### Not shown

The ear; a crescendo inside a note, a slur or a phrase (the lip's force is still a reed build); the
place on the upper half or as a dial; why the further-back pad is less steady; D4 up; notes longer
than 2.5 s. Very quiet steady states exist past a level gap (A3 at -52.6 dB): not counted.

## The fourth session (2026-12-11 / 12, B-221 to B-224): the place as a dial, the lip at run time

The user: "commit and go ahead with 1 and 2" (the lip's place as a dial on every note with draws; the
lip's force and place at run time). Everything on `lip-u1`, the Rust loop, in the model, unheard; no
default changed. `scripts/woodwind/bassoon_lip_map.py place`, `scripts/woodwind/bassoon_lip_live.py`.

### The lip's place on every note (B-221)

The 8 mm pad's front edge at 3 (the standard), 3.75, 4.5, 5.25, 6 and 7.5 mm behind the tip, the
damping unchanged, the static lip not moved; six lip forces x four breaths, then the breath where the
pitch crosses zero, every counted point three draws (6,422 runs, ~3.1 h).

- **The loud end is louder in tune on 28 of 28 notes, a median +5.4 dB.** The range soft to loud, the
  standard pad -> any place: a median **9.5 -> 15.8 dB** (8.3-21.2; TinySOL 17.3); 9 notes reach 17.3,
  20 reach 14; B1 (8.3), D2 (9.2), B2 (9.9) stay under 10.
- **A dial**: each place's loudest in-tune note over the standard pad's, medians: +1.9 dB (3.75 mm),
  +2.9 (4.5), +3.9 (5.25), +4.3 (6), +6.1 (7.5). At the same lip and breath a step back is 6-11 c
  sharper and 0.3-0.7 dB louder: the level comes from the looser lip and stronger breath the sharper
  pitch allows (the loud ends: a median 0.40 of the pp force, 6.1 kPa).
- **The loud end's bands are an ff's**: ours minus TinySOL's ff at 1-1.4 / 1.4-2 / 2-4 / 4-8 kHz,
  medians: the standard pad -6.3 / -4.4 / -8.2 / -6.5 dB, the place free -1.5 / +2.4 / +3.9 / +3.2 dB
  (note to note it scatters by several dB, as one listener's bands do).
- **16 of 28 loud ends sit at 7.5 mm**, the last place tried: the dial's end is not reached.
- **Steadiness**: the in-tune points that are the same whole note in all three draws: 3 mm 96 %,
  3.75 mm 89 %, 4.5 mm 89 %, 5.25 mm 79 %, 6 mm 82 %, 7.5 mm 85 % (the rest mostly the octave in one or
  two draws). About a third of the pilot's loss (B-219) is the place; the rest was out-of-tune points.

### One reed, the lip moved while it plays (B-222)

A lip force was a reed build. `LiveReed` is one build (4.21 N) whose lip is the one-way cushion at a
height that is an input per tube step (asked for through the true builds' lip heights: 286 builds,
0.95-8.69 N), and whose pad's viscous layer is re-assembled where the pad is (the stepped block
re-inverted when the place has moved 1 um). The same loop in Rust (`shell.rs` `Live`).

- Static: pressed to each build's height it has that build's rest slit (area within 3 %).
- Played against the true builds (84 points: 28 notes x soft / middle / loud): 82 the same whole note,
  the pitch a median 0.3 c apart (within 3 c on 80), the level 0.03 dB, the worst band within 0.5 dB on
  66. Under 2.5 N it is approximate (0.96 c / 0.19 dB / 1.5 dB medians). The two misses are tongue
  draws on both sides (B1, C2 into the octave); F#3's loose loud end is 73 c flat in three draws.
- The pad at another place, three ways (there from the start, tapered, moved inside the note) against
  the true build there: 51 / 52 / 53 of 55 the note, within 3 c on 46 / 48 / 44.
- A live 1.5 s note costs 30 s on one core (a built pad's 6.9 s).

### Swells and phrases (B-223)

A dynamic 0..1 is a share of the dB along the note's path: the map's softest in-tune point, then per
lip force the in-tune point nearest the line breath = a + b x lip force, to the loudest (`law`). **The
straight line itself is not playable** (9 soft ends under threshold, silent). A swell is one tongued
note: soft 0.7 s, to loud over 2.5 s, 0.7 s, back over 2.5 s, 0.7 s. "(ear)": the breath corrected per
dynamic from the take's own pitch (only where the breath moves the pitch 30 c/kPa or more: B1, C3 up).

| note | the map's range, standard pad -> place free (dB) | loud end: pad's edge mm, lip N, breath kPa | swell, standard pad: range, worst bin | swell with the place: range, worst bin |
|---|---|---|---|---|
| A#1 | 9.3 -> 12.9 | 5.25, 0.95, 6.5 | 8.7 dB, -16 c | 11.1 dB, -18 c |
| B1 | 4.9 -> 8.3 | 3.75, 1.85, 4.0 | 4.9 dB, +6 c (draw 1) | 8.3 dB, -10 c (ear) |
| C2 | 5.9 -> 12.6 | 6, 2.00, 6.5 | 9.2 dB, +15 c | 10.5 dB, +11 c |
| C#2 | 10.8 -> 13.7 | 4.5, 1.14, 4.5 | 10.6 dB, +13 c | 13.3 dB, +12 c |
| D2 | 4.8 -> 9.2 | 6, 1.11, 6.1 | 4.3 dB, +20 c | 6.4 dB, +16 c |
| D#2 | 10.4 -> 16.5 | 7.5, 1.06, 5.5 | 9.7 dB, +13 c | 13.3 dB, +10 c |
| E2 | 14.4 -> 16.8 | 6, 2.54, 3.0 | 14.2 dB, +11 c | 16.9 dB, -10 c |
| F2 | 9.2 -> 15.6 | 7.5, 1.27, 6.5 | 9.1 dB, +12 c | 11.8 dB, +12 c |
| F#2 | 7.6 -> 15.6 | 7.5, 2.05, 5.0 | 10.6 dB, +13 c | 15.5 dB, -11 c |
| G2 | 13.7 -> 19.2 | 5.25, 2.55, 3.5 | 14.9 dB, +8 c | 19.5 dB, -15 c |
| G#2 | 5.3 -> 15.9 | 7.5, 1.60, 4.5 | 9.4 dB, -6 c | 19.9 dB, +7 c |
| A2 | 3.4 -> 19.0 | 7.5, 1.57, 4.5 | 8.8 dB, -13 c | 24.3 dB, -12 c |
| A#2 | 14.7 -> 17.5 | 5.25, 3.02, 3.5 | 14.4 dB, +11 c | 18.0 dB, -13 c |
| B2 | 6.1 -> 9.9 | 5.25, 3.72, 3.0 | 11.3 dB, +12 c | 15.6 dB, -12 c |
| C3 | 10.7 -> 13.2 | 7.5, 4.21, 2.5 | 13.3 dB, -11 c (ear) | 10.7 dB, +9 c (ear) |
| C#3 | 13.0 -> 18.6 | 5.25, 1.94, 7.0 | 12.1 dB, +9 c (ear) | 19.0 dB, -2 c (ear) |
| D3 | 15.1 -> 19.4 | 6, 2.15, 6.0 | 15.0 dB, +3 c (ear) | 20.1 dB, -7 c (ear) |
| D#3 | 12.3 -> 14.4 | 7.5, 1.59, 7.5 | 12.3 dB, -1 c (ear) | 14.7 dB, -3 c (ear) |
| E3 | 12.4 -> 15.4 | 7.5, 2.76, 6.5 | 12.4 dB, -1 c (ear) | 15.8 dB, -3 c (ear) |
| F3 | 10.0 -> 16.4 | 7.5, 1.57, 6.5 | 9.8 dB, +6 c (ear) | 16.4 dB, +6 c (ear) |
| F#3 | 9.5 -> 14.1 | 7.5, 1.53, 6.5 | 9.1 dB, +15 c (ear) | 15.4 dB, -5 c (ear) |
| G3 | 8.4 -> 15.2 | 7.5, 1.62, 7.5 | 7.7 dB, +3 c (ear) | 14.6 dB, -32 c (ear) |
| G#3 | 8.4 -> 18.2 | 7.5, 1.61, 7.5 | 7.4 dB, +15 c (ear) | 17.6 dB, -38 c (ear) |
| A3 | 8.9 -> 21.2 | 7.5, 1.65, 7.5 | 9.3 dB, -2 c (ear) | 21.4 dB, -10 c (ear) |
| A#3 | 15.4 -> 20.7 | 6, 2.79, 6.5 | 16.9 dB, -2 c (ear) | 21.7 dB, -4 c (ear) |
| B3 | 9.5 -> 17.2 | 7.5, 2.98, 6.5 | 9.5 dB, +1 c (ear) | 17.5 dB, -9 c (ear) |
| C4 | 9.0 -> 12.7 | 7.5, 3.97, 4.5 | 9.0 dB, +0 c (ear) | 13.1 dB, -5 c (ear) |
| C#4 | 12.9 -> 19.5 | 7.5, 3.16, 6.0 | 12.5 dB, +1 c (ear) | 21.1 dB, -9 c (ear) |

(A swell can range wider than the map's figure: the map counts the widest stretch with no step over
6 dB, the path starts at the line's softest point.)

- **Standard pad**: the range inside the note a median 10.0 dB; the worst pitch bin a median 9 c
  untrimmed (26 of 28 within 15 c), 2 c with the ear (C3-C#4). **Up against down 1 c: no hysteresis
  along the line.** B1 tongued into the octave in one draw of three.
- **With the place moved inside the note**: a median 15.7 dB; 24 of 28 within 15 c throughout.
- **G3 and G#3 go 32-38 c flat at the dial's loud end** (45-48 untrimmed): slid there the reed sits
  in another state than the note tongued there (the true build: +13 c, 4 dB louder on G#3); F#3 slid
  to 4.5 mm likewise. The far loose end is path-dependent; the map's tongued points cannot see it.
- **Phrases** (slurred, one draw each: a scale C3-G3-C3 at a medium dynamic, an arpeggio C2-G3
  swelling and its mirror fading, a fifth G2-D3 soft to loud): every note sounds its own pitch; the
  medians are within +-14 c, the scale's and the fifth's frames all within 15 c; C2 at the soft
  dynamic speaks slowly (60-64 % of its frames in tune).

### The bell's side effect (B-224)

At the same embouchures `lip-u1` (the bell 30 mm shorter) against `lip-t2`: the pitch moves on A#1
only, the level within 1.4 dB, but 1.4-2 kHz is up on 25 of 28 notes, a median +4.3 dB (the other
bands' medians within 1 dB). One listener's bands.

### Listening (`live/listen/`, -20 LUFS over each file, so the dynamic inside it is as played)

`swell_<note>.wav` (the standard pad; `_trim` with the ear, in place of the untrimmed take),
`swell_<note>_dial.wav` (the place moved to the loud end; `_dial_trim` likewise), `swell_B1_d1/_d2`
(B1's other draws: `swell_B1` is the octave), `phrase_<name>.wav`. 62 clips; `README.txt` has each
take's numbers and the describer's screen (49 of 58 single notes one word throughout; F3 "in-between",
F#2 flickers with short squeaks, B3 a 0.09 s onset squeak). Unheard.

### Not shown

The ear; draws on the gestures (one each); faster gestures (an accent, a tongued repeat); a trim for
the low notes' pitch inside a swell (their lever is the lip); the place past 7.5 mm; D4 up; the pad
moving with the lip instead of fixed to the ground; anything in `main_bassoon`.

## The fifth session (2026-12-12, B-225 to B-237): the phrase player, the vibrato and the random part

The user's order (docs/woodwind/BASSOON_PHRASE_PLAYER_HANDOFF.md): the prerequisites, a phrase player
on the live reed, then a vibrato and a player's random fluctuations sized per note from a measured
budget. Everything on `lip-u1`, the live reed in Rust, in the model, unheard; no default and no engine
changed. `scripts/woodwind/bassoon_lip_player.py` (the player and every check),
`scripts/woodwind/bassoon_wobble.py` (the measure of real players).

### The prerequisites (B-225 to B-227)

- **The live reed's cost has no exact fold** (B-225): the lip's points (387 at a typical press range,
  889 at the largest) load all 138 coordinates of the reduced reed (rank 138 of 138), so the session
  ran at the fourth's rate (a 1.5 s note ~30 s on one core). Approximate schemes are listed in B-225,
  untried.
- **A swell does not depend on the draw; the attack does** (B-226): three draws of every note's swell
  are the same whole note on 26 of 28 (the standard pad) and 25 of 28 (the place moved), the pitch a
  median 0.1 / 0.4 c apart. What a draw changes is the first soft hold of a low note (A#1's level
  0.7 s after the tongue differs by 9 dB between draws).
- **The loud end's corner is the straight line's** (B-227): slid straight to the loud end G3 and G#3
  are off the note in 3 of 3 draws; along a chain of the middle places' in-tune points
  (`bassoon_lip_player.py chain`, `corner`) F#3, G3 and G#3 land on the note in 3 of 3 (G3 -8 c at
  -7.2 dB, G#3 -3 c at -6.5 dB, both at 7.5 mm).

### The practised path per note (B-228)

A player practises each note once: the chain played as a swell, its pitch corrected by ear over the
dynamic (on the breath where the breath moves the pitch, on the pad's place where it does not: the low
notes, G3, G#3, B3), a correction that loses the note taken back; stored as a table of ten bins from
three draws (`player/paths_lip-u1.json`, design: optimized).

- The range a median **15.5 dB** (5.9 on D2 to 22.3 on A2); every bin within 15 c on 26 of 28 notes,
  the pitch a median 1.1 c out, 93 % of bins within 10 c.
- **The place is the low notes' pitch lever inside a note** (the third session's question): 1.0-1.5 mm
  of it on 12 of 14 low notes; their soft ends stay 5-13 c sharp (the pad is at its nearest place).
- **G3 is 36-46 c sharp on the way down** between -14 and -12.7 dB (G#3 15 c): the middle places hold
  two branches there and a decrescendo from the loud end follows the upper one.
- Two lessons: the pad in front of 3 mm nearly kills nine low notes' soft ends; a breath trim with no
  guard silences C#4's soft end and breaks F#3 and D3 at the loose loud end.

### The phrase player (B-230) and a chorale (B-231)

`Player`: a note's lip force, breath and place are its table's at the note's own dynamic; a phrase's
dynamic maps to each note's range half way between "the same share of every range" and "one common
level" (`BALANCE` 0.5, design, for the ear). Slurred: the fingers move and the embouchure follows;
tongued: the tongue on the reed 0.06 s before the note. **A note is placed**: it starts at the nearest
dynamic where every draw of a direct tongued start is clean (`starts`: 504 takes), unless a dynamic
where every draw is at least the right note is 0.2 of the range nearer, is held 0.10 s and moved to
the asked dynamic in 0.25 s (both longer in step with the period below C3). A note of two such
attacks' length or more starts clean only (B-235).

- **Where notes start**: 10 notes (C#3-C4 but E3 and G3) start clean at every dynamic; G3 only to 0.45
  of its range (above it lands 47 c sharp on its other branch); below C3 only patches of each range,
  A#1 and B1 nowhere (0.2-0.45 s to speak).
- **Twelve invented phrases, three draws** (104 notes; scales tongued and slurred at three dynamics,
  slurred fifths and octaves, tongued repeats, a swell inside a slur, a soft low entry, long tones, a
  slow melody): **one note off its pitch (the low scale's descending D2, two draws of three), no
  note's median past 15 c**; from C3 up the draws agree within a cent or two.
- **What does not play well**: soft low entries (C2 +13 c, A#1 in tune on 52-64 % of its frames, the
  first note 0.7 s to speak); D2 (the narrowest range, at a regime's edge at medium); a loud G3 (up to
  +28 c while it crosses its two-branch zone). The level across a scale spreads 8-12 dB.
- **Bach10's "Ach Gott und Herr", the bassoon part as written** (36 notes G2-C4, 20.6 s, one run):
  **36 of 36 notes on their pitch** tongued, slurred and with the random part, two draws each; the
  worst note's median +6 c. Slurred, a G2 reached by a leap down dips 17-41 c for a moment.

### Real bassoonists' held notes (B-229)

`bassoon_wobble.py` on 438 files, 994 held notes (TinySOL, RWC, Iowa, Philharmonia; Bach10, PHENICX,
URMP and TU Berlin's passages): the pitch from the harmonics' phases, the variance of pitch and level
in three bands (0.5-3.5, 3.5-8, 8-25 Hz).

- **The vibrato** (88 notes of 1.5 s or more; Iowa 46 of 117, PHENICX 32 of 72, Bach10 7 of 19; RWC
  and TinySOL none): **4.08 Hz** (3.97-4.25), **8.3 c peak to trough** (7.0-10.4; Iowa pp 8.9, mf 7.8,
  ff 6.8), the level 0.71 dB (0.40-1.21), the 1-4 kHz band 1.5 dB, starting **0.63 s** into the note.
  Slow, small, late and mostly in the pitch; no steady relation of level to pitch.
- **Straight notes** (381), rms slow / vibrato band / fast: **1.03 / 0.56 / 0.32 c, 0.20 / 0.06 /
  0.03 dB**; a pp is twice as unsteady in pitch and five times in level as an ff (TinySOL).

### The budget, by ramps (B-232)

The map is too sparse at the practised embouchures (26 of 84 cells without a slope on the breath or
the lip). Measured instead (`reach`): at every note's soft, medium and loud point each dial is ramped
away until the note is lost (no pitch, 50 c from the note, 30 c from where it was, or 12 dB down);
458 ramps. **Room = a third of the nearer distance to losing the note** (design).

| | breath, c per kPa | lip, c per N | room, breath | room, lip |
|---|---|---|---|---|
| C3-C#4, soft / medium / loud | 96 / 49 / 26 | 96 / 75 / 63 | 0.09 / 0.16 / 0.29 kPa (3.8 / 4.4 / 5.4 %) | 0.09 / 0.12 / 0.14 N |
| A#1-B2 | 15 / 13 / 16 | 17 / 19 / 31 | 0.22 / 0.32 / 0.36 kPa (10-11 %, at least) | 0.27 / 0.32 / 0.23 N |

From C3 up the room is 8-9 c peak on either dial (the loss is the 30 c drift); the place has no room
at soft and medium (the pad is at 3 mm). **The pitch is more sensitive than the level by 2-4 x the
players' ratio from C3 up.** D2's and D#2's medium notes sit at a regime's edge (rooms near zero). A
held take's start depends on the take's later gesture (the live reed's build takes the largest press).

### Which dial carries the vibrato (B-233), and the rules (B-234)

Each dial pulsed alone at 1.5, 4.1 and 14 Hz on six notes x three dynamics (`pulse`; all 126 pulsed
takes hold). From C3 up the pitch follows a dial as a slow ramp does; below C3 it answers 1.4-1.9 x
more at 4.1 Hz. The level lags 25-35 degrees at 4.1 Hz and is mostly gone at 14 Hz. More breath is
sharper and louder, a tighter lip sharper and softer. Sized to the players' pitch swing, a dial alone
gives a level swing of 0.23 dB (the breath), **0.46 dB (the lip; the players 0.71)**, 1.06 dB (the
place, which fits its room on 2 of 18 cells); the lip and the breath together cancel on the level.
**The lip carries the vibrato in this model**; not a claim about a bassoonist's muscles (Pool 2004,
unread).

The rules (`vibrato_of`, `random_of`; no number per note set by hand):

- **Vibrato**: on a note of 1.5 s or more, from 0.63 s, 4.1 Hz, the lip's swing that gives the
  players' pitch swing at the note's dynamic through the cell's slope, inside 0.7 of the lip's room;
  the breath adds only where that is short. It comes to **+-0.03-0.065 N of lip from C3 up** (about
  1 % of the lip's force), +-0.05-0.23 N below.
- **The random part**: the breath and the lip each moved by three band noises, each giving half of
  real straight notes' pitch variance in the band at the note's dynamic, 2.5 sigma inside the room the
  vibrato left: the slow band **0.2-0.6 % of the breath** and 5-11 mN of lip from C3 up. (And the
  dynamic's wander, below.)
- Checked on six notes (`verify`): the plain note has no unsteadiness of its own (0.00 c on 14 of 18
  cells); the vibrato comes out within 5 % of the asked swing from C3 up (C2, G2: 4.9-11.2 c for
  6.8-8.9); the random part's pitch within ~10 %; **the level's unsteadiness is 0.3-0.7 of the
  players'** (neither dial alone moves the level without the pitch).

### The dynamic's own wander (B-236, the user's question)

"If the level is steadier than a real player, this seems like a thing we could modify right?" Moved
against each other on the pitch (more breath, a looser lip) the two dials' pitch effects cancel and
their level effects add: that direction is the note's practised path. A third noise walks the note's
own dynamic along the path in the slow and the vibrato band (`wander_of`), sized to the players' level
unsteadiness less what the other two noises give, through the budget's slopes along the path's tangent,
its own pitch under a third of the band's (`verify-level`).

- **The level's rms over the players'** (slow / vibrato band / fast): 0.29 / 0.68 / 0.44 without it,
  **0.97 / 1.52 / 0.79 with it**; the pitch stays theirs (1.02 / 1.06 / 1.13).
- The vibrato band's excess (0.20 dB rms for 0.13 at soft) is the slow noise reaching over its band's
  edge; the fast shimmer cannot come from the embouchure here (the level does not answer a dial at
  14 Hz).
- The dynamic moves 1-4 % of the note's range (rms) at soft and medium from C3 up; none where the path
  is flat in level (G3 medium, C2 loud: there it would move the pitch).

### No note flips (B-235)

Every note at soft, medium and loud held 3.2 s: plain, with the vibrato (three draws), with the vibrato
and the whole random part (three draws); about 1,150 takes over the rounds (`robust`).

- **A note is lost to a fluctuation only after it has started** (the frames from 0.9 s on): the first
  criterion counted the low notes' slow starts and halved ten budgets for nothing.
- **From C3 up the vibrato is right as the rule sizes it**: within 7 % of the players' swing on 42 of
  42 cells.
- **Below C3 it was 0.4 to 5.9 x the rule's** (A2 soft 24 c for 8.9): the low notes' answer at 4 Hz is
  the note's own. **The vibrato is practised by ear there** (`vib_answer`, 29 cells in
  `player/fluct_lip-u1.json`): the swing a held take got over the swing the rule said, kept per note
  and dynamic; after it every practised cell is within a tenth of the asked swing. D#2 medium beats by
  itself (10 c at 3.5 Hz in the plain take) and is left alone; D2 soft has no room and no vibrato.
- **The final state: the control holds on 82 of 84 cells; every vibrato draw and every draw with the
  vibrato and the whole random part holds on those 82.** One budget halved by the rule: D3 loud (its
  loud note breaks with more breath). The two failing controls are starts: A#1 loud (still starting at
  1.0-1.4 s), A#2 loud (the octave from the tongue).
- The vibrato's pitch swing is a median 1.00 of the players' (quartiles 0.99-1.01), its level swing
  0.43 dB peak to trough (the players 0.71).
- Held low notes started with the short-note rule were the octave or off the note for a second in 7 of
  18 takes: long notes start clean (`START_LONG`).

### The listening set (B-237)

`player/listen/`, 40 files at -20 LUFS over the whole file, with a README.txt of every take's numbers and
the describer's screen. One draw each; unheard.

| files | what |
|---|---|
| `listen_swell_<E2, A2, D3, G3, A#3>_<kind>` | one tongued note, soft to loud and back |
| `listen_long_tones_<kind>` | D3 medium, G2 soft, A3 medium loud, tongued |
| `listen_melody_slow_<kind>` | a slurred line with three long notes |
| `listen_fifths_slurred_<kind>`, `listen_scale_tongued_medium_<kind>` | no note long enough for a vibrato |
| `listen_scale_tongued_medium_balance0` / `_balance1` | the plain scale at the two ends of `BALANCE` |
| `chorale_tongued`, `_legato`, `_tongued_rand`, `_tongued_randlevel` | Bach10's chorale part as written |

The kinds: `plain` (the control), `vib` (the vibrato), `vibrand` (the vibrato and the random part),
`vibrandlevel` (the same with the dynamic's wander).

- **The swells** span 15.1 dB (G3) to 22.3 dB (A2); E2, A2, D3 and A#3 stay within 12 c at every tenth of
  the dynamic, both ways.
- **G3 comes down 32-46 c sharp** at the sixth and seventh tenths, in the plain take too (its loud end's
  two branches, B-227 / B-228).
- **The phrases**: every note's median within 5 c but `melody_slow`'s G3 (-12 c, steady). Its slur up to
  the long A3 opens with 0.2 s the describer calls a warble (a squeak at the onset in `vibrand`).
- **The first note of `fifths_slurred`, a tongued C2, starts slowly**: in tune 94 % of the note plain,
  56 % with the random part, 72 % with the wander (the low notes' attack; a start is a draw).
- **The balance**: at 0 G3 is 9 c flat, at 1 C3 is 11-12 c sharp, at the default every note within 2 c.
- **The chorale with the wander**: 36 of 36 notes, a median 1.4 c, the worst +6 c.

For the ear: is the vibrato a bassoonist's (its size, its rate, where it starts)? Does the random part
sound alive or unsteady? Is the dynamic's wander wanted on top of it? Which balance? Do the tongued and
slurred joins pass?

### Not shown

The ear. The low notes' attack, to a human player's and no further (the user's order:
docs/woodwind/BASSOON_ATTACK_HANDOFF.md); G3's way down and its loud note's two-branch zone; D2's narrow
range; D#2 medium's own beat; why the low notes answer a 4 Hz lip per note; the level's fast shimmer
(breath noise in the flow) and the vibrato band's excess; the vibrato's rise and rate spread
(provisional) and its mechanism in a real player (unread: Pool 2004); tongued repeats faster than
0.3 s, accents; phrasing rules (the chorale has no dynamics or slurs); D4 up; anything in
`main_bassoon`.

## Files

- fifth session (B-225 to B-237): `live/swells_draws.json`, `swells_dial_draws.json`;
  `player/corner.json`, `practice.json`, `paths_lip-u1.json` (each note's practised table and where it
  starts), `starts.json`, `phrases.json`, `phrases_attack.json`, `attack_low.json`, `chorale.json`,
  `real.json` (the players' held notes), `reach.json`, `budget.json`, `pulse.json`, `verify.json`,
  `fluct_lip-u1.json` (the dials' factors per register and band, the corrections, the halved cells),
  `robust.json`, `listen.json`, `player/takes/*.npz` (the takes' signals, git-ignored as the clips
  are), `player/listen/`, `logs/s8_*.log`.
- fourth session (B-221 to B-224): `map/lip-u1.json` (the places' rows too), `map/place_lip-u1.json`
  (each place's lines and each note's dial), `map/place_std.json`, `place1..4.json`, `place6..8.json`
  (the plans), `live/press_table.json` (the builds' lip heights), `live/static.json`,
  `live/check_points.json`, `check_redraw.json`, `check_moved.json`, `v1_python.json`,
  `live/swells_line.json` (the straight line's failing run), `swells.json`, `swells_trim.json`,
  `swells_dial.json`, `swells_dial_trim.json`, `phrases.json`, `live/takes/*.npz` (the kept takes' signals: a trimmed take
  replaced its untrimmed one, whose row stays; git-ignored, as the clips are),
  `live/listen/`, `logs/s6_*.log`, `logs/s7_*.log`.
- third session (B-216 to B-220): `map/<tube>.json` (every draw's numbers, no clips), `map/line_*.json`
  (the lines; `line_lip-u1.json` is the final one), `map/plan*.json` (the planned points),
  `map/picks_listen_line.json`, `tubes/lip-h1..h8.json` (B-216's test tubes), `tubes/lip-t1.json`,
  `lip-t2.json`, `lip-u1.json`, `loop_t.json`, `loop_u.json`, `listen_line/`, `logs/s5_*.log`.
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
