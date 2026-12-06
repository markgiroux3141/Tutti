# Handoff: make the real reed's closing with real physics (2026-12-05, for a fresh session on `main`)

**Done 2026-12-05 (C0-C5); not adopted by ear; next: [OBOE_BEHAVIOUR_HANDOFF.md](OBOE_BEHAVIOUR_HANDOFF.md).** [reports/woodwind/oboe/closing/README.md](../../reports/woodwind/oboe/closing/README.md).

## Where things stand

The low notes' kazoo has been chased through the tube, the radiation, the reed's mass, damping, contact, leak,
squeeze film, a resolved flow, lips on a beam and a shallow reed. None of it reached the players. On 2026-12-05
the user asked to break physics, get the real tone by any means and then work backwards. That worked, and it
found the level where our oboe fails:
[reports/woodwind/oboe/god/README.md](../../reports/woodwind/oboe/god/README.md)
(`scripts/woodwind/oboe_god.py`).

- **The tube, the radiation and the Bernoulli flow law are right.**
  - L1: Iowa's flow, inverted through our body and forced into our time-domain oboe (no reed), gives Iowa's
    4-16 kHz top within 1 dB on A#3, B3, C4, D4, E4 and F4.
  - L3 ("the hand of God"): our oboe running closed loop with Iowa's *opening*, clocked by its own bore's
    pressure, with the flow law live. It sounds like Iowa on all six notes, in tune and steady:

    | | A#3 | B3 | C4 | D4 | E4 | F4 |
    |---|---|---|---|---|---|---|
    | Iowa mf | -45.8 | -42.5 | -37.7 | -32.7 | -39.3 | -41.3 |
    | today | -22.2 | -24.5 | -20.3 | -26.8 | -18.6 | -13.9 |
    | L3 | -49.1 | -32.5 | -37.9 | -34.0 | -37.8 | -34.4 |

- **What fails is the reed's motion: how it closes.**
  - Iowa's opening (L2: what our flow law needs to pass Iowa's flow) lives nearly closed: on average 0.1-0.25
    of the reed's rest opening S0. It is shut 3-11 % of the cycle and closes and reopens gently. The pressure
    across it swings 7-15 kPa.
  - Ours sits at 0.46-0.72 S0, slams shut for 10-15 % of the cycle with an 18-32 kPa spike, then rebounds and
    rings at its own resonance.
  - Shape matters more than size. Today's shape shrunk to Iowa's size gains 0-9 dB; Iowa's shape at today's size
    gains 9-16 dB; only both together reach Iowa.
- **The first pass back to physics failed, and that is informative.**
  - A linear reed fitted to Iowa's opening (`oboe_god.py fit`, which recovers today's reed within ~20 %) has its
    closing pressure p_M at 4-7 kPa instead of 13. So the player blows at 60-95 % of p_M, against ~30 % today.
    It is quasi-static: overdamped, or resonant at 4-10 kHz.
  - Put back into the real engine (`physical`), it still slams (18-38 % shut) and sounds like today.
  - A breath governor holding Iowa's pressure swing (`governed`) doesn't help either. Today's reed has no stable
    small swing; the fitted one holds the size but still slams.
  - **The missing physics: near closure our reed is pulled shut, and nothing in it pushes back harder as the gap
    narrows. The real reed closes gently at any amplitude.**
  - This agrees with the reed-alone study (reports/woodwind/oboe_lips/README.md, "the short of it"): the top is
    made where the pressure across the reed sweeps through p_M. Real mf grazes closure; ours beats at 1.4-2.4 p_M.
    "A dark sound needs both a smooth pressure and a reed that barely closes, self-consistently." L3 shows that
    self-consistent state exists in our loop.

**The user's decision (2026-12-05): option A. Push for real physics that makes what the hand of God showed.**

## The user's questions (answer them in the work, with sources)

1. **Is our reed different from a real one?** Yes, and that's the lead.
   - Ours (`double_reed.py`) has no geometry. It is one number, the slit's area S. S is a mass-spring in area,
     driven by the pressure difference at the jet's constriction. The flow is an ideal sharp-edged Bernoulli
     orifice at every opening, smoothed near zero by S^2 / (S + 0.1 S0).
   - A real reed (Vergez et al. 2003; Almeida et al. 2007; `cache/woodwind/sources/oboe/`):
     - two curved, scraped cane blades, with an elliptical / lens-shaped slit about 7 mm wide;
     - a scrape that sets the stiffness along the blade (provisional in `oboe_blade.SCRAPE_MM`: tip ~0.1 mm,
       heart ~0.35, back ~0.5);
     - blades that meet progressively (Almeida 2007: "very hard to completely close the reed");
     - lips on the blades;
     - a flow through a gap of tens of µm at a tip ~0.1 mm thick, where the jet may not separate cleanly.
