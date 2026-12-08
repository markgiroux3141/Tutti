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

Next (BASSOON_DEEP_REED_PLAN.md): the lips (V3, Grothe's Tables 4.1-4.2 and Fig. 4.19), the flows (V2),
then the shell on the tube (D3): the question is the motion, not the static law.

    uv run python scripts/woodwind/bassoon_reed_shell.py d1      # ~8 min
    uv run python scripts/woodwind/bassoon_reed_shell.py d2      # ~1 min (after d1)
