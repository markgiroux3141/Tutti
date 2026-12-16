# WR4: the clarinet in the session and the app (handoff, 2026-12-15)

Written at the end of WR3 on `winds-rust`. The plan: [WINDS_RUST_PLAN.md](WINDS_RUST_PLAN.md)
"WR4" (milestones), "The session is strings-only" (the audit), "Decisions"; the tracker: its
"Sessions". WR3's outcome: its "Status".

## Where things stand

- **The clarinet is Rust end to end on a line of notes.** `tutti_woodwind::player::controls`
  (`crates/tutti-woodwind/src/player/`, the frozen `config/woodwind/clarinet/player.json`) gives
  `clarinet_player.controls`' mouth, tongue and areas to the bit; `tutti_woodwind::spec::play` on
  the frozen `instrument.json` gives `clarinet.simulate`'s sound to the bit, and with
  `directions` its 18 channels (the holes' nine, the bell's nine: SO2b).
  `tests/woodwind/test_clarinet_player_rust.py`, `test_winds_rust.py`.
- **The player's input** is a line of `player::Note` (concert MIDI, onset and written length in
  seconds, `slurred`, velocity on the clarinet's scale: pp 0, p 0.12, mf 0.25, f 0.6, ff 0.85;
  marks by name in `art`: `ten leg nonleg stacc stmo acc sfz fp flz tr trN breath taper`; `shape`:
  the dynamic inside the note as (share, velocity) points; `own`: a note's own value of a
  `Habits` size) and `Habits` (`player.json`'s `plain`, the performances'; `unpractised` for the
  crossing's studies). A breath start's lead outside the frozen table (33 notes x pp/p/mf/0.4/f/ff)
  is played on demand by the instrument (~6 short takes, a few seconds): pass the `WindSpec`.
- **The session is strings-only** (the audit): `tutti-session`'s `library.rs` holds a
  `PlayerProfile` and an `InstrumentSpec` from `tutti-strings` per instrument; `lower.rs` lowers a
  planned part to the strings' `Request` (`LOWERED`, `LOWERED_MARKS`); `render.rs` plays
  `tutti_strings::take` and caches pieces under `TUTTI_TAKE_HASH` (`build.rs`: tutti-strings,
  tutti-numpy, take.rs, dsp.rs). `tutti render --channels` writes 4 / 9 channels a strings part;
  `tutti/rooms/ensemble.py` already reads an 18-channel wind take (`CHANNELS`, `WindKind`).
- **Not the player's yet** (K. 622's script has them): grace notes, portato, its trills' own
  timing, the swells' law (C-006), `MARKS` (a dot as `stacc`, an unmarked note as `nonleg`),
  the human wander (`clarinet_human.HUMAN`). The lowering decides which of these it needs and
  where they live (the player, the lowering, or not yet).

## The work

1. **The family seam**: an instrument in the library is a strings one or a wind one (by its
   `instrument.json`'s `family`); the clarinet's entry reads `config/woodwind/clarinet/`
   (`instrument.json` + `player.json`). The strings' path stays exactly as it is (their takes to
   the bit, their cache keys unmoved).
2. **The lowering of a wind part** to a line of `player::Note`: the notes' seconds (the planners'
   timing, the only planner a wind shares), slurs to `slurred`, dynamics to the clarinet's
   velocities, hairpins and level points to `shape`, the score's articulations to marks (staccato
   -> `stacc`, staccatissimo -> `stmo`, tenuto -> `ten`, accent -> `acc`, sfz, fp, trill -> `tr` /
   `trN`, flutter -> `flz`, the tongued slur, breath starts and tapers: what the score format has
   a word for), a manifest of what is lowered and what is ignored (as `LOWERED` /
   `LOWERED_MARKS`; the window marks the rest "not lowered yet"). Decide with the user where
   K. 622's unmarked-note rule (`nonleg`) and grace notes go.
