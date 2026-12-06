# Harp handoff: build the string and finger depth pass (decided 2026-12-05)

Written at the end of the planning session for the depth pass, for a fresh session that builds it.
The prompt to paste is at the end. Read `HARP_STRING_DEPTH_HANDOFF.md` first for the background (what
the user heard, the HP4 measurements); this file supersedes its "The pass, as proposed" section.

## The user's decisions (2026-12-05)

1. **The finger: option C**, a contact simulation of the whole gesture on the modal string (below).
2. **The air loss: Woodhouse & Lynch-Aird 2019 as they computed it**, 2(d+0.2) x the current
   `loss_factor`'s air term.
3. **Gut density: 1320 kg/m3 for every gut string** (Lynch-Aird).

The user's note: other sessions keep the machine busy (until ~4 am on 2026-12-05); runs will be
slower than the handoff's rates. Use `OPENBLAS_NUM_THREADS=4`.

## What the planning session found (correcting the earlier handoff)

### The air loss is twice what the first handoff said, before (d+0.2)
- W&LA 2019 Eq. 11 and Woodhouse 2023 Eq. 6 both print
  eta_air = (rho_a / rho)(2 sqrt2 M + 1) / **M^2**.
- `strings.loss_factor` uses / (2 M^2): Fletcher & Rossing's classical Stokes form. My derivation
  of the boundary-layer loss also gives that, at large M: sqrt2 (rho_a / rho) / M.
- W&LA's plotted model uses the printed form. In W&LA Fig. 2 (rendered at 300 dpi) the dashed eta_air
  line reads:

  | string | read off | printed x (d+0.2) | classical x (d+0.2) |
  |---|---|---|---|
  | 0.50 mm, 1 kHz | ~1.0e-3 | 0.99e-3 | half |
  | 0.50 mm, 20 kHz | ~2e-4 | 2.0e-4 | half |
  | 1.68 mm, 1 kHz | ~7e-4 | 7.2e-4 | half |

  The measured points sit on that line at low frequency.
- **It holds on the Camac.** Le Carrou 2009 Table II, string 31, configuration 2 (all other strings
  damped): the two polarizations decay at 0.57 and 0.54 /s; the sideways one barely moves the
  board. The model's partial 1:

  | air loss | rho 1680 (config) | rho 1320 |
  |---|---|---|
  | now | 0.11 /s | 0.15 /s |
  | x (d+0.2) | 0.26 /s | 0.33 /s |
  | x 2(d+0.2) | 0.52 /s | 0.67 /s |

- String-only partial-1 T60 with 2(d+0.2) (config densities), against the real harps:

  | note | now | x 2(d+0.2) | real |
  |---|---|---|---|
  | B3 | 22.9 s | 7.2 s | 9.6-12.2 s |
  | B5 | 5.6 s | 3.1 s | 2.2-4.9 s |
  | B6 | 2.5 s | 1.6 s | 0.8-2.1 s |
  | E3 | 31 s | 7.9 s | |
  | B1 | 273 s | 61 s | |
  | E1 | 425 s | 81 s | |

  B3 lands short of the real range's top; that is the gut's scatter (W&LA: gut "did not generally
  give measured results as clean"). Relax by ear later, inside physical ranges.
- **Implement:** the air term x 2(d+0.2), d in mm, source "Woodhouse & Lynch-Aird 2019 Eq. 11 as
  printed and as plotted (Fig. 2), with their (d + 0.2) correction; checked on Le Carrou 2009
  Table II string 31". Keep the classical form in the docstring as the derivation.

### Gut density
- Lynch-Aird 2018 Table 1 and 2023 Table 1 measured 24 harp gut strings at 1283-1329 kg/m3:
  - 2018: G2b 1320, G3b/c 1325, G5b/c 1320;
  - 2023: T* and S* 1283-1329.
- The config's gut densities come from Le Carrou 2006 Tab. 7.1 (Bell's values from another harp):
  1180 (strings 26-30), 1340-1360 (16-25), 1470 (11-12), 1680 (31-33), 1780 (13-15).
- Bell's measured tensions (`data/datasheets/bell_1988_fig2_10.csv`, +-15 N) fit 1320 better:
  mean |T - Bell| over 27 gut strings is 14.3 N at 1320 against 29.4 N for the config. For
  example, strings 31-33 at 1680 give 377-406 N, where Bell measured 280-325 N.
