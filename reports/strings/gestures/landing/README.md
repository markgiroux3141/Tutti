# The fingers' landing as a gesture (2026-12-12)

The plan: [docs/strings/GESTURES_PLAN.md](../../../../docs/strings/GESTURES_PLAN.md) G4. The user
(2026-12-11): "we could have finger landing be one of the randomness knobs that have some spread.
We don't need to have real data on this to start."

**Built, awaiting the ear.** A note's `landing_x` is a factor on how long its stopping fingers take
to land (1: the player's own 8 ms). The gestures planner draws it per note; an edit on a note pins
it; the player (Python and Rust, `perform(landings=)`) applies it and never lands slower than
100 ms (`player.FINGER_CLOSE_MAX_S`, the user's ear). With no factors every take is what it was.

**2026-12-12, two faults in the first takes, both fixed and the set rendered again.** The user:
"there is a pulling off, almost pluck sound of the finger as it releases ... very noticable".
(1) This script sent every key up exactly as the next went down; the player reads joined notes
from overlapping keys, so each falling note's upper finger was taken off the slow, careful way
(held 0.15 s, a damping touch 0.08 s) and the lower note came 0.23 s late out of a muffled touch.
The keys now overlap 10 ms as the score route's do (`KEY_OVERLAP_S`). (2) The fingertip held the
string where it caught it, and the last lift plucked it; the held string now returns to its line
(`pad.PAD_RETURN_S`; reports/strings/gestures/finger/pad/README.md "The lift's pull-off"). The
A / B is under `lift/` ("Listening").

## The spread (provisional: design, no measurement exists)

- The factor is exp(degree x 1.0 x z), z a standard normal of the note's own, clipped to +-2.5
  (`config/strings/violin/gestures.json` `landing_sd`). At degree 1 the slowest drawn landing is
  8 ms x exp(2.5) = 97 ms; 16 % of landings take over 22 ms, 2 % over 59 ms. Half are faster than
  8 ms, which changes nothing heard (a fast finger sounds as the 8 ms one).
- A drawn landing takes at most a third of its note (`landing_note_share` 0.33: the pad's phrase
  held 100 ms landings on 300 ms notes and fell apart at 250 ms) and at most the player's 100 ms.
  A pinned factor is only held by the player's 100 ms.
- Its own degree (`--landing-degree`, `plan.part(landing_degree=)`), else the gestures' degree.
- Not drawn for: plucked and struck notes (the hand is down before the pluck), a trill's or a
  fingered tremolo's alternation, harmonics, chords, a note pinned to an open string. The player
  ignores a factor on those too.

## Listening (`scripts/strings/landing_listen.py`), all at -20 LUFS

Under `violin/`, `viola/`, `cello/`, `bass/`: one slurred phrase on the second string (steps up
and down in quarters, a half, eighths, a whole note; mf, 80 a quarter), the bow's own gestures at
the rule's so only the landings differ.

| take | the landings |
|---|---|
| `a_degree0.wav` | every one the player's 8 ms (today) |
| `b_degree0.5_seed1.wav` | 3-28 ms |
| `c_degree1_seed1.wav` | 1-98 ms: the third note at 98 ms, two at 21 ms, the rest under 17 ms |
| `d_degree1_seed2.wav` | 1-42 ms: the fourth note 39 ms, the second-last 42 ms |
| `e_all_longest_x12.5.wav` | every one 100 ms (the cap, by hand) |

`plan_<take>.json` holds each note's factor and the planner's reason; `screen.json` each note's
landing time and when its pitch is first held.

The screen: every take is finite. Where a finger lands under the moving bow, the new pitch is held
later with the landing: the third note (98 ms in take c) at 68 / 68 / 43 ms on the violin, viola
and cello against 28 / 26 / 13 ms at 8 ms; with every landing at 100 ms the rising notes hold
their pitch 60-80 ms after the note's start. The falling notes (a finger lifts) hold theirs after
24-90 ms on the violin and 12-130 ms on the viola at any landing: the factor is on landings only.
The cello's falling C3 and B2 show no single pitch: the open D string rings on in sympathy after
the D3 before them, about as strong as their fundamentals (not the finger; the old finger's takes
the same). The bass's notes take 20-280 ms by the note, whatever the landing: its own starts.

`lift/` (`landing_listen.py --lift`), the lift's A / B on take a: `<instrument>_as_heard.wav` (the
first render: both faults above), `<instrument>_string_held.wav` (the keys joined, the string held
where the finger caught it) and `<instrument>_string_returns.wav` (the keys joined, the string
returning to its line: today, the same take as `<instrument>/a_degree0.wav`). The tail after the
last lift against the last note, held -> returning: violin -29.9 -> -43.5 dB, viola -38.0 ->
-44.1 dB, cello -11.4 -> -15.4 dB (what remains is its open strings' sympathy), bass -29.4 ->
-30.9 dB.

What to listen for: whether c and d sound like a player whose fingers are sometimes lazy, and
whether b (degree 0.5) is audible at all; e is the limit, every note late.
