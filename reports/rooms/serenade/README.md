# Tchaikovsky's Serenade for Strings in the scoring stage (2026-12-14)

The user: "could we try out the first few bars of thaikovsky's serenade for strings? We can
even do just one instrument per part." `uv run python scripts/rooms/serenade.py`.

The music: Op. 48, I (Pezzo in forma di sonatina), the introduction's first 15 bars, Andante
non troppo, eighth = 126: data/scores/tchaikovsky/serenade_strings/opening.ly (its source and
readings: data/scores/README.md). One player a part, so every divisi is a double stop (the
last bar's chords three and four strings).

The room: config/rooms/scoring_stage.yaml (28.2 x 16.1 x 12.2 m, about 2.2 s). The quartet's
arc, 1.5 m from its middle (9.0, 8.05), each player facing the middle; from the microphones'
side, left to right: violin I, violin II, viola, cello, and the bass 1.3 m behind the cello. A
clean recording: ideal microphones, no circuit. Each file is at -20 LUFS by its own gain.

## The files

**The recording is `serenade_mid_detailed.wav`**: the pair and the room the user chose. The
rest are what it was heard against, **all kept** (the user: "you're not getting rid of the
serenade renders are you? I want to keep those").

**Since 2026-12-14 the files here ring out** (58.7 s; they were 46.6 s): each part ends where
its last note has died, the cello's open strings 13.3 s after the last chord, not 1.2 s
after it for all (the cello was cut 24 dB under its chord: a step at 43.42 s in every
recording). The same performance: the same sound before 43 s (the difference 149 dB under the
music). **The files as they were heard are in `cut_ending/` and `steady/cut_ending/`**, their
takes too; the new ending awaits the ear (reports/rooms/speed/README.md "The takes ring
out").

`serenade_<pair>_<room>.wav` (`python scripts/rooms/serenade.py --all`):

| pair | what |
|---|---|
| `ortf` | two cardioids 17 cm apart, 110 degrees between them, 2.2 m in front of the players' middle, 2.6 m up |
| **`mid`** | two omnis 1 m apart, 3.5 m from the middle, 3 m up: between the other two. **The default** (`tutti.rooms.ensemble.PAIR_*`) |
| `far` | two omnis 2 m apart, 9 m from the players, 3.5 m up |

| room | what |
|---|---|
| **`detailed`** | the room with the big room's field: late reflections exact, the walls scatter, the tail has directions at each microphone, nine bands (docs/rooms/ROOM_PLAN.md). **The default** (`ensemble.FIELD`) |
| `basic` | the room as the engine came: exact early reflections, then a smooth tail, the same from every side |

`steady/` (`--steady`): the same performance without the breath (the swell only), the three
pairs in the basic room: what the breath was heard against (`serenade_mid_basic.wav` against
`steady/serenade_mid_basic.wav`).

The takes (`takes/`, `steady/takes/`, 48 kHz): `<part>.wav` the dry listening take,
`<part>_wxyz.wav` its four channels in pascals at 1 m.

The first two recordings' files (the abrupt attacks; the return at mf) were replaced in place
before the user asked that renders be kept; the first's playing is the score without its
sidecar of edits.

## The ear

The user (2026-12-14, on the first recording, the basic room): "the serenade sounds pretty
amazing. The only thing I can think that would improve it would be to not have the attacks of
the notes so abrupt. For the bass and cellos this is probably fine, but for the violins and
violas, have it swell into this powerful notes a little more gradually".

On the attacks' dry listening set (reports/strings/gestures/swell/README.md): "I do like 6. I
think the very first note of the piece though should keep it's accent, it's just about
smoothing the rest out and not having it so choppy sounding. And when the theme returns the
second time, this part should be softer and smoother as well".

On the second recording (that swell, the return at mf): "I think I made a mistake telling you
to make the second theme repeat softer, let's keep to the original dynamics for this. I think I
was thinking of the next bars after that which are a littel softer ... Also, I think the swell
amount should be varied based on how fast the notes are being played in succession. The
descending notes in the beginning sound good at this swell, but then there's some notes that
ascend a bit faster so thosed notes should probably attack a little faster. Also, if each held
note is exactly at one dynamic, we should try varying that, have the music breath a little
more dynamically as if they're flowing with it. If this sounds good, maybe we'll tack on
another couple bars". And: "there should be another room mode somewhere between the balance
of ortf and far. ortf is a little too 'Close to the strings' and far is a little too far away."

On the recordings so far: "these recordings have sounded ridiculously good ... if someone were
to just play this, I don't think I would be able to tell that this wasn't a real orchestra..
and I don't say that lightly."

**On the third recording (these files): "everything sounds good, and I like the 4 improvements
that the 'detailed' renders use, and I think the mid room setup should be the default."** So
the detailed room and the middle pair are how a recording is made (`ensemble.FIELD`,
`ensemble.PAIR_*`), and the swell by the notes' speed and the breath are how this piece is
played. (The breath against `steady/` has no verdict of its own beyond "everything sounds
good".)

## How it is played

The score stays as printed. How it is played is its sidecar of edits,
data/scores/tchaikovsky/serenade_strings/opening.edits.ly, which `scripts/rooms/serenade_edits.py`
writes from these rules (change the rules there, never the file; every size is design):

- **The swell** (the violins and the viola): a note the bow starts comes in under its level
  and grows to it, and falls back over its last 30 ms into the next bow start; its printed
  accent is off. A dotted quarter or longer: from 0.57 of its level (mp under f) over 0.24 s,
  the listening set's file 6. **A quicker note comes in quicker**: an eighth from 0.75 of its
  level in 0.08 s (the second recording: from 0.57 in 0.12 s), a duplet's eighth from 0.70 in
  0.12 s, a sixteenth from 0.83 in 0.04 s.
- Not swelled: the piece's first note (its accent and its own start), the last chord, the
  cello and the bass (the user: fine as they were).
- **The breath** (all five parts, together): over each phrase the level goes from 0.92 of the
  printed one at its ends to 1.08 at its peak (bars 1-2, 3-4, 5-7 peaking at bar 7's second
  sf, 9-10, 11-12, 13-15 rising into the last chord); and a held note (a dotted quarter or
  longer, not under a hairpin) blooms to 1.06 of its level at 7/16 of it and eases to 0.94 by
  its end.
- The printed dynamics are otherwise untouched: the return (bar 9) is ff.

A known weak spot, open: bar 8 (the cello's and the bass's run into the return) is outside
every phrase, so it sits at the phrases' low end, 1.4 dB under the steady version's at the
main pair. A run into a return wants to grow; making bar 8 the upbeat of the return's phrase
is the change, for the ear when the piece is next played (more bars).

## The numbers

Levels at each pair, dB SPL over the 15 bars (the detailed room; `render.json`):

| | violin I | violin II | viola | cello | bass | all |
|---|---|---|---|---|---|---|
| main pair, left | 74.3 | 72.2 | 74.7 | 70.6 | 74.3 | 80.5 |
| main pair, right | 73.1 | 70.3 | 75.5 | 71.0 | 75.2 | 80.5 |
| **middle pair, left** | 74.2 | 73.5 | 74.5 | 72.2 | 76.4 | 81.4 |
| **middle pair, right** | 73.4 | 72.5 | 75.8 | 72.9 | 78.0 | 82.1 |
| far pair, left | 71.3 | 73.1 | 72.9 | 69.9 | 76.8 | 80.4 |
| far pair, right | 73.5 | 70.8 | 72.6 | 71.6 | 76.5 | 80.5 |

The five sit within about 5 dB of each other at the main pair (each instrument's level is
players' sound power at ff, tutti/rooms/levels.py); at the omnis the bass is the loudest by
2-4 dB.
Against the basic room each player's level holds within 1.4 dB at the main and the middle
pair and 2.1 dB at the far pair.

**Where the middle pair sits.** From an omni source at the players' middle, the basic room:

| pair | the direct sound's 5 ms over the rest | C80 |
|---|---|---|
| main | + 8.1 dB | + 9.8 dB |
| middle | + 1.8 dB | + 3.8 dB |
| far | - 5.5 dB | - 1.2 dB |

Halfway between the other two is + 1.3 dB and + 4.3 dB: a pair of omnis at 3.5 m, or a pair of
cardioids at 5.5 m (+ 1.3, + 4.0 dB), which the players would fill only a narrow middle of. The
omnis 1 m apart put violin I and the bass about 1 ms apart between the two microphones: a full
width. (Not measured in the detailed room.)

**The level by section**, dB re each file's whole (the main pair, the basic room, to compare
the recordings; the third in the detailed room at the middle pair: -0.9, +1.4, -0.5, +0.2,
+2.5):

| | bars 1-4 | bars 5-7 | bar 8 | bars 9-14 (the return) | bar 15 |
|---|---|---|---|---|---|
| the first recording | -0.6 | +1.1 | -1.1 | +0.7 | +0.1 |
| the second (the return at mf) | +1.0 | +3.4 | +0.5 | -2.9 | -3.9 |
| the third | -1.0 | +1.5 | -2.6 | +0.8 | +0.2 |
| the third, `steady/` | -1.0 | +1.5 | -1.2 | +0.8 | -0.2 |

**The breath is small in level**: against the steady takes each part moves by - 1.5 to + 2 dB
over a half bar (W at 1 m, the sounding half bars but the last chord, whose level differs by
the take's draw).

Every written note sounds in its take (`scripts/rooms/takes_screen.py`: 264 notes; listed are
only lower notes of the last bar's rolled chord, five with the breath and three without, brief
as a rolled chord's are). The nine files: -20.0 LUFS, peaks -6.5 to -8.7 dBFS, no step between
samples over 0.17 of the peak.

To compute, on a machine another session shared: the five takes 4 min 48 s (steady) and 8 min
30 s (5 min alone, on the earlier recordings); the basic room for the six microphones 70 s;
the detailed room 41 min (the rays 3 min, the tail at the six microphones 35 min; 12 min for
four microphones on the first recording). With the takes and the responses kept, writing a set
again takes 2-3 min. Making this faster: docs/rooms/ROOM_SPEED_HANDOFF.md.

## Second order (SO4, 2026-12-15): nine adopted

The recording at four and at nine channels a player, A / B: second_order/ (its README). The
user: "nine sounds better, let's adopt it". **Every recording here (and steady/'s) is made
again at nine**, from takes made 2026-12-15, so their viola and cello are not the ones heard
before (f9b7cc0, the bowing work, moved them). **The recordings heard before are in
first_order/** (and first_order/steady/), with their takes (`<part>_wxyz.wav` four channels): the
only copy of that viola and cello. cut_ending/ is as it was.
