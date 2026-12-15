# Second order: nine channels toward every side

Decided 2026-12-15 (the user, after the numbers below: "if it's not too bad I think we should do
this for the oboe, clarinet, and the strings as well"). Built on the branch `winds-rust`, a piece
per session; the order and the ticks are in docs/woodwind/WINDS_RUST_PLAN.md "Sessions".

## Why

A first-order source (W, X, Y, Z: an omni and three dipoles) can stand at most 4.8 dB above its
mean power in its loudest direction ((L + 1)^2 = 4); second order (nine channels) 9.5 dB (9).
TU Berlin's measured players at ff (the loudest direction over the mean over the sphere, from
their spherical-harmonic data; `scripts/strings/violin_directivity.py`'s `tub_load` reads them):

| | 500 Hz | 1 kHz | 2 kHz | 4 kHz | 8 kHz |
|---|---|---|---|---|---|
| Clarinet | +9.8 | +8.8 | +10.3 | +11.4 | +13.5 |
| Oboe | +6.6 | +7.3 | +8.9 | +10.3 | +10.1 |
| Trumpet | +5.3 | +6.6 | +11.2 | +13.7 | +13.7 |
| Violin | +6.6 | +7.9 | +8.5 | +9.7 | +8.9 |

The quietest tenth of directions sits 11-19 dB under the mean. First order holds under half of
it in dB; second order nearly all to ~4 kHz. Above that the real lobes are finer still.

## The convention (every piece uses this)

Toward the unit vector u = (x, y, z) in the source's frame the sound is

    W + X x + Y y + Z z + V sqrt(3) x y + T sqrt(3) y z + R (3 z^2 - 1) / 2
      + S sqrt(3) x z + U (sqrt(3) / 2) (x^2 - y^2)

the real spherical harmonics to order 2, Schmidt semi-normalized (SN3D: each order-2 function's
mean square over the sphere is 1/5, an order-1's 1/3). Channels in this order: **W, X, Y, Z, V, T,
R, S, U** (0-8). The first four are today's, unchanged: a four-channel take is a nine-channel one
with V-U nought, and a reader that wants four takes the first four.

- **Projection** (a pattern p(u) known over the sphere): each channel is (2 l + 1) x the mean over
  the sphere of its function times p (W: the mean; X-Z: 3 x; V-U: 5 x).
- **Turning a source** (`tutti.rooms.scene.seated`): W stays; (X, Y, Z) turns as a vector,
  d -> R d; the order-2 part as the symmetric traceless matrix Q with u^T Q u equal to it:
  Q -> R Q R^T. From the channels, Q = [[ (sqrt(3)/2) U - R/2, (sqrt(3)/2) V, (sqrt(3)/2) S ],
  [ (sqrt(3)/2) V, -(sqrt(3)/2) U - R/2, (sqrt(3)/2) T ], [ (sqrt(3)/2) S, (sqrt(3)/2) T, R ]]
  (check: u^T Q u gives the formula above, using x^2 + y^2 + z^2 = 1); back from Q: R = Q_zz,
  U = (Q_xx - Q_yy) / sqrt(3), V = 2 Q_xy / sqrt(3), S = 2 Q_xz / sqrt(3), T = 2 Q_yz / sqrt(3).
  SO1 verifies these with a test.
- **A pattern symmetric about the axis a** (the winds' sources on their bore): its order-2 part
  is c P2(u . a); with a = x, P2(x) = -R/2 + (sqrt(3)/2) U in the channels' functions, i.e. R gets
  -c/2 and U gets (sqrt(3)/2) c.
- **Files**: a take's channels file holds 4 or 9 channels in this order (`<part>_wxyz.wav` keeps
  its name).

## What it costs (estimated 2026-12-15, before building)

- **The room**: each channel is its own engine source (`scene._parts`), so a player costs ~2.25 x.
  The Serenade (5 players, 6 microphones, idle machine): the detailed room 127 s -> ~285 s, the
  basic 31.5 s -> ~70 s. The responses are cached per seating and microphones and don't depend
  on the signals: editing the music doesn't pay the room again.
- **The strings**: their four channels cost a take 9-22 % (VIOLIN_DIRECTIVITY_PLAN.md); nine
  ~15-35 % over today's four. Only takes asked for a room (`--channels`); the composer app plays
  none.
- **The winds**: a second kernel on the same hole and bell flows, a few percent of the engine.
- **Once**: the Serenade's cached parts re-render (~2 min), every room response recomputes.

## The pieces

### SO1. The room takes nine channels

- `tutti/rooms/directivity.py`: an order-2 channel's pattern beside `Dipole` (its `emit` the
  channel's function of the room-frame direction, as `Dipole.emit` is), in the cache key
  (`scene._key`'s `pat`).
- `tutti/rooms/scene.py`: `_parts` gives channels 4-8 their patterns (seeds as today: one per
  channel); `seated` turns nine channels (above) and four as before.
- The wave solver (`tutti/rooms/wave.py`) has a dipole's two-point stencil and nothing for order
  2: refuse an order-2 channel with the solver on, clearly (the adopted room has it off,
  `ensemble.FIELD`). The image sources, the diffraction, the rays and the field take any `emit`:
  confirm each, don't assume (`shoebox.room_responses`, `diffraction.py`, `field.py`, roomsim's
  kernels: is anything order-1 only, e.g. a power factor or a mean of |D|^2?).
- `tutti/rooms/ensemble.py`: `takes` accepts 4- or 9-channel files (today it asserts 4).
- Tests (`tests/rooms/`): the rotation identities (a source's pattern toward u equals the turned
  source's toward R u, for random R and random nine channels); a four-channel source and the same
  as nine with V-U nought give the same prints, bit for bit; a free-field check (the direct
  sound at microphones around a source follows a known order-2 pattern); the order-2 functions'
  mean squares are 1/5 and orthogonal.
- Measured: the Serenade's detailed and basic rooms with nine channels (V-U nought or synthetic),
  times against the table above.
- Nothing audible changes: the strings still send four channels until SO3.

**SO1's outcome (done 2026-12-15).**

- **The audit, before any change.** Every path takes any `emit`, signed, with no order-1 step:
  the image sources and the diffraction weight each path by `emit_cap` (signed D toward where
  it leaves); the basic tail starts from the window's image energy with |D| per band, each
  channel its own noise; the rays (`_ray_weights`, `field.trace`, roomsim's `binned` and
  `rays.rs`) start with |D|^2 per channel and count channel by channel. The late fields' powers
  add up right because the channels' functions are orthogonal over the sphere (a diffuse
  field's cross terms vanish), at order 2 as at order 1. Order-1 only: the wave solver (a
  dipole's two points; anything else with an `emit` fell through to unpacking a cap), and two
  places outside the engine, `levels.sound_power_db` (every channel past W at a third) and
  `ensemble.sources(alike=True)` (the top as W + Z). Not changed, for every order alike: the
  late field carries |D|, not D's sign (each channel's late field is its own, by design).
- **Built.** `tutti/rooms/directivity.py`: `order2`, `harmonics`, `toward`, `q_matrix` /
  `from_q`, `Order2` (an order-2 channel's pattern, its `emit` the channel's function of the
  room-frame direction). `tutti/rooms/scene.py`: a `Source` of 1, 4 or 9 channels; `_parts`
  gives channels 4-8 `Order2` patterns and seeds of their own (`1000 s + 500 + 8 si + k`: the
  four keep theirs; a scene whose seeds would meet, past ~60 players, is refused); `_key`'s
  `["order2", channel]`; `seated` turns nine channels (Q -> R Q R^T) and four exactly as
  before. `tutti/rooms/wave.py` `refuse_order2` (checked first thing in
  `shoebox.responses`, so such a scene stops before any work). `ensemble.takes` reads 4- or
  9-channel files; `sources(alike=True)` takes W + Z + R for nine; `levels.sound_power_db`
  counts V-U at a fifth. Editing `directivity.py` and `shoebox.py` moved every cached
  response's key (the code is in it): the next render of each scene pays its room once.
- **Checked** (tests/rooms/test_second_order.py, 8 tests, ~10 s; tests/rooms/ 77 passed): the
  functions' mean squares (1, 1 / 3, 1 / 5) and orthogonality, the projection rule, exact on a
  Gauss-Legendre sphere; Q and back; the turn's identity (toward R u the turned source sends
  what it sent toward u, 20 random rotations x 9 random channels; four channels as before and
  the nine's first four, to the bit); the direct sound in a free field at 8 directions is the
  nine channels' pattern (R up 1, sideways -1 / 2) within 0.005; four channels and the same
  padded to nine print the same to the bit, basic room and detailed (every switch on); the
  wave solver refuses. On the scoring stage itself (the first violin, the middle pair, both
  rooms): four channels by the new code equal the old code's responses to the bit, and the
  nine's first four rows too. **One caveat:** with threaded BLAS the traced field's smoothing
  (`field.trace`: two matrix products whose shapes grow with the channels) can move the first
  four by ~1e-17 of the largest value (the Serenade's detailed room: 1.6e-17; with
  `OPENBLAS_NUM_THREADS=1` none): far below float32, the responses cache's precision.
- **Measured** (`scripts/rooms/second_order_speed.py` -> reports/rooms/second_order/
  so1_times.json; the Serenade's 5 players, 6 microphones; each room four, nine, four channels
  in a row). **Not idle**: the French horn's batches (14 workers) took 55-80 % of the 16 cores
  throughout, so the times are relative. The basic room 42 / 40 s -> 90 s (x 2.2, the load
  steady at ~75 %): the estimate's x 2.25, at idle ~31.5 -> ~70 s. The detailed room 239 / 175
  s -> 292 s: its tail at the microphones (most of it) 122-126 s -> 266 s (x 2.15); the rays
  are traced once a place for all channels and don't grow (16 s at nine, 44-108 s at four as
  the load swung); the images 5-9 s. At idle that projects to ~2.5 + 12 + 112 x 2.15 ~ 255 s
  (the estimate ~285 s); an idle run is still to do when the machine is free.

### SO2. The clarinet and the oboe at second order (with the winds' WR2)

- `tutti/woodwind/directions.py` (the reference) and `crates/tutti-woodwind/src/radiate.rs`: the
  order-2 kernel per source, as `axial` is the order-1: (5 / 2) int_{-1}^{1} P2(mu)
  q'(t0 + tau mu) dmu, by parts into the flow and its integrals (no derivatives of the flow
  beyond the one W already takes), into R and U as above; V, T, S nought.
