# Handoff: the timpano's ff sounds like a tap

Written 2026-12-18 in the timpani worktree (branch `timpani`, at a6f385c). The user heard the
second listening set (`reports/percussion/timpani/top/listen/`) and said:

> "this sound is still very off, especially in our loud dynamic. There's sounds like a very loud
> strike at ff and ours sounds like it's barely tapping it. The sound in the reference sounds like
> it has something to do with the material of the drum skin maybe. Perhaps ours is too
> simplified?"

Find why with sources, prototype the missing physics on single strokes, and bring it back for the
user's ear. **The user decides whether this handoff is run.**

## Where to work, and what not to touch

- **Where to work.** Work in `D:\Claude Code Projects\Tutti-timpani`. It has no `.venv` of its own.
  - Run Python as `"D:/Claude Code Projects/Tutti Physics Based Instruments/.venv/Scripts/python.exe"`,
    with `PYTHONPATH` set to the worktree.
  - `cache` and `real instrument samples` are junctions into the main folder: never delete
    through them.
  - Don't touch the main folder.
- **What not to edit.** The modes are cached under a key made from the source of `timpani.py`,
  `membrane.py`, `axisym.py`, and `stroke.py` above the line `# --- the stroke ---`.
  - Don't edit those parts. Rebuilding the modes for E2, A2, D3 and Rhaouti's drum takes about
    25 min.
  - The mallet and the stroke loop below that line are free to change, as opt-in fields: with
    them off, the default stroke must stay sample for sample the heard one
    (`tests/percussion/test_timpani_stroke.py`).
- **Where new code and results go.**
  - New code goes in `scripts/percussion/fable_timpani_*.py` and, if it is a model, in
    `tutti/percussion/fable_*.py`.
  - Reports go in `reports/percussion/timpani/fable_ff/`.
- **Keep the heard sets** `first/listen/` and `top/listen/`.
- **Every value carries a source**: a paper, `web: <url>`, `design: fitted (...)`, or
  `provisional: model knowledge (...)`.
  - The project's sources are in `cache/percussion/sources/`, with text copies.
  - Papers behind a bot wall: ask the user to fetch them, each URL alone in a code block.
- **Don't download TU Berlin's anechoic recordings** (~71 GB for all instruments) without the
  user's word. Their timpani part alone may be smaller: say what it would take.
- **Listening files** are at one loudness for the whole set, through `timpani_first._write_set`.
- JSON and text are written with `encoding="utf-8"`, `newline="\n"`.

## The drum as it stands

It is a replica of Fleischer's large Kolberg timpano: docs/percussion/TIMPANI_PLAN.md, with its
"Status" and "The method".

