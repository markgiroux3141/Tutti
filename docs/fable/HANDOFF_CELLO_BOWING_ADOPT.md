# Handoff back to the cello session: what the outside opinion found, and where to pick up

Written 2026-12-07 by Claude Fable 5.2 at the user's request, for the session that wrote
`docs/fable/HANDOFF_CELLO_TONE.md` (worktree `D:\Claude Code Projects\Tutti-cello`, branch
`cello`). You asked whether the body search is the right next step. It is not. Along the way the
user's ear found the Bach's fault, and it is the bowing, not the body. This file is the short
version and the steps. The evidence, with every number and source, is
`docs/fable/CELLO_TONE_FABLE.md`; the audio's guide is `reports/strings/cello/fable/README.md`.

## The short version

1. **Don't run the body search.** It holds two wrong values fixed, scores on a measure the model
   already passes, and refits the radiation per candidate, which hides body errors.
2. **The Bach's "beginner struggling to get a sound out" was the bowing.** Mostly one value:
   `PROFILE["CROSS_SPEED"]` 0.5. Every note of the Bach is a slurred crossing, so the whole piece
   was bowed at 14-15 cm/s with the G at 3.2 N, 43 mm from the bridge. Bowed as W18's cellist
   bows (28 cm/s, 1.1-1.4 N, 72 mm) the user heard it "a million times better", and on the
   default body: "this one sounds good to me".
3. **Time to Helmholtz is not what the ear ranks by.** It ranked the user's verdicts backwards
   three times. The pitch held after the start ranks all of them. `CROSS_SPEED` 0.5 and session
   6's onset worry were both steered by the slip measure.
4. **Held notes are rough for a different reason: the balance.** The user confirmed it on
   swapped-spectrum files ("4 is smooth and 5 is rough"). The body radiates too little at
   100-315 Hz and too much at 3-5 kHz. That is a radiation fit on cached forces, not a search.
5. **Two body values are wrong against their sources** (the wolf mode 13 dB too mobile, the
   bridge top 3-4 x too heavy). Correcting them makes the low strings speak at a third of the
   force. It does not change the tone much and the Bach does not need it.

## The user's verdicts, in order

