# The reed alone: a player's crow against ours (decision 13 (b), 2026-12-07)

**Result: our reed alone sounds where a real cane reed under a real lip does, and its buzz is no
brighter. The crow doesn't show a darker source.** It checks two things that are in the model, the
reed's volume (Grothe's 1.9 cm^3 lump) and the lips' trend (tighter is higher). The one real difference
is the "good crow"'s regime: a buzz with a period 2-4 times its strongest peak's. Ours reaches it only
with a loose lip, low breath and a lowered lipped resonance. One player, one reed, a phone microphone:
a rough bar.

## The player (the user's capture, 2026-12-07)

- "Beginning Bassoon Basics: Embouchure" (Bassoon Master, YouTube WCgUjBlSzFU): the audio, five stills
  and the transcript in `cache/woodwind/sources/bassoon/reed only explanations and recordings/video 1/`.
- A thread-wrapped cane reed, moistened, taken in "almost all the way up to the wires", the lips rolled
  over the teeth on an "oh". The stills show the wires at the lips: the whole blade is in the mouth. Where
  the lips press on it can't be seen.
- The transcript names three sounds: too tight ("way too high-pitched, a single tone, no crow"), no
  support ("a whine whistle, very little sound"), and the good crow ("dropped the pitch of the crow quite
  a bit and we got a lot more sound", "that buzzy sound right in the middle").

`scripts/woodwind/bassoon_crow.py video` -> `video.json`, segments picked from the spectrogram between
the speech. The period is by autocorrelation; the shares are re 100 Hz-8 kHz:

| sound | period (Hz) | strongest peak (Hz) | centroid (Hz) | > 1 kHz (dB) | > 2 kHz (dB) |
|---|---|---|---|---|---|
| too tight (1:09, 1:22) | 906 / 828 | 861 / 1608 | 2520 / 2188 | -3.2 / -1.8 | -4.6 / -6.0 |
| whine (1:26, 1:34) | (weak) | 718 / 712 | 997 / 1115 | -4.5 / -2.8 | -18.6 / -17.4 |
| good crow (five takes) | 190-417 | 770-782 (one 1468) | 1667-1848 | -1.6..-3.2 | -7.0..-7.9 |

- The tight sound is a single tone at ~830-900 Hz with strong harmonics to 6 kHz.
- The whine is ~715 Hz, nearly two partials (715, 1430).
- The good crow's peaks lie on multiples of ~195 Hz (390, 585, 780, 975, 1170, 1365, 1560 Hz, 390 and
  780 strongest): a buzz whose period is 2-4 times that of its 780 Hz peak.

## Ours (`bassoon_crow.py ours` -> `ours.json`, `sweep` -> `sweep.json`; ~1 min each)

Grothe's reed channel alone (tip to the 5.3 mm outlet, no bocal), radiating from the outlet, Grothe's
reed under his lip (1-6 N), held breaths 1.5-8 kPa, with and without the lump:

- **With the lump (main): a single tone at 840-990 Hz** for most lips and breaths, rising with the lip
  force and the breath (at 4 kPa: 1 N 619, 2 N 722, 3 N 881, 4 N 923, 6 N 960 Hz). That is the video's
  "too tight" tone (830-906 Hz), and the direction the teacher describes. > 2 kHz -5..-11 dB against the
  tight tone's -4.6 / -6.0 and the crow's -7..-8.
- **Without the lump: 1.0-1.3 kHz**, often with period doubling, > 2 kHz -2..-4 dB: higher and brighter
  than the cane reed. The real reed's pitch supports Grothe's volume (B3, decision 8 (b1)).
- One crow-like state: 3 N, 2.5 kPa, a period of 392 Hz with its peak at 787 Hz, as the crows at 2:27
  and 2:51.

The lipped reed's resonance lowered (a heavier lip, Gazengel's "added mass effect") and damped (Q 1.5),
with the lump, lip 2 / 4 N, 2.5-6 kPa:

