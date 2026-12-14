# The oboe's deep reed: where it stands (2026-12-14)

**Since 2026-12-14 this is the project's oboe** (the user on K. 314: "it's now better than the original
oboe ... replace the original oboe"; LEDGER O-182). `oboe_design.main_oboe()` is the earlier oboe: its tube
design, chart and fingers are used here, and the earlier studies play it.
The record is [docs/woodwind/double_reed/](../../../../docs/woodwind/double_reed/README.md) (LEDGER O-157 to
O-182, OPEN A13, NEXT_STEPS "2026-12-14"); the plan is
[docs/woodwind/OBOE_DEEP_REED_PLAN.md](../../../../docs/woodwind/OBOE_DEEP_REED_PLAN.md).

## The state in one paragraph

The oboe's blades as a shell with two lips and a viscous lip pad (the bassoon's deep reed at the oboe's
scale) play every note A#3-C6 with **one reed** and a practised embouchure per note. A first pass (maps, a
refitted tube, a phrase player, K. 314) was heard as worse than today's oboe and is falsified (`live/`,
`mozart/`: kept as the record, not to build on). The restart is one note at a time: D4 passed the ear ("a lot
closer to the original, and it's better than the old oboe"; then "d4 does sound better, but the softest note
beats"), D4-A4 joined passed it too ("All of these sound better than todays oboe in tone, danamics, and
general behavior around attack, slur,etc."), and the whole range A#3-C6 is played in phrases (`range1/`;
the user after it: "that sounds good, let's continue"). Since then the player was worked on (O-178 to O-180):
each note at its band's true middle, practised arrivals for leaps down, the fingers before the tongue, a
quieter accent on the half-hole notes, and louder loud ends from looser lips and more breath. The steps and
the octave slurs of the first register hold; **leaps down into the low register land about 9 times in 10 and
that is where the gestures stop**.

**Listen:** K. 314's passages on this player (O-181, heard and adopted):
[reports/woodwind/mozart_k314/](../../mozart_k314/README.md). The whole range:
[note/phrase/range3/](note/phrase/range3/README.txt) (before those changes:
[note/phrase/range1/](note/phrase/range1/README.txt); heard and passed:
[note/phrase/listen1/](note/phrase/listen1/README.txt)).

## The reed and the tube that are current

| what | value | source |
| --- | --- | --- |
| the blade | fitted to Almeida 2007's bare reed (E 25.6 GPa, tip 0.359 mm) | O-157 |
| the lips | 5 mm from the tip | provisional: model knowledge (a dial) |
| the lip's pad | 2-10 mm from the tip, 3.5e4 Pa s/m (a quarter of Gazengel 2007's lip damping) | design: chosen (O-172) |
| air at the reed's top | 0.05 cm³ beyond the channel's own 0.127 cm³ | design: optimized (O-173) |
| the loop | 8 substeps, `QS_HZ` 1.4e4 | O-171 (4 substeps ring up with the pad this far back) |
| a tongued start | the breath 50 % higher behind the tongue, let down over 60 ms; 25 % on C#5, D5, D#5 | design: chosen (O-171; the notes are subcritical), design: practised (O-180) |
| a note's point | the true middle of its band of whole notes above silence, per lip force 1.7-3.0 N; breath to 10 kPa | design: chosen (O-178, O-180); provisional: model knowledge (Fuks & Sundberg 1996: oboists blow about 3-12 kPa) |
| a leap's arrival | `note/gesture/practice_dn-e1.json`: a slur down a fourth or more lands by the note's practised gesture; a tongued leap down has the fingers 20 ms ahead of the tongue; C6 from below a brush of the tongue | design: practised (O-178; counts over draws) |
| the tube | `tubes/dn-e1.json`: `dn-b2` (the main oboe's 50 variables refitted to this reed's played pitch, the second resonances kept as sharp as the main tube's; the tube heard on D4-A4) with its 37 hole variables moved so each note is in tune at its band's middle | design: optimized (O-174, O-176) |

In code: `oboe_shell_tune.NOTE_SETUP` (the reed), `--tube dn-e1`, the maps `n7` (`n6` with looser lips and more breath).

**The tube's rule:** the bore and the bell are the tone. A refit that moved them (`dn-d1`) made D4 8 dB
brighter at 1.8-2 kHz; with the holes alone D4's harmonics are the heard tube's. Tune with
`oboe_shell_phrase.py retune --free holes` and check a heard note's harmonics after.

## The numbers

- **The survey** (every note, 6 lip forces x 6 breaths, `tune_dn-b.json`): 27 of 27 notes sound on the main
  tube; on `dn-b2` 9.6 c rms, 24 within 15 c (E4's band falls between the survey's breaths there: its fine map
  has it). Width on `dn-b2`: A#3-E4 2-4 whole notes of 36 (D#4, F4 8), F#4-C6 10-19.
- **D4 alone** (O-173, main tube): one in-tune line from soft to loud, 17.4 dB (14.6 dB with the steady soft
  point); harmonics' distance to the Iowa oboist 3.3 / 4.6 / 5.0 dB soft / medium / loud (today's oboe 5.1 / 6.2
  / 4.6; the Philharmonia oboist 8.2 / 8.0 / 8.4).