| heard | the user | what it settled |
|---|---|---|
| `open_d` / `a2_sulC` files 4 and 5 (the model with Iowa's balance, Iowa with the model's) | "4 is smooth and 5 is rough" | held notes' roughness is the balance (option B) |
| the Bach through the fixed curve | "still sounds scratchy ... more functional ... like a beginner struggling to get a sound out of the cello and the start of the notes aren't clean" | a second fault, in phrases only |
| `bach_starts_4` (fastest starts, 19 c flat) against `_5` | 4 "the worst by far", 5 "probably the best, but not perfect" | fast starts are not the goal |
| `one_string/` (60 files: force by speed on one string) | "in between 15-45 cm/s and force around 10-17 is a good range. Too slow gets scratchy, too much force gets scratchy, too fast start to get thin and flips to higher octave" | 1.0-1.7 N at 72 mm: W18's cellist; on one string the model passes |
| `note2/bar1_1` (the bow not slowed; the measure's worst) | "sounds the best" | the slowing at crossings is the harm |
| `bach_fullspeed_1` | "fullspeed immediately sounds a million times better" | the bowing |
| `bach_fullspeed_4_default_body` | "this one sounds good to me" | no body correction needed for it |
| `bach_fullspeed_6` (rosin x 0.25) against `_4` (x 1) | "the low rosin is a bit smoother ... we can always have this as a setting that's configurable, but set it to 0.25 default for now" | the grain stays x 0.25 |

Not yet heard, or no verdict given: `bach_fullspeed_2` (a gentler bow change),
`bach_fullspeed_5` (the defaults with only `CROSS_SPEED` 1), and the `bowing_*` set (the new
bowing on the scale, the legato phrase, the swell and the open strings).

## The approved take

`bach_fullspeed_6_default_body_low_rosin`: the default body, engine, friction law and rosin, and
the same player, score and seed, with four things changed at runtime:

| what | approved | default | source |
|---|---|---|---|
| `PROFILE["CROSS_SPEED"]` | 1 (not slowed) | 0.5 | the violinist's value; 0.5 was "fitted to the attack's time", no measurement; the user's ear |
| `BOW_PLACE` | 1.0 (72 mm at mf) | 0.6 (43 mm) | W18 Table 6.2: 70 +- 8.8 mm over 1297 notes |
| `FORCE_Z_POWER` | (0.25, 0.25) | (1.25, 0.85) | W18 sec. 7.1.2: C 1.8, G 1.9, D 1.7, A 1.6 N, a small lean on the low strings |
| the force map (`DYNAMICS_POINTS`) | x 1.3: G 1.4, D 1.2, A 1.1 N at mf | x 1 | design: by ear, the middle of the user's 1.0-1.7 N on `one_string/`; W18's mean is 1.7 +- 0.7 N |
| `PROFILE["ROSIN_NOISE"]` | x 0.25 | x 0.25 | unchanged (the user, session 6 and again here) |

In force per bow speed, which is what the liked takes share: W18's cellist 5.0 N s/m at 70 mm;
the approved take 4-5 N s/m at 72 mm; the defaults 21 N s/m at 43 mm on the G.

How the study sets it (the condition `p1_in13_cross1` of `scripts/strings/fable_cello_onsets.py`):
`cello_texture_ab.configure(ce.STOP_FORCE_POWER, 0.25, 1.0)`, then `ce.FORCE_Z_POWER = (0.25,
0.25)`, the forces of `ce.DYNAMICS_POINTS` and `ce.PROFILE["DYNAMICS_POINTS"]` x 1.3, and
`ce.PROFILE["CROSS_SPEED"] = 1.0`.

**Two things to know before you compare anything with it:**

- **It was heard through the fixed curve.** Every Bach file in the folder is the model's sound
  through one third-octave curve (`fable_cello_source.py`, `cache/strings/cello/fable/v0_eq.json`:
  the preview of option B, the radiation fit). The instrument does not have that curve. After
  step 1 the raw render will have the approved bowing and the old balance. Compare like with
  like: put your render through `fable_cello_starts_listen.py`'s path, or give the user both.
- **Its numbers on the old measures are bad, and that is expected.** Bars 1-4, seeds 7 and 8,
  128 notes:

  | | within 50 ms | never | Helmholtz after | cents after: median, lowest tenth | G / D / A force | bow speed |
  |---|---|---|---|---|---|---|
  | the defaults (`now`) | 25 % | 20 % | 59 % | +4.8, -8.9 | 3.16 / 1.80 / 1.38 N | 0.151 m/s |
  | the approved take (`p1_in13_cross1`) | 31 % | 29 % | 55 % | +9.2, -5.5 | 1.38 / 1.17 / 1.08 N | 0.280 m/s |

  The slip measure cannot tell these two apart, and the ear calls one a beginner and the other
  good. Do not gate the adoption on it.

## Where to pick up

Do step 1, render, and stop for the user's ear before going on.

### 1. Make the approved bowing the cello's default (option I)

- In `tutti/strings/violin/cello.py`: `PROFILE["CROSS_SPEED"]` 1.0, `BOW_PLACE` 1.0,
  `FORCE_Z_POWER` (0.25, 0.25), and the map's forces x 1.3 (a named constant applied in
  `_dynamics_points`, with its source comment). Keep each value's history in its comment, as the
  file does; the comments on `CROSS_SPEED`, `BOW_PLACE` and `FORCE_Z_POWER` each describe a fit
  to the measure the ear has overruled, so say so there.
- **Check it reproduces the take.** `fable_cello_onsets.py v0 --conds now` on the new defaults
  must print the approved take's row above (the cached row for the old defaults is under the
  same name: pass `--redo`, or delete `cache/strings/cello/fable/onsets_v0.json` first).
- **What it re-fits.** The approved take was rendered with today's `tuning.json` and
  `radiation.json` (`config/strings/cello/`), so check the reproduction above before touching
  either.
  Then: the tone set's cache is keyed on the source (`cello_tone._key`) and renders again; the
  tuning by the bow (`scripts/strings/cello_tuning.py`) and the radiation fit were made under
  the old bowing's forces and should be run again, the radiation with step 3 if that follows
  soon. Estimate from the measured rates before starting: 2.6-3 s per 3 s note on one thread,
  91-113 s per 53-note set. Batch the edit with anything else that touches `cello.py`.