- The reed-alone pitch barely follows the reed's resonance: 1800 Hz -> 730-960 Hz sounding, 700 Hz ->
  600-770 Hz. **The crow's pitch is set mostly by the reed's volume and channel**, not by the lip.
- The crow's regime (a period of ~375-400 Hz, its peak at 750-800 Hz) appears with the resonance at
  1.1-1.4 kHz, a loose lip (2 N) and low breath (2.5 kPa). No setting reaches the ~195 Hz period of the
  crows at 1:49 and 2:44.
- Q 1.5 at low breath gives near-sines (> 2 kHz -24..-29 dB), the whine's character, at the whine's pitch
  (653-774 Hz).

## What it says

- The reed's own buzz under a human lip on cane is not darker than ours under Grothe's lip on plastic, as
  far as a phone recording can tell. Cane and the human lip don't visibly darken the reed's own buzz.
- What a relaxed human embouchure does show is a regime ours rarely enters: a subharmonic-rich buzz. If
  the human lipped reed sits lower (~1.1-1.4 kHz) than Grothe's 1.8 kHz, that is the lip's mass, which
  on the oboe captured the instrument's pitch. It is worth a check on the bassoon, behind a switch.
- The crow beats hard with no tube, so it says nothing directly about pp on the instrument, where the
  tube sets the regime. The pp regime (decision 13 (c)) stays the most direct route.

## The player's waver (`waver` -> `waver.json`, `human` -> `human_seed1.json`, 2026-12-07)

The user, on the first listening files: hers "fluctuate enormously", ours "sounds like a waveform from a
synthesizer". Measured frame by frame (40 ms, 10 ms hop): the level, the strongest peak's pitch (held
within 4 semitones) and the centroid, each split slow (< 4 Hz) / tremor (4-15 Hz) / fast (> 15 Hz):

| crow takes | level (dB) | pitch (c) | centroid (c) |
|---|---|---|---|
| hers (five) | 0.5-1.3 / 0.4-0.6 / 0.3 | 28-64 / 15-38 / 8-38 | 160-285 / 120-160 / 60-90 |
| hers, the whine (control) | 1.1-2.5 / 0.3 / 0.1 | 4-9 / 1-2 / 1-2 | 97-149 / 22-47 / 14-30 |
| ours, fixed controls | 0 / 0 / 0 | 0 / 0 / 0 | < 0.6 |
| ours, wander x 3, tremor x 10 | 0.5-0.65 / 0.5-0.7 / 0.1 | 27-29 / 15-29 / 2-6 | 92-127 / 110-124 / 17-24 |

The human takes move the breath, the lip force and the lip's cushion with the oboe player's muscles
(`feedback.fluctuation`: an OU wander plus a 6-10 Hz tremor, provisional sizes), through a new option,
`bassoon_reed.simulate(..., reed_track=)` (the reed under a moving lip; None, the default, is unchanged).
At the oboe's sizes ours barely moves. Her slow waver is 3 x their wander, her tremor 10 x their tremor; at
10 x on both the crow flips to a single tone. The fast flicker stays 3-6 x short at any muscle scale, and
ten times the breath turbulence (0.003 -> 0.03) barely moves it. The whine, through the same phone and room,
flickers only 1-2 c: the fast irregularity is the crow's own, a reed less periodic than ours (two unequal
wet cane blades, say), not the recording. Listening: `listen/ours_human_*` (x1-x20, w3_tr10_turb1/10).

The user (2026-12-07): the human takes "sound much more natural"; the most crow-like are
`ours_human_b_grothe_3N_2.5kPa_w3_tr10_turb10` and `ours_human_d_fr1100_2N_2.5kPa_w3_tr10_turb10`: the
muscles at 3 x wander / 10 x tremor with ten times the breath turbulence (0.03 rms), which measured little
on the fast flicker but is heard.

## Caveats

One player and one reed. The microphone, room and MP3 (128 kb/s) are unknown, so the pitches are good;
the shares are within several dB. "Good crow" is a teaching target, not a measurement.
