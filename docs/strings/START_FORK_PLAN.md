# The start's fork: a rehearsal inside one take

**Status (2026-12-15): a plan, nothing built.** The user, on the rehearsal's cost: "let's just
write up a doc for the fork". Today's rehearsal (whole takes, docs/strings/BOWING_RANGE_PLAN.md
"The rehearsal") stays the route until this one is built and measured against it.

## Why

The rehearsal tries each start from rest with a few bow gestures and keeps the one the string
played cleanest (`tutti rehearse`, the window's "rehearse starts";
`crates/tutti-session/src/rehearse.rs`). It works, and it has two faults:

- **It costs whole takes.** Every gesture is a take of the whole piece, plus the player's own
  take and a take to check the result: the gestures + 2 takes a piece.

  | Test phrase | Music | Takes | Wall time |
  |---|---|---|---|
  | `cello_starts.ly` (8 starts) | 10.8 s | 6 | 37 s |
  | `bass_starts.ly` (8 starts) | 11.8 s | 7 | 95 s |

- **It is not exact.** A try plays one gesture on every start of the piece, so a note's try
  follows a neighbour played with that same gesture. The take that is kept has each note's own
  winner, which no try played: a start depends on what the string still holds from the note
  before. So the kept take is played once more and measured, and some notes come out worse
  than their try promised (three of the cello's eight, by 16-31 ms; the cello's median start
  56 ms -> 52 where the tries promised 46; the bass's 190 -> 102 where they promised 48).

Both faults have one cause: the engine can only be run from silence to the end. If its state
could be copied, a start could be tried where it happens: stop at the start, copy the state, play
each gesture for the start's first moments, keep the best copy and go on. Each try then follows
exactly the notes that the kept take has before it, and only the starts are played more than
once.

## What it rests on

Three facts, checked on today's code:

1. **The engine is its state and its controls.** `engine::run`
   (`crates/tutti-strings/src/engine.rs`) builds its state from the model (the strings' fields,
   the body, the bridge, the bow with its thermal and hair-wave history, the bounce, the stick,
   the hand, the stops and the pads, the plucks, the strikes, the board, the tensions) and
   steps it once a sample. It draws no random numbers: the bow's noise and the rosin's are
   control arrays, drawn by the player before the run. A copy of the state stepped with the
   same controls is the same arithmetic, so the same samples.
2. **A start's pin moves the controls only inside its note's beginning**
   (`scripts/strings/bow_pin_reach.py`, reports/strings/bowing/starts/pin_reach.txt; the cello
   and the bass, three phrases, two seeds, three notes, `start_x`, `attack_x` and both: 108
   cases, and every note pinned: 12). Against the unpinned take, sample for sample:
   - only the bow's speed and its force differ;
   - nothing differs before the note's onset;
   - the last difference is 525 ms after the onset on the cello and 265 ms on the bass,
     the same on a note of 0.55 s and of 1.6 s;
   - nothing after that differs: the later notes' draws do not move.

   So the state at a start is the same whichever gesture the start is about to get, and a
   gesture's controls can be cut into the take's over its note alone.
3. **The measure reads the string, not the sound.** A start's score comes from the bow's slips
   on the string (`rehearse::measure`), which the engine has at the sample it steps. No output
   stage, no resampling and no loudness pass are needed to judge a try.

And one fact against it:

4. **The take's model reads the whole take's bow speed.** A thermal bow's kernel is the frozen
   table's row at the take's bowing speed, the median |speed| while the bow moves, rounded to
   a whole cm/s (`spec::bowing_speed`, `spec::thermal`). A pin that moves the bow's speed
   moves that median (the same log). One pinned note: up to 6.5 % on the cello, under 0.6 % on
   the bass. Every note pinned: up to 16 % on the cello's short notes from rest (23.6 -> 27.4
   cm/s, four rows on), 0.1 % on the bass. The row moved in 7 of the cello's 60 cases and in 1
   of the bass's 60. Where it stays, the model stays; where the median crosses a half cm/s,
   the pinned take is played on another kernel from its first sample. The fork cannot know the
   row before it has chosen. (Today's whole-take tries have the same step, larger: a try pins
   its gesture on every start, so the tries and the kept take can each play on their own
   kernel. Unnoticed until this check; it may be part of why a kept take's notes come out
   unlike their tries.) "The driver" says what is done about it.

Not checked yet: notes shorter than 0.55 s (does the pin's reach stop at the note's end?), the
violin and the viola, and a pin beside another pinned note. They are step F0's.

## The design

### 1. The engine's state as a value

`engine::run`'s locals become one struct, and the loop's body one step:

