# The harp: a concert pedal harp from physics, tuned by ear

2026-12-04, the user's ask: the next instrument, prepared while other sessions ran. The sources are
found and read and the references downloaded. **HP1 (one string), HP2 (the body), HP3 (the
coupled harp), HP4's radiation, the string and finger depth pass, the release pass and the
shell (an option, off) are built; the reference audio is analysed**
on the branch `pedal-harp` (worktree `../Tutti-pedal-harp`): see "Status" just below.

## Status (2026-12-06, night: the soft flick; the player parked)

- The soft flick (a finger moving through a ringing string, a soft fingertip) replays a string
  from 14 up when there is no time to damp; the bass is damped (the landing's tolerance scales
  with the swing). Reports: `reports/strings/harp/flick/README.md`, the damp README.
- The player's detail work is parked by the user to build other instruments first:
  [HARP_PLAYER_PLAN.md](HARP_PLAYER_PLAN.md) (where it stands, the decisions, P1-P5, the open
  items, a paste-ready prompt).

## Status (2026-12-06, evening: placing late and gently; the G5 handovers)

The user heard the first placing as "very sudden ... like midi" and asked for the G5s to be played
and for more accurate technique (reports/strings/harp/damp/README.md, "Second pass").

- **Measured:** the skin's whole loss stopped the gut strings 10-20x faster than RWC's real damps
  (−3 to −20 dB in 2-12 ms against 66-178 ms).
