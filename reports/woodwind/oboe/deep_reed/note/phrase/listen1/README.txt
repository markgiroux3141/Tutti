Five notes on one reed: D4, E4, F#4, G4, A4 on the oboe's deep reed (2026-12-13)
================================================================================

What this is. The reed that passed on D4 (the pad 2-10 mm at 3.5e4 Pa s/m, 0.05 cm3 of air at the
reed's top, 8 substeps) is used unchanged on all five notes. Each note has its own practised line
of lip force and breath from soft to loud (the per-note part: the embouchure only). The tube is
the main oboe's refitted to this reed's played pitch with its second resonances held sharp
(dn-b2; design: optimized). A phrase is one take on the run-time reed: a slur moves the lips and
the breath with the fingers over 30 ms, a tongued note starts with the breath 50 % higher behind
the tongue. Every file is at -20 LUFS; <name>_today.wav is the same phrase on today's oboe.

Made by: scripts/woodwind/oboe_shell_phrase.py listen --tube dn-b2 --map n4 --out listen1
(levels_G4.wav is draw 1 of the same take: see "Known faults").

Listen in this order
--------------------
1. levels_D4.wav, levels_E4.wav, levels_Fs4.wav, levels_G4.wav, levels_A4.wav
   Each note alone: soft, medium, loud, tongued. Question: is each one an oboe, at each dynamic,
   and does the soft D4 still beat? (Against levels_<note>_today.wav.)
2. slurred_mf.wav, slurred_soft.wav, slurred_loud.wav, leaps.wav
   The scale up and down slurred at three dynamics, then slurred leaps (D4-A4-E4-G4-D4-F#4-A4-D4).
   Question: do the changes between notes sound real? Listen for a small tick on the way down.
3. swell.wav
   The scale slurred, soft to loud to soft. Question: does the tone change as an oboe's does?
4. tongued_mf.wav, mixed.wav
   Every note tongued; then tongued and slurred mixed with a rise and fall.

What the screen says (the model's numbers; the ear is final)
------------------------------------------------------------
Pitch: 78 of 79 notes within 15 c and on the note for over 0.8 of their frames, in 12 takes.
Levels inside a phrase: even (mf -17 dB on every note, soft -22, loud -12); the swell goes
-22 -19 -17 -15 -12 and back.
Starts: the first note's peak 0.9-2.5 x the note's level, the mouthpiece under 24 kPa (clean).
Soft notes' waver: every long note's level stays within 0.45 dB (5-95 %; the soft D4 that beat,
2 dB at 8.5 Hz, sat at the very edge of its band; these sit inside it).

Tone against the Iowa oboist (harmonics to 8 kHz, rms dB; smaller is nearer), soft / medium / loud,
and the level range soft to loud in the levels files:
  note | the deep reed          | today's oboe           | the Philharmonia oboist | Iowa's range
  D4   |  5.2 /  4.7 /  4.8, 11.0 dB |  7.5 /  6.1 /  4.7,  6.2 dB |  8.2 /  8.0 /  8.4 | 13.0 dB
  E4   | 11.8 /  8.5 /  8.6,  9.0 dB | 10.7 /  9.8 /  9.7,  4.8 dB |  9.2 /  7.4 /  6.1 | 18.4 dB
  F#4  | 11.1 /  7.5 /  7.7, 11.3 dB | 11.0 /  7.9 /  8.7,  5.4 dB | 10.0 /  5.9 /  9.9 | 17.5 dB
  G4   |  9.9 /  7.8 /  7.9,  9.7 dB | 10.1 / 11.6 / 10.1,  5.5 dB |  7.5 / 10.4 / 11.2 | 14.1 dB
  A4   |  8.6 /  8.7 /  8.1,  8.5 dB |  8.0 /  9.7 /  8.7,  7.0 dB |  9.4 / 10.8 / 11.0 | 15.7 dB
  mean distance: the deep reed 8.1 dB, today's oboe 9.0, the Philharmonia oboist 8.9.
The levels files play dynamics 0.1 / 0.5 / 0.95 of a scale common to the five notes; each note's
own line is 10.1-13.4 dB long.

Known faults
------------
- A re-tongued medium G4 after a soft one stayed silent in one draw of four
  (levels_G4_draw_that_failed.wav). The other 21 tongued notes inside phrases spoke.
- Descending slurs (G4-F#4, E4-D4) carry a tick: one 5 ms frame 4-7 dB above the tone's own crest
  above 4 kHz, 10-20 ms after the change. Today's oboe has none. Not chased yet.
- D4's and E4's band between silence and the octave is 0.25-1.25 kPa of breath wide, narrowest
  at the soft end (F#4-A4: 1-3.5 kPa). No tube inside the replica's bounds widened it (two refits).
- The top above 7.5 kHz is still over the Iowa oboist's (as on D4 before); no roll-off here.
- One take a phrase: a tongued start is a draw.
