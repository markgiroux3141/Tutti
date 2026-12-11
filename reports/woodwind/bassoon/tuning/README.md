# Tuning the bassoon, B♭1-D5 at ff (2026-12-09)

docs/woodwind/BASSOON_TUNING_HANDOFF.md, branch `bassoon-tuning`. The user's calls: every note B♭1-D5
in tune or close at ff; tone, the fizz and pp out of scope. The instrument is the deep shell reed at its
ff embouchure with the closed chimneys on (LEDGER B-162). The Petersen tube stays the default; the
tuned instrument is a switch (`main_bassoon(tuned=True)`, `config/woodwind/bassoon_tuned.json`), and
nothing is adopted before the user's ear.

The bar: every note whole (four sustain windows on the note), within ±20 c of A440, rms ≤ 12 c, robust
(its state held within 10 c at the ff breath ±5 %). "Close" is ±35 c. Grothe 2014 Fig. 5.28's
musicians (`b3.intonation()`, re 443 Hz, shown re 440 here) are the second reference. B♭1-D5 is 41
notes (the handoff says 39).

Scripts: `scripts/woodwind/bassoon_tuning.py` (the plays, the loop, the trim, the check),
`bassoon_tune.py` (the impedance fit), `tutti/woodwind/bassoon_tuned.py` (the switch),
`bassoon_perform.py` (moving fingers), `bassoon_slurs.py`, `bassoon_legato_ref.py`,
`bassoon_listen.py`. One deep-reed note of 1.5 s takes 1.5-4 min on one core; 12 jobs in parallel.

## T0. The instrument, pinned (`t0_pin.txt`)

`play_tuned(note, body, emb)` replays B-155's chim runs sample for sample (A#1, D3, G3: identical,
max |diff| 0). The embouchure's levers: the lips' force (Grothe 2015's paired ff, or mean where the
ff reference was 'ff_mf'), both lips' press (provisional), the lips' body k / c (Gazengel 2007),
Bn1's ff breath (Fuks & Sundberg 1999).

## T1. The baseline on today's tube (`t1_baseline_summary.txt`, `pumps.json`)

