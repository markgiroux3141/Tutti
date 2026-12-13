# The stopping finger, physically

The user (2026-12-11), after hearing the finger-landing probe: a slow finger should sound muffled
while it touches the string but hasn't pressed it to the board; pressing should bend the string and
move its pitch; the board should then give the proper note. "The goal with these instruments is to
get the physics right as long as it's computationally feasible. I think this is worth doing."

Scope: the violin first, then a retrofit to the viola, cello and bass. Branch `strings-rust`,
worktree `../Tutti-strings-rust`. Where it began: docs/strings/GESTURES_PLAN.md (G4's first
candidate) and reports/strings/gestures/finger/listen/README.md (the probe).

## Where things stand

**The finger today** (`engine.Finger`, `engine.py` "the fingers"; Rust `crates/tutti-strings/src/
finger.rs`): a spring and a damper at the stopping point, on both polarizations.
- The press is `player.FINGER_CLOSE_S` long (8 ms, provisional), quadratic in time (`_Track.ramp`
  "press").
- The damper: `r = FINGER.r x smooth(press / clamp_from)`, full at half press.
- The spring: `k = FINGER.k x smooth((press - clamp_from) / (1 - clamp_from))`, from half press.
- The violin's finger (`violin.FINGER`): k 1.1e5 N/m and r 30 kg/s, fitted to S08 Table VI (a
  finger-stopped D's decay). Width 8 mm, no pulp. The cello's (`cello.FINGER`) is k 5e4, r 100,
  fitted to Iowa's stopped decays (CELLO_PLAN.md "The ring", the user's "stop9").

What that does in a landing (`reports/.../finger/listen/README.md`; a point damper absorbs most at
~2 Z0 and pins the string above ~12 Z0; violin D, Z0 0.31 kg/s, r max ~97 Z0):

| landing | muffled (absorbs >25 %) | pinned by the damper alone (new pitch) | spring ("board") |
|---|---|---|---|
| 8 ms | 1-2.6 ms | 2.7 ms | 5.7 ms |
| 100 ms | 13-33 ms | 33 ms | 71 ms |
| 500 ms | 66-165 ms | 166 ms | 354 ms |

So a slow finger sounds late, not muffled.
- The string is pinned by friction long before it reaches the board.
- Pressing doesn't push the string down, so it doesn't stretch it: no pitch glide. The strings are
  linear, and the stop's tuning (`stop_correction_m`) holds the finished press's pitch statically.
- There is no board contact under the finger. The engine has a board (`engine.Board`,
  `violin.BOARD`: the heights over the board per string, a one-sided barrier on the vertical
  polarization, built for snap pizzicato) and the vertical polarization (`simulate(vertical=)`).

The probe's numbers (plain takes, the new pitch held after a slurred landing): 8 ms 14-44 ms,
64 ms 32-52, 100 ms 44-66, 250 ms 95-145, 500 ms 175-220 (the slow slur 42 / 68 / 102 / 168 / 296).

## Sources found

- **Kazennikov & Wiesendanger 2009** (Motor Control 13, 297-309; Vicon at 200 Hz; 6 amateurs,
  4 professionals; separate bows, Sevcik):
  - finger impact (peak velocity) before the bow reversal: -26 +- 17 ms (no shift), -35 +- 27 (a
    shift), -29 +- 9 (one string), -41 +- 13 (a string change);
  - lifts after the reversal: +29 +- 15 ms (and +45..+51 in the string-change task);
  - per-player spreads in Table 1; professionals and amateurs alike.
  - Open text: folia.unifr.ch/unifr/documents/301523.
- **Baader, Kazennikov & Wiesendanger 2005** (Cognitive Brain Research 23, 436-443; 100 Hz):
  - the finger's velocity peaks at the impact and drops abruptly (a tap);
  - slow, gentle placements only in descending runs, under a higher finger still sounding (they set
    the pitch, not the onset);
  - the finger-bow timing's spread is ~20 ms SD, unchanged by tempo.
  - folia.unifr.ch/unifr/documents/300019.
