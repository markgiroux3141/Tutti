# The cello

2026-12-06, the user's ask: "start building the cello", in the worktree `../Tutti-cello` (branch `cello`),
self-directed. The plan it follows is [BOWED_STRINGS_PLAN.md](BOWED_STRINGS_PLAN.md) "The cello"
(CE1-CE6), built the way the violin was ([VIOLIN_PLAN.md](VIOLIN_PLAN.md)): replicate, then relax.

## Decisions taken (the plan's open ones, for this session)

1. **Where:** a worktree off main (the violin is merged). Code in `tutti/strings/violin/` beside the
   violin (`cello.py`, `cello_reference.py`), as BS0 proposed; data `config/strings/cello/`, scripts
   `scripts/strings/cello_*.py`, reports `reports/strings/cello/`, tests `tests/strings/test_cello.py`.
2. **Order:** the cello first (the best documented, and the user's ask).
3. **BS0, the smallest step:** no refactor of the violin's player. Its hand, bow and dynamics are
   module constants; `cello.playing()` sets the cello's for a call and restores the violin's (a test
   checks the violin's controls are identical after a cello call). The full `Instrument` spec waits
   until the viola or bass needs it.
4. **Relaxing:** nothing relaxed yet: every value is a source's, a scaled violin value marked
   provisional, or a fit to Iowa / the instrument's own tuning (sourced `design: ...`).

## The sources used

The cello sources' README (`cache/sources/bowed_strings/cello/README.md`, git-ignored) has the full
table. Cited in `cello.py` as:
- **M16** Mansour's thesis (McGill 2016): Table 2.1, a Kaplan Solutions set on 690 mm (tensions,
  masses, bending stiffness, Valette's loss coefficients measured on granite); sec. 3.3 the
  torsion; the bow (290 hairs, 70 N); the wolf as one mode (172 Hz, Q 40, 120 g).
- **ZW14** Zhang & Woodhouse 2014: the wolf-causing mode, 175.1 Hz, Q 13.4 held by a player.
- **ZWS16** Zhang, Woodhouse & Stoppani 2016: A0 ~97 Hz; peaks 173, 200, 209, 281 Hz; the
  bridge's first resonance ~1.2 kHz.
- **I08** Inácio 2008 (via Gourc 2022): the main resonance's 0.7 %, the other peaks ~2 %.
- **W18** Wofford's thesis 2018: a professional cellist's bowing over 1297 notes (1.7 +- 0.7 N,
  0.34 +- 0.11 m/s, 70 +- 9 mm), the bow's ribbon, a vibrato width of 28 cents.
- **URMP** (Li et al. 2019), extracted from the 12 GB `VST Experiments/real instrument
  samples/DataDryad/Dataset.tar.gz` into `real instrument samples/URMP_strings/` (the 12 pieces with a
  cello part: separate tracks, note lists, pitch tracks; the Jerusalem's violin, viola and bass parts
  came along).
- **Iowa MIS cello** (arco 41 files, pizz 38, downloaded 2026-12-06 to `real instrument samples/Iowa
  MIS cello{, pizz}/`): the tone reference. Philharmonia's cello set (932 mp3s) sits unextracted in
  `real instrument samples/Philharmonia strings/Strings.zip`.

## CE1 the strings

`cello.STRINGS`: M16's Table 2.1 (C G D A; the tension from mass, length and pitch agrees with M16's
within 0.3 %; inharmonicity B within 2 %: `test_strings_match_mansour_table_2_1`). The losses:
Valette's Q (M16 eq. 2.24, `cello.valette_q`; it peaks at the 2nd-3rd mode, as M16 measured), taken
by the scheme's two-term loss at the fundamental and at 2 kHz (`LOSS_F2_HZ`): the intrinsic T60s
are long (32-114 s at f0: on granite) and short high up (C at 2 kHz ~0.4 s). The torsion (M16 sec.
3.3: C 300 Hz, D 758 Hz, 2.6 / 1.8 kg/s, Q 34) is in `cello.TORSION`, off (`TORSION_ON`) like the
violin's until measured (CE1's last item).

## Tuning (in situ, then by the bow)

