# The tone: what is still different, and the levers (2026-12-05)

The handoff was `docs/strings/HARP_TONE_HANDOFF.md`. Nothing in the model is changed: every
candidate below is an in-memory variant (`scripts/strings/harp_tone_probe.py`, `VARIANTS`),
measured with the reference analyser against TU Berlin (anechoic, microphone 2), RWC and VCSL,
then put in a listening set. Four of them change many notes, so they come to you as options.

## Step 0: the adopted model, re-measured

The model's 141 reference notes were re-rendered with the loud window, the pluck at 0.47 and the
5 mm end. They were rendered with `OPENBLAS_NUM_THREADS=2` and run through the atlas, spectra and
timbre scripts. The new tables are `step0.json` (`scripts/strings/harp_tone_table.py`) and
`../timbre/timbre.json`. Register medians follow, as TU / RWC / VCSL against **the model**.

| register, dyn | 0.8-3 kHz at onset (%) | centroid at onset (Hz) | roll-off (dB/oct) | partial 2 re 1 at onset (dB) | partial 1 late decay (/s) | glide (cents) | B, ref / model |
|---|---|---|---|---|---|---|---|
| upper-middle f | 3.6 / 3.9 / 7.8 against **4.0** | 570 / 613 / 569 against **575** | -14.6 / -13.9 / -13.7 against **-11.9** | -17 / -22 / -17 against **-25** | 0.62 / - / 0.82 against **1.4** | 4.3 / 4.9 / 2.7 against **1.4** | 1.5 / 2.0 / 0.8 |
| middle f | 0.6 / 0.8 / 2.9 against **1.8** | 275 / 271 / 331 against **299** | -12.5 / -11.1 / -10.8 against **-11.5** | -23 / -23 / -11 against **-28** | 0.49 / - / 0.69 against **0.99** | 5.9 / 8.6 / 4.7 against **1.5** | 1.8 / 2.3 / 2.1 |
| low middle f | 2.7 / 2.7 / 7.2 against **0.3** | 294 / 273 / 328 against **189** | -7.0 / -7.1 / -8.8 against **-12.4** | +6 / +11 / +2 against **-16** | 0.59 / - / 0.45 against **0.79** | 9.6 / 9.2 / 7.3 against **1.1** | 1.7 / 2.0 / 2.6 |
| wound f | 0.1 / 0.1 / 0.9 against **6.2** | 241 / 246 / 300 against **298** | 0.8 / 0 / 2.7 against **0.1** | +9 / +7 / +8 against **+18** | 0.18 / - / 0.28 against **0.14** | 13.8 / 11.7 / 5.4 against **4.2** | 1.0 / 1.2 / 1.2 |
| upper-middle p | 8.3 / 0.9 / 3.4 against **2.1** | 578 / 529 / 521 against **499** | -11.5 / -11.8 / -14.1 against **-11.2** | -17 / -28 / -21 against **-30** | - / - / 0.89 against **1.15** | ~0 against **0** | 1.7 / 2.0 / 1.2 |
| middle p | 3.1 / 0 / 1.7 against **0.1** | 282 / 249 / 306 against **250** | -6.8 / -14.8 / -11.1 against **-12.8** | -19 / -41 / -17 against **-35** | 0.08 / 0.41 / 0.65 against **0.97** | ~0 against **0** | 2.9 / 2.3 / 2.2 |
| low middle p | 0 / 0.6 / 3.5 against **0** | 221 / 225 / 325 against **161** | -8.1 / -11.4 / -8.8 against **-16.1** | +8 / +5 / -5 against **-20** | 0.28 / 0.30 / 0.28 against **0.76** | ~0.6 against **0.1** | 1.8 / 2.4 / 2.6 |
| wound p | 0 / 0.1 / 0.4 against **1.6** | 235 / 229 / 257 against **211** | -11.4 / -8.7 / -7.8 against **-3.7** | - / +14 / 0 against **+11** | - / 0.09 / 0.01 against **0.13** | ~1 against **0.4** | 1.3 / 1.0 / 1.0 |

