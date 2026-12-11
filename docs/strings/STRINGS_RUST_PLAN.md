# The bowed strings in Rust

Started 2026-12-10 (the user: "our first port of instruments to Rust ... much more structured, so we
can scale this cleanly. The first clean set: the strings, so violin, viola, cello and bass. Determine
what these instruments share so we can make code reusable"). Worktree `../Tutti-strings-rust`, branch
`strings-rust` off main 73ba8c6.

This supersedes the "no Rust for the viola" of VIOLA_PLAN.md and the "ports are the user's call one at
a time" for these four: the user called the port of all four at once.

## Status

Session 1 (2026-12-10): SR1 and the grid (bda079d), the body (a52d1e7). Session 2 (2026-12-10): SR3 (67312b2), SR4.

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
  Not yet: Rust builds the body's step for every take (0.4-1.2 s of eig on the cello and bass).
  SR5 caches it.
- SR5-SR8: not started.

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
| stopping finger | spring + damper growing with the press, the pulp's damper | k, r, width per instrument |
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
- **SR6. The player in Rust, part 1**: the plan (fingering, string choice, bow plan), the bow's
  strokes and dynamics into Controls, `PlayerProfile` as data. Checked against `player.perform`'s
  Controls on test phrases (to rounding; the rng streams go through one seeded generator per item,
  ported exactly or the random draws passed in from Python first).
- **SR7. The player, part 2**: articulations, vibrato and timing rules, the score reader.
- **SR8. A Rust-only render**: score -> Controls -> engine -> 48 kHz WAV, no Python, for each of the
  four. The ear checks one phrase per instrument against today's renders.

## Decisions (the user's; recommended defaults first)

1. **faer for the body's eigendecomposition** (SR2; taken by the user 2026-12-10, built): the one new dependency (pure Rust; nalgebra has
   no general eigenvectors). Alternative: freeze the discretized body as data (no mute or body
   variants built in Rust).
2. **The player's random draws** (SR6): port numpy's PCG64 and its distributions exactly (renders
   bit for bit with Python's), or a Rust generator of our own (renders agree in statistics only, the
   Python player re-seeded from it to compare). Recommended: exact first, while the two coexist.
3. **Where the Rust-only render lives** (SR8): a `tutti-strings` binary / library call here, or the
   native app (NATIVE_APP_PLAN.md).