```rust
#[derive(Clone)]
pub struct State<'a> { /* strings, torsion, body, bridge, bow, bounce, stick, hand, stops,
                          pads, t_h, plucks, strikes, board, the scales' cursor */ }

impl<'a> State<'a> {
    pub fn new(m: &'a Model, ctl: &Controls) -> Self;
    /// one sample: the controls' row `i`, written to the outputs' row `at`
    pub fn step(&mut self, ctl: &Controls, i: usize, o: &mut Outputs, at: usize);
}

pub fn run(m: &Model, ctl: &Controls, n: usize) -> Outputs   // new + the loop, as today
```

- The state types (`Field`, `BodyState`, `Bridge`, `Bow`, `BounceState`, `StickState`,
  `HandState`, `Stops`, `Pads`, `Plucks`, `Strikes`, `BoardState`) borrow the model and own
  their buffers; none is `Clone` today. Each gets the derive: a copy shares the model and
  copies the buffers.
- The code is moved, not changed: the same operations in the same order. The gate is the
  engine's existing agreement with Python, to the bit where it is today
  (`tests/strings/test_bowed_rust.py`, `test_strings_rust_spec.py`, `test_strings_rust_player.py`,
  with `OPENBLAS_NUM_THREADS=1`).
- The engine's speed is measured before and after (a struct's fields behind `&mut self` can
  cost what locals did not).

The Python loop (`engine.simulate`) stays the reference of the step. The fork itself is Rust
only: its reference is `engine::run` (see "The tests").

### 2. Each gesture's controls

For a piece with starts `s_1 .. s_N` and gestures `g_1 .. g_K`:

- The player performs the piece once per gesture with that gesture pinned on every start (K
  performs, no engine), as the rehearsal's `prepare` does today for its probe. A weighted
  start's `start_x` is solved per note there, as today.
- A try of gesture `g` at start `s` plays the unpinned take's controls with `g`'s rows of bow
  speed and force cut in from the note's onset to the end of the pin's reach (fact 2).
- The model is built once, from the unpinned take's controls. The gestures move only the bow's
  speed and force, and the model reads of them only the take's bowing speed (fact 4).

This holds only if pins do not reach each other: F0 checks that the performance with a set of
pins is, row for row, the unpinned one with each pinned note's rows cut in.

### 3. The driver

In `tutti_strings::take`, beside `play`:

```
state = State::new(model, controls)
for each start s, in time order:
    step state to s's fork point            (the sample before its onset)
    copies = one clone of state per gesture (the player's own is one of them)
    step each copy through the try's window with its gesture's controls, side by side,
        keeping the string's slip
    score each window; choose (the player's own unless another is better by `min_gain_ms`)
    cut the chosen gesture's rows into the controls
    state = the chosen copy                 (it has already played the window)
step state to the end
```

- The scoring is the session's (`rehearse::measure`), passed in as a function: the engine crate
  knows nothing of scores.
- The window ends at the next start's fork point at the latest.
- What comes back: the take's outputs, the gesture chosen at each start and every try's score.
- The choices are made in time order, each after the ones before it are fixed: what a player
  does, and what makes each try exact.
- **The kernel's row (fact 4).** After the last choice the driver reads the bowing speed of
  the controls it ended with. The same row as the model's: the forked take is the pinned take,
  done. Another row: the forked take was played on a kernel the pinned take will not have, so
  it is not kept; the pinned take is played once ordinarily and measured, as today's `verify`
  does, and the report says so. F0 counts how often a real passage crosses a row and what one
  row does to the starts; if it is common, the fork is run again on the new row instead (the
  choices can differ, so at most twice, then the check).

### 4. A score that reads a window

Today's score reads the whole note: its start's pitch and level are read against the note's held
half, and its roughness is the held half's. A try of 0.4 s has no held half. The windowed score:

- the slipping before the first regular period and the time to speak: as today;
- the start's pitch: against the note's written period, not the held half's;
- the roughness and the level's overshoot: over the window's regular periods.

