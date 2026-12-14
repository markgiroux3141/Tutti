# The instruments of investigation

Each probe and measure used on the double reeds: what it measures, how to run it, its known faults and
fixed bugs, and **what to trust it for**. Script paths are relative to the repo root. Run times are as
measured in the record; estimate before you run, and pin BLAS to one thread when another job is running.

**The lessons that cost the most:**

1. **Held-note scores have passed the wrong candidate three times:**
   - law6 (the oboe audit, 2026-12-03);
   - the closing's kappa 1.5 (the 4-16 kHz top, 2026-12-05);
   - the behavioural reed (the B0 score, 2026-12-06).

   Each time the ear overruled. Use scores to screen, and the ear to decide.
2. **A darker note reads quieter in rms and LUFS at the same fundamental.** Compare levels by the flow's h1 or
   the mouthpiece level ([oboe_edge/README.md](../../../reports/woodwind/oboe_edge/README.md)).
3. **Measure pitch unconstrained (YIN or comb) before harmonics.** Three bugs came from the f0:
   - a ±3 % search faked darkness;
   - a sample-rounded period read h10-h15 10-29 dB low;
   - a 6.7 Hz peak bin lost harmonics on seven bassoon notes.
4. **Test a regime by continuation from a sounding note, not only by attacks from silence.** "Stops speaking
   when pinched" was a method artefact (Fable, [OBOE_DARKNESS_FINDINGS.md](../../fable/OBOE_DARKNESS_FINDINGS.md)).
5. **Above 2 kHz, TinySOL's pp is about half breath noise.** A "> 2 kHz re TinySOL" band compares our harmonics
   with their noise. Use harmonic shares or band tilts.
6. **Band-matching is not the ear.** The closed chimneys matched the bands and were heard worse.
7. **Our radiated is one point** (1 m abeam the middle of an unfolded line of openings; `air.LISTENER_M`).
   On fingerings with many open holes the openings interfere there by up to ±10 dB per band. G3's 1.4-2 kHz
   sat in a null, D3's 1-1.4 kHz in another (B-153). Compare bands with the sound power
   (`bassoon_passive_path.py openings`) before blaming a note.
8. **A single deep-reed run was one draw** (until 2026-12-09 night, B-157): ARPACK's random start made the reed's
   basis differ in round-off, which the note amplified: ~0.5 dB per band, a state flip on ~1 note in 10. Fixed
   (`v0`); before trusting a difference under ~1 dB in older results, re-run both sides. Also: importing
   `bassoon_shell_play` (or `bassoon_reed_dyn`) replaces `bassoon_reed.simulate` for the whole process. A test or
   script that imports it must put the original back (`test_bassoon_reed_shell.py`'s autouse fixture).

---

## A. Screening whole notes

### `tutti/woodwind/describe.py` (the describer), `scripts/woodwind/sound_describe.py [DIR] --real`
- Measures: words per note (squeak, octave, twelfth, warble, in-between, off-pitch, onset words) and
  `held_words` (segments past 0.8 s).
- Agreement: 28 / 36 of the user's labels; Iowa A#3-A4 clean 27 / 35, C5-B5 34 / 42.
- Faults:
  - URMP's rooms can't referee warble or in-between.
  - It calls vibrato "warble" and its 5.4 Hz pulses "transient".
  - It judges no level across a phrase (F4 +13 dB passed as "note").
  - **On the bassoon it reads every note below G2 as "below", TinySOL's real ones included** (its tracker
    doesn't reach the low register; [b3/README.md](../../../reports/woodwind/bassoon/b3/README.md)
    "Screening"). B0's recalibration was never done.
- Trust it for: body words from G2 up. Onset words are hints.

### `tutti/woodwind/audit.py`, `scripts/woodwind/oboe_audit_check.py`
- Measures: faults across a whole note (breaks, octave flips).
- Fixes: recalibrated 2026-12-03 on the user's labels (ABSENT_DB -25 -> -15 up to A4, wrong_start,
  upper_margin 0.06). Checked near-clean on Iowa (6 / 77) and URMP (17 / 604).
- Faults:
  - Before the recalibration it "does not reproduce the user's verdict".
  - `range` flags short tongued notes' scoops.
  - `reports/woodwind/oboe/audit/check.json` still scores law6 better on low_tongued, and which audit version
    wrote it is not stated.
- Trust it for: breaks and flips on whole notes.

### The phrase bench, `scripts/woodwind/reed_phrases.py --inst oboe` (with the audit and describer: `oboe_option1.py phrases`, 688 notes, 2 seeds)
- Faults: blind to warble; "the bench's ok overstated it"; it favoured law6.
- Trust it for: attack timing, and regression counts only together with the audit.

### `scripts/woodwind/bassoon_b3.py` (`play`, `compare`, `bands`, `ramp`, `passive`, `tone`)
- Measures: the 60-note grid (Bb1-F3 x pp / mf / ff), whole notes (four windows from 0.5 s), cents, closed
  share, prms, flow against Grothe 2015, LPC formants, octave bands vs TinySOL / Philharmonia.
- Flags: `--lips paired`, `--no-veq`, `--chimneys`, `--wall grothe`. 90-170 s on 8-10 workers.
- Checked: its regime check reads all 37 of TinySOL's notes as whole within ±10 c.
- **Fault: the reed lab's "whole" accepts up to 150 c** ([REED_LAB_DESIGN.md](../../fable/REED_LAB_DESIGN.md)
  0.3b). The headline "20 / 20 pp" is 15 within 50 c, "59 / 60" is 48, and the wall's "20 / 20" is 18. Always
  read "within 50 c" too.

## B. Spectral measures

### The top measure (4-16 kHz share): `oboe_source.framewise_top`, `oboe_settle.top_of_recording`
- **Fixed bug (2026-12-04):** the fixed-f0 version underread the players by up to 15 dB. The darkness gap
  "20-40 dB" became 2-24 dB (median ~15). The contact sweep's band check used the old measure and was never
  re-run.
- Faults:
  - It reads only frames within 100 c of the written pitch, so it is unreliable on notes that jumped register.
  - **It is blind to a fundamental-heavy tone:** the closing's candidate reached Iowa's top "by removing 1-4 kHz
    too".
- Trust it for: never alone. Pair it with `oboe_profile.py`.

### `scripts/woodwind/oboe_profile.py`
- Measures: harmonics, the 1-2 kHz share, centroid, h1, phrase levels per note.
- Built 2026-12-05 after the closing's failure.
- Trust it for: formant vs fundamental-heavy, which is the oboe's real target (ESTABLISHED A5).

### `refined_period` and `oboe_smoothness.py`
- `refined_period` fixed the s3 probe (2026-12-04): it read harmonics at a sample-rounded period, 10-29 dB low
  at h10-h15. **The "source 10-40 dB darker / path 31-38 dB brighter" claim was mostly this bug.**
- `oboe_smoothness.py` masked h1-h20 while summing to 8 kHz, so C4's "+14 dB noise" was false (fixed
  2026-12-04).

### The B0 spec / score, `scripts/woodwind/oboe_behaviour.py spec | baseline`
- Measures: bands, centroid, formant, h1, top, pitch, attack, level steps, evenness. Iowa + Philharmonia bracket
  it with floors (`design: chosen`).
- Fix: Iowa cut by pitch.
- **Fault: it preferred the behavioural reed the ear called fake.** "A score of held-note measures can't see
  realism."
- Trust it for: screening held notes, not realism.

