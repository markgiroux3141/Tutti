# Handoff: tune the bassoon, B♭1-D5, on the deep reed with the closed chimneys (2026-12-09, rev. 2)

Written for a fresh session; the paste-ready prompt is at the end.

## The user's calls (2026-12-09)

1. "Let's just fit any reed to the bassoon. I don't care if it only plays at ff, if it's bright, whatever.
   Let's just first see if we can get it in tune at every tone (or close to in tune). We've tried working from
   the reed first, we might as well try this."
2. Then, having heard `reports/woodwind/bassoon/passive/listen/` (LEDGER B-162): the chimneys version "doesn't
   sound too bad, it does have a bit of the bassoon's nasal tone ... some crackle and fizz ... I think we should
   use this when we build our first version of the tuned instrument."

**So the instrument to tune is fixed:**

- **The reed:** the deep shell reed at its ff embouchure, the same as in B-155's closed-loop runs. That is
  `bassoon_fizz_split.py`'s ff mode: `practice/live_ff.json`'s references, the lip at 10.75 mm, the seam
  build `bassoon_practice_live.SEAM`.
- **The tube:** the resonant closed chimneys on (`chimneys=True`).

This phase is about intonation only:

- **Out of scope:** the tone, the crackle and fizz, pp, and the attack. Measure them, but don't chase them.
- **The reed's build is frozen.** No seam, cane or lip-body changes.
- **The tuning levers are the tube and the player's embouchure,** with one global lever on the reed side (below).
- **A lumped reed may serve as a fast diagnostic of the tube** (seconds a note). The user lifted the "no
  lumped-reed variants" rule for this phase. The pitch, the bar and the ear are judged on the chosen instrument.

After this the user looks for papers, and the reed work (the fizz, the pp:
[BASSOON_SOURCE_EDGE_HANDOFF.md](BASSOON_SOURCE_EDGE_HANDOFF.md)) picks up again on the tuned instrument.

**The branch:** a new branch `bassoon-tuning` from `bassoon-passive`. That branch is unmerged, and it carries
the deep reed's reproducibility fix (ARPACK's v0, B-159), which this work needs, and the test fixture. If the
user has merged `bassoon-passive` into main by then, branch from main instead. Merging is the user's call.

## Read first

- The project's [CLAUDE.md](../../CLAUDE.md), and [BASSOON_PLAN.md](BASSOON_PLAN.md) "Status".
- [reports/woodwind/bassoon/passive/README.md](../../reports/woodwind/bassoon/passive/README.md) section 5:
  the closed-loop runs this instrument comes from, and how `bassoon_fizz_split.py` plays a note.
- [reports/woodwind/bassoon/range/README.md](../../reports/woodwind/bassoon/range/README.md): the full range,
  the upper fingerings, passive vs played, and why F4 up doesn't speak.
- [reports/woodwind/bassoon/b3/README.md](../../reports/woodwind/bassoon/b3/README.md): `bassoon_b3.play`,
  `analyse`, Bn1's breath.
