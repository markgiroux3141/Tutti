# Handoff to Claude Fable 5.2: why is our cello still rougher than a real one?

Written 2026-12-07 by Claude Opus 5.5 at the user's request, for Claude Fable 5.2 working in the
worktree `D:\Claude Code Projects\Tutti-cello` (branch `cello`, Windows, Claude Code). This is an
**outside opinion**, not a build. Six sessions have each fixed something measurable. The user
still hears the cello as clearly less smooth than the Iowa recordings. A large run (a body search)
is planned and waits for the machine. Look at the whole effort with fresh eyes before that run:
is the search the right next step, and what has been missed?

Earlier Fable handoffs found their answers by **auditing a value against its source**, not by more
sweeps. For example, the flute's jet was driven twice as hard as its source measured
(`docs/fable/FLUTE_TONE_FABLE.md`). Look for that kind of answer first. Other legitimate answers:
the model can't reach the target for a stated reason, or a measure we trust doesn't measure what
the ear hears.

## The problem, in the user's words

The user listens to held notes and short phrases (Bach's Prelude BWV 1007, bars 1-4; a C major
scale; a legato phrase), each beside Iowa's same notes, all at -20 LUFS.

- Session 4: the cello is "scratchy and bright sounding in general and not nearly as smooth as a
  real cello".
- Session 5: the Bach is "still pretty scratchy and not as smooth as a real cello".
- Session 6: "even at rosin 000 it's still scratchier than iowa. what else could be causing it?"
  Then: "the sound really did sound like the player was placing the bow in the wrong place on the
  string (too far away from the bridge)". The bow-place A/B followed: "90 is definitely the worst,
  43 sounds pretty good. ... we're still pretty far away from the smoothness of iowa".

**The gap between our numbers and the ear.** On the current defaults, nine held mf notes measure
at Iowa's median for energy between the harmonics (0.063 % against Iowa's 0.081). The user still
hears them as far from Iowa. Part of the gap is known: the C string's notes stay noisy and
9-11 dB bright, and the share above 2 kHz is 6.1 dB rms off per note. That may not be all of it.
A measure that reads "done" while the ear says "far" is itself a finding worth making.

## What to read first

1. `CLAUDE.md`: the **Hard rules** and **Conventions**, then the Cello paragraph.
2. `docs/strings/CELLO_PLAN.md`, all of it. It is dense but complete. In particular:
   - "CE2 the body": every provisional value is there;
   - "CE4 the radiation": the body's radiation is *fitted* to Iowa, which can hide body errors;
   - "Smoothness", "The friction law", "The attacks", "The stopped notes' force, the rosin, the
     bow's place": the session-by-session diagnosis;
   - "The engine in Rust": speed, and the onset regression session 6 caused;
   - "Status".
3. `docs/strings/BOWED_STRINGS_PLAN.md` "The cello", and `docs/strings/VIOLIN_PLAN.md` VN4 (the
   bow's contact: ribbon, compliant hair, thermal friction). The cello runs the violin's engine and
   player.
4. Code: `tutti/strings/violin/engine.py` (its docstring has the physics), `cello.py` (every cello
   value, each with a source comment), `thermal.py` (the friction laws), `player.py` (the bowing),
   `body.py`.
5. The sources' notes:
   `D:\Claude Code Projects\Tutti Physics Based Instruments\cache\sources\bowed_strings\cello\README.md`
   (the main checkout; git-ignored, with the papers beside it).

## What is established (don't redo)

- **The strings are measured** (Mansour's thesis 2016, Table 2.1: tensions, masses, bending
  stiffness, loss). Tension and inharmonicity match within 0.3 % and 2 % (tested).
- **With every noise source off, the engine is periodic** (0.002 % between the harmonics). The
  roughness comes from the noise sources and the string's response to them: the rosin's grain,
  the bow's place, speed and force wander, and the arm's tremor.
- **Iowa's floor bounds the real cello's from above.** Its recordings carry room background, so a
  real cello's own floor is at or below Iowa's.
- **What session 6 found:** with the bow at a fixed *distance* from the bridge (Wofford 2018's
  cellist: 70 ± 9 mm), a stopped string's beta rises. That lowers Schelleng's maximum force, so the
  stopped notes sat at the top of the window. There they flattened 20-40 c and flipped with the
  wander. The force now follows the stop, and the stopped notes' pitch sd fell from 5.2 c to 2.2 c.
- **Ruled out, measured:** the contact model's variants (rigid hair, hair ×4, one contact point,
  no thermal law, the point bow), the finger stop's damping ×0.25-16 and stiffness ×0.25-4, the
  string loss's second match frequency, the bridge's Q, the torsion (its own trouble: CELLO_PLAN
  "The friction law"), and the wolf (the eliminator: 0 of 36 wolf notes out of Helmholtz).

