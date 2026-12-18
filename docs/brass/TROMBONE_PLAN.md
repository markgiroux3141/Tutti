# The trombone

A tenor trombone in B flat (no F attachment), built the horn's way (docs/brass/HORN_PLAN.md,
TUBA_PLAYBOOK.md's stages) on the trumpet's engine, with the trombone's own mechanism: **the
slide**, a length of the tube that changes while it sounds (TROMBONE_HORN_PLAN.md TB0-TB6 is the
first plan; this file is the build's record). Branch `trombone`, started 2026-12-17.

## Status

**2026-12-17 (the first night).** Merged to main 2026-12-17 night (the user: "commit and merge").

**2026-12-17 (the first night, unheard, nothing committed).** Built: the bore from measured
pieces, the moving slide in the engine (Python and Rust, to round-off), the bell by boundary
elements, a trombone lip at trombonists' measured aperture width, every note E2-C5 found in tune
by playing (its slide position and lip tension), a first listening set of seven invented phrases
(62 of 62 notes in tune) at two listening points, and **the dynamics on the steepened bore**:
every note E2-C5 has a path from TU Berlin's trombonist's pp to his ff in tune (the engine's
steepening on, the horn's `nl` 1; his ff spectra 16.0 -> 6.7 dB rms, pp 6.5), and a second
listening set at pp / mf / ff (T7).

**2026-12-17, the day.** The user on the first set: **"45 degrees sounds better, and the sound
is pretty close to a trombone"**: the trombone is heard 45 degrees off the bell's axis
(`trombone_lab.POINT` "off_45", as the trumpet), the axis' files kept for the record. Then the
gaps: a measured trombone (Braden's 88H, T8: the 5th resonance's excess is the trombone's), the
pedals (T9: B flat 1 to G sharp 1 play, their own lip), the top (T10: a lighter mass up high,
D5-F5 have paths), **the player** (T11: the slide's motion from Ekdahl and Lisboa, the
soft-tongued legato measured against Lisboa's trombonists, practised lip slurs, glissando, the
slide's placement, the trumpet player's drift), the steepening's lengths following the slide
(TB3). **The player's set awaits the ear**: `reports/brass/trombone/player/listen/` (below).
Stuck: the top at p after a neighbouring partial, the pedals' pp, resonance 2: a Fable handoff,
docs/fable/HANDOFF_TROMBONE_ENDS.md.

**2026-12-17, the evening: Fable's answer, three steps (T12).**
- **The top's margin.** 61 of 65 top rows are placed inside a window read through the player.
  The joins with nothing random go from 47 to 71 of 76.
  - Five joins still miss, and the listening set's two misses remain with the random part. A
    handoff: docs/fable/HANDOFF_TROMBONE_GAPS.md (gap A). The four soft rows at D5-F5 are its gap B.
  - The fit is named. The placed fit is the default; `$TUTTI_TROMBONE_FIT=floor` is the fit
    before.
  - **Its listening set was heard** (`reports/brass/trombone/player/listen_margin/`, kept). The
    user, 2026-12-17: "I like the listen_margin, these sound good to me". The placed fit stays
    the default. The fit before ("floor", `player/listen/`) is kept while Fable answers the
    gaps' handoff, which compares against it; removing it afterwards is the user's call.
- **The pedals' soft end passes.** pp is on TU Berlin's trombonist's level, within 0.3 dB with
  nothing random, in tune by the period; the loud end is unchanged.
- **Braden's measured 88H as a second bore fails its check.** Resonance 2 is within 2 c, but
  resonance 8 is 27 c under and the 9th peak 3.4 dB low. A handoff:
  docs/fable/HANDOFF_TROMBONE_GAPS.md (gap C). No refit was done (about 4 h; the user's call).

**2026-12-17, the gaps' answer: docs/fable/TROMBONE_GAPS_FABLE.md** (checks, JSONs and logs in
docs/fable/trombone_gaps/; nothing outside docs/fable/ changed, nothing adopted, each step the
user's call):
- **C. Keep today's bore, no refit.** Our model of Braden's drawing is his own model of it to
  2.8 c rms and misses his measurement where his does (resonance 5 +31 c, 8 +27; his thesis 8.3,
  9.3). Resonances 3-10 against the measured instrument: today's bore 7.2 c rms, the drawing 15.6.
  The 9th peak's -3.4 dB is the provisional mouthpiece. A smaller candidate if ever one refit: the
  cup at 8-9 cm³ on today's bore (peaks 6-10 within +2.3 / -0.7 dB of measured; impedance only,
  not played; ~4 h).
- **B. The soft D5, E5, F5 rows sit in a period-doubling band** (0.36-0.48 x the mf breath: lines
  at 0.5 x and 1.5 x the note), invisible to `lip_soft.measure`; the steepened grid has no breath
  between 0.3 and 0.45. Fix, the fit only (~400 takes, under 20 min): reject a doubled cell in the
  path's fit, add breaths 0.33-0.48 for D5-F5, `window` and `path --nl --window` on them.
  Candidate rows: D5 0.45 x / -25 c (a 56 c window), E5 0.36 x / +37.5 c (50 c), F5 0.36 x /
  -37.5 c (75 c). Not cured: D5 has no clean note between 95.6 and 99.0 dB; a swell still crosses
  the band. A window reading near -1200 c at the top is this doubling, not a fallen partial.
- **A. The joins.** With the slur's 30 % ease the reaches that land are a run under 100 c wide that
  moves between takes (the practised 250 c lands in the practice take, a partial over in the
  join's). The soft-tongued descent to G4 falls from `slur_under_hold_s`. One gesture (R5, design,
  found by playing: lips 250 c past going up, 175 c under going down at pp / p, 150 c at mp / mf,
  no dwell, the air eased 0.8 not bounded by the softest breath, the practised table off; for
  joins between partials among D4-A4) plus `lip_draw_room_cents` 10 -> 30 on the placed rows:
  **76 of 76 joins with nothing random and in three draws** (today 71 / 70 / 72 / 73). **Its cost
  a deeper join**: a slur's energy index 0.46 (today 0.57, Lisboa's 0.59), at mf a 16 dB dip where
  it was 9. Limits: one draw a take, D4-A4 only, R5 centred on the same joins it is counted on.
- **Fable's order**: 1 B's rows; 2 a loudness-matched set of the joins at p and mf (today, R5 at
  0.8, R5 at 0.6), one question for the ear: may a lip slur at mf dip as far as a soft tongue?;
  3 if yes, R5 in the player, `below_s` into `WINDOW_BOUNDS`, the 30 c bound, the 76 joins with
  draws; 4 if no, `below_s` on the floor only, the reach keyed by the pair of notes on a 25 c
  grid, the same bound, the two slurs to G4 at mf accepted as fragile; 5 any refit last.

**2026-12-17, the night: Fable's steps 1 and 2, on the user's word (T13).**
- **The soft D5-F5, fixed in the fit and one player rule.** The soft top through the player
  (`scripts/brass/trombone_softtop_check.py`: C5-F5 up and down, tongued and slurred, pp / p / mp,
  nothing random and three draws) **46 -> 5 of 168 notes off**. pp and p 38 -> 1; mp 8 -> 4 (F5 in
  three draws, E5 in one). None off with nothing random. The fit before is kept as
  `$TUTTI_TROMBONE_FIT=margin` (`path_nl_margin.json`, `slurs_margin.json`).
- **The joins' listening set awaits the ear** (`player/joins_listen/`, `scripts/brass/trombone_join_listen.py`;
  `<slur|soft>_<p|mf>_<today|r5|r5_06>.wav`, -20 LUFS, `_plate` beside each). One phrase, D4 F4 G4
  A4 G4 E4 G4 F4 D4, every join between partials, with the player's random part:
  - **at mf, R5's slur dips 16 dB where today's dips 10** (energy index 0.53 against 0.68;
    Lisboa's 0.59), which is the question for the ear;
  - R5 eased 0.6 is 14 dB (0.57);
  - R5's soft tongue at mf is today's (0.53, 17 dB), and lands the A4 to G4 today's loses.
  - **In this one draw R5 is not 100 %:** slurred at p A4 -> G4 stays on A4; R5 eased 0.6 loses
    G4 -> A4 at p, slurred and soft-tongued. Today's loses A4 -> G4 soft-tongued at mf.

**2026-12-17, the night: R5 adopted by ear** (the user on `player/joins_listen/`: "let's go with
r5"; T14). The join gesture is the player's (`Habits.joins_r5`), with the lips' draws 30 c inside
the slot on the placed rows (`lip_draw_room_placed_cents`); the slur from below bounds the
windows' floor where R5 plays it (A4 at p moves +12.5 c). **The 76 joins land 76 / 76 / 76 / 76**
(today's 71 / 70 / 72 / 73), the player's eleven phrases **0 of 110 notes off** (108 of 110 on
`listen_margin`; the two now land), the soft top 4 of 168 off in draws. Re-rendered for the record
in `player/listen_r5/` (not heard as a set: `listen_margin` with the two misses landing; below F4
every note is the same to the cent). The fit before R5 and the soft top: `$TUTTI_TROMBONE_FIT=margin`
with `Habits(joins_r5=False, lip_draw_room_placed_cents=10)`.

**The first listening set (heard)**: `reports/brass/trombone/first/listen/`
(`<phrase>_axis.wav`: on the bell's axis at 1.5 m, Iowa's point; `<phrase>_45.wav`: 45 degrees
off it, the trumpet's point by the user's ear; `_plate` the same in the plate), Philharmonia's
trombonist's mf notes in `.../first/reference/`. All at -20 LUFS. The phrases are a lab's
controls (no player yet), mf, on the linear bore (no steepening: loud brassiness is not there).

| phrase | what to hear |
|---|---|
| `series` | the open series in first position, tongued (B flat 2 to B flat 4) |
| `scale` | B flat major up and down an octave, tongued, the slide moving between every note |
| `low` | B flat 2 down to E2, long notes, the slide out to seventh |
| `lip_slurs` | lip slurs in first position (F3 to F4 and back) and in fourth (D3 to D4) |
| `gliss` | glissandi B flat 2 to E2 (first to seventh) and F3 to C3 and back |
| `melody` | a lyrical line, tongued legato, the slide moving in each gap |
| `top` | first position's upper partials to C5, tongued |

Questions for the ear: is it a trombone; the axis or 45 degrees; the slide's moves (clean, too
quick, smeared); the glissando; the lip slurs.

**The second set, the dynamics, awaits the ear too**: `reports/brass/trombone/first/
listen_dynamics_steep/` (`dyn_<note>_<axis|45>.wav`: E2, B flat 2, F3, B flat 3, D4, F4,
B flat 4, each tongued pp, mf, ff; `dyn_line_<axis|45>.wav`: B flat 2 D3 F3 B flat 3 at pp,
then mf, then ff), on the steepened bore. Each file is at -20 LUFS as a whole, so the three
dynamics keep their difference inside it. `.../listen_dynamics/` is the same on the linear bore
(its ff is not a trombone's: the path's check, kept for the A / B).

## Sources

- **The slide and the tubes after it**: Smyth & Scott, "Trombone synthesis by model and
  measurement", EURASIP J. Adv. Signal Process. 2011, as tabulated by Willemsen, Bilbao,
  Ducceschi & Serafin, DAFx 2021, Table 1 (the paper in cache/brass/sources/trombone/): inner
  slide 70.8 / 71.1 cm (r 6.9 mm), outer slide (r 7.2 mm, 53 cm out), crook 17.7 cm (r 7.4 mm),
  gooseneck 24.1 cm (r 7.1 mm), tuning slide 25.4 cm (r 7.5 to 10.4 mm). The paper itself was
  not fetched (Springer refused the script): the user may fetch it (below).
- **The bell**: Hélie, Hézard, Mignot & Matignon, Acta Acustica u. Acustica 99(6), 2013, a
  trombone's bell, from OpenWInD (`data/datasheets/helie_2013_trombone_bell_openwind.txt`).
- **The mouthpiece and leadpipe**: provisional, model knowledge (a 6 1/2 AL kind: rim 25.4 mm,
  throat 7 mm, 88 mm; a 0.23 m leadpipe inside the first inner tube). Total length 2.747 m.
- **The players**: Boutin, Fletcher, Smith & Wolfe, JASA 137(3) 2015 (a YBL 321 played by
  seven players: B flat 2 at mp 1.4 kPa; the lips shut 10 % of the cycle on B flat 2, 6 % on
  F4; the cup's second harmonic -5.0 dB (B flat 2) and -14 dB (F4) re the fundamental; the lip
  aperture 1.1-1.5 cm wide on B flat 2, 1.1-1.3 cm on F4; played ~1.1 % above the impedance
  peak). Myers's thesis (Edinburgh 1998: trombones' impedance envelopes, the slide's effect on
  them). Text in cache/brass/sources/trombone/.
- **A measured trombone**: Braden, "Bore optimisation and impedance modelling of brass musical
  instruments", PhD thesis, Edinburgh 2006 (the user's copy:
  cache/brass/sources/trombone/Braden_Alistair__PhDThesis_UniversityOfEdinburgh_2006.pdf): the
  Boosey & Hawkes 88H's measured impedance, equivalent fundamental pitch and bore, the RATH
  family's (`data/datasheets/braden_2006_trombones.json`).
- **The slide's motion**: Ekdahl, "Mechanical modelling of the trombone player's arm", KTH 2001
  (OptoTrak on a professional and a student: zero velocity at each position, a pendulum swing,
  positions missed by up to centimetres and made up by the lips); Lisboa, Loureiro et al.,
  "The effect of the valve on the quality of note transition in legato", SMC 2023 (bass
  trombonists in orchestral legato: slide transitions 98 ms, energy index 0.59; on the valve
  60 ms, 0.66; the tongue muffles the slide's glissando). PDFs and text in
  cache/brass/sources/trombone/ (`ekdahl_2001_trombone_arm.*`, `lisboa_2023_valve_legato.*`).
- **The pedals**: Myers 1998 (above): a tenor trombone sounds the pedal in positions 1-3, not
  4-7, which wide-bore players manage.
- **Recordings**: Iowa MIS tenor trombone (pp / mf / ff chromatic runs), Philharmonia's
  trombonist (single notes, 831 files), TinySOL's (117 notes), TU Berlin's anechoic trombonist
  (Bach 42G, pp and ff per note, 32 microphones: sound power and spectra,
  `scripts/brass/trombone_tuberlin.py` -> `reports/brass/trombone/tuberlin.json`). Each folder
  under `real instrument samples/` has a README with its source.

## What was built

### T0. The bore (`tutti/brass/trombone.py`)

`Geometry(tuning_m, gap_m)`: the mouthpiece, leadpipe, the slide (inner tube, the outer tube's
gap growing with the extension `e`, the crook, the second gap, the second inner tube), the
gooseneck, the tuning slide (its pull adds 2 x `tuning_m` at its middle radius), the bell.
`points(e)` is the bore at an extension, `horn(e)` the engine's `Horn`.

First position's resonances with the solved bell, against B flat's series (resonances 2-10):
+5, +18, +14, +54, +33, +16, +20, +26, +43 c. **The 5th resonance (D4) is 34 c sharp of its
neighbours and the strongest peak** (33.0 dB re 1 MOhm against 30-32.5): no measured modern
trombone's resonances were on hand to say whether that is the bore's or our mouthpiece's
(provisional). It shows in the playing: D4, F4 and C5 sit 12-20 c sharp in first position (the
player places the slide 1-2 cm out), and the lip slurs out of the 5th partial need a larger
gesture than the others (below).

### T1. The moving slide (`tutti/brass/trombone_slide.py`, `crates/tutti-brass/src/brass.rs`)

The slide is **a stretch of cells**: the slide's air is covered by a fixed number of cells
(N = floor(L0 / dx) at the closed length), each stretched with the extension, so the network's
size never changes. A cell's mass and a node's volume follow the exact geometry at each
extension: tabulated on a 1 cm grid from 0 to 0.62 m (the coefficients c0, c1, c2, kp of each
slide cell and node) and interpolated linearly per sample. The rest of the bore keeps the
engine's dx. The bell's load is fitted once with the slide's cells at their rest masses.

- **Python and Rust agree to 1e-9** (a held extension and a moving one,
  `tests/brass/test_trombone_slide.py`). The Rust loop's slide is an option of `brass_run`
  (`slide=`, the model's `"slide"`); without it the loop is what it was (the trumpet's and the
  horn's agreement tests pass, 42 of 42).
- **Against an exact transfer-matrix model** (`scripts/brass/trombone_bore.py stretch`; the
  TMM's loss without the boundary layer's dispersion, as the engine's): resonances 1-10 within
  0.22 c at extensions 0, 0.2, 0.4, 0.6 m, heights within 0.8 dB (the pedal's), 0.3 dB above
  it. With the dispersion in the TMM the network is 15-45 c sharp (35 c at 117 Hz, 15 c at
  580 Hz: the boundary layer slows the wave by ~1.6e-3 / (r sqrt f)): **the engine's wall loss
  has no dispersion**, for every brass instrument (the horn's bore needed 74 mm more tube than
  its drawing to meet its measured impedance; this may be part of it). The players' slide and
  tuning slide take it up; worth knowing before comparing a bore's resonances to a measured one.
- Interpolating between the 1 cm grid's tables: a node's volume within 5e-5 but where one of
  the bore's steps is crossing that node (to 3 %, a handful of nodes).
- Not done: TB1's energy check (a closed lossless tube with the slide moving against the
  analytic work), the steepening's layout follows the take's first extension only (`nl`: open,
  TB3).

### T2. The bell (`scripts/brass/trombone_bell.py`)

The horn's boundary-element bell (`horn_radiation.HornRadiation`, no hand) on the trombone's
last 1.6 m, which the slide does not reach: one solution for every extension (cut at z -0.18 m,
646 nodes, 337 s; the load fit's median error 0.2 %). Listening points: `iowa` (the axis at
1.524 m), `off_45` (the trumpet's), `power` (the sphere's rms; sound power = its level +
14.66 dB).

### T3. The lips (`tutti/brass/trombone_lab.py` `LIPS`)

**`trombone`** (the default): the horn's lip (`horn_lab.LIPS["horn"]`, the trumpet's door lip
with a 3.5 mm channel) with the opening 13 mm wide, the middle of Boutin's measured 1.1-1.5 cm
(the horn's is 10 mm). Against Boutin's players: B flat 2's cup second harmonic -4.8 to -6.8 dB
(his -5.0), F4's -11.4 to -13.5 (his -14), the lips shut 8 % of the cycle (his 10 % / 6 %).
The horn's lip gives the same within 1-3 dB, 2 dB softer. `--lip` / `$TUTTI_TROMBONE_LIP` picks
another (`horn`, `trumpet`, `wide`, `rim`: kept for comparison).

### T4. The notes in first position (`scripts/brass/trombone_notes.py first`)

The horn's rule (`horn_notes.pick`): each note's lip tension (the opening's resonance over the
note, 0.95-1.35, to 1.9 for the pedal and the top) at a soft, an mf and a loud breath (0.6 / 1 /
1.7 x the mf law: B flat 2 1.4 kPa, the horn's exponent above), steady at soft and mf, closest
to pitch. B flat 2 to C5 play in first position: B flat 2 +1 c, F3 +1, B flat 3 -1, D4 +12,
F4 +14, A flat 4 (the 7th) -22, B flat 4 +5, C5 +21 at mf, all steady at the three breaths
(C5's soft not).

**Not found: the pedal B flat 1, D5 and F5 at the mf breath.** The pedal stays 130-200 c flat
of its note at every tension that holds it and jumps up a partial past 1.45. D5 (the 10th
partial) plays with the slide 3 cm out from 1.4 x the mf breath (-5 to -12 c, steady); at the
mf breath it hangs between the 9th and 11th. The horn's top needed more breath than the mf law
too (HORN_PLAN.md); the trombone's is the dynamics' job.

### T5. The positions, by playing (`scripts/brass/trombone_notes.py positions`)

Each note of the standard chart (`trombone_lab.CHART`: E2 in seventh to F5 in first) placed by
secant steps on its played pitch at mf, from the bore's guess (the resonance moved by the note's
interval), the lips at their partial's first-position tension. **E2 to C5, 33 notes: every one in
tune at mf (within 2 c) and steady at soft, mf and loud** (B4's and C5's soft not; D#5-F5 steady
loud only; D#5's secant ran to the stop: not placed). The positions (cm out): second
7.8-11.8, third 16.6-19.7, fourth 25-28, fifth 34-39, sixth 43-48, seventh 53-58. Players' positions are about 8.5 cm apart (model knowledge);
Boutin's players' fourth was 22.7 cm, but on a bass trombone and with no pitch asked for. The
upper partials' positions lie further out than the lower ones' (A3 8.4, E4 10.3, B4 10.1, E5
11.8 cm for the second position): the bore's resonances above the 4th are sharp of the series.

### T6. The first listening set (`scripts/brass/trombone_phrases.py`)

A lab's controls, not a player: tongued notes with `brass.perform`'s breath, tongue and lip
timings; the slide moving from a note's tongue stop over 60 ms + 0.2 s/m (a raised cosine;
provisional, no measured slide motion found yet); a glissando moves the slide and the lips
together (log-linear) over 85 % of the note. **Lip slurs** take the horn player's rules (down:
100 c under the lower note's tension, held 20 ms, settling over 40 ms; up: over what the
partial below holds, at most 60 c), which landed every pair but three, probed at p / mf / f on
two-note slurs: **up from the 5th to the 6th partial the lips hang on the 5th at every reach to
200 c and land from 300; down from the 5th to the 4th they land from 200 c; down from the 6th
to the 5th at p from 200**. Those three are set by pair (the 5th partial's strong resonance
again). A practised table per pair and dynamic is the player's job (as the horn's). The screen:
62 of 62 notes within 25 c (one at +25: D4 in fourth position, placed at the mean of that
position's slides), no clicks.

**The tone at mf** (harmonics 1-10 re the strongest, against the mean of Philharmonia's and
TinySOL's mf on B flat 2, F3, B flat 3, D4, F4, B flat 4): on the axis 6.4 dB rms, at 45 deg 8.2,
the sound power 8.9; **the two recordings differ from each other by 9.2 dB rms**. At 45 deg the
upper harmonics are 5-6 dB under the recordings', on the axis within 2-4 dB. D4 and F4 are the
furthest (8-13 dB rms: dark above the 3rd harmonic at mf).

### T7. The dynamics (`scripts/brass/trombone_dynamics.py`)

**The levels.** Sound power is the `power` point's level + 14.66 dB (the sphere's rms at
1.524 m, as `horn_dynamics.LW_DB`). At the mf breath ours is 90 dB (B flat 2) to 103 (F4,
B flat 4); TU Berlin's trombonist (Bach 42G) plays pp 71-87 and ff 105-113 on the same notes:
our mf sits in his range's middle (3 dB under it on the low notes).

**The grid on the linear bore** (`grid`, 6 732 one-second notes, 18 min on 6 cores): every note
at its position, 11 breaths (0.3-4.5 x the mf law) x 17 tensions (1.0-1.4). `summary`: per note
and breath the tension closest to pitch among the steady (the lips following the breath, as the
trumpet's and the horn's). `path`: per note pp and ff at TU Berlin's levels by note (linear in
MIDI between his twelve notes), mf at the mf breath (Boutin's players' pressure): **E2 to C5 each
have a path from his pp to his ff in tune** (the breath for ff 1.6-4.1 x the mf law: B flat 2
4.9 kPa, F4 ~6 kPa; low notes need the most). G4, A4, B4, C5 stop 6-9 dB over his pp (their
softest steady breath, 0.45-0.6 x); D#5 and F5 have no path (no steady mf). The set
`reports/brass/trombone/first/listen_dynamics/` (`dyn_<note>_axis.wav`: pp, mf, ff tongued;
`dyn_line_axis.wav`: a line at the three; on the linear bore; `trombone_phrases.py listen
--path`): 33 of 33 notes within 5 c. **Unheard, and the ff there is not a trombone's ff** (no
steepening): a check of the path, not of the tone.

**The tone against TU Berlin's spectra** (harmonics 1-10 re the strongest, sound power; B flat 2,
F3, B flat 3, D4, F4, B flat 4): pp 6.4 dB rms (ours 2-7 dB brighter from the 3rd harmonic up);
**ff 16.0 dB rms on the linear bore, the 4th to 10th harmonics 10-23 dB short**. With the
engine's steepening (`nl` 1, the horn's) the same notes and breaths: **ff 7.3 dB rms** (the 4th to
10th 2.5-9.5 dB short), but 4-18 c flat (the steepening loads the lips). So:

