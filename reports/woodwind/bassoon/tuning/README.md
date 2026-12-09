# Tuning the bassoon, B♭1-D5 at ff (2026-12-09)

docs/woodwind/BASSOON_TUNING_HANDOFF.md, branch `bassoon-tuning`. The user's calls: every note B♭1-D5
in tune or close at ff; tone, the fizz and pp out of scope. The instrument is the deep shell reed at its
ff embouchure with the closed chimneys on (LEDGER B-162). The Petersen tube stays the default; the
tuned instrument is a switch (`main_bassoon(tuned=True)`, `config/woodwind/bassoon_tuned.json`), and
nothing is adopted before the user's ear.

The bar: every note whole (four sustain windows on the note), within ±20 c of A440, rms ≤ 12 c, robust
(its state held within 10 c at the ff breath ±5 %). "Close" is ±35 c. Grothe 2014 Fig. 5.28's
musicians (`b3.intonation()`, re 443 Hz, shown re 440 here) are the second reference. B♭1-D5 is 41
notes (the handoff says 39).

Scripts: `scripts/woodwind/bassoon_tuning.py` (the plays, the loop, the trim, the check),
`bassoon_tune.py` (the impedance fit), `tutti/woodwind/bassoon_tuned.py` (the switch),
`bassoon_perform.py` (moving fingers), `bassoon_slurs.py`, `bassoon_legato_ref.py`,
`bassoon_listen.py`. One deep-reed note of 1.5 s takes 1.5-4 min on one core; 12 jobs in parallel.

## T0. The instrument, pinned (`t0_pin.txt`)

`play_tuned(note, body, emb)` replays B-155's chim runs sample for sample (A#1, D3, G3: identical,
max |diff| 0). The embouchure's levers: the lips' force (Grothe 2015's paired ff, or mean where the
ff reference was 'ff_mf'), both lips' press (provisional), the lips' body k / c (Gazengel 2007),
Bn1's ff breath (Fuks & Sundberg 1999).

## T1. The baseline on today's tube (`t1_baseline_summary.txt`, `pumps.json`)