2. **Does our tip pinch to an infinitely thin edge?** In effect, yes.
   - There is no tip, so the air sees a knife-edged orifice down to zero opening. Every bit of flow becomes a free
     jet whose suction keeps pulling the blades shut: the flow law's fold.
   - A rounded tip of finite thickness, with a gap comparable to it, is a short channel. Viscous losses and the
     jet's separation point could soften both the flow and the closing force near closure.
3. **Players carve reeds for a sound.**
   - The scrape (tip thickness, heart, length) sets how stiffness grows along the blade, and so how the reed
     closes. The model has one stiffness.
   - A carved reed's closing law is a legitimate, physical design parameter: the replica (Almeida's reed) first,
     then a relaxed "scrape" fitted inside measured ranges.
4. **The bright start in the god files was mine, not physics.**
   - L3's puppet ramps in over 0.2-0.45 s so the note starts on today's reed. That is the bright half second.
   - Real players are a little brighter only in the first ~50 ms (`reports/woodwind/oboe_emitter/README.md` §1).
   - The physical candidates must be dark from ~50 ms. Re-render L3 with the puppet in from 0-50 ms as the
     reference (step C0).

## The plan, in order

All work on `main`; commit only when the user says. Hooks in `scripts/woodwind/oboe_reed_edge.py` (every one off =
bit for bit: `oboe_reed_edge.py check`). Probe scripts beside `oboe_god.py`; results in `reports/woodwind/oboe/closing/`.

### C0. Bearings (minutes)

1. Read reports/woodwind/oboe/god/README.md, then reports/woodwind/oboe_lips/README.md ("the short of it", the
   contact sweep), reports/woodwind/oboe_edge/README.md and reports/woodwind/oboe/shallow/README.md. These are the
   dead ends; don't redo them.
2. Run `uv run python scripts/woodwind/oboe_reed_edge.py check`.
3. Give `Puppet` a ramp argument (`oboe_god.py run --ramp 0 0.05`). Re-render L3 on the six notes, so the reference
   is dark from ~50 ms like the players.

Measured rates:
- the hooked Python reference: ~9 s per 2.1 s note;
- `oboe_god.py run`: ~5 min for six notes on 6 workers;
- `fit`: 30 s;
- `physical` / `governed`: ~45 s for 24 / 18 runs on 12 workers.

### C1. The target, per note

- From L2 at the feasible gain (`god.json` `chosen_gain`), save per note:
  - one period of Iowa's required opening S(t), on the same phase as the pressure the reed feels, dpc(t);
  - the flow q(t).
- Plot S against dpc (the loop): it is the reed law a physical reed must produce. Read off:
  - the static slope (the stiffness) away from closure;
  - how it bends near closure (where a real reed's stiffness must rise, or its force fall);
  - any hysteresis (dynamics).
- Add G4 and C5 if Iowa's inversion is feasible there.
- Targets to score against:
  - the opening's mean, shut share and closing time;
  - the dpc swing;
  - the distance between the periods (normalized rms);
  - Iowa's top.

### C2. Ours against a real reed: an inventory with sources

Read Vergez et al. 2003 ("Toward a simple physical model of double-reed musical instruments"), Almeida et al. 2007
and the thesis "Physical study of double reed instruments for application to sound synthesis"
(`cache/woodwind/sources/oboe/`). Also the Arundo donax paper and Almeida 2002 Fig. 10 (`data/datasheets/`).

One table:
- the slit's shape and how its area follows the tip's deflection;
- the closing sequence (tip first? sides first?);
- where along the blades each pressure acts (the jet's constriction or the recovered channel pressure);
- the tip's thickness and rounding, and the gap at which the flow stops being a free jet;
- the scrape's stiffness profile;
- the lips' contact.

Mark each against what `double_reed.py` does. Every value sourced or tagged.

### C3. Mechanisms that resist closure: each a hook, scored closed loop against C1

Each hook is on the real self-oscillating reed (no God), held notes A#3-F4 at mf.

- **(a) Where the closing force acts.** The reed driven by a share between the constriction's drop (today:
  pm - p_c, which includes the jet's suction) and the recovered channel pressure (pm - p_r). If most of the
  blade sees the channel pressure, the suction that snaps it shut weakens. Cheap: one line.
- **(b) The slit's shape.** Two curved blades whose lens-shaped slit narrows in width as it closes: the area
  goes as h^n (n ~1.5-2) of the tip's deflection, with the geometry from C2. (R1's limiter was a non-physical
  cousin of this; this one moves the force and the flow together.)
- **(c) Progressive contact, the double reed's "roll".** The blades meet from the corners (or from the tip
  back), so the stiffness grows as the gap closes. Use the clarinet's lay roll (`clarinet.py`, Dalmont's
  form) as the model. The measured closure's sides (`double_reed.use_measured_closure`, Almeida Fig. 13) are
  one version, already in the engine: rescore it against C1 before building anew.
