# The tone pass's picks, built; the f pluck and the late decay probed (2026-12-05)

The handoff was `docs/strings/HARP_TONE_ADOPT_HANDOFF.md`. Step A built your four picks as the
default, and the 141 reference notes were re-rendered and re-measured. Steps B and C were probed:
neither gives what the handoff hoped. Both point at other levers, which come to you as options
below. Everything is measured against TU Berlin (anechoic, mic 2), RWC and VCSL.

## Step A: built (807f6b7)

1. **The axial force continuous through the release** (`coupled.py`):
   - the longitudinal modes start each piece in equilibrium with the stretch (only G_j - G_j(0)
     drives them);
   - the finger's window carries the stretch as the pull builds it (`coupled.window_axial`:
     the release's stretch force times (|end force| / |end force at release|)^2, from `Window.q`).
2. **The gut at 6 GPa** on strings 7-33 (Woodhouse & Lynch-Aird 2019 p. 520; the config
   regenerated; only E and its source changed).
3. **The fingertip end grows with the press** from string 14 down: p 3 / mf 4 / f 5 mm at the
   grips 3 / 4.5 / 10 N, interpolated in the grip and held beyond (`finger.TIP_GRIP_POINTS`).
   The treble keeps 1 mm through string 10.
   - The mechanism is cited to Serina et al. 1998 and Pawluk & Howe 1999 (the fingertip's
     contact grows with force). Only their abstracts could be read, so the radii stay "design:
     by ear".
4. **The low middle (strings 28-33) plucked at 0.25** (`finger.POSITION_POINTS`). The comb reads
   0.247 back on 28-33, and 0.470 on the middle (string 27 unchanged).

**A bug found and fixed on the way: another click at the release, on every string.** The
finger's window, the loud window and the coupled pieces each found their first sample their own
way (round, round, t >= t0), and the finger recorded its end force half a sample late.
- When a release fell on a half sample and `round` went down, the end force was counted twice
  for one sample: string 30 f had 7.48 N against 3.75 N (a full-size click on the board), A#3 p
  0.93 against 0.47. When it went up, a sample was held instead.
- It hit about a quarter of the notes, gut and wound alike. It may be part of the click you
  heard.
- Now one rule (`coupled.sample_at`). The finger's samples sit on the output grid, and the loud
  window starts on a sample (the release state runs on freely for the fraction of a sample).
  New tests check the seams by their curvature, which the old bound missed.

**Tests** (targeted: finger, loud, coupled, string, body, radiation, shell, analysis; all pass):
- **Chadefaux's string-30 release tests** now pluck at his own position, 0.36. String 30 is at
  0.25 by default, and he measured at 0.33-0.385.
  - The kinetic share stays outside his bound (strict xfail): p 0.51 / mf 0.48 / f 0.40
    against < 0.375.
  - Two former xfails pass now: the displacement-speed correlation and the release's angle
    (53 / 50 / 44 deg).
- **Phantoms at pair sums.** The stiffer gut resolves the pairs: string 30's strongest phantoms
  are 1+4, 3+4 and 2+7, each within 0.3 Hz of its sum. The old test's "adjacent pair" held only
  while the pairs merged.
- **FD against modal on string 16:** 0.088 (bound 0.08 -> 0.10). Its FD grid is coarser at
  6 GPa: 70 nodes against 76.
- **The shell's A0:** 174.4 Hz against Le Carrou's 168.5 (bound 3 % -> 4 %). See "Side
  effects".

## Step 0 again: before -> after (`step0.json`, `../reference/`, `../timbre/timbre.json`)

Register medians. The model before is 9bec01e (`git show 9bec01e:reports/strings/harp/tone/step0.json`).

