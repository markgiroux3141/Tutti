# The low register's body (2026-12-05)

Step 1 of [OBOE_TOP_HANDOFF.md](../../../../docs/woodwind/OBOE_TOP_HANDOFF.md). Probes only: nothing here changes
the instrument. Script: `scripts/woodwind/oboe_low_body.py` (`td`, `fig7`, `ps`, `audit`, `engine`).

## In short

- **Added after the first report: the lowest note's tube is right.** Mamou-Mani et al. 2012 measured Bb3 on five
  Howarth S10 oboes with BIAS, in absolute units (MOhm), through a blank staple and the reed's volume. Iowa's
  oboe is a Howarth too. Our main tube, measured the same way, sits within -0.8 to +2.8 dB of their ten peaks up
  to 1.9 kHz, and 2-4 dB *under* them at 2.1-2.4 kHz. So for Bb3 the tube is not too resonant above 1.5 kHz,
  and the low register's brightness is not the tube's. The older measurements below are a 1970 relative-dB
  curve and a different fingering; this one is modern, absolute and the lowest note. See section 2a.
- **The engine plays the tube its frequency domain describes.** The time-domain bore and `input_impedance` agree
  within 0.1-0.6 dB on every peak to 3.5 kHz, and within 0.2-0.8 dB rms to 8 kHz. Nothing is lost in the time
  stepping.
- **Against the measured Strasser, our tube is too resonant at every frequency, most at the bottom.** Plitnik &
  Strong 1979 measured the very oboe whose bore and holes seeded our designed tube. On B3-G4 the model's
  peak-to-dip is +10 dB too large below 1.2 kHz, +6 dB at 1.2-2 kHz and +4.5 dB at 2-3 kHz. Twice the walls'
  loss matches all three bands.
- **Losses don't make the low register darker.** Twice the wall loss in the engine takes only about 3 dB off the
  low notes' ff top, against the 8 dB needed. It also flattens every note by 30-40 c. A#3, B3 and D4 drop to a
  near-sine at mf and ff, and G4 at mf stops: the embouchure cells were found on the less lossy tube. Every loss
  term lowers the first peaks as much as the upper ones, or more.
- **What losses can't reach.** In the measured curves the peaks at 2-3 kHz stand 15 dB under the strongest. In
  ours they stand 7.6 dB under it, with or without extra loss. That is the "too resonant above the cutoff" lead.
  Part of it is plausibly the holes' external interaction, which a 1D lattice leaves out (Lefebvre, Scavone &
  Kergomard 2013: 3-7 dB above the cutoff). Part may be the 1970 impedance head's own response, which can't be
  separated from a curve in relative dB.

## 1. The engine against its own frequency domain (`td`)

- **Method.** The time-domain probe is `double_reed.simulate`'s tube, line for line: the cells and their wall
  losses, the holes' masses, chimney losses and radiation, and the bell. The reed is replaced by a
  volume-velocity impulse at the first node, and the run lasts 1 s at 96 kHz. Z_in = P_0 / U.
- **Fingerings:** A#3-F4, plus G4 and C5 as controls.

| band | rms (TD - FD), dB, over the 10 fingerings |
|---|---|
| 0.1-1.5 kHz | 0.14-0.17 |
| 1.5-3 kHz | 0.27-0.35 |
| 3-5 kHz | 0.58-0.70 |
| 5-8 kHz | 0.57-0.84 |

- Each peak: the TD sits 0.07-0.6 dB lower than the FD, the gap growing with frequency (the scheme's extra
  smoothing), and within 0-5 c.
- Plot: [td_vs_fd.png](td_vs_fd.png). Numbers: `td_vs_fd.json`.

## 2. Against measured oboes

### 2a. Mamou-Mani et al. 2012: five Howarth S10s, Bb3, absolute (`bias`)

- **Source.** A. Mamou-Mani, D. B. Sharp, T. Meurisse and W. Ring, "Investigating the consistency of woodwind
  instrument manufacturing by comparing five nominally identical oboes", JASA 131 (1), 728-736 (2012). The
  accepted manuscript was supplied by the user:
  `cache/woodwind/sources/oboe/mamou-mani_2012_five_oboes_consistency.pdf`.
