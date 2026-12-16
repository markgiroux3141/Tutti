# The lip as a live control (2026-12-16; docs/woodwind/CLARINET_LIP_HANDOFF.md)

Step 2 of the range (docs/woodwind/CLARINET_DEPTH_PLAN.md "The lip"). **The rule since 2026-12-16
(`PLAIN.lip` 1; the user on the listening set and the Adagio: "everything sounds really good",
"the lip should definitely be switched on as default").** The files' `_today` is the player
before it (`clarinet_lip.BEFORE`, the lip 0); `UNEVEN` and `UNPRACTISED` keep 0.

Notes are named as they sound (MIDI; the table's A#5 is Bb5, written C6).

## The lip

Gazengel et al. 2025: a lip force acts on the reed as a static pressure F / A_r at the same
stiffness and lay. In the loop that is one term, the lip's pressure over today's embouchure added
to the pressure across the reed (`air.simulate`, `reeds.rs` `run_single`; `Controls.lip_pa`, per
sample, None = today's, bit for bit). 1 kPa is about 0.1 mm of opening and about 0.3 N of lip
(Almeida's players move theirs over 0.25-1.5 N).

## The cheap check (`scripts/woodwind/clarinet_lip_reach.py`, reach.json)

Bb5 at p is 34 c flat on today's embouchure (p_M 6 kPa, H0 0.6 mm). Over a grid of openings
(`air_reed` per take), K held at Gazengel's: H0 0.42 mm puts it at -0.8 c, 4 of 4 seeds holding,
+3.2 dB, a lip of about 0.54 N more. K scaled with p_M reaches too; Dalmont & Frappé's table
(p_M from H0) reaches only -9 c at 0.28 mm. Ab5, G5, F5 and a chalumeau note behave alike: the
lip reaches, so step 2 went on.

## The map and the practised lip (`scripts/woodwind/clarinet_lip_map.py`)

- `map` (map.json): each note D3-A#5, each played velocity -0.2..1, a tongued held note started
  at the embouchure and its lip eased to each of 21 lips (-2..3 kPa), two seeds: cents, level,
  holding (no death, no flip, level within 6 dB of the embouchure's).
- `table` -> `config/woodwind/clarinet_lip.json`: per note and velocity the lip that puts the held
  note on its equal-tempered pitch, walked from 0 to the first crossing and kept 500 Pa (design)
  inside the lips that hold; a row whose lip jumps more than 1 kPa between neighbouring
  velocities is left at the embouchure (D3, D#3). table.txt is its print (cents today > with the
  lip; * not reached).
- `soft` (soft.json): the soft end folded in. Per soft note a pp start, its breath eased to a
  share and its lip to each of 11 lips: the lipped settle row (level re its in-tune pp -> share,
  lip). The lipped player reads its own settle and evening.

What the table gives:
- the clarion A4-A#5 and G#4 within about 1 c at every dynamic (Bb5 at p -34 -> 0);
- the chalumeau and throat lipped down at f (they are sharp when loud), the soft sharp chalumeau
  notes left at the embouchure (a looser lip dies at the soft breath);
- not reached: F5 (+10 c at p, +5-9 at f), A4 at mf-ff (-5 / -8 / -12 c: a firmer lip pinches),
  D3 / D#3 (the bore);
- the lipped pp 2-4 dB louder in the clarion; the in-tune floors about as deep under each note's
  own pp as today's.

## The player (`clarinet_player.lipped`, Rust `player/line.rs` `lipped`, to the bit)

A note starts at the embouchure; 30 ms after the beat the lip eases over 80 ms to its practised
value (`Habits.lip_hold_s`, `lip_ease_s`: the start probe, start_probe_job.py; a lip held from
the start slowed Bb5's tongued start to 0.5 s, a slower ease scooped 34 c). Tongued notes under
0.2 s keep the embouchure (`lip_min_s`). Joined notes in one register glide to the next lip over
the legato's breath time; a slur across the break goes back to the embouchure first, as the rise
to pp's breath does. `Habits.lip` 1 in `LIPPED`, 0 in `PLAIN`, `UNEVEN`, `UNPRACTISED`.

## The screen (`scripts/woodwind/clarinet_lip.py screen`, screen.json; 3 seeds)

Held notes' median |cents| per phrase, today -> lipped (with the lipped evening): p held clarion
top 23.8 -> 0.2; p line in the clarion 9.7 -> 0.1; swell pp-ff-pp 12.1 -> 0.8; slur
chalumeau-clarion at p 12.8 -> 3.8 (A#3 +13, F4 +7, D#3 -23 left: the chalumeau's sharp soft notes
and the bore's D#3); f held clarion top 9.4 -> 0.0 (F5 +6). Notes over 15 c: 9 / 3 / 1 / 4 / 5 ->
0 / 0 / 0 / 2 / 0. No audit fault either way.

## The loud end

Not the lip's: a looser lip adds 0.3-0.7 dB at the law's top, and with the breath x 1.12 (5.6
kPa, Fuks & Sundberg's top) at most 1.5 dB. Recorded, not built.

## The lipped evening (`clarinet_lip.py evening`, evening_levels.json)

The lip moves each note's level (sd about 1 dB across notes; +2-4 dB at pp in the clarion), so the
evening was measured again on the lipped player (`clarinet_evening.py`'s measure and table,
`clarinet_lip.json` "evening", frozen in `player.json`). Off the neighbours' line, evened, against
today's player (the soft end on) measured the same way (after_evening_job.py):

| | today rms / max dB | lipped rms / max dB | mean today / lipped dB |
|---|---|---|---|
| pp | 1.23 / 2.79 | 1.46 / 3.93 | 76.8 / 77.7 |
| p | 0.36 / 0.84 | 0.94 / 2.00 | 83.2 / 84.1 |
| mf | 0.28 / 0.66 | 0.34 / 0.70 | 92.4 / 92.1 |
| f | 0.26 / 0.78 | 0.27 / 0.51 | 95.4 / 95.2 |
| ff | 0.57 / 2.37 | 0.60 / 2.23 | 97.0 / 97.0 |
| fff | 0.85 / 3.08 | 0.89 / 3.07 | 97.6 / 97.7 |

One pass: as even as today from mf up, less even at p and pp (the lipped settle rows and the lip
interact with the evening's velocity shift). **A second pass** (`clarinet_lip.py evening2`: each
note's velocity moved by its miss from the line, evened once, over the level's slope in velocity
there, at least 10 dB a unit and at most 0.1; design), measured the same way, kept (the first
pass in `clarinet_lip.json` "evening_pass1"):

| | once rms / max dB | twice rms / max dB |
|---|---|---|
| pp | 1.46 / 3.93 | 1.07 / 3.25 |
| p | 0.94 / 2.00 | 0.44 / 1.59 |
| mf | 0.34 / 0.70 | 0.20 / 0.39 |
| f | 0.27 / 0.51 | 0.22 / 0.61 |
| ff | 0.60 / 2.23 | 0.54 / 2.03 |
| fff | 0.89 / 3.07 | 0.78 / 2.75 |

The listening set and the Adagio were rendered on the first pass.
(evening/levels.json's "today" predates the soft end: the first print in evening.log compares
against that.)

## Listening (listen/, each file at -20 LUFS, seed 1)

`<phrase>_today.wav` (PLAIN) against `<phrase>_lip.wav` (LIPPED):
- 01 p held notes at the clarion's top (Bb5 34 c flat today);
- 02 a p line in the clarion;
- 03 a swell pp-ff-pp in the clarion;
- 04 slurs from the chalumeau into the clarion at p;
- 05 f held notes at the clarion's top.

And K. 622's Adagio, bars 1-24, in the room: reports/rooms/k622_adagio/lip/adagio_mid_detailed.wav
against alive/adagio_mid_detailed.wav (0 notes over 15 c against 21; the clarinet 0.7-1.2 dB
louder).

    uv run python scripts/woodwind/clarinet_lip_reach.py run      # the cheap check
    uv run python scripts/woodwind/clarinet_lip_map.py map        # then soft, table
    uv run python scripts/woodwind/clarinet_lip.py screen         # listen, evening