- **Kinoshita & Obata 2009** (JASA 126, 388; a force sensor in the fingerboard), as cited: the
  finger's force is 2.7 N on average, ~1 N at fast tempi, up to 5 N loud. **Obata & Aiba 2016**:
  peak 4.5 N slow, 1.7 N fast. The original's force-time curves would give the press's time course;
  not read yet (the user may fetch it).
- Not found: how long the landing takes (the cameras were too slow), the fingertip's impact speed,
  the pad's stiffness and damping against a string.

## The design (to settle in F0)

The finger as a body, not a press ramp:
1. **The fingertip** is a pad: a mass on the player's force (Kinoshita & Obata's 1-5 N, by tempo and
   dynamic), with the pulp's stiffness and damping, moving down onto the string's vertical
   polarization. The player gives a force profile (or a descent with a speed at impact: Baader's tap)
   instead of the press ramp.
2. **The grip:** the pad holds the string's horizontal (bowed) motion by its contact. That is
   friction under the pad's normal force, or a damper growing with it, so a light touch damps and
   muffles, and a firm one pins.
3. **The board:** the string pushed down onto `engine.Board` under the finger; there the stop is
   the board's contact (the string's length to the bridge from where it leaves the board).
4. **The stretch:** the string's tension rises with its deflection. Kirchhoff-Carrier,
   T = T0 + (EA / 2L) * integral of u_x^2, per string per sample (an O(N) sum, then the grid's
   wave speed). This gives the pitch glide as the finger presses. It is also the strings' own
   amplitude-dependent pitch, which is in none of our instruments now; it could move other things
   (pizzicato, loud attacks), so check them.
   - Each string's EA: the makers' figures where they exist (Thomastik, Pirastro), else
     provisional.
