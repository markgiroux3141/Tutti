# Harp handoff: the string and finger depth pass

Written 2026-12-05 at the end of HP4's radiation session, for a fresh session. The prompt to
paste is at the end.

## Why this pass

HP4 built the radiation (a 3-D BEM of the box) and the user listened. The verdict:

> "pretty synthetic... almost like a fast attack instant pluck of a string, and it gives a very
> pure tone sound that doesn't sound very natural. I want to hear a fleshy finger pull back a
> string and let it go and hear a rich string sound play."

And on the treble: "the high strings sound like bell tones in our model and not like a string at
all. I just want to make sure we're modelling every component to a proper depth that will result
in as accurate a simulation as possible."

**The radiation is not the problem.** HP2's monopoles, B and C all sound alike in fault. The
measurements below put it in the pluck, the strings' losses and materials, and the body's
mid/high loss. This pass takes the strings and the finger to the depth the rest of the harp has.
HP2's body options follow it, then HP4's listening again.

## Where things stand

The work is on branch `pedal-harp`, in worktree `D:\Claude Code Projects\Tutti-pedal-harp`. It
is not merged.

| Milestone | Commit | Verdict |
|---|---|---|
| HP1, one string | 672c955 | accepted by ear (before the full harp existed) |
| HP2, the body | 5720d7b | option A: colour judged after HP4; options B-E open |
| HP3, the coupled harp | 96d149e, af0ab97 (the tuning scatter) | "everything sounds good so far" |
| HP4, the radiation | b067e00 | built and checked; the sound is **not done** |

Read, in this order:
1. `reports/strings/harp/hp4/README.md`: above all "What the user heard, and what it means".
2. `docs/strings/HARP_PLAN.md`: the Status sections (HP4 first), "The hands", "Strings", and the
   Milestones.
3. `reports/strings/harp/hp2/README.md`: options B-E.
4. `reports/strings/harp/hp1/README.md` and `hp3/README.md`, for how the pluck and the axial force
   were checked.

The code:
- `tutti/strings/harp/strings.py`: the string (modal, two polarizations) and HP1's pluck.
  - `Pluck` is a prescribed force: the held quasi-static shape, moving at `speed_m_s`, released
    by a half-cosine force fade over `slip_s` = 3 ms.
  - `release_state` integrates it per mode (the exponential integrator).
  - `loss_factor` is Woodhouse & Lynch-Aird 2019's eta_air + eta_bend.