- **Implement:** 1320 for every gut string, in `scripts/strings/harp_build_config.py`; the tension
  stays derived.
  - The total tension moves by about -2.6 %.
  - HP3 put the strings' axial springs in the body (the edge spring was refitted to 591 N/rad):
    re-run HP2's and HP3's checks and say if a refit is needed (bring options, the user decides).

### The real attacks (1 ms frames; VCSL, RWC, TU Berlin's anechoic A3 probes)
- **Every real note jumps 15-37 dB within 1 ms.** The release is abrupt.
  - Before the jump comes a **3-6 ms precursor at -30 to -48 dB re peak**: the slipping phase.
  - Nothing sits above the recording's floor earlier. TU Berlin's ff has -41 to -46 dB from 60 ms
    before.
  - The handoff's "peak at 30-75 ms" is level wander after the jump, not a slow rise.
- The model also jumps within 1 ms, out of digital silence (no precursor).
- **The first 30 ms's share above 2 kHz:**

  | note | real f | real mf | model (p = mf = f) |
  |---|---|---|---|
  | B5 | 0.50 (VCSL), 0.40 (RWC) | 0.10 (VCSL), 0.08 (RWC) | 0.03 |
  | B6 | 0.20-0.27 (VCSL), 0.4-0.9 (RWC) | | 0.37 |
  | B3 | ~0 | ~0 | ~0 |

  This is the missing brightness and the missing dynamic timbre.
- The method (scratch scripts, not kept):
  - split HP4's listening files on >= 0.3 s of digital silence (`listen/manifest.json` has the
    order);
  - a 1 ms moving-RMS envelope;
  - the onset at the steepest rise near the first point within 30 dB of the peak;
  - then the envelope at -10 to +50 ms, and the above-2 kHz share in 0-30 ms vs 30-300 ms.
  - Make it a proper script: `scripts/strings/harp_attacks.py`.

### The wound strings
- Savarez's harp brochure: concert-harp bass strings are "wound on steel". The core's construction
  (solid or stranded) isn't published.
- So the core's EI is to be **fitted to measured inharmonicity** (VCSL / RWC / TU Berlin bass notes;
  VCSL B1's B is 5.6e-5 against the model's 9.8e-5). Source:
  `design: optimized (inharmonicity of ...)`.
- That also lowers the first longitudinal mode: c_l^2 = EA / mu, so string 41's 969 Hz becomes
  roughly 850 Hz if the core shrinks to match the EI.
- The longitudinal loss `eta_e` = 0.002 is a guess.
  - The real harps have nothing in 0.7-3 kHz above -18 dB, and the model's mode is +3 dB, so it
    must fall >= 21 dB.
  - A driven resonance scales as 1 / eta, so eta_long >= ~0.025.
  - Fit it to that ceiling (`design: optimized (VCSL / RWC bass ceiling)`), after the core fit
    (the coincidence with partial 21 may vanish).
  - Look for a real longitudinal peak in the bass spectra first.

## The finger: option C (build this)

The whole gesture on the string's two polarizations at the contact patch: the fingertip's bone on a
prescribed path, a viscoelastic pad, friction, a release that emerges.

