# The bassoon's reed-to-room path against the measured one (2026-12-07)

Decision 11's options (a) and (b), worked together after the user fetched Grothe & Amengual Garí
2019. **Result: where it has been measured, our pipe is right, and so is our reed's pressure.** Our
bassoon matches Grothe's artificially blown bassoons. The excess brightness against TinySOL /
Philharmonia sits above ~1.4 kHz, where no measurement of the path or the source reaches.

## The measured transfer (Grothe & Amengual Garí 2019, Fig. 3)

- Their valve drives the bassoon at the reed's place. h_s,r is the room pressure over the
  mouthpiece pressure (linear, independent of the reed), for Bb1 and F3, 40 Hz-1.4 kHz.
- Read from the PDF's vector paths: `scripts/woodwind/digitize_grothe_2019.py` ->
  `data/datasheets/grothe_2019_fig3.csv` (+ provenance, data test). The calibration is exact, and the
  harmonic lines fit 58.74 / 175.77 Hz.
- Ours: `bassoon_reed.simulate(drive_flow_m3s=...)`, a Gaussian flow pulse in place of the reed
  (`scripts/woodwind/bassoon_reed_to_room.py run`, 16 s).

Third-octave band powers of h_s,r, ours minus theirs less the median offset (dB). The receiver's
distance is unknown, so these are shapes:

| | 62 | 79 | 99 | 125 | 157 | 198 | 250 | 315 | 397 | 500 | 630 | 794 | 1000 Hz |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Bb1 base | 0 | -1 | +1 | -3 | -5 | +1 | 0 | -1 | +1 | +1 | +1 | 0 | +2 |
| F3 base | -27 | -19 | -16 | -6 | -6 | -3 | +2 | +15 | +6 | +1 | 0 | +3 | 0 |

- **Bb1 follows the measured peaks one by one** from 100 Hz to 1.4 kHz, including the ~25 dB rise.
- F3 below 200 Hz lies under F3's f0. There the measured curve flattens, likely the chamber's limit.
  F3's +15 at 315 Hz is our second resonance at 322 Hz against their 357, B1's known F3 fault.
- The variants change nothing here:
  - `chim` (the closed chimneys): their resonances lie above 1.4 kHz;
  - `wall` (GROTHE_WALL): within 2 dB.

## The input impedance to 2.5 kHz (Grothe 2014 Fig. 2.14, measured at the bocal tip)

The engine's impedance (pulse-driven, no reed) and the TMM agree within 0.3 dB per band. Their peaks
sit **lower** above 1 kHz than Grothe's measured ones, re the first peak:

| | 1-1.5 kHz | 1.5-2.5 kHz |
|---|---|---|
| Bb1: ours / measured | +3.4 / +4.9 | +0.7 / +5.7 |
| F3: ours / measured | -10.9 / -8.2 | -12.3 / -8.3 |

The wall loss above the fitted range is not too small: the bore doesn't over-ring up there.

## The reed pressure and the sound (Grothe 2014 Fig. 5.17)

- Harmonics 1-10 re the strongest, of the reed pressure (30 mm in) and of the sound at 1.5 m: a modern
  German bassoon (the caption), his artificial mouth, a moderate dynamic, Bb1-D5.
  - `digitize_grothe_2014.py` -> `grothe_2014_fig5_17_spectra.csv`.
  - The grey levels are read as linear (provisional; the colorbar is not in the drawing stream).
- Ours: `bassoon_reed_to_room.py g517`, all 20 notes Bb1-F3 x pp/mf/ff, the pressure 35 mm in, the
  radiated sound at 1 m.

Medians over the notes, ours minus his (dB):

| | reed < 0.5 kHz | reed 0.5-1 kHz | reed > 1 kHz | sound < 0.5 kHz | sound 0.5-1 kHz | sound > 1 kHz |
|---|---|---|---|---|---|---|
| pp | -1.0 | -6.0 | -11.2 | +4.6 | -2.9 | -5.4 |
| mf | -1.0 | -5.4 | -11.8 | +4.4 | -1.4 | -6.6 |
| ff | -1.0 | -2.8 | -5.4 | +3.1 | -1.8 | -2.9 |

- **Our reed pressure is as dark as or darker than the measured one** through harmonic 10 (0.6 kHz
  on Bb1 to 1.75 kHz on F3).
- Our radiated sound is no brighter than his artificially blown bassoons'.
- Grothe's text: the reed pressure's centroid is 450 Hz for every note Bb1-C3 and moves only "a few
  tens of Hertz" with dynamics; the radiated centroid is ~800 Hz and moves up to 150 Hz.
- Notes that don't sound whole give nonsense rows (A2, A#2 mf/ff, B2 pp, D#3, E3 pp/mf, Bb1 pp/mf
  silent); the medians stand.

## Against the players (TinySOL)

`bassoon_reed_to_room.py split`: the harmonics' power per band re 50-500 Hz, ours minus TinySOL
(dB). Notes and dynamics where both exist:

| | 0.5-1 kHz | 1-1.4 kHz | 1.4-2 kHz | 2-4 kHz |
|---|---|---|---|---|
| Bb1 ff | -3.7 | +1.5 | +9.1 | +13.1 |
| C2 mf / ff | -0.2 / -0.3 | +21.3 / +5.8 | +10.9 / +4.7 | +15.3 / +4.2 |
| E2 pp / ff | -1.2 / -6.3 | +13.4 / +7.8 | +29.1 / +9.1 | +28.1 / +10.3 |
| F3 mf | -1.1 | +8.4 | +7.1 | +20.1 |

