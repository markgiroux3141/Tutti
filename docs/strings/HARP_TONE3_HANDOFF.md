# Harp: after tone2 / tone3: the user's calls, then the air law and the body (handoff, 2026-12-05, updated 2026-12-06)

The harp is on `pedal-harp` (worktree `D:\Claude Code Projects\Tutti-pedal-harp`, not merged).
Read, in order:
1. this file;
2. `reports/strings/harp/tone3/README.md` (the 1-2 mm end built; the comb nulls; the decays'
   frequency slope; "Your calls");
3. `reports/strings/harp/tone2/README.md` (what was built, step 0 again, steps B / C, "Your
   calls");
4. the top Status of `docs/strings/HARP_PLAN.md`.

## Where it stands

The four picks are the default (807f6b7). So is the release's one sample rule (a bug fix).
The 141 reference notes are re-rendered and re-measured (`tone2/step0.json`).
- Step B: the upper-middle's f glide is right at 10 N. From A#3 down, no grip inside 15 N closes
  it.
- Step C: the late decay's lever is the air law (W&LA's empirical (d_mm + 0.2) makes thick
  strings lose 2-5x the classical air loss), not a polarization pin. Le Carrou's sideways 0.15 /s
  on string 31 measures the string's own loss.
- After listening (the same day): the click ~2 s into the low notes is fixed and is the
  default. It was the loud window's end: the basis' inverse, the longitudinal modes' restart
  and the sympathy's restart (tone2 README "After listening"). The attack's missing snap is
  found: the 3-5 mm end spreads the release's last drop over ~1 ms (call 7, set 5).
- tone3 (2026-12-06): call 7 answered and built (p 1 / mf 1.5 / f 2 mm from string 28
  down; `finger.TIP_LOW_*`), the 141 notes re-measured (`tone3/step0.json`,
  `tone3/partials.json`). Found:
  - the fixed plucking positions null one partial per register;
  - the decays' frequency slope: gut below 500 Hz too fast (the air law), everything above
    ~1 kHz 1.4-2.5x too long (the wound eta_E; the body in the treble).
  tone3's calls: 1 the p end from 28 down (1 or 2 mm), 2 the position's scatter, 3 the
  decays (tone2's calls 2 and 4, then step D).

## First: the user's calls (tone2 README "Your calls")

Ask for, or read, the user's answers to:
- **1, the new default:** keep;
- **2, the wound strings' eta_E 0.02:** `wound_eta_x10` in `harp_tone_probe.py`. If adopted, set
  the wound strings' `eta_e` in `scripts/strings/harp_build_config.py` with the source
  "provisional: Woodhouse & Lynch-Aird 2019's polymer range 0.02-0.04, chosen by ear (set 2)",
  then regenerate the config;
- **3, the f grip:** my pick, keep 10 N;
- **4, the air law (a / b / c)** and **5, the body**: these decide the next build;
- **7, the snap (a-d):** the fingertip end by register (`tip_2mm` / `tip_1mm` in
  `harp_tone_probe.py`). If (b) or (c), change `finger.TIP_GRIP_POINTS` / `TIP_PRESS_FROM` or
  add a register step, with the source "design: chosen by ear (tone2 set 5), Chadefaux's
  kinetic share inside", then rerun `harp_snap_probe.py` and the finger tests. The xfail
  `test_kinetic_share_within_chadefaux` may come back inside.

Don't build any of them before the user decides. A fix heard as better becomes the default, and
the worse renders are deleted.

## If tone3's call 2 is (b): the position's scatter

- A per-pluck offset on `finger.plucking_position`, drawn through
  `tutti.core.common.rng(seed, f"harp position {label} {pluck}")`, ±0.03 L (provisional:
  RWC's spread on the low middle / wound strings, `reference/spectra.json` `beta`). The
  gesture needs a seed and a pluck index from the performance. Check that
  `harp_partials_compare.py` no longer finds a partial below every reference on most of a
  register.

## If call 4 is (b): W&LA's Eq. 11 without (d + 0.2)

- **The change:** `strings.HarpString.loss_factor` drops the `(1e3 * d + 0.2)` factor. Update
  the module docstring's "Checked on the Camac" paragraph with the new numbers.
- **Tests that move:** `test_harp_coupled.py::test_le_carrou_string_31_decay` (0.5 < r / 0.68 <
  2: ~0.39 / 0.68 = 0.57 passes, barely), and the depth pass's decay tests. Read each failure
  before changing a bound.
- **Then:** re-render step 0 (4 shards, ~15 min), re-measure, and give the user a before / after
  set.

## If call 4 is (c): the classical Stokes law, with the body's refit (step D)

This is a session of its own, in two steps.

1. **The body's share in the middle band first, with the air law at (c) in memory.** The
   target is Le Carrou 2009 Table II's in-plane decays: string 31 at 0.68 /s with all strings
   free, 0.54-0.57 with the others damped. The model's body adds 0.10 /s there now.
   - Candidates: HP2's levers (the board's extra loss, the rib's stiffness, the board's
     thickness, T1's modal mass; `reports/strings/harp/hp2/README.md`,
     `reports/strings/harp/shell/README.md`).
   - Fit them to Le Carrou's in-plane decays and T1 / A0 together (152.2 / 168.5 Hz). The gut
     at 6 GPa put A0 at 173.9.
   - A second target (tone3): the treble's high-frequency decays. Above ~1 kHz everything
     rings 1.4-2.5x too long, and in the treble only the body can take it (bending is 1-8 %
     of the loss there; the Stokes law makes it worse). Fit to the atlas's slice drops by
     octave (the early 0-0.2 s drop), not its single decay fit, which reads string 3's
     partial 1 at 2.75 /s against its modes' 4.3-4.9 (tone3 README, section 2).
   - Check C#3 / E3's partial 2 (the tone pass's step D: C#3 responded to the rib x 2 or the
     board x 1.3).
