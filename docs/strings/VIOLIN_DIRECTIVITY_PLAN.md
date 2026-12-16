# The violin heard from every side: a direction per mode

**Status (2026-12-14): DM0-DM4 built, DM6's other strings, the Rust port; the user: "directional
pair sounds good" (DM2); DM4's section and the three instruments' sets heard 2026-12-14: "pretty
good, I think even subtle difference will be useful to give the instruments a unique sound when put
in a room". The user's call: nothing becomes a default until the room engine arrives; second order
waits for the room too (judged on a section in a room) (docs/strings/DIRECTIVITY_HANDOFF.md).
Since 2026-12-14 the room is here: a take carries its channels when a room's render asks for
them, and not while composing (the user's call; docs/rooms/ROOM_PLAN.md). Second order is
built for all four (2026-12-15, branch `winds-rust`: five order-2 numbers a mode, nine channels,
`--order 1` today's four; docs/rooms/SECOND_ORDER_PLAN.md "SO3's outcome"); the A / B in a room is
SO4.** On main
since 2026-12-14 (branch `directivity`, its worktree removed). The record:
reports/strings/violin/directivity/README.md.
- DM0: Weinreich's Fig. 4 digitized from the scan (`scripts/strings/digitize_weinreich_1997.py`),
  Bissinger's Fig. 7 read by eye; CNSM's microphones were "a DPA 4010 pair above the player"
  (u0 = +z kept); TU Berlin's violin hold and spherical-harmonic convention settled (the harp's
  two releases agree with Rafaely's, Condon-Shortley phase included). Not fetched: Meyer 1972,
  Bissinger & Keiffer 2003, the f-hole paper (not needed for DM1's checks).
- DM1: `tutti/strings/violin/directivity.py`, `config/strings/violin/directivity.json` (rho_inf
  0.6, f_t 800 Hz, onset n = 3, beta per band to Bissinger's D), `scripts/strings/violin_directivity.py`,
  7 tests. **Two changes to the design below**, found by the screen: a lean scales with sqrt(m)
  as the area does, and the random lean's u0 part is drawn given the area (drawn freely, the back
  came out louder than the top). Weinreich's spreads within ~4 dB per band, Bissinger's D within
  0.1 from 625 Hz to 3.1 kHz, short at 3.4-3.6 kHz; fewer swings than a real violin (the fitted
  modes are sparser); first order only.
- DM2: reports/strings/violin/directivity/listen/ (7 directions, a walk round the player, a spaced
  pair against the all-round violin). Heard 2026-12-14: the directional pair "sounds good".
- DM3: the take writer (`violin_meditation.py`, so the repertoire and ensemble scripts) saves each
  render's `bridge_n` with its mute and splice weight. `directivity.load_take` / `take_channels`
  replay them, checked toward u0 against `radiated`. `scripts/strings/violin_directivity_take.py`
  (`toward`, `walk`, `pair`) hears any take from any side. Vertical-drive takes are refused.
- DM4: `scripts/strings/violin_directivity_section.py`: the Air's violin I bars 1-6, four players,
  units 53 / 1 / 2 / 3, seated in two desks, each facing its own way (8 deg sd), at a spaced pair,
  directional against all-round. Directional is 0-1.7 dB under all-round to 4 kHz and 5 dB under
  at 8 kHz; the pair's coherence hardly changes. Heard 2026-12-14 with DM6's sets: "pretty good".
- DM6, the other strings: `tutti/strings/directivity_kinds.py` (each body, hold and length),
  `scripts/strings/strings_directivity.py`, `config/strings/{viola,cello,bass}/directivity.json`.
  Beta is fitted per octave to TU Berlin's played D; f_t is scaled by the body's length. The
  record and the listening sets are in reports/strings/directivity/README.md.
- The Rust port (the open call "where the channels are made", answered by the user's order):
  four output rows in the body's step (crates/tutti-strings `modal::BodySpec::leans`,
  `body::Channels`), the channels in the engine's outputs beside the sound, behind the take's
  `directions` switch (off: every take as before). The frozen specs hold the default unit's
  leans. Rust agrees with `directivity.channels` to 3e-14 to 9e-10 of each channel's peak and
  steps vertical-drive takes too; a take with the channels costs 9-22 % more.

This plan came from the user's test: four violins
rendered with their own random variation, then placed in a room simulator, sounded like four
recordings played through loudspeakers. In effect they were. Our violin sends the same sound in
every direction, so the room had no front, side or back to work with. The user's ask: an easy way
to make the violin sound different from the front, the sides and behind, as a real one does.

The plan gives each body mode a direction. It is VIOLIN_PLAN.md's "The listener" step L3 at its
lowest order, with L2's measured directivity as a check instead of a filter. Steps DM0-DM6. **The
user judges it by ear** (DM2); machine checks against measured violins come first (DM1).

## Where we start

- **One sound for every direction.** The sound is the pressure 1 m away, each body mode a point
  source with one signed area, summed: p = rho A_i x_i'' / (4 pi r) (`tutti/strings/violin/body.py`).
  Nothing in it knows where the listener is. "1 m" is only a distance.
- **What the areas are.** The signature modes carry their own areas. The others are drawn per
  `unit` and scaled by a law (`body.Radiation`) fitted to the CNSM recordings of the Stoppani;
  unit 53 is the draw nearest those recordings (`config/strings/violin/radiation/stoppani.json`).
  So today's areas are, in effect, what reaches a recording microphone.
- **The bridge force is already there.** Both engines return it beside the sound (`bridge_n` in
  Python, `bridge` in Rust). The body is linear and the air doesn't push back on it in the model,
  so the sound in any direction can be computed from the bridge force after the take.
  STRING_SECTION_PLAN.md's section design (item 5) asked for exactly this.
- **Takes don't keep it.** A take's `_signals.npz` holds `radiated` and `bow_v` only.
- **The other strings share the code.** Viola, cello and bass use the same body and the same
  `Radiation` law.
- **The room.** The room engine still lives in VST Experiments (ORCHESTRA_REPO_PLAN.md OS3). Its
  `varimu/rooms/directivity.py` knows one kind of directional source: a cap on a rigid sphere,
  symmetric about its aim and normalized to 1 on its axis.

## What real violins tell us

**How the sound changes with direction and frequency (4 violins).** Weinreich, "Directional tone
color", JASA 101 (4), 1997, 2338-2346 (web:
https://knutsacoustics.com/files/weinreich,-g.-directional-tone-color-jasa-1997.pdf; a copy in
`cache/sources/bowed_strings/shared/`). He measured the radiation toward two directions, out of the
top plate and out along the neck, up to 5 kHz in steps of 6.2 Hz.

| what | figure | where in the paper |
| --- | --- | --- |
| all-round below | about 800 Hz (a violin "radius" of 7 cm equal to the wavelength over 2 pi) | sec. I B |
| measured all-round up to | about 800 Hz, "about A5", on all four violins | sec. II E-F, Figs. 3-4 |
| above that, the ratio between the two directions | jumps "by amounts that sometimes exceed 40 dB peak-to-peak" | sec. II F |
| how fast it changes with frequency | about a semitone where it begins, finer higher up; the body's modes are about 44 Hz apart | sec. I A, II F |
| higher still | "successively more washed out" from 2 to 5 kHz, as the modes overlap | sec. II H, Fig. 5 |
| which notes | every partial of notes from the open E up; the lowest G-string notes from about the 4th partial | sec. III A |
| vibrato | its swing can exceed three quarters of a semitone, so it sweeps the pattern | sec. III B |
| several violins | the peaks' places don't match between violins; the average of 4 is much flatter; a sixth-octave smoothing removes the effect | sec. III C, Fig. 6 |
| below about 250 Hz | no longer all-round (the violin's dipole part) | sec. II G |

He also says what our test did: "when music is played through a loudspeaker the quality of
directional tone color is instantly and totally obliterated" (sec. III E).

**How much more goes out of the top than the back (17 violins).** Bissinger, "Structural acoustics
of good and bad violins", JASA 124 (3), 2008, 1764-1773 (web:
http://strad3d.org/files/bissinger/JASA%202008%20Struct%20Acoust%20good%20bad%20violins.pdf; a copy
in the same folder). He measured 266 points on a 1.2 m sphere in an anechoic chamber and took the
ratio D of the rms sound over the top's half of the sphere to that over the back's half (sec. II,
III.A.4, Fig. 7). The back's half was scanned to 4 kHz only.

| band | D, the 17 violins' average |
| --- | --- |
| A0 and 400 Hz | about 1.0 |
| 625-875 Hz | a "surprisingly fast rise" |
| 1-2.5 kHz | a plateau, about 1.3-1.45 |
| above 2.7 kHz | a slow rise, about 1.5-1.6 by 3-3.9 kHz |

The plateau and the rise are his words; the values are read by eye from Fig. 7 and get digitized
in DM0. Single violins run from about 0.85 to about 2.2 (also by eye), with no link to quality
(his words). Below 1 kHz
about half the sound comes from the f-holes, and that half is more directional (his text gives
1.3 at 625 Hz and 1.8 at 875 Hz for the f-holes alone), which is his reading of the fast rise.

**On disk, not yet used for the violin.**
- TU Berlin's database: Shabtai, Behler, Vorländer & Weinzierl, JASA 141 (4), 2017, 1246-1256,
  41 instruments on a 32-microphone sphere. Its third-octave violin files (`Violin_modern_et_ff`,
  `_pp`) are in `cache/sources/bowed_strings/viola/data_tub_directivities/2_Directivities.zip`
  (CC BY-SA, per VIOLA_PLAN.md). A violinist plays it, so their body's shadow is in the data.
- Pätynen & Lokki 2010, in `cache/sources/bowed_strings/shared/`.

**Not fetched** (DM0): Meyer, JASA 51 (1972) 1994 (the bowed strings' main directions per band);
Bissinger & Keiffer, ARLO 4 (2003) 7 (directivity per mode below 4 kHz); Bissinger, Williams &
Valdivia, JASA 121 (2007) 3899 (the f-holes); Weinreich, JASA 77 (1985) 710 (the dipole part).

## The design

### A mode's direction

Each mode keeps its area A_i and gets a **lean** b_i, a vector in the violin's own frame (m^2):

    p(u, t) = rho / (4 pi r) * sum_i [A_i + b_i . (u - u0)] x_i''(t)

u is the unit vector from the violin to the listener. u0 is the **reference direction**.

- **Toward u0 every mode has today's area**, so the reference direction is today's sound exactly.
  Nothing heard and approved changes there.
- **One take gives every direction.** Split the sum into four channels:
  W = sum (A_i - b_i . u0) x_i'' and X, Y, Z = sum b_i x_i'' along the violin's three axes. Then
  p(u) = W + X u_x + Y u_y + Z u_z. This is the form of a first-order ambisonic recording, but of
  what leaves the instrument. Turning the player rotates X, Y, Z.
- **No extra simulation.** The four channels are four weighted sums of the same mode motions.

### How the leans are drawn

    b_i = beta(f_i) a_i n_top + sigma(f_i) e_i

- a_i = A_i - b_i . u0 is the mode's all-round part (two lines of algebra give it).
- n_top points out of the top plate. beta is the **shared lean toward the top**, the same sign for
  every mode, so the top's side is louder on average.
- e_i are three standard normal draws per mode: the mode's **own direction**. They come from their
  own named stream per `unit` (`tutti.core.common.rng`), so the modes and areas drawn today don't
  move.
- sigma(f) = rho(f) x the rms area of the modes near f (the scale the mode's area was drawn from).

| number | starting value | source |
| --- | --- | --- |
| rho(f), a mode's own lean over its area | rho_inf (f / f_t) / sqrt(1 + (f / f_t)^2) | the form is physics: a source small against the wavelength radiates its lean weaker than its all-round part, in proportion to its size over the wavelength |
| f_t | 800 Hz | Weinreich sec. I B, and measured (Figs. 3-4) |
| rho_inf | fitted in DM1 to Weinreich's swings | design: fitted (to his Fig. 4, four violins) |
| beta(f) | 0 to 400 Hz, rising through 625-875 Hz, 0.34 over 1-2.5 kHz, 0.47 by 3-4 kHz, held above | design: from Bissinger's D (for a pattern 1 + beta cos, D^2 = (1 + beta + beta^2 / 3) / (1 - beta + beta^2 / 3)), refitted in DM1 with the random part in |
| the draws' shape | normal, real | provisional: no source; the checks below judge the result |

The signature modes all sit below 700 Hz, so the same law leaves them nearly all-round, as
measured. Each `unit` (each violin of a section) gets its own leans, as Weinreich found.

### The frame and the reference direction

x across the top toward the E string's side, y along the strings toward the scroll, z out of the
top. **u0 = +z, provisional**: Weinreich's first direction, and roughly where a close microphone
looks from. DM0 looks up where CNSM's microphone was; if it was elsewhere, u0 moves there, since
the areas were fitted to those recordings.

### Where it's computed

A new module, `tutti/strings/violin/directivity.py` (a new file, so no hashed file changes; DM1
checks first which caches hash the package):
- `leans(modes, spec, unit, law)`: the draws, (modes, 3);
- `channels(body, leans, bridge_n)`: W, X, Y, Z at the engine's rate. It runs the engine's own
  exact body step (`engine._discretize`) on the saved bridge force, with four output rows instead
  of one: one filter per mode, seconds for a take;
- `toward(channels, u)`: the pressure 1 m away in direction u.

Takes save `bridge_n` at the engine's rate (96 kHz) beside `radiated`. Python and Rust takes are
treated alike, and neither engine changes.

Left out of the first pass:
- takes with a vertical force at the bridge (battuto, snap pizzicato): the body's second input
  (`Body.bv`) needs its force saved as well;
- the mute mid-piece is two bodies spliced: each stretch goes through its own body.

### What the room gets

Four channels per player and the player's pose (place, aim, how the violin is held). The room
computes four responses per player and microphone: one for an all-round source and three for
figure-eight sources along the violin's axes. Each reflection then carries the tone of the
direction it left in, and the reverberation gets the average over all directions. Below about
800 Hz the violin is all-round, so the wave solver's band (below its 250-500 Hz crossover) needs
W only. The room engine needs a signed figure-eight source kind for this; that is OS4's work. The
listening in DM2 needs no room.

### What first order can't do

At any one frequency the pattern is an all-round part plus one figure-eight. That gives each
direction its own ragged spectrum, which is what the ear is asked about in DM2. It leaves out:
- **fine lobes.** At 3 kHz the wavelength is a third of the body's length (about 0.36 m;
  provisional: model knowledge of a full-size violin), so a real violin's lobes are a few tens of
  degrees wide. A player's small sway changes our tone less than theirs.
- **the near field.** A spot microphone at 0.3-1 m is not far from a body that long.
- **shadows**: the violin's own body beyond what beta carries, and the player's head and shoulder.
- **below 250 Hz**, where Weinreich finds the violin no longer all-round.

The next orders use the same machinery: second order is nine channels and eight numbers a mode.
Beyond that the body becomes radiating patches at their real places, with delays between them,
which gives the lobes and the near field together. Both are DM6, on the user's call.

## Checks against reality

All in closed form from the modes (as `body_fit.modal_radiativity`), no render. Tolerances are set
in DM0 from the digitized figures, not here.

1. **The reference direction is today's sound**: `toward(channels, u0)` equals the take's
   `radiated` to round-off (a test).
2. **Weinreich's pair**: the ratio of the sound along the neck to that out of the top, per
   frequency, for unit 53 and eight other units. All-round to about 800 Hz; above it the swings'
   size per octave band and their spacing in frequency against his four violins (Fig. 4).
3. **Bissinger's D**: the top's half over the back's half per 250 Hz band, inside his violins'
   range and near their average.
4. **TU Berlin's violin**: the pattern per third octave against theirs, averaged over notes (the
   harp's check did this: correlations of 0.6-0.78). The player's shadow is theirs only.
5. **Several violins**: the average of four units is much flatter than one, as his Fig. 6.
6. **The washing out** from 2 to 5 kHz (his Fig. 5): measured and reported. If ours doesn't wash
   out, that is a known gap, not a number to tune away.
7. **Reported, not judged**: the reverberant (all-direction) spectrum against the reference
   direction's, and a vibrato note's loudness wobble per direction.

## Steps

- **DM0, sources (hours):**
  - digitize Bissinger's Fig. 7 and Weinreich's Figs. 4-5 (`uv sync --extra digitize`);
  - find CNSM's microphone position (the dataset's documentation, Zenodo 10.5281/zenodo.18696785);
  - read TU Berlin's violin files and their documentation (already on disk);
  - fetch Meyer 1972, Bissinger & Keiffer 2003 and the f-hole paper; a walled one goes to the user;
  - a source for how a violinist holds the violin (its tilt and aim against the stage).
- **DM1, the draw and the machine screen (no renders):** `directivity.py`'s `leans` and the
  closed-form response per direction; fit rho_inf and beta; run checks 2-7 on unit 53 and eight
  more units, plots in `reports/strings/violin/directivity/`. Tests
  (`tests/strings/test_violin_directivity.py`): a unit gives the same leans every time; today's
  modes and areas are untouched; the leans vanish below f_t as designed.
- **DM2, the ear (the user):** one take, many directions.
  - The phrase (invented, about 15 s): a slow scale up the A and E strings with vibrato, then two
    held vibrato notes. Rendered once with the bridge force saved (about 4 minutes of CPU at
    13-16x real time).
  - The files, direct sound only, each at -20 LUFS: the front (today's sound), along the neck,
    the player's side, behind the back; then one file where the listener walks once round the
    violin during the phrase. The level differences between directions are listed in the README,
    since loudness matching hides them.
  - The question: does it sound like the same violin heard from another side, or like an effect?
- **DM3, adopt (if heard as right):** takes save `bridge_n` and the four channels; the mono
  `radiated` stays the reference direction, so every existing render and fit is unchanged.
- **DM4, four violins:** the user's test again: the same part, four players, four units, each
  facing their own way, against the same four all-round. First free field at one microphone, then
  in the room when it is here.
- **DM5, the room (with OS4):** the figure-eight source kind, the player's pose, the seating.
- **DM6, later (the user's call):** the viola, cello and bass (the same code; f_t scales with the
  body's size, to be sourced; TU Berlin has all three); the vertical-force takes; second order;
  the body as patches; the player's shadow.

## Open calls for the user

- **The reference direction**: out of the top (suggested, provisional), or CNSM's microphone
  direction once DM0 finds it.
- **Where the channels are made once adopted**: after the take from the saved force (suggested
  until the room is ported), or as four output rows in the engine, which then belongs in the spec
  and in Rust (STRINGS_RUST_PLAN.md).
- **Second order**, if first order sounds too smooth in DM2 or DM4.
