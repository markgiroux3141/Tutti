# The violin composer: writing with the instrument in view

Brainstormed 2026-12-08 with the user, after ORCHESTRATION_PLAN.md's first round of mockups
(2026-12-01, all instruments). This round goes deep on one instrument: a composer selects a note
and sees what the violin can do with it (where it is played, what can sound with it, how the hand
gets to the next note, which techniques fit), and writes those choices into the score.

**Status (2026-12-08): brainstormed, four mockups made, nothing built.** The mockups:
[mockups/violin/](mockups/violin/index.html). The choices at the end are the user's.

## The questions the tool answers

A composer who doesn't play the violin asks, note by note:

1. **Where is this note played?** Which string, which finger, which hand position. The string is
   the colour (G dark, E brilliant), and it decides everything below.
2. **What can sound with it?** Double stops (two neighbouring strings, one hand), chords of three
   and four (rolled), and how hard each one is.
3. **How does the hand get from here to the next note?** It stays, the bow crosses a string, the
   hand shifts (silently or with a heard slide), or both, and whether there is time at this tempo.
4. **What can I do with this note?** The bow strokes that fit its speed, the contact point,
   harmonics that sound it, trills and their fingers, pizzicato, the effects.
5. **Will the player manage, and why did it choose that?** The plan's reasons, and a way to
   override them that the player respects (re-planning the rest around the choice).

## Everything a violin does, and what Tutti plays today

Status from `tutti/strings/violin/score.py`'s marks and `player.perform`'s arguments.

| Group | Technique | Tutti today |
|---|---|---|
| Placement | string, finger, position; a passage on one string (`sul:G`) | built (`fingering.plan`, fitted to the CNSM soloist) |
| | extensions (the 4th up, the 1st back), thumb, key-aware position names | not built |
| Shifts | silent shift; heard slide (`port` / `noport`; slide at every shift by style) | built (`fingering.py` FORCE_SLIDE, PORT_TRAVEL; `player.SLIDE_*`) |
| | B vs L slide (which finger slides), a timed glissando | partly (one slide kind) |
| Many notes | double stops, 3- and 4-note chords (neighbouring strings, tuned pure, rolled) | built (`chords=`, `ROLL_S`) |
| Left hand | vibrato (habit, per note) | built (`vibrato_rules.py`) |
| | trills (auxiliary, rate, measured), fingered tremolo | built (`tr`, `ftrem`) |
| | natural harmonics (partials 2-6), artificial (a 4th touched) | built (`harm`, `aharm`; `HARMONIC_MAX_N = 6`) |
| | artificial with a 5th / major 3rd / octave touched, partials 7-8 | not built |
| | left-hand pizzicato (open string, pull-off) | built (`+`, `LH_PULL_OFF`) |
| | quarter tones, scordatura | not built |
| Bow strokes | legato (slurs), détaché, martelé, staccato, portato / louré (dots under a slur), spiccato, ricochet, bowed tremolo | built (`.`, `mart`, `spicc`, `ric`, `trem`) |
| | sautillé, collé, jeté as its own stroke, col legno (battuto / tratto), on / behind the bridge | not built |
| Bow | direction and division | the player plans them (`bowing.py`, `perform(bow_dirs=)`); no score mark yet |
| | contact: sul ponticello, sul tasto, flautando | built (`pont`, `tasto`, `flaut`) |
| Plucked | pizzicato | built (`z`) |
| | snap (Bartók) pizzicato, strummed chords | not built |
| Colour | con sordino | in the instrument (`violin.py` `mute_kg`), no score mark |
| | practice mute | not built |

## The four directions (the mockups)