2. **Then the air law to (c) in code**, the tests, step 0, and the before / after set.
   - It changes every note's decay and the body's fit, so bring options with numbers before
     the build.

## Open (from tone2)

- **The low glide** (A#3 down 3-10x short; C#3 at about TU's level but a tenth of its glide):
  - first, a synthetic glide through `analysis.analyse` for the model's renders and the
    references alike: does the measure read both the same?
  - then the tension modulation's stretch on a 0.25 pluck;
  - Lynch-Aird 2018 Fig. 2 (gut's E_T against E_B) only if the first two leave it open.
- **A#3 f's brighter onset** (364 Hz against 249-265 since the gut's E). Check after the air
  law, which changes the onset's balance little, and the body.
- **The p dynamic** in the upper-middle and wound strings (compressed against RWC:
  `tone2/probes/dyn_steps.json`).
- **The onset's build-up:** the real notes are at full size in their first half-cycle, and
  the model builds up over ~6 ms whatever the fingertip end. The body's response to a force
  step puts its low part 4-6 ms behind the spike. Probe the body's low modes (their mass and
  loss) against Le Carrou's / Bell's admittance before anything else (scratch: a force step at
  string 32's port through `coupled.sound`).

## Rules (the user's, unchanged)

Those of `docs/strings/HARP_TONE_ADOPT_HANDOFF.md` "Rules":
- the worktree only;
- the main checkout's Python with `PYTHONPATH` set to the worktree;
- `OPENBLAS_NUM_THREADS=2` for compared renders;
- one git command per call;
- patch scripts with the Write tool;
- a source on every value;
- options before model changes;
- targeted tests only;
- flag diminishing returns.

Also:
- the config builder needs `--sources "D:/Claude Code Projects/Tutti Physics Based
  Instruments/cache/sources/harp"`: the worktree has no `cache/sources`;
- the decay tables: `scripts/strings/harp_partials_compare.py` (by register) and the
  slices' drops (scratch in tone3: by octave, log2 model / references' median);
- `harp_tone_probe.py`'s "old" variant is 9bec01e's renders in `cache/harp/tone_probe/old/`,
  and "pre_click" is 807f6b7's in `cache/harp/tone_probe/pre_click/`: never render them here.

## Paste-ready prompt

```
Continue the Tutti concert pedal harp in the worktree D:\Claude Code Projects\Tutti-pedal-harp
(branch pedal-harp, not merged). Read docs/strings/HARP_TONE3_HANDOFF.md first, then
reports/strings/harp/tone3/README.md, reports/strings/harp/tone2/README.md and the top Status
of docs/strings/HARP_PLAN.md.

The last sessions built the tone pass's picks, fixed the release and loud-window clicks, found
the attack's snap and built the 1-2 mm fingertip end from string 28 down (tone3). Tone3 also
found the fixed plucking positions' comb nulls and the decays' frequency slope (gut below
500 Hz too fast, everything above ~1 kHz too long). My calls: tone2 [2 wound eta_E 0.02 yes /
no, 4 air law a / b / c, 5 body ...]; tone3 [1 p end 1 / 2 mm, 2 position a / b / c]. Build what
I decided, following the handoff's branches, with options and numbers before anything else that
changes every note. If call 4 is (c), the body's refit (step D) takes both targets: Le Carrou's
in-plane decays and the treble's early drops. Re-render step 0 in 4 shards, give me a before /
after set at -28 LUFS, and write reports/strings/harp/tone4/README.md with "Your calls".
```
