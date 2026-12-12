# Bassoon: the damped lip, more notes and the ff's mids (handoff, 2026-12-11)

For the next session on the bassoon's reed. It continues LEDGER B-195 to B-204
([double_reed/LEDGER.md](double_reed/LEDGER.md)); the study is
[reports/woodwind/bassoon/lip_follow/README.md](../../reports/woodwind/bassoon/lip_follow/README.md), the open
item is [double_reed/OPEN.md](double_reed/OPEN.md) A12.

> **Status, 2026-12-11 (the second session): steps 0-3 are done.** Results: LEDGER B-205 to B-214, the
> study's README "The second session", OPEN A12 "After the second session". Pick up from
> [double_reed/NEXT_STEPS.md](double_reed/NEXT_STEPS.md) "2026-12-11, the second session", not from this page.
> In short: every note B♭1-C#4 plays with the damped lip; the tube tunes it, not the lip (the tube refitted
> to the damped lip, `lip-s2`: 23 of 28 within 15 c); D3 meets the ff target, C3 and G2 are 2-3 dB off on one
> band; the listening set is reports/woodwind/bassoon/lip_follow/listen_range/ and awaits the ear.

## The user's order

2026-12-11, on the damped lip's result: "this is extremely promising, definitely the best result yet ... If we
could get more notes sounding and even try to figure out how to get the proper ff formant back, that would be
amazing."

So, in this order:

1. **More notes.** The damped lip plays five notes (C2 E2 G2 C3 D3). Make it play the range.
2. **The ff's mids.** The damped lip's notes are soft to medium, and on C3, G2 and D3 the 1-2 kHz band sits
   8-14 dB under a real ff. Find a loud note whose mids are an ff's and whose top stays down.

No per-file verdict on `lip_follow/listen/` is recorded. If the user gives one, write it into
[double_reed/DECISIONS.md](double_reed/DECISIONS.md) and let it steer.

## What exists

- **The tool:** [scripts/woodwind/bassoon_lip_follow.py](../../scripts/woodwind/bassoon_lip_follow.py), a
  wrapper (`TissueReed`) that steps the deep reed with full matrices, so a viscous pad (`c<Pa s/m>`) and a
  carried mass (`m<kg/m^2>`) sit on both blades over `pad<a>-<b>` mm from the tip. `F<n>` sets the lip's force
  (N). The engine (`tutti/woodwind/depth/shell_reed.py`, `reed_shell.py`) is untouched: its bytes key 1117
  cached reed builds, so don't edit it for an experiment.
- **The setting that worked (B-203):** `pad3-11_c1.4e5_F<n>`, tongued, 1.5 s, on main's tube. The damping is
  Gazengel et al. 2007 Table 1's middle lip (13 N s/m) over the pad's 95 mm^2 a blade; the pad's place and
  length are `provisional: model knowledge`.
- **Nothing is a default.** The instrument and the deep reed are as they were.

The five notes, ours minus TinySOL's ff (dB, the sustain's partials per band re < 500 Hz):

| note | lip, breath | cents | level dB | 0.5-1 k | 1-1.4 k | 1.4-2 k | 2-4 k | 4-8 k | 8-16 k |
|---|---|---|---|---|---|---|---|---|---|
| C2 | 3 N, 3 kPa | -6 | -18.5 | -1.9 | -1.1 | -4.6 | -8.8 | +2.9 | -4.2 |
| E2 | 3 N, 4 kPa | -3 | -15.0 | -5.8 | +1.7 | -2.9 | -1.0 | +7.9 | +3.4 |
| G2 | 4.7 N, 4 kPa | -15 | -19.7 | -15.7 | -10.2 | -6.3 | -5.8 | +0.8 | -10.8 |
| C3 | 4 N, 4 kPa | -7 | -21.1 | -2.4 | -7.8 | -14.4 | -0.5 | -0.1 | -6.3 |
| D3 | 5 N, 4 kPa | -10 | -23.4 | -11.9 | -8.7 | -10.0 | +3.3 | +1.7 | -8.0 |

"Level" is the run's own radiated dB: compare it only with other runs of the same note (the bare reed's loud
notes sit at -9 to -15). C2's and E2's mids are already an ff's. G2, C3 and D3 are the notes to fix.

