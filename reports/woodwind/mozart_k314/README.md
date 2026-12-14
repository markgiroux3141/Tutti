# Mozart, Oboe Concerto in C, K. 314: passages on the oboe

Three passages from the first movement (Allegro aperto), played on the oboe: since 2026-12-14 the
deep reed with its per-note player (`scripts/woodwind/oboe_shell_k314.py`; the user on these takes:
"this is sounding really good, it's now better than the original oboe"; docs/woodwind/double_reed/
LEDGER O-181, O-182). The takes of the earlier oboe (the lumped reed, 2026-11-30 to 2026-12-06) that
were here are replaced. The played notes, times and velocities are in `performance*.json`. Every WAV
is at -20 LUFS, with a `_plate` version through the EMT 140.

**The score:** the solo oboe part typeset by Notenschreiber (IMSLP #33631, 2009, CC BY-SA 3.0,
https://imslp.org/wiki/Special:ImagefromIndex/33631; the PDF is in the ignored
`cache/woodwind/sources/`). Played as printed: slurs, staccato dots, grace notes, ties,
trills, triplets and the fp accents. **Not printed, chosen as period practice** (in
`scripts/woodwind/oboe_mozart_k314.py`): the tempo (quarter = 120, easing into cadences), the
dynamics (a phrase arc; the part prints only fp), the trills' upper-note start and their turn where
none is written, short grace notes on the beat, the eighth-note appoggiatura taking half its note,
and the hairpins on the long notes: the entrance's held C6 a crescendo over its four bars, a messa
di voce on the tied G5 of bars 37-38 and on bar 88's E5, the phrase ends dying away, a crescendo up
to bar 83's D6, a two-note slur's second note a sigh, an unmarked long note a gentle messa di voce.

**How it is played** (the deep reed's player):
- Every note has a practised line of lip force and breath from soft to loud (`oboe_shell_phrase.py`,
  the maps `n7` on the tube `dn-e1`). A note's dynamic, and its change inside the note, moves along
  that line.
- The score's velocity becomes the dynamic by the share of the soft-to-loud range it had on the
  earlier oboe, with that oboe's ff at 0.8 of this one's scale (the loudest 3 dB are left out: those
  notes are 10-14 c flat).
- A slur moves the lips and the breath with the fingers. A leap takes its practised arrival; a slur
  up into C6 from a note shorter than 0.1 s (bar 42's grace) is tongued lightly.
- Every other note is tongued, on the beat, and stopped by the tongue: staccato sounds 45 % of the
  note, unmarked notes 80-88 %, a slur's last note 70 %. After a stop the fingers are set 20 ms
  before the tongue lets go; in a rest the breath is let down.
- D6 is fingered with the first finger lifted (L2 L3 R2 C): half-holed it sounds a G5 on this reed.
- Vibrato on the notes of 0.4 s and longer: the breath and the lip force pulsed together at 5.4 Hz
  with uneven cycles, sized per note from its map toward what Remley's preferred oboists measured
  (UNT 1996: 27-38 c and 2-3 dB peak to trough).

## Files

| File | Bars | What's in it |
|---|---|---|
| `k314_b32-47.wav` (+ `_take2`) | 32-47 | the solo's entrance: the trill, the run, C6 held four bars swelling with vibrato, the turn up to D6, then the first phrase |
| `k314_b39-47.wav` (+ `_take2`) | 39-47 | the first phrase alone |
| `k314_b82-90.wav` (+ `_take2`) | 82-90 | the second solo's climb: D6 in bars 83, 85 (twice) and 90 (fp), staccato triplets |
| `long_notes_vibrato.wav` | | G4, C5, E5, G5, C6 held 2 s each: plain, then with vibrato |

The two takes of each passage are two draws (the fingers' timing, the breath's noise, the vibrato's
cycles).

## Checked (`screen_passages.txt`, `screen_long.txt`: per note)

Notes of 0.12 s and longer within 15 c on 0.8 of their frames:

| Take | On pitch | The misses |
|---|---|---|
| b32-47 | 32 of 40 | bar 40's E5 +15 c; a short B4 in bar 43; the tongued 16ths E4, F4, D4 of bars 44-46 |
| b32-47 take 2 | 35 of 40 | the tongued 16ths of bars 44-45 |
| b39-47 | 25 of 32 | bar 40's E5 +15 c; the tongued 16ths of bars 44-46 |
| b39-47 take 2 | 24 of 32 | the same |
| b82-90 | 31 of 34 | two short notes (bar 82's D5, bar 83's F#5); bar 88's A4 |
| b82-90 take 2 | 32 of 34 | bar 82's D5; bar 88's A4 |

No held note is lost. Of the 452 shorter notes 451 have a frame on the note.

- **The tongued low 16ths start flat:** 13 c under at the tongue's release, 35 c under 50 ms later,
  on pitch after ~90 ms (bar 88's A4 to 63 c under). Open (double_reed/OPEN.md A13).
- The held C6 of bars 33-36 grows 6.6 dB and drifts from 9 c sharp to 13 c flat along it; its
  vibrato is 35 c and 2.1 dB peak to trough. On other notes the vibrato is 7-31 c and 0.6-1.7 dB:
  the level under a player's.
- Bar 90's D6 starts 10-20 c flat and comes up to pitch.