Two findings the violin never met:
- **The bridge pulls the open strings.** The body's modes act at the bridge: below a mode the
  bridge is a spring (the string longer, flat), above one a mass (shorter, sharp). On a rigid
  bridge's tensions the open D (146.8 Hz, just under the 175 Hz mode) sounded 18-23 cents flat.
  `cello.tensions_n` sets each tension so the free open string is at pitch with the bridge's
  admittance (`TUNE_IN_SITU`); checked by the free ring after the bow lifts: C -0.2, D +0.7, A
  -1.2 cents (the G's fundamental sits on A0, its ring unreadable that way).
- **Bowed, the open strings sound 3-10 cents from their free pitch** (at the in-situ tensions,
  mf, the bow 72 mm from the bridge: C -3.8, G +2.8, D +4.8, A -10.4): the Helmholtz corner's
  partials each meet the bridge at their own end correction. A cellist tunes by bowing the open
  strings, so does the model: `scripts/strings/cello_tuning.py` bows each open string at mf and
  scales its tension until the slips' period is at pitch (two rounds; tension factors
  0.992-1.015; then C -0.3, G +1.1, D -0.5, A +1.4 cents) -> `config/strings/cello/tuning.json`
  (`TUNE_BY_BOW`); `--verify` re-measures the stored tensions without changing them. Rerun
  whenever the body or the bow's place changes. The period is `cello.slip_starts`' median
  interval (the bare -2 v_b threshold once read the D +188 cents). Open: the A's 10 cents is more
  flattening than expected at mf; measure it on a real cello's open A, bowed and plucked (Iowa's).
  The free ring's reading is not reliable to better than ~8 cents across runs (the A read +12.8,
  +3.1, -3.4, +11.9 on near-equal tensions).

## CE2 the body

No open cello admittance exists. The replica (`cello.BODY`, `body.state_space`: modes at the
bridge's foot through the rocking bridge):
- signature modes at the sources' peaks: A0 97 Hz (ZWS16), the wolf mode 175.1 Hz Q 13.4 (ZW14
  held by a player) at 120 g (M16's one-mode wolf), P200 / P209 / B1+ 281 Hz (ZWS16) at I08's 2 %
  damping; the masses of all but the wolf's provisional (the small peaks half the wolf's);
