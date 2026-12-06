# The tone: "plucked near the end" against "round, an oo" (2026-12-05)

**Adopted (the user, 2026-12-05: "0.47 and 5 mm sounds the best, let's go with this"):** the
pluck at 0.47 of L from string 9 to 27, easing to 0.43 on the wound strings (the references'
0.40-0.45; not yet judged by ear); the fingertip's end 1 mm through string 10, 5 mm from string
14 down (`finger.POSITION_POINTS`, `finger.TIP_POINTS`).

Known conflict: the 5 mm end takes string 30's p / mf releases outside Chadefaux's measurements
(three finger tests xfail with the numbers; f stays inside). The next session's first item is in
`docs/strings/HARP_TONE_HANDOFF.md`. The listening set was deleted after the decision (its
manifest stays).

The user, after the loud window: "ours still sounds more like a guitar string than a harp... a
gentler plucking sound, rounder, more like an 'oooo' vowel than ours, which is more nasal". Then:
"the difference between plucking a guitar string near the nut, where it sounds twangy, and in the
middle, where it sounds resonant and soft. It sounds like our harp is plucked near the top or
bottom of the string."

**Yes, the difference is measurable, and in exactly that sense.** A pluck near the end leaves two
marks in the spectrum:

1. **The comb.** Plucking at a fraction beta of L nulls the partials near multiples of 1 / beta.
   Near the middle the even partials drop (hollow, round); near the end there are no nulls among
   the low partials.
2. **The roll-off.** An ideal pluck falls ~12 dB per octave of partial number. A sharper kink or
   a velocity snap at the release falls more slowly (twangy); a soft, wide contact falls faster.

## What the references and the model show (`harp_timbre.py`, `timbre.json`, `envelope_f.png`, `envelope_p.png`)

Register medians, f (TU Berlin ff microphone 2 / RWC F / VCSL f against the model, the loud window on):

| register | 0.8-3 kHz share at the onset | centroid at the onset | even partials re odd neighbours | roll-off (dB / octave) |
|---|---|---|---|---|
| upper-middle | 4 / 4 / 8 % against **22 %** | 570-613 Hz against **752** | -6.5 / -6.2 / -11.5 against **-2.0** | -14.6 / -13.9 / -13.7 against **-9.9** |
| middle | 0.6 / 0.8 / 2.9 % against **10 %** | 271-331 Hz against **438** | -5.9 / -13 / -5.1 against **+2.0** | -12.5 / -11.1 / -10.8 against **-7.2** |
| wound | 0.1 / 0.1 / 0.9 % against **23 %** | 241-300 Hz against **513** | (partial 1 weak) | |

At p the model's roll-off is already right in the upper-middle / middle (-12.5 / -11.4 against
-11.5 to -14.8), but the even partials still don't drop (-2.5 / +1.2 against -6 to -14).

- **The position:** the references' combs put the pluck at 0.40-0.48 of L in the upper,
  upper-middle and middle (`../reference/spectra.json`, "beta"; most 0.46-0.48). The model
  plucks at Chadefaux 2012 Fig. 7's 0.33-0.385. The analyser reads the model's own position back
  (0.38), so neither the analyser nor the body biases it. The low middle's references give
  0.20-0.27 on all three harps (left alone: partial 1 is weak there, the fit is least sure).
- **The release at f is too sharp** from the upper-middle down (4-6 dB / octave too slow a
  roll-off; at p it is right). The fingertip's rounded end (1 mm) was fitted on the treble only
  (the release pass: B6 / B5 / E5).
- **The wound strings** have a separate excess (centroid ~2x at both dynamics), not the pluck's:
  the body under strings 41-45 (the depth pass's E1 finding) or the axial phantoms. Not taken up
  here.

## The levers, probed (`harp_pluck_probe.py`, the finger alone; `harp_tone_candidates.py`, whole notes)

The finger alone (strings 14-27, medians):
- the position sets the comb: at 0.48 the evens sit 11-12 dB under their neighbours, as in the
  references; at 0.34-0.385, ~0;
- the fingertip's end sets the roll-off: 1 to 5 mm takes f from -6 to -10 dB / octave at 0.48.

Whole notes (rendered, the loud window on; `candidates.json`):

| note | measure | model | 0.47 | 0.47 + tip 3 mm | 0.47 + tip 5 mm | TU / RWC |
|---|---|---|---|---|---|---|
| A#3 f | centroid; 0.8-3 kHz share | 546 Hz; 17 % | 531; 18 % | 370; 8 % | 299; 3 % | 265; 0.2 % / 249; 0.7 % |
| A#3 p | centroid | 393 | 342 | 249 | 234 | 273 / 235 |
| B4 f | centroid; share | 690; 8 % | 672; 11 % | 549; 5 % | 516; 2 % | 522; 3 % / 525; 4 % |
| B4 p | centroid | 534 | 545 | 496 | 499 | 587 / 529 |
| B5 f | centroid | 1969 | 2272 | 1466 | 1300 | 1025 / 2005 |
| B5 p | centroid | 1254 | 1372 | 1542 | **2315** | - / 1112 |

- The position alone puts the hollow (even partials) in and leaves the brightness.
- The rounder end takes out the 0.8-3 kHz excess in the middle at both dynamics.
- In the treble at p a big end makes the note *brighter*: a soft pluck there barely clears the
  rounded end and gives back little of its displacement. So the treble keeps 1 mm (the release
  pass's fit there).

## Listening (`listen/`, -28 LUFS, each excerpt matched)

Per string (10 B5, 17 B4, 25 A#3) and dynamic (`..._f_tone.wav`, `..._p_tone.wav`), in order:
1. the model as it is;
2. plucked at 0.47;
3. at 0.47 + a 3 mm fingertip end;
4. at 0.47 + a 5 mm end;
5. TU Berlin;
6. RWC.

## Your calls

1. **The plucking position** at ~0.47 in the upper, upper-middle and middle (design: the
   references' combs, three harps, against Chadefaux's 0.33-0.385 on this harp's players).
2. **The fingertip's end** from the upper-middle down: 3 or 5 mm (inside the release pass's
   0-6 mm), the treble staying at 1 mm (B5's items 3-4 show why). My pick: 5 mm, the closest on
   the numbers for B4 and A#3 at both dynamics; your ear between items 3 (3 mm) and 4 (5 mm) on
   those files decides.
3. **The wound strings' brightness** (centroid ~2x): a separate look (the body under 41-45, the
   phantoms).
