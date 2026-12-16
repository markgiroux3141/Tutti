# The clarinet player's evening (2026-12-16)

`scripts/woodwind/clarinet_evening.py`, `clarinet_player.evened` (Python and Rust, to the bit:
tests/woodwind/test_clarinet_player_rust.py). The user, after adopting the 4.0 mm lower vent
(reports/woodwind/clarinet/vent/README.md): "I'm also wondering if there's a way to even out the
dynamics the way a player would, by noticing that these notes are different volumes and adjusting
the dynamics of the individual notes ... instead of blindly playing each note at a set dynamic".

## What the player does

Each note of the chart was held 2 s at pp, p, mf, f, ff and fff through the session
(data/scores/sketches/clarinet_chromatic.ly) and its sound power read from the take's 18 channels
(both sources, `tutti.rooms.levels.sources_power_db`). A note's target at a dynamic is its
neighbours' line: the other notes' levels at that dynamic weighted by a Gaussian of 3 semitones
(design), the note itself left out, so the range's broad shape stays (the clarion's top louder
than the chalumeau) and only the note-to-note steps go. The velocity at which the note meets that
line, minus the dynamic's own, is the table `config/woodwind/clarinet_evening.json` (per concert
MIDI, at the six velocities; linear between, held at the ends). `Habits.even` scales it (0 off,
1 all of it; a note's own value too); `player.json` carries the table.

Two limits a player has too:
- **fff is only 0.9 dB over ff** on our clarinet, so at ff a weak note cannot be lifted far: A4,
  A#4 and F#5 stay 2.7, 1.2 and 1.7 dB under their line. At pp a note too loud cannot go softer
  than pp (C#5, E5, A5, A#5 stay ~2 dB over).
- **A short tongued note keeps its written dynamic** (`Habits.even_min_s` 0.3 s, design). Evened
  from the beat, a staccato A4 at mf was blown at velocity 0.71 for 0.25 and came out 5.5 dB
  weaker: more breath slows A4's tongued start (60-80 ms to rise played, ~140 ms evened), and in a
  190 ms note it never arrives. A breath that rises only after the start was tried (40 and 80 ms
  after the beat): still weaker than as played. The ear evens a level it can follow; a short
  note's is its start, and the staccato A4 / A#4 are 8-13 dB weak with every vent
  (vent/README.md): the instrument's slow tongued start, not the player's to cover.

The breath start's lead stays the written dynamic's (`breath_lead`, as practised).

## The numbers (`levels.json`)

Held notes, each note against its neighbours' line (rms / worst, dB):

| | pp | p | mf | f | ff | fff |
|---|---|---|---|---|---|---|
| as played | 1.16 / 2.34 | 1.08 / 2.96 | 1.23 / 3.63 | 1.27 / 3.75 | 1.26 / 3.76 | 1.21 / 3.60 |
| evened | 0.83 / 2.27 | 0.36 / 1.04 | 0.28 / 0.66 | 0.26 / 0.78 | 0.57 / 2.37 | 0.85 / 3.08 |

The dynamics' means move under 0.4 dB. The break's line (data/scores/sketches/
clarinet_break_levels.ly), each note against its two neighbours (median / worst, dB):

| | tongued mf | slurred mf | staccato mf | slurred p | arpeggio f |
|---|---|---|---|---|---|
| as played | 1.03 / 2.80 | 1.02 / 2.80 | 0.70 / 4.50 | 3.27 / 3.96 | 1.43 / 4.53 |
| evened | 0.17 / 0.72 | 0.19 / 0.72 | 0.70 / 4.50 | 0.43 / 0.68 | 1.47 / 2.95 |

Screened (`tutti.woodwind.audit`, the room script's screen): no note broken or off its register
in either take, the pitches the same (the break line's notes within 18 c, the held scales' as
played: the top and bottom notes to 27-34 c, the same both ways).

## The files (listen/, the session's takes at -20 LUFS, `_A_played` / `_B_evened`)

- `break_line_*`: 0-9 s a tongued scale E4-D5 and back at mf, 11-20 s the same slurred, 22-28 s a
  staccato run C4-D5 and back (left as written), 30-36 s a slurred melody at p, 38-43 s an
  arpeggio at f.
- `chromatic_mf_*`, `chromatic_p_*`: every note D3-A#5 held 2 s, a 2 s rest between.

**Adopted (2026-12-16, the user on these pairs: "B sounds better").** `PLAIN.even` is 1;
`UNEVEN` (`PLAIN` with `even` 0) is the player before it, which the marks' and the crossing's
studies play so their stored results reproduce, and `UNPRACTISED` keeps 0. A breath start's lead
is measured on the written dynamic (`breath_lead` plays `UNEVEN`; the Rust player's
`lead::played` sets `even` 0), as the cached leads were. The `_A_played` files are kept as heard.
