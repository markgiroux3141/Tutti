# The reed-deep spike, D0-D1: the resolved flow through the closing slit (2026-12-04)

From [REED_MOUTH_DEEP_PLAN.md](../../../docs/woodwind/REED_MOUTH_DEEP_PLAN.md). The question (from
[../oboe_edge/README.md](../oboe_edge/README.md)): the real oboe's reed flow closes over 0.2-0.4 ms; ours drops in
a few samples, because quasi-static Bernoulli holds the flow until the slit is almost shut (a fold of the static
law against the staple's load, zeta_eff 3.2 on A#3). **Does a resolved flow through the closing gap taper where
Bernoulli snaps?**

**The answer: no.** At the resolution trusted here (2D, the slot's Cd ~6-10 % high), the resolved flow through
the closing gap does not taper for any closing shape. A free beam's tip follows Bernoulli to ~10 um and snaps
like it (the unsteady closing's 80-20 % fall 47 us against Bernoulli's 51 us on the same opening). A tip
pressed flat by the lips throttles the flow viscously long before it shuts (Cd 0.06-0.16 at 20 um) and does
soften the last stretch, but its Cd climbs steeply between 40 and 160 um, so the fold moves up to a 60-120 um
gap instead of going away: zeta_eff 3.8 (1 mm flat) and 3.0 (3 mm) against the engine's 3.2, and the one-way
fall shortens (0.066-0.068 ms against 0.083). Almeida et al. 2007's measured reed (no lips) peaks at 7.4 kPa;
every resolved law moves the peak later (10.4-11.4 kPa) and fits it worse than Bernoulli with the staple's
recovery (rms 19-24 ml/s against 11). The early peak is the reed's, not the flow's: a reed that stiffens as it
closes (closing from its sides inward) flattens U(dp) near closure, which is also what the fold needs. That points
D2 at the closure's mechanics (area against pressure) more than at the flow.

Probes only: no engine, instrument or config change; branch `spike/reed-deep`, nothing committed.

## The tools

- `tutti/woodwind/depth/flow2d.py`: the Python reference. 2D compressible Navier-Stokes, cell-centred finite
  volumes on one structured block whose vertices are affine in the gap h (x0 + h q: a gap-fitted grid keeps the
  same cells across the slit at any opening); HLLC fluxes, MUSCL / van Leer, Green-Gauss viscous gradients with a
  jump correction, SSP-RK2 with ALE swept areas (the geometric conservation law holds to round-off: a uniform
  flow on a mesh closing 7x stays uniform to 1e-12). Walls (moving), symmetry, a total-pressure inlet and a
  static-pressure outlet, hard or **relaxed** (non-reflecting: the incoming characteristic relaxed toward the
  target at a rate K; Poinsot & Lele 1992's LODI, Rudy & Strikwerda 1980).
- `crates/tutti-deep` (`flow2d.rs`): the line-for-line Rust port, exposed as `tutti_engines.deep_flow2d_run`;
  single-threaded, cases run side by side. `tests/woodwind/test_reed_deep.py`: Rust against Python after 60
  steps of a driven, closing, viscous reed tip, hard and relaxed: state within 1e-11, flows 1e-9. ~1.9 M
  cell-steps / s per thread.
- The reed's mid-plane mesh (`reed_mesh`): a C-grid round the lower blade's tip (nose radius 50 um, half the tip's
  0.1 mm: provisional, model knowledge), from the lip's seal on the outer face (3 mm back) round the nose and 4 mm
  down the channel; the upper half by symmetry. The gap opens downstream as the closing shape says (below).
- `scripts/woodwind/reed_deep_flow.py`: every run here (`poiseuille`, `slot`, `map`, `closing`, `analyse`);
  `scripts/woodwind/reed_deep_trace.py`: today's A#3 / E4 loops saved as the drive.

## D0: validation

**Plane Poiseuille** (`d0_poiseuille.json`; exact for laminar flow): the developed pressure gradient over
12 mu ubar / h^2 is 0.99888 (h 20 um, 16 cells), 0.99838 (50 um, 16), 0.99984 (50 um, 32); the profile within
0.4 % of the parabola off the wall cell.

**A sharp 2D slot** (`d0_slot.json`): 1 mm wide in a 0.1 mm plate, at 2 kPa (Re ~3800).
Cd against Bernoulli, averaged over 110-200 us (relaxed boundaries, `reed_deep_flow.py slot`):

| edge radius, grid | 1 kPa (Re 2700) | 2 kPa (Re 3800) | 4 kPa (Re 5400) |
|---|---|---|---|
| 10 um, coarse (1/2) | 0.676 | 0.738 | 0.727 |
| 10 um, base | 0.689 | 0.731 | 0.719 |
| 2 um, coarse (1/2) | 0.649 | 0.701 | 0.692 |
| 2 um, base | | 0.689 | |

The grids agree within 2 % (converged); a sharper edge lowers Cd, as it should. The 1 kPa cases are still
moving at 200 us (spread 13-16 % over the window), so 2 and 4 kPa are the values. The inviscid free-streamline
contraction is pi / (pi + 2) = 0.611 (Kirchhoff 1869, von Mises 1917); measured sharp-edged orifices at
Re ~4e3 sit near 0.62-0.65 (provisional: model knowledge). The solver's 0.69-0.73 is **~6-10 % high on
contraction-limited flow**: fine for D1's question (its shapes differ by factors of 5-30), too coarse to tune a
law on.

**Almeida et al. 2007's measured reed** (Fig. 13's markers, `data/datasheets/almeida_2007_fig13.csv`): each law
fitted with the static opening S = S0 - dp / k_s (two parameters), the rms misfit and the peak's pressure.
The measured peak is at 7.4 kPa rising, 5.6 kPa falling (`d1_analysis.json` "almeida_2007"):

| law | rising: rms ml/s | peak kPa | falling: rms ml/s | peak kPa |
|---|---|---|---|---|
| Bernoulli | 15.6 | 10.7 | 22.9 | 7.9 |
| Bernoulli + the staple's recovery (C_P 0.8, S_c 4 mm^2) | 11.2 | 9.5 | 18.2 | 7.1 |
| the engine (smoothing + recovery) | 10.7 | 9.4 | 16.9 | 7.0 |
| resolved, beam (D1's map) | 19.4 | 11.4 | 27.1 | 8.4 |
| resolved, lip1 | 21.0 | 10.4 | 27.9 | 8.0 |
| resolved, lip3 | 24.0 | 10.6 | 29.4 | 8.0 |

No law reaches the measured peak with a linear reed (S = S0 - dp / k_s). The resolved laws fit worse than the
analytic ones: their Cd falls with dp when the reed is open (beam at 80 um: 1.08 at 3 kPa, 0.81 at 40) but rises
with dp when it is nearly shut (viscous: beam at 10 um, 0.25 to 0.59), and the second wins near the peak. The
fair comparison is the beam (Almeida's artificial mouth has no lips). What would move the peak earlier is the
reed's own law: an area that stops falling linearly as it closes. Almeida et al.'s image analysis
(hal-00109075) measures that area, but the copy in `cache/woodwind/sources/oboe/` is the site's bot-check page,
not the PDF.

**The water film** (`d0_film.json`; the `wf` hook in `scripts/woodwind/oboe_reed_edge.py`, off = bit for bit):
films 5-20 um thick per blade over the tip's last 0.5-2 mm bridge the gap under 2 h_w, pull the blades together
with Laplace's pressure 2 gamma / h (gamma 0.072 N/m, CRC) and damp them as Reynolds' squeeze film (mu 1e-3,
CRC), rupturing at 2-5 x 2 h_w. **It doesn't give the edge**: A#3's fall stays 0.044-0.077 ms (today 0.077), the
top -19 to -22 dB (today -22.2), the minimum just held shut longer (near_min 0.04-0.20); E4 either stops speaking
(the bridge holds it shut: 9 of 14 variants) or sharpens (fall 0.03 ms against today's 0.13). Capillary adhesion
is the size of p_M (7 kPa at a 20 um gap) but it acts after the flow has already fallen.

## D1: the flow through the closing gap

### The map: the steady discharge coefficient of the closing tip

`d1_map.json`, `d1_map_beam_small.json`, `d1_map_lip1.json`, `d1_map_lip3.json` (`reed_deep_flow.py map`).
Cd = q' / (h sqrt(2 dp / rho)) per unit depth at the reed's mid-plane, dp = p_m - p_r (mouth to the channel's end
4 mm down, where the 2D channel has recovered on its own). Every case ran 120 us, or 300 us where the last
quarter still drifted (80-640 um; the large gaps' plenum settles slowest); every value below drifts under 2.5 %
over its last 30 us, most under 0.5 %. Three closing shapes bracket what D2 will say (provisional: model
knowledge):

- **beam**: a free cantilever's tip on a rest channel rising 0.05 / mm (Almeida et al. 2007 Fig. 14 by eye); the
  gap opens 0.081 / mm behind the nose at closure.
- **lip1, lip3**: the tip pressed flat by the lips over 1 mm / 3 mm, then opening 0.031 / mm.

| gap um | beam 3 / 8 / 15 / 25 / 40 kPa | lip1 3 / 8 / 15 / 25 | lip3 3 / 8 / 15 / 25 |
|---|---|---|---|
| 5 | 0.12 / 0.19 / 0.26 / 0.31 / 0.37 | 0.004 / 0.007 / 0.010 / 0.012 | 0.002 / 0.003 / 0.004 / 0.005 |
| 10 | 0.25 / 0.40 / 0.50 / 0.57 / 0.59 | 0.017 / 0.027 / 0.036 / 0.045 | 0.006 / 0.010 / 0.013 / 0.017 |
| 20 | 0.51 / 0.72 / 0.81 / 0.80 / 0.73 | 0.058 / 0.093 / 0.12 / 0.16 | 0.023 / 0.037 / 0.050 / 0.063 |
| 40 | 0.87 / 1.00 / 0.97 / 0.89 / 0.78 | 0.18 / 0.29 / 0.37 / 0.43 | 0.085 / 0.14 / 0.18 / 0.22 |
| 80 | 1.08 / 1.04 / 0.99 / 0.91 / 0.81 | 0.47 / 0.62 / 0.66 / 0.65 | 0.28 / 0.41 / 0.48 / 0.51 |
| 160 | 1.08 / 0.99 / 0.97 / 0.92 / 0.83 | 0.68 / 0.75 / 0.75 / 0.74 | 0.54 / 0.65 / 0.67 / 0.66 |
| 320 | 0.99 / 0.96 / 0.96 / 0.91 / 0.83 | 0.71 / 0.77 / 0.78 / 0.76 | 0.64 / 0.73 / 0.74 / 0.73 |
| 640 | 0.83 / 0.86 / 0.84 / 0.82 / 0.77 | 0.69 / 0.75 / 0.74 / 0.72 | 0.64 / 0.73 / 0.74 / 0.72 |

Cd over 1 is real for the beam: its channel widens downstream of the nose and recovers pressure, as a diffuser
does. Cd rising with dp at the small gaps is the viscous signature (the boundary layers fill the gap; friction
counts less as the flow quickens).

### The flow law on A#3 and its fold

`d1_analysis.json`. Each map becomes a slit law by strip theory: an elliptic slit 5.5 mm wide, each strip at its
own gap and the map's Cd, against the engine's reed on A#3 (S0 2.45 mm^2, p_M 13 kPa: the centre gap 0.57 mm
open). zeta_eff = Z_c max |dU/d dp| on the closing branch (Z_c 1.6e8; above 1 the static law folds and the flow
snaps); the one-way fall is `oboe_emitter.fit_pulse` on each law's flow at today's loop's opening and pressures.

| law | zeta_eff | steepest at centre gap | U max ml/s | one-way fall ms |
|---|---|---|---|---|
| today's loop (its own flow) | 3.2 (last session) | | | 0.077 |
| Bernoulli | 4.4 | at shut | 139 | 0.096 |
| Bernoulli + recovery | 4.4 | at shut | 150 | 0.095 |
| the engine (smoothing + recovery) | 3.25 | 100 um | 129 | 0.083 |
| resolved beam | 5.1 | 30 um | 136 | 0.103 |
| resolved lip1 | 3.8 | 80 um | 100 | 0.068 |
| resolved lip3 | 3.0 | 160 um | 90 | 0.066 |
| players (Iowa / Philharmonia) | | | | 0.39 / 0.28 |

The engine's row gives last session's 3.2 back (the analysis's check). The slope's profile along the closing
(zeta at each centre gap):

| centre gap um | 284 | 171 | 114 | 80 | 57 | 29 | 12 |
|---|---|---|---|---|---|---|---|
| Bernoulli | 1.6 | 2.9 | 3.5 | 3.8 | 4.0 | 4.2 | 4.3 |
| beam | 1.6 | 2.8 | 3.4 | 4.0 | 4.3 | 4.8 | 3.8 |
| lip1 | 1.0 | 2.6 | 3.1 | 3.7 | 3.3 | 2.0 | 0.5 |
| lip3 | 1.1 | 2.6 | 2.9 | 2.9 | 2.5 | 1.0 | 0.2 |

The lips soften the last 30 um (zeta 0.2-0.5 at 12 um) and steepen the middle. **A throttle that switches on over
a narrow range of gaps moves the fold; it doesn't remove it.** A reduced "Bernoulli + a lip-flattened viscous
length" law is ruled out as the fix by its own numbers. To taper, the cut must spread over the whole closing,
which is what a reed whose area stops falling linearly (stiffening, closing from the sides) would do.

### The unsteady closing (one-way, beam)

`d1_closing_As3_beam.json` (`reed_deep_flow.py closing --note A#3 --shape beam`, 2.1 h on one thread): the
mesh's gap moved as the loop's slit (centre gap from 475 to 4 um over 0.5 ms, the last 270 um in ~0.15 ms),
the inlet at the loop's mouth pressure, the outlet at its staple pressure. The run starts from rest and its Cd
settles by ~300 us, before the steep part of the closing. Cd while closing: 0.96 at 80 um, 0.93 at 40, 0.86 at 20, 0.73 at 10, 0.47 at 5. The flow's 80-20 % fall
is 47 us against 51 us for Bernoulli at the same opening and pressures: **the flow's inertia and the unsteady
boundary layers add nothing that tapers.** Cd at 5 um closing (0.47, at ~25 kPa) is above the steady map's (0.26
at 15 kPa, 0.31 at 25): the pressure, and perhaps the air squeezed out of the closing gap (not separated here).
The lip shapes' closings were not run (~2 h each): the beam's follows its steady law, and the lips' steady law
already answers.

### After D1: two checks against the real reed (2026-12-05)

`scripts/woodwind/reed_deep_real.py` -> `real_reed.json`; no simulation.

**A played reed's slit shuts about as fast as ours** (`closing`). The last stretch of each closing, from the slit
at 55 % / 30 % of its top to shut (Almeida, Vergez, Causse & Rodet 2002 Fig. 10, one film frame ~31 us, ~377 Hz):

| | from 55 % | from 30 % |
|---|---|---|
| real reed, free | 155-186 us | 62-93 us |
| real reed, "bitten" (a sponge for the lips) | 92 us | 30-31 us (one frame) |
| the engine, E4 (330 Hz) | 125-135 us | 62 us |
| the engine, A#3 | 500 us | 135 us |

The slit's motion isn't the difference: ours shuts at the real reed's pace. What differs is the flow on it: the
engine holds its flow at the tube's demand while the slit halves, then drops it within the last 30 % (the fold).
The bitten reed shuts faster than the free one: the lips sharpen the closing, as D1's lip shapes did.

**The measured static curve has a floor** (`curve`; Almeida, Vergez & Causse 2007 Fig. 13, no lips):

| branch | q_max ml/s | at kPa | floor ml/s (share of q_max) | floor from kPa | peak / floor pressure | fall's linearity r |
|---|---|---|---|---|---|---|
| rising | 311 | 7.6 | 27.0 (0.087) | 46 | 0.16 | -0.9999 |
| falling | 247 | 6.3 | 22.6 (0.091) | 33 | 0.19 | -0.9992 |

The flow falls in a straight line from its peak (between 80 % and 20 % of the way to the floor) and levels off
at ~9 % of its peak once the blades touch: "it is very hard to completely close the reed"; narrow channels
between the blades stay open, "like rigid capillary ducts", their flow growing as dp^1/2 (the paper, Sec. III
and Fig. 10). A constant leak area in parallel with the slit: 27 ml/s at 46 kPa is **~0.10 mm^2**, ~3 % of the
bare reed's S0. **The engine has no leak: its flow is exactly zero while the slit is shut**, a hard corner at
every closing. Whether a lipped reed keeps the leak is not measured anywhere (provisional).

### What D1 leaves

- The flow is not where the edge comes from, in 2D, with a linear reed. Untested: 3D flow at the slit's side
  edges (strip theory only), and the lips' flattened length varying with the opening (each map holds it fixed).
- The real reed peaks earlier than any flow law allows (Almeida 2007): the reed's area law is the lever. D2's
  shells answer it directly (the static closure against Fig. 13, the closing pattern); a cheaper first step
  is a non-linear S(dp) (stiffening near closure) fitted to Fig. 13 and its zeta_eff, before any finite element.
- The real reed leaks (~9 % of q_max through the shut blades); ours shuts to zero. The next probe:
  [OBOE_LEAK_HANDOFF.md](../../../docs/woodwind/OBOE_LEAK_HANDOFF.md).
- **The spike's verdict**: the kazoo is the player's (the embouchure regime: the settled cell already gives the
  edge on E4), not the reed's or the flow's. D2-D5 wait until something points back at the reed.