**The steepened refit** (`steep`): per note and breath (0.3-4.5 x, then 2.2-5.5 x on the
nine notes short of his ff) on the steepened bore, the tension by bracketed secant steps on the
pitch (~30 s a note: 33 + 11 min on 6 cores), then `path --nl` (path_nl.json). **Every note
E2-C5 reaches his ff in tune**; tightening the lips to keep the pitch up costs 3-4 dB at a
breath, so the low notes' ff takes 3.2-4.9 x the mf law (B flat 2 ~6.2 kPa, G sharp 2 ~6.5;
unchecked against a measured trombonist's ff pressure), the upper notes 1.6-2.4 x. G4, B4 and
E5 stop 5-14 dB over his pp; D#5 and F5 have no path. **The tone on these paths against his
spectra: ff 6.7 dB rms** (the 4th to 10th harmonics 2-7 dB short; 16.0 on the linear bore),
**pp 6.5** (ours 4-7 dB bright from the 5th harmonic). The steepening's layout is the take's
first extension (held notes exact; a moving slide's is TB3's question).

### T8. A measured trombone: Braden's 88H (`scripts/brass/trombone_braden.py`)

Braden's thesis (Edinburgh 2006, the user's copy in cache/brass/sources/trombone/, its text
extracted beside it) has measured trombones as vector figures: `trombone_braden.py extract` ->
`data/datasheets/braden_2006_trombones.json` (Fig. 8.4: the Boosey & Hawkes 88H's equivalent
fundamental pitch, measured (BIAS) and his two models; Fig. 8.3 its impedance; Fig. 9.5 its
measured bore; Fig. 7.6 the RATH family's; Fig. 7.3 a typical large bore's; Table 5.1).