Seven of 41 pass, six close, nine off, 19 give no note (C#4-D5 all, F#2 / A2 octave, A#2, D#3 -173 c,
G#3 an upper register). Six of the playing notes aren't robust. The trim's range is narrow: -400 um of
press kills most notes, +500 um raises a note 20-60 c or flips it, the breath x0.85-1.15 moves it
10-50 c (more breath sharper).

The pull (played - the passive peak, chimneys and the reed's volume in front) runs -155..+35 c and
grows with the tube's inharmonicity: from B2 up the second peak lies 86-197 c under twice the first.

## T2. The tube, first register (`t2_fit.json`, `t2_best.json`)

The maker's loop: fit the tube so each note's peak sits at its nominal less the pull, replay, re-measure,
refit (`fit_rounds`). Residuals: the played targets / 5 c, Petersen's 95 peaks x 0.3, the priors.

| round | tier | pass / 20 | within 50 c | Petersen rms |
|---|---|---|---|---|
| T1 | today | 7 | 13 | 46 c |
| 1 | global (bocal -10.5 mm, Veq 1.74 cm³) | 6 | 13 | 46.9 c |
| 1 | holes (the provisional holes' radius and chimney) | 8 | 15 | 63.6 c |
| 2 | holes | 10 | 13 | 44.9 c |
| **3** | **holes** | **12** | **16** | **46.6 c** |
| 4 | holes | 9 | 14 | 51.1 c |

Round 3 is the tube (bocal -13.9 mm, Veq 1.74 cm³). The loop oscillates from there: the pull moves
±40 c from tube to tube (B2: -50, -21, -71 c), because a note's pitch also follows its upper peaks. A
harmonic sum of |Z| predicts it no better than the nearest peak (std 40 vs 47 c over 57 plays).

- **The channel volume** (OPEN A6's lever) acts only above ~1.65 cm³: the channel (0.86 cm³) plus the
  deep reed's own pumping (0.77-0.87 cm³) already make that, so the lump is zero below it. The fit
  keeps 1.74 cm³.
- **Tier (iii), the key map's alternatives**, moves only its own notes (F# 1392: F#2 -15 c; G# 1273:
  G#2 -43 c), not the stuck five; not used.
- **D#3 and F3 don't follow the tube**: D#3 plays -104..-125 c on three fingerings whose peaks lie
  77 c apart, F3 +86 c on both of its own. They open L1-L3, Table II's measured holes. Their lever is
  the lips' force (T4).

## T3. The upper register (`t3_fit.json`, `t3_best.json`, `t3_alt_screen.json`, `t3_vent_reach.json`)

- **F#3-C#4**: the whisper pip, the four flick holes and the half holes' covers fitted on these eight
  notes, the first register held. The pip moved +20 mm (its bound, provisional) and grew 1.24x. All
  eight play whole notes within 40 c (from -72..-132 c and two upper registers). Petersen 46.5 c.
- **From D#4 up the register doesn't stand.** No allowed lever puts the target peak above a lower one:
  every WFG alternate, with any flick key added (`t3_alt_screen.json`: the best -0.5 dB), and no vent
  size inside 0.6-1.6x (`t3_vent_reach.json`: they went to their bounds and the heights fell). Veq at
  1.0 cm³ wouldn't either. C#4 / D4's second mode sits 85-130 c flat with the reed's volume in front
  (+60 / -5 c without it, range/README.md): the provisional bore's inharmonicity, which no lever here
  reaches.
- **The embouchure scan** (`t3_emb_scan.json`): at the ff lips the upper notes sound 9-21 semitones low (a
  low mode); more lip force or press silences them; on the mf lips C#4 speaks (-80 c, on its peak).

## T4. The player's trim (`t4_trim.json`, `t4_trim2.json`, the tables)

Per note: a secant on both lips' press (-400..+500 um), then the breath (x0.85-1.15); notes with no whole
note first tried six rescue presses / breaths. A second pass on the notes still off: the other lips'
force, and WFG's alternates (`t4_pass2_spec.json`).

- First register: 19 / 20 pass, C3 close (+27 c).
- The lips' force freed the stuck notes: D#3 -121 -> -38 c on the mf lips (it then passed on the ff lips
  at +500 um), F3 +86 -> +33 on the ff lips, A2 -36 -> -17 on the mf, A3 -38 -> -19 on the mf.
- Upper: F#3-C#4, D#4, G#4 pass; C#5 passes on its WFG alternate (d 1-3Eb|1-3Gs).

## T5. The check (`t5_bar.txt`, `t5_bar.json`, `t5_tuned.json`)

Each note's best whole play from T4's passes (`merge`), replayed: at the base breath, at x0.95 and
x1.05 (robust: both within 10 c of the base), on the mf reference, and on the replica tube with the same
embouchure. The tuned tube and its embouchure are written to `config/woodwind/bassoon_tuned.json`
(`design: optimized (T2-T4 ...)`), behind `main_bassoon(tuned=True)`, off by default.

| | pass (±20 c) | close (±35 c) | off | no note | robust |
|---|---|---|---|---|---|
| B♭1-C#4 (28) | 27 | 1 (C3 +27) | 0 | 0 | 18 |
| D4-D5 (13) | 3 (D#4, G#4, C#5 alt) | 1 (F4 alt -33) | 6 | 3 (G4, A4, D5) | 5 |
| **all 41** | **30** | **2** | **6** | **3** | **23** |
| replica, same embouchure | 9 | 2 | 16 | 14 | |

- rms over the 38 whole notes 32.0 c (the bar's 12 c fails, from the top); over the 30 passing 7.9 c.
- Not robust (the state moves past 10 c at ±5 % breath): D2, A2, A#2, F3, G#3, A3, A#3-C#4 in the
  low range; the breath is the lever the trim leaned on, so these sit near an edge.
- The off notes: D4 -45, E4 -54, F#4 -77 (alt), A#4 -80, B4 -127 (alt), C5 +42. The register's
  peak isn't the strongest (T3); the lips pull them toward a lower mode.
- The tube moved little: Petersen's 95 measured peaks at 46.5 c rms (the replica 45.8 c). The bocal
  is 13.9 mm shorter, the provisional holes 0.6-1.6x, the whisper pip +20 mm.
- Grothe Fig. 5.28's musicians sit beside each note in `t5_bar.txt`: they play -22..+33 c re 440 on
  their own bassoons; our passing notes are tighter than theirs, the upper notes are not.
- The trimmed embouchure on the replica tube passes 9: the tube fit carries most of the gain, the
  trim the rest (T1 7 pass with the untrimmed embouchure).

## T6. The fingers move while the note sounds

`bassoon_reed.simulate(chimneys=True)` takes moving fingerings: each hole keeps its chimney as a
T-network (inner mass, the side tube's compliance, outer mass) ended by the orifice under the cover,
blended into today's open hole once the cover is open past a quarter of the hole's area
(`MOVING_OPEN_SHARE`). Fixed fingerings take today's paths (chimneys off bit for bit; chimneys on with a
fixed fingering: the same branch). Tests (`tests/woodwind/test_bassoon_moving.py`): the shut limit against
Petersen's measured chimney resonances (544 / 552 / 1426 Hz), the open limit's inertance, moved shut /
open equal to the fixed fingering by impulse, the impedance's chimneys, the shell path.

`scripts/woodwind/bassoon_perform.py`: notes and times -> per-sample hole areas (air.py's finger
kinetics, Almeida et al. 2009; the soft landing; the half holes roll; the whisper key a key move), the
breath and the lips (30 ms ramps). A held note's areas equal the static fingering's on all 41 notes.

- The phrase's reed is built for its firmest lips. Built for the first note, D3 -> E3 pressed E3 to
  +591 um and killed it; E3 -> D3 at -572 um played.
- Each note's press is then calibrated on that reed by playing it (`calibrate`): a built-in lip force
  and a press don't trade one for one (D3 on E3's build at the estimate sat 42 c flat).

## T7. Slurs (`slurs/t7_slurs.json`, `slurs/t7_legato_ref.json`, `slurs/press_cal.json`)

Six invented phrases on the tuned tube, each slurred (one breath, the fingers moving), chimneys on and
off (`bassoon_slurs.py run`): a one-finger step (D3 E3 D3), a cross-fingering (B2 C#3 B2), a fifth
(G2 D3 G2), the octave (D2 D3 D2), across the register (F3 G3 A#3 G3), chromatic (C2-E2). Each
phrase's reed is built for its firmest lips and each note's press calibrated on it by playing
(`press_cal.json`). The reference: 141 legato transitions in Philharmonia's bassoon phrases, measured
blind the same way (`bassoon_legato_ref.py`): the glide median 55 ms (p10 30, p90 95), the click
(6-16 kHz around the change, re the new note's held median) median +6.6 dB, p90 +17, max +28.

| | whole | glide median (p10-p90) | click median (p90, max) | arrival median | |c| > 20 |
|---|---|---|---|---|---|
| chimneys on | 15 / 15 | 50 ms (40-83) | +16.2 dB (+23.7, +31.0) | 35 ms | 2 |
| chimneys off | 15 / 15 | 50 ms (42-60) | +14.9 dB (+19.7, +20.5) | 30 ms | 1 |
| Philharmonia | | 55 ms (30-95) | +6.6 dB (+17, +28) | | |

- **Every transition is whole** and lands on its note: within 20 c except D3 -> D2 (+29 c, its
  calibration's +28 on D3's reed) and C#2 -> D2 (-20 / -18 c, D2 not robust in T5).
- **The glides are a player's**, except F3 -> G3 (215 / 180 ms, a 0.3 s warble: G3 opens the whisper
  key and the half hole together). G3 -> A#3 has a short squeak (0.07 s) with the chimneys.
- **The changes click ~9 dB more than Philharmonia's**, near their p90. Two caveats: our radiated is
  dry and theirs is in a room, and ours is brighter above 1.4 kHz throughout (the fizz, out of scope).
  The chimneys add ~1 dB, mostly on the low chromatic (C2 -> C#2 +31 against +20 dB).
- describe.py reads every note below G2 as "below" (its known fault, TOOLS.md, TinySOL's notes too), and
  the arrival tracker misses there; arrival is measured on 9 of 15.

## Aside: the fizz is crackle (`crackle.json`, `listen/crackle/`; LEDGER B-168)

Out of the tuning's scope, from the user's description of these files ("pop rocks ... very irregular").
`bassoon_crackle.py` splits each held note's 1.4 kHz+ band into what repeats every cycle and what doesn't.
Ours: the non-repeating part -8 dB re the repeating (TinySOL's ff -21), spiky (kurtosis 14 against 6),
already in the mouthpiece. `listen/crackle/<note>_{ours,tinysol}.wav` play the note, its repeating part
only, then the crackle alone at its real level. The user: the middle version "gets rid of it completely";
"like a geiger counter with maybe 10 random clicks per second". Counted: 5-18 a second from F2 up (TinySOL
~0), random in time, at one moment of the cycle, broadband.

**The cause is numerical** (`bassoon_contact_log.py`, `crackle/contact.json`, LEDGER B-169): the reed's contact
set flips 130-240 times a cycle, and the cycles that churn most crackle most. Stepped at dt / 2 the reed
converges and the crackle falls to TinySOL's level (B2 / D3 / G3 -11 / -8 / -2 -> -25 / -22 / -19 dB re the
repeating part; dt / 4 -26 / -29 / -22), pitch and level held; a stiffer contact makes it worse.
`listen/crackle/ab/<note>_{dt,dt2,dt4,k1e5}.wav`: as heard, the reed at dt / 2, dt / 4, a soft contact.
The fix (the reed's substeps, 2-2.5 x the cost) is the user's call.

**Adopted the same night (the user: "we can step the reed twice per tube step"):** `ShellReed.substeps`
(the reed at dt / n inside one tube step, dp held), 2 by default in `bassoon_shell_play.build` (`DT_SUB`),
bit for bit the dt / 2 runs above; tested (`test_substeps_are_the_reed_at_a_finer_step`). The calibration
cache is keyed on it. `listen/scale_tuned_chunk1.wav` is the tuned scale on it,
`listen/scale_tuned_chunk1_dt1.wav` the same as first heard: the crackle per note, median -5 -> -16 dB,
G2-C4 at -16..-34 (TinySOL ~-21). The embouchure was trimmed on the old reed, so some notes moved (C#4, E4,
F4 lost their note, D#4 found one, B2 warbles): `t5_bar_sub2` rechecks the bar, then a re-trim (T9).

## T9. The tuning on the substepped reed (`t5_bar_sub2`, `t6_*`, `t6_bar`; LEDGER B-170)

The T5 embouchures replayed on the reed at dt / 2 (`bassoon_tuning.py recheck --tuned t5_tuned --name
t5_bar_sub2`): **25 pass, 2 close, robust 21** (T5 30 / 2 / 23). Where a note kept its state its pitch held
within ~5 c; the losses were whole states: B♭1, A#2, C#4, D4, E4, F4, C5, C#5 lost their note (8). Re-trimmed
(T4's trim on the losing and off notes, `t6_retrim*.json`, `*_table.json`):

- pass 1 (T4's grid): B♭1 +8 and A#2 -19 back; C#4 -26 close, C5 +35 close, D4-B4 off;
- pass 2a (the other lips, `t6_flip_embs.json`): C#4 -16 (the ff lips pressed +325 um, breath 6.6 kPa);
- pass 2b (the whisper / alternate fingerings): nothing new.

`merge` takes each note's best whole play over T5 and the passes (`t6_tuned.json`), `recheck` checks it
(`t6_bar.txt`, `.json`), `config` writes it (`config/woodwind/bassoon_tuned.json`, still behind the switch).

| | pass (±20 c) | close (±35 c) | off | no note | robust |
|---|---|---|---|---|---|
| B♭1-C#4 (28) | 26 | 2 (C3 +21, A3 -20.2) | 0 | 0 | 18 |
| D4-D5 (13) | 2 (D#4, G#4) | 1 (C5 +35) | 6 (D4 -49, E4 -75, F4 -47, F#4 -52, A#4 -74, B4 -73) | 4 (G4, A4, C#5, D5) | 4 |
| **all 41** | **28** | **3** | **6** | **4** | **22** |
| replica, same embouchure | 10 | 2 | 18 | 11 | |

- rms over the 37 whole notes 27.3 c (T5 32.0 c), the upper notes still carrying it.
- A3 is close by 0.2 c (T5 -19). C#5's alternate passed in T5 (+12) and has no note now; not re-trimmed.
- Not robust (±5 % breath moves the state past 10 c): B♭1, C2, D2, A2, A#2, B2, C3, F3, A3, B3 below D4.
- The listening files re-rendered on this reed (T8): the per-note scale, both slur sets, both arpeggios.
- **Slurs on the new reed** (`slurs/t7_slurs.json`, recalibrated `slurs/press_cal.json`):

| | whole | glide median (p10-p90) | click median (p90, max) | arrival median | |c| > 20 |
|---|---|---|---|---|---|
| chimneys on | 15 / 15 | 47 ms (37-64) | +10.4 dB (+22.6, +28.7) | 25 ms | 3 |
| chimneys off | 15 / 15 | 47 ms (40-64) | +11.6 dB (+18.3, +32.7) | 25 ms | 3 |
| T7, the old reed, chimneys on | 15 / 15 | 50 ms (40-83) | +16.2 dB (+23.7, +31.0) | 35 ms | 2 |
| Philharmonia | | 55 ms (30-95) | +6.6 dB (+17, +28) | | |

  The changes click ~4-5 dB over Philharmonia now (T7 ~9): part of T7's click was the crackle. Off by more
  than 20 c: E3 -> D3 -45 c (D3's press on E3's reed; T7 +15), C#2 -> D2 -22, D3 -> D2 +31 (both as T7).
  D3 -> E3 clicks +29 / +33 dB, the highest; F3 -> G3 still glides 210 ms through a 0.3 s warble.

## T8. For the ear (`listen/`)

All at -20 LUFS (`common.finish`, each with a `_plate` version), screened by describe.py (`*_screen.txt`;
it reads every note below G2 as "below", TinySOL's too: TOOLS.md). **All re-rendered on the substepped reed
(T9)**; the old reed's renders are deleted (the six-note phrases with them: their finding is below, its
calibrations kept in `press_cal_{tuned,replica}.json`).

| file | what |
|---|---|
| `scale_tuned_chunk1.wav` | **the tuned instrument as the bar measured it**: B♭1-D5, each note on its own reed with its T9 embouchure, 0.8 s |
| `scale_replica_chunk1.wav` | the same on the Petersen tube with T1's embouchure (today's instrument) |
| `scale_tinysol.wav` | TinySOL's ff notes, 0.6 s |
| `arpeggio_{chim,nochim}.wav` | C2-C4-C2 slurred on the tuned tube |
| `slur_*_{chim,nochim}.wav` | T7's phrases |
| `crackle/` | the fizz split, TinySOL's side (`<note>_tinysol`); `ab/` the reed at dt / 2 and dt / 4 |

- **A phrase's one reed loses the lips' force notes** (the old reed's six-note phrases, deleted). Each reed is
  built for the firmest lips and each note's press calibrated on it (`press_cal_tuned.json`): on C3's reed D#3 reaches only
  -134 c, B2 -74; on E3's F3 -88, G#3 -72; on D4's B3 -149. The lips' force is built into the deep reed, so it
  can't change from note to note in a phrase as a player's does, and T4 tuned D#3, F3, A2, A3 with it. A
  runtime lip force (not only a press) is what phrases need.
- `scale_tuned_chunk1`'s screen (T9): G2-F4 mostly "note" (describe's ±50 c window passes E4 / F4); G#2 / A2
  in-between, F3 in-between (non-robust), B2 a warble, E3 / A3 / G#4 / C5 an onset squeak, D4 / F#4 a warble;
  G4 "below", A4-B4 and C#5-D5 unpitched, as the bar.
- The arpeggios (T9): C3-C4-C3 whole and clean (the old reed's warble on G3 and split E3s gone); C2 and G2 squeak
  at both ends, chimneys on and off: the phrase's reed is built for E3's lips, and on it C2 has no whole press
  (-228..-1823 um tried) and G2's best is -86 c (`press_cal_arpeggio.json`; the finding above).