- **The gesture (the player's controls):**
  - the bone lands on the string (a provisional approach speed, ~0.1 m/s);
  - presses to a small preload;
  - pulls along a direction in the plane across the string for the sticking time;
  - then turns the finger, tilting the skin to gamma over ~10-30 ms (provisional; Chadefaux 2013
    Sec. II.B.1: "the harpist's finger turns around the string").
- **The pad, two layers in series:**
  - **The pulp (slow):** Chadefaux 2013's LE Kelvin-Voigt, F = k delta + c(delta) d(delta)/dt,
    c = c_a exp(c_b delta).
  - **The skin (audio rate):** Wiertlewski & Hayward 2012's ~1 N s/m damper and 0.2 g mass (the
    violin's sourced values, VIOLIN_PLAN.md "Pizzicato" / harmonics); its stiffness is provisional.
  - At audio rates the pulp's damper locks, so the string sees the skin: a landing finger absorbs
    a ringing string (1 N s/m ~ Z0 of a mid string).
- **The contact:**
  - normal: unilateral;
  - tangential: a skin shear spring (provisional ~1 N/mm; source it: Wang & Hayward 2007, J.
    Biomech. 40, cited by Chadefaux 2013);
  - it sticks until |F_t| > mu F_n, then slides;
  - solved implicitly per step (the violin's pluck and bow are the pattern:
    `tutti/strings/violin/engine.py`).
- **The release:**
  - the string slides delta_s along the skin and leaves at the pad's edge (Chadefaux 2013 Fig. 2);
  - the force falls as a step, softened only by the skin's compliance;
  - so the slip time falls as the force rises: dynamic timbre.
- **Skin noise:** the friction modulated by the fingerprint ridges (~0.45 mm, provisional: model
  knowledge, to source). It is an option, **off** until checked against the precursor.
- **The contact patch:** 2 cm along the string, lumped with the raised-cosine spread weights
  (`Modes.spread_weights`).

| Value | Start | Source |
|---|---|---|
| pad stiffness k | 1000 N/m (harpists 260-2600) | Chadefaux 2013 Tables I, V; printed N m^-2, read as N/m (the only reading giving his 1-10 N at mm indentations; Serina et al. 1998 ~1 N/mm agrees) |
| pulp damping c_a, c_b | 650 N s/m, 70 /m | same tables, medians |
| skin at audio rate | 1 N s/m, 0.2 g | Wiertlewski & Hayward 2012 |
| friction mu | 0.97 (0.87-1.0) | Chadefaux 2013 Table II |
| grip at slip, p / mf / f | 2 / 5 / 8 N | 2013 Tables III, V (1.3-8.2 N); mapping provisional |
| slip distance delta_s, p / mf / f | 0.4 / 0.8 / 1.2 mm | 2013 Table V (0.2-1.5); Sec. VI: a longer delta_s goes with louder |
| slip orientation gamma | 45 deg | 2013 Sec. IV.B.1 |
| sticking time | 150 ms chord, 250 ms arpeggio | Chadefaux 2012 Table II (56-431 ms) |
| plucking point | 0.33 L (string 9), 0.35 (16), 0.385 (23, 30); held below | 2012 Fig. 7 |
| contact width | 2 cm | 2012 Sec. IV.A.5 |
| release angle (emerges) | 7-44 deg | 2012 Table VI |

**The engine:**
- The contact window runs on the string's own modes, rigid ends, both polarizations, at 96 kHz,
  from landing to release.
- During the window the string's end force goes into the body drive (`perform`'s `forces`), so the
  precursor and the pull are heard.
- At landing, the string's current state is projected out of the coupled modes (its items set to 0);
  at release the new state is projected in, as `pluck_state` does now.
- Meanwhile the rest of the harp runs as coupled modes. The body's impedance is ~1000 x the
  string's, so the error over ~0.3 s is small: check it (the end's motion during a window).
- Cost (estimated, not measured): 14-40 k steps per pluck at ~50-100 us, so ~1-4 s per pluck.
  Measure it. No Rust without asking.
- New module `tutti/strings/harp/finger.py`. `perform` gets a finger event (land time, gesture).
  `PluckAt` / HP1's `Pluck` stay until the user hears the A/B, then the worse is deleted (the
  user's rule).

**Checks before calling it done:**
- **Chadefaux on string 30:**
  - the release state inside 2012 Fig. 8's (D_tr, V_tr) cloud: D 0.5-8 mm, V 0.2-5 m/s,
    correlated;
  - slip 1.2-6 ms (Table III);
  - kinetic share 15-37 %;
  - an acceleration jump at release.
- **The real attacks per register, p against f (`harp_attacks.py`):**
  - the precursor's level and length;
  - the first 30 ms's share above 2 kHz;
  - partials 2-8;
  - RWC's p-to-f level steps.
  - TU Berlin's anechoic A3 probes are the fair reference for the precursor and the noise.
- A repeated note landing on a ringing string damps it.

## The order

0. **Measurements (no render changes), ~45 min on a busy machine:**
   - `scripts/strings/harp_attacks.py`;
   - bass inharmonicity and longitudinal peaks;
   - RWC's F notes for a pitch glide;
   - B6's coupled decay (3.8 s) against its string's own (2.5 s): probably B5's 2nd partial
     through a shared mode.

   First cache RWC's split notes under `cache/harp/` (the split is ~20 min, once).
1. **Losses and gut density:** string-only checks (seconds), the coupled build (~1 s), targeted
   tests (`test_harp_string.py` + `test_harp_body.py` ~25 s, `test_harp_coupled.py` ~30 s). Update
   the tests that pin the old law / densities. Re-run HP2 / HP3's checks for the axial springs.
