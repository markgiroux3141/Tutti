# The behavioural reed (2026-12-06): built, heard, falsified

From [docs/woodwind/OBOE_BEHAVIOUR_HANDOFF.md](../../../../docs/woodwind/OBOE_BEHAVIOUR_HANDOFF.md). The oboe's
physical reed hadn't come together, so the idea was to build the real reed's behaviour directly: a function that
drives the opening, in the closed loop with our real tube, flow law and radiation (the hand-of-God puppet made into
an instrument), aimed at Mozart's K. 314.

**Verdict (the user's ear, 2026-12-06):** the behavioural reed playing K. 314 sounds "incredibly fake and
synthesized"; today's physical oboe, though too bright, with broken notes and closer to an English horn, "sounds like
a much more realistic instrument". **The approach is falsified as an instrument.** A prescribed opening, however well
measured, loses what makes the sound real; the reed has to be physical. What it left behind is a measurement of what
the real reed does (B4 below), which is the target for the physical reed:
[docs/woodwind/OBOE_REED_RESPONSE_PLAN.md](../../../../docs/woodwind/OBOE_REED_RESPONSE_PLAN.md).

Script: [scripts/woodwind/oboe_behaviour.py](../../../../scripts/woodwind/oboe_behaviour.py) (subcommands `spec`,
`baseline`, `why`, `invert`, `rules`, `pfit`, `decide`, `listen_b1`, `lock`, `k314`, `response`). Probes only:
nothing in the engine, the instrument or its config changed. The listening files are in the gitignored `listen/`.

## B0. The spec, which is also the score (`spec.json`, `baseline_today.json`)

From Iowa MIS (Howarth S5, anechoic, one gain per octave's take) and Philharmonia, Bb3-D6 at pp / mf / ff. Per held
note: the band shares (0-1, 1-2, 2-4, 4-8, 8-16 kHz), the centroid, the formant (the strongest harmonic), h1, the
4-16 kHz top, the pitch, the attack's windows; across dynamics the level steps; across a phrase the evenness (Iowa's
chromatic residual). Iowa's notes are cut by pitch (an order-based cut misassigned pp C4-B4).

- **The score:** each measure inside the players' bracket [min(Iowa, Phil), max(Iowa, Phil)] widened by a floor
  (`FLOORS`: centroid 0.1 oct, formant 0.15 oct, h1 2 dB, bands 1.5-2 dB, top 2 dB); in tune within 20 c; the
  describer's words "note"; level steps within 3 dB of the bracket. The floors and tolerances are `design: chosen`.
- **Today's oboe passes 421 of 767 checks.**

## B1. The real reed's behaviour as numbers (`why.json`, `inversion.json`, `decide_*.json`)

- **Why G4 and C5 failed under the puppet:** G4's gain was infeasible (the opening needed flow against the
  pressure); C5's clock (a band-pass at Q 2) passed the staple's second harmonic, so it went unpitched. Q 4 holds
  the range (`CLOCK_Q`).
