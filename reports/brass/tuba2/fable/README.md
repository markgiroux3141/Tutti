# The tuba's top at mf: the Fable session's files (2026-12-16)

The write-up is `docs/fable/TUBA_TOP_FABLE.md` (its section 9 lists each script and what it
writes). Nothing here is a default.

## Listening (`listen/`; the user, 2026-12-16: "they sound pretty good to me"; heard, so kept)

14 files at -20 LUFS, 48 kHz, dry; ours heard as the sound power with the bore's steepening on.
Every file has the same loudness: the set shows tone, not level (`listen/listen.json` has the
levels, pitch and steadiness of ours).

| file | what |
|---|---|
| `F3_today.wav`, `Bb2_today.wav` | T3's lip at the provisional mf breath: the take the handoff describes (a tubist's ff in sound power) |
| `F3_fable_pp.wav`, `_mf`, `_ff`; `Bb2_fable_pp.wav`, `_mf`, `_ff` | the candidate lip at a tubist's pp, mf and ff sound power |
| `F3_tinysol_pp.wav`, `_mf`, `_ff`; `Bb2_tinysol_pp.wav`, `_mf`, `_ff` | TinySOL's tubist's whole notes |

## Data

- `report.txt` / `report.json`: the candidate, T3's lip level-matched and the handoff's take
  against the three tubists (band, harmonics 1-8, the band's rise), per note and dynamic.
- `check_fable.json`: all 36 notes at pp, mf, ff with the steepening on (pitch, steadiness,
  level, band, mouth pressure). `picks_fable.json`: each note's tension and breaths.
  `table_fable.json`: the grid they were picked from. `*_pass1.json`: the first pass (a constant
  3 kg/m^2 lip on T3's slide).
- `tuberlin.json`: TU Berlin's anechoic tuba, nine notes at pp and ff (sound power, band,
  harmonics). `reference.json`: TinySOL's and Iowa's notes read alike.
- `regime_<name>.json`: a lip over the breath (`tuba` T3's, `fable_nl` the candidate's upper
  form, `mu3_*`, `mass08*`, `eye*`, `bot_*` the trials). `stages.json`, `cycle_F3_1.0.png`:
  where the top is made between the aperture and the sound power.