5. **The tap:** the pad arriving with speed puts an impulse into the string (the hammer-on's tick).

Feasibility, to measure in F1:
- 1-3 are contacts the engine already solves implicitly (the bow's normal force on the vertical
  polarization, the board, the plucking pad's grip).
- 4 changes the grid's update every sample. Its stability, and whether faer's body step and the
  frozen kernel table (SR5) survive a time-varying tension, are the risks.

## Checks against reality (before anything becomes a default)

- The stopped string's decay: S08 Table VI (violin D x 0.661 vs open) and, for the cello, Iowa's
  stopped decays (CELLO_PLAN.md "The ring": "stop9").
- Every stopped note in tune: the stop's correction (`stop_correction_m`) re-derived, since the
  board contact moves the effective stop.
- The press's glide against a measurement, if one is found; otherwise by ear.
- Harmonics (the light touch), left-hand pizzicato and pull-offs, the expressive slide (`SLIDE_PRESS`),
  trills, double stops (a flat finger across two strings): all use the finger.
- The cello's, viola's and bass's tone fits (`cello_tone.py` etc.) and the violin's radiation fit
  read the engine: their caches re-fit, and the user hears whether the tone moved.
- Loudness-matched listening of the 8 / 100 / 250 / 500 ms phrase: muffled, then the glide, then
  the note.

## Where to build it

- Rust is the source of truth (the user, 2026-12-11; memory "rust-source-of-truth"); Python is for
  experiments. Until SR8 the Rust engine and its Python reference agree bit for bit
  (`tests/strings/test_bowed_rust.py`, `test_strings_rust_spec.py`), so an engine change goes into
  both.
- The order: prototype the physics in `engine.py` (quick to try, slow to run: probes of a few
  seconds), check it against the sources above, then port to `crates/tutti-strings` with an
  agreement test, in the same session.
- Parameter changes alone (a profile's numbers) are data (`config/strings/<instrument>/*.json`,
  re-frozen) and need no port.
- Costs:
  - every stopped note on every instrument moves (only after the user's ear, and the new finger
    off until then);
  - the engine-hash caches re-fit;
  - the player's press ramp becomes a force profile, so `player.py` moves: `PORTED_SHA256`,
    `player.json` re-frozen.

## Steps

- **F0, the design:**
  - read the engine's contacts (`engine.py`'s bow normal force, `Board`, `Pluck`) and their Rust
    (`finger.rs`, `board.rs`, `pluck.rs`, `engine.rs`);
  - choose the pad's model and the stretch's numerics;
  - list the values and their sources.
- **F1, the stretch alone** (Kirchhoff-Carrier) in Python, switch off: pitch vs amplitude on an
  open and a stopped note, stability, cost.
- **F2, the pad and the board** in Python, switch off: a slow press must sound muffled, then glide,
  then the note. Checked as above.
- **F3, the player:** a force profile per landing (the gestures' `finger_s` / force as a per-note
  field later, GESTURES_PLAN.md).
- **F4, the Rust port** with agreement tests; the violin's listening set; the user's ear; default
  only after it.
- **F5, the viola, cello, bass** (their EA, pads, heights over the board; the cello's ring
  re-checked against Iowa).
- After: the finger-bow timing (Kazennikov & Wiesendanger's lead / lag, a rule + drift + override,
  GESTURES_PLAN.md).

## Status

- 2026-12-11: the probe done (reports/strings/gestures/finger/listen/), the sources found, this plan
  written; nothing built. G2 (the attack's drift in the players) committed alongside.
- 2026-12-11, the first build (violin; reports/strings/gestures/finger/pad/README.md): **F0, F1, F2
  and F4's port done; off** (`violin.FINGER_MODEL = "press"`), no default moved, the listening set
  awaits the ear.
  - Built: the strings' stretch (`engine.simulate(stretch=)`), the fingertip as a body with the
    board under it (`engine.Pad`), the violin's values and the player's force
    (`tutti/strings/violin/pad.py`); in Rust `crates/tutti-strings/src/pad.rs`, five agreement tests
    in `tests/strings/test_bowed_rust.py`.
  - Checked (`scripts/strings/finger_pad_check.py`): S08's stopped / open decay 0.656 (today 0.655,
    S08 0.661); bowed and plucked stops within 0.1-2.6 c of today's finger on G, D, A; a steady
    touch muffles, a firmer one is a soft stop under the note, the board holds it from 2.5 N.
  - Heard next (`scripts/strings/finger_pad_listen.py`): the slow press alone (muffled, the glide,
    the note) and the probe's phrase at 8 / 100 / 250 / 500 ms. At 8 ms the pad and today's finger
    agree.
  - Every other left-hand technique checked against today's finger
    (`scripts/strings/finger_pad_arts.py`): slides, harmonics, trills, both pizzicatos, double
    stops, vibrato, the lift agree; three faults fixed in how `pad.forces` reads the press (a
    slide left the board, full-press arrivals hit it at 4 m/s, the hand's jump at a shift).
    Different still: artificial harmonics 4.6 dB quieter, trills 4 c flatter.
  - Not done: F3 (the player giving forces itself, by tempo and dynamic; `pad.forces` reads
    today's press track meanwhile), the pad through the frozen spec (`spec.play`).
  - Found: the body's vertical answer on every note changes the plucked decays (so the landing's
    tap stays unheard, `pad.VERTICAL_BODY` False); the E string's stops scatter +-12 c by position
    with either finger; pressing sharpens the steel E 3-30 c (placed for).
- 2026-12-11, **F5: the viola, the cello and the bass** (README "The other strings"): the switch
  in each (`viola.FINGER_MODEL`, `cello.FINGER_MODEL`, `bass.FINGER_MODEL`, off), `pad.py` taking
  any of the four (`pad.extras`; the hand's forces scaled by the strings' mean tension, the
  cello's board new and provisional), no Rust changed; `tests/strings/test_pad_strings.py`.
  - Nothing breaks: bowed stops, plucked decays and every left-hand technique within a few cents
    and tenths of a dB of today's finger (`scripts/strings/finger_pad_strings.py`,
    `finger_pad_arts.py --instrument`). Different: trills flatter (viola and bass 4-5 c, cello
    12-13 c), the harmonic glissando louder (viola +6.4 dB, the others +2 dB), the viola's top
    string +-10 c by position (the violin's E again). Listening sets under pad/viola, cello, bass.
  - **The stretch is off on the cello and the bass** (`pad.STRETCH_ON`). On, plucked open
    strings glide as Iowa's do at mf, but bowed ones go far sharp when loud (cello C +15 / +63 c
    at mf / ff, bass E +28 / +91 c) where Iowa's players stay within 3 c: the low strings' swing
    at the player's speeds, the cores' stiffness, or both. Open.
  - Not built then: the bass's C extension with the pad (built at the adoption, below). Found: the landing's knock on the board grows to 180 N on
    the bass (the fingertip's 6 g falls freely; unheard while the vertical polarization is
    private).
- 2026-12-11: a study of more variation on a held note (after the slow press's still note) was
  heard and scrapped by the user; the player's variation stays as it is.
- 2026-12-11, **adopted: the pad is the default on the violin, the viola, the cello and the
  bass** (`FINGER_MODEL = "pad"`; the user on the listening sets: "everything sounds fine to me.
  I think we can adopt this and get it into the rust engine"). "press" stays as the clamp alone:
  the stop the pad seats the string into, the reference its fits were made on, and what three
  kinds of take still play: with torsion (the pad with torsion isn't built), and col legno
  battuto and snap pizzicato, whose vertical polarization drives the body, so the landing's
  knock would sound there, unheard by anyone (`spec.rs` `pad_for`).
  - **In Rust end to end.** The engine's branch was (`pad.rs`). New: the instrument's spec holds
    the pad (`spec.py` "pad": the fingertip, the press tracks' reading, the stretch and the grids'
    room; `spec.rs` `PadSpec`), so the default route (`ENGINE = "rust"`, `spec.play`) plays it;
    `pad::forces` is the port of `pad.forces` (the press tracks read as forces, places and landing
    speeds), run by a take that brings none (`strings_run`; `spec.pad_forces` for the tests). The
    frozen specs re-frozen. Python stays the reference (`engine.py`, `pad.forces`).
  - **The bass's C extension plays beside the pads**: its gate, keys and damping touch are clamps
    in the same take (a NaN force in `Controls.finger_force_n`: the engine's press branch;
    `pad.clamps_past`, from a quarter tone under the nut on the E string), and the board's line
    under the pads ends at the gate (`Pad.length_m`), not at the extended string's end.
  - Tests: `tests/strings/test_pad_strings.py` (the default, the extension's clamps, Rust's forces
    against the reference's bit for bit on the four instruments, a take through the spec against
    the direct path, torsion's fallback), `test_bowed_rust.py` (the extension's clamps beside a
    fingertip on the same string, Python against Rust), `test_strings_rust_spec.py` (the model
    and the takes with the pad in them). The strings' suites on the final build: 390 passed, 3
    skipped (the CNSM dataset).
  - **A fault found at the adoption: every re-placed finger let go for one sample.** `pad.forces`
    called any move faster than 5 m/s a jump (a lift and a landing): 52 um in one sample at
    96 kHz, so every intonation re-placement (0.2-6 mm at a note's start) lifted the finger.
    `test_violin_pizz.py` found it (the pizzicato 6 dB quiet, a pull-off as loud as the pluck at
    the lift). A jump is now a step past the fingertip's width (`pad.jump_m`), in Python and
    Rust. The listening files the user approved had the fault; re-rendered: the plain takes and
    every technique's numbers are unchanged, the phrases with the player's variation moved by a
    median 0.1-0.5 dB, most at their last lift (the cello's had a pull-off as loud as the notes).
  - **The fingertip seats the string where it is.** A finger landing on a sounding string (a
    slur, or a pizzicato whose pull has begun: the player lands the left finger 3-12 ms after
    it) takes it at that instant's displacement (0.16 mm aside on the violin's D, held with
    0.3 N), and the lift plucks the open string: 17-20 dB under a bowed note where the clamp
    gave 41 dB. `test_violin_pizz.py`'s damped-pizzicato bound went from 10 dB to 6 dB for it
    (8 dB measured, the clamp 14 dB). Plausible for a real finger; its size unchecked against a
    player.
  - **2026-12-12: that pull-off heard as a fault and removed.** The user on the landing takes:
    "a pulling off, almost pluck sound of the finger as it releases ... very noticable". It is
    the tail after a phrase's last lift: 19-21 dB under the last note on the violin, 1.5-11 dB
    on the cello (the old finger's clamp 40-44 and 12.5-13 dB). The holds now return to the
    string's rest line in 20 ms (`pad.PAD_RETURN_S`, `engine.Pad.return_s`, in Rust and the
    four specs; design, no source): the tail at or under the clamp's on all four instruments,
    the damped pizzicato's residual back at 14 dB (its test's bound back at 10 dB), the stop's
    decay and tuning unchanged. A / B for the ear in reports/strings/gestures/landing/lift/;
    README "The lift's pull-off". The landing takes also had a fault of their script's: keys
    that didn't overlap, so every slurred falling note's finger came off 0.23 s late through
    its damping touch (fixed in `landing_listen.py`; the player's reading of such keys is open).
  - **The landing's longest time is 100 ms** (the user on the 8 / 100 / 250 / 500 ms phrase:
    "100ms is a good max length for the finger placement, things start to fall apart after
    that"): `player.FINGER_CLOSE_MAX_S`, in the Python player and the Rust one
    (`Constants.finger_close_max_s`, `left.rs`), the four `player.json` re-frozen,
    `PORTED_SHA256` moved; with today's 8 ms every take is bit for bit what it was
    (`test_strings_rust_player.py` `test_the_landing_is_capped`). It bounds F3's and the
    gestures' landing time when they are built.
  - 2026-12-12: the landing's time per note is a gesture (`landing_x`, a drift with a spread
    and a per-note override; GESTURES_PLAN.md G4, reports/strings/gestures/landing/), built in
    the planner and both players, awaiting the ear.
  - The tap study (`pad.VERTICAL_BODY`) heard by the user: "a pluck twang thing at the end of
    the notes", the open string springing off the board at the lift; its renders deleted
    (README "Listening").
  - What moved audibly with the adoption (measured, README): trills 4-13 c flatter, the harmonic
    glissando 2-6 dB louder, the violin's artificial harmonics 4.6 dB quieter, the lift's ring;
    a take costs ~1.5-2.3 x the clamp's time (the second polarization).
  - 2026-12-12, found from the composer (docs/orchestration/COMPOSER_APP.md "The harmonic
    glissando's 12 dB", `scripts/strings/composer_hgliss.py`): because the clamp is a whole
    take's, one battuto or snap anywhere turns every finger of the take to the clamp, and a
    harmonic's light touch is where the two fingers part: the violin's harmonic glissando is
    7 dB louder on the pad than on the clamp in the same performance (three seeds, 6.8-7.2 dB
    in the mean). In the composer a cut, or adding such a note to a piece, moves it by that.
    Listening: reports/strings/composer/hgliss/ (`bar7_pad.wav`, `bar7_clamp.wav`).
  - Still open: the ear on the string's return (landing/lift/); the pad under battuto and snap (the
    landing's knock needs the arm's inertia, then the ear; `pad.VERTICAL_BODY` stays a study
    switch outside the spec; the composer's finding above is a second reason for it); the left finger landing before a pizzicato's pull (a change to
    `player.py` and its re-port, the user's call); F3 (the player giving forces itself); the
    steel strings' stretch (off); the cello's board heights provisional.

## A prompt for a fresh session

> Read CLAUDE.md, docs/strings/FINGER_PLAN.md (this plan), docs/strings/STRINGS_RUST_PLAN.md (the
> Rust state and the agreement tests) and reports/strings/gestures/finger/listen/README.md. Work in
> the worktree D:\Claude Code Projects\Tutti-strings-rust (branch strings-rust, its own .venv).
> Goal: the violin's stopping finger as physics: a pad that damps on touch, stretches the string as
> it presses (Kirchhoff-Carrier tension), and stops it on the fingerboard (`engine.Board`). Start
> with F0: read the engine's contacts in Python and Rust and come back with the design, every value's
> source and the run-time cost before building. Python prototype first (switch off), checked against
> S08 Table VI and the stop's tuning; then the Rust port with an agreement test. Ask me before any
> default moves or anything audible changes; commit only when I ask; targeted tests only; render
> listening files only when the machine is idle (another session may be running).
