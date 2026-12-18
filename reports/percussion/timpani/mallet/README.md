# The mallet and the stroke: TI4 (2026-12-17/18)

`tutti/percussion/stroke.py` (the modes as a state space, the felt, the tension), checked by
`scripts/percussion/timpani_mallet.py` -> `rhaouti.json` and `tests/percussion/test_timpani_stroke.py`.

**The felt** is Rhaouti, Chaigne & Joly 1999's (their Eq. 1-4, Table I): F = K [(d - u + W)+]^alpha,
K 1.6e8 N/m^alpha, alpha 2.54, the mallet's effective mass 28 g (20 % over its static mass: the
stick held in the hand), the contact spread over their window g = exp(-1e7 ((x - x0)^4 + y^4))
(a 3.6 cm patch, from ink spots). Like theirs it has no hysteresis, no stick and a fixed patch.
Solved implicitly per step (a safeguarded Newton on the felt's compression), the modes advanced
exactly with the force held over the step, 8 x oversampled while in contact.

**Each mode's response** comes from its left eigenvector (the coupled pencil is not self-adjoint):
z' = j w_n z + j beta_n F, beta_n from y^T T'(w_n) x. Checked against the direct frequency-domain
solve of the same pencil, order by order (reports/percussion/timpani/response/README.md).

**The tension** is Berger's average (one tension for the whole head, from the coupled modes'
head amplitudes), fed back as a stiffness change on every coupled mode through the left vectors.

## Against Rhaouti's measured stroke

His drum (a 0.31 m, his half-ellipsoid kettle, T tuned to (1,1) = 147 Hz: 3186 N/m), struck 0.10 m
from the rim, the mallet's acceleration against his Fig. 11:

| v0 | peak acceleration | time to peak | contact |
|---|---|---|---|
| 1.0 m/s | 395 m/s^2 | 4.1 ms | 9.0 ms |
| **1.4 m/s (his)** | **568 m/s^2** | 3.8 ms | **8.5 ms** |
| 2.0 m/s | 831 m/s^2 | 3.6 ms | 8.1 ms |
| his model, 1.4 m/s | 575 | | 8.3 |
| **his measurement** | **655** | | **7** |

Ours is his model to 1-2 %; both are 13 % low in peak and 20 % long against his measured stroke
(he names the felt's hysteresis and the stick as what the model leaves out).

`test_timpani_stroke.py`: the force solve, and a linear felt (alpha = 1) on one mode against the
exact two-mass solution (error under 1 %, peak under 0.5 %).

## On the replica (kettle A, 0.12 m from the rim: Fleischer 1/05 5.4.2)

`scripts/percussion/timpani_first.py levels` -> reports/percussion/timpani/first/levels.json: a
ladder of velocities 0.02-8 m/s per tuning, the sound power over the first second (as
`tutti/rooms/levels.py` computes it: the mean square on a 1 m sphere x 4 pi).

| | contact at 0.2 / 1.4 / 5 / 8 m/s | L_W(1 s) at 0.2 / 1.4 / 5 / 8 m/s |
|---|---|---|
| E2 (1175 N/m) | 15.7 / 11.2 / 9.8 / 9.4 ms | 72.2 / 92.2 / 98.8 / 100.2 dB |
| A2 (2700 N/m) | 13.9 / 9.2 / 7.8 / 7.5 ms | 71.8 / 96.0 / 105.7 / 108.0 dB |
| D3 (4981 N/m) | 12.7 / 7.7 / 6.3 / 5.9 ms | 64.0 / 95.0 / 107.7 / 111.5 dB |

(levels.json has every row.) The softer the head the longer the contact. Weinzierl et al. 2018's
timpanists span 58-108 dB of sound power: ff is the velocity that puts D3 at 108 dB (5.16 m/s),
pp the one that puts the quietest note at 58 dB (0.164 m/s); mf is Rhaouti's 1.4 m/s. E2 cannot
reach 108 at any velocity (100 dB at 8 m/s): a low drum radiates its principal poorly.

**The tension's glide** at ff: dT/T peaks during the contact (E2 0.145) and is 0.1-0.3 % once the
mallet has left, about 1-5 c on the principal, falling to under 1 c by 0.1 s. See the listening
set's README for what the references say.

## Open

- pp extrapolates the felt's law: Rhaouti fitted K and alpha "in the usual range of the excitation
  force"; at 0.16 m/s the peak force is ~1 N.
- The contact is 20 % long against the one measured stroke; hysteresis, the stick and a contact
  patch that grows from a point are the candidates (all left out by Rhaouti too).
