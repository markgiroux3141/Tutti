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

(These runs lacked the static shapes: the reduction's orthonormalisation dropped them, fixed in
9062681. Rerun (rig2_fixred in play.json): 5 / 20 whole, 8 silent, the sounding ones shut 10-47 %
of the time, > 1 / 2 kHz +13.0 / +16.6 dB re TinySOL.)

**Not the stopping rule's case**: the shell isn't validated under pressure (V1, V4), so "a validated
shell still slams, the player is missing" can't be read from this. Next is the user's call.

    uv run python scripts/woodwind/bassoon_reed_shell.py rig2 --ratios 0.2533 --k-lip 1e8   # ~2 min a case
    uv run python scripts/woodwind/bassoon_reed_shell.py lipped --k-lip 1e9 --places 10.75  # ~2 min
    uv run python scripts/woodwind/bassoon_shell_play.py run --dyns pp --jobs 4              # ~3 min

## Overnight 2026-12-08: what the shell was missing under pressure (`bassoon_reed_seam.py`, seam.json)

The target, read again. Grothe's law at each embouchure (Fig. 4.20) gives the reed's initial area
compliance c0 = kappa S_inf / pM: **0.79 / 1.16 / 1.35 / 1.47 mm^2/kPa at h_inf 0.3 / 0.6 / 0.9 / 1.2 mm**
(the lines through his points; his per-run points at every lip place say the same, e.g. 10.75 mm decreasing:
0.89 / 1.21 / 1.40 / 1.70). His reed stiffens ~2 x as the lip closes the slit. So does its lipped
resonance (Grothe 2012 Fig. 4: 1.40 -> 1.8 kHz, measured acoustically, no flow) and the lip rig's own
curve (Fig. 4.19 (b): dF/dh 3.84 -> 7.90 N/mm at 10.75 mm between h 1.2 and 0.3). The shell's c0 was
flat at ~1.7: it stiffens by nothing. The missing pM offset (~2 kPa) is that stiffening, not an
offset: the stiffening is mechanical (Grothe 2012 has no flow), so the gap's air (idea 2) is not it.

### Ideas tried (pM at 10.75 mm, h_inf 0.3 / 0.6 / 0.9 / 1.2; Grothe decreasing 4.11 / 6.20 / 8.28 / 10.37, increasing 5.08 / 7.11 / 9.14 / 11.18)

| idea | c0 mm^2/kPa at 0.3 / 0.6 / 0.9 / 1.2 (Grothe 0.79 / 1.16 / 1.35 / 1.47) | verdict |
|---|---|---|
| today's shell (rig2, cushion 1e8) | ~1.7 flat; pM 2.15 / 3.79 / 5.63 / 7.23, kappa 1.50 / 1.23 / 1.21 / 1.16 | the reference |
| large deflection (`Pair.solve(large=True)`, von Karman with the arch) | 1.76-1.83 (linear 1.66-1.71) | softens: falsified |
| the decomposition (which blade, where, at x_l 7 / 10.75 / 12) | 1.55-1.71; the upper (unlipped) blade 2/3 of it; no tip contact at h 0.3; the gap self-similar | the lip's stiffening doesn't reach the free blade |
| the antisymmetric seams tied | 1.58 / 1.69 | no help |
| the rails held in plane | the bare mode 3922 Hz, F(0.25 mm) 501 N | absurd |
| the rails clamped (full length / x < 8 mm / x < 4 mm) | 0.79-0.80 / 0.96 / 1.27, flat; bare mode 1944 / 1684 / 1424 Hz; F(0.25) 2.83 / 1.60 / 1.07 N (meas 0.94) | the right size when tight, but at every h: the clamp must engage with the lip |
| a rocking seam (the rails' contact moving in with the moment) | needs a seam 2.5-4 mm wide (M / N 1.3-2 mm at any lip force) | falsified (the blades' bevel is < 1 mm) |
| Tables 4.1-4.2 vs Fig. 4.20 (idea 5) | Table 4.2's pM(dp, F_l) at Fig. 4.19's lip forces: 4.67 / 7.01 / 9.18 / 11.16 kPa at 10.75 mm (dp 0), the other places within 0.5 kPa of Fig. 4.20's lines | the same reed state; the target stands |
| **the seam band** (below) | **0.81 / 1.10 / 1.48 / 1.52** (0.45 mm, slope 0.09) | **passes V1, V3; V4 within 12 %** |

