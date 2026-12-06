# HP2: the body (2026-12-04)

The harp's soundboard, the soundbox's air and the box's whole-body modes, condensed to modes seen
at the 47 string attachments (`tutti/strings/harp/body.py`, docs/strings/HARP_PLAN.md "The body").
Regenerate:

| What | Command | Time |
|---|---|---|
| the fit's checks (and the fit, without `--check`) | `uv run python scripts/strings/harp_body_fit.py --check` | ~30 s |
| this listening set | `uv run python scripts/strings/harp_body_listen.py` | ~3 min |
| the tests | `uv run pytest tests/strings/test_harp_body.py` | ~8 s |

The WAVs and spectrograms are git-ignored; `listen/manifest.json` is tracked.

## What was built

- **The soundboard**: a tapered orthotropic plate, Rayleigh-Ritz (24 x 9 Legendre functions on the
  mapped trapezoid, < 0.8 % from 36 x 13 up to 2.5 kHz). It is 1.33 m long, Bell's 10 -> 3 mm, Gunji's
  harp spruce across the board with a 1 mm veneer along it. The rib is Le Carrou's measured
  equivalent beam less the plate's share, tapered like Bell's straining bar. Bell's two harmonic
  bars stiffen it. The ends are clamped; the long edges are pinned with a rotational spring.
- **The strings' axial springs** (added at HP3, the user's choice, 2026-12-04): each string's
  longitudinal stiffness EA sin^2(theta) / L at its attachment (Woodhouse 2023 Eq. 11; 627 kN/m
  in all), losing its eta_E. Without them and unfitted, T1 / A0 sit 2.5 % lower. Le Carrou measured
  with the strings on, so the replica has them, and the edge spring was refitted.
- **The air**: the box as a 1-D horn (70 cells, the board's volume per cell is the coupling) and
  the five holes as masses of air. One symmetric K, M; 290 DOFs, solved in 0.24 s.
- **The whole-body modes** 1, 2, 3 and 5 (54.8, 80.9, 123.4, 161.9 Hz), put in as measured: Le Carrou
  2007 calls them global motions of the box. Their shapes are read from his Fig. 4 and their masses
  fitted to their peaks in Fig. 3. Mode 5 pitches about the centre line, so the strings (on it) don't
  drive it.
- **Damping** per mode:
  - the materials' loss factors, weighted by where each mode keeps its strain;
  - the board's strips and the holes radiating with their mutual radiation;
  - the holes' viscous loss;
  - an `extra_loss` on the structure's strain, fitted to T1's 2.3 %.
- **Statistical modes** from 2.5 to 12 kHz (231 of them), drawn per unit from the Ritz model's top
  band.
- **The string on the body**: the body's damping is added to the string's
  (sigma = Re Y g^2 cos^2(angle) / 2 M w^2), and the body is driven by the string's board force.
  The two are not yet joined both ways (that is HP3).

### Fitted values (`config/strings/harp/atlantide.json` `body.free`, each `design: optimized (...)`)

Refitted at HP3 with the strings' axial springs on (the first fit's value in brackets).

| Value | Fit | To |
|---|---|---|
| `edge_rotation_n_rad` | 591 N/rad (1358) | T1 152.2 / A0 168.5 Hz, with `end_correction` |
| `end_correction` | 1.38 (the holes' L' = wall + 1.38 r) | the same (bounded 1.2-1.7, the flanged-to-unflanged range) |
| `box_compliance_scale` | 1.25 | a grid scan of T1 / A0 / the closed-hole shift (the shell yields; a 3-value fit flipped labels) |
| `extra_loss` | 0.0388 (0.0353) | T1's damping, 2.3 % (on the wood's strain only) |
| `whole_body_mass_kg` | 4.8, 3.7, 19.1, 0.8 | modes 1, 2, 3, 5 at their own peaks in Fig. 3 |

Everything else is the replica: thickness, taper, holes' area, cross-grain stiffness, the rib and
the loss scales all stay 1.

### Decisions (the user may overrule)