- **The measurement.** Fig. 10 (p. 23) shows Bb3 on all five oboes, 0-2.5 kHz, in MOhm. It was measured with
  BIAS through a blank staple and a 253 mm^3 volume (the reed's).
- **The peaks,** read by eye: `data/datasheets/mamou_mani_2012_fig10_peaks.csv`, about ±0.5 dB.
- **The model** is cut at the staple's top with the same 253 mm^3 in front.

| peak (Hz) | 233 | 470 | 705 | 940 | 1180 | 1410 | 1650 | 1880 | 2140 | 2390 |
|---|---|---|---|---|---|---|---|---|---|---|
| measured (MOhm) | 215 | 315 | 335 | 238 | 195 | 205 | 167 | 160 | 135 | 93 |
| main, today (dB re measured) | +2.7 | +2.8 | +1.3 | +1.5 | +1.2 | +0.1 | +0.4 | -0.8 | -4.1 | -2.4 |
| main, wall x1.5 | -0.4 | -0.2 | -1.4 | -0.6 | -0.7 | -2.0 | -1.7 | -2.9 | -5.4 | -3.5 |
| main, wall x2 | -2.4 | -2.2 | -3.3 | -2.2 | -2.2 | -3.6 | -3.3 | -4.3 | -6.3 | -4.3 |
| Strasser, today | +1.8 | +2.9 | +2.1 | +2.8 | +0.6 | -0.8 | -0.9 | -1.6 | -3.1 | -3.6 |

- **The fit.** Today's main tube is within 3 dB of five real oboes on every peak. It is a little too strong on
  the first four (+1.3 to +2.8) and a little weak above 2 kHz.
- **Extra loss.** About x1.3 on the walls would centre the first four peaks, but it takes the upper ones further
  under. A twice-lossier tube is too weak everywhere.
- **What this rules out.** The Strasser's 1970 curve (2b) asked for about x2. This modern absolute measurement
  doesn't, so 2b's sharpness is probably partly the old measurement's. For Bb3 the low register's excess top is
  not the tube.

### 2b. Plitnik & Strong 1979: the Strasser, B3-G4 (`ps`)

- **Source.** G. R. Plitnik and W. J. Strong, "Numerical method for calculating input impedances of the oboe",
  JASA 65 (3), 816-825 (1979). Web: https://physics.byu.edu/docs/publication/1526, cached as
  `cache/woodwind/sources/oboe/plitnik_strong_1979_jasa65_816.pdf`.
- **What was measured.** Benade measured the Strasser in 1970 with an impedance head, without a reed. Figs. 4-9
  show B3, C4, D4, E4, F4 and G4, 0-3 kHz, in relative dB.
- **Digitized** from the upper (Experimental) panels into `data/datasheets/plitnik_strong_1979_measured.csv`,
  with its provenance alongside. The method: the grid lines give the axes, each panel is deskewed, and per pixel
  column the line's top and bottom are read. Accuracy is about ±1 dB.
- **The dB reference is arbitrary,** so only the shape is compared:
  - **re top:** each peak re the curve's strongest peak, averaged per band;
  - **p2d:** a peak less the mean of the dips on either side, averaged per band.
- **The model** is cut at the staple's top, reed off, on the engines' grid (`fable.reeds.tube_impedance`). It is
  run on the Strasser geometry (`oboe_design.strasser()`) and on the main oboe.

The mean over the six notes, dB:

| | re top < 1.2 kHz | re top 1.2-2 kHz | re top 2-3 kHz | p2d < 1.2 kHz | p2d 1.2-2 kHz | p2d 2-3 kHz |
|---|---|---|---|---|---|---|
| **measured** | -2.1 | -9.1 | **-15.0** | **26.2** | **13.0** | **8.1** |
| Strasser model, today | -1.1 | -8.7 | -7.6 | 36.0 | 19.0 | 12.6 |
| Strasser, wall loss x2 | -1.0 | -5.9 | -4.7 | 25.4 | 13.1 | 8.2 |
| Strasser, chimney viscous x4 | -1.3 | -8.2 | -7.0 | 33.8 | 17.7 | 12.1 |
| Strasser, wall x2 + chimney x2 | -1.0 | -5.9 | -4.5 | 25.0 | 12.6 | 8.5 |
| main oboe, today | -1.2 | -7.5 | -6.7 | 35.2 | 19.5 | 15.6 |

![measured against model, re the strongest peak](plitnik_strong.png)

- **Too sharp everywhere.** The model's resonances are too sharp in every band, and the excess shrinks with
  frequency: +10 dB, +6, +4.5. The authors say the same of their own model: "peak-to-dip changes in impedance
  levels are systematically larger for the calculated than for the measured". They blame pad and finger
  compliance, the joints' sockets and tenons, and the holes' edges.
- **Twice the walls' loss matches the measured peak-to-dip in all three bands** (25.4 / 13.1 / 8.2 against
  26.2 / 13.0 / 8.1). The chimneys' viscous loss barely acts on these fingerings.
