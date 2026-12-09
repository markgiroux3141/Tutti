# The oboe's physical reed, aimed at the real reed's measured response (2026-12-06)

**Status (2026-12-07, overnight, unattended):** R0-R2 done; **every option after R2 falsified, and R0's
"nearly shut" found to be the flow law's artifact** ("Overnight" below). R3 re-run on the corrected target:
negative. Nothing adopted; the user's call ("What is left").

## Why

The behavioural reed was falsified by ear (reports/woodwind/oboe/behaviour/README.md): a prescribed opening sounds
synthesized even when every held-note number is right. Today's physical oboe sounds like a real instrument, but too
bright, closer to an English horn, with broken notes. So the reed stays physical, and what the behavioural work
measured becomes its target.

## R0. The target (done: `oboe_behaviour.py response`)

From the inversion of Iowa through our body (86 cells, Bb3-D6, pp / mf / ff), per harmonic, the opening per unit
drop (reports/woodwind/oboe/behaviour/README.md B4):

1. a compliance of ~0.05 mm^2/kPa (-26 dB), flat to ~1.7 kHz on every note and dynamic (IQR 3-5 dB): no reed
   resonance in the playing band;
2. a lag of ~15-35 deg behind the drop over that band, shrinking with frequency (a viscoelastic loss, not a viscous
   one);
3. an operating point nearly shut: mean opening ~0.06-0.22 of today's S0, closing at ~7-8 kPa (today's p_M: 13 kPa).

Today's reed has 1 in magnitude, no lag, a Q ~3 resonance at 1.4-3.2 kHz, and works 3-4x more open. Its opening
misses the 1.3-1.7 kHz formant by 12 dB at mf.

## R1. Today's knobs (`scripts/woodwind/oboe_reed_response.py r1`)

Per note, from the first sample: p_M x 1 / 0.6 (S0 shrinks, compliance kept), the resonance x 1 / 1.5 / 2, the
damping as today's or a Q of 1 / 0.5. Nine notes A#3-C6 at mf, held, scored on B0 and read for the register, the
opening's formant and its response against R0. This tells whether moving the resonance out of the band and damping
it lets the nearly-shut operating point hold its register (at today's resonance it jumped: the closing report's
screen 1).

**Result (2026-12-06, `reports/woodwind/oboe/reed_response/r1.json`): negative.**

