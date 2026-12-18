# Scores

Machine-readable scores (compressed MusicXML, `.mxl`) used as test repertoire for the scored
instruments, in place of transcribing PDFs by hand. One file per movement, all parts in each.
`.mxl` is a zip holding `META-INF/container.xml` and the `.musicxml`; music21, MuseScore and
any notation program open it.

## Beethoven: Symphonies No. 6, 7 and 9

`beethoven/symphony_{6,7,9}/Beethoven_Op.{68,92,125}_<movement>.mxl`

- Source: the OpenScore Orchestra corpus as published in Mark Gotham's Hauptstimme repository,
  web: https://github.com/MarkGotham/Hauptstimme (files `data/Beethoven,_Ludwig_van/<work>/<n>/`,
  commit 9309b15c44b8e1e8c5ebce5b88173a16f72dd243, 2026-10-22). The `.mxl` files are byte for
  byte the repository's; its `.mscz` originals and derived CSVs were not copied.
- Licence: scores CC0 1.0 (public domain), transcribed by OpenScore volunteers from public-domain
  editions on IMSLP (the repository's README). The Hauptstimme annotations inside the files are
  CC BY-SA.
- Notes from the repository's `scores.tsv`: No. 7, movement 4 has its repeats written out.
  Our check found no articulation marks at all in No. 7, movement 4 (its slurs and dynamics are
  there): check its staccatos against a PDF before relying on them.

## Tchaikovsky: Symphony No. 6 "Pathetique", Op. 74

`tchaikovsky/symphony_6/Tchaikovsky_Op.74_<movement>.mxl`

- Source: the Symbolic Symphony Set (S3) of the MCTL symphony dataset, web:
  https://github.com/iis-mctl/mctl-symphony-dataset (`symbolic_symphony_set/tc<n>/sheet.xml`,
  commit f845a46314fc603259bbe9bdf773a7bb2d235295, 2024-11-16). We packed each uncompressed
  `sheet.xml` into an `.mxl` (content unchanged; 44 MB -> 1.6 MB).
- Licence: the dataset is MIT ("Copyright (c) 2024 Chia"). The files name their origin as a
  MuseScore user's transcription, web: http://musescore.com/user/19710/scores/7569779 (exported
  by MuseScore 4.3.2, 2024-10-01); the edition it was taken from isn't stated.
- The dataset re-staffed the score for its texture annotations: part names are lower-case ids,
  divisi strings are split into parts of their own (`violoncello1`, `violoncello2`, ...), and
  some winds share a staff (`oboe12`, `horn34`). Read a player's line from the right staff and
  voice.

## Tchaikovsky: The Nutcracker, Op. 71: Danse arabe (a future target piece)

`tchaikovsky/nutcracker/Nutcracker_Op.71_No.12_Divertissement_Jurgenson1892.pdf`

- A PDF scan, not MusicXML: no open-licence MusicXML of the Nutcracker was found (searched
  2026-12-08: OpenScore, IMSLP, the datasets above). It is the reference for typing in or
  checking the Danse arabe, until a clean digital source turns up.
- Source: IMSLP, The Nutcracker (ballet), Op. 71, the complete score split by number; file
  #03570, "Act 2, No.12. Divertissement" (63 pp, the score's pp. ~322-384), web:
  https://imslp.org/wiki/The_Nutcracker_(ballet),_Op.71_(Tchaikovsky,_Pyotr). Edition: Moscow,
  P. Jurgenson, n.d. [1892], plate 17668 (the first edition; reprinted by Broude Brothers, 1951).
