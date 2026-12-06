# The trombone and the French horn, from the trumpet

2026-12-06, a plan for later (the user's ask, after a brainstorm on what these two would bring that
the trumpet didn't). Nothing is built. Both instruments are the trumpet's engine and player with
new bores, new lips and one new mechanism each: **the slide** (a tube whose length moves while it
sounds) and **the hand** (a non-axisymmetric obstruction inside the bell). Built the way the
trumpet was: replicate, then relax; check every mechanism against real players before it plays.

**Values below are provisional (model knowledge) unless a source is named; check each one before
using its number** (the Hard rules' `source` tags still apply). Lengths and sizes marked
"derived" are computed from those.

## Where things are

- **What carries over from the trumpet** (TRUMPET_PLAN.md): the lips engine (`lips.py`,
  `lip_soft.py`, the door lip), the steepening split (`steepen.py`, Rust `Steep`), the bell's BEM
  (`radiation.py` on `acoustics/bor.py`, bodies of revolution), the tension table and its margin
  rule (`trumpet_door_fit.MARGIN_C`), the breath map (level in dB through `breath_pa`), the joins
  (the 25 ms seal, pistons inside it), the third slide's movable loop (`trumpet_lab.Kicked`) and
  `radiation.without_casing`, the onset / threshold / join benches
  (`scripts/brass/trumpet_*`).
- **What doesn't**: the door lip's values (fitted to Fletcher & Tarnopolsky 1999's trumpeters),
  the breath map's anchor (F&T's Fig. 1 is trumpet-only), the piston geometry (both new
  instruments use rotary valves), the on-axis listener (the horn's bell faces away).
- **Rules from BRASS_PLAN.md still hold**: don't edit `brass.py`, `trumpet.py`, `tuba.py` (their
  fits are cached on their source; an edit refits for 25-65 min); new physics in modules beside
  them, old calls bit for bit; predict before measuring; one fitted value per published figure.
- **Sources on disk** (`cache/woodwind/sources/`, git-ignored):
  - `trumpet/boutin_2015_trombone_pressure_flow_lip.pdf`: Boutin, Fletcher, Smith & Wolfe, JASA
    2015, trombone: mouth and mouthpiece pressures, flow, lip motion (high-speed video),
    upstream and downstream impedances. The trombone's breath map and lip check.
  - `trumpet/boutin_2020_lipping.pdf`: Boutin, Smith & Wolfe, JASA (2020), "Trombone lip
    mechanics with inertive and compliant loads": players normally sound slightly above a bore
    resonance; the lipping range is roughly symmetrical about the impedance peak; the sweeping
    flow of the moving lips. A check for any lip (the trumpet's door too).
  - `trumpet/stevenson_2009_thesis_lip_motion.pdf` (Edinburgh): lip motion of several players on
    horn and trombone (and others) at every dynamic; the lips are not significantly constrained
    at ff, so brassiness is nonlinear propagation, not the lips. Starting transients.
  - `trumpet/bromage_2007_thesis_lip_motion.pdf` (Edinburgh): the lip opening by high-speed
    photography over a wide range of notes and players (horn and trombone among them).
  - `trumpet/newton_2008_lip_mechanical_response_jasa_el.pdf`, `trumpet/newton_2009_thesis_lip_reed.pdf`:
    mechanical response of real and artificial lips (trombone players).
  - `trumpet/matteoli_2021_arxiv_2112.08751.pdf`: minimal blowing pressure in bass brass (bass
    trombone lip values; BRASS_PLAN.md's "Mattéoli's lip values are a bass trombone's").
  - `matteoli_2022_ghost_notes_arxiv_2207.05395v3.pdf`: ghost notes in tubas, euphoniums and
    saxhorns (the pedal / privileged-frequency regime).
- **Sources to find** (model knowledge suggests they exist; none on disk):
  - Hirschberg, Gilbert, Msallam & Wijnands, JASA 99(3) (1996), "Shock waves in trombones";
    Myers et al., JASA 131(1) (2012), the brassiness parameter (both in BRASS_PLAN.md BR7).
  - A measured tenor trombone bore. BRASS_PLAN.md says OpenWInD has one (unchecked; the
    trumpet's profile was copied verbatim from OpenWInD's repository, which isn't installed).
  - A measured horn bore and mouthpiece (the Edinburgh group, Kausel's group; to search).
  - Hand-in-bell measurements: input impedance and pitch with the hand at several positions,
    the stopped horn (to search; the stopped horn's explanation is argued in the literature).
  - Mouth pressures across instruments (Bouhuys 1968 is the classic; to check).
  - Trombone slide motion during playing (timing, speed, placement accuracy; to search).
- **Tone references, not downloaded yet**: Iowa MIS tenor trombone, bass trombone, horn;
  Philharmonia trombone, bass trombone, French horn; URMP's trombone and horn parts. Fetch by curl
  into `real instrument samples/<set> <instrument>/` with a README each, as the trumpet's were.

## Shared work (both instruments)

### S0. References and baselines (cheap, no physics)

Fetch the sets above. Measure them exactly as the trumpet's were measured (the same scripts,
generalized): attack and slur times, h1-h6 per note per dynamic, the onset cycles (cents and
level per 5 ms), the join dips, level vs note. These rows are the targets every later package is
judged on.

### S1. The low-register lip (BRASS_PLAN.md BR1, for this register)

Both instruments live where our lips are weakest. The tuba's measured faults (BRASS_PLAN.md):
fundamental too strong (+9 dB mf, +15 ff), bottom octave ~+60 c, the pedal 230-510 c off, pp too
rich; the trumpet's soft low notes still double intermittently (the Air soft, 7 of 249).
- Fit the door lip per instrument (mass and tension laws, the rest gap, the eye, the opening's
  Q), one value per published figure: thresholds and pressures from Boutin 2015; the lip
  opening's shape and size from Bromage 2007 and Stevenson 2009; bass-trombone values from
  Mattéoli 2021.
- **Boutin 2020's check**, on every lip including the trumpet's: the playing frequency slightly
  above the impedance peak, the lipping range about symmetrical around it.
- The pedal (trombone Bb1, a standard note) by Mattéoli 2022's regime; the tuba's pedal fault is
  the warning.
- The breath map's anchor per instrument (F&T is trumpet-only): Boutin 2015's pressures,
  Bouhuys if found, the Iowa levels.
Predicted: the trumpet's door lip played on a trombone bore with only its mass scaled will show
the tuba's faults (strong h1, sharp bottom); if so, S1 is the first milestone, not a side task.

### S2. Rotary valves (BRASS_PLAN.md BR5)

A rotor's port geometry in place of the piston's two-circle overlap: the same two-path junction,
a different area law in the half-valved state. Needed by the trombone's F attachment and all of
the horn's valves. Check: half-valve glide times and the impedance at the stops against the
piston's behaviour at the ends (identical when fully open or closed).

### S3. Steepening, its open faults

On the trumpet these were tolerable (Iowa's ff barely needs steepening). On the trombone and
the horn steepening is the tone at f and ff. Open from TP3:
- the bandwidth's rise vs breath comes ~1.5x the breath late on F&T's Fig. 9;
- the shock regime arrives ~10 dB louder than F&T's Fig. 1 extrapolated;
- at soft breaths the steepening takes 3-11 dB from 8-24 kHz (unexplained);
- cost: ~10x the linear loop (TP3: 4.6x real time against 0.4x).
Checks: Hirschberg 1996's trombone shock measurements, Myers 2012's brassiness ranking
(trumpet, trombone, horn, tuba in their order), Stevenson 2009 (the lips unconstrained at ff).

### S4. Cost

The grid's cell count scales with the tube's length (dx = c dt). Derived from the trumpet's
1.48 m: a tenor trombone (~2.7 m in first position, ~3.8 m in seventh, a tritone lower: x1.41)
about 2-2.6x the cells; a horn's F side (~3.7 m) about 2.5x, both sides of a double ~4x the
tubing in the network. Estimate each render's time from these before calling it quick; the
Rust loop is the default for sweeps.

## The trombone

Start with a plain tenor trombone in Bb (no F attachment), as the trumpet started without its
triggers. The bass trombone later (S2's rotors, TB5).

### TB0. The bore and the slide's geometry

A measured tenor bore (OpenWInD's if it exists; else another, sourced). The slide as two
telescoping cylinders (inner and outer tubes of slightly different radius) with the overlap's
step; the bell (~216 mm, provisional) through the BEM. Check the input impedance at each of the
seven positions against an exact transfer-matrix model of that length (TRUMPET_PLAN.md's
diagnosis did this for the trumpet: peaks within ~1 %, 0.7 dB) and against a published
trombone impedance (Boutin 2015 has one measured upstream and downstream).

### TB1. The moving slide (the new mechanism)

Our grid is fixed; the kick only switches a fixed loop in. A slide changes the tube's length
continuously while it sounds. Options (model knowledge; to check against the literature, NESS's
articulated brass work by Harrison, Bilbao and colleagues is the first place to look):
- a fractional end cell, interpolated, the cell count changing as it crosses a whole cell;
- a fixed grid with a sliding junction whose position is interpolated between nodes;
- a stretched grid for the slide's region (dx varies with the length, Courant kept).
The trumpet's warnings apply at every position: half a cell of air at a junction moved the
peaks 0-5 c by position (`without_casing`), and a difference in two port cells' wall losses
moved notes up to 12 c once the lips amplified it. So the checks:
- **static**: at a continuum of positions (not only the seven), the impedance peaks against the
  transfer-matrix model within 1 c and their heights within 0.5 dB, with no ripple as the end
  crosses a cell;
- **moving**: no energy injected beyond the real work the slide does (a closed lossless tube
  with the slide moving, energy against the analytic change); a glissando's pitch tracks the
  length's resonance; the scheme stable at a player's slide speed;
- Python reference and Rust port within 1e-9, as for the kick.

### TB2. The lip and the table over positions

S1's lip on the trombone. The tension table becomes (note, position): each note in its usual
position and its alternates (F4 in 1st / 6th, D4 in 1st / 4th, and so on: the player's choice).
Intonation is continuous (the slide): the trumpet's B3-type problem disappears, and the
player's slide placement becomes the main intonation error. The margin rule as the trumpet's
(75 c to the nearest unsteady cell).

### TB3. Brassiness

S3's steepening on the trombone, judged against Iowa's and Philharmonia's ff and Hirschberg
1996. The cylinder's length changes with the slide, so brassiness should rise toward 7th
position (a real effect to check, not to put in). The steepening chain's end moves with TB1's
slide: the two mechanisms meet here.

### TB4. The player

- **The slide's motion**: fast, between notes, timed against the tongue; its speed profile and
  placement scatter from the slide-motion data if found (to search), provisional otherwise.
- **Legato**: no valves, so a slur across partials (natural slurs, cross-grain where the slide
  and the partial move opposite ways) or a soft "doo" tongue with the slide moving inside the
  gap. The trumpet's 25 ms seal is the start; the horn rings down while its length changes,
  so the ring glides (judge against URMP's trombone joins).
- **Glissando** as a written effect (the slide moving through a sounding note), and the
  intonation by slide against the player's own reference pitch.
- Vibrato: the lip's (the trumpet's), the slide vibrato as an idiom later.

### TB5. The F attachment and the bass trombone

After S2: the rotor and its loop (the F attachment's notes, the positions it shortens), then
the bass trombone (two valves, the larger bore and bell, Mattéoli 2021's lips).

### TB6. Pieces

URMP's trombone parts (from their scores, as the trumpet's were). Repertoire that serves the
instrument: Mozart's Requiem "Tuba mirum" (the tenor trombone solo); invented phrases for each
symptom (slide legato, alternates, pedals, a glissando).

## The French horn

Start with a single horn in F (the double's F side alone), as the trumpet started with three
valves. The Bb side and the thumb valve later (HN5).

### HN0. The bore and the mouthpiece

A measured horn bore (to source): ~3.7 m in F (provisional), long, narrow, mostly conical, a
large bell (~305 mm, provisional). The mouthpiece is a deep funnel without the trumpet's sharp
throat, so the cup's broad resonance (the trumpet's brightness came partly from it) differs:
model it from a measured mouthpiece profile. Check the impedance against the transfer-matrix
model and a published horn impedance.

### HN1. The hand in the bell (the new mechanism)

The hand sits in the bell's throat, where the high partials are set, and isn't axisymmetric:
`bor.py`'s BEM and the 1D plane-wave assumption both fail there. Effects to reproduce (model
knowledge, to check against measurements): more cover flattens and darkens, the upper
resonances are moved and strengthened, and the stopped horn plays about a semitone sharp of its
fingering with a buzzing tone.
- **The replica**: a 3D BEM (or FEM) of the bell with a hand mesh at several covers, on the GPU
  (the user's RTX 3080; a CPU reference kept). Gives the bell's input impedance and
  directivity per cover.
- **The 1D equivalent**: an area reduction plus a leak (a cavity and an aperture) in the flare,
  one "cover" parameter the player moves, fitted to the 3D results.
- **The checks**: the measured hand-in-bell impedances and pitch shifts (to find), Iowa's horn
  tone, and the stopped horn's pitch.

### HN2. The lip among close partials

The horn plays up to about the 16th partial, where neighbouring resonances are a semitone to a
tone apart. Expect the trumpet's "islands" and period doubling to be the rule at the top, and
the 75 c margin rule to be impossible to meet there (two windows narrower than 150 c). Real
players crack and split notes there; the model should too, at a realistic rate, and no more.
- The table with a per-register margin, judged against the players' wrong-partial rate (URMP's
  horn parts, measured).
- A wrong-partial detector for the describer (beside its squeak and octave detectors),
  anchored on real recordings, not fitted to labels.
- The player's aim (the tension set ahead of the note) as a measured error, not a perfect one.

### HN3. Stopped horn and cuivré

The full closure (HN1) with the steepening (S3): the stopped tone and the brassy ff. Checks:
recordings of stopped and brassy horn (Iowa / Philharmonia if they have them; to check), Myers
2012's ranking.

### HN4. The player

- Lip slurs carry most of the line (the horn's partials are close, the valves change less);
  lip trills between adjacent partials; rips (glissandi across partials).
- The hand as an intonation control (a small continuous range) and as tone colour.
- Soft attacks; vibrato by the player's school (provisional: little in orchestral playing).

### HN5. The double horn

The Bb side (~2.7 m, provisional), the thumb valve switching between two sets of three loops,
four rotors (S2), each loop's slide tuned on the impedance (about eight, against the trumpet's
one main slide). The player chooses the side per note (the Bb side's wider partials for the top),
a fingering choice like the trombone's positions.

### HN6. Radiation and the listener

The bell faces back and to the side, into the hand and near the player's body; audiences hear
the horn mostly off the walls. On-axis comparisons mislead: the BEM's directivity with the
hand (HN1), the microphone where Iowa's was, and the room engine (port OS2-OS3) before the tone
is judged in context.

### HN7. Pieces

Mozart's horn concertos (K. 417 / 447 / 495; IMSLP parts), as K. 622 and K. 314 serve the
clarinet and the oboe; URMP's horn parts; invented phrases (lip slurs, the top's close partials,
stopped notes).

## Suggested order

S0 (a day, no physics) -> **S1** (the low-register lip; it also serves the tuba) -> TB0 -> **TB1**
(the slide, checked to the transfer-matrix model) -> TB2 -> S3 with TB3 -> TB4 -> TB6 -> S2 ->
TB5 -> HN0 -> **HN1** (the hand) -> HN2 -> HN4 -> HN7 -> HN3 -> HN5 -> HN6.

The trombone first: its new mechanism is numerical and can be checked against exact solutions.
The horn's hand is a modelling and data problem, and it builds on the trombone's rotors and
steepening.

## Open decisions (the user's)

1. The trombone first, or the horn.
2. S1 (the low-register lip) as the first milestone, or straight to the trombone's bore and
   slide with the trumpet's lip scaled (and S1 when its faults show).
3. The trombone: a plain tenor first (recommended), or with the F attachment from the start.
4. The horn: a single F first (recommended), or the double from the start.
5. The hand: a 3D BEM on the GPU fitted to a 1D equivalent (recommended), or the 1D equivalent
   fitted directly to published measurements if they turn out to be good enough.
6. The test pieces (the Tuba mirum and a Mozart horn concerto proposed).

## Status

- 2026-12-06: written. Nothing built; no sources fetched beyond those already on disk.
