# Why our pp jumps to beating, and what a human adds (2026-12-08)

The human-pp work (docs/woodwind/BASSOON_HUMAN_PP_HANDOFF.md) after H1-H4 were all negative. The user:
relax the constraints to find the principle, then bring them back. Tools: `scripts/woodwind/bassoon_hb.py`
(`hb`: harmonic balance with all harmonics to 6 kHz, the branch followed in the fundamental's amplitude;
`twin`: the same model in time, McIntyre-Schumacher-Woodhouse's reflection function, the breath held with
turbulence from rest; `modes`: each resonance's own threshold). The model is lumped on purpose: Grothe's
static law (main's pp reed), its area following the static law through a response D(f), main's tube with
the reed channel and Grothe's Veq. Seconds a point; the shell is ~60-90 s a note.

## 1. The quiet branch exists and is unstable

`hb` on E2, the reed quasi-static (`hb_e2_reeds.json`): the note's branch is **direct** from 1.97 kPa and
stays non-beating to 3.83 kPa (a / pm 0.75); its 1-1.4 kHz band rises with the swing, and at a / pm
0.3-0.5 it sits 9-15 dB under the beating state's (H0: TinySOL's band rises 10-17 dB pp -> ff; the
radiation's transfer cancels in a difference on one note). So the model has a real pp's state.

`twin` at 2.0 kPa (`twin_t1.json`): it doesn't stay there; it goes to the octave, beating, in 0.25 s.

## 2. Why: the higher resonances start first

`modes` (`modes_engine.json`): on every note but F3 the fundamental's impedance peak at the reed is the
lowest (E2 113 MOhm against 202 / 242 / 195 for the 2nd-4th), so the 2nd-4th resonances reach their
thresholds first (E2 1.80-1.83 kPa against the note's 1.97; C2 1.88 against 2.18; A#2 1.31 against
1.39). When the note's small branch is born the rest state is already unstable; the instrument escapes to
the large beating branch where the harmonics cooperate.

**With a quasi-static reed the first resonance to go unstable is the tallest peak, whatever the static
law** (the reed's negative conductance is the same at every frequency). That is why every static lever
failed: H1-H4's hysteresis, cane, gamma, single reeds; this session's film, side squeeze and the
overbite's statics (../overbite/, ../human/README.md). It is also why Grothe's artificial mouth beats at
its softest (pp_regime/README.md): its lip is a rigid rib under rubber. Grothe's measured wall loss
(`--wall grothe`) lowers the first peak most (E2 113 -> 44 MOhm): worse.

Only something frequency-dependent can reorder the thresholds: the reed's response D(f).

## 3. The reed lab's cliff, explained

| E2, D(f) | thresholds 84 / 169 / 245 / 333 Hz, kPa | first |
|---|---|---|
| quasi-static | 1.974 / 1.829 / **1.801** / 1.835 | 3rd |
| the lab's damped-mass lip, 500 Hz Q 0.5 | **2.117** / 2.369 / 3.010 / 4.603 | the note |
| 1000 Hz Q 0.5 | 2.009 / **1.956** / 2.068 / 2.364 | 2nd |
| a pure delay, 100 / 200 us | the 3rd / the 2nd first | |

That matches the reed lab (reed_lab/README.md): its 500 Hz Q 0.5 lip "all but stops shutting", its 1000 Hz
Q 0.5 lip shut 21 % and was bright. Its darkness ("a bassoon that's missing the nasally mids") is the
low-pass: by 1 kHz that reed doesn't move, and on a non-beating branch each harmonic is made from the ones
below it, so the loss compounds (at a / pm 0.6 the 1-1.4 kHz band is 32 dB under the quasi-static reed's
for a response only 6 dB down there).

## 4. A two-rate reed holds a pp with mids

A lip with mass holds the blade for fast motion (only the free tip moves) and yields slowly: a shelf, D =
rho + (1 - rho) L(f), L a damped mass's low-pass (`s<rho>m<f>q<Q>`; the reed lab measured a relaxed human
lip at 1.4-3.4 x fast over slow from 400 to 1000 Hz, rho 0.3-0.7). The thresholds (`bassoon_hb_shelf.py`, 8 notes):
rho 0.5, 150 Hz, Q 0.5 puts the note first on 8 / 8 by 8-20 %, |D(1.2 kHz)| 0.49.

The twin on E2 (`tw_E2_*.txt`), held breaths 2.2-3.2 kPa, re the quasi-static reed's beating state at
3.0 kPa (same reed, same tube):

| two-rate lip | state | band 1-1.4 kHz | f^2-weighted level |
|---|---|---|---|
| rho 0.5, 250 Hz, Q 0.5 | the note, never shuts (from 2.5 kPa) | -11..-14 dB | -5..-7 |
| rho 0.6, 150 Hz, Q 0.5 | the note, never shuts | **-15..-16** | -7..-8.5 |
| rho 0.7, 150 Hz, Q 0.5 | the note, never shuts (3.2 kPa: the octave) | -9..-14 | -6..-7 |
| rho 0.8, 150 Hz, Q 0.5 | the note, never shuts to 2.5 kPa | -6..-7 | -5 |
| Q 1 | the note, touching from 2.8 kPa | -7..-11 | -4..-8 |

H0: band -10..-17, level -11..-17. The brightness is a real pp's; the level reference is unfair (the pp
reed at a pp breath, not an ff embouchure). The lumped law's ff reed doesn't sound at Bn1's ff breath
(its operating points aren't calibrated to the player), so the dynamic range is for the shell.

`hb` says why these states start with a jump: the shelf makes the note's branch inverse (E2, rho 0.5: the
fold at 2.31 kPa, stable from a / pm ~0.65), the stable part non-beating up to closure. A real pp also
starts from a tongued attack, not from rest; whether the jump matters is for the ear.

## 5. The shell's own response under lips with bodies

`bassoon_hb_lips.py` (6 min): the seam shell's small-signal area response (`ShellReed.area_response`,
phase included) at E2's pp rest slit, D(f) = its ratio to the static, fed to the thresholds of 8 notes.
Lips: the rig's one; a player's two at 10.75 mm; the overbite with the upper lip at half the lower's force
0 or 4 mm further back. Bodies behind each lip's cushion: Gazengel 2007 Table 1's human lips (small /
medium / high force: 6.3 / 2.0 / 2.0 g, 5.8 / 13 / 29 N s/m, 300 / 55 / 11 um/N), then relaxed (6.3 and
20 g, 30 and 100 N s/m, 100-1000 um/N).

