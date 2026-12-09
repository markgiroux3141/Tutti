# Handoff to Claude Fable 5.2: design a reed lab for the double reeds' pp (bassoon first, then the oboe)

Written 2026-12-07 by Claude Opus 5.5 for Claude Fable 5.2, working in this repository (Tutti, `D:\Claude Code
Projects\Tutti Physics Based Instruments`, branch `bassoon`, Windows, Claude Code). The user calls this problem
the "white whale": it affects both double reeds. **This handoff asks for a design, not a build.** The user reads
your design and decides before anything is built (docs/woodwind/REED_LAB_HANDOFF.md Step 2).

## The problem

Our double reeds slam shut on every note at every dynamic: the blades meet for 3-24 % of each period (bassoon; the oboe 10-15 %), and
the shut / reopen instants make the brightness (44-78 % of the reed pressure's energy above 1 kHz is made in
±0.3 ms around them; reports/woodwind/bassoon/pp/README.md). A real player's pp lives nearly shut **without
touching**, and is 12-20 dB under ff and much darker. Ours can't: the quietest note our bassoon holds beats,
8 dB under ff (TinySOL's pp: 12.5-20.5 dB under).

The evidence that the fault is the reed's motion, not the tube or the flow law:

- **The hand of God, bassoon** (reports/woodwind/bassoon/pp/README.md): a real pp's opening (never shut,
  swinging 0.1-0.6 S0, from TinySOL inverted through our body) forced into our loop gives -13.7 dB re ff
  (TinySOL -16.6) and 1-2 kHz within +3 / +9 dB of TinySOL (ours +10 / +19).
- **The hand of God, oboe** (reports/woodwind/oboe/god/): Iowa's opening in our oboe sounds like Iowa.
- **The re-inversion, oboe** (docs/woodwind/OBOE_REED_RESPONSE_PLAN.md "R0's 'nearly shut' is the flow
  law's"): with the slit's viscous flow the real reed works at 0.16-0.46 S0, never shut, peak / mean 1.7-2,
  compliance ~0.05 mm^2/kPa flat to 1.7 kHz, lagging 15-35 deg.
- **Every one-number change to the reed has failed on both instruments** (981 oboe held notes; the bassoon's
  pp regime, crow, lip and reed-lab checks): resonance, damping, the lipped resonance lowered, a viscoelastic
  lag, the opening law's exponent, the flow parameter, recovery, a leak, a squeeze film, a soft contact, the
  airway, the bore's upper peaks, the player's waver, a listening player. **Put at the real reed's
  operating point, our reed loses the register** (oboe E4-A5, bassoon 19-42 / 60 whole notes); left at
  today's, it beats.
- **The bassoon's onset is inverse on 18 of 19 notes** (reports/woodwind/bassoon/pp_regime/README.md): no small
  non-beating oscillation wider than < 5 % of the breath, even with a near-massless reed.
- **Grothe's artificial mouth also beats at pp** (his reed pressure 1.1-1.3 p_m at both dynamic extremes), and
  every reference our bassoon matches is an artificial mouth; every human-played one is darker
  (docs/woodwind/BASSOON_PLAN.md decision 12). The large branch is real; a player's reed doesn't shut under it.

## The newest clue (2026-12-07, reports/woodwind/bassoon/reed_lab/README.md)

The viscous slit, Poiseuille in series with Bernoulli, with the blades feeling half its drop, at today's
operating point, gave the best pp so far: never shut at pp and mf, -10 dB re ff, the energy above 2 kHz within
4 dB of TinySOL (today +20), 50 / 60 whole notes (today 44). It works by holding the blades open as they near
closure, a force growing as 1 / S^3. **But Grothe's static measurement of the same reed falsifies it**: his
Fig. 4.16 (digitized: `data/datasheets/grothe_2014_fig4_16_flow.csv`) is fitted worse by every slit than by plain
Bernoulli, and the slit holds the reed 4.2 x more open near closure than his measured area (Fig. 4.15). With the
blades feeling the whole drop (the area right), everything returns to today's.

So the target is sharp: **a reed whose closing is resisted dynamically, holding it off the staple in a beating
regime's place, while its static area and flow stay Grothe's measured curves.** A lumped reed with Grothe's
static law slams. Does a distributed one with the same static law? One hypothesis to weigh (yours to rank): in
a distributed blade the closing region's effective mass, stiffness and loss change with the opening (only the
thin corners and tip move near closure; the lips load a patch, not a point), so equal static curves can hide
very different dynamics near closure.

