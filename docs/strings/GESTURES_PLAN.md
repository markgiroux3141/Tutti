# The player's gestures: rule, drift, override

The user (2026-12-11), after hearing the violin's attacks as "pretty consistent": every per-note
playing gesture should have a statistical drift (by rules or noise) whose degree is set, and be
adjustable note by note ("a violin attack where you want to fine tune how a single note comes
in"). The bass's low strings already struggle to speak: there it can at least be an option.

## Where things stand

A survey of `player.py` and the three instruments' overrides (2026-12-11):

- Only three things vary randomly per note today: finger timing (`FINGER_JITTER_S`, a bias per
  finger), intonation, and each vibrato cycle; the bow wanders continuously (`WANDER_*`). Every bow
  gesture is a constant or a rule with no noise.
- No per-note override exists for any bow gesture; the score format has no attack field.

| gesture | today | measured spread in the repo |
|---|---|---|
| attack from rest | `attack_accel(velocity)` x the string's factor (`ATTACK_STRING`, `START_STRING`); martelé at least `MARTELE_ACCEL` | Schoonderwaldt's thesis Fig. 4.1 (three violinists, 162 attacks): soft 0.2-1.2, neutral 1-2.5, strong 3-10 m/s^2 (`player.py` 117-121) |
| bow change | `max(attack_accel, CHANGE_ACCEL)`, `CHANGE_ACCEL` 7.6 m/s^2 | the CNSM Test Violinist's 2 535 changes: median 7.6, quartiles 4.3-12.2 m/s^2; the turn 42 ms (33-58) (`player.py` 132-137) |
| settle, the bite's ease, the note's stop, shift time, vibrato hold | constants | none found |
| crossing | a rule of the neighbours' gaps | 92 ms 20-80 % (75-142) (VIOLIN_PLAN.md, the measured crossings) |
| staccato's fall | `STACCATO_STOP_S` | 78 ms (71-87) (`player.py` 356) |

The speaking limits (a drift must stay inside them):
- the bass's E and A fail on the slow side: at 1 m/s^2 with full force they "barely sound"; slow
  with more pressure is the worst corner (BASS_PLAN.md rounds 8-9); their starts are already 16 and
  8 m/s^2 at half force;
- the cello's open C fails on the fast side: at the violinist's acceleration it double-slips for
  0.35-0.41 s, hence `ATTACK_STRING`'s x 0.46 (CELLO_PLAN.md);
- the viola's C took the cello's slowing badly (a flat start) and dropped it (`viola.py`).

## The design

Each gesture is a per-note field of the score format, as the other planners' are:

1. **The rule** stays the player's (it knows the note's string at render, the dynamic, the
   articulation): the field is a factor on it, 1 the rule's value.
2. **The drift**: the gestures planner writes the factor exp(degree x sd x z), z a standard normal
   drawn per note from `rng(seed, "gesture attack " + the note's address)`, so editing one note
   never reshuffles the rest; `sd` the measured spread where there is one, provisional where not;
   `degree` the style's setting (0 today's, 1 the measured spread), z clipped to +-2.5.
3. **The override**: a factor written on a note (an edit, `5.2 attack_x=0.5`) is a pin: never
   planned over, told when it hits a limit.
