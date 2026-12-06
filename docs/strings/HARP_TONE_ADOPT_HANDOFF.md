# Harp: adopt the tone pass's picks, then the f pluck and the low middle's decay (handoff, 2026-12-05)

**Done 2026-12-05:** `reports/strings/harp/tone2/README.md`; the successor is
`docs/strings/HARP_TONE3_HANDOFF.md`.

The harp is on `pedal-harp` (worktree `D:\Claude Code Projects\Tutti-pedal-harp`, not merged).
Read, in order:
1. this file;
2. `reports/strings/harp/tone/README.md` (the last pass: step 0's table, the probes, "Your calls");
3. the top Status of `docs/strings/HARP_PLAN.md`;
4. `scripts/strings/harp_tone_probe.py` (the candidates as in-memory variants, the measures, the
   listening sets: the tool for this session too).

## The user's decisions (2026-12-05, after the tone pass)

The user: "it's getting closer. let's do your recommended next steps, and yes we should definitely
fix the wound string click, it's very obvious." So the tone README's picks are decided:

1. **The axial force continuous through the release** (call 1). The wound strings' click is "very
   obvious" by ear. Adopt it as the default; no option for the old.
2. **The gut's E at 6 GPa** on every gut string (call 2). Source: Woodhouse & Lynch-Aird 2019,
   Acta Acust. 105, p. 520: "For gut strings ... fixed values E' = 6 GPa, eta_E = 0.04". The
   references' inharmonicity agrees (1.5-2.9x the old values on three harps).
3. **The fingertip end grows with the press: p 3 / mf 4 / f 5 mm** from string 14 down (call 3
   (b)). The treble keeps 1 mm through string 10, as now.
4. **The low middle plucked at 0.25** on strings 28-33 (call 5 (a)). Source: the references'
   onset combs, 0.16-0.27 on all three harps.

Then, in this order: the f pluck by register (call 4), the polarization pin (call 5 (c)), and the
body (call 5 (b)) only as options.

**Not decided:** the wound strings' eta_E at 0.02 (call 1's option). The user didn't judge it.
Bring it back as an option after the fix, with set 1's comparison re-rendered (step A3).

## Step A: implement the four (one batch, then one re-render)

They all change renders, so build all four, run the targeted tests, then re-render once.

