# The double reeds' ledger: every experiment, oboe and bassoon

One entry per experiment, probe, fit, search or listening test on the oboe and the bassoon, from the
first oboe reed work (2026-11-29, in the old VST Experiments repo) to the reed walk (2026-12-08 night).
[README.md](README.md) explains the problem; [FAMILIES.md](FAMILIES.md) groups these rows by idea, so
repeats show; [TOOLS.md](TOOLS.md) says which measures to trust.

**How the rows were made.** Four readers each covered one slice of the record (oboe to 2026-12-05; oboe
from the shallow reed on; bassoon B1 to the deep reed's V2; bassoon from the human-pp handoff on). They
quoted the numbers from the reports with the file and section; the merger checked a sample against the
reports (the claims checked are listed in [OPEN.md](OPEN.md), "How this record was checked"). Quotes in
"result" are the reports' words. Text outside quotation marks is the reader's summary. Where a reader
saw a problem the report itself doesn't state, the row says so.

**IDs.** `O-0nn` oboe up to the oboe-top work (2026-12-05); `O-1nn` oboe from the shallow reed on.
`B-0nn` bassoon from B1 to commit accc25d; `B-1nn` bassoon from the human-pp handoff (540b66a) on.
`X-nnn` shared or cross-instrument work. The blocks were numbered separately, so the numbers have gaps.
Within a block the rows are chronological. B-074 and B-075 (the shell's film, the overbite) fall inside
the B-1nn period. They are kept where they are, with a note.

**The same experiment told twice** (the slices overlapped; the two rows differ in detail, both kept):
B-074 = B-113 (the shell's viscous film); B-075 = B-111 + B-112 (the overbite, the lips' corners);
O-155 = X-201 (the oboe's listening player at the nearly-shut point); O-156 = X-202 (the two-rate reed
on the oboe).

**Fields.** date · instrument · hypothesis (one sentence) · family ([FAMILIES.md](FAMILIES.md)) ·
depth (magic / behavioural / lumped reed / two-mode / shell (deep) reed / harmonic balance / search /
passive / measure-tool) · method (script, switch, notes, sample size; screened, measured against
references, or heard) · result (quoted) · verdict · why · retry only if · invalidated later? · links.

**Verdicts.** **verified** (checked against reality) · **falsified** · **inconclusive** ·
**adopted (heard)** (the user heard it and it became the default) · **rejected by ear** · **not adopted**
(it worked on the measures but the user chose otherwise) · **superseded**. "Retry only if" entries
marked *(proposed)* are the reader's, not the record's.

**Invalidated work to know before quoting a number** (the rows say which):
- The oboe's s3 probe "source 10-40 dB darker / path 31-38 dB brighter" was mostly a period-rounding bug
  (fixed `refined_period`, 2026-12-04).
- The fixed-f0 top measure underread the real players: the oboe's darkness gap "20-40 dB" became 2-24 dB
  (2026-12-04). The contact sweep's band check used the old measure and was never re-run.
- The oboe's R0 "real reed nearly shut" was Bernoulli's artifact (re-inversion, 2026-12-06): every target
  aimed at it (C1, C4, R1's p_M x0.6, R2b, the 2026-12-07 oboe two-rate and shut-player probes) aimed at
  the wrong operating point.
- The bassoon's band-contact shell runs before `ShellReed.quasi_static_hz` chattered numerically
  (2026-12-08 overnight): those numbers are invalid.
- Every bassoon render and attack measure before the shut start (`i1`) carries a start click (the reed
  starts open); the fix was never applied to `bassoon_reed.simulate`.
- The live ear's f0 was a 0.15 s window's peak bin (6.7 Hz) until EAR 2 (2026-12-08): run 1-2 passes and
  the EAR 1 ff references are affected.

## The oboe (O-0xx: through the oboe-top work, 2026-12-05; O-1xx: from the shallow reed on)

### O-001 The first oboe: the Strasser with a lumped reed at the staple
- date: 2026-11-29   instrument: oboe
- hypothesis: The Almeida, Vergez & Caussé 2007 double reed on the Strasser's measured bore (Plitnik & Strong) gives a playable oboe.
- family: tuning / design; reed volume and channel
- depth: lumped reed
- method:
  - `tutti/woodwind/double_reed.py` plus the instrument (`tutti/woodwind/oboe.py`).
  - The reed is a 0.264 cm³ lump at the staple's top, with one beating pressure and the resonance alone per note.
  - "Speaking" means within 150 c.
  - Measured against Iowa MIS. The user heard it.
- result (`docs/woodwind/WOODWIND_PLAN.md`, "The oboe (2026-11-29...)" > "What it showed", "First round"):
  - "every note spoke at Ob1's pp and mf, 26 at ff"; "pitch rms 48 c".
  - "the tone was close to Iowa without any fit (bands rms 7.3 dB vs mf, 6.1 vs ff; Bb3 h1 −11 / h4 0 dB, real −8 / 0)".
  - "Bb3 and B3 warbled (heard by the user) ... these fingerings' f2 / f1 is ~2.1".
- verdict: superseded (by O-002 and O-003)
- why: The warble is the "pseudo-periodic" regime of inharmonic first two resonances (Dalmont & Gilbert 2023, cited there).
- retry only if: Record gives none. (proposed) Retry if a reed model needs a large compliant volume at the staple, not at the tip, to darken. This is the one configuration ever recorded that matched Iowa's bands without a fit.
- invalidated later?: No. The band measure was the old bands rms, not the framewise top.
- links: [docs/woodwind/WOODWIND_PLAN.md](../../../docs/woodwind/WOODWIND_PLAN.md); VST Experiments 44a7c0ec

### O-002 The reed's channel added (the warble fix); the tone brightens
- date: 2026-11-29   instrument: oboe
- hypothesis: A measured reed channel (plus a periodic criterion and a 2D embouchure) removes the low notes' warble.
- family: reed volume and channel; tuning / design
- depth: lumped reed
- method: Second round on the Strasser. Also tried in the same round: the blades' swept flow, and extra wall losses x1.5 / x2.
- result (`docs/woodwind/WOODWIND_PLAN.md`, same section, "What fixed the warble" / "Now"):
  - "No warble. Every note is periodic at mf (−37 to −48 dB off the harmonics)"; "rms 42 c at mf (was 48)".
  - "The tone got brighter: bands rms 15.7 dB vs Iowa mf (was 7.3) and 9.0 vs ff. Every note is +15-30 dB over 4 kHz ... so it is the channel: the reed's flow pulses no longer pass through the first round's large volume."
  - "Tried without success: the blades' swept flow (`SWEPT_LENGTH_M`, kept off: 8 mm silences Bb3-C4); extra losses (wall losses ×1.5 / ×2, for Plitnik & Strong's leaky pads and joints: they silence the low notes)".
- verdict: adopted (the channel). The swept flow and extra wall loss: falsified (they silence notes).
- why: The large lump had acted as the slit's high-frequency shunt. Behind the channel it no longer does.
- retry only if: Record gives none.
- invalidated later?: No. The same swept flow and wall loss were retried later (O-028, O-078); see section 6.
- links: [docs/woodwind/WOODWIND_PLAN.md](../../../docs/woodwind/WOODWIND_PLAN.md)

### O-003 The designed oboe (the tube fitted to the reed)
- date: 2026-11-30   instrument: oboe
- hypothesis: A tube designed and fitted around the reed (`oboe_design.py`) tunes all 27 chart notes.
- family: tuning / design
- depth: search
- method: `tutti/woodwind/oboe_design.py`, `scripts/woodwind/oboe_design_study.py`; rounds in `reports/woodwind/oboe/design/rounds.json` (keys `v0p0756`, `v0p1500`, `v0p2640`, ..., `_held`, `_lips`, `_pp` variants).
- result (`docs/woodwind/WOODWIND_PLAN.md`, "The designed oboe (2026-11-30...)"):
  - "27 of 27 notes speak at mf and ff ... pitch rms 9.9 c at mf".
  - "The reed's volume can't darken this reed. 0.264 cm³ (the first round's, which matched Iowa's bands) sits at the reed's tip now, in front of the measured channel ... 8-19 of 27 notes speak, 60-130 c flat."
  - "The tube fit is stuck on the converged tube: cost ~1850 ... handed to a stronger model: `docs/fable/HANDOFF_WOODWINDS_STRINGS.md`, F1."
- verdict: adopted (heard). The user: "make this oboe the main oboe instrument" (section heading "The main oboe (2026-11-30...)").
- why: The design fit aims each note's second harmonic exactly at a resonance (the cure for the warble). This leaves the low notes at f2/f1 2.000 (see O-021 and O-040).
- retry only if: Record gives none. (proposed) Refit with the low notes' f2/f1 aimed at ~2.01 (`harm2_c`). This was proposed repeatedly and never done.
- invalidated later?: Partly. Its exact harmonicity is later named the cap on the first register (O-021).
- links: [docs/woodwind/WOODWIND_PLAN.md](../../../docs/woodwind/WOODWIND_PLAN.md); [reports/woodwind/oboe/design/](../../../reports/woodwind/oboe/design/); VST Experiments 6ffdb512

### O-004 The dark reed (lip damping + closure smoothing per note)
- date: 2026-11-30   instrument: oboe
- hypothesis: Damped lips with a rounded closure darken the tone toward Iowa.
- family: lip damping / lip tissue; reed closing / contact / seam / slit geometry
- depth: lumped reed
- method: Per note, the darkest `LIP_OPTIONS` (6000/s with smoothing 0.5 or 1.0) that keep a secure, periodic cell within 40 c (`v0p0756_lips2_held`, then pp cells).
- result (`docs/woodwind/WOODWIND_PLAN.md`, "The designed oboe", item 3):
  - "bands 9.2 dB vs Iowa mf (12.9; the top bands +10 / +10 dB, were +15 / +18), 4.3 dB vs ff, the best tone of any oboe here".
  - "at ff 11 notes go silent: the damped lips close the reed under ff's pressure".
  - Also: "damping 6000/s with closure smoothing 1.0 gives bands 10.0 dB ... Damping 9000 alone made it brighter".
- verdict: adopted (heard). The user: "go with the dark one".
- why: Rounded closure and damped lips. Later (O-027) these per-note smoothing cells are called "patches darkening the instrument".
- retry only if: Record gives none.
- invalidated later?: Reinterpreted. O-027 / O-028 show the smoothing cells and the lump are patches.
- links: [docs/woodwind/WOODWIND_PLAN.md](../../../docs/woodwind/WOODWIND_PLAN.md) ("The dark reed chosen, and vibrato")

### O-005 The ff embouchure
- date: 2026-11-30   instrument: oboe
- hypothesis: Per-note ff lip cells restore the ff notes that the dark reed silenced.
- family: embouchure (force, place, overbite, two lips, opening); players and searches
- depth: search
- method: `scripts/woodwind/oboe_design_study.py --ff`; `reports/woodwind/oboe/design/ff.json` (keys: candidate, slots, lips, fails_before, unplaced [A#3], verdict, tone_ff).
- result (`docs/woodwind/WOODWIND_PLAN.md`, "The ff embouchure (2026-11-30...)"): "at ff 26 of 27 speak periodically within +-25 c (was 11), 12.9 c rms ... Tone vs Iowa's ff 3.86 dB".
- verdict: adopted
- why: Per-note cells.
- retry only if: n/a
- invalidated later?: No.
- links: [reports/woodwind/oboe/design/ff.json](../../../reports/woodwind/oboe/design/ff.json); VST Experiments 69de6824

### O-006 Vibrato and the first K. 314 renders
- date: 2026-11-30   instrument: oboe
- hypothesis: Breath plus lips pulsed at Remley's measured oboist vibrato gives a musical line.
- family: breath, vocal tract, player loops; players and searches
- depth: behavioural
- method: `scripts/woodwind/oboe_mozart_k314.py`; vibrato at 5.4 Hz, "27-38 c and 2-3 dB peak to trough" (Remley, UNT 1996).
- result (`reports/woodwind/mozart_k314/README.md`, "Checked"): b32-47 "75 of 78" in tune; b39-47 take 2 "63 of 63".
- verdict: adopted
- why: n/a
- retry only if: n/a
- invalidated later?: Re-rendered later on the lip law (reader B).
- links: [reports/woodwind/mozart_k314/README.md](../../../reports/woodwind/mozart_k314/README.md)

### O-007 Dynamics within a note
- date: 2026-12-01   instrument: oboe
- hypothesis: Following the breath and embouchure through a note gives the oboe a dynamic range.
- family: breath, vocal tract, player loops; embouchure
- depth: behavioural
- method: `tutti/woodwind/dynamics.py`; measured against the Iowa pp / ff level difference.
- result (`docs/woodwind/WOODWIND_PLAN.md`, "Dynamics within a note (2026-12-01...)"): level pp -> ff "median 2.5 dB on the oboe and 5.0 dB on the clarinet; the Iowa MIS pp and ff files differ by 13". Breath x0.9 loses 0.4-1.5 dB, then the note is silent at x0.8 (from the summary of the same section).
- verdict: superseded (by O-008)
- why: The oboe's onset is inverse (subcritical). The breath has almost no room.
- retry only if: n/a
- invalidated later?: No.
- links: [docs/woodwind/WOODWIND_PLAN.md](../../../docs/woodwind/WOODWIND_PLAN.md); VST Experiments 84e5de7b

### O-008 Loudness: the soft embouchure
- date: 2026-12-01   instrument: oboe
- hypothesis: A soft embouchure (heavy lip damping, round closure, lower breath) gives the real pp.
- family: lip damping / lip tissue; breath; embouchure
- depth: lumped reed
- method: Soft cells (damping 12000-20000/s, smoothing 1.0, breath 0.7-0.9x at pp).
- result (`docs/woodwind/WOODWIND_PLAN.md`, "Loudness (2026-12-01...)"):
  - Iowa "10.8 / 2.5 dB" (mf - pp / ff - mf).
  - The oboe: "mf - pp median 6.4 dB (was ~2), ff - mf 1.5, so ~8 dB pp -> ff against the real" 13.
  - A#3-C#4 got none.
- verdict: adopted (partly; later replaced by the lip law, reader B)
- why: Heavier damping closes and quietens the reed. The inverse bifurcation limits breath-made dynamics.
- retry only if: n/a
- invalidated later?: No.
- links: [docs/woodwind/WOODWIND_PLAN.md](../../../docs/woodwind/WOODWIND_PLAN.md)

### O-009 The low register's warble fixed: one embouchure per note
- date: 2026-12-01   instrument: oboe
- hypothesis: A single embouchure per note through the dynamic removes the swells' warble.
- family: embouchure
- depth: search
- method: As in WOODWIND_PLAN "The low register's warble".
- result (`docs/woodwind/WOODWIND_PLAN.md`, "The low register's warble (2026-12-01...)"):
  - "the oboe's median mf - pp 7.9 dB (was 6.4)".
  - "The cost: the mf tone is brighter above 4 kHz, bands 10.4 dB rms vs the Iowa mf" (was 9.2).
- verdict: adopted
- why: n/a
- retry only if: n/a
- invalidated later?: No.
- links: [docs/woodwind/WOODWIND_PLAN.md](../../../docs/woodwind/WOODWIND_PLAN.md)

### O-010 The phrase bench (attacks)
- date: 2026-12-02   instrument: oboe
- hypothesis: Invented phrases that each expose one way of struggling (low tongued, low held, octave slurs, mid scale) measure the attack faults.
- family: players and searches
- depth: measure/tool
- method:
  - `scripts/woodwind/reed_phrases.py --inst oboe`.
  - Per note: settle, wrong regime, ok within 50 ms (YIN at a 1 ms hop).
  - Reference: Iowa's low notes rise "from -20 to -3 dB in 20-60 ms".
- result (`reports/woodwind/phrases/README.md`): Defines the bench used through O-073. For the oboe table see `reports/woodwind/fable/r1/README.md` (below).
- verdict: verified as a tool (with a known fault, below)
- why: n/a
- retry only if: n/a
- invalidated later?: Yes. "The bench's ok overstated it" (Fable's correction, X-001): it is blind to warble. It was later combined with the audit and the describer (O-024).
- links: [reports/woodwind/phrases/README.md](../../../reports/woodwind/phrases/README.md); VST Experiments 53d37def

### O-011 The holes' viscous loss adopted
- date: 2026-12-03   instrument: oboe
- hypothesis: As X-002.
- family: the passive path
- depth: passive
- method: `scripts/woodwind/oboe_hole_loss_check.py`; `reports/woodwind/oboe/hole_loss/survey.json`.
  - Keys: summary.today / summary.hole_loss, per pp / mf / ff: speak, rms_c, worst_off_db, silent, not_periodic.
  - Headline: mf rms 10.8 -> 10.4 c; worst off-harmonic -16.4 -> -10.9 dB.
  - ff A#3 silent in both.
- result (`docs/woodwind/WOODWIND_PLAN.md`, "Step 2: the oboe's holes' viscous loss"): mid pp 13 -> 19; low_tongued mp 36 -> 31; F4 mp lands ~1620 c up; B5 periodicity -18 -> -11 (from the step's table).
- verdict: adopted (heard). The user: "holevisc sounds good, let's go with it" (WOODWIND_PLAN).
- why: n/a
- retry only if: n/a
- invalidated later?: No.
- links: [docs/fable/HANDOFF_REEDS_ADOPT.md](../../../docs/fable/HANDOFF_REEDS_ADOPT.md); [reports/woodwind/oboe/hole_loss/survey.json](../../../reports/woodwind/oboe/hole_loss/survey.json); VST Experiments 9100c301

### O-012 Step 3: the low register's overshoot / tube-stretch grid (research)
- date: 2026-12-03   instrument: oboe
- hypothesis: An attack overshoot plus an upper-joint stretch makes the low held notes land.
- family: tuning / design; breath (attack)
- depth: search
- method: The `t8_held` grid (`docs/fable/HANDOFF_REEDS_ADOPT.md`, step 3).
- result (`docs/fable/HANDOFF_REEDS_ADOPT.md`, step 3 table): ok / wrong / held-fail "0 -> 23/24/15; +0.3 -> 43/10/5; +0.45 -> 49/5/4; +0.6 -> 44/2/3; +0.8 -> 49/3/6; main oboe 8/24/5". WOODWIND_PLAN "Step 3": "+0.55 at 490 Pa 55 / 0 / 1; pitch A#3 +23, C4 +30-45".
- verdict: not adopted ("research; nothing proposed for adoption")
- why: The stretch moves the low notes into the harmonicity window but detunes them.
- retry only if: The tube is refitted with `harm2_c` aimed at ~2.01 and tuning held.
- invalidated later?: No.
- links: [docs/fable/HANDOFF_REEDS_ADOPT.md](../../../docs/fable/HANDOFF_REEDS_ADOPT.md); [docs/woodwind/WOODWIND_PLAN.md](../../../docs/woodwind/WOODWIND_PLAN.md)

### O-013 The reed law (law1-law6) for the low register
- date: 2026-12-03   instrument: oboe
- hypothesis: A stiffer, damped reed law (law6: 2800 Hz, damping 12566/s, p_M 11500 Pa, smoothing 0.1, opening over 2 ms) fixes the low attacks.
- family: stiffness; the reed's own loss; lip damping
- depth: lumped reed / search
- method:
  - `scripts/woodwind/oboe_reed_law_study.py`; `reports/woodwind/oboe/reed_law/*.json` (law1-6 configs and surveys; pm grids).
  - law6_survey summary: attacks_ok 1052 / 1152, wrong 36, held_ok 369 / 384, rms_c_mf 16.2.
  - own_survey: 890 / 68 / 368, rms 11.4.
  - Per note in law6_survey: A#3 attacks_ok 4/36 (own 0/36), F6 12/36.
  - The user heard it.
- result (`docs/woodwind/WOODWIND_PLAN.md`, "The reed law (2026-12-03...)"): law1-law6 table "main 890 / 68 / 368 / 11.4 c; law3 1072 / 32 / 367; law6 1052 / 36 / 369"; bench 486 / 38 vs 600 / 30.
- verdict: rejected by ear. "The user's verdict (2026-12-03): 'way worse, the notes break and squeak like crazy'" (on `low_held_f_reedlaw`).
- why: The bench was blind to warble and breaks. The scratch audit's "22 flips" was mostly YIN's.
- retry only if: Record gives none.
- invalidated later?: The numbers stand, but the bench that favoured it was shown blind (O-016, O-018). Recalibrated audit: law6 187 faulted vs main 123 of 816 (`docs/woodwind/OBOE_DEPTH_PLAN.md`, O0 "Step 0").
- links: [docs/woodwind/WOODWIND_PLAN.md](../../../docs/woodwind/WOODWIND_PLAN.md); [reports/woodwind/oboe/reed_law/](../../../reports/woodwind/oboe/reed_law/); VST Experiments 9100c301

### O-014 Sweeps and the workbench (listening tools)
- date: 2026-12-03   instrument: oboe
- hypothesis: Slow parameter sweeps heard by the user locate playable regions.
- family: players and searches
- depth: measure/tool
- method: `scripts/woodwind/oboe_sweep_listen.py`; `reports/woodwind/oboe/sweeps/manifest.json` (sweeps D4_lips 7000 -> 17000 Pa over 12 s, As3_breath, As3_lips, C4_lips, D4_breath, D4_reed), `sweep_ear_test.html`.
- result (`docs/woodwind/WOODWIND_PLAN.md`, "Listening tools: sweeps and the workbench"): the user's marks were empty.
- verdict: inconclusive
- why: n/a
- retry only if: n/a
- invalidated later?: n/a
- links: [reports/woodwind/oboe/sweeps/](../../../reports/woodwind/oboe/sweeps/)

### O-015 A player who listens (LipListener)
- date: 2026-12-03   instrument: oboe
- hypothesis: Lips that react to the heard regime keep D4 on its note.
- family: players and searches; breath, vocal tract, player loops
- depth: behavioural
- method:
  - `tutti/woodwind/feedback.py`, `scripts/woodwind/oboe_feedback_study.py`.
  - `reports/woodwind/oboe/feedback/results.json`, four cases:
    - law6_D4_swell_mf: off_pct 74.2 -> 70.8 listening;
    - main_D4_lips_sweep: off_pct 37.6 -> 22.5, wobble 14.7 -> 16.9 c.
- result (`docs/woodwind/WOODWIND_PLAN.md`, "A player who listens"): "D4 off-note 38 -> 23 %"; the lips bend pitch only "-2 c/kPa".
- verdict: inconclusive (research)
- why: n/a
- retry only if: n/a
- invalidated later?: No.
- links: [reports/woodwind/oboe/feedback/results.json](../../../reports/woodwind/oboe/feedback/results.json)

### O-016 The whole-note audit, the players and the rescue (second pass)
- date: 2026-12-03   instrument: oboe
- hypothesis: The muscles' motion (fluct) and a rescue (feel the octave, open the bite ~20 % for 300 ms) make the breaks human.
- family: players and searches
- depth: behavioural; measure/tool
- method: `tutti/woodwind/audit.py`, `feedback.Player`, `feedback.humanize`; `scripts/woodwind/oboe_player_study.py`; seven phrases x pp-f x 2 seeds; the audit checked on Iowa / URMP. The user heard it.
- result (`docs/woodwind/WOODWIND_PLAN.md`, "The second pass"):
  - Audit: Iowa 6 / 77, URMP 11 / 604, main 59 / 284, law6 35 / 284. "audit does not reproduce the user's verdict".
  - Players (faulted / broken / time off): open 99 / 13 / 3.9 %; fluct 112 / 24 / 8.7 %; pitch 117 / 26 / 9.1 %; rescue 112 / 24 / 1.1 %; both 117 / 26 / 1.2 %.
  - `reports/woodwind/oboe/player/listen/README.md`: the rescue gives "a 0.13 s crack, then C4" (0.14 and 0.15 s on the other phrases).
- verdict: adopted? No. "Not a default" (memory `oboe-listening-player.md`); the user liked it.
- why: Real players catch bistable notes; an open-loop player can't.
- retry only if: n/a
- invalidated later?: The audit was recalibrated (O-018). The table was reproduced on the recalibrated audit (OBOE_DEPTH_PLAN O0 "Step 0").
- links: [docs/woodwind/LISTENING_PLAYER_HANDOFF.md](../../../docs/woodwind/LISTENING_PLAYER_HANDOFF.md); [docs/woodwind/LISTENING_PLAYER_HANDOFF_2.md](../../../docs/woodwind/LISTENING_PLAYER_HANDOFF_2.md); [reports/woodwind/oboe/player/listen/README.md](../../../reports/woodwind/oboe/player/listen/README.md); VST Experiments 63103ea5

### O-017 Turbulence at the slit, a stand-in
- date: 2026-12-03   instrument: oboe
- hypothesis: Slit turbulence noise (3 %) gives a real floor and life.
- family: the flow law, film, leak, Bernoulli
- depth: lumped reed
- method: As WOODWIND_PLAN "The second pass".
- result (same section): "turbulence 3 %: floor -27.5 but C4 octaves 6 -> 14 / 24".
- verdict: not adopted
- why: It tips the bistable C4 to its octave.
- retry only if: Record gives none. (proposed) Retry after the low register stops being bistable.
- invalidated later?: No.
- links: [docs/woodwind/WOODWIND_PLAN.md](../../../docs/woodwind/WOODWIND_PLAN.md)

### O-018 The audit recalibrated on the user's labels
- date: 2026-12-03   instrument: oboe
- hypothesis: The audit's thresholds (`ABSENT_DB`, wrong_start, upper_margin) can match the user's ear.
- family: players and searches
- depth: measure/tool
- method:
  - Labels on `low_held_f_reedlaw`. Changes: ABSENT_DB -25 -> -15 up to A4; wrong_start added; upper_margin 0.02 -> 0.06.
  - `scripts/woodwind/oboe_audit_check.py` -> `reports/woodwind/oboe/audit/check.json` (53 rows: Iowa, URMP, main vs law6 per phrase), `check_iowa_urmp.json`, `describe_real.json`.
- result (`docs/woodwind/WOODWIND_PLAN.md`, "The second pass"): after recalibration "Iowa 6 / 77, URMP 17 / 604, main 61 / 284, law6 36".
- verdict: verified as a tool (Iowa / URMP read almost clean)
- why: n/a
- retry only if: n/a
- invalidated later?: In check.json, law6 still scores fewer faulted notes than main on low_tongued (pp 2 vs 15, f 1 vs 9), the reverse of the ear. OBOE_DEPTH_PLAN O0 "Step 0" says the audit "now sees what the user heard" (law6 187 vs 123 of 816). See section 6.
- links: [reports/woodwind/oboe/audit/](../../../reports/woodwind/oboe/audit/); VST Experiments 1d1077b5

### O-019 O0: the baseline in depth
- date: 2026-12-03   instrument: oboe
- hypothesis: Where the main oboe's low notes sit on their bifurcation diagram.
- family: the flow law; tuning / design (harmonicity)
- depth: lumped reed (LSA, staircase)
- method: `tutti/woodwind/depth/double.py`, `scripts/woodwind/oboe_depth.py o0`; A#3-G4 x pp-ff, 3 seeds.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "O0, the baseline"):
  - "16 of 150 faulted".
  - "mf - pp 0.0-0.1 dB on A#3-C#4 (Iowa 7.4 / 9.0 / 7.7 on A#3 / B3 / C4 ...), 3.8-5.7 dB on D4-G4; ff - mf 0.1-1.4 dB (Iowa 3-5)".
  - Table: A#3 breath gamma 0.294, LSA threshold 0.393, f2/f1 1.992, Z1/Z2 -4.2 dB; C4 0.300 / 0.375 / 2.000; E4 0.318 / 0.333 / 2.007.
  - "Every low note is blown under its own first-register threshold (by 0.03-0.10 in gamma) and lives on a subcritical branch."
- verdict: verified (as analysis; self-consistent model analysis, not against reality)
- why: Lightly damped reed (1397 Hz, Q 2.9). The low notes are born on a 3.7-5x resonance.
- retry only if: n/a
- invalidated later?: No.
- links: [docs/woodwind/OBOE_DEPTH_PLAN.md](../../../docs/woodwind/OBOE_DEPTH_PLAN.md); [reports/woodwind/oboe_depth/README.md](../../../reports/woodwind/oboe_depth/README.md); VST Experiments 8ed49479

### O-020 O1: the reed alone against Almeida 2007 Fig. 13; the lip laws
- date: 2026-12-03   instrument: oboe
- hypothesis: The engine's static law matches the measured reed; which lip law is right.
- family: the flow law, film, leak, Bernoulli; embouchure (opening)
- depth: lumped reed
- method: Fig. 13 digitized (`data/datasheets/almeida_2007_fig13.csv`); `double.lipped` laws shrink / open2 / free / scaled_sc.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "O1, the reed alone"):
  - "without the closure's smoothing it reproduces their Fig. 15 curves to 0.004 l/s rms".
  - "it closes gradually, not linearly (normalized flow at 3x the maximum's pressure ~0.6 against the engine's law's 0.44 without lips, 0.15 with today's), and never seals (a residual ~0.025 l/s, 8-9 % of the maximum, from 35 kPa up)".
  - Lip laws: shrink flow max at p_M / 3.35; open2 p_M / 3.51; free p_M / 4.10.
- verdict: verified (the engine law against the measured reed without lips)
- why: Lips reduce the recovery as (S/S_c)².
- retry only if: n/a
- invalidated later?: Contradicted by O-026 ("close linearly to ~0.4 mm²") and O-070 (fall "in a straight line", r -0.9999). See section 6.
- links: [docs/woodwind/OBOE_DEPTH_PLAN.md](../../../docs/woodwind/OBOE_DEPTH_PLAN.md); [data/datasheets/almeida_2007_fig13.csv](../../../data/datasheets/almeida_2007_fig13.csv)

### O-021 O3: the reed on a plain cone; harmonicity
- date: 2026-12-03   instrument: oboe
- hypothesis: Separate the reed / lips from the tube's harmonicity as causes of the low register's trouble.
- family: tuning / design (harmonicity); embouchure (opening)
- depth: lumped reed (cone)
- method: `scripts/woodwind/oboe_depth.py o3 | harm`. The frustum (0.653 m) is "the main oboe's bore ... one cone within 0.07 mm rms".
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "O3, the reed on a plain cone"):
  - today's threshold "0.408 / 0.402"; free "0.276 / 0.274", strong first register "0.15-0.55", range "12.8" dB.
  - "with the measured opening (`free`) the first register runs ... while f2/f1 >= 2.009 ... at f2/f1 <= 2.004 it is capped at gamma 0.29-0.32".
  - "With today's reed no harmonicity helps."
  - Plain frustum: "the first peak 4.1 dB under the second, as Benade measured on the Strasser (4-5 dB)".
- verdict: verified (theory reproduced: the LSA threshold equals the quasi-static one "0.450 / 0.444"; onset kind follows Dalmont 2000 / Colinot 2021). Not against a played oboe.
- why: Two causes. The reed and lips put the notes under threshold; an exactly harmonic tube caps the first register.
- retry only if: n/a
- invalidated later?: No.
- links: [docs/woodwind/OBOE_DEPTH_PLAN.md](../../../docs/woodwind/OBOE_DEPTH_PLAN.md); [reports/woodwind/oboe_depth/README.md](../../../reports/woodwind/oboe_depth/README.md)

### O-022 The lip laws on the instrument, and the user's labels
- date: 2026-12-03   instrument: oboe
- hypothesis: open2 or free clears the low register on the instrument.
- family: embouchure (opening)
- depth: lumped reed
- method: `oboe_depth.py probe | tone`; A#3-D4 x pp-ff x 3 seeds; the user labelled the listening set (`reports/woodwind/oboe_depth/listen/user_labels.json`).
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, O3 probe table):
  - today 15 of 75 faulted, tone "11.7 dB / +16 dB";
  - open2 6, "14.1 / +19";
  - free 6, "16.3 / +22", "-30 to -68 c".
  - Ear: `cone_plain_swell_free` "plays the note consistently"; the harmonic cone "a short squeak, then warbles throughout"; open2 "heard clean on all three notes".
- verdict: verified by ear (the harmonicity result). open2 later failed on the full range (O-024).
- why: n/a
- retry only if: n/a
- invalidated later?: n/a
- links: [docs/woodwind/OBOE_DEPTH_PLAN.md](../../../docs/woodwind/OBOE_DEPTH_PLAN.md); [reports/woodwind/oboe_depth/listen/user_labels.json](../../../reports/woodwind/oboe_depth/listen/user_labels.json)

### O-023 The describer built
- date: 2026-12-03   instrument: oboe
- hypothesis: General detectors (squeak, warble, in-between, octave, onset) read a note as the ear does.
- family: players and searches
- depth: measure/tool
- method: `tutti/woodwind/describe.py`, `scripts/woodwind/sound_describe.py`; Hermes 1988 subharmonic summation.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "Reading the ear from the audio"):
  - "Agreement: 28 of 36 labelled stretches".
  - "Iowa's A#3-A4 read clean on 27 of 35 notes ... C5-B5 on 34 of 42".
  - "URMP (room recordings) can't referee the in-between and warble readings".
- verdict: verified as a tool (body words). Onset words are hints.
- why: n/a
- retry only if: n/a
- invalidated later?: Extended with "off-pitch" (O-025). Known misreads in `reports/woodwind/oboe/audit/describe_real.json`: URMP notes read "warble" / "in_between"; Iowa ff C5 "squeak [onset]".
- links: [tutti/woodwind/describe.py](../../../tutti/woodwind/describe.py)

### O-024 Option 1: per-note reed openings (adopted)
- date: 2026-12-03   instrument: oboe
- hypothesis: Opening the reed per note (a player opening for low notes, pinching for high) makes every note speak cleanly.
- family: embouchure (opening); tuning / design
- depth: search
- method:
  - `scripts/woodwind/oboe_option1.py screen | opening | converge | lips | phrases`.
  - Summaries in `reports/woodwind/oboe/option1/{main,open2,opens,opens_lips}.json`:
    - main low 11/120 faulted, high 8/200;
    - open2 low 12, high 62;
    - opens low 0/180, high 3/300;
    - opens_lips the same, mf-pp low 4.6 dB.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "Option 1, worked"):
  - "open2 on every note is worse ... high 62 of 200 (today 8), the high notes 40-90 c flat".
  - Per-note factors: "A#3, C4, F4, G#4 x1.4; C#4, C#5 x1.8; A4, D#5, F5 x1.2; D5, D#6 x0.8": "low 0 of 180 faulted ... high 3 of 300".
  - "The tube re-fit doesn't take it".
  - "The phrase bench ... today 151 bad, the candidate 83"; mf - pp 4.6 dB (Iowa 10.8).
- verdict: adopted (heard). The user: "if candidate is a better design that will get us further let's go with it".
- why: The opened low notes clear their threshold (O1 / O3).
- retry only if: n/a
- invalidated later?: The opened notes are the ones that later "resist" darkening (O-038). See section 6.
- links: [config/woodwind/oboe.json](../../../config/woodwind/oboe.json); [reports/woodwind/oboe/option1/](../../../reports/woodwind/oboe/option1/); [reports/woodwind/oboe_depth/option1_listen](../../../reports/woodwind/oboe_depth/option1_listen)

### O-025 A#3 opened again (the off-pitch re-attack)
- date: 2026-12-03   instrument: oboe
- hypothesis: A#3 re-attacked 45 ms after a note lands ~110 c flat; more opening fixes it.
- family: embouchure (opening)
- depth: search
- method: `retongue` (`reports/woodwind/oboe/option1/retongue_As3_*.json`).
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "Option 1, worked"):
  - "A#3 opened again x1.4 (2.45 mm^2): 1 of 36 re-attacks bad ... it plays ~20 c flat".
  - "The whole bench: 70 bad of 688".
  - "A#3 has no dynamics ... its pp is its mf to the sample."
- verdict: adopted
- why: n/a
- retry only if: n/a
- invalidated later?: No. 2.45 mm² is the deepest fold later (O-060).
- links: [docs/woodwind/OBOE_DEPTH_PLAN.md](../../../docs/woodwind/OBOE_DEPTH_PLAN.md)

### O-026 Reed physics step 0: where the brightness comes from
- date: 2026-12-03/04   instrument: oboe
- hypothesis: Find which existing reed value moves the top.
- family: reed closing; lip damping; the flow law (recovery, leak); breath
- depth: lumped reed
- method: `scripts/woodwind/oboe_reed_physics.py s0`; eight notes A#3-E5 at mf and ff, one value at a time; `reports/woodwind/oboe_reed/s0.json`.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "The reed physics, step 0"):
  - "its smoothing x3: -7 dB at 4-8 kHz, -13 at 8-16 kHz, but 10 of 16 takes faulted".
  - "the staple's recovery (C_P 0), the lips' damping (x2, x4) and breath noise move nothing".
  - "a leak of the measured size (5 % of S0) 0.3 dB, 20 % 0.6-3 dB".
  - "The model's mf is an ff. Iowa's oboe is 5-16 dB brighter over 4 kHz at ff than at mf; the model's mouthpiece spectrum is the same at both".
  - Fig. 13 inverted: "close linearly to ~0.4 mm^2 (12 % of S0), then hold a floor of 0.09-0.10 mm^2".
- verdict: verified (mf = ff, against Iowa). The closure lever is not adoptable (faults).
- why: The reed beats from its first breath; the spectrum is set.
- retry only if: n/a
- invalidated later?: The player tops are fixed-f0 (O-048).
- links: [reports/woodwind/oboe_reed/README.md](../../../reports/woodwind/oboe_reed/README.md); [docs/woodwind/OBOE_REED_PHYSICS_HANDOFF.md](../../../docs/woodwind/OBOE_REED_PHYSICS_HANDOFF.md); VST Experiments bb7036f4

### O-027 Step 1: the measured closure (SIDE_SHARE)
- date: 2026-12-04   instrument: oboe
- hypothesis: A gradual, never-sealing closure fitted to Fig. 13 (tip slit plus side slits) darkens and steadies.
- family: reed closing / contact / seam / slit geometry; the flow law (leak)
- depth: lumped reed
- method:
  - `double_reed.SIDE_SHARE` / `SIDE_STIFFNESS` (off = bit for bit; Rust within 1e-9), `$VARIMU_OBOE_CLOSURE=measured`.
  - Fit: sides 29.7 x k_s, share 0.078, smoothing 0.0655.
  - Screen: 3 seeds; bench. The user heard it.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "step 1"):
  - "the leak past p_M 0.033 / 0.023 l/s against the measured 0.028 / 0.024".
  - "with today's embouchure cells 48 of 480 takes faulted (today 3) ... 1-3 dB darker over 4 kHz"; "with every smoothing cell at the fitted 0.0655 ... 95 faulted and 2-5 dB brighter".
  - "The phrase bench: 96 of 688 notes bad (today 70)".
  - "the real reed's closure is no rounder than 0.07 x S0".
- verdict: rejected by ear. "not much difference except that I hear some bad notes with closure" (`reports/woodwind/oboe_reed/README.md`).
- why: The per-note smoothing cells (0.3-1.0 S0) are patches; the measured closure is sharper.
- retry only if: Record gives none.
- invalidated later?: No.
- links: [reports/woodwind/oboe_reed/README.md](../../../reports/woodwind/oboe_reed/README.md); [reports/woodwind/oboe/option1/s1_closure_cells.json](../../../reports/woodwind/oboe/option1/s1_closure_cells.json)

### O-028 Step 2: the channel, the staple, the lump, the swept flow, the slit's inertia
- date: 2026-12-04   instrument: oboe
- hypothesis: The channel's losses, or a physical form of the lumped volume, gives the darkness.
- family: reed volume and channel; the flow law (unsteady Bernoulli)
- depth: lumped reed
- method: `oboe_reed_physics.py s2_probe | s2_channel | s2_slit`.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "step 2"):
  - "The channel's flat walls (up to 2.5x a round duct's losses): <= 0.9 dB."
  - "The reed's lumped volume (0.0756 cm^3, tuned on pitch) is today's darkener: without it +11 / +13 dB over 4 / 8 kHz at mf; the blades' swept flow at the same compliance (its physical form) +12 / +26 dB; the slit's air inertia (unsteady Bernoulli, l 1-4 mm) +5-11 dB".
- verdict: falsified (every physical addition brightens)
- why: The lump is the slit's high-frequency shunt (as in O-001 / O-002).
- retry only if: Record gives none.
- invalidated later?: No. Swept flow was already tried 2026-11-29 (O-002).
- links: [reports/woodwind/oboe_reed/README.md](../../../reports/woodwind/oboe_reed/README.md)

### O-029 Step 3's reference: a played reed (Almeida 2002 Fig. 10, Vergez 2003 Fig. 12)
- date: 2026-12-04   instrument: oboe
- hypothesis: Compare the model's reed motion and staple pressure with a measured played reed.
- family: reed closing; the passive path (radiation)
- depth: lumped reed; measure/tool
- method: `scripts/woodwind/digitize_double_reed_motion.py` -> `data/datasheets/almeida_2002_fig10.csv`, `data/datasheets/vergez_2003_fig12.csv`; `oboe_reed_physics.py s3-ref | s3-probe | s3-transfer`.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "step 3's reference"):
  - "The reed's motion is close: shut 0.10-0.15 of the period (measured 0.12-0.13), overshoot 1.6-1.8 (1.69 free, 1.28 bitten), fall 0.12-0.16 ms (0.10-0.14)".
  - "the source is darker than the measurement ... 10-40 dB under Fig. 12's from h8 up"; "path ... h10-h15 +31 to +38 dB".
- verdict: superseded
- why: n/a
- retry only if: n/a
- invalidated later?: YES. "Step 3's headline was mostly a measurement bug" (period rounded to samples; fixed by `refined_period`), in `docs/woodwind/OBOE_DEPTH_PLAN.md`, "The radiation". After the fix: "the source is ~5 / ~12 dB darker than Fig. 12 at h5-h9 / h10-h15". The motion comparison stands.
- links: [reports/woodwind/oboe_reed/README.md](../../../reports/woodwind/oboe_reed/README.md); [data/datasheets/almeida_2002_fig10.csv](../../../data/datasheets/almeida_2002_fig10.csv)

### O-030 Radiation r1-r2: the path is linear, passive and right as physics
- date: 2026-12-04   instrument: oboe
- hypothesis: The bore-to-listener path (monopoles abeam) is too bright.
- family: the passive path (radiation, directivity)
- depth: passive
- method: `scripts/woodwind/oboe_radiation.py r1 | r1-compare | r2`.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "The radiation"):
  - "equals the time-domain transfer within ~1-3 dB per harmonic".
  - "Above ~3 kHz the radiation loads take half the power ... 3-4 dB under a passive bore's ceiling".
  - "Among point monopoles the listener's place moves bands <= 5 dB".
- verdict: verified as self-consistency (FD = TD). Checked against Benade / Patynen & Lokki only qualitatively (the path keeps rising above f_c by "~2.5-5 dB").
- why: n/a
- retry only if: n/a
- invalidated later?: No.
- links: [reports/woodwind/oboe_radiation/README.md](../../../reports/woodwind/oboe_radiation/README.md); [docs/woodwind/OBOE_RADIATION_HANDOFF.md](../../../docs/woodwind/OBOE_RADIATION_HANDOFF.md); VST Experiments 01438a92

### O-031 Radiation r3-r5: Iowa through the path asks for a darker source; the bell's directivity
- date: 2026-12-04   instrument: oboe
- hypothesis: How much darker the source must be; whether the bell's directivity explains it.
- family: the passive path (directivity)
- depth: passive
- method: `oboe_radiation.py r3 | r4-directivity | r5`; `tutti/acoustics/bor.py` by reciprocity (outside provisional).
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "The radiation"):
  - "+5 / +11 / +15 / +12 dB too bright over 2.5-4 / 4-6 / 6-9 / 9-16 kHz at mf, +4-8 at ff".
  - Directivity: "4-8 kHz -2 dB abeam, +3 dB at a frontal Iowa-like place; 8-16 kHz -11 dB abeam".
  - "Model - Iowa at 4-8 kHz stays +11-15 dB at mf whatever the radiation."
- verdict: falsified (radiation is not the darkener). The user chose R-C (back to the source).
- why: n/a
- retry only if: The bell mouth is modelled as something other than a uniform piston (R-A).
- invalidated later?: The Iowa numbers are fixed-f0 (O-048).
- links: [reports/woodwind/oboe_radiation/README.md](../../../reports/woodwind/oboe_radiation/README.md)

### O-032 "Smoother": a first check
- date: 2026-12-04   instrument: oboe
- hypothesis: Why the real oboe sounds smoother.
- family: players and searches; the passive path
- depth: measure/tool
- method: `scripts/woodwind/oboe_smoothness.py` on `r5_listen/`.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, end of "The radiation"):
  - "the top's slope (h8 up 10-25 dB too strong)";
  - "noise between the harmonics on the low notes (C4 +14 dB over Iowa ...)";
  - "a frozen sound (the model's harmonic levels move 0.01-0.04 dB frame to frame and its pitch 0 cents, Iowa's 0.1-0.2 dB and 0.7-1 c)";
  - the monopole comb.
- verdict: superseded (the C4 noise was a measure bug, O-033)
- why: n/a
- retry only if: n/a
- invalidated later?: Yes. C4's +14 dB was the measure (h21-h30 counted), fixed 2026-12-04 (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "The source", step 1).
- links: [reports/woodwind/oboe_radiation/README.md](../../../reports/woodwind/oboe_radiation/README.md)

### O-033 Source t1: the low notes' noise
- date: 2026-12-04   instrument: oboe
- hypothesis: Excess noise between the harmonics.
- family: players and searches
- depth: measure/tool
- method: `scripts/woodwind/oboe_source.py t1`.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "The source", step 1):
  - "there is none in excess ... the model's A#3-E4 are cleaner than Iowa's (-41 to -47 dB vs -37.6 to -40.2 at mf)".
  - "Iowa's extra energy is sidebands ~8-10 Hz off each harmonic (20 dB more aperiodic): the player's motion."
- verdict: falsified (no excess noise)
- why: n/a
- retry only if: n/a
- invalidated later?: n/a
- links: [reports/woodwind/oboe_source/README.md](../../../reports/woodwind/oboe_source/README.md); [docs/woodwind/OBOE_SOURCE_HANDOFF.md](../../../docs/woodwind/OBOE_SOURCE_HANDOFF.md); VST Experiments 626e5cc6

### O-034 Source t2: the cell held, the breath swept
- date: 2026-12-04   instrument: oboe
- hypothesis: The breath changes the beating reed's colour.
- family: breath, vocal tract, player loops
- depth: lumped reed
- method: `oboe_source.py t2`. The user heard it.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "The source", step 2):
  - "0.2-0.6 dB of top (4-16 kHz share) per dB of breath (E5 -1) ... <= 3 dB over a note's whole speaking range ... Iowa's top rises +10-14 dB mf -> ff".
  - "C4's and G4's cells are the same at mf and ff; mf = ff because the measured breath barely rises, not because cells hold gamma."
- verdict: falsified (the breath doesn't recolour). The user: "the breath's sweep sounds the same".
- why: The reed beats from its first speaking breath (shut 10-15 %).
- retry only if: n/a
- invalidated later?: It corrects the radiation handoff's premise (R-C: "cells hold gamma").
- links: [reports/woodwind/oboe_source/README.md](../../../reports/woodwind/oboe_source/README.md)

### O-035 Source t3: the bitten cushion, damping, slit viscosity, the opening
- date: 2026-12-04   instrument: oboe
- hypothesis: Which reed / lip lever has the size to darken.
- family: lip damping; embouchure (opening); the flow law (slit viscosity); reed closing
- depth: lumped reed
- method: `oboe_source.py t3` (Python reference patched in a namespace).
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "The source", step 3):
  - "Fig. 10's bitten opening is itself only ~2 dB darker than the free one".
  - The cushion: "-1.4 / +2.3 / -1.7 dB on C4 / G4 / E5".
  - "damping alone or the slit's viscosity ... darken a few dB but silence notes".
  - "The reed's opening at the same gamma ... is the one lever of the right size ... C4's radiated top -18.1 to -31.4 dB over x0.6-3.0, level -8 dB, +35 c".
  - "Today's mf is Iowa's ff in the middle register (G4 -20.6 vs -20.1, A4 -24.1 vs -24.0)".
- verdict: verified (the opening lever, against Iowa). Ear: pinched C4 x3.0 "a bit more nasal" than Iowa mf, "encouraging"; the lip cushion not darker.
- why: n/a
- retry only if: n/a
- invalidated later?: The player tops are fixed-f0 (O-048).
- links: [reports/woodwind/oboe_source/README.md](../../../reports/woodwind/oboe_source/README.md)

### O-036 Source t4: S-A's feasibility (the dynamic as the reed's opening)
- date: 2026-12-04   instrument: oboe
- hypothesis: A pinch on today's cells gives a darker mf.
- family: embouchure (opening); lip damping; stiffness
- depth: search
- method: `oboe_source.py t4` (Rust), 15 embouchures. The user heard it.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "The source"):
  - "the low register stops speaking when pinched (C4 6 / 2 / 1 of 15 at x1.6 / 2.2 / 3.0 ...)".
  - "E5 ... x1.6 with resonance x0.85 and damping x2 reaches Iowa mf's top (-39.1 vs -40.1 dB, +7 c)".
  - "The nasal band is today's: C4 at mf +13 dB at 2-3 kHz over Iowa mf ... only the reed's resonance at x0.7 removes it (48 c flat)".
  - Ear: E5 pinched "much closer to the real thing, the harsh buzz is gone".
- verdict: verified on E5 (against Iowa and by ear). Falsified on the low register as tested (attacks from silence).
- why: n/a
- retry only if: Done later. Fable showed that the "stops speaking" results were attacks from silence (O-052).
- invalidated later?: Yes, its "stops speaking" reading (`docs/fable/OBOE_DARKNESS_FINDINGS.md`).
- links: [reports/woodwind/oboe_source/README.md](../../../reports/woodwind/oboe_source/README.md)

### O-037 Source t5: A#3-G4 pinched with a lower resonance
- date: 2026-12-04   instrument: oboe
- hypothesis: Pinch plus a lower resonance (pitch restored by the reed volume) darkens the low notes.
- family: embouchure; stiffness; reed volume
- depth: search
- method: `oboe_source.py t5`.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "The source"): "per note D4, D#4, E4 reach Iowa mf's top and 2-3 kHz band, C4 / B3 / C#4 / G4 halfway, A#3 and F4 resist; no single setting beats today's on all nine."
- verdict: inconclusive (per note)
- why: The darker mf is an embouchure per note.
- retry only if: n/a
- invalidated later?: Same attack-from-silence caveat (O-052).
- links: [reports/woodwind/oboe_source/README.md](../../../reports/woodwind/oboe_source/README.md)

### O-038 Why the low end stays bright: directivity, losses, the opened notes
- date: 2026-12-04   instrument: oboe
- hypothesis: Something linear darkens the real oboe more on longer air columns.
- family: the passive path (wall loss, directivity); embouchure (opening)
- depth: passive / lumped reed
- method: `oboe_source.py` (the README has the numbers).
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "The source", "Why the low end stays bright"):
  - "a lossier bore darkens E5 more than A#3, goes 20-50 c flat and silences G4 (not it)".
  - "the notes that resist are the ones Option 1 opened to make them speak (A#3 2.45 mm^2, F4 2.15, C#4 2.77, against ~1.25 on D4-E4)".
- verdict: falsified (losses / directivity)
- why: The low register's brightness and its speaking trouble look like one problem: the reed-tube coupling there.
- retry only if: n/a
- invalidated later?: No. Wall loss was tried again 2026-12-05 (O-078).
- links: [reports/woodwind/oboe_source/README.md](../../../reports/woodwind/oboe_source/README.md)

### O-039 The player's airway coupled
- date: 2026-12-04   instrument: oboe
- hypothesis: The vocal tract in series darkens the tone.
- family: breath, vocal tract, player loops
- depth: lumped reed
- method: The clarinet's `tutti/woodwind/tract.py` in series (`oboe_source.probe_simulate`, `tract=`); three tract shapes.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "The player's airway, tried"): "the tract's impedance 20-50 dB under the bore's at the staple ... the tone moves <= 1 dB on A#3-E5 with three tract shapes, pitch <= 6 c; it tips A#3 ... to its octave."
- verdict: falsified
- why: The oboe's narrow bore outweighs the tract.
- retry only if: Record gives none.
- invalidated later?: No. The bassoon's H-series retried a tract (reader on the bassoon).
- links: [reports/woodwind/oboe_source/README.md](../../../reports/woodwind/oboe_source/README.md)

### O-040 Source t7: harmonicity is the playability gate; Philharmonia extracted
- date: 2026-12-04   instrument: oboe
- hypothesis: The low register's coupling and colour on the A#3 cone.
- family: tuning / design (harmonicity); embouchure
- depth: lumped reed (cone)
- method: `oboe_source.py t7`, `scripts/woodwind/oboe_source_probes.py`; Philharmonia samples as a second real player.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "The low register's coupling and colour"):
  - "a pinched reed (or the measured reed's ~3 kHz resonance) plays plain notes in f2/f1 ~2.007-2.03 and warbles exactly harmonic, squeaks / jumps from 2.05".
  - "The designed oboe's resisting low notes sit at exactly 2.000 (A#3 1.992, B3-C#4 2.000), the measured Strasser's at 2.05-2.10".
  - "inside it the source stays near -30 dB top at A#3 ... the reed has no non-beating register".
  - "the Philharmonia oboe ... is 20-40 dB darker on top than the model".
- verdict: verified (gate, by ear on the cone, O-022). The darkness claim: superseded.
- why: n/a
- retry only if: The tube is refitted into the window (never done).
- invalidated later?: Yes. "20-40 dB" was corrected to 2-24 dB (median ~15) by the framewise fix (O-048).
- links: [reports/woodwind/oboe_source/README.md](../../../reports/woodwind/oboe_source/README.md)

### O-041 E0: the reed under an imposed staple pressure
- date: 2026-12-04   instrument: oboe
- hypothesis: The reed's dynamics make the flow's top.
- family: reed closing; lag, two-rate, viscoelastic response
- depth: lumped reed
- method: `scripts/woodwind/oboe_lips.py e0 | e0-amplitude`. The played pressure is imposed exactly (back to 1e-11).
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "The reed alone and the lips", E0):
  - "a massless reed fed the same pressure is as bright (A#3 -14, E4 -20, G4 -19 dB against the dynamic -23 / -19 / -23)".
  - "damping x16 slows A#3's reopening 0.15 -> 0.57 ms and moves its top 2.5 dB".
  - "-47 to -77 dB never shutting ..., -32 to -40 grazing closure, -15 to -25 beating hard".
  - "The real oboe's mf sits where the reed barely shuts, the model's far past it."
- verdict: verified (as a model analysis; the "real mf barely shuts" premise was later contradicted by Grothe, O-045)
- why: The top is made where the pressure across the reed sweeps through closure.
- retry only if: n/a
- invalidated later?: Its interpretation, yes: "So a lipped double reed beats hard at mf ... (E0's map stays true physics, not the mechanism)" (O-045). That reading was itself later corrected by Fable (O-051).
- links: [reports/woodwind/oboe_lips/README.md](../../../reports/woodwind/oboe_lips/README.md); [docs/woodwind/OBOE_LIPS_HANDOFF.md](../../../docs/woodwind/OBOE_LIPS_HANDOFF.md); VST Experiments dbbe81de

### O-042 E0 + lips: a 1-DOF damping sweep and a 2-DOF blade + lip
- date: 2026-12-04   instrument: oboe
- hypothesis: The lip tissue (sourced modulus) darkens the flow.
- family: lip damping / lip tissue
- depth: two-mode
- method: `oboe_lips.py e0-lips`; lip modulus 33.7-303 kPa, thickness 8 mm, Q 0.46-1.8 (arXiv:2404.05056); blade 3-30 mg unsourced.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, E0 + lips): "at most -16 dB, mostly with the fundamental moving. None passes E0 as stated."
- verdict: falsified
- why: n/a
- retry only if: n/a
- invalidated later?: No.
- links: [reports/woodwind/oboe_lips/README.md](../../../reports/woodwind/oboe_lips/README.md)

### O-043 E1: the 2-DOF lip in the loop on the A#3 cone
- date: 2026-12-04   instrument: oboe
- hypothesis: In the loop (harmonicity window 2.013) the lip darkens.
- family: lip damping / lip tissue
- depth: two-mode (cone)
- method: `oboe_lips.py e1 | e1-sweep`.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, E1): "the contracted lip on a 2-3 mg blade is 11-14 dB darker than today at the same fundamental, starts the first register at gamma 0.10-0.12 (today 0.23) with no hysteresis (a direct onset), and at 3 mg its top brightens with the breath (-42 -> -34) as Iowa's does."
- verdict: superseded by E2 (the instrument)
- why: The rounding compounds every round trip.
- retry only if: A lip mechanism that rounds without a ~270 Hz resonance (record: L-B).
- invalidated later?: E2 shows the darkening is a heavy reed resonating near f0.
- links: [reports/woodwind/oboe_lips/README.md](../../../reports/woodwind/oboe_lips/README.md)

### O-044 E2: the 2-DOF lip on the instrument
- date: 2026-12-04   instrument: oboe
- hypothesis: E1's darkening holds on the instrument.
- family: lip damping / lip tissue
- depth: two-mode
- method: `oboe_lips.py e2`.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, E2):
  - "one heavy reed resonating at ~265-280 Hz ... it captures the pitch (D4 plays 275 Hz, G4 280; C4 and A#3 speak, 9-12 dB darker, A#3 67 c sharper)".
  - The ear: "the D4 capture a semitone low; the ear agrees with the top measure".
- verdict: falsified ("ruled out as built")
- why: The tissue's loss locks the 3 mg blade to the 0.1 g lip mass.
- retry only if: n/a
- invalidated later?: No.
- links: [reports/woodwind/oboe_lips/README.md](../../../reports/woodwind/oboe_lips/README.md)

### O-045 The walled sources read (Grothe, Gazengel, MDPI cane): L-A not built
- date: 2026-12-04   instrument: oboe (bassoon source)
- hypothesis: L-A (the regime directly, by harmonic balance) is grounded in reality.
- family: embouchure; lip damping; stiffness, material
- depth: measure/tool (literature)
- method: Sources fetched by the user to `cache/woodwind/sources/oboe/`.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "The walled sources read"):
  - Grothe: "in the normal playing regimes on the bassoon, the reed closes once per period" ... "So a lipped double reed beats hard at mf; the darkness is in the two-step's corners, not in avoiding closure".
  - Gazengel: "moving mass 2-6.3 g, damping 5.8-29 N s/m ... Q ~1.5, resonance 56-323 Hz".
  - MDPI: cane "670-1060 kg/m^3".
- verdict: not adopted (L-A dropped)
- why: n/a
- retry only if: n/a
- invalidated later?: YES, partly. Fable (`docs/fable/OBOE_DARKNESS_FINDINGS.md`): Grothe calls his machine's dynamic range "very small"; his Sec. 4.3 says "tight embouchures, with small slit heights, are required to play softly". So L-A was dropped on a partial reading. Harmonic balance (RT1-RT2) was never built.
- links: [docs/woodwind/OBOE_DEPTH_PLAN.md](../../../docs/woodwind/OBOE_DEPTH_PLAN.md); [docs/woodwind/DIFFERENTIABLE_TUNING_PLAN.md](../../../docs/woodwind/DIFFERENTIABLE_TUNING_PLAN.md)

### O-046 L-D: Gazengel's lip as a heavy lossy clamp on a tapered cane blade
- date: 2026-12-04   instrument: oboe
- hypothesis: A two-mode blade under a measured human lip gives darker corners with pitch held.
- family: lip damping / lip tissue; stiffness, material, cane, scrape
- depth: two-mode (beam)
- method: `scripts/woodwind/oboe_blade.py d0 | d2-check | d2-cone`; cane 870 kg/m³, 20 GPa, scrape provisional; k_s factor x20.8.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "L-D run"):
  - "free mode at 4.4 kHz against the played reed's ~3 kHz (46 % high); tip modal mass 10 mg".
  - "on the A#3 cone the lipped blade speaks only at gamma 0.45, 44-52 c flat and never darker than today; the free beam is brighter (-13.7 dB)".
- verdict: falsified ("ruled out as built")
- why: A measured human lip lumped on a 10 mg blade freezes it.
- retry only if: The contact's local compliance is measured (L-C).
- invalidated later?: No.
- links: [reports/woodwind/oboe_lips/README.md](../../../reports/woodwind/oboe_lips/README.md)

### O-047 The lip's contact swept (1050 contacts)
- date: 2026-12-04   instrument: oboe
- hypothesis: A spring-damper contact between cane and lip mass, inside physical ranges, passes the checks against real players.
- family: lip damping / lip tissue; reed closing / contact
- depth: two-mode (beam) / search
- method: `oboe_blade.py c0 | c1 | c2 | c4 | c-listen`; k_c 50-30000 N/m, r_c 0.02-2 N s/m, 2-10 mm, 3 tensions; `tests/woodwind/test_oboe_blade.py`.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "The lip's contact swept"):
  - "The funnel: 1050 -> 544 (mechanical screen) -> 15 (the A#3 cone) -> 0 (the instrument at mf) -> 0 (the band) ... every survivor's mf top is 10-33 dB brighter than the Iowa-Philharmonia band".
  - "the lip's bulk on any physical k_c resonates at <= 620 Hz, so at the reed's kHz ... the layer is just a spring and damper".
  - "No contact gives Gazengel's ~1.2 kHz lipped mode (0 of 1050)".
- verdict: falsified
- why: Three outcomes only: free blade (bright), locked (stops), lip mode near f0 (pitch captured).
- retry only if: Record gives none. (proposed) A distributed (shell) blade with a spread lip. The bassoon's deep reed later took that path.
- invalidated later?: The band numbers are fixed-f0 (the measure fix came the same day, after the sweep).
- links: [reports/woodwind/oboe_lips/README.md](../../../reports/woodwind/oboe_lips/README.md); [reports/woodwind/oboe_lips/listen_contact](../../../reports/woodwind/oboe_lips/listen_contact); [docs/woodwind/OBOE_CONTACT_SWEEP_HANDOFF.md](../../../docs/woodwind/OBOE_CONTACT_SWEEP_HANDOFF.md); VST Experiments 8d8230fc

### O-048 The top measure fixed (framewise f0)
- date: 2026-12-04   instrument: oboe
- hypothesis: The fixed-f0 top reading underreads real players whose pitch wanders.
- family: players and searches
- depth: measure/tool
- method: `oboe_source.framewise_top` (64 ms frames, f0 per frame); `reports/woodwind/oboe_lips/c_band.json` `_fw` fields.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "The same day, after the sweep"):
  - "Philharmonia's A#3 -71.0 fixed, -55.9 frame-wise ... -52.6 by its PSD; Iowa 1-3 dB; models unchanged".
  - The band (mf, Iowa / Philharmonia): A#3 -45.7 / -55.7, C4 -37.3 / -44.7, D4 -32.5 / -46.7, E4 -39.1 / -45.9, G4 -33.3 / -45.2, A4 -37.3 / -48.1, C5 -26.4 / -46.7, E5 -38.6 / -55.2.
  - "The gap to the model is 2-24 dB (median ~15), not 20-40, and the players differ 7-20 dB, not 15-25."
- verdict: verified (bug fix)
- why: Harmonic k wanders k times as far as f0.
- retry only if: n/a
- invalidated later?: It invalidates the earlier player-top numbers (O-026, O-031, O-035, O-040, O-047 and the Lips handoff's 20-40 dB).
- links: [reports/woodwind/oboe_lips/c_band.json](../../../reports/woodwind/oboe_lips/c_band.json); [reports/woodwind/oboe_lips/README.md](../../../reports/woodwind/oboe_lips/README.md)

### O-049 The room / mic test
- date: 2026-12-04   instrument: oboe
- hypothesis: The real recordings' darkness is partly the recording (mic, bell aim, room).
- family: the passive path (radiation, directivity, room)
- depth: passive
- method: `scripts/oboe_room.py` (not in this repo: left behind in VST Experiments, `docs/port/PORT_MANIFEST.md` "Left behind"). A KM 84 at 1.52 m anechoic (Iowa's setup); a tracking room; an extreme bound. The user heard it.
- result (`reports/woodwind/oboe_room/README.md`):
  - Iowa's setup: A#3 -26.1, C4 -23.4, D4 -30.5, E4 -21.8 vs dry -22.3 / -20.3 / -26.8 / -18.6.
  - "The recording explains ~3-5 dB, at most ~10 dB ... Against Iowa, recorded in the same setup, the gap stays 20 / 14 / 2 / 17 dB (A#3 / C4 / D4 / E4)".
  - The user: "the room takes didn't sound any darker; the oboe's low notes 'still sound like a kazoo'".
- verdict: falsified (as the main cause)
- why: n/a
- retry only if: n/a
- invalidated later?: No.
- links: [reports/woodwind/oboe_room/README.md](../../../reports/woodwind/oboe_room/README.md); [docs/port/PORT_MANIFEST.md](../../../docs/port/PORT_MANIFEST.md)

### O-050 "Machine-blown oboes are bright" (Almeida ISMRA 2016 Fig. 3)
- date: 2026-12-04   instrument: oboe
- hypothesis: Artificial mouths give bright oboes, so the darkness is a human's.
- family: embouchure (artificial vs human); players and searches (a literature reading)
- depth: measure/tool (literature)
- method: Reading Almeida 2016 Fig. 3 and Vergez 2003.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "The same day, after the sweep"): "a YOB-441 with a Légère reed and artificial lips, C#5, near the bell: h3-h9 to 4.8 kHz as strong as or stronger than h1".
- verdict: superseded (overturned by Fable)
- why: n/a
- retry only if: n/a
- invalidated later?: YES. `docs/fable/OBOE_DARKNESS_FINDINGS.md`: Fig. 3 "is recorded near the bell, stops at 4.8 kHz and is a pressure sweep ... a machine-blown oboe changes colour steeply with its operating point". "So 'what a human does that a machine doesn't' isn't supported."
- links: [docs/fable/HANDOFF_OBOE_DARKNESS.md](../../../docs/fable/HANDOFF_OBOE_DARKNESS.md); [docs/fable/OBOE_DARKNESS_FINDINGS.md](../../../docs/fable/OBOE_DARKNESS_FINDINGS.md)

### O-051 Fable darkness: bands (the model's mf is the players' ff)
- date: 2026-12-04   instrument: oboe
- hypothesis: Audit the darkness frame afresh.
- family: players and searches; embouchure
- depth: measure/tool
- method: `scripts/woodwind/oboe_darkness.py bands`.
- result (`docs/fable/OBOE_DARKNESS_FINDINGS.md`; `docs/woodwind/OBOE_DEPTH_PLAN.md`, "The darkness, audited"):
  - "The model's mf is the players' ff, band by band to 9 kHz on D4, G4, A4, C5".
  - "A#3 and C4 are brighter than Iowa's ff (4-10 dB at 2.5-6 kHz, 9-18 above 6 kHz: the kazoo)".
  - "Iowa's mf is 0-5 dB under its ff in level and 4-16 dB darker."
- verdict: verified (against Iowa / Philharmonia, framewise)
- why: n/a
- retry only if: n/a
- invalidated later?: No. Iowa's level steps were "trusted, not verified".
- links: [reports/woodwind/oboe_darkness/README.md](../../../reports/woodwind/oboe_darkness/README.md); VST Experiments 8d8230fc

### O-052 Fable: morph and frontier (the players' mf reached by continuation)
- date: 2026-12-04   instrument: oboe
- hypothesis: A dark mf regime exists in today's engine.
- family: embouchure (opening); lip damping
- depth: search (continuation)
- method: `oboe_darkness.py morph | frontier`; slit, p_M, damping and reed resonance moved together while the note sounds; `scripts/woodwind/fable_oboe_morph.py`.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "The darkness, audited"):
  - "The dark states have the slit at 2/3 of the cell's, the damping x2-4 and the swing at 1.0-1.2 p_M (the cells: 1.4-2.4)".
  - "Every earlier 'stops speaking' (t4 / t5, the contact sweep's check 2) was an attack from silence".
  - "One lever alone goes partway and then the note dies (morph; the slit / 1.5 alone: E4 -28.6, E5 -31.9 dB)."
- verdict: verified (the regime exists; checked against Iowa's mf top)
- why: n/a
- retry only if: n/a
- invalidated later?: No.
- links: [reports/woodwind/oboe_darkness/README.md](../../../reports/woodwind/oboe_darkness/README.md)

### O-053 Fable: settled (embouchure moved 0.15-0.40 s after the key)
- date: 2026-12-04   instrument: oboe
- hypothesis: From a tongued attack, moving the embouchure lands the dark mf.
- family: embouchure; players and searches
- depth: search
- method: `oboe_darkness.py settled`, three seeds, the describer.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "The darkness, audited"):
  - "E4 -39.0 dB at -3.8 dB (Iowa mf -38.5), A4 -35.8 at -3.9 (-37.5), C5 -30.8 at -4.8 (-26.5), E5 -38.2 at -2.9 (-38.4); G4 -30.7 at -5.8 (-33.1)".
  - "The low register stays unexplained. At Iowa's level step A#3, C4 and D4 settle 5-17 dB short of Iowa's mf (A#3 -39.8 only at -10.9 dB ...)".
  - The user's ear (`docs/fable/HANDOFF_OBOE_SETTLE_ADOPT.md`): the late move "janky"; with the tongue "quite good actually".
- verdict: adopted? Approved by ear for a build, then built behind a switch and not adopted (O-073).
- why: n/a
- retry only if: n/a
- invalidated later?: No.
- links: [reports/woodwind/oboe_darkness/README.md](../../../reports/woodwind/oboe_darkness/README.md); [docs/fable/HANDOFF_OBOE_SETTLE_ADOPT.md](../../../docs/fable/HANDOFF_OBOE_SETTLE_ADOPT.md)

### O-054 Fable: census, cone negatives, closing shares
- date: 2026-12-04   instrument: oboe
- hypothesis: Some physical reed on a cone is dark at A#3.
- family: stiffness; the reed's own loss; reed closing
- depth: search (cone)
- method: `oboe_darkness.py census | cone | closing`; 240 random physical reeds per note.
- result (`docs/woodwind/OBOE_DEPTH_PLAN.md`, "The darkness, audited"):
  - "a reed at 3 kHz, Q 1 with the measured free reed's 27-35 kPa holds the first register down to 3.9-5.0 kPa ... but is no darker; p_M 13-35 kPa, Q 3 to 0.12 and the closure's smoothing 0.07-10 ... leave the top between -10 and -20 dB".
  - "Over 4 kHz half to three quarters of the energy sits within 0.12 ms of the closing instant."
  - Census: "the median reed is as bright as today's ... the few that are dark while loud have a small slit (0.8-1.9 mm^2) and a heavily damped or rounded closure".
- verdict: falsified (no cone reed darkens A#3)
- why: n/a
- retry only if: n/a
- invalidated later?: No.
- links: [reports/woodwind/oboe_darkness/README.md](../../../reports/woodwind/oboe_darkness/README.md)

### O-055 Fable: Fig. 7 (the tube against Almeida 2016's YOB-441)
- date: 2026-12-04   instrument: oboe
- hypothesis: The tube's upper impedance peaks are too tall.
- family: the passive path (bore, holes)
- depth: passive
- method: `oboe_darkness.py fig7`; `data/datasheets/almeida_2016_fig7.csv`.
- result (`docs/fable/OBOE_DARKNESS_FINDINGS.md`; `reports/woodwind/oboe_darkness/README.md`): measured peaks "612 +16.6 / 1312 +8.5 / 1576 +5.1 / 2136 +3.2 / 2516 -0.3 / 2812 +6.2" vs main "609 +15.7 / 1267 +10.0 / 1539 +10.2 / 2077 +9.9 / 2534 +8.6 / 3045 +7.3". OBOE_DEPTH_PLAN: "peaks at 1.5-2.6 kHz stand 5-9 dB taller (another maker's oboe, one fingering)".
- verdict: inconclusive (a lead). One fingering, every key released, another maker.
- why: n/a
- retry only if: A measured input impedance for Bb3-D4 to 6 kHz (the findings' list).
- invalidated later?: Partly answered by O-076 (Bb3 within 3 dB to 1.9 kHz). The open-hole excess was confirmed later in `docs/woodwind/TONE_HOLE_PLAN.md` (2026-12-06, outside the slice).
- links: [reports/woodwind/oboe_darkness/README.md](../../../reports/woodwind/oboe_darkness/README.md)

### O-056 Emitter: do real players start bright and settle?
- date: 2026-12-04   instrument: oboe
- hypothesis: Real players are bright for ~0.5 s like Fable's settled files.
- family: players and searches
- depth: measure/tool
- method: `scripts/woodwind/oboe_emitter.py onsets`.
- result (`reports/woodwind/oboe_emitter/README.md`, section 1): Iowa A#3 mf "-36.6 | -41.2 | -43.3 ..." over 0-50 / 50-100 / 100-200 ms; settled late "-23.8 | -22.2 | -22.6 | -27.3 | -38.5". "Real players are a little brighter only in the first ~50 ms and dark from 50-100 ms on".
- verdict: verified (against Iowa / Philharmonia)
- why: n/a
- retry only if: n/a
- invalidated later?: No.
- links: [reports/woodwind/oboe_emitter/README.md](../../../reports/woodwind/oboe_emitter/README.md); Tutti 235b88f

### O-057 Emitter: the move with the tongue (over 50 ms)
- date: 2026-12-04   instrument: oboe
- hypothesis: Moving the settled embouchure with the tongue lands every note dark.
- family: embouchure; players and searches
- depth: search
- method: `oboe_emitter.py early`; 0-60 ms after the tongue, over 20-100 ms; 3 seeds.
- result (`reports/woodwind/oboe_emitter/README.md`, section 2):
  - "Moved at 0 ms over 50 ms, every note (A#3, C4, D4, E4, G4, A4, C5, E5) lands on the same settled body, on three seeds".
  - "Over 20 ms is too abrupt (A#3: a double and a squeak)."
  - Ear (`docs/fable/HANDOFF_OBOE_SETTLE_ADOPT.md`): "quite good actually".
- verdict: adopted (heard) for a build (O-072 / O-073)
- why: n/a
- retry only if: n/a
- invalidated later?: No.
- links: [reports/woodwind/oboe_emitter/listen_early](../../../reports/woodwind/oboe_emitter/listen_early)

### O-058 Emitter: the body inverted (the flow a real reed needs)
- date: 2026-12-04   instrument: oboe
- hypothesis: Dividing the players' radiated harmonics by the body's linear H gives the real reed's flow.
- family: reed closing; the passive path
- depth: measure/tool
- method: `oboe_emitter.py emitter`; H from `oboe_radiation.tube_solution`; check on the model's own flow.
- result (`reports/woodwind/oboe_emitter/README.md`, section 3):
  - "the model's own flow through H gives its radiated sound within 0.1-1.3 dB to 9 kHz (-2.8 dB at 9-16 kHz...)".
  - A#3 4000-6000 Hz band: model -24.8, Iowa mf -44.7, Phil mf -58.9.
  - "the model's closing edge is vertical where the players' slope over ~0.3 ms, and the model sits on a flat plateau while shut".
- verdict: verified as self-consistency. The real-flow result depends on the body being right.
- why: n/a
- retry only if: n/a
- invalidated later?: Its caveat: "The players' flows assume our body is right" (same README, "Caveats"). See section 6 (open-hole excess).
- links: [reports/woodwind/oboe_emitter/README.md](../../../reports/woodwind/oboe_emitter/README.md)

### O-059 Emitter: the parametric pulse and the swapped edge
- date: 2026-12-04   instrument: oboe
- hypothesis: The closing edge's duration alone takes the model to the player.
- family: reed closing; magic forces (an imposed pulse)
- depth: magic
- method: `oboe_emitter.py pulses`; a raised-cosine rise, quarter-cosine fall, first-order low-pass ta. The user heard it.
- result (`reports/woodwind/oboe_emitter/README.md`, section 4):
  - Fall (ms) model / Iowa mf: A#3 0.08 / 0.39, C4 0.05 / 0.21, D4 0.10 / 0.17, E4 0.13 / 0.20, G4 0.17 / 0.14 (misfit 8.5 dB).
  - Edge swapped: A#3 -21.2 -> -37.1 (Iowa pulse -42.4), C4 -20.0 -> -37.7, D4 -23.9 -> -34.5, E4 -23.1 -> -37.6, G4 -19.8 -> -26.2.
  - "On A#3-E4 the closing edge alone takes the model to the player."
  - Ear: `As3_6_body_model_pulse_iowa_fall` "sounds much better, not kazoo like at all any more".
- verdict: verified (magic, by ear and against Iowa)
- why: The kazoo is the closing edge in time.
- retry only if: n/a
- invalidated later?: No.
- links: [reports/woodwind/oboe_emitter/README.md](../../../reports/woodwind/oboe_emitter/README.md); [docs/woodwind/OBOE_EMITTER_HANDOFF.md](../../../docs/woodwind/OBOE_EMITTER_HANDOFF.md)

### O-060 Edge: the fold (zeta_eff)
- date: 2026-12-04   instrument: oboe
- hypothesis: Why the model's edge is vertical.
- family: the flow law, film, leak, Bernoulli
- depth: lumped reed (analysis)
- method: `scripts/woodwind/oboe_reed_edge.py` (hooks; off = bit for bit).
- result (`reports/woodwind/oboe_edge/README.md`, "The answer: the edge is the fold"):
  - "the flow holds ~140 ml/s, even rising, until S is almost 0, then drops in a few samples".
  - zeta_eff: A#3 3.2 (fall 0.08), C4 2.3 (0.05), D4 1.2 (0.10), E4 1.0 (0.13), G4 1.1 (0.17).
  - "Past 1 the closure is a fold ... the kazoo notes are the deepest folds."
- verdict: verified (as analysis)
- why: Bernoulli holds the flow while the staple pressure dives (dp to 2.4 p_M).
- retry only if: n/a
- invalidated later?: No.
- links: [reports/woodwind/oboe_edge/README.md](../../../reports/woodwind/oboe_edge/README.md); Tutti 0c12a37

### O-061 Edge candidates: the reed's dynamics, soft contact, squeeze film (A#3)
- date: 2026-12-04   instrument: oboe
- hypothesis: A reed that can't follow, a soft progressive contact or a squeeze film softens A#3's edge.
- family: lag, two-rate, viscoelastic response; reed closing / contact; lip damping; the flow law (film)
- depth: lumped reed
- method: Hooks dp 0.05-0.16 ms, fr x0.5-0.9, dm x2-16; squeeze film g_ref 3e3-3e5; contact k 1-10 x w_r² from 0.1-0.3 S0.
- result (`reports/woodwind/oboe_edge/README.md`, candidates table):
  - Reed lag / damping: "edge unchanged (fall 0.05-0.17, steepest 40-50, top -20 to -22); dp >= 0.13, dm >= 5 silent".
  - Squeeze film: "the smooth minimum ... but the flow still drops in a few samples; top -23".
  - Soft contact: "edge unchanged (steepest 35-50, top -21.6 to -23.3)".
- verdict: falsified
- why: They reshape S near 0, not the flow.
- retry only if: n/a
- invalidated later?: s1_As3.json rows at "cents -50" were analysed at the wrong f0 (rerun in s2). "Its squeeze-film, contact and volume rows ... stand."
- links: [reports/woodwind/oboe_edge/README.md](../../../reports/woodwind/oboe_edge/README.md)

### O-062 Edge candidates on the flow side: area low-pass (magic), slit viscosity, jet inertia
- date: 2026-12-04   instrument: oboe
- hypothesis: Something on the flow side tapers the fall.
- family: the flow law, film, leak, Bernoulli; magic forces (low-pass)
- depth: lumped reed / magic
- method: Hooks lp 0.05-0.3 ms; Poiseuille l 1-64 mm; jet inertia l 0.5-32 mm.
- result (`reports/woodwind/oboe_edge/README.md`):
  - "0.1 ms: fall 0.29, steepest 22, top -31.2, flow h1 unchanged, -54 c"; ">= 0.13 silent".
  - Slit viscosity: "l 8 mm: fall 0.22, top -25.7, -1 dB h1; ... >= 16 silent or squeak".
  - Jet inertia: "fall to 0.15 but brighter (top -18 to -21)".
  - "The flow-side hooks don't carry across notes: lp 0.1 silences C4 and D4, viscosity 8 mm D4 and E4."
- verdict: falsified (the physical ones). Magic low-pass: inconclusive (it works on A#3 only).
- why: n/a
- retry only if: n/a
- invalidated later?: No.
- links: [reports/woodwind/oboe_edge/README.md](../../../reports/woodwind/oboe_edge/README.md)

### O-063 Edge candidates: channel duct, reed volume, staple wall loss, stiffer reed
- date: 2026-12-04   instrument: oboe
- hypothesis: The volume, channel or staple losses soften the edge.
- family: reed volume and channel; the passive path (wall loss); stiffness
- depth: lumped reed
- method: Hooks as tabled.
- result (`reports/woodwind/oboe_edge/README.md`):
  - Channel as a duct: "brighter (top -13.8 to -21.7): the volume is the slit's high-frequency shunt".
  - Volume: "smaller: brighter (-12 to -17); larger: -25 at x2, -45 c".
  - Staple wall loss: "edge unchanged; x4 near the reed or x3 whole: silent".
  - Stiffer reed: "silent (gamma too low)".
- verdict: falsified
- why: n/a
- retry only if: n/a
- invalidated later?: No.
- links: [reports/woodwind/oboe_edge/README.md](../../../reports/woodwind/oboe_edge/README.md)

### O-064 Edge: the settled (pinched, damped) regime has the edge
- date: 2026-12-04   instrument: oboe
- hypothesis: Fable's settled states close like the players.
- family: embouchure (opening); lip damping
- depth: search
- method: `oboe_reed_edge.py` on `oboe_darkness.SETTLED`, 3 seeds. The user heard it.
- result (`reports/woodwind/oboe_edge/README.md`, "The regime has the edge"):
  - E4 "-39.0 | 0.24 | 17" at LUFS -4.4.
  - A#3 "-39.8 | 0.23 | 13 | -13.5 dB" flow h1.
  - "A#3 gets the edge only 12 dB down: the pinch lowers zeta (~ S0 / sqrt(p_M)) and the flow (~ S0 sqrt(p_M)) together."
  - Ear: "darken audibly, 'although there is some jankiness due to the notes needing to settle'".
- verdict: verified on E4 (against Iowa). A#3 fails on level.
- why: n/a
- retry only if: n/a
- invalidated later?: No.
- links: [reports/woodwind/oboe_edge/README.md](../../../reports/woodwind/oboe_edge/README.md)

### O-065 Edge: A#3's cone, the harmonicity window accepts a slow edge
- date: 2026-12-04   instrument: oboe
- hypothesis: A slow edge plays on A#3 only inside the harmonicity window.
- family: tuning / design (harmonicity); magic (low-pass)
- depth: lumped reed (cone)
- method: `scripts/woodwind/oboe_reed_edge_cone.py`.
- result (`reports/woodwind/oboe_edge/README.md`, "A#3's cone"):
  - "in the window (2.013) it plays with the players' edge: gamma 0.37, lp 0.2 / 0.3 ms: fall 0.29 / 0.39 ms ... top -40 / -45 dB (the reed no longer shuts; 50-70 c flat)".
  - "On the instrument A#3 is 1.992, C4 2.000, D4 2.001, E4 2.007".
- verdict: inconclusive (the instrument's harmonicity was not moved)
- why: n/a
- retry only if: The tube is refitted into the window (edge option 2). Never done.
- invalidated later?: No.
- links: [reports/woodwind/oboe_edge/README.md](../../../reports/woodwind/oboe_edge/README.md)

### O-066 Reed-deep D0: the 2D Navier-Stokes validation, and the laws against Almeida 2007
- date: 2026-12-04/05   instrument: oboe
- hypothesis: The solver is trustworthy; a resolved flow law fits the measured reed.
- family: the flow law, film, leak, Bernoulli
- depth: measure/tool (2D CFD)
- method: `tutti/woodwind/depth/flow2d.py`, `crates/tutti-deep`, `tests/woodwind/test_reed_deep.py`, `scripts/woodwind/reed_deep_flow.py poiseuille | slot`.
- result (`reports/woodwind/reed_deep/README.md`, "D0: validation"):
  - Poiseuille "0.99888 ... 0.99984".
  - Slot "The solver's 0.69-0.73 is ~6-10 % high on contraction-limited flow".
  - Almeida 2007 fit rms rising: Bernoulli 15.6, + recovery 11.2, engine 10.7, resolved beam 19.4, lip1 21.0, lip3 24.0 ml/s.
  - "No law reaches the measured peak with a linear reed".
- verdict: verified (solver). The resolved laws fit worse.
- why: "The early peak is the reed's, not the flow's: a reed that stiffens as it closes".
- retry only if: n/a
- invalidated later?: No.
- links: [reports/woodwind/reed_deep/README.md](../../../reports/woodwind/reed_deep/README.md); [docs/woodwind/REED_MOUTH_DEEP_PLAN.md](../../../docs/woodwind/REED_MOUTH_DEEP_PLAN.md); Tutti a43488f

### O-067 The water film (wf hook)
- date: 2026-12-04/05   instrument: oboe
- hypothesis: A capillary water film between the blades softens the closing.
- family: the flow law, film, leak, Bernoulli
- depth: lumped reed
- method: The `wf` hook in `scripts/woodwind/oboe_reed_edge.py`; films 5-20 um, Laplace 2 gamma / h, Reynolds squeeze.
- result (`reports/woodwind/reed_deep/README.md`, "The water film"):
  - "It doesn't give the edge: A#3's fall stays 0.044-0.077 ms (today 0.077), the top -19 to -22 dB".
  - "E4 either stops speaking (the bridge holds it shut: 9 of 14 variants) or sharpens".
- verdict: falsified
- why: Capillary adhesion "acts after the flow has already fallen".
- retry only if: n/a
- invalidated later?: No.
- links: [reports/woodwind/reed_deep/README.md](../../../reports/woodwind/reed_deep/README.md)

### O-068 Reed-deep D1: the discharge map and the fold
- date: 2026-12-04/05   instrument: oboe
- hypothesis: A resolved flow through the closing gap tapers where Bernoulli snaps.
- family: the flow law; reed closing / slit geometry (lip-flattened tip)
- depth: measure/tool (2D CFD) to lumped law
- method: `reed_deep_flow.py map`; shapes beam, lip1, lip3; strip theory onto A#3.
- result (`reports/woodwind/reed_deep/README.md`, "The flow law on A#3 and its fold"):
  - zeta_eff: Bernoulli 4.4, engine 3.25, beam 5.1, lip1 3.8, lip3 3.0.
  - One-way fall: 0.096 / 0.083 / 0.103 / 0.068 / 0.066 ms vs players 0.39 / 0.28.
  - "A throttle that switches on over a narrow range of gaps moves the fold; it doesn't remove it."
- verdict: falsified ("The answer: no")
- why: n/a
- retry only if: 3D side-edge flow, or a lip-flattened length that varies with the opening (both untested; "What D1 leaves").
- invalidated later?: No.
- links: [reports/woodwind/reed_deep/README.md](../../../reports/woodwind/reed_deep/README.md)

### O-069 Reed-deep D1: the unsteady closing (beam)
- date: 2026-12-05   instrument: oboe
- hypothesis: Flow inertia and unsteady boundary layers taper the fall.
- family: the flow law
- depth: measure/tool (2D CFD)
- method: `reed_deep_flow.py closing --note A#3 --shape beam` (2.1 h).
- result (`reports/woodwind/reed_deep/README.md`, "The unsteady closing"): "The flow's 80-20 % fall is 47 us against 51 us for Bernoulli ... the flow's inertia and the unsteady boundary layers add nothing that tapers."
- verdict: falsified
- why: n/a
- retry only if: The lip shapes' closings (not run, ~2 h each).
- invalidated later?: No.
- links: [reports/woodwind/reed_deep/README.md](../../../reports/woodwind/reed_deep/README.md)

### O-070 After D1: the real reed's slit speed and the static floor
- date: 2026-12-05   instrument: oboe
- hypothesis: The real slit shuts slower than ours.
- family: reed closing; the flow law (leak)
- depth: measure/tool
- method: `scripts/woodwind/reed_deep_real.py` -> `reports/woodwind/reed_deep/real_reed.json`.
- result (`reports/woodwind/reed_deep/README.md`, "After D1"):
  - From 55 %: real free 155-186 us, bitten 92 us, engine E4 125-135, A#3 500.
  - "The slit's motion isn't the difference: ours shuts at the real reed's pace."
  - Fig. 13: "The flow falls in a straight line from its peak ... and levels off at ~9 % of its peak once the blades touch"; leak "~0.10 mm^2".
- verdict: verified (against Almeida 2002 / 2007)
- why: n/a
- retry only if: n/a
- invalidated later?: No.
- links: [reports/woodwind/reed_deep/README.md](../../../reports/woodwind/reed_deep/README.md)

### O-071 The leak (lk hook)
- date: 2026-12-05   instrument: oboe
- hypothesis: The measured reed's leak (~0.03 S0) softens the edge.
- family: the flow law, film, leak, Bernoulli
- depth: lumped reed
- method: `oboe_reed_edge.py` `lk:share` (0.01 / 0.03 / 0.05); 96 runs, 3 seeds; on today's and settled cells. The user decided.
- result (`reports/woodwind/oboe_leak/README.md`, "What it says"):
  - "The leak doesn't touch the edge on today's cell. The fall stays 0.04-0.14 ms (A#3 even shortens, 0.076 -> 0.049)".
  - "near_min lands in the players' band on all three (0.062 / 0.037 / 0.055)" at lk 0.05.
  - "On the settled cell the leak is a cost ... with lk 0.05 all four stop".
  - settled + lk 0.01 A#3 top "-44.7".
- verdict: rejected by the user ("no leak", `docs/woodwind/OBOE_DEPTH_PLAN.md`)
- why: A positive conductance in parallel lowers the loop's gain.
- retry only if: Record gives none. (proposed) Retry on a reed whose cells have gain margin (not threshold-hugging settled cells).
- invalidated later?: No.
- links: [reports/woodwind/oboe_leak/README.md](../../../reports/woodwind/oboe_leak/README.md); [docs/woodwind/OBOE_LEAK_HANDOFF.md](../../../docs/woodwind/OBOE_LEAK_HANDOFF.md); Tutti 4d86273

### O-072 Settle: the recipe in phrases (the gate)
- date: 2026-12-05   instrument: oboe
- hypothesis: The darkness study's settled states survive phrases.
- family: embouchure; players and searches
- depth: search
- method: `scripts/woodwind/oboe_settle.py`; gate of 426 notes.
- result (`reports/woodwind/oboe/settle/README.md`, "What decided it" 1):
  - "main 15, recipe 63 (slurred straight), recipe 'attack' ... 33".
  - "the mp breath x 0.95 silences 7 of 8 recipe notes".
- verdict: falsified (the recipe sits on its threshold)
- why: n/a
- retry only if: n/a
- invalidated later?: No.
- links: [reports/woodwind/oboe/settle/README.md](../../../reports/woodwind/oboe/settle/README.md)

### O-073 Settle: the robust-state search and the mix3 candidate
- date: 2026-12-05   instrument: oboe
- hypothesis: Robust settled states exist per note.
- family: embouchure; players and searches
- depth: search
- method: 720 points per note (k_s 1.2-3.0, p_M 0.8-1.3, damping 1-6, reed Hz 0.85-1.3); robust across breath 0.88-1.05, seeds, neighbours; `oboe_design.Oboe.settle` (off). The user heard it.
- result (`reports/woodwind/oboe/settle/README.md`):
  - "11 of 32 notes have one ... none for B3, C4, D4, D#4".
  - Candidate: bench "70 / 70"; gate "15 / 16"; K. 314 "163 / 162"; "tops in the Iowa-Philharmonia mf band 4 of 32 / 5 of 32"; "mf -> ff rise of the top, median (Iowa 10.0 dB) 0.6 dB / 1.2 dB".
  - "No source says real oboists move the embouchure after the attack."
- verdict: not adopted. The user: "not a bad oboe", the Mozart takes "pretty good" (`docs/woodwind/OBOE_DEPTH_PLAN.md`).
- why: n/a
- retry only if: Record gives none. (proposed) Retry if the low notes get gain margin (harmonicity refit).
- invalidated later?: No.
- links: [reports/woodwind/oboe/settle/README.md](../../../reports/woodwind/oboe/settle/README.md); [docs/fable/HANDOFF_OBOE_SETTLE_ADOPT.md](../../../docs/fable/HANDOFF_OBOE_SETTLE_ADOPT.md); Tutti 4d86273 / 1f68f2f

### O-074 The EQ from our oboe to the players' (step E)
- date: 2026-12-05   instrument: oboe
- hypothesis: How uniform the gap is; body or source (mf vs ff).
- family: the passive path (body); players and searches
- depth: measure/tool
- method: `scripts/woodwind/oboe_eq.py curves | analyse | listen`; 32 notes A#3-F6 x pp / mf / ff; Iowa plus Philharmonia; per-harmonic, framewise f0, to 16 kHz. The user heard it.
- result (`reports/woodwind/oboe/eq/README.md`):
  - Global curve at 4-8 kHz: pp -9.7, mf -16.3, ff -6.2; Iowa -> Phil mf -10.8, ff -8.2.
  - Median residual, global (Hz): mf 6.8, ff 6.6 vs floor 7.1 / 6.8.
  - "ff curve - mf curve ... model -> players ... 4-8 kHz +10.1" vs the floor +2.6.
  - "Most of the mf gap is the source."
  - "A part is the same at every dynamic. About -6 dB at 4-8 kHz at ff, -9 dB in the low register."
  - "The players have 2-5 dB more at 1-2 kHz than we do".
  - "The Hz test can't tell the body from the reed here."
- verdict: verified (as intuition, against two references). The user: "a good test" (memory `oboe-top.md`; no report quotes it).
- why: The body is linear; the source isn't.
- retry only if: n/a
- invalidated later?: No.
- links: [reports/woodwind/oboe/eq/README.md](../../../reports/woodwind/oboe/eq/README.md); [docs/woodwind/OBOE_TOP_HANDOFF.md](../../../docs/woodwind/OBOE_TOP_HANDOFF.md); Tutti 310a249

### O-075 Low body: the engine against its own frequency domain
- date: 2026-12-05   instrument: oboe
- hypothesis: The time stepping loses nothing.
- family: the passive path
- depth: passive
- method: `scripts/woodwind/oboe_low_body.py td`; volume-velocity impulse, 1 s at 96 kHz, A#3-F4 plus G4, C5.
- result (`reports/woodwind/oboe/low_body/README.md`, section 1): rms TD - FD "0.14-0.17" (0.1-1.5 kHz), "0.27-0.35" (1.5-3), "0.58-0.70" (3-5), "0.57-0.84" (5-8 kHz).
- verdict: verified (self-consistency)
- why: n/a
- retry only if: n/a
- invalidated later?: No.
- links: [reports/woodwind/oboe/low_body/README.md](../../../reports/woodwind/oboe/low_body/README.md)

### O-076 Low body: Bb3 against five Howarth S10s (Mamou-Mani 2012 Fig. 10)
- date: 2026-12-05   instrument: oboe
- hypothesis: The lowest note's tube is right in absolute units.
- family: the passive path (bore)
- depth: passive
- method: `oboe_low_body.py bias`; peaks read by eye (`data/datasheets/mamou_mani_2012_fig10_peaks.csv`, about ±0.5 dB); the model cut at the staple's top with 253 mm³ in front.
- result (`reports/woodwind/oboe/low_body/README.md`, 2a):
  - Main today re measured at 233 ... 2390 Hz: "+2.7 | +2.8 | +1.3 | +1.5 | +1.2 | +0.1 | +0.4 | -0.8 | -4.1 | -2.4".
  - "within -0.8 to +2.8 dB of their ten peaks up to 1.9 kHz, and 2-4 dB under them at 2.1-2.4 kHz".
  - Measured range 0-2.5 kHz.
- verdict: verified. Limits: Bb3 only (every hole shut), 0-2.4 kHz, peaks only, against Howarths (Iowa's maker).
- why: n/a
- retry only if: n/a
- invalidated later?: No. Its scope is wider in CLAUDE.md and memory ("the tube is right"); see section 6.
- links: [reports/woodwind/oboe/low_body/README.md](../../../reports/woodwind/oboe/low_body/README.md); [data/datasheets/mamou_mani_2012_fig10_peaks.csv](../../../data/datasheets/mamou_mani_2012_fig10_peaks.csv)

### O-077 Low body: Plitnik & Strong 1979 (the Strasser, B3-G4)
- date: 2026-12-05   instrument: oboe
- hypothesis: The model matches Benade's 1970 measured Strasser in shape.
- family: the passive path (bore, wall loss)
- depth: passive
- method: `oboe_low_body.py ps`; digitized to `data/datasheets/plitnik_strong_1979_measured.csv` (±1 dB); relative dB, shape only.
- result (`reports/woodwind/oboe/low_body/README.md`, 2b):
  - Peak-to-dip measured "26.2 / 13.0 / 8.1" vs Strasser model "36.0 / 19.0 / 12.6" (<1.2 / 1.2-2 / 2-3 kHz); wall x2 "25.4 / 13.1 / 8.2".
  - 2-3 kHz re top: measured "-15.0", model "-7.6", wall x2 "-4.7".
  - "The slope is what losses don't fix."
- verdict: inconclusive (its weight was reduced by 2a: "2b's sharpness is probably partly the old measurement's")
- why: n/a
- retry only if: n/a
- invalidated later?: Discounted, not invalidated.
- links: [reports/woodwind/oboe/low_body/README.md](../../../reports/woodwind/oboe/low_body/README.md); [data/datasheets/plitnik_strong_1979_measured.csv](../../../data/datasheets/plitnik_strong_1979_measured.csv)

### O-078 Low body: Fig. 7 variants, the loss audit, the wall loss in the engine
- date: 2026-12-05   instrument: oboe
- hypothesis: More wall or chimney loss darkens the low register's ff top.
- family: the passive path (wall loss, chimneys, end correction)
- depth: passive
- method: `oboe_low_body.py fig7 | audit | engine`.
- result (`reports/woodwind/oboe/low_body/README.md`, 2c and 3):
  - Fig. 7: "Here the first peak agrees and the upper ones don't" (measured 1576 +5.1, 2134 +3.2, 2516 -0.3 vs model 1539 +10.2, 2076 +9.9, 2534 +8.6).
  - Engine wall x2: "-2.4 to -3.4 on C4, C#4, F4, G4 ... -29 to -50 c ... A#3, B3 and D4 drop to a near-sine at mf and ff ... G4 at mf stops".
  - "The target was to close +8 dB on A#3-F4 at ff."
- verdict: falsified (loss is not the darkener). The user: "leave the tube; work on the reed".
- why: Every loss term lowers the first peaks as much as the upper ones.
- retry only if: The holes' external interaction in 1D (Lefebvre 2013) for the open fingerings.
- invalidated later?: No. A repeat of 2026-11-29 (O-002) and O-038's lossier bore.
- links: [reports/woodwind/oboe/low_body/README.md](../../../reports/woodwind/oboe/low_body/README.md)

---

### O-101 R1(a): the shallow reed by more lip damping (`dm:x`)
- date: 2026-12-05   instrument: oboe
- hypothesis: more damping on the reed (the lips' real knob) makes the low notes' reed vibrate less deeply and darker.
- family: lip damping / lip tissue
- depth: lumped reed
- method: `scripts/woodwind/oboe_shallow.py` driving hooks in `scripts/woodwind/oboe_reed_edge.py`; `dm:` x2/x3/x4/x6 of each note's cell, ramped in `@0.2-0.45`; held 2.1 s at mf, Python reference; notes A#3 B3 C4 D4 E4 F4 + controls G4 C5; 350 runs at mf over all R1 variants (seeds 1-3 on the shortlist), 64 at ff; measured top (4-16 kHz share, `top_of_recording`), fall_ms / steepest fall (`oboe_emitter` pulse fit), shut share, describer; targets = Iowa / Philharmonia + the body inversion (`targets.json`). Heard (O-104).
- result: "Damping mostly lowers the pitch. Only A#3 darkens much: 17-22 dB at x4-x6, but 50 c flat. Elsewhere it gives 1-8 dB at 20-50 c flat. It stops B3 at x4 and G4 at x4." "The reed keeps beating: its shut share falls only from 0.10-0.15 to 0.08-0.12." At ff "Damping x4 is 22-52 c flat" (reports/woodwind/oboe/shallow/README.md, "Results at mf", "At ff").
- verdict: falsified (and rejected by ear with the rest of R1)
- why: damping alone doesn't set the top (same as darkness experiment 7); it detunes first.
- retry only if: record gives none. (proposed) only as frequency-independent (viscoelastic) loss, not viscous damping - and that was R2 (O-130..O-132).
- invalidated later?: no
- links: [reports/woodwind/oboe/shallow/README.md](../../../reports/woodwind/oboe/shallow/README.md); [reports/woodwind/oboe/shallow/table_mf.md](../../../reports/woodwind/oboe/shallow/table_mf.md); [scripts/woodwind/oboe_shallow.py](../../../scripts/woodwind/oboe_shallow.py); commit 51d658d

### O-102 R1(b): a depth limiter on what the air sees (`xl:depth[,knee]`)
- date: 2026-12-05   instrument: oboe
- hypothesis: if the air sees a softly limited opening (never below ~(1-depth) S0, closing rounded), the low notes get the players' closing edge.
- family: reed closing / contact / seam / slit geometry; magic forces (non-physical by construction)
- depth: magic (air-path only; reed force and contact lines untouched)
- method: as O-101; `xl:` depths 2 / 1.5 / 1.25 / 1 / 0.8 / 0.6, knee 4; `S0_tip - L tanh((S0_tip - s)/L)`; check: `xl:1e6` agrees with today to 1e-12; everything off bit for bit (`oboe_reed_edge.py check`, A#3 max |diff| 0).
- result: "The limiter is the only way that gives the players' closing edge in tune." E4 -18.6 -> **-32.4** dB (Iowa -39.3), fall 0.13 -> 0.19 ms; A#3 -22.2 -> -29.2, fall 0.26 ms, -7 dB level; B3 depth 1 knee 4 -33.1. "The window is narrow and differs per note: depth 1 on A#3 and E4, depth 1 with knee 4 on B3, depth 1.5 on C4 and D4." "At depth 0.8 or less ... every low note breaks: double, squeak, warble." "The working states never let the air shut fully: its minimum is 0.08-0.16 S0." C5 at every depth brighter (-17 to -19) and less periodic. At ff nothing goes darker than the players' ff (E4 -18.2 -> -26.9 vs players -34.5 / -40.8); B3 C4 D4 lose their regime at depth <= 1.25 (shallow/README.md "Results at mf", "At ff").
- verdict: rejected by ear (O-104); its numbers became R2's target ("fall about 0.2-0.27 ms, steepest fall about 15-20, a minimum about 0.1 S0")
- why: the shape of the air's closing (soft to a small floor) matters, not the depth of motion; a physical source of the floor/knee unknown ("the blades' tip curling, the sides, and the lips"; the measured leak too small, 0.01-0.05 S0).
- retry only if: a physical mechanism produces a floor ~0.1 S0 and a soft knee (record: R2's "soft knee in the displacement-to-area map"). Note the later reinversion (O-136) put the real reed never shut, so "a floor" may be the viscous slit, not geometry.
- invalidated later?: the target's "players' closing edge" came from `oboe_emitter`'s inversion with DC set so the minimum flow is 0 ("the inversion can't say whether the real reed shuts fully", shallow/README.md "Open caveat").
- links: [reports/woodwind/oboe/shallow/README.md](../../../reports/woodwind/oboe/shallow/README.md); [reports/woodwind/oboe/shallow/screen.json](../../../reports/woodwind/oboe/shallow/screen.json); [scripts/woodwind/oboe_reed_edge.py](../../../scripts/woodwind/oboe_reed_edge.py)

### O-103 R1(c): the reed's motion scaled for the air (`xs:alpha`)
- date: 2026-12-05   instrument: oboe
- hypothesis: shrinking every swing the air sees (opening and closing alike) gives a shallower, darker reed.
- family: magic forces; breath (the `br:` revive)
- depth: magic
- method: as O-101; alpha 0.8 / 0.7 / 0.6 / 0.4 with `br:` x1.2 / 1.4 / 2 where the note stops.
- result: "At 0.8 it plays everywhere but B3. At 0.7 it is silent on six of eight notes"; breath x1.2 revives 0.7 everywhere but B3; at 0.6 needs x1.4 and C4 / D4 go unstable (coherence 0.02); 0.4 needs x2 and breaks. "Where it plays it darkens 2-10 dB, and the extra breath gives some of that back." (shallow/README.md "Results at mf")
- verdict: falsified
- why: it lowers the loop gain; the note stops before it darkens.
- retry only if: record gives none (proposed: never; it is a gain cut).
- invalidated later?: no
- links: [reports/woodwind/oboe/shallow/README.md](../../../reports/woodwind/oboe/shallow/README.md)

### O-104 R1 heard: the shallow-reed listening set
- date: 2026-12-05   instrument: oboe
- hypothesis: one of R1's shallow variants sounds like the players; its numbers become R2/R3's target.
- family: players and searches (listening test)
- depth: magic
- method: `listen/` (gitignored), -20 LUFS dry, per note `a_today`, `b/c_damp`, `d_limit1.5`, `e_limit1_knee4`, `f_limit1`, `g_scale0.8`, `h_scale0.7_breath1.2`, `z_iowa`, `z_philharmonia`; phrases `scale_tongued_mf_*`, `phrase_slurred_mf_*`; describer words in phrases.json (depth 1: D4 squeaks; damping x4: squeak, in-between, unpitched; scale: squeaks, unpitched F4/G4).
- result: the user: "it sounds a little darker with the f limit, but most of the notes squeaked and warbled" (docs/woodwind/OBOE_REED_HANDOFF.md, R1 "Status").
- verdict: rejected by ear ("heard and not usable" is the handoff's paraphrase)
- why: the windows that darken are at the edge of breaking.
- retry only if: record gives none.
- invalidated later?: no. Note: reports/woodwind/oboe/shallow/README.md still says "Status: waiting for the user's ear" (never updated).
- links: [docs/woodwind/OBOE_REED_HANDOFF.md](../../../docs/woodwind/OBOE_REED_HANDOFF.md); [reports/woodwind/oboe/shallow/phrases.json](../../../reports/woodwind/oboe/shallow/phrases.json)

### O-105 Hand of God L1: Iowa's flow forced into our oboe (no reed, no flow law)
- date: 2026-12-05   instrument: oboe
- hypothesis: if the players' flow, played into our time-domain tube, gives the players' tone, the tube and radiation are not the fault.
- family: magic forces (the hand of God); the passive path
- depth: magic
- method: `scripts/woodwind/oboe_god.py`, hook `GOD_Q` in oboe_reed_edge.py; Iowa's (and Philharmonia's) radiated note inverted through **our** body frame by frame to a flow, played back into our time-domain oboe; held notes at mf 2.1 s, A#3 B3 C4 D4 E4 F4; scored on the 4-16 kHz top; the flow's DC set so its minimum touches 0; amplitude swept x1 / 0.7 / 0.5.
- result: L1 top A#3 **-46.4** (Iowa -45.8), B3 -42.1 (-42.5), C4 -38.1 (-37.7), D4 -33.5 (-32.7), E4 -39.0 (-39.3), F4 -40.7 (-41.3): "Iowa's top within 1 dB on every note. Philharmonia's does the same within 1-3 dB." (reports/woodwind/oboe/god/README.md, table and "The tube, the radiation and the Bernoulli flow law are not the problem")
- verdict: verified as a consistency check only (see section 6: inverting through our body and replaying through our body is close to an identity; it checks the time-domain engine against its own inversion, not the tube against a real oboe)
- why: -
- retry only if: (proposed) invert through a measured oboe impedance/transfer (not ours) to make it an independent check.
- invalidated later?: not invalidated, but its interpretation "the tube and the radiation are right" is carried by low_body (Bb3 vs five Howarths), not by L1. The overnight `imp` (O-133) found our open-hole fingerings +7.0 / +7.3 dB high at 2-3 kHz vs the Strasser / YOB-441.
- links: [reports/woodwind/oboe/god/README.md](../../../reports/woodwind/oboe/god/README.md); [reports/woodwind/oboe/god/god.json](../../../reports/woodwind/oboe/god/god.json); [scripts/woodwind/oboe_god.py](../../../scripts/woodwind/oboe_god.py); commit 51d658d

### O-106 Hand of God L2: the opening our flow law needs to pass Iowa's flow
- date: 2026-12-05   instrument: oboe
- hypothesis: (measurement) what does the real reed's opening look like, read through our flow law?
- family: the flow law, film, leak, Bernoulli; reed closing
- depth: measure/tool
- method: `oboe_god.py`; invert L1's flow through the engine's Bernoulli law to an opening S(t); plots `periods_*.png`.
- result: "Iowa's reed lives nearly closed. Its opening averages 0.1-0.25 of our rest opening S0 (B3 0.45), and is shut 3-11 % of the cycle. It closes and reopens gently, with brief peaks (0.3-2 S0, the 99th percentile)." "Today's averages 0.46-0.72 S0 and slams shut for 10-15 % of the cycle. The pressure across it spikes to 18-32 kPa where Iowa's swings 7-15 kPa." (god/README.md "What the real opening looks like")
- verdict: superseded (the "nearly closed" part)
- why: -
- retry only if: n/a - redone with a viscous slit in O-136.
- invalidated later?: **yes**: O-136 (reinvert, `e20a414`) shows "nearly shut" is the Bernoulli law's artifact; with a Poiseuille slit in series the real reed is "never shut (0.00-0.01), works at 0.16-0.46 S0" (docs/woodwind/OBOE_REED_RESPONSE_PLAN.md "R0's 'nearly shut' is the flow law's").
- links: [reports/woodwind/oboe/god/README.md](../../../reports/woodwind/oboe/god/README.md); [reports/woodwind/oboe/god/periods_E4.png](../../../reports/woodwind/oboe/god/periods_E4.png)

### O-107 Hand of God L3: Iowa's opening, closed loop (the puppet); the size vs shape split
- date: 2026-12-05   instrument: oboe
- hypothesis: if our loop with the real opening (clocked by our own bore, flow law live) sounds like Iowa, the reed's motion is the whole fault.
- family: magic forces (the hand of God)
- depth: magic
- method: hooks `GOD_S` / `GOD_PUPPET` + a player pass-through; the opening's period played each cycle, clocked by `Clock`, "a causal band-pass at the note's fundamental on the staple's pressure" (Q 2, period clamped 0.8-1.25 of nominal; "God knows the note"); puppet ramped in 0.2-0.45 s; flow gains x0.7 (A#3), x1 (B3, E4), x0.5 (C4, D4, F4). Controls: today's opening through the same machinery; today's shape shrunk to Iowa's mean (size only); Iowa's shape at today's mean (shape only). Heard by the user (the listening set `listen/`).
- result: L3 top A#3 **-49.1** (Iowa -45.8), B3 **-32.5** (-42.5), C4 -37.9 (-37.7), D4 -34.0 (-32.7), E4 -37.8 (-39.3), F4 **-34.4** (-41.3); "in tune (-10 to +12 c) and steady". Control within 0.5 dB of today. Size only -21.4 / -26.4 / -23.5 / -32.9 / -22.6 / -21.9; shape only -32.4 / -36.3 / -31.3 (-51 c) / -23.4 squeak / -27.9 / -30.3 warble. "Shape matters more than size. Today's shape shrunk to Iowa's size gains only 0-9 dB. Iowa's shape at today's size gains 9-16 dB" (god/README.md table and bullets). Residue on the 4-16 kHz top: B3 +10.0 dB, F4 +6.9 dB brighter than Iowa; A#3 3.3 dB darker. Later (closing README "The user's ear", profile table) the god reference matches Iowa's 1-2 kHz share and centroid "within ~1 dB" on A#3-E4 (A#3 1-2 kHz -3.4 vs Iowa -3.3; centroid 992 vs 1004 Hz).
- verdict: verified (within the model, and heard as sounding like Iowa) - with the caveat that the clock chose the register and L2's opening came from the same flow law (section 6)
- why: "the missing physics is in the closing itself ... Ours is pulled shut: the flow law's fold near closure, with nothing in the reed that resists more as the slit narrows."
- retry only if: n/a (it is the reference). (proposed) re-run with the viscous-slit opening (O-136) to see whether that opening also sounds like Iowa in the loop.
- invalidated later?: partly: "This is what the hand of God hid. Its clock is a band-pass at the note's fundamental: the puppet hears only the pressure's fundamental, so it also picks the register" (closing/README.md C3 screen 1). The bright first half-second was the puppet's ramp (OBOE_CLOSING_HANDOFF.md question 4) - fixed in C0 (O-111).
- links: [reports/woodwind/oboe/god/README.md](../../../reports/woodwind/oboe/god/README.md); [scripts/woodwind/oboe_god.py](../../../scripts/woodwind/oboe_god.py); [scripts/woodwind/oboe_reed_edge.py](../../../scripts/woodwind/oboe_reed_edge.py)

### O-108 Working backwards 1: a linear reed fitted to Iowa's opening (`oboe_god.py fit`)
- date: 2026-12-05   instrument: oboe
- hypothesis: a lumped linear reed fitted to the real opening tells us the played reed's parameters.
- family: embouchure (operating point); stiffness
- depth: lumped reed
- method: `oboe_god.py fit` (30 s); self-check on today's reed.
- result: "it recovers stiffness, rest opening and closing pressure within ~20 %, and resonance within 10 % (misfit 1-5 %)". Fitted to Iowa (misfit 7-15 %): "closing pressure p_M at 4-7 kPa instead of 13 (F4: 11 instead of 16). So the mouth pressure is 60-95 % of p_M, against ~30 % today." "It is mostly quasi-static: overdamped, or with its resonance at 4-10 kHz." (god/README.md "Working backwards (first pass)"; reed_fit.json)
- verdict: inconclusive (a fit, used as the target for O-109 / the closing's lips)
- why: -
- retry only if: (proposed) refit on the viscous-slit reinversion (O-136), whose operating point is far more open.
- invalidated later?: its input (the Bernoulli L2 opening) is the artifact of O-136; the p_M 4-7 kPa "nearly shut" operating point fed C1, C4, R0 point 3, R1, R2.
- links: [reports/woodwind/oboe/god/reed_fit.json](../../../reports/woodwind/oboe/god/reed_fit.json)

### O-109 Working backwards 2: the fitted reed in the real engine (`physical`)
- date: 2026-12-05   instrument: oboe
- hypothesis: the fitted reed, self-oscillating, reproduces the gentle opening.
- family: embouchure; reed closing
- depth: lumped reed
- method: `oboe_god.py physical` (24 runs).
- result: top A#3 -23.9, B3 -23.1, C4 -15.0, D4 octave, E4 -16.6 warble, F4 -26.2. "It still slams, now for 18-38 % of the cycle, and the top stays where today's is. A self-oscillating reed blown near its closing pressure keeps growing until it hits the stop." (god/README.md table and "Put back into the real engine")
- verdict: falsified
- why: a reed near its closing pressure grows to the stop.
- retry only if: record gives none.
- invalidated later?: target operating point invalid per O-136.
- links: [reports/woodwind/oboe/god/physical.json](../../../reports/woodwind/oboe/god/physical.json)

### O-110 Working backwards 3: a breath governor holding Iowa's swing (`governed`)
- date: 2026-12-05   instrument: oboe
- hypothesis: a player steering the breath every 5 ms to hold Iowa's pressure swing keeps the reed from slamming.
- family: breath, vocal tract, player loops
- depth: lumped reed + player loop
- method: `oboe_god.py governed` (18 runs), today's reed and the fitted reed.
- result: physics + player top A#3 -25.1, B3 -21.8, C4 -15.3, D4 -28.1 warble, E4 -13.8, F4 -27.4 squeak. "Today's reed has no stable small-swing state: it warbles and breaks first. The fitted reed holds Iowa's swing but still slams, and the top doesn't move." (god/README.md)
- verdict: falsified
- why: the slam is in the closing, not the amplitude.
- retry only if: record gives none.
- invalidated later?: no
- links: [reports/woodwind/oboe/god/governed.json](../../../reports/woodwind/oboe/god/governed.json)

### O-111 C0: the god reference ramped in over 0-50 ms (+ tongue)
- date: 2026-12-05   instrument: oboe
- hypothesis: real players are bright only ~50 ms; the reference must be dark from the attack.
- family: magic forces (tool fix)
- depth: magic
- method: `oboe_god.py run --ramp 0 0.05`; `oboe_closing.py target / refs`.
- result: god ref held A#3 -49.2, B3 -37.5, C4 -37.9, D4 -34.0, E4 -39.4, F4 -34.4; 30-130 ms -48.8 / -37.9 / -36.9 / -32.5 / -39.8 / -40.2; gains 0.7 / 0.7 / 0.5 / 0.5 / 0.5 / 0.5. "B3 and E4 changed gain. At the old gains (1.0) the early ramp squeaked on B3 and jumped two octaves on E4 (refs: E4 at 1.0 plays +1450 c whatever the ramp)." "D4's reference carries the describer's 'squeak'". "G4 and C5 don't hold under the early puppet (G4 -180 c and bright, C5 +43 c)." Reference is 3-10 dB quieter than today (E4 -9.5 dB). (reports/woodwind/oboe/closing/README.md C0; target.json `god_ref`)
- verdict: verified (as a reference)
- why: the bright half second was the puppet's ramp.
- retry only if: n/a
- invalidated later?: G4/C5 failures explained in B1 (O-123: G4 infeasible gain; C5 clock Q 2 passed the 2nd harmonic).
- links: [reports/woodwind/oboe/closing/README.md](../../../reports/woodwind/oboe/closing/README.md); [reports/woodwind/oboe/closing/target.json](../../../reports/woodwind/oboe/closing/target.json)

### O-112 C1: the target opening per note, and static laws fitted to its loop (`loopfit`)
- date: 2026-12-05   instrument: oboe
- hypothesis: the opening vs the drop across the reed (dpc) is the reed law a physical reed must produce.
- family: reed closing / contact; stiffness; lag
- depth: measure/tool
- method: `oboe_closing.py target`, `loopfit`; L2 at the reference's gain; S(t), dpc(t) = p_m - p_c, q(t); linear vs two-slit vs roll laws fitted in the flow's domain.
- result: opening mean target / today A#3 0.21 / 0.71 ... E4 0.08 / 0.45; shut 0.03-0.11 / 0.11-0.15; closing 80->10 % target 0.20-0.78 ms / today 2.0-3.5; reopening target 0.89-3.3 ms / today 0.09-0.21; dpc swing target 5.1-14.9 / today 17.8-31.6 kPa. "It is the reopening that differs most." "The loop ... is convex." Static laws "leave 27-78 % of the flow's variance"; hysteresis 0.06 (E4) to 0.39 (D4); two-slit fit: main slit closes at "2.0-3.1 kPa (E4 4.8)", stiff remainder "0.15-0.31 S0 (0.2-0.6 mm^2)" closing at "7.5-15 kPa" (closing/README.md C1; loopfit.json)
- verdict: superseded (as a target)
- why: -
- retry only if: n/a; redo on the viscous reinversion.
- invalidated later?: **yes**, by O-136 (the shut share / nearly-shut mean were the Bernoulli artifact). The "two-slit remainder" story is built on it.
- links: [reports/woodwind/oboe/closing/target.json](../../../reports/woodwind/oboe/closing/target.json); [reports/woodwind/oboe/closing/loopfit.json](../../../reports/woodwind/oboe/closing/loopfit.json); [reports/woodwind/oboe/closing/target.png](../../../reports/woodwind/oboe/closing/target.png)

### O-113 C2: our reed against a real carved reed (sourced inventory)
- date: 2026-12-05   instrument: oboe (bassoon sources)
- hypothesis: (literature) what in a real reed resists closure that ours lacks?
- family: reed closing / contact / seam / slit geometry; the flow law, film; stiffness, cane, scrape; lip damping
- depth: measure/tool (literature)
- method: read V03, A07, A02, G14, Gz07, K25, A16, PS79 (local cache) and digitized CSVs.
- result: Grothe's closing law S = S0 (1 - dp/p_M)^kappa, "kappa = 1.5 +- 0.05" across embouchures (G14 Eq. 4.20c, Fig. 4.20c); oboe kappa derived from A07 Fig. 13: "1.36 rising, 2.11 falling" (0.77 / 1.29 with recovery credited upstream) "so the oboe's kappa is 0.8-2.1 and not pinned"; slit closes from its corners (G14 Fig. 4.12, width flat to h ~0.4 mm); area linear in h (A02 Fig. 11: "the handoff's 'area ~ h^1.5-2' has no source"); below h ~0.3 mm the vena contracta vanishes, Poiseuille past 0.5 p_M (G14 p. 72-81); lipless artificial-mouth reeds slam too (A02 Fig. 10 mean 0.49-0.57, shut 15-20 %; V03 Fig. 12 mean 0.84 S0); staple recovery ~300 Pa vs 10-30 kPa drop, so `fa` can't matter. Not in any local source: the oboe's scrape, tip thickness, edge radius, an oboe reed measured with lips (reports/woodwind/oboe/closing/C2_inventory.md "The short of it", inventory; closing/README.md C2).
- verdict: verified (as a literature summary)
- why: -
- retry only if: the two missing papers arrive (Almeida et al. ISMA 2004 - later found in cache, see O-154; Acta Acustica 93 (2007) 645-658 image analysis - still missing).
- invalidated later?: no
- links: [reports/woodwind/oboe/closing/C2_inventory.md](../../../reports/woodwind/oboe/closing/C2_inventory.md)

### O-114 C3 screen 1 (a): where the closing force acts (`fa:share`)
- date: 2026-12-05   instrument: oboe
- hypothesis: if most of the blade sees the recovered channel pressure, the suction that snaps it shut weakens.
- family: the flow law, film, leak, Bernoulli
- depth: lumped reed
- method: `oboe_closing.py screen`, hook `fa:1`, in screen 1 (`s1.json`, 588 notes: 14 mechanisms x 7 operating points, A#3-F4 mf, seed 1, ramp 0.2-0.45 s).
- result: "(a) is dead, as C2 predicted: `fa:1` is within 1 dB of today on every note that plays." (closing/README.md C3 screen 1)
- verdict: falsified
- why: the recovery is ~300 Pa at our flows.
- retry only if: record gives none.
- invalidated later?: no
- links: [reports/woodwind/oboe/closing/s1.json](../../../reports/woodwind/oboe/closing/s1.json)

### O-115 C3 screen 1 (b, c, c', d, e): the lens, kappa, the roll, the sides, the viscous tip, the operating point - each alone at today's lips
- date: 2026-12-05   instrument: oboe
- hypothesis: one mechanism that resists closure (`an:1.5/2`, `kp:1.5/2.11`, `sc:1.46,0.415 / 5,0.4 / 15,0.4`, `sdr:0.078,2.31`, `sd:0.26,80 / 0.26,15`, `vs:4/8,0.5`), at operating points `pm` 0.6/0.4/0.25 (S0 shrinks) or the same with `ks` (S0 kept), darkens the playing oboe.
- family: reed closing / contact / slit geometry; the flow law (viscous tip); embouchure (operating point)
- depth: lumped reed
- method: `s1.json`, 588 notes, A#3-F4, mf, seed 1, describer + "dist" (opening's period vs target, today 2.2).
- result: "No mechanism darkens the playing oboe much. The variants that play all six notes are 1-2 dB darker than today: `sc:1.46,0.415` ... +17.9 dB over Iowa, `kp:1.5` +18.1, `an:1.5` +18.5, today +19.4." "Of the 267 runs whose opening came within distance 1.3 of the target, 162 jumped to the octave or the twelfth (or doubled), 35 warbled or sat in between, and 70 played cleanly." A few clean darker states: E4 `vs:4,0.5+pm:0.6+ks:0.6` -32.7, E4 `sd:0.26,80+pm:0.6` -30.7, C4 `sc:5,0.4` -29.4; "None of these holds on the other notes." (closing/README.md C3 screen 1)
- verdict: falsified (each alone)
- why: "The dark state exists in our oboe, but the upper registers own it."
- retry only if: record gives none; the register problem (162/267) is the recurring obstacle (later R1, R2, R3).
- invalidated later?: "distance to the target" is to the Bernoulli target (O-112), superseded by O-136.
- links: [reports/woodwind/oboe/closing/s1.json](../../../reports/woodwind/oboe/closing/s1.json); [scripts/woodwind/oboe_closing.py](../../../scripts/woodwind/oboe_closing.py)

### O-116 C3 screen 2: the lips' dynamics added (resonance down `fr`, damping up `dm`)
- date: 2026-12-05   instrument: oboe
- hypothesis: the register needs a reed that answers the fundamental more than its harmonics: lips add mass and damping (Gazengel 2007).
- family: lip damping / lip tissue; reed closing
- depth: lumped reed
- method: `s2.json`, 312 notes: `fr` 0.5 / 0.3, `dm` 3 on `kp:1.5`, `sc:5,0.4`, `sd:0.26,80`, `vs:4,0.5` at `pm` 0.6 / 0.4 / 0.6+`ks`.
- result: "With the damping up, clean, in-tune dark states appear on the physical reed": A#3 `sc:5,0.4+pm:0.6+fr:0.5+dm:3` -62.0 (Iowa -45.8), shut 0, -9.7 dB; C4 `vs:4,0.5+pm:0.6+dm:3` -43.1 (-37.7); E4 `vs:4,0.5+pm:0.6+ks:0.6+dm:3` -41.5 (-39.3); E4 `sd:0.26,80+pm:0.6+dm:3` -39.7. "No one variant holds across the notes (the best plays 4 of 6)." B3 / D4 "squeak" only in the attack and ramp -> the held note judged on `held_words` past 0.8 s from here on. (closing/README.md screen 2)
- verdict: inconclusive (led to the grids)
- why: -
- retry only if: n/a
- invalidated later?: superseded by O-117-O-121 and the profile (O-121): darkness by low-passing.
- links: [reports/woodwind/oboe/closing/s2.json](../../../reports/woodwind/oboe/closing/s2.json)

### O-117 C3 grids g1 / g2: the lips with the closing law, unramped
- date: 2026-12-05   instrument: oboe
- hypothesis: Grothe's kappa with the lips' operating point plays dark notes that speak by themselves from the attack.
- family: reed closing (kappa); lip damping; embouchure
- depth: lumped reed
- method: `g1.json` 870 notes (`kp:1.5`, `sc:5,0.4`, `vs:4,0.5` x p_M 0.5-0.8 x damping 2-4 x resonance 1/0.5 x S0 kept or shrunk); `g2.json` 432 (kappa 1.5 and 2.11 x p_M 0.5/0.6/0.7 x damping 3/4/5 x resonance 0.4/0.5/0.7/1); every hook on from the first sample.
- result: "`kp:1.5` (Grothe's kappa) with p_M x 0.5-0.7, damping x 4-5 and resonance x 0.4-0.7 gives, on A#3-E4, clean held notes in tune whose top is within a few dB of Iowa's, dark from the first window (30-130 ms: -48 to -63 dB)". "shut 13-23 % of the period (the target 3-11 %; today 10-15 % slammed), the drop's swing 6-11 kPa". "The landscape is patchy." "the S0-kept variants (ks) mostly jump: a smaller opening, not a softer reed, is what holds." "F4 has no dark state with kappa alone (the best clean one is +23 dB...)". kappa 2.11 reaches A#3 at -1.3 dB. Under the lips: resonance 640 / 980 / 750 / 1160 / 1610 Hz (A#3-E4), damping 12,000-24,000 1/s, Q ~0.3-0.5; p_M 6.5-9 kPa; "these notes are 10-16 dB quieter than today". (closing/README.md "The grids")
- verdict: inconclusive (fed C4)
- why: -
- retry only if: n/a
- invalidated later?: the shut-share target (3-11 %) is Bernoulli's (O-136).
- links: [reports/woodwind/oboe/closing/g1.json](../../../reports/woodwind/oboe/closing/g1.json); [reports/woodwind/oboe/closing/g2.json](../../../reports/woodwind/oboe/closing/g2.json)

### O-118 C3 robustness g3 / g3f
- date: 2026-12-05   instrument: oboe
- hypothesis: the per-note picks are robust (seeds) and carry across notes.
- family: reed closing; lip damping
- depth: lumped reed
- method: every pick on every note x 3 seeds (`g3.json`); F4 54 more tries (`g3f.json`).
- result: "The seeds agree: every per-note pick plays the same note, clean, on all three seeds (top within 0.1 dB)." "No single set carries across the notes: each pick plays only 1-3 of the six." With `vs:4,0.5` added "almost every note stops or jumps". "F4 has no clean state in 54 more tries ... twelfths, in-betweens or 40-100 c flat." (closing/README.md "Robustness")
- verdict: falsified (as one reed)
- why: -
- retry only if: record gives none.
- invalidated later?: no
- links: [reports/woodwind/oboe/closing/g3.json](../../../reports/woodwind/oboe/closing/g3.json); [reports/woodwind/oboe/closing/g3f.json](../../../reports/woodwind/oboe/closing/g3f.json)

### O-119 C4: replicate (kappa 1.5 + per-note lips) and relax
- date: 2026-12-05   instrument: oboe
- hypothesis: one reed law with per-note lips replicates the hand-of-God target; then relax to one smooth set.
- family: reed closing (kappa); lip damping / lip tissue; embouchure
- depth: lumped reed
- method: per-note variants A#3 `kp:1.5+pm:0.5+dm:4+fr:0.4`, B3 `+pm:0.5+dm:5+fr:0.7`, C4 `+pm:0.5+dm:4+fr:0.5`, D4 `+pm:0.7+dm:4+fr:0.7`, E4 `+pm:0.6+dm:4+fr:0.5`; F4 none; tagged `design: fitted to the hand-of-God target (oboe_god / oboe_closing)`.
- result: top A#3 **-37.8** (Iowa -45.8), B3 -42.1 (-42.5), C4 -35.6 (-37.7), D4 -33.8 (-32.7), E4 -39.3 (-39.3); pitch 0 / -2 / -1 / -4 / -12 c; first 30-130 ms -54.9 / -52.3 / -57.0 / -48.8 / -62.9; shut 0.15-0.23 (target 0.03-0.11); level vs today -10.0 to -15.6 dB; describer "note" x5. "Within 2 dB of Iowa on B3, C4, D4 and E4; A#3 8 dB brighter". Relax: "no single set"; common: damping x4-5 and p_M x0.5-0.7; a monotone resonance path costs C4 9-11 dB. (closing/README.md C4)
- verdict: not adopted (rejected by ear, O-121)
- why: see O-121 (low-passed near threshold).
- retry only if: record: "don't revive the kappa candidate" (memory oboe-closing.md). (proposed) only if a reed holds its register at a beating mf with the formant (kappa as a contact detail, not with heavy lips).
- invalidated later?: target invalid (O-136); the score (4-16 kHz top, words, period distance) shown blind to fundamental-heavy tone (O-121).
- links: [reports/woodwind/oboe/closing/README.md](../../../reports/woodwind/oboe/closing/README.md); [reports/woodwind/oboe/closing/g3.json](../../../reports/woodwind/oboe/closing/g3.json)

### O-120 C5: judged (control without the law, breath window, ff, phrases)
- date: 2026-12-05   instrument: oboe
- hypothesis: the candidate survives whole-note and phrase checks.
- family: reed closing; lip damping; breath
- depth: lumped reed
- method: `control.json` (same lips, kappa 1); `breath.json` (x0.88 / 0.95 / 1.05); `ff.json` (vel 1.0, mf lips); `phrases.json` (`oboe_shallow.low_phrases`, lips from key-down gliding 20 ms; F4/G4 kappa 1.5 on today's lips). Slur gate and bench "Not run".
- result: control "nearly as dark (A#3 -40.7, B3 -40.8, C4 -35.4, E4 -36.7) but flat (A#3 -34 c, C4 -18, E4 -15, B3 -10), and D4 never shuts (-61.5, too dark). So the lips make the darkness; kappa 1.5 puts it in tune and plays D4." Breath: B3, D4, E4 "1.05 octave"; lips alone silent at 0.88. ff: "B3, D4 and E4 jump to the octave. A#3 and C4 hold but barely brighten (A#3 -37.8 -> -36.9), where Iowa brightens 14 dB". Phrases: candidate notes 14-31 dB darker than today, F4 (-15) and G4 (-20) today's bright. (closing/README.md C5)
- verdict: falsified at ff and the louder breath; inconclusive elsewhere
- why: "The register is the hard part. The dark state's neighbour is the octave".
- retry only if: record gives none.
- invalidated later?: no
- links: [reports/woodwind/oboe/closing/control.json](../../../reports/woodwind/oboe/closing/control.json); [reports/woodwind/oboe/closing/breath.json](../../../reports/woodwind/oboe/closing/breath.json); [reports/woodwind/oboe/closing/ff.json](../../../reports/woodwind/oboe/closing/ff.json); [reports/woodwind/oboe/closing/phrases.json](../../../reports/woodwind/oboe/closing/phrases.json)

### O-121 The closing candidate heard; the profile (`oboe_profile.py`)
- date: 2026-12-05   instrument: oboe
- hypothesis: the C4 candidate sounds like the players.
- family: players and searches (listening); measure
- depth: lumped reed
- method: `listen/` per note `a_today`, `b_candidate`, `c_god_ref`, `mf_z_iowa`, `mf_z_philharmonia`; phrases; then `scripts/woodwind/oboe_profile.py` -> `profile.json` (harmonics, 1-2 kHz share, centroid, h1; phrase levels).
- result: heard: "single notes darker, but not Iowa's harmonic structure (Iowa has more upper mids); the phrases chaotic, quiet and very loud notes, 'on the brink of falling apart'". Profile: 1-2 kHz share cand / Iowa A#3 -8.5 / -3.3 ... E4 -11.7 / -0.5; centroid cand 570-805 Hz vs Iowa 1004-1303; h1 cand -2.7 to -5.6 vs Iowa -13.7 to -18.1. "Iowa's (and the god reference's: the same within ~1 dB) tone is a formant: the harmonic nearest 1.1-1.5 kHz the strongest (h4-h6 at -0.8 to -5.5 dB), the fundamental weak (-14 to -18), a cliff above ~1.6 kHz." "dark for the wrong reason". Phrases: F4 +13.2 / +13.6 dB, G4 +8.6 over neighbours. (closing/README.md "The user's ear (2026-12-05) and the profile")
- verdict: rejected by ear
- why: "a reed held just over its oscillation threshold (heavy, overdamped, nearly shut) is quiet and nearly sinusoidal ... A real oboe at mf beats ... far over its threshold". "C3-C4's score ... could not see it: one check where the rules ask for several."
- retry only if: record gives none.
- invalidated later?: no
- links: [reports/woodwind/oboe/closing/profile.json](../../../reports/woodwind/oboe/closing/profile.json); [scripts/woodwind/oboe_profile.py](../../../scripts/woodwind/oboe_profile.py)

### O-122 B0: the behaviour spec, also the score
- date: 2026-12-06   instrument: oboe
- hypothesis: (tool) a multi-measure score from Iowa / Philharmonia over Bb3-D6 x pp/mf/ff replaces the 4-16 kHz top.
- family: measure/tool
- depth: measure/tool
- method: `scripts/woodwind/oboe_behaviour.py spec`, `baseline`; band shares 0-1/1-2/2-4/4-8/8-16 kHz, centroid, formant, h1, top, pitch, attack windows, level steps, phrase evenness; floors (`FLOORS`: centroid 0.1 oct, formant 0.15 oct, h1 2 dB, bands 1.5-2 dB, top 2 dB) `design: chosen`; Iowa cut by pitch ("an order-based cut misassigned pp C4-B4").
- result: "Today's oboe passes 421 of 767 checks." (reports/woodwind/oboe/behaviour/README.md B0)
- verdict: verified (as a tool) - but see O-127: it favoured the behavioural reed against the ear
- why: -
- retry only if: n/a
- invalidated later?: its verdict on realism overruled by ear (O-127).
- links: [reports/woodwind/oboe/behaviour/spec.json](../../../reports/woodwind/oboe/behaviour/spec.json); [reports/woodwind/oboe/behaviour/baseline_today.json](../../../reports/woodwind/oboe/behaviour/baseline_today.json)

### O-123 B1: why G4 and C5 failed under the puppet
- date: 2026-12-06   instrument: oboe
- hypothesis: the clock or the inversion, not the register, failed G4 / C5.
- family: magic forces (tool fix)
- depth: magic
- method: `oboe_behaviour.py why` -> `why.json`.
- result: "G4's gain was infeasible (the opening needed flow against the pressure); C5's clock (a band-pass at Q 2) passed the staple's second harmonic, so it went unpitched. Q 4 holds the range (`CLOCK_Q`)." (behaviour/README.md B1)
- verdict: verified
- why: tool bug (clock Q).
- retry only if: n/a
- invalidated later?: no
- links: [reports/woodwind/oboe/behaviour/why.json](../../../reports/woodwind/oboe/behaviour/why.json)

### O-124 B1: the inversion over the range; each note on its own opening ("own")
- date: 2026-12-06   instrument: oboe
- hypothesis: the hand of God generalizes to every note and dynamic K. 314 needs.
- family: magic forces (the hand of God)
- depth: magic
- method: `oboe_behaviour.py invert` -> `inversion.json`; 86 cells (C#4 pp missing), L1 -> L2 at 0.7 of the largest feasible gain -> L3 closed loop; scored on B0.
- result: "Each note on its own opening ('own') passes 708 of 774 checks, Iowa's top within ~1 dB, in tune. Failures that remain: G5 mf (the twelfth), F#5 mf/ff (unpitched), F5 mf (-26 c), D4 mf (squeak), G#4 mf (in between); warbles on C#4 mf, G#4 ff, A4 mf/ff, B4 ff, B5 mf/ff, C#6 ff." By register (op gain): mf Bb3-E4 mean / peak 0.13 / 0.30 S0, shut 0.06, closing 0.69 ms, reopening 1.80 ms, mean drop 3.9 kPa; pp 0.06-0.14 / 0.15-0.33, shut 0.09-0.20; ff 0.11-0.22 / 0.26-0.46, shut 0.06-0.10 (behaviour/README.md B1, B4 "The inverted openings by register")
- verdict: verified (as a within-model reference over the range; "own" usable by ear for held notes per memory oboe-behaviour.md)
- why: -
- retry only if: n/a
- invalidated later?: the operating-point numbers (mean, shut) are Bernoulli's (O-136).
- links: [reports/woodwind/oboe/behaviour/inversion.json](../../../reports/woodwind/oboe/behaviour/inversion.json)

### O-125 B1: smooth rules over notes (rule / hybrid / pulse-and-ring)
- date: 2026-12-06   instrument: oboe
- hypothesis: the openings reduce to smooth params(f0, dynamic), with times constant in ms.
- family: players and searches (behavioural fit)
- depth: behavioural
- method: `oboe_behaviour.py rules`, `pfit`, `decide`, `listen_b1` -> `rules_op.json`, `rules_spectral.json`, `decide_envelope.json`, `decide_pulse.json`; heard (`listen/B1`).
- result: "Smooth rules over notes don't hold. The opening carries the formant itself (1.2-1.6 kHz at mf / ff), but a spectral envelope fitted across notes ('rule') passes 501, the rule with each note's own phase ('hybrid') 537, a pulse-and-ring basis 473 / 518: bright low notes and pitch off by 10-30 c. By ear (the user): only 'own' was usable; the others had 'weird frequency issues'." (behaviour/README.md B1)
- verdict: rejected by ear
- why: -
- retry only if: record gives none.
- invalidated later?: no
- links: [reports/woodwind/oboe/behaviour/rules_op.json](../../../reports/woodwind/oboe/behaviour/rules_op.json); [reports/woodwind/oboe/behaviour/decide_pulse.json](../../../reports/woodwind/oboe/behaviour/decide_pulse.json)

### O-126 B2: the PLL behavioural reed; the lock strength
- date: 2026-12-06   instrument: oboe
- hypothesis: a phase oscillator softly locked to the staple pressure keeps the register while the tube sets the pitch.
- family: players and searches (behavioural)
- depth: behavioural
- method: `BehaviouralReed` (`oboe_behaviour.py lock` -> `lock.json`, 27 rows): first-order PLL `K_LOCK` x free frequency, own openings interpolated over pp/mf/ff (failed cells `OWN_DROP` filled from neighbours, provisional), tongue, `ONSET_S` 30 ms, slur glide 20 ms; detune test.
- result: "The pitch is mostly the oscillator's. Detuning the free frequency 25 c moves the played pitch 14-25 c at K 0.04-0.08; at K 0.16 the tube pulls harder (E4 -25 -> -8 c) but drags A5 26 c sharp. K 0.08 kept: E4 +6, C5 +4, A5 +16 c, 9 / 9 checks each." (behaviour/README.md B2)
- verdict: inconclusive (the handoff's check "the pitch is the tube's" failed; went ahead)
- why: -
- retry only if: never as an instrument (memory: "never retry a prescribed-opening instrument").
- invalidated later?: superseded by O-127.
- links: [reports/woodwind/oboe/behaviour/lock.json](../../../reports/woodwind/oboe/behaviour/lock.json)

### O-127 B3: K. 314 on the behavioural reed vs today - heard
- date: 2026-12-06   instrument: oboe
- hypothesis: the behavioural reed renders K. 314 realistically.
- family: players and searches; magic / behavioural
- depth: behavioural
- method: `oboe_behaviour.py k314` -> `k314.json`, `listen/B3/`; same player, seed 1; in tune = within 20 c, every note over 80 ms (harmonic-sum pitch).
- result: in tune today / behavioural: bars 39-47 55 / 63 vs 56 / 63; 32-47 67 / 78 vs 68 / 78; 82-90 41 / 52 vs 46 / 52. "The behavioural reed never cracks". Heard: the behavioural reed playing K. 314 sounds "incredibly fake and synthesized"; today's physical oboe, though too bright, with broken notes and closer to an English horn, "sounds like a much more realistic instrument". "The screen's numbers favoured the behavioural reed; the ear overruled them." (behaviour/README.md verdict, B3)
- verdict: rejected by ear (approach falsified)
- why: "the behavioural reed repeats one opening shape every cycle, its pitch comes from an oscillator, and it doesn't answer the pressure within the cycle ... That coupling is the realism".
- retry only if: never as an instrument (memory oboe-behaviour.md: "never retry a prescribed-opening instrument").
- invalidated later?: no
- links: [reports/woodwind/oboe/behaviour/README.md](../../../reports/woodwind/oboe/behaviour/README.md); [reports/woodwind/oboe/behaviour/k314.json](../../../reports/woodwind/oboe/behaviour/k314.json); commit c2ae8d9

### O-128 B4 = R0: the real reed's apparent response (opening per unit drop)
- date: 2026-12-06   instrument: oboe
- hypothesis: (measurement) the real reed's linear response, from the inversion, is the physical reed's target.
- family: lag, two-rate, viscoelastic response; stiffness; embouchure (operating point)
- depth: measure/tool
- method: `oboe_behaviour.py response` -> `response.json`, `reed_response.png`; per inverted cell, S and dp = mouth - staple folded on the clock; H = S_k / dp_k per harmonic, pooled in absolute-frequency bands (median, dB re 1 mm^2/kPa; 180 deg = shuts as the drop rises); today folded the same way (14 notes A#3-D6, mf).
- result: real all cells |H| 200-400 Hz -24.9 (IQR 3.1) / 146 deg; 400-700 -28.3 / 153; 700-1000 -27.7 / 146; 1000-1300 -26.0 / 166; 1300-1700 -23.6 / 163, S_k re S_1 **+5.8**; above 1.7 kHz phase incoherent. Today 1300-1700 -20.3 / **108**, S_k re S_1 **-6.2**. "Below ~1.7 kHz the real reed is one flat compliance, about -26 dB re 1 mm^2/kPa (0.05 mm^2/kPa), the same on every note and dynamic within 3-5 dB, lagging the drop by ~15-35 deg". "Today's reed has the same compliance within ~4 dB but no lag, and a resonance's phase turn at 1.3-2.2 kHz". "The formant is missing in today's opening, by 12 dB at mf". "Today's opening is weaker than the real one above 1.7 kHz, so today's 2-8 kHz excess in the sound (+8-15 dB over the players) isn't in the opening's harmonics; it comes with the larger drop swing and the slam". Operating point "mean opening 0.06-0.22 of today's S0 ... it would shut at ~7-8 kPa". (behaviour/README.md B4)
- verdict: verified in part (compliance and lag survive the viscous reinversion: "The compliance and the lag (24-31 deg) survive"); the operating point invalidated
- why: lag read as viscoelastic (lips, wet cane), not viscous.
- retry only if: n/a
- invalidated later?: **point 3 (nearly shut, ~7-8 kPa) invalidated by O-136**. Also "inherits any error" in our body (behaviour/README.md Caveats; OBOE_REED_RESPONSE_PLAN.md option 1).
- links: [reports/woodwind/oboe/behaviour/response.json](../../../reports/woodwind/oboe/behaviour/response.json); [reports/woodwind/oboe/behaviour/reed_response.png](../../../reports/woodwind/oboe/behaviour/reed_response.png); [docs/woodwind/OBOE_REED_RESPONSE_PLAN.md](../../../docs/woodwind/OBOE_REED_RESPONSE_PLAN.md) R0

### O-129 R1 (reed-response plan): today's knobs - resonance out of band, damping, nearly-shut p_M
- date: 2026-12-06   instrument: oboe
- hypothesis: moving the resonance out of the band and damping it lets the nearly-shut operating point hold its register.
- family: stiffness; lip damping; embouchure (operating point)
- depth: lumped reed
- method: `scripts/woodwind/oboe_reed_response.py r1` -> `r1.json` (162 held notes): per note from the first sample, p_M x 1 / 0.6, resonance x 1 / 1.5 / 2, damping today's or Q 1 / 0.5; 9 notes A#3-C6 mf; B0 + register + opening formant + response. ~5 min on 14 workers.
- result: today 8/9 clean, 39/81 B0, top - Iowa +13.0, h1 - Iowa +8.8, opening 1.3-1.7 kHz re h1 -5.6; resonance x1.5 Q1 8/9, +12.3, +9.2, -11.4; x2 Q1 5/9; p_M x0.6 Q0.5 4/9, top +4.5, h1 +14.5, -17.0; p_M x0.6 any resonance x1.5-2 0-1/9. "Every variant is fundamental-heavy: h1 9-15 dB over Iowa. That is the English horn the user hears." "the real reed sits nearly shut and pulses, and keeps its fundamental there; ours, put there, leaves the register." (docs/woodwind/OBOE_REED_RESPONSE_PLAN.md R1)
- verdict: falsified
- why: more damping low-passes the opening's formant; the nearly-shut point loses the register.
- retry only if: record gives none.
- invalidated later?: the nearly-shut target is O-136's artifact; the h1 excess finding stands.
- links: [reports/woodwind/oboe/reed_response/r1.json](../../../reports/woodwind/oboe/reed_response/r1.json); [scripts/woodwind/oboe_reed_response.py](../../../scripts/woodwind/oboe_reed_response.py); commit c2ae8d9

### O-130 R2 design: sizing the viscoelastic (Zener) reed to R0's lag
- date: 2026-12-06   instrument: oboe
- hypothesis: relaxation branches (tau 0.1-1 ms) give a lag nearly flat over 200-1700 Hz at R0's 15-35 deg.
- family: lag, two-rate, viscoelastic response
- depth: lumped reed
- method: hook `ve:k0[,a1,tau1_ms,...]` in oboe_reed_edge.py (off: max |diff| 0 on A#3, E4); `oboe_reed_response.py design` -> `r2_design.json`. Loss source: wet cane small (Obataya & Norimoto 1999, web: https://link.springer.com/doi/10.1007/BF01177909), vocal-fold tan delta ~0.38 (~21 deg) at 36-200 Hz (web: https://pmc.ncbi.nlm.nih.gov/articles/PMC3463281), `provisional: soft-tissue proxy`; sizes `design: fitted to R0`.
- result: "Left free, k0 goes to its floor (0.05)". "In a relaxing solid the lag and the DC's softness are one quantity: at today's DC (k0 1) the fit reaches only 11-15 deg; the full 25-30 deg needs k0 0.33-0.45 (the DC 2-3x softer than the band)." Ladder: `ve:1,0.424,0.4`, `ve:0.8,0.406,0.4,0.21,0.8`, `ve:0.6,0.186,0.4,0.611,0.8`, `ve:0.45,0.916,0.8`, `ve:0.33,1.05,0.8`. (OBOE_REED_RESPONSE_PLAN.md R2 "Sizing")
- verdict: verified (as a fit)
- why: -
- retry only if: n/a
- invalidated later?: no
- links: [reports/woodwind/oboe/reed_response/r2_design.json](../../../reports/woodwind/oboe/reed_response/r2_design.json)

### O-131 R2 closed loop, first grid
- date: 2026-12-06   instrument: oboe
- hypothesis: the lag lets the reed hold its register with the real reed's h1.
- family: lag, viscoelastic response
- depth: lumped reed
- method: `oboe_reed_response.py r2` -> `r2.json`, 126 held notes, mf, seed 1: the ladder + over-lagged control `ve:1,2,0.8` x p_M x1 / 0.6.
- result: "The measured lags land on target (19-30 deg below 1 kHz)." "The medians looked good (k0 0.45: h1 +1.1 over Iowa, today +8.8), but note by note that is a selection effect ... on every note that holds its register h1 is today's (E4 +9 / +9, A4 +12 / +12, E5 +14 / +14-16)." Two silences: DC creep shut, band stiffened ~1.4x puts A#3-G4 under threshold (-57 to -65 dB). (OBOE_REED_RESPONSE_PLAN.md R2 "first grid")
- verdict: falsified
- why: -
- retry only if: record gives none.
- invalidated later?: no
- links: [reports/woodwind/oboe/reed_response/r2.json](../../../reports/woodwind/oboe/reed_response/r2.json)

### O-132 R2b: the clean test (band kept, lag via k0, nearly-shut opening per note)
- date: 2026-12-06   instrument: oboe
- hypothesis: with R0's three features met at once, the register holds.
- family: lag, viscoelastic response; embouchure (operating point)
- depth: lumped reed
- method: `r2b.json`, 72 held notes: k0 + a = 1, k0 0.65 / 0.5 / 0.4, p_M per note for a static opening 0.15 or 0.3 S0 (`--mean`); control without lag.
- result: today 8/9, lag <1 kHz / 1-1.7 kHz 9 / 29 deg, mean 0.34; today at static opening 0.15 / 0.3: 1/9, 3/9, E4 G4 A4 C5 E5 twelfth / octave; ve k0 0.65-0.4: 2/9 each, lag 28-33 deg, mean 0.11-0.18, "the same, note for note". "R0's three features met at once ... E4-E5 leave the register on every variant, exactly as the control without the lag." "the register at the nearly-shut point is not decided by the reed's response." (OBOE_REED_RESPONSE_PLAN.md R2 "the clean test")
- verdict: falsified
- why: -
- retry only if: record gives none.
- invalidated later?: the nearly-shut target is O-136's artifact (so R2b tested an unreal operating point; the lag-at-today's-point test is O-138).
- links: [reports/woodwind/oboe/reed_response/r2b.json](../../../reports/woodwind/oboe/reed_response/r2b.json)

### O-133 Overnight option 1a: the impedance check against measured oboes (`imp`)
- date: 2026-12-06 (doc label "2026-12-06 to 07"; committed e20a414 2026-12-06 16:38)   instrument: oboe
- hypothesis: our bore's upper peaks stand too high, and that chooses the register at E4-E5.
- family: the passive path (bore, holes, radiation, wall loss)
- depth: passive
- method: `scripts/woodwind/oboe_register.py imp` -> `imp.json`: the hooked engine's tube from a flow impulse at the staple's top; bands 150-1200 / 1200-2000 / 2000-3000 Hz; hooks `hr` (open holes' radiation x), `hf` (walls' loss per corner x).
- result: today, model - measured: "Bb3 vs five Howarths (absolute) +1.7 / -0.6 / -3.7 dB; E4 vs the Strasser (re the strongest peak) +2.1 / +2.0 / +7.0; every key open vs the YOB-441 (re Z_c) - / +2.9 / +7.3. The excess is in the open-hole fingerings, 2-3 kHz, and E4's third peak (the twelfth's) stands at -1.8 dB re the strongest against the measured -6.1." "The holes' radiation (hr down to 0.1) moves the upper peaks under 2 dB". "The walls' 3 kHz term x 8 (hf:8, a diagnostic: it takes Bb3 6 dB under its measurement) brings the open fingerings to the measured heights (E4 +0.8 / +0.3 / +1.1)". (OBOE_REED_RESPONSE_PLAN.md "Option 1")
- verdict: verified (a measured passive excess of ~7 dB at 2-3 kHz in open-hole fingerings, against two different oboes) - never fixed
- why: radiation doesn't set the upper peaks; the wall loss can, but not physically (hf:8 breaks Bb3).
- retry only if: (proposed) a physical source of open-hole-fingering loss at 2-3 kHz (TONE_HOLE_PLAN's hole physics / Lefebvre-Scavone-Kergomard external interaction) that leaves Bb3's closed fingering on the Howarths.
- invalidated later?: no
- links: [reports/woodwind/oboe/reed_response/imp.json](../../../reports/woodwind/oboe/reed_response/imp.json); [scripts/woodwind/oboe_register.py](../../../scripts/woodwind/oboe_register.py)

### O-134 Overnight option 1b: lowered upper peaks in the closed loop (`o1`)
- date: 2026-12-06   instrument: oboe
- hypothesis: with the upper peaks at the measured heights, the nearly-shut point keeps its register, or the English horn goes.
- family: the passive path
- depth: passive + lumped reed
- method: `oboe_reed_response.py r2` with `hf` / `hr` specs -> `o1.json`, 81 held notes (9 notes; `pm` 1.0 / `m0.15` ...).
- result: "at today's p_M every note holds its register (tuning not refitted: 25-60 c flat) but h1 stays +11 to +16 over Iowa on E4-E5 while the top falls 25-33 dB under it. At the nearly-shut points C4, E4, G4, A4 and C5 still jump, with and without the lag. The bore's upper peaks neither choose the register nor make the English horn." (OBOE_REED_RESPONSE_PLAN.md "Option 1")
- verdict: falsified
- why: -
- retry only if: record gives none for the register. Note the top fell 25-33 dB under Iowa: the passive path controls the top strongly.
- invalidated later?: no
- links: [reports/woodwind/oboe/reed_response/o1.json](../../../reports/woodwind/oboe/reed_response/o1.json)

### O-135 Overnight option 2: the player's airway (`tr`)
- date: 2026-12-06   instrument: oboe
- hypothesis: a tract resonance favours or suppresses a register.
- family: breath, vocal tract, player loops
- depth: lumped reed + airway
- method: `tr:1` (/ɔ/), `tr:1,i` (the clarinet's `tutti/woodwind/tract.py`: Fritz & Wolfe 2005, Story's adult male tract) in series -> `o2.json`, 81 held notes.
- result: "Its impedance peaks are 0.8-17 MOhm against the bore's 200-335 MOhm (Mamou-Mani 2012); the mouth ripples 57 Pa where the staple swings 5200 Pa. Every measure within 0.1-0.5 dB of no airway (o2.json), and the nearly-shut E4-E5 jump identically." (OBOE_REED_RESPONSE_PLAN.md "Option 2")
- verdict: falsified
- why: the tract is ~1 % of the bore's load (memory says "tract ~1% load").
- retry only if: record gives none (proposed: only with a measured oboist tract at the reed; the clarinet tract's magnitudes made it negligible). Later the bassoon's H3 tried Chen 2011's tract (out of slice).
- invalidated later?: no
- links: [reports/woodwind/oboe/reed_response/o2.json](../../../reports/woodwind/oboe/reed_response/o2.json); [tutti/woodwind/tract.py](../../../tutti/woodwind/tract.py)

### O-136 Overnight: R0's "nearly shut" re-inverted with a viscous slit (`reinvert`)
- date: 2026-12-06   instrument: oboe
- hypothesis: at R0's 25-35 um gaps the jet is viscous, so Bernoulli's inversion misreads the opening.
- family: the flow law, film, leak, Bernoulli
- depth: measure/tool
- method: `oboe_register.py reinvert` -> `reinvert.json`; all 86 cells re-solved with the slit's Poiseuille drop in series (the `vs` hook's law, 12 mu l w^2 q / S^3), l = 0 / 0.5 / 1 / 2 / 4 mm (`provisional: model knowledge`, the closing report's C2 range).
- result: E4 mf "0.16 mm^2 over 5.5 mm, 98 m/s, Re ~190"; "Poiseuille over 3 mm would cost ~75 kPa to pass that flow against a ~4 kPa drop". mf Bb3-E4 mean / peak, shut, gap, |H| 200-400 / 700-1000, phase: l 0: 0.13 / 0.29, 0.06, 29 um, -24.9 / -27.7, 146 / 146; l 0.5 mm: 0.19 / 0.32, 0.00, 47 um, -24.0 / -26.4, 150 / 149; l 1 mm: 0.22 / 0.38, 0.00, 56; l 2 mm: 0.24 / 0.45, 0.00, 68; l 4 mm: 0.30 / 0.55, 0.00, 83 um, -21.2 / -23.0, 154 / 149. "the real reed is never shut (0.00-0.01), works at 0.16-0.46 S0 with peak / mean ~1.7-2, and the viscous gap, not contact, shapes the flow's pulse. The compliance and the lag (24-31 deg) survive. So R0's point 3, which the closing report, R1 and R2 chased, is an artifact; today's reed already sits at a mean of 0.23-0.72 S0. Its difference from the real one is that it slams shut 10-15 % of the period with a wide swing." (OBOE_REED_RESPONSE_PLAN.md "R0's 'nearly shut' is the flow law's"; JSON `reinvert.json` `l=*mm.operating` per register/dynamic: [mean, peak, shut, gap_um], e.g. "mf Bb3-E4" l=0 [0.129, 0.294, 0.062, 29.234])
- verdict: verified (as a re-analysis; the slit length is provisional and the result is robust over 0.5-4 mm in "never shut")
- why: below ~0.3 mm the vena contracta vanishes (Grothe 2014 p. 72-81).
- retry only if: n/a. (proposed) pin the slit length l from a measured oboe-reed geometry; repeat the hand of God (L3) with this opening.
- invalidated later?: no; it invalidates O-106, O-108..O-110's target, O-112, O-117..O-120's shut target, O-128 point 3, O-129, O-132.
- links: [reports/woodwind/oboe/reed_response/reinvert.json](../../../reports/woodwind/oboe/reed_response/reinvert.json); [scripts/woodwind/oboe_register.py](../../../scripts/woodwind/oboe_register.py); commit e20a414

### O-137 Overnight: R3 on the corrected target (viscous slit in the engine, per-note search)
- date: 2026-12-06   instrument: oboe
- hypothesis: the engine with the same viscous slit, at the corrected operating point, holds the register with the real reed's tone.
- family: the flow law (viscous slit); stiffness; lip damping; lag; embouchure
- depth: lumped reed
- method: `o3.json` (108: `vs:1`, `vs:2` with lag variants at `m0.3`) and `r3v.json` (324: `vs:1` x resonance x0.5/0.7/1 x damping x1/2/4 x lag on/off x static opening 0.3 / 0.45 S0).
- result: "reaches the corrected operating point (shut 0.00, mean 0.2-0.4 S0) but E4, A4, C5 and E5 jump or fall silent." "E4 and A4 hold in 0 of 36; C5 and E5 hold only as a near-sine (h1 +17 to +19 over Iowa, the top 22-34 dB under); A#3, C4 and C6 are fine, as they are today. (The jumping notes are those whose embouchure cell has the high resonances, 2.3-3.2 kHz; lowering them per note didn't help.)" (OBOE_REED_RESPONSE_PLAN.md "R3 on the corrected target")
- verdict: falsified
- why: -
- retry only if: record gives none.
- invalidated later?: no
- links: [reports/woodwind/oboe/reed_response/o3.json](../../../reports/woodwind/oboe/reed_response/o3.json); [reports/woodwind/oboe/reed_response/r3v.json](../../../reports/woodwind/oboe/reed_response/r3v.json)

### O-138 Overnight option 3: the lag at today's operating point, held and in K. 314
- date: 2026-12-06   instrument: oboe
- hypothesis: the gentlest lag that keeps today's in-band compliance improves the tone without breaking phrases.
- family: lag, viscoelastic response
- depth: lumped reed
- method: `o4.json` (27: `ve:0.5,0.5,0.8`, `ve:0.65,0.35,0.8`, `ve:0.8,0.2,0.8` at today's p_M, 9 notes); `listen_k314.json` (K. 314 three passages; in tune within 20 c; harmonic-sum pitch). Files for the ear in `reed_response/listen/`. **Screened only; no ear verdict recorded.**
- result: `ve:0.65,0.35,0.8` (DC closing 8.4 kPa, lag 18-32 deg) "holds 8 of 9 held notes at today's p_M (o4.json; E5 jumps): h1 A4 +5 (today +12), C5 +9 (+12), the rest as today. In K. 314 it breaks": bars 39-47 32 / 63 (today 55), 32-47 37 / 78 (67), 82-90 22 / 52 (41); "E5 and F5 jump the octave nearly every time, G4 sits 25-35 c flat." (OBOE_REED_RESPONSE_PLAN.md "Option 3"; listen_k314.json keys `<bars> today|lag` -> in_tune, of, off, levels_db)
- verdict: falsified (by the screen; the plan says "the screen says it breaks phrases")
- why: -
- retry only if: (proposed) heard by the user on the held notes (A4, C5 h1 moved 3-7 dB) if the register can be secured another way.
- invalidated later?: no
- links: [reports/woodwind/oboe/reed_response/o4.json](../../../reports/woodwind/oboe/reed_response/o4.json); [reports/woodwind/oboe/reed_response/listen_k314.json](../../../reports/woodwind/oboe/reed_response/listen_k314.json)

### O-139 Overnight: the 981-run census (best h1 per note while holding the register)
- date: 2026-12-06   instrument: oboe
- hypothesis: (synthesis) does any reed-side change move E4-A5's h1 excess while the register holds?
- family: players and searches (census over the reed-side families)
- depth: lumped reed (aggregate)
- method: r1 + r2 + r2b + o1 + o2 + o3 + o4 + r3v = 981 held notes (9 notes x 109 variants), "the describer's 'note', within 35 c".
- result: best h1 vs Iowa mf per note: "A#3 -0.1, C4 +0.2, G4 +2.6, C6 +0.4 (each within 4 dB in many variants, today's included); E4 +4.5, A4 +5.1, A5 +4.8, C5 +8.9, E5 +13.1, and none of these five within 4 dB in any of the 109 variants." "The English horn is E4-A5, and no change to the reed (stiffness, resonance, damping, lag, operating point, closing), its flow law (Bernoulli or viscous), its loads (the airway) or the bore's upper peaks has moved it while the register held." (OBOE_REED_RESPONSE_PLAN.md "What the 981 runs say together")
- verdict: falsified (every reed-side lever for E4-A5 h1, at lumped depth)
- why: unknown; the radiation transfer is the open lead (O-140).
- retry only if: a new mechanism class (not lumped one-number), or the radiation transfer is checked.
- invalidated later?: no
- links: [docs/woodwind/OBOE_REED_RESPONSE_PLAN.md](../../../docs/woodwind/OBOE_REED_RESPONSE_PLAN.md)

### O-140 Overnight: the radiation transfer (radiated over staple pressure harmonics)
- date: 2026-12-06   instrument: oboe
- hypothesis: the radiation transfer above the cutoff keeps rising where a classical one flattens, explaining the bright top.
- family: the passive path (radiation)
- depth: passive / measure
- method: `oboe_register.py transfer` -> `transfer.json` (9 notes, today, mf: T_db per harmonic, slope_below, slope_above).
- result: "It rises 3.9-6.6 dB / octave below ~1.3 kHz (the classical monopole-lattice shape, Benade's spectrum transformation: provisional: model knowledge, ~6 dB / octave), E4 and G4 the shallowest (4.2-4.4); above the cutoff it keeps rising (E4 +7.4, C5 +12.6, E5 +11.2 dB / octave) where the classical transformation flattens". "Without a measured oboe transfer ... this can't be settled". JSON slopes below / above: A#3 6.6 / 6.5, C4 5.0 / 2.4, E4 4.4 / 7.4, G4 4.2 / 0.4, A4 3.9 / 3.8, C5 5.5 / 12.6, E5 nan / 11.2, A5 nan / -10.1, C6 nan / 20.0. (OBOE_REED_RESPONSE_PLAN.md "One link not yet checked against reality")
- verdict: inconclusive (no reference)
- why: -
- retry only if: a measured internal + external oboe spectrum is found (Almeida et al. ISMA 2004 was then found to have none: O-154 / OBOE_DYNAMICS_PLAN.md Sources).
- invalidated later?: no, but see section 6 (the quoted slopes are selective).
- links: [reports/woodwind/oboe/reed_response/transfer.json](../../../reports/woodwind/oboe/reed_response/transfer.json)

### O-141 D0: the player's swell measured (Rust)
- date: 2026-12-06   instrument: oboe
- hypothesis: (measure) how far today's swell moves level and top vs Iowa.
- family: players and searches; embouchure
- depth: lumped reed
- method: `scripts/woodwind/oboe_dynamics.py all` (~1 min, Rust); 9 notes A#3 C4 E4 G4 A4 C5 E5 A5 C6; pp -> ff -> pp over 4 s; per 0.1 s: speaks, level, top (power over 4 kHz re total), shut share; Iowa `oboe_dynamics.py iowa` -> `iowa.json`.
- result: level pp -> ff ours +0.3 / +0.2 / +5.7 / +6.4 / +6.9 / +7.7 / +7.2 / +10.9 / +9.8 vs Iowa +12.3 / +13.0 / +18.4 / +14.1 / +15.7 / +13.8 / +15.3 / +10.5 / -0.7; shut 0.09-0.44. "the level moves half as much as Iowa's (median 7 dB against 14), the low notes not at all, and the reed slams shut 9-25 % of every period at every dynamic." (docs/woodwind/OBOE_DYNAMICS_PLAN.md D0)
- verdict: verified (measured against Iowa)
- why: -
- retry only if: n/a
- invalidated later?: no
- links: [reports/woodwind/oboe/dynamics/iowa.json](../../../reports/woodwind/oboe/dynamics/iowa.json); [scripts/woodwind/oboe_dynamics.py](../../../scripts/woodwind/oboe_dynamics.py)

### O-142 D0: the breath alone (mf embouchure, 0 -> 1.6 x Ob1's mf -> 0)
- date: 2026-12-06   instrument: oboe
- hypothesis: the breath is a dynamic lever.
- family: breath, vocal tract, player loops
- depth: lumped reed
- method: `oboe_dynamics.py` breath ramp, untongued -> `breath.json`; Almeida 2016 Fig. 3 (YOB-441 machine-blown C#5: rms ~11 dB over the first 1.3 kPa, read by eye) as reference.
- result: start / stop Pa e.g. A#3 3901 / 3519, E4 4797 / 2564; level rise over first 1.3 kPa +1.5 / - / 0.0 / +1.1 / +1.9 / +2.0 / +1.8 / +5.0 / +5.9 (Almeida ~11); shut at start 0.10-0.18 (A5, C6 0.00); C4 never starts. "The breath is a dead lever below A5. Each note starts already slamming (a hard onset) ... It exists only in its loud state: the subcritical onset of a reed on a cone (Dalmont, Gilbert & Kergomard 2000)." (OBOE_DYNAMICS_PLAN.md D0)
- verdict: verified (the breath is not the lever, consistent with Fuks & Sundberg 1996's barely-moving mouth pressure)
- why: inverse (subcritical) onset.
- retry only if: n/a
- invalidated later?: no. (The bassoon's "inverse onset" finding repeats this on 2026-12-07/08.)
- links: [reports/woodwind/oboe/dynamics/breath.json](../../../reports/woodwind/oboe/dynamics/breath.json); [reports/woodwind/oboe/dynamics/breath.wav](../../../reports/woodwind/oboe/dynamics/breath.wav)

### O-143 D0: the lips - rest opening pinched at constant breath (`ks`, `pm`)
- date: 2026-12-06   instrument: oboe
- hypothesis: the dynamic is the reed's opening under the lips (Grothe 2014 Sec. 4.3; Broy's lesson).
- family: embouchure (opening)
- depth: lumped reed
- method: Ob1's mf breath; S0 x 1 -> 0.3 -> 1 -> 2 -> 1, 2 s per leg; `ks` (k_s / f, p_M held) or `pm` (p_M x f, k_s held, "Grothe's law") -> `lips.json`, `lips_ks.wav`, `lips_pm.wav`.
- result: along `ks`: A#3 18 dB level, 22 dB top, shut 0.09 -> 0.01, stops at 0.31, restarts 0.64; G4 11 / 17; E5 18 / 34, shut 0.24 -> 0.00; A4 4 / 9, "jumps register at 0.60". "pinching the reed gives a level range of Iowa's size on most notes (ks 10-24 dB over the range that speaks, pm 2-17 dB), darkens as it softens, and as it softens the reed stops slamming (shut -> 0, the regime the re-inversion finds the real reed in)". Faults: abrupt cut-out, late restart, A4 / C5 jump. "pm (Grothe's) holds fewer windows than ks on every note." (OBOE_DYNAMICS_PLAN.md D0 "The lips")
- verdict: verified (the lever); heard by the user: "super promising" (D1 opening line)
- why: Grothe 2014 Sec. 4.3; Fuks & Sundberg.
- retry only if: n/a
- invalidated later?: no
- links: [reports/woodwind/oboe/dynamics/lips.json](../../../reports/woodwind/oboe/dynamics/lips.json)

### O-144 D1.1: the pinch alone in the swell
- date: 2026-12-06   instrument: oboe
- hypothesis: S0 log-linear in velocity (f_pp at pp, 1 at mf, f_ff at ff) gives Iowa's steps.
- family: embouchure (opening)
- depth: lumped reed
- method: `oboe_dynamics.py pinch` -> `pinch.json`.
- result: "Pinching to 0.4 reaches Iowa's steps (G4 +12-15, E4 +18-21, E5 +21-22 dB), but most of it comes just before the note cuts out, the tongued pp attack there fails (the hysteresis ...), A4 / C5 jump the register, and the pitch moves (opening for ff -17 to -45 c, pinching +10 to +37 c)." (OBOE_DYNAMICS_PLAN.md D1.1)
- verdict: inconclusive (needed D1.2-D1.4)
- why: -
- retry only if: n/a
- invalidated later?: no
- links: [reports/woodwind/oboe/dynamics/pinch.json](../../../reports/woodwind/oboe/dynamics/pinch.json)

### O-145 D1.2: the soft edge - reed hooks (the user's cushion, kappa, the 2004 paper's stiffness and Psi, lag, viscous slit)
- date: 2026-12-06   instrument: oboe
- hypothesis: a reed mechanism widens the soft edge (gentle onset, no abrupt cut-out).
- family: magic forces (the user's cushion / outward force); reed closing (kappa); the flow law (Psi, viscous slit); lag
- depth: lumped reed
- method: `oboe_dynamics.py soft` (Python reference) -> `soft.json`; each variant on the pinch sweep 1 -> 0.3 -> 1, tongued attacks at 0.5 / 0.4, the breath ramp. New hooks `pw:beta` (Almeida et al. 2004's stiffness, dp = 2.85e5 |z - H|^0.4), `cp:x` (Psi); bit for bit off. Variants: `sc:5,0.4`, `sc:20,0.3`, `sc:60,0.2`; `kp:1.5`, `kp:2`; `pw:0.4`; the lag; `vs:2`; `cp:2`.
- result: "None widens the soft edge; today's reed already fades 11-22 dB before it stops on A#3, E4, G4, E5, C6". The cushion: "the reed no longer shuts at the onset (0.0 against 0.10-0.18), but the onset stays hard (+1-3 dB over 1.3 kPa), G4's cliff stays (9-12 dB), and C4, A4, C5, E5 stop speaking at mf on today's cells"; kp, pw, lag, vs: "more notes silent than helped"; cp:2 "changes nothing measurable". "the 2004 paper's Eq. 8 is the opposite shape to its authors' later measurement (Almeida 2007 Fig. 13 ...): it holds the reed open and then collapses it." (OBOE_DYNAMICS_PLAN.md D1.2)
- verdict: falsified
- why: -
- retry only if: record gives none. Note: the bassoon's "magic cushion / wall" (2026-12-07) is the same outward-force idea, re-tried without citing this row (section 6).
- invalidated later?: no
- links: [reports/woodwind/oboe/dynamics/soft.json](../../../reports/woodwind/oboe/dynamics/soft.json)

### O-146 D1.3: the lips' place and damping rising with the pinch
- date: 2026-12-06   instrument: oboe
- hypothesis: (the user's idea, lips anywhere along the blade pressing) lip loading rising with the pinch rescues the notes that jumped.
- family: lip damping / lip tissue; embouchure (place)
- depth: lumped reed
- method: `oboe_dynamics.py place` -> `place.json`; resonance x fr^u and damping x dm^u, u = log(S0 x) / log(0.3); grid fr 0.7-1.4 x dm 0.5-4; `design: swept`.
- result: "Damping that rises with the pinch rescues the notes that jumped: A4 fades 24.7 dB before it stops (fr 0.7, dm 4; today 1.5 dB then the jump), C5 19-21 (today 0.2), C4 12-20; E4 / E5 keep ~20 dB with half the pitch drift (E4 20 -> 8 c). A lower resonance (fr 0.7-0.85), not a higher one" (OBOE_DYNAMICS_PLAN.md D1.3)
- verdict: verified (as a playability fix; adopted inside the lip law)
- why: the lips' tissue loading the blade with mass and damping (2004 paper's footnote).
- retry only if: n/a
- invalidated later?: no; but see section 6 (Grothe 2012, bassoon, measured fr rising 1.4 -> 1.8 kHz as the lip tightens).
- links: [reports/woodwind/oboe/dynamics/place.json](../../../reports/woodwind/oboe/dynamics/place.json)

### O-147 D1.4: the lip law candidate in the player's swell - heard, adopted
- date: 2026-12-06   instrument: oboe
- hypothesis: one rule for every note (dynamic = opening; lip loading with the pinch; Ob1's breath; tongued on the mf opening then closing in) gives real swells.
- family: embouchure (opening); lip damping; breath
- depth: lumped reed (rule over the player)
- method: `oboe_dynamics.py law`, `candidate` -> `law.json`, `law_candidate.json` (candidate [0.85, 4.0, 1.1, 1.2, "settle1.0"]); S0 x1.2 at ff, x1 at mf, pp 1.1 x the note's stop at its pp breath; resonance x0.85, damping x4 at the deepest pinch; attack on the mf opening held 0.12 s, closed over 0.15 s (provisional). Files `swell9_today.wav`, `swell9_law.wav`.
- result: level pp -> ff lip law +7.2 / +8.3 / +9.0 / +7.6 / +13.5 / +9.9 / +15.2 / +10.3 / +11.5, median +9.9 (today +6.9, Iowa +13.8); top lip law +6.4 ... +29.9 (E4) vs Iowa +9.4 ... -1.2 (E4); pitch span 9-32 c (A#3 32). "At pp the reed stops slamming (E5: shut 0.00, -25 to -30 dB, a dark top)". "The pp is darker than Iowa's on most notes (the top moves 20-30 dB where Iowa's moves 4-16)." Heard: "I think we cracked it" (OBOE_DYNAMICS_PLAN.md D1.4, D2).
- verdict: adopted (heard)
- why: Fuks & Sundberg (breath barely moves); Grothe 2014 Sec. 4.3 (tight embouchures to play softly).
- retry only if: n/a (default)
- invalidated later?: amended in D2 (O-148).
- links: [reports/woodwind/oboe/dynamics/law_candidate.json](../../../reports/woodwind/oboe/dynamics/law_candidate.json); [reports/woodwind/oboe/dynamics/swell9_law.wav](../../../reports/woodwind/oboe/dynamics/swell9_law.wav); commit e20a414

### O-148 D2: the lip law as the default; the ff cell above mf
- date: 2026-12-06   instrument: oboe
- hypothesis: the law works as the instrument's default, including ff.
- family: embouchure; tuning / design (the ff cell)
- depth: lumped reed
- method: `Oboe.lip_law`, `lip_stop` (config/woodwind/oboe.json "lip_law": fr 0.85, dm 4.0, ff_open 1.0, margin 1.1, start_s 0.095, dur_s 0.15, per-note stops); `settle_embouchure`, `dynamics.oboe_embouchure`; tests `test_the_lip_law_makes_the_dynamic_the_reeds_opening` (tests/woodwind/test_oboe_design.py), `test_an_oboe_pp_sounds_several_db_under_its_mf` (tests/woodwind/test_woodwind_loudness.py); `swell.json`.
- result: "E5 tongued at ff ... overblew to its octave on the mf cell at any opening (x 1.0-1.2)"; ff cell blends above mf, ff_open 1.0; "At 1.2 on the ff cell A4 went 81 c flat and A#3 died at ff; at 1.1 A#3 still died." Level pp -> ff D2: +5.4 / +6.6 / +7.2 / +6.3 / +12.2 / +9.6 / +13.9 / +9.5 / +10.2. "All nine speak through (73-75 of 75 windows)." "Where the dB lie: most below vel 0.3 (A4 +8.4 of +12.2, E5 +10.3 of +13.9), ~1 dB from 0.6 to ff, as Iowa's oboe (A5: pp -37.8, mf -27.9, ff -27.4 dB). A5's pp plays 29 c flat (the lips' loading pulls the reed's resonance down; pitch span 41 c, the widest)". (OBOE_DYNAMICS_PLAN.md D2)
- verdict: adopted (heard)
- why: -
- retry only if: n/a
- invalidated later?: no
- links: [config/woodwind/oboe.json](../../../config/woodwind/oboe.json); [tutti/woodwind/oboe_design.py](../../../tutti/woodwind/oboe_design.py); [reports/woodwind/oboe/dynamics/swell.json](../../../reports/woodwind/oboe/dynamics/swell.json)

### O-149 D2: K. 314's dynamics moved onto the law's range
- date: 2026-12-06   instrument: oboe
- hypothesis: the old arcs (vel 0.25-0.80) sat where the law is flat; remapping them gives audible phrasing.
- family: players and searches (phrasing rules)
- depth: lumped reed + player
- method: `scripts/woodwind/oboe_mozart_k314.py`; arcs 0.25-0.80 -> 0.03-0.68; entrance C6 0.12 -> 0.80; sighs, messa di voce +0.15 from 0.20 under, phrase ends to 0.05, fp 0.88 (provisional: model knowledge of Classical phrasing); screened by `audit` per note, `describe` on faulted.
- result: first render with old arcs "measured the same (level 5-95 % 10-13 dB either way; the entrance C6's crescendo +4 against +3 dB)". After: held-note level span lip law / law off C6 b33 +5.3 / +3.0, G5 b37 3.8 / 1.3, C6 b42 1.9 / 0.4, C5 b82 3.8 / 0.7, D6 b83 1.7 / 1.3, E5 b88 3.3 / 0.9. "no breaks in any of the six takes; bar 83's F#5 ... now speaks". Tongued pp note "first ~0.4 s is a few dB over the dynamic" (entrance C6 ~3 dB). (OBOE_DYNAMICS_PLAN.md D2 "K. 314"; reports/woodwind/mozart_k314/README.md "Re-rendered 2026-12-06 with the lip law")
- verdict: adopted (heard, O-152)
- why: -
- retry only if: n/a
- invalidated later?: no
- links: [reports/woodwind/mozart_k314/README.md](../../../reports/woodwind/mozart_k314/README.md); [reports/woodwind/mozart_k314/performance.json](../../../reports/woodwind/mozart_k314/performance.json)

### O-150 D3: the half-hole's perforation back to Table IV's 0.5 mm
- date: 2026-12-06   instrument: oboe
- hypothesis: the design's 0.34 mm half-hole vent (fit at its bound) makes short tongued D5s start in the D4 regime.
- family: tuning / design (hole)
- depth: passive
- method: bar 32's pipeline: 0.5 / 0.7-0.9 mm / octave key; side effects over every note Bb3-F6 (held pp/p/mf/ff, short tongued p/mf, 55 slurs at p/mf); lip-law stops re-measured.
- result: "0.5 mm settles in 10 ms, held D5 -1 / -0 c (p / mf); 0.7-0.9 mm ... at once but +5 to +12 c; the octave key added at once but +70 to +83 c." Slurs "50 -> 36 of 220 read unpitched / squeak"; stops C#5 0.4103 -> 0.4203, D5 0.6179 -> 0.6032; K. 314 half-hole flags "25 -> 5 times over the six takes". (OBOE_DYNAMICS_PLAN.md D3)
- verdict: adopted (heard; "Adopted by the user: 0.5 mm")
- why: the measured plate (Table IV).
- retry only if: n/a
- invalidated later?: no
- links: [config/woodwind/oboe.json](../../../config/woodwind/oboe.json); [docs/woodwind/OBOE_DYNAMICS_PLAN.md](../../../docs/woodwind/OBOE_DYNAMICS_PLAN.md)

### O-151 D3 side finding: the lip law's pp dies on held, tongued vel-0 notes
- date: 2026-12-06   instrument: oboe
- hypothesis: (found on the way) the pp margin is enough everywhere.
- family: embouchure (opening)
- depth: lumped reed
- method: the D3 side-effect sweep.
- result: "the lip law's pp (1.1 x the stop) dies on a held, tongued vel-0 note for B3, D4, D#4, E4, F#4, A4, B4 (and now C#5, D5): the stop is measured pinching a sounding note, which holds further than a tongued one starts. Swells and phrases (which never sit at vel 0) are unaffected". "14 notes miss the mf pitch criterion (+-10 c) at both sizes (A#3 -29 c the worst)." (OBOE_DYNAMICS_PLAN.md D3 "Found on the way")
- verdict: inconclusive (open; "a wider margin for those notes is the fix if pp is wanted")
- why: hysteresis of the subcritical onset.
- retry only if: pp held notes are wanted.
- invalidated later?: no
- links: [docs/woodwind/OBOE_DYNAMICS_PLAN.md](../../../docs/woodwind/OBOE_DYNAMICS_PLAN.md)

### O-152 K. 314 on the lip law + 0.5 mm half-hole - heard
- date: 2026-12-06   instrument: oboe
- hypothesis: the lip law + half-hole make K. 314 sound like a real oboe.
- family: players and searches (repertoire)
- depth: lumped reed
- method: `reports/woodwind/mozart_k314/` takes (-20 LUFS, `_plate`).
- result: the user: "This sounds like an oboe, aside from maybe being a bit brighter ... if someone played this for me, I might think it was a recording." (docs/woodwind/OBOE_BRIGHTNESS_PLAN.md "Where it stands"); memory adds "especially in room reverb" (oboe-dynamics.md).
- verdict: adopted (heard)
- why: -
- retry only if: n/a
- invalidated later?: no
- links: [docs/woodwind/OBOE_BRIGHTNESS_PLAN.md](../../../docs/woodwind/OBOE_BRIGHTNESS_PLAN.md); [reports/woodwind/mozart_k314/README.md](../../../reports/woodwind/mozart_k314/README.md)

### O-153 The brightness plan (parked; nothing run)
- date: 2026-12-06   instrument: oboe
- hypothesis: (plan) put the score's mf on a partly pinched opening (x0.7-0.85 with lip loading); lip loading at mf; check the radiation transfer.
- family: embouchure; lip damping; the passive path
- depth: lumped reed (planned)
- method: none run.
- result: "Status: parked by the user ('I want to get some more instruments done first'). Nothing built." (docs/woodwind/OBOE_BRIGHTNESS_PLAN.md)
- verdict: inconclusive (untested)
- why: -
- retry only if: the user resumes the oboe.
- invalidated later?: n/a
- links: [docs/woodwind/OBOE_BRIGHTNESS_PLAN.md](../../../docs/woodwind/OBOE_BRIGHTNESS_PLAN.md)

### O-154 Almeida, Vergez, Causse & Rodet 2004 read (the "missing paper")
- date: 2026-12-06/07   instrument: oboe
- hypothesis: the ISMA 2004 paper holds measured internal + external oboe spectra (to settle the radiation transfer) and the oboe's power-law closing.
- family: the passive path (radiation); reed closing (stiffness law)
- depth: measure/tool (literature)
- method: `cache/woodwind/sources/oboe/Physical model of an oboe.pdf` (HAL hal-01161130; gitignored cache, not verified to exist by this reader).
- result: "a 4-page proceedings paper. It gives the reed's static stiffness with the flow blocked, dp = 2.85e5 |z - H|^0.4 (SI; it closes at ~13 kPa), a hysteresis on unloading (viscoelastic), and Psi = -2 fitted ... (heard as 'brilliance'). By ear, the power-law stiffness 'seems to soften the attacks and decays'. No spectra: it doesn't settle the radiation transfer" (docs/woodwind/OBOE_DYNAMICS_PLAN.md "Sources"). The reed-response plan says it "is in the cache already" (2026-12-07 shut-player section).
- verdict: falsified (as the source for the transfer check)
- why: -
- retry only if: another measured internal + external oboe spectrum is found.
- invalidated later?: n/a
- links: [docs/woodwind/OBOE_DYNAMICS_PLAN.md](../../../docs/woodwind/OBOE_DYNAMICS_PLAN.md); [docs/woodwind/OBOE_REED_RESPONSE_PLAN.md](../../../docs/woodwind/OBOE_REED_RESPONSE_PLAN.md)

### O-155 The listening player at the nearly-shut point (reed lab side probe)
- date: 2026-12-07   instrument: oboe (run from the bassoon's reed lab; on branch bassoon only)
- hypothesis: a player's correction (`feedback.Player`) holds the register where open loop loses it.
- family: players and searches (listening player); embouchure (operating point)
- depth: lumped reed + player loop
- method: `scripts/woodwind/oboe_shut_player.py` -> `reports/woodwind/oboe/reed_response/shut_player.json` (108 rows): E4 G4 A4 C5 E5 A5 mf, 2 seeds, points today / `m0.15` / `m0.3`+`vs:1`, strategies open / human (`feedback.humanize`) / player.
- result: today 12/12 all strategies (h1 +10.8 over Iowa); m0.15 (mean 0.11 S0, shut 46 %) 0 / 0 / 2 (A5 only); m0.3vs1 (mean 0.22, shut 0 %) 0 / 0 / 4 (G4, A5). "The player rescues three times a note and never hears its note: E4, A4, C5, E5 stay in the twelfth or the octave at every seed. Its rescue opens the reed ~10 %, which isn't enough". (reports/woodwind/bassoon/reed_lab/README.md "Side probe: the oboe's listening player"; OBOE_REED_RESPONSE_PLAN.md 2026-12-07 section)
- verdict: falsified
- why: "the open loop's loss of the register is not a lack of feedback."
- retry only if: record gives none.
- invalidated later?: the m0.15 point is the Bernoulli artifact (O-136); the m0.3+vs:1 point is the corrected one.
- links: [reports/woodwind/oboe/reed_response/shut_player.json](../../../reports/woodwind/oboe/reed_response/shut_player.json); [scripts/woodwind/oboe_shut_player.py](../../../scripts/woodwind/oboe_shut_player.py); commit b30ad00

### O-156 The two-rate reed on the oboe (reed lab design check 0.6)
- date: 2026-12-07   instrument: oboe (bassoon branch only)
- hypothesis: a reed stiffer for fast motion than slow (static law kept) holds the oboe's register nearly shut, as it did the bassoon's.
- family: lag, two-rate, viscoelastic response
- depth: lumped reed
- method: `oboe_reed_response.py` with `ve:k0,a,tau_ms`, k0 = 1 (static stiffness kept; mass not rescaled so the resonance rises by sqrt(1+a)), E4 G4 A4 C5 E5 A5 at mf, at today's point and R2's nearly-shut points 0.15 / 0.25 S0 -> `two_rate.json` (108); `summary2 --src two_rate.json --pernote`.
- result: today at today's point plays 6, top +13.0, h1 +10.8, opening formant -5.0; today at 0.15 / 0.25: 0 / 1; a 2 tau 0.1 ms: **3 / 4**, top -8.0 / -5.7, h1 +17.1 / +15.7, formant -19.0 / -18.0; a 4 tau 0.1: 1 / 1; a 4 at tau 0.2 / 0.5, a 8: silent; every two-rate reed at today's point silent. "The register-holding carries over in part (3-4 of 6 where today's reed holds 0-1). The tone does not ... Eighteen cells, the tau a lip does not have (0.1 ms), nothing swept jointly: inconclusive, leaning negative for the oboe's E4-A5 problem." (docs/fable/REED_LAB_DESIGN.md 0.6; reports/woodwind/bassoon/reed_lab/README.md "The oboe")
- verdict: inconclusive (leaning negative)
- why: -
- retry only if: (record) the oboe is "not this design's first target"; (proposed) a two-rate reed at the corrected operating point (never shut, 0.2-0.4 S0), not R2's Bernoulli nearly-shut points.
- invalidated later?: tested at the artifact operating points (0.15 / 0.25 S0).
- links: [reports/woodwind/oboe/reed_response/two_rate.json](../../../reports/woodwind/oboe/reed_response/two_rate.json); [docs/fable/REED_LAB_DESIGN.md](../../../docs/fable/REED_LAB_DESIGN.md); commit b30ad00

### O-157 The oboe's blades as a shell, fitted to Almeida 2007's bare reed (deep reed D1)
- date: 2026-12-12   instrument: oboe (branch reeds-carryover)
- hypothesis: the bassoon's shell (`reed_shell.py`) with an oboe blade's outline, arch, scrape and cane reproduces a measured oboe reed's quasi-static flow curve with two fitted numbers.
- family: stiffness, material, cane, scrape; reed closing (slit geometry)
- depth: shell (deep) reed (statics)
- method: `scripts/woodwind/oboe_reed_shell.py d1` -> `reports/woodwind/oboe/deep_reed/d1.json`. `OboeBlade`: 25 x 7.2 mm tapering to 5.1 mm at the tie (Vergez 2003 Fig. 4; web: G. Salter), the arch from Almeida 2007 Fig. 14's channel area as a lens, a scrape profile 0.10 mm at the tip to 0.60 mm (provisional: model knowledge; web: UNT reed clinic handout for the gouge), cane 870 kg/m³ with the cross-grain ratio 0.1 / 3.1 (Ukshini & Dirckx 2020). Fitted: the modulus along the grain and the tip's opening, to the top (0.312 l/s at 8.4 kPa) and the shutting pressure (35.2 kPa) of Almeida, Vergez & Causse 2007 Fig. 13's rising branch (a cane reed, no lips). Sensitivities: the long scrape, a 41 x 21 mesh, the cross-grain ratio, no edge thinning, 1.3 x thickness.
- result: short scrape, 27 x 15: E 25.6 GPa, tip opening 0.359 mm, slit 3.43 mm², compliance 0.103 mm²/kPa (Almeida's lumped fit: 3.37 mm², 0.096), the curve's rms 0.061 of the top's flow (worst 0.208, below 3 kPa); the mesh changes E by 1 %; the slit closes from the corners inward, its area linear in the pressure; first mode of the bare pair 5.05 kHz (4.5-5.8 kHz over the sensitivities). The first attempt at wet clarinet cane's 3.1 GPa was 9 x too compliant: the modulus became the fitted number.
- verdict: verified (the static curve of one measured reed); the modulus sits at the top of cane's 15-25 GPa (Materials 18, 2759 (2025)), so the thickness map and the modulus are one dial
- why: n/a
- retry only if: a measured oboe thickness map or a measured oboe reed with lips turns up (none found by web search)
- invalidated later?: no
- links: [docs/woodwind/OBOE_DEEP_REED_PLAN.md](../OBOE_DEEP_REED_PLAN.md) D1; [reports/woodwind/oboe/deep_reed/d1.json](../../../reports/woodwind/oboe/deep_reed/d1.json)

### O-158 The lips on the oboe's blades: the press (deep reed D2)
- date: 2026-12-12   instrument: oboe
- hypothesis: two lips of Gazengel 2007's stiffness close the slit over a player's range of force without the blades touching behind the tip.
- family: embouchure: force, place, two lips, the opening
- depth: shell (deep) reed (statics)
- method: `scripts/woodwind/oboe_shell_play.py press` -> `press.json`; `oboe_shell_live.py static` -> `live/static_L5.json`. Two cylinders of 5 mm radius (provisional: model knowledge) over 5e8 Pa/m (Gazengel 2007 medium lip, 55 µm/N over ~28 mm²), one per blade, at 3 / 5 / 7 mm from the tip.
- result: lips at 5 mm, force per lip -> slit (bare 3.43 mm²): 1.2 N 2.01, 2.0 N 1.20, 2.4 N 0.83, 3.0 N 0.29, 3.4 N 0.02 mm²: linear, 0.9 mm² per N. At 7 mm the same share needs ~1.4 x the force. No contact behind the tip in the range.
- verdict: verified as a calculation (no measured lip force on an oboe reed was found)
- why: n/a
- retry only if: n/a
- invalidated later?: no
- links: [reports/woodwind/oboe/deep_reed/press.json](../../../reports/woodwind/oboe/deep_reed/press.json)

### O-159 The deep reed on the oboe's tube: the loop's cut-off, the threshold, the pumped volume (D3)
- date: 2026-12-12   instrument: oboe
- hypothesis: the bassoon's Rust loop plays the oboe's shell reed with the lip's pad on the main oboe's tube with `double_reed`'s flow law.
- family: lip damping / lip tissue; reed volume and channel; embouchure
- depth: shell (deep) reed (played, Rust loop; no engine edit)
- method: `scripts/woodwind/oboe_shell_play.py grid` (A4 first; smoke / smoke2.json), the pad `pad<a>-<b>_c1.4e5` (Gazengel's 1.4e5 Pa s/m, the bassoon's); checks of `quasi_static_hz` 5 / 9 / 12 / 14 / 20 kHz, substeps 2 / 4 / 8, eta 0.05 / 0.2 / 0.3, the contact's stiffness 1e5 / 1e6 / 1e7 on A4, D4, E5, A#3 (one draw each); the small-signal response (`bassoon_lip_follow.response`).
- result: at `quasi_static_hz` 20 kHz every point runs away (8-16 kHz, the slit 3-200 x its rest, +35..+45 dB): the blade's 17.6 kHz mode against the flow's one-step delay; at 12 and 14 kHz the same notes to the cent, at 9 kHz up to 19 c away, at 5 kHz divergence; substeps within 1.5 c and 0.2 dB; eta and the contact's stiffness change nothing under the pad. `QS_HZ` 1.4e4. Nothing sounds under ~2 N per lip at 3-6 kPa (the slit would shut at 16-28 kPa); at 3.2 N the breath holds the reed shut. The shell's pumped volume: 0.061 cm³ (the lumped oboe's fitted lump: 0.0756 cm³). A lump of 0.05 / 0.1 / 0.2 cm³ flattens A4 by ~0.7 c per mm³ and tips A#3 and C4 to the octave. The lipped reed's response with the pad at 3-7 mm: 0.071 / 0.063 / 0.051 / 0.038 mm²/kPa at 440 / 880 / 1500 / 2500 Hz, lag 15° / 27° at 440 / 880 Hz (bare: 0.075 flat, a resonance near 6 kHz).
- verdict: verified as numerics (converged in substeps and the cut-off between 12 and 14 kHz); the notes are one draw
- why: n/a
- retry only if: a mode between 14 and 20 kHz is wanted: the loop's coupling would have to be implicit
- invalidated later?: no
- links: [docs/woodwind/OBOE_DEEP_REED_PLAN.md](../OBOE_DEEP_REED_PLAN.md) D3; `scripts/woodwind/oboe_shell_play.py` (`QS_HZ`)

### O-160 The oboe's lip force x breath map: the lip sets the level (D4)
- date: 2026-12-12   instrument: oboe
- hypothesis: as on the bassoon (B-216 to B-218), every note has whole notes over a diagonal of lip force and breath, the lip setting the level.
- family: embouchure: force, place; lip damping
- depth: shell (deep) reed (played; one draw a point)
- method: `oboe_shell_play.py grid` -> map1.json (8 notes x 5 forces x 5 breaths x 3 pads, 600 runs in 92 s), map2.json (D4 A4 E5, the soft end finely, 540 runs), range1.json (12 notes x 9 x 9 x 4 pads, 3888 runs); `oboe_shell_map.py table | tone | lines`; whole notes by `audit.track` (0.95 of the sustain's frames) and steady (the sustain's halves within 1.5 dB); references `reference.json` (Iowa and Philharmonia held notes, today's oboe at velocity 0, 2/3, 1).
- result: on A4 with the pad at 3-7 mm the level runs -15 dB at 2.2 N to -32 dB at 3.0 N per lip; each force has a window of breath (3.0 N: 2.5-3.75 kPa; 2.2 N: 6-7 kPa); the breath trims the pitch. In-tune lines (15 c) on D4-E5 with a range of 11-19 dB per pad and 19-35 dB with the pad's place as a dial (the Iowa oboist's pp to ff: 13-18 dB). A#3, C4, G5, C6: no in-tune point (see O-162).
- verdict: verified in the model (one draw); the range exceeds a player's
- why: n/a
- retry only if: n/a
- invalidated later?: the points were started by a 1 N tongue step (O-164); a gentle start plays the same points except the loosest, loudest ones
- links: [reports/woodwind/oboe/deep_reed/](../../../reports/woodwind/oboe/deep_reed/)

### O-161 The pad's place, the tissue's damping and the lips' place on the oboe (D4)
- date: 2026-12-12   instrument: oboe
- hypothesis: the pad's place is a tone and loudness dial as on the bassoon (B-221), and where the lips sit matters as it does to an oboist.
- family: lip damping / lip tissue; embouchure: place
- depth: shell (deep) reed (played; one draw a point)
- method: dials1.json (D4 A4 E5 x lips at 3 / 4 / 5 mm x pads 0.5-4.5, 1-5, 1-7, 2-6 mm at 1.4e5 and 1-5, 1-7 at 2.8e5 Pa s/m, 3888 runs), place1.json (9 notes x the lips and the pad together at 4 / 6 / 7 / 8 mm, 2520 runs); `oboe_shell_map.py dials | lines`; the top bands against the Iowa oboist's pp and ff.
- result: lips at 5 mm, the pad toward the tip (1-5, 2-6 mm): softer, 4-8 kHz -1..-5 dB under the Iowa oboist's ff at the loud end, flatter, fewer notes; at 5-9 mm louder, brighter, sharper, every note A#3-B5 speaks. 2.8e5 Pa s/m: almost no notes. Lips at 3 mm: few notes. With the lips and the pad moved back together A#3 comes into tune (6-8 mm), A5 has a line, and C6, D6, F6 speak at 4.4-4.8 N. With the pad toward the tip G5 sounds 496 Hz and C6 664 Hz (a lower resonance of the fingering): the second register's top needs more of the reed free.
- verdict: verified in the model (one draw); it reproduces oboists' "more reed in the mouth for the high notes" (pedagogy, no measurement)
- why: the pad's lag at the note's own frequency (15-50° at 440-880 Hz with the pad near the tip) favours the lower resonance.
- retry only if: n/a
- invalidated later?: no
- links: [reports/woodwind/oboe/deep_reed/dials1.json](../../../reports/woodwind/oboe/deep_reed/dials1.json), place1.json

### O-162 The deep reed's top against the players: the path, again
- date: 2026-12-12   instrument: oboe
- hypothesis: the deep reed with the damped lip is darker above 4 kHz than today's oboe.
- family: the passive path; lip damping
- depth: shell (deep) reed (played) + measure
- method: `oboe_shell_map.py tone | dials` on map1 / map2 / dials1; band shares of the radiated sound, the mouthpiece pressure and the slit (A4, three levels).
- result: 4-8 kHz: the loud ends within +2 dB of the Iowa oboist's ff with the pad at 3-7 mm and -5 dB with the pad toward the tip; the soft ends 0..+9 dB over his pp. 8-16 kHz: +3..+13 dB over him at every level and pad. The mouthpiece pressure at 8-9 kHz is -51 dB re the total, the radiated sound -30 dB: the path lifts the top ~20 dB re 1 kHz. Today's oboe by the same bands is within a few dB of the Iowa oboist.
- verdict: falsified as stated (not darker than today's oboe by these bands); the 8-16 kHz excess is the passive path's (OPEN A4; the bassoon's B-188 to B-194)
- why: the radiated top is made in the path from the mouthpiece, not at the reed.
- retry only if: the path's top is settled (OPEN A4)
- invalidated later?: no
- links: [reports/woodwind/oboe/deep_reed/reference.json](../../../reports/woodwind/oboe/deep_reed/reference.json)

### O-163 The oboe's tube refitted to the deep reed's played pitch (D6)
- date: 2026-12-12   instrument: oboe
- hypothesis: as on the bassoon (B-207), the deep reed plays near the tube's resonance, so the notes that are sharp at every embouchure need the tube refitted, with the loop that designed the oboe.
- family: tuning and design
- depth: shell (deep) reed (played) + passive (the design's impedance fit)
- method: chrom1.json (27 notes at two embouchures, 783 runs); `scripts/woodwind/oboe_shell_tune.py tune`: `oboe_design.design` (the 50 variables, the design's bounds and its harmonic and wrong-regime terms) with each note's resonance target moved by 0.8 x its played error at its home embouchure (lips at 5 mm; the pad at 3-7 mm where 5 of a 3 x 3 window of force and breath are whole notes, else 5-9 mm), 486 notes a round; two rounds (`ds-a`), then five more with the fit capped at 25 steps (`ds-b`: an uncapped fit ran past 20 minutes at the bounds).
- result: the main tube: 26 of 27 notes at home, rms 39.5 c, 11 within 15 c (A#3 +44, C4 +53, G5 +78, A#5 +95, B5 +100; its resonances sit +50 c on A#3 and C4 and +80..+100 c on G5-B5, the lumped reed's pull). `ds-b3`: rms 9.8 c, 23 within 15 c (G#4 -17, A4 -21, G5 +21 in the window; C6 has no home); 7-9 of the 50 variables at a bound. Later rounds wander (A5 +4..+27, B5 -3..+23 between rounds: the high notes are sensitive).
- verdict: verified in the model (one draw a point); the tube is a file (`reports/woodwind/oboe/deep_reed/tubes/ds-b3.json`), no default changed
- why: n/a
- retry only if: n/a
- invalidated later?: no
- links: [scripts/woodwind/oboe_shell_tune.py](../../../scripts/woodwind/oboe_shell_tune.py); [reports/woodwind/oboe/deep_reed/tune_ds-b.json](../../../reports/woodwind/oboe/deep_reed/tune_ds-b.json)

### O-164 The start: a 1 N tongue step kicked the reed (the oboe's start click)
- date: 2026-12-12   instrument: oboe
- hypothesis: the runaways of the run-time lip at loose lips are the start, not the lip.
- family: the start click and the onset measures (OPEN A5); embouchure
- depth: shell (deep) reed (played)
- method: `oboe_shell_live.py check` (55 points of the map's lines on the reference build pressed to their force, against the true builds); the tongue's force 1.0 / 0.3 / 0.1 / 0.05 N on four points; the tongue's static force against the slit; start_soft / start_hard.json (D4 A4 E5, 2 pads x 5 forces x 6 breaths, the tongue 0.4 N laid on over 8 ms before the breath against the 1 N step).
- result: live against built: the same verdict on 50 of 55, both whole notes |d cents| median 0.2 (worst 1.7), |d level| median 0.03 dB; the 5 others ran away on the live reed within 9 ms of t = 0. The 1 N step at t = 0 made a radiated start up to 400 x the note's level (A4) and levered the blade off the one-way lip; at 0.1 N the start is 0.07 against the note's rms 0.2. 0.4 N shuts the slit from 2 N per lip up (0.14 mm² left at 1.6 N). With the gentle start the pad-3-7 points are the same to the cent; with the pad at 5-9 mm the loosest points (1.6 N at 6-8 kPa) stay silent and a few go to the octave.
- verdict: partly verified: the step was a fault and `oboe_shell_play.controls` now lays the tongue on over 8 ms at 0.4 N (provisional: model knowledge) before the breath; but the gentle start did not make the start clean with the pad at 5-9 mm (O-165)
- why: the tongue's force was a step onto a reed at rest.
- retry only if: n/a
- invalidated later?: in part, by O-165 (the pad-5-9 starts were still a numerical blast at 2 substeps, on built and live reeds alike)
- links: [reports/woodwind/oboe/deep_reed/live/check.json](../../../reports/woodwind/oboe/deep_reed/live/check.json)

### O-165 The reed held shut by the tongue rings up at 2 substeps: the map's points were kick-started
- date: 2026-12-12   instrument: oboe
- hypothesis: the first swell's start (a peak 379 x the note's level) is numerical.
- family: reed closing, contact; the start click and the onset measures (OPEN A5)
- depth: shell (deep) reed (played, built and live)
- method: the start of live takes over the tongue's touch 0.4 / 0.2 / 0.1 / 0 N and the breath's rise 20 / 60 ms (4 embouchures); the same start at substeps 4 / 8, eta 0.3, the contact 1e5 / 1e7 N/m, `quasi_static_hz` 9 / 12 kHz (3 embouchures); 14 points of the map on built reeds at 2 against 4 substeps (the start's peak, the mouthpiece's largest pressure, the held note's cents, level and bands); D4, A4, B5 mapped again at 4 substeps (9 forces x 9 breaths, the pad at 5-9 mm) with the tongue at 0.4 N, at 1.0 N and with the breath alone.
- result: with the pad at 5-9 mm and the tongue holding the slit shut the mouthpiece rings to +-14 kPa before any breath and to 0.4-4.6 MPa as it rises (breath 3-8 kPa), on built and live reeds; the radiated start 17-5600 x the note's rms. At 4 and 8 substeps (and at a 9 kHz cut-off): the mouthpiece stays under 12 kPa, the start 0.4-2.7 x the note's rms. Eta and the contact's stiffness do not remove it. With the pad at 3-7 or 2-6 mm there is no blast at 2 substeps. Held notes where both play: the same within ~1 c, 0.1 dB and 0.5 dB a band (one exception: D4 at 2.4 N, 5 kPa has two branches, +3.5 c / -12.5 dB and +10 c / -13.9 dB). But the clean start plays fewer points: whole notes on D4, A4, B5 with the pad at 5-9 mm 84 -> 49 (in tune 52 -> 32); the soft ends (3.0 N) and the loosest loud points stay silent, A4's middle (2.6 N, 5-8 kPa) goes to the octave. The tongue at 0.4 and 1.0 N: the same points. The breath alone: 31 whole, 17 in tune (D4 mostly the octave and the twelfth).
- verdict: verified (converged in substeps); `oboe_shell_play.SUBSTEPS` 4. Every pad-5-9 point of O-160, O-161, O-163 and the first full map was started by the blast: their held notes stand, their "starts from the tongue" does not
- why: the tongue-shut reed with its tip undamped (the pad behind it) is unstable against the loop's one-step-late flow at 2 substeps.
- retry only if: n/a
- invalidated later?: no
- links: `scripts/woodwind/oboe_shell_play.py` (`SUBSTEPS`); reports/woodwind/oboe/deep_reed/s4_touch04.json, s4_touch10.json, s4_breath.json

### O-166 From a clean start the note's region is wide only at one pad place per register
- date: 2026-12-13   instrument: oboe
- hypothesis: with clean starts the practised paths of O-160 / O-163 still play in phrases.
- family: embouchure: place; lip damping / lip tissue; players and searches
- depth: shell (deep) reed (played, built and live; one draw a point)
- method: the full map again at 4 substeps with clean tongued starts on `ds-b3` (27 notes x 9 forces x 9 breaths, the pad at 2-6, 3-7, 4-8, 5-9 mm; the low register also at 1-5, the four lowest notes at 0-4 and 0.5-4.5 mm; `full4_ds-b3.json`, 10 500 runs); per note and pad place the count of whole notes and of other regimes (octave, twelfth, lost); live takes on paths through the map (swells, a slurred and a tongued scale, three dynamics, three starts); starts with a faster tongue (1 ms), a slower breath (80 ms), the breath behind the tongue +50 % / -40 % let down over 60 ms (A#3, C4).
- result: (1) the kicked map's soft states are not reached by moving (C4's swell falls to the octave on the way down and stays). (2) Paths interpolated between in-tune points with a jumping breath land on the octave (A4 tongued at mid dynamic); as chains of neighbouring points (one grid step in force, breath and pad place) the median range is 16.2 dB (the Iowa oboist's pp to ff: 13-18) and an A4 swell holds the note throughout over 20.2 dB within -14..+5 c. (3) The structure: with the pad at 3 mm or further back the first register's notes (A#3-E4) live on a one-cell diagonal just above their threshold with the octave ~1 kPa above it (E4 at 3-7 mm: 6 whole notes, 14 overblown; at 1-5 mm: 13, 0); A#3-C4 want the pad at 0.5 mm (C4: 10 whole, 0 other; at 5-9 mm 4 and 20); F4-A4 are free of the octave at 2 mm, B4-F#5 at any place, G5-B5 only from 4-5 mm (at 2 mm they underblow or are silent). The played pitch rises ~10 c per mm of the pad's place on every note. A slurred E4 on a thin diagonal falls to the octave after 100 ms (one of four phrases). (4) The starts: a 1 ms tongue release and a slower breath change nothing; the breath behind the tongue +50 % gives C4 11 clean in-tune starts for 4 (-21..-7 dB for -15..-9) at 5-9 mm.
- verdict: verified in the model (one draw): the pad's place is the register's dial (near the tip for the low notes, back for the top: an oboist's more reed in the mouth for the high notes), and each note has a robust home
- why: the pad's lag at the note's own frequency favours the lower resonance when the pad is near the tip; with the tip free the octave's growth wins from a small start.
- retry only if: n/a
- invalidated later?: no
- links: reports/woodwind/oboe/deep_reed/full4_ds-b3.json; `scripts/woodwind/oboe_shell_live.py` (`law`, `map_of`)

### O-167 The tube refitted at each note's robust home
- date: 2026-12-13   instrument: oboe
- hypothesis: tuned at the robust homes of O-166 every note's in-tune points sit inside its region, not on its edge.
- family: tuning and design
- depth: shell (deep) reed (played) + passive (the design's fit)
- method: `oboe_shell_tune.py tune --homes region`: each note at its home pad place (`HOME_PAD_MM`: A#3-C4 0.5 mm, C#4-E4 1, F4-G4 2, G#4-F5 3, F#5-A5 4, A#5-C6 5), its pitch the median over the whole notes of a 6 x 6 grid of lip force (2.0-3.0 N) and breath (3-8 kPa), 972 notes a round at 4 substeps; `ds-c` four rounds from `ds-b3`, then `ds-d` with G#4, A4 moved from 2 to 3 mm and G#5, A5 from 5 to 4 mm.
- result: `ds-b3` at these homes: rms 16.2 c, 15 of 27 within 15 c (the low register 19-25 c flat at its robust place). `ds-c4` (converged from round 2): rms 9.4 c, 22 within 15 c, with G#4 -19, A4 -26, G#5 +18, A5 +23: the two octaves 37-49 c wide, the fit at 7 bounds. With those four homes moved one step `ds-c4` reads rms 5.2 c, 26 of 26 within 15 c (worst E5 +11, G5 +11, A4 -10), 12-17 whole notes of 36 and 0-3 other regimes at every home from D4 up (A#3 5 / 2, B3 5 / 2, C4 7 / 1, C#4 7 / 2); C6: 2 whole, 12 other. Three more rounds (`ds-d`) do not improve it (rms 6.5, 13-14 variables at a bound).
- verdict: verified in the model (one draw a point); the tube is a file (`tubes/ds-c4.json`), no default changed
- why: n/a
- retry only if: n/a
- invalidated later?: no
- links: reports/woodwind/oboe/deep_reed/tune_ds-c.json, tune_ds-d.json; `scripts/woodwind/oboe_shell_tune.py` (`HOME_PAD_MM`)

### O-168 A phrase player on the deep reed: practised paths, knot starts, the oboe's fingers
- date: 2026-12-13   instrument: oboe
- hypothesis: on `ds-c4` a player that reads a practised path per note (lip force, breath and pad place over the dynamic) plays tongued and slurred phrases at any dynamic, as the bassoon's did (B-225 to B-237).
- family: players and searches; embouchure: force, place; the start click and the onset measures (OPEN A5)
- depth: shell (deep) reed (played, the run-time lip; one draw a point)
- method: `scripts/woodwind/oboe_shell_live.py`: the map on `ds-c4` at 4 substeps with clean tongued starts (`full4_ds-c4.json`, `top_ds-c4.json` for C6 / D6); `law`: per note a chain of neighbouring whole in-tune points (one grid step in force, breath and pad place), the points with more whole neighbours preferred, the range capped at 20 dB; tongued notes start on a path knot and glide to the dynamic over 0.12 s from 0.10 s (notes under 0.3 s stay on the knot), slurs move the lip and breath over 30 ms and the pad over 80 ms; `practise`: every knot played on the run-time reed, the failing ones dropped, repeated until none fails (`live/practice_ds-c4.json`); `listen`: eight invented phrases, swells, five dynamics on every note (`live/validate/`), three starts; a click measure (`edges_db`: the level's largest step at a note change against the note's own). The first takes ran with `oboe_design.perform(ideal=True)`.
- result: paths: a median range of 12.2 dB (5.2-14.7; the Iowa oboist's pp to ff 13-18), the pad's place moving along most of them. Practice: 114 of 123 knots held in round 0 (dropped: the softest knots of A#3, B3, C4, one of B3, G5's loudest, G#5's soft ones, three of C6's four); every remaining knot held by round 3. Tongued notes A#3-B5 at five dynamics: 122 of 130 on pitch (before the practice's trim). The user heard clicks between the notes of a slurred scale: `ideal=True` moves every key in 0.3 ms (a control setting); with the oboe's own fingers and breath noise they go, and the remaining steps at note changes are the pad's place jumping between neighbours. C6: a few loud in-tune points with the pad at 5-7 mm at 8-10 kPa, else a lower resonance; D6 speaks widely but +70..+107 c sharp (the third register was never fitted for this reed; O-161: it wants the lips further back, which is not a run-time input).
- verdict: verified as a mechanism (the notes land on pitch); not a playable oboe: see O-169
- why: n/a
- retry only if: n/a
- invalidated later?: by the ear (O-169)
- links: `scripts/woodwind/oboe_shell_live.py`; reports/woodwind/oboe/deep_reed/live/

### O-169 K. 314 on the deep reed: worse than today's oboe by ear
- date: 2026-12-13   instrument: oboe
- hypothesis: the deep reed with the damped lip, the refitted tube and the phrase player plays K. 314's passages at least as well as today's oboe (the lumped reed with per-note openings and the lip law).
- family: players and searches; lip damping / lip tissue; what the ear said
- depth: shell (deep) reed (played, the run-time lip) + listening
- method: `scripts/woodwind/oboe_shell_mozart.py` (the score and its shapes from `oboe_mozart_k314.perform`; velocity to the path's dynamic by vel ** 0.5, design: chosen; breath vibrato +-12 % at 5.4 Hz) -> `reports/woodwind/oboe/deep_reed/mozart/k314_b39-47_deep.wav` (-20 LUFS, one draw, not screened by the describer before the user listened); against `reports/woodwind/mozart_k314/k314_b39-47.wav` by the 5-95 % level range of the sounding frames, band shares and the tongued notes' rise to 70 % of their level.
- result: 31 of 32 judged notes (0.12 s or longer) on pitch; the C6 of bar 42 lost. Passages 32-47 and 82-90 not rendered (they need D6). Today's oboe / the deep reed: level range 25.9 / 28.6 dB; bands re the total 0.5-1 kHz -6.3 / -2.6, 1-1.5 kHz -2.5 / -6.2, 1.5-2 kHz -11.8 / -13.8, 2-3 kHz -14.1 / -12.4, 3-4 kHz -12.5 / -20.1, 4-8 kHz -19.5 / -20.4, 8-16 kHz -33.8 / -27.9 dB; the tongued notes' rise a median 15 / 20 ms, 90th percentile 15 / 44 ms (5 notes each). The deep reed's take has more of the fundamental's band, 4 dB less of the 1-1.5 kHz formant, 8 dB less at 3-4 kHz and 6 dB more at 8-16 kHz, and uneven attacks. **The user (2026-12-13): "the mozart takes are worse than the original oboe in tone, dynamics and attack, and some of the notes don't even work. The original oboe was able to hit all the notes, had better atack, a better tone, and better dynamics."**
- verdict: falsified by ear as a replacement for today's oboe. Nothing was adopted: no tracked file changed, today's oboe and its K. 314 renders are as they were
- why: (the session's reading, not the user's) one reed for every note against 27 per-note fitted openings, so every note needs a mapped embouchure and the top (C6, D6) has none; the starts are placed (a mapped point, then a glide); the dynamics are a new invented curve on paths of ~12 dB where the lip law's were shaped by ear; O-162 had already shown no tone gain by bands. On the bassoon the damped lip replaced a reed the user disliked; on the oboe it replaced one the user had accepted. And the process: about a day of maps, two tube refits and a player were built on pitch and whole-note counts without one file before the ear.
- retry only if: a held-note A / B by ear (deep reed, today's oboe, a player; a few notes at three dynamics) shows a tone worth carrying over; then as a lever on today's oboe, with a listening file at every step
- invalidated later?: no
- links: [reports/woodwind/oboe/deep_reed/mozart/](../../../reports/woodwind/oboe/deep_reed/mozart/); [scripts/woodwind/oboe_shell_mozart.py](../../../scripts/woodwind/oboe_shell_mozart.py)

### O-170 The deep reed's closing on C4 against today's oboe (the kazoo's edge), and a held-note set for the ear
- date: 2026-12-13   instrument: oboe
- hypothesis: the deep reed with the damped lip closes and reopens gently on the low notes where today's reed snaps (the body's inversion: a real reed closes over 0.2-0.4 ms; that edge alone removed the kazoo by ear).
- family: reed closing; lip damping / lip tissue; what the ear said
- depth: shell (deep) reed (played, the run-time lip) + lumped reed, measure; one draw
- method: C4 tongued at the paths' medium and loud dynamics on `ds-c4` against the same phrase on today's oboe; one cycle of the slit's full-rate trace (96 kHz) 0.8 s into each note, normalised to the cycle's open plateau (its 90th percentile): the steepest fall, the time from the last sample over 90 % to the first under 10 %. Listening set `reports/woodwind/oboe/deep_reed/live/gate/`: C4, D4, A4, E5, A5 at three dynamics on the deep reed, on today's oboe and by the Iowa oboist (pp, mf, ff), every file at -20 LUFS.
- result: today's oboe: an open plateau with a 1.38 x spike at the opening, shut within ~0.19 ms (steepest fall 5.6-6.3 plateaus per ms), open again within ~0.3 ms with the overshoot. The deep reed: no overshoot, the opening sags to 0.8, then shuts over ~0.5 ms (steepest fall 2.2-2.3 plateaus per ms, 2.5-2.9 x gentler) and reopens over ~1 ms. (A first measure, half to a tenth of the cycle's maximum, read 0.19 ms deep on C4 and was misled by today's opening spike: not used.) The set's fifteen deep-reed notes are all on pitch (15 c); its tongued starts carry a peak 8-13 dB over the note's level on D4-A5 (today's -21..+11): the starts are not this set's subject.
- verdict: verified in the model on one note at two dynamics (one draw): the mechanism the kazoo was traced to is present in the deep reed. Unheard
- why: the blades close from the corners inward under the pad, so the area has no fold.
- retry only if: n/a
- invalidated later?: no
- links: [reports/woodwind/oboe/deep_reed/live/gate/](../../../reports/woodwind/oboe/deep_reed/live/gate/)

### O-171 The held-note set heard: "a synthesizer"; one note (D4) designed for its tone and dynamics
- date: 2026-12-13   instrument: oboe
- hypothesis: (the user's test) "pick a super easy note, and design a reed and a tube just around getting that note to match the tone and dynamics of the reference oboe. If you can't do this, then this is basically falsified."
- family: lip damping / lip tissue; embouchure: place; the start click and the onset measures (OPEN A5); what the ear said
- depth: shell (deep) reed (played, built and the run-time lip) + measure
- method: the gate's files by harmonics (each harmonic's power re their sum). `scripts/woodwind/oboe_shell_note.py` (new): the held note's harmonics to 8 kHz against the Iowa and the Philharmonia oboists' pp, mf, ff (rms dB difference, harmonics under -45 dB floored), the players' distance from each other the floor, today's oboe's the mark; D4 on the main tube: 7 lip forces x 9 breaths x the pad at 3-7 mm from the tip (`g1`, 315 runs), then 12 x 14 x 5.5 / 6 / 6.5 mm on the main tube built 2.34 % longer (`geo_of("x1.0234")`: every length along the bore x 1.0234, design: optimized; `g2`, 504 runs); the picked points at 4 and 8 substeps, tongued, the breath alone, the breath 50-200 % higher behind the tongue, the player's breath noise, four draws; on the run-time reed at 8 substeps the soft note reached from the medium one, and a swell.
- result: **The user on the gate (O-170's set): "the tone is much worse than the old version of the oboe. It sounds like a synthesizer."** (1) The gate's deep-reed notes (the paths' robust homes, the pad 1-3 mm from the tip) fall smoothly from h1 (C4: -3 -6 -10 -10 -18 -26; a filtered sawtooth) where the Iowa oboist's peak at ~1.3 kHz (C4: -14 -13 -12 -12 -2 -13) and today's oboe's do too. The robust homes of O-166 / O-167 were chosen for whole notes and the octave, not tone. (2) With the pad 6-7 mm back D4's held notes have the peak (-12 -10 -9 -2 -12 -15 -27 -23; the Iowa oboist's mf -16 -14 -10 -5 -3 -19 -27 -30, today's -13 -11 -10 -2 -14 -14 -21 -23, the Philharmonia oboist's -9 -22 -8 -2 -21 -17 -23 -22). (3) **The blast again:** at 4 substeps the tongue-shut reed rings up once the pad is 6 mm or further back (mouthpiece 100-570 kPa at the start, the start 34-324 x the note's rms); every whole note of `g1` / `g2` with the pad at 6 mm or more was kick-started. At 8 substeps a plain tongued start and the breath alone leave these points silent; with the breath 50-100 % higher behind the tongue (let down over 60 ms) the medium and the loud point start cleanly (2.3-3.1 x rms, mouthpiece under 10 kPa) into the same held note to 0.1 dB and 1 c, 8 of 8 draws with breath noise. (4) The picked notes (pad 6-6.5 mm, 8 substeps): soft 2.9 N / 2 kPa (reached from the medium note on the run-time reed), medium 2.7 N / 3 kPa, loud 2.5 N / 4 kPa: levels -24.0 / -17.8 / -14.3 dB (9.7 dB; the Iowa oboist's 13 on this note), within 3 c; to the Iowa oboist 6.5 / 6.9 / 6.3 dB (today's oboe 5.1 / 6.2 / 4.6; the Philharmonia oboist 8.2 / 8.0 / 8.4). (5) Faults: h1-h8 do not change from soft to loud (only h9-h13 rise ~10 dB); the note and its octave coexist: the same start on the run-time reed gave the octave in 3 of 5 takes (the reduced basis differs by take: a start is a draw), the soft note at 3.0 N / 4 kPa went to the octave, a swell along the kicked map's line stayed on the octave or lost the note, the louder point (2.1 N / 6 kPa) starts on the octave.
- verdict: inconclusive, the ear pending (`reports/woodwind/oboe/deep_reed/note/D4/listen/`): by harmonics the deep reed's D4 is inside the players' spread and 0.7-1.7 dB further from the Iowa oboist than today's oboe; its dynamics are 9.7 dB with almost no change of tone; the note is fragile against its octave. O-165's "4 = 8 substeps" holds only with the pad at 5 mm or nearer the tip
- why: the synthesizer's spectrum is the pad near the tip (the tip's fast motion damped: a smooth pulse); the peak returns with the tip free.
- retry only if: the user's ear on the D4 set
- invalidated later?: no
- links: [scripts/woodwind/oboe_shell_note.py](../../../scripts/woodwind/oboe_shell_note.py); [reports/woodwind/oboe/deep_reed/note/D4/](../../../reports/woodwind/oboe/deep_reed/note/D4/)

### O-172 D4 heard: "a lot closer ... better than the old oboe", a high-frequency buzz left; the lip's contact as its lever
- date: 2026-12-13   instrument: oboe
- hypothesis: the buzz the user hears on O-171's D4 is the top above some frequency, and a reed setting lowers it without losing the 1.3 kHz peak.
- family: lip damping / lip tissue; the passive path (OPEN A4); what the ear said
- depth: shell (deep) reed (played, 8 substeps) + measure + a labelled roll-off (not physics)
- method: band levels re the whole note (9 bands, 0.2-17 kHz) of the listening files against the Iowa oboist's; on the medium note (pad 6-10 mm, 2.7 N, 3 kPa, the accent start): the cane's loss 0.05 / 0.1 / 0.2 / 0.4, 16 substeps, `quasi_static_hz` 1.0e4 / 1.2e4, the contact 1e5 / 1e7 N/m, no breath noise, the pad's length and a lighter pad reaching nearer the tip (start 1-4 mm x 2e4-1e5 Pa s/m, to 10 mm), then that pad over six embouchures; a Butterworth low-pass fitted on the bands above 4 kHz over the three dynamics. The record checked first: the slit's air inertia was O-028 / O-062 / O-069 (falsified), not retried.
- result: **The user on O-171's set: "it's a lot closer to the original, and it's better than the old oboe. It's still not quite the tone of the iowa though, it has more high frequency buzz somewhere."** (1) Under 5.5 kHz the note is within 5 dB of the Iowa oboist at every dynamic; above it +23..+28 dB at mf (+9..+19 at ff, +11..+19 at pp), flat to 17 kHz, harmonic. (2) Not numerics (16 substeps = 8 within 0.1 dB), not the contact, not the breath noise; the cane's loss x 8 takes 9 dB off 13-17 kHz only; `quasi_static_hz` 1.0e4 takes 6-10 dB off everything above 5.5 kHz (the blade's modes between 10 and 14 kHz carry part of it). (3) A lighter, longer contact, the pad from 2 to 10 mm at 3.5e4 Pa s/m (a quarter of Gazengel's 1.4e5; unsourced, design: chosen): 5.5-7.5 kHz -8.4 dB, 7.5-10 kHz -4.2, 13-17 kHz -7.5, the bands under 3 kHz unchanged within 0.2 dB; the harmonics' distance to the Iowa oboist 5.6 / 4.5 / 5.0 dB (O-171's 6.5 / 6.9 / 6.3; today's oboe 5.1 / 6.2 / 4.6); levels -24.5 / -18.1 / -11.9 dB (12.6 dB; his 13.0), the top now rising with the dynamic (4-5.5 kHz -36 / -31 / -28 dB); 9 of 9 accent starts on the note; 6-10 c flat on the tube trimmed for O-171. The window is narrow: the same pad at 5e4 or more, or starting at 1 mm, is silent from the accent start; 3-10 and 4-10 mm at 2e4-5e4 ring up at the start even at 8 substeps (the start 156-2800 x the note). (4) Left above 5.5 kHz: +15..+24 dB at mf (his mf is darker than his pp there), +5..+19 at ff, +3..+12 at pp. One low-pass (2nd order, 4.75 kHz) brings the three dynamics within ~6 dB of him above 4 kHz except mf's 5.5-10 kHz (+9, +11).
- verdict: partly verified (the contact is a lever worth ~4-9 dB; the rest is the top the path leaves, OPEN A4); the ear pending on `note/D4/listen2/` (a, b, b with the roll-off)
- why: the pad over the blade's first millimetres damps the tip's fast motion a little without slowing the pulse that makes the 1.3 kHz peak.
- retry only if: the user's ear
- invalidated later?: no
- links: [reports/woodwind/oboe/deep_reed/note/D4/listen2/](../../../reports/woodwind/oboe/deep_reed/note/D4/listen2/)

### O-173 D4: air volume at the reed's top closes most of the top and the dynamics, on the main tube
- date: 2026-12-13   instrument: oboe
- hypothesis: the lumped oboe's darkener (its reed volume, O-028 "today's darkener: without it +11 / +13 dB over 4 / 8 kHz") was dropped when the deep reed was set up (O-159: no lump, "the blades' give is the shell's pumping"); given back as air volume at the bore's entry it lowers the top above 5.5 kHz and returns the pitch to the main tube.
- family: reed volume and channel; lip damping / lip tissue; tuning and design; what the ear said
- depth: shell (deep) reed (played, 8 substeps, accent starts, the player's breath noise; one to three draws)
- method: `oboe_shell_note.py` (`lump_m3`, `--extra`, `render`): D4 with the pad 2-10 mm at 3.5e4 Pa s/m, the lump 0 / 0.025 / 0.05 / 0.075 / 0.1 / 0.15 cm³ at three embouchures; then 0.05 cm³ on the main tube built 0.1 % longer (`x1.001`): 11 lip forces x 11 breaths (`g3`), four points x three draws rendered (`note/D4/listen3/`); the same reed unchanged on C4, G4, A4, C5, E5 (6 x 6, `n1`). The reed's channel (0.127 cm³, tip to staple) is in the bore's profile already: the lump is extra volume (design: optimized, not a measurement). The opening's period against the hand of God's Iowa opening (O-106, O-107) was looked at and not used as a target (R0's caveat: Bernoulli's artifact).
- result: (1) The lump: per 0.025 cm³ about -17 c and, at 0.05 cm³, 4-5.5 kHz -3 dB, 5.5-7.5 kHz -4, 7.5-10 kHz -3, 10-13 kHz -5, 13-17 kHz -11 dB (0.075 cm³: -9 / -6 / -6 / -12 / -16), the bands under 4 kHz within 0.7 dB; from 0.075 cm³ the loud point goes to the octave, from 0.1 the medium one is silent. (2) With 0.05 cm³ D4 is in tune on the main tube (the 2.34 % of O-171 not needed), and the note has one line from soft to loud, every point a tongued accent start from silence: breath kPa = 15.5 - 4.5 x the lip's force N, 3.0 N / 2 kPa to 2.0 N / 6.5 kPa, -27.0 to -9.6 dB (17.4 dB; the Iowa oboist's 13.0 on this note, 13-18 over the range), within 5 c on the line; 12 of 12 draws on the note, the start's peak 2.6-3.3 x the note's level, the rise 16 ms (his 12-60). (3) Harmonics' distance to the Iowa oboist soft / medium / loud: 3.3 / 4.6 / 5.0 dB (O-172's 5.6 / 4.5 / 5.0; today's oboe 5.1 / 6.2 / 4.6; the Philharmonia oboist 8.2 / 8.0 / 8.4); the soft note now has a soft note's balance (0.2-1.1 kHz -2.2, 1.1-1.6 kHz -4.3; his -3.3, -2.8). The top left over him: soft within +8 dB everywhere; loud 5.5-7.5 kHz -1, 7.5-13 kHz +11..+13; medium +13..+22 at 5.5-13 kHz (his mf is darker there than his pp). (4) Faults: the octave sits 0.5-1 kPa above every point of the line; the medium and loud notes' level is steadier than a player's (sd 0.05 dB over 50 ms frames; his 0.2-1.2), the soft one wavers 0.5 dB with the breath noise (the describer's "warble"). (5) The same reed on other notes, unchanged (one draw, coarse): the nearest whole note is nearer the Iowa oboist than today's oboe in 13 of 15 note x dynamic cells (C4, G4, A4 all three; C5, E5 two of three), but the pitch scatters (C4 +25 c, G4 -2, A4 -27, C5 -34, E5 -22 c median) and C4 has 5 whole notes of 36 where G4, C5, E5 have 16-18 with 0-2 octaves.
- verdict: verified in the model on one note (three draws a point); the ear pending (`note/D4/listen3/`). The main tube's sharpness under the deep reed (O-163: +40..+100 c, refitted as `ds-b3` / `ds-c4`) was partly the dropped volume: those refits answered a fault of the setup
- why: the volume shunts the reed's fast flow at the bore's entry (a first-order low-pass near 3-4 kHz against the staple's impedance) and lowers the played pitch as it did on the lumped reed.
- retry only if: the user's ear
- invalidated later?: no
- links: [reports/woodwind/oboe/deep_reed/note/D4/listen3/](../../../reports/woodwind/oboe/deep_reed/note/D4/listen3/); `scripts/woodwind/oboe_shell_note.py`

### O-174 D4's reed on every note: the soft note's beat, 27 notes sounding, the tube refitted to it
- date: 2026-12-13   instrument: oboe
- hypothesis: the reed that passed the ear on D4 (O-173) plays the other notes unchanged, each with its own embouchure; what a note then lacks is a pitch trim, and the tube's refit can give it without costing the notes that are already good.
- family: what the ear said; tuning and design; lip damping / lip tissue; reed volume and channel
- depth: shell (deep) reed (played, 8 substeps, accent starts; a 6 x 6 survey of lip force 2.0-3.0 N x breath 2-7 kPa per note, fine maps 11 x 11 and 11 x 21)
- method: `oboe_shell_tune.py played / tune --homes note` (`NOTE_SETUP`: pad 2-10 mm at 3.5e4 Pa s/m, 0.05 cm³, 8 substeps, accent 0.5; a note's pitch the median over its whole notes), new options `--harm2-min` (every note keeps the main tube's passive second resonance re 2 f, the first register's at least this sharp) and `--wrong-max` (`oboe_design.WRONG_MAX[1]` for the fit); `oboe_shell_note.py grid` for the fine maps (`note/<note>/n2.json` on the main tube, `n3` on `dn-a2`, `n4` on `dn-b2`).
- result: (1) The ear on O-173's set (`note/D4/listen3/`): "d4 does sound better, but the softest note beats". The beat is the point's own: at 3.0 N / 2 kPa the level swings 2 dB peak to peak at 8.5 Hz with or without the breath's noise (a quasi-periodic state at the band's edge); 2.9 N / 2.25 kPa is steady at -24.2 dB (14.6 dB under the loudest point). (2) On the main tube all 27 notes A#3-C6 sound with D4's reed: rms 22.6 c, 12 within 15 c. The width differs by register: A#3-E4 have 3-5 whole notes of 36 (D#4, F4: 9), F#4-C6 8-19. Fine maps: E4 a band like D4's, 20-30 c flat; F#4 59 of 121 whole, G4 61 (in tune), A4 50 (the pitch rises with the breath: -85..-1 c). (3) Refitted with the fit's default second-resonance target, 0 (`dn-a2`, two rounds): rms 12.0 c, 21 within 15 c, but G4's region fell from 61 to 25 of 121 and went 10-15 c flat: its passive second resonance had been pulled from +46 c to +13 c. Over the three tubes' first-register notes the width follows two passive numbers: the octave resonance's |Z| over the note's (r = -0.82, n 45; 1.55-1.77 on A#3-E4, 1.2-1.5 from F#4) and the second resonance's sharpness (r = +0.68). (4) Refitted with the second resonances kept (`--harm2-min 40`, `dn-b2`): rms 9.6 c, 24 of 27 within 15 c, F#4 / G4 / A4 17 / 12 / 14 of 36 (the main tube's 17 / 17 / 14). The low notes did not widen: D4's second resonance +1 -> +20 c, its width 4 -> 4 of 36 (the octave ratio 1.55 -> 1.63 in the same fit). (5) The octave resonance limited to 1.4 x the note's in the fit (`--wrong-max 1.4`, `dn-c`, from `dn-b2`): the ratio did not move in the tuner's 25 evaluations (D4 1.63, A#3-C#4 1.67-1.71) nor in 200 by hand with the pitches and second resonances held (-0.02; the second resonances gave 3-10 c). The bore's first eight control points do move it alone (0.05-0.17 per unit of the variable, every variable at its better bound about -0.7 by a linear estimate), each with 10-25 c of pitch per unit: the fit's other terms (the pitches, the second resonances, the bore's smoothness, the Strasser's pull) hold it.
- verdict: verified in the model (one tongued run a cell); `dn-b2` is the tube to go on with (design: optimized). The sharpness of the second resonance is a lever for F#4 up (keep it), not for A#3-E4 at the +20..+30 c reached; whether a weaker octave resonance widens the low notes is untested (no tube with one was reached); the low notes' narrow band stays open
- why: a refit that asks for an exact octave between the first two resonances makes the octave regime's own partials line up; the low notes' octave resonance is 1.6-1.7 x the note's whatever the holes do (a cone's peaks rise) while the bore stays the Strasser's.
- retry only if: a bore-first redesign (the bore's control points freed for the octave ratio, the holes then refitted for pitch), or a reed-side lever for the low notes' octave
- invalidated later?: no
- links: [reports/woodwind/oboe/deep_reed/tune_dn-a.json](../../../reports/woodwind/oboe/deep_reed/tune_dn-a.json), tune_dn-b.json, tune_dn-c.json; tubes/dn-b2.json; `scripts/woodwind/oboe_shell_tune.py`

### O-175 Five notes on one reed: a line per note, slurred and tongued phrases (D4-A4)
- date: 2026-12-13   instrument: oboe
- hypothesis: the user's (2026-12-13): the per-note part can be as large as needed (a reed per range or per note, even the tube) "as long as the interpolation between notes for things like slurs remained real sounding". Smallest version first: one reed and one tube, only the embouchure practised per note, the lips and the breath moved with the fingers in a slur.
- family: what the ear said; players and embouchure; attacks; dynamics
- depth: shell (deep) reed, the run-time reed (`oboe_shell_live.take` at 8 substeps with the 0.05 cm³; one take a phrase, the failed take drawn four times)
- method: `scripts/woodwind/oboe_shell_phrase.py` (new): a note's line is read from its map (in each row of lip force the middle of the band of whole notes that starts above silence, where it is within 15 c; kept where louder means more breath and a looser lip); the dynamic 0..1 is a level common to the notes (the medians of the lines' ends); a slur moves lip force and breath over 30 ms centred on the fingers, a tongued note sets them under the tongue and starts with the breath 50 % higher, let down over 60 ms. Screen per note: cents, share of frames on the note, level, the level's waver on long notes, the describer, a click measure at each change. Tone: the harmonics' distance to the Iowa oboist (O-171's measure) on each note soft / medium / loud. Tube `dn-b2`, maps `n4` (D4, E4 at 0.25 kPa steps).
- result: (1) Lines on `dn-b2`: D4 13.2 dB (2.9 N / 2.25 kPa to 2.0 N / 5.75 kPa), E4 10.7, F#4 13.4, G4 11.5, A4 10.1; all knots within 15 c. D4's and E4's band between silence and the octave is 0.25-1.25 kPa wide (narrowest soft), F#4-A4's 1-3.5 kPa. (2) Twelve takes (the scale slurred at three dynamics, tongued, a swell, leaps, mixed articulation, each note soft / medium / loud): 78 of 79 notes within 15 c and on the note; levels even inside a phrase (-17 dB on every note at mf, -22 soft, -12 loud), the swell -22 .. -12 .. -22; starts clean (peak 0.9-2.5 x the level, mouthpiece under 24 kPa); every long note's level within 0.45 dB (no beat). (3) Tone, mean distance to the Iowa oboist over 15 note x dynamic cells: the deep reed 8.1 dB, today's oboe 9.0, the Philharmonia oboist 8.9 (nearer than today's in 11 of 15; D4 5.2 / 4.7 / 4.8). Level range soft to loud in those files 8.5-11.3 dB (today's 4.8-7.0; Iowa 13.0-18.4). (4) Faults: a re-tongued medium G4 after a soft one stayed silent in 1 draw of 4 (the other 21 tongued notes inside phrases spoke); descending slurs G4-F#4 and E4-D4 carry a tick (one 5 ms frame 4-7 dB over the tone's crest above 4 kHz, 10-20 ms after the change; today's oboe none; the same with the embouchure moved over 5, 30 or 80 ms, so it is the closing hole's, not the lips'); on the main tube before the refit the same phrases landed 37 of 37 with E4 soft and "in-between".
- verdict: verified in the model and by ear. The user (2026-12-13) on `note/phrase/listen1/`: "this is promising. All of these sound better than todays oboe in tone, danamics, and general behavior around attack, slur,etc." No per-note reed or tube was needed for these five notes
- why: n/a
- retry only if: n/a (the next steps: the ear; the rest of the range, where the low notes' narrow band and the second register are untested in phrases)
- invalidated later?: no
- links: [reports/woodwind/oboe/deep_reed/note/phrase/listen1/README.txt](../../../reports/woodwind/oboe/deep_reed/note/phrase/listen1/README.txt); `scripts/woodwind/oboe_shell_phrase.py`

### O-176 A line for every note; a refit that moved the bore changed D4's tone, the holes alone did not
- date: 2026-12-13   instrument: oboe
- hypothesis: after the ear's pass on D4-A4 (O-175), the same recipe gives every note A#3-C6 an in-tune line; what a note lacks in pitch the tube's refit gives. Found on the way: which of the tube's variables may move without touching the tone the user approved.
- family: tuning and design; what the ear said; reed volume and channel
- depth: shell (deep) reed (played, 8 substeps, accent starts; fine maps 11 lip forces x 11-21 breaths per note, 2-7 kPa, G5 up to 10 kPa; one tongued run a cell)
- method: `oboe_shell_note.py grid` on every note (`n4` on `dn-b2`, `n5` on `dn-d1`, `n6` on `dn-e1`); `oboe_shell_phrase.py`: `bands` (per lip force the first run of whole notes above silence, a cell that died counted as silence), `band_cents` (the pitch at the band's middle, the median over the rows), `retune` (the tube refitted so each mapped note is in tune at its band's middle; the other notes' resonances and every second resonance held; `--free all | holes`), `lines`. The tone: `levels_<note>` soft / medium / loud against the Iowa oboist (O-171's distance).
- result: (1) On `dn-b2` 25 of 27 notes have a line; A#3's band is 17 c sharp (3 knots in tune), G#4's 18 c flat, F#5 -22, A5 -28, A#5 -37; C6 ran off the 7 kPa grid (its pitch moves 12 c per 0.5 kPa). The second register's regions are wide (40-62 of 121 whole notes, no wrong regime). (2) Refitted with all 50 variables free (`dn-d1`: the fit's misses 4.5 c rms): every note has a line of 8.8-14.0 dB, but the bell's and the bore's points moved (up to 0.55 of a variable's half range) to give A5 and A#5 their +25..+30 c, and **D4 came out 8 dB brighter at its 6th-7th harmonics (1.8-2 kHz)**: its distance to the Iowa oboist 5.2 / 4.7 / 4.8 -> 8.1 / 7.7 / 6.2 dB soft / medium / loud; the second register no nearer than today's oboe (8.5 against 7.8 dB). Not heard, discarded. (3) Refitted with the 37 hole variables only (`dn-e1`, from `dn-b2`: misses 4.3 c rms, 6 variables at a bound): D4 is 5.2 / 5.2 / 4.6 dB, the heard tube's. All 27 notes have a line of 8.0-13.9 dB (median 11.9); at the band's middle 26 of 27 within 15 c, rms 6.9 c (A#3 +13: the bell's note, which the holes cannot move; A5 +15, F#4 +15, G#4 -13). (4) The bands' width in breath: A#3-E4 0.25-1.75 kPa, F4-B4 0.5-3.5, C5-C6 1-6. (5) Tone over 27 notes x 3 dynamics on `dn-e1` (80 cells with an Iowa reference): the deep reed 7.9 dB, today's oboe 8.9, the Philharmonia oboist 8.6; nearer than today's in 56 of 80; A#3-C5 8.0 against 9.7, C#5-C6 7.8 against 7.8. Level range in those files: median 10.0 dB (6.7-11.7; today's 5.9; the Iowa oboist's 14.4).
- verdict: verified in the model; `dn-e1` is the tube (design: optimized). **Rule: the bore and the bell are the tone; tune with the holes only**, and check a heard note's harmonics after any refit
- why: D4 is a bell-end note: its harmonics above the 1.3 kHz peak ride on the bell's and the lower bore's resonances, which the free refit moved for the top notes' pitch.
- retry only if: a bell change is wanted for A#3's pitch or the low notes' octave resonance: then with the ear on D4 again
- invalidated later?: no
- links: [reports/woodwind/oboe/deep_reed/note/phrase/range1/tone.txt](../../../reports/woodwind/oboe/deep_reed/note/phrase/range1/tone.txt); tubes/dn-d1.json, dn-e1.json; `scripts/woodwind/oboe_shell_phrase.py`

### O-177 The whole range in phrases on one reed: the first register holds, the break has three faults
- date: 2026-12-13   instrument: oboe
- hypothesis: one reed, one tube and a practised line per note carry phrases over the whole range; the risks named in O-175 (the low notes' narrow band, the break, re-attacks) are measured.
- family: what the ear said; players and embouchure; attacks; dynamics
- depth: shell (deep) reed, the run-time reed (one take a phrase; two tongued phrases x 4 draws; the leaps x 2 draws on `dn-d1`)
- method: `oboe_shell_phrase.py listen --tube dn-e1 --map n6 --names low first break second octaves_push two_octaves_push levels:all` (the phrase sets are in the script: chromatic and diatonic scales slurred and tongued at three dynamics, a swell, leaps, an invented tune, the break, octaves, a two-octave arpeggio; every note soft / medium / loud); a new articulation "a": a slur with the tongued note's breath push (50 % over 60 ms), applied to slurs that leap down a fourth or more (`*_push`).
- result: (1) 393 of 403 notes within 15 c and on the note in 49 takes; the first register (A#3-C5: 11 phrases and 15 levels files) 214 of 216. Levels even at medium and loud (1-2 dB inside a phrase). The low notes' narrow band did not lose a slurred note (85 of 85 in the low and chromatic phrases). (2) Tongued low notes can start and die: 3 of 120 tongued notes over four draws of two phrases, all on A#3-C#4 (about 1 in 12 there). (3) The half-hole notes' start: D5 as a phrase's first note has 0.12-0.15 s of unpitched sound and a warble; C#5 and D5 soft take 0.23-0.30 s to settle. (4) Slurs down an octave or more (takes on `dn-d1` and `dn-e1` together): G4 and A4 arriving from the second register died to silence in 5 of 9 without the push and 0 of 9 with it; E4 died in 3 of 3 without it and 3 of 3 with it; D4 held in 2 of 3 without it and 1 of 3 with it. Arrivals that hold pass through a 0.05-0.15 s octave squeak. (5) C6 slurred up from A5 lands unpitched and 3-4 dB loud in 6 of 6; C6 tongued, and slurred from B5, is fine. (6) The tick on descending slurs stands (worst 19-25 dB on the click measure; today's oboe 13-18).
- verdict: verified in the model; the ear pending on `note/phrase/range1/` (the first register is the step to judge; the break and the second register are a first look with these faults)
- why: the low notes are subcritical (silence below, the octave above a band 0.25-1.75 kPa wide): arriving from the second register the reed sits in the low fingering's octave regime, and where that regime ends below the note's band the sound stops.
- retry only if: n/a (next: a practised path for the downward leap and for the half-hole notes' start; the tongued low notes' accent)
- invalidated later?: no
- links: [reports/woodwind/oboe/deep_reed/note/phrase/range1/README.txt](../../../reports/woodwind/oboe/deep_reed/note/phrase/range1/README.txt); note/phrase/draws_tongued/; `scripts/woodwind/oboe_shell_phrase.py`


### O-178 The low register's arrivals: where a note catches, the knot's place, the fingers before the tongue
- date: 2026-12-13/14   instrument: oboe
- hypothesis: O-177's faults (tongued low notes that start and die, slurs down an octave or more that die, C6 from A5) are the player's: each has a gesture that lands it, to be found by counting over draws.
- family: players and embouchure; attacks; what the ear said (pending)
- depth: shell (deep) reed, the run-time reed; tube `dn-e1`, maps `n6`; short takes (two to eight notes), 2-6 draws a cell, about 2 300 takes
- method: `scripts/woodwind/oboe_shell_gesture.py` (new): `tongue` (a low note tongued between other notes or repeated, the accent's and the tongue's options), `arrive` (a slur from a held note to each cell of lip force x breath of the next: what holds), `slur` (a pair of notes with a gesture). An arrival's options live in the phrase player (`oboe_shell_phrase.spec`): a landing place (a dynamic, a cell, the band's top), its hold and glide, the accent's size / hold / length, the slur's move time and lead, the tongue's timing against the fingers, its force, a brush of the tongue inside a slur, a breath dip. A note "holds" when its last 0.15 s are on the note; "speaks" from the first 50 ms in a row on it.
- result: (1) **The tongued low notes.** The starts that fail begin 15-25 dB weak and fade over 0.1-0.2 s (the reed never reaches its full swing). The accent as it is (the breath x 1.5 let down over 60 ms) is near the best of what the tongue and the breath can do: 46 of 48 starts on A#3-C#4 between other notes; accent 0.25: 17; 0.8: 44; held 60 ms: 44 (its failures an octave first); 0.25 over 150 ms: 37; the tongue 20 ms late: 37; landing on the loud knot: 24; landing at the band's top with no accent 11, accent 0.25 29, accent 0.5 43; the touch x 1.5: 46, x 0.625: 41; the tongue off in 2 ms: 47; the fingers first: 42 and 45. Repeated notes, six draws: 102 of 108, all six failures C#4's third note, one per draw. **C#4's knot sat on the lower cell of a band two cells (0.25-0.5 kPa) wide, one cell from silence** (the line's rule took the lower of two middle cells). At the band's true middle (0.125 kPa more breath): 107 of 108 (C#4 36 of 36). `oboe_shell_phrase.KNOT = "middle"` (a band of an even number of cells: between its two middle cells, level and cents averaged); the two tongued phrases of O-177 x four draws land 120 of 120 notes (117 of 120). (2) **Where a slur from the octave catches.** `arrive` E5 -> E4 and D5 -> D4 (6 lip forces x 11 breaths at 0.5 kPa): the note holds in one strip, the top of its band just under the octave's take-over (E4 at 2.4 N / 4.5 kPa, 2.2 / 5.5, 2.0 / 6.0; D4 at 2.6 / 3.5, 2.4 / 4.5, 2.2 / 5.0, 2.0 / 6.0); the band's middle, where the line's knots are, falls silent; above it the octave stays. (3) **No one gesture.** Eight pairs x three draws: plain 13 of 24; landing at the band's top, held 0.1 s, then to the knot 21; 0.25 kPa under it 16, over it 18; the top with a 25 % push 21; the top with no hold, a 0.1 s glide 20; the move over 0.1 s 16, 0.15 s 20; the move after the fingers 18, 15; a brush of the tongue with a push 18. What holds differs by pair: E5 -> E4 the top (3 of 3 in 20-30 ms), G5 -> G4 the slow move, A5 -> E4 the top with a push. (4) **Practised per note** (A#3-G#4 from the octave, a fifth and an eleventh above; six gestures, two draws; `gesture/practise1/`): from the octave the top's glide holds on all eleven notes (22 of 22); from the other two each note has its own (a push, the glide, the glide with a push, the slow move, plain): `gesture/practice_dn-e1.json`, read by the phrase player (`gesture_of`: a slur down by 5 semitones or more takes the note's arrival, "octave" or "leap"). **Held out** (new draws; intervals of 5, 9, 12, 14, 16, 19 semitones): 167 of 189 at medium, 36 of 44 soft, 38 of 44 loud; the octave arrivals pass through 0.07-0.16 s of the octave on C#4, F4, F#4, G4. (5) **C6.** After a slur from A5 the C6 fingering sounds a steady 664 Hz (a lower regime of that fingering, near E5), at every cell of the arrival map (30 of 30; from B5 28 of 30). A push: 2 of 8 (A5, B5, G5, E5 -> C6, two draws); x 1.8: 3; held 60 ms: 4; a firm lip and a push: 4; a brush of the tongue with the push: 5 (A5 and B5 2 of 2, G5 1 of 2, E5 0 of 2). (6) **A tongued leap fails too.** Sixteen hard pairs x three draws, the arrival fully tongued: 36 of 48 (E5 -> E4 and F#5 -> E4 0 of 3). The player's tongue let go 2 ms after the fingers' time, and a key lands up to about 20 ms after it (its own lateness to 10 ms, 3 ms jitter, 7 ms to close): **with the tongue on from 4 ms before the fingers' time to 20 ms after it, 44 of 48** (E5 -> E4, F#5 -> E4 3 of 3 in 20-30 ms; left: D#5 -> B3, D#5 -> C#4, C#5 -> C#4 once). To 28 ms: 39. A legato tongue (a brush of 0.5-1 x the touch for 12-20 ms with the push): 33-40 of 48; placed 20 ms after the fingers: 35-40. (7) **The band's top is not a place to play.** The low note held at its band's top or 0.125 kPa under it: slurred leaps 23 and 19 of 48 (tongued, fingers first: 44 and 43).
- verdict: partly verified in the model (the knot's place and the fingers-first tongue adopted in the player script; the practised arrivals lift slurred leaps from about half to 88 % and are not robust); the ear pending (O-180's set, `range3/`)
- why: every low note at its knot is subcritical: silence is a stable state there, so an arrival has to put the reed inside the note's basin. From the note's own octave the reed stays in the octave regime and only the band's top catches it; from elsewhere it needs a kick; a tongued start on a tube whose keys are still landing starts in the wrong register. The margins are a cell of the map (0.25 kPa, 7 % of the breath), so the outcome turns on the draw.
- retry only if: n/a for more gestures of these kinds on this reed (the counts above are the ceiling found: 88-92 %); the lever left is the band's width itself (the reed or the tube per note, O-174's correlates) or a player that hears the miss.
- invalidated later?: no
- links: `scripts/woodwind/oboe_shell_gesture.py`; reports/woodwind/oboe/deep_reed/note/gesture/ (tongue1-4, arrive1, arrive2_c6, slur1, slur2, slur_c6, practise1, held1, held1_soft, held1_loud, legato1, legato2, top1: each a README.txt and rows.json); [practice_dn-e1.json](../../../reports/woodwind/oboe/deep_reed/note/gesture/practice_dn-e1.json)

### O-179 The whole range again with the knots at the bands' middle and the practised arrivals
- date: 2026-12-14   instrument: oboe
- hypothesis: O-178's three changes (the knot at the band's middle, the practised arrival for a slurred leap down, the fingers-first tongue for a tongued leap down, a brush of the tongue into C6) carry into phrases without costing the rest.
- family: players and embouchure; attacks; what the ear said (pending)
- depth: shell (deep) reed, the run-time reed; 52 takes, one draw
- method: `oboe_shell_phrase.py listen --tube dn-e1 --map n6 --names low first break second jumps two_octaves_push levels:all --out range2` (the sets of O-177 and five new phrases: sixteen notes of leaps down into the low register slurred, tongued, soft, loud; C6 reached from A5, B5 and G5). `tone3`-style table in range2/tone.txt.
- result: 452 of 460 notes within 15 c and on the note. On O-177's phrases 388 of 389 (O-177: 393 of 403 with `octaves_push`): the tongued low notes, the octave slurs into E4 / D4 and C6 from A5 land; the one miss is C#5 tongued in the break (0.16 s unpitched: the half-hole start, untouched). The new leap phrases 64 of 71: slurred 15 of 16, soft 14 (E4 from E5 silent, B3 from D5 the octave), loud 15, tongued 14 (E4 after A5 and A#3 after A4 dead); C6 holds from A5, B5 and G5 (the G5 after it 0.15 s unpitched). The describer reads an octave squeak of 0.05-0.12 s on the arrivals at E4, F#4, G4, A4, D4, B3. Tone and range as O-177's: 7.9 dB from the Iowa oboist (today's oboe 8.9), nearer in 56 of 80 cells; soft to loud a median 10.0 dB.
- verdict: verified in the model for the first register's steps and the octave slurs; the leaps improved, not solved. The set `range2/` was superseded by `range3/` (O-180) before anyone heard it, and deleted
- why: O-178's.
- retry only if: n/a
- invalidated later?: no
- links: `scripts/woodwind/oboe_shell_phrase.py`; the surviving set is O-180's

### O-180 The half-hole notes' accent, the loud end past the maps' edge, the pad's place; the whole range a third time
- date: 2026-12-14   instrument: oboe
- hypothesis: (a) C#5-D#5's dirty tongued start is the accent's; (b) the dynamic range's missing 3-5 dB is at the loud end: the pad's place (the bassoon's third dial, B-221) or simply looser lips and more breath than the maps reached.
- family: attacks; dynamics; players and embouchure; what the ear said (pending)
- depth: shell (deep) reed; short tongued takes; held-note maps (2 500 runs); 52 phrase takes
- method: `oboe_shell_gesture.py tongue --notes C#5 D5 D#5 --ctx rep C5,E5,B4,A4` (eight variants, two draws; `gesture/half1/`). `oboe_shell_note.py grid` on D4, A4, E5 with the pad at 3.5-11.5 and 5-13 mm (maps `pad3.5`, `pad5`). Maps `n7`: `n6` plus lip forces 1.7-1.9 N over each note's breaths (to 8.5 kPa on A#3-F4, to 10 kPa above) and breaths 7.5-10 kPa at 2.0-2.5 N on F#4-F#5 (provisional: model knowledge, Fuks & Sundberg 1996: oboists blow about 3-12 kPa, more with pitch and loudness). The line's cap `RANGE_DB` 14 -> 18 dB; `FORCE_GAP_N`. `oboe_shell_phrase.py listen --tube dn-e1 --map n7 --names low first break second jumps levels:all --out range3`.
- result: (1) **The half-hole notes.** With the accent at 0.25 all 60 tongued starts hold and speak in 30-50 ms; the setup's 0.5: 53 (C#5 15 of 20); 0.8: 49; held 60 ms: 44; the tongue 20 ms late: 32; the fingers first: 50; the touch x 0.625: 56. The table's "accent" (C#5, D5, D#5: 0.25). In `range3` the break's tongued phrase lands 14 of 14 (C#5's 0.16 s of dirt gone); D5 as a phrase's first note still has 0.09 s unpitched and a warble, and C#5 / D5 soft from silence take 0.24-0.28 s. (2) **The pad's place** gives little here: D4's loudest whole in-tune note -10 dB with the pad from 2 mm, -9 dB from 3.5 mm, -7 to -9 dB from 5 mm; A4 -12, -11, -10 dB; and the bands break up (note, octave, note along the breath). Not adopted. (3) **The loud end was the maps' edge.** C#5-F#5's lines ended at the last breath mapped (7 kPa) and every line at 2.0 N. On `n7` the loud ends rise 2-3.5 dB on most notes (D4 -10.3 -> -8.1 dB at 1.7 N / 7 kPa; A4 -12.1 -> -8.5; C#5 -7.8 -> -4.8); the lines are a median 15.4 dB (10.5-18.0; on `n6` 11.9); the loud ends are 10-14 c flat on 21 of 27 notes. A#5's line stepped from 2.3 to 1.7 N with no knot between and played 106 c flat there: a line no longer crosses a gap in lip force wider than 0.35 N. (4) **`range3`:** 427 of 447 notes within 15 c and on the note; 12 of the 20 misses are pitch alone at 15-18 c (F#4 sharp at soft and medium, B4 / C5 / G5 flat at the loud end), 8 are notes that died or squeaked after a leap (O-178's fault: the tongued leaps 14 of 16, soft 13, loud B3 and E4 through 0.11-0.14 s of the octave, F#4 in the octaves). Soft to loud in the levels files a median 12.9 dB (8.9-14.9; O-179's 10.0; today's oboe 5.9; the Iowa oboist 14.4). Tone 8.0 dB from the Iowa oboist (today's 8.9), nearer in 54 of 80 cells.
- verdict: verified in the model; the ear pending on `note/phrase/range3/` (the louder loud note's tone and pitch are the questions)
- why: the half-hole notes over-blow at the accent the low notes need; the loud end is the loosest lip with the most breath, which the first maps did not reach.
- retry only if: n/a (the pad's place again only with the bands' break-up understood)
- invalidated later?: no
- links: [reports/woodwind/oboe/deep_reed/note/phrase/range3/README.txt](../../../reports/woodwind/oboe/deep_reed/note/phrase/range3/README.txt); note/gesture/half1/; note/<note>/n7.json, pad3.5.json, pad5.json

### O-181 K. 314 on the per-note player: D6's fingering, stops and rests, the dynamic inside a note, vibrato; six takes for the ear
- date: 2026-12-14   instrument: oboe
- hypothesis: (the user: "can we render the mozart passages again with a plate reverb, vibrato, and the same swells and dynamics as how the original ones we're created?") the per-note player (O-172 to O-180) plays the three passages today's oboe plays, with the same played notes and dynamic shapes.
- family: players and searches; dynamics; vibrato; attacks; what the ear said (pending)
- depth: shell (deep) reed, the run-time lip; held-note maps (1 379 runs for D6); 168 short takes; 7 + 4 long takes
- method: `scripts/woodwind/oboe_shell_k314.py` (new): `oboe_mozart_k314.perform` and `shapes` (the notes, lengths, trills, graces, the phrase arc, hairpins and messa di voce of today's takes) as the phrase player's items. `oboe_shell_phrase.spec` extended (the 63 existing phrases' tracks identical before and after): `sound_s` (the tongue stops the note; the next note's fingers 20 ms before its tongue lets go; a silence over 0.25 s lets the breath down), `shape` (the dynamic inside a note along its line, a point every 40 ms), `vib`. The velocity as the dynamic: the share of today's oboe's own soft-to-loud range that the velocity has there (OBOE_DYNAMICS_PLAN.md "Where the dB lie": 0.3 -> ~0.7, 0.6 -> ~0.93; one exponential, tau 0.235), x 0.8 (today's 12-14 dB kept in dB on the deep reed's 15.4 dB scale; the loudest 3 dB left out). Vibrato (`oboe_shell_live.take`: breath and lip force pulsed in phase, each cycle's period drawn, 5.4 Hz, sd 15 %: Remley 1996 Tables 13-14) sized per note from its map's slopes at the point played, toward Remley's 27.3-38.2 c and 2.02-3.22 dB peak to trough: the breath at most +-12 % and 0.4 of the way to the band's edge, the lip at most +-0.1 N. D6: `oboe_shell_note.py grid` with the main oboe's fingering ("023|-2- C", half-hole), with the pad at 4-12 and 6-14 mm and the lips at 7 mm, then eight fingerings x 40 cells (a scratch script patching the tube's chart), then the map `n7` of the one that speaks. Bar 42's C6 (a slur up an octave from a 70 ms grace): `oboe_shell_gesture.py slur` C5 / B5 / A5 / G5 / E5 -> C6 x six tongue gestures x 4 draws (`gesture/slur_c6b/`), then the bar's own context (two staccato 16ths, the grace, the C6) x eight gestures x 6 draws.
- result: (1) **D6.** Half-holed it sounds a G5 (780 Hz, the fingering's lower regime) at every embouchure of the heard setup (256 cells); it is a D6 only with the pad 2-4 mm further back, in a strip one or two cells wide under the reed's pinch (15-25 whole notes of 99). With the first finger lifted ("-23|-2- C": L2 L3 R2 C) it has a band like the other notes' on the heard setup: 83 whole notes of 209, a line of 8 knots, -26.3 to -11.4 dB (the other seven fingerings: 0-7 whole notes, the best of them 34-85 c sharp). The tube `dn-e1` carries it (`fingerings` in its JSON, read by `oboe_shell_play.geo_of`). (2) **C6 after a grace.** From a settled note the practised brush lands 20 of 20 (as does a tongue stroke); in bar 42's context the brush 4 of 6 (stronger or longer brushes 3-5 of 6), a light tongue stroke 12 of 12 (it speaks in 30-40 ms), the same stroke at accent 0.25 1 of 6. Rule in the table: a slur up into C6 from a note under 0.1 s is tongued lightly (`up_short_s`). (3) **Six takes** (each passage twice), notes of 0.12 s and longer on pitch (15 c, 0.8 of the frames): bars 39-47 25 and 24 of 32, bars 32-47 32 and 35 of 40, bars 82-90 31 and 32 of 34: 179 of 212; of the 452 shorter notes 451 have a frame on the note. **Every miss is pitch or a short note's share; no held note is lost** (the first render, before the rule of (2), lost bar 42's C6: the user heard it at "about 7 seconds"). The misses: the tongued 16ths E4, F4, D4 of bars 44-46 read 17-28 c flat (a scoop: -13 c at the release, -35 c 50 ms in, on pitch after ~90 ms; today's oboe starts +24 c and is on pitch in 30 ms), bar 88's A4 -44 c (to -63 c), bar 40's E5 +15 c, three notes of 0.12-0.17 s under 0.8 of their frames. (4) **The swells.** The held C6 of bars 33-36: -24.6 to -18.0 dB (6.6 dB; today's take 5.4), its pitch +9 to -13 c along it. The sounding frames' 5-95 % level range, deep reed / today's oboe: 28.5 / 29.5, 24.3 / 24.9, 24.7 / 27.8 dB. Bands re the total (bars 32-47): 2-3 kHz -9.4 / -16.0, 8-16 kHz -29.3 / -38.6, 1-1.5 kHz -3.1 / -2.2 dB. (5) **Vibrato as played** (2 sqrt 2 x the rms about the trend): long notes G4 22 c / 0.8 dB, C5 25 / 1.7, E5 29 / 0.6, G5 16 / 1.3, C6 31 / 1.6; in the passages C6 35 c / 2.1 dB, E5 21 / 1.2, G5 7 / 1.7 (Remley's players 27-38 c, 2.0-3.2 dB; today's take's C6 36-42 c). The pitch is near the players', the level under them: at a fixed lip the level answers the breath 0.5-1.5 dB per kPa, and the lip that raises the pitch lowers the level. The describer reads the C6's vibrato as "warble". A 16.7 s passage takes ~660 s, the 30.5 s one ~1 120 s.
- verdict: verified in the model as played notes (one or two draws a passage); heard since and adopted (O-182; the takes are now `reports/woodwind/mozart_k314/k314_b*`). The dynamic's map, the vibrato's sizes and D6's fingering are design choices, unheard
- why: the half-hole's small vent leaves the fingering's lower resonance (819 Hz passive) the stronger one for this reed; a grace has not settled when the slur leaves it, and a slur into C6 from an unsettled reed falls into C6's lower regime (O-178), which a start from the tongue does not.
- retry only if: n/a
- invalidated later?: no
- links: [reports/woodwind/oboe/deep_reed/mozart/README.txt](../../../reports/woodwind/oboe/deep_reed/mozart/README.txt); [scripts/woodwind/oboe_shell_k314.py](../../../scripts/woodwind/oboe_shell_k314.py); note/D6/ (n7.json, halfhole_n7.json, halfhole_pads.json); note/gesture/slur_c6b/; O-169 (the first pass, another tube and player, falsified by ear)

### O-182 The deep reed becomes the oboe: the user's verdict on K. 314, what replacing consists of, the third octave's pilot
- date: 2026-12-14   instrument: oboe
- hypothesis: (the user on O-181's takes, bar 42's C6 repaired: "ya, this is sounding really good, it's now better than the original oboe. let's do what we need to and replace the original oboe") the deep reed with its per-note player can stand as the project's oboe.
- family: what the ear said; players and searches
- depth: shell (deep) reed, the run-time lip; a pilot of 70 cells a note on four third-octave notes (280 runs); no engine change
- method: (1) `scripts/woodwind/oboe_mozart_k314.py`'s `main` hands over to `oboe_shell_k314.py`, which writes to `reports/woodwind/mozart_k314/` (`k314_b<bars>[_take2][_plate].wav`, `long_notes_vibrato`, `performance*.json`, `screen_*.txt`, `rows_*.json`); the lumped renderer stays as `main_lumped()` (other studies import the score and its shapes). The earlier oboe's takes in that folder, O-169's `_deep` take and the `_today` copies are deleted (the project's rule: a fix heard as better is the default, the worse renders go). (2) `oboe_shell_phrase.py`'s defaults are the heard tube and maps (`TUBE`, `MAP` = `dn-e1`, `n7`). (3) `tests/woodwind/test_oboe_deep.py`: six tests without a simulation (a line for all 27 notes and D6, D6's fingering on the tube, the velocity's map, the three passages build ordered tracks, bar 42's C6 tongued and a C6 slurred from a settled note below brushed, a phrase with a stop, a rest and a shape). (4) The third octave, a pilot: C#6, D#6, E6, F6 on the chart's fingerings, 70 cells each (lip force x breath) on the heard setup, `oboe_shell_note.py` (`note/<note>/third_pilot.json`).
- result: (1) **The verdict** is on K. 314's three passages through the plate (six takes; no held note lost, 179 of 212 notes of 0.12 s and longer within 15 c). (2) **The third octave is not there:** C#6 22 whole notes of 70 (-28 to +74 c, 5 within 15 c, -29.6 to -10.7 dB), E6 6 (3 within 15 c, -14.6 to -7.5 dB), F6 1, D#6 0. The oboe's range is A#3-D6 (the earlier oboe played to F6). (3) **What the oboe is now:** one shell reed with the viscous lip pad (2-10 mm at 3.5e4 Pa s/m, 0.05 cm³ at the reed's top, 8 substeps), the tube `dn-e1` (the designed oboe's bore and bell, its tone holes moved; D6 with the first finger lifted), per note a practised line of lip force and breath (the maps `n7`), the practised arrivals (`note/gesture/practice_dn-e1.json`), stops, rests, the dynamic inside a note and vibrato (O-181). (4) **What it is not yet:** a part of the `tutti` package (the player is `scripts/woodwind/oboe_shell_*.py` on the bassoon's run-time reed, `bassoon_lip_live.LiveReed`; its data is under `reports/woodwind/oboe/deep_reed/`); fast (a passage costs ~40 x its length on one core); robust on leaps down into the low register (about 9 in 10, O-178). `oboe_design.main_oboe()`, `config/woodwind/oboe.json` and `tutti/woodwind/oboe.py` are unchanged: the earlier (lumped) oboe, whose tube design, fingering chart and fingers the deep reed's oboe uses and which the earlier studies and audits still play. (5) **The merge to main (daf30b0) changed nothing in the oboe:** a reference phrase (`oboe_shell_phrase.py listen --names mixed`, 9 notes, 8 on pitch) rendered before the merge and again after it on main's rebuilt engines is identical sample for sample (199 200 samples; the two renders were not kept). `tests/woodwind/test_shell_rust.py` passes 23 of 23 on main at the default BLAS threads; with `OPENBLAS_NUM_THREADS=1` two cases miss its round-off tolerance (1.10e-9 against 1e-9: the Python reference's sums, not the merge).
- verdict: adopted by ear (K. 314; `note/phrase/range3/` has no verdict of its own)
- why: n/a (an ear verdict). The third octave: C#6's chart fingering has a band but most of it sharp; D#6-F6's fingerings sound other regimes on this reed, as D6's half-holed one did (O-181).
- retry only if: n/a. The third octave: a map for C#6 (it has a band); other fingerings, or a reed for that range (the user allows a reed per range), for D#6-F6
- invalidated later?: no
- links: [reports/woodwind/mozart_k314/README.md](../../../reports/woodwind/mozart_k314/README.md); [scripts/woodwind/oboe_shell_k314.py](../../../scripts/woodwind/oboe_shell_k314.py); [scripts/woodwind/oboe_shell_phrase.py](../../../scripts/woodwind/oboe_shell_phrase.py); [tests/woodwind/test_oboe_deep.py](../../../tests/woodwind/test_oboe_deep.py); note/Cs6, Ds6, E6, F6 (third_pilot.json); O-181



### O-183 The oboe toward every side against TU Berlin's: the holes and its own bell as two room sources
- date: 2026-12-15   instrument: oboe
- hypothesis: The clarinet's SO2b method (docs/rooms/SECOND_ORDER_PLAN.md: the holes about their mean place and the bell at its mouth through its own BEM pattern, each at order 2) carries over to the deep-reed oboe and moves its pattern toward TU Berlin's Oboe_modern, as it did the clarinet's.
- family: the passive path (radiation, directivity)
- depth: passive (the radiation from the take's flows); the adopted player and reed unchanged
- method: `scripts/woodwind/oboe_directivity.py --jobs 5` (54 takes, 878 s): every note A#3-C6 alone, tongued, 1.2 s, dynamic 0.1 / 0.95 as pp / ff, on tube `dn-e1` with maps `n7`; `shell_rust.simulate` wrapped to return its sources; the oboe's bell by `tutti.brass.bell` (cut at r 9 mm, 100 mm in; a 4 mm wall, provisional); the clarinet's analysis (`clarinet_directivity.py`).
- result: all 54 notes whole (three 15-18 c off). At 2.5-8 kHz (loudest over the mean / quietest tenth under it, dB; r with TU Berlin): TU Berlin 10.8 / 17.5 (pp), 9.5 / 16.1 (ff); today's monopole line 3.4 / 1.9-2.0, r 0.17-0.21; the two sources 6.1 / 8.5, r 0.44 (pp) and 6.1 / 8.2, r 0.38 (ff), against a ceiling for any pattern symmetric about the bell of 0.52 / 0.48. Abeam over the mean: TU Berlin -3.2 / -2.6 dB, ours -4.0 / -3.9, the line -0.3. Under 2 kHz nothing moves (r 0.18-0.20). 74-77 % of TU Berlin's quietest tenth above 2.5 kHz lies behind the player. The bell's BEM against O-031's reciprocity: abeam -4.7 (O-031 -2) dB at 4-8 kHz, -10.9 (-11) at 8-16 kHz.
- verdict: verified as a direction (r and the abeam level near TU Berlin's); the spread 4-9 dB short (order 2's limit, the player's body)
- why: the bell carries 88-89 % of the power above 2.5 kHz and beams; the body is not in the model
- retry only if: the player's body is modelled (SECOND_ORDER_PLAN.md option C, the user's call)
- invalidated later?: no
- links: [reports/woodwind/oboe/directivity/README.md](../../../reports/woodwind/oboe/directivity/README.md); [docs/rooms/SECOND_ORDER_PLAN.md](../../rooms/SECOND_ORDER_PLAN.md) "SO2b's outcome"; O-031

## The bassoon (B-0xx: B1 to the deep reed's V2, accc25d; B-1xx: from the human-pp handoff, 540b66a, on)

### B-001 B1: the key-to-hole map inferred from Petersen's measured impedances
- date: 2026-12-06   instrument: bassoon
- hypothesis: Petersen 2021's measured impedance peaks for 20 fingerings plus his Fig. 7 hole states identify which keys vent which holes (no key-to-hole table is published).
- family: tuning / design (bore, hole, fingering fits)
- depth: passive
- method: `scripts/woodwind/digitize_petersen_2021.py` (Fig. 2 peaks for 20 fingerings, Fig. 7's 32 holes and states in Bb1 / Bb2 / F3, Table II; provenance sidecar); map in `tutti/woodwind/bassoon.py`.
- result: "low C# 2000 mm, Eb 1743, F 1321 (clear); the Bb thumb also vents 1416 / 1426 (inferred: the only key pressed in Bb2 and in neither Bb1 nor F3); F# (1388 / 1392), G# (1252 / 1273) and the C# thumb hole not separable (provisional)" (BASSOON_PLAN.md Status, 2026-12-06 B0-B1).
- verdict: adopted (default; partly provisional)
- why: measured peaks shift where a hole opens.
- retry only if: Petersen / H.-Turcotte's measured Heckel geometry arrives (decision 1(b), 6(c)).
- invalidated later?: no.
- links: [docs/woodwind/BASSOON_PLAN.md](../../../docs/woodwind/BASSOON_PLAN.md) (Status); [scripts/woodwind/digitize_petersen_2021.py](../../../scripts/woodwind/digitize_petersen_2021.py); [tutti/woodwind/bassoon.py](../../../tutti/woodwind/bassoon.py); commit 6717426

### B-002 B1: the provisional Heckel bore fitted to Petersen's peaks
- date: 2026-12-06   instrument: bassoon
- hypothesis: a provisional bore through Petersen's 10 anchors and Grothe's bocal, fitted (holes, Table II chimneys +-30 %, bocal / wing-top / long-joint / bell radii) to the measured peaks under 480 Hz, plays in tune.
- family: tuning / design
- depth: passive
- method: `tutti/woodwind/bassoon_design.py` least squares on `bore_impedance.input_impedance` (oboe_design's impedance made general, equal to it to 1e-12) -> `config/woodwind/bassoon.json`; 95 peaks; a second round with more freedom.
- result: "**72 c rms -> 46 c** over 95 peaks. Bb1-G#2, B2, C3: 13-38 c. **Stuck at 75-100 c: A2, A#2, D3, D#3, F3**, with the wrong inharmonicity (e.g. D#3's 2nd peak at 1.91 x f1 measured, 2.14 x in the model): a second round with more freedom moved them little, so it is the hole model or the map, not the sizes" (BASSOON_PLAN.md Status 2026-12-06). B3: "Petersen's upper first-register peaks sit 100-180 c above their notes at the bocal (B2 +119 ... F3 +184). Grothe's measured F3 peaks at ~172 Hz against Petersen's 194 Hz (another German bassoon, 212 c apart). That questions the targets of the top rows" (b3/README.md "What the checks say").
- verdict: adopted (default; the user chose 6(a), go on with this tube)
- why: the hole model or the map (B1's own reading); later the stuck notes reappear on every reed (reed_lab/README.md "The retune": "A2, D3, D#3 and F3 are among B1's stuck fingerings").
- retry only if: distributed oblique chimneys in `bore_impedance` (decision 6(b), never run) or measured geometry (6(c)); or the top rows' targets are re-examined (Grothe's F3 vs Petersen's F3, 212 c apart).
- invalidated later?: no; its residual (second peak 40-90 c flatter than Petersen's from A#2 up) is blamed for the wall's octaves (reed_lab/README.md "The wall, behaving").
- links: [tutti/woodwind/bassoon_design.py](../../../tutti/woodwind/bassoon_design.py); [config/woodwind/bassoon.json](../../../config/woodwind/bassoon.json); [tutti/woodwind/bore_impedance.py](../../../tutti/woodwind/bore_impedance.py); [docs/woodwind/BASSOON_PLAN.md](../../../docs/woodwind/BASSOON_PLAN.md) decision 6; commit 6717426

### B-003 B2: Grothe's reed, quasi-static
- date: 2026-12-06   instrument: bassoon
- hypothesis: Grothe's opening law S = S0 (1 - dp/pM)^1.47 with plain Bernoulli (no recovery) reproduces his Table 3.2.
- family: the flow law, film, leak, Bernoulli; reed closing / contact
- depth: lumped reed
- method: `tutti/woodwind/bassoon_reed.py` (S0 8.44 mm^2, pM 9.5 kPa, gamma 1.47, Fig. 4.13 (c); lips from Tables 4.1-4.2 at 10.75 mm, resonance from Grothe 2012 Fig. 4 by eye 1.76-1.84 kHz, Q ~5.6); `scripts/woodwind/bassoon_reed_check.py static`; equal to `double_reed.simulate` at gamma 1 to 1e-9 (test).
- result: "Saturation pressure 2.41 kPa / 2.4 kPa; Maximum flow 0.348 l/s / 0.35 l/s. Both follow from the opening law alone" (reed/README.md "Quasi-static").
- verdict: verified (but largely self-consistent: the law is fitted to the same reed's data)
- why: the law is Grothe's.
- retry only if: n/a.
- invalidated later?: partly re-read: the Fig. 4.13-4.16 law and Table 3.2's compliance are the reed **under his artificial lip** (deep_reed/README.md "A correction: D1-D2's targets were the lipped reed").
- links: [reports/woodwind/bassoon/reed/README.md](../../../reports/woodwind/bassoon/reed/README.md); [tutti/woodwind/bassoon_reed.py](../../../tutti/woodwind/bassoon_reed.py); [scripts/woodwind/bassoon_reed_check.py](../../../scripts/woodwind/bassoon_reed_check.py)

### B-004 B2: the closing is gradual
- date: 2026-12-06   instrument: bassoon
- hypothesis: with no recovery fold the bassoon reed doesn't snap (the oboe's fault).
- family: reed closing / contact / seam / slit geometry
- depth: lumped reed
- method: the cone runs at 4 and 7 kPa (`bassoon_reed_check.py cone`).
- result: "the bare reed closes from half open to shut in about 0.25 ms and reopens in 0.25-0.32 ms. That is gradual, not the oboe's snap, because there is no recovery fold in the flow law" (reed/README.md "The closing").
- verdict: verified later against Ishibashi 1985 (B-023)
- why: no recovery fold.
- retry only if: n/a.
- invalidated later?: no.
- links: [reports/woodwind/bassoon/reed/README.md](../../../reports/woodwind/bassoon/reed/README.md)

### B-005 B2: the reed on Shimizu's cone
- date: 2026-12-06   instrument: bassoon
- hypothesis: the reed on Shimizu 1989's 2520 mm cone gives his regimes (Bb1 from 2.1 kPa, wolf 3.9-5.3, Bb2 at 7.6 / back at 7.2 kPa).
- family: reed closing; embouchure
- depth: lumped reed
- method: `bassoon_reed_check.py cone`, `cone --lip N` (bare, 1-4 N), P ramped 0 -> 9.5 kPa over 8 s and back; harmonic-grid f0 with pulse count.
- result: "**Right:** the regimes come in Shimizu's order with hysteresis (bare reed and 1 N). The closed share sits in Grothe's measured 0.1-0.45 ... **Off:** The threshold is 3-4 kPa against 2.1 kPa. Bb1 is 45-70 c sharp against +30 c. The octave falls back too late (2-3 kPa against 7.2 kPa). There is no wolf region. Tighter lips start the third mode (the twelfth) instead of Bb1" (reed/README.md "Shimizu's cone"). "His reed and lips aren't Grothe's, so this is a check of order and size, not a fit."
- verdict: inconclusive (order right, sizes off)
- why: "the cone's impedance peaks rise 5-8 dB above the first (passive check), so Bb1 needs the modes' cooperation".
- retry only if: record gives none; (proposed) after a reed change that moves the onset (e.g. a lagging response), re-run the cone as a cheap onset check against Shimizu's 2.1 kPa threshold.
- invalidated later?: no.
- links: [reports/woodwind/bassoon/reed/README.md](../../../reports/woodwind/bassoon/reed/README.md); `reports/woodwind/bassoon/reed/cone*.json`

### B-006 B3 first pass: Grothe's mean lips on the tube
- date: 2026-12-06   instrument: bassoon
- hypothesis: Grothe 2015's lip forces at his means, Bn1's breath, play the 60 notes (Bb1-F3 x pp/mf/ff).
- family: embouchure; players and searches
- depth: lumped reed
- method: `scripts/woodwind/bassoon_b3.py play`; Grothe 2015 Figs. 3-4 and thesis Figs. 5.28 / 2.14 digitized from vectors (`digitize_grothe_2015.py`, `digitize_grothe_2014.py`); judged whole-note (four windows from 0.5 s); counts in Grothe's ranges (closed share, prms, flow).
- result: `first` "31" whole, "65" rms c re A440, "61" re musicians' tendency, "23 / 27 / 21" in range (b3/README.md "Runs").
- verdict: superseded (by paired lips, B-007)
- why: lips at the means don't follow the player's pairing.
- retry only if: n/a.
- invalidated later?: no.
- links: [reports/woodwind/bassoon/b3/README.md](../../../reports/woodwind/bassoon/b3/README.md) "Runs"; [reports/woodwind/bassoon/b3/first.json](../../../reports/woodwind/bassoon/b3/first.json); commit b95e77c

### B-007 B3: the paired lips (pp at the largest in-tune force)
- date: 2026-12-06   instrument: bassoon
- hypothesis: Grothe's own pairing (thesis Fig. 5.27: pp at F_l,max, ff at F_l,min) is the lip law's measured direction.
- family: embouchure
- depth: lumped reed
- method: `bassoon_b3.py --lips paired`.
- result: `paired` "40" whole, "60" rms c re A440; "B1-F#2 at every dynamic, ff flow 2.0-2.7e-4 (his 2.2e-4). Still sharp low: B1-F#2 +9..+69 c re A440" (BASSOON_PLAN.md Status; b3/README.md "Runs").
- verdict: adopted (user's decision 8(a); default)
- why: the lip loosens as the breath rises to hold the pitch.
- retry only if: n/a.
- invalidated later?: no.
- links: [reports/woodwind/bassoon/b3/README.md](../../../reports/woodwind/bassoon/b3/README.md); [reports/woodwind/bassoon/b3/paired.json](../../../reports/woodwind/bassoon/b3/paired.json)

### B-008 B3: the reed's missing volume (the Veq lump to 1.9 cm^3)
- date: 2026-12-06   instrument: bassoon
- hypothesis: our reed's equivalent volume (~1.2 cm^3: channel 0.85 + pumping 0.32-0.45) is short of Grothe's 1.9 cm^3; a lump makes it up and fixes pitch and formants.
- family: reed volume and channel
- depth: lumped reed
- method: `paired_veq` probe; `bassoon_reed.with_grothe_veq`.
- result: "44" whole, "49" rms c; low register "-31 to +25" c; formants "550 / 1304 / 2133 / 3100 Hz" (Grothe 540 / 1200 / 1900 / 3100; without 670 / 1427 / 2385 / 3446), centroid "855 Hz" (TinySOL 614, unlumped 1279); "G#2 / F#2 ff go to the octave" (b3/README.md "Runs", "Tone"; BASSOON_PLAN.md Status).
- verdict: adopted (user's decision 8(b1); default)
- why: "the lump's darkening is the lump itself, a compliance at the input damping the resonances above ~500 Hz, as Grothe notes" (b3/README.md "Tone").
- retry only if: the reed changes its own effective volume (a lagging reed: B-052; the shell: B-070).
- invalidated later?: not invalidated, but the two-rate retune (B-052) and the shell (B-065, B-070) both go without it.
- links: [reports/woodwind/bassoon/b3/README.md](../../../reports/woodwind/bassoon/b3/README.md); [tutti/woodwind/bassoon_reed.py](../../../tutti/woodwind/bassoon_reed.py) (`with_grothe_veq`)

### B-009 B3: the blades' Sr x 2
- date: 2026-12-06   instrument: bassoon
- hypothesis: Grothe's stated factor-2 uncertainty on the pumping area Sr supplies the missing volume.
- family: reed volume and channel
- depth: lumped reed
- method: `paired_sr2` probe.
- result: "45" whole, "52" rms c, "the best tendency (50 c rms), A2 and D#3 play, but bright as before"; F1-F4 "680 / 1494 / 2518 / 3540", centroid "1309 Hz" (BASSOON_PLAN.md Status; b3/README.md). As a pp variant: "Sr x 2 | 7/7 | 1.77 | -5.7 | +9.1 / +20.6 / +25.8" (b3/README.md "pp").
- verdict: not adopted (user chose (b1))
- why: "The blades' pumping is frequency-dependent and doesn't do it" (b3/README.md "Tone").
- retry only if: record gives none.
- invalidated later?: no.
- links: [reports/woodwind/bassoon/b3/paired_sr2.json](../../../reports/woodwind/bassoon/b3/paired_sr2.json); b3/README.md

### B-010 B3: the resonant closed chimneys (Petersen's region of rejection)
- date: 2026-12-06   instrument: bassoon
- hypothesis: closed holes' first quarter-wave modes suppress radiation above ~2.2 kHz (Petersen 2021 Secs. V-VI), removing the 4 kHz excess.
- family: the passive path
- depth: passive (on the playing lumped reed)
- method: `simulate(chimneys=True)`, `bassoon_b3.py --chimneys`; Petersen Table II's ten chimney resonances within 3 %; heard by the user beside main.
- result: "The 4 kHz excess went +16.4 -> +1.2 dB, the formants to 527 / 1225 / 1922 / 2860 Hz, the centroid 855 -> 719 Hz." The user: "no chim is better for sure". Negative probes: "Petersen's measured chimney lengths, with chimneys on: worse at 2.5-3.2 kHz"; "Qr halved: no change" (b3/README.md "Second pass").
- verdict: rejected by ear
- why: "Matching the bands didn't make it sound more like a bassoon."
- retry only if: the handoff's "don't revisit them for pp" (BASSOON_PP_HANDOFF.md "Tried"); record gives no condition; (proposed) only as part of a passive-path split above 1.4 kHz, measured not heard, since the reed-to-room check (B-026) shows chimneys act only above 1.4 kHz.
- invalidated later?: no. Note the ear test was at mf, before any pp fix.
- links: [reports/woodwind/bassoon/b3/README.md](../../../reports/woodwind/bassoon/b3/README.md) "Second pass"; [tutti/woodwind/bassoon_reed.py](../../../tutti/woodwind/bassoon_reed.py) (chimneys)

### B-011 B3: G2's flat pitch and its 4 Hz beat
- date: 2026-12-06   instrument: bassoon
- hypothesis: (diagnosis) the user's "mf beats, pp a semitone too high".
- family: tuning / design
- depth: lumped reed
- method: per-note pitch and spectrum (b3).
- result: "pp plays -17 c, mf -80 c and ff -78 c, against TinySOL's +7 ... The lips go 5.1 / 4.2 / 3.3 N"; "G2 mf has a component at 472 Hz that isn't locked to the note: 5 dB under the strongest harmonic and 4 Hz off the 5th, so the level wobbles 5 dB at 4 Hz ... near the hole lattice's ~500 Hz cutoff" (b3/README.md "G2").
- verdict: inconclusive (open; decision 9 lists it)
- why: two oscillations at once near the lattice cutoff.
- retry only if: the tube is refitted (B1's map / chimneys).
- invalidated later?: no.
- links: [reports/woodwind/bassoon/b3/README.md](../../../reports/woodwind/bassoon/b3/README.md) "G2"

### B-012 B3: the mf / ff excess (+5 dB at 1-2.5 kHz): source or tube?
- date: 2026-12-06   instrument: bassoon
- hypothesis: the mf / ff brightness is the reed's waveform or the tube's low damping.
- family: the passive path; reed closing
- depth: lumped reed
- method: reed-pressure waveform measures against Grothe 2015 Table 1; impedance peaks against Fig. 2.14.
- result: "τc 1.6-3.1 ms (his 0.75-2.8); τc/τ 0.11-0.35; pc -3.4..-12.6 kPa; |pc/po| 1.9-6.7; the reed pressure's centroid 330-525 Hz, at the dark end of his 380-1000 Hz"; "above 600 Hz our impedance peaks stand as high as, or lower than, his measured Bb1 / F3 ... Our radiated centroid is 2.06 x the reed pressure's; Grothe's ranges give ~1.5 x" (b3/README.md "The mf / ff excess").
- verdict: inconclusive ("It is not the source ... It is not the tube's damping either")
- why: not found here; points at the reed-to-room path (later B-026).
- retry only if: superseded by B-026.
- invalidated later?: no.
- links: [reports/woodwind/bassoon/b3/README.md](../../../reports/woodwind/bassoon/b3/README.md)

### B-013 B3: pp variants (flow parameter, Qr, Sr)
- date: 2026-12-06   instrument: bassoon
- hypothesis: Grothe's global flow parameter (zeta), the reed's damping or Sr make a soft pp.
- family: the flow law; the reed's own loss; reed volume
- depth: lumped reed
- method: `scripts/woodwind/bassoon_pp_probe.py base flow0.8 ...`, the 7 playable pp notes TinySOL has.
- result: "base | 7/7 | 1.81 | -6.3 dB | +9.9 / +19.1 / +17.6"; "flow 0.8 ... | 7/7 | 1.61 | -7.5 | +9.0 / +14.7 / +14.3"; "Qr x 0.5 | 7/7 | 1.80 | -6.3 | +9.6 / +19.0 / +17.3"; "flow 0.6 (sensitivity, outside his range) | 2/7 | 0.97 | -13.9 | -1.4 / -7.7 / -12.5"; "flow 0.5 | 2/7 | 0.83 | -15.2 | -9.8 / -13.1 / -16.2" (b3/README.md "pp"; columns whole, prms/pm, pp re ff, 1k/2k/4k vs TinySOL pp).
- verdict: falsified (inside Grothe's range); outside it soft but loses the register
- why: "The soft regime and the register's stability are tied, like the G#2-A#2 octaves."
- retry only if: a lead restores the register (BASSOON_PP_HANDOFF.md lead 5: then flow_coef within 0.8-1.2).
- invalidated later?: no.
- links: [reports/woodwind/bassoon/b3/README.md](../../../reports/woodwind/bassoon/b3/README.md) "pp"; [scripts/woodwind/bassoon_pp_probe.py](../../../scripts/woodwind/bassoon_pp_probe.py)

### B-014 B3: the breath ramps (where notes start and stop)
- date: 2026-12-06   instrument: bassoon
- hypothesis: (diagnosis) Bn1's pp lies where the reed can sustain.
- family: breath, vocal tract, player loops
- depth: lumped reed
- method: `bassoon_b3.py ramp` -> `ramps.json` (mean lips, no lump).
- result: "With no tongue, the ramps start every note at 2.4-3.2 kPa. Once sounding, every note holds down to 0.6-0.9 kPa. Bn1's pp is 1.4-1.6 kPa"; "Bb1 at pp / mf stays silent even tongued"; "On a falling ramp it beats at 1.5-2 x pm until it stops at ~1.3 kPa" (b3/README.md "What the checks say", "pp").
- verdict: verified (as a diagnosis: the inverse onset first seen)
- why: "With gamma 1.5 the static instability begins only at dp/pM = 1/(1+2 gamma) = 0.25".
- retry only if: n/a.
- invalidated later?: no.
- links: [reports/woodwind/bassoon/b3/ramps.json](../../../reports/woodwind/bassoon/b3/ramps.json); b3/README.md

### B-015 pp: the target restated (Grothe's reed level, TinySOL's tilt)
- date: 2026-12-06   instrument: bassoon
- hypothesis: the handoff's "prms / pm 1.8 against 1.1" is the pp fault.
- family: measure/tool
- depth: measure/tool
- method: `grothe_2015_fig3_fig4.csv` Fig. 4a vs 3a; `bassoon_pp_probe.py --tilt main`.
- result: "the reed-pressure rms is **1.1-1.3 x the mouth pressure at both his softest and his loudest** (B1 0.87 / 1.19, D2 1.17 / 1.20, F3 1.12 / 1.23)"; pp minus ff "TinySOL radiated | +0.1 | -5.6 | -19.1 | -10.9 | -7.6", "main radiated | -0.6 | -1.4 | -3.2 | -6.4 | -7.5" (500 / 1k / 2k / 4k / 8k); "the reed pressure's centroid is 215 Hz at pp, 232 at ff" (pp/README.md "The target, restated").
- verdict: verified (the real pp / ff difference is the spectrum, not the reed's level re breath)
- why: the artificial mouth's reed follows the breath.
- retry only if: n/a.
- invalidated later?: no. Note: "at both extremes" is Grothe's artificial mouth, not a player (deep_reed/README.md "The onset is inverse").
- links: [reports/woodwind/bassoon/pp/README.md](../../../reports/woodwind/bassoon/pp/README.md)

### B-016 pp lead 1: the tube's wall loss fitted to Grothe Fig. 2.14
- date: 2026-12-06   instrument: bassoon
- hypothesis: the engine's impedance peaks are too sharp; real loss (wood, joints) raises the threshold and shrinks the swing.
- family: the passive path (wall loss)
- depth: passive + lumped reed
- method: `scripts/woodwind/bassoon_wall_fit.py` -> `wall_fit.json` (Bb1's first six peaks + F3's first; boundary layer x 1.17 + a shunt 0.026 Np/m; thermal share (0.438) moved to a node shunt); `bore_impedance.WallLoss`, `bassoon_reed.GROTHE_WALL`, `--wall grothe`; 60-note grid `wall.json`.
- result: Q's "Grothe measured | 8.5 | 12.8 | 18.6 | 24.0 | 29.5 | 32.9 | 11.9"; "engine | 31.7 | 33.2 | 36.6 | 37.4 | 44.5 | 48.0 | 21.7"; "GROTHE_WALL | 10.6 | 14.9 | 19.0 | 21.5 | 27.8 | 31.1 | 10.8"; fit "1.1 dB rms". Played: "whole notes | 44 / 60 | **34 / 60**"; prms/pm "1.55 / 1.58 / 1.82 | **1.26 / 1.44 / 1.60** (Grothe 1.1-1.3)"; "pp re ff (TinySOL -16.6 dB) | -6.3 | -6.0"; "pp 1k / 2k / 4k vs TinySOL | +9.9 / +19.1 / +17.6 | +7.8 / +17.2 / +15.0"; ramps "start at 2.8-3.3 kPa ... stop at ~1.1 kPa ... The onset is still inverse" (pp/README.md "Lead 1").
- verdict: verified (the tube's loss matches the measurement) / not adopted on the instrument (costs 10 whole notes)
- why: on Grothe's lips "the first peak is now damped more than the second" (octaves); pp's spectrum unchanged.
- retry only if: decision 10(c): adopt it and win the register back by a per-note embouchure search around Grothe's lips (~3 CPU-h Python); later hb/README.md (reader D) says the wall "lowers the first peak most ... worse" for the onset order.
- invalidated later?: no. Limit: fitted to peaks under ~400 Hz (corners/README.md "Where the brightness is made").
- links: [reports/woodwind/bassoon/pp/README.md](../../../reports/woodwind/bassoon/pp/README.md) "Lead 1"; [reports/woodwind/bassoon/pp/wall_fit.json](../../../reports/woodwind/bassoon/pp/wall_fit.json); [reports/woodwind/bassoon/b3/wall.json](../../../reports/woodwind/bassoon/b3/wall.json); [scripts/woodwind/bassoon_wall_fit.py](../../../scripts/woodwind/bassoon_wall_fit.py); commit 2a00a9b

### B-017 pp lead 2: the embouchure read at the playing dp
- date: 2026-12-06   instrument: bassoon
- hypothesis: Tables 4.1-4.2 read at the playing dp (not dp 0) lower zeta enough to soften pp.
- family: embouchure
- depth: lumped reed
- method: `embouchure(at_dp_pa=pm - mean p_reed)`.
- result: "ζ falls 3-12 % (B1 pp 1.51 -> 1.44, G2 pp 1.34 -> 1.23, F3 pp 1.30 -> 1.15). That is `flow_coef` 0.9-0.95; softness needed ~0.6. Small. Sourced, so a candidate to combine; not probed alone" (pp/README.md "Lead 2").
- verdict: falsified (too small); never played alone
- why: n/a.
- retry only if: combined with another lever (the report's own note).
- invalidated later?: no.
- links: [reports/woodwind/bassoon/pp/README.md](../../../reports/woodwind/bassoon/pp/README.md) "Lead 2"

### B-018 pp lead 3: the theory, and the lip's damping at pp (Q to 0.65)
- date: 2026-12-06   instrument: bassoon
- hypothesis: DGK 2000's one route to a direct (soft) onset, "a very tight embouchure", is the lip's damping on the reed.
- family: lip damping / lip tissue; the reed's own loss
- depth: lumped reed
- method: read DGK 2000, Kergomard 2016/2019, Guillemain 2004; reed Q at pp only, 7 notes, 5.5 -> 2 / 1 / 0.65 (Gazengel's firmest human lip, q_r 1.54 via Karkar, Vergez & Cochelin 2012), with and without the wall loss.
- result: "base (Q 5.5) | 7/7 | 1.81 | -6.3 | +9.9 / +19.1 / +17.6"; "Q 0.65 | 7/7 | 1.70 | -6.9 | +7.4 / +18.0 / +16.8"; "wall, Q 0.65 | 4/7 | 1.20 | -7.2 | +6.4 / +15.1 / +12.4". "Falsified: even a heavily damped reed leaves pp's 2 kHz where it was" (pp/README.md "Lead 3").
- verdict: falsified
- why: "In this model the 2 kHz energy is not the reed's resonance. It comes from the corners of the cone's Helmholtz-motion waveform, which the flow law makes and the tube shapes."
- retry only if: record gives none; (proposed) not as damping; the later record moves to the lip's mass (B-050, B-069) and a frequency-dependent response (reader D's hb).
- invalidated later?: no. Repeated on all 60 notes in B-032 (knew).
- links: [reports/woodwind/bassoon/pp/README.md](../../../reports/woodwind/bassoon/pp/README.md) "Lead 3"; [docs/woodwind/BASSOON_PP_HANDOFF.md](../../../docs/woodwind/BASSOON_PP_HANDOFF.md)

### B-019 Decision 10 (a): the bassoon's hand of God
- date: 2026-12-06   instrument: bassoon
- hypothesis: forcing the opening implied by TinySOL's pp into our loop tells what the reed must do at pp, and whether the tube and flow law can make a real pp.
- family: magic forces (the hand of God)
- depth: magic
- method: `scripts/woodwind/bassoon_pp_god.py`; five notes with TinySOL pp and ff whole in main (C#2, D2, E2, G2, C#3). 'ratio': TinySOL's pp/ff per harmonic applied to main's ff reed flow with main pp's phases; opening by Bernoulli inverted at Bn1's pp breath; 'abs' (through our flow -> radiated inverse); 'own' (control); 'ratio_tphase'. Then `simulate(forced_area_m2=...)`. Screened with describe.py (G2 up).
- result: implied reed: "closed share | 0.10-0.17 | **0 on every note**"; "opening S / S0 | 0 -> 1.1-1.5 | **0.11-0.14 -> 0.5-0.75** (D2 0.01 -> 1.5)"; prms/pm "0.50-1.31 (median 0.68)". Forced, medians: "main pp (played) | -6.3 | 1.81 | 0.10 | +9.9 / +19.1 / +17.6"; "'own' (control) | -6.5 | 1.82 | 0.14 | +10.2 / +21.3 / +31.3"; "**'ratio'** | **-13.7** | 0.70 | 0 | **+2.7 / +9.1** / +19.7"; "'abs' | -9.6 | 0.96 | 0 | +2.3 / +9.1 / +19.9"; "'ratio_tphase' ... | -13.6 | 0.54 | 0 | +7.3 / +20.5 / +29.9" (columns: pp re main ff (TinySOL -16.6), prms/pm, closed, 1k/2k/4k vs TinySOL pp). Caveats in the same section: "**The control holds below ~3 kHz** ... Above that, the inverted opening's corners ... add +14 dB at 4 kHz. The forced runs' 4-8 kHz bands are not evidence"; "**'ratio' inherits main ff's 4 kHz excess** (+16 dB re TinySOL's ff, the known chimney region). Its 4 kHz says nothing about pp" (pp/README.md "Decision 10 (a)").
- verdict: verified (as a bound: the tube and flow law can make a pp 10-14 dB under ff; the reed's regime is the fault) / adopted as the target motion for later work
- why: "The pp fault is the reed's regime: ours beats at pp, and the real one shouldn't."
- retry only if: n/a; but its 2 kHz +9 and 4 kHz +20 must not be read as pp evidence without the caveats (see section 6, item 3).
- invalidated later?: partly qualified by B-020 (the ratio's spikes, the raised floor) and by the inverse (B-056: "TinySOL has no DC"; at Grothe's mean flow the motion's wide part is 0.19-0.23 pM more closed).
- links: [reports/woodwind/bassoon/pp/README.md](../../../reports/woodwind/bassoon/pp/README.md) "Decision 10 (a)"; [reports/woodwind/bassoon/pp/god.json](../../../reports/woodwind/bassoon/pp/god.json); [scripts/woodwind/bassoon_pp_god.py](../../../scripts/woodwind/bassoon_pp_god.py); commit 2a00a9b

### B-020 The hand of God's harmonics, by ear and by measure
- date: 2026-12-06   instrument: bassoon
- hypothesis: (check) what the user heard as "synthetic" in the forced variants.
- family: magic forces; measure/tool
- depth: magic
- method: `bassoon_pp_god.py --harmonics` -> `harmonics.png`; heard by the user.
- result: the user heard "obvious differences between TinySOL's pp and every forced variant, and in some a 'synthetic quality that no real reed could make'". "TinySOL pp: harmonics above ~1 kHz fall steeply: ~-30 dB at 1 kHz, ~-50 by 2 kHz, gone by 2.5 kHz" vs ours "a plateau at -20..-40 dB out to 5 kHz"; off-harmonic above 2 kHz "**-2..-4 dB** (above 2 kHz pp is mostly breath noise)" vs ours "-21..-49 dB"; wander "1.1-2.7 dB" vs "0.02-0.15 dB"; f0 wander "3-6 c" vs "0.01-0.15 c". "**The synthetic quality is mine, in 'ratio'.** Its target divides by TinySOL ff's harmonics"; "**The band comparisons need a caveat.** Above 2 kHz they compared our harmonics with TinySOL's breath noise. The real pp's harmonic gap is larger than the bands said" (pp/README.md "The harmonics, by ear and by measure").
- verdict: verified (the measure's fault found); the forced variants rejected by ear as sound
- why: dividing by weak ff harmonics spikes the target.
- retry only if: n/a.
- invalidated later?: this caveat applies to every "> 2 kHz re TinySOL" number in the slice (see section 6).
- links: [reports/woodwind/bassoon/pp/README.md](../../../reports/woodwind/bassoon/pp/README.md) "The harmonics"; [reports/woodwind/bassoon/pp/harmonics.png](../../../reports/woodwind/bassoon/pp/harmonics.png)

### B-021 How much high frequency a real bassoon has (`--hf`)
- date: 2026-12-07   instrument: bassoon
- hypothesis: (measure) the real pp / mf / ff energy above 1 / 2 / 4 kHz, against ours.
- family: measure/tool
- depth: measure/tool
- method: `bassoon_pp_probe.py --hf` (~18 min), Bb1-F3, 1 s of sustain, TinySOL and Philharmonia (MP3, to ~5 kHz).
- result: "TinySOL | pp | -26.2 | -43.3 | -52.1 | 0.51"; "| ff | -15.3 | -28.5 | -42.1 | 0.93"; "Philharmonia ... pp | -28.1 | -42.1 | -55.3 | 0.60"; "main (model) | pp | -13.0 | -24.0 | -42.9 | 1.00"; "| ff | -10.5 | -18.6 | -33.7 | 1.00". "From pp to ff the real bassoon gains ~11 dB above 1 kHz, ~13 above 2 kHz and ~11 above 4 kHz. The model gains 2.5 / 5.4 / 9.2"; "The model's pp is brighter than the real ff" (pp/README.md "How much high frequency a real bassoon has").
- verdict: verified (TinySOL and Philharmonia agree within ~2-3 dB)
- why: n/a.
- retry only if: n/a.
- invalidated later?: no.
- links: [reports/woodwind/bassoon/pp/README.md](../../../reports/woodwind/bassoon/pp/README.md); [scripts/woodwind/bassoon_pp_probe.py](../../../scripts/woodwind/bassoon_pp_probe.py)

### B-022 Where the brightness is made in time (`--corners`)
- date: 2026-12-07   instrument: bassoon
- hypothesis: the reed's shut / reopen instants make the brightness.
- family: reed closing / contact; measure/tool
- depth: lumped reed
- method: `bassoon_pp_probe.py --corners` (reads main).
- result: "the windows of +-0.3 ms around the reed's shutting and reopening instants cover 7-20 % of the time, and hold 44-78 % of the reed pressure's energy above 1 kHz (25-51 % of the flow's)" (BASSOON_REED_CORNERS_HANDOFF.md "Why the corners"; commit 2a00a9b).
- verdict: verified (as a measure on our reed); its implication ("the corners are the fault") superseded by B-023
- why: n/a.
- retry only if: n/a.
- invalidated later?: no, but B-023 shows the measured reed has the same corners.
- links: [docs/woodwind/BASSOON_REED_CORNERS_HANDOFF.md](../../../docs/woodwind/BASSOON_REED_CORNERS_HANDOFF.md); [scripts/woodwind/bassoon_pp_probe.py](../../../scripts/woodwind/bassoon_pp_probe.py)

### B-023 The corners against the measured reed (Ishibashi & Idogawa 1985)
- date: 2026-12-07   instrument: bassoon
- hypothesis: a real reed's closing and reopening are rounder than ours (the handoff's premise).
- family: reed closing / contact / seam / slit geometry
- depth: lumped reed
- method: Shimizu 1989 checked (no opening shown); Ishibashi & Idogawa 1985 Figs. 8, 12 digitized (`digitize_ishibashi_1985.py` -> `data/datasheets/ishibashi_1985_fig8_fig12.csv`); `scripts/woodwind/bassoon_corners.py`; G2 edges, C2 / E2 opening spectra; `simulate(probe_x_m=0.035)`. Ishibashi's bassoon is **artificially blown, silicone-rubber lips** (data/datasheets/ishibashi_1985.provenance.yaml).
- result: G2 closing "Ishibashi loud | 0.24-0.26", "soft | 0.42-0.45", "ours pp | 0.37", "mf | 0.33", "ff | 0.26"; reopening "0.14 / 0.60", "0.26" vs "0.24 / 0.18 / 0.16"; "Ours is shut longer: w90 1.1-1.7 ms against 0.6-1.1". Opening spectrum (ours minus Fig. 12, 0.5-1 / 1-2 / 2-3 / 3-4 kHz): "C2 pp / mf / ff | +1 / +2 / +2 | +10 / +16 / +19 | 0 / +7 / +5 | -3 / -1 / +1"; "E2 ... | 0 / 0 / 0 | -2 / +3 / +6 | +2 / +4 / +5 | +5 / +6 / +7". Probe pressure "-4..-13 dB at 0.5-2 kHz, -10..-28 dB at 2-4 kHz. **Our internal pressure is darker than the measured one**" (caveat: their probe tube loses above ~2 kHz). Ishibashi's text: "From soft to loud the waveform's character does not change; the amplitude grows." Their soft is only 3-5 dB under loud (corners/README.md).
- verdict: verified (G2 edges, E2 spectrum match; C2 +10..+19 at 1-2 kHz does not)
- why: "The reed's motion is not where 13-17 dB of excess brightness can hide."
- retry only if: n/a for the lumped reed. (The seam shell repeated it: B-071.)
- invalidated later?: no. Limits: one bassoon, artificial lips, G2 for the edges, C2 / E2 for spectra.
- links: [reports/woodwind/bassoon/corners/README.md](../../../reports/woodwind/bassoon/corners/README.md); [scripts/woodwind/bassoon_corners.py](../../../scripts/woodwind/bassoon_corners.py); [scripts/woodwind/digitize_ishibashi_1985.py](../../../scripts/woodwind/digitize_ishibashi_1985.py); [reports/woodwind/bassoon/corners/run_2026-12-07.txt](../../../reports/woodwind/bassoon/corners/run_2026-12-07.txt); commit 8f33af7

### B-024 Corners probe (a): `smooth_s`, the area's rounding near closure
- date: 2026-12-07   instrument: bassoon
- hypothesis: rounding the area near closure darkens the sound.
- family: reed closing / contact
- depth: lumped reed
- method: `BassoonReed.smooth_s` 0 / 0.1 / 0.4 (the engine's se = s^2 / (s + smooth_s S0)), G2 / C2 / E2.
- result: "| 0 (main) | -13.7 / -13.9 | 3/3 | +10 / -3"; "| 0.1 | -14.7 / -13.6 | 1/3 | +9 / -4"; "| 0.4 | -16.3 / -14.7 | 0/3 | +4 / -10" (radiated > 1 kHz C2 / E2 pp; G2 whole; C2 opening 1-2 / 3-4 kHz vs Ishibashi). "darkens the radiated sound by 0.4-2.6 dB, against the 12-17 dB wanted ... Not adopted" (corners/README.md "Probe (a)").
- verdict: falsified / not adopted
- why: the opening already matches the measured; rounding pushes it under at 3-4 kHz and loses G2.
- retry only if: record gives none.
- invalidated later?: no. Probes (b)-(d) (soft contact, Kergomard's regularized flow, the channel's air mass) were stopped: "They can only move the opening away from the measured one" (BASSOON_PLAN.md decision 11 (c)).
- links: [reports/woodwind/bassoon/corners/README.md](../../../reports/woodwind/bassoon/corners/README.md); [reports/woodwind/bassoon/corners/smooth0.1.json](../../../reports/woodwind/bassoon/corners/smooth0.1.json), smooth0.4.json

### B-025 Corners: "the brightness is made between the reed and the microphone"
- date: 2026-12-07   instrument: bassoon
- hypothesis: the excess brightness is in the passive path from the reed to the room.
- family: the passive path
- depth: lumped reed (comparison)
- method: ours, internal pressure (35 mm) to radiated, against TinySOL radiated vs Ishibashi's internal pressure ("different instruments, a rough bar").
- result: "the radiated spectrum's shape sits **+2..+16 dB above** the internal pressure's from 1 to 4 kHz ... The real radiated sound against the real internal pressure ... sits **-7..-34 dB below** it. At 1-2 kHz, where the probe is still trustworthy, the gap is ~15-25 dB. The excess is in the passive path" (corners/README.md "Where the brightness is made").
- verdict: superseded (by B-026: "where it has been measured, our pipe is right")
- why: the bar compared two instruments and an artificially blown internal pressure with a player's radiated sound.
- retry only if: a measured reed-to-room transfer above 1.4 kHz (none in hand).
- invalidated later?: yes in its conclusion, by reed_to_room/README.md (B-026, B-029); the corners README and BASSOON_PLAN.md decision 11 were not amended.
- links: [reports/woodwind/bassoon/corners/README.md](../../../reports/woodwind/bassoon/corners/README.md) "Where the brightness is made"

### B-026 The reed-to-room transfer against Grothe & Amengual Garí 2019
- date: 2026-12-07   instrument: bassoon
- hypothesis: our pipe's reed-to-room transfer is too bright.
- family: the passive path (radiation, room)
- depth: passive
- method: Grothe & Amengual Garí 2019 Fig. 3 read from vector paths (`digitize_grothe_2019.py` -> `data/datasheets/grothe_2019_fig3.csv`; the digitized curve spans 40.02-1404.17 Hz); ours by a Gaussian flow pulse in place of the reed (`bassoon_reed.simulate(drive_flow_m3s=...)`, `scripts/woodwind/bassoon_reed_to_room.py run`, 16 s); third-octave band shapes (offset removed: receiver distance unknown); variants chim, wall.
- result: Bb1 base (62 ... 1000 Hz bands) "0 | -1 | +1 | -3 | -5 | +1 | 0 | -1 | +1 | +1 | +1 | 0 | +2"; F3 base "-27 | -19 | -16 | -6 | -6 | -3 | +2 | +15 | +6 | +1 | 0 | +3 | 0". "**Bb1 follows the measured peaks one by one** from 100 Hz to 1.4 kHz, including the ~25 dB rise"; "F3's +15 at 315 Hz is our second resonance at 322 Hz against their 357, B1's known F3 fault"; chim and wall "change nothing here" ("their resonances lie above 1.4 kHz"; wall "within 2 dB") (reed_to_room/README.md "The measured transfer").
- verdict: verified, Bb1 from 100 Hz to 1.4 kHz (the band table is quantified to the 1 kHz third-octave band; 1.1-1.4 kHz rests on the peak-for-peak plot `reed_to_room.png`, not committed); F3 only from ~400 Hz up (below 200 Hz the measured curve "likely the chamber's limit"; +15 dB at 315 Hz). **Above 1.4 kHz the path is unmeasured.**
- why: n/a.
- retry only if: a measured transfer above 1.4 kHz is found (none in the cache).
- invalidated later?: no.
- links: [reports/woodwind/bassoon/reed_to_room/README.md](../../../reports/woodwind/bassoon/reed_to_room/README.md); [reports/woodwind/bassoon/reed_to_room/summary.json](../../../reports/woodwind/bassoon/reed_to_room/summary.json); [scripts/woodwind/bassoon_reed_to_room.py](../../../scripts/woodwind/bassoon_reed_to_room.py); [scripts/woodwind/digitize_grothe_2019.py](../../../scripts/woodwind/digitize_grothe_2019.py); commit 8f33af7

### B-027 The input impedance to 2.5 kHz (Grothe 2014 Fig. 2.14)
- date: 2026-12-07   instrument: bassoon
- hypothesis: the bore over-rings above 1 kHz (too little wall loss up there).
- family: the passive path (wall loss)
- depth: passive
- method: engine impedance (pulse-driven, no reed) vs TMM (agree within 0.3 dB per band) vs Grothe's measured, re the first peak.
- result: "Bb1: ours / measured | +3.4 / +4.9 | +0.7 / +5.7"; "F3: ours / measured | -10.9 / -8.2 | -12.3 / -8.3" (1-1.5 / 1.5-2.5 kHz). "The wall loss above the fitted range is not too small: the bore doesn't over-ring up there" (reed_to_room/README.md "The input impedance to 2.5 kHz").
- verdict: verified (ours rings less than measured above 1 kHz, Bb1 and F3 only)
- why: n/a.
- retry only if: n/a.
- invalidated later?: no.
- links: [reports/woodwind/bassoon/reed_to_room/README.md](../../../reports/woodwind/bassoon/reed_to_room/README.md)

### B-028 The reed pressure and sound against Grothe 2014 Fig. 5.17
- date: 2026-12-07   instrument: bassoon
- hypothesis: our reed pressure is brighter than an artificially blown bassoon's.
- family: the passive path; reed closing
- depth: lumped reed
- method: Fig. 5.17 digitized (`digitize_grothe_2014.py` -> `grothe_2014_fig5_17_spectra.csv`; grey levels read as linear, provisional: the colorbar is not in the drawing stream); `bassoon_reed_to_room.py g517` on 20 notes x pp/mf/ff; harmonics 1-10.
- result: ours minus his, medians: "pp | -1.0 | -6.0 | -11.2 | +4.6 | -2.9 | -5.4"; "mf | -1.0 | -5.4 | -11.8 | +4.4 | -1.4 | -6.6"; "ff | -1.0 | -2.8 | -5.4 | +3.1 | -1.8 | -2.9" (reed < 0.5 / 0.5-1 / > 1 kHz, sound same). "**Our reed pressure is as dark as or darker than the measured one** through harmonic 10 (0.6 kHz on Bb1 to 1.75 kHz on F3)"; "Our radiated sound is no brighter than his artificially blown bassoons'" (reed_to_room/README.md "The reed pressure and the sound").
- verdict: verified (to harmonic 10 only; a moderate dynamic; grey-level scale provisional)
- why: n/a.
- retry only if: n/a.
- invalidated later?: no.
- links: [reports/woodwind/bassoon/reed_to_room/README.md](../../../reports/woodwind/bassoon/reed_to_room/README.md); [reports/woodwind/bassoon/reed_to_room/g517.json](../../../reports/woodwind/bassoon/reed_to_room/g517.json)

### B-029 Ours against the players (TinySOL), per band
- date: 2026-12-07   instrument: bassoon
- hypothesis: (measure) where and how much ours exceeds the players, and whether it follows the dynamic.
- family: measure/tool; the passive path
- depth: lumped reed
- method: `bassoon_reed_to_room.py split` -> `split.json`, harmonics' power per band re 50-500 Hz.
- result: "Bb1 ff | -3.7 | +1.5 | +9.1 | +13.1"; "C2 mf / ff | -0.2 / -0.3 | +21.3 / +5.8 | +10.9 / +4.7 | +15.3 / +4.2"; "E2 pp / ff | -1.2 / -6.3 | +13.4 / +7.8 | +29.1 / +9.1 | +28.1 / +10.3"; "F3 mf | -1.1 | +8.4 | +7.1 | +20.1" (0.5-1 / 1-1.4 / 1.4-2 / 2-4 kHz). "From pp to ff, TinySOL gains 8-16 dB at 1-1.4 kHz; ours gains 1-6"; "**The real players' bassoons are darker than Grothe's artificially blown ones, and ours is an artificially blown one**" (reed_to_room/README.md "Against the players").
- verdict: verified (as a measure); the conclusion "the pipe is linear ... brightness that follows the dynamic must come from the source" is an inference
- why: the path is linear and dynamic-independent.
- retry only if: n/a.
- invalidated later?: no.
- links: [reports/woodwind/bassoon/reed_to_room/README.md](../../../reports/woodwind/bassoon/reed_to_room/README.md); [reports/woodwind/bassoon/reed_to_room/split.json](../../../reports/woodwind/bassoon/reed_to_room/split.json)

### B-030 Decision 12 (a): the recordings' microphone (directivity)
- date: 2026-12-07   instrument: bassoon
- hypothesis: TinySOL's single microphone is a loose bar; direction could explain the tilt.
- family: the passive path (directivity)
- depth: passive
- method: Grothe & Kob 2019 `bassoon_53.mat` (F3, valve-driven, 2 m, 5 deg sphere, harmonics 176-2096 Hz); `scripts/woodwind/bassoon_directivity.py measured` / `model` (ours: monopoles on the unfolded bore via `simulate(sources=True)`).
- result: "a microphone's direction moves a bassoon's 1-2 kHz bands, re its 50-500 Hz, by about +-3 dB in the directions a recording would use (5-95 %: an 8 dB span). It can't explain the dynamic's tilt"; ours: "Our abeam listener sits on the dark side at 1-2 kHz (-4 to -6 dB re the sphere's mean)"; caveats: "the valve's output is ~10 dB down by 1.5 kHz and ~25 dB by 2 kHz", "one fingering (F3...)", "no player" (directivity/README.md).
- verdict: verified (bounded: F3, to 2.1 kHz)
- why: a fixed microphone adds the same offset at pp and ff.
- retry only if: n/a.
- invalidated later?: no.
- links: [reports/woodwind/bassoon/directivity/README.md](../../../reports/woodwind/bassoon/directivity/README.md); [reports/woodwind/bassoon/directivity/measured.json](../../../reports/woodwind/bassoon/directivity/measured.json), model.json; [scripts/woodwind/bassoon_directivity.py](../../../scripts/woodwind/bassoon_directivity.py); commit 54e6b05

### B-031 Decision 12 (b): a bassoonist on Grothe's bassoon (DAGA 2021 Fig. 3)
- date: 2026-12-07   instrument: bassoon
- hypothesis: the same bassoon our pipe and reed match, played by a person, is darker.
- family: the passive path; measure/tool
- depth: measure/tool
- method: `digitize_grothe_2021.py` -> `data/datasheets/grothe_2021_fig3.csv` (380 partials on k x 58.01 Hz within 0.3 c); `bassoon_reed_to_room.py daga` -> `daga.json`.
- result: "DAGA 2021 bassoonist (room) | -1.0 | -20.0 | -27.5 | -31.9 | -49.2 | -54.3"; "**ours ff** | -4.5 | -14.0 | **-11.4** | **-14.6** | -31.0 | -38.1"; "ours ff - DAGA | -3.5 | +6.0 | +16.1 | +17.3 | +18.2 | +16.2" (0.5-1k / 1-1.4k / 1.4-2k / 2-4k / 4-6k / 6-10k). "**Grothe's own bassoon, played by a person, is as dark as the recordings.** The DAGA bassoonist lies on Iowa's mf within 2.2 dB in every band but 1-1.4 kHz (6.8 dB darker)"; "Every reference we match is an artificial mouth ... Every human-played reference is darker" (reed_to_room/README.md "A bassoonist on Grothe's bassoon").
- verdict: verified (one note, Bb1; dynamic not stated; in a room, the room's tilt small)
- why: n/a.
- retry only if: n/a.
- invalidated later?: no.
- links: [reports/woodwind/bassoon/reed_to_room/README.md](../../../reports/woodwind/bassoon/reed_to_room/README.md); [reports/woodwind/bassoon/reed_to_room/daga.json](../../../reports/woodwind/bassoon/reed_to_room/daga.json); [scripts/woodwind/digitize_grothe_2021.py](../../../scripts/woodwind/digitize_grothe_2021.py)

### B-032 Decision 12 (c): the human lip's damping on all 60 notes
- date: 2026-12-07   instrument: bassoon
- hypothesis: Grothe's glycerin lip has 5-11 x less damping than a human lip (Gazengel 2007 Table 1); a human lip's damping darkens the tone and makes brightness follow the dynamic.
- family: lip damping / lip tissue
- depth: lumped reed
- method: `scripts/woodwind/bassoon_lip_probe.py` -> `probe.json`, `probe_run.txt` (533 s); 60 notes; reed Q replaced: q1.5, q0.65, g_x5, g_x11.
- result: "base | 44/60 | 13 | ... | +2.4 | +6.0 / +16.2 / +17.3"; "q1.5 | 44/60 | 16 | ... | +2.1 | +4.7 / +14.9 / +15.6"; "q0.65 | 41/60 | 24 | ... | +2.3 | +4.9 / +11.4 / +14.1"; "g_x11 | 42/60 | 15 | ... | +2.3 | +4.1 / +14.3 / +15.1" (whole, low-note median abs c, ..., pp->ff 1-1.4k (TinySOL +13.3), Bb1 ff - DAGA). "The most a human lip's damping does: 1-5 dB darker at 1-4 kHz, at the cost of whole notes (44 -> 41) and the low notes' pitch (median |c| 13 -> 24) at Q 0.65. The pp -> ff growth stays at ~2 dB" (lip/README.md).
- verdict: falsified ("It is not the missing mechanism")
- why: "The damping is linear in the reed's motion, and our reed beats at every dynamic, so its corners don't change with the breath."
- retry only if: the reed stops beating at pp (then damping might shape a non-beating pp); the report's open items are the lips' places, the crow, the lip's stiffness pinching the blade.
- invalidated later?: no. Near-repeat of B-018 (it cites lead 3).
- links: [reports/woodwind/bassoon/lip/README.md](../../../reports/woodwind/bassoon/lip/README.md); [reports/woodwind/bassoon/lip/probe.json](../../../reports/woodwind/bassoon/lip/probe.json); [scripts/woodwind/bassoon_lip_probe.py](../../../scripts/woodwind/bassoon_lip_probe.py); commit 54e6b05

### B-033 Decision 13 (b): the crow (our reed alone against a player's cane reed)
- date: 2026-12-07   instrument: bassoon
- hypothesis: the reed alone under a human lip on cane (in vivo) shows a darker source than ours.
- family: stiffness, material, cane; lip damping; reed volume
- depth: lumped reed (reed alone, channel, no bocal / tube)
- method: the user's capture of "Beginning Bassoon Basics: Embouchure" (YouTube WCgUjBlSzFU); `scripts/woodwind/bassoon_crow.py video` / `ours` / `sweep`; Grothe's lip 1-6 N, breaths 1.5-8 kPa, with / without the lump; lipped resonance lowered (700-1800 Hz) and Q 1.5.
- result: hers: "too tight | 906 / 828 | 861 / 1608 | 2520 / 2188 | -3.2 / -1.8 | -4.6 / -6.0"; "good crow (five takes) | 190-417 | 770-782 (one 1468) | 1667-1848 | -1.6..-3.2 | -7.0..-7.9". Ours: "**With the lump (main): a single tone at 840-990 Hz** ... That is the video's 'too tight' tone (830-906 Hz)"; "**Without the lump: 1.0-1.3 kHz** ... The real reed's pitch supports Grothe's volume (B3, decision 8 (b1))"; "**The crow's pitch is set mostly by the reed's volume and channel**, not by the lip"; the crow regime "appears with the resonance at 1.1-1.4 kHz, a loose lip (2 N) and low breath (2.5 kPa)" (crow/README.md).
- verdict: verified (as far as one phone recording allows): no darker source; supports the lump
- why: "Cane and the human lip don't visibly darken the reed's own buzz."
- retry only if: better recordings (the IDRS crows of Ewell's reeds, unfetched).
- invalidated later?: no. Caveats: "One player and one reed ... the shares are within several dB".
- links: [reports/woodwind/bassoon/crow/README.md](../../../reports/woodwind/bassoon/crow/README.md); [reports/woodwind/bassoon/crow/video.json](../../../reports/woodwind/bassoon/crow/video.json), ours.json, sweep.json; [scripts/woodwind/bassoon_crow.py](../../../scripts/woodwind/bassoon_crow.py)

### B-034 The player's waver on the crow (`reed_track`)
- date: 2026-12-07   instrument: bassoon
- hypothesis: the oboe player's muscle fluctuation, scaled, gives the crow's human irregularity.
- family: breath, vocal tract, player loops
- depth: lumped reed (reed alone)
- method: `bassoon_reed.simulate(reed_track=)` (new, default off); `bassoon_crow.py waver` / `human`; heard by the user.
- result: "Her slow waver is 3 x their wander, her tremor 10 x their tremor ... The fast flicker stays 3-6 x short at any muscle scale, and ten times the breath turbulence (0.003 -> 0.03) barely moves it." The user: hers "fluctuate enormously", ours "sounds like a waveform from a synthesizer"; the human takes "sound much more natural"; most crow-like `ours_human_b_grothe_3N_2.5kPa_w3_tr10_turb10` and `ours_human_d_fr1100_2N_2.5kPa_w3_tr10_turb10` (crow/README.md "The player's waver").
- verdict: adopted (heard) as an option for later; not a default
- why: the fast flicker is "the crow's own, a reed less periodic than ours".
- retry only if: n/a (kept in the back pocket for the bassoon and oboe).
- invalidated later?: no.
- links: [reports/woodwind/bassoon/crow/README.md](../../../reports/woodwind/bassoon/crow/README.md); [reports/woodwind/bassoon/crow/waver.json](../../../reports/woodwind/bassoon/crow/waver.json), human_seed1.json

### B-035 The pp regime: ramp
- date: 2026-12-07   instrument: bassoon
- hypothesis: a falling breath reveals a quiet non-beating state.
- family: breath; reed closing
- depth: lumped reed
- method: `scripts/woodwind/bassoon_pp_regime.py ramp` -> `ramp_pp.json` (20 notes, ~4 min; tongued at mf, breath falls to 0 over 6 s).
- result: "At Bn1's pp breath (1.4-2.2 kPa) every note beats: closed 7-24 % of the cycle, -5 to -13 dB re ff"; "On 13 notes, the last window before silence (0.87-1.47 kPa) doesn't shut ... The hold test shows it is the note dying, not a state" (pp_regime/README.md "ramp").
- verdict: falsified (no state)
- why: inverse onset.
- retry only if: n/a.
- invalidated later?: no.
- links: [reports/woodwind/bassoon/pp_regime/README.md](../../../reports/woodwind/bassoon/pp_regime/README.md); [reports/woodwind/bassoon/pp_regime/ramp_pp.json](../../../reports/woodwind/bassoon/pp_regime/ramp_pp.json); commit 54e6b05

### B-036 The pp regime: hold (228 runs)
- date: 2026-12-07   instrument: bassoon
- hypothesis: held at 1.0-1.5 x the ramp's lowest breath ('fall' or 'attack'), a quiet state exists.
- family: breath; reed closing
- depth: lumped reed
- method: `bassoon_pp_regime.py hold` -> `hold_pp.json` (~20 min).
- result: "reed shut | 3-20 % of the cycle (median 5 %); 18 of 19 notes"; "level re ff | -6.4 to -15.5 dB, median -8.4 | -12.5 to -20.5"; "> 1 kHz | -8.9 to -20.0 dB, median -15.1 | -17 to -32"; "Hysteresis: a tongued attack needs a median 1.32 kPa, a fall holds to 1.13"; "F3 alone holds a non-beating state (S/S0 >= 0.1): -12.0 dB re ff" (pp_regime/README.md "hold").
- verdict: falsified (no quiet non-beating state except F3)
- why: "The swing at the lowest held breath is already 1.3-1.9 x the mouth pressure; a step lower is silence."
- retry only if: n/a.
- invalidated later?: no.
- links: [reports/woodwind/bassoon/pp_regime/hold_pp.json](../../../reports/woodwind/bassoon/pp_regime/hold_pp.json)

### B-037 The pp regime: onset with eight reed / flow variants
- date: 2026-12-07   instrument: bassoon
- hypothesis: the opening law, damping, lump, recovery or flow parameter change the onset's kind.
- family: the flow law; the reed's own loss; reed volume; reed closing
- depth: lumped reed
- method: `bassoon_pp_regime.py onset` -> `onset.json` (C2, F2, A#2, D3).
- result: "base (Grothe's gamma 3/2) | 1.46 / 1.78 / 1.00 / 1.31"; "gamma 1 | 1.53 / 1.42 / 1.09 / 1.29"; "gamma 2.5 | 1.75 / 1.89 / 1.27 / 1.41"; "damping x 2 (Q / 2) | 1.21 / 1.52 / 0.96 / 1.32"; "no lump | 1.64 / 1.65 / - / 1.51"; "recovery (C_P 0.8 past the 15.4 mm^2 tip) | 1.70 / 1.72 / 1.04 / 1.33"; "flow parameter 0.8 | 1.45 / 1.59 / 1.06 / 1.24"; "1.2 | 1.74 / 1.77 / 1.36 / 1.46" (swing / pm near the fold). "The opening law, the damping, the lump, the recovery and the flow parameter move where the note dies, not how it is born" (pp_regime/README.md "onset").
- verdict: falsified
- why: "It is the cone with the flow law (Dalmont, Gilbert & Kergomard 2000)".
- retry only if: n/a (later explained by reader D's hb: any quasi-static reed starts the tallest peak first).
- invalidated later?: no.
- links: [reports/woodwind/bassoon/pp_regime/onset.json](../../../reports/woodwind/bassoon/pp_regime/onset.json)

### B-038 Decision 14 (a): the tube's half (DGK's criterion, rise, seeded holds, near-massless reed)
- date: 2026-12-07   instrument: bassoon
- hypothesis: if the real tube's Y2/Y1 says direct where ours says inverse, the fault is B1's tube.
- family: the passive path; tuning / design
- depth: harmonic balance (second order) + lumped reed
- method: `scripts/woodwind/bassoon_onset_dgk.py` -> `dgk.json` (13 s); second peak moved to Petersen's inharmonicity; `bassoon_pp_regime.py rise` / `seed` (held from rest at 1.0-1.3 x the criterion's threshold, 4 s; `seed.json`, `seed_quasistatic.json`); a near-massless reed (f 4 kHz, Q 1, no pumping, its volume as a lump).
- result: "kappa < 0 (direct) on 18 of 20 notes (-0.6 to -10.7); F3 0.06"; with Petersen's inharmonicity "keeps kappa negative but on E3 (0.43)"; rise: "born at 1.76-2.37 kPa, 10-30 % over the criterion's threshold, jumping to a swing of 0.6-1.6 pm and beating within ~35 Pa"; seed: A#2 near-massless "1.00 x: **a small non-beating state** (swing 0.20 pm, S/S0 0.50-0.72); 1.05 x beating"; "No note holds a small oscillation over more than a sliver (< 5 % of the breath)" (pp_regime/README.md "The tube's half").
- verdict: inconclusive ("the second-order criterion can't judge the tube")
- why: "The criterion's second-order truncation misses it (the bassoon's higher harmonics)."
- retry only if: "the full harmonic balance or a modal time-domain model with his peaks (2-3 h); its prior is low" (later done as reader D's hb).
- invalidated later?: superseded by reader D's harmonic balance (hb/README.md), outside this slice.
- links: [reports/woodwind/bassoon/pp_regime/README.md](../../../reports/woodwind/bassoon/pp_regime/README.md); [reports/woodwind/bassoon/pp_regime/dgk.json](../../../reports/woodwind/bassoon/pp_regime/dgk.json), rise.json, seed.json; [scripts/woodwind/bassoon_onset_dgk.py](../../../scripts/woodwind/bassoon_onset_dgk.py)

### B-039 The player's waver on the instrument (the user's question)
- date: 2026-12-07   instrument: bassoon
- hypothesis: "Does the instability of a real human have anything to do with this?" A moving player holds an inverse branch's quiet end.
- family: breath, vocal tract, player loops
- depth: lumped reed
- method: `bassoon_pp_regime.py human` -> `human.json` (80 runs); the crow's most crow-like waver; heard (`listen/{G2,C3,F3}_{pp,mf}_{steady,human}.wav`).
- result: "**The waver doesn't make a quiet pp.** The reed shuts as often (closed 7-24 % ...), the level moves <= 1.1 dB (one note 2.7) and the energy above 1 / 2 kHz <= 1.5 / 2.7 dB"; "Whole notes held at pp: steady 15 of 20, with the waver 17. At mf: 15 -> 14" (pp_regime/README.md "The player's waver"). The user: "much more natural, although it's pretty out of control" (BASSOON_PLAN.md Status); fuller: "much more natural, although it's pretty out of control at the moment ... probably integrate it down the line, and perhaps put it in the oboe as well" (REED_LAB_HANDOFF.md "Kept in the back pocket").
- verdict: falsified (for pp) / kept for later by ear
- why: "Where two regimes compete, the player's motion picks one."
- retry only if: as a naturalness layer once a pp exists.
- invalidated later?: no.
- links: [reports/woodwind/bassoon/pp_regime/human.json](../../../reports/woodwind/bassoon/pp_regime/human.json); [reports/woodwind/bassoon/pp_regime/README.md](../../../reports/woodwind/bassoon/pp_regime/README.md)

### B-040 Reed lab Step 1 (a): a nearly-shut operating point
- date: 2026-12-07   instrument: bassoon
- hypothesis: put at a real reed's operating point (static opening 0.2-0.45 S0 via pM per note), the bassoon holds its register (unlike the oboe's E4-A5).
- family: embouchure (opening); reed closing
- depth: lumped reed
- method: `scripts/woodwind/bassoon_reed_lab.py slit` -> `slit.json`; `BassoonReed.operating_point()`; 60 notes.
- result: "ns 0.2 / 0.3 / 0.45 | 21 / 32 / 37 | 0.24 / 0.20 / 0.17 | -9.7 / -8.0 / -7.4 | +14.2..+16.0 / +16.2..+17.4" (whole / pp shut / pp re ff / > 1, > 2 kHz re TinySOL); "the reed still beats (shut 17-24 %), no darker, and the register goes" (reed_lab/README.md "Step 1 (a)").
- verdict: falsified ("it **can't hold** the state, as the oboe couldn't")
- why: static lips move along a line that leaves the dark window (later REED_LAB_DESIGN.md 0.1).
- retry only if: a reed whose fast stiffness differs from its slow (the design's finding).
- invalidated later?: no. Near-repeat of the oboe's R2 nearly-shut points (known).
- links: [reports/woodwind/bassoon/reed_lab/README.md](../../../reports/woodwind/bassoon/reed_lab/README.md); [reports/woodwind/bassoon/reed_lab/slit.json](../../../reports/woodwind/bassoon/reed_lab/slit.json); [scripts/woodwind/bassoon_reed_lab.py](../../../scripts/woodwind/bassoon_reed_lab.py); commit b30ad00

### B-041 Reed lab Step 1 (a): the viscous slit (Poiseuille in series with Bernoulli)
- date: 2026-12-07   instrument: bassoon
- hypothesis: a viscous drop 12 mu l w^2 q / S^3 (the oboe's `vs`) changes the flow law's curvature near closure and gives a never-shut pp.
- family: the flow law, film, leak, Bernoulli
- depth: lumped reed
- method: `BassoonReed.slit_l_m` (off: bit for bit), `slit_share` (blades feel 0.5 of the drop), `slit_w_m` 14 mm; l 0.5-4 mm; share 0 / 0.5 / 1; with ns 0.2-0.45.
- result: "**slit 1 mm (`vs1`)** | **50** | **0.00** | **-10.1** | **+8.2 / +3.8** | **0.00** | **12.0**"; "slit 4 mm | 35 | 0.00 | -27 (2 whole at pp)"; "slit 1 mm, share 0 / 1 | 26 / 42 | - / 0.11 | - / -6.9"; "ns 0.2 + slit 1 mm | 19 | 0.00 | -18.2 | -6.8 / -8.8". `vs1`: "never shut at pp and mf, 3 dB quieter, the energy above 2 kHz within 4 dB of TinySOL (today +20), 1-1.4 kHz growing 9 dB from pp to ff (today 2.5, TinySOL ~13)"; "**Its mechanism is the share** ... The slit works by holding the blades open as they near closure, a force growing as 1 / S^3" (reed_lab/README.md "Step 1 (a)").
- verdict: falsified by Grothe's static data (B-042); not adopted, left off
- why: the force on the blades holds them 4.2 x more open than his measured area.
- retry only if: a distributed slit where the viscous pressure acts through the gap field (no share to set): later tried as the shell's film (B-074).
- invalidated later?: yes, by B-042.
- links: [reports/woodwind/bassoon/reed_lab/README.md](../../../reports/woodwind/bassoon/reed_lab/README.md) "Step 1 (a)"; [tutti/woodwind/bassoon_reed.py](../../../tutti/woodwind/bassoon_reed.py) (`slit_l_m`)

### B-042 The static check against Grothe's own reed (Fig. 4.16 flow)
- date: 2026-12-07   instrument: bassoon
- hypothesis: (check) do the slit variants respect the measured static flow and area of the same reed?
- family: the flow law, film, leak, Bernoulli
- depth: lumped reed (static)
- method: Grothe 2014 Fig. 4.16 (a) digitized (`digitize_grothe_2014.py` -> `data/datasheets/grothe_2014_fig4_16_flow.csv`, 26 points) against his Fig. 4.15 fit (S_inf 6.90 mm^2, pM 8.66 kPa, kappa 1.48); `bassoon_reed_lab.py flow` -> `flow.json`.
- result: "Bernoulli (today) | 15.5 | 0.86 / 0.53 / 0 / 0 | 1.00"; "+ a linear leak (his p. 81), fitted above pM | 9.0"; "slit 1 mm, share 0.5 (`vs1`) | 24.2 | 1.38 / 1.75 / 0 / 0 | **4.22**"; "every slit ... | 18.5-77.7 | | 1.00-8.52". "**Every slit fits the measured flow worse than Bernoulli** ... (1.10 against 0.26 mm^2 ...)". The data show "the flow doesn't stop where the visible slit shuts ... near closure it exceeds it by an area of up to ~0.2 mm^2 (0.03 S_inf, at 7.7-8.8 kPa), and ~0.06 mm^2 still passes at 1.2 pM ... The fall from saturation to closure is ~15 % gentler than Bernoulli's (-50 against -58 ml/s per kPa ...)" (reed_lab/README.md "The static check").
- verdict: verified (falsifies `vs1`; finds the side-gap flow)
- why: his p. 81: "lateral gaps at the sides of the reed blades, which are not detectable in the front view".
- retry only if: n/a.
- invalidated later?: no. Note: Fig. 4.16 is the reed under his artificial lip (deep_reed/README.md correction).
- links: [reports/woodwind/bassoon/reed_lab/README.md](../../../reports/woodwind/bassoon/reed_lab/README.md); [reports/woodwind/bassoon/reed_lab/flow.json](../../../reports/woodwind/bassoon/reed_lab/flow.json); [data/datasheets/grothe_2014_fig4_16_flow.csv](../../../data/datasheets/grothe_2014_fig4_16_flow.csv)

### B-043 Reed lab Step 1 (b): the lipped resonance lowered on the instrument
- date: 2026-12-07   instrument: bassoon
- hypothesis: the crow's placement of a human lipped reed's resonance (1.1-1.4 kHz, Gazengel's added mass) moves the pp on the tube.
- family: lip damping / lip tissue (mass)
- depth: lumped reed
- method: `bassoon_reed_lab.py lip` -> `lip.json`, 60 notes, Q kept.
- result: "today (Fig. 4: ~1.8 kHz) | 44 | 12.9 | 0.13 | -6.9 | +15.0 / +20.2 | 2.5"; "1.4 kHz, Q kept | 45 | 14.7 | 0.13 | -7.0 | +14.6 / +19.8 | 2.3"; "1.1 kHz, Q kept | 40 | 15.1 | 0.13 | -7.0 | +13.8 / +19.2 | 2.2". "**Nothing moves** (<= 1.3 dB anywhere); 1.1 kHz costs 4 whole notes" (reed_lab/README.md "Step 1 (b)").
- verdict: falsified
- why: n/a.
- retry only if: record gives none.
- invalidated later?: no.
- links: [reports/woodwind/bassoon/reed_lab/lip.json](../../../reports/woodwind/bassoon/reed_lab/lip.json)

### B-044 Ewell & Williams 2002 digitized (cane reeds' thickness maps)
- date: 2026-12-07   instrument: bassoon
- hypothesis: (data) the blade's real geometry, for the lab.
- family: stiffness, material, cane, scrape; measure/tool
- depth: measure/tool
- method: `scripts/woodwind/digitize_ewell_2002.py` -> `data/datasheets/ewell_2002_{reeds,tables}.csv` (the user's PDF).
- result: "centre 0.23 mm at 1 mm from the tip, 0.53-0.59 at the heart (6-8 mm), ~0.7 from 10 mm; **the edges 0.43-0.68 of the centre over the first 4 mm (bending stiffness ~ t^3: 0.08-0.31, the corners 3-12x softer)**"; "The two darkest-rated reeds (#35, #45) have the thinnest corners re the centre and the most open tips ... (n = 8, one player: suggestive)" (REED_LAB_HANDOFF.md "Materials"). Units inferred as 0.01 mm; the method article unfetched.
- verdict: verified (as data; units and column places provisional)
- why: n/a.
- retry only if: Ewell & Goranson 2000 fetched (the columns' places).
- invalidated later?: no.
- links: [docs/woodwind/REED_LAB_HANDOFF.md](../../../docs/woodwind/REED_LAB_HANDOFF.md) "Materials"; [data/datasheets/ewell_2002_tables.csv](../../../data/datasheets/ewell_2002_tables.csv); [scripts/woodwind/digitize_ewell_2002.py](../../../scripts/woodwind/digitize_ewell_2002.py)

### B-045 Design 0.1: the plain reed's map (gamma_m x zeta)
- date: 2026-12-07   instrument: bassoon
- hypothesis: a memoryless reed has a real pp somewhere in (gamma_m, zeta); static lips can or can't reach it.
- family: embouchure; the flow law
- depth: lumped reed
- method: `bassoon_reed_dyn.py map` (156 notes, 7 min), six notes at pp; `params`.
- result: "**A real pp's level and darkness exist in a plain reed**, at gamma_m near 0.35 and zeta 0.3-0.6 x today's. E2 at zeta x 0.4: +9 c, shut 7 %, -16.2 dB (TinySOL -14.2), above 1 kHz -0.6 dB and above 2 kHz +5.0 dB re TinySOL"; "**The window is narrow.** No cell holds more than 4 of 6"; "**Static lips can't get there.** Closing the lips lowers S0 and pM together ... zeta falls only as the root of the height while gamma_m rises" (REED_LAB_DESIGN.md 0.1).
- verdict: verified (in model); not a usable setting
- why: S0 and pM both go with the slit height.
- retry only if: a route to small zeta at moderate gamma_m (the corners' pressure, design 1.3, never run).
- invalidated later?: no.
- links: [docs/fable/REED_LAB_DESIGN.md](../../../docs/fable/REED_LAB_DESIGN.md) 0.1; [reports/woodwind/bassoon/reed_lab/dyn_map.json](../../../reports/woodwind/bassoon/reed_lab/dyn_map.json); [scripts/woodwind/bassoon_reed_dyn.py](../../../scripts/woodwind/bassoon_reed_dyn.py)

### B-046 Design 0.2: the two-rate reed
- date: 2026-12-07   instrument: bassoon
- hypothesis: Grothe's static law kept, a relaxing (Zener) branch making the reed (1+a) x stiffer for motion faster than tau holds the register nearly shut.
- family: lag, two-rate, viscoelastic response
- depth: lumped reed (two-rate)
- method: `bassoon_reed_dyn.py two` (patched copy of `simulate`, `check` max |diff| 0); a, tau, opening swept; 6 notes then 20 x pp/mf/ff.
- result: six notes: "**a 4, tau 0.5 ms, opening 0.2 / 0.15 / 0.12** | **5 / 6 / 5** | 0.13 / 0.16 / 0.20 | -17.3 / -18.5 / -19.2"; "a 6 / 8 at opening 0.15 | 0 / 0 (silent)"; "tau 1 / 2 / 50 ms | 1 / 0 / 0 (silent)". 20 notes: "**opening 0.15** | **19 / 17 / 13** | 17 / 26 / 34 | 0.15 / 0.16 / 0.18 | **-17.8** / -12.3 / -7.2 | **+2.1** / -3.8 / -4.0 | +7.1 / +0.9 / -0.3". "**The relaxation has to sit in the band.** At tau 0.5 ms the corner is 320 Hz"; "**It is a ridge**: a 3-5, tau 0.3-0.7 ms, opening 0.12-0.2"; "**It still shuts**, 10-21 %"; "**Its own ff is 7 dB under main's**"; "a and tau are `design: swept`" (REED_LAB_DESIGN.md 0.2).
- verdict: not adopted (later rejected by ear as "struggling", B-053)
- why: soft for the fundamental, stiff for the harmonics.
- retry only if: a physical source gives the ratio (V8 failed on the shell, B-069).
- invalidated later?: no.
- links: [docs/fable/REED_LAB_DESIGN.md](../../../docs/fable/REED_LAB_DESIGN.md) 0.2; [reports/woodwind/bassoon/reed_lab/dyn_two.json](../../../reports/woodwind/bassoon/reed_lab/dyn_two.json); reed_lab/README.md "The design's checks"

### B-047 Design 0.3 / 0.3b: the mass on the slit's height (`h1`), alone and with the two-rate reed
- date: 2026-12-07   instrument: bassoon
- hypothesis: Grothe's corner-inward closing (S ~ h^1.5) makes the height the moving thing; the area lands with no slope.
- family: reed closing / contact / seam / slit geometry; lag, two-rate
- depth: lumped reed (two-rate)
- method: `bassoon_reed_dyn.py two --variants h1 ...` (6 notes, then 20 x 3).
- result: "h1 (today's lips) | 5 / 5 / 5 | 0.15 | -7.2 | +11.9 / +22.0" ("**Alone it changes nothing**"); 20 notes: "**a 2, opening 0.2** | **20 (15)** | 17 (13) | 12 (8) | 0.14 | **-16.2** / -10.6 / -6.2 | **-0.3 / +0.2**"; "a 2, opening 0.3 | 13 (8) | ... | **0.00** | -16.2 / -9.3 / -5.2 | -10.4 / -28.9"; "With pp at opening 0.2, mf at 0.25 and ff at a 1 and 0.45: 52 of 60 whole notes (today 44) and 13.4 dB from pp to ff"; "Within 50 c: 15 / 13 / 8 at opening 0.2 against today's 12 / 11 / 12" (REED_LAB_DESIGN.md 0.3, 0.3b).
- verdict: not adopted (the basis of the heard first-order reed)
- why: with it the two-rate reed needs half the ratio (a 2).
- retry only if: as part of a sourced two-rate reed.
- invalidated later?: no.
- links: [docs/fable/REED_LAB_DESIGN.md](../../../docs/fable/REED_LAB_DESIGN.md) 0.3-0.3b; [reports/woodwind/bassoon/reed_lab/dyn_two.json](../../../reports/woodwind/bassoon/reed_lab/dyn_two.json)

### B-048 Design 0.4: a strip across the tip
- date: 2026-12-07   instrument: bassoon
- hypothesis: a strip of blade across the tip (Ewell's thin edges) closes from the corners and leaves Grothe's residual.
- family: reed closing / contact / seam / slit geometry
- depth: lumped reed (static strip)
- method: `bassoon_reed_dyn.py strip` (instant); Ewell's profiles.
- result: "uniform (1, 1) | 0.00 (centre) | 0.040 | 0.034 | 1.00"; "Ewell mean (0.73, 0.59) | 0.58 | 0.019 | 0.016 | 1.00"; "**But it is the wrong reduced model.** It gives kappa 1.00 where he measured 1.48 ... A flat strip is also about 50 x too soft ... **The smallest honest model is a shallow shell, not a strip of beams.**" (REED_LAB_DESIGN.md 0.4).
- verdict: falsified (as a model)
- why: the arch carries the load.
- retry only if: n/a (the shell followed).
- invalidated later?: no.
- links: [docs/fable/REED_LAB_DESIGN.md](../../../docs/fable/REED_LAB_DESIGN.md) 0.4

### B-049 Design 0.5: the lips' numbers (Gazengel with Grothe's slit stiffness)
- date: 2026-12-07   instrument: bassoon
- hypothesis: sourced lips give the two-rate reed's changeover time.
- family: lip damping / lip tissue; lag, two-rate
- depth: measure/tool (lumped arithmetic)
- method: `bassoon_reed_dyn.py lips`.
- result: "human, small tension | 0.59-0.99 ms | 153-199 Hz | 1.1-1.4 | 0.43-0.66"; "human, medium | 0.53-0.63 ms | 512-559 Hz | 0.5 | 0.12-0.26"; "human, high | 0.30-0.31 ms | 1088-1111 Hz | 0.5 | 0.03-0.07"; "glycerin ... | 0.10-0.31 ms | 208-351 Hz | 1.8-5.2 | 0.29-0.90"; "These are one plate on one lip ... an order of magnitude, not a fit" (REED_LAB_DESIGN.md 0.5).
- verdict: inconclusive (order of magnitude consistent with 0.3-0.7 ms)
- why: n/a.
- retry only if: superseded by V8 on the shell (B-069).
- invalidated later?: superseded by B-069 (V8 fails).
- links: [docs/fable/REED_LAB_DESIGN.md](../../../docs/fable/REED_LAB_DESIGN.md) 0.5

### B-050 Design 0.8 / 0.8b: the lip as a damped mass on the bassoon's tube
- date: 2026-12-07   instrument: bassoon
- hypothesis: the two-rate reed's slow branch as a damped mass with Gazengel's numbers holds the register with a barely-shutting pp.
- family: lip damping / lip tissue (mass); lag, two-rate
- depth: lumped reed (two-rate)
- method: `bassoon_reed_dyn.py two --variants h1_a2_l<Hz>_q<Q>_o0.2 ...` (6 notes, then 20 x 3, 12 min).
- result: 20 notes: "**damped mass, 500 Hz, Q 0.5** | 17 (13) | 18 (12) | 16 (10) | **0.02** | -18.8 / -12.1 / -7.4 | -18.7 / -20.9"; "damped mass, 300 Hz, Q 1 | 17 (12) | 15 (9) | 13 (8) | 0.06 | -20.4 / -12.9 / -8.2 | -11.4 / -11.5"; "**damped mass, 300 Hz, Q 4** | **7 (3)** | **6 (3)** | **5 (2)** | 0.27"; "eight of the 17 whole pp notes never shut ... 51 of 60 whole notes"; "**It overshoots the darkness**: 11-21 dB under TinySOL above 1 and 2 kHz at pp" (REED_LAB_DESIGN.md 0.8b).
- verdict: not adopted (later heard: "missing the nasally mids", B-051)
- why: a non-beating reed loses the mids; an under-damped lip loses the range.
- retry only if: a reed between the first-order and damped-mass forms (design: "where between them it falls is the lab's to say").
- invalidated later?: no.
- links: [docs/fable/REED_LAB_DESIGN.md](../../../docs/fable/REED_LAB_DESIGN.md) 0.8-0.8b; [reports/woodwind/bassoon/reed_lab/dyn_two.json](../../../reports/woodwind/bassoon/reed_lab/dyn_two.json)

### B-051 First take heard (`listen/first_take/`)
- date: 2026-12-07   instrument: bassoon
- hypothesis: the two-rate reeds sound like a bassoon.
- family: lag, two-rate; lip tissue
- depth: lumped reed (two-rate)
- method: four reeds beside TinySOL at -20 LUFS: today's, first-order two-rate, lip as damped mass 300 Hz Q 1 and 500 Hz Q 0.5, lump on.
- result: "**The user: the tuning and the attacks are what one hears first; the dark reed 'sounds like a bassoon that's missing the nasally mids that the real bassoon has'.**" Screen: "C#3 -76..-149 c on the two-rate reeds, B2 and C3 -51..-196 c at ff" (reed_lab/README.md "For the ear, the first take").
- verdict: rejected by ear (the dark reed); tuning to fix first
- why: non-beating = no mids.
- retry only if: n/a.
- invalidated later?: no.
- links: [reports/woodwind/bassoon/reed_lab/README.md](../../../reports/woodwind/bassoon/reed_lab/README.md); [reports/woodwind/bassoon/reed_lab/listen/first_take/](../../../reports/woodwind/bassoon/reed_lab/listen/first_take/)

### B-052 The retune (volume lump off) and the attack
- date: 2026-12-07   instrument: bassoon
- hypothesis: the two-rate reed's lag is the equivalent volume the lump stood in for; taking the lump off retunes it.
- family: reed volume and channel; lag, two-rate; breath (attack)
- depth: lumped reed (two-rate)
- method: `bassoon_reed_dyn.py two`, variants `_v<x>`, `_s<x>_c<ms>`, `_p<x>`; onset `rise_s`.
- result: lump worth "+16 c at E2 and G2, +48 c at B2, +63 c at C#3 and +82 c at E3"; "**first-order** (pp 0.2, mf 0.25, ff a 1 at 0.45) | **20 (16) / 20 (16) / 19 (16)** | 0.10 | **-15.9 / -9.5 / -1.1** | **-2.6 / -3.7** | -1.0 / +1.2 | +2.9 / +6.8"; "dark (500 Hz, Q 0.5, opening 0.2) | 20 (17) / 20 (15) / 20 (15) | 0.00 (15 notes never) | -20.6 / -11.9 / -7.2 | -23.6 / -34.7"; "The first-order reed: 59 of 60 whole notes (today 44), 48 within 50 c (today 35), pp to ff 14.8 dB"; "Between them the brightness is a cliff"; attack: "today's 0.07 / 0.06 / 0.06 s ... the first-order reed 0.18 s at pp ... the dark reed 0.37 s"; `s0.45_c50` "0.14 s"; "**The attack is 2 x today's, 4 x TinySOL's, and not fixed.**" Measure fault: "the first onset measure took the first passing of -3 dB and read 0.01 s on notes that build for a second ... `rise_s` was corrected" (reed_lab/README.md "The retune and the attack").
- verdict: verified in model (tuning); the attack open; not adopted
- why: hypothesis only: lag = equivalent volume ("its order, not a fit").
- retry only if: n/a.
- invalidated later?: the uncorrected onset numbers (0.01 s) were superseded within the session.
- links: [reports/woodwind/bassoon/reed_lab/README.md](../../../reports/woodwind/bassoon/reed_lab/README.md) "The retune and the attack"

### B-053 Second take heard (`listen/`): not adopted
- date: 2026-12-07   instrument: bassoon
- hypothesis: the retuned two-rate reeds are the bassoon's pp.
- family: lag, two-rate
- depth: lumped reed (two-rate)
- method: `scripts/woodwind/bassoon_reed_dyn_listen.py` -> `listen/`, `listen.json`: tone_*, dynamics_*, walk_pp_* beside TinySOL at -20 LUFS; describe.py "below" on most low notes.
- result: "today's reed is 'full and gritty and real' but too bright; the two-rate reeds 'sound like they're struggling', and putting one in the bassoon would be a bandaid" (reed_lab/README.md "The magic cushion"). REED_LAB_SUMMARY.md 4: "adopting one would be a bandaid".
- verdict: rejected by ear (not adopted)
- why: "They are pinched reeds near their threshold (static opening 0.2, slow onsets, a narrow ridge)."
- retry only if: n/a; the real target re-read as "today's reed with a cushion under it".
- invalidated later?: no.
- links: [reports/woodwind/bassoon/reed_lab/README.md](../../../reports/woodwind/bassoon/reed_lab/README.md); [reports/woodwind/bassoon/reed_lab/listen.json](../../../reports/woodwind/bassoon/reed_lab/listen.json); [docs/woodwind/REED_LAB_SUMMARY.md](../../../docs/woodwind/REED_LAB_SUMMARY.md)

### B-054 The magic cushion: wall, brake, flow floor
- date: 2026-12-07   instrument: bassoon
- hypothesis: (the user's call, physics aside) a force that stops the reed touching on today's reed gives the right sound.
- family: magic forces (wall, cushion)
- depth: magic
- method: `bassoon_reed_dyn.py two` variants `w<x>_n<n>` (pressure pM (x S0/S)^n), `b<g>` (damping (0.15 S0/S)^3 on closing), `j<x>` (flow area floor); tighter embouchure `o0.45`; `listen/magic/`, `listen_magic.json`.
- result: "All three stop the shutting on every note and all three trade the same way (6 notes, pp)"; "**The wall with the tighter embouchure (`o0.45_w0.15_n3`) on the 20 notes at pp: 11 whole, never shut, and on those -16.7 dB re main's ff (TinySOL -16.6), -3.2 / -0.4 dB re TinySOL above 1 / 2 kHz, 10 within 50 c, the reed's pressure 0.64 of the breath (the hand of God's 0.68), onsets as today's (0.03-0.07 s; D2 0.47 s).**"; "**F#2-D3 go to the octave**"; flow floor `j0.2` "7 of 20 at pp". Heard: "**'wall' is pretty close in tone**, 'if we can get it to behave with its attack and pitch'" (reed_lab/README.md "The magic cushion").
- verdict: adopted (heard) as a target sound only; magic, not in the bassoon
- why: none claimed ("no source and no mechanism claimed").
- retry only if: n/a.
- invalidated later?: no.
- links: [reports/woodwind/bassoon/reed_lab/README.md](../../../reports/woodwind/bassoon/reed_lab/README.md) "The magic cushion"; [reports/woodwind/bassoon/reed_lab/listen_magic.json](../../../reports/woodwind/bassoon/reed_lab/listen_magic.json); [reports/woodwind/bassoon/reed_lab/listen/magic/](../../../reports/woodwind/bassoon/reed_lab/listen/magic/)

### B-055 The wall, behaving (start fix, overshoot, per-note table)
- date: 2026-12-07   instrument: bassoon
- hypothesis: the wall's faults (click, bright hump, octaves, pitch) are fixable in the check script.
- family: magic forces; breath (attack); embouchure
- depth: magic
- method: variants `i1` (reed starts shut under the tongue), `p<x>` overshoot, `y`, `u`, `r`, `m`, `k1`; per-note tables `WALL_PP`, `WALL_PP_STIFF`, `WALL_MF` in `bassoon_reed_dyn_listen.py`; `listen/wall/`, `listen_wall.json`.
- result: click: "`bassoon_reed.simulate` starts the reed open and the tongue shuts it at time 0: 25 ms before the release a click at -16 dB re the held note ... `i1` ... falls to -48 dB (G2 pp) ... a fault of the start on every reed, today's included"; "**The octaves are the tube's choice for a reed that never beats.** On F#2-A2 the second peak is ~1.75 x the first and sits on its octave"; table: "today's (`i1`) | pp | 15 (12) | 0.13 | -6.9 (-16.9) | +15.0 / +20.2 | 0.04 (0.08) s"; "`2_wall` | pp | 20 (18) | 0 | -15.6 (-17.3) | +5.5 / +4.7 | 0.05 (0.09) s"; "`3_wall_stiffened` | pp | 20 (17) | 0 | -14.3 (-17.3) | +3.5 / +5.7 | 0.06 (0.18) s"; "the wall | mf | 20 (16) | 0 | -7.8 (-9.1) | +3.2 / +8.5 | 0.04 (0.10) s" (reed_lab/README.md "The wall, behaving"). Heard: "The user heard `listen/wall/` as 'in the ballpark if we can get it behaving a little better'" (reed_lab/README.md "The inverse").
- verdict: adopted (heard) as a target only ("in the ballpark"); nothing in defaults; start fix not applied to `simulate`
- why: n/a (magic).
- retry only if: a physical force of the wall's form (w 0.10-0.15, n 3) is found.
- invalidated later?: the start-click fault affects every earlier render and attack measure on every reed (not re-done).
- links: [reports/woodwind/bassoon/reed_lab/README.md](../../../reports/woodwind/bassoon/reed_lab/README.md); [reports/woodwind/bassoon/reed_lab/listen_wall.json](../../../reports/woodwind/bassoon/reed_lab/listen_wall.json); [scripts/woodwind/bassoon_reed_dyn_listen.py](../../../scripts/woodwind/bassoon_reed_dyn_listen.py)

### B-056 The inverse: the force the real pp needs
- date: 2026-12-07   instrument: bassoon
- hypothesis: the hand of God's motion put into our reed's own equation gives the missing force's form.
- family: magic forces; the flow law; reed closing
- depth: magic (inverse on the lumped reed)
- method: `scripts/woodwind/bassoon_reed_inverse.py` -> `inverse.json`, `inverse_implied.json`, `inverse.png`; F = dp - pM el(S) + (k / w^2)(S'' + g S'); C#2, D2, E2, G2, C#3; DC scan (mean flow x 0.6-1.5, breath x 0.8-2).
- result: "**The inverse is sound.** On main pp's own signals at FS_SIM it leaves 0.005 pM rms"; "**The DC decides, and Grothe measured it.** TinySOL has no DC ... the wide part of the cycle sits 0.19-0.23 pM more closed than our law"; Grothe 2015's softest mean flows "1.2-1.8 x main pp's"; at flow x 1.5, breath x 0.9: "C#2 | ... | 0.43 / **0.87** / ... | 0.165 | 0.22, 0.76 | +915 Pa"; "E2 | ... | 0.13 / **0.63** ... | 0.159 | 0.22, 0.75 | +790 Pa"; "G2 | ... 0.41 / **0.88** ... | 0.175 | 0.25, 0.67 | +430 Pa"; "C#3 | ... 0.61 / **0.78** ... | 0.132 | 0.21, 0.77 | +753 Pa"; "**Not a loss.** The work F does per cycle is -0.01 to -0.03 pM S0"; "The squeeze film's Reynolds pressure at a 1 mm strip is 10-50 x weaker than its fit asks"; "**The static data on the bare reed don't allow it** ... the real pp needs 0.20-0.53 mm^2 and 0.08-0.13 pM (2-15 x the area, 4 x the push at least)" (reed_lab/README.md "The inverse").
- verdict: verified (in model: the needed force is wall-shaped, conservative, the magic wall's size)
- why: set by where the cycle turns (~0.2 S0 at 0.67-0.77 pM).
- retry only if: n/a.
- invalidated later?: no. Caveat: "the estimates borrow main pp's phases, so terms in S' and S'' are weakly constrained".
- links: [reports/woodwind/bassoon/reed_lab/README.md](../../../reports/woodwind/bassoon/reed_lab/README.md) "The inverse"; [reports/woodwind/bassoon/reed_lab/inverse.json](../../../reports/woodwind/bassoon/reed_lab/inverse.json); [scripts/woodwind/bassoon_reed_inverse.py](../../../scripts/woodwind/bassoon_reed_inverse.py); commit bd9ef6f

### B-057 Grothe's lipped static curves (Fig. 4.22) and his ~1 kPa hysteresis
- date: 2026-12-07   instrument: bassoon
- hypothesis: the lipped reed's measured curves supply the wall.
- family: embouchure; reed closing / contact
- depth: lumped reed (static)
- method: Fig. 4.22 (a), (c) digitized (`digitize_grothe_2014.py` -> `data/datasheets/grothe_2014_fig4_22_lipped_flow.csv`; 11 lip forces 1.0-5.9 N, falling branch only); his full model reproduces it "to 3-12 ml/s rms".
- result: "**The falling branch does not supply the wall.** ... the static push that takes is 0.016-0.031 pM at 0.75 pM (0.03-0.05 at 0.8), against the 0.08-0.13 pM the real pp needs"; "**The rising branch is the wall's size.** Grothe p. 85 ... 'approximately 1 kPa' ... 'possibly due to friction between the lateral contact areas of the reed blades'": rising branch gives "670 / 655 / 574 / 663 Pa" at C#2 / E2 / G2 / C#3 against needed "915 / 539", "790 / 470", "430 / 163", "753 / 471" Pa (flow x 1.5 / x 1.3) (reed_lab/README.md "The lipped reed's static curves and its hysteresis").
- verdict: verified (falling branch: no; the hysteresis is the right size)
- why: n/a.
- retry only if: whether the hysteresis acts at 70-140 Hz (friction: yes; viscoelastic: perhaps not) and its opening half (the report's open question).
- invalidated later?: no.
- links: [reports/woodwind/bassoon/reed_lab/README.md](../../../reports/woodwind/bassoon/reed_lab/README.md); [data/datasheets/grothe_2014_fig4_22_lipped_flow.csv](../../../data/datasheets/grothe_2014_fig4_22_lipped_flow.csv)

### B-058 Grothe's residual flow (Eq. 4.29) on the instrument
- date: 2026-12-07   instrument: bassoon
- hypothesis: the lipped reed's residual flow once closed (q_res = 1.138e-9 dp + 2.89e-6 m^3/s) softens the pp.
- family: the flow law, film, leak
- depth: lumped reed
- method: `BassoonReed.leak_scale` (off; test `test_residual_flow_is_grothes`); `bassoon_reed_lab.py leak --variants leak1 leak0.5 leak2` (180 runs, 268 s).
- result: "today | 44 | 0.13 | -6.9 (-16.9) | +15.0 / +20.2 | 1.55"; "**leak x 1 (Grothe)** | **45** | 0.13 | **-7.5** (-17.1) | +15.1 / **+18.9** | 1.43"; "leak x 2 | 43 | 0.12 | -7.7 | +14.5 / +18.1 | 1.34". "a small step the right way ... and no lever: the reed still shuts 13 % of the cycle" (reed_lab/README.md "Grothe's residual flow on the instrument").
- verdict: falsified (as a lever)
- why: n/a.
- retry only if: record gives none.
- invalidated later?: no. The shell version is B-073 (lateral gaps, fitted).
- links: [reports/woodwind/bassoon/reed_lab/leak.json](../../../reports/woodwind/bassoon/reed_lab/leak.json); [tutti/woodwind/bassoon_reed.py](../../../tutti/woodwind/bassoon_reed.py) (`leak_scale`)

### B-059 Grothe's hysteresis built as friction (variants x, H, X, L)
- date: 2026-12-07   instrument: bassoon
- hypothesis: Coulomb friction at the blades' lateral contacts (size D / 2 el(S) + a spring), D = 1 kPa, is the wall.
- family: reed closing / contact / seam (friction); magic forces
- depth: lumped reed
- method: `bassoon_reed_dyn.py fric` (static: closes "993-1001 Pa later" rising than falling at pM 3, 6, 10 kPa); `two --dyns pp` 20 notes, 240 runs, 340 s.
- result: "the wall as heard (`o0.45_w0.15_n3`, one setting) | 11 | **0** | 0.70 | -16.6 (-16.6) | +0.4 / +1.5"; "**D = 1 kPa (Grothe)** (`x1`) | 10 (9 silent) | 0.15 | 1.30 | -8.3 | +13.3 / +16.4"; "the wall's embouchure (`o0.45_x1`) | 19 | 0.15 | 1.37 | -8.6 (-17.3) | +13.1 / +16.6"; "D = 2 kPa ... | 1, 1 (18 silent)". "**Friction is not the wall.** It does push the closing reed open by the right amount, but it holds the shut reed shut just as hard ... It is a loss ... so it raises the threshold" (reed_lab/README.md "The hysteresis as friction").
- verdict: falsified
- why: friction is dissipative; the inverse's force is conservative.
- retry only if: "if it is viscoelastic it is the two-rate reed, heard as 'struggling'" (same section).
- invalidated later?: no. The design had predicted it (REED_LAB_DESIGN.md 1.5: "it would raise the threshold and make the onset more abrupt"). Reader D's H1 (hysteresis on the seam) repeats the idea at shell depth.
- links: [reports/woodwind/bassoon/reed_lab/README.md](../../../reports/woodwind/bassoon/reed_lab/README.md); [scripts/woodwind/bassoon_reed_dyn.py](../../../scripts/woodwind/bassoon_reed_dyn.py); commit bd9ef6f

### B-060 D1: the blade as a shell, fitted to Grothe's reed
- date: 2026-12-07   instrument: bassoon
- hypothesis: one blade as an orthotropic shallow (Marguerre) shell with Ewell's thickness field, fitted to two of Grothe's numbers, is a usable reed model.
- family: stiffness, material, cane, scrape; reed closing
- depth: shell (deep) reed
- method: `tutti/woodwind/depth/reed_shell.py` (Morley bending, six-node membrane, arch coupling); tests vs Leissa, Timoshenko, rigid rotations (`tests/woodwind/test_bassoon_reed_shell.py`); `scripts/woodwind/bassoon_reed_shell.py d1` (~8 min) -> `d1.json`; E along and thickness scale fitted to 1306 Hz and gamma S0 / pM = 1.31 mm^2/kPa; loss factor to Qr 4.3.
- result: "rails free in plane ... | 1.07 / 0.27 GPa | 1.52 (0.33 / 0.64 / 0.90 / 1.05 mm) | 0.23 | 68.5 mm^2"; "rails held in plane | 0.14 / 0.04 GPa | 1.92 | 0.23 | 50.2"; "**Sr is 2.6 x Grothe's (outside his x 2).** ... Open"; "Holding the rails in plane changes the modulus 8 x" (deep_reed/README.md "D1").
- verdict: inconclusive (fit converged; Sr fails V5; targets later found mixed)
- why: n/a.
- retry only if: the clamp and outline of Grothe's reed are known (not printed).
- invalidated later?: yes in part: "D1-D2's targets were the lipped reed" (deep_reed/README.md "A correction", 2026-12-08): 1306 Hz / Qr 4.3 are the free blades, the 1.31 mm^2/kPa compliance the lipped reed.
- links: [reports/woodwind/bassoon/deep_reed/README.md](../../../reports/woodwind/bassoon/deep_reed/README.md) "D1"; [tutti/woodwind/depth/reed_shell.py](../../../tutti/woodwind/depth/reed_shell.py); [scripts/woodwind/bassoon_reed_shell.py](../../../scripts/woodwind/bassoon_reed_shell.py); [reports/woodwind/bassoon/deep_reed/d1.json](../../../reports/woodwind/bassoon/deep_reed/d1.json); commit 1c12be9

### B-061 D2: the shell's closing with contact
- date: 2026-12-07   instrument: bassoon
- hypothesis: with contact (active set on the mid-plane) the shell closes from the corners inward and bends the law toward Grothe's gamma 1.47.
- family: reed closing / contact / seam / slit geometry
- depth: shell (deep) reed (static)
- method: `bassoon_reed_shell.py d2` (~1 min) -> `d2.json`; uniform pressure.
- result: "Grothe (Fig. 4.13 model (c)) | 8.44 mm^2 / 9.5 kPa / 1.47 | 3.78 / 1.94 / 0.56 mm^2"; "rails free (any ratio 0.05-1) | 8.52 / 7.06-7.16 / 1.18-1.20 | 3.21 / 0.83-0.89 / 0.03-0.06"; "rails held | 8.57 / 8.12 / **1.43** | 3.22 / 1.17 / 0.18". "**The slit closes from the corners inward**, as Grothe saw (Fig. 4.12), and nothing imposes it"; "V1's pass (pM within 5 %) is missed by 15 % at best" (deep_reed/README.md "D2").
- verdict: verified (corner-inward closing emerges); V1 failed
- why: the arch's geometry.
- retry only if: n/a.
- invalidated later?: compared a bare (unlipped) shell with the lipped law (correction 2026-12-08); "rails held in plane" later judged "absurd" (overnight table: bare mode 3922 Hz, F(0.25 mm) 501 N), so gamma 1.43 rests on a boundary later rejected.
- links: [reports/woodwind/bassoon/deep_reed/README.md](../../../reports/woodwind/bassoon/deep_reed/README.md) "D2"; [reports/woodwind/bassoon/deep_reed/d2.json](../../../reports/woodwind/bassoon/deep_reed/d2.json)

### B-062 The correction: D1-D2's targets were the lipped reed (and new digitizations)
- date: 2026-12-08   instrument: bassoon
- hypothesis: (check) which of Grothe's numbers are the bare reed and which the lipped.
- family: measure/tool
- depth: measure/tool
- method: thesis re-read; Figs. 4.12, 4.19, 4.20, 4.21 digitized (`digitize_grothe_2014.py fig4_12 fig4_19 fig4_20 fig4_21`).
- result: "Grothe's Fig. 4.13-4.16 law and Table 3.2's compliance are the reed under his artificial lip; the bare reed (Fig. 4.19 (b) at F = 0) opens h0 1.37-1.41 mm (S ~12.5 mm^2), and Table 3.2's 1306 Hz / Qr 4.3 are the free blades on the impedance head"; "The reed is a Selmer Premium Plastic 270M ... its thickness profile unknown" (deep_reed/README.md "A correction").
- verdict: verified (a correction of the targets)
- why: n/a.
- retry only if: n/a.
- invalidated later?: it qualifies B-003 (the lumped reed's "Grothe reed" is the lipped law) and B-060/B-061.
- links: [reports/woodwind/bassoon/deep_reed/README.md](../../../reports/woodwind/bassoon/deep_reed/README.md) "A correction"; commit 16c7e85

### B-063 V3: both blades under Grothe's lip (`reed_shell.Pair`)
- date: 2026-12-08   instrument: bassoon
- hypothesis: the two blades (sym + anti) under a cushion lip reproduce his lip rig (Fig. 4.19) at five lip places from one fit.
- family: embouchure (force, place); reed closing
- depth: shell (deep) reed (static)
- method: `bassoon_reed_shell.py rig2` / `lipped` -> `rig2.json`, `lipped.json`; lip a cylinder (6.5 mm) over a Winkler cushion k_f, displacement-controlled.
- result: "**cushion k_f 1e8 Pa/m, Selmer outline, ratio 0.25 (E 1.94 GPa, scale 1.07)** | (slip) | **2.0 / 2.5 / 3.0 / 3.8 / 4.6** | **0.04-0.11 / 0.08-0.13** | **3.6 / 5.1 / 7.3**" against measured "1.8 / 2.5 / 3.0 / 3.8 / 4.7" and "4.1 / 5.1 / 7.4"; "the seams must slip (tied seams are 5 x too stiff)" (deep_reed/README.md "V3").
- verdict: verified (V3 (a) passes)
- why: n/a.
- retry only if: n/a.
- invalidated later?: no; later re-passed at k_f 1e9 with the seam (B-067).
- links: [reports/woodwind/bassoon/deep_reed/README.md](../../../reports/woodwind/bassoon/deep_reed/README.md) "V3"; [reports/woodwind/bassoon/deep_reed/rig2.json](../../../reports/woodwind/bassoon/deep_reed/rig2.json), lipped.json; commit 16c7e85

### B-064 V1 under the lip and V4 fail; the levers inside the shell
- date: 2026-12-08   instrument: bassoon
- hypothesis: the lip-fitted shell reproduces Grothe's lipped law (Fig. 4.20) and lipped resonance (Grothe 2012 Fig. 4).
- family: stiffness, material; reed closing; embouchure
- depth: shell (deep) reed
- method: `bassoon_reed_shell.py lipped`; levers: cross-wise modulus, G, cushion k_f 1e8-1e9, thicker tip, a seal, a rail spring.
- result: pM "2.28 (4.62)", "4.20 (6.87)", "6.16 (8.82)", "7.93 (10.87)" at h_inf 0.3 / 0.6 / 0.9 / 1.2 mm (ours (Grothe)); "pM's slope on h_inf is right (6.3 against his 6.95 kPa/mm); **his ~2 kPa offset is missing**"; "**The ratio pM(0.9 mm) / the lip's initial slit stiffness is 1.2-1.55 for every lever tried, Grothe 2.36**"; "**V4 fails the same way**: the lipped resonance ... is 1.43-1.46 kHz ... Grothe 2012 Fig. 4 1.79-1.84 kHz" (deep_reed/README.md "V3", the V1 table).
- verdict: falsified (V1, V4 fail)
- why: "the fitted shell is ~1.5-2 x too compliant under pressure".
- retry only if: superseded by the seam band (B-067).
- invalidated later?: superseded by B-066/B-067.
- links: [reports/woodwind/bassoon/deep_reed/README.md](../../../reports/woodwind/bassoon/deep_reed/README.md)

### B-065 D3 first pass: the shell on the tube
- date: 2026-12-08   instrument: bassoon
- hypothesis: the rig-fitted shell plays the tube without slamming.
- family: reed closing; stiffness
- depth: shell (deep) reed
- method: `tutti/woodwind/depth/shell_reed.py` (Pair linearised under the lip, 24 modes + static shapes, 38 dofs, contact penalty on the tip row, Newmark average acceleration at 96 kHz) patched into `simulate` by `scripts/woodwind/bassoon_shell_play.py` (~18 s a note); shell pumping 1.55 cm^3, no lump.
- result: "**20 pp notes: 5 whole (A#1, B1, C2, D#2, F2; D#2 54 c flat), 6 in other regimes ... 9 silent (G#2-F3 but C#3).** The sounding ones never shut ... but are loud (re main's ff -4 to -11 dB ...) and bright (A#1, D#2: > 1 / > 2 kHz +13-16 / +17 dB re TinySOL)"; "The silent ones are blown shut statically ... That is V1's pM shortfall, heard" (deep_reed/README.md "D3, first pass").
- verdict: superseded (invalidated by the reduction bug; rerun)
- why: V1's pM shortfall.
- retry only if: n/a.
- invalidated later?: **yes**: "These runs lacked the static shapes: the reduction's orthonormalisation dropped them, fixed in 9062681. Rerun (rig2_fixred in play.json): 5 / 20 whole, 8 silent, the sounding ones shut 10-47 % of the time, > 1 / 2 kHz +13.0 / +16.6 dB re TinySOL" (same section). The rerun itself is a tip-row contact grid that was not rerun with `quasi_static_hz` ("today's shell's D3 grid may carry it too; not rerun").
- links: [reports/woodwind/bassoon/deep_reed/README.md](../../../reports/woodwind/bassoon/deep_reed/README.md) "D3, first pass"; [reports/woodwind/bassoon/deep_reed/play.json](../../../reports/woodwind/bassoon/deep_reed/play.json); [tutti/woodwind/depth/shell_reed.py](../../../tutti/woodwind/depth/shell_reed.py); [scripts/woodwind/bassoon_shell_play.py](../../../scripts/woodwind/bassoon_shell_play.py); commit 16c7e85, fix 9062681

### B-066 Overnight: what the shell was missing under pressure (the levers that failed)
- date: 2026-12-08   instrument: bassoon
- hypothesis: the missing ~2 kPa is the reed's stiffening as the lip closes the slit (Grothe's c0 = kappa S_inf / pM halves from h 1.2 to 0.3 mm), and some shell change gives it.
- family: reed closing / contact / seam; stiffness
- depth: shell (deep) reed (static)
- method: `scripts/woodwind/bassoon_reed_seam.py` -> `seam.json`; ideas: large deflection (`Pair.solve(large=True)`), the decomposition, tied antisymmetric seams, rails held / clamped, a rocking seam, Tables 4.1-4.2 vs Fig. 4.20 (idea 5).
- result: target c0 "**0.79 / 1.16 / 1.35 / 1.47 mm^2/kPa at h_inf 0.3 / 0.6 / 0.9 / 1.2 mm**"; "today's shell ... | ~1.7 flat"; "large deflection ... | 1.76-1.83 (linear 1.66-1.71) | softens: falsified"; "the antisymmetric seams tied | 1.58 / 1.69 | no help"; "the rails held in plane | the bare mode 3922 Hz, F(0.25 mm) 501 N | absurd"; "the rails clamped ... | 0.79-0.80 / 0.96 / 1.27, flat ... | the right size when tight, but at every h"; "a rocking seam ... | needs a seam 2.5-4 mm wide | falsified"; "Tables 4.1-4.2 vs Fig. 4.20 ... | the same reed state; the target stands". "the stiffening is mechanical (Grothe 2012 has no flow), so the gap's air (idea 2) is not it" (deep_reed/README.md "Overnight", "Ideas tried").
- verdict: falsified (each lever) / verified (target re-read)
- why: the stiffening must engage with the lip.
- retry only if: not tried: thickness profile (idea 1), gap's air (idea 2), rate-dependent modulus (idea 4).
- invalidated later?: no.
- links: [reports/woodwind/bassoon/deep_reed/README.md](../../../reports/woodwind/bassoon/deep_reed/README.md) "Overnight"; [scripts/woodwind/bassoon_reed_seam.py](../../../scripts/woodwind/bassoon_reed_seam.py); [reports/woodwind/bassoon/deep_reed/seam.json](../../../reports/woodwind/bassoon/deep_reed/seam.json); commits 9062681, c2825c4

### B-067 The seam band (V1, V3, Fig. 4.12, V4 nearly)
- date: 2026-12-08   instrument: bassoon
- hypothesis: the blades meeting the rail over a narrow band (inner face rising at slope s over width e) gives the stiffening as the contact spreads in.
- family: reed closing / contact / seam / slit geometry
- depth: shell (deep) reed (static, then dynamic)
- method: `reed_shell.Blade.seam_m / seam_slope / seam_power`, `Shell.seam_rows`, `band_contact`; `bassoon_reed_seam.py screen` / `full 0.45 0.09 --refit` (E along 1.671 GPa, thickness x 1.139, k_f 1e9).
- result: screen "0.45 / 0.09: c0 0.81 / 1.10 / 1.48 / 1.52"; refitted pM "4.32 (4.11 / 5.08)", "6.34 (6.20 / 7.11)", "8.49 (8.28 / 9.14)", "10.18 (10.37 / 11.18)"; "**V1 passes** on the decreasing branch (within 5 %)"; Fig. 4.12 width "11.9 / 12.6 / ... / 13.5 mm (Grothe 11.4 / 12.1 / ... / 13.5)"; "**V3 passes at k_f 1e9**"; "Off: kappa at 0.6 (1.30), the lip's dF/dp (43-59, low edge of 60-100)"; "**V4 nearly** ... +12 / +9 / -1 / -7 / -9 / -9 / -8 / -4 / +2 %"; "e and s are **unsourced geometry** (provisional: fitted by sweep against several of Grothe's checks; no measurement of a bassoon reed's seam is known to us)" (deep_reed/README.md "The seam band").
- verdict: verified against the rig (V1, V3, Fig. 4.12; V4 within 12 %); geometry unsourced; not a default (deep scripts only)
- why: pinned rails at a loose embouchure, clamped at a tight one.
- retry only if: a measured seam geometry (none known).
- invalidated later?: no. Open: V4's resonance keeps rising where Grothe's plateaus ("something there adds mass or a different measure ... Open").
- links: [reports/woodwind/bassoon/deep_reed/README.md](../../../reports/woodwind/bassoon/deep_reed/README.md) "The seam band"; [tutti/woodwind/depth/reed_shell.py](../../../tutti/woodwind/depth/reed_shell.py); [reports/woodwind/bassoon/deep_reed/seam.json](../../../reports/woodwind/bassoon/deep_reed/seam.json); commit 9062681

### B-068 The contact chatter fault and `ShellReed.quasi_static_hz`
- date: 2026-12-08   instrument: bassoon
- hypothesis: (bug) the band contacts flip on Newmark's undamped ringing of modes far above Nyquist.
- family: measure/tool (numerics)
- depth: shell (deep) reed
- method: penalty 1e5 / 1e6 / 1e7; modes above 20 kHz held quasi-static (`--qs-hz 2e4`).
- result: "at the penalty 1e6 N/m 7-20 band vertices changed state every step (1e5: 0.4), and the penalty's damping then ate the note (the rig's pp: 12 / 20 whole at 1e5, 0 / 20 sounding at 1e6)"; with qs "churn 0.1-0.4 a step at any penalty ... E2 / G2 / C3 pp level -17.2 / -20.6 / -21.05 dB at 1e6, -17.4 / -20.7 / -21.07 at 1e7"; "The penalty 1e5 was also 14 % soft on the seam's static clamp"; "**Every band contact run before this (the rf45_09 grid below, the seam45_09 grid) chattered**; the converged runs are rig_qs and player_qs. (The tip row's contact rides the same stepping: today's shell's D3 grid may carry it too; not rerun.)" (deep_reed/README.md "The contact on the tube").
- verdict: verified (a numerical fix); `quasi_static_hz` is not `ShellReed`'s default (None in `shell_reed.py`), passed by `--qs-hz`
- why: Newmark's average acceleration has spectral radius 1 at Nyquist.
- retry only if: n/a.
- invalidated later?: it **invalidates** the rf45_09 and seam45_09 grids; the rf45_09 numbers are still quoted ("12 / 20 pp whole, V9 +1.1 / +0.3 dB; the same picture").
- links: [reports/woodwind/bassoon/deep_reed/README.md](../../../reports/woodwind/bassoon/deep_reed/README.md); [tutti/woodwind/depth/shell_reed.py](../../../tutti/woodwind/depth/shell_reed.py); commit ebe9708

### B-069 V8: the player's lips as bodies on the shell
- date: 2026-12-08   instrument: bassoon
- hypothesis: (the design's rank-1 hypothesis, its sinking rung) a player's two human lips (Gazengel) make the bassoon reed 2-3 x stiffer fast than slow over 300-1000 Hz; the rig's glycerin lip doesn't.
- family: lip damping / lip tissue (mass); lag, two-rate
- depth: shell (deep) reed (frequency domain)
- method: `ShellReed.lip_body`; `scripts/woodwind/bassoon_reed_player.py v8` (~1.5 min) -> `player.json`.
- result: "one, rigid (the rig's model) | 0.95-0.97 | 0.85-0.90 | 0.51-0.58"; "two, human small (ff's) | 1.33-1.42 | 1.19-1.25 | 0.83-0.96"; "two, human medium / high (mf's / pp's) | 0.97-1.04 | 0.92-1.02 | 0.67-0.86" (slow / fast at 300 Hz / 500 Hz / 1 kHz). "**V8 fails**: no sourced lip makes the reed 1.5 x stiffer for fast motion than for slow ... A body behind the cushion only softens the slow response (its spring in series) ... The two-rate reed has no physical source in the shell"; "Two lips make the reed ~20 % stiffer than one at the same slit and raise its resonance ~60-80 Hz" (deep_reed/README.md "V8").
- verdict: falsified
- why: the lip body's spring sits in series behind the cushion.
- retry only if: a lip model other than a lumped body behind a cushion (e.g. the plan's 3D soft-tissue lip, tier 1 "ideas"); record gives none for the lumped body.
- invalidated later?: **yes, in part (B-197, 2026-12-10):** the "retry only if" was met by a lip laid on the blade (a viscous pad in parallel with the spring, Gazengel's damping): the shell is 1.9-3.3 x two-rate with it. V8's verdict holds for a lumped body behind a cushion only.
- links: [reports/woodwind/bassoon/deep_reed/README.md](../../../reports/woodwind/bassoon/deep_reed/README.md) "V8"; [scripts/woodwind/bassoon_reed_player.py](../../../scripts/woodwind/bassoon_reed_player.py); [reports/woodwind/bassoon/deep_reed/player.json](../../../reports/woodwind/bassoon/deep_reed/player.json); commit c2825c4

### B-070 The seam on the tube (rig lip, player, lip place 7 / 12 mm); V9, V6
- date: 2026-12-08   instrument: bassoon
- hypothesis: the rig-validated seam shell plays a real pp on the tube.
- family: reed closing / seam; embouchure (two lips, seal, place)
- depth: shell (deep) reed
- method: `bassoon_shell_play.py run --dyns pp mf ff gsoft gloud --tag rig_qs --k-lip 1e9 --seam 0.45 0.09 1 --refit 1.671 1.1392 --k-contact 1e6 --qs-hz 2e4` (~15 min); player: `--two-lips --body "human auto" --seal`; `--x-lip 7` / 12. V9 = Grothe 2015's softest / loudest settings; V6 = G2 edges vs Ishibashi.
- result: "seam, rig lip (rig_qs) | 12 / 20 | 10 | 7 | -5.4 | +12.8 / +17.6 | 0.00-0.02"; "seam, player ... (player_qs) | 10 | 12 | 14 | -7.4 | +15.0 / +19.3 | 0.00-0.03"; "at 7 mm (player_qs_x7) | 9 | | 8 | -5.5 | +11.9 / +12.5 | 0.00"; "at 12 mm | 10 | | 15 | -7.2 | +15.6 / +19.9"; "**V9 passes.** At Grothe's softest settings our reed pressure is +1.6 dB (median; -2.6..+3.5) of his artificial mouth's, at his loudest +0.1 dB (-2.3..+2.8), every note; the mean flow 0.65 of his"; "**The seam no longer slams**: the shut share is 0.00-0.03 at pp ... (its minimum 0.01-0.07 of today's S0), as the real one does"; V6: "the player's 0.44 / 0.42 / 0.19 and 0.25 / 0.18 / 0.18: **the player's edges are Ishibashi's at both ends**"; "**pp is still 10 dB too near ff and ~15 dB too bright above 1 kHz**"; "The tuning is off (C2 / E2 +30-40 c, E3 -70..-130 c, F3 +50-80 c at pp)" (deep_reed/README.md "The seam on the tube").
- verdict: verified (V9 vs Grothe's artificial mouth; V6) / falsified for the pp
- why: the human pp is played at the artificial mouth's softest settings, which the reed reproduces.
- retry only if: a mechanism outside the replicated rig (the user's call: B-072, then reader D's H-items).
- invalidated later?: no (these are the converged qs runs).
- links: [reports/woodwind/bassoon/deep_reed/README.md](../../../reports/woodwind/bassoon/deep_reed/README.md) "The seam on the tube"; [reports/woodwind/bassoon/deep_reed/play.json](../../../reports/woodwind/bassoon/deep_reed/play.json); [scripts/woodwind/bassoon_shell_play.py](../../../scripts/woodwind/bassoon_shell_play.py); commit ebe9708

### B-071 Where the pp gap is (not) made (seam opening vs Ishibashi; the range set inside)
- date: 2026-12-08   instrument: bassoon
- hypothesis: (diagnosis) the seam's remaining pp excess is the reed's motion, the path, or the dynamic range inside the reed.
- family: reed closing; the passive path; measure/tool
- depth: shell (deep) reed
- method: seam opening / probe pressure vs Ishibashi Fig. 12 at C2 / E2; level and reed-pressure ranges.
- result: "the seam's opening at C2 +4.5 / +7.9 / +9.6 dB at 1-2 kHz pp / mf / ff (today's reed +10 / +16 / +19), E2 within -9..+7 dB everywhere; the probe pressure darker than his at every band and dynamic"; "The radiated excess above 1 kHz is the same for today's reed, the old shell and the seam (+13 dB at pp)"; "**But the excess depends on the dynamic**: +12.8 dB at pp, +4.5 at ff (rig_qs), so a linear path from the reed to the room can't hold all of it; ~8 dB of it is the real pp being darker against its own ff than ours"; "**The range is set inside**: pp - ff of the reed pressure's rms -5.6..-5.8 dB (median), the radiated level -5.4..-7.4 dB; TinySOL -17.3" (deep_reed/README.md "Where the pp gap is (not) made"). The README calls Ishibashi's reference "Ishibashi & Idogawa's player"; it is artificially blown (silicone-rubber lips; ishibashi_1985.provenance.yaml).
- verdict: verified (in model; against an artificial-mouth reference, see section 6)
- why: n/a.
- retry only if: n/a.
- invalidated later?: no.
- links: [reports/woodwind/bassoon/deep_reed/README.md](../../../reports/woodwind/bassoon/deep_reed/README.md); commit 1ba12c6

### B-072 The shell's onset sweeps: inverse at every embouchure
- date: 2026-12-08   instrument: bassoon
- hypothesis: some embouchure (pp's lip, ff's loosest lip, the player's two lips) gives the seam shell a direct onset.
- family: embouchure; reed closing
- depth: shell (deep) reed
- method: `scripts/woodwind/bassoon_shell_onset.py --jobs 14` (~6 min) -> `onset.json`; each breath a run from rest; 0.2 kPa then 0.02 kPa steps at E2 / A#1.
- result: "At A#1 / E2 / G2 / C3 every note jumps from silence to pr_rms / pm 1.0-1.7 with the opening falling to 0.00-0.09 of its rest each cycle, within one 0.2 kPa step; in 0.02 kPa steps at E2 (0.82-0.98 kPa) and A#1 (1.22-1.38) there is no small-amplitude state ... (E2 sounds at 0.94 and not at 0.98: the bistable band of an inverse Hopf)"; "The same at the loosest lip ... and under the player's two lips"; "Grothe's artificial mouth at its softest in-tune settings sits at the same place: his pr_rms / pm 1.0-1.3 ... **The rig can't play a non-beating pp either, and our reed replicates the rig.** The human pp is outside what was replicated" (deep_reed/README.md "The onset is inverse").
- verdict: falsified (no direct onset)
- why: (later, reader D's hb: the higher resonances reach threshold first for any quasi-static reed).
- retry only if: the reed's response becomes frequency-dependent (reader D).
- invalidated later?: no.
- links: [reports/woodwind/bassoon/deep_reed/README.md](../../../reports/woodwind/bassoon/deep_reed/README.md); [reports/woodwind/bassoon/deep_reed/onset.json](../../../reports/woodwind/bassoon/deep_reed/onset.json); [scripts/woodwind/bassoon_shell_onset.py](../../../scripts/woodwind/bassoon_shell_onset.py); commit 1ba12c6

### B-073 V2: the lipped flows (Fig. 4.22) and the lateral gaps' flow (`side_leak`)
- date: 2026-12-08   instrument: bassoon
- hypothesis: the shell with Bernoulli through the tip reproduces Grothe's lipped flows; the excess near closure (lateral gaps) as a fitted flow area changes the onset.
- family: the flow law, film, leak, Bernoulli
- depth: shell (deep) reed
- method: `bassoon_reed_seam.py v2` -> `seam.json`; `ShellReed.side_leak` (a S / (S + c), off by default); on the tube `--leak 0.453 0.128` (onset.json "rig_leak").
- result: "today's shell (k_f 1e8) | ... | 39-75 (12-97)"; "the seam | 0.408 / 0.415, 0.182 / 0.160, 0.059 / 0.052 | 12-31 (3-40)"; "Grothe's own model ... | | 3-12"; "from ~0.6 pM the measured flow is 2-5 x ours (curve 1 at 8.9 kPa: 90 against 32 ml/s ...)"; "Fitted as a S / (S + c): **a 0.453 mm^2, c 0.128 mm^2** (provisional: fitted to Fig. 4.22), the rms 27.7 -> 12.6 ml/s"; on the tube "**the onset stays inverse** (A#1 / E2 / G2 / C3 jump to pr_rms / pm 1.1-1.5 at threshold)" (deep_reed/README.md "V2").
- verdict: falsified (as a pp lever); V2 improved but not passed (the design's pass: rms under 9 ml/s)
- why: "The flow near closure is not what makes a quiet pp."
- retry only if: record gives the deep-reed candidates (a) the flow law beyond the lateral leak (head loss, recovery), (b) vocal tract, (c) cane, (d) the passive path's dynamic-independent part.
- invalidated later?: no.
- links: [reports/woodwind/bassoon/deep_reed/README.md](../../../reports/woodwind/bassoon/deep_reed/README.md) "V2"; [reports/woodwind/bassoon/deep_reed/seam.json](../../../reports/woodwind/bassoon/deep_reed/seam.json), onset.json; commit accc25d

### B-074 The gap's viscous film on the shell (`ShellReed.film_rows`) (overlap with reader D)
- date: 2026-12-08 (afternoon, committed in e762b42, after this slice's end)   instrument: bassoon
- hypothesis: the slit's viscous film at pp openings (Grothe 2014 pp. 72-81: Poiseuille below ~0.3 mm), resolved over the tip rows with its pressure on the inner faces, changes the onset (the human README's "untried, sourced" lever).
- family: the flow law, film, leak, Bernoulli
- depth: shell (deep) reed
- method: `bassoon_human_loop.py` reeds `film_mu{1,10,100,1000}` and `_nosq` (`film_rows` 4, `film_mu_x`); onset tables `reports/woodwind/bassoon/film/onset_film_mu*.txt`, logs `log_film_mu*.txt` (A#1, E2, G2, D3, F3 at pm 1.0-1.8 kPa).
- result: "The real viscosity (`film_mu1`): the reed stops shutting (open_min 0.04-0.11) but the onset still jumps and the low notes stay +11..+18 dB too bright. Exaggerated (x10-1000) the shell's film is numerically unstable (NaN, swings of 38-4947 pm: `film/onset_film_mu*.txt`); the sweep was stopped. Not pursued: a static change (../hb/README.md section 2)" (overbite/README.md "The gap's viscous film"). onset_film_mu1.txt: e.g. "E2 pp ... 1.20 ... note +22 | 0.00 0.08 | 1.12 | -20.6 ... +11.2 +14.1"; "A#1 ... 1.40 ... note +2 | 0.00 0.06 | 0.99 | -25.2 ... +14.2 +17.1". `log_film_mu100_nosq.txt` and `onset_film_mu100_nosq.txt` are empty files (0 bytes).
- verdict: falsified at real viscosity (onset still jumps); inconclusive for exaggerated viscosity (numerical failure, not physics)
- why: hb/README.md section 2: "With a quasi-static reed the first resonance to go unstable is the tallest peak, whatever the static law" (reader D).
- retry only if: the film's numerics are stabilised and a reed with a frequency-dependent response is in place (reader D's conditions); (proposed) the x10-1000 sweep was never a valid test.
- invalidated later?: n/a. It contradicts CLAUDE.md's "the untried sourced lever is the slit's viscous film" (section 6).
- links: [reports/woodwind/bassoon/overbite/README.md](../../../reports/woodwind/bassoon/overbite/README.md); [reports/woodwind/bassoon/film/onset_film_mu1.txt](../../../reports/woodwind/bassoon/film/onset_film_mu1.txt); [scripts/woodwind/bassoon_human_loop.py](../../../scripts/woodwind/bassoon_human_loop.py); [tutti/woodwind/depth/shell_reed.py](../../../tutti/woodwind/depth/shell_reed.py); commit e762b42

### B-075 The overbite and the lips' corners squeezing the sides (overlap with reader D)
- date: 2026-12-08 (afternoon, e762b42)   instrument: bassoon
- hypothesis: the user's questions: an upper lip offset (overbite) or the mouth's corners squeezing the rails give the pp.
- family: embouchure (overbite, two lips, corners' pressure)
- depth: shell (deep) reed
- method: `bassoon_shell_play.overbite_lips` / `overbite_at_h`; `scripts/woodwind/bassoon_overbite_statics.py E2 <ob> 0.25,0.5,1.0` -> `statics_E2_ob*.txt`; tube E2 via `bassoon_human_loop.py tract --reed ob0s50`; `scripts/woodwind/bassoon_side_squeeze.py E2 match large`.
- result: overbite: "rig (one lip) | 3.87 | 4.25 | 1.22"; "0 | 2.6+0.3 / 2.0+0.8 / 1.4+1.4 | 5.00-5.25 | 1.20-1.28"; "8, 12 | as the rig | 4.25-4.50 | 1.24-1.34"; on the tube "a note at 1.2 / 1.8 kPa, swing 1.54-1.57 pm, +14-16 dB over TinySOL's brightness above 1 kHz: as the rig". Side squeeze: "0-8 N a side moves the slit's 10 % closing from 4.0 to 4.5-5.0 kPa, and the lip must press 4.1 -> 15.3 N to keep the slit ... No pp lever" (overbite/README.md). Offsets and shares provisional.
- verdict: falsified
- why: static-law changes (hb/README.md section 2).
- retry only if: record gives none.
- invalidated later?: n/a.
- links: [reports/woodwind/bassoon/overbite/README.md](../../../reports/woodwind/bassoon/overbite/README.md); [scripts/woodwind/bassoon_overbite_statics.py](../../../scripts/woodwind/bassoon_overbite_statics.py); [scripts/woodwind/bassoon_side_squeeze.py](../../../scripts/woodwind/bassoon_side_squeeze.py)

---

### B-101 H0: the human target (four sets, per note, pp / mf / ff)
- date: 2026-12-08   instrument: bassoon
- hypothesis: a per-note target from several human sets, with their levels checked as playable ranges, says what a human pp is (level, darkness, growth) so every later item can be judged on it.
- family: measure/tool (target); the passive path (radiation cancels in a difference on one note)
- depth: measure/tool
- method: `scripts/woodwind/bassoon_human.py target` (~1 min; `reports/woodwind/bassoon/human/target.json`, `h0_target.txt`). TinySOL, Iowa (M. Wharton, Fox 601, anechoic), RWC (Heckel), Philharmonia; first register Bb1-F3 (20 notes). Sustain rms level re the same set's ff of the same note; band tilt (`bassoon_reed_to_room.band_tilt`, harmonics at 1-1.4 / 2-4 kHz re < 500 Hz) and its growth pp -> ff; energy above 1 / 2 kHz (`bassoon_pp_probe.hf_measures`) re TinySOL's same note and dynamic. Every segment's pitch checked. Levels validity checked by noise floors per dynamic. Ours: today's default reed and the seam (`rig_qs`).
- result (human/README.md "H0. The human target", h0_target.txt): pp re ff TinySOL -17.3 [-18.9, -16.6], Iowa -12.9, RWC -11.1, Philharmonia -6.5; humans' median **-12.0 (-6.5..-17.3)**; ours default -5.8 [-7.0, -5.2], seam -7.2 [-8.0, -6.1]. 1-1.4 kHz growth pp -> ff: TinySOL +12.2 [+7.6, +15.4], Iowa +13.9, RWC +17.3, Philharmonia +10.3; humans **+13.1 (+10.3..+17.3)**; ours +2.4 / +0.7. 2-4 kHz growth humans +16.3 (+11.4..+19.1); ours +4.8 / -1.1. pp > 1 kHz re TinySOL's pp: humans -0.3 (-7.3..0); ours +9.5 / +9.3. pp > 2 kHz: humans +0.7; ours +17.1 / +19.5. ff > 1 kHz re TinySOL's ff: humans -2.3 (-4.6..+2.3); ours +2.4 / +2.4. Notes whole at pp and ff: TinySOL 18, Iowa 19, RWC 20, Philharmonia 18; default 9, seam 6. The reed pressure's own pp re ff: default -5.4, seam -5.7 (35 mm); humans "unknown (no source)". **The target stated**: "pp -11 to -17 dB re ff ... the 1-1.4 kHz band growing +10 to +17 dB ... the pp as dark as TinySOL's within ~5 dB above 1 and 2 kHz"; "Our ff is already in the humans' band ... The fault is the pp alone: ours is a quieter ff, as bright as ff."
- verdict: verified (as a target: four independent recordings; TinySOL / Iowa levels shown not normalized)
- why: noise floors equal across dynamics (TinySOL pp -69 / mf -67 / ff -64 dBFS; Iowa -70.5 / -68.6 / -71.0) so the levels are as played; Philharmonia "yes, probably" (floors -52.9 / -52.7 / -51.4, MP3 64 kbit/s); RWC "uncertain by ~5 dB" (digital-silence gate; a fixed gate with F raised ~5 dB would make pp re ff ~-6).
- retry only if: a new set (e.g. a measured in-reed pp) or the upper register is needed; record gives none otherwise. (proposed) re-run when a set is added, or with the band tilt on the 1.4-2 / 2-4 kHz bands the later live ear uses.
- invalidated later?: no. Extended to B4 in db2330c (B-140), "the summary (H0's table) is over the first register as before and unchanged".
- links: [reports/woodwind/bassoon/human/README.md](../../../reports/woodwind/bassoon/human/README.md) (H0), [reports/woodwind/bassoon/human/h0_target.txt](../../../reports/woodwind/bassoon/human/h0_target.txt), [reports/woodwind/bassoon/human/target.json](../../../reports/woodwind/bassoon/human/target.json), [scripts/woodwind/bassoon_human.py](../../../scripts/woodwind/bassoon_human.py); commit 9e4b85b

### B-102 H0: the human's internal pp - ff (literature search)
- date: 2026-12-08   instrument: bassoon
- hypothesis: a source gives a human's in-reed (mouthpiece) pp - ff, to set against our reed pressure's 5.4-5.7 dB.
- family: measure/tool (target); breath, vocal tract, player loops
- depth: measure/tool
- method: read Fuks & Sundberg 1996 / 1999, Fuks 1998 (thesis), Ishibashi & Idogawa 1985 (page images).
- result (human/README.md "The human's internal range"): "**No source gives it.**" Fuks & Sundberg tabulate only mouth pressures; "Bn1's breath pp -> ff is x 1.9 at Bb1 (1.3 -> 2.5 kPa) and x 1.7 at F3 (2.2 -> 3.7 kPa): **the human makes 11-17 dB radiated from the same x 1.7-1.9 in breath on which our reed makes 6-7.**" Fuks 1998: "at a constant embouchure, more pressure gives a softer tone" (qualitative). Ishibashi & Idogawa: artificial mouth loud / soft changed the bocal-entrance pressure "by only 3-5 dB"; rest openings 1.1-1.2 mm loud, 0.8 mm soft. "every internal number we have is a rig's ... and every human number is radiated."
- verdict: inconclusive (no source)
- why: no measured human in-reed pressure at pp exists in the sources gathered.
- retry only if: a measured pressure inside a player's reed at pp and ff is found (record: "That would need a measured human pp (a pressure in a player's reed at pp), which H0 found no source for").
- invalidated later?: no
- links: [reports/woodwind/bassoon/human/README.md](../../../reports/woodwind/bassoon/human/README.md) ("The human's internal range"); commit 9e4b85b

### B-103 H1: playing on the hysteresis (diminuendo on the seam)
- date: 2026-12-08   instrument: bassoon
- hypothesis: an inverse onset is bistable, so a note started louder and tapered survives below its start threshold; the quietest held state before the fold may be a human pp (a player's technique, not new physics).
- family: breath, vocal tract, player loops; embouchure (force)
- depth: shell (deep) reed
- method: `uv run python scripts/woodwind/bassoon_human.py ramp --lips mf pp --fall-s 4 --end-frac 0.25` (24 min on 14 cores; `h1_ramps.json`, `h1_report.txt`, `h1_run.txt`). Seam (`bassoon_shell_onset.SEAM`), b3's tongued attack at Bn1's mf breath, held 0.6 s, breath falling linearly to 0.25 x over 4 s; lip held at the note's mf or pp force; 20 notes x 2 lips; per 0.25 s window.
- result (human/README.md "H1"): "The fold is abrupt. Every note that holds dies inside one window". Table: mf lip 13 / 20 held, quietest **-5.3 dB** re the seam's ff, > 1 kHz +10.5 re TinySOL's pp, 1-1.4 kHz +13.4, opening's min 0.00-0.02 x S0, fold at 0.62 x the mf breath (1.1-2.2 kPa); pp lip 9 / 20, **-9.3 dB**, +10.1, +14.1, 0.01-0.06, fold 0.48 x (0.9-2.2 kPa). "G2-C3 (and B1, C2, D2 at the pp lip) never hold the note". "the quietest held state is 2-8 dB too loud and 10-14 dB too bright, and it still beats."
- verdict: falsified
- why: the held branch is the beating one to the end; the fold sits at or under Fuks's pp breath (Bn1 1.3-2.2 kPa). The quiet non-beating windows first counted were "the note dying, not a state" (the report drops the last window before the break).
- retry only if: record gives none. (proposed) a reed whose onset is direct or graded (hb section 8's three conditions) exists; then the diminuendo is the natural test of its quiet end.
- invalidated later?: no. Near-repeat: today's lumped reed showed the same in pp_regime / b3 (-8.4 dB; human/README.md H1 last line cites it: knew).
- links: [reports/woodwind/bassoon/human/README.md](../../../reports/woodwind/bassoon/human/README.md) (H1), [reports/woodwind/bassoon/human/h1_report.txt](../../../reports/woodwind/bassoon/human/h1_report.txt), [reports/woodwind/bassoon/human/h1_ramps.json](../../../reports/woodwind/bassoon/human/h1_ramps.json), [scripts/woodwind/bassoon_human.py](../../../scripts/woodwind/bassoon_human.py); commit 9e4b85b

### B-104 H2: the player as a closed loop (breath only, ear or lip-feel)
- date: 2026-12-08   instrument: bassoon
- hypothesis: just below the jump the inverse onset has an unstable small cycle; a human listening and moving the breath could hold it where a fixed rig can't.
- family: breath, vocal tract, player loops; players and searches
- depth: shell (deep) reed
- method: `scripts/woodwind/bassoon_human_loop.py player` (`h2_player.json`, `h2_below_ear.txt`, `h2_below_lip.txt`). Player hears the radiated level (latency 0.12 s) or feels the mouthpiece AC (0.04 s), 0.05 s integration, moves only the breath through a 5 Hz muscle bandwidth within 0.7 x Bn1's pp .. Bn1's ff; PI law (30 Pa/dB, 150 Pa/dB/s, error clipped +-6 dB); target -14 dB re the note's ff. Notes A#1, D2, E2, F#2, D3, F3. Latencies provisional (Burnett et al. 1998, Bauer et al. 2006; breath bandwidth from Fuks 1998's vibrato). The lip loop was not built (same latency against the same growth).
- result (human/README.md "H2"): from above, E2 "the breath 2.5 -> 1.13 kPa (the floor), the level down 2 dB, the target never reached"; from below, "every low note grows from silence straight into the beating state; the player then drives the breath to the floor and the note stays there ... at -8 to -11 dB re ff, beating. Ear and lip alike." h2_below_ear.txt: held re ff A#1 -8.6 (octave/note), D2 -8.6, E2 -9.9, F#2 -8.2, D3 -10.7, F3 -7.2.
- verdict: falsified
- why: see B-105 (latency x growth 1-20 e-folds); "Not a matter of gains, nor of the actuator".
- retry only if: record gives none. (proposed) a reed whose small cycle grows slowly (e-folding >> 0.12 s) or a direct/graded onset exists.
- invalidated later?: no
- links: [reports/woodwind/bassoon/human/README.md](../../../reports/woodwind/bassoon/human/README.md) (H2), [reports/woodwind/bassoon/human/h2_below_ear.txt](../../../reports/woodwind/bassoon/human/h2_below_ear.txt), [reports/woodwind/bassoon/human/h2_below_lip.txt](../../../reports/woodwind/bassoon/human/h2_below_lip.txt), [reports/woodwind/bassoon/human/h2_player.json](../../../reports/woodwind/bassoon/human/h2_player.json), [scripts/woodwind/bassoon_human_loop.py](../../../scripts/woodwind/bassoon_human_loop.py); commit de87dd7

### B-105 H2: the onset's growth rate and breath-start thresholds (no player)
- date: 2026-12-08   instrument: bassoon
- hypothesis: measure how fast the unstable cycle grows, to say whether any human-paced loop could catch it.
- family: breath, vocal tract, player loops; measure/tool
- depth: shell (deep) reed
- method: `bassoon_human_loop.py growth` (`h2_growth.txt`): a breath start to a fixed breath, A#1 E2 F#2 D3 at 0.9-1.7 kPa.
- result (human/README.md "H2", "Why"): breath-start threshold 1.4-1.7 kPa (E2 1.4-1.7, F#2 1.2-1.4, D3 1.2-1.4) where the tongued one is ~1.0; growth from 50 to 10 dB under the final level "**214-1481 dB/s (e-folding 6-41 ms)**", ends beating every time "(-5.5..-10.7 dB re ff, the opening's minimum 0.01-0.03)". "A loop late by 40 ms (the lips) to 120 ms (the ear) sees 1-20 e-folds before it acts; holding an unstable state needs latency x growth well under 1."
- verdict: verified (as a measurement of our model; self-consistent, not checked against a real reed's onset rate)
- why: wide hysteresis window with the unstable cycle inside it.
- retry only if: the reed changes (a new reed's growth is the cheap gate before building any loop).
- invalidated later?: no, but see section 6: h2_growth.txt's "settles re ff" column reads -87.3 / -90.7 / -90.5 / -93.9 dB, not the README's -5.5..-10.7 (a reference-level fault in that column; the growth rates are unaffected).
- links: [reports/woodwind/bassoon/human/h2_growth.txt](../../../reports/woodwind/bassoon/human/h2_growth.txt), [reports/woodwind/bassoon/human/README.md](../../../reports/woodwind/bassoon/human/README.md) (H2); commit de87dd7

### B-106 H2 side finding: a gentler regime at low breath on D3 and F3 (kept, unexplained)
- date: 2026-12-08   instrument: bassoon
- hypothesis: (observation) the upper first register has a quiet dark state at a breath below Bn1's pp.
- family: breath, vocal tract, player loops; embouchure
- depth: shell (deep) reed
- method: H2's breath-started runs near 0.7 x Bn1's pp (h2_below_lip.txt / h2_below_ear.txt).
- result (human/README.md "H2", last paragraph): "D3 and F3 breath-started near 0.7 x Bn1's pp sit at -10.8 / -7.2 dB re ff, **as dark as TinySOL's pp** (> 1 kHz +2.5 / +0.6 dB), the opening nearly shutting (0.03-0.04 x S0) but not shut, wobble 0.04-0.06 dB: the upper first register has a gentler regime at a low breath that the tongued pp (at Bn1's pp breath) skips." (h2_below_ear.txt has D3 at +7.0 > 1 kHz; h2_below_lip.txt +2.5.)
- verdict: inconclusive (kept, unexplained)
- why: none given.
- retry only if: record gives none. (proposed) judge these states on the strict band measure (B-136's bars above 1.4 kHz); they were judged only on > 1 kHz energy.
- invalidated later?: not tested again directly. **Foreshadows** B-128: the practising player's D3 state (run 1) sits at 1.73 kPa, under Bn1's pp 1.96 kPa. hb section 9 does not cite this H2 finding (no sign the later run knew).
- links: [reports/woodwind/bassoon/human/README.md](../../../reports/woodwind/bassoon/human/README.md) (H2), [reports/woodwind/bassoon/human/h2_below_lip.txt](../../../reports/woodwind/bassoon/human/h2_below_lip.txt); commit de87dd7

### B-107 H3: the breath as a real source (lungs, glottis, vocal tract)
- date: 2026-12-08   instrument: bassoon
- hypothesis: a human's mouth is a source with an impedance (lungs, glottis, 170 mm yielding tract), unlike the rig's ideal pressure; it may reshape the onset.
- family: breath, vocal tract, player loops
- depth: shell (deep) reed
- method: `scripts/woodwind/bassoon_human_loop.py tract` (`h3_tract.json`, `h3_g5.txt`, `h3_onset.txt`); Wolfe et al. SMAC tract, staggered duct with yielding walls; glottis a Bernoulli orifice; checked against Chen, Smith & Wolfe 2011 (saxophonists). Walls' 20 Hz DC compliance replaced by tensed walls (80 Hz minimum, provisional) after the first run's lungs wound up (negative pressures; "that run was discarded"). Onset sweep 0.9-1.8 kPa on A#1 E2 G2 C3 D3 F3 at the pp lip, glottis 0 / 5 / 15 / 50 mm^2; 20 notes x pp/mf/ff at 5 mm^2.
- result (human/README.md "H3"): tract input impedance at 5 mm^2 "2.1 MPa s m^-3 at 219 Hz, 3.6 at 1028 Hz" (Chen: 2.5 at 240 Hz, 6.0 at 1020 Hz). "**The onset is still inverse at every glottis** ... every run is either silent (the reed open, 0.66-0.81 x S0) or a full cycle (the reed pressure's rms 0.7-1.6 x pm, the opening's minimum 0.00-0.08 x S0). No small cycle anywhere." 20 notes at 5 mm^2: whole pp / mf / ff 10 / 11 / 12; pp re ff **-5.8 dB**; 1-1.4 kHz growth **-3.3**; pp > 1 kHz re TinySOL **+12.5** (seam on the rig: -7.2, +0.7, +9.3). Three tongued attacks stay silent; C2 ff drives the lungs to 9.1 kPa.
- verdict: falsified
- why: "The mouth is a few MPa s m^-3 behind the reed, the bore tens: the reed still sees an almost ideal pressure, and the onset stays the reed's own."
- retry only if: record gives none. (proposed) a measured bassoonist's / oboist's tract impedance shows peaks comparable to the bore's near f1-2 f1 ("No bassoonist's or oboist's tract was found measured").
- invalidated later?: no. Kept as a switch (`--glottis-mm2`, 0 = the rig). The fizz split (B-135) re-cites it: "The vocal tract (H3, Chen's magnitudes) moved the tone by ~1 dB."
- links: [reports/woodwind/bassoon/human/README.md](../../../reports/woodwind/bassoon/human/README.md) (H3), [reports/woodwind/bassoon/human/h3_onset.txt](../../../reports/woodwind/bassoon/human/h3_onset.txt), [reports/woodwind/bassoon/human/h3_g5.txt](../../../reports/woodwind/bassoon/human/h3_g5.txt), [scripts/woodwind/bassoon_human_loop.py](../../../scripts/woodwind/bassoon_human_loop.py); commit de87dd7

### B-108 H4a: the reed's loss x2, x4 (on the shell)
- date: 2026-12-08   instrument: bassoon
- hypothesis: the onset's direction depends on the losses (Grand et al. 1997; Dalmont, Gilbert & Kergomard 2000 / 2005); more reed loss may turn it direct.
- family: the reed's own loss
- depth: shell (deep) reed
- method: `bassoon_human_loop.py tract --reed eta2 / eta4 --glottis-mm2 0 --pm-kpa 1.0 1.2 1.4 1.8`, A#1 E2 G2 D3 F3 at the pp lip (`h4_onset_eta2.txt`, `h4_onset_eta4.txt`).
- result (human/README.md "H4"): wet cane's own loss (Obataya 1999: tan delta_L 0.0084, air-dried 0.0148) "is ~1/25 of the reed's measured 0.23 (Grothe's bare reed, Qr 4.3)"; modulus rise ~1.5 % a decade, ~6 % over four decades "against the 3 x the two-rate reed needed (reed_lab)". "at 2 x and 4 x every note still goes from silent to the full cycle (the reed pressure's rms 1.0-1.6 x pm, the opening's minimum 0.00-0.06 x S0); the thresholds rise by up to one step. **No loss turns the onset direct.**"
- verdict: falsified (for the onset)
- why: hb section 2 later: with a quasi-static reed the tallest impedance peak starts first whatever the static law; loss alone can't reorder the thresholds.
- retry only if: record gives none. (proposed) only as a tone lever above 1.4 kHz (hb section 6: "the reed's damping x4 removes the 2 kHz rise"), not the onset.
- invalidated later?: no. **Near-repeat**: the reed walk (B-142, B-145) re-searches `eta_x` 0.5-4.0; its source string says "the reed's loss x Grothe's Qr 4.3 (H4 swept 2-4 x)" (it knew).
- links: [reports/woodwind/bassoon/human/README.md](../../../reports/woodwind/bassoon/human/README.md) (H4), [reports/woodwind/bassoon/human/h4_onset_eta2.txt](../../../reports/woodwind/bassoon/human/h4_onset_eta2.txt), [reports/woodwind/bassoon/human/h4_onset_eta4.txt](../../../reports/woodwind/bassoon/human/h4_onset_eta4.txt); commit 092da87

### B-109 H4b: cane (Obataya's wet modulus and density) and the rig's checks
- date: 2026-12-08   instrument: bassoon
- hypothesis: TinySOL's player plays cane, not Grothe's plastic Selmer 270M; cane's material may change the onset or the tone.
- family: stiffness, material, cane, scrape
- depth: shell (deep) reed
- method: `REEDS['cane']` (Obataya's wet E_L 5.82 GPa, density 1078 kg m^-3, thickness scaled to keep the fitted bending stiffness E t^3); `cane_true` (Ewell's thicknesses unscaled at 5.82 GPa); `h4-rig` (V1 / V3 / V4, `h4_rig.txt`, `h4_rig.json`); on the tube `h4_onset_cane.txt`, `_cane_h.txt`.
- result (human/README.md "H4"): cane "closes at 20-27 % higher pressures (V1 pM 4.9-13.0 kPa, his 4.1-10.4), its lip forces 15-30 % higher (V3), the lipped resonance 30-40 % higher (V4 1.9-2.6 kHz, his 1.4-1.8; the bare mode 1723 Hz, his 1306), and its lip-force fall dF/dp 64-78 mm^2, **inside** his Fig. 4.21's 60-100 where the seam's is 43-59 ... none tested against a cane rig (none found). On the tube the thresholds rise (A#1, E2, F3 to ~1.8 kPa), the onset inverse." `cane_true`: 2.4 x the fitted bending stiffness, needs 7.9-13 N of lip (Grothe's players 3.2-5.2 N): "Not played."
- verdict: falsified (onset); cane's rig numbers inconclusive (no cane rig to compare)
- why: as B-108 (static change).
- retry only if: a cane reed's measured rig curves (V1/V3/V4 on cane) appear; record gives none for the onset.
- invalidated later?: no. **Near-repeat**: the reed walk's `e_long_gpa` 1.0-5.0 and `e_ratio` 0.03-0.30 (B-142). **Contradiction**: H4 takes wet cane E_L = 5.82 GPa (Obataya 1999); the reed walk's STRUCT cites "Ukshini & Dirckx 2020: wet cane 3.1 +- 0.4, dry 5.0 GPa" (section 6).
- links: [reports/woodwind/bassoon/human/README.md](../../../reports/woodwind/bassoon/human/README.md) (H4), [reports/woodwind/bassoon/human/h4_rig.txt](../../../reports/woodwind/bassoon/human/h4_rig.txt), [reports/woodwind/bassoon/human/h4_onset_cane.txt](../../../reports/woodwind/bassoon/human/h4_onset_cane.txt), [scripts/woodwind/bassoon_human_loop.py](../../../scripts/woodwind/bassoon_human_loop.py); commit 092da87

### B-110 H4c: a player's reed (four of Ewell & Williams's measured reeds)
- date: 2026-12-08   instrument: bassoon
- hypothesis: a real player's reed (Ewell's measured thicknesses, with his pp verdicts) plays the pp the mean reed can't.
- family: stiffness, material, cane, scrape; embouchure (force)
- depth: shell (deep) reed
- method: `ewell35/43/44/46` at the mean reed's lip forces, then `<reed>/h` (lip force giving the seam's rest slit) (`h4_onset_ewell*.txt`, `*_h.txt`).
- result (human/README.md "H4"): at the mean's forces "#44 (Sharrow, 'wonderful pianissimo control', the softest) is pressed to 0.15-0.20 x S0 and mostly silent or on the twelfth; #46 (Weisberg, 'thin corners', tip 0.085 mm) goes chaotic (the opening flapping to 3.5-4.6 x S0, broadband)". With the embouchure set to each reed (#44 1.9-3.3 N ... #43 3.6-6.1 N), "**every reed is inverse at every note**, within ~2 dB of the seam's level and as bright (> 1 kHz +12..+20 dB re TinySOL's pp on the low notes)". "Ewell's best pp reed plays like the mean."
- verdict: falsified
- why: as B-108.
- retry only if: record gives none.
- invalidated later?: no. Near-repeat: `thick_scale` 0.8-1.5 in the reed walk (the scrape) (B-142).
- links: [reports/woodwind/bassoon/human/README.md](../../../reports/woodwind/bassoon/human/README.md) (H4), [reports/woodwind/bassoon/human/h4_onset_ewell44_h.txt](../../../reports/woodwind/bassoon/human/h4_onset_ewell44_h.txt); commit 092da87

### B-111 The overbite (statics, then E2 on the tube)
- date: 2026-12-08   instrument: bassoon
- hypothesis: the user's embouchure video (lower lip "the primary support", upper "just simply covering", "slightly in front") and Grothe 2012 ("the overbite results in a parallel offset which provides a finer control on the reed slit") suggest the upper lip's offset and share shape the slit's control.
- family: embouchure (force, place, overbite, two lips)
- depth: shell (deep) reed
- method: `bassoon_overbite_statics.py E2 <ob> 0.25,0.5,1.0` (`reports/woodwind/bassoon/overbite/statics_E2_ob*.txt`), ob -4 / 0 / 4 / 8 / 12 mm, share 0.25 / 0.5 / 1; offsets and shares provisional. On the tube: `bassoon_human_loop.py tract --reed ob0s50`.
- result (overbite/README.md "The overbite"): rig one lip 3.87 N, 10 % of the slit at 4.25 kPa, gamma 1.22; ob 0: 5.00-5.25 kPa, gamma 1.20-1.28; ob -4: 5.50-5.75; ob 8, 12 "as the rig". "The upper lip near the lower one stiffens the reed against the pressure ... at the same opening with less total force". On the tube E2 ob 0 share 0.5: "a note at 1.2 / 1.8 kPa, swing 1.54-1.57 pm, +14-16 dB over TinySOL's brightness above 1 kHz: as the rig."
- verdict: falsified (for the pp)
- why: a static-law change (hb section 2).
- retry only if: record gives none.
- invalidated later?: no; unequal lip forces later re-examined dynamically (B-124).
- links: [reports/woodwind/bassoon/overbite/README.md](../../../reports/woodwind/bassoon/overbite/README.md), [scripts/woodwind/bassoon_overbite_statics.py](../../../scripts/woodwind/bassoon_overbite_statics.py), [scripts/woodwind/bassoon_shell_play.py](../../../scripts/woodwind/bassoon_shell_play.py) (`overbite_lips`); commit e762b42

### B-112 The lips' corners squeezing the sides
- date: 2026-12-08   instrument: bassoon
- hypothesis: (the user's question) the lips' corners pressing the rails inward may change the closing.
- family: embouchure; reed closing / contact / seam / slit geometry
- depth: shell (deep) reed
- method: `bassoon_side_squeeze.py E2 match large`: inward in-plane load on both rails under the lips (7.5-14 mm), E2 at the pp lip force, rest slit held, large deflection on.
- result (overbite/README.md "The lips' corners squeezing the sides"): "0-8 N a side moves the slit's 10 % closing from 4.0 to 4.5-5.0 kPa, and the lip must press 4.1 -> 15.3 N to keep the slit. Without re-setting the lip, 1 N a side opens the slit 60 %. No pp lever."
- verdict: falsified
- why: static change.
- retry only if: record gives none.
- invalidated later?: no
- links: [reports/woodwind/bassoon/overbite/README.md](../../../reports/woodwind/bassoon/overbite/README.md), [scripts/woodwind/bassoon_side_squeeze.py](../../../scripts/woodwind/bassoon_side_squeeze.py); commit e762b42

### B-113 The gap's viscous film on the shell (`ShellReed.film_rows`)
- date: 2026-12-08   instrument: bassoon
- hypothesis: H4's "untried, sourced" lever: below ~0.3 mm Poiseuille fits Grothe's flow; the theory puts the onset's direction in the flow law's curvature near closure, where a viscous gap changes it.
- family: the flow law, film, leak, Bernoulli
- depth: shell (deep) reed
- method: `bassoon_human_loop.py tract --reed film_mu1 / film_mu10 / film_mu100 / film_mu1000 / film_mu1_nosq` (film over the first 4 element rows; `film_squeeze` False in `_nosq`); A#1 E2 G2 D3 F3, 1.0-1.8 kPa (`reports/woodwind/bassoon/film/onset_film_mu*.txt`, `log_film_*.txt`). Also the lumped viscous slit in harmonic balance (`bassoon_hb.py` 'film<x>').
- result (overbite/README.md "The gap's viscous film"): "The real viscosity (`film_mu1`): the reed stops shutting (open_min 0.04-0.11) but the onset still jumps and the low notes stay +11..+18 dB too bright. Exaggerated (x10-1000) the shell's film is numerically unstable (NaN, swings of 38-4947 pm: `film/onset_film_mu*.txt`); the sweep was stopped. Not pursued: a static change". onset_film_mu1.txt: E2 1.2 kPa note prms/pm 1.12, > 1 kHz re TS +11.2; F3 1.4 kPa +8.4. `_nosq` (not in the README): D3 1.0-1.2 kPa > 1 kHz +1.1 / +2.3, F3 -2.2..+0.2, A#1 / E2 +12..+20.
- verdict: falsified at real viscosity (onset); exaggerated runs inconclusive (numerically unstable)
- why: hb section 2: a static-law change can't reorder the thresholds.
- retry only if: (proposed) a stable film solver for exaggerated viscosity, or the film combined with a frequency-dependent (lagging) response; record gives "Not pursued".
- invalidated later?: the x10-1000 runs are numerically broken (NaN). **Contradiction**: CLAUDE.md (89448ba, written before e762b42) and the memory note still call the film "the untried sourced lever ... the user's call"; human/README.md's last section too ("Untried, sourced: the slit's own flow at pp openings"), never updated.
- links: [reports/woodwind/bassoon/overbite/README.md](../../../reports/woodwind/bassoon/overbite/README.md) ("The gap's viscous film"), [reports/woodwind/bassoon/film/onset_film_mu1.txt](../../../reports/woodwind/bassoon/film/onset_film_mu1.txt), [reports/woodwind/bassoon/film/onset_film_mu1_nosq.txt](../../../reports/woodwind/bassoon/film/onset_film_mu1_nosq.txt), [tutti/woodwind/depth/shell_reed.py](../../../tutti/woodwind/depth/shell_reed.py) (`film_rows`); commit e762b42

### B-114 HB 1: the quiet branch exists and is unstable (E2, quasi-static lumped reed)
- date: 2026-12-08   instrument: bassoon
- hypothesis: relax the constraints to find the principle (the user): does our model have a quiet non-beating periodic state at all?
- family: measure/tool (harmonic balance); reed closing
- depth: harmonic balance (lumped: Grothe's static law, main's tube with reed channel and Veq)
- method: `scripts/woodwind/bassoon_hb.py hb` (all harmonics to 6 kHz; branch followed in the fundamental's amplitude) and `twin` (same model in time, McIntyre-Schumacher-Woodhouse reflection function, breath held with turbulence from rest); `hb_e2_reeds.json`, `twin_t1.json`.
- result (hb/README.md section 1): "the note's branch is **direct** from 1.97 kPa and stays non-beating to 3.83 kPa (a / pm 0.75) ... at a / pm 0.3-0.5 it sits 9-15 dB under the beating state's ... So the model has a real pp's state." `twin` at 2.0 kPa: "it goes to the octave, beating, in 0.25 s."
- verdict: verified (in the model; self-consistent between hb and twin, not against a measurement)
- why: section 2.
- retry only if: n/a (a finding)
- invalidated later?: no
- links: [reports/woodwind/bassoon/hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) (1), [reports/woodwind/bassoon/hb/hb_e2_reeds.json](../../../reports/woodwind/bassoon/hb/hb_e2_reeds.json), [reports/woodwind/bassoon/hb/twin_t1.json](../../../reports/woodwind/bassoon/hb/twin_t1.json), [scripts/woodwind/bassoon_hb.py](../../../scripts/woodwind/bassoon_hb.py), [tests/woodwind/test_bassoon_hb.py](../../../tests/woodwind/test_bassoon_hb.py); commit e762b42

### B-115 HB 2: the higher resonances start first (`modes`)
- date: 2026-12-08   instrument: bassoon
- hypothesis: the instrument escapes the quiet branch because another resonance goes unstable first.
- family: the passive path (bore impedance peaks); measure/tool
- depth: harmonic balance
- method: `bassoon_hb.py modes` (`modes_modes_engine.json`, `modes_modes_grothe.json`): each resonance's own Hopf threshold.
- result (hb/README.md section 2): "on every note but F3 the fundamental's impedance peak at the reed is the lowest (E2 113 MOhm against 202 / 242 / 195 for the 2nd-4th), so the 2nd-4th resonances reach their thresholds first (E2 1.80-1.83 kPa against the note's 1.97; C2 1.88 against 2.18; A#2 1.31 against 1.39)." "**With a quasi-static reed the first resonance to go unstable is the tallest peak, whatever the static law** ... That is why every static lever failed: H1-H4's hysteresis, cane, gamma, single reeds; this session's film, side squeeze and the overbite's statics". Grothe's wall loss (`--wall grothe`) "lowers the first peak most (E2 113 -> 44 MOhm): worse." "Only something frequency-dependent can reorder the thresholds: the reed's response D(f)."
- verdict: verified (in the model; the tube's peak heights are B1's fit to Petersen's peak frequencies; the heights themselves are checked against Grothe's Fig. 2.14 only in reed_to_room, where ours ring less above 1 kHz)
- why: the reed's negative conductance is the same at every frequency for a quasi-static reed.
- retry only if: the tube's relative peak heights change (a refit) or are measured differently.
- invalidated later?: no. Note: hb section 2 also explains Grothe's artificial mouth beating at its softest ("its lip is a rigid rib under rubber").
- links: [reports/woodwind/bassoon/hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) (2), [reports/woodwind/bassoon/hb/modes_modes_engine.json](../../../reports/woodwind/bassoon/hb/modes_modes_engine.json); commit e762b42

### B-116 HB 3: the reed lab's cliff explained by D(f)
- date: 2026-12-08   instrument: bassoon
- hypothesis: the reed lab's damped-mass lips (500 / 1000 Hz, Q 0.5) worked or failed because of how they reorder the thresholds.
- family: lag, two-rate, viscoelastic response
- depth: harmonic balance
- method: thresholds on E2 under D(f): quasi-static, damped mass 500 Hz Q 0.5, 1000 Hz Q 0.5, pure delay 100 / 200 us.
- result (hb/README.md section 3): quasi-static 1.974 / 1.829 / **1.801** / 1.835 kPa (3rd first); 500 Hz Q 0.5 **2.117** / 2.369 / 3.010 / 4.603 (the note first); 1000 Hz Q 0.5 2.009 / **1.956** / 2.068 / 2.364 (2nd first); pure delay 100 / 200 us "the 3rd / the 2nd first". Matches reed_lab (500 Hz lip "all but stops shutting", 1000 Hz lip shut 21 % and bright). The dark reed's lost mids: "at a / pm 0.6 the 1-1.4 kHz band is 32 dB under the quasi-static reed's for a response only 6 dB down there."
- verdict: verified (explains an earlier ear verdict, "a bassoon that's missing the nasally mids", in the model)
- why: on a non-beating branch each harmonic is made from the ones below, so a low-pass compounds.
- retry only if: n/a
- invalidated later?: no. Near-repeat of the reed lab's two-rate / damped-mass reed (knew: it cites reed_lab/README.md).
- links: [reports/woodwind/bassoon/hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) (3), [reports/woodwind/bassoon/reed_lab/README.md](../../../reports/woodwind/bassoon/reed_lab/README.md); commit e762b42

### B-117 HB 4: a two-rate shelf holds a pp with mids (lumped)
- date: 2026-12-08   instrument: bassoon
- hypothesis: a shelf response D = rho + (1 - rho) L(f) (a lip with mass holds fast motion, yields slowly) puts the note first and keeps the mids.
- family: lag, two-rate, viscoelastic response; lip damping / lip tissue
- depth: harmonic balance + twin (lumped)
- method: `bassoon_hb_shelf.py` (8 notes, rho 0.2-0.7, corner 100-400 Hz), twin on E2 (`tw_E2_*.txt`, `twin_tw_*.json`), held 2.2-3.2 kPa; relaxed human lip 1.4-3.4 x fast over slow (reed lab).
- result (hb/README.md section 4): "rho 0.5, 150 Hz, Q 0.5 puts the note first on 8 / 8 by 8-20 %, |D(1.2 kHz)| 0.49." Twin E2: rho 0.6, 150 Hz, Q 0.5 "the note, never shuts", band 1-1.4 kHz **-15..-16** dB, level -7..-8.5 (re the quasi-static reed's beating state at 3.0 kPa); rho 0.5 250 Hz -11..-14; Q 1 touching from 2.8 kPa. "The brightness is a real pp's; the level reference is unfair". `hb`: "the shelf makes the note's branch inverse (E2, rho 0.5: the fold at 2.31 kPa ...)".
- verdict: inconclusive (meets condition 1 and the mids, but the branch is inverse; lumped only)
- why: section 6 / 8.
- retry only if: superseded by B-122's three conditions.
- invalidated later?: superseded by section 8 (three conditions).
- links: [reports/woodwind/bassoon/hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) (4), [scripts/woodwind/bassoon_hb_shelf.py](../../../scripts/woodwind/bassoon_hb_shelf.py), [reports/woodwind/bassoon/hb/tw_E2_s0.6m150q0.5.txt](../../../reports/woodwind/bassoon/hb/tw_E2_s0.6m150q0.5.txt); commit e762b42

### B-118 HB 5: the shell's own response under lips with bodies
- date: 2026-12-08   instrument: bassoon
- hypothesis: the shell reed's small-signal response D(f) under human lips (Gazengel 2007's bodies) has the two-rate shape.
- family: lip damping / lip tissue; embouchure (two lips, overbite)
- depth: shell (deep) reed, small signal, fed to lumped thresholds
- method: `bassoon_hb_lips.py` (6 min; `ShellReed.area_response` at E2's pp rest slit), 8 notes; lips: rig's one; two at 10.75 mm; overbite variants; bodies Gazengel Table 1 (small / medium / high force: 6.3 / 2.0 / 2.0 g, 5.8 / 13 / 29 N s/m, 300 / 55 / 11 um/N), then relaxed (6.3 and 20 g, 30 and 100 N s/m, 100-1000 um/N).
- result (hb/README.md section 5): rig one lip: note first 0-1 / 8, |D| ~1.0 / 1.0 / 1.1 / 0.8-0.9 at 100 / 250 / 500 / 1200 Hz; two, no body 0 / 8, 1.81 at 1.2 kHz; **two, human small force: 6 / 8** (A#1 -0.11, C2 -0.07), 1.02 / **0.66** / 0.76 / 1.33; medium / high 1 / 0; heavier damped 0-1 / 8 (0.7-0.9 flat to 500 Hz); overbite 4 mm 5 / 8. "Undamped, the shell's response rises with frequency (the reed's own resonance near 2 kHz) ... That is the rig's reed: it can't hold a pp." "`bassoon_shell_play`'s 'human auto' puts pp on the *high*-force lip ... which is why the earlier two-lip onsets stayed inverse (deep_reed/README.md): the relaxed lips at pp were never run on the tube."
- verdict: inconclusive (condition 1 on 6 / 8 in small signal; tube test B-119)
- why: a player's two relaxed lips make the dip at 250 Hz; one lip doesn't.
- retry only if: superseded by B-121/B-123.
- invalidated later?: no. It **explains a fault in the earlier deep-reed runs** (reader C): "human auto" put pp on the stiff lip.
- links: [reports/woodwind/bassoon/hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) (5), [scripts/woodwind/bassoon_hb_lips.py](../../../scripts/woodwind/bassoon_hb_lips.py); commit e762b42

### B-119 HB 6a: the shell on the tube with two relaxed lips ("human small")
- date: 2026-12-08   instrument: bassoon
- hypothesis: with the response of B-118 the shell's onset on the tube starts the note quietly.
- family: lip damping / lip tissue; embouchure (two lips)
- depth: shell (deep) reed
- method: `bassoon_shell_onset.py --player --body "human small"` (11 min; `deep_reed/onset.json` "player_small") against "human auto".
- result (hb/README.md section 6): "1-4 dB darker above 1 kHz and quieter (C3 -27 against -23.5 dB), D3 and F3 whole from 1.0 / 1.4 to 2.5 kPa, never shut; but every note still jumps from silence to a swing of 1.0-1.6 pm." Shell response "dips to 0.66 at 250 Hz but rises to 1.33 at 1.2 kHz"; "a measured real reed (the oboe's, OBOE_REED_RESPONSE_PLAN R0) is flat to 1.7 kHz."
- verdict: falsified (still a jump)
- why: the two-rate reed at Q 0.5 starts the note first but makes its branch inverse (B-120).
- retry only if: superseded.
- invalidated later?: no
- links: [reports/woodwind/bassoon/hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) (6), [reports/woodwind/bassoon/deep_reed/onset.json](../../../reports/woodwind/bassoon/deep_reed/onset.json), [scripts/woodwind/bassoon_shell_onset.py](../../../scripts/woodwind/bassoon_shell_onset.py); commit e762b42

### B-120 HB 6b: the branch's kind near the Hopf point vs the lip's Q; graded twin branches
- date: 2026-12-08   instrument: bassoon
- hypothesis: a less damped lip (higher Q) makes the note's branch direct / graded, played by the breath.
- family: lag, two-rate, viscoelastic response; lip damping
- depth: harmonic balance + twin (lumped)
- method: `hb` E2 margins at a / pm 0.09; twin E2 (`twin_tw2_*.json`, `tw_E2_s0.6m150q1.5.txt`, `q2`).
- result (hb/README.md section 6): quasi-static margin -0.09, direct +26 Pa; rho 0.5-0.7, 150 Hz, Q 0.5 +0.05..+0.20, inverse -6..-25 Pa; Q 1 +0.44, -2 Pa; **Q 2 +0.67, direct +1 Pa**. Twin: "**a graded branch, played by the breath, no jump**": rho 0.6 Q 1.5 at 2.00 kPa prms 0.26 pm, level -27 dB, band -48; at 2.15 kPa 1.08, -8, -10. "The quiet end is ~10 dB too dark for its level (H0: the band falls about as much as the level; here 2-3 x as much), and above 2.5 kPa some lock to the lip's own resonance (the reed lab's Q 4 failure)." The window "is that lip with about half its damping (~3 N s/m, under his human range 5.8-29: provisional)".
- verdict: inconclusive (graded but too steep and too dark; lumped)
- why: section 8.
- retry only if: superseded by B-122.
- invalidated later?: superseded
- links: [reports/woodwind/bassoon/hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) (6), [reports/woodwind/bassoon/hb/twin_tw2_s0.6m150q2.json](../../../reports/woodwind/bassoon/hb/twin_tw2_s0.6m150q2.json); commit e762b42

### B-121 HB 6c: the lips' place for the shell's response (7 / 10.75 / 14 mm)
- date: 2026-12-08   instrument: bassoon
- hypothesis: lips nearer the tip give the shell the two-rate shape without the 2 kHz rise.
- family: embouchure (place); lip damping
- depth: shell (deep) reed, small signal
- method: scratch `lip_bodies2.py` (not in the repo), two relaxed lips at E2's rest slit.
- result (hb/README.md section 6): 7 mm |D| 250 Hz **0.52**, 1.2 kHz **0.87** / 0.72 (eta x1 / x4), note first 6-7 / 8; 10.75 mm 0.66, 1.33 / 0.89, 6 / 8; 14 mm 0.82, 1.99 / 1.02, 4 / 8. "the reed's damping x4 removes the 2 kHz rise."
- verdict: verified in small signal (model only)
- why: nearer the tip the lip holds the blade's fast motion.
- retry only if: n/a; tested on the tube in B-125 (tuned lips at 7 mm).
- invalidated later?: no. **Near-repeat** of the deep reed's lip place 7 / 10.75 / 12 mm (reader C; the human handoff lists it under "Already spent") and of plan decision 13(a) (BASSOON_PLAN.md says "(a) not run"); later in run 5 (7 mm, stopped) and the reed walk's `x_lip_mm` 6-13 (B-142). The script `lip_bodies2.py` was scratch: not reproducible from the repo.
- links: [reports/woodwind/bassoon/hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) (6); commit e762b42

### B-122 HB 8a: the onset's kind is set by the response at 2 f1 (pure lag)
- date: 2026-12-08   instrument: bassoon
- hypothesis: the branch's kind depends on D at 2 f1; a pure lag (|D| = 1) may both start the note first and make its branch graded.
- family: lag, two-rate, viscoelastic response
- depth: harmonic balance
- method: `bassoon_hb_kind.py` (margin, D(2 f1), pm(a) / pm_Hopf - 1 to a / pm 1.2), 20 responses.
- result (hb/README.md section 8): quasi-static E2 / C3 margin -0.12 / -0.05, pm(a 1.2) +56 % (a 0.8) / +117 %; shelf rho 0.5 Q 0.5 +0.20, "fold to -7.5 %, inverse"; rho 0.6 Q 2 +0.68, +14 %; **a pure lag 0.6 ms on C3: +0.33, D(2f1) 1.00 -58 deg, +16 %**; 1.0 ms on E2 +0.39, +18 %; the shell with two relaxed lips at 7 mm E2 +0.58, 0.86 -56 deg, +20 %; C3 +0.68, 0.47 -10 deg, -1.4 % inverse. "Over 20 responses the branch is graded when |D(2 f1)| >~ 0.7 with a lag >~ 35 deg; a small |D(2 f1)| (<~ 0.55) gives a flat or inverse branch whatever its lag."
- verdict: verified (in the lumped model)
- why: "A lag alone (the magnitude flat) both starts the note first and makes its branch graded: the measured real reed's response (the oboe's, OBOE_REED_RESPONSE_PLAN R0) is flat with a 15-35 deg lag."
- retry only if: n/a
- invalidated later?: refined by B-126 (short lags) and the "three conditions".
- links: [reports/woodwind/bassoon/hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) (8), [scripts/woodwind/bassoon_hb_kind.py](../../../scripts/woodwind/bassoon_hb_kind.py); commit e762b42

### B-123 HB 8b: the lips tuned per note (90 bodies)
- date: 2026-12-08   instrument: bassoon
- hypothesis: a lip body per note (Gazengel's ranges) gives conditions 1 and 2 on every note.
- family: lip damping / lip tissue; embouchure
- depth: shell (deep) reed small signal + harmonic balance
- method: `bassoon_hb_liptune.py 7` (`lip_tune_x7.txt` / `.json`): 3 masses x 5 compliances x 6 dampings within and below Gazengel's ranges, 8 notes, two relaxed lips at 7 mm.
- result (hb/README.md section 8): lag at 2 f1 largest with the lips' resonance between f1 and 2 f1, lightly damped (c 2-5.8 N s/m). Gazengel's softest (6.3 g, 300 um/N, 116 Hz) suits E2-A2 (margins +0.4..+0.7, lag 40-56 deg); C3-D3 want ~180-230 Hz (4 g, 120 um/N, margin +0.16 / +0.38, lag 39 deg, graded +12 / +24 %); A#1 wants a lip softer than his softest (best +0.04). |D| at 1.2 kHz 0.84-0.88. "The rule a player would follow: **soften the lips as the note falls, keep them lightly damped.**"
- verdict: verified in the model (conditions 1-2 on 7 / 8 notes, per commit e762b42)
- why: as above.
- retry only if: n/a
- invalidated later?: on the tube still a jump (B-125).
- links: [reports/woodwind/bassoon/hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) (8), [reports/woodwind/bassoon/hb/lip_tune_x7.txt](../../../reports/woodwind/bassoon/hb/lip_tune_x7.txt), [scripts/woodwind/bassoon_hb_liptune.py](../../../scripts/woodwind/bassoon_hb_liptune.py); commit e762b42

### B-124 HB 8c: the two lips pressing differently
- date: 2026-12-08   instrument: bassoon
- hypothesis: (the user: "the top and bottom lips each press, differently") the upper lip's share and offset shape the response.
- family: embouchure (two lips, overbite); lip damping
- depth: shell (deep) reed, small signal
- method: `bassoon_hb_unequal.py` (upper share of the lower's force, upper 2 mm behind to 2 mm ahead, lower at 7 mm, relaxed bodies, damping 3 N s/m); `unequal_lips.txt`.
- result (hb/README.md section 8): "Equal forces damp the reed's own resonance near 2 kHz (|D| 2.2 -> 1.2 at 2 kHz, 1.04 -> 0.76 at 1.3 kHz, 250 Hz dip 0.48 -> 0.37); the lower lip doing the work (share 0.25) brings the bright rise back." Grothe 2012 quoted: "the usage of an upper lip will provide additional damping". "The offset changes little (+-2 mm)."
- verdict: verified in small signal (a tone lever, not the onset; memory: "damp the reed's 2 kHz resonance (brightness), not the onset")
- why: the upper lip damps the reed's own resonance.
- retry only if: (proposed) on the tube as a fizz lever at ff; not run.
- invalidated later?: no. The practising player later found the lower lip pressed far more than the upper (B-128), i.e. the share this row says brings the 2 kHz rise back.
- links: [reports/woodwind/bassoon/hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) (8), [reports/woodwind/bassoon/hb/unequal_lips.txt](../../../reports/woodwind/bassoon/hb/unequal_lips.txt), [scripts/woodwind/bassoon_hb_unequal.py](../../../scripts/woodwind/bassoon_hb_unequal.py); commit f389971 (file), e762b42 (script)

### B-125 HB 8d: the shell on the tube with each note's tuned lips
- date: 2026-12-08   instrument: bassoon
- hypothesis: with conditions 1 and 2 met by tuned lips, the shell on the tube starts graded.
- family: lip damping / lip tissue; embouchure
- depth: shell (deep) reed
- method: breaths 0.88-1.26 x each note's Hopf point (`shell_onset_tuned_C3/D3/E2/G2.txt`, onset.json tuned_*).
- result (hb/README.md section 8): "**still a jump.** C3 and D3 show a small state at threshold (0.04-0.05 pm, 'note/none'), then at +4 % breath the full swing (0.9-1.0 pm, -27 / -21 dB); E2 silent to 1.78 kPa then 1.45 pm; G2 full from 1.41 kPa". "even graded, these branches cover the whole swing in +5-24 % of breath, while a player's pp to ff spans +70 % (Bn1 1.6 -> 2.7 kPa) and 17 dB. The quasi-static reed's branch is 5-10 x less steep (+56..+117 %) but starts the octave first." Three conditions: (1) note first, (2) graded (|D(2 f1)| >~ 0.7 lagging >~ 35 deg), (3) shallow. "nothing found yet gives (3) with (1)."
- verdict: falsified (condition 3 missing)
- why: the branch is too steep.
- retry only if: a response that meets condition 3 is found (B-126).
- invalidated later?: no
- links: [reports/woodwind/bassoon/hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) (8), [reports/woodwind/bassoon/hb/shell_onset_tuned_C3.txt](../../../reports/woodwind/bassoon/hb/shell_onset_tuned_C3.txt); commit e762b42

### B-126 HB 8e: short lags meet all three onset conditions on C3-D3 (lumped)
- date: 2026-12-08   instrument: bassoon
- hypothesis: (the section's "guess, untested") a response that starts the note first by only a few percent and keeps |D(2 f1)| ~ 1 keeps the branch shallow.
- family: lag, two-rate, viscoelastic response
- depth: harmonic balance
- method: pure delays 0.15 / 0.25 / 0.4 ms on C3 D3 G2 E2 (`kind_short_lags.txt`).
- result (hb/README.md section 8 "Short lags"): C3 0.25 ms "**+0.02, -24 deg: +27 / +59 %**"; D3 0.25 ms "**+0.05, -27 deg: +19 / +45 %**"; C3 0.4 ms +0.10, -39 deg: +5 / +21 %; G2 0.4 ms +0.01; E2 0.4 ms -0.02 (dips at a 0.67). "On C3-D3 a lag of 24-27 deg at 2 f1 starts the note first by 2-5 % and keeps the branch 2-3 x shallower than the tuned lips', all three conditions met in the lumped model (+45-59 % of breath over the swing, a player's +70 %). The lag that does it is the real reed's measured one (15-35 deg). The more the lag, the steeper the branch". "E2 and G2 need a longer lag to go first, and there the branch steepens or dips".
- verdict: verified in the lumped model only (C3, D3); not on E2 / G2
- why: the note just first keeps the octave's soaking-up of growth.
- retry only if: "Open: which physical reed and lip give a small lag with a flat magnitude (the tuned lips give a lag with a 2 x dip; wet cane's loss angle is too small, H4)."
- invalidated later?: did not carry to the shell (B-127).
- links: [reports/woodwind/bassoon/hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) (8), [reports/woodwind/bassoon/hb/kind_short_lags.txt](../../../reports/woodwind/bassoon/hb/kind_short_lags.txt); commit d0a09ee

### B-127 HB 9a: the magic lag on the shell (`Lagged`)
- date: 2026-12-08   instrument: bassoon
- hypothesis: (the user: build the conditions in "any way") a magic lag (the reed feels the pressure late; not physics) on the shell gives the graded onset the lumped model predicts.
- family: magic forces; lag, two-rate, viscoelastic response
- depth: shell (deep) reed (magic)
- method: `bassoon_shell_play.Lagged`, `bassoon_shell_onset.py --lag-us`; first whole-band, then limited under 800 Hz (D(f) (1 + L(f) (e^-iwt - 1)), L 2nd-order low-pass), on the player's pp lips (`shell_onset_lag_*.txt`); lumped margins of those shell responses in `kind_shell_lags.txt` (partly crashed: IndexError tracebacks in the file).
- result (hb/README.md section 9): whole band "blew the reed up at every breath (C3 0.25 ms: swings of 8-9 x the breath): at the reed's own resonance (~2 kHz) 0.25 ms is half a cycle, and the lag turns its damping into drive. HB never saw it". Band-limited: C3 0.25 ms "**a quieter state first**: 1.2 kPa 0.29 pm at -41 dB, then 1.3 kPa 0.85 pm at -30 dB (the 1st hint of a graded start on the shell; it may still be growing at the end of the run)"; C3 0.4 ms "squeals near +3400 c from 1.0 kPa"; D3 0.25 ms "a jump at 1.5 kPa to 1.0 pm"; E2 0.45 ms "no clear pitch". "The lumped model's margins for these were +0.01..+0.04: on the shell, whose dynamics differ, they don't carry. The magic lag doesn't fix the shell cleanly."
- verdict: falsified (not a clean fix); one inconclusive hint (C3 0.25 ms)
- why: the shell's own 2 kHz resonance; the lumped model doesn't contain that loop.
- retry only if: (proposed) the C3 0.25 ms run lengthened (the record says "it may still be growing at the end of the run"), and a lag on a shell whose 2 kHz resonance is damped (lip_loss 3, B-133).
- invalidated later?: no. **Near-repeat** of the lag family: reed lab two-rate reed (2026-12-07, reader C), the oboe's R2 lag and the lag in K. 314 (oboe readers), this session's B-116/B-117/B-122/B-126, and again at ff in B-135. Each later instance cites the earlier (knew).
- links: [reports/woodwind/bassoon/hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) (9), [reports/woodwind/bassoon/hb/shell_onset_lag_C3_250.txt](../../../reports/woodwind/bassoon/hb/shell_onset_lag_C3_250.txt), [reports/woodwind/bassoon/hb/kind_shell_lags.txt](../../../reports/woodwind/bassoon/hb/kind_shell_lags.txt), [scripts/woodwind/bassoon_shell_play.py](../../../scripts/woodwind/bassoon_shell_play.py) (`Lagged`); commit f389971

### B-128 The practising player, run 1 (C3, D3, G2, E2 x 2 seeds; EAR 1)
- date: 2026-12-08   instrument: bassoon
- hypothesis: (the user: "the random walk would work as the continuous note is playing, because some of the issues might be that it's hard to start a note at pp") walk the embouchure while the note sounds and keep what sounds closer to a human pp.
- family: players and searches (practising player); embouchure; breath
- depth: search (on the shell (deep) reed)
- method: `scripts/woodwind/bassoon_practice_live.py` (new `ShellReed.set_lip_press`, `set_lip_body`). Starts at mf (Bn1's mf breath, Grothe's mf lip force, two relaxed lips at 10.75 mm, Gazengel's 'human small' bodies); every 0.31 s a move (ramp 40 ms, settle 120 ms, listen 150 ms) of the breath (0.8-3.0 kPa), each lip's press (-400..1500 um, provisional), lip spring (Gazengel 300-11 um/N) and damping (2-29 N s/m; below 5.8 provisional); (1 + 1) walk, 1/5 rule. First ear: the mouthpiece pressure re the note's ff heard the same way: level -17..-11 dB re ff, 1-1.4 kHz band -34..-21 re ff's, odd harmonics present, never shut, steady. 16 s walk, 3 s hold, held end judged offline on the radiated sound. ~20 min a session, 12 in parallel. 8 sessions (`live_run1.txt`, `live_<note>_s<seed>.json`).
- result (hb/README.md section 9 table): **D3 s1** 50 / 0 / 4 trials ok / not note / silent, held **-16.8 dB** re our ff, **+3.3 dB** > 1 kHz re TinySOL pp, "note, 5 c flat, steady"; **G2 s2** 33 / 18 / 3, **-17.3 dB**, **-1.8 dB**, "note, 20 c sharp, steady"; C3 s1 silent ("the best state lost on the way back"); C3 s2 -11.3, +13.2, octave; D3 s2, E2 s2 silent; E2 s1 / G2 s1 -14.6 / -12.5, +10.8 / +12.3, octave. "**Two notes reach the human pp, level and darkness both, for the first time on the deep reed.**" Embouchures: D3 1.73 kPa, press lower / upper +430 / +186 um, 6.9 kN/m (145 um/N), 2.0 N s/m (Bn1 pp breath 1.96 kPa, Grothe pp lip 5.4 N); G2 1.27 kPa, **+703 / -182 um**, 5.3 kN/m (189 um/N), 29 N s/m (Bn1 1.76 kPa, 5.1 N). "The lips' damping went to the ends of its range, 2 (provisional) and 29 N s/m (Gazengel's top): not one rule yet."
- verdict: inconclusive (2 / 8 sessions met the then-ear's pass; later stricter tone bands fail them, B-136)
- why: the walk reaches states a start from rest skips; the lower lip pressed more than the upper, the breath under Bn1's pp.
- retry only if: superseded by runs 3-4 (fixed ear).
- invalidated later?: **partly**: the pass used the energy above 1 kHz only; with the spectral bands (run 3) "Every one of these misses the bands above 1.4 kHz by 9-13 dB". Run 1 was walked with EAR 1 references (`live_run1.txt`: G2's ff reference `harm_share` 0.062, i.e. the peak-bin f0 fault) but its held-end numbers are judged offline on the radiated sound (level re our ff, > 1 kHz re TinySOL), independent of the live ear's f0. G2 s2's state was not found again in runs 3-4 (run 3 G2 s2 held silent; run 4 G2 s2 -18.7 dB, -3.2).
- links: [reports/woodwind/bassoon/hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) (9), [reports/woodwind/bassoon/practice/live_run1.txt](../../../reports/woodwind/bassoon/practice/live_run1.txt), [reports/woodwind/bassoon/practice/live_D3_s1.json](../../../reports/woodwind/bassoon/practice/live_D3_s1.json), [reports/woodwind/bassoon/practice/live_G2_s2.json](../../../reports/woodwind/bassoon/practice/live_G2_s2.json), [scripts/woodwind/bassoon_practice_live.py](../../../scripts/woodwind/bassoon_practice_live.py), [tutti/woodwind/depth/shell_reed.py](../../../tutti/woodwind/depth/shell_reed.py); commit f389971

### B-129 Replay: not luck, not hysteresis
- date: 2026-12-08   instrument: bassoon
- hypothesis: the found embouchures are states of the reed, not path accidents.
- family: players and searches
- depth: shell (deep) reed
- method: `bassoon_practice_live.py --replay`: each found embouchure eased in from mf over 1 s or 0.3 s, or started cold (`replay_run1.txt`, `live_*_replay_r*.json`); listening files `practice/listen/D3_tinysol_then_s1_replay_r0_s1_replay_r1_s1.wav`, `G2_tinysol_then_s2_replay_r0_s2_replay_r1_s2.wav` (made by `bassoon_practice_listen.py`).
- result (hb/README.md section 9): "lands on the same state (D3 -16.8 dB / +3.3, G2 -17.3 / -1.8, all six). The cold starts speak with a short blip (D3: a 60 ms twelfth; G2: 0.5 s in-between) then the note. C3's found state replays at -9.4 dB, +8 dB (plays, too loud and bright); E2's is the octave." replay_run1.txt: D3 r1 / r0.3 / r0 -16.76 / -16.75 / -16.76, +3.33; G2 -17.26 / -17.25 / -17.29, -1.78.
- verdict: verified (reproducible in the model; not heard: the listening files await the ear)
- why: the embouchure, not the path, sets the state.
- retry only if: n/a
- invalidated later?: as B-128 (tone bands).
- links: [reports/woodwind/bassoon/practice/replay_run1.txt](../../../reports/woodwind/bassoon/practice/replay_run1.txt), [reports/woodwind/bassoon/practice/listen/](../../../reports/woodwind/bassoon/practice/listen/), [scripts/woodwind/bassoon_practice_listen.py](../../../scripts/woodwind/bassoon_practice_listen.py); commit f389971

### B-130 Run 2 (16 other notes) and the ear's faults found (EAR 1 -> comb_f0, EAR 2)
- date: 2026-12-08   instrument: bassoon
- hypothesis: extend the practice to the other 16 first-register notes.
- family: players and searches; measure/tool
- depth: search
- method: `live_run2.txt`: ff references for 16 notes (EAR 1), then sessions; crashed on C2 (`KeyError: 'C2 pp'`, TinySOL has no C2 pp).
- result (hb/README.md section 10 "The ear, fixed"): showed "A#1 s1 held a doubled period that the ear called the note (`sub_share` ... now counts), B1 started in the octave and never left (a flat penalty: now graded), bests were lost on the way back (a rejected move now ramps back and re-listens)". "**A bug that hid a third of the notes:** the ear's f0 was the peak bin of a 0.15 s window (6.7 Hz coarse) and the harmonics were read at multiples of it ... On F#2, G2, A2, A#2, D#3, E3, F3 the ff references read 'not the note' (harm_share ~0) and their bands came out -20..-45 dB. `comb_f0` ... fixes it (synthetic notes 58-175 Hz, +-40 c: harm_share 0.99, octave odd 0.00)." live_run2.txt: F#2 ff harm_share 0.0003, A2 0.0002, A#2 0.0006, D#3 0.0005, E3 0.00002, F3 0.0001. Sessions finished before the crash: A#1 s1 -18.8 dB, +6.2; A#1 s2 silent; B1 s1 / s2 -0.7 / -0.3 dB, +10.8 / +11.6.
- verdict: superseded (a tool fault found and fixed)
- why: a 0.15 s window's bin is 6.7 Hz; harmonic n's error grows with n.
- retry only if: n/a
- invalidated later?: **yes**: run 2's ff references (EAR 1) and the A#1 / B1 sessions walked on them; `EAR = 2` in `bassoon_practice_live.py` marks re-measured references in `live_ff.json` (`ear` key).
- links: [reports/woodwind/bassoon/hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) (10), [reports/woodwind/bassoon/practice/live_run2.txt](../../../reports/woodwind/bassoon/practice/live_run2.txt), [scripts/woodwind/bassoon_practice_live.py](../../../scripts/woodwind/bassoon_practice_live.py) (`comb_f0`, `EAR`); commit 21ad914

### B-131 The ff references re-measured (EAR 2), and with lip_loss 1 / 3
- date: 2026-12-08   instrument: bassoon
- hypothesis: each note's ff on the practice's reed is the live ear's reference.
- family: measure/tool; players and searches
- depth: shell (deep) reed
- method: `bassoon_practice_live.py --ff-only` (`ff_refs_ear2.txt`; `live_ff.json` keys "<note> x10.75", "x10.75 ll1", "x10.75 ll3": 78 entries); ff lips, else the ff breath on the mf lips (`ff_mf`).
- result (hb/README.md section 10; ff_refs_ear2.txt): "**No ff on either lips: F#2, A2, D#3** (today's reed); those notes have no reference and aren't practised." ff_mf used for D#2 (lip_loss 0; listed after its failed ff), G#2, A#2, C3, D3, E3, F3. With lip_loss 3: B1, F#2, G#2, A2, E3 no ff; with lip_loss 1: F#2, G#2, A2 no ff.
- verdict: verified (as references in the model)
- why: n/a
- retry only if: the reed changes (each reed needs its own references; FF_LADDER in B-145).
- invalidated later?: no. Oddity: ff_refs_ear2.txt lists F#2 ff (lip_loss 0) with harm_share 0.98 yet "F#2 ff: no ff on either lips" (is_note also needs odd_share > 0.1 and level; not explained in the README).
- links: [reports/woodwind/bassoon/practice/ff_refs_ear2.txt](../../../reports/woodwind/bassoon/practice/ff_refs_ear2.txt), [reports/woodwind/bassoon/practice/live_ff.json](../../../reports/woodwind/bassoon/practice/live_ff.json); commit 21ad914

### B-132 The tone at ff, the deep reed against the players
- date: 2026-12-08   instrument: bassoon
- hypothesis: is the excess brightness at ff too, or only at pp?
- family: the passive path; measure/tool
- depth: shell (deep) reed
- method: `bassoon_practice_summary.py --ff`: radiated ff bands re < 500 Hz minus the players' ff (mean of TinySOL and Iowa), median over the notes that sound.
- result (hb/README.md section 10 "The tone at ff"): today's (two relaxed lips, 'human small') 17 notes: 0.5-1 kHz +0.6, 1-1.4 +3.5, **1.4-2 +7.2**, **2-4 +10.9**; lip_loss 1 (17): +0.2, +5.1, +7.5, +10.1; lip_loss 3 (15): -1.0, +3.7, +5.9, +8.3. "The mids at ff are right; the fizz is above 1.4 kHz (the earlier finding, reed_to_room/README.md)."
- verdict: verified (against TinySOL / Iowa)
- why: open (B-135).
- retry only if: n/a
- invalidated later?: no. Agrees with reed_to_room (reader C): "+9..+16 at 1.4-4 kHz against the players' ff" on Bb1.
- links: [reports/woodwind/bassoon/hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) (10), [scripts/woodwind/bassoon_practice_summary.py](../../../scripts/woodwind/bassoon_practice_summary.py); commit 21ad914

### B-133 The lips' tissue loss (`ShellReed.lip_loss`), small signal
- date: 2026-12-08   instrument: bassoon
- hypothesis: a lossy lip (Gazengel's near-critical lips, zeta 0.64-1.08, loss factor ~1.3-2.2) takes down the reed's ~2 kHz rise (the fizz) and leaves the response flat below 1 kHz.
- family: lip damping / lip tissue
- depth: shell (deep) reed, small signal
- method: `bassoon_lip_loss.py D3` (`lip_loss_D3_x10.75.json`), `LIP_X_MM=7 bassoon_lip_loss.py D3` (`lip_loss_D3_x7.json`); hysteretic lip_loss x cushion stiffness / omega per mode.
- result (hb/README.md section 10): slit response re 100 Hz, lip_loss 0: 500 Hz -1.6 dB / +3 deg, 1 kHz +0.7 / -2, 1.4 kHz +4.3 / -12, **2 kHz +9.3 / -110**, 3 kHz -7.0 / -157; lip_loss 1: 2 kHz +3.5 / -94; lip_loss 3: 1.4 kHz -0.6 / -46, 2 kHz -2.4 / -84. "At 3 the reed's own ~2 kHz resonance is gone and the response is flat with a growing lag: the measured real reed's shape (the oboe's: flat to 1.7 kHz, 15-35 deg)." At 7 mm: "lip_loss 1: +1.0 dB at 2 kHz against +6.9 without; 3: a roll-off from 1 kHz, -5 dB at 2 kHz".
- verdict: verified in small signal (model; sourced loss range)
- why: the cushion's loss damps the reed's own resonance.
- retry only if: n/a
- invalidated later?: on the tube small (B-134).
- links: [reports/woodwind/bassoon/hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) (10), [reports/woodwind/bassoon/hb/lip_loss_D3_x10.75.json](../../../reports/woodwind/bassoon/hb/lip_loss_D3_x10.75.json), [reports/woodwind/bassoon/hb/lip_loss_D3_x7.json](../../../reports/woodwind/bassoon/hb/lip_loss_D3_x7.json), [scripts/woodwind/bassoon_lip_loss.py](../../../scripts/woodwind/bassoon_lip_loss.py), [tutti/woodwind/depth/shell_reed.py](../../../tutti/woodwind/depth/shell_reed.py) (`lip_loss`); commit 21ad914

### B-134 lip_loss on the tube (the fizz at ff)
- date: 2026-12-08   instrument: bassoon
- hypothesis: B-133's flattening removes the fizz on the instrument.
- family: lip damping / lip tissue
- depth: shell (deep) reed
- method: ff references with lip_loss 1 and 3 (B-131, B-132).
- result (hb/README.md section 10): "**On the tube it buys 1-2.5 dB** of the fizz (table above), and three more notes lose their ff." (lip_loss 3: 1.4-2 kHz +5.9, 2-4 kHz +8.3 against today's +7.2 / +10.9.)
- verdict: falsified (as the fizz's fix)
- why: B-135: the fizz is "not mainly the reed's resonance".
- retry only if: record gives none.
- invalidated later?: not as measured (1.4-4 kHz, the standard embouchure, the lip at 10.75 mm, a per-mode loss), but **the lip's damping as a pad on the blade near the tip, with the embouchure retrimmed, takes 4-8 kHz to the players' (B-199, B-203, 2026-12-11)**. **Near-repeat (third time for lip damping)**: the pp lead 3's tight-lip damping to Q 0.65 (2026-12-06/07, pp/README.md: "leaves 2 kHz unchanged") and decision 12(c)'s human lip damping, falsified (2026-12-07, lip/README.md). hb section 10 does not cite either; it is aimed at the tone, the earlier ones at 2 kHz and the onset. Then a fourth time as a reed-walk dimension (`lip_loss` 0-3, B-142) and in run 5 (B-138).
- links: [reports/woodwind/bassoon/hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) (10), [reports/woodwind/bassoon/pp/README.md](../../../reports/woodwind/bassoon/pp/README.md), [reports/woodwind/bassoon/lip/README.md](../../../reports/woodwind/bassoon/lip/README.md); commit 21ad914

### B-135 Where the fizz is made (`bassoon_fizz_split.py`, D2 ff)
- date: 2026-12-08   instrument: bassoon
- hypothesis: split the radiated fizz into the slit's area S, its speed v, the flow q = S v, the mouthpiece pressure and the radiated sound, to say whether the reed's motion, the pressure across the slit, or the slit's corners make it.
- family: measure/tool; the flow law; reed closing; the passive path
- depth: shell (deep) reed
- method: `bassoon_fizz_split.py D2 [LIP_LOSS]` (~2 min; `fizz_D2_ff_0.json`, `_mf_0`, `_mf_3`, `_lag_us250`, `_lag_us250_lip_loss3_lag_fc_hz20000`); open-loop corner rounding S -> sqrt(S^2 + e^2) - e.
- result (hb/README.md section 10 "Where the fizz is made"): bands re < 500 Hz (0.5-1 / 1-1.4 / 1.4-2 / 2-4 kHz): S -15.3 / -17.0 / -20.4 / -36.5; v -15.1 / -24.7 / -32.9 / -36.2; q -8.1 / -12.5 / -14.7 / -22.4; **mouthpiece -10.9 / -27.4 / -30.0 / -34.1; radiated +1.5 / -9.3 / -14.9 / -16.8**; players' ff -11.5..-5.5 / -23.8..-16.3 / -33.4..-28.0 / -41.0..-29.0. "**Not the slit's shutting corner.** S rounded where it shuts ... takes 0.2-3 dB off every band alike". "**Not mainly the reed's resonance.** lip_loss 3 ... darkens S by 4-6 dB at 1-2 kHz and the radiated by 2." "The flow is brighter than both its factors because its low harmonics cancel". "The vocal tract (H3 ...) moved the tone by ~1 dB." Magic lag at ff: "band-limited (0.25 ms under 800 Hz) D2 ff is silent; whole-band with lip_loss 3 ... it blows up. Not a route to the tone."
- verdict: inconclusive (rules out the corner and mainly the resonance; does not split reed vs passive path)
- why: S and v in opposition at f1 cancel the flow's fundamental.
- retry only if: (proposed, from this table) compare the mouthpiece pressure's bands with a measured reed pressure above 1.4 kHz, or the mouthpiece-to-room gain (here mouthpiece -30.0 / -34.1 -> radiated -14.9 / -16.8 at 1.4-2 / 2-4 kHz) with a measured transfer above 1.4 kHz. This is the main session's hypothesis 2 (the fizz partly passive); the split did not test it.
- invalidated later?: no
- links: [reports/woodwind/bassoon/hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) (10), [reports/woodwind/bassoon/hb/fizz_D2_ff_0.json](../../../reports/woodwind/bassoon/hb/fizz_D2_ff_0.json), [scripts/woodwind/bassoon_fizz_split.py](../../../scripts/woodwind/bassoon_fizz_split.py); commit 21ad914

### B-136 Run 3: 17 notes x 2 seeds with the fixed ear (`_ear2`)
- date: 2026-12-08   instrument: bassoon
- hypothesis: with comb_f0, EAR 2 references and the spectral ear (radiated bands re < 500 Hz against TinySOL..Iowa +-3 dB, through the note's own mouthpiece-to-room transfer measured on our ff), the walk finds human pp states on the other notes.
- family: players and searches
- depth: search (shell (deep) reed)
- method: `bassoon_practice_live.py --suffix _ear2` (`live_run3.txt`, `live_*_ear2.json`); `bassoon_practice_summary.py --glob 'live_*_ear2.json'`. Strict pass: the note, level in -17..-11 re ff, > 1 kHz within 5 dB of TinySOL, and no band more than 3 dB outside the players'.
- result (hb/README.md section 10 "Run 3"): "**0 / 34**" strict. By run 1's pass: "**D3 s1** (-13.4 dB, +2.2), **F3 s1 / s2** (-14.4 / +0.1, -13.9 / -3.7): 2 notes; C#3 s1 just under the band (-18.7, -1.9), s2 just over in brightness (-13.2, +5.9). Every one of these misses the bands above 1.4 kHz by 9-13 dB: the fizz, as at ff." "The low register (A#1-E2) finds nothing." "**13 of 34 held ends lost what the walk had found** (held score 60-70 ... including G2 and D3 s2, which run 1 held)". "**The pitch drifts**: the kept states sit +30..+60 c re the nominal on 15 sessions."
- verdict: falsified (no pp passes the tone)
- why: the fizz above 1.4 kHz; the hold-end procedure lost states.
- retry only if: superseded by run 4.
- invalidated later?: 13 held ends invalid by a procedure fault (fixed for run 4).
- links: [reports/woodwind/bassoon/hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) (10), [reports/woodwind/bassoon/practice/live_run3.txt](../../../reports/woodwind/bassoon/practice/live_run3.txt), [scripts/woodwind/bassoon_practice_summary.py](../../../scripts/woodwind/bassoon_practice_summary.py); commit 21ad914

### B-137 Run 4: the held end on a verified state, pitch charged, steps annealed (`_ear3`)
- date: 2026-12-08   instrument: bassoon
- hypothesis: with run 3's procedure faults fixed, the level and tone can both be reached.
- family: players and searches
- depth: search (shell (deep) reed)
- method: all 20 notes x 2 seeds (F#2, A2, D#3 not walked), walk 20 s; the walk ends only on a state just heard and kept (within 1 of the best, up to 5 s over); steps shrink to a third over the last third; pitch charged re the note's ff beyond 15 c (0.1 a cent; provisional). `live_run4.txt`, `live_*_ear3.json`.
- result (hb/README.md section 10 "Run 4"): "**0 / 34** by the strict pass, and none by run 1's either". "The level is reachable on the middle notes: C3 s1 (-11.0 dB), C#3 s1 (-16.3), D3 s1 (-12.7) hold a whole note in H0's band; B1 s1, C#2 s1 reach it on the twelfth. G2 s1 / s2 overshoot (-19)." "The tone misses everywhere: ... the bands above 1.4 kHz sit 8-14 dB over the players' (C3 s1: 0, 1, 1, 14; D3 s1: 8, 0, 10, 11; C#3 s1: 0, 0, 10, 6)." "**Five held ends died after the walk stopped moving** (D3 s2, E2 s2, F3 s2, G#2 s2, C#2 s2: unpitched) ... the pp states found are marginal (they last the 0.15 s listen, not 3 s of hold)." "The low register ends in the wrong regime (A#1-F2: octave, twelfth, 'below')." "So the player's fixes didn't make a pp: what's left is the tone (no embouchure removes the fizz) and the pp states' fragility."
- verdict: falsified
- why: the fizz; fragile states.
- retry only if: a reed / path change that removes the fizz at ff first (the main session's assessment).
- invalidated later?: no. Note: runs 3 and 4 use the same seeds (1, 2); some walks repeat run 3's kept embouchure exactly (D3 s1 and C2 s1: identical params in live_run3.txt and live_run4.txt), so the two runs are not independent samples.
- links: [reports/woodwind/bassoon/hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) (10), [reports/woodwind/bassoon/practice/live_run4.txt](../../../reports/woodwind/bassoon/practice/live_run4.txt); commit e659669

### B-138 Run 5: lips at 7 mm with lip_loss 2 (stopped)
- date: 2026-12-08   instrument: bassoon
- hypothesis: the lips nearer the tip with the sourced tissue loss flatten the response and take the fizz.
- family: lip damping / lip tissue; embouchure (place); players and searches
- depth: search
- method: `bassoon_practice_live.py` structure switches; output `practice/live_run5.txt` (untracked).
- result: "Run 5 (the lips at 7 mm with lip_loss 2) was stopped for the reed walk, which has both among its dimensions." (hb/README.md section 10). `live_run5.txt` is empty (0 bytes).
- verdict: inconclusive (not run to completion)
- why: n/a
- retry only if: (proposed) if walk2's best moves toward x_lip ~7 mm / lip_loss ~2, run it as a fixed structure.
- invalidated later?: n/a
- links: [reports/woodwind/bassoon/hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) (10), [reports/woodwind/bassoon/practice/live_run5.txt](../../../reports/woodwind/bassoon/practice/live_run5.txt); commit e659669

### B-139 The full range Bb1-D5 (WFG's fingerings) on the passive tube and today's lumped reed
- date: 2026-12-08   instrument: bassoon
- hypothesis: (the user: "extend the instrument to its full range so we can test those notes"; the human pp might come easier in the middle of the instrument)
- family: tuning / design (fingering); the passive path
- depth: passive + lumped reed
- method: `bassoon.CHART_UPPER` F#3-D5 from WFG's Heckel chart (`scripts/woodwind/parse_wfg_bassoon.py` -> `data/datasheets/wfg_bassoon_chart.csv`, `wfg_bassoon.provenance.yaml`; `test_upper_chart_is_wfgs`); half holes via `bassoon.hole_fractions` (1/4 / 1/2 / 3/4 covered -> 0.75 / 0.5 / 0.25 open); whisper key released from A3; flick keys at 448.8, 391.9, 354.1 mm (provisional: `bassoon_range.py flicks` can't tell the five candidates apart). `bassoon_range.py passive` (`range/passive.json`); `bassoon_b3.py play --name upper` (`b3/upper.json`), pp / mf / ff, the default reed.
- result (range/README.md): "**F#3-G#3 play**: whole notes at every dynamic, within 50 c" (F#3 -3 / -10 / -19 c; G3 -17 / -34 / -48; G#3 -17 / -22 / -27). "**A3-E4 sound, a semitone or more flat** ... the reed pulls them 200-300 c below their passive peaks, where it pulls the first register 0-160 c ... The ff falls lower still (-214..-255 c)." (e.g. A#3 -75 / -126 / -138 c; C#4 -137 / -178c / -255c). "**F4 up mostly don't play**: from the third mode up the target peak is weaker than a lower one (F#4-D5 -0.2..-8.7 dB)". "The first register is unchanged (checked against HEAD)". Upper fingerings unfitted.
- verdict: verified (passive peaks per fingering) / not adopted as tuned (A3 up flat, upper unfitted)
- why: "the reed's volume and compliance are a length correction that the cone's higher modes don't share".
- retry only if: "Tuning them is its own job (a played-pitch fit of the register vents, which the first register doesn't use)."
- invalidated later?: no. **Contradiction with memory**: bassoon-plan.md says "A3-E4 sound 75-150 c flat"; the README and commit db2330c say "a semitone or more flat" (the pp column alone spans -75..-137 c, mf -124..-205 c).
- links: [reports/woodwind/bassoon/range/README.md](../../../reports/woodwind/bassoon/range/README.md), [reports/woodwind/bassoon/range/passive.json](../../../reports/woodwind/bassoon/range/passive.json), [reports/woodwind/bassoon/b3/upper.json](../../../reports/woodwind/bassoon/b3/upper.json), [scripts/woodwind/bassoon_range.py](../../../scripts/woodwind/bassoon_range.py), [scripts/woodwind/parse_wfg_bassoon.py](../../../scripts/woodwind/parse_wfg_bassoon.py), [data/datasheets/wfg_bassoon_chart.csv](../../../data/datasheets/wfg_bassoon_chart.csv); commit db2330c

### B-140 The human target extended to B4
- date: 2026-12-08   instrument: bassoon
- hypothesis: the practising player needs per-note targets up the range.
- family: measure/tool (target)
- depth: measure/tool
- method: `bassoon_human.py target` keeps every set's per-note values Bb1-B4 (TinySOL, Iowa's C4B4 / C5D5 runs, RWC, Philharmonia).
- result (range/README.md "The human target up the range"): "the summary (H0's table) is over the first register as before and unchanged. C5-D5 are left out: the band tilt is re the harmonics under 500 Hz, which those notes don't have."
- verdict: verified (data extension)
- why: n/a
- retry only if: n/a
- invalidated later?: no
- links: [reports/woodwind/bassoon/range/README.md](../../../reports/woodwind/bassoon/range/README.md), [reports/woodwind/bassoon/human/target.json](../../../reports/woodwind/bassoon/human/target.json); commit db2330c

### B-141 The reed walk's smoke run (today's reed, D3, 1 s walk)
- date: 2026-12-08   instrument: bassoon
- hypothesis: check the reed walk's scoring on today's reed.
- family: players and searches (reed walk)
- depth: search
- method: `bassoon_reed_walk.py` smoke, D3, walk 1 s.
- result (hb/README.md section 10 "The reed walk"): "Today's reed on D3 (the smoke run, a 1 s walk): 44.7 (pp 29.2, its ff +18.6 dB over the players above 1.4 kHz)."
- verdict: verified (tool check)
- why: n/a
- retry only if: n/a
- invalidated later?: no
- links: [reports/woodwind/bassoon/hb/README.md](../../../reports/woodwind/bassoon/hb/README.md) (10), [scripts/woodwind/bassoon_reed_walk.py](../../../scripts/woodwind/bassoon_reed_walk.py); commit e659669

### B-142 The reed walk, walk1 (gen 1; biased: no ff ladder)
- date: 2026-12-08   instrument: bassoon
- hypothesis: (the user's idea) the random walk taken to the reed itself: an outer ES over how the reed is made, the practising player walking the embouchure live on each reed.
- family: players and searches (reed walk); stiffness, material, cane, scrape; the reed's own loss; lip damping / lip tissue; embouchure (place); reed closing / seam
- depth: search (shell (deep) reed)
- method: `scripts/woodwind/bassoon_reed_walk.py` (committed e659669): STRUCT `e_long_gpa` 1.0-5.0 (Ukshini & Dirckx 2020; below 1.5 provisional), `e_ratio` 0.03-0.30, `thick_scale` 0.8-1.5 (provisional), `a_tip_mm` 0.5-0.9 (provisional), `seam_m` 0.2-0.8 mm (provisional), `eta_x` 0.5-4.0, `lip_loss` 0-3 (Gazengel), `x_lip_mm` 6-13 (provisional). Score per note = the held pp's live-ear score + 0.5 x each dB of the ff's bands beyond 3 dB of the players' ff + 60 for no ff (NO_FF 60, NO_PP 50). Notes C2, D3, G3; walk_s 12; seed 1. ff: ff lips, else `ff_mf` only.
- result (reed_walk/walk1.txt, walk1.json): gen 1 only on disk ("gen 1: best 32.6 ... tried [60.0, 50.2, 58.1] sigma 0.128 [1558 s]"). The parent = today's reed (score 32.57): C2 held -12.8 dB re ff, cents +32, shut-cost 1.46, ff_d [+1.9, +6.7, +6.1, +9.3]; D3 -24.2 dB (below the band), +58 c, ff_d [+1.5, -1.9, **+18.3, +18.7**]; G3 -16.8 dB, +42.5 c, ff_d [-7.1, -1.6, +3.6, +13.6]. Children: score 60.0 (no ff on all three), 50.2 (no ff on C2 and G3; D3 -21.0 dB on ff_mf), 58.1 (no ff on G3; D3 walk broke, pp 70). Best wavs `walk1_best_C2/D3/G3.wav` (today's reed).
- verdict: superseded (biased)
- why: the record handoff: "walk1 had a bias (no ff ladder: every new reed lost on 'no ff')".
- retry only if: done as walk2 with FF_LADDER (B-145).
- invalidated later?: yes (the bias). **Near-repeat**: every STRUCT dimension failed alone earlier for the onset or the tone: the reed's loss (H4, B-108), cane's modulus (H4, B-109; with a different wet-cane source), the scrape (Ewell's reeds, B-110), lip loss (B-133/B-134; earlier lip damping twice), lip place (deep reed, B-121). STRUCT's source strings show it knew of H4 (eta_x) but the score changed from the onset to the fizz, so the dimensions are retried against a new measure.
- links: [reports/woodwind/bassoon/reed_walk/walk1.txt](../../../reports/woodwind/bassoon/reed_walk/walk1.txt), [reports/woodwind/bassoon/reed_walk/walk1.json](../../../reports/woodwind/bassoon/reed_walk/walk1.json), [scripts/woodwind/bassoon_reed_walk.py](../../../scripts/woodwind/bassoon_reed_walk.py); commit e659669 (script; walk1 outputs untracked)

### B-143 The deep shell reed's ff up the range (uncommitted)
- date: 2026-12-08   instrument: bassoon
- hypothesis: which upper notes give the practising player an ff reference on the seam reed.
- family: measure/tool; tuning / design
- depth: shell (deep) reed
- method: `bassoon_practice_live.py --ff-only` (`practice/ff_refs_upper.txt`); seam reed, Gazengel's lips, Bn1's ff breath; ff lips, else mf lips at the ff breath.
- result (working copy of range/README.md, section "The deep shell reed's ff up the range", not in HEAD): "**F#3, G3, G#3** play on the ff lips (-61, -52, -24 c); **A#3, B3, C4, F#4** only on the mf lips (-7, -60, -59, -61 c); **A3, C#4-F4, G4-B4** give no ff (not periodic at the note). Seven upper notes can be practised; walked: F#3, G3, G#3, A#3, B3, C4 (`live_run_upper.txt`)."
- verdict: verified (references in the model)
- why: n/a
- retry only if: after the upper fingerings are fitted.
- invalidated later?: no
- links: [reports/woodwind/bassoon/range/README.md](../../../reports/woodwind/bassoon/range/README.md) (working copy), [reports/woodwind/bassoon/practice/ff_refs_upper.txt](../../../reports/woodwind/bassoon/practice/ff_refs_upper.txt); uncommitted

### B-144 The upper-notes practice
- date: 2026-12-08   instrument: bassoon
- hypothesis: the human pp comes easier in the middle of the instrument.
- family: players and searches
- depth: search (shell (deep) reed)
- method: run 4's player (`_ear3`) on F#3 G3 G#3 A#3 B3 C4, seed 1, walk 20 s (`practice/live_run_upper.txt`); `bassoon_practice_summary.py --glob 'live_*_s1_ear3.json'`. The human target extended to B4 for it (`bassoon_human.py target`, H0's summary unchanged).
- result (range/README.md, "The deep shell reed's ff up the range"): "**G3 holds a whole note at -14.5 dB re ff**, > 1 kHz +8.6 dB re TinySOL, the bands [3.4, 7.2, 0.0, 3.4] dB outside the players': the nearest any note has come to H0's tone"; "A#3: the note, too loud (-7.6 dB) and bright; F#3 too loud (-2.7) and broken; C4 in between; G#3 and B3 die in the hold." 0 / 6 by the strict pass (G3 misses on 1-1.4 kHz).
- verdict: falsified (as "easier": 1 / 6 reach the level), with one lead: G3's held pp is the darkest yet
- why: unknown; G3 is a second-register note (passive peak +96 c, 4.7 dB over the first register's).
- retry only if: on the step-2 bench (NEXT_STEPS), or to ask why G3's held state is darker (its mouthpiece spectrum against C3-D3's).
- invalidated later?: no
- links: [reports/woodwind/bassoon/range/README.md](../../../reports/woodwind/bassoon/range/README.md), [reports/woodwind/bassoon/practice/live_run_upper.txt](../../../reports/woodwind/bassoon/practice/live_run_upper.txt), [reports/woodwind/bassoon/practice/live_G3_s1_ear3.json](../../../reports/woodwind/bassoon/practice/live_G3_s1_ear3.json); commit e826a4e

### B-145 The reed walk, walk2 (stopped after gen 4, 2026-12-09; plateaued)
- date: 2026-12-08   instrument: bassoon
- hypothesis: walk1 without the bias: each new reed gets the ff bite it needs.
- family: players and searches (reed walk) (+ the families of B-142)
- depth: search (shell (deep) reed)
- method: uncommitted diff of `bassoon_reed_walk.py`: `FF_LADDER = (("ff", 1.0), ("ff_mf", 1.0), ("ff", 0.6), ("ff", 1.6))` (session mode, the lip force x b3's paired forces; provisional), and `lip_x` in `bassoon_practice_live.session` ("the player's bite for this reed"); the walk to pp starts from that bite's mf. The record handoff: "(1+4) ES ... scored on C2 D3 G3".
- result (gen 1, walk2.json): one child beat today's reed, 28.8 against 32.6 (today's isn't logged in walk2: same seed and code path as walk1; logging fixed after, `st["today"]`): `e_long_gpa` 1.956, `e_ratio` 0.161, `thick_scale` 1.116, `a_tip_mm` 0.703, `seam_m` 0.504 mm, `eta_x` 1.749, `lip_loss` 0, `x_lip_mm` 10.6. Per note: C2 pp 18.7 (-19.0 dB re ff, shut 0.51), D3 25.8 (-17.4 dB), G3 15.8 (-14.8 dB, shut 0.74); its ff bands minus the players' D3 [+0.6, -2.4, **+17.4, +16.9**]. The other children 37.9 and 32.4 (one needed the 1.6 x bite). **Across all 7 reeds of walk1 + walk2 gen 1, D3's ff stays +13..+19 dB over the players above 1.4 kHz** whatever the build: the ff fizz barely moves with the reed (consistent with OPEN A1, not proof).
- result (final, gens 1-4, 15 children, stopped by the user 2026-12-09 ~00:50 on the main session's advice):
  - **The score plateaued:** best 28.8 (gen 1), **28.2** (gen 2), then nothing better in gens 3-4 (children 60.0 / 49.4 / 33.8 / 28.6, then 60.0 / 60.0 / 60.0 / 48.8; sigma 0.25 -> 0.18). 5 of 15 children (and 1 of walk1's 3) played no ff on any of the three notes (score 60): the region that plays is narrow and the walk kept stepping out of it.
  - **The best reed (gen 2):** `e_long_gpa` 1.873, `e_ratio` 0.166, `thick_scale` 1.084, `a_tip_mm` 0.752, `seam_m` 0.55 mm, `eta_x` 2.81, `lip_loss` 0, `x_lip_mm` 12.0 (today: 1.671, 0.2533, 1.1392, 0.693, 0.45 mm, 1, 0, 10.75). Per note: C2 pp -14.7 dB re ff (ff bands [-0.1, +1.6, +3.9, +6.0]); D3 pp -18.0 dB (ff [+0.5, -2.7, **+18.2, +16.6**]); G3 pp -16.6 dB (ff [-6.3, -2.2, +4.5, +5.0]). The bands are 0.5-1 / 1-1.4 / 1.4-2 / 2-4 kHz, each re 50-500 Hz, ours minus the mean of TinySOL's and Iowa's ff (`ff_miss`). All three held pp states are in or near H0's level window (-11..-17 dB); the pp's own score (the spectral ear) stayed 15-27, i.e. no pp passes the tone test.
  - **The fizz is note-specific and reed-independent.** Over every reed that played ff (walk1 + walk2, n = 13 on D3, 12 on C2, 8 on G3), ours minus the players at 1.4-2 / 2-4 kHz: **D3 +11.0..+21.1 / +2.8..+19.4** (one outlier at 2-4 kHz; 1.4-2 kHz never below +11), **C2 +1.4..+6.3 / +3.6..+8.5**, **G3 -2.3..+5.9 / -1.2..+14.3**. Eight reed-build dimensions across their sourced ranges move D3's 1.4-2 kHz excess by +-5 dB around +16 and never remove it, while C2 sits near the players with the same reeds. A note-specific excess that no reed removes points to the note's passive path (its fingering's open holes, the chimneys, the radiation), sharpening OPEN A1: D3 is the note to test, not only Bb1 / F3.
  - Summary script: the per-child table was read from walk1.json / walk2.json (`tried`, `per[note].ff_d`).
- verdict: ✘ as a route to the pp (plateau, no pp passes the tone test); ✔ as a check: the reed's build doesn't set D3's ff fizz. Not heard: walk2's best takes (`walk2_best_{C2,D3,G3}.wav`, gen 2's reed) await the ear.
- why: the walk recombines dimensions that each failed alone (FAMILIES 12) and its score mixes the source with a passive error it can't fix (NEXT_STEPS' overfitting point, now with numbers).
- retry only if: the passive path above 1.4 kHz is settled (NEXT_STEPS 1) and the bench matches reality (NEXT_STEPS 2); then re-score with the corrected transfer before walking again. Resume is possible from walk2.json (`--name walk2`).
- invalidated later?: qualified (B-150, B-153, 2026-12-09). D3's excess is made in the path, not the mouthpiece. But "note-specific" is partly the listener's place: the score's one abeam point puts G3 in a null at 1.4-2 kHz (10 dB under its sound power) and D3's 1-1.4 kHz in another (9 dB). In sound power the fizz is on every note.
- links: [reports/woodwind/bassoon/reed_walk/walk2.txt](../../../reports/woodwind/bassoon/reed_walk/walk2.txt), [walk2.json](../../../reports/woodwind/bassoon/reed_walk/walk2.json), [walk1.json](../../../reports/woodwind/bassoon/reed_walk/walk1.json), [scripts/woodwind/bassoon_reed_walk.py](../../../scripts/woodwind/bassoon_reed_walk.py) (committed e826a4e); outputs committed 2026-12-09

### B-146 The offline practising player (`bassoon_practice.py`, untracked, never run)
- date: 2026-12-08 (file 16:14)   instrument: bassoon
- hypothesis: a (1 + lambda) ES over a human's degrees of freedom, each try a full run (`bassoon_shell_play.one`), lips' place and overbite included, the magic lag optional.
- family: players and searches
- depth: search
- method: `scripts/woodwind/bassoon_practice.py` (untracked): DOF pm 1.0-2.8 kPa, lip_n 0.4-8 N, upper_share, x_lip 5-14 mm, overbite -2..4 mm, Gazengel's mass / compliance / damping; outputs would be `practice/<note>_s<seed>.json`, `ff_ref.json`.
- result: no outputs on disk (no `practice/*_s?.json` without the `live_` prefix, no `ff_ref.json`).
- verdict: superseded (by the live player, B-128, before any run on record)
- why: the user's point that pp is hard to start (walk while the note sounds).
- retry only if: (proposed) to test lip place / overbite as walked dimensions offline; record gives none.
- invalidated later?: n/a
- links: [scripts/woodwind/bassoon_practice.py](../../../scripts/woodwind/bassoon_practice.py) (untracked)

### B-147 The tone-hole lattice cutoff of our tube
- date: 2026-12-08 (late)   instrument: bassoon
- hypothesis: our provisional holes make the lattice too open (cutoff too high), so the tube radiates too much above it (Wolfe's double-reed page: "roughly ... 600 Hz* for the bassoon", "very approximate"; small, long holes darken).
- family: the passive path (holes)
- depth: arithmetic on the fitted tube (no simulation)
- method: fc = 0.11 (b / a) v / sqrt(s t) (Wolfe & Smith 2003, Benade 1976; t = chimney + 1.5 b, provisional), the first open holes past each first-register fingering's sounding length; a scratch script (not kept; the formula and inputs are in this row).
- result: our cutoff 330-530 Hz per note, median ~390 Hz (C#2 474, D2 452, F2 394, G2 434, A#2 325, C3 342, D3 342, F3 524).
- verdict: falsified (as "our cutoff is too high": it is at or below Wolfe's rough figure, which would darken, not brighten)
- why: the one-number cutoff doesn't reach 1.4-4 kHz; what happens far above it (hole and bell radiation, wall loss, chimneys, nonlinear hole losses) is untested.
- retry only if: a measured bassoon cutoff (Petersen 2020, `petersen_2020_tonehole_lattice_cutoff_conical.pdf`, is in the sources and wasn't used for this).
- invalidated later?: no
- links: [docs/fable/REEDS_FINDINGS.md](../../fable/REEDS_FINDINGS.md) (the page's earlier visit); web: https://phys.unsw.edu.au/jw/double-reed-acoustics.html, https://phys.unsw.edu.au/jw/cutoff.html

### B-148 A blind LLM's map of the problem (the user's objectivity check)
- date: 2026-12-08 (late)   instrument: bassoon
- hypothesis: (the user) the repo's context gives us tunnel vision; an LLM with no context would propose leads we missed.
- family: literature
- depth: review
- method: the user gave the problem to an LLM with no context: [docs/blind llm insights/bassoon-pp-handoff.md](../../blind%20llm%20insights/bassoon-pp-handoff.md); each lead checked against the repo (grep for its sources and mechanisms).
- result: covered already: low-note pp hard for humans (H0's target), the bifurcation's kind and ramp delay (pp_regime, Bergeot handled by seeded holds; harmonic balance = continuation), Taillard's losses (H4), Almeida 2007's pressure recovery (`double_reed.C_P` 0.8), distributed lips (the shell with lip bodies), playability maps, noise / waver (the crow takes, parked), mouthpiece vs radiated (answered: the mouthpiece matches Grothe's rig), the tract (H3), Grothe's data. **New: Szwarcberg et al. 2024 (B-149) and writing to the experts** (drafts in [expert_emails/](../expert_emails/README.md)).
- verdict: verified (no textbook lead missed); it can't test our interpretations (it never saw the model).
- why: n/a
- retry only if: with the record's interpretations shown to it (a blind review of ESTABLISHED / OPEN), which this wasn't.
- invalidated later?: no
- links: [docs/blind llm insights/bassoon-pp-handoff.md](../../blind%20llm%20insights/bassoon-pp-handoff.md); commit e826a4e

### B-149 Localized nonlinear losses (Szwarcberg et al. 2024): untried, sourced
- date: 2026-12-08 (late)   instrument: bassoon (a clarinet model)
- hypothesis: energy lost to vortex shedding where the air leaves the open end or open holes (p = rho C_nl v|v|) lowers the amplitude's slope at the threshold (onset condition 3, the shallow branch, hb/README.md), and, being amplitude-dependent, acts more at ff.
- family: the passive path (holes, nonlinear); the onset
- depth: literature + a check that our model lacks it
- method: Szwarcberg, Colinot, Vergez & Jousserand, "Oscillation threshold of a Raman clarinet with localized nonlinear losses at the open end", arXiv:2411.18185v4 (2025), filed `cache/woodwind/sources/bassoon/physics/szwarcberg_colinot_vergez_jousserand_2024_raman_clarinet_nonlinear_losses_threshold_arxiv.pdf` with a row in that folder's README; grep of `tutti/woodwind/air.py`, `double_reed.py`, `bassoon*.py` for any nonlinear hole or end loss.
- result: the paper, Sec. 5.2: "localized nonlinear losses significantly reduce the amplitude of the acoustic pressure without altering too much the value of gamma_osc nor changing the nature of the bifurcation"; "the slope of the amplitude around gamma_osc decreases, whereas linear losses increase it ... eventually leading to an inverse bifurcation"; "could help clarinetists to control the softest dynamics". C_nl 0.5 theory, 0.7 measured (Atig 2004, Dalmont & Frappé 2007); said to apply at side holes (Chaigne & Kergomard 2016, 8.4.5.2). **Our tube has no localized nonlinear losses anywhere.**
- verdict: untested (a lead)
- why: a cylinder with an ideal reed: the onset there is direct to begin with; whether the losses help where ours is inverse for the cone's own reason (B-115) is the open part.
- retry only if: n/a (not tried). Cheapest test: add the loss at the first open holes in the harmonic-balance model and read conditions 1-3 (OPEN A9).
- invalidated later?: n/a
- links: the paper above; [cache/woodwind/sources/bassoon/physics/README.md](../../../cache/woodwind/sources/bassoon/physics/README.md) (git-ignored)

### B-150 The fizz split on D3, C2, G3 (and Bb1, F3, D2): mouthpiece or path?
- date: 2026-12-09   instrument: bassoon
- hypothesis: (BASSOON_PASSIVE_PATH_HANDOFF step 1) D3's ff excess at 1.4-2 kHz (B-145) is either already in the mouthpiece pressure (the source, or the reed's coupling to D3's impedance) or appears only between mouthpiece and room (the passive path).
- family: the passive path; measure/tool
- depth: shell (deep) reed, today's build (tag 0); each note as its practising-player ff reference (D3, F3 `ff_mf`, the others `ff`, per `practice/live_ff.json`)
- method: `bassoon_fizz_split.py <note> 0 <mode>` (~1.5 min a note; five in parallel ~2 min); the split now also writes the mouthpiece's and radiated's harmonics (`hb/fizz_*_harm.npz`, to 10 kHz). Read as a difference of differences between notes (the players have only radiated sound).
- result (bands re < 500 Hz, 0.5-1 / 1-1.4 / 1.4-2 / 2-4 kHz; [passive/README.md](../../../reports/woodwind/bassoon/passive/README.md) section 1):
  - **D3:** mouthpiece -15.4 / -31.1 / **-35.4** / -39.3, radiated -4.5 / -24.3 / **-14.9** / -22.2, the players -1.7..+2.3 / -15.9..-6.3 / -28.8..-25.8 / -37.4..-31.8.
  - **C2:** mouthpiece -9.3 / -23.4 / -27.5 / -32.3, radiated -0.5 / -7.6 / -13.8 / -17.5.
  - **G3:** mouthpiece -9.3 / -23.4 / -30.7 / -32.9, radiated -5.1 / -12.6 / -21.9 / -15.0.
  - **At 1.4-2 kHz, D3 against C2:** D3's excess is 6.5 dB larger. It splits into the mouthpiece, -7.9 dB (D3 darker, about as the players' D3 is under their C2, -7.6), and the path, **+6.8 dB**. Against G3: mouthpiece -4.7, path +11.7, players -1.7.
  - **The mouthpiece-to-radiated gain at 1.4-2 kHz:** D3 +20.4, C2 +12.4, G3 +7.7, Bb1 +18.2, F3 +25.6, D2 +15.0.
  - **D2 re-run on today's main:** within 0.7 dB of B-135 (mouthpiece -30.6 / -34.7 against -30.0 / -34.1). The old file is kept; the new one is `passive/fizz_D2_ff_0_main.json`.
  - **Through the flow q as the split point instead:** D3's flow is also darker than C2's at 1.4-2 kHz (-17.6 against -14.3), and its flow-to-room transfer is +2.2 dB brighter.
- verdict: verified (as step 1's answer, within the model): D3's 1.4-2 kHz excess appears between the mouthpiece and the room, not in the mouthpiece.
- why: D3's fingering (LH 1-2, 11 open holes) radiates 1.4-2 kHz far more, per pascal at the mouthpiece, than C2's (2 open) or G3's; see B-153 for how much of that is the listener's place.
- retry only if: n/a.
- invalidated later?: partly qualified by B-153 (the abeam listener) and B-154 (a common part that looks like the source).
- links: [reports/woodwind/bassoon/passive/README.md](../../../reports/woodwind/bassoon/passive/README.md), `reports/woodwind/bassoon/hb/fizz_{D3,F3}_ff_mf_0.json`, `fizz_{C2,G3,A#1}_ff_0.json`, [scripts/woodwind/bassoon_fizz_split.py](../../../scripts/woodwind/bassoon_fizz_split.py); branch bassoon-passive

### B-151 The passive variants on the played ff spectra (base / chim / wall / chim_wall), the decision rule
- date: 2026-12-09   instrument: bassoon
- hypothesis: (step 2; NEXT_STEPS 1 (a)) the closed chimneys and / or Grothe's wall loss bring our ff within ~3 dB of the players at 1.4-4 kHz, D3 above all.
- family: the passive path (chimneys, wall loss)
- depth: passive (pulse-driven transfers), open loop on the deep reed's ff mouthpiece harmonics
- method: `bassoon_reed_to_room.py run --notes D3 C2 G3 D2` (new argument; the default stays Bb1 / F3, whose eight npz regenerate bit for bit; the fingering now as played, `hole_fractions`: G3's half-hole); `apply --notes Bb1 F3 D3 C2 G3 D2` (new): each variant's h_s,r on B-150's mouthpiece harmonics, bands re 50-500 Hz to 5 kHz, against TinySOL / Iowa / Philharmonia ff (the human target's sustains, widened to 5 kHz). Check: 'base' reproduces the played radiated within 0-1.5 dB above 1 kHz (2.5 dB at 0.5-1 kHz). Open loop: a variant's change to the input impedance (and so to the reed) is not in it.
- result (ours minus the mean of TinySOL and Iowa, 0.5-1 / 1-1.4 / 1.4-2 / 2-4 / 4-5 kHz; `passive/apply.txt`):
  - **D3:** base -4.1 / -13.5 / +12.3 / +12.2 / +17.4; chim_wall -5.7 / -13.8 / **+10.3 / +7.2** / +11.8.
  - **C2:** chim_wall +3.2 / +4.5 / +4.5 / +1.0 / +14.5.
  - **G3:** chim_wall -6.5 / -3.9 / +0.6 / +7.5 / +3.5.
  - **Bb1:** chim_wall -2.4 / +1.1 / +8.4 / +5.8 / +14.5.
  - **F3:** chim_wall -7.6 / -6.6 / +4.0 / +5.4 / -0.2.
  - **D2:** chim_wall +9.9 / +8.3 / +12.7 / +7.8 / +20.1.
  - **The chimneys:** -1..-7 dB at 2-4 kHz (D2 -7.1, C2 -6.2, Bb1 -4.5, G3 -3.9, D3 -2.8, F3 -1.2), -4..-7 at 4-5 kHz, nothing at 1.4-2 kHz (-1.2..+0.4).
  - **The wall:** +0.2..-1.7 dB on the tilts.
- verdict: falsified (the decision rule: no variant on any note is within ~3 dB at 1.4-4 kHz; runs 3-4's pp states were not re-scored)
- why: none of the four variants acts at 1.4-2 kHz; the chimneys' resonances lie above 2 kHz (Petersen 2021, Ernoult & Grothe 2023).
- retry only if: a passive change that acts at 1.4-2 kHz is sourced (hole sizes measured, the holes' external interaction, a radiation model checked above 1.5 kHz), or closed loop (the chimneys' effect on the reed itself, untested here).
- invalidated later?: no
- links: [reports/woodwind/bassoon/passive/README.md](../../../reports/woodwind/bassoon/passive/README.md) section 2, [reports/woodwind/bassoon/reed_to_room/apply_A#1_F3_D3_C2_G3_D2.json](../../../reports/woodwind/bassoon/reed_to_room/apply_A%231_F3_D3_C2_G3_D2.json), [scripts/woodwind/bassoon_reed_to_room.py](../../../scripts/woodwind/bassoon_reed_to_room.py); branch bassoon-passive

### B-152 A reference above 1.4 kHz: Grothe 2019 past 1404 Hz, DAGA 2021's bassoonist, the cache's other sources
- date: 2026-12-09   instrument: bassoon
- hypothesis: (step 3) a measured path or a human spectrum above 1.4 kHz exists to split source from path.
- family: literature; the passive path
- depth: reading + arithmetic
- method: the PDFs' text (pymupdf): Grothe & Amengual Garí 2019, Grothe, Amengual Garí & Baskind (DAGA 2021), Grothe & Kob 2019, Grothe, Ioannou & Amengual 2019, Hyronimus & Grothe 2019 (the cache's `bassoon/physics/`); `apply` adds DAGA's bassoonist (B-031's digitized Fig. 3) to Bb1.
- result:
  - **Grothe 2019 has no h_s,r past 1.4 kHz.** Fig. 3's axis is 0.04-1.4 kHz. The excitation "has a flat frequency response below 500 Hz". Fig. 2 is at "fs = 8 kHz". The synthesis showed "a subtle decrease in perceived brightness ... possibly due to the limited bandwidth of the excitation signal". It records a musician's mouthpiece pressure (ys,mus) with the room's (Fig. 2: waveforms only).
  - **DAGA 2021** adds a swept horn driver. Still, "single partials deviate by up to 20 dB from 2 kHz onwards" between the synthesis (the musician's mouthpiece pressure through the measured transfer) and the measured room (Fig. 4). No mouthpiece spectrum is printed.
  - **Grothe & Kob 2019's excitation** reaches "about 1.5 kHz".
  - **Ours (Bb1, one opening) minus DAGA's bassoonist**, 0.5-1 / 1-1.4 / 1.4-2 / 2-4 / 4-5 kHz: base -4.0 / +5.8 / +12.3 / +13.6 / +25.8; chim_wall -3.9 / +5.8 / +12.3 / +8.3 / +18.4.
- verdict: inconclusive (no reference above ~1.5 kHz for the path; DAGA leaves Bb1 +12 dB at 1.4-2 kHz through every variant)
- why: every transfer measurement used a valve whose output falls above ~0.5-1.5 kHz.
- retry only if: Grothe's simultaneous mouthpiece + room recordings of a bassoonist (2019 Fig. 2; DAGA 2021) are obtained: a human mouthpiece spectrum above 1.4 kHz splits source from path directly (ours minus his at the mouthpiece). Proposed for the drafted email to Grothe.
- invalidated later?: partly (B-161): the cache had a measured source above 1.4 kHz, Ishibashi & Idogawa 1985 Fig. 12 (an artificially blown reed's optical opening and internal pressure to 4.9 kHz, C2 / E2; no radiated). Still no path and no human source above ~1.5 kHz.
- links: [reports/woodwind/bassoon/passive/README.md](../../../reports/woodwind/bassoon/passive/README.md) section 3; the PDFs in `cache/woodwind/sources/bassoon/physics/` (git-ignored)

### B-153 The listener's place: one abeam point on an unfolded line vs the sound power
- date: 2026-12-09   instrument: bassoon
- hypothesis: (step 4, the radiation model) the radiated is one point, 1 m abeam the middle of the unfolded line of openings; on fingerings with many open holes the openings interfere there, and the bands carry it.
- family: the passive path (radiation, directivity); measure/tool
- depth: passive (pulse-driven, per opening), weighted by B-150's mouthpiece harmonics
- method: `bassoon_passive_path.py openings` (new; ~20 s): each opening's flow radiated alone as `simulate` does (their sum reproduces `simulate`'s radiated within 1 dB a band: test); the sound power over all directions of the unfolded line (sum_ij s_i s_j* sinc(k d_ij)) and the incoherent sum; `holes` lists each fingering's open holes.
- result (ours minus the players' ff, 0.5-1 / 1-1.4 / 1.4-2 / 2-4 kHz; `passive/openings.txt`):
  - **D3** (11 open holes): abeam -4.1 / -13.5 / +12.3 / +12.3; **sound power -0.6 / -4.3 / +15.6 / +16.3**. At 1-1.4 kHz each opening alone is within 1-4 dB of the total: they cancel at the listener.
  - **G3** (8): abeam -4.5 / -2.1 / +2.6 / +12.5; **sound power +3.6 / +3.0 / +12.8 / +15.3**.
  - **F3** (13): sound power -2.8 / +0.0 / +6.8 / +10.4.
  - **D2** (3): sound power +10.9 / +7.0 / +14.7 / +16.0.
  - **C2** (2): sound power +5.5 / +1.2 / +4.4 / +8.2.
  - **Bb1** (the bell alone): -2.5 / +1.1 / +8.4 / +11.1, whatever the listener.
  - **G3 sat near the players in the reed walk** because the listener stands in a null: its 1.4-2 kHz is 10 dB under its own sound power. D3's 1-1.4 kHz "too dark" is the same effect.
- verdict: verified (within the model; the measured F3 directivity, ±3 dB across the axis, can't check D3 / G3 or above 1.5 kHz): the reed walk's "the fizz is D3's" (B-145) was partly where the listener stands. In sound power the fizz is on every note, +4..+16 dB at 1.4-2 kHz and +8..+16 at 2-4, beyond a microphone's ±3-4 dB (ESTABLISHED A4).
- why: the unfolded line spreads D3's 11 openings over ~1.6 m, so at 1-2 kHz (wavelengths 0.17-0.34 m) their paths to one point differ by fractions of a wavelength that change from band to band. A folded bassoon's openings sit differently; the sound power doesn't depend on the listener.
- retry only if: n/a. **Every spectral score so far** (the practising player's ear, the walk's `ff_miss`, ours in H0) used the abeam point; scoring by the sound power is the user's call.
- invalidated later?: no
- links: [reports/woodwind/bassoon/passive/README.md](../../../reports/woodwind/bassoon/passive/README.md) section 4, [scripts/woodwind/bassoon_passive_path.py](../../../scripts/woodwind/bassoon_passive_path.py), [tests/woodwind/test_bassoon_passive.py](../../../tests/woodwind/test_bassoon_passive.py); branch bassoon-passive

### B-154 The players' edge above 1.4 kHz, missing in ours (the common part of the fizz)
- date: 2026-12-09   instrument: bassoon
- hypothesis: the part of the fizz shared by every note is a spectral edge the players have above the ~1.1-1.2 kHz formant and we lack.
- family: the passive path; the reed (source); measure
- depth: measure (bands of B-151 / B-153)
- method: the fall from the 1-1.4 kHz band to the 1.4-2 kHz band (each re 50-500 Hz) in TinySOL, Iowa, Philharmonia ff, our abeam radiated, our sound power, our mouthpiece, on D3, C2, G3, Bb1, F3, D2.
- result (dB, positive = falls):
  - **The players:** D3 +19.4 / +12.9 / +29.5; C2 +4.2 / +7.8 / +9.9; G3 +14.3 / +15.0 / +15.7; Bb1 +5.1 / +11.6 / +6.1; F3 +12.2 / +5.9 / +19.9; D2 +11.7 / +9.7 / +4.8. Median ~12.
  - **Our sound power:** -3.8 / +2.8 / +4.8 / +1.1 / +2.3 / +3.0.
  - **Our mouthpiece:** +4.3 / +4.1 / +7.3 / +4.9 / +6.0 / +3.0.
  - **For the path alone to make the players' edge,** it would have to fall 4-24 dB more than ours between adjacent bands on every note. That includes Bb1, whose closed-tube path matches Grothe up to 1.4 kHz (B-026), and where no variant acts below 2 kHz.
- verdict: verified (against three player sets): the players fall steeply above ~1.4 kHz on every note, ours doesn't, at the mouthpiece or radiated. Read as the source (a reed with lips falling off above ~1.2-1.4 kHz, where the shell rises to its own ~2 kHz resonance, B-133); **not shown** (lip_loss 3, which damps that resonance, moved D3's ff 1.4-2 kHz by -0.7 dB, `live_ff.json`).
- why: open; source most plausible, the path above 1.4 kHz unmeasured (B-152).
- retry only if: a human mouthpiece spectrum above 1.4 kHz (B-152) or a reed / lip response measured above 1.4 kHz with human lips.
- invalidated later?: no
- links: [reports/woodwind/bassoon/passive/README.md](../../../reports/woodwind/bassoon/passive/README.md) "What every note shares"; branch bassoon-passive

### B-155 The passive variants played closed loop, 23 notes (base / chim / wall / chim_wall)
- date: 2026-12-09 (overnight)   instrument: bassoon
- hypothesis: B-151 put each variant's transfer on today's mouthpiece (open loop); played, the reed answers the changed tube, and a variant could reach the 1.4-4 kHz excess through the reed.
- family: the passive path
- depth: shell reed (the deep reed as each note's ff reference, `live_ff.json`'s kind)
- method: `bassoon_fizz_split.py NOTE '{"chimneys": .., "wall": ..}' MODE reports/woodwind/bassoon/passive/closed` on the 23 notes with an ff reference (A#1-C4, F#4), 4 variants, 96 runs in ~21 min at 12 jobs; `bassoon_passive_path.py closed all`: the mouthpiece, the abeam radiated and the sound power (B-153), bands re 50-500 Hz, against TinySOL and Iowa's ff; medians over the 20 notes every variant plays. Run twice (run 1 before B-157's fix: the noise).
- result (`passive/closed/summary.txt`, medians, dB, 0.5-1 / 1-1.4 / 1.4-2 / 2-4 / 4-5 kHz):
  - **base power - players:** +1.2 / +2.9 / **+8.4 / +10.7** / +16.2 (run 1: +3.4 / +2.9 / +9.2 / +13.7 / +16.8).
  - **chim power - base: 0.0 / -0.1 / -0.5 / -5.5 / -5.9**; the mouthpiece moves under 0.5 dB (the reed doesn't answer). chim power - players +8.1 / +5.7 at 1.4-2 / 2-4 kHz.
  - **wall power - base:** -1.1 / +0.4 / -0.7 / -0.7 / -0.2; costs 1-3 dB of level; D2 (silent) and E3 (+150 c) leave their note.
  - chim_wall = chim.
  - The fall 1-1.4 -> 1.4-2 kHz (median): players +10.0, our mouthpiece +7.4, our sound power +4.6.
  - F#4 is silent in every variant (its `live_ff.json` entry says it plays).
- verdict: falsified (the decision rule, closed loop): no variant within 3 dB at 1.4-4 kHz. The chimneys act at 2-4 kHz only (Petersen's region of rejection), the wall not at all.
- why: the variants are passive and linear: the reed's spectrum doesn't move, and nothing in them acts at 1.4-2 kHz.
- retry only if: a measured path above 1.4 kHz says ours is wrong there.
- invalidated later?: no
- links: [reports/woodwind/bassoon/passive/README.md](../../../reports/woodwind/bassoon/passive/README.md) section 5; `passive/closed/`, `passive/closed_r1/`; branch bassoon-passive

### B-156 The source the players imply through our path
- date: 2026-12-09 (overnight)   instrument: bassoon
- hypothesis: if our path is right, the players' radiated bands minus our path's gain (sound power - mouthpiece) are the mouthpiece the players imply; where it parts from ours, the source is wrong.
- family: the reed (source); the passive path; measure
- depth: measure (B-155's base)
- method: per note, players - (base power - base mouthpiece), bands re 50-500 Hz; medians over the 20 notes (`closed/summary.txt` "implied source").
- result: **implied -15.0 / -30.5 / -42.8 / -48.7 / -62.3 against our mouthpiece -15.4 / -29.1 / -35.0 / -37.9 / -45.1**: within 1.4 dB to 1.4 kHz, then 8-11 dB under ours (17 at 4-5 kHz). Its fall at the edge +12.6 (ours +7.4). Spread over notes 4.5-6.8 dB (ours 3.2-5.8; the players' own 4.7-7.2). Run 1: the same within 1.6 dB.
- verdict: verified (as arithmetic): through our path, the players need a source equal to ours to 1.4 kHz and 8-11 dB darker above, on every note alike. Either the source is too bright above 1.4 kHz, or the path is wrong only above 1.4 kHz, the same on every note.
- why: n/a (a reading of B-155).
- retry only if: n/a; a measured path or human mouthpiece above 1.4 kHz (B-152) tells which.
- invalidated later?: qualified by B-161: the only measured source above 1.4 kHz (Ishibashi's, an artificial mouth) is not darker than ours, so the 'source' reading needs a human source darker than an artificial mouth's; otherwise the path.
- links: [reports/woodwind/bassoon/passive/README.md](../../../reports/woodwind/bassoon/passive/README.md) section 5

### B-157 The deep reed was not reproducible: ARPACK's random start (fixed)
- date: 2026-12-09 (overnight)   instrument: bassoon
- hypothesis: (tool) the same deep-reed run gives the same result.
- family: measure/tool
- depth: shell reed
- method: D3 ff_mf (B-155's base) run twice by the same code; then with `eigsh`'s start vector fixed (a wrapper, then `shell_reed.py` and `reed_shell.Shell.modes`: `v0 = np.ones`), twice again; run 1 against run 2 over 23 notes.
- result: unfixed, D3's shut share 0.061 / 0.057 and the bands +-0.2 dB; fixed, two runs bit for bit identical (the radiated equal). Over 23 notes run 1 against run 2: per band a median |diff| 0.1-0.5 dB (1.2 at 4-5 kHz), up to 5-6 dB on single notes, and **G2 (-69 c) and C3 (+42 c) in another state.** The chimneys' C2 silent in run 1, playing in run 2. Also: `test_bassoon_reed_shell.py` imported `bassoon_shell_play`, which replaces `bassoon_reed.simulate` process-wide; 4 tests of `test_bassoon_reed.py` failed when run after it (an autouse fixture now restores it).
- verdict: verified (a fault, fixed): `ShellReed`'s reduced basis came from ARPACK with a random start; its round-off differed run to run and the played note amplified it. `test_shell_reed_builds_the_same_reed_every_time` (fails without the fix).
- why: n/a.
- retry only if: n/a. Every single deep-reed run before 2026-12-09 night carries that spread (~0.5 dB per band, a state flip on ~1 note in 10); rankings by under ~1 dB were noise. `tutti/strings/harp/shell.py:255` calls `eigsh` the same way (not touched).
- invalidated later?: no
- links: [reports/woodwind/bassoon/passive/README.md](../../../reports/woodwind/bassoon/passive/README.md) "The deep reed was not reproducible"; commit bd5f582

### B-158 The path against Grothe 2014 Fig. 5.17 on the upper notes (above 1.4 kHz)
- date: 2026-12-09 (overnight)   instrument: bassoon
- hypothesis: Fig. 5.17 spans Bb1-D5, so the upper notes' harmonics 1-10 reach 2-3.7 kHz: a measured path (sound - reed, his artificial mouth) above 1.4 kHz (the literature search's pointer).
- family: the passive path; measure
- depth: shell reed (B-155's runs) against the digitized figure
- method: `bassoon_passive_path.py g517`: per harmonic, the path sound - reed (ours abeam and sound power, his), each re its own mean below 500 Hz; ours - his per band.
- result: **no dot above 1.4 kHz on any note:** his reed pressure is under the figure's -24 dB floor from harmonic 4-5 on (G3: h5 -21.7, then nothing). Below: the abeam path +0.1 / -1.1 dB (0.5-1 / 1-1.4 kHz), the sound power +2.2 / +5.1; **our ff mouthpiece darker than his moderate one** (-3.4 / -8.8), as B-028 found on the lumped reed.
- verdict: inconclusive (no data above 1.4 kHz).
- why: the figure's 24 dB range.
- retry only if: his data behind the figure (the email).
- invalidated later?: no
- links: [reports/woodwind/bassoon/passive/README.md](../../../reports/woodwind/bassoon/passive/README.md) "Fig. 5.17 above 1.4 kHz"; `passive/closed/g517_path.txt`

### B-159 A9 at ff: the open holes' jet loss x 0 and x 2
- date: 2026-12-09 (overnight)   instrument: bassoon
- hypothesis: OPEN A9 (Szwarcberg 2024: vortex loss at openings) said "our tube has no nonlinear loss anywhere". The time-domain tube has one: `HOLE_LOSS` (air.py, 1.0) x rho / (2 A^2) U|U| at each open hole. Scaled, does it lower the ff and touch 1.4-4 kHz?
- family: the passive path; nonlinear losses (new)
- depth: shell reed
- method: `bassoon_fizz_split.py NOTE '{"hole_loss": 0 | 2}' MODE reports/woodwind/bassoon/passive/a9` (patches the deep reed's simulate's copy), C3 D3 E2 G2 C2 G3; `bassoon_passive_path.py a9` against B-155's base.
- result (`passive/a9/a9.txt`): **x 2: the level -1.5..-2.7 dB, the pitch -9..-18 c (E2 -54), the bands above 1.4 kHz not darker** (D3, E2 +3..+9 dB abeam); x 0: +2.6..+3.4 dB, sharper. G2 against a base in the other state (B-157): noise.
- verdict: falsified (for the fizz): the holes' jet loss is not the lever. A9's onset question (a shallow branch at pp) stays untested; it needs the loss in the HB model or a ramp.
- why: the loss acts on the holes' large low-frequency flow (the level, the pitch); the 1.4-4 kHz radiation is mostly the bell's (B-153's per-opening split), which has no such term.
- retry only if: a bell loss term, or the onset test.
- invalidated later?: no
- links: [reports/woodwind/bassoon/passive/README.md](../../../reports/woodwind/bassoon/passive/README.md) "A9"

### B-160 The provisional holes' size on D3 and G3 (open loop)
- date: 2026-12-09 (overnight)   instrument: bassoon
- hypothesis: D3's path excess comes with its provisionally sized holes (B-150).
- family: the passive path; tuning / design
- depth: lumped transfer (the pulse), played mouthpiece
- method: `bassoon_passive_path.py openings D3 G3 --hole-scale` with every hole not from Petersen's Table II x 0.8 and x 1.25.
- result: sound power - players at 1.4-2 kHz: D3 +7.0 / +15.6 (x 1) / +15.1, G3 +3.5 / +12.8 / +12.1; but the low bands move as much (D3 1-1.4 kHz -12.5 at x 0.8).
- verdict: inconclusive: the hole sizes retune the tube under a mouthpiece played on the old one.
- why: open loop on a retuned tube.
- retry only if: B1 refit with other hole sizes, then played (a design change: the user's call).
- invalidated later?: no
- links: [reports/woodwind/bassoon/passive/README.md](../../../reports/woodwind/bassoon/passive/README.md) "The provisional holes' size"

### B-161 The deep reed's source above 1.4 kHz against a measured one (Ishibashi & Idogawa 1985 Fig. 12)
- date: 2026-12-09 (overnight)   instrument: bassoon
- hypothesis: B-156 says the players need a source 8-11 dB darker than ours above 1.4 kHz. Ishibashi & Idogawa 1985 measured a bassoon reed's opening (optical, 2 mm from the tip, flat to 20 kHz) and the pressure 30-40 mm in, to 4.9 kHz, on C2 and E2 (an artificial mouth, a medium dynamic): if a real source is darker than ours above 1.4 kHz, it shows there. (B-152's search missed this source; B-023 used it on the lumped reed.)
- family: the reed (source); the passive path; measure
- depth: shell reed (ff, B-155's base, re-run with S(t) and the probe saved)
- method: `bassoon_fizz_split.py C2|E2 '{"chimneys": false}' ff reports/woodwind/bassoon/passive/ishibashi`; `bassoon_passive_path.py ishibashi`: harmonics dB re the strongest, his envelope (data/datasheets/ishibashi_1985_fig8_fig12.csv) at our harmonics, band means.
- result (`passive/ishibashi/ishibashi.txt`, ours - his, 0.5-1 / 1-1.4 / 1.4-2 / 2-3 / 3-4 kHz):
  - **The opening:** E2 -2.7 / -4.8 / **-1.1 / -0.6 / +0.9**; C2 +1.5 / +16.0 / +11.7 / +1.4 / -0.5 (C2's 1-2 kHz excess as on the lumped reed, B-023).
  - **The pressure:** C2 -0.4 / -2.2 / **-4.2** / -8.7 / -14.9; E2 -2.1 / -4.8 / **-5.5** / -6.8 / -15.9 (his above ~2 kHz partly the probe's noise).
  - The fall 1-1.4 -> 1.4-2 kHz of the pressure: his C2 +5.2, E2 +9.5; ours +7.1, +10.2.
  - If a player's source were his, the path's error (ours - real) at 1.4-2 kHz re 0.5-1 kHz: C2 +3.1, E2 +12.5 (sound power; abeam +8.1, +14.2).
  - **Fig. 8's G2 closing pulse** (`bassoon_corners.edges` on the deep reed's G2 ff S(t)): closing 0.253 ms (his loud 0.252), reopening 0.21 (his 0.14-0.60, median 0.37), foot 0.27 (0.29); but shut twice as long (w90 1.85 ms against 0.85, w50 2.3 against 1.5) and **~2.3 closings a period** (his one), as the lumped reed (B-023). The deep reed doesn't slam: its closing is the measured one's. The double closing is G2's (the note that flips state, B-157): C2, D2, E2, F2 close 1.1-1.2 times a period, C#2 1.5.
- verdict: verified (two notes): **the only measured bassoon source above 1.4 kHz is not darker than ours**: the opening equal on E2 to 4 kHz, the internal pressure 4-6 dB darker at 1.4-2 kHz, with the same edge. B-156's "the source is too bright" holds only against a human source that differs from an artificial mouth's by ~8-14 dB above 1.4 kHz; otherwise the path is wrong above 1.4 kHz.
- why: n/a.
- retry only if: n/a. Limits: an artificial mouth (silicone lips), a medium dynamic against our ff (his loud and soft differ 3-5 dB, the waveform alike), a Schreiber bassoon, two notes, the probe tube above ~2 kHz.
- invalidated later?: no
- links: [reports/woodwind/bassoon/passive/README.md](../../../reports/woodwind/bassoon/passive/README.md) "The source against a measured one"; `passive/ishibashi/`

### B-162 The closed chimneys on the deep reed, heard (the user's ear)
- date: 2026-12-09   instrument: bassoon
- hypothesis: B-155's closed-loop variants, base against the resonant closed chimneys (`chimneys=True`), on the deep reed at ff: does the ear prefer either? (On the lumped reed in B3 the chimneys were heard worse.)
- family: the passive path; the ear
- depth: shell reed (ff, B-155's runs; `bassoon_passive_path.py listen`)
- method: `reports/woodwind/bassoon/passive/listen/<note>_ff_{base,chim,tinysol}.wav`, -20 LUFS, A#1 C2 E2 C#3 D3 F3 G3 B3.
- result: the user: the chim version "doesn't sound too bad, it does have a bit of the bassoon's nasal tone"; "some crackle and fizz" heard; "other than that it's not too bad". The user's call: **use the deep reed with the chimneys for the first version of the tuned instrument** (BASSOON_TUNING_HANDOFF.md).
- verdict: heard, chosen for the tuned instrument (not yet a default: the tuned instrument is built behind a switch first). The crackle and fizz stay open (OPEN A1).
- why: n/a (an ear verdict). Unlike B3's lumped reed, where the chimneys were heard worse: the reed under them differs.
- retry only if: n/a.
- invalidated later?: no
- links: [reports/woodwind/bassoon/passive/README.md](../../../reports/woodwind/bassoon/passive/README.md) "For the ear"; [BASSOON_TUNING_HANDOFF.md](../BASSOON_TUNING_HANDOFF.md)

### B-163 The tuned instrument pinned, and the deep reed's pull on the Petersen tube (tuning T0-T1)
- date: 2026-12-09   instrument: bassoon
- hypothesis: the user's detour (BASSOON_TUNING_HANDOFF.md): tune B♭1-D5 at ff on the deep reed with the closed chimneys (B-162). First: pin the instrument, measure how far each played note sits from its passive peak (the pull), and the embouchure's trim range.
- family: tuning (the tube and the embouchure; the reed's build frozen)
- depth: shell reed (ff, chimneys on)
- method: `scripts/woodwind/bassoon_tuning.py pin | pumps | baseline`: `play_tuned(note, body, emb)` against B-155's chim runs; 41 notes, four windows, ±5 % breath; the trim's press -400 / +500 / +1500 um and breath x0.85 / x1.15.
- result (`reports/woodwind/bassoon/tuning/t0_pin.txt`, `t1_baseline_summary.txt`):
  - B-155 reproduced sample for sample (A#1, D3, G3).
  - Today's tube: 7 / 41 pass (±20 c), 6 close, 9 off, **19 no note** (C#4-D5 all, F#2 / A2 octave, A#2, D#3 -173 c, G#3 upper register).
  - **The pull** (played - the passive peak with the chimneys and the reed's volume in front) runs -155..+35 c, and grows with the tube's inharmonicity: from B2 up the second peak lies 86-197 c under twice the first.
  - The trim's range is narrow: -400 um of press kills most notes, +500 um raises a note 20-60 c or flips it, the breath x0.85-1.15 moves it 10-50 c.
- verdict: verified (a baseline).
- why: n/a.
- retry only if: n/a.
- invalidated later?: no
- links: [reports/woodwind/bassoon/tuning/README.md](../../../reports/woodwind/bassoon/tuning/README.md) T0-T1

### B-164 The tube fitted to played pitch, and the channel volume's lever (tuning T2-T3; OPEN A6)
- date: 2026-12-09   instrument: bassoon
- hypothesis: the maker's loop (fit the tube so each peak sits at its nominal less the pull, replay, refit) tunes the first register; the whisper key, flick holes and half-hole covers tune the upper; the channel volume (OPEN A6's lever) retunes the shell.
- family: tuning
- depth: shell reed (ff, chimneys on), the tube's impedance fit (`bassoon_tune.py`)
- method: `bassoon_tuning.py fit1 | fit2`: tiers global (bocal ±15 mm, Veq), holes (provisional radius / chimney 0.6-1.6x), upper (whisper pip, flick holes 1-4, covers), the key map's alternatives; residuals the played targets / 5 c + Petersen's 95 peaks x 0.3 + priors; the register held by a 3 dB margin.
- result (`t2_*.json`, `t3_*.json`):
  - **First register: 7 -> 12 / 20 pass in three rounds** (bocal -13.9 mm, Veq 1.74 cm³, holes); the loop then oscillates because **the pull moves ±40 c from tube to tube** (B2 -50, -21, -71 c): a note's pitch follows its upper peaks too, and a harmonic sum of |Z| predicts it no better than the nearest peak (std 40 vs 47 c over 57 plays).
  - **The channel volume acts only above ~1.65 cm³**: the channel (0.86 cm³) plus the deep reed's own pumping (0.77-0.87 cm³) already make it, so the lump is zero below. OPEN A6's "refit the channel" has no lever under that.
  - **D#3 and F3 don't follow the tube** (D#3 -104..-125 c on three fingerings whose peaks lie 77 c apart).
  - **F#3-C#4**: all eight whole within 40 c (from -72..-132 c and two upper registers); the pip +20 mm (its bound) and 1.24x.
  - **From D#4 up no allowed lever stands the register**: every WFG alternate, with any flick key, leaves the target peak ≤ -0.5 dB re a lower one; vent sizes go to their bounds and the heights fall. C#4 / D4's mode 2 sits 85-130 c flat with the reed's volume in front: the provisional bore's inharmonicity.
  - The tube moved little: Petersen's 95 peaks 46.5 c rms (the replica 45.8).
- verdict: verified to C#4; falsified above (no lever inside the handoff's bounds).
- why: the upper register needs the bore's inharmonicity (the provisional Heckel bore between Petersen's anchors), not the holes.
- retry only if: a measured bore (or Petersen's upper-register impedances) is in hand.
- invalidated later?: no
- links: [tuning/README.md](../../../reports/woodwind/bassoon/tuning/README.md) T2-T3

### B-165 The embouchure's trim, and the deep reed's stuck notes freed by the lips' force (tuning T4-T5)
- date: 2026-12-09   instrument: bassoon
- hypothesis: per note, the player trims the pitch with the lips' press and the breath; notes the tube can't move (D#3, F3, A2, A3) are freed by the lips' force (Grothe's paired ff / mf).
- family: tuning; the embouchure
- depth: shell reed (ff, chimneys on)
- method: `bassoon_tuning.py trim` (a secant on both lips' press -400..+500 um, then breath x0.85-1.15, rescues), a second pass on the other lips' force and WFG's alternates; `check`: the best play per note replayed at x0.95 / x1.05 breath, mf, and on the replica tube; `config`.
- result (`t4_*.json`, `t5_bar.txt`):
  - **The lips' force is the stuck notes' lever**: D#3 -121 -> -38 c on the mf lips (then passing on ff at +500 um), F3 +86 -> +33 c, A2 -36 -> -17, A3 -38 -> -19. A built-in lip force and a press don't trade one for one.
  - **The bar: 30 pass, 2 close (C3 +27, F4 -33 alt), 6 off (D4 -45, E4 -54, F#4 -77, A#4 -80, B4 -127, C5 +42), 3 no note (G4, A4, D5) of 41.** B♭1-C#4: 27 / 28 pass, C3 close. rms over the 38 whole notes 32.0 c (the bar's 12 c fails, from the top); over the 30 passing 7.9 c. Robust 23 / 41 (D2, A2, A#2, F3, G#3, A3-C#4 move past 10 c at ±5 % breath).
  - The same embouchure on the replica tube passes 9.
  - Written as `config/woodwind/bassoon_tuned.json` (`design: optimized`), `main_bassoon(tuned=True)`, off by default.
- verdict: verified B♭1-C#4 (27 / 28 pass); the top open (B-164).
- why: n/a.
- retry only if: n/a.
- invalidated later?: no
- links: [tuning/README.md](../../../reports/woodwind/bassoon/tuning/README.md) T4-T5

### B-166 The moving chimneys: fingerings that change while the note sounds (tuning T6)
- date: 2026-12-09   instrument: bassoon
- hypothesis: a closed hole's chimney can be a T-network (inner mass, the side tube's compliance, outer mass) ended by the orifice under the cover, blended into the open hole once uncovered, so the fingers move while the reed plays.
- family: tuning; the passive path (the chimneys)
- depth: shell reed and `bassoon_reed.simulate(chimneys=True)`
- method: `bassoon_reed.py` (`MOVING_OPEN_SHARE` 0.25); `bassoon_perform.py` (air.py's finger kinetics, Almeida et al. 2009, the soft landing, the half holes roll, the reed built for the phrase's firmest lips, each note's press calibrated by playing); `tests/woodwind/test_bassoon_moving.py`.
- result: the shut limit against Petersen's measured chimney resonances (544 / 552 / 1426 Hz); the open limit's inertance; moved shut / open equal to the fixed fingering by impulse; fixed fingerings take today's paths bit for bit; a held note's areas equal the static fingering's on all 41 notes. Building the phrase's reed for its first note pressed E3 to +591 um and killed it: the phrase's reed is built for its firmest lips.
- verdict: verified (tests; the slurs B-167).
- why: n/a.
- retry only if: n/a.
- invalidated later?: no
- links: [tuning/README.md](../../../reports/woodwind/bassoon/tuning/README.md) T6

### B-167 Slurs on the tuned tube against Philharmonia's legato (tuning T7)
- date: 2026-12-09   instrument: bassoon
- hypothesis: with moving chimneys the tuned instrument slurs like a player: whole notes, glides near Philharmonia's, no worse clicks.
- family: tuning; the passive path (the chimneys); measure
- depth: shell reed (ff), chimneys on / off
- method: `bassoon_slurs.py run` (six invented phrases, 15 transitions each way); `bassoon_legato_ref.py` (141 legato transitions in Philharmonia's bassoon phrases, the same blind glide and click).
- result (`slurs/t7_slurs.json`): **30 / 30 transitions whole**, within 20 c but D3 -> D2 (+29) and C#2 -> D2 (-20); **glide median 50 ms both ways** (Philharmonia 55, p10-p90 30-95), the outlier F3 -> G3 (215 / 180 ms, a 0.3 s warble); **clicks median +16.2 dB with chimneys, +14.9 without** (Philharmonia +6.6, p90 +17). The chimneys don't change the glides and add ~1 dB of click (C2 -> C#2 +31 against +20).
- verdict: verified (the slurs work); the click ~9 dB over the players is open (ours dry and brighter above 1.4 kHz).
- why: n/a.
- retry only if: n/a.
- invalidated later?: no
- links: [tuning/README.md](../../../reports/woodwind/bassoon/tuning/README.md) T7

### B-168 The fizz as crackle: irregular from cycle to cycle, made at the reed
- date: 2026-12-09 (late)   instrument: bassoon
- hypothesis: the user, on the tuned instrument's files: the fizz is "almost like pop rocks crackling in someone's mouth ... it isn't a constant white noise ... it's very irregular". If so, it is energy that doesn't repeat from one cycle to the next, which no band-level measure (B-132 to B-161) separates from a bright steady tone.
- family: measure; the reed (source); the passive path
- depth: shell reed (ff, chimneys on: B-155's held runs and T7's slur takes)
- method: `scripts/woodwind/bassoon_crackle.py measure | mouth | listen`: each held note folded into its cycles (marked by the low band's minimum per period), the 1.4 kHz+ band's local mean of 11 cycles = the repeating part, the rest = the crackle; its level re the repeating part, its kurtosis, its busiest quarter of the cycle. Ours against TinySOL's ff; the mouthpiece pressure against the radiated (both 1.4-5.5 kHz).
- result (`reports/woodwind/bassoon/tuning/crackle.json`):
  - **17 notes, medians: the crackle -8.1 dB re the repeating part (TinySOL -21.1), kurtosis 14.4 (TinySOL 6.1)**; the whole 1.4 kHz+ band only +3.3 dB over TinySOL's (re each note's rms). Spikiest on the low notes (C2 182, E2 112, D2 75, A#1 46; TinySOL 7-26). Its place in the cycle as the players' (busiest quarter 0.58 / 0.56).
  - **It is already in the mouthpiece:** the slurs' held notes (12 takes) -4..-18 dB re the repeating part in the mouthpiece, kurtosis 15-64, as much as radiated (kurtosis 5-45). The chimneys change it little.
  - As heard (`tuning/listen/crackle/`: as played | the repeating part only | the crackle alone at its real level): the crackle re the whole note -14 / -23 / -32 / -20 dB on C2 / E2 / B2 / G3, TinySOL's -30 / -41 / -39 / -41.
  - TinySOL is in a room, which makes a sound less repeating, not more: the gap would only grow dry.
  - **The user's ear on the split (2026-12-09):** "the middle version gets rid of it completely so we're isolating it correctly"; "like a geiger counter with maybe 10 random clicks per second, definitely not a dense fizz"; "pretty consistent throughout the note, but random"; G3 "about as bad as B2"; "a slight pitch quality ... hard to tell".
  - **As events** (`clicks`: the crackle below 8 kHz, its 1 ms envelope over 4 x its median): B♭1-E2 click once a cycle in ours and in TinySOL alike (rate = f0, evenly spaced: a low reed's ordinary cycle-to-cycle variation). **From F2 up TinySOL has ~0 a second and ours 5-18** (B2 9.5, C3 17.9, D3 7.4, F3 9.5, G3 12.6): **random in time** (the intervals' CV 0.6-1.2; Poisson 1) **but at one moment of the cycle** (phase locking 0.9-1.0 on most notes), **broadband** (+10 dB over the rest of the crackle at 1.7-12 kHz, a little more at 1.7-2.3 kHz). So: on about one cycle in 10-20, at the same point of the vibration, a sudden event. A discrete event in the reed (a contact catching or letting go), not a resonance and not a noise.
  - Side finding: on C2-E2 ours carries a 15-17 kHz hash (the crackle's energy above 12 kHz -1..-2 dB re all of it, TinySOL -18..-21).
- verdict: verified (a measure, and the ear agrees that it isolates what it hears). ~~Most of the fizz's excess above 1.4 kHz may be crackle~~: **corrected by B-169**: removing the crackle lowers the 1.4-8 kHz bands only 1-3 dB, so the crackle the ear hears and the band excess the record calls the fizz (B-132 to B-161) are two faults; the crackle is loud to the ear for its little energy because it is impulsive.
- why: B-169: the contact's numerics.
- retry only if: n/a.
- invalidated later?: partly (B-169): the band-excess reading.
- links: [OPEN.md](OPEN.md) A1; [tuning/README.md](../../../reports/woodwind/bassoon/tuning/README.md)

### B-169 The crackle is the contact unresolved at the tube's step (the deep reed's numerics)
- date: 2026-12-09 (late)   instrument: bassoon
- hypothesis: B-168's clicks are the blades' contact: numerical (B-068 left churn after `quasi_static_hz`) or physical (bouncing). A converged method gives the same sound at a finer step; a numerical artefact moves with the step and the penalty.
- family: measure/tool (numerics); the reed (contact)
- depth: shell reed (ff, chimneys on, the Petersen tube, B-155's runs: B2, D3, G3)
- method: `scripts/woodwind/bassoon_contact_log.py`: the reed wrapped (the engine untouched) to log each step's contact set, area and pumped flow (`run`); the crackle and the churn per cycle (`judge`); the penalty `k_contact` 1e5 / 1e6 (the instrument's) / 1e7 (`run --k`); the reed alone at dt / 2 and dt / 4 (built at 2-4 x FS_SIM, stepped 2-4 times per tube step with the pressure held, `run --sub`); `penalty` the table; `listen` the A / B.
- result (`tuning/crackle/contact.json`):
  - **The contact set changes 130-240 times a cycle** (B2's cycle is ~780 steps), 80-125 distinct sets a cycle. Cycle by cycle the radiated crackle follows the mouthpiece's (Spearman 0.57 / 0.72 / 0.49, 1-3 cycles later), the mouthpiece's the area's (0.60 / 0.76 / 0.48) and, on B2 / D3, the churn (0.65 / 0.67; G3 0.19).
  - **The crackle (the 1.4 kHz+ band's non-repeating part re the repeating, B2 / D3 / G3): dt -11 / -8 / -2 dB; dt / 2 -25 / -22 / -19; dt / 4 -26 / -29 / -22; k 1e5 -26 / -27 / -23; k 1e7 -1 / -2 / +3. TinySOL ff -22 (B2), -22 (G3).** Clicks a second 9 / 7 / 13 at dt, 0-4 at dt / 4.
  - Pitch and level hold: D3, G3 identical at every step, B2 +17 -> +26 -> +30 c (dt, dt / 2, dt / 4); levels within 0.2 dB.
  - The bands re < 500 Hz: dt / 2 and dt / 4 within ~0.5 dB of each other; against dt -1..-3 dB above 4 kHz, B2 +6 dB at 2-4 kHz. The band excess (B-132 to B-161) is not the crackle.
  - Cost: dt / 2 ~220 s, dt / 4 ~310 s a 1.5 s note (dt 110-125 s).
- verdict: verified (three notes): **the crackle is numerical: the deep reed's contact unresolved at the tube's 96 kHz step.** It converges away by dt / 2 to about TinySOL's level, and a stiffer penalty makes it worse (the method diverges toward rigid contact). Every shell-reed run so far carries it.
- why: the contact is a penalty solved within Newmark's step; at the tube's step the active set flips on ~1 step in 5, and each flip moves the blades within one step (the area and the pumped flow jump).
- retry only if: n/a. **The fix, the user's call the same night ("we can step the reed twice per tube step"):** `ShellReed.substeps`, 2 by default in `bassoon_shell_play.build` (`DT_SUB`); 2-2.5 x the cost. It changes every deep-reed render from here on. Then re-check the tuning (B2 moved 13 c) and the pp. **Heard (2026-12-09, `scale_tuned_chunk1.wav` against the old reed's):** "much cleaner, that seemed to work".
- invalidated later?: no
- links: [tuning/README.md](../../../reports/woodwind/bassoon/tuning/README.md) "Aside"; `tuning/listen/crackle/ab/`; B-068

### B-170 The tuning on the substepped reed (the recheck and re-trim)
- date: 2026-12-09 (late)   instrument: bassoon
- hypothesis: the crackle's fix (B-169) changes the reed's numerics, not its physics, so the T5 tuning carries over; notes near an edge may move.
- family: measure/tool (tuning); the reed (contact numerics)
- depth: shell reed (ff, chimneys on, the tuned tube, `ShellReed.substeps` 2)
- method: `bassoon_tuning.py recheck` (T5's embouchures replayed: base, x0.95 / x1.05 breath, mf, replica) -> `t5_bar_sub2`; T4's trim on the losing and off notes (`t6_retrim`, `t6_retrim2a` the other lips, `t6_retrim2b` alternates); `merge` -> `t6_tuned.json`; `recheck` -> `t6_bar`; `config`; the listening files re-rendered (`bassoon_listen.py scale --chunk 1`, `arpeggio`, `bassoon_slurs.py run`).
- result:
  - **The recheck: 25 pass, 2 close, robust 21 (T5 30 / 2 / 23).** Notes that kept their state held within ~5 c (B2 +1 -> 0, D2 -4 -> -8); 8 lost the state whole (B♭1, A#2, C#4, D4, E4, F4, C5, C#5).
  - **After the re-trim: 28 pass, 3 close, 6 off, 4 no note, robust 22, rms 27.3 c over 37 whole notes (T5 32.0).** B♭1-C#4 26 / 28 pass, 2 close (C3 +21, A3 -20.2); C#4 back at -16 c only on the other lips (ff, +325 um, 6.6 kPa); C#5 (T5's alternate +12) has no note now, not re-trimmed. The replica tube with the same embouchure passes 10.
  - **Slurs (15 transitions each): glide median 47 ms (Philharmonia 55), the click median +10.4 dB chimneys on / +11.6 off (T7 +16.2 / +14.9; Philharmonia +6.6)**; 15 / 15 whole; E3 -> D3 lands -45 c (T7 +15).
  - The arpeggio's middle (C3-C4-C3) whole and clean (T7's warble on G3 gone); C2 / G2 squeak: on E3's phrase reed C2 has no whole press, G2 -86 c.
- verdict: verified (the bar replayed on all 41 notes): **the tuning survives the fix but for whole-state flips on notes near an edge**; a third of T7's excess click over Philharmonia was the crackle.
- why: the substeps change the reed's motion near the contact, so notes whose state sat near an edge in T4 (non-robust, or upper notes on the provisional bore) flip; held states move a few cents.
- retry only if: n/a (the switch stays off until the user's ear).
- invalidated later?: no
- links: [tuning/README.md](../../../reports/woodwind/bassoon/tuning/README.md) "T9"; B-163 to B-169

### B-171 The pp re-checked on the substepped reed: the range and the onset unchanged
- date: 2026-12-09 (late)   instrument: bassoon
- hypothesis: every deep-reed pp result before B-169 carried the crackle; if the unresolved contact shaped the pp (its level, its brightness, the inverse onset), the converged reed plays a different pp.
- family: the reed (contact numerics); pp / dynamic range; onset
- depth: shell reed (the seam, the Petersen tube, `ShellReed.substeps` 2)
- method: B-070's commands with new tags: `bassoon_shell_play.py run --dyns pp mf ff gsoft gloud --tag rig_qs_sub2 --k-lip 1e9 --seam 0.45 0.09 1 --refit 1.671 1.1392 --k-contact 1e6 --qs-hz 2e4`, the same with `--two-lips --body "human auto" --seal --dyns pp mf ff --tag player_qs_sub2` (20 notes B♭1-F3); B-072's sweep `bassoon_shell_onset.py --tag rig_sub2` (A#1, E2, G2, C3, 0.8-3.0 kPa); H0's comparison `bassoon_human.py target --seam rig_qs rig_qs_sub2 player_qs_sub2 --name pp_recheck_sub2` (new `--name`, several `--seam`). ~55 min at 15 jobs.
- result (`human/pp_recheck_sub2.txt`, `.json`; `deep_reed/play.json`, `onset.json`):
  - **pp re ff: rig -7.2 -> -6.5 dB (n 6 -> 10), player -6.8 -> -6.9** (B-070's rows); humans -12.0 (-6.5..-17.3), TinySOL -17.3. The reed pressure's own pp re ff -4.7 / -5.6 (was -5.7).
  - **The 1-1.4 kHz growth pp -> ff +4.0 / +3.6 dB (was +0.7); 2-4 kHz +3.9 / +2.8 (was -1.1)**; humans +13.1 / +16.3.
  - **pp > 1 kHz re TinySOL's pp +9.7 / +10.2 dB (was +9.3), > 2 kHz +17.9 / +17.0 (was +19.5)**; ff > 1 kHz +2.6 / +1.0 (was +2.4).
  - Whole notes: rig pp 9 -> 15, mf 14 -> 13, ff 11 -> 13, gsoft 16 -> 14, gloud 8 -> 10; player pp 10 -> 12, mf 12, ff 14. Where a note kept its state the level held within ~0.5 dB and the pitch within a few cents; the changes are state flips. The pp still never shuts (shut share 0.00); the ff shuts more (0.03-0.08 -> 0.07-0.17).
  - **The onset is still inverse**: at A#1 / E2 / G2 / C3 every note jumps from silence to pr_rms / pm 1.0-1.7 within one 0.2 kPa step (A#1's threshold 1.4 -> 1.2 kPa); every other step within ~0.5 dB of B-072.
- verdict: verified (the same commands, the converged reed): **the crackle was not the pp's problem.** The range, the pp's brightness and the inverse onset are the reed's physics as modelled, not its numerics; H1-H4's negatives (B-101 to B-116) stand.
- why: the crackle lives at the contact, and the pp never shuts.
- retry only if: n/a.
- invalidated later?: no
- links: [human/README.md](../../../reports/woodwind/bassoon/human/README.md) "After the crackle's fix"; B-070, B-072, B-101, B-169

### B-172 The squeeze film's lag (the film at exaggerated viscosity, read without playing)
- date: 2026-12-09 (late)   instrument: bassoon
- hypothesis: B-113's x10-1000 films were never a valid test (NaN). The user chose to fix the solver and run a "wet reed" film (2026-12-09; the option was offered after I had wrongly called the film untried, OPEN C4). The film's squeeze is a damper between the blades; if it lags the reed's response at 2 f1 by the onset's 24-27 deg (B-126) at a physical viscosity, the onset may turn direct.
- family: the flow law, film, leak, Bernoulli; lag, two-rate
- depth: shell reed (`film_rows` 4, the pp lip, substeps 2)
- method: first the play: a per-step trace of `film_flow` (A#1 1.4 kPa x10, E2 1.2 kPa x100). Then, before building a solver, the cheap check: `scripts/woodwind/bassoon_film_response.py` (new): the slit's small-signal area response D(f) with the squeeze's damping matrix (`_film_B`) at rest and at the static shape under 1.2 kPa (contacts free, an upper bound), at f1 / 2 f1 / 3 f1, film x1 / 10 / 100 / 1000; references the bare reed and H4's loss x 4 on the same reed (E2, G2, C3, D3; ~2 min).
- result (`film/film_response.json`, overbite/README.md "The gap's viscous film"):
  - **Lag at 2 f1 (E2 / G2 / C3 / D3), deg: bare 1.2 / 1.3 / 1.6 / 1.9; loss x 4 4.7 / 5.0 / 6.4 / 7.6; film x1 under the breath 1.2 / 1.3 / 2.0 / 2.1; x100 2.4 / 3.7 / 7.3 / 6.3; x1000 at rest 5.7 / 9.0 / 19.4 / 15.0, under the breath 12.6 / 22.7 / 41.1 / 35.1** (the gain at 2 f1 there 0.98 / 0.91 / 0.72 / 0.80).
  - Why the plays fail: the film routes squeezed air through shut segments as 1 um channels (x100: 1.5e10 Pa at the first step, the rails' strips touching at rest), and the reed's pressure from 40 unchecked Newton steps diverges (A#1 x10: 24 kPa inside a 1.4 kPa breath by step 14 000, NaN at 16 934).
- verdict: falsified at physical viscosity (as a lag): air and a saliva-filled gap (x50-170, provisional: model knowledge) lag no more than H4's loss x 4, which didn't turn the onset (B-108). Only x1000 (~18 mPa s) near closure reaches the onset's lag: a magic value.
- why: the squeeze's damping goes as mu / h^3; at the rest gap (0.14-0.28 mm at the tip) it is a few % of the blade's own loss until mu is ~1000 x air's.
- retry only if: a physical cause for a damping ~x1000 air's film near closure is found (then a solver that seals shut segments and checks its Newton); or as a magic lag-by-damping probe (the user's call; B-127's magic delay blew up the 2 kHz resonance, a damper wouldn't).
- invalidated later?: partly answered by B-173 (the magic probe played).
- links: [scripts/woodwind/bassoon_film_response.py](../../../scripts/woodwind/bassoon_film_response.py); [reports/woodwind/bassoon/film/film_response.json](../../../reports/woodwind/bassoon/film/film_response.json); B-108, B-113, B-126, B-127

### B-173 The magic squeeze played: lag by damping on the tube
- date: 2026-12-09 (late)   instrument: bassoon
- hypothesis: B-172's x1000 squeeze (magic, ~18 mPa s) gives the onset's lag at 2 f1. Played on the tube, it may turn the onset direct: a quiet non-beating state that grows with the breath (the user: "let's just try the experiment for completeness").
- family: the flow law, film, leak, Bernoulli; lag, two-rate
- depth: shell reed (`film_rows` 4, the pp lip, substeps 2), the onset rig of B-072 / B-171
- method: `scripts/woodwind/bassoon_squeeze_probe.py` (new): a pure squeeze film (Reynolds' per-strip Laplacian over the gap's interior rows, zero pressure at the tip and the reed's side, strips with any shut node left out, so no 1 um channels and no flow Newton), its damping matrix built each step into `_film_B` (the solver's implicit path). Check first: the lag at 2 f1 under the breath, C3 / D3 24.8 / 32.2 deg at x1000 (gain 0.89 / 0.84), x100 <= 5.7. Then the onset: A#1 / E2 / G2 / C3 / D3 at 0.8-3.0 kPa, x100 and x1000; x1 on C3 as the control; a 0.05 kPa step at x1000 across each threshold (1.05-1.35 kPa). 15 jobs, ~63 + 19 min.
- result (`film/squeeze_probe.json`, keys sweep / x1_c3 / fine; logs in film/logs/):
  - **x1 reproduces B-171 exactly** (C3 1.0 kPa note pr/pm 1.05, -23.5 dB; 1.2 none 0.84).
  - **The onset is still inverse.** x1000 raises the thresholds 0.1-0.35 kPa (A#1 1.2 -> 1.4, E2 1.0 -> 1.3, G2 1.0 -> 1.15, C3 0.8 -> 1.1, D3 1.0 (x100) -> 1.25 kPa) and at 0.05 kPa steps every note jumps from silence to pr/pm 0.61-1.34. The smallest state is C3 at 1.1 kPa: 0.61, -33.6 dB, the reed never shutting (open_min 0.24); it grows only to 0.83 by 1.4 kPa. x100 is B-171's reed.
  - **The range is not wider:** threshold to 3 kPa at x1000, A#1 6.4 / E2 6.2 / G2 1.5 / C3 7.6 / D3 0.8 dB (TinySOL 17.3); x1000's notes are 1-3 dB quieter than x1's at the same breath. Whole notes at the pp lip lost above 1.6-1.8 kPa on E2 / G2 (octaves), as at x1.
  - **The source is darker:** energy above 1 kHz / 2 kHz re the note's total, x1000 vs x1 near threshold, A#1 -18.5 / -34.0 vs -12.4 / -21.4 dB, E2 -21.0 / -35.2 vs -11.8 / -21.9, G2 -24.7 / -39.9 vs -15.8 / -26.8: 5-9 dB darker above 1 kHz, 10-13 dB above 2 kHz (the rig's measure, not radiated). Growth with breath above 1 kHz +4 (A#1) to +8 dB (D3), short of H0's +13. The reed shuts less (open_min 0.04-0.17 vs 0.01-0.05 at x100).
- verdict: falsified as the onset's lever: a damper giving the lumped theory's lag (B-126) does not turn the deep reed's onset direct. A side result: heavy damping near closure darkens the source by about what B-155-B-161 said the players need above 1.4 kHz (8-11 dB). Magic (x1000 air's viscosity, no physical cause).
- why: the lag alone does not make the onset supercritical on the deep reed; the jump survives at 0.05 kPa steps. The darkening is the damper rounding the shutting and reopening corners (where the brightness is made: corners/README.md), so it acts on the tone, not on the onset.
- retry only if: a physical damping of this size near closure is found (then for the tone, not the onset); the user's call whether a magic damper as a tone lever is worth hearing.
- invalidated later?: no
- links: [scripts/woodwind/bassoon_squeeze_probe.py](../../../scripts/woodwind/bassoon_squeeze_probe.py); [reports/woodwind/bassoon/film/squeeze_probe.json](../../../reports/woodwind/bassoon/film/squeeze_probe.json); B-072, B-126, B-155-B-161, B-171, B-172

### B-174 The threshold-order atlas, A1: the whole tract space, and a tract tuned to f or 2 f
- date: 2026-12-09 (late)   instrument: bassoon
- hypothesis: (the user: "can we be confident that ruling out things one by one means that they couldn't work in some combination?") A quiet note at its threshold needs the note's resonance to go unstable first (hb section 2). That is linear, so a whole space of a human's settings can be searched at once: if no point puts the note first, no combination of it gives the pp. A1: the player's airway in series with the bore, over all of Story's tract shapes, not H3's one cylinder. A1b (the user's brainstorm in another session): an idealized mouth resonance tuned to f or 2 f, its strength the knob.
- family: breath, vocal tract, player loops
- depth: harmonic balance (linear: each resonance's own threshold)
- method: `scripts/woodwind/bassoon_atlas.py` (new). Z = Z_bore + Z_tract (Benade; Fritz & Wolfe 2005), `bassoon_hb.mode_thresholds` on 1 / Z, main's pp reed's law, each note's pp lip; the reed quasi-static (`qs`) and with the shell's tabulated response (`hb/shellD_rig.npz`). The note's margin: the lowest other resonance's threshold minus the note's (kPa; > 0 the note first). A1 (`tract`): Story et al. 2018's adult male tract (`tutti.woodwind.tract`, Fritz & Wolfe's glottis model) over [q1, q2] 11 x 9 spanning Table II's vowels, glottis 5 / 15 / 50 mm^2 (297 tracts), the 20 first-register notes (446 s). A1b (`ideal`): one passive parallel resonance at f1 or 2 f1, Q 5 / 10, peak 1 / 3 / 10 / 20 / 50 MPa s m^-3 (a human's 2-6, Chen 2011; the bore's peaks 100-250), A#1 / E2 / G2 / D3 / F3 (8 s).
- result (`atlas/atlas.json`, logs in atlas/logs/):
  - **A1: no tract puts the note first on any note where the bare tube doesn't** (0 / 297 on A#1-D3 with either response; D#3-F3 already first with `qs`, never with the shell's). The best tract moves the margin by <= 0.02 kPa (A#1 -0.422 -> -0.399, C3 -0.042 -> -0.041). Story's tract is 1-2 MPa s m^-3 against the bore's 100-250: ~1 % of the load.
  - **A1b: at 2 f the resonance makes it worse or nothing** (it adds to the octave's peak: D3 -0.011 -> -0.030 at 50, G2 -0.114 -> -0.140). **At f it helps, but in the human range (1-3) by 0.003-0.03 kPa**; at 50 it closes A#1 / E2 / G2 by a third to a half (A#1 -0.42 -> -0.15, E2 -0.17 -> -0.07) and puts the note first only on D3 (qs, from 20). Q doesn't matter (the peak's height does).
- verdict: falsified for a human: no airway, realistic or idealized at a human's strength, reorders the thresholds. The shape the pp needs is a taller peak at f relative to 2 f (not anything at 2 f), at a bore's strength: the bore, the bocal or the reed, not the player's airway (B-175's test tubes vary exactly that).
- why: the airway is a series load ~1 % of the bore's; only a peak comparable to the bore's at f reorders.
- retry only if: a measured bassoonist's tract far above Chen's magnitudes (none known).
- invalidated later?: no
- links: [scripts/woodwind/bassoon_atlas.py](../../../scripts/woodwind/bassoon_atlas.py); [reports/woodwind/bassoon/atlas/atlas.json](../../../reports/woodwind/bassoon/atlas/atlas.json); B-107 (H3), B-115, B-126

### B-175 Test tubes: the deep reed on tubes that put the note first, a ladder to the bassoon
- date: 2026-12-09 (late)   instrument: bassoon
- hypothesis: (the user: "a tailor made tube at the end of the reed that is engineered to be easy to make the pp sound ... if we get a few different tubes working, we can try the actual bassoon shape") On a tube whose first resonance is its tallest, the cause hb section 2 names (the octave first) is gone. If the deep reed then gives a quiet, graded note, the reed and its flow law can make a pp and the ladder measures what the bassoon lacks; if it still jumps, the reed's own onset (condition 3) is at fault too.
- family: the passive path (bore impedance peaks); the onset
- depth: shell reed on the tube (the onset rig of B-171: `so.SEAM`, the pp lip, substeps 2, the breath held), with harmonic balance per tube
- method: `scripts/woodwind/bassoon_test_tubes.py` (new). Each tube starts as the bassoon does (Grothe's reed channel, the bocal's 1.91 mm input), has no holes, and is cut so its first resonance is the note's (the same reed, lip and lump throughout): `t0` a cylinder; `t25`..`t100` straight cones at that % of main's mean taper (6.2 mm/m, a line fitted from the input); `bn` main's own profile cut to length. Per tube the first peaks, each one's quasi-static threshold (qs and the shell's response), the lumped branch's kind; then the deep reed at 0.8-3.0 kPa (9 breaths), C3 and E2 (108 runs, 29 min on 14 cores). A smoke run's file write was lost to a concurrent write (no result lost).
- result (`test_tubes/test_tubes.json`, logs in test_tubes/logs/):
  - **The ladder (C3 / E2), the 2nd peak re the 1st, dB:** t0 -10.3 / -8.3, t25 -7.3 / -3.6, t50 -4.0 / +0.5, t75 -1.0 / +3.1, t100 +1.3 / +4.7, bn +2.2 / +4.8 (Benade's Strasser 4-5). Linear: the note first on C3 t0-t50 (t75 with qs only), E2 t0-t25; the lumped quasi-static branch direct on nearly all.
  - **The deep reed still jumps, but less as the note's peak leads.** C3's first swing at threshold (pr / pm): bn 1.22 (below 0.8 kPa), t100 1.22, t75 0.93, t50 0.91 (1.0 kPa), t25 **0.64** (1.2 kPa), t0 **0.56** (1.2 kPa); at t25 / t0 the reed **never shuts at threshold** (open_min 0.19 / 0.18, against 0.07-0.08). E2: bn / t100 1.70, t75 1.49, t50 1.31, t25 1.10 (1.8 kPa, slamming); the E2 cylinder plays off pitch (-500..-690 c) from 2.5 kPa.
  - **C3 t25's note grows with the breath and brightens as a human's:** pr / pm 0.64 -> 0.81 over 1.2-2.1 kPa, the radiated energy above 1 kHz re the total -22.6 -> -7.7 dB (+15; H0's pp -> ff +10..+17), above 2 kHz -31.6 -> -17.6. (Levels across tubes aren't comparable: a 3 mm open end barely radiates.)
- verdict: partly: the note's peak leading is necessary but not sufficient. It takes the slam out of the threshold and gives a human's tone growth on C3, but the deep reed's onset is still a jump to >= 0.56 pm with the note first (condition 3 is the reed's own). At 0.2 kPa steps; a finer step at t0 / t25's threshold not yet run.
- why: the quasi-static lumped reed's branch is direct on these tubes; the deep reed's isn't, so its own nonlinearity (contacts, seam band, the slit's shape) makes the onset subcritical.
- retry only if: n/a; next the governor on these tubes (B-176), a finer breath step at threshold.
- invalidated later?: no
- links: [scripts/woodwind/bassoon_test_tubes.py](../../../scripts/woodwind/bassoon_test_tubes.py); [reports/woodwind/bassoon/test_tubes/test_tubes.json](../../../reports/woodwind/bassoon/test_tubes/test_tubes.json); B-115, B-126, B-171, B-174

### B-176 The governor: a loss that grows with the swing at the openings (OPEN A9's onset)
- date: 2026-12-09/10 (night)   instrument: bassoon
- hypothesis: (the user: "Loss that grows with amplitude ... seems almost like a steam governor") Szwarcberg et al. 2024's vortex loss at the openings (p = rho C_nl v|v|) lowers the amplitude's slope at the threshold: the onset's condition 3. B-159 tested the holes' existing jet loss at ff only. The user's design: make it deliberately strong until the pp holds, then see what breath the ff needs ("It might be easier to just blow harder to reach a loud note than try to balance on a knife edge").
- family: the passive path (holes, nonlinear); the onset
- depth: shell reed on the tube (the onset rig of B-171)
- method: `scripts/woodwind/bassoon_governor.py` (new): a patched copy of the deep reed's simulate (the engine's file untouched) with the open holes' jet loss x `hole` (`air.HOLE_LOSS` 1.0 is C_nl 0.5) and a vortex loss at the bell, C_nl `bell`, in series with the radiation's mass branch (semi-implicit). Smoke: x1 / 0 reproduces B-171 (C3 1.2 kPa: none, 0.84, -26.2 dB). Main's fingered A#1 / E2 / G2 / C3 at hole x 10 / 30 / 100 with bell C_nl 7 / 21 / 70, breath 0.8-5.0 kPa (12; 44 min); the test tubes (B-175) t0 / t25 C3 and t50 E2 with bell C_nl 0.7 / 7 / 70 (the narrow open end: the bell's governor bites at the measured value).
- result (`governor/governor.json` keys smoke / strong / tubes; logs in governor/logs/):
  - **The bell at the measured C_nl 0.7 changes nothing on main's C3** (its air leaves by the holes).
  - **Strong on main: quieter, but the wrong register and no ff.** E2 x 100: a note at 0.67 pm, -31 dB (today ~-20) but still a jump (silent at 1.4, 0.67 at 1.6 kPa); C3 plays the twelfth or none at every strength, G2 the octave, E2 the twelfth from 2.1 kPa. From threshold to 5 kPa the level rises 3-8 dB only; C3 and G2 fall silent above 3 kPa. The holes end the note's standing wave, so their loss brakes the note's own resonance most.
  - **On the tubes (the note first): still a jump.** t0 C3: silent -> 0.52 / 0.55 / 0.44 pm at C_nl 0.7 / 7 / 70 (the threshold 1.2 -> 1.4 -> 1.8 kPa); t25 C3 0.63 / 0.58 / 0.47; t50 E2 1.29 / 1.35 / 0.96 (slamming). The first swing trimmed by up to a quarter, never small. (All silent from 3.0-3.6 kPa: the pp lip's reed blown shut.)
- verdict: falsified (as the pp's lever, at the openings, at any strength tried): on the bassoon it brakes the note most and caps the level; on note-first tubes it trims but doesn't grade the onset. The user's question answered: with a governor strong enough to quiet the note, more breath goes to other registers or silence, not to ff.
- why: the jump survives because it is the deep reed's own (B-175, OPEN A10); a loss at the openings acts on the tube's modes, not on the reed's fold.
- retry only if: OPEN A10 finds the deep reed's own jump and removes it (then a governor might shape a graded branch).
- invalidated later?: no
- links: [scripts/woodwind/bassoon_governor.py](../../../scripts/woodwind/bassoon_governor.py); [reports/woodwind/bassoon/governor/governor.json](../../../reports/woodwind/bassoon/governor/governor.json); B-149, B-159, B-175

### B-177 A frequency-dependent absorber at the reed: the note first by taking the upper peaks down
- date: 2026-12-10   instrument: bassoon
- hypothesis: (the user: "Are there any frequency dependent loss values we could implement ... It might be artificial but at least we could stop undesirable frequencies from dominating") a hand-of-God admittance across the tube's input that takes energy above the note (2-6 f1) lowers the octave / twelfth peaks below the note's (B-115, B-174) and so puts the note first: the onset's condition 1. If it held the pp, iteration 1 of a playable pp (the user: "It could even be iteration 1 while we look for a way to make this work using plausible real world physics").
- family: the passive path (a magic absorber); the onset's mode order
- depth: HB atlas (the linear thresholds), then shell reed on the tube
- method: `bassoon_atlas.py absorber` (key `absorber` in atlas.json): Y = 1 / Z_bore + Y_abs on the 20 first-register notes, qs and shell responses, G0 1e-10..1e-7 m^3 / (Pa s) (1 / the bore's peaks ~4-10e-9), shapes: a 4th-order zero-phase high-pass (`hp`, not causal), a 4th-order Butterworth (`bw`, causal), an R-C leak at 1.5 / 2.5 / 4 f1 (`rc`), a bank of series R-L-C branches at 2..6 f1 with Q 1 / 2 / 4 (`bank`), resonant absorbers at 2 f1 or 2 and 3 f1, Q 5 (`n2` / `n23`). Then played: `scripts/woodwind/bassoon_absorber.py` (new): the bank (Q 2) as five R-L-C branches integrated per sample (trapezoid in i, the reed's step patched like B-176's) at G0 1e-8 / 3e-8 and a bare control (G0 0, same rig), A#1 / E2 / G2 / C3 / D3 at the pp lip, breath 0.8-5.0 kPa (12): 180 runs, 40 + 15 min at 14 jobs. Tone vs TinySOL's per-note tilt (H0's `band_tilt`: harmonics per band re < 500 Hz, radiated).
- result (`atlas/atlas.json` key absorber; `absorber/absorber.json` keys play / bare; logs in absorber/logs/):
  - **The atlas: a passive bank reorders every note.** bank2 at G0 1e-8 puts the note first on all 20 notes A#1-F3, qs and shell (E2 / F2 from 3e-9), the note's own peak kept at 93-100 % (rc costs 20-50 % of it). The narrow absorbers (n2, n23) need 1e-7. **The Butterworth makes every note worse:** its admittance has Re < 0 near the corner (a source, not a loss); any absorber must be positive-real.
  - **Played, the note holds across the breath.** Whole notes on the pp lip: bare 26 / 60 (G2 3, C3 2: octaves and nones from 1.2-1.6 kPa), G0 1e-8 30 / 60 (G2 8, C3 7, E2 7, D3 8; A#1 0: a "none" from 2.1 kPa), 3e-8 12 / 60.
  - **A quieter start, still a jump.** At the first whole note, 1e-8 vs bare: E2 -4, G2 -7, D3 -5, C3 -13.5 dB (C3 1.0 kPa pr/pm 0.57, open_min 0.22, the reed never shutting); every note still jumps from silence within one 0.2 kPa step.
  - **The range is narrower.** Threshold to the loudest whole note at 1e-8: E2 +2.8, G2 +2.9, D3 +1.9, C3 +7.2 dB (bare E2 +9.1, A#1 +7.6; TinySOL pp -> ff 14-19). The top costs ~10 dB (E2 -20.7 vs bare -10.3).
  - **It strips the mids and leaves the top.** 0.5-1 kHz re < 500 Hz at the first whole note, 1e-8 / bare / TinySOL pp: C3 -16.3 / +4.8 / -9.7, D3 -15.9 / -1.5 / +1.6, G2 -11.1 / -12.8 / -3.7, E2 +0.8 / +2.3 / -4.5. 2-4 kHz: C3 -36.3, D3 -33.0, G2 -29.7, E2 -17.4 vs TinySOL pp -49..-55: still 15-30 dB too bright. The bank absorbs harmonics 2-6, which for E2-D3 *are* the 0.5-1 kHz formant band; the bright top is untouched.
  - **Flat.** 1e-8: -30 to -128 c at the first whole note (D3 -128, G2 -50); 3e-8: -70 to -145 c, C3 and D3 two to three semitones (the branches are compliant below their resonances: a volume at the input).
- verdict: falsified as iteration 1's pp: the first lever that keeps the note against the octave and quiets the start (and the only one found that reorders the thresholds at all), but the onset still jumps (A10), the range shrinks to 2-7 dB, the pitch falls, and it takes away the bassoon's nasal mids while leaving the top too bright. Not rendered (the rig keeps measures, not audio): the "does it sound natural" question answered on the spectra, not by ear.
- why: the same upper peaks make the octave go first and give the bassoon its mids (a steady note's harmonics sit on them). Weakening the peaks to fix the onset order weakens the formant by construction. The real bassoon keeps those peaks (Benade, Strasser: the octave peak 4-5 dB taller), so a human's pp is not won by the mode order: the lever is the reed's own onset (A10).
- retry only if: A10 finds the deep reed's own jump; then a weak bank (G0 <= 3e-9) as a register stabilizer, judged by ear against TinySOL's mids.
- invalidated later?: no
- links: [scripts/woodwind/bassoon_absorber.py](../../../scripts/woodwind/bassoon_absorber.py); [scripts/woodwind/bassoon_atlas.py](../../../scripts/woodwind/bassoon_atlas.py); [reports/woodwind/bassoon/absorber/absorber.json](../../../reports/woodwind/bassoon/absorber/absorber.json); B-115, B-174, B-175, B-176, H0

### B-178 The onset bisected: soft where the octave's peak sits >= 7 dB under the note's, a jump above
- date: 2026-12-10   instrument: bassoon
- hypothesis: (the user: "how finely have we been stepping the breath at the boundary of silence and full volume in all of our tests?" ... "I would even do binary partition. Find the boundary and keep splitting the difference until you get something soft. If you can do this on the easiest test tube, move to others, then to the actual instrument") Every onset verdict so far came from tongued starts on 0.2 kPa steps (B-072, B-171, B-175). A jump on that grid can hide a narrow direct branch; a tongue's kick can throw a bistable reed onto its loud branch.
- family: the onset (breath; the passive path's mode order)
- depth: shell reed on the tube (B-175's rig: `so.SEAM`, the pp lip, substeps 2), the breath held from a gentle 30 ms rise (no tongue), then mapping runs tongued and ramped down
- method: `scripts/woodwind/bassoon_onset_bisect.py` (new): k-section, 13 breaths a round across the bracket, 2 rounds, 4 s each; the envelope above f0 / 2 per 20 ms re the breath, its slope per 0.25 s (accelerating growth: a jump; a slope falling to 0 at a small swing: soft), `state` settled / grows / decays; ramps (2-2.4 kPa -> 0.5-0.8 over 6 s, tongued) for the fold; `bassoon_onset_bisect_chain.sh` queues them (14 jobs). Cases `tube:note` (B-175's tubes, `main`, `design-<name>`: B-179's bocal). ~25 min a case. Results `onset_bisect/bisect.json`, logs in `onset_bisect/logs/`.
- result (the octave's peak re the note's from B-175 / B-179; swing pr / pm):
  - **C3 t0 (-10.3 dB): soft.** Threshold ~1080 Pa; 0.11 (1083), 0.15, 0.18, 0.21, 0.23, 0.25, 0.26 (1100), 0.40 (1133), 0.46 (1167), 0.52 (1200 Pa); never shuts; above 1 kHz -120 -> -26 dB re the total (TinySOL C3 pp -24.6); pitch +64 c at threshold, falling with the breath.
  - **C3 t25 (-7.3 dB): soft.** ~1035 Pa; 0.12 (1038) -> 0.38 (1064), 0.50 (1100), 0.66 (1300); +54..+62 c on the soft branch; no octave.
  - **C3 t50 (-4.0 dB): jump.** Silent to 1007 Pa; at 1014 grows 1.5 s and lands at 0.90 (open_min 0.11, +130 c); ramped down it holds to ~880 Pa.
  - **C3 designed bocal (-3.0 dB, B-179): jump.** At 1007 Pa sigma ~ 0 (a swing of 0.002 held 4 s: the script's "SOFT" flag is a false positive at the critical point), at 1018 lands at 0.79 (open_min 0.13); non-note regimes -719 c (1.2-1.35 kPa) and +2063 c (1.5-1.95 kPa), the note again from 2.1 kPa (+33..+37 c); tongued fold ~920 Pa.
  - **C3 t75 (-1.0 dB): jump.** 992-1000 Pa -> 1.13 (open_min 0.08, +81 c); from 1.77 kPa another regime (0.79).
  - **C3 main (+2.2 dB): jump.** Gentle start silent to ~950 Pa, ~1000 -> 1.05; "none" 1.17-1.33 kPa, the octave from 1.5 kPa; tongued fold ~700 Pa.
  - **E2 t25 (-3.6 dB): jump.** 1854-1864 Pa -> 1.09 (open_min 0.024, +78 c). **E2 t50 (+0.5 dB)**: silent to ~1740, ~1745 -> 1.41, tongued fold ~1150. **E2 main (+4.8 dB)**: sigma = 0 at ~1617, 1625 -> 1.64, the twelfth from 2.1 kPa, tongued fold ~870.
  - Gentle starts on the jumping cases stay silent where tongued ones sound: hysteresis of 120-750 Pa between the fold and the threshold.
- verdict: verified (two notes, nine cases): **the deep reed's onset is direct (supercritical) when the octave's peak sits at least ~7 dB under the note's, and inverse from ~-4 dB up.** B-175's "the deep reed still jumps" on t0 / t25 was the 0.2 kPa grid and the tongue. Neither the bassoon (+2..+6 dB on the low notes) nor any bore we can design (B-179) is near -7 dB.
- why: the octave's branch: with its resonance near the note's, the note's branch is born attached to it (Dalmont et al. 2023, "the bichromator", Forum Acusticum: a two-mode cone whose octave peak is the taller makes the note appear abruptly; not yet read here, from ChatGPT's survey).
- retry only if: n/a. Implication: if a real pp beats (B-181's premise; Grothe 2014: "the reed closes once per period"; "tight embouchures, with small slit heights, are required to play softly"), the onset's kind is not the pp's lever.
- invalidated later?: no
- links: [scripts/woodwind/bassoon_onset_bisect.py](../../../scripts/woodwind/bassoon_onset_bisect.py); [reports/woodwind/bassoon/onset_bisect/bisect.json](../../../reports/woodwind/bassoon/onset_bisect/bisect.json); B-072, B-171, B-175, OPEN A10

### B-179 The bore's octave peak: holes, a measured bassoon, the sensitivity map, a designed bocal, the bend
- date: 2026-12-10   instrument: bassoon
- hypothesis: (the user: "Does the size of the hole change the balance between the notes resonance and the octaves?"; "Is there a way to engineer a shape that doesn't have such extreme octave resonances?"; "I think it's worth doing the sensitivity map to see if there's a geometry that puts the octave below the note, and if this allows us to reach a pp state for that note"; "is our bassoon a straight tube, or is it bend ... we could do it just for completeness and to rule it out") Some geometry, passive and physical, puts the note's peak first and so (B-178) the onset direct.
- family: the passive path (bore impedance peaks); tuning and design
- depth: linear impedance (`bore_impedance.input_impedance`, main's fingerings, the pp reed's volume), then the shell reed on the designed bore (B-178)
- method: scratch `hole_scale.py` (every hole's radius x 0.5-2); scratch `grothe_peaks.py` (Grothe 2014 Fig. 2.14's measured B-flat-1, all closed, against ours); `scripts/woodwind/bassoon_bore_sensitivity.py` (a +-10 % Gaussian radius bump, w 25 mm, at 41 places, A#1 C2 E2 G2 C3 D3; `bore_design/sensitivity.json`); `scripts/woodwind/bassoon_bore_design.py` (a PCHIP log-multiplier at 12 knots, x 0.5-2, Powell, the octave minimized with the harmonicity within 15 c of today's, the formant's peaks >= -1 dB, the tuning +-50 c; `design_C3.json`); `scripts/woodwind/bassoon_bend.py` (the boot's U-turn as a cavity 2-10 cm^3, a length change +-10-20 mm, a 10-20 % constriction, at 1.15 / 1.20 / 1.25 m, and the bocal's crook +-5-10 mm; `bend.json`).
- result:
  - **Holes:** x 0.5-2 moves the octave re the note <= +-0.5 dB on the low notes; it retunes.
  - **A measured bassoon is steeper than ours:** Grothe's B-flat-1 peaks 2-5 re the first +6.3 / +8.4 / +9.7 / +8.8 dB; ours +4.5 / +6.2 / +8.3 / +7.3. (B-175 / B-177's "Benade's Strasser 4-5 dB" is the oboe: the Strasser is an oboe. Corrected here.)
  - **The 1D model holds:** the first non-planar mode's cutoff ~5.8 kHz at the widest bore (17.3 mm).
  - **Sensitivity:** the base octave / twelfth / peaks 4-8 re the note: A#1 +6.0 / +9.3 / +7.7, C2 +5.4 / +8.7 / +3.8, E2 +5.0 / +6.5 / -1.5, G2 +4.8 / +4.0 / -3.8, C3 +2.0 / -7.4 / -7.5, D3 +0.6 / -7.9 / -8.3 dB. A local +-10 % bump anywhere moves the octave re the note <= 0.6 dB.
  - **The designed bocal (C3):** knots x 1.42 / 0.98 / 0.87 over the bocal, the rest x 1: the octave -3.0 dB re the note (today +2.0), |Z(2 f1)| -11.0 (-6.1), harmonicity -81 c (-92), formant +4.1 dB, f1 131.0 Hz (134.75). Played (B-178): still a jump, with non-note regimes.
  - **The bend:** over all 31 variants and 6 notes, the octave changes <= 0.43 dB, the twelfth <= 0.71, the harmonicity <= 19 c, the note <= 27 c (the length changes, which a maker's tuning absorbs). Ruled out.
- verdict: falsified as a pp lever: no physical geometry of ours gets near the -7 dB B-178 needs; the bocal alone reaches -3 dB and still jumps; the fold doesn't matter.
- why: the cone's truncation sets the upper peaks' heights (they grow with the bore's taper toward the bell); local changes and holes move tenths of a dB.
- retry only if: n/a
- invalidated later?: no
- links: [scripts/woodwind/bassoon_bore_sensitivity.py](../../../scripts/woodwind/bassoon_bore_sensitivity.py); [scripts/woodwind/bassoon_bore_design.py](../../../scripts/woodwind/bassoon_bore_design.py); [scripts/woodwind/bassoon_bend.py](../../../scripts/woodwind/bassoon_bend.py); [reports/woodwind/bassoon/bore_design/](../../../reports/woodwind/bassoon/bore_design/); B-175, B-177, B-178

### B-180 The players' pp pitch: no detour around the octave
- date: 2026-12-10   instrument: bassoon
- hypothesis: (the user: "what is the pitch of a real bassoon's pp notes at these problematic frequencies? Are they doing anything weird like playing slightly flat or slightly sharp to not trigger the octave or 12th resonance?")
- family: measure/tool (references); the onset
- depth: recordings
- method: scratch `pp_pitch.py` (bassoon_human's segmentation; an 8-harmonic comb +-150 c, parabolic peak): TinySOL, Iowa, RWC, Philharmonia, A#1-F3 pp / mf / ff -> `onset_bisect/players_pitch.json`.
- result: pp - ff, same player and note: TinySOL median -0.3 c (36 notes, -16..+14), RWC +0.6 (33, -9..+8), Philharmonia +0.1 (36, -14..+11), Iowa **+12** (31, -6..+36, sharp on nearly every note). C3: +2 / +1 / +11 / +13; E2: +2 / 0 / 0 / +12. Nothing singles out the notes whose octave peak is tallest. Ours at onset: +54..+64 c (t0 / t25 C3), +78..+130 c on the jumps.
- verdict: verified: the players play pp in tune (one 12 c sharp everywhere, consistent with a firmer, smaller slit); no pitch detour.
- why: n/a
- retry only if: n/a
- invalidated later?: no
- links: [reports/woodwind/bassoon/onset_bisect/players_pitch.json](../../../reports/woodwind/bassoon/onset_bisect/players_pitch.json); B-178

### B-181 The soft seal: a leak through an imperfect edge that the clamp irons out (OPEN A11)
- date: 2026-12-10   instrument: bassoon
- hypothesis: (the user: "a real reed is an imperfect edge and wouldn't stop air the moment it shuts. It can be porous, have some warp etc. The 'give' in the reed would allow the reed to leak air until there's enough pressure to iron out the warp ... Maybe this is our God force") a passage through +-d of imperfections that closes as the contact force reaches F_seal gives a quiet, dark pp and leaves ff alone.
- family: closing edge / soft closure (leak at contact); the pp's tone
- depth: magic (a wrapper on the shell (deep) reed; the engine untouched)
- method: `scripts/woodwind/bassoon_soft_seal.py run` (the onset rig's reed, so.SEAM; C2 E2 G2 C3 D3 at pp / ff; d 15 / 50 / 150 um x F_seal 0.03 / 0.3 N against bare) -> `reports/woodwind/bassoon/soft_seal/seal.json`; `listen` -> soft_seal/listen/ (E2, G2: bare, d50_f0.3, d150_f0.3 and TinySOL, -20 LUFS, screened by describe). Passage p(g) = g above d, (g + d)^2 / 4d within +-d, 0 below; touching, g = -d F / F_seal.
- result: d150_f0.3: pp whole notes 4 / 5 (bare 1 / 5: E2, G2, C3 flip to the octave or twelfth bare); pp re ff E2 -12.1 (TinySOL -14.2), G2 -19.0 (-16.6), C2 -13.9, C3 -36.6 (open_min 0.53: the leak alone plays it); ff within 0..-2.6 dB of bare but G2 ff flips to the octave. Tone: E2 pp tilt 0.5-1 / 1-1.4 / 1.4-2 / 2-4 kHz +1 / -18 / -20 / -24 (TinySOL -4 / -28 / -45 / -49); G2 pp -17 / -31 / -36 / -38 (-4 / -28 / -42 / -54); > 2 kHz re TinySOL +27..+29 dB at pp (bare E2 pp not a note). At pp the tip touches all cycle (touch share 1.00): the leak acts as a standing corner leak, not a timed one. d15 changes nothing (leak 0.002-0.006 S0).
- verdict: inconclusive (leaning negative for the tone): the leak holds the pp's note and level on 4 / 5 notes but leaves > 2 kHz 15-25 dB bright and strips G2's mids; renders await the ear.
- why: the brightness isn't made at the seal's instant (B-182: the flow's top comes from the jet's pulse and the pumped flow, not the last microns of the closing).
- retry only if: the ear likes the d150 renders' pp (then as a sourced leak: a measured reed's closed-slit flow).
- invalidated later?: no
- links: [reports/woodwind/bassoon/soft_seal/seal.json](../../../reports/woodwind/bassoon/soft_seal/seal.json); [scripts/woodwind/bassoon_soft_seal.py](../../../scripts/woodwind/bassoon_soft_seal.py); soft_seal/listen/README.txt; OPEN A11; B-140 (Grothe's leak)

### B-182 Where the flow's top comes from: the jet's pulse and the pumped flow; the tip closes all at once
- date: 2026-12-10   instrument: bassoon
- hypothesis: (the user: "Where could this high frequency information be coming from?"; "Is there anything funky happening at the corners ...?") the flow's > 1.4 kHz is made by one part of the reed's motion that can be named.
- family: measure/tool (the source's split); closing edge
- depth: shell (deep) reed, logged
- method: scratch `flow_split.py` / `flow_split2.py` on B-169's ff logs (jet = S sqrt(2 dp / rho), pumped = the blades' swept flow, harmonic bands re the total's < 500 Hz); scratch `tip_profile.py` (each tip vertex's gap and contact per step, E2 / C2 pp / ff) -> soft_seal/profile_*.npz (not committed); `bassoon_soft_seal.py` logs the flow bands per run.
- result: the jet adds ~10 dB above 500 Hz over the opening alone (dp never < 0 while open: no reverse flow; the opening and dp are anti-phased, so their product is a peaky pulse); the pumped flow equals or exceeds the jet above ~2.5-3 kHz (E2 ff pumped - jet: -5.2 / -6.5 / -0.9 / +3.2 / +1.2 / -1.5 dB at 0.5-1 / 1-1.4 / 1.4-2 / 2-3 / 3-4 / 4-6 kHz). The tip (15 vertices, 27 x 15 grid): the motion is self-similar to the rest lens, the middle closes within 0.07-0.12 ms; the corner zone is one 1.35 mm element; at pp the corners are shut all cycle, at ff they touch ~0.3 ms early and bounce. The closing edge still matches Ishibashi's (0.253 vs 0.252 ms, B-025).
- verdict: verified (within the model): two named sources, neither at the seal's instant.
- why: n/a
- retry only if: n/a
- invalidated later?: no
- links: B-169; B-181; [scripts/woodwind/bassoon_soft_seal.py](../../../scripts/woodwind/bassoon_soft_seal.py) flow_bands

### B-183 Attribution by hands of God: the jet's area edge makes the top; the pumped flow cancels part of it; no contact softness helps
- date: 2026-12-10   instrument: bassoon
- hypothesis: (the user: "Where could this high frequency information be coming from? ... what about its motion is causing the sharpness"; "A truly soft contact, with tens of um of give ... we should probably try this") one named part of the reed's output carries the > 1.4 kHz: the tip's impact, the sides' slap, the pumped flow or the jet's area.
- family: closing edge / soft closure; the flow law (attribution); magic forces
- depth: magic (wrappers on the shell (deep) reed, closed loop; the engine untouched)
- method: `scripts/woodwind/bassoon_soft_seal.py run --variants bare k1e4 kall1e4 nopump pumplp1500 arealp1500 arealp2000 arealp3000` (C2 E2 G2 C3 D3 at pp / ff, 80 runs, 1622 s) -> `reports/woodwind/bassoon/soft_seal/seal.json`; k3e4 / k3e3 / k1e3 (the tip only) in the E2 ff smoke. k: the tip row's penalty (critically damped) lowered; kall: every contact, the seam band's too; nopump: the blades' swept flow withheld from the tube; pumplp / arealp: two-pole low-passes of the swept flow / the slit's area handed to the tube. The flow's harmonic bands (jet = S sqrt(2 dp / rho), pumped, total; dB re the total's < 500 Hz) logged per run.
- result: the soft tip: penetration 23 -> 240-265 um (k1e4), 1012 um (k1e3, E2 ff), the flow's bands within 0.5 dB on all ten runs, the radiated E2 ff > 2 kHz re TinySOL +12.4 -> +11.2 (k1e3). kall1e4 (penetration 270-340 um): 1-2 kHz 2-8 dB darker at pp (C2 pp -16.3 / -18.9 -> -23.4 / -26.4), +-1-3 dB at ff; G2 ff and D3 pp become whole notes; E2 ff > 2 kHz +12.4 -> +10.6, G2 ff +5.9. nopump: the flow 5-10 dB brighter on every note (E2 ff 0.5-1 / 1-1.4 / 1.4-2 / 2-3 kHz -9.9 / -16.2 / -20.1 / -26.6 -> -0.6 / -8.4 / -14.8 / -14.0), +23..+97 c sharp; E2 ff radiated > 2 kHz +18.9. pumplp1500: 3-4 kHz +12..+16 dB (the cancellation broken). arealp1500: the flow 1-3 kHz 8-16 dB darker (C2 ff -19.9 / -23.9 / -24.6 -> -34.1 / -31.5 / -40.9); radiated E2 ff > 1 / > 2 kHz re TinySOL +7.8 / +12.4 -> +1.4 / +3.6, C2 ff +3.1 / +3.3 -> -5.2 / -7.0; but ff -106 / -121 c (C2 / E2), C3 ff, D3 ff and D3 pp lose the note. arealp3000: ~3-5 dB darker, -43..-92 c, D3 ff lost.
- verdict: verified (as attribution, within the model): the top is made by the jet's area waveform (its fast edges); the blades' pumped flow is anti-phased and cancels part of it; the tip's impact contributes nothing; softening every contact helps a little at pp. Smoothing the area by a filter is a loop lag: it detunes and loses notes (as the oboe's O-062: "works on A#3 only").
- why: the area's edges carry the harmonics; any filter that rounds them delays the reed's feedback.
- retry only if: n/a for the filters; the area's edges must be rounded by the reed's mechanics without a lag (the finer mesh, B-184; a non-self-similar closing as the oboe frames suggest, X-204).
- invalidated later?: no
- links: [reports/woodwind/bassoon/soft_seal/seal.json](../../../reports/woodwind/bassoon/soft_seal/seal.json); [scripts/woodwind/bassoon_soft_seal.py](../../../scripts/woodwind/bassoon_soft_seal.py) (EXTRA); B-182; O-062; O-028

### B-184 The finer mesh (27 x 31): the same reed, the same simultaneous closing
- date: 2026-12-10   instrument: bassoon
- hypothesis: (the user: "let's do the work to test all our new hypothesis about the reed including the finer mesh") the tip closes all at once because 27 x 15 resolves the corner zone as one 1.35 mm element; a finer grid closes progressively and darkens the flow.
- family: reed closing, contact, seam, slit geometry (numerics)
- depth: shell (deep) reed
- method: `bassoon_reed_shell.py rig2 --grid 27 31` (the rig's fit, 201 s) and `scripts/woodwind/bassoon_mesh.py fit --grid 27 31` (the seam reed 0.45 / 0.09 refitted, V1 / Fig. 4.12 / V3 / V4, 1817 s), then `bassoon_mesh.py play` at 27 x 31 and 27 x 15 (bassoon_soft_seal.one's bare reed, C2 E2 G2 C3 D3 pp / ff, the tip's vertices logged) -> `reports/woodwind/bassoon/mesh/mesh.json`.
- result: the rig 1.940 -> 1.918 GPa, scale 1.073 -> 1.079; the seam refit E 1.671 -> 1.650 GPa, thickness 1.1392 -> 1.1436; V4 within ~10 Hz (0.27 mm: 2008 -> 2020, Grothe 1790), V1 S_inf / pM / kappa within 2-15 %. Played: the flow's bands within ~1 dB at ff on every note (E2 ff 0.5-1 / 1-1.4 / 1.4-2 / 2-3 kHz -9.9 / -16.2 / -20.1 / -26.6 -> -9.8 / -15.9 / -20.2 / -25.8); the ff regimes and pitches the same (D3 ff -85 / -84 c); the pp notes flip between meshes (C2 pp note -> octave, E2 pp octave -> note +40 c, C3 pp octave -> twelfth). The tip: the middle 0-4.7 mm touches within 0.01-0.02 ms of the centre at both grids (first touch +0.05..+0.11 ms after the centre's 20 % crossing); the vertices beside the corners (6.8 mm) ~0.27 ms early at ff, at both grids. (`profile`'s close_90_10_ms is broken: longer than a period; not used.)
- verdict: falsified: the simultaneous closing is the blade's, not the grid's. 27 x 15 stays (the pp regimes are on an edge either way).
- why: n/a
- retry only if: n/a
- invalidated later?: no
- links: [reports/woodwind/bassoon/mesh/mesh.json](../../../reports/woodwind/bassoon/mesh/mesh.json); [scripts/woodwind/bassoon_mesh.py](../../../scripts/woodwind/bassoon_mesh.py); B-182, B-183

### B-185 The lopsided reed: a zipper, too slow at ff to round the area's edge
- date: 2026-12-10   instrument: bassoon
- hypothesis: (the user: "let's do the asymmetric reed", after the oboe frames' lopsided opening, X-204) a blade thicker on one side shuts the slit across the width over time and rounds the area's edge without the loop lag of the area low-pass (B-183).
- family: reed closing, contact, seam, slit geometry; stiffness, material, cane, scrape
- depth: shell (deep) reed
- method: `scripts/woodwind/bassoon_asym.py run` (C2 E2 G2 C3 D3 pp / ff, 50 runs, 1255 s) -> `reports/woodwind/bassoon/asym/asym.json`. Ewell 2002's thickness columns: their left-right odd part scaled (s0 x 0, s1 x 1 = today's, s2.5 x 2.5), and reed #46 alone as measured and made symmetric (r46, r46s0); E and the thickness scale the onset rig's for all. Found on the way: `ewell_fields` averages the blades column by column (the same-side reading; Fig. 1 draws only the upper blade, the convention isn't printed), so today's blade is already lopsided, (col 1 - col 5) / mean -0.13, (col 2 - col 4) -0.08 within 12 mm of the tip; single blades -0.40..+0.11 / -0.18..+0.01.
- result: the zipper is real and grows with the odd part: the middle's first touch re the centre's closing spans 0.03-0.05 ms (s0), ~0.1 ms (s1: E2 pp +0.02 .. +0.14), 0.2-0.4 ms at pp (s2.5: E2 pp -0.06 .. +0.14, G2 pp -0.14 .. +0.26) but ~0.08 ms at ff (E2 ff -0.01 .. +0.07). The flow's bands at ff unchanged (E2 ff 1-1.4 / 1.4-2 / 2-3 kHz s0 -16.4 / -20.2 / -27.1, s2.5 -15.8 / -20.6 / -26.8); radiated > 2 kHz re TinySOL s0 / s1 / s2.5: C2 ff +5.5 / +3.3 / +2.6, E2 ff +13.9 / +12.4 / +12.0, E2 pp +28.0 / - (octave) / +24.7. Whole notes pp s0 2 / 5, s1 1 / 5, s2.5 1 / 5; ff the same. Reed #46 on the averaged reed's E and thickness scale presses 90-155 um into the contact and touches all cycle; it plays worse either way (r46 / r46s0 E2 ff "none/no"): not comparable without its own refit.
- verdict: falsified as the darkening (1.5-3 dB above 2 kHz at 2.5 x the measured lopsidedness, mostly at pp; the area low-pass took ~9 dB). The lopsided blade does zip the slit shut, but at ff the blades arrive too fast for the zipper to round the edge.
- why: the zipper's spread is a fraction of the closing; at ff the closing is quick and the spread small.
- retry only if: a twisted pair (the blades thick on opposite sides: Ewell's mirrored reading, the oboe frames' S), which couples the slit to the assembly's bending and needs unequal blades in the solver; or reed #46 with its own refit.
- invalidated later?: no
- links: [reports/woodwind/bassoon/asym/asym.json](../../../reports/woodwind/bassoon/asym/asym.json); [scripts/woodwind/bassoon_asym.py](../../../scripts/woodwind/bassoon_asym.py); X-204; B-183; B-184

### B-186 Where the top is: the bands that differ, split for the ear
- date: 2026-12-10   instrument: bassoon
- hypothesis: (the user, after hearing the soft seal: "I just want to make sure when we're diagnosing this "top end issues", it's in the band that matters ... can you maybe try to isolate this top end range so I can listen to it") the excess the B-18x runs chase (> ~1.4-2 kHz) is where ours and TinySOL actually differ, and it is the same thing at pp and ff.
- family: the passive path (radiation); reed closing (the area's edge); measures
- depth: analysis of renders (no new physics)
- method: `scripts/woodwind/bassoon_band_listen.py` on the soft seal's matched listening files (B-181: bare pp / ff, seal d150_f0.3 pp / ff, TinySOL pp / ff, each at -20 LUFS): six bands (0-0.5, 0.5-1, 1-2, 2-4, 4-8, 8-24 kHz; FFT masks with 1/6-octave raised-cosine edges summing to one), each band's share of its clip's power; a harmonic share per band (the power within the note's partials vs all). For the ear, in `reports/woodwind/bassoon/soft_seal/listen/bands/` (C2 E2 G2 C3): `<note>_bands.wav` (each band alone, ours vs TinySOL, at its level inside the note), `_below2k.wav` (all above 2 kHz removed), `_topswap.wav` (ours with its top > 1.4 kHz set to TinySOL's share); the band shares in its README.txt.
- result: each band's share, ours minus TinySOL, over the four notes: ff 1-2 kHz -3..+7 dB, 2-4 kHz +3..+13, 4-8 kHz +18..+31, 8-24 kHz +20..+29; the seal's pp 1-2 kHz +6..+14, 2-4 kHz +9..+30, 4-8 kHz +26..+44, 8-24 kHz +27..+48. Below 1 kHz within ~3 dB everywhere (C3 pp's 0-500 Hz excepted). The ff top above 4 kHz is harmonic (97-100 % of the 4-8 kHz band in the partials): the reed's pulse, the area's edge of B-183. The seal's pp top is noise (24-55 % harmonic, the measure's floor ~24 %), C3's from 1 kHz: crackle from the leak whose area follows the contact's force (B-181), the user's "rough".
- verdict: verified as a diagnosis (the band that differs most is 4-24 kHz, 20-45 dB over TinySOL; at ff 1-4 kHz differs far less, -3..+13). Two problems at pp with the seal: the edge's harmonics and the leak's crackle. The ear's verdict on the band files is pending.
- why: TinySOL's spectrum falls 20-30 dB more steeply above 4 kHz than ours at both dynamics; ours keeps the sharp closing's harmonics to 24 kHz.
- retry only if: the user hears the excess elsewhere (the band files decide which band is "the top").
- invalidated later?: no
- links: [scripts/woodwind/bassoon_band_listen.py](../../../scripts/woodwind/bassoon_band_listen.py); [reports/woodwind/bassoon/soft_seal/listen/bands/README.txt](../../../reports/woodwind/bassoon/soft_seal/listen/bands/README.txt); B-181; B-183

### B-187 The twisted pair: the slit sees only the blades' mean, so the twist cancels
- date: 2026-12-10   instrument: bassoon
- hypothesis: (the user: "we can try the twisted pair for completeness"; B-185's retry) the two blades thick on opposite sides (Ewell's columns read from each blade's own outside; the oboe frames' S, X-204) couple the slit to the assembly's bending, so the slit's closing leans across the width as the reed swings and rounds the area's edge without a loop lag.
- family: reed closing, contact, seam, slit geometry; stiffness, material, cane, scrape
- depth: shell (deep) reed
- method: unequal blades built into the shell: `Blade.mirror` (the field read at -y) and `reed_shell.unequal_pair(lower, upper, ...)`: both parts carry the blades' mean K and M and couple through `Pair.k_sa` / `m_sa` = half their difference (Pair's half energy), in `Pair.solve` and `ShellReed._build`; None (equal blades) is today's code path. Tests: equal blades through `unequal_pair` give today's rest and modes exactly; the pair's half energy is the two blades' own (K and M, rel 1e-10). `scripts/woodwind/bassoon_twist.py run` (C2 E2 G2 C3 D3 pp / ff, 20 runs, 506 s) -> `reports/woodwind/bassoon/twist/twist.json`; the upper blade today's field with its odd part x 1 (t1) or x 2.5 (t2.5), the lower the same mirrored; controls B-185's s0 / s1 / s2.5. At rest the coupling is weak: the low modes move 1-25 Hz, the 5th mode's anti share 0 -> 0.34 (t1) / 0.64 (t2.5).
- result: no zipper: the tip's first touch re the centre's closing is left-right symmetric as s0's (E2 pp t2.5 +0.03 .. +0.06 ms; s2.5 -0.06 .. +0.14), because the slit's gap is w_L + w_U and the blades' odd parts cancel in it; only the coupled anti motion could break that, and it barely does. The flow's bands at ff within ~1 dB of s0; radiated > 2 kHz re TinySOL s0 / t1 / t2.5: C2 ff +5.5 / +3.9 / +3.9, E2 ff +13.9 / +12.7 / +13.4, E2 pp +28.0 / +27.9 / +27.2. Whole notes pp s0 2 / 5, t1 2 / 5, t2.5 3 / 5 (the third D3 at -104 c); ff 4 / 5 all (G2 the octave).
- verdict: falsified (the twist is invisible to the slit). The oboe frames' tilted centre line (X-204) is the assembly's twist, the anti part, which moves both lips together and leaves the gap, and so the flow, as it was.
- why: the flow sees the slit's height, the blades' sum; a twisted pair's lopsidedness is antisymmetric between the blades and drops out of the sum to first order.
- retry only if: a lopsided pair that is lopsided the same way (B-185, the zipper) together with a slower closing at ff; or a slit whose height itself is lopsided at rest (a reed scraped unevenly across the tip).
- invalidated later?: no
- links: [reports/woodwind/bassoon/twist/twist.json](../../../reports/woodwind/bassoon/twist/twist.json); [scripts/woodwind/bassoon_twist.py](../../../scripts/woodwind/bassoon_twist.py); [tutti/woodwind/depth/reed_shell.py](../../../tutti/woodwind/depth/reed_shell.py) (`unequal_pair`); B-185; X-204

### B-188 The attack and the noise don't skew the top; the excess lives above 4 kHz
- date: 2026-12-10   instrument: bassoon
- hypothesis: (the user, on the whole-note files: "if you take out the messiness at the top, our soft seal is closer in tone to pp and ff tinySOL than I thought ... take E2 or C2 ... I'm wondering if the noisiness, or also the intense top heavy spike at the beginning of the sound is skewing things a bit") the top's excess in the numbers (B-181, B-186) is the attack's spike and the seal's noise, not the sustained tone.
- family: measures; reed closing (the area's edge)
- depth: analysis of renders (no new physics)
- method: `scripts/woodwind/bassoon_seal_sustain.py` on `reports/woodwind/bassoon/soft_seal/listen/<note>/` (C2 E2 G2 C3 D3; bare and the seal d150_f0.3, TinySOL; each at -20 LUFS): per band ours minus TinySOL over the whole clip, the sustain (0.4 s to the end - 0.1 s), and the sustain's partials only (within 0.1 f0 of k f0, f0 searched +-100 c); the attack's (first 120 ms) > 2 kHz share re the sustain's -> `reports/woodwind/bassoon/soft_seal/sustain.json`. For the ear: `bassoon_seal_sustain.py cut --fc 4000`, the seal's pp / ff low-passed at 4 kHz (a probe, not a fix) beside TinySOL's, in `listen/cut/`.
- result: the whole clip and the sustain agree within ~1 dB in every band (the attack is ~0.1 s of ~1.4 s): the attack doesn't move the measures. Removing the noise moves the good notes' top by 1-5 dB only. The seal's sustained partials, ours minus TinySOL, 1-2 / 2-4 / 4-8 / 8-24 kHz: C2 pp +6 / +9 / +19 / +26, C2 ff 0 / 0 / +19 / +15, E2 pp +7 / +20 / +32 / +36, E2 ff +6 / +8 / +25 / +26; G2, C3, D3 ff 2-4 kHz +7..+17. The pp attacks are top-heavier than their sustains where the pp is poor (C3 +12 dB, G2 +10, D3 +9; TinySOL +2..+6), not on C2 / E2 (+3..+4, TinySOL +3..+4); ff +0.6..+1.5 (TinySOL -5..+4). The noise is the pp's on the poor notes: the 2-4 kHz band is 17 % partials on C3 pp, 50 % on D3 pp (TinySOL 77 / 84 %), 95-98 % on C2 / E2.
- verdict: verified (the user's ear and the numbers agree): on C2 and E2 the seal's tone is near TinySOL's below ~2-4 kHz (C2 within 0..+9 dB, ff 0), and the excess that stays is a harmonic top above 4 kHz, 15-36 dB over TinySOL, steady through the note. The attack spike and the crackle are real but belong to the poor pp notes (C3, D3, G2). Whether the 4 kHz top is the remaining "messiness" is for the ear: the cut files.
- why: TinySOL's partials above 4 kHz sit 45-60 dB under the note; ours 20-30.
- retry only if: the cut files still sound unlike TinySOL (then the excess is below 4 kHz: try --fc 2000).
- invalidated later?: no
- links: [scripts/woodwind/bassoon_seal_sustain.py](../../../scripts/woodwind/bassoon_seal_sustain.py); [reports/woodwind/bassoon/soft_seal/sustain.json](../../../reports/woodwind/bassoon/soft_seal/sustain.json); B-181; B-186

### B-189 How much a real bassoon has above 4 kHz
- date: 2026-12-10   instrument: bassoon
- hypothesis: (the user, after hearing the seal's C2 match TinySOL's pp and ff once cut at 4 kHz, B-188: "how much useful information is at this higher range in a real bassoon?") real bassoons carry little above 4 kHz, and at pp most of it is noise.
- family: measures; the passive path (radiation)
- depth: analysis of recordings
- method: four sets (TinySOL, Iowa, RWC, Philharmonia; all 44.1 kHz), the sustained notes Bb1-F3 (`bassoon_human`'s loaders, its sustain trim), each band's share of the note's power and its partials' share of the band (`bassoon_seal_sustain.shares`), medians over 18-20 notes per set and dynamic (a scratch run, not kept).
- result: band shares re the note, dB [partials' share]: 4-8 kHz pp -50..-56 [0.51-0.56], ff -35..-43 [0.76-0.95]; 8-24 kHz pp -55..-64 [0.24-0.42], ff -42..-47 [0.41-0.87]; for scale 1-2 kHz pp -24..-31, ff -10..-19, 2-4 kHz pp -40..-46, ff -24..-32. The four sets agree within ~6 dB per band. Ours (the seal, B-188) 4-8 kHz: C2 pp ~-32, C2 ff ~-25, E2 pp ~-27, E2 ff ~-28.
- verdict: verified: above 4 kHz a real bassoon's pp is 50-64 dB under the note and about half noise (the recordings' floor, breath and room; > 8 kHz three quarters); its ff has true partials to 8 kHz at -35..-43 dB (a little edge), little above. Ours sits 15-30 dB over that, all partials.
- why: the real reed's closing is gentle enough that its partials fall ~45 dB from the note to 4-8 kHz; ours ~20-30.
- retry only if: n/a (a measure)
- invalidated later?: no
- links: [scripts/woodwind/bassoon_human.py](../../../scripts/woodwind/bassoon_human.py); [scripts/woodwind/bassoon_seal_sustain.py](../../../scripts/woodwind/bassoon_seal_sustain.py); B-186; B-188

### B-190 A human bassoon's sound power: the microphone isn't the missing edge
- date: 2026-12-10   instrument: bassoon
- hypothesis: (the top's hunt, step 1: the source or the path? OPEN A1, A11) every human reference is one front microphone and ours is scored in sound power (B-153); a real bassoon's sound power could be brighter above 1.4 kHz than its front microphones (directivity), and part of the excess be that.
- family: the passive path (radiation, directivity); measures
- depth: analysis of recordings
- method: the TU Berlin anechoic database (Weinzierl et al. 2017, DOI 10.14279/depositonce-5861.2; Shabtai et al. 2017): a modern Püchner bassoon played by Zoltan Kovacs (443 Hz), single notes at pp and ff, on a calibrated 32-capsule sphere (r 2.1 m, compensated for the array); A#1 C2 E2 G2 C3 D3 F3 fetched from the 2.07 GB zip by range requests (329 MB; `real instrument samples/TU Berlin directivity database bassoon/README.md`). `scripts/woodwind/bassoon_sphere.py`: the steady part's partials per band re < 500 Hz, the sound power (the mean square over the 32 capsules, the database's Lw) against the front capsules (2, 4, 26) and the 32 capsules' 10-90 % span; TinySOL and Iowa through the same bands; ours = B-153's deep-reed ff sound power (`passive/openings.txt`) -> `reports/woodwind/bassoon/sphere/sphere.json`.
- result: **the human sound power is as dark as its front capsules**: within 1-3 dB in every band from 0.5 to 16 kHz on A#1 C2 E2 C3 D3 F3 (G2 the sound power 2-5 dB brighter at ff, D3 pp 9 dB at 1.4-2 kHz only). The 32 capsules span 3-9 dB (10-90 %) on A#1-E2, 10-16 dB on C3 / D3 / F3. The anechoic player agrees with TinySOL / Iowa within ~6 dB per band. Human sound power re < 500 Hz, ff: 1.4-2 kHz -14..-32, 2-4 kHz -20..-37, 4-8 kHz -29..-45, 8-16 kHz -34..-58; pp: 2-4 kHz -38..-49, 4-8 kHz -45..-55, the bands above 4 kHz 25-55 % partials (noise). **Ours (sound power, ff) minus the human's sound power**, 1.4-2 / 2-4 / 4-5 kHz: A#1 +7.1 / +10.7 / +16.9, C2 +5.6 / +13.2 / +16.0, D3 +11.9 / +14.6 / +11.0, F3 +5.1 / +6.9 / +5.0.
- verdict: verified: directivity and the microphone's place are ruled out as the missing edge (OPEN A1's path option narrows to the inside: bore, holes, radiation impedance). Against a human's sound power ours stays +5..+12 dB at 1.4-2 kHz and +7..+17 above. The fork between a human source (H) and the path inside (P) stands. (Amended by B-191: "ours" here is B-153's older deep reed; today's seal gives the same ff within ~1-2 dB, and the excess is one slope from ~1.4 kHz, worst above 4 kHz.)
- why: a bassoon's radiation above 1.4 kHz is spread nearly evenly over the sphere (the openings' many paths), so the front microphone reads close to the sound power.
- retry only if: n/a (a measure). The rest of the database (A#1-E5, scales) is in the zip if more notes are needed; the oboe and English horn are in the same record (`1_Oboe_modern.zip`, `1_English_horn_modern.zip`).
- invalidated later?: no
- links: [scripts/woodwind/bassoon_sphere.py](../../../scripts/woodwind/bassoon_sphere.py); [reports/woodwind/bassoon/sphere/sphere.json](../../../reports/woodwind/bassoon/sphere/sphere.json); B-153; B-155; B-156; B-161; B-189

### B-191 Today's reed against the human references: one rising slope, worst above 4 kHz
- date: 2026-12-10   instrument: bassoon
- hypothesis: (the user, on B-190: "is this statement 'our model is missing something above 1.4k' even true anymore?" The 4 kHz cut of the soft seal sounded close to TinySOL's pp and ff.) B-190's "ours" was B-153's deep reed (no seal, before B-169's substeps); today's reed may no longer be bright at 1.4-4 kHz.
- family: measures
- depth: analysis of the listening clips
- method: `scripts/woodwind/bassoon_seal_vs_sphere.py`: the soft seal's listening clips (`soft_seal/listen/<note>/`, the bare deep reed and the seal d150_f0.3, pp / ff, abeam radiated) and the TinySOL clips heard beside them; the sustain (0.4 s to end - 0.1 s), partials per band re < 500 Hz (`bassoon_sphere.bands`); minus the human sound power (B-190) and minus TinySOL -> `reports/woodwind/bassoon/sphere/seal_vs_sphere.json`.
- result: the seal changes ff little: its ff minus the sphere is B-190's within ~1-2 dB (C2 1.4-2 / 2-4 / 4-5 kHz +4.8 / +12.9 / +16.6, B-190 +5.6 / +13.2 / +16.0). **The seal minus TinySOL** (what the user heard), 1.4-2 / 2-4 / 4-8 / 8-16 kHz:
  - ff: C2 -2.5 / -0.9 / +19.8 / +15.8; E2 +4.7 / +5.9 / +23.4 / +23.3; G2 +7.3 / +5.6 / +14.6 / +26.7; C3 +1.5 / +15.1 / +15.4 / +22.3; D3 +9.3 / +14.3 / +14.5 / +21.4.
  - pp: C2 +8.1 / +9.0 / +21.9 / +26.7; E2 +19.0 / +22.2 / +33.2 / +41.8; G2 +2.7 / +11.7 / +30.5 / +40.1; C3 +16.1 / +21.5 / +29.1 / +31.4; D3 +15.2 / +10.0 / +21.1 / +33.2.
  - The references disagree at 1.4-4 kHz: TinySOL's C2 ff is +7 / +14 dB over the sphere (and Iowa), elsewhere within about +-8 dB of it. The ear's C2 ff match is TinySOL's bright C2.
- verdict: verified, in part with the ear. Below 4 kHz the seal's ff matches TinySOL on C2 and is within ~6 dB on E2 / G2, but C3 / D3 ff are +14..+15 dB at 2-4 kHz and every pp +3..+22 dB at 1.4-4 kHz. Above 4 kHz every note and dynamic is +10..+42 dB, the largest and most consistent part. The excess is one slope rising from ~1.4 kHz (C2 ff re the sphere: -3, +5, +13, +19, +23 dB from 1-1.4 to 8-16 kHz), at ff harmonic: the pulse's edge (B-183) explains both parts. The target is that edge (the user's framing: the high end); the artificial mouth's question (H vs P, OPEN A1) is no longer the frame. The user's ear (2026-12-10): "what I'm picking up is more of the vowel sound ... both pp's make sort of an 'oooo' vowel, where ff makes an 'ahhhh' vowel. It's this sound that matches": the formants (0.5-1.4 kHz, Grothe's F1 540, F2 1.2k) and their pp -> ff change are right; the slope above them is the fault.
- why: a too-sharp flow pulse adds a tilt that grows with frequency; the part below 4 kHz is the slope's foot, hidden on notes where the reference is bright.
- retry only if: n/a (a measure)
- invalidated later?: no
- links: [scripts/woodwind/bassoon_seal_vs_sphere.py](../../../scripts/woodwind/bassoon_seal_vs_sphere.py); [reports/woodwind/bassoon/sphere/seal_vs_sphere.json](../../../reports/woodwind/bassoon/sphere/seal_vs_sphere.json); B-183; B-186; B-188; B-190

### B-192 The slit's viscous drag against the top: no rounding at air's viscosity
- date: 2026-12-10   instrument: bassoon
- hypothesis: (the user: "Air has viscosity and would drag as it moved around a corner, would this smooth anything out?") The top is the jet's area edge (B-183); near closure the slit's flow turns viscous (Poiseuille, ~h^3, crossing Bernoulli's at ~0.1 mm over a ~4 mm channel at 3 kPa: estimate), a static law that could round the flow's last corner without a lag. The film (B-113) was judged only on the pp onset, never on the top above 4 kHz.
- family: the flow law, film (FAMILIES 6)
- depth: shell reed (substeps 2), played closed loop, radiated abeam
- method: `bassoon_soft_seal.py listen --variants bare film1 film1_nosq --out listen_film`: `ShellReed.film_rows` 4 (~4 mm from the tip), air's viscosity, with and without the blades' squeeze (the flow law hooked by bassoon_human_loop); C2 E2 G2 C3 D3 pp / ff; `bassoon_seal_vs_sphere.py --listen listen_film ... --out film_vs_sphere.json` (the sustain's partials per band re < 500 Hz, minus TinySOL and the sphere).
- result:
  - bare re-rendered beside them: the same bands as B-191's to 0.1 dB (the hook doesn't touch the bare reed).
  - **film1_nosq (the drag alone), ff minus TinySOL, 1.4-2 / 2-4 / 4-8 / 8-16 kHz, against bare**: C2 -1.6 / +0.9 / +21.9 / +13.3 (bare -1.3 / +0.8 / +22.2 / +13.9); E2 +5.7 / +7.0 / +24.5 / -4.2 (+5.9 / +6.9 / +25.9 / +15.9); G2 +2.8 / +2.8 / +10.4 / +8.1 (+2.1 / +5.7 / +12.3 / +10.2); C3 +2.6 / +16.2 / +17.4 / +12.2 (+2.7 / +15.8 / +17.3 / +11.7); D3 +8.8 / +16.9 / +16.8 / +15.2 (+7.9 / +16.8 / +17.2 / +16.0). Within ~1-3 dB below 8 kHz on every ff; 8-16 kHz -20 dB on E2 only. pp: C2 an octave, C3 lost (+69 dB, unpitched), D3 / G2 / E2 within ~3 dB of bare below 8 kHz.
  - film1 (with the squeeze): unplayable (C2 ff, G2 ff, C3 ff, D3 ff "none", unpitched squeaks; E2 ff +65..+78 dB): the squeeze's coupling fails on the substepped reed, as B-113's exaggerated films did. Not read as physics.
  - Why so little (C2 / E2 ff, the 27 x 15 profiles): the tip's centre spends 2-4 % of the period between 0 and 0.1 mm, where the drag rules, and the jet's flow there is already small; the pulse's shape is set by the blades' motion, not the law near shut.
- verdict: falsified (as the top's lever): the slit's viscous drag at air's viscosity doesn't round the edge (ff within 1-3 dB below 8 kHz). The squeeze variant is a numerical failure on the substepped reed, untested.
- why: the drag acts only in the last ~0.1 mm of the gap, a few % of the period at small flow.
- retry only if: the squeeze's coupling is made stable with substeps (then its physical, x1, value; B-172 says its lag is small).
- invalidated later?: no
- links: [scripts/woodwind/bassoon_soft_seal.py](../../../scripts/woodwind/bassoon_soft_seal.py); [scripts/woodwind/bassoon_seal_vs_sphere.py](../../../scripts/woodwind/bassoon_seal_vs_sphere.py); [reports/woodwind/bassoon/sphere/film_vs_sphere.json](../../../reports/woodwind/bassoon/sphere/film_vs_sphere.json); B-041; B-113; B-172; B-173; B-183; B-191

### B-193 How long the reed stays shut, and how often it closes: not the top
- date: 2026-12-10   instrument: bassoon
- hypothesis: (after B-192; the user: "ya, let's do it") B-161 had the deep reed's G2 shut twice as long as Ishibashi's (w90 1.85 against 0.85 ms) and closing ~2.3 times a period (his once). A pulse open for less of the period carries more high harmonics; the extra closings add edges. Does either track the top's excess note by note?
- family: the reed (source); measures
- depth: analysis of saved traces (shell reed, bare, 27 x 15, substeps 2)
- method: `scripts/woodwind/bassoon_shut_time.py`: the slit's area from bassoon_mesh.py's tip profiles (`mesh/profile_27x15_<note>_<dyn>.npz`, the last 0.6 s), `bassoon_corners.edges` (close, open, foot, w50, w90), closings a period, the share fully shut (S < 1 % of its 99th percentile); against the same bare reed's radiated excess over TinySOL (B-192's re-render) -> `reports/woodwind/bassoon/corners/shut_time.json`. Ishibashi measured G2 only (loud / soft: close 0.24-0.26 / 0.42-0.45, open 0.14-0.60 / 0.26, w50 1.47 / 1.29-1.34, w90 0.60-1.09 / 0.61-0.63 ms).
- result (ff; close / open / w50 / w90 ms; w50 % of the period; closings a period; fully shut %; the excess 2-4 / 4-8 kHz):
  - C2 0.39 / 0.17 / 1.80 / 1.24; 12 %; 1.02; 6.9 %; +0.8 / +22.2
  - E2 0.27 / 0.19 / 1.81 / 1.35; 15 %; 0.99; 9.3 %; +6.9 / +25.9
  - G2 0.41 / 0.16 / 1.84 / 1.27; 18 %; 1.96 (the bare G2 plays its octave); 14.5 %; +5.7 / +12.3
  - C3 0.22 / 0.20 / 2.06 / 1.64; 27 %; 0.99; 18.3 %; +15.8 / +17.3
  - D3 0.20 / 0.15 / 1.58 / 1.22; 23 %; 0.95; 14.7 %; +16.8 / +17.2
  - pp: the extra closings (E2 1.42, G2 2.01, C3 1.99, D3 1.60) are the notes the screen calls octave / twelfth: a wrong regime, not a feature of a sounding note.
- verdict: falsified (as the top's cause): the edges match Ishibashi's G2; the shut time is ~1.2-2 x his on G2 (w50 1.84 against 1.47, w90 1.27 against 0.60-1.09) but alike on every note (w50 1.6-2.1 ms); the 4-8 kHz excess doesn't track it (C2 / E2, the shortest share, are the worst). On whole notes the reed closes once a period. A side result: the 2-4 kHz excess at ff rises with the share shut (C2 12 % +0.8, C3 27 % +15.8): a near-constant shut time in ms is a larger share of a shorter period. Whether a real reed's shut time shortens up the range is unmeasured (Ishibashi: G2 only): a lead for C3 / D3's 2-4 kHz, not for the top above 4 kHz.
- why: these measures resolve the motion at ~0.1 ms (1-3 kHz); the top above 4 kHz is finer than the edges' 10-90 % times.
- retry only if: a measured reed's shut time on a higher note appears.
- invalidated later?: no
- links: [scripts/woodwind/bassoon_shut_time.py](../../../scripts/woodwind/bassoon_shut_time.py); [reports/woodwind/bassoon/corners/shut_time.json](../../../reports/woodwind/bassoon/corners/shut_time.json); B-023; B-161; B-192

### B-194 Grothe's measured wall loss against the top: 1-2 dB, and it costs notes
- date: 2026-12-10   instrument: bassoon
- hypothesis: our tube is far less lossy than a real one (B♭1's first peak Q 32 against Grothe Fig. 2.14's 8.5; `bassoon_reed.GROTHE_WALL`, off since it cost 10 whole notes on the lumped reed, B-016). B-155's closed-loop runs, read above 4 kHz for the first time (`scripts/woodwind/bassoon_path_top.py`, `passive/closed/path_top.json`), had it cutting the abeam radiated 4-8 kHz by 1-10 dB (A#1 -10.3, B1 -7.5, E2 -1.2, D3 -2.4, F3 -8.1) on the older deep reed. On today's reed it could take part of the top.
- family: the passive path (wall loss)
- depth: shell reed (substeps 2), played closed loop, radiated abeam
- method: `bassoon_soft_seal.py listen --variants bare wall d150_f0.3 d150_f0.3_wall --out listen_wall` (`bassoon_b3.play(wall="grothe")`), C2 E2 G2 C3 D3 pp / ff; `bassoon_seal_vs_sphere.py --listen listen_wall ... --out wall_vs_sphere.json`.
- result (ff minus TinySOL, 4-8 kHz, without -> with the wall): bare C2 +22.2 -> +20.6, E2 +25.9 -> +24.0, G2 +12.3 -> +9.8, C3 +17.3 -> +21.1 (unpitched: lost), D3 +17.2 -> +15.6; the seal C2 +19.8 -> +17.5, E2 +23.4 -> +21.9, G2 +14.6 -> +14.2, C3 +15.4 -> +14.3, D3 +14.5 -> +12.6. 1.4-4 kHz within ~1-2 dB. pp: the seal with the wall sounds no note on any of the five (squeaks, in-between); the bare reed with the wall loses C2 (octave) and C3 (twelfth).
- verdict: falsified (as the top's lever): the measured wall takes 1-2 dB off the top at ff and costs C3 ff and every sealed pp. B-155's larger cuts were the older reed's closed loop (its mouthpiece brightened as its path darkened).
- why: the excess (+12..+26 dB) is far beyond a wall loss's reach above 4 kHz.
- retry only if: n/a
- invalidated later?: no
- links: [scripts/woodwind/bassoon_path_top.py](../../../scripts/woodwind/bassoon_path_top.py); [reports/woodwind/bassoon/passive/closed/path_top.json](../../../reports/woodwind/bassoon/passive/closed/path_top.json); [reports/woodwind/bassoon/sphere/wall_vs_sphere.json](../../../reports/woodwind/bassoon/sphere/wall_vs_sphere.json); B-016; B-155; B-192; B-193

### B-195 What the deep reed's lip is: it follows the blade all cycle, damps nothing, and pulls
- date: 2026-12-10   instrument: bassoon
- hypothesis: (the user: "when we have soft lips pushing on the reed, does the lip pressure persist and damp the reed through it's entire motion? I'm imagining if you have a soft body pushing against the reed, when the reed starts to close, the lips will move as well to follow the reed, always touching it and damping it throughout it's entire motion. There might even be some other interesting dynamics to do with the inertia of the lips and the interplay of that and the intertia of the reed.") First, what does the model's lip do today?
- family: lip damping, lip mass, lip tissue (FAMILIES 1); embouchure (FAMILIES 9); measures
- depth: shell reed (substeps 2), a reading of the engine and a probe on played notes
- method: `tutti/woodwind/depth/shell_reed.py` read (`_build`, `_step_once`); `scripts/woodwind/bassoon_lip_follow.py` (new): a wrapper that steps the same reduced reed with full matrices (`check`: the dense step equals the engine's; bare E2 ff re-rendered through it is within 0.4 dB of B-192's bare in every band) and logs what the lip sees (`TissueReed.stats`: the lip's force over the cycle, the pad's travel and speed, the blades' own loss and kinetic energy); `run --variants bare` on C2 E2 G2 C3 D3 pp / ff (`lip_follow/round2.json`).
- result:
  - **The lip is a Winkler spring glued to the blade's rest patch** (`Lip.k_pa_m`, SEAM's 1e9 Pa/m, one rig lip at 10.75 mm, rigid behind, linearised at the rest state). Its force follows the blade through the whole cycle, as the user pictures. **It has no damping** (`lip_loss` 0; `lip_loss` is a per-mode hysteretic loss with the modes' cross terms dropped, B-133) **and no inertia on the blade** (V8's lip mass sat behind the cushion, B-069).
  - **Being glued, it pulls.** The lip's force over the cycle (rest, min, max, N): E2 pp 4.24, +3.75, +4.31; E2 ff 0.58, -0.43, +0.76; C2 ff 0.17, -0.65, +0.35; C3 ff 1.99, +1.12, +2.08; D3 ff 1.85, +0.78, +2.02; G2 ff 3.29, +2.70, +3.44. At ff on C2 and E2 the "lip" pulls the blade back with up to 3.8 x (C2) and 0.76 x (E2) its rest force: a real lip would have let go. Never flagged before.
  - **How much the blade moves under the lip** (the pad 6-14 mm from the tip, peak to peak): E2 pp 20 um, ff 129 um; C2 ff 183 um; G2 ff 35 um; C3 ff 49 um; D3 ff 72 um.
  - **How little damping would matter:** on E2 a viscous layer of ~3.0e3 Pa s/m over that pad dissipates as much as the blades' whole own loss, and ~0.8 kg/m^2 carried there holds as much kinetic energy as the blades. Gazengel et al. 2007's human lips (Table 1: damping 5.8-29 N s/m, mass 2.0-6.3 g, measured under a plate on a clarinet mouthpiece), spread over the pad's 95 mm^2, are 6.1e4-3.1e5 Pa s/m and 21-67 kg/m^2: **20-100 x and 25-85 x those.**
- verdict: verified (a fact about the model). The user's picture is half in the model (the force persists) and half missing (the damping and the inertia), and the missing half is not small: a measured lip's damping is one to two orders above the reed's own.
- why: the rig the reed was fitted to (Grothe's) used a silicone lip on a micrometer; the lip's loss was added only as a modal approximation, off by default.
- retry only if: n/a
- invalidated later?: no
- links: [scripts/woodwind/bassoon_lip_follow.py](../../../scripts/woodwind/bassoon_lip_follow.py); [reports/woodwind/bassoon/lip_follow/round2.json](../../../reports/woodwind/bassoon/lip_follow/round2.json); B-069; B-133; B-134; X-203

### B-196 A lip that can let go (one-way), E2: not the top
- date: 2026-12-10   instrument: bassoon
- hypothesis: the glued lip's pull at ff (B-195) is unphysical; a lip that only pushes lets the blade fly free for part of the cycle and land on the lip again, which could change the closing's edge (the top) either way.
- family: embouchure (FAMILIES 9); lip tissue (FAMILIES 1); contact (FAMILIES 5)
- depth: shell reed (substeps 2), played closed loop, radiated abeam
- method: `bassoon_lip_follow.py run --notes E2 --variants bare uni --out smoke` (`uni`: each static lip's spring pushes only, its patch growing where the blade comes out to meet the cylinder; an explicit correction to the glued spring, every Gauss point with rest compression > -1 mm); bands as B-191's (the sustain's partials re < 500 Hz, minus TinySOL).
- result: E2 ff minus TinySOL, 1.4-2 / 2-4 / 4-8 / 8-16 kHz: one-way +5.8 / +5.9 / +25.7 / +16.7, glued +6.0 / +6.9 / +25.8 / +16.3. The one-way lip lets go completely for part of each cycle (let-go 1.00). E2 pp: glued plays the octave, one-way the note at +40 c (the pp regimes sit on an edge; one run each).
- verdict: falsified (as the top's cause, on E2): letting go changes no band by more than 1 dB at ff. One note; C2, where the pull is largest, not run.
- why: the lip's force at ff (under 1 N) is small beside the pressure's on the blade; whether it pushes or lets go barely moves the blade.
- retry only if: a result on C2 hangs on it (the glued pull there is 3.8 x the rest force).
- invalidated later?: no
- links: [scripts/woodwind/bassoon_lip_follow.py](../../../scripts/woodwind/bassoon_lip_follow.py); [reports/woodwind/bassoon/lip_follow/smoke.json](../../../reports/woodwind/bassoon/lip_follow/smoke.json); B-195

### B-197 The lip as a pad on the blade (damping, mass), small signal: a measured lip makes the shell two-rate
- date: 2026-12-10   instrument: bassoon
- hypothesis: (the user's, B-195) tissue that moves with the blade damps it all cycle and adds its inertia. Put the lip's damping and mass on the blade itself (in parallel with the spring, as Avanzini & van Walstijn's bar does, X-203), not behind a cushion (V8, B-069), with the full damping matrix (a strong pad pins the blade locally; a per-mode loss, B-133, can't show that).
- family: lip damping, lip mass, lip tissue (FAMILIES 1); lag, two-rate (FAMILIES 4)
- depth: shell reed, small signal (full reduced matrices); then lumped harmonic balance on the dumped response
- method: `bassoon_lip_follow.py linear --note E2 --dyn ff|pp` (the slit area's response to pressure, dB re the bare reed at 100 Hz, and the padded reed's modes; `lip_follow/linear_E2_<dyn>.json`); pad 6-14 mm from the tip on both blades (place and length provisional: model knowledge); `c` in Pa s/m, `m` in kg/m^2 (Gazengel 2007 Table 1 over the pad: c 6.1e4-3.1e5, m 21-67). `dump` -> `lip_follow/lipD_<variant>_<note>_pp.npz` -> `bassoon_hb_thresholds.py NOTE=<npz>` and `bassoon_hb_kind.py NOTE 1 1 0.5 1.5 file:<npz>` (C2 E2 G2 C3 D3, the pp embouchure; printed, not saved).
- result (E2, the ff embouchure; dB / degrees at 100, 300, 500, 1 k, 2 k, 3 k, 4 k Hz):
  - bare: 0 / +0.4 / +1.3 / +2.7 (-42 deg) / -0.1 (-157) / -11.1 / -20.5; peak +9.7 dB at 1.4 kHz; modes from 855 Hz, zeta 0.12.
  - **c 1e5: -1.3 / -4.2 (-15) / -6.3 (-18) / -8.3 (-16) / -7.3 (-26) / -6.1 (-66) / -10.0 (-102).** The 1.4-2 kHz resonance is gone; the low modes are overdamped relaxations (60, 72, 252, 778, 1499 Hz); **the reed is ~2.6 x stiffer for fast motion than for slow**, with a 10-18 deg lag from 200 Hz to 1.4 kHz. c 5e4: 1.9-2.1 x, lags 23-38 deg at 0.5-1.4 kHz; c 3e5: 3.3 x from 500 Hz, phase within +-10 deg; c 1e6: 3.8 x; c 1e7: 4.5 x (the pad nearly a clamp). The pp embouchure: 1.9 x (c 1e5), 2.5 x (c 3e5).
  - **Above 3 kHz the padded response is larger than bare's** (c 1e5: +5.0 dB at 3 kHz, +10.5 at 4 kHz, +5.8 at 6 kHz): the tip ahead of the pad swings as a short cantilever on the held blade.
  - Mass alone leaves lightly damped resonances low in the band: m 2 at 545 Hz (zeta 0.07), m 6 at 366 Hz, m 20 at 214 Hz, m 60 at 126 Hz (zeta 0.02): inside the notes' harmonics. With the damping they are gone (c 1e5 + m 6, c 3e5 + m 20: overdamped, the response within ~1-3 dB of the damping alone below 2 kHz).
  - One blade only (c 3e5 on the lower): the 1-1.4 kHz peak stays (+3.4 dB), no shelf: both lips are needed.
  - **Lumped HB, thresholds** (the pp embouchure): bare, the note's own threshold is the highest of its peaks on all five notes (C2: 66 Hz 2.184 kPa against 334 Hz 1.837); with c 1.4e5 the note is first on all five (C3 and D3 already at c 6e4); thresholds rise ~10-15 %.
  - **Lumped HB, kind**: C3 c 6e4 margin +0.03, D(2 f1) 0.89 at -14 deg, direct and shallow (a / pm 1.52 at +60.7 % breath); C3 c 1.4e5 a slight fold (-0.7 % at a 0.66); E2 c 1.4e5 dips -2.1 %; E2 c 3e5 dips -6.1 %.
- verdict: verified in the model (small signal): **a lip of Gazengel's measured damping, laid on the blade, makes the deep reed two-rate (1.9-3.3 x) with a small lag and no 2 kHz resonance**: the reed lab's unsourced design (B-046: 3 x, ~0.5 ms) and hb section 8's "small flat lag", from a sourced value. **It overturns V8's "no sourced lip makes the shell two-rate" (B-069)**: V8 failed for its series cushion, not the idea. In the lumped HB it puts the note first on all five notes and makes C3's onset direct. Whether the played shell follows: B-198, B-201.
- why: the blade's own stiffness under the pad is soft (relaxation c / k at 60-250 Hz), so the layer holds the blade there for anything faster and only the parts off the pad move; the response drops to those parts' share.
- retry only if: n/a (a measure); the pad's place and length are provisional and move the ratio.
- invalidated later?: no
- links: [scripts/woodwind/bassoon_lip_follow.py](../../../scripts/woodwind/bassoon_lip_follow.py); [reports/woodwind/bassoon/lip_follow/linear_E2_ff.json](../../../reports/woodwind/bassoon/lip_follow/linear_E2_ff.json); [linear_E2_pp.json](../../../reports/woodwind/bassoon/lip_follow/linear_E2_pp.json); B-046; B-069; B-122; B-126; B-133; X-203

### B-198 The damped lip played at the old embouchures: silent at ff's, octaves at pp's, and the top like for like unchanged (E2)
- date: 2026-12-10   instrument: bassoon
- hypothesis: B-197's pad, played: (a) the note speaks first and softly (the lumped HB's prediction); (b) the top above 4 kHz falls.
- family: lip damping, lip mass, lip tissue (FAMILIES 1); lag, two-rate (FAMILIES 4)
- depth: shell reed (substeps 2), played closed loop, radiated abeam
- method: `bassoon_lip_follow.py onset --note E2 --variants c6e4 c1.4e5 bare --lo 1.6 --hi 5.2 --n 7 --dur 1.5 --tongue` (the note's pp embouchure, 4.24 N; `bassoon_onset_bisect.run_one` with the reed wrapped; tongued; clips at -20 LUFS in `lip_follow/onset/E2/`, rows in `lip_follow/onset.json`); bands on whole notes re < 500 Hz. One run at the ff setting (0.58 N, 2.68 kPa, c 1.4e5).
- result:
  - **At the ff setting the padded reed is silent** (open_min 0.79): Grothe's artificial-mouth forces and Bn1's breaths don't fit a damped lip. Silent runs take ~3 x a sounding one (the seam band's contacts churn): a first batch of 100 runs was killed for it.
  - Breath 1.6 / 2.2 / 2.8 / 3.4 / 4.0 / 4.6 / 5.2 kPa:
    - bare: note +40 c / octave / twelfth / octave / note +17 c / note +2 c / octave;
    - c 6e4: silent / octave / octave / octave / twelfth / twelfth / twelfth;
    - c 1.4e5: silent / octave / octave / note +32 c / octave / twelfth / note +3 c.
    Every sounding run beats (open_min 0.00-0.01, swing / breath 0.83-1.64).
  - **The top, like for like** (whole notes, 4-8 / 8-16 kHz re < 500 Hz; TinySOL ff -51.1 / -57.2, pp -58.8 / -64.0): bare 4.0 kPa -36.6 / -43.7, 4.6 kPa -31.9 / -42.0; c 1.4e5 3.4 kPa -33.5 / -41.3, 5.2 kPa -35.5 / -57.7. The padded reed's 4-8 kHz sits inside the bare reed's range at this embouchure.
- verdict: falsified on both counts at these settings: with a tongued start the padded reed still slams and jumps to the octave or twelfth (it finds E2 on 2 of 7 breaths, bare on 3), and at the pp embouchure its 4-8 kHz is the bare reed's. A side result worth more than it looks: **the tight embouchure alone darkens the bare reed's 4-8 kHz by 4-11 dB** against the ff embouchure's (-25.3 re < 500 Hz there, B-199), so comparisons across embouchures say nothing about the lip. The gentle start: B-201.
- why: under a tight embouchure the blade's travel under the lip is small (20-27 um), and the pad's layer has less to hold.
- retry only if: n/a
- invalidated later?: no
- links: [reports/woodwind/bassoon/lip_follow/onset.json](../../../reports/woodwind/bassoon/lip_follow/onset.json); [scripts/woodwind/bassoon_lip_follow.py](../../../scripts/woodwind/bassoon_lip_follow.py); [scripts/woodwind/bassoon_onset_bisect.py](../../../scripts/woodwind/bassoon_onset_bisect.py); B-178; B-197

### B-199 Weaker damping at the standard settings: the 4-8 kHz excess falls with the lip's damping, and the note goes flat
- date: 2026-12-10   instrument: bassoon
- hypothesis: where the bare settings still speak (pads under Gazengel's smallest), the top's excess falls steadily with the pad's damping at the same embouchure and breath.
- family: lip damping, lip mass, lip tissue (FAMILIES 1)
- depth: shell reed (substeps 2), played closed loop, radiated abeam
- method: `bassoon_lip_follow.py run --variants bare c3e3 c1e4 c3e4 --out round2` (C2 E2 G2 C3 D3, pp / ff, the standard embouchures and breaths; 40 runs; clips at -20 LUFS in `lip_follow/round2/<note>/`); the bands minus TinySOL as B-191's.
- result (ff; the 4-8 kHz excess over TinySOL, bare -> c 3e3 -> c 1e4 -> c 3e4; then c 3e4's pitch and level re bare):
  - C2 +22.2 -> +20.5 -> +18.8 -> +14.6; -52 c (bare -1 c); -1.4 dB
  - E2 +25.8 -> +24.4 -> +23.1 -> +20.1; -89 c (bare -17 c); -1.0 dB
  - G2 +12.3 -> +10.8 -> +6.1 -> +1.6; the bare G2 plays its octave, c 3e4 the note at -58 c; +3.1 dB
  - C3 +17.3 -> +15.0 -> +9.6 -> +3.1; -37 c (bare -2 c); +0.8 dB
  - D3 +17.2 -> +16.1 -> +13.8 -> +17.2; -119 c (bare -85 c), its 0.5-1 kHz band lost (-36 dB): a different state.
  - The medians over the five, ff minus TinySOL, 1.4-2 / 2-4 / 4-8 / 8-16 kHz: bare +4.3 / +11.4 / +19.8 / +15.2; c 3e3 +3.4 / +9.1 / +18.3 / +13.1; c 1e4 +3.0 / +7.8 / +16.3 / +10.6; c 3e4 +4.4 / +8.3 / +14.6 / +7.9. Whole notes at ff 4 / 5, 4 / 5, 4 / 5, 5 / 5.
  - pp: 1 / 5 whole notes for bare, c 3e3 and c 1e4, 2 / 5 for c 3e4; pp re ff -8.4..-10.4 dB (medians): the pp is not helped.
  - The pad's travel grows with its damping (C3 ff 49 -> 85 um, G2 ff 35 -> 64 um): the held blade bends more elsewhere.
- verdict: verified in the model: **at half of Gazengel's smallest lip the 4-8 kHz excess is down 5-8 dB on C2 / E2 and 11-14 dB on G2 / C3 at the same loudness**, steadily with the damping (four of five notes); 1.4-4 kHz moves 0-5 dB. **The cost is pitch: 35-70 c flat**, as B-183's area lag was (-106..-121 c), but physical and smaller. Whether the gain survives the embouchure that brings the pitch back: B-200.
- why: the layer slows the blade under the lip for anything fast (B-197); the phase lag it adds near f1 lowers the playing pitch.
- retry only if: n/a
- invalidated later?: no
- links: [reports/woodwind/bassoon/lip_follow/round2.json](../../../reports/woodwind/bassoon/lip_follow/round2.json); [scripts/woodwind/bassoon_lip_follow.py](../../../scripts/woodwind/bassoon_lip_follow.py); B-183; B-191; B-197

### B-200 A human lip's damping and mass with the embouchure retrimmed (E2, C3): C3's top lands on the players', E2's doesn't
- date: 2026-12-10 / 11   instrument: bassoon
- hypothesis: with Gazengel's damping (and mass) on the blade and a tighter embouchure to bring the pitch back, the note plays in tune with the top B-199 promised; the lip's inertia adds something of its own (the user's second thought).
- family: lip damping, lip mass, lip tissue (FAMILIES 1); embouchure (FAMILIES 9)
- depth: shell reed (substeps 2), played closed loop, radiated abeam
- method: `bassoon_lip_follow.py onset --note E2 --variants bare_F1.5 bare_F3 c3e4_F1.5 c3e4_F3 c1.4e5_F1.5 c1.4e5_F3 c1.4e5_m21_F1.5 c1.4e5_m21_F3 c6e4_m67_F1.5 c6e4_m67_F3 --lo 3 --hi 5 --n 3 --dur 1.5 --tongue` and the same on C3 with F3 / F4.5 (`F<n>`: the lip's force in N, in place of the note's table value; breaths 3 / 4 / 5 kPa; 60 runs; `c1.4e5_m21` is Gazengel's middle damping with his smallest mass, `c6e4_m67` his smallest damping with his largest mass). Whole notes' bands re < 500 Hz against TinySOL's ff (E2: 1.4-2 / 2-4 / 4-8 / 8-16 kHz -22.3 / -27.3 / -51.1 / -57.2; C3: -11.6 / -29.3 / -36.4 / -43.6).
- result:
  - **C3** (the bare reed at its standard ff: 2-4 / 4-8 / 8-16 kHz +15.8 / +17.3 / +11.8 over TinySOL):
    - bare, F 3 N, 5 kPa (+37 c; its only whole note of 6): +13.2 / +12.2 / +10.4;
    - c 3e4, F 3 N, 3 kPa (+4 c): +11.1 / +6.1 / +11.8;
    - **c 1.4e5, F 3 N, 4 kPa (-2 c): +10.2 / +5.0 / -2.6**; 3 kPa (-30 c): +9.6 / +1.8 / -8.9; F 4.5 N, 3 kPa (+29 c): +8.1 / +2.3 / +2.2;
    - c 1.4e5 + m 21, F 3 N, 4 kPa (-14 c): +9.4 / +6.3 / +0.4; F 4.5 N, 3 kPa (+23 c): +9.4 / +3.8 / +5.0;
    - c 6e4 + m 67, F 3 N, 4 kPa (-54 c): +13.8 / +7.2 / +8.9.
    - whole notes of 6: bare 1, c 3e4 1, c 1.4e5 3, c 1.4e5 + m 21 3, c 6e4 + m 67 1.
  - **E2** (bare at its standard ff: +6.9 / +25.8 / +16.3):
    - bare, F 1.5 N, 3 kPa (+13 c; its only whole note of 6): +9.1 / +26.9 / +18.4; bare at the pp embouchure (B-198): +4.0..+6.8 / +14.5..+19.2 / +13.5..+15.2;
    - c 3e4, F 1.5 N, 3 / 4 kPa (-2 / +10 c): +7.2 / +20.7 / +10.3 and +7.8 / +21.7 / +20.0;
    - c 1.4e5, F 3 N, 3 / 4 kPa (+7 / +5 c): +7.1 / +18.3 / +11.6 and +4.9 / +15.8 / +8.4;
    - c 1.4e5 + m 21, F 3 N, 3 kPa (+1 c): +7.7 / +20.0 / +14.0;
    - c 6e4 + m 67, F 3 N, 3 kPa (-6 c): +10.2 / +20.8 / +17.7; F 1.5 N: the note on all three breaths (-87, -39, -14 c).
    - whole notes of 6: bare 1, c 3e4 3, c 1.4e5 3, c 1.4e5 + m 21 3, c 6e4 + m 67 5.
  - The mass: with the damping, the lip's mass changes the bands by 1-3 dB and flattens the pitch 10-50 c more; Gazengel's largest mass on his smallest damping keeps the most notes on E2 (5 of 6) and the lip's force then swings widely (1.5 N at rest: -1.1..+2.5 N). No band falls for the mass alone.
- verdict: verified in part, in the model. **C3 with Gazengel's middle damping and a 3 N embouchure plays in tune (-2 c) with 4-8 kHz +5 dB and 8-16 kHz -3 dB from TinySOL's ff** (bare +12..+17 / +10..+12): the first physical, sourced lever to bring a note's top above 4 kHz to the players'. Its 2-4 kHz stays +10 dB (B-193's side lead). **E2's 4-8 kHz stays +16..+21 dB**: the damped lip is worth 5-6 dB there at a loose embouchure and nothing at the tight one, where the bare reed is already as dark. The lip's inertia: falsified as a lever on the top (1-3 dB); it holds more notes on E2. The padded reed holds the note on more of the grid than the bare one (3 of 6 against 1 of 6 on both notes at c 1.4e5). Unheard.
- why: our padded reed's 4-8 kHz band lands at about -29..-35 dB re < 500 Hz on both notes; TinySOL's C3 is at -36, its E2 at -51: what is left on the low notes is not the lip's.
- retry only if: n/a; next the same embouchure on C2, G2, D3 (B-202), then a trim per note.
- invalidated later?: no
- links: [reports/woodwind/bassoon/lip_follow/onset.json](../../../reports/woodwind/bassoon/lip_follow/onset.json) (keys `E2:<variant>`, `C3:<variant>`); clips in `reports/woodwind/bassoon/lip_follow/onset/<note>/`; [scripts/woodwind/bassoon_lip_follow.py](../../../scripts/woodwind/bassoon_lip_follow.py); B-193; B-197; B-198; B-199

### B-201 The damped lip's onset from a gentle start (E2, C3): still a jump, but onto the note, and C3's lands at a pp's level
- date: 2026-12-11   instrument: bassoon
- hypothesis: B-197's lumped HB has the padded reed's note first and C3's onset direct; B-198's tongued 0.6 kPa grid can't show it (B-178's lesson). From a gentle start on a 0.1 kPa grid the padded reed speaks its note first and softly.
- family: lip damping, lip mass, lip tissue (FAMILIES 1); lag, two-rate (FAMILIES 4); the onset
- depth: shell reed (substeps 2), played closed loop from a gentle 30 ms rise, 3 s each
- method: `bassoon_lip_follow.py onset --note E2 --variants c1.4e5 --lo 1.7 --hi 2.3 --n 7 --dur 3`; `--note C3 --variants c6e4 --lo 1.2 --hi 2.4 --n 7`; `--note C3 --variants c6e4 c1.4e5 bare --lo 0.9 --hi 1.3 --n 5` (each note's pp embouchure: E2 4.24 N, C3 6.02 N; the pad 6-14 mm). Bands against TinySOL's pp (C3: 0.5-1 / 1-1.4 / 1.4-2 / 2-4 / 4-8 / 8-16 kHz -9.6 / -25.5 / -36.0 / -47.2 / -55.3 / -61.0 re < 500 Hz).
- result:
  - **C3, bare:** silent at 0.9 kPa; 1.0 kPa swing 1.04 x the breath (the octave, then the note at +75 c); 1.1-1.3 kPa no clean regime ("none"). As B-178's main C3.
  - **C3, c 6e4:** silent to 1.0 kPa; **1.1 and 1.2 kPa the note** (+41, +43 c; swing 0.93, 0.95; the reed doesn't shut, open_min 0.08; level -28.8, -27.4 dB); from 1.3 kPa the octave (swing 0.59-0.73, not shutting) up to 2.4 kPa.
  - **C3, c 1.4e5:** silent to 1.1 kPa; **1.2 and 1.3 kPa the note** (+30, +35 c; swing 0.85, 0.87; open_min 0.09, 0.08; level -29.7, -28.7 dB). Bands minus TinySOL's pp at 1.2 kPa: +3.9 / +3.2 / -0.4 / +11.4 / +12.9 / +11.8; at 1.3 kPa +3.8 / +3.7 / +5.4 / +10.9 / +13.5 / +11.2. (The seal's C3 pp, B-191: +16.1 / +21.5 / +29.1 / +31.4 from 1.4-2 kHz up.) Against the same lip's tongued C3 at 3 N and 4 kPa (-16.5 dB, B-200): -13 dB.
  - **E2, c 1.4e5:** silent to 1.9 kPa; 2.0 kPa the note from the run's second quarter (swing 1.35, beating, open_min 0.01); 2.1 kPa the note (+22 c, swing 1.32, level -18.2 dB; bands minus TinySOL's pp +2.2 / +13.1 / +21.3 / +25.4 / +25.9 / +24.5); 2.2-2.3 kPa the octave first, then the note.
- verdict: verified in part. **The onset is still a jump on a 0.1 kPa grid** (silent, then a swing of 0.85-1.35 x the breath one step up): the HB's "direct" didn't carry, again. **What did carry, on C3: the note is held** (the bare C3 has it for one 0.1 kPa step, entered through the octave at +75 c, then no clean regime; the padded C3 holds it cleanly over its first 0.1-0.2 kPa). **C3 with the damped lip is the first sourced pp on the deep reed that is the right note, at a pp's level (-13 dB re its louder self; the target -11..-17), without the reed shutting, and within 4 dB of TinySOL's pp up to 2 kHz**; above 2 kHz it is +11..+13 dB (the seal: +21..+31). Its window is narrow (0.1-0.2 kPa before the octave with the smaller damping) and it is 30-43 c sharp. E2 is not a pp (beating, loud, bright).
- why: the layer removes the reed's 2 kHz resonance and stiffens it for the octave's and twelfth's motion more than for the note's (B-197), which reorders what starts; the branch itself still folds.
- retry only if: n/a; next the same with the lip nearer the tip (B-203, B-204) and a bisection (B-178's tool) for the fold's width.
- invalidated later?: no
- links: [reports/woodwind/bassoon/lip_follow/onset.json](../../../reports/woodwind/bassoon/lip_follow/onset.json) (keys `C3:c6e4`, `C3:c1.4e5`, `C3:bare`, `E2:c1.4e5`); clips `lip_follow/onset/C3/c1.4e5_1.20kPa.wav`, `c6e4_1.10kPa.wav`; B-178; B-191; B-197; B-198

### B-202 The same on C2, G2, D3, and the control that was missing all along: the embouchure's tightness moves the bare reed's top by 4-13 dB
- date: 2026-12-11   instrument: bassoon
- hypothesis: B-200's gain on C3 holds on the other notes at a tighter embouchure.
- family: embouchure (FAMILIES 9); lip damping, lip mass, lip tissue (FAMILIES 1)
- depth: shell reed (substeps 2), played closed loop, radiated abeam
- method: `bassoon_lip_follow.py onset --tongue --dur 1.5 --lo 3 --hi 5 --n 3` on C2 (`bare_F2 bare_F3 c1.4e5_F2 c1.4e5_F3`), G2 (`_F4`, `_F4.7`), D3 (`_F3`, `_F4`); the pad 6-14 mm. Bands minus TinySOL's ff, 2-4 / 4-8 / 8-16 kHz. The standard ff embouchures (Grothe's artificial-mouth forces, `bassoon_b3.lip_force_n`): C2 0.17 N, E2 0.58 N, G2 3.29 N, C3 1.99 N, D3 1.85 N.
- result:
  - **C2** (standard ff: +0.9 / +22.2 / +14.2). Bare, 2 N: 4 kPa (+17 c) -3.2 / +15.7 / +7.2; 5 kPa (+31 c) -1.7 / +14.5 / +6.7. Bare, 3 N: 3 kPa (+21 c) **-6.3 / +9.0 / +5.7**; 4 kPa (+40 c) -4.6 / +13.0 / +7.0; 5 kPa (+53 c) -0.5 / +14.5 / +8.2. c 1.4e5, 2 N, 3 kPa (-3 c): +4.0 / +17.9 / +8.0; 3 N, 3 kPa (+16 c): -3.7 / +10.6 / -1.0. Whole notes: bare 5 of 6, padded 2 of 6.
  - **G2** (standard ff plays the octave: +5.7 / +12.3 / +10.3). Bare, 4 N, 5 kPa (-15 c): 0.0 / +4.0 / +3.5; **bare, 4.7 N, 4 kPa (-3 c): +2.9 / +1.4 / +1.3** (its 0.5-1 kHz band 9 dB under TinySOL's). Padded: the octave on all six (one shut).
  - **D3** (standard ff, -85 c: +16.8 / +17.2 / +16.2). Bare, 3 N, 3 / 4 kPa (-62 / -45 c): +12.4 / +13.1 / +12.9 and +15.9 / +12.7 / +11.2; 4 N, 5 kPa (-74 c): +11.8 / +10.1 / +10.0. c 1.4e5, 4 N, 4 / 5 kPa (-35 / -15 c): +15.8 / +8.6 / +10.6 and **+13.6 / +6.5 / +9.8**; 3 N, 4 / 5 kPa (-85 / -58 c): +16.3 / +10.2 / +12.5 and +16.3 / +9.7 / +13.9. Three runs called "note" at -105..-118 c have lost their 0.5-1 kHz band (-41..-66 dB): another state, left out.
  - With E2 (B-198: bare at 4.24 N +14.5..+19.2 at 4-8 kHz against +25.8 at 0.58 N) and C3 (B-200: bare at 3 N +12.2 against +17.3 at 1.99 N): **on every note the bare reed's 4-8 kHz excess falls 4-13 dB as the lip's force rises from Grothe's ff value to 3-4.7 N**, and the level with it (C2 -9.5 dB at 2 N -> -13.0 at 3 N).
- verdict: verified (a control): **the top's hunt (B-186 to B-194) measured every ff at Grothe's artificial-mouth lip forces, which are very loose on the low notes (0.17-0.58 N); the excess it chased is 4-13 dB smaller at a firmer lip, and G2's reads +1.4 dB at 4.7 N, but the describer calls that G2 a run of squeaks and the firm-lip D3 "in-between" (`sound_describe.py lip_follow/listen/<note>`): the bare reed at a firm lip is darker but not a clean note on those two.** At a firm lip the pad at 6-14 mm adds little on C2 and nothing on G2 (it loses the note), 3-4 dB on D3, ~7-10 dB on C3. Like for like matters: a softer, tighter note is a darker note.
- why: a firmer lip closes the slit's rest opening and shortens the blade's travel (the pad's travel 183 um at C2's ff, 42 um at 3 N): a smaller pulse with slower edges.
- retry only if: n/a
- invalidated later?: no
- links: [reports/woodwind/bassoon/lip_follow/onset.json](../../../reports/woodwind/bassoon/lip_follow/onset.json) (keys `C2:*`, `G2:*`, `D3:*`); B-191; B-198; B-200

### B-203 Where the damped lip sits: 3 mm nearer the tip, every note's top above 4 kHz lands within +8 dB of TinySOL's ff, in tune
- date: 2026-12-11   instrument: bassoon
- hypothesis: B-197's small signal has the tip ahead of the pad swinging as a short cantilever (the response above 3 kHz larger than the bare reed's): the free tip makes the top. A lip nearer the tip leaves less of it free. (Players' lore: less reed in the mouth is darker and softer.)
- family: lip damping, lip mass, lip tissue (FAMILIES 1); embouchure: place (FAMILIES 9)
- depth: shell reed (substeps 2), small signal; then played closed loop, radiated abeam
- method: `bassoon_lip_follow.py linear --note E2 --dyn ff --variants pad0-8_c1e5 ... pad9-17_c1e5` (`lip_follow/linear_E2_ff.json`); `onset --tongue --dur 1.5` with `pad<a>-<b>_c1.4e5_F<n>` (the viscous layer from a to b mm behind the tip on both blades, 8 mm long as before; the static lip, Grothe's cylinder at 10.75 mm, is not moved: only the damping's place changes): E2 pads 0-8, 1.5-9.5, 3-11, 4.5-12.5 (and 6-14 from B-200, 2-14 a 12 mm lip) at 3 N; C3 pads 1.5-9.5, 3-11, 4.5-12.5 at 4 N; C2, G2, D3 the pad 3-11 at two forces. Bands minus TinySOL's ff, 1.4-2 / 2-4 / 4-8 / 8-16 kHz; level in the runs' own dB.
- result:
  - **Small signal** (c 1e5; the response at 1 kHz / 4 kHz re the bare reed's static): pad 9-17 mm -2.7 / -15.7 dB; 6-14 -8.3 / -10.0; 4.5-12.5 -11.6 / -8.2; 3-11 -15.0 / -11.9; 1.5-9.5 -21.4 / -21.2; 0-8 -34.1 / -37.2 (bare +2.7 / -20.5). The nearer the tip, the stiffer the reed for anything fast (3-11 mm: 5.6 x); only from ~1.5 mm does the response above 4 kHz fall under the bare reed's.
  - **E2 played, 3 N** (bare at its standard ff: +6.0 / +6.9 / +25.8 / +16.3):
    - 6-14 mm, 4 kPa (+5 c, level -11.0): +2.6 / +4.9 / +15.8 / +8.4
    - 4.5-12.5 mm, 3.5 kPa (+3 c, -14.5): +3.6 / +4.9 / +15.4 / +0.2
    - **3-11 mm, 4 kPa (-3 c, -15.0): -2.9 / -1.0 / +7.9 / +3.4**; 3 kPa (-30 c): -2.9 / -2.7 / +8.4 / +5.7
    - 1.5-9.5 mm, 3.5 kPa (-63 c, -19.8): -14.4 / -10.4 / -0.1 / +2.5; against TinySOL's **pp** it is +2.3 / +7.8 / +7.6 / +9.3 (the seal's E2 pp, B-191: +19.0 / +22.2 / +33.2 / +41.8)
    - 0-8 mm: silent at 3.5 and 4.5 kPa. A 12 mm lip (2-14 mm), 4 kPa (-24 c): -10.3 / -9.4 / +10.3 / +6.2. The smaller damping (c 6e4) at 3-11 mm: no whole note at 3.5 / 4.5 kPa.
  - **C3 played, 4 N** (bare standard ff: +2.7 / +15.8 / +17.3 / +11.8):
    - 6-14 mm at 3 N, 4 kPa (-2 c, -16.5): -2.9 / +10.2 / +5.0 / -2.6
    - 4.5-12.5 mm, 3 kPa (-5 c, -20.4): -9.9 / +1.7 / +1.1 / -10.2
    - **3-11 mm, 4 kPa (-7 c, -21.1): -14.4 / -0.5 / -0.1 / -6.3**; at 4.5 N, 3 / 4 kPa (-13 / +19 c): -18.9 / +0.1 / -0.2 / -5.5 and -13.9 / +2.2 / +1.7 / -2.8
    - 1.5-9.5 mm, 4 kPa (-51 c, -24.4): -19.5 / -2.5 / -7.1 / -6.9
    - c 6e4 at 3-11 mm, 3 / 4 kPa (-3 / +12 c): -8.5 / +4.1 / +1.1 / -2.9 and -5.0 / +7.8 / +1.2 / -1.4
  - **The pad 3-11 mm on the others:** C2, 3 N, 3 kPa (-6 c, -18.5): -4.6 / -8.8 / **+2.9** / -4.2 (bare standard ff +22.2 at 4-8 kHz; bare at 3 N +9.0); G2, 4.7 N, 4 kPa (-15 c, -19.7): -6.3 / -5.8 / **+0.8** / -10.8 (its 0.5-1 kHz 16 dB under TinySOL's); D3, 4 N, 5 kPa (-36 c): +0.8 / +6.7 / **+1.2** / +0.5; D3, 5 N, 4 kPa (-10 c, -23.4): -10.0 / +3.3 / **+1.7** / -8.0.
  - The describer on the picked clips (`sound_describe.py reports/woodwind/bassoon/lip_follow/listen/<note> --midi <n>`; it calls every C2 / E2 clip "below", TinySOL's too, so it can't judge those two): the damped lip's G2, C3 and D3 are "note" (C3 speaking in 0.03-0.10 s; G2 at 3 mm late, 0.31 s; D3 at 3 mm, 5 N a warble for 0.44 s first), where the old ff's C3 squeaks for 0.34 s and the bare firm-lip C3 starts on its octave. E2 at 6 mm holds the octave for 0.34 s inside the note.
  - The mids go with it: at 3-11 mm the 1-1.4 kHz band is +1.7 (E2), -1.1 (C2), -7.8 (C3), -10.2 (G2), -3.5..-8.7 dB (D3) from TinySOL's ff, and these notes are 5-13 dB softer than the bare reed's loud ones (-9..-11 dB).
- verdict: verified in the model, unheard: **the lip's damping near the tip is the first physical lever that takes the top above 4 kHz to the players' on all five notes: 4-8 kHz +2.9 (C2), +7.9 (E2), +0.8 (G2), -0.1 (C3), +1.2..+1.7 dB (D3) from TinySOL's ff, each within 15 c (D3 -10 or -36 c), from +12..+26 dB.** The lip's place is a smooth control: from 6 mm to 1.5 mm behind the tip E2's 4-8 kHz excess goes +16, +15, +8, 0 dB and the note softens and darkens from an ff's spectrum to near a pp's; at the tip it is silent. **What it is not yet:** these are soft-to-medium notes (the 1-2 kHz formant under TinySOL's ff on C3, G2, D3), from one run each, on Gazengel's clarinet-lip values spread over a guessed pad; the loud end (the top with the lip far back and the mids of an ff) and the dynamic range are untested, and the ear hasn't heard any of it.
- why: the top is made by the blade's free tip snapping shut (B-183's area edge); a lossy lip close to it holds the blade just behind the edge, so the tip closes at the pace the lip lets the blade move; the user's picture ("always touching it and damping it throughout it's entire motion") with the place as the control.
- retry only if: n/a. Next: the ear on `lip_follow/listen/`; a dynamic ladder (place, force, breath) against TinySOL's pp-ff range; the static lip moved with the pad; a sourced pad (a bassoonist's lip on the blade: none found yet).
- the user (2026-12-11, on B-195 to B-204; no per-file verdict on the clips recorded): "this is extremely promising, definitely the best result yet". The order: "If we could get more notes sounding and even try to figure out how to get the proper ff formant back, that would be amazing" ([BASSOON_LIP_HANDOFF.md](../BASSOON_LIP_HANDOFF.md)).
- invalidated later?: no
- links: [reports/woodwind/bassoon/lip_follow/onset.json](../../../reports/woodwind/bassoon/lip_follow/onset.json) (keys `<note>:pad...`); [reports/woodwind/bassoon/lip_follow/linear_E2_ff.json](../../../reports/woodwind/bassoon/lip_follow/linear_E2_ff.json); clips in `reports/woodwind/bassoon/lip_follow/onset/<note>/`, the picks in `lip_follow/listen/`; [scripts/woodwind/bassoon_lip_follow.py](../../../scripts/woodwind/bassoon_lip_follow.py); B-183; B-191; B-197; B-200; B-202

### B-204 The damped lip near the tip at the pp embouchures: five of five tongued pp notes hold, 8-40 dB darker than the seal's above 4 kHz
- date: 2026-12-11   instrument: bassoon
- hypothesis: B-203's lip (3-11 mm behind the tip) at each note's pp lip force and a low breath gives a tongued pp that holds its note, at a pp's level and nearer its tone than the soft seal's (B-181, B-191).
- family: lip damping, lip mass, lip tissue (FAMILIES 1); embouchure (FAMILIES 9); the pp
- depth: shell reed (substeps 2), played closed loop, tongued, 1.5 s, radiated abeam
- method: `bassoon_lip_follow.py onset --note <N> --variants pad3-11_c1.4e5 --tongue --dur 1.5 --n 3` with the note's pp lip force (C2 4.01, E2 4.24, G2 5.10, C3 6.02, D3 5.38 N) and breaths C2 2.4-3.2, E2 2.2-3.0, G2 1.6-2.4, C3 1.3-1.9, D3 1.3-1.9 kPa. Bands minus TinySOL's **pp**, 0.5-1 / 1-1.4 / 1.4-2 / 2-4 / 4-8 / 8-16 kHz; level in the runs' dB.
- result (the lowest breath that speaks):
  - C2 2.4 kPa (+5 c, level -22.1, beats): -1.1 / +5.5 / +4.0 / +4.4 / +14.1 / +1.6; the octave at 2.8 and 3.2 kPa.
  - E2 2.2 kPa (-9 c, -20.7, beats): -4.4 / +4.7 / +9.1 / +13.6 / +17.9 / +12.1; the note also at 2.6 and 3.0 kPa (+3, +9 c).
  - G2 2.0 kPa (-11 c, -21.2, open_min 0.03): -12.8 / +1.2 / +2.9 / +14.6 / +22.2 / +2.5; the note also at 2.4 kPa; silent at 1.6.
  - **C3 1.6 kPa (+2 c, -31.9, the reed doesn't shut, open_min 0.09): -1.1 / -9.0 / +0.7 / +13.2 / +9.6 / -0.4**; the note also at 1.9 kPa (+21 c); silent at 1.3.
  - D3 1.9 kPa (-86 c, -26.2, open_min 0.05): -7.2 / -15.1 / +2.1 / +13.0 / +10.6 / +3.4; silent at 1.3 and 1.6.
  - Against the seal's pp (B-191; 1.4-2 / 2-4 / 4-8 / 8-16 kHz over TinySOL's pp: C2 +8.1 / +9.0 / +21.9 / +26.7; E2 +19.0 / +22.2 / +33.2 / +41.8; G2 +2.7 / +11.7 / +30.5 / +40.1; C3 +16.1 / +21.5 / +29.1 / +31.4; D3 +15.2 / +10.0 / +21.1 / +33.2): 4-8 kHz 8-20 dB lower, 8-16 kHz 25-38 dB lower, with no magic leak.
  - Levels against the same notes played louder: re the bare reed's loud notes (B-200, B-202: C2 -9.5, E2 -9.3, G2 -10.5, C3 -15.2, D3 -11.2) -12.6, -11.4, -10.7, -16.7, -15.0 dB; re the damped lip's in-tune notes of B-203 (-18.5, -15.0, -19.7, -21.1, -23.4) only -3.6, -5.7, -1.5, -10.8, -2.8 dB.
- verdict: verified in part, in the model, unheard: **every one of the five holds its note from a tongued start at its pp embouchure (the bare reed 1 of 5, B-199; the seal 4 of 5), four within 11 c**, with the bands within ~5 dB of TinySOL's pp to 2 kHz on C2 (on C3 too, but for its 1-1.4 kHz band at -9 dB) and the top above 8 kHz on it (E2 excepted). **Still open: 2-8 kHz stays +4..+22 dB over TinySOL's pp, mostly +10..+22** (where a real pp is mostly noise, B-189), E2 is bright throughout, D3 is -86 c, and the range from these to the damped lip's own louder notes is short (2-11 dB): the loud end with a damped lip is not built.
- why: as B-203; at a pp's force and breath the held blade's tip moves less still (the pad's travel 17-53 um).
- retry only if: n/a. Next: a dynamic ladder per note (the lip's place and force and the breath together) scored on level and bands at both ends.
- invalidated later?: no
- links: [reports/woodwind/bassoon/lip_follow/onset.json](../../../reports/woodwind/bassoon/lip_follow/onset.json) (keys `<note>:pad3-11_c1.4e5`); `reports/woodwind/bassoon/lip_follow/listen/<note>/6_damped_lip_3mm_soft.wav`; B-181; B-189; B-191; B-199; B-203

### B-205 The lip tool's gaps closed: a reference for any note, several notes a call, the tuned tube, the listening set as a command
- date: 2026-12-11   instrument: bassoon
- hypothesis: none (tooling, [BASSOON_LIP_HANDOFF.md](../BASSOON_LIP_HANDOFF.md) step 0): the damped lip could only be measured on five notes, one note a call, on main's tube, and its listening set was made by hand.
- family: measures; lip damping, lip mass, lip tissue (FAMILIES 1)
- depth: measure-tool
- method: `scripts/woodwind/bassoon_lip_follow.py` (the wrapper `TissueReed` untouched; `check` after the edits) and one new case in `scripts/woodwind/bassoon_onset_bisect.py run_one`:
  - `tinysol_ref(note, dyn)`: TinySOL's note for any note, 2 s from its onset at -20 LUFS in `lip_follow/refs/<note>/` (`bassoon_reed_dyn_listen._tinysol`, the as-recorded file or the retuned one), measured by `bassoon_seal_vs_sphere.clip_bands`, as the first five were;
  - `onset --notes ... --breaths ...`: every note x variant x breath in one pool, a line a run as it lands, `onset.json` merged under a lock file every 14 runs; `Fx<k>` in a variant's name sets the lip's force to k x the note's pp force (Grothe's paired, to 0.01 N); every sounding run is screened by `tutti.woodwind.describe`;
  - `--tube tuned`: the tuned instrument's passive side (`config/woodwind/bassoon_tuned.json`: its tube, key map, fingerings and covers, its reed seat's Veq, the closed chimneys it was fitted with), the reed and embouchure the caller's; keys `<note>@tuned:<variant>`, clips in `onset/<note>_tuned/`;
  - `table`, `summary` (per note the grid, the pick and its bare control at the same lip force and breath), `harmonics` (a clip's harmonics one by one against a reference clip), `listen --picks FILE --out NAME` (ours without their first 60 ms, a 20 ms fade-in, -20 LUFS; TinySOL untouched; each clip screened);
  - `onset --points NOTE:VARIANT:KPA ...` (single runs in place of the product) and `--controls` (each padded run's bare control at the same lip force and breath, unless stored); `map` (a note's whole notes ranked on the loud end's target: the mids within 4 dB, the top no more than +6 dB, 15 c, 6 dB over its pp);
  - the wrapper's speed, the physics untouched: the pad's log every 8th step (`LOG_EVERY`; the pad's travel and force are statistics over the sustain) and SciPy's LU without its input validation (`check_finite=False`).
- result:
  - The speed edits: the same 0.4 s run 333 s -> 182 s on a loaded machine (1.83 x), the radiated audio identical sample for sample (max |diff| 0.0). The profile before them: the pad's log 37 % of a run, the reed's step 56 % (a sixth of it SciPy's input validation), the tube's own loop 6 %. After them a round of 14 runs on cached builds takes ~4.7 min.
  - `check`: the dense step with no pad against the engine's over 6000 steps, max |diff| 6.67e-13.
  - The new reference reproduces the five stored ones (`onset.json` `_tinysol`, C2 E2 G2 C3 D3, pp and ff) to 0.0 dB in every band; all 28 notes B♭1-C#4 have a pp and an ff reference.
  - C3 `pad3-11_c1.4e5_F4` at 4 kPa re-run through the reworked `onset`: -7 c, level -21.1 dB, the bands as stored (B-203's adopted point, reproduced).
  - The tuned case on D3 (`pad3-11_c1.4e5_F5`, 4 kPa): +50 c, where main's tube gives -10 c at the same embouchure.
  - Run times re-measured: a round of 14 runs takes ~12 min when each needs a new reed build (every lip force is a build), ~4 min a run alone on a cached build.
  - A caution for the band measure, from `harmonics` on C3: TinySOL's ff has h1 and h2 at -27 / -17 dB re its partials under 500 Hz (its low end is h3), ours -4 / -5 dB in every variant, the bare reed's too. "re < 500 Hz" compares our h1-h3 with their h3.
- verdict: verified (tools). The per-note references are single notes of one player: neighbouring notes' bands differ by up to 16 dB (1-1.4 kHz: D3 -4.1, D#3 -20.3, E3 -20.5, F3 +0.6 dB re < 500 Hz at ff), so a single note's gap to TinySOL carries that scatter.
- why: n/a
- retry only if: n/a
- invalidated later?: no
- links: [scripts/woodwind/bassoon_lip_follow.py](../../../scripts/woodwind/bassoon_lip_follow.py); [scripts/woodwind/bassoon_onset_bisect.py](../../../scripts/woodwind/bassoon_onset_bisect.py); `reports/woodwind/bassoon/lip_follow/refs/`; B-164; B-170; B-203

### B-206 The damped lip over B♭1-F3, a first grid on main's tube: 19 of 20 notes play, 7 in tune, every top within +10 dB of TinySOL's ff
- date: 2026-12-11   instrument: bassoon
- hypothesis: B-203's lip (the pad 3-11 mm behind the tip, Gazengel's 1.4e5 Pa s/m) plays every note of the low range, not only the five it was found on, with the top above 4 kHz down ([BASSOON_LIP_HANDOFF.md](../BASSOON_LIP_HANDOFF.md) step 1).
- family: lip damping, lip mass, lip tissue (FAMILIES 1); embouchure (FAMILIES 9); the range
- depth: shell reed (substeps 2), played closed loop, tongued, 1.5 s, radiated abeam; one run a point
- method: `bassoon_lip_follow.py onset --notes A#1 ... F3 --variants pad3-11_c1.4e5_Fx0.7 pad3-11_c1.4e5_Fx0.8 pad3-11_c1.4e5_Fx0.9 --breaths 3 4 --dur 1.5 --tongue` (the lip's force 0.7 / 0.8 / 0.9 of each note's pp force, Grothe's paired: where the five notes' in-tune points sat, B-203), then the same with `bare_Fx...` (no pad, the same lip force and breath: the control). 240 runs. `summary --like pad3-11_c1.4e5_Fx` picks per note the whole note nearest in tune. Bands: the sustain's partials re those under 500 Hz, ours minus TinySOL's ff, 1-1.4 / 1.4-2 / 2-4 / 4-8 kHz; level in the runs' dB.
- result (the pick per note: lip N, kPa, cents, level; the four bands; the bare control):
  - A#1 2.84 N, 4 kPa, -35 c, -20.2: -5.6 / -8.3 / -3.4 / -2.0; bare: the note +30 c, -14.6 dB, 4-8 kHz +16.3.
  - B1 3.24, 3, -20, -23.0: -1.5 / -3.3 / -2.3 / -9.4; bare +31 c, -13.5, +11.8. The octave at 4 kPa.
  - C2 3.21, 3, -1, -19.0: -1.4 / -5.9 / -8.2 / +3.5; bare +28 c, -13.4, +10.6. The octave at 4 kPa.
  - C#2 3.43, 3, -25, -20.7: +0.1 / -12.5 / -10.3 / +4.5; bare +16 c, -14.2, +18.0. The octave at 4 kPa.
  - D2 2.58, 4, +1, -15.9: +0.6 / -2.5 / -6.2 / +6.3; bare +20 c, -11.2, +24.7.
  - D#2 2.83, 4, -24, -16.9: -8.1 / +0.6 / +3.1 / +4.1; bare +10 c, -10.1, +20.3.
  - E2 3.82, 3, +1, -18.0: -0.5 / -1.8 / -3.6 / +9.6; bare: two octaves up.
  - F2 3.37, 4, -18, -14.6: -4.5 / -3.6 / -0.5 / +0.5; bare: the twelfth.
  - F#2 4.60, 4, -30, -22.0: -5.8 / -17.4 / -7.5 / -3.5; bare: two octaves up.
  - G2 4.09, 3, -17, -16.5: -8.0 / -2.5 / -4.5 / -0.3; bare: the octave.
  - G#2 4.81, 4, -30, -22.4: -10.8 / -11.5 / -12.7 / -5.2 (a 0.33 s squeak at the start); bare: two octaves up.
  - A2: no note (the nearest state 130-147 c flat with its 1-1.4 kHz band 73 dB down, or the octave); bare: the octave. One of the tube's stuck notes (B-208).
  - A#2 4.83, 3, +1, -21.8: -4.4 / -9.2 / -5.3 / +2.2; bare: the octave.
  - B2 4.35, 3, -6, -20.0: -14.5 / -17.6 / -2.8 / -4.9; bare: the octave.
  - C3 4.21, 4, +5, -22.2: -7.7 / -12.7 / -0.2 / -0.6; bare: the octave.
  - C#3 4.36, 4, -32, -20.2: -14.9 / -16.1 / -10.9 / -3.6; bare: the octave.
  - D3 4.85, 4, -19, -21.9: -5.4 / -3.5 / +3.8 / +3.4 (a 0.28 s squeak at the start); bare: the note -64 c, -15.7, +4.2.
  - D#3 4.78, 4, -17, -20.5: -2.4 / -19.7 / -5.5 / -3.9; bare +30 c, -15.1, -7.4.
  - E3 4.96, 4, -55, -17.6: -11.3 / -19.1 / -8.9 / -6.8; bare -28 c, -14.7, -7.6.
  - F3 4.71, 3, +11, -21.3: -11.9 / -4.9 / -9.2 / -4.7; bare +84 c, -18.8, +1.7.
  - The pitch against the lip's force: A#1 doesn't move (-39 / -36 / -35 c at 0.7 / 0.8 / 0.9, 4 kPa); C#3, D3, D#3, E3 rise 28-39 c per 0.1 of the force's share and are still flat at 0.9 (the trims, B-207).
  - The describer reads the picks from G2 up as the note; everything under G2 as "below", as it reads TinySOL's own notes there.
- verdict: verified in part, in the model, one run each, unheard. **19 of 20 notes hold a whole note from a tongued start with the damped lip, A2 excepted; 7 within 15 c (C2, D2, E2, A#2, B2, C3, F3), 11 more 17-35 c flat, E3 -55 c.** Every pick's 4-8 kHz is -9..+10 dB re TinySOL's ff (17 of 19 at +5 or under). **What the pad does differs by register:** on A#1-D#2 the bare reed plays the same note 10-31 c sharp, 5-10 dB louder, with 4-8 kHz at +11..+25 dB, and the pad takes 7-21 dB off it; on E2-C#3 the bare reed at the same lip and breath doesn't play the note at all (the octave, the twelfth or two octaves up), so the pad is what holds the note; on D3-F3 the bare reed at these firm lips already has the top down (-8..+4 dB) and the pad changes it by under 7 dB either way. The mids are low on most picks (1-1.4 kHz to -15 dB, 1.4-2 kHz to -20 dB; within 6 dB on B1, C2, D2, E2, F2, D3): these are medium notes, as B-203's.
- why: as B-203 (the pad holds the blade's tip through the fast part of the closing; the slow opening under the lip is unchanged).
- retry only if: n/a. Next: the flat notes' trims (B-207), the stuck notes on the tuned tube (B-208), F#3-C#4 (B-209).
- invalidated later?: no
- links: [reports/woodwind/bassoon/lip_follow/onset.json](../../../reports/woodwind/bassoon/lip_follow/onset.json) (keys `<note>:pad3-11_c1.4e5_Fx<k>`, `<note>:bare_Fx<k>`); `reports/woodwind/bassoon/lip_follow/logs/s1_range_damped.log`, `s1_range_bare.log`; clips in `lip_follow/onset/<note>/`; B-203; B-205

### B-207 The flat notes trimmed by the lip's force: only F2 and D#3 come into tune; a firmer lip gives the octave (low notes) or silence (D3-E3)
- date: 2026-12-11   instrument: bassoon
- hypothesis: B-206's 12 flat notes come within 15 c with a firmer damped lip (the pitch rose 28-39 c per 0.1 of the force's share on C#3-E3), as the five notes of B-203 did.
- family: embouchure (FAMILIES 9); lip damping, lip mass, lip tissue (FAMILIES 1); the range
- depth: shell reed (substeps 2), played closed loop, tongued, 1.5 s, radiated abeam; one run a point
- method: `bassoon_lip_follow.py onset --points NOTE:pad3-11_c1.4e5_Fx<k>:<kPa> ...`, 42 points on main's tube: the lip at 0.85-1.1 of the note's pp force (0.6-0.7 on B1), the breath 2.5-5 kPa around B-206's picks.
- result:
  - **F2**: Fx1.0 (4.22 N), 3 kPa: -12 c, level -17.6; 1-1.4 / 1.4-2 / 2-4 / 4-8 kHz -8.2 / -6.4 / -3.2 / +0.9; also Fx0.9 at 3.5 kPa, -14 c.
  - **D#3**: Fx0.95 (5.05 N), 4 kPa: +3 c, -22.6; -12.6 / -18.5 / -5.3 / -9.3; a 0.38 s squeak at the start. Silent at Fx1.0.
  - D#2: Fx1.0, 3 kPa -18 c (from -24); F#2: Fx1.0, 3 kPa -26 c (from -30); G#2: Fx1.0, 3 kPa -29 c (from -30): the pitch barely moves with the force.
  - G2: Fx0.85 -25 / -26 c at 3 / 4 kPa (Fx0.8: -17 / -18 c): not monotonic.
  - A#1: the octave at Fx1.0 and 1.1; the note and the octave mixed at Fx0.9, 5 kPa. B1: the octave at 3.5 kPa, decaying at Fx0.6. C#2: the octave at every point (Fx0.9-1.1, 3-3.5 kPa).
  - C#3: Fx1.0, 4 kPa reaches -8 c only after 0.6 s of warble (not a whole note); silent at Fx1.05 and at 4.5 kPa. D3: silent at Fx0.95 and 1.0. E3: silent at all five points (Fx0.9-1.1, 4-5 kPa).
  - The pad's damping as the trim (`pad3-11_c6.1e4_Fx<k>`, Gazengel's lower value, at the flat notes' picks, 14 points): D3 -14 c (from -19; a clean start), C#3 -20 c (from -32), E3 -50 c (from -55), G#2 -6 c but decaying; the octave on A#1, B1, C#2, F#2, G2, the note and the octave mixed on D#2, A2 -123 c. The weaker pad lets the octave back in.
- verdict: falsified for 10 of 12: neither the lip's force nor the pad's damping is a general trim under the damped lip. The force's window is narrow: a little firmer than the flat note is the octave on A#1-C#2 and the reed held shut on C#3-E3. In tune now on main's tube: 10 of 20 (C2, D2, E2, F2, A#2, B2, C3, D3 with the weaker pad, D#3, F3); 17-35 c flat: A#1, B1, C#2, D#2, F#2, G2, G#2, C#3; E3 -50 c; A2 no note.
- why: the pad itself flattens. Where the bare reed plays the same note at the same lip and breath (B-206), the padded one is 27-73 c lower on 8 of 9 notes (A#1 65, B1 51, C#2 41, D#2 34, D#3 47, E3 27, F3 73; D3 the exception, 45 c higher): a damped reed lags the pressure. Main's tube was fitted to Petersen 2021's measured impedances, not to a damped reed's played pitch.
- retry only if: a different trim: the tuned tube (B-208), or the tube refitted to the damped lip's played pitch (B-209: the flat notes sit on flat peaks).
- invalidated later?: no
- links: [reports/woodwind/bassoon/lip_follow/onset.json](../../../reports/woodwind/bassoon/lip_follow/onset.json); `reports/woodwind/bassoon/lip_follow/logs/s1_trim.log`, `s1_damping_trim.log`; B-203; B-206

### B-208 The damped lip on the tuned tube, B♭1-F3: 20 of 20 play, 11 in tune; A2 is 86 c flat on both tubes
- date: 2026-12-11   instrument: bassoon
- hypothesis: the tube's stuck notes (A2, A#2, D3, D#3, F3) and B-207's flat ones play in tune with the damped lip on the tube fitted to played pitch (`config/woodwind/bassoon_tuned.json`, fitted with the bare deep reed at ff, B-164 to B-170).
- family: the tube; embouchure (FAMILIES 9); lip damping, lip mass, lip tissue (FAMILIES 1); the range
- depth: shell reed (substeps 2), played closed loop, tongued, 1.5 s, radiated abeam; one run a point
- method: `bassoon_lip_follow.py onset --tube tuned` (its tube, key map, fingerings, covers, Veq 1.74 cm^3 and closed chimneys; the reed and lip ours): the stuck five at Fx0.6 / 0.75 / 0.9, the other 15 at Fx0.7 / 0.8 / 0.9, 3 and 4 kPa, `pad3-11_c1.4e5`. 120 runs. `summary --tube tuned`. Bands as B-206.
- result (the pick: lip N, kPa, cents, level; 1-1.4 / 1.4-2 / 2-4 / 4-8 kHz minus TinySOL's ff):
  - in tune (11): C2 3.61, 3, +3 c, -21.3: -4.3 / -10.7 / -16.7 / -3.1 · D2 2.95, 4, +0, -15.4: -3.7 / -8.9 / -14.5 / -0.2 · E2 2.97, 4, -1, -14.3: +2.4 / -0.8 / -7.3 / +2.5 · F#2 4.60, 3, -12, -20.5: -3.1 / -14.8 / -13.6 / -7.9 · G2 3.58, 3, +7, -15.8: -9.9 / -1.5 / -11.2 / -5.0 · A#2 4.53, 3, +13, -19.6: -1.6 / -3.3 / -12.2 / +0.3 · B2 4.35, 3, +2, -20.9: -15.0 / -15.9 / -11.3 / -8.7 · C3 4.82, 4, +11, -26.1: -14.6 / -24.9 / -8.4 / -10.5 · C#3 4.36, 4, +6, -21.1: -17.9 / -21.1 / -24.5 / -8.5 · D3 4.85, 3, -4, -22.1: -2.5 / -7.0 / -1.2 / -0.2 (a clean start) · D#3 4.78, 4, +7, -18.8: -9.0 / -17.7 / -15.9 / -11.8 (0.3 s of warble first).
  - close: F2 -16 c, E3 -20 c, C#2 -22 c, D#2 -25 c, A#1 -26 c.
  - off: B1 -37 c (the octave at every firmer or louder point), F3 +36 c (-76 c at 3 kPa and +36 c at 4 kPa on the same lip: in tune lies between), G#2 -45 c, **A2 -86 c at best** (-130 c on main's tube).
  - The describer reads G2-F3 as the note (F3 "in-between"), the notes under G2 as "below" (as TinySOL's).
- verdict: verified in part, in the model, one run each, unheard. Every note plays a whole note; 11 of 20 within 15 c (10 on main's tube, B-207), and they are different notes: D3, D#3, A#2, C#3, G2, F#2 came in, F2 and F3 went out. Across the two tubes 15 of 20 have an in-tune point; A#1, B1, C#2, D#2 (17-35 c flat on both), G#2 and A2 have none. With the chimneys on the 2-4 kHz band sits 7-25 dB under TinySOL's ff on most notes (the chimneys took 5.5 dB off 2-4 kHz with the bare reed, B-155 to B-161; here with the pad as well): the tuned tube's medium notes are duller than main's.
- why: B-209: the damped lip plays a few cents under its tube peak on A#1 and B1 and 20-70 c under it from A#2 up, by nearly the same amount on both tubes; the notes off pitch are the ones whose peak is off.
- retry only if: n/a. Next: the tube refitted to the damped lip (B-209's check says the loop should converge).
- invalidated later?: no
- links: [reports/woodwind/bassoon/lip_follow/onset.json](../../../reports/woodwind/bassoon/lip_follow/onset.json) (keys `<note>@tuned:pad3-11_c1.4e5_Fx<k>`); `reports/woodwind/bassoon/lip_follow/logs/s1_stuck_tuned.log`, `s1_low_tuned.log`; clips in `lip_follow/onset/<note>_tuned/`; B-164; B-170; B-206; B-207

### B-209 The damped lip's pull barely changes from tube to tube (median 4 c over 68 pairs; the bare reed's moved 40 c): the maker's loop should converge with it
- date: 2026-12-11   instrument: bassoon
- hypothesis: the tube's fit to played pitch oscillated because the bare deep reed's pull (played pitch minus the tube's passive peak) moved +-40 c from tube to tube (B-164, tuning/README.md T2); the damped lip's medium notes barely shut, so their pitch follows the nearest peak and the pull stays put.
- family: the tube; measures; lip damping, lip mass, lip tissue (FAMILIES 1)
- depth: measure-tool (reads B-206 to B-208's runs; plays nothing)
- method: `scripts/woodwind/bassoon_lip_pull.py --save`: each note's passive peak at the reed's tip on each tube as the runs play it (`bassoon_tune.impedance`: main's with Grothe's Veq 1.9 cm^3 and the chimneys off, the tuned one's with its 1.74 cm^3 and the chimneys on; the pumping volumes of tuning/pumps.json), the pull of every whole note within 150 c, and its change between the tubes for the same note, lip force and breath (`pad3-11_c1.4e5_Fx<k>`).
- result:
  - **68 pairs over 20 notes: the pull's change mean -2.4 c, std 7.9 c, median |change| 3.8 c**; under 8 c on A#1-G#2 (but F#2 once +13), -4..-17 c on C3, C#3, D3, D#3, E3, F3 (-20 once); one outlier, B2 -36 c at Fx0.9, 3 kPa.
  - The pull itself (main's tube): -1..-9 c on A#1 and B1, -25 c on C2, -21..-73 c on A#2-F3, and it moves with the embouchure (D3 Fx0.9: -56 c at 3 kPa, -21 c at 4 kPa).
  - The notes off pitch sit on peaks that are off: A#1's peak -34 c (main) / -32 c (tuned), played -35..-39 / -26..-36 c; A2's peak -104 / -60 c, played -130 / -86 c.
- verdict: verified (a check on stored runs, two tubes). The pull is a property of the embouchure, not of the tube, to ~8 c: a fit that moves each note's peak to its nominal less the pull at a fixed embouchure should land where it aims. (Bare reed for comparison: B2's pull -50, -21, -71 c over three tubes.)
- why: a reed that barely shuts drives the tube near one frequency; the hard-beating bare reed's pitch also followed its upper peaks.
- retry only if: n/a. Next: `bassoon_tune.fit_tube` on the damped lip's pulls (the user, 2026-12-11: "yes, let's do that"), a new tube variant behind a switch.
- invalidated later?: no
- links: [scripts/woodwind/bassoon_lip_pull.py](../../../scripts/woodwind/bassoon_lip_pull.py); [reports/woodwind/bassoon/lip_follow/pull.json](../../../reports/woodwind/bassoon/lip_follow/pull.json); [reports/woodwind/bassoon/tuning/README.md](../../../reports/woodwind/bassoon/tuning/README.md) T2; B-164; B-206; B-208

### B-210 The damped lip on F#3-C#4 (the tuned tube): 8 of 8 play, 4 in tune on the first grid
- date: 2026-12-11   instrument: bassoon
- hypothesis: the damped lip plays the notes above F3, which the bare deep reed played only with a per-note embouchure (B-164 / B-165: the ff lips sounded them 9-21 semitones low).
- family: the range; lip damping, lip mass, lip tissue (FAMILIES 1); embouchure (FAMILIES 9)
- depth: shell reed (substeps 2), played closed loop, tongued, 1.5 s, radiated abeam; one run a point
- method: `bassoon_lip_follow.py onset --tube tuned --notes F#3 G3 G#3 A3 A#3 B3 C4 C#4 --variants pad3-11_c1.4e5_Fx0.7 ..._Fx0.8 ..._Fx0.9 --breaths 4 5.5 --dur 1.5 --tongue`: 48 runs (the lip's force a share of each note's pp force, as B-206). Bands as B-206.
- result (the pick: lip N, kPa, cents, level; 1-1.4 / 1.4-2 / 2-4 / 4-8 kHz minus TinySOL's ff):
  - in tune: F#3 3.58, 4, -5 c, -16.0: +0.7 / -12.6 / -4.5 / -7.5 · G#3 4.82, 4, -6, -20.7: -14.5 / -9.1 / -16.2 / -16.5 · C4 4.54, 4, -3, -23.7: -26.3 / -39.8 / -19.1 / -18.0 · C#4 4.74, 4, -8, -23.8: -17.6 / -19.7 / -14.9 / -14.5.
  - between two points: A#3 +16 c at Fx0.8 (-43 c at 0.7); B3 -31 c at Fx0.7, +41 c at 0.8; A3 -47 c at Fx0.8 (-101 c at 0.7, silent at 0.9); G3 +45..+59 c (a note 42 c flat that doesn't hold at Fx0.7, 4 kPa).
  - The describer reads all eight picks as the note. At 5.5 kPa 20 of 24 points are silent (the reed held shut); the pitch rises 60-80 c per 0.1 of the force's share on A3-C#4.
- verdict: verified in part, in the model, one run each, unheard. All eight hold their own note from a tongued start with one rule for the lip (0.7-0.9 of the pp force, 4 kPa), no low mode. Their window is narrow (one force step from flat to silent on A3-C4) and they are dull against TinySOL's ff (C4's 1-2 kHz 26-40 dB down): soft notes.
- why: as B-203; the pad keeps the reed on the note's own peak where the bare reed fell to a lower mode.
- retry only if: n/a. Next: the between-points trims; D4 up was not tried (the bare reed's register doesn't stand there, B-164).
- invalidated later?: no
- links: [reports/woodwind/bassoon/lip_follow/onset.json](../../../reports/woodwind/bassoon/lip_follow/onset.json) (keys `<note>@tuned:pad3-11_c1.4e5_Fx<k>`); `reports/woodwind/bassoon/lip_follow/logs/s1_upper_tuned.log`; B-164; B-165; B-208

### B-211 The loud end, the breath upward under a looser damped lip: D3 meets the ff target on the tuned tube; G2 within 2 dB but flat; C3's 1.4-2 kHz stays 12 dB low
- date: 2026-12-11   instrument: bassoon
- hypothesis: the damped lip's missing mids (1-2 kHz 8-14 dB under TinySOL's ff on C3, G2, D3; B-203) come back with more breath, as B-203's one louder D3 suggested (-36 c at 5 kPa, the mids within 4 dB) ([BASSOON_LIP_HANDOFF.md](../BASSOON_LIP_HANDOFF.md) step 2.1).
- family: lip damping, lip mass, lip tissue (FAMILIES 1); embouchure (FAMILIES 9); breath; the ff
- depth: shell reed (substeps 2), played closed loop, tongued, 1.5 s, radiated abeam; one run a point, each with its bare control (the same lip force and breath, no pad)
- method: `bassoon_lip_follow.py onset --controls --points ...`: `pad3-11_c1.4e5` at 3-4 N (F3, F3.5, F4, Fx0.8) and 4-7 kPa on C3, G2, D3 (main's tube), and D3 on the tuned tube at Fx0.6 / Fx0.75 (3.23 / 4.04 N), 5-7 kPa. 58 runs. `map` ranks a note's whole notes on the target (1-1.4 and 1.4-2 kHz within 4 dB of TinySOL's ff, 2-4 and 4-8 kHz no more than +6 dB, 15 c, 6 dB over the damped lip's pp of B-204); its `shut` column is the share of the period the reed is shut.
- result (cents, level, dB over its pp; 1-1.4 / 1.4-2 / 2-4 / 4-8 kHz minus TinySOL's ff; shut share):
  - **D3, the tuned tube**: Fx0.75, 4 kPa: -12 c, -19.1, +7.1; -1.2 / -1.9 / +4.4 / -3.2; shut 0.05: **all four checks met**. Fx0.6, 6 kPa: +2 c, -16.4, +9.8; -2.3 / -4.1 / +3.6 / -3.4; shut 0.16 (the 1.4-2 kHz band 0.1 dB past the mark). Fx0.6, 5 kPa: -27 c with the bands met. Both start clean (the describer: the note for 1.34-1.40 s). Its bare control at Fx0.6, 6 kPa: -40 c, -10.9 dB, 2-4 / 4-8 / 8-16 kHz +12.3 / +8.9 / +15.8 (the pad: +3.6 / -3.4 / +2.2).
  - D3, main's tube: F4, 5 kPa -36 c with the bands 0.7 dB from the mark (B-203); silent at 6 and 7 kPa, F3.5 at 5 kPa -62 c.
  - **G2, main's tube**: F3, 5 kPa: -33 c, -12.7, +8.5; -5.8 / +3.0 / -1.7 / -2.2; shut 0.12 (1.8 dB from the mark); F3.5, 4 kPa: -33 c, -13.9, +7.3; -5.9 / +1.1 / -3.2 / -0.8. In tune only at the firmer medium lips (Fx0.8, -17 c). Bare at the same points: the octave (the note at F3.5, 6 kPa: -19 c, -8.8 dB, 4-8 kHz +6.1).
  - **C3, main's tube**: F3, 6 kPa: -8 c, -18.2, +13.7; -4.9 / -12.3 / +0.3 / -2.1; shut 0.25. F3.5, 5 kPa: -6 c, -19.6, +12.3; -5.4 / -12.7 / -0.6 / -1.2; shut 0.15. In tune and 12-14 dB over its pp, the top down, 1-1.4 kHz 1 dB from the mark, **1.4-2 kHz 12 dB low whether the reed shuts or not**. Bare at the same points: the octave or the twelfth.
  - The breath's ceiling: every padded note is silent or unpitched one step up (C3 F3.5 from 6 kPa, F4 from 6; G2 Fx0.8 and F3.5 from 6; D3 from 6-7): the reed is blown shut. A looser lip moves the ceiling up.
- verdict: verified in part, in the model, one run each, unheard. **The damped lip has a loud note with the players' ff bands on D3** (two embouchures on the tuned tube, a neighbour at 5 kPa with the same bands), 7-10 dB over its pp and 5.5 dB under the bare reed's loud note. G2 has the bands at a loose lip but sits 33 c flat on main's tube (the tube, B-209). **C3 is the hold-out: its 1.4-2 kHz band doesn't come back with breath or with beating** at this pad (B-212's map moves the pad). Corrects this session's first reading of B-203's rows ("the mids come with the reed shutting"): C3 shuts for 15-25 % of the period here with 1.4-2 kHz still 12 dB down.
- why: more breath at a looser lip makes the reed beat (shut 5-25 %), which fills 1-1.4 kHz everywhere; C3's 1.4-2 kHz dip is two notched harmonics (h12, h13 at -18 / -33 dB in B-205's `harmonics`), a property of the pulse's shape under this pad, not of its level.
- retry only if: n/a
- invalidated later?: no
- links: [reports/woodwind/bassoon/lip_follow/onset.json](../../../reports/woodwind/bassoon/lip_follow/onset.json); `reports/woodwind/bassoon/lip_follow/logs/s2_breath_main.log`, `s2_breath_tuned.log`; B-203; B-204; B-209

### B-212 The loud end's map (the pad's place x its damping x the lip's force x the breath): D3 confirmed at five points; C3 within 2.2 dB, G2 within 3.2 dB, each on one band, in tune
- date: 2026-12-11   instrument: bassoon
- hypothesis: some point of the pad's place (3-11, 4.5-12.5, 6-14 mm behind the tip), its damping (Gazengel 2007's 6.1e4 / 1.4e5 / 3.1e5 Pa s/m), the lip's force and the breath gives a loud note with the mids within 4 dB of TinySOL's ff and 2-8 kHz no more than +6 dB, in tune, 6 dB over the damped lip's pp ([BASSOON_LIP_HANDOFF.md](../BASSOON_LIP_HANDOFF.md) step 2.2-2.3).
- family: lip damping, lip mass, lip tissue (FAMILIES 1); lag, two-rate (FAMILIES 4); embouchure: force, place (FAMILIES 9); the ff
- depth: shell reed (substeps 2), played closed loop, tongued, 1.5 s, radiated abeam; one run a point, bare controls at each lip force and breath
- method: `bassoon_lip_follow.py onset --controls`: C3 in full on main's tube (3 places x 3 dampings x F3 / F3.5 / F4 x 4 / 5 / 6 kPa, 81 runs); G2 on main's tube (3 x 3 at F3, 5 kPa and F3.5, 4 kPa) and on the tuned tube (`pad3-11_c1.4e5` at F3 / F3.5 / Fx0.7, 4-5 kPa); D3 on the tuned tube: second runs at neighbouring breaths around B-211's two points, and the place x damping at Fx0.6, 6 kPa. ~150 runs with the controls. `map --like pad _F` (the `miss` column: the worst band's distance past the mark, dB).
- result (cents, level, dB over its pp; 1-1.4 / 1.4-2 / 2-4 / 4-8 kHz minus TinySOL's ff; shut share):
  - **D3 (the tuned tube), `pad3-11_c1.4e5`: five points within 15 c and 0.8 dB of the mark.** Fx0.75 at 3.75 / 4.0 / 4.25 kPa: -22 / -12 / -2 c, miss 0.0 / 0.0 / 0.6 dB (+6.6..+7.3 dB over pp); Fx0.6 at 5.0 / 5.5 / 6.0 kPa: -27 / -12 / +2 c, miss 0.0 / 0.4 / 0.1 (+9.1..+9.8); Fx0.65 at 5.5 kPa: +5 c, 0.8. Every one a clean start. The pad further back or weaker (4.5-12.5, 6-14; 6.1e4) at Fx0.6, 6 kPa: 2 dB louder, 16-25 c sharp, 4-8 kHz up to +2..+5 and 8-16 kHz to +12..+15 on the 6-14 pads; the stronger pad (3.1e5) at 3-11: 8 dB quieter, the mids 15-18 dB down.
  - **C3 (main's tube): no point meets it; the nearest is `pad6-14_c3.1e5_F3`, 5 kPa: +1 c, -17.4 dB, +14.5 over pp; -3.1 / -3.7 / +8.2 / +1.0; shut 0.21** (the 2-4 kHz band 2.2 dB past the mark); at 4 kPa -12 c, -4.2 / -7.9 / +5.1 / +0.7. Its bare control (F3, 5 kPa): +37 c, -15.2 dB, -1.8 / -4.3 / +13.2 / +12.2 and 8-16 kHz +10.4: the pad keeps the bare reed's mids and takes 5 / 11 / 8 dB off 2-4 / 4-8 / 8-16 kHz for 2 dB of level.
  - C3's trade: over the 38 whole notes the 1.4-2 kHz and 2-4 kHz bands move against each other along one line, whatever makes the pad grip the tip less (further back, weaker, a looser lip, more breath): (-3.7, +8.2), (-5.1, +7.6), (-6.5, +6.8), (-7.4, +4.2), (-9.9, +1.7), (-12.3, +0.3), (-18.7, +0.1). No point has 1.4-2 kHz above -6 dB with 2-4 kHz under +6.
  - **G2**: the tuned tube, `pad3-11_c1.4e5_F3`, 5 kPa: +2 c, -13.4, +7.8 over pp; -7.2 / +0.0 / -8.5 / -7.5 (1-1.4 kHz 3.2 dB past the mark), a 0.33 s squeak at the start; at 4 kPa +5 c, -9.0 / -0.3. Main's tube: the same lip 1.8 dB from the mark (-5.8 / +3.0 / -1.7 / -2.2) but 33 c flat; the other places and dampings don't lift 1-1.4 kHz (-6.0 at best).
- verdict: verified in part, in the model, unheard. **The damped lip has a loud end: in tune, 8-15 dB over its pp, with the players' ff bands on D3 (five points) and within 2-3 dB on one band on C3 (2-4 kHz +8) and G2 (1-1.4 kHz -7)**; the session began with 1-2 kHz 8-14 dB low on all three. The pad's place and damping are one dial for tone, not two: they rotate the spectrum about ~2 kHz (C3's line). The range pp to loud: C3 14.5 dB, D3 9.8 dB, G2 7.8 dB (TinySOL 17.3). The lip's shape (step 2.4: a graded pad, two lips) was not built: what is left is 2-3 dB on one band a note, inside the single-note references' scatter (B-205); the ear first.
- why: the pad's grip on the tip sets how sharply the slit shuts: a firm grip near the tip rounds the closing (the top and the upper mids go together), a loose one lets the reed beat (both come back). D3 on the tuned tube sits where a moderate grip gives both.
- retry only if: the ear finds C3's 2-4 kHz or G2's 1-1.4 kHz wrong: then the lip's shape, on these three notes' best points.
- invalidated later?: no
- links: [reports/woodwind/bassoon/lip_follow/onset.json](../../../reports/woodwind/bassoon/lip_follow/onset.json); `reports/woodwind/bassoon/lip_follow/logs/s2_map_C3.log`, `s2_map_G2.log`, `s2_map_tuned.log`; B-203; B-205; B-211

### B-213 The tube refitted to the damped lip inside the replica's bounds: the loop converges in one round, 12 of 20 in tune at one embouchure each; five notes are beyond the levers
- date: 2026-12-11   instrument: bassoon
- hypothesis: with the damped lip's steady pull (B-209) the maker's loop (`bassoon_tune.fit_tube`: the bocal, the reed seat, the provisional holes' radius and chimney within 0.6-1.6 x) lands each note in tune at one fixed embouchure, where it oscillated with the bare reed (B-164). The user (2026-12-11): "yes, let's do that".
- family: the tube; lip damping, lip mass, lip tissue (FAMILIES 1); embouchure (FAMILIES 9)
- depth: shell reed (substeps 2), played closed loop, tongued, 1.5 s; one run a note a round
- method: `scripts/woodwind/bassoon_lip_tune.py loop --start tuned --name r --rounds 3`. Each note's embouchure is the point of B-208's grid on the tuned tube that holds its note best (the most whole-note neighbours, a clean screen, the force nearest 0.8 of the pp force), whatever its pitch: `pad3-11_c1.4e5` at Fx0.7-0.8, 3-4 kPa. Each round: the pull at that embouchure, the tube fitted so each peak sits at its nominal less the pull (32 parameters; Petersen's peaks at 0.3 weight), the 20 notes replayed (`onset --tube lip-r<k>`). Tubes in `reports/woodwind/bassoon/lip_follow/tubes/lip-r<k>.json`.
- result:
  - The start (the tuned tube, these embouchures): 20 of 20 whole notes, 5 within 15 c, rms 37.5 c.
  - **Round 1: 12 within 15 c** (B1 -6, C2 -2, C#2 -4, D2 +3, D#2 -1, F2 -13, F#2 -2, G2 +1, B2 +12, C3 +9, C#3 -7, D3 +3), A#2 +16, G#2 -16 (a squeaky start), rms 32 c. Rounds 2 and 3: 11 within 15 c, the same notes within 4 c of round 1 (B2 +16): nothing left to converge. The pulls moved by 0-11 c from the tuned tube to round 1 (B1 -9 to -5, D3 -78 to -89).
  - **Beyond the levers** (the fit's peaks short of their targets by the same amounts as the notes play off): A2 -94 c, D#3 -64 c, E3 -44 c, F3 +51 c, A#1 -32 c. A2, D#3 and F3 are set by Petersen's measured holes (Table II), which this fit holds; A#1 has only the bocal, at its bound (-14.8 of -15 mm).
  - E2 lost its whole note at its embouchure (Fx0.8, 4 kPa: squeaks and the octave mixed; +6 c on the tuned tube).
- verdict: verified in part, in the model, one run a note, unheard. **The loop does what B-209 predicted: every note the levers reach is in tune after one fit**, at an embouchure chosen for stability, not pitch (12 of 20 from 5). What is left is the provisional tube's own stuck set (B-208's, B-164's), not the reed.
- why: B-209.
- retry only if: the fit's bounds are loosened (B-214: the measured holes freed), or the five get a per-note lip (D#3, E3, F3 move 30-80 c per 0.1 of lip force; A#1 and A2 don't).
- invalidated later?: no
- links: [scripts/woodwind/bassoon_lip_tune.py](../../../scripts/woodwind/bassoon_lip_tune.py); `reports/woodwind/bassoon/lip_follow/tubes/lip-r1.json` to `lip-r3.json`, `loop_r.json`; `reports/woodwind/bassoon/lip_follow/logs/s3_refit_r.log`; B-164; B-208; B-209

### B-214 The tube refitted past the replica's bounds (Petersen's measured holes freed): 23 of 28 notes B♭1-C#4 in tune with the damped lip, the pp in tune too; the tube is 6-10 dB darker at 4-8 kHz
- date: 2026-12-11   instrument: bassoon
- hypothesis: B-213's five stuck notes come in when the fit may move the measured holes and the bounds widen. The user (2026-12-11): "we can deviate from any aspect of the bassoons shape and geometry as long as it still sounds like the samples".
- family: the tube; lip damping, lip mass, lip tissue (FAMILIES 1); embouchure (FAMILIES 9); the range; the pp; the ff
- depth: shell reed (substeps 2), played closed loop, tongued, 1.5 s, radiated abeam; one run a point
- method: `bassoon_lip_tune.py loop --start lip-r1 --emb-from tuned --name s --rounds 2 --all-holes --hole-x 1.5 --bocal -45 15` (every hole the 20 notes open is free, 0.4-2.4 x its start; 44 parameters; B-213's embouchures and loop). Then on `lip-s2`: each in-tune note 0.5 kPa either side, other lips for the three left out, F#3-C#4 at Fx0.7 / 0.8 / 0.9 and 4 kPa, the pp of C3, D3, G2 (`pad3-11_c1.4e5` at the pp force), the loud points of B-212 with bare controls (`s4_final_s2*.log`, ~95 runs). **design: optimized, not a replica**: six of Petersen's Table II holes moved (hole 16 at 1121 mm to its bounds, radius x 2.4, chimney x 0.5; holes 6, 7, 15, 24 by 0.55-0.83 x), the bocal -7.9 mm, Veq 1.52 cm^3.
- result:
  - The fit: the peaks' rms miss 7-9 c (31 c in bounds), short only on A#1 (-27 c) and A2 (-22 c); Petersen's measured peaks 34-35 c rms (52 c in bounds, 46 c the replica).
  - **At B-213's fixed embouchures: 14 of 20 within 15 c after round 1, 17 of 20 after round 2, rms 7.4 c** (B1 -4, C2 +2, C#2 -4, D2 -14, D#2 -1, F2 -7, F#2 -2, G2 -3, G#2 -5, A#2 -2, B2 +2, C3 +4, C#3 -3, D3 +2, D#3 +3, E3 -11, F3 +3).
  - The three left: **E2** -10 c at Fx0.9, 3 kPa (its first embouchure gives the octave on this tube); **A2 -13 c** at Fx0.9, 4 kPa, a clean start (130 c flat on main's tube); **A#1 -23..-30 c at all five points**: out.
  - 0.5 kPa either side: every note but B1 and C2 keeps a whole note on at least one side; the pitch moves 15 c or less per 0.5 kPa up to B2 (D2 excepted: +17 / -14 / +6 c at 3.5 / 4 / 4.5 kPa) and 20-27 c from C3 up (C3 -20 / +5, D3 -23 / +21, D#3 -22 / +29, F3 -26 / +18); **B1 and C2 have one in-tune point only** (silent 0.5 kPa below, the octave 0.5 kPa above); C#2 and F2 are silent 0.5 kPa below.
  - **F#3-C#4 on the same tube, 4 kPa**: F#3 -8 c, G3 -11 / +5 c, A3 +8 c, A#3 +14 c within 15 c; G#3 -17, C4 -17, B3 +20, C#4 +20 c, each between two grid points 60-80 c apart. All eight whole notes.
  - **The pp in tune**: C3 1.6 kPa -2 c, -30.8 dB; D3 2.2 kPa +0 c, -25.7 dB (-30 c at 1.9); G2 2.0 kPa +5 c, -21.3 dB. Minus TinySOL's **pp**, 1-1.4 / 1.4-2 / 2-4 / 4-8 / 8-16 kHz: C3 -8.1 / -3.2 / +4.7 / +4.9 / +1.2; D3 -6.1 / +0.7 / +10.3 / -2.1 / +6.9; G2 -0.5 / +2.4 / +10.3 / +11.4 / +5.1 (B-204 on main's tube: C3's 2-4 / 4-8 kHz +13.2 / +9.6, D3 86 c flat).
  - **The tone moved with the tube.** The same embouchures on the tuned tube, `lip-r1` and `lip-s2`, 4-8 kHz minus TinySOL's ff: D3 -3.2 / -0.4 / -11.8; G2 -4.3 / -5.8 / -11.3; C3 -5.0 / -9.9 / -12.3; F2 -4.7 / -5.1 / -11.0; A#2 +0.3 / -0.7 / -4.9. D3's 1-1.4 kHz -1.2 / -3.0 / -8.3. The loud points on `lip-s2`: D3 Fx0.6, 5.5 kPa: -0 c, -16.4 dB, -8.2 / -4.6 / +3.6 / -14.2 (4.2 dB from the mark; 0.1 dB on the tuned tube); G2 F3, 5 kPa: -17 c, -13.2 dB, -5.5 / +1.3 / -3.1 / -11.3 (1.5 dB); C3 `pad6-14_c3.1e5_F3.5`, 4 kPa: +2 c, -18.4 dB, -8.0 / -11.3 / -1.3 / -11.6 (0.4 s of warble first).
  - The range pp to loud on `lip-s2`: C3 12.4 dB, D3 9.3 dB, G2 8.1 dB (17 c flat at the loud end).
- verdict: verified in part, in the model, one run a point, unheard. **With the measured holes freed, 23 of 28 notes B♭1-C#4 play within 15 c with the damped lip on one tube** (19 of 20 in the low range, 4 of 8 above on a coarse grid with the other four within 20 c), and three pp notes are in tune at a pp's level, 2-8 kHz within 5-11 dB of TinySOL's pp. **The cost is the tone: this tube radiates 6-10 dB less at 4-8 kHz than the tuned one at the same embouchure, D3 loses the ff bands it had there, and the top is now 11-14 dB under TinySOL's ff where the target only asked for no more than +6.** `lip-r1` (in bounds) keeps the tuned tube's tone within 2-5 dB with 12 of 20 in tune. Which one sounds like the samples is the ear's: `lip_follow/listen_range/` has both on C3, G2, D3.
- why: the pull is the embouchure's (B-209), so the tube lands where the fit aims. The darker top is unexplained: the reed and lip are the same; what changed is the holes (the closed chimneys' lengths among them), the bocal and the reed seat. Not separated here.
- retry only if: n/a. Next: which of the loosened levers costs the top (refit with the chimneys held, or with only the radii free); A#1 needs the bore's length (no lever for it in `bassoon_tune.py`); the lip's force between grid points for G#3, B3, C4, C#4.
- invalidated later?: no
- links: `reports/woodwind/bassoon/lip_follow/tubes/lip-s1.json`, `lip-s2.json`, `loop_s.json`; `reports/woodwind/bassoon/lip_follow/logs/s3_refit_s.log`, `s4_final_s2.log`, `s4_final_s2_loud.log`; `reports/woodwind/bassoon/lip_follow/picks_lip-s2.json`; `reports/woodwind/bassoon/lip_follow/listen_range/` (README.txt: each clip's source and screen); B-204; B-209; B-212; B-213

---

### B-215 The deep reed's time loop in Rust: the same notes ~15 x faster; a tongued start amplifies round-off, so one stored point in five is a draw from two or more states (in either engine)
- date: 2026-12-11   instrument: bassoon
- hypothesis: the user's first escalation (2026-12-11): "let's do the rust port at least to the state where our experimentation gets cheaper". The reed's reduced step with the pad and the tube's loop in Rust, the reed builds staying in Python, gives the same results an order faster.
- family: tools / the engine; lip damping, lip mass, lip tissue (FAMILIES 1); embouchure (FAMILIES 9)
- depth: shell reed (substeps 2) with the pad, played closed loop; engine against engine, no new physics, no default changed
- method: `crates/tutti-woodwind/src/shell.rs` (the reduced reed's Newmark step on the stepped modes only, the massless ones folded into the matrices; the penalty contacts' active-set solve with a cache of 64 LU factors; the pad's damping and mass, the one-way lips `uni`, one side `one`; the pad's log; `bassoon_reed.simulate`'s tube loop: bore losses, holes with their viscous loss, closed chimneys as branches, moving chimneys, the flow law with leak / slit / smoothing / recovery, a probe), bound as `tutti_engines.shell_reed_run` / `bassoon_shell_run`, driven by `tutti/woodwind/depth/shell_rust.py` (packs a built `TissueReed`; the radiation stays `reed_rust._radiate`). `bassoon_lip_follow.py --engine rust` (the default; `python` is the reference). Not ported: the lip as a body, the film, the wall shunt, leak with slit (refused), the soft-seal `run` path (stays Python). Checks: `tests/woodwind/test_shell_rust.py` (17 tests on a small seam reed); `bassoon_lip_follow.py check`; `agree --sample 100 --draws 3` (a seeded sample of onset.json's 1005 stored 1.5 s Python rows, each run three times in Rust, the k-th's breath x (1 + k e-13)); the 16 rows whose first Rust draw differed re-run in today's Python and in Python with its breath x (1 + 1e-13); `steady --picks picks_listen_range.json --draws 8` (new: any point drawn several times).
- result:
  - **Step for step the engines agree to round-off** (not bit for bit: the reference's products go through BLAS). From the reference's own state, eight tube steps at a time: area, pumped flow and state within 1e-9 on all five variants (bare, pad, pad with mass, `uni`, `one`), the contacts' sets equal. On the real reed, open loop, 6000 steps: max difference 7.9e-13 of S0 bare, 2.4e-13 padded; the reference against itself with its drive x (1 + 1e-13): 7.4e-13, 1.6e-13.
  - **Whole notes: 79 of 100 sampled rows come out in one state in all three Rust draws, and all 79 are in Python's stored state.** Over those: the pitch (52 whole notes) differs by a median 2e-4 c (95 % 0.8 c, max 5.6 c), the level by 0.002 dB (95 % 1.4 dB), the worst band by 0.0 dB (95 % 1.5 dB, max 7.5 dB), the shut share by 0 (max 0.012).
  - **The other 21 rows are in more than one state within Rust's own three draws** (note / octave / twelfth / silent, or a note that grows in one draw and settles in another): 9 of the sample's 18 bare rows, 9 of its 77 padded rows, 3 of its 5 whole-lip-damping rows. Of Python's 57 whole notes 52 are steady (padded: 45 of 47). Rust's first draw alone matches Python on 84 of 100.
  - **It is the reference's own behaviour.** The 16 first-draw mismatches re-run in today's Python reproduce the stored rows to every printed digit; Python with its breath x (1 + 1e-13) lands in another state than Python on 7 of the 16 (C3 bare F4 6 kPa: twelfth / octave; G2 `pad3-11_c1.4e5_Fx0.9` 4 kPa: octave / octave then note, decaying; D#3 bare: no whole note / a note 70 c flat), and nudged Rust lands on Python's state on 8. In every pair (Python / nudged Python, Rust / nudged Rust, Python / Rust) the radiated waves agree to under 1e-12 of the peak until the tongue lets go (6-15 ms), pass 1e-3 within 0.5-3 ms and reach order one by ~20 ms, at the same instants in all pairs. A padded note with one state converges again (the measures to 1e-5 c); a point with two keeps whichever the start threw it into.
  - **The listening set stands**: of `listen_range/`'s 41 clips' points, 40 are a whole note in all eight draws, 38 with the pitch equal to 0.1 c (A#1 -24.4..-23.5 c). Two to know: **C#2**'s pick (`lip-s2`, Fx0.8, 3.5 kPa) is a whole note every time but at -35.6..+3.4 c; **C3's loud note on main's tube** (`pad6-14_c3.1e5_F3`, 5 kPa) breaks to the octave in 1 draw of 8. The stored grid has more (D3 `pad6-14_c3.1e5_Fx0.6` at 6 kPa on the tuned tube: octave in 1 of 3; G2, B1, F#2 at Fx0.9, 4 kPa).
  - **Speed (8 cores, measured):** the reference 148 s for a 1.5 s note alone and ~200 s each with 8 at once; Rust 8.4 s alone on a cached reed (the loop 5-7 s; ~3 s of Python around it), 21 s when the lip force needs a new reed build (~12.5 s); in batches 1.3 s a run (300 runs, 389 s) to 1.8 s (328 sounding runs, 590 s) against ~20-25 s a run before: **11-18 x the throughput, ~18 x alone**. Contact work dominates the reed's step (every reed step has contact, 19-30 vertices; a new LU on 5-20 % of them). `refine_f0` (14.6 s of every run) now steps one phasor per candidate (equal to round-off).
- verdict: verified (a tool). **The Rust loop is the reference's reed and tube; use it for every damped-lip study.** New fact for every earlier row: **a tongued run is one draw.** B-205 to B-214's "one run a point" tables are right where the point is steady (four in five of the grid, 45 of 47 padded whole notes, 40 of 41 listening picks), and a mapped boundary (a note's window, the octave 0.5 kPa above) is where they are not.
- why: the contacts' active set changes in whole steps, so a change in the last digit moves an event by a step at the tongue's release (many contacts letting go at once); after it the two runs are different starts of the same instrument. Not separated: how much of the spread a real start has (a player's tongue is not repeatable to 1e-13 either).
- retry only if: n/a. Next (the engine): the lip's force as a run-time input (today each force to 0.01 N is a reed build; a crescendo inside a note, slurs and phrases need it), validated against true builds; the ~3 s of Python around a run. Next (the use): `steady` on any point before it is called a note; several draws in every grid.
- invalidated later?: no
- links: `crates/tutti-woodwind/src/shell.rs`; `crates/tutti-py/src/lib.rs` (`shell_reed_run`, `bassoon_shell_run`); `tutti/woodwind/depth/shell_rust.py`; `tests/woodwind/test_shell_rust.py`; `scripts/woodwind/bassoon_lip_follow.py` (`--engine`, `agree`, `steady`, `NUDGE`); `reports/woodwind/bassoon/lip_follow/agree.json`, `steady.json`; B-205 (the wrapper's first speed-up); B-157 (the deep reed not reproducible run to run: ARPACK's start, another cause, fixed then); B-213, B-214

### B-216 Which of the loosened tube's changes cost its top: the measured holes' shortened chimneys, alone (each change put back in turn, three draws a point)
- date: 2026-12-11   instrument: bassoon
- hypothesis: B-214's open question. `lip-s2` (Petersen's measured holes freed) plays 6-10 dB darker at 4-8 kHz than `lip-r1` (in bounds) at the same embouchures; one of what the loosened fit moved (the reed seat's volume, the bocal, the measured holes' radii, their chimneys, hole 16 at its bounds) is the cause. The user (2026-12-11): "commit and go ahead with 2 and 3".
- family: the tube; closed chimneys (FAMILIES: the passive path); lip damping (FAMILIES 1)
- depth: shell reed (substeps 2) with the pad, the Rust loop (B-215), played closed loop, tongued, 1.5 s, radiated abeam; three draws a point (the breath x (1 + k e-13)), every point but one the same note in all three
- method: `scripts/woodwind/bassoon_lip_map.py hybrid` writes eight test tubes `tubes/lip-h1..h8.json`: `lip-s2` with one group of its changes put back to `lip-r1`'s. `run --tubes ... --emb lip-s2 --notes D3 G2 C3 F2 A#2 --draws 3` plays B-213's fixed embouchures (`pad3-11_c1.4e5` at Fx0.75-0.8, 3-4 kPa) on each; `tone` prints the bands minus TinySOL's ff. 165 runs, ~6 min. The measure is B-214's (the sustain's partials per band re < 500 Hz).
- result (the mean of the five notes, ours minus TinySOL's ff, 1-1.4 / 1.4-2 / 2-4 / 4-8 / 8-16 kHz):
  - the tuned tube -6.8 / -6.5 / -7.5 / **-3.4** / -9.1; `lip-r1` -7.5 / -7.9 / -7.0 / **-4.4** / -9.6; `lip-s2` -8.8 / -10.2 / -5.1 / **-10.3** / -1.5.
  - **The measured holes' chimneys back at Table II's lengths (`lip-h7`): -8.5 / -10.9 / -6.2 / -4.4 / -1.8: the whole 4-8 kHz loss comes back** (per note, `lip-s2` -> `lip-h7`: D3 -11.8 -> -3.2, G2 -11.3 -> -5.7, C3 -12.3 -> -8.3, F2 -11.0 -> -4.7, A#2 -4.9 -> +0.1). The measured holes back whole (`lip-h3`): -4.4; every chimney back to `lip-r1`'s (`lip-h4`): -5.0.
  - Not the cause (4-8 kHz): the measured holes' radii back (`lip-h8`) -9.6; every radius (`lip-h5`) -9.4; the bocal (`lip-h2`) -9.8; hole 16 alone (`lip-h6`) -12.6; the reed seat's volume (`lip-h1`) is `lip-s2` to every printed digit (the lump is zero at both volumes: the channel and the blades' pumping already exceed them, so Veq is not a lever of the played instrument here).
  - 2-4 kHz moves the other way: `lip-s2` is 2 dB over `lip-r1`, and `lip-h7` gives 1 dB of it back.
  - The pitch moves with every change (`lip-h7`: D3 -8, G2 -8, C3 -9, F2 -12, A#2 -31 c): a hybrid is a test tube, not an instrument.
- verdict: verified, in the model (three draws a point), unheard. **`lip-s2`'s darker top is the closed-chimney notch moved into the band.** The fit shortened holes 6 and 7's measured 31 mm chimneys to 17-18 mm (x 0.60, x 0.55; hole 16's 24.7 mm x 0.5); a closed chimney is a side branch with its quarter wave near c / 4 (t + ~0.8 b): ~2.5-3.3 kHz at Table II's lengths, ~4-5.7 kHz shortened (an estimate, not computed on the tube). The provisional hole 8's chimney is as short on `lip-r1` as on `lip-s2` and costs nothing there.
- why: the long wing-joint chimneys are the bassoon's own filter (B-162: the user chose the chimneys by ear); moving them moves the filter.
- retry only if: n/a. Next: the refit with those chimneys held (B-217).
- invalidated later?: no
- links: [scripts/woodwind/bassoon_lip_map.py](../../../scripts/woodwind/bassoon_lip_map.py) (`hybrid`, `run`, `tone`); `reports/woodwind/bassoon/lip_follow/tubes/lip-h1.json` to `lip-h8.json`; `reports/woodwind/bassoon/lip_follow/map/<tube>.json`; B-162; B-214; B-215

### B-217 The tube refitted with the measured chimneys held (`lip-t2`): `lip-s2`'s tuning with the tuned tube's top
- date: 2026-12-11   instrument: bassoon
- hypothesis: the measured holes' radii, the provisional holes, the bocal and the reed seat tune the damped lip as well as B-214's fit did without touching the measured chimneys (B-216), so the top stays.
- family: the tube; lip damping (FAMILIES 1); embouchure (FAMILIES 9)
- depth: shell reed (substeps 2) with the pad, the Rust loop, played closed loop, tongued, 1.5 s; one run a note a round in the loop, then three draws on five notes
- method: `bassoon_lip_tune.py loop --start lip-r1 --emb-from tuned --name t --rounds 2 --all-holes --hole-x 1.5 --bocal -45 15 --hold-chimneys measured` (B-214's command with the new `--hold-chimneys`: 38 parameters in place of 44; B-213's embouchures). A fit 11-13 min, a replay of 20 notes ~1 min in Rust. Then B-216's five notes on `lip-t2`, three draws. **design: optimized, not a replica**: Petersen's Table II holes keep their chimneys; their radii move (hole 6 x 0.80, 7 x 1.22, 12 x 0.94, 15 x 0.82, 24 x 0.74, hole 16 x 2.40 at its bound), the bocal -18.5 mm, the provisional hole 17's radius x 1.87.
- result:
  - The fit: the peaks' rms miss 9.1 c (round 1) and 9.8 c (round 2) (`lip-s2`: 8.9 c), short on A#1 (-30 c) and A2 (-24 c) as before; Petersen's measured peaks 39.6 c rms (`lip-s2` 35 c, the replica 46 c).
  - **Played at B-213's fixed embouchures: 16 of 20 within 15 c after round 1, 17 of 20 after round 2, rms 10.0 c** (`lip-s2`: 17 of 20, 7.4 c): B1 -3, C2 +0, C#2 -5, D2 +3, D#2 -1, F2 -10, F#2 -2, G2 -4, G#2 -5, A#2 -4, B2 +7, C3 +8, C#3 -2, D3 +3, D#3 +5, E3 -7, F3 +1 c. Out: A#1 -30 c (the bore's length), A2 -24 c (a 0.43 s squeak first), E2 (the octave at this embouchure, as on `lip-s2`). F3's screen reads "in-between".
  - **The top is back**: the five notes' mean, ours minus TinySOL's ff, 1-1.4 / 1.4-2 / 2-4 / 4-8 / 8-16 kHz: -9.2 / -11.6 / -6.5 / **-3.7** / -1.1 (`lip-s2` -10.3 at 4-8 kHz, the tuned tube -3.4); per note at 4-8 kHz D3 -1.3, G2 -4.7, C3 -7.7, F2 -5.2, A#2 +0.4. The mids at these medium embouchures are `lip-s2`'s, 2-4 dB under the tuned tube's and `lip-r1`'s (C3's medium note is the low one on every tube: -15..-19 / -20..-30).
- verdict: verified in part, in the model, unheard. **`lip-t2` is the tube to go on with: `lip-s2`'s tuning (17 of 20 at one embouchure a note) and the tuned tube's 4-8 kHz.** B-214's trade (in tune or bright) was the fit's choice of lever, not the tube's limit.
- why: B-216: only the measured chimneys carried the top; the radii carry the pitch about as well.
- retry only if: n/a. Next: the lip x breath map on `lip-t2` (B-218); A#1 still needs the bore's length; the mids at medium are open (the ear first).
- invalidated later?: no
- links: `reports/woodwind/bassoon/lip_follow/tubes/lip-t1.json`, `lip-t2.json`, `loop_t.json`; `reports/woodwind/bassoon/lip_follow/logs/s5_refit_t.log`; [scripts/woodwind/bassoon_lip_tune.py](../../../scripts/woodwind/bassoon_lip_tune.py) (`--hold-chimneys`); B-213; B-214; B-216

### B-218 The lip x breath map with draws on `lip-t2`: every note has an in-tune line from soft to loud, a median 10.4 dB of it (TinySOL 17.3); one law for the lip and the breath
- date: 2026-12-11   instrument: bassoon
- hypothesis: per note there is a line in (lip force, breath) on which the pitch stays within 15 c from the softest steady note to the loudest, the lip loosening as the breath rises; its length in dB is the honest dynamic range and its shape an embouchure law (the oboe's lip law, for the bassoon).
- family: embouchure (FAMILIES 9); lip damping (FAMILIES 1)
- depth: shell reed (substeps 2) with the pad `pad3-11_c1.4e5`, the Rust loop, played closed loop on `lip-t2` (A#1 on `lip-u1`, B-220), tongued, 1.5 s; **every point counted is three draws** (B-215)
- method: [scripts/woodwind/bassoon_lip_map.py](../../../scripts/woodwind/bassoon_lip_map.py) (new; rows hold numbers only). `run --tube lip-t2 --band --draws 1`: 28 notes x the lip force at 0.4-1.2 of the note's pp force x the breath in 0.5 kPa steps inside a band per force (`BAND`, design: optimized from a five-note pilot on `lip-s2`: firmer lips at less breath), 1,873 points (39 min); `run --whole-only --draws 3` on every sounding point (2,016 runs, 54 min); then `line --plan` four times: the points where the pitch crosses zero, by a secant along the lip at a fixed breath (91 points, new reed builds) and along the breath at a fixed lip (58 + 15 points, no builds), each run three times; firm rows (x 1.3, x 1.4) on A#1-A2. 5,190 runs, 2,474 points. A point is on the line if all three draws are whole notes at one pitch (3 c), within 15 c, with none of the screen's fault words (squeak, warble, octave, twelfth, double, off-pitch) and none decaying; the range is the widest stretch of the line with no level step over 6 dB (`GAP_DB`, design: so a far, very quiet state isn't counted).
- result:
  - **Draws.** Of 1,198 standard-pad points drawn three times 1,155 are a whole note in all three, 1,133 of them at one pitch; 22 land on more than one pitch, 43 are whole in some draws only (5 % unsteady, against one stored point in five in B-215's sample: the map's band avoids the edges).
  - **The map's shape.** The level is set by the lip, barely by the breath: -1.4 dB (A#1-B2) and -1.8 dB (C3-C#4) per +0.1 of lip force at a fixed breath. The pitch: below C3 +11 c per +0.1 of lip force and +9 c per kPa; from C3 up +46 c per +0.1 and +48 c per kPa (medians; quartiles +35..+63 and +32..+73). Firmer than the band: silence or the octave; over it the reed blown shut (C3 up) or the octave (the lowest notes).
  - **The line: 28 of 28 notes have one, 392 points (a median 13.5 a note). Its range: a median 10.4 dB, 4.8 to 17.7 (TinySOL's pp to ff 17.3); 22 notes 9 dB or more, 9 notes 12 dB or more; A#1-B2 a median 10.0, C3-C#4 10.9.** Per note, dB: A#1 9.3 (on `lip-u1`), B1 4.8, C2 10.5, C#2 10.7, D2 5.7, D#2 9.5, E2 14.4, F2 9.5, F#2 10.5, G2 14.8, G#2 9.4, A2 9.0, A#2 15.0, B2 11.0, C3 11.4, C#3 13.2, D3 15.0, D#3 12.2, E3 13.3, F3 9.9, F#3 10.4, G3 7.9, G#3 7.5, A3 8.7, A#3 17.7, B3 9.5, C4 9.5, C#4 13.7.
  - **The law** over the lines' 392 points: breath kPa = 8.39 - 5.77 x (lip force / the note's pp force), rms 0.72 kPa; level re the note's loudest = 7.03 - 14.21 x the same share, rms 2.1 dB. One line for all 28 notes (an octave term adds 0.08 kPa an octave: nothing). The share runs from ~1.0-1.3 at 1.5-2.5 kPa (soft) to 0.4-0.6 at 4.5-7 kPa (loud).
  - **The ends' tone** (medians over 28 notes, 1-1.4 / 1.4-2 / 2-4 / 4-8 kHz): the soft end minus TinySOL's pp -4.2 / -2.6 / +1.5 / +5.2 (a pp by level and by bands; quartiles -9..+3, -5..+3, 0..+5, +1..+9); **the loud end minus TinySOL's ff -3.9 / -8.4 / -7.3 / -7.1: not an ff**, 4-8 dB dark from 1.4 kHz up.
  - **The stragglers.** G#3, B3, C4, C#4 have lines (7.5-13.7 dB; they sat between B-208's grid points). C#2 (two pitches at B-215's pick) has a line of 10.7 dB, every point one pitch in three draws. B1's note lives on one diagonal (4 points, 4.8 dB); D2's firm-lip points are 11-32 c sharp (its soft end is short: 5.7 dB); A2 is in tune only on firm lips (its peak is 24 c short: 9.0 dB, all soft). Steady, in-tune, very quiet states exist past a gap (A3 at -52.6 dB, three draws alike): not counted.
  - The screen's "in-between" word (h1 10 dB or more under h2, the oboe's mark) is not a fault here: TinySOL's bassoon has h1 - h2 at -14..-23 dB on F#3-A3 (F3 -7, E3's ff -10, C4's ff -14 dB); the line's test uses the fault words only.
- verdict: verified in the model, unheard. **The dynamics in tune exist on every note as one embouchure law, lip and breath moving together; the honest range is ~10 dB, about 7 dB short of the players', and the missing part is the loud end (level and tone).**
- why: the lip's force sets how far the blades swing before the pad and the closing stop them; the breath retunes (from C3 up strongly), so a crescendo in tune is a diagonal, and it ends where the reed is blown shut or the octave takes over.
- retry only if: the pad (place, damping), the reed or the tube changes; more than three draws on the lines' ends; longer notes (the listening replays at 2.5 s moved four points past 15 c).
- invalidated later?: no
- links: `reports/woodwind/bassoon/lip_follow/map/lip-t2.json`, `lip-u1.json`, `line_lip-u1.json` (the lines), `plan1..4.json`; `reports/woodwind/bassoon/lip_follow/logs/s5_map_pilot.log`, `s5_map_t2_pass1..4.log`; `reports/woodwind/bassoon/lip_follow/listen_line/` (soft, medium, loud per note beside TinySOL's pp and ff; unheard); B-211; B-215; B-217; B-219; B-220

### B-219 The lip's place as the loud end's dial (a pilot): the pad 1.5-3 mm further back plays 20-50 c sharper, 2-5 dB louder and as bright as an ff, less steadily
- date: 2026-12-11   instrument: bassoon
- hypothesis: B-218's line stops 7 dB short at the loud end with a dark top. The pad further back (B-203: the top comes back as the pad moves back; B-212: place and damping are one tone dial) extends the line upward in tune.
- family: embouchure (FAMILIES 9); lip damping (FAMILIES 1)
- depth: as B-218; `lip-t2`, A#1-B2 (14 notes); A#1 and B1 again on `lip-u1`; three draws on every sounding point
- method: `bassoon_lip_map.py run --pad pad4.5-12.5_c1.4e5` and `pad6-14_c1.4e5` (the 8 mm pad's front edge 4.5 and 6 mm behind the tip instead of 3; the damping unchanged; the static lip not moved) at 0.4 / 0.5 / 0.6 of the pp force x 4, 5, 6, 7 kPa (A#1, B1 on `lip-u1` also 0.7 / 0.8); `back` reads each pad's loudest point on the line (B-218's test) and the range from the standard pad's softest note to the loudest of any pad.
- result:
  - At the same lip force and breath the pad further back plays **20-50 c sharper and 2-5 dB louder**; the standard pad's loud points are mostly 8-15 c flat (the line's lower edge), so the further-back points land in tune.
  - **8 of 14 low notes get a louder in-tune note**: range, dB, standard -> with the place: A#1 9.3 -> 11.5 (`lip-u1`), C2 10.5 -> 12.8, C#2 10.7 -> 15.9, D2 5.7 -> 8.2, D#2 9.5 -> 13.5, F2 9.5 -> 11.7, F#2 10.5 -> 14.7, G#2 9.4 -> 17.9. The 14 low notes' median 10.0 -> 13.9 dB; with the 14 upper notes unchanged (not run) all 28: a median 12.5 dB, 7.5 to 17.9.
  - **The loud note's bands reach an ff's**: ours minus TinySOL's ff at 1-1.4 / 1.4-2 / 2-4 / 4-8 kHz, the standard pad's loudest -> the further-back one: G#2 -8.2 / -8.9 / -14.0 / -10.7 -> -1.6 / +1.1 / -1.0 / -2.8; F#2 -3.0 / -12.3 / -7.8 / -11.3 -> +4.1 / +1.0 / +5.6 / +3.0; A#1 (`lip-u1`) -3.7 / -7.9 / -8.8 / -14.4 -> -0.8 / -2.0 / +1.9 / -4.1. On C2, C#2, D2, D#2 the 4-8 kHz band goes over (+7..+11 dB): too far back for those notes.
  - **Less steady**: of the points drawn three times, `pad4.5-12.5` 95: 68 whole at one pitch, 8 at more than one, 19 whole in some draws only; `pad6-14` 65: 35, 10, 20 (the standard pad: 1,198: 1,133, 22, 43). The octave competes.
  - No gain: E2, G2, A2, A#2, B2 (no further-back point on the line); B1's further-back point on `lip-t2` (+3.9 dB) is not a whole note on `lip-u1` at 2.5 s.
- verdict: partial, a pilot, unheard. **The lip's place is the third dial of the dynamic: it is how the loud end gets its level and its top in tune.** Two places only, the low half only, and the further back the less steady.
- why: the pad near the tip damps the tip's fast motion (the top) and limits the swing; further back it holds less of the tip, so the blades swing wider and close harder (louder, brighter, sharper), nearer the bare reed, which plays the octave or higher on E2-C#3 (B-206).
- retry only if: n/a; the next step is the place as a continuous dial on all 28 notes with the lip force and breath (a three-dial line), and whether its lost steadiness is the place itself or the grid's edge.
- invalidated later?: refined (B-221: on all 28 notes with six places; about a third of the lost steadiness is the place itself, the rest was out-of-tune points at the pilot's grid edge)
- links: `reports/woodwind/bassoon/lip_follow/map/lip-t2.json`, `lip-u1.json` (the `pad4.5-12.5` / `pad6-14` rows); `listen_line/<note>/7_ours_loud_lip_further_back.wav` (8 notes); B-203; B-212; B-218

### B-220 A lever for the bore's length: the bell 30 mm shorter (`lip-u1`) brings A#1 into tune and moves nothing else
- date: 2026-12-11   instrument: bassoon
- hypothesis: A#1 is 23-30 c flat on every tube and lip because the fit has no lever on the length past the last hole (B-214, B-217); a bell length would fix A#1 alone.
- family: tuning and design (FAMILIES 13); the tube (FAMILIES 11)
- depth: the tube's peaks (the fit), then the shell reed with the pad played closed loop (Rust), 20 notes, and A#1 / B1's map with three draws
- method: `tutti/woodwind/bassoon_tuned.py`: the spec's optional `bell_dl_m` stretches the bore past the last hole + 20 mm (`BELL_CLEAR_M`), the exit radius kept (absent: the body unchanged bit for bit; `tests/woodwind/test_bassoon_tuned.py::test_bell_moves_only_the_end`). `bassoon_tune.py`: tier `bell`, one parameter, bounds -80..+20 mm (design: optimized). `bassoon_lip_tune.py loop --start lip-t2 --emb-from tuned --name u --rounds 1 --tier bell` (23 evaluations, 76 s). Then B-218's map for A#1 and B1 on `lip-u1`. **design: optimized, not a replica** (the replica's bell is provisional: Petersen's anchors end before it).
- result:
  - **The bell -29.9 mm** (of 205 mm past the last hole): A#1's peak -27 -> -3 c, every other note's peak unchanged (the fit's rms miss 9.8 -> 7.2 c).
  - Played: A#1 -6..+8 c at 0.7-1.2 of the pp force (-30 c on `lip-t2`), its line 19 points and 9.3 dB; B1 within 2 c of `lip-t2`'s. The 20-note replay at B-213's embouchures: 17 within 15 c, rms 7.5 c (`lip-t2` 10.0 c); A#1 at its old embouchure is -7 c but starts late (not a whole note at 1.5 s there; its line's points are).
- verdict: verified in the model, unheard. **`lip-u1` (= `lip-t2` + the shorter bell) is the tube to go on with.**
- why: only the lowest note's standing wave reaches the bell; every other note vents above it.
- retry only if: a measured Heckel bell replaces the provisional one.
- invalidated later?: partly (B-224: the pitch moves on A#1 alone, but 1.4-2 kHz rises a median 4 dB)
- links: `reports/woodwind/bassoon/lip_follow/tubes/lip-u1.json`, `loop_u.json`; `reports/woodwind/bassoon/lip_follow/logs/s5_refit_u_bell.log`, `s5_map_u1_Bb.log`; [tutti/woodwind/bassoon_tuned.py](../../../tutti/woodwind/bassoon_tuned.py); [scripts/woodwind/bassoon_tune.py](../../../scripts/woodwind/bassoon_tune.py); B-214; B-217

### B-221 The lip's place as a dial on every note, with draws: the loud end a median 5.4 dB louder in tune and as bright as an ff; the range 9.5 -> 15.8 dB; the further back, the less steady
- date: 2026-12-11/12   instrument: bassoon
- hypothesis: B-219's pilot (two places, the low half): the pad further back is the loud end's level and top. As a dial on all 28 notes it closes the 7 dB the line lacks at its loud end, and the pilot's lost steadiness was the coarse grid's edge, not the place.
- family: embouchure (FAMILIES 9); lip damping (FAMILIES 1)
- depth: shell reed (substeps 2) with the pad, the Rust loop, played closed loop on `lip-u1`, tongued, 1.5 s; every point counted is three draws
- method: `scripts/woodwind/bassoon_lip_map.py`. The 8 mm pad's front edge at 3 (B-203's), 3.75, 4.5, 5.25 and 6 mm behind the tip (`PLACE_PADS`; the damping 1.4e5 Pa s/m unchanged, the static lip not moved), then a sixth place, 7.5 mm (the pad under the static lip's own 7.5-14 mm). Pass 1: a lattice of six lip forces (0.3-0.8 of the note's pp force) x four breaths 1 kPa apart (2-7.5 kPa, staggered), one draw (2,652 runs; 672 for the 7.5 mm place). Then, per place and lip force, the breath where the pitch crosses zero (`plan_breath` with the lattice's 1 kPa gap; new `plan_place`) and every point within 15 c, three draws each, twice over (1,988 runs). The standard pad's line (B-218) was drawn again on `lip-u1` (392 points x 3). New command `place`: per note each place's in-tune line (B-218's test: within 15 c, the same clean held whole note in three draws), the range from the softest point of any place to the loudest with no step over 6 dB, the loud end's bands against TinySOL's ff, and per place the share of in-tune points that are steady. 6,422 runs in all, ~3.1 h of machine time beside other jobs.
- result:
  - **Every note's loud end is louder with the place free: a median +5.4 dB, 28 of 28 by more than 1 dB.** The range soft to loud, the standard pad -> any place: a median **9.5 -> 15.8 dB** (8.3 to 21.2; TinySOL 17.3); 9 notes reach 17.3, 20 reach 14; B1 (8.3), D2 (9.2) and B2 (9.9) stay under 10. The soft end does not move (it is the standard pad's).
  - **A dial, not a switch**: each place's loudest in-tune note over the standard pad's, medians: 3.75 mm +1.9 dB, 4.5 mm +2.9, 5.25 mm +3.9, 6 mm +4.3, 7.5 mm +6.1. At the same lip force and breath each step back plays sharper and a little louder (3.75 -> 4.5 mm +8.6 c, +0.6 dB; 4.5 -> 5.25 +11.4 c, +0.7 dB; 5.25 -> 6 +5.9 c, +0.3 dB; 6 -> 7.5 +10.8 c, +0.5 dB; 319-371 pairs each): the level comes from the looser lip and stronger breath that the sharper pitch allows in tune (the loud ends: a median 0.40 of the pp force, 6.1 kPa).
  - **The loud end's bands are an ff's**: ours minus TinySOL's ff at 1-1.4 / 1.4-2 / 2-4 / 4-8 kHz, medians over the 28 notes: the standard pad's loud end -6.3 / -4.4 / -8.2 / -6.5 dB; with the place free **-1.5 / +2.4 / +3.9 / +3.2 dB** (quartiles -9.6..+2.3, -2.0..+8.6, +0.3..+5.5, -2.6..+8.1: note to note it scatters as before, B-153).
  - **The loud end sits at 7.5 mm on 16 notes**, 6 mm on 5, 5.25 mm on 5, 4.5 and 3.75 mm on one each: the dial's end is not reached on the grid.
  - **Steadiness falls with the place, mildly**: of the in-tune points drawn three times, the same whole note in every draw: 3 mm 387 of 403 (96 %), 3.75 mm 151 of 170 (89 %), 4.5 mm 155 of 175 (89 %), 5.25 mm 123 of 156 (79 %), 6 mm 142 of 173 (82 %), 7.5 mm 129 of 152 (85 %). The unsteady ones are mostly the octave in one or two draws (5, 6, 14, 12, 20, 12 points) or a whole note at more than one pitch (7, 7, 4, 15, 6, 3). Notes with a line: 28, 28, 28, 25, 24, 21. B-219's 72 % and 54 % (4.5 and 6 mm; the standard pad 95 %) counted every sounding point; among the in-tune ones it is 89 % and 82 % against 96 %, so about a third of the pilot's loss is the place and the rest was out-of-tune points at its grid's edge.
  - A side check on the same rows: `lip-u1`'s bell (B-224).
- verdict: verified in the model, unheard; no default changed. **The lip's place is the loud end's dial on every note: with it the dynamic range is a median 15.8 dB of TinySOL's 17.3, and the loud note has an ff's bands.** The hypothesis's second half is two thirds right: the place itself costs 7-17 points of steadiness.
- why: as B-219: the pad near the tip damps the tip's fast motion and limits the swing; further back the blades swing wider and close harder (louder, brighter, sharper), nearer the bare reed, where the octave competes.
- retry only if: n/a. Open: the place past 7.5 mm (the static lip would have to move with it), the three short notes, the octave's draws at the loud end (a player's choice of a steadier point: the dial has many), the ear.
- invalidated later?: no
- links: `reports/woodwind/bassoon/lip_follow/map/lip-u1.json` (the rows), `place_lip-u1.json` (the lines per place and each note's dial), `place_std.json`, `place1..4.json`, `place6..8.json` (the plans; `place8.json`: 22 crossings not run); `reports/woodwind/bassoon/lip_follow/logs/s6_*.log`; [scripts/woodwind/bassoon_lip_map.py](../../../scripts/woodwind/bassoon_lip_map.py) (`place`, `plan_place`, `PLACE_PADS`); B-203; B-212; B-218; B-219

### B-222 The lip at run time: one reed build with the lip's height and the pad's place as inputs plays the other builds' notes
- date: 2026-12-11/12   instrument: bassoon
- hypothesis: a lip force has been a reed build (the blades linearised about their rest under that lip, the lip's patch glued), so nothing could change inside a note. One build whose lip is the one-way cushion it is, lowered or raised while it plays, stands for the builds at the other forces; the pad's viscous layer re-assembled where the pad is stands for the builds with the pad elsewhere.
- family: embouchure (FAMILIES 9); lip damping (FAMILIES 1); tools
- depth: shell reed (substeps 2) with the pad, the reduced basis of one build (4.21 N, `F_REF_N`: design: optimized, the middle of the map's forces); static, then played closed loop on `lip-u1`, tongued, 1.5 s, the Python reference and the Rust loop
- method: `scripts/woodwind/bassoon_lip_live.py`: `LiveReed` (`TissueReed` with two inputs per tube step). **The lip's height**: every Gauss point of the lip within reach pushes only (the `uni` lips), at the reference build's height plus `press`; the force is the one-way cushion's less the reference's glued spring, taken from the last step's shape (explicit). A lip force is asked for through the true builds' lip heights (`press_table`: 286 builds, 0.95-8.69 N, the lip's height 1.617 to 0.086 mm; `press_of` interpolates), not through the force read back. **The pad's place**: its viscous form on the 32 stepped modes is kept per place along the blade (the Gauss rows), summed under the pad's window where it is, and the stepped block re-inverted when the place has moved by 1 um, read every 48 tube steps (0.5 ms); a moving pad's edges taper over 0.5 mm so the damping changes continuously (numerical; 0 is the built pad's hard edge). **The start**: the lip is brought to its height on a reed without its pad, its modes critically damped, for 5 ms, then the speeds are zeroed (with the pad on, the blade creeps to its rest over tens of ms). A variant name with `live` (`pad3-11_c1.4e5_live_Fx0.7`) plays any map point on the reference build (`bassoon_lip_follow.py`). The same loop in Rust: `crates/tutti-woodwind/src/shell.rs` `Live` (the re-made block inverted by Gauss-Jordan), through `tutti/woodwind/depth/shell_rust.py`. Checks: `static`; `check` (each note's soft, middle and loud point of B-218's line, live against the true build's three draws in the map); tests in `tests/woodwind/test_shell_rust.py`.
- result:
  - **Static**: the reference pressed to each build's lip height has that build's rest slit: area x true 0.971 (1.26 N), 0.986 (1.81), 0.998 (3.01), 1.000 (4.21), 0.991 (6.02), 0.978 (7.22), 0.972 (8.69); the tip row's gaps miss by 0.1-0.9 um rms from 3 N up (of 21-185 um), 3.7 and 8.9 um at 1.81 and 1.26 N (of 272 and 315 um); the contacts held at rest 0 / 0, 0 / 0, 6 / 6, 14 / 15, 19 / 20, 23 / 25, 27 / 32 (true / pressed). The lip's force read back is 0.42-1.13 x the build's (the basis is too stiff under a lip far from its own), which is why a force is asked for by height.
  - **Played, the Python reference** (C3 and G2 at 0.7-1.0 of the pp force, 2 and 4 kPa; one draw against the true builds' three): the same whole note, the pitch within 0.4 c, the level within 0.1 dB, the bands to 8 kHz within 0.2 dB.
  - **Played, Rust, 84 points** (28 notes x soft / middle / loud, one draw): 82 the same whole note; of those the pitch within 1 c on 74 and 3 c on 80 (median 0.3 c), the level within 0.2 dB on 75 (median 0.03 dB), the worst band (1-8 kHz) within 0.5 dB on 66 and 2 dB on 79. By lip force: 3.5-5 N 0.09 c / 0.01 dB / 0.1 dB (medians); 5-9 N 0.41 c / 0.03 / 0.2; 2.5-3.5 N 0.36 c / 0.04 / 0.2; **under 2.5 N 0.96 c / 0.19 dB / 1.5 dB** (10 points): the reference is least like the loosest builds.
  - The misses: B1 (4.16 N, 2.5 kPa) and C2 (3.61 N, 3 kPa) tongued into the octave in the live draw; drawn three times, B1's live reed is the note in 2 of 3 and C2's true build the octave in 1 of 3 (the draw, on both sides). D2's loud end (1.48 N, 6.67 kPa) 20 c under the build's; **F#3's loud end (2.04 N, 6.5 kPa) -73 c in 3 of 3 draws against the build's -8 c**, where the builds' own map jumps (-56 / -27 / -8 / -42 c at 5.5 / 6 / 6.5 / 7 kPa on `lip-t2`): the loose lip's ragged edge.
  - **Rust against the reference**: per eight tube steps from the reference's state, the lip pressed +-150 um at 40 Hz and the pad sliding 2 mm, re-factored in Rust: 1e-8 (the plain reed's 1e-9: the lips pushing only chatter on the test's shut slit, and the inverses differ in round-off). A whole run in Rust alone (84 re-factorings, none handed over) parts from the reference under the tongue as the reference does from itself a drive 1e-13 away (a tongued run is one draw, B-215) and ends within 1e-9 of it.
  - **Cost**: a live 1.5 s note 30 s against the built pad's 6.9 s (one core, Rust): the lip's 387 points against the basis each reed step.
- verdict: verified in the model (against the builds it replaces) from 2.5 N up; under 2.5 N approximate (a second reference build there is the fix if it matters). No default changed; the builds stay the reference.
- why: the reduced basis carries unit loads at the contacts and the pressure's shape, so the blade's rest under a moved lip is within its span; what it lacks is the lip's own patch stiffness far from the reference (the read-back force), which the heights' table sidesteps.
- retry only if: n/a (a tool). Open: the lip's points folded into fewer operations (the 4.4 x), a second reference for the loose end, the pad moving with the lip instead of being fixed to the ground (its dashpot holds the blade's rest for tens of ms after a lip move).
- invalidated later?: no
- links: [scripts/woodwind/bassoon_lip_live.py](../../../scripts/woodwind/bassoon_lip_live.py); [crates/tutti-woodwind/src/shell.rs](../../../crates/tutti-woodwind/src/shell.rs) (`Live`); [tests/woodwind/test_shell_rust.py](../../../tests/woodwind/test_shell_rust.py) (the live tests); `reports/woodwind/bassoon/lip_follow/live/static.json`, `press_table.json`, `v1_python.json`, `check_points.json`, `check_redraw.json`; `reports/woodwind/bassoon/lip_follow/logs/s7_live_check.log`; B-215; B-218

### B-223 A crescendo, a slur and a phrase inside one run: the swells hold the note and its pitch on a path through the map's own points; the place moved inside a note gives the place's range
- date: 2026-12-12   instrument: bassoon
- hypothesis: with the lip at run time (B-222) the map's line (B-218) and the place's dial (B-221) are playable as gestures: a swell from soft to loud and back inside one tongued note stays the note and in tune, comes back to the level it left (no hysteresis), and slurred notes each land on their own embouchure.
- family: embouchure (FAMILIES 9); lip damping (FAMILIES 1)
- depth: shell reed (substeps 2) with the pad, the live reed in Rust, played closed loop on `lip-u1`; one draw a take unless said; judged on 50 ms frames (pitch, level), whole notes; every take screened by the describer
- method: `scripts/woodwind/bassoon_lip_live.py`. **The path**: per note, from the map's in-tune line, the softest point, then per lip force the point nearest the line's least-squares breath = a + b x lip force, kept if 1 dB or more over the last (`KNOT_DB`, a design choice), to the loudest (`law`'s knots); a dynamic 0..1 is a share of the path's dB, the lip force and the breath interpolated between knots (`at`). With the place (`dial`, `at_dial`): the standard pad's path to its loud end, then lip, breath and the pad's place straight to the loudest in-tune point of any place (B-221). **A swell** (`swell`): tongued soft, held 0.7 s, to loud over 2.5 s, held 0.7 s, back over 2.5 s, held 0.7 s (7.1 s); the pitch read in five bins of the dynamic, the way up and the way down apart. **The player's ear** (`--retrim`): a breath correction per bin from the swell's own pitch through the map's slope of pitch against breath (read from `lip-t2`'s band map), within 0.75 kPa, only where the slope is 30 c/kPa or more (C3 up: 36-86 c/kPa; B1 69; the other low notes 5-26): design: optimized (at 15 c/kPa the correction ran to the cap and silenced four low notes' soft ends). **Phrases** (`phrase`; invented, slurred, the fingers by the tube's own moving holes, each note at its path's embouchure for the phrase's dynamic there, lip and breath moved over the legato's 30 ms as the fingers start): a scale at a medium dynamic (C3 to G3 and back, 0.45 s a note), an arpeggio C2-E2-G2-C3-E3-G3 swelling 0.1 -> 0.9 and its mirror fading, a fifth G2-D3-G2-D3 from 0.15 to 0.85. **The moved pad** (`moved`): per note the pad at the dial's loud end and at 4.5 mm, three ways: the reference build with its pad's window there from the start (hard edges), the same with the moving pad's 0.5 mm taper, and moved there inside the note from the standard pad's loud end over 0.5 s with the lip and breath; each against the true build's map rows (55 note x place pairs, 165 takes).
- result:
  - **A straight line in (lip force, breath) is not a path**: the first law (the least-squares line itself) put the soft end under threshold on 9 of 28 notes (silent). On the path through the map's own points **all 28 swells sound throughout**, and the level after the swell is within 0.5 dB of the level before on 24 of 30 takes (A#1, C2, C#2, D#2 and A2 are still growing in the first hold: slow tongued starts at the soft end).
  - **Force and breath, the standard pad** (28 notes; B1 three draws): the range inside the note a median **10.0 dB** (4.3-17.1; the map's lines 9.5); the pitch's worst bin a median 9 c, within 10 c on 16 notes, 15 c on 26, the worst 20 c; every frame within 15 c on 15 notes. **The way up and the way down differ by a median 1 c (4 c at most): no hysteresis along the line.** B1 tongued into the octave in one draw of three (the tongue's draw, B-215), the note in the other two.
  - **With the player's ear on the breath** (C3-C#4, 14 notes, two passes): the worst bin a median **2 c**, within 5 c on 9, 15 c on 14; the range a median 11.0 dB. The misses left are soft-end bins (C3 -11, C#3 +8, F3 +5, F#3 +14, G#3 +15 c). A#1-B2 are left as the path plays them: the breath moves their pitch too little to trim by.
  - **Force, breath and place inside one note** (28 notes; B1 and C3-C#4 with one pass of the ear): the range a median **15.7 dB** (6.4-24.3; the map's 15.8); the worst bin a median 10 c, within 15 c on 24 of 28 (untrimmed: a median 12 c, 23 of 28); up against down a median 2 c (9 at most). Over 15 c: A#1 18, D2 16, **G3 -32 and G#3 -38 c at the loud end** (untrimmed -45 and -48; the breath's correction at its cap). A#1's tongued soft start is slow (it speaks during the first hold).
  - **G3's and G#3's flat loud end is another state, reached by sliding**: the true builds there (the pad at 7.5 mm, 1.6 N, 7.5 kPa) play +13 c at -6.7 / -6.0 dB, and the live reed tongued there agrees (+12 / +13 c); slid there inside a note G#3 lands 71 c flat and 4 dB softer (the moved check), and both swells hold 32-48 c flat. F#3 slid to 4.5 mm likewise (-87 c against the tongued +12 c; to 7.5 mm it lands on the note). **At the loose far end the note depends on how it was reached**: the map's tongued points cannot see it.
  - **Phrases** (four, one draw each): every note of every phrase sounds its own pitch (no frame off the note). The scale: medians +1..+11 c, every frame within 15 c. The arpeggios: +2..+10 c except their ends (C2 -9 / +14 c with 60-64 % of its frames within 15 c: it speaks slowly at the soft dynamic; G3 -13 c at 0.9). The fifth: 0..+7 c, every frame within 15 c.
  - **The pad moved inside a note is the pad built there**, the three notes above apart: of 55 pairs the note (within 50 c of the true build's) in 51 (pad there from the start), 52 (tapered), 53 (moved inside the note; 500-1,000 re-factorings); of those within 3 c on 46 / 48 / 44, the level a median 0.1 dB apart, the worst band (1-8 kHz) a median 0.3 / 0.8 / 0.8 dB. The other states are one-offs per way, not per note: B1 at 3.75 mm, C2 and D2 at 6 mm (the octave or the twelfth), A3 at 7.5 mm (-61 c) from the start; C2 (-60 c), B2 and C3 (the octave) tapered; F#3 at 4.5 mm and G#3 at 7.5 mm moved.
  - **The describer** on the 58 single-note takes kept for the ear: "note" or its low-note word "below" throughout on 49 (the map's steady in-tune points on A#1-F#2 read "below" too). The rest: B1's octave draw; F3 "in-between" on both swells (TinySOL's own F#3-A3 read so, B-218); F#2's swells flicker between "note", "below" and 0.1-0.25 s squeaks; B3 a 0.09 s onset squeak; a "slow" start on G#2's, A#2's and B3's dial swells, which is its reading of a wide swell (speaking = within 10 dB of the loud body; the frames are in tune from the start, 0.96-0.99).
  - **Cost**: a 7.1 s swell ~230-250 s (14 at once beside other jobs); a phrase of 3-4.5 s 120-150 s.
- verdict: verified in the model (against the map it plays through), unheard; no default changed. **A dynamic inside a note, a slur and a phrase exist on the damped lip: the swell holds the note, comes back the way it went, and with the breath corrected by ear stays within a few cents from C3 up; with the place moved inside the note the range is the place's (a median 15.7 dB).** The hypothesis fails in one corner: G3's and G#3's loud end (and F#3 at one place) is path-dependent.
- why: the path's points are each a steady state of the map and the gesture is slow against the note's period, so a swell is a walk through steady states; the straight line fails because the threshold curves in (lip force, breath). The far loose end is where the reed is nearest the bare reed and several regimes sit side by side (B-221's unsteady draws): a tongue picks one, a slide follows the one it is in.
- retry only if: n/a. Open: draws on every gesture (one each here), faster gestures (an accent, a tongued repeat), the dial's path through the middle places' in-tune points instead of a straight move (G3, G#3), the ear's correction on the lip for the low notes (their lever, B-218), the soft ends' pitch from C3 up.
- invalidated later?: no
- links: [scripts/woodwind/bassoon_lip_live.py](../../../scripts/woodwind/bassoon_lip_live.py) (`law`, `at`, `dial`, `swell`, `phrase`, `moved`, `retrim`, `listen`); `reports/woodwind/bassoon/lip_follow/live/swells_line.json` (the straight line's failing run), `swells.json`, `swells_trim.json`, `swells_dial.json`, `swells_dial_trim.json`, `phrases.json`, `check_moved.json`, `takes/`; `reports/woodwind/bassoon/lip_follow/live/listen/` (62 clips, awaits the ear); `reports/woodwind/bassoon/lip_follow/logs/s7_*.log`; B-218; B-221; B-222

### B-224 The shorter bell is not tone-neutral: `lip-u1` has 1.4-2 kHz a median 4 dB over `lip-t2` at the same embouchures
- date: 2026-12-12   instrument: bassoon
- hypothesis: (found while checking B-222 against the wrong tube's rows) B-220 took the bell 30 mm shorter as moving A#1's pitch and nothing else.
- family: the tube (FAMILIES 11); tuning and design (FAMILIES 13)
- depth: shell reed with the pad, played closed loop (Rust), the standard pad's points that are the same whole note in every draw on both tubes (three draws each), 4-27 points a note, 28 notes
- method: the map's rows of `lip-u1` against `lip-t2` at the same lip force and breath (scratch: `bell_bands.py`; the tubes differ only in `bell_dl_m` -29.9 mm).
- result: the pitch moves on A#1 only (+23 c; the others within 2.3 c) and the level within 1.4 dB (median 0.0). **The 1.4-2 kHz band is up on 25 of 28 notes, by 2 dB or more on 22, a median +4.3 dB** (C#2 +8.2, G2 +8.5, A#3 +9.5; down on D#3 -0.4, G3 -2.1, A3 -4.9). The other bands' medians: 0.5-1 kHz -0.1, 1-1.4 kHz -0.8, 2-4 kHz +0.5, 4-8 kHz +1.0 dB, single notes +-9 dB (E3's 1-1.4 kHz -9.1, G3's -7.2).
- verdict: verified in the model; **B-220's "moves nothing else" holds for the pitch, not the tone.** `lip-u1` stays the tube to go on with (1.4-2 kHz was the loud end's low band: C3's stayed 12 dB under TinySOL's ff, B-211).
- why: not examined. Every note's sound above the tone-hole lattice's cutoff reaches the bell, so its length sets a comb there; or the bell's place against the one listener.
- retry only if: n/a; open: the same in sound power (B-153's lesson: one listener's bands are +-10 dB), and the bell's length and flare as a dial on the mids.
- invalidated later?: no
- links: `reports/woodwind/bassoon/lip_follow/map/lip-t2.json`, `lip-u1.json`; B-220; B-153; B-211

### B-225 The live reed's cost has no exact fold: the lip's points are a full-rank load on the reduced reed
- date: 2026-12-12   instrument: bassoon
- hypothesis: (the phrase-player handoff's step 0.1) the live reed costs 4.4 x a built one (B-222) because it keeps the lip's points apart; if their push lay in a small subspace of the reduced reed it could be folded into a few numbers per step and the cost fall to a built reed's.
- family: embouchure (FAMILIES 9); tools
- depth: the live reed's own matrices (`bassoon_lip_live.py` `LiveReed` at 4.21 N on `lip-u1`), no take
- method: the sizes of the build and the numerical rank of the lip's matrix (the lip's kept points x the reduced reed's coordinates), by singular values (scratch `sizes.py`).
- result: the reduced reed has 138 coordinates (32 stepped modes), 113 contacts, 15 tip points, 129 outputs. The lip keeps 387 points at a typical press range, **889 at the largest** (249 touch at rest). **The lip's matrix has rank 138 of 138** (107 singular values over 1e-6 of the largest, 134 over 1e-9): the points load every coordinate, so the push cannot be folded exactly and the cost per step stays about points x coordinates.
- verdict: negative for an exact fold; no engine change (`crates/` untouched). The session goes on at B-222's rate (a 1.5 s note ~30 s on one core, a 7.1 s swell 230-320 s with 14 at once).
- why: the pad's window slides and the lip's height changes per step, so which points touch is decided per step and per point; the reduced basis was built to carry exactly these shapes.
- retry only if: an approximate scheme is acceptable and re-validated against the builds (B-222's 84 points): the lip's push evaluated once per tube step instead of per reed substep (~2 x), guard bands that skip points certainly in or out of contact, the rest patch's always-touching points summed once.
- invalidated later?: no
- links: [scripts/woodwind/bassoon_lip_live.py](../../../scripts/woodwind/bassoon_lip_live.py) (`LiveReed`); `crates/tutti-woodwind/src/shell.rs` (`Live`); B-222

### B-226 Draws on the swells: once a swell has started it is the same in every draw; the draw decides only the tongued soft start
- date: 2026-12-12   instrument: bassoon
- hypothesis: (the handoff's step 0.2) B-223's swells were one draw each; a tongued run is one draw (B-215), so a swell may land in another state in some draws.
- family: embouchure (FAMILIES 9)
- depth: shell reed with the pad, the live reed in Rust, closed loop on `lip-u1`; all 28 notes, three draws each (the breath nudged per draw as everywhere since B-215), the standard pad's swell and the swell with the place moved (B-223's straight dial path), untrimmed; 50 ms frames
- method: `bassoon_lip_live.py swell --draws 2 --draw0 1` (new: `--draw0`) beside B-223's first draws; per note and draw the share of frames off the note (past 50 c or no pitch), the pitch by the dynamic, and the largest difference between draws at one dynamic.
- result:
  - **The standard pad**: the same whole note throughout in 3 of 3 draws on **26 of 28 notes**; the draws' pitch at any dynamic differs by a median **0.1 c** (the most 4.8 c, A#1) and the loud level and the level after the swell by 0.1 dB. B1: the octave from its tongued start in 1 of 3 draws (B-223's; the two draws replayed here gave B-223's takes again), the note in 2. F#3: 6 % of its frames off the note in every draw alike (a spot on its path, not a draw).
  - **With the place moved** (straight to the loud end): 3 of 3 on **25 of 28**; the draws differ by a median 0.4 c (5.0 at most). G3 and G#3: 21-22 % off the note in every draw alike (B-223's path-dependent loud end, see B-227). A#1: one draw with 3 % off (its slow soft start).
  - **What the draw changes is the first soft hold on the low notes**: the level 0.7 s after the tongue differs between draws by up to 9 dB on A#1 (-26 / -35 / -27 dB), 3-5 dB on C2, C#2, D#2, A2, while the level after the swell is the same to 0.1 dB: a soft low note is still growing when the swell starts, by an amount the tongue's draw sets.
- verdict: verified in the model. **A swell is a walk through steady states and does not depend on the draw; the attack does.** The faults that are left are the path's (F#3's spot, G3's and G#3's straight loud end), reproducible in every draw.
- why: the draw is round-off at the tongued start (B-215); after the note has settled the embouchure moves slowly against it.
- retry only if: n/a
- invalidated later?: no
- links: [scripts/woodwind/bassoon_lip_live.py](../../../scripts/woodwind/bassoon_lip_live.py) (`swell --draw0`); `reports/woodwind/bassoon/lip_follow/live/swells_draws.json`, `swells_dial_draws.json`; `reports/woodwind/bassoon/lip_follow/logs/s8_swells_draws.log`, `s8_swells_dial_draws.log`; B-223; B-215

### B-227 The loud end's corner: through the middle places' in-tune points G3 and G#3 land on the note in every draw
- date: 2026-12-12   instrument: bassoon
- hypothesis: (the handoff's step 0.3; B-223's open point) G3's and G#3's loud end is another state when slid to in a straight line; a path through the middle places' in-tune points reaches the note there, steady over draws.
- family: embouchure (FAMILIES 9)
- depth: shell reed with the pad, the live reed in Rust, closed loop on `lip-u1`; F#3, G3, G#3, three ways, three draws each (27 takes of 2.8 s); whole notes on 50 ms frames
- method: `scripts/woodwind/bassoon_lip_player.py chain` and `corner`. **The chained path** (`chain`): the standard pad's line (B-223's knots), then per place further back (3.75, 4.5, 5.25, 6, 7.5 mm) the in-tune point 0.5 dB or more over the last knot that is nearest it in lip force, breath and pitch, then along the last place's own line to the note's loud end. Each take is tongued at the standard pad's loud end, held 0.5 s, slid to the path's top over 1.5 s and held 0.8 s: along B-223's straight move, along the chain, and tongued at the chain's top.
- result: slid straight, **G3 and G#3 are off the note in 3 of 3 draws** (no frame within 50 c at the held top); F#3 lands +13 c at -9.3 dB. **Along the chain all three land on the note in 3 of 3 draws**, at the pitch and level the map has there and that the tongued take gives: F#3 +1 c at -9.7 dB (6 mm, 1.53 N, 6.5 kPa), **G3 -8 c at -7.2 dB**, **G#3 -3 c at -6.5 dB** (both 7.5 mm, 1.6 N, 6.5 kPa). The chain's tops are 0.3-0.5 dB under the straight path's (at 7.5 kPa), which only a tongue reaches.
- verdict: verified in the model; the corner is the straight line's, not the instrument's. The chained path is the phrase player's (B-228).
- why: between the standard pad's loud end and the far loose end the straight line crosses embouchures the map never played; the chain stays on points that are each a steady in-tune note, so the reed is never asked to choose.
- retry only if: n/a
- invalidated later?: no
- links: [scripts/woodwind/bassoon_lip_player.py](../../../scripts/woodwind/bassoon_lip_player.py) (`chain`, `straight`, `corner`); `reports/woodwind/bassoon/lip_follow/player/corner.json`; `reports/woodwind/bassoon/lip_follow/logs/s8_corner.log`; B-223; B-221

### B-228 The practised path per note: a table over the dynamic, three draws; 26 of 28 notes within 15 c at every dynamic, the range a median 15.5 dB
- date: 2026-12-12   instrument: bassoon
- hypothesis: (the handoff's steps 0.4 and 1.1) a player practises each note's path once: the chained path (B-227) played as a swell, its pitch corrected by ear over the dynamic (the breath where the breath moves the pitch, the pad's place on the low notes, whose breath does not), stored as a table; a take then reads the table.
- family: embouchure (FAMILIES 9)
- depth: shell reed with the pad, the live reed in Rust, closed loop on `lip-u1`; all 28 notes, 7.1 s swells, the stored table from three draws; ten bins of the dynamic, the way up and the way down apart; 50 ms frames
- method: `scripts/woodwind/bassoon_lip_player.py practise` (tables in `player/paths_lip-u1.json`, provenance `design: optimized`). (1) The chain as a swell; a top that is off the note or 30 c out is dropped (the last knot). (2) Two rounds of the ear: per bin the pitch on the way up is corrected through the map's slope, on the breath where it is 30 c/kPa or more (within 0.75 kPa: B1, C3-F3, F#3, A3, A#3, C4, C#4), else on the pad's place (within 1.5 mm, inside the map's places 3-7.5 mm: the other low notes, G3, G#3, B3). **A trim that loses the note in a bin is taken back there and the bin left alone.** (3) Two more draws; the table is the three draws' medians per bin: level, pitch, lip force, breath, place, with the way down's pitch beside it.
- result:
  - **Two faults of the first version, kept as lessons.** The place trim was first allowed in front of the standard 3 mm (to 1.5 mm): nine low notes' soft ends nearly died there (swells 31-57 dB wide, 20-40 c flat on the way up); the pad is now kept on the places the map played. Without the guard the breath trim silenced C#4's soft end (less breath under a sharp soft note is under threshold) and pushed F#3 and D3 off the note at the standard pad's loose loud end (more breath there breaks the note instead of raising it).
  - **The tables** (28 notes): the range a median **15.5 dB** (5.9 on D2 to 22.3 on A2; B-223's straight path 15.7); every bin of every draw within 15 c on **25 of 28**, the stored pitch on 26; over all bins the pitch a median **1.1 c** out, 78 % within 5 c, 93 % within 10 c. One top knot dropped (C2's 6 mm, 2.0 N: another state).
  - **The low notes** (A#1-B2, the place's trim): bins from the third up a median 1.5 c out, the soft end a median 7 c sharp (+5..+13: the pad is at its nearest place there and cannot flatten it); worst bins a median 10 c, within 15 c on 13 of 14 (D2 +17). **The place is the low notes' pitch lever inside a note** (B-218's question): 1.0-1.5 mm of it was used on 12 of 14.
  - **C3-C#4**: a median 0.5 c out, 89 % of bins within 5 c; worst bins a median 7 c (C#4's softest tenth +17 c, left: the player does not use it, `Player.usable`).
  - **The way down against the way up**: within 8 c on 26 notes. **G3 is 36-46 c sharp on the way down between -14 and -12.7 dB** (the places 3.9-5.6 mm), G#3 15 c: the middle places hold two branches on these two notes and a decrescendo from the loud end follows the upper one.
  - **Draws**: the three draws' pitch agrees within a cent or two per bin, except the soft tongued start (A2: one draw 18 c sharp and slow in its first hold, B-226).
- verdict: verified in the model (against the map it plays through), unheard; no default changed. The practised table is the phrase player's embouchure (B-230).
- why: the ear's correction works where a dial moves the pitch without leaving the note's regime; at the soft end (threshold) and the standard pad's loose loud end the regime's edge is nearer than the pitch's correction.
- retry only if: n/a. Open: G3's (and G#3's) way down (a trim per direction, or a path that leaves the standard pad earlier); the soft ends' 5-13 c on the low notes (no dial left at the nearest place; a tube question); D2's narrow range (5.9 dB).
- invalidated later?: no
- links: [scripts/woodwind/bassoon_lip_player.py](../../../scripts/woodwind/bassoon_lip_player.py) (`practise`, `_prof_mean`, `Player`); `reports/woodwind/bassoon/lip_follow/player/paths_lip-u1.json`, `practice.json`; `reports/woodwind/bassoon/lip_follow/logs/s8_practise_first.log` (the place in front of 3 mm), `s8_practise.log`, `s8_practise_redo.log`, `s8_paths.log`; B-223; B-227

### B-229 Real bassoonists' held notes: a vibrato of 4.1 Hz and 8 c from 0.6 s into a note on three players of eight sets, and the straight notes' unsteadiness per band
- date: 2026-12-12   instrument: bassoon (measurement of recordings)
- hypothesis: (the handoff's step 2.1) the recordings on disk give a vibrato rule (rate, the pitch's and the level's extent, brightness, onset) and the size of a straight note's unsteadiness, to size our player's fluctuations by.
- family: embouchure (FAMILIES 9); measurement (FAMILIES 8)
- depth: 438 files, 994 held notes with a steady stretch of 0.6 s or more: TinySOL (126, pp / mf / ff), RWC (128), Iowa MIS (120), Philharmonia (257, mostly under 1.5 s), and the held notes of passages: Bach10's ten bassoon parts (63), PHENICX's anechoic bassoons (193), URMP (77), TU Berlin's anechoic Beethoven 8 (30)
- method: `scripts/woodwind/bassoon_wobble.py`. Every harmonic's complex amplitude in a Hann window of four periods hopped 5 ms; the pitch from the harmonics' phase advance, the level from their power (whole, under 1 kHz, 1-4 kHz). Over a note's steady stretch (0.15 s after its start to 0.1 s before its end) the variance of each track in three bands of the detrended, Hann-tapered periodogram: **slow 0.5-3.5 Hz, the vibrato band 3.5-8 Hz, fast 8-25 Hz**. A vibrato is present on a note of 1.5 s or more whose pitch spectrum has a peak at 3.7-8 Hz standing 4 x over the density 1.5-3 Hz to both sides and swinging 6 c or more peak to trough; its onset is where the band's envelope first stays over half its late median for a cycle. Self-test: a synthetic 24 c / 5.6 Hz / 2 dB vibrato reads 21.8 c at 58 Hz, 23.7 at 131 Hz, 24.2 at 262 Hz (the four-period window smooths the lowest notes); the 8-25 Hz jitter reads 0.64 / 1.13 / 1.15 c of 1.5 set, so the fast band is compared only like for like.
- result:
  - **Two false starts, kept as lessons.** The first bar (a share of the 2-12 Hz variance) called 304 notes a vibrato, 203 of them shorter than 1.5 s with rates piled at the band's edge: a short note's spectrum cannot tell a peak from the drift's skirt. The first onset measure read 10 ms on every note (the attack's scoop rang the band-pass). By eye on nine notes the kept ones are plain sinusoids of ±4-9 c that start 0.5-0.9 s in.
  - **Who uses vibrato**: of the notes of 1.5 s or more, Iowa 46 of 117, PHENICX 32 of 72, Bach10 7 of 19, URMP 2 of 11, TU Berlin 1 of 6; **RWC 0 of 112, TinySOL 0 of 126**. By dynamic (Iowa): pp 26 of 41, mf 17 of 38, ff 3 of 38. By length (the sets that use it): 43 of 123 at 1.5-2 s, 35 of 79 at 2-3 s, 10 of 29 over 3 s.
  - **The vibrato** (88 notes; medians, quartiles): rate **4.08 Hz** (3.97-4.25; per set Iowa 4.00, Bach10 4.03, PHENICX 4.23, TU Berlin's one note 5.26); pitch **8.3 c peak to trough** (7.0-10.4; the widest 23 c; Iowa pp 8.9, mf 7.8, ff 6.8); level **0.71 dB** peak to trough (0.40-1.21); the 1-4 kHz band 1.5 dB (0.8-2.6); onset **0.63 s** (0.40-0.85). The same by register (A#1-B2 8.3 c, C3-B3 8.1, C4 up 8.5).
  - **No steady relation of level to pitch**: the level per cent -0.03 dB (-0.09..+0.02), its phase against the pitch scattered over the circle (C3-B3 mostly opposite: -0.07 dB per c, -119 deg; Bach10 with the pitch, +0.05); brightness (1-4 kHz re under 1 kHz) +0.05 dB per c (-0.07..+0.14).
  - **Straight notes of 1.5 s or more** (381), the pitch's rms in cents slow / vibrato band / fast and the level's in dB: all sets **1.03 / 0.56 / 0.32 c, 0.20 / 0.06 / 0.03 dB** (1-4 kHz 0.45 / 0.14 / 0.08 dB). By dynamic (TinySOL, 42 each): **pp 1.33 / 0.87 / 0.44 c, 0.30 / 0.13 / 0.05 dB; mf 0.96 / 0.51 / 0.29, 0.14 / 0.05 / 0.02; ff 0.60 / 0.33 / 0.22, 0.06 / 0.02 / 0.02**: a soft note is twice as unsteady in pitch and five times in level as a loud one. RWC is the steadiest (0.65-0.92 / 0.30-0.42 / 0.25-0.34 c), the passages' notes the least (Bach10 2.9-3.1 / 2.4-3.1 c in the two slower bands, PHENICX and URMP 1.1-1.5 / 0.8-1.2).
- verdict: measured; the player's rules are sized on it (`bassoon_lip_player.py` `VIB_*`, `RAND_*`). The vibrato on these recordings is **slow, small, late and mostly in the pitch**, and absent on two of the five single-note sets.
- why: n/a (a measurement); which muscles make it was not examined (Pool's 2004 dissertation on the larynx in bassoon vibrato is the lead, not read).
- retry only if: n/a. Open: no published survey of bassoon vibrato rates and extents was found (Oehler & Reuter, AES 123, paper 7250, 2007, synthesizes bassoon vibrato: web: https://aes.org/publications/elibrary-page/?id=14308, not read); the rise's length and the cycle-to-cycle spread of the rate were not measured (the player's 0.5 s and 5 % are provisional: model knowledge); solo repertoire with a soloist's vibrato is not on disk.
- invalidated later?: no
- links: [scripts/woodwind/bassoon_wobble.py](../../../scripts/woodwind/bassoon_wobble.py); `reports/woodwind/bassoon/lip_follow/player/real.json`; `reports/woodwind/bassoon/lip_follow/logs/s8_real_wobble3.log`

### B-230 The phrase player: tongued and slurred notes with a dynamic on the practised paths; 104 notes of twelve invented phrases, three draws: one note off (D2, two draws of three), no note's median past 15 c
- date: 2026-12-12   instrument: bassoon
- hypothesis: (the handoff's steps 1.2-1.3) a take that reads each note's practised table (B-228) plays tongued and slurred notes at a written dynamic, judged on whole notes over draws.
- family: embouchure (FAMILIES 9); players (FAMILIES 12)
- depth: shell reed with the pad, the live reed in Rust, closed loop on `lip-u1`, one run a phrase; twelve invented phrases (4-8 s, 3-12 notes, A#1-A3), three draws each; 25 ms frames, a note judged from 0.12 s after its start to its end (to the tongue's stop before a tongued note)
- method: `scripts/woodwind/bassoon_lip_player.py` `Player`, `phrase_plan`, `phrase`, `starts`.
  - **A note's embouchure**: the table's lip force, breath and place at the note's own dynamic. A phrase's dynamic 0..1 maps to the note's own range half way between "the same share of every note's range" and "one common level" (`BALANCE` 0.5, design: the notes' ranges are uneven, their soft ends span 16 dB); a note is not asked outside the bins that are within 15 c (`usable`).
  - **Slurred**: the fingers move at the note's start and the embouchure over the legato's breath time. **Tongued**: the tongue on the reed 0.06 s before the note (provisional: model knowledge, `bassoon_perform`'s), the fingers in the gap's middle. After a rest the breath falls over 0.04 s and everything moves in the silence.
  - **Where a note can be started** (`starts`): every note tongued directly at six own dynamics, three draws of 0.8 s (504 takes); a start is clean when the take is the note within 20 c and speaks within 0.15 s, slow when it is the right note with up to 30 % of its frames off. **A note is placed**: it starts at the nearest dynamic where every draw starts clean, unless a dynamic where every draw is at least slow is 0.2 of the range nearer; held there, then moved along the practised path to the asked dynamic (hold 0.10 s, move 0.25 s from C3 up, both longer in step with the period below: 13 and 33 periods).
- result:
  - **The starts**: 10 notes start clean at every dynamic tried (C#3, D3, D#3, F3, F#3, G#3, A3, A#3, B3, C4). C3 not at its loudest 5 % (2 of 3), E3 and C#4 to 0.65 of their range, **G3 to 0.45 (at 0.65 it lands 47 c sharp on its other branch, B-228)**. Below C3 only patches are clean (C2 and C#2 at their softest only, D2 at 0.45 and from 0.95, D#2 at 0.45 and 0.85, E2 / F2 / F#2 to 0.25, G2 at its softest and 0.45, G#2 and A2 from 0.45-0.65 up, A#2 to 0.45, B2 to 0.65); A#1 and B1 have no clean start (speaking takes 0.2-0.45 s there: the model's slow low attack).
  - **The attack's speed** (two draws, the loud scale): moved in 0.06 or 0.15 s a slurred G3 stays 33 c and 27 c sharp; hold 0.10 s / move 0.25 s lands every note. Below C3 that speed loses F2's loud note in 3 of 3 draws and E2's in 1 of 3; 0.16 / 0.40 s and slower land seven low notes at medium and loud in 3 of 3 (`s8_attack_low.log`).
  - **Three start rules, the same phrases** (the rule's lesson): (a) every dynamic that is the right note in every draw counts as a start: a loud tongued C3 does not speak in 3 of 3 draws (2 notes off in the loud scales); (b) clean starts only: short low notes spend their length coming up from the soft end (C2 16 c flat and 20 dB down in the slurred fifths and octaves); (c) the rule above: both gone.
  - **The phrases** (rule c; per phrase the notes off their pitch in any draw (over a quarter of the frames), the median |cents|, the worst note's median):

    | phrase | notes | off in any draw | median c | worst note |
    |---|---|---|---|---|
    | scale C3-A3-C3 tongued, soft / medium / loud | 11 each | 0 / 0 / 0 | 0.4 / 1.5 / 1.6 | +1 / +2 / +10 (G3) |
    | the same slurred, loud | 11 | 0 | 1.6 | +10 (G3) |
    | scale C2-G2-C2 tongued, medium | 9 | 1 (the descending D2, two draws) | 5.2 | +10 |
    | slurred fifths (C2 G2, G2 D3, D3 A3) | 9 | 0 | 2.0 | +4 |
    | slurred octaves (C2 C3, F2 F3, A2 A3) | 9 | 0 | 1.6 | +8 |
    | G2 then D3 repeated, tongued every 0.3 s | 12 | 0 | 1.9 | +2 |
    | a swell inside a slur (D3 E3 F3 E3 D3) | 5 | 0 | 1.0 | +2 |
    | a soft low entry (C2, A#1, E2) | 3 | 0 | 8.3 | +13 (C2) |
    | long tones (D3, G2, A3) | 3 | 0 | 1.9 | +3 |
    | a slow slurred melody (D3-A3, B2) | 10 | 0 | 1.3 | -12 |

    **104 notes x 3 draws: one note off (the low scale's descending D2: 30 % and 70 % of its frames in two of the three draws), no note's median past 15 c.** The draws agree within a cent or two on every note from C3 up.
  - **What does not play well**: the soft low entry (C2 13 c sharp, A#1 in tune on 52-64 % of its frames, wandering -39..+23 c; the first note speaks in 0.7 s); the low scale's descending D2 and last C2 (in tune on 30-80 % and 58-100 % of their frames: D2's range is the narrowest, 5.9 dB, and its medium dynamic sits at a regime's edge, B-232); a loud G3 (in tune on 70-88 % of its frames, up to +28 c while it is moved through its two-branch zone). The level across a scale spreads 8-12 dB at `BALANCE` 0.5 (the notes' own ranges differ).
- verdict: verified in the model, unheard; no default changed. From C3 up the player is in tune and steady across draws at every dynamic and both articulations; below C3 the notes land but their starts are slow and soft low entries wander.
- why: the low notes' slow start is the model's (B-226: the draw changes only the tongued soft start on low notes); G3's upper branch is the middle places' (B-228).
- retry only if: n/a. Open: the low notes' attack (a start gesture of its own: more breath or a looser lip for the first periods, untried); G3 loud (a path that avoids the two-branch zone); `BALANCE` by ear; tongued repeats faster than 0.3 s and accents untried.
- invalidated later?: no
- links: [scripts/woodwind/bassoon_lip_player.py](../../../scripts/woodwind/bassoon_lip_player.py) (`Player`, `phrase_plan`, `starts`, `PHRASES`); `reports/woodwind/bassoon/lip_follow/player/phrases.json`, `starts.json`, `phrases_attack.json`, `attack_low.json`, `paths_lip-u1.json` (`start`); `reports/woodwind/bassoon/lip_follow/logs/s8_phrases.log` (rule a), `s8_phrases2.log` (rule b), `s8_phrases3.log` (rule c, the six phrases it changes), `s8_starts_ranges3.log`, `s8_attack.log`, `s8_attack_low.log`; B-226; B-228

### B-231 A chorale's bassoon part as written (Bach10's "Ach Gott und Herr", 36 notes G2-C4): every note on its pitch tongued, slurred and with the random part, two draws each, the worst note 6 c out
- date: 2026-12-12   instrument: bassoon
- hypothesis: (the handoff's step 1.4) the phrase player (B-230) plays a short piece of real bassoon writing from its score.
- family: players (FAMILIES 12); embouchure (FAMILIES 9)
- depth: shell reed with the pad, the live reed in Rust, closed loop on `lip-u1`; one run of 20.6 s a take; three ways x two draws
- method: `scripts/woodwind/bassoon_lip_player.py chorale`. The lowest part of `real instrument samples/Bach10 bassoon/01-AchGottundHerr.mid` at the score's times (94 quarters a minute: notes of 0.64, 0.58 and 0.26 s; the set's player is a reference, not a template: nothing of the recording is used). Every note at the phrase's medium dynamic. `tongued`: every note tongued; `legato`: slurred but for a repeated pitch (our slurs, the part has none); `tongued_rand`: tongued with the player's fluctuations (B-234; no note reaches 1.5 s, so no vibrato: the random part alone).
- result: **36 of 36 notes on their pitch in every take** (no note with more than a quarter of its frames off); the notes' medians within 1.3-1.5 c (median) and **+5..+6 c at worst**; starts within 0.11 s tongued, 0.18 s slurred, 0.23 s with the random part. Inside notes the pitch stays within -5..+8 c tongued; slurred, a G2 reached by a leap down dips 17-41 c for a moment as it lands (71-85 % of its frames in tune); with the random part G2 dips 17-37 c once. The level across the part spreads 8.2 dB at `BALANCE` 0.5. The two draws agree within a cent on every note.
- verdict: verified in the model, unheard. The first whole piece of bassoon writing inside one run.
- why: n/a
- retry only if: n/a. Open: the chorale sits in C3-C4 with four G2s and one A2 / B2, the player's good register; a part that lives below C3 would meet B-230's slow low starts. The written part has no dynamics or slurs; phrasing rules (a breath's shape, the fermatas' length) are not made.
- invalidated later?: no
- links: [scripts/woodwind/bassoon_lip_player.py](../../../scripts/woodwind/bassoon_lip_player.py) (`chorale_tones`, `chorale`); `reports/woodwind/bassoon/lip_follow/player/chorale.json`; `reports/woodwind/bassoon/lip_follow/logs/s8_chorale.log` (the first run, the start rule of B-230's (a)), `s8_chorale2.log`

### B-232 The budget per note and dynamic, measured by ramps: from C3 up a third of the way to losing the note is 3-5 % of the breath or 0.1 N of lip, about 8 c of pitch; the map alone was too sparse
- date: 2026-12-12   instrument: bassoon
- hypothesis: (the handoff's step 2.2) each note's sensitivity (cents and dB per kPa, per N, per mm) and its distance to the nearest non-note, at soft / medium / loud on its practised path, give a budget that sizes every fluctuation.
- family: embouchure (FAMILIES 9)
- depth: shell reed with the pad, the live reed in Rust, closed loop on `lip-u1`; 28 notes x 3 own dynamics (0.1, 0.5, 0.9 of the practised path) = 84 cells; one draw a ramp
- method: `scripts/woodwind/bassoon_lip_player.py budget`, `reach`. First from the map (`local`: a plane through the map's neighbouring points, the distance along each dial to the nearest point that is not the same whole note in every draw). Then measured: a note held at the cell (placed, B-230), then one dial ramped away over 1.5 s (the breath to +-35 % of itself, the lip to +-1 N inside the builds' forces, the place to +-1.5 mm inside 3-7.5 mm): 458 ramps of 2.6 s. The note is lost when for 50 ms it has no pitch, is 50 c from the note or 30 c from where it was, or 12 dB under its level; the slopes are a line through both ramps' points within 0.15 kPa / 0.25 N / 0.4 mm of the practised point (pitch, level and the 1-4 kHz band from `bassoon_wobble`'s tracks). **Room = a third (`SHARE`, design) of the nearer distance to losing the note**, per dial. Between the three dynamics the slopes are linear in the note's own dynamic, the room the smaller neighbour's.
- result:
  - **The map alone does not give a budget**: at the practised embouchures (which the trims moved off the map's lines) 26 of 84 cells have no slope on the breath or the lip, and 24 no room on either (no neighbour that is not the note, or none at all). Where the map has a slope the ramps agree on the pitch (the ramps' over the map's: per N a median 1.00, quartiles 0.89-1.23, the same sign on 53 of 57; per kPa 0.96, 0.58-1.10, 45 of 57; per mm 1.05, 0.69-1.40, 71 of 77) and less on the level (medians 0.68-1.24; the breath's with the other sign on 16 of 57).
  - **The ramps' outcomes** (458): the note held to the ramp's end on 214, drifted 30 c on 218 (101 on the breath, 103 on the lip, 14 on the place), jumped to another state on 11, went silent or dropped 12 dB on 13 (all but three on the low notes: C3's, C#3's and D3's loud notes break with 0.8-1.1 kPa more breath), and 2 had no note to start from (B1's loud note on the breath's ramps).
  - **The pitch's slopes** (medians; soft / medium / loud). C3-C#4: per kPa of breath **96 / 49 / 26 c** (17-110), per N of lip **96 / 75 / 63 c** (51-136), per mm of the place 27 / 13 / 8 c. A#1-B2: per kPa 15 / 13 / 16 c, per N 17 / 19 / 31 c, per mm 14 / 14 / 11 c (B2's soft note is the upper notes' kind: 73 c per kPa). The level: per kPa +3.7 / +1.5 / +0.3 dB from C3 up and under 1 dB below; per N -1.5 to -4.2 dB everywhere (a tighter lip is softer).
  - **The room** (a third of the way to losing the note; medians). C3-C#4: the breath **0.09 / 0.16 / 0.29 kPa = 3.8 / 4.4 / 5.4 % of the breath**, the lip **0.09 / 0.12 / 0.14 N**, the place none at soft and medium (the pad is at its nearest place, 3 mm) and 0.4 mm at loud. A#1-B2: the breath 0.22 / 0.32 / 0.36 kPa (10-11 %: mostly the ramp's end, so "at least"), the lip 0.27 / 0.32 / 0.23 N, the place 0.37 mm at loud. In pitch the room is **8-9 c peak on either dial from C3 up** (the loss there is the 30 c drift, so this is the definition at work), and on the low notes 3.4 / 3.9 / 6.5 c on the breath, 5.0 / 5.7 / 7.1 c on the lip.
  - **Against the players' vibrato** (B-229: 3.4-4.5 c peak): one dial carries it inside the room from C3 up; on the low notes' soft and medium dynamics the breath alone is short on about half the cells and the lip reaches it. Against their level per cent of pitch (0.085 dB per c; the 1-4 kHz band 0.18): the static slopes give 0.02-0.05 dB per c from C3 up on either dial (the 1-4 kHz band 0.05-0.14), and on the low notes 0.01-0.07 on the breath and 0.08-0.23 on the lip. **The instrument's pitch is more sensitive than its level by 2-4 x the players' ratio from C3 up.**
  - **Cells at a regime's edge**: D2 medium (the lip's ramp loses the pitch 0.02 N up; the slope there -53 c per N) and D#2 medium (a jump 0.14 N, 0.23 kPa or 0.24 mm down). Their rooms are near zero, so the rules leave them almost plain.
  - **A side finding: a held take's start depends on the take's later gesture.** Ramps with the same plan until 1.0 s differ before it, because the live reed's build takes the take's largest press and the pad's span: at first 21 of 458 ramps had no note before the ramp (A#1 medium, B1 / E2 / F2 / G2 loud, some dials only). With the clean-start rule and the slower placement of B-230: 2.
- verdict: measured in the model; the budget is `player/budget.json` (`budget_at`: the ramps'; `budget_map_at` kept for the comparison). The rules of B-233 to B-235 read it.
- why: from C3 up the note sits on a steep, smooth pitch slope in both dials (the lip and the breath both move the pitch ~50-100 c per unit, B-218), so the budget's limit is the pitch itself; below C3 the breath hardly moves the pitch and the limits are the regime's edges.
- retry only if: n/a. Open: one draw a ramp; the low notes' rooms on the breath are the ramp's span, not a measured edge; the 30 c drift as "lost" is a choice (a wider one would give more room from C3 up).
- invalidated later?: no
- links: [scripts/woodwind/bassoon_lip_player.py](../../../scripts/woodwind/bassoon_lip_player.py) (`reach`, `reach_read`, `measured`, `budget_at`, `budget_map_at`, `local`); `reports/woodwind/bassoon/lip_follow/player/reach.json`, `budget.json`; `reports/woodwind/bassoon/lip_follow/logs/s8_reach.log`, `s8_reach_redo.log`, `s8_reach_redo2.log`, `s8_budget.log`; B-218; B-228; B-229

### B-233 Which dial carries the vibrato: each pulsed alone at 1.5, 4.1 and 14 Hz; the lip gives the players' level swing on the most cells and fits its room on all, the breath a third of their level, the place has no room
- date: 2026-12-12   instrument: bassoon
- hypothesis: (the handoff's step 2.3) the dials' answers at the vibrato's rate, against the players' ratios of level and brightness to pitch (B-229), say which of the breath, the lip, both or the place carries the vibrato; and the answers at 1.5 and 14 Hz against the static slopes (B-232) say how a slow drift and a fast flutter of each dial come out.
- family: embouchure (FAMILIES 9)
- depth: shell reed with the pad, the live reed in Rust, closed loop on `lip-u1`; C2, G2, D3, G3, A#3, C4 at soft / medium / loud = 18 cells; one draw
- method: `scripts/woodwind/bassoon_lip_player.py pulse`: a held note (placed), from 0.9 s one dial moved as a sine: the breath by 1.5 % of itself, the lip by 0.04 N, the place by 0.15 mm (each inside the budget's room where that is smaller), at 1.5, 4.1 and 14 Hz (the place at 4.1 Hz only); 144 takes of 3.3-4.8 s with a plain control per cell. The complex amplitudes at the rate of the pitch, the level and the 1-4 kHz band over the dial's, across a whole number of cycles; each over the ramps' static slope (`factors`, medians per register in `player/fluct_lip-u1.json`).
- result:
  - **Every pulsed take holds its note** (126 of 126; 1 % of frames off at most).
  - **From C3 up the pitch follows a dial as a slow ramp does**: the gain over the static slope 1.05 (breath) and 1.00 (lip) at 1.5 Hz, 1.03 and 1.02 at 4.1 Hz (quartiles 1.01-1.07, phases within 20 degrees), and at 14 Hz about the same size, lagging 15-45 degrees.
  - **Below C3 the pitch answers a moving dial more than a slow one**: at 4.1 Hz 1.4-1.9 x the static slope on either dial, leading by 15-35 degrees (C2 and G2 at soft and medium; their loud notes 1.1-1.4 x), at 14 Hz 1.2-2.8 x. The place's answer is static in both registers (0.98-1.01).
  - **The level lags**: at 4.1 Hz its size is about the static one (1.0-1.2 x from C3 up), 25-35 degrees late; at 14 Hz it is mostly gone or turned (the breath's -0.52-0.60i, the lip's 0.38-0.73i of static). So a fast flutter moves the pitch and not the level.
  - **The dials' signatures**: more breath is sharper and louder (the level within 10-45 degrees of the pitch from C3 up); a tighter lip is sharper and softer (the level 115-180 degrees from the pitch, everywhere).
  - **A dial alone as the vibrato, sized to the players' pitch swing** (18 cells; the players: level 0.71 dB peak to trough, quartiles 0.40-1.21; the 1-4 kHz band 1.5 dB, 0.8-2.6):

    | carrier | level dB p-t (quartiles) | cells in the players' quartiles | 1-4 kHz dB p-t | cells in the quartiles | the swing fits the room |
    |---|---|---|---|---|---|
    | the breath | 0.23 (0.14-0.35) | 3 | 1.29 (0.89-1.52) | 12 | 18 |
    | the lip | 0.46 (0.23-0.63) | 10 | 1.18 (0.52-2.07) | 9 | 18 |
    | the place | 1.06 (0.51-3.25) | 7 | 2.49 (1.15-9.42) | 7 | 2 |
    | the lip and the breath, half the pitch each | 0.23 (0.08-0.36) | 2 | 0.91 (0.60-1.97) | 9 | 18 |
    | the lip 0.7, the breath 0.3 | 0.25 (0.18-0.46) | 6 | 1.12 (0.55-1.98) | 9 | 18 |

    Together the two dials' level effects cancel where their pitch effects add, so "both" is the worst on the level.
- verdict: **the lip carries the vibrato in this model** (`VIB_CARRIER = ("lip", "breath")`: the lip sized to the players' pitch swing inside 0.7 of its room, the breath adding with the pitch only where the lip's room is short). Every candidate is short of the players' level swing in the median (the lip 0.46 of their 0.71 dB): the instrument's pitch is more sensitive than its level (B-232). Not a claim about which muscles a bassoonist uses.
- why: the players' level falls as the pitch rises in the middle register (B-229: -0.07 dB per cent, -119 degrees at C3-B3), which is the lip's signature here and the opposite of the breath's.
- retry only if: a source on the bassoonist's vibrato mechanism says otherwise (Pool 2004, unread, B-229), or the level's swing matters by ear.
- invalidated later?: no
- links: [scripts/woodwind/bassoon_lip_player.py](../../../scripts/woodwind/bassoon_lip_player.py) (`pulse`, `sway`, `gains_at`, `vibrato_of`); `reports/woodwind/bassoon/lip_follow/player/pulse.json`, `fluct_lip-u1.json`; `reports/woodwind/bassoon/lip_follow/logs/s8_pulse.log`, `s8_pulse_table.log`; B-229; B-232

### B-234 The vibrato's and the random part's rules, sized from the budget: on six notes the vibrato comes out at the players' pitch swing within 5 % from C3 up, the random part's pitch within 10 %, the level at a third to two thirds of theirs
- date: 2026-12-12   instrument: bassoon
- hypothesis: (the handoff's step 2.4) rules that read the budget (B-232) and the dials' answers (B-233) put the players' measured vibrato and unsteadiness (B-229) on any note, with no number per note set by hand.
- family: embouchure (FAMILIES 9)
- depth: shell reed with the pad, the live reed in Rust, closed loop on `lip-u1`; C2, G2, D3, G3, A#3, C4 at soft / medium / loud, held 3.2 s: plain, the vibrato alone, the random part alone; one draw each (54 takes), measured with `bassoon_wobble`'s measure over 1.0-3.1 s
- method: `scripts/woodwind/bassoon_lip_player.py` `vibrato_of`, `random_of`, `add_fluct`, `verify`.
  - **The vibrato**: on a note of 1.5 s or more (the measure's shortest), rising over 0.5 s around 0.63 s into the note (the players' onset; the rise's length provisional: model knowledge), 4.1 Hz with each cycle's length drawn 5 % around it (provisional: model knowledge), to the note's end. Its size: the lip's swing that gives the players' pitch swing at the note's dynamic (8.9 / 7.8 / 6.8 c peak to trough at soft / medium / loud, Iowa's) through the cell's measured slope and the register's factor at 4.1 Hz, inside 0.7 of the lip's room; the breath adds, with the pitch, only where that is short. A dial whose whole room gives under a fifth of the swing carries none.
  - **The random part**: on every note, the breath and the lip each moved by three independent noises (0.5-3.5, 3.5-8, 8-25 Hz, the measure's bands), each dial giving half the variance of real straight notes' pitch in the band (TinySOL by dynamic: 1.33 / 0.87 / 0.44 c at pp to 0.60 / 0.33 / 0.22 c at ff) through the slope and the band's factor; a dial that moves the pitch under 5 c per unit carries none; 2.5 sigma of each dial's total stays inside the room the vibrato left. The level is not a target: it follows from the slopes. One correction per band from this check (`band_gain`).
  - All randomness through `tutti.core.common.rng(seed, name)`: the oscillator's cycles and one noise stream per dial.
- result:
  - **The sizes the rules give**: the vibrato is +-0.03-0.065 N of lip from C3 up (about 1 % of the lip's force) and +-0.05-0.23 N on the low notes; the random part's slow band is 0.2-0.6 % of the breath (rms) and 5-11 mN of lip from C3 up, 0.3-4 % and 8-50 mN below. (The handoff's warning holds: from C3 up a 2 % breath waver would be 4-9 c.)
  - **The model's plain note has no unsteadiness of its own**: 0.00 c rms in every band on 14 of 18 cells (four loud notes 0.01-0.04; G3's 0.16 c in the fast band).
  - **The vibrato got**: from C3 up 6.5-8.9 c peak to trough against 6.8-8.9 asked (within 5 % on 12 of 12); C2 and G2 5.1 and 4.9 c of 6.8 at loud, 9.0 of 8.9 and 7.9 of 7.8 (C2), 11.2 of 8.9 and 9.0 of 7.8 (G2): the low notes' answer at 4 Hz differs by note and dynamic more than one factor holds (B-233). Read back at 4.1-4.2 Hz. The level's swing 0.04-1.35 dB (a median 0.39; the players 0.71), inside their quartiles on 8 of 18.
  - **The random part got** (before the correction): the pitch's rms in the slow band 0.51-1.45 c against 0.60-1.33 asked (a median 0.92 of it), the vibrato band 0.95, the fast band 1.12; the corrections kept: x 1.09 / 1.05 / 0.89. The level's rms is a median **0.29 / 0.68 / 0.44 of the players'** in the three bands (the soft notes from C3 up 0.03-0.06 dB of their 0.30).
- verdict: the rules work in the model and are sized by measurement end to end (the players' numbers, the cell's slopes, the register's factors); unheard. The level's unsteadiness is under the players' with these two dials: no dial moves the level without the pitch (B-232), so matching it would overshoot the pitch.
- why: n/a
- retry only if: the ear misses the level's motion (then a source for it is needed: the players' may come from the room, the microphone's distance or the airway, none modelled). Open: the low notes' 4 Hz answer per note; the rise's length and the rate's spread are provisional.
- invalidated later?: no
- links: [scripts/woodwind/bassoon_lip_player.py](../../../scripts/woodwind/bassoon_lip_player.py) (`vibrato_of`, `random_of`, `add_fluct`, `_oscillator`, `_band_noise`, `verify`); `reports/woodwind/bassoon/lip_follow/player/verify.json`, `fluct_lip-u1.json`; `reports/woodwind/bassoon/lip_follow/logs/s8_verify.log`; B-229; B-232; B-233

### B-235 Robustness with draws: on every note at soft, medium and loud, no note is lost to the vibrato or the random part where its plain control holds (82 of 84 cells); the low notes' vibrato had to be practised per note
- date: 2026-12-12   instrument: bassoon
- hypothesis: (the handoff's step 2.5) the rules of B-234, sized from the budget (B-232), flip no note: every note held with the vibrato and with the vibrato and the random part, several draws, against a plain control.
- family: embouchure (FAMILIES 9); players (FAMILIES 12)
- depth: shell reed with the pad, the live reed in Rust, closed loop on `lip-u1`; 28 notes x soft / medium / loud (0.1, 0.5, 0.9 of the practised path) = 84 cells, held 3.2 s: plain (1), the vibrato (3 draws), the vibrato with the whole random part (3 draws); about 1,150 takes over the rounds; 25 ms frames, the motion measured with `bassoon_wobble`'s measure over 1.0-3.1 s
- method: `scripts/woodwind/bassoon_lip_player.py robust` (`holds`, `slow_start`, `rejudge`, `_answer`, `robust_report`). A cell that loses the note with a fluctuation while its plain take holds has its budget halved (`shrink`) and is replayed; a cell whose vibrato comes out more than a tenth from the swing the rule said keeps its own answer (`vib_answer`) and is replayed; up to two rounds.
- result:
  - **The criterion's lesson.** The first version counted a take as lost when over 2 % of all its frames (from 0.12 s) were off the pitch: ten low cells were "lost" with a fluctuation and halved. Read from the takes, their off frames lie before 0.9 s in the plain takes' kind too (0.12-0.8 s: the model's slow low start, a draw of its own, B-226). **A note is lost to a fluctuation only after it has started** (the frames from 0.9 s on; the low notes' placing ends by 0.8 s); the frames before are counted apart as slow starts.
  - **The first round** (84 cells, the rules of B-234): the control holds on 82; every vibrato draw and every draw with the random part holds wherever the control does. **From C3 up the vibrato comes out within 7 % of the players' swing on 42 of 42 cells** (6.5-9.5 c peak to trough for 6.8-8.9). **Below C3 it does not**: on 30 of 42 cells it is 0.40 to 5.9 x what the rule said (A2 soft 24 c for 8.9, F#2 medium 24 c for 7.8, A#1 medium 5.9 x; the loud notes 0.66-0.80 x): the register's factor at 4 Hz (B-233) does not hold note by note.
  - **The vibrato practised by ear** (`vib_answer`, 29 low cells, 0.40-5.87; design: optimized, in `player/fluct_lip-u1.json`): the swing a held take got over the swing the rule said becomes the note's own answer at the vibrato's rate (linear in the note's dynamic between the three), and the rule sizes from it. After one or two rounds the low notes' vibrato is the asked swing within a tenth on every practised cell (A2 soft 8.9 for 8.9, F#2 medium 7.9 for 7.8, A#1 medium 7.9 for 7.8). Not practised: D2 soft (no room on either dial: no vibrato there), **D#2 medium, which beats by itself** (the plain take swings 10.5 c peak to trough at 3.5 Hz, 8.6 c rms in the slow band: a regime's edge, B-232; the ear's correction ran against the beat until the rule left out notes whose plain take swings half the vibrato or more, `VIB_OWN`).
  - **A second lesson, the start of a long note.** The replays were planned with B-230's start rule (a slow start 0.2 of the range nearer is taken); on three low cells (A2 soft, G2 loud, E2 loud) 7 of 18 takes were the octave from the start or off the note for a second, while their controls, planned with clean starts only, held. **A slow start is a short note's**: a note of two attacks' length (hold + move) or more starts clean and travels (`START_LONG`). It changes 12 held cells' starts and no tone of the twelve phrases or the chorale (B-230, B-231 stand).
  - **The final state** (the clean start for long notes, the practised vibrato, the random part with the dynamic's wander of B-236): **the control holds on 82 of 84 cells; every vibrato draw holds on those 82; every draw with the vibrato and the whole random part holds on those 82.** One cell needed its budget halved: **D3 loud** (one draw of three silent with everything on: its loud note breaks with 0.8-1.1 kPa more breath, B-232; halved, 3 of 3). The vibrato's pitch swing is a median 1.00 of the players' (quartiles 0.99-1.01) at 4.0 Hz, its level swing 0.43 dB peak to trough (the players 0.71). Takes that hold but start slowly: plain 3 of 84, vibrato 9 of 252, everything on 14 of 252 (low notes; C#3 loud once).
  - **The two cells whose control fails**: A#1 loud (5 % of its frames off at 1.0-1.4 s in every take alike: still starting) and A#2 loud (the octave from the tongue in the plain take and three vibrato draws, which start alike; on the note in 3 of 3 and 2 of 3 draws with the random part, which changes the start's draw). Both are the start, not the fluctuation.
- verdict: verified in the model with draws, unheard: **no note is lost to the vibrato or to the random part where the plain note holds**, with one budget halved by the rule. The fluctuations are sized by rule end to end; the per-note answers below C3 are practised, not set by hand.
- why: from C3 up the dials move the pitch statically at 4 Hz (B-233), so the budget's slope sizes the swing; below C3 the reed's answer at 4 Hz depends on the note and the dynamic (1.4-1.9 x static on the pulse's two notes, and wider here).
- retry only if: n/a. Open: why the low notes answer a 4 Hz lip more than a slow one, note by note (a slow mode of the reed and the pad?); D#2 medium's own beat; A#2 loud's and A#1 loud's starts (the attack work: [BASSOON_ATTACK_HANDOFF.md](../BASSOON_ATTACK_HANDOFF.md)); three draws a cell.
- invalidated later?: no
- links: [scripts/woodwind/bassoon_lip_player.py](../../../scripts/woodwind/bassoon_lip_player.py) (`robust`, `holds`, `slow_start`, `rejudge`, `_answer`, `answer_of`, `gains_at`, `Player.placed`); `reports/woodwind/bassoon/lip_follow/player/robust.json`, `fluct_lip-u1.json` (`vib_answer`, `shrink`); `reports/woodwind/bassoon/lip_follow/logs/s8_robust_round0.log` (the first round), `s8_robust_report0.log` (it re-read), `s8_robust_resume.log` (the practice, with the short-note start), `s8_robust_final.log`, `s8_robust_final2.log`; B-230; B-232; B-233; B-234

### B-236 The dynamic's own wander: a random walk along a note's in-tune path gives the level's unsteadiness without the pitch's; the slow band's level 0.29 -> 0.97 of the players'
- date: 2026-12-12   instrument: bassoon
- hypothesis: (the user, during the session: "if the level is steadier than a real player, this seems like a thing we could modify right? What randomness could we add to match a human players unsteadiness?") B-234's random part moves the breath and the lip independently and stops at the players' pitch unsteadiness with the level at a third to two thirds of theirs. Moved against each other on the pitch (more breath, a looser lip) the two dials' pitch effects cancel and their level effects add: that direction is the note's practised path. A small random walk of the note's own dynamic along the path is the level's missing unsteadiness (a player's ear holding the pitch while the support wanders).
- family: embouchure (FAMILIES 9); players (FAMILIES 12)
- depth: shell reed with the pad, the live reed in Rust, closed loop on `lip-u1`; C2, G2, D3, G3, A#3, C4 at soft / medium / loud, held 3.2 s, one draw; five passes of 18 takes; then on all 84 cells with draws (B-235's final state)
- method: `scripts/woodwind/bassoon_lip_player.py` `wander_of`, `verify-level` (`--refine`, `--check`), kinds `randlevel` / `vibrandlevel`. A third noise (its own stream, `rng(seed, "bassoon player dynamic")`) in the slow and the vibrato band moves the note's dynamic; the breath, the lip and the place follow the path's tangent there. Its size per band: the players' level rms (TinySOL by dynamic, B-229) less what the independent noises give by the slopes, over the level's slope along the tangent. Limits: its own pitch by the slopes under a third of the band's pitch unsteadiness (`WANDER_C`), 2.5 sigma inside the usable range's nearer end, 5 % of the range at most; none in the fast band (the level does not answer a dial at 14 Hz, B-233). One correction per register and band from the check (`level_gain`), refined once.
- result:
  - **A first version, kept as a lesson**: sized by the practised table's level slope with no limit on the pitch, the wander doubled the pitch's unsteadiness where the path is flat in level (G3 medium 0.85 -> 2.12 c rms in the slow band, C2 loud 0.52 -> 1.25) and gave a third of the level asked elsewhere (the table's slope at the soft end is 1.5-2 x the measured one). Sized through the budget's measured slopes along the tangent, with the pitch limit, both are gone (G3 medium 1.03 c, C2 loud 0.53).
  - **The level's unsteadiness over the players'** (medians of 18 cells; slow / vibrato band / fast): without the wander 0.29 / 0.68 / 0.44 (B-234); **with it 0.97 / 1.52 / 0.79**. From C3 up the slow band is 0.29-0.32 dB rms at soft (the players 0.30), 0.14-0.22 at medium (0.14), 0.03-0.08 at loud (0.06); G3 medium keeps 0.02 (the pitch limit: its path there is the two-branch zone, B-228). Below C3 the independent noises already give most of it (G2 0.29 of 0.30) or the pitch limit holds the wander back (C2 0.17 of 0.30).
  - **The pitch stays the players'**: 1.02 / 1.06 / 1.13 of their rms with the wander on (1.0 / 1.0 / 1.1 without).
  - **The vibrato band's level is 1.5 x the players'** (0.20 dB rms for 0.13 at soft): halving that band's own noise changed nothing (1.56 -> 1.52), so it is the slow band's noise reaching over its edge (second-order band filters). A steeper filter would separate them; left.
  - **The corrections**: C3 up x 1.88 (slow), x 0.40 (vibrato band); below C3 x 1.63, x 0.33 (the floor). The slow band needs twice what the slopes say: the level answers a slow walk along the path with about half the ramps' static slope (not understood).
  - **The sizes**: the dynamic's rms is 1-4 % of the note's range at soft and medium from C3 up (D3 soft: 2.2 %, the breath 2.7 % and the lip 57 mN moving against each other on the pitch), 0.2-0.6 % at loud.
  - **With draws** (B-235's final state, all 84 cells, the vibrato and the whole random part): every draw holds where the control does, after D3 loud's budget was halved.
- verdict: verified in the model, unheard. **The level's slow unsteadiness now matches real straight notes with the pitch unchanged**; the fast shimmer (8-25 Hz) cannot come from the embouchure in this model and is left at 0.8 of the players' (it would need breath noise in the flow: BASSOON_ATTACK_HANDOFF.md step 3). The listening set carries the random part with and without the wander (B-237).
- why: the practised path is the line of in-tune notes from soft to loud, so a move along it is the one direction in the dials where the level changes and the pitch does not.
- retry only if: n/a. Open: the vibrato band's excess (the band filters); the slow band's factor of two; the wander on the place where the path uses it (the low notes' loud ends).
- invalidated later?: no
- links: [scripts/woodwind/bassoon_lip_player.py](../../../scripts/woodwind/bassoon_lip_player.py) (`wander_of`, `verify_level`, `add_fluct`, `render`); `reports/woodwind/bassoon/lip_follow/player/verify.json`, `fluct_lip-u1.json` (`level_gain`); `reports/woodwind/bassoon/lip_follow/logs/s8_verify_level.log` (the first version), `s8_verify_level2.log`, `s8_verify_level3.log`, `s8_verify_level_refine.log`, `s8_verify_level_check2.log`; B-229; B-232; B-233; B-234; B-235

### B-237 The fifth session's listening set: swells and phrases plain / with the vibrato / with the random part / with the dynamic's wander, the chorale four ways; screened, unheard
- date: 2026-12-12   instrument: bassoon
- hypothesis: (the handoff's closing step) a listening set at -20 LUFS, plain / vibrato / vibrato with the random part, on swells and phrases, screened with the describer before the user listens.
- family: players (FAMILIES 12); embouchure (FAMILIES 9)
- depth: shell reed with the pad, the live reed in Rust, closed loop on `lip-u1`; 36 takes of 6.3-12 s and the chorale's four of 20.6 s, one draw each (the chorale's first draw)
- method: `scripts/woodwind/bassoon_lip_player.py listen-render` (the takes), `listen` (the files at -20 LUFS over the whole file, a README.txt of each take's numbers, `tutti/woodwind/describe.py` on single notes whole and on every phrase note of 1 s or more), `chorale --kinds tongued_randlevel`. Swells (soft 0.7 s, to loud 2.5 s, 0.7 s, back) on E2, A2, D3, G3, A#3; `long_tones` (D3 medium, G2 soft, A3 medium loud, tongued); `melody_slow` (slurred, three long notes): each plain / `vib` / `vibrand` / `vibrandlevel`. `fifths_slurred`, `scale_tongued_medium` (no note long enough for a vibrato): plain / `vibrand` / `vibrandlevel`; the scale also at `BALANCE` 0 and 1. The chorale (B-231) tongued, legato, tongued with the random part, tongued with the random part and the wander.
- result:
  - **40 files** in `reports/woodwind/bassoon/lip_follow/player/listen/`.
  - **The swells**: 17.2 (E2), 22.3 (A2), 19.6 (D3), 15.1 (G3), 21.3 dB (A#3), the same within 0.2 dB with the vibrato and the random part; E2, A2, D3, A#3 within 12 c at every tenth of the dynamic both ways, no frame off the note. **G3 comes down 32-46 c sharp at the sixth and seventh tenths in all four kinds, the plain one too** (its loud end's two branches, B-227 / B-228), 9 % of its frames off the note with the random part.
  - **The phrases**: every note's median within 5 c but G3 in `melody_slow` (-12 c, steady, all four kinds). The slur up to the long A3 in `melody_slow` opens with 0.18-0.23 s the describer calls a warble (plain, `vib`, `vibrandlevel`) or a squeak at the onset (`vibrand`); the note is then whole (1.6 s). **The first note of `fifths_slurred` (a tongued C2) starts slowly**: in tune 94 % of the note plain, 56 % with the random part (28 % off the note), 72 % with the wander: a start is a draw (B-235), the low notes' attack (OPEN A12).
  - **The balance**: at 0 (each note at the same share of its range) G3 sits 9 c flat; at 1 (one common level) C3 is 11-12 c sharp; at the default 0.5 every note within 2 c.
  - **The chorale with the wander**: 36 of 36 notes, a median 1.4 c, the worst +6 c, the slowest start 0.11 s, the level's spread 8.3 dB (one draw; without it B-231).
  - The describer: `note` on every screened note but E2's swell (`below`, its word for the low bassoon notes here).
- verdict: rendered and screened, **unheard**. Nothing a default.
- why: n/a (a listening set).
- retry only if: n/a. The preview files made during the session (`player/listen_preview/`, some before the low notes' vibrato was practised) are deleted: this set replaces them.
- invalidated later?: no
- links: [scripts/woodwind/bassoon_lip_player.py](../../../scripts/woodwind/bassoon_lip_player.py) (`listen_jobs`, `listen`, `chorale`); `reports/woodwind/bassoon/lip_follow/player/listen/README.txt`, `listen.json`, `chorale.json`; `reports/woodwind/bassoon/lip_follow/logs/s8_listen_render.log`, `s8_chorale3.log`, `s8_listen.log`

---


## Shared (X-0xx: the reeds' Fable work; X-1xx: oboe ideas run in the bassoon's period; X-2xx: the reed lab's oboe and clarinet probes)

### X-001 Fable R1: the oboe's low attacks (with clarinet R3 in the same handoff)
- date: 2026-12-02/03   instrument: shared (oboe part)
- hypothesis: Why A#3 / B3 / C4 settle in 65-150 ms and re-attacks flip an octave.
- family: the reed's own loss; stiffness; embouchure; the passive path (hole loss); reed volume; tuning / design (harmonicity)
- depth: lumped reed (plus linear stability analysis)
- method:
  - `tutti/woodwind/fable/reeds.py` (LSA), `scripts/woodwind/fable_oboe_lowgrid.py`, `scripts/woodwind/fable_reed_demo.py`.
  - Grids in `reports/woodwind/fable/r1/*.json`.
  - Bench measure, two finger seeds. The user heard the demo.
- result (`docs/fable/REEDS_FINDINGS.md`, R1; `reports/woodwind/fable/r1/README.md`, "Measured"):
  - LSA on A#3 at 3825 Pa: resonances 1 and 2 decay (-216 / -289 dB/s); the 4th grows (+874 dB/s at 895 Hz, -76 c).
  - Hypotheses, one at a time:
    - (1) hole viscous loss: no effect (8 vs 9 of 60);
    - (2) a stiff damped reed: settles 4-8 ms after the tongue but lands in at most 15-20 of 36;
    - (3) p_M 5-8 kPa: "0/36 at <=7 kPa, 35/36 at 9-13";
    - (4) tongue release 0.5-2 ms best;
    - (5) f2/f1 ratio 1.94 / 1.98 / 2.01-2.02 / 2.03-2.04 gives ok 0-7 / 15-20 / 21-29 / 11-22 of 36;
    - (6) reed volume: no effect.
  - The demo variant (2.8 kHz, Q 1.4, 11.5 kPa, opening over 2 ms, upper joint +0.8): "A#3, B3 and C4 alone: 0 of 72 ok on the main oboe, 66 of 72 on the variant"; `low_held` "9 of 40 / 2" vs "38 of 40 / 0".
- verdict: inconclusive (a demonstration, not an instrument). Later corrected by Fable itself.
- why: A lightly damped 1397 Hz, Q 2.9 reed destabilizes a high resonance first. The low notes are blown at the static flow maximum. The tube's exact harmonicity matters.
- retry only if: The tube is refitted into the harmonicity window (never done).
- invalidated later?: Yes, partly (`docs/fable/REEDS_FINDINGS.md` corrections after the listening):
  - the variant's C4 reads "+7 to +8 dB off-harmonic (main -34)";
  - D#4 sounds its octave;
  - "the bench's ok overstated it";
  - +0.6 best on held notes (44/60, 2 wrong, 3/20 held failing);
  - pp-f only +0.2-0.3 dB on A#3-C#4.
- links: [docs/fable/HANDOFF_REEDS.md](../../../docs/fable/HANDOFF_REEDS.md); [docs/fable/REEDS_FINDINGS.md](../../../docs/fable/REEDS_FINDINGS.md); [reports/woodwind/fable/r1/README.md](../../../reports/woodwind/fable/r1/README.md); VST Experiments 18e7120f

### X-002 Fable R2: the second register and the holes' viscous loss
- date: 2026-12-03   instrument: shared (oboe part)
- hypothesis: The open holes' boundary-layer loss weakens the under-resonance that C#5-G#5 visit.
- family: the passive path (holes, chimneys)
- depth: passive
- method: `scripts/woodwind/fable_oboe_holevisc_demo.py`, `scripts/woodwind/fable_oboe_register_lsa.py`; bench measure. The user heard it.
- result (`reports/woodwind/fable/r2/README.md`, "Measured"):
  - `mid_tongued_scale` ok, main vs holevisc: pp 13 vs 19, mp 24 vs 23, mf 25 vs 25, f 24 vs 26.
  - "It weakens the first register's resonance ... by 6-10 dB".
  - REEDS_FINDINGS: "a third of R2".
- verdict: adopted (heard) as O-011
- why: The loss cuts the under-resonance.
- retry only if: n/a
- invalidated later?: No.
- links: [reports/woodwind/fable/r2/README.md](../../../reports/woodwind/fable/r2/README.md); [docs/fable/REEDS_FINDINGS.md](../../../docs/fable/REEDS_FINDINGS.md)

### X-003 Fable's parameter audit (R4 and the lipped recovery)
- date: 2026-12-02/03   instrument: shared
- hypothesis: Which reed parameters are sourced, and why pp ~ f.
- family: the flow law, film, leak, Bernoulli; embouchure (opening)
- depth: lumped reed (analysis)
- method: Reading the engine against the papers.
- result (`docs/fable/REEDS_FINDINGS.md`, parameter audit):
  - "lipped rest opening 0.87-1.54 mm²" is a guess.
  - Flow max at p_M/3.36 with lips vs p_M/4.1 without: the staple's recovery is lost ((S/S_c)² 0.6 -> 0.08).
  - The low notes' breath gamma 0.29-0.31 sits exactly at the static flow max (3.87 kPa).
  - The reed's 1397 Hz, Q 2.9 is unsourced.
  - The tube's first peak sits under the second by 4.1-4.3 dB (Benade: 4-5 dB), "right".
  - R4 not worked.
- verdict: inconclusive (an audit)
- why: The lips modelled as a shrunk slit lose the recovery.
- retry only if: Record gives none. (proposed) Test the lost recovery on its own (e.g. `scaled_sc` on the instrument, not only the cone).
- invalidated later?: No.
- links: [docs/fable/REEDS_FINDINGS.md](../../../docs/fable/REEDS_FINDINGS.md)

### X-101 Both double reeds lose the register at "the real reed's operating point"
- date: 2026-12-07   instrument: shared
- hypothesis: (synthesis) the oboe's and bassoon's reeds, put where the real reed works, both leave the register.
- family: embouchure (operating point); players and searches
- depth: lumped reed (aggregate)
- method: synthesis in reports/woodwind/bassoon/reed_lab/README.md "What it says".
- result: "The bassoon and the oboe agree: put at the real reed's operating point, our reed loses the register, whether it gets there by the lips (pM), by the slit's flow, or with a listening player. A real reed holds it. Every one-number change to the reed (resonance, damping, opening law, flow law, operating point) has now been tried on both instruments."
- verdict: verified (as a within-model finding; the "real operating point" itself is model-inferred)
- why: unknown; led to the two-rate reed and then the deep reed.
- retry only if: a distributed (shell) reed is coupled (BASSOON_DEEP_REED_PLAN).
- invalidated later?: partly: the oboe's "nearly shut" operating point was the Bernoulli artifact; on the corrected (viscous, never-shut) point the oboe still jumps (O-137, O-155), so the conclusion survives for the oboe.
- links: [reports/woodwind/bassoon/reed_lab/README.md](../../../reports/woodwind/bassoon/reed_lab/README.md)

---

### X-201 Reed lab side probe: the oboe's listening player at the nearly-shut point
- date: 2026-12-07   instrument: shared (run on the oboe, for the bassoon's plan)
- hypothesis: a player's correction (feedback.Player) holds the register the open loop loses at the nearly-shut point.
- family: players and searches (listening player)
- depth: lumped reed (the oboe's reed)
- method: `scripts/woodwind/oboe_shut_player.py` -> `reports/woodwind/oboe/reed_response/shut_player.json`; E4, G4, A4, C5, E5, A5 at mf, 2 seeds; m0.15 (R2's point), m0.3vs1.
- result: "today | 12 / 12 ..."; "m0.15 (mean 0.11 S0, shut 46 %) | 0 / 12 | 0 / 12 | 2 / 12 (A5 only) | 3 / -0.11 / 0 %"; "m0.3vs1 (mean 0.22, shut 0 %) | 0 / 12 | 0 / 12 | 4 / 12 (G4, A5)". "The player rescues three times a note and never hears its note ... A player's correction doesn't hold the state" (reed_lab/README.md "Side probe").
- verdict: falsified
- why: "Its rescue opens the reed ~10 %, which isn't enough, and opening it far enough is leaving the nearly-shut point."
- retry only if: record gives none.
- invalidated later?: no.
- links: [reports/woodwind/bassoon/reed_lab/README.md](../../../reports/woodwind/bassoon/reed_lab/README.md) "Side probe"; [reports/woodwind/oboe/reed_response/shut_player.json](../../../reports/woodwind/oboe/reed_response/shut_player.json)

### X-202 Design 0.6: the two-rate reed on the oboe
- date: 2026-12-07   instrument: shared (oboe run, bassoon design)
- hypothesis: the two-rate reed holds the oboe's E4-A5 at its nearly-shut points.
- family: lag, two-rate, viscoelastic response
- depth: lumped reed (two-rate; the oboe's `ve` hook)
- method: `oboe_reed_response.py summary2 --src two_rate.json --pernote` (108 held notes) -> `reports/woodwind/oboe/reed_response/two_rate.json`.
- result: "a 2, tau 0.1 ms | 0.15 / 0.25 | **3 / 4** | -8.0 / -5.7 | +17.1 / +15.7 | -19.0 / -18.0"; "every two-rate reed | today's | 0 (silent)"; "**inconclusive, leaning negative for the oboe's E4-A5 problem.**" (REED_LAB_DESIGN.md 0.6).
- verdict: inconclusive (leaning negative)
- why: "the oboe's fault is a fundamental too strong and a missing 1-2 kHz formant, and both get worse".
- retry only if: the bassoon's ear verdict is positive (design 6: "The oboe comes after the bassoon's ear verdict").
- invalidated later?: no.
- links: [docs/fable/REED_LAB_DESIGN.md](../../../docs/fable/REED_LAB_DESIGN.md) 0.6; [reports/woodwind/oboe/reed_response/two_rate.json](../../../reports/woodwind/oboe/reed_response/two_rate.json)

### X-203 Design 0.7: Avanzini & van Walstijn's reed replicated, then given human lips
- date: 2026-12-07   instrument: shared (a clarinet reed as method)
- hypothesis: a lip with mass makes a reed two-rate; their massless lip doesn't.
- family: lip damping / lip tissue (mass); lag, two-rate
- depth: lumped reed (1D distributed bar, frequency domain)
- method: `scripts/woodwind/reed_lip_bar.py` (~70 s) -> `reed_lip_bar` results `reports/woodwind/bassoon/reed_lab/lip_bar.json`; the user's copies of Avanzini & van Walstijn 2004 / van Walstijn & Avanzini 2007.
- result: replica: "bare reed's first resonance | 1411 Hz | 1405-1408 Hz"; stiffness per area "0.74 / 0.78 / 1.00 / 1.29 / 2.02 | 0.75 / 0.75 / ~1.0 / ~1.3 / ~2.1"; "small-signal resonance at 1000 Pa | 1850 Hz | 1890-1910 Hz"; "its half-power width | 2073 rad/s | 2750-3100 rad/s" (V0: damping 30 % low, fail). Lips: "**human, small tension** ... | 122 | +1.9 | +2.4 | **-10.7** | -5.7 | -3.0 | +1.5"; "the same without its mass | ... -0.9 ..."; "**It is the lip's mass that holds the blade, not its damping**"; "The limit is the reed's. Pinning the blade at the lip stiffens this reed 3.6 x" (REED_LAB_DESIGN.md 0.7). Their papers' finding: "a one-mass reed with the distributed reed's static stiffness law reproduces the distributed reed" (reed_lab/README.md "The lip as a body").
- verdict: verified (on a clarinet reed: statics within 4 %, damping 30 % low)
- why: the lip's mass, not damping, holds the blade at 400-1000 Hz.
- retry only if: n/a; the bassoon's blade version is V8 (B-069, failed).
- invalidated later?: its transfer to the bassoon failed at V8 (B-069).
- links: [docs/fable/REED_LAB_DESIGN.md](../../../docs/fable/REED_LAB_DESIGN.md) 0.7; [scripts/woodwind/reed_lip_bar.py](../../../scripts/woodwind/reed_lip_bar.py); [reports/woodwind/bassoon/reed_lab/lip_bar.json](../../../reports/woodwind/bassoon/reed_lab/lip_bar.json)

### X-204 A real oboe reed seen vibrating: Fuks & Sarvat's stroboscopic frames, traced by hand
- date: 2026-12-10   instrument: shared (an oboe reed; read for both double reeds)
- hypothesis: (the user: "It look like a mouth with the left corner bent downwards and the right corner bent up") the real reed's tip shape through a cycle differs from our reeds' (the bassoon shell's self-similar lens; the oboe's lumped reed has none).
- family: reed closing, contact, seam, slit geometry (a measured reference)
- depth: measure/tool (images)
- method: web: https://www.youtube.com/watch?v=jHvx8EJQFd0 (L. Fuks and M. A. Sarvat, videostroboscopy; the reed sucked from the bore's end, no lips; G#4, 415 Hz; "6 sequential photograms", "about 2.1 milliseconds"); seven screenshots by the user in docs/woodwind/double_reed/high speed camera oboe reed/ (README there); four edges and the corners traced by the user with `scripts/woodwind/reed_trace_tool.py`; `scripts/woodwind/oboe_reed_frames.py` levels each frame on its corners -> `reports/woodwind/oboe/reed_frames/frames.json`, overlay.png. Units: the corner-to-corner width w (~7 mm on an oboe: provisional, model knowledge).
- result: the slit's centre line sits ~3 deg off the corner line in every frame, the shut one included (-2.5..-3.9 deg; +12..+22 x 1e-3 w at u 0.1, -22..-40 at u 0.9): a built-in twist of this reed, not motion. The gap's area 2.3 / 10.8 / 13.0 / 12.0 / 15.1 / 35.8 / 73.0 x 1e-3 w^2 (frames 1-7); widest a centred, sine-like lens (gap 0.13 w at u 0.45, open u 0.07-0.94); nearly shut (frames 2-5, 0.15-0.2 of the widest area) a thin slit open over much of the width and lopsided (centroid u 0.38-0.49; frame 5 shut from u 0.8). Tracing noise ~2-3 x 1e-3 w (frame 1).
- verdict: verified as shapes per frame (each frame levelled and scaled on its own corners, so the user's by-eye cropping doesn't matter); no timing: the user took a screenshot "where I thought the image changed", so the frames are not equidistant and the area sequence is not a waveform
- why: n/a
- retry only if: n/a
- invalidated later?: no
- links: [reports/woodwind/oboe/reed_frames/frames.json](../../../reports/woodwind/oboe/reed_frames/frames.json); [docs/woodwind/double_reed/high speed camera oboe reed/README.md](high%20speed%20camera%20oboe%20reed/README.md); O-136 (the viscous re-inversion: never shut, 0.16-0.46 S0); B-182, B-183