The model's f is 9-16 dB under TU's ff from the upper-middle down (the low middle 3 dB). Its p is
up to 11 dB over TU's pp, which is a softer dynamic than our p. The top and upper registers are
unchanged from the release pass and stay close.

**Ranked by size times audibility:**

1. **The low middle (strings 28-33) is now too pure and dark, not nasal.** Partial 1 carries the
   note. Partial 2 sits 16-20 dB under it, where the references have it 2-11 dB over. The
   centroid is ~100 Hz low and the roll-off 4-8 dB/oct too steep. The 5 mm end and 0.47 darkened
   this register further.
2. **The f plucks are small from the upper-middle down,** and the gut is soft. The glide is 1-4 c
   against 5-14. B is 1.5-2.9x the model's on every gut register, while the wound strings agree.
3. **The wound strings' onset:** 6 % of the energy in 0.8-3 kHz at f against 0.1-0.9 %. It is
   a click of the longitudinal modes (below).
4. **The late decays are fast** in the upper-middle, middle and low middle (1.0-1.4 /s and
   0.76-0.79 /s against 0.3-0.8).
5. **The fingertip end at p against Chadefaux** (unchanged since the adoption).

**What closed:** the "nasal" excess in the upper-middle and middle. The centroid, the 0.8-3 kHz
share, the roll-off and the even-partial dip are all inside the references' spread at both
dynamics. The adopted pluck did its job there.

## 1. The wound strings' brightness: an artefact, found (`probes/wound*.json`, `probes/middle_axial.json`)

**The cause.** E1's first 50 ms at f is dominated by 1523 Hz, its strongest peak. That is the
steel core's 2nd longitudinal mode; the 1st and 3rd sit at 761 / 2284 Hz. The model leaves the
axial force out over the finger's window ("the contact holds it near its static stretch"). It
then starts it at the release from zero. Both the stretch term and the longitudinal modes'
drive step from 0 to their full value in one sample, which rings the longitudinal modes and
clicks the board. Physically the string's shape, and so its stretch, is continuous through the
release. The stretch builds over the ~150 ms pull, slowly against the longitudinal modes' ~1 ms.

**The candidate, `axial_cont`** (`harp_tone_probe._axial_continuous`), has two parts:
1. The longitudinal modes start each piece in static equilibrium with the stretch, so only
   G_j - G_j(0) drives the dynamic part.
2. The stretch's force ramps up over the finger's window as (|end force| / |end force at
   release|)^2: quasi-static, the stretch quadratic and the end force linear in the
   displacement.

| note | measure | model | axial off | **axial_cont** | + wound eta_E x 10 | TU / RWC / VCSL |
|---|---|---|---|---|---|---|
| E1 f | 0.8-3 kHz at onset; 50-200 ms | 72 %; 5.3 % | 4.2; 3.0 | **7.7; 3.7** | 5.7; 2.1 | 0.06 / 0 / 0.35; ≤ 0.4 |
| E1 f | centroid at onset | 1170 Hz | 283 | **334** | 310 | 270 / 255 / 300 |
| E1 p | 0.8-3 kHz at onset; centroid | 55 %; 930 Hz | 1.0; 203 | **1.1; 206** | 0.8; 203 | 0-0.2; 256-282 |
| B1 f | 0.8-3 kHz at onset | 1.7 % | 2.1 | 1.9 | 1.8 | 0.18-0.89 |
| E2 f / p | centroid | 180 / 185 | - | 179 / 184 | 179 / 184 | 258-315 / 255-301 |
| gut 17 / 25 / 30 | every measure | | | **unchanged (within 0.1 %)** | | |

- It removes ~90 % of the excess and keeps the axial force: the phantoms and the 2f stretch
  stay, which the depth pass fitted against RWC / VCSL.
