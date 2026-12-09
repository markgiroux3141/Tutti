# The bassoon's pp: leads 1-3 (2026-12-06)

The task: docs/woodwind/BASSOON_PP_HANDOFF.md. The model's pp is a quieter ff: 6 dB under ff
against TinySOL's 17, and +19 dB at 2 kHz. Leads 1-3 were worked in order. None of them gives the
pp. Lead 1 corrects the tube, but on the current reed and lips it costs the register.

## The target, restated

Grothe 2015 Fig. 4a against Fig. 3a (`grothe_2015_fig3_fig4.csv`, his five bassoons averaged): the
reed-pressure rms is **1.1-1.3 x the mouth pressure at both his softest and his loudest** (B1
0.87 / 1.19, D2 1.17 / 1.20, F3 1.12 / 1.23). The real reed is not softer at pp in that sense: its
pressure follows the breath, 7-12 dB over his 2.3x breath range. The handoff's "1.8 against 1.1"
is a level fault at every dynamic (main: 1.55 / 1.58 / 1.82 at pp / mf / ff).

What separates TinySOL's pp from its ff is the **spectrum**, median over the notes whole at both
(`bassoon_pp_probe.py --tilt main`; octave bands re the whole, pp minus ff, dB):

| | 500 | 1k | 2k | 4k | 8k |
|---|---|---|---|---|---|
| TinySOL radiated | +0.1 | -5.6 | -19.1 | -10.9 | -7.6 |
| main radiated | -0.6 | -1.4 | -3.2 | -6.4 | -7.5 |
| main reed pressure | -0.9 | -1.9 | -4.6 | -7.3 | -7.6 |

The model's source keeps one waveform at every dynamic: the reed pressure's centroid is 215 Hz at
pp, 232 at ff.

## Lead 1: the tube's wall loss (`--wall grothe`, behind the switch)

**The fault.** The measured peaks (thesis Fig. 2.14 e, g) are far broader than the engine's:

| Q | B♭1 56 | 119 | 180 | 241 | 306 | 370 Hz | F3 f1 |
|---|---|---|---|---|---|---|---|
| Grothe measured | 8.5 | 12.8 | 18.6 | 24.0 | 29.5 | 32.9 | 11.9 |
| Grothe computed (his plane-wave model) | 11.2 | 22.1 | 25.2 | 30.6 | 39.1 | 42.8 | 16.3 |
| engine | 31.7 | 33.2 | 36.6 | 37.4 | 44.5 | 48.0 | 21.7 |
| `GROTHE_WALL` | 10.6 | 14.9 | 19.0 | 21.5 | 27.8 | 31.1 | 10.8 |

- **A physics correction.** The engine puts all the wall loss in the cells' series (viscous)
  resistance. The boundary layer's thermal share, (γ-1)/√Pr = 0.438 of the viscous (Grothe Eq.
  2.38, Benade's air), belongs in a shunt at the nodes, where the pressure is. In a cone that is
  the narrow, pressure-dominated input. A 2.6-20.2 mm x 2.56 m cone's first peak gives Q 33 series-
  only, 27 split, 24.7 by a fine transmission line (the engine matches the line on a cylinder:
  6.3 / 6.0). `bore_impedance.WallLoss(thermal=True)`.
