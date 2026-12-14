# The trumpet past the measured ff and under the measured pp (2026-12-13)

The record is docs/brass/TRUMPET_PLAN.md "Past ff and under pp". This folder is
`scripts/brass/trumpet_extremes.py`'s output: `refs.json` (real players' loud and soft held
notes: spectra), `loud.json` and `soft.json` (ours, step by step from the measured player's ff
upward and his pp downward: breath, level, pitch, steady, spectrum, the lips' opening, the air
used), `fanfare.json`.

`listen/` (heard 1 m in front of the bell: the takes the verdicts here were given on. Since
2026-12-13 the trumpet is heard 45 deg off the bell's axis, `trumpet_lab.RAD`, and this
script writes its listening files from there when run again; these were not re-rendered):

| files | what they are |
|---|---|
| `loud_<note>_ladder.wav` | one note at ff, then +4, +8, ... dB to the top the model holds, in a row at their true relative levels (the whole file at -20 LUFS, so the first steps are quiet). E3, G3, B♭3, D4, F4, B♭4, D5, F5, B♭5 |
| `loud_<note>_+NN.wav` | each step alone, loudness-matched: the tone without the loudness |
| `fanfare_ff.wav`, `fanfare_fff.wav`, `fanfare_blare.wav` | an invented fanfare at ff, at the new fff (ff + 6 dB) and at ff + 12 dB; loudness-matched |
| `fanfare_ff_fff_blare.wav` | the three in a row at their true relative levels |
| `soft_<note>_ladder.wav`, `soft_<note>_-NN.wav` | the same downward from pp (the steps under -4 dB are mostly unsteady: that is the finding) |

The matched takes are at -26.8 LUFS (-26.4 with the plate), not the usual -20: the loud
steps' waveforms are spiky (peaks 20 dB and more over their loudness) and would clip at -20,
so the whole folder is at the loudest level they all fit (`match`). Turn up about 7 dB against
the other listening sets.

What is a player's and what is the model's: up to about ff + 4 to + 8 dB the breath, the air
and the lips' opening are a strong player's on the low and middle notes. Past + 12 dB the
model uses 1-3 litres of air a second through lips open 5-9 mm: no trumpeter's.

**Heard (the user, 2026-12-13):** the soft steps "take a while to sound, but actually don't
sound bad, they could be used"; the loud ones "start sounding fake like a sawtooth once they
go above a certain level", so the instrument is bounded at a player's level: ff + 3 dB and no
more than 112.1 dB(A) (`trumpet_lab.LOUD_*`; reports/brass/trumpet/ends/). The loud steps
past + 4 dB here, `fanfare_fff` (ff + 6 dB, the fff of that day) and `fanfare_blare` are
outside the bound: this experiment's record, not the instrument. The script lifts the bound
to play them.

Re-run: `uv run python scripts/brass/trumpet_extremes.py loud --listen`, `soft --listen
--seeds 0 1 2 3`, `fanfare`, `table`.
