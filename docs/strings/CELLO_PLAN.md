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

## Smoothness (session 4, 2026-12-07)

The user: the eliminator's A / B "a scratchy mess in both"; the cello "scratchy and bright sounding
in general and not nearly as smooth as a real cello". The slip counter (one slip a period =
Helmholtz) had passed those notes: it is blind to scratch, and the wolf report measured a steady
bow where the WAVs had the natural player.
- **The measure, against Iowa:** a held note's share of energy between its harmonics (60 Hz-6
  kHz, its pitch by a harmonic comb, the mask +-max(4 % f0, 1.2 % k f0, 1.5 bins)). Iowa's held
  notes: median 0.23 / 0.08 / 0.35 % at pp / mf / ff, every one under ~1 %. The model (the tone
  set, natural player, the thermal bow): 1.3 / 1.0 / 9.0 %, the worst tenth at ff 33 %. The share
  above 2 kHz was within 1-2 dB of Iowa's: the "bright" is the scratch's noise, not the body. For
  phrases, frame-wise periodicity (40 ms frames): Iowa's held notes 4-5 % of frames under 0.95.
- **What makes it** (eight bad notes, one cause off at a time): the thermal bow (W03, "full") the
  most, then the bow's wander (CNSM) at pp / mf; the rosin noise, the eliminator, the torsion
  hardly. The ribbon bow without heat is periodic but slips twice a period at ff (12 % Helmholtz)
  and its pp is 5-9 dB too bright in harmonics 7-12; the thermal bow's harmonic profile is
  Iowa's within ~1-3 dB. The thermal contact at 0.5 or 4 N: no better. Kept: the thermal bow.
- **The window:** a force sweep x 0.3-1.7 per string and dynamic (steady bow): the thermal bow is
  clean (Iowa's level) over a wide range; the player's ff forces sat at or past its top (C 7.1 N,
  clean to ~5; G 4.9, D 3.3, A 2.7 at their edges), the open C at mf under its bottom (double
  slips below 3.8 N). Wofford 2018 (W18): a note's force 1.7 +- 0.7 N, its maximum 2.5 +- 0.9,
  one 9.6 N over 1297 notes; per string C 1.8, G 1.9, D 1.7, A 1.6 N (speeds C 284 -> A 452
  mm/s); "nearly always plays with healthy margins from both the upper and lower limits".
- **Adopted: the loud forces** (`cello.LOUD_FORCE` 0.65 on f and ff, `FORCE_Z_POWER` (1.25, 0.85),
  `BOW_X_M` f / ff 54 / 49 mm): the tone set's ff 9.0 -> 0.65 % between the harmonics (worst tenth
  33 -> 4.8 %), its held notes in Helmholtz 73 -> 79 %; the mf -> ff step 4.1 -> 4.4 dB (Iowa 4.7;
  the lighter force alone 3.3, the nearer bow gives it back); the LTAS fit 5.0 dB rms; ff's share
  above 2 kHz 3.5 dB under Iowa's (darker). The phrases: the G's swell (to ff) rough frames 33 ->
  17 %; the mf phrases unchanged (the Bach 76 %, the scale 70, the legato 28, the open strings 31).
  The eliminator off (`ELIMINATOR_FITTED` kept): it cleaned the wolf's own note and roughened its
  neighbours.
- **Left, the thermal bow's narrow window at pp / mf:** (1) the open C at mf rough throughout
  (under the window's bottom at 2.7 N, where W18's cellist plays the C at 1.8 N, clean); (2) notes
  at an open string's pitch or harmonic (D3, G2, A3, C3, A2, G3) rough: the open string's sympathy
  (the open D detuned 50 cents: D3 on the C 8.6 -> 1.1 %, on the G 4.6 -> 0.9 %), which Iowa's
  cello plays clean (0.1-0.5 %); the ribbon bow takes them to 1-3 %; (3) the wander at pp. The
  bowed pitch is not it (the model's stopped notes -4 c at mf, Iowa's player's -13). Mansour's
  thesis (2016) judged the thermal model "not yet usable". Next: the thermal law (its memory,
  the contact on a cello string), checked on this measure; the violin shares the bow (the user
  suspects it is scratchy too, unverified).

## The friction law (session 5, 2026-12-07)

The user on session 4's phrases: the Bach "still pretty scratchy and not as smooth as a real cello";
the swell better at ff, "the sound doesn't break up as much, but it does start to flip to a higher
octave"; little difference in the open strings. Next: the bow's friction model.
- **The contact overheats** (steady player, held notes): at mf / ff it peaks at 50-66 K above
  ambient, ~20 % of the time past 40 K, where W03's friction stops falling (0.35); pp never gets
  there. Galluzzo 2004 (PhD thesis, Cambridge, 6.4, his bowing machine's cello) found W03's law
  faulty exactly there: past ~45 K a hot contact still makes heat while slipping, so the slip
  doesn't end when the Helmholtz corner returns ("rounded" motion, never seen in his
  measurements), and at low forces the slip lengthens instead of slipping twice; his remedy
  "extend the sloping portion ... down to zero, or close to zero" (6.4.3). Mansour's thesis cites
  him for "the thermal model is not yet up to the task".
- **Adopted: the law "g04"** (`thermal.law`, `cello.THERMAL_LAW`; the violin keeps "w03"): W03's
  slope carried on to 0.1 (51.8 K). On 15 held notes (steady player) the share between the
  harmonics fell 1.48 -> 0.59 % (median; floors 0.2 / 0.05: 0.70 / 0.58 %; Galluzzo's other
  remedy, mu 0.65 at ambient, 0.86 % and worse at pp), 13 -> 15 of 15 in Helmholtz; the
  sympathetic D3 on the C 8.4 -> 1.1 %, the open C's ff double slip gone.
- **pp:** never hot, still rough (2.45 % median of 10): neither the rosin noise nor the open
  strings' sympathy (muted: no better); the bow speed doubled 0.48 %, speed and force doubled
  2.6 %, the bow 30 % nearer 0.58 %: the slow bow sat at the top of the window (Schelleng's
  maximum goes as v / beta). Adopted (`cello.PP_FORCE`, `BOW_X_M`): pp at W18's mean distance
  (72 mm, mf's) and force x 0.7: 0.49 %, the level +0.3 dB (a grid of distance x force x speed).
- **The pitch drifts** (a new measure, `drift_audio`'s: the pitch of each 0.25 s window, its sd
  within the note): Iowa's held notes 0.9 c at mf, 1.6 c at ff (40 / 34 notes); the model's (18
  notes, natural player) 4.4 c with W03, 7.0 with "g04" (the whole-note texture smears with it:
  C3 on the C at mf 28 % whole, 1-4 % in 0.25 s windows). The cause is the bow's place wander
  (off: 2.2 c): the bowed pitch is bistable against the place (A2 on the C, mf, steady bow: +5 c
  up to 2 mm nearer the bridge, -36 c beyond), the flattening (Schumacher 1994: 1-3 %, "pitch
  wavering" to violinists, Galluzzo) switching on and off. The compliant hair makes it bistable:
  rigid hair or the torsion hold it (-35 / -45 c). Not a grid artifact (the jumps don't follow
  the grid spacing). The force's per-string power at mf (1.25 -> 1.0 / 0.85) hardly moves it and
  slows the open C's attack (0.08 -> 0.23 / 0.41 s): kept.
- **Adopted: W18's place wander** (the cellist's distance sd within a note, 2.2 +- 2.3 mm, for the
  violinists' 1.7 mm scaled by the string length, 3.6): drift 7.0 -> 4.9 c.
- **The torsion, tried and left off:** on a steady bow it removes the bistability, and with the
  natural player on 18 notes the drift 3.8 c; but the tone set's G and C notes went rougher (mf
  G2 0.6 -> 15 %, ff B2 on the C 1.4 -> 20 %, the G's ratio 4.9 (provisional) near its 5th
  harmonic; Mores' 5.54 and Matusiak's 6.2 no better than off).
- **The tone set** (161 notes, natural player; session 4 -> 5, Iowa): between the harmonics pp
  1.27 -> 0.47 % (0.23), mf 0.91 -> 0.83 % (0.08; worst tenth 6.05 -> 3.55), ff 0.64 -> 0.67 %
  (0.35); Helmholtz pp 100 -> 90.5 %, mf 96 -> 98, ff 79 -> 97; the LTAS 4.85 / 4.74 / 4.32 dB
  rms (5.0); ff's share above 2 kHz 1.6 dB under Iowa's (3.5); the steps pp -> mf 11.3 dB (12.5),
  mf -> ff 5.1 (4.7). The open strings' bowed pitch +4 / -1 / +2 / +1 c (the tuning kept).
- **The phrases** (rough frames under 0.95): the open strings 31 -> 21 %, the scale 70 -> 59, the
  swell 17 -> 14.5, the legato 28 -> 26, the Bach 76 -> 76. URMP's real cello parts score 34-81 %
  (11 parts, median ~57): on phrases this measure doesn't separate a cellist from the model.
- **The swell's octave flips are the attacks:** its notes' sustain is Helmholtz (1.0 slips a
  period); the first 0.1-0.5 s slip twice (the octave above), worst at ff and pp, and some
  endings as the bow slows.
- **The wolf under "g04"** (`cello_wolf.py notes`, bare): out of Helmholtz 7 -> 4 of 36, F3 itself
  on the C (mf 5.5 %, f 45 % of periods with a second slip) and on the D (55 / 71 %); F3 on the
  G and E3 on the C clean now. With the eliminator (`ELIMINATOR_FITTED`): 0 of 36, the A / B's
  texture F3 on the C at f 23.6 -> 2.9 %, on the G 5.4 -> 0.4, on the D 1.3 -> 0.15, its
  neighbours unchanged; the tone set mf 0.83 -> 0.74 %, ff 0.67 -> 0.71, the LTAS +0.2-0.3 dB;
  pizzicato's decay and the crossing onto the open D as session 3 measured. Off until the user's
  ear (reports/strings/cello/wolf/ab/).

## The attacks (session 6, 2026-12-07)

The user on session 5's renders: the eliminator "seems like it's doing something now which is
good" (adopted: `cello.ELIMINATOR = ELIMINATOR_FITTED`), the dynamics better, the Bach as it was.
Next: the attacks' octave flip, then ideas for a smoother tone.
- **The acceleration matched to the force** (`PROFILE["ATTACK_ACCEL"]`): Guettler's attack diagram
  asks a force for an acceleration; the cello's forces were cut at pp (x 0.7) and f / ff (x 0.65)
  in sessions 4-5, its accelerations were still the violinists' (Schoonderwaldt's soft / neutral /
  strong attacks). Scaled by the same factors: (0.2, 0.35), (0.5, 1.5), (0.7, 2.6) m/s^2. On the
  string (6 notes x 5 seeds, slips twice a period in the first 0.3 s) pp 35 -> 22 %, ff 16-23 ->
  8-13 %; lower accelerations trade the octave for a slower start (ff x 0.3: 3.9 % but 0.12 s to
  Helmholtz, Guettler's acceptance 50 ms; pp clamped by the attack's 0.4 s).
- **Against Iowa** (a new measure on the radiated sound, the same on both: from the onset, 30 ms
  frames, the odd harmonics' energy over the even ones 6 dB or more under the sustain's, the
  share of the first 0.3 s; 10 notes on the four strings): Iowa pp / mf / ff 14 / 2.7 / 13.7 %,
  in 3 of 10 notes each (its pp open G 53 %, ff A3 on the A 93 %); the model (3 seeds) 13.9 /
  7.8 / 3.4 %, in 18 / 15 / 7 of 30. Lower accelerations raise it on this measure (x 0.4: 10.9 /
  18.8 / 11.4 %), higher lower it a little (x 2.2: 7.4 / 5.3 / 1.3 %): the matched ones are
  inside Iowa's range, kept. The model's octave is spread over more notes than Iowa's.
- **The swell** (dynamics_g2, 5 seeds, per stroke): the f / ff strokes 8-12 % (session 5's
  accelerations, what the user heard) -> 4-5 %; the pp stroke at its start 27-38 % (Iowa's pp
  open G 53 %). The sustains carry no octave: their odd / even balance 7.9-8.8 dB against Iowa's
  open G 4.7-7.8, no frame 6 dB under.
- **The texture's source** (mf, 0.5 s windows, so the pitch's drift is out: C / G / D 1.06 /
  0.48 / 0.37 % between the harmonics, Iowa 0.24 / 0.08 / 0.05; the A as Iowa's): below 500 Hz
  near Iowa's; at 0.5-2 kHz 8-18 x, in the gaps' middles (broadband) and the skirts. With every
  noise off the engine is periodic (0.002 %); the rosin's grain (`player.ROSIN_NOISE` 0.03, the
  violin's fit to Philharmonia's violinist, VIOLIN_PLAN.md VN4) makes most of the gaps (0.34 ->
  0.09 % off; x 0.5 0.19, x 2 0.63), the slow wander the skirts (0.34 -> 0.13 %), the arm's tremor
  a little; each alone leaves about half (9 mf notes, C / G / D). Iowa's floor holds its room's
  background, so it bounds the cello's own from above: the model's rosin is past it.
