# The room at an orchestra's scale: memory and speed (plan, 2026-12-16)

**Status: a plan, nothing built.** The user asked (2026-12-16) what a full orchestra in the room
would cost, then for a plan to cut the memory and speed it up, the GPU wherever it fits. Every
time and size below is an **estimate**: the Serenade's measured times (reports/rooms/speed/README.md,
reports/rooms/serenade/second_order/times.json; 5 players, about 43 s of music, the i9-9900K's
8 cores, idle) scaled by counts. No test was run for this plan (other sessions held the machine).
RS0 measures what is estimated here before anything is built.

The orchestra of the estimates: **60 strings** (16 / 14 / 12 / 10 / 8), each with nine channels
(second order, SO4), one recording of 5 minutes, the scoring stage's detailed room
(`ensemble.FIELD`). The winds count double in the room (a wind's take is 18 channels, two sources:
holes and bell, SECOND_ORDER_PLAN.md SO2b), so 20 winds weigh as 40 strings there.

## Where the time and the memory go today

| stage | what it is | grows with the piece's length? | grows with | measured (Serenade) | 60 strings, 5 min (estimate) |
|---|---|---|---|---|---|
| 1. takes | each player's physics, dry, at 1 m, nine channels | yes, in proportion | players x length | a string take 2-3.5 x real time a core (violin 2.4, cello / viola 2.2-3, bass 3.2-3.8) | ~1.5-2 h on 8 cores |
| 2. responses | every channel's response to every microphone (`scene.responses`), cached | **no**: as long as the room rings (1.1 x the longest reverberation time, ~3.2 s) | channels x microphone groups | detailed room 127 s at four channels (tail at the microphones 112 s, rays 12 s, images 2.5 s) | ~18 min one pair, ~55 min three pairs |
| 3. prints | each channel convolved with its responses (`scene.prints`) | yes (whole-length FFTs, N log N) | channels x microphones x length | ~35 s a room (inferred: 339 s from nothing less the stages measured) | ~70 min three pairs, **and out of memory** |
| 4. mix, loudness, files | sums, -20 LUFS, WAVs | yes | trivial | - | - |

What is paid once and kept:

