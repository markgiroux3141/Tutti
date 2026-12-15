# The room recording, faster (2026-12-14)

docs/rooms/ROOM_SPEED_HANDOFF.md's work (the branch `room-speed`, merged to main
2026-12-14), in two rounds: the
handoff's (nothing may change what is heard), then the user's two asks on hearing it (the
basic room's tail in Rust, the cello's cut ending). `scripts/rooms/room_speed.py` makes and
checks the first round's files here; it never reads or writes the response cache and never
touches reports/rooms/serenade/.

## The first round: the same sound, sooner

**For the ear:** `listen/serenade_mid_detailed_old.wav` against
`listen/serenade_mid_detailed_new.wav` (both at -20 LUFS by one gain, -10.387 dB). Old is the
recording as it was kept then, to the sample; new differs from it by one step of a 32-bit
sample at most (1.5e-8 against a peak of 0.44, the whole difference 207 dB under the file).

**Heard:** the user (2026-12-14): "they sound the same, everything is all good". (Clicks heard
on a first listen were the machine's playback under load, about 87 % busy: none are in the
files but the one at the end, below.)

### The times

Taken on a shared machine: another session's work held the processor at about 87 % (i9-9900K,
8 cores).

| step | before | after | what changed | what is heard |
|---|---|---|---|---|
| the five takes | 497 s, one part after another | 163 s, five at a time | `ensemble.takes` plays the stale parts side by side (`free_cores()`, `$TUTTI_JOBS`); a take's pieces side by side in threads (`tutti-session` `render_by`) | every file the baseline's, sample for sample |
| the field's rays, small scene (1 place, 2 spheres, 4 channels) | 170 s (old code); 117 s (the reference loop the same day) | 8.1 s | `crates/roomsim/src/field.rs`; the smoothing as two matrix products instead of 1 920 | the counts equal to the bit |
| the tail at the microphones, small scene (2 microphones, 4 sources) | 245 s (old code); 203 s (the reference loop the same day) | 16.8 s | `crates/roomsim/src/tail.rs` | round-off |
| the detailed room, small scene, whole | 417 s (old code); 323 s (the reference loops the same day) | 26.4 s | | peak -296 dB, energy -282 dB against the old code's 64-bit responses |
| the detailed room, the Serenade (20 sources, 6 microphones) | not run on the old code here; the handoff's table: rays 3-4 min, tail 35 min shared | 233 s (rays 37.7 s, tail 186 s, images 7.9 s) | | peak -221 dB against the cached 32-bit responses |
| the basic room, the Serenade | 161 s | 161 s | nothing | bit for bit |

The old code's small-scene times were taken while a Rust build also ran, so they are high;
"the reference loop the same day" is the Python reference (`field.ENGINE = "numpy"`) back to
back with the Rust kernels at the same load, with the smoothing already in its fast form.

The recording's room measures (T30, EDT, C80 per octave at the middle and the far pair), each
player's level at each microphone and the mix's octave bands: no change at the printed
precision (`after/times.json` `record`).

### What was built

- **Takes side by side.** `tutti.rooms.ensemble.takes`: a thread per stale part, each a
  `tutti render` process; the cores are shared out through `$TUTTI_JOBS`. Inside a take,
  `tutti_session::render::render_by` computes the missing pieces in threads and plans again;
  the plan it ends on is the one-at-a-time plan (test
  `pieces_side_by_side_are_the_take_one_at_a_time`).
- **The rays in Rust** (`crates/roomsim/src/field.rs`, `roomsim.FieldRays`). The reference
  (`field._bounces_numpy`) takes its draws from numpy's generator bounce by bounce; the Rust
  tracer steps all rays a bounce at a time and is handed the same draws in the same order, and
  its arithmetic is written in numpy's order (a three-term `einsum` sums first + third, then
  second). So the result is the reference's to the last bit, on any number of threads
  (tests/rooms/test_field.py `test_the_rays_in_rust_are_the_reference_s_to_the_bit`).
- **The tail at the microphones in Rust** (`crates/roomsim/src/tail.rs`, `roomsim.field_tail`,
  a new dependency `rustfft`). The white noise is numpy's own draw; the transform and the
  order of sums differ, so the tail is the reference's to round-off: within 1e-10 of the peak
  by the test (`test_the_tail_in_rust_is_the_reference_s_to_round_off`), about 1e-15 measured.
- `field.ENGINE` ("rust"; "numpy" is the reference, also the fallback without roomsim). The
  response cache's key carries it and roomsim's hash.

## The second round: the user's two asks

The user (2026-12-14), on the two calls left open: "if it's a minute saved we can do that. I
don't really care about bit for bit agreement. Also, let's try to resolve the cello issue
you're talking about. If that means regnerating serenade, we can do that".

### The basic room's tail in Rust

