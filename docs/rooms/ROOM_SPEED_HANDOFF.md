# Handoff: the room recording, faster (2026-12-14)

For the next session in the worktree `D:\Claude Code Projects\Tutti-room`, on the branch
`room-speed`. The room work is on main (merged 2026-12-14, not pushed: the user, "we can just
merge this to main and then the handoff can start building from main"), and `room-speed`
starts from that commit. The main folder is another session's (the clarinet, its own branch):
work only here. The paste-ready prompt is at the end.

## The outcome (2026-12-14, the same day; merged to main, the worktree removed)

Done in the order below; the record with every time is reports/rooms/speed/README.md.

- Step 0: `scripts/rooms/room_speed.py save` -> reports/rooms/speed/baseline/.
- Step 1: the parts side by side and a take's pieces in threads: 497 -> 163 s, every take
  the baseline's sample for sample.
- Step 2: the rays in Rust (`crates/roomsim/src/field.rs`), equal to `field._bounces_numpy`
  to the bit: the draws are numpy's, passed in bounce by bounce. No tolerance was needed.
- Step 3: the profile (`scripts/rooms/room_tail_profile.py`: the transforms 35 %, the
  envelopes' resampling 23 %, the square roots 14 %) justified a kernel:
  `crates/roomsim/src/tail.rs`, the reference's to round-off.
- Step 4: the basic room's diffuse tail was left (it would end the bit-for-bit agreement with
  VST Experiments): the user's call.
- The Serenade's detailed room: 233 s (rays 38 s, tail 186 s) against this page's table.
  Every time on a shared machine (about 87 % busy); none idle.
- For the ear: reports/rooms/speed/listen/ (old is the kept recording to the sample; new is
  207 dB from it). Heard, the user (2026-12-14): "they sound the same, everything is all good".
- Then the user's two asks (reports/rooms/speed/README.md "The second round"): step 4's
  diffuse tail by the same kernel after all ("I don't really care about bit for bit
  agreement"), and the takes ring out (the cello's cut ending; the Serenade regenerated,
  the files heard before kept in `cut_ending/`). The new ending awaits the ear.
- Idle times at the end: the takes 107 s, the detailed room 127 s, the basic room 31.5 s,
  the six recordings from nothing 339 s.

## What the user asked for

The user (2026-12-14), after choosing the detailed room and the middle pair on the Serenade:
"commit what we have, and then write me up a handoff prompt that I can paste in a new session
to do the work of porting the raytracing and any other worthwhile python to rust, as well as do
the different instrument renders on separate threads for parallelism. We will do this in the
current worktree."

Earlier the same day, the questions this answers: "could we spread the instrument and room
recording calculations across cores to speed things up ... if there's separate instruments to
record, do each one on it's own thread?" and "what part of this is being done on python, and
is this a bottleneck? Woudl this be better ported to rust?"

The aim is the same recording, sooner. Nothing here should change what is heard.

## Where things stand

- Read `CLAUDE.md` ("The room"), `docs/rooms/ROOM_PLAN.md` ("Status", "The big room's field")
  and `reports/rooms/serenade/README.md` first.
- The recording the user chose: Tchaikovsky's Serenade for Strings, bars 1-15, one player a
  part, `reports/rooms/serenade/serenade_mid_detailed.wav`
  (`uv run python scripts/rooms/serenade.py`). The user on these recordings: "ridiculously
  good ... I don't think I would be able to tell that this wasn't a real orchestra".
- Adopted by ear: the room with the big room's field, all four switches (`ensemble.FIELD`),
  and the middle pair (`ensemble.PAIR_*`). `Scene.field` itself still defaults to None (the
  field is a shoebox's; other rooms have none).
- **Keep every Serenade render** (the user: "you're not getting rid of the serenade renders
  are you? I want to keep those"). Never delete a listening file the user has heard without
  asking.

## Where the time goes (measured on the Serenade, 20 engine sources: 5 players x 4 channels)

| step | time | what runs it |
|---|---|---|
| the five takes | 5 min alone (34-89 s a part), 8.5 min on a shared machine | Rust (`target/release/tutti.exe render`), one part after another, one core each |
| the basic room, 4 microphones | 80 s (the diffuse tail 66 s) | `tutti/rooms/shoebox.py`, numpy / scipy; the images' spectra and the older tracer have Rust / GPU kernels (`crates/roomsim`, `tutti/rooms/gpu.py`) |
| the field's rays, five places | 3-4 min (about 40 s a place) | `tutti/rooms/field.py` `trace`: numpy, 400 000 rays bounce by bounce |
| the field's tail at the microphones | 8 min for 4 microphones; 35 min for 6 on a shared machine | `shoebox._traced_tail`'s second loop: numpy / scipy |
| carrying the sound to the microphones, the files | under 30 s | `scene.prints`, numpy FFTs |

The responses are cached by room, places, microphones and code (`scene._key`,
cache/rooms/responses/): a new performance at the same seats skips the room (the Serenade's
re-records: 1-3 min after the takes). So the takes are what is waited for most often, and the
field is what is waited for longest.

## The work, in order

### 0. A baseline before any change

- Save reference outputs: the Serenade's five takes (`reports/rooms/serenade/takes/*_wxyz.wav`)
  and the responses of two scenes, a small one (one source, the middle pair) and the Serenade's
  (`sc.responses(scene)`, both with `field=en.FIELD` and without), as .npy outside the cache
  (the cache keeps only the newest files, and **any edit to a file in `scene.RESPONSE_CODE` or
  to `crates/roomsim` changes the key**, so the Serenade's 41 minutes of detailed responses
  are recomputed after the first edit: copy them first).
- Time each step on an idle machine and on the shared one (another session usually runs;
  say which a number is).

### 1. The takes side by side (small, certain)

- `tutti/rooms/ensemble.py` `takes`: start the parts' `tutti render` together (a pool of
  processes; a cap on how many, by cores and by what else runs). Each part has its own seed,
  so the samples must come out the same as one at a time: check by samples
  (`soundfile.read`), not bytes.
- Then inside a take: `crates/tutti-session/src/render.rs` cuts a part into pieces at rests
  and computes them one after another (`render`, the loop over `todo`); they are independent
  and cached by content. Threads there help the composer app as well. Neither
  `tutti-session` nor `tutti-app` is in `tutti_engines`' hash. Check the take against the
  one-at-a-time take sample for sample.
- Expected: the Serenade's takes from 5 min to about the slowest part's 90 s.

### 2. The field's ray tracer in Rust

- `tutti/rooms/field.py` `trace` (its docstring has the physics): rays from a place in a
  shoebox, mirrored or scattered (Lambert) per wall with odds per band, counted where they
  cross a sphere around each group of microphones, by time bin, arrival direction (96 plane
  waves), band and source channel; what the image sources already carry is left out.
- Build on `crates/roomsim/src/rays.rs` (the port of `polyroom.ray_decay`: threads on the CPU
  in f64, the GPU in f32 with fixed-point sums; random numbers a hash of (seed, ray, bounce,
  draw), the same on both). The field's tracer needs what that one lacks: the count by
  direction and by source channel, the left-out mirrored share, the fade at the hand-over,
  nine bands (`rays.rs` has `BANDS = 7`). A new module beside it keeps the old paths bit for
  bit (`crates/roomsim` is VST Experiments' crate as it came: docs/port/PORT_MANIFEST.md).
- **The Python tracer stays as the reference, with a test that the two agree** (the hard
  rule). It draws from numpy's generator, which Rust cannot replay; `rays.rs` solved that by
  moving both sides to the hashed draws. Either do the same here (the Python reference then
  changes its draws once: say so, and show the room's measures hold) or hold the port to
  statistical agreement: `tests/rooms/test_field.py`'s checks (the rays' count against the
  image lattice in a mirror box, 0.03 dB; the scoring stage's decay 2.3 s at 500 Hz-2 kHz;
  the field's directions) and the microphones' levels on the Serenade within a stated
  tolerance.
- CPU threads first; the GPU (an RTX 3080 is there, memory `use-the-gpu`) if the CPU version
  is not already seconds.

### 3. The tail at the microphones: measure, then decide

- `shoebox._traced_tail`, the loop under "traced tail at the mics". Per group of microphones
  and per engine source: white noise for 96 plane waves (n_fft samples each; the Serenade's
  responses are 140 000 samples), shaped in time by each wave's envelope per band (nine FFTs
  of a 96 x n_fft array), then per microphone a sum over the 96 waves through the
  microphone's pattern and an inverse FFT. About 35 s a (group, source) on the shared machine.
- **Profile it before porting.** The FFTs are compiled already (scipy, `workers=-1`), so Rust
  alone may gain little there; what may gain more: the sources side by side (each holds
  several arrays of 96 x n_fft, about 1 GB by their sizes, unmeasured: cap how many), not
  drawing and transforming
  the same white noise once per group (the draw is per source), the GPU.
- If it is ported, keep the noise's draw in numpy and pass it in, so the port can be held to
  round-off against the Python loop instead of to statistics.
- The basic room's diffuse tail (`shoebox.py`, the same shape of loop near line 600, 66 s) is
  the same question at a smaller size.

### 4. Whatever else the profile shows

Only what the numbers justify. The orchestration (`scene.py`, `ensemble.py`, the scripts) is
not a bottleneck and stays Python for now; the room in Rust end to end is the composer app's
room window's need, a later and larger step (docs/rooms/ROOM_RUST_PORT.md is VST Experiments'
older note on it: a whole scene only 10-25 % faster there, because other stages set the time).

## How each step is judged

- Takes: sample for sample the same as before.
- Responses: round-off where the random draws are kept; where they are not, the room's
  measures (`tutti/rooms/measures.py`: T30, EDT, C80 per band at the far pair and the middle
  pair), each player's level at each microphone (`render.json`), and the files' octave bands,
  each against the baseline with the tolerance stated. Then the user's ear on
  `serenade_mid_detailed.wav` old against new, loudness matched, since that file is the
  reference recording.
- Report times before and after per step, on an idle machine where possible.

## Rules that bite here

- Never edit `crates/` while a Rust batch runs; rebuild with `uv sync --extra digitize` (not
  a bare `uv sync`), with no Python that imported `tutti_engines` or `roomsim` running;
  `CARGO_BUILD_JOBS=4`. Another session shares the machine.
- Three shaders (`crates/roomsim/src/shaders/{head_update,rays,spectra}.wgsl`) are CRLF in
  this working copy and LF in the commits. When git next writes them, roomsim's
  source hash changes and `tutti.rooms.gpu` asks for a rebuild (`uv sync --extra digitize`);
  the responses' cache key changes with it if the backend is not numpy. Expect it once.
- Targeted tests only: `uv run pytest tests/rooms`, `cargo test -p roomsim -p tutti-session`,
  clippy and fmt, ruff on the touched files.
- The Bash tool in this worktree refuses heredocs and compound commands that leave it; write
  scripts with the Write tool.
- `cache` and `real instrument samples` here are junctions into the main folder: never remove
  the worktree before removing them (`cmd /c rmdir`).
- Commit only when the user asks.

## Not this handoff's work (open, the user's calls)

- More bars of the Serenade (bar 16 on: mf, the theme slurred at ff, f at 22, mf at 28, pp by
  35: data/scores/README.md); the soft end will show the instruments' short pp-to-ff range
  (15-17 dB against players' 23-35).
- The breath's bar 8: the cello's and the bass's run into the return sits at the phrases' low
  end (reports/rooms/serenade/README.md).
- The swell and the breath as rules of the player (docs/strings/GESTURES_PLAN.md).
- `scripts/rooms/quartet.py` still records in the basic room; sections of several players;
  the winds' levels; the field for floor-plan rooms; the app's room window.

## The prompt

```text
We're in the worktree D:\Claude Code Projects\Tutti-room, on the branch room-speed (the room
work is on main; this branch starts from it). Read
docs/rooms/ROOM_SPEED_HANDOFF.md and do its work in its order: a saved baseline first, then
the instruments' takes side by side (processes in tutti/rooms/ensemble.py, then the pieces
inside a take in crates/tutti-session), then the big room's field's ray tracer in Rust
(crates/roomsim, the Python tracer kept as the reference with a test that they agree), then
profile the tail at the microphones and port or parallelise only what the numbers justify.

Nothing may change what is heard: takes sample for sample, responses to round-off or, where a
random draw cannot be kept, to the room's measures with the tolerance stated, and then my ear
on reports/rooms/serenade/serenade_mid_detailed.wav old against new. Keep every Serenade
render. Report the time of each step before and after. Don't commit until I ask.
```
