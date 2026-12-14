# Handoff: the bowed strings heard from every side (after DM0-DM2)

Written 2026-12-14 at the end of the session that built DM0-DM2 of
docs/strings/VIOLIN_DIRECTIVITY_PLAN.md for the violin. Read that plan's Status and
reports/strings/violin/directivity/README.md (the fit, the checks, the gaps) first.

## Where it stands

- Worktree `D:\Claude Code Projects\Tutti-directivity`, branch `directivity` (off main 6edeba7),
  committed. Its own `.venv` (built with `uv sync --extra digitize`): main's folder is on
  `reeds-carryover`, which lacks the strings' Rust. **Its `cache` is a junction to main's cache**
  (keys are code hashes, so sharing is safe); unlink it with `cmd /c rmdir cache` before removing
  the worktree.
- Built: `tutti/strings/violin/directivity.py` (leans per mode, closed form toward any direction,
  the four channels W X Y Z from a take's bridge force through the engine's own body step, the
  player's hold), `config/strings/violin/directivity.json` (the fitted law), the digitized
  Weinreich Fig. 4 and Bissinger Fig. 7, `scripts/strings/violin_directivity.py`
  (`screen` / `fit` / `save`), `scripts/strings/violin_directivity_listen.py`, 7 tests in
  `tests/strings/test_violin_directivity.py`.
- **The user's ear (2026-12-14): "directional pair sounds good".** The directional violin is
  approved to go on with; the user asked to continue the violin, then the other strings, then the
  Rust port.

## What to do next, in order

1. **DM3, the violin's takes keep their directions.** Takes save the bridge force (`bridge_n`, 96
   kHz) beside `radiated`, so any take can be heard from any side afterwards. Find where takes are
   written (the composer app's take cache, `violin_ensemble.py`, `player_spec.take` callers) and add
   the force there; mono `radiated` stays the reference direction, so no existing render changes.
   Add a helper that turns a saved take into a direction / a pair (the listen script's code).
   Left out so far: takes with a vertical force at the bridge (col legno battuto, snap pizzicato:
   `Body.bv` needs its force saved too) and the mute (`channels(mute=...)` exists, untested on a
   take).
2. **DM4, four violins** (the user's original test): the same part, four players, four units
   (each its own leans: `leans(modes, unit)`), each facing its own way, against the same four
   all-round. Free field at one spaced pair first (the pair is what the user approved); the room
   waits for the room engine's port (ORCHESTRA_REPO_PLAN.md OS3-OS4, DM5). Ensemble takes are
   13-16 x real time: render only on an idle machine (CLAUDE.md, the violin's ensembles).
3. **Optional, the user's call: second order** (nine channels) if the pair or DM4 sounds too
   smooth: real directivity above ~2 kHz changes over finer angles than first order can.
4. **The viola, the cello, the double bass** (plan DM6). Same code, their own law:
   - each instrument's modes and areas: `viola` (Maestre 2013's body, `viola.body`), `cello`
     (Wofford-fitted body, `cello.body`), `bass` (GBA08's body, `bass.body`); check each builds
     its body with `body.direct_state_space` (then `channels` works unchanged) or with
     `state_space` (the bridge's own states: generalize `channels` / `mode_responses`);
   - f_t scales inversely with the body's size (violin 800 Hz, Weinreich's 7 cm "radius"): a
     source for each body's dimension; the onset and rho_inf start from the violin's;
   - references: **TU Berlin has viola, cello and double bass** (third octaves and single notes,
     played: `cache/sources/bowed_strings/viola/data_tub_directivities/2_Directivities.zip`, the
     reader and the convention are in `violin_directivity.py`); each needs its hold from
     `0_Documentation_Musical_Instruments.pdf` (in `cache/sources/harp/references/tu_berlin_2017/`)
     — the cello and bass stand on the floor, their top facing the audience; Pätynen & Lokki 2010
     is on disk (`cache/sources/bowed_strings/shared/`); Meyer 1972 (JASA 51, 1994) is the classic
     per-band source for all four and is not fetched (a walled one goes to the user);
   - Bissinger's D is the violin's only: fit beta to TU Berlin's own D instead (it includes the
     player: say so), keep the spreads' check where a source exists;
   - the module lives in `tutti/strings/violin/` and imports `violin`; generalize it to take the
     instrument module (never edit `tutti/strings/violin/*.py` engine files for the viola:
     VIOLA_PLAN's rule; a new file is fine) and give each instrument its
     `config/strings/<instrument>/directivity.json`.
5. **The Rust port** (the user asked for it after the instruments; the rules: Rust is the source of
   truth, Python the reference with an agreement test; CLAUDE.md, memory "Rust is the source of
   truth"). The natural form: the body step in `crates/tutti-strings` gives four output rows
   (W X Y Z) instead of one, the leans computed in Python into the spec (or ported with the
   `rng` stream: PCG64 is already matched in the strings' port). Never edit `crates/` while a Rust
   batch runs (StaleBuild). Bit for bit is not required; agreement to round-off is expected
   since the channels are linear in the same body step.

## Gotchas met this session

- The worktree session's guard refuses compound commands that mention git or loop: keep Bash
  calls simple.
- The first take in a fresh worktree builds caches (~3 min for a 1 s take); later ~1 min a phrase.
- TU Berlin's `radiation.centers` are acoustic centres, the band frequencies are
  `radiation.bands.center_frequencies`; their elevation in Table 1 is the polar angle from up.
- Weinreich's and Bissinger's PDFs are scans: digitized from pixels (the trace PNG is the check).
- Wavs are git-ignored; the listening set re-renders in ~1 min from the cached bridge force.
