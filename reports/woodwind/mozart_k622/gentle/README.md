# K. 622 on today's clarinet without the tongue (2026-12-14)

The user: "a quick one from the clarinet concerto played lyrically, and the slow intro to the second
movement to show soft legato. Try to connect and start the notes very gently without tonguing."

**Since 2026-12-14 (C-018, the user on the practised crossing: "let's make these the rule") these takes
play the player's crossing at every slur into another register. The takes as first heard ("everything
sounds really good") are kept in `first_heard/`, and the Adagio's both ways in `../adagio_no_tongue/`
(the user: "I would still like to keep the non tongued mozart 2nd movement files somewhere").**

`scripts/woodwind/clarinet_k622_gentle.py` (`probe`, then `render`). The instrument is today's clarinet,
untouched; only the player differs, and only in that script. The scores, tempi and phrase arcs are
`clarinet_mozart_k622.py`'s (the A part played as written on the B flat clarinet).

## The files

Each is the dry radiated sound at -20 LUFS, with a `_plate` version; seed 1.

| File | What |
|---|---|
| `k622_II_b1-8_gentle.wav` | the Adagio's opening theme, p: three phrases, each begun and ended by the breath |
| `k622_I_b134-140_gentle.wav` | the quick one: the chalumeau's 16ths at quarter = 120, then arpeggios across the break, one breath |
| `k622_I_b57-64_gentle.wav` | the solo's first theme, p, with bar 63's run: five phrases, three of them after short rests |
| `k622_*_as_printed.wav` | the same passages as the K. 622 script plays them today (tongued where the part is not slurred), for comparison |

## The player

- The tongue never touches the reed.
- A phrase is the notes between two written rests. Inside it every note is joined to the next by the fingers
  alone; the printed slur breaks, dots and detached notes are all played legato.
- A phrase starts by the breath: the fingers are set 80 ms early, then the mouth pressure rises over 0.25 s to
  the note's own, with no overshoot. The breath starts ahead of the beat by the time that note at that dynamic
  takes to reach half its level (measured on single notes over three seeds: 290-590 ms here).
- Where the silence before a phrase is shorter than that, the start is the gentlest that fits: a 0.10 s rise
  blown 10 % over the note's pressure for a moment ("soft"), or 20 % ("quick").
- A phrase ends by the breath (the mouth pressure falling over the last 0.25 s; Pamies-Vila et al. 2018's
  technique II), its last note held 92 % of its value.
- A repeated note (the fingers can't mark it) is a 0.10 s dip of the breath ending on the beat, down to 0.93
  of the note's softest pressure.
- The rise times, the overshoots, the 80 ms, the 92 % and the dip are design values: no measurement of a
  clarinettist's breath attack is in hand.

## The screen (three seeds a passage; `screen.json`, `render.log`)

| | Notes in tune | Audit faults | Joins | Holes at joins |
|---|---|---|---|---|
| II 1-8 gentle | 25 of 25, each seed | 0 | 20 | 2 |
| I 134-140 gentle | 105 of 105, each seed | 0 | 104 | 5 |
| I 57-64 gentle | 37 of 37, each seed | 0 | 31 | 1 |

**With the crossing (2026-12-14, C-018; the takes in this folder now):** every note in tune on every seed
(501 of 501), no audit fault, and over the three seeds the holes are II 1-8 4 (C6 to D5 2-11 ms under
-12 dB, A5 to C5 13 ms once), I 134-140 3 (seed 1 only: G4 to B4 63 and 71 ms, the vent's; G4 to C5
11 ms), I 57-64 0. The table above and the notes below are the takes as first heard (`first_heard/`),
where the holes were read as the instrument's: C-013 showed they were the player's fingers.

- **The starts.** The plain breath start puts half level within 65 ms of the beat (one seed of bar 57's G5:
  115 ms late) and rises in 160-440 ms with under 1.5 dB of overshoot in the level. The "quick" starts (bar
  59's second F5, bar 60's C5) rise in 45-50 ms and overshoot 1-3 dB: these two are not gentle.
- **The repeated notes** dip 6-8 dB and come back.
- **The joins.** The median join's lowest point is 2 dB under the note before it. **Every hole is a slur
  across the break or a wide leap down in the clarion**, the same on every seed:
  - up from the throat's G4: to B4 14-24 dB down for 50-105 ms, to C5 15-29 dB for 27-66 ms, to F5 22-31 dB
    for 52-102 ms (I 138-140, I 62);
  - the Adagio's C6 to D5 27-28 dB for 100 ms (bar 6) and A5 to C5 19-23 dB for 49-59 ms (bar 7).
  The as-printed takes have the same holes where the part slurs (C6-D5, G4-C5, G4-F5). They are the
  instrument's, not this player's: the new register takes that long to speak (ledger C-003's slow clarion).
- The pitch check and the audit don't see these holes (the notes are in tune and whole once they speak).
- Today's clarinet at p is flat at the top (single notes: A5 -16 c, C6 -34 c).

## The probe (`probe.json`, `probe.log`): single notes, seven over the registers, three seeds

- A breath start with a 0.25 s rise and no overshoot, at p: half level 310-590 ms after the breath starts,
  rise (10-90 %) 50-205 ms; at mp 260-350 ms and 34-87 ms. Every start spoke on its note.
- 0.10 s with 10 % over: 140-340 ms to half level, the level over by 0.2-2.9 dB. With 20 %: 120-190 ms, over
  by 2.2-5.2 dB at p.
- At pp (velocity 0) the breath alone takes over 0.6 s and was not measured further.
- The dip to 0.93 of the softest pressure: 6-9 dB in the clarion, 8-15 dB in the chalumeau and throat; the
  level and the pitch are back 150 ms later on every note.

## Found on the way, fixed the same day

`clarinet_mozart_k622.with_dynamics` read the breath law outside `clarinet.air_reed()`, so below mf its
hairpins and arcs used the chalumeau's reed pressure in the table lookup: a swell from p to mf asked 42 % more
pressure on C5 where the clarinet's own law asks 20 %, and a diminuendo fell under the note's softest
breath. Fixed (the user: "yes, we can fix that and re render"); the `as_printed` takes here and every K. 622
take are re-rendered on the clarinet's own law (ledger C-006).
