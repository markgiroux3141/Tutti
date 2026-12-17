# The harp: a player's drift, the harp in Rust, the harp in the room

2026-12-16, the user's ask: "add some drift to the dynamics, etc. that a real human player would
add, and then port this instrument to the Rust app and render it in the room". Branch `harp`
off main (9a894ff). The harp itself is `HARP_PLAN.md`; its player's state and decisions
`HARP_PLAYER_PLAN.md`.

## Where the harp starts

- The instrument: 47 strings as modes (`strings.py`), the coupled modes against the body's 272
  modes (`coupled.py`: 7 088 items, clusters of at most 4), the fingertip as a contact simulation
  at 96 kHz (`finger.py`), the loud window (`loud.py`: drag and tension modulation, per sample),
  the axial force (FFT), the sound by the body's modes and the box's BEM radiation (`body.py`,
  `radiation.py`: 2 401 frequencies x 719 sources). All Python.
- The player is a script (`scripts/strings/harp_mozart_k299.py`): pitches to strings by one
  pedal setting, every note mf on the beat grid, the placing / quick pull / soft flick / handover
  rules.
- The cost: K. 299's entry (145 notes, 14 s) renders in 23-29 min. Measured: the loud window is
  26 s of Python for 1.9 s of one string; a finger's window 1.3 s; the coupled modes 1.2 s.

## The steps

| step | what | state |
|---|---|---|
| HR0 | the player out of the script into `tutti/strings/harp/player.py`, the K. 299 plan unchanged | done |
| HR1 | a player's drift (`player.Habits.drift`), sized from harpists; K. 299 at degrees 0 / 0.5 / 1 | done; degree 1 by ear |
| HR2 | the engine in Rust (`crates/tutti-harp`): strings, coupled modes, finger, placing, loud window, axial force, the sound; from frozen data; against the Python engine | done |
| HR3 | the player in Rust (the plan, the drift, `tutti-numpy`'s draws), against the Python player | done |
| HR4 | the harp in the session and the app: a harp part lowered to the player, its take, its cache key | done |
| HR5 | the harp in the room: its directions (the BEM's field on a sphere to nine channels), its level (Weinzierl 2018's harp), a seat; K. 299 in the room | done; awaits the ear |

## HR1: the drift's sources

`scripts/strings/harp_drift_sources.py` -> `reports/strings/harp/drift/sources.json`.

- Chadefaux et al. 2012 (JASA 131, 844), ten harpists, string 30, chords and arpeggios, two
  fingers: each harpist's own pluck-to-pluck spread from the printed 95 % intervals
  (sd = CI sqrt(n) / t(n-1)), the median over harpists and contexts:
  - the sticking phase (Table II): 6.9 % (quartiles 4.8-9.3 %);
  - the finger's turn (Table IV, the string's largest angular deviation): 15.6 % (12.4-22.2 %);
  - the release's polarization (Table VI): 4.0 deg (2.2-7.1).
