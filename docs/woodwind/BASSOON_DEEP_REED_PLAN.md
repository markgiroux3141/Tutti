# The bassoon's deep reed: the distributed reed that plays (2026-12-07)

The user (2026-12-07): "how does a real freaking bassoon reed work? ... There has to be a way of finding it.
How far into simulation can we go?" and, on hearing that the instrument's reed is still one number (its
area) after many deep checks: build the deep reed, not another lumped variant. Tiers 1 and 2 below now;
tier 3 kept in mind for a night on rented GPUs ("8 x H100 for a night ... would be worth it").

## Why we are here

Every reed that has played the bassoon (and the oboe) is one number, the opening, moved by one static law
fitted to slow bench data. The deep pieces were built, each for one question, and folded back into it:
the oboe's blade as a beam with lips (`scripts/woodwind/oboe_blade.py`), the lips as bodies
(`oboe_lips.py`), the resolved 2D flow through the slit (`tutti/woodwind/depth/flow2d.py`,
`crates/tutti-deep`, reports/woodwind/reed_deep/), Avanzini & van Walstijn's bar with lips
(`reed_lip_bar.py`), the strip across the width (`bassoon_reed_dyn.py strip`). The shell of
docs/fable/REED_LAB_DESIGN.md (models L, S, T; milestones M2-M4) was deferred and never built. No model
ever had a real blade, real lips and real air in the gap at once, and the "real motion" we test against
(the hand of God) is inferred through our own flow law, so the mechanics and the flow near closure are
tangled. Each lumped candidate fits one check and fails the next (reed_lab/README.md: the two-rate reed,
the inverse, the lipped curves, the leak, the hysteresis as friction).

What a real reed has that a one-number reed cannot: blades that are curved shells closing from the corners
inward (Grothe 2014 Fig. 4.12), stiffening as the arch flattens and the sides meet; the air in a gap ~0.05
mm high and mm long, viscous and inertial, its pressure on the blades' inner faces not the tube's (Shi
2016's 2D simulations of a clarinet reed find flow hysteresis from the air's inertia); lips spread over a
strip; the staple's recovery (Almeida, Vergez & Causse 2007).

## Tier 1: the coupled distributed reed on the tube (this machine, CPU)

The spec is REED_LAB_DESIGN.md sections 2.2-2.5 (blades from Ewell & Williams 2002's thickness field,
Grothe's reed first; the wire clamped, the rails on the mid-plane; the lips as a foundation with mass over
a patch; contact; the gap's flow per strip; the loading split ahead of, under and behind the lips) and its
ladder (section 4, V1-V8). Changes from the design:

- **No distillation.** The distributed reed is the reed that plays (its section 6 and M5 dropped). If it
  works, it goes into `bassoon_reed.simulate` behind a switch, the lumped reed kept as the fast one.
- **The gap's air resolved** as a thin-channel film over the tip region: Reynolds' equation with the air's
  inertia (unsteady lubrication, the gap field h(x, y) from the shell), entry and exit losses (the jet
  separating at the tip), its pressure field on both blades' inner faces. Tier 2 checks it.

Steps (each ends in numbers against the ladder; a missed rung stops the climb):

- **D1, the shell, linear** (`tutti/woodwind/depth/reed_shell.py`, runs in
  `scripts/woodwind/bassoon_reed_shell.py`). One blade, an orthotropic shallow (Marguerre) shell on a
  mapped grid over the blade's outline, the thickness field, the arch; modes and the response. V4 (bare
  1306 Hz, Qr 4.3), V5 (Sr 26 mm^2), fitting Grothe's reed's unknowns (the field's scale, E along, the
  ratio across).
- **D2, the shell, static with contact and lips.** The active-set contact on the mid-plane, the lip
  patch, the pressure split. V1 (S_inf, pM, kappa, the contact moving in from the corners), V2 (the
  flows, Fig. 4.16), V3 (lip force and place, Tables 4.1-4.2), V8 (pinned / free, fast / slow).
- **D3, the shell on the tube.** Modal (12-20 modes a blade) or implicit full, contact as a film with
  a penalty behind, the gap's air, plugged into the first node's flow solve. V6 (Ishibashi & Idogawa's
  G2 closing 0.24-0.45 ms) and the tube's targets on 20 notes (REED_LAB_DESIGN section 4); no force
  added by hand. Rust if Python blocks the 20-note grid.
- **D4, the ear.** Ladders and swells at -20 LUFS against today's reed and TinySOL.

Stopping rule: if a reed that passes V1-V5 still slams on the tube (shut share over 5 % at pp with the
level and darkness off), the missing piece is not in the reed. Next would be the player: live lips (a 3D
soft-tissue lip), the vocal tract upstream.

### Status (2026-12-08; reports/woodwind/bassoon/deep_reed/README.md)

- D1-D2 done (their targets turn out to be the lipped reed: corrected, the bare reed is h0 1.39 mm).
- **V3 (a) passes**: both blades (`reed_shell.Pair`, sym + anti, slipping seams) under Grothe's cushion
  lip reproduce Fig. 4.19 at five lip places from one fit (Selmer outline, ratio 0.25, k_f 1e8 Pa/m).