- **The 5th resonance's excess is the trombone's.** Measured, relative to the 4th: the 88H's 5th
  +34 c, the RATH bores +25-35, R9 +49; ours +40. Kept.
- Our bore with the boundary layer's dispersion (the transfer-matrix check) is within 9 c of the
  88H's measured resonances 3-10. **Resonance 2 is ~43 c sharp** of measured trombones (relative
  to the 4th): open, low priority (Braden: an aligned 2nd makes the low register easier, as on a
  bass trombone). Fitting our unmeasured front (mouthpiece, leadpipe; 7 parameters) to the 88H's
  measured curve left 9.5 c rms without its 2nd: not adopted.

### T9. The pedals (`scripts/brass/trombone_ends.py pedal ...`, `trombone_lab.LIPS["pedal"]`)

On the trombone's lip the pedal B flat 1 stayed 130-200 c flat or jumped a partial (T4). A
pedal's period is checked by the mouthpiece pressure's autocorrelation (`acf_cents`): an
"in tune" pedal at ratio 0.6 was its octave below (29 Hz), and the near-note reader can't tell.

- **The pedals' lip** (`LIPS["pedal"]`): 25 mm wide (the rim; Boutin's 1.1-1.5 cm is for
  B flat 2 and up), a quarter of the trombone lip's mass law (design: optimized on the pedal
  probe), and **the lips' mass rising with the breath** (x 0.5-1.4 of it along the path; design:
  a pedal at a fixed mass held only a few dB of breath). The embouchure moves per sample inside a
  line (the Rust loop's `embouchure` track, Python and Rust to 1e-9,
  `tests/brass/test_trombone_slide.py`).
