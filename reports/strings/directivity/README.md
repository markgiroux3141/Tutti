# The viola, the cello and the double bass heard from every side (DM6, 2026-12-14)

The violin's method (reports/strings/violin/directivity/README.md) on each instrument's own body.
Each mode gets a lean whose size follows `rho(f)`, and the bodies share a beta(f). Toward the
reference direction u0 (+z, out of the top) the sound is today's, exactly. Nothing here is a
default. **Heard 2026-12-14 (the user): "pretty good, I think even subtle difference will be
useful to give the instruments a unique sound when put in a room". Their call: the directions stay
off until the room engine arrives, and second order is judged then, on a section in a room.**

Code:

- `tutti/strings/directivity_kinds.py`: each instrument's modes, body builder, mute, output stage,
  hold and body length.
- `tutti/strings/violin/directivity.py`: generalized; `law(instrument)`, `build=` for the bodies
  with the bridge's own states.
- `scripts/strings/strings_directivity.py`: `holds` / `fit` / `save` / `screen`.
- `scripts/strings/strings_directivity_listen.py`: one take per instrument, ten files.
- Configs: `config/strings/{viola,cello,bass}/directivity.json`.
- Tests: `tests/strings/test_violin_directivity.py` (13 pass). Toward u0, each instrument's
  channels are its own body step, and they replay a take.

## The bodies

| | body builder | draws (stream) | default unit | body length | f_t |
|---|---|---|---|---|---|
| violin | `direct_state_space` | `violin leans` | 53 | 0.355 m, provisional: model knowledge | 800 Hz (fitted, DM1) |
| viola | `direct_state_space` (Maestre's modes) | `viola leans` | 1 | 0.410 m, provisional: a 16 inch viola (TU Berlin's 41.5 cm) | 693 Hz |
| cello | `state_space` (the bridge's own states; areas only in `cp`) | `cello leans` | 10 | 0.750 m, provisional: model knowledge | 379 Hz |
| bass | `state_space` | `bass leans` | 20 | 1.11 m, B04 / Pantelic's 1.10 m | 256 Hz |

f_t = 800 Hz x 0.355 / L (Weinreich 1997 sec. I B: a source turns directional where it is no
longer small against the wavelength). rho_inf 0.6 and the onset 3 are the violin's. The viola's
high-pass below A0 (`viola.CANCEL_HZ`) goes on all four channels, as on its radiated sound.

## The holds (`holds`, holds.json)

TU Berlin documents each hold by microphone numbers. We checked each against the side its own
pattern leans to (the power pattern's first moment, 1-4 kHz median):

- **violin / viola**: the same words. The pattern leans 32 deg / 22 deg from the stated normal.
  Kept.
- **cello**: the normal is aimed at Mic 4, "slightly turned to Mic 29", and the scroll between
  Mic 19 and Mic 17. Those aims are 159 deg apart, not square. The pattern leans 27 deg from the
  normal, so the normal is kept (turned a quarter of the way to Mic 29, provisional) and the scroll
  made square to it.
- **bass**: the normal is aimed at Mic 18 and the scroll at Mic 12, 138 deg apart. Its own pattern
  leans 76-148 deg from that normal (forward and down), so the stated hold is not used. Instead,
  provisional (model knowledge): the bassist stands behind, the top to the front, the scroll up.

## The fit (`fit`, `<instrument>/directivity/fit.json`)

Beta per octave, 250 Hz to 4 kHz. Single third octaves hold too few modes to converge, so each
octave pools three third octaves' power. The fit is a damped fixed point over 17 draws (the
default unit and units 1-16). It matches D (the top half-sphere's rms over the back's) to TU
Berlin's played instrument (Shabtai et al. 2017), taken as the geometric mean of its ff and pp. D
is clamped inside a cardioid's sqrt 7. Beta is held from the 177 Hz edge and all-round below.
**TU Berlin's D includes its player**: its violin is 1.6-2.0 at 2-4 kHz, against Bissinger's 17
violins' 1.47-1.61 without one. So these leans carry the player's shadow.

| octave | viola D (TUB / ours) | beta | cello D | beta | bass D | beta |
|---|---|---|---|---|---|---|
| 250 Hz | 1.03 / 1.04 | 0.01 | 1.55 / 1.49 | 0.93 | **4.33 / 1.14** | 1.0 |
| 500 Hz | 1.17 / 1.16 | 0.15 | 1.56 / 1.49 | 1.0 | 0.98 / 1.05 | -0.36 |
| 1 kHz | 1.19 / 1.20 | 0.16 | 1.11 / 1.15 | -0.32 | 1.66 / 1.47 | 0.86 |
| 2 kHz | 1.88 / **1.44** | 0.90 | 2.14 / **1.53** | 1.0 | 2.85 / **1.59** | 1.0 |
| 4 kHz | 1.88 / **1.36** | 0.97 | 1.56 / 1.53 | 0.65 | 2.14 / **1.52** | 1.0 |
| rms error | 1.62 dB | | 1.34 dB | | 5.85 dB | |

Where beta sits at its bound (1.0), first order with these modes' sizes can't reach the measured
D. The cello's 250-500 Hz D is mostly the player's body behind it. The bass's 250 Hz D of 4.33 is
out of reach: the low modes' mass lines stay all-round. The negative betas (cello 1 kHz, bass
500 Hz) are TU Berlin's own back-louder bands.