**A1. The continuous axial force** (`tutti/strings/harp/coupled.py`). The probe's version is
`harp_tone_probe._axial_continuous`; it monkeypatches, so write it properly:
- In `axial_force`, the longitudinal modes start each piece in static equilibrium: drive the
  dynamic part with `gj - gj[0]` (the probe's line 1). This holds for `_axial` per piece and for
  `_add_ring`.
- Over the finger's window, the stretch builds quasi-statically. The window should carry the
  axial force (EA - T) / 4 x sum (k_n q_n)^2, scaled by (|end force(t)| / |end force at the
  release|)^2.
  - Compute it from `Window.q` (the release's modal displacements, both polarizations) in
    `_add_window` or in `perform`, and pass `ax` there. The probe took it from the ring's first
    slopes; `w.q` is cleaner and also serves `loud=None`.
  - The window's last end-force sample can be 0: normalise by the last nonzero one. Missing this
    overflowed the first probe.
- Update the `perform` docstring ("its axial force over the window is left out") and `_axial`'s.
- Check it against the probe:
  - E1 (42) f: the 0.8-3 kHz share at the onset ~7.7 % (model 72 %), centroid ~334 Hz;
  - gut strings 17 / 25 / 30: unchanged within 0.1 %
  (`harp_tone_probe.py measure ... model,axial_cont 42:f 42:p 38:f 17:f 25:f 30:f`; after
  adoption, "model" is the new default and `axial_cont` its old probe).
- Add a test in `tests/strings/test_harp_coupled.py` (or `test_harp_loud.py`): the axial force has
  no step at the release. Its jump over one sample must be small against its range over the
  window.

**A2. Gut E = 6 GPa.** The config comes from `scripts/strings/harp_build_config.py`. Strings 7-10
already get 6.0 GPa there (line ~409, "provisional: WH19 natural gut 6.0 GPa"). Tab. 7.1 sets
strings 11-33 (`LC_T71`).
- Make every gut string 6.0 GPa with the source "Woodhouse & Lynch-Aird 2019, Acta Acust. 105, p.
  520: fixed values E' = 6 GPa, eta_E = 0.04 for gut; agrees with TU Berlin / RWC / VCSL's
  inharmonicity, reports/strings/harp/tone/README.md". It is now a paper's value, not
  provisional.
- Keep the density at 1320 (the user's decision). Tab. 7.1's densities stay unused.
- Regenerate `config/strings/harp/atlantide.json` with the script, and diff it: only
  `youngs_modulus_pa` and its source on strings 11-33 should change.
- Tests that may move: `test_harp_strings.py` (B, loss), `test_harp_loud.py` (EA). Read the
  failures before changing any bound.

**A3. The fingertip end by dynamic** (`tutti/strings/harp/finger.py`). Now `TIP_POINTS` is per
string only (1 mm through 10, 5 mm from 14). Make the end grow with the press: from string 14
down, R = 3 / 4 / 5 mm at the grips 3 / 4.5 / 10 N (p / mf / f), interpolated in the grip (a
gesture with another grip gets its R; this matters for step B).
- Between strings 10 and 14, interpolate as now. The treble stays 1 mm at every dynamic.
- Source: "design: by ear (the user, 2026-12-05, tone pass call 3 (b)) and the references
  (A#3 p centroid 249 Hz against 235-273; B4 p 496 against 529-587)". Cite the pulp flattening
  with the press as the mechanism (Serina et al. 1997 / Pawluk & Howe 1999 measured the contact
  growing with force; look them up before citing them, and if they can't be read, say "model
  knowledge").
- `tests/strings/test_harp_finger.py`: string 30's p / mf releases stay outside Chadefaux (p
  kinetic share 0.48 at 3 mm, mf 0.46 at 4 mm; from the scratch sweep: p 1.0-5.0 mm gives
  0.36-0.63). Update `TIP_5MM`'s reason text with the new numbers; the three tests stay xfail
  (strict). Check that f still passes (5 mm: 0.381; the bound is < 0.375, so f was outside by a
  hair and is part of the xfail).
- Then the wound strings' eta_E option: re-render set 1 (E1 f / p, B1 f) with the fix and with
  eta_E 0.02. The probe variant is `axial_cont_eta10`; on the new default it becomes a plain
  `wound_eta_x10`.

**A4. The low middle's position.** `finger.POSITION_POINTS = ((2, 0.33), (9, 0.47), (27, 0.47),
(34, 0.43))`. Make strings 28-33 0.25.
- Proposed: `((2, 0.33), (9, 0.47), (27, 0.47), (28, 0.25), (33, 0.25), (34, 0.43))`. Players
  move the hand down for the bass, so the step is between strings. Check that string 27 keeps
  0.47 and the comb reads 0.25 back on 28-33.
- Source text: "the references' onset combs on strings 28-33: 0.16-0.27, TU Berlin, RWC, VCSL
  (reports/strings/harp/reference/spectra.json 'beta', low middle); Chadefaux et al. 2012 Fig.
  7's 0.33-0.385 on string 30 is this harp's players, kept as the replica in the docstring".

**A5. Re-render and re-measure (step 0 again).** Shard it into 4 processes with 2 BLAS threads
each. That took ~35 min idle on 2026-12-05; the handoff's 80 min was one process.

```sh
cd "D:/Claude Code Projects/Tutti-pedal-harp"
PY="D:/Claude Code Projects/Tutti Physics Based Instruments/.venv/Scripts/python.exe"
export PYTHONPATH="D:/Claude Code Projects/Tutti-pedal-harp" OPENBLAS_NUM_THREADS=2
rm cache/harp/reference/model/*.npy cache/harp/tone_probe/*/*.npy   # stale after A1-A4
# 4 shards, in the background (labels from hc.labels()[k::4]):
"$PY" scripts/strings/harp_reference_render.py 00 3 7 11 15 19 23 27 31 35 39 43 &
"$PY" scripts/strings/harp_reference_render.py 0 4 8 12 16 20 24 28 32 36 40 44 &
"$PY" scripts/strings/harp_reference_render.py 1 5 9 13 17 21 25 29 33 37 41 45 &
"$PY" scripts/strings/harp_reference_render.py 2 6 10 14 18 22 26 30 34 38 42 &
wait
"$PY" scripts/strings/harp_reference_atlas.py model
"$PY" scripts/strings/harp_reference_spectra.py
"$PY" scripts/strings/harp_timbre.py
"$PY" scripts/strings/harp_tone_table.py          # -> reports/strings/harp/tone/step0.json
"$PY" scripts/strings/harp_reference_figures.py
```

Compare the new `step0.json` with the committed one (`git show HEAD:reports/strings/harp/tone/step0.json`).

Expected moves:
- the wound strings' onset share 6.2 % -> ~1 %;
- the gut's B ratio (ref / model) 1.5-2.9 -> ~1;
- the glide x ~2 at f;
- the low middle's partial 2 re 1 up 10-12 dB (A#2 the most, E3 the least).

Then a before / after listening set for the user: per register (B4, A#3, C#3, A#2, E1) at p and
f, the old default against the new, TU, RWC. Render the old with `git stash` or a worktree at
78cf061; keep its renders in `cache/harp/tone_probe/old/`.

## Step B: the f pluck by register (call 4)

After A, the f pluck is still small from the upper-middle down. The probe with gut 6 GPa and a
15 N f grip (`probes/f_pluck.json`) gave:

| note f | glide (c) | refs | centroid at onset | refs |
|---|---|---|---|---|
| B4 | 6.2 | 3.3-4.0 | 538 | 522-525 |
| E4 | 8.6 | 3.0-4.5 | 353 | 339-350 |
| A#3 | 5.6 | 7.0-8.6 | **517** | 249-265 |
| C#3 | 4.3 | 7.5-10 | 149 | 397-475 |

So the grip grows from the upper-middle down: ~10-12 N at B4 / E4, more below. With A3's end
growing with the grip, the brightness should stay down; check that first on A#3.
- Fit: the f gesture's grip per string (POINTS like `POSITION_POINTS`, the slide by the depth
  pass's mapping), to the references' glide and the onset's centroid together. Use several
  strings per register, inside Chadefaux's forces (up to 15 N, 2012; the grip's measured range
  1-10 N on string 30; above 15 N is outside every source). p and mf stay.
- Also check the level against TU ff (`step0.json` "model - TU level dB": -9 to -16 dB now) and
  the early decay (the loud window's drag grows with the amplitude).
- It changes every f note below the upper register: options with numbers, then the user's ear.

## Step C: the polarization pin (call 5 (c), the depth pass's call 3)

The low middle's late decay is 0.76-0.79 /s against the references' 0.28-0.59. HP3's replay of Le
Carrou 2009 Table II shows the measured 0.15 /s component on string 31 is its own second
polarization at 123.78 Hz (a 0.29 Hz split), which the model doesn't have. The model's two
polarizations start at one frequency (`reports/strings/harp/hp3/README.md`).
- The build: a direction-dependent stiffness at the neck's bridge pin, fitted to Table II (0.17-0.29
  Hz on string 31). See `reports/strings/harp/depth/README.md` "Your calls" 3.
- **Probe first.** In `rv.model_items()` the sideways polarization's partial 1 decays at the
  string's own 0.60-0.78 /s on strings 28-33, with ~0 from the body. The split alone doesn't slow
  that, so work out first (no render) how a split gives 0.15 /s when the string's own loss is
  0.54-0.57 (Le Carrou with the others damped). Check whether the split's slow component is the
  sideways polarization coupled to the low-loss wound strings' octave partials (38's 2nd, 42's
  3rd). If it doesn't add up, say so before building.

## Step D (options only): the body at T1 / A0

C#3 responds to the rib x 2 or the board x 1.3 (partial 2 from -27 to 0 dB re max with 0.25);
E3 doesn't respond to anything (partial 1 on A0). A body refit changes every note and the T1 / A0
fit. Bring options with numbers; don't build.

## Method (unchanged)

- Probe authority first: one or two strings, a minute's render, before any build.
- Measure, then listen. Every candidate goes through `harp_tone_probe.py measure` against TU
  Berlin (anechoic, microphone 2), RWC and VCSL. Then a listening set (`harp_tone_probe.py listen`:
  -28 LUFS, each excerpt matched, the variants then TU then RWC).
- Replicate, then relax: sources where they exist, fits only inside physical ranges and judged
  on several measures.
- Write `reports/strings/harp/tone2/README.md` with "Your calls". Update the plan's Status and
  this handoff's successor.

## Rules (the user's, unchanged)

- Work in the worktree `D:\Claude Code Projects\Tutti-pedal-harp` only. Don't touch the main
  checkout (another session's uncommitted work).
- Python: `"D:/Claude Code Projects/Tutti Physics Based Instruments/.venv/Scripts/python.exe"`
  with `PYTHONPATH="D:/Claude Code Projects/Tutti-pedal-harp"`, and no `-I`.
  `OPENBLAS_NUM_THREADS=2` for every render that is compared.
- Sources are in the main checkout's `cache/sources/harp/` (the PDFs read with the Read tool:
  there is no pypdf in the venv) and `real instrument samples/`.
- Git: one simple command per call (the shell guard refuses compound commands that mention git).
  End commit messages with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Write patch scripts with the Write tool, not heredocs, and use
  `write_text(encoding="utf-8", newline="\n")`.
- Never run `ruff --fix` / `ruff format` on a `$VAR` list: name the files.
- Every value carries a source: the paper, `web: <url>`, `design: ...` or `provisional: ...`.
- Options before model changes: anything that changes every note beyond the four decided above
  comes to the user as options with numbers. A fix heard as better becomes the default, and the
  worse renders are deleted.
- Run targeted tests only: `tests/strings/test_harp_*.py`, for the files touched.
- Ask before Rust ports and downloads.
- Flag diminishing returns. Timebox a side problem, and report progress unprompted.

## Paste-ready prompt

```
Continue the Tutti concert pedal harp in the worktree D:\Claude Code Projects\Tutti-pedal-harp
(branch pedal-harp, not merged). Read docs/strings/HARP_TONE_ADOPT_HANDOFF.md first, then
reports/strings/harp/tone/README.md and the top Status of docs/strings/HARP_PLAN.md.

Last session re-measured the harp against TU Berlin / RWC / VCSL and probed the remaining tone
differences. I decided its picks: fix the wound strings' click (the axial force continuous
through the release; it's very obvious by ear), the gut's E at 6 GPa (Woodhouse & Lynch-Aird
2019), a fingertip end that grows with the press (p 3 / mf 4 / f 5 mm from string 14 down), and
the low middle (strings 28-33) plucked at 0.25. Build those four as the new default (step A:
code, config, targeted tests), re-render and re-measure the reference notes (4 shards,
OPENBLAS_NUM_THREADS=2, in the background), and give me a before / after listening set at
-28 LUFS. Then the wound strings' eta_E as an option, the f pluck that grows from the
upper-middle down (step B), and the polarization pin for the low middle's late decay (step C,
probe first). Anything else that changes every note comes to me as options with numbers. Follow
the handoff's rules. Write reports/strings/harp/tone2/README.md with "Your calls".
```
