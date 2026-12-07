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
f, no wander, and a glide E3 -> G#3 on the G at mf). It comes, at the mode's note (session 2's
numbers):
- **F3 (174.6 Hz) on the C** (17 semitones up): the envelope beats (spread 2.7 / 4.9 dB at mf / f),
  the pitch wobbles +-29 / 60 cents, a second slip in 61 / 59 % of the periods: a wolf as
  described (Raman's alternation, ZW14). E3 mildly at f (2.9 dB), D#3 and F#3 steady.
- **F3 on the G**: Helmholtz at mf (2.0 dB, 14 cents), a wolf at f (a second slip in 39 % of the
  periods); the glide through 166-208 Hz at mf 0.7-1.0 dB throughout.
- **F3 on the D** (first position): breaks to the octave at mf (a steady double slip, sounding
  F4, 349 Hz), a double slip every period at f; E3 beats at mf (3.5 dB).
- **Why the D's is worst:** in first position its F3 is a long string, so the bow's 72 mm is a
  small share of it (beta 0.12, where the C's and G's F3, higher on the neck, take 0.19-0.22), and
  Schelleng's minimum force goes as 1 / beta^2. Moving the mode away (to ~159 or ~241 Hz) makes the
  D's F3 clean: it is the wolf, not the note.
- **The strength rests on** M16's 120 g (a one-mode wolf) at ZW14's Q 13.4 (a cello studied for
  its wolf). Iowa's cello shows none at F3 (the G at mf / ff: spread 1.3-1.5 dB, wobble 4-6 cents;
  the D at ff 2.7 dB, 9 cents), a different instrument. The wolf mode x 1.5-2 (re-trimmed to
  175.1 Hz) frees E3 on the D and F3 on the C at mf; F3 on the D still breaks.
- **What a cellist does, first the hands** (session 3, the user: tame it naturally first; changing
  the body is the fallback): a grid of force x 1 / 1.5 / 2.5, bow speed x 1 / 0.6, place x 1 / 1.3,
  vibrato on / off over the D's F3 and E3 at mf and the C's and G's F3 at f. The D's two go clean
  with more force and a slower bow, or with the bow further from the bridge (at most 2 of the 4 in
  one setting); F3 on the C and G at f never; vibrato doesn't help. Not adopted: the player would
  have to know where its cello's wolf is, and it leaves the loud ones.
- **Then the wolf eliminator** (`cello.ELIMINATOR`, session 3): a brass mass clamped on a string's
  afterlength, held by the string's tension from both sides (T / a toward the bridge, T / b toward
  the tailpiece; the afterlength L / 6, provisional), so a small resonator hung on the bridge. With
  the wolf mode, at the bridge's top where it was measured, it is a two-mass system: solved for its
  two normal modes, each taken to the foot with its effective mass at the bridge, its share of the
  two dampings and the wolf's radiating area (`cello.with_eliminator`). Cellos' are sold at 3-13 g
  (web: https://www.swstrings.com/product/accessories/cello/WEC; Mberg's LupX 5.5 and 8.4 g, web:
  https://www.thomann.de/be/mberg_lupx_wolf_eliminator_ce_84g.htm), for the C or the G, slid along
  it to where the wolf is least. Here too:
  - **the bridge's admittance** (the bare peak 0.254 s/kg at 175 Hz): 5 g best at 175 Hz (0.091), 8 g
    at 185 (0.088), 12 g at 200 (0.086), the C and the G alike; the peak splits in two, ~163 and
    ~197 Hz, each a third of the bare one. More rubber (the sleeve's q, 15 -> 4) lowers it;
  - **held D#3-A3 on C / G / D at mf and f** (42 notes; not clean = not Helmholtz, or an envelope
    spread over 2.5 dB): bare 8; 5 g C 175 Hz 5; 8 g G 185 2; 12 g G 200 2; 8.4 g at 180, 185,
    190 Hz on the G or 185 on the C 3 each; 7 g 2-6. F3 on the D no longer breaks to the octave
    with any of them; G3 (196 Hz, under the upper split peak) stays clean;
  - **its cost, the open D** (147 Hz, under the lower split peak): the D's admittance +7 % (5 g),
    +12 % (8.4 g), +16 % (12 g). After a slurred G -> D crossing the D's time to Helmholtz over six
    seeds goes 0.08 s (bare, worst 0.28) -> 0.14 s (8.4 g G 185, worst 0.20); 5 g keeps the bare's
    0.08; 7 g and 12 g are slower (0.11-0.18, worst 0.27-0.40, some seeds ending 45-88 cents out);
    the sleeve at q 3 0.38 s. The free D rings out ~5 dB faster over 1.4 s (an eliminator drains
    the notes near it, as cellists say of them);
  - **the sleeve's damping** (q 5 / 10 / 15): a lightly damped eliminator makes a wolf of its own
    under the lower split peak (163 Hz, E3): at q 10 / 15 E3 on the D breaks to the octave again
    and 8 / 9 of the 42 aren't clean (q 5: 1). The open strings' free decay is the same at all
    three (bare -7.8 / -17.0 / -17.2 / -21.9 dB/s on C / G / D / A, with it -8.6 / -19.2 / -18.6
    / -26.1): damped it must be, as the real ones' rubber sleeves are;
  - **adopted: 8.4 g on the G at 185 Hz** (~14 mm from the bridge, q 5 provisional): the plateau's
    middle on the wolf notes, the quickest crossings of the eliminators, all in tune. The wolf
    report (`cello_wolf.py notes`, held D#3-G#3, 36 notes): out of Helmholtz 7 -> 1 (E3 on the C
    at f, a second slip in 10 % of the periods, as bare); F3 on the D's pitch wobble 590 -> 4
    cents, F3 on the C at f 60 -> 8; the glide 166-208 Hz 0.9-1.2 dB throughout.
  - **its costs, measured:** (a) the held set (161 notes): F3 on the G at mf gained; D3 on the C,
    the open G and D#3 on the D at mf, F#3 and G#3 on the G at ff lost Helmholtz (mf 96 -> 92.5 %,
    ff 76 -> 73 %), notes under the two split peaks (147-156, 185-208 Hz; the open G's second
    harmonic 196 Hz); (b) pizzicato rings out faster where a partial meets a split peak: T20 x 1.08
    -> 0.75 of Iowa's (the open C 1.29 -> 0.88 s, Iowa 1.23; the open D 1.25 -> 0.71, Iowa 0.88);
    (c) the slurred crossing onto the open D 0.08 -> 0.14 s. The phrases' notes in Helmholtz
    within half their length unchanged (open strings 100 %, the scale 93, the legato 100, the
    swell 86, the Bach 83). The ear decides whether the trade is a cellist's:
    reports/strings/cello/wolf/ab/ (bare / eliminator, -20 LUFS: F3 and E3 on the D at mf, F3 on
    the C and the G at f, E3 on the C at f, the open G at mf).
  - **The fallback** (no cello can): moving or damping the body's mode itself (the mode at ~159 or
    ~241 Hz cleans F3 on the D), kept for the user's call.
  WAVs: `held_*` and `glide_*` (with the eliminator), `ab/`.

