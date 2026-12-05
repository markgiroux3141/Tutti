# The double reed and the mouth, simulated in depth (a spike; plan, 2026-12-04)

The user's call (2026-12-04): pause the oboe's embouchure work and simulate the reed and the mouth as deeply as
it takes to get information we don't have: the reed's 3D structure and material, the flow through it, the lips as
soft tissue, the mouth as a pressure vessel, the water on the reed. Compute is no object (Rust and the RTX 3080
are there); once the question is answered, keep what matters and pare the rest down into the engine.

Read first: [OBOE_DEPTH_PLAN.md](OBOE_DEPTH_PLAN.md)'s top two "Status" blocks and
`reports/woodwind/oboe_edge/README.md` (the question), then `reports/woodwind/oboe_emitter/README.md` (the target).

## Status (2026-12-05): D0-D1 done; the resolved flow doesn't taper

Branch `spike/reed-deep`, uncommitted. Everything in `reports/woodwind/reed_deep/README.md`.

- **Tools**: `crates/tutti-deep` (2D compressible Navier-Stokes, gap-fitted ALE mesh, relaxed non-reflecting
  boundaries; `tutti_engines.deep_flow2d_run`) against its Python reference `tutti/woodwind/depth/flow2d.py`
  (`tests/woodwind/test_reed_deep.py`: within 1e-9). The GPU wasn't needed: cases run side by side on the CPU.
- **D0**: Poiseuille within 0.2 %; a sharp slot's Cd grid-converged but ~6-10 % above measured orifices
  (provisional); the water film doesn't give the edge (A#3's fall 0.044-0.077 ms; E4 stops speaking or
  sharpens).
- **D1, the decision: no taper.** The beam's tip follows Bernoulli to ~10 um and its unsteady closing falls as
  fast as Bernoulli's (47 against 51 us). A lip-flattened tip throttles viscously early but moves the fold up to
  a 60-120 um gap (zeta_eff 3.8 / 3.0 against the engine's 3.2; one-way fall 0.066-0.068 ms, shorter). Almeida
  2007's measured reed peaks at 7.4 kPa, earlier than every flow law (resolved 10.4-11.4, Bernoulli 10.7): the
  lever is the reed's area law (stiffening as it closes from the sides), not the flow.
- **After D1** (`scripts/woodwind/reed_deep_real.py`): a played reed's slit shuts at our pace (Almeida 2002
  Fig. 10: 155-186 us from half open; ours 125-135 on E4), so the difference is the flow on it; the real
  reed leaks ~9 % of its peak flow through the shut blades (Almeida 2007), ours shuts to zero.
- **The spike's verdict**: the kazoo is the embouchure regime's, not the reed's or the flow's. D2-D5 wait.
  Next: [OBOE_LEAK_HANDOFF.md](OBOE_LEAK_HANDOFF.md) (a leak probe, then the settled embouchure).
  Almeida et al.'s image analysis (Acta Acustica 93(4) 2007, hal-00109075) has no open file; the user may
  write to the author.

## The question

The real oboe's reed flow closes over 0.2-0.4 ms at mf with a smooth minimum (the body inverted against Iowa and
Philharmonia); ours drops in a few samples onto a flat plateau, and that edge alone is the kazoo by ear. The last
session (`oboe_reed_edge.py`) found that **no reed mechanism in today's model moves it**: the slit closes
gradually, but quasi-static Bernoulli holds the flow the tube demands until the slit is almost shut (the staple's
pressure dives, the pressure across the reed reaches 2.4 p_M), then lets go: a fold of the static flow law against
the staple's load (zeta_eff 3.2 on A#3, ~1 on E4), which the loop keeps sharp. Only a smaller opening (a pinched
embouchure) gives the players' edge, at a level cost on A#3.