- Licence: public domain (the 1892 edition; IMSLP's page lists it as public domain).
- The Danse arabe is No. 12b, "Le café: Danse arabe", Commodo (eighth = 144), 3/8, 102 bars,
  G minor, PDF pages 10-15 (printed pp. 331-336). Its scoring, read off the pages: 3 flutes,
  2 oboes, cor anglais (in F), 2 clarinets in Bb, bass clarinet in Bb, 2 bassoons, tambourine,
  strings (con sordini). No brass, timpani, celesta or harps.
- **Transcribed** (2026-12-08): `tchaikovsky/nutcracker/danse_arabe.ly`, all 102 bars, 17 parts,
  in the LilyPond subset `tutti.performance.score` reads; written pitch with `\transposition`
  for the transposing parts, a bar check at every barline. Made with the tools in
  `scripts/scores/` (docs/orchestration/SCORE_DIGITIZING.md); uncertain readings are marked
  `% ?` in the file. Placeholder-tone renders for checking by ear: `scripts/scores/ly_audio.py`
  (reports/scores/danse_arabe/, WAVs not tracked). Checked by the user's ear 2026-12-08 (the
  whole piece and the doubtful passages' excerpts): "sounds good".

## Tchaikovsky: Violin Concerto in D major, Op. 35 (a range demo for the violin)

`tchaikovsky/violin_concerto/mutopia/` (the whole score as LilyPond source; the solo violin is
`mvmt{1,2,3}/solo.ily` plus `mvmt1/cadenza.ily`, the orchestra one `.ily` per part, `parts/`
the part books, `tchai_op35.ly` the score's entry)

- Source: the Mutopia Project, piece 466, "Violin Concerto in D Major (All three movements)",
  Mutopia-2017/11/06-466, typeset in LilyPond 2.18.2 by Will Oram, web:
  https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=466 (zip
  `tchai_op35-lys.zip`, sha256 6d479850de1e091edc997493718d73610e53c6928c5f2cb464909dd97f2c53e3,
  downloaded 2026-12-09). The files are byte for byte the zip's.
- Edition: Eulenburg, 1920 (`header.ily`), so Tchaikovsky's text, not Auer's cut version.
- Licence: public domain ("placed in the Public Domain by the typesetter").
- The source uses `\relative` and English note names (`csharp`, `bflat`), `<< \\ >>` voices,
  `\markup` text and few bar checks, so it is not read directly: the solo part is **converted**
  (2026-12-09) by `scripts/scores/ly_relative.py` into `tchaikovsky/violin_concerto/solo_violin.ly`
  (variables `vnSoloI`, `vnSoloII`, `vnSoloIII`), the reader's subset with a bar check and the
  bar's number on every bar. Generated, never hand-edited: proofreading corrections go in the
  script's `CORRECTIONS`. Checked: every converted note's pitch and onset against Mutopia's own
  MIDI of the same source (0 differences in all three movements; graces, tremolos and tied
  continuations aside), every bar check on a barline, the range G3-E7 (`ly_check.py`); movement
  3 has 639 bars, the typesetter's own count. This proves the conversion, not the edition.
  Movement 1 is converted up to the cadenza (bar 211); the cadenza (unbarred) and the rest of
  the movement are not yet. One note is left out where two voices merge (mvmt1/solo.ily line
  285: the second voice's appoggiatura E). The tempo marks are the score's: the printed words,
  and the typesetter's metronome marks, hidden in print, which set only Mutopia's MIDI
  (provisional). Mutopia's MIDI files (`tchai_op35-mids.zip`) go in the ignored
  `cache/scores/sources/tchaikovsky_op35/` for the check. The edition's "0" is read as the open
  string on an open string's pitch, else as a natural harmonic (`\flageolet`: the finale's E7s
  at bars 392-393, two octaves over the open E).
- To proofread against a scan: III bar 398's artificial harmonic `<b' fis''\harmonic>` touches
  a fifth over the stopped note, where the same figure at bars 394 and 396 touches a fourth
  (`<b' e''\harmonic>`): probably a typo for `e''` (mvmt3/solo.ily line 415).
- Passages for the violin (bars of `solo_violin.ly`): II, the Canzonetta's theme, con sordino
  (12-34); I, the opening solo and the first theme (23-33), the short-long figures (34-38), the
  staccato crossings into double stops (107-118), the trills and slurred crossings (119-126),
  the chords before the cadenza (207-211); III, the opening's pizzicato and bowed chords (17-52),
  the repeated down bows and tremolo (164-195), the "bagpipe" episode with glissandi, octaves
  and artificial harmonics (352-399), the Molto meno mosso lament (416-458).
- The solo part's marks (counted 2026-12-09; movements I / cadenza / II / III): staccato
  882 / 24 / 28 / 251, slurs 682 / 93 / 91 / 251, tenuto 50 / 24 / 60 / 30, accents
  89 / 0 / 0 / 2, dynamics 45 / 3 / 13 / 79, hairpins 51 / 0 / 14 / 64, down bows
  14 / 13 / 0 / 41, trills 32 / 4 / 8 / 0, harmonics 0 / 2 / 0 / 23, glissandi 0 / 0 / 0 / 19;
  double stops throughout I and III; text marks include dolce, grazioso, con molto espress.,
  legato, con sordino (all of II), senza sordini, pizz., arco.
- Mutopia makes no claim of accuracy: proofread any passage before using it against a scan on
  IMSLP, web: https://imslp.org/wiki/Violin_Concerto,_Op.35_(Tchaikovsky,_Pyotr) (the Eulenburg
  score Mutopia used, Jurgenson's first edition, the Complete Collected Works urtext, and Kotek's
  manuscript copy of the solo part).

## Tchaikovsky: Serenade for Strings in C major, Op. 48 (the first piece in a room)

`tchaikovsky/serenade_strings/opening.ly`: movement I (Pezzo in forma di sonatina), the
introduction's first 15 bars (Andante non troppo), the five string parts.

- No machine-readable source was found (searched 2026-12-14: Mutopia, OpenScore, archive.org's
  IMSLP mirror), so it is **transcribed** from a PDF (2026-12-14) with the tools in
  `scripts/scores/` (docs/orchestration/SCORE_DIGITIZING.md).
- Source: IMSLP #957332, a full score typeset by Brandon Amaro, 2024 (70 pp; IMSLP lists it as
  dedicated to the public domain), web:
  https://imslp.org/wiki/Serenade_for_String_Orchestra,_Op.48_(Tchaikovsky,_Pyotr). The PDF
  (saved by the user) is in the ignored `cache/scores/sources/tchaikovsky_op48/amaro/`; bars
  1-15 are its page 4. Not proofread against Jurgenson's first edition (IMSLP #380582) or the
  Complete Collected Works (vol. 20, #788122): a modern typeset by one person.
- Read from zoomed crops; every filled head's staff step counted by `noteheads.py` (both
  systems, all five staves) and each bar's harmony checked part against part; `ly_check.py`: 5
  parts, 15 bars, 0 problems. Not checked by ear yet.
