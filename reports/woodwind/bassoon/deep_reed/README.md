# The bassoon's deep reed (docs/woodwind/BASSOON_DEEP_REED_PLAN.md)

## D1: the blade as a shell, fitted to Grothe's reed (2026-12-07; `bassoon_reed_shell.py d1`, `d1.json`)

`tutti/woodwind/depth/reed_shell.py`: one blade as a linear shallow (Marguerre) shell, orthotropic, over
the blade's outline (Grothe's tip width 14 mm, Ewell's mean blade length 26.3 mm and collar 8.64 mm), with
Ewell & Williams 2002's thickness field (8 reeds x 2 blades averaged, x one scale) and the arch (the inner
face a parabola across, Grothe Eq. 4.1; its rise Ewell's aperture profile offset to Grothe's S0 8.44 mm^2
at the tip: 0.45 mm). Morley's triangle for the bending, the six-node triangle for the stretching,
coupled through the arch. The wire clamped, the rails on the mid-plane. Tests
(`tests/woodwind/test_bassoon_reed_shell.py`): a simply supported plate's modes within 0.2-0.5 % of
Leissa's and its deflection within 0.4 % of Timoshenko's at the finest grid; a curved shell's rigid
rotations cost no energy (the arch's coupling signs; the test fails with a wrong sign).

Two unknowns (the along-grain modulus, the thickness scale) fitted to two of Grothe's numbers (the bare
reed's resonance 1306 Hz, its compliance at rest gamma S0 / pM = 1.31 mm^2/kPa); the loss factor to Qr
4.3. Plastic's density 950 kg/m^3 (provisional), across / along 0.25 (Ukshini & Dirckx's synthetic reeds).

| case | E along / across | thickness scale (centre at 1 / 4 / 8 / 20 mm) | loss factor | Sr (Grothe 26, "x 2") |
|---|---|---|---|---|
| rails free in plane, 27 x 15 / 41 x 21 / 55 x 29 grids | 1.07 / 0.27 GPa | 1.52 (0.33 / 0.64 / 0.90 / 1.05 mm) | 0.23 | 68.5 mm^2 |
| ratio 0.05 / 0.12 / 0.5 / 1.0 | 2.96 / 1.82 / 0.62 / 0.34 GPa | 1.36 / 1.43 / 1.63 / 1.76 | 0.23 | 79 / 74 / 62 / 55 |
| rails held in plane | 0.14 / 0.04 GPa | 1.92 | 0.23 | 50.2 |

- The grid is converged (the three grids agree to under 1 %).
- E along ~1.1 GPa with a blade 1.5 x cane's thickness: a polypropylene-like plastic (unfilled PP
  1.3-1.8 GPa, provisional: model knowledge), not the 7.5 GPa of Ukshini & Dirckx's composite reeds.