- The rest (E1's 50-200 ms: steady off-series peaks at 929 / 1242 / 1511 Hz) responds to the
  wound strings' eta_E. The config's 2e-3 is marked "a guess to be moved by ear". 0.02 is inside
  Woodhouse & Lynch-Aird 2019's polymers (0.02-0.04), and the wrap's friction adds to the steel's.
- Not the levers: the body's loss, the free-field radiation, plucking at 0.25 and a 10 mm end
  move it less or the wrong way (`probes/wound.json`).
- Left: E2-B1 are darker than the references (180 against 255-315 Hz). The depth pass's call 1,
  the wound strings' air law, is still open.
- The depth pass fitted eta_long (0.01) with the click present. Once the click goes, eta_long
  should be re-checked against RWC / VCSL's off-series ceiling (cheap: `harp_eta_long_scan.py`).

## 2. The low middle: the position and the body (`probes/low_middle*.json`)

The references' onset combs put the pluck at 0.16-0.27 on strings 28-33 on all three harps (the
reference analysis). The model plucks at 0.45. A pluck at the references' ~0.24 makes partial 2
of the string's force only ~3 dB under partial 1. The model at 0.25 still sounds it 12-15 dB
under, so the body takes ~13 dB off partial 2 against partial 1, where the real harps add ~8.
Partial 1 of strings 28-31 sits on T1 / A0 (152 / 169 Hz). HP2's T1 has about half the real
modal mass (the shell README).

| note | measure | model | 0.25 | 0.25 + rib x 2 | board x 1.3 | refs |
|---|---|---|---|---|---|---|
| A#2 (32) f | partial 1 re max; 0.8-3 kHz | -0.2 dB; 4.8 % | **-8.9; 1.4** | -7.0; 5.7 | -10.2; 1.8 | -10 to -16; 0.4-5.5 |
| C#3 (30) f | partial 2 re max; centroid | -27; 144 Hz | -15; 150 | **0; 244** | 0; 257 | -3.5 / -7.4; 397-475 |
| C#3 (30) p | partial 2 re max; centroid | -31; 139 | -19; 140 | **0; 195** | -2; 181 | 0; 382 |
| E3 (28) f | partial 2 re max; centroid | -36; 168 | -24; 168 | -24; 166 | -25; 174 | -2 to -7; 263-418 |
| all | partial 1's late decay | 0.5-0.8 /s | unchanged | unchanged | ~-0.1 | 0.3-0.5 |

- **The position alone** (0.25 on strings 28-33, from the references' combs) fixes A#2 and
  half-fixes C#3. It is a finger value and changes six strings.
- **The body** (rib or thickness: HP2's options) has the authority on C#3. Both change every note
  on the harp and the T1 / A0 fit. Nothing tried moves E3, whose partial 1 sits on A0.
- **The late decay** belongs to the depth pass's call 3, the polarization split (a pin at the
  neck). HP3's replay shows the 0.15 /s string-31 component is the string's own second
  polarization (123.78 Hz), which the model doesn't have. It is a build.

## 3. The gut's stiffness and the f pluck (`probes/gut_E.json`, `probes/f_pluck.json`)

**A source for the gut's E.** Woodhouse & Lynch-Aird 2019 (Acta Acust. 105, p. 520) fit their
measured harp gut with "fixed values E' = 6 GPa, eta_E = 0.04". The config takes its eta_E from
that sentence, but its E from Bell & Firth via Le Carrou 2006 Tab. 7.1 (another harp): 2.52-3.5
GPa on strings 11-33. Strings 7-10 already use 6.0. 6 GPa is 1.7-2.4x the config, and the
references' inharmonicity says 1.5-2.9x (three harps). So one paper and the recordings agree.

| note f | glide (c): model / gut 6 GPa / + 15 N f grip | refs | centroid at onset | refs | level re model |
|---|---|---|---|---|---|
| B4 (17) | 1.5 / 3.0 / **6.2** | 3.3-4.0 | 516 / 518 / 538 | 522-525 | +3.5 dB |
| E4 (21) | 1.8 / 3.6 / **8.6** | 3.0-4.5 | 344 / 345 / 353 | 339-350 | +4.4 dB |
| A#3 (25) | 1.4 / 2.5 / **5.6** | 7.0-8.6 | 299 / 363 / **517** | 249-265 | +3.9 dB |
| C#3 (30) | 1.2 / 1.9 / **4.3** | 7.5-10 | 144 / 146 / 149 | 397-475 | +2.7 dB |

- The gut at 6 GPa doubles the glide and leaves the timbre about where it was (A#3's onset a
  little brighter).
- A 15 N f grip (Chadefaux 2012: "up to 15 N") overshoots the glide in the upper-middle and
  falls short from A#3 down. So the f pluck has to grow from the upper-middle down.
- With the 5 mm end, the bigger pluck brightens A#3 f far past the references (517 against
  249-265 Hz). The f pluck can only grow if the end grows with it (item 4). So item 3's second
  half waits for your call on the end.

