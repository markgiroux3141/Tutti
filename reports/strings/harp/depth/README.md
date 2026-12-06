# The harp's string and finger depth pass (2026-12-05)

Built from `docs/strings/HARP_STRING_DEPTH_BUILD_HANDOFF.md` on the branch `pedal-harp` (not
merged). The user's decisions: the finger as a contact simulation (option C); the air loss as
Woodhouse & Lynch-Aird printed it, x 2(d + 0.2); gut at 1320 kg/m3.

**Read first:** "Your calls" (four options), then the listening guide.

## What changed

| | before (HP4) | now | source |
|---|---|---|---|
| air loss | the classical law | W&LA 2019 Eq. 11 as printed (/M^2, twice the classical), x (d + 0.2 mm) | the decision; W&LA 2019 |
| gut density | 1340 / 1180 by string | 1320 everywhere | the decision; Lynch-Aird 2018 / 2023 |
| wound strings' core | Bell's core / overall ratio | that x 0.836 | design: optimized (the measured inharmonicity, below) |
| wound strings' longitudinal loss | eta_e 2e-3 (a guess) | eta_long 0.01, the axial force only | design: optimized (the real ceiling, below) |
| the pluck | HP1's force fade (3 ms) | `finger.py`: the fingertip on the string, `FingerAt` in `perform` | the decision; Chadefaux 2012 / 2013 |

`PluckAt` and HP1's `Pluck` stay until you've heard the A/B (then the worse goes).

## Step 0: the measurements (no render changes)

`scripts/strings/harp_attacks.py` -> `attacks.json`; `scripts/strings/harp_depth_measure.py` ->
`measure_*.json`.

- **The real attacks** (VCSL, RWC 192 Horngacher, TU Berlin's anechoic A3):
  - a precursor of 4-14 ms at -31 to -52 dB re the peak (TU Berlin pp: 6 ms at -62 dB);
  - the attack rises 10-40 dB within 1 ms;
  - the share above 2 kHz in the first 30 ms is ~0 in the bass and middle, 0.02-0.14 at E5,
    and moves with the dynamic in the treble (B5: RWC P 0.001, F 0.46).
- **The bass inharmonicity** is 0.36-0.90 of the model's (median 0.49) on strings 34-45: the
  wound strings' cores were too stiff.
- **No real longitudinal peak** follows the bass strings. The off-series peaks sit at
  sympathetic strings' pitches or hum, at -40 to -72 dB re the strongest partial on strings
  34-40 (-15 to -40 dB on 41-45).
- **The glide (RWC F):**
  - string 45: +32 cents at 50 ms, falling to +12 at 0.4 s;
  - 28: +14; 24: +10; 17: +7; B5: +3;
  - the P notes stay at ~0.
- **B6's 3.8 s decay** is not B5's partial through a shared mode. String 3's own coupled
  partial decays in 2.0 s. The rest is sympathetic tails starting 50-80 dB down (string 34's
  21st partial, 9.8 s).

## Step 1: the losses and the gut density

- **Tension:** the total falls 2.6 % (10861 N). The gut strings' mean distance from Bell's
  measured tensions falls from 29 to 14 N.
- **Partial 1's T60, string alone:**

  | B6 | B5 | E5 | B3 | E3 | B1 | E1 |
  |---|---|---|---|---|---|---|
  | 1.6 s | 3.1 s | 4.0 s | 7.0 s | 8.8 s | 61 s | 81 s |

  - B5 and B6 now sit inside the real ranges (2.2-4.9 s and 0.8-2.1 s); HP4 had them 2-4x
    long.
  - B3 lands short of its real 9.6-12.2 s, as the handoff expected. W&LA say gut "did not
    generally" follow the law: the gut's scatter.
- **Le Carrou 2009, string 31's decay:** 0.67 /s against 0.68 measured. The test that
  expected it to fail now passes.
- **Le Carrou 2009's sympathetic decays on the wound strings are too fast** (two tests now
  strict xfails), by the wound strings' air law:

  | wound strings' air law | 31-38 | 31-42 |
  |---|---|---|
  | measured | 0.21-0.22 /s | 0.10-0.11 /s |
  | a, decided: x 2(d + 0.2) | 0.35 | 0.20 |
  | b, printed law without (d + 0.2) | 0.26 | 0.11 |
  | c, the old classical | 0.23 | 0.083 |

  W&LA fitted (d + 0.2) on monofilaments and call metal-wound strings "outside the scope".
  "Your calls" 1.

