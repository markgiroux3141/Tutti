The whole range again: the break's faults worked on, a wider dynamic range (2026-12-14)
======================================================================================

What this is. The same reed and the same tube as range1/ (the reed you heard on D4-A4, the tube
dn-e1), so the tone is the same by the numbers (8.0 dB from the Iowa oboist; range1 7.9). What
changed is the player (LEDGER O-178 to O-180):

1. Each note is played in the true middle of its breath band (C#4 sat one cell from silence).
2. A slur that leaps down a fourth or more into A#3-G#4 uses that note's practised arrival
   (from its octave: land at the band's top and glide down over 0.1 s; from elsewhere: a push
   of the breath, the glide, or both, per note).
3. A tongued leap down: the tongue lets go 20 ms after the fingers start, not 2 ms.
4. A slur up into C6 gets a brush of the tongue with the breath's push.
5. C#5, D5, D#5 (the half-hole notes) are tongued with half the accent.
6. Every note's line reaches looser lips (to 1.7 N) and more breath (to 10 kPa): louder loud
   ends. A note's line is now a median 15.4 dB soft to loud (range1: 11.9).

Every file is at -20 LUFS; <name>_today.wav is the same phrase on today's oboe.
Made by: scripts/woodwind/oboe_shell_phrase.py listen --tube dn-e1 --map n7
         --names low first break second jumps levels:all --out range3
screen.txt: the screen's lines per file. tone.txt: the tone table per note.

Listen in this order
--------------------
A. The dynamics: levels_<note>.wav (27 files), each note soft, medium, loud.
   The loud note is 2-3.5 dB louder than in range1 on most notes; in these files soft to loud
   is a median 12.9 dB (range1 10.0, today's oboe 5.9, the Iowa oboist 14.4).
   Question: is the louder loud note still an oboe (it is the loosest lip and the most breath),
   and is its pitch acceptable (the loud end runs 10-15 c flat, the soft end a few cents sharp)?

B. The faults of range1, now:
   low_tongued_mf, cmajor_tongued   tongued low notes that died (1 in 12): 120 of 120 over
                                    four draws now.
   octaves                          slurs down an octave: E4 and D4 used to die; all land now,
                                    most through a short octave blip (0.05-0.16 s).
   two_octaves, to_c6               C6 slurred from A5 (and from B5, G5): lands on pitch now.
   break_tongued                    C#5's dirty tongued start: clean now.
   Question: do the octave arrivals sound like a player's slur, or is the blip a squeak?

C. New: leaps down into the low register (16 notes each, the low note after every leap):
   leaps_slurred (16 of 16 land), leaps_tongued (14: E4 after A5 and the last A#3 are dead),
   leaps_soft (13: E4 from E5 silent, B3 from D5 stays on the octave, the last A#3 dies),
   leaps_loud (B3 and E4 through 0.11-0.14 s of the octave).
   These are not solved: see "Known faults".

D. Everything else as in range1, re-rendered on the new lines: low_*, chromatic_slurred,
   cmajor_*, first_arpeggio, first_melody, break_slurred, second_*, top_chromatic.

What the screen says (the model's numbers; the ear is final)
------------------------------------------------------------
Notes on pitch (15 c, on the note for 0.8 of their frames): 427 of 447 in 52 takes. Of the 20
misses, 12 are pitch alone at 15-18 c (F#4 +15..+18 at soft and medium, B4 / C5 / G5 -15..-16
at the loud end), 8 are notes that died or squeaked, all after a leap (the files in C, and F#4
in octaves).
Tone against the Iowa oboist (harmonics to 8 kHz, rms dB): the deep reed 8.0, today's oboe 8.9,
the Philharmonia oboist 8.6; nearer than today's oboe in 54 of 80 cells.

Known faults
------------
- Leaps down into A#3-G#4 are not robust. Counted on short takes over draws (O-178): a plain
  slur lands about half; the practised arrivals 88 % (167 of 189 on draws and intervals they
  were not practised on; soft 36 of 44, loud 38 of 44); a tongued leap 92 % with the fingers
  first (75 % before). Why: every low note at its playing point also has silence as a stable
  state (the band between silence and the octave is 0.25-0.75 kPa wide at medium), so an
  arrival has to throw the reed into the note; more gestures of this kind did not get past
  about 90 %.
- The octave blip on arrivals from the octave above (0.05-0.16 s on E4, F#4, G4, A4, D4, B3).
- D5 as a phrase's first note still starts with 0.09 s of dirt and a warble (second_slurred,
  second_tongued); C#5 and D5 soft from silence take 0.24-0.28 s to settle (their levels files).
- G5 slurred down from C6 has 0.13 s of unpitched sound (to_c6).
- F#4 is 13-18 c sharp at soft and medium; the loud end of B4, C5, G5 reaches -15 c.
- A#3: its soft end is +14 c and it cannot go softer than -17 dB (the bell's note).
- The tick on descending slurs, the top above 7.5 kHz, no staccato, no vibrato, no player's
  unsteadiness: as in range1.
