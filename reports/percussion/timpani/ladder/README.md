# The replica's ladder: TI1-TI3 (2026-12-17)

`scripts/percussion/timpani_ladder.py`: the head alone in air at A2, then on kettle B at E2 / A2 / D3,
against Fleischer 1/08's measured modes (Tab. VI, VIII-X). The method is the plan's: the head's
in-vacuo modes (`tutti/percussion/membrane.py`) coupled to the air inside and outside the kettle by
axisymmetric finite elements per azimuthal order, closed by the exact outgoing condition on a sphere
(`tutti/percussion/axisym.py`, `tutti/percussion/timpani.py`). Radiation is the only loss.

- `adopted.json`: the config as it stands (a 0.19 mm head).
- `t200.json`: the same with the 0.2 mm Fleischer writes.

Checks under them (`tests/percussion/test_timpani_air.py`): a vibrating sphere's surface pressure
and far field at m = 0, 1, 2 (within 2 %, converging 2.5-3 x per halving of the mesh), the stiff
membrane's modes (orthonormal; bending's shift is D alpha^2 / 2T; Fleischer's "(6,1) up under half a
per mille" holds for a pinned rim, a clamped one is six times it), the coupled modes' vacuum limit
(1e-5), kettle B's (0,1) and (1,1) at A2 within 2 % of the measured ones.

## The frequencies (Hz; 5 mm mesh at the walls, converged to 0.1-0.2 %)

| | Helmholtz | (0,1) | (1,1) | (2,1) | (3,1) | (4,1) |
|---|---|---|---|---|---|---|
| no kettle, A2: ours / measured | | 64.5 / 65 | 119.4 / 121 | 172.1 / 174 | 223.6 / 227 | 274.4 |
| kettle B, E2: ours / measured | 10.2 / (10 calc.) | 105.3 / 104 | 81.7 / 82 | 123.2 / 125 | 162.5 / 164 | 200.8 / 204 |
| kettle B, A2 | 13.0 / (13) | 119.6 / 118 | 109.3 / 110 | 165.2 / 165 | 218.2 / 216 | 269.9 / 266 |
| kettle B, D3 | 15.9 / (15) | 134.8 / 135 | 145.3 / 147 | 220.7 / 224 | 292.3 / 296 | 362.1 / 366 |

**19.8 cents rms from his 19 measured modes, the worst 27.8 c. His own FEM / BEM model is 16.9 c
rms from them, worst 51 c** (A2's higher modes: his model 3 % over his measurement there, where at
E2 and D3 it is within 0.3 %).

What the replica shows, unprompted: the kettle's air stiffens (0,1) from 64 Hz (no kettle) to
above (1,1) at E2 and A2 and below it at D3, as Fleischer describes (1/08 6.5); the (m,1) family
lands at 1 : 1.51 : 1.99-2.01 : 2.46-2.49 (his measured A2: 1 : 1.50 : 1.96 : 2.42); the vent and the
head make the Helmholtz mode at 10 / 13 / 16 Hz (his model 10 / 13 / 15).

**The head's thickness.** At 0.2 mm the (m,1) family ran 1.5 % (m = 1) to 3.2 % (m = 4) under his
model at every tuning (37 c rms). A trend in m is a mass, not a size: the higher modes carry less air,
so a lighter head raises them more. 0.19 mm is the timpani standard (Rossing 1992; Remo's 7.5 mil film;
Rhaouti 1999, Webb 2014, Packer: 0.262 kg/m^2) and takes the error to 19.8 c; adopted in
`config/percussion/timpani_kolberg.json` with both sources. The head's radius (0.365 m, the kettle's
73 cm) stays provisional.

What is left (about 1 %): our kettle is rigid, his elastic copper (a softer cavity lowers (0,1), ours
is 1.2-1.4 % high at E2 and A2); his kettle's profile is unknown (ours a superellipse holding his
measured 143 l at 53 cm).

## A second drum: Rhaouti, Chaigne & Joly 1999

`scripts/percussion/timpani_rhaouti.py` -> `rhaouti_T3193.json`. Their 25" Premier at D3 with their
own inputs (Table I: a 0.31 m, 0.262 kg/m^2, a half-ellipsoid kettle 0.5 m deep, their air),
against their 12 measured modes (Table III, 136-552 Hz).

- At their tension, 3325 N/m, ours is uniformly 2 % high (41 c rms). Their tension is not
  measured: estimated from the high modes it left their model 5 % low, and they raised it until
  (1,1) matched (their Sec. IV.A), so it carries their model's air loading (a 2.5 cm grid in a
  1 m box).
- **Fitted the way they fitted it, (1,1) on 147 Hz (3193 N/m), ours is 17.2 c rms from the
  measured modes, theirs 17.3 c**; 9 of 12 within 12 c. Both put (0,1) high (ours +46 c, theirs
  +38 c): their half-ellipsoid holds ~10 % less air than the real bowl (their Sec. IV.A), a
  stiffer spring under (0,1).

## Radiation decays (T60, s; radiation only)

| | (0,1) | (1,1) | (2,1) | (3,1) |
|---|---|---|---|---|
| E2 | 0.55 | 15.2 | 124 | 1180 |
| A2 | 0.26 | 5.0 | 22 | 118 |
| D3 | 0.18 | 1.8 | 4.3 | 12.7 |
| Fleischer measured (kettle A, Mylar; as read by the survey, D2 / A2 / D3) | 0.7 / - / - | 3.9 / 3.7 / 1 | 11.8 / 8.5 / 2.6 | 11.4 / 7.2 / 5.7 |

(0,1) radiates as a monopole and dies at once, as measured. The rest ring longer than measured: the
film's own loss, the rim and the stand are missing (TI3's next step: the loss fitted inside Mylar's
range to the measured T60s, re-read from his Abb. 70 / 77).