The window is a design value, set in F0 from data: about 0.4 s on the upper strings; the bass's
low strings need more (its starts take up to 2.4 s today, and E1's period is 24 ms), so a
count of periods, not seconds, is likely the right unit.

F0 checks the windowed score against today's without touching the engine: on the stored
rehearsals' tries, does it choose the same gesture as the whole-note score? If it does not on
some notes, those are looked at before anything is built.

The report still gives each note's whole-note measure, read from the finished take: it is free.

### 5. The session

`rehearse::rehearse` keeps its interface (the report, the pins, one undo step), so the window
and `tutti rehearse` do not change. Inside:

- one forked run a piece in place of the gestures' takes;
- no `verify` take where the kernel's row held: the forked take is the take the pins play;
- that take goes into the take cache under the pinned piece's key, so the render after the
  rehearsal joins it from the cache, as today;
- `estimate` counts engine seconds (below), not takes.

A piece partly muted, the whole-take settings and the rules of which starts are rehearsed (from
rest, not a chord, 0.15 s or longer, no pin of the user's) stay as they are.

## What it costs

Engine seconds for a piece of `T` seconds with `N` starts, `K` gestures besides the kept one and
a window of `W` seconds: **T + N K W**. Today: (K + 2) T.

| Test phrase | Today | Fork, W 0.4 s | Fork, W 0.8 s |
|---|---|---|---|
| Cello (T 10.8, N 8, K 4) | 64.8 | 23.6 | 36.4 |
| Bass (T 11.8, N 8, K 5) | 82.6 | 27.8 | 43.8 |

These are estimates from the formula, not measurements. Read with them:

- The test phrases are the worst case: every note starts from rest. In a passage where one
  note in four does, the fork's cost falls toward one take; today's does not move.
- The saving is mostly work, less so waiting. Today's takes run side by side, so on free cores
  the wait is about two takes (the tries, then the check). The fork's tries at one start run
  side by side too, but the starts follow each other: about T + N W of engine time (the
  cello's 14.0 s at W 0.4, 1.3 takes).
- Where the chosen pins move the thermal kernel's row (fact 4), add the check take (T) or a
  second fork.
- A copy's size and the time to make one are not measured (F1).

## The tests

1. **The refactor:** the engine's agreement tests, unchanged, and its speed.
2. **A copy is the run:** a state stepped to the middle, copied, both stepped to the end, is
   `engine::run`'s output to the bit.
3. **The fork is an ordinary take:** the forked take's outputs are, to the bit, `engine::run`
   on the controls the player performs with the chosen pins, wherever the kernel's row held.
   This is the test that lets the forked take stand in the cache for the pinned piece, and it
   holds only if fact 2 does. A phrase that crosses a row (the cello's `mixed`) tests the
   other branch: the take is not kept and the check is played.
4. **It is at least today's rehearsal:** on `cello_starts.ly` and `bass_starts.ly`, the starts'
   scores of the forked take against today's rehearsed take's (median and worst), and the
   cost. Then the ear, on the listening pair.

## Risks

- **The windowed score chooses differently.** A gesture can speak fast and then wobble. F0
  measures it before the engine is touched; the fallback is a longer window on the notes where
  the two scores part.
- **Pins that reach each other, or past a short note's end.** Then the controls cannot be cut
  per note, and test 3 fails. The fallback: perform again with the pins chosen so far after
  each choice (a perform a start, no engine), which needs only that nothing before the onset
  moves.
- **The kernel's row moves often.** This is the plan's weakest point: on the cello's short notes
  one pinned note in nine moved the row. Then a passage pays the check take or a second fork,
  the saving shrinks toward today's cost, and the take is no longer exact. F0 counts it on real
  pieces before anything is built. A cure outside this plan: a kernel that follows the bow's
  speed through the take instead of one row a take, which is a change to the bow's model (a
  refit and the user's call), not to the rehearsal.
- **The refactor slows the engine.** Measured in F1; the step can keep its hot values in locals.
- **A start is still a draw.** The fork removes the neighbour's part of it, not the part the
  string's own state at the start plays. The gain over today's rehearsal is expected, not
  known: the cello's tries promised a median of 46 ms and the kept take played 52.

## Steps

- **F0, cheap checks, no engine change:** the pin's reach on short notes, on the violin and the
  viola, and beside another pin; the performance with a set of pins against the cut-in rows;
  the windowed score against the whole-note score on today's tries; the window per string;
  how often the kernel's row moves with the chosen pins on the sketches and a real part, and
  what one row does to a start. If any fails, stop and bring the numbers.
- **F1, the state:** `engine::State`, `run` on it; tests 1 and 2; speed and a copy's cost.
- **F2, the driver:** `take::fork`; test 3 on the two test phrases and a phrase with joined
  notes between the starts.
- **F3, the session:** `rehearse` on the fork, `estimate`, the cache; the session's tests.
- **F4, against today's:** test 4, the listening files, the user's ear. If the fork is at least
  as clean, it replaces the whole-take route (no opt-in for the old).

## Open calls (the user's)

- Whether to build it: the rehearsal works today at 6-7 takes a passage, paid once.
- After F4, whether the rehearsal stays an action that is asked for. At the fork's cost on real
  passages (near one take) it could run on every render; the user's word so far is "a thing we
  turn on conditionally".

## Not in this plan

A state that can be copied could also be stored: a long piece could keep its state every few
seconds, and an edit near its end would be played from the last stored state before it instead
of from the piece's start. Nothing here needs it, and it has its own questions (the cache's
size, what an edit invalidates).