| variant (x today's cell) | clean + in tune | B0 checks | top - Iowa | h1 - Iowa | opening 1.3-1.7 kHz re h1 |
|---|---|---|---|---|---|
| today | 8 / 9 | 39 / 81 | +13.0 | +8.8 | -5.6 |
| resonance x 1.5, Q 1 | 8 / 9 | 38 / 81 | +12.3 | +9.2 | -11.4 |
| resonance x 2, Q 1 | 5 / 9 | 31 / 72 | +12.1 | +8.9 | -9.0 |
| p_M x 0.6 (nearly shut), Q 0.5 | 4 / 9 | 26 / 72 | +4.5 | +14.5 | -17.0 |
| p_M x 0.6, any resonance x 1.5-2 | 0-1 / 9 | 15-23 / 81 | | | |
| (the real reed) | | | 0 | 0 | +5.8 |

- A stiffer, damped reed (flat further up) changes almost nothing in the sound and *weakens* the opening's formant:
  more damping low-passes it.
- The nearly-shut operating point loses the register (octaves, silence, 15-60 c flat) whatever the resonance and
  damping, as in the closing report's screen 1.
- **Every variant is fundamental-heavy: h1 9-15 dB over Iowa.** That is the English horn the user hears. The real
  opening is a narrow pulse riding nearly shut (peak / mean ~2.3-2.5; today's 1.5-2.0), whose harmonics stay strong
  up to the tone holes' cutoff (~1.3-1.7 kHz, where the formant sits, fixed in Hz). Ours is a wider swing.
- So the crux, stated exactly: **the real reed sits nearly shut and pulses, and keeps its fundamental there; ours,
  put there, leaves the register.** Of R0's three features only the lag (2) is untested, so R2 tests it.

## R2. The lag (a hook in `oboe_reed_edge.py`)

A viscoelastic reed: the spring with relaxation branches (a generalized Maxwell / Zener solid: stress = k x +
sum k_j (x - z_j), z_j' = (x - z_j) / tau_j), the tau_j spread over ~0.1-1 ms so the lag is nearly flat over
200-1700 Hz, its size set to R0's ~15-35 deg. The hook off stays bit for bit (`oboe_reed_edge.py check`).

**Result (2026-12-06): negative.** Files `reports/woodwind/oboe/reed_response/r2_design.json`, `r2.json`,
`r2b.json`; `oboe_reed_response.py design`, `r2`, `summary2 [--pernote]`.

**The hook** `ve:k0[,a1,tau1_ms,...]` (oboe_reed_edge.py): the static spring x k0 (DC: closes at k0 x p_M)
plus branches w_r^2 a_j (S - z_j), z_j' = (S - z_j) / tau_j (band stiffness k0 + sum a_j); the cell's mass
and drive kept. Off: max |diff| 0 on A#3 and E4.

**The loss's source.** Wet cane's own loss is small (a water / sugar relaxation: Obataya & Norimoto 1999,
web: https://link.springer.com/doi/10.1007/BF01177909), so a 15-35 deg lag has to come from the lips. No lip
tissue is measured in the band; the nearest soft tissue, vocal folds, has tan delta ~0.38 (~21 deg) at
36-200 Hz (web: https://pmc.ncbi.nlm.nih.gov/articles/PMC3463281): the same order as R0
(`provisional: soft-tissue proxy`). The sizes themselves are `design: fitted to R0`.

**Sizing (`design`).** The reed's linear response (each note's cell + branches) fitted to R0's bands:
- Today's linear |H| is 5-8 dB more compliant than its measured apparent |H| (the closure's rounding and
  clipping), but the phases agree to ~1.2 kHz. So the fit takes R0's |H| re today's apparent per band, and
  R0's phase.
- Left free, k0 goes to its floor (0.05): a 34 deg lag at 280 Hz takes a lot of relaxation. **In a relaxing
  solid the lag and the DC's softness are one quantity**: at today's DC (k0 1) the fit reaches only 11-15 deg;
  the full 25-30 deg needs k0 0.33-0.45 (the DC 2-3x softer than the band). One branch at tau 0.8 ms (plus
  0.4 ms) does it; the fitted ladder: `ve:1,0.424,0.4`, `ve:0.8,0.406,0.4,0.21,0.8`,
  `ve:0.6,0.186,0.4,0.611,0.8`, `ve:0.45,0.916,0.8`, `ve:0.33,1.05,0.8`.

**Closed loop, first grid (`r2.json`, 126 held notes, mf, seed 1):** the ladder and an over-lagged control
(`ve:1,2,0.8`) x p_M x 1 / 0.6.
- The measured lags land on target (19-30 deg below 1 kHz).
- The medians looked good (k0 0.45: h1 +1.1 over Iowa, today +8.8), but **note by note that is a selection
  effect**: the notes that kept their register are those whose h1 was already right (A#3, C4), and on every
  note that holds its register h1 is today's (E4 +9 / +9, A4 +12 / +12, E5 +14 / +14-16).
- Two kinds of silence, both mechanical: the DC closing (k0 p_M) under the breath (the reed creeps shut), and
  a band stiffened ~1.4x at today's DC, which puts A#3-G4 under the oscillation threshold (-57 to -65 dB). The
  low notes need today's in-band compliance to speak.

**Closed loop, the clean test (`r2b.json`, 72 held notes):** the band kept at today's (k0 + a = 1, so |H| and
the threshold are kept), the lag through k0 (0.65 / 0.5 / 0.4), and p_M per note so the static opening at the
note's breath is 0.15 or 0.3 of today's S0 (`--mean`); the control the same without the lag (`today m*`).

| variant | clean + in tune | lag < 1 kHz / 1-1.7 kHz (deg) | mean (x S0) | E4 G4 A4 C5 E5 |
|---|---|---|---|---|
| today, p_M as is | 8 / 9 | 9 / 29 | 0.34 | all their note |
| today, static opening 0.15 / 0.3 | 1 / 9, 3 / 9 | - / 31, 18 / 29 | 0.15 / 0.34 | twelfth, twelfth, twelfth / octave, octave, octave |
| ve k0 0.65 / 0.5 / 0.4, opening 0.15 | 2 / 9 each | 31-32 / 33 | 0.11-0.15 | the same, note for note |
| ve k0 0.65 / 0.5 / 0.4, opening 0.3 | 2 / 9 each | 28-30 / 29-31 | 0.11-0.18 | the same, note for note |
| (the real reed) | | 15-35 | 0.06-0.22 | their note |

- **R0's three features met at once** (compliance in band kept, lag 28-33 deg in both bands, mean opening
  0.07-0.2 S0), **E4-E5 leave the register on every variant**, exactly as the control without the lag. Where
  notes hold (A5, C6) h1 is the control's (+6 / +1). A#3 and C4 sit in between or warble with or without it.
- So the lag is neither the cure nor the cause. Of R0's list nothing is left untried on the reed's linear side:
  the register at the nearly-shut point is not decided by the reed's response.

## After R2: why R3-R4 are paused, and the options (the user's call)

R3 would fit each note's reed to R0's response; R2 shows that a reed which matches it, at its operating
point, plays the wrong register on E4-E5, and the no-lag control does the same. Fitting per note can't change
that, so R3 / R4 as written would spend hours to a known answer. Every reed-side mechanism tried at the
nearly-shut point has now jumped (the closing report's 14 mechanisms, 162 of 267 near-target runs; R1's
resonance and damping; R2's lag), while the real reed there keeps its fundamental. What decides the register
in the coupled system and is not the reed's response:

1. **The bore's upper peaks (cheap, recommended first).** Bb3 matches five measured Howarths to 1.9 kHz
   (reports/woodwind/oboe/low_body/), but against the Strasser (B3-G4, 1970) and a YOB-441 (Almeida 2016
   Fig. 7) our peaks above ~1.5 kHz stand 5-10 dB high re the first (the open lead in OBOE_TOP_HANDOFF.md).
   The jumps are E4-E5, where those peaks are the octave's and twelfth's support. R0 was inverted through our
   body, so an error there is inside the target too. A probe: the upper peaks brought down (a loss above
   ~1.5 kHz only, or the holes' external interaction, Lefebvre, Scavone & Kergomard 2013: 3-7 dB) at the
   nearly-shut point (`--mean 0.15`): does the register hold?
2. **The player's airway.** A real mouth and tract load the reed in series (the clarinet's `tract.py`, off
   by default); a tract resonance can favour or suppress a register. Not tried on the oboe.
3. **Render the lag at today's operating point for the ear** (`ve:0.8,0.406,0.4,0.21,0.8`: top 4.6 dB nearer
   Iowa in median, h1 unchanged; but G4 silent, C5 warbles, A#3 -42 c). Not a candidate yet; only if the
   user wants to hear what the lag does to the tone.
4. **Stop the reed line here**: today's oboe stays (the realistic one by ear), the open items recorded.

## Overnight (2026-12-06 to 07): the options, tested unattended

The user's instruction: verify something works or falsify everything on the list, deciding alone. Scripts:
`scripts/woodwind/oboe_register.py` (`imp`, `reinvert`, `best`, `listen`, `transfer`) and
`oboe_reed_response.py r2` (any hook variant; `--mean x` sets p_M per note for a static opening x S0 at the
note's breath). New hooks in `oboe_reed_edge.py`, all bit for bit off (`check --notes A#3 E4`: max |diff| 0):
`hr` (the open holes' radiation resistance x), `hf` (the walls' loss per corner x), `tr` (the player's airway).
Results in `reports/woodwind/oboe/reed_response/` (`imp.json`, `o1-o4.json`, `reinvert.json`, `r3v.json`,
`transfer.json`, `listen_k314.json`). 981 held notes in all (109 per note).

### Option 1, the bore's upper peaks: falsified

- **The impedance check** (`imp`: the hooked engine's tube from a flow impulse at the staple's top, cut where
  the measurements were made). Today, model - measured per band (150-1200 / 1200-2000 / 2000-3000 Hz): Bb3 vs
  five Howarths (absolute) +1.7 / -0.6 / -3.7 dB; E4 vs the Strasser (re the strongest peak) +2.1 / +2.0 /
  +7.0; every key open vs the YOB-441 (re Z_c) - / +2.9 / +7.3. The excess is in the open-hole fingerings,
  2-3 kHz, and E4's third peak (the twelfth's) stands at -1.8 dB re the strongest against the measured -6.1.
- The holes' radiation (`hr` down to 0.1) moves the upper peaks under 2 dB: radiation doesn't set them. The
  walls' 3 kHz term x 8 (`hf:8`, a diagnostic: it takes Bb3 6 dB under its measurement) brings the open
  fingerings to the measured heights (E4 +0.8 / +0.3 / +1.1) and E4's octave and twelfth peaks *under* the
  measured ones re the first (-1.6 and -4.8 dB; the Strasser's octave peak is its strongest).
- **Closed loop (`o1.json`)**: at today's p_M every note holds its register (tuning not refitted: 25-60 c flat)
  but h1 stays +11 to +16 over Iowa on E4-E5 while the top falls 25-33 dB under it. At the nearly-shut points
  C4, E4, G4, A4 and C5 still jump, with and without the lag. **The bore's upper peaks neither choose the
  register nor make the English horn.**

### Option 2, the player's airway: falsified

The clarinet's airway (`tract.py`: Fritz & Wolfe 2005's model, Story's adult male tract) in series with the
oboe's reed (`tr:1`, /ɔ/; `tr:1,i`, the most resonant vowel). Its impedance peaks are 0.8-17 MOhm against the
bore's 200-335 MOhm (Mamou-Mani 2012); the mouth ripples 57 Pa where the staple swings 5200 Pa. **Every
measure within 0.1-0.5 dB of no airway** (`o2.json`), and the nearly-shut E4-E5 jump identically.

### R0's "nearly shut" is the flow law's (`reinvert`)

The inversion found the real reed's opening with Bernoulli's law. At its "nearly shut" openings the mean gap is
25-35 um (E4 mf: 0.16 mm^2 over 5.5 mm, 98 m/s, Re ~190): a gap where the jet is viscous (Grothe 2014 p. 72-81:
below ~0.3 mm the vena contracta vanishes, Poiseuille fits past 0.5 p_M); Poiseuille over 3 mm would cost ~75 kPa
to pass that flow against a ~4 kPa drop. Re-solved with the slit's Poiseuille drop in series (the hook `vs`'s
law, 12 mu l w^2 q / S^3; l 0.5-4 mm, `provisional: model knowledge`, the closing report's C2 range), on all 86
cells:

| slit l | mean / peak (x S0), mf Bb3-E4 | shut | gap (um) | |H| 200-400 / 700-1000 Hz | phase 200-400 / 700-1000 |
|---|---|---|---|---|---|
| 0 (Bernoulli, R0) | 0.13 / 0.29 | 0.06 | 29 | -24.9 / -27.7 | 146 / 146 |
| 0.5 mm | 0.19 / 0.32 | 0.00 | 47 | -24.0 / -26.4 | 150 / 149 |
| 1 mm | 0.22 / 0.38 | 0.00 | 56 | -23.6 / -25.7 | 152 / 149 |
| 2 mm | 0.24 / 0.45 | 0.00 | 68 | -22.2 / -24.5 | 153 / 149 |
| 4 mm | 0.30 / 0.55 | 0.00 | 83 | -21.2 / -23.0 | 154 / 149 |

Every register and dynamic the same way (all ranges in `reinvert.json`): **the real reed is never shut
(0.00-0.01), works at 0.16-0.46 S0 with peak / mean ~1.7-2**, and the viscous gap, not contact, shapes the flow's
pulse. The compliance and the lag (24-31 deg) survive. So R0's point 3, which the closing report, R1 and R2 chased,
is an artifact; today's reed already sits at a mean of 0.23-0.72 S0. Its difference from the real one is that it
slams shut 10-15 % of the period with a wide swing.

### R3 on the corrected target: negative (`o3.json`, `r3v.json`)

The engine with the same viscous slit (`vs:1`, `vs:2`) reaches the corrected operating point (shut 0.00, mean
0.2-0.4 S0) but E4, A4, C5 and E5 jump or fall silent. Per note, `vs:1` x the resonance x 0.5 / 0.7 / 1 x the
damping x 1 / 2 / 4 x the lag on / off x a static opening 0.3 / 0.45 S0 (324 notes): **E4 and A4 hold in 0 of
36**; C5 and E5 hold only as a near-sine (h1 +17 to +19 over Iowa, the top 22-34 dB under); A#3, C4 and C6 are
fine, as they are today. (The jumping notes are those whose embouchure cell has the high resonances, 2.3-3.2 kHz;
lowering them per note didn't help.)

### Option 3, the lag as heard: rendered; the screen says it breaks phrases

The gentlest lag that keeps today's in-band compliance, `ve:0.65,0.35,0.8` (DC closing 8.4 kPa, lag 18-32 deg),
holds 8 of 9 held notes at today's p_M (`o4.json`; E5 jumps): h1 A4 +5 (today +12), C5 +9 (+12), the rest as
today. **In K. 314 it breaks** (`listen_k314.json`, in tune within 20 c): bars 39-47 32 / 63 (today 55), 32-47 37
/ 78 (67), 82-90 22 / 52 (41); E5 and F5 jump the octave nearly every time, G4 sits 25-35 c flat. Files for the
ear (`reports/woodwind/oboe/reed_response/listen/`, -20 LUFS, dry): `<note>_mf_a_today` / `_b_lag` /
`_z_iowa` / `_z_philharmonia` for A#3, E4, G4, A4, C5; `k314_b<bars>_a_today` / `_b_lag`.

### What the 981 runs say together

Holding the note's own register (the describer's "note", within 35 c), the best h1 vs Iowa mf found per note:
A#3 -0.1, C4 +0.2, G4 +2.6, C6 +0.4 (each within 4 dB in many variants, today's included); **E4 +4.5, A4 +5.1,
A5 +4.8, C5 +8.9, E5 +13.1, and none of these five within 4 dB in any of the 109 variants.** The English horn is
E4-A5, and no change to the reed (stiffness, resonance, damping, lag, operating point, closing), its flow law
(Bernoulli or viscous), its loads (the airway) or the bore's upper peaks has moved it while the register held.

**One link not yet checked against reality: the radiation transfer** (`transfer.json`, the radiated harmonics
over the staple's pressure harmonics, today, mf). It rises 3.9-6.6 dB / octave below ~1.3 kHz (the classical
monopole-lattice shape, Benade's spectrum transformation: `provisional: model knowledge`, ~6 dB / octave), E4 and G4
the shallowest (4.2-4.4); above the cutoff it keeps rising (E4 +7.4, C5 +12.6, E5 +11.2 dB / octave) where the
classical transformation flattens, which fits the too-bright top. Without a measured oboe transfer (internal and
external pressure at once) this can't be settled: Almeida, Vergez, Causse & Rodet, ISMA 2004 Nara, "Physical model
of an oboe: comparison with experiments" (mouthpiece and external pressure of a played oboe) would.

### The listening player at the nearly-shut point (2026-12-07, the reed lab's side probe)

`scripts/woodwind/oboe_shut_player.py` -> `shut_player.json` (reports/woodwind/bassoon/reed_lab/README.md): E4,
G4, A4, C5, E5, A5 at mf, 2 seeds, at `m0.15` and at the corrected point with the slit (`m0.3` + `vs:1`). Open
loop and the muscles' motion: 0 / 12. With `feedback.Player`: 2 / 12 and 4 / 12 (A5, G4 only); it rescues 3
times a note and never hears E4, A4, C5 or E5. A player's correction doesn't hold the register there.
Also: Almeida, Vergez, Causse & Rodet, ISMA 2004 (option 2 below) is in the cache already
(`cache/woodwind/sources/oboe/Physical model of an oboe.pdf`, HAL hal-01161130).

## What is left (the user's call)

1. **Stop the reed line**: today's oboe stays (the realistic one by ear); the English horn recorded as E4-A5's h1
   excess, unmoved by any reed-side change in 981 runs.
2. **The radiation transfer**: the user fetches Almeida et al. ISMA 2004 (or any measured internal + external
   oboe spectra); compare `transfer.json` with it. If the real transfer rises more steeply to the formant and
   flattens above, the fix is in the radiation (the holes' and bell's), not the reed.
3. **Partial per-note picks**, if the user wants to hear them: E4 `ve:1,0.424,0.4` at p_M x 0.6 (h1 +4.5, top +8,
   +14 c), A4 the lag (h1 +5.1, 26 c flat). Neither carries across notes; phrases would need per-note reeds.

## Notes for R2 (kept for the record)

- The reed is integrated in `double_reed.simulate` (Python reference): `force = -(w2 / ks) * dpc - w2 * (s - s0_tip)`,
  damping `g` (1/s), resonance `w2 = (2 pi f_r)^2`, compliance 1 / ks (m^2/Pa), S0 = p_M / ks; the air sees
  `se = s^2 / (s + sm S0)`. `oboe_reed_edge.edge_src()` patches that source by string replacement and runs it with
  `HOOKS_OFF` defaults: add the relaxation branches there as a new hook (state per branch, updated each step beside
  `s`), off by default, and confirm `uv run python scripts/woodwind/oboe_reed_edge.py check --notes A#3 E4` still
  gives max |diff| 0.
- Size the branches so the closed-loop response (`oboe_reed_response.py` already folds the opening and the drop per
  run and computes H, `oboe_behaviour.apparent_response`) lags 15-35 deg over 200-1700 Hz while |H| stays near
  -26 dB; a relaxing spring stiffens at high frequency, so lower the static stiffness to keep |H|.
- Score every run on: plays (in tune, the describer's "note"), the B0 checks, h1 - Iowa (the English horn: today
  +9 dB), the opening's 1.3-1.7 kHz harmonics re h1 (real +5.8 dB at mf), top - Iowa; at today's p_M and at x 0.6.
  The question R2 answers: does the lag let the nearly-shut point keep the fundamental?
- The Python reference runs ~5x real time per held note; the R1 grid (162 held notes, 14 workers) took 5 min.

## Paste-ready prompt for a fresh session

```
Read docs/woodwind/OBOE_REED_RESPONSE_PLAN.md, sections "Overnight" and "What is left". R0-R2 and every option
after them are done and negative: across 981 held notes no reed-side change moved E4-A5's h1 excess (the English
horn) while the register held, and R0's "nearly shut" was the Bernoulli flow law's artifact (a viscous slit puts
the real reed at 0.16-0.46 S0, never shut). I have chosen option <1 / 2 / 3> from "What is left"; carry it out.
Probes only, in scripts and hooks (scripts/woodwind/oboe_register.py, oboe_reed_edge.py); every value sourced or
tagged; report progress and flag diminishing returns; commit only when I say.
```

## Rules

As the behavioural handoff: no edits to double_reed.py, oboe.py, air.py or the Rust engines while probing; work in
scripts and hooks; OPENBLAS / OMP / MKL threads at 1 for multi-worker runs; no parallel `uv run`; patch scripts in
UTF-8 with LF; ruff on explicit paths; every value sourced or tagged; commit only when the user says.
