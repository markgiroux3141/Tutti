# The harp's release pass (2026-12-05)

Built from `docs/strings/HARP_DARKER_RICHER_HANDOFF.md` (leads A-D) on the branch `pedal-harp`
(not merged), after the user's verdict on the depth pass: "still too bright; the real harp is
darker, with much richer harmonic content".

**Read first:** "Your calls", then the listening guide.

**In short:**
- **"Darker" was the treble's release, and that is fixed.**
  - The fingertip now has a rounded end: the string goes round it as it leaves, so the force
    fades over ~0.1-0.3 ms instead of stepping.
  - That is a fade against a treble period and still the measured "sudden" release on string 30.
  - B5 and E5 now sit on the real notes' brightness at every dynamic, and p is darker than f.
- **"Richer" is the body's, not the string's.**
  - Under strings 24-31 the body's transfer peaks in the wrong places. Partial 1 of E3 / string 30
    is 20-30 dB too strong against partials 2-8, and the same coupling halves their decays.
  - The fixes are HP2's open body options: your call.

## What changed

| | before (depth pass, d826a7d) | now | source |
|---|---|---|---|
| the release | the string leaves the pad's sharp edge: the force steps to zero | it goes round the fingertip's rounded end (R 1 mm) and leaves when the end falls away | the mechanism: Chadefaux 2012 / 2013 (below); R: `design: optimized` |
| p / mf / f grips | 2 / 5 / 8 N | 3 / 4.5 / 10 N | `design: optimized` (the same fit) |
| p / mf / f slides | 0.4 / 0.8 / 1.2 mm | 0.53 / 0.73 / 1.47 mm | the depth pass's mapping (0.4 mm at 2 N, +0.133 mm a newton) |
| grip per register | one gesture for all strings | unchanged: one gesture | the fit (lead A, below) |

The sharp edge stays reachable as `Pad(tip_radius_m=0)`. It is the limit of the same geometry,
used by the A/B and a test, not an opt-in.

## Lead A: a grip per register

**No source.**
- Chadefaux's trajectories, forces, D and V (2012 JASA, the 2012 thesis, 2013) are all on string
  30.
- His vibratory study at four octaves (strings 9 / 16 / 23 / 30) reports only the plucking
  position (Fig. 7) and the width's cutoff (Table V).
- The thesis's "Perspectives" lists the technique's change across the range as future work: "the
  evolution of the plucking technique with the material, the geometry, or the position of the
  string in the instrument's range" (translated from the French).
- Chadefaux 2020 has strings 24-30 only, with forearm EMG.

**And not needed:**
- **The handoff's release speeds (B6 12.9 m/s) were the ideal pluck's corner speed.** A force F
  released in one step sends the corner off at F / 2 Z0.
  - Chadefaux's kinetic share was ~0.3 on every string (string 30 0.31, B5 0.31, B6 0.34).
  - So the treble's release had the same shape as string 30's. A step is simply brighter against
    a 0.5-1 ms period than against string 30's 7 ms.
- **With the rounded end, one gesture gives RWC's register profile across the treble:**
  - B6 1.8 dB under B5 (RWC M 2.0);
  - E5 3 dB over B5 (RWC M 5.3, VCSL mf 7.0).

## Lead B: the fingertip's rounded end (call 2 (b))

