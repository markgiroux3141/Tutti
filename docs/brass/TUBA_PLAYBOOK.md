# The tuba, by the horn's process: a playbook

2026-12-16. Written at the user's ask after the horn was committed (7bc8c24 on `french-horn`):
the process that built the horn in three days, set down so that another session, on a less
capable model, can take the tuba through the same stages. Nothing here is built.
[HORN_PLAN.md](HORN_PLAN.md) is the record of what each stage looked like on the horn (the
numbers, the dead ends, the user's verdicts); this file is the order of work, what to copy,
what counts as done, and where it went wrong last time.

The paste-ready prompt for the session is at the end.

## What "the same level of detail" means for the tuba

The tuba that exists (`tutti/brass/tuba.py`, 2026-11-29) is on the first brass engine: a
one-mode lip, a monopole bell, a breath law from the model's own thresholds, no dynamics, no
player. Its passive tube is good (the bore fitted to a measured Besson BE994's impedance,
12.3 c rms on 12 resonances) and its faults are listed in
[WOODWIND_PLAN.md](../woodwind/WOODWIND_PLAN.md) "The tuba" and
[BRASS_PLAN.md](BRASS_PLAN.md): the bottom octave 60 c sharp, the low notes' fundamental
9-15 dB too strong, the pedal missing, attacks and slurs slow.

The trumpet and then the horn moved to a second stack, and the horn's level of detail is
that stack applied in full. The tuba's job is to move onto it too:

| Stage | The horn's | For the tuba |
|---|---|---|
| The tube | a measured bore, checked on its measured impedance | exists: `tuba.py`'s fitted bore. Keep it; check the mouthpiece (T1) |
| The bell | boundary elements, with a hand in it | boundary elements, no hand (T2) |
| The lips | the door lip (`lips.py`), a lip of the horn's own by a sweep | the door lip, a lip of the tuba's own (T3): the main work |
| The listening point | chosen by bands against Iowa | the same test (T4) |
| The dynamics | a path of the lips over the breath per note | the same scripts, copied (T5) |
| The fingerings | chosen by playing; the F side | chosen by playing; the compensating valves (T6) |
| The player | the trumpet's player with the horn's tables and slur rules | the same wrapper (T7) |
| The low register | the lips' width by the note | likely needed from the start: the tuba is all low register (T3, T8) |

No hand and no stopped horn makes the tuba shorter than the horn. What makes it harder: no
measured bore, a reference recording of another tuba with a hiss floor, and lips at 25-100 Hz
where nobody has measured a player's lips.

## Read first, in this order

1. `CLAUDE.md`: Hard rules, Conventions, Gotchas, and the French horn's entry.
2. [WOODWIND_PLAN.md](../woodwind/WOODWIND_PLAN.md) "The tuba" (lines from "## The tuba" to
   "### Options"): the data, the bore's three fits, what it showed.
3. [BRASS_PLAN.md](BRASS_PLAN.md): the fault table. Its work packages BR1-BR4 were written
   before the trumpet's door lip and the bell's BEM existed: those are built now (for the
   trumpet and the horn), so read them as history, not as the plan.
4. [HORN_PLAN.md](HORN_PLAN.md) "Status", then each section as its stage comes up below.
5. [TRUMPET_PLAN.md](TRUMPET_PLAN.md) "Status" for what the trumpet's stack is.
6. The code to copy from, by reading it, not by guessing its interface:
   `tutti/brass/horn.py`, `horn_lab.py`, `horn_radiation.py`, `horn_bell.py`,
   `horn_player.py`, and `scripts/brass/horn_notes.py`, `horn_lips.py`, `horn_dynamics.py`,
   `horn_chart.py`, `horn_phrases.py` (each has `--help`).

## Decisions to ask the user before computing

Ask once, with these defaults named, and go on with the defaults if the answer is "you
choose":

1. **Which tuba.** Default: keep the BB flat tuba fitted to the BE994 (the only tuba with a
   public measurement). A measured bore exists only in print (Myers; Campbell, Gilbert &
   Myers 2021): the user would have to fetch the pages.
2. **A second reference player.** Only Iowa's tuba is on disk (a Miraphone CC with rotary
   valves, another instrument, with a hiss floor). The horn's low register was only
   diagnosed because two hornists agreed with each other. Ask the user to fetch the
   Philharmonia's tuba samples into `real instrument samples/Philharmonia tuba/` (walled
   sources are the user's to fetch: give each URL alone in a code block).
