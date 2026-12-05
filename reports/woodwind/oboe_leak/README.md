# The reed's leak, probed (2026-12-05)

From `docs/woodwind/OBOE_LEAK_HANDOFF.md` (on `spike/reed-deep`), step 1. Probes only: nothing in
`double_reed.py`, the instrument or its config changes; branch `oboe-leak` from main, uncommitted.

## The hook

`scripts/woodwind/oboe_reed_edge.py`, `lk:share`: a constant area `share x S0` (S0 = p_M / k_s, the cell's
slit at rest, per sample) in parallel with the slit, in the flow line only: `q = (se + S_lk) sqrt(2 dp / rho)`,
the staple's recovery on the total. Never in the reed's force or contact, nor in `out["reed"]` (the slit alone,
so `shut` still reads). A tongue on the tip seals it (x (1 - tongue), as `double_reed.side_area`); not ramped by
`@t0-t1`. Every hook off = the reference to the last bit: `check --notes A#3 C4 D4 E4`, max |diff| 0.

Source: Almeida, Vergez & Causse 2007, Sec. III / Fig. 13 (`data/datasheets/almeida_2007_fig13.csv`; no lips):
the shut reed passes ~9 % of its peak flow, ~0.10 mm^2 = ~0.03 x the bare reed's S0. The 0.01-0.05 bracket for
the lips: provisional, model knowledge (no lipped reed's leak is measured). In the playing reed (`floor` below)
lk 0.03 gives a floor of 10-12 % of the played peak, the measured reed's share:

| note | lk | floor while shut, ml/s | share of peak |
|---|---|---|---|
| A#3 (S0 2.45 mm^2) | 0.01 / 0.03 / 0.05 | 5.2 / 15.1 / 24.6 | 0.037 / 0.105 / 0.167 |
| E4 (S0 1.25 mm^2) | 0.01 / 0.03 / 0.05 | 2.1 / 6.2 / 10.1 | 0.043 / 0.124 / 0.196 |

Cost: ~9 s a run (one core), the 96-run screen 3.5 min on 12 workers.

## The screen (`screen.json`, `screen.log`)

Held mf notes, tongued, 3 seeds; settled variants moved at 0.20-0.45 s (as `oboe_edge/s4_settled.json`), scored
from 0.70 s. Medians over the seeds (the range where they spread). `table --src ../oboe_leak/screen.json`
prints it whole. The players: `../oboe_edge/references.json`.

| note | variant | speaks | cents | flow h1 dB | top dB | fall ms | steepest | near_min |
|---|---|---|---|---|---|---|---|---|
| A#3 | Iowa mf / Phil mf | | | | -45.7 / -53.0 | 0.39 / 0.28 | 16 / 7 | 0.021 / 0.039 |
| | today | 3/3 | -30 | 33.0 | -22.2 | 0.076 | 50 | 0.035 |
| | lk 0.01 / 0.03 / 0.05 | 3/3 | -30 / -30 / -31 | 32.8 / 32.5 / 32.3 | -22.2 / -21.9 / -21.6 | 0.067 / 0.057 / 0.049 | 50 / 49 / 48 | 0.035 / 0.033 / 0.049 |
| | settled (ks 3.0, pm 0.8, dm 2) | 3/3 | +16 | 19.5 | -39.8 | 0.23 | 13 | 0.064 |
| | settled + lk 0.01 | 3/3 | +14 | 19.1 | **-44.7** | 0.20 (0.19-0.27) | 12 | 0.055 |
| | settled + lk 0.03 / 0.05 | **0/3** | | | | | | |
| C4 | Iowa mf / Phil mf | | | | -37.3 / -44.7 | 0.21 / 0.29 | 11 / 9 | 0.033 / 0.064 |
| | today | 3/3 | -2 | 27.7 | -20.3 | 0.046 | 45 | 0.115 |
| | lk 0.01 / 0.03 / 0.05 | 3/3 | -3 / -5 / -7 | 27.6 / 27.4 / 27.2 | -20.4 / -20.8 / -21.0 | 0.044 / 0.046 / 0.044 | 44 / 42 / 40 | 0.115 / 0.109 / **0.062** |
| | settled (ks 2.2, pm 1.3) | 3/3 | +8 | 20.1 | -26.8 | 0.26 | 23 | 0.043 |
| | settled + lk 0.01 / 0.03 | 3/3 | +6 / +3 | 19.8 / 19.5 | -27.7 / **-30.3** | 0.27 / 0.25 | 21 / 19 | 0.041 / 0.035 |
| | settled + lk 0.05 | **0/3** | | | | | | |
| D4 | Iowa mf / Phil mf | | | | -32.5 / -46.7 | 0.17 / 0.20 | 13 / 14 | 0.039 / 0.037 |
| | today | 3/3 | -3 | 23.3 | -26.8 | 0.097 | 32 | 0.111 |
| | lk 0.01 / 0.03 / 0.05 | 3/3 | -4 / -6 / -8 | 23.1 / 22.7 / 22.3 | -26.8 / -26.6 / -26.3 | 0.18 (0.10-0.18) / 0.092 / 0.088 | 32 / 30 / 29 | 0.109 / 0.078 / **0.037** |
| | settled (ks 1.5, dm 4, fr 1.25) | 3/3 | -1 | 18.6 | -27.3 | 0.32 (0.21-0.32) | 19 | 0.066 |
| | settled + lk 0.01 / 0.03 | 3/3 | -2 / -5 | 18.3 / 17.7 | -27.4 / -28.6 | 0.20 / 0.16 | 18 / 16 | 0.061 / 0.047 |
| | settled + lk 0.05 | **0/3** | | | | | | |
| E4 | Iowa mf / Phil mf | | | | -39.1 / -45.9 | 0.20 / 0.21 | 14 / 12 | 0.023 / 0.029 |
| | today | 3/3 | +7 | 22.1 | -18.6 | 0.133 | 33 | 0.137 |
| | lk 0.01 / 0.03 / 0.05 | 3/3 | +6 / +6 / +6 | 21.8 / 21.2 / 20.6 | -19.0 / -19.7 / -20.7 | 0.137 / 0.139 / 0.144 | 33 / 31 / 30 | 0.135 / 0.131 / **0.055** |
| | settled (ks 1.5, dm 4) | 3/3 | -2 | 18.6 | -39.0 | 0.24 | 17 | 0.084 |
| | settled + lk 0.01 / 0.03 | 3/3 | -2 / -4 | 18.3 / 17.5 | -38.2 / -37.4 | 0.22 / 0.18 | 16 / 14 | 0.080 / 0.061 |
| | settled + lk 0.05 | 3/3 (unsteady) | -7 | 12.0 | -43.8 | 0.21 | 12 | 0.033; coherence 0.57, voiced 0.69 |

The describer reads every note that speaks "note" / "onset" only (no squeak, octave, warble, in-between).

## What it says

1. **The leak doesn't touch the edge on today's cell.** The fall stays 0.04-0.14 ms (A#3 even shortens,
   0.076 -> 0.049), the steepest fall 30-50 against the players' 7-16, the top moves 0-2 dB (A#3 0.6 dB
   *brighter* at 0.05; E4 2.1 dB darker). The flow still holds the tube's demand until the slit is almost shut,
   then drops from its peak to the leak's floor in a few samples: a floor under the fold, not a slope through it.
   The level falls 0.3-1.5 dB (flow h1) and the pitch 1-6 c flat, growing with the leak.