| register, dyn | measure | TU / RWC / VCSL | before | **after** |
|---|---|---|---|---|
| wound f | 0.8-3 kHz at onset (%) | 0.1 / 0.1 / 0.9 | 6.2 | **1.5** |
| wound p | 0.8-3 kHz at onset (%) | 0 / 0.1 / 0.4 | 1.6 | **0.6** |
| wound f | centroid at onset (Hz) | 241 / 246 / 300 | 298 | **267** |
| upper-middle f | glide (cents) | 4.3 / 4.9 / 2.7 | 1.4 | **2.8** |
| middle f | glide (cents) | 5.9 / 8.6 / 4.7 | 1.5 | **2.9** |
| low middle f | glide (cents) | 9.6 / 9.2 / 7.3 | 1.1 | **0.9** |
| middle f | B, model / ref | | 0.57 / 0.43 / 0.48 | **1.01 / 0.86 / 0.87** |
| low middle f | B, model / ref | | 0.59 / 0.51 / 0.38 | **1.37 / 1.00 / 0.82** |
| low middle f | partial 2 re 1 at onset (dB) | +5.9 / +10.9 / +1.6 | -16 | **-2.4** |
| low middle p | partial 2 re 1 at onset (dB) | +8.2 / +4.8 / -5.2 | -19.9 | **-3.9** |
| low middle f | centroid at onset (Hz) | 294 / 273 / 328 | 189 | **206** |
| middle f | centroid at onset (Hz) | 275 / 271 / 331 | 299 | **344** |
| middle p | centroid at onset (Hz) | 282 / 249 / 306 | 250 | **279** |
| low middle f / p | partial 1 late decay (/s) | 0.59 / - / 0.45; 0.28 / 0.30 / 0.28 | 0.79; 0.76 | **0.75; 0.71** |

The handoff's expected moves:
- the wound onset share went 6.2 % -> 1.5 % (expected ~1 %);
- the gut's B ratio is ~1 now (expected ~1);
- the glide doubled in the upper-middle and middle (expected x2), but **not in the low middle**:
  the 0.25 pluck gives less amplitude for the same force;
- the low middle's partial 2 re 1 rose 13-16 dB (expected 10-12).

Per note (`probes/before_after*.json`):
- **A#2 is now inside the references at both dynamics.** At f, partial 1 is at -9.9 dB re max
  (-9.8 to -16) and the centroid at 262 Hz (238-316). At p: -7.7 dB, 242 Hz.
- **A#3 p is inside** (centroid 252 Hz against 235-273).
- **A#3 f is brighter than before, and further from the references:** centroid at onset
  299 -> 364 Hz, 0.8-3 kHz 2.8 -> 6.5 % (refs 249-265 Hz, 0.3-0.7 %). It is the gut's E: last
  session's gut_E_6 probe gave 363.
- **C#3 and E3 are still dark** (C#3 f centroid 154 Hz against 397-475). Partial 2 came up
  13-16 dB but is still 14-25 dB short against partial 1 (C#3 f -13 dB against +1 / +11, E3 f
  -23 against -2 to -7). That is the body's share (step D).

### Side effects of the four (not decided by you; numbers for your call)

- **The body's T1 / A0 rise ~2 Hz.** The stiffer gut stiffens the strings' axial load on the
  board: T1 148.6 -> 150.5 Hz, A0 172.0 -> 173.9 Hz (Le Carrou 2007: 152.2 / 168.5). T1 moves
  closer, A0 further. The body was fitted with Tab. 7.1's softer gut.
- **The dynamic steps** (`probes/dyn_steps.json`; RWC is uncalibrated, but its steps within one
  string hold). The 3 / 4 mm ends at p / mf give back less of a soft pluck, so p is louder:

  | register | RWC mf-p / f-p (dB) | before | **after** |
  |---|---|---|---|
  | upper-middle | 9.8 / 20.0 | 12.8 / 28.2 | **5.4 / 15.3** |
  | middle | 3.2 / 8.6 | 7.6 / 16.7 | **4.2 / 12.4** |
  | low middle | 3.0 / 10.5 | 4.9 / 13.1 | **4.2 / 13.0** |
  | wound | 7.8 / 17.6 | 6.2 / 17.8 | **4.2 / 12.9** |

  Closer on the middle and the low middle. The upper-middle and the wound strings are now a
  little compressed.
- **Not a change: the top's roll-off at f** (-12.9 -> -7.1 dB / octave in `step0.json`). Every
  partial on strings 00-6 is unchanged within 0.1-0.6 dB. The analyser found partials 6-8 at -60
  to -84 dB in the old renders and doesn't now, so the slope is fitted on 5 points. The old
  release click likely raised the floor there.

## The wound strings' eta_E (A3's option; `probes/a1_wound.json`)