The engine's own diffuse tail (`shoebox.responses`: "diffuse tail" and "tail at the mics") is
the traced tail's sum with one envelope per band for every plane wave, so the same kernel runs
it (`Tail::envelope`, `roomsim.diffuse_tail`): a source's field at every microphone in one
pass. The numpy loops stay as the reference (`field.ENGINE = "numpy"`); the test
`test_the_diffuse_tail_in_rust_is_the_reference_s_to_round_off` holds the two within 1e-10 of
the peak, on a shoebox and on a floor-plan room (whose tail has each microphone's gain over
time). **The basic engine is no longer VST Experiments' to the bit: it is to round-off**
(the Serenade's basic responses: peak -228 dB, energy -247 dB against the cached ones).

The kernel was also made cheaper a core: a time bin's slope found once (it was a division a
sample: one thread 6.5 -> about 2 s a call), blocks of four plane waves merged in order as
they finish, a worker's buffers made once. On eight idle cores a traced call stays near 1.1 s
all the same: the 4 MB transforms are bound by memory, not by the cores (2-4 threads are as
fast as 16). The next lever there would be 32-bit transforms or a transform blocked for the
cache: not done, the user's call.

### The takes ring out

**The fault.** Every take ended 1.2 s after its last note (`lower::TAIL_S`). The Serenade's
last chord has the cello's open strings in it: at 1.2 s they are 24 dB under the chord (the
violins and the viola 56-90 dB), so every recording had a step at 43.42 s, where the cello's
take stopped.

**The fix** (`tutti render --ring-out`, `lower::Opts::ring_out`; `ensemble.takes` asks for it:
a take that goes into a room). The request is not touched. The engine runs on past its end
with the player held as the request left them (`tutti_session::take::held`: the bow, the
fingers, the plucking hand), up to 14 s after the last note (`RING_OUT_MAX_S`, design), and
the take keeps what sounds: to 60 dB under its last piece's loudest 50 ms (`render::RING_DB`,
the pieces' own measure), then a 50 ms fade to nothing. Off while composing (the app's takes
are as they were, bit for bit).

A first version asked the player for a longer take: that changed the player's random draws,
so the whole last piece was another performance (the takes differed by up to 1.3 Pa from the
approved ones). Holding the performance's last moment instead keeps **every take the kept
take to the sample up to its old end** (the difference is exactly 0 on all five parts' four
channels; test `a_take_that_rings_out_is_the_take_and_then_its_ring`).

How long each part rings in the Serenade: violin I 0.6 s, violin II 1.2 s, viola 1.9 s, bass
2.0 s, **cello 13.3 s** (its open strings' decays are fitted to Iowa's plucks; whether a
cellist would damp them sooner is a player's question, not asked here).

**The Serenade regenerated** (reports/rooms/serenade/, the six recordings and `steady/`'s
three; the files heard before are kept beside them in `cut_ending/` and
`steady/cut_ending/`, takes included). Against the kept files: the same before 43 s (the
difference 149 dB or more under the music; the loudness gain moved 0.009 dB because the file
is longer), no step at 43.42 s, the ending rings out (the middle pair, detailed room: 41 dB
under the peak at 44-45 s, 63 dB at 50-51 s, nothing at the end). The files are 58.7 s (were
46.6 s). **Awaits the ear:** `serenade_mid_detailed.wav` against
`cut_ending/serenade_mid_detailed.wav`, the last 15 s.

### The times after both rounds

Measured with the machine near idle (4-13 % busy), the first idle times of this work:

| step | time |
|---|---|
| the five takes, five at a time, rung out | 107 s (the cello's 13 s of ring included) |
| the detailed room, the Serenade | 127 s (images 2.5 s, rays 12 s, tail at the microphones 112 s) |
| the basic room, the Serenade | 31.5 s (images 3 s, diffuse tail at every microphone 29 s); was 161 s shared |
| the six recordings from nothing (`serenade.py --all --fresh`) | 339 s |
| tests/rooms | 49 s (was 151 s) |

## Not done, and why

- The detailed room's tail at the microphones (112 s of its 127 s) is bound by memory: see
  above.
- `crates/roomsim/src/fdtd/head.rs:414` fails clippy under `--features python` (there before
  this work, left alone).
- The steady set's cello reaches the ring-out's limit (14 s) just as it reaches -60 dB; a
  louder ending would be faded there (the take says so).

## The folders

- `baseline/`: the takes, the recording and the two scenes' responses as they were before
  any of this (the cached 32-bit ones), the small scene's by the old code (64-bit).
- `before/`: the takes one after another by the unchanged binary (the baseline reproduced).
- `after/`: the first round's takes, the small scene's and the Serenade's responses (the
  last run: the final code), `times.json` (every time and comparison).
- `listen/`: the first round's pair for the ear.
- `ring/takes/`: the five parts rung out, held against the kept takes.