| lips | body | note first on | |D| at 100 / 250 / 500 / 1200 Hz |
|---|---|---|---|
| one (the rig) | any | 0-1 / 8 | ~1.0 / 1.0 / 1.1 / 0.8-0.9 |
| two | none | 0 / 8 | 1.00 / 1.02 / 1.09 / 1.81 |
| **two** | **human, small force** | **6 / 8** (A#1 -0.11, C2 -0.07) | 1.02 / **0.66** / 0.76 / 1.33 |
| two | human, medium / high | 1 / 0 | 0.99 / 0.97 / 0.97 / 1.54 |
| two | heavier, damped (30-100 N s/m) | 0-1 / 8 | 0.7-0.9 flat to 500 Hz |
| overbite 0 mm, upper half force | human, small | 6 / 8 | as two |
| overbite 4 mm | human, small | 5 / 8 | 1.02 / 0.79 / 0.90 / 1.49 |

- **Undamped, the shell's response rises with frequency** (the reed's own resonance near 2 kHz): it favours
  the higher resonances more than a quasi-static reed would. That is the rig's reed: it can't hold a pp.
- **A player's two relaxed lips make the two-rate shape**: a dip at 250 Hz (0.66), the mids back by 1.2 kHz.
  One lip doesn't, whatever its body (the user, 2026-12-08: the top and bottom lips each press, differently).
