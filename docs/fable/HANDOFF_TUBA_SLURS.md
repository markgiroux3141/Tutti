# Handoff: the tuba's lips hold a partial past the next note

Written 2026-12-17 in the tuba worktree (branch `tuba`) at the playbook's stop point 2
(docs/brass/TUBA_PLAYBOOK.md "When to stop"). The question is about the lip model. Answer it
with sources, prototype the physics on held notes and two-note slurs, and bring it back for the
user's ear. **The user decides whether this handoff is run.**

## Where to work, and what not to touch

- The worktree `D:\Claude Code Projects\Tutti-tuba` has its own .venv. Run Python as
  `.venv/Scripts/python.exe` from that folder.
- `cache` and `real instrument samples` are junctions into the main folder: never delete
  through them.
- Don't touch the main folder `D:\Claude Code Projects\Tutti Physics Based Instruments`.
- Never edit `tuba.py`, `brass.py`, `lips.py`, `lip_soft.py`, `bell.py`, `radiation.py`,
  `steepen.py`, `horn_bell.py`, `horn_embouchure.py`, or any `trumpet_*` / `horn_*` module.
  Caches are keyed on their source.
- New code goes in `fable_tuba_*` files; reports go in `reports/brass/tuba2/fable_slurs/`.
- Read the tube via `tuba_lab.tube()` / `tuba_player.tube()`, never `tuba.instrument()`.
- Every take goes through `tuba_player.play` or `tuba_horn.simulate`, inside `tuba.engine()`.
- Read pitch and tone only with `tuba_lab`'s readers (`pitch_hz`, `measure`, `comb_hz`).
- Write JSON and text with `encoding="utf-8"`, `newline="\n"`.
- An engine change is the user's call: prototype it as a wrapper, or as an opt-in input the way
  `horn_embouchure` carries the lips' width and mass per sample, and say so.

## The tuba as it stands

The Besson BE994's bore, fitted to its measured impedance (T1), with:

- its bell by boundary elements (T2);
- the trumpet's door lip at the PT-50's 33 mm, with Fable's lip from
  docs/fable/TUBA_TOP_FABLE.md: a mass floor of 3 kg/m², no contact spring, `q_closed` 1
  (`tuba_horn.LIP`, `mass_track`);
- compensating valves;
- a chart chosen by playing, B0-F4.

The dynamics (`config/brass/tuba_play.json`) hold every note in tune from pp to ff (2.3-3.2 c
rms) at tubists' sound power. docs/brass/TUBA_PLAN.md "T5" to "T7" has the detail.

## The problem

Slurring up between neighbouring partials fails at p and mf: D3 to F3 (5th to 6th) and B flat
3 to C4 (8th to 9th). Over the whole slur screen (`tuba_phrases.py slurs`, TUBA_PLAN.md "T7"),
the lower note keeps sounding:

- at any arrival of the lips up to +480 c past the new note's own tension;
- at any dip of the breath up to 80 %;
- at any slur length from 40 to 120 ms.

The same happens inside slurred lines, soft-tongued notes and a few slurs by the valves.
Slurs down all land, and so do lip slurs up between partials far apart (B flat 2 to D3, F3 to
B flat 3) once practised.

**A sounding partial holds while the lips rise far past the next note**
(`scripts/brass/tuba_hold.py`, `reports/brass/tuba2/t7/hold.json`). The method: a note held at
mf, the lips' resonance glided up 900 c over 1.5 s, the pitch read every 50 ms. The pitch moves
about 5 c per 100 c of the lips while it holds. The lips above their own tension when the
partial lets go:

| note | lip as played | without the mass floor | T3's lip (and its contact spring) | next note's own tension |
|---|---|---|---|---|
| D3 (5th) | +585 c | +405 | +345 | F3 +187 |
| B flat 3 (8th) | +675 | +225 | +285 | C4 +259 |
| B flat 2 (4th) | +855 | +525 | +495 | D3 +513 |
| F3 (6th) | +675 | +405 | +435 | B flat 3 +528 |

When the partial lets go it skips the next one (D3 goes to the 7th). Coming down, the upper
partial holds to about +200 c. Narrowing the lips' opening to 0.4× or doubling the breath with
the rise changes the hold by under 100 c (a scratch check; reproduce it from TUBA_PLAN.md "T7").