- **Tone set** (eliminator on, the attacks matched; 161 notes): between the harmonics pp 0.45 /
  mf 0.74 / ff 0.74 % (Iowa 0.23 / 0.08 / 0.35); Helmholtz pp 90.5 %, mf 100, ff 100; LTAS 5.13 /
  5.02 / 4.50 dB rms (the eliminator's +0.2-0.3). The wolf 0 of 36 out of Helmholtz. Phrases'
  rough frames: the open strings 16.7 %, the scale 57, the swell 13.2, the legato 24.5, the Bach
  73 (listen/; before/ now holds session 5's).

## The stopped notes' force, the rosin, the bow's place (session 6, 2026-12-07)

The user: still scratchier than Iowa even with the rosin's grain off. Held mf notes, measured on
the radiated sound in 0.5 s windows (the floor between the harmonics, its 0.5-2 kHz part, the
share above 2 kHz, the pitch's sd in 0.1 s windows) against Iowa's same notes:
- **The player's variations are not the fault, the string's response to them is:** with the
  rosin off, taking out the place / speed / force wander or the tremor one at a time leaves most
  of the floor (0.130 % median of 9 notes -> 0.068-0.138); all of them out, 0.001. Nor the contact:
  rigid hair 0.110, hair x 4 0.106, one contact point 0.439, no thermal law 0.383, the point bow
  0.219. Nor the stop: its damping x 0.25-16 and stiffness x 0.25-4 leave the stopped notes'
  pitch sd at 8.4-9.4 c.
- **The stopped notes' pitch jumped:** 30-40 c within a held note on E3 / A2 / F2 / B3 (sd ~10 c;
  the open strings 1 c, Iowa's ~1), sitting 20-40 c flat; the floor follows the pitch's range
  (r 0.71 over 48 windows). The bow at a distance from the bridge (W18) raises beta on a stop
  (A2 on the C: 0.10 -> 0.18) and lowers Schelleng's maximum (~ v / beta) to the stop's share; the
  map's force then sat at the window's top (the flattening, flipping with the wander).
- **Adopted: the force follows the stop** (`player.STOP_FORCE`, None for the violin;
  `cello._stop_force`, `STOP_FORCE_POWER` 1: x speaking / open length, held below `BOW_KNEE_M`,
  glided as the bow's place): 10 stopped notes' pitch sd 5.2 -> 2.2 c, floor 0.35 -> 0.19 %, the
  level -0.6 dB, all Helmholtz; A2 on the C -31 -> +2 c, E3 on the G -19 c (Iowa's -21). Cellists
  keep "healthy margins from both the upper and lower limits" (W18 7.1.2).
- **Adopted: the rosin's grain x 0.25** (`PROFILE["ROSIN_NOISE"]`, the violin keeps 0.03), the
  user's choice by ear (reports/strings/cello/rosin_ab/, texture_ab/).
- **Adopted: the bow x 0.6 nearer the bridge** (`BOW_PLACE`: mf 72 -> 43 mm, the force x 1 / 0.6,
  each note at its share of the window; W18 9.3 "closer to the bridge ... more force"): the open
  D's floor 0.082 -> 0.024 %, A2 on the C's pitch 5.6 -> 2.3 c; 90 mm the worst. The user
  (bowplace_ab/): "90 is definitely the worst, 43 sounds pretty good". W18's cellist's per-note
  means 66-74 mm, the notes 18.8-102: inside a cellist's range, nearer than that one's habit.
- **On the new defaults** (9 notes C2 / A2 on the C, G3 / E3 on the G, D3 / A3 / B3 on the D, A3 /
  E4 on the A): between the harmonics 0.063 % (Iowa 0.081), at 0.5-2 kHz 0.034 (0.061), pitch sd
  1.6 c (1.0), the share above 2 kHz Iowa's median but 6.1 dB rms per note. The C's two notes stay
  noisy (0.48 / 0.36 %, Iowa 0.12 / 0.09) and 9-11 dB bright, bright even with every noise off: the
  body, not the noise.
- **The unknowns swept** (the strings are measured, M16; the body above 320 Hz is not: no open
  cello admittance exists): the string loss's second match 3 / 5 kHz, the bridge's Q x 0.5 / 2, the
  tremor x 0.5: no change. The bridge's mass x 2 (provisional 16 g): 0.019 %, the C 0.33 / 0.21,
  brightness rms 5.3 dB. The statistical modes' mass x 0.5 (provisional 0.36 kg): 0.008 %, rms
  4.6 dB, the G's notes noisier. The statistical draw (`BODY_UNIT`, one plausible cello of many):
  unit 2 puts the C's notes on Iowa's (0.10 / 0.10 %, rms 4.8 dB) and G3 at 0.35 %; units 3 / 4
  between. The body moves the trouble from note to note: it is to be chosen on the whole tone set.
- **Next (the user starts it; the machine is busy):** a body search, draws x the statistical
  mass x the bridge's mass, each refitted for radiation (CE4) and scored on the tone set's 161
  notes against Iowa (the floor, the share above 2 kHz per note, the LTAS), the best two or three
  rendered beside the present body for the ear. Then the routine (tuning --verify, tone render /
  compare, texture, wolf, pizz, listen, tests) on the defaults above, not yet run on them.

## The engine in Rust (session 6, 2026-12-07)

The user's call (2026-12-07, "we could port now and do the main run when the computer frees up"):
the body search's hundreds of renders. `engine.simulate`'s loop is in `crates/tutti-strings`
(`bowed.rs`, every branch of the reference: the ribbon and the point, hair springs and waves, the
thermal laws, the rosin, torsion, stopping fingers with their pulp, plucking fingers, the second
polarization, the stick, the landing's scaling), bound as `tutti_engines.bowed_run`;
`tutti/strings/violin/engine_rust.py` builds the same setup (the operators on the state's layout,
the body's exact step, the thermal law's numbers, `thermal.law_params`) and returns the reference's
outputs. `engine.simulate(..., engine="rust")`; `cello.ENGINE = "rust"`, the violin keeps the
reference.

- **Agreement** (tests/strings/test_bowed_rust.py, 9 phrases covering the branches): to 1e-10 of
  each output's peak on most, 1e-7 on the point bow without the ribbon. The engines part at the last
  bit (numpy's dot products go through BLAS, whose order the port can't follow) and the slips grow
  it: on a chaotic attack ~100x per 25 ms, smoothly (1e-22 at the first sample apart, 1e-16 by 30
  ms, 1e-7 by 80 ms, whole by 0.15 s): rounding's growth, not a jump. The phrases are short and the
  tolerance 1e-6. The banded operators (`Band`, by diagonals) sum each row in CSR's order: bit for
  bit with the CSR loop (a Rust test).
- **Speed** (one thread, with the user's other job running): the cello 0.54 s per second of sound
  against Python's ~7 (13x); the body's eig (0.5 s, 766 modes) is cached per body in
  `engine_rust`. test_cello.py ~30 s (Python 112 s). A body candidate's 161 notes (~320 s of sound)
  ~3 min on one core.
- **Caches:** `cello_tone._key` adds the engine crates' hash (`engines.source_hash()`) while the
  cello's engine is Rust. The worktree has its own `.venv` (its `tutti_engines` built there; the
  main checkout's untouched).
- **What the tests found on session 6's defaults (bb724c8, committed without them):** two tests
  still asserted W18's 72 mm (updated to `BOW_PLACE`); the open D 6.2 c sharp at mf (limit 3; the
  tensions were tuned by the bow at the old place: the routine's tuning); and the onsets slowed.
  The slurred G -> D crossing's time to Helmholtz, six seeds' median, 0.088 s before session 6:
  0.18 s with the rosin x 0.25 alone, 0.18 with the bow at 43 mm alone, 0.19 with all (the stop's
  force changes nothing here); cellists 0.04 s (CE5). F3 on the D with the eliminator settles at
  0.70 s, not by 0.60 (one slip a period 86 % of 0.6-2 s, the test's 95 %). Less grain, and the
  nearer bow's narrower window, let the string wander longer before it catches. The two tests
  fail, kept as they are: the user's call (accept the slower catch, or look for what a cellist
  does at the crossing that the player doesn't).

## The cellist's bowing (session 7, 2026-12-07)

The outside opinion ([CELLO_TONE_FABLE.md](../fable/CELLO_TONE_FABLE.md),
[HANDOFF_CELLO_BOWING_ADOPT.md](../fable/HANDOFF_CELLO_BOWING_ADOPT.md)) found the Bach's
"beginner struggling to get a sound out" in the bowing: every note of the Bach is a slurred
crossing, `CROSS_SPEED` 0.5 bowed the whole piece at 15 cm/s, with the open G at 3.2 N, 43 mm from
the bridge (21 N s/m; W18's cellist 5.0 N s/m at 70 mm). Three of those values had been fitted to
the time from rest to Helmholtz, which ranked the user's verdicts backwards three times; the pitch
held after the start ranks them all. Adopted (the user approved `bach_fullspeed_6`: "a million
times better", "sounds good to me"):

| | now | was | source |
|---|---|---|---|
| `PROFILE["CROSS_SPEED"]` | 1 (the bow not slowed) | 0.5 | the violinist's; the user's ear |
| `BOW_PLACE` | 1.0 (72 mm at mf) | 0.6 (43 mm) | W18 Table 6.2, 70 +- 8.8 mm |
| `FORCE_SCALE` (new) | 1.3 (G 1.4, D 1.2, A 1.1 N at mf) | - | by ear inside the user's 1.0-1.7 N on one string; W18 1.7 +- 0.7 N |
| `FORCE_Z_POWER` | pp 1, mf 0.25, f 0.6 | mf 1.25, f 0.85 | mf: W18's small lean (heard); pp / f below |
| `ROSIN_NOISE` | x 0.25 | x 0.25 | kept (the user: "didn't change too much", free to change) |

**The lean by dynamic.** The approved take was heard at mf. W18's lean (Z0 ** 0.25) kept at pp and
ff starved the low strings on the tone set: pp C / G at 0.2 N, 13 of 18 notes out of Helmholtz
(pp 16 of 42 in all, 4 before), ff's C at 2.0 N, 5 of 10 out. Schelleng's minimum goes as Z0 ** 2,
his maximum as Z0, so soft playing wants the lean. `scripts/strings/cello_force_power_probe.py`
(161 notes x 5 schedules, mf at 0.25 in each): pp 1 or 1.25 -> 4 of 42 out; f 0.6 or 0.85 -> ff 2
of 66 out; the lesser powers chosen (less force for the same counts). The power is interpolated
on the A-referred force between the map's pp, mf and f points, and held at mf's down to mf's force
times the stop's lowest factor (0.58), so stopped mf notes keep the heard lean (before, below mf's
point they read as softer).

**Checks (bars 1-4 of the Bach, seeds 7 and 8, `fable_cello_onsets.py v0 --conds defaults`).** On
the new defaults the take reproduces the approved one: the same force per string (1.38 / 1.17 /
1.08 N), speed (0.28 m/s), every rate equal, the median start 0.084 against 0.086 s (rounding).
After the retune and the lean by dynamic: forces 1.39 / 1.17 / 1.08 N, pitch after the start
+10.8 c median (+9.2 before the retune), within 50 ms 33 % (31).

**Re-fits.** The tuning by the bow, again (`cello_tuning.py`: at the new forces the open C bowed
+6.8 c, the A -2.5 c; now -0.3 / +1.1 / -0.5 / +1.4 c). The tone set (161 notes): Helmholtz pp
90.5 %, mf 96 % (C's D3 and C#4), ff 97 % (2 on the C); LTAS rms off Iowa 5.1 / 4.9 / 4.5 dB (5.1
/ 5.0 / 4.5 before); pp 11.2 dB under mf (Iowa 12.1). The radiation is not refitted: the approved
take's curve was computed against today's `radiation.json`, and the refit is option B's (next).

**Tests.** `test_slurred_crossing_reaches_helmholtz_quickly` (the D's time to Helmholtz) became
`test_slurred_crossing_holds_its_pitch`: the D within 10 c from 0.35 s, the bow not slowed. The D
lands on its octave for 0.2-0.35 s first (the "second note", CELLO_TONE_FABLE.md option G), on a
knife's edge: before the retune all eight seeds settled, after it (the D 0.5 c lower) seed 1 holds
the octave through the note; one seed of six is allowed and the comment says why.
`test_force_leans_on_heavy_strings_when_soft` checks the three powers. 25 of 25 pass (the open
D's tuning and F3's onset, failing on session 6's defaults, pass again).

**The swell** (`dynamics_g2`, the open G vel 0.15 -> 0.9 -> 0.2): the pitch held on 6 of 7 notes;
the first (vel 0.15, under pp) lands on the octave in every bowing, session 6's too; ff (4.8 N)
Helmholtz, where the approved bowing's was raucous.

**For the ear:** reports/strings/cello/bowing/ (README there): the Bach, the scale, the legato
phrase, the open strings and the swell, raw and through the approved take's curve.

## The body and its radiation (session 7, second half, 2026-12-07/08)

The user asked whether the approved take's curve (a fixed third-octave EQ) was hiding mistakes, and
chose to fix the physics instead, the smooth leftover to be the microphone's, not tuned away.

**The split** (`scripts/strings/cello_split.py`, reports/strings/cello/split/): the curve each
dynamic asks of the model against Iowa is the same (pp / ff within 1.7 / 1.1 dB rms of mf's), so the
gap is linear (body, radiation, microphone), not the bowing; per note the free curve takes the
LTAS from ~10 to ~5 dB. Pizzicato asks another (5.6 dB off mf's).

**Measured cellos.** Wofford 2018 (thesis) measured two cellos' bridge mobility (2 x 2) and
radiativity (Pa/N, 160 cm in front, a room): Figs 2.8-2.10 digitized from the PDF's vector paths
(`scripts/strings/digitize_wofford_2018.py`, data/datasheets/wofford_2018_*.csv with provenance).
`cello_body_check.py` compares; `cello_body_fit.py mobility` fits the body to the horizontal
mobility with ZW14's wolf peak (-25 dB) as a constraint: `WOLF_KG` 0.319 (M16's measured cello
0.31), `A0_KG` 5.08, the bridge 8.86 g at 1093 Hz, Q 2.11, `mass_stat_kg` 1.10; mobility 7.8 ->
2.8 dB rms off the two cellos' mean (they differ by 2.4). `cello_body_fit.py radiation` fits the
signature modes' areas with their signs (all 32 sign starts; `SIG_AREA_M2`): 3.0 dB rms. Bare, the
wolf now breaks only F3 on the C; with the eliminator all 36 wolf notes are Helmholtz.

**The string's source is right.** With the body and Wofford's radiation the model was 15-17 dB
off Iowa's LTAS (dark above 2 kHz): the old Iowa-fitted radiation (statistical areas rising, the
signature modes at 17-38 %) had made up for it. Iowa over Wofford's radiativity implied a sawtooth
bridge force; the model's is 11-23 dB under one at 2-8 kHz, and no single knob in the string
changes that (`cello_corner_probe.py`: string loss, hair stiffness, a rigid end, the ribbon). But
Wofford's bridge piezos measured a professional's played bridge force (Sec. 8.5, Table 8.11, the
harmonic centroid and tristimulus over 20 harmonics), and the model's is at or above it
(`cello_richness.py`, reports/strings/cello/body/richness.json):

| | mu | T_high (h6-20) |
|---|---|---|
| a sawtooth | 5.56 | 0.37 |
| Wofford E-flat2 on the C (measured, 4 takes) | 2.83-3.40 | 0.11-0.18 |
| model E-flat2 pp / mf / f | 3.44 / 3.74 / 4.18 | 0.18 / 0.22 / 0.26 |
| Wofford E-flat4 on the A | 2.37-3.05 | 0.08-0.14 |
| model A64 pp / mf / f | 2.45 / 3.72 / 4.32 | 0.07 / 0.20 / 0.26 |

**Iowa is the outlier.** Two more recordings of real cellos (`cello_reference_check.py`,
reports/strings/cello/body/references.json, .png): the Philharmonia's cello (held notes, extracted
from the "Strings" zip to `real instrument samples/Philharmonia strings/cello/`) and URMP's 11 cello
stems agree with each other and not with Iowa: Iowa sits 8-10 dB over both at 1.5-3 kHz (its
microphone). They and Iowa agree that the model, on Wofford's law, was ~18 dB dark above 5 kHz
(Wofford's curves end at 5.1 kHz; the law's slope there was an extrapolation). Below ~100 Hz the
references disagree (Philharmonia and Iowa fall 25-30 dB from the 99 Hz band to 78 Hz, a studio low
cut or the cancellation below A0; URMP, in a room, doesn't), so nothing is fitted there.

**The radiation's top, fitted where Wofford can't pin it** (`cello_radiation_fit.py --free stat knee
slope --write`): the statistical modes' level, knee and slope fitted to Philharmonia (pp / mf / ff,
150 Hz-11 kHz), A0 and the signature modes kept at Wofford's fit (A0: see below), Iowa and URMP held out. The knee
went to its bound (12 kHz): the statistical areas rise as f^0.8 through the band.

| dB rms, 150 Hz-11 kHz | Wofford's law | fitted |
|---|---|---|
| Philharmonia pp / mf / ff (fitted) | 10.2 / 8.6 / 9.5 | 3.0 / 3.3 / 2.6 |
| URMP mf (held out) | 9.0 | 3.6 |
| Iowa pp / mf / ff (held out) | 15.9 / 11.8 / 11.6 | 10.1 / 7.2 / 6.9 (Iowa vs Philharmonia: 8.4 / 7.3 / 6.9) |

**A0's level.** The listening takes, screened before the ear, boomed: the 99 Hz band 27-30 dB over
the midrange (the open G's 98 Hz on A0's 97, the Bach's pedal), the approved take +8.5. Philharmonia
and URMP agree on that band (the model 16 / 19 dB over them; they part only below it), so A0's area
is fitted too, from 90 Hz (`--free air stat knee slope --fmin 90 --write`): `air` 0.13 (A0's area at
13 % of the fit to Wofford, whose room at one position can lift a ~95 Hz peak), the 99 Hz band now
-0.6 / +0.2 dB off Philharmonia / URMP; above 150 Hz unchanged (3.3 / 3.9 dB rms). The law in
config/strings/cello/radiation.json; whole-range rms off Philharmonia 3.4 / 5.5 / 5.7 dB, off Iowa
11.0 / 9.5 / 9.0 (Iowa off Philharmonia: 8.4 / 7.3 / 6.9).

**The muffle (2026-12-08).** The user on the raw after takes: "a lot better, but ... a little
muffled like we're missing some top end". All three recordings found the model 4-8 dB short at
2-2.5 kHz. Not the bridge: its resonance swept over Zhang 2016's in-situ range (1200-1500 Hz, three
cellos; ours fitted at 1093 Hz) moves the 2 kHz residual -8 -> -6 dB at best and worsens the
mobility (`cello_radiation_fit.py --bridge HZ Q`). It was the body's radiativity: holes of 13-14 dB
at 1.9-2 kHz and 2.5 kHz, neighbouring statistical modes (signed random areas) cancelling. Averaging
over directions (the modes summed in power) fills ~2 dB of it; the rest is the draw. Twelve draws
(`body.unit_modes`), each with the radiation refitted: draw 10 best on every check (Philharmonia 2.6 /
2.3 / 1.6 dB rms, draw 1 3.6 / 3.3 / 2.7; URMP held out 3.0, draw 1 3.8). `BODY_UNIT` 10, retuned
(bowed within 1.5 c), the tone set re-rendered (100 % Helmholtz), the radiation refitted (air 0.14,
stat 19.1, knee 8.3 kHz, slope -1.04): 1.6-3.2 kHz within 2.5 dB of Philharmonia at each dynamic,
whole-range 2.6 / 4.9 / 5.1 dB rms, mobility 3.6 dB off Wofford's cellos. Against the approved take
the 2-2.5 kHz bands went -8..-10 -> -2..-5 dB; 150-400 Hz still ~10 dB heavier (Philharmonia's
balance, not Iowa's): the next lever if the ear still hears it dull.

**Pizzicato for the ear** (`cello_pizz_listen.py`, reports/strings/cello/pizz/listen/): invented
phrases beside the Philharmonia cellist's pizzicato phrases and Iowa's; the model's plucks measure
dark at the top (open strings 10-16 dB under above 2.5 kHz).

**The open C's start** (the user: "a bit slow to speak"; `cello_open_c_probe.py`): it started in
multiple slipping for 0.35-0.41 s (the others settle in 0.05-0.08 s). Guettler's attack asks a force
for an acceleration in proportion to Z0 / f0 (C 22.3, G 10.2, D 4.6, A 2.6 x 1e-3 kg), and the map's
lean gives the C only x 1.3 the A's force: the margin ran out on the C alone. The cellist keeps the
G's margin on the C (`cello.ATTACK_STRING`, the C's acceleration x 0.46; `player.ATTACK_STRING`, a
hook, None for the violin): mf 0.48 -> 0.12 s to Helmholtz, f 0.47 -> 0.07 s, 6 of 6 seeds, the
pitch at -0.3 c. W18's force on the C (x 1.15) adds nothing at mf / f. pp's open C from rest stays
slow (0.58 s; x 1.3 force fixes it but holds it 6 c flat): open.

**Pizzicato** on the new body (`cello_pizz.py`): the early harmonics 18.2 dB rms off Iowa (14.4
before), 9 notes matched (13): its pluck was fitted to Iowa's (bright) recording on the old body;
the low C's plucks don't fall 20 dB in the window. Open: check against Philharmonia's pizz.

**Tests.** `test_eliminator_splits_and_lowers_the_wolf` asked the band's max to fall to 45 %; on
the new body the band's max is B1+ near 200 Hz, so it now checks the split (peaks either side of
175 Hz) and the wolf's band (49 % of bare). New: `test_wolf_peak_at_its_measured_level` (ZW14's -25
dB +- 1), `test_mobility_within_woffords_cellos` (< 4 dB rms off their mean).

**For the ear:** reports/strings/cello/body/listen/ (README there): raw before (session 7's bowing
commit) / raw after (this), and the approved curve take as the reference.

## Articulations: setup and baseline (session 8, 2026-12-08)

[CELLO_ARTICULATIONS_HANDOFF.md](CELLO_ARTICULATIONS_HANDOFF.md) step 1. The cellist's
articulation files are extracted beside his ordinary notes (untracked).

**`philharmonia` takes the instrument.**
- What changed:
  - `samples(..., instrument=)`;
  - `ANALYSIS`: the cello's zero padding x 8, so a harmonic's ±3 % band holds bins at C2, and
    envelope windows of at least C2's period;
  - `trill_track`: YIN, since the band method fails where C2 and D2 are 8 Hz apart;
  - `phrase_notes`.
- The violin's 1467 measured numbers are bit for bit.
- `player.STRING_NAMES` carries the score's `sul:` marks: a cello `sul:G` was playing on the C.
- A bow tilted between two strings takes the smaller `ATTACK_STRING` factor of the two. Before,
  double stops and chords crashed on the cello.

**The baseline** (`scripts/strings/cello_articulations.py baseline`;
reports/strings/cello/articulations/baseline/README.md has the table):
- Trills, accents, slides, `sul:` and ponticello worked as they stood.
- Broken or wrong:
  - the tremolo multiple-slipped on every stroke;
  - the staccato played 2 of 14 notes in Helmholtz;
  - tasto and flautando sat nearer the bridge than the cello's ordinary place (the violin's 62 mm);
  - the natural harmonics on C3 and G3 didn't speak;
  - spiccato and ricochet used the violin's bow;
  - the mute isn't built for the cello.

**The cellist's references** (`reference`; reports/strings/cello/articulations/reference.json):

| what | his figure |
|---|---|
| tremolo, phrases | mp 11.75 strokes a second (one phrase); ff 12.32-12.92 |
| tremolo vs his ordinary notes (66 pairs) | floor +20.0 dB, h1 -2.97, centroid x 1.29, swing 6.82 dB |
| trills (18 of 23 readable) | 13.98 notes a second (13.44-15.24); changes 14 ms |
| staccato | 0.442 s apart; rise 81 ms, fall 128 ms, end -28.5 dB |
| spiccato | 0.409 s apart; 57 / 108 ms, -26 dB |
| détaché | 0.54 s apart; 88 / 185 ms, -28.2 dB |
| au talon | 0.533 s apart; 82 / 126 ms, -30.7 dB |

His colour marks against his ordinary notes:
- sul tasto x 1.05;
- sul ponticello x 1.79 (h1 -12.6 dB);
- con sordino: a 5.4 dB dip at 2-2.5 kHz;
- harmonics x 0.86, speaking 77 %;
- col legno tratto: -3 to -6 dB over 0.6-4 kHz.

## Tremolo, trills, staccato, martelé, accents, portato (session 8, 2026-12-08)

Step 2. Fitted with `cello_articulations.py notes`, which plays single notes at his pitches and
spacing. The values are in `cello.PROFILE` with their sources.

**Tremolo**
- **`TREMOLO_FORCE` x 0.6** (the violin's x 3). Against his ordinary notes:

  | force | floor | h1 | centroid | swing |
  |---|---|---|---|---|
  | his | +20.0 dB | -2.97 | x 1.29 | 6.82 |
  | x 3 | +33.6 | | x 1.10 | 8.3 |
  | x 1 | +23.0 | -1.38 | x 1.10 | 6.83 |
  | x 0.7 | +22.1 | -3.07 | x 1.14 | 6.51 |
  | **x 0.6** | **+21.2** | **-3.05** | **x 1.19** | **6.87** |
  | x 0.5 | +21.3 | -3.62 | x 1.24 | 6.29 |

  The violin's "darker tremolo" miss doesn't arise here: his tremolo is brighter than his ordinary
  note, and ours follows.
- **`TREMOLO_RATE`** is his phrases' rates, mp 11.75 and ff 12.56. The mp figure rests on one phrase.
  - The violin's rate falls with the dynamic; his rises.
  - A 1.5 s test note reads 12.67 or 11.33, whatever the map: a tremolo plays a whole odd number of
    strokes (19 or 17), so the map can't be checked finer on such notes.

**Trills: `TRILL_RATE` 14.0** (his 13.98).
- Ours reads 13.72 on 13 notes.
- Our changes take 8 ms, his 14 ms. The time is set by `FINGER_CLOSE_S` / `FINGER_OPEN_S`, which
  every note change shares, so a refit is the user's call.

**Staccato**
- **`STACCATO_STOP_S` 0.15** (the violin's 0.1) at the violin's share 0.4. The envelope's error (peak
  to the next note):
  - 3.35 -> 3.01 dB;
  - swept over 0.25-0.5 x 0.06-0.2: the best was 3.01, the worst 7.92.
- **`REST_TURN_ATTACK` on** (the violin's study, off there). A stroke whose bow already stopped on the
  string starts as an attack from rest at the cello's acceleration. Before, it went through the
  legato change's force dip at the violinists' 7.6 m/s^2.
  - Strokes in Helmholtz (8 notes x 6 strokes): median 0.17 -> 1.0.
  - The phrase: 2 -> 14 of 14 notes.
  - The envelope's error: 3.01 -> 3.14 dB.
  - It touches only strokes that start from a stopped bow, so the ordinary tone doesn't move.
- **Known miss: the open strings ring after the stop.**
  - Ours is -15 to -20 dB at the next note; his is -24 to -34. Our stopped notes fit (F2 -29, E4 -26).
  - In the model the resting bow is a lossless spring (`HAIR_K_N_M`), so it damps too little.
  - A hair damping would act on every note: an option for the user, unsourced as yet.
  - It is also why the texture is rougher: 0.49 rough frames against his 0.17-0.34.

**Martelé: still the violin's** (bite x 2.5, 6 m/s^2, provisional). He has no martelé; it is fitted
against his au talon (ff, at the frog).
- The envelope's error is 2.1 dB: rise 50 ms against 82, fall 197 against 126 ms.
- **Known miss: the strokes slip more than once a period.** Bites 1-2.5, 3 or 10 m/s^2, with or without
  the restart from rest: none fixes it.
- Its texture, 0.28 rough frames, is inside his au talon's 0.13-0.35. The ear decides.

**Accents and portato / louré: the violin's**, with no reference of his.
- Accents: 14 of 14 notes in Helmholtz.
- Louré: 12 of 14 notes in Helmholtz.

**For the ear:** reports/strings/cello/articulations/{tremolo,trill,staccato,martele,accent,portato}/listen/
(READMEs there), each invented phrase beside his files where he has them.

## Double stops and chords (session 8, 2026-12-08)

Step 3. There's no reference recording, so the check is physics and practice, as the violin's was.
Run with `scripts/strings/cello_doublestops.py held`: 12 pairs on every string pair, each held and each
note alone.

**Motion and force**
- 24 of 24 voices are in Helmholtz (the notes alone 95.8 %), the wolf's F3 too (A2/F3, F3/A3, F3/D4,
  Bb2/F3).
- Each voice's force follows its own string's impedance: C 2.21, G 1.77, D 1.39, A 1.25 N.

**Fixes**
- A bow tilted between two strings crashed on `ATTACK_STRING[string]`; it now takes the smaller factor
  of the two.
- `chord_hand` now tunes a stopped note pure to an open string in the same double stop. F3/A3 was 410 c;
  now 386.5 (pure 386.3). The violin's chord tests pass.
- Two stopped notes keep the old rule: C3/E3 392 c, G3/B3 390 c.

**Levels**
- Each string's own fundamental is within 0.1 dB of its level alone. The exception is the open C,
  +1.8 dB: alone it starts multiple.
- The radiated G3 in B2/G3 is 8 dB under its level alone, and C3 in E2/C3 3.4 dB under. Alone, the open
  string below rings in sympathy: G2's second harmonic is G3, C2's is C3. In the pair that string is
  stopped, so the ring is gone. This is physics, not a fault.

**For the ear:** reports/strings/cello/articulations/doublestops/
- held pairs;
- an invented phrase in sixths and thirds (11 of 12 top voices in Helmholtz);
- rolled three- and four-note chords at f (4 of 4).

`play` classifies only the top voice. The periodicity texture measure doesn't apply to two pitches.

## The tremolo's scratch (session 8, 2026-12-08)

The user, on tremolo/listen/: the weakest; "very scratchy like there's either too much force or
the bow is moving too slow".

**What the stroke is:**
- A sine at the dynamic's mean speed: ~1.6 cm a stroke at mp, ~3.2 cm at ff.
- The bow passes through zero 24 times a second, and a force held through those slow turns is above
  what the string can take at that speed.
- No stroke settles into Helmholtz at any setting: a stroke's middle (~55 ms) is 4-5 periods of a
  low note. So the slip count can't steer this.

**Swept** (`cello_articulations.py notes`): the stroke's speed x 1-3 against the force x 0.4-1.5. On
his spectral measures every setting lands within a few dB of him.

**New option: `player.TREMOLO_TURN_DIP`** (off on the violin). Each reversal is treated as a legato bow
change: the force falls to `CHANGE_FORCE` at the turn, back to full at the stroke's peak, as |sin|.

**Five variants for the ear** (tremolo/ab/, since deleted): A (the default: speed x 1, force x 0.6,
no dip), B / C (the dip at force x 1 / x 0.6), D / E (speed x 2, without / with the dip). **The
user (2026-12-08): the first listen was premature, the default "is totally fine now, we can go
with that".** A stays; the dip is kept as an option, off.

## Vibrato (session 8, 2026-12-08)

The user: "build in vibrato". The violin's expressive rules (VN5a, Elman) were off for the cello, which
played URMP's mean (5.57 Hz, ±13.5 c) on every stopped note.

**Now the cellists' own rules, measured as Elman's were** (`scripts/strings/cello_vibrato_rules.py`
on URMP's 11 cello parts, the dataset's pitch tracks):
- **The hand** (81 long vibrated notes, reports/strings/cello/vibrato/hand.json). Their swing is ~0.5 of
  the middle's for the first 0.2 s, full by 0.35 s, and narrows over the end. Fitted through the same
  windows (`hand`, rms 0.064):
  - `VIBRATO_ARRIVE` 0.45;
  - `VIBRATO_HOLD_S` 0.25: new in `player`, 0 for Elman, so the violin is unchanged;
  - `VIBRATO_GROW_S` 0.03;
  - `VIBRATO_END` 0.3 over the last `VIBRATO_END_S` 0.6.
- **The cycles** (28 notes): period sd 4.9 %, swing sd 18.4 %, lag-1 correlation 0.43 (Elman's 8 %,
  17 %, 0.33).
- **Which notes:** notes under 0.5 s are vibrated about half the time (swing median 7 c); 0.8 s and
  more, 86 % (13.6 c).
- **The style** "urmp_cellists" (config/strings/cello/vibrato_rules.json; 884 notes, 5.8 dB rms):
  - level 14.1 c at 5.5 Hz;
  - no phrase-end effect, no taper in faster notes;
  - `dyn` 0: URMP marks no dynamics.
- **Open pitches:** G2, D3 and A3, when long or slurred from below, are stopped on the string below
  (`vibrato_rules.CELLO_OPEN_MIDI_LOWER`, the violin's habit).
- **On:** `violin_meditation.CELLO_VIBRATO_RULES` (the user asked for it; heard next).
- **Checked on the render** (YIN on the notes' middles): the D4 at 14.9 c, the stopped A3 and D3 at
  10.9 and 11.3 c (open before: 0.7-0.8). URMP's long notes: 13.6.
  - `vibrato_rules.pitch_curve` (the violin's harmonic-sum tracker) over-reads the cello's model
    takes ~1.7x (the sine take's D4 23.6 c for its 13.5): use YIN on the cello.
- **For the ear:** reports/strings/cello/articulations/vibrato/ab/, the rules against the old sine, beside
  two URMP cellists.
- **Not built:** per-note vibrato marks (non vib., molto vib.: the Philharmonia cellist's x 1.05 / x 0.97
  centroids, step 7) and a dynamic's effect on the swing.

## Sul tasto, sul ponticello, flautando, harmonics, the mute (session 8, 2026-12-08)

Step 4. The reference is `cello_articulations.py colour`: the Philharmonia cellist's colour files against
his own ordinary notes at the same pitches (centroid ratio, h1, the floor between the harmonics, third
octaves; reports/strings/cello/articulations/colour.json). The fits are `notes` at his pitches and
dynamics.

**Sul tasto and sul ponticello** (`cello.PROFILE`):
- `TASTO_X_M` 0.11 m, the fingerboard's end (the cello's ordinary place is 72 mm). Centroid x 0.98, h1
  +0.19 dB, floor +5.2 dB. His (2 phrases, p): x 1.05 (0.92-1.18), -0.58, +2.5 (-0.2 to 5.9). The
  violin's 62 mm gave x 1.00 with the floor -2.6 dB: no veil.
- `PONT_X_M` 6 mm with `PONT_FORCE` 1.0 (the note's own force). Centroid x 1.51, h1 -18.2 dB, floor
  +0.3 dB. His (1 phrase, ff): x 1.79 (1.40-2.34), -12.6 (-26.7 to -5.5), +2.5. The violin's 8 mm at
  force x 2 gave x 1.31, darker than his.
- Every figure sits inside his quartiles. Ponticello's notes slip more than once a period, as near the
  bridge they should.

**Flautando:** the violin's (tasto distance, force x 0.5, speed x 1.5). Centroid x 0.93, h1 +0.48, floor
-3.3 dB; 6 of 14 notes in Helmholtz. He has no flautando file, so only the ear judges it.

**Natural harmonics:** they all speak. The baseline's "C3 and G3 don't speak" was the measure: 0.1 s
windows smear a partial over ±20 Hz, wider than the ±3 % band at C3. `philharmonia.ANALYSIS["cello"]`
now reads at least 100 periods (`harm_cycles`; the violin unchanged). Every harmonic is 100 % of
windows (E5 88 %), his own re-measured 89.6 % (77.1 % before). In the spectra the open string's
fundamental is 74-84 dB down. Artificial harmonics need the thumb (step 8).

**The mute** (`cello.MUTE_KG` 2 g, `MUTE_F_HZ` 2.8 kHz, `MUTE_Q` 6; `simulate(mute_kg=)`): the violin's
model, a mass on a compliant clip on the bridge's top (`body.with_mute`).
- Fitted by `scripts/strings/cello_mute.py`. The target is his con sordino phrases (C2, f and p; 42
  notes cut from them) re his ordinary notes in third octaves, both re 400-1250 Hz.
- The model is the body's pressure per bridge force on a sawtooth's lines at those notes, muted re open.
  The muted radiativity is exactly R / (1 + Y Z), R and Y the open body's radiativity and admittance and
  Z the mute's impedance (k + c s) m s / (m s^2 + c s + k). So the grid needs one eigen-decomposition,
  1 min where the state-space way took hours; `--check` agrees with `with_mute` to 4e-9.
- Rms 1.78 dB over 630 Hz - 8 kHz (no mute 2.72, a rigid mass 2.92-4.79). The optimum is shallow:
  1.5-2 g at 2.5-2.8 kHz, Q 6-9, all within 0.05 dB.
- His dip, -4.5 dB at 2 and 2.5 kHz, is ours -3.0 and -5.4. His 5-8 kHz rise (+2.6 to +4.3 dB re the
  mids) is ours +0.8 to +1.4; no clip gives it. It is likely how he bows muted (closer to the bridge, to
  get the sound back), not the mute: not fitted.
- The violin's mute is 1.3 g, 1.1 kHz, Q 2.5. The cello's 2 g is a fit, not a maker's weight
  (design: fitted).
- The bowed phrase muted re open at f and p reproduces the fit's bands within 0.2 dB (README's
  table): the sawtooth's estimate holds for the played notes.
- For the ear: reports/strings/cello/articulations/mute/listen/.
- `listen` re-rendered every listening folder on today's defaults (it takes `--only`, not `--kinds`),
  so step 2's folders now carry the cellists' vibrato rules. Same seed, nothing else changed.

## Spiccato, sautillé, ricochet (session 8, 2026-12-08)

Step 5. **His spiccato** (`reference`; 10 phrases, all mf, repeated notes, a bow each): 0.41 s apart (2.4 a
second, a slow spiccato), attack 57 ms, peak to -10 dB 108 ms, -26 dB at the next note. Against his staccato
(-28.5 dB at the next note) spiccato is +2.5 dB: the string rings on (the violinist's +4.8).

**The cello's bow** (`cello.PROFILE`; the violin's bounce model, `player.bounce_contact`):
- `BOW_MASS_KG` 80 g (web: maker and retailer figures, ~80 g; the violin bow's 60).
- `BOW_BALANCE_M` 0.184, `BOW_J_KG_M2` 0.0066, `HAIR_TENSION_N` 71: no source gives a cello bow's
  (Guettler's CISM lecture, read whole, gives only the violin bow's; its one cello remark is the little
  finger nearer the frog). Provisional: the violin bow's geometry scaled by length (0.72 / 0.745) at 80
  g, the violin's tension per hair times W18's 190 / 160 hairs.
- The bounce is ~11 % under the violin bow's at each point (4.5 / 9.0 / 14.6 Hz at 0.10 / 0.25 / 0.40 m
  on the G).

**The place on the hair** (`SPICC_HAIR_RANGE_M` (0.26, 0.45)): the violin's rule (the bounce 2.5 Hz over
the note rate) clamps at the frog for his 2.4 a second, where a contact lasts ~120 ms. Swept on 8 of his
pitches (`notes --kinds spiccato`, `--set SPICC_HAIR_M=`):

| | attack (his 57 ms) | contact | peak to -10 dB (his 108) | envelope rms |
|---|---|---|---|---|
| violin's bow, the rule | 91 ms | 119 ms | 202 ms | 7.93 dB |
| cello's bow, the rule | 75 | 122 | 168 | 7.37 |
| 0.18 / 0.22 m | 50 / 55 | 81 / 70 | 315 / 314 | 8.2 / 8.18 |
| **0.26 m (adopted, the rule's floor)** | **52** | **59** | 288 | **6.74** |
| 0.30 / 0.36 m | 44 / 40 | 50 / 40 | 284 / 213 | 6.79 / 6.3 |

0.26 m gives his attack and A & G's mechanical contacts (40-60 ms), near their typical point (the hair's
middle, 0.30 m here). Faster notes still move toward the tip by the rule.

**The fall is the open item:** no place shortens it. After the bow leaves, our strings ring at ~30 dB/s
where his fall ~65 dB/s: -12 to -19 dB at the next note against his -22 to -31 (open strings -17 to -20).
Our staccato has the same excess (-20 dB at the next note, his -28.5; "Tremolo, trills, ..." put it on the
resting bow). Spiccato over our own staccato is +3.5 dB (his +2.5): the stroke is right, the free string's
tail is shared. Our free decay was fitted to Iowa's pizzicato (T20 x 1.08) on the old body; step 6's
refit measures it against his pizzicato. A change there moves the tone: the user's call.

**His phrases are not repeated notes:** each is a chromatic wedge out from the named note, 0.41 s apart
(`phrase_notes`), so the onset figures hold and the colour is per note. `colour` now reads
`arco-spiccato` too: against his ordinary notes, centroid x 0.925 (0.73-1.05), h1 +0.2 dB.

**The colour and the roughness** (`notes` now compares the strokes' spectrum with our ordinary note):
centroid x 0.93 (his x 0.925), h1 +1.1 dB. The floor between harmonics is compared absolute, re the
harmonics: his ordinary notes carry the room's floor, ours are cleaner.

| | floor (his -39.6, -47 to -28) | centroid | attack | envelope | H / M / R |
|---|---|---|---|---|---|
| adopted (`SPICC_PEAK` 2, his speeds) | -25.7 dB | x 0.93 | 52 ms | 6.74 dB | 21 / 35 / 44 % |
| `SPICC_PEAK` 1 | -33.9 | x 0.885 | 65 | 8.48 | 10 / 58 / 31 |
| `SPICC_PEAK` 1.5 | -30.7 | x 0.875 | 61 | 8.30 | 25 / 44 / 31 |
| `SPICC_SPEED` x 1.5 | -29.1 | x 0.893 | 72 | 8.15 | 19 / 52 / 29 |
| both x 1.5 | -31.7 | x 0.938 | 55 | 7.90 | 4 / 69 / 27 |

The cello's strokes are rough where the violin's were 3-6 dB too clean. No setting reaches his floor,
and the cleanest costs the attack. The landing force stays Demoucron's (sourced); A / B for the ear:
reports/strings/cello/articulations/spiccato/ab/ (`AB["spiccato"]`).

**Open:** ricochet (every bounce raucous, 3 of 16 notes without a contact; `RICOCHET_*` the violin's),
sautillé at 6.4 a second (mostly raucous or multiple). Session 9: "Ricochet".

## Pizzicato's refit (session 8, 2026-12-08)

Step 6. **On today's body** (`cello_pizz.py`, Iowa's single notes at mf): T20 x 1.35 open, x 1.68
stopped (session 7's x 1.21 / x 2.08 on the intermediate body; single takes scatter x 0.9-6.8); the
early harmonics 16.7 dB rms off Iowa's (Iowa the bright outlier).

**Against the Philharmonia cellist** (`scripts/strings/cello_pizz_phil.py`, new: his two phrases' own
pitches, 0.7 s apart, at p and ff; per note the first 100 ms in third octaves re 250-1000 Hz, and the
level 0.3 / 0.6 s after the peak; reports/strings/cello/pizz/phil/):
- shape rms (630 Hz - 8 kHz) 4.7 dB at ff, 6.9 at p; 6.3 / 8 kHz -9 / -9 (ff), -12 / -17 dB (p);
- the decay: +11.2 / +20.6 dB over his at 0.3 / 0.6 s (ff; his -22.7 / -37.5), +6.8 / +8.9 (p).

**The pluck's colour** swept (`sweep1.sh`): the place 0.09 / 0.11 / 0.16 m (0.13 adopted) and the slip
0.8 / 1.2 ms (1.6): shape rms 3.6-8.7 dB, every one 7-16 dB dark at 6.3-8 kHz; each moves 1.6-3 kHz first
(at p to +10 dB over his). The top is likely the real fingertip's click as it leaves the string, which
the smooth pad doesn't make: new physics, not a refit. Kept as fitted at CE6.

**The ring is the finding.** His plucks fall ~60 dB/s, as his spiccato's tails do; ours about half
that, on Iowa too. The same free decay makes our staccato and spiccato tails 8-13 dB long. Candidates,
both moving the bowed tone (the user's call):
1. the finger's damping (stopped notes only): `FINGER` is the violin's r 30 kg/s with k x 2.39
   (CE6's fit to Iowa's stopped decays, on the old body);
2. the string's own loss (every note; Valette's, CE1), or the bridge's (the body refit, session 7,
   changed what the string loses into the body).

**Left-hand pizzicato** (`lh_pizz`, "+"): works on the cello as on the violin (`LH_PIZZ_FORCE` 0.6,
provisional; no reference records one). **Snap pizzicato** is step 7's new contact.

For the ear: reports/strings/cello/articulations/pizz/listen/ (a walking line, a melody at p, left-hand
pizzicato, his two phrases).

## The ring (session 9, 2026-12-08)

CELLO_ARTICULATIONS_HANDOFF_2.md A. Code: `scripts/strings/cello_ring.py` (per-partial decay rates, dB/s from
a line over each harmonic's STFT track 0.04-0.45 s after the peak, for the Philharmonia cellist's plucks,
Iowa's and ours; and the model's predicted loss per partial split into the string's own (the scheme's
Valette fit), the bridge's (4 Z0 Re Y per round trip) and the stop's (a Kelvin-Voigt end, 4 Z0 r / ((Z0 +
r)^2 + (k / omega)^2) per round trip)), `cello_pizz_note.py` (one note beside Iowa's and his),
`cello_stop_pitch.py`, `cello_ring_probe.py`, `cello_ring_seeds.py`; `--finger` on `cello_pizz.py` /
`cello_pizz_phil.py`, `FINGER=(k, r)` in `cello_articulations.py --set`; `cello.set_finger`. Reports:
reports/strings/cello/ring/.

**The diagnosis** (median dB/s by octave band; the prediction matched the model's measured rates within a few
dB/s, so the split is trusted):

| stopped notes | 125 Hz | 250 | 500 | 1 k |
|---|---|---|---|---|
| the Philharmonia cellist | 58 | 66 | 61 | 66 |
| Iowa | 31 | 39 | 45 | 65 |
| ours (session 8's stop) | 4.5 | 12 | 37 | 100 |
| of which the stop | 0.7 | 2.7 | 9.4 | 26.5 |

Open strings: ours 8 / 13 / 34 at 125 / 250 / 500 Hz, Iowa 8 / 18 / 20, his 12 / 35 / 58 (the references
disagree; left alone). The stop's corner k / r was ~1.4 kHz (k 2.6e5 N/m, r 30 kg/s: the violin's finger
scaled by tension), so below it the absorption fell as omega^2 and the low partials of stopped notes rang
3-7 x too long. The references' stopped-minus-open loss is about flat in dB/s over the partials: an
absorption per reflection flat in frequency, a stop with its corner under the notes. The user heard ours as
"very open ... almost like a fretted instrument".

**The new stop** (`cello.FINGER` k 5e4 N/m, r 100 kg/s; swept k 3-8e4, r 60-150, sweep1/2.sh):

| | Iowa stopped T20 | his p 0.3 / 0.6 s | his ff 0.3 / 0.6 s |
|---|---|---|---|
| session 8's stop | x 1.68 | +6.8 / +8.9 dB | +11.2 / +20.6 |
| **k 5e4, r 100 (adopted)** | **x 0.71** | **+2.9 / +7.0** | +8.3 / +15.6 |
| k 4e4, r 80 | x 0.65 | +1.2 / +5.6 | +6.0 / +14.1 |
| k 3e4, r 60 | x 0.53 | -1.5 / +3.7 | +4.6 / +12.7 |

Single notes (`cello_pizz_note.py`, level re the peak at 1.2 s): F#2 on the C -14.6 -> -29.2 dB (Iowa -31.7), E3
on the D -23.1 -> -39.1 (Iowa -25.1). By string the C's stopped notes still ring x 1.3-1.6 of Iowa's and the
D's and A's x 0.6-0.8 (one stop for four strings; Iowa has 2-3 notes a string). His ff phrase stays long
(+8 dB at 0.3 s) and his notes scatter (his ff F#2 rings longer than ours, his ff E3 is gone by 0.3 s): he
damps some notes by hand, which our player doesn't.

**The stop's pitch:** a Kelvin-Voigt end far above Z0 moves the string's end by (T / k) / (1 + (omega r / k)^2),
not T / k, once omega passes k / r. On T / k (session 8's correction) every stopped note sat 8-23 c sharp on
the new stop; `stop_correction_m` now returns the shift per (string, offset) at the note's fundamental
(`player` takes a callable or the violin's tuple): +3.3 c median (session 8: +2.9), 20 of 20 in Helmholtz
(`cello_stop_pitch.py`).

**The bowed tone** (the acceptance list): `test_cello.py` 27 / 27 and the handoff's list 88 / 88; the tone
set's mf / ff third octaves within 0.9 dB (a touch brighter over 3 kHz: less absorbed at the corner), Helmholtz
100 / 100 %, pp 41 of 42 (C#4 25 semitones up the C at pp: 2 of 6 seeds in Helmholtz, was 6 of 6; F2, C3, G3
on the C and D4 on the G hold 6 / 6); the wolf 0 of 36 out of Helmholtz; the open strings' tuning unchanged.
Over 5 seeds: the Bach's stopped notes in Helmholtz 134 -> 130 of 200 (octaves 36 -> 39), the scale's 91 -> 86
of 105 (octaves 0 -> 5), the legato 40 / 40 (+1.8 c).

**The strokes:** spiccato's tail at the next stroke -13.1 -> -15.9 dB (his -26), its fall to -10 dB 292 ->
178 ms (his 108), the envelope 6.6 -> 4.9 dB rms; the open-string wedges don't move. Staccato's tail -20.2 ->
-20.4 (his -28.5): the free string's fix leaves it, so it is the resting bow's (or the open strings'
sympathy), not the free string's as session 8 thought.

**The user's ear:** the first A / B sounded the same: a bug (a pool's worker kept the last job's stop, so the
pizz and spiccato B files played on A's stop). Fixed (every job sets its stop); the user then: "stop9 sounds
proper, we can make that the default". Adopted; the old stop's renders deleted;
reports/strings/cello/ring/listen/ and articulations/*/listen/ re-rendered on it.

**Open:** the open strings (Iowa agrees with ours, the cellist doesn't); the player's damping between plucks;
a stop per string; staccato's resting bow.

## The stopped notes' lean (session 9, 2026-12-08)

The new stop absorbs more each period, so a stopped note needs more bow (Schelleng's least force grows with
the string's loss). Its two costs (reports/strings/cello/ring/costs/): C#4 sul C at pp fell to 2 / 6 seeds in
Helmholtz, and the C major scale's G-string notes went to the octave (8 notes on 5 seeds, 2 before). Real
cellists meet the same: high on a thick string at pp is a known hard spot, and they lean a little more on a
stopped note. First one lean on every stopped note (`cello.STOP_FORCE_GAIN`), reached by the first semitone
(no step between open and stopped). The sweep (`scripts/strings/cello_stop_force.py`, 5 seeds; C#4
over 6):

| gain | C#4 sul C pp | scale: clean of 140 / octave | Bach: clean of 320 / octave | legato of 50 |
|---|---|---|---|---|
| 1.0 | 2 / 6 | 113 / 8 | 207 / 71 | 48 |
| 1.15 | 5 / 6 | 123 / 1 | 227 / 58 | 48 |
| 1.3 | 6 / 6 | 117 / 2 | 242 / 47 | 49 |

At 1.3 (the user first: "1.3x seems to fix it") held pitch -0.7..+1.4 c, test_cello 27 / 27, the tone set
100 % Helmholtz at pp / mf / ff, the wolf 0 / 36 out of Helmholtz, levels within 0.4 dB; +1 to +1.7 dB above
4 kHz, -0.5 to -1 dB under 600 Hz. Then the user heard the scale "a bit scratchy" at 1.3 and asked for a
smarter lean, only where it is needed.

**The stop's loss as the lean (tried, dropped).** Schelleng's least force grows in proportion to the loss per
period, so the lean could be the new stop's loss over the old one's per (string, semitone)
(`scripts/strings/cello_lean_law.py`: the string's, the bridge's 4 Z0 Re Y and the stop's loss, the mean over
the first 4 harmonics). The ratio: C 1.5-2.2 in the first positions, 1.1 at C#4 (25 semitones); G 1.6-1.9 ->
~1; D 1.2-1.4 -> 0.8; A 1.1-1.2 -> 0.6 (high up the new stop, r 100 >> Z0, absorbs less than the old r 30).
As the lean (never under 1, the string from the bow's tilt), to the power 0.5 (the window's geometric centre)
and 1: C#4 3 / 6 and 3 / 6, the scale 114 / 4 and 94 / 2 (-4.3 c), the Bach 225 / 53 and 239 / 44, the
scale's force 1.38 and 1.54 N (1.3's 1.44). It leans where the scale lives and not on C#4, the note that needs
it: C#4's failure (both multiple and raucous seeds) isn't the loss. Dropped.

**The ramp (the user's shape; heard and made the default).** x `STOP_LEAN_LOW` 1.15 from the
first semitone (the scale's best), rising to `STOP_LEAN_HIGH` 1.3 from `STOP_LEAN_FROM` 5 to `STOP_LEAN_TO`
12 semitones up the string (the fourth position to the octave); design: swept. Same checks:

| mode | C#4 sul C pp | scale | Bach | legato | the scale's median force |
|---|---|---|---|---|---|
| 1.0 | 2 / 6 | 113 / 8 | 207 / 71 | 48 | 1.19 N |
| 1.3 | 6 / 6 | 117 / 2 | 242 / 47 | 49 | 1.44 N |
| ramp 1.15 -> 1.3, 5-12 | 6 / 6 | 121 / 1 | 227 / 58 | 47 | 1.31 N |
| ramp 1.1 -> 1.3, 5-12 | 6 / 6 | 115 / 4 | 221 / 64 | 47 | 1.27 N |
| ramp 1.15 -> 1.3, 3-10 | 6 / 6 | 114 / 1 | 226 / 58 | 49 | 1.18 N (legato) |

The ramp keeps C#4 and gives the scale its best count on 9 % less force than 1.3; the Bach keeps 1.15's
figures (227 / 58, between 1.0's and 1.3's). A / B for the ear: reports/strings/cello/ring/lean/ (Bach,
scale, legato at seed 7: `lean1.0`, `lean1.3`, `leanramp`). `cello.STOP_FORCE_GAIN`, a number, replaces the
ramp (studies only). The user heard the A / B: "that sounds good, let's make it the default". On the ramp:
test_cello 27 / 27; the tone set 100 % Helmholtz at pp / mf / ff (1.0: pp 97.6 %), rms off Iowa 9.5 / 8.1 /
7.9 dB (1.0 9.9 / 8.3 / 8.0, 1.3 9.4 / 8.1 / 7.8), levels within 0.2 dB of 1.3's, +0.7-0.8 dB above 4 kHz
against 1.0 (1.3 +0.8-0.9), under 600 Hz unchanged (reports/strings/cello/ring/tone_ramp/); the wolf notes 36
/ 36 in Helmholtz (ring/wolf_ramp.txt).

**Iowa's C#4 against ours** (the user: "a much different tone than ours"; `cello_cs4_tone.py`,
`cello_pp_harmonics.py`, reports/strings/cello/ring/cs4/). On C#4 Iowa's h2 / h3 sit 1 / 3 dB under its
fundamental, ours 22-25 / 29-37 dB, the Philharmonia cellist's (on the A string) 18 / 9-11 dB. Over 12 pp
notes D3-A4, h2-h6 re the fundamental, median: ours - Philharmonia +2.2 / -0.9 / +2.2 / +3.6 / +3.4 dB, ours -
Iowa -1.4 / -4.2 / -4.1 / -14.4 / -15.6, Iowa - Philharmonia -2.6 / +0.7 / +1.7 / +21.3 / +13.1. No
systematic gap: Iowa is the bright outlier (session 7), and a single note's harmonics differ by 15-20 dB
between any two cellos (their bodies' resonances; CE6's 14-15 dB rms). C#4's h3 (831 Hz) is the model's
own hole; Philharmonia's is 20 dB higher there.

## The fingertip's snap (session 9; the A / B awaits the ear)

CELLO_ARTICULATIONS_HANDOFF_2.md B. `scripts/strings/cello_pizz_click.py`: the 6.3-8 kHz band's envelope from
each pluck, his against ours. At ff (his p sits ~20 dB over the recording's background there) the top's
timing matches his (57 % of its first-100-ms energy in the first 5 ms, his 59 %), but it is 5 dB weak over
0-5 ms (-51.9 dB re 250-1000 Hz, his -46.8) and 6.4 dB weak after (-69.0, his -62.6), and falls faster (-21 /
-30 dB at 12 / 20 ms re its peak, his -15 / -17). The harp's sourced fingertip (`tutti/strings/harp/finger.py`;
Chadefaux 2012: the force falls over the slip, then the release is a step) says the string leaves the pad's
edge with force left; our pluck fades the grip to nothing. `Pluck.snap` (the share of the slipping phase after
which the string leaves, the grip left falling at once; 1 = before).

**The sweep** (Python reference; ff, the click measure's top re 250-1000 Hz over 0-5 / 5-100 ms, his -46.8 /
-62.6): snap 1 -51.9 / -69.0, 0.95 -50.8 / -59.9, 0.93 -46.0 / -58.4, 0.9 -45.3 / -56.0, 0.8 -37.3 /
-49.4, 0.5 -28.5 / -41.9 (a click: 83 % of the top in the first 5 ms, his 59 %). Steep: the step's size is
the grip left, which the fade's smooth curve keeps small until its end. The step also excites the string's
high partials (the 5-100 ms band rises with it), so the top's fast fall (session 9's -21 / -30 dB at 12 / 20
ms) is partly the fade's softness. On the handoff's check (`cello_pizz_phil.py`, his two phrases, the new
stop; Rust):

| snap | shape rms ff / p | 6-8 kHz (top) ff / p | 6.3 / 8 kHz ff | 1.6 / 2 kHz p |
|---|---|---|---|---|
| 1 (today) | 4.91 / 6.35 dB | -3.9 / -3.0 | -9.1 / -9.5 | +7.8 / +6.2 |
| 0.97 | 4.42 / 5.96 | -2.5 / -2.1 | -6.7 / -8.8 | +7.9 / +6.4 |
| 0.93 | 4.16 / 6.02 | -0.1 / -0.3 | -3.1 / -7.1 | +9.5 / +8.2 |

0.93 puts the top on his and the shape better at both dynamics; its cost, the piano's 1.6-2 kHz (already
over his) +2 dB. **The Rust port:** `Pluck.snap_n` in crates/tutti-strings (`bowed.rs`), the Python
reference kept; `test_bowed_rust.py::test_the_fingertips_snap` (snap 0.5) agrees, and the Rust figures at
0.93 equal the Python ones. **For the ear:** articulations/pizz/ab/ (`A_snap1`, `B_snap0.93`: the walking
line mf, the melody p, the left hand; 6-8 kHz +2 / +3 / 0 dB, the left hand's pluck is the stopping
finger's). The default stays 1 until the user hears it. The violin untouched (its `PLUCK.snap` 1).

## Col legno (session 9; battuto and tratto await the ear)

CELLO_ARTICULATIONS_HANDOFF_2.md D. Two new contacts on the cello only (the violin unchanged: its scores
never ask for them).

**His battuto** (`scripts/strings/cello_col_legno_ref.py` -> articulations/col_legno/reference.json; the
Philharmonia cellist's 18 `arco-col-legno-battuto` notes against his ordinary notes and Iowa's pizzicato):
-8.9 dB under his ordinary mp over the first 250 ms; the envelope -3.4 / -7.4 / -11.9 / -13.1 dB at 10 /
50 / 100 / 200 ms re its peak; -47 dB a second after; the centroid over 20-150 ms 2.65 harmonics; the
fundamental -7.9 dB under the strongest harmonic; almost nothing above 4 kHz in the first 10 ms (0.1 %).
A struck string that rings, darker and shorter than his pizzicato.

**The strike** (`engine.Strike`, `Controls.strikes`; `cello.STRIKE`; the player's `battuto` spans, the
note's string struck at `BATTUTO_X_M` 72 mm from the bridge at `BATTUTO_SPEED` by velocity): a point mass on
a one-sided contact (a spring and damper that only push), solved implicitly with the string as the
pluck is, then flying off on its own; the stroke leaves the string free (no damping at the note's end).
The stick's physics (`cello.STRIKE`'s comment: its bending, the bending wave's reach over a ~1 ms
contact, a Hertz contact across the grain) says 15-30 g and ~3.5e5 N/m, all provisional. That stick is
too dark: the contact lasts ~9 ms, set by the mass on the string's own spring (T / x + T / (L - x)), and
leaves the fundamental the strongest. Fitted (`scripts/strings/cello_col_legno.py`, his 18 notes):

| mass | centroid (his 2.65 harmonics) | h1 re max (his -7.9 dB) |
|---|---|---|
| 20 g | 1.78 | 0 |
| 8 g | 2.0 | 0 |
| 3 g | 2.0 | -0.9 |
| **1 g (adopted)** | **2.67** | **-8.6** |

The contact's stiffness doesn't matter (1e4-3.5e5 N/m within 0.1 harmonics): the string's compliance sets
the contact. 1 g is the hair touching first (a segment of the ~5 g ribbon) or the stick's tip, not the
stick's middle (design: fitted). The speed by velocity then fitted to his level (-9.0 dB, his -8.9).
**At the fit:** the centroid 2.62 harmonics, h1 -8.5 dB, -46 dB a second (his -47). **Left over:** the
envelope at 100 ms -7.7 dB (his -11.9: our ring holds up a little longer), and the first 10 ms above 4 kHz
1.3 % (his 0.1 %: our string struck near the bridge rings its top briefly). The place is the player's
(40 mm: louder by 3 dB and darker, centroid 1.9).

**The engine:** the strike is Python only (~11 x real time; `simulate` takes the Python engine for any
take with strikes, the Rust raises). A Rust port is a new engine path: **the user's call**.

**His tratto** (one phrase, `arco-col-legno-tratto`; `notes --kinds tratto`, 8 pitches, against his
ordinary notes): the centroid x 0.99, h1 -0.8 dB, the floor between harmonics +1.6 dB. The stick drawn
with a few hairs: `cello.tratto_friction` mixes dry wood on metal (0.4 / 0.3, provisional: model knowledge
of engineering tables) with the rosin's curve by the hairs' share `TRATTO_HAIR`, on the ribbon bow without
the rosin's heat (`simulate(tratto=True)`):

| hairs' share | centroid | h1 | floor |
|---|---|---|---|
| 0 (wood alone) | x 1.28 | -20.8 dB | +1.1 dB |
| 0.2 | x 1.47 | -12.1 | +3.3 |
| 0.5 | x 1.21 | -10.4 | +3.9 |
| **0.8 (adopted)** | **x 1.04** | **-3.9** | **+4.8** |
| 1 (rosin only) | x 1.07 | -5.1 | +6.2 |

Wood alone loses the fundamental (its narrow stick-slip window); the rest of the gap at 0.8 is the
heat-free ribbon's own roughness (rosin alone has it). Closing it needs a wood term in the thermal law (new
engine physics): **the user's call**.

**Heard (2026-12-08): "a stiff pluck", not a stick.** What the fit missed: his battuto has the body's air
mode (~95 Hz) as loud as the note's strongest harmonic over 0-150 ms (median 0 dB over 9 notes; his
ordinary notes -47 dB, so the strike's, not his room's); ours -20 to -32 dB. The suspect: his stick
strikes toward the top (the vertical polarization, pushing the bridge into the body), ours sideways
(the one polarization our string has); the 1 g fit is a flick, not a 15-30 g stick. The ear test first
(`scripts/strings/cello_battuto_boom.py` -> articulations/col_legno/boom/, `boom.json`; ~90 s): our take
plus A0 (97 Hz, Q 18) driven by our strike's force, one gain matching his median boom on the five notes
(his -8.8 / -11.2 / -3.2 / +3.4 / +4.9 dB, ours -0.6 / +3.9 / -5.8 / -3.2 / -4.2), with -6 / +6 dB rungs.
Not physics; if the boom is the stick, the build is the vertical polarization (the snap's too).
**Heard: the boom wasn't it** ("it still just sounds like a plucked string ... you hear the percussive
sound of something getting hit"; renders deleted, `boom.json` kept).

**The stick's own sound** (the second ear test, `scripts/strings/cello_battuto_stick.py` ->
articulations/col_legno/stick/, `stick.json`; ~90 s). Our stick is a point mass: it pushes the string
but can't ring or radiate, and the engine's strike starts at full force in its first sample (then
~1.7 ms on the string): an ideal hammer blow, which the string answers as a pluck. What his first 40 ms
has off the string's harmonics, by band (dB re all of 60 Hz-12 kHz; the five notes' medians):

| | 60-300 | 300-800 | 800-1500 | 1500-2500 | 2500-4000 | 4-8 kHz |
|---|---|---|---|---|---|---|
| his | -4.0 | -9.3 | -11.8 | -18.1 | -20.0 | -33.3 |
| ours | -12.9 | -16.2 | -25.2 | -20.0 | -23.7 | -30.4 |
| + the stick's modes | -8.4 | -9.7 | -19.9 | -16.4 | -25.7 | -34.2 |
| + the click | -5.5 | -6.5 | -14.1 | -20.6 | -27.2 | -34.0 |

The "whack" is 7-13 dB missing below 1.5 kHz, not a bright crack (his first 10 ms 1.8 % above 4 kHz).
Driven by our strike's force landing over a wood-on-metal Hertz time (0.5 ms, provisional): the stick
as a free-free round rod (0.72 m, r 4.5 mm, pernambuco 30 GPa / 1100 kg/m^3, Q 100, provisional; modes
81, 222, 436, 721, 1077, 1504, 2003 Hz ...) struck at 0.4 of its length, or the click (the force's rate
over 1 ms); radiation, hit and contact times swept against his bands (design: fitted). The stick keeps
his crest (19.5 dB, his 19.7); the click's spectrum is nearer but it is a spike (crest 30 dB: its
renders 7-8 dB under -20 LUFS, peak-limited). Not physics yet: if the ear hears a stick, the build is
the stick as a modal object in the strike's contact (and its radiation), a new engine path.
**Heard: neither.** The click "a loud click and almost inaudible string"; the stick "someone knocking on
a hollow wooden sphere with their fist". Renders deleted (`stick.json` kept). G12 confirms the stick
can't radiate it: a tapped bow's own sound is "almost certainly much less than" a tap on the bridge.

**The bow strikes** (the user, 2026-12-08: "the stick is obviously the bow ... if we just do what
actually happens in reality, the sound will naturally fall out of the physics"). Built
(`tutti/strings/violin/struck_bow.py`, `engine.StruckBow`, `cello.BATTUTO_BOW`; Python only, as the
point mass):

- **The bow**: an Euler-Bernoulli beam (Hermite elements) of the Tourte taper with its head and frog.
  **Replicated first**: G12 Table I's free violin bow (700 mm, 5.3 -> 8.6 mm, 22 GPa, 1200 kg/m^3, 1.2
  g head, 10 g frog), its seven in-plane modes within 0.1-1.7 % with and without the frog, 49.3 g (his
  ~49). **The cello bow**: G11 Fig. 6's Woolhouse cello taper (6.3 -> 9.4 mm, eq. 21, K 175 mm over 590
  mm, 720 mm), G12's wood, 80 g (web: 77-84 g; the frog 17.5 g the rest of a provisional 2 g head, 7 g of
  fittings, the hair's 4.7 g); it balances at 247 mm (the makers' ~230: the stick's own weight, left
  so). Modes 56 / 135 / 270 / 446 / 668 / 939 / 1253 Hz. The hair's tension isn't a compression of the
  stick (G12 Fig. 6: the in-plane stick mode stays "almost constant" as it tightens). Held at the frog
  (60 mm; a spring and damper to the arm, provisional), the stick's Q 10 (G12's held bow). Its
  effective mass at the hit over a contact's milliseconds ~10-20 g, the rigid swing's ~70 g.
- **The contact**: Hertz, wood across the grain (~2.2 GPa, E_L / 10, provisional) on the string's
  metal, crossed cylinders; Hunt and Crossley's damping (restitution 0.6, provisional), its rate centred
  as the string's scheme needs (a one-sided rate, and a name clash with the body's step factors, drove
  the first runs unstable). The bow swings about the hand, struck 0.35 m from the frog end (provisional),
  normal to the top: the string's vertical polarization (`engine.simulate(vertical=c)`).
- **What falls out**: the bow lands and stays ~25 ms on the string (the string 72 mm from the bridge a
  spring under its swing), 3.9 N at the old 0.38 m/s, then is thrown off: a spiccato's landing, not a
  flick. His recordings agree in kind: some of his notes have a small click ~3 ms in, a quiet stretch,
  and the ring 20-40 ms later. Off the harmonics his first 40 ms is now nearly matched below 300 Hz and
  at 0.8-1.5 kHz (the bow's modes reach the bridge through the string), short at 300-800 Hz (-19 dB,
  his -9) and over at 4-8 kHz (-22, his -33). Darker in the ring (centroid 1.3-1.5 harmonics, his
  2.65). The level rests on c, the vertical polarization's coupling to the body (unsourced for the
  cello): c 0.2 -> 1 +13 dB (c 1 at the old speeds is his level), a faster throw raises it linearly
  without changing the colour.
- **For the ear**: articulations/col_legno/bow/ (`scripts/strings/cello_battuto_bow.py`; ~2 min):
  `A_point_mass` (session 9's 1 g), `B_bow_c1` (c 1, the speeds as they were), `C_bow_c05` (c 0.5,
  speeds x 1.82: the same level), notes and ostinato, beside `real_battuto_notes`. `BATTUTO_BOW` stays
  False until the ear chooses.

**The rasp** (the user, 2026-12-08: "sounding a lot better", but the real one has the wound strings'
rasp, "the back of the bow slipping off the ridges"). Checks in the scratchpad (not in the repo), 3-5
notes, c 1:

- **His rasp is a burst, not a click.** His 2.5-10 kHz band, in 1 ms steps, rises over ~5 ms and holds
  until ~14 ms (4-14 ms -7 dB re the first 250 ms rms; 0-3 ms and 15-30 ms both ~-19). Ours is the
  reverse: a click at the touch (0-3 ms -11), then a decay (4-14 ms -16, 15-30 ms -26). The burst
  follows the contact's force. Its peak moves from stroke to stroke (1.9-3.6 kHz over his 18 battuto
  samples), unlike his arco / spiccato / pizz attacks, which all peak at the body's 1.8-2.2 kHz (ours
  too). So it is not a fixed stick mode and not the body.
- **The windings can't make it at a player's speeds** (built: `engine.ridge_height`, the slide's
  friction, `struck_bow.WIRE_D_M` / `SKEW_RAD` / `RIDGE_DEPTH`, `cello.BATTUTO_SLIDE`). The turns run
  around the string and the bow moves across it, along them. Only a skew moves it along the string:
  5 deg crosses 0.2 mm turns at ~150 Hz, over ~1 um of relief (a 4 mm stick on 0.1 mm wires). Nothing
  changed (the bands within 0.3 dB of no slide). The stick's own Q (10 / 40 / 120) changed nothing
  either. His first 10 ms is only reached with x 10 relief, 3 x the sideways speed and 30 deg skew, and
  then it rasps for the whole 25 ms contact.
- **The wood's grain can.** The bow moves along its own length, so the string's crown runs along the
  stick's surface, across its grain's rays (~7 per mm, provisional) at the stroke's 0.33 m/s: ~2.3 kHz.
  A seeded random relief there (the ridge path with the profile swapped, scratch only) gives a burst that
  follows the force, in his band. 2 um: 2.5-5 / 5-10 kHz -15..-21 / -25 (his -7..-13 / -14..-23); 6 um:
  -11..-17 / -15..-17. About 3-4 um would be his level (provisional: unsourced relief). Two faults
  remain: the touch's click is too strong (0-3 ms ~-10, his -19), and the contact lasts 25 ms where his
  burst ends by ~15 ms.

**The body's boom** (the user, 2026-12-08: another sample has a boom from the body answering the
blow; add it if the transfer through the bridge can be calculated). The path is in the engine: the
stick holds the string down, and the string's slope at the bridge pushes the top (the vertical
polarization, the body driven by F_h + c F_v). What is wrong is the body's answer to a vertical push.
**Paupy et al. 2025** (Archives of Acoustics 50(2) 235-242, Table 3; a cello's top under each bridge
foot, loaded by calibrated springs to the strings' deflection, interferometer): **bass foot 75 +- 4,
treble foot (soundpost) 171 +- 8 kN/m** (18-36 % softer after a luthier moved the post). In parallel
246 kN/m. Ours at c 0.2 is 3.74 MN/m (the modes' static compliance 6.68 um/N horizontal-referred,
x c^2), 15 x too stiff. One c matched to Paupy is 0.78. But one c doesn't make the boom
(`boom_db`, A0's band re the strongest harmonic, his median -3.2): c 0.2 / 0.78 / 1 give -15.7 / -15.6
/ -15.5, the level +11 / +13 dB. One number scales every mode alike. The physics is per mode: a push
from the side rocks the bridge (the feet opposed) and barely drives the breathing modes (A0 5.1 kg at
the foot in Wofford's fit), while a push straight down moves both feet together, which is what drives
A0 and the breathing modes. Each mode's vertical drive is (s / 2H)(1 + r) / (1 - r), with r the treble
foot's motion over the bass foot's, s the feet's spacing and H the bridge's height. That needs the
feet's motion per mode: Zhang & Woodhouse, "Motion of the cello bridge" (IOA) measured it (their
server answered 502). The engine change is small (a second input and readout on the body, Python
path). Paupy's two foot stiffnesses constrain the r's but can't fix them alone.

**Built, estimated** (the user, 2026-12-09: the paper is paywalled; "it's just a boom ... make it
plausible", tune it by ear):

- **The body's own vertical drive** (`engine.Body.bv` / `cv`, `body.Vertical`,
  `body.state_space(vertical=)`, `cello.vertical_gains`). The vertical polarization pushes the
  bridge's top. The bridge bounces on its legs and pushes each mode with g times its force, and the
  two polarizations' bridge steps are solved together (2 x 2). Python path only; the Rust path refuses
  it. Without `bv` the violin's scalar c is unchanged (the violin doesn't move: test_violin_pizz,
  test_bowed_rust pass).
- **The gains**: A0 `VERTICAL_A0_RATIO` times every other mode's single g, that g solved to Paupy's
  246 kN/m under the feet. 3 gives his boom (A0's band re the strongest harmonic, median -4.0 dB, his
  -3.2; x 1 -15.5, x 4 -0.2). A0's g is then 1.83 and the rest 0.61: the treble foot moving ~0.6 of the
  bass foot in A0 and ~0.16 in the rest (s / 2H ~0.44, provisional). With the bounce in series it is
  221 kN/m at the bridge's top.
- **The bridge's bounce** (`BRIDGE_BOUNCE_HZ` 2.5 kHz, Q 20, the rocking fit's 8.86 g; design: fitted
  to his battuto rings). A violin bridge bounces at ~2 x its rocking, and his battuto attacks ring at
  ~2.5 kHz (Q ~22) where his arco, spiccato and pizz attacks don't. Without it the push reached the
  modes unfiltered and the touch clicked (+2..+6 dB in the first 3 ms).
- **A bug on the way**: with the force on the modes directly, the sound lacked the force's direct
  part. A slow push then radiated its own deflection, 25 dB too loud below 150 Hz. With the bounce
  between them, the modes see only the bounce's spring and the sound has no direct part.
- **What it gives** (5 notes, x 3): the boom as above. The high band's envelope at 4-14 / 15-30 ms is
  -9.8 / -18.6 (his -7.3 / -18.5). The centroid is 3.2 harmonics (his 2.65; 1.5 before, dark). Left: the
  touch's click, 0-3 ms -4 dB (his -20), the contact's own (see "The rasp").
- **The bow is the default** (`BATTUTO_BOW` True: the user's "the stick is obviously the bow").
  `BATTUTO_VERTICAL_C` is gone. `BATTUTO_SLIDE` is off (the windings ruled out).
- **For the ear**: articulations/col_legno/bow/ (`scripts/strings/cello_battuto_bow.py`, ~3 min):
  `battuto_notes` / `battuto_ostinato` at `boom_x1`, `boom_x3`, `boom_x5`, beside `before_*` (12-08's
  bow, c 1 through the bridge's rocking) and `real_battuto_notes`. The ratio is the ear's.
- **Heard (2026-12-09): "x3 sounds good for the boom"** (the default; x1 / x5 deleted). "The hit on the
  strings sounds a bit loud": the touch's contact stiffness (`struck_bow.WOOD_E_ACROSS_PA`, provisional;
  a wound string's turns give under a point load too) softened. 5 notes, the high band 0-3 / 4-14 /
  15-30 ms, the centroid, the boom:

  | stiffness | 0-3 ms | 4-14 ms | 15-30 ms | centroid | boom |
  |---|---|---|---|---|---|
  | x 1 (as built) | -4.0 | -9.8 | -18.6 | 3.23 | -4.0 |
  | x 0.3 | -5.6 | -15.6 | -22.1 | 2.74 | -4.1 |
  | x 0.1 | -8.1 | -19.8 | -25.0 | 1.61 | -4.2 |
  | x 0.03 | -11.4 | -22.8 | -30.2 | 1.34 | -3.5 |
  | his | -19.6 | -7.3 | -18.5 | 2.65 | -3.2 |

  Softer quiets the whole attack, not only the click. The boom is unmoved. **Heard: 0.07 "about
  perfect"** (between 0.1 and 0.03), now the default (`struck_bow.CONTACT_SOFTNESS`, design: by
  ear). The ladder's renders are deleted; `cello_battuto_bow.py` renders the default.
- **Mars** (the user, 2026-12-09): `scripts/strings/cello_holst_mars.py`, the cellos' opening
  ostinato in 5/4 on the open G, 12 bars pp -> mf at 160 bpm. Written from memory, not from the score
  (bars, dynamics and tempo provisional). -> reports/strings/cello/repertoire/mars/.

**For the ear:** articulations/col_legno/listen/ (`battuto_notes` against `real_battuto_notes`,
`battuto_ostinato`, `tratto_line` against `real_tratto_phrase`, `ordinary_line`;
`scripts/strings/cello_col_legno_listen.py`).

## Ricochet (session 9; the hair point's A / B awaits the ear)

CELLO_ARTICULATIONS_HANDOFF_2.md C. `scripts/strings/cello_ricochet_probe.py`: per throw the solved peak and
its landings against the notes, per bounce its force against Schelleng's maximum, each note's motion, and
the take's sound (rough frames, the floor between harmonics per note).

**The take asked for the impossible.** Sessions 8-9's take was four notes a throw at 60 bpm, 4 a second.
A bow left to bounce in its upper half (0.45 m: 18-19 Hz) can't fly that long: the throw sits at its 3 N
cap, 7 landings fall against 4 notes, and some notes get no contact (the handoff's idea 1, confirmed). A
ricochet is a fast stroke (Guettler & Askenfelt 1998: onsets ~95 ms apart, ~10 a second; the violin's take
is 8 a second). At 8 a second (120 bpm) the throw solves under the cap (2.2-2.3 N) and every note gets its
landing (0, 0.13, 0.255, 0.375 s against 0, 0.125, 0.25, 0.375). The take is now 8 a second (`takes()`'s
`ricochet`, its own listening kind `ricochet`, with an arpeggio over the open strings).

**Not past Schelleng's maximum** (idea 2): the bounces' peaks are 1.5-2.5 N against F_max 4-8 N at their
speed and beta (open lengths). The remaining roughness is the landing's, as in spiccato.

**The hair point** (idea 3; 120 bpm, the scale, `--set RICOCHET_HAIR_M=`):

| hair point | bounce | Helmholtz notes | floor median (quartiles) | rough frames |
|---|---|---|---|---|
| 0.26 m | 9.7-10.2 Hz | 5 / 16 | -21.7 dB (-26.0 / -17.9) | 0.57 |
| **0.30 m (the hair's middle)** | 11.1-11.7 | **8 / 16** | -21.8 (-27.8 / -19.5) | 0.59 |
| 0.33 m | 12.2-12.9 | 6 / 16 | -20.5 | 0.65 |
| 0.35 m | 13.0 | 5 / 16 | -23.7 | 0.70 |
| 0.40 m | 15.3 | 2 / 16 | -23.4 | 0.70 |
| 0.45 m (the violin's) | 18.2-19.5 | 0 / 16 (5 too short to judge) | -24.7 (-27.3 / -18.8) | 0.70 |
| the same notes in spiccato | | 0 / 16 | -17.8 | 0.57 |

At 0.45 m the contacts are ~25 ms, too short for the Helmholtz motion to form (their force's peak half is
under 3 periods on 5 notes); at the middle the slower bounce holds each contact about twice as long, at
1.6-1.9 N. The sound measures barely move between hair points (the floor within 3 dB, and the short notes'
windows hold the last note's ring), and the ricochet is no rougher than our spiccato at the same rate:
the slip classes decide, as far as they can, and the ear decides. 150 bpm (10 a second) at 0.30 m: 3 / 16;
96 bpm: 2 / 16 (the throw at 2.4 N). **For the ear:** articulations/ricochet/ab/ (`A_hair0.45`,
`B_hair0.30`: the scale 0 / 7 Helmholtz notes of 16, the arpeggio 0 / 3, its low open strings' contacts
too short to judge), articulations/ricochet/listen/ (today's 0.45 m, his spiccato for colour). 0.30 m would
go in `cello.PROFILE` (`RICOCHET_HAIR_M`), the violin's 0.45 untouched.

**Sautillé** (6.4 a second): the same notes in spiccato at 96 bpm have no Helmholtz note at the adopted
landing force (`SPICC_PEAK` 2: floor -21.0 dB) nor at 1 x the map (-23.6 dB, every note multiple). It is the
spiccato's landing (Guettler's attack diagram: the bow already moving when the force arrives), decided by
the spiccato's A / B (articulations/spiccato/ab/), not apart.

## Part 1's remaining marks (session 9: E)

CELLO_ARTICULATIONS_HANDOFF_2.md E. Notation marks in `score` (shared with the violin: a score that doesn't use
them plays as before), each with a listening folder under articulations/.

### Vibrato marks

`mvib` (molto vibrato) and `nvib` (non vibrato), per note (`score.Schedule.vib_marks`,
`vibrato_rules.apply_marks`, applied in `violin_meditation.play` after the rules or a recording's vibrato).
**His marked files don't set a target** (`scripts/strings/cello_vibrato_marks.py` ->
articulations/vibrato_marks/reference.json): his single notes are too short to read a vibrato (0.2-0.5 s
active, under 2.5 cycles), and of his three C2 phrases (YIN per held note) the "non-vibrato" one is vibrated
(6.25 Hz, ±13.8 c, 79 % of notes) as much as the "molto-vibrato" one (6.45 Hz, ±11.9 c, 67 %), while his
con sordino phrase is the flat one (±2.2 c, 12 %). So:
- **non vibrato:** no swing; an open-pitch note marked `nvib` stays on its open string.
- **molto vibrato:** the URMP cellists' widest ordinary vibrato, the 90th percentile of their 151 long stopped
  notes (reports/strings/cello/vibrato/notes.json): swing x 1.43 (19.0 c against the median 13.3), rate x
  1.14 (6.25 Hz against 5.5); a note the rules leave still is vibrated from the style's level. The violin
  takes the same ratios (provisional).
- **On the render** (YIN, articulations/vibrato_marks/listen/model_marks_compare): D4 plain 5.5 Hz ±9.7 c,
  molto 6.4 Hz ±17.9 c, non ±1.8 c; F3 ±10.0 / ±16.0 / ±1.1 c.
- Takes: `model_marks_compare` (D4 and F3 each plain, molto, non), the lyrical phrase all molto and all non,
  his molto and non phrases. Test: `test_violin_vibrato_rules.py::test_the_scores_vibrato_marks`.

### The mute mid-piece

`sord` marks the notes under "con sord." (`score.muted_spans`: each run of them from the middle of the rest
before it to the middle of the rest after it). A mute goes on and comes off only in a rest, and the body is
linear, so `play` renders the take open and muted (`MUTE_KG`, the fitted mute) and crossfades the radiated
sound at the rests' middles (30 ms; `violin_meditation._splice_muted`), without an engine change; the
strings hardly feel the mute, so the analysis is the open take's. A change in a rest under 1 s is reported
(no player places a mute that fast; provisional). The score gains rests for it: a pitch `"r"`. On the take
(articulations/mute_midpiece/listen/: the phrase's first half open, a bar's rest, con sordino, a bar's rest,
open), the muted middle has 1-2 kHz -2.1 dB and 2-4 kHz -3.1 dB re the open halves, at the same level.

### The notated glissando

`gliss` on a note: the next note is reached by the expressive slide (as if marked `port`). **His**
`arco-glissando` phrase (`scripts/strings/cello_gliss_ref.py` -> articulations/gliss/reference.json): held
notes of ~0.7 s joined by quick slides, the clear glides 0.215 s (67 ms a semitone), the rest 0.12 s: the
player's slide (`SLIDE_S` 0.24 s, a raised cosine, Elman's) already matches. **Fixed on the way:** the
greedy fingering repair (`fingering.greedy`, which places a `port` note on one string) planned on the
violin's strings for the cello (`fingering` bound the violin's `OPEN_MIDI` at import, and the repair ran
outside `cello.playing`). It now reads `player.OPEN_MIDI` at the call (the same object for the violin) and
runs under `cello.playing`: all five slides of the take are made on one string. Ours: 0.17-0.21 s (his
0.215). Takes: articulations/gliss/listen/ (`model_gliss`, `model_plain`, his phrase).

### Pizzicato tremolo and glissando

- **Tremolo** (`z trem`): the note plucked again by two fingers in turn (the second in the left hand's slot,
  free in a right-hand span), an unmeasured one at `PIZZ_TREMOLO_RATE` 9.3 a second (Moelants 2004's medium
  for string players' tremolos; no cello recording of a plucked one). On the take: 9.26 plucks a second,
  each 14-24 dB over the ring. The bowed tremolo skips pizzicato spans.
- **Glissando** (`z gliss`): plucked once, the finger sliding on (no new pluck), pressed through the slide
  (`PIZZ_GLISS_PRESS` 1; the bowed slide's eased press killed the ring at once). **Open:** the moving stop
  still drains the string: after the slide the slid note is 22 dB under the open D's sympathetic ring (heard
  as the note dying in the slide). The stop's damping is not the cause (r 20 kg/s: the same); its stiffness
  is (k 5e5 N/m: 9 dB under; the adopted stop's 5e4 is soft at the grid's scale, so the moving contact
  sweeps energy out). A firmer finger through a slide needs the engine's press law past 1 (Python and Rust):
  **the user's call.**
- Takes: articulations/pizz_more/listen/.

### Bariolage

Already there: `sul:A` / `sul:D` marks put the open A against a line on the D string
(articulations/bariolage/listen/model_bariolage: sixteenths at 96 bpm in slurs of four; every note on its
marked string, the open A's Helmholtz, the D string's notes mostly multiple at 156 ms each).

### Not built

- **Snap pizzicato** (his `snap-pizz`, 1 file): the string pulled away from the fingerboard and slapping it.
  The cello runs one polarization (the bowing plane), so the fingerboard (under the string) has nowhere to
  be. It needs either the second polarization with a one-sided distributed contact along the board, or a
  barrier in the bowing plane standing in for it: a new engine contact (Python and Rust), **the user's call**,
  with a sourced plan first (part 1's rule).
- **The thumb position:** the fingering already reaches high positions (the planner to the 16th); the thumb
  changes which finger stops, not the sound. Build when a piece's fingering needs it.
- **Au talon / punta d'arco:** the violin's session 24 measured that a good player's sound hardly changes with
  the bow's place along the stick; the handoff says build it if the ear asks.

## Status

**2026-12-08, session 9 (read this first):** A, the ring, is done and adopted by ear ("The ring": the stop,
k 5e4 N/m, r 100 kg/s, with its pitch shift per note); its cost on stopped notes is paid by the
lean: x 1.3 on every stopped note heard "a bit scratchy" on the scale, so now a ramp, x 1.15 in the low
positions to 1.3 from 5 to 12 semitones up (`cello.STOP_LEAN_*`), heard and adopted (A / B in
ring/lean/; "The stopped notes' lean").
- **B, the snap:** swept and ported to Rust; 0.93 puts the pizzicato's 6-8 kHz top on his. A / B in
  articulations/pizz/ab/, the default 1 until heard ("The fingertip's snap").
- **D, col legno:** tratto as wood mixed with 0.8 of the hairs' rosin (fitted to his phrase). Battuto
  (2026-12-08/09) is the bow itself striking ("The bow strikes"), its push reaching the body per mode
  ("The body's boom": A0 x 3 and the touch 0.07, both heard and chosen); the 1 g mass is superseded.
  Takes in articulations/col_legno/bow/ and repertoire/mars/ (Holst's ostinato, "pretty good"). The
  user's calls: the strike's Rust port, a wood term in the thermal law. Open: the wound strings' rasp
  and the touch's click ("The rasp").
- **C, ricochet:** the 4 a second take was unplayable for a free bounce; now 8 a second. The hair's middle
  (0.30 m) against the violin's 0.45 m: A / B in articulations/ricochet/ab/ ("Ricochet"). Sautillé is the
  spiccato's landing (its A / B).
- **E** ("Part 1's remaining marks"): vibrato marks (`mvib` / `nvib`), the mute mid-piece (`sord`, rests
  `"r"`), the notated glissando (`gliss`; the cello's fingering repair fixed), pizzicato tremolo and
  glissando, bariolage checked; folders under articulations/. Open: the pizzicato glissando's ring (the
  stop's stiffness in a slide), snap pizzicato (a new contact), thumb position, au talon / punta.
- **The user's calls:** snap 0.93 (pizz/ab/), the ricochet's hair point (ricochet/ab/), the strike's Rust
  port, a wood term in the thermal law for tratto, a press past 1 for a sliding stop, snap pizzicato's
  contact.

**2026-12-08, session 8, later: steps 4-6 (read this first).**
- **Step 4 is done:** sul tasto 0.11 m, sul ponticello 6 mm, flautando, the natural harmonics (the measure's
  window fixed), the mute (2 g, 2.8 kHz, Q 6) ("Sul tasto, ...").
- **Step 5 is done:** spiccato and sautillé on the cello's bow (80 g, sourced; the rest provisional),
  landing at 0.26 m or more. The landing force goes to the ear (A / B). Ricochet is open ("Spiccato, ...").
- **Step 6** ("Pizzicato's refit"): the pluck's colour is kept, since nothing reaches the 6-8 kHz top. Left-hand
  pizzicato works.
- **The finding: the free string rings about twice his.** That holds for plucks (Philharmonia and Iowa) and for
  the spiccato and staccato tails. Fixing it moves the bowed tone: **the user's call** (the finger's damping
  or the string's / bridge's loss). Col legno battuto (step 7) is mostly that ring, so it waits on this.
- **For the ear:** articulations/{colour,harmonics,mute,spiccato (+ ab/),pizz}/. `listen` re-rendered every
  folder on today's defaults, so step 2's now carry the cellists' vibrato.

**Earlier in session 8.** Steps 1-2 of
[CELLO_ARTICULATIONS_HANDOFF.md](CELLO_ARTICULATIONS_HANDOFF.md) are done: the setup and baseline,
then tremolo, trills, staccato, martelé, accents and portato (the two sections above). The listening
folders for step 2 await the ear.

Step 3 is started with `scripts/strings/cello_doublestops.py held`: 12 pairs, each held and each note
alone.
- 24 of 24 voices are in Helmholtz (alone 95.8 %), the wolf's F3 too.
- Each voice's force follows its string's impedance (C 2.21, G 1.77, D 1.39, A 1.25 N).
- A stopped double stop beside an open string is now tuned pure to the open string (`chord_hand`).
  F3/A3 was 410 c (pure 386).
- Open: B2/G3's upper voice sits 8 dB under its level alone.

The user's ear on step 2: the tremolo was heard as scratchy, then on a second listen "totally
fine": the default stays ("The tremolo's scratch"). Then the user asked for vibrato: the
cellists' rules are built and on ("Vibrato"; vibrato/ab/ awaits the ear).

**The user's order from here:**
1. the tremolo's pick (done: the default);
2. vibrato;
3. the articulations that need new things (col legno, snap pizzicato: step 7's contacts, a sourced
   plan first);
4. anything else missing.

Step 3's open items (re-run `held`, rolled chords, a phrase in sixths and thirds) and steps 4-6
follow.

77 of 77 tests pass (the violin's five, cello 27, Rust 9), and the violin's vibrato rules 6 of 6.

**2026-12-08, session 7's second half.** The physics instead of the curve ("The
body and its radiation"): the body fitted to Wofford 2018's two measured cellos (mobility 2.8 dB rms,
the wolf at ZW14's -25 dB); the bowed bridge force checked against Wofford's measured piezos (right,
a little rich); Iowa found bright at 1.5-3 kHz against two more recordings (Philharmonia, URMP); the
radiation's top and A0's level fitted to Philharmonia with Iowa and URMP held out; the open C's start fixed by a
gentler attack on the C (Guettler's Z0 / f0). The tone set 100 % Helmholtz at pp / mf / ff; 36 of 36
tests (cello 27, Rust 9). Draw 1's muffle (a 13-14 dB hole at 1.9-2.5 kHz in the high modes'
random draw) fixed by draw 10 (`BODY_UNIT`). **The user's ear, 2026-12-08, on
reports/strings/cello/body/listen/ `_4_draw10_raw`: "I think that's it. sounds amazing."** A
natural stopping point: the tone is the default, the superseded raws deleted. **Next, when the cello
is picked up again:** the pizzicato (reports/strings/cello/pizz/listen/, unheard; by measurement
the plucks are 10-16 dB dark above 2.5 kHz against Philharmonia's, so the pluck refit on the new
body), pp's open C from rest, then merging (the user's call). **The user's next pick: the
articulations**, as the violin's: [CELLO_ARTICULATIONS_HANDOFF.md](CELLO_ARTICULATIONS_HANDOFF.md)
(the pizzicato refit is its step 6). What follows is session 7's first half.

**2026-12-07, session 7.** The outside opinion
([HANDOFF_CELLO_BOWING_ADOPT.md](../fable/HANDOFF_CELLO_BOWING_ADOPT.md), evidence in
[CELLO_TONE_FABLE.md](../fable/CELLO_TONE_FABLE.md)): the body search is dropped; the Bach's
scratch was the bowing. Its step 1 is done: the cellist's bowing is the default ("The cellist's
bowing", with a lean by dynamic so pp and ff keep the low strings in Helmholtz), the tuning and
the tone set re-run, 25 of 25 tests pass. Steer by the pitch held after the start, not the time
to Helmholtz. **Next:** the user's ear on reports/strings/cello/bowing/ (and, still unheard, the
open C's start, the bow change `bach_fullspeed_2`); then options A + B in one batch (the body's
wolf and bridge to their sources, the radiation refitted per note: CELLO_TONE_FABLE.md "Pick up
here" 2-3). Parked: the friction's window (E), the second note (G). What follows is the status
before session 7; its "Open" (1) and (1b) are superseded.

2026-12-07 (branch `cello`, not merged; sessions 1-5 committed 1dca72f, 9f28ec4, 353086a, 03801cc,
2ef17fd; session 6: the attacks 3bd8463, then the stopped notes' force, the rosin, the bow's place
bb724c8, the engine in Rust; the reports below are 3bd8463's, the routine not yet run on the last
three):
- **Built:** CE1 (Mansour's strings, Valette's loss), CE2 (the body from the sources' peaks, the
  wolf mode at 175.1 Hz), tuning in situ and by the bow, CE4 (radiation fitted to Iowa), CE5 (the
  cellist's hand, W18's bow at a distance from the bridge, dynamics on the impedances with a
  dynamic power, URMP's vibrato, attacks and crossings, the loud forces in the bow's window, pp's
  bow, W18's place wander, the attack's acceleration matched to the force), the friction law
  "g04" (Galluzzo's remedy for W03's overheating), the wolf's acceptance test, the wolf
  eliminator (CE3, on since session 6), CE6's pizzicato fitted to
  Iowa. The engine in Rust (`cello.ENGINE`, crates/tutti-strings). Tests:
  tests/strings/test_cello.py (25, ~30 s on Rust; 3 fail on session 6's defaults: the open D's
  tuning, the F3 and the crossing's onsets, "The engine in Rust"), tests/strings/test_bowed_rust.py
  (9).
- **The user's ear:** session 1's takes "moving in the right direction"; session 2's wolf "janky"
  (octave flips, beats) -> session 3: tame it as a cellist would first, changing the body kept as
  the fallback; the eliminator's A / B "a scratchy mess in both", the cello "scratchy and bright"
  -> session 4 ("Smoothness"); the Bach still scratchy, the swell's ff better but flipping to the
  octave -> session 5 ("The friction law"); the eliminator "doing something now which is good",
  the dynamics better, the Bach as it was -> session 6 ("The attacks").
- **Checks against reality:** the texture ("Smoothness", "The friction law": between the harmonics
  pp 0.45 / mf 0.74 / ff 0.74 %, Iowa 0.23 / 0.08 / 0.35; its source the rosin's grain and the
  wander, "The attacks"); the attacks' octave (Iowa's range); the pitch's drift within a held note
  (4.9 c sd, Iowa ~1-1.6); the tone 4.5-5.1 dB rms off Iowa's LTAS; the dynamic steps (pp -> mf
  11.3 dB, Iowa 12.5; mf -> ff 5.1, 4.7); the wolf at the mode's note; pizzicato's decays (T20 x
  1.08) and centroid; URMP's vibrato.
- **Held notes (the tone set's 161):** Helmholtz pp 90.5 %, mf 100 %, ff 100 %; the wolf 0 of 36.
- **Phrases (reports/strings/cello/listen/, -20 LUFS; before/: session 5's):** rough frames 16.7 %
  (the open strings), 57 (the scale), 13.2 (the swell), 24.5 (the legato), 73 (the Bach); URMP's
  cellists 34-81 %.
- **Open, in order:** (1) the body search ("The stopped notes' force ..." Next), then the routine on
  the session's defaults (the retune puts the open D back in tune); (1b) the onsets session 6
  slowed (the crossing 0.088 -> 0.19 s, the F3's catch; "The engine in Rust"), the user's call; (2) the G string's remaining flattening (E3 -19 c, A2 on the G -15 c with
  the stop's force); (3) the attacks' octave on more notes than Iowa's; (4) the torsion (the G's
  figures); (5) the crossing's slowdown by ear; (6) thumb position; (7) the viola and the bass; the
  violin could take "g04", the stop's force and its own rosin check (against Iowa's violin first).
