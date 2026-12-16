# The score format: one standard for Tutti's scores

Drafted 2026-12-11 at the user's request, in the `strings-rust` worktree, before any score reading
is ported to Rust. It is the contract between the composition app (OR7, the mockups), the planners
(bowing, fingering, vibrato, timing) and the Rust player (`crates/tutti-strings/src/player/`).

**Status (2026-12-11): spec drafted; the user took the four recommendations the same day** (the
LilyPond subset plus our layer as the committed text, plan and tell, the Rust crate as the model
with Python reading it as JSON, the four bowed strings' vocabulary first). Step 2 is built:
`crates/tutti-score`, with both importers proven on the repertoire; see "Built" at the end.
**Kept separate (the user, 2026-12-11):** the score crate is never bound into `tutti_engines`.
Python reads it through the `tutti-score` command line; a small `tutti_score` extension module
with its own hash comes later only if something calls it in a hot loop. SR8 links the crate in
Rust directly. Score edits therefore never move the engine-hash caches.

What the user asked for:

- digitized classical pieces (by hand, with Claude: [SCORE_DIGITIZING.md](SCORE_DIGITIZING.md)) are
  imported with the score's articulations, marks and playing methods;
- where the score is silent, defaults fill in (the player's style);
- the user adds and changes what they want on top;
- a piece composed from scratch in the app saves in the same format, including playing methods a
  normal score can't show (string, bow place and contact, slides, vibrato shape, spiccato height,
  ...);
- an export gives a conventional score that holds only what standard notation can display.

It refines [ORCHESTRATION_PLAN.md](ORCHESTRATION_PLAN.md)'s OR0-OR1 (the model, the vocabulary, the
text form) and answers its open decisions 2, 3, 4 and 7 (the same four choices as below).

## The dialects it replaces

There are four ways of writing a score today, plus the glue that turns each into a take. The format
absorbs all of them: each one gets an importer, and none of them stays as a fifth format.

