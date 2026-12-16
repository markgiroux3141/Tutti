# WR3: the clarinet's player in Rust (handoff, 2026-12-15)

Written at the end of SO4 on `winds-rust`. The plan: [WINDS_RUST_PLAN.md](WINDS_RUST_PLAN.md)
"WR3" (milestones) and "Decisions"; the tracker: its "Sessions". The engine is already data in
Rust (WR1: `config/woodwind/clarinet/instrument.json`, `crates/tutti-woodwind` `spec` / `radiate`,
`tutti_engines.winds_run`), with its directions (SO2b: 18 channels, the holes and the bell). What
is still Python is the player: the line of notes -> the engine's controls.

## Where things stand

- **The take in Rust equals `clarinet.simulate` to the bit** on the same controls
  (`tests/woodwind/test_winds_rust.py`). The controls come from Python:
  `clarinet_player.controls(line, habits, seed)` (682 lines: the marks, the practised crossing,
  `pressed_tracks`) over `clarinet.perform` (`tutti/woodwind/clarinet.py:748`: the breath law
  `loudness.clarinet_players_gamma`, the attack's overshoot, the releases, the soft landing
  `fingers.land_softly`) over `air.perform` (`tutti/woodwind/air.py:551`: the keys' tracks with
  numpy's draws, the breath's noise).
- **The draws**: numpy's `default_rng` via `tutti.core.common.rng(seed, name)`; `uniform` (the
  fingers' bias), `standard_normal` (jitter, speed spread, the breath's noise). The generator is
  ported exactly in `crates/tutti-strings/src/random.rs` (`player_rng`, `standard_normal(s)`,
  `uniform(s)`). Decision 4: **it moves to a shared crate** now (the strings' take hash moves
  once: their cached pieces re-render once; say so in the commit).
- **The filters**: `signal.butter(2, 2 kHz)` + `sosfilt` on the breath's noise (air.py:621),
  `bilinear` + `lfilter` with `lfilter_zi` in `fingers.land_softly`, `np.interp` in the breath
  law and the gestures (`loudness.py`, clarinet.py:657). Fixed designs: freeze the coefficients
  into the spec (the freeze is `tutti.woodwind.spec`), follow the filters' arithmetic in Rust as
  the strings' `dsp.rs` does numpy's.
- **One piece plays the instrument at run time**: `clarinet_player.breath_lead` (a breath-started
  note's lead: the note played from silence on three seeds, the median, cached in
  cache/woodwind/clarinet_player_leads.json). Plan: a frozen table over the chart's notes and the
  levels the score uses, else the Rust engine played on demand with the same median.
- **The K. 622 script adds** grace notes, portato, its trills, the hairpins as `Note.shape`, the
  swells' law (C-006), `MARKS`; the human wander is `clarinet_human.HUMAN`. Not WR3's: the session's
  lowering (WR4) decides which of them move into the player.

## The work

1. **The shared generator**: `random.rs` into a small crate both `tutti-strings` and
   `tutti-woodwind` use; the strings' tests still pass (`OPENBLAS_NUM_THREADS=1`).
2. **`air.perform` in Rust** (the keys' tracks, the tongue, the breath and its noise), then
   **`clarinet.perform`** (the law, overshoot, releases, gestures, the soft landing), each bit for
   bit against Python on test lines; the frozen sizes (`Keywork`, the chart, the laws' tables,
   the filters' coefficients) in `instrument.json` with a fresh-freeze test.
3. **`clarinet_player.controls`**: `written_out`, `key_times`, `events`, every mark (`ten`, `leg`,
   `nonleg`, `stacc`, `stmo`, `acc`, `sfz`, `fp`, `flz`, `tr`, `breath`, `taper`), the crossing
   (`pressed_tracks`, which rebuilds `air.perform`'s draws: keep the two level), `breath_lead`.
4. **Tests** (`tests/woodwind/test_winds_rust.py` or a new `test_clarinet_player_rust.py`): bit
   for bit on lines that cover each mark, a slur across the break each way, a leap down of 9+
   semitones (the tongue's brush), a trill between the clarion's vents, breath starts and tapers;
   `PLAIN` and `UNPRACTISED`; several seeds. Then the take end to end: Rust controls + Rust
   engine = Python controls + `clarinet.simulate`, to the bit.
5. Wrap up: WINDS_RUST_PLAN.md "Status" and tick WR3 (or split it, as the plan allows: 2-3 in one
   session, 3-4 in the next), CLAUDE.md's clarinet bullet, commit on `winds-rust`, the WR4 handoff.

## Rules

- **Bit for bit is the porting gate** (Decision 2); Python stays the reference with a test.
- Nothing audible moves: K. 622's takes stay as they are (no re-render needed).
- `air.py` must stay level with `clarinet_player.pressed_tracks` (CLAUDE.md); editing `air.py` or
  `clarinet.py` re-fits the tunings' caches (`chalumeau.source_key`): avoid editing them; port.
- Never edit `crates/` while a Rust batch runs; `uv sync --extra digitize` after Rust edits;
  `CARGO_BUILD_JOBS=4` and `OPENBLAS_NUM_THREADS=1` when the French horn's batches run.
- Targeted tests only (`tests/woodwind/test_winds_rust.py`, `test_clarinet_player.py`, the strings'
  Rust tests after the generator moves).

## Paste-ready prompt

```
Work on branch `winds-rust` in the main folder. This session is WR3: the clarinet's player in
Rust, bit for bit. Read docs/woodwind/WR3_HANDOFF.md first, then docs/woodwind/WINDS_RUST_PLAN.md
("The players", "WR3", "Decisions") and CLAUDE.md's clarinet bullet.

1. Move numpy's generator (crates/tutti-strings/src/random.rs) to a shared crate; the strings'
   tests still pass (OPENBLAS_NUM_THREADS=1); note the strings' take hash moves once.
2. Port air.perform, then clarinet.perform, to crates/tutti-woodwind, the fixed sizes frozen into
   config/woodwind/clarinet/instrument.json (fresh-freeze test); bit for bit against Python.
3. Port clarinet_player.controls with every mark and the crossing (pressed_tracks), and
   breath_lead (a frozen table, else played on demand).
4. Tests on lines covering each mark and crossing kind, several seeds, PLAIN and UNPRACTISED; then
   the whole take: Rust controls + Rust engine = Python's, to the bit.
5. Wrap up: WINDS_RUST_PLAN.md Status + tick WR3 (or split it), CLAUDE.md, commit on `winds-rust`,
   the WR4 handoff.

Rules: CLAUDE.md's hard rules; don't edit air.py / clarinet.py (caches re-fit); never edit crates/
while a Rust batch runs; CARGO_BUILD_JOBS=4, OPENBLAS_NUM_THREADS=1 when the horn's batches run;
`uv sync --extra digitize` after Rust edits; targeted tests only.
```
