# The bassoon reed's corners against the measured reed (2026-12-07)

The task: docs/woodwind/BASSOON_REED_CORNERS_HANDOFF.md, step 1 (the measured edges) and the
first rounding probe. **Result: the measured reed's corners are no rounder than ours.** The
brightness is made between the reed and the microphone.

## The measured edges

- **Shimizu, Naoi & Idogawa 1989 shows no reed opening.** p. 277: "y(t) is not shown in this
  paper because its shape is very similar, except details, to that of p(t)". Its figures are p(t),
  10 ms/div. The bassoon's B1-1 traces come from a pressure gauge flat only to ~600 Hz, the cone's
  from an uncorrected probe microphone. Its edges aren't the measured edges the handoff hoped for.
- **Ishibashi & Idogawa 1985** (Shimizu's ref. 2, in Japanese) has the data:
  - the reed's opening at 2 mm from the tip, optical (< 5 µs, flat 10 Hz-20 kHz), beside the
    corrected bocal-entrance pressure, G2 loud and soft (Fig. 8);
  - the opening's and the pressure's spectra at C2 and E2 (Fig. 12).
  - Digitized: `scripts/woodwind/digitize_ishibashi_1985.py` ->
    `data/datasheets/ishibashi_1985_fig8_fig12.csv` (+ provenance, data test).
  - The text: low notes keep the reed near fully open for most of the period, and it shuts in a
    short triangular pulse. "From soft to loud the waveform's character does not change; the
    amplitude grows." Their soft is only 3-5 dB under loud.

## Ours against it

`scripts/woodwind/bassoon_corners.py` measures both traces the same way. The trace is normalized
per period as Fig. 8 is: v = 1 - S / S_max, so v = 1 is shut and v = 0 is the period's widest
opening. S / S0 is the tip height's proportion in Grothe's S = 2/3 w h.

**G2's closing pulse** (ms; Ishibashi per pulse and stroke; the loud falling flank's two strokes
part, 0.14 / 0.60):

| | close (½ -> 10 % open) | open (10 % -> ½) | foot (v 0.3 -> 0.5) | w50 | w90 (near shut) |
|---|---|---|---|---|---|
| Ishibashi loud | 0.24-0.26 | 0.14 / 0.60 | 0.27-0.30 | 1.47 | 0.60 / 1.08 |
| Ishibashi soft | 0.42-0.45 | 0.26 | 0.30-0.32 | 1.29-1.34 | 0.61-0.63 |
| ours pp | 0.37 | 0.24 | 0.48 | 2.31 | 1.70 |
| ours mf (2 pulses/period, -74 c) | 0.33 | 0.18 | 0.68 | 1.55 | 1.06 |
| ours ff (2 pulses/period, -78 c) | 0.26 | 0.16 | 0.81 | 1.55 | 1.13 |

- The edges match the measured reed: the closing's last half takes 0.26-0.37 ms (measured
  0.24-0.45), the reopening 0.16-0.24 (0.14-0.60).
- Ours is shut longer: w90 1.1-1.7 ms against 0.6-1.1. G2 is our weakest low note (flat, two
  pulses at mf / ff).

**The opening's spectrum** (harmonic levels re the strongest, band means, ours minus Fig. 12, dB):

| | 0.5-1 | 1-2 | 2-3 | 3-4 kHz |
|---|---|---|---|---|
| C2 pp / mf / ff | +1 / +2 / +2 | +10 / +16 / +19 | 0 / +7 / +5 | -3 / -1 / +1 |
| E2 pp / mf / ff | 0 / 0 / 0 | -2 / +3 / +6 | +2 / +4 / +5 | +5 / +6 / +7 |

E2 lies on the measured curve at every dynamic (`fig12_vs_base.png`). C2 has ~10-19 dB too much at
1-2 kHz, where the measured C2 has a dip. The reed's motion is not where 13-17 dB of excess
brightness can hide.

**The pressure at Ishibashi's probe** (`simulate(probe_x_m=0.035)`, 35 mm from the tip; ours minus
Fig. 12): -4..-13 dB at 0.5-2 kHz, -10..-28 dB at 2-4 kHz. **Our internal pressure is darker than
the measured one.** Caveat: their probe tube (1.25 x 202.5 mm) loses heavily above ~2 kHz, and its
correction raises the noise too.

## Probe (a): `smooth_s`, the area's rounding near closure

| smooth_s | radiated > 1 kHz re whole, C2 / E2 pp | G2 whole (pp/mf/ff) | C2 opening 1-2 / 3-4 kHz vs Ishibashi |
|---|---|---|---|
| 0 (main) | -13.7 / -13.9 | 3/3 | +10 / -3 |
| 0.1 | -14.7 / -13.6 | 1/3 | +9 / -4 |
| 0.4 | -16.3 / -14.7 | 0/3 | +4 / -10 |
| TinySOL pp | (C2 none) / -26.0 | | |

Rounding the area enough to cost G2 every dynamic darkens the radiated sound by 0.4-2.6 dB, against
the 12-17 dB wanted. It also pushes the opening under the measured one at 3-4 kHz. Not adopted;
the switch stays at 0.

## Where the brightness is made

Ours, from the internal pressure (35 mm) to the radiated sound: the radiated spectrum's shape sits
**+2..+16 dB above** the internal pressure's from 1 to 4 kHz (C2 / E2, every dynamic). The real
radiated sound against the real internal pressure (TinySOL against Ishibashi: different
instruments, a rough bar) sits **-7..-34 dB below** it. At 1-2 kHz, where the probe is still
trustworthy, the gap is ~15-25 dB. The excess is in the passive path from the reed to the room,
which is linear and independent of the reed. Candidates, none tested here:
- the closed holes' chimneys (Petersen 2021's region of rejection; on, they took 4 kHz from +16 to
  +1 dB re TinySOL, and the user heard them worse);
- the wall loss above the fitted range (`GROTHE_WALL` is fitted to peaks under ~400 Hz);
- the radiation model (monopoles abeam at 1 m) against a recording microphone.

A measured reed-to-room transfer would settle it: Grothe & Amengual Garí, Acta Acustica united
with Acustica, Dec. 2019 (cited in Grothe, Amengual Garí & Baskind, DAGA 2021). Not in the cache.

## For the oboe

What carries over: the method (`bassoon_corners.edges` on S / S_max per period, and the opening's
harmonic spectrum) and the order of checks: compare the reed's motion with a measured motion
first, then the passive path's transfer. The oboe's hand of God differs. There, Iowa's opening put
into our loop gave Iowa's tone, so the oboe's fault was its reed's closing; here the bassoon's
opening already matches. No oboe file was touched.

## Files

- `run_2026-12-07.txt`: the runs below, as printed.
- `base.json`, `wall.json`, `smooth0.1.json`, `smooth0.4.json`: per note and dynamic, the edges, the
  harmonic levels of the opening, the pressure at 35 mm and the radiated sound.
- `fig12_vs_base.png`, `digitize/` (overlays): git-ignored.
- Code: `scripts/woodwind/bassoon_corners.py`, `scripts/woodwind/digitize_ishibashi_1985.py`,
  `bassoon_b3.play(full=True)`, `bassoon_reed.simulate(probe_x_m=...)` (defaults unchanged).
