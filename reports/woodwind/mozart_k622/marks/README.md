# K. 622 with the player's marks and the practised crossing (2026-12-14)

The user, on the break's and the marks' listening sets: "the listen files sound good, do any of these
articulations apply to our mozart clips? If so we should regenerate so I can hear them".

`listen/` has the six printed passages, each as it has been (`_before`) and with what applies
(`_marks`); seed 1, -20 LUFS, dry. `scripts/woodwind/clarinet_k622_marks.py`; ledger C-017 in
docs/woodwind/CLARINET_DEEP_REED_PLAN.md. **Heard (the user, 2026-12-14): "ya, this sounds good, let's
make these the rule".** The marks and the crossing are the K. 622 takes' way since (C-018): the takes in
the folder above are the `_marks` way; the `_before` files here are the takes as they were.

## What applies to these bars

| | Before | With the marks |
|---|---|---|
| A slur into another register | the fingers each at their own time | the practised crossing (the player's habits, `clarinet_player.PLAIN`) |
| A staccato dot | 45 % of the note | 55 % (fitted to the Philharmonia clarinettist) |
| An unmarked note | 80-88 % of the note in the Allegro and the Rondo, 92 % in the Adagio | his non legato: a 29 ms gap before the next note, whatever the length (a fast note keeps 80 %) |

So quarters and eighths are held longer (a quarter in the Allegro 88 % to 94 %, in the Adagio 92 % to
98 %), sixteenths are as they were, and the Adagio's short unmarked notes are a few ms shorter.

Unchanged: the notes, tempi, dynamics and hairpins, a slur's lifted last note (70 %), the Rondo's portato
(already Pamies-Vila's 37 ms), the grace notes, and the Adagio's trill (period practice: from the upper
note, accelerating; its 4.2-6.7 cycles a second bracket the recorded player's 5.75). Not printed in these
bars: accents, sforzando, forte-piano, flutter, staccatissimo. No slur here leaps down across the break
by a sixth or more, so the tongue's brush never plays.

## Per passage (`screen.json`; three seeds each)

| File | Passage | What changes | In tune, before / marks | Holes at slurs, before / marks |
|---|---|---|---|---|
| 1 | I 57-64, the first theme | 2 dots, 6 notes longer (+31 ms), 2 slurs across the break, 2 between the vents | 111 of 111 / 111 of 111 | 3 / 0 |
| 2 | I 134-140, Alberti figures and arpeggios | 1 note longer, 6 slurs across the break | 315 / 315 | 6 / 2 |
| 3 | II 1-8, the Adagio's theme | 6 notes longer (+97 ms), 4 slurs between the vents | 75 / 75 | 3 / 3, shorter |
| 4 | II 43-51, the descent and the leaps back | 20 lengths moved (a median -5 ms), 3 slurs between the vents | 165 / 165 | 0 / 0 |
| 5 | II 92-98, the Adagio's close | 6 notes longer (+77 ms), 4 slurs between the vents | 171 / 171 | 0 / 0 |
| 6 | III 0-8, the Rondo's theme | 1 dot, 11 notes longer (+11 ms), 4 slurs between the vents | 147 / 147 | 0 / 0 |

No audit fault in any take. The holes left with the marks: bar 139's G4 to C5 on two seeds of three
(13 dB for 11-21 ms; before 25 dB for about 55 ms) and the Adagio's C6 to D5 in bar 6 (13-15 dB for
7-16 ms; before 27 dB for about 100 ms).

Where the difference should be heard most: file 2 (bars 138-139's arpeggios across the break), file 3
(bar 6's C6 to D5, and the longer quarters), file 1 (bar 58's two dotted notes, bar 62's G4 to F5).
Files 4-6 change least.