Not tried: the plastic's thickness profile (idea 1: c0's shape is set by the contact, not the blade's
thickness; a thicker tip moved kappa, not the trend, D3's table); the gap's air (idea 2: the stiffening
is mechanical, Grothe 2012); a rate-dependent modulus (idea 4: it scales every h alike and can't bend
c0's trend; it may matter for V4's level, below).

### The seam band (`reed_shell.Blade.seam_m / seam_slope / seam_power`; `Shell.seam_rows`)

The inner face, across: a parabola to the rail made the two blades meet at the seam in a V (slope 2 a / b,
~0.13), so the rails touch only along a line and stay pinned. A real double reed's blades are scraped and
bevelled to meet over a narrow band (the seam that the wire squeezes shut). Modelled: the inner face rises
from the rail at a small slope s over a band of width e, then the parabola. The band's contact (rest
reactions included) is an active set in both `Pair.solve` and `ShellReed` (`band_contact`). As the lip
flattens the arch, the contact spreads in from the rails: pinned rails at a loose embouchure, clamped
ones at a tight one. e and s are **unsourced geometry** (provisional: fitted by sweep against several of
Grothe's checks; no measurement of a bassoon reed's seam is known to us).

Screen (k_f 1e9, unrefitted; `bassoon_reed_seam.py screen`): e sets the tight floor, s where the contact
engages. 0.45 / 0.09: c0 0.81 / 1.10 / 1.48 / 1.52, the lip's dF/dp 59 / 81 / 88 / 73 mm^2 (Fig. 4.21
60-100); 0.35 / 0.09: 0.87 / 1.15 / 1.51 / 1.54; 0.70 / 0.15, p 2: 0.79 / 0.97 / 1.42 / 1.49 (a
smoother band is no better).

