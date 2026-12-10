# Handoff to Claude Fable 5.2: the double bass's bowed tone, from a god EQ to physics

Written 2026-12-09 by Claude Opus 5.5 at the user's request, for Claude Fable 5.2 working in the
worktree `D:\Claude Code Projects\Tutti-bass` (branch `bass`, Windows, Claude Code; uncommitted work
on the branch is the bass itself). This asks for an **outside opinion and a plan**, not a build.

The double bass is three sessions old. It reuses the violin's engine (FD stiff strings, a modal body,
a ribbon bow with thermal friction) and the cello's player. On one sustained note we can now reach a
tone the user likes, but only with a non-physical EQ applied afterwards. We want to know what physics
gives that tone, and what the scratch the user hears actually is.

Earlier Fable handoffs found their answers by **auditing a value against its source**. The flute's
jet was driven twice as hard as its source (`docs/fable/FLUTE_TONE_FABLE.md`); the cello's wolf was
13 dB too mobile, its bridge 3-4 x too heavy, and its "roughness" was the balance, not the noise
(`docs/fable/CELLO_TONE_FABLE.md`). Look for that kind of answer first.

## The problem, in the user's words

- Session 2: the pizzicato is closest; the bowed tone "still seem[s] off". The Philharmonia bassist's
  legato phrase "has a really rich low end. Our bowed strings still have a nasal quality and not as
  rich of a bass."
- Session 3: both our takes "sound like they have a low pass filter on them. The ref has some really
  nice high frequency energy of rosin on the strings." Match one sustained note first, whatever it
  does to the rest.
- On the matched note with the god EQ (below): "god sounds much closer."
- Today, comparing the thermal law's god take with the friction curve's: "it's subtle, but I think
  the ours_god in the thermal folder sounds best." And: "ours does have a scratchiness that isn't as
  pleasing as the real instrument. It's more leaning towards nails on a chalkboard (slightly)."

## The note, and the tool that matches it

`scripts/strings/bass_note_match.py`. The reference is
`double-bass_A1_phrase_mezzo-forte_arco-legato.mp3` (Philharmonia, in `reference.PHIL`), his E2 at
9.30-10.30 s (it sits 16 c sharp). Ours is E2 on the D string (`STRING = 2`, two semitones up), mf,
seconds 1.0-2.0 of a 2.6 s note. `spectrum()` gives harmonic powers to 10 kHz and the noise between
the harmonics per third octave. NHR (noise over harmonics per band) is body-independent, because the
body filters both alike. `fit_law` refits the radiation law to this note alone. `render` writes:

- `ref_E2`: his note;
- `ours_today`: the defaults;
- `ours_matched`: the sweep's pick, with the radiation fitted to this note;
- `ours_god`: `ours_matched`, then an exact FIR EQ that sets every harmonic to his level
  (interpolated in dB between harmonics). The noise, the motion and the wobble stay ours.

All files are at -20 LUFS, in `reports/strings/bass/note_match/`. The thermal law's takes (the
user's preferred `ours_god`) are in `thermal/`. The top level now holds the friction curve's
(sweep 3, pick 0).

The thermal take the user preferred is sweep 2's pick 0: grain 3 x the violin's `ROSIN_NOISE`, bow
x 1.7 farther from the bridge than today, force x 0.6, the D string's 2 kHz T60 0.6 s. Its god EQ
needed roughly +10 dB at h10-h11 (~850 Hz), +14 dB at h21 (~1.7 kHz), -10 dB at h8, and the deep cuts
at h6, h12, h18 and h24.

## What is established (don't redo)

All of this is in `docs/strings/BASS_PLAN.md` (sessions 1-3); read it.

- **His tone is the fundamental's.** h2 is -16 dB, h4-h9 -26..-44 dB; ours is -8, then -16..-20 dB, a
  sawtooth. His 300-1300 Hz harmonics fall away; ours are the nasal.
- **His bow sits at 1/6 of the string.** Harmonics 6, 12, 18 and 24 are missing (-44, -43, -44,
  -50 dB, with h5 and h7 at -26).
- **The rosin's energy is the grain.** At today's grain (the cello's, 0.25 x the violin's) our NHR is
  10-13 dB under his over 500 Hz-8 kHz. At 2-3 x the violin's, with the bow farther out, it is
  within ~4 dB rms with no bias. The string's 2 kHz loss and the force barely move it. The grain is
  `player.rosin_noise`: a friction fluctuation band-limited to 50-1000 Hz (`ROSIN_BAND_HZ`), one
  stream per contact point (`ROSIN_POINTS`).
