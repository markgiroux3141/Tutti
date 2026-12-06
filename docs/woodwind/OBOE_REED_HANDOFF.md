# Handoff: the oboe's buzz is the reed (2026-12-05, for a fresh session on `main`)

## Where things stand

The main oboe is "not a bad oboe", but beside Iowa and Philharmonia it is far buzzier: the real one "sounds like it
has the top completely rolled off". The last session (OBOE_TOP_HANDOFF.md, steps E and 1) settled where the buzz
comes from:

- **It moves with the dynamic, so it is the source.** One EQ curve per dynamic turns our notes into the players' as
  well as one curve turns Iowa into Philharmonia (a 6.7 dB residual against 7.0). That EQ changes by +10 dB at
  4-8 kHz between mf and ff; between the two real references it changes by about 3. The tube is linear and can't
  do that. From F#4 up our mf is the players' ff. ([reports/woodwind/oboe/eq/README.md](../../reports/woodwind/oboe/eq/README.md))
- **The tube is right where it was in doubt.** On Bb3, every hole shut, our tube is within 3 dB of five measured
  Howarth S10 oboes (Mamou-Mani et al. 2012, BIAS, absolute units) on all ten peaks to 2.4 kHz. Iowa's oboe is a
  Howarth too. The engine reproduces its own frequency domain within 0.1-0.6 dB. More wall loss takes only about
  3 dB off the low ff top and detunes everything.
  ([reports/woodwind/oboe/low_body/README.md](../../reports/woodwind/oboe/low_body/README.md))
- **The reed slams where the players' closes softly.** Inverting the body against the players gives a flow that
  closes over 0.2-0.4 ms. Ours closes in 0.05-0.13 ms onto a hard plateau. Swapping in only the real closing edge
  removed the kazoo by ear (`scripts/woodwind/oboe_emitter.py`, `reports/woodwind/oboe_emitter/`).
- **No physical mechanism has made that edge yet.** The snap is the static flow law's fold against the staple
  (zeta_eff > 1). These were all tried and none moves the flow:
  - reed mass, damping, contact and squeeze film (`reports/woodwind/oboe_edge/README.md`);
  - the measured leak (`reports/woodwind/oboe_leak/README.md`);
  - a resolved reed and mouth (the reed-deep spike, `reports/woodwind/reed_deep/`).

  A pinched, damped embouchure has the edge but little margin. The settled embouchure (`Oboe.settle`, off) holds
  on only 9 notes and none of B3-D#4 (`reports/woodwind/oboe/settle/README.md`).

**The user's decision (2026-12-05): leave the tube, work on the reed.**

## The plan, in order

All work is on `main`; every oboe branch is merged. Commit only when the user says.

### R0. Get your bearings (minutes)

1. `uv run python scripts/woodwind/oboe_reed_edge.py check`: the hooked reference must equal `double_reed.simulate`
   to the last bit with every hook off.
2. Read the hook list at the top of `scripts/woodwind/oboe_reed_edge.py`. It holds `double_reed.simulate`'s source
   with hooks in its reed lines, a `@t0-t1` ramp so a hook comes in after the note speaks, and `screen` and
   `listen` commands.
3. Measured rates on this machine:
   - the Python reference: about 8.5 s per 2.1 s held note on one core;
   - the Rust engine: about 0.5 s;
   - `oboe_reed_edge.run` always uses the Python reference. The control-only factors (`dm:`, `fr:`, `pm:`,
     `ks:`, `br:`, `sm:`, ramped geometrically on the controls) would also run through `od.simulate` in Rust, if
     speed matters.

### R1. The user's experiment: a shallower reed, to hear it (do this first)

**Status (2026-12-05): heard and not usable.** The user: "it sounds a little darker with the f limit, but most of the
notes squeaked and warbled". R2-R3 were superseded the same day by the hand-of-God probe
([reports/woodwind/oboe/god/README.md](../../reports/woodwind/oboe/god/README.md)). The next step is
[OBOE_CLOSING_HANDOFF.md](OBOE_CLOSING_HANDOFF.md).
[reports/woodwind/oboe/shallow/README.md](../../reports/woodwind/oboe/shallow/README.md), with the listening set in
`listen/` and the driver `scripts/woodwind/oboe_shallow.py`.
- The depth limiter (`xl:`) is the only probe that gives the players' closing edge in tune. E4 goes -18.6 → -32.4 dB
  and A#3 -22.2 → -29.2, with a fall of 0.19-0.26 ms. Its window is narrow and per note: depth 1, 1 with knee 4,
  or 1.5. Below that every low note breaks.
