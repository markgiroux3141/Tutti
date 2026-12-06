# HP4: the sound, the radiation (2026-12-05)

The harp's modes now reach a microphone through a model of how a harp radiates. The microphone
is the user's choice: 2.1 m in front, 1.4 m up, anechoic, no floor. HP2's provisional monopoles
are replaced. The user chose B, then C (2026-12-04):
- **B:** the board as many small sources in free field.
- **C:** the box as a rigid body that the sound bends around, solved by a 3-D boundary-element
  method (BEM).

C is the default; B is kept for the A/B.

**In short:**
- **The structure holds.** The harp is omnidirectional below ~220 Hz, the holes radiate in the
  low band and the board above it, and the box shadows behind at high frequencies.
- **The misfits point at the body, not the radiation.**
  - The level against Le Carrou's measured response is 10-17 dB high in each band, and 23 dB at
    T1 / A0. HP2's monopoles had the same gap.
  - Several front/back patterns are wrong at 250-900 Hz.
  - At 2-4 kHz the real harp radiates about as much behind as in front.
  - These lead to HP2's open options (the holes against the board, the shell). More work on the
    radiation itself has diminishing returns.

## What was built

- **The board as 700 patches** (`body.board_patches`, 70 along x 10 across, volumes by 3 x 3 Gauss
  points on the mapped trapezoid).
  - Each mode now carries its volume per patch, per hole (5) and per statistical strip (14):
    `BodyModes.rad_volume`.
  - The patches add up to HP2's 14 strips (to 1.6e-6).
  - The statistical modes (above 2.5 kHz) keep HP2's strips.
- **Option B, free field** (`radiation.radiation(kind="free")`): every source a monopole at its
  place on the board.
- **Option C, the box** (`radiation.radiation(kind="box")`, the default):
  - **The method:** `tutti/acoustics/bem3d.py`, a 3-D BEM for the rigid box. It uses constant
    quad panels, collocation, and CHIEF points solved exactly (LU + Woodbury).
  - **Reciprocity:** the box's surface pressure under a point source at the microphone gives
    every panel's transfer to that microphone at once.
  - **The mesh:** the box is a half-ellipse in section, 0.41 m wide at the bottom and 0.10 m at the
    top, 1.33 m long. Its depth is 0.380 x the width, from Le Carrou's 0.029 m^3 of air. 2104
    panels (700 board, 1260 back, 144 caps), 40 CHIEF points (seeded). The mesh is closed; its
    volume is 0.02885 m^3.
  - **The range:** the BEM runs from 20 Hz to 2.5 kHz on a 10 Hz grid, as a ratio to free field.
    - Above 2.0-2.5 kHz it blends into the half-space limit: each panel doubled in front, silent
      behind.
    - Below 20 Hz the 20 Hz ratio is held.
  - **The transfers:** per mode on the grid, with the delay to the box's middle removed, then
    interpolated to the FFT bins.
  - **The cache:** per microphone in `cache/harp/radiation/`, keyed on the BEM code (syntax tree
    without docstrings), the mesh, the CHIEF points, the grid and the microphone.
  - **The check:** against the rigid sphere's exact series (a point source 1 m from a 0.2 m
    sphere, 800 panels). The error is 0.2-1.1 % for ka 0.1-4.5 (CHIEF holds at ka = pi), and
    2.0 / 2.6 / 3.7 % at ka 6 / 7 / 9.