- `tutti/strings/harp/coupled.py`: the coupled harp. `perform(events, seconds)` and `sound(perf)`.
  `_axial` is the axial force (Woodhouse 2023's longitudinal modes, the phantom partials).
- `tutti/strings/harp/body.py` and `radiation.py`: the body and the radiation (unchanged by this
  pass).
- **The violin's plucking finger** (`tutti/strings/violin/engine.py`, the `Pluck` class and
  `docs/strings/VIOLIN_PLAN.md` "Pizzicato") is already deeper than the harp's:
  - the pad is a spring and a damper over its width (Chadefaux et al.'s Kelvin-Voigt finger);
  - it is solved implicitly through the sticking phase;
  - it lets go when its force reaches the grip.

**String labels:** '00' (top) to '45'. String 38 is a C (C-flat 2 = B1, 61.7 Hz). Counting down
from it the letters run C, B, A, G, F, E, D. So the F strings (F-flat = E) are 42, 35, 28, 21, 14
and 7, and the G strings 41, 34, 27, 20, 13, 6.

## What was measured (2026-12-05; model against VCSL and RWC at the same pitch)

| Finding | Numbers | Where it lives |
|---|---|---|
| **The pluck's smooth release strips the treble (the bells)** | Against an abrupt release, B6 (string 3) loses 23 dB of energy, with partials 2-8 6-21 dB weaker. B5 (10) loses 19 dB, E5 (14) 13 dB, B3 (24) 3 dB, B1 (38) nothing. | `Pluck.slip_s` and the half-cosine in `release_state` |
| The source of 3 ms | Chadefaux et al. 2012 (JASA 131, Tables II-III): sticking ~250 ms (56-431), slipping ~3 ms. Measured on one string: "the data presented in this paper are restricted to one string... players may adjust their plucking". He detects the release where "the string acceleration suddenly jumps"; ours never jumps. Frame uncertainty 0.58 ms. Guitar: slipping ~0.5 ms. | `cache/sources/harp/physics/chadefaux_2012_harp_plucking_description.pdf` |
| **No pull, no landing** | The envelope peaks 5-15 ms after onset in the model, 30-75 ms in the real harps (70-190 ms in the bass). The model starts at the release. | the pluck |
| **Too pure** | Energy away from the partials: 0.0 % (B3 / B5 / B6) against 0.1-2 % (to 21 % at B6) | no finger noise, friction or flesh |
| **Flat dynamics** | 2 / 5 / 10 N give p to f ~4 dB at the string, with the same timbre (B5's centroid 1060 / 1057 / 1049 Hz) | the pluck: force scales one shape |
| **Decays too long from B3 up** | Partial 1: B3 21.8 s against 9.6-12.2; B5 4.9 against 2.2-4.9; B6 3.8 against 0.8-2.1. HP4's done-when is within 30 %. | the strings and the body |
| The string's own share | String-only T60 (rigid ends): B3 22.9 s, B5 5.6 s, B6 2.5 s; air is 92-99 % of it. In the treble the real harp loses about twice that: the rest is the body's, and HP2's board takes almost nothing there (its knock is 12-19 dB low at 2-5 kHz). | `strings.loss_factor`, HP2 |
| **The air-loss correction is missing** | Woodhouse & Lynch-Aird 2019 Sec. 2.2: Eq. 11 "slightly underestimates the damping of thick strings and overestimates that of thin strings"; they apply x (d + 0.2), with d in mm, fitted on 20 strings. B3 22.9 -> 14.3 s, E3 31 -> 15.7 s, B1 273 -> 122 s; B6 2.5 -> 3.1 s. | `strings.loss_factor` |
| B6's coupled decay is longer than its string's own | 3.8 s against 2.5 s. Probably B5's second partial feeding it through a shared mode; check before trusting either. | coupled modes |
| **The bass's second note** | The wound strings' first longitudinal mode: string 41 at 969.5 Hz (its 21st partial is 0.7 Hz away), +3 dB over the note in the first second; string 38 at 1075 Hz, -13 dB. Gone without the axial force. The real harps have nothing in 0.7-3 kHz above -18 dB. Its loss `eta_e` = 0.002 is "a guess to be moved by ear" (config). The axial force does scale as the pluck squared (+8.2 dB for +4.1 dB transverse). | `coupled._axial`, config `eta_e` |
| **The wound strings are too stiff** | Inharmonicity 1.7x VCSL's B1 (B 9.8e-5 against 5.6e-5). The bending stiffness counts the steel core as solid; the core diameter is Bell's ratio applied (provisional). | config, HP1 |
| **No polarization split** | Le Carrou 2009 measured 0.29 Hz on string 31. The model's decays are pure exponentials: no beating, no two-stage decay. | HP3 |
| Materials | Nylon: W&LA 2019 (E = 4.5 + 39 sigma GPa, E'' 0.25 GPa). Gut: Bell's values from another harp, via Le Carrou 2006 Tab. 7.1. Lynch-Aird's measured harp strings are on hand and unused: `lynchaird_2017_mechanical_properties_nylon_harp_strings.xml`, `lynchaird_2018_gut_vs_synthetic_harp_strings.xml`, `lynchaird_2023_twisting_gut_harp_strings.xml`. | config |
| Fairness | VCSL and RWC are room recordings; the replica is anechoic. TU Berlin's anechoic harp is the fair comparison. Which subset to fetch is the user's open call. | |

## The pass, as proposed to the user (bring the plan with sources and numbers; the user decides)

1. **The finger, simulated (the biggest).** The whole gesture in time:
   - **landing:** the pad meets the string, damping what rings, a soft thump;
   - **sticking:** the pull, ~100-400 ms by Chadefaux's tables, the string riding the pad;
   - **slipping:** friction along the pad's surface;
   - **release:** abrupt, at the pad's edge or the friction limit.

   The pieces and the questions:
   - **Sources:** Chadefaux 2012 (the measured gesture, Dtr ~4 mm, Vtr, the kinetic share,
     phase durations, plucking position ~2/5, contact width ~2 cm); Chadefaux 2013 (the plucking
     model, `chadefaux_2013_harp_plucking_model.pdf`); the robotic finger and the thesis (same
     folder); the violin's pad.
   - **p / mf / f** become gestures (pull depth, speed, pad contact), not one shape scaled.
   - **The engine question:** the string is modal and exact. Only the contact window needs time
     stepping, on one string, ~0.1-0.4 s per pluck. Should it run on the rigid-end string (as
     `release_state` does now) or inside the coupled modes? The board is loaded during the pull.
   - **Checks:**
     - Chadefaux's release numbers and phase durations;
     - the real attacks (envelope rise, the first 30 ms's share above 2 kHz, the energy between
       the partials);
     - the partials' balance per register at p / mf / f against VCSL / RWC;
     - the p-to-f level steps (RWC has P / M / F).
2. **The losses:**
   - Woodhouse & Lynch-Aird's (d + 0.2) air correction (sourced; a one-line change in
     `loss_factor`);
   - the wound strings' longitudinal loss (options A / B / C in HP4's session; A, more loss in
     the wrap, was recommended);
   - B6's coupled-decay anomaly checked.
3. **The materials:**
   - Lynch-Aird's measured harp strings where they beat the other-harp values;
   - the wound strings' core as built (stranded or solid, the wrap's share), for EI (the 1.7x)
     and the longitudinal frequencies.