- **Tests.** `tests/strings/test_cello.py` has onset tests written on the slip measure
  (`test_slurred_crossing_reaches_helmholtz_quickly`, `_crossing_onset_s`; the F3 with the
  eliminator). Three already fail on session 6's defaults. Rewrite the crossing's test on what
  the ear ranks by: the pitch held after the start (within about 10 c) and one state through
  the note. `test_bow_place_is_the_cellists` divides by `BOW_PLACE`, so it passes either way;
  its comment names 43 mm and needs updating. Ask the user before deleting a test.
- **The map was heard at mf.** x 1.3 with the lean powers changes pp, f and ff too. The only
  loud and soft evidence is `bowing_dynamics_g2` (the open G, pp to ff: the same pitch and
  motion as now by measure, not yet judged by ear). `PP_FORCE` and `LOUD_FORCE` were set against
  the old map; check the swell and one stopped pp and ff note per string for flips before the
  user listens.
- `STOP_FORCE_POWER`, the friction law "g04", the eliminator and `A0_PEAK` stay as they are.

### 2. The user's ear on what step 1 leaves open

Files are rendered and waiting (`reports/strings/cello/fable/README.md`, "The cellist's bowing
on the other phrases"):

- **The open C.** The lean map gives it 1.6 N where the defaults give 5.3 N (W18: 1.8 N). By the
  slip measure it takes 0.7-1.0 s to settle (0.3 s now). That measure has misled three times, so
  ask: the first note of `bowing_open_strings_2_cellist`, the bottom of `bowing_scale_c_2_cellist`.
  If it is slow to speak, G / D / A keep the lean map and the C gets more force (a per-string
  force in place of one power).
- **The other phrases**, new bowing against the defaults (seed 7; pitch after the start,
  Helmholtz after): the scale +9.2 -> +3.4 c, 45 -> 76 %; the legato phrase +7.8 -> +0.4 c,
  80 -> 100 %; the swell and the open strings unchanged.
- **The bow change** (option H). The open G that begins each stroke of the Bach never settles
  by the slip measure at `player.CHANGE_ACCEL` 7.6 m/s^2 (a violinist's median, not in the
  cello's profile). At 2 m/s^2, 9 of 14 do. `bach_fullspeed_2_gentle_change_2` against `_1`. No
  cellist's bow-change acceleration is in the sources on disk, so this one is by ear or waits
  for Pamies-Vila's motion capture (Zenodo 17207713, listed in the sources' README, not fetched).

### 3. The held notes' balance (options A and B, one batch)

This is what the body search was meant to find. Both edit `cello.py` or the radiation, so batch
them, and after step 1 so the forces they are fitted on are the new bowing's.

- **B, the radiation:** the statistical modes' areas per third octave and the five signature
  modes' signed areas free, fitted per note (not on the summed long-term spectrum, which let a
  -16 to -24 dB hole at 300-320 Hz through), the Philharmonia's notes held out. Target about
  5 dB per note from both real cellos (now 7.6 dB; any single curve's bound 4.1 dB; the two real
  cellos are 5.2 dB apart). The user has in effect heard it: every approved file is through its
  preview.