### `scripts/woodwind/bassoon_pp_probe.py` (`--hf` ~18 min, `--corners` seconds, `--tilt main`)
- Measures: TinySOL's 7 playable pp notes, energy above 1 / 2 / 4 kHz with the harmonic share, and the ±0.3 ms
  windows around shut and reopen ("44-78 % of the reed pressure's HF").
- Fault: see lesson 5 (breath noise above 2 kHz).

### The human target, `scripts/woodwind/bassoon_human.py target` (`human/target.json`, `h0_target.txt`; ~1 min)
- Measures: per note and set, the level re the same set's ff, the band tilt and growth, > 1 / 2 kHz re TinySOL,
  and the noise floors. Extended to B4 in db2330c. Tests: `tests/woodwind/test_bassoon_human.py`.
- Trust it for: levels from TinySOL and Iowa; band growth from all four sets (gain-independent).
- Fault: RWC's level is ±5 dB.
- **Quote its +13.1 (+10.3..+17.3) growth, not the older "+8..+16".**

### The fizz split, `scripts/woodwind/bassoon_fizz_split.py NOTE [LIP_LOSS | struct json]` (~2 min)
- Measures: bands of the opening S, the blade speed v, the flow q, the mouthpiece and the radiated sound, plus
  the corner's rounding.
- It rules out the shutting corner and (mostly) the reed's 2 kHz resonance.
- **Fault: it does not split the reed from the passive path.** The mouthpiece and radiated rows are there
  (D2 ff: -30.0 / -34.1 -> -14.9 / -16.8 at 1.4-2 / 2-4 kHz), but there is no measured reference above 1.4 kHz,
  and its conclusions never discuss the mouthpiece-to-room gain.
- **Since 2026-12-09:** a third argument sets the mode (`ff`, `ff_mf`), and it also writes
  `hb/fizz_<note>_<mode>_<tag>_harm.npz`, the mouthpiece's and radiated's harmonics to 10 kHz, for
  `bassoon_reed_to_room.py apply`. Read between notes, it splits mouthpiece from path (B-150). A re-run of D2
  on main is within 0.7 dB of the first.

### The passive path on played spectra, `scripts/woodwind/bassoon_reed_to_room.py run --notes ... | apply --notes ...`, `scripts/woodwind/bassoon_passive_path.py holes | openings`
- **`run --notes D3 C2 G3`:** our transfers for notes Grothe didn't measure. The default stays Bb1 / F3, bit
  for bit. The fingering is now as played (`hole_fractions`).
- **`apply`** (~1.5 min, mostly reading the players' sets): each variant's h_s,r on the fizz split's mouthpiece
  harmonics, to 5 kHz, against TinySOL / Iowa / Philharmonia ff and DAGA's bassoonist on Bb1.
  - Open loop: a variant's change to the reed isn't in it.
  - 'base' reproduces the played radiated within 1.5 dB above 1 kHz.
- **`openings`** (~20 s): the radiated split by opening, the sound power over all directions of the unfolded
  line, and the incoherent sum.
  - The openings' sum matches `simulate`'s radiated within 1 dB a band (test).
  - `--hole-scale` is a probe, not run.
- Tests: `tests/woodwind/test_bassoon_passive.py`.
- Trust it for: our model's split between mouthpiece and room, and the listener's effect. Not for the real
  path above 1.4 kHz: nothing measured checks it (B-152).

### The passive variants played, `bassoon_fizz_split.py NOTE STRUCT MODE OUT_DIR` + `bassoon_passive_path.py closed | g517 | a9 | listen`

- What: the fizz split's struct takes `chimneys`, `wall` (b3.play's, closed loop) and `hole_loss` (the holes' jet
  loss x, patched into the deep reed's simulate copy); `closed` scores each note x variant (mouthpiece, abeam,
  sound power vs TinySOL / Iowa, medians over the notes every variant plays, the implied source); `closed
  summary` re-summarises without the drives; `g517` the path vs Fig. 5.17; `a9` the jet loss vs the base;
  `listen` -20 LUFS takes with TinySOL beside them.
- Cost: ~3 min a note alone; 96 runs in ~21 min at 12 jobs; `closed all` ~5-10 min (92 pulse drives).
- Output: `reports/woodwind/bassoon/passive/closed/` (reproducible), `closed_r1/` (before B-157), `a9/`, `listen/`.
- Faults: the harmonics' count from the radiated's own f0 can differ by one (trimmed); F#4's ff reference doesn't
  play in the split.

## C. Inversions and magic

### The emitter, `scripts/woodwind/oboe_emitter.py emitter | pulses | onsets | early`
- Measures: the players' reed flow, by inverting our linear body against Iowa / Philharmonia. It returns the
  model's own flow within 0.1-1.3 dB to 9 kHz.
- Faults:
  - **It assumes the body is right.** True for A#3-C4 to ~2 kHz; on the open-hole notes the body is ~7 dB high at
    2-3 kHz (ESTABLISHED B2), and the "real flow" absorbs that.
  - The players' scale comes from Iowa's median mf step (2.9 dB, provisional). The polarity is assumed.
  - "Set the players' DC so that their minimum flow is 0. So the inversion can't say whether the real reed shuts
    fully."
- Trust it for: the closing edge's timing on closed-hole notes.

### The oboe's hand of God, `scripts/woodwind/oboe_god.py run [--ramp] | fit | physical | governed`
- Modes: L1 forces the flow, L2 finds the opening the flow law needs, L3 is the puppet (an opening, closed loop).
- Faults and fixes:
  - The `Clock` (band-pass at f0, Q 2, period clamp 0.8-1.25) **picks the register** ("This is what the hand of
    God hid", closing C3). Q 2 passed C5's 2nd harmonic: fixed to Q 4 (`CLOCK_Q`, 2026-12-06).
  - The 0.2-0.45 s ramp made a bright first half second: replaced by a 0-50 ms ramp + tongue (C0).
  - Gains per note (x0.5-1); Iowa only (Philharmonia needs flow against pressure).
  - **It inherits Bernoulli's "nearly shut" artifact** (O-136).
- Trust it for: what our loop does with a given opening shape. Not for the tube's or the flow law's correctness
  (self-consistent), and not for the real reed's operating point.

### The apparent response, `oboe_behaviour.response`, `apparent_response` (in `scripts/woodwind/oboe_reed_response.py`)
- Measures: S_k / dp_k per harmonic on the clock's phase.
- Faults:
  - It inherits the inversion's flow law: **Bernoulli made R0's "nearly shut"**, and the re-inversion with a
    viscous slit (`oboe_register.py reinvert`) puts the real reed at 0.16-0.46 S0, never shut.
  - It inherits our body. Folding smooths corners. The mean opening is "roughly an upper bound".
- Trust it for: the lag (24-31° survives the correction) and the compliance (~0.05 mm²/kPa). Not the operating
  point.

### The bassoon's hand of God, `scripts/woodwind/bassoon_pp_god.py [--harmonics]` (~3 min), `simulate(forced_area_m2=...)`
- Variants: 'ratio', 'abs', 'own' (the control), 'ratio_tphase'.
- Faults:
  - 'ratio' divides by TinySOL ff's weak harmonics (spikes: the user's "synthetic").
  - **"The forced runs' 4-8 kHz bands are not evidence"** (the control adds +14 dB at 4 kHz).
  - **"'ratio' inherits main ff's 4 kHz excess ... Its 4 kHz says nothing about pp"**
    ([pp/README.md](../../../reports/woodwind/bassoon/pp/README.md)).
  - 'ratio_tphase' clips.
  - It borrows main pp's DC, which the inverse later found too low (Grothe's mean flows are 1.2-1.8 x).