- **(d) A tip of finite thickness.** The flow through a gap comparable to the tip's thickness as a short channel:
  Poiseuille losses, and no free jet (so no suction) below a gap set by the rounding. Earlier: `vs:` at l 8 mm
  darkened A#3 but silenced D4 and E4 alone. Combine it with (a).
- **(e) The operating point.** Each of (a)-(d) also at the fit's lower p_M (gamma 0.6-0.9) through the
  embouchure's `p_m_pa`. The player blows near closing only if the reed resists closure.

Screen with one seed first, then three, with `describe.py` words. Kill anything that doesn't play the note in tune.

### C4. Replicate, then relax

- Fit the best mechanism's free parameters per note so the engine's own opening matches C1's (replicate).
- Then one set, or one smooth in pitch, inside the sourced ranges (relax).
- Tag fitted values `design: fitted to the hand-of-God target (oboe_god)`.

### C5. Judge, then stop for the ear

Judge whole notes, not attacks:
- pitch;
- the slur gate (`oboe_settle.py phrases`, main 15 of 426);
- the bench (main 70 of 688);
- mp breath -5 %;
- the tops at mf and ff against Iowa and Philharmonia (ff no darker than the players' ff);
- the describer.

Then the listening set (-20 LUFS, dry):
- per note, today, the candidate, L3 (ramped in 0-50 ms), Iowa and Philharmonia;
- a low phrase per candidate (`oboe_shallow.low_phrases`).

**Stop for the user's ear.** Adoption changes `double_reed.py` and the Rust reed engine, keeping the Python reference
and an agreement test. Edits there re-fit the oboe's tunings (minutes to ~40 min): batch them. It is the user's call,
with options and numbers.

## Rules (the user's)

- Every value is sourced or tagged (`design: ...`, `provisional: model knowledge (...)`, `web: <url>`).
- Check against reality before calling a mechanism done (Iowa, Philharmonia, the papers); whole notes, not attacks.
- Listening files at -20 LUFS, dry, beside Iowa and Philharmonia; screen with the describer first.
- Targeted tests only (`test_oboe_design.py`, `test_oboe.py`, `test_woodwind_dynamics.py`, `test_woodwind_audit.py`,
  `test_reed_deep.py`, `test_reed_rust.py`).
- Patch scripts with the Write tool, `encoding="utf-8"`, `newline="\n"`.
- Estimate run times from the measured rates above.
- Timebox side problems and report progress unprompted.
- At the end, fold the results into `docs/woodwind/OBOE_DEPTH_PLAN.md`, `docs/woodwind/WOODWIND_PLAN.md` and
  `CLAUDE.md`.

## Paste-ready prompt

```text
Read docs/woodwind/OBOE_CLOSING_HANDOFF.md and do its plan on main. Last session's hand-of-God probe showed our oboe
sounds like Iowa when the reed's opening has the player's shape: the tube and the flow law are right, and our reed
slams shut where the real one closes gently. I chose real physics. First C0 (re-render the god reference with the
puppet in from 0-50 ms, since real players are only bright for ~50 ms), then C1 (the target opening and the pressure
across it, per note) and C2 (how our lumped, tipless reed differs from a real carved one, with sources: slit shape,
how the blades meet, where the pressures act, the tip's thickness, the scrape). Then C3: mechanisms that make the
real self-oscillating reed resist closure, each a hook with everything off bit for bit, scored closed loop against
the target and Iowa; then C4, fit the best one and relax it inside sourced ranges. Judge whole notes, screen with the
describer, make a loudness-matched listening set beside today's oboe, the god reference, Iowa and Philharmonia, then
stop for my ear. Every value sourced or tagged; commit only when I say.
```