That conclusion rests on **one assumption: the flow is quasi-static Bernoulli all the way to closure.** In the
last 0.2-0.3 ms the gap is tens of um: viscosity, the jet's separation point, the air's inertia in the gap, the
pressure on the blades' surfaces near the tip, the reed's real 3D closure (sides or centre first) and the water
between the blades all change there, and none is in the model. **The spike's first deliverable answers: does a
resolved flow through a real reed's closing gap fall over 0.2-0.4 ms where Bernoulli falls in microseconds?**
If yes, the fix is in the reed and its flow, and the pinch isn't needed. If no, the fold is real physics and the
oboe goes back to the settled embouchure ([HANDOFF_OBOE_SETTLE_ADOPT.md](../fable/HANDOFF_OBOE_SETTLE_ADOPT.md),
the user's ear: "quite good").

## How deep it is today, and what's left out

| part | today | left out |
|---|---|---|
| the reed | one number (the slit's area): a mass-spring-damper in area, Almeida et al. 2007's static law, a stiff penalty shut | the two scraped cane shells joined at the sides, the lens-shaped slit and how it closes, side and torsion modes, the cane's anisotropy, loss and moisture |
| the flow | quasi-static Bernoulli through the area, the staple's recovery (one coefficient, C_P 0.8) | viscosity in the gap, the jet's separation and inertia, the flow's pressure on the blades, turbulence |
| the reed's channel | one lumped volume at the staple's top (tuned on pitch) | the duct from the tip to the staple: its shape, losses and inertia |
| the lips | per-note numbers (resonance, damping, beating pressure, opening, smoothing) | soft tissue wrapping the blades, the contact's place, area and pressure distribution, saliva |
| the mouth | an ideal pressure (a 1D tract was tried: <= 1 dB, the bore's impedance 20-50 dB over the mouth's at the staple) | a cavity with compliant walls; expected to matter least |
| water | none | wet cane (softer, lossier, heavier); a film between the blades: capillary adhesion (2 gamma / h: ~7 kPa at a 20 um gap, the size of p_M 13 kPa) and squeeze damping (water ~55x air's viscosity) |

Probes that exist: a tapered beam blade with a lip mass and contact (`scripts/woodwind/oboe_blade.py`); every hook
in `scripts/woodwind/oboe_reed_edge.py` (the Python reference, off = bit for bit).

On the user's questions: the mouth's bulk pressure is even (the air there moves at a few m/s: ~10 Pa against a
4 kPa breath); near the tip it isn't (the inflow accelerates along the blades' outer faces: a suction that is part
of the force closing the reed, folded into one number today). The lips' contact pressure is uneven and modellable.

## Stages (each answers something alone; stop and report at each decision point)

**D0, tools and benchmarks (first session).** Decide the solvers by a short benchmark, write the Python reference
for each kernel, and validate:
- the flow solver against exact and measured cases: plane Poiseuille in a slit; a sharp slit's discharge
  coefficient at high Reynolds number (a literature value, sourced); and **Almeida et al. 2007's measured flow
  through the reed at its measured static openings** (`data/datasheets/almeida_2007_fig13.csv`): a real
  measurement the resolved flow must reproduce where Bernoulli + C_P fits it;
- a cheap probe on the way, in today's loop: the water film (capillary adhesion when the gap is under a film
  thickness, and the film's squeeze damping) as a hook in `oboe_reed_edge.py`, scored as last session (an hour;
  it tests the one new mechanism that is the size of p_M).

**D1, one-way flow through the closing gap (the decisive stage).** 2D (the reed's mid-plane: mouth plenum, the
slit's lens section along the flow, the channel to the staple), walls moved as today's A#3 slit moves, the mouth
and staple pressures from today's loop as boundary conditions (`oboe_reed_edge.run` gives `reed`, `mouthpiece`,
`ctl.mouth_pa` at 96 kHz). Out: the resolved flow U(t) beside Bernoulli's for the same gap and pressures, its fall
time (`oboe_emitter.fit_pulse`) and its minimum's shape; the pressure along the blades (the flow's force). Then the
same with the gap closing at the side-to-centre pattern D2 predicts. **Decision point: does the flow taper?**

**D2, the reed's structure.** Finite elements: two scraped cane shells (orthotropic: stiff along the fibres, soft
across), joined at the sides, tied at the binding on the staple, the slit between them. Geometry: Vergez et al.
2003 Fig. 4 (as `oboe_blade.py`), Almeida et al. 2002 (slit width 5.3-5.9 mm), the tie width from Salter; the
scrape's thickness map `provisional: model knowledge` until measured (below). Material: the Arundo donax paper
(MDPI Materials 18, 2759: density 670-1060 kg/m^3 outer layer, moduli), wet values from the cane-moisture
literature (find and fetch; the user fetches walled PDFs). Validate: the static closure (Fig. 13's area vs
pressure), the free reed's first mode (~2-3 kHz played, measured), the played opening (Almeida et al. 2002 Fig. 10,
`data/datasheets/almeida_2002_fig10.csv`) and the image analysis (`cache/woodwind/sources/oboe/almeida_image_hal-00109075.pdf`:
the cached copy is a bot-check page; the user fetches the PDF). Out: the closure pattern (which part of the slit shuts first), the area-vs-time near closure, the
modes, wet vs dry.

**D3, water.** A thin film between the blades (the lubrication equation in the gap, a meniscus at its edge) and
the wet cane's properties on D2's shells, coupled to D1's flow. Out: does the film hold the tip shut, peel it open,
or round the minimum?