- Written as printed: divisi as chords, the double bass at written pitch (`\transposition c`).
  Three readings are listed at the top of the file (the cellos' and basses' 2/4 bars under
  6/8 written as duplets, bar 6's ff, bar 8's accents). The metronome mark (eighth = 126) is
  the typeset's.
- Played with one player a part (`scripts/rooms/serenade.py`): every divisi in these bars is a
  double stop one player can reach; the last bar's chords are three and four strings.
- `tchaikovsky/serenade_strings/opening.edits.ly`: how it is played, the session's sidecar of
  edits, read with the score. **Generated** by `scripts/rooms/serenade_edits.py` (never
  hand-edited) from the user's ear (2026-12-14): the violins' and the viola's notes swell in
  (a dotted quarter or longer from 4/7 of its level over 0.24 s, a quicker note quicker),
  their accents off but the piece's first; in all five parts the level breathes over each
  phrase and inside a held note (design). The printed dynamics are otherwise untouched (a
  softer return was played once and taken back by the user). Delete the sidecar to hear the
  score as printed.
- What follows bar 15, read from the same typeset (page 5) and not transcribed yet: bar 16 a
  2/4 bar, violin I's sixteenth run alone, mf with a crescendo; bars 17-21 the theme a third
  time, ff, slurred, without the basses (the cellos in tenor clef); f at bar 22; mf at bar
  28; dim. to p at bars 31-32; pp with a fermata at bars 35-36; Allegro moderato at bar 37.

Every file was opened and counted after download (parts, bars, notes, slurs, articulations,
dynamics). These are crowd transcriptions: much cleaner than OCR, but spot-check a passage
against a PDF of the edition before treating it as ground truth.

## Mozart: Clarinet Concerto in A, K. 622 (the clarinet with the strings in a room)

