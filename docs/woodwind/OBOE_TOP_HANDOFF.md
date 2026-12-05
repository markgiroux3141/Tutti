# Handoff: why the oboe's top won't roll off (2026-12-05, for a fresh session)

## The question (the user's)

The main oboe is "not a bad oboe" and its Mozart takes "sound pretty good", but beside Iowa and Philharmonia it is
far buzzier: the real oboe "sounds like it has the top completely rolled off". The user asked:
- Is something missing in how sound goes through an oboe body?
- Would a 3D wave simulation of the tube show it?
- Why is this problem so resistant?

The aim is to get the user an intuition first, then a fix. Nothing here is adopted without the user's ear.

## What we know (the answer given on 2026-12-05)

- **A woodwind's body doesn't roll the top off.** The low harmonics stay trapped as standing waves; the bell and
  the open holes radiate the high ones readily. The radiation was probed (OBOE_DEPTH_PLAN.md "The radiation",
  `scripts/woodwind/oboe_radiation.py`): it is linear and passive; the bell's directivity moves 4-8 kHz by +-2-3 dB.
  The recording (Iowa's KM 84 at 1.52 m, anechoic) explains 3-5 dB (`reports/woodwind/oboe_room/README.md`; its
  script stayed in VST Experiments with the room engine).
- **The body is linear, so mf against ff separates body from source.** From
  `reports/woodwind/oboe/settle/checks_searched_mix3.json`: the 4-16 kHz top of the harmonics, model minus Iowa, median.

  | notes | model mf - Iowa mf | model ff - Iowa ff | model mf - Iowa ff |
  |---|---|---|---|
  | F#4 and up (24) | +9.4 dB | -0.9 dB | -1.2 dB |
  | A#3-F4 (8) | +17.7 dB | +8.0 dB | +7.1 dB |

  From F#4 up our ff matches Iowa's ff, and our mf is the players' ff. The gap there is the reed at mf (it slams
  shut each cycle), not the tube.
- **The players' reed closes softly.** Inverting the body against Iowa and Philharmonia
  (`scripts/woodwind/oboe_emitter.py`, `reports/woodwind/oboe_emitter/README.md`, `pulses.json`) gives a flow that
  closes over 0.2-0.4 ms; ours closes in 0.05-0.13 ms onto a hard plateau. Swapping in only the real closing edge
  removed the kazoo by ear.
- **No mechanism makes that edge stably yet.** The snap is the static flow law's fold against the staple
  (zeta_eff > 1; `reports/woodwind/oboe_edge/README.md`). None of these moves the flow: reed mass, damping, contact,
  squeeze film, the measured leak (`reports/woodwind/oboe_leak/README.md`), or the resolved reed and mouth (branch
  `spike/reed-deep`, unmerged). A pinched, damped embouchure has the edge, but with little margin. The settled
  embouchure (`reports/woodwind/oboe/settle/README.md`, branch `oboe-leak`, behind `Oboe.settle`, off) holds on
  only 9 notes and none of B3-D#4. The user's reaction to it, without adopting it: "not a bad oboe".
- **The low register is still 8 dB too bright at ff,** so something linear is wrong there too. The lead
  (fable/OBOE_DARKNESS_FINDINGS.md): against Almeida 2016 Fig. 7 (a YOB-441, every key released, reed off;
  `data/datasheets/almeida_2016_fig7.csv`), the model's input impedance peaks between 1.5 and 2.6 kHz stand at
  +9 to +10 dB re Z_c, where the measured ones stand at 0 to +5. The first peak agrees. It is one fingering on
  another maker's oboe.
- **A 3D model of the bore itself would add nothing.** The bore is narrow enough for plane waves to well past
  10 kHz. The 3D parts are the bell (done) and the tone holes, whose flow and mutual coupling the 1D formulas
  approximate. That matters only if the low register's impedance is wrong.

## Progress (2026-12-05; superseded by OBOE_REED_HANDOFF.md)

E and 1 are done. Stopped for the user's ear on `reports/woodwind/oboe/eq/listen/`.

- **E** ([reports/woodwind/oboe/eq/README.md](../../reports/woodwind/oboe/eq/README.md)):
  - At mf and ff, one EQ curve per dynamic explains the gap as well as one curve explains Iowa against
    Philharmonia: a 6.7 dB residual against 7.0. pp depends on the note.
  - The Hz alignment wins by the same margin as between the two references, so that test doesn't separate body
    from reed (the closing edge is fixed in seconds).
  - The EQ changes by +10 dB at 4-8 kHz from mf to ff, against about 3 between the references: most of the mf
    gap is the source.
  - Constant across dynamics: about -6 dB at 4-8 kHz (-9 in the low register), and a 2-5 dB deficit at
    1-2 kHz.
