# A player's drift on the trumpet (2026-12-13)

The record is docs/brass/TRUMPET_PLAN.md "A player's drift". This folder is
`scripts/brass/trumpet_drift.py`'s output. **Heard and adopted (the user, 2026-12-13): "half works, anything more than that is too much drift".**
The player's default is half (`Habits.drift` 0.5, the phrasing `trumpet_classics.FEEL` 0.5);
the takes at that degree are reports/brass/trumpet/classics/ and the whole pieces
reports/brass/trumpet_pieces/`<piece>.wav`. The comparison takes described below are deleted
(`trumpet_drift.py listen` makes them again).

## Listen (the comparison the user heard)

`listen/<excerpt>_<variant>.wav` (dry) and `_plate.wav`, all at -20 LUFS, seed 1. The excerpts
are the five real phrases of reports/brass/trumpet/classics/. Re-rendered 2026-12-13 at the
trumpet's new listening point, 45 deg off the bell's axis (the user: "45 degrees sounds much
better for all dynamics"): the same performances, sample for sample at the bell, heard from
there.

| variant | the player's drift | the phrasing | on |
|---|---|---|---|
| `exact` | 0 | 0 | all five (the performances heard on 2026-12-13) |
| `drift` | 1 | 1 | all five |
| `half` | 0.5 | 0.5 | `ave_maria_opening`, `danse_napolitaine`, `la_rejouissance` |
| `more` | 1.5 | 1.5 | the same three |
| `gestures` | 1 | 0 | the same three: the drift alone, in strict time |
| `phrasing` | 0 | 1 | the same three: the tempo's shape and the breaths alone, every note exact |

Whole pieces beside the real trumpeters: reports/brass/trumpet_pieces/ has URMP's Air, Arioso
and Jesu as `<piece>_today.wav` (exact), `<piece>_drift.wav` (drift 1) and `<piece>_urmp.wav`
(the recording), with `_excerpt` cuts of the opening bars.

Listen for:

- **`exact` against `drift`**: does the line sound played and not typed in? The onsets, each
  note's level, how hard each note is tongued, the scoop, the lengths and the swells all move.
- **`half` / `drift` / `more`**: the degree. Where it starts to sound careless or unsteady is
  past the right one.
- **`gestures` against `phrasing`**: which of the two carries it. The phrasing slows each
  phrase's end by 6 % and the last bars by 10 %, and takes breaths (0.25 s from the note
  before) where a phrase has run about 6 s.
- La Réjouissance at ff: the repeated tongued notes are the plainest test of the attack's and
  the level's drift.
- The Ave Maria's pp: the drift is held to 2 dB under pp (softer, a short note drops an
  octave).

## Checked before the ear

- No take has more off-pitch notes than its exact take, at any degree (`listen.json`; the
  Danse's 4 are the measure reading its staccato sixteenths, the same 4 without drift).
- URMP's three pieces with the drift (860 notes): none lost; the onsets' noise and the
  level's contour move from the exact player's to the trumpeters' (the plan's table).
- `refs.json`: what URMP's 22 trumpet parts spread by, note to note. `ours.json`: the same
  measure on these takes (five short excerpts with written dynamics: a weak measure, the
  pieces are the check).

## Not built

The tone's own drift (the lips' opening and damping are fixed in the engine), fatigue over a
long piece, cracked notes, the breath's support sagging through a phrase, the slur's timing
(the lips' landing is calibrated on it).

Re-run: `uv run python scripts/brass/trumpet_drift.py refs listen ours table`;
`uv run python scripts/brass/trumpet_pieces.py` (the player's own degree; `--drift 1`,
`--drift 0` for the others).