His data also show what our reed lacks statically: the flow outlives the visible slit (an excess area up to
~0.2 mm^2, 0.03 S_inf, near pM, ~0.06 mm^2 still at 1.2 pM: "lateral gaps at the sides of the reed blades,
which are not detectable in the front view", thesis p. 81), and the fall from saturation to closure is ~15 %
gentler than Bernoulli's. A distributed reed should reproduce these.

## What a real reed has that ours doesn't (the user's brainstorm; REED_LAB_HANDOFF.md)

Ours: one area, one mass-spring-damper, a hard contact at zero; the lips only rescale S0, pM, f, Q from Grothe's
silicone / glycerin lip at one position; the mouth an ideal source. Missing: (1) closing across the width (the
lens closes progressively; the wires and the mouth's corners set it); (2) the lips as bodies (soft, massive,
lossy pads over a large patch: on the bassoon the whole blade is in the mouth, the wires at the lips); (3) the
corners' pressure from a round embouchure; (4) the slit's air (viscous below ~0.3 mm, inertia); (5) the player
as a controller (now tested, negative); (6) two blades, more modes, orthotropic and heterogeneous cane.

**The geometry, measured** (Ewell & Williams 2002, eight finished cane reeds; `data/datasheets/ewell_2002_*.csv`,
`scripts/woodwind/digitize_ewell_2002.py`): both blades' thickness at 15 stations (1-26 mm from the tip) x 5
points across the width. Centre 0.23 mm at 1 mm from the tip, 0.53-0.59 at the heart (6-8 mm), ~0.7 from 10
mm; **the edges 0.43-0.68 of the centre near the tip** (bending stiffness ~t^3: the corners 3-12 x softer, before
the cane's cross-grain softness); spine / channels nearly equal; the two blades within ±8 %; tip 14.5-16.8 mm
wide, blade 25-28.5 mm; the opening 1.5-2.5 mm at 1 mm from the tip; each reed's crow and a player's timbre
ratings (the two darkest reeds have the thinnest corners and the most open tips; n = 8, one player). Units are
inferred (0.01 mm), the method article unfetched. Also `cache/woodwind/sources/bassoon/images/` (a labelled reed
diagram: tip, corners, heart, channels, spine, rails, wires; a photo of a reed's side and face).

## Data for validation (all in the repo)

- **Grothe's reed** (Selmer 270M, synthetic; thesis `cache/woodwind/sources/oboe/experimental investigation of
  bassoon acoustics.pdf`): the static area law (Fig. 4.13, 4.15: kappa ~1.5), the static flow incl. the tail (Fig.
  4.16), Tables 4.1-4.2 (qA, pM against lip force at five lip positions; `bassoon_reed.QA_COEF`, `PM_COEF`),
  Table 3.2 (fr 1306 Hz, Qr 4.3, Sr 26 mm^2), Grothe 2012 Fig. 4 (the lipped resonance and Q against the slit
  height; `bassoon_reed.FIG4_*`), his played spectra (Fig. 5.17) and players' lips / breath (Grothe 2015).
- **The lips**: Gazengel et al. 2007 Table 1 (human lips' mass 2-6.3 g, damping 5.8-29 N s/m, compliance
  11-300 um/N; Grothe's glycerin lip 5-11 x less damped; `cache/woodwind/sources/oboe/EXPERIMENTAL_INVESTIGATION_
  OF_THE_INFLUENCE_OF_THE_MECHANICAL_CHARACTERISTICS_OF_THE_LIP.pdf`).
- **The motion**: Ishibashi & Idogawa 1985's measured opening (G2 loud / soft, C2 / E2 spectra; `digitize_
  ishibashi_1985.py`); our reed's closing / reopening edges already match it (reports/woodwind/bassoon/corners/).
- **The oboe's reed**: R0's response (OBOE_REED_RESPONSE_PLAN.md), Almeida et al. 2007 (static flow, leak),
  Vergez et al. 2003 (`Toward_a_Simple_Physical_Model_of_Double-Reed_Musi.pdf`), Almeida et al. ISMA 2004
  (internal + external, `Physical model of an oboe.pdf`), the cane paper (`The Physical and Mechanical
  Properties of Arundo donax Reeds...pdf`).
- **Targets on the tube**: TinySOL pp / mf / ff (`real instrument samples/TinySOL bassoon`), Bn1's breath (Fuks &
  Sundberg), DAGA 2021's bassoonist (`digitize_grothe_2021.py`), the hand of God's openings.

Not in the cache (find open copies, or list them for the user, each URL alone in a code block): Avanzini & van
Walstijn 2004 (the clarinet reed-lip-lay in 1-D), Chatziioannou & van Walstijn 2012 (2-D finite differences),
Spatz et al. 1997 (Arundo donax mechanics), Obataya & Norimoto 1999 (cane damping), Ewell & Goranson 2000 (the
measurement method), the IDRS crow recordings of Ewell's reeds.

## The tools, with measured costs

- `tutti/woodwind/bassoon_reed.py`: the reed and the tube (`simulate`: FS_SIM 96 kHz, the double-reed engine's
  tube line for line). The tube can be driven by a forced opening (`forced_area_m2`), a flow source
  (`drive_flow_m3s`) or a moving lip (`reed_track`); the reed's coupling is the first node's implicit flow solve.
  A new reed plugs in there. New physics as options defaulting to today's (bit for bit; tests/woodwind/
  test_bassoon_reed.py).
- `scripts/woodwind/bassoon_b3.py play` (one note), `bassoon_reed_lab.py` (all 60 notes judged: whole notes,
  pitch, shut share, level re ff, > 1 / 2 kHz and band tilts against TinySOL, Fig. 5.17; `flow` the static
  check), `bassoon_pp_regime.py` (ramp / hold / onset / seed: the pp regime and the onset's kind).
- Python runs a 1.5 s note in ~8 s idle (5 x real time), 17-27 s with the machine loaded; the 60-note grid 1.5-3 min
  on 10-14 workers idle (300 runs took 7.4 min on 14 workers beside another job). Rust and the GPU (RTX 3080) are available; any engine ported keeps its Python reference
  and an agreement test.

## What to hand back: `docs/fable/REED_LAB_DESIGN.md`

1. **The hypotheses, ranked**: which missing freedom most likely holds a nearly-shut, in-register state, with
   the evidence for and against each (including "it can't be reached in a reed model, because ..." and what
   measurement would settle that). Reconcile the two closing clues: the thin corners (Ewell) would close
   first; Grothe's side gaps pass flow after the visible slit shuts.
2. **The model, specified**: the blades (an orthotropic plate with a thickness field, a strip of beams across
   the width, or less: argue the smallest model that can show the effect), the boundary at the wires, the lips
   (a distributed viscoelastic foundation, mass, its patch and position; upper / lower; the corners'
   pressure), the blade-blade contact across the width, the side seams, the aperture's area and the flow
   (Bernoulli where open, lubrication where thin, the side gaps), the pressure loading on the blades. Every
   parameter with a source or tagged `provisional: model knowledge (...)`; note what Grothe's synthetic
   reed's material must be fitted from.
3. **The numerics and the cost**: the time step a plate of cane or plastic at these thicknesses needs (explicit
   vs implicit / modal), its coupling to the tube at 96 kHz, the expected cost per 1.5 s note in Python, Rust
   and on the GPU, and whether a quasi-static or modal reduction can answer the question first.
4. **The validation ladder with pass / fail numbers**, before the tube: Fig. 4.15 / 4.16 (area and flow,
   including the tail and the gentler fall), Tables 4.1-4.2 (lip force and position), Grothe 2012 Fig. 4
   (resonance and Q against the slit height), Ishibashi's edges, the oboe's R0 response. Then on the tube:
   a never-shut pp in the register at Bn1's pp breath, -12..-20 dB re ff, TinySOL's > 1 / 2 kHz, today's
   whole notes kept at mf / ff.
5. **The cheapest decisive experiment** you can see before the full lab (e.g. the smallest distributed reed
   fitted to Grothe's static curves: does it slam on the tube as the lumped one does?), with its cost.
6. **The distillation**: what effective law to read off a working lab (an opening-dependent mass / stiffness
   / loss, a second degree of freedom, a flow-law tail) to fold into the fast reed behind a switch; then the
   oboe.
7. **Milestones** for the build sessions, each ending in numbers the user can judge.

## Ground rules (the user's)

- **Design only; build nothing** beyond cheap checks you need to rank hypotheses (scripts in
  `scripts/woodwind/`, results in `reports/woodwind/bassoon/reed_lab/`); give the command that reproduces each
  number.
- Don't edit `air.py`, `double_reed.py` or `oboe.py` (the oboe's caches re-fit on their bytes). New physics in
  `bassoon_reed.py` or modules beside it, as options defaulting to today's, bit for bit.
- Every value sourced or tagged; replicate, then relax; check against reality before calling anything done;
  whole notes judged, not attacks; listening comparisons at -20 LUFS (`tutti.core.common.finish`).
- Targeted tests only (`tests/woodwind/test_bassoon*.py`, `test_bore_impedance.py`). Ruff on named files only.
- Estimate a run's time from measured rates before starting it; render only on an idle machine (ask the user).
  `OPENBLAS_NUM_THREADS=1` with worker pools.
- Windows: `pathlib`, `encoding="utf-8"`, LF; write patch scripts with a file tool, not shell heredocs; never
  `python -c` with backticks. PDFs: `uv run --no-project --with pymupdf python -I <script> <pdf>`.
- Don't install packages without asking; walled sources: ask the user, each URL alone in a code block.
- Don't commit. Label hypotheses as hypotheses.

## Paste-ready prompt

```
You are Claude Fable 5.2 in the Tutti repository (branch `bassoon`). Read CLAUDE.md, then
docs/fable/HANDOFF_REED_LAB.md (the task: design, don't build, a reed lab for the double reeds' pp), then
reports/woodwind/bassoon/reed_lab/README.md, reports/woodwind/bassoon/pp_regime/README.md and
docs/woodwind/REED_LAB_HANDOFF.md. Background for the oboe: docs/woodwind/OBOE_REED_RESPONSE_PLAN.md ("Overnight",
"What is left"). Our double reeds slam shut at every dynamic where a real reed lives nearly shut without
touching; every one-number reed change has failed on both instruments, and the one that gave a real pp on the
bassoon (the viscous slit) is falsified by Grothe's static measurement of the same reed. Rank the hypotheses,
specify the smallest model that can show a nearly-shut, in-register state while keeping Grothe's static curves,
cost it, give its validation ladder with pass / fail numbers and the cheapest decisive experiment, and write it
all to docs/fable/REED_LAB_DESIGN.md. Cheap checks only, every value sourced or tagged, the ground rules in the
handoff; don't commit.
```
