# The head's loss: TI3 (2026-12-17)

`scripts/percussion/timpani_loss.py` -> `loss.json`. Rhaouti, Chaigne & Joly 1999's viscoelastic
term (their Eq. 5: sigma w_tt = div(T grad(w + eta w_t)); `timpani.Order.eta_s`) added to the
coupled modes, against Fleischer's measured T60s on the large Kolberg drum with kettle A and the
Mylar head, then on Rhaouti's own drum against his Table V.

**The measurements** (re-read off the figures for this work; `config/percussion/timpani_kolberg.json`
`measured_t60_s`): three methods on the same drum, which scatter by up to x 1.5 among themselves
(rms ln 0.22 around their geometric mean):

| | (1,1) laser / lab / anechoic | (2,1) | (3,1) |
|---|---|---|---|
| D2 | 6.3 / 4.9 / 3.9 | 10.0 / 15+ / 11.8 | 6.5 / 5.2 / 11.4 |
| A2 | 2.55 / 5.3 / 3.7 | 7.45 / 7.9 / 8.5 | 9.75 / 11.0 / 7.2 |
| D3 | 1.6 / 1.2 / 1.0 | 4.45 / 2.4 / 2.6 | 4.85 / 4.2 / 5.7 |

(laser: the head's motion, Abb. 70; lab: a room under 1 s, Abb. 77; anechoic at 3 m: Abb. 80-82's
captions.)

**The model on kettle A**, each tuning's tension putting (1,1) on the note (D2 1175, A2 2700,
D3 4981 N/m), T60 in s:

| | radiation only | + eta 0.6e-6 (Rhaouti) | measured (geometric mean) |
|---|---|---|---|
| D2 (1,1) / (2,1) / (3,1) | 23 / 233 / 2747 | 19.1 / 40 / 27 | 4.9 / 12.1 / 7.3 |
| A2 | 4.9 / 21 / 112 | 4.4 / 10.7 / 11.1 | 3.7 / 7.9 / 9.2 |
| D3 | 1.74 / 4.0 / 11.6 | 1.64 / 3.0 / 4.35 | 1.24 / 3.0 / 4.9 |

(0,1): 0.87 / 0.26 / 0.17 s (D2 measured 0.7 s). The decay rate is linear in eta to 1e-4 (checked
at 2 x 0.6e-6).

- **A2 and D3: Rhaouti's eta is right.** At 0.6e-6 the model is rms ln 0.29 from the nine
  measurements (x 1.34); a free fit gives 0.72e-6 and 0.27 (inside his "+-20 % clearly audible");
  the measurements' own spread is 0.22. **Kept: eta = 0.6e-6 s**, the measured value.
- **Rhaouti's own drum** (D3, the tension fitted to (1,1) = 147 Hz): at 0.6e-6 our ten decays are rms
  ln 0.34 from his measured ones, his own model 0.42.
- **D2 and the principal are short for reasons outside the head and the air.** At D2 every partial
  rings 2-4 x longer in the model than measured, and (1,1) is short at D3 too. A fit over all
  tunings (1.37e-6) is x 1.8 off and ruins Rhaouti's drum (0.67): the frequency-squared law cannot
  carry it. Fleischer says the same (1/08 9-10.1: at D2 / E2 the short principal and fifth are not
  radiation; the kettle's and the support ring's resonances, the joints' damping, "only
  rudimentarily localized"). Physically: only m = 1 modes put a net moment on the kettle (rocking
  it on the stand), only m = 0 a net force; the support ring's resonance at 147.5 Hz takes the D2
  octave (1/08 Abb. 75, 79).
- **What the stroke uses for the rest** (`scripts/percussion/timpani_first.py` `stand_rates`): per
  (m,1) partial the extra rate Fleischer's measurements ask beyond the head and air (their geometric
  mean, kettle A), interpolated in log principal frequency between D2, A2, D3 (1/s): (1,1) 1.04 /
  0.33 / 1.36, (2,1) 0.40 / 0.22 / 0.00, (3,1) 0.70 / 0.13 / 0.00 (rounded). Design: fitted, a
  stand-in for the stand and the joints, not a mechanism; listening takes without it are marked
  `_head_only`.