The horn's lip held a partial to about 1.5× its frequency (+700 c), and the trumpet's to 1.3×.
The horn's practised slurs worked because its neighbouring partials' tensions lie further apart
than that hold. Fable's mass floor fixed the tuba's tone (TUBA_TOP_FABLE.md) and widens the
hold by about 1.5×. Without the floor, D3 still holds past F3.

## The questions

1. **What a tubist's lips do in a lip slur between neighbouring partials, from sources.**
   Measured lip resonances, Q, mass or opening area across notes and through a slur: trombone
   and horn players count too (Newton; Boutin, Fletcher & Smith; Cullen; Bromage; Campbell;
   Fréour & Scavone; Lopez-Carromero, ...).
   - How wide is a real player's hold (hysteresis) between partials?
   - What do players change besides the lips' tension (opening, mass in the cup, the lips'
     protrusion, the airway, the breath's attack)?
2. **Why the model's hold is so wide.** Look at the door lip's selection of a partial: its Q,
   the mass floor, the closure with no spring, the playing frequency's 5 c per 100 c. Is a
   one-mode lip enough here, or does selecting a partial need a second mode or a lip whose
   resonance tracks closer to the playing frequency?
3. **A candidate that narrows the hold to a player's** without losing what T5 and Fable's lip
   won. Check it against:
   - the tone at mf against TinySOL / Iowa / TU Berlin (TUBA_TOP_FABLE.md section 5);
   - every note E1-F4 holding in tune at pp, mf, ff;
   - the level's range.

## What to read first

- docs/brass/TUBA_PLAN.md "T5" to "T7"
- docs/fable/TUBA_TOP_FABLE.md
- docs/brass/HORN_PLAN.md "The player" and "The horn's lips" (the 1.5× hold)
- `tutti/brass/tuba_horn.py`, `tutti/brass/tuba_player.py`, `scripts/brass/tuba_hold.py`,
  `scripts/brass/tuba_slurs.py`
- `tutti/brass/lips.py` (`Lip`'s fields; read only)

## Reproduce the evidence

```sh
cd "D:\Claude Code Projects\Tutti-tuba"
.venv/Scripts/python.exe scripts/brass/tuba_hold.py          # the hold, 12 takes, ~3 min
.venv/Scripts/python.exe scripts/brass/tuba_phrases.py slurs  # the slur screen, ~12 min
```

A 1.3 s two-note slur costs ~3 s on the linear bore and ~45 s with the bore's steepening
(`nl=1`, what is played).

## What to bring back

`docs/fable/TUBA_SLURS_FABLE.md`, covering:

- what you found wrong in this handoff;
- the sources on players' lips in slurs;
- the diagnosis;
- the candidate, with every value's source;
- its checks: the hold on the four notes above; D3-F3 and B flat 3-C4 slurred up and down at p,
  mf, f; the slur screen; the tone and the held notes against the players as above.

Also bring a short listening set at -20 LUFS in `reports/brass/tuba2/fable_slurs/listen/`: the
lip slurs D3-F3-D3 and B flat 2-D3-F3-B flat 3, today's player against yours. Say plainly what
was measured, what was not, and what is uncertain.

## The prompt

```
You are working in D:\Claude Code Projects\Tutti-tuba (branch `tuba`; its own .venv, run Python
as .venv/Scripts/python.exe from that folder; `cache` and `real instrument samples` are
junctions into the main folder, never delete through them). Don't touch the main folder
D:\Claude Code Projects\Tutti Physics Based Instruments.

Read docs/fable/HANDOFF_TUBA_SLURS.md and do what it asks: find why the rebuilt tuba's lips hold
a sounding partial while their tension rises 345-855 c past it (so D3 to F3 and B flat 3 to C4
cannot be lip-slurred at p and mf, which a tubist does), what real players' lips do in such a
slur (sources), and prototype the missing physics on held notes and two-note slurs. Follow its
rules exactly: never edit tuba.py, brass.py, lips.py, lip_soft.py, bell.py, radiation.py,
steepen.py, horn_bell.py, horn_embouchure.py or any trumpet_* / horn_* module; new code in
fable_tuba_* files; every take through tuba_player / tuba_horn inside tuba.engine(); pitch and
tone only by tuba_lab's readers; every value with its source; listening files at -20 LUFS. An
engine change is the user's call: prototype it as a wrapper or an opt-in input and say so.
Keep what Fable's lip won on the tone (docs/fable/TUBA_TOP_FABLE.md). Write your answer to
docs/fable/TUBA_SLURS_FABLE.md. Commit nothing.
```
