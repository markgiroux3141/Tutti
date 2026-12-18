# Each mode's response at the strike point, and its sound: TI4 (2026-12-17/18)

`tutti/percussion/stroke.py` `build` (cached by `build_cached`), checked by
`scripts/percussion/timpani_response.py` -> `A2.json` (log: `../response_A2.log`) and
`scripts/percussion/timpani_admittance.py` -> `admittance.json`. Plots are git-ignored.

## What a stroke plays

- **The coupled modes** (head + kettle air + outside air, per azimuthal order m, under 800 Hz):
  each mode's response to a force on the strike window comes from its left eigenvector y
  (the pencil T(w) = A(w) - w^2 B is not self-adjoint: the outgoing sphere's DtN depends on w):
  T^-1 ~ x y^T / ((w - w_n) y^T T'(w_n) x), T' = dA/dw - 2 w B (dG/dw by a finite difference).
  Their sound anywhere outside the sphere comes from the same coefficients (`axisym.Sphere.at`,
  exact there).
- **The head's modes above 800 Hz** (to k = 600 / m on each order, ~5900 modes): the stiff film's
  in-vacuo Bessel modes, loaded by the air on both sides as a subsonic plane wave's added mass
  2 rho / sqrt(k_m^2 - k^2) (Fahy), with the head's own loss (eta); their sound is the baffled
  head's Rayleigh integral. Their radiation damping is left out (the head's loss dominates there;
  Rhaouti 1999 IV.A: the upper modes are "only slightly perturbed by the air loading"). Checked:
  (1,6) at A2 is 866 Hz in vacuo, 795 Hz coupled, 801 Hz by the plane-wave loading.
- **The window's reach**: Rhaouti's strike window (a 3.6 cm patch) projects onto the head's modes
  down to 1e-3 of the low ones at k = 617-643 / m (m = 0, 10): k_top = 600 / m keeps everything
  over -53 dB of its side lobes (400 / m left -22 dB).

## Modal against direct (A2, per order)

The modal sum against the direct solve of the same pencil, T(w)^-1 e at each real frequency,
1/6-octave averages of |W|^2 (a peak shifted by a fraction of its width is not a level error):

| m | coupled / high modes | rms under 800 Hz | rms 800-1500 Hz |
|---|---|---|---|
| 0 | 10 / 63 | 0.45 dB | 5.31 dB |
| 1 | 8 / 63 | 0.36 | 2.83 |
| 2 | 7 / 63 | 0.24 | 2.12 |
| 3 | 7 / 63 | 0.22 | 3.22 |
| 6 | 3 / 63 | 0.07 | 1.17 |

Under 800 Hz the left vectors give the direct response. Above it the comparison is against the
FE mesh, which is coarse there (5 mm), and m = 0's kettle cavity modes are not in the high
modes' set: the 5.3 dB is mostly the kettle's own resonances. The seam at the listening point:
coupled modes 500-800 Hz and high modes 800-1100 Hz radiate within 1.2 dB of each other (rms
|listen drive / w| 0.0028 against 0.0025).

## Against a measurement: the point admittance (Fleischer 1/05 Abb. 38)

Fleischer measured the drum's |v / F| at the usual strike point (r = 24 cm; ours 24.5) at D / A /
d with a shaker and an impedance head B&K 8001 pressed on the head, on an Ono Sokki CF-350 over
500 Hz (1/05 5.1.2, 5.4.1). The plots are normalized; the peaks re the principal's, read off for
this work, against the model with the stand-in decays the stroke uses, on 400 analyzer lines:

| A2 | (2,1) | (3,1) | (4,1) | (5,1) |
|---|---|---|---|---|
| measured | 1.56 | 1.95 | 1.73 | 1.80 |
| model | 2.68 (+4.7 dB) | 4.43 (+7.1) | 4.40 (+8.1) | 3.32 (+5.3) |
| model, 2 g under the gauge | +2.1 dB | +1.6 | +1.2 | -4.2 |

| D3 | (0,1) | (2,1) | (3,1) | (4,1) | (5,1) |
|---|---|---|---|---|---|
| measured | 0.89 | 2.51 | 3.05 | 3.51 | 3.38 |
| model | 0.21 (-12.5 dB) | 3.34 (+2.5) | 5.39 (+4.9) | 5.02 (+3.1) | 4.59 (+2.7) |
| model, 1 g under the gauge | -11.9 dB | +0.9 | +3.8 | -5.8 | -0.1 |

- On its own the model's higher partials answer 3-8 dB more strongly, re the principal, than his
  measurement. **His measurement loads the head**: "everything between the force gauge's element
  and the head is an additional mass of a few grams" (1/05 p. 79), so the gauge reads F + j w m v
  and the admittance he plots is Y / (1 + j w m Y), which flattens the high, sharp peaks. With
  1-2 g (unmeasured; "a few grams") A2's four peaks agree to rms 2.6-3.0 dB, D3's to 6 dB (one
  peak 6 dB under). Not a pass to the dB: a check that the strike point's response has the
  measured shape once the measurement is modelled, within its unknown mass.
- **D3's (0,1) is 12-13 dB weak at the strike point** with or without the mass, and sits at 136 Hz
  against his 122. Open: the (0,1) is the drum's least harmonic partial (it rings 0.2 s).
- D2 (his top plot) is not compared: the modes are built at E2 (the listening set's note).

## Its sound against the drum's own spectrum

See reports/percussion/timpani/first/README.md: against Fleischer's anechoic A2 spectrum of this
drum (1/08 Abb. 18) the stroke's fifth is 3-5 dB weak, its octave right, its 2.5 4-7 dB weak.