4. **The polarization split** and its two-stage decay, against Le Carrou 2009 Table II.
5. **The pitch glide** of a loud pluck (the stretch feeding back on the pitch), if RWC's F notes
   show one.
6. **Then, outside this pass:** HP2's body options for the mid/high loss, judged on the
   per-register decays (B3 / B5 / B6 should land within 30 % of VCSL), and HP4's listening
   again.

Steps 1-2 change every render: batch them, then re-render. The order and the finger's form are
the user's call.

## Measured rates (a busy machine; other sessions were running)

- One second of string 24:
  - `perform` 9.7 s;
  - `sound` through the box 20 s, through HP2's monopoles 11 s;
  - `hc.listening()` the first time in a process 17 s.
- `scripts/strings/harp_radiation_listen.py`: 45 min.
  - Of that, ~20 min is splitting RWC's three long files; cache the split notes under
    `cache/harp/` before re-running.
  - Each register is ~4.5 min, the A/B ~4 min.
- Tests: `tests/strings/test_harp_radiation.py` ~75 s; `test_harp_coupled.py` ~30 s;
  `test_harp_body.py` + `test_harp_string.py` ~25 s.
- `OPENBLAS_NUM_THREADS=4` when the machine is busy: threaded BLAS contended badly (an LU went
  from 0.06 s to 3.2 s).
- The BEM cache (`cache/harp/radiation/`, per microphone) is keyed on `bem3d.py`'s syntax tree.
  Editing its docstrings is free; editing its code re-solves (~17 min for the listening mic plus
  the checks' 138).

## The prompt to paste

```text
Continue the Tutti concert pedal harp: the string and finger depth pass.

Work in the worktree D:\Claude Code Projects\Tutti-pedal-harp (branch pedal-harp, not merged).
Read docs/strings/HARP_STRING_DEPTH_HANDOFF.md first, then what it lists (the HP4 README's
"What the user heard", HARP_PLAN.md's Status sections, the HP2 / HP1 / HP3 READMEs). HP1-HP3
are built; HP4's radiation is built (b067e00) but the sound is not done: the user heard it as
synthetic, an instant pluck with a pure tone, the high strings like bells. The aim of this
pass: a fleshy finger that pulls the string back and lets it go, and strings whose material,
losses and stiffness are modelled to the depth of the rest of the harp, so the harp sounds
like a real one.

Rules for this session:
- Tool calls: keep them simple. The Bash guard refuses compound commands that mention git or
  chain steps. Write scripts with the Write tool. Commit with simple git commands, one at a time,
  on pedal-harp, with the trailer
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>.
- Python: use the main checkout's interpreter,
  "D:/Claude Code Projects/Tutti Physics Based Instruments/.venv/Scripts/python.exe", with
  PYTHONPATH=<worktree> and WITHOUT -I for module code (with -I the main checkout's tutti, which
  has no harp, is imported). -I is fine only for scratch scripts that insert sys.path. Set
  OPENBLAS_NUM_THREADS=4 when other sessions are running.
- Data: the sources are in the main checkout's git-ignored cache/sources/harp/ (Chadefaux
  2010-2013, Woodhouse 2019 / 2023, Lynch-Aird 2017 / 2018 / 2023, Le Carrou 2005-2010, Bell
  1987) and real instrument samples/ (VCSL concert harp, RWC harp, Commons harp techniques).
- Testing and timing: targeted tests only. Estimate run times from the handoff's measured
  rates before calling anything quick.
- Values: every value carries a source. Tag moved values "design: by ear" or
  "design: optimized (...)". Never present invented values as data.
- Changes: bring sourced options before changes that invalidate renders (the finger model's
  form, the loss corrections, the wound strings' construction and EI, the longitudinal loss,
  HP2's options B-E); the user decides. Batch render-invalidating changes. Ask before any Rust
  port or before downloading TU Berlin's audio (ask which subset).
- Listening: at -28 LUFS, loudness-matched. No EQ or filters; relaxing moves physical values
  only. Check against reality (Chadefaux's measured plucks, VCSL / RWC attacks, spectra and
  decays per register, Le Carrou 2009) before calling a mechanism done. Listening files are
  invented phrases or single notes that isolate the symptom; E1 / E3 / E5 are on strings
  42 / 28 / 14.
- Reporting: flag diminishing returns and report progress unprompted. Update the Status
  section of docs/strings/HARP_PLAN.md and write a report README with a listening guide.
- Files: never run ruff --fix/format on a $VAR file list (explicit lists only); LF line
  endings; encoding="utf-8" in read_text/write_text; no backticks in python -c.

Start by reading Chadefaux 2012 and 2013, the violin's plucking finger, HP1's Pluck and
release_state, and Woodhouse & Lynch-Aird 2019's damping section. Then bring me the plan for
the pass before building: the finger model's form, with its sources and numbers, and the
order of steps.
```
