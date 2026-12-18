# Real phrases on the trumpet, soft and loud (2026-12-13)

The record is docs/brass/TRUMPET_PLAN.md "Real phrases, soft and loud". This folder is
`scripts/brass/trumpet_classics.py`'s output: each excerpt at -20 LUFS, dry (`<name>.wav`) and
with the plate (`<name>_plate.wav`), and `classics.json` (every note as read and as played:
bar, pitch, time, level asked, level and pitch heard). Re-rendered 2026-12-13 at the trumpet's
new listening point, 45 deg off the bell's axis (`trumpet_lab.RAD`; the user: "45 degrees
sounds much better for all dynamics"), and then with the player's drift and the phrasing at
half (the user: "half works, anything more than that is too much drift"; `render`'s default,
`--drift 0 --feel 0` is the exact take first heard here).

| file | the music | what it tests |
|---|---|---|
| `ave_maria_opening` | Gounod, Ave Maria, bars 5-15 | pp, a swell on each long note, p; the soft tongue |
| `ave_maria_climax` | Gounod, Ave Maria, bars 29-40 | pp, the long crescendo to ff on the top note, the fall back to p |
| `bist_du_bei_mir` | Bach (Stölzel), BWV 508, bars 1-9 | mf espressivo e legato, hairpins, p, a bar of f |
| `danse_napolitaine` | Tchaikovsky, Swan Lake, the cornet solo, bars 2-11 | p grazioso: staccato sixteenths, accents |
| `la_rejouissance` | Handel, Music for the Royal Fireworks, La Réjouissance, bars 1-9 | ff throughout |

The parts are Mutopia's public-domain LilyPond sources (`data/scores/trumpet/`), read as
written and checked against each source's MIDI file. Ours, not the sources': La
Réjouissance's ff (its source writes no dynamics), the Danse's tempo (92) and its p; a
hairpin with no mark at its end is one dynamic step.

Listen for: the soft notes' starts and steadiness (the Ave Maria's pp B♭4 in bar 11 started
an octave low before the player's soft floor); whether the Ave Maria's ff top and La
Réjouissance sound like a loud trumpet and not a sawtooth; the Danse's short notes (68-88 ms
now; they were 30-40 ms pips); the loud starts (a spike of about 3 dB for 10 ms more than a
player's is known and open).

Re-run: `uv run python scripts/brass/trumpet_classics.py check`, `render`, `table`.

## Re-rendered 2026-12-18

The takes here are the trumpet as merged on 2026-12-18 (the lips' contact timed, the breath's
noise at players' size, the low register on wide, light lips: docs/brass/TRUMPET_PLAN.md). The
takes heard before are in `before_tone/`, the same names. No note is lost that wasn't before; the Danse napolitaine's fast staccato flags are the same notes.