- **The thermal friction law fills the bow-node notch.** `scripts/strings/bass_comb_probe.py` puts
  the bow exactly at 1/6, on E2 (D string), with a 5 mm ribbon and no wander. The h6 dip under h5/h7:

  | probe | h6 dip |
  |---|---|
  | thermal ribbon (today's law, g04) | -1.0 dB |
  | thermal, one contact point | -1.0 dB |
  | friction curve, ribbon | -13.0 dB |
  | friction curve, one point | -13.1 dB |
  | body ~rigid (mode masses x 1000) | -1.1 dB |
  | the string's 500 Hz T60 / 5 | -5.9 dB |
  | 5 mm off the node | -2.5 dB |

  The rosin's grain is off in this probe (`natural=False`), so the grain isn't what feeds the node.
  Under the thermal law, a mode with a node at the bow is still fed, and not through the bridge.
  Under the curve, it isn't.
- **Sweep 3 (the curve at 1/6, the 18 mm ribbon):** it scores better on paper. Harmonic shape is
  5.7 dB rms without a refit (the thermal law's best 7.5), 4.7 after one (5.7); NHR is 3.9 (4.3); the
  h6 dip is -5..-7 (thermal +5..-0.5). Some settings multiple-slip. But **the user preferred the
  thermal god by ear** (subtly). The thermal law was the cello's fix for scratch (W03 overheated;
  Galluzzo 2004's slope carried to µ 0.1, "g04"), adopted by ear there.
- **The body:** GBA08's measured bass (2.0 dB rms on its mobility). Statistical high modes come from
  a seeded draw (`BODY_UNIT`). The radiation law (`config/strings/bass/radiation.json`) is fitted
  per note, normalised, to Iowa 2001/2012 and the Philharmonia bassist. A fitted radiation can hide
  a body error; the cello's lesson was exactly that. A0's wall cancellation (`A0_CANCELS`) is a
  take awaiting the ear.
- **The engine is periodic with every noise source off** (inherited from the cello's finding). The
  roughness is the noise sources and the string's response to them.

## The questions

1. **The thermal law and the node modes.** Real strings show Schelleng's missing harmonics. Ours
   don't under the thermal law, even at one contact point. Is that physical (real rosin is
   thermal, and bass rosin is soft and sticky), or an artefact of how `thermal.py` / `engine.py`
   implement it? Examples to check: the temperature kernel's memory, the force's spread over the FD
   grid at the bow, the slip-phase force fluctuating at a period that projects onto node modes,
   the hair's compliance. Find the mechanism, and say whether a sourced change keeps the thermal
   law's smoothness and restores the notch. Woodhouse, Galluzzo and Smith's papers are the
   anchors.
2. **The harmonic shape: string or body?** His fundamental-dominated spectrum could be the bridge
   force (bow place, force, the string's losses, the hair) or the body's radiation. Split it: our
   bridge force against what his radiated note implies through our body. If it is the body, the
   god EQ's fine structure (h8 down, h10-h11 and h21 up) should repeat across his other notes at the
   same frequencies, not the same harmonic numbers. Check that on the Philharmonia bassist's other
   files and Iowa's. We considered inverting the body from many of his notes divided by our bridge
   force; is that sound, and how would you do it without the radiation fit absorbing it?
3. **The scratch's character.** The user hears our rosin noise as slightly "nails on a
   chalkboard", less pleasing than the real bass's, even where the NHR per band matches. What
   differs? Candidates: the noise's spectral shape inside the bands; its timing within each period
   (real rosin noise is pulsed at slip; ours is a band-limited friction fluctuation); its modulation
   rate; its share above 4 kHz (his NHR is +1..+7 dB there); a high-frequency resonance of ours.
   Propose a measure that separates his note from ours the way the ear does, and test it on the
   existing files.
4. **An audit.** Check the bass's values against their sources: `tutti/strings/bass/bass.py`
   (strings, losses, the body, the bridge, the bow: `RIBBON_WIDTH_M` 18 mm, `BOW_HAIRS` 250,
   `HAIR_K_N_M` scaled from the violin's, `THERMAL_FORCE_N` 4.0, `THERMAL_SPEED_M_S` 0.28, the
   force map, `BOW_X_M`), and the thermal constants at a bass's forces and speeds. Look for a
   factor-of-2 error.
5. **Anything else** you would do in our place, in order, with what each step should show.

## What to read first

1. `CLAUDE.md`: the **Hard rules** and **Conventions**, then the Cello and Double bass paragraphs.
2. `docs/strings/BASS_PLAN.md`, all of it.
3. `docs/fable/CELLO_TONE_FABLE.md` and `docs/fable/HANDOFF_CELLO_BOWING_ADOPT.md`: the last outside
   opinion on this engine, and what the cello adopted.
4. `docs/strings/CELLO_PLAN.md`, "The friction law" and "Smoothness" (why g04), and
   `docs/strings/VIOLIN_PLAN.md` VN4 (the ribbon, compliant hair, thermal friction).
5. Code: `tutti/strings/violin/engine.py` (its docstring has the physics), `thermal.py`,
   `player.py` (`rosin_noise`, the bowing), `body.py`, then `tutti/strings/bass/bass.py`. The
   scripts are `scripts/strings/bass_note_match.py`, `bass_comb_probe.py`, `bass_tone.py` and
   `bass_phil_copy.py`.
6. The references: `real instrument samples/` under the main checkout
   (`D:\Claude Code Projects\Tutti Physics Based Instruments`), paths in
   `tutti/strings/bass/reference.py`.

## Constraints

- **Compute:** the bass engine is Rust (`bass.ENGINE = "rust"`). A 2.6 s note takes well under a
  minute. Small process pools (up to ~12) are fine on an idle machine; ask before anything over
  ~30 min.
- **Environment:** this worktree has its own `.venv`. Run `.venv/Scripts/python.exe` with
  `OPENBLAS_NUM_THREADS=1`. Don't run `uv sync` unless a Rust file changed.
- **Don't edit** `tutti/strings/violin/*.py` (the violin's and cello's caches are keyed on them), and
  don't change the bass's defaults. Put study code in `scripts/strings/fable_bass_*.py` and audio in
  `reports/strings/bass/fable/` (with a README). Change values at runtime (monkeypatch, as
  `bass_note_match.simulate` and `bass_comb_probe.run` do). A study that patches a module setting in
  a process pool must set it in every job.
- **The project's hard rules apply** (CLAUDE.md): every value carries a source; anything meant for
  the ear is loudness-matched at -20 LUFS; randomness is seeded; whole notes are judged; the real
  recordings are the anchors, not self-agreement.
- **Don't commit.** Write your answer to `docs/fable/BASS_TONE_FABLE.md`: the answer first, then the
  evidence, then a short "for the session that acts on this" list.