- **1** ([reports/woodwind/oboe/low_body/README.md](../../reports/woodwind/oboe/low_body/README.md)):
  - The engine = its frequency domain (0.1-0.6 dB).
  - Plitnik & Strong 1979's measured Strasser (B3-G4, digitized in
    `data/datasheets/plitnik_strong_1979_measured.csv`): our tube's peak-to-dip is too large by +10 / +6 /
    +4.5 dB (< 1.2 kHz, 1.2-2 kHz, 2-3 kHz). Twice the walls' loss matches all three.
  - But in the engine x2 takes only ~3 dB off the low ff top. It detunes 30-40 c, and A#3 / B3 / D4 go
    near-sine with today's cells.
  - Measured, the 2-3 kHz peaks stand 15 dB under the strongest; ours 7.6, and no loss term moves that.
  - Options for the user: (a) a sourced extra loss x1.5-2 (a refit); (b) the holes' external interaction in 1D
    (Lefebvre et al. 2013) as a probe; (c) on to steps 2-3.

## The plan (in this order)

Work on a new branch `oboe-top` from `oboe-leak` (main doesn't have the settle switch or its tools). Commit only
when the user says.

### E. The EQ that turns our notes into the players' (the user's experiment): intuition first

Not a fix: no EQ goes into the instrument. It shows how much of the gap one fixed filter could explain, and the
EQ's shape says where the gap comes from. Cheap: held notes take about a second each. New script
`scripts/woodwind/oboe_eq.py`.

1. **Curves.** For each note A#3-F6 at mf and at ff (pp too, where Iowa has it), measure each harmonic's level the
   same way on:
   - the model's held note (`oboe_settle.held_run` on the main oboe, the middle 0.4-1.9 s);
   - Iowa (`tutti.core.reference.notes`, the middle half);
   - Philharmonia (`oboe_emitter.phil_whole`, the 1.5 s notes' middle).

   Use framewise phasors on each frame's own f0 (`oboe_source.measured_f0` / `phasors`, as
   `oboe_settle.top_of_recording` does), up to 16 kHz. Normalize each spectrum to its total harmonic power, so the
   curve is a shape and level-neutral. The EQ is the per-harmonic dB difference. Put it on a frequency grid:
   interpolate in log frequency, smooth to 1/3 octave, and hold flat above the last harmonic seen in both. Also
   compute Iowa -> Philharmonia, two real oboes, players, rooms and mics: that is the floor for "uniform".
2. **How uniform** (the user's question):
   - the global curve (the median over notes, per dynamic) and each note's residual from it (rms, dB, 250 Hz-12 kHz),
     against the Iowa -> Philharmonia residual;
   - the curves aligned in Hz against aligned in harmonic number: whichever leaves less residual. A fixed-Hz shape
     points to the body, the radiation or the recording; a harmonic-number shape points to the reed's waveform;
   - mf against ff: a body EQ is the same at both dynamics, a source EQ isn't. The table above predicts mf about
     -9 dB on the top and ff about 0 from F#4 up; the low register needs more at both;
   - per register (A#3-F4, F#4-C#5, D5-F6), to see whether three curves do what 32 do.

   Plots: all the notes' curves overlaid, per dynamic, with the median and the Iowa -> Philharmonia band
   (`git add -f` the plots the README shows).
3. **Listening.** Apply the EQ to the K. 314 renders on the main oboe (`reports/woodwind/mozart_k314_main1205/`, the
   dry takes; their notes are in `performance*.json`). It's a time-varying filter:
   - an STFT (2048-sample frames at 48 kHz, hop 256);
   - per frame, the gain curve of the sounding note, its curve interpolated by velocity between mf and ff;
   - crossfades over 20 ms at note boundaries, a slur's included.

   Takes, each -20 LUFS, dry:
   - (a) as rendered;
   - (b) the per-note EQ;
   - (c) the global EQ (one curve per dynamic);
   - (d) the three register curves;
   - (e) optional: the settled candidate (`searched_mix3_config.json`) plus its own per-note EQ.

   Do the same for held notes beside Iowa and Philharmonia, the tongued scale and the slurred phrase
   (`oboe_settle.LISTEN_*`). The EQ can't add the players' noise, vibrato or motion; say so.
4. **Report** in `reports/woodwind/oboe/eq/README.md`:
   - the curves;
   - the uniformity numbers;
   - the Hz / harmonic-number and mf / ff verdicts;
   - what E says about 1-3 below.

### 1. The low register's body (hours, cheap; decides whether a 3D model is worth building)

1. **The engine against its own frequency domain.** For the fingerings A#3, B3, C4, C#4, D4, D#4, E4, F4 (and G4,
   C5 as controls), compare the time-domain bore's input impedance with `oboe_design.input_impedance`, 0-8 kHz.
   Get the former from an impulse at the reed end with the reed held shut. Check peak heights and frequencies, and
   above all the losses above 1.5 kHz. The radiation work compared the radiated path this way; extend it to Z_in
   per low fingering.
2. **Against measured oboes.**
   - Almeida 2016 Fig. 7 for its fingering (the lead).
   - Look for more measured oboe input impedances, especially low fingerings: papers; UNSW's music acoustics
     pages if they have an oboe; Almeida's and Vergez's theses. Provisional data is fine, tagged (`web: <url>`).
     For walled sources, ask the user: each URL alone in a code block.
3. **A loss audit,** if the peaks over 1.5 kHz stand too high. Find which term, inside physical ranges, takes them
   down 5 dB and holds the first peak:
   - the wall losses: the exact Zwikker-Kosten against the engine's approximation, and the extra loss measured in
     real woodwind bores over smooth-wall theory (source it);
   - the tone holes' models and their losses (Lefebvre & Scavone 2012, Dalmont);
   - the closed holes' cavities and pads;
   - the staple and reed.

   Check the effect on the ff top of A#3-F4 (target: close +8 dB) and on harmonicity (f2/f1 2.007-2.03 is the low
   register's playability gate, OBOE_DEPTH_PLAN.md).
4. **3D, only if 1-3 leave a gap.** Model the lower joint's tone-hole lattice for the A#3-F4 fingerings,
   frequency-domain BEM/FEM or a GPU FDTD (RTX 3080; keep a CPU reference). Compare its transfer matrix, 0-8 kHz,
   with the 1D hole model's. Reuse the trumpet's bell BEM tooling where it fits (`tutti/brass/`).

These are probes, not adoptions. An edit to `air.py`, `oboe.py` or `double_reed.py` re-fits the tunings (minutes to
~40 min): batch them, and bring options with numbers to the user before any refit.

### 2. A reed law fitted to the players' flow (the mf buzz itself)

Replicate, then relax:
1. Take the inverted flow (`reports/woodwind/oboe_emitter/pulses.json`; per note at mf, and ff where it exists) as
   the target: closing time, the shape of the minimum, the share of the cycle shut.
2. In the Python reference with hooks (`scripts/woodwind/oboe_reed_edge.py`; off = bit for bit), give the reed an
   empirical closing law with free parameters. Either a soft knee in the displacement-to-area map near closure, or
   a fitted flow characteristic U(dp) that closes smoothly.
3. Fit it per note so the simulated flow matches the inversion.
4. Relax: one parameter set, or one smooth in pitch.

Tag it `design: fitted to the inversion (oboe_emitter)`. Known risk: earlier flow-side hooks moved pitch (a 0.1 ms
area low-pass: -54 c) or stopped notes.

Judge whole notes:
- pitch;
- the slur gate (`oboe_settle.py phrases`, main 15 of 426);
- the bench (main 70 of 688);
- mp breath -5 %;
- Iowa / Philharmonia tops at mf **and** ff. The ff guard: ff must not go darker than the players' ff.

Adopting it would change `double_reed.py` and the Rust reed engine, keeping the Python reference and an agreement
test. That is the user's call, with options and numbers.

### 3. A player who keeps the reed from slamming

The settle is a fixed move. A closed loop may hold a regime that no fixed state holds:
- Build on `tutti/woodwind/feedback.py` (`LipListener`, a player function for `double_reed.simulate(..., player=)`,
  called every 5 ms; the Python reference only).
- Hear a closing proxy: the reed's shut share per cycle, or the slit's closing time from the opening trace.
- Steer the embouchure (p_M, the lips' damping, the area stiffness) toward the players' soft closing, within limits
  and lip rates. Back off when the amplitude drops toward the threshold.
- Try it first on the notes with no robust static state (B3, C4, D4, D#4) and on A#3.

No source says oboists do this mid-note; tag it provisional. Same checks as 2.

## Stop points

- After E and 1: report with numbers, the plots and E's listening set, then stop for the user's ear.
- 2 and 3 go behind switches; stop for the ear before anything becomes a default.

## Rules (the user's)

- Every value is sourced or tagged.
- Listening files: -20 LUFS, dry, beside Iowa and Philharmonia (`clarinet_depth.write_wav`,
  `oboe_blade.write_references`).
- Screen renders with the describer before the user listens.
- Targeted tests only (`test_oboe_design.py`, `test_oboe.py`, `test_woodwind_dynamics.py`, `test_woodwind_audit.py`).
- Patch scripts with the Write tool, `encoding="utf-8"`, `newline="\n"`.
- Estimate a run's time from measured rates before calling it quick.
- `OPENBLAS_NUM_THREADS=1` when the cores are busy.
- At the end, fold the results into `docs/woodwind/OBOE_DEPTH_PLAN.md`, `docs/woodwind/WOODWIND_PLAN.md` and
  `CLAUDE.md`.

## Paste-ready prompt

```text
Read docs/woodwind/OBOE_TOP_HANDOFF.md and do its plan in order on a new branch oboe-top from oboe-leak:
E (the EQ from our notes to Iowa / Philharmonia: per note and dynamic, how uniform it is, Hz vs harmonic
number, mf vs ff, then K. 314 and held notes re-rendered with per-note, global and per-register EQ as a
listening test), then 1 (the low register's input impedance: the engine against its frequency domain,
against measured oboes, a loss audit, 3D only if a gap is left). Report with numbers, plots and a
loudness-matched listening set and stop for my ear; then 2 (a reed law fitted to the inverted players'
flow) and 3 (a player who keeps the reed from slamming), each behind a switch. Every value sourced or
tagged; commit only when I say.
```
