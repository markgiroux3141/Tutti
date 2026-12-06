# The oboe's physical reed, aimed at the real reed's measured response (2026-12-06)

**Status:** R0 done (the target); R1 done, negative (today's knobs can't reach it; result below); next R2 (the
lag); R3-R4 not started.

## Why

The behavioural reed was falsified by ear (reports/woodwind/oboe/behaviour/README.md): a prescribed opening sounds
synthesized even when every held-note number is right. Today's physical oboe sounds like a real instrument, but too
bright, closer to an English horn, with broken notes. So the reed stays physical, and what the behavioural work
measured becomes its target.

## R0. The target (done: `oboe_behaviour.py response`)

From the inversion of Iowa through our body (86 cells, Bb3-D6, pp / mf / ff), per harmonic, the opening per unit
drop (reports/woodwind/oboe/behaviour/README.md B4):

1. a compliance of ~0.05 mm^2/kPa (-26 dB), flat to ~1.7 kHz on every note and dynamic (IQR 3-5 dB): no reed
   resonance in the playing band;
2. a lag of ~15-35 deg behind the drop over that band, shrinking with frequency (a viscoelastic loss, not a viscous
   one);
3. an operating point nearly shut: mean opening ~0.06-0.22 of today's S0, closing at ~7-8 kPa (today's p_M: 13 kPa).

Today's reed has 1 in magnitude, no lag, a Q ~3 resonance at 1.4-3.2 kHz, and works 3-4x more open. Its opening
misses the 1.3-1.7 kHz formant by 12 dB at mf.

## R1. Today's knobs (`scripts/woodwind/oboe_reed_response.py r1`)

Per note, from the first sample: p_M x 1 / 0.6 (S0 shrinks, compliance kept), the resonance x 1 / 1.5 / 2, the
damping as today's or a Q of 1 / 0.5. Nine notes A#3-C6 at mf, held, scored on B0 and read for the register, the
opening's formant and its response against R0. This tells whether moving the resonance out of the band and damping
it lets the nearly-shut operating point hold its register (at today's resonance it jumped: the closing report's
screen 1).

**Result (2026-12-06, `reports/woodwind/oboe/reed_response/r1.json`): negative.**

