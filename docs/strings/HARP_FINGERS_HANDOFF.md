# The harp's fingers and thumb: a handoff

2026-12-16. The user, after hearing K. 299's entry in the room at drift 1 (adopted): the harp
still has a "midi" quality, "every note plucked by a generic finger that plucks it virtually
the same every time". The ask: "improve the fingers and add a thumb if you think it would help
the sound", and infer the fingering a harpist would use from the passage. This is P1 of
`HARP_PLAYER_PLAN.md` (read its P1 section and "The user's ideas").

## Status (2026-12-16)

F0-F1 built and heard; **parked** at the user's ear ("I don't notice much difference at all"):
reports/strings/harp/fingers/README.md, the code in `fingers_f1.patch` there. F2-F5 not built.

## Where the harp is

- Branch `harp`, a3f9525 (not merged to main, not pushed): the player's drift (degree 1 by ear),
  the harp in Rust (`crates/tutti-harp`), in the composer's session and app, in the room.
  `HARP_RUST_PLAN.md` "Status" is the state; `HARP_PLAN.md` the instrument's tone.
- **One finger plucks every note.** `tutti/strings/harp/finger.py`: a `Pad` (the pulp's spring
  and loss, the skin's mass, friction 0.97, the contact 20 mm along the string) and a `Gesture`
  (grip 3 / 4.5 / 10 N by dynamic, the slide, the turn, the stick phase 0.15 s, the pull's angle
  25 deg, the position, the flick, the placing). The fingertip's end radius is per register
  (`TIP_POINTS`, `TIP_LOW_*`), the position per register (`POSITION_POINTS`). The drift
  (`player.py` `DRIFT`) varies the grip, slide, turn, stick, angle and position per note around
  that one finger.
- The pluck is a real pull and release: the tip lands, grips, sticks while drawing the string
  aside, slips off (`finger.play`); the flick (`Gesture.flick`, strings 14 up) is the stroke
  through a ringing string for fast repeats. A finger set on a ringing string damps it
  (`place_s`).
- The hand is a label (`player.Note.hand`, by middle C in the session's `lower_harp.rs`): it
  only orders notes at one time. No finger is assigned, nothing limits the hand.
- Both engines: Python is the reference (`finger.py`, `player.py`), Rust the source of truth
  (`crates/tutti-harp/src/finger.rs`, `player.rs`; `tests/strings/test_harp_rust.py` at 1e-9 on
  pieces, whole takes statistically). The frozen player is `config/strings/harp/player.json`
  (`python -m tutti.strings.harp.spec --player`), the engine data `config/strings/harp/frozen/`.

## Why fingers might help, and why it must be heard first

- Likely: the sameness the user hears is one fingertip's shape and one direction of pull on
  every note. A thumb is wider and softer, plucks from above and pushes the string away from the
  player where the fingers pull it toward the palm; a softer, wider contact releases the string
  more gradually (a darker, rounder note), another direction puts another share of the motion
  into the board (level and decay). The fingering also times notes (a hand's fingers alternate,
  fingers set ahead damp strings early).
- Not proven: Chadefaux et al. 2012 (JASA 131, 844; `cache/sources/harp/physics/
  chadefaux_2012_harp_plucking_description.pdf`) measured the right hand's thumb, forefinger and
  ring finger ("annular") on string 30 and found their plucking positions within 1 % of the
  length, so they pooled the three. A finger's own sound is in the pad, the grip, the release's
  angle and the timing, not the place. **Gate on the ear before building the fingering search.**

## The steps

| step | what | stop |
|---|---|---|
| F0 | sources: per-finger numbers | |
| F1 | a pad and a gesture per finger, one note at a time; the listening set | **the ear** |
| F2 | the fingering: each note a finger by a search inside the hand's limits; placing ahead | |
| F3 | K. 299's entry with fingers against today's (drift 1), dry, -28 LUFS | **the ear** |
| F4 | Rust: the fingers and the fingering in `crates/tutti-harp`, agreement tests, `player.json` re-frozen, the session's lowering, K. 299 in the room | |
| F5 | docs (`HARP_PLAYER_PLAN.md`, `HARP_RUST_PLAN.md`, CLAUDE.md), commit when the user asks | |

- **F0.** Chadefaux's thesis (2012, `chadefaux_2012_thesis_musician_instrument_harp.pdf`, French;
  its own measurements per finger may be kept apart where the paper pooled them; a table of
  fingertip friction cites Uygur et al. 2010 and Cole et al. 1999 for the thumb), the 2013
  plucking model and the 2012 robotic finger papers in the same folder; the harp methods' rules
  the thesis quotes (thumb, index, middle and ring fingers only, the thumb on the highest string
  of a group and held up). For the pad: the fingertip pulp's measured stiffness and contact width
  by finger (search the biomechanics literature: the thumb's pad against the index's). Every
  value carries its source; `provisional: model knowledge` where none exists. Write
  `reports/strings/harp/fingers/sources.json`.
- **F1.** Fingers as data (`finger.py`: a name -> the `Pad` and the `Gesture`'s differences from
  today's finger, which stays the index's or the pooled one), Python first. One note per
  register (string 30, Chadefaux's, plus a low and a high string) by thumb / forefinger / middle /
  ring at p, mf, f. Check each against Chadefaux's release (displacement, speed, angle,
  polarization: today's finger passes string 30 within his bounds with 3 strict xfails) and
  against the recorded harps (`tutti/strings/harp/analysis.py`, TU Berlin / RWC in
  `cache/sources/harp/references/`). Listening set: invented phrases (the same note repeated by
  each finger, a scale by thumb and fingers alternating), -28 LUFS, beside today's finger.
  **Stop for the user.** If the thumb is not heard as better, say so and stop.
- **F2.** The fingering (`HARP_PLAYER_PLAN.md` P1's constraints: 4 fingers a hand, the thumb on
  top of a group, a span of about a tenth, one finger no faster than ~7.8 Hz, the strings ~14 mm
  apart): a DP or beam search with harp conventions as costs; fingers placed ahead in runs and
  arpeggios (the placing damps a ringing string); report each hand's shifts and what the music
  forces past the limits. The hands: the score's two staves where it has them (K. 299's MIDI has
  both hands: `scripts/strings/harp_mozart_k299.py` `notes`), else the session's middle-C split.
  The drift stays per note on top of the finger.
- **F3.** K. 299's entry (`scripts/strings/harp_mozart_k299.py`, drift 1) with the fingering
  against today's, dry, loudness-matched. **Stop for the user.** A fix heard as better becomes the
  default (no opt-in for the old); keep every heard render.
- **F4.** Port to `crates/tutti-harp` (`finger.rs`, `player.rs`), extend
  `tests/strings/test_harp_rust.py`, re-freeze `player.json`, carry the hand into the session's
  lowering (`crates/tutti-session/src/lower_harp.rs`), rebuild (`uv sync --extra digitize`, then
  `cargo build --release -p tutti-session`), re-render the room take
  (`scripts/rooms/k299_entry.py --drift 1`) and the level (`scripts/rooms/harp_levels.py`).

## Costs and cautions

- Python: a single note ~1-2 min; K. 299's entry ~25 min (`OPENBLAS_NUM_THREADS=2`: the harp's
  renders differ at -40 dB with the BLAS thread count). Rust: a take ~13-15 x real time with its
  ring; the plan ~60 s for K. 299. Estimate before calling a run quick.
