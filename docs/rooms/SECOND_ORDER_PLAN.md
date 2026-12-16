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

**SO2's outcome (2026-12-15): the kernel built and ported; the check against TU Berlin fails;
the options are the user's call.**

- **Built.** `tutti/woodwind/directions.py` `order2` (the reference; the derivation in its doc)
  and `crates/tutti-woodwind/src/radiate.rs` `order2`, operation for operation;
  `directions.channels` and `spec::play` / `winds_run` / `spec.simulate(directions=True)` give
  nine channels: W and X bit for bit as before, R = -c / 2, U = (sqrt(3) / 2) c, Y Z V T S
  nought. W stays the sound abeam (the brief), so a four-channel reader still gets today's.
  - **Not by running integrals.** The by-parts form (q at the window's ends, Q1 and Q2 from
    the take's start) loses the term to round-off: Q2 grows as the breath's mean flow x t^2 and
    the bracket is a difference over 2 tau. On the frozen clarinet's points with a breath-sized
    mean flow, the hole 0.9 mm from the middle (tau 2.7 us) came out 15 x the term itself on a
    3 s take and 10^4 x on 60 s; tau 42 us 4 x on 60 s. The same integral (exact for the flow
    linear between samples) is a fixed filter, because the window sits at the same sub-sample
    offset for every output: `order2_taps` (h_k = (5 / (2 T dt)) (I_{k-1} - I_k), I_m the
    kernel's integral on each sample interval). Against a direct local sum on 60 s: 5e-12.
  - **A window under two samples wide makes nothing** (`ORDER2_MIN_TAU_DT` 1): there the linear
    flow's kinks, not the flow, make the term. Measured on sinusoids against the exact
    -5 j2(omega tau) q': at tau = 0.26 dt the kernel's error is +25 to +56 dB over the true term
    (itself -32 dB under the source's own monopole at 16 kHz); at 2 dt 15-18 dB under the term
    from 2 kHz up, at 4 dt 24-30 dB. On the clarinet only the hole at 0.9 mm is left out (the
    next is 42 us = 4 dt).
  - **Checked** (tests/woodwind/test_winds_rust.py, 6 tests ~20 s; `cargo test -p
    tutti-woodwind`, 3 new): the nine channels Rust = Python to the bit, the four-channel
    reference their first four; the low-frequency limit tau^2 q''' / 3 and the exact
    -5 j2(omega tau) q' (to 3e-3 on wide windows; 6 % on the narrowest kept, 4 samples, its kinks
    27-30 dB under); a quadratic flow makes nothing; the taps equal the integral done directly
    over each window on the take's bell flow, every point. Over the check's 66 takes the
    kernel's c and the quadrature of the untruncated field's order 2 agree within 8 % (the
    residual: np.gradient's derivative and 32 rings at high k tau).
  - **Cost**: a 4.6 s take 1.0 s without directions, 1.9-2.0 s with nine (the taps: ~1 880 a
    sample, every hole flows a little even closed, so none is skipped). Paid only for a room's
    render. A block-restarted prefix would make it O(n) if it ever matters.
  - `tutti.strings.directivity_kinds.WindKind` / `WIND_KINDS` (clarinet, oboe) with TU Berlin's
    hold: "Bell aiming at Mic#06, normal of the top of the pipe aiming at Mic#29" (both,
    0_Documentation_Musical_Instruments.pdf; 79 deg apart, the top made square to the bell);
    `directivity_kinds.kind()` finds either, as the room asks for one.
- **The check** (`scripts/woodwind/clarinet_directivity.py` -> reports/woodwind/clarinet/
  directivity/so2.json, `--report` prints the tables; ~15 min): our 33 notes D3-Bb5 alone,
  held, at pp and ff, against TU Berlin's Clarinet_modern third octaves (order 4, their player
  D3-A#6). The means over the bands (loudest over the mean / quietest tenth under the mean, dB;
  r: the dB patterns' correlation over the sphere; the ceiling: the best any pattern symmetric
  about the bell can do, TU Berlin's own averaged over rings about the axis):

  | | TU Berlin | ours as built (o2) | first order (o1) | the model untruncated | + our bell's BEM pattern | that at nine channels (A) | bell and holes two sources (B) | ceiling r |
  |---|---|---|---|---|---|---|---|---|
  | pp 250 Hz-2 kHz | 8.0 / 12.2 | 1.0 / 1.2, r 0.11 | 1.6 / 1.0, r 0.16 | 1.4 / 2.3, r 0.24 | 1.6 / 2.4, r 0.23 | 1.3 / 1.8, r 0.26 | 1.8 / 1.1, r 0.29 | 0.48 |
  | pp 2.5-8 kHz | 12.0 / 18.7 | 1.0 / 0.5, r 0.16 | 0.6 / 0.3, r 0.26 | 2.7 / 1.3, r 0.29 | 8.8 / 9.0, r 0.58 | 8.4 / 9.4, r 0.50 | 7.0 / 11.6, r 0.55 | 0.67 |
  | ff 250 Hz-2 kHz | 8.3 / 14.4 | 0.9 / 1.1, r 0.06 | 1.5 / 0.8, r 0.01 | 1.3 / 1.6, r 0.19 | 1.5 / 1.8, r 0.21 | 1.8 / 1.5, r 0.23 | 1.7 / 1.0, r 0.20 | 0.35 |
  | ff 2.5-8 kHz | 11.9 / 17.5 | 1.3 / 0.7, r 0.20 | 0.8 / 0.6, r 0.22 | 3.2 / 1.5, r 0.16 | 9.0 / 9.2, r 0.42 | 8.5 / 10.1, r 0.36 | 7.0 / 11.5, r 0.43 | 0.48 |

  Per band in the JSON (`--report`). What it says:
  - **The model can't beam.** Every source is a monopole on the axis; above 2 kHz the bell
    carries 76-98 % of the power (the JSON's `bell_share`) and one monopole is the same toward
    every side at any order. The untruncated field stands 1-5 dB over its mean where TU
    Berlin's stands 8-14. Second order holds what the model has; the model has almost nothing.
  - **Truncating the displaced sources about the bore's middle makes lobes that aren't there.**
    The bell is 0.33 m from the middle (k x ~ 2 at 315 Hz): its delay toward each side becomes
    magnitude when cut at order 1 or 2. The least-squares order 2 of the model (`ls2`) stands
    7.4-7.6 dB over its mean at 2.5-8 kHz where the model itself stands 2.7-3.2, its lobes on
    the bell's axis: right-looking for the wrong reason. TU Berlin removed exactly this delay by
    acoustic centering below 1 kHz.
  - **W, the sound abeam, is not the mean over the sphere**: the take's order-0 projection is a
    median 0.7 dB (pp) / 2.1 dB (ff) under it (quartiles -1.3..-0.2 / -3.6..-1.0, single notes
    to -16 dB): abeam is where the sources add in step. Kept (the brief: W and X to the bit);
    with nine channels the abeam direction is W - c / 2, not W.
  - **Our own bell, solved by the trumpet's BEM** (`tutti/brass/bell.py` on the clarinet's
    catenoid from `Geometry.bore()`, cut at r 9 mm, a 4 mm wall: provisional; 51 frequencies,
    204 s once, cached), beams 3.6 / 6.2 / 7.9 / 11.3 / 13.5 dB over its mean at 2 / 3.2 / 4 /
    6.3 / 8 kHz on its axis, 3-6 dB under behind. With it the 2.5-8 kHz spread is TU Berlin's
    within ~3 dB and r 0.42-0.58 against a ceiling 0.48-0.67 (pp's r 0.58 of 0.67). At 10 kHz
    it overshoots (14.7 dB on the axis, TU Berlin's loudest 119-137 deg off it).
  - **Below 2 kHz nothing symmetric about the bell gets there**: TU Berlin's ceiling is
    0.20-0.69 (0.35-0.48 on average), and 53-93 % of its quietest tenth lies behind the player
    (room x < 0): the player's body. No option above changes these bands.
- **Options, the user's call (nothing changed in the model):**
  - **A. The bell's own pattern in the channels about the middle.** The bell's flow through its
    BEM pattern (a filter per direction, frozen as the trumpet's `radiation.fir`), then the
    channels as now. 2.5-8 kHz 8.4-8.5 / 9.4-10.1 dB, r 0.36-0.50. Cost: the BEM once (~3.5
    min), a projection of the pattern onto orders 0-2 per band (a few filters on the bell's
    flow). The middle's truncation lobes stay (they made r 0.47 / 0.34 for the plain model).
  - **B. The bell and the holes as two room sources**, each at order 2 about its own middle
    (the bell's mouth with its BEM pattern; the holes' middle), placed apart by the hold:
    7.0 / 11.5-11.6 dB, r 0.43-0.55; no lobes from the displacement (the delays are the room's
    geometry). Cost: two sources a wind in the room (x 2 its responses), `ensemble.takes` and
    the session's channels files carry two sources a part.
  - **C. The player's body below 2 kHz**: a shadow behind the player (a torso as a rigid
    cylinder or sphere, scattering in closed form: Morse & Ingard ch. 8), or TU Berlin's own
    measured low bands as a fixed filter per direction (their data, not physics: against the
    hard rules unless the user says otherwise). Neither sized yet; it would serve the strings
    too (their TU Berlin patterns have the player in them).
  - **D. Leave the clarinet first-order-like** (as built: near omni, ~1 dB) until the room's
    ear asks for more.
  - Recommendation: **B with the BEM bell** (the best match at 2.5-8 kHz with no artefact of
    the displacement; the room already places sources), C afterwards for both families. A
    `docs/fable/` handoff fits C (the body's shadow sourced and sized), not A or B.
- **The user's call (2026-12-15): option B** (the bell and the holes as two room sources, the
  bell with its BEM pattern). Built as SO2b, before WR5 puts the clarinet in a room; C (the
  player's body) is not chosen yet.
- **The oboe**: not run. Its Python deep-reed take gives each hole's and the bell's flow
  (`depth/shell_rust.simulate`: `hole_flows`, `bell_flow`), so the method carries over
  unchanged, but its notes over the range are ~40 x real time (66 takes ~50 min) and its tube
  radiates through the same monopole line: it would fail the same way. Run it with the option
  chosen (the oboe's bell by the same BEM), or with WR7.

### SO2b. The clarinet as two sources (option B, the user's call 2026-12-15)

- The bell: its flow through our bell's BEM pattern (`tutti/brass/bell.py` on the clarinet's
  catenoid, as `scripts/woodwind/clarinet_directivity.py`'s `bell_pattern`; the wall and the cut
  provisional), centred at the bell's mouth, projected onto orders 0-2 about it (a pattern
  symmetric about the bore: W, X, R, U), frozen as filters in the instrument's spec
  (`python -m tutti.woodwind.spec --freeze clarinet`), Python reference and Rust to the bit.
- The holes: their flows' far field centred at the holes' middle, nine channels about it by the
  SO2 kernel (the taps), W there defined so a listener abeam of the middle still hears today's
  sound as the sum of the two (or state what moves and why).
- The room: a wind part is two sources, placed apart along the bore by the hold
  (`directivity_kinds.WindKind`), turned together; `ensemble.takes`, the take's channels files
  and `tutti render --channels` carry both. The strings unchanged.
- The check: `clarinet_directivity.py` on the built sources (its `bellB2` is the estimate:
  2.5-8 kHz 7.0 / 11.5 dB, r 0.43-0.55 against TU Berlin's 12 / 18, ceiling 0.48-0.67), and the
  oboe by the same method on its Python deep-reed take with its own bell's BEM (~50 min).

**SO2b's outcome (done 2026-12-15): built as estimated; both winds checked; what is left is the
player's body (option C, not chosen).**

- **Built.** Python reference `tutti/woodwind/directions.py`: `bell_body` / `bell_grid` /
  `bell_bem` (the trumpet's `tutti.brass.bell` on the bore's last 0.30 m, cut where the flare
  passes r 9 mm, a 4 mm wall: the cut and the wall provisional, model knowledge; 96 frequencies
  every 250 Hz to 24 kHz x 48 Gauss-Legendre rings, 165 s once on 3 workers, cached in
  cache/brass/bell/), `bell_projection` (the pattern normalized as the estimate: the mean power
  the monopole's, the order-0 phase nought; projected on orders 0-2 about the mouth by the rings'
  quadrature), `bell_filters` (each order an FIR on the bell's monopole signal rho / (4 pi) q_b',
  its response d_l(f) e^{-j omega 1 m / c}, rolled off over 21-24 kHz as `radiation.fir`; 383
  taps, the cut leaves 1e-7 of the energy), `bell_channels`, `holes_source` (the holes alone,
  `index`, about their mean place), `order0`, `room_channels` (2, 9, n). The spec
  (`tutti.woodwind.spec`): `rooms` frozen in config/woodwind/clarinet/instrument.json, `places`,
  `simulate(directions=True)` gives (2, 9, n). Rust (`crates/tutti-woodwind`): `Radiation.index`,
  `order0`, `BellFilters`, `bell_channels`, `spec::Rooms`; `play` / `winds_run` return 18 n
  (the holes' nine, the bell's nine). The room: `ensemble.takes` reads 4, 9 or 18 channels;
  `ensemble.sources` makes a wind's 18 into `<part>:holes` and `<part>:bell`, the seat the bore's
  middle, each at its centre along the bore as the player holds it (`WindKind.places`, the
  frozen spec's), turned together. The strings unchanged.
- **W of each source is its order-0 projection** (the convention's rule; for a displaced source
  (q(t + T) - q(t - T)) / 2T, exact for the linear flow, a window under two samples a source at
  the centre), not the sound abeam. Today's W is the sum heard 1 m abeam, a near field (a hole
  0.25 m along is 90 us late there, half a period at ~5 kHz); a room source is a far-field
  pattern about its centre and the room puts the distances in, so the near field's comb would
  have been sent every way. **What moves:** the two sources heard where today's sound is (1 m
  abeam of the bore's middle, free field) are within 0.2-0.4 dB of it under 2 kHz and 9.0 / 9.1
  dB (clarinet pp / ff; oboe 7.8 / 7.5) under it at 2.5-8 kHz (single bands -17 to -2): the bell,
  89-92 % of the power there, now sends less sideways. TU Berlin agrees: their abeam stands 4.7 /
  3.2 dB (oboe 3.2 / 2.6) under their mean at 2.5-8 kHz, ours 5.7 / 5.6 (oboe 4.0 / 3.9), today's
  monopole line 0.3. The listening take (`radiated`) is today's, unchanged.
- **Order 2 can't hold the bell above ~8 kHz.** The share of the BEM pattern's power it keeps:
  0.985 at 4 kHz, 0.93 at 6, 0.73 at 8, 0.55 at 10, 0.33 at 12, 0.15 at 16, 0.09 at 20; the
  pattern within ~2-3 dB of the BEM's to 6 kHz, then on the axis 5-17 dB short and abeam 3-9 dB
  over (the BEM on the axis +13.5 to +18 dB at 8-16 kHz; order 2 stands at most 9.5 dB over its
  mean). Kept as the plain projection (the least-squares pattern); rescaling to the full power
  would make the sideways sound 8-17 dB too loud there. So the room hears the bell's sound
  above 8 kHz 1.4 dB (8 kHz) to 10 dB (20 kHz) under the monopole's power.
- **Checked** (tests/woodwind/test_winds_rust.py 8 tests ~16 s; tests/rooms/ 80 passed;
  `cargo test -p tutti-woodwind` 7): the two sources Rust = Python to the bit; the bell's taps
  answer d_l(f) e^{-j omega align} on the BEM's grid (< 2e-3), sum to (1, 0, 0) (the monopole at
  low frequencies); under 400 Hz the two patterns abeam in the far field are the line model's
  (< 3 %); order 0 is j0(omega T) q' (Rust); one bell tap is the monopole delayed; a wind's 18
  channels seat as two sources at the frozen places, turned together; a channels file of 18 is
  read. The test that asked W's sum to be today's sound under 400 Hz failed at 7.7 % and was
  wrong: a hole 0.25 m out has omega T = 1.8 at 400 Hz (its mean is j0 = 0.53 of its abeam).
- **Cost**: a 5.1 s take 1.65 s plain, 3.3-3.5 s with both sources (a loaded machine; x 2.1,
  SO2's one source x 1.9). Only for a room's render.
- **The check against TU Berlin** (means over the bands; loudest over the mean / quietest tenth
  under it, dB; r; clarinet: `scripts/woodwind/clarinet_directivity.py` -> reports/woodwind/
  clarinet/directivity/so2b.json; oboe: `scripts/woodwind/oboe_directivity.py` -> reports/
  woodwind/oboe/directivity/so2b.json, the adopted deep-reed oboe, all 54 notes whole):

  | | TU Berlin | today's line | B2 as built | estimate (bellB2) | ceiling r |
  |---|---|---|---|---|---|
  | clarinet pp 2.5-8 kHz | 12.0 / 18.7 | 2.7 / 1.3, r 0.29 | 7.0 / 11.7, r 0.54 | 7.0 / 11.6, r 0.55 | 0.67 |
  | clarinet ff 2.5-8 kHz | 11.9 / 17.5 | 3.2 / 1.5, r 0.16 | 7.2 / 11.6, r 0.42 | 7.0 / 11.5, r 0.43 | 0.48 |
  | oboe pp 2.5-8 kHz | 10.8 / 17.5 | 3.4 / 1.9, r 0.17 | 6.1 / 8.5, r 0.44 | - | 0.52 |
  | oboe ff 2.5-8 kHz | 9.5 / 16.1 | 3.4 / 2.0, r 0.21 | 6.1 / 8.2, r 0.38 | - | 0.48 |

  Under 2 kHz nothing moves (clarinet r 0.19-0.24, oboe 0.18-0.20; ceilings 0.35-0.59). The
  loudest direction is 23-24 deg off the bell (TU Berlin 9-39). The coherent sum (B2) and the
  powers added (B2pw) agree within 0.4 dB and 0.04 in r. The oboe's bell by this BEM against
  O-031's (`bor.py` by reciprocity): abeam -4.7 (O-031 -2) dB at 4-8 kHz, -10.9 (-11) at 8-16.
- **What is left is not the model's sources**: above 2.5 kHz 73-77 % of TU Berlin's quietest
  tenth is behind the player on both instruments (below 2 kHz 53-93 %), which nothing on the
  bore's axis makes; the correlation is within 0.06-0.14 of the symmetric ceiling. The option is
  C (the player's body, SO2's list), the user's call, for the winds and the strings together.
- **Not built here**: `tutti render --channels` for a wind (the session has no winds until WR4;
  its file is then 18 channels, the holes' nine then the bell's, `ensemble.takes` reads it), the
  winds' gains to Weinzierl (WR5: `levels.sound_power_db` takes 1, 4 or 9 channels; two
  coherent sources' power is not the sum of theirs), the oboe frozen (WR7: its two sources come
  from `directions.holes_source` / `bell_source` on its bore with `bassoon_reed`'s constants, as
  `oboe_directivity.rooms_of` builds them).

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

**SO3's outcome (done 2026-12-15): built, Rust to the bit, all four fitted; the second order
brings the swings of single partials toward TU Berlin's, not the band's shape, at a cost in D.
The trade is an open call for the ear (SO4).**

- **The model.** A mode's area toward u is A + b . (u - u0) + c . (Y2(u) - Y2(u0)), u0 the top's
  normal (+z), Y2 the convention's five functions (`tutti.rooms.directivity.order2`); c is five
  numbers a mode (`directivity.leans2`, stream `"<inst> leans order 2"`): a shared lean gamma
  Y2(n_top) times the mode's all-round part a, plus a random part drawn conditionally on today's
  a (the conditional normal: sigma2 = min(rho2 L, sd_a), kappa = sigma2^2 / sd_a^2, so the lean
  is round on average; tested). **X Y Z are today's to the bit and the sound toward the top is
  today's** (W + Z + R there with nine = today's W + Z); **W is the pattern's mean**, A - b . u0
  - c . Y2(u0), which moves from today's W by c . Y2(u0) (the convention's rule; a room source's
  W must be its mean). So "W unchanged" in the brief holds for the top's sound, not for the
  channel; the first-order route gives today's four exactly.
- **The fit** (`strings_directivity.py fit2 <inst>` -> reports/strings/<inst>/directivity/
  fit2.json; `save2` writes `order2` into config/strings/<inst>/directivity.json, rounded,
  sourced "design: fitted"): per octave (the violin 500 Hz-4 kHz, the others 250 Hz-4 kHz;
  gamma held below to the octave under, everything held above) gamma in -1..1 and the random
  share in 0..1.6 (rho2 = share x rho) on a grid, picked by the least sum of two squared misses:
  D (the top half's rms over the back half's) to the order-1 fit's own D (the violin: its
  Weinreich / Bissinger reference; the others TU Berlin's played D, clamped at 4), and the
  partials' swing (each of TU Berlin's centred single tones truncated to order 2, its loudest
  direction over its mean, the octave's median) to TU Berlin's. Four earlier forms were
  falsified on the way (gamma to E by a pattern inversion; damped Newton on D and the swing;
  alternating; D held no worse than order 1): **this model's D tops out near 1.5** (the order-1
  random lean, rho_inf 0.6, already spends it) and **any random order-2 part lowers D**, so D and
  the swing pull apart; a positive gamma at beta 1 gives (1 + cos)^2, a small lift only. Grid
  edges reached: the share's 1.6 (violin 1-2 kHz, viola 250 Hz, cello 1 kHz, bass 250 Hz-1 kHz)
  and gamma -1 (violin 1 kHz, bass 250 Hz).

  | per octave | D: order 1 -> 2 (TU Berlin) | swing dB: TU Berlin / o1 / o2 | gamma | share |
  |---|---|---|---|---|
  | violin 0.5-4 kHz | 1.10-1.37 -> 1.09-1.26 (goal: o1's) | 4.5-6.9 / 2.5-5.0 / 4.0-6.1 | +0.3, -1.0, -0.8, -0.7 | 0.8, 1.6, 1.6, 1.0 |
  | viola 0.25-4 kHz | 1.04-1.44 -> 1.06-1.35 (1.03-1.88) | 4.3-7.4 / 1.2-5.1 / 3.3-6.3 | .3, .1, -.2, .2, .5 | 1.6, 1, 1, 0, 0 |
  | cello 0.25-4 kHz | 1.15-1.53 -> 1.12-1.43 (1.11-2.14) | 6.2-7.2 / 3.2-4.8 / 5.2-5.8 | .7, 1, .2, .4, -.6 | .2, .6, 1.6, 0, 1.3 |
  | bass 0.25-4 kHz | 1.05-1.59 -> 1.00-1.53 (0.98-4) | 6.8-7.5 / 3.0-5.0 / 4.5-6.0 | -1, .1, -.8, -.1, .1 | 1.6, 1.6, 1.6, 0, 0 |

- **The check** (`strings_directivity.py check` -> reports/strings/directivity/so3.json; per
  band 220 Hz-8.1 kHz, each instrument's frozen modes, its played D's notes, the mean of the
  group's bands; loudest over the mean / quietest tenth under it, dB; r of the patterns in dB;
  the ceiling: TU Berlin's own pattern ring-averaged about the instrument's z, correlated with
  itself):

  | | TU Berlin | first order | second order | ceiling r |
  |---|---|---|---|---|
  | violin ff 250 Hz-2 kHz | 7.3 / 12.7 | 2.5 / 4.0, r 0.09 | 3.7 / 5.2, r 0.13 | 0.36 |
  | violin ff 2.5-8 kHz | 9.3 / 15.4 | 3.5 / 6.0, r 0.24 | 4.2 / 6.1, r 0.16 | 0.49 |
  | viola ff 250 Hz-2 kHz | 8.1 / 14.1 | 2.8 / 4.7, r 0.08 | 4.5 / 6.3, r 0.13 | 0.42 |
  | viola ff 2.5-8 kHz | 9.7 / 16.7 | 4.9 / 9.9, r 0.21 | 5.5 / 10.9, r 0.15 | 0.54 |
  | cello ff 250 Hz-2 kHz | 8.5 / 15.5 | 3.1 / 5.0, r 0.17 | 4.9 / 6.3, r 0.08 | 0.33 |
  | cello ff 2.5-8 kHz | 10.1 / 16.3 | 4.2 / 6.8, r 0.29 | 4.7 / 6.0, r 0.19 | 0.51 |
  | bass ff 250 Hz-2 kHz | 9.8 / 15.3 | 3.4 / 5.3, r 0.21 | 4.5 / 6.3, r 0.13 | 0.45 |
  | bass ff 2.5-8 kHz | 10.2 / 16.9 | 4.2 / 6.4, r 0.36 | 4.3 / 6.4, r 0.36 | 0.56 |

  pp alike (in so3.json). The loudest direction rises 0.1-1.8 dB and the quietest tenth deepens
  up to 1.6 dB (the cello's 2.5-8 kHz 0.8 shallower), a third of the way to TU Berlin's at
  most; r (ff and pp) rises 0.02-0.11 under 2 kHz on the violin and the viola, falls 0.04-0.12
  on the cello and the bass there and 0.02-0.10 on all four at 2.5-8 kHz (the bass's ff
  unmoved). The order-2 part is random per mode, so a band's pattern moves where
  its few loud modes happen to lean; TU Berlin's shape, held by the ceiling at 0.33-0.56, is
  much the player's body and the way he holds the instrument (option C, as for the winds).
- **The trade, for the ear:** second order gives each note a richer pattern (its partials'
  swings 1-2 dB nearer the players') and the band's balance top to back flatter (D falls up
  to 9 %; the viola's two lowest octaves rise 2-3 %). Whether the room hears that as better is SO4's A / B.
- **Built.** Python: `directivity.Law` (`order2` read from the config, `gamma_at`, `rho2`,
  `second_order`), `leans2`, `y2`, and `channel_areas` / `areas_toward` / `radiativity` /
  `channels` / `toward` / `walk` / `take_channels` take c (`first_order(lw)` drops it);
  `tutti.strings.spec` freezes `body.leans2` (and its source) and threads `order` 1 | 2 through
  `simulate` / `model` / `play` / `play_model`. Rust: `BodySpec.leans2` (`[f64; 5]` a mode,
  empty by default, checked one per mode), `modal::order2`, `channel_areas` 4 or 9 rows;
  `Take.first_order` drops leans2 (`directions` false drops both); the session's
  `Opts.first_order`, `tutti render --order 1|2` and `tutti play --order 1|2`; `TakeCache`
  keeps a piece's channels as `<key>.wxyz` (four) or `<key>.ch9` (nine) beside its sound (the
  same key: the sound doesn't move), `Take.channel_rows`. The specs re-frozen
  (`OPENBLAS_NUM_THREADS=1 python -m tutti.strings.spec --freeze`): insertions only.
- **Checked:** tests/strings/test_violin_directivity.py 22 (new: the top and the first order
  kept with order 2; the order-2 lean round on average; Rust's first order is today's four and
  the Python reference's); tests/strings/test_strings_rust_spec.py 91 (`OPENBLAS_NUM_THREADS=1`);
  `cargo test -p tutti-strings` 20 (new: the order-2 functions are SN3D; nine rows keep X Y Z
  and the top), `-p tutti-session` 34 (a room asks for nine a composed piece lacks; the four's
  route is the nine's X Y Z).
- **Cost** (a 2 s bowed note, best of three, a lightly loaded machine; no channels / four /
  nine): violin 0.94 / 1.09 / 1.26 s, viola 1.63 / 1.77 / 1.95, cello 2.35 / 2.75 / 3.23, bass
  2.33 / 2.96 / 3.68: nine 10-24 % over four (the estimate 15-35 %). Only a room's render pays.
- **Nothing audible moved yet:** the composer app plays no channels; `ensemble.takes` keeps its
  `<part>_wxyz.wav` files while the score is unchanged (staleness is the score's mtime), so the
  Serenade's recordings stand until SO4 renders them at nine beside four.

### SO4. The Serenade at nine channels

`scripts/rooms/serenade.py`: the mid pair, detailed room, at four and at nine channels, loudness
matched; times measured; the A / B for the user's ear (reports/rooms/serenade/second_order/).
Keep every earlier Serenade render (the user's rule).
The handoff with its prompt: [SO4_HANDOFF.md](SO4_HANDOFF.md) (2026-12-15).

**SO4's outcome (2026-12-15): nine channels adopted by ear** (the user on the A / B: "nine sounds
better, let's adopt it"). Every room render goes nine: `ensemble.takes` at 2, `serenade.py`'s
default 2, the Serenade's recordings made again at nine (the first-order ones and their takes kept
in reports/rooms/serenade/first_order/; its takes are the heard viola and cello, which today's
code no longer plays). SO3's leans are in use.
reports/rooms/serenade/second_order/README.md has the numbers.

- **Built.** `ensemble.takes(order=1|2)` (default 2) passes `--order` to `tutti render`; a kept
  channels file of the other order is stale (four channels = first order), tested
  (tests/rooms/test_ensemble.py). `serenade.py --order 1|2` (default 1, the heard recordings, until
  the verdict) and `--ab` (both orders, `takes_o1/` and `takes_o2/`, `serenade_mid_detailed_o1.wav` /
  `_o2.wav` at -20 LUFS); `scripts/rooms/serenade_so4.py`, the screen. The release `tutti` had to
  be rebuilt (it predated SO3's `--order`).
- **One performance heard two ways**: each part's listening take is the same to the sample at both
  orders. **o1 is not the heard `serenade_mid_detailed.wav`**: the violins' and the bass's takes
  are, the viola's and the cello's are other performances, by f9b7cc0 (the bowing work; bisected
  on the viola: 443e8a2 plays the heard take, f9b7cc0 o1's; not the fff step alone).
- **The screen**: at the pair, nine take 2.9-3.2 dB off the 250 Hz octave (the viola -3.7 dB
  there, the cello -1.8 / -2.8 at 250 / 500 Hz), 0.5-0.9 dB off 4-8 kHz, the rest within 0.8;
  the pair's correlation 0.25 -> 0.24 (width unmoved); the direct sound against the room moves
  1-2 dB per part and microphone either way, the violins' top 1.7-2.1 dB more room.
- **Times** (the horn's batch running, 2 cores free): the takes 283 -> 433 s, the room 211 -> 407 s
  (x 1.9; the tail at the mics 1 min 55 s -> 4 min 14 s).
- **The ear: nine.** What the user heard as better is the A / B's whole difference: the viola's
  and the cello's low octaves further back, the violins' top more through the room.