3. **The branch.** A new worktree as a sibling folder (`git worktree add ../Tutti-tuba`,
   then match line endings to main, `uv sync --extra digitize`; a worktree's `cache` and
   `real instrument samples` are junctions into the main folder). The horn's branch must be
   merged to main first, or the worktree branched from `french-horn`: the tuba needs the
   horn's modules and the Rust loop's `embouchure` option.

## The stages

Each stage ends with numbers against a real reference and, where it changes the sound, a
listening set. Do not start a stage on top of an unheard change of tone (the "ear gate":
the oboe's deep reed stacked four unheard steps and was thrown away).

### T0. The baseline and the stack (half a day, almost no computing)

- Make the tuba's `brass.Horn` (`tuba.horn_of`) play through `lips.simulate` with the door
  lip, in Rust, one held note. **Check first that the tuba's own engine constants reach
  that loop**: `tuba.py` sets them per call inside `tuba.engine()` (a 29 mm piston stroke,
  slower pistons, an uncapped rest opening), and with the trumpet's 18 mm stroke a tuba
  valve left up leaves its port partly open (`tests/brass/test_tuba.py` found it). Read how
  `lips.model_json` gets its constants before trusting a note.
- **The pitch reading.** `lip_soft.line_hz` looks for a pitch from 80 Hz up (the trumpet's
  floor). On the horn this read B1 to E flat 2 an octave high and I told the user those
  notes could not be played: wrong, and a day's work followed from it. Most of the tuba is
  under 80 Hz. Copy `horn_lab.measure` / `low_line_hz` into the tuba's lab so that every
  note is read on the line near its own pitch, and check the reading on three low notes
  against the autocorrelation's period before any fit. Put a test on it
  (`test_a_note_under_e2_is_read_on_its_own_pitch` in `tests/brass/test_horn_player.py` is
  the pattern).
- The references: `tutti.core.reference.TUBA` (Iowa; read the caveats in WOODWIND_PLAN.md:
  the hiss sets the bands above 1.5 kHz at mf and pp, so compare harmonics, bands only at
  ff; the lowest files break into fragments). Measured players' sound power:
  `tutti/rooms/levels.py` `WEINZIERL_2018` has a tuba row (read the column meanings there).
- Re-measure today's fault table on today's tuba with the new reading, so that later
  numbers have a "before" from the same measure.
- Never edit `tuba.py`, `brass.py`, `lips.py`, `lip_soft.py`, `bell.py`, `radiation.py`,
  `steepen.py` or anything of the trumpet's or the horn's: their fits are cached on their
  source. New code goes in new modules (`tuba_lab.py`, `tuba_radiation.py`,
  `tuba_player.py`, `scripts/brass/tuba_*.py` with new names beside the two that exist).

### T1. The tube (a check, not a rebuild)

- The bore stays. What to check is the mouthpiece: on the horn a funnel mouthpiece without
  a real one's long throat cost the top register (the bare horn held E2 to D4 only), and a
  measured mouthpiece as tabulated fixed it (HORN_PLAN.md "The bore against its measured
  impedance"). The tuba's cup depth and backbore are provisional. If the top notes fail in
  T3, sweep them inside physical ranges before touching the lips.
- WOODWIND_PLAN.md notes that above 300 Hz the model's resonances stand about twice as
  high as the measured ones. Predict: the bell's real radiation loss (T2) lowers them.
  Measure it after T2 and write down whether the prediction held.

### T2. The bell by boundary elements (1 to 2 h of computing)

- The bell is a body of revolution from the fitted profile, solved as the horn's with no
  hand (`horn_radiation.HornRadiation(point, profile, hand=None)`, `horn_bell.horn_body`;
  try to use them as they are with the tuba's profile before writing a `tuba_radiation`).
  The horn's bell took 11-15 min a state; a 483 mm bell needs a mesh for its size, so time
  one frequency chunk first and estimate.
- Pass when: the 12 resonances with the solved bell as the load are still within a few
  cents of the fit's 12.3 c rms (the horn: 4.7 c on resonances 2-10), and the heights above
  300 Hz are reported against the measured curve.
- **Never edit `horn_bell.py`** (its syntax tree keys every bell solution, the horn's
  included). Never edit a module while a pool that imported it is running.

### T3. The lips and the notes at mf (the main work; days, mostly computing)

The horn's order (HORN_PLAN.md "The lips and the notes", "The horn's lips", "The notes under
E2"):

1. The trumpet's door lip as it is, at players' pressures, every note held at mf on the
   linear bore: which notes speak, their pitch, their tone against Iowa by harmonic.
   Players' mouth pressures for the tuba must be found (the horn's breath law is two players
   on two notes; Bouhuys and Fletcher & Tarnopolsky are the candidates to check: model
   knowledge, verify before using a number). If none is found, say so and use the model's
   thresholds scaled, marked provisional.
2. A lip of the tuba's own by a sweep of every lip value, one at a time and then two
   together, on linear cells (`scripts/brass/horn_lips.py grids --round 1 | 2` is the
   pattern: thousands of cheap cells before any expensive one). Judge on several things at
   once: notes in tune across the range, the soft notes steady, the fundamental against
   the strongest harmonic, the level.
3. **Start from what the horn's low register taught** (HORN_PLAN.md "The notes under E2",
   "The low register's embouchure"): under about 160 Hz the horn had 7-16 dB too much low
   end, made at the lips (the mouthpiece pressure close to a sine), and the lever was the
   flow the lips pass: an opening as wide as the mouthpiece's rim with half the mass. How
   long the lips stay shut was not the lever (14 dials tried). The tuba's old fault
   ("fundamental +9 to +15 dB") is the same symptom, so the first lip to try is the wide
   one scaled to the tuba's rim, on every note. The old "bottom octave 60 c sharp" is the
   one-mode lip's: measure it again on the door lip before designing anything for it.
4. The main slide's pull per lip (`horn_notes.py slide`), then the table of every note at mf.

Pass when: every note of the range holds at mf within about 10 c through a held-note check,
the fundamental against the strongest harmonic is within a few dB of the reference
player's on most low notes, and no note is declared impossible without the reading having
been checked (T0).

Every lip value carries its source: a paper, or `design: optimized (the sweep, its file)`,
or `provisional: model knowledge`. No hornist's or tubist's lip measurement was found for
the horn; expect the same and say it.

### T4. The listening point, and the first listening set

- Compare the radiated bands and harmonics with Iowa's at several points of the bell's
  solution (on the axis, 45 degrees, the sound power as one signal). The trumpet is heard
  45 degrees off the axis and the horn as its sound power; both were chosen by this
  comparison and then by ear. Iowa's microphone was at 5 feet from a bell that points up.
- **The first listening set, before T5**: three or four invented phrases that isolate
  things (a scale across the range, a low held line, a tongued call, a slur), at mf, with
  the reference player's nearest takes beside them in a `reference/` folder. Ask the
  user: does it sound like a tuba, and what is wrong. Go on with T5 while waiting only on
  things the answer cannot change.

### T5. The dynamics (the horn: 75 min a hand; copy the scripts)

- `scripts/brass/horn_dynamics.py` is the method (HORN_PLAN.md "The dynamics: the lips
  follow the breath"): `grid` (linear cells over the lips' tension and the breath, per
  note), `path` (the in-tune path from soft to loud, its loud cells run on the steepened
  bore, with `--guard 0.025`: a row keeps a margin from its slot's edges), `write` (the
  config), and `horn_phrases.py check` (every note held through the even player). Copy it
  to `tuba_dynamics.py` and change what is the instrument's.
- The level is sound power; the velocity is pp 0, mf 0.5, ff 1; mf is the model at
  players' measured mf pressure, pp and ff a measured range each way. Compare the result
  with Weinzierl's row afterwards: nothing is fitted to it.
- **Is the steepened bore needed?** A steepened cell cost 17 x a linear one on the horn.
  The tuba's brassiness is low (BRASS_PLAN.md BR7). Play three notes at ff both ways
  (`nl` 0 and 1): if the bands agree within 1 dB, run the path linear and say so.
- **Time one cell first**, then multiply. The tuba's tube is 5.7 m (2 572 nodes on the old
  engine) and its low notes need long takes: do not assume the horn's 24 s a cell.