## Step 2: the wound strings

- **The core:** an effective solid core 0.836 x Bell's ratio, the fourth root of the median
  B ratio. String 38's B is now 4.8e-5 (RWC 4.5-4.8e-5, VCSL 5.5e-5).
  - The body moves by less than a refit's worth: T1 149.4 -> 148.6 Hz, A0 172.4 -> 172.0 Hz
    (measured 152 / 169). No refit.
- **eta_long** (`scripts/strings/harp_eta_long_scan.py` -> `eta_long_scan.txt`):
  - the smallest scanned value that keeps the first longitudinal peak under the real ceiling;
  - at eta 2e-3 (HP4) string 38's peak was at -27 dB and 41-45's at -7 to -16 dB: the
    "second note" you heard;
  - at 0.01: 34 at -74, 38 at -63, 41 / 42 / 45 at -45 / -43 / -31 dB;
  - the body keeps eta_e for its axial springs (no refit).
- **The bass attack's brightness is not the axial force's:** it is there without it.
  "What doesn't hold".

## Step 3: the finger (`tutti/strings/harp/finger.py`)

- **The string:** its own modes on rigid ends, both polarizations, stepped exactly at 96 kHz.
- **The fingertip:**
  - Chadefaux 2013's pulp (model LE);
  - in series with it, Wiertlewski & Hayward's skin (a 1 N s/m damper, 0.2 g);
  - unilateral contact with Coulomb stick / slip (mu 0.97).
- **The gesture:**
  - it lands, pulls and turns at the grip (the force as the hand feels it, low-passed 10 ms);
  - it slides 0.4 / 0.8 / 1.2 mm (p / mf / f) and the string leaves at the pad's edge.
- **In `perform`:** `FingerAt(t, string, gesture)` takes the string out of the coupled modes
  when the finger lands, drives the body with its end forces and puts its state back at the
  release.

**Against Chadefaux on string 30** (`tests/strings/test_harp_finger.py`, 11 tests, ~25 s):

| | p | mf | f | Chadefaux |
|---|---|---|---|---|
| D at release | 1.2 mm | 3.2 mm | 5.1 mm | 0.5-8 mm |
| V at release | 0.83 m/s | 2.1 m/s | 3.4 m/s | 0.2-5 m/s, correlated with D |
| slip | 2.6 ms | 2.3 ms | 2.2 ms | 1.2-6 ms |
| kinetic share (his triangles) | 0.32 | 0.31 | 0.31 | 0.15-0.37 |
| polarization | 40 deg | 39 deg | 39 deg | the slip ~45 deg |

- The release is sudden: the force falls from most of its value in one step.
- A finger landing on a ringing string takes up 93-96 % of its energy.
- The board under the finger moves < 1 % of the string, so the rigid end holds.
- The release's state survives the hand-back (2 %).
- Cost: ~0.8 s a pluck (52 us a step; the handoff guessed 1-4 s). No Rust needed.

**Against the real attacks** (`scripts/strings/harp_finger_screen.py` -> `finger_screen.json`),
the share above 2 kHz:

| note | model 0-30 ms (p / mf / f) | real 0-30 ms | model 30-300 ms | real 30-300 ms |
|---|---|---|---|---|
| E1 (42) | 0.39 / 0.39 / 0.18 | 0.000-0.12 | 0.04-0.09 | 0.000 |
| B1 (38) | 0.006 / 0.006 / 0.003 | 0.000-0.004 | 0.006-0.008 | 0.000 |
| E3 (28) | 0.001 | 0.000-0.003 | 0.000 | 0.000-0.002 |
| B3 (24) | 0.055 / 0.022 / 0.021 | 0.000-0.005 | 0.006-0.012 | 0.000-0.001 |
| E5 (14) | 0.22 / 0.38 / 0.38 | 0.002-0.14 | 0.22-0.32 | 0.002-0.014 |
| B5 (10) | 0.21 / 0.44 / 0.46 | P 0.001, M 0.14, F 0.46 (VCSL mf 0.085, f 0.42) | 0.25-0.38 | 0.004-0.51 |
| B6 (3) | 0.23 / 0.53 / 0.62 | 0.002-0.80 | 0.14-0.28 | 0.04-0.75 |

