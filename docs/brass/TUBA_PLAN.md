# The tuba

The B flat contrabass tuba rebuilt on the trumpet's and the horn's stack, from 2026-12-16 on the
branch `tuba` (the worktree `Tutti-tuba`, off main 85d84c1, the horn merged). The order of work
is [TUBA_PLAYBOOK.md](TUBA_PLAYBOOK.md) (stages T0-T9); this file is what is built, what it was
checked against, and what is open. The first tuba (2026-11-29, `tutti/brass/tuba.py`, the
one-mode lip on `brass.py`) is described in [WOODWIND_PLAN.md](../woodwind/WOODWIND_PLAN.md)
"The tuba"; it is not edited (its fits are cached on its syntax tree), and its bore and valve
loops are the new tuba's tube.

## Status

*(2026-12-16. The user's decisions before computing: the tuba is the Besson BE994 fitted to its
measured impedance, as before ("BE994 BB flat (Recommended)"); the second reference player is
TinySOL's bass tuba ("TinySOL tuba (Recommended)"); a new worktree off main.)*

| Stage | State |
|---|---|
| T0, the baseline and the stack | **done** (2026-12-16): the tube frozen as data (its fits reproduce to 0.005 c); the door lip plays B flat 1 through `lips.simulate` in Rust with the tuba's pistons (1.9 x real time); a pitch reader and a tone measure for the tuba, checked on 207 notes of two tubists; the first tuba's faults measured again and split between the tube and the lips |
| T1, the tube (the mouthpiece) | **done** (2026-12-16): no provisional mouthpiece dimension in its range moves resonances 7-12 by more than 5 c (the backbore's exit: 19 c) or the heights above 300 Hz by more than 2 dB; kept as it is |
| T2, the bell by boundary elements | **done** (2026-12-16): the bell cut at r = 80 mm (two cuts within 1.8 c), solved to 8.5 kHz; with it as the end the first fit's bore read 20.5 c rms (its 1D end had been absorbed into its shape), so the bore before the bell was refitted with the bell held (the user's call, on the recommendation): **12.4 c rms**, valves' spread 13.8 c, loops re-cut (`config/brass/tuba_bore_bem.json`). The heights above 300 Hz +3.9 dB over the measured; the refit's leadpipe on its 0.25 m floor (open). See "T2" |
| T3, the lips and the notes at mf | **done** (2026-12-16): the lip "tuba" (the horn's wide lip, swept; design), the main slide in 6.3 mm: 36 of 36 notes hold at the provisional mf breath, -0.3 +- 6.3 c. See "T3" |
| T4, the listening point, the first listening set | **stop point 1, answered** (2026-12-16): the top 15-30 dB over TinySOL's mf from B flat 2 up; handed to Fable (docs/fable/HANDOFF_TUBA_TOP.md), answered in docs/fable/TUBA_TOP_FABLE.md: mostly a level mismatch (the provisional mf breath plays a tubist's ff), the rest the lip's mass and a contact spring that period-doubles. A candidate lip on held notes heard: "they sound pretty good to me". Not adopted. See "T4" and "The answer to stop point 1" |
| T5, the dynamics | **done** (2026-12-16/17): Fable's lip adopted (`tuba_horn.py`, the mass floor per sample, no engine change); every note B0-F4 held from pp to ff steady, 2.3-3.2 c rms; 37 of 43 reach the tubists' pp, mf and ff (B0-C sharp 1 6 dB short of ff, D sharp 4-F4 not soft). See "T5-T6" |
| T6, the fingerings by playing, the compensating valves | **done** (2026-12-16): the BE994's 3 + 1 compensating valves; the chart chosen by playing (B2 2 4, C3 4, G3 1 3 4; the bottom on a tubist's fingerings); the main slide kept |
| T7, the player | **done** (2026-12-17): the horn's player on the tuba; stop point 2 (a partial holds past the next: D3 to F3, B flat 3 to C4 not lip-slurred at p / mf), answered by Fable (docs/fable/TUBA_SLURS_FABLE.md): a slur up as a release and a restart; **adopted by ear** ("I think this is ok"). Then the tongued notes up: the release on them at every dynamic where the note has room, the soft ones with a narrow floor arriving above their tension (the tongued C4 after B flat 3 lands). See "T7", "The release adopted" and "The tongued C4" |
| T8, the low register and the pedal | **stop point 1** (2026-12-17): the fundamental of F sharp 1-D2 on valves is 6-15 dB stronger than TU Berlin's calibrated tubist's in sound power (F sharp 1 13-15, C2 6-7; B flat 1 open and D3 right, F2 6 dB weak); the cup's spectra are alike on every note, so it is made between the cup and the air on valved tubes the BE994's measurement never covered; the lip's mass by the note moves it 3-6 dB and holds fewer notes (in the code, inert). Handoff with a paste-ready prompt: docs/fable/HANDOFF_TUBA_LOW.md (the user's call). The pedal B flat 0 plays on today's lip (no reference; not in the player). See "T8" |
| T9, the record | this file, the CLAUDE.md entry; commit at the user's word |

**Open, for the ear and after it:** the low register's fundamental (T8, the handoff); D4 after
C4 tongued at p and C4 at pp (the soft end of their paths; "The tongued C4"); B0-C sharp 1 6 dB
short of the tubists' ff, D sharp 4-F4 not soft (T5); short notes inside fast slurs keep the
slur's dip (the release's `min_room`); the pedal B flat 0 not in the player (its grid, path and
chart); the practised lip slurs (`config/brass/tuba_slurs.json`) not practised again with the
release; every size of the release, the arrival and the gates is design, no tubist measured; the
flutter the user heard on some slurs (edge cases, accepted: "you might expect this in a real
instrument as well").

## The references

- **Iowa MIS tuba** (`tutti.core.reference.TUBA`): a Miraphone 1865U CC, five rotary valves,
  David Spies 2003, an Earthworks microphone at 5 feet. A hiss floor 25-32 dB under the notes
  (compare harmonics; bands only at ff); the lowest files break into fragments. Another
  instrument, a whole tone higher.
- **TinySOL bass tuba** (`real instrument samples/TinySOL tuba/`, fetched 2026-12-16): Ircam's
  Studio On Line, 1996-1999, ordinario, pp / mf / ff, F sharp 1 up (108 files; the README there
  has the provenance and the licence, CC BY 4.0). Player, instrument and microphone not stated.
- **Measured players' sound power**: `tutti/rooms/levels.py` `WEINZIERL_2018`'s tuba row.

## T0. The baseline and the stack

### The engine's constants reach the door lip only inside `tuba.engine()`

`tuba.py` sets four of `brass`'s module constants per call (`tuba.TUBA_ENGINE`: the 29 mm piston
stroke, slower pistons, the uncapped rest opening). Read in `lips.py`:

- **The stroke** is read at call time (`lips.setup` -> `brass.port_areas` ->
  `brass.VALVE_STROKE_M`), so a door-lip note is on the tuba's pistons only when
  `lips.simulate` runs inside `tuba.engine()`; outside it a valve left up leaves its loop's
  port partly open (the trumpet's 18 mm stroke against the tuba port's 18.5 mm). The pistons'
  times are read by `brass.perform`, likewise.
- **The rest opening's cap** (`LIP_H_MAX_M`) is not read at call time: `lips.Lip.h_max_m`'s
  default is fixed at import. It does not matter for the door lip: its rest opening is
  `k_m_hz / f_l` with `k_m_hz = 0` (the lips just touch at rest), so there is nothing to cap.
  For the old tuba's lip played through `lips.simulate` the cap must be passed explicitly
  (`Lip(h_max_m=1.0)`).