Each mockup is live: the logic is in `mockups/violin/violin_core.js`, from the model's open
strings and finger table (`player.OPEN_MIDI`, `player.finger_of`, `fingering.MAX_BASE`), stretches
of the 4th finger up and the 1st back, two fingers on neighbouring strings (one finger across both
for a fifth), and a shortest-path planner like `fingering.plan` with `fingering.Style`'s default
weights (not the fitted soloist's) and its `port` constraint. Difficulty weights, stroke speed
limits and position names are provisional (model knowledge).

1. **The fingerboard explorer** (`1_fingerboard.html`). The staff over a drawn fingerboard. Select
   a note: every place it can be played, the hand's frame (no shift inside it), the double-stop
   partners on the neighbouring strings coloured easy / moderate / hard with their interval,
   the path to the next note (stay, cross, shift, slide possible), the harmonic nodes, the whole
   phrase's path. The side lists the partners by interval with fingers and position; click to
   write the double stop. *Best for:* learning the instrument, double stops, harmonics. *Weak at:*
   time (one note at a time).
2. **String lanes** (`2_string_lanes.html`). The phrase as violin tablature under the staff: four
   lanes, a note's height in its lane its place up the string; the hand's frame as a band; shifts
   drawn silent or as slides (B / L); crossings; the bow's tilt (one level per string) and its place
   from frog to tip. Click a note to move it to another string or finger; click a shift to make it a
   slide; the player re-plans the rest and shows its reasons (the phrase's cost with the note at each
   place). *Best for:* string choice, slides, crossings, bariolage, the bow. *Weak at:* chords.
3. **The note card** (`3_note_card.html`). Everything a violinist can do with the selected note, in
   context, as cards: where it lives (and its colour per string), double stops as an interval
   matrix, named chords of three or four in the key, harmonics (natural and artificial), the left
   hand (trills with fingers, fingered tremolo, vibrato, slides, LH pizz), the bow strokes that fit
   the note's speed at the tempo (the rest greyed with the reason), contact, pizzicato and effects;
   every item marked "Tutti plays it" / "partly" / "not built", and a filter to show only the built.
   *Best for:* discovery, the full vocabulary. *Weak at:* seeing the phrase.
4. **The playable grid** (`4_playable_grid.html`). A piano roll that answers before you write: the
   column under the mouse is shaded by how the hand reaches each pitch from the note before in the
   time that note lasts (same hand, a shift or a crossing over a string, too fast: the shift's
   `player.SHIFT_S` against the note's length). The tempo slider moves the shading. A double-stop
   mode shades the selected note's partners; technique brushes light the notes a technique can go
   on (spiccato by speed, harmonics by pitch, sul G by range, LH pizz by string, vibrato not on open
   strings). *Best for:* composing fast without reading notation. *Weak at:* notation, colour.

## Recommendation

They are views of one model, not rivals: **lanes (2) as the main view** under the staff, with
**the grid's shading (4) as an overlay** while writing, **the note card (3) as the inspector** when
a note is selected, and **the fingerboard (1) as a panel** the inspector opens for places, double
stops and harmonics. This is ORCHESTRATION_PLAN.md's "lanes under the staff" (open decision 1)
for strings.

## What the real one needs (beyond the mockups)

- **The player answers, not the UI.** Every query (places, partners, chords, reach, the plan, its
  reasons) is a call into the violin's own player (`fingering.py`, the finger table, the
  capability manifest of OR0), so the composer sees exactly what the render will do. The mockups'
  JavaScript is a stand-in for that interface: `places(m)`, `double_stops(place)`,
  `chords_with(m, n)`, `harmonics(m)`, `reach(place, m, dt)`, `plan(notes, pins)` and
  `why(plan, i)`.
- **Measured limits.** Shift and crossing times, stroke speed windows, stretch tolerances and the
  double stops' difficulty come from the model's renders and players (the technique chart, OR5),
  not hand-set numbers.
- **The other families:** scoped in [COMPOSER_SCOPE.md](COMPOSER_SCOPE.md).
- **Every bowed string from the same model.** Viola, cello and bass change the open strings and
  the hand's frame (the cello's first position spans a minor third, extensions and the thumb
  position: BOWED_STRINGS_PLAN.md); the four views carry over.
- **Score marks for what the player only plans today:** bow direction and division, the slide's
  kind (B / L / glissando), con sordino.

## Open decisions (the user's)

1. Which direction (or mix) to build first; the recommendation above, or one view alone.
2. Is the difficulty a colour only, or does the player also refuse (an impossible double stop
   written anyway: kept and reported, as ORCHESTRATION_PLAN.md's "plan and tell")?
3. The note card's scope: only what Tutti plays (honest), or the full vocabulary with "not built"
   marked (a to-do list for the instrument; the mockup's default).
4. Should the playability queries be ported to Rust with the score model (OR0, OR6-OR7), or stay in
   Python, called from the app?
