# The room

Started 2026-12-14 on the branch `room` (worktree `D:\Claude Code Projects\Tutti-room`), on
main since the same day (the user: "we can just merge this to main and then the handoff can
start building from main"); the speed work (the branch `room-speed`) merged the same day and
the worktree removed, its listening files copied to the main folder. The
user's brief: the room the orchestral instruments sit in; the reverberation computed from
physically placed sources and placed recording devices; instruments that have a direction are
pointed in the room and the devices capture them by it; a clean recording first (the microphone
and preamplifier chains are not the concern now); the strings' directivity on by default
(the same day: on for a room's render, off while composing); a string quartet in a recording
room with a stereo pair as the first test; and a report of ways to make the room's sound more
real (then: build the first four and hear them).

## Status (2026-12-14)

- **The engine is ported** from VST Experiments at afe9c421 (docs/port/PORT_MANIFEST.md "The
  room"): `tutti/rooms/` (Python) and `crates/roomsim/` (the GPU kernels with CPU references,
  the Python module `roomsim`). The same scene gave the same responses in both repositories
  bit for bit at the port (a shoebox and a floor-plan room with a gable ceiling, two
  sources, three microphones, the numpy backend). Since 2026-12-14 the diffuse tail runs in
  Rust (`field.ENGINE`), so the responses are VST Experiments' to round-off, and to the bit
  again with `field.ENGINE = "numpy"` (the user: "I don't really care about bit for bit
  agreement"). The engine's own record is
  [ROOM_LOOP_PLAN.md](ROOM_LOOP_PLAN.md) (copied; [ROOM_RUST_PORT.md](ROOM_RUST_PORT.md) is its
  backlog note on a Rust port).
- **A clean recording** (`tutti/rooms/scene.py`): sources placed and turned, ideal first-order
  microphones placed and aimed (`entries.ideal_table`: omni to figure-8, flat, with the
  proximity effect of a point source), prints in pascals, stereo mixes at -20 LUFS.
- **Sources with a direction**: a take's four channels W, X, Y, Z are four sources in one
  place, an omni and a dipole along each of the room's axes (`directivity.Dipole`), in the
  image sources, the rays, the diffraction and the wave solver. Turning a player turns the
  signals (`scene.seated`, `scene.facing`), not the room's responses.
- **The strings' directivity is on for a room's render and off while composing** (the user,
  2026-12-14: "switched on during the room render ... While you're actually composing in the
  app, I think directivity should be off just to save compute"; the first build had it on for
  every take). `tutti_session::render::render(..., directions)`: the composer app passes
  false, `tutti render --channels WXYZ.wav` true. The sound toward the top is the same to the
  bit either way, so a piece keeps one key: a piece composed without its channels is played
  once more, with them, when a room asks (`TakeCache::has_channels`, `<key>.wxyz`), and
  nothing composed is ever recomputed for the listening take. Each instrument's direction in
  the room will be set in the app's room window when there is one (not built); today a
  script seats the players (`scene.seated`, `scene.facing`). The Python experiment route
  (`tutti.strings.spec.simulate` / `play`, `directions=False`) is unchanged.
- **The scoring stage** (`config/rooms/scoring_stage.yaml`): Abbey Road Studio One's box, its
  walls solved from the published reverberation time. Measured in the engine as a hall is
  (`tutti/rooms/measures.py`): see "The room".
- **Each instrument's level** (`tutti/rooms/levels.py`, `config/rooms/source_levels.json`): one
  gain per instrument to players' measured sound power at ff (Weinzierl et al. 2018). See
  "Levels". The four strings and, since 2026-12-15 (WR5), the clarinet.
- **The first wind in the room** (2026-12-15, WR5): the clarinet as two sources (the holes, the
  bell; docs/rooms/SECOND_ORDER_PLAN.md SO2b), alone and in a quintet with the quartet sketch
  (`scripts/rooms/clarinet_room.py` -> reports/rooms/clarinet/). **Awaits the ear.**
- **The first test**: `scripts/rooms/quartet.py` -> reports/rooms/quartet/ (its README lists
  the files and the numbers). **Awaits the ear.**
- **A big room's field** (`tutti/rooms/field.py`, 2026-12-14, the user: "do the first 4 ways
  to make the room more realistic and see what that sounds like"): late reflections exact by
  their order, walls that scatter, the late field by direction and time, nine octave bands;
  each a switch. See "The big room's field". **Adopted by ear, all four (the user,
  2026-12-14, on the Serenade: "I like the 4 improvements that the 'detailed' renders
  use"): `tutti.rooms.ensemble.FIELD` is the room a recording is made in.** `Scene.field`
  itself still defaults to None (the field is a shoebox's). The quartet's ladder, a step at
  a time (`scripts/rooms/quartet.py --ladder` -> reports/rooms/quartet/field/), has no
  verdict of its own, and `quartet.py`'s main set is still the basic room's.
- **The pair a recording is made with** (`ensemble.PAIR_*`, the user on the Serenade: "the
  mid room setup should be the default"): two omnis 1 m apart, 3.5 m from the players'
  middle and 3 m up.
- **Players in a room** (`tutti/rooms/ensemble.py`): what every recording of bowed strings
  needs between a score and a scene: a score's parts as takes with their directions (kept,
  played again when the score changes), seats on an arc, stereo pairs, the seated sources at
  their levels. `scripts/rooms/takes_screen.py` lists any written note that does not sound in
  its take.
- **Tchaikovsky's Serenade for Strings, Op. 48**: the first movement's first 15 bars, one
  player a part (the user, 2026-12-14: "try out the first few bars ... We can even do just one
  instrument per part"): transcribed from a typeset the user saved
  (data/scores/tchaikovsky/serenade_strings/opening.ly; data/scores/README.md), the divisi as
  double stops; `scripts/rooms/serenade.py` -> reports/rooms/serenade/: the five players
  through a main pair and a far pair, in the room as the engine came and with the big room's
  field. **The user (2026-12-14, on the room as the engine came): "the serenade sounds pretty
  amazing"**; the one ask: the violins' and violas' attacks less abrupt, a swell into the loud
  notes (the cellos and the bass are fine). On the dry listening set
  (reports/strings/gestures/swell/, docs/strings/GESTURES_PLAN.md): **"I do like 6"** (the
  level growing from mp to f over 0.24 s), the piece's first note keeping its accent, "when
  the theme returns the second time, this part should be softer and smoother as well". Played
  that way by the score's sidecar of edits (`opening.edits.ly`, written by
  `scripts/rooms/serenade_edits.py`; the score stays as printed). **On that second recording
  the user took the softer return back** ("I made a mistake ... let's keep to the original
  dynamics for this. I think I was thinking of the next bars after that": the score's bar 16
  is a violin run at mf, bars 17-21 the theme a third time at ff but slurred and without the
  basses, f from bar 22, mf at 28, p, pp by bar 35) and asked for three things, all in the
  third recording: the swell quicker on quicker notes, the level breathing over phrases and
  inside held notes (docs/strings/GESTURES_PLAN.md; `steady/` is the same without the
  breath), and **a pair between the two** ("ortf is a little too 'Close to the strings' and
  far is a little too far away"): `mid`, two omnis 1 m apart, 3.5 m from the players' middle
  and 3 m up, placed where the direct sound against the room measures halfway (direct / the
  rest + 8.1, + 1.8, - 5.5 dB at the main, middle and far pairs; C80 + 9.8, + 3.8,
  - 1.2 dB). **The user on the recordings so far (2026-12-14, the first two): "these
  recordings have sounded ridiculously good ... if someone were to just play this, I don't
  think I would be able to tell that this wasn't a real orchestra.. and I don't say that
  lightly."** (What that verdict covers: five solo players at f and ff over 15 bars; sections
  of several players, the soft dynamics and the winds in the room are not heard yet.)
  (The files' names since: `basic` the room as the engine came, `detailed` the big room's
  field; the user asked what "as it was" meant.) **On the third recording: "everything
  sounds good, and I like the 4 improvements that the 'detailed' renders use, and I think
  the mid room setup should be the default."** The recording is
  `serenade_mid_detailed.wav`; every other file is kept ("you're not getting rid of the
  serenade renders are you? I want to keep those"). **The recording made faster
  (2026-12-14, the branch `room-speed`; docs/rooms/ROOM_SPEED_HANDOFF.md "The outcome",
  reports/rooms/speed/README.md):** the takes side by side (497 -> 163 s, sample for
  sample), the field's rays and its tail at the microphones in Rust (the rays to the bit,
  the tail to round-off; the Serenade's detailed room 233 s against about 40 min; shared
  machine). The old against the new recording (reports/rooms/speed/listen/),
  the user (2026-12-14): "they sound the same, everything is all good". Then, at the user's
  word ("if it's a minute saved we can do that ... let's try to resolve the cello issue"):
  the basic room's diffuse tail by the same Rust kernel (round-off apart; 161 s shared ->
  31.5 s idle), and **the takes ring out** (`tutti render --ring-out`, asked by
  `ensemble.takes`): a take was cut 1.2 s after its last note, the Serenade's cello 24 dB
  under its last chord, a step at 43.42 s in every recording; now the engine runs on with
  the player held until the sound is 60 dB down, and the take is the old one to the sample
  up to its old end. **The Serenade is regenerated with it** (58.7 s, the cello ringing
  13.3 s; the files heard before are in reports/rooms/serenade/cut_ending/ and
  steady/cut_ending/): **the new ending awaits the ear.** Still open from before: "If this
  sounds good, maybe we'll tack on another couple bars". A rule of the player from the swell
  or the breath is the user's call.
- Not ported: the microphone and preamplifier chains (the clean microphones need none), the
  capsules' BEM tables (`entries.entry_table` refuses a capsule on its body), the old scene
  files and their balance, the binaural head. They stay in VST Experiments until the gear is
  imported (docs/port/ORCHESTRA_REPO_PLAN.md OS2).

## How a recording is computed

1. **Each source's direct sound and reflections** as image sources, each with the direction it
   leaves the source in (so its own mix of W, X, Y, Z) and the direction it reaches the
   microphone from (so the microphone's pattern), the walls' absorption per octave band, the
   air (ISO 9613-1) and 1 / r. A shoebox: every image up to `ism_s` (0.15 s in the quartet). A
   floor-plan room: images to four reflections and 50 ms, objects to two, edges diffracting
   (Biot-Tolstoy-Medwin).
2. **The late field** as 96 plane waves from all around, shared by every microphone (two spaced
   microphones cohere as in a diffuse field), per octave band a noise with the room's decay:
   Eyring's in a shoebox, ray-traced in a floor-plan room (walls scatter by a coefficient).
3. **Optionally the wave solver** under a crossover (finite differences on the GPU): the room's
   modes. Off in the quartet (see "Ways to make it more real", 5).
4. Each source's channels through its responses, summed per microphone: the print, in pascals.

## The room

Abbey Road Studio One: 28.2 x 16.1 x 12.2 m, reverberation time about 2.2 s at mid frequencies,
"rising slightly at the lower frequencies and remaining fairly constant at high frequencies"
("Acoustics of Recording Studios", Acoustics Today, April 2013;
web: https://acousticstoday.org/issues/2013AT/Apr2013/files/basic-html/page12.html, page13.html).
The article's volume is 6,172 m^3, the box's 5,539 m^3: the real room is not a plain box. Its
surfaces are not published per band, so with a wood floor and a plaster ceiling (provisional)
the walls' absorption is solved per band from the reverberation time
(`scripts/rooms/scoring_stage_fit.py`; 0.23-0.28: design: fitted). The low end's "slightly" is
read as + 15 % at 125 Hz (provisional).

Measured in the engine (an omni source at the quartet's middle, an omni microphone 9 m away):

| band, Hz | 125 | 250 | 500 | 1k | 2k | 4k | 8k |
|---|---|---|---|---|---|---|---|
| Eyring, s | 2.52 | 2.37 | 2.19 | 2.19 | 2.19 | 1.72 | 0.99 |
| T30, s | 2.37 | 2.48 | 2.24 | 2.18 | 2.13 | 1.76 | 1.09 |
| EDT, s | 2.76 | 2.65 | 2.21 | 2.14 | 2.33 | 1.81 | 1.48 |

The critical distance (where a source that sounds the same every way is as loud as the room) is
2.9 m. Other real rooms noted for presets, not built: Abbey Road Studio Two (about 18.3 x 12.2
x 7.0 m, from a search summary of P. C. Dix's Institute of Acoustics paper, not read), AIR
Lyndhurst (a hexagonal hall of about 300 m^2 with a movable canopy), Teldex (455 m^2).

## Levels

The room adds the instruments as they are, and they were never on one scale: each was fitted to
its own recordings (a spectrum's shape, a dynamic's range). Measured from the takes' channels,
the cello's sound power came out 10-17 dB over the violins' and the viola's at the same dynamic,
and the first recording was a cello with three faint instruments.

So each instrument has one gain (`config/rooms/source_levels.json`,
`scripts/rooms/strings_levels.py`): the gain that puts its two-octave scale at ff on players'
sound power at ff.

The players: Weinzierl, Lepa, Schultz, Detzner, von Coler and Behler, "Sound power and timbre
as cues for the dynamic strength of orchestral instruments", J. Acoust. Soc. Am. 144 (3),
2018, Table I (the PDF: `cache/rooms/sources/weinzierl_2018_sound_power.pdf`, saved by the
user). Single notes over each instrument's chromatic range, played "as soft as possible" and
"as loud as possible", 32 microphones on a sphere in an anechoic room; `LW_ff_av` and
`LW_pp_av` are the means over the notes weighted by how often each pitch occurs in the
instrument's parts in Beethoven's symphonies. The whole table (winds, brass, harp and timpani
too) is `levels.WEINZIERL_2018`, for when those instruments come into the room.

| dB re 1 pW | violin | viola | cello | bass |
|---|---|---|---|---|
| ours at ff | 81.6 | 73.8 | 91.5 | 90.8 |
| the players' ff (`LW_ff_av`) | 91 | 93 | 93 | 96 |
| gain, dB | + 9.4 | + 19.2 | + 1.5 | + 5.2 |
| ours at pp, with the gain | 76.1 | 76.9 | 76.4 | 81.2 |
| the players' pp (`LW_pp_av`) | 56 | 62 | 70 | 70 |
| our range pp to ff, dB | 14.9 | 16.1 | 16.6 | 14.8 |
| the players' | 35 | 31 | 23 | 26 |

- The paper has no forte: the first build's forte values were Meyer's from model knowledge
  (89 / 87 / 90 / 92). With the new gains our forte scales come out at 88.4 / 90.8 / 90.6 /
  94.5, within 4 dB of those.
- **Our instruments' dynamic range is about half the players' in decibels** (15-17 dB against
  23-35). The gain cannot change that and does not try: the top is on the players', so our pp
  is 6-20 dB louder than theirs. The players' extremes are "as soft / as loud as possible";
  each instrument's range is its own question (its player's forces, its bow), not the room's.
- The measures differ: theirs is a pitch-weighted mean of single notes, ours a scale's power
  from the lowest string up two octaves. A string instrument's notes spread +- 6 dB in the
  paper's data.
- Run the script again after anything that changes an instrument's output.

**The first wind, the clarinet (2026-12-15, WR5; docs/woodwind/WINDS_RUST_PLAN.md "Status"):**
`scripts/rooms/wind_levels.py` plays `data/scores/sketches/wind_level_scales.ly` (a two-octave
scale at ff, concert F3-F5: written G3-G5 on the B-flat, the chalumeau, the throat and the clarion)
through the session's 18 channels and writes only the winds' entries (the strings' stay). A wind
is two coherent sources 0.38 m apart along the bore (the holes and the bell, SO2b), so its power
is their far field's over the sphere with the interference (`levels.sources_power_db`: the cross
spectra by Welch, the sphere's mean of the phased functions; checked in
tests/rooms/test_second_order.py against +3 dB for two in one place, 1 + sinc kd for two omnis,
the sign of a moved source and a brute-force far field). On the scale the interference moves the
power 0.01 dB from the plain sum of the two (96.41 against 96.42 dB): the two sources share
little of a band (the bell carries the top, the holes the rest).

| dB re 1 pW | clarinet |
|---|---|
| ours at ff | 96.4 |
| the players' ff (`LW_ff_av`) | 102 |
| gain, dB | + 5.6 |
| ours at pp, with the gain | 88.8 |
| the players' pp (`LW_pp_av`) | 69 |
| our range pp to ff, dB | 13.2 |
| the players' | 33 |

As the strings', our range is under half the players' (13 against 33 dB), so our pp is 20 dB
over theirs: the clarinet's own question (its breath law's pp, `loudness.PLAYERS_KPA`'s
provisional pp), not the room's. The first listening set: reports/rooms/clarinet/
(`scripts/rooms/clarinet_room.py`: the clarinet alone and a quintet with the quartet sketch, the
mid pair, the detailed room; awaits the ear).

## The big room's field (built 2026-12-14, adopted by ear the same day)

The first four of "Ways to make it more real" below, built for a shoebox (the scoring stage is
one) as four switches of `tutti.rooms.field.Field`, passed as a scene's `field`. All off is the
engine as it was, to the bit (VST Experiments' responses on the port's check scene: to the
bit with `field.ENGINE = "numpy"`, to round-off with the tail in Rust).
Nothing is a default until heard.

| switch | what it does |
|---|---|
| `exact_orders` (2 in the ladder) | reflections of up to two bounces are image sources whenever they arrive, not only before `ism_s` |
| `scatter` | a wall mirrors 1 - s of what it reflects and scatters s by the cosine law; an image keeps sqrt(1 - s) per bounce, the scattered part is carried by rays |
| `directions` | each of the tail's 96 plane waves has its own envelope per band, from when and from where the rays reach the microphones |
| `wide` | nine octave bands, 63 Hz to 16 kHz, in place of seven |

How it is computed (`field.trace`, numpy; 400,000 rays a place, about 30 s):

- Rays leave each place (the four channels of an instrument share them, each with its own
  energy per ray: 1 for W, the dipole's square for X, Y, Z), lose each wall's absorption per
  band, and at each wall are mirrored or, with the wall's chance, scattered. Where the
  scattering differs between bands the two branches carry each band's own share, so every band
  keeps its own balance of mirrored and scattered sound.
- A ray counts where it crosses a sphere of 1 m around a group of microphones (those within
  0.5 m of each other share one: a pair), by time (5 ms), by the plane wave it arrives as and
  by band. **What the image sources already carry is left out**: a ray only mirrored so far,
  of an order the images hold or arriving before the hand-over. So the images and the tail
  meet by their energies and nothing is matched: per sample <h^2> = 4 pi c w / fs, w the
  counted energy density.
- The tail is the engine's own shared plane waves (their phases about the room's centre, so
  microphones far apart cohere as a field's do), each with its envelope per band, read at the
  sphere's own time.

Checked (tests/rooms/test_field.py):

- **In a box of mirrors the rays' count is the image lattice's energy**: per band and time
  window to 0.7 s within 0.03 dB in the scoring stage (400,000 rays).
- **The published reverberation time holds with the walls scattering**: traced 2.28 / 2.28 /
  2.24 s at 500 Hz / 1 kHz / 2 kHz (published: about 2.2 s; Eyring's 2.19), 2.60 / 2.47 s at
  125 / 250 Hz, 1.74 / 0.99 s at 4 / 8 kHz. The walls needed no new fit. **As a box of mirrors
  the same room rings 3.0-3.3 s**: the sound that travels between the floor and the ceiling
  never meets the absorbing walls. Eyring's formula assumes the walls scatter.
- A room with one dead end: the late field comes from the live end, and a cardioid aimed at
  the dead end hears 40 % less tail or more than one aimed away; with `directions` off both
  hear the same.
- With nine bands the top octave has its own air: 0.40 s at 16 kHz against 0.99 s at 8 kHz
  (before, everything above 5.6 kHz decayed as 8 kHz: in a box of mirrors the tail's
  12-20 kHz was 12-60 dB over the image sources').

Provisional in it:

- **Scattering per material** is one number (`polyroom.SCATTERING`: the stage's walls 0.5,
  wood floor 0.1, plaster 0.05; provisional: model knowledge), read as the value at 707 Hz
  with the scattered share's odds growing as sqrt(f) (`field.scattering`: the walls 0.30 at
  125 Hz to 0.77 at 8 kHz; design, the shape of ODEON's curves as remembered).
- **63 Hz and 16 kHz absorption**: a tabulated material's 125 Hz and 8 kHz values again,
  except the stage's walls at 63 Hz (0.21: fitted to a reverberation time 25 % over the mid
  bands', provisional: "rising slightly at the lower frequencies").
- With `exact_orders` and the engine's own tail (the ladder's step 1 alone) the late
  reflections are added on top of the noise tail; the traced field counts them out.

**What `exact_orders` is worth here: almost nothing, measured.** The quartet's files already
carry every image to 0.15 s, chosen past every wall's first reflection. In this room the last
first-order reflection arrives at 86-107 ms and the last second-order one at 170-191 ms: after
0.15 s only 1 or 2 arrivals of about 150 are of two reflections or fewer, 1-2 % of the energy
between 0.15 and 0.2 s (counted in the image lattice at 1 kHz). The first proposal's gap was the
floor-plan rooms' (50 ms and four reflections), not the shoebox's at this `ism_s`. The switch
stays as the rule that lets the hand-over be by order once walls scatter.

**The ladder, measured** (reports/rooms/quartet/field/README.md has the tables): step 1
measures as step 0, as counted; scattering is the step that moves the room (T30 0.05-0.12 s
longer, the 8 kHz band 2.4-3.4 dB clearer with its early decay 0.4-0.5 s shorter, the early
decay at the main pair 0.1-0.5 s longer below 4 kHz); the tail's directions hardly move an
omni's measures and take 1.3 dB of the 125 Hz octave from the main pair's cardioids; nine
bands take 3.3 dB of the 16 kHz octave from the far pair. The loudness at the microphones holds
through the steps within 0.4 dB.

Cost (the quartet: 16 channels to 4 microphones, 75 s; numpy, the images on the GPU): 50 s
as the engine came; 6-8 min with the traced field: the rays 2-3 min (30-37 s a place), the
tail at the microphones 4-5.5 min (each channel's 96 plane waves shaped per band).

Not built: the same for floor-plan rooms (their rays are `polyroom.ray_decay`'s: no directions
kept, images to four reflections); the tracer and the tail's shaping in Rust / on the GPU;
scattering coefficients from a source per material.

## Ways to make it more real

What the engine did at the first test against what a large room does, in the order proposed.
**1-4 are built** ("The big room's field" above; 3 and 4 in the other order there).

1. **The exact reflections stop too early for a big room.** In a floor-plan room the images
   hand over to the noise tail at 50 ms and four reflections; a shoebox's at `ism_s`. In a
   5,500 m^3 room the first reflections arrive 35-110 ms after the direct sound (the ceiling
   at + 53 ms, the far wall at + 100 ms) and are still sparse then (about 600 a second at
   80 ms, 2,000 at 150 ms). A big room's signature is that gap and those few strong late
   reflections; turned into noise they are a smaller room's wash. To build: the early field by
   reflection order instead of by time (first and second order always exact, whenever they
   arrive), the rays carrying the rest. The shoebox can already be asked: the quartet's files
   use 0.15 s (a take with 0.4 s was the first build's cheapest form of this; the field's
   `exact_orders` replaced it).
2. **Walls scatter, and the images do not know it.** Every image is a perfect mirror's; the
   scattering coefficient only shapes the ray-traced decay of floor-plan rooms. A scoring
   stage's walls are built to diffuse ("irregular shapes for diffusion"). To build: each
   reflection's specular part reduced by (1 - s) per bounce and per band, the scattered part
   sent to the late field with its own arrival time (the rays), so a reflection off a
   diffusing wall is softer and smeared, and a box's flutter between parallel walls dies as it
   does in a real room. Scattering per octave band (one number per material today, provisional).
3. **The late field is the same from every direction and at every moment.** 96 equal plane
   waves. In a long room the late sound comes more from the far end at first; a cardioid
   aimed at the players and an ambience pair aimed away should hear different tails. To build:
   the rays' arrivals at the microphone kept by direction and time (they are traced already),
   the plane waves weighted by them.
4. **Seven octave bands, 125 Hz to 8 kHz.** The top band stands for everything above 5.6 kHz
   (the air takes 16 kHz three times faster than 8 kHz: the tail's top is too bright), the
   bottom band for everything below 180 Hz (the cello's and the bass's fundamentals, 41-130 Hz;
   a hall's bass rise). To build: a 63 Hz and a 16 kHz band, materials tabulated there, or the
   air applied per frequency inside the tail.
5. **The room's modes.** The wave solver exists and is off here: this room's Schroeder
   frequency is about 40 Hz (2000 sqrt(T / V)), so separate modes matter only for the bass's
   lowest notes. Worth a listen at a 125 Hz crossover with the bass in the room; small rooms
   need it far more.
6. **Players move.** A violinist sways and turns; with direction channels that is a rotation of
   the signals that changes in time, at no cost in the room. To build: a slow sway per player
   (a rule with a drift, as every gesture), sizes from a source (motion capture of players).
   Already there without it: each body mode has its own lean, so vibrato moves the sound's
   direction with the pitch (Weinreich's "directional tone colour").
7. **The source's pattern is first order.** W, X, Y, Z: an omni and three dipoles. Real
   instruments split into several lobes from 1-2 kHz up. Second order (nine channels) needs the
   bodies' patterns fitted to full spheres (TU Berlin's), and was left to be judged in a room on
   a section (docs/strings/VIOLIN_DIRECTIVITY_PLAN.md). The winds and brass: the trumpet's bell
   pattern (its BEM) as a patterned source instead of the fixed 45 degree listening point; the
   woodwinds radiate from their open holes (docs/port/ORCHESTRA_REPO_PLAN.md OS4).
8. **People and furniture.** Players, chairs and stands absorb and scatter; an orchestra covers
   half the floor (Beranek's seated-orchestra absorption). The floor under a cello or a bass is
   driven through the endpin and radiates: a riser is part of the instrument.
9. **Microphones.** Ideal patterns today. Real ones differ where it matters for an orchestra:
   an omni on a sphere (the Decca tree's M 50) turns directional above 1-2 kHz; cardioids'
   patterns change with frequency. The capsule tables and chains come with the gear import; a
   binaural head (VST Experiments' solver) for headphones.
10. **Walls by angle.** One absorption per band at every angle, no phase; grazing reflections
    (the floor's, between a seated player and a microphone above) differ. The engine's materials
    already have impedances for the treatments (`materials.py`); the images could use them by
    angle.

Recommended order: 1 and 2 together are the big room's character (one build each, 1 first),
then 4 (cheap, audible in the tail), then 3. 6 is cheap and would be heard at once on solo
lines. 5, 7-10 as their need shows.

## Open calls (the user's)

- **The Python route's default.** `tutti.strings.spec.simulate` / `play` still take
  `directions=False`. Turning it on there swaps numpy's body step for Rust's own (a 1e-11
  difference that a bowed string grows into another performance of the same statistics) and
  costs 9-22 % a take, so every stored Python reference would move. The room reads the Rust
  route. Left as it is unless asked.
- **The room in the composer app**: a window that seats the instruments, turns them and
  places the microphones, and renders with the directions on (the user, 2026-12-14). Not
  built: the session's switch is there (`render(..., directions)`), the app passes false.
- **Our instruments' dynamic range** against the players' (above): each instrument's own.
- The seating and the microphones' places in the quartet are design; so is the scoring stage's
  floor and ceiling. A chamber-sized room preset for a quartet (Studio Two's size) is not built.

## Housekeeping

- A worktree's `cache/` and `real instrument samples/` are junctions to the main folder's.
  **Remove them with `cmd /c rmdir` before removing the worktree**, or the main folder's cache
  goes with it (done for `Tutti-room`, 2026-12-14).
- `uv sync --extra digitize` builds `roomsim` too now (wgpu: a few minutes the first time).
  `$TUTTI_ROOM_BACKEND` picks gpu / cpu / numpy; `$TUTTI_GPU=off` turns the GPU off in the
  crate.
- A scene's responses are cached in `cache/rooms/responses/` by the room, the places, the
  microphones and the engine's code (the newest 24 kept).
