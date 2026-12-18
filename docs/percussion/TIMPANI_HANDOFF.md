# Timpani handoff: from the coupled modes to the first stroke (2026-12-17)

Read first: docs/percussion/TIMPANI_PLAN.md ("Status", then "The method" and "Steps"),
reports/percussion/timpani/ladder/README.md.

## Where it stands

- Branch `timpani`, worktree `D:/Claude Code Projects/Tutti-timpani` (from main ba47675). Its
  `cache` and `real instrument samples` are junctions into the main folder. The worktree has no venv:
  run main's `.venv` python with `PYTHONPATH` set to the worktree (not `-I`, which drops it):

      PYTHONPATH="D:/Claude Code Projects/Tutti-timpani" \
        "D:/Claude Code Projects/Tutti Physics Based Instruments/.venv/Scripts/python.exe" -m pytest tests/percussion

- **Built (TI0-TI3's frequencies):**
  - `tutti/percussion/membrane.py`: the head's in-vacuo modes per azimuthal order (stiff Mylar,
    pinned rim, mass-normalized).
  - `tutti/percussion/axisym.py`: the air by axisymmetric linear finite elements per order m, a
    DistMesh mesher with thin walls split into two sides, the exact outgoing condition on a sphere
    (spherical Hankel DtN), the far field from the same coefficients.
  - `tutti/percussion/timpani.py`: the config, the kettle (a superellipse holding the measured
    volume), the mesh, the coupled modes (`Order.band` / `refine`: frozen-DtN shift-invert,
    iterated to a complex frequency; Re = pitch, Im = radiation decay; each mode's head amplitudes
    `q` and air pressures `p`).
  - `config/percussion/timpani_kolberg.json`: the replica (Fleischer's large Kolberg drum), every
    value sourced, his measured modes in it.
  - `scripts/percussion/timpani_ladder.py` (his drum), `timpani_rhaouti.py` (Rhaouti's drum).
  - `tests/percussion/test_timpani_air.py` (6 tests, ~25 s): vibrating spheres against the exact
    solution, the head's modes, the vacuum limit, kettle B at A2.
- **Results:** 19.8 c rms from Fleischer's 19 measured modes (his FEM 16.9 c); Rhaouti's drum
  17.2 c rms from its 12 measured modes with the tension fitted to (1,1) as they did (their FEM
  17.3 c). The head is 0.19 mm (sourced; his "0.2 mm" gave 37 c). Radiation decays computed;
  nothing else loses energy yet.
- **Sources** (git-ignored, `cache/percussion/sources/`, text beside each PDF): Fleischer 1/05
  (heads: point mobility, modal analysis, directivity), 1/08 (head, kettle, stand, decays: Abb. 70,
  77; partial levels Abb. 80-82), 2/08 (stroke waterfalls, the partials per kettle); Rhaouti 1999
  (the mallet, the viscoelastic loss, a second drum); Packer, Laird, Webb theses; Rossing 1992 / 2001;
  Bilbao / Torin papers.
- **References** (`real instrument samples/`): `VCSL timpani 2/` (204 strokes, CC0, room, pitches
  unlabelled); `TU Berlin directivity database timpani/` (per-stroke SOFA at D2, third-octave
  directivities, photos; CC BY-NC-SA 4.0; their single-tone "harmonics" sit on a 61.8 Hz grid, not
  the drum's partials).

## The next steps (TIMPANI_PLAN.md TI3-TI5), in order

1. **The head's loss.** Rhaouti's viscoelastic term (decay rate 2 h pi^2 f^2 per partial,
   h = 0.6e-6 s for his Premier Mylar head) added to the coupled modes; fitted inside a physical
   range to Fleischer's measured T60s (re-read them from 1/08 Abb. 70 and 77 yourself: the survey's
   numbers came through a garbled text layer) on several partials and tunings. The radiation T60s are
   in the ladder's README. Kettle A is the one his decays were measured on.
2. **Each mode's response and sound.** The coupled problem is not self-adjoint: the response to a
   force at the strike point needs the left eigenvectors (or the pencil's adjoint), not the right
   ones alone. Each mode's far field (`Sphere.far`) and its nine second-order channels for the room
   (`tutti/rooms/directivity.py`). Extend the band to the modes that matter (Rhaouti: lines above
   700 Hz are ~60 dB down; check that on VCSL's ff strokes before choosing the top).
3. **The mallet** (TI4): Rhaouti's felt, F = K [(d - u + W)+]^alpha with K 1.6e8 N/m^alpha,
   alpha 2.54, effective mass 28 g, 1.4 m/s, a contact patch from his Table I window, struck 10-12 cm
   from the rim (Fleischer: a hand's width). Solved implicitly per step against the modes (VST
   Experiments' `varimu/drums/membrane.py` / `drum.py` are the pattern: D:/Claude Code
   Projects/VST Experiments). Check its contact time (2-7 ms) and the acceleration against his
   Fig. 11; the head's point mobility against Fleischer 1/05 ch. 5.
4. **Tension modulation**: one shared tension (Berger's average) through the modes' stiffness; the
   glide measured on VCSL's ff strokes (no published timpani glide was found).
5. **The first listening set** (TI5): single strokes at E2 / A2 / D3, pp / mf / ff, at a listening
   point, beside VCSL strokes of the nearest pitch, all at -20 LUFS (the hard rules). Screen them
   first (spectra and decays per partial against Fleischer's Abb. 80-82 and VCSL, sound power against
   Weinzierl 2018's 58 / 108 dB, `tutti/rooms/levels.py`). Then the user listens.

## Watch out for

- `Order.band` records candidates that never settle (`unsettled`): a frozen DtN admits spurious
  outer-air solutions. Fine; a real mode that fails to settle would be a bug.
- Mode labels come from the largest head amplitude; near-degenerate pairs ((2,2) / (0,3)) can swap.
- DistMesh takes 20-60 s for the kettle (5 mm to 3 mm at the walls); results converge to 0.1-0.2 %
  between those. Cache meshes if the loop calls them often.
- Never present a fitted value as data: the radius (0.365 m) and the kettle's profile are
  provisional; the thickness was chosen between two sourced values by the ladder.

## Paste-ready prompt

```
We're continuing the timpani in the worktree D:/Claude Code Projects/Tutti-timpani (branch
`timpani`). Enter it with EnterWorktree(path="D:/Claude Code Projects/Tutti-timpani"). Read
docs/percussion/TIMPANI_HANDOFF.md, then docs/percussion/TIMPANI_PLAN.md ("Status") and
reports/percussion/timpani/ladder/README.md. The coupled modes are done and checked against two
measured drums (Fleischer's Kolberg 19.8 c rms, Rhaouti's Premier 17.2 c). Take it to the first
stroke I can hear, in the handoff's order: the head's loss fitted to Fleischer's measured T60s
(start from Rhaouti's viscoelastic h), each mode's response at the strike point (left
eigenvectors) and its far field, Rhaouti's felt mallet with tension modulation, then a first
listening set (E2 / A2 / D3 at pp / mf / ff beside VCSL strokes, -20 LUFS, screened first).
Physics first, every value sourced, each mechanism checked against a measurement before it goes
live. Run with main's .venv python and PYTHONPATH set to the worktree.
```
