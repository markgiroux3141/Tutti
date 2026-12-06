# The hand of God: can our oboe sound like Iowa at all, and where does it fail? (2026-12-05)

After R1's shallow reed did almost nothing by ear (most notes squeaked or warbled at the darkest setting), the user
asked to break physics completely: replicate the real tone by any means, then work backwards. Probes only.
Nothing in the engine, the instrument or its config changed. The script is
[scripts/woodwind/oboe_god.py](../../../../scripts/woodwind/oboe_god.py), and its hooks (`GOD_Q`, `GOD_S`,
`GOD_PUPPET`, a `player` pass-through) are in `oboe_reed_edge.py`. With everything off, the hooked engine is still
bit for bit (`oboe_reed_edge.py check`).

All runs are held notes at mf (2.1 s) on the Python reference. The top is the 4-16 kHz share on the held second,
by the measure the players are scored with. The notes are A#3, B3, C4, D4, E4 and F4.

## The answer: it is the reed's motion, and specifically how it closes

| level | what is forced | A#3 | B3 | C4 | D4 | E4 | F4 |
|---|---|---|---|---|---|---|---|
| Iowa mf | (the target) | -45.8 | -42.5 | -37.7 | -32.7 | -39.3 | -41.3 |
| today | nothing | -22.2 | -24.5 | -20.3 | -26.8 | -18.6 | -13.9 |
| **L1** | Iowa's flow, by hand: no reed, no flow law | **-46.4** | **-42.1** | **-38.1** | **-33.5** | **-39.0** | **-40.7** |
| **L3** | Iowa's *opening*, clocked by our own bore; flow law live, closed loop | **-49.1** | **-32.5** | **-37.9** | **-34.0** | **-37.8** | **-34.4** |
| L3 control | today's own opening through the same machinery | -22.5 | -24.5 | -20.6 | -27.0 | -19.1 | -14.0 |
| L3 size only | today's opening shape, shrunk to Iowa's mean | -21.4 | -26.4 | -23.5 | -32.9 | -22.6 | -21.9 |
| L3 shape only | Iowa's opening shape at today's mean | -32.4 | -36.3 | -31.3 (-51 c) | -23.4 squeak | -27.9 | -30.3 warble |
| physics | a reed fitted to Iowa's opening, in the real engine | -23.9 | -23.1 | -15.0 | octave | -16.6 warble | -26.2 |
| physics + player | the fitted reed, breath steered to hold Iowa's pressure swing | -25.1 | -21.8 | -15.3 | -28.1 warble | -13.8 | -27.4 squeak |

The L3 row is at the largest feasible flow amplitude: x0.7 on A#3, x1 on B3 and E4, x0.5 on C4, D4 and F4. L3 is
in tune (-10 to +12 c) and steady, and the describer reads a clean note (F4: one "transient").

- **The tube, the radiation and the Bernoulli flow law are not the problem.**
  - L1: Iowa's flow (inverted through our body, frame by frame) played into our time-domain oboe gives Iowa's top
    within 1 dB on every note. Philharmonia's does the same within 1-3 dB.
  - L3: with Iowa's opening waveform, our closed loop sounds like Iowa. The bore's pressure sets the timing and
    the pitch, and the flow law runs live. The control row shows the puppet machinery itself adds nothing (within
    0.5 dB of today).
- **What the real opening looks like** (L2: the opening the engine's flow law needs to pass Iowa's flow,
  [periods_*.png](.)).
  - Iowa's reed lives nearly closed. Its opening averages 0.1-0.25 of our rest opening S0 (B3 0.45), and is shut
    3-11 % of the cycle. It closes and reopens gently, with brief peaks (0.3-2 S0, the 99th percentile).
  - Today's averages 0.46-0.72 S0 and slams shut for 10-15 % of the cycle. The pressure across it spikes to
    18-32 kPa where Iowa's swings 7-15 kPa.
  - Then it rebounds and rings at its own resonance (the ripples after the reopening).
- **Shape matters more than size.** Today's shape shrunk to Iowa's size gains only 0-9 dB. Iowa's shape at
  today's size gains 9-16 dB, with some pitch and stability trouble. Both together give the whole way.

## Working backwards (first pass)

- **A linear reed fitted to Iowa's opening** (`oboe_god.py fit`).
  - The fit checks out on today's reed: it recovers stiffness, rest opening and closing pressure within ~20 %,
    and resonance within 10 % (misfit 1-5 %).
  - Fitted to Iowa (misfit 7-15 %), the player's reed has its closing pressure p_M at 4-7 kPa instead of 13
    (F4: 11 instead of 16). So the mouth pressure is 60-95 % of p_M, against ~30 % today.
  - It is mostly quasi-static: overdamped, or with its resonance at 4-10 kHz. [reed_fit.json](reed_fit.json)
- **Put back into the real engine, that reed fails** (`physical`). It still slams, now for 18-38 % of the cycle,
  and the top stays where today's is. A self-oscillating reed blown near its closing pressure keeps growing until
  it hits the stop.
- **Holding the swing at Iowa's size doesn't fix it either** (`governed`: a player who steers the breath every
  5 ms).
  - Today's reed has no stable small-swing state: it warbles and breaks first.
  - The fitted reed holds Iowa's swing but still slams, and the top doesn't move.
- **So the missing physics is in the closing itself.** The real reed approaches closure gently whatever its
  amplitude. Ours is pulled shut: the flow law's fold near closure, with nothing in the reed that resists more
  as the slit narrows. That agrees with every earlier probe of the edge. The difference now: there is a measured
  target opening per note, and the proof that hitting it gives the real tone.

## Listening (`listen/`, -20 LUFS, dry, gitignored)

Per note (`As3_`, `B3_`, `C4_`, `D4_`, `E4_`, `F4_`):

| file | what |
|---|---|
| `a_today` | today's main oboe |
| `b_L1_iowa_mf_flow`, `c_L1_phil_mf_flow` | the players' flow forced into our oboe (frozen-ish: their own wobble) |
| `d_L3_iowa_opening_closed_loop` | **our oboe with Iowa's opening, closed loop** (attack is today's, the opening takes over 0.2-0.45 s) |
| `f_L3_control_today_shape`, `f_L3_size_only`, `f_L3_shape_only` | the size vs shape split |
| `g_fit_all` | the fitted reed in the real engine (physics) |
| `k_gov_today_reed`, `l_gov_fit_all` | with the player holding Iowa's swing |
| `mf_z_iowa`, `mf_z_philharmonia` | the players |

Suggested order: `a_today` → `d_L3_iowa_opening_closed_loop` → `mf_z_iowa`, on E4 and A#3 first.

## Caveats

- **The players' absolute level is unknown.** Their flow's amplitude was swept x1, 0.7 and 0.5. Only the
  amplitudes that never need flow against the pressure close the loop cleanly; the others blow up bright.
- **The mean flow is an assumption** (the minimum just touches 0, as in `oboe_emitter`).
- **Philharmonia's inverted flow needs flow against the pressure at almost every amplitude.** Its puppet jumps
  octaves. The hall probably scrambles the phases the inversion relies on, so Iowa's is the shape used.
- **The hand-of-God clock is a causal band-pass at the note's fundamental** on the staple's pressure: God knows
  the note.
- **Values:** the flow gains, the clock's Q (2) and the governor's rate are `design: chosen`. Everything else is
  the main oboe's.