**D4, the lips.** A soft viscoelastic solid (the tissue's moduli already sourced in OBOE_DEPTH_PLAN.md: 33.7-303 kPa,
Q 0.46-1.8) in contact with D2's shells over a sourced coverage, pre-stressed by the embouchure, with friction and
saliva adhesion; checked against Gazengel et al. 2007's lip impedance and lipped-reed modes (~1.2 and ~4 kHz).

**D5, two-way coupling.** D1-D4 together, coupled at the staple to the 1D bore (today's engine as the boundary,
in lockstep), the mouth as a cavity with compliant walls (`tract.py`'s wall law) last. Play A#3, C4, D4, E4 at mf;
score as `oboe_reed_edge.score` (the edge, the top, the level by the flow's h1, the pitch by YIN), against Iowa and
Philharmonia. 3D where 2D leaves a question open.

**D6, pare down.** Which effects moved the edge; a reduced law for `double_reed.py` behind a switch defaulting to
today's (both engines, Rust within 1e-9), the oboe's caches re-keyed only on the user's go, options with numbers
first.

## Compute and tools (the choice is delegated: the user, 2026-12-04)

- Python reference for every kernel (small grids, an agreement test), as the hard rule says; production kernels in
  a **new crate** (e.g. `crates/tutti-deep`, exposed through `tutti-py`); never touch `tutti-woodwind`'s engines.
- D1 sizes: the jet reaches 100-150 m/s (Mach 0.3-0.45), so a standard lattice-Boltzmann scheme at the physical
  sound speed is marginal; prefer a compressible finite-volume Navier-Stokes solver, or a low-Mach solver with the
  acoustics left to the 1D boundaries (fine for one-way D1). A **gap-fitted grid** (the cross-gap coordinate scaled
  by the local gap h(x, t)) keeps ~20 cells across the slit at any opening, so closure never runs out of resolution;
  a minimum gap of a few um with contact below it. 2D at that resolution is ~10^5-10^6 cells: Rust on 16 cores runs
  a few periods in minutes to an hour; if runs pass ~30 min, or for 3D (~10^8 cells, more than the 3080's 10 GB at
  20 um uniform; refine locally), port the kernel to the GPU (Rust + wgpu compute, keeping the CPU path as the
  reference). Estimate every run's time from a measured rate before calling it quick.
- D2 / D4: shell and solid elements, ~10^4-10^5 degrees of freedom, implicit in time at the flow's step: Rust (or a
  Python FEM library for the static and modal checks first).

## Measurements that would help (optional; ask the user)

The scrape's thickness map of a real oboe reed (a micrometer at a grid of points, or a backlit photo of two or three
commercial reeds against a ruler), dry and soaked weight, and the tip opening at rest. The user owns a clarinet, not
an oboe; reeds are cheap.

## Rules

Every value carries its source (paper, `web:`, `design: ...`, `provisional: model knowledge (...)`); replicate,
then relax; check against reality, not self-agreement; whole notes, not attacks; every listening comparison at
-20 LUFS; all randomness through `tutti.core.common.rng`. Work on a branch `spike/reed-deep` in this checkout (a
new worktree checks out CRLF and misses every cache), commit only when the user says, targeted tests only. Report
progress at each stage; flag diminishing returns. Results to `reports/woodwind/reed_deep/README.md`, the plan's
"Status" here, OBOE_DEPTH_PLAN.md and CLAUDE.md.

## Paste-ready prompt

```
Spike: the oboe's double reed and the mouth, simulated in depth. Read
docs/woodwind/REED_MOUTH_DEEP_PLAN.md first, then the top two Status blocks of
docs/woodwind/OBOE_DEPTH_PLAN.md and reports/woodwind/oboe_edge/README.md.

The question: the real reed's flow closes over 0.2-0.4 ms with a smooth minimum; ours drops in
a few samples (the kazoo). Last session showed no mechanism in today's 1-DOF reed moves it,
because quasi-static Bernoulli holds the flow until the slit is almost shut. Test that assumption
with resolved physics: the reed as 3D cane shells, the flow through the closing gap, the water
film, the lips as tissue, the mouth last. Compute is no object; Rust and the GPU are yours to
choose, with a Python reference and an agreement test for every kernel, in a new crate (never
the instrument engines).

Start with D0 (benchmark and validate the flow solver on Poiseuille, a slit's discharge
coefficient and Almeida 2007's measured reed flow; plus the cheap water-film hook in
oboe_reed_edge.py), then D1 (one-way 2D flow through A#3's closing gap driven by today's loop):
does the resolved flow taper where Bernoulli snaps? Stop and report there with numbers before
D2. Work on a branch spike/reed-deep, commit only when I say, every value sourced or tagged
provisional.
```
