# Handoff: the behavioural reed, the god puppet made an instrument (2026-12-05, for a fresh session on `main`)

**The pivot (the user, 2026-12-05):** the oboe hasn't fallen together from the physics the way the other instruments
did. Before the physical reed, build the reed's *behaviour* directly: a function that makes the opening a real reed
makes, in the closed loop with our real tube, flow law and radiation. **The goal: render Mozart's K. 314 passages
and have them sound realistic.** What the function needs becomes the specification for the physical reed later
(REED_MOUTH_DEEP_PLAN.md D2-D6, `kp` in `oboe_reed_edge.py`).

## Where things stand (read these first)

- [reports/woodwind/oboe/god/README.md](../../reports/woodwind/oboe/god/README.md), the hand of God:
  - **L1**: Iowa's flow (inverted through our body) played into our oboe gives Iowa's top within 1 dB on A#3-F4.
    So the tube, the radiation and the flow law are right.
  - **L2**: the opening our flow law needs to pass that flow.
  - **L3**: a puppet that plays that opening shape. It is clocked by `Clock`, a causal band-pass at the note's f0
    on the staple pressure with the period clamped to 0.8-1.25 of nominal, so the loop is closed. **It sounds like
    Iowa** (A#3-F4 at mf, in tune, steady).
  - Fits of physical reeds to the opening all failed in the loop.
- [reports/woodwind/oboe/closing/README.md](../../reports/woodwind/oboe/closing/README.md): C0-C5.
  - **C0, the reference:** the god reference with the puppet in from the first 50 ms is dark from the attack on
    A#3-F4. **G4 (-180 c, bright) and C5 (+43 c) don't hold under the puppet**, and the reason is not known.
    Per-note flow gains were needed (the players' absolute level is unknown).
  - **C1, the target:** the opening a real reed makes, per note, against the pressure across it. The real reed
    beats (it shuts each period), closes gently, reopens over 0.9-3.3 ms (ours 0.1-0.2) and swings 5-15 kPa
    (ours 18-32). The data is in `target.json`: `period.open_s0`, `close_ms`, `reopen_ms`, ...
  - **C4, the physics candidate:** kappa 1.5 with heavy lips per note. **Not adopted** (the user's ear, 2026-12-05):
    darker, but without Iowa's upper mids, and chaotic in phrases.
- **The profile** (`scripts/woodwind/oboe_profile.py`, `profile.json`; README section "The user's ear"):
  - Iowa's tone is a **formant**. The harmonic nearest 1.1-1.5 kHz is the strongest on every note A#3-E4, the
    fundamental is weak (-14 to -18 dB re total) and there is a cliff above ~1.6 kHz; the centroid is 1.0-1.3 kHz.
  - The candidate was fundamental-heavy (centroid 570-805 Hz): dark because it was low-passed near its oscillation
    threshold, quiet, and fragile. The scoring missed it because it judged the 4-16 kHz top alone.
  - Iowa's raw per-note level across A#3-G4 at mf spans 5.4 dB. The describer judged no level evenness across a
    phrase and called every note "note".
- [reports/woodwind/mozart_k314/README.md](../../reports/woodwind/mozart_k314/README.md),
  `scripts/woodwind/oboe_mozart_k314.py`:
  - the three passages: bars 39-47, 32-47 and 82-90, Bb3-D6, D6 in the third octave;
  - the player's fingers, tongue and breath, the phrase arc and the hairpins (`tutti/woodwind/dynamics.py`);
  - today's main oboe renders.

## The plan (stop and report at each decision point)

**B0. The behaviour spec, which is also the score.** Measurable targets per note and dynamic, built on
`oboe_profile.py`:
- the sources: Iowa MIS pp / mf / ff (`tutti.core.reference`; each octave's file is one take at one gain, so the
  levels within a take are real) and Philharmonia;
- per note and dynamic: the band shares (0-1, 1-2, 2-4, 4-8, 8-16 kHz), the formant (the strongest harmonic's
  frequency), the centroid, h1 re total, the 4-16 kHz top, the level steps pp -> mf -> ff, the attack (the early
  windows, as `oboe_closing.early_tops`) and the pitch;
- per phrase: each note's level against the dynamic arc, anchored on Iowa's per-note spread. This is a new check;
  the describer lacks it.

Score every candidate on all of it, never on one number. Cover the notes K. 314 plays (Bb3-D6), as far as the
references go.

**B1. The real reed's behaviour as numbers.**
- **First: why G4 and C5 failed.** Suspects: the `Clock`'s band-pass and clamp; L1's inversion through the body up
  there; a register the puppet can't hold. K. 314 needs Bb3-D6.
- **Then extend the inversion** (L1 -> L2, `oboe_god.py`) to every note the references cover, at pp, mf and ff.
- **Reduce each note's mean period** to a few numbers: the peak and mean opening (re S0), the shut share, the
  closing and reopening times in ms. Use a 2-3-component basis if the shapes call for it.
- **Test the hypothesis that the timings are constant in ms:** a formant fixed near 1.1-1.5 kHz across notes
  suggests the pulse's times are set in seconds, not in phase.
- **The flow's absolute level is unknown** (C0's per-note gains). Take the steps between dynamics from Iowa's
  takes, and say what is assumed.
- **Fit `params(f0, dynamic)`** as smooth functions. Each value is tagged `fit: Iowa MIS inversion (oboe_god L2)`.
  If they aren't smooth, report it: that is a finding.
- **Decision point:** show the tables and one held-note listening set: the puppet on the fitted rule against the
  puppet on each note's own measured shape.

**B2. The behavioural reed.** A hook in `oboe_reed_edge.edge_simulate`, beside `GOD_PUPPET` (the same `player`
pass-through: `step(i, s, se, p) -> opening`). Everything off stays bit for bit (`oboe_reed_edge.py check`).
- **A phase oscillator softly locked to the staple pressure** (an Adler / PLL lock: `dphi/dt = w0 + K * error`),
  instead of the `Clock`'s hard clamp.
  - Its free frequency is the fingered note's, so the tube sets the pitch through the lock and the oscillator keeps
    the register.
  - Check that the pitch is the tube's, not the oscillator's: vary `K` and `w0` and watch the tuning.
- **The opening drawn each period from `params(f0, breath)`**, with the times in ms where B1 says so.
- **The breath's map:** silence below a threshold, then the level and brightness rising with the breath at Iowa's
  pp -> mf -> ff rates. The breath comes from the player (`od.perform`), whose controls stay as they are.
- **The attack:**
  - the tongue shuts the opening (as `Puppet.tongue`);
  - on release, the opening grows over the measured onset;
  - the players' bright first ~50 ms from Iowa's early windows.
- **Slurs, trills, grace notes:** on a key change the free frequency retunes over the embouchure's glide
  (`double_reed.EMBOUCHURE_S`, 20 ms provisional) and the tube's transient does the rest. The release and the
  staccato come from the tongue and breath as today.
- **The third octave:** D6 plays `oboe_design.THIRD_OCTAVE`. Its behaviour comes from B1 if the references and the
  inversion reach it; otherwise the nearest measured rule, tagged provisional.
- Python first: the rule is a probe until it is heard better. A Rust port is the user's call. **Measure the Python
  reference's real-time rate on one passage before planning the renders.**

**B3. Judge it.** In this order:
- held notes against B0 (all of it);
- the low phrases (`oboe_shallow.low_phrases`) and the settle phrases;
- the three K. 314 passages, rendered by `oboe_mozart_k314.py` with the behavioural reed in.

Screen them with the describer and the B0 score: no octave jumps, in tune, even levels against the arc. Then make
a loudness-matched listening set (-20 LUFS, dry, gitignored `listen/`): per passage, today's oboe beside the
behavioural one, plus held notes beside Iowa and Philharmonia. **Stop for the user's ear.** If the user has a
recording of K. 314, it is a listening reference, never a template (players learn rules, not recordings).

**B4. What it taught.** Write down which rules the behavioural reed needed (the opening's shape and timings, the
breath map, the attack, the lock's strength). Translate them into what a physical reed must do (the 2-3-mode reed
fit, then D2's cane shells), and propose that as the next handoff.

## Rules for this session

- Hard rules (CLAUDE.md):
  - every value sourced or tagged;
  - the behaviour is fitted to measurements as rules over note and dynamic, never one recording's template;
  - judge whole notes;
  - loudness-matched listening;
  - all randomness through `tutti.core.common.rng`.
- **Label it honestly:** a behavioural reed, not emergent physics. If the user hears it as better, it becomes the
  main oboe (fold fixes into main), and the physical reed continues as its eventual replacement.
- **Don't edit `double_reed.py`, `oboe.py`, `air.py` or the Rust engines.** Their caches re-fit (minutes to ~40 min
  each). Work in scripts and hooks.
- **Gotchas from the last sessions:**
  - export `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1` before multi-worker runs (spawned workers
    import numpy first);
  - parallel `uv run` calls collide on Windows (the sync locks the engine): use one invocation, or `uv run
    --no-sync`;
  - patch scripts via the Write tool with `encoding="utf-8", newline="\n"`;
  - ruff only on explicit paths.
- Commit only when the user says.

## Paste-ready prompt

```
Read docs/woodwind/OBOE_BEHAVIOUR_HANDOFF.md and do its plan on main. The oboe's physical reed hasn't come together,
so we're pivoting: build the real reed's behaviour directly, as a function driving the opening in the closed loop
with our real tube and flow law (the hand-of-God puppet made into an instrument), and aim at rendering Mozart's
K. 314 passages so they sound realistic. First B0 (a behaviour spec from Iowa / Philharmonia that is also the score:
the 1-2 kHz formant, centroid, band shares, level steps across dynamics, attack, pitch, and level evenness across a
phrase; never the 4-16 kHz top alone), then B1 (find why G4 / C5 failed under the puppet, extend the inversion to
the notes K. 314 needs at pp / mf / ff, reduce each period to a few numbers and fit them as smooth rules over note
and dynamic; stop and show me), then B2 (the behavioural reed: a soft-locked phase oscillator on the staple
pressure, the opening drawn from the rules, breath map, attack, slurs) and B3 (held notes, phrases, then the three
K. 314 passages, screened by the describer and the spec, a loudness-matched set beside today's oboe, Iowa and
Philharmonia; stop for my ear). Every value sourced or tagged; commit only when I say.
```