## CE4 the radiation

No cello radiativity is published openly, so it is fitted to the real cello's tone, keeping the
body's modes: `scripts/strings/cello_tone.py` plays the Iowa MIS cello's held notes (161: pp 42,
mf 53, ff 66, each on Iowa's string, the player's map, no vibrato), keeps each note's bridge force
spectrum (0.8-2.0 s) and fits the modes' radiating areas, by group, to Iowa's third-octave LTAS
*shape* (70 Hz-11 kHz, 22 bands, mf weighted x 2; the level is matched per dynamic). The radiation
is linear in the areas, so the fit runs on a precomputed basis without re-simulating
(`radiativity_basis`). The law (`body.Radiation`, `config/strings/cello/radiation.json`): A0's
area x 0.39, the signature plate modes' x 0.17, the statistical modes' x 5.5 at the knee, rising
as f^1.55 below it (knee 1.07 kHz) and flat above. A falloff-only law (the violin's form) fitted
to 9.4 dB rms; the rising one 5.1 dB (from 16.3 unfitted; pp 4.5, mf 4.5, ff 4.1 dB), with the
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
- **attacks and crossings** (session 2, the time to Helmholtz: six to ten slips in a row a
  period apart, within 10 %, from the note's start). A note from the string was already quick
  (0.05-0.12 s on single notes; the alternatives were all slower: the point or cold ribbon bow,
  the thermal kernel at the note's force, the attack's acceleration x 2 or x 0.25, no wander, the
  torsion). The phrases' trouble was two others:
  1. **the open C from rest** (0.39 s median over 8 seeds, 2 never; the G's and D's 0.06-0.08 s):
     not the G string's sympathy (stopping it didn't help); the force. The player's per-string
     force went as Z0 (the violin's rule, its strings within 1.7 x of the A); Schelleng's maximum
     goes as Z0, his minimum as Z0^2, so a heavy string falls toward the minimum when soft, and the
     cello's C is 2.6 x its A. Z0^1.25 at every dynamic: 0.12 s, none failing, no stopped mf note
     lost (1.5: 0.17 s), but loud it pushed the low strings toward the maximum (the held ff notes'
     Helmholtz share 77 -> 61 %, the wolf on the C at f spread from F3 over D#3-F#3). So the power
     falls with the dynamic (`cello.FORCE_Z_POWER` (1.25, 1.0) at mf's and f's force,
     log-interpolated on the bow's force, `_force_by_dynamic`): the open C 0.12 s, the wolf on the
     C at f back to F3 alone. The mf mean force over the strings 1.8 N (W18 1.7 +- 0.7);
  2. **slurred crossings** (the Bach's 16ths): the new string caught by a bow already at speed
     while the tilt's force still rises, an attack at full speed and low force (the double-slip
     side of Guettler's diagram). Over 18 slurred pairs the second note took 0.26 s, 3 never; the
     bow slowed to half the note's speed over the tilt (`player.CROSS_SPEED` 0.5 in the cello's
     profile, the violinist's 1): 0.06 s, none (0.6: 0.11 s, 2 never; 0.7-0.8 worse; the landing
     force x 1.5-2: 0.20-0.23 s; a quicker tilt: 0.24 s). With both: 30 pairs, 0.04 s, 1 never
     (down to the open G, the slowest: 0.08-0.26 s). In a run of crossings it slows the stroke
     (the Bach's bow 0.28 -> 0.15 m/s, -1.8 dB): the ear decides whether that is a cellist's.
  The takes, notes in Helmholtz within half their length: open strings 100 %, the legato phrase
  100 % (median 0.02 s), the Bach 83 % (0.045 s), the scale 86 %, the G's swell 86 % (its ff).
- **ff on the low strings is Helmholtz with a secondary slip**: the waveform (C2 and D3 at ff)
  slips once a period to ~8 v_bow and again, shallowly (2-3 v_bow), a quarter period after;
  `classify_motion`'s -2 v_bow threshold counts the second, so the tone set calls them multiple.
  Force x 0.7-1.4, the place x 1.25, the torsion don't remove it; the ff LTAS is 4.1 dB off
  Iowa's. Open: whether real cellos' ff has it (a bowing-machine measurement would say).
- **vibrato:** measured on URMP's cellists (`scripts/strings/cello_vibrato_urmp.py`): 223 notes,
  5.57 Hz (IQR 5.30-5.81), half swing 13.5 cents (IQR 10-16); deeper up the register (C2-B2 11.2,
  C3-B3 14.7, C4- 17.3: Hu et al. 2025's trend). W18's "28 cents width" is the same depth.

## CE6 pizzicato

`scripts/strings/cello_pizz.py` plucks four notes a string at mf and measures them as Iowa's
(`reference.pluck_measure`; reports/strings/cello/pizz/notes_mf.json, 13 notes matched). Session 2:
- **the release and the place** (`cello.PLUCK` slip 1.6 ms, the violin's 0.8; `PIZZ_X_M` 0.13 m,
  the violin's place scaled was 8.4 cm): the first 100 ms's centroid came within 0.4 harmonics of
  Iowa's (+1.9 before: too bright). The single harmonics stay 14-15 dB rms apart, note by note
  (+-20-38 dB): two bodies' resonances, not fittable to another cello;
- **the stop** (`cello.FINGER` k x 2.36, the tension ratio, so the stop gives as the violin's:
  T / k the same): the stopped notes' T20 x 1.08 of Iowa's (0.62 on the violin's k; x 0.75 with
  the wolf eliminator, CE3); the open
  strings x 1.09. The T60s x 0.4-0.5 (Iowa's late decay, 14-20 s on the G and D, likely its room
  and noise floor).
Open: pp / ff pizzicato, the left hand's.

## Status

2026-12-06 (branch `cello`, not merged; sessions 1-2 committed 1dca72f, 9f28ec4; session 3, the
wolf, on top):
- **Built:** CE1 (Mansour's strings, Valette's loss), CE2 (the body from the sources' peaks, the
  wolf mode at 175.1 Hz), tuning in situ and by the bow, CE4 (radiation fitted to Iowa), CE5 (the
  cellist's hand, W18's bow at a distance from the bridge, dynamics on the impedances with a
  dynamic power, URMP's vibrato, attacks and crossings), the wolf's acceptance test and the wolf
  eliminator (CE3: 8.4 g on the G's afterlength), CE6's pizzicato fitted to Iowa. Tests:
  tests/strings/test_cello.py (24, ~70 s).
- **The user's ear:** session 1's takes "moving in the right direction"; session 2's wolf "janky"
  (octave flips, beats) -> session 3: tame it as a cellist would first, changing the body kept as
  the fallback.
- **Checks against reality:** the tone 5.4 dB rms off Iowa's LTAS (pp 4.9, mf 4.8, ff 4.3; 5.1
  bare); the dynamic steps (pp -> mf 11.6 dB, Iowa 12.1; mf -> ff 4.1, 4.7); the wolf at the
  mode's note, bare; pizzicato's centroid (within 0.4 harmonics), its T20 x 0.75 (bare 1.08);
  URMP's vibrato.
- **Held notes (the tone set's 161):** Helmholtz pp 100 %, mf 92.5 %, ff 73 % (bare 100 / 96 /
  76; ff on the low strings: Helmholtz with a secondary slip, CE5).
- **Phrases (reports/strings/cello/listen/, -20 LUFS):** notes in Helmholtz within half their
  length: open strings 100 %, the legato phrase 100 %, the C scale 93 %, the Bach 83 %, the G's
  swell 86 %.
- **Open, in order:** (1) the eliminator by ear (reports/strings/cello/wolf/ab/): keep it, or the
  bare wolf, or the fallback (the body's mode moved / damped), the user's call; (2) ff's secondary
  slip; (3) the crossing's slowdown by ear (the Bach's bow 0.15 m/s); (4) the A's bowed
  flattening; (5) the torsion (M16's numbers, off); (6) thumb position, the extensions above the
  neck; (7) the viola and the bass on the same profile.
