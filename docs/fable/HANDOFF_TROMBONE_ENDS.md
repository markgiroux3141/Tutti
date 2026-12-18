# Handoff to Claude Fable 5.2: the trombone's top at p, its pedals, its second resonance

Written 2026-12-17 by Claude Opus 5.5 at the user's offer ("If you get stuck, give me a prompt and
I can get Fable 5.2 ... to help solve the problems"), for Claude Fable 5.2 working in
`D:\Claude Code Projects\Tutti Physics Based Instruments` (branch `trombone`, Windows, Claude
Code; the trombone's work on the branch is uncommitted). This asks for **an outside opinion and a
plan with cheap checks**, not a build. Read `CLAUDE.md` (the hard rules: every value carries a
source; replicate, then relax; check against real players) and `docs/brass/TROMBONE_PLAN.md`
first, then this.

Earlier Fable handoffs found their answers by **auditing a value against its source**: the
flute's jet was driven twice as hard as its source (`docs/fable/FLUTE_TONE_FABLE.md`), the
cello's wolf was 13 dB too mobile (`docs/fable/CELLO_TONE_FABLE.md`). Look for that kind of
answer first.

## The instrument

A tenor trombone in B flat, two days old, on the trumpet's and the horn's engine
(`tutti/brass/lips.py`, `brass.py`; Rust `crates/tutti-brass/src/brass.rs`, Python the
reference): a finite-volume bore with the wall's boundary-layer loss (**without its dispersion:
every bore plays 15-45 c sharp of its drawing**, TROMBONE_PLAN.md T1), the slide as cells that
stretch with the extension (`tutti/brass/trombone_slide.py`), the bell by boundary elements, the
waves' steepening (`steepen.py`, `nl` 1), and a one-mode lip: the horn's "door" lip
(`horn_lab.LIPS["horn"]`, the trumpet's with a 3.5 mm channel) 13 mm wide (Boutin 2015's
trombonists' measured aperture). Per note an embouchure (`trombone_lab.embouchure_of`): the
pedals a 25 mm lip with a quarter of the mass law, its mass following the breath (design); above
F4 the mass x (f / F4)^-1.32 (design: the top's soft floor). The dynamics: per note a path of
breath and lip tension from TU Berlin's trombonist's pp to his ff, in tune, on the steepened bore
(`scripts/brass/trombone_dynamics.py`, `reports/brass/trombone/dynamics/path_nl.json`). The
player: `tutti/brass/trombone_player.py` (the trumpet's player through the horn's adapter, with
the slide), heard through `scripts/brass/trombone_play.py`.

What is right, by the checks: every note E2-F5 in tune from pp to ff (D5-F5 from 2-12 dB over his
pp); the cup's second harmonic and the lips' closed share against Boutin's players; the ff spectra
6.7 dB rms from TU Berlin's; the bore's resonances 3-10 within 9 c of Braden's measured
Boosey & Hawkes 88H (`data/datasheets/braden_2006_trombones.json`, his thesis in
`cache/brass/sources/trombone/`); the slide-legato joins 79-84 ms with an energy index 0.60-0.65
against Lisboa 2023's trombonists' 98 ms and 0.59. The user, on the first listening set: "the
sound is pretty close to a trombone".

## The problems

### 1. The top's partials at p: a start or a slur lands on the partial below (the main one)

From F4 up the trombone's partials lie 230-270 c apart (the 6th to 9th), and at p each note's
slot, as the linear grid reads it (`reports/brass/trombone/dynamics/grid.json`, tensions 1.0-1.4
in 43 c steps), is narrow above the partial below: G4 (2nd position, 7th partial), A4 and
A sharp 4 (8th) have 0-15 c of tension between their path and the partial below at p
(`trombone_player.Follow.floor`). With nothing random (`trombone_player.PLAIN`):

- **A tongued G4 after F4** (0.6 s notes, the tongue's stop between, the slide moving first to
  second over ~60 ms in the stop) sounds the 6th partial, 231 c low, for the whole note: at pp, p
  (-231) and mf (-217); with the lips started 0, +20, +40, +80 c over its tension alike. After
  0.25 s of silence it speaks in tune; after A sharp 3 (a lower partial far away) in tune; after
  E4 (the 6th in the same position, no move) in tune only when started 40 c or more over.
  **A tongued A sharp 4 after G4** (the 7th to the 8th, the slide moving in) sounds the 7th
  (-212). From silence both are in tune at every dynamic of their paths.
- **A lip slur down from A4 to G4 at p** (8th to 7th, same position): with the horn's dip (the
  lips 100 c under the lower note, held 20 ms) it lands on the 6th; with the dip bounded by G4's
  floor (5 c) it stays on A4.
- **What the practice found** (`scripts/brass/trombone_play.py practise`,
  `reports/brass/trombone/player/slurs.json`: nine pairs of neighbouring partials up and down at
  p / mf / f, the lips' reach past the note 0-350 c or under it 0-200 c): 52 of 54 cells land at
  some reach, but **no reach lands a slur up into the 6th, 7th or 8th partial at p** (D4 to F4,
  E4 to G4, G4 to A4); at mf they land only from 250-300 c past the note. Down, A4 to G4 lands at
  100-150 c. In the player's listening set (98 of 100 notes in tune) the two notes off are F4
  slurred from D4 at p (-266 c) and the tongued G4 after F4 at p (-233 c).

Our reading: at the top the lips' tension for one partial also sits inside the slot of the
partial below, so the note is bistable, and the bore's ring of the note before (its pitch
carried by the moving slide) decides the start. Real trombonists play F4 to G4 tongued at p
routinely. Which physics is missing or wrong?

- the ring's decay (the wall loss's size; the missing dispersion moves the resonances, not the
  loss; the slide's cells' loss is scaled by radius, `trombone_slide.tables`);