- Trust it for: below ~2-3 kHz, as a bound on what a right motion can give.

### The inverse, `scripts/woodwind/bassoon_reed_inverse.py` (~3 min first, then seconds)
- Measures: the force F that the hand of God's motion needs in our reed's equation. It leaves 0.005 pM rms on
  main's own signals.
- Fault: borrowed phases; "TinySOL has no DC".

## D. The passive path

| tool | measures | run | trust / faults |
|---|---|---|---|
| `scripts/woodwind/oboe_low_body.py td \| fig7 \| ps \| bias \| audit \| engine` | the oboe's impedance vs Mamou-Mani 2012 (Bb3), Plitnik & Strong 1979 (Strasser), Almeida 2016 Fig. 7; the engine vs its own frequency domain (0.1-0.8 dB rms to 8 kHz) | seconds-minutes | Bb3 absolute to 2.4 kHz; peaks only |
| `scripts/woodwind/oboe_register.py imp \| reinvert \| best \| listen \| transfer` | impedance per band vs Howarths / Strasser / YOB-441; the viscous-slit re-inversion; radiated over staple harmonics | | `transfer` has **no reference**; its "keeps rising above the cutoff" holds on 4 of 9 notes |
| `scripts/woodwind/oboe_radiation.py`, `oboe_radiation.tube_solution` | the path from bore to listener (FD = TD within ~1-3 dB) | | self-consistent; bell directivity moves 4-8 kHz ±2-3 dB |
| `scripts/woodwind/oboe_eq.py` | the EQ from ours to the players' per note | | STFT smears attacks ~20 ms |
| `oboe_room.py` (VST Experiments only) | Iowa's room / mic (anechoic KM84 at 1.52 m) | needs the room engine | not reproducible here |
| `scripts/woodwind/bassoon_reed_to_room.py run \| show \| split \| g517 \| daga`, `simulate(drive_flow_m3s=...)` | a Gaussian flow pulse in place of the reed: third-octave shapes vs Grothe & Amengual Garí 2019; harmonics vs TinySOL / DAGA; Fig. 5.17 | `run` 16 s | **matches to 1.4 kHz (Bb1); nothing above is checked.** The untracked `reed_to_room/{base,chim,wall,chim_wall}_{Bb1,F3}.npz` hold `f` (20 Hz-5 kHz), `hsr` (room / mouthpiece), `hs`, `hr`, `tail_rel` |
| `scripts/woodwind/bassoon_directivity.py measured \| model` (25 s), `simulate(sources=True)` | band spread over a sphere | | our end-fire lobes (unfolded line) are not a real bassoon's |
| `scripts/woodwind/bassoon_wall_fit.py`, `bore_impedance.WallLoss(thermal=True)` | Grothe Fig. 2.14's Q's | | the loop's impedance matches `bore_impedance` to 1 % in f, 10 % in Q |
| `scripts/woodwind/bassoon_range.py passive \| flicks`, `parse_wfg_bassoon.py` | the full range's passive peaks per WFG fingering | | checked against the chart, not played pitch |

## E. Reed probes

### `scripts/woodwind/oboe_reed_edge.py` (the hooked reference) and `oboe_reed_edge_cone.py`
- What it is: `double_reed.simulate`'s source patched by string replacement, hooks off by default. `check [--notes
  A#3 E4]` must give max |diff| 0.
- Hooks:
  - `dm` `fr` `pm` `ks` `br` `sm`
  - `xl` `xs` (R1)
  - `GOD_Q` `GOD_S` `GOD_PUPPET`
  - `fa` `an` `kp` `sd` `sdr` (the closing)
  - `sc` `vs` `lk` (leak) `wf` (water film)
  - `ve` (Zener lag)
  - `hr` `hf` `tr`
  - `pw` `cp`
  - `@t0-t1` ramps
- Rates: Python ~8.5-9 s per 2.1 s note; Rust ~0.5 s.
- Gotchas: export OPENBLAS / OMP / MKL threads = 1 before multi-worker runs (3x slower otherwise); parallel
  `uv run` calls collide on Windows.
- Trust it for: bit-exact probes of the lumped oboe reed.

### E0, `scripts/woodwind/oboe_lips.py e0`
- What it is: the reed driven by the played staple pressure, exact to 1e-11.
- Fault: a single pass misses the loop's compounding (E1 found it).

### The 2D Navier-Stokes solver, `tutti/woodwind/depth/flow2d.py`, `crates/tutti-deep`, `scripts/woodwind/reed_deep_flow.py`
- Checked: Rust agrees within 1e-11. Slot Cd 0.69-0.73 vs measured ~0.62-0.65 (~6-10 % high).
- Fault: "too coarse to tune a law on".
- Trust it for: the fold's qualitative behaviour.

### `scripts/woodwind/bassoon_corners.py`, `simulate(probe_x_m=0.035)`
- Measures: the closing and reopening edges (w50, w90), and the opening harmonics vs Ishibashi Fig. 12.
- Faults: Ishibashi's probe tube loses above ~2 kHz, and **Ishibashi is an artificial mouth**.
- Trust it for: edge timing at G2.

### The reed lab, `scripts/woodwind/bassoon_reed_lab.py` and `scripts/woodwind/bassoon_reed_dyn.py`
- Modes: `bassoon_reed_lab.py` has `slit`, `lip`, `flow`, `leak`, `summary`; `bassoon_reed_dyn.py` has `check`
  (max |diff| 0), `params`, `map`, `two`, `strip`, `lips`, `fric`, `summary`.
- Variants: two-rate `a<a>_t<ms>_o<x>`, `h1`, damped-mass lip `l<Hz>_q<Q>`, wall / brake / floor `w b j`, the
  `i1` shut start, overshoot `p`, friction `x H X L`, lump `v`, ramps `s<x>_c<ms>`.
