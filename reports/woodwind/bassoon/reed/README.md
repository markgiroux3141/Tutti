# The bassoon's reed alone (B2, 2026-12-06)

`tutti/woodwind/bassoon_reed.py`, checked by `scripts/woodwind/bassoon_reed_check.py`. Plan:
docs/woodwind/BASSOON_PLAN.md B2.

## The reed

Grothe's synthetic reed (Selmer 270M; thesis 2014, Grothe 2012):

- **Opening:** S = S0 (1 - dp/pM)^gamma, with S0 8.44 mm², pM 9.5 kPa and gamma 1.47 (Fig. 4.13 (c)). The blades
  stiffen as they close.
- **Flow:** plain Bernoulli, with no recovery and no contraction (Sec. 4.1-4.2).
- **Dynamics:** the engine's oscillator in area, with this nonlinear spring.
- **Lips:** `embouchure(F_lip)` reads Tables 4.1-4.2 at the lip position 10.75 mm, with gamma 3/2 (Eq. 4.28). Its
  resonance and Q come from Grothe 2012 Fig. 4, read by eye: 1.76-1.84 kHz and Q ~5.6 under a lip.

With gamma 1 and the oboe's settings, the loop gives `double_reed.simulate`'s output to 1e-9 (test).

## Quasi-static (`static`)

| Reading | Model | Grothe Table 3.2 |
|---|---|---|
| Saturation pressure | 2.41 kPa | 2.4 kPa |
| Maximum flow | 0.348 l/s | 0.35 l/s |

Both follow from the opening law alone.

## The closing

At 4 and 7 kPa on the cone, the bare reed closes from half open to shut in about 0.25 ms and reopens in 0.25-0.32
ms. That is gradual, not the oboe's snap, because there is no recovery fold in the flow law.

## Shimizu's cone (`cone`, `cone --lip N`)

Shimizu 1989 blew a 2520 mm cone, 4 -> 40 mm wide, with a plastic reed and artificial lips. His regimes:

- B♭1 (+30 c) starts at 2.1 kPa and holds over 1.7-3.9 kPa.
- A wolf-like beating appears over 3.9-5.3 kPa.
- B♭2 (+40 c) arrives at 7.6 kPa and falls back at 7.2 kPa.

The model ramps P from 0 to 9.5 kPa over 8 s and back over 8 s. Each window gets its period's f0 by a harmonic grid
(the low notes put 2-5 reed pulses in one period: Shimizu's patterns, Grothe 2015's "supporting modes"). The pulse
count is written as xN.

| Reed | Rising | Falling | Closed share |
|---|---|---|---|
| Bare | B♭1 from 3.3 kPa (x3, then x2); B♭2 +54 c at 8.9 kPa | B♭1 at 1.8 kPa; stops ~0.9 kPa | 0.05-0.41 |
| Lip 1 N (fr 1.76 kHz) | B♭1 from 3.9 kPa (x3, then x2); B♭2 +57 c at 5.9 kPa | B♭1 at 2.7 kPa; stops ~0.9 kPa | 0.07-0.4 |
| Lip 2 N | mode 3 (181 Hz) at 3.6 kPa; B♭1 from 7.1 kPa | B♭1 x4 -> x1 to 0.9 kPa | to 0.35 |
| Lip 3-4 N | mode 3 from 3.0 kPa, swapping with B♭1 | B♭1 x3-x5 to ~1.2 kPa | to 0.7 |

Against the references:

- **Right:** the regimes come in Shimizu's order with hysteresis (bare reed and 1 N). The closed share sits in
  Grothe's measured 0.1-0.45 in the normal range. B♭1 holds several pulses per period, as in Shimizu's patterns.
- **Off:**
  - The threshold is 3-4 kPa against 2.1 kPa.
  - B♭1 is 45-70 c sharp against +30 c.
  - The octave falls back too late (2-3 kPa against 7.2 kPa).
  - There is no wolf region.
  - Tighter lips start the third mode (the twelfth) instead of B♭1.
- **Why the third mode can win:** the cone's impedance peaks rise 5-8 dB above the first (passive check), so B♭1
  needs the modes' cooperation.

His reed and lips aren't Grothe's, so this is a check of order and size, not a fit.

Files: `cone*.json` (the windows), `cone*_meta.json`, `cone*_signals.npz` (git-ignored traces; `report --name` to
re-analyse).