**The mechanism** (`finger.py`):
- The pad is flat for the slide (Chadefaux 2013's d_s, "the initial distance between the
  fingertip and the string"). Then it ends in a circle of radius R tangent to it.
- On the end, the contact is solved in the surface's local frame: the gap is radial, the normal
  turns as the string goes round, and Coulomb friction acts along the local tangent (a 2 x 2
  implicit solve per step; the flat pad's solve is its special case).
- The string leaves when the end falls away from it.

**What happens to the string:**
- Going round, the string slides back toward its rest, so the force falls over the slip's last
  part.
- The fall takes as long as the string needs to cross the end: ~0.25 ms on B5 at p, ~0.1 ms at f.
  - Against B5's 1 ms period that is a fade.
  - Against string 30's 7 ms it is the step Chadefaux filmed: "the string acceleration suddenly
    jumps", detected to ~0.58 ms.
- A weak pluck, whose displacement is not much more than R, gives back most of it: darker and
  quieter. A strong one runs off faster and stays brighter.

**The sources for the mechanism:**
- Chadefaux et al. 2012 (JASA 131, 844), Sec. IV.A.1: the force "reach[es] its maximum at the
  onset of the slipping phase, and then decrease[s] during the slipping phase". Sec. IV.A.3: the
  string's angle "monotonically decreases" over the slip.
- Chadefaux et al. 2013 (JASA 133, 2444): his own slip model has the force falling as the string
  slides back. Table III: D_tr 0.03-7.4 mm for F_max 1-10 N on string 30, so a weak pluck gives
  back nearly all of its displacement. The rounded end does the same.
- Chadefaux et al., IROS 2012 (the robotic finger), Sec. V: of the fingertips molded
  (round-ended cylinder, flat-ended cylinder, plane-parallel), "one particular shape appears to be
  relevant over the three tested: cylindrical with round-fingertip". Fig. 3: 6 / 12 mm, which
  bounds R at 0-6 mm.

**The fit** (`scripts/strings/harp_release_grid.py`, `harp_release_fit.py`;
`grip_grid_a.json`, `grip_grid_b.json`, `real_refs.json`):
- R 1 / 1.5 / 2 / 3 mm x grips 2-10 N, through the box (112 notes) on B6 / B5 / E5 / string 30.
- The cost:
  - the brightness per dynamic (log share above 2 kHz in the first 30 ms, log centroid) against
    VCSL / RWC on B6 / B5 / E5;
  - RWC's p-mf and p-f level steps on all four strings;
  - string 30 must stay inside Chadefaux's D, V and slip ranges.
- Best: R 1 mm, grips 3 / 4 / 10 N (cost 8.25); 3 / 5 / 10 N next (9.26). mf is set at 4.5 N,
  between them, for RWC's median p-to-mf step of 5.5 dB (9 strings: 2.0-9.2 dB).
- R 2 mm gives the best brightness alone (1.74 against 3.25), but its p is 20 dB under f on B6
  (RWC 10 dB).

**Against the real notes** (the listening render, `listen/manifest.json`; hf is the share above
2 kHz in the first 30 ms, the centroid the excerpt's):

| note | dyn | depth pass hf / centroid | now hf / centroid | real hf / centroid |
|---|---|---|---|---|
| B5 (10) | p | 0.45 / 1725 Hz | 0.034 / 1100 Hz | RWC P 0.001 / 992 |
| | mf | 0.44 / 1696 | 0.092 / 1217 | VCSL 0.085 / 1048, RWC M 0.137 / 999 |
| | f | 0.46 / 1728 | 0.269 / 1460 | VCSL 0.417 / 1385, RWC F 0.457 / 1321 |
| E5 (14) | p | 0.40 / 1118 | 0.025 / 700 | RWC P 0.017 / 655 |
| | mf | 0.38 / 1100 | 0.056 / 748 | VCSL 0.025 / 702, RWC M 0.002 / 686 |
| | f | 0.38 / 1103 | 0.183 / 934 | VCSL 0.141 / 783, RWC F 0.034 / 740 |
| B6 (3) | p | 0.46 / 2228 | 0.074 / 1990 | RWC P 0.004 / 1312 |
| | mf | 0.53 / 2271 | 0.208 / 2054 | VCSL 0.057 / 1974, RWC M 0.002 / 2016 |
| | f | 0.62 / 2363 | 0.555 / 2312 | VCSL 0.105 / 2020, RWC F 0.799 / 3208 |

- **B5 and E5 sit on the real notes at every dynamic.** Their brightness moves with the dynamic
  as the real ones do: B5's centroid 1100 -> 1460 Hz against RWC's 992 -> 1321.
  - B5's partial 5 is now -21 / -16 / -11 dB re partial 1 (depth pass: -7; real -23 to -44).
- **B6's centroid matches VCSL and RWC M**, but its first 30 ms stay brighter than theirs at mf
  (0.21 against 0.002-0.06). The real B6s scatter (hf 0.002-0.80).
- **The level steps** (mf - p / f - p, unmatched): now 3.9-6.9 / 11.1-16.5 dB on the seven notes,
  against RWC's 1.3-7.5 / 4.8-16.4. The depth pass gave 8.4-8.8 / 12.5-13.3 everywhere.

**String 30 against Chadefaux** (`tests/strings/test_harp_finger.py`, 13 tests):

| | p | mf | f | Chadefaux |
|---|---|---|---|---|
| D at release | 1.6 mm | 2.6 mm | 6.1 mm | 0.5-8 mm |
| V at release | 1.2 m/s | 1.9 m/s | 4.2 m/s | 0.2-5 m/s, correlated |
| slip | 3.0 ms | 2.7 ms | 2.4 ms | 1.2-6 ms |
| kinetic share (his triangles) | 0.374 | 0.35 | 0.33 | ~15 % to ~37 % |
| the release's last fall | < 0.58 ms | < 0.58 ms | < 0.58 ms | "suddenly jumps" (~0.58 ms) |

- **The kinetic share at p is 0.374.** His "~37 %" is one example point's share (D 7 mm,
  V 5 m/s), rounded. The test now reads it as < 0.375. The fit was not moved to clear it.
- **The treble's releases at p and mf leave mostly moving** (kinetic share 0.44-0.59 on strings
  14 / 10 / 3): the string has rolled most of its displacement back. No treble release has been
  measured, so this is an observation, not a check.
- **Every slip in the harp** (strings 3-45, p-f) is 2.0-4.4 ms.

## The glide check, recomputed

The depth README's "+54 cents" for B5's f release does not reproduce. Recomputed as the
period-mean tension rise from the release's own modes, EA / 8 sum k_n^2 |z_n|^2:

| string | 45 | 28 | 24 | 17 | 10 (B5) | 3 (B6) |
|---|---|---|---|---|---|---|
| depth pass f (README) | +14 | | +6.6 | +10 | +54 | |
| depth pass f (recomputed) | +11 | | +2.2 | +2.1 | +7.3 | +22 |
| now f | +17 | +1.7 | +3.4 | +3.0 | +10 | +29 |
| RWC F at 50 ms | +32 | +14 | +9.6 | +7.1 | +3 | |

- RWC's P notes show +9 to +25 cents at 50 ms on strings 28 / 17 / 14 / 10 too. So the
  measure's noise at 50 ms is ~10-25 cents, and the glide can't separate releases in the treble.
- The model has no glide (call 4). These are estimates for when it does.

## Lead C: E3's purity is the body (no change)

`harp_release_split.py partials` -> `e3_split.json`:

| E3 (28), mf | partials 2-8 (dB re partial 1) |
|---|---|
| ideal point pluck at 0.385 L (the force) | -9, -16, -12, -26, -17, -18, -30 |
| the finger's bridge force | -10, -16, -13, -27, -18, -20, -32 |
| the sound (through the box) | -29, -25, -32, -53, -43, -39, -49 |
| VCSL mf | -19, -2, -9, -13, -42, -19, -34 |
| RWC M | -7, -20, -26, -34, -24, -36, -27 |

- **The string is not it.** The force is the ideal pluck's spectrum: the 2 cm pad cuts nothing
  at E3, as Chadefaux 2012 Table V's cutoffs say.
- **The body and radiation take partials 2-8 down by 8-26 dB against partial 1** (165 Hz, between
  the model's T1 at 149 Hz and A0 at 172 Hz). The real E3s keep them near or above the force's.
- **String 30 shows the same, larger.** RWC's partials 2-4 are +9 to +21 dB over partial 1
  (centroid 400-432 Hz); the model's are 18-23 dB under (centroid 144-149 Hz).
- **B3 (24) is the mirror case:**
  - the model's transfer lifts partial 2 (494 Hz) by +9 dB, to 0 dB re partial 1;
  - the real B3s have it at -12 to -37 dB, under even the ideal force's -9.
- So between 150 and 500 Hz the model's body peaks are where the real harp's aren't. HP2 measured
  the same gap from the body's side:
  - Le Carrou 2007 Fig. 3 has peaks at 200-210 and 300 Hz that the model lacks (10-23 dB low);
  - T1's modal mass is about half the real one, so T1 moves too much (the missing shell).

## Lead D: the middle decays: the air law and the body (no change)

`harp_release_split.py decay` -> `decay_split.json`. Partial 1's T60:

| string | air alone | the body's share alone | coupled (sound) | real |
|---|---|---|---|---|
| 24 (B3) | 7.0 s | 240 s | 6.4 s | RWC 9.7-10.1, VCSL 4.9-9.2 |
| 26 | 7.8 | 110 | 7.5 | (A3 TU Berlin 15-17, a semitone up) |
| 27 | 8.3 | 25 | 6.4 | |
| 28 (E3) | 8.8 | 11 | 4.9 | VCSL / RWC 11-15 |
| 29 | 9.2 | 9.9 | 4.2 | |
| 30 | 9.7 | 27 | 6.9 | |
| 31 | 10.4 | 66 | 8.7 | Le Carrou 2009: 0.54-0.68 /s (10-13 s) |

- **Bending (eta_E) is negligible**: 1900-5900 s.
- **The air law alone is short on gut:** E3 8.8 s against 11-15 s. The decided law's (d + 0.2)
  factor is x1.98 at 1.78 mm. W&LA fitted it on monofilaments and say gut "did not generally"
  follow the law.
- **The body takes partial 1 of strings 27-30 hard** (its share alone 10-27 s), at T1 / A0.
  - The same coupling that lifts partial 1 in C.
  - With T1's mass about half the real one, it is likely too strong.
- **String 31, which the depth pass matched, is 0.79 /s coupled** against Le Carrou's
  0.54-0.68. The depth pass compared his on-harp measurement with the rigid-end value (0.67 /s).
- **Other partials** (n2, n3) lose 27-63 % to the body only where they sit on a board mode:
  24 n2 (494 Hz), 28 n3, 31 n2.

## What doesn't hold

1. **The body under strings 24-31** (C, D):
   - partial 1 too strong against 2-8 at E3 / string 30;
   - B3's partial 2 too strong;
   - partial 1's decay halved on 27-30.

   This is "richer harmonic content": in the middle and low register the model's sound is
   mostly partial 1.
2. **The gut's air loss is short** against VCSL / RWC on 24-30, by up to 1.7x before the body.
3. **B6's first 30 ms are brighter than VCSL / RWC M at mf** (hf 0.21 against
   0.002-0.06). Its centroid matches.
4. **From the depth pass, unchanged:**
   - E1's brightness, which is the body under strings 41-45;
   - Le Carrou's wound-string decays (call 1 there);
   - the polarization split (call 3);
   - no glide (call 4).

## Your calls

1. **The body under strings 24-31** (C + D; HP2's open options B-E, now with the strings'
   numbers). Each refits the body and re-renders everything:
   - (a) **HP2's B, statistical box modes from 181 Hz**, fitted to Le Carrou 2007 Fig. 3's
     200-300 Hz.
     - Cheap.
     - It fills the 200-300 Hz gap, which is under B3's partial 1 and E3's partial 2.
     - It does not touch T1's strength.
   - (b) **HP2's C, the shell** (sides and back as plates).
     - The physical fix for T1's modal mass: about half the real one, from the measured shifts
       of T1 under an added mass and with the holes closed (`reports/strings/harp/hp2/README.md`,
       "What does not hold").
     - A heavier T1 couples less to strings 27-30. That lowers partial 1's boost (C) and its loss
       (D) together.
     - About a day; it refits everything.
   - (c) **HP2's D, the Camac's western red cedar**: +3 dB mid-band mobility. Cheap; not the
     main fault here.
   - (d) **HP2's E, a softer rib by ear.** This relaxes measured values.

   My pick: (b), with (a) after it. T1's mass is the measured fault, and it is the one change that
   addresses C and D at their common root.
2. **The gut's air law** (D):
   - (a) keep the decided x 2(d + 0.2) on gut;
   - (b) decide after the body, since the body now takes ~45 % of E3's partial-1 loss.

   My pick: (b). Taking (d + 0.2) off gut would give E3 17 s on its own, too long once a
   corrected body adds its share.
3. **The depth pass's calls 1 (the wound strings' air law), 3 (the polarization pin) and 4 (the
   glide)** stay open. 2 is done (this pass).