- **The placement** (config `radiation`, `scripts/strings/harp_build_config.py`):
  - tilt 31 deg (LC07 Fig. 2);
  - the box's base 0.15 m up (provisional: read off LC10 Fig. 5, +-0.05 m);
  - the holes' long axis along the box (provisional: LC07 Fig. 2);
  - the listening microphone (design: the user's choice).
- `coupled.sound(perf, rad=...)`: `None` / `"box"` (the default), `"free"`, `"hp2"`, or a
  `Radiation`. HP3's listening script now renders through the box; its WAVs were not
  re-rendered.
- **Le Carrou 2010 Fig. 2 digitized:** `data/datasheets/lecarrou_2010_fig2_frf.csv` +
  provenance, by `scripts/strings/harp_digitize_lecarrou_2010.py`. It is P / F at 2.35 m with the
  drive at S2; +-0.5 dB, +-1.5 Hz; the 850 Hz notch is clipped at ~24.5 dB.
- `tests/strings/test_harp_radiation.py`, 6 tests, ~75 s:
  - the sphere;
  - the mesh closed;
  - the patches against the strips;
  - the grid's interpolation;
  - free field against HP2 at T1 / A0;
  - the box omnidirectional at 150 Hz and shadowing at 1.5 kHz.
- **h5py** is a dev dependency (TU Berlin's SOFA files).
  - It is installed in the main checkout's venv by `uv pip`.
  - The main checkout's next `uv sync` removes it until this branch is merged.

## Checks against reality (`scripts/strings/harp_radiation_check.py` -> `checks.json`)

In every check the model is driven at S2 (between strings 30 and 31), as Le Carrou drove the
harp. The floor is included only where Le Carrou's measurement had one.

**Le Carrou 2010 Fig. 2:** |P / F| at 2.35 m, 1.4 m up, in dB re 2e-5 Pa/N (band medians).

| band | measured | HP2 monopoles | B, free field | C, the box |
|---|---|---|---|---|
| 100-220 Hz | 55.0 | 63.5 | 63.5 | 64.6 |
| 220-400 Hz | 47.8 | 56.7 | 56.6 | 58.0 |
| 400-700 Hz | 46.8 | 55.7 | 55.5 | 58.7 |
| 700-1000 Hz | 46.0 | 57.4 | 57.8 | 63.5 |
| peak 140-180 Hz | 60.0 | 81.4 | 81.4 | 82.8 |
| correlation (1/6 octave) | | 0.34 | 0.33 | 0.23 |

- The gap is in all three models, so the radiation doesn't make it: the body's volume flow per
  newton at S2 is too high.
- The peak is the sharpest misfit: T1 / A0 is about 10x too strong in pressure.
  - HP2 fitted the mobility at point 23 within 5 dB, so the excess is in what moves air: the
    holes' share.
  - Another candidate is the drive's direction against Le Carrou's shaker. That is unchecked.
- The box adds 1-6 dB in front above 400 Hz (the baffle), which widens the gap there.

**Le Carrou 2010 Fig. 3:** directivity, the box against his loudest side.

| Hz | measured | box | ring spread dB | front - back dB |
|---|---|---|---|---|
| 134 / 148 / 166 | non-directional | all round | 1.6 / 1.1 / 0.9 | 0.1 / 0.4 / 0.6 |
| 250 | front | all round | 15.7 | -1.7 |
| 384 | front | back + sides | 13.1 | -3.6 |
| 460 | front + back | all round | 7.9 | -2.4 |
| 486 | front + back | all round | 12.2 | 2.4 |
| 582 | front + back | front + sides | 19.9 | 3.2 |
| 644 | front + back | front + back | 13.5 | -2.7 |
| 688 | back | front | 20.7 | 7.2 |
| 730 | front + back + sides | front | 18.1 | 9.9 |
| 756 | front + back | front | 24.0 | 5.0 |
| 892 | front + back + sides | front | 24.5 | 14.5 |

- Below 220 Hz it holds.
- Above, it holds at 460, 486 and 644 Hz.
- It is wrong at 250, 384 and 688 Hz. Above 700 Hz it is too front-heavy, since the board alone
  radiates there and the real harp's back radiates too.

**Where the sound comes from** (Le Carrou 2010 Figs. 6-7, equivalent sources):

The model's holes are numbered from the top: 1.20, 1.01, 0.78, 0.52, 0.21 m along the box.

| band | holes' share | centroid along the box | strongest | Le Carrou (Sec. III, Fig. 6) |
|---|---|---|---|---|
| 100-250 Hz | 0.98 | 0.48 m | hole 5 (0.21 m) | harp and floor image not separated |
| 250-375 Hz | 0.94 | 0.90 m | hole 2 (1.01 m) | centred on the third (middle, 0.78 m) hole, back side |
| 375-550 Hz | 0.50 | 0.68 m | hole 1 (1.20 m) | near the fourth hole, out of phase at the second (a dipole) |
| 550-775 Hz | 0.39 | 0.65 m | hole 4 (0.52 m) | the top of the board |

- Le Carrou's sources climb from the bottom to the top of the box between 100 and 550 Hz. The
  model's centroid jumps instead (0.48, 0.90, 0.68 m).
- At 550-775 Hz the model radiates from the board's middle, not its top.
- The holes carry nearly everything to 375 Hz. With Fig. 2's level and Fig. 3's front/back misses
  at 250 / 384 Hz, they are too strong against the board.

**TU Berlin (Weinzierl 2017):** third-octave directivity of the Horngacher's notes, 32 mics at
2.06 m. The model plays every string incoherently.

| band | model spread dB | real spread dB | correlation | model front-back | real front-back |
|---|---|---|---|---|---|
| 100 | 5.6 | 7.1 | 0.60 | -0.6 | -3.1 |
| 125 | 3.2 | 7.7 | 0.74 | -0.5 | -5.9 |
| 160 | 1.8 | 5.0 | 0.70 | 0.2 | 1.0 |
| 200 | 2.1 | 6.8 | 0.76 | 1.2 | 3.2 |
| 250 | 9.2 | 6.2 | -0.54 | -5.2 | 2.3 |
| 315 | 3.7 | 7.9 | -0.46 | -1.3 | 1.6 |
| 400 | 4.6 | 5.6 | 0.78 | -1.8 | -2.8 |
| 500 | 5.8 | 4.4 | 0.18 | 5.5 | 3.6 |
| 630 | 9.3 | 5.4 | -0.13 | -1.9 | 0.8 |
| 800 | 4.5 | 10.1 | 0.78 | 2.9 | 6.5 |
| 1000 | 4.8 | 5.9 | 0.33 | 3.3 | 0.6 |
| 1250 | 8.8 | 10.0 | 0.27 | 5.6 | 3.5 |
| 1600 | 9.7 | 9.5 | 0.41 | 2.3 | 1.2 |
| 2000 | 13.7 | 8.5 | 0.04 | 4.4 | -4.0 |
| 2500 | 10.7 | 6.1 | -0.17 | 1.4 | -1.7 |
| 3150 | 19.6 | 8.0 | 0.01 | 3.2 | -2.7 |
| 4000 | 21.6 | 5.2 | -0.41 | -0.1 | 3.6 |

- It holds at 100-200, 400 and 800 Hz (correlation 0.6-0.78).
- It misses at 250-315 Hz (the holes again) and 630 Hz.
- At 2-4 kHz the real harp is about as loud behind as in front, and its spread is 5-8 dB. The
  model's spread is 11-22 dB.
  - Bell (cited in Le Carrou 2010's introduction): the harp radiates more from the back at
    2-4 kHz.
  - So the back and sides vibrate and radiate; the rigid box can't.
  - Our half-space limit above 2.5 kHz is also too hard a shadow: one mic behind got no energy in
    the top bands.

## The listening set (`listen/`, every excerpt at -28 LUFS)

`scripts/strings/harp_radiation_listen.py` took 45 min on a busy machine:
- each register ~4.5 min;
- the first ~24 min, while RWC's files were split;
- the A/B ~4 min.

Measured rates for one second of string 24: `perform` 9.7 s, `sound` through the box 20 s,
through HP2's monopoles 11 s.

- **`notes_<string>_<note>.wav`, one register each.** The order is:
  - the model at p, mf and f (2 / 5 / 10 N);
  - VCSL mf and f;
  - RWC's Horngacher at P, M and F.

  Each excerpt is followed by 0.5 s of silence. The bass excerpts are 6 s and the top 3 s
  (`manifest.json` lists the order).
- **Three of the seven are on the wrong string:** `notes_41_E1`, `notes_27_E3` and `notes_13_E5`.
  - Strings 41, 27 and 13 are G strings (G-flat = F-sharp). E is F-flat, on strings 42, 28 and 14.
  - So in those files the model and RWC play F-sharp, VCSL plays E.
  - The script is fixed; the files are stale until the next render.
  - B1 (38), B3 (24), B5 (10) and B6 (3) are right.
- **`radiation_ab.wav`:** strings 24 (B3) and 10 (B5) at mf, each through HP2's monopoles, then B
  (free field), then C (the box). Each excerpt is 3 s, followed by 0.5 s of silence. The
  pluck's and the decay's faults are the same in all three: listen for colour and space. B
  against C is the user's pick by ear; C is the default.

## What the user heard, and what it means (2026-12-05)

The user: "pretty synthetic... almost like a fast attack instant pluck... a very pure tone"; the
high strings "sound like bell tones". Measured on the files (model against VCSL / RWC, same
pitch only):

- **The attack.**
  - The envelope peaks 5-15 ms after onset in the model, against 30-75 ms in the real harps
    (70-190 ms in the bass).
  - The real note begins as the finger lands and pulls; the model begins at the release.
- **The purity.**
  - Energy away from the partials is 0.0 % at B3 / B5 / B6, against 0.1-2 % in the real harps
    (to 21 % at B6).
  - The model has no finger noise, friction or flesh.
- **The bell (the main cause).** HP1's pluck lets the force fall to zero along a smooth
  half-cosine over 3 ms.
  - Chadefaux 2012 measured the 3 ms slipping phase on one mid string only.
  - He detects the release where "the string acceleration suddenly jumps"; ours never jumps.
  - Against an abrupt release this loses energy and strips partials 2-8:

    | string | energy lost | partials 2-8 |
    |---|---|---|
    | B6 (string 3) | 23 dB | 6-21 dB weaker |
    | B5 (string 10) | 19 dB | 6-17 dB weaker |
    | E5 (string 14) | 13 dB | 6-19 dB weaker |
    | B3 (string 24) | 3 dB | up to 26 dB weaker |
    | B1 (string 38) | none | none |
- **The decays are too long from B3 up, so HP4's done-when (within 30 % of VCSL) fails.**

  | note | partial 1, model | partial 1, real |
  |---|---|---|
  | B3 | 21.8 s | 9.6-12.2 s |
  | B5 | 4.9 s | 2.2-4.9 s |
  | B6 | 3.8 s | 0.8-2.1 s |

  - The string's own loss alone gives 22.9 / 5.6 / 2.5 s.
  - Woodhouse & Lynch-Aird 2019's measured air-loss correction, x (d + 0.2 mm), is missing from
    `strings.loss_factor`. It is worth most on the thick gut: B3 22.9 -> 14.3 s.
  - In the treble the real harp loses about twice what the string alone can. The rest must be the
    body's, and HP2's board takes almost nothing there (its knock is 12-19 dB low at 2-5 kHz).
  - B6's coupled decay (3.8 s) is longer than its string's own (2.5 s). That is probably B5's
    second partial feeding it through a shared mode; to check.
- **The dynamics.** p to f is ~4 dB at the string, with the same timbre (B5's centroid
  1060 / 1057 / 1049 Hz).
- **The bass's "second note".**
  - It is the wound strings' first longitudinal mode: 969.5 Hz on string 41, whose 21st partial
    is 0.7 Hz away; 1075 Hz on string 38.
  - It comes in through HP3's axial force (gone without it; there with HP2's monopoles too), and
    it is louder than the note in the first second.
  - The real harps have nothing in 0.7-3 kHz above -18 dB.
  - Its loss, `eta_e` = 0.002, is a guess.
- **Fairness.** The references are room recordings and the replica is anechoic. TU Berlin's
  anechoic harp is the fair comparison.

**HP4 is therefore not done.** The radiation is built and checked. The sound needs the string
and finger depth pass first (`docs/strings/HARP_STRING_DEPTH_HANDOFF.md`), then HP2's options
for the body's missing mid/high loss.

## Regenerate

```sh
# the Fig. 2 datasheet (needs pdftoppm)
python scripts/strings/harp_digitize_lecarrou_2010.py --pdf <main>/cache/sources/harp/physics/lecarrou_2010_harp_radiation.pdf
# the config's radiation block
python scripts/strings/harp_build_config.py --sources <main>/cache/sources/harp
# the checks: ~17 min the first time (the BEM, 249 frequencies, ~4 s each on a busy machine),
# cached per microphone after
python scripts/strings/harp_radiation_check.py --sources <main>/cache/sources/harp
# the listening set: ~45 min
python scripts/strings/harp_radiation_listen.py
# the tests: ~75 s
python -m pytest tests/strings/test_harp_radiation.py
```

With `OPENBLAS_NUM_THREADS=4` on a busy machine: threaded BLAS contends, and an LU went from
0.06 s to 3.2 s.