- **The fit** (`scripts/woodwind/bassoon_wall_fit.py` -> `wall_fit.json`): the heights and Q of
  B♭1's first six peaks and F3's first. The boundary-layer loss x 1.17 (Grothe p. 34: rough walls)
  plus a frequency-independent shunt of 0.026 Np/m at the reference radius (per wall area: leaks,
  porous wood). 1.1 dB rms. A loss scale alone can't follow the Q's climb (x 1.80: 1.6 dB rms,
  B♭1's first Q 14).
- **The loop.** `bassoon_reed.simulate(wall=...)` carries the same model. Its own impedance (P / Q
  under a noisy breath) matches `bore_impedance` to 1 % in frequency and 10 % in Q, with the engine's
  loss and with `GROTHE_WALL` (test_bassoon_reed.py).

**Played** (`wall.json`: the 60-note grid with the defaults plus `--wall grothe`):

| | main | wall |
|---|---|---|
| whole notes | 44 / 60 | **34 / 60** |
| rms c re A440 | 49 | 45 |
| reed-pressure rms / pm, pp / mf / ff | 1.55 / 1.58 / 1.82 | **1.26 / 1.44 / 1.60** (Grothe 1.1-1.3) |
| pp: prms / pm (the 7 TinySOL notes) | 1.81 | 1.36 |
| pp re ff (TinySOL -16.6 dB) | -6.3 | -6.0 |
| pp 1k / 2k / 4k vs TinySOL | +9.9 / +19.1 / +17.6 | +7.8 / +17.2 / +15.0 |
| closed share, median | 0.10-0.14 | 0.08-0.11 (Grothe 0.1-0.45) |
| harmonic centroid (TinySOL 608 Hz) | 855 | 819 |

- **Lost:** A#1 pp / mf and C2 mf / ff (silent: the loose lips no longer start them); G2 at every
  dynamic, G#2 pp, B2 mf / ff (the octave: the first peak is now damped more than the second);
  D3 pp; E3 mf. `describe.py` agrees from G2 up (G2 octave, D3 pp warble). F3 ff improves.
- **Ramps** (`ramps_wall.json`; mean lips, no lump, as `ramps.json`): notes start at 2.8-3.3 kPa
  (2.4-3.2) and stop at ~1.1 kPa (0.6-0.9). The hysteresis narrows. The onset is still inverse.

The tube now matches the measurement, and the reed's level matches Grothe's at every dynamic. But
on Grothe's lips the register is less stable, and pp's spectrum is unchanged.

## Lead 2: the embouchure at the playing dp

`embouchure(at_dp_pa=pm - mean p_reed)` (Grothe Tables 4.1-4.2 read where the reed plays): ζ falls
3-12 % (B1 pp 1.51 -> 1.44, G2 pp 1.34 -> 1.23, F3 pp 1.30 -> 1.15). That is `flow_coef` 0.9-0.95;
softness needed ~0.6. Small. Sourced, so a candidate to combine; not probed alone.

## Lead 3: the theory (Dalmont, Gilbert & Kergomard 2000; Kergomard 2016, 2019; Guillemain 2004)

- A conical instrument's onset is inverse. DGK 2000 Eq. 11 (after Grand, Gilbert & Laloë 1997): it
  is direct if C < -2B² / (3 (Y2 - Y1)), with B and C the flow's Taylor coefficients and Y1 / Y2
  the admittance at F1 / 2F1. The paper (p. 26): "direct for cylindrical instruments and inverse for
  conical instruments".
- Losses raise the threshold but leave the onset inverse (their N = 2 lattice with dissipation).
- ζ and the flow law enter only through B and C. A smaller ζ, or the 1.5 exponent, helps only
  marginally at ζ 1.2-3.
- The cone starts near full amplitude: 68-89 % of the breath for N = 2-4 (p. 15). Their
  experiments: hysteresis, and a spectrum that barely changes with the breath.
- **The one route they give** (p. 26): "with a very tight embouchure a direct bifurcation can be
  observed with a saxophone: this may have a relation with the 'subtone' playing technique which
  allows to play pianissimo". The lip's damping on the reed is observed there, not modelled.

**Probe: the lip's damping at pp.** The reed's Q at pp only, down to the firmest human lip
measured (q_r 1.54, Q 0.65: Gazengel et al., cited by Karkar, Vergez & Cochelin 2012; Grothe's
artificial lip gives 5.5):

| Variant | whole | prms / pm | pp re ff | 1k / 2k / 4k vs TinySOL pp |
|---|---|---|---|---|
| base (Q 5.5) | 7/7 | 1.81 | -6.3 | +9.9 / +19.1 / +17.6 |
| Q 2 | 7/7 | 1.79 | -6.4 | +9.5 / +18.9 / +17.5 |
| Q 1 | 7/7 | 1.74 | -6.5 | +8.6 / +18.4 / +17.0 |
| Q 0.65 | 7/7 | 1.70 | -6.9 | +7.4 / +18.0 / +16.8 |
| wall, Q 2 | 6/7 | 1.34 | -6.1 | +7.2 / +16.8 / +14.3 |
| wall, Q 1 | 4/7 | 1.25 | -6.4 | +7.6 / +16.3 / +15.1 |
| wall, Q 0.65 | 4/7 | 1.20 | -7.2 | +6.4 / +15.1 / +12.4 |

Falsified: even a heavily damped reed leaves pp's 2 kHz where it was, and with the wall loss
D2-D#2 then don't start. In this model the 2 kHz energy is not the reed's resonance. It comes from
the corners of the cone's Helmholtz-motion waveform, which the flow law makes and the tube shapes.

## Lead 4: the attack

Not run: it needs a soft branch to land on, and none exists.

## Decision 10 (a): the hand of God (2026-12-06, `scripts/woodwind/bassoon_pp_god.py`)

What must the reed do at pp? Five notes have TinySOL pp and ff and play whole at both in main:
C#2, D2, E2, G2, C#3.

- **The implied source ('ratio').** TinySOL's pp / ff ratio per harmonic is the player's change at
  the source (the tube cancels). Applied to main's ff reed flow, with main pp's phases.
- **The implied reed.** Its pressure comes through the loop's own input impedance at main pp's
  working point, and its opening from Bernoulli inverted at Bn1's pp breath.
- **'abs'** is a cross-check that leans on our tube's transfer: TinySOL's pp through the inverse of
  main pp's flow -> radiated transfer.
- **'own'** is the control: main's own pp flow put through the same inversion.

**What the real reed must do at pp** (the implied source; main pp for comparison):

| | main pp | implied ('ratio'), C#2 / D2 / E2 / G2 / C#3 | 'abs' |
|---|---|---|---|
| closed share | 0.10-0.17 | **0 on every note** | 0 (C#3 0.05) |
| opening S / S0 | 0 -> 1.1-1.5 | **0.11-0.14 -> 0.5-0.75** (D2 0.01 -> 1.5) | 0.02-0.18 -> 0.45-1.5 |
| flow min / mean | -0.6..0 | +0.05..+0.67 (the flow never stops) | -0.05..+0.69 |
| reed-pressure rms / pm | 1.4-1.8 | 0.50-1.31 (median 0.68) | 0.17-1.49 (0.94) |

The real pp is a **non-beating** regime: the reed swings about half as far as ours and never
shuts. The implied reed pressure is a little under Grothe's softest (1.0-1.2 x for these notes):
TinySOL's pp is softer than his artificial mouth's minimum, or our tube's impedance is high.

**Forced into the closed loop** (the implied opening imposed, `simulate(forced_area_m2=...)`; the
tube, the flow law and the blades' pumping as main's). Medians:

| Variant | pp re main ff (TinySOL -16.6 dB) | prms / pm | closed | 1k / 2k / 4k vs TinySOL pp |
|---|---|---|---|---|
| main pp (played) | -6.3 | 1.81 | 0.10 | +9.9 / +19.1 / +17.6 |
| 'own' (control) | -6.5 | 1.82 | 0.14 | +10.2 / +21.3 / +31.3 |
| **'ratio'** | **-13.7** | 0.70 | 0 | **+2.7 / +9.1** / +19.7 |
| 'abs' | -9.6 | 0.96 | 0 | +2.3 / +9.1 / +19.9 |
| 'ratio_tphase' (TinySOL's phases) | -13.6 | 0.54 | 0 | +7.3 / +20.5 / +29.9 |

- **The control holds below ~3 kHz.** 'own' gives main's pp back: level within 0.2 dB, 1k / 2k
  within 2 dB. Above that, the inverted opening's corners (where it shuts, or clips at 1.5 S0)
  add +14 dB at 4 kHz. The forced runs' 4-8 kHz bands are not evidence.
- **'ratio' inherits main ff's 4 kHz excess** (+16 dB re TinySOL's ff, the known chimney region).
  Its 4 kHz says nothing about pp.
- **'ratio_tphase' is not usable.** TinySOL's phases make peaky openings that clip (8-15 % of the
  period), and their corners bring the brightness back.
- **Screen** (`describe.py`, G2 up): every forced note reads "note", except G2 'ratio'
  ("in-between"; the darkest, -18.6 dB).

**What it says.** With the reed's motion right, our tube and Bernoulli's flow give a pp 10-14 dB
under ff and 1-2 kHz within +3 / +9 dB of TinySOL's (from +10 / +19). The pp fault is the reed's
regime: ours beats at pp, and the real one shouldn't. That's the oboe's lesson again, at pp.

The theory (lead 3) and our ramps say a cone has no stable non-beating regime near its threshold
(an inverse onset). So the mechanism to find is what keeps a real reed's swing small and off the
staple at pp. Candidates:
- the lip's grip on the reed (an amplitude-limiting, not a frequency-selective, damping: lead 3's
  Q probe changed the reed's resonance, not its swing);
- a stiffer reed under the pp lip, as Grothe's Tables 4.1-4.2 give at the playing dp;
- the reed channel's flow inertia.

Files: `god.json` (the implied measures per note and variant, the forced medians), `listen/` at
-20 LUFS: `god_ratio_*`, `god_abs_*`, `god_own_*`, `main_*_pp`, `tinysol_*_pp` (git-ignored).

## The harmonics, by ear and by measure (2026-12-06)

The user heard obvious differences between TinySOL's pp and every forced variant, and in some a
"synthetic quality that no real reed could make".
`bassoon_pp_god.py --harmonics` -> `harmonics.png` and the table it prints:

| | TinySOL pp | ours (main, own, ratio, abs) |
|---|---|---|
| harmonics above ~1 kHz | fall steeply: ~-30 dB at 1 kHz, ~-50 by 2 kHz, gone by 2.5 kHz | a plateau at -20..-40 dB out to 5 kHz |
| off-harmonic energy below / above 2 kHz | -14..-25 / **-2..-4 dB** (above 2 kHz pp is mostly breath noise) | -32..-49 / -21..-49 dB |
| harmonic levels' wander over 50 ms frames | 1.1-2.7 dB | 0.02-0.15 dB (main G2 2.5: its beat) |
| f0's wander | 3-6 c | 0.01-0.15 c |
| envelope's jaggedness (rms about its 1/3-octave median) | 3.8-5.1 dB | main 3.0-7.0, **ratio 6.3-8.1** |
| h1-h3 re the strongest (the ~400-550 Hz peak) | -8..-21 dB | -2..-11 dB |

- **The synthetic quality is mine, in 'ratio'.** Its target divides by TinySOL ff's harmonics.
  Where those are weak (notches, noise), the ratio spikes, and single high harmonics stand out of
  the envelope (E2: 2.5 and 4.7 kHz at -24 dB among -50; G2 at 1.3 kHz).
- **Forcing itself is benign below ~3 kHz.** 'own' lies on main there. Above, forced runs carry a
  raised floor (C#2, G2 -20..-30 dB against main's -40..-60), from the corners where the imposed
  opening shuts.
- **Common to all of ours, main included:**
  - no breath noise (the bassoon's player adds none);
  - a dead-steady tone;
  - a plateau of harmonics from 1 to 5 kHz that the real pp doesn't have;
  - fundamental and low harmonics 5-10 dB strong against the formant peak (TinySOL's microphone
    and room may account for part of that).
- **The band comparisons need a caveat.** Above 2 kHz they compared our harmonics with TinySOL's
  breath noise. The real pp's harmonic gap is larger than the bands said.

## How much high frequency a real bassoon has (2026-12-07, `bassoon_pp_probe.py --hf`)

Bb1-F3, 1 s of sustain each, medians over the notes each source has. Each figure is the energy
above the frequency re the whole note, in dB:

| Source | dyn | > 1 kHz | > 2 kHz | > 4 kHz | harmonic share of > 2 kHz |
|---|---|---|---|---|---|
| TinySOL | pp | -26.2 | -43.3 | -52.1 | 0.51 |
| | mf | -18.4 | -35.1 | -48.5 | 0.85 |
| | ff | -15.3 | -28.5 | -42.1 | 0.93 |
| Philharmonia (MP3, to ~5 kHz) | pp | -28.1 | -42.1 | -55.3 | 0.60 |
| | mf | -20.5 | -32.7 | -44.2 | 0.73 |
| | ff | -17.7 | -31.3 | -41.1 | 0.75 |
| main (model) | pp | -13.0 | -24.0 | -42.9 | 1.00 |
| | mf | -10.9 | -21.6 | -38.0 | 1.00 |
| | ff | -10.5 | -18.6 | -33.7 | 1.00 |

- The two collections agree within ~2-3 dB.
- A real pp keeps ~0.2 % of its energy above 1 kHz, and ~0.005 % above 2 kHz, half of it breath
  noise.
- From pp to ff the real bassoon gains ~11 dB above 1 kHz, ~13 above 2 kHz and ~11 above 4 kHz.
  The model gains 2.5 / 5.4 / 9.2.
- The model's pp is brighter than the real ff: 13-15 dB over the real pp above 1 kHz and 18-19 dB
  above 2 kHz; 5-7 and 10-13 dB over the real ff. Every one of its notes is noise-free (harmonic
  share 1.00).

## Files

- `wall_fit.json`: the fit and its comparison table.
- `../b3/wall.json`, `../b3/ramps_wall.json`: the wall run and its ramps (signals git-ignored).
- `../b3/listen/wall_*.wav`: the wall run's sustains at -20 LUFS, beside `main_*` and `tinysol_*`.
