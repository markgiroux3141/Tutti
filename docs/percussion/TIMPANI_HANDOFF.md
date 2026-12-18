# Timpani handoff: from the coupled modes to the first stroke (2026-12-17)

**2026-12-18, the attack's top** (reports/percussion/timpani/top/README.md, TIMPANI_PLAN.md
"Status"):
- **Where:** the top was lost in the force pulse (Rhaouti's elastic felt ends smoothly).
- **The felt:** Stulov's hysteretic felt, fitted to his measured Fig. 11 (whose force ends on a
  kink), with a patch growing from a point, puts 1.5-6 kHz near VCSL and TU Berlin's at pp and mf.
- **The set:** the second listening set (`top/listen/`, `_felt` against the heard `_before` and
  VCSL, -27.8 LUFS) **was heard (2026-12-18), kept, not adopted:** "this sound is still very off, especially in our loud dynamic. There's sounds like a very loud strike at ff and ours sounds like it's barely tapping it. The sound in the reference sounds like it has something to do with the material of the drum skin maybe."
  `stroke.Mallet()` stays Rhaouti's. **Next: the outside opinion,
  docs/fable/HANDOFF_TIMPANI_FF.md** (the user's call); the "If adopted" below waits on it.
- **If adopted:**
  - the new contact becomes `Mallet`'s default and `timpani_first.py`'s velocities move
    (`top/set.json`);
  - the felt's values (outside the piano felt's sourced ranges) go into the config with their
    "design: fitted" tags.
- **Open:** ff at A2 / D3 7-25 dB short on top; 6-12 kHz short (k_top 600 / m); then items 2-4
  below.
- **Run times:**
  - `timpani_top.py felt`: ~25 min on 12 workers;
  - `screen`: ~10 min for 4 contacts;
  - `render`: ~15 min;
  - the modes are cached again for E2 / A2 / D3 and Rhaouti's drum.

**Done 2026-12-18** (TIMPANI_PLAN.md "Status"): steps 1-5 below are built and the first listening
set is in reports/percussion/timpani/first/. **The user on it (2026-12-18): "pitch and decay seem
ok, but the sound is still very off ... almost no top end and it sounds a bit like someone tapping
their knuckles on a large drum filled with water."** Keep that set (heard) as the "before" of the
next one. What it left, in the order it matters by the screen and the ear:

1. **The attack's top.** Above 1.5 kHz the strokes are nearly empty (VCSL's ff has lines at -39 to
   -51 dB re the principal; ours -80 to -150). Rhaouti's contact leaves out the felt's hysteresis,
   the stick, and the patch growing from a point; the fixed 3.6 cm window averages away
   wavelengths under ~5 cm. Candidates, cheapest first: a Hertzian patch radius growing with the
   compression (Rhaouti's own ink spots are the full-contact size), Stulov's hysteretic felt
   (sourced for piano hammers), the stick as a beam. Check each against Rhaouti's measured
   acceleration (Fig. 11: 655 m/s^2, 7 ms) before the ear.
2. **The fifth 3-5 dB weak** against Fleischer 1/08 Abb. 18 (one stroke, one microphone); D3's
   (0,1) 12-13 dB weak at the strike point against 1/05 Abb. 38.
3. **The beating** of split partials (a non-uniform tension; Rhaouti 1999 Fig. 13-14): VCSL has it,
   ours can't (axisymmetric).
4. The rest of TI5 (directivity against Fleischer 1/05 and TU Berlin, the nine room channels),
   then TI6 (the set).

Run times: a tuning's modes 7-9 min to build, then cached (`cache/percussion/modes/`, keyed on
`stroke.py`'s, `timpani.py`'s, `membrane.py`'s and `axisym.py`'s sources: **the format pass at the
commit moved the key, so the first run rebuilds**, ~25 min for E2 / A2 / D3); a 6 s stroke
20-30 s. Edits to `stroke.py` above "# --- the stroke ---" move the key again; the mallet and the
stroke loop below it don't.

Where the top is lost, to check first (cheap, no rebuild): the force pulse's own spectrum (the
contact is 6-16 ms, smooth; Rhaouti's alpha 2.54 starts it at zero slope) against the window's
spatial filter (`stroke.Window`: a 3.6 cm patch) against the high modes' loss (eta 0.6e-6: T60
~0.15 s at 2 kHz). Which of the three removes most above 1.5 kHz decides the order of the fixes.
Useful scratch measures (reproduce them in a script): the 3 s spectrum's strongest line per band re
the strongest under 700 Hz (Rhaouti's measured drum: ~-60 dB above 700 Hz; VCSL ff 1.5-3 kHz
-39 to -51), and the first 60 ms's energy above 2 kHz (`analysis.attack_top`).

## Paste-ready prompt (the next session)

```
We're continuing the timpani in the worktree D:/Claude Code Projects/Tutti-timpani (branch
`timpani`). Enter it with EnterWorktree(path="D:/Claude Code Projects/Tutti-timpani"). Read
docs/percussion/TIMPANI_HANDOFF.md (its top section first), docs/percussion/TIMPANI_PLAN.md
("Status") and reports/percussion/timpani/first/README.md, then mallet/ and response/'s READMEs.
The first listening set is heard: pitch and decay are OK, but "almost no top end and it sounds a
bit like someone tapping their knuckles on a large drum filled with water" (VCSL's strokes beside
ours in first/listen/). Close that gap with physics: first find where the top above 1.5 kHz is
lost (the force pulse, the strike window's spatial filter, the high modes' loss), then the
contact (a patch growing from a point, the felt's hysteresis, the stick), each checked against
Rhaouti's measured stroke (Fig. 11: 655 m/s^2, 7 ms contact) and the top's measured levels before
it goes into a stroke. Then a new listening set beside the heard one (keep it), one loudness for
the set, screened first. Every value sourced; run with main's .venv python and PYTHONPATH set to
the worktree.
```

The original handoff follows.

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

## Paste-ready prompt (the session before, done)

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