## 4. The fingertip end against Chadefaux (`probes/tips.json`, scratch `tip_sweep.py`)

String 30's release against Chadefaux's kinetic share (< 0.375, the strict finger tests) allows
an end of at most ~1.2 mm at p, ~1.9 mm at mf and ~4.3 mm at f. Bigger ends at p / mf take the
share to 0.42-0.63 and the angle past 55 deg.

| note | centroid at onset: 5 mm (adopted) / p 3, mf 4, f 5 mm / inside Chadefaux (1.2 / 1.9 / 4.3 mm) | refs | 0.8-3 kHz at onset | refs |
|---|---|---|---|---|
| B4 p | 499 / 496 / **529** | 529-587 | 0.3 / 0.2 / 3.0 % | 1.4-6.7 |
| A#3 p | 234 / **249** / 314 | 235-273 | 0.04 / 0.5 / **4.7** % | 0.02-0.6 |
| A#3 mf | 247 / 255 / 308 | 236 (RWC M) | 0.4 / 0.6 / **4.1** % | 0.08 |
| C#3 p / mf | 139-145 in all three | 353-382 | ~0 | 0.6-7.8 |

- Inside Chadefaux, A#3 at p / mf is brighter than every reference (centroid +40-80 Hz, the
  0.8-3 kHz share 8-50x). On B4 it is right.