- **Built:**
  - the placed finger's loss is 0.05 of the string's 2 Z0, fading in over 100 ms
    (`Pad.place_z_frac`, fitted to RWC's fall: 4 of 6 registers inside the IQR). It goes on
    through the pull and lets go at the turn;
  - `finger.settle_time`: the player places until the swing under the finger is below 5 µm (the
    clean landing), as late as the gap allows, firmer only when short of time (`place_firm`);
  - the quick pull (`finger.QUICK`, `quick_gesture`): a 54 ms contact, Chadefaux's shortest;
  - the handover for repeats too fast for one finger. Both G5s are played; nothing is merged.
- **The plan:** the old notes ring a median of 71 % of the gap (40 % before).
- **Open:** HP6 hand damping; the top register's fall 2-3x fast; the handover's brief octave
  harmonic (physical, by ear); the provisional rules.

## Status (2026-12-06, later: the first piece, K. 299; pedals as discs; placing)

Read `reports/strings/harp/damp/README.md`.
- **The first piece:** Mozart's K. 299, the harp's entry, bars 58-64
  (`scripts/strings/harp_mozart_k299.py`; Mutopia's public-domain edition, its MIDI).
- **Pedals (part of HP5):** `coupled.Tuning.with_pedals` sets static discs. A disc shortens the
  string to 2^(−n/12) at its flat tuning's tension. Changing pedals mid-piece isn't built.
- **A string played again inside its loud window:** the window now ends before the next gesture
  starts.
- **The clicks the user heard:** the finger landing on a string still ringing. The one-sided pad
  bounced off the swing (up to +26 dB re the note's attack above 4 kHz).
- **Placing (built):** `finger.Gesture.place_s`, the score's choice. The finger rests on the
  string first, and the skin's loss stops it.
  - It is solved exactly on the string's modes and pins the treble.
  - It matches RWC's real damps, measured in `reference.json` (G4 at the spread's edge).
  - The score places every replayed string. Fast repeats use a 60 ms pull at the grip that keeps
    the dynamic.
  - In bars 58-59 the level between the notes fell from +10 to −3 dB re the loudest attack.
- **Contact-only placing failed** (probes, recorded in the README): the bounces go, but a pinned
  segment rings.
- Next: the user's ear on the passage. Then HP6's hand damping, and tone3's calls.

## Status (2026-12-06, tone3: the 1-2 mm end from string 28 down; the harmonic differences)

Read `reports/strings/harp/tone3/README.md` (its "Your calls" and `listen/`).
- **Built (the user's call 7):** the fingertip end p 1 / mf 1.5 / f 2 mm from string 28 down
  (`finger.TIP_LOW_*`). The 141 notes were re-rendered and re-measured.
  - At f it brings the low middle's partials 6-11 toward the references.
  - At p the wound strings come out brighter than at f (partials 8-12 +9 to +13 dB). A 2 mm
    end at p takes 3-9 dB off that (set 1, call 1).
  - String 30 is just past Chadefaux's kinetic share (p 0.379 against < 0.375; a strict xfail).
- **Found:**
  - each register's fixed plucking position nulls the same partial on every note (the top's
    3rd, the upper-middle's 2nd, the low middle's 4th / 8th, the wound strings' 7th). A
    per-pluck scatter fills the nulls (call 2).
  - the decays have too little slope across frequency: gut below 500 Hz loses too fast (call
    4's air law), and everything above ~1 kHz rings 1.4-2.5x too long. The levers by band:
    the wound strings' eta_E (tone2 call 2), and the body's high-frequency loss in the treble
    (step D's refit, now with a second target).
- Next: the user's calls, then step D (`docs/strings/HARP_TONE3_HANDOFF.md`).

## Status (2026-12-05, later: the late click fixed, the snap found)

The user heard a click ~1.5 s into the low notes and missed a "snap" at the attack. Read
`reports/strings/harp/tone2/README.md`, "After listening", sets 5-6, call 7.
- **The click (fixed, the default):** the loud window's end. Three faults made a step there:
  - the coupled basis' left shapes were 0.2 % off R's inverse (normalised, and refined twice);
  - the longitudinal modes restarted at rest in every piece (each piece now starts from the
    string's past slopes);
  - the other strings' sympathy restarted from zero (the window now drives them, and the
    string comes back on its own modes).

  The click is 25-57 dB smaller depending on the note (-55 -> -99 dB re the whole band on A#2
  f). New tests catch each fault.
- **The snap (call 7):** the release's last ~5 N drop, which the 3-5 mm fingertip end spreads
  over ~1 ms. A smaller end brings it back but brightens the sustain: on A#2 both move toward
  TU, on B4 / A#3 they go past it. The first ~6 ms build-up (the body's low end ringing up) is
  not explained yet.

## Status (2026-12-05, tone2: the four picks built; the f pluck and the late decay probed)

Read `reports/strings/harp/tone2/README.md` (its "Your calls" and `listen/`). Built as the
default (807f6b7): the axial force continuous through the release, the gut at 6 GPa, the end
growing with the press (p 3 / mf 4 / f 5 mm), the low middle at 0.25.
- **A bug fixed on the way:** the release's sample rule. A release on a half sample counted
  the end force twice (a full-size one-sample click, about a quarter of the notes).
- **Re-measured:** the wound onset share 6.2 -> 1.5 %, the gut's B ~1, the glide x2 in the
  upper-middle / middle, the low middle's partial 2 up 13-16 dB, A#2 inside the references.
  Costs: A#3 f brighter, A0 +2 Hz, p louder in the upper-middle.
- **Step B:** the upper-middle's glide is right at 10 N. Below A#3 no grip inside 15 N closes
  it (open).
- **Step C:** a polarization pin can't slow the late decay. Le Carrou's 0.15 /s on string 31
  is the string's own loss, which the classical air law gives (0.144). The model's W&LA x
  (d + 0.2) law gives 0.667, standing in for the body's share. The air law is the lever: an
  option, with the body's refit (step D).
- Next: `docs/strings/HARP_TONE3_HANDOFF.md`, after the user's calls.

## Status (2026-12-05, the tone pass's picks decided; the adoption's handoff)

The user: "it's getting closer. let's do your recommended next steps, and yes we should definitely
fix the wound string click, it's very obvious." Decided, not yet built:
- the axial force continuous through the release;
- the gut's E at 6 GPa;
- the fingertip end growing with the press (p 3 / mf 4 / f 5 mm from string 14);
- the low middle (strings 28-33) plucked at 0.25.

Next: `docs/strings/HARP_TONE_ADOPT_HANDOFF.md` (paste-ready prompt). Build the four, re-measure,
then the f pluck by register and the polarization pin.

## Status (2026-12-05, the tone re-measured; the levers probed, awaiting the ear)

Read `reports/strings/harp/tone/README.md` (its "Your calls" and `listen/`). Nothing in the model
changed: the candidates are in-memory variants (`scripts/strings/harp_tone_probe.py`).
- Step 0 re-rendered and re-measured the adopted model (`tone/step0.json`). The upper-middle and
  middle's "nasal" excess is gone. Remaining: the low middle is too pure (partial 2 16-20 dB
  under 1, against 2-11 dB over), the f glide 1-4 c against 5-14, B 1.5-2.9x on the gut, the
  wound strings' onset click, and fast late decays.
- Found: the wound strings' brightness is an artefact. The axial force stepped in at the
  release and rang the longitudinal modes (E1: 72 % in 0.8-3 kHz at the onset). Made
  continuous: 7.7 % (refs ≤ 0.35), the gut notes unchanged.
- Sourced: the gut's E = 6 GPa (Woodhouse & Lynch-Aird 2019 p. 520, the paper the config's eta_E
  comes from). It agrees with the references' inharmonicity.
- Next, the user's calls: the axial fix, the gut's E, the fingertip end at p / mf, the low
  middle's position (0.25, the references' combs), then the f pluck by register, the
  polarization pin, the body.

## Status (2026-12-05, the pluck at 0.47 with a 5 mm fingertip end adopted; the tone's handoff)

The user, on the tone set: "0.47 and 5 mm sounds the best, let's go with this", and "it's getting
closer but not quite there". It is the default (`finger.POSITION_POINTS`, `finger.TIP_POINTS`):
the pluck at 0.47 of L from string 9 to 27 (0.33 at the top, 0.43 on the wound strings); the
fingertip's end 1 mm through string 10, 5 mm from string 14 down.
- Known conflict: string 30's p / mf releases leave Chadefaux's measurements (three finger
  tests xfail, strict, with the numbers); f stays inside.
- The reference renders of the model (`cache/harp/reference/model/`) were deleted as stale.
- Next: `docs/strings/HARP_TONE_HANDOFF.md` (paste-ready prompt): re-measure, then the
  remaining tone differences, in order.

## Status (2026-12-05, the loud window is the default; the tone measured)

The user heard the loud window as better: it is the default (5a83e8c). Their next report: ours
sounds "plucked near the end of the string, twangy" against the real "plucked in the middle,
round". It is measured in `reports/strings/harp/timbre/README.md`:
- no even-partial dip: the references pluck at 0.40-0.48, the model at 0.33-0.385;
- at f, a roll-off 4-6 dB/oct too slow from the upper-middle down.

Candidates (position 0.47, a fingertip end of 3 / 5 mm) and a listening set await the user's
ear.

## Status (2026-12-05, the loud window built: an option, awaiting the ear)

`tutti/strings/harp/loud.py` (a8427d7): after the release, the air's quadratic drag and the
tension's rise on the string, then back into the coupled harp; `perform(loud=Loud())`, off by
default (bit-identical renders). On all 47 strings it brings the f decays onto the references,
leaves p nearly alone (the upper-middle 2-4 dB fast), and glides right in the treble, 3-8x short
below. Read `reports/strings/harp/loud/README.md` and its `listen/`. The user's calls: the window
as default; the gut's stiffness (the references' inharmonicity says ~2x the config's E); an f
pluck that grows from the upper-middle down.

## Status (2026-12-05, the reference audio analysed)

Read `reports/strings/harp/reference/README.md` (its "Your calls" and `listen/`). Nothing in the
model changed. The handoff was `docs/strings/HARP_REFERENCE_ANALYSIS_HANDOFF.md`.

**Built:** the analyser `tutti/strings/harp/analysis.py`, checked on synthetic notes, dry and
through rooms (`tests/strings/test_harp_analysis.py`). Also: the atlas of every reference and
model note (`atlas/`), the room's assessment, the authority table and two probes (the air's
quadratic drag, the tension-modulation glide). TU Berlin's whole anechoic harp is downloaded
(main checkout, `cache/sources/harp/references/tu_berlin_2017/v2_audio/`).

**Found:**
- Loud notes decay 2-3x faster than the model's in their first half second; soft ones match.
  In a probe, the air's quadratic drag at large amplitude (C_D 1.2-2, unfitted) reproduces it.
- Real f notes glide +4-15 c; the model has no glide.
- From the upper-middle down, the onset is 10-15 dB too bright on partials 4-8. The middle's
  references pluck at beta 0.41-0.48 (the model: 0.385). No body free value reaches the balance.
- The rooms don't explain the differences: RWC's room agrees with TU's anechoic recording of
  the same make.

**Next, the user's calls:** build the nonlinear loud window (the drag, then the glide), the
middle's plucking position, the release refit for the upper-middle / middle.

## Status (2026-12-05, the shell: built, no help; "richer" re-measured)

The user chose HP2's option C (the shell) for "richer". Read `reports/strings/harp/shell/README.md`
(its "Your calls" and `listen/anechoic_25_A3.wav`).

**Built:**
- `tutti/strings/harp/shell.py`, a facet shell (CST + Morley), checked against closed forms;
- the harp's shell in the body, `body.Options(shell=True)`: joined to the board's edge, on the
  air, radiating through the BEM's back panels;
- off by default, and every render is bit-for-bit as before.

**Found:**
- The 6 mm beech shell barely moves at T1 / A0, so it doesn't supply T1's missing mass. It
  yields 0.5 % of the air's compliance, not HP2's fitted 25 %. It changes the middle strings'
  partials ~1 dB.
- Against TU Berlin's anechoic harp (the fair reference), the model's A3 is *brighter*. "Too
  pure" holds only for E3 / string 30, on T1 / A0 (measured on this Camac; the references are
  other harps, in rooms).
- The middle register's fault is where the body's peaks fall (150-175 Hz and 440-500 Hz), not
  too little content.