## What is not measured (the candidates)

- **The body above 320 Hz.** No open cello admittance exists. Statistical modes from 320 Hz to
  12 kHz at Mansour's density (one per 30 Hz), Q 25 (Inácio 2008). Their mass is the violin's ×4.5
  (provisional, 0.36 kg). Their placement is one random draw (`BODY_UNIT`).
- **The bridge:** its top's mass is 16 g (provisional, scaled from the violin's 1.5 g); its
  rocking resonance is at 1.2 kHz (Zhang, Woodhouse & Stoppani 2016).
- **The radiation law is fitted** (`config/strings/cello/radiation.json`). The statistical modes'
  area is ×5.5 at a knee of 1.07 kHz, rising as f^1.55 below the knee. That fits Iowa's long-term
  spectrum to 5 dB rms. A fitted radiation can compensate for a wrong body. The top octave
  (> 11 kHz) is 15-20 dB under Iowa's.
- **Session 6's sweeps:** each of the body's unknowns moves the trouble from note to note. Draw 2
  puts the C string's notes on Iowa's but roughens G3. The bridge's mass ×2 and the statistical
  mass ×0.5 each help on average.

## The pile of fixes (look at this critically)

Each of these was justified on its own measure, and several were chosen by ear. Together they may
be patching the symptoms of one upstream error:

| value | what it does | basis |
|---|---|---|
| thermal law "g04" | W03's friction slope carried down to µ 0.1 | Galluzzo 2004's remedy for W03 overheating |
| `PP_SPEED_M_S` 0.09 | pp bow speed, half the violinists' | fitted to Iowa's pp → mf level step |
| `PP_FORCE` ×0.7, `LOUD_FORCE` ×0.65 | the force map at pp and f/ff | the thermal bow's window |
| `FORCE_Z_POWER` (1.25, 0.85) | the per-string force against the string's impedance | Schelleng's window on heavy strings |
| `STOP_FORCE_POWER` 1 | force × speaking length / open length | Schelleng's maximum ~ v / beta |
| `BOW_PLACE` 0.6 | the bow 43 mm from the bridge at mf (W18's mean 70) | the user's ear |
| rosin grain ×0.25 | of the violin's value, which was fitted to a violinist | the user's ear |
| `CROSS_SPEED` 0.5 | the bow slows at a slurred crossing | the crossings' time to Helmholtz |
| `A0_PEAK` 1/9 | A0's peak against the wolf's | so the open G speaks |
| wolf eliminator | 8.4 g on the G's afterlength | the wolf notes |

Session 6's rosin ×0.25 and bow at 43 mm smoothed held notes but slowed the onsets. A slurred
G → D crossing's median time to Helmholtz went from 0.088 s to 0.19 s; real cellists take 0.04 s
(CELLO_PLAN "The engine in Rust"). Real cellos are smooth *and* catch quickly. Our model trades one
for the other, which hints that something upstream is wrong.

## The planned run (it waits for the machine)

A body search: the random draw × the statistical modes' mass × the bridge's mass, about 30-40
candidates. Each candidate is retuned, its radiation refitted, and its 161 held notes scored
against Iowa (the floor between the harmonics, the share above 2 kHz per note, the long-term
spectrum). The best 2-3 are rendered for the ear. Estimated at ~1-1.5 h on an idle machine.

## The questions

1. **Is the body search the right next step?** Or does it fit unmeasured values to Iowa's single
   cello, with a fitted radiation in the loop, so that it finds a body that agrees for the wrong
   reason? If it should run, what would you change in its design: the parameters, the ranges, the
   score, or what is held fixed?
2. **What would a careful audit find?** Check the cello's values against their stated sources:
   the body's masses and Q, the bridge, the bow (hair count, ribbon width, hair stiffness scaled
   from the violin's), the thermal contact's constants at a cello's forces and speeds, the rosin's
   grain level, the player's wander and tremor magnitudes (several are the violin's, scaled). Look
   for a factor-of-2 error like the flute's.
