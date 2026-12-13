# Bassoon: a phrase player on the live reed, then vibrato and a player's fluctuations (handoff, 2026-12-12)

For the next session on the bassoon. It continues LEDGER B-221 to B-224
([double_reed/LEDGER.md](double_reed/LEDGER.md)); the study is
[reports/woodwind/bassoon/lip_follow/README.md](../../reports/woodwind/bassoon/lip_follow/README.md) ("The
fourth session"), the open items are [double_reed/OPEN.md](double_reed/OPEN.md) A12 ("After the fourth
session"), the options [double_reed/NEXT_STEPS.md](double_reed/NEXT_STEPS.md) "2026-12-12".

## The user's order

2026-12-12, after the report on the place's dial and the lip at run time: "Write me a handoff prompt for your
recommended next steps to improve this instrument. I also think we shold to to add vibrato and any other
random fluctuations that could add realism, keeping in mind how delicate these fluctuations are allowed to be
given that this instrument is pretty sensitive."

So: the recommended steps (a phrase player on the live reed, with what it needs first), then vibrato and
random fluctuations, **sized from the instrument's own sensitivity, note by note**.

No verdict on `reports/woodwind/bassoon/lip_follow/live/listen/` (62 clips) is recorded. If the user gives
one, write it into [double_reed/DECISIONS.md](double_reed/DECISIONS.md) and let it steer: a swell that is not
a bassoon's crescendo outranks everything below.

## What exists (all in the model, unheard, no default changed, check scripts only)

- **The tube** `lip-u1` (reports/woodwind/bassoon/lip_follow/tubes/), the deep shell reed with the damped
  pad, the loop in Rust. Notes B♭1-C#4.
- **The map** (`scripts/woodwind/bassoon_lip_map.py`; rows in `lip_follow/map/lip-u1.json`, three draws a
  point): per note the in-tune points over lip force and breath at six pad places (3 to 7.5 mm);
  `map/line_lip-u1.json` (the standard pad's lines), `map/place_lip-u1.json` (each place's lines and each
  note's dial to its loud end). Range soft to loud a median 15.8 dB with the place free.
- **The live reed** (`scripts/woodwind/bassoon_lip_live.py` `LiveReed`; Rust `Live` in
  `crates/tutti-woodwind/src/shell.rs`; tests in `tests/woodwind/test_shell_rust.py`): one reed build whose
  lip height (per tube step) and pad place (read every 0.5 ms) are inputs. A lip force is asked for through
  `press_of` (the true builds' heights). Approximate under 2.5 N.
- **Gestures on it**: `law` / `at` (a note's path through the map's own points; a dynamic 0..1 is a share of
  its dB), `dial` / `at_dial` (the place moved to the loud end), `swell`, `phrase`, `retrim` (a breath
  correction per dynamic from a take's own pitch, replayed), `listen`.
- **Reed vibrato and fluctuation code, the oboe's**: `tutti/woodwind/vibrato.py` (breath and lips pulsed in
  phase, Remley 1996's oboe rates and extents), `tutti/woodwind/feedback.py` (`fluctuation`: a slow wander
  plus a 6-10 Hz tremor per muscle; `WANDER`, `TREMOR` are the oboe's fractions; `Player`: a listening
  player). `tutti/woodwind/flute_tone.py` measures a recording's jitter and what moves at the vibrato rate
  (`jitter_c`, `vib_h1_db`, `vib_up_db`, `bright_per_c`). `bassoon_reed.simulate(reed_track=)`: a waver on
  the old lumped reed, heard as "more natural" (CLAUDE.md), never carried over.
- **Real bassoons on disk** (`real instrument samples/`): Bach10 bassoon (ten chorales' bassoon parts with
  ground-truth F0 and notes), PHENICX-Anechoic bassoon (orchestral parts, anechoic, annotated), RWC bassoon,
  Philharmonia bassoon, Iowa MIS bassoon; TinySOL's clips in `lip_follow/refs/`.

## How sensitive it is (measured on the map; the budget for every fluctuation)

| dial | what it moves | source |
|---|---|---|
| the lip's force | the level: -1.4 to -1.8 dB per +0.1 of the note's pp force; from C3 up the pitch ~46 c per 0.1 | B-218 |
| the breath | the level barely; the pitch from C3 up 36-86 c/kPa (B1 69); A#1-B2 5-26 c/kPa | B-218, B-223 |
| the pad's place | per step back (0.75-1.5 mm) +6-11 c and +0.3-0.7 dB at the same lip and breath | B-221 |

Worked from those (arithmetic, not a measurement): from C3 up, 0.1 kPa of breath is ~4-9 c and 0.01 of the
lip's share ~5 c, so **a breath that wavers 2 % at 5 kPa already moves the pitch 4-9 c**. The oboe's
`vibrato.py` swings the breath 12 %: here that would be 20-50 c from C3 up and almost nothing on A#1-B2.

The edges a fluctuation must not cross:

- **The soft end sits just over threshold** (a straight line through lip force and breath fell silent on 9
  of 28 notes, B-223; a breath trim of 0.75 kPa silenced four low notes' soft ends).
- **The breath has a ceiling one breath step above the loud note** (the reed blown shut; B-211, B-212).
- **The far places compete with the octave**: 11-21 % of in-tune points at 3.75-7.5 mm are not the same
  note in every tongued draw (B-221).
- **G3's and G#3's loud end is path-dependent** (30-90 c flat when slid there, B-223; F#3 at one place).
- **A tongued start is one draw** (B-215): judge every setting on several.

## The steps

Estimate each batch from the rates below before starting it. Keep the plain (no vibrato, no fluctuation)
take as the control of everything.

### 0. Prerequisites (short)

1. **The live reed's cost** (OPEN A12 item 5): a live note costs 4.4 x a built one (the lip's 387 points
   against the basis each reed step). Fold the lip's points into the basis; Python first, then Rust, the
   live tests extended. Everything below is long takes, so this pays first. Optional if it resists: go on
   at today's rate.
2. **Draws on the gestures**: `swell --draws 3` on every note at the standard pad and on the dial; report
   per note how many draws are the same whole note throughout.
3. **The loud end's corner**: the dial's path through the middle places' in-tune points (the map's rows
   exist) instead of the straight move, on G3, G#3, F#3 first; and per note a loud point that is steady in
   every draw rather than the loudest. If a note has none at a far place, its loud end stays nearer.
4. **The low notes' pitch inside a swell** (+-10-20 c along the path on A#1-B2): the knots are picked
   nearest the line, not nearest zero cents; pick by pitch, and try the pad's place as the trim (it moves
   every note's pitch). The breath is no lever there.

### 1. The phrase player

1. **The practised path, stored**: per note a table over the dynamic of (lip force, breath, place) with the
   ear's corrections folded in (a player practises: the correction is learned once, not replayed per take),
   written to a file under `lip_follow/` with its provenance. `design: optimized (...)` on every value.
2. **A player** in `bassoon_lip_live.py` (still a check script): notes with a dynamic each or a dynamic
   curve, tongued or slurred, breath and lip moved over the legato's breath time, the tongue from
   `bassoon_lip_follow.py`'s start. Rules, not per-phrase numbers.
3. **Judge whole notes** on invented phrases that isolate one thing each (a tongued scale at three
   dynamics, slurred fifths and octaves up and down, repeated tongued notes, a long swell in a slur, a soft
   entry on a low note), several draws each: every note its own pitch, the cents per note, the starts.
4. **Then real bassoon writing as written**: a Bach10 chorale's bassoon part is on disk with its notes and
   the player's F0 (a reference, never a template); pick one inside B♭1-C#4.

### 2. Vibrato and the player's fluctuations (the user's addition)

1. **Measure real bassoonists first** (rules, not recordings; nothing here is known to the record):
   - vibrato on held notes: the rate and its irregularity, the pitch's extent, the level's extent, how the
     brightness moves with the pitch, how far into a note it starts, the share of notes that carry it, and
     how all of that changes with register and dynamic (Bach10's and PHENICX's parts; RWC's, Philharmonia's
     and Iowa's single notes);
   - the unsteadiness of notes played straight: the pitch's slow drift and its faster jitter (cents rms),
     the level's shimmer (dB rms), from the same recordings and TinySOL;
   - `flute_tone.py`'s measures and `audit.py`'s track are the tools; a published bassoon vibrato study, if
     one is found, goes beside them with its citation. Every number carries its source.
2. **The budget, per note and dynamic**, from the map: the local slopes (cents and dB per kPa, per newton
   of lip, per mm of place) and the distance in each dial to the nearest point that is not the same in-tune
   note (threshold, the ceiling, the octave). A fluctuation's size on a dial is the smaller of (the pitch or
   level it may cause) / slope and a fixed share of that distance. Print the table; it is the answer to "how
   delicate".
3. **Which dials carry the vibrato**: on ~6 notes across the range at three dynamics, pulse the breath
   alone, the lip alone, both in phase and in opposite phase, and the place, each inside its budget; read
   the pitch, level and brightness swing at the vibrato rate from the take. Pick the mix whose ratios match
   the measured players' per register. Expect the low notes to differ (the breath does not move their
   pitch). **Check the reed's answer at 5-7 Hz against the slow answer**: the pad is fixed to the ground and
   holds the blade's rest for tens of ms after a lip move (B-222), so a pulsed lip may be lagged or
   weakened by the model, not by physics. If so, the pad moving with the lip (OPEN A12 item 5) comes first.
4. **The random part**: a slow wander and a tremor on the breath and the lip (`feedback.fluctuation`'s
   shape; all randomness through `tutti.core.common.rng(seed, name)`, per note), sized so the take's jitter
   and shimmer match the measured straight notes, inside the budget, smaller near the soft end and the far
   loud end. Not the oboe's `WANDER` / `TREMOR` fractions: convert through this instrument's slopes.
5. **Robustness before the ear**: every note at soft, medium and loud, plain / vibrato / vibrato with the
   random part, three draws: the same whole note in every draw, no flip to the octave, the pitch's median
   where the plain take's is. A setting that loses notes is too large there; shrink it by rule (a function
   of the budget), not by a per-note exception.
6. **Listening**: the same swells and phrases plain / with vibrato / with both, at -20 LUFS, screened by
   the describer (its "slow" on a wide swell and "below" on the low notes are known readings, B-223).

## Rates (measured, Rust, 14 jobs beside other work)

A map point of 1.5 s: 1.3-1.8 s in batches; a new lip force adds a 12.5 s reed build. A live 1.5 s note:
30 s on one core. A 7.1 s swell: 230-250 s. A 3-4.5 s phrase: 120-150 s.

## Rules that bit last time

- Change no instrument default; nothing is adopted without the user's ear. Do not edit
  `tutti/woodwind/depth/shell_reed.py` or `reed_shell.py` (their bytes key the cached reed builds).
- Every engine change is Python first, then Rust, with a test that they agree. Never edit `crates/` while a
  Rust batch runs (`StaleBuild` in every job started after). Rebuild with `uv sync --extra digitize`.
- Compare live takes with rows of the same tube (`lip-u1`, not `lip-t2`: a false alarm last time).
- A straight line between two embouchures is not a path; go through the map's own points.
- One take is one draw.
- Write patches with the Write or Edit tool, never a heredoc when the text has backslashes.
- `docs/woodwind/double_reed/` is the record: read FAMILIES 1 and 9, OPEN A12 and NEXT_STEPS before
  starting, and write every result into it as it lands (LEDGER from B-225).
- Commit only when the user asks.

## Paste-ready prompt

```
Continue the bassoon on the live reed. Read docs/woodwind/BASSOON_PHRASE_PLAYER_HANDOFF.md first, then
docs/woodwind/double_reed/ (README, OPEN A12 "After the fourth session", NEXT_STEPS "2026-12-12", FAMILIES 1
and 9, LEDGER B-218 to B-224) and reports/woodwind/bassoon/lip_follow/README.md "The fourth session". If I
have given a verdict on lip_follow/live/listen/, record it and let it steer.

Then carry out the handoff's steps in order. 0: the prerequisites (the live reed's cost, draws on the
swells, the loud end's path through the middle places on G3 / G#3 / F#3 with a steady loud point per note,
the low notes' pitch inside a swell). 1: the phrase player (the practised path stored per note, tongued and
slurred notes with a dynamic, invented phrases judged on whole notes with draws, then a Bach10 chorale's
bassoon part as written). 2: vibrato and a player's random fluctuations: measure real bassoonists on the
recordings on disk first (vibrato's rate, pitch and level extents, brightness, onset; the jitter and shimmer
of straight notes), build the per-note budget from the map's slopes and the distance to the nearest
non-note, find which dials carry the vibrato (breath, lip, both, the place) by matching the measured ratios,
size the random part to the measured unsteadiness inside the budget, and prove with draws that no note
flips before I listen. This instrument is sensitive (from C3 up a 2 % breath waver is 4-9 cents): every
fluctuation is sized by rule from the budget, never by the oboe's numbers.

Estimate each batch's time from the handoff's rates before starting it, keep a plain control for
everything, change no defaults, don't edit shell_reed.py or reed_shell.py, Python first then Rust with
tests for any engine change, and write every result into docs/woodwind/double_reed/ (LEDGER from B-225) as
it lands. Finish with a listening set at -20 LUFS (plain / vibrato / vibrato with the random part, on
swells and phrases), screened with the describer, and a report of what plays, what doesn't and why. Work
through it without stopping for me unless something needs my ear. Commit only if I ask.
```