- the lip: one mode, the horn's door lip with its Q, width and mass law; at the top the mass
  law is design (x (f / F4)^-1.32); real lips at the top (Bromage, Campbell & Gilbert 2010's
  measured lips; Newton 2008's two-mode lips) may hold the partial better or reject the one below;
- the player: the tongue's release, the aperture set during the stop, the air's attack;
- or the bore: the top's resonances (5th to 12th) and their heights against a measured trombone.

### 2. The pedals' soft end

B flat 1, A1, G sharp 1 (positions 1-3) play from 85-88 to 102-104 dB of sound power with their
own lip (25 mm wide, mass law x 0.25-0.7 rising with the breath); TU Berlin's trombonist's
B flat 1 is 72 / 103 dB pp / ff. **Our pp is 13-17 dB over his.** G1 to E1 (positions 4-7) play
only at one soft breath, 12-25 c flat (Myers 1998: a tenor trombone sounds pedals in positions
1-3 but not 4-7; wide-bore players manage all). What would let a pedal start and hold at his pp?
(`scripts/brass/trombone_ends.py` `pedal`, `pedal-grid`, `pedal-summary`, `pedal-path`;
`reports/brass/trombone/ends/`.)

### 3. The second resonance 43 c sharp

Against measured trombones (Braden 2006: the 88H, and the RATH family's equivalent fundamental
pitch, Fig. 7.6) our bore's resonances 3-10 agree within 9 c (with the dispersion in the
transfer-matrix check, `scripts/brass/trombone_bore.py`), but resonance 2 is ~43 c sharp of
theirs relative to the 4th. Fitting our unmeasured front (mouthpiece, leadpipe) to the 88H's
measured curve left 9.5 c rms and did not reproduce its 2nd. Braden: an aligned 2nd makes the low
register easier, as on a bass trombone. Which part of a trombone sets resonance 2?

### Not asked, for context

- **TB3, the steepening's layout as the slide moves:** fixed on 2026-12-17 (the slide's cells'
  lengths follow the extension per sample; TROMBONE_PLAN.md "TB3").
- **The engine's missing dispersion:** an engine-wide change, the user's call.

## What is ruled out (don't redo)

- The 5th resonance's +34-40 c over its neighbours is the trombone's (Braden's 88H +34, the RATH
  bores +25-35, R9 +49): kept.
- The tongued G4's aim (0 to +80 c), the dip's size on a slur down (100 c lands a partial low, the
  floor's 5 c stays), the soft tongue's dip (bounded to 80 % of the note's softest breath: fixed
  A4 and A sharp 4).
- The top's lighter mass (x (f / F4)^-1.32) brought G4-C5's soft floor from 6-9 dB over his pp to
  0-5 (G sharp 4 8, C sharp 5 7) and gave D5-F5 paths; the trombone's own lip at the top spoke
  only from 106-111 dB.

## What to deliver

`docs/fable/TROMBONE_ENDS_FABLE.md`: for each problem, ranked by what is cheapest to check:
the physics you think is missing, the source (a measured trombone or trombonist, with the value
and where it is), the check against which reference, and the change. Cheap checks first (a
script against stored data, a sweep in Rust) before any engine change. Every value with its
source; nothing fitted to one recording.

## A paste-ready prompt

```
You are Claude Fable 5.2, giving an outside opinion on a physical model of a tenor trombone in
D:\Claude Code Projects\Tutti Physics Based Instruments (branch trombone). Read CLAUDE.md (the hard
rules), docs/brass/TROMBONE_PLAN.md, then docs/fable/HANDOFF_TROMBONE_ENDS.md, which states three
problems: (1) at p the top's notes, tongued after a neighbouring partial with a slide move, or
slurred down a partial, land on the partial below, though from silence they are in tune; (2) the
pedals' pp is 13-17 dB over a measured trombonist's, and G1-E1 only speak softly and flat; (3)
the bore's second resonance is ~43 c sharp of measured trombones'. Audit the values involved
against their sources first (the lip's Q, width and mass law at the top, the wall loss, the
pedals' lip, the bore's front), with cheap checks on the stored data and short Rust runs
(scripts/brass/trombone_play.py, trombone_ends.py, trombone_dynamics.py; the player is
tutti/brass/trombone_player.py). Do not change the engine, the defaults or any file outside
docs/fable/ without asking. Write docs/fable/TROMBONE_ENDS_FABLE.md: per problem, ranked by the
cost of checking, the missing physics you suspect, its source (paper, figure, value), the check
against which reference, and the change you would make. Every value carries a source.
```