- **The responses, per layout.** The key (`scene._key`) is the room, the field, the places, the
  patterns, the microphones, the settings and the code: not the music (the room is linear), not
  where a player faces (`scene.seated` turns the signals, not the room), not the instrument (a
  seat's patterns are the same for any instrument). A layout once computed serves every piece.
- **The takes, per piece and part**, cached by content in pieces (`tutti_session::render`): any
  room, seating or microphone reuses them; an edit re-renders only its piece.

## What breaks first, before the time

1. **Past ~62 sources the scene refuses** (`scene._parts`: the seeds `8 * si + ci` meet the
   second order's range at `ORDER2_SEEDS` 500). A wind is two sources: 60 strings fit, 60 strings
   and their winds do not.
2. **Memory.** `ensemble` reads each take as float64 (`sf.read(..., dtype="float64")`): 60 x 9
   channels x 14.5 M samples x 8 B = **~62 GB**. `prints` keeps every player at every microphone,
   float64 (`(sources, mics, n)`): 60 x 6 x 14.5 M x 8 B = **~42 GB**. The responses: 540 channels
   x 6 microphones x 151 k samples, ~2 GB as stored (float32), likely ~8 GB while computed (two
   entries a microphone, float64; RS0 checks). Even a 1-minute piece wants ~20 GB.
3. **Disk.** A take of nine float32 channels is 1.7 MB a second: 60 players x 5 min ~31 GB, and
   the session's piece cache may hold them twice (RS0 checks). Per-player stems for three pairs
   (`render`'s `<pair>__<player>.wav`) another ~20 GB. One layout's responses ~2 GB, and the cache
   keeps 24 (`RESPONSES_KEEP`, sized for "tens of MB").

## The rules for this work

- Each step says what it does to the sound:
  - **A**: the same to round-off;
  - **B**: another draw of the same physics (new seeds; the user, 2026-12-14: "I don't really
    care about bit for bit agreement");
  - **C**: changes the sound. The user's ear decides, on an A / B.
- The check for A and B is the speed work's (`scripts/rooms/room_speed.py`): T30, EDT and C80 per
  octave at the pairs, each player's level at each microphone and the mix's octave bands, at the
  printed precision. B also needs the old and new recordings side by side for the ear.
- Every kernel moved to Rust or the GPU keeps its reference (numpy, or roomsim's CPU path) and a
  test that they agree (CLAUDE.md "Hard rules"). The GPU computes in f32 with a CPU reference,
  as roomsim's rays do (`tutti/rooms/gpu.py`).
- Timings are taken on an idle machine, or say the load they were taken under.
- Kept recordings stay (the Serenade's, K. 622's Adagio): a change of draw makes new files
  beside them, never over them.

## The steps

### RS0: measure (cheap, an idle machine)

- Time and peak memory (`psutil`'s peak RSS) of each stage on the Serenade, the prints measured
  directly (today only inferred).
- A synthetic layout of 60 seats, one pair, short (rays cut down, a 10 s silent take): the
  responses' cost per channel and per microphone group, to confirm the scaling (~2 s a
  channel and group at four channels, idle). Its memory while computing.
- What a take costs on disk: the assembled take against the session's piece cache.
- A test that 70 seats fail today (the limit), kept to pass after RS1.

### RS1: seeds from the seat (B)

The seed of each channel from a hash of (the scene's seed, the seat's place, the channel), not
the source's place in the list. The ~62-source limit goes, and the same seats listed in another
order are the same layout (the cache hits). Every response is drawn again, so the next recording
of the Serenade is another draw of the same room: measures checked, the kept files kept.

### RS2: prints that stream (A)

- Takes read as float32 (they are float32 on disk), in blocks, one player at a time.
- Each microphone's print summed as the players come (`mics x n`, float64: 6 x 14.5 M x 8 B
  = 0.7 GB), a player's level at each microphone measured on the way.
- Stems only when asked, written as they are made (per player or per section), never held.
- The scene carries only the pairs that will be printed: the responses' microphone groups are
  what the scene holds, and the default recording is the mid pair alone (`serenade.py --all`
  asks for the others). A third of the tail and of the prints when one pair is wanted.
- -20 LUFS by two passes over the mix (a stereo 5-minute mix is ~116 MB: in memory is fine).

Peak memory for 60 strings x 5 min: ~100 GB -> the responses (~2 GB) plus ~1 GB.

### RS3: the prints in Rust, by partitioned convolution (A)

A kernel in `crates/roomsim` (rustfft is already a dependency), `scene._fftconv` the reference:

- One player at a time: its responses' spectra in partitions of 2^16 (9 channels x 6
  microphones x 3 partitions ~85 MB), built when the player comes up.
- Its take streamed in blocks of 2^16: each channel's block transformed once (today each
  channel's whole-length FFT is made once per microphone), multiplied into each microphone's
  partitions, and the channels summed in frequency before one inverse a microphone.
- The players split over the cores, each microphone's sum in a fixed order (the result is the
  same on any number of threads, as `tail.rs` does).

Estimate for 60 strings x 5 min, one pair: ~8 core-seconds a player, ~1 min on 8 cores (today's
path ~25 min for one pair, three times that for three). Memory constant in the piece's length.
The GPU is not needed here; it can take it later if RS6's FFT exists.

### RS4: responses by seat (A, after RS1)

The cache at the grain the engine already works at: (room, field, code, seat, channel set,
microphone group), one file each. A layout is a set of seats: moving one player recomputes its
nine channels (seconds), adding a pair computes only its group, and two layouts that share seats
share their files. The images and the rays are per place already (`field.trace`); the tail at
the microphones is per channel and group (`tail.rs`). The cache's limit in bytes, not in scenes.

### RS5: overlap the stages (A)

- The responses need only the seats, not the takes: compute them while the takes play (on the GPU
  after RS6; on the cores the takes leave until then).
- A player's print starts when its take is done, not when every take is (a pipeline).
- The longest takes first (the basses and cellos: today the last minute is often one bass alone).

### RS6: the room's tail on the GPU (A to f32 round-off, or B with the noise on the device)

The tail at the microphones (`tail.rs`; the basic room's diffuse tail is the same kernel) is
88 % of the detailed room's time and bound by memory on the CPU: 2-4 threads are as fast as 16
(reports/rooms/speed/README.md). It is FFTs of 2^18 per plane wave, envelope products and sums:
the RTX 3080's ~760 GB/s against the desktop's ~40 GB/s (estimate) suggests 10-20 x,
~18 min -> ~1-2 min for one pair of 60 strings (to be measured).

- **The FFT on the GPU** is the one new piece: decision D1 below.
- The noise drawn on the device by a counter-based generator (Philox, keyed on seed, seat,
  channel, wave) instead of numpy's draw passed in: no 4 MB uploads a wave, but another draw (B).
  Kept numpy's draw for the agreement test.
- Kept: the Rust CPU kernel (`field.ENGINE = "rust"`) and the numpy loop, each the reference of
  the next.
- After it, the prints can move too (RS3's kernel on the same FFT), if they matter by then.

### RS7: the tail in f32 on the CPU (A to f32 round-off; only if RS6 waits)

32-bit transforms halve the memory traffic (the README's "the next lever"), ~2 x, and a
transform blocked for the cache possibly more. Not needed if RS6 is built.

### RS8: the takes (the largest cost; no GPU planned)

- **Hyperthreads**: `free_cores()` counts physical cores only (8). On an idle machine, the five
  Serenade takes at 8, 12 and 16 jobs: if the engines leave the second threads room, ~1.2-1.3 x
  for nothing (A).
- **A profile of one string take** by stage (the friction solve, the body's modes, the pad
  finger, the nine directions' rows, the resampler) before any change to an engine. Changes to
  an engine follow its own plan and its own tests, not this one.
- **f32 in the bowed engine**, as a check only: the stick-slip is sensitive, and a GPU string
  engine is not worth discussing unless a take survives f32 on the CPU. A research note, not
  a step.
- The ring-out's cost (up to 14 s a take) is ~4 min for 60 players: left alone.

### RS9: what changes the sound (C, the user's ear; none of it is assumed)

- **A section's late tail shared.** The early part exact per seat (up to the mixing time,
  ~80-150 ms), the late tail one per section, per channel and group, driven by the section's
  summed channels. The tail's calls 540 -> 45 for the strings (12 x), and the prints' late part
  likewise. The risk: one random filter's colour common to the section (the late field's
  fluctuations no longer average over its players), heard in unisons. Checked first by
  measures (the 1/3-octave fluctuation, the pair's coherence) against per-seat tails, then by
  ear on a section.
- **Fewer desks** (for example 8 / 8 / 6 / 5 / 4): the takes and the room halved. A section's
  size is a musical choice (section-detuning: a small spread only on exactly the same part).

## Expected outcome (60 strings, one 5-minute recording, one pair, idle; estimates)

| | today | after RS1-RS6 |
|---|---|---|
| peak memory | ~100 GB (fails) | ~3 GB |
| takes | ~1.5-2 h | the same; ~1.2-1.6 h if the hyperthreads help |
| responses, a new layout | ~18 min (~55 min with three pairs) | ~1-2 min on the GPU, overlapped with the takes |
| responses, one player moved | the whole layout again | seconds |
| prints | ~25 min (~70 min three pairs) | ~1 min |
| a new piece on a known layout | takes + ~25 min | takes + ~1 min |

The room stops mattering; the players' physics stays the cost (~20 min of the machine for a
minute of a string orchestra). RS9's options, the user's to choose, are the only levers on it
that this plan has besides the profile.

## The user's decisions

- **D1, the FFT on the GPU.**
  - (a) A Stockham FFT in WGSL inside roomsim. One GPU stack (wgpu, as the rays and spectra are
    now), no CUDA toolkit, any GPU. More to build: 2^18 points need several passes through
    global memory.
  - (b) cuFFT, through Rust's `cudarc` or CuPy as an optional extra. Fastest to build and to
    run; NVIDIA only; a second GPU stack beside wgpu.

  Recommended: (a), with (b) only if (a)'s FFT measures too slow.
- **D2**: RS1's new draws (the next recordings another draw of the same room, the kept ones
  kept).
- **D3**: RS9's shared late tail, by ear.
- **D4**: the desks of a section.
- **D5**: how takes are kept on disk (float32 as now; or only the session's pieces, with the take
  assembled as it is read).

## The order

RS0; RS1 with RS2 (one session; nothing else can hold 60 players); RS3; RS4 with RS5; RS6 (the
largest); RS7 only if RS6 is not built; RS8's hyperthread test any time the machine is idle;
RS9 when an orchestral piece is wanted.

## A prompt for the session that starts

```text
Read CLAUDE.md, docs/rooms/ORCHESTRA_SCALE_PLAN.md, docs/rooms/ROOM_PLAN.md and
reports/rooms/speed/README.md. Start at RS0 on an idle machine (check first: nothing else
running): measure each room stage's time and peak memory on the Serenade, the synthetic
60-seat layout on one pair, and the takes' disk; write the numbers into the plan's tables in
place of the estimates. Then RS1 with RS2, the agreement and measure checks as the plan's
rules say. Ask me D2 before regenerating any recording; keep every kept recording.
```
