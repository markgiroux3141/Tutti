# The composer app: handoff for the first build session

Written 2026-12-12, at the merge of `strings-rust` into main. The design is
[COMPOSER_APP.md](COMPOSER_APP.md); this page says where things stand, what the user has decided,
what to ask first, and how to set the session up. The prompt to paste is at the end.

## Where things stand

- **Nothing of the app is built.** What exists is the design (COMPOSER_APP.md), the four live
  violin mockups in HTML and SVG ([mockups/violin/](mockups/violin/index.html): fingerboard, string
  lanes, note card, playable grid; `violin_core.js` is a JavaScript stand-in for the player's
  answers, nothing plays) and the earlier rounds ([VIOLIN_COMPOSER.md](VIOLIN_COMPOSER.md),
  [COMPOSER_SCOPE.md](COMPOSER_SCOPE.md), [ORCHESTRATION_PLAN.md](ORCHESTRATION_PLAN.md)).
- **Everything under it is on main since 2026-12-12** (docs/strings/STRINGS_RUST_PLAN.md SR1-SR7):
  the score format (`crates/tutti-score`, [SCORE_FORMAT.md](SCORE_FORMAT.md)), the planners with
  reasons and pins (`crates/tutti-plan`: timing, bowing, gestures, vibrato, fingering), the Rust
  player (`crates/tutti-strings/src/player`, a `Request` to Controls) and the Rust engine with the
  four instruments as frozen specs (`config/strings/*/instrument.json`, `player.json`,
  `manifest.json`). The stopping finger is a body (the pad), its landing a gesture (`landing_x`),
  each bow start a gesture (`attack_x`).
- **The path from a score to sound today is a Python script by hand:**
  `scripts/strings/landing_listen.py` (score text, `tutti.score.fill`, `tutti.score.plan.part`,
  then `_events` builds the player's keys from the planned notes, the instrument's Python wrapper
  calls the Rust player and engine, -20 LUFS). It lowers only notes, levels, slurs and the two
  gestures. It is the model for the lowering, not the lowering.