- **The whole range** (O-176, O-177, `dn-e1`): every note has a line of 8.0-13.9 dB (median 11.9), 26 of 27
  within 15 c at the band's middle (rms 6.9 c). 49 takes: 393 of 403 notes on pitch; the first register 214 of
  216. Mean distance to the Iowa oboist over 80 note x dynamic cells 7.9 dB (today's oboe 8.9, the Philharmonia
  oboist 8.6); A#3-C5 8.0 against today's 9.7, C#5-C6 7.8 against 7.8. Level range in the levels files: median
  10.0 dB (today's 5.9, the Iowa oboist's 14.4).
- **After the gestures and the loud end** (O-178 to O-180, `range3/`, maps `n7`): a line of 10.5-18.0 dB per
  note (median 15.4); 52 takes: 427 of 447 notes on pitch (12 of the misses are pitch alone at 15-18 c, 8 died
  or squeaked after a leap); the levels files span a median 12.9 dB; tone 8.0 dB from the Iowa oboist. Counted
  on short takes over draws (`note/gesture/`): tongued low notes 120 of 120 in phrases; leaps down into
  A#3-G#4 slurred 88 % (plain: about half), tongued 92 % (75 %); the half-hole notes' tongued start 60 of 60.
- **D4-A4 joined** (O-175, `dn-b2`; heard): a line per note of 10.1-13.4 dB within 15 c; 12 takes, 78 of 79 notes on
  pitch; levels even inside a phrase; mean distance to the Iowa oboist 8.1 dB (today's oboe 9.0, the Philharmonia
  oboist 8.9); the level range in the same files 8.5-11.3 dB (today's oboe 4.8-7.0; Iowa 13.0-18.4).

## Known faults

- A#3-E4's band between silence and the octave is 0.25-1.75 kPa of breath wide; no refit inside the design's
  bounds widened it. Stepwise phrases there lose no note, slurred or tongued.
- **Leaps down of a fourth or more into A#3-G#4 land about 9 times in 10** (slurred 88 %, tongued 92 %), and
  several arrivals from the octave pass through 0.05-0.16 s of the octave. At its playing point a low note
  also has silence as a stable state; the gestures tried (O-178) stop there.
- D5 from silence starts with 0.09 s of dirt; soft C#5 / D5 from silence take 0.24-0.28 s. G5 slurred down
  from C6 has 0.13 s of dirt; C6 does not land slurred from E5.
- F#4 is 13-18 c sharp at soft and medium; the loud ends run 10-15 c flat.
- Descending slurs carry a small tick (the closing hole's).
- A#3: 10.5 dB of range, its soft end 14 c sharp and no softer than -17 dB (the bell's note).
- The top above 7.5 kHz is over the Iowa oboist's; medium and loud notes are steadier than a player's.
- No staccato, vibrato or player's unsteadiness yet; nothing above C6.

## Commands

```sh
# a note's references (Iowa, Philharmonia, today's oboe), once
uv run python scripts/woodwind/oboe_shell_note.py refs --note D4
# a note's map on the current reed and tube (11 x 21: ~1.5 min on 8 cores)
uv run python scripts/woodwind/oboe_shell_note.py grid --note D4 --out n6 --tube dn-e1 --pads 2 --pad-c 3.5e4 \
    --pad-len 8 --accent 0.5 --extra '{"lump_m3": 5e-8, "var": {"substeps": 8}, "noise": 1.0}' \
    --forces 2.0 2.1 2.2 2.3 2.4 2.5 2.6 2.7 2.8 2.9 3.0 --breaths 2000 2250 ... 7000
# the lines and the listening set (a take ~50 x real time on one core)
uv run python scripts/woodwind/oboe_shell_phrase.py lines --map n6
uv run python scripts/woodwind/oboe_shell_phrase.py listen --tube dn-e1 --map n6 --out range1 \
    --names low first break second octaves_push two_octaves_push levels:all
# the tube's holes refitted to the maps (the bore and the bell held)
uv run python scripts/woodwind/oboe_shell_phrase.py retune --tube dn-b2 --map n4 --name dn-e1 --free holes
# the survey of every note, and a refit (a round ~6 min)
uv run python scripts/woodwind/oboe_shell_tune.py played --homes note --tube dn-b2
uv run python scripts/woodwind/oboe_shell_tune.py tune --homes note --name dn-b --iters 2 --harm2-min 40
```

## What is where

- `note/<note>/`: the single-note work. `refs.json`; maps `g*` (D4), `n1` (6 x 6, main tube), `n2` (main tube),
  `n3` (`dn-a2`), `n4` (`dn-b2`), `n5` (`dn-d1`, discarded), `n6` (`dn-e1`, current); D4's listening sets `listen/`, `listen2/`, `listen3/` (heard).
- `note/phrase/range1/`: the current listening set (the whole range). `listen1/`: D4-A4, heard and passed.
  `draws_tongued/`: two tongued phrases drawn four times. `try_main/`: the same phrases on the main tube before
  the refit (37 of 37 notes, E4 soft). `draws_G4/`: the re-attack that failed, drawn four times.
- `tubes/`: `dn-*` belong to the current reed (`dn-a*`: second resonances pulled to 0, G4 narrowed; `dn-b2`:
  heard on D4-A4; `dn-c*`: the octave resonance limited, no change; `dn-d1`: all variables free, D4 brighter,
  discarded; `dn-e1`: holes only, current). `ds-*` belong to the first pass.
- `live/`, `mozart/`, `map*.json`, `full*`, `lines*`, `place1.json`, `chrom1.json`, `tune_ds-*.json`: the first
  pass (O-160 to O-169); its maps below 8 substeps were kick-started (O-165).