- The stiff lips (Gazengel's medium and high force) don't; heavily damped ones lower the response evenly
  (their transition under the note). `bassoon_shell_play`'s "human auto" puts pp on the *high*-force lip
  (Grothe: pp takes ~40 % more lip force), which is why the earlier two-lip onsets stayed inverse
  (deep_reed/README.md): the relaxed lips at pp were never run on the tube.
- A#1 and C2 still fail: their 2nd-3rd resonances (115-200 Hz) sit under the lip's dip.

## 6. On the tube with two relaxed lips, and the onset's kind

The shell with a player's two lips, Gazengel's relaxed body (`bassoon_shell_onset.py --player --body
"human small"`, deep_reed/onset.json "player_small"; 11 min), against the same with "human auto" (pp's
stiff lip): 1-4 dB darker above 1 kHz and quieter (C3 -27 against -23.5 dB), D3 and F3 whole from 1.0 /
1.4 to 2.5 kPa, never shut; but every note still jumps from silence to a swing of 1.0-1.6 pm. The shell's
response under these lips dips to 0.66 at 250 Hz but rises to 1.33 at 1.2 kHz (the reed's own resonance
near 2 kHz, lightly damped); a measured real reed (the oboe's, OBOE_REED_RESPONSE_PLAN R0) is flat to 1.7
kHz.

The lumped model says why it still jumps: the two-rate reed at Q 0.5 makes the note first but its branch
inverse. Near the Hopf point (`hb`, E2, pm(a) - pm_Hopf at a / pm 0.09):

| D(f) | margin (note first if > 0) | branch |
|---|---|---|
| quasi-static | -0.09 | direct, +26 Pa |
| two-rate rho 0.5-0.7, 150 Hz, Q 0.5 | +0.05..+0.20 | inverse, -6..-25 Pa |
| rho 0.6, 150 Hz, Q 1 | +0.44 | -2 Pa |
| rho 0.6, 150 Hz, **Q 2** | +0.67 | **direct**, +1 Pa |

The twin on E2 with the less damped lip: **a graded branch, played by the breath, no jump**:

| two-rate lip | 2.00 kPa | 2.15 | 2.30 | 2.50 |
|---|---|---|---|---|
| rho 0.6, Q 1.5 | prms 0.26 pm, level -27 dB, band -48 | 1.08, -8, -10 | 1.14, -7.5, -8 | shuts 3 % |
| rho 0.6, Q 2 | 0.70, -14, -40 | 0.97, -9, -17 | 1.06, -8, -11 | shuts 3 % |
| rho 0.5, Q 2 | 0.57, -18, -44 | 0.87, -11.5, -26 | 0.99, -9.5, -16 | +789 c (the lip's resonance) |

(level f^2-weighted, both re the quasi-static reed's beating state at 3.0 kPa.) The quiet end is ~10 dB too
dark for its level (H0: the band falls about as much as the level; here 2-3 x as much), and above 2.5 kPa
some lock to the lip's own resonance (the reed lab's Q 4 failure). Gazengel's relaxed lip is itself a
resonance at ~116 Hz, Q ~0.8 (6.3 g, 300 um/N, 5.8 N s/m); the window here is that lip with about half its
damping (~3 N s/m, under his human range 5.8-29: provisional). On the shell: `--body-mkc 6.3 3 300`.

The lips' place (the shell, two relaxed lips at E2's rest slit; scratch `lip_bodies2.py`):

| lips from the tip | |D| 250 Hz | |D| 1.2 kHz (eta x1 / x4) | note first on |
|---|---|---|---|
| **7 mm** | **0.52** | **0.87** / 0.72 | 6-7 / 8 (A#1 a near tie, -0.01..-0.05) |
| 10.75 mm (Grothe's rig) | 0.66 | 1.33 / 0.89 | 6 / 8 |
| 14 mm | 0.82 | 1.99 / 1.02 | 4 / 8 |

Nearer the tip, two relaxed lips give the shell the two-rate shape the lumped model asks for: half by
250 Hz, near flat to 1.2 kHz, no rise on the reed's own resonance. Twice the lip's radius helps slightly;
the reed's damping x4 removes the 2 kHz rise.

## 7. What it says

- **The principle: a quiet pp needs the reed's response to fall ~1.5-2 x between the note and its 2nd-4th
  harmonics, and to keep about half of itself at 1-1.4 kHz.** The first holds the note against the taller
  higher resonances, the second keeps the mids. A lip with mass, damped (Q ~0.5-1), yielding slowly and
  holding fast, gives both; an artificial mouth's rigid lip gives neither, and the shell's rig lips make the
  response *rise* with frequency (the reed's own resonance near 2 kHz; deep_reed/player.json V8).
- On the shell, a player's two relaxed lips (Gazengel's softest) give that response on 6 of 8 notes;
  the rig's one lip never does. Next: the shell on the tube with them (`bassoon_shell_onset.py --player
  --body "human small"`), then H5. (Superseded by section 8: three conditions, not two.)

## 8. The lag, the lips tuned per note, and what the shell still does (evening)

**The onset's kind is set by the response at 2 f1.** The branch near its Hopf point to a / pm 1.2
(`bassoon_hb_kind.py`; pm(a) / pm_Hopf - 1 at the largest swing, > 0 graded):

| response | note | margin | D(2 f1) | pm(a 1.2) |
|---|---|---|---|---|
| quasi-static (the rig's shell) | E2 / C3 | -0.12 / -0.05 | 1.02 / 1.05, 0 deg | +56 % (a 0.8) / +117 % |
| shelf rho 0.5, 150 Hz, Q 0.5 | E2 | +0.20 | 0.53, -25 deg | fold to -7.5 %, inverse |
| shelf rho 0.6, 150 Hz, Q 2 | E2 | +0.68 | 0.71, -61 deg | +14 % |
| **a pure lag, 0.6 ms** (\|D\| = 1) | C3 | +0.33 | 1.00, -58 deg | **+16 %** |
| a pure lag, 1.0 ms | E2 | +0.39 | 1.00, -60 deg | +18 % |
| the shell, two relaxed lips at 7 mm (6.3 g, 300 um/N, c 3) | E2 | +0.58 | 0.86, -56 deg | +20 % |
| same lips | C3 | +0.68 | 0.47, -10 deg | -1.4 %, inverse |

A lag alone (the magnitude flat) both starts the note first and makes its branch graded: the measured
real reed's response (the oboe's, OBOE_REED_RESPONSE_PLAN R0) is flat with a 15-35 deg lag. Over 20
responses the branch is graded when |D(2 f1)| >~ 0.7 with a lag >~ 35 deg; a small |D(2 f1)| (<~ 0.55)
gives a flat or inverse branch whatever its lag.

**The lips tuned per note** (`bassoon_hb_liptune.py 7`, lip_tune_x7.txt / .json: 90 bodies, 3 masses x
5 compliances x 6 dampings within and below Gazengel's ranges, 8 notes): the lag at 2 f1 is largest
with the lips' resonance between f1 and 2 f1, lightly damped (c 2-5.8 N s/m). Gazengel's softest
(6.3 g, 300 um/N, 116 Hz) suits E2-A2 (margins +0.4..+0.7, lag 40-56 deg); C3-D3 want a stiffer lip
(~180-230 Hz: 4 g, 120 um/N, margin +0.16 / +0.38, lag 39 deg, graded +12 / +24 %); A#1 wants a lip
softer than his softest (no body in range starts it first; best +0.04). |D| at 1.2 kHz 0.84-0.88
under the soft lips (the mids kept). The rule a player would follow: **soften the lips as the note
falls, keep them lightly damped.**

**The two lips pressing differently** (`bassoon_hb_unequal.py`; the upper lip's force a share of the
lower's, the upper 2 mm behind to 2 mm ahead): the share shapes the reed's high end. Equal forces damp
the reed's own resonance near 2 kHz (|D| 2.2 -> 1.2 at 2 kHz, 1.04 -> 0.76 at 1.3 kHz, 250 Hz dip
0.48 -> 0.37); the lower lip doing the work (share 0.25) brings the bright rise back. Grothe 2012: "the
usage of an upper lip will provide additional damping". The offset changes little (+-2 mm).

**On the tube** (the shell, each note's tuned lips, breaths 0.88-1.26 x its Hopf point;
shell_onset_tuned_*.txt, onset.json tuned_*): **still a jump.** C3 and D3 show a small state at
threshold (0.04-0.05 pm, "note/none"), then at +4 % breath the full swing (0.9-1.0 pm, -27 / -21 dB);
E2 silent to 1.78 kPa then 1.45 pm; G2 full from 1.41 kPa (below the lumped Hopf point). The
harmonic balance agrees in kind: even graded, these branches cover the whole swing in +5-24 % of
breath, while a player's pp to ff spans +70 % (Bn1 1.6 -> 2.7 kPa) and 17 dB. The quasi-static reed's
branch is 5-10 x less steep (+56..+117 %) but starts the octave first.

**What it says.** Three conditions, not two: (1) the note's resonance first (the response falling from f1
to 2-3 f1, or lagging), (2) a graded branch (|D(2 f1)| >~ 0.7 lagging >~ 35 deg), (3) a *shallow*
branch: the swing grown over tens of percent of breath, as the quasi-static reed's is. Tuned lips give
(1) and (2) on 7 / 8 notes; nothing found yet gives (3) with (1). A guess, untested: the quasi-static
branch is shallow because the octave's own threshold is near (margin -0.05..-0.12), the 2nd harmonic
soaking up the growth. A response that starts the note first by only a few percent (margin 0 to +0.05) and keeps
|D(2 f1)| ~ 1 may keep it shallow: the pure 0.3 ms lag on E2 (margin -0.04) is the nearest case
measured, and it folds.

**Short lags** (pure delays, |D| = 1; kind_short_lags.txt; pm(a) / pm_Hopf - 1 at a / pm 1.0 / 1.5):

| note | 0.15 ms | 0.25 ms | 0.4 ms |
|---|---|---|---|
| C3 | -0.01, -15 deg: +22 / +51 % | **+0.02, -24 deg: +27 / +59 %** | +0.10, -39 deg: +5 / +21 % |
| D3 | +0.01, -16 deg: +16 / +41 % | **+0.05, -27 deg: +19 / +45 %** | +0.15, -42 deg: +2 / +19 % |
| G2 | -0.06 | -0.04 | +0.01, -28 deg: +9 / +15 % |
| E2 | -0.07 | -0.05 | -0.02, -24 deg (dips at a 0.67) |

(margin, the lag at 2 f1: the branch's rise.) On C3-D3 a lag of 24-27 deg at 2 f1 starts the note first by
2-5 % and keeps the branch 2-3 x shallower than the tuned lips', all three conditions met in the lumped
model (+45-59 % of breath over the swing, a player's +70 %). The lag that does it is the real reed's
measured one (15-35 deg). The more the lag, the steeper the branch: the note just first is the shallow
one. E2 and G2 need a longer lag to go first, and there the branch steepens or dips (their octave
resonance is relatively taller). Open: which physical reed and lip give a small lag with a flat
magnitude (the tuned lips give a lag with a 2 x dip; wet cane's loss angle is too small, H4).

## 9. The three conditions built in: a magic lag on the shell, and the practising player

The user (evening): build the conditions into the model any way, hear whether it works and sounds
natural; and a player that practises, walking its embouchure while the note sounds ("it's hard to
start a note at pp").

**The magic lag** (`bassoon_shell_play.Lagged`, `bassoon_shell_onset.py --lag-us`; not physics). The reed
feels the pressure late. A lag on the whole band blew the reed up at every breath (C3 0.25 ms: swings of
8-9 x the breath): at the reed's own resonance (~2 kHz) 0.25 ms is half a cycle, and the lag turns its
damping into drive. HB never saw it (that loop isn't a tube mode). Limited to the band under 800 Hz
(D(f) (1 + L(f) (e^-iwt - 1)), L a 2nd-order low-pass), on the player's pp lips (shell_onset_lag_*.txt,
onset.json lag_*):

| note, lag | onset |
|---|---|
| C3, 0.25 ms | **a quieter state first**: 1.2 kPa 0.29 pm at -41 dB, then 1.3 kPa 0.85 pm at -30 dB (the 1st hint of a graded start on the shell; it may still be growing at the end of the run) |
| C3, 0.4 ms | squeals near +3400 c from 1.0 kPa (the lag destabilizes the reed's own resonance) |
| D3, 0.25 ms | a jump at 1.5 kPa to 1.0 pm |
| E2, 0.45 ms | no clear pitch ("none") from 1.3 kPa |

The lumped model's margins for these were +0.01..+0.04: on the shell, whose dynamics differ, they
don't carry. The magic lag doesn't fix the shell cleanly.

**The practising player** (`bassoon_practice_live.py`; the user's idea: walk the embouchure *while the
note sounds*, as a human practising, since a pp is hard to start). One long note on the deep shell
reed: it starts at mf (Bn1's mf breath, Grothe's mf lip force, two relaxed lips at the rig's 10.75 mm,
Gazengel's 'human small' bodies), then every 0.31 s tries a move (ramped 40 ms, settled 120 ms, heard
150 ms) of the breath, each lip's press through its body (`ShellReed.set_lip_press`, new: the upper and
lower separately) and the lips' tension and damping (`ShellReed.set_lip_body`, new), and keeps it if
it sounds closer to a human pp. The live ear hears the mouthpiece pressure against the same note's ff
heard the same way (the radiation is linear: a band's pp re ff is the same at the reed as in the room):
the level -17..-11 dB re ff, the 1-1.4 kHz band -34..-21 re ff's (H0's level fall plus its band growth),
the note (odd harmonics present), never shut, steady. 16 s of practice, then it holds the best it found
for 3 s; the held end is judged offline on the radiated sound as every run is. Seeded; ~20 min a
session, 12 in parallel.

| note, seed | trials heard ok / not the note / silent | held end, radiated: re our ff | > 1 kHz re TinySOL pp | describer |
|---|---|---|---|---|
| **D3 s1** | 50 / 0 / 4 | **-16.8 dB** | **+3.3 dB** | note, 5 c flat, steady |
| **G2 s2** | 33 / 18 / 3 | **-17.3 dB** | **-1.8 dB** | note, 20 c sharp, steady |
| C3 s1 | 45 / 0 / 9 | silent (the best state lost on the way back) | | |
| C3 s2 | 30 / 14 / 10 | -11.3 | +13.2 | octave |
| D3 s2, E2 s2 | | silent | | |
| E2 s1, G2 s1 | | -14.6 / -12.5 | +10.8 / +12.3 | octave |

(The start, mf: -2.3 / -2.7 dB re ff live, the band -15 dB. The human target: -11..-17 dB, within ~5
dB of TinySOL's darkness; today's onset tests: -5..-7 dB, +9 dB too bright.) **Two notes reach the
human pp, level and darkness both, for the first time on the deep reed.** The embouchures found:

| | breath | the lips' press: lower / upper | lips' spring, damping | Bn1 pp breath, Grothe pp lip force |
|---|---|---|---|---|
| D3 | 1.73 kPa | +430 / +186 um | 6.9 kN/m (145 um/N), 2.0 N s/m | 1.96 kPa, 5.4 N |
| G2 | 1.27 kPa | **+703 / -182 um** | 5.3 kN/m (189 um/N), 29 N s/m | 1.76 kPa, 5.1 N |

Below the measured pp breath, the lower lip pressed much more than the upper (G2: the upper eased off):
the user's "the top and bottom lip can apply pressure differently". (The lips' damping went to the
ends of its range, 2 (provisional) and 29 N s/m (Gazengel's top): not one rule yet.)

**Not luck, not hysteresis** (`--replay`, replay_run1.txt): each found embouchure played again, eased into
from mf over 1 s or 0.3 s, or **started cold** with no mf before, lands on the same state (D3 -16.8 dB /
+3.3, G2 -17.3 / -1.8, all six). The cold starts speak with a short blip (D3: a 60 ms twelfth; G2: 0.5 s
in-between) then the note. C3's found state replays at -9.4 dB, +8 dB (plays, too loud and bright);
E2's is the octave. Listening (-20 LUFS; TinySOL's pp first, then ours cold, eased in from mf, and the
end of the practice session): practice/listen/D3_*.wav, G2_*.wav; the whole sessions (the search
heard): practice/live_<note>_s<seed>.wav.

## 10. All the notes, and the tone (night, 2026-12-08)

### The ear, fixed

Run 2 (the 16 other notes) crashed on C2 (TinySOL has no C2 pp: the held end now falls back to Iowa, RWC,
Philharmonia) and showed the ear's faults: A#1 s1 held a doubled period that the ear called the note
(`sub_share`, the energy between the harmonics, now counts), B1 started in the octave and never left (a
flat penalty: now graded), bests were lost on the way back (a rejected move now ramps back and re-listens).
The ear now judges the radiated bands re < 500 Hz against the players' (TinySOL..Iowa +-3 dB) through the
note's own mouthpiece-to-room transfer (measured on our ff; the radiation is linear).

**A bug that hid a third of the notes:** the ear's f0 was the peak bin of a 0.15 s window (6.7 Hz coarse)
and the harmonics were read at multiples of it, the error growing with the harmonic. On F#2, G2, A2, A#2,
D#3, E3, F3 the ff references read "not the note" (harm_share ~0) and their bands came out -20..-45 dB.
`comb_f0` (the f0 whose first 8 harmonics carry the most, to 0.5 c, zero-padded) fixes it (synthetic notes
58-175 Hz, +-40 c: harm_share 0.99, octave odd 0.00). The ff references were measured again (`EAR = 2`);
where the ff lips don't start the note, the ff breath on the mf lips (`ff_mf`). **No ff on either lips:
F#2, A2, D#3** (today's reed); those notes have no reference and aren't practised.

### The tone at ff, today's reed against the players

`bassoon_practice_summary.py --ff`: the radiated ff's bands re < 500 Hz minus the players' ff (the mean of
TinySOL and Iowa), median over the notes that sound (dB):

| reed | notes | 0.5-1 kHz | 1-1.4 kHz | 1.4-2 kHz | 2-4 kHz |
|---|---|---|---|---|---|
| today's (two relaxed lips, 'human small' bodies) | 17 | +0.6 | +3.5 | **+7.2** | **+10.9** |
| lip_loss 1 | 17 | +0.2 | +5.1 | +7.5 | +10.1 |
| lip_loss 3 | 15 | -1.0 | +3.7 | +5.9 | +8.3 |

The mids at ff are right; the fizz is above 1.4 kHz (the earlier finding, reed_to_room/README.md).

### The lips' tissue loss (`ShellReed.lip_loss`, new, off)

The cushion between each lip's body and the blade is a pure spring today. A lip is lossy: Gazengel 2007's
lips as bodies are near critical (zeta 0.64-1.08, a loss factor 2 zeta ~1.3-2.2). Each reduced mode gains
lip_loss x its cushion stiffness / omega (hysteretic, diagonal). Small signal (`bassoon_lip_loss.py`, D3,
the practice's reed): the slit's response re 100 Hz

| lip_loss | 500 Hz | 1 kHz | 1.4 kHz | 2 kHz | 3 kHz |
|---|---|---|---|---|---|
| 0 (today) | -1.6 dB / +3 deg | +0.7 / -2 | +4.3 / -12 | **+9.3 / -110** | -7.0 / -157 |
| 1 | -1.6 / 0 | +0.3 / -11 | +2.8 / -29 | +3.5 / -94 | -7.5 / -141 |
| 3 | -1.8 / -5 | -0.9 / -25 | -0.6 / -46 | -2.4 / -84 | -9.1 / -118 |

At 3 the reed's own ~2 kHz resonance is gone and the response is flat with a growing lag: the measured real
reed's shape (the oboe's: flat to 1.7 kHz, 15-35 deg). **On the tube it buys 1-2.5 dB** of the fizz (table
above), and three more notes lose their ff.

### Where the fizz is made (`bassoon_fizz_split.py`, D2 ff, the brightest)

The bands re < 500 Hz of the slit's area S, its speed from the drop v = sqrt(2 dp / rho), the flow q = S v,
the mouthpiece pressure, and the radiated:

| D2 | 0.5-1 kHz | 1-1.4 kHz | 1.4-2 kHz | 2-4 kHz |
|---|---|---|---|---|
| S | -15.3 | -17.0 | -20.4 | -36.5 |
| v | -15.1 | -24.7 | -32.9 | -36.2 |
| q | -8.1 | -12.5 | -14.7 | -22.4 |
| mouthpiece | -10.9 | -27.4 | -30.0 | -34.1 |
| radiated | +1.5 | -9.3 | -14.9 | -16.8 |
| the players' ff | -11.5..-5.5 | -23.8..-16.3 | -33.4..-28.0 | -41.0..-29.0 |

- **Not the slit's shutting corner.** S rounded where it shuts (open loop, S -> sqrt(S^2 + e^2) - e) takes
  0.2-3 dB off every band alike, e up to 0.2 x the median opening.
- **Not mainly the reed's resonance.** lip_loss 3 (on the mf lips, ff breath) darkens S by 4-6 dB at 1-2
  kHz and the radiated by 2.
- The flow is brighter than both its factors because its low harmonics cancel (the slit opens as the
  mouthpiece pressure rises: S and v in opposition at the playing frequency).
- The vocal tract (H3, Chen's magnitudes) moved the tone by ~1 dB.
- **The flow's fundamental.** Because S and v cancel at f1 (a quasi-static reed opens exactly as the drop
  falls), a reed that lags (the measured 15-35 deg) should cancel less and put more into the low band. The
  magic lag at ff doesn't play: band-limited (0.25 ms under 800 Hz) D2 ff is silent; whole-band with
  lip_loss 3 (the reed's resonance damped) it blows up. Not a route to the tone.
- With the lips at 7 mm (nearer the tip, a human's place) the sourced loss already flattens the response
  (lip_loss 1: +1.0 dB at 2 kHz against +6.9 without; 3: a roll-off from 1 kHz, -5 dB at 2 kHz).
  `LIP_X_MM=7 bassoon_lip_loss.py D3` -> `lip_loss_D3_x7.json`.

### Run 3: the 17 notes with an ff, the fixed ear (`--suffix _ear2`, live_run3.txt)

`bassoon_practice_summary.py --glob 'live_*_ear2.json'`. The strict pass (the note, the level in -17..-11
re ff, > 1 kHz within 5 dB of TinySOL, **and no band more than 3 dB outside the players'**): **0 / 34**.
By run 1's pass (without the bands): **D3 s1** (-13.4 dB, +2.2), **F3 s1 / s2** (-14.4 / +0.1, -13.9 /
-3.7): 2 notes; C#3 s1 just under the band (-18.7, -1.9), s2 just over in brightness (-13.2, +5.9). Every
one of these misses the bands above 1.4 kHz by 9-13 dB: the fizz, as at ff.

- **The low register (A#1-E2) finds nothing.** The held ends: the octave, twelfth, a doubled period or
  'below' (the describer's lower regime), or the note too loud (-4..-11 dB) and +7..+19 dB bright.
- **13 of 34 held ends lost what the walk had found** (held score 60-70: silent or the wrong regime,
  including G2 and D3 s2, which run 1 held): at the walk's end the player ramped back to the kept
  embouchure from a rejected trial and held without listening; the state doesn't come back that way.
- **The pitch drifts**: the kept states sit +30..+60 c re the nominal on 15 sessions.

For run 4: the walk ends only on a state just heard and kept (within 1 of the best, up to 5 s over),
held without a move; the steps shrink to a third over the walk's last third; the ear charges the pitch
re the note's ff beyond 15 c (0.1 a cent).

### Run 4: the held end on a verified state, the pitch charged, the steps annealed (`_ear3`, live_run4.txt)

All 20 notes x 2 seeds (F#2, A2, D#3: no ff, not walked), walk 20 s. `bassoon_practice_summary.py --glob
'live_*_ear3.json'`: **0 / 34** by the strict pass, and none by run 1's either:

- **The level is reachable on the middle notes**: C3 s1 (-11.0 dB), C#3 s1 (-16.3), D3 s1 (-12.7) hold a
  whole note in H0's band; B1 s1, C#2 s1 reach it on the twelfth. G2 s1 / s2 overshoot (-19).
- **The tone misses everywhere**: on those notes the bands above 1.4 kHz sit 8-14 dB over the players'
  (C3 s1: 0, 1, 1, 14; D3 s1: 8, 0, 10, 11; C#3 s1: 0, 0, 10, 6). The fizz, as at ff.
- **Five held ends died after the walk stopped moving** (D3 s2, E2 s2, F3 s2, G#2 s2, C#2 s2: unpitched),
  though each was a state just heard and kept: the pp states found are marginal (they last the 0.15 s
  listen, not 3 s of hold).
- **The low register ends in the wrong regime** (A#1-F2: octave, twelfth, 'below'), as in run 3.

So the player's fixes didn't make a pp: what's left is the tone (no embouchure removes the fizz) and the
pp states' fragility. Run 5 (the lips at 7 mm with lip_loss 2) was stopped for the reed walk, which has
both among its dimensions.

### The reed walk (the user's idea; `bassoon_reed_walk.py`, reports/woodwind/bassoon/reed_walk/)

The random walk taken to the reed itself: an outer (1 + 4) ES over how the reed is made (its stiffness,
the grain's anisotropy, the scrape, the tip opening, the seam band, its own loss, the lips' tissue loss and
their place; sourced or provisional ranges in `STRUCT`), the practising player walking the embouchure live
on each reed (each reed needs its own embouchure). A reed's score on C2, D3, G3: the pp held at the walk's
end (the live ear's score) + 0.5 x each dB of its ff's bands beyond 3 dB of the players' ff (the fizz) +
60 for a note with no ff. Today's reed on D3 (the smoke run, a 1 s walk): 44.7 (pp 29.2, its ff +18.6 dB
over the players above 1.4 kHz).
