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

Every file was opened and counted after download (parts, bars, notes, slurs, articulations,
dynamics). These are crowd transcriptions: much cleaner than OCR, but spot-check a passage
against a PDF of the edition before treating it as ground truth.
