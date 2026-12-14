# The big room's field, a step at a time (2026-12-14)

`uv run python scripts/rooms/quartet.py --ladder`. The same quartet, seats, takes and levels
as `../quartet_ortf.wav`; the room's field changed one step at a time, each on top of the one
before (docs/rooms/ROOM_PLAN.md "The big room's field"; `tutti/rooms/field.py`). Each file is
at -20 LUFS by its own gain.

**The ear:** this ladder has no verdict of its own. All four steps were adopted on the
Serenade (reports/rooms/serenade/README.md; the user, 2026-12-14: "I like the 4 improvements
that the 'detailed' renders use"): step 4 here is that room (`tutti.rooms.ensemble.FIELD`).

| step | `ortf_<step>.wav` (the main pair, 1.8 m in front) and `far_<step>.wav` (two omnis 9 m away) |
|---|---|
| `0_as_it_was` | the engine at the first test: every reflection exact to 0.15 s, then noise from all around at Eyring's decay |
| `1_late_reflections` | + reflections of two bounces or fewer stay exact whenever they arrive |
| `2_walls_scatter` | + the walls scatter: each reflection keeps its mirrored share, the scattered share arrives as it does (rays); the decay is the traced room's |
| `3_tail_by_direction` | + the late field comes from where the rays do, at each pair's place |
| `4_nine_bands` | + nine octave bands, 63 Hz to 16 kHz, in place of seven |

## What to listen for

- **0 against 4** first, on `far_` (mostly the room) and then on `ortf_`: is the room more of a
  room? The plucked notes (bars 19-20, from 1:00) show the reflections and the tail most. The
  chords with a bar of silence after them (bars 15-18, from 0:47) show less than they should:
  what rings on after them at the main pair is mostly the cello's open D in its own take
  (10 dB under the chord, falling 14 dB in 1.75 s), not the room.
- **1 against 0** should be nothing: in this room only one or two reflections of two bounces
  or fewer arrive after 0.15 s (docs/rooms/ROOM_PLAN.md "The big room's field"). If they
  differ by ear, tell me.
- **2 against 1** is the big step: the first reflections lose 23-77 % of their energy to
  scattering (the walls' coefficient, 0.30 at 125 Hz to 0.77 at 8 kHz, provisional), and that
  energy arrives spread out from the first reflection on, not only after 0.15 s.
- **3 against 2**: the same energy, placed. Listen to the width and depth of the tail on the
  main pair (cardioids looking at the players, their backs to most of the room).
- **4 against 3**: the top of the tail (16 kHz dies in 0.4 s where it decayed as 8 kHz, 1 s)
  and the bottom (63 Hz has its own decay, the cello's lowest notes).

## The numbers

`ladder.json`: per step each file's gain, its level per octave, and the room measured as a hall
is (an omni source at the quartet's middle; an omni microphone at the far pair's place and at
the main pair's): T30, EDT and C80 per band.

The room at the far place (9 m), 125 Hz to 8 kHz (step 4 also has 63 Hz: T30 2.88 s, and
16 kHz: 0.71 s):

| step | T30, s | C80, dB |
|---|---|---|
| 0 | 2.37 2.48 2.24 2.18 2.13 1.76 1.09 | -4.5 -4.2 -1.8 -1.2 -0.7 -0.6 +0.4 |
| 1 | 2.37 2.48 2.24 2.18 2.13 1.76 1.09 | -4.6 -4.2 -1.9 -1.3 -0.8 -0.6 +0.3 |
| 2 | 2.42 2.58 2.36 2.27 2.21 1.81 1.16 | -3.3 -2.8 -2.4 -1.4 -1.3 -0.6 +2.8 |
| 3 | 2.42 2.59 2.35 2.27 2.21 1.80 1.16 | -2.8 -2.1 -1.8 -1.7 -1.5 -0.4 +2.8 |
| 4 | 2.43 2.55 2.32 2.26 2.21 1.81 1.18 | -3.1 -2.2 -1.8 -1.8 -1.3 -0.3 +3.3 |

At the main pair's place (1.8 m):

| step | EDT, s | C80, dB |
|---|---|---|
| 0 | 2.05 2.33 1.96 1.86 1.63 1.56 1.43 | +1.3 +2.7 +3.5 +4.8 +3.9 +5.2 +7.9 |
| 1 | 2.04 2.33 1.97 1.86 1.62 1.56 1.43 | +1.3 +2.7 +3.5 +4.8 +3.9 +5.2 +7.9 |
| 2 | 2.31 2.57 2.45 1.99 1.83 1.45 0.90 | +0.7 +3.5 +3.9 +5.5 +4.7 +6.7 +11.3 |
| 3 | 2.19 2.63 2.33 1.96 1.86 1.49 0.89 | +0.5 +3.2 +4.2 +5.2 +4.7 +6.4 +11.3 |
| 4 | 2.21 2.62 2.35 2.00 1.85 1.47 0.81 | +0.3 +3.3 +4.1 +5.2 +4.7 +6.5 +11.8 |

- **Step 1 measures as step 0** (every number within 0.1): as counted beforehand.
- **Step 2 is the step that moves the room**: the reverberation time 0.05-0.12 s longer (the
  traced decay in place of Eyring's), the top band clearer by 2.4-3.4 dB and its early decay
  0.4-0.5 s shorter, the early decay at the main pair 0.1-0.5 s longer below 4 kHz (the scattered
  part of the first reflections arrives spread out).
- **Step 3 hardly changes an omni's measures** (it places the same energy: C80 within 0.7 dB);
  in the files the main pair's cardioids hear 1.3 dB less of the 125 Hz octave and 0.5-1 dB
  more from 2 kHz up.
- **Step 4**: the far file's 16 kHz octave falls 3.3 dB; 63 Hz decays in 2.9 s.
- The loudness holds: the main pair's left microphone reads 68.9 / 68.9 / 68.8 / 68.7 / 68.6
  dB SPL over the piece through the five steps (each file's gain to -20 LUFS within 0.3 dB).
- The balance in every step: at the main pair the viola and the cello are 5-7 dB over the
  violins (viola 65-66 dB SPL, cello 63-66, violins 57-60). That is the levels, not the room:
  each instrument is set to players' sound power at ff (a viola's and a cello's 2 dB over a
  violin's there), and on this piece's own phrase at mf the takes' sound powers are violin I
  83.7 dB, violin II 80.0 (the phrase a fifth lower), viola 86.9, cello 86.3. On the players'
  own figures a viola's and a cello's soft end is 6 and 14 dB over a violin's, so the order is
  a real one; but nobody here listens to the others and balances, as a quartet does.

To compute (the quartet's 16 channels to 4 microphones, 75 s of music; numpy with the image
sources on the GPU): step 0 50 s, step 1 85 s, step 2 7 min, step 3 6 min, step 4 8 min: the
rays 2-3 min (30-37 s a place), the tail at the microphones 4-5.5 min.

Screened before the ear: every file at -20.0 LUFS, peaks -1.4 to -3.2 dBFS, no step between
samples over 0.15 of the peak (no click), the channels' balance within 1.3 dB.
