# Handoff: tune the bassoon on any reed, B♭1-D5 (2026-12-09)

Written for a fresh session; the paste-ready prompt is at the end.

## The user's call (2026-12-09)

"Let's just fit any reed to the bassoon. I don't care if it only plays at ff, if it's bright, whatever. Let's
just first see if we can get it in tune at every tone (or close to in tune). We've tried working from the reed
first, we might as well try this." After this, the user looks for papers and the reed work (the fizz, the pp:
[BASSOON_SOURCE_EDGE_HANDOFF.md](BASSOON_SOURCE_EDGE_HANDOFF.md)) picks up again on the tuned instrument.

So this phase is **intonation only**:

- Tone, brightness, pp, the fizz and the attack are out of scope. Measure them, but don't chase them.
- **The rule "no lumped-reed variants" is lifted for this phase, by the user.** Any reed that plays is fine.
- The deep shell reed is checked on the result at the end (T5), because the reed work comes back to it.

**The branch:** a new branch `bassoon-tuning` from `bassoon-passive`. That branch is unmerged; it carries the
deep reed's reproducibility fix and the test fixture. If the user has merged `bassoon-passive` into main by
then, branch from main instead. Merging is the user's call.

## Read first

- The project's [CLAUDE.md](../../CLAUDE.md), and [BASSOON_PLAN.md](BASSOON_PLAN.md) "Status".
- [reports/woodwind/bassoon/range/README.md](../../reports/woodwind/bassoon/range/README.md): the full range,
  the upper fingerings, the passive peaks vs played, and why F4 up doesn't speak.
- [reports/woodwind/bassoon/b3/README.md](../../reports/woodwind/bassoon/b3/README.md): `bassoon_b3.play`,
  `analyse`, Bn1's breath, Grothe's lips and the Veq lump.
- [reports/woodwind/bassoon/reed_lab/README.md](../../reports/woodwind/bassoon/reed_lab/README.md) "The retune
  and the attack": the lump off, and the first-order reed's 59 / 60 whole notes.