- An edit to `finger.py` or `player.py` needs the Rust brought level and `player.json`
  re-frozen. A changed finger moves the drift ladder's and the room's takes: those heard files
  are kept (`reports/strings/harp/pieces/`, `reports/rooms/k299_entry/`).
- Open beside this, not part of it: our pp 15-22 dB under a harpist's softest, C1 24 dB under G1
  at ff (`HARP_RUST_PLAN.md` HR5).

## Paste-ready prompt

```text
Work on the harp's fingers and thumb, on the branch `harp` (a3f9525). Read CLAUDE.md, then
docs/strings/HARP_FINGERS_HANDOFF.md (the plan, steps F0-F5), docs/strings/HARP_RUST_PLAN.md
"Status" and docs/strings/HARP_PLAYER_PLAN.md (P1 and "The user's ideas").

The goal: the harp still sounds a little "midi" because one generic finger plucks every note.
Give each finger and the thumb its own pad and pluck from sources (F0), let me hear one note per
finger first (F1, stop for my ear), then if it helps, infer the fingering a harpist would use
inside the hand's limits (F2), and let me hear K. 299's entry with it (F3, stop for my ear).
Only after I adopt it, port it to Rust and the session and re-render K. 299 in the room (F4).

Python first, every value sourced, loudness-matched listening sets (-28 LUFS), keep every file
I have heard, and commit only when I ask.
```
