# The lower register vent: today's against the redesigned (2026-12-15)

`scripts/woodwind/clarinet_vent_ab.py`. The user on the room's first listening set
(reports/rooms/clarinet/): "a lot of the notes seem really inconsistent volume wise". Measured:
concert A4 and A#4 (written B4 and C5, the first notes on the lower register vent, hole 24) sat
8-13 dB under their neighbours, where the Iowa clarinettist's are level with theirs. The cause was
found on 2026-12-03 (docs/woodwind/CLARINET_DEPTH_PLAN.md "Written B4"): the designed vent (b 1.05
mm, chimney 2.5 mm) is too narrow under today's reed; the redesigned one (b 1.05 mm, chimney 6.0
mm; design: optimized by scripts/woodwind/clarinet_lower_vent.py) was built then and not heard.

## The files (listen/, each at -20 LUFS)

`break_levels_A_today.wav` (today's vent) and `break_levels_B_redesigned.wav`: the same line
(data/scores/sketches/clarinet_break_levels.ly, the session's lowering, `clarinet_player.PLAIN`,
the Python clarinet), each vent with its own tuning and level table:

| s | what |
|---|---|
| 0-9 | a tongued scale E4-D5 and back at mf |
| 11-20 | the same slurred |
| 22-28 | a staccato run C4-D5 and back at mf |
| 30-36 | a slurred melody at p: F4 A4 C5 A4 / A#4 G4 A4 F4 |
| 38-43 | an arpeggio at f: F4 A4 C5 F5 C5 A4 F4 |

## The numbers (`levels.json`: each note's middle half)

A4 / A#4 against the mean of their two neighbours in the line:

| | median | worst |
|---|---|---|
| today | - 6.5 dB | - 15.0 dB (A4 at p) |
| redesigned | - 3.5 dB | - 5.1 dB |
| Iowa mf (the semitones either side) | A4 + 0.7, A#4 - 0.8 | |

Note by note A4 rises 4.6 dB (mf) to 10.3 dB (p), A#4 3.1-3.7 dB; nothing else moves more than
0.9 dB. **The cost: A4 is 15 c flat** with the redesigned vent (today - 3 to - 8, + 5 at p), A#4
- 12 to - 16 (today - 9 / - 10); every note of both takes is within K. 622's 50 c. A dip of 3-5 dB
is left.

Beside the vent, the register balance: Iowa's clarinettist rises ~6 dB from G4 to D5 at mf; ours is
level (G4 - 10.9, D5 - 9.8 dB), so the throat notes stand a few dB over where his are.

## The user's call: 4.0 mm (2026-12-16)

The user on the A / B: "let's adopt the vent". Adopted at 6.0 mm, K. 622's Rondo (III, bars 0-8)
then lost a note on both seeds: the repeated tongued written F5 of bar 3 dropped an octave. A probe
of the chimney between the two (the 6.0 mm vent's tuning and table for every chimney, the Rondo on
seeds 1 and 2 and this line; `vent_probe.py`, not kept):

| chimney | Rondo 0-8 | A4 / A#4 vs neighbours (median / worst) | A4 |
|---|---|---|---|
| 2.5 mm | 49 / 49 both seeds | - 6.5 / - 16.6 dB | - 6 c |
| 4.0 mm | 49 / 49 both seeds | - 4.7 / - 8.7 dB | - 11 c |
| 5.0 mm | one seed loses a note | | |
| 6.0 mm | both seeds lose a note | - 3.5 / - 5.1 dB | - 15 c |

The user chose **4.0 mm with a player who evens out what is left** (``clarinet_player`` "even",
reports/woodwind/clarinet/evening/). `DESIGN_VENTS[24]` is b 1.05 mm, chimney 4.0 mm (design:
the probe's), its tuning and level table fitted on it (`clarinet_loudness.json`), both frozen
specs re-frozen. Held, at the session's sound power (reports/woodwind/clarinet/evening/), A4 sits
3.6 dB and A#4 2.5 dB under their neighbours' line at mf, every other note within 2.1 dB. Not the
vent's to fix: the staccato A4 / A#4 start slowly with every vent (their middle half 8-13 dB under
their neighbours in the run at 22-28 s: 2.5 mm - 23.6, 6.0 mm - 18.2, 4.0 mm - 20.3 dB re the
neighbours' - 10), the clarion's and the throat's slow tongued start (CLAUDE.md "the clarion's slow
tongued start"). The listening files above are the two old vents'; the 4.0 mm vent's line is
evening/listen/break_line_A_played.wav.