- Bit for bit Rust against Python (tests/woodwind/test_winds_rust.py); the low-frequency limit
  checked in `cargo test` (the l = 2 term goes as tau^2 q'''/3: derive it, test it).
- The check against reality: TU Berlin's modern clarinet and oboe (pp, ff, third octaves) against
  ours played over their ranges, the hold from TU Berlin's 0_Documentation_Musical_Instruments.pdf
  (in the zip beside the data; add a wind's `Kind` with its hold as `directivity_kinds` has the
  strings'). Per band: the loudest direction, the spread, the pattern's correlation.
- If ours misses (expected suspects: the bell beams its highs forward and ours is a monopole; the
  holes radiate from one side of the tube; the player's body shadows): sourced options with
  numbers before any model change (the user's rule), e.g. the bell's own radiation from a BEM as
  the trumpet's (`tutti/brass/bell.py`, `radiation.py`), or the bell and the holes as separate
  room sources (the earlier option 1). The oboe's sources come with WR7 (its tube is the deep
  reed's); until then its check is the clarinet's method on the Python deep-reed take.

### SO3. The strings at second order

- The leans per body mode (`modal::BodySpec::leans`, `body::Channels`; Python
  `tutti/strings/violin/directivity.py`, `directivity_kinds.py`; fits
  `scripts/strings/strings_directivity.py`, `config/strings/*/directivity.json`) extended to
  nine: "second order is nine channels and eight numbers a mode" (VIOLIN_DIRECTIVITY_PLAN.md),
  the order-2 share fitted per octave to TU Berlin's played D as beta was for order 1 (the
  violin: TU Berlin's violin for order 2; Weinreich / Bissinger stay its order-1 reference).
- The Rust rows, the re-freeze (`python -m tutti.strings.spec --freeze`, `OPENBLAS_NUM_THREADS=1`),
  the agreement tests (`tests/strings/test_strings_rust_spec.py` and the directivity tests),
  `tutti render --channels` writing nine, the session's `TakeCache` channels files.
- Toward the top every take stays today's sound to the bit (W unchanged).
- The check: each instrument's pattern per band against TU Berlin's, first order against second.

### SO4. The Serenade at nine channels

`scripts/rooms/serenade.py`: the mid pair, detailed room, at four and at nine channels, loudness
matched; times measured; the A / B for the user's ear (reports/rooms/serenade/second_order/).
Keep every earlier Serenade render (the user's rule).
