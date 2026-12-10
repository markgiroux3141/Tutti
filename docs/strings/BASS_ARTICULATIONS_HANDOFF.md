# Double bass: the articulations, a handoff (2026-12-10)

**Status (2026-12-10, end): the first pass of every articulation is done; see BASS_PLAN.md
"Articulations, step 1-2" to "Gaps heard by the user" for the results and the parked gaps.**

The bass's bowed tone has a stopping point. The user, on
`reports/strings/bass/fable/ode11_7_no_extra_force_hair_absorbs_more` (2026-12-10): it "seemed to
get rid of some of the crunch but kept the attack fast, we should adopt it".
Next is the bassist's full set of articulations, built the way the cello's and the violin's were:
each one run as inherited, measured against the Philharmonia bassist, fitted for the bass, heard.

The paste-ready prompt is at the end.

## Read first

- `CLAUDE.md`: the hard rules, the gotchas, the double bass's entry.
- [BASS_PLAN.md](BASS_PLAN.md): the references, the build, "Open".
- [../fable/BASS_TONE_FABLE.md](../fable/BASS_TONE_FABLE.md), rounds 11 down to 8 (newest
  first): the user's picks, what the notes' start is and what does not fix it.
- [CELLO_ARTICULATIONS_HANDOFF.md](CELLO_ARTICULATIONS_HANDOFF.md) and
  [CELLO_ARTICULATIONS_HANDOFF_2.md](CELLO_ARTICULATIONS_HANDOFF_2.md): the same job on the cello,
  its order and its sources.
- [CELLO_PLAN.md](CELLO_PLAN.md), "Articulations: setup and baseline" to "Part 1's remaining
  marks": per articulation what was measured, the fit and the misses.
- [VIOLIN_HANDOFF.md](VIOLIN_HANDOFF.md) "Articulations (inventory ...)" and "Rules learned here";
  [VIOLIN_PLAN.md](VIOLIN_PLAN.md) "Articulations, the cello's pass carried over" (session 25: the
  same carry-over, cello to violin).

## Where things are