Those lip forces are 0.66-0.93 x Grothe's paired pp force for the note (`bassoon_b3.lip_force_n(m, "pp",
"paired")`: 4.01, 4.24, 5.11, 6.02, 5.38 N). The breaths (3-4 kPa) are already above Grothe's ff breaths
(`bassoon_b3.breath_pa(m, "ff")`: 2.48-3.43 kPa on these notes). Grothe's tables cover B♭1 to D5 (41 notes);
TinySOL has 42 notes at pp and at ff (`bassoon_b3.TINYSOL`).

## Leads on the mids, from runs already in `onset.json`

The JSON's keys are `<note>:<variant>`; `bassoon_lip_follow.show_onset(note, variant, data)` prints a ladder.
Ours minus TinySOL's ff:

| run | cents | level | 1-1.4 k | 1.4-2 k | 2-4 k | 4-8 k | what it says |
|---|---|---|---|---|---|---|---|
| C3 `pad3-11_c1.4e5_F4`, 4 kPa | -7 | -21.1 | -7.8 | -14.4 | -0.5 | -0.1 | the adopted point |
| C3 `pad3-11_c6e4_F4`, 4 kPa | +12 | -19.8 | -6.5 | -5.0 | +7.8 | +1.2 | less damping: 1.4-2 kHz back 9 dB, 4-8 kHz stays, 2-4 kHz up |
| C3 `pad3-11_c1.4e5_F4`, 3 kPa | -49 | -21.3 | -7.5 | -18.7 | +0.1 | -3.9 | the same lip at 3 kPa, for the next row |
| C3 `pad4.5-12.5_c1.4e5_F4`, 3 kPa | -5 | -20.4 | -7.1 | -9.9 | +1.7 | +1.1 | the pad 1.5 mm back: 9 dB at 1.4-2 kHz for 5 dB at 4-8 kHz |
| C3 `c1.4e5_F3` (pad 6-14), 4 kPa | -2 | -16.5 | -3.8 | -2.9 | +10.2 | +5.0 | mids right, louder; the excess is 2-4 kHz |
| C3 `bare_F3`, 5 kPa | +37 | -15.2 | -1.8 | -4.3 | +13.2 | +12.2 | no damping: mids right, the top up |
| D3 `pad3-11_c1.4e5_F4`, 5 kPa | -36 | -18.7 | -3.5 | +0.8 | +6.7 | +1.2 | a looser lip and more breath: mids back, but flat |
| D3 `pad3-11_c1.4e5_F4`, 4 kPa | -64 | -19.0 | -16.5 | +2.1 | +6.4 | +0.4 | 1 kPa of breath is worth 13 dB at 1-1.4 kHz here |

What these suggest, none of it tested as a hypothesis:

- **The damping's size and its place trade the mids against the top at different rates.** Less damping
  (Gazengel's weakest lip, c 6e4) and a pad a little further back both bring 1.4-2 kHz back faster than
  4-8 kHz. The cost shows first at 2-4 kHz. On E2 the weak damping at 3-11 mm gave no whole note at 3.5 or
  4.5 kPa (B-203), so it is not a setting for every note.
- **More breath at a looser lip** raised D3's mids without the top, and C3's pitch rises 30-40 c per kPa, so a
  looser lip with more breath can stay in tune. That is how players describe loud playing. No pad3-11 run has
  gone above 5 kPa.
- **D3's firm lip is paying for the tube.** Main's tube plays D3 75-100 c flat passively (so are A2, A#2, D#3,
  F3: B1's fit), the lip's force was raised to pull it up, and the mids went with it. Judge those notes on the
  tuned tube (`main_bassoon(tuned=True)`, `scripts/woodwind/bassoon_tuning.py`), not by squeezing.
- The small signal agrees in kind (c 1e5; the response at 1 kHz / 4 kHz re the bare reed's static): pad
  9-17 mm -2.7 / -15.7 dB, 6-14 -8.3 / -10.0, 3-11 -15.0 / -11.9. Further back spares 1 kHz and still cuts
  4 kHz. Played, E2's top came back as the pad moved back (+7.9 at 3 mm, +15.8 at 6 mm), so the small signal
  is a guide, not the answer: the top is made at the beating reed's edges.

## The steps

### 0. Close the tool's gaps (no physics; an hour)

- **A reference for any note.** `onset` and `run` read TinySOL's clips from
  `reports/woodwind/bassoon/soft_seal/listen/<note>/`, which has five notes. Load any note with
  `bassoon_reed_dyn_listen._tinysol(note, dyn, dur_s)` (it handles the as-recorded and the retuned files) and
  measure it with `bassoon_seal_vs_sphere.clip_bands` on a -20 LUFS clip, as the five were.
- **Several notes in one call.** `onset` takes one note; concurrent calls each rewrite `onset.json` (no row
  was lost, but it is a race). Give it `--notes` with a per-note force rule, or one JSON per note.
- **The listening set as a command.** `listen/` was assembled by hand: clips copied from `onset/<note>/`, the
  first 60 ms cut (the simulation's start click), a 20 ms fade-in, re-normalised to -20 LUFS; TinySOL's clips
  untouched. The picks are in the study's README. Make it a `listen` command so the next set is reproducible.
- Re-run `check` after any edit to `TissueReed` (with no pad the dense step must equal the engine's).

### 1. The range at the setting that works

- **Notes:** B♭1 to F3 chromatic first (20 notes, the range B3 scored), then up to C#4 (the tuned
  instrument's range).
- **The start per note:** `pad3-11_c1.4e5`, the lip at 0.7 / 0.8 / 0.9 x Grothe's paired pp force, the breath
  at 3 and 4 kPa, tongued, 1.5 s. 6 runs a note, 120 runs: ~9 batches of 14, about an hour if they sound.
- **Then trim** each note's force for pitch (±15 c), as B-203 did.
- **Score a whole note** (the regime held over the sustain, not the attack), the cents, the level, the bands
  against TinySOL's ff, the reed's shut share. Screen the clips with
  `scripts/woodwind/sound_describe.py <folder> --midi <n>`. It can't judge C2 or E2 (it calls TinySOL "below"
  there too), so expect that below ~G2.
- **Report** a table of all the notes: which play, in tune, with the top down, and which don't and why (the
  tube's pitch, the octave, silence). The five stuck notes go to the tuned tube before any conclusion.
  `bassoon_onset_bisect.run_one`'s `tube` knows `main`, `design-<name>` and the test tubes; the tuned
  instrument would be a new case, so read `bassoon_tuning.py` (`play_tuned`) first.

### 2. The ff's mids

**The target, per note:** 1-1.4 kHz and 1.4-2 kHz within ±4 dB of TinySOL's ff, 2-4 kHz and 4-8 kHz no more
than +6 dB over it, within ±15 c, and at least 6 dB louder than the damped lip's own pp (B-204's points). The
players' range is 11-17 dB (H0).

In order of cost, on C3, G2 and D3 (plus any note step 1 finds thin):

1. **The breath upward** at B-203's points and one step looser: 4, 5, 6, 7 kPa. One batch. Loud runs are the
   fast ones.
2. **The map:** the pad's start (3, 4.5, 6 mm) x the damping (6.1e4, 1.4e5, 3.1e5 Pa s/m: Gazengel's three
   lips) x three lip forces x the breaths that spoke. About 100 runs a note; go coarse first and refine where
   the target is nearest. Plot or tabulate the mids' gap against the top's excess: the question is whether any
   point meets the target, and along which knob the trade is best.
3. **If no point meets it, the lip's shape,** each one a sourced or labelled change to the wrapper:
   - a graded pad (the damping following the lip's contact pressure, not uniform);
   - the two lips at different places (the user's embouchure video, 2026-12-08: "the bottom lip ... the
     primary support for the reed and the top lip is just simply covering the reed"; the tool has `one` for
     one blade only, and small signal said one blade alone gives no shelf, B-197);
   - the static lip moved with the pad (`x_lip_mm`, `overbite_mm`, `upper_share` in
     `bassoon_shell_play.build`'s `var`; each value is a new reed build, cached). So far only the damping
     moved; the spring stayed at Grothe's 10.75 mm.
4. **Say which harmonics are missing** before building anything in 3: on C3, 1-2 kHz is h8 to h15. Compare
   them one by one with TinySOL's and with the bare firm note's, at like level.

Then **the dynamic range** with the loud note found: the same lip from B-204's pp points to it, per note.

### 3. For the ear, and the record

- A listening set per note at -20 LUFS: the old ff, the damped lip's medium note (B-203), the new loud note,
  its pp, TinySOL's ff and pp. Invented single notes are right here; a short phrase only once notes behave.
- Every result into `docs/woodwind/double_reed/` as it lands: LEDGER rows from B-205, FAMILIES 1 / 4 / 9,
  OPEN A12, the README's state, NEXT_STEPS, TOOLS H; the study's README.

## Rules that bit last time

- **Never compare tops across embouchures or levels.** The top's hunt played every ff at Grothe's loose
  artificial-mouth lip forces (0.17-0.58 N on C2 / E2); a firm lip alone is worth 4-13 dB at 4-8 kHz (B-202).
  Every damped run needs its bare control at the same force and breath.
- **Run times:** 8 physical cores, 14 jobs. A sounding 1.5 s note takes 4-7 min; a silent or near-threshold
  one ~3 x that. `run` prints only at the end, `onset` prints a line a run. Pick breaths that speak, and don't
  batch blind. BLAS is pinned to one thread by the script.
- **One run each so far.** Before a claim about a note, a second run at a neighbouring breath; before a
  default, seeds, phrases and slurs.
- **Lip mass is not a lever** (B-200: 1-3 dB, flattens the pitch), nor a one-way lip (B-196), nor a gentle
  onset (B-201: still a jump). Don't retry them.
- **No default changes, nothing adopted without the user's ear.** The pad inside `ShellReed` is a new reed
  build and a later step, the user's call.
- Commit only when the user asks.

## Paste-ready prompt

```
Continue the bassoon's damped lip. Read docs/woodwind/BASSOON_LIP_HANDOFF.md first, then
docs/woodwind/double_reed/ (README, OPEN A12, FAMILIES 1 / 4 / 9, LEDGER B-195 to B-204) and
reports/woodwind/bassoon/lip_follow/README.md. Then carry out the handoff's steps in order: 0 (the tool's
gaps), 1 (the damped lip over the range, Bb1-F3 first, then to C#4; the tube's stuck notes on the tuned tube),
2 (the ff's mids: the breath upward, then the map over the pad's place, the damping, the lip's force and the
breath on C3, G2, D3; the lip's shape only if no point meets the target). Estimate each batch's time from the
handoff's rates before starting it, keep a bare control at every embouchure, change no defaults, don't edit
shell_reed.py or reed_shell.py, and write every result into docs/woodwind/double_reed/ (LEDGER from B-205) as
it lands. Finish with a listening set per note at -20 LUFS, screened with the describer, and a report of what
plays, what doesn't and why. Work through it without stopping for me unless something needs my ear.
```
