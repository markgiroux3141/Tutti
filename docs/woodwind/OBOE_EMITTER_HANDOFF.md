# Oboe: the reed alone, aimed at the emitter (handoff, 2026-12-04)

## Done (2026-12-04, the next session): the plan below was run

`reports/woodwind/oboe_edge/README.md`. No reed mechanism gives A#3 the edge while it plays: the vertical edge
is the static flow law's fold against the staple's load (zeta_eff 3.2 on A#3, ~1 on E4), held by the loop.
The pinched, damped regime has the players' edge (E4 at Iowa's top for -4.4 LUFS; A#3 only 12 dB down), and on
A#3's cone a slow edge is accepted only inside the harmonicity window. Options there (C4-E4: the lipped opening;
A#3: the tube's harmonicity first; the squeeze film for the smooth minimum only): the user's call.

## Where this stands (before that session)

`scripts/woodwind/oboe_emitter.py` -> `reports/woodwind/oboe_emitter/` (**README.md there: every table and
the listening guide**). Probes only: no engine, instrument or config change.

1. **The bright start is avoidable.** Real players (Iowa mf) are brighter only in the first ~50 ms. Fable's
   settled embouchure (`SETTLED` in `scripts/woodwind/oboe_darkness.py`), moved over 50 ms starting when the
   tongue lets go, lands all 8 notes dark on 3 seeds, with no describer faults. A 20 ms move is too abrupt.
   Listening files: `listen_early/`. The user hasn't judged them yet.
2. **The emitter.** The body is linear, so a player's harmonics divided by our body's transfer function H give
   the reed flow our body would need to sound like that player. Check: the model's own flow through H gives
   its sound within 0.1-1.3 dB up to 9 kHz. Model, Iowa and Philharmonia flows have the same two-step shape,
   with two differences:
   - **The closing edge.** A fitted glottal-like pulse falls over 0.05-0.13 ms in the model and 0.17-0.39 ms
     in the players at mf, shorter at ff (the mf-to-ff signature).
   - **What happens while shut.** The model sits on a flat hard-contact plateau. The players reach a smooth
     minimum and bounce.
3. **The user's ear (2026-12-04).** `listen/As3_6_body_model_pulse_iowa_fall.wav` (the model's pulse with
   Iowa's fall and edge, through our body) "sounds much better, not kazoo like at all any more". **The target
   is the closing edge.** Through the body, swapping in Iowa's edge alone takes the top 4-16 kHz share from
   -21 to -37 dB on A#3, and to within ~2 dB of Iowa on C4, D4 and E4. G4 doesn't fit the pulse (open).

## Why earlier fixes barely darkened

Smoothing the reed's area law in pressure (softening the static opening) is crossed in microseconds: at
closure the loop sharpens itself. The flow steps, the pressure steps through Z_in, and the step closes the
reed hard. What must be slow is the closure in time. Read `docs/woodwind/OBOE_CONTACT_SWEEP_HANDOFF.md`
and `OBOE_REED_PHYSICS_HANDOFF.md` first: earlier sessions swept contact and reed variants. Don't repeat them
blind; check them against the new target (the fall time and the shut minimum) instead of the old one (the top
share).

## The plan (the user's)

1. **Constraints relaxed: any reed that plays and closes like the target.** Run in the live loop on A#3 (then
   C4, D4, E4), through the Python reference `double_reed.simulate` (or `tutti/woodwind/depth/double.py`'s
   hooks), never by editing defaults. Candidates:
   - (a) a soft progressive contact: the blades meet from the corners in, so the contact stiffness grows with
     closure, with no wall and no plateau;
   - (b) a reed that can't follow a pressure step: more mass, lower reed_hz, or damping that rises near
     closure;
   - (c) a non-physical flow-side low-pass inside the loop, as a pure "does the loop accept a slow edge" test;
   - (d) a smoother pressure step from the tube (Fable's lead: the body's 1.5-2.6 kHz peaks are 5-9 dB over
     a measured YOB-441).
   Score each run with `oboe_emitter.py`'s tools: `coherent` + `align` on the reed flow, `fit_pulse` for the
   fall time and edge, and the radiated top, all against Iowa's flow (`emitter.json`, `pulses.json`). Also
   check that it keeps playing (describer: "note" / "onset" only; tuning; mf level) on 3 seeds. Whole notes,
   not attacks.
2. **Positive signal = a live note whose flow falls over ~0.2-0.4 ms with a smooth minimum, and whose
   radiated top lands near Iowa's.** Then write -20 LUFS listening files beside Iowa / Philharmonia for the
   user's ear.
3. **Then bring back the constraints:** a mechanism with oboe-reed physics and sourced values (tag every value:
   paper, `web:`, `design:`, or `provisional: model knowledge (...)`). Options with numbers go to the user
   before anything invalidates the oboe's caches (editing `double_reed.py`, `oboe.py` and `oboe_design.py`
   re-fits).

## Notes

- **Engine.** If `.venv`'s `tutti_engines.pyd` is locked by another session, build into a scratch venv
  (`UV_PROJECT_ENVIRONMENT=<scratch>/venv uv sync`) instead of killing it. `OPENBLAS_NUM_THREADS=1` when
  another job runs.
- **A known test failure.**
  `tests/woodwind/test_fable_reeds.py::test_the_main_oboes_low_notes_start_on_a_high_mode` fails here exactly
  as it does in VST Experiments: a known failure, not this work's.
- **Listening files.** The WAVs aren't in git. `oboe_emitter.py pulses` and `early-listen` rewrite them
  (~1 min each).

## Paste-ready prompt

```
Oboe low notes (the kazoo). Read docs/woodwind/OBOE_EMITTER_HANDOFF.md, then
reports/woodwind/oboe_emitter/README.md, then skim docs/woodwind/OBOE_CONTACT_SWEEP_HANDOFF.md
and OBOE_REED_PHYSICS_HANDOFF.md (earlier contact and reed sweeps; don't repeat them blind).

Last session inverted our oboe body against Iowa and Philharmonia: the real reed's flow closes
over ~0.2-0.4 ms at mf with a smooth minimum, where ours closes in 0.05-0.13 ms onto a hard plateau.
Swapping in only the real closing edge removed the kazoo by ear
(listen/As3_6_body_model_pulse_iowa_fall.wav).

Next: the reed alone, constraints relaxed. Find any reed mechanism that plays in the live loop
on A#3 (then C4, D4, E4) and gives that closing edge: a soft progressive contact, a reed that can't
follow the pressure step, a non-physical flow low-pass as a test, or a smoother tube. Score it
with oboe_emitter.py's coherent / align / fit_pulse against emitter.json and pulses.json, and
check that it keeps playing (describer, tuning, 3 seeds). Work only through the Python reference or
hooks; no default changes. If something works, write -20 LUFS listening files beside Iowa for my
ear, then propose a physical, sourced version with numbers before touching anything that
invalidates the oboe's caches.
```