- **Fixed bug (2026-12-07):** "the first onset measure took the first passing of -3 dB and read 0.01 s on notes
  that build for a second (the tongue's blip reaches the held level at once)". `rise_s` was corrected and checked
  against the envelopes. **Check onset measures against envelopes.**
- **Known fault in every render before `i1`:** `simulate` starts the reed open and the tongue shuts it at t = 0,
  giving a -16 dB click 25 ms before every note. The fix was never applied to `bassoon_reed.simulate`.
- `scripts/woodwind/bassoon_reed_dyn_listen.py --set retuned | magic | wall` (~4 min) renders the takes.

### `scripts/woodwind/reed_lip_bar.py` (~70 s)
- What it is: Avanzini & van Walstijn's clarinet reed, in the frequency domain, with lips as bodies.
- Fault: V0's damping is 30 % low.

### The shell (the deep reed)
- Code: `tutti/woodwind/depth/reed_shell.py` (Blade, Shell, Pair; tested against Leissa, Timoshenko and rigid
  rotations) and `tutti/woodwind/depth/shell_reed.py` (`band_contact`, `lip_body`, `quasi_static_hz`,
  `side_leak`, `film_rows`, `lip_loss`, `set_lip_press`, `set_lip_body`, `area_response`).
- Scripts:
  - `scripts/woodwind/bassoon_reed_shell.py d1 | d2 | rig2 | lipped`;
  - `bassoon_reed_seam.py screen | full | base | v2`;
  - `bassoon_reed_player.py v8`;
  - `bassoon_shell_play.py run` (V9 `gsoft` / `gloud`, V6; `--qs-hz --x-lip --two-lips --body --seal --leak`;
    ~60-90 s a note);
  - `bassoon_shell_onset.py` (~6 min).
- **Fixed bugs:**
  - (1) The reduction dropped the static shapes (9062681): D3's first-pass numbers are invalid.
  - (2) **The band contacts chattered on Newmark's undamped Nyquist ringing.** Fixed by `quasi_static_hz` 2e4
    (ebe9708). **Every band-contact run before it is invalid**, including rf45_09's "12 / 20, V9 +1.1 / +0.3",
    which is still quoted. The tip-row D3 grid (the "today's shell slams 10-47 %" row) was never re-run.
  - `quasi_static_hz` is None by default in `ShellReed` (the user's call).
  - (3) **Still open, 2026-12-09 (B-169): the contact is unresolved at the tube's 96 kHz step even with
    `quasi_static_hz`.** Its set flips 130-240 times a cycle and makes the audible crackle (~10 clicks a second,
    B-168); the reed at dt / 2 converges it. **Fixed by `ShellReed.substeps`** (2 by default in
    `bassoon_shell_play.build`, `DT_SUB`, the user's call). Every shell-reed run before it carries the crackle.
- Fault: the film at x10-1000 viscosity is numerically unstable (NaN).

### Onset and regime scans
- `scripts/woodwind/bassoon_pp_regime.py ramp | hold | onset | rise | seed | human`: the onset's kind and the
  quietest held state (~4-20 min).
- `scripts/woodwind/bassoon_onset_dgk.py` (13 s): DGK 2000's second-order criterion. It "can't judge the tube"
  (truncation).
- `scripts/woodwind/bassoon_shell_onset.py --player --body ... --lag-us ...`.
- Faults:
  - **A first H1 count mistook the dying note's last window for a quiet state** (the report drops it).
  - `hb/kind_shell_lags.txt` mixes crashed jobs (IndexError) with results.

### Harmonic balance, `scripts/woodwind/bassoon_hb.py hb | twin | modes` (+ `_kind`, `_shelf`, `_lips`, `_liptune`, `_unequal`, `_lipdump`, `_thresholds`)
- Reed specs: `qs`, `m<f>q<Q>`, `s<rho>m<f>q<Q>`, `d<us>`, `film<x>`, `file:<npz>`. Seconds a point. Tests:
  `tests/woodwind/test_bassoon_hb.py`.
- Built on the lumped model: Grothe's static law, main's tube with channel and Veq.
- Faults:
  - It misses the shell's own 2 kHz resonance loop (the whole-band magic lag blew up on the shell: "HB never saw
    it").
  - **Its margins "don't carry" to the shell.**
  - hb section 6's lip-place table came from a scratch `lip_bodies2.py` that is not in the repo, so it can't be
    reproduced.
- Trust it for: the onset's order and kind in the lumped model.

### `scripts/woodwind/bassoon_human_loop.py player | growth | tract --reed <name> | h4-rig`, `--glottis-mm2`
- H2-H4: the player as a closed loop, the onset's growth, the tract (`Tract`), and the reeds `seam`, `cane`,
  `cane_true`, `eta2`, `eta4`, `ewell35/43/44/46`, `film_mu*`, `ob<ob>s<share>`.
- Fixes and faults:
  - Wolfe's 20 Hz wall compliance wound the lungs up: walls tensed at 80 Hz (provisional).
  - **`h2_growth.txt`'s "settles re ff" column reads -87..-94 dB**, against the README's -5.5..-10.7. A
    reference fault, undocumented.

### `scripts/woodwind/bassoon_lip_loss.py [NOTE]` (`LIP_X_MM=7`; ~30 s)
- The lip tissue's loss in small signal. `lip_loss` 3 gives "flat with a growing lag", which has never been fed to
  the onset tools.

## F. Players and searches

### The listening player, `tutti/woodwind/feedback.py` (`Player`, `humanize`, `LipListener`)
- Its ear agrees with the audit 99.8 % on real notes. The rescue ("Very cool") is not a default.
- Reused at the nearly-shut point (O-155 / X-201).

### Settle, `scripts/woodwind/oboe_settle.py gate | search | held_run`, switch `oboe_design.Oboe.settle` (off)
- No source says real oboists move the embouchure after the attack.

### `scripts/woodwind/oboe_dynamics.py all | iowa | swell | pinch | soft | place | law | candidate | stops` (~1 min on Rust)
- Measures per 0.1 s window: speaks, level, top over 4 kHz, shut share.

### The practising player, `scripts/woodwind/bassoon_practice_live.py`
- Speed: ~35-45 x real time, ~20 min a session, 12 in parallel. Flags: `--replay`, `--ff-only`, `--suffix`.
- It random-walks the embouchure (lip press per lip, lip bodies, breath) while the note plays, listening on the
  mouthpiece re the note's ff.
- **Faults fixed in 21ad914 (EAR 2):**
  - **The f0 was a 0.15 s window's peak bin (6.7 Hz).** It lost harmonics on F#2, G2, A2, A#2, D#3, E3, F3 and
    garbled their ff references. Replaced by `comb_f0`; the references were re-measured (F#2, A2, D#3 have no
    ff).
  - Doubled periods were called the note: fixed by `sub_share`.
  - The flat wrong-regime penalty was made graded.
  - Bests were lost on the way back: a rejected move now ramps back and re-listens.
- **Run 4 (EAR 3)** holds only a state just heard and kept, anneals its steps, and charges pitch beyond 15 c.
- Spectral ear: the radiated bands are estimated through the note's own mouthpiece-to-room transfer, measured
  on our ff, against TinySOL..Iowa ±3 dB (±5 dB where Iowa lacks the note).
- **Invalidated:** run 1 / run 2 passes and the EAR 1 references.
- Known limits:
  - States last a 0.15 s listen, not 3 s.
  - Run 1's pass used > 1 kHz energy only.
  - Runs 3-4 reuse seeds 1, 2.
  - The lip damping DOF goes down to 2 N s/m, below Gazengel's human 5.8.
- Files: `live_<note>_s<seed>[_ear2|_ear3].json`, `live_ff.json` (key `ear`).

### `scripts/woodwind/bassoon_practice_summary.py --glob ... | --ff [STRUCT]`
- The strict pass: the note by the describer, level -17..-11 ±0.5, > 1 kHz within 5 dB, bands within 3 dB.
  Run 1's pass is the same without the bands.
- `bassoon_practice_listen.py` writes TinySOL's pp first, then ours, at -20 LUFS.

### The reed walk, `scripts/woodwind/bassoon_reed_walk.py --notes ... --gens --lam`
- ~25 min a generation at 12 jobs; it resumes from `<name>.json`.
- Search space: an outer ES over the reed's build (E, grain ratio, scrape, tip, seam, eta, `lip_loss`, lip
  place), with the practising player inside.
- Score: held pp + 0.5 x the ff bands beyond 3 dB of the players' ff.
- **Fault: walk1 had no ff ladder,** so every new reed lost on "no ff". `FF_LADDER` was added for walk2
  (uncommitted). Only walk1's gen 1 is on disk (3 children).

### `scripts/woodwind/bassoon_practice.py` (untracked)
- An offline ES with the lip place and overbite as DOFs. Never run; the live player dropped those two DOFs.

## G. Added 2026-12-09 / 10 (B-162 to B-194)

Each tool's run, faults and numbers are in its LEDGER row and its docstring; this is the index. Under
`scripts/woodwind/` unless named.

| tool | measures / does | rows | trust / faults |
|---|---|---|---|
| `bassoon_tuning.py`, `bassoon_tune.py`, `bassoon_perform.py`, `bassoon_slurs.py`, `bassoon_listen.py`, `bassoon_legato_ref.py`; `tutti/woodwind/bassoon_tuned.py` | the tuning detour: the chosen instrument pinned, the tube fitted to played pitch, moving fingers and chimneys, slurs vs Philharmonia's legato glides | B-163 to B-167, B-170; [tuning/README.md](../../../reports/woodwind/bassoon/tuning/README.md) | judged against the pitch bar, not tone; D4-D5 open |
| `bassoon_crackle.py`, `bassoon_contact_log.py` | the fizz split into what repeats each cycle and what doesn't; the crackle against the contact's events | B-168, B-169 | showed the crackle numerical; every deep-reed run before B-169 carries it |
| `bassoon_film_response.py`, `bassoon_squeeze_probe.py` | the squeeze film's small-signal lag; the magic x1000 squeeze played | B-172, B-173 | magic (x1000 air's viscosity) |
| `bassoon_atlas.py` | threshold order over a human's space at once (tract, absorber), linear | B-174, B-177 | linear only: it predicts order, not the played onset |
| `bassoon_test_tubes.py` | the deep reed on tubes built with the note's peak first, a ladder to the bassoon | B-175 | |
| `bassoon_governor.py`, `bassoon_absorber.py` | amplitude-dependent loss at the openings (Szwarcberg 2024); a hand-of-God absorber bank at 2-6 f1 | B-176, B-177 | the absorber is magic |
| `bassoon_onset_bisect.py` (+ `_chain.sh`), `bassoon_onset_listen.py` | the onset's boundary by k-section to ~10 Pa from a gentle start; soft or jump | B-178 | its "SOFT" flag is a false positive at the critical point (B-178, designed bocal) |
| `bassoon_bore_sensitivity.py`, `bassoon_bore_design.py`, `bassoon_bend.py` | where the bore makes the octave's peak; a bore designed to put it under the note; the fold | B-179 | passive peaks only |
| `bassoon_soft_seal.py` (`run`, `listen`; variants incl. the film, the wall) | the soft seal (a magic leak that irons out), the top's attribution (area / pump low-passes, contact softness), and the listening clips everything since B-181 is measured on | B-181 to B-183, B-192, B-194 | the seal is magic; clips abeam radiated, -20 LUFS |
| `bassoon_mesh.py`, `bassoon_asym.py`, `bassoon_twist.py`; `reed_shell.unequal_pair` | the finer mesh (27 x 31) refitted and played; lopsided blades; the twisted pair | B-184, B-185, B-187 | `mesh/profile_*.npz` (the tip's gaps) feed `bassoon_shut_time.py` |
| `oboe_reed_frames.py`, `reed_trace_tool.py` / `.html` | the user's hand traces of Fuks & Sarvat's stroboscopic oboe frames | X-204 | one note, no lips, hand-traced |
| `bassoon_band_listen.py` | band-split listening files and each band's share (harmonic share per band) | B-186 | FFT masks, 1/6-octave edges |
| `bassoon_seal_sustain.py` | the clips' bands on the sustain, with and without the noise; `shares` for the players | B-188, B-189 | sustain 0.4 s to end - 0.1 s |
| `bassoon_sphere.py` | TU Berlin's anechoic sphere: a human bassoon's sound power vs its capsules, re < 500 Hz (`bands`) | B-190 | one player; the reference for D11 |
| `bassoon_seal_vs_sphere.py --listen DIR --clips name=tag ... --out JSON` | any listening folder's clips against the sphere and TinySOL, per band | B-191, B-192, B-194 | seconds |
| `bassoon_shut_time.py` | the slit's area from the tip profiles: edges, shut share, closings a period, vs Ishibashi's G2 | B-193 | the profiles' last 0.8 s |
| `bassoon_path_top.py` | the path's tilt (radiated minus mouthpiece) above 4 kHz on B-155's closed-loop runs | B-194 | our path, no measurement above 1.4 kHz |

## H. Added 2026-12-10 / 11 (B-195 to B-204)

| tool | measures / does | rows | trust / faults |
|---|---|---|---|
| `bassoon_lip_follow.py check \| linear \| dump \| run \| onset \| show` | the lip as a pad on the blade: a wrapper (`TissueReed`) that steps the deep reed's reduced model with full matrices, so a viscous layer (`c<Pa s/m>`) and carried mass (`m<kg/m^2>`) can sit on the blades over `pad<a>-<b>` mm from the tip; `uni` a lip that can let go; `F<n>` the lip's force; `seal` the soft seal on top. `linear`: the small-signal response and modes; `dump`: the response for the HB tools (`file:<npz>`); `run`: the five notes at the standard pp / ff with the bands minus TinySOL; `onset`: a breath ladder at one lip force (gentle, or `--tongue`), a line per run as it finishes, clips at -20 LUFS for whole notes; every run logs what the lip saw (force over the cycle, the pad's travel) | B-195 to B-204 | the engine is untouched (`check`: the dense step equals it; bare E2 ff within 0.4 dB of B-192's). The pad's place and length are provisional. Values: Gazengel 2007's lips, measured on a clarinet mouthpiece. **Run time:** a sounding 1.5 s note ~4-7 min at 14 jobs; a silent or near-threshold run ~3 x that (the seam band's contacts churn), so pick breaths that speak and never batch 100 blind. `run` prints only at the end; `onset` prints as it goes. Bands across different embouchures are not comparable (the tight embouchure alone darkens the bare reed 4-11 dB at 4-8 kHz, B-198): compare like for like |

## I. Added 2026-12-11 (B-205 to B-214)

| tool | measures / does | rows | trust / faults |
|---|---|---|---|
| `bassoon_lip_follow.py onset --notes ... --breaths ... \| --points NOTE:VARIANT:KPA ... [--controls] [--tube main\|tuned\|lip-<name>]` | any notes x variants x breaths in one pool (or single points), each run's level, bands, clip and describer screen, `onset.json` merged under a lock; `Fx<k>` in a variant: the lip's force as k x the note's pp force; `--controls`: each padded run's bare control at the same lip and breath; `--tube tuned`: the tuned instrument's passive side (tube, key map, covers, Veq, closed chimneys); `lip-<name>`: a refitted tube of `lip_follow/tubes/` | B-205 to B-214 | a round of 14 runs ~4.7 min on cached reed builds, ~10-12 min when each needs a new build (every lip force is a build). Since B-205 the wrapper logs the pad every 8th step and skips SciPy's input checks: 1.8 x faster, audio identical |
| `bassoon_lip_follow.py table \| summary \| map \| harmonics \| listen` | `table`: rows against TinySOL; `summary`: a grid, the pick per note (nearest in tune, clean) and its bare control; `map`: a note's whole notes ranked on the loud end's target (mids within 4 dB, top no more than +6 dB, 15 c, 6 dB over its pp), with the reed's shut share; `harmonics`: a clip's harmonics one by one against a reference; `listen --picks FILE --out NAME`: a listening set from a picks file (ours less the first 60 ms, -20 LUFS, each screened) | B-205, B-211, B-212 | the references (`refs/<note>/TinySOL_<dyn>.wav`) are single notes of one player: neighbours differ by up to 16 dB a band; "re < 500 Hz" compares our h1-h3 with TinySOL's h3 on C3 (its h1, h2 are weak). The describer reads every note under G2 as "below", TinySOL's too |
| `bassoon_lip_pull.py` | each note's pull (played minus the tube's passive peak) on two tubes at the same lip and breath, and how much it changes | B-209 | reads stored runs only |
| `bassoon_lip_tune.py emb \| fit \| loop \| report \| replay` | the maker's loop with the damped lip: one embouchure a note chosen for holding the note, `bassoon_tune.fit_tube` on the pulls, replay, refit; `--all-holes --hole-x --bocal`: past the replica's bounds (Petersen's measured holes freed) | B-213, B-214 | a fit is 0.5-4 min, a round's replay ~10 min. The loosened tubes are design: optimized, not a replica. The fit's Petersen weight is fixed (the Jacobian's workers re-import it) |

## J. Added 2026-12-11 (B-215): the deep reed's loop in Rust

Sections H and I's run times are the Python reference's; with `--engine rust` (the default since B-215)
divide them by ~15.

| tool | measures / does | rows | trust / faults |
|---|---|---|---|
| `crates/tutti-woodwind/src/shell.rs`, `tutti/woodwind/depth/shell_rust.py` (`steps`, `simulate`) | the reduced shell reed's step with the pad (damping, mass, `uni`, `one`) and `bassoon_reed.simulate`'s tube loop, in Rust; `shell_rust.simulate(bore, ctl, reed, t)` takes a built `TissueReed` and returns `bassoon_reed.simulate`'s outputs; the reed builds stay in Python | B-215 | agrees with the reference to round-off per step (`tests/woodwind/test_shell_rust.py`), not bit for bit. Refuses what it does not do: a lip body, the film, the wall shunt, leak with slit. The soft-seal `run` path and every other deep-reed script (`bassoon_shell_play.py`, ...) still step in Python |
| `bassoon_lip_follow.py --engine rust \| python` (`$TUTTI_SHELL_ENGINE`) | which loop `onset` (and so `bassoon_lip_tune.py`'s replays) runs; rows carry `engine` | B-215 | a 1.5 s note: 8.4 s alone on a cached reed, 21 s with a new reed build (each lip force to 0.01 N is one, ~12.5 s), 1.3-1.8 s a run in batches of 8; the reference 148 s alone |
| `bassoon_lip_follow.py steady --picks FILE \| --points NOTE:VARIANT:KPA [--tube T] --dur 1.5 [--draws 8]` | is a point one note: each point tongued `draws` times, the k-th's breath x (1 + k e-13); the draws by outcome, the whole notes' pitch and swing, min to max; `steady.json` | B-215 | **run it on any point before calling it a note**: a tongued start amplifies round-off and a point with two states lands in either (one stored point in five). 41 points x 8 draws ~10 min. It says nothing about the tone |
| `bassoon_lip_follow.py agree [--sample 100 --draws 3 --like ...]` | the Rust loop against the stored Python rows: a seeded sample run again, the state, pitch, level, shut share, envelope and bands compared; Rust against itself across the draws as the yardstick; `agree.json` | B-215 | 79 of 100 steady, all 79 as Python. The measures' tails (max 5.6 c, 7.5 dB a band) are rows with the same label that are still two states; three draws don't catch every one |

## K. Added 2026-12-11 (B-216 to B-220): the map with draws, the held chimneys, the bell

Rates measured in Rust at 14 jobs: a 1.5 s point ~1.3-1.8 s in batches, a new lip force +12.5 s (one reed
build a force, run first); the 28-note band map 1,873 points in 39 min, 5,190 runs in ~2.5 h.

| tool | measures / does | rows | trust / faults |
|---|---|---|---|
| `bassoon_lip_map.py run --tube T [--band \| --fx .. --breaths .. \| --points N:V:KPA \| --plan F \| --emb T2] [--notes ..] [--pad P] [--draws 3] [--whole-only]` | the damped lip's points on a tube, each drawn `draws` times; rows hold numbers only (state, pitch, level, bands, screen) in `lip_follow/map/<tube>.json`; a rerun skips what is there | B-216 to B-220 | `--band`'s lip forces and breaths are a design choice from a five-note pilot; 1.5 s notes (four of 92 points moved past 15 c at 2.5 s) |
| `bassoon_lip_map.py grid --tube T --notes ..` | a note's map: pitch and level per lip force and breath | B-218 | prints the mean of the draws; read `line` for steadiness |
| `bassoon_lip_map.py line --tube T [--save F] [--plan F --by breath\|force]` | per note the in-tune line from soft to loud: points whole in every draw at one pitch (3 c), within 15 c, no fault word, none decaying; the range is the widest stretch with no step over 6 dB; `--plan` writes the next points where the pitch crosses zero (a secant along the breath: no builds; along the lip: builds) | B-218 | the fault words exclude the oboe's "in-between" (TinySOL's bassoon has h1 14-23 dB under h2 on F#3-A3); the 6 dB gap rule is a design choice |
| `bassoon_lip_map.py back --tube T --lines F` | the loud end with the pad further back (`BACK_PADS`): each pad's loudest point on the line, its bands against TinySOL's ff, the range with the place as a dial | B-219 | two places, the low half only |
| `bassoon_lip_map.py listen --tube T --lines F [--out listen_line] [--back-tube T2] [--dur 2.5]` | the line by ear: per note soft / medium / loud replayed with clips beside TinySOL's pp and ff at -20 LUFS, the three in a row at played levels, the further-back loud note | B-218, B-219 | replays are new draws at the listening length: read the README.txt's screens |
| `bassoon_lip_map.py hybrid`, `tone --tubes .. --emb T` | test tubes `lip-h1..h8` (`lip-s2` with one group of changes put back to `lip-r1`'s); the same embouchures on several tubes, bands against TinySOL's ff | B-216 | five notes, three draws |
| `bassoon_lip_tune.py loop ... --hold-chimneys measured \| all` | the refit with the chimneys of Petersen's Table II holes (or all) held at their source values | B-217 | design: optimized, not a replica |
| `bassoon_lip_tune.py loop ... --tier bell`; `bassoon_tune.py` tier `bell`; `bassoon_tuned.body_from_spec` `bell_dl_m` | one parameter: the bore past the last hole + 20 mm stretched, the exit radius kept (-80..+20 mm) | B-220 | absent from a spec: the body unchanged (`test_bell_moves_only_the_end`); the replica's bell is provisional |

## L. Added 2026-12-11 / 12 (B-221 to B-224): the lip's place as a dial, the lip at run time

Rates measured in Rust at 14 jobs beside other jobs: the place map 6,422 runs in ~3.1 h; a live 1.5 s note
30 s on one core (a built pad's 6.9 s: the lip's 387 points against the basis each reed step); a 7.1 s
swell 230-250 s, a 3-4.5 s phrase 120-150 s. **Do not edit `crates/` while a Rust batch runs**
(`check_build()` raises `StaleBuild` in every job started after the edit).

| tool | measures / does | rows | trust / faults |
|---|---|---|---|
| `bassoon_lip_map.py place --tube T [--draws 3] [--tubes T2 ..] [--plan F] [--save F]` | the lip's place as a dial (`PLACE_PADS`: the pad's front edge at 3, 3.75, 4.5, 5.25, 6, 7.5 mm): per note each place's in-tune line, the range with the place free, the loud end's bands against TinySOL's ff, the steady share per place; `--plan` writes the next points (`plan_place`: the breath where the pitch crosses zero, per place and lip force); `--save` the lines and each note's dial (`map/place_<tube>.json`) | B-221 | the static lip is not moved with the pad; 7.5 mm is the grid's end, not the dial's; 1.5 s notes |
| `bassoon_lip_live.py table \| static` | `LiveReed`: one reed build (4.21 N) with the lip's height and the pad's place as inputs per tube step; `table` builds the lip heights of the true builds (286, 0.95-8.69 N; `live/press_table.json`), `static` the rest slit pressed to each force against the true build's | B-222 | a force is asked for by height (the force read back is 0.42-1.13 x the build's); under 2.5 N approximate (bands to 1.5 dB) |
| `bassoon_lip_live.py check [--notes ..] [--draws 1]`; a variant name with `live` in `bassoon_lip_follow.py` (`pad3-11_c1.4e5_live_Fx0.7`) | each note's soft, middle and loud point of the line played on the live reed against the true build's map rows | B-222 | one draw against three; a tongued run is one draw on both sides |
| `bassoon_lip_live.py moved [--notes ..]` | the pad at another place three ways (its window there from the start; tapered; moved there inside the note) against the true build there | B-223 | the taper (0.5 mm) is numerical; 500-1,000 re-factorings a moved take |
| `bassoon_lip_live.py law [--notes ..]` | per note the embouchure path through the map's own in-tune points (the knots: level, lip N, breath) and the least-squares line breath = a + b x lip N | B-223 | the straight line is not playable (9 soft ends under threshold); `KNOT_DB` 1 dB is a design choice |
| `bassoon_lip_live.py swell [--notes ..] [--dial \| --place SOFT_MM LOUD_MM] [--retrim ROWS] [--draws 1] [--out NAME]` | a swell inside one tongued note (soft 0.7 s, to loud 2.5 s, 0.7 s, back 2.5 s, 0.7 s) along the path; `--dial` moves the place to the note's own loud end; `--retrim` corrects the breath per dynamic from an earlier run's pitch (the player's ear; only where the breath moves the pitch 30 c/kPa or more) | B-223 | one draw a take; the trim's slope is read from `lip-t2`'s band map; rows in `live/<NAME>.json`, signals in `live/takes/` |
| `bassoon_lip_live.py phrase [--names ..]` | invented slurred phrases (`PHRASES`: a scale, two arpeggios with a dynamic, a fifth), each note at its path's embouchure for the dynamic there | B-223 | one draw each; untrimmed |
| `bassoon_lip_live.py listen --outs ROWS .. [--sub listen]` | the takes as WAVs at -20 LUFS with a README.txt of each take's numbers (`live/<sub>/`) | B-223 | a trimmed take replaces its untrimmed one |
| `crates/tutti-woodwind/src/shell.rs` `Live`; `tutti/woodwind/depth/shell_rust.py` `live_arrays` / `live_state` | the live reed's loop in Rust: the one-way lip at a height per step, the pad's block re-made and re-inverted (Gauss-Jordan) when the place has moved 1 um | B-222 | against the Python reference 1e-8 per eight steps under a moving lip and pad; a whole run is one draw (`tests/woodwind/test_shell_rust.py`, the live tests) |
| `bassoon_lip_live.py swell --draw0 K --draws N` | the swells again as draws K..K+N-1 (the breath's nudge) | B-226 | a draw changes only the tongued soft start on low notes |
| `bassoon_lip_player.py chain \| corner [--notes ..] [--draws 3]` | the chained path (the standard pad's line, then one in-tune point per place further back); `corner`: the loud end reached by a straight slide, by the chain, and tongued there | B-227 | three notes (F#3, G3, G#3) |
| `bassoon_lip_player.py practise [--notes ..] [--rounds 2] [--draws 3] [--fresh [--keep-top]]`, `paths` | the practised path per note (`player/paths_lip-u1.json`): the chain as a swell, a top that is off the note dropped, the ear's trims per dynamic (the breath where it moves the pitch 30 c/kPa or more, else the pad's place inside 3-7.5 mm; a trim that loses the note is taken back), the table of ten bins from three draws read on the way up; `paths` prints the tables | B-228 | `design: optimized`; the way down differs on G3 (36-46 c) and G#3; 7.1 s swells, ~40 s of wall a second of sound a core |
| `bassoon_lip_player.py starts [--draws 3]` | where a note can be tongued directly: six own dynamics x draws of 0.8 s, a start clean when it is the note within 20 c, speaking within 0.15 s; the runs of clean dynamics are the note's start ranges (kept in the paths file), a note outside them is placed (`Player.placed`: started at the nearest, held 0.10 s, moved along the path in 0.25 s) | B-230 | 0.8 s takes; the low notes' starts are slow at most dynamics (the model's) |
| `bassoon_lip_player.py phrase [--names ..] [--draws 3] [--attack HOLD MOVE] [--balance B] [--out ROWS] [--tag T]` | invented phrases (`PHRASES`: tongued and slurred scales soft / medium / loud, a low scale, slurred fifths and octaves, repeated tongued notes, a swell inside a slur, a soft low entry, long tones, a slow melody) on the practised paths, judged per note over its whole length | B-230 | one process per rows file (two writers lose rows) |
| `bassoon_lip_player.py chorale [--kinds tongued legato tongued_rand] [--draws 2]` | Bach10's chorale 01 (Ach Gott und Herr), the bassoon's part as written (36 notes G2-C4, 94 to the minute, 20.6 s), from the set's MIDI | B-231 | the slurs of `legato` are ours (the part has none); a take is ~13 min of wall |
| `bassoon_lip_player.py reach [--notes ..]` then `budget [--notes ..]` | the budget per note at soft / medium / loud (0.1, 0.5, 0.9 of the practised path): each dial ramped away over 1.5 s (the breath +-35 %, the lip +-1 N, the place +-1.5 mm) until the note is lost (50 ms with no pitch, 50 c from the note, 30 c from where it was, or 12 dB down); the slopes from the ramps' near part; room = a third of the nearer distance (`budget_at`); `budget` prints the table and the map's version beside it (`budget_map_at`) | B-232 | one draw a ramp; 458 ramps ~50 min at 14 jobs; **`--notes` with a subset overwrites `budget.json` with that subset: run the full `budget` after**; the low notes' breath rooms are the ramp's span, not an edge |
| `bassoon_lip_player.py pulse [--notes ..]` | each dial alone as a sine at 1.5 / 4.1 / 14 Hz on held notes (C2, G2, D3, G3, A#3, C4 x 3 dynamics): the pitch's, level's and 1-4 kHz band's complex answer over the ramps' static slope, the medians per register kept as `factors` in `player/fluct_lip-u1.json`; the table of each dial alone as the vibrato against the players' level and brightness swings | B-233 | six notes stand for two registers (under C3, C3 up); stored rows are reused |
| `bassoon_lip_player.py verify [--notes ..]` | the rules (`vibrato_of`, `random_of`) on the pulse notes: plain, the vibrato alone, the random part alone, measured with `bassoon_wobble`'s measure; writes the bands' corrections (`band_gain`) | B-234 | one draw; the corrections are on the pitch only |
| `bassoon_lip_player.py verify-level [--notes ..] [--refine \| --check]` | the dynamic's wander (`wander_of`) on the pulse notes: the random part with and without it, the level's and the pitch's unsteadiness per band over the players'; writes the level's corrections per register and band (`level_gain`); `--refine` one more pass from the stored gains, `--check` measures without writing | B-236 | one draw; the vibrato band's level stays 1.5 x the players' (the slow noise's skirt) |
| `bassoon_lip_player.py robust [--draws 3] [--resume]`, `robust-report` | every note x soft / medium / loud held 3.2 s: plain, with the vibrato, with the vibrato and the random part, draws each. A note is lost when over 2 % of its frames from 0.9 s on are off the pitch (the frames before are the start's, counted apart as slow starts). A cell that loses the note with a fluctuation while the plain take holds has its budget halved (`shrink` in the fluct file); a cell whose vibrato comes out more than a tenth from what the rule said keeps its own answer (`vib_answer`: the vibrato practised by ear); both are replayed, up to two rounds. `--resume`: the first round is the stored one | B-235 | 588 takes ~1.5-2 h at 14 jobs; several stages, each a new process pool: **do not edit the script while it runs** (validate an edit on a copy first) |
| `bassoon_lip_player.py listen-render`, then `listen` | the listening set's takes (swells and phrases plain / vibrato / vibrato + random, the scale at two other `BALANCE`s), then the files at -20 LUFS with the chorale's in `player/listen/` and a README.txt of each take's numbers and the describer's screen (single notes whole, a phrase's notes of 1 s or more) | B-237 | the describer calls every low bassoon note "below" and times only a wide swell's loud part |
| `bassoon_wobble.py sets [--only SET ..] \| show \| selftest` | real bassoonists' held notes (`real instrument samples/`: TinySOL, RWC, Iowa, Philharmonia, Bach10, PHENICX, URMP, TU Berlin): per note the pitch's, the level's and the 1-4 kHz band's motion in three bands (0.5-3.5, 3.5-8, 8-25 Hz), a vibrato's presence (a spectral peak 4 x its flanks on a note of 1.5 s or more), rate, extents, onset (`player/real.json`) | B-229 | the four-period window smooths the lowest notes (a 24 c vibrato reads 21.8 c at 58 Hz); the fast band is compared like for like only |

## M. Added 2026-12-13 (O-157 to O-175): the oboe's deep reed

All in `scripts/woodwind/`, results under `reports/woodwind/oboe/deep_reed/`; the Rust loop is the bassoon's
(`shell_rust.simulate`). Rates on 8 cores: a 1 s held note ~3 s of one core at 8 substeps; a phrase take ~50 x
real time on one core.

- **`oboe_reed_shell.py`**: the blade (`OboeBlade`, fitted to Almeida 2007), the pair, static checks.
- **`oboe_shell_play.py`**: `build(force, lip_mm, var)` (cached per build), `controls` (tongue, breath, `accent`),
  `flow_reed(sr, lump_m3)`, `one` / grids of held notes. **Default 4 substeps is not enough once the pad sits
  6 mm or more back: pass `var={"substeps": 8}`** (O-171).
- **`oboe_shell_note.py refs | grid | table | listen | render`**: one note at a time. `refs`: the Iowa and
  Philharmonia oboists' and today's oboe's harmonics per dynamic; `grid`: lip force x breath x pad x lips with
  any job key through `--extra` (the reed's volume, substeps, breath noise); each row carries the judge's
  verdict, the harmonics, the start's peak re the note and the mouthpiece's start maximum (a kicked start
  shows as > ~4 x and > ~20 kPa); `distance()`: the harmonics' rms dB to a reference to 8 kHz (the
  Philharmonia oboist's ~8 dB to Iowa is the floor). A tube named `<tube>x<s>` is scaled in length by s.
- **`oboe_shell_tune.py played | tune`**: the survey of every note and the tube's refit to the played pitch.
  `--homes note` uses the single-note setup (`NOTE_SETUP`); `--harm2-min` keeps the second resonances sharp
  (without it the fit pulls them to 0 and narrows F#4-A#4, O-174); `--wrong-max` limits the octave resonance.
  A round: ~6 min of runs + a fit under a minute.
- **`oboe_shell_live.py`**: the run-time reed (`take`: lip force, breath, pad place, tongue as tracks; the
  oboe's own fingers), `frames`, `judge`, `edges_db` (the click measure at note changes), `today` (the same
  phrase on today's oboe). Its own phrase player and `oboe_shell_mozart.py` belong to the first pass (O-168,
  O-169: falsified by ear).
- **`oboe_shell_phrase.py lines | listen | retune`**: a note's line from its map (the middle of the band
  above silence), phrases of tongued and slurred notes on a dynamic scale common to the notes, the screen per
  note (cents, share on the note, level, waver, describer, clicks), today's oboe beside each. `--names` takes
  phrases, sets (`five`, `low`, `first`, `break`, `second`) and `levels:all`; the articulation "a" is a slur
  with a push of the breath (`*_push` phrases); `--move` sets a slur's embouchure move. `retune --free holes`
  refits the tube's tone holes so each mapped note is in tune at its band's middle, the bore and the bell
  held (**`--free all` changed D4's tone: O-176**). The whole range: maps ~27 min, the set of 49 takes
  ~25 min on 8 cores. Since O-178: a knot sits at its band's true middle (`KNOT`), a line does not cross a
  gap in lip force (`FORCE_GAP_N`) and may span 18 dB (`RANGE_DB`); `spec` takes an arrival's options per
  note (a landing place, its hold and glide, the accent, the slur's move and lead, the tongue's timing and
  force, a brush of the tongue), and without them the tube's practised table
  (`note/gesture/practice_<tube>.json`, `gesture_of`: slurred leaps down, tongued leaps down, C6 from below,
  the half-hole notes' accent). Sets: `jumps` (the leap phrases).
- **`oboe_shell_k314.py passages | long | sizes`** (O-181; the oboe's K. 314 since O-182, also reached by
  `oboe_mozart_k314.py`): K. 314's passages on the per-note player, with the score's played notes and
  dynamic shapes (`oboe_mozart_k314.perform`, `shapes`), dry and plate into
  `reports/woodwind/mozart_k314/` (`k314_b<bars>[_take2]`), the screen per note in
  `screen_passages.txt`. `long`: notes held straight, then with vibrato, and the vibrato as played;
  `sizes`: a note's slopes and its vibrato's amounts. It uses three options of `oboe_shell_phrase.spec` new
  with it: `sound_s` (the tongue stops the note; rests), `shape` (the dynamic inside a note), `vib` (played by
  `oboe_shell_live.take`: breath and lip force in phase, uneven cycles). A tube's JSON may carry
  `fingerings` for notes beyond the chart (`oboe_shell_play.geo_of`; `dn-e1`: D6). A passage costs ~40 x
  its length on one core (30 s -> ~19 min).
- **`oboe_shell_gesture.py tongue | arrive | slur`** (O-178): the bench for an arrival, counted over draws.
  `tongue`: a note tongued between others (`--ctx chg`, or four notes named) or repeated (`rep`), a variant
  of the accent / tongue per run; `arrive`: a slur from a held note to every cell (lip force x breath) of the
  next, what holds there; `slur`: pairs of notes x gestures (`--variants`, among them `practised`: the
  player's own, and `tongued`), `--draw0` for held-out draws. A note holds when its last 0.15 s are on it;
  the README per run prints time to speak / another regime before it / cents. A two-note take ~60 s of one
  core; 200 takes ~20 min on 10.
- **`oboe_shell_map.py`**: the first pass's maps (kick-started below 8 substeps: O-165).