- **Branch and worktree.** Branch `bass`, worktree `D:/Claude Code Projects/Tutti-bass`, committed
  2026-12-10, unmerged (merging is the user's call). The branch starts from main at 63ddd8a, so it
  has the cello's sessions 8-9 and the violin's session 25: every articulation both built is in
  the player the bass uses. The worktree has its own `.venv` (`.venv/Scripts/python.exe`,
  `OPENBLAS_NUM_THREADS=1`).
- **How the bass plays.** `tutti/strings/bass/bass.py`: the violin's engine and the cello's player
  through `bass.playing()`, which swaps `bass.PROFILE` onto `player` (the cello's `PROFILE` with
  the bass's own entries over it) and `bass.VIOLIN_PROFILE` onto `violin`.
  `bass.perform_plan(events, seconds, seed, natural, vibrato, **kw)` passes `**kw` to the violin's
  `perform`, so `tremolo=`, `trills=`, `articulations=`, `chords=`, `pizz=`, `lh_pizz=`, `snap=`,
  `battuto=`, `tratto=`, `hgliss=`, `gliss=`, `strokes=` already run. **No articulation has been
  run on the bass.** The first pizzicato is the only one fitted (against Iowa, BASS_PLAN.md).
- **Engine.** Rust (`bass.ENGINE = "rust"`). The struck bow (`engine.StruckBow`) and the snap's
  fingerboard contact are Python only.
- **Tests.** `tests/strings/test_bass.py` (5), `tests/strings/test_bowed_rust.py` (15, with the
  bounce's and the bow's inertia's agreement), `tests/strings/test_violin_bounce.py`.
- **Caches.** The violin's and the cello's tone caches are keyed on the syntax trees of
  `tutti/strings/violin/*.py`: any edit to `player.py` or `engine.py` re-renders them (10-15 min
  each). Batch such edits. The violin's and the cello's outputs must stay bit for bit: a new
  behaviour is a profile entry that defaults to what they do now.

## Step 0: the user's picks are not defaults yet

**Done 2026-12-10** (BASS_PLAN.md "Step 0"): the picks are the bass's defaults, `ode11_7` proven
sample for sample. The two EQs below are retired too: the radiation was refitted so the body
carries the approved tone (BASS_PLAN.md "The radiation refit"; the user: no EQ masking the
instrument), so listening files are the bass as it is, -20 LUFS, no plate.

The tone work ran under "don't change the bass's defaults": every setting the user chose is
patched at run time by `scripts/strings/fable_bass_phrase.py` (`play`, `DEFAULTS`, `PICK8`).
CLAUDE.md's convention is that a fix heard as better becomes the default, so the articulations
should be built on the bass the user approved. Confirm with the user, then fold in (each with its
source line; values and the user's words are in BASS_TONE_FABLE.md):

| pick | where it is now | the user |
|---|---|---|
| the rosin's own grip (no `mu_s` 1.4), no second polarization | already the default | round 8 |
| the bow's sound as a tick made by sliding: the grain x 5, 4-16 kHz, growing with the sliding speed (`TICK_REAL`) | `play`'s `rosin`, `band`, `slip_v`, `slip_exp` | round 6 |
| the hair carrying waves, Q 2 (`fable_bass_phrase.hair_waves`; design: by ear) | `play`'s `hair_waves` | Q 5 "less distorted, we should go with it" (round 9), then Q 2 with `ode11_7` (round 11) |
| the bow's inertia, 0.6 kg in a hand of 300 N/m (`engine.Hand`) | `play`'s `hand` | `notes9_3`: "most of the notes seem pretty in control" (round 10) |
| the bowing: `CHANGE_ACCEL` 7.6, `CROSS_SPEED` 0.5, no extra force at the bow change (`LEGATO_BITE` 1), the first note off at 4 m/s^2 | `play`'s `profile` | rounds 3, 7, 10; `ode11_7` (round 11) |
| the left hand stopping an open string the bow has left (`fable_bass_phrase.damp_open`, press 0.4) | the study only; as a rule it belongs in `player.py`, off for the violin and the cello until checked there | `ode10_6` "sounded the best" (round 10) |

The whole pick as one job is `fable_bass_attack.py`'s set `ode11`, take
`ode11_7_no_extra_force_hair_absorbs_more` (the slurs, dynamics and vibrato are the Ode's, not
defaults).

Two things the approved takes passed through are **not** the instrument: the three basses' curve
(`fable_bass_stutter.shared_curve`) and an EQ test onto the bassist's balance
(`fable_bass_attack.ODE_TRIM_DB`, `trim`). Whether they become a refit of the radiation is the
user's call; until then the articulations' listening files go through the same two, so they are
heard on the tone the user approved. No plate (the user, round 6).

After folding: `ode11_7` re-rendered from the defaults must match the approved take by samples
(`soundfile.read`), and `tests/strings/test_bass.py` re-checked (its open strings must stay in
Helmholtz and in tune).

## The references

- **The Philharmonia bassist** (one player, mp3), already extracted to the main checkout's
  `real instrument samples/Philharmonia strings/double bass/` (852 files; a worktree reaches it
  through `bass/reference.py`). Files per technique:

  | Technique | Files |
  |---|---|
  | arco-normal | 764 |
  | pizz-normal | 15 |
  | arco-col-legno-battuto | 10 |
  | arco-detache, arco-legato, arco-martele, arco-portato, arco-spiccato, arco-tenuto | 6 each |
  | arco-staccato, natural-harmonic | 4 each |
  | arco-tremolo, arco-au-talon | 3 each |
  | con-sord, pizz-tremolo | 2 each |
  | arco-sul-tasto, arco-sul-ponticello, arco-major-trill, arco-glissando, arco-col-legno-tratto, snap-pizz, pizz-glissando, molto-vibrato, non-vibrato | 1 each |

  One file is one player on one day: fit the rule it shows, never the take.
- **Iowa MIS**, two basses (2001, 2012): arco and pizzicato at pp / mf / ff, no articulations.
- **`tutti/strings/violin/philharmonia.py`** takes an `instrument`, but for the bass it is not
  ready: `folder("double-bass")` looks for a folder named `double-bass` (on disk it is
  `double bass`; the files are `double-bass_*.mp3`), and `ANALYSIS` has no entry (the cello's
  windows are sized for C2; the bass's E1 at 41 Hz needs longer ones, the C extension's C1
  longer still). Fix both without changing a violin or cello number.

## The inventory

What the bass inherits is the cello's value unless `bass.PROFILE` overrides it.

| Articulation | his files | inherited now | to do for the bass |
|---|---|---|---|
| legato, détaché, tenuto, portato | 6 each | the cello's bowing with the bass's picks | measure his four against ours; portato is the louré |
| staccato | 4 | the stop 0.15 s, `REST_TURN_ATTACK` | refit the stop and the tail (the bass's strings ring longer) |
| martelé, accents | 6 | the violin's martelé (it multiple-slips on the cello: known) | fit; expect the low strings' start to limit it |
| spiccato, sautillé | 6 | the landing 0.26-0.45 m; the bow 140 g with the cello's balance and inertia scaled (provisional) | the German bow's real figures (mass, balance, inertia, hair tension) from sources, then the bounce rate and the landing |
| ricochet | none | the cello's (8 a second) | check it bounces at all on the heavier bow; no reference |
| tremolo | 3 | the cellist's rate and force | fit his rate and force |
| trills | 1 | `TRILL_RATE` 14 | fit; Simandl's hand reaches a tone at most |
| natural harmonics | 4 | the touch, `HARMONIC_MAX_N` 6 | check they speak (judge by `philharmonia.harmonicity` with windows sized for the bass) |
| artificial harmonics | none | the cello's (the thumb) | rare on the bass; build only if a piece asks |
| sul tasto, sul ponticello | 1 each | 0.20 m and 8 mm (provisional scalings) | fit to his files |
| con sordino | 2 | **the cello's mute** (2 g at 2.8 kHz, fitted through the cello's body) | a bass mute's mass and frequency from sources, fitted through the bass's body (`cello_mute.py` is the method); Mahler 1 iii |
| col legno battuto | 10 | the place 0.11 m; **the struck bow is the cello's 80 g beam** | the 140 g bow as the struck beam (`struck_bow.py`), the body's vertical answer for the bass (`Body.bv` / `cv`), fitted to his 10 files |
| col legno tratto | 1 | the cello's wood and rosin mix | fit to his file |
| pizzicato | 15 (+ Iowa) | fitted to Iowa on session 1's body | refit (BASS_PLAN.md "Open"); his 15 files for the colour |
| snap pizzicato | 1 | the violin's fingerboard contact (Python only) | fit level and slap; the bass's is the loudest of the family |
| pizzicato tremolo, glissando | 2, 1 | the cello's | check |
| glissando | 1 | the slide's time per semitone (the cellist's / violinist's) | fit to his file |
| molto / non vibrato | 1 each | the cellists' rules on M25's rate and width | M25's abstract says "19 cents wide": the whole swing or each side is undecided (`ode10_4` against `ode10_5` by ear, or the paper) |
| au talon | 3 | measured on the violin as an attack, not built | measure; build only if it is a colour here |
| double stops, chords | none | the cello's (voices pure to the open string) | rare in orchestral parts (open fifths and fourths, usually divisi): check two open-string pairs |

Also open from BASS_PLAN.md and needed by repertoire: the C extension (DB3; the engine carries
one finger a string, so the gate needs a second contact or a reshaped string).

## The order

1. **Step 0** above, then the reference fixes in `philharmonia.py`.
2. **Baseline.** Every articulation as inherited through the bass, one table against his files
   (`scripts/strings/cello_articulations.py` is the pattern; write `bass_articulations.py`).
   Whole notes are judged on audio (level, time to speak, the odd share, the texture between the
   harmonics), not on slip counts, on several seeds.
3. **On the string**: legato / détaché / tenuto / portato, staccato, martelé, accents, tremolo,
   trills. The D and G strings first, then down.
4. **Colours**: sul tasto, sul ponticello, harmonics, the mute.
5. **Off the string**: the bow's real figures, spiccato, then ricochet.
6. **Plucked**: the pizzicato's refit, snap, pizzicato tremolo and glissando.
7. **Col legno**: battuto on the 140 g bow, tratto.
8. **The rest**: glissando, vibrato marks, au talon, double stops, the C extension.

Each step ends with listening files (invented phrases that isolate the articulation, -20 LUFS,
the reference beside ours, a README) under `reports/strings/bass/articulations/<name>/`, and a
section in BASS_PLAN.md with the numbers, what was ruled out and the misses.

## What will go wrong

- **Short notes on the low strings.** The bass's notes from rest settle in about 15 periods of
  several slips a period (300-600 ms at 1-4 kHz on the E and A strings; the bassist's 100 ms). No
  bow gesture, force / acceleration cell, damping at the bow or friction law fixed it
  (BASS_TONE_FABLE.md rounds 8-9). A 100 ms spiccato or staccato note on the E string ends before
  that. The D and G strings settle in 90-130 ms at a bow change with the pick, 20-30 ms inside a slur. Expect
  staccato, martelé and spiccato to be good from the D string up and limited below; say so with
  numbers per string instead of tuning the low strings' strokes to hide it. The untried next step
  on the start itself is in round 9 "For the user's call" (the same measure on the cello's open
  C, then walking the values from cello to bass).
- **The bow change's force** (round 11): with the hair's waves at Q 5, taking the extra force off
  left the tune's top A (a new bow landing on a new string) 5-7 dB weak on two seeds of three; at
  Q 2 it is whole on four of four. The two go together: don't change one without the other, and
  check several seeds.
- **F#2 is 6 dB over its neighbours, A2 3 dB under** at even bowing (round 10): the body's. A
  dynamics check on those notes reads the body, not the articulation.
- **A study that patches module settings in a process pool must set them in every job.**
- **Steer by the pitch held after the start and by audio against the reference**; the slip
  counter was blind to scratch on the cello and to late notes on the bass.
- **The violin's and cello's caches** (above): batch edits to `tutti/strings/violin/*.py`.
- A take is minutes, not seconds: measure a rate before calling a run quick. Pools of up to 12.

## Rules for the session

- CLAUDE.md's hard rules: every value carries its source (a paper, `web: <url>`,
  `design: ...`, `provisional: model knowledge (...)`); replicate, then relax; check against a
  real reference before calling a mechanism done; `rng(seed, name)`; -20 LUFS; players learn
  rules, not recordings; an engine change keeps its Python reference and an agreement test.
- The player is shared: whatever is built serves the violin and the cello too. Build it
  instrument-neutral, off for them by default, and leave their numbers bit for bit.
- No plate on listening files. No commit and no merge without the user's word.
- A fix heard as better becomes the default; delete the worse renders.

## At the end of every session

- BASS_PLAN.md: a section per item with numbers, what was ruled out, the Status.
- CLAUDE.md's double bass entry and the memory note `bass-build`.
- Listening files with their paths and what to listen for.
- This file's inventory rewritten to what remains, and a paste-ready prompt for the next session.

## The prompt

```text
Work in the worktree D:\Claude Code Projects\Tutti-bass (branch bass, Windows). Use its own .venv
(.venv/Scripts/python.exe, OPENBLAS_NUM_THREADS=1).

Task: build out the double bass's full set of articulations, the way the cello's and the violin's
were built, each fitted for the bass against the Philharmonia bassist's recordings.

Start by reading, in this order: CLAUDE.md (hard rules, gotchas, the double bass entry),
docs/strings/BASS_ARTICULATIONS_HANDOFF.md (the plan: follow it), docs/strings/BASS_PLAN.md,
docs/fable/BASS_TONE_FABLE.md rounds 11 to 8, then the cello's and violin's articulation records
the handoff lists.

Do it in the handoff's order:
0. Step 0 first: my bowed-tone picks are still run-time patches in scripts/strings/fable_bass_*.py.
   Show me the list from the handoff, and once I confirm, make them the bass's defaults and prove
   the approved take (ode11_7) still renders the same.
1. Make tutti/strings/violin/philharmonia.py work for the bass (folder name, analysis windows for
   E1) without changing any violin or cello number.
2. Baseline: every articulation as inherited, one table against the bassist's files.
3. Then fit them group by group (on the string, colours, off the string, plucked, col legno, the
   rest), the D and G strings first. Where the bass needs its own hardware, build it from sources:
   the German bow's real figures, a bass mute, the 140 g bow as the struck beam, the C extension.

Rules:
- Every value carries a source. Judge notes on audio against the reference on several seeds, not
  on slip counts.
- The player is shared with the violin and the cello: new behaviour is off for them by default and
  their outputs stay bit for bit. Batch edits to tutti/strings/violin/*.py (they re-render caches).
- Short strokes on the E and A strings are limited by the notes' slow start (handoff, "What will
  go wrong"): report it per string with numbers, don't tune around it.
- Each group ends with listening files for me (invented phrases, -20 LUFS, the reference beside
  ours, through the same two EQs as the approved take, no plate) under
  reports/strings/bass/articulations/, a README, and a section in BASS_PLAN.md.
- Don't commit or merge until I say. Tell me what to listen for after each group and go on with
  the next while I listen.
```