The p-to-f level steps: model 13-14 dB; RWC 5-17 dB.

## What doesn't hold

1. **The treble is too bright at p and mf, and its brightness doesn't move with the dynamic.**
   - The release is a step: the force falls to zero as the string leaves the pad, so the
     string's velocity jumps by F / 2 Z0. That is huge on a thin string: B5 at f leaves at
     13.9 m/s.
   - A step scales with the force, so p is f quieter, not darker.
   - No value inside the finger moves it: slide, turn, skin, shear, width and mass all give
     0.13-0.15 on string 10, against HP1's fade at 0.02.
   - Chadefaux's own model releases the same way. His parametric study finds the centroid
     moving ~6 % of f0 with the dynamic.
   - **The glide confirms it independently.** The tension's rise implied by the finger's f
     release gives:

     | | 45 | 24 | 17 | 10 |
     |---|---|---|---|---|
     | model (cents) | +14 | +6.6 | +10 | +54 |
     | RWC F (cents) | +32 | +9.6 | +7.1 | +3 |

     The middle matches; B5's release carries ~18x too much slope energy.
   - "Your calls" 2.
2. **E1 (strings 41-45) is too bright, and the body is why.**
   - The string's end force has 0.3 % above 2 kHz, like string 38's 0.5 %; the sound has
     40-80 %.
   - The body's transfer under string 42 rises 62 dB from 30-60 Hz to 1-2 kHz (under string
     38, 53 dB), and its admittance there is mass-like (HP2's xfail against Bell Fig. 7.22).
   - HP2's body options (the handoff's step 6).
3. **Le Carrou's sympathetic decays on the wound strings:** "Your calls" 1.
4. **The polarization split:** the body's sideways coupling gives string 31 0.05 Hz on partial
   1 and 0.12 Hz on partial 2; Le Carrou measured 0.17-0.29 Hz. "Your calls" 3.
5. **No glide:** the model is linear in the transverse motion. "Your calls" 4.

## Your calls

1. **The wound strings' air law:**
   - (a) keep the decided x 2(d + 0.2) everywhere: Le Carrou's wound-string decays ~1.7x too
     fast;
   - (b) the printed law without (d + 0.2) on the wound strings only: 0.26 / 0.11 against the
     measured 0.21 / 0.10. W&LA put metal-wound strings outside the (d + 0.2) fit.
   - Both change the bass decays only.