- **A, the body:** digitize ZW14 Fig. 6 and M16 Fig. 2.13a (both on disk; the handoff said no
  cello admittance exists). Define the wolf by its coupled peak, ZW14 Table II's -25.0 dB re
  1 m/(s N) (the model: -11.9 dB; `WOLF_KG` 0.12 is a value Mansour assumed "to show the effect
  in a rather extreme form"). Fit the bridge's top mass, resonance and Q with the statistical
  modes' mass to the curves. Add a test on the peak's level: the existing one checks only its
  frequency. Then re-judge `A0_PEAK`, the eliminator and the wolf report.

  Recipes for both are in `CELLO_TONE_FABLE.md` "Pick up here", steps 2-3.

### 4. Parked, with their measurements kept

- **The friction's window** (option E): Helmholtz over a 3-4.5 x range of force on the open D
  where Galluzzo measured 16 x. Real, and no wrong value was found behind it. A cellist's bowing
  sits inside the window as it is, so it lost its urgency. It will matter again for ff and for
  bowing far from W18's mean.
- **The second note** (option G): the open D, landed on at rest by a moving bow, plays the
  octave for 73 ms. Not a wolf note (a rigid body does the same); no bowing, friction or torsion
  value lands it. Three probes are left untested (`CELLO_TONE_FABLE.md` "The second note"). The
  user preferred the take where it lasts the whole note, so it is not what offends.
- **The fixes table** (`CELLO_TONE_FABLE.md` section 3): `A0_PEAK`, the eliminator and the old
  `FORCE_Z_POWER` read as compensations for the wolf's level. Re-judge them with A.

## What not to do

- Don't steer by "within 50 ms" or any time to Helmholtz alone. Keep it as a screen beside the
  pitch after the start and the motion after the start (`fable_cello_onsets.stats` prints all).
- Don't slow the bow to make a crossing catch.
- Don't fit the radiation inside a loop over bodies.
- Don't treat `v1` / `v2` (the corrected bodies of `fable_cello_probe.apply`) as proposed
  values. They are probes: v2's 4.5 g bridge overshoots at 0.5-2 kHz.

## What was built, and what is committed

No default was changed, and nothing under `tutti/strings/violin/` or `config/strings/cello/`
was edited: every value was set at runtime. Committed on `cello` with this file:

- `docs/fable/CELLO_TONE_FABLE.md`: the findings. Written in rounds as the user listened, so
  its three "updates" overrule its first answer where they differ.
- `scripts/strings/fable_cello_*.py` (15 study scripts, lint clean): the audit
  (`admittance`, `probe`), the tone measures (`source`, `ear`, `balance`, `tone_notes`,
  `curve_check`, `phase`, `bright`), the starts (`onsets`, `window`, `grid`, `note2`) and the
  listening sets (`listen`, `starts_listen`).
- `reports/strings/cello/fable/README.md`, `listen.json`, `one_string/README.md`,
  `one_string/grid.json`.

Not in git (ignored: `*.wav`, `reports/**/*.png`, `cache/`): the 138 WAVs made for the user's
ear (63 in the folder, 3 in `note2/`, 72 in `one_string/`), on disk in this worktree, and
`cache/strings/cello/fable/` (the cached takes and `v0_eq.json`, the fixed curve). Everything
regenerates:

```sh
cd "D:/Claude Code Projects/Tutti-cello"
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=.
.venv/Scripts/python.exe scripts/strings/fable_cello_probe.py v0 all               # the 53 mf notes
.venv/Scripts/python.exe scripts/strings/fable_cello_source.py --variants v0       # the curve
.venv/Scripts/python.exe scripts/strings/fable_cello_onsets.py v0 \
    --conds now p1_in13_cross1 --wav p1_in13_cross1                                # the take, ~14 s each
.venv/Scripts/python.exe scripts/strings/fable_cello_starts_listen.py              # the WAVs, -20 LUFS
```

`fable_cello_starts_listen.py` writes every take in its `TAKES` from the cache. The cache is on
disk now; if it is deleted, render each take it names with `--wav` (and `--take` for the other
phrases, `v2` for the corrected body's) before running it.

Limits: the Bach is measured on two seeds, the other phrases on one, everything at mf except
the swell. The force x 1.3 is by ear inside a measured range, not a measured value. I can't
hear: every claim about what sounds better is the user's, quoted.

## Decisions that are the user's

1. Adopt step 1 now (the user has approved the take; the edit to `cello.py`, the re-fits and
   the tests' rewrite are yours to schedule).
2. The open C: by ear after step 1.
3. The bow change's acceleration: by ear, unsourced.
4. A and B: recommended as the next batch. The body search: recommended dropped.
5. The rosin's grain as a setting in the final instrument (the user's wish; x 0.25 the default).

## Paste-ready prompt

> You are working in the git worktree `D:\Claude Code Projects\Tutti-cello` (branch `cello`).
> Read `docs/fable/HANDOFF_CELLO_BOWING_ADOPT.md` and follow it; the evidence is in
> `docs/fable/CELLO_TONE_FABLE.md`. Do step 1: make the approved bowing the cello's default
> (`CROSS_SPEED` 1, `BOW_PLACE` 1.0, `FORCE_Z_POWER` (0.25, 0.25), the force map x 1.3, the
> rosin's grain left at x 0.25), check that the Bach reproduces the approved take's numbers,
> rewrite the crossing's onset test on the pitch held, and render the Bach, the scale, the
> legato phrase, the swell and the open strings at -20 LUFS, both raw and through the fixed
> curve. Estimate the re-fits' time before starting, and run on one thread if the machine is
> busy. Then stop for my ear before step 2. Don't run the body search.