- **Sr is 2.6 x Grothe's (outside his x 2).** The blade's motion reaches further back than his reed's;
  his clamp (at the reed's tail) and his reed's outline are not printed. Open.
- Holding the rails in plane changes the modulus 8 x: the arch's membrane action is the stiffness when
  the rails are held. Which is right is a measurement we lack (the rails bear on each other; nothing
  holds them but friction and the wires).
- The reed's mode carries 0.79 of the area's response; the next with area share is ~3.5 kHz.

## D2: the closing with contact (2026-12-07; `bassoon_reed_shell.py d2`, `d2.json`)

The fitted shells closed by a uniform pressure, the blades kept off the mid-plane (an active set). Nothing
here is fitted to the closing: d1 fitted the slope at rest only.

| case | Grothe's law fitted to the shell: S0 / pM / gamma | area at 4 / 6 / 8 kPa | gap / rest at 6 kPa: centre, eta 0.5, 0.8 |
|---|---|---|---|
| Grothe (Fig. 4.13 model (c)) | 8.44 mm^2 / 9.5 kPa / 1.47 | 3.78 / 1.94 / 0.56 mm^2 | |
| rails free (any ratio 0.05-1) | 8.52 / 7.06-7.16 / 1.18-1.20 | 3.21 / 0.83-0.89 / 0.03-0.06 | 0.16-0.17, 0.10-0.11, 0.00-0.05 |
| rails held | 8.57 / 8.12 / **1.43** | 3.22 / 1.17 / 0.18 | 0.25, 0.12, 0.00 |

- **The slit closes from the corners inward**, as Grothe saw (Fig. 4.12), and nothing imposes it: at
  6 kPa the gap near the rails is gone while the centre keeps a quarter of its rest height. The contact
  stays on the tip's edge (it never reaches back).
- **That alone bends the law**: gamma 1.18-1.20 with the rails free, 1.43 with them held (Grothe 1.47),
  and the closing pressure rises from S0 / C = 6.5 kPa (a straight closing) to 7.1-8.1 kPa (Grothe 9.5).
- The real reed keeps more of the last millimetre squared: 0.56 mm^2 at 8 kPa against the shell's 0.18.
  V1's pass (pM within 5 %) is missed by 15 % at best.
- The rails' in-plane hold matters more than the grain's ratio, here as in d1.

    uv run python scripts/woodwind/bassoon_reed_shell.py d1      # ~8 min
    uv run python scripts/woodwind/bassoon_reed_shell.py d2      # ~1 min (after d1)

## A correction: D1-D2's targets were the lipped reed (2026-12-08)

Grothe's Fig. 4.13-4.16 law and Table 3.2's compliance are the reed under his artificial lip; the bare
reed (Fig. 4.19 (b) at F = 0) opens h0 1.37-1.41 mm (S ~12.5 mm^2), and Table 3.2's 1306 Hz / Qr 4.3 are
the free blades on the impedance head. Fig. 4.12 (the width), 4.19 (the lip rig), 4.20 (the lipped law
against h_inf, five lip places), 4.21 (the lip force under pressure) are digitized
(`digitize_grothe_2014.py fig4_12 fig4_19 fig4_20 fig4_21`, data/datasheets/grothe_2014_fig4_*.csv).
The reed is a Selmer Premium Plastic 270M (p. 62: tip 14.4 x 1.6 mm, first wire 7.2 x 4.4 mm at
26.5 mm), its thickness profile unknown (Ewell's cane profile x a scale stands in).

## V3: the lips (2026-12-08; `bassoon_reed_shell.py rig2`, `lipped`; rig2.json, lipped.json)

The two blades as a symmetric part (the slit, contact on the mid-plane) and an antisymmetric one (the
assembly's bending, Fig. 4.19 (a)'s shift), `reed_shell.Pair`; a lip on one blade is F / 2 in each. The
lip: a cylinder across the blade (radius 6.5 mm, Fig. 3.7) over a Winkler cushion k_f (unilateral),
displacement-controlled as his micrometer. Fitted (per case): E from 1306 Hz, the thickness scale from the
force at a 0.25 mm narrowing at 10.75 mm; the other four places predicted.

| case | assembly N/mm at 7-12 mm (meas 2.56-4.40) | initial slit N/mm (meas 1.8 / 2.5 / 3.0 / 3.8 / 4.7) | rms h / s mm | F to close (meas 4.1 / 5.1 / 7.4) |
|---|---|---|---|---|
| uniform patch, Ewell outline, seams tied | 14-25 | within 16 % | | ~70 % of measured |
| uniform patch, seams slipping | 2.87-5.17 | within 16 % | | ~70 % |
| **cushion k_f 1e8 Pa/m, Selmer outline, ratio 0.25 (E 1.94 GPa, scale 1.07)** | (slip) | **2.0 / 2.5 / 3.0 / 3.8 / 4.6** | **0.04-0.11 / 0.08-0.13** | **3.6 / 5.1 / 7.3** |
| same, isotropic | | | shift 2 x off | |
| k_f 3e7 / 3e8 / 1e9 | | | worse overall | |

- **V3 (a) passes**: the shell under Grothe's lip reproduces Fig. 4.19 at five places from one fit; the
  seams must slip (tied seams are 5 x too stiff). Large deflection changes the curves ~1 %.
- **V1 under the lip fails on pM** (Fig. 4.20, decreasing branch, 10.75 mm; nothing fitted):

| h_inf mm | S_inf mm^2 (Grothe) | pM kPa (Grothe) | kappa (Grothe 1.5) | lip dF/dp mm^2 (Fig. 4.21: 60-100) |
|---|---|---|---|---|
| 0.3 | 2.71 (2.66) | 2.28 (4.62) | 1.44 | 43 |
| 0.6 | 5.68 (5.28) | 4.20 (6.87) | 1.27 | 51 |
| 0.9 | 8.63 (8.21) | 6.16 (8.82) | 1.21 | 65 |
| 1.2 | 11.59 (10.65) | 7.93 (10.87) | 1.17 | 58 |

  (k_f 1e9; at 1e8 pM is the same, the lip slope 24-39.) pM's slope on h_inf is right (6.3 against his
  6.95 kPa/mm); **his ~2 kPa offset is missing**. The slit's width collapses faster than Fig. 4.12 near
  closure (1.5 S / h: 6-10 mm against 10.8 at h < 0.15 mm).
- **The ratio pM(0.9 mm) / the lip's initial slit stiffness is 1.2-1.55 for every lever tried, Grothe
  2.36** (no refit needed to rank: a refit rescales both): the cross-wise modulus (ratio 1: worse), G
  (0.19 -> 0.385 E: 1.54), the cushion (k_f 1e8-1e9), a thicker tip (x 2 over the first 8 mm,
  refitted: pM 3.10 / 4.51 / 6.38 / 8.14, kappa 2.0 at 0.3 mm), the pressure only ahead of the lip (a
  seal: 2.42 / 6.37), the seams partly held across by friction (a rail spring: 1.22-1.31; held fully:
  the lip can't reach the embouchure).
- **V4 fails the same way**: the lipped resonance (the reduced shell's area response, below) is 1.43-1.46
  kHz at h_inf 0.27-0.65 mm, Grothe 2012 Fig. 4 1.79-1.84 kHz (Q 4.3 against 5.5).

Read: the fitted shell is ~1.5-2 x too compliant under pressure, and its lipped resonance too low,
while it matches the lip rig. Both failing checks concern the blade ahead of the lip under a load
spread over it. No lever inside the shell found so far separates that from the lip's stiffness.

## D3, first pass: the shell on the tube (2026-12-08; `bassoon_shell_play.py`, play.json)

`tutti/woodwind/depth/shell_reed.py`: the Pair linearised under the lip at rest, reduced (24 coupled
modes + the static shapes under the pressure and a unit load per tip vertex: 38 dofs), each mode damped
at eta omega (eta = 1 / 4.3), the slit's contact a stiff damped penalty on the tip row (implicit,
active set), Newmark's average acceleration at the tube's 96 kHz. Its static limit is Pair.solve's
(2.72 against 2.73 mm^2 at 2 kPa); `bassoon_shell_play.py` patches it into a copy of
`bassoon_reed.simulate` in place of the one-number reed (a note ~18 s, as today's). The embouchure: his
single lip at 10.75 mm pressed to the note's pp lip force (b3, paired). The lip force gives a rest opening
close to today's from his tables (E2: 3.74 against 3.93 mm^2; 0.5-0.7 x at the top's 6 N). The shell's
own pumping is 1.55 cm^3 (Grothe's whole Veq 1.9 with the channel): no lump left.

**20 pp notes: 5 whole (A#1, B1, C2, D#2, F2; D#2 54 c flat), 6 in other regimes (octave / twelfth:
C#2, D2, E2, F#2, G2, C#3), 9 silent (G#2-F3 but C#3).** The sounding ones never shut (the area's
minimum 0.02-0.05 x today's S0) but are loud (re main's ff -4 to -11 dB on the low ones, TinySOL -12
to -20) and bright (A#1, D#2: > 1 / > 2 kHz +13-16 / +17 dB re TinySOL). The silent ones are blown shut statically: at their pp breath the shell sits at 0.07-0.2 of its
rest opening where today's reed (his measured law) sits at 0.42-0.74. That is V1's pM shortfall,
heard. The cushion never lets go (lip_lost 0.00).

**Not the stopping rule's case**: the shell isn't validated under pressure (V1, V4), so "a validated
shell still slams, the player is missing" can't be read from this. Next is the user's call.

    uv run python scripts/woodwind/bassoon_reed_shell.py rig2 --ratios 0.2533 --k-lip 1e8   # ~2 min a case
    uv run python scripts/woodwind/bassoon_reed_shell.py lipped --k-lip 1e9 --places 10.75  # ~2 min
    uv run python scripts/woodwind/bassoon_shell_play.py run --dyns pp --jobs 4              # ~3 min
