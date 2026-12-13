# The bowed strings in Rust

Started 2026-12-10 (the user: "our first port of instruments to Rust ... much more structured, so we
can scale this cleanly. The first clean set: the strings, so violin, viola, cello and bass. Determine
what these instruments share so we can make code reusable"). Worktree `../Tutti-strings-rust`, branch
`strings-rust` off main 73ba8c6. **Merged into main 2026-12-12** (SR1-SR7, the finger as a body,
the gestures); SR8 goes on with the composer app (docs/orchestration/COMPOSER_APP_HANDOFF.md).

This supersedes the "no Rust for the viola" of VIOLA_PLAN.md and the "ports are the user's call one at
a time" for these four: the user called the port of all four at once.

## Status

Session 1 (2026-12-10): SR1 and the grid (bda079d), the body (a52d1e7). Session 2 (2026-12-10): SR3 (67312b2), SR4 (615ce85).
Session 3 (2026-12-10/11): SR5 (the cache, the instruments' route through the spec, the violin and
viola on Rust).

- **The stopping finger as a body (2026-12-11, outside the SR steps; docs/strings/FINGER_PLAN.md,
  reports/strings/gestures/finger/pad/README.md):** adopted by ear and the default on the four
  instruments. In the engine (`pad.rs`), in the spec (`PadSpec`, the frozen specs re-frozen) and
  in the reading of the player's press tracks (`pad::forces`, bit for bit with `pad.forces` on
  the test phrases); `tutti/strings/violin/pad.py` and `engine.py` stay the reference. A take
  with torsion, col legno battuto or snap pizzicato still plays the clamp (`spec.rs` `pad_for`).
  SR8's Rust-only render needs nothing more from Python for it.
