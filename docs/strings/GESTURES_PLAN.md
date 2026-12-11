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

- **G1: built 2026-12-11 (uncommitted).** The term `attack_x` (in the vocabulary; the manifests
  say not built, the player's rule the fallback), `config/strings/violin/gestures.json` (style
  "measured"), `tutti-plan`'s `gestures` and the service's step after the bowing; `--gestures
  NAME|default|player`, `--gestures-degree`, `--seed` (shared with the timing's random part).
  Tests: the draw per note (an edit moves no other note), degree 0 the rule, a pin kept, the
  bowless strokes skipped. On the Danse arabe's violin I (97 notes): 27 bow starts, 5 from rest
  (x 0.74-1.35 at degree 1), 22 bow changes (x 0.41-5.74: the change's spread is an upper bound,
  degree 1 is likely too much; the ear sets it in G3).
- Also: the manifests said `vib_rise_s` was built; `perform` ignores it (`_rise_s`): now not built.
- G2 (the player) waits for the user (its costs above).
