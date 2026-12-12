# The composer app: place notes, shape the phrase, render, listen

The user (2026-12-11): "eventually start working on the app that will be visible to the user based
on our mockups. I would like to eventually be able to place notes, and utilize all the options we
built to modify the phrase, and then render audio to listen. Let's start fleshing this out. If
there's anything that needs to be done or finished up before this, we can do that first."

**Status (2026-12-12): a first design, nothing built.** The user's answers so far: the window is
HTML in the browser (decision 1, A), and `strings-rust` was merged first (decision 6, done
2026-12-12). The other choices at the end are the user's. The next session starts from
[COMPOSER_APP_HANDOFF.md](COMPOSER_APP_HANDOFF.md).
Earlier rounds this builds on: [ORCHESTRATION_PLAN.md](ORCHESTRATION_PLAN.md) (the three layers,
OR0-OR9, the first mockups), [VIOLIN_COMPOSER.md](VIOLIN_COMPOSER.md) (the four violin views, live
mockups in [mockups/violin/](mockups/violin/index.html)), [COMPOSER_SCOPE.md](COMPOSER_SCOPE.md)
(the other families), [SCORE_FORMAT.md](SCORE_FORMAT.md) (the format, built).

## What the app does (the first version)

One instrument, one part, a phrase to a page of music. Strings first (the violin, then the viola,
the cello and the bass from the same code: they share the format, the planners, the player and the
engine).

1. **Place notes.** A grid in pitch and time (the playable grid's shading: what the hand reaches
   from the note before, at this tempo), with the staff beside it. Enter, move, lengthen, delete;
   slurs, rests, tempo and meter.
2. **Shape the phrase with everything the instrument plays.** Select a note or a span and the
   inspector lists every term the instrument's manifest marks built (stroke, string, slide,
   vibrato, harmonic, trill, tremolo, chord, mute, contact, dynamics and hairpins, the timing, and
   the gestures: `attack_x`, `landing_x`), each with where its value comes from: written, the
   style's default, your edit, or the player's plan with its reason. Setting one is an edit (a
   pin); clearing it gives it back to the player.
3. **Turn the randomness knobs.** Per take: the seed, the timing's amount and random part, the
   vibrato's depth, the gestures' degree (the attack's, the landing's, each one's own), the
   player's own variation on or off.
4. **Render and listen.** A take of the phrase at -20 LUFS with a playhead over the notes; what
   changed since the last take is re-rendered, the rest is kept.
5. **Keep it.** The piece is a score file (`x.ly` and its edits, SCORE_FORMAT.md): nothing the
   app knows lives anywhere else.

Later versions, in COMPOSER_SCOPE.md's order: the lanes and the fingerboard panel, several parts,
the other families.

## What exists to stand on

| piece | where | state |
|---|---|---|
| the score's model, text and JSON | `crates/tutti-score`, `tutti/score/` | built: parse, format, unfold, fill, provenance, edits with addresses and guards |
| every term and what each instrument plays | `vocab.rs`, `config/strings/*/manifest.json` | built for the four strings (about 33 terms built each); none for winds, brass, harp |
| the planners with reasons and pins | `crates/tutti-plan` (timing, bowing, gestures, vibrato, fingering) | built, a command line with JSON out |
| the player | `crates/tutti-strings/src/player` (`Request` -> Controls) | built, Rust, the default |
| the engine | `crates/tutti-strings` (the specs in `config/strings/*/instrument.json`) | built, Rust: about 1-1.5 s per second of music a part with the finger as a body |
| the views | `mockups/violin/*.html`, `violin_core.js` | live mockups in HTML and SVG; their logic is a JavaScript stand-in for the player's own answers; nothing plays |

All of it is on main since 2026-12-12 (the `strings-rust` branch merged).

## What is missing (to do first)

1. **The lowering: a planned part to the player's `Request`** (STRINGS_RUST_PLAN.md SR8,
   SCORE_FORMAT.md "Lower"). Nothing maps the planned fields to what the player takes; the
   closest script (`scripts/strings/gestures_listen.py`) lowers by hand only the notes, staccato
   and the gestures. Without it the app's Render plays the notes and ignores most of the
   inspector. New code in Rust, tested against the player's `Request` on the pieces we have.
   One rule it must carry (2026-12-12): joined notes' keys overlap 10 ms as
   `tutti.strings.violin.score`'s do; a key that goes up exactly as the next goes down is read
   by the player as the bow leaving, and a falling note's finger then lifts 0.23 s late.
