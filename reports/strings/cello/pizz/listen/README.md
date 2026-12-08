# Pizzicato for the ear (2026-12-08)

The model's pizzicato on the cello's current defaults (the body on draw 10, the radiation fitted to
the Philharmonia cello), beside real cellists' pizzicato. -20 LUFS, 48 kHz, dry, seed 7.

| file | what it is |
|---|---|
| `model_open_strings` | the open C, G, D, A at mf, each let ring 2 s |
| `model_walking` | an invented walking line in C, quarters at 100 bpm, mf |
| `model_ladder` | the D3 plucked pp -> ff (5 steps) |
| `real_philharmonia_p` | the Philharmonia's cellist, a pizzicato phrase, piano |
| `real_philharmonia_ff` | the same, fortissimo |
| `real_iowa_c_mf` | Iowa MIS, the C string plucked chromatically C2-B2, mf |

The real files are local copies for listening only (the Philharmonia samples may not be passed on
"as is"; WAVs are git-ignored).

Measured: the model's plucks are dark at the top (the open strings 10-16 dB under the real
phrases above 2.5 kHz) and their early harmonics 18 dB rms off Iowa's. The pluck (width, release
force) was fitted to Iowa on the old body and not refitted since. The phrases' notes differ, so the
spectra are a loose guide; the ear decides what to fix first.

Regenerate: `scripts/strings/cello_pizz_listen.py`.