Seven of 41 pass, six close, nine off, 19 give no note (C#4-D5 all, F#2 / A2 octave, A#2, D#3 -173 c,
G#3 an upper register). Six of the playing notes aren't robust. The trim's range is narrow: -400 um of
press kills most notes, +500 um raises a note 20-60 c or flips it, the breath x0.85-1.15 moves it
10-50 c (more breath sharper).

The pull (played - the passive peak, chimneys and the reed's volume in front) runs -155..+35 c and
grows with the tube's inharmonicity: from B2 up the second peak lies 86-197 c under twice the first.

## T2. The tube, first register (`t2_fit.json`, `t2_best.json`)

The maker's loop: fit the tube so each note's peak sits at its nominal less the pull, replay, re-measure,
refit (`fit_rounds`). Residuals: the played targets / 5 c, Petersen's 95 peaks x 0.3, the priors.

| round | tier | pass / 20 | within 50 c | Petersen rms |
|---|---|---|---|---|
| T1 | today | 7 | 13 | 46 c |
| 1 | global (bocal -10.5 mm, Veq 1.74 cm³) | 6 | 13 | 46.9 c |
| 1 | holes (the provisional holes' radius and chimney) | 8 | 15 | 63.6 c |
| 2 | holes | 10 | 13 | 44.9 c |
| **3** | **holes** | **12** | **16** | **46.6 c** |
| 4 | holes | 9 | 14 | 51.1 c |

Round 3 is the tube (bocal -13.9 mm, Veq 1.74 cm³). The loop oscillates from there: the pull moves
±40 c from tube to tube (B2: -50, -21, -71 c), because a note's pitch also follows its upper peaks. A
harmonic sum of |Z| predicts it no better than the nearest peak (std 40 vs 47 c over 57 plays).

- **The channel volume** (OPEN A6's lever) acts only above ~1.65 cm³: the channel (0.86 cm³) plus the
  deep reed's own pumping (0.77-0.87 cm³) already make that, so the lump is zero below it. The fit
  keeps 1.74 cm³.
- **Tier (iii), the key map's alternatives**, moves only its own notes (F# 1392: F#2 -15 c; G# 1273:
  G#2 -43 c), not the stuck five; not used.
- **D#3 and F3 don't follow the tube**: D#3 plays -104..-125 c on three fingerings whose peaks lie
  77 c apart, F3 +86 c on both of its own. They open L1-L3, Table II's measured holes. Their lever is
  the lips' force (T4).

## T3. The upper register (`t3_fit.json`, `t3_best.json`, `t3_alt_screen.json`, `t3_vent_reach.json`)

- **F#3-C#4**: the whisper pip, the four flick holes and the half holes' covers fitted on these eight
  notes, the first register held. The pip moved +20 mm (its bound, provisional) and grew 1.24x. All
  eight play whole notes within 40 c (from -72..-132 c and two upper registers). Petersen 46.5 c.
- **From D#4 up the register doesn't stand.** No allowed lever puts the target peak above a lower one:
  every WFG alternate, with any flick key added (`t3_alt_screen.json`: the best -0.5 dB), and no vent
  size inside 0.6-1.6x (`t3_vent_reach.json`: they went to their bounds and the heights fell). Veq at
  1.0 cm³ wouldn't either. C#4 / D4's second mode sits 85-130 c flat with the reed's volume in front
  (+60 / -5 c without it, range/README.md): the provisional bore's inharmonicity, which no lever here
  reaches.
- **The embouchure scan** (`t3_emb_scan.json`): at the ff lips the upper notes sound 9-21 semitones low (a
  low mode); more lip force or press silences them; on the mf lips C#4 speaks (-80 c, on its peak).

## T4. The player's trim (`t4_trim.json`, `t4_trim2.json`, the tables)

Per note: a secant on both lips' press (-400..+500 um), then the breath (x0.85-1.15); notes with no whole
note first tried six rescue presses / breaths. A second pass on the notes still off: the other lips'
force, and WFG's alternates (`t4_pass2_spec.json`).

- First register: 19 / 20 pass, C3 close (+27 c).
- The lips' force freed the stuck notes: D#3 -121 -> -38 c on the mf lips (it then passed on the ff lips
  at +500 um), F3 +86 -> +33 on the ff lips, A2 -36 -> -17 on the mf, A3 -38 -> -19 on the mf.
- Upper: F#3-C#4, D#4, G#4 pass; C#5 passes on its WFG alternate (d 1-3Eb|1-3Gs).

## T5. The check (`t5_bar.txt`, `t5_bar.json`, `t5_tuned.json`)

(pending)

## T6. The fingers move while the note sounds

`bassoon_reed.simulate(chimneys=True)` takes moving fingerings: each hole keeps its chimney as a
T-network (inner mass, the side tube's compliance, outer mass) ended by the orifice under the cover,
blended into today's open hole once the cover is open past a quarter of the hole's area
(`MOVING_OPEN_SHARE`). Fixed fingerings take today's paths (chimneys off bit for bit; chimneys on with a
fixed fingering: the same branch). Tests (`tests/woodwind/test_bassoon_moving.py`): the shut limit against
Petersen's measured chimney resonances (544 / 552 / 1426 Hz), the open limit's inertance, moved shut /
open equal to the fixed fingering by impulse, the impedance's chimneys, the shell path.

`scripts/woodwind/bassoon_perform.py`: notes and times -> per-sample hole areas (air.py's finger
kinetics, Almeida et al. 2009; the soft landing; the half holes roll; the whisper key a key move), the
breath and the lips (30 ms ramps). A held note's areas equal the static fingering's on all 41 notes.

- The phrase's reed is built for its firmest lips. Built for the first note, D3 -> E3 pressed E3 to
  +591 um and killed it; E3 -> D3 at -572 um played.
- Each note's press is then calibrated on that reed by playing it (`calibrate`): a built-in lip force
  and a press don't trade one for one (D3 on E3's build at the estimate sat 42 c flat).

## T7. Slurs (`slurs/t7_slurs.json`)

(pending)

## T8. For the ear (`listen/`)

(pending)