## The screen (`screen`, `<instrument>/directivity/screen.json`)

Against TU Berlin per third octave, as the violin was screened (the yardstick):

- **The pattern's correlation with TU Berlin's** (dB over 400 directions, the median over the
  units), at 1.3-5 kHz: violin +0.09..+0.36, viola +0.15..+0.34, cello +0.12..+0.49, bass
  +0.24..+0.49. So the instruments are no worse than the violin.
- **The partials' spread** (along the strings over out of the top, p10-p90 over its single ff
  notes, against ours), at 1-4 kHz: violin 26-28 / 16-17 dB, viola 25-31 / 14-16, cello 27-29 /
  12-14, bass 20-24 / 15-17. First order swings about half as far as a real instrument, as on the
  violin. The cello's low bands are far narrower than TU Berlin's (4.7-7.2 against 19-22 dB).

## Listening (`<instrument>/directivity/listen/`, await the ear)

Each instrument has one invented phrase. Each is a slow scale with vibrato, then two held notes:

- viola D4-A5, held G4 and D5;
- cello D3-A4, held G3 and D4;
- bass D2-A3, held A2 and D3.

All use seed 7 and velocity 0.6. The take is cached at
`cache/strings/<instrument>/directivity/phrase_seed7_signals.npz`, so the set re-renders in
0.5-2.5 min.

The files, as the violin's DM2 set, are each at -20 LUFS:

- `01_top_today`;
- `02_audience_front`;
- `03` / `04_audience_left45` / `right45`;
- `05_neck`;
- `06_player_right`;
- `07_back`;
- `08_walk_around`;
- `09_pair_directional` / `10_pair_allround` (a spaced pair 2 m away, 1.2 m apart).

The reference direction reproduces each take to 4.5-6.0e-8 of its peak.

The whole levels before matching, re the top (loudness matching hides them):

| | front | left 45 | right 45 | neck | player's right | back |
|---|---|---|---|---|---|---|
| violin (DM2) | +0.5 | -0.6 | -0.0 | -0.9 | -1.4 | -2.1 |
| viola | -1.9 | -1.7 | -2.3 | -1.7 | -2.9 | -5.1 |
| cello | +0.0 | -1.0 | -0.7 | -2.7 | -2.9 | -6.5 |
| bass | 0.0 | +0.0 | -0.1 | +0.1 | -0.3 | -0.1 |