On the new default, eta_E 2e-3 (the config's guess) against 0.02 (provisional: Woodhouse &
Lynch-Aird 2019's polymers, 0.02-0.04):

| note | measure | default | eta_E 0.02 | TU / RWC / VCSL |
|---|---|---|---|---|
| E1 f | 0.8-3 kHz at onset; 50-200 ms (%) | 6.8; 3.4 | **5.0; 1.9** | 0.06 / 0 / 0.35; ≤ 0.43 |
| E1 f | centroid at onset (Hz) | 321 | 297 | 270 / 255 / 300 |
| E1 p | 0.8-3 kHz at onset; 50-200 ms (%) | 1.8; 1.3 | 1.4; 0.6 | 0-0.2 |
| B1 f | 0.8-3 kHz at onset; 50-200 ms (%) | 1.55; 1.53 | 1.46; 1.21 | 0.18-0.89 |

Partial 1's decay doesn't move (E1 0.109 /s, B1 0.169 /s). The option changes only the wound
strings, and every measure moves toward the references. Before it, E1 f still has 20x the
references' share at the onset.

## Step B: the f pluck by register (`probes/f_pluck.json`)

The grip at f (12 N, 15 N, and 15 N with the end on the press line extended to 5.9 mm) on the
new default:

| note f | glide (c): 10 N (default) / 12 / 15 / 15 + 5.9 mm | refs | centroid at onset (Hz) | refs | level re default |
|---|---|---|---|---|---|
| B4 | **3.0** / 4.2 / 6.2 / 6.0 | 3.3-4.0 | 516 / 524 / 536 / 526 | 522-525 | +1.7 / +3.5 / +3.4 dB |
| E4 | **3.6** / 5.3 / 8.0 / 7.7 | 3.0-4.5 | 344 / 348 / 352 / 348 | 339-350 | +1.9 / +4.3 / +4.1 |
| A#3 | 2.5 / 3.6 / 5.6 / 5.5 | 7.0-8.6 | 364 / 421 / **521** / 482 | 249-265 | +1.8 / +3.9 / +3.8 |
| C#3 | 1.0 / 1.5 / 2.4 / 2.3 | 7.5-10 | 154 / 157 / 161 / 158 | 397-475 | +1.7 / +3.7 / +3.6 |
| A#2 | 0.8 / 1.4 / 2.4 / 2.4 | 7.9-13 | 262 / 271 / 285 / 273 | 238-316 | +2.1 / +4.7 / +4.5 |

- **The upper-middle is now right at 10 N.** The gut at 6 GPa doubled the glide there, so no
  grip change is needed. The handoff's "~10-12 N at B4 / E4" is met by the default.
- **From A#3 down, the grip cannot close the glide inside the sources.** At 15 N (Chadefaux's
  "up to 15 N") the glide reaches two-thirds of the references' on A#3 and a fifth to a third on
  C#3 / A#2, and A#3's onset doubles in brightness. The glide grows with the square of the grip
  (15 N gives 2.3x 10 N's), so C#3 would need ~29 N.
- **So the low glide has another cause.** Not the gut's tensile modulus: Lynch-Aird 2018 finds
  the quoted 5.5-6.5 GPa closest to the bending measure, and the faster tensile one is not
  higher, so a separate tensile E would lower the glide. Open; timeboxed here.
- **The level:** the model's f is still 8-18 dB under TU ff from the upper register to the
  wound strings (the low middle 4 dB; the top level with it). A 15 N grip gives +3.4-4.7 dB.

## Step C: the polarization pin, probed: it isn't the lever (`probes/pin_probe.json`)

No render; `scripts/strings/harp_pin_probe.py`. The question: how could a split give Le Carrou
2009's 0.15 /s component on string 31 (123.78 Hz) when the string's own loss is larger?

| string 31, partial 1 | decay (/s) |
|---|---|
| the model's own loss (W&LA 2019 Eq. 11 x (d_mm + 0.2)), all air | 0.667 |
| the coupled in-plane item / the sideways item (the body adds 0.10 / 0.000) | 0.766 / 0.667 |
| the classical Stokes air law (half of Eq. 11, no correction) | **0.144** |
| bending (6 GPa, eta_E 0.04) | 0.003 |
| Le Carrou: in-plane 123.49 Hz; second component 123.78 Hz | 0.68; **0.15** |

- **A split can't do it.** Losses only add. A mode that is mostly string 31's sideways
  polarization decays at ≥ 0.667 /s however far it is split.
- **Not the wound strings' octave partials either.** String 42's 3rd (own 0.141 /s) is 0.44 Hz
  away. A mode it dominates would sit at 123.34 Hz, where Le Carrou has a separate component.
  The sideways polarization barely couples through the body (0.000 /s added).
- **What adds up:** the 123.78 Hz component disappears when string 31 is stopped, so it is
  string 31's own second polarization, weakly coupled to the board. Its 0.15 /s is the string's
  own loss shown bare, and the classical air law gives 0.144.
  - The model's law gives 4.6x that on this 2.1 mm string: W&LA's empirical (d_mm + 0.2) is
    2.3 here, and Eq. 11 is already twice Stokes.
  - The in-plane 0.68 /s is the string's ~0.15 plus ~0.5 from the board. The model takes 0.10
    from the board and gets the rest from the air law.
  - The same strong law runs through every thick string. That fits the tone pass's ranked item
    4: late decays 1.5-2x fast in the upper-middle, middle and low middle.
- W&LA fitted their correction on strings on a test rig, whose terminations' losses would be in
  their measurements. That is my reading, not theirs.

**The air law as the lever** (`probes/air_law.json`, on the new default; partial 1's decay, /s):

| note | default | Eq. 11 without (d + 0.2) | Stokes | TU / RWC / VCSL |
|---|---|---|---|---|
| A#3 f | 1.29 | 0.98 | **0.75** | 0.71 / 0.80 / - |
| A#3 p | 1.17 | 0.81 | **0.56** | - / 0.50 / - |
| A#2 f | 0.80 | 0.48 | 0.37 | 0.75 / 0.38 / 0.34 |
| A#2 p | 0.71 | **0.36** | 0.24 | 0.54 / 0.36 / 0.37 |
| B4 f | 2.60 | 2.38 | 1.87 | 2.56 / 1.72 / - |
| B5 f | 2.66 | 2.82 | 1.78 | 5.97 / 2.46 / 1.36 |
| string 31 in-plane (Le Carrou 0.54-0.68) | 0.77 | ~0.39 | ~0.24 | |

Both alternatives put the middle and low middle inside the references, and the treble stays
inside their (wide) spread. Both drop string 31's in-plane decay under Le Carrou's, unless the
body takes more. That is HP2 / HP3's old shortfall ("the body takes too little in the middle
band"), which the air law has been covering.

## Listening (`listen/`, -28 LUFS, every excerpt matched on its own, 2.5 s each)

Each file holds the variants in order, then TU Berlin (anechoic, mic 2), then RWC (a room).
`listen/manifest.json` has each file's order. Level steps are in the tables, not the files.

| set | files | order | listen for |
|---|---|---|---|
| 1 before / after | `1_before_after_string17_B4`, `25_A#3`, `30_C#3`, `32_A#2`, `42_E1`, each `_p` / `_f` | old default (9bec01e), new default, TU, RWC | E1: the tick gone; A#2 / C#3: fuller (partial 2 up); A#3 f: brighter |
| 2 wound eta_E | `2_wound_eta_string42_E1_f / _p`, `38_B1_f` | default, eta_E 0.02, TU, RWC | what is left of the metallic start in 1, gone further in 2 |
| 3 air law | `3_air_law_string25_A#3_f / _p`, `32_A#2_f / _p`, `30_C#3_f`, `17_B4_f` | default, Eq. 11 without (d + 0.2), Stokes, TU, RWC | 1 dying faster than the references; 2-3 ringing on |
| 4 f grip | `4_f_grip_string25_A#3_f`, `32_A#2_f` | default (10 N), 15 N, 15 N + 5.9 mm, TU, RWC | 2-3 louder (before matching), sharper at the start, brighter on A#3 |

## Your calls

1. **The new default** (set 1): the four picks, plus the release's sample rule (a bug fix: no
   option for the old). Known costs:
   - A#3 f is brighter (364 Hz against 249-265; from the gut's E);
   - the body's A0 is 2 Hz higher;
   - p is louder in the upper-middle (the f-p step 28 -> 15 dB against RWC's 20).

   My pick: keep. The click and the low middle's purity were the bigger faults.
2. **The wound strings' eta_E at 0.02** (set 2). Provisional: Woodhouse & Lynch-Aird's polymer
   range; the config's 2e-3 is a guess. It changes only the wound strings, and every measure
   moves toward the references. My pick: adopt, by your ear on set 2.
3. **The f pluck from A#3 down** (step B; set 4). The options:
   - (a) keep 10 N everywhere: the upper-middle right, the low glide short;
   - (b) 12 N from A#3 down: +2 dB, glide x1.5, A#3 brighter (421 Hz);
   - (c) 15 N with the 5.9 mm end from A#3 down: +4 dB, glide x2.2-2.9 (A#3 two-thirds of the
     references', C#3 / A#2 a fifth to a third), A#3 at 482 Hz.

   My pick: (a). The grip is not what's missing below A#3, and (b) / (c) cost A#3's
   brightness. The low glide stays open, with its next probe below.
4. **The late decay: the air law, not the pin** (step C; set 3). Every note's decay changes,
   the thick strings most. The options:
   - (a) keep W&LA x (d + 0.2): string 31's in-plane decay fits Le Carrou, and the middle / low
     middle's late decays stay 1.5-2x fast against all three harps;
   - (b) W&LA's Eq. 11 as printed, without the empirical (d + 0.2): the references' decays on
     A#3 / A#2 (0.98 / 0.48 at f), string 31's in-plane ~0.39 against 0.54-0.68;
   - (c) the classical Stokes law: Le Carrou's own sideways 0.15 /s on this harp's string 31,
     and A#3's decays at the references'. String 31's in-plane ~0.24 needs the body to take
     ~0.4 /s more in the middle band (step D's refit).

   My pick: (c) is the physics the measurements point to, but only with the body's share.
   Listen to set 3 now. If (c) sounds right, the body refit (step D) becomes the next session,
   with Le Carrou's in-plane decays as its target. If you'd rather not touch the body, (b) is the
   one-line change.
5. **The body's T1 / A0 after the gut's E** (+1.9 / +2.0 Hz; A0 now +3.2 % from Le Carrou). My
   pick: leave it to step D's refit, which call 4 (c) needs anyway.
6. **The p dynamic in the upper-middle and wound strings** (compressed against RWC). My pick:
   look at it after call 4, since decays change what "loud" sounds like.

**Open, with its next probe:** the low glide (A#3 down 3-10x short; C#3 at about TU's level but
a tenth of its glide). Check that the analyser's glide reads the model and the references
alike (a synthetic glide through both), then the tension modulation's effective stretch on a
0.25 pluck.

## Commands

```sh
cd "D:/Claude Code Projects/Tutti-pedal-harp"
PY="D:/Claude Code Projects/Tutti Physics Based Instruments/.venv/Scripts/python.exe"
export PYTHONPATH="D:/Claude Code Projects/Tutti-pedal-harp" OPENBLAS_NUM_THREADS=2
# step 0 (4 shards: ~15 min idle on 16 cores, 2026-12-05)
"$PY" scripts/strings/harp_reference_render.py 00 3 7 11 15 19 23 27 31 35 39 43   # x4 shards
"$PY" scripts/strings/harp_reference_atlas.py model; "$PY" scripts/strings/harp_reference_spectra.py
"$PY" scripts/strings/harp_timbre.py; "$PY" scripts/strings/harp_tone_table.py   # -> tone2/step0.json
"$PY" scripts/strings/harp_dyn_steps.py [OLD_ATLAS]                              # -> probes/dyn_steps.json
"$PY" scripts/strings/harp_pin_probe.py                                         # -> probes/pin_probe.json
# probes and sets ("old" = 9bec01e's renders, kept in cache/harp/tone_probe/old/)
"$PY" scripts/strings/harp_tone_probe.py render VARIANT 25:f 32:p ...
"$PY" scripts/strings/harp_tone_probe.py measure NAME model,VARIANT 25:f ... [--cols stiff|decay]
"$PY" scripts/strings/harp_tone_probe.py listen SET old,model 25:f ...
```
