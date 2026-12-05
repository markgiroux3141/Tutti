# The oboe's source taken apart (2026-12-04)

`scripts/woodwind/oboe_emitter.py` wrote everything here (its docstring lists the subcommands). Probes only:
nothing in the engine, the instrument or `config/woodwind/oboe.json` changed. The WAVs are not in git; rerun
`pulses` and `early-listen` to write them (~1 min each).

## 1. Do real players start bright and settle? (`onsets`, `onsets.json`)

The 4-16 kHz share ("top") per stretch from the onset, 40 ms frames.

| note | who | 0-50 ms | 50-100 | 100-200 | 200-400 | 400-800 | body |
|---|---|---|---|---|---|---|---|
| A#3 | Iowa mf | -36.6 | -41.2 | -43.3 | -46.7 | -45.3 | -46.6 |
| | model today | -23.8 | -22.2 | -22.3 | -22.3 | -22.3 | -22.3 |
| | settled late (0.2-0.45 s) | -23.8 | -22.2 | -22.6 | -27.3 | -38.5 | -39.8 |
| E4 | Iowa mf | -33.8 | -40.1 | -41.1 | -41.6 | -38.9 | -42.0 |
| | settled late | -25.1 | -18.4 | -18.8 | -25.4 | -39.0 | -39.0 |

Real players are a little brighter only in the first ~50 ms and dark from 50-100 ms on (Philharmonia's
0.25 s notes too). The settled files the user heard waited 0.2 s before moving and arrived at 0.4-0.8 s:
the bright half second.

## 2. The move with the tongue (`early`, `early.json`, `early_rest.json`)

The settled state moved 0-60 ms after the tongue lets go, over 20-100 ms. **Moved at 0 ms over 50 ms, every
note (A#3, C4, D4, E4, G4, A4, C5, E5) lands on the same settled body, on three seeds, the describer "note" /
"onset" only.** A#3: -28.6 / -36.6 / -34.5 dB at 0-50 / 50-100 / 100-200 ms (Iowa -36.6 / -41.2 / -43.3).
Over 20 ms is too abrupt (A#3: a double and a squeak).

Listening, `listen_early/`: `<note>_a_today`, `_b_settled_late` (as heard before), `_c_settled_with_tongue`
(the move over the attack's first 50 ms), Iowa and Philharmonia mf. Whole notes, 1.85 s.

## 3. The emitter: the flow a real reed needs, through our body (`emitter`, `emitter.json`, `emitter_*.png`)

The body is linear (the radiation study), so a player's recorded harmonics divided by the body's transfer
H (flow into the reed's node -> radiated pressure, `oboe_radiation.tube_solution`, the holes as played) are the
reed flow that our body needs to sound like that player. Check: the model's own flow through H gives its
radiated sound within 0.1-1.3 dB to 9 kHz (-2.8 dB at 9-16 kHz, the holes' jet loss). Frames of 64 ms, each
rotated to h1's phase and averaged (a frozen period); the players' level set to the model's minus Iowa's
median mf step (2.9 dB, provisional), so the flows' scale is the model's and their colour the player's.

A#3, the flow's band shares (dB of its harmonics' power):

| who | 700-1500 | 1500-2500 | 2500-4000 | 4000-6000 | 6000-9000 |
|---|---|---|---|---|---|
| model | -11.9 | -15.9 | -16.6 | -24.8 | -29.1 |
| Iowa mf | -6.1 | -19.7 | -26.5 | -44.7 | -51.0 |
| Iowa ff | -8.3 | -16.9 | -23.3 | -33.0 | -39.8 |
| Philharmonia mf | -13.1 | -22.8 | -36.0 | -58.9 | -68.8 |

The periods (`emitter_As3.png`): the same two-step flow in all four, the closing at the same place. Two
differences: the model's closing edge is vertical where the players' slope over ~0.3 ms, and the model sits
on a flat plateau while shut (the blades' hard contact) where the players' flows reach a smooth minimum and
bounce.

## 4. A parametric emitter (`pulses`, `pulses.json`)

A pulse (a raised-cosine rise over tp, a quarter-cosine fall over tn meeting zero with a corner, shut for the
rest, the corner softened by a first-order low-pass ta: the glottal pulse's return phase) fitted to each
flow's harmonic levels to 9 kHz. The fall (ms):

| note | model | Iowa mf | Iowa ff | Phil mf | Phil ff |
|---|---|---|---|---|---|
| A#3 | 0.08 | 0.39 | 0.24 | 0.28 (ta 0.40) | 0.17 |
| C4 | 0.05 | 0.21 (ta 0.30) | 0.15 | 0.29 | 0.23 |
| D4 | 0.10 | 0.17 (ta 0.17) | 0.14 | 0.20 (ta 0.19) | 0.15 |
| E4 | 0.13 | 0.20 | 0.17 | 0.21 (ta 0.49) | 0.14 |
| G4 | 0.17 | 0.14 (misfit 8.5 dB) | 0.15 | 0.20 | 0.17 |

The real reeds close 2-5x slower at mf, and faster at ff. The kazoo notes are where the model closes fastest
(C4 0.05, A#3 0.08 ms). Through the body, the radiated top:

| note | model's pulse | its fall and edge swapped for Iowa mf's | Iowa mf's pulse | model today / Iowa mf |
|---|---|---|---|---|
| A#3 | -21.2 | -37.1 | -42.4 | -22.2 / -45.6 |
| C4 | -20.0 | -37.7 | -38.8 | -20.3 / -37.4 |
| D4 | -23.9 | -34.5 | -33.8 | -26.8 / -31.8 |
| E4 | -23.1 | -37.6 | -37.8 | -18.6 / -38.5 |
| G4 | -19.8 | -26.2 | -24.0 | -20.6 / -33.1 |

On A#3-E4 the closing edge alone takes the model to the player. G4's flow isn't this pulse (misfit 8.5 dB).

**The user's ear (2026-12-04):** `As3_6_body_model_pulse_iowa_fall` "sounds much better, not kazoo like at all
any more". Next: `docs/woodwind/OBOE_EMITTER_HANDOFF.md`.

Listening, `listen/` (frozen periodic tones, -20 LUFS: they differ only in their emitter or body):
- `<note>_1_emitter_alone_model`, `_2_..._iowa_mf`, `_3_..._phil_mf`: the reed's flow alone, radiated into
  free air (its derivative): what each reed "sounds like" without the oboe.
- `_4_body_model_pulse`: the model's fitted pulse through the main oboe's body.
- `_5_body_model_pulse_iowa_edge`: the same with Iowa's softening ta only.
- `_6_body_model_pulse_iowa_fall`: the same with Iowa's fall and softening.
- `_7_body_iowa_mf_pulse`: Iowa's fitted pulse through the body.
- `_8_model_today_mf` (the real render), `_mf_z_iowa`, `_mf_z_philharmonia`.

## Caveats

- The players' flows assume our body is right. Where it isn't (Fable's lead: its 1.5-2.6 kHz peaks 5-9 dB
  over a measured YOB-441), the flow absorbs the error.
- The waveforms depend on H's phases too (the mic's place is a time shift only; its polarity is assumed).
  The four sources' common shape says the phases are sensible.
- The flows' mean and absolute scale are not recoverable from a recording (a flow's DC doesn't radiate), so
  whether the real reed shuts fully can't be read off; the smooth minimum can.
