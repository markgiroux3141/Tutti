# The bassoon's full range, B♭1-D5 (2026-12-08)

The user, 2026-12-08: "extend the instrument to its full range so we can test those notes" (the human pp
might come easier in the middle of the instrument than in its bottom octave).

## What was built

- **The fingerings**: `bassoon.CHART_UPPER`, F#3-D5 from WFG's Heckel chart
  (`scripts/woodwind/parse_wfg_bassoon.py` -> `data/datasheets/wfg_bassoon_chart.csv`,
  `wfg_bassoon.provenance.yaml`), in Petersen's key names (`tests/woodwind/test_bassoon.py`
  `test_upper_chart_is_wfgs` maps WFG's names hand by hand). The basic fingering per note (B♭1-B♭4); B4-D5
  from WFG's third alternative (the common one).
- **Half holes and the whisper key**: `bassoon.hole_fractions(note)` gives each open hole's share: WFG's ¼ /
  ½ / ¾ (covered) -> 0.75 / 0.5 / 0.25 open. The whisper key is locked shut in the first register (CHART
  notes) and released from A3 up, where the chart doesn't press it (G4, G#4 press it, as WFG's chart says).
- **The flick keys** (a, b, d): Fig. 7's small shut wing holes at 448.8, 391.9, 354.1 mm (`KEYS`;
  provisional: the impedance can't tell the five candidate holes apart, `bassoon_range.py flicks`: every
  assignment gives the same target peaks within a few cents).
- **Playing**: `bassoon_b3.play` opens each hole by its share (share x pi b^2); above B♭4 (Bn1's last note)
  the breath is Bn1's B♭4 scaled by Grothe 2015's mean blowing pressure per note.
- The first register is unchanged (checked against HEAD: the same open holes per note).

## The passive tube (`bassoon_range.py passive`, `passive.json`)

The peak nearest each note with the reed's channel in front, its mode, its height re the strongest peak
below it. The yardstick: the fitted first register sits -81..+163 c from its notes' nominal and plays in tune
(the reed pulls it down).

## Played on today's lumped reed (`bassoon_b3.py play --name upper`, `b3/upper.json`)

pp / mf / ff at the chart's fingering, the default reed (Grothe's paired lips, his formants), b3's players'
breath and lip forces. "-130 c" a whole note that far from A440; "-214c" the describer's word for a state that
far off; "none" no periodic state; "+555c" another register.

| note | passive cents | mode | height re below (dB) | pp | mf | ff |
|---|---|---|---|---|---|---|
| F#3 | +114 | 2 | +9.8 | -3 c | -10 c | -19 c |
| G3 | +96 | 2 | +4.7 | -17 c | -34 c | -48 c |
| G#3 | +81 | 2 | +1.5 | -17 c | -22 c | -27 c |
| A3 | +155 | 2 | +14.5 | +555c | -124 c | -130 c |
| A#3 | +182 | 2 | +13.9 | -75 c | -126 c | -138 c |
| B3 | +154 | 2 | +12.8 | -39 c | -125 c | -225c |
| C4 | +118 | 2 | +11.8 | -65 c | -135 c | -214c |
| C#4 | +60 | 2 | +10.7 | -137 c | -178c | -255c |
| D4 | -5 | 2 | +8.7 | -137 c | -147 c | -216c |
| D#4 | +24 | 3 | +3.9 | -104 c | -139 c | none |
| E4 | -20 | 3 | +2.9 | -135 c | -171c | -229c |
| F4 | -40 | 3 | +1.8 | -185c | -205c | -229c |
| F#4 | +59 | 3 | -3.2 | -87 c | -88 c | -164c |
| G4 | +76 | 4 | -1.1 | none | -178c | none |
| G#4 | +85 | 4 | -0.2 | -73 c | -104 c | -131 c |
| A4 | +82 | 4 | -4.0 | none | none | none |
| A#4 | +69 | 6 | -1.8 | -120 c | -129 c | none |
| B4 | +182 | 5 | -2.7 | none | none | none |
| C5 | +105 | 5 | -1.1 | none | none | none |
| C#5 | +103 | 6 | -0.2 | -176c | none | -521c |
| D5 | -32 | 5 | -8.7 | none | -807c | -860c |

**So:**
- **F#3-G#3 play**: whole notes at every dynamic, within 50 c.
- **A3-E4 sound, a semitone or more flat**: the second register's peaks stand 9-15 dB above the first's
  (the register is right), but the reed pulls them 200-300 c below their passive peaks, where it pulls the
  first register 0-160 c. The flattening grows with the mode (the reed's volume and compliance are a
  length correction that the cone's higher modes don't share). The ff falls lower still (-214..-255 c).
- **F4 up mostly don't play**: from the third mode up the target peak is weaker than a lower one (F#4-D5
  -0.2..-8.7 dB) and the reed takes the lower peak or nothing.

The tube was fitted to Petersen's twenty first-register fingerings only; the upper fingerings (the whisper
key's, the half hole's and the flick keys' sizes and places, the bocal) are unfitted, and a real player
lips the upper notes up (Grothe 2015's lip forces rise there). Tuning them is its own job (a played-pitch
fit of the register vents, which the first register doesn't use). For the pp search it doesn't block: the
practising player judges pitch against the note's own ff.

## The deep shell reed's ff up the range (`bassoon_practice_live.py --ff-only`, `practice/ff_refs_upper.txt`)

The practising player's references (the seam reed, Gazengel's lips, Bn1's ff breath; the ff lips, else
the mf lips at the ff breath): **F#3, G3, G#3** play on the ff lips (-61, -52, -24 c); **A#3, B3, C4,
F#4** only on the mf lips (-7, -60, -59, -61 c); **A3, C#4-F4, G4-B4** give no ff (not periodic at the
note). Seven upper notes can be practised; walked: F#3, G3, G#3, A#3, B3, C4 (`live_run_upper.txt`,
seed 1, walk 20 s, run 4's player). `bassoon_practice_summary.py --glob 'live_*_s1_ear3.json'`:

- **G3 holds a whole note at -14.5 dB re ff**, > 1 kHz +8.6 dB re TinySOL, the bands [3.4, 7.2, 0.0, 3.4]
  dB outside the players': the nearest any note has come to H0's tone (the first register's best miss
  8-14 dB above 1.4 kHz). It fails the strict pass on the 1-1.4 kHz band.
- A#3: the note, too loud (-7.6 dB) and bright; F#3 too loud (-2.7) and broken; C4 in between; G#3 and
  B3 die in the hold.
- So the second register is not easier on the whole (1 of 6), but its one success is the darkest pp yet.

## The human target up the range

`bassoon_human.py target` now keeps every set's per-note values B♭1-B4 (TinySOL, Iowa's C4B4 / C5D5 runs,
RWC, Philharmonia); the summary (H0's table) is over the first register as before and unchanged. C5-D5
are left out: the band tilt is re the harmonics under 500 Hz, which those notes don't have.
