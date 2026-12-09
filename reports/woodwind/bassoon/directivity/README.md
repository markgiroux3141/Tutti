# How loose is a single microphone? (decision 12 (a), 2026-12-07)

**Result: a microphone's direction moves a bassoon's 1-2 kHz bands, re its 50-500 Hz, by about +-3 dB in
the directions a recording would use (5-95 %: an 8 dB span). It can't explain the dynamic's tilt.**
The path from the reed to the microphone is linear, so a fixed microphone adds the same offset at pp and
at ff. TinySOL's pp -> ff growth (8-16 dB at 1-1.4 kHz) is a tight bar; its absolute tilt is good to
about +-3-4 dB.

## The measured directivity (Grothe & Kob 2019)

- `bassoon_53.mat` (CC BY 4.0, `cache/woodwind/sources/bassoon/physics/grothe_kob_2019_bassoon_directivity_data/`):
  a modern German bassoon fingered F3, no player, driven by Grothe & Amengual Garí 2019's valve, at
  2 m on a 5 deg sphere, harmonics 176-2096 Hz, each re its own maximum (40 dB range).
- The bassoon's axis is y (vertical). Each harmonic is referred to its sphere's power mean. The bands of
  `bassoon_reed_to_room.py split` are taken re 50-500 Hz per direction (harmonics equally weighted).
- `scripts/woodwind/bassoon_directivity.py measured` -> `measured.json`.

Band re 50-500 Hz, re the sphere's power mean (dB), percentiles 5 / 25 / 50 / 75 / 95 (area-weighted):

| directions | 0.5-1 kHz | 1-1.4 kHz | 1.4-2 kHz | 2-2.1 kHz |
|---|---|---|---|---|
| the whole sphere | -5.3 / -2.9 / -1.0 / +2.1 / +5.7 | -5.5 / -2.9 / -0.9 / +1.3 / +7.3 | -7.4 / -3.4 / -1.2 / +1.2 / +8.0 | -11.8 / -5.3 / -1.6 / +1.7 / +7.1 |
| across the axis (elevation within 10 deg) | -5.2 / -3.3 / -2.5 / -1.8 / -0.9 | -6.7 / -3.8 / -1.9 / -0.5 / +0.7 | -6.8 / -3.5 / -1.5 / -0.3 / +1.4 | -12.7 / -7.1 / -4.0 / -0.4 / +3.9 |
| a recording's (elevation -10 .. +45) | -4.9 / -3.1 / -1.8 / +1.3 / +4.7 | -5.7 / -3.0 / -1.0 / +0.4 / +2.4 | -5.1 / -2.1 / -0.6 / +1.1 / +3.2 | -10.8 / -5.5 / -1.9 / +0.8 / +4.2 |

- Single harmonics move more: 5-95 % spans of 19-25 dB from 524 Hz up (one harmonic can sit in a null).
  Bands average that down to about 8 dB.
- Two microphones 30 deg apart around the axis differ in the 1-1.4 / 1.4-2 kHz tilt by a median 1.9 /
  2.8 dB (95 %: 7-8 dB).
- Caveats from the paper: the valve's output is ~10 dB down by 1.5 kHz and ~25 dB by 2 kHz (Fig. 1), so
  the top harmonics are noisier; the 5 deg grid aliases from ~1 kHz; one fingering (F3, the most
  directive: holes open); no player, whose body shadows and reflects.

## Ours

- The F3 pulse of `bassoon_reed_to_room.py`, with each opening's flow returned
  (`bassoon_reed.simulate(sources=True)`, a new default-off option), radiated as monopoles on the
  unfolded bore's line to 2 m from its middle, every 5 deg from the line. The pattern is axisymmetric.
- `bassoon_directivity.py model` -> `model.json` (25 s).

| ours | 0.5-1 kHz | 1-1.4 kHz | 1.4-2 kHz | 2-2.1 kHz |
|---|---|---|---|---|
| sphere, 5 / 25 / 50 / 75 / 95 % | -9.9 / -5.4 / -2.3 / +1.4 / +7.9 | -8.5 / -3.8 / -1.5 / -0.5 / +7.0 | -7.3 / -3.5 / -2.1 / -0.2 / +5.7 | -17.3 / -5.5 / -2.2 / +0.6 / +6.1 |
| abeam (our listener's direction) | -2.9 | -3.8 | -6.0 | +0.1 |

- Our spread is about the measured one (5-95 % ~15 dB over the sphere).
- Its bright directions are end-fire along the unfolded line (0-15 deg: +11..+15 dB at 1-2 kHz), which a
  folded bassoon doesn't have.
- Our abeam listener sits on the dark side at 1-2 kHz (-4 to -6 dB re the sphere's mean). **Our listener
  doesn't flatter us**: if anything, our sound is brighter in power than our renders show.

## What it means for decision 12

- TinySOL's / Philharmonia's absolute tilt is a bar good to about +-3-4 dB from the microphone alone. Our
  excess over them, +6..+21 dB at 1-1.4 kHz and +8..+29 above, is mostly not the microphone.
- The dynamic's growth (players +8-16 dB at 1-1.4 kHz from pp to ff; ours +1-6) is independent of the
  microphone. It is the source's.
