# Harp: the remaining differences in tone (handoff, 2026-12-05)

The harp is on `pedal-harp` (worktree `D:\Claude Code Projects\Tutti-pedal-harp`, not merged).
Read, in order:
1. the top Status of `docs/strings/HARP_PLAN.md`;
2. `reports/strings/harp/timbre/README.md` (the tone, measured; the pluck adopted);
3. `reports/strings/harp/loud/README.md` (the loud window, the default);
4. `reports/strings/harp/reference/README.md` (the reference analysis and its "Your calls").

## Where it stands

- **The loud window is the default** (5a83e8c). After the finger's release the string runs
  alone for up to 2 s, with the air's quadratic drag (C_D 1.5, provisional: a cylinder in
  oscillatory flow, 1.2-2) and the tension's rise (Kirchhoff-Carrier). Then it goes back into the
  coupled harp. `tutti/strings/harp/loud.py`; `perform(loud=None)` is the linear harp.
- **The pluck was adopted by ear** (the user, 2026-12-05: "0.47 and 5 mm sounds the best, let's
  go with this"):
  - `finger.POSITION_POINTS = ((2, 0.33), (9, 0.47), (27, 0.47), (34, 0.43))`: the references'
    combs say 0.40-0.48;
  - `finger.TIP_POINTS = ((10, 1 mm), (14, 5 mm))`: the fingertip's rounded end.
- **The user's verdict: "it's getting closer but not quite there."** Their words for the
  difference, before the pluck change: ours is "a guitar string plucked near the nut, twangy,
  nasal", where the real harp is "plucked in the middle, resonant, soft, rounder, an 'oooo'".
- **Stale:**
  - the model's reference renders (`cache/harp/reference/model/`, deleted);
  - `reports/strings/harp/reference/atlas/model.json`;
  - the model columns of `timbre.json` and `spectra.json`.

  They predate the loud window and the new pluck. Re-measure first (step 0).

## Step 0: re-measure the adopted model against the references (no model change)

The harp's renders differ at -40 dB with the BLAS thread count. Always render with
`OPENBLAS_NUM_THREADS=2`, so every render can be compared with every other.

```sh
cd "D:/Claude Code Projects/Tutti-pedal-harp"
PY="D:/Claude Code Projects/Tutti Physics Based Instruments/.venv/Scripts/python.exe"
export PYTHONPATH="D:/Claude Code Projects/Tutti-pedal-harp" OPENBLAS_NUM_THREADS=2
"$PY" scripts/strings/harp_reference_render.py        # 141 notes, ~35 s each idle: ~80 min; resumable
"$PY" scripts/strings/harp_reference_atlas.py model   # the model through the same analyser
"$PY" scripts/strings/harp_reference_spectra.py       # onset balance, beta, H(f)
"$PY" scripts/strings/harp_timbre.py                  # split, centroid, even-odd, roll-off
"$PY" scripts/strings/harp_reference_figures.py
```

- Run the render in the background and check that the machine is idle. Other sessions render
  too, so estimate the run's time from the first notes.
- Then write a short table in a new `reports/strings/harp/tone/README.md`, per register (upper,
  upper-middle, middle, low middle, wound) and dynamic, model against TU Berlin / RWC / VCSL:
  - the 0.8-3 kHz share at the onset;
  - the centroid over time;
  - even-odd;
  - the roll-off;
  - partials 1-3 against time;
  - beta read back.
- The table says which of the differences below are still there and how big they are. Rank
  them by size times audibility, then go down the list.

## The remaining differences known now (numbers from before the adoption: re-check them in step 0)

1. **The wound strings (35-46) are too bright: the centroid is ~2x real at every dynamic.**
   - Numbers: 513 Hz against 241-300 Hz at f; the 0.8-3 kHz share 23 % against 0.1-0.9 %.
   - It is not the pluck. The depth pass found E1's brightness in the body under strings 41-45;
     the string's force is clean (`reports/strings/harp/depth/README.md`).
   - Candidates: the axial (longitudinal) phantoms (eta_e is a guess); the board's modes under
     41-45; the radiation there.
   - Probe first: render E1 / C2 with the axial springs off, then with the body's damping raised
     under 41-45. A minute each; that shows which lever has the authority.
2. **The low middle (strings 28-33): partial 1 is ~15 dB strong at T1 / A0, and the late decay
   is too fast.**
   - The late decay: 0.8 /s against the references' 0.16-0.33 /s. Le Carrou 2009 measured the
     slow polarization on this Camac at 0.15 /s; the model gives 0.64.
   - Levers: the polarization split's pin (the depth pass's open call 3); HP2's rib / holes ladder
     (doubling the ribs gave ~8 dB in the reference analysis's authority probe).
   - The low middle's plucking position (refs 0.20-0.27 on all three harps, model ~0.45) is not
     judged by ear. The fit is least sure there, because partial 1 is weak.
3. **The 5 mm fingertip end against Chadefaux on string 30.**
   - At p / mf the release leaves Chadefaux 2012's measured window: kinetic share 0.63 / 0.50 and
     angle 65 / 52 deg, against 0.36 / 42 deg with 1 mm. f stays inside (0.38 / 43). The position
     is not the cause.
   - Three tests xfail (strict) in `tests/strings/test_harp_finger.py` (`TIP_5MM`).
   - Candidate: an end radius that grows with the press, as the pulp flattens: small at p, about
     5 mm at f. Sources to find: fingertip contact mechanics (e.g. Serina et al. 1997 and Pawluk &
     Howe 1999 on the pulp's contact area against force); tag provisional values.
   - Trade-off: the ear preferred 5 mm on A#3 at p as well. Bring both renders (a growing end
     against a fixed 5 mm) to the user.
4. **The gut is ~2x stiffer than the config.** The references' inharmonicity B is 1.6-2.4x the
   model's on the gut strings and 1.0x on the wound ones (`reports/strings/harp/loud/README.md`).
   - B = EI k^2 / T. A stiffer gut raises the upper partials' pitch and shortens their decays
     (the loss laws use E).
   - Sources: Lynch-Aird & Woodhouse on gut's E (the config cites them).
   - It changes every gut note: options and numbers first, the user's call.
5. **The f pluck amplitude grows from the upper middle down.** The glide is right in the treble
   and 3-8x short below, so the real f plucks there are bigger (and the gut stiffer, item 4).
   - Lever: the finger's f displacement per register (Chadefaux gives string 30 only).
   - It interacts with item 4: do 4 first.
6. **The upper-middle decays slightly fast at p** (2-4 dB by 0.5-1 s; the loud README).
7. **The onset balance in the treble and the T1 / A0 radiation** (the reference analysis's
   open items).
8. **Older open calls:** the wound strings' air law (the depth pass's call 1, option b: no
   (d+0.2)); HP2's options B / D.