- **SR0 (this plan): done.** The audit below says what the four share.
- **SR1 (the engine as components): done.** `crates/tutti-strings` is split into modules (`num`,
  `grid`, `body`, `friction`, `bow`, `finger`, `pluck`, `engine`); `bowed.rs` is gone (the binding's
  `bowed_run` and its JSON model are unchanged). Checks:
  - `src/split_check.rs`: the components against a frozen copy of the monolith (`src/legacy.rs`,
    test-only) on 8 synthetic four-string instruments that between them take every branch, every
    output bit for bit. It caught one slip on its first run (the ribbon's hair compliance left out of
    the contact's). It also held through SR3's changes to existing paths (the bridge, the pluck, the
    bounce's stop), then both files were deleted (SR3 settled the engine's shape).
  - `tests/strings/test_bowed_rust.py` (the 15 agreement tests against the Python reference) pass.
  - A 2.95 s cello phrase through `bowed_run`: the same output digest from the old build (main's
    venv) and the new; 1.62 s vs 1.76 s (the contacts' reads no longer allocate).
- **SR2 (the builders): done.** `grid::build` (Bilbao's operators, `fd.build`'s port) and
  `Grids::stack` are in Rust, exposed as `tutti_engines.strings_grid` for the tests.
  `tests/strings/test_strings_rust_build.py`: bit for bit with `fd.build` on all 24 grids of the four
  instruments as built today (strings, the violin's and cello's torsion, the bass's C extension).
  Two things had to follow Python exactly: scipy divides a sparse matrix by a scalar as a product with
  the reciprocal, and Python's `x ** 4` is the C library's `pow`, not repeated squaring (`powi`).
  The body (`modal.rs`; faer 0.24, decision 1 taken by the user): `BodySpec` (modes, the rocking
  bridge or none, the vertical answer, the mute) builds the continuous system as `bd.state_space` /
  `direct_state_space` / `with_top_mass` / `with_mute` do, and discretizes it exactly (ZOH on the
  eigenbasis) into the engine's `Body`. Exposed as `strings_body_state_space` / `strings_body_step`.
  `tests/strings/test_strings_rust_body.py` on 10 bodies (violin, viola, cello, bass; vertical,
  rigid and fitted mutes): the continuous system bit for bit without a mute (the mute's sums to
  rounding), the step's transfer functions within 1e-8 of numpy's, both within 1e-10 of the exact
  `expm` step, and a cello phrase on the Rust body within 1e-6 of today's. faer's eig needed
  balancing first (LAPACK's `dgebal`, powers of 2, done in `modal::balance`): without it the
  steps were off by 1e-7-2e-4; with it they are as close to the exact step as LAPACK's or closer.
  The time is numpy's (cello 766 states 0.42 s vs 0.49 s, bass 1176 1.21 s vs 1.39 s).
- **SR3 (the Python-only branches): done.** Every articulation of the four now runs in Rust;
  `engine.simulate(engine="rust")` refuses nothing the reference accepts (it refuses what the
  reference refuses, with the same `ValueError`s). New components:
  - `body::Vertical`: the body's own answer to a vertical force (`Body.bv` / `cv`) in the step's
    eigenbasis, the bridge's two motions solved together (`engine::Bridge`; the pulls are T / h,
    the coupling c unused, as in the reference). Python passes it, as it passes the body's step;
    `modal::discretize` doesn't build it yet (SR4).
  - `pluck.rs`: each finger's own pull direction per sample (`Controls.pluck_angle`, a new
    control of `bowed_run`).
  - `board.rs`: the fingerboard (`engine.Board`) under the vertical twins, its rest line kept per
    stop to 0.1 mm as the reference's `round(xf, 4)`.
  - `strike.rs`: the lumped stick (`engine.Strike`) and the struck bow (`engine.StruckBow`: the
    beam's exact step, the Hertz contact bisected, the hold, the wood's slide, the winding's ridges
    with Python's half-to-even `round`); the events ride in the model (`strike.events`).
  - `finger::FingerRow::stop`: the stop (the finger pressed past half nearest the bridge), shared
    by the bounce and the board.
  - `bowed_run` returns a 12th element, (strike_n, strike_bow_m, board_n).
  Checks (`tests/strings/test_bowed_rust.py`, 47 tests, ~2 min with the other two files):
  - the body's vertical drive (c 1 and 0.3);
  - snap pizzicato on stopped notes, the violin, viola and bass as they play it;
  - battuto on all four as played (the violin's and viola's struck bow over the board, the
    cello's struck bow and its lumped stick, the bass with and without its board);
  - the struck bow's hold, slide and ridges.
  The snap's slaps are chaotic: one ulp in the Python reference's own state grows ~100x per 5 ms
  of slapping, the same growth as the engines' difference (window by window), so the snaps are
  compared through 8 ms past the first slap (1e-9 of the peak there). `cello.py` and `bass.py` no
  longer fall back to Python for battuto and snap. Rust vs Python: a second of cello battuto
  1.4 s vs 11.1 s (8x), of violin snap 0.6 s vs 7.6 s (13x).
  Next: SR4, the instrument specs (and the vertical drive in `modal::discretize`).
- **SR4 (the instrument specs): done.** The four instruments are data:
  `config/strings/<instrument>/instrument.json`, written by `python -m tutti.strings.spec --freeze
  <instrument>`. The freeze reads each part from the module's own builders as it plays today (spies
  on `fd.build`, `body.state_space` / `direct_state_space`, `thermal.kernel`; the bows, the fingers,
  the pluck, the struck bow's beam step, the board, the mute, the viola's output high-pass), each
  section with its `sources` (the Python symbol whose comments carry the citations). The one fit a
  take makes, the thermal kernel at the take's bowing speed, is frozen as a table over 2-150 cm/s
  (149 NNLS fits per instrument, ~5 min on 12 workers; reused while its key, thermal.py's source
  and the kernel's arguments, holds).
  Rust: `spec::InstrumentSpec` + a `Take` (torsion, bow, mute, tratto, strikes, scales, probes) ->
  `spec::build` -> `engine::Model`, as `<instrument>.simulate` sets up a take: the grids and their
  vertical twins, the articulation's set-up (battuto, snap: the body's vertical answer, the second
  polarization, the board), the mute, the bow by kind with its kernel (numpy's median of the bowing
  speed, Python's `round(v, 2)`), the pluck, the strike, the board; the output stage is scipy's
  `sosfilt`. `modal::discretize` now builds the body's vertical answer too. Exposed as
  `tutti_engines.strings_run(spec, take, controls...)`, `tutti.strings.spec.simulate` in Python;
  `strings_model` returns the built model as JSON (the model's types now serialize too).
  Checks (`tests/strings/test_strings_rust_spec.py`, 54 tests, ~5.5 min; 109 with the other four
  strings Rust files, all passing):
  - 25 takes (arco on each instrument's own bow, the violin's point bow, the cello's ribbon,
    torsion on and off, the mute on three, tratto on three, pizzicato on four, snap on three,
    battuto on four): Rust's model is the one `engine_rust` builds from `<instrument>.simulate`
    bit for bit (the thermal kernel from the table included), all but the body. The body's step
    is faer's eigenbasis, compared by its responses (within 1e-8, the vertical answer's too).
  - The same 25 takes run on both models: within 1e-6 of each output's peak, the viola's output
    stage included. Chaos limits four of them: the snaps to 8 ms past the first slap, and the
    violin's point bow and tratto to 5 ms past their first sound. Their one-ulp twins (the
    reference with its controls one ulp up) part as fast as the spec's take does. The bass's
    tratto is held to 0.15 s; it holds to 4e-12 through its first note, and the second note's
    slips grow the difference.
  - Each frozen spec equals a fresh one (a stale spec fails), and the kernel's key holds.
  - `test_strings_rust_body.py`: the vertical answer's three responses within 1e-8 of
    `engine_rust._vertical`'s; its four displacements within 1e-10 of the 2 x 2's scale (the
    cello's cross terms are 1e-4 of the diagonal).
- **SR5 (every instrument on Rust): done.** Measured first (the machine loaded by another study, 16 threads at 100 %:
  times ~2-4x idle, ratios hold). Rust's body step was 84 / 64 / 35 % of a 0.25 / 1 / 3 s cello take
  through `spec.simulate` (1.64 s of eig, 766 states) and 88 / 74 / 51 % of the bass's (5.1 s, 1176);
  the violin's and viola's 2-22 % (0.04 s). The first take of a process on the `engine_rust` path
  costs ~14 s: the thermal kernel's NNLS fit, again at every new bowing speed (1 cm/s steps). The
  spec built live costs 24-73 ms once warm (its cold 13-21 s is that fit).
  - **The cache** (`spec::StepCache`, held by the binding per process, 8 bodies): keyed on the body
    as the take builds it (its vertical answer and mute included) and the step. A 1 s take through
    `spec.simulate`: cello 2.63 -> 0.98 s, bass 8.33 -> 1.85 s (loaded). faer runs single-threaded
    (no rayon), so pools pay no contention.
  - **The prebuilt step:** `strings_run` / `strings_model` take an optional `body` (the model's body
    JSON), checked against the take's body (its states, the vertical answer: `spec::prebuilt`).
  - **The route** (the user's call, 2026-12-10: option A with numpy's body step):
    `tutti.strings.spec.play` builds the spec live from the module as it stands (the bows' kernels
    recorded, not fitted), takes the thermal kernel from the frozen table while its key holds (else
    the module's own `bow_model` fit, cached as the direct path's), and passes numpy's body step
    (`engine_rust.body_model`). The take is `engine_rust`'s bit for bit, so no render changes. A
    study's patched constants play, because the spec is read from the same builders. `cello.ENGINE`
    and `bass.ENGINE` "rust" now play `spec.play`; "rust-direct" is the `engine_rust` path, also
    played for a body draw `unit`, a radiation `law`, or what `play` refuses (`spec.Unrepresentable`:
    a bow kind outside the spec, the violin's `THERMAL_SPEED_SCALE`). Bench (1 s phrase): `play`
    1.33 s cello, 1.87 s bass, as the direct path's warm take; the first take no longer fits a kernel.
  - Checks (`test_strings_rust_spec.py`, 87 tests; 142 with the other four files, all passing):
    `play` against `engine_rust` on the 25 takes, every output bit for bit (the chaotic ones whole);
    the cello and bass route through it; a patched hair (cello) and body draw (bass) play on it; a
    stale table's key falls back to the fit; refusals; `unit` plays direct. The cache and
    `prebuilt` in `cargo test` (`spec::tests`). `test_bowed_rust._forced` and the body test now ask
    for "rust-direct" explicitly (else they would compare the route with itself).
  - Caches: no samples moved. `cello_tone.py` / `bass_tone.py` hash `tutti/strings/violin/*.py`
    and the crates: they re-render once, the same notes. Found on the way (for the flip):
    `viola_tone.py` hashes the Python packages but not the crates (with the viola on Rust, a Rust
    change wouldn't re-render it; `cello_tone.py` adds `engines.source_hash()`), and
    `violin_radiation_fit.py` hashes `varimu/violin/*.py`, a VST Experiments path that doesn't exist
    here, so its `bridge_notes_*` caches (24 in main) ignore every code change.
  - **The violin and viola on Rust** (the user's call, 2026-12-10): `violin.ENGINE` (new, with
    `simulate(engine=)`) and `viola.ENGINE` "rust" (was "python", VIOLA_PLAN.md's "no Rust"
    superseded), through `spec.play` as the cello's and bass's. Checks: `test_bowed_rust`'s
    `test_the_violin_and_viola_as_played` (arco, muted, pizzicato, tratto, Python against Rust
    through each `simulate`, within 1e-6 of the peak; tratto is chaotic: the violin's compared
    5 ms past its first sound, the viola's 0.12 s, where the reference parts from its own one-ulp
    twin as fast as from Rust, 5e-7 vs 1e-6 at the end); the route on all four; a patched
    `BODY_VIOLIN` (the ensemble's `--body`) and viola `BODY_UNIT` play. 212 tests pass (the five
    Rust files and the violin's / viola's tests that play through `simulate`).
  - Found by those tests: the viola's body cache keyed on the `unit` argument (None), not the draw
    as resolved, so a study patching `BODY_UNIT` after a first take kept the old body on any
    engine (the route hid it: the spec rebuilds the viola's body). Keyed on the resolved draw now;
    the default body is unchanged.
  - **What the flip moves** (nothing on disk until a script is re-run):
    - Every violin and viola render re-run after it: the scripts through `violin.simulate`
      (`violin_meditation.render`, which 38 scripts use: the repertoire, Tchaikovsky, the
      ensembles' takes, the listening sets; `violin_listen`, `violin_articulations`,
      `violin_col_legno`, `violin_snap`, `violin_spiccato`, `violin_pizz`, ...) and
      `viola.simulate` (`viola_listen`, `viola_articulations`, `viola_tone`, `viola_tuning`, ...).
      How: Python to Rust agree within 1e-6 of the peak where the motion is regular (BLAS's
      summation order); the chaotic stretches (the point bow's attacks, tratto, the snaps' and
      battuto's slaps, raucous slips) take another, equally likely path after 5-120 ms. The level,
      tone and timing are the same; the samples are not.
    - Caches re-rendered once by their keys: `viola_tone.py` (it now hashes the crates and
      `spec.py`, as the cello's), `cello_tone.py` and `bass_tone.py` (`spec.py` added; their notes
      come out the same), `violin_radiation_fit.py` (its key fixed: the violin package, `spec.py`,
      the crates; main's 24 `bridge_notes_*` files are orphaned, ~2 min to re-render).
    - Not keyed on the engine (they would reuse Python-engine results): `violin_ensemble.py`'s
      takes (`mix` reads whatever takes exist: re-render every part of a piece, not some),
      `viola_listen.py`'s saved bridge forces (`listen_forces/`, radiated offline), and
      `violin_anchor.py`'s ladder (only with `VIOLIN_REUSE=1`).
    - `viola_tuning.py` (re-tune after any change to the bow) was fitted on Python; Rust agrees to
      rounding, so the tuning holds.
- **SR6 (the player in Rust, part 1): started 2026-12-11.**
  - **numpy's generator, exactly (decision 2): done.** `random.rs`: `SeedSequence` from a list of
    ints (`_coerce_to_uint32_array`, `mix_entropy`, `generate_state`), `Pcg64` (the 128-bit LCG,
    XSL-RR, `uint64_to_double`), `Generator::standard_normal` (numpy's ziggurat; `ziggurat.rs` holds
    numpy v2.5.4's `ki` / `wi` / `fi` tables, copied literal for literal from
    `ziggurat_constants.h`), `uniform` (`low + (high - low) * u`, numpy's refusals), zlib's `crc32`,
    `player_rng(seed, name)`; each followed from numpy v2.5.4's source. Exposed for the tests as
    `strings_rng_seed` / `strings_rng_u64` / `strings_rng_draws`.
    `tests/strings/test_strings_rust_random.py` (158 tests, ~7 s): over 53 entropy lists (the
    player's ten stream names x 4 seeds, 13 single seeds to 2^64 - 1, lists from empty to 10 ints)
    the pool, the state words and PCG64's seeded state; 2 000 raw u64s, 1 000 doubles, 20 001
    normals each; 4 M normals over 40 streams (every layer, the wedges, > 500 tail draws); the
    player's streams drawn as the player interleaves them (uniforms, scalar and array normals,
    doubles); all bit for bit, first run. Checked on the way: numpy's float64 `sin`, `cos`, `exp`,
    `log`, `log2`, `tan` here are the C runtime's bit for bit (1.7 M values; numpy dispatches AVX2
    on this CPU; on an AVX-512 machine its own SIMD `exp` / `log` would differ from libm).
  - **The player's slicing, scope and profile: taken by the user 2026-12-11** (decisions 4-6;
    "SR6's slicing" below).
  - **The player in Rust: done 2026-12-11, bit for bit.** `crates/tutti-strings/src/player/`:
    `profile` (the resolved profile as data), `npy` (numpy's `interp`, pairwise mean / std,
    `linspace`, `clip`, Python's `round`, C's `pow`), `track`, `hand`, `dynamics`, `noise` (the
    tremor, rosin, wander, both vibratos), `perform` (`mod`: the request, the event loop, the
    assembly; `left`, `bow`, `pluck`; `after`: `damp_open`, `_force_by_dynamic`, the bass's `gate`).
    `perform(profile, request, dynamic)` is `<instrument>.perform_plan` (the request's `wrapper`
    false: `player.perform` alone). Refused (SR7): spiccato, ricochet, a bowed tremolo (a pizzicato
    tremolo plays), the stick's and hair's noise. Python: `tutti/strings/player_spec.py` builds an
    instrument's profile live from the modules (`player.py`'s constants under its `playing()`, each
    key's source `player.KEY` or `<module>.PROFILE`; the hand's table, the bow's knee and the stop's
    lean as numbers, checked to be the functions `PROFILE` installs; the strings as the player reads
    them; the wrapper's after-steps; the noises' `butter` SOS), so a study's patch plays as in
    Python; `--freeze <instrument>|all` writes `config/strings/<instrument>/player.json` (BLAS
    pinned: the cello's and bass's tensions come from a solve whose last bits move with the thread
    count, a property of the Python instruments, found here). `player_spec.perform(instrument,
    events, seconds, **kw)` returns `(Controls, Plan)` through the binding `strings_perform`.
    `tests/strings/test_strings_rust_player.py` (46 tests then, ~2 min): eight phrases per instrument
    (legato and crossings under a swell with hooks, every articulation and `sul_`, portato, double
    and triple stops, pizzicato with its tremolo and glissando, left-hand pizzicato, battuto, snap,
    natural / artificial harmonics and the harmonic glissando, trills (upper too), a planned
    fingering with a slide and a glissando, per-note vibrato, position, tratto), other seeds, the
    ideal player, a caller's force; the release studies (`RELEASE_*`, the hand's and the finger's
    damping, détaché), `DAMP_OPEN`, the bite attack, the crossing's force, portato / louré / the turn
    from rest; the bass's extension; the refusals; frozen = live. Every control, the strikes and the
    plan equal to Python's sample for sample. The one difference met on the way: LLVM rewrites
    `2.0f64.powf(y)` as `exp2(y)`, one ulp off C's `pow` at a tritone's stop; powers go through
    `npy::cpow` (an opaque base).
  - **The instruments play the Rust player: the user's call, 2026-12-11.** `<instrument>.PLAYER`
    "rust" (each module's, as `ENGINE`; "python" the reference): `violin.perform` and the others'
    `perform_plan` go through `player_spec.take`, which plays in Python (returns None) what the
    Rust player doesn't play yet (its refusals, `player_spec.Unplayable`), a study's patched
    `player` function (warned), and any change to the Python it ports: `PORTED_SHA256` over
    `player.py` and the wrappers' sources (`perform_plan`, `playing`, `_force_by_dynamic`,
    `_bow_length`, `_stop_force`, the cello's `_stop_lean`, the bass's `gate` and `place`; warned).
    After editing those: bring the Rust level, pass the player's tests, set the hash
    (`test_ported_sources_are_current` prints it). The takes are the same sample for sample, so no
    render moves; caches keyed on the instruments' modules' bytes miss once. The tests (52, ~1
    min): the four instruments' own routes on "rust" equal "python", the fallbacks.
- **SR7 (the player, part 2): started 2026-12-11.**
  - **The separate strokes: done, bit for bit.** `crates/tutti-strings/src/player/strokes.rs`:
    the bowed tremolo (`bowed_tremolo`, its place `TREMOLO_BETA`, turns, both laws), spiccato
    (`bounced_bow`: `bounce_contact`, `bounce_pulse` with the hair's mass or the rigid bow,
    `spiccato_hair_m`'s bisection, a flying staccato's kept direction, `SPICC_BETA`, the hairs'
    roll `SPICC_ROLL` as `Controls.bow_contact`, the landing study `SPICC_LAND_SCALE` as
    `state_scale`), ricochet (`ricochet_bow`, `ricochet_throw`'s search over numpy's `geomspace`,
    `ricochet_train`, `Plan.bounces`); the stick's and hair's modes (`noise.rs`, scipy's `iirpeak`
    and `lfilter` in `npy`). The Rust player now refuses nothing; `player_spec.take` falls back to
    Python only for a patched function or changed sources. The profiles gained 37 constants
    (re-frozen). Tests: a "strokes" phrase per instrument (four spiccato notes, two under one
    slur; two ricochet groups; an unmeasured and a measured tremolo) and the study switches, all
    first run; 60 tests.
  - **The score format first (2026-12-11):** the user asked for one standard format before any
    score reading is ported.
    - The spec: [SCORE_FORMAT.md](../orchestration/SCORE_FORMAT.md). The user took its four
      recommendations: the LilyPond subset plus our layer, plan and tell, a Rust crate read by
      Python, the four strings first.
    - Built (committed 2d8fd4f): `crates/tutti-score` (the model, the text form, the played view with
      addresses and edits, the vocabulary, the manifests, fill, print), `tutti/score/` (through the
      crate's command line), `config/styles/strings/default.json`, and the four manifests.
    - Proven:
      - every score in `data/scores/` and the flute's Partita read note for note as
        `tutti.performance.score`;
      - 106 of the scripts' Pieces go to the format and back with the same `score.schedule`.
    - Kept separate (the user, 2026-12-11): the score crate is never bound into
      `tutti_engines`, so score edits never move the four engine-hash caches. Python uses the
      command line; a separate `tutti_score` module only if a hot loop needs it; SR8 links the
      crate in Rust directly. SCORE_FORMAT.md "Built" has the rest.
  - **SR7's remainder: the planners as note-based services.** Each of `fingering.py`,
    `bowing.py`, `vibrato_rules`' plan and `timing_rules`' apply is ported to Rust as a function:
    - in: fill's interpreted notes (`tutti_score::fill::Interpreted`);
    - out: per-note fields with a reason (`planned`, the rule and what it read);
    - pins (a field from the score or an edit) are kept, never overridden;
    - plan and tell: every planned field and its reason in the take's JSON.

    Checked bit for bit against Python on the flags Pieces (now readable as scores), as SR6 was.
  - **Fingering and bowing: done 2026-12-11 (f406e84), bit for bit.** A new crate,
    `crates/tutti-plan`, out of `tutti_engines` like the score crate (no engine-hash cache moves),
    reached from Python by its command line (`tutti.score.plan`).
    - `fingering`: `fingering.py` whole (the candidates, both cost forms: the Viterbi's vectorized
      and the repair's scalar, which differ in the leap slide's direction test; the segments at
      chords and harmonics; `start`; the slides and `wants_slide`; `repair`; `greedy` over a
      closure that plays, for SR8). Added: pins on `finger` and `position` as on the string
      (none satisfiable: an error at the note), and each place's reason (the costs paid there and
      the next best place with its extra cost over the whole plan: a backward pass's
      min-marginals).
    - `bowing`: `plan` (direction pins, each stroke's rule: first, alternate, hook, pinned, and
      the other direction's extra cost), `divide_slurs` (pinned divisions made first),
      `schedule_strokes`.
    - `service::plan_part`: fill's part in, the part with `planned` fields out (`string`,
      `finger`, `position`, `slide`, `bow`, `divide`), the pins kept (anything but a style's
      constant), findings for an impossible or a costly pin and a marked slide the hand can't
      make. The style's `planners` ("player": nothing planned, the player decides at render, as
      today) or the call's flags pick what runs. Times are nominal (the printed tempo, no
      rubato) until the timing planner is ported.
    - The score crate gained `INote.bar` / `beat` / `slurred`, the `planned` provenance
      (`Provenance::Planned`, `Alternative`) and the `divide` term.
    - **A Python fault found:** `fingering.py` binds the violin's `finger_of` at import, so under
      `cello.playing()` it plans the cello with the violin's finger table (`bass.playing()` patches
      it; the viola's hand is the violin's). On the flags Pieces it places 617 of 630 cello notes
      differently from the cello's own table. Rust uses each instrument's table. **Fixed in
      Python (2026-12-11, uncommitted, the user's go-ahead):** `fingering.finger_of` reads
      `player.finger_of` at the call, so each instrument's `playing()` table is the one used
      (`bass.playing()`'s patch is now redundant, harmless). What it moves: of the takes on disk,
      only `cello_articulations`' slides take (its repaired C3 and G3 go from finger 3 to 4, the
      same strings, positions and slide onsets); no cache keys on `fingering.py`, and
      `PORTED_SHA256` doesn't cover it. A test per instrument checks the table read.
    - `tests/strings/test_strings_rust_plan.py` (7 tests at f406e84): every flags Piece scheduled
      and planned both ways on each instrument's hand, all equal first run: the divisions (the
      pieces' own limit, which cuts none, and a quarter of the bow: 5 cuts an instrument, the
      spans too), the strokes and directions, four
      fingering styles / slide modes, `repair` at the ports and a sample, a plan from a hand
      (`start`); refusals compared (the violin refuses the cello's, viola's and bass's pieces
      below G3). Places compared: violin 5 110, viola 5 630, cello 3 150, bass 1 635. Then the
      service on the Danse arabe's violin I: planned fields with reasons, the style's "player"
      planning nothing, pins kept and a costly one told. Rust's own tests: pins, hooks, reasons.
  - **Vibrato: done 2026-12-11 (098b656), bit for bit.** `tutti-plan`'s `vibrato`:
    `vibrato_rules`' planning half (the measurement half reads recordings and stays in Python):
    - the styles from both rule files (the violin's and the cello's), the depth given or each
      file's `default_depth`;
    - `schedule_features` (phrases at the marked starts or at gaps of 0.25 s, the local note
      rate), `plan` with each note's rule and factors, `stopped_open_notes` (the open pitches a
      player stops to vibrate, held 0.8 s or slurred up from the string below: the table built
      from the profile's open strings), `apply_marks` with `MOLTO` per instrument (the viola's as
      `viola.py` registers it);
    - in the service, run between the bowing (it reads the strokes) and the fingering (the stops
      become the fingering's `only` on those notes): `vib_hz` and `vib_cents` planned per note,
      the reason the rule's factors (a molto or non note tells the mark, then the unmarked
      rule's reason); a stopped note's `string` is written only when no fingering is planned.
    - The score crate's `Interpreted.phrases` (from `phrase` edits), the phrase starts the rules
      read.
    - Compared with Python on every flags Piece, as `violin_meditation.py` runs it (the plan, the
      stops, the marked plan): 848 plans, 13 760 notes (violin 5 160 in three styles, viola 3 440,
      cello 3 440, bass 1 720), 160 of them moved by a molto / non mark, 456 stops; all equal.
    - The test file is 12 tests now (~35 s with the crates built, ~2.5 min building them): the
      above, the table read per instrument, and the Danse arabe's violin I planned (every note
      molto: "dolente, molto vibrato" in the lexicon; the depth scales the swings above the level).
  - **Timing: done 2026-12-11 (uncommitted).** `tutti-plan`'s `timing`: `timing_rules`'
    planning half (the fitting stays in Python):
    - the 18 features, `final_ritard`, `predict` (the weights summed in the file's order, the
      rall. and the final ritardando the larger), `variation` / `onset_variation` (numpy's
      generator, an inverse FFT summed directly), `timing` (the mean tempo kept);
    - compared with Python on every flags Piece: 1 484 timings (three styles, an amount, the
      three random parts, the default key and the Méditation's keys, a sample of shifts). The
      rules bit for bit; the random part to 3e-14 (decision 7).
    - In the service it runs first (the rest read its seconds): `on_s` / `end_s` planned per
      note, the reason the IOI's ratio and each rule's share, the random part and the tempo
      factor. A part whose every note pins `on_s` / `end_s` (a recording's) keeps them; one
      that pins some is not timed (a finding). The rules read one tempo: a part that changes
      tempo is refused (not built). No hand shifts are read (the scripts pass none).
    - `timing_notes` reads the score as `notes_of` reads a Piece. Checked end to end: every flags
      Piece written as a score, filled and timed by the service, equals Python's timing to 1e-9
      s, except three whose bars the Piece reads loosely (an upbeat on beat 0, a 9/8 bar and a
      1.5-quarter bar placed by four beats; the score's places are the right ones).
    - The format gained: `INote.wbar` / `wbeat` (the printed bar and the quarters into it, by the
      meter: `INote.bar` / `beat` are the old reader's played numbering, which the bar marks
      don't use), `Interpreted.ralls`, `keys` (the key signatures, sounding), `tonics` (the
      `tonic=` edit: the passage's harmony from a bar on, the scripts' `KEYS` tables; the key
      signature where none holds, C where neither), `meter`.
    - **Fixed on the way** (nothing plays fill's output yet, so no render moves):
      - the vibrato planner found its phrase starts by the played bar (wrong for a part not
        starting at bar 1);
      - fill let the style's held level points (held to the next dynamic / to the end) keep the
        written level after a level edit, so a part levelled by edits fell to the style's first
        level at its end; an edit's level now holds until the next written dynamic;
      - two level edits at one place (a step) kept only the second;
      - a bar mark in an upbeat bar (`27@3.89 level=...`) landed a bar early: the upbeat's beats
        now count as `place_in` counts them.
    - The test file: 15 tests (~1 min with the crates built).
  - **Gestures (the user's, 2026-12-11; docs/strings/GESTURES_PLAN.md): G1 built (0251779),
    G2 built (uncommitted).** Each bow start's `attack_x`, a factor on the player's own
    acceleration drawn per note with a measured spread times a degree; pins kept. The players,
    Python and Rust, read it (`perform(gestures=)`, `Request.gestures`) inside per-string limits
    (`ATTACK_X_RANGE`: the cello's C only slower, the bass's E and A only faster); bit for bit
    today's without factors; `PORTED_SHA256` and the four `player.json` updated. Lowering
    (SR8) maps `attack_x` to `gestures`. Next for it: G3, the ear.
    Since 2026-12-12 also `landing_x` (the fingers' landing time, GESTURES_PLAN.md G4):
    `perform(landings=)`, `Request.landings`; lowering maps it to `landings`.
  - **Shapes inside a note (2026-12-12, the composer app's player work;
    docs/orchestration/COMPOSER_APP.md "The fourth round").** Five inputs of the player, Python
    and Rust, each a list of `(onset_s, end_s, [(share, x), ...])` keyed by the note's onset as
    `vibrato_notes` is (`player.py` `_shapes_at`, `_shape_samples`, `_shape_track`; Rust
    `player/shapes.rs`; `Request.vibrato_shapes` ...): the vibrato's depth
    (`vibrato_shapes`: the hand's envelope over the note's span, in place of its own hold,
    growth and end; still while the hand shifts or slides; an open string still),
    its rate (`vibrato_rate_shapes`), the bow's place (`bow_place_shapes`: toward
    `PONT_X_M` or `TASTO_X_M`, with `PONT_FORCE` on the bridge side) and pressure
    (`bow_press_shapes`: `FLAUT_FORCE`, `FLAUT_SPEED` and their mirror; design), and a bowed
    tremolo's rate (`tremolo_rate_shapes`, a whole odd number of strokes kept). With no
    shapes every take is bit for bit what it was (the 94 phrase checks unchanged);
    `PORTED_SHA256` updated, no new constant (the four `player.json` did not move). The
    tests: the phrases `shaped` and `shaped_hand` on the four instruments,
    `test_shapes_say_what_they_mean`, `test_a_shaped_tremolo_follows_its_rate`,
    `test_shapes_that_say_nothing_are_refused` (tests/strings/test_strings_rust_player.py,
    120 tests).
  - **The take's glue is one module (2026-12-12, the composer's open call 4):**
    `crates/tutti-strings/src/take.rs` holds what lies between a performance and the engine
    (the controls' layout, the pads' forces, the model with the body's cached step, the run
    with the output stage: `take::play`, `run`, `model`, `touch`, `rows`, `body_cache`). The
    Python binding (`crates/tutti-py`) and the session (`crates/tutti-session`) both use it;
    neither holds a copy.
  - **Next: SR8** (a Rust-only render reading the format).
- SR8: not started. **A Rust-only render reading this format:** score text, then `tutti-score`
  (parse, unfold, fill), then the planners (SR7), then lowering to the player's `Request`, then
  Controls, the engine and a 48 kHz WAV, with no Python. Lowering maps the interpreted fields to
  the `Request` (SCORE_FORMAT.md "Lower") and is new code. The ear checks one phrase per instrument
  against today's renders. Open (the user's): SR8's home. It is the composer app's first step
  (docs/orchestration/COMPOSER_APP.md C1, which proposes a crate `tutti-session` as its home).

The tone studies' caches (`scripts/strings/cello_tone.py`, `bass_tone.py`) hash the engines' sources,
so they re-render once after this branch, as after any Rust change.

## What the four share (the audit, 2026-12-10)

Each instrument today is a Python module (`violin.py`, `cello.py`, `viola/viola.py`, `bass/bass.py`)
that defines the same parts with its own numbers, hands them to one engine
(`tutti/strings/violin/engine.py`'s `simulate`, or its Rust loop) and plays through one player
(`player.py`, the violinist, re-parameterised per instrument by a `PROFILE` dict of ~40-60 of its
module constants, set for the call by `playing()`).

### Identical physics, only the numbers differ (shared code, per-instrument data)

| part | what it is | where the numbers come from |
|---|---|---|
| string | Bilbao's stiff lossy FD string, bridge end on the body, the nut fixed (`fd.build`) | length, tension, rho_l, EI, two T60 points per string. Each instrument derives the T60s its own way (violin: one constant; cello / bass: Valette's Q law; viola: `losses.json`), so the *derivation* is a fit and the *result* is data |
| torsion | a second grid per string for the surface's twist (`TorsionSpec`) | violin, cello; off by default everywhere |
| tuning | tension set in situ (the bridge's admittance at f0) then by the bow (`tuning.json`) | cello, viola, bass (the violin is nominal); the result is data |
| bow friction | S08's hyperbolic rosin curve with stick and hysteresis | the same 0.8 / 0.4 / 0.2 for all four |
| ribbon bow | 4 contact points across the hair, the hair's longitudinal stiffness | width and stiffness per bow (cello's and bass's scaled by hairs and length) |
| thermal friction | each point's mu(T), Woodhouse 2003's kernel at the take's bow speed, the law (w03 / g04) | violin w03, the others g04; the kernel is an NNLS fit (stays in Python, frozen as a table by speed) |
| rosin noise | per point, its amplitude growing with the sliding speed | cello / viola / bass' own exponents |
| hair waves | the hair's two halves as lossy delay lines | bass on; violin option |
| stick modes, bounce, hand | the bow's modes, its vertical bounce, its inertia along the stroke | stick: violin study; hand: bass on |
| stopping finger | the fingertip as a body (`pad.rs`, 2026-12-11, docs/strings/FINGER_PLAN.md): its pulp, the board under it, the grip seating into the fitted spring + damper (`finger.rs`, which a clamp still is: the bass's gate and keys, a take with torsion, battuto or snap); the press tracks read as forces (`pad::forces`); the strings' stretch | the seated stop's k, r, width, the board's heights, the hand's forces per instrument; the stretch on the violin and the viola only |
| plucking finger | Chadefaux's Kelvin-Voigt pad, the slip, the snap | pad and width per instrument |
| struck bow (battuto) | the bow's FE beam as a state space, Hertz contacts (`struck_bow.py`) | each bow's taper and wood; the beam's modes are a build step (stays in Python, frozen) |
| fingerboard | a one-sided barrier on the vertical polarization (snap pizz) | heights per instrument |
| body | modes driven at the bridge, a mute on the bridge's top, the body's answer to a vertical force | modes per instrument (see below) |
| tratto | the wood's friction mixed with the hair's | the cello's mixture for all |

### Where the mechanisms really differ (few)

1. **The body's construction.** Violin, cello and bass: signature modes + a statistical draw (numpy's
   Rayleigh / chi-square: not reproducible bit for bit in Rust) behind the rocking bridge
   (`body.state_space`). The viola: Maestre's measured modes driven directly at the bridge's top
   (`body.direct_state_space`). Both end as one linear system x' = A x + b F; so the shared part is
   "a list of modes (frozen as data) + an optional rocking bridge + an optional vertical answer + an
   optional mute", built and diagonalized in Rust.
2. **The viola's output filter**: a 2nd-order high-pass at `CANCEL_HZ` on the radiated sound. A
   general output stage (a list of biquads) covers it.
3. **The bass's C extension**: the E string's grid longer (`EXTENSION`), and a gate plus three keys
   as extra stopping-finger columns written from the plan (`bass.gate`). In the engine that is
   nothing new (stopping fingers); it belongs to the player layer.
4. **Battuto**: the violin's and cello's `Strike` (a lumped stick) vs the bowed `StruckBow`. Both
   stay, as two strike models.

### The player

One player (the violinist's `player.py`, 2 700 lines, with `bowing`, `fingering`, `vibrato_rules`,
`timing_rules`, `score`) is shared; each instrument overrides ~40-60 of its constants and a few of
its functions (`finger_of`, `_bow_length`, `STOP_FORCE`). Cello, viola and bass share a second layer
on top, "the cellist's bowing" (a fixed bow distance, the force leaned on the impedance by dynamic,
the stop's lean), with their own numbers. In Rust that is one `Player` with a `PlayerProfile`
struct (the violinist's defaults, each instrument's overrides as data) and the cellist's bowing as
an optional part of it: no monkey-patching.

## The architecture

```
config/strings/<instrument>/instrument.json   frozen by Python (--freeze), every value sourced
        |
        v
tutti-strings::spec      InstrumentSpec (serde): strings, body modes, bridge, bow, fingers, pluck,
        |                strike, board, mute, output stage. Pure data.
        v
tutti-strings::build     grids (Bilbao), the body's state space + its exact diagonal step (faer's
        |                eig), contacts' parameters  ->  engine::Model
        v
tutti-strings::engine    the time loop over components (grid, body, bow, finger, pluck, ...)
        ^
        | Controls (per sample)
tutti-strings::player    (later) score events -> Controls, a PlayerProfile per instrument
```

- **One crate, `tutti-strings`, modules per component.** The four instruments are data, not code:
  adding the fifth string instrument (or a section's seeded variants, STRING_SECTION_PLAN.md) is a
  new JSON, not a new module.
- **Fits stay in Python, results are frozen as data**: the body's statistical draw and radiation fit,
  the thermal kernel (NNLS), the struck bow's FE modes, the loss laws, the tuning. Rust builds
  everything that is arithmetic on that data (grids, state spaces, diagonalization).
- **The Python reference stays** (CLAUDE.md), with a test per stage that Rust agrees with it: the
  engine to rounding (RTOL 1e-6 of each output's peak, the existing test), the builders to 1e-9.
- **Refactors inside Rust are bit for bit**: a frozen copy of the code before the refactor, compared
  sample for sample on synthetic instruments that cover every branch, then deleted.

## Milestones

Each ends with its check passing; the user's ear where the sound could change (it shouldn't, until
SR8).

- **SR1. The engine as components** (done, see Status). No behaviour change.
- **SR2. The builders in Rust** (done, see Status). `grid::build` (Bilbao's operators, as `fd.build`), the body's state
  space (`state_space`, `direct_state_space`, `with_mute`, the vertical answer) and its diagonal step
  (`faer`'s general eigendecomposition; a new dependency, pure Rust). Checked against the Python
  builders (operators to 1e-12, the body's admittance to 1e-9 on a frequency grid; the eig itself
  differs in order and scaling, the step's products don't).
- **SR3. The Python-only branches** (done, see Status). Struck sticks (`Strike`, `StruckBow` with its slide, ridges and
  hold), the fingerboard, the body's own vertical drive (`Body.bv` / `cv`), the per-pluck angle.
  Then every articulation of all four runs in Rust; `engine="python"` only as the reference.
- **SR4. The instrument specs** (done, see Status). `InstrumentSpec` + a `--freeze` per instrument writing
  `config/strings/<instrument>/instrument.json` (with sources), Rust building the engine's model from
  it. Check: the built model's run against `<instrument>.simulate` on the same controls.
- **SR5. Every instrument on Rust.** `ENGINE = "rust"` for violin and viola too (agreement tests per
  instrument), the Python bridge reading the frozen spec.
- **SR6. The player in Rust, part 1** (done, see Status; its scope as decision 5 took it): the plan (fingering, string choice, bow plan), the bow's
  strokes and dynamics into Controls, `PlayerProfile` as data. Checked against `player.perform`'s
  Controls on test phrases (to rounding; the rng streams go through one seeded generator per item,
  ported exactly or the random draws passed in from Python first).
- **SR7. The player, part 2**: articulations (done), then the planners (fingering, bowing,
  vibrato and timing done, `crates/tutti-plan`) as note-based services over the score format's
  interpreted notes, with pins
  and reasons ([SCORE_FORMAT.md](../orchestration/SCORE_FORMAT.md) "Pins and planners").
- **SR8. A Rust-only render reading the score format**: score text -> `tutti-score` (parse, fill)
  -> planners -> lowering to `Request` -> Controls -> engine -> 48 kHz WAV, no Python, for each of
  the four. The ear checks one phrase per instrument against today's renders.

## SR6's slicing (proposed and taken 2026-12-11)

Measured on `player.py` (2 695 lines; an AST pass): 185 module constants (151 scalars, 18 tables,
8 switches that may be None, 5 strings), 42 top-level functions, and `perform`, one function of
1 176 lines with 27 closures sharing ~40 locals (134 constants read). The instruments override 65
keys between them (cello 45, viola 47, bass 62) plus three of the violin module's functions the
player calls (`tensions_n`, `force_scale`, `stop_correction_m`). The overridden functions reduce
to data: `finger_of` is a table on offset - base for all three hands; `place` differs by the
unison played open (a fifth, a fourth) and the bass's extension; `_bow_length` and `STOP_FORCE` are
the cellist's knee (`BOW_KNEE_M`) and lean ramp with their numbers. After `perform` the cello,
viola and bass lean the force by dynamic (`_force_by_dynamic`) and the bass writes its extension's
keys (`gate`). Time: `violin.perform` 1.9 s, `cello.perform_plan` 2.5 s for 7.9 s of music
(loaded machine); the engine takes 13-16x real time, so the player is ~2 % of a take.

Rust modules (`crates/tutti-strings/src/player/`), with the Python each replaces:

| module | Python (lines) | draws |
|---|---|---|
| `profile` + `config/strings/<i>/player.json` | the constants block (~470), PROFILE / VIOLIN_PROFILE, the overrides as data | none |
| `npy` | `np.interp`, mean / var (pairwise), cumsum, linspace, sosfilt (SR4's), C's `pow`, Python's `round` | none |
| `hand` | `Place`, `finger_of`, `place`, `chord_places`, `choose`, trills, harmonics, `touch_press` (145) | none |
| `dynamics` | `dynamics`, `_dynamic_ratios`, `attack_accel`, `pizz_force`, `_bow_length`, `STOP_FORCE`, `sounding_end` (84) | none |
| `track` | `_Track` (30) | none |
| `perform::left` | `x_of`, timing, lift, put, slides, `left_hand`, `chord_hand`, `harmonic_hand`, `new_note`, `_hand_vibrato`, `trill` (331) | "violin fingers" (4 uniforms, 2 normals a move), "violin intonation" (1 a note) |
| `perform::bow` | `articulation_at`, `stroke_at`, `bow_to`, `release`, `damp_released`, `crossing`, `start`, `attack_force`, `bow_change` (210) | none |
| `perform::pluck` | `pluck`, `damp` (76) | none |
| `perform` | the request, `Plan`, set-up (80), the event loop (213), the assembly into Controls (135) | "violin bow" (n normals) |
| `perform::after` | `damp_open` (59), `_force_by_dynamic`, the bass's `gate` | none |
| `noise` | `rosin_noise`, `_wander`, `_vibrato` (stick / hair noise off: refused) (105) | "{name} {m}" per point, "violin bow speed / force / place", "violin vibrato", "violin vibrato cycles" |

Later (SR7): spiccato and ricochet (306), bowed tremolo (50), and the plans read from a score:
`fingering.py` (455, a Viterbi), `bowing.py` (161), `vibrato_rules`' plan (~250 of 512),
`timing_rules`' apply (~200 of 441; its random part is numpy's `irfft`, a pocketfft port or a
decision), `score.py` (387).

## Decisions (the user's; recommended defaults first)

1. **faer for the body's eigendecomposition** (SR2; taken by the user 2026-12-10, built): the one new dependency (pure Rust; nalgebra has
   no general eigenvectors). Alternative: freeze the discretized body as data (no mute or body
   variants built in Rust).
2. **The player's random draws** (SR6; taken by the user 2026-12-11: PCG64 exactly): port numpy's PCG64 and its distributions exactly (renders
   bit for bit with Python's), or a Rust generator of our own (renders agree in statistics only, the
   Python player re-seeded from it to compare). Recommended: exact first, while the two coexist.
3. **Where the Rust-only render lives** (SR8): a `tutti-strings` binary / library call here, or the
   native app (NATIVE_APP_PLAN.md).
4. **SR6's slicing** (taken by the user 2026-12-11: as proposed, "SR6's slicing" above).
5. **SR6's scope** (taken by the user 2026-12-11: `perform` whole). Recommended: `perform` whole (its event loop's own articulations:
   pizzicato, battuto, snap, harmonics, chords, trills, staccato / martelé, slides, gliss, which
   live inside its closures) plus vibrato and the noises, so SR6 plays the instruments' default
   `perform` (natural, vibrato) bit for bit; SR7 the separate stroke generators and the plans from a
   score. Alternative: the plan's literal split (no articulations or vibrato in SR6; checked with
   `vibrato=False`, the loop's articulation branches written twice).
6. **PlayerProfile as data** (taken by the user 2026-12-11: one resolved file per instrument). Recommended: one resolved `player.json` per instrument (the
   violinist's defaults with the instrument's overrides applied, each key's `source` the Python
   symbol, marked default or override), built live from the modules for Python's route (a study's
   patched constants play, as `spec.play`) and frozen by `--freeze` for SR8. Alternative: the
   violinist's file plus per-instrument override files.
7. **Rust the source of truth** (the user, 2026-12-11: "python will only be used for
   experimentation. Everything meaningful will live in rust"; seeded differences in the audio are
   fine). Bit for bit with Python is the porting gate through SR7 (cheap; it catches port bugs).
   At SR8 Rust becomes the reference: Python's renders frozen as a baseline, the agreement tests
   statistical (per-note level, pitch, time to speak, texture, several seeds), the player's
   `PORTED_SHA256` fallback retired, faer's own body step in place of numpy's, new player features
   in Rust only. Where exactness would cost a large port for nothing audible (numpy's `irfft` in
   the timing's random part), agreement to rounding is enough already in SR7.