- **The slope is what losses don't fix.** Measured, the 2-3 kHz peaks fall 15 dB under the strongest; in the
  model 7.6 dB, and 4.7 with the extra loss. The cause could be:
  - the holes' external interaction;
  - the closed holes' pads;
  - the 1970 head's response with frequency (relative dB can't separate it).
- **The main oboe is like the Strasser model here,** a little sharper at 2-3 kHz (15.6 against 12.6).
- **The measured G4's first peaks sit about a semitone under the model's** (and under the paper's own calculated
  curve). That is as printed: the scan's grid gives 350 Hz.

### 2c. Almeida 2016 Fig. 7: a YOB-441, every key released (`fig7`)

| | first peak | the peaks at 1.4-2.7 kHz (dB re Z_c) |
|---|---|---|
| measured | 610 Hz, +16.6 | 1576 +5.1, 2134 +3.2, 2516 -0.3 |
| model, today | 609 Hz, +15.8 | 1539 +10.2, 2076 +9.9, 2534 +8.6 |
| wall x2 | 599 Hz, +11.5 | 1526 +6.1, 2058 +6.1, 2515 +5.3 |
| chimney viscous x4 | 598 Hz, +11.4 | 1527 +6.8, 2064 +7.2, 2526 +6.9 |
| wall x2 + chimney x2 | 595 Hz, +10.4 | 1522 +5.2, 2053 +5.5, 2512 +5.0 |
| hole outer end correction 0.6 / 0.85 b | 610 / 608 Hz, +15.8 | within 0.3-0.5 dB of today |

- **Here the first peak agrees and the upper ones don't.** Every loss that takes the upper peaks down 4-5 dB
  takes the first peak down as much, so this curve doesn't ask for more loss. Above 1.5 kHz the measured peaks
  are also irregular and placed differently. That is what a lattice above its cutoff does when the holes
  interact.
- **The Strasser geometry** gives the same picture (upper peaks +9, +9, +6).
- Plot: [fig7_variants.png](fig7_variants.png).

**Where this leaves the two measurements.**
- The Strasser (reed off, low fingerings) says the model is too lightly damped, most at the bottom.
- The YOB-441 (every key up) says the first peak is right and the upper peaks are too high.
- They are different oboes, plotted on different references (relative dB against dB re Z_c). Both say the upper
  peaks are too strong relative to the first, by 5-9 dB. No loss term inside physical ranges moves that ratio.

### Not found or walled (a research subagent's search, 2026-12-05)

- **Mamou-Mani et al. 2012:** the user fetched it (2a). It shows curves for Bb3, E5 and F6 only; Figs. 4 and 9
  scatter the first peak's spread over all 32 notes.
- **Unread:** OpenWInD's baroque-oboe overlay (e-Forum Acusticum 2020, hal-02984478).
- **Walled or not found:**
  - Backus 1974 (walled);
  - Sharp, Mamou-Mani & van Walstijn 2011 (blocked);
  - Almeida's 2006 thesis (no official copy found);
  - UNSW (no oboe database).

## 3. The loss audit

### At the playing plane, per low fingering (`audit`, dB and cents re today)

| | first peak | its pitch | f2/f1 | the 1.5-4 kHz peaks' mean |
|---|---|---|---|---|
| wall x1.5 | -2.8 to -3.0 | -14 to -21 c | within 0.006 | -0.7 to -1.7 |
| wall x2 | -4.6 to -5.0 | -29 to -40 c | within 0.009 | -2.0 to -2.4 |
| wall x3 | -6.9 to -7.4 | -66 to -76 c | within 0.014 | -1.2 to -4.7 |
| chimney viscous x4 | 0 to -1.6 | 0 to -6 c | within 0.004 | 0 to -0.6 |
| outer end correction 0.6-0.85 b | ~0 | ~0 | - | within 0.5 |

- For A#3-F4 the upper peaks hardly move with the walls' loss. Above about 1.5 kHz the radiation sets them.
- The playability gate (f2/f1, 2.007-2.03) moves by under 0.01 for x2 on A#3-E4.

### In the engine: held notes, the walls' loss scaled (`engine`; the 4-16 kHz top, dB re today; not refitted)