- **V1 under the lip (Fig. 4.20) and V4 (Grothe 2012 Fig. 4) fail together**: pM 0.5-0.75 x (his ~2 kPa
  offset missing; the slope on h_inf right), the lipped resonance 1.45 against 1.8 kHz. No lever inside
  the shell moves pM / lip stiffness from ~1.5 to his 2.36 (ratio, G, cushion, tip thickness, a seal, a
  rail spring).
- **D3's machinery works**: `tutti/woodwind/depth/shell_reed.py` (reduced, implicit, contact) in a
  patched `simulate` (`scripts/woodwind/bassoon_shell_play.py`), ~18 s a note. On the rig-fitted shell
  the 20 pp notes are 5 whole / 6 other regimes / 9 blown shut: V1's shortfall, heard. Not the stopping
  rule's case (the shell isn't validated under pressure). Open: the gap's air (the next item, and a
  candidate for the offset), V2, V6, V8; tier 2 (ask before adding warp-lang).
- **Overnight 2026-12-08 (README "Overnight" and "Where this leaves the deep reed")**: the missing
  ~2 kPa was the reed's stiffening as the lip closes it (Grothe's c0 = kappa S_inf / pM halves from h 1.2
  to 0.3 mm; the shell's was flat). **The seam band** (the blades meeting the rail over a 0.45 mm band at
  slope 0.09: unsourced geometry, provisional) gives it: **V1 passes** (pM 4.32 / 6.34 / 8.49 / 10.18 kPa,
  within 5 % of the decreasing branch), V3 passes at cushion 1e9, Fig. 4.12 too, V4 within -9..+12 %.
  A numerical fault fixed: the contacts chattered on Newmark's undamped Nyquist ringing
  (`ShellReed.quasi_static_hz`). On the tube: **V9 passes** (the reed pressure at Grothe 2015's softest /
  loudest settings +1.6 / +0.1 dB of his artificial mouth's), the reed no longer slams (shut 0-3 %), a
  player's two lips give V6's edges at G2. **V8 fails** (Gazengel's lips as bodies: under 1.5 x fast over
  slow). pp stays ~10 dB too near ff and ~13 dB too bright: **the onset is inverse at every embouchure**
  (no quiet state above threshold, as the rig's own softest), so the human pp lies outside the replicated
  rig. Next is the user's call: the flow law (V2), the vocal tract, cane against plastic, the passive path;
  the tuning needs a refit to this reed before renders.
- **2026-12-08, the user's call:** go beyond the rig and replicate a human's pp and dynamic range, every
  item: docs/woodwind/BASSOON_HUMAN_PP_HANDOFF.md (H0-H5).

## Tier 2: the 3D flow bench on the GPU (RTX 3080, 10 GB)

A 3D lattice Boltzmann solver (D3Q19 or D3Q27; a regularized or cumulant collision for the slit's
Reynolds numbers, ~10^3) through the reed's tip region in the gap shapes D2 computes, then in prescribed
motions from D3. About 150-180 M cells fit 10 GB (FP32 populations, ~55-60 bytes a cell with FP16
storage); at 20-25 um cells a 15 x 25 x 12 mm box. Out: the flow against the gap's shape and the drop,
the pressure on the blades' inner faces (the force the lumped reed puts as dp x area), the jet's
separation, the hysteresis from the air's inertia under motion, the last 50 um (where Grothe's camera saw
nothing, under 0.03 mm). Checked against Grothe's static flows (V2) and the existing 2D compressible
solver (`flow2d.py` / `tutti-deep`) on a 2D section. Used to correct tier 1's film, not the reverse.
Library: NVIDIA Warp (`warp-lang`) or CuPy as an optional extra (`uv sync --extra gpu`), a CPU reference
on a small grid per the repo's rule.

## Tier 3, kept in mind: the 3D coupled note (rented GPUs)

Blades (the shell), lips, the air in 3D and the 1D tube coupled at the staple. On the 3080 out of reach:
at 25 um the card is full and still too coarse for the last 50 um; 10 ms of sound ~7 h, a settled note
(~0.3 s) ~200 h (estimates, model knowledge). On 8 x H100 (640 GB) with grid refinement (10 um only in
the gap, 80-160 um elsewhere) a note's few tens of cycles look like a night (to estimate properly from
tier 2's measured rates before renting). Tier 3 is worth renting for only after tiers 1 and 2 say what
question it must answer.

## Other uses of rented compute (ideas, none planned)

- **Inference over the unmeasured.** Tier 1 on hundreds of CPU cores: a posterior over the reed's and
  lips' unmeasured values (cane moduli and loss, the thickness field's scale per reed, the lips' stiffness,
  mass and patch) fitted jointly to Grothe's static curves, Ishibashi's motion and TinySOL's spectra.
- **Ewell's eight reeds as eight virtual reeds**: the spread in tone against his players' ratings.
- **A 3D soft-tissue lip** (hyperelastic, the teeth behind; published lip geometry and moduli) pressed on
  the shell: the lip's pressure field and its dynamic response, in place of Gazengel's lumped values.
- **The vocal tract** upstream (published MRI tract geometries, acoustic FEM): its impedance at the reed.
  Cheap; no cloud needed.
- **The oboe**: the same tiers on its reed (geometry to source), the same ladder (V7).
- **Tier 2 at no compromise**: 5 um cells over the whole tip, a flow law with error bars.
