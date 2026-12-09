# The double reed's pp and darkness: cheap checks, then a reed lab (handoff, 2026-12-07)

The user: "This is our white whale at the moment, and affects the oboe as well. Obviously physics allows for it
to be possible because real players can accomplish it with a real reed, we just need to find the lever."
Plan chosen by the user on 2026-12-07 (the brainstorm below). Branch `bassoon`; nothing of it is built yet.

## The target, from the evidence

- **Bassoon, the hand of God** (reports/woodwind/bassoon/pp/README.md): a real pp's opening (never shut, swinging
  0.1-0.6 S0) forced into our loop gives a real pp's level (-13.7 dB re ff, TinySOL 16.6) and its spectrum near
  the players'. The tube and the flow law are fine; the reed's motion is the fault.
- **Oboe, the re-inversion with the slit's viscous flow** (docs/woodwind/OBOE_REED_RESPONSE_PLAN.md, "R0's 'nearly
  shut' is the flow law's"): the real reed never shuts, works at 0.16-0.46 S0 (peak / mean 1.7-2), and a viscous
  gap of tens of um, not contact, shapes the flow's pulse. Ours slams shut 10-15 % of every cycle on both.
- **Oboe, R1-R3 and the overnight (981 held notes):** every reduced reed put at that operating point loses the
  register (E4-A5) or becomes a near-sine: stiffness, resonance, damping, a viscoelastic lag, the viscous slit,
  the operating point, the airway, the bore's upper peaks.