2. **The treble release** (the finger's last ~ms). Options:
   - (a) keep the step: it is Chadefaux's model and matches him on string 30;
   - (b) a pad edge that fades the force during the slip: the string rolls over the pad's
     rounded edge, so the normal force falls over the last part of the slide;
     - a slower slide (p) fades over longer, which darkens p more than f;
     - a new value, the edge's width, would be fitted to two real checks at once: the treble's
       brightness per dynamic (RWC / VCSL B5, E5, B6) and RWC F's glide;
     - string 30 must stay inside Chadefaux's ranges;
   - (c) the string's tension modulation at f (Kirchhoff-Carrier, below); it brightens f but
     doesn't darken p.

   My pick: (b), because two independent real measurements point at the same excess.
3. **The polarization split:** the handoff's option, a direction-dependent stiffness at the
   neck's bridge pin, fitted to Le Carrou 2009 Table II (0.17-0.29 Hz on string 31). It moves
   every note's decay into two stages (beats).
4. **The glide:** the mean tension's rise from the string's own stretch, per piece (the stretch
   `_axial` already computes). The glide estimates above come from it. Do it after 2, since the
   treble's glide depends on the release.

## Listening (`listen/`, -28 LUFS, every excerpt matched on its own)

Rendered 2026-12-05 04:05-04:14 by `scripts/strings/harp_depth_listen.py` (537 s), 48 kHz mono,
peaks -2.5 to -9.6 dBFS. Every excerpt is matched to -28 LUFS on its own, so the real level steps
are in the tables, not in the files. The model is the rigid box (HP4's C), with a mic 2.1 m in
front and anechoic. VCSL and RWC are rooms, and TU Berlin is anechoic. "hf" is the share above
2 kHz in the first 30 ms. T60 is partial 1's.

**Order of listening:**
1. `old_new_10_B5.wav`, then `old_new_3_B6.wav`: what the pass changed.
2. The six notes, low to high.
3. `notes_26_A3.wav`.
4. `repeated.wav`.

### `old_new_10_B5.wav`, `old_new_3_B6.wav` (14 s each)

Order: HP4 mf (before) | depth pass finger mf | VCSL mf | RWC M.

| | HP4 | depth pass | VCSL mf | RWC M |
|---|---|---|---|---|
| B5 T60 | 4.9 s | 2.8 s | 2.3 s | 2.2 s |
| B5 centroid | 1059 Hz | 2561 Hz | 1048 Hz | 999 Hz |
| B5 hf | 0.04 | 0.44 | 0.09 | 0.14 |
| B6 T60 | 3.8 s | 1.6 s | 1.6 s | (n/a) |
| B6 centroid | 2009 Hz | 2934 Hz | 1974 Hz | 2016 Hz |
| B6 hf | 0.23 | 0.53 | 0.06 | 0.002 |

- **Better:**
  - The decays are now the real ones. The air law took HP4's "bell tones" ringing out.
  - The pluck has a fingered start instead of HP1's fade.
- **Worse:**
  - The steady tone is now brighter than real: B5's centroid is 2.5x the real one, where HP4's
    matched it.
  - Partial 5 on B5 sits at -2.5 dB, against -44 dB real.
  - It is the step release of "What doesn't hold" 1, which call 2 (b) addresses.
- **Listen for:**
  - the brighter, harder ring of the depth pass;
  - whether its shorter ring sounds like the real ones.

### The notes: `notes_<string>_<note>.wav`

Order in each file: finger p | mf | f | VCSL (mf), f | RWC P | M | F. E1 has no VCSL mf.

| note (string) | T60 model / real | centroid model p-f / real | hf model p-f / real | f-p model / RWC |
|---|---|---|---|---|
| E1 (42) | 79 s / 16-40 s | 668-1047 / 225-311 Hz | 0.18-0.39 / 0.00-0.12 | 13.5 / 14.3 dB |
| B1 (38) | 51 s / 33-56 s | 526-528 / 189-270 Hz | 0.003-0.006 / 0.000-0.004 | 12.9 / 16.4 dB |
| E3 (28) | 6.7 s / 11-15 s | 167-168 / 181-402 Hz | 0.001 / 0.000-0.003 | 12.7 / 8.1 dB |
| B3 (24) | 7.0 s / 4.9-10 s | 512-521 / 249-275 Hz | 0.02-0.06 / 0.000-0.005 | 13.1 / 4.8 dB |
| E5 (14) | 4.1 s / 2.2-7.1 s | 1411-1639 / 655-783 Hz | 0.22-0.38 / 0.002-0.14 | 13.2 / 11.8 dB |
| B5 (10) | 2.8 s / 2.2-4.3 s | 2325-2643 / 992-1385 Hz | 0.21-0.46 / 0.001-0.46 | 13.4 / 12.9 dB |
| B6 (3) | 1.6 s / 1.2-1.6 s | 2504-3212 / 1312-3208 Hz | 0.23-0.62 / 0.002-0.80 | 13.9 / 11.0 dB |

What each file shows:
- **E1:**
  - The body's brightness ("What doesn't hold" 2). The fundamental is weak in the real E1s too,
    where partial 5 leads; here partial 4 leads. But the click above 2 kHz is too strong.
  - Partial 1 rings 2-5x too long. It is at -43 dB, so you hear it as a faint hum under the
    tail.
  - p is brighter than f at the attack (0.39 against 0.18). It is unexplained, and the next
    pass looks at it.
- **B1:** the closest note. The decays are inside the real spread. The centroid is ~2x real,
  carried by partials 4-6.
- **E3, new:**
  - The tone is too pure: partials 2-8 at -25 to -53 dB, against -4 to -37 dB real.
  - It decays ~2x too fast.
  - It hardly changes from p to f, where RWC's centroid moves from 181 to 313 Hz.
  - B3 is short against RWC too, and A3 against TU Berlin. Le Carrou's Camac (string 31)
    matches the decided law, so this is either a different harp's decay or the body's share.
    The two are not separated yet.
- **B3:** partial 2 is level with 1, against -16 to -37 dB real, so it is too bright in its
  partials. Its 7.0 s decay is under RWC's 9.7-10.1 s and inside VCSL's 4.9-9.2 s.
- **E5, B5, B6:** the treble release.
  - The model is too bright at p and mf.
  - At f, B5 and B6 land inside the real cloud. RWC F is as bright as the model.
  - Decays are inside the real range.
- **Level steps, f against p:** the model gives 13-14 dB on every string. RWC gives 5-16 dB, and
  less in the middle register.
- **Precursor:** at mf and f the model has the finger's pull before the note, 20-28 ms at
  -48 to -57 dB. The real ones are 4-14 ms at -31 to -46 dB, when they show one at all. It
  should be inaudible in both.

### `notes_26_A3.wav` (18 s)

Order: finger p | f | TU Berlin pp | ff. String 26 is tuned up 100 cents, the pedal as a
tension.
- **Model:** T60 7.1 s; partials 2-8 at -13 to -32 dB; hf 0.03-0.09.
- **TU Berlin:** T60 15-17 s; -9 to -53 dB; hf 0.000-0.004.
- Same story as E3: the model decays faster and is brighter above partial 5.
- TU's pp to ff is 25.6 dB, against the model's p to f of 12.9 dB. The dynamics differ (pp/ff
  against p/f), so this is not a fault.

### `repeated.wav` (7.5 s, invented)

B3 x 4 at 0.45 s (mf), E5 x 4 at 0.3 s (mf), E1 x 3 at 0.6 s (f).
- Each finger lands on the ringing string and damps it, then pulls, turns and releases.
- The finger stays on 112-187 ms.
- Release speeds vary from note to note because the string under the finger is still moving.
  E1's three releases are 0.78-1.58 m/s at similar displacements.
- **Listen for:**
  - the damping on landing: no doubled note, no click as the finger lands;
  - the repeated notes' evenness.

### `landing.wav` (after the user's listening, 2026-12-05)

The user heard the finger touch the string before the note, which the real recordings don't
have.
- The landing was the cause: at 0.1 m/s (`provisional`) it was a click 39 dB under the note,
  mostly above 500 Hz. Nothing masks it, because it comes ~150 ms before the note.
- The finger is now placed at 4 mm/s (harp technique's "placing"; `design: by ear`). The click
  is 67 dB under the note, and the pull is unchanged (-52 dB, below 500 Hz).
- Chadefaux's checks on string 30 are unchanged (11 tests pass).

The file's order: B3 struck | B3 placed | B5 struck | B5 placed. All the other files in
`listen/` still have the struck landing.

### What the render adds to "What doesn't hold"

- **6. The middle gut strings decay ~1.5-2x faster than the recordings:** E3 against VCSL / RWC,
  B3 against RWC, A3 against TU Berlin,
  while string 31 matches Le Carrou's Camac.
  - The cause is not separated: the decided air law, the body's share, or a different harp.
  - Next, measure string 28's decay split (string, air, body) against Le Carrou before any
    change.
- **7. E3 is too pure.** Its upper partials are 10-30 dB under real at every dynamic.
  - Not yet traced to the string's force or to the body's transfer.
  - Next, string 28's end force, then the pluck point and the pad's width.
- **8. E1's partial 1 rings 79 s** (real 16-40 s), and its attack is brighter at p than at f.
- **Treble:** the depth pass is brighter than HP4 on B5 and B6. Call 2 (b) is the fix to try
  first, before HP2's body options.

## Files

- `attacks.json`, `measure_bass.json`, `measure_glide.json`, `measure_b6.json`,
  `measure_core_fit.json`: step 0.
- `eta_long_scan.txt`: step 2b.
- `finger_screen.json`: step 3's screening.
- `listen/`: step 4 (manifest.json has every excerpt's measures and level steps).