3. **The ear-metric gap:** what does the user hear that the floor-between-harmonics measure misses?
   Candidates: the brightness per note, the slow pitch drift, the attacks and onsets, amplitude
   flutter, the spectrum's fine structure. Suggest a measure that would separate Iowa from the
   model the way the ear does, and check it on files that already exist.
4. **The fixes table:** which entries look like compensations for one upstream error, and what
   would that error be?
5. **Anything else** you would do in our place.

## Constraints

- **The machine is busy with the user's other work.** No parallel sweeps, no process pools. A few
  single-thread renders as probes are fine. The cello's engine is Rust now: ~0.5 s of compute per
  second of sound, plus ~0.5 s of setup per body (cached after the first call).
- **Environment:** this worktree has its own `.venv`. Run `.venv/Scripts/python.exe` with
  `PYTHONPATH=.` and `OPENBLAS_NUM_THREADS=1`. Never use the main checkout's `.venv`. Don't run
  `uv sync` unless a Rust file changed; if you do, `unset VIRTUAL_ENV` first.
- **Don't edit** `tutti/strings/violin/*.py` or `config/strings/cello/*`. The tone cache is keyed
  on them, and the planned run would re-render everything. Put any study code in
  `scripts/strings/fable_cello_*.py`, and change values at runtime (monkeypatch, or `configure()`
  in `scripts/strings/cello_texture_ab.py`, which sets the session-6 choices explicitly).
- **The project's hard rules apply** (CLAUDE.md): every value carries a source; loudness-matched
  comparisons (-20 LUFS) for anything meant for the ear; seeded randomness; judge whole notes,
  not attacks alone.
- **Don't commit, and don't change any default.** The user decides.

## Useful tools already in the repo

- `scripts/strings/cello_texture.py`: `texture()` (the floor between the harmonics, the share
  above 2 kHz), `periodicity()` (frame-wise, for phrases), `notes` (the tone set against Iowa).
- `scripts/strings/cello_tone.py`: `iowa_notes()`, `iowa_bands()`, the radiation fit, and the
  render cache (`cache/strings/cello/tone_notes_<key>.json`; the current key's cache does not
  exist yet).
- `scripts/strings/cello_texture_ab.py` and `cello_bowplace_ab.py`: how the A/B renders were made.
  Their WAVs, with Iowa's same notes, are in `reports/strings/cello/texture_ab/` and
  `reports/strings/cello/bowplace_ab/` (`*_x043mm.wav` is the current place; `iowa_*.wav` are the
  references).
- Iowa's cello (`tutti/strings/violin/cello_reference.py` loads it; a worktree reaches the main
  checkout's): `D:\Claude Code Projects\Tutti Physics Based Instruments\real instrument samples\Iowa MIS cello\`
  (arco). URMP's cello parts: `...\real instrument samples\URMP_strings\` (the same folder).
- `tests/strings/test_cello.py` (~30 s). Three tests fail on the current defaults, as expected:
  CELLO_PLAN "The engine in Rust".

## What to deliver

Write `docs/fable/CELLO_TONE_FABLE.md`:
1. Your answer up front, then the evidence.
2. Every number with how it was measured, and every source with where it was read.
3. If you recommend changes, list them as options with their expected effect and cost, so the
   user can choose.
4. A section "Pick up here" for the Opus session that will act on it.

Put any audio meant for the user's ear, with a README, in `reports/strings/cello/fable/` (WAVs are
git-ignored; that's fine).