- **Bassoon, the pp regime** (reports/woodwind/bassoon/pp_regime/README.md): the onset is inverse on 18 of 19
  notes; the softest held note beats (closed 3-20 %), a median 8.4 dB under ff (TinySOL's pp 12.5-20.5);
  eight reed / flow variants and a near-massless reed don't change it; DGK's second-order criterion can't judge
  it; Grothe's artificial mouth swings 1.1-1.3 pm at pp as ours (the large branch is real; a player's reed
  doesn't shut under it).
- Every reference our bassoon matches is an artificial mouth (silicone lips); every human-played one is darker
  (BASSOON_PLAN.md decision 12).

**The lever to find: a reed that lives nearly shut without touching and is stable there in its register.** In
our coupled system that state is unstable or unreachable; in a real one something holds it.

## The brainstorm: what a player and a reed have that ours don't

Ours: one area (one mass, spring, damper; a hard contact at zero); the lips only rescale S0, pM, f, Q from
Grothe's silicone lips at one position; the mouth an ideal source.

| Missing freedom | Real | Tried | Could it hold the nearly-shut state |
|---|---|---|---|
| 1. Closing across the width | the tip's lens closes from the sides inward, a progressive contact that stiffens; set by the wires and the corners of the mouth | closure smoothing (bassoon, <= 2.6 dB); the oboe's stiffening closure "kappa" (dark but fundamental-heavy, fragile) | high: derived, not guessed, in a distributed blade |
| 2. The lips as bodies | soft, massive, lossy pads over a large patch (the whole blade in the mouth on the bassoon), upper and lower differ | damping alone (bassoon, falsified); a lowered lipped resonance only on the reed alone (the crow) | medium: mass loading low-passes the reed's motion |
| 3. The corners' pressure | the round embouchure squeezes the reed's sides, reshaping the aperture | no (Grothe's lips press top and bottom) | medium-high: the same mechanism as 1 |
| 4. The slit's air | viscous below ~0.3 mm (Grothe 2014 p. 72-81), and the slit's air mass resists rapid change | viscous slit on the oboe (reaches the point, loses the register); the inertia never | medium: a low-pass on the flow's pulse where the brightness is made |
| 5. The player as a controller | feels the reed, hears the note, corrects in tens of ms ("support") | the waver moved borderline notes' regimes (pp 15 -> 17 of 20) | medium: a marginal state held by feedback, as a balanced stick |
| 6. Two blades, more modes, the cane | two unequal blades, bending / torsion; cane orthotropic and heterogeneous | no | low-medium for the pp; maybe the crow's fast flicker and reed-to-reed variety |
| (falsified) | the airway, the bore's upper peaks, the lag | oboe | - |

The cane (the user, 2026-12-07: "a reed is also non homogenous and probably has grain"): Arundo donax is
strongly orthotropic, its stiffness along the fibres several times (order 10x) that across, and its vascular
bundles denser toward the bark, which the scrape removes at the tip (`provisional: model knowledge`; find a
source: e.g. Spatz et al. 1997 on Arundo donax, Obataya & Norimoto 1999 on cane's damping, already cited in
OBOE_REED_RESPONSE_PLAN.md R2). The soft cross-fibre bending is what lets the blade's edges flex and meet first
(row 1): first-order for the lab. The heterogeneity is second-order: a seeded variation later.

## Step 1: two cheap checks on the bassoon (1-2 h), then a side probe

Both behind switches that default to today's, judged on the usual set: whole notes (44 / 60), the low notes'
pitch, pp's closed share and level re ff, > 1 / 2 kHz against TinySOL pp / mf / ff, Fig. 5.17.

- **(a) The viscous slit and a nearly-shut operating point** (BASSOON_PLAN.md decision 14 (b)). The oboe's law
  (`oboe_reed_edge.py` hook `vs`: the slit's Poiseuille drop 12 mu l w^2 q / S^3 in series with Bernoulli,
  l 0.5-4 mm, `provisional: model knowledge`) as an option in `bassoon_reed.simulate`; with it, pM per note so
  the static opening at the note's breath is 0.2-0.45 S0. Question: does the bassoon hold its register there,
  where the oboe's E4-A5 didn't? It decides whether the bassoon's problem is "can't reach the state" or
  "can't hold it".
- **(b) The lipped resonance lowered on the instrument** (Gazengel 2007's added-mass effect): 1.1 / 1.4 kHz
  against Grothe's ~1.8, Q kept, all 60 notes (`bassoon_lip_probe.py` takes reed kwargs). The crow placed a
  human lipped reed's resonance there (reports/woodwind/bassoon/crow/README.md); never tried on the tube.
- **Side probe, the controller (row 5):** the oboe's listening player (`feedback.Player`) at the oboe's
  nearly-shut point (OBOE_REED_RESPONSE_PLAN.md `--mean 0.15`), E4-A5: does a player's correction hold the
  register the open loop loses? Bring numbers before anything goes further.

## Step 2: the reed lab (a few sessions; design first)

**The design is written (2026-12-07): docs/fable/REED_LAB_DESIGN.md.** Its cheap checks found a lumped lever
(a reed stiffer for fast motion than for slow, its static law kept: 20 / 20 whole notes at pp on TinySOL's
level and darkness; unheard, unsourced, the upper notes flat), so the lab starts as a static and
frequency-domain shell that says whether real lips give it, not as a time-domain plate. The milestones and
the user's open decisions are there; what follows is the plan as first chosen.

A slower, richer double reed to find the lever from first principles, then distil it into today's fast reed
(both instruments). First a `docs/fable/` handoff with a paste-ready prompt (the project's way for hard
problems) to design it from the literature: distributed reeds (Avanzini & van Walstijn 2004, the clarinet
reed-lip-lay system in 1-D; Chatziioannou & van Walstijn 2012, 2-D finite differences), double-reed flow
(Vergez et al. 2003; Almeida et al. 2007), Grothe 2014's thesis (the bassoon reed, his lips and flows).

The model, to be settled in the design:
- each blade an orthotropic plate (or a strip of beams across the width) with a scrape profile: thin tip,
  heart, back; clamped at the wires;
- the lips as distributed viscoelastic pads: position along the blade, extent, force, and the corners' pressure
  from the sides; upper and lower apart;
- contact between the blades across the width (progressive closure), the aperture's area from the gap field;
- the slit's flow: Bernoulli plus the viscous drop, and the slit air's inertia;
- coupled to today's bassoon tube (`bassoon_reed.simulate`'s tube, the reed replaced), offline; Rust or the GPU
  (RTX 3080) if the explicit plate needs it; a Python reference kept (the Hard rules).

Validation before the tube, all data in hand:
- Grothe 2014 Tables 4.1-4.2: the opening's flow parameters (qA, pM) against lip force at five lip positions
  (`bassoon_reed.QA_COEF`, `PM_COEF`); his Fig. 4.13 static curve (gamma 1.47);
- Grothe 2012 Fig. 4: the lipped reed's resonance and Q against the slit height (`FIG4_*`);
- Ishibashi & Idogawa 1985's opening waveforms (`digitize_ishibashi_1985.py`);
- the oboe's measured response (OBOE_REED_RESPONSE_PLAN.md R0: ~0.05 mm^2/kPa flat to 1.7 kHz, 15-35 deg lag).

Then on the tube: does it hold a never-shut pp (0.1-0.6 S0, the hand of God) in register at Bn1's pp breath,
with a level 12-20 dB under ff and TinySOL's > 1 / 2 kHz? If yes: read off the effective law it makes (the area
law near closure, an opening-dependent stiffness / mass / loss, a flow law) and fold it into the fast reed
behind a switch; then the oboe.

## Materials

- `cache/woodwind/sources/bassoon/images/Bassoon-reeds2.jpg` (the user, 2026-12-07; git-ignored cache; a web
  image, 250 px wide, its ruler ~57 px/cm, ~0.2 mm/px): a finished bassoon reed's side and face views. Read by
  eye (Claude, provisional; digitize properly): tip ~14 mm wide, blade ~28-30 mm from the tip to the first
  wire, narrowing to ~5-6 mm there; the side view gives the closed reed's thickness envelope.
- `cache/woodwind/sources/bassoon/images/reed diagram.jpg` (the user, 2026-12-07; its origin to be tagged): the
  reed's zones named (tip ~1 mm, corners / arrowhead, crescent, heart, channels, spine, rails, three wires, tube).
- **Ewell & Williams 2002**, "Measurements of North American Bassoon Reeds", The Double Reed 23(3), 97-104
  (`cache/woodwind/sources/bassoon/NorthAmericanBssnReedsDR25_3.pdf`, the user, 2026-12-07), digitized by
  `scripts/woodwind/digitize_ewell_2002.py` -> `data/datasheets/ewell_2002_{reeds,tables}.csv`: eight finished
  cane reeds by named makers, **both blades' thickness at 15 stations x 5 points across the width** (1-26 mm from
  the tip; units inferred as 0.01 mm), the opening's height along the blade, the tube's bore by drill bits, the
  tip / collar widths and wires, each reed's crow and a player's timbre ratings. Read (Claude, 2026-12-07):
  centre 0.23 mm at 1 mm from the tip, 0.53-0.59 at the heart (6-8 mm), ~0.7 from 10 mm; **the edges 0.43-0.68
  of the centre over the first 4 mm (bending stiffness ~ t^3: 0.08-0.31, the corners 3-12x softer)**, equal to it
  from ~22 mm; spine / channels 0.92-1.13 at 14-20 mm (little contrast); the two blades within +-8 %; tip width
  14.5-16.8 mm, blade 24.9-28.5 mm; the opening 1.5-2.5 mm at 1 mm from the tip. The two darkest-rated reeds
  (#35, #45) have the thinnest corners re the centre and the most open tips; the brightest, "the same timbre
  ... even pianissimo" (#31), the thickest corners and the most closed tip (n = 8, one player: suggestive).
  Still to fetch: the method article (Ewell & Goranson, The Double Reed 23/4, 2000: the units, the aperture's
  definition, the drill bits' depth) and the reeds' crow recordings (IDRS reed pages), a per-reed validation set
  for the lab (geometry -> crow).
- Still wanted (ask the user): the tip's aperture head-on (the lens's shape).
- Grothe's reed (Selmer 270M; `bassoon_reed.py` docstrings): S0, pM, the width `GROTHE_W_M`.

## Kept in the back pocket: the player's waver

`bassoon_reed.simulate(..., reed_track=)` (the reed under a moving lip; None, the default, unchanged) and
`bassoon_crow.py human` / `bassoon_pp_regime.py human`: `feedback.fluctuation`'s muscles (breath, lip force,
cushion) at 3 x wander, 10 x tremor, 10 x breath turbulence. The user: "much more natural, although it's pretty
out of control at the moment ... probably integrate it down the line, and perhaps put it in the oboe as well".
On the bassoon it doesn't change the pp (closed, level, brightness) but moves borderline notes' regimes.