2. **One call from a score to a take, in Rust** (SR8's other half): text -> fill -> plan -> lower
   -> perform -> engine -> 48 kHz audio, no Python. Its home is SR8's open decision; proposed
   below.
3. **The player's answers as calls** (VIOLIN_COMPOSER.md "The player answers, not the UI"):
   `places(m)`, double stops, chords, harmonics, the reach from one place to the next in a given
   time. The planner's and the hand's library functions exist (`fingering::candidates`,
   `Hand::chord_places`, `natural_harmonic`, `artificial_harmonic`); no call exposes them. The
   plan and its reasons are already calls.
4. **Editing as operations on the model.** The format has edits addressed from outside the music;
   inserting, moving and deleting notes are text today. The app needs them on the model, with the
   text written back unchanged elsewhere.
5. **Takes that don't start over.** No audio is cached. A phrase of 10 s takes about 10-15 s to
   render a part, so an edit to its last bar must not cost the first three again: a take is cut
   where the instrument is silent (rests, the ring died), each piece keyed on what it plays
   (notes, fields, seed, style, the engine's hash) and reused.
6. **Housekeeping before any of it:** the worktree's finished work committed and merged (the
   finger as a body, the landing's cap and gesture: done 2026-12-12), so the app
   starts from one tree. Still to do: the manifests lack the vocabulary's `divide` and `tonic`; four stale
   lines (the "13-16 x real time" of the Python engine, SCORE_FORMAT.md's "not built yet" list,
   CLAUDE.md's "the orchestration suite ... nothing built", the missing NATIVE_APP_PLAN.md).

## The shape proposed

**A core in Rust with no window, and a window over it.**

- **`tutti-session`** (a new crate, the library SR8 was waiting for a home for): a session holds a
  score, and answers
  - `open` / `save` (score text),
  - `edit` (insert, move, delete a note; set or clear a field on a note, a span, the part; all
    undoable),
  - `view` (the filled and planned part as JSON: each note's fields with their provenance and
    reasons, the findings),
  - `ask` (places, double stops, chords, harmonics, reach),
  - `render` (in the background, with progress; cached pieces reused) and the audio.

  It links `tutti-score`, `tutti-plan` and `tutti-strings` directly. A command line over the same
  calls (`tutti render x.ly --part vn -o take.wav`) is SR8's render, and what the tests and the
  listening scripts use.
- **The window** talks to the session only through those calls, so it can be replaced without
  touching the music.

**The window: two ways** (the user's call, decision 1):

- **A. The mockups made real: the session behind a local server, the views in the browser.** The
  four HTML and SVG views exist and are live; their JavaScript stand-in is swapped for the
  session's answers, and the browser plays the audio. Fastest to the first phrase heard; every
  later view starts as a mockup anyway. Costs: a small HTTP layer (one dependency in the server
  binary), a browser tab instead of an app window (a native shell can wrap it later).
- **B. A native window from the start (egui, ORCHESTRATION_PLAN.md OR6-OR7).** One Rust program,
  as the plans say the app ends. Costs: the staff, the lanes and the fingerboard drawn again in
  egui before anything is heard, and each new view designed twice (a mockup, then egui).

Recommended: **A now, B when the views have settled.** The session is the same either way, and
nothing in A is thrown away but the thin server.

## Steps

- **C0, housekeeping:** commit and merge `strings-rust` (done 2026-12-12); still to do: fix the
  stale lines, add `divide` and `tonic` to the manifests.
- **C1, the lowering and the render (SR8):** `tutti-session`'s `render` for one part; every built
  term reaches the player; checked term by term against the player's `Request` from today's
  Python paths on the pieces we have (the Danse arabe's parts, the articulation sets), and by ear
  on one phrase per instrument.
- **C2, the session:** open, edit, view, ask, save; the edit operations with undo; the tests on
  the format's own examples.
- **C3, takes that don't start over:** the cut into independent pieces, the cache, progress.
- **C4, the first window:** the grid, the inspector (the note card filtered to what is built), the
  knobs, render and play with a playhead. One instrument at a time, the four strings.
- **C5:** the lanes and the fingerboard panel; findings with one-click fixes ("plan and tell").
- **C6:** several parts and the mix (STRING_SECTION_PLAN.md's sections included).
- **C7, the other families:** each needs a manifest, a lowering to its own player and its
  playability answers (COMPOSER_SCOPE.md's order: brass, harp, woodwinds).

C1 to C3 have no window and are useful alone (every listening script becomes a score file and
one command).

## Open decisions (the user's)

1. **The window:** A (the mockups made real in the browser over a local server), B (egui from the
   start), or A then B (recommended). **The user (2026-12-12): A, "the html version of the UI".**
   A native window later is not decided.
2. **The first screen:** the grid with the inspector (recommended: it is the user's sentence,
   "place notes ... modify the phrase ... render"), or the lanes first (VIOLIN_COMPOSER.md's main
   view; better for strings' choices, more to build before the first sound).
3. **The inspector's scope:** only what the instrument plays (recommended for the first version:
   everything shown can be heard), or the whole vocabulary with "not built" marked
   (VIOLIN_COMPOSER.md's open decision 3).
4. **When to render:** on a button (recommended first: a take is 10-15 s a phrase, and the
   machine is shared with other work), or by itself after each edit.
5. **Where the session lives:** a new crate `tutti-session` with the command line `tutti`
   (proposed), or inside `tutti-strings` (STRINGS_RUST_PLAN.md decision 3's other option; it
   would tie the session to one family).
6. **Merging first:** commit and merge `strings-rust` to main before C1 (recommended), or build
   C1 on the branch and merge later. **The user (2026-12-12): merge first, then a new worktree
   for the app.** Done.
