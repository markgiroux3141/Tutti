The whole range on one reed: A#3 to C6 on the oboe's deep reed (2026-12-13)
===========================================================================

What this is. The reed you heard on D4-A4 (the pad 2-10 mm at 3.5e4 Pa s/m, 0.05 cm3 of air at the
reed's top, 8 substeps), unchanged, on all 27 notes. Per note: only its practised line of lip
force and breath, soft to loud. The tube is the one you heard (dn-b2) with its tone holes moved
so every note is in tune where it is played (dn-e1); the bore and the bell are untouched, and D4's
harmonics are the same as in the set you heard (5.2 / 5.2 / 4.6 dB from the Iowa oboist; then
5.2 / 4.7 / 4.8). Every file is at -20 LUFS; <name>_today.wav is the same phrase on today's oboe.

Made by: scripts/woodwind/oboe_shell_phrase.py listen --tube dn-e1 --map n6
         --names low first break second octaves_push two_octaves_push levels:all --out range1
(low_tongued_mf.wav and cmajor_tongued.wav are draw 1 of the same takes: see "Known faults".)
screen.txt: the screen's lines per file. tone.txt: the tone table per note.

Listen in this order
--------------------
A. The first register (A#3-C5): this is the step to judge.
   1. levels_As3 ... levels_C5 (15 files): each note soft, medium, loud. The three you have not
      heard inside D4-A4 are D#4, F4, G#4; the hard ones are the bell notes A#3-C#4.
   2. low_slurred_mf, low_slurred_soft, low_slurred_loud, low_tongued_mf, low_leaps:
      A#3 to F4 chromatic up and down, and leaps among the low notes.
   3. chromatic_slurred (A#3 to C5 and back), cmajor_slurred, cmajor_tongued, cmajor_swell,
      first_arpeggio, first_melody (an invented tune, tongued and slurred, with dynamics).
   Question: is every note an oboe, do the low notes hold their tone, do the phrases sound played?

B. The break and the second register (C#5-C6): a first look, with known faults.
   4. levels_Cs5 ... levels_C6 (12 files).
   5. break_slurred, break_tongued (A4-B4-C5-C#5-D5 and around), second_slurred, second_tongued,
      second_soft, second_loud (D5 to B5), top_chromatic (C5 to C6 and back).
   6. octaves, octaves_push, two_octaves, two_octaves_push: octave leaps and a two-octave arpeggio;
      "_push" plays a slur that leaps down a fourth or more with a push of the breath.
   Question: is the second register's tone an oboe's? (Its faults are listed below.)

What the screen says (the model's numbers; the ear is final)
------------------------------------------------------------
Notes on pitch (15 c, on the note for 0.8 of their frames): 393 of 403 in the 49 takes as first
rendered; the first register's phrases and levels 214 of 216.
Each note's line: 8.0-13.9 dB soft to loud (median 11.9); at the middle of its band 26 of 27
notes are within 15 c (rms 6.9 c).
Levels inside a phrase: even at medium and loud (within 1-2 dB). Soft, A#3 cannot go under
-17 dB, so the soft low phrase spans 4 dB.
Starts: the first note's peak 0.7-4.1 x the note's level, the mouthpiece under 25 kPa.
Long notes' level waver: 1 dB or less everywhere a note held.

Tone against the Iowa oboist (harmonics to 8 kHz, rms dB; tone.txt has every note):
  all 80 cells   the deep reed 7.9   today's oboe 8.9   the Philharmonia oboist 8.6
  A#3-C5         the deep reed 8.0   today's oboe 9.7   the Philharmonia oboist 8.5
  C#5-C6         the deep reed 7.8   today's oboe 7.8   the Philharmonia oboist 8.8
  The deep reed is nearer than today's oboe in 56 of 80 cells. In the second register the two are
  level by this measure.
Level range soft to loud in the levels files: median 10.0 dB (6.7-11.7); today's oboe 5.9
(3.4-8.7); the Iowa oboist 14.4 (his top three notes have almost none).

Known faults
------------
First register:
- A tongued low note can start and die: 3 of 120 tongued notes in four draws of low_tongued_mf
  and cmajor_tongued, all on A#3-C#4 (about 1 in 12 there). The files here are draws that hold;
  *_draw_that_lost_a_note.wav are the ones that did not.
- A#3's line is short (8.0 dB; 6.7 dB in its levels file) and its soft end is +14 c: the bell
  note's pitch is the bell's, which the holes cannot move.
- F#4's medium note reads "in-between" for 0.27 s in its levels file.
- The tick on descending slurs is still there (worst 19-25 dB on the click measure).
Break and second register:
- D5 as a phrase's first note starts with 0.12-0.15 s of dirt (second_slurred / tongued / soft);
  C#5 and D5 soft starts take 0.23-0.30 s to settle (their levels files). The half-hole notes.
- A slur down an octave into E4 dies to silence (octaves, and with the push). D4, F#4, G4 arrive
  through a 0.05-0.15 s octave squeak.
- C6 slurred up from A5 lands unpitched (two_octaves); C6 alone and inside top_chromatic is fine.
- Nothing above C6; no staccato, no vibrato, no player's unsteadiness yet.
