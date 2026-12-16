# The clarinet's soft end, step 1: start, then settle (2026-12-16)

docs/woodwind/CLARINET_RANGE_HANDOFF.md step 1. The player only, no engine change: a note softer
than the breath law's pp starts at pp's breath and then settles to less. **The rule since
2026-12-16** (`clarinet_player.PLAIN.soft_db` 8), the user on this set: "this sounds good and
should be the new pp-ff range". The `_today` files are the player before it (`soft_db` 0, which
`clarinet_soft_end.py` still plays as "today", so its stored results reproduce).

## The table

`scripts/woodwind/clarinet_soft_probe.py sweep` then `settle-table` ->
`config/woodwind/clarinet_settle.json` (`settle/sweep.json` here beside it):

- Each take: every note tongued at pp, its breath eased to a share of pp's (0.5 % steps) from
  0.12 s after the beat over 0.2 s, on seeds 1-3, held 1.5 and 4 s. That is 2 772 takes in
  16 min on 14 workers.
- Each note is judged as a whole note against the same seed's plain pp take: death (a 20 ms
  frame 10 dB under the held median), a flip (a 0.1 s pitch frame out of the note's register),
  and in tune (within 5 c of pp's pitch).
- The floor is the lowest share held on all six takes, one step (0.5 %) above it (design).
- The settle's speed hardly matters: a 0.1 s hold and 0.15 s ease settle as a 0.4 / 0.5 s one
  (`timing`).

| | the reach under pp at the floor |
|---|---|
| chalumeau (concert D3-A#3) | 8-11 dB |
| throat and the chalumeau's top (B3-G#4) | 4.5-8 dB |
| clarion (A4-A#5) | 3.5-8 dB (concert C5, written D5, 1.6 dB) |
| median | 6.4 dB |

- Below the floor the notes mostly flip register; few die.
- The window is a cliff: the floor is 0.5-5 % of the breath under pp's.
- The settled pitch is within 4 c of the note's pp.

## The rule (`clarinet_player.Habits`, `softened`, `settled`; Rust `player/line.rs`)

- **The stretch.** `soft_db` (design, 8: about the chalumeau's reach) is how far under the law's
  pp a written pp is played. It is stretched linearly in the written velocity to nothing at mf:
  p is 4.2 dB softer, and stays over the law's pp.
  - The stretch is applied after the evening, a uniform shift, so the evening holds. Each note is
    capped at its floor.
- **Under 0.** A velocity under 0 is under the law's pp.
  - A tongued note there holds pp's breath 0.12 s after its beat, then eases over 0.2 s to its
    share (design; inside the timing study's range).
  - A tongued note sounding under 0.5 s keeps pp.
  - A slurred note arrives at its share over the legato breath's time.
- **Across the break.** A slur into the other register rises back to pp's breath over 0.2 s
  before the join, and settles after it as a start.
  - Arriving settled, written G4 -> F5 at pp stayed low on one seed in 20.
  - With the rise, 140 of 140 up and 80 of 80 down landed.
- **Shapes and fp.** A note's shape or its forte-piano's piano sets its depth. A swell from pp
  starts settled and swells out.
- **Studies keep their players.** `UNEVEN` / `UNPRACTISED` keep `soft_db` 0.
- **Frozen, to the bit.** The table is frozen in `config/woodwind/clarinet/player.json`
  (`settle`). The Rust player is level to the bit
  (`tests/woodwind/test_clarinet_player_rust.py::test_the_soft_end_to_the_bit`).

## The measures

**Every note** (`notes.json`; `clarinet_soft_end.py notes`: held 2.5 s, three seeds, both players):

| | softer than today | the pitch moved | takes lost |
|---|---|---|---|
| pp | median 6.6 dB (3.5-8.1) | median +1.9 c (+0.2 to +3.8) | 0 of 99 |
| p | median 4.0 dB (1.5-4.2) | median +2.8 c (-0.9 to +5.6) | 0 of 99 |

The clarion's own pitch at pp / p is unchanged: Bb5 (written C6) -34 c, Ab5 -16 c. That is
step 2's.

**Slurs** (`slurs.json`; `clarinet_break.py`'s pairs, five seeds): every slur lands at pp and p
with the soft end, as today (up across the break 35 / 35, down 20 / 20, between the vents 25 / 25,
inside a register 30 / 30). The join's median hole is no deeper than today's (up across the break
at pp -4.4 dB, today's -6.5).

**The range** (`range.json`): through the session, each note's sound power over the take's
18 channels (`clarinet_evenness.ours`), with the soft end frozen into `player.json` for the run;
mf to fff unchanged (the rule touches nothing from mf up, so WR5's gain is unmoved).

| | today | soft end | Weinzierl et al. 2018's players |
|---|---|---|---|
| pp to ff (median of the notes) | 14.5 dB (10.6-15.7) | **20.6 dB** (14.4-23.5) | 33 dB |
| p to ff | 10.4 dB | 14.1 dB | |

The gain is at the soft end, as asked; the 12 dB still missing needs a softer start than pp's
breath (the lip: step 2) or more reach under it.

## Listening (`listen/`)

Each phrase as played today (`_today`) and with the soft end (`_soft`), seed 1. **Not
loudness-matched**: each pair shares one gain (today's take at -20 LUFS), so the soft end is
heard as softer. The audit: no note broken or faulted on any of three seeds, either player.

| file | what to hear | soft re today |
|---|---|---|
| `01_pp_held_per_register` | pp held notes, written E3 G3 C4 G4 A4 C5 E5 G5 C6: start, then settle | -3.4 dB |
| `02_p_line_clarion` | a slurred p line in the clarion, Adagio-like | -2.7 dB |
| `03_pp_line_clarion` | the same at pp | -3.5 dB |
| `04_swell_pp_ff_pp` | swells pp -> ff -> pp on written G3 and G5: the ends softer, the top the same | -0.1 dB (the ff's) |
| `05_pp_line_chalumeau` | a slurred pp line, written C4-G4-C4 | -6.4 dB |

**K. 622's Adagio in the room** (reports/rooms/k622_adagio/soft/): only the clarinet is played
again (the strings' takes copied). The heard recording is untouched in reports/rooms/k622_adagio/.
Things to listen for:

- **The level.** The clarinet's sound power at p is 92.9 / 93.2 dB (bars 1-8 / 17-24) against
  95.3 / 95.5. That is 2.4 dB of the ~8 dB it stood over the strings; the Adagio's swells and
  clarion notes keep more of its level than the scale's p.
- **The screen.** No note broken, 13 "range" flags (12 before; each a slur's last note read
  dying).
- **The pitch.** Each clarion note sits 1-3 c flatter than before (A5 -14 -> -16 c, written C6
  -34 c both). It is the breath-following clarion, step 2's, not the settle.

## What is left

- **pp as the soft step.** Adopted as built: the written pp and p move down (ppp / pppp still
  map to pp in the session's style; a velocity under 0 means "under pp" in the player, if they
  are ever wanted softer).
- **Step 2** (the lip): the clarion's pitch, and the soft end past the reach.
  Its sources are gathered in docs/woodwind/CLARINET_LIP_SOURCES.md.
