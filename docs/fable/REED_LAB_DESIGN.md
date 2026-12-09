# The reed lab: a design (the answer to HANDOFF_REED_LAB.md)

Written 2026-12-07 by Claude Fable 5.2, in Tutti on branch `bassoon`. A design and the cheap checks that rank
its hypotheses. Nothing is adopted, nothing in the bassoon or the oboe is changed, nothing is committed.
The checks live in `scripts/woodwind/bassoon_reed_dyn.py` and `reports/woodwind/bassoon/reed_lab/dyn_*.json`.

## The short answer

1. **A cheap check found a lumped lever, so the lab's job changes.** A reed that keeps Grothe's static area
   law exactly but is 3 x stiffer for fast motion than for slow, with the change at about 0.5 ms (called
   the **two-rate reed** below), holds the register where the lips nearly shut it. With its mass put on the
   slit's height (0.3), all 20 notes are whole at pp, at -16.2 dB re main's ff (TinySOL -17.3), with the
   energy above 1 and 2 kHz within 0.3 dB of TinySOL's (today: 15 of 20, -6.9 dB, +15 and +20 dB). With
   an embouchure that opens toward ff, pp to ff spans 13.4 dB (TinySOL 17.3, today 6.9). Every earlier
   one-number change lost the register there.
2. **It is not the white whale caught.** At that setting the reed still shuts for 14 % of the period (a
   wider opening gives seven never-shut pp notes, too dark and with the bottom silent). A2 and C#3-E3 are
   76-150 c flat and nothing is retuned. ff keeps 12-16 of 20 notes. The working settings are a narrow
   ridge. The two numbers that define it (the stiffness ratio and the time) are swept, not sourced.
   Nothing has been heard. On the oboe the same change holds the register on 3-4 of 6 notes where today's
   reed holds 0-1, but the oboe's tone fault gets worse.