- **The inversion over the range:** for every note and dynamic Iowa covers (86 cells; C#4 pp is missing), Iowa's
  flow through our body (L1), the opening that flow needs from the flow law (L2), at 0.7 of the largest feasible gain
  (the players' absolute level is unknown), then the puppet playing that opening in our closed loop (L3).
- **Each note on its own opening ("own") passes 708 of 774 checks**, Iowa's top within ~1 dB, in tune. Failures that
  remain: G5 mf (the twelfth), F#5 mf/ff (unpitched), F5 mf (-26 c), D4 mf (squeak), G#4 mf (in between); warbles on
  C#4 mf, G#4 ff, A4 mf/ff, B4 ff, B5 mf/ff, C#6 ff.
- **Smooth rules over notes don't hold.** The opening carries the formant itself (1.2-1.6 kHz at mf / ff), but a
  spectral envelope fitted across notes ("rule") passes 501, the rule with each note's own phase ("hybrid") 537, a
  pulse-and-ring basis 473 / 518: bright low notes and pitch off by 10-30 c. **By ear (the user):** only "own" was
  usable; the others had "weird frequency issues".

## B2. The behavioural reed (`lock.json`)

`BehaviouralReed`: a phase oscillator softly locked to the staple's pressure (a first-order PLL, `K_LOCK` 0.08 x
the free frequency), drawing each note's own opening (interpolated in the dynamic over pp / mf / ff; the cells that
failed, `OWN_DROP`, filled from the same note's other dynamics or the neighbours, tagged provisional), the tongue
shutting it, the swing growing over 30 ms after the tongue (`ONSET_S`), and on slurs the free frequency gliding over
20 ms (`double_reed.EMBOUCHURE_S`).

- **The pitch is mostly the oscillator's.** Detuning the free frequency 25 c moves the played pitch 14-25 c at K 0.04-
  0.08; at K 0.16 the tube pulls harder (E4 -25 -> -8 c) but drags A5 26 c sharp. K 0.08 kept: E4 +6, C5 +4, A5 +16 c,
  9 / 9 checks each.

## B3, cut short by the user: the three K. 314 passages (`k314.json`, `listen/B3/`)

The same player (fingers, tongue, breath, the phrase arc, vibrato; seed 1). In tune = within 20 c, every note over
80 ms (a harmonic-sum pitch, an octave below to a twelfth above).

| passage | today's oboe | behavioural reed |
|---|---|---|
| bars 39-47 | 55 / 63 | 56 / 63 |
| bars 32-47 | 67 / 78 | 68 / 78 |
| bars 82-90 | 41 / 52 | 46 / 52 |

- The behavioural reed never cracks; its misses are all G5, 20-25 c sharp (its mf cell was a fill).
- Today's oboe cracks four times: D5 down an octave (bar 32's trill, bar 88's run), F5 +8 semitones, F#5 +7
  semitones; and B4, G5, C6, D6 sit 20-30 c off.
- **Heard: the behavioural reed is fake and synthesized; today's is the realistic instrument.** The screen's numbers
  favoured the behavioural reed; the ear overruled them. One more case where a score of held-note measures can't
  see realism.

**Why, as read here:** the behavioural reed repeats one opening shape every cycle, its pitch comes from an
oscillator, and it doesn't answer the pressure within the cycle. A real reed's opening is a response to the pressure
it sits in, cycle by cycle, so the tube, the breath and the reed keep reshaping each other. That coupling is the
realism; a held note can hide its absence (the "own" files), a phrase can't.

## B4. What it taught: the real reed's response (`response.json`, `reed_response.png`)

Per inverted cell, one period of the opening the air sees, S, and of the drop across the reed, dp = mouth - staple,
both on the clock's phase; per harmonic, H = S_k / dp_k, the opening per unit drop. Pooled in bands of absolute
frequency (median, dB re 1 mm^2/kPa; the phase: 180 deg means the opening shuts as the drop rises). Today's reed
folded the same way, held mf (14 notes A#3-D6).

| band (Hz) | real, all 86 cells: \|H\| (IQR) / phase | real, mf: S_k re S_1 | today, mf: \|H\| / phase | today, mf: S_k re S_1 |
|---|---|---|---|---|
| 200-400 | -24.9 (3.1) / 146 | 0.0 | -25.6 / 180 | 0.0 |
| 400-700 | -28.3 (4.1) / 153 | 0.0 | -24.5 / 175 | 0.0 |
| 700-1000 | -27.7 (2.8) / 146 | 0.0 | -23.5 / 168 | -0.4 |
| 1000-1300 | -26.0 (5.6) / 166 | -0.3 | -23.2 / 153 | 0.0 |
| 1300-1700 | -23.6 (4.5) / 163 | **+5.8** | -20.3 / **108** | **-6.2** |
| 1700-2200 | -14.0 (10.4) / incoherent | -6.4 | -15.2 / incoherent | -8.6 |
| 2200-3000 | -9.6 (10.2) / incoherent | -10.8 | -13.4 / incoherent | -15.6 |
| 3000-4500 | -14.6 (9.9) / incoherent | -22.7 | -23.1 / incoherent | -30.8 |

- **Below ~1.7 kHz the real reed is one flat compliance**, about -26 dB re 1 mm^2/kPa (0.05 mm^2/kPa), the same on
  every note and dynamic within 3-5 dB, **lagging the drop by ~15-35 deg** (the lag shrinks with frequency). No
  resonance in that band. Above it, the phase is incoherent: the opening's harmonics there come from the closure (a
  nonlinearity), not from a linear response.
- **Today's reed has the same compliance within ~4 dB but no lag, and a resonance's phase turn at 1.3-2.2 kHz**
  (its per-note resonances are 1.4-3.2 kHz at Q ~3).
- **The formant is missing in today's opening, by 12 dB at mf** (1.3-1.7 kHz re h1: +5.8 real, -6.2 today). Today's
  opening is *weaker* than the real one above 1.7 kHz, so today's 2-8 kHz excess in the sound (+8-15 dB over the
  players) isn't in the opening's harmonics; it comes with the larger drop swing and the slam (the closing
  report's "today's drop swings 2-3x the target's").
- **The operating point differs.** The real reed works nearly shut: mean opening 0.06-0.22 of today's S0 (peak
  0.15-0.47, shut 6-20 % of the period, closing over 0.3-0.7 ms; per register in the table below). Today's works at
  0.23-0.72 (peak 0.64-1.48). Extrapolating the real reed's compliance from its mean opening and mean drop, it would
  shut at ~7-8 kPa: the main slit is already pressed nearly shut by the breath, and the flow passes a stiff remainder
  (the closing report's two-slit fit: 0.2-0.6 mm^2 closing at 7.5-15 kPa). Today's p_M is 13 kPa.
- **Robustness of these numbers:** H is a ratio of two quantities that both scale with the unknown gain, so it is
  nearly independent of it; the mean opening is not (it is at 0.7 of the largest feasible gain, so roughly an upper
  bound). Folding on the clock averages over cycles, which smooths sharp corners alike in both columns.

The inverted openings by register (op gain, median; `inversion.json`):

| | mean / peak (x S0) | shut | closing 80 -> 10 % (ms) | reopening 10 -> 80 % (ms) | mean drop (kPa) |
|---|---|---|---|---|---|
| mf Bb3-E4 | 0.13 / 0.30 | 0.06 | 0.69 | 1.80 | 3.9 |
| mf F4-B4 | 0.09 / 0.31 | 0.08 | 0.32 | 1.54 | 4.4 |
| mf C5-B5 | 0.16 / 0.36 | 0.10 | 0.36 | 0.20 | 5.4 |
| mf C6-D6 | 0.19 / 0.47 | 0.11 | 0.28 | 0.31 | 6.0 |
| pp (all registers) | 0.06-0.14 / 0.15-0.33 | 0.09-0.20 | 0.33-0.66 | 0.17-1.42 | 3.3-3.6 |
| ff (all registers) | 0.11-0.22 / 0.26-0.46 | 0.06-0.10 | 0.29-0.74 | 0.38-2.54 | 4.2-7.6 |

**What the physical reed must do**, in order of how surely the data say it:
1. a compliance of ~0.05 mm^2/kPa, flat to ~1.7 kHz: no reed resonance in the playing band (stiff, not heavy; the
   closing report's heavy lips low-passed the opening and lost the formant);
2. a lag of ~15-35 deg on the drop across that band (a loss that is nearly constant with frequency: viscoelastic,
   as the lips and wet cane are, rather than a viscous damper, whose lag grows with frequency);
3. an operating point nearly shut (p_M ~7-8 kPa with the compliance kept, S0 smaller), where the closure clips
   gently rather than slams.

Today's oboe meets 1 in magnitude only. The closing probe (reports/woodwind/oboe/closing/) tried 3 at today's
resonance (the register jumped) and 3 with heavy lips (dark for the wrong reason). The reed-response plan's R1
(docs/woodwind/OBOE_REED_RESPONSE_PLAN.md) tried 1 + 3 with the resonance moved out of the band: the register still
jumps, and every variant is fundamental-heavy (h1 9-15 dB over Iowa). The lag (2) is the one feature untried.

## Caveats

- The inversion goes through our body; the tube is right per the hand of God and five measured Howarths, but the
  response inherits any error in it. One Iowa take per cell; one seed for the renders.
- The fills for the failed cells are provisional (neighbours' behaviour carried over).
- The behavioural reed's level per note is the inversion's gain guess; the phrases' evenness wasn't screened.
