# The composer app: handoff for the player work (the vibrato's shape inside a note)

**Done (2026-12-12, the same night): [COMPOSER_APP.md](COMPOSER_APP.md) "The fourth round" is
the record of what was built, checked and found.** This page stays as what was asked; where the
build parted from it (four more shapes in the same batch, the bow's shapes needing a join, the
ranges), the record says so. "The merge" below was done on 2026-12-12 at the user's word
(680120b on main).

Written 2026-12-12, at the end of the composer's third round. The record is
[COMPOSER_APP.md](COMPOSER_APP.md) ("What is built", "The second round", "The third round",
"Open calls"); this page says what the engine session is to do, where the code is, what must not
move, and what to ask. The prompt to paste is at the end.

## Where things stand

- **The composer works on the violin** in the worktree `D:/Claude Code Projects/Tutti-composer`
  (branch `composer`): `crates/tutti-session` (the session, the edits, the lowering to the
  player's `Request`, the take in Rust alone, pieces cached by content, the command line `tutti`)
  and `crates/tutti-app` (a std-only server; `target/release/tutti-app`, then
  http://127.0.0.1:8377/; the HTML in `crates/tutti-app/web/` is served from disk).
- **Sound checked against the Python path on 2026-12-12** (COMPOSER_APP.md "The sound checks"):
  the session's take is the frozen instrument's to -152 dB on the five violin sketches (the
  vibrato's with and without a style) and on a plain phrase of the viola, the cello and the
  bass. Not run: the articulation sketches on the other three strings.
- **How to check a bowed take** (learned there): both sides' controls must be the same to the
  bit. `np.interp` against the session's own interpolation differs in the last bit, and the
  string grows that to -40 dB (col legno tratto: to another waveform).
  `scripts/strings/composer_check.py` samples both sides with the session's arithmetic
  (`line_samples`, `dynamic_samples`) for that reason; keep to it when the shapes move into the
  player (there the question goes away: both sides call the same player).
- **A note's vibrato shape (`vib_shape`) plays, but outside the player.** `SHARE:X` points on a
  note (the share of the note 0-1, the depth against the player's own 0-2; `"0.3:0 0.7:1"` still
  then vibrato, `"0.3:1 0.7:0"` the other way, `"0:0"` senza). Today `lower.rs` makes the notes'
  shapes one line over the take (`Lowered.vibrato_x`) and `take.rs` `performed` performs the
  request twice (with the vibrato and with `vibrato: Some(false)`) and weighs the fingers' places
  between the two. Exact (the player's vibrato is one factor on the fingers' places), but the
  user: "we should definitely build this into the player so it's not a post effect hack like
  interpolating a vibrato and non vibrato take."

## What the user has decided

- **The shape is per note, on the note's card, not a lane** (a lane was built and taken out).
- **The shape belongs in the player** (above). This session's main task.
- **An open string has no vibrato, and that stays** ("If it's a feature of a violin and not a
  bug, let's keep it as is"): a shape never moves a note off its open string. The window says why
  the note is still and offers the other strings (the note card's string row, the `string` pin).
- **After this session: merge everything back into main and remove the worktree** (the user's
  words; they say when).
- Standing conditions: commit only when asked; ask before any default moves or anything audible
  changes in the instruments; targeted tests only; render only on an idle machine and say a long
  render's cost first; Rust is the source of truth, and anything new that plays is checked
  against the Python path before the user listens; keep COMPOSER_APP.md's status current and say
  when the design turns out wrong.

## The work

### 1. The player takes each note's shape (Python, then Rust, bit for bit)

**The input.** `player.perform(..., vibrato_shapes=None)`: a list of
`(onset_s, end_s, [(share, x), ...])`, one per shaped note, keyed by the onset as `vibrato_notes`
is (`round(t0, 4)`). Rust: `Request.vibrato_shapes: Vec<(f64, f64, Vec<(f64, f64)>)>` with
`#[serde(default)]` (`crates/tutti-strings/src/player/perform/mod.rs`; `Request` denies unknown
fields, so the field must exist before the session sends it). `tutti/strings/player_spec.py`
builds the Rust request from the Python arguments (where `vibrato_notes` is passed, ~line 361);
the cello's, viola's and bass's `perform_plan` pass `**kw` through, so the wrappers need nothing.

**Where the vibrato lives.** One track for the hand, `vib_env` (0 to 1 today), multiplied with
the vibrato's oscillation onto every finger's place at the end:
`fx * (1 + _vibrato(...) * vib_env.a)` (`player.py` ~line 1997; Rust `perform/mod.rs` ~1068).
`new_note(t, p)` writes it per note (`player.py` ~1375, Rust `perform/left.rs` ~384):

- a stopped note with a `vibrato_notes` entry: `_hand_vibrato` (still while the hand shifts or
  slides, then `1 - (1 - VIBRATO_ARRIVE) exp(-t / VIBRATO_GROW_S)` after `VIBRATO_HOLD_S`,
  narrowed to `VIBRATO_END` over the note's last `VIBRATO_END_S`);
- a stopped note without one: from `VIBRATO_START` to 1 over `VIBRATO_ONSET_S`;
- an open string: 0. Trills, natural harmonics and the plucks set it to 0 themselves.

Each write runs from the note's onset to the take's end; the next note writes over it.

**What to build.** Where the note has a shape and a finger, the shape is the envelope over the
note's own span: x straight between the points, held from the onset to the first point and from
the last to `end_s`, and held at the last value after `end_s` (the next note writes over it).
The shape is the hand's intent, so it replaces the hold, the growth and the end's narrowing; the
stillness while the hand shifts or slides stays (`_hand_vibrato`'s `a[i0:ia] = 0`). It works with
or without `vibrato_notes` (the rate and the swing are the style's where given, else the
player's constants). A depth above 1 is a wider swing: check nothing clips `vib_env` to 1.

With no shapes every take must be **bit for bit what it was** (the tests below).

**Points to settle there (decide, say so in the record; ask the user only where it is heard
differently from what they asked):**

- A note's first samples: the shape starts at its first point's depth from the landing, with no
  onset ramp of the player's own. A step in `vib_env` at a note's onset is how the player
  already works (`set_from(t, VIBRATO_START)`), so no join is needed: `lower::VIB_JOIN_S` (20 ms)
  goes with the blend.
- A note the vibrato style leaves still (passagework: the planned swing 0) with a shape: the
  shape multiplies nothing. Recommended: the lowering gives such a note the style's own level
  (as `vibrato::apply_marks` does for molto) when it carries a shape; the player stays simple.
- `player_vibrato` off with a shape on a note: today the take names it unheard
  (`miss("vib_shape (the player's vibrato is off)")`). Keep.

**The port's bookkeeping.** `player.py` moves, so `player_spec.PORTED_SHA256` is updated once the
Rust is level (`tests/strings/test_strings_rust_player.py::test_ported_sources_are_current`
prints the new value). No new constant is expected, so the four `player.json` do not move; if
one is added, re-freeze them (`python -m tutti.strings.player_spec --freeze <instrument>`) and
`test_frozen_profile_is_the_live_one` holds them. `crates/tutti-strings` is in `tutti_engines`'
hash: `CARGO_BUILD_JOBS=6 uv sync --extra digitize` in the worktree after the Rust edit (stop
every Python that imported `tutti_engines` first; the composer's server is not one). The strings'
fits are frozen in `config/strings/`, so nothing re-fits.

**Tests (targeted).**

- `tests/strings/test_strings_rust_player.py`: add shaped notes to a phrase (with and without
  `vibrato_notes`, a shape on a shifted note, on an open string, a depth of 2) and hold Python
  against Rust as the file's other phrases are held; the file's existing tests unchanged and
  passing (nothing moved without shapes).
- `cargo test --release -p tutti-strings` and the session's.
- Before deleting the blend: the new input against the blend where both mean the same (x
  constant on a note; `"0:0"`), on the fingers' places. They differ where the shape replaces the
  hand's own envelope (a note's first 0.3 s on the violin): say by how much.

### 2. The session sends the shape, and the blend goes

- `crates/tutti-session/src/lower.rs`: each shaped note becomes a `vibrato_shapes` entry in the
  request (the take's seconds: the note's `t0`, `t1` as the lowering already has them, with the
  lead in). `Lowered.vibrato_x`, `VIB_JOIN_S` and the shapes' `Line` construction go (`Line`
  itself stays if the level's curve uses it; check). `"vibrato_x"` leaves `content()`, so every
  cached piece with a shape is rendered again: expected.
- `take.rs`: `performed` loses its second performance and its `vibrato_x` argument;
  `render.rs`, `main.rs` (`tutti play`'s `"vibrato_x"` key) follow. The test
  `the_vibrato_s_line_weighs_the_fingers_places_and_nothing_else` goes with it; the lowering's
  shape tests are rewritten on the request.
- `scripts/strings/composer_check.py`: `vibrato_shapes` built from the planned notes as
  `lower.rs` builds it and passed to the instrument's `perform_plan`; the numpy blend and the
  second `perform` go.
- **Open call 4, in the same batch** (the engines' hash moves once): the take's glue shared with
  the binding (COMPOSER_APP.md "Open calls" 4; `take.rs` repeats what `crates/tutti-py` does
  between the player and the engine).
- Then: `composer_check.py data/scores/sketches/violin_vibrato.ly --notes` and the same with
  `--vibrato elman_1919` (about 1 min each): the request the same on both sides, the sound within
  what the other sketches hold. Render the sketch for the user (-20 LUFS) and let them hear it in
  the window; the shape presets should now start a vibrato before the hand's own onset would.

### 3. What else is necessary before the merge

- **The other three strings' articulations through the check** (C1's last line): a plain phrase
  passes on each (`viola_rests.ly`, `cello_rests.ly`, `bass_rests.ly`); the articulation
  sketches exist for the violin only. Make one each (read each instrument's manifest first:
  what is built differs by instrument), `composer_check.py` on
  each (about 2.5-6 min a sketch on the violin; the cello and the bass take ~1.5-2 x). A shaped
  note on each, once the player takes shapes.
- **A piece starts the player from rest** (COMPOSER_APP.md "The sound checks" finding 16, open
  call 10): the hand in first position and the bow as at a take's start, whatever the piece
  before left. One measured case is far outside what another seed moves: the harmonic
  glissando that opens the third piece of `violin_articulations_2.ly`, 12.1 dB louder and on
  another harmonic than in the whole take (seed to seed 1.0 dB). Played as one uncut take
  each: in the whole take -60.6 dB, from the note before it -50.1 dB, as the first note
  -48.0 dB, so the hand's starting place is not the whole cause. First find out what is (the
  bow's direction and its place along the bow at that note in each take; `tutti request
  --notes I..J --take` then `tutti play` gives an uncut take of any range), then put the choice
  to the user with the takes to hear: leave it, or carry what matters over a cut (the session's
  side: `Request.position`, `bow_dirs`). It may equally be a fault of the harmonic glissando
  itself (a note that speaks at -60 dB in one history and -48 in another is fragile).
- **A note the player has no place for plays nothing, silently** (`perform/mod.rs` `note_on`:
  `choose` returns None and the note is skipped; Python the same). The session now refuses a
  `string` pin that can't reach its note (`session::strings_reach`), so the composer no longer
  gets there by that road. Whether the player itself should refuse such a take is a change of
  the player's behaviour: put it to the user, don't make it.
- **Docs level with the code:** COMPOSER_APP.md (status, "The player work" marked done with what
  was decided, steps, open calls), SCORE_FORMAT.md's `vib_shape` row (it says how the shape
  plays), CLAUDE.md's composer paragraph, docs/strings/STRINGS_RUST_PLAN.md (the player's new
  input, `PORTED_SHA256`), docs/README.md if a page is added.

### 4. To ask the user (one round, with a recommendation each)

- **What else should move inside a note or over a passage** (COMPOSER_APP.md open call 9): the
  vibrato's rate, the bow's place between sul tasto and sul ponticello, the bow's pressure
  against its speed, the tempo drawn, the tremolo's rate. Each is a player input like the
  shape's; if the user wants any of them now, they belong in this same engine batch (one move of
  the hash, one `PORTED_SHA256`). Recommended: the vibrato's rate with the shape (the same code
  path: `vib_rate` is already a track), the rest after the merge.
- The silent note above.
- The piece that starts from rest above, once its cause is known and both takes can be heard.

### 5. The merge (when the user says, not before)

Nothing on `composer` is committed yet (three rounds and this session's work): commit when the
user asks, in pieces that read (the score format's term and the fill fix; the session and the
app; the player's input; the docs). Then main: check `git status` in main's folder first (the
bassoon session's work was uncommitted there on 2026-12-12; the user closed that session, but
its tree may still hold changes: ask before anything there), bring main up to `strings-rust`'s
merge if it is not yet (`git merge-base --is-ancestor strings-rust main`), merge `composer`,
`uv sync` in main, the targeted tests, and copy what a worktree does not carry (the sketches are
in git; `cache/composer/takes/` is not and can be left). Remove the worktree and the branch only
at the user's word. `../Tutti-strings-rust` is fully merged too and waits for the same word.

## Setting up

- The session opens in the worktree itself: `D:/Claude Code Projects/Tutti-composer`, branch
  `composer`. Its `.venv` exists; run with `uv run --no-sync` until a crate under `tutti-py`'s
  cache keys changes (`tutti-strings` will), then `CARGO_BUILD_JOBS=6 uv sync --extra digitize`.
- Complex shell lines are refused in this worktree (a guard): write patch and runner scripts
  with the Write tool and run them as one plain command.
- The composer's server holds `target/release/tutti-app.exe` while it runs: stop it before
  building `tutti-app`. An unsaved score in it is lost on a restart: save it or carry its text
  over (`/api/state` then `{"op": "text"}`) first.
- One server, port 8377, the user's session: no second copy beside it.

## The prompt

```
We are finishing the composer app's engine work, in the worktree
D:/Claude Code Projects/Tutti-composer (branch composer; open the session there, or EnterWorktree
with that path). Read its CLAUDE.md, then docs/orchestration/COMPOSER_PLAYER_HANDOFF.md, then
docs/orchestration/COMPOSER_APP.md ("The third round", "The player work", "The sound checks",
"Open calls"), and the code the handoff points to.

The main task: a note's vibrato shape (vib_shape: start still and swell into the vibrato, or the
other way) becomes the player's own input, in tutti/strings/violin/player.py and in
crates/tutti-strings, bit for bit between the two, with PORTED_SHA256 updated. Then the session
sends it and the take's second performance (the blend of a vibrato and a non-vibrato take, a post
effect I don't want) is deleted, with the check script's copy of it. With no shapes every take
must be bit for bit what it was. An open string stays still: that is the violin.

Before editing the player, put the handoff's questions to me in one round with your
recommendation (what else should move inside a note in this same engine batch: the vibrato's
rate, the bow's place, its pressure, the tempo, the tremolo's rate; and the note the player
silently skips when it has no place for it).

Then do the rest the handoff lists as necessary before the merge: the articulations of the
viola, cello and bass through composer_check.py, open call 4, why the harmonic glissando plays
12 dB louder after a cut than inside the whole take (find the cause, then give me the takes to
hear and the choice), the docs level with the code. Check everything new that
plays against the Python path before I listen, then give me the vibrato sketch to hear in the
window (http://127.0.0.1:8377/, one server, my session).

When that is done and I have listened, we merge everything back into main and clean up the
worktree: the handoff's "The merge" says how, and nothing in main's folder is touched before I
say so.

Conditions: commit only when I ask. Ask me before any default moves or anything audible changes
in the instruments. Targeted tests only. Render audio only when the machine is idle, and say what
a render will cost before starting a long one. Rust is the source of truth. Keep COMPOSER_APP.md's
status and steps up to date as you go, and tell me when something in the design turns out wrong.
```