2. **The wound strings:** the core's EI fitted, then eta_long to the ceiling.
3. **The finger:** `finger.py` + `tests/strings/test_harp_finger.py` (Chadefaux), then `perform`.
4. **One render batch for 1-3** (all change every render), best after the machine is free:
   - notes per register at p / mf / f against VCSL / RWC / TU Berlin's probes;
   - E1 / E3 / E5 on strings 42 / 28 / 14;
   - a repeated-note phrase (the landing);
   - old against new on B5 / B6.

   -28 LUFS, loudness-matched. ~30-45 min with RWC cached.
5. **Then:**
   - the polarization split: Le Carrou 2009 Table II, string 31, 0.17-0.29 Hz. First from the
     body's sideways coupling; else a direction-dependent stiffness at the neck's bridge pin, fitted
     to Table II (bring it as an option);
   - the glide, if RWC's F notes show one.
6. **After the pass:** HP2's body options (the mid/high loss), HP4's listening again.

Left out on purpose: the string's twist (Chadefaux 2012 Table IV, 7-82 deg; he treats its energy
as negligible); a later option.

Report: the Status section of `docs/strings/HARP_PLAN.md`, and
`reports/strings/harp/depth/README.md` with a listening guide.

## The prompt to paste

```text
Build the Tutti concert pedal harp's string and finger depth pass (decided 2026-12-05).

Work in the worktree D:\Claude Code Projects\Tutti-pedal-harp (branch pedal-harp, not merged).
Read docs/strings/HARP_STRING_DEPTH_BUILD_HANDOFF.md first: the user's decisions (finger option
C, a contact simulation; the air loss x 2(d+0.2) as Woodhouse & Lynch-Aird computed it; gut
density 1320 kg/m3), the findings with their numbers, the finger's form and values, and the order.
Then docs/strings/HARP_STRING_DEPTH_HANDOFF.md for the background, and the code it names
(tutti/strings/harp/strings.py's Pluck / release_state / loss_factor, coupled.py's perform /
pluck_state, the violin's plucking finger in tutti/strings/violin/engine.py).

The machine is busy with other sessions (until ~4 am): runs are slower than the handoff's rates.
Start with step 0 (measurements, no render changes), then steps 1-3, and batch the render of
step 4.

Rules for this session:
- Tool calls: keep them simple. The Bash guard refuses compound commands that mention git or
  chain steps. Write scripts with the Write tool. Commit with simple git commands, one at a time,
  on pedal-harp, with the trailer
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>.
- Python: use the main checkout's interpreter,
  "D:/Claude Code Projects/Tutti Physics Based Instruments/.venv/Scripts/python.exe", with
  PYTHONPATH=<worktree> and WITHOUT -I for module code (with -I the main checkout's tutti, which
  has no harp, is imported). -I is fine only for scratch scripts that insert sys.path (use
  -X utf8 for printing). Set OPENBLAS_NUM_THREADS=4.
- Data: the sources are in the main checkout's git-ignored cache/sources/harp/ (Chadefaux
  2010-2013, Woodhouse 2019 / 2023, Lynch-Aird 2017 / 2018 / 2023 as JATS XML, Le Carrou
  2005-2010, Bell 1987; pdftotext / pdftoppm are on the path) and real instrument samples/
  (VCSL concert harp, RWC harp, Commons harp techniques); TU Berlin's two anechoic A3 probes are
  in cache/sources/harp/references/tu_berlin_2017/probe/.
- Testing and timing: targeted tests only. Estimate run times from measured rates before calling
  anything quick; measure the finger's cost per pluck early.
- Values: every value carries a source. Tag moved values "design: by ear" or
  "design: optimized (...)". Never present invented values as data.
- Changes: the three decisions above are made. Bring sourced options before any other change that
  invalidates renders (a body refit if the tensions demand one, the polarization split's
  mechanism, anything outside the handoff); the user decides. Ask before any Rust port or before
  downloading TU Berlin's audio (ask which subset).
- Listening: at -28 LUFS, loudness-matched. No EQ or filters; relaxing moves physical values
  only. Check against reality (Chadefaux's measured plucks, VCSL / RWC / TU Berlin attacks,
  spectra and decays per register, Le Carrou 2009) before calling a mechanism done. Listening
  files are invented phrases or single notes that isolate the symptom; E1 / E3 / E5 are on
  strings 42 / 28 / 14.
- Reporting: flag diminishing returns and report progress unprompted. Update the Status section
  of docs/strings/HARP_PLAN.md and write reports/strings/harp/depth/README.md with a listening
  guide.
- Files: never run ruff --fix/format on a $VAR file list (explicit lists only); LF line
  endings; encoding="utf-8" in read_text/write_text; no backticks in python -c.
```
