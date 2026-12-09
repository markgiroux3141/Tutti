# Digitizing a printed score

How a PDF score becomes a `.ly` file that `tutti.performance.score` reads, with the tools in
`scripts/scores/`. First used on the Nutcracker's Danse arabe (2026-12-08,
`data/scores/tchaikovsky/nutcracker/danse_arabe.ly`, 102 bars, 17 parts, about a day's work).

There is no optical music recognition (OMR) here. The eye reads rhythm, accidentals, slurs and
marks well, and it counts staff lines and ledger lines badly. So the tools do the counting and
the geometry, and the reading is done from zoomed crops. Every reading is checked three ways: by
the tools, by musical sense (parts in thirds, a figure handed down the winds, harmony against
the bass) and by ear.

Run the tools with the main checkout's venv (`.venv/Scripts/python.exe -I scripts/scores/...`);
they need numpy, scipy, Pillow, mido, pyloudnorm, and pymupdf (the `digitize` extra) for step 1.

## The steps

1. **Render the pages** (`pdf_pages.py`). Use `--sheet` for a contact sheet to find the piece,
   then `--pages 10-15 --dpi 400`. Work at 400 dpi: 200 dpi blurs ledger lines.
2. **Find the staves, systems and barlines** (`staff_layout.py PAGE --first-bar N`). It writes
   `_layout.png` (check it first) and per-system bar ranges. Crops for reading:
   `--system 2 --bars 53-56 --zoom 1.6` or `--staff 7-8 --bars 53-55 --zoom 3`. Orchestral
   scores are condensed (each system prints only the staves that play), so name each system's
   staves from the crop before reading it.
3. **Place the noteheads** (`noteheads.py PAGE --first-bar N --system 2 --clefs tenor,bass,...`).
   It lists each head's bar, x within the bar, staff step and letter name; the raw step is in
   brackets (`A3(+3.7)`). It does not apply the key signature or accidentals: read those from
   the crop. Watch for clef changes inside a system: re-run that staff with the new clef.
4. **Write the `.ly`**, one variable per part, absolute pitches, written pitch with
   `\transposition` (`bes` clarinet, `f` cor anglais, `bes,` bass clarinet, `c` double bass),
   key-signature flats written into the pitches, and `|` at every barline. Mark doubtful readings
   `% ?`. Keep `R4.*N` rests per section with a bar-range comment (`% 30-60`) so a miscount is
   easy to find.
5. **Check** (`ly_check.py SCORE.ly`). It checks bar lengths (every bar check), equal part
   lengths, and sounding ranges per instrument (`provisional: model knowledge`). `--bars a-b`
   lists the notes. It exits 1 on problems.
6. **Listen** (`ly_audio.py SCORE.ly --out OUT/stem [--bars a-b --parts ... --context]`). It
   plays placeholder timbres at -20 LUFS (WAV) and writes MIDI. Render the `% ?` passages as
   excerpts: the parts in question loud, the rest underneath (`--context`). An excerpt starts
   notes held in from before and keeps dynamics printed earlier.

## What the tools get wrong (and how it was caught)

- **Noteheads on ledger lines far from the staff read a step low.** At bar 76 the flutes'
  G6/D6 came out as F6/C6. Count those ledger lines by eye at zoom 4. The winds' falling
  figure then made sense: every voice moves from a chord of G, C and A to G minor.
- **False heads**: flags, the thick middle of slurs, italic dynamic letters, rests. A notehead
  must fill the oval inscribed in its box (`OVAL_MIN` 0.88). On 15 staves already read, that
  test dropped 25 false heads and no real one; at 0.92 it started dropping real heads. Some
  still pass: trust a head only where the crop shows one.
- **Double stops** (two heads, with a ledger line between) can read as three heads. Count the
  heads in the crop.
- **The staff finder** needed several fixes, each found on a page that broke it:
  - bracket groups mistaken for systems;
  - stems mistaken for barlines (a barline must now cross the gaps between staves);
  - skew;
  - beams lying along a staff line.
  The line finder now keeps rows by their longest stroke, not their darkness. Always check
  `_layout.png`, and the bar ranges against the printed bar numbers.
- **Engraving spacing is not proportional.** Settle rhythm by summing to the bar (`ly_check`)
  and by lining the part up against another staff of the same system. In bar 61, the cellos'
  8. + 16 + 8 interlocks with the second violins' 16th-rest pattern.

## Reader features this needed

`tutti/performance/score.py` (tested in `tests/performance/test_score_orchestral.py`):
- chords;
- tuplets, grace notes and `\repeat unfold`;
- dynamics, hairpins and text;
- string marks (the concerto): bow directions, glissando, open string, a trill's accidental,
  artificial harmonics `<a d'\harmonic>`;
- transposing parts;
- marks after a slur's close (`c8)_"dim."`);
- bar checks (`Movement.bar_errors`).

The user decided against music21, LilyPond and MuseScore as dependencies
(ORCHESTRATION_PLAN decision 1), so the subset grows as pieces need it.

## From a LilyPond edition instead of a PDF (Mutopia)

When a Mutopia edition exists there is nothing to read by eye: `scripts/scores/ly_relative.py`
converts its LilyPond (relative pitches, English note names, two voices on a staff, `\markup`)
into the subset above, with a bar check and the bar's number on every bar, timed against the
score's own tempo and time-signature map (`global.ily`). First used on the Tchaikovsky Violin
Concerto's solo part (2026-12-09, `data/scores/tchaikovsky/violin_concerto/solo_violin.ly`).

- **Check the conversion against the edition's own MIDI** (`--midi-dir`): Mutopia's MIDI comes
  from the same source, so every converted note's pitch and onset must be in it. On the concerto
  this caught LilyPond's rule for `\relative` after `<< \\ >>`: the next note counts from the
  last voice, not the first (an octave off otherwise). It proves the conversion, not the edition:
  proofread against a scan, and put corrections in the script's `CORRECTIONS` (the output is
  regenerated, never edited).
- **Where a passage merges two voices**, the second voice's notes that start with the first's
  become double stops; anything else is listed as left out.
- Then `ly_check.py` as for a PDF transcription.

## Not done

- No proofreading by a second reader. The user checked the Danse arabe by ear on 2026-12-08
  (the whole piece and the excerpts of the doubtful passages) and it sounded right.
- Ornaments, harmonics, pizzicato / arco, and divisi beyond chords are not modelled. Write them
  as text marks until a player uses them.