- From pp to ff, TinySOL gains 8-16 dB at 1-1.4 kHz; ours gains 1-6.
- The pipe is linear. Brightness that follows the dynamic must come from the source, so the reed
  at the player's dynamics is the open fault.
- Against the artificial mouth, our source is right. **The real players' bassoons are darker than
  Grothe's artificially blown ones, and ours is an artificially blown one.** Our lips are his
  measured artificial lips (B3), so that is what a replica of his rig should give.

## A bassoonist on Grothe's bassoon (DAGA 2021 Fig. 3; decision 12 (b), 2026-12-07)

- Grothe, Amengual Garí & Baskind, DAGA 2021, Fig. 3: a bassoonist playing Bb1 on Grothe's bassoon, in a
  room, the partials' averaged levels to 22 kHz. The dynamic isn't stated.
- Read from the PDF's vector stems: `scripts/woodwind/digitize_grothe_2021.py` ->
  `data/datasheets/grothe_2021_fig3.csv` (+ provenance, data test). All 380 partials on k x 58.01 Hz
  within 0.3 c; the calibration is exact.
- `bassoon_reed_to_room.py daga` -> `daga.json`: the harmonics' power per band re 50-500 Hz (dB).

| Bb1 | 0.5-1k | 1-1.4k | 1.4-2k | 2-4k | 4-6k | 6-10k |
|---|---|---|---|---|---|---|
| DAGA 2021 bassoonist (room) | -1.0 | -20.0 | -27.5 | -31.9 | -49.2 | -54.3 |
| Iowa pp / mf / ff | -4.8 / -1.8 / -3.8 | -16.3 / -13.2 / -14.5 | -36.8 / -28.0 / -26.1 | -38.5 / -31.4 / -30.4 | -58.1 / -49.6 / -39.2 | -62.6 / -56.5 / -33.4 |
| TinySOL pp / mf / ff | -5.7 / -3.4 / -1.3 | -37.0 / -23.9 / -16.0 | -36.3 / -20.7 / -21.1 | -45.7 / -41.5 / -28.4 | -61.7 / -56.8 / -47.5 | -63.4 / -61.8 / -47.2 |
| Philharmonia p / mp / f / ff | -5.6 / -4.8 / -5.0 / -3.9 | -27.6 / -16.0 / -15.2 / -13.9 | -39.3 / -31.1 / -26.0 / -20.0 | -38.8 / -28.4 / -26.3 / -24.1 | -58.2 / -44.5 / -39.5 / -29.1 | -61.6 / -52.4 / -42.1 / -26.4 |
| **ours ff** | -4.5 | -14.0 | **-11.4** | **-14.6** | -31.0 | -38.1 |
| ours ff - DAGA | -3.5 | +6.0 | +16.1 | +17.3 | +18.2 | +16.2 |

- **Grothe's own bassoon, played by a person, is as dark as the recordings.** The DAGA bassoonist lies
  on Iowa's mf within 2.2 dB in every band but 1-1.4 kHz (6.8 dB darker).
- The room barely tilts it: Grothe 2019's Bb1 h_s,r, room minus anechoic, is +2.7 / -1.5 dB at 0.5-1 /
  1-1.4 kHz re 50-500 Hz.
- On Bb1 our excess is small where our pipe is measured right (1-1.4 kHz: +6 against DAGA, +0..+2 against
  the players' ff). It is large above 1.4 kHz: +16..+18 against DAGA, +9..+16 at 1.4-4 kHz against the
  players' ff.
- Every reference we match is an artificial mouth: Grothe 2014 / 2015, the 2019 valve, Ishibashi 1985
  (silicone-rubber lips). Every human-played reference is darker: DAGA, TinySOL, Iowa, Philharmonia.
- Bb1 pp / mf don't sound in our model (known), so only ff is compared.

## What's left (the user's call: BASSOON_PLAN.md decision 12)

1. **The recordings' microphone** (cheap): how much the 1-4 kHz bands move with direction, from
   Grothe & Kob 2019's measured directivity (`bassoon_53.mat`, F3, 12 harmonics to 2.1 kHz). If
   they move 10 dB, TinySOL's single microphone is a loose bar.
2. **A human player through the same chain** (cheap): DAGA 2021 Fig. 3 (Grothe's bassoon, a
   bassoonist playing Bb1, the room sound to 10 kHz), against our Bb1 ff and TinySOL's Bb1.
3. **The human lip** (physics, a source to find): a real lip's damping and mass on the reed against
   the silicone lips we replicate. This is the most likely mechanism for a darker tone whose
   brightness follows the dynamic.
4. The pp regime alone (decision 11 (d)), as before.

## Files

- `scripts/woodwind/bassoon_reed_to_room.py` (`run`, `show`, `split`, `g517`).
- `summary.json`, `split.json`, `g517.json`: the tables above.
- `*.npz` (the transfer per variant, regenerated by `run` in 16 s) and `reed_to_room.png`: not
  committed.
- `scripts/woodwind/digitize_grothe_2019.py`, `digitize_grothe_2014.py` (+ Fig. 5.17).