- **A take costs about 1-1.5 s per second of music a part** (the pad's cost included); a 10 s
  phrase is 10-15 s.

## What the user has decided

- **The window is HTML in the browser** (2026-12-12: "the html version of the UI"; COMPOSER_APP.md
  decision 1, option A: the session behind a local server, the views in the browser). A native
  window later is not decided.
- **Merge first, then a new worktree for the app** (decision 6; done: this page is in the merge).
- Earlier (memory and the plans): Rust is the source of truth, Python for experiments; one
  standard score format with defaults where the score is silent; every gesture is a rule, a drift
  of a set degree and a per-note override; a landing takes 100 ms at most.

## What to ask the user first (one round, with the recommendation)

COMPOSER_APP.md's decisions 2-5, none answered:

2. **The first screen:** the grid with the inspector (recommended), or the string lanes first.
3. **The inspector's scope:** only what the instrument plays (recommended), or the whole vocabulary
   with "not built" marked.
4. **When to render:** on a button (recommended: the machine is shared), or after each edit.
5. **Where the session lives:** a new crate `tutti-session` with a command line (recommended), or
   inside `tutti-strings`.

And one this page adds:

6. **The order:** the design's order is C1 (the lowering and a Rust-only render), C2 (the session),
   C3 (cached takes), then C4 (the first window). The user asked for the UI, so the recommendation
   is a thin slice end to end first: a lowering that covers what `landing_listen.py` covers
   (notes, rests, levels, slurs, `attack_x`, `landing_x`), a session that opens a score, views it
   and renders it, the local server, and the first screen with Render and a playhead; then widen
   term by term (each term reaching the player is checked against today's Python path), then
   editing, then the cache. Say so and ask.

## Rules the lowering must carry

- **Joined notes' keys overlap 10 ms**, as `tutti.strings.violin.score`'s do. A key that goes up
  exactly as the next goes down is read by the player as the bow leaving: a falling note's finger
  then lifts 0.23 s late through a damping touch (two listening scripts had this fault;
  reports/strings/gestures/finger/pad/README.md "The lift's pull-off").
- **A take with torsion, col legno battuto or snap pizzicato plays the clamp**, not the pad
  (`spec.rs` `pad_for` decides; nothing for the lowering to do but not to fight it).
- **The player's per-string limits on `attack_x`** (`player.ATTACK_X_RANGE`) and the landing's
  100 ms cap bind in the player; the UI should show the bound value, not the asked one.
- Listening files are -20 LUFS.

## Housekeeping left from C0

- The manifests lack the vocabulary's `divide` and `tonic`.
- Stale lines: SCORE_FORMAT.md's "not built yet" list; CLAUDE.md's "Planned, nothing built: ...
  the orchestration suite"; the "13-16 x real time" of the Python engine in CLAUDE.md's ensembles
  line; ORCHESTRATION_PLAN.md points at a NATIVE_APP_PLAN.md that is not in this repo.
- `scripts/strings/gestures_listen.py` sends one key with no overlap (its last bow change); its
  takes were heard as they are.

## Setting up

- **Where to start from.** The merge of main and `strings-rust` is the tip of the branch
  `strings-rust`. Main is moved up to it only when the session working in main's folder (the
  bassoon's, uncommitted on 2026-12-12) is at a stopping point. So: if
  `git merge-base --is-ancestor strings-rust main` succeeds, start from `main`; otherwise from
  `strings-rust`. Never check anything out in main's folder.
- The worktree: `git worktree add "../Tutti-composer" -b composer <start>` (run from main's
  folder; it only adds a folder beside it), then
  `EnterWorktree(path="D:/Claude Code Projects/Tutti-composer")` (`EnterWorktree(name=...)` refuses
  on this machine: the drive letter's case).
- Its own `.venv`: `CARGO_BUILD_JOBS=6 uv sync --extra digitize` there (about 5 min; it builds
  `tutti_engines`). Run with `uv run --no-sync` afterwards unless a crate changed.
- Line endings are LF by `.gitattributes`; check `git ls-files --eol | grep -v "w/lf"` shows only
  binaries before the first run.
- `cache/` and `real instrument samples/` are not in a worktree (ignored). The strings need
  neither: their fits are frozen in `config/strings/`. Anything that re-fits (woodwinds, brass,
  the tone studies) belongs in main, not there.
- Main's folder may hold another session's uncommitted work (the bassoon's, on 2026-12-12).
  Leave its tree alone: no checkout, stash, merge or `uv sync` there.
- `strings-rust`'s old worktree (`../Tutti-strings-rust`) is fully merged and its listening files
  are copied to main's `reports/strings/gestures/`; it can be removed when the user says.

## The prompt

The session may be opened in main's folder, where this page does not exist until main is moved
up: so the prompt sets the worktree up first and reads there.

```
We are starting the composer app: the HTML UI I will use to compose. I want to place notes, shape
the phrase with every option the instrument plays, render, and listen. Strings first (the violin,
then the viola, cello and bass from the same code). The window is HTML in the browser over a
local server; the music lives in Rust behind it.

Set up first, before reading anything. This folder (main) has another session working in it with
uncommitted changes: do not touch its working tree (no checkout, stash, merge, uv sync or file
edits here). The work this builds on is merged on the branch strings-rust and may not be in main
yet, so the plans you need may not be in this folder. Make a new worktree beside it:

  git merge-base --is-ancestor strings-rust main   (exit 0: start from main; otherwise from strings-rust)
  git worktree add "../Tutti-composer" -b composer <main or strings-rust>

then EnterWorktree with path "D:/Claude Code Projects/Tutti-composer" (by path; by name it
refuses on this machine), and build its own .venv there: CARGO_BUILD_JOBS=6 uv sync --extra
digitize (about 5 minutes).

Then, in the worktree, read its CLAUDE.md (it differs from the one loaded here), then
docs/orchestration/COMPOSER_APP_HANDOFF.md and docs/orchestration/COMPOSER_APP.md, and what they
point to as you need it (the live mockups in docs/orchestration/mockups/violin/,
VIOLIN_COMPOSER.md, SCORE_FORMAT.md, docs/strings/STRINGS_RUST_PLAN.md "SR8",
scripts/strings/landing_listen.py for today's path from a score to sound).

Before building anything, put the handoff's open decisions to me in one round, each with your
recommendation (the first screen, the inspector's scope, when to render, where the session
lives, and the order: a thin slice end to end first, or the design's C1-C3 before any window).
Then build in the order I choose, and show me something I can open in the browser as early as
you honestly can.

Conditions: commit only when I ask. Ask me before any default moves or anything audible changes
in the instruments. Targeted tests only. Render audio only when the machine is idle, and say
what a render will cost before starting a long one. Rust is the source of truth; anything new
that plays is checked against today's Python path before I listen. Keep COMPOSER_APP.md's
status and steps up to date as you go, and tell me when something in the design turns out
wrong.
```