`tuba_lab` (the tuba's bench, beside `horn_lab`) wraps both calls.

### The tube as data

The first tuba's fits are cached on keys that include the bytes of `air.py`, `brass.py` and
`impedance.py`; those files have changed since 2026-11-29, so every key missed and
`tuba.instrument()` would have refitted for 25-65 min. The stored values were on disk
(`cache/brass/tuba_bore_fd8ef8189ede_*`, the kept fit, and its loops, breath, slots and slide
under `cd93f5012f2e`). `scripts/brass/tuba_tube.py check` recomputed on today's code what each
was fitted to: the 12 resonances within 0.005 c of the stored cents (12.25 c rms), each loop's
shift of the 4th resonance within 0.18 c of its interval. The passive physics has not moved, only
the keys. Frozen as `config/brass/tuba_bore.json` (the bore, the loops, and `first_tuba`: the
first tuba's breath law, slots and slide, for its baseline only); `tuba_lab.tube()` reads it.

### The path

`lips.simulate` in Rust with brass.py's lip and the tuba's constants is the first tuba's own
`brass.simulate` (Python) sample for sample (A#2, 1 s: 0.0 Pa apart), 3.7 x faster
(`tuba_t0.py same`). So the first tuba's faults are measured again on the fast path.

**The trumpet's door lip on the tuba, one note** (`tuba_t0.py door`; reports/brass/tuba2/t0/):
B flat 1, the opening's resonance 1.15 x the note, the provisional breath 0.93 kPa (`tuba_lab`'s
horn law carried down): it speaks, -3 c (the second estimate -4 c), steady (0.006 dB between
cycles), the lips shut 8.5 % of the cycle (trombonists 6-10 %, Boutin et al. 2015), radiated h1
6 dB under h2 with brass.py's monopole bell. 1.9 x real time a held note.

### The measures

Read before running, and both would have misled on a tuba:

- **The pitch.** `lip_soft.line_hz` reads the strongest line from 80 Hz up; `horn_lab`'s reading
  looks near the note only when that line is within 15 dB of the strongest. A real tuba's low
  notes have the fundamental 13-29 dB under the strongest harmonic, so both would read a right
  note on its 3rd or 4th harmonic (the horn's octave trap, in another form). `tuba_lab.pitch_hz`
  is the autocorrelation's period (YIN's normalized difference on the whole stretch, de
  Cheveigné & Kawahara 2002), refined on the strongest harmonic of its series; `comb_hz` is a
  second estimate independent of it (the harmonic sum's best fundamental near the note), and
  `measure` reports both. Tested on synthetic notes with h1 22 dB down: read within 1 c where the
  trumpet's reader says +2400 c (`tests/brass/test_tuba_lab.py`).
- **The tone.** `reference.tone` takes each harmonic as the peak within +-3 % of h f0 on a Welch
  spectrum of at most 2^15 points: 2.9 Hz a bin at 96 kHz, while +-3 % of a 35 Hz fundamental is
  +-1 Hz, which may hold no bin (h1 then reads -300 dB). `tuba_lab.tone` sizes the spectrum to
  the note (16 bins between harmonics) and its bands start at 20 Hz, not 50.

**The reader on the two tubists** (`tuba_t0.py reader`, reports/brass/tuba2/t0/reader.json):

| | notes | `pitch_hz` within 50 c | the trumpet's reader | the horn's | the two estimates agree |
|---|---|---|---|---|---|
| TinySOL pp / mf / ff | 108 | 108 | 53 | 91 | 108 |
| Iowa pp / mf / ff | 99 | 82 | 13 | 54 | 97 |

Iowa's 17 misses are its files' note cutting, not the reading: at mf and ff C sharp 1 to E1
read 70-150 c low (a note labelled a semitone off: the lowest files' fragments), at pp the middle
register's fragments 460 c; both estimates agree on each.

### The two tubists' fundamentals

h1 under the strongest harmonic (dB), their held parts:

| | F#1 | A#1 | D2 | F2 | A#2 | D3 | F3 | A#3 |
|---|---|---|---|---|---|---|---|---|
| TinySOL mf | 21.6 | 17.7 | 10.0 | 0.5 | 0.3 | 0 | 0 | 0 |
| Iowa mf | 24.6 | 13.5 | 15.5 | 12.7 | 7.6 | 4.0 | 5.8 | 0.3 |
| TinySOL ff | 30.6 | 24.3 | 14.5 | 11.8 | 6.1 | 5.0 | 1.6 | 0.5 |
| Iowa ff | 31.7 | 23.8 | 22.2 | 20.5 | 13.7 | 13.3 | 9.6 | 6.2 |

**At the bottom the two agree** (F sharp 1 to B flat 1: 14-25 dB at mf, 24-31 at ff): the target
two players hold, as the horn's low end was. From D2 up they part by 5-13 dB (another tuba, a
whole tone apart, other microphones): there the target is the band between them.

### The first tuba, measured again (`tuba_t0.py baseline`, baseline.json)

Every note held 2 s on its own slot and breath, mf (vel 0.5) and ff (1); `passive` is where the
input impedance puts the note's resonance (`tuba.passive_cents`), `pull` what the lips add:

- **Pitch.** mf: 34 of 36 speak (E flat 1 and E1 silent, F1 not held: its two estimates 1200 c
  apart). The record's "bottom octave 60 c sharp" is two different things:
  - **B1 to D2 (the 3rd partial on valve combinations) +39..+93 c, F sharp 1 +44**: the tube
    puts those resonances near 0 c where the rest of the tuba's sit 25-35 c flat, and the
    one-mode lip pulls them 55-80 c further (it pulls 13-20 c from the 4th partial up, 20-50 at
    the 2nd and 3rd). G1 to B flat 1 are in tune (pulled up 20-48 c from resonances 28-54 c flat).
  - **B2 to D3, the 5th partial, 23-48 c flat**: the tube's (the 5th resonance 36-61 c flat with
    every fingering), the horn's flat fifth again. A player lips them or takes another fingering.
  - **E flat 1, E1, F1**: the four plain valves' flaw (their resonances +112, +72, +34 c): T6.
- **The fundamental.** F sharp 1 to B flat 1: 6-10 dB under the strongest harmonic (both players
  14-25 at mf, 24-31 at ff): **10-20 dB too strong where the players agree**. From E2 up at mf
  inside the players' band (A2 up the fundamental strongest, as TinySOL's); at ff 5-20 dB too
  strong everywhere (both players' fundamental falls 5-10 dB from mf to ff, ours does not).

### The breath: no tubists' pressures found yet

Searched (2026-12-16) for measured tubists' mouth pressures: none tabulated. Bouhuys measured
trumpeters (4-14 kPa pp to ff; Fletcher & Tarnopolsky 1999 quote him); a review gives the tuba's
high notes 60-70 mm Hg (8-9 kPa: web: https://pmc.ncbi.nlm.nih.gov/articles/PMC6195392/); Arnold
Jacobs describes the tuba's as "as low as two ounces" in general playing, the greatest flow under
the least pressure (web: https://windsongpress.com/25-years-air-pressure-air-flow/; if ounces per
square inch, 0.86 kPa). `tuba_lab`'s provisional breath (the horn's two players' law carried
down: 0.93 kPa at B flat 1, 2.0 kPa at F3) lies between them. T3.1 looks further (Bouhuys 1964 /
1965's own tables, Goss 2013) before fitting anything to it.

## T1. The mouthpiece (`scripts/brass/tuba_mouthpiece.py check`, reports/brass/tuba2/t1/)

The PT-50's 33 mm cup and 8.3 mm bore are published (and its 7.5 mm rim); its cup depth, throat
length, length and backbore are not (looked for again 2026-12-16: retailers give "very deep,
funnel-shaped", no figures). The bore was fitted with them held, so its fitted lengths have
absorbed them; what a mouthpiece decides that a refit of the lengths cannot undo is the
impedance's shape. Each dimension moved alone inside a tuba mouthpiece's range (provisional:
model knowledge), on the open tube with the fit's 1D bell end, against the BE994's curve:

| Moved | Range | Resonances 7-12 after the slide re-tunes 2-5 | Heights above 300 Hz |
|---|---|---|---|
| cup depth (32 mm) | 22-44 mm | +3.7 to -3.2 c | +0.7 to -1.5 dB |
| throat length (6 mm) | 3-20 mm | +0.2 to -1.2 c | -0.2 to +0.9 dB |
| length (90 mm) | 80-100 mm | +2.5 to -1.9 c | -0.4 to +0.4 dB |
| backbore's exit (13.5 mm) | 11-16 mm | **-19 to +16 c** | +1.0 to -2.0 dB |
| throat (8.3 mm, published) | 7.0-9.5 mm | -1.3 to +0.7 c | +1.5 to -1.1 dB |

The model's profile with the defaults is `tuba.main_profile`'s exactly. With the 1D end the two
measured peaks above 300 Hz (321, 353 Hz) stand +4.9 / +5.1 dB over the measured ones (the record's
"about 2x higher"); under 300 Hz the model's peaks are 0-4.5 dB under them. **No mouthpiece in
range takes the top's +5 dB away**: that is left to the bell (T2). The backbore's exit (the
"Schaft" read as it) is the one value that would move the top notes; it is the first to sweep if
they fail in T3.

## T2. The bell by boundary elements (`tutti/brass/tuba_radiation.py`, `scripts/brass/tuba_bell.py`, reports/brass/tuba2/t2/)

`horn_bell` and `horn_radiation` as they are (not edited), the bare bell (no hand) on the tuba's
profile, joined by `tuba_radiation` (`TubaRadiation`, a `HornRadiation` with the tuba's cut, top
and grid).

**The cut.** At r = 20 mm (the trumpet's and the horn's) the tuba's bore is 2.6 m inside the rim,
outside the 1.6 m `horn_body` keeps. The cut is at **r = 80 mm, 0.48 m inside the rim**, where the
wall's slope (0.066) is near the horn's at its cut (0.047) (design). Checked: cut at 60 mm (0.79 m
in) instead, the open tube's input impedance with the bell's solution as its end moves 14
resonances by 0.0-1.8 c and the heights by under 0.4 dB: the 1D bore between the two cuts is
right.

**The top: 8.5 kHz, not 12.** The meshes grow with the bell (the cut at 80 mm: 244 / 332 / 450
panels in `horn_bell`'s three bands against the horn's 179 / 222 / 275; the ring integrals 80 /
112 / 144 points against 48 / 64 / 96). Timed (one process): band 1 3.0 s a frequency and 1.85 GB,
band 2 8.5 s and 4.6 GB; band 3 by the same scaling ~18 s and ~11 GB (not run). A tuba radiates
little up there: TinySOL's bass tuba at ff has a median -54 dB of its sound above 5.7 kHz and -64
dB above 8.5 kHz (the loudest note -39 / -49; at mf the recording's floor; Iowa's above 4 kHz is
its hiss). So the solution stops at 8.5 kHz (`tuba_radiation.TOP_HZ`, the output rolled off over
7.5-8.5 kHz, the plane wave's rho c / S above for the load), by the grid alone: `horn_bell`'s
first two bands. The loop's grid (25 Hz to 8.5 kHz): band 1 228 frequencies x 3.0 s, band 2 112 x
8.5 s, **about 14 min on two workers (9 GB)**; not run yet.

**The input impedance with the solved bell as the end** (`cuts`, 10 Hz grid to 600 Hz splined;
no fitted load between), against the measured and the fit's own 1D end:

| Resonance | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | rms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| measured, Hz | 33.0 | 58.3 | 85.5 | 115.1 | 145.7 | 175.0 | 202.8 | 233.4 | 262.4 | 288.5 | 321.5 | 353.3 | |
| the 1D end (the fit), c | -25 | -13 | +23 | +9 | -11 | -7 | +6 | -7 | -4 | +18 | -2 | -12 | 13.2 |
| **the solved bell, c** | -25 | -15 | +19 | +2 | -19 | -17 | -6 | -21 | -21 | -3 | -26 | -40 | **20.5** |
| the solved bell, height dB | 0.0 | -1.8 | -1.2 | -3.7 | -3.8 | -2.8 | -0.1 | -0.6 | -1.1 | -2.7 | +2.8 | +2.8 | |
| the 1D end, height dB | -0.1 | -2.0 | -1.6 | -4.3 | -4.4 | -3.2 | -0.2 | -0.3 | -0.3 | -1.2 | +4.9 | +5.1 | |

(The 1D end's 13.2 c rms here against the fit's 12.3: the measured peaks are read on another grid.)

- **The pass fails: 20.5 c rms against "within a few cents of 12.3".** The solved bell lowers each
  resonance against the 1D end by more as the frequency rises (-0.3, -1.9, -4.0, -7.1, -8.8,
  -9.9, -11.7, -14.1, -17.4, -21.0, -24.3, -28.1 c): the real bell's longer effective end. The
  bore was fitted with the 1D end, and its shape absorbed that end's error. The horn's bore,
  checked with the same solved bell, met its measured curve at 4.7 c (HORN_PLAN.md "HN0"), so the
  solved bell is the trusted end.
- **Above 300 Hz the measured peaks are at 321, 353, 385, 413, 449 Hz; the solved bell's 26, 40,
  53, 51, 81 c under them** (the 1D end's 2, 12, 19, 10, 34 c), and 2.8, 2.8, 3.7, 3.6, 5.9 dB
  taller.
- **The prediction ("the bell's real radiation lowers the model's resonances above 300 Hz") held
  in direction, half in size:** the heights above 300 Hz +5.0 -> +2.8 dB. The rest of the excess
  is a loss the model lacks or the measurement's (the horn's model peaks were 1-3 dB over its
  measured ones too).
- **The main slide alone** (the bell's mesh doesn't move with it): -10 / -20 / -30 / -40 mm give
  16.6 / **14.7** / 15.2 / 17.9 c rms; at -20 mm the 4th resonance is +31 c and the 12th -28 c. The
  error is in the shape, so a length cannot remove it.

**The call (the user's: the bore was settled, "don't reopen").** Either (a) refit the bore's 1D
part to the measured curve with the solved bell as the end (the bell past the cut held as solved,
the fit's family before it, the loops re-tuned after; one evaluation 1.5-2 s, about 30-60 min with
the valves' term), or (b) keep the bore and pull the slide 20 mm (14.7 c, the top resonances
20-40 c flat, for the lips and the player to meet in T3). The loop's grid (14 min) is valid for
both, since neither moves the bell past the cut. *(Wrong as first built, corrected below:
`horn_body` keys the solution on every bore point it keeps, the last 1.6 m, not only the bell
past the cut.)*

**The user (2026-12-16): "I'll go with your recommendation on this one, let's move to the next
step"**: (a), the refit.

### T2: the bore refitted on the solved bell (`tutti/brass/tuba_bore.py`, `scripts/brass/tuba_refit.py`)

**One bell for every candidate.** `horn_bell.horn_body` keeps the last 1.6 m of bore and keys the
solution on all of it, so a refit anywhere in that stretch would have needed a new solve (14 min)
per candidate; the first solve of the loop's grid was stopped after 2 min for that reason.
`TubaRadiation.body_obj` now gives `horn_body` the profile's last 0.74 m only (`BODY_M`: the cut
0.48 m in and its 0.15 m tail with a margin): the same mesh, the same solution, another key.

**The family** (`tuba_bore.Bore`): held, the mouthpiece (T1), the valve bore and **the bell, the
first fit's last 0.75 m** (from r = 62 mm to the rim, holding the cut and its tail); fitted as
`tuba.fit_bore` fits, the leadpipe's and the valve section's lengths and the branch from the
valve bore to the bell (its length, its radius at 0.3 / 0.55 / 0.75 / 0.9 of it, a monotone
cubic in log radius through the bell's first points so the slope runs on). The objective is
`tuba._bore_err`'s (the 12 resonances' rms cents, the pedal included, root-sum-squared with
valves 1 and 4's spread over resonances 2-6), every impedance with the solved bell as the end.
Written in the family, the first fit is reproduced within 0.17 mm of radius, shares the bell's
solution (one body key) and reads 20.6 c rms, spread 14.4 c (`refit_start.json`).

**The fit** (`refit_fit.json`; seeded differential evolution, 50 generations, then a bounded
Nelder-Mead: 3 870 evaluations, 48 min on 10 workers on a shared machine, twice the estimate):

| | The first fit (1D end) | The first fit, the solved bell | **Refitted, the solved bell** |
|---|---|---|---|
| The 12 resonances, c rms | 12.3 | 20.6 | **12.4** |
| Valves 1 and 4's spread, c | 14.6 | 14.4 | 13.8 |
| Leadpipe / valve section / branch to the rim, m | 0.362 / 0.526 / 4.660 | | **0.258 / 0.520 / 4.722** |
| The tube's length, m | 5.638 | | 5.590 |

Per resonance (`refit_check.json`, the frozen tube): -7, -5, +22, +8, -8, -2, +14, +1, -1, +14,
-10, -26 c (12.35 c rms); the heights -0.1 to -4.9 dB under 300 Hz, **+3.9 dB at the two above**
(the first fit with the solved bell +2.8, with its 1D end +5.0). The peaks past the measured 12
(376, 404, 432 Hz) are 40-70 c under the curve's (385, 413, 449 Hz): above the chart's top (D4 is
the 10th resonance, +14 c).

- **Pass on the resonances** (12.4 c against the fit's 12.3).
- **The fit lies on two edges of its box**: the valve section at 0.520 m (the fourth valve's
  windway ends at 0.50 m) and the leadpipe at 0.258 m against a floor of 0.25 m (design). A
  tuba's leadpipe is longer than that (the first fit's 0.36 m was already short); a fit
  that wants the front of the tube shorter is making up for something there (the mouthpiece's
  backbore, T1's one sensitive value, or the bore's family). Not pursued: the resonances pass
  and the lips come next. Open.
- **The heights above 300 Hz did not come down to the measured** (+3.9 dB): a loss the model
  lacks or the measurement's; the horn's model peaks were 1-3 dB over its measured ones too.

**The loops** cut by `tuba.tune`'s rule on the new tube (`tune`): 843 / 437 / 1 235 / 2 025 mm
(the first fit's 848 / 450 / 1 227 / 2 021), each within 0.01 c of its interval.
Frozen: `config/brass/tuba_bore_bem.json` (`tuba_bore.frozen()`); the first fit's
`config/brass/tuba_bore.json` stays as it was (T0's results read it).

**The loop's load** (`tuba_bell.py solve | check`, on the refitted tube): the bell solved on the
loop's grid (25 Hz to 8.5 kHz, 340 frequencies) and the passive load fitted (40 pole pairs, the
horn's), 20.5 min on two workers on a shared machine (the estimate: 14 idle). The open tube's
input impedance with the fitted load against the solved bell's own admittance: 14 resonances
within 0.08 c and 0.01 dB (`check.json`). **T2 passes.** The sound is heard as the sound power
(`TubaRadiation.point` "power", the horn's) until T4 compares the points.

## T3. The lips and the notes at mf (`scripts/brass/tuba_notes.py`, `tuba_lips.py`, reports/brass/tuba2/t3/)

On the tube the loop plays (the bore refitted on the solved bell, the fitted load, heard as the
sound power), at `tuba_lab.breath_mf_pa` (provisional: the horn's two players' law carried down;
no measured tubists' pressures found, searched again 2026-12-16: Bouhuys 1965 measured
trumpeters, not tubists, in what is quoted of it; an oboe dissertation; one 2026 Acta Acustica
paper refused the fetch and could not be identified).

### Round 1: the trumpet's lip and the wide lip (`tuba_notes.py table | compare`)

Every note of the chart (E flat 1 to D4) x 17 tensions (0.95-1.35 x the note) x 0.6 / 1 / 1.7 x
the mf breath, 2 s a note (10 s a cell of three; 9-10 min a table on 12 workers); the pick per
note is `horn_notes.pick`'s rule. The lips: the trumpet's door lip as it is; **"wide"**, the
horn's low register's lesson carried over (the horn's lip, its channel 3.5 mm, the opening as
wide as the cup, the PT-50's 33 mm, half the mass; design, scaled from the horn's 17.5 mm).

| | The trumpet's lip | **The wide lip** |
|---|---|---|
| Notes held at mf | 28 of 36 (none of E flat 1, F sharp 3-B flat 3, C sharp 4, D4) | **36 of 36** |
| Pitch at mf: mean / sd / within 10 c | -4.7 / 16.9 c / 19 | -11.7 / 13.5 c / 20 |
| The fundamental within 3 dB of the players' band | 14 of 27 | 25 of 35 |
| Harmonics 1-8 against the nearer player, median rms | 12.0 dB | **4.5 dB** |

(The players' band: TinySOL's and Iowa's mf, T0's `reader.json`; E flat 1 and E1 are Iowa's
fragmented lowest files alone, 32-34 dB: not trusted.)

What the wide lip leaves:

- **The bottom's fundamental is still strong where the players agree**: F sharp 1, G1, G sharp
  1 at 3.6 / 4.3 / 6.5 dB under the strongest harmonic, against the players' 19-25 (11-15 dB
  too strong); C2, C sharp 2 7-8 dB too strong; A1, B flat 1, B1 inside or near (15.2, 13.0,
  8.5). The trumpet's lip had the fundamental strongest on most of them (16-19 dB too strong).
  Their pitch is free: F sharp 1 and G1 hold steady from -47 to +25 c of tension's range.
- **Two clusters are flat and have no place in tune**: B2-D sharp 3 (the 5th partial, open and
  on valves) and F sharp 3-G sharp 3 (the 8th on valves), C sharp 4. Their steady band at mf
  ends 16-30 c under the note (B2: -56 to -30 c, then a partial up), so no tension fixes them.
  The tube puts D3's resonance 21 c under the note (the measured BE994's 13 c, the refit's
  8 more), and the lip plays at most 5 c over it. The horn's 5th partial was 25-35 c flat too.

### Round 2: one value at a time around the wide lip (`tuba_lips.py sweep`, `lips_sweep.json`)

13 notes (the bottom F sharp 1, G1, G sharp 1, C2, C sharp 2; the flat B2, D3, G3, C sharp 4;
the controls B flat 1, F2, B flat 2, F3) x 13 tensions (1.0-1.3) x the soft and the mf breath,
21 variants. "Bottom": the five's fundamental, dB outside the players' band +-3 dB (negative:
ours stronger); "reach": the four flat notes' highest steady pitch at mf (capped at 0), mean.

| Variant (one value) | Bottom, dB | Reach, c | Controls in tune | Level, dB |
|---|---|---|---|---|
| wide | -10.6 | -20.0 | 3 / 4 | 0 |
| **the contact's Q 3** (wide: 1) | **-6.0** | **-7.9** | 4 / 4 | +3.4 |
| **the outward resonance's place x 0.8** | **-7.2** | **-9.5** | 4 / 4 | +2.5 |
| **the channel 2 mm** (wide: 3.5, the trumpet's 2) | **-7.6** | **-10.2** | 4 / 4 | +1.4 |
| **the mass x 0.35** (wide: 0.5) | **-7.6** | -14.7 | 4 / 4 | +2.2 |
| width 40 / 25 mm | -9.9 / -11.6 | -17.4 / -25.8 | 4 / 3 | +0.7 / -0.8 |
| eye 0.375 / 1.5 mm | -9.7 / -11.8 | -17.8 / -24.1 | 3 / 3 | +1.0 / -0.9 |
| Q 3 / 5; the outward Q 1.2 / 2.4 | -11.3 / -10.3; -10.5 / -10.6 | -21.8 / -21.7; -25.2 / -18.9 | 4 / 4; 3 / 3 | within 0.5 |
| swing open 0.6 / 1.2; lever 0.25 / 0.75 | -10.7 / -10.4; -10.8 / -10.8 | -30.0 / -19.2; -20.8 / -20.8 | 2 / 4; 4 / 4 | within 0.5 |
| the contact's Q 0.5; place x 1.2; channel 5 mm; mass x 0.7 | -12.6; -11.9; -8.5; -12.6 | -40.6; -28.0; -35.1; -28.6 | 0; 2; 0; 3 | |

- **The two faults move together**: every value that lightens the fundamental at the bottom
  also lets the flat notes reach higher, and the reverse. Four move both the right way; none
  alone passes (best: the bottom 6 dB too strong, the flat notes 8 c short).
- **F sharp 1's fundamental does not move** (2-5 dB under the strongest harmonic in every
  variant; the players 22-25). It is on valves 2 + 3, the usual fingering (first written here
  as "a tubist plays it 2 + 4": wrong, 2 + 4 is six semitones down, E1). G sharp 1 reaches 15 dB
  with the four.
- The contact's Q 3 is the lever the horn turned down: a lip in contact is lossier than in free
  motion in the sources the trumpet's lip was built on (Adachi & Sato 1996, Q 0.5). Weighed if a
  winner rests on it.

**Round 2b, two together and all four** (the same 13 notes):

| Variant | Bottom, dB | Reach, c (the four's tops) | Controls | Level, dB |
|---|---|---|---|---|
| contact Q 3 + place x 0.8 | -4.8 | -3.0 (-10, +4, -3, +10) | 4 / 4 | +4.5 |
| contact Q 3 + channel 2 mm | -6.0 | **-0.2** (+1, +16, -1, +14) | 4 / 4 | +2.9 |
| contact Q 3 + mass x 0.35 | -4.6 | -3.3 | 4 / 4 | +4.6 |
| place x 0.8 + channel 2 mm | -6.1 | -6.0 | 4 / 4 | +3.2 |
| place x 0.8 + mass x 0.35 | -5.3 | -5.1 | 4 / 4 | +4.1 |
| channel 2 mm + mass x 0.35 | -6.0 | -5.7 | 4 / 4 | +3.2 |
| **all four** | **-3.9** | **0.0** (+1, +28, +6, +22) | 4 / 4 | +5.5 |

With all four the flat notes reach their pitch; the bottom's fundamental: F sharp 1 9.0 dB under
the strongest harmonic (players 21.6-24.6), G1 12.8 (19.0-21.7), G sharp 1 16.5 (20.4-24.1), C2
9.0 (15.0-17.7), C sharp 2 7.9 (13.8-13.9): G sharp 1 within 1 dB of the band +-3, G1, C2, C sharp
2 about 3 outside, F sharp 1 10. Not the wall of the playbook's first stop point: both faults
still move.

**Round 2c, without the contact's Q and past the four** (the same 13 notes):

| Variant | Bottom, dB | Reach, c (the four's tops) | Controls | Level, dB |
|---|---|---|---|---|
| **place x 0.8 + channel 2 mm + mass x 0.35 ("tuba")** | **-4.4** | **-0.3** (-1, +11, +3, +15) | 4 / 4 | +4.8 |
| all four, the contact's Q 5 | -4.0 | 0.0 | 4 / 4 | +5.6 |
| all four, the place x 0.7 | -3.7 | -9.1 | 4 / 4 | +5.6 |
| all four, the mass x 0.25 | -3.1 | 0.0 | 4 / 4 | +6.4 |

The contact's Q adds 0.5 dB at the bottom and nothing to the reach, so it is left at the wide
lip's 1 (the sources' lossier contact kept). **The lip for the tube is "tuba"**
(`tuba_notes.LIPS["tuba"]`: the trumpet's door lip with the opening as wide as the cup, 33 mm, its
outward resonance's place x 0.8, its channel 2 mm, the mass x 0.35 of the trumpet's; design, by
the sweep). Pushing further (the place x 0.7, the mass x 0.25) buys under 1.5 dB at the bottom
and costs the reach or 1.6 dB of level: the sound power's bottom is on a plateau 3-4 dB outside
the players' band.

**Where the bottom is heard** (`tuba_lips.py points`, `points_sw08+th2+m035.json`; the fundamental
in dB under the strongest harmonic, the pick at mf):

| Note | The players | In the cup | On the axis, 1 m | Iowa's 1.52 m, on the axis | 45 deg | 90 deg | 135 deg | Sound power |
|---|---|---|---|---|---|---|---|---|
| F sharp 1 | 21.6-24.6 | 0.5 | 14.1 | 14.5 | 13.6 | 11.1 | 9.7 | 8.8 |
| G1 | 19.0-21.7 | 0 | 13.8 | 13.9 | 13.5 | 12.6 | 12.5 | 12.4 |
| G sharp 1 | 20.4-24.1 | 0 | 14.9 | 14.8 | 14.5 | 14.1 | 15.2 | 16.0 |
| C2 | 15.0-17.7 | 0 | 16.2 | **16.7** | 14.6 | 10.4 | 8.9 | 8.2 |
| C sharp 2 | 13.8-13.9 | 0 | 13.1 | **13.5** | 11.5 | 8.7 | 7.8 | 7.3 |
| B flat 1 | 13.5-17.7 | 0 | 19.4 | 19.1 | 17.3 | 17.8 | 19.8 | 18.1 |

In the cup the fundamental is the strongest line (as on the horn): the lips make it and the bell
takes it down, by up to 8 dB more on the axis than in the sound power. On the axis C2 and C sharp
2 are in the players' band, B flat 1 1.4 dB over it, F sharp 1-G sharp 1 5-7 dB too strong.
**The sound power was the wrong reading for a recording**: which point stands for Iowa's and
TinySOL's microphones is T4's question (Iowa's distance is 1.52 m; its angle to a bell pointing
up, and TinySOL's setup, unknown). No wall yet: F sharp 1-G sharp 1 are the open part.

### The table on the "tuba" lip, and the main slide (`tuba_notes.py table | slide | compare`)

| | The wide lip | **The "tuba" lip** | **On the pulled slide** |
|---|---|---|---|
| Notes held at mf | 36 of 36 | 36 of 36 | **36 of 36** |
| Pitch at mf: mean / sd / within 10 c | -11.7 / 13.5 c / 20 | -2.0 / 7.3 c / 29 | **-0.3 / 6.3 c / 31** |
| The fundamental within 3 dB of the players' band (sound power) | 25 of 35 | 25 of 35 | 25 of 35 |
| Harmonics 1-8 against the nearer player, median rms (sound power) | 4.5 dB | 5.4 dB | 5.6 dB |

The slide (`slide_tuba.json`, `horn_notes.slide`'s rule on the resonances a tubist tunes on, 2 3
4 6 8, every valve combination; the steady bands' middles): **pushed in 6.3 mm** (0.62 c a mm on
the 5.59 m tube; +3.9 c). The bands' middles by resonance before it: 2 +3.6, 3 +0.8, 4 -8.6, 5
-23.0, 6 -16.6, 8 -10.2, 9 -1.1, 10 -6.4 c (the tube's own spread, the refit's 12.35 c rms). On it
(`table_tuba_slide.json`) five notes are 11-15 c out at their pick: D sharp 1 +15 (Iowa's
untrusted lowest), B2 -12, C3 -11 (the 5th resonance), G3 -11, G sharp 3 -11; each reaches its
pitch higher in its band (round 2c's reach). **T3 passes** on pitch (within about 10 c) and
every note holds; the bottom's fundamental is the listening point's (above).

Two players disagree at the top by 25 dB: TinySOL's B flat 3-D4 at mf are nearly sine-like (h3
35-37 dB under h1), Iowa's bright (h3 10-11 dB); ours near Iowa's. C sharp 4 and D4 have
TinySOL's alone (hence their 27-30 dB "miss").

## T4. The listening point and the first listening set (`scripts/brass/tuba_listen.py`, reports/brass/tuba2/t4/)

### Every note at six points (`tuba_listen.py points`, `points_tuba_slide.json`)

Every note of the slide table at its pick, mf, the linear bore, heard at each point, against
each player read by `tuba_lab.tone` alike. Medians per register (low D sharp 1-B1, mid C2-B2,
top C3-D4): harmonics 1-8 rms / the 1.5-4 kHz band / the 4-8 kHz band (ours - theirs, dB) / the
fundamental (+: ours stronger).

| Point | vs TinySOL low | mid | top | vs Iowa low | mid | top |
|---|---|---|---|---|---|---|
| on the axis, 1 m | 4.3 / +14 / +13 / +3 | 4.9 / +17 / +15 / -8 | 23.6 / +32 / +21 / -6 | 5.7 / . / . / +10 | 4.0 / . / . / +1 | 11.2 / . / . / -3 |
| 45 deg | 4.0 / +2 / -10 / +4 | 4.5 / +6 / -8 / -6 | 16.9 / +22 / -2 / -5 | 6.4 / . / . / +10 | 4.7 / . / . / +2 | 5.4 / . / . / -1 |
| 90 deg | 3.8 / -8 / -21 / +5 | 5.1 / -4 / -17 / -3 | 11.9 / +14 / -10 / -1 | 8.4 / . / . / +10 | 8.1 / . / . / +5 | 3.4 / . / . / +3 |
| 135 deg | 4.1 / -10 / -24 / +5 | 6.3 / -5 / -20 / -3 | 10.7 / +14 / -13 / 0 | 8.6 / . / . / +9 | 9.6 / . / . / +5 | 5.8 / . / . / +3 |
| **the sound power** | 4.4 / **+5 / -1** / +5 | 4.6 / **+8 / +3** / -5 | 18.3 / +25 / +9 / -3 | 7.3 / . / . / +10 | 5.3 / . / . / +4 | 6.3 / . / . / 0 |

- **Iowa's bands above 1.5 kHz are its hiss** (-26 to -38 dB re the whole, flat to 16 kHz; its
  harmonics there stand 3-7 dB over the noise between them): Iowa judges harmonics only.
  TinySOL's stand 10-19 dB over its floor: real.
- The sound power puts the low and middle notes' bands nearest TinySOL's (F sharp 1, C2 within
  0-4 dB). From B flat 2 up ours is **17-34 dB brighter at 1.5-4 kHz** than TinySOL's mf at every
  point but 90 / 135 deg, and those are 10-20 dB too dark at 4-8 kHz.

### The top is the lips' closing, not the breath (`tuba_mf_breath.py`, `mf_breath.json`)

TinySOL's tubist from mf to ff: the 1.5-4 kHz band -55 -> -23 dB on C2, B flat 2, F3, B flat 3
(pp -55 to -59). Ours at the sound power, the provisional mf breath x 0.4 / 0.6 / 0.8 / 1:

| Note | TinySOL pp / mf / ff | Ours linear | Ours with the bore's steepening |
|---|---|---|---|
| C2 | -55 / -55 / -24 | -53 / -53 / -52 / -51 | -54 / -52 / -42 / -34 |
| B flat 2 | -59 / -55 / -23 | -46 / -46 / -43 / -39 | -47 / -37 / -30 / -24 |
| F3 | -57 / -56 / -23 | -46 / -39 / -35 / -32 | -40 / -30 / -25 / -21 |
| B flat 3 | -59 / -63 / -26 | -37 / -33 / -31 / -29 | -32 / -25 / -21 / -17 |

From F3 up no breath reaches TinySOL's mf or pp; harmonics 6-8 sit at -28 to -35 dB at every
breath. They are made at the lips: in the cup harmonics 5-8 are already at -28 to -32, and the
lips are shut 6.3-6.4 % of every cycle at 0.6, 1 and 1.7 x the breath on every note (the T3
table's rows). Across all 32 lips of T3's sweep the share stays 4.5-9 % and F3's band at the soft
breath -29 to -48 dB (TinySOL's mf -56): none reaches it. The steepening adds 12-17 dB more at the
provisional mf (and costs 14 x the time). Iowa agrees in direction: on B3 and C4 ours is 3-8 dB
brighter on harmonics 3-8, its own values there bounded by its hiss.

### The closing's own dials (`tuba_top.py`, `top.json`)

The trumpet's soft-lip answer (docs/fable/TRUMPET_SOFT_LIP_FABLE.md 1.2) found the door's top made
by how the lips close (a stiff contact's bounce, the swing's swept flow into the cup), and a soft
contact took its soft top to within 3-8 dB of Iowa's pp. T3's sweep had not moved those dials.
One at a time on the "tuba" lip, the four notes at their picks, the 1.5-4 kHz band at the soft /
mf breath (TinySOL's mf: C2 -55, B flat 2 -55, F3 -56, B flat 3 -63 dB):

| Variant | C2 | B flat 2 | F3 | B flat 3 | Closed | Pitch |
|---|---|---|---|---|---|---|
| "tuba" (contact 10, swept 4 mm, smoothing 0.75 mm, area exponent 2) | -52 / -50 | -46 / -38 | -38 / -32 | -33 / -29 | 5.6-6.4 % | -4 to +8 c |
| contact x 3 / 1 / 0.3 | -51..-49 / -50..-43 | -44..-36 / -38..-33 | -38..-36 / -31..-30 | -31..-30 / -28..-26 | 7-12 % | unchanged |
| swept flow 2 mm / 0 | -52 / -50 | -46..-47 / -39..-40 | -38..-39 / -32..-33 | -33 / -29..-30 | 5.7-6.9 % | to 26 c flat |
| smoothing 1.5 / 3 mm | -54..-53 / -52..-53 | -46..-48 / -44 | -44..-45 / -36..-41 | -36..-41 / -30..-33 | 5.8-6.3 % | +1 to +10 c |
| area exponent 1 | -44 / -43 | -35 / -32 | -36 / -33 | -35 / -31 | 5.2-6.4 % | unchanged |
| contact 1 + no swept flow (+ smoothing 3 mm) | -51..-53 / -46..-51 | -39..-47 / -35..-39 | -36..-41 / -30..-36 | -30..-37 / -26..-31 | 9-11 % | 4-26 c flat |

**On the tuba a softer contact brightens the top** (the lips then stay shut longer, 7-12 % of the
cycle), the reverse of the trumpet's; the swept flow moves the pitch, not the top; the area law's
smoothing is the one dial that darkens (3 mm: F3 and B flat 3 at the soft breath -45 / -41), still
11-22 dB short of TinySOL's mf. **This is the playbook's first stop point** (a question about the
lip model, not its values): the handoff is docs/fable/HANDOFF_TUBA_TOP.md.

The first listening set (`tuba_listen.py listen`, reports/brass/tuba2/t4/listen/, README there) is
played at the provisional mf breath, which the answer below shows is a tubist's ff: it is the
"today" take, not an mf. Not heard as a set.

### The answer to stop point 1 (docs/fable/TUBA_TOP_FABLE.md, commit 2110910)

A Fable session answered the handoff (`scripts/brass/fable_tuba_*.py`, reports/brass/tuba2/fable/).
Read its sections 1, 4, 7 and 8. In short:

- **Most of the 15-30 dB was the level.** `tuba_lab.breath_mf_pa` (2.0 kPa at F3) plays 110-120 dB
  of sound power on C2-B flat 3, a calibrated anechoic tubist's **ff** (TU Berlin's database,
  Weinzierl et al. 2017, doi 10.14279/depositonce-5861.2: pp 86-99, ff 110-119 dB; the third
  tubist, `reports/brass/tuba2/fable/tuberlin.json`; sound power = `rad_db` at "power" + 14.65 dB).
  The handoff had compared our ff with TinySOL's mf, and "every breath" was 0.4-1.7 x that ff
  (the lips start near 0.05 x). At the players' mf (13 dB under ff: TinySOL's and Iowa's median
  steps) T3's lip is within 1 dB of TinySOL's 1.5-4 kHz band on C2, 7 dB over on B flat 2, 10 on
  F3, 26 on B flat 3.
- **The rest is the lip's mass falling as 1 / f** (T3's `mu_hz`: 0.9 kg/m^2 at B flat 3): a light
  lip makes the level from a wide swing under little breath, cutting the flow harder. A floor at
  3.0 kg/m^2 (T3's law under about C sharp 2) takes 5 dB off F3's mf band and 11 off B flat 3's.
- **T3's contact spring period-doubles** (0.5-1.5 dB) where the lips begin to touch, which is
  where pp and mf lie on F3-B flat 3. `contact_k` 0 with `q_closed` 1 is steady (shut 6-13 % of the
  cycle at ff; trombonists 6-10 %, Boutin 2015).
- **The candidate** (`fable_tuba_lip.py`, held notes, no engine change): T3's lip with that floor
  and closure, the main slide -30.5 mm, dynamics by sound power (pp and ff lines through TU
  Berlin's nine notes, mf 13 dB under ff). Steepened: 36 of 36 speak at pp, mf, ff, steady
  35 / 36 / 36; at mf -2.8 c mean, 7.7 c rms, 30 within 10 c; the band at mf -53 / -49 / -51 / -49
  dB on C2 / B flat 2 / F3 / B flat 3 (TinySOL -55 / -55 / -56 / -63); pp to ff brightening 25-38
  dB (the tubists 23-39).
- **Heard** (reports/brass/tuba2/fable/listen/: F3 and B flat 2, today, the candidate at pp / mf /
  ff, TinySOL's same notes): the user, 2026-12-16, "they sound pretty good to me" (no file named;
  those files are kept). Nothing is adopted yet.

Not tested: phrases, attacks, slurs, tonguing on the springless closure; the Python reference on
`contact_k` 0 / `q_closed` 1 (every run was Rust); any point but the sound power. Uncertain: the mf
level (a step borrowed from two uncalibrated tubists); one calibrated tubist; the mouth pressures
(mf 0.3-1.7 kPa, ff 0.9-4.7) about 2.5 x under Stone 1874's bombardon, the only tuba figure found;
whether the BE994's slide has 30.5 mm of room. TU Berlin's recordings are not in the repo (CC
BY-NC as read: check before copying; `fable_tuba_tuberlin.py fetch DIR` gets them).

**The order of work from here** (its section 8): (1) the dynamics by sound power, as
`horn_dynamics.py` did, `breath_mf_pa` becoming only a unit of pressure; (2) the lip in a `tuba_*`
module, the closure first (two existing `Lip` fields), then the mass floor: `lips.Lip` takes `mu`
or `mu_hz`, not the larger, so a line crossing 79 Hz needs the mass per sample, either the horn's
opt-in embouchure input driven by a tuba wrapper or a floor in the loop (an engine change: the
user's call); (3) the slide refitted (`tuba_notes.py slide`), then the table; (4) E flat 1 +13,
B2 -20, C3 -19, E flat 3 -12, F sharp 3 -19, C sharp 4 -16 c at mf: a chart by playing
(`horn_chart.py`'s method, the fourth valve first); (5) a tension per dynamic for the 5 c fall
toward ff; (6) still open: B flat 3's mf, the mf's shape from F3 up, the ff dark on F sharp 1-B
flat 2, the bottom's fundamental 9-19 dB strong with harmonics 6-8 weak at mf, G sharp 3's pp.

## T5-T6. The lip adopted, the compensating valves, the fingerings by playing, the dynamics

*(2026-12-16, the user: "let's keep working on this instrument until it reaches a point we can
call done". Fable's order (its section 8) run with the playbook's T5 and T6 merged: the
fingerings are chosen before the expensive dynamics path, so that the path is run once.)*

### The lip, in a module (`tutti/brass/tuba_horn.py`)

`tuba_horn.LIP` is T3's lip with `contact_k` 0 and `q_closed` 1, its mass law T3's; the floor
(3.0 kg/m^2) is carried per sample by the Rust loop's opt-in embouchure input
(`horn_embouchure.simulate`, the horn's): the mass law per sample is
max(T3's `mu_hz`, 3.0 x f_lip), so the mass is max(T3's law, the floor) at every step, inside a
line whose lips glide too. **No engine change: of the two ways the write-up named, this is the
one that needs none** (a floor inside the loop would be an engine change and the user's call).
A held note played so is the write-up's per-note lip (`fable_tuba_lip.lip_for`) to 1e-9 of the
cup's pressure, over the floor (F3) and under it (C2): tests/brass/test_tuba_horn.py.

### The compensating valves (`tuba_horn.Tube.comp_loops_m`, `scripts/brass/tuba_comp.py`)

The BE994 is a 3 + 1 compensating tuba; the first tuba had four plain valves (the user's call
then, 2026-11-29). As the horn's F side: three more valves in the valve section
(`COMP_SPANS_M`, between the four's spans; provisional: the section is a cylinder at the valve
bore), pressed with valve k when valve 4 is down (`keys_down`; the player gives each the lesser
travel of its valve and the fourth, `tuba_player.compensated`). Without them the horn is the
refitted tube's to the bit (the test). Cut as a maker cuts the slides (the plain loops' rule:
4 + k puts the 4th resonance 5 + its interval semitones under the open horn's; design:
optimized): 243.6 / 112.9 / 433.6 mm (`config/brass/tuba_comp.json`). Resonances 2-6 against
equal temperament from the open horn's (`reports/brass/tuba2/t6/comp.json`; plain -> compensating):

| keys | semitones | res. 2 | res. 3 | res. 4 | res. 5 | res. 6 |
|---|---|---|---|---|---|---|
| 1 4 | 7 | +125 -> +96 | +52 -> +6 | +39 -> 0 | +44 -> -2 | +21 -> -22 |
| 2 4 | 6 | +85 -> +76 | +45 -> +26 | +16 -> 0 | +27 -> +10 | +9 -> -10 |
| 3 4 | 8 | +165 -> +102 | +64 -> -18 | +69 -> 0 | +63 -> -21 | +47 -> -24 |
| 1 3 4 | 10 | +237 -> +131 | +113 -> +15 | +137 -> +32 | +107 -> +1 | +112 -> +6 |
| 1 2 3 4 | 11 | +271 -> +148 | +149 -> +49 | +172 -> +52 | +140 -> +29 | +147 -> +26 |

The second resonance lies far from equal temperament with every valve (open: +13 c over B flat 1;
valve 1 alone -32 c), so the low notes' pitch is the lips' more than the tube's there.

### The fingerings chosen by playing (`scripts/brass/tuba_chart.py play | pick | slide`)

The horn's method (`horn_chart.py`): every fingering of the 16 (keys 1-4, the compensating loops
going with 4) with a resonance inside a note's window (-40 to +130 c on resonances 4-12; -160 to
+160 c on 2 and 3, which these lips pull far) is played, the four nearest and the chart's own,
B0 to F4, on the linear bore at the write-up's slide (-30.5 mm): 15 tensions (0.95-1.30) x 5
breaths (0.1-1.6 x `tuba_lab.breath_mf_pa`, a unit of pressure), 2 s each; 2 475 tensions, 12 375
held notes, 64 min on 12 workers (`reports/brass/tuba2/t6/chart_played.json`). A note's place at a
breath is where the dynamics' path would play it (`horn_dynamics.zero_of` and `guarded`, the
0.025 margin from the slot's edges); a fingering scores the breaths with a place within 20 c,
then the nearest, then the fewest keys; the chart's own kept within 5 c of the best.

**A fault found and fixed on the way:** on 34, 134, 234 and 1234 the pedal lies under the scan's
15 Hz, so their first peak found is the second resonance and every one of their resonances was
numbered one low (`tuba_chart.numbered` reads the number off the spacing of the next six). That
is why B0 to C sharp 1 had no fingering; the comp cut was not touched (it picks resonances by
nearness). Relabelled, 180 tensions more were played (5 min).

**The chart** (`config/brass/tuba_chart.json`, 43 notes B0-F4): from B0 to A1 a tubist's
fingerings on a compensating B flat tuba, each played well under its second resonance (B0 1234
+146 c, C1 134 +132, C sharp 1 234 +124, D1 34 +103, E flat 1 14 +94, E1 24 +74, F1 4 +47: the
second resonance is a semitone sharp of the note on the long fingerings and the lips pull it
down); B1 to B flat 2 the tuba's chart unchanged. Three notes move: **B2 1 2 -> 2 4** (the 6th
resonance, +2 c, for the 5th's -30) and **C3 1 -> 4** (the 6th, +13, for the 5th's -25): two of the
write-up's six notes that played off pitch, on a fifth resonance 25-30 c flat; and **G3 1 2 ->
1 3 4 on its 12th resonance** (1 2 on the 8th plays 7-12 c flat at the margin; an alternate a
tubist would not reach for first: open, and to be heard). The chart's every note has a place at
4-5 of the 5 breaths up to B3 (the softest breath, 0.1 x, does not speak from F sharp 3 up), C4-D sharp 4
at 3, E4 at 2, F4 at 1: the top needs more breath than the grid's lowest, which the dynamics'
grid (from 0.07 to 2.26 x) covers. Pitch at the places: 0 c on nearly every breath to F3; C sharp 3,
D sharp 3, F sharp 3, G sharp 3 and D sharp 4 3-15 c flat at the margin (D sharp 3 -22 at the softest).

**The main slide stays** (`slide`): the mean place at the players' mf level over the notes a
tubist tunes on (resonances 2, 3, 4, 6, 8; 33 notes) is -0.4 c, a pull of -0.7 mm; the
write-up's -30.5 mm is kept and nothing is re-run.

### The dynamics: the lips follow the breath (`scripts/brass/tuba_dynamics.py grid | path`, reports/brass/tuba2/t5/)

The horn's method on the chart above (`horn_dynamics`' zero, margin 0.025, refine, secant
passes; nothing of the horn's edited). The grid on the linear bore: 43 notes x 11 breaths (0.07 to
2.26 x the breath unit) x 15 tensions, 3 870 cells (20 min, `grid.json`). The path on the
steepened bore: 2 041 cells in six passes, 3 h 10 min on 12 workers (a steepened cell 40-60 s).
The level is sound power (the "power" point + `fable_tuba_lip.POWER_DB`); the players' targets
are `fable_tuba_lip.lw_db` (pp 13 dB under mf, ff 13 over: Fable's write-up from Iowa / TinySOL
and Weinzierl 2018).

**37 of 43 notes reach the players' pp, mf and ff in tune**; as played pp a mean 90.2 dB (softest
77.6), mf 100.5, ff 112.8 (loudest 121.5). Weinzierl 2018's tubas: loudest 122, softest 71 (their
table has no means for the tuba). The worst pitch on a note's used run: D2 22 c, D sharp 3 24,
D sharp 2 18, G sharp 3 17, C sharp 4 16, F sharp 3 15, G1 15 (the rest under 12). Short:
- **B0, C1, C sharp 1 stop 6 dB under ff** (99-100 dB against 105-106): their steady run ends at
  1.13 x the breath unit; more breath breaks the note. D1 and D sharp 1 reach to 1.6 x, 1 dB short.
- **D sharp 4, E4, F4 cannot play soft**: their softest steady breath is 0.56 / 0.8 / 1.13 x, so
  pp 105.4 / 110.7 / 116.1 dB against the players' 100-101 (E4 and F4 also miss mf by 2.6 and
  7.6 dB). On the 12th resonance the slot is narrow and soft breaths do not speak there; the tuba's
  top, which the player rarely asks soft.

**The check** (`tuba_dynamics.py write check`, `config/brass/tuba_play.json`,
`reports/brass/tuba2/t5/check.json`; every note held 2.5 s on the steepened bore at velocities 0,
0.25, 0.5, 0.75, 1; 215 notes, 25 min): **43 of 43 speak and hold steady at every dynamic, none
off; pitch 3.2 / 2.7 / 2.3 / 2.3 / 2.7 c rms from pp to ff** (mean -0.4 to -1.0 c), the level
within 0.04-0.17 dB rms of its target; over 10 c only D sharp 3 and C sharp 4 at pp (-11 c each).

## T7. The player: the slurs, and stop point 2 (2026-12-17)

`tutti/brass/tuba_player.py` (the horn's player on the tuba's tables, T5's `Follow`),
`scripts/brass/tuba_phrases.py slurs` (the screen: 26 pairs a b a slurred at 0.6 s a note, a
fourth to an octave and the open horn's lip slurs, and 8 lines slurred and tongued at 0.5 s, at
p, mf, f, the even player `PLAIN`; a note lands within 40 c, `tuba_phrases.landing`),
`scripts/brass/tuba_slurs.py practise | table` (the horn's practised lip slurs on the open tuba's
16 pairs of partials 2-12: `config/brass/tuba_slurs.json`), `scripts/brass/tuba_hold.py` (below).

**A fault found and fixed:** `tuba_player.compensated` read `brass.Controls.valves` as valves x
samples; it is samples x valves. Every sample of a line past the fourth was overwritten with its
minimum against the line's start, so only valves already down on the first note could be
pressed (a valve line hung on its first fingering). Held notes have a constant track: T5's
check is untouched. The test now holds the right layout.

**The screen** (126 takes, 12 min on 12 workers; `reports/brass/tuba2/t7/slurs.json`):

| | the rules alone | with the practised table |
|---|---|---|
| pairs a b a, slurred | 128 of 156 | 145 of 156 |
| lines, slurred | 131 of 150 | 142 of 150 |
| lines, tongued (a soft tongue: `glides` plays it as a slur) | 141 of 150 | 141 of 150 |

Every slur down lands. The practised table (3 648 two-note slurs on the linear bore, 15 min)
lands the lip slurs up whose two own tensions are far apart: B flat 2 to D3 (the lips +513 c),
F3 to B flat 3 (+528 c) arrive within 0.1 s. **What does not land, at any arrival up to +480 c
past the note's own tension, any ease of the breath to 0.8, and any slur length 40-120 ms
(`tuba_slurs.py`; a 54-take grid on the steepened bore): D3 to F3 and B flat 3 to C4 at p and
mf** (and the same slurs inside lines, slurred or tongued; G3 to C4, D2 to A2, D sharp 2 to
B flat 2 by the valves; D sharp 3 to F3 tongued). Only a breath dipped 90 % with a slur of 80-120 ms
and an arrival 160-320 c past lands them, 0.26-0.35 s late: a gap, not a slur.

**Why: a sounding partial holds far past the next note's tension** (`tuba_hold.py`,
`reports/brass/tuba2/t7/hold.json`: a note held at mf, the lips glided up 900 c over 1.5 s,
the pitch by `tuba_lab.pitch_hz` in 50 ms windows; the pitch moves about 5 c for every 100 c
of the lips while it holds). The lips over their own tension at which the partial lets go:

| note | the lip as played (Fable's) | without the mass floor | T3's lip | the next note's own tension |
|---|---|---|---|---|
| D3 (5th) | +585 c | +405 | +345 | F3 +187 |
| B flat 3 (8th) | +675 | +225 | +285 | C4 +259 |
| B flat 2 (4th) | +855 | +525 | +495 | D3 +513 |
| F3 (6th) | +675 | +405 | +435 | B flat 3 +528 |

When it lets go it jumps past the next partial (D3 to the 7th). Coming down, the upper partial
holds to about +200 c. Narrowing the lips' opening to 0.4 x or doubling the breath with the rise
moves the hold by under 100 c either way. **This is the playbook's stop point 2**: the model's
tuba cannot lip-slur between neighbouring partials at p and mf, which a tubist does, and the
second measure (the hold) agrees with the first (the landings). Every lip tried holds D3 past F3;
Fable's mass floor (3 kg/m^2, T5) widens the hold by about 1.5 x. A question about the lip
model, not about the player's values: written up for a stronger model in
docs/fable/HANDOFF_TUBA_SLURS.md. Nothing of the player is adopted past the screen; the
listening set (`tuba_phrases.py listen`) is not rendered.

## The answer to stop point 2 (2026-12-17)

[docs/fable/TUBA_SLURS_FABLE.md](../fable/TUBA_SLURS_FABLE.md), by Claude Fable 5.2. Nothing of
it is adopted: the candidate is a wrapper (`scripts/brass/fable_tuba_release.py`), and its
listening set (`reports/brass/tuba2/fable_slurs/listen/`, `_today` against `_release`) awaits
the ear.

- **The lip is not the fault.** It has the two broad resonances measured on players and feeds
  every partial between them about evenly; a sounding partial holds until its own loop gain is
  under 1 (D3: the lips +550 c). The open tube's 5th resonance rings 106 ms, and at F3's own
  tension the lips feed the 5th partial as strongly as the 6th, so what still rings wins.
- **The player was missing a release.** Horn players' upward slurs are a collapse of the lips'
  opening and a restart with a dip, 80-100 ms between the steady notes (Logie et al. 2009,
  2010). The candidate: on a slur up the lips go 1100 c over the old note for 35-50 ms, then
  relax to the new note's own tension, a push of the breath when soft; on slurs by the valves
  too, and behind the tongue on tongued notes up inside a line to mf. Every size is design:
  optimized.
- **The screen above, steepened bore: 145 / 142 / 141 -> 156 of 156, 150 of 150, 149 of 150.**
  The seven lip slurs up between open partials at pp, p, mf, f: 18 -> 28 of 28, a median
  0.16 s. Slurs down are unchanged. The cost: the sound dips a median 14.5 dB (10-35) in the
  slur.
- A correction to "The screen" above: its tongued lines are tongued with the tongue stopping
  the air (`tongue_depth` 1, `legato_ease` None: `glides` gives no glide), not a soft tongue.
  They failed for the same reason: the tube still rings on the old note when the tongue opens.
- If the ear takes it: the write-up's section 9 (the release into `tuba_player.controls` as
  habits, seeds and `Habits()`, a recorded tubist's slur for the sizes, short notes).

### The release adopted (2026-12-17)

The user on `reports/brass/tuba2/fable_slurs/listen/` (heard: kept): "I did notice that some of
the slurs had a little flutter to them, but I think this is ok if these were edge cases. You
might expect this in a real instrument as well." **The release is the player's** (the
write-up's section 9, step 1): `tuba_player.Release`, `RELEASE` (the candidate's sizes, every
one design: optimized, with its source), `Habits.release` (on in `Habits()` and `PLAIN`),
`released` and the gesture inside `tuba_player.controls`; the player before it is
`_followed`, and **`UNRELEASED` is the player before the release** (T7's screens and practised
table: `tuba_slurs.py practise` plays it, `tuba_phrases.py slurs --player unreleased` writes
`t7/slurs.json`'s takes). `fable_tuba_release.py` plays the player with `release=None` and adds
its own, so its stored results reproduce. tests/brass/test_tuba_player.py: the adopted player
is the candidate's wrapper to the sample (four lines, the even player and `Habits()`), a line
with no note up is `UNRELEASED`'s, and the notes the release names.

**The flutter, measured** (on the heard set, the radiated signal; the pitch tracked in two-period
windows through each slur up): in the first 0.2-0.5 s after some slurs up land, the pitch moves
+-20-50 c at 25-35 Hz, the spacing of the tuba's partials: two neighbouring partials beating while
the old one dies. Clearest on D3 slurred up from B flat 2 (the call, the line B flat 2 D3 F3, the
scale's D3), lighter on F3. Today's player did the same and more (the spread of D3's pitch over
the note's last part 28-82 c against the release's 16-28), so it is the lips' even feeding of
neighbouring partials (TUBA_SLURS_FABLE.md section 3), not the release; it dies inside the note.
Kept, by the user's word.

**The adopted player screened** (`tuba_phrases.py slurs --player even --dyns pp,ff` and
`--player player --seeds 1,2,3`; kept as `t7/slurs_even_s1_pp-ff_fable.json`,
`slurs_player_s1-2-3_p-mf-f_fable.json`,
the log `t7_release_screen.log`; 84 and 378 takes, 1 h 22 min on 12 workers): **every slur
lands**, the even player at pp and ff (pairs 104 of 104, lines 100 of 100) and the player with
its random part over three seeds at p, mf, f (pairs 468 of 468, lines 450 of 450). Tongued lines
98 of 100 and 440 of 450. The misses: **C4 tongued after B flat 3** (one open tube, the 8th
partial to the 9th, 2 semitones apart; it stays on the 8th, -113 to -165 c) at pp with the even
player and on seeds 1 and 3 at p, mf and f with the random part (seed 2 lands at all three), D4
after it twice; the old player missed the same C4 at p and mf (`t7/slurs.json`), so it is older
than the release. Three single misses, each on seed 3: F2 tongued down from G2 at p (-477 c), F3
tongued up from D#3 at f (-252 c) and F3 up from D3 in the arpeggio at p (-263 c), the last two on
the partial below.

**The tongued C4, split** (the line F3-B flat 3-C4-D4 tongued, the player with one part of its
random part off at a time, seeds 1 and 3 at p, mf, f; `t7_c4_split.log`, a scratch script): with
the lips' random part off 4 of 6 land, without the breath's wander 1 of 6, without the drift 3 of
6, without the swell 0 of 6 (as the player: the swell does not touch it); each part rescues some
cells and loses others. **The note is on a knife edge**, about one take in two, the draw deciding
which side; the even player lands it at p, mf, f and not at pp. C4 is the open tube's 9th
resonance, the fingering T6 chose by playing (26 c off at its worst breath). Its other
fingerings (1 on the 10th, 4 and 1 3 on the 12th) lie one partial over a note near B flat 3 too.

### The tongued C4 (2026-12-17, the user: "let's do all of this now")

Where its lips sit: C4's path lies 39 c of tension over the bottom of its slot from p to f
(`Follow.floor`; 6 c at pp) with 170-200 c of room above, and its pitch follows the lips by
0.14-0.27 c a cent. A tongued note's lips arrive from under their tension, and behind the tongue
the breath is still building, where the slot's floor is narrower still: the 8th partial, still
ringing, takes it. Four trials on the tongued lines (a scratch script, `t7_c4_arrive*.log`;
steepened, the player's draws):

| trial | lost (on the lines' tongued notes) |
|---|---|
| the release as adopted (to velocity 0.6) | C4 at p, mf and f on seeds 1 and 3 (and at pp), F3 at f, the arpeggio's F3 at p |
| the release on tongued notes up at every dynamic | every f lands; C4 at p, mf as before (7 of 28 takes miss a note, 9 notes) |
| + the lips arriving 60 c over the note's tension (no more than its room less 15 c), held 50 ms, settled over 100 ms, on every tongued note up | C4 lands at p, mf; at f / ff two notes go a partial **up** (+147, +199 c), D4 after C4 at p misses |
| + only to velocity 0.6 and where the floor is under 60 c | **C4 lands on five seeds of five at p and mf**; left: D4 after C4 at p (3 of 5), C4 at pp, the arpeggio's F3 at p on seed 3 (5 of 28 takes) |

**In the player** (`tuba_player.RELEASE`: `tongue_max_vel` 1.0, `arrive_c` 60 with its gate,
`Release.arrive_*`, `arrivals`; design: optimized on these lines, no measurement of a tubist):
the release on every tongued note up (the loud ones only with room over them: the gates
below), the soft ones with a narrow floor arriving above their
tension, the horn's slur arrival (`horn_player.reach_cents`) made a tongued note's. Fable's
release as adopted by ear is `FABLE_RELEASE` (tests/brass/test_tuba_player.py: still its wrapper
to the sample, and the arrival only on soft tongued notes with a narrow floor). D4 at p is the
next knife edge: the soft end of its path (36 c of room at p), not the arrival's; over the five
seeds it went with or without it about as often as it went after the C4s that landed.

**The first screen** (`t7_arrive60_screen.log`, `t7/*_arrive60.json`; against Fable's release,
`t7/*_fable.json`): the player's tongued lines 440 -> 445 of 450, the even player's 98 -> 98 of
100, every slur still lands (104 + 100 even, 468 + 450 with the player). Left: D4 after C4 at p
(seeds 1 and 3), the arpeggio's F3 at p (seed 3), the descending G2 at p (seed 3, as before),
and one new: **the arpeggio's D3 after B flat 2 at f / ff went a partial up** (+175-210 c). The
phrase set's one real miss: the soft phrase's F3 after D3 at p stayed on D3 (-292 c).

**Two gates** (`t7_d3_arp.log`, `t7_gate.log`, six seeds a line, the scratch scripts' lines):

- *The release on loud tongued notes only where the note has room over its tension*
  (`Release.tongue_room_c` 60 over velocity 0.6). D3 has 47-48 c of room at f / ff; C4, D4 and
  F3, which land only with the release, 69-177 c. At f on the arpeggio, the line up and the
  middle line (18 takes) and the even player at f / ff: the release on every loud note missed 4
  notes (D3), kept to soft notes 6 (C4 x 4, D4, F3), **with the gate none**.
- *The arrival's floor gate* (`arrive_floor_c`): F3 at p has a floor of 68.5 c, D4 89.6. On the
  player's soft lines (the soft phrase, the arpeggio, the line up, the middle line; six seeds;
  about 230 notes): at 60 c 9 missed, at 75 c 7, **at 100 c 3** (the soft phrase lands on all
  six seeds; D4 at p misses 2 of 6, was 4). The even player (the studies' player, one seed at
  pp and p) goes the other way, 1 / 3 / 5: these notes are knife edges, and a change on one
  note moves a miss three notes later. The player is the one heard: **100 c in `RELEASE`**.

**The screen with both gates** (`t7_gates_screen.log`, `t7/slurs_*.json`): with the player
(seeds 1-3 at p, mf, f) every slur lands (468 of 468, 450 of 450) and the tongued lines **448 of
450** (Fable's release 440, the first arrival 445); left: D4 after C4 at p on seed 1 (-127 c) and
the descending G2 at p on seed 3 (as with every release). The even player (pp, ff): slurs 104 of
104 and 100 of 100, tongued 97 of 100: C4 and D4 at pp (the soft end, as before) and the
arpeggio's D3 coming down from F3 at pp (+154 c, held on F3; new, the even player only); ff
clean.

**The listening set** (`reports/brass/tuba2/t7/listen/`, 18 phrases with the player, seed 1, the
sound power at -20 LUFS and `_plate`; TinySOL's tubist on the same notes in `t7/reference/`):
no note off its partial (the soft phrase's F3 lands, was -292 c); the flags left are short
notes' attack windows (wobble over the first 150 ms) and the scale's first C2 at -34 c on its
short window. **Awaits the ear.**

## T8. The low register and the pedal (2026-12-17, `scripts/brass/tuba_low.py`, reports/brass/tuba2/t8/)

**Stop point 1 (the playbook's "the fundamental stays strong with the wide lip"), reached with
a second measure taken: the lip's dials do not reach it.** Below: the scan, the second measure,
the sweep, the pedal.

### The low register's fundamental (`tuba_low.py scan`, `t8/scan.json`)

From T5's check (`t5/check.json`: every note held at pp, mf and ff on the steepened bore, the
ten harmonics' sound power) against Iowa's and TinySOL's tubists, each recorded note used only
within 50 c (`tuba_lab.pitch_hz`). The fundamental under the strongest harmonic (dB; ours /
Iowa / TinySOL):

| | F sharp 1 | G1 | G sharp 1 | A1 | A sharp 1 | B1 | C2 | C sharp 2 | D2 | D sharp 2 | E2 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| mf | -5.0 / -24.6 / -21.6 | -9.8 / -21.7 / -19.0 | -13.5 / -24.1 / -20.4 | -22.6 / -20.2 / -18.4 | -15.9 / -13.5 / -17.7 | -9.3 / -16.1 / -15.4 | -5.8 / -17.7 / -15.0 | -5.3 / -13.8 / -13.9 | -5.8 / -15.5 / -10.0 | -8.8 / -14.1 / -6.9 | -13.2 / -10.3 / -4.3 |
| ff | -7.9 / -31.7 / -30.6 | -11.4 / -29.2 / -27.9 | -15.1 / -28.1 / -26.3 | -24.8 / -27.4 / -22.8 | -17.3 / -23.8 / -24.3 | -11.0 / -24.8 / -20.3 | -8.6 / -24.2 / -15.9 | -7.1 / -22.2 / -18.1 | -6.8 / -22.2 / -14.5 | -10.9 / -21.2 / -14.7 | -15.6 / -19.0 / -11.3 |

Against those two the fundamental read 4-20 dB too strong at mf from F sharp 1 to D2 (A1 and
A sharp 1 right) and 7-25 dB at ff. In third octaves (each tone's shape re its own ten
harmonics) the bands under 80 Hz were 5-18 dB over both; at 800-1600 Hz the two tubists differ
by about 17 dB, so nothing is read there. It follows the fingering (A1 on 2 3 is right, its
neighbours are not).

### The second measure: TU Berlin's tubist, in sound power

**The first reading overstated the gap.** TU Berlin's anechoic tuba (Weinzierl et al. 2017, 32
calibrated microphones on a sphere, the power spectrum; `reports/brass/tuba2/fable/tuberlin.json`,
Fable's) is measured as ours is. The fundamental under the strongest (dB):

| note | TU Berlin pp / ff | ours pp / ff | Iowa ff | TinySOL pp / ff |
|---|---|---|---|---|
| F sharp 1 | -16.7 / -22.7 | -3.4 / -7.9 | -31.7 | -21.0 / -30.6 |
| A sharp 1 | -13.8 / -19.3 | -12.3 / -17.3 | -23.8 | -16.1 / -24.3 |
| C2 | -8.5 / -15.5 | -2.3 / -8.6 | -24.2 | -14.7 / -15.9 |
| F2 | 0.0 / -6.2 | -6.4 / -11.8 | -20.5 | -1.8 / -11.8 |
| A sharp 2 | 0.0 / -2.1 | -0.4 / -5.7 | -13.7 | 0.0 / -6.1 |
| D3 | 0.0 / -2.0 | 0.0 / -1.5 | -13.3 | 0.0 / -5.0 |

**Iowa's recordings carry 9-14 dB less fundamental than the sound power at every note at ff**
(its chamber or its microphone's low end), so Iowa is not a reference for the fundamental's
level; TinySOL lies between. Against the sound power the fault is the bottom: **F sharp 1 13-15 dB
too strong, C2 6-7 dB; A sharp 1 right; F2 6 dB weak**, D3 right.

### The lip's dials (`tuba_low.py pilot | mass`, `t8/pilot.json`, `t8/mass.json`)

Each note held 2 s on the linear bore at today's mf breath, the lips' tension over 0.88-1.12 x
today's, the radiated sound power (the player's own: the first pilot read the 1D bell's and is
written over). The lip's mass is the new per-note factor `tuba_horn.mass_track(lip_hz, mass_x)`
(on the law and the floor together; 1 is today's to the bit). The fundamental under the
strongest (dB) at the tension nearest today's that holds (within 15 c, steady), with how many of
the 13 tensions hold:

| note | mass x 1 | x 0.7 | x 0.5 | x 0.35 | x 0.25 |
|---|---|---|---|---|---|
| B0 | 18.5 (1) | 20.8 (2) | - | - | - |
| C1 | 16.2 (3) | 16.8 (2) | - | - | - |
| D1 | 8.9 (3) | 11.2 (3) | 12.6 (3) | - | - |
| F1 | 4.9 (3) | 5.9 (3) | 7.3 (3) | 8.4 (2) | - |
| F sharp 1 | 4.4 (5) | 6.3 (4) | 7.9 (3) | 9.7 (3) | - |
| G1 | 9.8 (5) | 10.7 (4) | 11.4 (3) | 12.2 (2) | 12.7 (2) |
| A sharp 1 | 15.8 (3) | 16.8 (3) | 17.7 (2) | 19.4 (2) | 20.5 (1) |
| C2 | 5.8 (3) | 7.3 (3) | 9.1 (3) | 10.2 (2) | 11.7 (2) |
| D2 | 5.9 (5) | 6.5 (4) | 6.9 (3) | 7.9 (2) | 9.6 (2) |
| E2 | 12.8 (5) | 15.4 (4) | 17.0 (3) | 18.4 (2) | 19.6 (1) |

(all 18 notes B0-E2 in `mass.json`). **A lighter lip moves the fundamental 3-6 dB at a quarter of
the mass, and the note holds over fewer tensions**; the bottom (B0-F1) stops holding under x 0.7
to x 0.35. The largest opening (x 1.5, x 2) and q (x 0.75, x 1.5) move it by 0-4 dB, mostly the wrong way
(`pilot.json`). The lip is as wide as the cup already (33 mm; the horn's answer was a wider lip,
1.75 x its own). F sharp 1 needs 13-15 dB and gets 5; C2 needs 6-7 and gets 4-6 at x 0.35-0.25,
on 2 tensions of 13. So the horn's route (the embouchure by the note) does not carry over: a
question about the lip model (how much flow a tubist's lips pass, how long they stay shut on
these notes), not about its values. Nothing adopted; the per-note mass is in the code as an
option (`tuba_horn.mass_track`, `held(mass_x=)`, `simulate(mass_x=)`; the config row's
`"mass_x"`, `tuba_player.Follow.mass_x`, `mass_x_track`; the fit `scripts/brass/tuba_dynamics.py`
reads `config/brass/tuba_mass.json`, absent: every note 1, every take as before). The fit's
files merge a refit of some notes into the stored ones now (`grid`, `path`, `check --notes`), a
note whose mass moved has its steepened cells set aside (`t5/cells_mass.json`); T5's files as
they stood are kept as `t5/*_t5.json` and `config/brass/tuba_play_t5.json`.

### The pedal B flat 0 (`tuba_low.py pedal`, `t8/pedal_linear.json`)

Open (no valve), the linear bore, the lips' tension 0.8-1.6 x the note, the breath 0.3-2 x the
mf law's 570 Pa: **it plays on today's lip**, steady at every breath, YIN and the comb agreeing,
-40 to -53 c at x 1.0 and +18 to +22 c at x 1.1 (so in tune near x 1.05), 72-98 dB sound power
from 0.3 to 2 x the breath; the fundamental (29 Hz) 25-46 dB under the strongest, the strongest
the 4th-6th harmonic. No reference: no tubist recorded it (TinySOL from F sharp 1, Iowa from
C sharp 1, TU Berlin from F sharp 1). Into the player it needs its row in the grid and the path
on the steepened bore, and the chart's B flat 0; not done.