**Next, the user's calls (the shell README):**
1. keep the shell as an option (my pick) or remove it;
2. judge "richer" against the anechoic reference and the register's average (my pick), or bring
   the room in (a port, the user's call);
3. then HP2's option B / E if the peaks are heard as the fault;
4. the gut's air law, still open.

## Status (2026-12-05, the release pass: darker treble; "richer" is the body's)

Built from `docs/strings/HARP_DARKER_RICHER_HANDOFF.md` (leads A-D), rendered, not merged. Read
`reports/strings/harp/release/README.md` first (its "Your calls" and listening guide).

**Built:**
- **The fingertip's rounded end** (`finger.Pad.tip_radius_m`, 1 mm):
  - the string goes round it as it leaves (a radial contact in the surface's frame), so the force
    fades over ~0.1-0.3 ms instead of stepping;
  - a fade against the treble's period, still the "sudden" release Chadefaux filmed on string 30;
  - p / mf / f grips refitted to 3 / 4.5 / 10 N (`design: optimized`, one fit with R: 112 notes
    through the box against VCSL / RWC's B6 / B5 / E5 brightness per dynamic and RWC's level steps,
    string 30 held inside Chadefaux).
- **Lead A:** no per-string grip source exists (Chadefaux measured string 30 only), and none is
  needed: one gesture gives RWC's level profile across the treble.
- **Leads C and D measured, no change:**
  - E3's purity is the body's transfer (the string's force is the ideal pluck's);
  - the middle decays are the gut's air law plus the body at T1 / A0 (strings 27-30 lose ~45 % of
    partial 1's decay to it).
- `scripts/strings/harp_release_grid.py`, `harp_release_fit.py`, `harp_release_split.py`,
  `harp_release_listen.py`; `tests/strings/test_harp_finger.py` (13 tests).

**Holds:** B5 and E5's brightness at p / mf / f against VCSL / RWC (B5 centroid 1100 -> 1460 Hz,
RWC 992 -> 1321); p darker than f; string 30 inside Chadefaux (its kinetic share at p 0.374
against his "~37 %").

**Doesn't hold:**
- **The body under strings 24-31**, which is the missing richness:
  - partial 1 is 20-30 dB too strong against partials 2-8 on E3 / string 30;
  - B3's partial 2 is too strong;
  - partial 1's decay is halved on 27-30.
- The gut's air loss is short (E3 alone 8.8 s against 11-15 s).
- B6's first 30 ms at mf (its centroid matches).
- The depth pass's E1, wound-string decays, polarization split, glide.

**Next, the user's calls (the release README):**
1. the body (HP2's options B-E with the strings' numbers; my pick: the shell);
2. the gut's air law, after the body;
3. the depth pass's calls 1 / 3 / 4.

## Status (2026-12-05, the string and finger depth pass)

The depth pass is built and rendered (not merged), waiting for the user's ears and four decisions; read
`reports/strings/harp/depth/README.md` first. The user's decisions were finger option C, the air
loss x 2(d + 0.2) and gut at 1320 kg/m3 (`docs/strings/HARP_STRING_DEPTH_BUILD_HANDOFF.md`).

**Built:**
- The air loss as W&LA printed it, x 2(d + 0.2); gut at 1320.
- The wound strings' cores fitted to the measured inharmonicity (x 0.836), and their
  longitudinal loss (`eta_long` 0.01) fitted to the real recordings' ceiling: the bass's
  "second note" is gone.
- `finger.py`: the fingertip on the string (Chadefaux's pulp, Wiertlewski & Hayward's skin,
  stick / slip), in `perform` as `FingerAt`. ~0.8 s a pluck.
- `tests/strings/test_harp_finger.py` (11 tests).
- The scripts `harp_attacks.py`, `harp_depth_measure.py`, `harp_eta_long_scan.py`,
  `harp_finger_screen.py` and `harp_depth_listen.py`.

**Holds:**
- Chadefaux on string 30: D, V, the slip, the kinetic share, the polarization, a sudden
  release.
- A repeated note's landing finger takes up 93-96 % of the ring.
- Le Carrou's string 31 decay: 0.67 /s against 0.68 measured.
- B5 / B6 decays inside the real ranges.
- The bass inharmonicity.
- The attack's share above 2 kHz from B1 to B3.

**Doesn't hold:**
- **The treble at p / mf is too bright, and its brightness doesn't move with the dynamic.**
  The release is a step, as in Chadefaux's model. RWC F's glide confirms the excess
  independently: B5 implies 54 cents against 3.
- **E1 is too bright, and that's the body under strings 41-45, not the string.**
- **Le Carrou's wound-string sympathetic decays are ~1.7x too fast:** the decided air law on
  wound strings.
- **The polarization split:** 0.05-0.12 Hz from the body, against 0.17-0.29 measured.
- **No glide.**
- B3's decay is short (7 s against 9.6-12.2: the gut's scatter).
- **From step 4's render (`listen/`, 2026-12-05):**
  - B5 / B6's steady tone is brighter than HP4's, which matched the real centroid (B5: 2561 Hz
    against 1059 before and ~1000-1050 real). The decays are now the real ones.
  - The middle gut strings decay 1.5-2x faster than the recordings (E3, B3, A3), while string 31
    matches Le Carrou. The cause is not separated.
  - E3 is too pure: partials 2-8 are 10-30 dB under real.
  - E1's partial 1 rings 79 s, against 16-40 s real.
  - The model's f against p is 13-14 dB on every string; RWC gives 5-16 dB.

**The user's listening (2026-12-05):** "sounding better but still too bright; the real harp is
darker, with much richer harmonic content". They could also hear the finger touch the string
before the note.
- Fixed: the finger is now placed, not struck (d826a7d; `listen/landing.wav`).
- Next: `docs/strings/HARP_DARKER_RICHER_HANDOFF.md`:
  - A + B: the treble leaves at 5.5-12.9 m/s against Chadefaux's 0.2-5, with the same grip on
    every string; and the release is a step (call 2 (b), now going ahead);
  - C: E3 too pure;
  - D: the middle decays.

**Still open:** the user's four calls in the README (2 going ahead as above):
1. the wound strings' air law;
2. the treble release: a pad edge, fitted to the brightness and the glide;
3. the polarization split's pin;
4. the glide.

Then HP2's body options (the bass's brightness, the mid/high loss), then HP4's listening again.

## Status (2026-12-05, HP4 built: the radiation)

HP4's radiation is built (not merged), waiting for the user's ears; read
`reports/strings/harp/hp4/README.md` first. The user chose B, then C (2026-12-04).

**Built:**
- The board radiates as 700 patches (`body.board_patches`, `BodyModes.rad_volume`), plus the 5
  holes and HP2's 14 statistical strips.
- B, free field (`radiation(kind="free")`).
- C, the box as a rigid scatterer (the default):
  - a 3-D BEM (`tutti/acoustics/bem3d.py`, checked against the rigid sphere: 0.2-1.1 % to
    ka 4.5);
  - a 2104-panel half-ellipse box, solved by reciprocity at 20 Hz-2.5 kHz and cached per
    microphone;
  - the half-space limit above 2.5 kHz.