Per octave behind (250 Hz-8 kHz, dB re the top):

- viola: -5.3, -3.8, -6.0, -7.8, -1.3, -4.7;
- cello: -8.4, -8.7, -3.6, -6.7, -3.8, -6.8;
- bass: -1.5, +3.6, -8.2, -4.6, -4.2, -2.2.

The bass's whole level hardly moves, because its low fundamentals carry the loudness and stay
all-round. Its pair's L/R correlation is 0.998, the cello's 0.997, the viola's 0.963. The viola is
held like the violin (its front is not its top), so its front is 1.9 dB under the top. The cello
and the bass face the front, so their fronts are the top.

The question for the ear is DM2's: does each sound like the same instrument heard from another
side, or like an effect?

## The Rust port (all four instruments)

Rust is the source of truth from here; `directivity.channels` is the Python reference.

How it works:

- The body's spec holds each mode's lean (`modal::BodySpec::leans`, m^2, the instrument's frame).
  `state_space` builds the four channels' output rows, the same construction and mute on each
  channel's areas (W = A - b_z, then b_x, b_y, b_z).
- `discretize` puts the rows in the step's eigenbasis (`body::Channels`).
- After each push the engine writes W X Y Z from the body's state (`Outputs::channels`,
  channel after channel). The take puts the instrument's output stage on each.
- The take's `directions` switch turns it on. Off, the leans are dropped before the step is built,
  so every existing take, its model and its step cache are as before.
- `tutti.strings.spec` adds the default unit's leans to the body (the frozen specs re-frozen: the
  leans and their source only). `simulate` / `play` / `model` take `directions=`; with it, `play`
  uses Rust's body step, since numpy's carries no channels. `engine_rust.outputs` gives
  `channels` (4, n).

Checks:

- Tests in `tests/strings/test_violin_directivity.py` (`-k rust`, and the frozen spec's):
  each instrument against the reference; a battuto take; the frozen route against the live one.
- `modal::tests::toward_u0_the_channels_are_the_bodys_own_sound`.

Measured on a 1 s bowed note:

| | W, X, Y, Z vs Python (of each peak) | W + Z vs the sound | the sound vs the numpy-step take | cost |
|---|---|---|---|---|
| violin | 3e-14 to 7e-14 | 3e-15 | 9e-12 | +22 % |
| viola | 2e-13 to 3e-13 | 2e-13 | 2e-12 | +11 % |
| cello | 2e-11 to 2e-10 | 6e-15 | 2e-11 | +9 % |
| bass | 6e-11 to 9e-10 | 2e-14 | 8e-11 | +21 % |

Rust steps the channels from the body's state, not from the horizontal force alone, so takes that
drive the body's vertical answer (battuto, snap) have channels too. Python's `take_channels`
refuses those; toward u0 they are the take's sound. What doesn't use it yet:

- the instruments' own `simulate`;
- the DM3 take writer, which saves the bridge force and replays it in Python;
- the composer app's takes (`take::play` sets no `directions`);
- the room.

## Gaps

- The swings are about half a real instrument's at first order. Second order is built (2026-12-15,
  docs/rooms/SECOND_ORDER_PLAN.md "SO3's outcome"; fits in `<inst>/directivity/fit2.json`, the
  check in so3.json): the partials' swings 1-2 dB nearer TU Berlin's, D down up to 9 %, the band
  shapes no nearer; the room's A / B is SO4.
- The lengths are provisional (model knowledge) except the bass's. The cello's turn toward Mic 29
  and the bass's hold are provisional.
- D falls short where beta is at its bound: the viola at 2-4 kHz, the cello at 2 kHz, the bass at
  250 Hz and 2-4 kHz.
- TU Berlin's D includes its player. No player-free D exists on disk for these three. Meyer 1972
  (JASA 51, 1994) is not fetched.
- The vertical-drive takes (battuto, snap) are refused, as on the violin.