`mozart/k622/mutopia/` (the orchestral parts as LilyPond source: `Mvt{1,2,3}/<part>-<n>.ily`,
`Global.ily` the tempi and keys as macros, `Fonctions.ily` the edition's macros, `Score-<n>.ly`
the full scores' entries)

- Source: the Mutopia Project, piece 1635, "Clarinet concerto, KV 622", Mutopia-2009/06/03-1635,
  typeset by M. Leménager, "Orchestral parts only" (flutes, bassoons, horns, strings: no solo
  part), from Breitkopf & Härtel's Mozart edition (Leipzig 1877-1910, plate B.517), web:
  https://github.com/MutopiaProject/MutopiaProject/tree/master/ftp/MozartWA/KV622/MozartK622/MozartK622-lys
  (fetched 2026-12-16; the files byte for byte the repository's, `Midi-*.ly` not copied).
- Licence: CC0 1.0 (`Mutopia-Header.ly`: placed in the public domain by the typesetter).
- Relative pitches with Dutch note names, a part a movement, no bar numbers: not read directly.
  `scripts/scores/mozart_k622_adagio.py` reads it with `ly_relative.py`'s reader (the names made
  English first) and writes `mozart/k622/adagio_1-24.ly` (the Adagio's bars 1-24, the strings and
  the solo clarinet, the clarinet typed from the solo part, see that script) with its playing
  `adagio_1-24.edits.ly`. Generated, never hand-edited. Not checked against Mutopia's MIDI (not
  fetched): checked by every bar complete in every part and the parts' harmony against each other
  bar by bar (the solo's cadences on A and D, its notes in the strings' chords).

## Dvořák: Symphony No. 9 "From the New World", Op. 95, II. Largo (the brass chorale)

`dvorak/symphony_9/Dvorak_Op.95_2.mxl`

- Source: the Symbolic Symphony Set (S3) of the MCTL symphony dataset, as for Tchaikovsky's
  Sixth, web: https://github.com/iis-mctl/mctl-symphony-dataset
  (`symbolic_symphony_set/dv2/sheet.xml`, last changed in commit
  437adbb6db6ec7bf9210395c71bbeac0d5464146, 2024-10-04; fetched 2026-12-17). We packed the
  uncompressed `sheet.xml` into an `.mxl` (content unchanged; 2.9 MB -> 0.14 MB).
- Licence: the dataset is MIT ("Copyright (c) 2024 Chia"). The file names its origin as a
  MuseScore user's transcription, web: https://musescore.com/score/4602736 (exported by
  MuseScore 4.3.2, 2024-09-10); the edition it was taken from isn't stated.
- Part names are lower-case ids (`horn1`-`horn4`, `trumpet1`, `trombone1`-`trombone3`, `tuba`,
  `englishhorn`, ...), one staff a player. 127 bars, Largo, crotchet = 52.
- The target passage is bars 1-6: the chorale (clarinets, bassoons, four horns, two trumpets in
  E, three trombones, tuba; ppp swelling to an accented f in bar 4, a timpani stroke there),
  then the muted strings at ppp; the cor anglais solo starts in bar 7. Trombone 3 goes down to
  D2 and D flat 2, under the tenor trombone's E2 and over its pedals: the tuba doubles it at
  pitch.

## Holst: The Planets, Op. 32, I. Mars (a scan, not yet transcribed)

`holst/The Planets 1. Mars (full score) - Orchestra.pdf`

- The user's download (2026-12-17); its metadata names `Holst_-_THE_PLANETS_-_Suite_for_Large_
  Orchestra_-_Partitur.pdf`, made with PrimoPDF on 2007-10-12. 31 pages, 1-bit scans at about
  450 dpi, no text layer. The edition: Goodwin & Tabb, London, copyright 1921, printed by
  arrangement with Boosey & Hawkes, plate B. & H. 15970 (page 1).
- Licence: public domain (published 1921; Holst died 1934). Not checked against IMSLP's entry.
- Legible: a clean engraving; accidentals, dots, ties and hairpins read at 400 dpi. The tools in
  `scripts/scores/` find the staves and barlines (page 4: 28 staves, 7 bars), but
  `noteheads.py` misreads the half notes there (slurs and hairpins merge into them), so pitches
  must be read by eye. A first look (2026-12-17) counted the bars as page 1 bars 1-5, page 2
  6-11, page 3 12-17 (rehearsal I at bar 17), page 4 18-24, page 5 25-30; read off the pages,
  not checked against another edition.
- A typeset alternative exists: OpenScore's edition (CC0, MuseScore 2018, after the Boosey &
  Hawkes reprint; IMSLP #757891), web: https://musescore.com/openscore/scores/5271023. It blocks
  automated downloads.