- **B flat 1, A1, G sharp 1 (positions 1-3) play from 85-88 to 102-104 dB of sound power**, in
  tune by their period (TU Berlin's trombonist's B flat 1: pp 72, ff 103). **Their pp is
  13-17 dB over his** (open). **G1 to E1 (4-7) speak only at one soft breath, 12-25 c flat**:
  Myers 1998 (Edinburgh) writes that a tenor sounds pedals in positions 1-3 but not 4-7, which
  wide-bore players manage: a tenor's trait, kept.
- `pedal-grid` / `pedal-summary` / `pedal-steep` / `pedal-path` merge the pedals into
  `dynamics/path_nl.json` (each with its `mass` per path point).

### T10. The top (`trombone_lab.embouchure_of`, `trombone_ends.py top / place`)

On the trombone lip G4-C5 stopped 6-9 dB over TU Berlin's trombonist's pp and the notes over C5
spoke only from 106-111 dB (his ff). **Above F4 the lips' mass law falls faster than the note**:
x (f / F4)^-1.32 (0.86 at G4, 0.59 at C5, 0.40 at F5; design: optimized on the top's soft
floor; players speak of less lip in the mouthpiece up high, no measured mass by note found).
The twelve notes F sharp 4-F5 placed again on it (`place`), then the whole chain refitted for
them (grid, summary, steep, path; `dynamics/top_refit.log`, 2026-12-17): **G4-C5's softest now
0-5 dB over his pp (G sharp 4 8, C sharp 5 7); D5, E5, F5 have paths** (their softest 2, -3,
7 dB over his pp; D sharp 5 12). The law's mf breath sounded over his ff from D5 up (the paths
fell from mf to ff): mf is now held 3 dB under his ff (`trombone_dynamics.MF_UNDER_FF_DB`,
design; only D5-F5 move).