- Pass when: every note has a path from pp to ff, pitch within 5-8 c rms per dynamic and no
  note off (the horn: 4.5 / 3.7 / 3.6 / 4.5 / 6.3 c rms), the levels reported beside the
  measured players'.

### T6. The fingerings by playing, then the compensating valves

- The chart is chosen by playing every candidate fingering of every note
  (`scripts/brass/horn_chart.py play | loud | pick`), not from the impedance: on the horn
  the picks moved 11 notes, and a chart picked on mf alone had three notes whose paths ended
  at mf unnoticed (hence `loud`). A changed fingering needs that note's cells set aside
  (the cells file is keyed by note).
- The BE994 is a compensating tuba (3 + 1). The horn's F side is the pattern: more valves
  in the same tube (`horn.Geometry.f_loops_m`, HORN_PLAN.md "The F side"), the loops tuned
  as a maker cuts the slides, the chart then re-picked by playing on both. `tuba.Geometry`
  lives in `tuba.py` (cached on its syntax tree: an edit there refits for 25-65 min, so
  either batch it into one edit or carry the extra loops in the new module). The test is
  E flat 1 and E1, which barely speak on four plain valves.
- A listening set of the notes that moved, before and after.

### T7. The player (two days on the horn)

- `tutti/brass/horn_player.py` is a wrapper that hands the trumpet's player the horn's
  tables for a call (`playing`, `Follow`) and adds the horn's own rules. Copy it. What it
  carries, each found by a failure (HORN_PLAN.md "The player", "The slurs across the
  join"):
  - a slur down across partials: the lips go under the note, hold, settle;
  - a slur up: the lips arrive where the note has room (`reach_cents`);
  - lip slurs practised per pair of partials and dynamic (`horn_phrases.py practise | table`);
  - the random part kept inside each note's slot, sized in pitch, with a floor;
  - a slur between two fingerings judged on the new note's tube (`slur_from`).
- `glides` rebuilds the trumpet player's rules and must stay level with
  `trumpet_player.controls`: keep the test that holds it there.
- **Screen slurs by the valves and slurred lines from the first day.** The horn's slurs
  were set on 14 lip slurs between open partials; slurs by the valves were only screened on
  the last day and two faults were waiting (a descent that hung 330-400 c high for four
  notes). `scripts/brass/horn_join/slur_rules.py` is the screen: pairs a fourth to an
  octave apart, a b a, and slurred lines, at p, mf, f, with the even player.
- `PLAIN` (nothing random) is what every study plays, so stored results reproduce.
- The second listening set: the phrases through the player. Then, only if asked,
  articulations fitted to a tubist (TRUMPET_PLAN.md "Articulations" is the method; it needs
  the second reference player).

### T8. The low register and the pedal

- The low end against two players by the harmonic's frequency
  (`scripts/brass/horn_join/tone_scan_adopted.py` is the measure). If one lip cannot be
  right at both ends of the range, the horn's answer is the embouchure by the note
  (`horn_lab.embouchure_of`, the config's `"embouchure"` per row, a line across a join
  played with the two values per sample: `tutti/brass/horn_embouchure.py`, already in the
  Rust loop). By the note and not as a law on the lips' tension, so that a fit that was
  heard is played as heard.
- The pedal B flat 0: on the old lip it played 230-510 c high. Measure it on the new lips
  before building anything.

### T9. The record

- `docs/brass/TUBA_PLAN.md` with a "Status" section (a table of stages, dated notes with
  the user's words quoted, an "Open" list in the order it matters for the ear), written as
  the work goes, not at the end. The CLAUDE.md entry and the memory file likewise.
- Report files under `reports/brass/tuba2/` or a name that does not collide with the old
  tuba's `reports/brass/tuba/`.
- Commit only when the user asks.

## How the work is run (what kept the horn's three days from being six)

- **Replicate, then relax.** A measured source first; a gap is filled by a sweep inside
  physical ranges and judged on several checks against real players. Every number carries
  its source.
- **Cheap before expensive.** Linear cells by the thousand before a steepened one; a pilot
  on three notes before a fit of forty; one timed cell before any estimate. Say the
  estimate before starting anything over ten minutes.
- **Predict, then measure.** Before a batch, write which number should move, which way and
  by about how much. A result that surprises is checked with a second, independent measure
  before it is believed or reported.
- **Whole notes against real players**, not attacks and not self-agreement: Iowa, a second
  player, Weinzierl's levels, the papers.
- **Stored results reproduce.** A heard fit is never refitted in place: the new one goes
  beside it under another name, and a new rule gets a switch whose off position is the old
  behaviour. Seeds through `tutti.core.common.rng`.
- **Listening files.** Invented phrases that isolate one thing; a set in its own `listen/`
  folder at -20 LUFS, each pair at one loudness, dry and in the plate; screened by numbers
  before the user hears it, with the screen's flags reported. A set the user has heard is
  never written over or deleted. A pair differs by one thing.
- **The user's words are the verdict.** Quote them with the date. A fix heard as better
  becomes the default; "sounds good" on a set does not approve what was not in it.
- **Batches.** One `.sh` script per chain, run in the background with its log; no polling.
  Pools on 14 workers; a lossy bell solve on 3 at most (8 took 32 GB). Never edit a module
  or a crate that a running batch imported. Code-keyed caches: batch the edits.
- **Rust.** A port is the user's call. An engine addition is opt-in, the old calls bit for
  bit, with a Python reference and a test that the two agree.

## The traps, as they were hit on the horn

| What happened | The rule it left |
|---|---|
| B1 to E flat 2 "sound the octave above": a pitch measure with an 80 Hz floor | check the reading against a second estimator before calling a note unplayable |
| A funnel mouthpiece cost the top register | a real mouthpiece's throat matters; check the mouthpiece before the lips |
| The bare bore was 3.5 % short for its own measured impedance | check a published bore against its own impedance before using it |
| Stopped notes flat as the scale rose: the chart picked on the impedance | pick fingerings by playing, at every dynamic |
| Three notes' paths ended at mf unnoticed | a check of every note at every dynamic after every fit |
| A note cracked 0.02 of tension from its slot's edge | the path keeps a margin from the edges (`--guard`) |
| A table row for a fifth played an octave; a descent hung four notes | screen slurs by the valves and slurred lines, not only lip slurs |
| (The cello's, not the horn's:) the first A / B of a setting in a process pool played B on A's setting | set a module switch on every job, in the worker |
| A lip law on the tension would have moved inside every note | a per-note value where a heard fit must be played as heard |
| Low end 7-16 dB over the players: not the bell, not the shut time | bound each suspect with a cheap test before building for it |
| A lossy bell solve on 8 workers took 32 GB | estimate memory as well as time |

## When to stop and hand the question up

The stages above are procedure and a careful session can run them. These are not, and a
wrong call on them costs days. At each, stop, write the evidence into the plan, and ask the
user whether to bring it to a stronger model (the project's pattern: a `docs/fable/` handoff
with the question, the data and a paste-ready prompt):

1. **The lip sweep does not converge**: after two rounds no lip plays the whole range in
   tune at mf, or the bottom octave stays sharp or the fundamental stays strong with the
   wide lip. That is a question about the lip model, not about its values.
2. **A result says the instrument cannot do something a real tuba does** and a second
   measure agrees. (If no second measure was taken, take it first.)
3. **Anything that needs the engine changed** beyond an opt-in input.
4. **The user hears a fault the screens do not show** ("synthetic", "sawtooth", "buzzy").
   The horn's stopped tone was such a case; the answer was a measured mechanism plus one
   missing loss, found by reading two papers, not by a sweep.
5. **Two fits disagree about which is better** on different checks: bring both to the ear
   with the numbers, do not pick.

Report what was measured, what was not, and what is uncertain, in that many words. When a
claim turns out wrong, say so plainly in the next message and in the plan.

## What it will cost, from the horn's rates

| Stage | The horn | The tuba, a guess to replace with a timed cell |
|---|---|---|
| T0-T1 | - | half a day, minutes of computing |
| T2, the bell | 11-15 min a hand state | one state: 15-40 min |
| T3, the lips | two days; batches of 3 400 to 23 500 linear cells took 10-50 min each (the chart trials' measured rates; the lip sweeps were of that order) | the same or more: the main cost |
| T5, the dynamics | grid 25 min, path 50-110 min, check 13 min, a hand | one "hand": 1.5-3 h, less if linear |
| T6, the chart and the compensating valves | 51 min of trials a hand, then T5 again | T5 twice |
| T7, the player | a day or two, mostly screens of 5-15 min | the same |
| T8 | a night | a night, if needed |

About a week of sessions with long unattended batches; the reasoning is light where the
stages are followed and heavy at the five points above.

## The prompt

```
Read docs/brass/TUBA_PLAYBOOK.md in full, then the files its "Read first" lists, in order.
We are taking the tuba through the horn's process. Before computing anything, ask me the
three decisions under "Decisions to ask the user before computing" in one message, with
your defaults.

Then work the stages T0 to T9 in order. For each stage: say what you expect to find and
what it will cost before you start a batch; check every result against a real reference;
write it into docs/brass/TUBA_PLAN.md as you go; and stop for my ear where the playbook
says a listening set is due. Do not edit tuba.py, the trumpet's modules or the horn's.
Do not commit unless I ask.

If you reach one of the five points under "When to stop and hand the question up", stop,
write down the evidence, and tell me plainly that this is one of them.
```