- The double-reed record, [docs/woodwind/double_reed/](double_reed/): README, OPEN A6 (the shell's tuning), and
  a LEDGER search for "tune", "cents" and "stuck". Write results back into it (below).
- `tutti/woodwind/bassoon_design.py` (the tube's fit to Petersen's peaks: what is free, what is held) and
  `tutti/woodwind/bassoon.py` (`CHART`, `CHART_UPPER`, `KEYS`, `hole_fractions`, the whisper key).

## Where the tuning stands (today's default reed, ff, cents re A440)

From `reports/woodwind/bassoon/b3/main.json` (B♭1-F3) and `upper.json` (F#3-D5); "-" means no whole ff note at
the note.

| | | | | | | | | | | | |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A#1 +10 | B1 +14 | C2 +5 | C#2 -13 | D2 -31 | D#2 -13 | E2 -5 | F2 -18 | F#2 -63 | G2 -78 | G#2 - | A2 - |
| A#2 - | B2 +45 | C3 -2 | C#3 -44 | D3 -96 | D#3 - | E3 - | F3 -34 | F#3 -19 | G3 -48 | G#3 -27 | A3 -130 |
| A#3 -138 | B3 - | C4 - | C#4 - | D4 - | D#4 - | E4 - | F4 - | F#4 - | G4 - | G#4 -131 | A4 - |
| A#4 - | B4 - | C5 - | C#5 - | D5 - | | | | | | | |

So of the 39 notes at ff, 9 are within ±20 c, 15 within ±50 c, and 20 give no whole note at the note. Three
causes are known:

1. **The stuck fingerings** (A2, A#2, D3, D#3, F3; B1 fit). The tube's fit misses their peaks by 75-100 c,
   with the wrong inharmonicity. More freedom in the sizes didn't move them, so the cause is the hole model
   or the key map. The candidates are the plan's ambiguous holes: F# 1388 / 1392, G# 1252 / 1273, and the C#
   thumb.
2. **The upper register was never fitted.** The tube was fitted to Petersen's 20 first-register fingerings
   only. The vents above them (the whisper key, the half hole, the flick keys a / b / d) are provisional in
   size and in which hole they are.
   - A3-E4 sound, but the reed pulls their second mode 200-300 c below its peak (the first register only
     0-160 c).
   - From F#4 up, the target mode's peak is weaker than a lower one (-0.2..-8.7 dB), so the reed takes the
     lower peak or nothing.
3. **The reed's pull differs by note and by reed.** On the first register, the Veq lump is worth +16 to
   +82 c by note on the two-rate reeds (reed_lab).

## The principle

Treat it the way a maker and a player do:

- **The maker tunes the tube with one reed and one embouchure.** The played pitch is the tube's peak plus the
  reed's pull: `pull(note) = played - passive peak`, measured per note.
- **The fit moves the peaks.** Fit the tube so that each note's target peak sits at
  `nominal - pull(note)`. Replay, re-measure the pull, and repeat. The impedance fit is seconds; a replay of
  the 39 notes is about a minute.
- **The player trims what is left** with the lip, inside Grothe's measured lip-force range for that note.
- **The upper notes also need the register.** Their target peak must stand above the lower peaks by a margin
  so that the reed takes it.

Keep the pull table per reed (JSON). When the reed work returns, a new reed only needs its pull re-measured
and the fit rerun.

**The replica stays the reference.** The tuned tube is a design variant: `config/woodwind/bassoon_tuned.json`,
tagged `design: optimized (played pitch at ff on reed X, ...)`, behind a switch (for example
`bassoon_design.main_bassoon(tuned=True)`, or `body=` on `b3.play`), default off. Report how far it moves from
Petersen's 95 measured peaks (today's fit: 46 c rms).

## The bar

- **Pass:** every note B♭1-D5 is a whole note at ff (four sustain windows on the note), each within ±20 c of
  A440, with an rms of 12 c or less.
  - "Close" is ±35 c.
  - The bar is provisional. Report the notes against Grothe 2014 Fig. 5.28, the musicians' measured
    intonation (`bassoon_b3.intonation()`), as a second reference.
- **Report, don't require:** mf at the same embouchure rule, and pp.
- **If a note can't be made to speak** inside the physical bounds (sizes 0.6-1.6x, measured positions held),
  report why, with the peak heights. Don't force it.

## The work, in order

Estimate each run's time from measured rates before starting it. Reference rates: b3's 60-note grid took
90 s on 10 workers; the upper grid's 63 runs took 657 s on 2 workers (about 20 s a run).

**T0. The baseline, re-run on today's code** (~5 min).

1. Play the 39 notes at ff and mf on today's default reed. For each note record: the passive target peak
   (mode, cents, height re the strongest peak below it; `bassoon_range.py passive`, extended to the first
   register), the played cents (the median of the four windows, and their spread), whole or not, and the pull.
2. Also play each note at Grothe's min and max lip force (`grothe("lip_n")[m]`, five bassoons) to get the lip's
   slope in c/N and its trim range in cents. That is the player's budget for T3.
3. Write the table to `reports/woodwind/bassoon/tuning/`.

**T1. Pick the reed** (~20-30 min). Candidates:

- (a) today's default (paired lips, Veq lump to 1.9 cm³);
- (b) the lump off;
- (c) the blades' Sr x2 (B3's best tendency, 45 / 60);
- (d) reed_lab's first-order two-rate reed (`scripts/woodwind/bassoon_reed_dyn.py`; a check script, so
  import it rather than copy it).

Play each on the 39 notes at ff. Rank them in this order:

1. whole ff notes;
2. the pull's smoothness within each register, as the sd of the pull after a linear trend in log f (the tube
   absorbs a smooth pull; an erratic one means the reed is choosing regimes);
3. whole mf notes.

Then freeze the reed for T2-T4 and record why. The reed's equivalent volume between the unlumped ~1.2 cm³ and
Grothe's measured 1.9 cm³ may be used as one global tuning lever (a length correction). Nothing else about the
reed is fitted to pitch.

**T2. The tube, first register** (the impedance fit is minutes; each replay round ~1 min; 3-6 rounds).

1. Build `tutti/woodwind/bassoon_tune.py`, or a check script, on top of `bassoon_design`'s machinery. Its
   residual is each note's target peak against `nominal - pull`, in cents, plus a weak term keeping
   Petersen's measured peaks near (so the replica's rms is reported, not abandoned).
