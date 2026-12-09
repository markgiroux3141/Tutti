# Cello: the articulations, a handoff (2026-12-08)

The cello's bowed tone is done for now. The user, on `reports/strings/cello/body/listen/
_4_draw10_raw` (2026-12-08): "I think that's it. sounds amazing." Next is the cellist's
articulations, built the way the violin's were: tremolo, trills, staccato / martelé / accents,
double stops and chords, harmonics, sul ponticello / tasto, the mute, spiccato / ricochet, and the
rest below.

Read first:
- [CELLO_PLAN.md](CELLO_PLAN.md) "Status", then "The body and its radiation";
- [VIOLIN_PLAN.md](VIOLIN_PLAN.md), from "Articulations from notation" (line ~900) to "Spiccato's
  landing" (~1550); each section has what was measured, the reference, the fit and the known misses;
- [VIOLIN_HANDOFF.md](VIOLIN_HANDOFF.md) "Rules learned here".

## Where things are

- **Branch and checks.** Branch `cello`, worktree `D:/Claude Code Projects/Tutti-cello`, last commit
  39d1b82, unmerged (merging is the user's call). 36 of 36 tests pass:
  - `tests/strings/test_cello.py` (27);
  - `tests/strings/test_bowed_rust.py` (9).
- **How the cello plays.** The cello is the violin's engine and player, set up for the cellist by
  `cello.playing()`. That context manager swaps `cello.PROFILE` onto `player` and
  `cello.VIOLIN_PROFILE` onto `violin`.
  - `cello.perform(events, seconds, seed, **kw)` passes `**kw` through to the violin's `perform`. So
    the violin's articulation arguments may already run on the cello untuned:
    - `tremolo=`, `trills=`, `articulations=` (staccato, martelé, accents);
    - `chords=`;
    - `pizz=`, `lh_pizz=`;
    - the score's marks: `pont`, `tasto`, `flaut`, `spicc`, `ric`, `mart`, `.`, `>`.
  - **No articulation has been tried on the cello yet.**
- **Engine.** Rust (`cello.ENGINE = "rust"`, 13x faster than the Python reference).
- **Tone cache.** It is keyed on the AST of `tutti/strings/violin/*.py`, so any code edit there
  re-renders the tone set (161 notes, ~10-15 min).

### What the violin built, and the constants the cello would inherit

All of these live in `tutti/strings/violin/player.py` unless noted. Each was measured on the
Philharmonia violinist, then built, then checked. The section names are VIOLIN_PLAN.md's.

- **Bowed tremolo** ("Bowed tremolo", "The tremolo's darker tone")
  - Code: `bowed_tremolo`; `TREMOLO_RATE` ~13 a second by velocity; `TREMOLO_LAW` "speed";
    `TREMOLO_FORCE` x 3.
  - The violin's fit: the violinist's 11-14.4 strokes a second (Moelants 2004).
  - Known miss: the real tremolo is darker than its ordinary note; the model's is not.
- **Trills**
  - Code: `trills=`, `TRILL_RATE` 12.7, `choose_trill`.
  - The violin's fit: 11.9-16.4 notes a second (median 12.9), changes 30 ms.
- **Staccato, martelé, accents, portato / louré** ("Staccato, martelé and accents", "Staccato's
  shoulder", "Portato as a louré")
  - Code: `STACCATO_SHARE`, `MARTELE_*`, `ACCENT_BITE`.
  - The violin's fit: one figure each, on the violinist's repeated notes.
- **Double stops and chords** ("Double stops and chords", "Double stops' leftovers", "Chords' bow
  distance")
  - Code: `chord_places`, `JUST_CENTS`, `CHORD_FORCE` 1.65, `ROLL_S`, `CHORD_GUIDED`, and a fifth
    contact slot.
  - No reference set has double stops, so the check was physics and practice: every voice in
    Helmholtz.
- **Natural and artificial harmonics** ("Harmonics")
  - Code: `HARMONIC_*`, `HARMONIC_MAX_N` 6, the touch at 1 N s/m.
  - Judged by `philharmonia.harmonicity`, not by the slip count.
- **Sul ponticello, sul tasto, flautando** ("Sul ponticello, sul tasto, flautando")
  - Code: `PONT_X_M` 8 mm with `PONT_FORCE` x 2; `TASTO_X_M` 62 mm; `FLAUT_*` (provisional).
  - All of these are the violin's distances.
- **The mute** ("The mute")
  - Code: `violin.MUTE_*`, a 1.3 g mass on a 1.1 kHz clip, fitted through the violin's body.
- **Spiccato and ricochet** ("Off-the-string strokes" and its follow-ups)
  - Code:
    - the bounce: `bounce_contact`;
    - the bow: `BOW_MASS_KG` 0.060, `BOW_J_KG_M2`, `BOW_BALANCE_M` 0.19, `HAIR_TENSION_N`;
    - the strokes: `SPICC_*`, `RICOCHET_HAIR_M` 0.45.
  - **Every one of these is a violin bow's.** The cello's bow is heavier (~80 g) and shorter, with
    a lower bounce; take its figures from sources.
  - Sautillé is spiccato at its own rate and is not built separately.
- **Bariolage** ("The three-string bariolage", "The bariolage's D-string bass")
- **Pizzicato, both hands; the pull-off** ("Pizzicato's and the after-ring's leftovers")
  - The cello's pluck is already fitted (`PIZZ_X_M`, `PIZZ_FORCE`), but on the old body.
  - Measured since the body changed: the open strings are 10-16 dB darker than the real cellists'
    above 2.5 kHz. The refit is pending, and the user hasn't heard
    `reports/strings/cello/pizz/listen/` yet.
- **Slides and portamento** ("Expressive slides", "Slides from the score")
- **Not built on the violin.** The full inventory is in
  [VIOLIN_HANDOFF.md](VIOLIN_HANDOFF.md) "Articulations not built":
  - col legno, battuto and tratto;
  - snap (Bartók) pizzicato;
  - pizzicato glissando and tremolo; quasi-guitar pizzicato;
  - harmonic glissando, and a notated arco glissando;
  - au talon / punta d'arco;
  - per-note vibrato and mute marks.

  Whatever is built for the cello serves the violin too (one player): build it instrument-neutral,
  and check it on the violin.

Code to reuse:
- Measures in `tutti/strings/violin/philharmonia.py`: `tremolo`, `trill`, `articulated`, `spectrum`,
  `interharmonic`, `harmonicity`, `pitch_hz`, `stroke_envelope`, `thirds`.
- Scripts:
  - `scripts/strings/violin_articulations.py` (`mocap`, `reference`, `notes`, `colour`);
  - `scripts/strings/violin_timbre.py`;
  - `scripts/strings/violin_spiccato.py`.
- Tests: `tests/strings/test_violin_{articulations,chords,spiccato,timbre}.py`.

**`philharmonia.DIR` is hard-wired to the violin's folder.** Make it instrument-aware without
changing a violin output: the violin's tests and its measured numbers must stay bit for bit.

### The cello's references

- **The Philharmonia cellist** (one player). The files are in `real instrument samples/Philharmonia
  strings/Strings.zip`, under `Strings/cello/`.
  - The earlier session extracted only arco-normal and non-vibrato (765 files) to `.../Philharmonia
    strings/cello/`. Extract the rest beside them; it stays untracked.
  - Files per technique:

    | Technique | Files |
    |---|---|
    | arco-sul-ponticello | 1 (C2, a phrase, ff; "41" was a miscount: the filter matched "ponti*cello*" in the violin's names) |
    | arco-col-legno-battuto | 18 |
    | arco-harmonic | 16 |
    | arco-major-trill | 13 |
    | arco-minor-trill | 10 |
    | arco-staccato | 10 |
    | arco-spiccato | 10 |
    | arco-legato | 10 |
    | arco-detache | 9 |
    | molto-vibrato | 9 |
    | arco-tremolo (phrases) | 6 |
    | arco-au-talon | 3 |
    | con-sord | 2 |
    | arco-sul-tasto | 2 |
    | pizz-normal (phrases) | 2 |
    | snap-pizz | 1 |
    | arco-glissando | 1 |
    | arco-col-legno-tratto | 1 |

  - No martelé, and no separate natural / artificial harmonic sets.
  - Some sets are thin (con sordino 2, sul tasto 2, tremolo 6). Say so wherever a fit rests on
    them, and fall back on the violinist's ratios (as ratios, with that source named) or on papers.
- **Iowa MIS cello** (`real instrument samples/Iowa MIS cello`, 41 arco files by string and
  dynamic; `Iowa MIS cello pizz`).
  - **Iowa is the bright outlier** at 1.5-3 kHz against Philharmonia and URMP. Compare an
    articulation with the same player's ordinary note, never Iowa's tone with ours.
- **URMP** (`URMP_strings`): cello stems of real phrases, for checking whole phrases.
- **Cello-specific papers.** Use them where they exist (for example Guettler and Askenfelt on
  spiccato). The violin's sources are in VIOLIN_PLAN.md.

### What the cello adds that the violin didn't have

- **The cellist's fingering**
  - Extensions are built (`cello.finger_of`, `TETRA`).
  - **Thumb position is not modelled** (CELLO_PLAN.md "Open" 6). Artificial harmonics on the cello
    (the thumb stops, the third finger touches a fourth above) and high double stops need it.
  - It is a prerequisite: build it first, inside this plan, when an articulation needs it.
- **Double stops**
  - A wider string spacing and a flatter bridge.
  - Each voice's force should follow its own string's impedance (the bariolage lesson).
  - The wolf (F3, 175 Hz, the eliminator on) inside a double stop.
- **The bow:** mass, balance, hair length and tension for spiccato and ricochet.
- **The mute:** a cello mute's mass on the cello's bridge (1093 Hz, Q 2.11; `cello.BRIDGE_*`).
- **Sul ponticello and sul tasto distances** scale with the string length. Fit them to the
  Philharmonia cellist (1 / 2 phrases).
- **Col legno**
  - Battuto: the stick strikes. A contact model like the pluck's or the bounce's.
  - Tratto: the stick bowed. A low-friction contact.
  - New on both instruments.
- **Tremolo and trill rates.** The cellist's are probably a little slower. Measure them; don't
  assume the violin's.

## Rules (from this project's sessions)

- **Measure the reference first, then build, then check.**
  - Every new value carries its source: a paper, `web: <url>`, `design: optimized (...)`, or
    `provisional: model knowledge (...)`.
  - A cello-specific value goes in `cello.PROFILE` (or `cello.VIOLIN_PROFILE`) with its source
    comment, never by editing the violin's default.
- **The violin must not move.**
  - Run `tests/strings/test_violin_{articulations,chords,spiccato,timbre}.py` and
    `test_violin_pizz.py` before every commit.
  - Run the full suite only at the end, or overnight.
- **Steer by the pitch held after the start,** and by no flip or break inside a note, not by the
  time to Helmholtz. That measure ranked the user's ear backwards three times.
  - Slip counts are blind to scratch: screen the texture with `scripts/strings/cello_texture.py`.
  - For harmonics, `harmonicity` is the measure; the slip count can't judge them.
- **Check against more than one recording** before calling one "reality". Iowa misled the
  radiation fit until Philharmonia and URMP were checked.
- **Listening files**
  - Invented phrases that isolate the articulation, plus the cellist's real file beside them.
  - -20 LUFS, dry, seed 7.
  - Under `reports/strings/cello/articulations/<kind>/listen/`, with a README per folder that says
    what to listen for.
- **Hearing a fix**
  - A fix heard as better becomes the default; delete the worse renders.
  - The user's settings are not gospel: change one when a measure says so, and say why.
  - Changes that move the tone (and so invalidate renders) are the user's call: bring sourced
    options with numbers.
- **The worktree's environment**
  - Use its own `.venv`: `PYTHONPATH=. .venv/Scripts/python.exe`. Never the main checkout's.
  - The worktree guard refuses compound shell commands that contain `git`. Run git alone; write
    patch scripts and commit messages with Write into the scratchpad.
  - `encoding="utf-8"`, `newline="\n"` in patch scripts.
- **Ruff**
  - Clean on the files touched: I001, B023, B905.
  - E501 is widespread in the repo, so don't reformat old files.
- **Never merge** (the user's call). Commit at the user's request, ending with the Co-Authored-By
  line.

## The work, in order

1. **Setup**
   - Extract the cellist's articulation files.
   - Make `philharmonia` and the articulation scripts take the instrument; the violin's numbers stay
     unchanged.
   - Then run every violin articulation through `cello.playing()` as it stands, and record what
     works out of the box and what breaks or sounds wrong. That is the baseline table.
2. **From notation:** tremolo, trills, staccato, martelé, accents, portato / louré. Measure the
   cellist's rates, envelopes and tremolo colour first.
3. **Double stops and chords**
   - Held pairs in Helmholtz on every string pair.
   - The wolf inside a double stop.
   - Each voice's force by its string's impedance.
   - A rolled three- and four-note chord.
   - An invented phrase in sixths and thirds.
4. **Colour:**
   - harmonics (natural first; artificial needs the thumb);
   - sul ponticello, sul tasto, flautando;
   - the mute.
5. **Off the string:** spiccato, sautillé, ricochet, on the cello bow's measured or sourced figures.
6. **Plucked:**
   - refit the pizzicato on the new body (pending, see above);
   - snap pizzicato;
   - left-hand pizzicato.
7. **New on both instruments** (VIOLIN_HANDOFF.md "Articulations not built"):
   - first the cheap notation marks: per-note vibrato, the mute mid-piece, a notated glissando;
   - then col legno (battuto and tratto) and snap pizzicato: new contacts, a sourced plan first;
   - then the pizzicato glissando and tremolo.

   Check each one on the violin as well.
8. **The thumb position,** whenever step 4 or a high double stop needs it (a prerequisite, not a
   reason to wait).

At the end of every session:
- a CELLO_PLAN.md section per articulation (the numbers, what was ruled out, the known misses) and
  the "Status" section;
- the CLAUDE.md cello entry;
- the listening folders the user should hear next.

## Paste-ready prompt

```text
We're continuing the cello in the worktree D:/Claude Code Projects/Tutti-cello (branch cello,
unmerged, never merge: my call). The bowed tone is done; I said of the last render "sounds
amazing". Now build out the cello's articulations the way the violin's were built: tremolo,
trills, staccato / martelé / accents / portato, double stops and chords, harmonics, sul
ponticello / sul tasto / flautando, the mute, spiccato / sautillé / ricochet, pizzicato (snap,
left hand, and the pending refit), col legno, glissando.

Read docs/strings/CELLO_ARTICULATIONS_HANDOFF.md first, then the docs it names: CELLO_PLAN.md
Status, the violin's articulation sections in VIOLIN_PLAN.md, VIOLIN_HANDOFF.md's rules. Work in
the handoff's order. Start with step 1 (the Philharmonia cellist's articulation files extracted,
the measures made instrument-aware without moving the violin, and a baseline of every violin
articulation played through cello.playing() as is), then work down the list. Measure the
cellist first, build, check against the reference; cello values go in cello.PROFILE with
sources; the violin's tests stay green. Bring me listening folders (invented phrases beside the
real cellist, -20 LUFS) as each group is done, and ask me before changes that move the tone.
Use the worktree's own .venv.
```