## Method

- **Probe authority first.** One or two strings, a minute's render, before any build. The shell
  took a day and moved the partials 1 dB. A cheap probe would have said so.
- **Measure, then listen.** Every candidate goes through `harp_timbre.py`'s measures against TU
  Berlin (anechoic, microphone 2: the fair reference), RWC and VCSL. Then a listening set:
  - -28 LUFS, each excerpt loudness-matched;
  - per string and dynamic: the model, the candidates, TU Berlin, RWC.

  `harp_tone_candidates.py` and `harp_tone_listen.py` are the pattern to copy.
- **Replicate, then relax.** Sources where they exist (Le Carrou on this Camac, Chadefaux on its
  players, Lynch-Aird on gut). Fits only inside physical ranges, and judged on several measures,
  not one.
- **The user describes the sound in words.** Translate the words into a measure (as "plucked near
  the nut" became the comb and the roll-off) and show the measure before and after.

## Rules (the user's, unchanged)

- Work in the worktree `D:\Claude Code Projects\Tutti-pedal-harp` only. Don't touch the main
  checkout (another session's uncommitted work).
- Python: `"D:/Claude Code Projects/Tutti Physics Based Instruments/.venv/Scripts/python.exe"`
  with `PYTHONPATH="D:/Claude Code Projects/Tutti-pedal-harp"`, and no `-I`.
  `OPENBLAS_NUM_THREADS=2` for renders that are compared.
- Sources are in the main checkout's `cache/sources/harp/` and `real instrument samples/`. TU
  Berlin's full anechoic set is in `cache/sources/harp/references/tu_berlin_2017/`.
- Git: one simple command per call (the shell guard refuses compound commands that mention git).
  End commit messages with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Write patch scripts with the Write tool, not heredocs, and use
  `write_text(encoding="utf-8", newline="\n")`.
- Never run `ruff --fix` / `ruff format` on a `$VAR` list: name the files.
- Every value carries a source: the paper, `web: <url>`, `design: ...` or `provisional: ...`.
- **Options before model changes.** Anything that changes every note (the gut's E, the body)
  comes to the user as options with numbers. The ear decides; a fix heard as better becomes the
  default, and the worse renders are deleted.
- Run targeted tests only: `tests/strings/test_harp_*.py`, for the files touched.
- Ask before Rust ports and downloads.
- Flag diminishing returns. Timebox a side problem, and report progress unprompted.

## Paste-ready prompt

```
Continue the Tutti concert pedal harp in the worktree D:\Claude Code Projects\Tutti-pedal-harp
(branch pedal-harp, not merged). Read docs/strings/HARP_TONE_HANDOFF.md first, then the top Status
of docs/strings/HARP_PLAN.md and reports/strings/harp/timbre/README.md.

The state: the loud window (air drag + tension rise) is the default, and I adopted the pluck at
0.47 of the string with a 5 mm fingertip end by ear. It's getting closer to the real harp but not
quite there: ours still leans "guitar-like, nasal" where the real harp is "round, soft, an oo".

The task: iron out the remaining differences in tone. Step 0: re-render the model's reference
notes with OPENBLAS_NUM_THREADS=2 (in the background, on an idle machine) and re-measure them
against TU Berlin / RWC / VCSL with the same analyser (atlas, spectra, timbre). Rank what is still
different per register and dynamic. Then work down the list (the wound strings' brightness, the
low middle's partial 1 and late decay, the fingertip end against Chadefaux at p, the gut's
stiffness, the f pluck amplitude). For each: a cheap authority probe first, then candidates
measured against the references, then a loudness-matched listening set at -28 LUFS for my ear.
Anything that changes every note comes to me as options with numbers. Follow the handoff's rules.
Write reports/strings/harp/tone/README.md with "Your calls".
```
