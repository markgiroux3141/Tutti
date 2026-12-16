# WR6: the oboe's player into the package (handoff, 2026-12-15)

Written at the end of WR5 on `winds-rust`. The plan: [WINDS_RUST_PLAN.md](WINDS_RUST_PLAN.md)
"WR6" (milestones), "The players" (the audit), "Decisions"; the tracker: its "Sessions". WR5's
outcome: its "Status". The oboe's story: CLAUDE.md's oboe bullet,
[OBOE_DEEP_REED_PLAN.md](OBOE_DEEP_REED_PLAN.md), reports/woodwind/oboe/deep_reed/README.md, and
the double-reed record [double_reed/](double_reed/) (read FAMILIES, OPEN, NEXT_STEPS before any
reed work: nothing already falsified gets retried).

## Where things stand

- **The clarinet is in the room** (WR5): its gain to Weinzierl 2018's ff (+5.59 dB,
  config/rooms/source_levels.json, `scripts/rooms/wind_levels.py`; the two sources' interference
  0.01 dB on the scale), seated in a quintet, the first listening set in reports/rooms/clarinet/
  (awaits the ear).
- **The oboe is the deep reed with its per-note player (O-182), and its player is scripts**:
  `scripts/woodwind/oboe_shell_live.py` (the run-time reed: one build, the lips' height and the
  pad's place per sample; `take`) -> `oboe_shell_phrase.py` (every note's practised line of lip
  force and breath from its map `n7`, a tongued note's start, a slur's move; `TUBE` `dn-e1`,
  `MAP`) -> `oboe_shell_gesture.py` (the practised arrivals, `practice_dn-e1.json`) ->
  `oboe_shell_k314.py` (K. 314's passages: `oboe_mozart_k314.perform`'s played notes, the
  dynamic along the line, a vibrato sized per note, D6's fingering). Beside them
  `oboe_shell_play.py` (the reed's builds, the grid), `oboe_shell_tune.py` (the notes' home pad
  places, the tube's retune), `oboe_shell_note.py` (one note's design), `oboe_shell_map.py` (the
  maps read); they import `bassoon_lip_live.py` (`LiveReed`) and `bassoon_lip_follow.py`. About
  4 600 lines of the oboe's own and 2 600 of the bassoon's they lean on.
- **Its data**: reports/woodwind/oboe/deep_reed/ (`tubes/dn-e1*.json`, `note/<note>/n7.json`,
  `note/gesture/practice_dn-e1.json`), the earlier oboe's design (`oboe_design.main_oboe()`,
  `config/woodwind/oboe.json`: the tube design, the chart and the fingers the deep reed uses).
- **K. 314's takes** (reports/woodwind/mozart_k314/, heard: "better than the original oboe") are
  the reference: WR6 moves code, never the sound.
- The deep reed's loop is Rust already (`crates/tutti-woodwind/src/shell.rs` `Shell` / `Live` /
  `Bassoon`, through `tutti/woodwind/depth/shell_rust.py`); round-off per step against the Python
  loop, not bit for bit (`tests/woodwind/test_shell_rust.py`).

## The work

1. **Read and map** the scripts' player path: which functions K. 314's takes actually run, from
   `oboe_shell_k314.py passages` down to `shell_rust`; what is study code (grids, tables, prints,
   experiments) and stays in `scripts/`. Write the map into WINDS_RUST_PLAN.md "Status" first.
2. **`tutti/woodwind/oboe_player.py`** (and, if it grows, a small package beside it): the run-time
   reed's take, the per-note lines, the arrivals, the marks K. 314 uses, on the pattern of
   `clarinet_player.py` (a line of `Note`s with marks by name, `Habits` with every size's source,
   `controls(line, habits, seed)` giving the tracks, a `PLAIN` player). The scripts then import it
   (no second copy). Every randomness through `tutti.core.common.rng(seed, name)` as today.
3. **Its tables as data** in `config/woodwind/oboe/`: the tube `dn-e1`, the notes' `n7` lines, the
   practised arrivals, the home pad places, the reed's build constants: copied with their
   sources, read by the module (the reports' copies stay, they are the studies' records).
4. **Checked**: K. 314's passages sample for sample as today's takes (the same seeds, the Python
   loop and the Rust loop each against itself: a take before and after the move), and a test in
   `tests/woodwind/` on a short line (seconds, not K. 314's minutes; ~40 x real time on one core).
5. Wrap up: WINDS_RUST_PLAN.md "Status" and tick WR6, CLAUDE.md's oboe bullet, the double-reed
   record's README (the player moved, nothing new learned unless something was), commit on
   `winds-rust`, the WR7 handoff (the oboe as data and its player in Rust).

## Rules

- CLAUDE.md's hard rules. Nothing audible moves: K. 314's takes are the gate; a difference is a
  bug in the move, not a choice.
- The double reed's record is the bible: read it before touching anything reed-side; write any
  finding into it.
- Never edit a script a running batch imports (each batch re-imports it). Never edit `crates/`
  while a Rust batch runs; `uv sync --extra digitize` after Rust edits; `CARGO_BUILD_JOBS=4` and
  `OPENBLAS_NUM_THREADS=1` when another project's batches run (not for `test_shell_rust.py`: its
  tolerance is round-off and two cases miss it on one thread).
- Targeted tests: the new oboe player's, `tests/woodwind/test_shell_rust.py`.

## Paste-ready prompt

```
Work on branch `winds-rust` in the main folder. This session is WR6: the oboe's player into the
package. Read docs/woodwind/WR6_HANDOFF.md first, then docs/woodwind/WINDS_RUST_PLAN.md (WR5's
"Status", "The players", "WR6"), CLAUDE.md's oboe bullet, docs/woodwind/double_reed/ (FAMILIES,
OPEN, NEXT_STEPS), and tutti/woodwind/clarinet_player.py as the pattern.

1. Map the path K. 314's takes run (scripts/woodwind/oboe_shell_k314.py -> _phrase -> _gesture ->
   _live -> tutti/woodwind/depth/shell_rust.py, and what they import from bassoon_lip_live /
   bassoon_lip_follow); write the map into WINDS_RUST_PLAN.md "Status".
2. Move the player into tutti/woodwind/oboe_player.py (Note, marks, Habits with sources, PLAIN,
   controls / take), the scripts importing it; its tables as data in config/woodwind/oboe/.
3. Check: K. 314's passages sample for sample as today's, and a short-line test in tests/woodwind/.
4. Wrap up: WINDS_RUST_PLAN.md Status + tick WR6, CLAUDE.md, the double-reed record's README,
   commit on `winds-rust`, the WR7 handoff.

Rules: CLAUDE.md's hard rules; nothing audible moves (K. 314 is the gate); never edit a script a
running batch imports; never edit crates/ while a Rust batch runs; CARGO_BUILD_JOBS=4,
OPENBLAS_NUM_THREADS=1 when another project's batches run (not for test_shell_rust.py); targeted
tests only.
```