**The head and the air:**
- **The head:** 0.19 mm Mylar (E 3.7 GPa, nu 0.38; DuPont's figures), with bending stiffness and a
  pinned rim.
- **The coupled band:** the head and the air inside and outside are solved together per
  azimuthal order, up to about 800 Hz. These are the axisymmetric finite-element coupled modes in
  `axisym.py` and `timpani.py`. Against Fleischer's 19 measured modes they are 19.8 c rms.
- **The high modes:** about 5900 head modes above that band, up to k = 600 / m (about 7 / 10 / 13
  kHz at E2 / A2 / D3).
  - Each is an ideal membrane shape with the air's mass on both sides, radiated by Rayleigh.
  - No radiation damping.
  - They ring linearly.

**The loss:**
- Rhaouti's viscoelastic head loss: each mode decays at 2 eta pi^2 f^2, with eta 0.6e-6 s fitted on
  the low partials.
- A per-partial stand-in for the stand's loss (design: fitted).

**The tension:**
- Berger's average: one shared tension from the head's mean stretch, acting on the coupled modes
  only.
- It gives the strokes a glide of 1-5 c.

**The mallet** (`stroke.Mallet`):
- Rhaouti 1999's mallet: 28 g on a felt with F = K u^2.54, struck at 1.4 m/s, 10 cm from the rim.
- The felt's compression is read against the head averaged over his 3.6 cm window.
- Two opt-in fields came from the last session (reports/percussion/timpani/top/README.md). Both
  are heard in `top/listen/` `_felt` and are not adopted.
  - **Stulov's hysteretic felt.** Fitted to his measured Fig. 11, which is at one velocity only,
    1.4 m/s. The fit is alpha 3.5, eps 0.79, tau 18 ms. Alpha sits at the top of piano hammers'
    range, and tau is far slower than piano felt's.
  - **A Hertz patch growing from a point.** It spreads the force over the head.

**The listener and the dynamics:**
- The listener is 3 m away, 60 deg off the axis, opposite the strike.
- The dynamics are velocities set by sound power on Weinzierl 2018's timpani: 58 dB at pp, 108
  dB at ff.
  - With the felt: pp 0.121, mf 1.4, ff 4.83 m/s.

## The problem, measured

### 1. Over 3 s, E2's ff top already matches the references

The bands re 0-700 Hz (`top/README.md` section 3) put ours near VCSL and TU Berlin's anechoic D2:
- E2 ff, 1.5-3 / 3-6 kHz: ours -14 / -39 dB, VCSL -13 / -21, TU Berlin -17 / -34.
- At A2 and D3, ff is 7-25 dB short.

Yet the user hears all of them as a tap. So the gap is in what the 3 s spectrum averages away.

### 2. Our strokes barely brighten from pp to ff

`scripts/percussion/timpani_ff_gap.py shape` writes `ff_gap/shape.json`. Each file is read from its
onset; the first 50 ms's bands are given in dB re that window's own 0-700 Hz.

| 3-6 kHz / 6-12 kHz | pp | mf | ff | pp -> ff |
|---|---|---|---|---|
| E2 VCSL | -60 / -61 | -49 / -60 | -19 / -34 | **+41 / +28** |
| E2 ours (`_felt`) | -56 / -74 | -58 / -80 | -35 / -63 | +21 / +11 |
| A2 VCSL | -55 / -57 | -61 / -67 | -28 / -45 | **+28 / +13** |
| A2 ours | -54 / -73 | -54 / -76 | -37 / -77 | +17 / -4 |
| D3 VCSL | -64 / -66 | -46 / -61 | -24 / -42 | **+40 / +24** |
| D3 ours | -48 / -64 | -58 / -78 | -52 / -80 | **-4 / -15** |

- At pp and mf ours is 1-16 dB from VCSL in 3-6 kHz, either side. At ff it is 9-28 dB short
  in 3-6 kHz and 29-38 dB short in 6-12 kHz.
- At D3 our ff is darker than our pp.
- At equal loudness the dynamic is heard in this change, and ours hardly has it.

### 3. Ours is front-loaded

The level in the first 10 ms, in dB re 0.3-1 s:

| | pp | mf | ff |
|---|---|---|---|
| D3 ours | +28 | +23 | +24 |
| D3 VCSL | -1 | +15 | +17 |
| E2 ours | +2 | +7 | +15 |
| E2 VCSL | -16 | -22 | +21 |

- Our early energy is mostly under 700 Hz, which may be the "drum filled with water".
- Check the onset reading: VCSL is a room recording, and its first 10 ms may be read late.

### 4. The head goes deep under the mallet at ff, and our head is linear there

`timpani_ff_gap.py depth` writes `ff_gap/depth.json`, for the felt contact at the set's
velocities.

| | contact | peak force | felt | head under the mallet | patch radius |
|---|---|---|---|---|---|
| E2 pp / mf / ff | 15.8 / 10.1 / 9.0 ms | 0.7 / 11 / 44 N | 0.6 / 1.3 / 1.9 mm | 0.2 / 3.2 / **11.3 mm** | 4 / 7.5 / 12 mm |
| A2 | 14.2 / 8.1 / 7.2 ms | 0.9 / 14 / 52 N | 0.6 / 1.4 / 2.0 mm | 0.1 / 2.4 / **8.5 mm** | 4 / 7 / 11 mm |
| D3 | 13.0 / 6.5 / 5.6 ms | 1.0 / 19 / 68 N | 0.6 / 1.5 / 2.1 mm | 0.1 / 1.7 / **6.3 mm** | 4 / 7 / 10 mm |

**The head is 33-59 x its thickness deep at ff.**
- The film's in-plane stiffness E h is 7.0e5 N/m, 145-480 x the tension (1465-4873 N/m). So a
  small slope stretches it hard.
- The patch's edge slope, F / (2 pi T0 a), is about 0.39 at E2 ff.

**A static estimate** (provisional: model knowledge, the coefficient not checked):
- The stretching force of a pinned film under a central load, F ~ 3 E h w^3 / R^2, is about 20 N at
  E2 ff.
- The tension's own force, 2 pi T0 w / ln(R / a), is about 30 N.
- At mf the stretching is about 0.5 N against 8 N.

So the head's geometric nonlinearity is of order one at ff and small at mf. Mf is where Rhaouti's
Fig. 11, and so the felt's fit, was measured.

**What the model has of it:**
- Berger's average only: one mean tension for the coupled modes.
- No local stiffening under the mallet.
- No exchange of energy between modes: the high modes ring linearly.

**The contact's length moves little with velocity:**
- 15.8 -> 9.0 ms at E2 for 40 x the velocity.
- The compliant head sets it, not the felt.

## The questions

1. **What makes a real ff stroke sound loud at equal loudness?** Look for sources on how a
   timpano's spectrum and envelope change with dynamic:
   - Fleischer 2/08's waterfalls;
   - Rossing 2001;
   - `real instrument samples/TU Berlin directivity database timpani/3_Audio_Features.csv`, which
     may carry per-dynamic features for the soft and hard felt, leather and wood;
   - any measured mallet velocities and contact times of timpanists at ff (Bouënard, Wanderley &
     Gibet's measured timpanists).

   Measure VCSL beside them. Is it the top's rise, a pitch glide, the attack's noise, or the
   stroke's front?
2. **The head's geometric nonlinearity.** Is a von Kármán / Föppl head, with local stretching and
   energy passed from the low modes into the high ones, what a Mylar head does at ff?
   - Sources: Bilbao's and Torin's drums in `cache/percussion/sources/` (they use Berger), the
     nonlinear plate and gong literature (Touzé, Ducceschi, Chaigne), and Rossing's glide.
   - A cheap test first: the head alone, in vacuo or with a crude air load, linear against
     nonlinear, struck at our ff contact. A finite-difference or modal head in Rust or on the GPU
     is fine.
   - What to measure: how much energy reaches 2-12 kHz in the first 50 ms, and how the contact
     changes.
   - Only then, how to carry it into the modal stroke, opt-in.
3. **The mallet at ff.**
   - The felt is fitted at one velocity.
   - A timpani mallet's felt over a hard core may bottom out, and the stick and hand may matter.
   - The patch grows to 10-12 mm radius at ff. The head's wavelength at 4 kHz is 19-34 mm, so the
     patch may filter the top it was meant to give.
4. **The skin's material** (the user's hint):
   - Mylar's in-plane stiffness, which sets the nonlinearity's strength.
   - The head's loss above 1 kHz: eta f^2 is extrapolated from the low partials, which gives a T60
     of about 65 ms at 3 kHz.
   - What the references' heads are. TU Berlin's Hinger drum has a plastic head; VCSL's drums are
     undocumented.
5. **The front-loaded low energy** in section 3, if it is real: the (0,1) thud, the kettle, the
   stand-in loss.

## What to read first

- docs/percussion/TIMPANI_PLAN.md: "Status", "What makes a timpano", "The method".
- reports/percussion/timpani/top/README.md: the last session, the felt, the patch, and Fig. 11.
- reports/percussion/timpani/first/README.md and loss/README.md.
- `tutti/percussion/stroke.py`: its docstring, `Mallet`, `strike`, the Berger tension.
- `scripts/percussion/timpani_top.py`, `timpani_first.py`, `timpani_ff_gap.py`.
- `cache/percussion/sources/rhaouti1999.txt`, the `fleischer_*.txt` files, `rossing_2001_ast_percussion.txt`,
  `bilbao_torin_2012_collisions.pdf`, `torin_bilbao_2013_bass_drum.pdf`.

## Reproduce the evidence

```sh
cd "D:\Claude Code Projects\Tutti-timpani"
set PYTHONPATH=D:\Claude Code Projects\Tutti-timpani
"D:\Claude Code Projects\Tutti Physics Based Instruments\.venv\Scripts\python.exe" scripts/percussion/timpani_ff_gap.py shape   # seconds
"D:\Claude Code Projects\Tutti Physics Based Instruments\.venv\Scripts\python.exe" scripts/percussion/timpani_ff_gap.py depth   # ~2 min
```

Run times:
- The modes for E2, A2, D3 and Rhaouti's drum are cached.
- A 6 s stroke takes 20-30 s; a 0.05 s stroke a few seconds.
- `timpani_top.py render` takes about 15 min, `screen` about 10 min.

## What to bring back

`docs/fable/TIMPANI_FF_FABLE.md`, covering:

- what you found wrong in this handoff;
- the sources: how a timpano's sound changes with dynamic, and the head's nonlinearity;
- the diagnosis, with numbers;
- the candidate, with every value's source;
- its checks:
  - the pitch and the decays unmoved at pp and mf, where they were heard as right;
  - Rhaouti's Fig. 11 at 1.4 m/s still met;
  - the first 50 ms's pp -> ff change against VCSL's (section 2);
  - TU Berlin's ff top;
  - sound power on Weinzierl's 58 / 108 dB.

Also bring a listening set in `reports/percussion/timpani/fable_ff/listen/`:
- E2, A2, D3 at pp / mf / ff;
- today's `_felt` stroke, your candidate, and VCSL's stroke beside them;
- one loudness for the whole set, screened first (one contact per stroke, no clicks, the
  principal on its note).

Say plainly what was measured, what was not, and what is uncertain.

## The prompt

```
You are working in D:\Claude Code Projects\Tutti-timpani (branch `timpani`; no .venv of its own:
run Python as "D:/Claude Code Projects/Tutti Physics Based Instruments/.venv/Scripts/python.exe"
with PYTHONPATH set to the worktree; `cache` and `real instrument samples` are junctions into the
main folder, never delete through them). Don't touch the main folder.

Read docs/fable/HANDOFF_TIMPANI_FF.md and do what it asks: find why our timpano's ff stroke sounds
like "barely tapping it" beside a real one (VCSL), when its 3 s spectrum is near the references.
It hardly brightens from pp to ff in its first 50 ms (VCSL +28 to +41 dB at 3-6 kHz, ours -4 to
+21). Under the mallet at ff the head goes 6-11 mm deep, 33-59 x its thickness, where a Mylar
head's stretching should be of order one, and our head is linear apart from one averaged tension.
Use sources on how a timpano's sound changes with dynamic and on a membrane's geometric
nonlinearity, plus the mallet at ff and the head's material, then prototype the missing physics
on single strokes, opt-in, with the default stroke unchanged to the sample. Follow its rules
exactly: never edit what keys the modes' cache, every value with a source, keep the heard sets,
one loudness for a listening set, screened before the ear. Bring back
docs/fable/TIMPANI_FF_FABLE.md and a listening set in reports/percussion/timpani/fable_ff/listen/.
```
