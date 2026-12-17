# The harp's player: the playing rules' detail work (parked 2026-12-06)

The harp sounds right note by note (HP1-HP4 and the tone passes, `HARP_PLAN.md`). This plan is
the player: how a harpist's hands play a piece. The user parked it on 2026-12-06 to build other
instruments first. Everything here was built on branch `pedal-harp` and merged into main on
2026-12-06.

## Where it stands

The test piece is Mozart's K. 299 (the flute and harp concerto), the Allegro's entry, bars 58-64
(`scripts/strings/harp_mozart_k299.py`, the Mutopia edition's MIDI): 145 notes on 30 strings,
one pedal setting (all natural).

**What the player does now:**

- **Every note mf, on the beat grid.** No dynamics, phrasing, rolled chords or rubato.
- **Placing.** A replay of a ringing string is *placed*: the finger rests on it and the string
  dies under the finger before the pull (`finger.Gesture.place_s`, `finger._place`).
  - The placed finger's loss is 0.05 of the string's 2 Z0, fading in over 100 ms (fitted to RWC's
    real damps: the fall from −3 to −10 dB inside RWC's IQR on 4 of 6 registers).
  - It goes on through the pull and lets go at the turn.
  - The player places as late as the gap allows (the old note rings ≥ half the gap, a median of
    71 %) and only as long as the string needs to settle for a clean landing
    (`finger.settle_time`: the swing under the finger < 5 µm, or 0.4 % of the string's own mf
    swing on wide-swinging bass strings, `LAND_TOL_FRAC`).
  - It presses firmer (`place_firm`, x2 steps up to the skin's 1 N s/m) only when short of time.
  - Report: `reports/strings/harp/damp/README.md` ("Second pass").
- **The quick pull** (`finger.QUICK`, `quick_gesture`): a ~54 ms contact, Chadefaux 2012's
  shortest, at the grip that keeps the release's energy, for repeats too fast for the full
  ~184 ms gesture.
- **The soft flick** (`Gesture.flick`, `flick_gesture`, `SOFT_PAD`):
  - The finger moves through a ringing string at a steady speed, grazes it, pushes 1 mm past its
    rest line and curls; nothing is placed.
  - The soft fingertip (a 0.02 g surface, 1000 N/m of give at the touch) stops the grazes ticking
    like a nail.
  - **The rule:** from string 14 up (`FLICK_LOWEST`), a replay too quick to damp (the plan's only
    answer would be a two-finger handover) is a soft flick. In K. 299 that is the two G5s.
  - Below string 14 the flick is erratic once the swing at the finger passes ~0.5 mm, so those
    strings are always placed. Report: `reports/strings/harp/flick/README.md`.
- **Handover:** below string 14, a repeat too fast to place takes a second finger 15 ms after
  the first lets go. Not used in K. 299 now.

**The listening files** (WAVs git-ignored, re-rendered by the scripts; −28 LUFS):

| file | what | the user's verdict |
|---|---|---|
| `pieces/k299_entry.wav` | the default rules above (rendered last; 12 sudden rises away from the notes, the placed-only take had 16) | not heard yet |
| `pieces/k299_entry_flick.wav` | every replay a soft flick | "a good experiment"; the technique has a place |
| `pieces/k299_entry_flick14.wav` | every replay from string 14 up a soft flick | |
| `pieces/k299_entry_bars58-60.wav` | the placing's second pass, the bar first heard | |
| `flick/<string>_<take>.wav` | G4 (20), C6 (10), C1 (45): flicks at 3 speeds, soft, softer, placed | soft "sounds better"; 45 soft "a mess", 45 placed fixes it |

## The user's decisions (2026-12-06)

- The first placing's damps were "very sudden ... like midi": fixed by fitting the fall to RWC.
- A slight sound when a ringing string is replucked is welcome; the first take's clicks were not.
- The flick is natural. The firm fingertip sounded "a bit like a fingernail"; the soft one is
  better. "Softer" (300 N/m) was erratic, with very loud plucks on G4.
- The flick only for the higher register, and only where there is no time to damp (trills).
  Below the threshold every note is damped.
- Movements must stay within human limits (the reason for P1 below).

## The work ahead, in order

### P1. Fingers and hands (first: the others depend on it)

Each note gets a finger, and the timings obey the hand.

- **The constraints:**
  - 4 fingers per hand, the thumb on the highest string of the group (harp technique).
  - The span: about a tenth from thumb to 4th finger, at most a fifth between 3 and 4 (web:
    https://harpcolumn.com/forums/topic/finger-spans-in-3-and-4-note-chords/, a teachers' forum;
    Indiana University's harp notes, web: https://isfee.music.indiana.edu/HarpCRA, "a 10th is
    readily accommodated"; hand size and harps vary: provisional).
  - One finger repeats no faster than ~7.8 Hz (Furuya et al., Sci. Rep. 5, 15750 (2015):
    pianists' maximum repetitive keystroke rate, 6.0-7.8 Hz; no harp study found).
  - The string spacing, ~14 mm across the strings at the board: from the model's geometry
    (`strings.HarpString.position_m` x sin `angle_deg`).
  - The arm's shift speed between hand positions: **no source yet**. Look for pianists' leap
    data, or Fitts' law fits for reaching.
- **Placing ahead.** In runs and arpeggios harpists set several fingers on their strings before
  playing them in turn. A finger set on a string that still rings damps it early, which is part
  of the real sound.
- **A finger's occupancy** runs from its placing (or a flick's touch) to its release. A finger
  can't be in two places, and the fingers on strings at once must fit one hand.
- **The search:** a beam or DP search over fingerings with harp conventions as costs (stepwise
  motion on adjacent fingers, the crossings harpists use in scales). Infeasible plans make the
  player place later, press firmer or flick.
- **Report:** every hand shift's speed, and anything the music forces past the limits.
- **What the passage asks** (measured): the right hand's broken octaves near 12.2 s span 8
  strings every 125 ms (one hand position: thumb and 3rd or 4th finger); the left hand has up to
  2 notes at once, chords 7 strings wide, notes every 250 ms.
- **The user's ideas (2026-12-16, on the drift ladder: drift 1 "not bad", but still a "midi"
  quality, every note plucked by one generic finger):**
  - each finger and the thumb its own pluck (the thumb's pad wider and softer, plucking from
    above with another release angle; the 2nd-4th fingers' pads and strengths; Chadefaux 2012
    measured two fingers, `docs/strings/HARP_RUST_PLAN.md` HR1), so who plays a note changes
    its sound;
  - the fingering inferred from the passage, as a harpist would choose it (the search above).
  - The pull back and the hold before the release is already the model's: the finger grips,
    sticks, pulls the string with it and lets it go (`finger.Gesture`: the grip, the slide, the
    stick phase; the window before the release is planned per note). What could vary with the
    player is how long the finger holds the string drawn back before the release (a placed
    note's `place_s` and the stick phase are the levers).
  - **The user, 2026-12-16: "let's do this additional harp work that would improve the fingers
    and add a thumb"**: the plan and a paste-ready prompt are `HARP_FINGERS_HANDOFF.md`.
  - **F0-F1 built and heard, parked (2026-12-16):** each finger its own pluck from Chadefaux's
    paired measurements (the ring finger's release 8 deg lower and its force x 1.31 against the
    forefinger's, the only differences that hold over his ten harpists), the thumb a broader pad
    and the fingers' mirror, the left hand the right's mirror. The user: "I don't notice much
    difference at all, maybe this is a complexity we don't need for now." The code is a patch,
    not in the player: reports/strings/harp/fingers/ (README, `fingers_f1.patch`, the heard set).
    The user's next guess at the "midi" quality: the concerto's speed (a slow piece next).

### P2. Hand damping (HP6)

Harpists damp with the flat of the hand, mostly in the bass, at chord changes and rests, so old
harmonies don't blur into new ones. Now a note rings until its string is played again (or dies).

- **The mechanism:** the placing's loss over a wider contact (a palm or several fingers across
  several strings), solved like `finger._place`. The fingertip's 1 N s/m cap is too weak for a
  fast bass damp (the lowest string needs 389 ms at x2).
- **The rules:** damp at harmonic changes and written rests, the bass first. These are harp
  technique, provisional until checked.
- **References:**
  - RWC's staccato runs (`reports/strings/harp/damp/reference.json`; the fall per register in the
    damp README);
  - `Commons harp techniques/` (étouffé);
  - OrchideaSOL (free login: ask the user to fetch it).

### P3. Pedal changes (HP5)

The pedals are static discs now (`coupled.Tuning.with_pedals`), so K. 299 stops at bar 64's
downbeat.

- **Build:**
  - changing a pedal during a piece, under a ringing string (its pitch moves, and the disc may
    damp or buzz);
  - the pedal's timing limits (a foot per side, about one change at a time);
  - the buzz, as an off-by-default condition.
- **Listen:** a pedal change against a ringing string, a pedal slide against
  `Commons harp techniques/`'s.
- **Built and heard (2026-12-16; reports/strings/harp/pedals/README.md):** `PedalAt` in the
  engine (Python and Rust: the modes rebuilt, the letter's strings carried across the disc's
  grip, instant and rigid by design), the player keeping a change 20 ms clear of its letter's
  fingers, the session's `pedal_plan` (the fewest pedals moved, the setting that lasts). The
  pedal slides and the Méditation's 8 changes in the room (reports/rooms/meditation/): the user,
  "this all sounds good to me". Not built: the feet (one per side), buzz, the grip's tension.

### P4. Expression (HP7)

- **Dynamics and phrasing:** p / mf / f exist as gestures (`finger.DYNAMICS`); the player needs
  rules to choose and shade them.
- **Rolled chords:** bottom up, a harpist's default.
- **Timing:** rubato and the beat's lean; grace notes timed as the style wants.
- **Learned as general rules from recordings,** never copied from one (the project's rule).

### P5. Ornaments

Trills, mordents and grace notes the harpist's way: alternating strings and fingers, the soft
flick where a high note repeats too fast to damp, a handover below string 14.

## Open from this session

- **Landing ticks.** A placed quick pull ticks 45-57 ms before its release, at −20 to −30 dB re
  the passage's loudest attack (12 in the default take). The landing on what is left of the
  swing; from rest the same gesture ticks −30 to −36 dB under its own attack on string 19, the
  full pull too. Not judged by ear yet.
- **The top register's damp** falls 2-3x faster than RWC's (rooms not separated).
- **The handover's brief octave harmonic** (the even partials under a finger near the middle):
  physical, unverified against a real fast repeat.
- **Unsourced values:**
  - the flick's speeds (0.15-0.5 m/s);
  - the soft pad's 0.02 g and 1000 N/m;
  - the 1 mm push;
  - `FLICK_LOWEST`, `LAND_TOL_FRAC`, the 15 ms handover, the half-gap ring.

  All are provisional or probed.
- **The soft contact brightens C6's release** (share above 2 kHz 0.07 → 0.16); a rounder treble
  end for the flick is untried.
- **The tone3 calls 1-3** (`reports/strings/harp/tone3/README.md`) are still unanswered: the soft
  end at p, the plucking position's scatter, the decays.

## How to run

From the main checkout (`uv sync` first: h5py is a dev dependency):

```sh
export OPENBLAS_NUM_THREADS=4
PY="uv run python"
$PY scripts/strings/harp_mozart_k299.py entry --plan           # the plan only, seconds
$PY scripts/strings/harp_mozart_k299.py entry                  # ~25 min on a free machine
$PY scripts/strings/harp_mozart_k299.py entry --repluck flick  # every replay from 14 up flicked
$PY scripts/strings/harp_flick_listen.py 20 --take soft placed # one string, ~3 min a take
$PY -m pytest -q tests/strings/test_harp_finger.py             # ~2 min
```

Python buffers its output when redirected: a render's log stays empty until it ends.

## Paste-ready prompt

```text
We're resuming the harp's player in Tutti (merged into main; if another session is working in
the main checkout, make a worktree for this). Read docs/strings/HARP_PLAYER_PLAN.md
first, then reports/strings/harp/damp/README.md ("Second pass") and
reports/strings/harp/flick/README.md.

Start with P1, fingers and hands:
- give every note of the K. 299 entry a finger (4 per hand, the thumb on top);
- respect the span, one finger's repetition limit and the hand's shift speed (find a source for
  the shift speed first);
- add placing ahead;
- make the placing / flick / handover plan respect finger occupancy.

Report which notes the limits change and any the music forces past them. Measure first, cheap
probes before renders, every value with a source or a provisional tag, and re-render only when
the plan has changed. Listening sets at -28 LUFS.
```