- Chadefaux's thesis (2012), Fig. 4.7, three harpists in Debussy's Danse profane (repeated
  octaves, left hand):
  - each chord's duration off the mean: sd 2.4-3.4 % (mean 3.1 %), so each onset 2.2 % of the
    spacing (two independent displacements make a duration's);
  - the same chord's onset level, seven times: sd 1.5-2.3 dB (mean 1.9 dB), phrasing included.
- The plucking position: under 1 % of the length between fingers (Chadefaux 2012 Sec. IV.A.4);
  no pluck-to-pluck figure, so half of that (provisional).
- The level to the gesture: the release's energy against the grip (a probe, five strings) is
  about 20 log10 of the grip's ratio (4.5 -> 10 N: +7.2 to +8.2 dB). String 15 jumps 6 dB
  between 4.5 and 5 N (the release goes another way round the fingertip's end): a fault of the
  string's finger, open.
- Degree 1 is the measured amount. The trumpet's ear (2026-12-13): half the measured drift
  sounded right on a solo line, the full amount too much; the ladder includes half.

## Status (2026-12-16)

HR0-HR5 built on the branch `harp`. **The drift is degree 1** (the user, 2026-12-16, on K. 299
in the room at 0.5 and 1: "drift 1 sounds better"; `player.Habits.drift`, `player.json`). The
"midi" quality the user heard on the ladder is left to the fingers (`HARP_PLAYER_PLAN.md` P1).
Open: the pp level and C1 (HR5 below), the user's call.

Then (2026-12-16/17): pedal changes in the engine, the player and the session
(`HARP_PLAYER_PLAN.md` P3), and Massenet's Méditation, bars 1-21, with the solo violin and the
strings in the room (`scripts/rooms/meditation.py`, reports/rooms/meditation/; the user: "this
all sounds good to me"). There the harp's take cost 33 x real time (94 s in 3091 s, two parts
at a time), not looked into. **The agreement tests need `OPENBLAS_NUM_THREADS=2`**
(tests/strings/test_harp_rust.py): the frozen body's Ritz modes were solved on two BLAS
threads, and its statistical modes above 2.5 kHz follow them; on one thread or all of them the
Python reference's body differs and four cases fail at 1e-5.

### HR2-HR3: the harp in Rust

- `crates/tutti-harp`: `strings` (the strings' modes, the tuning, the pedals), `coupled` (the
  coupled modes on the body: an eigen-solve per strong cluster, the weak tails by Löwdin),
  `finger` (the fingertip's contact at 96 kHz, the placing's level matrices), `expm`, `loud` (the
  loud window), `axial` (the axial force by FFT, with history), `perform` (the take, event by
  event, threaded), `sound` (the body's modes through the frozen BEM transfer), `player` (the
  plan and the drift), `take` (notes to a plan, a take and its sound, with the room's nine
  channels). The bindings: `tutti_engines.harp_*` (`crates/tutti-py/src/harp.rs`).
- The frozen data: `python -m tutti.strings.harp.spec --freeze --directions --player`: the body
  (272 modes, the ports' shapes) and the listening microphone's transfer (249 frequencies on a
  10 Hz grid, 10 MB) and the leans in `config/strings/harp/frozen/` (11 MB, kept in git by the user's call), the player in
  `config/strings/harp/player.json`.
- The agreement (`tests/strings/test_harp_rust.py`, 8 tests at 1e-9): the coupled modes (each
  cluster's, sorted by frequency: faer and LAPACK order a cluster's members differently), the
  finger's window (four gestures), a 2 s take of four fingers with the loud window (its forces and
  its sound), the player's plan (eight notes, the drift at 0.7). **A whole piece agrees
  statistically, not to round-off:** a threshold decision amplifies round-off (the contact's
  landing ~1e6 x, the loud window's 10 ms end test), and Python moves 2e-9 to 2e-8 under a 1e-14
  perturbation of its own input. K. 299's entry: each note's level 0.05 dB rms from Python's.
- **The placing's matrix exponential needed balancing:** Higham 2005's scaling and squaring on
  the (q, v) system overscales it (its norm ~1.6e5 from omega^2 / fs) and lost the placing's
  accuracy in Rust (-17 dB rms from 2.03 s on K. 299). Solved on (omega q, v) and transformed
  back (E = D^-1 E' D, D = diag(omega, 1)).
- The cost: the plan ~60 s for K. 299 (the settle time's dense steps at 96 kHz; untouched), the
  take ~10 x real time in the session (the sketch: 26.9 s of sound in 271 s) against Python's
  1 462 s for K. 299's entry.

### HR4: the harp in the session

- The harp is a `strings` instrument (`config/strings/harp/manifest.json`) whose `player.json`
  names its player `harp` (`library::Kind::Harp`); its style is `strings.harp`
  (`config/styles/strings/harp.json`: the levels in dB re mf on the finger's grip, p -3.52, f
  +6.94 from `finger.DYNAMICS`, pp and ff design, fff the largest grip). A style without a bowing
  planner reads no bow stroke (`tutti-score fill`).
- The lowering (`crates/tutti-session/src/lower_harp.rs`): the level at each onset as the nearest
  player's dynamic and the rest as its `level_db`; accents + 3 dB, sfz + 6 (design); chords
  together, rolled from the lowest up (`\arpeggio`, a step of `roll_s` or 45 ms, provisional);
  grace notes on the beat; the hand by middle C (design); **the pedals: one setting for the
  part**, the one that gives the most of its notes and of those the fewest pedals off natural; a
  note no string gives is named as not played (pedal changes are `HARP_PLAYER_PLAN.md` P3).
- The take (`harp.rs`): the plan's own lead is cut so the take starts `LEAD_S` before its first
  note as every take does; a ring-out plays on to the session's bound. Its cache key is its own
  (`TUTTI_HARP_HASH`), the frozen hash over the player, the harp and every frozen file. The knob
  `drift_degree` sets the drift (None: the player's, 1).
- `tutti render data/scores/sketches/harp_phrase.ly` plays it; the app lists the harp with the
  timing as its only planner; a rehearsal refuses it (no bow starts).

### HR5: the harp in the room

- **Its directions** (`spec.leans`, design): each body mode's sound on 64 directions 2.1 m from
  the box's middle (the BEM box's Green's functions), its magnitude fitted by the nine SN3D
  functions and scaled so that toward the listening microphone the nine give its sound. A
  magnitude fit, not a coherent one: the box is 1.7 m tall, so a second-order fit of the field
  itself loses the power the far lobes carry. Four modes (0, 1, 2, 4) radiate nothing (no volume
  velocity): their leans are zero. The channels are the player's frame (x forward, y left, z up:
  `directivity_kinds.HarpKind`, the hold the identity) at 1 m. The sketch's take toward the
  listening direction is its mono sound (correlation 1 - 1e-11).
- **Its level** (`scripts/rooms/harp_levels.py`): Weinzierl's harp row has only the loudest ff
  note (91 dB) and the softest pp (54): single notes C1-G7 at ff and pp, each one's power over its
  first second (design), the gain on the loudest ff note: **+3.9 dB** (C5 at 87.1 dB). Then
  ff runs 82-91 dB from G1 to G7 (C7 76), and **C1 59.7 dB, 24 dB under G1**: its string is
  plucked as hard (the end force -7.6 dB against G1's -8.1; Rust and Python agree to 1e-12 on
  both), so it is the box radiating little at 32.7 Hz and its first partials (the instrument's,
  open). **The softest pp is 32 dB (C1), 39-65 elsewhere, against the players' 54**: our pp is
  far softer than a harpist's softest (the style's pp, -9.5 dB of grip, is design; p is the
  finger's measured 3 N). Not corrected: the user's call, as the strings' range was.
- **K. 299 in the room** (`scripts/rooms/k299_entry.py`, the score
  `data/scores/mozart/k299/entry.ly` from `scripts/scores/mozart_k299_entry.py`): the harp alone
  at the quartet's middle facing the mid pair, the detailed room; drift 0.5 and 1 ->
  reports/rooms/k299_entry/ (`k299_entry_drift<D>_mid_detailed.wav`, `_dry.wav`; -20 LUFS, the
  takes ring out 13.6 / 14.1 s after the last note). A take of K. 299 (12.5 s of music, 26-27 s
  with the ring) costs 340-390 s; the level's 29 s of single notes at ff 1 384 s (the low strings
  ringing). Heard: drift 1 chosen.