## Rules (the user's, standing)

Don't edit air.py, double_reed.py or oboe.py (the oboe's caches re-fit); bring any change there first. Targeted
tests only (tests/woodwind/test_bassoon*.py, test_bore_impedance.py). Every value sourced or tagged
provisional. Patch scripts with the Write tool, never Bash heredocs; LF + utf-8. Ruff only on named files. Commit
only when the user says (or when context runs low: commit, then a paste-ready handoff). Report progress and
flag diminishing returns. Physics options that change behaviour come to the user with numbers first, behind a
switch defaulting to today's.

## Paste-ready prompt for a fresh session

```
Continue the bassoon on branch `bassoon`. Read CLAUDE.md, then docs/woodwind/REED_LAB_HANDOFF.md (the plan I
chose), docs/woodwind/BASSOON_PLAN.md's Status (the last entries, 2026-12-07) and
reports/woodwind/bassoon/pp_regime/README.md. Background for the oboe's side:
docs/woodwind/OBOE_REED_RESPONSE_PLAN.md ("Overnight", "What is left").

The goal: our double reeds slam shut at every dynamic, where a real reed lives nearly shut without touching;
that is why our pp is too loud and everything too bright, on the bassoon and the oboe. Find the lever.

Work the handoff in order and report numbers after each step:
1. Step 1 (a): the viscous slit plus a nearly-shut operating point on the bassoon, behind a switch.
2. Step 1 (b): the lipped resonance lowered to 1.1 / 1.4 kHz on the instrument, all 60 notes.
3. The side probe: the oboe's listening player at its nearly-shut point (E4-A5); numbers only.
4. Then write the docs/fable handoff that designs the reed lab (Step 2) and bring it to me before building.

Rules: don't edit air.py, double_reed.py or oboe.py (the oboe's caches re-fit); bring any change there to me
first. Targeted tests only (tests/woodwind/test_bassoon*.py, test_bore_impedance.py). Every value sourced or
tagged provisional. Write patch scripts with the Write tool, never Bash heredocs, LF + utf-8. Run ruff only on
named files. Commit only when I say, or when context runs low (then commit and give me a paste-ready handoff
prompt). Report progress and flag diminishing returns. Physics options that change behaviour come to me with
numbers first, behind a switch defaulting to today's. Estimate a run's time from measured rates before
starting it; render only on an idle machine.
```
