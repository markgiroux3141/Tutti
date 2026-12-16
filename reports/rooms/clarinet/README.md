# The clarinet in the scoring stage: the first listening set (WR5, 2026-12-15)

`scripts/rooms/clarinet_room.py` (docs/woodwind/WR5_HANDOFF.md, WINDS_RUST_PLAN.md "Status").
The clarinet played by the Rust session (`tutti render --channels --ring-out`: 18 channels, the
holes' nine about their centre and the bell's nine about its mouth, docs/rooms/SECOND_ORDER_PLAN.md
SO2b), at its player's level, seated and turned, in Abbey Road Studio One's box with the big
room's field (`ensemble.FIELD`), recorded by the mid pair (`ensemble.PAIR_*`: two omnis 1 m
apart, 3.5 m from the players' middle, 3 m up). Every file at -20 LUFS. **Awaits the ear.**

## The files

| file | what |
|---|---|
| `clarinet_alone_mid_detailed.wav` | the clarinet alone, data/scores/sketches/clarinet_room.ly (an invented phrase: a slurred swell across the break, a staccato run, a loud short note and a bar of the room's tail, the chalumeau tongued, a slurred leap down across the break, a soft ending from a breath start, tapered), 54.7 s |
| `clarinet_alone_dry.wav` | the same take dry, as the session writes it (the sound 1 m abeam of the bore) |
| `quintet_mid_detailed.wav` | the quartet sketch with a clarinet line (data/scores/sketches/quintet_room.ly: each player alone in turn, the clarinet last; a chorale with the clarinet's descant; two loud chords with a bar of tail each; the strings' pizzicato walking; a soft last chord), 84.0 s |
| `quintet_cl_dry.wav` | the quintet's clarinet take dry |
| `render.json`, `screen.json` | the seats, the mixes' gains, each microphone's and each source's level; the clarinet's per-note screen |
| `takes/` | the parts' takes (`<part>.wav` dry at -20 LUFS, `<part>_wxyz.wav` the channels, `starts.json`) |

## The level

The clarinet's gain is + 5.59 dB (config/rooms/source_levels.json, `scripts/rooms/wind_levels.py`):
its ff scale (concert F3-F5) measures 96.4 dB re 1 pW over both sources, Weinzierl et al. 2018's
clarinettists' ff average 102. The holes' and the bell's interference moves that 0.01 dB from the
sum of their powers. Our pp scale with the gain is 88.8 dB, the players' 69: our range is 13 dB
against their 33 (the strings' is 15-17 against 23-35). Not corrected: the gain is anchored at ff.

**What that does in the quintet** (each player's sound power over a stretch, dB re 1 pW, with
the gains):

| | vn1 | vn2 | va | vc | cl |
|---|---|---|---|---|---|
| the chorale at mp (bars 11-14) | 80.1 | 76.6 | 82.7 | 81.5 | 96.8 |
| the chorale's f (bar 16) | 78.0 | 78.3 | 81.0 | 79.4 | 102.1 |
| the first chord at f (bar 17) | 83.3 | 86.5 | 87.3 | 88.8 | 103.4 |

At the pair, over the whole file: the clarinet's holes 74-76 dB SPL, its bell 63-64, each string
59-64. **The clarinet stands 14-20 dB over each string player at mp and 15-24 dB at f.** Part of it
is real: Weinzierl's clarinettists' ff is 102 dB to a violinist's 91 (one clarinet against eight
violins is the orchestra's balance). Part is ours: our clarinet's mp in the clarion (the chorale's
D5-A5) is about the players' ff, because our soft end is 20 dB over theirs. A player in a quintet
would also play under the strings. If the ear hears the clarinet too loud, the fix is the
clarinet's own range (its breath law's soft end), or the score's dynamics (the user's call).

## The screen (the dry takes, `tutti.woodwind.audit` against the lowered line)

- **The clarinet alone**: 35 notes, every one in tune within 50 c (K. 622's check); the medians
  within 17 c but the lowest note: D3 27 c flat (tongued at mf). The throat's G4 is 13-16 c sharp
  wherever it sounds (both takes). No break, no regime fault. The audit's 9 "range" flags are not
  the notes: 7 are the staccato run, whose written length holds the release (read on the sounding 55 %
  each one's pitch range is within 13 c, most within 3); 2 are slurs' last notes read while they die 20-50 dB down
  (E4, G4: the pitch reads +45 c in the decay).
- **The quintet's clarinet**: 21 notes, all within 15 c but G4 (+15.7); one "range" flag, F#4's
  release at a slur's end.
- **Found and moved out of the phrase**: the first version's soft ending began on concert A4
  (written B4, the clarion's first note) from a breath start at pp: it stayed breath for 2.55 s
  before the note spoke (the clarion's slow start, CLAUDE.md, C-016; written B4's vent is open).
  The ending now starts on the throat's G4 (speaks in 0.18 s), and crosses up to A4 slurred.

## The seats (design, the user's pick for the clarinet)

The quartet's arc about (9.0, 8.05) m, radius 1.5 m (scripts/rooms/quartet.py, the Serenade's):
violin I, violin II, viola, cello from the listener's left, each facing the arc's middle. The
clarinet on the arc's middle line between the second violin and the viola, 0.5 m behind the arc
(2.0 m from the middle, at (7.0, 8.05) m), facing the pair, the bore's middle 0.95 m up
(provisional: model knowledge, a seated clarinettist's mouth ~1.15 m, the instrument held ~40 deg
below level); the hold TU Berlin's (the bell at their Mic 6, the pipe's top at Mic 29). The solo
plays from the same seat.

## Cost

The clarinet's takes 12-17 s (alone) on an idle machine; the strings' quintet takes 172-614 s
(the cello's one piece 614 s, a shared machine); the detailed room ~2 min a recording, its
responses cached for a second run.

**Made on the 2.5 mm lower vent** (gain + 5.59 dB). Since 2026-12-16 the vent is 4.0 mm (gain
+ 5.39 dB; reports/woodwind/clarinet/vent/README.md "The user's call"), and the player's evening is
built, off until heard (reports/woodwind/clarinet/evening/). These files are kept as heard.
