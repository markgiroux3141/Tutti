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
| T1, the tube (the mouthpiece) | not started |
| T2, the bell by boundary elements | not started |
| T3, the lips and the notes at mf | not started |
| T4, the listening point, the first listening set | not started |
| T5, the dynamics | not started |
| T6, the fingerings by playing, the compensating valves | not started |
| T7, the player | not started |
| T8, the low register and the pedal | not started |

**Open, in the order they matter for the ear:** (none heard yet)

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
