# K. 622 without the tongue, with a player's wander (2026-12-14)

The user: "what drift and variation is added right now (if any). It would be cool to hear a few takes where
the breath, lip pressure, timing, wandered by human realistic values ... Right now in the gentle passages, if
there's a long sustained note, it's dead constant."

`scripts/woodwind/clarinet_human.py` (`players`, `breath`, `ours`, `listen`); the player is
`clarinet_k622_gentle.py`'s with a `Wander`. The instrument is today's clarinet, untouched. The measures are in
`reports/woodwind/clarinet/human/` (`players.json`, `breath.json`, `ours.json`, `listen.log`).

**2026-12-14, later: the takes here are re-rendered with the player's practised crossing (C-018), the
no-tongue player's default since the user made it the rule. The wander is unchanged; every note is in tune
(328 of 328 over the eight takes), holes at 6 of 288 joins. This second set is still unheard.**

## The user's ear (2026-12-14)

On the first set (the players' sizes and twice them): "the human level is good, double human level is too
chaotic. The timing is a little too off though, for example k622_I_b57-64_human1_seed1.wav it feels like the
timing is too off beat, so I think we should tighten this up a bit while keeping the other drift values." And
on the lip: "It doesn't sound like we need the lip input."

So: the level's wander stays at the players' size; the double-size takes are deleted; the timing is halved
(below); no lip input is built. The files here are the second set, with the tighter timing, unheard.

## The files

Each is the dry radiated sound at -20 LUFS with a `_plate` version.

| File | What |
|---|---|
| `k622_I_b57-64_human0_seed1.wav` | the first theme with no wander, for comparison |
| `k622_I_b57-64_human1_seed1.wav`, `..._seed2.wav` | the theme with the wander, the timing halved; two draws |
| `k622_I_b57-64_human1_tighter_seed1.wav` | the same draw with the timing at a quarter of the measure |
| `k622_II_b1-8_human0_seed1.wav` | the Adagio's opening with no wander |
| `k622_II_b1-8_human1_seed1.wav`, `..._seed2.wav` | the Adagio with the wander; two draws |
| `k622_I_b134-140_human1_seed1.wav` | the quick passage with the wander |

## What varied before (degree 0)

- The fingers: each control's own lateness (up to 10 ms, drawn once a take), 3 ms of jitter a move, 15 % on a
  move's speed (`air.FINGER_*`).
- The breath's turbulence: 0.3 % of the mouth pressure, below 2 kHz (`air.BREATH_NOISE`).
- Nothing else. A held note measured 0.00-0.01 dB and 0.01 cents of movement in every band.

## What real clarinettists do (`players`)

Held notes, the medians, as rms in each band after the straight trend is taken off:

| | notes | trend dB | 0.5-3.5 Hz dB | 3.5-8 Hz dB | 8-25 Hz dB | trend c | 0.5-3.5 Hz c | 3.5-8 Hz c | 8-25 Hz c |
|---|---|---|---|---|---|---|---|---|---|
| Philharmonia, 1.5 s notes, four dynamics | 191 | 0.40 | 0.33 | 0.04 | 0.04 | 0.74 | 0.66 | 0.19 | 0.31 |
| Iowa, anechoic (0.75 s stretches) | 100 | 0.12 | - | 0.05 | 0.04 | 0.44 | - | 0.17 | 0.23 |
| URMP, notes of 1 s or more in pieces | 176 | 0.92 | 0.44 | 0.05 | 0.03 | 1.44 | 0.73 | 0.29 | 0.31 |

- None of the 467 notes has a vibrato.
- Timing, on URMP's runs of even notes (six parts): a spacing varies 6-11 % around its neighbours', which is
  5-9 % of the spacing for one onset (the median 7.4 %). It holds the annotation's own error: an upper bound.
- The level from one repeated note to the next (the Philharmonia phrase files, step 0): 0.96 dB, the median
  of 39 files.

## The wander at degree 1

- **The dynamic inside notes:** noise in four bands (under 0.5 Hz, 0.5-3.5, 3.5-8, 8-25 Hz) on the take's
  dynamic, sized so that held notes measure as the Philharmonia clarinettist's: on single notes 0.34-0.36 dB
  in the slow band (his 0.33), 0.05 and 0.03-0.04 dB above it (0.04, 0.04), 0.24-0.25 dB of trend (his 0.40;
  stopped there, see the script).
- **Each note's own level:** 0.96 dB (sd), not on a phrase's first note.
- **Each onset:** 3.7 % of the spacing before it (sd), 15 ms at most: half the measure. The first set had the
  measured 7.4 % with 30 ms at most (the trumpet's cap): the theme's slow notes moved up to 60 ms, a 32nd at
  its tempo, heard as "too off beat". `..._tighter` is a quarter: 1.85 %, 8 ms at most.
- **A phrase's start:** when the breath begins by 10 ms (sd; 30 in the first set), its rise time by 15 %; a
  repeated note's dip by 20 %. These three are design.
- The wander sets in on a phrase's first note from 0.3 s after its beat, over 0.4 s: a breath start sits at
  the note's threshold, where a decibel of the dynamic is 70 ms of its timing (the first try: starts 100-300
  ms late, one note silent; from the beat on, the theme's first G5 still read 111 ms late against 31 without).
- **Not the lip.** Today's clarinet has one embouchure for a whole take (the engine takes the breath, the
  tongue and the holes over time, nothing of the reed), so the pitch moves only as far as the breath moves
  it: 0.2-0.4 cents against the players' 0.7. A lip that moves needs an engine input; the deep reed has one.

## The screen (`screen.json`)

| Take | In tune | Audit faults | Holes at joins | Starts, ms after the beat | Onsets moved: sd / most, ms |
|---|---|---|---|---|---|
| I 57-64, no wander | 37 of 37 | 0 | 1 of 31 | 31, -60, 5, -10, -6 | 0 / 0 |
| I 57-64, seed 1 | 37 of 37 | 0 | 1 of 31 | 17, -58, 0, -7, 42 | 9.8 / 30 |
| I 57-64, seed 2 | 37 of 37 | 0 | 1 of 31 | 37, -60, 13, -4, 38 | 11.3 / 30 |
| I 57-64, tighter | 37 of 37 | 0 | 1 of 31 | 19, -59, 0, -6, 41 | 5.1 / 16 |
| II 1-8, no wander | 25 of 25 | 0 | 2 of 20 | -52, -3, -22 | 0 / 0 |
| II 1-8, seed 1 | 25 of 25 | 0 | 2 of 20 | -59, 40, -30 | 15.6 / 30 |
| II 1-8, seed 2 | 25 of 25 | 0 | 2 of 20 | -7, -27, 41 | 14.3 / 30 |
| I 134-140, seed 1 | 105 of 105 | 0 | 5 of 104 | -2 | 4.9 / 10 |

- The Adagio's held notes (nine a take): the slow band 0.41 dB with no wander (the written swells), 0.66-0.71
  with it (URMP's notes in pieces 0.44); the trend 0.26 against 0.53-0.81 dB (URMP 0.92).
- The phrase starts' own scatter (the practised leads: up to 60 ms either way, the same with and without the
  wander) is now larger than the notes' timing draws. The theme's second phrase (bar 59's F5) starts 60 ms
  early on every take.
- The holes at the joins are the instrument's (see `../gentle/README.md`); the wander does not change them.

## The breath's noise (`breath`)

The noise between the harmonics of held notes, dB re the note, the medians over 32 notes:

| | 0.5-2 kHz | 2-4 kHz | 4-8 kHz | 8-16 kHz | the four together |
|---|---|---|---|---|---|
| Iowa pp | -44.7 | -40.5 | -46.1 | -43.8 | -37.2 |
| ours pp | -39.2 | -36.6 | -40.6 | -46.6 | -33.5 |
| ours p | -41.6 | -40.5 | -44.5 | -50.2 | -36.9 |
| Iowa mf | -45.8 | -44.7 | -48.9 | -46.2 | -40.1 |
| ours mf | -45.4 | -42.8 | -47.4 | -53.4 | -39.8 |
| Iowa ff | -44.8 | -45.1 | -45.5 | -41.5 | -37.9 |
| ours ff | -47.2 | -42.6 | -47.4 | -53.1 | -40.1 |

- Iowa's figure holds the recording's own noise, so the player's breath is at or under it.
- Ours is the Iowa recording's at mf, 4-5 dB over it at pp below 8 kHz, and 3-12 dB under it above 8 kHz.
- Our notes at 1 m: pp 68-75 dB SPL, p 71-77, mf 76-83, ff 82-88 (G3, C5, G5). The noise at p is then about
  35-40 dB SPL at 1 m.