- The listening microphone: 2.1 m in front, 1.4 m up, anechoic (the user's choice).
- `coupled.sound()` renders through the box.
- Le Carrou 2010 Fig. 2 digitized.
- `tests/strings/test_harp_radiation.py` (6 tests, ~75 s).
- `scripts/strings/harp_radiation_check.py` (~17 min cold, the BEM; cached after).
- `scripts/strings/harp_radiation_listen.py`.

**Holds:**
- Omnidirectional below 220 Hz (Le Carrou Fig. 3: 0.9-1.6 dB round the ring).
- Le Carrou's front + back at 460 / 486 / 644 Hz.
- TU Berlin's directivity at 100-200, 400 and 800 Hz (correlation 0.6-0.78).
- The holes radiate the low band and the board the upper band.

**Doesn't hold (the body's, not the radiation's):**
- Fig. 2's level is 10-17 dB high per band, and 23 dB at T1 / A0. HP2's monopoles had the same
  gap.
- Front/back is wrong at 250, 384 and 688 Hz, and too front-heavy above 700 Hz.
- The 250-375 Hz source is one hole too high.
- At 2-4 kHz the real harp radiates behind too: the shell (Bell, cited in LC10).
- So the holes are too strong against the board, and the shell is missing. Those are HP2's
  options B-E.
- More work on the radiation has diminishing returns.

**The listening (2026-12-05):** the user heard it as "pretty synthetic": an instant pluck, a very
pure tone, the high strings like bells. Measured on the renders (README "What the user heard"):
- **The pluck:** HP1's smooth 3 ms force fade strips the treble. B6 loses 23 dB of energy and
  partials 2-8 are 6-21 dB weaker.
- **The decays:** 2-4x too long from B3 up, so the done-when fails.
  - Woodhouse's (d + 0.2 mm) air correction is missing.
  - The body takes almost nothing in the treble.
- **The dynamics:** p to f is 4 dB at the string.
- **The bass:** the wound strings' longitudinal mode rings as a second note (`eta_e` is a guess).
- **E1 / E3 / E5** were rendered on the G strings (41 / 27 / 13); fixed in the script, not
  re-rendered.

**HP4 is not done.**

**Next:** a string and finger depth pass, started from
`docs/strings/HARP_STRING_DEPTH_HANDOFF.md`:
- the finger simulated;
- the losses completed;
- the measured harp-string materials;
- the polarization split.

Then HP2's options for the body's mid/high loss, then HP4's listening again.

## Status (2026-12-04, HP3 built)

HP3 is built (not merged); read `reports/strings/harp/hp3/README.md` first.

**Built:**
- `tutti/strings/harp/coupled.py`: the 47 strings joined to the body as **coupled modes**.
  - It includes both polarizations; the sideways one turns the board through the eyelet's lever.
  - Stops are switches between mode sets with the state carried over (a hand's loss).
  - The axial force (phantom partials): Woodhouse 2023, his clamped end, made consistent.
  - The whole harp builds in ~1 s; a 4 s note renders in ~15 s.
  - Checked against the exact constrained Lagrangian: under 0.001 Hz, about 1.5 % in decay.
- The body now carries the strings' axial springs (Woodhouse 2023 Eq. 11). Its edge spring was
  refitted from 1358 to 591 N/rad, and HP2's checks and listening set were re-run.
- `scripts/strings/harp_lecarrou_2009.py` replays Le Carrou 2009 Table II.
- `tests/strings/test_harp_coupled.py`: 12 tests + 1 documented xfail, ~30 s.
- `scripts/strings/harp_coupled_listen.py`: the listening set.

**Holds:**
- Le Carrou's stopping experiment: which components remain in configurations 3-8 (6/6).
- The sympathetic modes' decays (31-38: 0.22-0.25 against 0.21-0.26; 31-42 within 1.6x).
- The order of strength in configuration 1.
- Phantom partials: at the sums of adjacent pairs (2+3, 3+4, 4+5 by partials 5, 7, 9) and
  quadratic in the pluck.
- The phantoms in the bass against a real harp (VCSL's B1, string 38):
  - the model puts them where the real harp has them;
  - they are no stronger than the real harp's (3-13 dB below the partials at forte);
  - in the wound strings the axial force rivals the transverse force, which is the textbook
    tension modulation (EA / T is 250-700).

**Doesn't hold:**
- String 31's in-plane decay is 0.21 /s against 0.68 measured: HP2's mid-band body.
- Its sideways component is invisible at Le Carrou's point A: on the centre line, where the
  board's antisymmetric modes don't move.
- Its 0.29 Hz polarization split is not modelled.
- The wound strings' inharmonicity is 1.7 times the real B1's (B 9.8e-5 against 5.6e-5): their
  bending stiffness counts the steel core as solid. That is HP1's to fix.

**Found:** at exact equal temperament, octave partials sit within the coupling. For example,
string 30 and string 37's second partial are 0.017 Hz apart, so they share a slow mode
(0.08 /s). Le Carrou's measured harp was ~5 cents off on strings 38 and 42.
- **The user chose a tuning scatter:** `coupled.HARP_TUNING`, 3 cents per string, seeded,
  provisional.
- String 30's fundamental now keeps 0.98 of its mode (0.75 at exact tuning).

**Decisions:**
- the engine (the user's);
- the axial springs, refitted (the user's);
- the clamped axial force, made consistent: the quasi-static part is the uniform stretch;
- the hand's loss is 30 /s (provisional);
- the stop comes at 2 s (Le Carrou: "a few seconds");
- the replay uses the measured tunings of strings 31, 38 and 42, cited to Table II.

**Next:** HP4, the radiation. The user heard HP3 ("everything sounds good so far"). Start from
`docs/strings/HARP_HP4_HANDOFF.md`, which has the paste-ready prompt.

## Status (2026-12-04, end of the second session: HP2)

HP2 is built (not merged), waiting for the user's ears and a choice among the options in
`reports/strings/harp/hp2/README.md` (read it first):
- `tutti/strings/harp/body.py`: the soundboard (a Rayleigh-Ritz tapered orthotropic plate with
  the rib and bars), the box's air (a 1-D horn, 70 cells, five holes), the whole-body modes 1, 2,
  3, 5 as measured, per-mode damping, statistical modes 2.5-12 kHz per unit. It solves in 0.24 s.
  It also has the string on the body (`body_sigma`, `pluck_on_body`; HP3 joins them both ways),
  the knock, and a provisional sound (monopoles at 1 m; HP4 is the radiation).
- The config's `body` block (`scripts/strings/harp_build_config.py`), every value sourced. The fitted
  ones are `design: optimized`, fitted by `scripts/strings/harp_body_fit.py`. Two figures are
  digitized in `data/datasheets/`: Le Carrou 2007 Fig. 3 (point 23's mobility) and Bell Fig. 7.22.
- `tests/strings/test_harp_body.py` (13 tests + 2 documented xfails, 8 s);
  `scripts/strings/harp_body_listen.py` (~3 min).
- Holds:
  - T1 / A0 within 2.6 %, A0's damping within 1.9x;
  - Fig. 3 within 5.0 dB rms to 181 Hz;
  - the holes' phases as Le Carrou measured;
  - Table II's A0 shifts.
- Doesn't hold:
  - Table II's T1 shifts (T1's mass is about half the real one: the shell is missing);
  - Fig. 3 above 181 Hz;
  - Bell 7.22's slope (a spring's +20 dB / decade; probably not a target for this board).
- The sound is too dark (knock 2-5 kHz -12 to -19 dB vs the Commons knock) and string 30's upper
  partials decay 3-10x too slowly: the board's mid-band mobility is too low (and the radiation is
  provisional).
- Decisions:
  - the soundbox is **1.33 m** (JASA's 1180 mm is a vertical height);
  - the long edges are pinned with a rotational spring (fitted);
  - mode 5 is whole-body;
  - the box's compliance is x1.25 (the shell yields; from a grid scan).

**The user's decision (2026-12-04): option A.** HP2 is accepted as is; the colour is judged once
the harp starts sounding like one (after HP4's radiation). B-E stay open for then.

Next: HP3, the coupling.

## Status (2026-12-04, end of the first session)

Built, on the worktree branch `pedal-harp` (not merged to main):
- `tutti/strings/harp/strings.py`: the Atlantide's strings from the config, their modes (stiff
  string, pinned ends), Woodhouse & Lynch-Aird's losses (air + bending; **no body yet**), and
  `pluck()`: the harpist's pluck as a force held at a position, a finger moving at a speed, then
  falling away over the slip time, exact in the modal domain. Output: the force on the board's end.
- `config/strings/harp/atlantide.json` (47 strings, a `source` on every value), built by
  `scripts/strings/harp_build_config.py` from the Le Carrou and Bell tables in
  `cache/sources/harp/`. Total tension 11.2 kN. The wound strings (34-45) are **provisional**: their
  mass per length is scaled from the Salvi's measured tension, their damping is a guess.
- `data/datasheets/bell_1988_fig2_10.csv`: Bell's measured tensions, digitized (+-15 N; the sum is
  4.6 % over his 9350 N, so a shape, not a number). HP0's Fig. 2.10 leftover is done; **Fig. 2.9
  (eyelet positions) is not** and nothing needs it yet.
- `tests/strings/test_harp_string.py` (9 tests, 6 s): modal against the FD string, pitch, tensions
  against the sources, the loss law, linearity, and the release against Chadefaux's ranges.
- `scripts/strings/harp_string_listen.py` and `reports/strings/harp/hp1/README.md`: the first
  listening set, with its findings (read that README before the next step).

What HP1's checks found (details in the report):
- modal = FD to 0.2-1 % on strings 45 and 30 over 0.5 s, 6 % on string 16: the FD's dispersion,
  not round-off as hoped.
- the pluck reproduces Chadefaux's release (4 mm at 5 N, 18 % kinetic at 2 m/s) **except his 15 N
  with 8 mm**: the string's static stiffness makes 15 N a 12.7 mm pull. Render <= ~10 N.
- the model's decays are 3-10x VCSL's and its spectrum darker: the body, as expected.
- the user listened (2026-12-04): the sounds move the way they should with force, slip and
  position; too far from a real harp to judge more, so on to the body. HP1 is accepted.

Decisions taken while building (the user may overrule):
- **Names**: the Rhodes' `harp` no longer lives in this repo, so the package is
  `tutti/strings/harp/` (not `pedal_harp`), the config `config/strings/harp/`, scripts
  `scripts/strings/harp_*.py`, tests `tests/strings/test_harp_*.py`, reports `reports/strings/harp/`.
  The config is JSON, as the other frozen instruments are (the plan said yaml).
- **Octave numbers**: Le Carrou's and Chadefaux's "Db2" (string 30, 138.6 Hz) and "Db4" (string
  16) use the French octave (C4 = do3). In scientific pitch they are C#3 and C#5. VCSL's names are
  scientific.
- **Discrepancies** (HP0): string 7 stays gut (the thesis table, the measured harp; Camac's 2022
  chart says nylon); the soundbox length 1180 vs 1330 mm was **left open** in the config and was
  settled at HP2 from the board's attachment span (1.263 m): 1.33 m, see above.
- **Loudness**: the harp listening files are at -28 LUFS, not -20: a plucked note's crest factor
  clips VCSL's C5 forte at -20 (all files in a set at the same level, the rule's point).

Next (then): HP2, the body (the biggest piece: the soundboard FE from its construction, condensed
to the 47 attachment points). Done in the second session, above.

**The user's decisions (2026-12-04):**
1. **The harp is the Camac Atlantide Prestige**, its gaps filled from the Salvi "Orchestra"
   (the recommendation below). A lever harp (the Musicmakers Voyageur) comes later.
2. **No paywalled papers.** The two $40 JASA papers with the soundboard's admittance maps
   (Waltham & Kotlicki 2008, Daltrop 2010) are skipped. The body is built from its construction
   and the measured low modes, then **tuned by ear**.
3. **By ear, with sweeps.** Claude renders listening files (single notes, ladders of one value,
   short phrases) beside real harps, and the user picks by ear. The way the woodwinds were
   finally tuned (WOODWIND_PLAN.md "Listening tools").

The method is the woodwinds' and violin's: **replicate, then relax** (BOWED_STRINGS_PLAN.md "The
approach"). First a replica of the Camac with every value sourced, then the free physical values
moved by ear. Relaxing moves values, never adds filters or EQ.

## Start here (the first session)

1. Read this file, then `cache/sources/harp/physics/README.md` sections 1-3 (body, strings,
   pluck) and `cache/sources/harp/instruments/README.md` "Summary" and "Next steps".
2. Check the defaults still stand: the package lives here (`tutti/strings/harp/`, importing only
   `tutti.core`, so it can move to the orchestra repo with the woodwinds); offline Python; renders at
   48 kHz. These are suggestions the user hasn't overruled; ask if unsure.
3. HP0's leftovers (an hour): digitize Bell's tension plot (Fig. 2.10) and eyelet positions (Fig.
   2.9), and build `config/pedal_harp/atlantide.yaml` from the Camac CSV with a `source` on every
   value.
4. HP1: one string, then its first listening set. From there, one milestone at a time.

## Naming

(Written in VST Experiments, where "harp" was the Rhodes' tine harp and the names were `pedal_harp`
everywhere. That repo's circuits did not come here, so in Tutti it is plain `harp`: see "Status".)
The paths below that still say `varimu/pedal_harp/`, `scripts/pedal_harp_*.py` etc. mean
`tutti/strings/harp/`, `scripts/strings/harp_*.py`.

## Where things are

The sources and recordings are git-ignored and live **on this machine only**. Each README
lists its URLs to fetch them again. Disk cleanup keeps `cache/sources/` (docs/DISK_USAGE.md).

| Folder | Holds |
|---|---|
| `cache/sources/harp/physics/` (197 MB) | 31 open documents with a README of the numbers read (page, table, figure): Le Carrou's thesis and papers (body modes, sympathetic strings, radiation), Chadefaux's thesis and papers (plucking), Bell's 1987 St Andrews thesis (the Salvi), Woodhouse 2019 / 2022 (string materials, damping, the nonlinear pluck), Fabre 2023-24 (modal Udwadia-Kalaba coupling), Lynch-Aird (strings), Waltham, Gunji (soundboard wood), Camac's manual |
| `cache/sources/harp/instruments/` (289 MB) | string charts as CSVs with provenance (the Camac's 47 strings, the Salvi's, Camac's gauges, the Voyageur's), body dimensions, the pedal mechanism, patents; `raw/` the downloads (Baldwin's 251 MB thesis is the one to delete if space is tight) |
| `cache/sources/harp/references/` (63 MB) | the recordings' catalogue (~30 sets) and TU Berlin's documentation, directivities and two probe notes |
| `real instrument samples/VCSL concert harp/`, `RWC harp/`, `Commons harp techniques/`, `VCSL folk harp/` | the recordings in hand ("Tone references") |

The Camac's string table was transcribed twice, by two sessions
(`physics/lecarrou_2006_camac_atlantide_strings.csv`,
`instruments/camac_atlantide_prestige_strings_lecarrou2006.csv`). Diffed 2026-12-04: every number of
all 47 strings agrees. They differ only in language (boyau / acier against gut / steel).

## The harp: the Camac Atlantide Prestige

- **Why this harp:** 47 strings, Cb1 to Gb7 in flat tuning (31-2960 Hz), 1.86-1.88 m tall.
  - It is the only concert harp with a complete per-string table: frequency, vibrating length,
    diameter, angle to the soundboard, attachment point and material (Le Carrou 2006, Annexe
    A). Nylon 00-6, gut 7-33, wound steel 34-45.
  - The Le Mans / Paris group measured this same instrument for a decade: its body modes (Le
    Carrou 2007), its sympathetic string modes (2009), its radiation (2010), and harpists'
    plucks on it (Chadefaux 2012, 2013).
- **Its gaps, filled from the Salvi "Orchestra"** (Bell 1987):
  - the wound strings' core and wrap;
  - measured tensions (a plot; 9350 N in all);
  - the soundboard: 131 cm long, 41 -> 10 cm wide, 10 -> 3 mm thick, a 1 mm veneer;
  - the bars;
  - the soundbox's modes up to 970 Hz.

  Each such value is tagged `provisional: Salvi construction applied to the Camac`.
- **Discrepancies to settle when building** (the instruments README): soundbox length 1180 vs
  1330 mm, string 7 gut or nylon, two hole tables. Take the thesis where it is the more detailed
  source, and record the choice.

## What is known, in one place

Headline numbers; the READMEs have the rest, with page references.

- **Strings.**
  - Tuning:
    - Flat tuning (all pedals up) is the open strings, C-flat major.
    - Strings are numbered 00 at the top to 45 at the bottom.
    - A4 = 440 Hz equal temperament, inferred from the values.
  - Gut: E 6.0 GPa, E'' 0.24 GPa, 1320 kg/m^3 (Woodhouse & Lynch-Aird 2019). Bell's gut
    densities and moduli per gauge are in his Table A2.1-2.
  - Nylon: E = 4.5 + 39 sigma GPa, 1070 kg/m^3 (Woodhouse & Lynch-Aird 2019).
  - Damping: air + viscoelastic bending + the body's share (Woodhouse 2019).
  - Tensions on the Salvi run ~55-90 N (nylon) to ~420-460 N (wires).
  - Not measured anywhere: inharmonicity and the wound strings' damping. Compute them from E, d,
    T and L (for a wire, the core's EI with the whole string's mass: an assumption to state).
- **The body** (the Camac).
  - Six low modes, Hz / damping:
    - 54.8 / 5.5 %;
    - 80.9 / 4.8 %;
    - 123.4 / 2.5 %;
    - 152.2 / 2.3 % (T1);
    - 161.9 / 0.9 % (a pitch mode the strings don't drive);
    - 168.5 / 1.4 % (A0, the holes' air: **above** T1, unlike the guitar and violin).
  - A fitted 2-DOF M / B / K for T1 / A0.
  - Air 0.029 m^3; five holes with their axes.
  - The soundboard as a 1 m clamped-clamped beam: E 5.9 GPa (fitted), 553 kg/m^3, A 38.3 cm^2,
    J 38.9 cm^4.
  - Higher up, only the Salvi:
    - its soundbox's modes, 186-970 Hz, Q 14-44;
    - its admittance at each string's own fundamental (Bell Fig. 7.22). The shape is usable; the
      absolute level is 5-100x Le Carrou's and unverified.
- **Sympathy and polarizations** (string 31, Cb3 123.5 Hz).
  - Its two polarizations are 0.2-0.4 Hz apart, their decay rates 2-4x apart.
  - The modes 31-38 and 31-42 (strings an octave and a twelfth below) carry more energy than
    string 31 itself once it is stopped.
  - Le Carrou's beam + 35 strings model reproduces them within 0.11 %.
  - Because the strings attach at an angle, their axial force drives the board. That gives
    phantom partials and a pitch glide even on nylon, best matched by a clamped end (Woodhouse
    2022).
- **The pluck** (10 harpists, string 30 Db2, gut middle register).
  - Sticking 56-431 ms, slipping 1.2-6.1 ms.
  - Force up to 15 N (~10 N typical; Fmax 1.3-8.2 N in musical context).
  - Released at up to 8 mm and 5 m/s (means 4 mm, 2 m/s), 15-37 % of the energy kinetic.
  - Polarization 7-44 deg.
  - Plucked at 1/3-2/5 of the length from the board; contact ~2 cm.
  - A Kelvin-Voigt pad, Coulomb slip mu 0.87-1.0.
  - **The units of Chadefaux 2013's Table I are inconsistent** (the violin's session found the
    same): fit the pad to the measured release, not to that table.
- **Radiation.** Omnidirectional below ~220 Hz; lobes 250-892 Hz; the equivalent source climbs
  the box with frequency (Le Carrou 2010). TU Berlin's per-note directivities (in hand) are a
  second check.
- **Pedals.**
  - Left foot D C B, right foot E F G A; three notches each.
  - Two discs per string (natural, sharp), each with two pins that rotate to grip the string near
    the neck.
  - A disc's grip adds tension as well as shortening the string, and regulation sets the grip
    until the note is in tune (Camac's manual). So the physics' 0.944 / 0.891 of the flat length
    is only a start.
  - No disc dimensions are public.
  - Camac's buzz list is the behaviour spec: a disc gripping too lightly, a string touching a
    neighbour's disc, a disc loose in its bearing.

**Unmeasured anywhere found** (so by ear):
- the soundboard's response along the rib above ~200 Hz;
- the in-plane admittance;
- modal masses per string;
- the wound strings' damping;
- every technique beyond the ordinary pluck;
- any bass-string pluck;
- the discs' physics.

## The model

One coupled system: 47 strings, each in two transverse polarizations plus its axial force,
attached at an angle to one soundboard and soundbox, plucked, stopped by discs, damped by
hands, radiating.

### Strings: modal, with a finite-difference reference

The violin's string (`tutti/strings/violin/fd.py`, Bilbao's stiff lossy FD string) would work, but it is
expensive here.
- **FD cost:** 47 strings at the stability bound are ~16,000 nodes a polarization at 96 kHz, the
  bass dominating (the sum of fs / 2 f0 over the strings). That is ~1.6e9 node updates per second
  of audio.
- **The engine instead: modal strings.** A harp string is linear except at its contacts:
  - ~7,000 modes a polarization below 20 kHz for all 47 (the sum of 20 kHz / f0);
  - each mode a two-state oscillator, exact for the linear part;
  - damped mode by mode by Woodhouse's law (the body's share comes from the coupling).
- **The FD string is the reference** that checks one modal string (same PDE, same losses), as
  `air.simulate` checks the Rust reeds.

Per string:
- both transverse polarizations: the one in the strings' plane drives the board normally
  through the angle, the sideways one hardly at all;
- the axial force from the transverse motion (Kirchhoff-Carrier, Woodhouse 2022's add-on: the
  phantom partials and the glide);
- a clamped end at the board (Woodhouse's finding);
- its own modes per disc state (flat, natural, sharp): 3 sets per string, computed once.

### The body: built from its construction

Without the admittance maps, the body is a **soundboard FE from the construction**:
- a tapered orthotropic plate with its rib and bars: the Salvi's dimensions, Gunji's spruce
  constants (along the grain E' 14.3 GPa, across 0.94 GPa; the board's grain runs across the
  harp);
- the box's air: a volume with five holes, plus Bell's conical-horn air modes;
- both condensed to a modal state space seen at the 47 attachment points (the violin's `body.py`
  pattern, with many drive points instead of one bridge);
- statistical modes above the FE's reach, drawn per unit (the violin's way).

The repo has FE precedents: the Rhodes' beams, the Clavinet's strings, the Wurlitzer's reeds.

**Calibrated, then tuned:**
- first to what is measured: Le Carrou 2007's six modes and their dampings, the T1 / A0 pair,
  Bell's soundbox modes (as Salvi data: a shape, not a target), and Bell Fig. 7.22's admittance
  shape along the strings;
- then by ear on the free values (board thickness and taper, the rib's stiffness, the
  materials' loss, the holes' area): the body is where most of the ear's work will go.

### Coupling: Udwadia-Kalaba on complex modes

**Built differently at HP3 (the user's choice, 2026-12-04): coupled modes, not Udwadia-Kalaba per
sample.** Measured: the per-sample engine costs 8-16 s per second of audio for the whole harp in
numpy (195 s at Fabre's 1.2 MHz), and its truncated free-end strings play ~20 %/N sharp (0.2 %
for string 31's ~100 modes, wider than the sympathetic modes' 0.2-0.4 Hz spacing). The harp's
weak coupling (body impedance ~1000 x the strings') is solved instead as clusters of near-coincident
string partials against the body's complex admittance (`tutti/strings/harp/coupled.py`), checked
against the exact constrained Lagrangian. Contacts switch mode sets with the state carried over.
What follows is the plan as written.

Fabre, Le Carrou & Chomette (JASA 2023, JSV 2024; `physics/fabre_2024_*.pdf`) join a
non-proportionally damped body's complex modes to strings by Udwadia-Kalaba constraints, on
Central African harps. That is exactly this structure:
- modal strings and the modal body, constrained at the 47 attachments each sample;
- the pluck and the discs as contact forces on string modes.

Sympathetic strings then come out of the physics, and Le Carrou 2009's string 31 is the test.

### The hands

- **The pluck:** the violin's `Pluck` (`tutti/strings/violin/engine.py`, already Chadefaux's model: a
  Kelvin-Voigt pad, a grip limit, a slipping phase) with the harp's numbers:
  - contact width 2 cm;
  - slip 1.2-6 ms;
  - force 1-15 N;
  - position 1/3-2/5 from the board;
  - polarization 7-44 deg.

  Fitted to Chadefaux's measured release (Dtr, Vtr, the kinetic share), then by ear.
- **Placing:** a harpist puts the finger on the string before plucking (the sticking phase lasts
  56-431 ms). A finger placed on a ringing string damps it, which is part of how repeated notes
  sound.
- **Damping** (étouffé, and stopping the bass at a chord change): the violin's damping touch,
  with a palm as a wide pad across several strings.
- **Harmonics:** a light touch at half the length plus a pluck (the violin's harmonics).
- **Près de la table:** the pluck near the board. **Nails:** a harder, shorter contact.
  **Glissando:** a finger sliding across the strings, each one plucked by a moving contact.
  **Bisbigliando:** fast alternation, a player rule.

### Discs, pedals and buzz

- **A disc** is two stiff points gripping the string near the neck: the violin's stopping
  `Finger` (a Kelvin-Voigt stop) at two points, plus the tension the grip adds.
- **Regulation is a procedure**, as the 351's alignment is: a trim script sets each disc's grip
  until its note is in tune, and saves the result with its source.
- **A pedal slide** (a pedal moved under a ringing string) is a disc engaging a vibrating string:
  a contact, not a pitch bend.
- **Buzz** (a disc gripping too lightly, a string on a neighbour's disc) is a one-sided contact,
  on the Buzz Zither's jawari (`varimu/invented/jawari.py`). It is off by default, a condition to
  dial in (realistic first, then bend).

### Radiation

Planned as the violin's radiation (each mode a monopole of an effective area, the holes as volume
flow). Built at HP4 as the board's 700 patches and the holes, either in free field or around the
box as a rigid scatterer (3-D BEM), checked against Le Carrou 2010 (Figs. 2, 3, 6) and TU
Berlin's directivities (`reports/strings/harp/hp4/README.md`). Later, for the Room view, a harp directivity preset (the room
engine's `directivity.py` caps are spheres; a harp is a tall box).

### The player

`tutti/performance/` (score reader, rules, styles), plus the harpist's gestures:
- **a pedal plan** from the score: which pedal is where at every bar, each change timed between
  notes of that letter, impossible changes reported (a harpist's pedal diagram);
- **fingering:** four fingers a hand (no little finger), the thumb on top, the left hand in the
  bass, the hands' spans, placing ahead;
- **damping** at harmony changes; open strings otherwise ring;
- variation measured from recordings, as general rules rather than copies (the performance
  package's rule).

## Tone references

Catalogue: `cache/sources/harp/references/README.md` (~30 sets, licences, what each holds).
**None of the project's usual sets has a harp** (Iowa MIS, Philharmonia, TinySOL, good-sounds,
URMP, Aalto / PHENICX). In `real instrument samples/`, each folder with a README:

| Set | Licence | Holds | Use |
|---|---|---|---|
| `VCSL concert harp/` (77 MB; includes VSCO 2 CE's harp) | CC0 | 45 notes E1-F7, f and mf, decays to the noise floor (bass up to 25 s) | **decay times**, the main single-note A/B |
| `RWC harp/` (430 MB, the harp files only, from the 2026 Zenodo re-release) | CC BY-NC 4.0 | three pedal harps (Aoyama Delphi, Horngacher, Lyon & Healy), f / mf / p, every string (pedals flat, B0-F#7), short, long, staccato; glissandi; harmonics in each hand. Mono 44.1 kHz, room unstated; decays cut at -24 to -56 dB | **attacks, dynamics, unit-to-unit spread**, glissando, harmonics |
| `Commons harp techniques/` | public domain | 13 clips, one each: étouffé, près de la table, pedal slide, xylophonic, pincé, nails, knocking, harmonics, three glissandi | HP6's technique examples |
| `VCSL folk harp/` (83 MB) | CC0 | a lever harp, whole tones C2-G#6, two layers. **File names are an octave below the sounding pitch; the `D2` files are mislabelled** | the lever harp, later |

- **The best tone reference is not in hand: TU Berlin's anechoic harp** (Weinzierl et al. 2017).
  - It is a Horngacher at A = 443 Hz: B0-F#7 at ff and pp, 32 mics at 2.1 m, calibrated in
    pascals, notes ~5 s long.
  - Its documentation, per-note directivities and two probe notes are in
    `references/tu_berlin_2017/`.
  - The audio is 3.46 GB (WAV) or 2.64 GB (SOFA). It is free, and the server allows partial
    downloads, so a subset can be pulled when HP4 needs it.
  - Licence: CC BY-NC-SA 4.0 per its documentation, "In Copyright" on the repository page. Check
    before anything is published.
- **The technique set: OrchideaSOL's harp** (507 files: pp / mf / ff, harmonics, bisbigliando,
  damped, Bartók pizzicato, clusters). It needs a free Ircam Forum registration; only its
  metadata is here. Ask the user to fetch it when HP6 starts.
- **None of these is the Camac.** Judging the replica against a Horngacher, an Aoyama or a Lyon &
  Healy is the violin's situation (another instrument's body on every note): compare decays,
  balance and dynamics per register, not spectra note for note. The tuned harp, not the replica,
  is what should meet them.
- **No openly licensed annotated harp performance exists.** MedleyDB's harp stems need an access
  request. Chadefaux's plucking data are published as papers only.

## Working by ear

What the user listens to, and how the picks come back to Claude. A harp note decays, so the
woodwinds' held-note sweeps become **ladders**: the same pluck repeated while one value steps.

- **Every listening file:**
  - 48 kHz WAV, loudness-matched to its reference at -20 LUFS (Hard rule: loudness lies);
  - a spectrogram PNG beside it;
  - a `manifest.json`: what is played, the value at every step, and the measured numbers (T60
    per partial, the harmonic balance, the spectral centroid).
  - Written to `reports/pedal_harp/<milestone>/listen/` with a README as the listening guide:
    what to listen for, which file against which reference.
- **Ladders** (`scripts/pedal_harp_ladder.py --value NAME --from A --to B --steps N --note S`):
  - one note (or a two-note figure) plucked N times, the value stepping each time;
  - a short click-free gap between steps, the step's index and value in the manifest;
  - optionally the reference note between steps (`--with-ref`).

  The user marks the best step. Either:
  - in the **Sweep Ear Test** page (https://claude.ai/artifact/TQxHBHdZAXPsrqQ2Atzn2V: spans
    marked best / good / bad, saved to its database collection `marks`, read with `ArtifactData`;
    a ladder is a file of spans);
  - or in a harp page of the same kind if the ladders need their own controls;
  - or in plain words in chat.
- **A workbench** once the coupled harp exists (HP3): `scripts/pedal_harp_workbench.py` on the
  woodwinds' pattern (`scripts/woodwind/woodwind_workbench.py`: a stdlib HTTP server on 127.0.0.1, one
  page, every value a slider, a note or a short figure rendered on demand, "Keep this one" with a
  comment -> `kept.jsonl`).
- **The ear decides; the measures screen.** Before the user listens, Claude checks each render's
  numbers against the references (decays per register within a factor, no runaway partials, no
  clicks at the steps), so the user only hears candidates that pass. A pick is folded in as the
  default (the user's rule: a fix heard as better becomes the default; the worse renders are
  deleted).

### The free values (the sweep axes)

Each is physical; its start is sourced, its range is where the ladders go. A moved value is
sourced `design: by ear` (the user's pick) or `design: optimized` (a fit), as
`oboe_design.SOURCE`.

| Value | Starts at | Ladder range | Where heard |
|---|---|---|---|
| soundboard thickness (scale on the taper) | Bell's 10 -> 3 mm | 0.6-1.5 x | body, every note's colour and level |
| the taper's shape (bass / treble ratio) | 10 / 3 | 2-5 | the balance across registers |
| the board's cross-grain stiffness | Gunji's 0.94 GPa | 0.5-2 x | the mid modes' spacing |
| the rib's stiffness | from Le Carrou's equivalent beam | 0.5-2 x | the low-mid, the "boom" |
| the board's loss factor | Gunji's Q^-1 (0.0068 / 0.0206) + veneer | 0.5-3 x | ring and sustain |
| the holes' total area | Le Carrou's table | 0.5-1.5 x | A0, the bass's warmth |
| body mode dampings | Le Carrou's | 0.5-2 x | the low strings' sustain |
| string loss (eta_E) | Woodhouse's 0.04 gut, 0.02-0.04 nylon | 0.5-2 x | the decay's top end |
| wire strings' bending loss | provisional (none measured) | wide | the bass's brightness |
| pluck force | ~5 N mf (Chadefaux) | 1-15 N | dynamics |
| pluck position | 0.35 L from the board | 0.15-0.5 L | colour (near the board: thinner) |
| pad stiffness and slip time | Chadefaux's release, 3 ms | slip 1-6 ms | the attack's edge |
| contact width | 2 cm | 1-3 cm | the top of the attack |
| polarization angle | 25 deg | 7-44 deg | the beating, the after-ring |
| axial coupling (on / off, end clamped / pinned) | on, clamped | | the glide, phantoms |
| mic distance (and the room, later) | 1 m | | the presence |

The order is the milestones': strings and pluck first, on a rigid end. Then the body, which
carries most of the sound and most of the ladders. Then the coupling, then the hands.

## Milestones

Each one has a done-when and a listening set; work one at a time. Offline Python first.
- If the per-sample loop is too slow for ladders (more than ~2 minutes for a ladder), the
  remedy is a Rust loop in circuitsim, as the reeds' and the flute's were. **Ask the user
  first:** ports of orchestral instruments are the user's call.
- Live play from a keyboard, and the orchestra repo, are later calls.

- **HP0, sources (done 2026-12-04, except below).** The three READMEs, the CSVs, the recordings.
  - Owed: digitize Bell's Fig. 2.10 (tensions) and Fig. 2.9 (eyelets).
  - Owed: settle the Atlantide's discrepancies.
  - Owed: `config/pedal_harp/atlantide.yaml`.
- **HP1, one string.**
  - Build: a modal gut string on a rigid end, checked against the FD reference (same PDE),
    against Woodhouse 2019's damping law and against its computed inharmonicity; plucked by
    `Pluck` with the harp's numbers.
  - Done when: modal = FD to round-off on a pluck, and Chadefaux's release ranges (Dtr, Vtr, the
    kinetic share) come out of forces in his range.
  - Listen: string 30 (Db2) at three forces, and string 16 (Db4), beside VCSL's and RWC's same
    notes.
  - Ladders: slip time, pluck position, string loss.
- **HP2, the body (built and accepted 2026-12-04, option A: colour judged after HP4).**
  - Build: the soundboard FE and the air, condensed to 47 points.
  - Done when: Le Carrou 2007's six modes within ~5 % and their dampings within ~2x; the mobility
    at point 23 (Fig. 3) within ~6 dB; the admittance's shape along the strings like Bell Fig.
    7.22.
  - Listen: the body knocked at strings 10 / 20 / 30 / 40 (the "knocking" technique is real:
    `Commons harp techniques/`), and string 30 on the body against on a rigid end.
  - Ladders: board thickness, the taper, the holes' area.
- **HP3, the coupled harp (built 2026-12-04 as coupled modes; see Status).**
  - Build: all strings on the body by Udwadia-Kalaba.
  - Done when: Le Carrou 2009 Table II's string-31 modes (both polarizations, 31-38, 31-42) come
    out within ~0.1 %, their decay rates within a factor of 2, and Woodhouse 2022's phantom
    pattern (sums like 4+5) appears on a plucked string.
  - Listen: Le Carrou's experiment by ear (string 31 plucked, then stopped: what rings on is
    strings 38 and 42), an open-string chord, and the axial coupling on and off.
  - Then the workbench.
- **HP4, the sound.**
  - Build: the radiation.
  - Done when the user accepts the replica's single notes per register at p / mf / f against
    VCSL and RWC (then TU Berlin's subset, fetched now). Decays per register within ~30 % of
    VCSL's.
  - Then the ladders on the body and the strings until the user picks; the picks fold in as the
    designed harp's values.
- **HP5, discs and pedals.**
  - Build: regulation as a trim procedure, the 3 x 47 tuned states, pedal changes under a ringing
    string, and buzz as an off-by-default condition.
  - Listen: a scale in each pedal setting, a pedal slide against `Commons harp techniques/`'s,
    and buzz dialled from 0 up.
- **HP6, techniques.**
  - Build: placing, damping, étouffé, harmonics, près de la table, nails, glissando,
    bisbigliando. There are no published numbers, so each is built from physics and checked
    against its recording (Commons, RWC, OrchideaSOL once fetched) and by ear.
  - Listen: one invented phrase per technique, each isolating it (the user's rule: phrases that
    isolate the symptom, not repertoire).
- **HP7, the player.**
  - Build: scores to pedal plans, fingering, placing, damping; rules from recordings.
  - Listen: invented phrases (repeated notes: placing; a bass chord change: damping; a pedal
    change against a ringing string; a glissando into a chord), then a piece.
- **Later:** the lever harp (the Voyageur: nylon, levers in place of discs, the same engine);
  live play from a keyboard (a keyed medium, with the Rhodes' SYMPATHY pattern for strings ringing
  through one board); a Rust port; the harp in the Room view.

## Speed (estimates, not measured)

~14,000 string modes (two polarizations) plus a few hundred body modes are cheap as a vectorized
modal update. The cost is the per-sample loop (47 constraints, the contacts) in Python. A guess:
a few times slower than real time in numpy, far faster than an FD harp. Measure at HP1 and HP3
before promising ladder times. A ladder of 9 plucks x 4 s is 36 s of audio.

## Open (the user's, when the work starts)

1. **Where it lives:** here as its own package (the default above), or the orchestra repo
   (ORCHESTRA_REPO_PLAN.md, whose chain list already names harp spot mics).
2. **A Rust loop** if ladders are too slow (see Milestones).
3. **TU Berlin's anechoic harp:** the subset to fetch at HP4 (e.g. one note a register at ff and
   pp, the front mics), or all 3.46 GB.
4. **OrchideaSOL** (free login) and **MedleyDB** (by request) for HP6-HP7.