| dialect | where | what it carries | used by |
|---|---|---|---|
| LilyPond subset | `tutti/performance/score.py` (`read_lilypond` -> `Movement` -> `unfold` -> `Note`) | pitches, values, ties, slurs, tuplets, graces, chords, repeats; marks as strings (`staccato`, `dyn:pp`, `hairpin:<`, `text:...`, `trem:32`, `tempo:...`, `downbow`, `glissando`, `flageolet`, `harmonic` + `touch:N`); `\transposition`; bar checks | `data/scores/tchaikovsky/` (Danse arabe 17 parts, its vn/vc arrangement, the concerto's solo part), the flute's Mutopia files, `ly_check.py` / `ly_audio.py` |
| violin flags | `tutti/strings/violin/score.py` (`Piece` -> `schedule` -> `Schedule`) | per bar `(pitch, beats, stroke, flags)`; flags `.` `mart` `>` `t` `z` `+` `trem[:N]` `tr[:P[:N]]` `ftrem:P[:N]` `harm` `aharm` `pont` `tasto` `flaut` `spicc` `ric` `sul:X` `sord` `mvib` `nvib` `port` `noport` `clb` `clt` `snap` `hgliss:P` `gliss`; `dynamics` as (bar, beat, velocity); tempo, `rall`, `phrases`, `rubato`, `slides`, a recording's `timing` / `vibrato` | 15 scripts in `scripts/strings/`: the Méditation, Bach, Vivaldi, the Air, the concerto's passages, the ensembles, the four `*_articulations.py`, ... |
| woodwind tuples | each script (`clarinet_mozart_k622.py`, `oboe_mozart_k314.py`) | per bar `(pitch, 16ths, marks)`: `(` `)` `.` `p` (portato) `~` `g` `tr` / `tr0`, unprinted hairpins with a target velocity `<NN` `>NN` `<>NN`, `fp` | K. 622, K. 314 |
| MIDI takes | MIDI_TAKES_PLAN.md, `harp_mozart_k299.py` (mido) | notes, velocity, pedal, controllers: a performance, not a score | keyboards, the harp's K. 299 |

The glue, where the interpretation lives today:

- `scripts/strings/violin_tchaikovsky.py` `build()`: LilyPond -> violin flags. It holds a dynamics
  table (`VELOCITY`, provisional), `HAIRPIN_STEP`, `GRACE_S`, the trill's upper note from a typed
  `scale`, the dots policy (a dot too short for the staccato's stop is played détaché: the user's
  ear, 2026-12-09), "con sord." / "pizz." words to `sord` / `z`, `\open` to `sul:X`, and per passage
  `PASSAGES` (tempo, phrases, keys, the drone's string).
- `scripts/strings/violin_meditation.py` `play()`: `score.schedule` -> `bowing.divide_slurs` /
  `plan` -> `fingering.for_schedule` or `greedy` -> `vibrato_rules.plan` + `apply_marks` ->
  `score.dynamic_curve` -> `timing_rules` -> `perform(**kw)`. Module switches pick the styles
  (`VIBRATO_RULES`, `FINGERING`, `SLIDES`, `BOWING`, `TIMING_RULES`).
- The gesture side: `tutti/strings/player_spec.py` `request()` and Rust's `Request`
  (`crates/tutti-strings/src/player/perform/mod.rs`): a take in seconds (events, strokes, spans,
  trills, chords, `vibrato_notes`, `fingering`, `slides`, `bow_dirs`, ...).

So each script holds a different part of the interpretation, as constants. The format moves those
constants into named styles, and the per-piece choices into edits.

## The model

Three layers, as in ORCHESTRATION_PLAN.md:

```
file:   WRITTEN (the notation)  +  EDITS (the user's: corrections, pins, extended fields)
          |
          |  fill (styles)          defaults where the score is silent; written marks read
          v
        INTERPRETED             every field resolved, each with its provenance
          |
          |  plan (planners)        fingering, bowing, vibrato, timing: pins honoured, reasons
          v
        PLANNED                 + findings (what the player couldn't do as asked)
          |
          |  lower (per part)
          v
        Request  ->  Rust player  ->  Controls  ->  engine
```

**The file stores only the written layer and the edits.** Defaults and plans are derived, never
stored. A take is reproducible from (file, styles and their versions, planners and their versions,
seed), as every render is today. A changed style fills again, and a changed planner plans again.
"Accept the plan" in the app turns planned values into edits (pins), and only then are they stored.

### Piece

- `format`: `"tutti-score"` and its version (see "Versioning").
- `meta`: title, composer, work, movement; `source`: the edition (IMSLP number, plate, Mutopia id),
  how it was digitized (tools, date), and how it was checked (`ly_check`, by ear, against a scan).
  A transcription keeps its reading notes (`% ?`) as comments, and comments are kept as data (see
  "The text form").
- `measures` (global, shared by every part): printed bar number (0 = an upbeat), start (quarters
  from the start, rational), time signature, key signature, barline, repeat structure (a block
  played N times, its alternatives), rehearsal mark, tempo marks (words, metronome unit and bpm,
  and whether it is printed: Mutopia's typesetter hides some, `solo_violin.ly`'s "provisional"
  marks). The parts must agree on these (the reader checks them, as `ly_check.py` checks bar
  lengths). Not in version 1: different meters in different parts at once.
- `parts`: id (`vnI`), name, instrument (a manifest id: `violin`, `cello`, ...), transposition
  (written to sounding; it may change at a measure: A / B♭ clarinet), clef changes (printing
  only), voices, the player's style, and, later, a section (players and their seeds:
  STRING_SECTION_PLAN.md).
- `settings`: the planners' stance (open choice 2) and the score's default style.

### Voices and events

A part has one or more voices (two voices on one staff, divisi). A voice is a sequence of events
with their written durations. Positions are derived from the sequence, as LilyPond and MusicXML
derive them, so an inserted note moves the notes after it.

- **note:** written pitch as spelled (step, alteration, octave: `cis''` and `des''` print
  differently), written value (base, dots), tie to the next;
- **chord:** its written pitches, top first. How a chord is played (double stop, divisi,
  rolled) is interpretation;
- **rest**, **spacer**, **bar check**;
- **tuplet:** a container with its ratio (5:4, 3:2), so the written value stays as printed and the
  sounding length is scaled;
- **grace group:** acciaccatura, appoggiatura or plain grace, written values, no time of its own
  (the style gives it time).

Times are exact fractions of a quarter note (a rational of two integers; our own small type in
Rust, no dependency).

### Spans and marks

**Written spans:** slur, phrasing slur, hairpin (`<`, `>`, from or to niente), tuplet, trill line,
glissando line (note to note), ottava, text spans ("cresc. - - -"), and *technique passages*: a
word that holds until another word ends it ("con sord." ... "senza sord.", "pizz." ... "arco",
"sul pont." ... "ord.", "col legno" ... "arco", "molto vibrato" ... "ord."). A lexicon of words
reads the technique passages (see "Fill"), so the text stays exactly as printed.

**Interpretation spans** (edits or planned): the bow stroke (a slur by default, divided by the
bowing planner), the phrase (the timing rules' arcs), the breath group (winds), and a passage's
setting (slides on or off: `Piece.slides` today; a style changed for some bars).

**Point marks** hang either on a note (articulations, ornaments, bowings, fingerings, string
numbers, harmonics, fermata, breath) or on a *position* in the voice (dynamics, text, tempo,
rehearsal). Because a dynamic can sit under a rest or in the middle of a held note, it is placed by
position, not attached to a note: the LilyPond reader's `carry` passes a rest's dynamic on to the
next note today, and that becomes this.

### Addresses

An edit names its note by **`part[:voice] bar.n pitch`**:

- `vnI 14.1 bes'` is the first note of bar 14 in violin I, expected to be B♭4;
- `n` counts the voice's written notes and chords in the bar from 1, grace notes included and
  rests not; a tie's continuation in the next bar is counted (it is printed), and an edit on it
  applies to the note it continues;
- the pitch is a guard. If the note at that address is no longer that pitch (an edit to the written
  layer moved it), the edit is refused and reported. It is never silently applied to another note.

`with_marks` and the scripts' `--slide BAR:N` use the same addressing today. A range with a filter
addresses many notes at once: `vnSoloIII 368-375 d'` is every D4 in bars 368-375. This is the only
"rule" language in version 1. ORCHESTRATION_PLAN.md's `rule ... where ... => ...` comes later.

### Fields, layers and provenance

The **written layer** is the notation: everything a printed part can carry (the vocabulary below
marks which terms those are). The **extended layer** is how it is played: per note and per span
fields with values and units.

Every field of the interpreted score carries its provenance:

| provenance | what set it | stored in the file | example |
|---|---|---|---|
| `written` | the notation (the edition's, or the composer's when composing) | yes, as notation | the `-.` on a note |
| `default` | a style's rule, from nothing or by reading a written mark; records the style, its version, the rule, the mark it read | no (derived) | level 0.30, read from `\p` through `VELOCITY` |
| `edit` | the user: a correction, an arrangement change, a pin, an extended value; records an optional note (why) | yes | `string=D` on the drone |
| `planned` | a planner, inside the pins; records the planner, its version, the reason | no (derived; "accept" stores it as an edit) | finger 2, 3rd position, "stays in the hand" |

Precedence: an edit wins over the written layer as read by the style, which wins over a planner's
output, which wins over a style's constant. A planner never overrides an edit or a written
constraint (a pin): it plans the rest around them.

Edits come in two kinds:

- **Edits to the written layer** change what is printed: a correction to the edition (with its
  note: "bar 398, likely a typo"), or an arranger's change (the vn / vc arrangement's hairpins).
- **Edits to the interpretation** change how it is played and leave the print alone: a pin, a
  vibrato shape, "play this dot détaché", or "ignore this accent" (`-accent`, which suppresses a
  written mark's reading while the mark stays printed).

The app's "reset to default" deletes the edit.

### Pins and planners

The planners become note-based services (SR7's remainder):

```
plan(part, constraints, style, seed) -> { fields per note, reasons, findings }
```

- **Constraints** are written marks that fix a field (a string indication, `\open`, a printed
  fingering, `\downbow`), plus the edits on planner fields (pins). Both are hard constraints.
- **The planners** (strings):
  - fingering: string, finger, position, slides (`fingering.py`'s Viterbi with pinned states);
  - bowing: direction, slur division, hooks (`bowing.py`);
  - vibrato: per note rate, swing, rise (`vibrato_rules`);
  - timing: onsets and lengths (`timing_rules`; its random part from the seed);
  - dynamics: the level curve from the filled dynamics, the swell and the accents.
- **Reasons:** each planned field says why ("a crossing costs 0.5, the shift 1.1"; "a downbeat
  hooks down"). These are VIOLIN_COMPOSER.md's `why(plan, i)`; `places(m)` and `plan(notes, pins)`
  are the same services, so the composer sees what the render will do.
- **Findings:** a pin the planner can't honour (`string=E` under E4) is an error at its address. A
  costly pin is a finding with its cost and the planner's alternative. A term the instrument
  doesn't play yet is kept, played by its fallback, and reported.
- **The stance** decides what happens when the score is silent: plan and tell, plan silently, or
  ask (open choice 2). It is a setting per score, overridable per planner.

### Fill: the defaults step

This step takes the score and the styles and gives the interpreted score: every field except the
planners' is resolved, each with its provenance. It runs no planner and makes no sound. Each
sub-step replaces a piece of today's glue (its source in brackets):

1. Unfold the repeats (which are taken: an edit, default all), merge ties, give grace notes their
   time (before the beat, `GRACE_S` from the note before: `violin_tchaikovsky.py`).
2. Turn written pitch into sounding pitch through the transposition (`Movement.transposition`).
3. Read the technique passages from words through the lexicon ("con sord." to "senza sord.",
   "pizz." to "arco", "sul pont." / "sul tasto" / "flautando" to "ord.", "col legno" (battuto
   unless "tratto"), "molto vibrato" / "senza vibrato") (`build()`'s `sord` / `pizz` flags).
4. Dynamics to a level: the style's table for `ppppp` ... `ffff`, `fp`, `sf`, `sfz`, niente; a
   hairpin ramps to the next dynamic or by `HAIRPIN_STEP`; "cresc." / "dim." words as hairpins; the
   first level when none is printed; an accent's bump (`ACCENT_VEL`, `ACCENT_S`); tenuto's +0.05
   (`build()` / `dynamics()`, `score.dynamic_curve`).
5. Marks to strokes: a dot to staccato, or détaché when the note is shorter than the staccato's stop
   (`short_dot_s`, the user's ear); marcato to martelé; dots under a slur to portato; "spicc." /
   "ric." words to spiccato / ricochet (`build()`'s mapping).
6. A trill's upper note from the key signature and the trill's accidental (`trill_aux`; the key
   is now kept from `\key`, so no `scale` is typed by hand).
7. Tremolo strokes to a measured rate (`c8:32` is 8 strokes a quarter, `build()`'s `trem:N`);
   a tremolo marked unmeasured (an edit, or the style's reading of three slashes on a long note)
   as fast as the player strokes (`TREMOLO_RATE`).
8. Chords: a double stop on a soloist's part, divisi on a section's (the part's kind), rolled for
   three or four notes (`ROLL_S`).
9. Tempo: the metronome mark where one is printed (or hidden), else the style's word table
   (provisional, model knowledge, as `PASSAGES`' tempi are).
10. `\open` and string indications to string pins (`sul:X`).

**Styles** are named, versioned and sourced data: `config/styles/<family>/<name>.json`, each value
with its source. The first one, `strings.default`, collects today's constants with their sources:

- `VELOCITY`, `HAIRPIN_STEP`, `GRACE_S`, `ACCENT_VEL`, `ACCENT_S` (all provisional);
- the dots policy (the user's ear);
- the fingering style (`config/strings/violin/fingering.json`), vibrato rules (`elman_1919`,
  `urmp_cellists`), timing rules (`elman_1919`), and slides `style`.

A part names its style, and a passage may change it (an edit span).

### Lower: the contract with the Rust player

For each part, the planned score becomes a `Request`. The timing planner turns positions into
seconds.

| `Request` field | from |
|---|---|
| `events` (t, midi, on, vel) | notes' sounding pitch, planned onsets and ends, level at the onset; chords note by note |
| `strokes` | bow-stroke spans (slurs as divided by the bowing planner) |
| `articulations` (t0, t1, kind) | stroke `staccato` / `martele` / `spiccato` / `ricochet`, `accent`, contact `ponticello` / `tasto` / `flautando`, harmonic `natural` / `artificial`, `sul_X` |
| `pizz`, `lh_pizz`, `snap`, `battuto`, `tratto` | the stroke field's plucked and wood values, merged into spans as `pizz_spans` / `mark_spans` do |
| `tremolo` (t0, t1, rate or None) | the tremolo field |
| `trills` | trill (auxiliary, rate, upper or main start), fingered tremolo |
| `chords` | chord fields, double-stopped or rolled |
| `gliss`, `hgliss` | glissando lines, harmonic glissandos |
| `fingering`, `slides` | the fingering planner's places and slides, pins included |
| `bow_dirs` | the bowing planner's directions, pins included |
| `vibrato_notes` | the vibrato planner's rate, swing and rise per note, with the `molto` / `non` marks applied |
| `dynamic` (per sample) | the dynamics planner's curve |
| the take's mute, tratto splice | con sordino and col legno tratto passages (`muted_spans`) |

The `Request` is a lowering target, not part of the format: it may change without a format
version, and the lowering is tested against it.

### The vocabulary

A term has:

- an id (`stroke.spiccato`, `string`, `vib_hz`);
- where it applies (note, span, part);
- a value type and unit (SI, the unit in the name: `slide_s`, `vib_cents`, `contact_beta`);
- what it means physically;
- its written form, if notation has one;
- its print form, which decides whether it is printable.

Terms are added and never renamed; a replaced term stays as a deprecated alias. The bowed strings'
terms, against today's forms ("built": the Rust player plays it; "partly": a part of it):

| term | written form (LilyPond subset) | violin flag today | lowers to | built | prints as |
|---|---|---|---|---|---|
| slur / bow stroke | `( )` | stroke number | `strokes` | built | slur |
| staccato | `-.` | `.` | `staccato` | built | dot |
| dot read détaché (style) | `-.` on a short note | dot dropped | `strokes` | built | dot |
| accent | `->` | `>` | `accent` + level | built | `>` |
| tenuto | `--` | `t` | level | built | `-` |
| marcato as martelé | `-^` | `mart` | `martele` | built (mapping provisional) | `^` |
| staccatissimo | `-!` | none | none yet | kept, reported | wedge |
| portato / louré | `-_`, dots under a slur | `.` in a slur | `strokes` + `staccato` | built | dots under a slur |
| spiccato | "spicc." | `spicc` | `spiccato` | built | "spicc." |
| `spicc_height_m` | none | none (`SPICC_LAND_SCALE` a study switch) | none yet | not built | none |
| ricochet | "ric." | `ric` | `ricochet` | built | "ric." |
| bowed tremolo | `c8:32` | `trem`, `trem:N` | `tremolo` | built | slashes |
| `trem_hz` | none | none | `tremolo` rate | built | none |
| trill | `\trill`, `\trillflat` / `sharp` / `natural` | `tr:P[:N]` | `trills` | built | "tr" + accidental |
| fingered tremolo | none in the subset | `ftrem:P[:N]` | `trills` | built | two-note slashes |
| glissando | `\glissando` | `gliss` | `gliss` | built | line |
| slide (`none` / `plain` / `port` / `B` / `L`), `slide_s` | none | `port` / `noport` | `slides` + `fingering` | partly (one kind) | `port`: line + finger; the rest none |
| natural harmonic | `\flageolet` | `harm` | `harmonic` | built | `o` |
| artificial harmonic | `<a d'\harmonic>` | `aharm` | `artificial` | built (a fourth touched) | diamond head |
| harmonic glissando | none | `hgliss:P` | `hgliss` | built | line + diamonds |
| pizzicato / arco | "pizz." / "arco" | `z` | `pizz` | built | words |
| left-hand pizzicato | none in the subset | `+` | `lh_pizz` | built | `+` |
| snap pizzicato | none in the subset | `snap` | `snap` | built | the snap sign |
| col legno battuto / tratto | "col legno" (+ "tratto") | `clb` / `clt` | `battuto` / the take's tratto | built | words |
| contact: ponticello / tasto / flautando / ord. | words | `pont` / `tasto` / `flaut` | articulations | built | words |
| `contact_beta` | none | none (`TREMOLO_BETA`, `SPICC_BETA` constants) | none yet | not built | none |
| string | `\open`; "sul G"; roman numerals | `sul:G` | `sul_G` / `fingering` | built | "sul G" / numeral |
| finger, position | a fingering digit (not in the subset yet) | none | `fingering` | built (planner) | digit / numeral |
| bow direction | `\downbow` / `\upbow` | none (not read today) | `bow_dirs` | built (planner) | ⊓ / V |
| `bow_at` (0 frog .. 1 tip) | "at the point", "au talon" | none | none yet | not built (the bow's place is fixed: VIOLIN_PLAN.md) | words |
| con / senza sordino | words | `sord` | the take's mute | built | words |
| vibrato `molto` / `non` | "molto vib." / "senza vib." | `mvib` / `nvib` | `vibrato_notes` | built | words |
| `vib_hz`, `vib_cents`, `vib_rise_s` | none | `Piece.vibrato` (a recording's) | `vibrato_notes` | built | none |
| `vib_shape` (the vibrato's depth through the note against the player's own: `SHARE:X` points, the share of the note 0-1 and the depth 0-2, straight between, held to the note's ends: `"0.3:0 0.7:1"` still then grown in; `vocab::shape_of`; 2026-12-12, the composer app) | none | none | `vibrato_shapes` | built | none |
| `vib_rate_shape` (the vibrato's rate through the note, x the note's own: `SHARE:X` points, X 0.75-1.35 (the measured molto is x 1.32); `"0:0.8 1:1.2"` quickening) | none | none | `vibrato_rate_shapes` | built | none |
| `bow_place_shape` (the bow's place through the note: `SHARE:X` points, X from -1 sul ponticello through 0 the note's own to 1 sul tasto; held to the next note, which returns to its own) | none | none | `bow_place_shapes` | built | none |
| `bow_press_shape` (the bow's pressure through the note: `SHARE:X` points, X from -1 flautando's light fast bow through 0 the note's own to 1 as far the other way; held to the next note) | none | none | `bow_press_shapes` | built | none |
| `trem_rate_shape` (a bowed tremolo's rate through the note, x its own: `SHARE:X` points, X 0.3-1.1 (Moelants's 3.5-15 strokes a second against the players' 11.7-13.6)) | none | none | `tremolo_rate_shapes` | built | none |
| chord as double stop / divisi / rolled | `<g d'>` | `"Bb5/Db6"` | `chords` | built (double stop, rolled) | chord; "div." |
| dynamics, hairpins, niente | `\p`, `\<`, `\>`, `\!` | `dynamics` breakpoints | `dynamic` | built | as written |
| `level` (0-1) | none | velocity breakpoints | `dynamic` | built | none |
| grace notes | `\grace`, `\appoggiatura`, `\acciaccatura` | written out | events | built (`GRACE_S`) | small notes |
| `on_s`, `end_s` (a recording's seconds) | none | `Piece.timing` | events | built | none |
| `on_ms`, `len` (share of the written value) | none | none | events | not built | none |
| fermata, breath, caesura | `\fermata`, `\breathe` | none | timing (later) | kept, reported | as written |
| `phrase=LAST_BAR` at a bar (`368@0 phrase=375`) | none | `Piece.phrases` | timing rules | built | none (a phrasing slur prints) |
| `section="NAME:LAST_BAR"` at a bar | none | `Piece.sections` | the analysis | built | none |
| `slide=auto` over a passage (`@span{ slide=auto }`) | none | `Piece.slides` "on" | `slides` | built | none |
| `first_bar` (the header's part line) | the first bar's number | an excerpt's bar numbers | addresses | built | the bar number |

The woodwinds, brass and harp add their own terms (tongue syllables, breath groups, key paths,
valves, pedals: COMPOSER_SCOPE.md) when their players read the format (open choice 4).

**The woodwinds (2026-12-15, the clarinet in the session: docs/woodwind/WINDS_RUST_PLAN.md WR4).**
The written marks above are read by a wind's own lowering
(`crates/tutti-session/src/lower_wind.rs`) to its player's marks, with two terms of the
woodwinds' own (the user's call: a term, not a reuse of a strings' one):

| term | written form | lowers to (`clarinet_player`'s marks) | built | prints as |
|---|---|---|---|---|
| staccato / staccatissimo / tenuto | `-.` / `-!` / `--` | `stacc` / `stmo` / `ten` | built | as written |
| accent, marcato | `->`, `-^` | `acc` (the style's `marcato`) | built | as written |
| sfz, sf, fz, rfz / fp, sfp | `\sfz` ... / `\fp` | `sfz` / `fp` | built | as written |
| portato, dots under a slur | `-_`, `-.` in a slur | `leg`, the tongued slur | built | as written |
| an unmarked note (the style's `unmarked`) | none | `nonleg`, the fitted non legato (K. 622's rule, the user's call) | built | none |
| trill | `\trill` (+ accidental) | `tr` / `trN` to the key's note | built | "tr" |
| grace notes | `\grace`, `\acciaccatura`, `\appoggiatura` | on the beat, `grace_s` each, slurred in | built | small notes |
| hairpins, level points inside a note | `\<`, `\>`, `level` | the note's `shape` | built | as written |
| `tongue` (note) | "flz." / "flatt." / "flutter" (`flz`; "ord." ends it), the rest unprinted | `tongued` (the default), `breath` (a breath start), `leg` (the tongued slur), `flz` | built | "flz." / none |
| `release` (note) | none | `tongue` (the default), `taper` (the breath let go) | built | none |
| chords | `<c e g>` | the top note, reported | partly | chord |
| fermata, glissando, ornaments, `\breathe`, arpeggio, `\flageolet`, stopped | as written | none | kept, reported | as written |

A wind's manifest has no `strings` and its family is `woodwind`
(`config/woodwind/clarinet/manifest.json`, written by `scripts/scores/wind_manifests.py`); its
style is `config/styles/woodwind/clarinet.json` (the levels on the clarinet's velocity scale,
`grace_s`, `unmarked`; the fill's strings-only steps, the détaché of short dots and the
`stroke` rule, run only for `family` "strings").

### Capability manifests

Each instrument has a manifest, `config/<family>/<instrument>/manifest.json`. It says which
vocabulary terms the instrument plays, and within what bounds:

```json
{
  "instrument": "violin",
  "vocabulary": "tutti-score 1.0",
  "strings": [{"name": "G", "open_midi": 55}, {"name": "D", "open_midi": 62},
              {"name": "A", "open_midi": 69}, {"name": "E", "open_midi": 76}],
  "terms": {
    "stroke.spiccato": {"status": "built"},
    "slide": {"status": "partly", "values": ["none", "plain", "port"],
              "fallback": {"B": "port", "L": "port"}},
    "spicc_height_m": {"status": "not_built", "fallback": "ignored"},
    "vib_hz": {"status": "built", "range": [3.0, 9.0],
               "source": "illustrative: the range here is not yet measured"}
  }
}
```

- The open strings, ranges and hand table come from `config/strings/<i>/player.json`, the frozen
  profile, so the manifest and the player can't disagree. The bounds come from the technique chart
  (OR5) when it exists. Until then each bound carries a `provisional:` source, or is left out.
- **It bounds the extended layer.** An extended term on a part must be in that part's manifest; a
  value must be within its range. A term not built is kept, played by its fallback, and reported.
  A term absent from the manifest is an error. A written mark is always kept (it prints), and when
  its instrument doesn't read it, that is reported.
- **It answers the composer's queries:** the app asks the instrument's services (`places`, `plan`,
  `why`), not the manifest; the manifest says which questions an instrument can answer.

### Versioning

- `format = "tutti-score 1.0"`, major.minor. A minor adds optional fields or vocabulary terms (an
  older reader refuses a file using a term it doesn't know, and names the term). A major changes
  meaning: the crate carries a migration from every earlier major, tested on a fixture of each.
- Unknown fields are refused, except under an `x-` prefix (experiments), which is kept and ignored.
- Styles and planners carry their own versions (a content hash, as the caches key on source
  today). The interpreted and planned scores record them, so a render says exactly what filled it.

### Printable: the export's subset

The printable projection keeps:

- the written layer, including the written edits (corrections, arrangements);
- the edits whose term has a print form ("sul D", a finger digit, ⊓ / V, "molto vib.", "spicc.").

Optionally, as a "player's edition", it keeps the planned fingerings and bowings too.

It drops whatever has no print form:

- numbers (`level`, `vib_hz`, `contact_beta`, `slide_s`, `on_ms`, `len`, `spicc_height_m`);
- planned fields, unless asked for;
- style defaults.

It is a function `print(score) -> score` in the model:

- applying it twice gives the same as once;
- its output has no extended fields;
- it reports what it dropped, per address (what the conventional score loses).

Writing it as LilyPond or MusicXML is OR6 / OR9's work, later. If the text form is the LilyPond
subset (open choice 1), the LilyPond writer is the formatter with the extended layer left out.

## The text form

The model above is the format; its JSON (serde) is how the app, the planners, the Python
experiments and the tests exchange it, exactly, in every option. The open question is which form
is committed to the repo, written by Claude while digitizing, and diffed (open choice 1). The
recommended one:

**The written layer in today's LilyPond subset, the extended layer in our own syntax.** Every
existing `.ly` in `data/scores/` is then already a valid score: for the first dialect, the importer
is the reader itself.

- **Piece header:** a `\tutti { }` block: `format`, `title`, `source`, and one `part` line per
  part (`part vnI violin style strings.default`).
- **Global music:** a `global = { }` block for the time, key, tempo and rehearsal marks (Mutopia's
  `global.ily` idiom). Parts that repeat them, as the Danse arabe's do, are read and checked
  against each other.
- **Inline edits:** after a note's marks, `@{ key=value ... }`: `d''8-.@{string=D}`.
- **Span edits:** `@span{ key=value } { ...notes... }`.
- **Edits addressed from outside the music:** an `\edits part { bar.n pitch key=value ... }`
  block, in the same file or a sidecar `<name>.edits.ly`. A generated transcription
  (`solo_violin.ly`, regenerated by `ly_relative.py`, "never edited") takes its edits from a
  sidecar.
- **Comments** (`%`) are kept, attached to the next event or the bar, so the formatter round-trips
  a transcription's reading notes.
- **The formatter** writes one canonical layout: one bar check per bar, bar numbers in comments
  every line, and edits where they were (inline, or in a block).

## Examples

The numbers in the examples' extended fields are illustrations of the syntax, not values for
the instruments.

### 1. The Danse arabe (a digitized edition, and an arrangement on it)

`danse_arabe.ly`'s violin I, bars 13-17, as it is today (unchanged: it is already a score):

```lilypond
vnI = {
  \clef treble \key g \minor \time 3/8 \tempo "Commodo" 8 = 144
  R4.*6 |
  R4.*6 | R4.^"con sord." | bes'4\p^"molto espress."( c''8 |      % 1-14
  d''8) d''4( | d''8. c''16 d''8 | c''8) bes'4->_"più f" | ...     % 15-17
```

plus the piece's header:

```lilypond
\tutti {
  format = "tutti-score 1.0"
  title = "The Nutcracker, Op. 71, No. 12b, Danse arabe"
  source = "Jurgenson [1892], plate 17668, IMSLP #03570; transcribed 2026-12-08 (SCORE_DIGITIZING.md), checked by ear"
  part vnI violin section style strings.default
  part vc  cello  section style strings.default
}
```

Filled, the first note of bar 14 (`vnI 14.1 bes'`):

| field | value | provenance |
|---|---|---|
| sounding pitch | B♭4 (MIDI 70) | written |
| mute | on (from bar 13's "con sord.") | default: the lexicon, reading the written word |
| level | `VELOCITY["p"]` | default: `strings.default`, rule `dynamic_levels`, read `\p` |
| stroke | legato (in a slur), starts the stroke | written (the slur) |
| expression | "molto espress." kept as text | written (no lexicon entry yet: reported) |
| string, finger, bow direction, vibrato, onset | | planned (the planners' reasons) |

The vn / vc arrangement (`danse_arabe_vn_vc.ly`) writes its choices into the notes today: Cl I's
sigh `g'4->\p( e'8)` (B♭ clarinet) becomes violin I's `f'4\pppp\<^"dolente, molto vibrato"(
d'8\p\>)`, with `\pppp` as "niente's stand-in" and the accent dropped. An arrangement is a new
written layer, so it writes its notes as they should print (the accent gone from the music, not
suppressed). Edits are for interpreting a layer that stays as printed, for example the user's on
the arrangement later:

```lilypond
f'4\<^"dolente, molto vibrato"( d'8\p\>) |                      % 5, Cl I at sounding pitch, its accent dropped

\edits vnI {
  5.1 f'  dyn=niente   % the user (2026-12-08): "from nothing"
}
```

- `-accent` on someone else's edition keeps the accent printed and stops the style reading it.
- `dyn=niente` is a vocabulary term ("dal niente" prints as a circled hairpin start). It replaces
  the `\pppp` stand-in, so the level the style gives niente is decided once, in the style, not per
  file.
- `strings.default` has no level for `niente` or `ppppp` yet: fill reports them and holds the
  level (the Danse arabe's `\ppppp` is reported today). `pppp` is the bowed strings' softest
  step since 2026-12-14 (0.05; `ppp` 0.12, `fff` 0.95: docs/strings/BOWING_RANGE_PLAN.md
  "Adopted"), so the Danse arabe's `\pppp` now plays there.
- The "molto vibrato" words fill `vib=molto` for the passage through the lexicon.

### 2. Tchaikovsky's concerto, the bagpipe (bars 368-369)

`solo_violin.ly`, as generated (unchanged):

```lilypond
\tempo "Tempo I." 4 = 155 b16 ( d'16 ) g'16 -. d''16 -. <c''! e''>16 -. d'16 -. <c'' e''>16 -. d'16 -. |  % 368
<c'' e''>16 d'16 -. d'16 -. <c'' e''>16 -. <b' d''>16 -. d'16 -. <a' c''>16 -. d'16 -. |  % 369
```

Its sidecar `solo_violin.edits.ly` holds what `PASSAGES["bagpipe"]` holds today, as edits with
their sources:

```lilypond
\edits vnSoloIII {
  368      tempo=hidden           % the 155 is Mutopia's typesetter's, not printed (provisional)
  368@0    phrase=375             % the phrases, read from the melody (provisional)
  376@0    phrase=383
  384@0    phrase=392
  368-375  d'  string=D           % the bagpipe's drone on the open D (provisional: model knowledge; no string printed)
}
```

What fills by itself, with no edit:

- `\key g \major` gives the trill's upper notes and the timing rules' key, which `PASSAGES` types
  by hand today (`scale`, `keys`);
- the chords are double stops (a soloist's part);
- the 16ths with dots at 155 to the quarter are shorter than the staccato's stop, so the style reads
  them détaché (default: `strings.default`, rule `short_dots`, the user's ear 2026-12-09).

`--dots spicc` becomes one edit, `368-375 stroke=spiccato`.

### 3. A phrase composed from scratch

```lilypond
\tutti {
  format = "tutti-score 1.0"
  title = "Test phrase"
  part vn violin solo style strings.default
}

vn = {
  \clef treble \key d \major \time 4/4 \tempo 4 = 72
  @span{ string=A } { a'4\mp( d''8 e'' fis''4) }
    a''4\downbow@{ slide=L slide_s=0.12 vib_hz=5.8 vib_cents=18 vib_rise_s=0.3 } |  % 1
  @span{ stroke=spiccato spicc_height_m=0.01 } { b''8\mf a'' g'' fis'' }
    e''2\>@{ contact_beta=0.06 bow_at=0.8 } |                                        % 2
  d''1\!\p |                                                                        % 3
}
```

The manifest check reports:

- `slide=L` is not built: the fallback is `port`;
- `spicc_height_m` and `bow_at` are not built: they are kept and ignored;
- `contact_beta` is not built: kept and ignored.

The rest is pinned or planned. The printable projection keeps the notes, slurs, dynamics and
hairpins, `\downbow`, "sul A" over bar 1 (the span's string pin), and "spicc." over bar 2. It drops
the slide's kind and time, the vibrato's numbers, the spiccato's height, the contact point and the
bow's place, and lists them per address.

For comparison, OR1's draft syntax (open choice 1, option b) for bar 1:

```
vn:  | mf [string=A  (a4/4 d5/8 e5 f#5/4)]  a5/4@slide=L@slide_s=0.12@vib_hz=5.8 bow:down
```

and the JSON the app and planners exchange (any option), for one note, filled and planned:

```json
{"at": "vn 1.5 a''", "pitch": {"step": "A", "alter": 0, "octave": 5}, "onset_q": "3", "beats": "1",
 "fields": {
   "string":   {"value": "A",   "from": {"edit": {"span": "vn 1.1-1.4"}}},
   "slide":    {"value": "port", "from": {"edit": {"asked": "L", "fallback": true}}},
   "level":    {"value": 0.40,  "from": {"default": {"style": "strings.default", "version": "…", "rule": "dynamic_levels", "read": "mp"}}},
   "finger":   {"value": 3,     "from": {"planned": {"planner": "fingering", "version": "…", "why": "…"}}}
 }}
```

## The other dialects, mapped

- **The violin flags** (`score.Piece`): an importer reads each script's `Piece` in Python, writes
  the score file plus its edits, and is checked by filling and lowering the file and comparing
  with `score.schedule(piece)`: the same events, strokes, tremolo, trills, articulations, chords,
  slides and vibrato marks.
  - The flags map term by term (the vocabulary table).
  - `Piece.dynamics` velocity breakpoints become `level` edits (they are already numbers, not
    printed dynamics).
  - `tempo_bpm`, `rall`, `phrases`, `rubato`, `swell_vel` and `slides` become edits on the
    piece and its spans.
  - A recording's `timing` and `vibrato` become per-note `on_ms` / `len` and `vib_*` edits,
    sourced to the recording ("a reference, never a template": they stay edits of one take, never
    a style).
- **The woodwind tuples:**
  - `(` `)` `.` `~` `g` map to the written layer;
  - `p` (portato) is dots under a slur;
  - `tr` is a trill with a Nachschlag, `tr0` one ending into a written turn (a trill field
    `ending`);
  - the unprinted hairpins with targets (`<NN`, `>NN`, `<>NN`) are hairpin edits with `level`
    targets;
  - `fp` is written.

  The tongue syllables and breath groups arrive with the woodwinds' vocabulary (open choice 4).
- **MIDI takes:** a part whose notes are quantized to the written grid, with each note's exact
  `on_ms`, `len` and `level` as edits, so the take plays exactly and the print is a readable part.
  The pedal and the controllers become span fields of the keyboard's vocabulary (later).

## What gets built after the calls (the user's step 2)

- **A crate, `crates/tutti-score`:** the model, serde JSON, the text form's parser (with line and
  column errors) and formatter, `fill`, `print`, the manifest check, addresses. Its only
  dependency is serde. It plays nothing, and no render calls it.
- **The Python side:** a thin reader `tutti/score/` that runs the crate's command line (JSON out)
  and builds dataclasses from that JSON, for experiments. Not a binding in `tutti-py` (the user's
  call, 2026-12-11: kept separate; see Status).
- **Tests:**
  - round trips: text -> model -> text is the formatter's fixed point, and model -> JSON -> model
    is exact;
  - every `.ly` in `data/scores/` parsed, compared event for event with
    `tutti.performance.score`;
  - the violin flags' scripts imported and lowered, compared with `score.schedule`;
  - `print`'s three properties;
  - each manifest naming only vocabulary terms.
- **What moves:** no take, no render, no default, no cache. `tutti-score` is not in
  `tutti_engines` nor in `engines.source_hash()`'s crates, so the four caches keyed on it
  (`cello_tone.py`, `bass_tone.py`, `viola_tone.py`, `violin_radiation_fit.py`) stay put.

Then STRINGS_RUST_PLAN.md: SR7's remainder becomes the planners as note-based services with pins
and reasons, and SR8 the Rust-only render reading this format.

## The open choices (the user's)

1. **The canonical form.** In every option the JSON is the exact interchange.
   - (a) **Recommended:** a text file, with the written layer in today's LilyPond subset and the
     extended layer in our syntax (`@{}`, `\edits`).
     - The existing `.ly` files are already scores.
     - Claude writes LilyPond fluently, and the digitizing workflow produces it today.
     - Mutopia converts into it (`ly_relative.py`).
     - A transcription can be engraved by LilyPond itself, outside Tutti, to proofread it against
       the scan. This is not a dependency.
     - The costs: LilyPond's quirks (octave marks, `\tuplet`), and a strictly defined subset that
       must refuse the rest (as `\relative` is refused today).
   - (b) A text file in OR1's draft syntax (`c5/8`, `[sul_pont ...]`): our own and compact, but
     every `.ly` must be converted once, and Claude must learn a new syntax for digitizing.
   - (c) A structured file (JSON or RON) that the app owns, with the text as a view: free with
     serde, but a bar of sixteenths is sixteen objects, which reads and diffs poorly, and
     digitizing would still write LilyPond and import it.
2. **The planner's stance when the score is silent.**
   - (a) **Recommended:** plan and tell, set per score, overridable per planner. In the app it is
     a findings list with fixes (mockup 4); in a script, the take's JSON lists every planned field
     and its reason.
   - (b) Plan silently.
   - (c) Ask first: the app stops at each unplanned choice; scripts would need every choice
     pinned.
3. **Rust-first.**
   - (a) **Recommended, chosen:** the crate is the model; Python reads it as JSON (through the
     command line, kept out of `tutti_engines`: the user, 2026-12-11), with no second parser (decision 7: Rust the source of truth). `tutti.performance.score` and
     `violin.score` stay only as the importers' references, then retire.
   - (b) The crate plus a pure-Python reader, so experiments need no rebuild: two parsers kept in
     agreement by tests.
   - (c) Python first, and the port later.
4. **The vocabulary covers first.** In every option the written layer is instrument-neutral: the
   Danse arabe's 17 parts all parse.
   - (a) **Recommended:** the four bowed strings. Their player is in Rust, their flags are the
     richest dialect, and their repertoire is the test.
   - (b) The strings plus the clarinet and oboe (ORCHESTRATION_PLAN.md's earlier proposal). Their
     players are Python, so the tuples' importer would be checked on Python only.
   - (c) Every built instrument at once.
   - (d) The violin alone.

Decided by default in this spec (say if not):

- addresses as `bar.n pitch`, with the pitch as a guard;
- edits both inline and in `\edits` blocks or sidecars;
- no polymeter in version 1;
- exact rational time, our own type;
- styles as files in `config/styles/`;
- the rule language deferred: only ranges with a pitch filter for now;
- the planners' output never stored unless accepted.

## Built (2026-12-11, step 2)

In the `strings-rust` worktree, committed 2d8fd4f. Nothing plays it yet and no default moved.

**Since (2026-12-11, f406e84, 098b656 and uncommitted): the planners' services**, `crates/tutti-plan`
(fingering, bowing, vibrato and timing, bit for bit with Python; STRINGS_RUST_PLAN.md SR7). For
them the format
gained: an interpreted note's played `bar`, `beat` and `slurred` (one bow stroke with the note
before); the `planned` provenance (`Provenance::Planned`: the planner, its version, the rule
(its style), why, the costs weighed and the next best value with its extra cost); and the
`divide` term (a new bow stroke inside a slur); then, for the vibrato, `Interpreted.phrases`
(the phrases marked by `phrase` edits, first and last note, whose starts the vibrato rules
read). The vibrato planner writes `vib_hz` and `vib_cents` (a `vib` mark of molto / non scales
or stops them, as the player does today). For the timing planner: `INote.wbar` / `wbeat` (the
printed bar and the quarters into it, by the meter), `Interpreted.ralls` (`B@0 rall=F`), `keys`
(the key signatures, sounding), `tonics` (a new term, `B@0 tonic=d`: the passage's tonic from
that bar on, for the melodic charge rule; the key signature's where none holds) and `meter`; it
writes `on_s` and `end_s`, the same fields a recording's timing pins. `tutti-plan part FILLED.json ...` takes
`tutti-score fill`'s output and returns the part with the planned fields; the style's
`planners` ("player" in `strings.default`: nothing planned, as today) or the call's flags say
what runs.

**The crate, `crates/tutti-score`** (serde and serde_json only; 14 unit tests, clippy clean):

| module | what |
|---|---|
| `ast` | the stored model: the document as written, serde JSON (`deny_unknown_fields`) |
| `parse` / `format` | the text form, errors with line and column; the formatter is a fixed point and the JSON round trip exact |
| `unfold` | the played view: onsets, bars, addresses (`bar.n` on the written timeline), edits on their notes (guards, ranges with a pitch filter, ties, `@` positions, `*`); `compat` reproduces the old reader exactly, quirks included |
| `vocab` | the terms, their layers, kinds and print forms |
| `manifest` | an instrument's terms with status, values, range, fallback, source; `check` finds what a score asks beyond them |
| `fill` | the defaults step: every note's fields with their provenance (written / the style's rule and the mark it read / the edit), the level breakpoints, the tempo, findings; no planner runs |
| `print` | the printable projection: the extended layer as notation where it has a print form (bowings, fingerings, "sul D", "con sord.", "pizz." ... "arco", passages' words at their first note and their end), the rest listed as dropped; printing a printed score changes nothing |
| `main` | the `tutti-score` command line, JSON out |

What the format gained while proving the repertoire (all LilyPond's own, or our layer):

- a duration multiplier on notes and chords (`c4*2/3`), as rests had;
- `\partial 4*8/75`, an upbeat no written value has (the Tchaikovsky passages' grace notes before their first downbeat);
- `first_bar=` on the header's part line (an excerpt's bar numbers);
- `phrase` and `section` as values at a bar (`368@0 phrase=375`, `section="all:11"`), and `slide=auto` for `Piece.slides` "on";
- a command's name after `\` is letters only (`d16\p_"con sord."`: `\p`, then the text).

**Python, `tutti/score/`.** It reaches the crate through its command line (built on first use with
`cargo build -p tutti-score --release`). The user kept it separate (2026-12-11): a binding in
`tutti_engines` would put the crate in the engine hash, and the four caches keyed on it
(`scripts/strings/cello_tone.py`, `bass_tone.py`, `viola_tone.py`, `violin_radiation_fit.py`)
would re-render on every edit to the score crate. If the command line's start-up ever matters, the
next step is a separate `tutti_score` extension module with its own hash, which moves nothing.

- `tutti.score`: parts, parse, format, unfold, fill, print, check.
- `tutti.score.flags`: the violin flags dialect to the format and back.

**The proofs:**

| what | result |
|---|---|
| the LilyPond subset, compat against `tutti.performance.score` | every part of `danse_arabe.ly` (17), `danse_arabe_vn_vc.ly` (4), `solo_violin.ly` (3), the reader's own test snippets, and the flute's Mutopia Partita (`bwv1013.ly`, 3786 notes, with voltas): note for note (pitch, onset, value, bar, beat, slur, marks, chord, rest before), with the same bar errors, time, upbeat, transposition, clef and tempo (`tests/performance/test_score_format.py`) |
| the native reading against compat | the same notes and times; 6 marks move in `solo_violin.ly`, listed: a `\p` after a rest goes to the next note (bar 28), "arco" likewise (bars 32-33), a fermata on a rest (bar 639), and bar 126's `\ff` after a tuplet's opening rest, which the old reader dropped |
| the violin flags dialect | 106 Pieces from 11 scripts (`violin_vivaldi`, `violin_doublestops`, `violin_timbre`, `violin_spiccato`, `violin_portato`, `violin_articulations_listen`, `cello_` / `viola_` / `bass_articulations`, `violin_meditation` with and without Elman's 1919 timing and vibrato, the three `violin_tchaikovsky` passages) go to score text and back: the same Piece in what the player reads, and the same `score.schedule` (key events, velocities, strokes, tremolo, trills, chords, vibrato, slides, articulations; `tests/performance/test_score_flags.py`). `violin_bach` needs a MIDI file not in the worktree's cache: named, skipped |
| fill, print, manifests | the Danse arabe arrangement fills with every note's provenance and no error (its `\ppppp` reported: no level in the style); it prints back to the same notes; it is inside its instruments' manifests (`tests/performance/test_score_fill.py`) |

**Data:**

- `config/styles/strings/default.json`: today's glue moved into a style, every value with its
  source (VELOCITY, HAIRPIN_STEP, GRACE_S, ACCENT_*, the short dots' policy, marcato, the
  lexicon).
- `config/strings/<instrument>/manifest.json` for the four strings, generated by
  `scripts/scores/string_manifests.py` from player.json and instrument.json:
  - the cello has no snap (no board in its model) and plays a snap as a pizz;
  - per-note `finger`, `bow`, `contact_beta`, `trem_hz` and `roll_s` are not built: no pin
    reaches the player yet (SR7). Lowering may widen these.

**Not built yet:**

- lowering to the Rust `Request` (SR8);
- the planners as services (SR7);
- a MusicXML / LilyPond writer for the printed projection;
- the woodwind tuples' and MIDI takes' importers (open choice 4: the strings first).
