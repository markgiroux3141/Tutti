# The harp's pedal changes (2026-12-16)

The user, 2026-12-16: "let's do the pedal changes, we're going to need this eventually, might as
well take care of it now. Then we can do bars 1-21" (of Massenet's Méditation, which changes
pedals from bar 9). docs/strings/HARP_PLAYER_PLAN.md P3.

## What was built

- **The engine** (`tutti/strings/harp/coupled.py`, Rust `crates/tutti-harp/src/perform.rs`):
  `PedalAt(t_s, letter, notch)` moves one pedal mid-take. Every string of the letter changes
  its discs (`Tuning.with_pedal`), the coupled modes are rebuilt on the new tuning, and each
  string's state is carried across (`disc_map`):
  - a disc engaging (the string shortened): the pins hold the string at the new end, the old
    shape less the straight line from the board to the displacement they took away (a held
    point bends a string straight to its ends: a kink at the disc, not a step), projected on
    the new modes;
  - a disc letting go (lengthened): the old shape at rest out to the new end, projected;
  - instant and rigid: **design** (the disc's rotation and its pins' stiffness are not
    published; HARP_PLAN.md "Discs, pedals and buzz"). The tension as the static discs leave
    it (unchanged; the grip's added tension is unmeasured).
  - A loud window ends before a change on its letter (as before a string's next gesture); a
    change while a finger holds a string of the letter is refused.
- **The player** (`tutti/strings/harp/player.py`, Rust `player.rs`): `plan(..., pedals=)` takes
  the changes at the notes' written times; a note at or after a change is on the new setting;
  each change is kept `PEDAL_CLEAR_S` (20 ms, design) clear of the fingers on its letter (after
  the last release before it, before the next gesture's start); a letter needed at two notches
  inside one finger's window is refused. `Plan.pedals` records each change as played.
- **The session** (`crates/tutti-session/src/lower_harp.rs` `pedal_plan`): where one setting
  gives every note of the part, that one (today's lowering, unchanged). Otherwise the setting at
  the start is the one that lasts longest; where a note needs another, the change of fewest
  pedals that gives it (the enharmonic strings counted: F, G, F sharp are E sharp, F sharp, G),
  then the one that lasts longest, then the fewest off natural. A pedal moves only if its
  letter's last note is `PEDAL_GAP_S` (0.25 s, design) behind; otherwise the note is named as
  not played. The change goes to the player at the note that needs it, which plays it just
  before that note's finger, so a string of the letter still ringing is retuned as late as it
  can be. The request carries `changes` beside `pedals`.
- Python and Rust agree to round-off on a take with two changes under ringing strings and on a
  planned line with three (tests/strings/test_harp_rust.py `test_pedal_take_forces`,
  `test_player_plan_pedals`); tests/strings/test_harp_pedals.py; the lowering's tests.

Not built: the feet (one per side; two changes on one foot at once are not staggered or
reported), buzz, the grip's tension and the disc's rotation time, damping a ringing string
before a change.

## The listening set: `listen/` (heard: the user, 2026-12-17, "this all sounds good to me")

`scripts/strings/harp_pedal_listen.py`; every file at -28 LUFS. A pedal slide against the
Commons recording (`real instrument samples/Commons harp techniques/PedSlide.ogg`: an A flat 4
plucked, the A pedal moved to natural about 0.5 s later, 415 -> 441 Hz).

| file | what |
| --- | --- |
| `slide_none` | A flat 4 at mf, no pedal moved (the control) |
| `slide_up` | the A pedal to natural 0.5 s after the pluck: 416 -> 439.5 Hz |
| `slide_up2` | then on to sharp at 1.2 s (465 Hz) |
| `slide_down` | A natural 4, the pedal to flat at 0.5 s: 439.5 -> 416 Hz |
| `commons` | the recording (mono, 48 kHz) |

Screened: each grip costs the string about 1.3 dB at its port (88 % of the first mode's
energy: the cut segment and the pins' work), no click above the string's own. **`slide_up2`
falls about 12 dB at the sharp notch, and that is the harp's radiation, not the pedal**: a
plain A sharp 4 pluck radiates 10.7 dB less per newton at the listening microphone than A 4
(sound / port force -45.2 against -34.5 dB; A flat 4 -35.3), the same port forces. The
recording's level holds flat for its whole 3.4 s (compressed or a long-sustaining room); ours
decays as a plucked string does.