4. **The limits**: the player clamps the factor per string (the speaking limits above: the bass's
   E and A only faster, the cello's C only slower), so neither a drift nor a pin can make a note
   fail to speak.

The fields (G1):
- `attack_x`: the factor on how fast the bow comes into the note: the acceleration of a start
  from rest or of a bow change (one field: "how a note comes in"). The planner's drift reads
  which start it is (from rest after a rest, a stop or the take's start; a change on a moving
  bow) for its spread:
  - a change: sd 0.77 in log (the CNSM changes' quartiles, ln(12.2 / 4.3) / 1.349; an upper bound:
    it holds the rule's own variation over his excerpts too);
  - from rest: sd 0.3 in log (provisional: Fig. 4.1's three clusters' ranges read as +-2 sd,
    0.23 / 0.45 / 0.30; three players, an upper bound for one).
- Notes without a bow start get none: slurred notes, spiccato, ricochet, tremolo, the plucked and
  struck strokes (their own models).

## Steps

- **G1, the planner (no sound moves):** the terms, `config/strings/violin/gestures.json` (the spreads
  and their sources), `tutti-plan`'s `gestures` with reasons, pins kept, in the service after the
  bowing (its strokes).
- **G2, the player:** `perform(gestures=[(onset, attack_x)])` in Python and the Rust player's
  `Request`, the per-string limits in the profiles; with no factors bit for bit today's. Costs: an
  edit to `player.py` means re-porting and `PORTED_SHA256`; an edit to `crates/tutti-strings` moves
  `tutti_engines`' source hash, so the cello's, bass's, viola's tone and the violin's radiation fit
  caches re-fit on next use. The user's call.
- **G3, the ear:** a phrase per instrument at degree 0, 0.5, 1, and a few entries tuned by hand
  (loudness-matched).
- **G4, the next gestures** (the user's order): the note's stop, the crossing, the vibrato's hold,
  the shift's time; rules beyond noise (a phrase's first note, a long soft note) where a source or
  the ear backs them.

## Status

- **G1: built 2026-12-11 (0251779).** The term `attack_x` (in the vocabulary; the manifests
  say not built, the player's rule the fallback), `config/strings/violin/gestures.json` (style
  "measured"), `tutti-plan`'s `gestures` and the service's step after the bowing; `--gestures
  NAME|default|player`, `--gestures-degree`, `--seed` (shared with the timing's random part).
  Tests: the draw per note (an edit moves no other note), degree 0 the rule, a pin kept, the
  bowless strokes skipped. On the Danse arabe's violin I (97 notes): 27 bow starts, 5 from rest
  (x 0.74-1.35 at degree 1), 22 bow changes (x 0.41-5.74: the change's spread is an upper bound,
  degree 1 is likely too much; the ear sets it in G3).
- Also: the manifests said `vib_rise_s` was built; `perform` ignores it (`_rise_s`): now not built.
- **G2: built 2026-12-11 (uncommitted; the user accepted its costs).** `player.perform(gestures=[(onset,
  attack_x)])`: a start from rest takes `acc x attack_x` (before `START_STRING`'s factor), a bow change
  `max(acc, CHANGE_ACCEL) x attack_x`, martelé after its `MARTELE_ACCEL` floor; a factor not above 0
  is refused. The limits are `player.ATTACK_X_RANGE`, per string (lowest, highest), a double stop
  taking both strings': the violin none, the cello's C (None, 1) (only slower), the bass's E and A
  (1, None) (only faster), the viola none (it would otherwise inherit the cello's through its
  `PROFILE`). The Rust player is level (`Request.gestures`, `Constants.attack_x_range`); the four
  `player.json` re-frozen (only the new key moved), `PORTED_SHA256` updated. With no factors, or
  factors of 1, every take is bit for bit today's. `tutti.score.plan.gestures_of(planned, offset_s)`
  turns a planned part's `attack_x` into `gestures`; the manifests say built.
  Tests (`tests/strings/test_strings_rust_player.py`, 76): three phrases with a factor on every note
  (0.3-3) Python = Rust on all four instruments; a factor 1 is the take without one; the cello's C
  ignores x 3 and the bass's E ignores x 0.3, from rest and at a bow change; the D string takes both.
  Its cost: `tutti_engines`' source hash moved, so the fit scripts' caches (`cello_tone.py`,
  `bass_tone.py`, `viola_tone.py`, `violin_radiation_fit.py`) re-fit the next time those scripts
  run; renders don't read them.
- **A start's weight, `start_x` (2026-12-14/15; BOWING_RANGE_PLAN.md "Adopted"):** a second
  gesture on a start from rest, beside `attack_x`: the start's force over the note's, eased to
  the note's over `START_EASE_S` once the bow is at speed (`player.perform(starts=[(onset,
  start_x)])`, Python and Rust bit for bit; `Request.starts`; `tutti.score.plan.starts_of`;
  the vocabulary's term, built in every bowed string's manifest; the lowering's `starts`). It
  takes the place of the string's own start (`START_STRING`) and of the lean under pp, and with
  it the note's `attack_x` is taken as given, outside `ATTACK_X_RANGE` (a weighted start is
  what lets a slow or a fast bow speak there). No planner writes it and it has no drift: a
  rehearsed passage does (`tutti-session`'s `rehearse`: each start from rest tried a few ways,
  the cleanest by the string's slips kept as the note's `start_x` and `attack_x`), or the user
  on the note's card. The instrument's lean per string adds to a heavier start on the lower
  strings (the cello's C: 2 becomes 2.75).
- **G3: rendered 2026-12-11, awaiting the ear** (`scripts/strings/gestures_listen.py`,
  reports/strings/gestures/listen/README.md): one phrase per instrument at degree 0, 0.5 and 1
  (two seeds each), and every start at x 0.5 and x 2. The screen:
  - on the violin and viola, starts from rest move as asked;
  - the cello's C is pinned at mf (the slow side capped by `ATTACK_MAX_S`, the fast side by its
    limit);
  - the bass's open E speaks later when started faster (230 -> 399-547 ms), so its limit may need
    to be a window, not "only faster".
  - a fault of the script's, found 2026-12-12 (reports/strings/gestures/finger/pad/README.md "The
    lift's pull-off"): its keys don't overlap, so at the last bow change (a stopped note to the
    open string) the finger lifts the careful way and the stopped note sounds 0.2 s into the open
    string's note. The landing set's script had it on every falling slur (fixed there).

  The user (2026-12-11): some attacks sound scratchy, which is expected; keep the range (degree up
  to 1). The extremes' use will show when composing with it, and guardrails can be set then.
- **G4's first candidate, the user's (2026-12-11): the finger's landing.** It is "pretty quick in all
  the samples". Today it is `FINGER_CLOSE_S` 8 ms (provisional: the woodwind fingers' order of
  magnitude), x (1 + 0.15 z) per move, floored at x 0.3. Every instrument has the same value (none
  overrides it).
  - No measured landing time was found.
  - Kinoshita & Obata 2009 (JASA 126, 388) measured the press on a sensor fingerboard: mean 2.7 N,
    ~1 N at fast tempi, up to 5 N loud.
  - Obata & Aiba 2016: peak 4.5 N slow, 1.7 N fast.

  The probe (`scripts/strings/finger_landing_listen.py`, reports/strings/gestures/finger/listen/
  README.md, awaiting the ear): violin, cello and bass at 4-64 ms.
  - In the model, the landing time moves the sound little: 4 -> 64 ms delays a hammer-on's new
    pitch by ~10-25 ms.
  - The measured finger is timed differently from ours. Kazennikov & Wiesendanger 2009 (Table 1):
    the finger lands ~26-41 ms **before** the bow reversal (spread 10-30 ms), and a lift comes
    ~30-50 ms **after** it. Ours does both 0-8 ms after the bow change.
  - Unmodelled: the finger's tap (its impact speed into the string; the press ramps with no
    velocity).

  The user heard the slow takes as late but not muffled, and asked for the physics. That work is
  docs/strings/FINGER_PLAN.md: a pad that damps on touch, the string's stretch and the board.
  Adopted 2026-12-11 on the four instruments. **The gesture's range, from the user's ear on the
  pad's phrase at 8 / 100 / 250 / 500 ms: 100 ms at most** ("things start to fall apart after
  that"), held by the player (`player.FINGER_CLOSE_MAX_S`, Python and Rust) as
  `ATTACK_X_RANGE` holds the attack's.
- **A loud note's swell: chosen by ear, 2026-12-14, as edits on one score**
  (`scripts/strings/attack_swell_listen.py`, reports/strings/gestures/swell/README.md). The
  user on the set: "I do like 6" (each long note from mp up to f in 0.24 s, the eighths in
  0.12 s, the accents off), with the piece's very first note keeping its accent, "it's just
  about smoothing the rest out and not having it so choppy sounding". On the Serenade it is
  generated edits (`scripts/rooms/serenade_edits.py`: a note the bow starts comes in at 4/7
  of its level and grows over 0.24 s). **The user on the Serenade played that way: the swell
  follows the notes' speed** ("The descending notes in the beginning sound good at this
  swell, but then there's some notes that ascend a bit faster so thosed notes should probably
  attack a little faster"): on a note shorter than the pulse (a dotted quarter there) the
  rise is in proportion to its length (an eighth 0.08 s) and the start nearer its level by the
  square root of it (an eighth from 0.75; design; heard in the room: "everything sounds
  good"). And **the level breathes**
  ("if each held note is exactly at one dynamic, we should try varying that, have the music
  breath a little more dynamically as if they're flowing with it"): an arch over each phrase
  (0.16 of the level from its ends to its peak) and a bloom inside a held note (+ 6 % at 7/16
  of it, - 6 % at its end), every part together; design, heard in the room the same way
  (the same without it is kept in reports/rooms/serenade/steady/; no verdict between the
  two beyond "everything sounds good"). **Not a rule of the
  player yet** (the user's call: a planner's gesture for loud long notes on the violin and
  the viola, a drift, an override; the breath a phrasing rule). The set as it was made: the
  user, on the Serenade for Strings' opening in the room (docs/rooms/ROOM_PLAN.md): the
  violins' and violas' attacks are abrupt, "have it swell into these powerful notes a little
  more gradually" (the cellos and the bass are fine). The Serenade's first three bars on the
  violin and the viola, dry: as it is, the accents off, the bow at x 0.5 and x 0.25
  (`attack_x`), and each note's level from mp up to f in 0.12 and 0.24 s (`level` points).
  `attack_x` slows the first note (to 90 % of its level 74 -> 270 ms at x 0.25) and hardly
  the bow changes; the level's swell is on every note.
- **G4, the landing: built 2026-12-12, awaiting the ear**
  (reports/strings/gestures/landing/README.md). The user: "we could have finger landing be one
  of the randomness knobs that have some spread. We don't need to have real data on this to
  start."
  - The field `landing_x`: a factor on how long a note's stopping fingers take to land, 1 the
    player's 8 ms. In the vocabulary and the four manifests (built).
  - The planner (`tutti-plan` `gestures`): exp(degree x sd x z) per note, its own draw
    (`rng(seed, "gesture landing " + address)`), `landing_sd` 1.0 (provisional: design; at
    degree 1 the slowest drawn landing is 97 ms), held under a third of the note
    (`landing_note_share`) and the player's longest; its own degree (`--landing-degree`), else
    the gestures'; pins kept; not drawn for plucked and struck notes, trills, fingered
    tremolos, harmonics, chords, a pinned open string.
  - The players, Python and Rust: `perform(landings=[(onset, landing_x)])`,
    `Request.landings`; the fingers placed for a bowed note take their landing time x the
    factor, at most `FINGER_CLOSE_MAX_S`; a factor not above 0 is refused. With no factors,
    or factors of 1, every take is bit for bit what it was. `PORTED_SHA256` moved.
    `tutti.score.plan.landings_of` turns a planned part's `landing_x` into `landings`.
  - Tests: `test_strings_rust_player.py` (four phrases with a factor on every note, Python =
    Rust on the four instruments; x 1 is the take without; x 40 and x 80 are one take; a
    plucked note ignores it), `test_strings_rust_plan.py` (the draw, the holds, its own
    degree, a pin kept).
  - Listening: `scripts/strings/landing_listen.py`, a slurred phrase per instrument at degree
    0, 0.5, 1 (two seeds) and every landing at 100 ms.