Refitted (E along 1.671 GPa from 1306 Hz, thickness x 1.139 from the rig's F(0.25 mm) 0.937 N; cushion
k_f 1e9: Fig. 4.21's lip-force fall wants it, and V3 passes there now), `full 0.45 0.09 --refit`:

| h_inf mm | S_inf mm^2 (Grothe) | pM kPa (Grothe decr / incr) | kappa (1.5) | lip dF/dp mm^2 (60-100) |
|---|---|---|---|---|
| 0.3 | 2.81 (2.41) | 4.32 (4.11 / 5.08) | 1.39 | 43 |
| 0.6 | 5.21 (5.11) | 6.34 (6.20 / 7.11) | 1.30 | 55 |
| 0.9 | 7.93 (7.82) | 8.49 (8.28 / 9.14) | 1.46 | 59 |
| 1.2 | 10.94 (10.52) | 10.18 (10.37 / 11.18) | 1.48 | 52 |

- **V1 passes** on the decreasing branch (within 5 %; Grothe's two branches are 1 kPa apart, ours lies
  between at 0.3). Fig. 4.12's width 1.5 S / h: 11.9 / 12.6 / 12.1 / 12.5 / 12.7 / 13.1 / 13.5 mm (Grothe
  11.4 / 12.1 / 12.6 / 12.9 / 13.1 / 13.3 / 13.5; today's shell collapsed to 8.3 near closure).
  Off: kappa at 0.6 (1.30), the lip's dF/dp (43-59, low edge of 60-100).
- **V3 passes at k_f 1e9** (today's shell needs 1e8 and fails at 1e9: rms h 0.09-0.18): rms h 0.033 /
  0.048 / 0.063 / 0.094 / 0.074 mm, s 0.031 / 0.022 / 0.032 / 0.048 / 0.084 at 7 / 8.25 / 9.5 / 10.75 / 12
  mm; force to close 4.19 / 5.18 / 8.34 N (meas 4.11 / 5.07 / 7.37). The rig's stiffening: dF/dh at h 1.2
  / 0.6 / 0.3 at 10.75 mm 3.80 / 4.80 / 8.30 N/mm (meas 3.84 / 6.47 / 7.90): the right ends, the middle
  25 % soft (the seam engages later than his reed's).
- **V4 nearly** (at Grothe 2012's nine heights 0.27-1.33 mm): 2008 / 1966 / 1810 / 1710 / 1650 / 1626 /
  1594 / 1546 / 1434 Hz against 1790 / 1800 / 1830 / 1840 / 1820 / 1790 / 1730 / 1610 / 1400: +12 / +9 /
  -1 / -7 / -9 / -9 / -8 / -4 / +2 %. The band engages only from h 0.65 mm down (contact vertices 0 above)
  where his reed has already reached its plateau at 0.9 mm, and keeps rising where his plateaus. His
  static compliance still halves between 0.6 and 0.3 mm (0.79 against 1.16) while his resonance stays
  flat: something there adds mass or a different measure (his is an impedance dip from the reed's
  outflow end, the channel's and slit's air included; ours the blades' area response). Open. Q 4.3-4.5
  against 5.5-10 (the loss is one number, Table 3.2's bare reed).

### The contact on the tube: a numerical fault found and fixed (`ShellReed.quasi_static_hz`)

The band's contact in the time stepper chattered: at the penalty 1e6 N/m 7-20 band vertices changed state
every step (1e5: 0.4), and the penalty's damping then ate the note (the rig's pp: 12 / 20 whole at 1e5, 0
/ 20 sounding at 1e6). The small signal is the same at 1e5 / 1e6 / 1e7 (peak, Q 4.4-4.8): the fault is the
stepping. The reduced basis (138 coordinates: 14 modes under 5 kHz, 76 above 100 kHz, from the static
shapes) is stepped by Newmark's average acceleration, which leaves modes far above Nyquist ringing at
Nyquist undamped (its spectral radius tends to 1), and the contacts flip on that ringing. Holding the
modes above 20 kHz quasi-static (massless; their response is static at audio frequencies) stops it
(churn 0.1-0.4 a step at any penalty) and the results converge in the penalty (E2 / G2 / C3 pp level
-17.2 / -20.6 / -21.05 dB at 1e6, -17.4 / -20.7 / -21.07 at 1e7). The penalty 1e5 was also 14 % soft on
the seam's static clamp at h 0.3 (stepped c0 0.92 against Pair.solve's 0.80; 1e6: 1 %). **Every band
contact run before this (the rf45_09 grid below, the seam45_09 grid) chattered**; the converged runs are
rig_qs and player_qs. (The tip row's contact rides the same stepping: today's shell's D3 grid may carry
it too; not rerun.)

### V8: the player's lips as bodies (`ShellReed.lip_body`, `bassoon_reed_player.py v8`, player.json)

Gazengel et al. 2007 Table 1's lips (human: 6.3 / 2.0 / 2.0 g, 5.8 / 13 / 29 N s/m, 300 / 55 / 11 um/N at
a small / medium / high force; glycerin balloon: 1.8 / 2.8 / 2.6 g, 0.7 / 1.15 / 2.7 N s/m, 1400 / 434 /
163 um/N) as a body behind each lip's cushion (the cushion: the contact layer, 1.0-2.4e4 N/m in all at
these forces), on its spring to the teeth, solved with the blades. Grothe's rig lip is Gazengel's
glycerin balloon over cellular rubber (Grothe 2012 p. 2); a player has two human lips. Slow (0 Hz) over
fast compliance |dS/dp|, the seam refitted, h_inf 0.3 / 0.6 / 0.9 mm:

| lips | slow / fast at 300 Hz | at 500 Hz | at 1 kHz | 0 Hz mm^2/kPa (h 0.3 / 0.6 / 0.9) |
|---|---|---|---|---|
| one, rigid (the rig's model) | 0.95-0.97 | 0.85-0.90 | 0.51-0.58 | 0.86 / 1.15 / 1.50 |
| one, glycerin small / medium / high | 0.98-1.21 | 0.91-0.98 | 0.50-0.59 | 0.88-0.91 / 1.21-1.27 / 1.58-1.67 |
| two, rigid | 0.97-0.98 | 0.91-0.94 | 0.66-0.77 | 0.70 / 0.88 / 1.18 |
| two, human small (ff's) | 1.33-1.42 | 1.19-1.25 | 0.83-0.96 | 0.86 / 1.13 / 1.48 |
| two, human medium / high (mf's / pp's) | 0.97-1.04 | 0.92-1.02 | 0.67-0.86 | 0.72-0.77 / 0.90-0.97 / 1.21-1.29 |

**V8 fails**: no sourced lip makes the reed 1.5 x stiffer for fast motion than for slow (its pass: 2-3 x
over 300-1000 Hz, more at pp's force). A body behind the cushion only softens the slow response (its
spring in series); above its resonance (~280 Hz for the softest lip) it stands still, as the rig's rigid
lip does. The two-rate reed has no physical source in the shell (the design: "it stands or falls as a
behavioural device by the ear alone"). Two lips make the reed ~20 % stiffer than one at the same slit and
raise its resonance ~60-80 Hz.

### The seam on the tube (`bassoon_shell_play.py`, play.json; ~60-90 s a note)

The refitted seam reed (cushion 1e9, band contact, penalty 1e6, quasi-static above 20 kHz) in place of
today's reed, the tube and the rest of b3 unchanged; the embouchure Grothe's one lip at 10.75 mm pressed
to the note's lip force (b3's 'paired': pp at his largest in-tune force, ff at his smallest), Bn1's
breath. New measures: **V9** (Grothe 2015 Figs. 3-4: his artificial mouth's softest and loudest in-tune
settings per note, the five bassoons averaged: his pm and lip force played, our reed pressure's rms 35 mm
from the tip against his, 30 mm) and V6's edges on G2.

| variant (play.json) | pp whole | mf | ff | pp - ff level, median (TinySOL -17.3) | pp > 1 / 2 kHz re TinySOL | shut share |
|---|---|---|---|---|---|---|
| today's shell, the reduction fixed (rig2_fixred, k_f 1e8) | 5 (8 silent) | | | | +13.0 / +16.6 | 0.10-0.47 |
| seam, rig lip (rig_qs) | 12 / 20 | 10 | 7 | -5.4 | +12.8 / +17.6 | 0.00-0.02 |
| seam, player: two lips, sealed, Gazengel's human lips by dynamic (player_qs) | 10 | 12 | 14 | -7.4 | +15.0 / +19.3 | 0.00-0.03 |
| the player's lips at 7 mm (player_qs_x7) | 9 | | 8 | -5.5 | +11.9 / +12.5 | 0.00 |
| at 12 mm (player_qs_x12) | 10 | | 15 | -7.2 | +15.6 / +19.9 | 0.00-0.03 |

- **V9 passes.** At Grothe's softest settings our reed pressure is +1.6 dB (median; -2.6..+3.5) of his
  artificial mouth's, at his loudest +0.1 dB (-2.3..+2.8), every note; the mean flow 0.65 of his. His
  softest-to-loudest span is 8.8 dB radiated in ours (gsoft / gloud): the reed plays his rig's
  dynamic range.
- **The seam no longer slams**: the shut share is 0.00-0.03 at pp (today's shell 0.10-0.47); the reed
  lives nearly shut (its minimum 0.01-0.07 of today's S0), as the real one does.
- **V6** (G2): the rig's lip closes in 0.30 / 0.33 / 0.26 ms at pp / mf / ff (Ishibashi soft 0.42-0.45,
  loud 0.24-0.26) and reopens in 0.28 / 0.20 / 0.16 (0.26 / 0.14-0.60); the player's 0.44 / 0.42 /
  0.19 and 0.25 / 0.18 / 0.18: **the player's edges are Ishibashi's at both ends**. Both stay near shut
  longer than his (w50 1.7-2.2 ms against 1.3-1.5; w90 1.0-1.7 against 0.6-1.1).
- **pp is still 10 dB too near ff and ~15 dB too bright above 1 kHz** against TinySOL, under every
  embouchure tried. Bn1's breath at pp (1.4-2.2 kPa) is Grothe's softest (1.3-1.8) and the paired lip
  force is his softest's: the human pp is played at the artificial mouth's softest settings, which our
  reed reproduces. The tuning is off (C2 / E2 +30-40 c, E3 -70..-130 c, F3 +50-80 c at pp): the volume
  lump and channel were fitted to today's reed.
- (The rf45_09 grid, before the chatter fix: 12 / 20 pp whole, V9 +1.1 / +0.3 dB; the same picture.)

### Where the pp gap is (not) made

- **The reed's motion is not too bright.** The opening's and the probe pressure's spectra at C2 / E2
  against Ishibashi & Idogawa's player (Fig. 12; harmonics re the strongest, ours minus his, 0.5-1 / 1-2 /
  2-3 / 3-4 kHz): the seam's opening at C2 +4.5 / +7.9 / +9.6 dB at 1-2 kHz pp / mf / ff (today's reed
  +10 / +16 / +19), E2 within -9..+7 dB everywhere; the probe pressure darker than his at every band and
  dynamic (as today's). The radiated excess above 1 kHz is the same for today's reed, the old shell and the
  seam (+13 dB at pp).
- **But the excess depends on the dynamic**: +12.8 dB at pp, +4.5 at ff (rig_qs), so a linear path from
  the reed to the room can't hold all of it; ~8 dB of it is the real pp being darker against its own ff
  than ours.
- **The range is set inside**: pp - ff of the reed pressure's rms -5.6..-5.8 dB (median), the radiated
  level -5.4..-7.4 dB; TinySOL -17.3. Bn1's breath spans pp 1.4-2.2 to ff 2.4-3.6 kPa.
- **The onset is inverse** (`bassoon_shell_onset.py`, onset.json): each breath a run from rest, the note's
  lip force. At A#1 / E2 / G2 / C3 every note jumps from silence to pr_rms / pm 1.0-1.7 with the opening
  falling to 0.00-0.09 of its rest each cycle, within one 0.2 kPa step; in 0.02 kPa steps at E2 (0.82-0.98
  kPa) and A#1 (1.22-1.38) there is no small-amplitude state, and silence and sound alternate from rest
  (E2 sounds at 0.94 and not at 0.98: the bistable band of an inverse Hopf). The same at the loosest lip
  (ff's force: G2, A#1 jump to 1.7-1.85; E2 silent to 2 kPa) and under the player's two lips. Grothe's
  artificial mouth at its softest in-tune settings sits at the same place: his pr_rms / pm 1.0-1.3 (A#1
  1.82 / 1.4 kPa, G2 1.56 / 1.3, C3 1.54 / 1.5). **The rig can't play a non-beating pp either, and our
  reed replicates the rig.** The human pp is outside what was replicated.

### V2: the lipped flow, and the lateral gaps (`bassoon_reed_seam.py v2`, seam.json; `ShellReed.side_leak`)

Fig. 4.22 (11 embouchures at 10.75 mm, the lip held in place, the decreasing branch) against Bernoulli
through the shell's tip area (the tube's flow law, Grothe's residual leak off as on the tube):

| | peak flow l/s, meas / model (curves 1 / 6 / 11) | rms ml/s, all (dp > 4 kPa) |
|---|---|---|
| today's shell (k_f 1e8) | 0.408 / 0.415, 0.182 / 0.141, 0.059 / 0.014 | 39-75 (12-97) |
| the seam | 0.408 / 0.415, 0.182 / 0.160, 0.059 / 0.052 | 12-31 (3-40) |
| Grothe's own model (Eq. 4.28 + Tables 4.1-4.2 + Eq. 4.29) | | 3-12 |

The seam's error is near closure: from ~0.6 pM the measured flow is 2-5 x ours (curve 1 at 8.9 kPa: 90
against 32 ml/s; curve 8 at 4.4 kPa: 59 against 18), what his own law misses too ("up to -80 %", p. 89)
and puts on the lateral contacts not being air-tight. As a flow area added to the tip's, the excess is
~0.4-0.5 mm^2 over model areas 0.3-4 mm^2, 0.1-0.27 below 0.3, 0.08 shut (the lab design's V2: 0.1-0.3 near
pM). Fitted as a S / (S + c): **a 0.453 mm^2, c 0.128 mm^2** (provisional: fitted to Fig. 4.22), the rms
27.7 -> 12.6 ml/s over the 140 points under 4 mm^2 (his own model's range). On the tube
(`--leak 0.453 0.128`, onset.json "rig_leak"): **the onset stays inverse** (A#1 / E2 / G2 / C3 jump to
pr_rms / pm 1.1-1.5 at threshold); G2 / C3 keep 0.1-0.2 of their rest opening at the swing's bottom.
The flow near closure is not what makes a quiet pp.

## Where this leaves the deep reed (2026-12-08, morning)

**Best candidate**: the refitted seam (`Blade.seam_m` 0.45 mm, `seam_slope` 0.09, E along 1.671 GPa,
thickness x 1.139, cushion 1e9, band contact, on the tube with the penalty 1e6 and `quasi_static_hz`
2e4). Against the targets:

| check | target | the seam | today's shell |
|---|---|---|---|
| V1 pM at h 0.3 / 0.6 / 0.9 / 1.2 mm | 4.11 / 6.20 / 8.28 / 10.37 (decr.), 5.08 / 7.11 / 9.14 / 11.18 (incr.) | 4.32 / 6.34 / 8.49 / 10.18 | 2.15 / 3.79 / 5.63 / 7.23 |
| kappa | 1.5 | 1.39 / 1.30 / 1.46 / 1.48 | 1.50 / 1.23 / 1.21 / 1.16 |
| c0 mm^2/kPa | 0.79 / 1.16 / 1.35 / 1.47 | 0.81 / 1.10 / 1.48 / 1.52 | ~1.7 flat |
| Fig. 4.12 width at h < 0.2 mm | 11.4 mm | 11.9 | 8.3 |
| V3 lip rig rms h / s | | 0.033-0.094 / 0.022-0.084 mm (k_f 1e9) | 0.04-0.11 / 0.08-0.13 (k_f 1e8 only) |
| V4 lipped resonance | 1.79-1.84 kHz, 1.40 at 1.33 mm, 8 % | -9..+12 % (rising where his plateaus) | 1.38-1.48 kHz flat |
| Fig. 4.21 lip dF/dp | 60-100 mm^2 | 43-59 | 34-47 (1e8) |
| V9 reed pressure at Grothe's softest / loudest | his | +1.6 / +0.1 dB median | |
| V6 G2 closing / reopening | 0.42-0.45 / 0.26 soft, 0.24 / 0.14-0.60 loud | player 0.44 / 0.25, 0.19 / 0.18 | |
| shut share at pp | (the real reed lives nearly shut) | 0.00-0.03 | 0.10-0.47 |
| pp whole notes | 20 | 10-12 (tuning off) | 5 |
| pp - ff level | -17.3 dB (TinySOL) | -5.4..-7.4 | |
| pp > 1 kHz re TinySOL | 0 | +12..+16 | +13 |

What worked: the seam (the stiffening under the lip), the stiffer cushion with it, the integrator's fix.
What didn't: large deflection, tied seams, held or clamped rails, a rocking seam; lips with mass (V8:
under 1.5 x for every sourced lip); a player's two lips, the seal, the lip's place (7 / 10.75 / 12 mm);
none moves the pp range; the lateral gaps' flow (V2's excess, fitted) halves the flow error but leaves the
onset inverse. Not tried: a thickness profile (idea 1), the gap's air as a resolved film (idea 2: the
stiffening is mechanical, and its flow part is the lateral leak above), a rate-dependent modulus (idea 4).

**The stopping rule's case, read**: the shell is validated against the rig (V1, V3, V9, V4 nearly) and on
the tube it no longer slams; it still can't play a quiet pp, because its onset is inverse at every
embouchure, as the rig's own softest setting suggests. Per the plan the next is the player, and the player
as a body on the lips (V8) fails. Candidates left, each the user's call: (a) the flow law beyond the
lateral leak (the reed channel's head loss and pressure recovery: the tip's Bernoulli jet is all the
tube sees; the leak alone left the onset inverse), (b) the
vocal tract (Grothe's mouth is a rigid cavity), (c) cane against plastic (every reed number we match is the
Selmer 270M plastic reed; TinySOL's bassoonist plays cane: unsourced difference in damping and stiffening),
(d) the passive path's dynamic-independent part (the chimneys, the wall above 400 Hz, the radiation: the
corners report). The tuning (+30-40 c / -70..-130 c on some notes) needs the volume lump and channel
refitted to this reed before anything is heard.

**The user's call (2026-12-08)**: the rig is replicated and can't play a human pp, so go beyond it:
replicate what a human does (the hysteresis, the player as a closed loop, the breath as a real source,
cane) and fix the dynamic range against several human references. Next:
docs/woodwind/BASSOON_HUMAN_PP_HANDOFF.md.

### Decisions that are the user's

- Adopting the seam (unsourced geometry: provisional, fitted by sweep against V1 / V3 / Fig. 4.12) and the
  cushion 1e9 as the deep reed's defaults (in the deep scripts only; bassoon_reed.py's reed is unchanged).
- The integrator's `quasi_static_hz` (20 kHz) as the default of `ShellReed` (it changes every band-contact
  run; the tip-only D3 runs may change too: today's shell's D3 grid was not rerun with it).
- The D3 reduction fix (9062681) changed D3's earlier numbers: today's shell now slams 10-47 % at pp.
- Which of (a)-(d) next; renders for the ear need the retune first.
- No new dependencies (warp-lang still waits on the user; no GPU work was needed tonight).

    uv run python scripts/woodwind/bassoon_reed_seam.py full 0.45 0.09 --refit           # ~3 min
    uv run python scripts/woodwind/bassoon_reed_seam.py base                             # ~3 min
    uv run python scripts/woodwind/bassoon_reed_player.py v8                             # ~1.5 min
    uv run python scripts/woodwind/bassoon_shell_play.py run --dyns pp mf ff gsoft gloud --jobs 14 \
        --tag rig_qs --k-lip 1e9 --seam 0.45 0.09 1 --refit 1.671 1.1392 --k-contact 1e6 --qs-hz 2e4  # ~15 min
    (player: add --two-lips --body "human auto" --seal; the lip's place: --x-lip 7)
    uv run python scripts/woodwind/bassoon_shell_onset.py --jobs 14                     # ~6 min