| variant (x today's cell) | clean + in tune | B0 checks | top - Iowa | h1 - Iowa | opening 1.3-1.7 kHz re h1 |
|---|---|---|---|---|---|
| today | 8 / 9 | 39 / 81 | +13.0 | +8.8 | -5.6 |
| resonance x 1.5, Q 1 | 8 / 9 | 38 / 81 | +12.3 | +9.2 | -11.4 |
| resonance x 2, Q 1 | 5 / 9 | 31 / 72 | +12.1 | +8.9 | -9.0 |
| p_M x 0.6 (nearly shut), Q 0.5 | 4 / 9 | 26 / 72 | +4.5 | +14.5 | -17.0 |
| p_M x 0.6, any resonance x 1.5-2 | 0-1 / 9 | 15-23 / 81 | | | |
| (the real reed) | | | 0 | 0 | +5.8 |

- A stiffer, damped reed (flat further up) changes almost nothing in the sound and *weakens* the opening's formant:
  more damping low-passes it.
- The nearly-shut operating point loses the register (octaves, silence, 15-60 c flat) whatever the resonance and
  damping, as in the closing report's screen 1.
- **Every variant is fundamental-heavy: h1 9-15 dB over Iowa.** That is the English horn the user hears. The real
  opening is a narrow pulse riding nearly shut (peak / mean ~2.3-2.5; today's 1.5-2.0), whose harmonics stay strong
  up to the tone holes' cutoff (~1.3-1.7 kHz, where the formant sits, fixed in Hz). Ours is a wider swing.
- So the crux, stated exactly: **the real reed sits nearly shut and pulses, and keeps its fundamental there; ours,
  put there, leaves the register.** Of R0's three features only the lag (2) is untested, so R2 tests it.

## R2. The lag (a hook in `oboe_reed_edge.py`)

A viscoelastic reed: the spring with relaxation branches (a generalized Maxwell / Zener solid: stress = k x +
sum k_j (x - z_j), z_j' = (x - z_j) / tau_j), the tau_j spread over ~0.1-1 ms so the lag is nearly flat over
200-1700 Hz, its size set to R0's ~15-35 deg. Sources to look for: the lips' tissue loss (Gazengel 2007's clarinet
lip; soft-tissue loss factors) and wet cane's loss tangent (Obataya & Norimoto; Marandas et al.); until found,
`provisional: model knowledge`. The hook off stays bit for bit (`oboe_reed_edge.py check`).

## R3. The fit

The reed's parameters per note and dynamic fitted to R0's response (magnitude, phase, the opening's harmonics re h1)
and the operating point, not to the 4-16 kHz top; then the closed loop on held notes over the range (B0 score), the
register's robustness (breath x 0.88-1.05, three seeds), and the phrases (the low phrases, the settle phrases).

## R4. Judge

The three K. 314 passages beside today's (`oboe_behaviour.py k314` with the reed in), loudness-matched, for the
user's ear. If it holds, the adoption (the engine, Rust, agreement test, re-fit) is the user's call.

## Notes for R2

- The reed is integrated in `double_reed.simulate` (Python reference): `force = -(w2 / ks) * dpc - w2 * (s - s0_tip)`,
  damping `g` (1/s), resonance `w2 = (2 pi f_r)^2`, compliance 1 / ks (m^2/Pa), S0 = p_M / ks; the air sees
  `se = s^2 / (s + sm S0)`. `oboe_reed_edge.edge_src()` patches that source by string replacement and runs it with
  `HOOKS_OFF` defaults: add the relaxation branches there as a new hook (state per branch, updated each step beside
  `s`), off by default, and confirm `uv run python scripts/woodwind/oboe_reed_edge.py check --notes A#3 E4` still
  gives max |diff| 0.
- Size the branches so the closed-loop response (`oboe_reed_response.py` already folds the opening and the drop per
  run and computes H, `oboe_behaviour.apparent_response`) lags 15-35 deg over 200-1700 Hz while |H| stays near
  -26 dB; a relaxing spring stiffens at high frequency, so lower the static stiffness to keep |H|.
- Score every run on: plays (in tune, the describer's "note"), the B0 checks, h1 - Iowa (the English horn: today
  +9 dB), the opening's 1.3-1.7 kHz harmonics re h1 (real +5.8 dB at mf), top - Iowa; at today's p_M and at x 0.6.
  The question R2 answers: does the lag let the nearly-shut point keep the fundamental?
- The Python reference runs ~5x real time per held note; the R1 grid (162 held notes, 14 workers) took 5 min.

## Paste-ready prompt for a fresh session

```
Read docs/woodwind/OBOE_REED_RESPONSE_PLAN.md and continue it on main from R2. Background:
reports/woodwind/oboe/behaviour/README.md (the behavioural reed, falsified by my ear: it sounded synthesized, so the
reed stays physical; its B4 section is the measured target) and reports/woodwind/oboe/closing/README.md (what the
heavy lips and kappa 1.5 did). R1 showed today's knobs can't reach the target: the nearly-shut operating point loses
the register and every variant is fundamental-heavy (h1 +9 dB over Iowa, the English horn I hear). R2: add the
viscoelastic lag as a hook in oboe_reed_edge.py (bit for bit when off), size it to the measured 15-35 deg lag, and
test whether it lets the nearly-shut reed keep its fundamental. Then R3 (fit per note and dynamic to the response,
robustness, phrases) and R4 (the three K. 314 passages beside today's, -20 LUFS; stop for my ear). Probes only, in
scripts and hooks; every value sourced or tagged; report progress and flag diminishing returns; commit only when I
say.
```

## Rules

As the behavioural handoff: no edits to double_reed.py, oboe.py, air.py or the Rust engines while probing; work in
scripts and hooks; OPENBLAS / OMP / MKL threads at 1 for multi-worker runs; no parallel `uv run`; patch scripts in
UTF-8 with LF; ruff on explicit paths; every value sourced or tagged; commit only when the user says.
