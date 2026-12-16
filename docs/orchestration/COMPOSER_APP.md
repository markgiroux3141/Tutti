# The composer app: place notes, shape the phrase, render, listen

The user (2026-12-11): "eventually start working on the app that will be visible to the user based
on our mockups. I would like to eventually be able to place notes, and utilize all the options we
built to modify the phrase, and then render audio to listen. Let's start fleshing this out. If
there's anything that needs to be done or finished up before this, we can do that first."

**On main since 2026-12-12** (the branch `composer`, four rounds, merged with the strings in
Rust; 680120b).

**Status (2026-12-12, evening): the thin slice runs end to end.** A violin phrase is placed on the grid, shaped in the
inspector, rendered in Rust alone and played with a playhead; an edit re-renders only its piece.
The decisions are answered (at the end). What is built, what it was checked against and what
the design got wrong are in "What is built" below.

**The second round (2026-12-12, night; the user: "this works so far"):** the level is a curve
with points to add and drag, played inside the notes; the lowering carries 27 terms and 11 marks
(strokes, plucks, the wood, contact, tremolo, trills, chords, harmonics, string pins, bow
directions, the mute); a take is cut only where the sound has died. The requests are the same
as the Python side's on four sketches.

**The third round (2026-12-12, late):** a note has its own vibrato shape (still, then grown
in, or the other way: the user's ask), set on the note's card; a vibrato style's rate and swing
per note reach the player. In that round the shape was weighed outside the player (the user:
"a post effect hack"); the fourth round put it in the player
([COMPOSER_PLAYER_HANDOFF.md](COMPOSER_PLAYER_HANDOFF.md) was that session's page and prompt).

**The sound is checked (2026-12-12, once the machine was free):** every sketch of the three
rounds, and a plain phrase on the viola, the cello and the bass, played by the session and held
against the Python path: the session's take is the frozen instrument's to -152 dB on all nine
("The sound checks" below; three faults were in the check itself). The note's card also has a
string row now (every string that reaches the note), and an open string's stillness is
explained there.

**The fourth round (2026-12-12, night): the player work is done.** A note's vibrato shape is the
player's own input, Python and Rust bit for bit; the blend and its second performance are
deleted. In the same batch, the user's pick, four more shapes inside a note: the vibrato's rate,
the bow's place, the bow's pressure and a tremolo's rate. A note the player leaves out is named
under the take; the take's glue is one module; the articulation sketches of the viola, the cello
and the bass are checked through the session; the harmonic glissando's 12 dB has its cause (the
take's finger model, not the cut's history). None of the new shapes has been heard ("The fourth
round" below; open calls 10 to 12).

Earlier rounds this builds on: [ORCHESTRATION_PLAN.md](ORCHESTRATION_PLAN.md) (the three layers,
OR0-OR9, the first mockups), [VIOLIN_COMPOSER.md](VIOLIN_COMPOSER.md) (the four violin views, live
mockups in [mockups/violin/](mockups/violin/index.html)), [COMPOSER_SCOPE.md](COMPOSER_SCOPE.md)
(the other families), [SCORE_FORMAT.md](SCORE_FORMAT.md) (the format, built).

## What the app does (the first version)

One instrument, one part, a phrase to a page of music. Strings first (the violin, then the viola,
the cello and the bass from the same code: they share the format, the planners, the player and the
engine).

1. **Place notes.** A grid in pitch and time (the playable grid's shading: what the hand reaches
   from the note before, at this tempo), with the staff beside it. Enter, move, lengthen, delete;
   slurs, rests, tempo and meter.
2. **Shape the phrase with everything the instrument plays.** Select a note or a span and the
   inspector lists every term the instrument's manifest marks built (stroke, string, slide,
   vibrato, harmonic, trill, tremolo, chord, mute, contact, dynamics and hairpins, the timing, and
   the gestures: `attack_x`, `landing_x`), each with where its value comes from: written, the
   style's default, your edit, or the player's plan with its reason. Setting one is an edit (a
   pin); clearing it gives it back to the player.
3. **Turn the randomness knobs.** Per take: the seed, the timing's amount and random part, the
   vibrato's depth, the gestures' degree (the attack's, the landing's, each one's own), the
   player's own variation on or off.
4. **Render and listen.** A take of the phrase at -20 LUFS with a playhead over the notes; what
   changed since the last take is re-rendered, the rest is kept.
5. **Keep it.** The piece is a score file (`x.ly` and its edits, SCORE_FORMAT.md): nothing the
   app knows lives anywhere else.

Later versions, in COMPOSER_SCOPE.md's order: the lanes and the fingerboard panel, several parts,
the other families.

## What is built (2026-12-12)

```sh
cargo build -p tutti-app --release
target/release/tutti-app            # then http://127.0.0.1:8377/ (opens data/scores/sketches/violin_phrase.ly)
target/release/tutti-app SCORE.ly --port 8377
cargo run --release -p tutti-session --bin tutti -- render SCORE.ly -o take.wav   # no window
```

| piece | where | what |
|---|---|---|
| the session | `crates/tutti-session` (`session.rs`, `library.rs`) | a score with undo and redo, the take's knobs, the view (the filled and planned part with every field's provenance, the bars, the instrument's terms with `lowered`), open / save / new |
| the lowering | `lower.rs` | a planned part (or some of its notes) to the player's `Request`: the keys (joined notes overlap 10 ms), the level and its curve, one stroke a slur, `attack_x`, `landing_x`, and since the second round the articulations, plucks, tremolos, trills, chords, harmonics and the mute (below); `LOWERED` names what it carries, and a take lists what the score asked that it didn't play |
| the take | `take.rs`, `dsp.rs` | the player and the engine to sound (the Python binding's glue, in Rust), 96 to 48 kHz (scipy's `resample_poly`, ported), -20 LUFS (pyloudnorm's BS.1770 meter, ported), a float WAV |
| takes that don't start over | `render.rs` | the part cut at rests of 0.5 s or more (`CUT_REST_S`, design) where the sound has died (the second round); each piece keyed on its request, the instrument's frozen files and the engine's sources; kept in memory and in `cache/composer/takes/`; progress and cancel |
| editing | `edit.rs` | add (a chord at a note's onset), delete, move, resize, slur, marks, dynamics, hairpins, level points (`\edits` lines), any field (inline `@{ }`), tempo, meter, bars, the whole text; written back bar by bar with rests and ties; refused if the part no longer plans or a number is outside the manifest's range |
| the command line | `tutti` (`main.rs`) | `parts`, `view`, `request`, `render`, `play` |
| the server | `crates/tutti-app` (std only, 127.0.0.1, score files under `data/scores/` only) | the calls in `main.rs`'s head: state, edit, knobs, undo, redo, save, open, new, estimate, render, job, cancel, the take's WAV |
| the window | `crates/tutti-app/web/` (`index.html`, `app.css`, `app.js`; no build step, no outside assets) | below |
| the check | `scripts/strings/composer_check.py` | the session against today's Python path |

**The window.** The grid in pitch and time (the instrument's range, its open strings marked, bars
and beats, slurs as arcs, the level's curve with the dynamics and hairpins under it). Two tools:
select (drag a note to move it, its right edge for its length, a marquee, double-click adds) and
draw (click adds, drag for a longer note); right-click deletes; the keys in the "keys" sheet. A
tone sounds when a note is added, moved or picked (a filtered sawtooth in the browser, only to hear
the pitch; the user's ask: later "a discounted version of the actual instrument"). The inspector
lists every term the manifest marks built, in groups, each with its value, where it comes from
(written, the style, yours, the player with its reason) and "not lowered yet" where the take does
not carry it; the terms the instrument doesn't play are one folded line a group. With nothing
selected it shows the score (tempo, meter, bars), the take's knobs (seed, the two gestures'
degrees, the player's wander and vibrato), the planners and the last take. Render is a button
that says what it will cost before it starts; a strip under the ruler shows each piece as
rendered or to render (the user's "dirty"); dragging in the ruler, or "range = selection", renders
only those notes (the user's ask). The playhead follows the take's own note times, and after a
take the notes take the colour of the string the player chose, with the finger.

**Checked against today's Python path** (`composer_check.py`, the violin):

- one piece (`violin_phrase.ly`, 13.5 s): the request the same value for value; the sound the
  frozen instrument's through the binding to -151.9 dB (float32), -148.9 dB at -20 LUFS; against
  the instrument module's route -41 dB (numpy's body step against Rust's, STRINGS_RUST_PLAN.md
  decision 7) with every note's level within 0.00 dB and pitch within 0.01 c.
- two pieces (`violin_rests.ly`): the first piece as above (0.42 c); every note's level within
  0.26 dB; after the cut the pitch differs by up to 15.6 c, the player's own intonation draw
  (10.6 c sd a note) starting again in each piece.
- a take costs 0.65-0.85 s a second of sound (the design said 1-1.5).

**Where the design was wrong or short:**

1. "What is missing" left out the resampler and the loudness (Python only: scipy, pyloudnorm) and
   the take's glue from the player's `Performance` to the engine (it lives in `tutti-py`'s
   binding). All three are in `tutti-session` now; the glue is a copy, to be shared with the
   binding when `tutti-strings` is next touched (it moves the engines' hash).
2. Decision 3's "everything shown can be heard" is not true until C1 is finished: the manifest
   marks about 33 terms built and the lowering carries 8. The inspector says so on each term.
3. A piece of a cut take is another performance, not a slice of one: the player's draws
   (intonation, the bow's wander), the hand's place and the bow's direction start again after the
   rest. Heard, if at all, as a missing ring-over; measured above. And a range is its own piece:
   rendering a range doesn't make the whole part cheaper unless it ends at rests.
4. The window writes a note's fields inline (`@{ }`), not as addressed `\edits` lines: an address
   shifts when a note is inserted before it. The `\edits` block stays for scores edited by hand.
5. The grid edits simple parts only (notes, chords, rests; no tuplets, grace notes, repeats,
   groups, `@span`): such a part is shown, rendered and edited in the text drawer.
6. The HTTP layer needed no dependency; the grid's reach shading and the staff beside it are not
   built (they need `ask`).

### The second round (2026-12-12, night)

The user's answers this builds: a cut must not cost quality or "the organic texture" ("if notes
and ring naturally bleed into each other, you can extend this and I'm ok with having to recompute
longer passages"); the seeds are not a concern ("if it sounds different than python, it's ok");
dynamics are not per note ("points that you can add to the line and raise or lower to create
smooth curves"); and "the rest of the features and articulation options".

**The level is a curve.** The lane under the grid shows the level the player will follow: the
written dynamics and hairpins as fill reads them, and the user's points. Click adds a point, drag
moves it (Ctrl snaps to a dynamic's level, Shift keeps its place), right-click or double-click
removes it. A point is a line of the part's `\edits` block (`5@2 level=0.75`, the format's own
addressed edit; the session's `{"op":"level"}`), so it is not tied to a note: it runs straight
from the point before it and holds until the next written dynamic. The lowering gives the player
the curve inside each note (`lower::Dynamic`, a value per sample through `perform`'s `dynamic`); a
part whose levels don't move inside a note takes the path checked in the first round.

**What a take carries now** (`lower::LOWERED`, `LOWERED_MARKS`): the dynamics, hairpins and level
points; the marks staccato, accent, tenuto, marcato, portato, trill, flageolet, open, down-bow and
up-bow; `stroke` (spiccato, martelé, ricochet, pizzicato, left-hand and snap pizzicato, col legno
battuto and tratto) and `contact` (sul tasto, sul ponticello, flautando); bowed and fingered
tremolo, trills with their rate and start; chords; natural and artificial harmonics and the
harmonic glissando; a pinned string (`sul_X`); `bow` and `divide`; the mute. The inspector has a
row of chips for the strokes, the contact, tremolo, harmonics and the mute (a click sets the term
on the selection, a click on your own gives it back). The mute and the tratto wood are the
engine's whole-take settings: a passage with both states is played each way and spliced at the
rests' middles (0.03 s, `_splice_muted`'s), which doubles that piece's cost for each.

**Not lowered yet** (each named under a take as unheard): the fingering planner's strings,
fingers, positions and slides, and the written `\glissando` (the player still chooses its own
strings); staccatissimo, fermata, the ornaments (prall, mordent, turn), arpeggio. (The vibrato
planner's rate and depth and the `vib` marks went in with the third round, below.)

**The cut follows the ring** (`render.rs`). A rest of 0.5 s is only a candidate. Each rendered
piece keeps its ring (the time after its last note's end until the sound stays 60 dB under the
piece's loudest 50 ms; endless if it is still sounding where the 1.2 s tail stops), and a cut
stands only if the ring is shorter than the rest: otherwise the two pieces are played as one. A
piece not yet rendered is assumed to die in time, so the first render of a ringing cut computes
that piece twice (alone, then joined).

**Checked** (`composer_check.py`, rewritten: the Python side now reads the planned part and builds
`perform`'s arguments with `tutti.strings.violin.score`'s own helpers):

- the request, the curve and the mute / wood passages the same as the Python side's on
  `violin_phrase.ly`, `violin_rests.ly`, `violin_articulations.ly` (pizzicato, tremolo, trills,
  10 articulations, 2 chords) and `violin_articulations_2.ly` (46 key events, 23 strokes,
  left-hand and snap pizzicato, battuto, tratto, a harmonic glissando, 4 bow directions, three
  level points, a muted passage);
- 17 tests in `tutti-session`, 15 in `tutti-score`; the window driven headless (the lane's
  gestures, the chips, undo) with no page errors;
- the sound: checked later the same day ("The sound checks"; each `uv run --no-sync python
  scripts/strings/composer_check.py data/scores/sketches/<file> --notes`: about 1 min for the
  plain sketches, 2.5 min for `violin_articulations.ly`, 5.5 min for `violin_articulations_2.ly`,
  whose mute and wood make the whole-take runs 4 x).

**Where the design was wrong or short, found this round:**

7. **A bug in the format's fill** (`tutti-score/src/fill.rs`): after a level edit, every later
   written dynamic played at the edit's level (the hold treated a written dynamic's own point as
   one to overwrite). Fixed, with a test; no score in the repo had both, so nothing rendered
   before changes.
8. A written dynamic is a step in fill's curve, placed 1e-3 quarters before the note that carries
   it, so the note before would jump in its last millisecond. The lowering reads a note's level
   up to 2e-3 quarters before its end (`lower::LEVEL_EDGE_Q`, design).
9. Our curve reads each note's own span; the Python `dynamic_curve` reads on to the next note's
   position. The same for joined notes, different across a rest (ours holds the note's last
   level through its ring). The check restates ours in numpy, so it holds the two paths together,
   not ours against the old script's curve.
10. A level point bends the line from the point before it, which may be the opening dynamic bars
    earlier: a swell that starts late needs a point where it starts. The lane draws the line, so
    it is seen, but it surprises.
11. A range or a piece that still rings where its tail stops is never cut after it, whatever the
    rest: a longer tail there would cost every take.

### The third round (2026-12-12, late)

The user: "there are probably articulations that would be better if they lived on the bottom
panel like dynamics. For example vibrato can be applied anywhere on a note", and asked whether
the dynamics curve is volume only. Then, after a first version as a lane (a line `vib_x` over
the music, built and taken out the same evening): "What I want essentially is in a long note,
have the ability to start a note flat, and swell to vibrato or vice versa. If we can add this
ability in a per note basis instead of the bottom panel, we can do this instead. Also, we
should definitely build this into the player so it's not a post effect hack like interpolating
a vibrato and non vibrato take ... When we're done in this session, we'll tackle the player
work."

**The level is not volume.** It is the player's own dynamic, per sample (`tutti-strings`
`dynamics.rs`, `perform`'s `dynamic`): the bow's speed, its force and its distance from the
bridge each follow the instrument's dynamics map (`dynamics_points`: log-linear between its
points), with the wrappers' force by dynamic on the cello, viola and bass; a note's start (the
attack's acceleration, a pluck's pull, a bounce's landing) is set from the level at its onset.
So a crescendo inside a note is a faster, heavier bow nearer the bridge, and the tone brightens
with it. The take as a whole is then brought to -20 LUFS (one gain for the whole take, so its
inner dynamics stay); a range rendered alone is brought to -20 too, so a soft range played by
itself sounds as loud as a loud one.

**A note's vibrato shape, `vib_shape`** (the vocabulary's new term, the strings'): the depth of
the vibrato through the note against the player's own, as `SHARE:X` points: the share of the
note (0 its start, 1 its end) and the depth (0 none, 1 the player's, to 2; design: the measured
molto is x 1.4-1.7 of the players' median swing). Straight between the points, held from the
note's start to the first and from the last to its end. `c''1@{ vib_shape="0.3:0 0.7:1" }`
starts still and grows into the vibrato; `"0.3:1 0.7:0"` dies to a still note; `"0:0"` is
senza vibrato (which now works without a vibrato style). Per note and not a lane because the
vibrato is a finger's on a note: the shape moves with its note, a share of the note survives a
change of its length or of the tempo, and a note that can't vibrate has nothing to show.

**In the window:** the note's card has a vibrato row under the strokes (only when every
selected note is one a finger can vibrate: not plucked, struck or a harmonic): five presets
(the player's, still, still → vibrato, vibrato → still, wide) and a small graph of the note
from its start to its end; click adds a point, drag moves it (it stays between its neighbours),
right-click or double-click takes it away. Several notes selected get the same shape each. The
lane under the grid is the level's alone again (a second line would get a tab: the code for
that is still there).

**How it sounded in this round, and why that was replaced** (the fourth round deleted what this
paragraph describes). The player had no input for the depth
inside a note (`vibrato_notes` set a rate and a swing per note, held to the next note). So the
take performs the request twice, with the vibrato and without, and weighs the fingers' places
between the two by the shapes (`take.rs` `performed`; `lower.rs` makes the shapes one line over
the take, `Lowered.vibrato_x`). The player's vibrato is one factor on the fingers' places and
nothing else, so this is `fx * (1 + x * vib * env)` exactly, and a test holds every other
control equal and x = 0, 1 and a ramp. It is still outside the player (the user: "a post effect
hack"), with two faults that follow from that:

- it multiplies whatever the hand does, so it cannot start a vibrato before the hand would (a
  style's hold after the note's start) or vibrate a note the style leaves still;
- it is one line for all fingers, so where a note starts at another depth than the one before
  ended the line gets there over 20 ms (`lower::VIB_JOIN_S`, design) instead of each finger
  keeping its own note's depth.

**The player work, as it was planned (done: "The fourth round"; an edit of `tutti-strings` and
of `tutti/strings/violin/player.py`, so `player_spec.PORTED_SHA256` and the engines' hash
moved):**

1. `perform` takes each note's shape beside `vibrato_notes`: (onset, [(share, x)]) per note,
   Python and Rust (`Request.vibrato_shapes`), default none: nothing audible changes.
2. In `new_note` / `_hand_vibrato` the note's envelope (`vib_env`) is the shape where the note
   has one: the shape is the hand's intent, so it replaces the style's hold and growth (a
   shape that starts at 1 vibrates from the landing on; still while the hand shifts stays),
   and it is written on the note's own span of `vib_env`, so a finger keeps its note's depth.
   Whether a shape also overrides a style's "no vibrato on this note" (passagework) is to
   decide there: probably yes, at the style's level (as `apply_marks` does for molto).
3. The test: Python against Rust on shaped notes (tests/strings/test_strings_rust_player.py),
   and the take's blend against the new input on shapes where both mean the same (x constant;
   a ramp on a note the hand vibrates from its start).
4. `lower.rs` sends `vibrato_shapes`; `take.rs` loses the second performance, `Lowered`
   loses `vibrato_x`, `composer_check.py` its numpy blend. The take's glue shared with the
   binding (open call 4) goes in the same batch.

**A vibrato style's notes** (Planners: `elman_1919`, `urmp_cellists` ...): each note's `vib_hz`
and `vib_cents`, with the molto / non marks in them, go to the player as `vibrato_notes`
(`vibrato_rules.plan`'s tuples), so the hand's measured shape plays. With no style (the
player's own vibrato, today's default) a `vib` mark or a pinned number has nowhere to go and is
named under the take; a shape works either way.

**Checked:** 21 tests in `tutti-session`, 16 in `tutti-score`; tests/strings/
test_strings_rust_plan.py (17) and tests/performance/test_score_fill.py (8) pass on the
regenerated manifests; the request, the planned `vibrato_notes` and the shapes' line the same
as the Python side's on `violin_vibrato.ly` with `--vibrato elman_1919`; the card driven
headless (presets, drag, add, remove, give back, two notes, no row on a plucked note, a shape
out of order refused), no page errors. The sound: checked later the same day, with and
without the style ("The sound checks").

**Also:** the manifests are regenerated (`scripts/scores/string_manifests.py`): `vib_shape`,
`bow` and `divide` built (C0's stale lines, but `tonic`).

**Wrong or short, found this round:**

12. The first answer to "vibrato anywhere on a note" was a lane (a line over the music at bar
    positions). Wrong home: its points didn't move with the notes, it showed under notes that
    can't vibrate, and it was a second way to say what belongs to a note. Replaced the same
    evening by the note's own shape.
13. The format had no way to say a value that moves inside a note, beside the level. A shape
    is a text value with its own reader (`vocab::shape`), the vocabulary's first.
14. The shape is weighed outside the player (above): exact, but not where it belongs.

**The open string and the string's choice (the user's first listen to shapes, 2026-12-12).**
The user set full vibrato on three E5s and heard them still beside vibrating neighbours: the
player takes E5 on the open E string, where no finger is down to vibrate. The user: "Obviously
an open string can't have vibrato ... If it's a feature of a violin and not a bug, let's keep it
as is." Kept: a shape does not move a note off its open string (a rule that stopped such notes
on the string below was written and taken out the same hour), and the vibrato row says why the
note is still and which string would vibrate it. Then the user: "there are often many places to
play the same note on the violin. Should we have the concept of which string the note is
sounding on, and if there are alternate strings to use we can have the ability to choose?" The
concept was there (`string`, a pin the take follows as `sul_X`, checked in the second round; the
take's own choice shown in the card's head and in the notes' colours) but only as a text box.
Now the note's card has a **string row**: "the player's" (no pin) and a chip for each string
that reaches every selected note (up to two octaves above its open pitch, design: about the
fingerboard; the open one says so; the one a current take played is outlined). Chords have no
row (one name can't place their notes). The session refuses a `string` the instrument doesn't
have or one whose open pitch lies above the note: the player has no place for such a note and
played nothing there, silently (found while building the row; `session::strings_reach`, 1
test). Window only: no request changes, the planner crate is untouched. Driven headless on a
second server (the chips per pitch, a pin set and given back, the hint, two notes, undo), no
page errors. Open: the same choice for `finger` and `position` waits on the fingering planner's
places reaching the take (C1).

### The sound checks (2026-12-12, the machine free)

Everything the three rounds lower was played and held against the Python path
(`scripts/strings/composer_check.py <sketch> --notes`), and a plain phrase on each of the other
three strings (`viola_rests.ly`, `cello_rests.ly`, `bass_rests.ly`, new). **All nine pass.**

| sketch | the request | the session's whole take against the frozen instrument | pieces | per note against the module's route |
|---|---|---|---|---|
| `violin_phrase.ly` | the same | -151.9 dB | 1 | 16 notes: 0.00 dB, 0.01 c |
| `violin_rests.ly` | the same | -151.9 dB | 2 | 7 notes within 0.26 dB; 0.42 c before the cut, 15.6 c after |
| `violin_vibrato.ly` | the same, the depth's line too | -152.2 dB | 1 | 4 notes: 0.00 dB, 0.00 c |
| the same, `--vibrato elman_1919` | the same (4 `vibrato_notes`) | -152.2 dB | 1 | 4 notes: 0.00 dB, 0.00 c |
| `violin_articulations.ly` | the same; the level's points to 1e-9 | -151.9 dB | 2 | 9 plain notes within 1.64 dB (median 0.37), 16 articulated within 1.35 dB; 2.3 c before the cut, 27.8 c after |
| `violin_articulations_2.ly` | the same; the level's points to 1e-9 | -151.9 dB | 3 | 5 plain notes within 1.12 dB (median 0.34); 16 articulated within 12.3 dB (below) |
| `viola_rests.ly` | the same | -152.0 dB | 2 | 7 notes within 1.31 dB (median 0.54); 0.8 c before the cut, 15.9 c after |
| `cello_rests.ly` | the same | -151.8 dB | 1 | 7 notes: 0.00 dB, 0.03 c |
| `bass_rests.ly` | the same | -151.9 dB | 1 | 7 notes: 0.00 dB, 0.00 c |

So the session's lowering and its Rust-only take are the Python path's to the resampler's
round-off on all four instruments, the mute's and the wood's splices and the vibrato's blend
included. On the cello and the bass the rest did not become a cut: the ring had not died
(`render::ring_s`, its first measured takes), so the phrase stayed one piece.

**What the checks found:**

15. **Three faults in the check itself**, fixed (`composer_check.py`):
    - Its Python side sampled the level's curve and the vibrato's line with `np.interp`, which
      means the same as the session's code but rounds differently in the last bit. A bowed
      string grows that: -41 and -67 dB on the vibrato sketch, -99 dB on the first articulation
      sketch, and a different waveform from the col legno tratto on in the second (the wood's
      rough friction). Both sides now sample with the session's arithmetic (`line_samples`,
      `dynamic_samples`; the level's points are first held against the session's to 1e-9), and
      every sketch is at -152 dB. The lesson for any check of a bowed take: controls must be
      the same to the bit, or the comparison is of two performances.
    - Check 4 took a note's end as the next key up, which for joined notes (their keys overlap
      10 ms) is the note before's: only notes after a rest were judged (1 of the phrase's 16).
      It is the note's own key now.
    - A comparison that differs now says from when ("apart from 7.05 s on").
16. **A cut piece is another performance in more than its intonation.** On
    `violin_articulations.ly` (25 notes, `cut_probe` in the session's scratch): the first piece
    against the whole take within 1.35 dB a note (median 0.12; the 1.35 is a spiccato note,
    plain notes within 0.43: even the first piece is not the whole take's start to the sample,
    the take's length enters the player's draws); later pieces within 1.65 dB (median 0.50);
    the whole take at seed 2 against seed 1 within 3.36 dB (median 0.36). So a cut moves a note
    about as much as another seed does. The check's gate: 1 dB in the first piece, 3 dB after
    (design, from these numbers). **One note is past that: the
    harmonic glissando of `violin_articulations_2.ly` is 12.1 dB louder (and 267 c off, another
    harmonic speaking) where it is the first note of a piece than inside the whole take;
    another seed moves it 1.0 dB.** On that sketch (21 notes judged): the first piece within
    0.39 dB, later pieces within 12.1 dB (median 1.12; next a muted note at 3.7 dB, an
    artificial harmonic at 2.8), seed 2 against seed 1 within 4.15 dB (median 0.99). A piece
    starts the player from rest (the hand in first position, the bow as at a take's start),
    not from where the piece before left the hand and the bow: for most notes that is another
    performance. The glissando played three ways, one uncut take each (`tutti request --notes
    I..23 --take`, `tutti play`): inside the whole take -60.6 dB (strongest at 4.6 kHz), in a
    take from the note before it -50.1 dB (3.9 kHz), as a take's first note -48.0 dB (5.3 kHz).
    So it is not the hand's starting place alone (the note before puts the hand there): the
    take's earlier history decides (the bow's direction and place are the suspects, unproven),
    and which of the three is the right harmonic glissando is for the ear. Open call 10.
    **Found in the fourth round: not the history at all.** The whole take plays the clamp
    finger (it holds a battuto and a snap), the pieces after the cut the pad ("The harmonic
    glissando's 12 dB").
17. The module's own route (numpy's body step) parts from the frozen instrument at some note's
    start in most sketches (-41 dB on the violin's phrase from 1.05 s, -19.6 dB on the cello
    from 1.8 s, a different waveform through the articulation sketches), with every note's
    level within 0.17 dB: the round-off STRINGS_RUST_PLAN.md decision 7 accepts, not gated.

**Not run then:** the articulation sketches on the viola, the cello and the bass (run in the
fourth round). Nothing has been judged by ear but what the user rendered in the window.

### The fourth round: the player work (2026-12-12, night)

The user's ask (COMPOSER_PLAYER_HANDOFF.md): the vibrato's shape as the player's own input, the
blend deleted, and the rest that stood before the merge. Asked what else should move inside a
note in the same batch of engine edits, the user chose all four of the player's: the vibrato's
rate, the bow's place, the bow's pressure and the tremolo's rate (the tempo is the timing
planner's, no engine edit: after the merge). Asked about the note the player skips, the user
chose: the player stays as it is, the session names the note under the take.

**Five inputs of the player, Python and Rust, bit for bit** (`player.py` `perform(...)`;
`crates/tutti-strings` `Request`, `player/shapes.rs`). Each is a list of
`(onset_s, end_s, [(share, x), ...])`, one per shaped note, keyed by the note's onset as
`vibrato_notes` is; x is straight between the points and held before the first and after the
last; two points at one share are a step. A shape that says nothing is refused by name (no
point, shares falling, a span of no length, two shapes at one onset, an x outside its range).

| input | the term | what x is | how the player follows it |
|---|---|---|---|
| `vibrato_shapes` | `vib_shape` | the depth, x the note's own swing (0 to 2) | the hand's envelope over the note's own span, in place of the hand's hold, growth and end narrowing; still while the hand shifts or slides; held at its last value after the note; an open string stays still |
| `vibrato_rate_shapes` | `vib_rate_shape` | a factor on the note's rate (0.75 to 1.35) | over the note's span; 1 outside it |
| `bow_place_shapes` | `bow_place_shape` | -1 sul ponticello, 0 the note's own place, 1 sul tasto | the bow's place blended toward `PONT_X_M` or `TASTO_X_M` (never past half the sounding string); on the bridge side the force goes toward `PONT_FORCE`, as the mark's does |
| `bow_press_shapes` | `bow_press_shape` | -1 flautando, 0 the note's own, 1 as far the other way | the force x `FLAUT_FORCE`^-x and the speed x `FLAUT_SPEED`^-x: -1 is the flautando mark's bow, 1 its mirror (twice the force at two thirds of the speed) |
| `tremolo_rate_shapes` | `trem_rate_shape` | a factor on the tremolo's rate (0.3 to 1.1) | the strokes' rate through the note, a whole odd number of strokes kept; bowed tremolos only |

The bow's two shapes act on top of the note's own contact mark, hold their last value until
the next note (which returns to its own over 0.05 s) and join a sounding bow over 0.05 s (a
raised cosine; design); from rest they start where they say.

**Nothing moves without a shape.** The edited Python player is bit for bit the old one on the
94 phrase checks of tests/strings/test_strings_rust_player.py, and the Rust player bit for bit
the Python one with shapes (the phrases `shaped`, `shaped_hand` on the four instruments; 120
tests). `PORTED_SHA256` is updated; no constant was added, so the four `player.json` did not
move and nothing re-fits.

**The session sends the shapes; the blend is gone.** `lower.rs` puts each shaped note's shape in
the request in the take's seconds (`SHAPE_INPUTS`); `Lowered.vibrato_x`, `lower::Line`,
`VIB_JOIN_S`, the take's second performance (`take.rs` `performed`) and
`composer_check.py`'s numpy copy of it are deleted. A cached piece with a shape is rendered
again (its key is its request). What a take can't play is named under it: a vibrato shape with
the player's vibrato off, a bow shape on a plucked or struck note, a tremolo's rate on a note
without a bowed tremolo, a vibrato shape on a note marked senza vibrato.

**The new input against the blend, before it went** (the fingers' places, one stopped note of
1.5 s on each instrument): a depth of 0 is the take without the vibrato to the bit, as the
blend's was; from 0.6 s into the note on, any constant depth is the blend's to 0.0001 c. In
the note's first 0.3 s they part, as designed: the shape is the hand's intent from the landing
on, so at a depth of 1 the finger swings up to 10.6 c wider than the hand's own way in on the
violin (10.0 viola, 9.2 cello, 6.2 bass; the players' settled swings are 15.8, 14.8, 13.6 and
9.6 c). So `"0:1"` is not "no shape": it is the player's depth without its own onset. "The
player's" in the window is no shape, as before.

**A shape on a note the vibrato style leaves still** (passagework: a planned swing of 0)
vibrates at the style's own level, shaped, as a molto mark there starts from it (`lower.rs`
reads the level from the planned swings' reasons, `level_c`). A note marked senza vibrato has
nothing to shape, and the take says so.

**The note the player leaves out is named** (the user's choice). The player has no place for a
note no string reaches with what else is held, and plays nothing there. After a render the
session holds each piece's notes against the player's plan (`render::played`): a note the plan
lacks is listed under the take (`Take.skipped`: its place in the score; the window's last-take
card and status line; `tutti render` prints NOT PLAYED). A test performs every sketch on its
instrument and finds none left out.

**The take's glue is one module** (open call 4): `crates/tutti-strings/src/take.rs` holds what
lies between a performance and the engine (the controls' layout, the pads' forces, the body's
cached step, the output stage). The Python binding and the session both call it; the session's
copy is deleted.

**The format and the window.** Four terms beside `vib_shape`, each with its range
(`vocab::SHAPES`, one reader `shape_of`); the manifests regenerated. On the note's card the
vibrato's depth stays in the head; a section "Inside the note" under it has a row and a graph
for the vibrato's rate, the bow's place, the bow's pressure and (on a note with a bowed
tremolo) the tremolo's rate, each with presets. A plucked or struck note shows none. The
card's head scrolls with the card now (it had grown past half the panel and covered the
sections under it). Driven headless on a second server: presets set and given back, a point
added on a graph, the tremolo's row only on a tremolo, no rows on a plucked note, no page
errors.

**The sound, checked before the ear** (`scripts/strings/composer_check.py <sketch> --notes`, as
"The sound checks"; new sketches: `violin_shapes.ly`, and the violin's two articulation sketches
set a fifth or a twelfth lower for the viola and the cello and on the bass's own strings, each
first one ending with a bar of shapes).
**All pass.**

| sketch | the request | the session's whole take against the frozen instrument | pieces | per note against the module's route |
|---|---|---|---|---|
| `violin_vibrato.ly` | the same (3 `vibrato_shapes`) | -152.2 dB | 1 | 4 notes: 0.00 dB, 0.00 c |
| the same, `--vibrato elman_1919` | the same | -152.2 dB | 1 | 4 notes: 0.00 dB, 0.00 c |
| `violin_shapes.ly` | the same (2 rate, 2 place, 2 pressure, 2 tremolo shapes) | -152.0 dB | 9 | 7 plain notes within 1.51 dB (median 0.60), 2 tremolo notes within 0.51 dB; 25.9 c after the cuts (each piece draws its intonation again) |
| `viola_articulations.ly` | the same (one shape of each of four kinds) | -151.9 dB | 2 | 11 plain notes within 1.50 dB (median 0.08), 16 articulated within 1.03 dB; 1.0 c before the cut, 10.9 c after |
| `viola_articulations_2.ly` | the same | -151.9 dB | 3 | 5 plain notes within 2.91 dB (median 0.06); 16 articulated within 12.3 dB (the harmonic glissando, below) |
| `cello_articulations.ly` | the same | -151.9 dB | 1 | 27 notes: 0.00 dB, 0.00 c |
| `cello_articulations_2.ly` | the same | -151.9 dB | 1 | 5 plain notes within 0.01 dB, 16 articulated within 0.41 dB |
| `bass_articulations.ly` | the same (one shape of each of four kinds) | -151.9 dB | 1 | 11 plain notes within 0.08 dB, 0.8 c; 16 articulated within 0.53 dB |
| `bass_articulations_2.ly` | the same | -151.9 dB | 3 | 5 plain notes within 0.61 dB (median 0.50); 16 articulated within 5.13 dB (the harmonic glissando again, inside a piece; next 2.5 dB) |

The check script lost its numpy blend and builds the shapes from the planned notes as
`lower.rs` does. `tutti-session` has 24 tests, `tutti-score` 16; tests/strings/
test_strings_rust_player.py 120 (94 of them the old phrases, bit for bit); the planner's and the
fill's 25 pass on the regenerated manifests; clippy, fmt and ruff are clean on what was touched.
What a render costs, as measured here (the machine shared with another session's runs for
most of it): the violin's vibrato sketch 12-17.5 s for 17.5 s of music, its shapes sketch 25 s
for 36.5 s, the viola's sketches 126-151 s for 35-41 s, the cello's 204 s for 41.5 s and 500 s
for 35 s (the one with the struck bow, in one piece), the bass's 263 s for 41.5 s and 282 s for
35 s.

**The shapes on the player's controls** (the violin, the player alone, `violin_shapes.ly`; none
of it heard yet): the place to the bridge takes the bow from 27 to 12.6 mm with the force from
0.36 to 0.65 N (the violin's `PONT_FORCE` is 2.0; the viola's 0.7 lowers the force there, the
cello's and the bass's 1.0 leave it), to the fingerboard from 31 to 58 mm; the pressure's
flautando end 0.35 to 0.20 N at 0.19 to 0.26 m/s, its pressed end 0.35 to 0.66 N at 0.18 to
0.13 m/s. A held pressure shape is x 0.50 of the force at x 1.50 of the speed and x 2.00 at
x 0.67 on the violin and the bass at every dynamic; on the viola and the cello the wrappers'
own lean answers the shaped bow, so the ends are x 0.47-0.52 and x 1.8-2.2 of the force.

**The harmonic glissando's 12 dB is the finger model, not the cut's history**
(`scripts/strings/composer_hgliss.py table`; finding 16, open call 10). What was suspected is
ruled out: in the whole take, in the take from the note before and in the take from the note
the hand and the bow are the same in kind (the same string, the same finger's track at a touch
of 0.021, the bow from rest in the same direction), and the level's curve changes nothing. The
takes differ in **which finger they play**: a take that holds a col legno battuto or a snap
pizzicato plays every finger as the clamp (`Instrument::pad_for`; FINGER_PLAN.md: the pad's
landing knock under those strokes is unheard), any other take plays the pad. The sketch has a
battuto in bar 2 and a snap in bar 4; the piece the cut makes from the glissando on has neither.
The glissando's level (dB re 1 Pa, the frozen instrument, unworn), each take under each finger:

| | seed 1 | seed 2 | seed 3 | mean |
|---|---|---|---|---|
| the whole take: the clamp (as played) | -60.6 | -59.1 | -58.5 | -59.4 |
| the whole take made to play the pad | -54.7 | -49.2 | -52.8 | -52.2 |
| the piece from the glissando: the pad (as played) | -48.0 | -49.9 | -48.3 | -48.7 |
| the piece made to play the clamp | -54.5 | -55.3 | -56.6 | -55.5 |

- **The finger model is 7 dB in either take** (7.2 and 6.8): a harmonic's light touch is where
  the pad and the clamp part (a stopped note at the player's 8 ms landing was heard as before
  when the pad was adopted).
- **The rest, about 4 dB in the mean (-0.7 to +6.7 by seed), is each take's own performance of
  the note, and nothing else.** The piece played with the whole take's controls over the note
  (0.28 s before it to 0.2 s after), under the same finger, is the whole take's to 0.1 dB: -54.7
  against -54.7, and without the player's variation -57.2 against -57.2. Nothing sounding
  before the note moves it 0.0 to 0.7 dB. So the earlier notes leave nothing in the instrument
  that matters here, and carrying the hand's position or the bow's direction over a cut (open
  call 10's second choice) would not have fixed it. Of seed 1's 6.7 dB the bow's force over the
  note carries 4.7 and its place 2.0 (each take draws its own wander: 0.177 against 0.200 N at
  the start).
- **The note is fragile in itself.** Without the player's variation it sounds for a quarter of
  its length and dies (by quarter -51, -82, -89, -93 dB): the bow's noise and wander keep it
  sounding, so under the pad it moves 5.5 dB between seeds in one take (the clamp: 2 dB).
- **What follows for the composer:** a take's finger model is decided by the whole take. A
  battuto or a snap placed anywhere in a piece turns every finger in that piece from the pad to
  the clamp, and a cut turns the pieces without one back. The viola's second sketch shows the
  same +12.3 dB on its glissando (not taken apart there). FINGER_PLAN.md's adoption record
  has the size ("the harmonic glissando 2-6 dB louder" on the pad; here 7): the pad's
  glissando is today's instrument, the clamp's is what a take with a battuto or a snap still
  plays. The glissando was fitted to the Philharmonia violinist under the clamp (2026-12-09)
  and has not been held against him on the pad.

To hear (reports/strings/composer/hgliss/, `composer_hgliss.py listen`; -20 LUFS each):
`bar7_pad.wav` and `bar7_clamp.wav` are the glissando's bar alone (the glissando, then the
fingered tremolo), one performance under the two fingers; `sketch_pieces.wav` is the sketch as
the window plays it (three pieces, the glissando on the pad), `sketch_one_take.wav` the sketch
as one take (the clamp throughout). The choice is open call 10.

**Wrong or short, found this round:**

18. The handoff planned the vibrato's shape as needing no join (each finger keeps its note's
    depth), and that holds. The bow's two shapes act on a bow that is already sounding: a note
    that starts at another place or pressure than the bow has would jump, so they join over
    0.05 s (design) and the next unshaped note returns over the same.
19. `"0:1"` was taken to mean "the player's own". It is the player's depth without the hand's
    own way in (up to 10.6 c wider in the first 0.3 s). No shape is the player's own.
20. The first ranges of the two rate shapes reached past what players do (a tremolo x 2 is 26
    strokes a second against Moelants 2004's 15 in all; the vibrato's range had no source). Now
    the vibrato's rate x 0.75 to 1.35 (the top is the violinists' measured molto, x 1.32; the
    bottom design) and a tremolo's x 0.3 to 1.1 (Moelants's 3.5 to 15 against the players' own
    11.7 to 13.6: an unmeasured tremolo is already near a player's fastest, so a shape mostly
    slows it).
21. The pressure shape changes the bow's speed, and the bow plan does not know: a flautando
    shape uses up to 1.5 x the bow the plan allotted the stroke, a pressed one two thirds.
    Unmeasured against the bow's length on long notes.
22. Finding 16 named the bow's direction and place as suspects for the glissando: wrong. It is
    the take's finger model (above), which no check held equal: the per-note comparison of
    pieces against the whole take compares the pad with the clamp wherever the sketch holds a
    battuto or a snap.
23. The card's head was fixed at the top of the panel; with the new section it covered what
    lay under it. It scrolls with the card.
24. A take at -20 LUFS can peak past full scale: the viola's second sketch peaks at 1.86 (its
    struck and snapped notes), and the browser clips what the float file holds. Not handled
    (open call 12).

**Not heard yet:** every one of the four new shapes (the vibrato's own shape was heard through
the blend; through the player it is `violin_vibrato.ly` in the window), the articulation
sketches of the viola, the cello and the bass through the session, and the glissando's files.

### The rehearsal (2026-12-14/15)

The user's call (2026-12-14, on the bowing study's rehearsed starts,
docs/strings/BOWING_RANGE_PLAN.md "Adopted"): "I do like rehearsal, but if this costs multiple
takes, perhaps this could be a thing we turn on conditionally in the composer app when we need
to clean up a passage". So it is an action, never a setting:

- **The chip "rehearse starts"** (the range, else the selected notes, else the part) says
  what it will compute and asks first. `POST /api/rehearse {part, notes}` runs it as the
  background job (`kind: "rehearse"`, the render's progress and cancel); `GET
  /api/rehearse/estimate` is its cost. `tutti rehearse FILE [--notes I..J] [--write | --save
  OUT.ly] [--before A.wav] [-o B.wav] [--report R.json]` is the same from the command line.
- **What it does** (`tutti_session::rehearse`, `config/strings/rehearse.json`): each note that
  starts from rest is tried with the player's own start and the instrument's gestures (the
  cello four, the bass five), each in a whole take of its piece, the takes side by side; the
  string's slips are read in each; a note keeps the gesture whose start was cleanest by 10 ms
  or more.
- **What it leaves:** the kept gestures as the notes' `start_x` and `attack_x` (edits like the
  user's own, one undo step: `Session::pin`), so the cost is paid once and the gestures are
  in the score; the passage as rehearsed in the take cache (the render that follows joins
  it); a report per note (the start before, now, the gesture kept). A note whose `attack_x`
  or `start_x` is pinned is left alone: give the field back to rehearse it again.
- **A start is a draw.** The tries play the pieces a render of the whole part plays, whatever
  notes were asked for (a range cut inside a piece is another performance, so the job's take
  is the rehearsed pieces, first to last). The take with every kept gesture is played once
  more and measured: the report's "now" is that take, and a note can come out worse than its
  try promised (the cello's test phrase: three notes of eight, by 16-31 ms).
- **Cost:** a take of the passage's pieces per gesture, one for the player's own and one to
  check (the cello: 6 takes, 37 s for 10.8 s of music on 8 cores; the bass 7 takes, 95 s for
  11.8 s).
- Not heard in the window yet. Open: the rehearsal by forking the engine at each start
  (the plan: docs/strings/START_FORK_PLAN.md; a fraction of the takes; an engine refactor,
  the user's call).

### The clarinet (2026-12-15, docs/woodwind/WINDS_RUST_PLAN.md WR4)

The session's first wind, Rust end to end (the player `tutti-woodwind`'s `player`, the frozen
`config/woodwind/clarinet/player.json` and `instrument.json`):

- **The library** holds a strings instrument or a wind (`library::Kind`, by the manifest's
  family). A wind has the timing planner alone (`tutti-plan`'s `plan_timed`), its own style
  (`config/styles/woodwind/clarinet.json`), its own lowering (`lower_wind.rs`: the line of the
  player's notes and marks; WINDS_RUST_PLAN.md "Status", WR4, for every rule) and its own take
  (`wind.rs`), its pieces under their own key (`TUTTI_WIND_HASH`): the strings' code, takes and
  cached pieces are untouched.
- **In the window** the clarinet is listed with the strings; a part plays with directions off,
  as the strings'. The knobs a wind doesn't read (fingering, bowing, slides, vibrato, the bow
  starts' and landings' degrees, the player's wander and vibrato) are not shown for it; the
  seed is. "Rehearse starts" is refused (it tries bow starts). A note outside the chart is
  named under the take. A part with grace notes is edited in the score text, not the grid, as for the strings.
- **From the command line**: `tutti render SCORE.ly --part P` (mono), `--channels F.wav` (the
  18 channels: the holes' nine, the bell's nine), `tutti request` (the player's line), `tutti
  play LINE.json --instrument clarinet [--native F64]`.
- **Checked**: the session's line is `clarinet_player.controls` + `clarinet.simulate` to the
  bit, the take as heard to -142 dB (`scripts/woodwind/clarinet_session_check.py`,
  `data/scores/sketches/clarinet_marks.ly`). Not heard in the window yet.

## What exists to stand on

| piece | where | state |
|---|---|---|
| the score's model, text and JSON | `crates/tutti-score`, `tutti/score/` | built: parse, format, unfold, fill, provenance, edits with addresses and guards |
| every term and what each instrument plays | `vocab.rs`, `config/strings/*/manifest.json` | built for the four strings (about 33 terms built each); none for winds, brass, harp |
| the planners with reasons and pins | `crates/tutti-plan` (timing, bowing, gestures, vibrato, fingering) | built, a command line with JSON out |
| the player | `crates/tutti-strings/src/player` (`Request` -> Controls) | built, Rust, the default |
| the engine | `crates/tutti-strings` (the specs in `config/strings/*/instrument.json`) | built, Rust: about 1-1.5 s per second of music a part with the finger as a body |
| the views | `mockups/violin/*.html`, `violin_core.js` | live mockups in HTML and SVG; their logic is a JavaScript stand-in for the player's own answers; nothing plays |

All of it is on main since 2026-12-12 (the `strings-rust` branch merged).

## What is missing (to do first)

As written before the build; since 2026-12-12: 1 in part (8 terms), 2 done for the violin, 3 not
started, 4 done for simple parts, 5 done, 6's housekeeping still open.

1. **The lowering: a planned part to the player's `Request`** (STRINGS_RUST_PLAN.md SR8,
   SCORE_FORMAT.md "Lower"). Nothing maps the planned fields to what the player takes; the
   closest script (`scripts/strings/gestures_listen.py`) lowers by hand only the notes, staccato
   and the gestures. Without it the app's Render plays the notes and ignores most of the
   inspector. New code in Rust, tested against the player's `Request` on the pieces we have.
   One rule it must carry (2026-12-12): joined notes' keys overlap 10 ms as
   `tutti.strings.violin.score`'s do; a key that goes up exactly as the next goes down is read
   by the player as the bow leaving, and a falling note's finger then lifts 0.23 s late.
2. **One call from a score to a take, in Rust** (SR8's other half): text -> fill -> plan -> lower
   -> perform -> engine -> 48 kHz audio, no Python. Its home is SR8's open decision; proposed
   below.
3. **The player's answers as calls** (VIOLIN_COMPOSER.md "The player answers, not the UI"):
   `places(m)`, double stops, chords, harmonics, the reach from one place to the next in a given
   time. The planner's and the hand's library functions exist (`fingering::candidates`,
   `Hand::chord_places`, `natural_harmonic`, `artificial_harmonic`); no call exposes them. The
   plan and its reasons are already calls.
4. **Editing as operations on the model.** The format has edits addressed from outside the music;
   inserting, moving and deleting notes are text today. The app needs them on the model, with the
   text written back unchanged elsewhere.
5. **Takes that don't start over.** No audio is cached. A phrase of 10 s takes about 10-15 s to
   render a part, so an edit to its last bar must not cost the first three again: a take is cut
   where the instrument is silent (rests, the ring died), each piece keyed on what it plays
   (notes, fields, seed, style, the engine's hash) and reused.
6. **Housekeeping before any of it:** the worktree's finished work committed and merged (the
   finger as a body, the landing's cap and gesture: done 2026-12-12), so the app
   starts from one tree. Still to do: the manifests lack the vocabulary's `divide` and `tonic`; four stale
   lines (the "13-16 x real time" of the Python engine, SCORE_FORMAT.md's "not built yet" list,
   CLAUDE.md's "the orchestration suite ... nothing built", the missing NATIVE_APP_PLAN.md).

## The shape proposed

**A core in Rust with no window, and a window over it.**

- **`tutti-session`** (a new crate, the library SR8 was waiting for a home for): a session holds a
  score, and answers
  - `open` / `save` (score text),
  - `edit` (insert, move, delete a note; set or clear a field on a note, a span, the part; all
    undoable),
  - `view` (the filled and planned part as JSON: each note's fields with their provenance and
    reasons, the findings),
  - `ask` (places, double stops, chords, harmonics, reach),
  - `render` (in the background, with progress; cached pieces reused) and the audio.

  It links `tutti-score`, `tutti-plan` and `tutti-strings` directly. A command line over the same
  calls (`tutti render x.ly --part vn -o take.wav`) is SR8's render, and what the tests and the
  listening scripts use.
- **The window** talks to the session only through those calls, so it can be replaced without
  touching the music.

**The window: two ways** (the user's call, decision 1):

- **A. The mockups made real: the session behind a local server, the views in the browser.** The
  four HTML and SVG views exist and are live; their JavaScript stand-in is swapped for the
  session's answers, and the browser plays the audio. Fastest to the first phrase heard; every
  later view starts as a mockup anyway. Costs: a small HTTP layer (one dependency in the server
  binary), a browser tab instead of an app window (a native shell can wrap it later).
- **B. A native window from the start (egui, ORCHESTRATION_PLAN.md OR6-OR7).** One Rust program,
  as the plans say the app ends. Costs: the staff, the lanes and the fingerboard drawn again in
  egui before anything is heard, and each new view designed twice (a mockup, then egui).

Recommended: **A now, B when the views have settled.** The session is the same either way, and
nothing in A is thrown away but the thin server.

## Steps

- **C0, housekeeping:** commit and merge `strings-rust` (done 2026-12-12); still to do: fix the
  stale lines, add `divide` and `tonic` to the manifests.
- **C1, the lowering and the render (SR8):** `tutti-session`'s `render` for one part; every built
  term reaches the player; checked term by term against the player's `Request` from today's
  Python paths on the pieces we have (the Danse arabe's parts, the articulation sets), and by ear
  on one phrase per instrument. **In part (2026-12-12):** the render, and the terms
  `landing_listen.py` lowers (the notes, the level, slurs, `attack_x`, `landing_x`), checked on
  the violin. **The second round (2026-12-12):** the strokes, the level's curve inside a note,
  chords, the plucks, the wood, contact, the mute, trills, tremolos, harmonics, string pins and
  bow directions, the requests and the sound checked ("The sound checks"). **The third round:**
  the vibrato planner's notes and a note's own vibrato shape, checked the same way; a plain
  phrase checked on the viola, the cello and the bass. **The fourth round:** the vibrato's
  shape as the player's own input and four more shapes inside a note (the vibrato's rate, the
  bow's place and pressure, a tremolo's rate); the articulation sketches checked on the viola,
  the cello and the bass. Next: the fingering planner's places and slides and `\glissando`; the
  marks left (staccatissimo, fermata, ornaments); the tempo drawn (the timing planner's).
- **C2, the session:** open, edit, view, ask, save; the edit operations with undo; the tests on
  the format's own examples. **Done but `ask`** (12 tests); tuplets, grace notes and repeats in
  the grid's edits are open.
- **C3, takes that don't start over:** the cut into independent pieces, the cache, progress.
  **Done**; since the second round a cut stands only where the piece's ring has died (the user:
  quality before the cost of an edit), unmeasured on real takes yet.
- **C4, the first window:** the grid, the inspector (the note card filtered to what is built), the
  knobs, render and play with a playhead. One instrument at a time, the four strings. **Done for
  the violin**, with the audition tone, the render range and the pieces' strip (the user's
  additions). Open: the timing and vibrato knobs' amounts, the reach shading, the staff.
- **C5:** the lanes and the fingerboard panel; findings with one-click fixes ("plan and tell").
- **C6:** several parts and the mix (STRING_SECTION_PLAN.md's sections included).
- **C7, the other families:** each needs a manifest, a lowering to its own player and its
  playability answers (COMPOSER_SCOPE.md's order: brass, harp, woodwinds).

C1 to C3 have no window and are useful alone (every listening script becomes a score file and
one command).

The order the user chose (2026-12-12, decision 7): a thin slice end to end first (the real part
on the grid with the inspector; Render with a playhead lowering what `landing_listen.py` lowers,
checked against the Python path), then the lowering widened term by term, then editing, then the
cache. The slice is built with the editing and the cache already in it; widening the lowering
(C1) is what is left of that order.

## Open calls (the user's, from the build)

1. **The gestures' degree in a new take:** 0 now (every bow start and landing by the player's
   rule, as today's scripts play); 1 is the measured spread, unheard. A knob in the window.
2. **The cut:** answered (decision 8). Left open inside it: the ring's floor, -60 dB under the
   piece's loudest 50 ms (`render::RING_DB`, design), and the 1.2 s tail it is measured in.
3. **Each piece's draws:** every piece starts the player's draws from the take's seed, so two
   different pieces share their first notes' intonation offsets (a repeated piece gets the next
   seed). The user (2026-12-12) is not concerned with the seed matching Python's, so a seed from
   the piece's own content is free to be done; not done yet.
4. **The take's glue shared with the binding:** done in the fourth round
   (`crates/tutti-strings/src/take.rs`; the binding and the session both call it).
5. **The cache's place:** `cache/composer/takes/` in the repo's folder (ignored by git), raw
   float files keyed by hash, never cleaned yet.
6. **A level point's reach** (finding 10): a new point bends the line from the point before it.
   The other choice: adding a point also pins the line's value at the previous note or bar, so
   only the stretch near it moves.
7. **The manifests' stale lines:** `tonic` is still missing (C0; `bow` and `divide` are in
   since the third round).
8. **The vibrato's shape in the player:** done in the fourth round (the user, 2026-12-12: "we
   should definitely build this into the player"). It awaits the ear through the player
   (`violin_vibrato.ly` in the window).
9. **What else moves inside a note:** the user chose all four of the player's (the vibrato's
   rate, the bow's place, the bow's pressure, the tremolo's rate): built in the fourth round,
   per note like the vibrato's shape. Left: **the tempo drawn** (a rit. or accel.; the timing
   planner's, no engine edit).
10. **A take's finger model is the whole take's** ("The fourth round", "The harmonic
    glissando's 12 dB"; this call was "a piece starts the player from rest", and the cause
    turned out to be another): a battuto or a snap pizzicato anywhere in a piece makes every
    finger in it the clamp, every other piece plays the pad, so a cut (or adding such a note)
    moves a harmonic's light touch by 7 dB. To hear first: reports/strings/composer/hgliss/
    (`bar7_pad.wav` against `bar7_clamp.wav`). Then the choices:
    - leave it, and know it;
    - the session plays struck and snapped notes apart, as it already does the mute and the
      wood: a piece that holds them is played twice (those notes on the clamp, the rest on the
      pad) and spliced. No engine change; such pieces cost twice; the whole take then differs
      from the Python path's by design;
    - the pad under battuto and snap in the engine (FINGER_PLAN.md's open item): the real fix,
      an engine change with its own listening.
    Beside it: the harmonic glissando was fitted to the Philharmonia violinist under the clamp
    and plays 7 dB louder on the pad (FINGER_PLAN.md's adoption noted 2-6 dB); it has not been
    held against him on the pad. A piece still
    starts the player from rest (the hand in first position, the bow as at a take's start);
    on every note measured that moves a note as another seed does, so nothing is carried over
    a cut.
11. **The new shapes' ends and ranges, unheard** ("The fourth round"): the pressure shape's
    pressed end is the flautando mark's mirror (design: twice the force at two thirds of the
    speed); the vibrato rate's bottom (x 0.75) is design; the bow's shapes join over 0.05 s
    (design). `violin_shapes.ly` plays each; the ear decides what stays.
12. **A take at -20 LUFS can peak past full scale** (the viola's second sketch: 1.86, its
    struck and snapped notes): the file is float and holds it, the browser clips it. The
    choices: say so under the take, or bring such a take under full scale (then it is quieter
    than -20 LUFS, and comparisons across takes are no longer loudness-matched).

## Decisions (answered)

1. **The window:** A (the mockups made real in the browser over a local server), B (egui from the
   start), or A then B (recommended). **The user (2026-12-12): A, "the html version of the UI".**
   A native window later is not decided.
2. **The first screen:** the grid with the inspector (recommended: it is the user's sentence,
   "place notes ... modify the phrase ... render"), or the lanes first (VIOLIN_COMPOSER.md's main
   view; better for strings' choices, more to build before the first sound). **The user
   (2026-12-12): the grid with the inspector.**
3. **The inspector's scope:** only what the instrument plays (recommended for the first version:
   everything shown can be heard), or the whole vocabulary with "not built" marked
   (VIOLIN_COMPOSER.md's open decision 3). **The user (2026-12-12): only what the instrument
   plays, from its manifest; a term that doesn't reach the player yet is marked "not lowered
   yet".**
4. **When to render:** on a button (recommended first: a take is 10-15 s a phrase, and the
   machine is shared with other work), or by itself after each edit. **The user (2026-12-12): on
   a button, the take marked stale after an edit; a selection or a marked range rendered alone;
   what is rendered and unchanged is never computed again ("dirty"), which matters most once
   several instruments play.**
5. **Where the session lives:** a new crate `tutti-session` with the command line `tutti`
   (proposed), or inside `tutti-strings` (STRINGS_RUST_PLAN.md decision 3's other option; it
   would tie the session to one family). **The user (2026-12-12): `tutti-session` with `tutti`,
   the server in a second small crate, `tutti-app`.**
6. **Merging first:** commit and merge `strings-rust` to main before C1 (recommended), or build
   C1 on the branch and merge later. **The user (2026-12-12): merge first, then a new worktree
   for the app.** Done.
7. **The order:** a thin slice end to end first, or C1-C3 before any window. **The user
   (2026-12-12): the thin slice first.** Also the user's (2026-12-12): a sound when a note is
   added or changed, so its pitch is heard ("an incredibly simple sound, even a pitched tone" at
   first, later "a discounted version of the actual instrument"); and the mockups' look and
   function are free to be improved on.
8. **The cut, the seeds, the dynamics (the user, 2026-12-12, after the first takes):** quality
   and "the organic texture" come before an edit's cost: where notes and ring run into each
   other the passage is played as one, and recomputing longer passages is accepted. A take that
   sounds different from Python's because of its seed is fine. Dynamics are a line under the
   passage with points to add, raise and lower, not a value per note.