- **The soundbox is 1.33 m** (the thesis' 1330 mm). The JASA 2007 Fig. 2's 1180 mm is a vertical
  height; the board is tilted ~31 deg, and its slant length on the drawing is ~1330 mm. The top
  string sits at 1.263 m. The choice and its source are in the config.
- **The long edges are pinned with a rotational spring, not clamped**: clamped, this board sits at
  268 Hz in vacuo and T1 can't be reached.
- **Mode 5 is a whole-body mode, not the board's**: the board's own antisymmetric mode is at
  1.1 kHz.
- **Fig. 3 is a cross-transfer** (driven at point 34, measured at 23), digitized to
  `data/datasheets/lecarrou_2007_fig3_mobility23.csv`. Point 23 is placed at (0.19, -0.15) m,
  +- 30 mm.

## Checks against what is measured (`tests/strings/test_harp_body.py`)

| Check | Model | Measured | |
|---|---|---|---|
| T1 | 149.4 Hz, 2.30 % | 152.2 Hz, 2.3 % (fitted) | -1.9 % ✓ |
| A0 | 172.4 Hz, 2.62 % | 168.5 Hz, 1.4 % | +2.3 %, damping 1.9x ✓ |
| Modes 1, 2, 3, 5 | as measured | 54.8, 80.9, 123.4, 161.9 Hz | put in |
| Holes vs the board (Le Carrou Sec. IV) | holes 3-5 together, holes 1-2 under 1 % of hole 5; T1 in phase, A0 out of phase | holes 2-5 together, hole 1 negligible | ✓ (hole 2 weaker than measured) |
| Fig. 3 mobility, 30-181 Hz | rms 5.3 dB (max 13.7) | | ✓ (<= 6 dB) |
| Fig. 3, 181-300 Hz | rms 15 dB, 10-23 dB low at 200-210 and 300 Hz | | ✗ (below) |
| Table II, A0 | 2 x 200 g -4.2 Hz; chimney -3.9 Hz | -3.5; -3 | ✓ (within 2 Hz) |
| Table II, T1 | 2 x 200 g -7.3 Hz; chimney -4.2; holes closed +16.0 | -5; -1.5; +2.5 | ✗ xfail (below) |
| Bell Fig. 7.22's shape | correlation -0.11, slope 0.0 dB / string | slope -0.86 dB / string | ✗ xfail (below) |
| The air alone vs a lumped Helmholtz | -0.1 % in the lumped limit; -26 % at the real holes | | the box is a horn |
| Passivity, reciprocity, linearity | Re Y >= 0, Y_23,34 = Y_34,23, exact | | ✓ |

### What does not hold, and why

- **T1's modal mass is about half the real one.** Bell's board with its rib and bars weighs what
  it should, but the real T1 moves more than the board: the shell's sides and back go with it. So
  the 400 g of Table II, and closing the holes, shift T1 1.5-6x as much as measured. Modelling the
  shell would fix it (option C below).
- **Fig. 3 above 181 Hz is 10-23 dB low at 200-210 and 300 Hz.** The model has no modes there:
  after T1 / A0 its board's next modes are 249 and 293 Hz, and 250 Hz is within 3 dB. The measured
  peaks at 200-210 Hz are most likely the box's (the shell, or the air's higher modes with the
  board): not identified by Le Carrou, not in the model.
- **Bell's Fig. 7.22 rises 20 dB per decade from string 33 to string 10.** That is a spring's slope
  (Y ~ w). A board of this mass is mass- or beam-like there: an infinite beam's |Y| =
  1 / (2 sqrt(2) m c_B) is ~3e-4 m/s/N at 1 kHz and falls slowly. The model's admittance is flat
  along the strings (raw, and smoothed over an octave). Bell measured a Salvi with a different
  build, by a method this repo can't check; the shape may hold for his harp only. **His figure is
  not a target this model can meet without a different board**; flagged, not chased.

## The sound (`listen/`, all at -28 LUFS)

The sound here is **provisional**. The board's 14 strips and the five holes are monopoles summed at
a microphone 1 m in front (0.6, 0, 1.0 m). The radiation proper is HP4.