2. **It does pass one check against reality: the flat bottom.** Today's C4, D4 and E4 sit shut for 11-14 % of the
   period (`near_min` 0.111-0.137, the players 0.023-0.064); with lk 0.05 the shut stretch rises with the staple's
   pressure instead of lying flat, and `near_min` lands in the players' band on all three (0.062 / 0.037 / 0.055).
   lk 0.03, the measured reed's value, gets D4 partway (0.078) and C4 / E4 barely. A#3 was already in the band.
   Fidelity of the minimum's shape, like the squeeze film (`oboe_edge` option 3), not the kazoo.
3. **On the settled cell the leak is a cost.** The leak is a positive conductance in parallel with the reed's
   negative one (at x = dp / p_M = 0.5 it cancels ~2 x share of the slit's slope), so it lowers the loop's gain.
   The settled cells sit near their threshold (the frontier's edge): with lk 0.05 all four stop (E4 limps,
   coherence 0.57), with lk 0.03 A#3 stops too. Each speaks on the attack cell and dies 0.2-0.8 s after the move
   (`A#3 lk 0.03`: -8 dB at 0.2 s, -49 dB by 0.9 s). The settled cells have under ~10 % of gain in hand: a margin
   warning for step 2's robustness rule (the grid's neighbours, the breath -5 %).
4. **A small leak on the settled cell darkens the lowest two.** settled + lk 0.01 on A#3: top -39.8 -> -44.7 dB
   (Iowa -45.7), fall 0.23 -> 0.20, flow h1 -0.4 dB; settled + lk 0.03 on C4: -26.8 -> -30.3 (Iowa -37.3), 5 c
   nearer the note. On D4 / E4 it does nothing useful (D4's fall shortens, E4 0.8 dB brighter). 0.01 x the
   settled S0 is 0.0065 mm^2 on A#3, 1/15 of the bare reed's leak: a lip that seals most of it. Untested for
   robustness (these are three seeds of one held note each).

## Listening (`listen/`, whole notes and one phrase, -20 LUFS, dry)

- `<note>_0_today`, `_1_leak_0.05`, `_2_settled`, `_3_settled_leak_0.01`, `_mf_z_iowa`, `_mf_z_philharmonia`
  for A#3 (`As3`), C4, D4, E4. The settled files move at 0.20-0.45 s (the probe's move, which the user heard
  as janky before; step 2 moves it with the tongue).
- `phrase_0_today`, `phrase_1_leak_0.03`, `phrase_2_leak_0.05`: A#3 C4 D4 E4 tongued, then E4 D4 C4 A#3
  slurred (`LOW_PHRASE`, `phrase` command); the describer: every note "note" / "onset".

## Options (the user's call, by ear)

1. **No leak.** The edge and the kazoo are unchanged by it; the settled embouchure (step 2) as approved.
2. **The leak as fidelity, at the measured reed's value (lk 0.03) on today's cells only** (the flat bottom
   toward the players'; ~1 dB quieter, 1-5 c flat) as a reduced law in `double_reed.py`: both engines and Rust
   within 1e-9, the oboe's caches re-fit (minutes to ~40 min). It fights the settled cells (point 3), so with
   step 2 it would need the lips to seal it as they pinch (a leak share that falls with the pinch:
   provisional, unmeasured), or the settled cells re-searched with the leak in.
3. **A small leak inside the settled cell (lk 0.01 on A#3 / C4)** as part of step 2's search rather than a
   separate law: darker A#3 / C4 at no level cost, but less margin.

Recommended: 1 for step 2 now, with the leak kept as a probe hook; revisit 2 if the ear prefers the leak's
phrase, since the measured reed has it.
