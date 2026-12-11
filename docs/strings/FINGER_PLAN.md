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