| | ff top (notes that play normally) | pitch | what breaks |
|---|---|---|---|
| wall x2 | -2.4 to -3.4 on C4, C#4, F4, G4; -5.7 on C5; -6.5 on E4; -10.7 on D#4 | -29 to -50 c | A#3, B3 and D4 drop to a near-sine at mf and ff (top -24 to -37 dB); G4 at mf stops |
| wall x3 | - | -40 to -65 c | most notes stop or barely speak |

- **The target was to close +8 dB on A#3-F4 at ff.** Twice the wall loss gives about 3 dB where the note still
  plays normally, and it detunes and weakens everything.
- Adopting more loss would be a model change: retune every note, and search the embouchure cells again on the
  lossier tube. A quick probe can't say what the low register's top would be after that.

### Sources for "more loss than smooth-wall theory"

These were read by the research subagent, not re-checked here; the citations are as it gave them.

| source | finding | URL |
|---|---|---|
| Boutin et al. 2017, JASA 141, 2840 | wooden pipes' attenuation re theory 0.9 (African blackwood, the oboe's wood) to 2.1 (maple), up to 2.7 polished, flat with frequency within 23 %. So the oboe's extra loss is not its bore wall. | https://www.lam.jussieu.fr/Membres/LeCarrou/Articles/A19_Boutin_AcousticDissipationWoodenPipes.pdf |
| Strong, Fletcher & Silk 1985, JASA 77, 2166 (flute) | bore-wall loss x1.3 and tone-hole wall loss x2.6 over hard-wall theory ("arbitrarily chosen") | https://physics.byu.edu/docs/publication/1521 |
| Bowen, Buys, Dart & Sharp 2019, Applied Acoustics 143 | a bass clarinet's measured peaks "up to a factor of 2 lower" than the smooth-wall calculation | https://researchonline.rcm.ac.uk/id/eprint/279/ |
| Garcia Mayén, Kergomard, Vergez et al. 2021, JASA 150, 3763 | the abstract says losses in tone holes are "significantly higher than those predicted by the theory" (full text not read) | doi:10.1121/10.0007131 |
| Lefebvre, Scavone & Kergomard 2013, Acta Acustica 99 | the holes' external interaction lowers the peaks above the cutoff; the subagent read about 3.5-7 dB off its Fig. 11 (a clarinet) | https://arxiv.org/pdf/1207.5490 |

Read together:
- an effective extra loss of about x1.5-2 is in the published range (from pads, joints, fingers and hole edges
  more than the blackwood wall);
- above the cutoff the missing hole interaction is a second, separate term.

## 4. Is a 3D model worth building?

- **Not for the bore.** It is plane-wave to well past 10 kHz.
- **For the tone-hole lattice, not yet.** The interaction it would add is published and can be written in 1D: the
  open holes' mutual radiation impedances, Lefebvre et al. 2013. That is cheaper than a 3D solve and is the next
  probe if the user wants the upper peaks pursued. It acts only where holes are open, so it barely touches A#3-C4
  (every hole shut). There the bell and the closed pads set the upper peaks.
- **The low register is decided for Bb3:** the tube agrees with five measured Howarths within 3 dB (2a).

## What this says for the top

- E found the gap to be mostly the source at mf: it moves 10 dB between mf and ff.
- Step 1 finds the tube within 3 dB of five modern measured oboes on Bb3, in absolute units (2a). The older
  measurements' disagreements (2b, 2c) are relative-dB, a 1970 head, or every key up. More loss doesn't darken
  the low ff top anyway (about -3 dB for x2, with the notes detuned).
- **The user's decision (2026-12-05): leave the tube; work on the reed** (docs/woodwind/OBOE_REED_HANDOFF.md).
  The holes' external interaction in 1D (Lefebvre et al. 2013) stays a possible later probe for the open
  fingerings' upper peaks.

## Reproduce

```sh
uv run python scripts/woodwind/oboe_low_body.py td        # ~10 s, 10 workers
uv run python scripts/woodwind/oboe_low_body.py fig7
uv run --with pymupdf python scripts/woodwind/oboe_low_body.py ps   # digitizes the cached PDF
uv run python scripts/woodwind/oboe_low_body.py audit
uv run python scripts/woodwind/oboe_low_body.py engine    # ~20 s, 12 workers
uv run python scripts/woodwind/oboe_low_body.py bias      # Bb3 against Mamou-Mani 2012 Fig. 10
```