- The double-reed record, [docs/woodwind/double_reed/](double_reed/): README, OPEN A6 (the shell's tuning),
  B-155 to B-162. Write results back into it (below).
- `tutti/woodwind/bassoon_design.py` (the tube's fit to Petersen's peaks: what is free, what is held),
  `tutti/woodwind/bassoon.py` (`CHART`, `CHART_UPPER`, `KEYS`, `hole_fractions`, the whisper key) and
  `bassoon_reed.simulate`'s `chimneys` branch.

## Where the tuning stands (the chosen instrument, ff, cents re A440)

The deep reed with the chimneys, from `reports/woodwind/bassoon/passive/closed/closed.json` (`meta.chim.f0_hz`);
"-" means there is no ff state at the note (the practising player's ff references, `practice/ff_refs*.txt`).

| | | | | | | | | | | | |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A#1 +1 | B1 +3 | C2 -5 | C#2 -20 | D2 -51 | D#2 -3 | E2 -27 | F2 -21 | F#2 - | G2 -75 | G#2 0 | A2 - |
| A#2 -56 | B2 +17 | C3 +28 | C#3 -47 | D3 -52 | D#3 - | E3 +42 | F3 +24 | F#3 -72 | G3 -52 | G#3 -24 | A3 - |
| A#3 -32 | B3 -27 | C4 -41 | C#4 - | D4 - | D#4 - | E4 - | F4 - | F#4 +33 | G4 - | G#4 - | A4 - |
| A#4 - | B4 - | C5 - | C#5 - | D5 - | | | | | | | |

Of the 39 notes, 24 play at ff: 7 within ±20 c and 18 within ±50 c. Fifteen have no ff state. Three of
those are in the first register (F#2, A2, D#3); the rest are A3 and C#4 up, but for F#4.

Three things to watch:

- **F#4** has an f0 but scored as silent in B-155's sound power. Check it before trusting it.
- **Two notes flip state with the chimneys.** G2 goes from -6 to -75 c, and E3 from -79 to +42 c. They sit
  between two states, so robustness is part of the bar.
- **OPEN A6:** the shell's tuning was already known to be off (+30-40 c low, -70..-130 c high) and needs "the
  channel and lump refitted".

The causes, known from the lumped reed and the passive tube:

1. **The stuck fingerings** (A2, A#2, D3, D#3, F3). The tube's fit misses their peaks by 75-100 c, with the
   wrong inharmonicity: the hole model or the key map. The candidates are the plan's ambiguous holes: F# 1388
   / 1392, G# 1252 / 1273, and the C# thumb.
2. **The upper register was never fitted.** The tube was fitted to Petersen's 20 first-register fingerings
   only. The vents above them (the whisper key, the half hole, the flick keys a / b / d) are provisional in
   size and in which hole they are.
   - A3-E4: the reed pulls the second mode 200-300 c below its peak.
   - From F#4 up: the target peak is weaker than a lower one (-0.2..-8.7 dB), so the reed takes the lower
     peak or nothing.
3. **The reed's pull differs by note and by reed.** The pull has to be measured on this reed.

## The principle

Treat it the way a maker and a player do:

- **The maker tunes the tube with one reed and one embouchure.** The played pitch is the tube's peak plus the
  reed's pull: `pull(note) = played - passive peak`, measured on the deep reed with the chimneys.
- **The fit moves the peaks.** Fit the tube so that each note's target peak sits at `nominal - pull(note)`.
  Replay, re-measure the pull, and repeat. The impedance fit is seconds to minutes; a replay is ~10 min (below).
- **The player trims what is left** with the embouchure, inside its sourced ranges.
- **The upper notes also need the register.** Their target peak must stand above the lower peaks by a margin
  so that the reed takes it.

Keep the pull table (JSON), so that a later reed only needs its pull re-measured and the fit rerun.

**The chimneys and the fit:** check whether `bore_impedance`'s closed holes include the chimney's resonance.
If they don't, the measured pull absorbs it. The chimneys act from ~2 kHz up and moved most notes' pitch by
1 c or less, but they flip G2 and E3.

**The replica stays the reference.** The tuned tube is a design variant: `config/woodwind/bassoon_tuned.json`,
tagged `design: optimized (played pitch at ff on the deep reed with the closed chimneys, ...)`, behind a switch
(for example `bassoon_design.main_bassoon(tuned=True)`, or `body=` on `b3.play` and the fizz split's play),
default off. Report how far it moves from Petersen's 95 measured peaks (today's fit: 46 c rms).

## The bar

- **Pass:** every note B♭1-D5 is a whole note at ff on the chosen instrument (four sustain windows on the
  note), each within ±20 c of A440, with an rms of 12 c or less.
  - **Robust:** the note holds its state, within 10 c, at the ff breath ±5 %.
  - "Close" is ±35 c.
  - The bar is provisional. Report the notes against Grothe 2014 Fig. 5.28, the musicians' measured
    intonation (`bassoon_b3.intonation()`), as a second reference.
- **Report, don't require:** the same at the mf references where they exist.
- **If a note can't be made to speak** inside the physical bounds (sizes 0.6-1.6x, measured positions held),
  report why, with the peak heights and the lumped reed's diagnosis. Don't force it.

## Run times (estimate again before each run)

- One deep-reed note with the chimneys: ~2.6 min a job. B-155's 96 runs took ~21 min at 12 jobs.
- So one round of the 39 notes is ~10 min at 12 jobs.
  - A fit of 3-6 replay rounds: ~1 h.
  - The embouchure trim (~6 plays a note): ~1 h.
  - The robustness check (2 extra plays a note): ~20 min.
  - T7's slurs (10 phrases, chimneys on and off): ~20 runs of ~5 min, ~10-15 min at 12 jobs.
- The lumped reed, as a diagnostic: b3's 60-note grid took 90 s on 10 workers.
- Run the machine at 12 jobs with `OPENBLAS_NUM_THREADS=1`; nothing else heavy alongside.

## The work, in order

**T0. The instrument, pinned** (~15 min).

1. Write one entry point, `play_tuned(note, body=..., embouchure=...)`, in a check script (or reuse
   `bassoon_fizz_split`'s play). It plays the deep reed with `chimneys=True` at the note's ff reference.
2. Show that it reproduces B-155's chim runs on 3 notes (A#1, D3, G3), sample for sample, or to the f0 and
   bands if the signals aren't saved.
3. Note the embouchure's levers and their sources (`bassoon_practice_live.DOF`):
   - breath 2.5-3.7 kPa at ff (Fuks & Sundberg 1999, Bn1);
   - the lips' presses (provisional);
   - the lip stiffness and damping (Gazengel 2007).

**T1. The baseline, on today's code** (~25 min).

1. Play the 39 notes; record for each:
   - the passive target peak: mode, cents, and height re the strongest peak below it (`bassoon_range.py
     passive`, extended to the first register);
   - the played cents (the median of the four windows, and their spread), whole or not, and the pull;
   - the state at the ff breath ±5 %.
2. For each playing note, also measure the embouchure's trim range: the pitch at each end of the lips' presses
   and of the ff breath range. That is the player's budget for T4.
3. Write it to `reports/woodwind/bassoon/tuning/`.

**T2. The tube, first register** (~1 h: 3-6 rounds).

1. Build `tutti/woodwind/bassoon_tune.py`, or a check script, on top of `bassoon_design`'s machinery. Its
   residual is each note's target peak against `nominal - pull`, in cents, plus a weak term keeping
   Petersen's measured peaks near (the replica's rms is reported, not abandoned).
2. Free in tiers, and stop at the first tier that passes:
   - (i) global:
     - the bocal's length. Bassoonists choose a bocal number to set the pitch. Tag the range provisional
       (Heckel's bocal numbers differ by a few mm; model knowledge) unless a source turns up.
     - the reed's channel volume, as how far the reed sits on the bocal. This is OPEN A6's "channel and lump
       refitted". Keep it within the unlumped ~1.2 cm³ to Grothe's measured 1.9 cm³ equivalent volume.
   - (ii) the provisional holes' radius and chimney, within the existing 0.6-1.6x.
   - (iii) the key-map alternatives for the stuck five, as discrete choices: F# 1388 / 1392, G# 1252 / 1273,
     the C# thumb. Each alternative gets one fit.
3. Positions stay measured (Fig. 7), as do Table II's holes.
4. F#2, A2 and D#3 have no ff state. Once the tube has moved, give them an ff embouchure with the practising
   player's ff-only mode (`bassoon_practice_live.py --ff-only`). That mode is the player finding the note, not
   a reed search.

**T3. The upper register** (the longest step; budget 2-3 h).

1. Free the vents: the whisper key's hole (size, and place in the bocal within a range), the half hole's
   size, the flick holes' sizes, and which of Fig. 7's five candidate holes each flick key opens (discrete),
   plus the sizes of any upper-only holes.
2. Add WFG's alternative fingerings per note (`data/datasheets/wfg_bassoon_chart.csv`). Players pick
   alternates for intonation, so a note may use the alternate that tunes best. Record the choice in a
   per-note table, sourced to WFG.
3. The register condition is a penalty when the target peak is less than a margin above the strongest lower
   peak. Start at 3 dB (provisional). F#3-G#3 play at +1.5..+9.8 dB, A3-E4 at +2.9..+14.5.
4. Screen candidates on the lumped reed first: does the target mode speak at all? Then confirm on the deep
   reed.
5. Notes without an ff state get their embouchure as in T2.4 once their peaks are right.

**T4. The player's trim** (~1 h). For every note:

1. Bisect the lips' presses within the DOF ranges (the first lever).
2. Then the ff breath within 2.5-3.7 kPa, if the presses aren't enough.
3. Store a per-note embouchure table `{note: presses, k_lip, c_lip, pm_pa}` with its sources, next to the
   tuned config.

**T5. The check** (~30 min).

- The 39 notes at ff on the tuned tube with the trimmed embouchure: cents, whole notes, robustness at ±5 %,
  and the bar's answer per note.
- The mf references where they exist.
- Petersen's rms for the tuned tube.
- The same table on the replica tube for comparison.
- Run `test_bassoon*.py` and add tests for the switch: off reproduces today's tube bit for bit; on loads the
  tuned config and the embouchure table.

**T6. The fingers move while the note sounds** (the user, 2026-12-09: "we would want to build in the
ability to change the fingerings as a note is being played"; budget 2-3 h).

Today `bassoon_reed.simulate(chimneys=True)` raises `NotImplementedError("chimneys=True needs a fixed
fingering")` (`bassoon_reed.py` ~l. 321-334). The closed holes' resonators are built once, for the holes shut
at the first sample, and the volume split is fixed. A real chimney is the same side tube whether its cover is
up or down; only its outer end changes:

- **shut:** a quarter-wave resonator at 2.2-3.7 kHz (Petersen 2021 Table II);
- **opening:** an orifice of growing area at the outer end (the curtain under the finger or pad);
- **open:** today's open hole, with the inner mass `l_in`, the outer `l_out`, the Bernoulli jet loss and the
  radiation.

Also: the bassoon has never played a fingering change at all, with or without chimneys. Every bassoon script
holds one fingering (`hole_area_m2` of shape (1, holes)). The engine itself takes per-sample hole areas
(`ah` is (n, holes)); the clarinet and oboe slur on it.

1. **The model.** Every hole keeps its side tube for the whole run, with an outer end whose area follows the
   cover, so the hole passes continuously from shut to open. One way: the chimney as a few lumped cells (mass
   and volume), terminated by the outer orifice of area `ah(t)` with today's `l_out` and jet loss. Choose the
   cells so that:
   - the shut limit hits Petersen's measured chimney resonances, as today's branch does (~2 %);
   - the open limit gives today's open-hole inertance.

   Check both limits before anything is played. Sources: Petersen 2021 Secs. V-VI; Keefe 1982's tone-hole
   model (open and closed series / shunt impedances) for the limits; Fletcher & Rossing Eq. 8.20 for the
   wall loss (as today).
2. **Stability.** Chimneys are short, so watch the explicit step's limit. `CHIMNEY_MAX_HZ` already excludes the
   whisper pip; sub-step the branch if needed.
3. **Where it goes:** `bassoon_reed.simulate`, behind the existing `chimneys=True` (allowed: it isn't air.py,
   double_reed.py or oboe.py).
   - With fixed fingerings, chimneys off stays bit for bit.
   - Chimneys on with a fixed fingering should match today's branch to within numerical noise. Show this on 3
     notes: f0 within 1 c, bands within 0.2 dB. If it can't be exact, say so and re-measure the T1 pull table.
   - **The deep reed compiles a patched copy of `simulate` from its source text**
     (`bassoon_shell_play._patched`, which finds the reed's update by text and raises if it isn't found once).
     Keep that block intact, and test that the shell path still builds.
4. **The fingers' motion.** Build a bassoon `perform` (a check script, or `bassoon.py`) that turns a list of
   notes and times into per-sample hole areas:
   - It reuses `air.py`'s finger kinetics (`FINGER_*`, after Almeida, Chow, Smith & Wolfe 2009: key motions
     ~10 ms, fingers in one transition tens of ms apart, intermediate fingerings heard) and `air.hole_area`'s
     curtain, by import. Don't edit air.py.
   - It reuses `fingers.soft_landing`, the soft seal that removed the clarinet's clicks.
   - Half holes (`bassoon.hole_fractions`) roll between their shares.
   - The whisper key's release from A3 up is a key move like any other.
   - The embouchure moves from one note's trim (T4's table) to the next's over the change (provisional:
     linear over 30 ms, as `air.LEGATO_BREATH_S`), through `ShellReed.set_lip_press`.
5. **Tests:**
   - a fixed fingering reproduces today's result;
   - a hole closing slowly from open to shut gives a continuous mouthpiece pressure (no step, no ringing at
     the branch's switch);
   - the shut / open limits against the formulas;
   - the shell path builds.

**T7. Slurs, to test it** (~15-20 min of runs: a 2-3 s slur is ~5 min a job on the deep reed).

Invented phrases that isolate the transitions, at ff, slurred (no tongue between the notes), both directions.
Use notes that pass the bar after T5; else the replica's best-playing notes, and say so.

- (a) a step with one finger (e.g. in the low register);
- (b) a step where several holes and keys change at once (a cross-fingering);
- (c) a leap of a fifth, and one of an octave, in the first register;
- (d) the register crossing, the first register's top into the second (the whisper key and the half hole move);
- (e) a slow chromatic slur of five notes;
- (f) each of (a)-(e) with the chimneys off as well (the moving fingers alone), to show that the chimneys'
  moving branch adds no click.

Judge each transition by:

- the new note arriving whole, in its register (no octave, no squeak, no silent gap), by `describe.py` and
  `b3.analyse` on the note after the change;
- the transition's time: from the first cover moving to the pitch held within 20 c;
- clicks, with the clarinet's measure (the 6-16 kHz burst re the note's own, `fingers.py`'s docstring).

The real references:

- a bassoon legato recording if `real instrument samples/` has one (check Philharmonia's and Iowa's folders);
  else name the gap;
- the times against Almeida et al. 2009's flute transitions (provisional: another instrument).

**T8. For the ear** (stop here). At -20 LUFS, screened by `describe.py` and `b3.analyse`:

- T7's slurs, chimneys on and off;
- a chromatic scale B♭1-D5 at ff, tongued notes of 0.6 s, on the tuned instrument and on the replica tube
  (both with the chimneys), now played with moving fingers rather than spliced;
- a slow slurred arpeggio phrase over the range;
- TinySOL's same notes beside the scale.

Then stop: nothing becomes a default without the user's ear.

## Writing it down

- The report: `reports/woodwind/bassoon/tuning/README.md` (tables per step, the bar's answer, the files).
- [BASSOON_PLAN.md](BASSOON_PLAN.md) "Status": one entry.
- The double-reed record:
  - LEDGER rows from B-163 (B-162 is the user's ear on the chimneys), for the pinned instrument and its pull
    table (T1), the channel-volume lever (T2), the deep reed's state flips, the moving chimneys (T6) and the
    slurs (T7);
  - OPEN A6 (the shell's tuning), updated;
  - README's state, one line;
  - NEXT_STEPS: point back to BASSOON_SOURCE_EDGE_HANDOFF.md as the next reed step.
- CLAUDE.md's bassoon paragraph: one sentence at the end.
- Commit at milestones on `bassoon-tuning`: after T0-T1, after T2, after T3-T4, after T5, after T6, and after
  T7-T8's files.

## Standing rules (this phase)

- Physics in physical ranges; every value sourced or tagged (`design: optimized (...)`,
  `provisional: model knowledge (...)`).
  - The Petersen-fitted tube stays the reference and the default.
  - The tuned tube, its embouchure table and `chimneys=True` on it are a switch, default off, until the user
    has heard it.
- The deep reed's build is frozen. No reed searches for tone. A lumped reed only as a fast diagnostic of the
  tube (the user lifted the rule for this phase).
- Experiments in check scripts and default-off switches. Don't edit air.py, double_reed.py or oboe.py.
  `config/woodwind/bassoon.json` stays as it is; the tuned tube gets its own config.
- T6 edits `bassoon_reed.simulate`. Fixed fingerings must stay as today (chimneys off bit for bit), and the deep
  reed's patched copy must still build.
- Targeted tests only (`tests/woodwind/test_bassoon*.py`, `test_bore_impedance.py`), plus a test for each new
  switch. `test_bassoon_reed_shell.py` restores `bassoon_reed.simulate` after each test (importing
  `bassoon_shell_play` replaces it process-wide).
- Patch with Write / Edit only: no heredocs, no `sed -i`, no `python -c` with backticks. LF, utf-8. ruff on
  named files only.
- `OPENBLAS_NUM_THREADS=1` for parallel jobs; one log per job under `reports/**/logs/` (git-ignored). The
  `*_harm.npz` signals are not committed; the JSON / text results are.
- Listening files at -20 LUFS, screened first. `describe.py` reads "below" on the low notes, TinySOL's too:
  that's its range, not a fault.
- Stop for the user's ear before anything is adopted.

## Paste-ready prompt

```
We're tuning the bassoon. Read docs/woodwind/BASSOON_TUNING_HANDOFF.md first and follow it. My calls: get
every note B♭1-D5 in tune or close at ff; tone, the fizz and pp are out of scope for now. The instrument is
the deep shell reed at its ff embouchure with the closed chimneys on (I heard passive/listen/ and liked the
chim version, LEDGER B-162). Make a new branch bassoon-tuning from bassoon-passive (or from main if I've
merged it). Do T0-T8 in order: pin the instrument, the baseline with the embouchure's trim range, fit the
tube to played pitch (first register, then the upper register's vents and WFG's alternates), the player's
per-note trim, the check against the bar, then let the fingerings change while a note sounds (the chimneys
following the covers, a bassoon perform with real finger motion), test it with rendered slurs, and make
listening files. Estimate run times first, keep the Petersen
tube as the default (the tuned instrument is a switch), write results to reports/woodwind/bassoon/tuning/
and the double-reed record, commit at milestones, and stop for my ear before anything is adopted. Report
with the bar's answer per note.
```
