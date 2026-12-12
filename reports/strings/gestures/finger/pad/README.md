# The stopping finger as physics: the pad (2026-12-11)

The plan: [docs/strings/FINGER_PLAN.md](../../../../../docs/strings/FINGER_PLAN.md). State:
**adopted, the default on the violin, the viola, the cello and the bass** (`FINGER_MODEL = "pad"`;
the user on the listening sets, 2026-12-11: "everything sounds fine to me. I think we can adopt
this and get it into the rust engine"), in Rust end to end with the Python as its reference
("Adopted" below). Below, "today's finger" is the clamp it replaced (`FINGER_MODEL = "press"`:
`FINGER` alone on the player's press ramp), which the pad still seats the string into. The violin
first; the viola, the cello and the bass in "The other strings".

## Adopted (2026-12-11)

- **The default route plays it in Rust.** The instrument's spec holds the pad
  (`tutti/strings/spec.py` "pad", `crates/tutti-strings/src/spec.rs` `PadSpec`: the fingertip,
  how the press tracks are read, the stretch and the grids' room), so `ENGINE = "rust"`
  (`spec.play`) builds and runs it; the frozen specs (`config/strings/*/instrument.json`) are
  re-frozen with it.
- **The press tracks are read in Rust** (`pad::forces`, the port of `pad.forces`): a take that
  brings no forces gets them there. On the four instruments' test phrases the port gives the
  reference's places, forces and landing speeds bit for bit.
- **The bass's C extension plays beside the pads.** Its gate, keys and damping touch are clamps
  in the same take (`pad.clamps_past`; a NaN force is the engine's clamp), and the board's line
  under the fingertips ends at the gate (`Pad.length_m`). A stopped E-string note under a
  fingertip with the gate closed agrees between Python and Rust (`test_bowed_rust.py`).
- **Three kinds of take still play the clamp** (`spec.rs` `pad_for`, the instruments'
  `simulate`):
  - a take with torsion (the pad with torsion isn't built; torsion is off on every instrument,
    a study option);
  - **col legno battuto and snap pizzicato**, where the strings' vertical polarization drives
    the body. There the fingertip's landing knock and the board beside it would sound (the
    viola's battuto: 1.77 N on the board against 0.087 N, the radiated peak +3.5 dB), which
    nobody has heard: the listening sets had neither stroke. It waits for the arm's inertia
    ("Found on the other strings").
- **A fault found at the adoption, in how the press tracks are read: every re-placed finger let
  go for one sample.** A "jump" (a lift and a new landing) was any move faster than 5 m/s, which
  at 96 kHz is 52 um in one sample, so the player's intonation re-placements (0.2-6 mm in one
  sample at a note's start) each lifted the finger and landed it again. Found by
  `tests/strings/test_violin_pizz.py`: the pad's pizzicato was 6 dB quiet and the lift made a
  pull-off as loud as the pluck. Now a jump is a step longer than the fingertip's own width
  (`pad.jump_m`, 8-16 mm by instrument), in Python and Rust.
  - **The listening files the user approved were made with this fault.** Re-rendered since. The
    plain takes (every technique's numbers, the slow presses, `_plain/`) are the same to the
    sample: they have no re-placements. The phrases with the player's variation moved: the
    50 ms level by a median 0.1-0.5 dB, most at their ends, where the last lift's ring fell
    4 dB on the violin and the viola, and on the cello a pull-off as loud as the notes (at
    8.55 s) is gone.
- **The fingertip seats the string where it is** (found after the fix; the pad's own doing, with
  or without vibrato and the player's variation). A finger that lands on a string already
  sounding takes it at that instant's displacement: in a slurred whole step on the violin's D
  the second finger seats it 0.16 mm aside, and the two fingertips then hold 0.33 N and
  -0.29 N sideways, still there after the bow has left. Letting go plucks the open string: the
  lift after the last note rings 17-20 dB under the bowed note (the clamp, a spring to the
  string's rest line: 41 dB under). The same under a pizzicato (the left finger lands 3-12 ms
  after the plucking finger starts to pull): a damped note's residual is 8 dB under the ringing
  note, the clamp's 14 dB, and `test_violin_pizz.py`'s bound went from 10 dB to 6 dB for it.
  Plausible for a real finger (nothing centres a string pressed to the board), its size
  unchecked against a player. Hear it at the end of `listen/pad_close_008ms.wav` (7.8 s),
  `viola/phrase_pad.wav` (7.7 s). **Heard by the user as a fault and removed (2026-12-12):
  "The lift's pull-off" below.**
- The comparison renders of the old finger (`*_press.wav`, `press_close_*.wav`) were deleted at
  the adoption; `scripts/strings/finger_pad_*.py` make them again (they set `FINGER_MODEL`).
- What moved audibly, from the tables below (re-measured after the fix: unchanged): trills
  4-13 c flatter, the harmonic glissando 2-6 dB louder, the violin's artificial harmonics
  4.6 dB quieter, the lift's ring above. A take costs ~1.5-2.3 x the clamp's time (0.9-1.4 s
  per second on the larger instruments; the second polarization).

## What was built

- **The string stretches** (`engine.simulate(stretch=)`, `crates/tutti-strings/src/pad.rs`
  `Stretch`): Kirchhoff-Carrier's uniform tension rise E A dL / L from the string's length in
  both polarizations, each sample. The grids are built with 5 % of room (`pad.STRETCH_ROOM`,
  `fd.build(h_scale=)`); the rise is capped at the grid's stability bound (`fd.tension_cap`:
  6.8 % on the D, 8.2 % on the E; the largest rise seen in the takes is 0.15 %).
- **The fingertip is a body** (`engine.Pad`): 6 g under the player's force, landing at a speed,
  its pulp a stiffening spring with loss (N = b / m (exp(m c) - 1), Pawluk & Howe's form), pushing
  only. It pushes the string down in the vertical polarization.
- **The board stops the string** under the finger: a one-sided contact through the finger's own
  footprint, so the stop glides between grid nodes.
- **The grip on the bowed polarization** grows with the press: the pulp in shear while the string
  hangs in the pulp, the clamp once the board takes 0.5 N (`PAD_SEAT_N`), both limited by skin
  friction. Fully seated it is exactly today's fitted finger (`violin.FINGER`, 1.1e5 N/m,
  30 kg/s), so today's stopped decays hold.
- **The player's force** (`pad.forces`) reads today's press track as a force, a stand-in until
  the player gives forces itself (F3):
  - up to a press of 0.3 (`PRESS_SEAT`) the force rises to what holds the string on the board
    there (T h (1 / a + 1 / b), 1.6-3.4 N on this violin); above it the force on the board
    rises to `HOLD_N` 2.7 N (Kinoshita & Obata 2009's average);
  - a finger that reaches the board is placed farther from the bridge by its own stop's
    sharpening (a player places by ear); a touch stays where it was asked;
  - a landing's speed is at most 0.5 m/s (`TAP_MIN_S`);
  - a pressed finger that jumps along the string by more than its own width in one sample lifts
    and lands again (`pad.jump_m`: `FINGER.width_m`, 8-16 mm by instrument).
- **Rust:** `pad.rs` with `Model.pad` / `Model.stretch`; `tests/strings/test_bowed_rust.py` has
  five new agreement tests (stretch alone, the pad bowed at 8 and 60 ms on both vertical ends,
  under a pizzicato, under a snap), Python against Rust to 1e-6 of each output's peak. The Rust
  engine plays the phrase at 0.7-1.7 s per second; Python's needs ~55 s per second.

Every value's source is in `tutti/strings/violin/pad.py`'s comments. Provisional (model
knowledge, to verify against the papers): the pulp law's numbers, the fingertip's mass, the shear
ratio, skin friction, the seat force, the core's share of E A.

## Checks (`scripts/strings/finger_pad_check.py <what>`, the JSON beside this file)

| check | result |
|---|---|
| `static`: a held stop | the board takes 2.6-2.7 N (the 2.7 N asked for); the tension's rise within 1 % of the analytic |
| `stretch`: plucks of 0.5-4 mm | stable; a 4 mm pluck on the E starts 4.4 c sharp and settles, on the D 0.6 c |
| `q`: S08 Table VI (stopped / open decay 0.661) | today's finger 0.655, the pad 0.656 |
| `tune`: plucked stops, one string on a rigid bridge | G, D, A: within 0.1-2 c of today's finger, except on the harmonics' nodes (+12, +19, +24), where the far side of the string rings in today's model and the two differ by 2-7 c. Hold force 1 / 2.7 / 5 N: no change (0.01 c) |
| `bowed`: bowed stops on the whole violin | G, D, A: within 0.1-2.6 c of today's finger. E: see below |
| `touch`: the open D bowed, a finger at a steady force | 0.05-0.4 N: 2-18 dB quieter and darker, the pitch near the open string's; 0.8 N: between two pitches (60 c of wobble); 1.2-2 N: a soft stop 37-62 c under the note; from 2.5 N the board holds the note within 0.5 c |

**The E string.** Both fingers scatter by position on the E: bowed on the whole violin today's
finger reads -17 to +8 c around the violin's own offset, the pad -14 to +8 c, on different
notes. The tension's rise matches the analytic on every stop (sharpening 3-30 c by position,
compensated by the placing). The likely cause (an estimate, not tested): the finger's footprint on
the E's coarse grid, 8 mm on nodes 4.4 mm apart, whose centre misses the asked place by up to
~0.5 mm. It is in today's violin, not the pad's doing; a footprint that keeps its centre should
fix both.

## Listening (`scripts/strings/finger_pad_listen.py`), all at -20 LUFS

In `listen/` (the old finger's takes, `slow_press_press.wav` and `press_close_*.wav`, were deleted
at the adoption; the script makes them again):

- `slow_press_pad.wav` (`--slow`): the symptom alone. The open D bowed;
  from 0.8 s the first finger presses the E over two seconds, holds, lifts over 0.6 s.
  The pad (`slow_press.json`): 0.8-1.2 s the note fades to -25 dB and darkens, its pitch creeping
  up from the open string (the pulp on the string); 1.3-1.6 s a soft stop at -18 dB gliding from
  +133 to +154 c above the open string (the string hanging in the pulp); 1.7 s the board, and from
  1.8 s the note, steady. The lift runs it backwards. Today's finger is at the note within
  0.1-0.4 s (a press of 0.07-0.22), with nothing in between.
- `pad_close_008ms.wav`, `_100ms`: the probe's phrase (a slur up five notes and back, the same
  on separate bows, a slow slur a whole step up) with the finger's force rising over that
  time.
- **The landing's longest time is 100 ms** (`player.FINGER_CLOSE_MAX_S`, Python and Rust; the
  user on this set at 8 / 100 / 250 / 500 ms, 2026-12-11: "100ms is a good max length for the
  finger placement, things start to fall apart after that"). A slower landing asked of the
  player lands in 100 ms. The 250 and 500 ms files were deleted; the script still makes them
  (`--close 250,500` lifts the cap for the study), and their rows stay in the screen below.
- The tap study (`pad_tap_close_*.wav`: the same on the body's own vertical answer,
  `pad.VERTICAL_BODY`, where the landing's tap reaches the body) was heard by the user
  (2026-12-11): "a pluck twang thing at the end of the notes". That is the open string
  plucked as the finger lets it spring up off the board (the last lift at -19 dB, over the
  note's -22 dB; the adopted pad -32 dB there): the fingertip lets go too abruptly, the
  lift's side of the landing's knock. Deleted; `--variants pad_tap` makes them again. It also
  changes every decay (below), so it was a study, not a candidate.
- `_plain/`: the same without vibrato or the human variation (the measurement's takes).
- The slow press's held note stands still because these two files have the player's variation
  off (`natural=False`: no wander of the bow, no rosin grain). A study of more variation on a
  held note (the bow's force, place and speed tied together, the hair's patches, a tremor, the
  spreads measured from a motion capture; 17 takes) was heard by the user (2026-12-11): no
  difference worth having. Scrapped, its scripts and renders deleted; the player's variation
  stays as it is.

The screen (`listen/screen.json`, plain takes):

| landing time | the string on the board after | the new pitch held after (pad / today) |
|---|---|---|
| 8 ms | 9-14 ms | 16-80 ms / 14-66 ms |
| 100 ms | 52-70 ms | 62-122 ms / 44-102 ms |
| 250 ms | 114-167 ms | 136-198 ms / 94-168 ms |
| 500 ms | 219-329 ms | 232-372 ms / 148-296 ms |

At 8 ms (the player's default) the pad and today's finger agree: a fast finger is unchanged. A
slower finger is now quieter and darker until the board takes the string (at 500 ms the old note
fades and darkens), then the note comes within ~50 ms. At 500 ms the phrase's 300 ms notes are
nearly over before the finger is down: that landing time only makes sense on the slow slur at
the end.

What to listen for: in `slow_press_pad.wav`, the three stages (muffled, the glide, the note); in
the phrase, whether 100 ms now sounds like a lazy finger and 8 ms like today's.

## Everything else the left hand does (`scripts/strings/finger_pad_arts.py`)

Each technique played with today's finger and with the pad, the player's variation off; the
pad's takes in `arts/<case>_pad.wav`, both fingers' numbers in `arts/arts.json`.

| technique | the pad against today's finger |
|---|---|
| expressive slide, notated glissando | both notes within 1 c and 0.2 dB; the slide itself -0.5 / -0.3 dB |
| natural harmonics (A5, B6) | within 0.7 c and 0.2 dB |
| artificial harmonic (G6) | in tune (1 c), **4.6 dB quieter** |
| harmonic glissando | +2.3 dB (the touch's law fitted on it, `TOUCH_EXP`) |
| trill | the same level; **both notes 3.7-3.9 c flatter** |
| left-hand pizzicato (two pull-offs, an open string) | the same pitch, 0.1-1.3 dB quieter |
| pizzicato (D, D, A, E strings) | the same pitch and ring on D and A; the E's stop -6.9 c (the E's scatter) |
| double stops (a flat-finger fifth, a third) | within 0.3-2.5 c, the same levels |
| vibrato | the same swing (28.5 c against 28.7) and centre |
| the careful lift after the bow leaves | the tail 0.8 dB quieter |
| an E-string scale with a shift, separate bows | every note speaks at its pitch with both; the tone is uneven note to note with both (today's E+5 9 dB over its neighbours, the pad's D#6 with its fundamental 15 dB down) |

Three faults found by these and fixed in `pad.forces`:

- **A slide left the board.** With the press as a plain share of the full force, the player's
  sliding press (0.35) was under the seat force: the string hung in the pulp and the slide was
  6 dB down and muffled. Now a press of 0.3 is the string on the board (`PRESS_SEAT`), so a slide
  rides the board lightly (0.2 N).
- **Fingers arriving with their press already full hit the board at 4 m/s** (36 N under a
  pizzicato's stop). The landing speed is now at most 0.5 m/s.
- **At a shift between detached notes the player moves the whole hand at once** (24-32 mm in one
  sample, every finger still pressed): the fingertips met the board at the new place with 27 N.
  Such a jump is now a lift and a landing (8 N at most, a landing's knock).

Still different, not fixed: the artificial harmonic's 4.6 dB (not the touch's force: the same
at every touch tried; the pulp's grip is a spring with friction where today's touch is a plain
damper), and the trill's 4 c (a finger resting lightly above the stop flattens the note a
little; the phrase shows the same 5-10 c dip as a finger arrives).

## The other strings (viola, cello, bass)

Each has the switch (`viola.FINGER_MODEL`, `cello.FINGER_MODEL`, `bass.FINGER_MODEL`; "pad" since
the adoption). The instrument plays its own strings, body, bow and fitted stop, with the pad's
fingertip, board and forces from its spec; on the Python reference `pad.extras` adds them to the
instrument's own `simulate`.

What each uses (`tutti/strings/violin/pad.py`, every value's source in its comments):

| | viola | cello | bass |
|---|---|---|---|
| the seated stop (today's fitted finger) | 3e4 N/m, 40 kg/s | 5e4 N/m, 100 kg/s | 1.15e5 N/m, 200 kg/s |
| the board | `viola.BOARD` | `cello.BOARD`, new: its end 0.11 m from the bridge, 5.5-8 mm high there (provisional: a luthier's set-up from model knowledge) | `bass.BOARD` |
| the hand's forces x the strings' mean tension over the violin's (`pad.scale`, provisional: design) | x 0.84: 2.3 N on the board | x 2.4: 6.4 N | x 5.2: 13.9 N |
| what holds the string on the board (T h (1 / a + 1 / b)) | 1.4-2.9 N | 2.6-5.6 N | 3.2-9.8 N |
| the strings' stretch (`pad.STRETCH_ON`) | on (E A from the violin's strains at pitch, by analogy) | **off** | **off** |
| the fingertip (mass, pulp, friction) | the violin's | the violin's | the violin's |

The bass's `tune` and `ring` checks were made without its C extension (`bass.EXTENSION = False`).
Since the adoption the extension plays beside the pads: the gate and the keys stay clamps in the
same take, and the board's line ends at the gate ("Adopted" above). Its techniques, phrase and
slow press were made again with the extension on (the default bass): the same numbers, both
fingers moving alike by up to 2.6 c and 0.7 dB, except the artificial harmonic (below).

### Nothing breaks

`scripts/strings/finger_pad_strings.py <tune|ring|slow|phrase>` and
`scripts/strings/finger_pad_arts.py --instrument <name>`; every take with today's finger and with
the pad, the JSON and WAVs under `viola/`, `cello/`, `bass/` here. Every take is finite.

| check | viola | cello | bass |
|---|---|---|---|
| bowed stops, every string, 2 / 5 / 7 / 12 semitones up (`tune`) | within 0.1-3.2 c, except the A's octave (today -14 c, the pad -3.5 c) | within 0.1-1.3 c | within 0.1 c, except A + 2 (today -12 c, the pad +5 c) |
| plucked decay, open and stopped (`ring`) | within 0.6 dB/s (the A's stops 2-3 dB/s) | within 0.2 dB/s | the same |
| slides, notated glissando | the same (0.1 dB) | the slide 0.4 dB quieter | the same |
| a scale with shifts on the top string | **+-10 c note to note** (the violin's E-string scatter again) | the same | the same |
| natural and artificial harmonics | within 2 c, 0.9 dB | within 0.6 c | within 0.6 c; with the extension the artificial one -4.9 c, +1.7 dB (the clamp's own moved +3.8 c, -4.7 dB with the extension) |
| harmonic glissando | **+6.4 dB** | +1.9 dB | +2.2 dB |
| trill | both notes 4-5 c flatter | **both notes 12-13 c flatter** | both notes 5 c flatter |
| left-hand and ordinary pizzicato | within 1.6 c (the top string +4.5 c), 0-1.7 dB quieter | the same, 0-0.5 dB quieter | the same, 0-0.6 dB quieter |
| double stops | within 0.8 c (a third's upper note +3.7 c) | within 0.5 c | the same |
| vibrato | swing 27.0 c (today 27.6) | 23.9 c both | 19.0 c both |
| the careful lift | the same | the same | the same |
| the phrase's landings at the player's 8 ms (`phrase`) | the new pitch held 4-18 ms later, the dip up to 4 dB deeper | within 26 ms either way | within 40 ms either way |
| engine time, the phrase (today / pad), the default route | 0.4 / 0.9 s per second | 0.6 / 1.1 | 0.9 / 1.4 |

The slow press (`slow`: the open second string bowed, a finger pressing a whole step up over two
seconds):

- **viola:** the violin's three stages. The note fades to -30 dB with its pitch creeping up, then
  a soft stop 40-50 c under the note, then the board and the note.
- **cello:** the pitch bends up from the open string through 10-110 c over 0.6 s, only 2-12 dB
  down, then the board takes the string and the note is there.
- **bass:** the same bend (to ~100 c under the note) with no muffling at all: the level climbs
  straight from the open string's to the note's (8 dB over it). The fingertip barely damps the
  heavy string; it works as a soft stop that slides the pitch up. Whether a real finger sounds
  like that is for the ear (and a reason to doubt the pulp's damping on heavy strings: it is
  the plucking pad's, fitted on the violin).
- Today's finger on all three: at or near the note within 0.1-0.4 s, nothing in between (the
  bass's sits 20 c flat until a press of 0.7).

### Listening (all at -20 LUFS)

Under `viola/`, `cello/`, `bass/`:

- `slow_press_pad.wav`: the symptom alone.
- `phrase_pad.wav`: the probe's phrase as the player plays it today (8 ms fingers, vibrato and
  the human variation on).
- `arts/<case>_pad.wav`: every technique in the table. Worth an ear: `trill` (the cello's 12 c),
  `hgliss` (the viola's 6 dB), `harmonics`.
- The old finger's takes of each (`*_press.wav`) were deleted at the adoption; the scripts make
  them again.

### The stretch is wrong on steel strings (so it is off there)

With the stretch on and E A from each steel string's bending stiffness (`pad.string_ea_n`: the
strains at pitch 0.2-0.6 %, as steel strings work):

- **Plucked, it agrees with Iowa at mf.** An open string's pitch from its first 0.2 s to
  0.6-1.2 s: the model's cello C falls 13 c, G 5 c, the bass's E 17 c; Iowa's 10, 4 and 12 c.
  (Iowa's ff plucks glide 12-24 c on the low strings: the tension's rise is real. The model's ff
  plucks glide 30-80 c: its ff pluck is harder than theirs.)
- **Bowed, it does not.** The model's open cello C reads -3 / +15 / +63 c at pp / mf / ff
  against the same note without the stretch, the bass's E -5 / +28 / +91 c, the G and A strings
  a third of that. Iowa's cellist and both bassists hold their open strings within 3 c from pp
  to ff.
- The rise goes as the swing squared. At the player's speeds (the violinists' map on every
  instrument: 0.07 / 0.28 / 0.40 m/s) the open C swings 1.4 / 5 / 11 mm at its middle and the
  bass's E 2 / 8 / 17 mm. Either real low strings swing less than that when bowed loud (the
  bow's speed on heavy strings), or their cores stretch more easily than the estimate, or both.
  Open; nothing here decides it.

So the cello and the bass play the pad without the stretch: the string keeps its tension when
pressed and when it swings. The viola keeps it (synthetic cores: 0.1-0.6 % at most, under 1 c).

### Found on the other strings

- **The landing's knock on the board grows with the instrument:** 4-7 N on the viola, 11-44 N
  on the cello, 27-180 N on the bass. The 6 g fingertip falls freely under the full force
  through the string's height (3-8 mm on the bass). A real arm's inertia lands slower. Unheard
  while the vertical polarization is private to the finger; it must be fixed before a landing's
  tap can sound.
- **The low strings' swing** at the player's speeds (above) is worth a look on its own: 17 mm
  on the bass's E at ff is past its height over the board.
- **The viola's top string scatters +-10 c by position** with either finger, as the violin's E
  (the footprint on a coarse grid, 97 nodes).
- The trill's flattening is larger on the cello (12-13 c).

## Found on the way

- **The player's hand jumps at a shift between detached notes** (above): no time passes. A real
  hand needs 50-90 ms and covers it with the bow change.

- **The body's vertical answer on every note changes the plucked decays.** With the strings'
  vertical polarization on the body (as struck and snapped notes have it) the two polarizations
  couple at the bridge: the open D's decay 0.42 -> 0.38 s, stopped / open 0.655 -> 0.91 (S08:
  0.661). So the pad keeps the vertical polarization private (`VERTICAL_BODY = False`) and a
  landing's tap is not heard. Hearing it needs the S08 and Iowa decay fits redone in that world.
- **The E string's stops scatter +-12 c** by position with either finger (above).
- **Pressing sharpens the steel E by 3-30 c** by position (the synthetic strings 0.6-6 c). The
  model places the finger for it; a real player's hand does it by ear, note by note.
- **A hard pluck now glides** (4 c on the E at 4 mm): no instrument here had it before.
- **The finger's force is one number** (2.7 N on the board). Kinoshita & Obata measured ~1 N at
  fast tempi and up to 5 N loud; in the model the held note doesn't care (0.01 c), the landing
  does. F3 of the plan.
- **The landing's timing against the bow** is still the probe's finding (ours 0-8 ms after the
  bow change, players ~30 ms before): the plan's last step.
- **The D string's tension** from D1's density is 59.7 N; a real synthetic D carries ~40-45 N.
  It sets the seat force and the sharpening.
- Known already (VIOLIN_PLAN.md "the model's bowed pitch runs flat"): the whole violin bows
  8-11 c under equal temperament, the open strings too.

## The lift's pull-off (2026-12-12)

The user on the landing takes: "there is a pulling off, almost pluck sound of the finger as it
releases ... A slight sound might be ok but it's very noticable."

Two faults were in those takes, and the second is not the finger's:

- **The string held aside** (this section): after the phrase's last note, when the fingers lift
  (the bow gone), the string caught aside at each landing ("Adopted": the fingertip seats the
  string where it is) is let go. Under a moving bow (the falling slurs) the release shows in no
  band's level (10 ms frames, four bands, against the old finger): the bow's own motion covers
  it.
- **The listening script took every falling note's finger off the slow way**
  (`scripts/strings/landing_listen.py`, written with the landing gesture): each note's key went
  up exactly as the next went down. The player reads joined notes from keys that overlap
  (`tutti.strings.violin.score` holds each key 10 ms into the next), so it took every slurred
  falling note's upper finger off as from a string the bow has left: held 0.15 s
  (`FINGER_HOLD_S`), eased through its damping touch for 0.08 s (`LIFT_TOUCH_S`), then lifted.
  The lower note came 0.23 s late out of a muffled touch (the violin's falling notes held their
  pitch after 230-270 ms; with the keys joined 24-90 ms). Most likely what was heard as the
  finger pulling off inside the phrase. Fixed in the script (`KEY_OVERLAP_S`); the old finger
  played it the same way. `scripts/strings/gestures_listen.py`'s takes have it once, at their
  last bow change (the stopped note sounds 0.2 s into the open string's note). Open below: the
  player's reading of a key that goes up as the next goes down.
- **How large** (`<scratch>/ring_study.py`'s phrase: slurred steps up and down the second
  string, a long note, the fingers lifting 0.23 s after it; the level 50-450 ms after the last
  lift against the last note's; the player's vibrato and variation on, two draws, Rust):

  | | the old finger | the pad | the pad, the string returning |
  |---|---|---|---|
  | violin | -43.7 / -39.7 dB | -19.2 / -20.6 dB | -44.7 / -47.3 dB |
  | viola | -42.7 / -47.5 dB | -40.1 / -27.0 dB | -43.8 / -46.9 dB |
  | cello | -12.5 / -12.9 dB | -1.5 / -10.9 dB | -13.7 / -13.4 dB |
  | bass | -23.8 / -25.8 dB | -21.7 / -23.4 dB | -24.9 / -28.1 dB |

  (The cello's -13 dB with any finger is its open strings' sympathy with the last note, not a
  pull-off.) How much is caught is the string's phase at the landing: a draw.
- **The remedy: the held string returns to its line** (`pad.PAD_RETURN_S` 20 ms,
  `engine.Pad.return_s`, Rust `pad::Pad::return_s`, in each instrument's spec): where the skin
  and the clamp hold the string across the board decays to the string's rest line. The grip's
  stiffness, damping and friction are untouched (a hold's place moves on its own, whatever the
  string does), so the stop is the same filter: S08's decay ratio 0.656 as before
  (`finger_pad_check.py q`), the stopped plucks' pitch within 0.01 c and their decay within
  0.2 ms (`tune`). On the cello 10, 20 and 30 ms measure alike. Under a pizzicato the damped
  note's residual is back at the clamp's 14 dB (8 dB with the string held aside;
  `test_violin_pizz.py`'s bound back at 10 dB).
- **Its standing: design, no source.** What it stands for in a hand: the string's own swing
  shaking the seat's friction loose, a fingertip that is never still. Tried on paper and
  dropped: a creep of the hold toward the string (the clamp is ~100 x stiffer than the
  string's pull at the stop, so the offset would leave 100 x slower than the creep's own
  time, or the creep's corner lands in the audio band), a sideways finger mass (detunes the
  stop), a lower friction limit (the stop slides every period at ff). A player's lift that
  peels off (the limit let down over several periods) would soften it without this term; it
  slows every falling slur, untried.
- **Engines.** The step's factor is 1 / (1 + k / return_s), not an exp: the two languages'
  exp differ in the last bit and the viola's as-played take then parted 3e-5 of its peak
  (`test_bowed_rust.py`'s tolerance 1e-6).
- **Listening** (`reports/strings/gestures/landing/lift/`,
  `scripts/strings/landing_listen.py --lift`), each instrument's take `a_degree0`, -20 LUFS:
  `<instrument>_as_heard.wav` (the take the user heard: both faults),
  `<instrument>_string_held.wav` (the script fixed, the string held where it was caught) and
  `<instrument>_string_returns.wav` (the script fixed, the string returning: today). The tail
  after the last lift against the last note, held -> returning: violin -29.9 -> -43.5 dB, viola
  -38.0 -> -44.1 dB, cello -11.4 -> -15.4 dB, bass -29.4 -> -30.9 dB. Between the last two files
  the difference is the last 1.2 s. The landing set was rendered again on both fixes. Awaits the
  ear. The files under `listen/`, `viola/`, `cello/`, `bass/` here predate the return (their
  last lift has the pull-off).
- Seen on the way, not a finger's fault: on the cello the open D string rings on in sympathy
  after D3 played on the G string, about as strong as the next note's fundamental (C3 and B2
  have no single pitch to a tracker for ~1 s; the old finger's takes the same).

## Open

- **A key that goes up exactly as the next goes down** is read by the player as the bow leaving
  ("The lift's pull-off"): a falling note's finger then lifts 0.23 s late through its damping
  touch. `tutti.strings.violin.score` never sends that (keys overlap 10 ms); the lowering
  (STRINGS_RUST_PLAN.md SR8) must not either, or the player should lift at once when the next
  note is already there (a change to `player.py` and its re-port: the user's call).
- **The pad under col legno battuto and snap pizzicato** (they play the clamp): the landing's
  knock and the lift's twang (the tap study, "Listening") need the arm's inertia and a
  fingertip that lets go as a hand does first, then the ear.
- The landing's time per note is a gesture since 2026-12-12 (`landing_x`: a drift and an
  override, [../../landing/README.md](../../landing/README.md)), awaiting the ear; without
  the gestures planner every landing is the player's 8 ms.
- The player lands the left finger 3-12 ms after a pizzicato's pull begins (the trapped offset
  there); landing it first is a change to `player.py` and a re-port, the user's call.
- The other strings: the stretch on steel (off), the landing's knock, the trill on the cello, the
  slow press's loud bend on the bass.
- F3: the player giving the finger's force itself (by tempo and dynamic); `pad.forces` reads the
  press tracks meanwhile.
- The artificial harmonic's level and the trill's 4 c (above); the E string's uneven scale with
  either finger.
- `tutti_engines`' source hash moved with the port: the caches keyed on it re-fit on next use.