| File | What | Listen for |
|---|---|---|
| `knock.wav` | a knuckle (0.5 ms half-sine, 20 N) on the rib at strings 40, 30, 20, 10; each matched | the knock's pitch and colour moving up the board |
| `ref_knock.wav` | the real harp knocked (Wikimedia Commons, Klopfen.ogg, public domain) | the target for `knock.wav` |
| `s30_rigid_body.wav` | string 30 (C#3) on a rigid end (HP1's force), on the body (its sound), then VCSL C3 mf | what the body adds and takes away |
| `ladder_thickness.wav` | the board 0.7 / 0.85 / 1.0 / 1.2 / 1.4 x Bell's thickness; strings 40, 30, 16 per step | T1 moves 116 -> 160 Hz |
| `ladder_taper.wav` | bass / treble thickness 2 / 2.67 / 3.33 / 4 / 5, at the same mean | the bass string's colour (string 40's centroid 246 -> 185 Hz) |
| `ladder_holes.wav` | the holes' area 0.5-1.5 x | A0 moves 166 -> 181 Hz, T1 134 -> 154 |

The replica's step is the middle one of each ladder.

**What the screen found before listening** (the manifest's numbers):

| | Model | Real |
|---|---|---|
| Knock centroid | 173-351 Hz | 454 Hz |
| Knock, 2-5 kHz share | -30 to -38 dB | -18 dB |
| String 30, centroid | 141 Hz (rigid: 145) | VCSL C3: 371 Hz |
| String 30, T60 partials 1-6 (s) | 18, 22, 19, 14, 8.0, 8.5 (rigid: 37, 26, 20, 15, 11, 8.7) | 11, 12, 3.5, 4.3, 6.4, 4.4 |

So the body works the right way: it shortens the decays, and the ladders move T1 and A0 as they
should. But the result is still **too dark and too long-ringing**:
- The model's knock has 12-19 dB too little in 2-5 kHz.
- The body's loss on string 30's upper partials is 3-10x too small.

Both point the same way: **the board's mobility in the middle band (300 Hz-3 kHz) is too low**.
The shortened contact (0.5 ms, down from 1.5) changed the knock little, so the contact isn't it.
Part of the darkness is the provisional radiation (monopoles; the real board radiates its strips'
edges and the box's shell). That is HP4's.

## Options (the user's call: each moves values or adds physics, none adds EQ)

- **A. Accept HP2 as is.** T1 / A0 and the low band are calibrated. Then on to HP3 (the coupling)
  and HP4 (radiation), and judge the colour there with the real radiation.
- **B. Statistical box modes from 181 Hz** (the shell and the air's higher modes, density and
  damping from Fig. 3's 200-300 Hz). Cheap (a few lines in `_statistical`) and would fill Fig. 3's
  gap. It does not give a source for the board's mid band.
- **C. Model the shell** (sides and back as plates; their dimensions to be read from Le Carrou's
  thesis and Bell, not checked yet).
  This is the physical fix for T1's mass and Table II, and the box modes above 181 Hz. A day's
  work, and it re-fits everything.
- **D. The Camac's own wood.** Its board is western red cedar with a maple veneer (Le Carrou
  2006 thesis pp. 16-18), not the plan's Gunji spruce. Cedar is lighter and softer (Wood Handbook
  E_L ~7.7 GPa, rho ~370 kg/m^3, provisional: model knowledge), about +3 dB of mobility in the mid
  band at the same thickness. Then refit T1 / A0. This is closer to the replica, but +3 dB is not
  the 12-19 dB missing.
- **E. A softer / lighter rib, by ear.** The rib is the largest share of the impedance at the
  strings. A ladder of `rib_stiffness_scale` (and a rib mass scale, not yet a free value) is the
  direct test of the mid-band diagnosis. It relaxes measured values (Le Carrou's equivalent
  beam), so the user decides.

**The user chose A (2026-12-04)**: it is hard to judge the colour until the harp sounds like one.
B-E are revisited after HP4.

Recommendation (before the choice): **A, with B and D as cheap next steps**; C when Table II matters (it does for HP3's
sympathetic modes only through T1's mass, weakly). E only after HP4's radiation is in. Judging
colour before that risks moving the board to make up for the monopole sum.
