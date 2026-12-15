# The showcase video: a room recording with its picture

A video to post with a piece (YouTube): the recording as its sound, and a picture of how it was
made: the room, where the players sit and face, the microphones, and the sound going out from
each player into the room. **The format for every piece posted** (the user, 2026-12-14, on the
first one: "Excellent ... I'll probably use this video format for all the pieces I post up").

The first: Tchaikovsky's Serenade, bars 1-15, the recording heard and liked
(reports/rooms/serenade/cut_ending/serenade_mid_detailed.wav) ->
reports/rooms/serenade/cut_ending/video/serenade_mid_detailed.mp4. Script:
[scripts/rooms/serenade_video.py](../../scripts/rooms/serenade_video.py).

## Making one

```sh
uv run python scripts/rooms/serenade_video.py                     # cut_ending's recording
uv run python scripts/rooms/serenade_video.py --src reports/rooms/serenade   # another folder
uv run python scripts/rooms/serenade_video.py --still 12.0        # one frame as a PNG first
```

- Out: `<src>/video/<wav>.mp4`, 1920 x 1080, 30 fps, H.264 (crf 17), the WAV as AAC 320 kb/s
  at 48 kHz, unprocessed. `*.mp4` is git-ignored like the WAVs.
- Time: ~2 s a frame after the first (the first ~9 s: matplotlib's start), frames in pieces on
  `--jobs` processes (default the cores less 4, at most 10), joined by ffmpeg's concat: the
  Serenade's 46.6 s took 285 s on 10 workers. Needs ffmpeg on the path.
- Look at a few `--still`s first (a loud bar, the ending): labels collide easily, and a still
  costs 10 s against the whole video's 5 minutes.
- **Loudness:** the recordings are at -20 LUFS (the project's listening level). YouTube plays
  at about -14 LUFS and turns down louder uploads but never turns up quieter ones, so a -20
  file plays ~6 dB quieter than most videos. A louder copy for posting is a choice made per
  piece (raise it only as far as the peaks allow, so nothing clips), not done yet.

## How the picture lines up with the sound

Nothing about the picture is entered by hand: it reads the scene the recording was rendered
from, so a seat or a microphone moved in the piece's script moves in the video too.

- The recording's time zero is the takes' first sample: `scene.render` appends the room's
  response after the sound and adds nothing before it.
- Each part's take (`<src>/takes/<part>_wxyz.wav`) is laid at its start from
  `takes/starts.json`, as `ensemble.takes` lays it, at its player's level (`levels.gain`),
  turned as the scene turns it (`scene.seated`, `scene.facing`, the kind's `hold`).
- The bar counter: the takes start `SCORE_AT_S` (-0.3 s for the Serenade, from
  `starts.json`) into the score, the bar is `BAR_S` (6/8 at eighth = 126: 2.857 s).

## The frame

| where | what | drawn from |
|---|---|---|
| top | title, the piece's line, the clock and "bar n of 15" ("the room rings on" after) | the script's text; the clock |
| left, large | the plan of the whole room, the waves, the players and mics as dots, the close view's box, a 5 m bar | the room's preset (`presets.room`), the seats, the mics |
| right, top | the close view: each player's seat, an arrow where they face, a halo that swells with their level, an outline of their radiation pattern; the pair, each mic lit by its channel of the recording, the distance to the players | the seats; each take's W; the four channels' rms toward each direction; the recording |
| right, bottom | a section along the room through the players' middle: the height, the players near the floor, the mics on a stand | the room, the seats, the mics |
| bottom | the levels, scrolling (8 s back, 3 s ahead, the future dimmed, bar lines): each player's own sound and the two mics' | each take's W at its player's level; the recording |
| foot | the caption saying what the waves are | |

Colours: violin I gold, violin II coral, viola green, cello blue, bass violet (`COLORS`); the
mics white.

## What is measured and what is illustration

- **Measured (the recording's own data):** the room's size, every seat, facing and microphone,
  each player's level over time, each mic's level, and each instrument's radiation pattern:
  toward u the pressure W + u . (X, Y, Z) of its four channels turned into the room, rms over
  the whole piece (a pattern averaged over the music, not one note's). The Serenade's are
  nearly round with a lean (first order, averaged).
- **Illustration (design, for the picture; the caption says so):**
  - the waves are not the room engine's field: a ripple from each player at its level
    (`RANGE_DB` 40 dB drawn, a soft curve), going out at 10 m/s with 2 m between ripples
    (`V_MS`, `LAMBDA_M`). Sound is 34 x faster: at the true speed a wave crosses the room in
    under a tenth of a second, 2-3 frames, and the ripples would alias at 30 fps. So what is
    drawn arrives late: a reflection 20 m away shows 2 s after it was heard;
  - reflections are mirror images of each player in the walls, to the second
    (`MAX_ORDER`), each wall keeping 0.7 of the wave (`WALL_KEEP`); the plan holds the
    height at 1 m, the section the width at the players' middle;
  - the later reverberation is a glow: the players' summed power through the room's 2.2 s
    decay (`RT60_S`, the scoring stage's measured 2.1-2.2 s).

## A new piece

The script is the Serenade's today. What is the piece's and has to come from the next one:

1. **The scene:** it imports `scripts/rooms/serenade.py` for `PARTS`, `SEATS`, `MIDDLE_M`,
   `ROOM` and `mics()`. A new piece's script should expose the same names; then the video
   script takes the piece's module as an argument (not built: today `import serenade`).
2. **The pair:** the mics drawn and lit are those named `mid_*` (the default pair,
   `ensemble.PAIR_*`). Another pair needs its prefix.
3. **The text:** the title, the line under it, `BAR_S`, the "of 15", `SCORE_AT_S` (read it
   from `starts.json`).
4. **The players:** `NAMES` and `COLORS` per part; a part not in them fails. More than five
   players: the lanes get thinner (`LANES_PX`), the close view busier.
5. **The close view:** `ZOOM` (the box in m) must hold every seat and the pair with room for
   the names; `LABEL_SHIFT` moves a name that hits an edge or another (the bass's, today).
   A section or an orchestra spread wider needs a larger box or the names dropped.
6. **A section** (several players a part) or a floor-plan room: not tried.

Moving these into a small per-piece block (or reading them from the score and the piece's
script) is the obvious next step once a second piece is posted.