- Damping mostly lowers the pitch.
- The scale stops the notes at 0.7 unless the breath rises.

This isn't real physics. It is a way to hear what the low notes sound like when the reed vibrates less deeply. If
one of these sounds like the players, its numbers become the target for R2 and R3. Three ways, from the most
physical to the least:

- **(a) More damping on the reed** (`dm:x`, the existing hook). The real knob, the lips' damping.
  - x2, x4, x8 of each note's cell, ramped in after the note speaks (`@0.2-0.45`; a damped attack may not
    speak).
  - Earlier work found damping alone doesn't set the top (darkness experiment 7), so expect a small change
    until the reed stops beating. Find where it stops beating.
- **(b) A depth limiter on what the air sees** (a new hook, `xl:depth[,knee]`).
  - The reed moves as it likes, but the flow line sees a softly limited opening:
    `se_flow = S0_tip - L tanh((S0_tip - s) / L)` for s < S0_tip, with L = depth x S0_tip.
  - The opening never falls below about (1 - depth) of rest, and the closing is rounded rather than slammed.
  - Steps: depth 1.0 (nearly today's), 0.8, 0.6, 0.4, 0.25.
  - Keep the reed's force and contact lines untouched, as the leak hook did (`lk:`). Never touch
    `out["reed"]`. Add a second output for the limited area if needed.
- **(c) The reed's motion scaled down for the air** (a new hook, `xs:alpha`).
  - The flow line sees `S0_tip + alpha (s - S0_tip)`: every swing shrunk, opening and closing alike.
  - alpha 1.0, 0.8, 0.6, 0.4.
  - It lowers the loop's gain, so at some alpha the note stops. Raise the breath (`br:`) until it plays again,
    and report where it stops.

Run all three, both off and on:
- **Notes:** A#3, B3, C4, D4, E4, F4 at mf (the kazoo's notes), G4 and C5 as controls, then ff for whichever
  variants sound best.
- **Held notes:** 2 s at mf (`oboe_reed_edge.py screen` / `listen`, three seeds for the screen).

For each run measure, with the existing tools:
- the share of each cycle the reed is shut, and the slit's minimum per cycle;
- the flow's closing time, scored against the players' inverted flow (`oboe_emitter`'s tools, `pulses.json`);
- the 4-16 kHz top against Iowa's and Philharmonia's mf (`oboe_settle.top_of_recording`);
- pitch, level and steadiness (`oboe_settle.body_fast`), and the describer's words.

Listening files:
- -20 LUFS, dry (`clarinet_depth.write_wav`), each note beside today's main oboe, Iowa and Philharmonia
  (`oboe_blade.write_references`).
- Per method, the two or three depths that differ most, not every step.
- Add a short low phrase per method: the low half of `oboe_settle.LISTEN_SLURRED` and of `LISTEN_SCALE`. Build
  the controls with `od.perform`, then run `edge_simulate(bore, ctl, reed, hooks)`.

Screen with the describer before the user listens. Write `reports/woodwind/oboe/shallow/README.md`, then
**stop for the user's ear.** Estimate: 9 notes x about 14 variants x 3 seeds is about 380 Python runs, about
55 min on 12 workers. Do the screen with one seed first (about 20 min).

### R2. A reed law fitted to the players' flow (the physical version)

Replicate, then relax:

1. **The target.** The inverted players' flow, `reports/woodwind/oboe_emitter/pulses.json`, per note at mf and
   ff where it exists: the closing time, the shape of the minimum, the share of the cycle shut. If R1 found a
   depth the ear likes, its minimum opening and closing time are a second target.
2. **The law.** In the hooked reference, give the reed an empirical closing law with free parameters. Either:
   - a soft knee in the displacement-to-area map near closure; or
   - a fitted flow characteristic U(dp) that closes smoothly.
3. **Fit** per note so that the simulated flow matches the inversion.
4. **Relax** to one parameter set, or one smooth in pitch.
5. Tag it `design: fitted to the inversion (oboe_emitter)`.

Known risk: earlier flow-side hooks moved the pitch (a 0.1 ms low-pass on the area: -54 c) or stopped notes. Check
the pitch first.

### R3. A player who keeps the reed from slamming

The settle is a fixed move. A closed loop may hold a regime that no fixed state holds.
- Build on `tutti/woodwind/feedback.py` (`LipListener`, a player function for `double_reed.simulate(...,
  player=)`, called every 5 ms; the Python reference only).
- Hear a closing proxy: the shut share per cycle, or the slit's closing time from the opening trace.
- Steer within limits and lip rates: p_M, the lips' damping, the area stiffness, and the breath. Back off when
  the amplitude drops toward the threshold.
- R1 says which of these knobs moves the sound the right way.
- Try it first on B3, C4, D4 and D#4 (no robust static state) and A#3.
- No source says oboists do this mid-note: tag it provisional.

### Judging R2 and R3 (whole notes, not attacks)

- pitch;
- the slur gate (`oboe_settle.py phrases`, main 15 of 426);
- the bench (main 70 of 688);
- mp breath -5 %;
- Iowa / Philharmonia tops at mf **and** ff (ff must not go darker than the players' ff);
- the describer, then the user's ear.

Adopting a law changes `double_reed.py` and the Rust reed engine. It keeps the Python reference and an agreement
test. That is the user's call, with options and numbers. Edits to `double_reed.py` / `oboe.py` / `air.py` re-fit
the tunings (minutes to ~40 min), so batch them.

## Stop points

- After R1: the shallow reed's listening set and numbers. The user listens.
- After R2 or R3, whichever R1 points at first: behind a switch, for the ear, with options and numbers before
  anything becomes a default.

## What else is in the tree for this

- `scripts/woodwind/oboe_eq.py` with `reports/woodwind/oboe/eq/listen/`: the EQ to the players. It hears how far
  a filter gets; it is not part of the instrument.
- `scripts/woodwind/oboe_low_body.py`: the tube against its frequency domain and three measured oboes.
  Datasheets: `plitnik_strong_1979_measured.csv`, `mamou_mani_2012_fig10_peaks.csv`.
- `scripts/woodwind/oboe_settle.py`, `Oboe.settle` (off): the settled embouchure.
- `tutti/woodwind/depth/flow2d.py`, `scripts/woodwind/reed_deep_*.py`: the reed-deep spike's resolved flow.
- `scripts/woodwind/oboe_emitter.py`: the body's inversion, the players' flow (`pulses.json`).
- `docs/fable/OBOE_DARKNESS_FINDINGS.md`: hypothesis 4 (a softer closing in the real reed) is this plan's.
- Not pursued, possible later: the open holes' external interaction in 1D (Lefebvre, Scavone & Kergomard 2013), for
  the open fingerings' upper peaks.

## Rules (the user's)

- Every value is sourced or tagged (`design: ...`, `provisional: model knowledge (...)`, `web: <url>`).
- Listening files: -20 LUFS, dry, beside Iowa and Philharmonia. Screen with the describer first.
- Invented phrases that isolate the symptom; repertoire (K. 314) tests the whole.
- Targeted tests only (`test_oboe_design.py`, `test_oboe.py`, `test_woodwind_dynamics.py`,
  `test_woodwind_audit.py`, `test_reed_deep.py`).
- Patch scripts with the Write tool, `encoding="utf-8"`, `newline="\n"`.
- Estimate a run's time from measured rates before calling it quick. `OPENBLAS_NUM_THREADS=1` when the cores are
  busy.
- At the end, fold the results into `docs/woodwind/OBOE_DEPTH_PLAN.md`, `docs/woodwind/WOODWIND_PLAN.md` and
  `CLAUDE.md`.

## Paste-ready prompt

```text
Read docs/woodwind/OBOE_REED_HANDOFF.md and do its plan on main. First R0, then R1: my experiment of a shallower
reed on the low notes, through more damping, a depth limiter on what the air sees and a scaled motion, each a
hook in scripts/woodwind/oboe_reed_edge.py with everything off bit for bit. Measure them against the players,
screen with the describer, and make a loudness-matched listening set beside today's oboe, Iowa and Philharmonia,
then stop for my ear. After that, R2 (a reed law fitted to the players' inverted flow) and R3 (a player who keeps
the reed from slamming), each behind a switch. Every value sourced or tagged; commit only when I say.
```
