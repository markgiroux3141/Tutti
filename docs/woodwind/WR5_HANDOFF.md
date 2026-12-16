# WR5: the clarinet in the room, the first listening set (handoff, 2026-12-15)

Written at the end of WR4 on `winds-rust`. The plan: [WINDS_RUST_PLAN.md](WINDS_RUST_PLAN.md)
"WR5" (milestones), "The room" (the audit), "Decisions"; the tracker: its "Sessions". WR4's
outcome: its "Status". The room: [docs/rooms/ROOM_PLAN.md](../rooms/ROOM_PLAN.md),
[docs/rooms/SECOND_ORDER_PLAN.md](../rooms/SECOND_ORDER_PLAN.md) (SO2b: a wind is two sources).

## Where things stand

- **The session plays the clarinet** (WR4): `tutti render SCORE.ly --part P --channels F.wav
  --ring-out` writes its 18 channels (the holes' nine about their centre, then the bell's nine
  about its mouth) at 48 kHz, Pa at 1 m, Rust end to end; the line is the Python path's to the
  bit. The style `config/styles/woodwind/clarinet.json` reads a score's marks (an unmarked note
  `nonleg`, grace notes on the beat; `lower_wind.rs`). Scores are in concert pitch, the chart
  concert MIDI 50-82 (D3-A#5).
- **The room already takes a wind's take**: `tutti/rooms/ensemble.py` `takes` (18 channels
  allowed, `CHANNELS`) and `sources` (two sources, `<part>:holes` and `<part>:bell`, placed
  along the bore by `WindKind.places()`, turned by the player's hold, TU Berlin's: bell at Mic 6,
  the pipe's top at Mic 29). `ensemble.takes` has not yet been run on a wind part: the first
  run is the check that the two sides agree.
- **No gain yet.** `sources` multiplies every take by `levels.gain(instrument)`, which raises
  for an instrument missing from `config/rooms/source_levels.json`: only the four strings are
  there. Weinzierl et al. 2018 Table I's clarinet (`levels.WEINZIERL_2018`): ff 110 dB loudest
  note, 102 dB average; pp 53 softest, 69 average (dB re 1 pW). The strings' gains put their
  measured ff on the **average** column (`levels.FF_LW_DB`, `STRINGS` only) by
  `scripts/rooms/strings_levels.py` (a two-octave ff scale, `data/scores/sketches/level_scales.ly`;
  the pp scale measured beside it as a range check).
- **`levels.sound_power_db` takes 1, 4 or 9 channels**: a wind's 18 are two sources at
  different places. Their sum of powers ignores how the two interfere (they are coherent and a
  0.38 m apart along the bore, `spec.places`: holes -0.055 m, bell +0.327 m): a choice to make and source, or measure the pair's power
  in the room engine's free field (the scene with no room) and compare.
- **Not heard yet**: the clarinet through the session (it is the Python path's sound to the
  bit, which the user has heard on K. 622), the clarinet in any room.

## The work

1. **The clarinet's gain**: its ff measured through the session (an ff scale over its range,
   a clarinet part in `level_scales.ly` or a sketch of its own) as sound power over both
   sources, the gain to Weinzierl's ff average written to `source_levels.json` (the strings'
   script generalised, or a wind sibling; `FF_LW_DB` / `PP_LW_DB` beyond the strings). The pp
   scale beside it: our pp to ff against the players' 33 dB (102 -> 69) is a check, not a
   correction (as the strings', whose 15-17 dB against 23-35 was left open).
2. **The seat**: where a clarinettist sits beside the strings (behind the violas / cellos in a
   standard seating; a source for it, or `provisional:`), facing the conductor, the hold
   `WindKind.hold()`.
3. **The passage** (the user's call at the start; propose, then ask): the clarinet alone at the
   mid pair (`ensemble.PAIR_*`, the detailed room `ensemble.FIELD`), and / or with the strings
   (the quartet sketch `data/scores/sketches/quartet_room.ly` with a clarinet line, or a
   passage of a real piece for clarinet and strings in concert pitch as the B♭ clarinet plays
   it). K. 622 is in A: its takes play it as written on the B♭ (CLAUDE.md "Conventions"); a
   K. 622 excerpt for the session needs a `.ly` in the score format (`scripts/scores/`,
   docs/orchestration/SCORE_DIGITIZING.md), the notes from `clarinet_mozart_k622.py`.
4. **The first listening set**: the passage's recording at the mid pair in the detailed room,
   at -20 LUFS, screened first (`tutti/woodwind/describe.py` / `audit.py` on the dry take),
   with the dry take beside it; a README of what each file is and its numbers. Keep every
   heard render. The ear is final.
5. Wrap up: WINDS_RUST_PLAN.md "Status" and tick WR5, CLAUDE.md, ROOM_PLAN.md (the first wind),
   commit on `winds-rust`, the WR6 handoff (the oboe's player into the package).

## Rules

- CLAUDE.md's hard rules: every value sourced (Weinzierl's table, TU Berlin's hold, `design:` or
  `provisional:` for a seat). Loudness-matched listening (-20 LUFS).
- Nothing already heard moves: the strings' takes and gains stay; re-run nothing of the
  Serenade's unless asked, and never delete a heard render.
- Never edit `crates/` while a Rust batch runs; `uv sync --extra digitize` after Rust edits;
  `CARGO_BUILD_JOBS=4` and `OPENBLAS_NUM_THREADS=1` when another project's batches run. The
  detailed room's tail is bound by memory (ROOM_PLAN.md): one recording at a time.
- Targeted tests: `tests/woodwind/test_clarinet_session.py`, the room's own tests touched.

## Paste-ready prompt

```
Work on branch `winds-rust` in the main folder. This session is WR5: the clarinet in the room
and the first listening set. Read docs/woodwind/WR5_HANDOFF.md first, then
docs/woodwind/WINDS_RUST_PLAN.md (WR4's "Status", "The room", "WR5"), docs/rooms/ROOM_PLAN.md
and docs/rooms/SECOND_ORDER_PLAN.md (SO2b), tutti/rooms/ensemble.py and tutti/rooms/levels.py,
and CLAUDE.md's clarinet and room bullets.

1. The clarinet's gain: its ff scale through the session (`tutti render --channels`, 18
   channels, two sources) as sound power, the gain to Weinzierl 2018's ff average (102 dB) in
   config/rooms/source_levels.json; decide (with a source) how the two sources' power is
   summed. The pp scale as a range check against the players' 33 dB.
2. The seat beside the strings, sourced or provisional; the hold is TU Berlin's.
3. Propose the passage (the clarinet alone and / or with the strings, at the mid pair in the
   detailed room) and ask me before rendering it.
4. The first listening set at -20 LUFS, screened by describe.py / audit.py, with a README.
5. Wrap up: WINDS_RUST_PLAN.md Status + tick WR5, CLAUDE.md, ROOM_PLAN.md, commit on
   `winds-rust`, the WR6 handoff.

Rules: CLAUDE.md's hard rules; the strings' takes and gains don't move; never delete a heard
render; never edit crates/ while a Rust batch runs; CARGO_BUILD_JOBS=4, OPENBLAS_NUM_THREADS=1
when another project's batches run; `uv sync --extra digitize` after Rust edits; targeted tests
only.
```