## Listening (`listen/`, -28 LUFS, every excerpt matched on its own)

Rendered 2026-12-05 by `scripts/strings/harp_release_listen.py` (711 s), 48 kHz mono, no file
lowered. The model is HP4's box with the listening mic, anechoic. VCSL and RWC are rooms.
- Every excerpt is matched to -28 LUFS on its own, so the files carry timbre, not level. The
  unmatched level steps are in the tables and the manifest.
- The decays are unchanged by this pass: the release moves the start of the note, not its ring.

**Every file's order:** old p | new p | old mf | new mf | old f | new f | VCSL mf | VCSL f | RWC P |
M | F.
- "old" is the depth pass (sharp edge, grips 2 / 5 / 8 N); "new" is this pass.
- E1 has no VCSL mf. Each excerpt is 3.5-6 s with a gap.

**Order of listening:**
1. `old_new_10_B5.wav`, `old_new_14_E5.wav`, `old_new_3_B6.wav`: what the pass changed.
2. `old_new_38_B1.wav`, `old_new_42_E1.wav`, `old_new_24_B3.wav`: the smaller change below the
   treble.
3. `old_new_28_E3.wav`: no change. It is the body's: "richer".

| file | centroid old (p-f) | new (p / mf / f) | real | mf - p / f - p new | RWC M - P / F - P |
|---|---|---|---|---|---|
| `old_new_10_B5` | 1696-1728 Hz | 1100 / 1217 / 1460 | 992-1385 | 5.1 / 13.8 dB | 1.3 / 12.9 |
| `old_new_14_E5` | 1100-1118 | 700 / 748 / 934 | 655-783 | 4.6 / 12.8 | 5.3 / 11.8 |
| `old_new_3_B6` | 2228-2363 | 1990 / 2054 / 2312 | 1312-3208 | 6.9 / 16.5 | 2.9 / 11.0 |
| `old_new_38_B1` | 533-544 | 339 / 395 / 492 | 189-270 | 4.4 / 12.4 | 7.5 / 16.4 |
| `old_new_42_E1` | 592-717 | 499 / 386 / 614 | 225-311 | 4.3 / 12.3 | 6.8 / 14.3 |
| `old_new_24_B3` | 450-455 | 381 / 408 / 443 | 249-275 | 4.1 / 11.9 | 1.9 / 4.8 |
| `old_new_28_E3` | 167 | 166-167 | 181-402 | 3.9 / 11.1 | 2.8 / 8.1 |