- **A0's peak a ninth of the wolf's** (`cello.A0_PEAK`, -19 dB). The violin's third put A0 (97 Hz)
  within 1 Hz of the open G (98 Hz) so strongly that the open G slipped twice per period at pp,
  mf and ff (and through the Bach's open-G bass), where Iowa's open G is steady at all three; a
  ninth lets it speak, as A0 removed does. A bound from the bowing, not a measurement (open: a
  cello's bridge admittance with A0);
- the sources' modes are measured at the bridge's top, so each is mapped to the foot
  (`_at_foot`: below the bridge's resonance the bridge moves with the top). Without it the bridge's
  16 g pulled the 175 Hz peak to 161 Hz; the wolf mode is trimmed (`WOLF_TRIM` 1.0456) so the
  coupled admittance peaks at 175.1 Hz (`test_wolf_mode_peaks_where_measured`);
- statistical modes 320 Hz-12 kHz at M16's density (one per 30 Hz), I08's Q 25, the violin's mean
  mass x 4.5 (the plates' mass ratio, provisional);
- the bridge: ZWS16's 1.2 kHz rocking resonance, its top's mass the violin's 1.5 g x the bridges'
  mass ratio (May26's 23.6 g / ~2.2 g: 16 g, provisional).

## CE3 the wolf (an acceptance test)

Nothing in the model is written for the wolf: it has to come from the strings on the 175.1 Hz mode
(`scripts/strings/cello_wolf.py`, reports/strings/cello/wolf/: held D#3-G#3 on C / G / D at mf and
f, and a glide E3 -> G#3 on the G). It comes, at the mode's note and nowhere else:
- **F3 (174.6 Hz) on the C** (17 semitones up): the envelope beats (spread 3.8 / 4.4 dB at mf / f,
  a 2-20 Hz share 0.92 / 0.52), the pitch wobbles +-66 / 59 cents, a second slip in 37 / 52 % of the
  periods: a wolf as described (Raman's alternation, ZW14). E3 and F#3 beside it are steady
  (spread 0.6-0.9 dB, wobble 4 cents).
- **F3 on the G**: steady at mf (spread 0.7 dB, the glide through 166-208 Hz 0.7-1.0 dB throughout),
  a wolf at f (a second slip in 33 % of the periods, wobble 13 cents).
- **F3 on the D** (3 semitones up, first position): the strongest, no Helmholtz at mf or f
  (double slips in every period at mf, wobble 150-590 cents: the note breaks), and E3 beats
  (spread 2.9-3.7 dB).
Open: the literature's wolf is worst on the lower strings; here the D's is worst. Iowa's cello can't
settle it (another instrument, its wolf unknown): its F3 is steady on the G at mf / ff (spread
1.3-1.5 dB, wobble 4-6 cents) and mild on the D at ff (2.7 dB, 9 cents), nothing like the model's D.
The wolf's strength rests on M16's 120 g and ZW14's Q 13.4; the D's breaking may say the mode is
too light for this bridge, or the D's bow too near the bridge. WAVs: `held_*` and `glide_*`.

## CE4 the radiation

No cello radiativity is published openly, so it is fitted to the real cello's tone, keeping the
body's modes: `scripts/strings/cello_tone.py` plays the Iowa MIS cello's held notes (161: pp 42,
mf 53, ff 66, each on Iowa's string, the player's map, no vibrato), keeps each note's bridge force
spectrum (0.8-2.0 s) and fits the modes' radiating areas, by group, to Iowa's third-octave LTAS
*shape* (70 Hz-11 kHz, 22 bands, mf weighted x 2; the level is matched per dynamic). The radiation
is linear in the areas, so the fit runs on a precomputed basis without re-simulating
(`radiativity_basis`). The law (`body.Radiation`, `config/strings/cello/radiation.json`): A0's
area x 0.37, the signature plate modes' x 0.17, the statistical modes' x 5.6 at the knee, rising
as f^1.53 below it (knee 1.14 kHz) and flat above. A falloff-only law (the violin's form) fitted
to 9.4 dB rms; the rising one 5.1 dB (from 16.5 unfitted; pp 4.7, mf 4.4, ff 4.1 dB), with the
statistical modes extended to 12 kHz (they stopped at 7 kHz, where Iowa still has energy). Refit
after every change to the body or the player (`cello_tone.py render`, `fit`, `compare`, ~10 min).
The knee sits near the bridge's 1.2 kHz resonance (ZWS16); whether that is cause or coincidence
is open. `compare.png` / `compare.json` (reports/strings/cello/tone/): the model's top octave
(> 11 kHz, outside the fit) falls 15-20 dB under Iowa's.

## CE5 the player

`cello.PROFILE` on the violin's player:
- **the hand** (`cello.finger_of`): a semitone a finger in the neck positions (1-2-3-4 a minor
  third), the first finger's backward extension, the fourth's forward extension (Duport's system);
  the resting fingers closed (`TETRA` 1-2-3-4). Thumb position not modelled: above the octave the
  same frame continues.
- **the bow:** 0.61 m of hair (W18), ~190 hairs (the hair's stiffness scaled from the violin's),
  the thermal contact at W18's mean force 1.7 N.
- **dynamics:** the violin's map with the force scaled by the A strings' impedances (x 2.7):
  pp 0.30 N, mf 0.95 N, f 2.5 N, ff 4.1 N on the A, each string by its impedance; checked against
  W18: the four strings' mean at mf 1.5 N (W18 1.7 +- 0.7), speeds 0.28-0.40 m/s mf to ff (W18
  0.34 +- 0.11).
- **pp's bow speed 0.09 m/s** (`cello.PP_SPEED_M_S`, the violinists' 0.18): with 0.18 the cello's
  pp was 6 dB under its mf, the Iowa cello's 12.1 dB (median over 27 notes held at both, IQR
  6.9-15.1); 0.09 gives 11.9 dB on ten notes over the four strings, all Helmholtz (0.12: 9.0 dB).
  Design: fitted to Iowa's level step, below W18's range (a study at no stated dynamic). mf -> ff
  kept: 4.2 dB, Iowa 4.7.
- **the bow's place is the cellist's, a distance** (`cello.BOW_X_M` 88 / 72 / 63 / 58 mm, pp to
  ff; `cello._bow_length` on the player). The violinists' map keeps beta, a share of the stopped
  length; W18's cellist kept a distance: 70 +- 9 mm over 1297 notes, the per-note means only 66-74
  mm. Three steps, each on the notes that failed the step before (the tone set's 161 notes, the
  regime by `cello.classify_motion` over 0.8-1.9 s):
  1. the violin's betas (0.18 / 0.12 / 0.075 / 0.06 of the stop): the ff bow 41 mm off the open
     C; Helmholtz pp 93 %, mf 81 %, ff 56 %;
  2. W18's betas (0.16 / 0.13 / 0.115 / 0.105 of the stop, on W18's mean for a 0.55 m stop):
     pp 81 %, mf 85 %, ff 74 %. The failures nearly all fourth-finger stops (the hand's shortest
     string, the bow nearest the bridge); lifting the resting fingers behind them changed nothing
     (4 of 33), moving the bow out x 1.25 healed pp 6 / 8 and mf 7 / 8, x 0.8 nothing;
  3. a distance: mf / f on W18's mean (72 / 63 mm), pp / ff within 2 sd (88 / 58 mm; the spread
     over dynamics is provisional), kept down to a 0.40 m stop (`BOW_KNEE_M`: pp's 88 mm at the
     player's beta cap 0.22, the fingerboard's end), shorter stops' share below it. The step-2
     failures: pp 6 of 8, mf 7 of 8, ff 5 of 17 Helmholtz.
  Neither the force (x 0.6-1.7), the bow model (point / ribbon / full: the full thermal ribbon is
  the best) nor the torsion (M16's, on: 5 of 14 at ff against 6) did better. The whole set with
  the distance: see Status.
- **vibrato:** measured on URMP's cellists (`scripts/strings/cello_vibrato_urmp.py`): 223 notes,
  5.57 Hz (IQR 5.30-5.81), half swing 13.5 cents (IQR 10-16); deeper up the register (C2-B2 11.2,
  C3-B3 14.7, C4- 17.3: Hu et al. 2025's trend). W18's "28 cents width" is the same depth.

## CE6 pizzicato (first look, not tuned)

`scripts/strings/cello_pizz.py` plucks four notes a string at mf with the violin's pluck scaled
(`cello.PLUCK` 12 mm wide; `PIZZ_X_M` by the length ratio, `PIZZ_FORCE` by the tension's) and
measures them as Iowa's (reports/strings/cello/pizz/notes_mf.json; run before A0's change): the
first 20 dB of decay is right on open strings (T20 x 0.98 of Iowa's) and short stopped (x 0.62);
the T60s x 0.28-0.35 (Iowa's late decay, 14-20 s on the G and D, may be the room's tail and its
noise floor); too bright (the first 100 ms's centroid at harmonic 5 against Iowa's 2-3; the first
eight harmonics 13.3 dB rms off). Next: the pluck's place and width (a cellist plucks over the
fingerboard with the finger's flesh), the stopped string's finger loss.

## Status

2026-12-06, end of the first session (branch `cello`, not merged):
- **Built:** CE1 (Mansour's strings, Valette's loss), CE2 (the body from the sources' peaks, the
  wolf mode at 175.1 Hz), tuning in situ and by the bow, CE4 (radiation fitted to Iowa, 5.1 dB rms
  on the third-octave LTAS), CE5 (the cellist's hand, W18's bow and its distance from the bridge,
  dynamics on the impedances, URMP's vibrato), the wolf's acceptance test, a pizzicato first look.
  Tests: tests/strings/test_cello.py (18, ~15 s).
- **Checks against reality:** the tone 5.1 dB rms off Iowa's LTAS (pp 4.7, mf 4.4, ff 4.1);
  the dynamic steps on 27-41 notes held at both: pp -> mf 11.6 dB (Iowa 12.1), mf -> ff 4.1 (4.7),
  pp -> ff 15.9 (15.7); the wolf at the mode's note; the vibrato URMP's.
- **Held notes (the tone set's 161, 0.8-1.9 s):** Helmholtz pp 100 %, mf 98 %, ff 77 % (the ff
  failures: the C, G and D strings low on the neck, double slipping whatever the force x 0.7-1.4,
  the place x 1.25, the torsion; the thermal kernel taken at the note's force helped 2 of 6).
- **Phrases (reports/strings/cello/listen/, -20 LUFS, with the Iowa references):** the attacks are
  the weak point. A note from the string slips twice for 0.2-0.5 s before Helmholtz at mf (0.8 s
  at f, never at ff), and the Bach's 16ths, each a slurred crossing, mostly never get there (23 %
  of 0.1 s windows Helmholtz; the legato tenor phrase 85 %). Tried: the attack's acceleration
  halved (Guettler's limits go with Z0 a T0, so the cello's longer period asks for less):
  no change, falsified; the crossing's landing force x 1.5: the Bach 23 -> 35 %, not adopted
  (unheard, small).
- **Open, in order:** (1) the attacks and slurred crossings (the transient, not the sustain:
  the bow's landing, the thermal kernel's force and speed per note, the crossing's force); (2) ff
  on the low strings; (3) the wolf on the D; (4) pizzicato's brightness and stopped decay;
  (5) the A's bowed flattening; (6) the torsion (M16's numbers, off); (7) thumb position, the
  extensions above the neck.
- **The ear:** nothing here has been heard. The listening set is the first thing to play.