- At p 3 / mf 4 / f 5 mm, A#3 matches and B4 is fine. String 30's p release then has a kinetic
  share of 0.48 (Chadefaux's bound comes from two example points, "~15 %" and "~37 %").
- The end doesn't touch the low middle's darkness (item 2's cause is the body and position).
- Not adopted: 0.49 instead of 0.47 overshoots the even-partial dip on B4 (-21.5 dB against the
  references' -6 to -13).

## Listening (`listen/`, -28 LUFS, every excerpt matched on its own; 2.5 s each)

Each file holds the model's variants in the order given, then TU Berlin (anechoic, microphone 2),
then RWC (a room). Every excerpt is matched on its own, so level steps are in the tables, not in
the files. `listen/manifest.json` has each file's order.

| set | files | order | listen for |
|---|---|---|---|
| 1 wound | `1_wound_string42_E1_f / _p`, `1_wound_string38_B1_f` | model, axial_cont, + eta_E x 10, TU, RWC | 1's metallic "tick" at the start (1.5 kHz), gone in 2-3 |
| 2 tip | `2_tip_string17_B4_p`, `2_tip_string25_A#3_p / _mf` | 5 mm, p 3 / mf 4 mm, inside Chadefaux (1.2 / 1.9 mm), TU, RWC | 3 brighter and harder at the start on A#3; 1 and 2 close |
| 3 gut + f | `3_gut_f_string17_B4_f`, `..25_A#3_f`, `..30_C#3_f` | model, gut 6 GPa, gut 6 GPa + 15 N f, TU, RWC | 3's start a few cents sharp and settling (the real f's glide); 3 louder before matching, brighter on A#3 |
| 4 low middle | `4_low_middle_string28_E3_f`, `..30_C#3_f / _p`, `..32_A#2_f` | model, at 0.25, 0.25 + rib x 2, board x 1.3, TU, RWC | 1's pure "hum" against the references' fuller note; 3-4 on C#3 |

## Your calls

1. **The axial force continuous through the release** (`axial_cont`). My pick: adopt. It removes
   an artefact (a step the physics doesn't have) and changes only the wound strings; the gut
   notes stay within 0.1 %. Then optionally the wound strings' eta_E at 0.02 (provisional:
   Woodhouse & Lynch-Aird 2019's polymer range; the config's 2e-3 is a guess), and a re-check of
   eta_long. Set 1 decides.
2. **The gut's E at 6 GPa** (Woodhouse & Lynch-Aird 2019 p. 520, against Bell & Firth's
   2.52-3.5 GPa from another harp). It changes every gut note (11-33): the partials' stretch,
   the glide (x2) and the bending loss. My pick: adopt. The source and the three harps'
   inharmonicity agree, and the timbre barely moves. Set 3 (items 1-2).
3. **The fingertip end at p / mf.** The options:
   - (a) keep 5 mm everywhere: the references' tone, with string 30's soft releases outside
     Chadefaux;
   - (b) p 3 / mf 4 / f 5 mm: still the references' tone, and the step toward Chadefaux an end
     that grows with the press would take;
   - (c) inside Chadefaux, p 1.2 / mf 1.9 / f 4.3 mm: brighter than every reference on A#3.

   My pick: (b), because an end that grows with the press also lets item 4's bigger f pluck stay
   dark. Set 2.
4. **The f pluck by register:** after 2 and 3, a grip (and end) that grows from the upper-middle
   down, fitted to the glide and the onset's centroid together (15 N overshoots B4 / E4's glide
   and falls short from A#3 down). I'd do it next session, on top of your picks.
5. **The low middle:**
   - (a) the plucking position at 0.25 on strings 28-33. The source is the references' combs on
     all three harps (0.16-0.27); Chadefaux's string 30 says 0.33-0.385. It changes six strings
     and fixes A#2, half of C#3, little of E3.
   - (b) and then the body (HP2's options: the rib's stiffness or the board's thickness / T1's
     mass), which changes every note and the T1 / A0 fit. A body refit is a session of its own.
   - (c) the polarization split (the depth pass's call 3, a pin at the neck) for the late decay,
     a build.

   My pick: (a) now, by ear on set 4 (item 2). Then (c) before (b): the late decay is heard on
   every low-middle note, and the body's refit is the larger risk.

## Commands

```sh
cd "D:/Claude Code Projects/Tutti-pedal-harp"
PY="D:/Claude Code Projects/Tutti Physics Based Instruments/.venv/Scripts/python.exe"
export PYTHONPATH="D:/Claude Code Projects/Tutti-pedal-harp" OPENBLAS_NUM_THREADS=2
"$PY" scripts/strings/harp_reference_render.py [labels]         # step 0's renders (~20-40 s a note)
"$PY" scripts/strings/harp_reference_atlas.py model; "$PY" scripts/strings/harp_reference_spectra.py
"$PY" scripts/strings/harp_timbre.py; "$PY" scripts/strings/harp_tone_table.py   # step0.json
"$PY" scripts/strings/harp_tone_probe.py render VARIANT 42:f 42:p          # ~20-45 s a note
"$PY" scripts/strings/harp_tone_probe.py measure NAME model,VARIANT 42:f [--cols stiff|decay]
"$PY" scripts/strings/harp_tone_probe.py listen SET model,VARIANT 42:f
```
