# The bassoon beyond the artificial mouth: a human's pp and dynamic range (handoff, 2026-12-08)

**Goal.** A pp that a human bassoonist plays and Grothe's artificial mouth can't: quiet (TinySOL's pp
is 17.3 dB below its ff), dark (its 1-1.4 kHz band grows 8-16 dB from pp to ff), whole, at a human's
breath. Then the whole dynamic range (pp / mf / ff, the swell) against several human references.
The user's decision (2026-12-08): the rig is replicated, so go beyond it and replicate what a human
does; do every item below.

## Where things stand

- **The deep reed** (`tutti/woodwind/depth/reed_shell.py`, `depth/shell_reed.py`;
  reports/woodwind/bassoon/deep_reed/README.md, read "Where this leaves the deep reed" first). The best
  candidate is the refitted seam band (`Blade.seam_m` 0.45 mm, `seam_slope` 0.09, E 1.671 GPa,
  thickness x 1.1392, cushion 1e9 Pa/m; on the tube k_contact 1e6, `quasi_static_hz` 2e4). The seam's
  geometry is unsourced (provisional). It passes the rig's checks: V1 (closing pressure under the lip),
  V3 (the lip rig), V9 (the reed pressure at Grothe 2015's softest / loudest settings, +1.6 / +0.1 dB),
  V6 (G2's closing times, with a player's two lips); V4 within -9..+12 %. It no longer slams (shut
  0-3 % at pp). V8 (lips with mass stiffen fast motion 2-3 x) fails.
- **The fault, both reeds.** The onset is inverse at every embouchure: at threshold the reed jumps
  to pr_rms / pm 1.0-1.8, with no quiet state above it. Grothe's own softest setting is 1.0-1.3, so the
  rig can't play the human pp either.

  | | pp below ff | 1-1.4 kHz growth pp -> ff | pp > 1 kHz re TinySOL |
  |---|---|---|---|
  | TinySOL (one player) | 17.3 dB | +8..+16 (median +13.3) | 0 |
  | today's default reed (`bassoon_reed.py`) | 6.0-6.9 | +1..+6 (+2.4) | +10..+13 |
  | the seam on the tube | 5.4-7.4 | similar | +12..+16 |
  | the magic wall / two-rate reeds (unsourced, reed_lab) | 14.3-15.6 | | +3..+6 |

  The range is made inside the reed (the reed pressure's own pp - ff is 5.6-5.8 dB).
- **Already spent; don't redo** (numbers in the reports):
  - Lips' passive mechanics: Gazengel's measured lips as bodies, two lips, the seal, the lip's place
    7 / 10.75 / 12 mm (deep_reed README).
  - A tight lip's damping as the route to a direct onset (DGK 2000): probed to Q 0.65, no
    (reports/woodwind/bassoon/pp/README.md, lead 3).
  - The wall loss, the embouchure at the playing dp, flow_coef, Qr, Sr (pp/README.md, b3/README.md).
  - The lateral leak (V2's flow, fitted): halves the flow error, the onset stays inverse.
  - The passive path is not the whole gap: our excess brightness over TinySOL is +13 dB at pp but
    +4.5 at ff (reed_to_room/README.md, corners/README.md).
- **The hand of God** (pp/README.md): the real pp is a non-beating reed swinging 0.1 -> 0.6 x S0; forcing
  that opening into our loop gives pp -13.7 dB re ff. The target regime is known; the physics that holds
  it is not.
- **Hysteresis, today's reed only** (b3/README.md, `ramps.json`; `scripts/woodwind/bassoon_pp_regime.py`):
  untongued notes start at 2.4-3.2 kPa and, once sounding, hold down to 0.6-0.9 kPa, but beating at
  1.5-2 x pm to the end. The onset is inverse on 18 / 19 notes; the softest held note still beats, at
  -8.4 dB re ff (TinySOL's pp -12.5..-20.5). Never measured on the seam.
- **Theory tried once** (`scripts/woodwind/bassoon_onset_dgk.py`): DGK's second-order criterion
  predicts a direct onset on 18 / 20 notes, but our model is inverse even with a near-massless reed;
  the criterion can't judge Petersen's tube. Inconclusive.
- **A human's waver** (`bassoon_reed.simulate(reed_track=)`, `scripts/woodwind/bassoon_crow.py human`,
  off by default): a slow embouchure wander (3 x the oboe's muscle wander) heard as "much more natural"
  on a human recording's comparison, but on the instrument it doesn't make pp quieter or darker. It is
  a player's motion with measured sizes: a starting point for H2's sensing and bandwidth.
- **The tuning is off on the seam** (+30-40 c / -70..-130 c on some notes): refit the reed channel's
  volume before anything is rendered for the ear.

## What a human has that the rig doesn't: the items, in order

### H0. The human target (first; cheap)

- **Levels and spectra per note, pp / mf / ff,** from every set we have: `real instrument samples/`
  TinySOL bassoon, Iowa MIS bassoon (pp / mf / ff), Philharmonia bassoon, RWC bassoon. Check each set's
  levels are not normalized per file before using them as a range (read the set's README / metadata;
  compare the noise floor and a mic-independent cue). Report the median and spread of pp - ff, mf - ff
  and the 1-1.4 / > 2 kHz growth across sets and players.
- **The human's internal range.** Fuks & Sundberg 1996 / 1999 (cache/woodwind/sources/bassoon/player/:
  Bn1 / Bn2 mouth pressure per dynamic, the crescendo-diminuendo tasks, Figs. 28-33). Does either give
  SPL per dynamic, or the pressure's time course in a swell? Fuks 1998 (thesis conclusions): players
  raise pressure and loosen the embouchure together to play louder, and at a constant embouchure more
  pressure gives a softer tone. Ishibashi & Idogawa 1985 (physics/, `data/datasheets/
  ishibashi_1985_fig8_fig12.csv`): our digitized Fig. 8 is normalized per period; read the paper for
  the soft / loud reed opening's or bocal pressure's absolute amplitude. If one exists, it is the
  human's internal pp - ff, to set against our reed pressure's 5.6-5.8 dB.
- **Ours on the same measure:** today's default and the seam, all 20 notes Bb1-F3.
- Output: reports/woodwind/bassoon/human/README.md, a target table every later item is judged on.

### H1. Playing on the hysteresis (cheap; may settle it)

An inverse onset is bistable: a note started louder survives a diminuendo below its starting
threshold, down to a fold where it dies. Players start pp notes with the tongue and taper. Measure on
the seam: falling breath ramps from mf (and tongued pp starts at Fuks's pp breath), per note. Find
the quietest held state before the fold: its level re ff, its brightness re TinySOL, whether it still
beats (shut share), whole or not. `scripts/woodwind/bassoon_shell_onset.py` has the breath sweep (it
patches `b3.breath_pa`); add a ramp. If the fold's state is near H0's pp, the pp is a player's
technique (a rule for the player), not new reed physics.

### H2. The player as a closed loop

Just below the jump an inverse onset has an unstable small cycle whose growth is slow near threshold.
A player listening and adjusting breath and lip force could hold it; a fixed rig can't (my
hypothesis for the bassoon, not a source). Build a controller that moves only what a player moves:
the breath (within Fuks's ranges) and the lip force or position (within Grothe 2015's in-tune
ranges), from what a player senses (the sound's level, maybe the lip's feel). Its bandwidth comes
from a source on human breath / lip motor control (Fuks's vibrato: a breath undulation of
10-20 cm H2O at a few Hz shows the breath can move that fast; find a lip figure), tagged. Judge: does
it hold a quiet non-beating state, whole, at H0's level and brightness, robust to a 10 % change in the
target and the reed? The oboe's `feedback.Player` (tutti/woodwind/feedback.py) is a precedent. A
controller that writes a force onto the reed is not allowed.

### H3. The breath as a real source

Grothe's mouth is a rigid cavity fed at a constant pressure. A human's is lungs, glottis and vocal
tract, a source with an impedance: the mouth pressure moves with the flow and can reshape the onset.
Source the tract (measured tract impedance while playing: Chen, Smith & Wolfe on the saxophone,
Fritz & Wolfe on the clarinet; look for a bassoon or oboe one) and the glottis's resistance. Model it
as a 1D tube from a glottal resistance to the reed, behind a switch. Judge the onset type and H0's
measures.

### H4. Cane and a player's reed

Every reed number we match is Grothe's Selmer 270M plastic reed. TinySOL's player plays cane,
probably hand-made. Wet cane is lossier and its modulus rate-dependent: Obataya & Norimoto 1999
(JASA, clarinet cane), komine_2017 in physics/. Reed profiles:
cache/woodwind/sources/bassoon/NorthAmericanBssnReedsDR25_3.pdf. The overnight's ideas 1 (a
thickness profile) and 4 (a rate-dependent modulus) were never tried. Add a viscoelastic cane to the
shell (Kelvin-Voigt or a fitted relaxation, sourced), and a scraped profile; re-run the rig's checks
(V1, V3, V4: a cane reed may legitimately miss the plastic reed's numbers, so say which change and
why). The theory (Grand et al. 1997; Dalmont, Gilbert & Kergomard 2000 / 2005) says the onset's
direction depends on the losses and the flow law's curvature: check whether cane's losses turn it
direct.

### H5. The whole range

Whatever holds the pp: mf and ff on all 20 notes; the swell (pp -> ff -> pp on one breath, Fuks's
crescendo-diminuendo task) as an invented phrase; the 1-1.4 kHz growth. Refit the tuning, render at
-20 LUFS, screen with describe.py / audit.py, then the user listens. Afterwards: the oboe, whose pp and
darkness are the same problem (its swells +5-14 dB against Iowa's +10-18).

## Rules (as the overnight; they still hold)

- Physics only: no force added onto the reed by hand. The player moves only what a human moves, within
  sourced ranges. Not a lumped variant: the playing reed is the deep shell (memory: deep reed, not
  lumped).
- Experiments go in check scripts and switches defaulting to today's behaviour; nothing changes the
  instrument's defaults (bassoon_reed.py's reed stays) without the user.
- Don't edit air.py, double_reed.py or oboe.py (the oboe's caches re-fit).
- Targeted tests only (tests/woodwind/test_bassoon*.py, test_bore_impedance.py); add tests for new
  mechanisms.
- Every value sourced or tagged provisional; replicate, then relax; judge against TinySOL, Iowa,
  Philharmonia, Fuks, Grothe, Ishibashi, never self-agreement.
- Patch files with the Write / Edit tools only: no Bash heredocs, no sed -i, no python -c with
  backticks; LF + utf-8.
- Run ruff only on named files.
- Estimate a run's time from measured rates first (the shell on the tube: ~60-90 s a note); pin BLAS
  to one thread when running jobs in parallel.
- No new dependencies (warp-lang still awaits the user).
- Commit at milestones on branch `bassoon`. Each item ends with numbers against H0's table in
  reports/woodwind/bassoon/human/README.md, what worked, what didn't, and the user's decisions.

## Paste-ready prompt

```text
Continue the bassoon on branch `bassoon` in Tutti. Read CLAUDE.md, then
docs/woodwind/BASSOON_HUMAN_PP_HANDOFF.md (the plan and rules), then
reports/woodwind/bassoon/deep_reed/README.md from "Where this leaves the deep reed".

The deep shell reed with the seam band now matches Grothe's artificial mouth, but neither it nor the
rig can play a human pp: the onset is inverse (the reed jumps to full beating at threshold). Our
pp - ff is 5-7 dB against TinySOL's 17.3, and the tone barely brightens from pp to ff. My decision:
go beyond the artificial mouth and replicate what a human does, and fix the dynamic range.

Do the handoff's items in order: H0 the human target (levels and spectra from TinySOL, Iowa,
Philharmonia, RWC; Fuks & Sundberg; Ishibashi), H1 the hysteresis (the quietest held state on a
diminuendo), H2 the player as a closed loop, H3 the breath as a real source (lungs, glottis, vocal
tract), H4 cane and a player's reed, H5 the whole range and the swell. Each item ends with numbers
against H0's table in reports/woodwind/bassoon/human/README.md. Follow the handoff's rules exactly:
physics only, switches defaulting to today's behaviour, no new dependencies, Write / Edit only,
targeted tests, estimate run times first. Commit at milestones. Bring me the decisions that change
defaults, and stop for my ear before anything is adopted.
```