### T11. The player (`tutti/brass/trombone_player.py`, `scripts/brass/trombone_play.py`)

The trumpet's player (`trumpet_player`) through the horn's adapter pattern (`Follow`: the
trombone's paths, positions, slots), with the slide and the embouchure as tracks; nothing of
the trumpet's or the horn's edited. Its rules, each with its source in the module:

- **The slide's move** is a minimum-jerk stroke (Ekdahl 2001, KTH: two trombonists' slides,
  OptoTrak, come to zero velocity at every position). Between joined notes it takes
  0.04 + 0.15 s/m (sized to Lisboa et al., SMC 2023: legato transitions over the slide from
  first to fifth position, ~38 cm, 98 ms; on the valve 60 ms), centred on the soft tongue's dip.
  Between tongued notes it takes the gap's time, up to the arm's unhurried stroke,
  0.26 + 0.125 s/m (Ekdahl's professional at 60 bpm, Fig. 5.4: ~2.4 m/s peak over 0.40 m,
  ~0.55 m/s over one position). A tongued note before a move sounds no longer than leaves the
  slide that time (a far move's notes sat 15-19 c off with their tails on the glissando), never
  under half its spacing. A move under 4 cm is a position's tuning (D4, D5), not a move.
- **The legato**: a slurred note whose slide moves is soft-tongued (Lisboa 2023: "tongue
  articulation was necessary for muffling eventual continuous pitch variation"), at the
  trumpet's fitted ease 0.8, unless the slur crosses a partial against the slide's way (a
  natural slur; model knowledge, the trombone methods). **Measured as Lisboa measured** (the RMS
  curve from the first note's decay to the second's attack's end; the energy index): the
  soft-tongued joins 79-84 ms and 0.61-0.65 (far ones 79 ms, 0.61), **his trombonists 98 ms and
  0.59**; the natural slurs 57 ms and 0.65 (his valve 60 ms, 0.66). The ease swept 0.4-0.9
  (`legato`): 0.8 is the nearest that keeps every note.
- **The lip slurs, practised** (`trombone_play.py practise` -> `reports/brass/trombone/player/
  slurs.json`, read by `trombone_player.practised`; design: found by playing, the horn's way):
  nine pairs of neighbouring partials (first position's B flat 2 to D5, second's E4-G4-A4), up
  and down, at p / mf / f, the lips' reach past the note (0-350 c) or under it (0-200 c) on
  two-note slurs with nothing random; the table keeps the middle of the longest run that lands.
  **52 of 54 cells land at some reach.** Slurs up need more reach at p (B flat 3 to D4: 150 c
  and up at p, any at mf); slurs down from the 5th to the 4th 100-200 c, from the top's 9th and
  10th 25-50 c. **None lands at p up into the 6th, 7th and 8th** (D4 to F4, E4 to G4, G4 to A4:
  the top's bistable slots, problem 1 of the Fable handoff); the table holds mf's value there.
  Pairs it lacks fall back to the probed pairs and the horn player's rules.
- **The slots' floors** (the top at p): the tongued onset's scoop, a slur's dip under the note
  and the soft tongue's dip of the air are bounded by the note's own floor (design: A4 and
  A sharp 4 at p fell a partial).
- **The glissando** (mark `gliss` on the note arrived at): the slide and the lips together over
  the note before from a quarter of it, minimum-jerk, no tongue.
- **The slide's placement**: a draw per note out of first position (sd 6 mm at drift degree 1,
  3 mm at the default 0.5), put right by ear to 30 % over 0.12 s (provisional: Ekdahl
  "errors in the range of centimeters can easily be compensated by how the players uses their
  lips"; no spread in mm in his text).
- The drift and every other habit: the trumpet player's at its default degree 0.5 (the user's
  on the trumpet), the horn player's slot bounds on the lips' random part.

### TB3. The steepening's lengths follow the slide (2026-12-17)

The steepening's layout was the take's first extension: a slide cell's length goes from
4.0 mm in first position to 7.2 mm in seventh (the slide's air 1.37 -> 2.47 m), so a take from
first out to seventh steepened in the slide 1.8 x too fast. Now a moving take's layout is made
at its shortest extension (the substeps safe) and each slide entry's 1 / length is
2 / (n x the slide's cell length + the other cell's) per sample (`trombone_slide.steep_slide`;
the Rust loop's `SteepModel.slide_n`, `fixed_len`, `SlideModel.lens`). A held note is as before,
bit for bit. Checked: the moved layout equals one made at the other extension (1e-6), Rust
against Python to 1e-9 loud with the slide moving.

### T12. Fable's answer: the top's margin, the pedals' soft end, the 88H (2026-12-17)

Fable 5.2's answer is docs/fable/TROMBONE_ENDS_FABLE.md (its checks in docs/fable/trombone_ends/).
The user's brief: three steps in order, no engine change.

**Step 1, a margin on the top's paths** (`trombone_dynamics.py window | window-summary |
path --window | window-check`). Each top cell's slot is read through the player (PLAIN, the
steepened bore, the Rust loop): the arriving note's lips raised by c cents of tension over 10 ms
before its onset, the note landing when its period by autocorrelation (0.18-0.54 s) is within
30 c. It is read on four joins: from silence, tongued after the partial below, slurred from it,
tongued after the partial above. The ladder runs -75 to +100 c, in 12.5 c steps near the
floor; 1 957 takes. **The window's edges are from silence and the two tongued joins**
(`WINDOW_BOUNDS`). The slurred join's landing is set by the practised table's reach (fitted on
the old floor rows), so the practice is re-run on the placed rows instead. An edge is halfway to
the first failing raise. A row is placed at its window's middle, brought down while its pitch is
over +10 c (Fable's tolerance), never nearer the floor than 12.5 c (design). A window under
25 c (the brief's) leaves its row unmoved and is flagged. The row carries its seeded `floor_c`
and `room_c`, which `trombone_player.Follow` reads in place of the grid's slot bounds.
- **61 of 65 rows placed.** F4 to C5 at every dynamic: windows 25-125 c wide (A4 at pp the
  narrowest, 25 c), places -37.5 to +65.6 c of tension, at pitches -5 to +8 c.
- **Not placed: D5 at 0.25, E5 at 0.25, F5 at 0 and 0.25** (windows none / 12.5 / 12.5 c).
  Through the player those cells land an octave or a partial down from silence, where
  `lab.held` plays them in tune: a Fable handoff, docs/fable/HANDOFF_TROMBONE_GAPS.md (gap B).
- **Placed flat, as the window allows:** C sharp 5 at pp -16 c and p -12 c; D5 at pp -20 c and
  mf -9 c.
- **The fit has a name:** `$TUTTI_TROMBONE_FIT` "" is the placed fit (`path_nl.json`,
  `player/slurs.json`); "floor" is the top's fit before (`path_nl_floor.json`,
  `slurs_floor.json`). `player/listen/` (unheard) is not written over.
- **Held** (`window-check`): F4-C5 from pp to ff -6 to +8 c, levels within 0.8 dB of the floor
  rows. The four unplaced rows: D5 and E5 at 0.25 unsteady held, F5 at 0 / 0.25 +7 c.
- **The slurs practised again on the placed rows** (`trombone_play.py practise`).
- **The joins through the player** (`trombone_play.py joins`, Fable's e1c-e1f pairs at pp, p,
  mp, mf, `player/joins_<fit>.json`): with nothing random 47 -> **71 of 76**; with the random
  part's three draws 37 / 50 / 52 -> 70 / 72 / 73. The five misses with nothing random:
  - E4 and F4 slurred to G4 at mf go a partial up. G4 at mf is placed at +53 c, over the
    +31 c ceiling of its slur from below.
  - E4 -> G4 soft-tongued at p, and A4 -> G4 soft-tongued at mp and mf, go a partial down. The
    floor fit misses these too.
- **The listening set on the placed fit** (`player/listen_margin/`, the phrases as
  `player/listen/`, which is untouched; heard, the user: "these sound good to me"): 108 of 110
  within 25 c. The two misses are still
  there: `lip_slurs` F4 from D4 -260 c, `soft_top` G4 after F4 -227 c. Both land with nothing
  random and miss in one of three draws.
- **The stop rule.** The joins still miss with the path inside its window, and the brief's
  slurred ceiling leaves G sharp 4 at mf-ff no window of 25 c. With the slur as a ceiling only
  (`WINDOW_CEILING`, off; docs/fable/trombone_ends/s1_ceiling.py), G4 at mf has +6..+31 c. But
  G sharp 4's slur from G4 overshoots at every raise: the practised reach is keyed by partials,
  and 7-8 was practised on G4 -> A4. A Fable handoff: docs/fable/HANDOFF_TROMBONE_GAPS.md (gap A).

**Step 2, the pedals' soft end** (`trombone_ends.py pedal-grid | pedal-steep | pedal-path |
pedal-draws`). The grid's breaths now start at 0.1 x the mf law (0.1, 0.15, 0.2, 0.3, then
today's; Fable's), tensions to 1.25, the soft notes 2 s long (they speak slowly; design). Only
the new breaths were steepened, so the loud end is unchanged by construction.
- **pp on TU Berlin's trombonist's**: B flat 1 72.1 dB, A1 70.8, G sharp 1 69.5 (his 72.1 /
  70.8 / 69.5) at breaths 0.136 / 0.139 / 0.114 of the mf law. The rows from vel 0.5 up are
  as before.
- **Through the player at pp**: PLAIN 72.4 dB -1 c, 71.1 dB +2 c, 69.8 dB +2 c. Five draws with
  the random part: four within 1.6 dB of his, one 3.1-4.1 dB loud (the drift's level), every
  draw -5 to +10 c by the period (`ends/pedal_draws.json`).
- Open, not tuned (the brief): the pedals' pitch against his flat pedal (-40 c at pp), the soft
  pedal's tone, G1 to E1 (his G1 at ff is 100.6 dB), the pedal lip's 10 mm opening (design).

**Step 3, Braden's measured 88H as a second bore, checked only** (`trombone.Braden88H`,
`GEO_88H`, beside today's `Geometry`; `trombone_bore.py braden --geo 88h --bem`). Table 5.1's
slide, Fig. 9.5's back and bell (its bell by the horn's boundary elements, cut at r 20 mm), and
a provisional mouthpiece (Fable's `bowl`: 11 cm³, popping at 521.5 Hz). Against Fig. 8.3 / 8.4
(EFP re resonance 4, the transfer-matrix model with the wall's dispersion, loaded by the BEM):

| resonance | 2 | 3 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|
| measured | -64 | -4 | +34 | +18 | +15 | +24 | +27 | +37 |
| the 88H | -66 | +6 | +4 | +14 | +5 | **-3** | +26 | +42 |
| today's bore | -20 | +1 | +42 | +23 | +8 | +10 | +18 | +36 |

- Resonance 2 is within 2 c (today's is 44 c off), and so are 3, 6, 7, 9 and 10 within 10 c.
- Heights of 6 to 10: -3.4 to +0.2 dB (today's +3.3 to +5.1).
- **Fails: resonance 8 is 27 c under, the 9th peak 3.4 dB low.** Resonance 5 is 30 c under, as
  Fable expected.
- No provisional mouthpiece inside 10-12 cm³ / 500-535 Hz passes, with Table 5.1's front or
  today's (`docs/fable/trombone_ends/s3_front_bounds.py`). Fable's own row had 8 at 17 c under.
- A Fable handoff: docs/fable/HANDOFF_TROMBONE_GAPS.md (gap C). Refitting the whole trombone on it is
  about 4 h on 12 workers (the handoff's table); not done, the user's call.

### T13. The soft D5-F5 off the doubling band; the joins by ear (2026-12-17)

Fable's answer (docs/fable/TROMBONE_GAPS_FABLE.md), steps 1 and 2, on the user's word.

**Step 1, gap B's rows** (`trombone_dynamics.py`; ~900 takes in all, ~35 min on 12-14 workers):

1. **The split test in the fit.**
   - `_held_cell` reads each cell's period (`_acf_cents`) and its half-frequency line.
   - A cell is clean with the period within 30 c and the half line at least 30 dB under the
     note's (`DOUBLED_*`, Fable's b2_map.py: design).
   - `_clean` rejects a split cell in the secant (`steep`) too. The stored rows of other notes
     carry no flag and are kept as they are.
2. **A ladder of lips** (`steep --scan --notes D5,E5,F5 --breaths
   0.3,0.33,0.36,0.39,0.42,0.45,0.48`, 441 takes).
   - The lips go -125..+125 c by 12.5 c around the steepened rows (`SCAN_C`).
   - Each breath's row is the middle of the widest clean run, at least 3 cells, 37.5 c
     (`_row_of`, `SCAN_RUN_MIN`: design). A row nearest the pitch would be a lone clean cell at
     the band's edge (E5 at 0.39 and 0.42, F5 at 0.42).
   - A breath with no such run and a split cell in tune is a band (`doubled_band`): D5 0.33-0.42,
     E5 0.39, F5 0.42. This reproduces Fable's map (D5 has no clean cell at 0.36-0.42).
   - `repick` picks the rows again from the stored tries; the log is `dynamics/steep_softtop.log`.
3. **The path across a band** (`step_path`).
   - A level that falls between two rows with a band between them is played on the row nearer
     in level, and the point's target is that level (TU Berlin's kept as `target_tu`).
   - The player reads the breath for a velocity off the path's levels, so a target left between
     the rows was played inside the band. This is what took D5's first window to nothing.
   - The path also writes `path_nl_rows.json`, the path before placing: the fit "rows" the
     windows are read on, with `slurs_rows.json` a copy of `slurs_floor.json`, as the first
     windows were read on the floor fit.
   - `path --nl --rows` writes only that file.
   - With the old summary and windows, `path --nl --window` rebuilds today's fit byte for byte.
     The first check of that was void: a loop variable shadowed the flag, fixed.
4. **The windows** (`TUTTI_TROMBONE_FIT=rows ... window --notes D5,E5,F5`, 370 takes; `--extend`,
   45). Every point of the three notes has one: 56-88 c (before: 0-12.5 c on the four soft rows).

| row | breath x mf, lips | window (c) | place | target (TU Berlin) | held from silence |
|---|---|---|---|---|---|
| D5 pp | 0.30, 1.2593 | -25..+31 | +3 | 89.7 | -18 c |
| D5 p | 0.45, 1.2930 | -12.5..+44 | +16 | 99.2 (97.8) | -19 c (before: -16 c, unsteady) |
| E5 pp | 0.30, 1.2837 | -25..+31 | +3 | 92.3 | -7 c |
| E5 p | 0.36, 1.3189 | -44..+19 | -12.5 | 96.2 (97.9) | +0 c (before: -7 c, unsteady) |
| F5 pp | 0.30, 1.3032 | -25..+44 | +9 | 93.6 (on his pp; before 100.8) | -4 c, **unsteady** |
| F5 p | 0.38, 1.3518 | -25..+44 | +9 | 98.0 | +7 c |
| F5 mf | 0.45, 1.3021 | -25..+44 | +9 | 102.8 (102.5) | -10 c |

- D5 is 18-19 c flat soft whatever the lips do, its position's (Fable).
- **F5 at pp held from silence is unsteady.** Its breath is the edge where F5 speaks at all.
  Raising the lips there fades the note (93 dB at the row, 82 at +25 c), so the window's upper
  half is fading notes and its middle costs 2 dB.
- Three placed rows lose over 1 dB to their place: C5 pp, E5 pp, F5 pp. C5's is in the fit the
  user heard (held: -0.8 dB, steady), so no rule was added for it.
- D5's and E5's loud rows read the same windows as before. F5's loud rows moved a little with
  the new rows under them (f 0.543 -> 0.506 x).

**The player's rule** (`trombone_player.Follow.breath_pa`: design; the path's `bands`, built from
the path's own points either side of each band):
- A level asked between two such points is played at the nearer one, its breath and so its lips.
- Notes with no band are untouched.
- The sides must be the path's points: the lips follow the breath between those only. With the
  band's own rows as the sides, E5 and F5 at mp were played on lips 50 c over the row's clean run
  and split (19 off).
- The cost is a step in the level: D5 has two soft levels, pp (92.7 dB) and p (99.2); E5 between
  p and mf two (96.2, 103.6); F5 between p and mf two (98.0, 102.8). A swell steps across the
  band, as Fable said nothing cures.

**Through the player** (`trombone_softtop_check.py`, 168 notes):

| fit | pp | p | mp | all |
|---|---|---|---|---|
| margin (today's before) | 4 | 34 | 8 | 46 |
| the new rows, no rule | 0 | 12 | not run | |
| the rule with the band's rows as its sides | 0 | 2 | 19 | 21 |
| the new rows, the rule | **0** | **1** | **4** | **5** |

- The five are D5 a partial down at p (seed 2), F5 split at mp (seeds 1, 2, and 2 again
  tongued), E5 split at mp (seed 1).
- The practised slurs C5 <-> D5 (pairs 9-10, 10-9) were practised on the old D5 row; the slurred
  lines land every C5 -> D5 and D5 -> C5. They were not practised again.

**Step 2, the joins by ear**: `player/joins_listen/` (Status). Nothing is fitted to the gesture
before the user hears it.

### T14. R5, the joins between partials (2026-12-17, adopted by ear)

The user on `player/joins_listen/`: "let's go with r5". Fable's step 3 (docs/fable/TROMBONE_GAPS_FABLE.md).

**In the player** (`tutti/brass/trombone_player.py`, `Habits`; design: Fable's R5, found by playing):
- **The joins it plays** (`r5_join`): slurred or soft-tongued notes between partials, both notes
  among D4 and A4 (`r5_lo_midi`, `r5_hi_midi`), to mf (`r5_vel_max` 0.5).
- **The lips**: 250 c past the note going up (`r5_up_cents`). Going down, 175 c under it to
  `r5_down_soft_vel` (between p and mp) and 150 c above. No dwell; the practised table is not read.
- **The air** eased 0.8 (`r5_ease`), the note's own `slur_ease` / `leg_ease`, so neither the
  softest breath's bound (`_owned`) nor the practised table's ease takes it.
- **The bound**: the lips' random draw, the tongued scoop and a slur's dip stay 30 c inside the
  slot on the rows the window placed (F4 up: `lip_draw_room_placed_cents`; `room_c`, `_Placed`
  for `horn_player.in_slot`). Elsewhere they stay 10 c inside, where takes were heard (Fable).
- **Matches Fable's own R5** (a3_rules.json) on 25 of its joins, 24 to 0.1 c and one draw 0.4 c off.

**The windows** (`trombone_dynamics.py window --joins below_s`, F4-A4 read again with the
gesture, 185 takes; `r5_bound`):
- **As both edges** (Fable's question 1), the slur from below moved three rows: G4 mf -6 c,
  G sharp 4 mf -22, A4 p +12.5. The 76 joins then landed 76 / 75 / 75 / 76: A4 -> G4 slurred at
  mf, seed 2, and F4 -> G4 tongued at p, seed 1. Both land on the rows before, with either bound
  (the 30 c everywhere or on the placed rows only; `joins_r5_both_edges.*`).
- **So it bounds the floor only**: a raise fails where the slur falls short. Only A4 at p moves
  (+59.4 -> +71.9 c): G4 -> A4 slurred at p lands only from +62.5 c of raise, where the row sat
  3 c over that edge.

**Checks:**

| | today (the margin fit) | R5 |
|---|---|---|
| the 76 joins, nothing random / seeds 1-3 | 71 / 70 / 72 / 73 | **76 / 76 / 76 / 76** |
| the player's eleven phrases (drift on) | 108 of 110 (`listen_margin`) | **110 of 110** (`listen_r5`) |
| the soft top, 168 notes | 46 off | 4 off (draws) |

- The joins' cost is the depth the user heard: at mf a slur dips about 16 dB (today's 10).
- The phrases' slide legato is the same (energy index 0.60-0.72, 66-82 ms, against Lisboa's
  0.59 and 98 ms).
- Kept for the comparison: `joins_margin.*` (today's 76 joins), `window_nl_before_r5.json`.

## Next

1. **Heard and kept**: `player/listen_margin/` ("these sound good to me") and
   `player/joins_listen/` (R5 chosen). Removing the fits before (`$TUTTI_TROMBONE_FIT=floor`
   with `player/listen/`, and `margin`) is the user's call. The dynamics' set
   (`first/listen_dynamics_steep/`) is still unheard.
2. **The three gaps, answered and done** (docs/fable/TROMBONE_GAPS_FABLE.md; T13, T14). C: keep
   today's bore. B: open are F5 at pp (unsteady held from silence, at the edge where F5
   speaks), F5 / E5 at mp in draws, D5 18-19 c flat soft (its position), a swell stepping across
   the band. A: R5 covers D4-A4 to mf; the joins above A4 and at f / ff are the practised table's.
3. **The pedals, open** (not tuned, by the brief):
   - their pitch against his flat pedal (-40 c at pp);
   - the soft pedal's tone;
   - G1 to E1 (his G1 at ff is 100.6 dB);
   - the pedal lip's 10 mm opening (design).
   - Resonance 2's +43 c on today's bore (the 88H has it within 2 c).
4. TB1's energy check with the slide moving; the engine's missing dispersion (the user's call).
5. A trombonist's measured ff mouth pressure (the low notes' ff takes 3.2-4.9 x the mf law).

## For the user

- **Fetch**: Smyth & Scott 2011 (the measured trombone's whole bore and its impedance; ours is
  their table as Willemsen gives it):

  ```
  https://doi.org/10.1155/2011/151436
  ```

  and Braden's thesis (Edinburgh 2006, "Bore optimisation and impedance modelling of brass
  musical instruments": measured trombone bores and impedances), whose CORE copy refused the
  script.
- Decisions: the listening point; whether the 5th resonance is worth chasing before the
  dynamics.
