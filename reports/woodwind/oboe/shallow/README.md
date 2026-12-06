# The shallow reed: R1 of the reed handoff (2026-12-05)

The user's experiment ([docs/woodwind/OBOE_REED_HANDOFF.md](../../../../docs/woodwind/OBOE_REED_HANDOFF.md) R1): what
do the low notes sound like when the reed vibrates less deeply? This is not real physics. It is a way to hear a
target. Nothing in the engine, the instrument or its config changed. **Status: waiting for the user's ear.**

## What was run

Three ways to get a shallower reed, each a hook in
[scripts/woodwind/oboe_reed_edge.py](../../../../scripts/woodwind/oboe_reed_edge.py). With every hook off, the
hooked reference equals `double_reed.simulate` to the last bit (`oboe_reed_edge.py check`: A#3, max |diff| 0).

- **(a) `dm:x`, the lips' damping x** (the existing control factor; the real knob).
- **(b) `xl:depth[,knee]`, a depth limiter on what the air sees** (new; non-physical).
  - The reed moves as it likes. The flow line sees `S0_tip - L tanh((S0_tip - s) / L)` below rest, with
    L = depth x S0_tip; `knee` n > 0 swaps tanh for the harder n-norm `x / (1 + x^n)^(1/n)`.
  - Then the closure's smoothing applies as today.
  - The reed's force and contact lines are untouched. `out["reed"]` stays the reed's own slit; a new
    `out["air"]` holds what the air sees.
  - With tanh, the air's opening at s = 0 is (1 - depth tanh(1/depth)) S0_tip:
    depth 2 → 0.08, 1.5 → 0.13, 1.25 → 0.17, 1 → 0.24, 0.8 → 0.32, 0.6 → 0.44.
- **(c) `xs:alpha`, the reed's motion scaled for the air** (new; non-physical).
  - The flow line sees `S0_tip + alpha (s - S0_tip)`.
  - `br:x` raises the breath where the note stops.
- **Air-path check.** At a limit that can barely act (`xl:1e6`), the air path agrees with today to 1e-12.

The driver is [scripts/woodwind/oboe_shallow.py](../../../../scripts/woodwind/oboe_shallow.py)
(`targets`, `screen`, `table`, `listen`, `phrases`).

- **Held notes:** 2.1 s (the note 0.05-2.0 s, as `oboe_settle.held_run`) on the Python reference.
- **Notes:** A#3, B3, C4, D4, E4, F4 (the kazoo's) and the controls G4 and C5.
- **Ramps:** `@0.2-0.45` ramps a hook in after the note speaks. The held result is the same ramped or not; only
  whether the attack speaks differs.
- **Runs:** 350 at mf (screen 1: 24 variants; screen 2: 13 more; the shortlist on seeds 1-3) and 64 at ff.
- **Seeds:** the three agree to 0.2 dB in the top wherever the note holds (0.5-1.4 dB on the broken or
  aperiodic states), so the regimes are not seed luck.

Measured per run:

- **pitch, level and steadiness, and the 4-16 kHz top** on the held second (`oboe_settle.body_fast`; the top is
  `top_of_recording`'s measure, the one the players are scored by);
- **the flow's closing edge**, by `oboe_emitter`'s pulse fit (`fall_ms`) and `shape_stats` (`near_min`: the share
  of the period at the flow's floor; `steepest_fall`: the steepest fall, in peak-to-peak per period);
- **the shut share and the minimum**, of the reed's slit and of the air's;
- **coherence**: the radiated power in the frozen period (a warble or a doubling lowers it);
- **the describer's words.**

The players' targets ([targets.json](targets.json)) come from the body's inversion (`oboe_emitter`). They are
`pulses.json`'s / `emitter.json`'s for A#3, C4, D4, E4 and G4, and computed the same way here for B3, F4 and C5.
Their tops are from `oboe_settle.players`. Full tables: [table_mf.md](table_mf.md), [table_ff.md](table_ff.md).
Raw rows: [screen.json](screen.json).

## Results at mf (the median over three seeds)

Top in dB. Fall in ms. Steep = steepest fall. Level is the radiated level re today's note.

| note | players (Iowa / Phil mf) | today | (a) damping | (b) limiter | (c) scale |
|---|---|---|---|---|---|
| A#3 | top -45.8 / -54.3, fall 0.39 / 0.28, steep 16 / 7 | -22.2, fall 0.08, steep 50, -30 c | x4: **-38.8**, -50 c; x6: -43.9, -50 c, fall 0.16 | depth 1: **-29.2**, fall **0.26**, steep 22, -27 c, level -7 dB | 0.7 + breath x1.2: -25.1, -42 c |
| B3 | -42.5 / -48.6, fall 0.26 / 0.28, steep 15 / 13 | -24.5, fall 0.22, steep 33, -15 c | x2: -27.6, -27 c; x4: silent | depth 1 knee 4: **-33.1**, fall 0.27, steep 19, -25 c, -3 dB; depth 1: doubles | silent at 0.8, and at 0.7 + breath x1.2 |
| C4 | -37.7 / -45.3, fall 0.21 / 0.29, steep 11 / 9 | -20.3, fall 0.05, steep 45, -1 c | x4: -24.9, fall 0.25, -32 c | depth 1.5: -23.4, -6 c; 1.25: -25.5 (squeak); 1: warble | 0.7 + breath x1.2: -24.5, -25 c |
| D4 | -32.7 / -47.5, fall 0.17 / 0.20, steep 13 / 14 | -26.8, fall 0.10, steep 32, -3 c | x4: -23.8 (brighter), -29 c | depth 1.5: -27.4, fall 0.19, -6 c; knee 4: -28.7 (squeak); 1: squeak | 0.7 + breath x1.2: -28.6, fall 0.27, -27 c |
| E4 | -39.3 / -48.1, fall 0.20 / 0.21, steep 14 / 12 | -18.6, fall 0.13, steep 33, +7 c | x6: -27.0, -18 c | depth 1: **-32.4**, fall **0.19**, steep 19, +10 c, -3 dB | 0.7 + breath x1.2: -28.8, +8 c |
| F4 | -41.3 / -44.5, fall 0.17 / 0.18 | -13.9, fall 0.05, steep 46, -14 c | x6: -15.2, -23 c | depth 1: -17.0, -3 c | 0.7 + breath x1.2: -17.0 |
| G4 (control) | -33.3 / -46.3 | -20.6 | x2: -21.0, -25 c; x4 silent | depth 1: -24.1 | 0.7 + breath x1.2: -20.4 |
| C5 (control) | -26.4 / -47.2 | -24.0 | x4: -30.6, -38 c | every depth: brighter (-17 to -19) and less periodic (coherence 0.14-0.22) | 0.8: -20.6 |

- **(a) Damping mostly lowers the pitch.** Only A#3 darkens much: 17-22 dB at x4-x6, but 50 c flat. Elsewhere it
  gives 1-8 dB at 20-50 c flat. It stops B3 at x4 and G4 at x4. As darkness experiment 7 found, damping alone
  doesn't set the top. The reed keeps beating: its shut share falls only from 0.10-0.15 to 0.08-0.12.
- **(b) The limiter is the only way that gives the players' closing edge in tune.**
  - Where it holds, the flow's fall goes from 0.05-0.13 ms to 0.19-0.27 ms (the players: 0.17-0.39). The
    steepest fall halves (today 32-50, now 18-22; the players 7-16). The flat bottom shrinks (`near_min` A#3
    0.021, the players' 0.021-0.039).
  - The window is narrow and differs per note: depth 1 on A#3 and E4, depth 1 with knee 4 on B3, depth 1.5 on
    C4 and D4.
  - At depth 0.8 or less (the air never below ~0.3 S0) every low note breaks: double, squeak, warble.
  - The working states never let the air shut fully: its minimum is 0.08-0.16 S0.
  - It costs level: -3 dB on E4, -7 dB on A#3.
  - It colours like last session's edge swap (`oboe_emitter` render 5, the model's pulse with Iowa's edge, which
    removed the kazoo by ear): E4 -32.4 against the swap's -31.7, A#3 -29.2 against -24.2, C4 -25.5 against
    -25.4, D4 -28.7 against -28.8. The players' whole pulse goes further: -34 to -42.
- **(c) The scale stops the notes early.**
  - At 0.8 it plays everywhere but B3. At 0.7 it is silent on six of eight notes (it plays on F4 and C5).
  - The breath x1.2 revives 0.7 everywhere but B3. At 0.6 it needs x1.4, and C4 and D4 go unstable (coherence
    0.02); A#3 squeaks and E4 stays silent. At 0.4 it needs x2 and breaks.
  - Where it plays it darkens 2-10 dB, and the extra breath gives some of that back.
- **Per level, nothing here beats the settled embouchure.** On E4 the darkness frontier reached -38.9 dB at a
  3-5 dB lower level ([OBOE_DARKNESS_FINDINGS.md](../../../../docs/fable/OBOE_DARKNESS_FINDINGS.md) experiment 3);
  the limiter's depth 1 gives -32.4 at 2.9 dB lower.

## At ff (seed 1)

- **Nothing goes darker than the players' ff.** Where the notes hold, every variant moves the top only 1-5 dB:
  A#3 -22.4 → -26.2 at depth 1 (the players -31.8 / -33.1), and E4 -18.2 → -26.9 (the players -34.5 / -40.8).
- **B3, C4 and D4 lose their regime** under the limiter at depth 1.25 or less and under the scale: double,
  octave, in-between, warble. Their tops read -30 to -47 only because the note broke.
- **Damping x4 is 22-52 c flat** at ff.

## Listening set (`listen/`, -20 LUFS, dry, gitignored)

Held notes at mf, the whole note (attack, held, release). Every file of a variant has the same letter on every
note:

| file | variant |
|---|---|
| `a_today` | today's main oboe |
| `b_damp*`, `c_damp*` | damping: x4 and x6 (A#3, E4, F4); x2 and x4 (C4, D4); x2 and x3 (B3, where x4 is silent). Ramped in 0.2-0.45 s after the tongue. |
| `d_limit1.5`, `e_limit1_knee4`, `f_limit1` | the limiter, on from the first sample |
| `g_scale0.8`, `h_scale0.7_breath1.2` | the scale, ramped in 0.2-0.45 s (absent on B3: silent) |
| `z_iowa`, `z_philharmonia` | the players at mf |

Notes: `As3_mf_*`, `B3_mf_*`, `C4_mf_*`, `D4_mf_*`, `E4_mf_*`, `F4_mf_*`.

Phrases: `scale_tongued_mf_*` (A#3 C4 D4 E4 F4 tongued, G4) and `phrase_slurred_mf_*` (C4 D4 E4 F4 E4 D4 C4
slurred, then A#3). These are the low halves of `oboe_settle`'s listening phrases. Every hook is on from the
first sample, with no ramp. The describer's words per note are in [phrases.json](phrases.json):

- **today and depth 1.5:** clean throughout;
- **depth 1 (with or without knee 4):** D4 squeaks (tongued at depth 1 and with knee 4; slurred at depth 1);
- **damping x4:** squeak, in-between and unpitched (the attacks fail);
- **the scale:** squeaks and an unpitched F4 / G4 in the tongued scale.

Suggested order:

1. E4: `a_today`, `f_limit1`, `z_iowa`. This is the clearest case of the players' edge, in tune.
2. A#3: `f_limit1` against `c_damp6`. Damping is the darker of the two, but 50 c flat.
3. B3: `e_limit1_knee4`.
4. The `phrase_slurred` and `scale_tongued` files, `a` / `d` / `f`.

## What R1 suggests for R2 and R3 (before the ear)

- **The candidate is the shape of the air's closing, not the depth of the motion.** A state that sounds like the
  players needs the air's opening to close softly to a small floor (about 0.1 S0) instead of slamming to zero.
  Damping and scaling either stop the note or move the pitch first.
  - For R2 this is the "soft knee in the displacement-to-area map".
  - Its targets: fall about 0.2-0.27 ms, steepest fall about 15-20, a minimum about 0.1 S0, in tune.
  - The physical question R2 must answer: what in a real reed gives that floor and that knee? Possible
    candidates are the blades' tip curling, the sides, and the lips. The measured leak was too small (0.01-0.05
    S0) to act as the floor.
- **Why R3 may help:** the window between a soft closing and a broken regime is narrow on B3-D4 (depth 1.5 is
  clean, 1.25 squeaks). That suits a closed-loop player that holds the edge.
- **Open caveat:** `oboe_emitter` set the players' DC so that their minimum flow is 0. So the inversion can't
  say whether the real reed shuts fully. The shape (the fall, the floor's share) is what it measures.

## Values and sources

- **Limiter depths, knee and scale factors:** `design: chosen` (a sweep to hear a target; non-physical by
  construction, as the handoff says).
- **Damping factors:** multiples of each note's cell (`oboe_design`'s per-note embouchure, sourced there).
- **Breath factors:** `design: chosen` (the smallest that revives the note in a 0.2 step).
- **Every other value:** the main oboe's, unchanged.