2. Free in tiers, and stop at the first tier that passes:
   - (i) global: the bocal's length. Bassoonists choose a bocal number to set the pitch. Tag the range
     provisional (Heckel's bocal numbers differ by a few mm; model knowledge) unless a source turns up.
   - (ii) the provisional holes' radius and chimney, within the existing 0.6-1.6x.
   - (iii) the key-map alternatives for the stuck five, as discrete choices: F# 1388 / 1392, G# 1252 / 1273,
     the C# thumb. Each alternative gets one fit.
3. Positions stay measured (Fig. 7), as do Table II's holes.

**T3. The upper register and the player** (the longest step; budget 2-3 h).

1. Free the vents: the whisper key's hole (size, and place in the bocal within a range), the half hole's
   size, the flick holes' sizes, and which of Fig. 7's five candidate holes each flick key opens (discrete),
   plus the sizes of any upper-only holes.
2. Add WFG's alternative fingerings per note (`data/datasheets/wfg_bassoon_chart.csv`). Players pick
   alternates for intonation, so a note may use the alternate that tunes best. Record the choice in a
   per-note table, sourced to WFG.
3. The register condition is a penalty when the target peak is less than a margin above the strongest lower
   peak. Start at 3 dB (provisional). F#3-G#3 play at +1.5..+9.8 dB, A3-E4 at +2.9..+14.5.
4. Then the player's trim on every note: the lip within Grothe's min..max for that note (bisection, ~6
   plays), then the ff breath within Bn1's ff range if the lip isn't enough. Store a per-note embouchure
   table `{note: lip_n, pm_pa}` with its source.

**T4. The check** (~10 min).

- 39 notes at ff and mf on the tuned tube with the trimmed embouchure: cents, whole notes, the bar's answer.
- Petersen's rms for the tuned tube.
- The same table on the replica tube for comparison.
- Run `test_bassoon*.py` and add tests for the switch: off reproduces today's tube bit for bit; on loads the
  tuned config.

**T5. The deep reed on the tuned tube** (~60-90 s a note; about 8 notes spread over the range, ff,
`bassoon_shell_play.py` with the tuned body). Report its pull against the chosen reed's. This tells the reed
work whether the tuning carries over or needs the pull re-measured (OPEN A6). No tuning of the shell itself.

**T6. For the ear** (stop here). At -20 LUFS, screened by `describe.py` and `b3.analyse`:

- a chromatic scale B♭1-D5 at ff, tongued notes of 0.6 s, on the tuned tube and on the replica (A / B);
- a slow arpeggio phrase over the range;
- TinySOL's same notes beside them.

Then stop: nothing becomes a default without the user's ear.

## Writing it down

- The report: `reports/woodwind/bassoon/tuning/README.md` (tables per step, the bar's answer, the files).
- [BASSOON_PLAN.md](BASSOON_PLAN.md) "Status": one entry.
- The double-reed record:
  - LEDGER rows, the next free number (B-162 unless the user has added rows), for the reed's choice (T1),
    the pull table and the deep reed's pull (T5);
  - OPEN A6 (the shell's tuning), updated;
  - README's state, one line;
  - NEXT_STEPS: point back to BASSOON_SOURCE_EDGE_HANDOFF.md as the next reed step.
- CLAUDE.md's bassoon paragraph: one sentence at the end.
- Commit at milestones on `bassoon-tuning` (after T0-T1, after T2, after T3-T4, after T6's files).

## Standing rules (this phase)

- Physics in physical ranges; every value sourced or tagged (`design: optimized (...)`,
  `provisional: model knowledge (...)`). The Petersen-fitted tube stays the reference; the tuned tube is a
  switch, default off.
- **Lumped reeds are allowed** (the user, 2026-12-09). No reed searches for tone. The reed is picked in T1 and
  frozen; only its equivalent volume may serve as a global length lever.
- Experiments in check scripts and default-off switches. Don't edit air.py, double_reed.py or oboe.py.
  `config/woodwind/bassoon.json` stays as it is; the tuned tube gets its own config.
- Targeted tests only (`tests/woodwind/test_bassoon*.py`, `test_bore_impedance.py`), plus a test for each new
  switch.
- Patch with Write / Edit only: no heredocs, no `sed -i`, no `python -c` with backticks. LF, utf-8. ruff on
  named files only.
- `OPENBLAS_NUM_THREADS=1` for parallel jobs; one log per job under `reports/**/logs/` (git-ignored). Large
  `.npz` signals are not committed; the JSON / text results are.
- Listening files at -20 LUFS, screened first. `describe.py` reads "below" on the low notes, TinySOL's too:
  that's its range, not a fault.
- Stop for the user's ear before anything is adopted.

## Paste-ready prompt

```
We're tuning the bassoon. Read docs/woodwind/BASSOON_TUNING_HANDOFF.md first and follow it. My call: fit
any reed that plays (lumped is fine, ff only is fine, bright is fine) and get every note B♭1-D5 in tune or
close; tone and pp are out of scope for now. Make a new branch bassoon-tuning from bassoon-passive (or from
main if I've merged it). Do T0-T6 in order: the baseline with the lip's trim range, pick and freeze the reed,
fit the tube to played pitch (first register, then the upper register's vents and WFG's alternates), the
player's per-note lip trim, the check against the bar, the deep reed's pull on the tuned tube, and listening
files. Estimate run times first, keep the Petersen tube as the default (the tuned tube is a switch), write
results to reports/woodwind/bassoon/tuning/ and the double-reed record, commit at milestones, and stop for my
ear before anything is adopted. Report with the bar's answer per note.
```