3. **The physical candidate is the lips as bodies** (a hypothesis, now with one test passed). A lip's mass
   holds the blade under it still for fast motion, so only the tip beyond the lip moves fast; slowly, the
   whole blade moves. On Avanzini & van Walstijn's published clarinet reed, replicated here (0.7), their
   massless artificial lip gives no such effect, a relaxed human lip (Gazengel's values) stiffens the reed
   1.4-3.4 x between 400 and 1000 Hz, and a glycerin lip rings instead. It is the lip's mass that holds,
   not its damping. Put on the bassoon's tube as a damped mass with human numbers, the pp reed all but
   stops shutting (2 % of the period, eight notes never, 51 of 60 whole notes) but comes out 11-21 dB too
   dark; with an under-damped lip the range collapses (18 of 60) (0.8b). The stiffness ratio the bassoon's
   blade allows has no source yet.
4. **So the lab starts small.** Its first model is static and frequency-domain: the published bar with
   lips, then a shell of one blade (seconds per case, no time stepping). It answers one question: do a
   player's two lips give the two-rate numbers on a bassoon reed, and does Grothe's one-lip artificial
   mouth give less? A time-domain reed comes only after that, as a reference on a few notes.
5. **The closing clues reconcile.** Grothe measured the slit closing from its corners inward (his Fig. 4.12),
   which is also what his exponent 1.5 means and what Ewell's thin corners would do. The flow that outlives
   the visible slit is a gap under his 0.03 mm detection limit, viscous (linear in pressure, as he reports).
   By the checks, the closing's geometry helps the two-rate reed but is not a lever alone.

**The user's call** is at the end ("Open decisions"): hear the two-rate reed first (one session), or
source it first (the small shell model). The user chose to hear it: 0.9 has what was heard and the retune
that followed (the tuning is fixed by taking the volume lump off: 59 of 60 whole notes; the attack is not).

## 0. What the cheap checks found

All runs use `bassoon_b3.play` (Bn1's breath, Grothe's paired lips, the volume lump, tongued, 1.5 s) and are
judged as `bassoon_reed_lab.py` judges: whole notes, pitch, the share of the period the reed is shut (area
under 1 % of today's rest opening S0), level, the energy above 1 and 2 kHz against TinySOL. Levels are re
**main's** ff per note. The six notes are C2, E2, G2, A#2, C#3, F3; the 20 are Bb1-F3. Measured rates: 15-26
s a note a worker with 8-10 workers.

The patched reed is `bassoon_reed.simulate`'s source with a few lines changed; with the changes off it is
bit for bit the original:

```sh
uv run python scripts/woodwind/bassoon_reed_dyn.py check      # max |diff| 0
```

### 0.1 The plain reed's map: where a real pp lives

A memoryless reed (today's) on a tube has two numbers: gamma_m = pm / pM (how far the breath is toward
closing the reed) and zeta = Zc S0 sqrt(2 / (rho pM)) (the embouchure's flow against the bore's). Today's
paired lips sit at gamma_m 0.18-0.46 and zeta 1.07-3.39 (`... bassoon_reed_dyn.py params`). The map sets
them directly, six notes at pp.

```sh
uv run python scripts/woodwind/bassoon_reed_dyn.py map --jobs 8          # 156 notes, 7 min
uv run python scripts/woodwind/bassoon_reed_dyn.py summary map --brief
```

Whole notes of 6 (silent notes after the slash):

| gamma_m | zeta x 1 | x 0.6 | x 0.4 | x 0.28 | x 0.2 |
|---|---|---|---|---|---|
| 0.25 | 4 / 2 | 2 / 4 | 0 / 6 | 0 / 6 | 0 / 6 |
| 0.35 | 3 | 4 | 3 | 1 / 1 | 0 / 6 |
| 0.45 | 2 | 2 | 1 | 1 | 1 |
| 0.55 | 3 | 2 | 1 | 1 | 1 |
| 0.65 | 1 | 1 | 1 | 1 | 1 |

- **A real pp's level and darkness exist in a plain reed**, at gamma_m near 0.35 and zeta 0.3-0.6 x
  today's. E2 at zeta x 0.4: +9 c, shut 7 %, -16.2 dB (TinySOL -14.2), above 1 kHz -0.6 dB and above 2 kHz
  +5.0 dB re TinySOL (today -7.2 dB, +12.1, +24.6). G2 at x 0.4: -2 c, -18.4 dB (TinySOL -16.6), -1.3 / -2.2
  dB. A#2 at x 0.6 and F3 at x 0.28 never shut.
- **The window is narrow.** No cell holds more than 4 of 6; C#3 holds at no low-zeta cell; at gamma_m of 0.45
  and more the low notes go to the octave, the twelfth or two octaves.
- **Static lips can't get there.** Closing the lips lowers S0 and pM together (both go with the slit
  height), so zeta falls only as the root of the height while gamma_m rises. The earlier "nearly shut"
  trials moved along that line (C2: gamma_m 0.22 to 0.45, zeta only x 0.70) and left the window.
- The link to theory: Dalmont, Gilbert & Kergomard 2000 (p. 26) note that "with a very tight embouchure a
  direct bifurcation can be observed with a saxophone": a small zeta. A reed that is stiff for the
  oscillation but sits nearly shut on average is a small zeta at a nearly-shut opening, which static lips
  cannot give. That is what 0.2 does.

### 0.2 The two-rate reed

Grothe's static law is kept: S = S0 (1 - dp / pM)^1.5 for slow changes. Beside the spring sits a relaxing
branch (a Zener solid; the oboe's `ve` hook anchored at the static law): the restoring pressure gains
a k (z - S) with z' = (S - z) / tau and k = pM / (gamma S0). Slower than tau the reed is the static one;
faster it is (1 + a) x stiffer. The mass is scaled by (1 + a) so the fast resonance stays the measured
one. Variants: `a<a>_t<tau in ms>[_o<static opening at the breath, x today's S0>]`. Today's static openings
are 0.40-0.75 S0.

```sh
uv run python scripts/woodwind/bassoon_reed_dyn.py two --jobs 10         # 222 notes, 6 min
uv run python scripts/woodwind/bassoon_reed_dyn.py two --jobs 10 --variants a2_t0.5_o0.15 a3_t0.5_o0.15 \
    a6_t0.5_o0.15 a8_t0.5_o0.15 a8_t0.5_o0.1 a4_t0.15_o0.15 a4_t0.25_o0.15 a4_t1_o0.15 a4_t2_o0.15 a4_t50_o0.15
uv run python scripts/woodwind/bassoon_reed_dyn.py summary two --brief
```

Six notes at pp (medians over the whole notes):

| variant | whole / 6 | shut | re main's ff (TinySOL -17) | > 1 / > 2 kHz re TinySOL |
|---|---|---|---|---|
| today | 5 | 0.14 | -7.2 | +12.1 / +20.2 |
| a 4, tau 0.5 ms, today's lips or opening 0.3 | 0 (silent) | | | |
| **a 4, tau 0.5 ms, opening 0.2 / 0.15 / 0.12** | **5 / 6 / 5** | 0.13 / 0.16 / 0.20 | -17.3 / -18.5 / -19.2 | -2.9 / +0.2, +1.3 / +8.4, +1.4 / +10.2 |
| a 2, tau 0.5 ms, opening 0.3 | 6 | 0.15 | -12.8 | +5.9 / +12.7 |
| a 2 / 3 at opening 0.15 | 2 (octave) / 4 | 0.21 / 0.20 | -12.7 / -15.9 | - / +4.1, +12.8 |
| a 6 / 8 at opening 0.15 | 0 / 0 (silent) | | | |
| a 4, opening 0.15, tau 0.15 / 0.25 ms | 1 / 2 (octave) | 0.27 / 0.23 | -10.8 / -12.4 | |
| a 4, opening 0.15, tau 1 / 2 / 50 ms | 1 / 0 / 0 (silent) | | | |

- **The relaxation has to sit in the band.** At tau 0.5 ms the corner is 320 Hz: the fundamental (58-175 Hz)
  meets the soft reed and the harmonics the stiff one. Slower (a plain stiffer reed) goes silent; faster or
  weaker (today's reed at a nearly-shut point) goes to the octave. That is why the earlier one-number changes
  missed it: each moved the stiffness at every rate.
- **It is a ridge**: a 3-5, tau 0.3-0.7 ms, opening 0.12-0.2. Two of three numbers off and the note is gone.

All 20 notes at pp, mf, ff (the opening the same at every dynamic):

```sh
uv run python scripts/woodwind/bassoon_reed_dyn.py two --jobs 10 --dyns pp mf ff \
    --variants a4_t0.5_o0.3 a4_t0.5_o0.2 a4_t0.5_o0.15 a4_t0.5_o0.12 \
    --notes A#1 B1 C2 C#2 D2 D#2 E2 F2 F#2 G2 G#2 A2 A#2 B2 C3 C#3 D3 D#3 E3 F3    # 240 notes, 10 min
```

| a 4, tau 0.5 ms | whole pp / mf / ff | median abs c | shut | re main's ff (TinySOL -17.3 / -9.0 / 0) | > 1 kHz re TinySOL | > 2 kHz re TinySOL |
|---|---|---|---|---|---|---|
| opening 0.3 | 0 / 6 / 11 | - / 57 / 61 | - / 0.11 / 0.10 | - / -9.9 / -6.1 | - / -6.4 / -2.2 | - / -0.4 / 0.0 |
| opening 0.2 | 14 / 17 / 16 | 34 / 39 / 36 | 0.10 / 0.14 / 0.14 | -18.9 / -11.2 / -7.0 | -8.2 / -4.0 / -3.0 | -1.6 / +1.4 / +0.3 |
| **opening 0.15** | **19 / 17 / 13** | 17 / 26 / 34 | 0.15 / 0.16 / 0.18 | **-17.8** / -12.3 / -7.2 | **+2.1** / -3.8 / -4.0 | +7.1 / +0.9 / -0.3 |
| opening 0.12 | 15 / 13 / 11 | 13 / 21 / 46 | 0.18 / 0.20 / 0.21 | -19.2 / -12.0 / -7.7 | +1.4 / -6.8 / -1.6 | +7.1 / +0.2 / +0.8 |

Opening 0.15: 49 of 60 whole notes (today 44: 15 / 15 / 14); the best opening per dynamic gives 52. What
it does not do:

- **It still shuts**, 10-21 % of the period at every dynamic. Darker and quieter, but not "never touching".
- **Its own ff is 7 dB under main's**, so its own pp-to-ff range at one opening is 10.6 dB (TinySOL 17.3). A
  louder ff needs a looser embouchure (0.3b finds one: -2.8 dB), which is a rule still to be made.
- **Pitch**: C#3, D3, D#3, E3 are 60-190 c flat at several settings (the fingerings that were already stuck
  75-100 c off in B1 are among them); medians 13-46 c. The volume lump was fitted for today's reed.
- **a and tau are `design: swept`.** No source gives them yet (1 below).
- No listening yet. The oboe's behavioural reed measured well and was heard "fake"; the ear is not optional.

### 0.3 The mass on the slit's height

Grothe (thesis p. 73-74, Fig. 4.12): "As the reed closes, the contact points between upper and lower reed
blade converge and the width w of the reed channel diminishes." A lens that keeps its curvature while its
height h falls linearly with the pressure has S ~ h^(3/2): his kappa of 1.47-1.48 (my reading, a
hypothesis). The moving thing is then the height. `h1` makes x = h / h0 the linear oscillator and S = S0
x^1.5: the same static law and the same resonance at rest, but the area lands on zero with no slope.

```sh
uv run python scripts/woodwind/bassoon_reed_dyn.py two --jobs 10 --dyns pp mf ff --variants h1 h1_o0.45 h1_o0.3 \
    h1_o0.2 h1_a4_t0.5_o0.15 h1_a4_t0.5_o0.2 h1_a2_t0.5_o0.3 h1_a2_t0.5_o0.2          # 144 notes, 5 min
```

Six notes, whole notes at pp / mf / ff (medians at pp):

| variant | whole / 6 | pp shut | pp re main's ff | pp > 1 / > 2 kHz re TinySOL |
|---|---|---|---|---|
| today | 5 / - / - | 0.14 | -7.2 | +12.1 / +20.2 |
| h1 (today's lips) | 5 / 5 / 5 | 0.15 | -7.2 | +11.9 / +22.0 |
| h1, opening 0.45 | 3 / 4 / 4 | 0.17 | -7.1 | +11.9 / +21.1 |
| h1, opening 0.3, 0.2 | 2 / 2 / 2, 2 / 3 / 2 | 0.27, 0.28 | -11.9, -11.7 | +17.0 / +16.8, - |
| h1 + a 4, tau 0.5, opening 0.15 / 0.2 | 0 at pp (4-6 at ff) | | | |
| h1 + a 2, tau 0.5, opening 0.3 | 5 / 5 / 6 | **0.00** | -16.7 | -9.3 / -16.8 |
| **h1 + a 2, tau 0.5, opening 0.2** | **6 / 6 / 5** | 0.16 | -16.6 (mf -11.6, ff -7.4) | -2.6 / +3.3 (mf -0.7 / -1.2) |

- **Alone it changes nothing** (the same 5 notes, level and brightness as today). The smooth landing of the
  area is not what makes the brightness, and the closing's geometry is not a lever by itself.
- **With it the two-rate reed needs half the stiffness ratio** (a 2 where the area form needed 4). At
  opening 0.2, pp and mf sit on TinySOL's levels (-16.6 / -11.6 against -17.0 / -11.4); ff is 7.4 dB low,
  as before.
- **At opening 0.3 three notes never shut at pp**: C#3 and F3 at -16.7 and -11.3 dB, but 106 and 67 c flat,
  and E2 as a whisper (-39.7 dB). Never-shut whole notes at a real pp's level without the falsified slit
  (as A#2 and F3 in the map's window); not in tune.

### 0.3b All 20 notes with the mass on the height

```sh
uv run python scripts/woodwind/bassoon_reed_dyn.py two --jobs 10 --dyns pp mf ff \
    --variants h1_a2_t0.5_o0.2 h1_a2_t0.5_o0.25 h1_a2_t0.5_o0.3 h1_a2_t0.5_o0.45 h1_a1_t0.5_o0.45 \
    --notes A#1 B1 C2 C#2 D2 D#2 E2 F2 F#2 G2 G#2 A2 A#2 B2 C3 C#3 D3 D#3 E3 F3    # 300 notes, 16 min
```

Whole notes of 20 (of them within 50 c), medians over the whole notes; TinySOL's levels -17.3 / -9.0 / 0:

| mass on the height, tau 0.5 ms | pp | mf | ff | pp shut | re main's ff, pp / mf / ff | pp > 1 / > 2 kHz re TinySOL | mf | ff |
|---|---|---|---|---|---|---|---|---|
| today (area mass, a 0) | 15 (12) | 15 (11) | 14 (12) | 0.13 | -6.9 / -3.3 / 0 | +15.0 / +20.2 | | |
| **a 2, opening 0.2** | **20 (15)** | 17 (13) | 12 (8) | 0.14 | **-16.2** / -10.6 / -6.2 | **-0.3 / +0.2** | -4.4 / -2.6 | -4.5 / -3.8 |
| **a 2, opening 0.25** | 18 (14) | **18 (13)** | **16 (10)** | 0.11 | -15.7 / -10.0 / -5.9 | -1.0 / +1.3 | -5.0 / -1.8 | -4.0 / -2.3 |
| a 2, opening 0.3 | 13 (8) | 15 (9) | 16 (10) | **0.00** | -16.2 / -9.3 / -5.2 | -10.4 / -28.9 | -7.5 / -1.8 | -3.8 / -1.5 |
| a 2, opening 0.45 | 0 | 5 | 6 | | | | | |
| a 1, opening 0.45 | 18 (14) | 18 (13) | 14 (10) | 0.11 | -10.1 / -5.8 / **-2.8** | +5.4 / +9.1 | -0.5 / +4.7 | +0.2 / +4.2 |

- **pp: all 20 notes whole at opening 0.2**, at TinySOL's level within 1.1 dB and its energy above 1 and 2
  kHz within 0.3 dB (medians). The first setting of any reed here to do both.
- **A dynamic range appears with an embouchure that opens**: pp at a 2 and opening 0.2 (-16.2 dB), mf at
  0.25 (-10.0), ff at a 1 and opening 0.45 (-2.8): 13.4 dB from pp to ff (TinySOL 17.3; today 6.9), 52 of
  60 whole notes (today 44). Looser lips holding the blade less at ff is the direction 1.1 predicts, but
  these three points are picked from five settings, not a rule.
- **Never shut**: at opening 0.3, seven of the 13 whole pp notes never shut (E2, B2-D#3, F3), at TinySOL's
  level but too dark above 2 kHz (-28.9 dB) and with the bottom four notes silent. At 0.2 every note still
  shuts (14 % of the period).
- **Pitch is the open fault.** "Whole" accepts a note up to 150 c off. A2 and C#3-E3 sit 76-150 c flat at
  every setting (today's reed has D3-E3 77-139 c flat already; the two-rate reed adds A2 and C#3 and about
  20 c). Within 50 c: 15 / 13 / 8 at opening 0.2 against today's 12 / 11 / 12. The slow reed is softer
  than today's, which acts as extra volume at the reed; the volume lump was sized for today's reed and has
  not been retuned.
- **ff loses the bottom**: A#1-C#2 go to the octave at ff with a 2 at opening 0.2; a 1 at 0.45 keeps them
  and loses C3-F3 (150-218 c flat).

### 0.4 The strip across the tip: which part closes first

One strip of blade across the tip between the two rails, as a beam in cross-grain bending against the other
blade (its mirror), a parabolic rest gap, uniform pressure (`... bassoon_reed_dyn.py strip`, instant).
Thickness across the width from Ewell & Williams 2002 at 1-2 mm from the tip (mean: 0.73 of the centre at
mid-wing, 0.59 at the edge; reeds from 0.43 to 0.68 at the edge; the columns' places across the width are
not printed in the article: `provisional: model knowledge (centre, half, edge)`).

| profile (mid, edge re centre) | first contact at y / w | area left then | area at 1.2 pM | fitted kappa | viscous conductance at 4 % area re a full-width slit |
|---|---|---|---|---|---|
| uniform (1, 1) | 0.00 (centre) | 0.040 | 0.034 | 1.00 | 2.2 |
| Ewell mean (0.73, 0.59) | 0.58 | 0.019 | 0.016 | 1.00 | 2.0 |
| Ewell thin (0.65, 0.43) | 0.78 | 0.058 | 0.042 | 1.00 | 5.2 |
| Ewell thick (0.80, 0.68) | 0.44 | 0.010 | 0.010 | 1.00 | 1.3 |

- A flat strip pinned at the rails closes from the middle (or mid-wing with thin corners) and leaves side
  "eyes" of 1-6 % of the rest area that close slowly. The size is Grothe's residual (0.03 S_inf near pM,
  0.01 at 1.2 pM).
- **But it is the wrong reduced model.** It gives kappa 1.00 where he measured 1.48, and a contact that
  starts inside where his front view shows the contact points moving in from the corners. A flat strip is
  also about 50 x too soft: the blade's arch across the width carries the load (a curved strip is stiffer
  than a flat one by about 1.07 (s / t)^2 for a rise s and thickness t, here 10-30 x; `provisional: model
  knowledge (shallow-arch bending)`). **The smallest honest model is a shallow shell, not a strip of
  beams.** That is the check's use.

### 0.5 The lips' numbers

Gazengel et al. 2007 Table 1 (a human lower lip and their glycerin lip, at three tensions) beside Grothe's
slit stiffness under the lip (2.5-6.5 N/mm, thesis p. 83-84): `... bassoon_reed_dyn.py lips`.

| lip | relaxation c / (k_lip + k_blade) | the pair's natural frequency | Q | the lip's static yield k_blade / (k_blade + k_lip) |
|---|---|---|---|---|
| human, small tension | 0.59-0.99 ms | 153-199 Hz | 1.1-1.4 | 0.43-0.66 |
| human, medium | 0.53-0.63 ms | 512-559 Hz | 0.5 | 0.12-0.26 |
| human, high | 0.30-0.31 ms | 1088-1111 Hz | 0.5 | 0.03-0.07 |
| glycerin (artificial), small to high | 0.10-0.31 ms | 208-351 Hz | 1.8-5.2 | 0.29-0.90 |

- The human lip with the blade is a heavily damped body (Q 0.5-1.4) whose changeover sits at 0.3-1.0 ms:
  the range the two-rate reed needed (0.3-0.7 ms), from sources that had no part in the sweep. 0.7 puts
  these lips on a published reed and 0.8 on the tube: there it is the lip's mass that holds the blade.
- The artificial lip is underdamped (Q 2-5) and softer. Gazengel's own conclusion: its damping is too low
  and its compliance too large against the natural lip.
- These are one plate on one lip, the plate's area not the blade's: an order of magnitude, not a fit.

### 0.6 The oboe

The oboe's hook `ve:k0,a,tau_ms` with the static stiffness kept (k0 = 1), E4, G4, A4, C5, E5, A5 at mf, at
today's operating point and at R2's nearly-shut points (mean opening 0.15 and 0.25 S0). The hook does not
rescale the mass (the resonance rises by sqrt(1 + a)). 108 held notes.

```sh
uv run python scripts/woodwind/oboe_reed_response.py summary2 --src two_rate.json --pernote
```

| reed | point | plays / 6 | top band re Iowa | h1 re Iowa | opening's 1.3-1.7 kHz harmonics re h1 (real +5.8) |
|---|---|---|---|---|---|
| today | today's | 6 | +13.0 | +10.8 | -5.0 |
| today | 0.15 / 0.25 | 0 / 1 | | | |
| a 2, tau 0.1 ms | 0.15 / 0.25 | **3 / 4** | -8.0 / -5.7 | +17.1 / +15.7 | -19.0 / -18.0 |
| a 4, tau 0.1 ms | 0.15 / 0.25 | 1 / 1 | -27 / -16 | +17 / +18 | -33 / -59 |
| a 4 at tau 0.2 / 0.5 ms, a 8 | any | 0 (silent) | | | |
| every two-rate reed | today's | 0 (silent) | | | |

The register-holding carries over in part (3-4 of 6 where today's reed holds 0-1). The tone does not: the
oboe's fault is a fundamental too strong and a missing 1-2 kHz formant, and both get worse. Eighteen cells,
the tau a lip does not have (0.1 ms), nothing swept jointly: **inconclusive, leaning negative for the oboe's
E4-A5 problem.** The oboe is not this design's first target.

### 0.7 A published reed with a lip, replicated, then given human lips

Avanzini & van Walstijn 2004 (Part I) and van Walstijn & Avanzini 2007 (Part II), both in
`cache/woodwind/sources/bassoon/`, model a clarinet reed as a bar of measured thickness bending against a
measured lay, held by a lip, and then distil it into a lumped reed. Every parameter is printed. Their lip
is a water-filled balloon: a spring of 6.5e4 N/m^2 over 9 mm (585 N/m in all, 1710 um/N) and a damping
tuned to Worman's bandwidth, and no mass. Against Gazengel's human lip that is 2-150 x softer and 10-50 x
less damped.

`scripts/woodwind/reed_lip_bar.py` replicates it in the frequency domain (the static state with the lay's
contact, then the small-signal response around it), 70 s:

```sh
uv run python scripts/woodwind/reed_lip_bar.py
```

| the replica against the papers | ours | theirs |
|---|---|---|
| bare reed's first resonance | 1411 Hz | 1405-1408 Hz (Part I Table II) |
| stiffness per area at 500 / 1500 / 3000 / 5000 / 8000 Pa (1e7 N/m^3) | 0.74 / 0.78 / 1.00 / 1.29 / 2.02 | 0.75 / 0.75 / ~1.0 / ~1.3 / ~2.1 (Part II Fig. 3) |
| small-signal resonance at 1000 Pa | 1850 Hz | 1890-1910 Hz (Part II Fig. 5) |
| its half-power width | 2073 rad/s | 2750-3100 rad/s |
| rest tip opening at the printed lip position (3.85 mm) | 0.647 mm | 0.400 mm |

The statics match within 4 % once the lip is set for their stated rest opening, as they set it (the printed
lip position's datum is not ours: 6.05 mm in our coordinates). The damping is 30 % low.

Then one thing is relaxed: the lip's small-signal spring, damping and mass on the same 9 mm, the static
state kept. The tip's motion per pascal against its own static value:

| lip on the segment | static, um/kPa | 200 Hz | 300 | 500 | 800 | 1000 | 1200 | lag at 200 / 500 / 800 Hz |
|---|---|---|---|---|---|---|---|---|
| their balloon (no mass) | 129 | +0.1 dB | +0.2 | +0.7 | +1.8 | +2.9 | +4.6 | 1 / 2 / 4 deg |
| pinned at the lip (the limit) | 36 | 0.0 | 0.0 | +0.1 | +0.4 | +0.6 | +0.8 | 0 |
| **human, small tension** (6.3 g, 5.8 N s/m, 300 um/N) | 122 | +1.9 | +2.4 | **-10.7** | -5.7 | -3.0 | +1.5 | 17 / 28 / 5 |
| the same without its mass | 122 | -0.2 | -0.4 | -0.9 | -1.5 | -1.7 | -1.7 | 8 / 18 / 23 |
| the same without its damping | 122 | +2.7 | +18.1 | -14.2 | -5.8 | -2.7 | +15.4 | 0 |
| human, medium tension (2 g, 13 N s/m, 55 um/N) | 98 | -0.1 | -0.4 | -1.3 | -3.3 | -3.6 | -3.2 | 10 / 24 / 25 |
| human, high tension (2 g, 29 N s/m, 11 um/N) | 72 | 0.0 | -0.1 | -0.2 | -0.4 | -0.3 | -0.1 | 4 / 9 / 12 |
| glycerin, small / medium / high tension | 129 / 124 / 115 | +0.8 / +1.1 / +0.7 | +2.0 / +3.0 / +1.9 | +11.4 / +4.0 / +4.8 | -22.8 / -11.2 / -11.0 | -10.9 / -7.3 / -7.1 | -7.5 / -5.0 / -4.8 | 2-4 / 33-135 / 8-75 |

- **A lip with mass makes the reed two-rate; their lip does not.** With the balloon the tip's compliance is
  flat up to the reed's resonance: no two rates, which is why Part II could distil the distributed reed
  into one mass with a static stiffness law. With a relaxed human lip the tip moves 3-11 dB less from 400
  to 1000 Hz than at rest (the fast stiffness 1.4-3.4 x the slow): at 500 Hz the blade is as good as
  pinned at the lip.
- **It is the lip's mass that holds the blade, not its damping.** Without the mass the same lip gives 1-2
  dB. Without the damping the mass still holds but rings (+18 dB at 300 Hz). The damping's work is to
  flatten the lip's own resonance. So the first-order relaxation of 0.2 is the wrong form: the lip is a
  damped mass that the reed carries, soft below its resonance and held above it. 0.8 tests that form.
- **The limit is the reed's.** Pinning the blade at the lip stiffens this reed 3.6 x, so a is at most 2.6
  here. What the bassoon's blade allows is the lab's number (section 4, V8).
- **A firmer human lip props the reed at every rate.** Medium tension: 1-4 dB of stiffening with a 10-25
  deg lag, from 500 Hz up; high tension: none, and the static compliance already down to 0.55 of the
  balloon's. A human lip "tight" by stiffening is no two-rate reed.
- **A glycerin lip rings in the band**: 4-11 dB more motion at its resonance (400-500 Hz), then a notch of
  9-23 dB. The artificial lip is neither the balloon's plain spring nor the human's damped body.
- An observation for the oboe (not a claim): the medium human lip's response, flat within 4 dB to 1.5 kHz
  with a 10-25 deg lag, is the shape of R0's measured reed (flat to 1.7 kHz, 15-35 deg).
- Limits: a single reed in one dimension; Gazengel's values were taken under a plate, not a reed; the
  pressure is uniform along the reed as in the paper; the static state is the balloon's for every lip.

### 0.8 The lip as a damped mass, on the bassoon's tube

The slow branch of 0.2 follows the reed through a damped mass in place of the first-order relaxation:
z'' + (w_l / Q) z' + w_l^2 (z - S) = 0. Variants `l<Hz>_q<Q>`; the mass on the height, a 2, opening 0.2,
six notes at pp. Gazengel's human lips with the blade resonate at 153-1111 Hz with Q 0.5-1.4, the glycerin
lip at 208-351 Hz with Q 1.8-5.2 (0.5).

```sh
uv run python scripts/woodwind/bassoon_reed_dyn.py two --jobs 10 --variants h1_a2_l150_q1_o0.2 \
    h1_a2_l300_q1_o0.2 h1_a2_l500_q0.5_o0.2 h1_a2_l1000_q0.5_o0.2 h1_a2_l300_q4_o0.2 h1_a1_l300_q4_o0.2 \
    h1_a1_l300_q1_o0.2 h1_a2_l300_q1_o0.3                                             # 48 notes, 2 min
```

| the lip's resonance and Q | whole / 6 at pp | shut | re main's ff (TinySOL -17) | > 1 / > 2 kHz re TinySOL |
|---|---|---|---|---|
| 150 Hz, Q 1 | 0 | | | |
| 300 Hz, Q 1 | 5 | 0.14 | -21.9 | -8.0 / -1.8 |
| **500 Hz, Q 0.5** | **6** (C2 a whisper, -44.6 dB) | **0.04** | -18.4 | -13.2 / -12.8 |
| 1000 Hz, Q 0.5 | 3 | 0.21 | -13.5 | +3.0 / +3.0 |
| **300 Hz, Q 4** (an under-damped lip) | 3 | 0.27 | -12.4 | +1.6 / +8.6 |
| 300 Hz, Q 4, a 1 | 2 | 0.29 | -11.5 | +0.4 / +13.0 |
| 300 Hz, Q 1, a 1 | 5 | 0.23 | -16.0 | +3.5 / +9.3 |

- **The damped-mass form holds the register as the relaxation did**, with the lip's numbers inside
  Gazengel's human range (300-500 Hz, Q 0.5-1) in place of a swept time. At 500 Hz and Q 0.5 three notes
  never shut (C#3, F3, and C2 as a whisper) and the others shut 9-13 %.
- **An under-damped lip does not**: at Q 4 the reed shuts 27-29 % of the period, plays 2-3 of 6, and is 5-10
  dB louder and brighter. That is the direction the rig-against-player argument needs (1.1): the same
  reed, the lip's damping changed. Six notes; a direction, not a proof.
### 0.8b All 20 notes with the lip as a damped mass

```sh
uv run python scripts/woodwind/bassoon_reed_dyn.py two --jobs 10 --dyns pp mf ff \
    --variants h1_a2_l500_q0.5_o0.2 h1_a2_l500_q0.5_o0.25 h1_a2_l300_q1_o0.2 h1_a2_l300_q4_o0.2 \
    --notes A#1 B1 C2 C#2 D2 D#2 E2 F2 F#2 G2 G#2 A2 A#2 B2 C3 C#3 D3 D#3 E3 F3    # 240 notes, 12 min
```

Whole notes of 20 (within 50 c), medians over the whole notes; the mass on the height, a 2, opening 0.2:

| the slow branch | pp | mf | ff | pp shut | re main's ff, pp / mf / ff (TinySOL -17.3 / -9.0 / 0) | pp > 1 / > 2 kHz re TinySOL | mf |
|---|---|---|---|---|---|---|---|
| today's reed (none) | 15 (12) | 15 (11) | 14 (12) | 0.13 | -6.9 / -3.3 / 0 | +15.0 / +20.2 | |
| first-order, 0.5 ms (0.3b) | 20 (15) | 17 (13) | 12 (8) | 0.14 | -16.2 / -10.6 / -6.2 | -0.3 / +0.2 | -4.4 / -2.6 |
| **damped mass, 500 Hz, Q 0.5** | 17 (13) | 18 (12) | 16 (10) | **0.02** | -18.8 / -12.1 / -7.4 | -18.7 / -20.9 | -10.2 / -6.5 |
| damped mass, 300 Hz, Q 1 | 17 (12) | 15 (9) | 13 (8) | 0.06 | -20.4 / -12.9 / -8.2 | -11.4 / -11.5 | -11.9 / -9.2 |
| **damped mass, 300 Hz, Q 4** | **7 (3)** | **6 (3)** | **5 (2)** | 0.27 | -13.7 / -9.1 / -4.9 | +2.4 / +8.8 | -9.4 / +9.2 |

- **With the lip as a damped mass the pp reed all but stops shutting**: a median of 2 % of the period at
  500 Hz and Q 0.5, and eight of the 17 whole pp notes never shut (six at a real pp's level; C2 and C#2 as
  whispers). 51 of 60 whole notes. This is the nearest thing yet to the handoff's target state: in the
  register, nearly shut, not touching, at TinySOL's level, with the static law untouched.
- **It overshoots the darkness**: 11-21 dB under TinySOL above 1 and 2 kHz at pp, 6-10 dB at mf. The
  first-order form sits on TinySOL's brightness and shuts 14 %. A real lip is neither (0.7): where
  between them it falls is the lab's to say, and the ear's.
- **An under-damped lip fails across the range**: 18 of 60 whole notes; the low notes lock to the octave or
  to pitches 740-1010 c up (the lip's own resonance takes over), the reed shuts 27 % of the period. The
  one change is the lip's Q, 1 to 4: Gazengel's human lip to his glycerin one.
- Pitch as in 0.3b (E3 and its neighbours 150-230 c flat; nothing retuned). Opening 0.25 at this setting
  is too open at pp (9 whole notes, whispers).

### 0.9 Heard, then retuned (2026-12-07, after the design; the tables in reed_lab/README.md)

The user heard the first take (`listen/first_take/`): the tuning and the attacks come first; the dark reed
"sounds like a bassoon that's missing the nasally mids that the real bassoon has". What followed, still in
the check script (`v<x>`: the volume lump x x; `s<x>_c<ms>`: the embouchure starts at the opening x and
closes over c ms; `p<x>`: the breath's overshoot x x):

- **The retune is the volume lump off.** The lump is worth 16 c at E2 and 82 c at E3 on these reeds; without
  it they sit on today's pitches or nearer. What stays off (A2, D3-E3 flat, B2 and F3 sharp, 50-140 c) is
  the tube's or today's too. Hypothesis: the two-rate reed's lag is the equivalent volume the lump stood in
  for (Grothe's 1.9 cm^3 against our plain reed's 1.2).
- **With it off, the first-order reed** (opening 0.2 at pp, 0.25 at mf, a 1 at 0.45 at ff) **holds 59 of 60
  whole notes** (today 44), 48 within 50 c (today 35), at -15.9 / -9.5 / -1.1 dB re main's ff (TinySOL -17.3
  / -9.1 / 0), within 4 dB of TinySOL's brightness at pp and mf. The dark reed holds 60 of 60 and never
  shuts on 15 pp notes, but its pp is nearly a pure tone (24-35 dB under TinySOL above 1 and 2 kHz).
- **Between them is a cliff, not a slope**: the neighbouring lips (500 Hz Q 1, 1000 Hz Q 0.5) shut 19-20 % and
  are brighter than TinySOL; 300 Hz Q 1 and 500 Hz Q 0.5 never shut and are 22-36 dB darker. The reed
  either beats or doesn't, and the user's "missing mids" is the non-beating side. A real pp is non-beating
  with the mids (the hand of God: a swing of 0.1-0.6 S0; ours swings 0.05-0.35): that is still not reached.
- **The attack is not fixed.** Onsets at pp: TinySOL 0.035 s (median; files trimmed), today's 0.07 s, the
  first-order reed 0.18 s, the dark one 0.37 s. An embouchure that starts open and closes in 50 ms
  (provisional: model knowledge) gives 0.14 and 0.15 s; the breath's overshoot does not help.
- The second take (retuned, the open attack) is in `listen/`, awaiting the ear.

## 1. The hypotheses, ranked

The target, restated: hold the register with the reed nearly shut, quiet and dark, while the static area
and flow stay Grothe's. "For" and "against" are evidence; everything about mechanism is a hypothesis until
section 4's ladder is passed.

### 1.1 The lips as bodies (rank 1)

The claim: under a player's lips the blade has two rates. Slowly, the lip yields and the whole blade bends
from the wire. Fast, the lip's mass holds the blade where the lip sits, and only the tip beyond it moves.
The static law is unchanged; the oscillation meets a stiffer, lighter reed. Lumped, that is 0.2, and in
its truer form 0.8.

- **For: the mechanism exists in a published reed model with sourced lips** (0.7). Their own massless lip:
  none. A relaxed human lip: the fast stiffness 1.4-3.4 x the slow from 400 to 1000 Hz. A glycerin lip: a
  ringing resonance in the band. On the bassoon's tube the human-like damped mass keeps the register with
  the pp reed barely shutting, and the under-damped one loses the range (0.8b: 51 against 18 of 60).
- **For: it answers the handoff's question from the literature.** "A lumped reed with Grothe's static law
  slams. Does a distributed one with the same static law?" Part II's finding is that a one-mass reed with
  the distributed reed's static stiffness law reproduces the distributed reed closely (the exceptions are
  mid-amplitude cases with higher modes), and "quasi-static simulations provide an accurate description of
  reed motion" (Part I). Our fast reed is already that kind of reed. So distribution alone is not the
  lever; what their model leaves out is the lip as a body, and that is where the effect appears.

- **For.** The two-rate reed is the first change that holds the register at the nearly-shut point (0.2,
  0.3b: 20 of 20 at pp on TinySOL's level and darkness). The changeover time it needs is the one sourced
  lips give (0.5). The best ff setting found holds the blade less (a 1, a wider opening), as looser lips
  would. Gazengel measured a lipped reed as
  a two-degree-of-freedom system (about 1200 Hz, heavily damped, and about 4000 Hz, "the first flexural mode
  of the reed pinched at the lip position"). The oboe's R2 fit of the real reed's response, left free, drove
  the static stiffness to its floor (a slow reed far softer than the fast one). Grothe 2014 (p. 85): "Tight
  embouchures, with small slit heights, are required to play softly"; Grothe 2012: a bassoonist raises the
  lip force by about 40 % from forte to piano.
- **For: it explains the artificial mouth.** Grothe's rig presses one lip on one blade of a reed clamped at
  its tail; the other blade is free (thesis p. 82, Fig. 4.18 (b)). At most half the reed is lip-held, by a
  lip 5-11 x less damped than a human's. Every reference our bassoon matches is that rig, and it beats at pp;
  every human-played reference is darker. His footnote 12: "the dynamical properties, most notably damping,
  of the upper lip play a role in fine-tuning of the sound color."
- **Against.** The stiffness ratio is unsourced. From 0.5, a = R x (the lip's static yield), where R is how
  much softer the free blade is than the blade propped at the lip (its compliance ratio less one). An a of
  2 needs R of 3-5 with a relaxed lip and 8-17 at medium tension; a firm lip (yield 0.03-0.07) gives
  almost nothing. 0.7 confirms it on the clarinet reed: the limit there is 2.6 (the blade pinned), a
  medium lip gives 0.2-0.5, a firm one none. A tight embouchure in Gazengel's sense is a stiff lip, which
  lowers a: the claim needs "tight" to mean more force through a soft cushion, which is how players
  describe it (`provisional: model knowledge (double-reed pedagogy)`), not a measurement.
- **Against.** A human lip is no first-order relaxation. Its response has a bump below the held band and
  the reed's own resonances above it (0.7), and the held band on the clarinet reed is 400-1000 Hz, not
  everything above a corner. 0.8's damped mass is closer; the lab should hand the fast reed the real
  shape.
- **Against.** The rig's lipped blade should then be two-rate as well (its lip's mass holds it above
  200-350 Hz), yet our plain reed matches the rig's spectra with a = 0. A partial answer from 0.7 and 0.8:
  a glycerin lip rings in the band instead of holding, and an under-damped lip on the tube beats as today's
  reed does. The lab must still show it for the rig itself (section 4, V8), or the hypothesis loses its
  explanation of the rig.
- **Against.** It still shuts 10-21 % where it plays best; it flattens A2 and C#3-E3 further; the ridge is
  narrow; the oboe's check is mixed (0.6); R0's flat compliance from 200 Hz to 1.7 kHz allows a step only
  below its band.
- **Not the cane.** A material that is 3 x stiffer at 300 Hz than at rest is not wet cane (loss factors of
  a few percent: `provisional: model knowledge`; Obataya & Norimoto 1999 unfetched), and Grothe's reed is
  plastic. Grothe calls viscoelastic creep "a long-term effect".

### 1.2 The closing across the width (rank 2: a helper, and the lab's static backbone)

- **For.** It is measured: the contact points converge (Fig. 4.12), kappa is 1.48, the equivalent stiffness
  rises near closure (Fig. 4.19 (b)). With the mass on the height the two-rate reed works at half the
  stiffness ratio, holds all 20 pp notes, and at a wider opening seven pp notes stop shutting (0.3b).
- **Against.** Alone it changes nothing (0.3, `h1`: 5 of 6, -7.2 dB, +11.9 dB above 1 kHz).
- **The reconciliation the handoff asks for.** Ewell's thin corners and Grothe's front view agree: the slit
  closes from the corners inward, the open width shrinking as the height falls. Grothe's "lateral gaps"
  need not be lateral. His detection limit is 0.03 mm of slit height and about 0.2 mm^2 of area, and
  undetected heights were set to zero (his footnote 10). A slit 0.02-0.03 mm high across 7-14 mm is 0.1-0.3
  mm^2: the whole excess he measured near pM. He reports the flow above pM as linear in the pressure, which
  is viscous flow through a thin gap, not a jet. So: the blades come within tens of micrometres and stop
  closing easily; where across the width the last gap sits, his data cannot say. The lab's static shell
  must give both the converging contact and a last gap of that size.

### 1.3 The corners' pressure from a round embouchure (rank 3: the static route to a small zeta)

A hypothesis from 0.1: the dark window is a small zeta at a moderate gamma_m, and closing the slit's height
cannot reach it (zeta falls as the root of the height). Narrowing the slit from its corners can: S0 falls
with the width while the shortened span stiffens. A round embouchure pressing the rails does that; the
rig's flat lip module does not. No check run; the shell gives it for free (the lip patch's pressure across
the width is one parameter). Against: the plain-reed window is narrow even when reached (0.1).

### 1.4 The air in the last gap (rank 4: makes "never touching" literal, not a register lever)

- A squeeze film stops the blades in the last 10-20 um (the film's pressure ~ mu L^2 v / h^3: about 2 kPa at
  20 um and 18 kPa at 10 um for a 1 mm land closing at 1 m/s; `provisional: model knowledge (Reynolds
  lubrication)`). That is inside Grothe's blind zone, so it does not contradict his static area as the full
  viscous slit (`vs1`) did.
- It acts for tens of microseconds: content above 5 kHz, not the 1-2 kHz brightness. The oboe's squeeze film
  reshaped the area and not the flow (reports/woodwind/oboe_edge/).
- In the lab it replaces the hard contact's invented stiffness, and the gap's viscous flow gives the static
  tail (V2). The slit's length is no longer a free number: it is the integral of 1 / gap^3 along the
  channel, from the geometry. The air's inertia in the slit is about 40 us (slit length over jet speed):
  above 4 kHz, not a lever.

### 1.5 Friction where the blades meet (rank 5: an option, off)

Grothe's closing pressure differs by about 1 kPa between rising and falling pressure at every embouchure
(p. 85: "possibly due to friction between the lateral contact areas of the reed blades"). Dry friction
resists small motion and not large (my reasoning, untested): it would raise the threshold and make the
onset more abrupt, the opposite of what a pp needs. Worth one option in the lab because it is measured and
because it may be part of why the rig has no quiet state.

### 1.6 Two blades, more modes, uneven cane (rank 6: variety)

Ewell's two blades agree within 8 %; the next mode under a lip is near 4 kHz. These shape one reed against
another (the crow, the two darkest reeds having the thinnest corners) and belong in the lab as inputs, not
as the pp's mechanism. The one large asymmetry, one lip against two, is 1.1's.

### 1.7 Ruled out before this session

The player as a controller, the airway, the bore's upper peaks, the lipped resonance's place, damping, a
leak, a soft contact, the viscous slit over the whole opening (falsified by Fig. 4.16), a plain viscoelastic
lag at stiffness ratios up to 2.5 on the oboe.

### 1.8 "It can't be reached in a reed model"

The honest bound is the hand of God. A real pp's opening forced into our loop gives -13.7 dB re ff (TinySOL
-16.6) and 1-2 kHz within +3 / +9 dB of TinySOL (reports/woodwind/bassoon/pp/README.md). No reed model can
do better than its own reed's motion being exactly right, so about 3 dB of level and 3-9 dB of 1-2 kHz
belong to something else: the flow law at small openings (a jet contraction that changes with the opening:
Chatziioannou & van Walstijn 2008 do this for the clarinet), the tube's loss, or TinySOL's room and
microphone. The two-rate reed is already at that bound in level and above-1-kHz energy at pp, which is a
reason to stop asking the reed for more there.

What would settle the reed's part by measurement:

- **A lipped reed's compliance against frequency, human lips against artificial**, 50 Hz to 2 kHz. The
  two-rate claim predicts a step of (1 + a) between about 150 and 600 Hz under human lips and a smaller or
  resonant one under a glycerin lip. Methods that exist: Gazengel's vibrometry of the tip against the
  mouthpiece pressure; Grothe 2012's impedance of the lipped reed from its outflow end (his Fig. 4 reports
  only the resonance and Q).
- **A player's slit filmed from the front at pp with the mouth and reed pressures** (Ishibashi & Idogawa's
  method). Their soft G2 is the only such record we have; it shuts briefly (the opening is under 10 % for
  0.6-1.1 ms), so a real reed's "never touching" is already a matter of resolution.

Neither can be made at home on a bassoon. They are literature questions (see "Sources to fetch").

## 2. The model

### 2.1 The smallest model that can show the effect

Three models, each the smallest for its question. Only the third steps in time.

- **L0 (the published bar, built: `reed_lip_bar.py`).** Avanzini & van Walstijn's reed, replicated (0.7).
  It already answers whether a lip with mass makes a reed two-rate. It is a clarinet's reed on a lay: for
  the bassoon it is the method's proof, and the test bed for each lip model before the shell has it.
- **L (linear, frequency domain).** One blade as an orthotropic shallow shell on the symmetry plane, clamped
  at the wire, with lips as a foundation with mass. Output: the opening's area per pascal against
  frequency, with and without each lip. Answers 1.1 (the stiffness ratio the bassoon's blade allows, the
  held band) and 1.3. Two blades when the lips differ (the rig).
- **S (static, nonlinear).** The same shell with large deflection (the arch flattens), contact between the
  blades, the lip force. Output: the area and the flow against pressure, the contact line, the lip-force
  tables. Answers 1.2 and Grothe's static curves.
- **T (time domain).** The shell reduced to 12-20 modes a blade with contact and the gap's air at the nodes,
  on the tube. A full explicit plate only as T's reference on a few notes.

A strip of beams across the width is ruled out by 0.4 (wrong contact order, kappa 1.00, 50 x too soft
without the arch). A single beam along the blade cannot close across the width. The shell is the least
that carries the arch, the thickness field, the lip patch and the contact line together.

### 2.2 The blades

| quantity | value | source |
|---|---|---|
| thickness field, cane | 15 stations (1-26 mm from the tip) x 5 across x 2 blades x 8 reeds; centre 0.22 mm at 1 mm, 0.42 at 4 mm, 0.60 at 8 mm, 0.69 at 20 mm, 0.79 at 26 mm; edges 0.52-0.62 of the centre in the first 4 mm | Ewell & Williams 2002, `data/datasheets/ewell_2002_tables.csv` (units inferred, 0.01 mm) |
| where the 5 columns sit across the width | centre, half, edge | `provisional: model knowledge (...)`; Ewell & Goranson 2000 unfetched |
| tip width, blade length | 14.5-16.8 mm, 25-28.5 mm | Ewell & Williams 2002 |
| the arch: rise of each blade | half the aperture: 1.0 mm at 1 mm from the tip (0.76-1.27) to 2.4 mm at 26 mm | Ewell & Williams 2002 (aperture 2.03 to 4.83 mm) |
| the arch's shape across the width | parabolic at the tip, to the round tube at the wire | Grothe 2014 Eq. 4.1 (the slit a parabola); the rest `provisional: model knowledge (...)`, checked against `cache/woodwind/sources/bassoon/images/` |
| width at the first wire, the wire's place | about 9 mm, at the blade's end | `provisional: model knowledge (bassoon reed making)` |
| cane, wet: along / across the grain | 3.1 +- 0.4 GPa / 0.1 +- 0.05 GPa | Ukshini & Dirckx 2020 Table 2 (clarinet reeds, static bending); `web: https://pmc.ncbi.nlm.nih.gov/articles/PMC7602428/` |
| cane, dry | 5.0 / 0.5 GPa; the outer layers alone 15-24 GPa | the same; Karczewski et al. 2025 (in the cache) |
| cane's density | 779-965 kg/m^3 dry | Karczewski et al. 2025; wet `provisional: model knowledge (about 1000-1100)` |
| shear modulus, Poisson's ratio, loss factor | 0.3-1 GPa, 0.2-0.3, 0.02-0.05 | `provisional: model knowledge (...)`; Spatz 1997, Obataya & Norimoto 1999 unfetched |

The large spread between the static 3.1-5 GPa and the strips' 15-24 GPa is real uncertainty in the cane
values, not a typo: the cane reed's stiffness is fitted too (below), and the sources bound it.

**Grothe's reed (Selmer 270M, plastic) comes first**, because every validation number before the tube is
his. Its thickness field and material are unpublished. Take Ewell's field's shape scaled by one number, and
fit that number, the along-grain modulus and the across / along ratio (prior: polypropylene reeds 7.5 / 1.9
GPa, Ukshini & Dirckx Table 2) to:

- the bare resonance 1306 Hz and Qr 4.3 (thesis Table 3.2);
- S_inf 6.90-8.44 mm^2, pM 8.66-9.5 kPa, kappa 1.47-1.48 (Figs. 4.13, 4.15);
- the slit stiffness under the lip, 2.5 N/mm at 7 mm from the tip to 6.5 at 12 mm, and the assembly's
  2.5-4.5 N/mm (Fig. 4.19);
- the blades' pumping area Sr 26 mm^2 and the equivalent volume 1.9 cm^3.

Three or four unknowns against seven numbers: the fit can fail, which is the point. If no smooth field fits
them together, the shape assumption is wrong and the lab says so before any sound.

### 2.3 The boundary at the wire and the seams

- **The wire**: clamped (deflection and slope zero), both blades. Grothe's rig clamps the reed rigidly at
  its tail. A rotational spring is the option for cane (`provisional: model knowledge (...)`).
- **The seams** (the rails): the two blades bear on each other along their edges. Equal deflection, free
  rotation, the in-plane slip free; Coulomb friction on the slip as the option of 1.5, its coefficient
  fitted to the 1 kPa hysteresis.

### 2.4 The lips

A foundation under a patch of each blade: stiffness, damping and mass per area.

| quantity | value | source |
|---|---|---|
| human lip, whole: mass / damping / compliance | 2-6.3 g / 5.8-29 N s/m / 11-300 um/N | Gazengel et al. 2007 Table 1 |
| glycerin lip (the rig's kind) | 1.8-2.8 g / 0.7-2.7 N s/m / 163-1400 um/N | the same |
| a water-balloon lip on a clarinet reed | no mass / about 0.56 N s/m (16000 1/s on the segment, tuned) / 1710 um/N (6.5e4 N/m^2 over 9 mm, measured), centre 12 mm from the tip | Avanzini & van Walstijn 2004 Table I |
| the area those were measured over | the paper's plate | to read from the paper's figure; else `provisional: model knowledge (...)` |
| the patch's place | centre 7-12 mm from the tip | Grothe 2014 p. 82 |
| the patch's length along the blade | 8-12 mm | `provisional: model knowledge (lip contact)` |
| upper against lower lip | offset 10-15 mm (the overbite) | Grothe 2014 p. 82, Fig. 4.18 (a) |
| the lip force | 0.2-6 N by note and dynamic | Grothe 2015, `bassoon_b3.lip_force_n` |
| pressure across the width | uniform (the rig); edge / centre 1-3 (a round embouchure) | the rig: Grothe; the round one `provisional: model knowledge (...)`, swept |

Three configurations: the rig (one glycerin lip, the other blade free, clamped tail), a player (two human
lips with the overbite), and no lip (the bare reed's numbers).

### 2.5 Contact, the aperture, the flow, the loading

- **Contact**: the gap between the blades (rest gap less both deflections) cannot go negative. In S an
  active set; in T a film (below) with a stiff penalty behind it at the surface roughness (`provisional:
  model knowledge (a few um)`).
- **The aperture**: the integral of the gap across the tip. What a front view would see is the same integral
  over gaps above 0.03 mm (Grothe's limit), reported beside it.
- **The flow**, per strip of width across the tip: Bernoulli's drop and the viscous drop in series, the
  viscous one from the integral of 1 / gap^3 along the channel (no free length). Above about 0.1 mm the
  viscous part is small (so Bernoulli holds, as Fig. 4.16 shows); under 0.03 mm it dominates (so the flow is
  linear, as Grothe reports above pM). No recovery (his Sec. 4.1).
- **The film** in T: Reynolds' equation at the tip nodes, its pressure on both blades.
- **The loading**: the mouth's pressure on the outer face ahead of the lips, the lips' pressure under them,
  the room's behind them; the reed's inner pressure on the inner face (uniform; the jet's low pressure in
  the first few gap heights as an option). In the lumped reed the whole difference acts on one area; here
  the blade behind the lips feels the inner pressure alone.
- **The pumping**: the volume the blades sweep, from the deflection field (replaces `swept_length_m`); the
  blades' share of the 1.9 cm^3 comes out, it is not put in.

## 3. The numerics and the cost

Costs are estimates from operation counts and this machine's measured Python rates (the tube alone: 8 s a
1.5 s note idle, 17-27 s loaded). None is measured for the lab; M2 measures the first.

| model | size | step | a 1.5 s note or one case |
|---|---|---|---|
| L: shell, frequency domain | 400 nodes x 3 unknowns a blade (1 mm grid) | none | 0.1-0.5 s a frequency; a 50-point response in under 30 s (numpy, dense); two blades 8 x that |
| S: shell, static with contact | the same | 240 load steps x about 5 contact passes | 2-6 min a closing curve dense; seconds with a sparse solver |
| T: 12-20 modes a blade, contact at about 30 tip nodes | 40 states | the tube's 96 kHz (modes integrated exactly) | Python 2-3 s on top of the tube's 8 s; Rust under 1 s |
| the reference: explicit plate | 800 nodes | 0.3-0.7 us (15-31 steps a sample) | Python about 100 s; Rust 15-30 s |
| the reference, implicit (banded Newmark) | 800 nodes | the tube's | Python 1.2-1.5 min |

- **The explicit step.** A plate's stability limit is dt <= dx^2 / (4 h sqrt(E / (12 rho (1 - nu^2)))): for
  0.7 mm of 10 GPa, 800 kg/m^3 material on a 1 mm grid, 0.33 us; for wet cane at 3.1 GPa and 1050 kg/m^3,
  0.7 us. The thick back of the blade sets it, not the thin tip.
- **The published way for a reed of this kind** (Avanzini & van Walstijn 2004): an implicit scheme
  (their theta-scheme at 1/4, unconditionally stable, least frequency warping) at 200 kHz with 200
  sections of 0.17 mm, because explicit schemes need "extremely high sampling rates" for the spatial
  resolution the first resonance wants; their first resonance moves from 1364 Hz at 20 sections to 1405
  at 200 and 1408 at 400. The contact with the lay is an inelastic impulse (the colliding section's velocity taken out in one
  step) plus a stiff spring (1e8 N/m^2, the largest that stayed stable), found by iterating the contact
  set inside each step. T's reference takes this over in place of the explicit plate where it can.
- **The coupling.** The reed plugs in where today's does: the first node's implicit flow solve takes the
  aperture and the swept flow, and returns the pressure difference. An explicit plate sub-steps inside one
  tube sample with the pressures held. T needs no sub-step.
- **The GPU** has nothing to do: the system is 800 nodes. Rust only if T's Python cost blocks the 60-note
  grid (it should not: about 11 s a note against today's 8).
- **Can a quasi-static or modal reduction answer first? Yes, and it should.** L and S need no time
  stepping and carry V1-V5, V7 and V8 of the ladder. The pp question, as 0.2 poses it, is a
  frequency-response question: is the lipped reed 2-5 x stiffer above a few hundred hertz than at rest?

## 4. The validation ladder

A rung fails if its numbers are missed; the next is not climbed. Before the tube, on Grothe's reed in the
rig's configuration unless said:

| rung | what | pass |
|---|---|---|
| V1 area law (S) | Figs. 4.13, 4.15 | S_inf 6.90 mm^2, pM 8.66 kPa within 5 %; kappa 1.4-1.6; every measured point within his +-0.15 mm^2; the contact moves in from the corners (Fig. 4.12, to be digitized: equivalent width against height within 15 %) |
| V2 flow (S) | Fig. 4.16 (`grothe_2014_fig4_16_flow.csv`) | rms error above 4 kPa under 9 ml/s (Bernoulli 15.5, a fitted leak 9.0); the excess over Bernoulli 0.1-0.3 mm^2 near pM and 0.03-0.1 mm^2 at 1.2 pM; the fall from saturation -45..-55 ml/s per kPa (measured -50, Bernoulli -58); the flow above pM linear in pressure |
| V3 lip force and place (S) | Fig. 4.19, Tables 4.1-4.2 | slit stiffness 2.5 N/mm at 7 mm to 6.5 at 12 mm within 20 %; qA and pM against lip force at the five positions within 15 % (`bassoon_reed.QA_COEF`, `PM_COEF`); kappa 1.45-1.55 at every embouchure; pM proportional to the rest height; with friction on, a 1 kPa hysteresis |
| V4 dynamics (L) | Table 3.2; Grothe 2012 Fig. 4 (`bassoon_reed.FIG4_*`) | bare 1306 Hz within 5 %, Qr 4.3 within 30 %; lipped 1.79-1.84 kHz for rest heights 0.27-0.77 mm, falling to 1.40 kHz at 1.33 mm, within 8 %; Q rising 5.5 to 10 |
| V5 pumping (L) | Table 3.2, thesis Sec. 3 | Sr 26 mm^2 within his factor 2; the equivalent volume 1.9 cm^3 within 15 % |
| V6 the motion (T, on the tube) | Ishibashi & Idogawa 1985, G2 (reports/woodwind/bassoon/corners/) | closing 0.24-0.45 ms, reopening 0.14-0.60 ms, half-width 1.3-1.5 ms, under 10 % open for 0.6-1.1 ms; C2 / E2 spectra as today's match or better |
| V7 the oboe (L, the oboe's reed) | R0 (OBOE_REED_RESPONSE_PLAN.md) | 0.05 mm^2/kPa within 4 dB, flat from 200 Hz to 1.7 kHz; lag 15-35 deg |
| V0 the method (L0, done) | Avanzini & van Walstijn 2004 / 2007 | bare resonance within 1 % (1411 against 1405-1408 Hz: pass); static stiffness per area within 5 % from 500 to 8000 Pa (pass); lipped resonance within 5 % (1850 against 1890-1910 Hz: pass); its damping within 20 % (2073 against 2750-3100 rad/s: fail, 30 % low) |
| **V8 the prediction (L)** | 1.1 | the bassoon's blade pinned at the lip at least 3 x stiffer than free (the clarinet reed: 3.6 x); a player's two relaxed lips: the fast stiffness 2-3 x the slow (a 1-2, the settings of 0.3b and 0.8) over a held band that covers 300-1000 Hz, more held at pp's lip force than at ff's; the rig's one glycerin lip: a resonance in the band or under 1.5 x. **Fail: under 1.5 x for every sourced human lip, or the rig no different from the player.** |

V8 is the rung that can sink the leading hypothesis, and it is cheap. If it fails, the two-rate reed has no
physical source and stands or falls as a behavioural device by the ear alone (the user's call; the oboe's
behavioural reed fell).

On the tube, all 20 notes at Bn1's breath (pp, mf, ff), the player's configuration:

| target | pass |
|---|---|
| the register at pp | 18 of 20 whole notes, low notes within 20 c after retuning |
| the reed at pp | shut share (area under 1 % of the rest opening) under 5 %, and under 10 % open for no more than 1.1 ms (Ishibashi's soft G2). Never shut is the stretch target; the real record does not show it |
| level | pp -12..-20 dB re the same reed's ff, per note within 4 dB of TinySOL's |
| darkness | above 1 kHz and above 2 kHz within 5 dB of TinySOL's at pp and mf; 1-1.4 kHz growing 8-16 dB from pp to ff (TinySOL about 13; today 2.5) |
| nothing lost | today's whole notes at mf and ff kept note by note (15 and 14 of 20 today), ff's level within 2 dB of main's |
| the rig still matches | the rig's configuration keeps Fig. 5.17's formants and a reed pressure of 1.1-1.3 pm at both extremes |
| the ear | a pp / mf / ff ladder and a swell at -20 LUFS against today's and TinySOL's |

Where the cheap two-rate reed stands on these today (0.3b: the mass on the height, a 2 at opening 0.2 for
pp, 0.25 for mf, a 1 at 0.45 for ff): register at pp 20 of 20 (pass; today 15); level pp -16.2 and mf
-10.0 dB re main's ff (pass), 13.4 dB under its own ff (pass); above 1 and 2 kHz at pp -0.3 / +0.2 dB and
at mf -5.0 / -1.8 dB (pass); shut 14 % at pp (fail); ff 14 of 20 whole and 2.8 dB low, not today's notes
(fail); pitch, 5 pp notes over 50 c flat (fail before retuning); 1-1.4 kHz growth, the rig's configuration
and the ear (not measured). With the lip as a damped mass (0.8b: 500 Hz, Q 0.5) the shut share passes (2 %)
and the darkness fails the other way (-19 / -21 dB at pp); register 17 of 20 at pp (fail by one note).

## 5. The cheapest decisive experiments

1. **Done: the lumped two-rate reed** (0.2-0.3b, 0.8). Cost: this session's runs, about 65 minutes of
   machine time. Verdict: the lever exists in a lumped reed; a distributed model is not needed to show it.
2. **Done: the published bar with sourced lips** (0.7, model L0). Cost: 250 lines, 70 s. Verdict: a lip
   with mass makes a reed two-rate and the published massless lip does not; the damping decides whether it
   holds or rings.
3. **Next, the ear (M1).** Fold the two-rate reed (both forms) and the mass on the height into
   `bassoon_reed.py` behind switches, retune, find the opening per dynamic, render ladders at -20 LUFS. One
   session; the 60-note grid is 1.5-3 min idle. Decisive for whether the lab is worth building around this
   lever.
4. **Next, the source (M2, V8).** Model L on Grothe's reed and a cane reed with the three lip
   configurations. One session to build (L0 is its skeleton), seconds to run. Decisive for 1.1 on a bassoon
   reed.

3 and 4 are independent and either can go first. The ear is cheaper to act on and has sunk a
well-measured reed before, so my recommendation is M1 first.

## 6. The distillation

What to read off the lab and fold into the fast reed, each a field on `BassoonReed` that is off by default
(bit for bit today's):

| from the lab | the fast reed's field | read from |
|---|---|---|
| the lip-held blade | `fast_ratio` (a) with the lip as a second, damped mass (`lip_hz`, `lip_q`: 0.8); the first-order `relax_s` (0.2) only as the simpler stand-in | L0 and L: the compliance against frequency, fitted per lip force, position and tension |
| the closing across the width | `height_mass` (the mass on the height, 0.3); if S shows more, an effective mass against opening | S: the contact line and the moving width against the height |
| the last gap | a flow tail (a viscous conductance under a height) and a film in place of the hard contact | S: the residual flow against pressure (V2); T: the film's effect on the landing |
| the embouchure | a rule per dynamic for the opening and the ratio (pp: tight, a soft cushion; ff: open, less held) | L and S across lip force; Grothe 2015's forces |
| friction (if it matters) | a dead band on the area's velocity | S with friction on (V3's hysteresis) |

Then retune the volume lump and re-run the 60 notes, and `tests/woodwind/test_bassoon_reed.py` gains a
bit-for-bit test with every field off and a static-law test with them on.

**The method is published** (van Walstijn & Avanzini 2007), and the lab should follow it step for step:
the stiffness law from static runs of the distributed reed (their Fig. 3); the effective surface from the
swept volume, shown equal to the one from the potential energy (their Appendix A1); the mass and damping
from the response to a short pulse around the threshold pressure (their Fig. 5), then the lumped reed
checked against the distributed one under sine drives of several amplitudes and on a pulse (their Figs.
6-7). Two of their findings bear on us. A lumped reed with the static stiffness law and constant mass
reproduces the distributed reed well, which is the reed we already have. And against a reed with constant
stiffness and an abrupt stop, the stiffness law gives a smooth growth of the upper harmonics with blowing
pressure and a much wider range of pressures that sound: the clarinet's version of our missing growth from
pp to ff, there supplied by the lay and here, by 0.3b and 0.8, by the lips.

**The oboe** comes after the bassoon's ear verdict. It needs its own reed's geometry (no thickness field in
the repo: a source to find), V7 as the gate, and its two-rate settings found on K. 314's problem notes
through the existing `ve` hook in `scripts/woodwind/oboe_reed_edge.py` (no edit to `double_reed.py` or
`oboe.py`). Adoption there would re-fit the oboe's caches: the user's call, and 0.6 says not to expect the
bassoon's result to transfer as it is.

## 7. Milestones

Each ends in numbers or sounds the user can judge. Targeted tests only
(`tests/woodwind/test_bassoon*.py`); nothing replaces today's default before the ear says so.

- **M1: the two-rate reed, heard** (1 session). The fields of section 6's first two rows in
  `bassoon_reed.py`, off by default, tested bit for bit. Both forms of the slow branch: the first-order one
  (TinySOL's brightness, shuts 14 %) and the damped mass (barely shuts, too dark), and the lip's resonance
  and Q between them swept inside Gazengel's human range. The opening and ratio per dynamic found on the
  60 notes; the volume lump retuned. Ends in: the 60-note table against section 4's tube targets, and a pp
  / mf / ff ladder and a swell on three notes at -20 LUFS beside today's and TinySOL's. The ear decides
  whether the lab goes on around this lever.
- **M2: model L** (1 session). L0's damping brought within 20 % of the paper's first (V0). Then the linear
  shell with lips, fitted to Grothe's reed (2.2). Ends in: V4, V5, the linear parts of V1 and V3, and
  **V8's table** (the pinned / free ratio, the fast / slow ratio and the held band for the rig, a player,
  and each sourced lip), plus the round embouchure's zeta (1.3).
- **M3: model S** (1-2 sessions). The closing with contact and the gap's flow. Ends in: V1, V2, V3 with
  Fig. 4.12 digitized, and the picture of where the last gap sits.
- **M4: model T on the tube** (1-2 sessions). Ends in: V6, the tube targets on 20 notes for the rig and the
  player, the explicit plate agreeing with the modal reed on G2 at pp and ff.
- **M5: the distillation, adopted by ear** (1 session). The fast reed's fields set from M2-M4 with sources
  in place of the sweep; the 60 notes; listening files. If heard as better it becomes the default and the
  worse renders go.
- **M6: the oboe** (after M5). Its reed's geometry sourced, V7, the `ve` settings on K. 314's notes screened
  with `audit.py`, then the ear.

M1 and M2 can swap. If M1 is heard as fake and M2 fails V8, the two-rate reed is dropped and the lab's
remaining purpose is M3's static picture alone, which would not justify M4: say so then and stop.

## Sources to fetch

In the cache and read (the user's copies, `cache/woodwind/sources/bassoon/Modelling the mechanical response
of the reed-mouthpiece-lip system of a clarinet part 1.pdf` and `part 2.pdf`): Avanzini & van Walstijn 2004
and van Walstijn & Avanzini 2007. Part II's text layer is garbled; it was read from the page images. Used
in 0.7, 1.1, 2.1, 2.4, 3, 4 (V0) and 6.

No open copy found (for the user, if wanted):

- Chatziioannou & van Walstijn 2012, "Estimation of clarinet reed parameters by inverse modelling", Acta
  Acustica 98 (4), 629-639:

```
https://pure.qub.ac.uk/en/publications/estimation-of-clarinet-reed-parameters-by-inverse-modelling/
```

- Spatz, Beismann, Bruchert, Emanns & Speck 1997, Phil. Trans. R. Soc. B 352, 1-10 (Arundo donax
  mechanics).
- Obataya & Norimoto 1999, JASA 106 (2), 1106-1110 (cane's damping).
- Ewell & Goranson 2000 (the measurement method: where the five columns sit across the blade) and the IDRS
  crow recordings of Ewell's reeds: not searched this session.

None blocks M1 or M2. Ewell & Goranson matters for M3 (the corners' place).

## Open decisions (the user's)

1. **M1 or M2 first?** M1 (hear it; recommended) or M2 (source it). Both are one session.
2. **If M1 is heard as better before M2 passes V8**, may it become the default with the ratio tagged
   `design: swept` and the lip's resonance and Q tagged to Gazengel's range, or does adoption wait for the
   source? The rule "check against reality before calling a
   mechanism done" says wait; the levels and the darkness against TinySOL are a reality check of the result,
   not of the mechanism.
3. **The embouchure rule's freedom.** The pp wants a static opening of 0.2 of today's rest opening (0.25
   at mf, 0.45 at ff); Grothe's paired lips give 0.40-0.75. Departing from his measured lips is a change to
   a sourced default, justified only by the rig-against-player argument of 1.1.