**Listen for:**
- **The treble (B5, E5, B6):**
  - new against old: darker and rounder, with less "pick";
  - p now darker than f, not only quieter;
  - whether new p / mf sit with VCSL mf and RWC P / M, and new f with VCSL f / RWC F;
  - whether the attack now sounds too padded (the rounded end's risk) or still has the real
    notes' definition.
- **B1, E1:**
  - the centroid falls ~30 % at p / mf (fewer upper partials at the attack);
  - E1's remaining brightness against the real is the body's (depth pass "What doesn't hold" 2);
  - the partial 1 that rings 80 s under the tail is unchanged.
- **B3:** a little darker, but partial 2 still level with partial 1 (the body's +9 dB at 494 Hz).
  The real B3s are nearly pure partial 1.
- **E3:** old and new are the same. Against VCSL / RWC F the model lacks partials 2-5 (the real
  notes' "richness") and rings half as long. Both are the body's: "Your calls" 1.

## Files

- `grip_grid_a.json`, `grip_grid_b.json`: the R x grip grid. `real_refs.json`: the real notes,
  measured the same way.
- `e3_split.json`, `decay_split.json`: leads C and D.
- `listen/`: the listening set (`manifest.json` has every excerpt's measures, the releases and
  the unmatched level steps).
- Scripts: `scripts/strings/harp_release_grid.py`, `harp_release_fit.py`,
  `harp_release_split.py`, `harp_release_listen.py`.
