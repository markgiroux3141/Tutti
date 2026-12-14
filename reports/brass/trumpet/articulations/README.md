# The trumpet's articulations (2026-12-13)

The record is docs/brass/TRUMPET_PLAN.md "Articulations" and "The dynamic range". This folder
is `scripts/brass/trumpet_articulations.py`'s output (`listen/` and `ours.json` are from the
bell's axis, the listening point until 2026-12-13; the script now plays at 45 deg off it,
`trumpet_lab.RAD`, when run again):

- `refs.json`: the Philharmonia trumpeter's phrase files, measured from the sound alone (per
  note: its spacing, how long it sounds, the dip before the next, the rise, the attack over
  the held level; the flutter's rate and depth; a trill's rate, start and shares; a swell's
  range and brightening).
- `ours.json`: an invented figure on B♭3, F4 and B♭4 (`58`, `65`, `70`) with each mark, played
  by `trumpet_player` on its defaults and measured the same way.
- `listen/<articulation>_<note>.wav` (-20 LUFS; `_plate` with the plate reverb).

What to listen for:

| files | the question |
|---|---|
| `staccato`, `staccatissimo`, `nonlegato`, `normal` | do the short notes end like a player's (they end on the breath where the gap leaves room) |
| `tenuto`, `tongued-slur` | the soft tongue: connected notes with a dip and no hole |
| `double-tonguing_*`, `triple-tonguing_*` | the tongue's short stop (sounds 0.89 of the spacing, dips 15 dB; his 0.84 and 14 dB). Heard 2026-12-13 against the soft tongue: the short stop chosen |
| `fluttertonguing` | the roll at 27.6 Hz, 2.2 dB deep |
| `minor-trill`, `tremolo` | the alternations; `minor-trill_58` and `_65` move two or three valves and lose notes (open) |
| `crescendo`, `cresc-decresc` | one breath from pp to ff with the lips following: in tune, 21 dB; does the loud end get brassy enough (it brightens 11 dB where his low notes brighten 16-24) |
| `vibrato` | four long notes, the first without: 4 c rms at 4 Hz from 0.25 s in (URMP's lyrical trumpeters), is it a trumpeter's |
| `accent`, `marcato`, `sforzando`, `forte-piano` | provisional sizes; heard 2026-12-13: "accents sound good" |

Re-run: `uv run python scripts/brass/trumpet_articulations.py run --listen` (about 10 minutes
on 5 workers), `table` for both tables.