3. **The take**: the controls, then `spec::play`; the take's seconds from the player
   (`seconds_of` + its tail), its ring past the line (a wind stops when the breath does: check
   what `--ring-out` should mean for it), 96 kHz -> 48 kHz and -20 LUFS as the strings' take
   (`dsp.rs`). Its own cache key (the winds' crates and both frozen files), so neither family's
   pieces move with the other's edits.
4. **`tutti render`** for a wind part (mono, and `--channels` the 18 channels at 48 kHz, Pa at 1 m:
   the room's `ensemble.takes` reads them), the app lists the clarinet; directions off while
   composing (as the strings).
5. **Checked**: a sketch rendered by the session equals `clarinet_player.controls` +
   `clarinet.simulate` on the same line (Python; the samples before the resampler, to the bit);
   the strings' sound checks still pass (`scripts/strings/composer_check.py`).
6. Wrap up: WINDS_RUST_PLAN.md "Status", tick WR4, CLAUDE.md, commit on `winds-rust`, the WR5
   handoff (the clarinet in the room: its gain to Weinzierl's ff, a passage alone or with the
   strings at the mid pair, the first listening set).

## Rules

- CLAUDE.md's hard rules. Bit for bit is the porting gate (Decision 2); the session's take against
  the Python path is the check.
- Nothing audible moves: the strings' takes stay to the bit; the clarinet's sound is today's.
- An edit to `clarinet_player.py`, `clarinet.perform`, `air.perform`, `loudness`'s players' law or
  `fingers.py` needs the Rust player brought level and `player.json` re-frozen
  (`python -m tutti.woodwind.player_spec --freeze clarinet`); avoid editing `air.py` /
  `clarinet.py` (the tunings' caches re-fit).
- Never edit `crates/` while a Rust batch runs; `uv sync --extra digitize` after Rust edits;
  `CARGO_BUILD_JOBS=4` and `OPENBLAS_NUM_THREADS=1` when another project's batches run.
- Targeted tests: `tests/woodwind/test_clarinet_player_rust.py`, `test_winds_rust.py`, the
  session's `cargo test -p tutti-session`, the strings' sound check.
- Known, not WR4's: three failures in `tests/strings/test_strings_rust_plan.py` that are older
  than WR3 (WINDS_RUST_PLAN.md "Status", WR3).

## Paste-ready prompt

```
Work on branch `winds-rust` in the main folder. This session is WR4: the clarinet in the session
and the composer app. Read docs/woodwind/WR4_HANDOFF.md first, then docs/woodwind/WINDS_RUST_PLAN.md
("The session is strings-only", "WR4", "Decisions", WR3's "Status"), docs/orchestration/
COMPOSER_APP.md and docs/orchestration/SCORE_FORMAT.md, and CLAUDE.md's clarinet bullet.

1. The family seam in tutti-session: a wind instrument from config/woodwind/<name>/ beside the
   strings; the strings' path unchanged (their takes and cache keys to the bit).
2. Lower a wind part to tutti_woodwind::player::Note (seconds, slurs, dynamics to the clarinet's
   velocities, hairpins / level points to `shape`, articulations to the player's marks), with a
   manifest of what is lowered and ignored. Ask me where K. 622's unmarked-note rule (nonleg) and
   grace notes should live.
3. The take: player::controls then spec::play, resampled and loudness-matched as the strings'
   take, its own cache key.
4. `tutti render` for a wind (mono and --channels: 18 channels), the app lists the clarinet.
5. Check: a session sketch equals clarinet_player.controls + clarinet.simulate on the same line, to
   the bit before the resampler; the strings' sound checks still pass.
6. Wrap up: WINDS_RUST_PLAN.md Status + tick WR4, CLAUDE.md, commit on `winds-rust`, the WR5
   handoff.

Rules: CLAUDE.md's hard rules; don't edit air.py / clarinet.py (caches re-fit); never edit crates/
while a Rust batch runs; CARGO_BUILD_JOBS=4, OPENBLAS_NUM_THREADS=1 when another project's batches
run; `uv sync --extra digitize` after Rust edits; targeted tests only.
```
