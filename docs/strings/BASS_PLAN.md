# The double bass

Started 2026-12-09 (the user: "build the double bass now; use everything we learned for the cello and
the violin; source what you can, infer the rest; anything uncertain goes to my ears, with a real
example beside it"). Worktree `../Tutti-bass`, branch `bass` off main 63ddd8a. The plan it follows is
docs/strings/BOWED_STRINGS_PLAN.md "The double bass" (DB1-DB6) with the user's decisions of
2026-12-08: orchestral only; arco, then orchestral pizzicato (no slap); steel strings; four strings
and the C extension; a German bow; Beethoven 9's recitative and Mahler 1 iii's solo as test pieces;
in data gaps any value may move, judged by ear beside a real bass.

## Status

See the end of this file ("Session 1").

## The build

`tutti/strings/bass/bass.py`: the violin's engine (`engine.simulate`, the Rust loop) and the
cello's player (`player.perform` under `bass.playing()`, as `cello.playing()`), with the bass's
strings, body, bow and hand. Its own package (not `tutti/strings/violin/`): the cello's and the
violin's caches hash that folder's syntax trees, so the bass's edits leave them alone.
`tutti/strings/bass/reference.py`: the three real basses.

### References (three, the cello's lesson)

| name | what | dynamics |
|---|---|---|
| `iowa01` | Iowa MIS, a Wurlitzer upright bass, 2001, KM 84 at 5 ft, anechoic, mono | arco, pizz: pp / mf / ff |
| `iowa12` | Iowa MIS 2012, an Anton Krutz bass, Earthworks at 5 ft, anechoic, 24 bit | arco, pizz: pp / mf / ff; the C extension's C1-Eb1 |
| `phil` | the Philharmonia Orchestra's bassist, mp3, close and dry-ish | arco notes ppp-ff (0.25-1.5 s), phrases, articulations |

In `real instrument samples/` (untracked): `Iowa MIS double bass[ pizz| 2012]/`,
`Philharmonia strings/double bass/`. URMP has one bass stem (38 Jerusalem): not used yet.

### The strings (DB1)

- Thomastik Spirocore 3885 orchestra medium (TI): G 30.5, D 31.0, A 32.0, E 33.0 kg on Guettler's
  1.06 m; the mass per length from tension, length and pitch: 42.4 / 23.1 / 12.6 / 6.9 g/m, inside
  Guettler's ranges. Impedances E 3.7, A 2.7, D 2.0, G 1.45 kg/s (the cello's A 0.56).
- Bending stiffness: none published for spiral cores. Fitted per string to both Iowa basses'
  open-string plucks (inharmonicity, `scripts/strings/bass_strings.py`,
  `config/strings/bass/stiffness.json`); the first guess, Desvages' half-radius steel core on
  the community gauges, is in `bass.STRINGS`.
- Losses: no bass string measured. The cello's Valette coefficients were tried first and made the
  bowed tone ~30 dB dark above 1.5 kHz (the stiff bass strings' bending loss, T60 0.03 s at 3 kHz).
  Now two T60 points per string from Iowa's open plucks, octave band by octave band
  (`scripts/strings/bass_band_decay.py`): 500 Hz E 0.73 / A 1.30 / D 2.32 / G 4.18 s, 2 kHz
  A 0.38 / D 0.21 / G 0.54 s. The open E's 2 kHz point is 0.05 s (design: Iowa's pluck says
  ~0.3 s, but there the bowed open E double slips at pp and ff; see Session 1).
- Torsion: off, as the cello (WSW10's E1 numbers kept for later).

### The body (DB2)

Guettler, Buen & Askenfelt 2008 (GBA08, Fig. 7) is the one absolute bass mobility found: a large
5-string bass on its endpin on a stage floor, 20-500 Hz. Its peaks are the signature modes, each
mass from Q / (omega |Y|): A0 63 Hz Q 9 3.3 kg, T1 94 Hz Q 13 1.4 kg, 119 Hz Q 19, 237 Hz Q 21. The
statistical modes from 140 Hz, 20 Hz apart, Q 21, a mean mass 2.5 kg (provisional, from GBA08's
plate-peak heights). The bridge: first A82's ~90 g, its top 34 g rocking at 670 Hz; that put a
+12-17 dB hump at 630-1000 Hz over A82's shape. Now the top 60 g at 550 Hz, Q 1 (design: the
heaviest, most damped top that keeps GBA08's 125-500 Hz within 3 dB; above it +0-6 dB over A82 to
1.6 kHz). Checked by `scripts/strings/bass_body_check.py` (GBA08's bands to 500 Hz, A82's shape
above). The radiation fitted to the three references' consensus (`config/strings/bass/radiation.json`).

### The bow and the player (DB5, DB6)

- The cello's player and its lessons (the lean by dynamic, the stop's force, Guettler's attack per
  string, the bow not slowed at crossings, the thermal "g04" law and rosin x 0.25).
- Forces: the cello's map on the impedance ratio (the bass's G over the cello's A, x 2.56: mf
  ~3.2 N on the G); the bow's place the cello's share of the string (110 mm at mf, beta 0.104,
  inside Pantelić's 1/26-1/6).
- The German bow: no measurement (README topic 4): 140 g, 0.56 m of hair, 250 hairs
  (provisional, model knowledge); the hair played flat, an 18 mm ribbon (design: the open E's
  probe, Session 1).
- The force's lean per string: the cello's scaled Z0^(p-1) is off (`FORCE_Z_POWER` 1): the probe
  (`scripts/strings/bass_force_probe.py`) puts the open E's window at 8-12 N, the A's 5.6-7.5,
  D and G 3.2-3.4 N, so the plain impedance ratio already leans the low strings enough.
- The hand: Simandl's 1-2-4 (a whole tone a position; `bass.finger_of`), the unison with the next
  open string (a fourth) played open in the low positions (`bass.place`).
- Vibrato: Mick 2025's 40 bassists (abstract): 5.17 Hz, 19 cents (taken as the whole swing: 9.5 c
  either side).
- Pizzicato: the cello's pluck, a wider pad and a longer slip, plucked 0.20 m from the bridge
  (provisional; Iowa's pizz is the check).

## Session 1 (2026-12-09)

Built DB1, DB2, DB5, DB6 and a first pizzicato: four strings, no C extension yet.

**The strings.** Spirocore tensions on 1.06 m (`bass.STRINGS`), stiffness fitted to both Iowa basses'
open plucks (`config/strings/bass/stiffness.json`: EI E 1.12e-2, A 3.81e-3, D 2.97e-3, G 2.59e-3
N m^2; the E's core guess was 3.5 x too stiff), tuned by the bow (`config/strings/bass/tuning.json`:
bowed within 0.7 c). The losses are Iowa's octave-band pluck decays (see "The strings").

**The body.** GBA08's four signature modes and a statistical field: 2.0 dB rms against GBA08's absolute
mobility (63-500 Hz); the bridge top 60 g / 550 Hz / Q 1 (see "The body"). Radiation fitted to the
three references (`scripts/strings/bass_tone.py fit`): held-note third-octave LTAS rms against each
reference pp 5.9 / 5.9 / 6.6, mf 6.2 / 6.1 / 5.5, ff 6.5 / 6.8 / 6.3 dB (iowa01 / iowa12 / phil); the
references among themselves 3.7-6.6 dB. Left at mf: 63 Hz ~9 dB under the references, 630 Hz +8-14 dB
over, 2.5 kHz +4-8 dB, 6-10 kHz 10-20 dB under. E1's fundamental -14.6 dB re its strongest partial
(Askenfelt: ~-20).

**The bow.** The tone set (`bass_tone.py`, held notes over the range): Helmholtz pp 89-94 %, mf
99-100 %, ff 94-98 %; held pitch median |c| 5.5-6.9. The open E was the hard note: it slipped twice a
period from rest at Iowa's 2 kHz loss on every seed, force and place (`bass_open_e_probe.py`). Fixed
by design, not by a source: the E's 2 kHz T60 0.05 s (6 x under Iowa's bound), and the hair flat
(18 mm). The user asked whether players tilt the bow onto the hair's edge: probed, a tilted 6 mm
ribbon is worse on the open E, the flat wide ribbon better (24 mm 3 / 3 seeds at ff, 18 mm 2 / 3).
Open: the bowed E's missing damping is likely the bow's (the hair's compliance, the ribbon), not the
string's.

**An instability, found by the first listening set.** The E's two loss points (0.73 s at 500 Hz from
Iowa, 0.05 s at 2 kHz) made the scheme's sigma0 negative (-3.1 /s): the E grew e^3t whenever the bow
left it, and every phrase blew up (235-892 dB). The single-note tone set never showed it (each note
bowed throughout). The E's 500 Hz point is now 0.5 s (sigma0 +1.65), and `bass.grids` refuses a
negative sigma0.

**pp.** At vel 0.15 the open E and A slipped twice a period at the map's force; `bass.PP_LEAN` 1.7
(design, the probe's window). After both fixes, the tone set re-rendered and the radiation refitted
(air / plate / stat / slope in `radiation.json`): Helmholtz pp 94 / 94, mf 100 / 100, ff 95 / 98
notes; held |c| median 5.8-6.1; LTAS rms against iowa01 / iowa12 / phil pp 5.5 / 6.2 / 6.5, mf 6.1 /
5.9 / 5.6, ff 6.2 / 6.2 / 6.5 dB (the references among themselves 3.7-6.6). The band numbers above
are from before.

**Pizzicato** (`bass_pizz.py --dyn mf`, 16 notes): T20 model over Iowa 0.68 open, 0.82 stopped; the
first 100 ms's centroid +0.22 harmonics over Iowa's. The two Iowa basses differ by up to 5 x on single
notes' T20.

**Listening set** (`scripts/strings/bass_listen.py`, reports/strings/bass/listen/, -20 LUFS, dry and
`_plate`): open_strings, scale_e, swell_a1, legato_d2, frere_jacques (Mahler 1 iii's tune from memory,
no mute), pizz_open, pizz_walk; references ref_iowa01 / ref_iowa12 open strings and pizz, ref_phil
swell and legato. Every note's held half Helmholtz in every take; the starts of 8 notes of 73 slip
1.08-1.16 times a period (the classifier's window first ended at the next onset: detached notes'
gaps read "raucous"; it now ends at the release). Awaiting the ear.

### Open

- The open E's damping at the bow (above); the E's losses are design, not Iowa's.
- The radiation's remaining gaps: see Session 2.
- The C extension (DB3): built 2026-12-10, on by default since heard ("The C extension" below).
- The mute (Mahler 1 iii is con sordino), Beethoven 9's recitative.
- Pizzicato against Iowa (`bass_pizz.py`).

## Session 2 (2026-12-09): the bowed tone's colour

The user: the pizzicato is closest; the bowed notes "nasal", short of the "really rich low end" of the
Philharmonia bassist's legato phrase (`double-bass_A1_phrase_mezzo-forte_arco-legato.mp3`).

**The phrase copied** (`scripts/strings/bass_phil_copy.py`): his 19 notes from the yin track (the
leaps to G#2 / G2 / C3 checked against their subharmonics), played mf legato; every note's harmonics
against his and both Iowa basses' at the same pitches. The three real basses agree within a few dB
over 500 Hz-2.5 kHz; ours was +10-21 dB there (+21 at 630 Hz: the nasal), the fundamental 7 dB short.

**Cause: the radiation fit, not the string.** Session 1's fit matched the sum of the notes' raw
powers, so the notes' level scatter steered it: it cut A0 (x 0.07) and the plate modes (x 0.14) and
raised the statistical ones x 21 with a rising area. Fixed in `bass_tone.py fit`: each note
normalized to its own power (its timbre), the bands under its fundamental dropped. Body draws 1-16
scanned (`--units`, a screen on draw 1's forces): draw 1 still the best on the phrase (its 615-730 Hz
cluster was not the cause). Take A, now the default (`fit --units 1 --plain`): 500-1600 Hz within
+2..+5 dB of the bassist (from +9..+21), harmonics 8-16 within ~3 dB; the tone set's rms 3.6 dB.

**The low end, still open.** A1-D2's fundamentals (55-82 Hz) are 3-11 dB under all three basses
(E1-F#1's, under A0, match: weak in the real ones too). A stronger A0 lifted 39-50 Hz instead (E1's
fundamental): the fitted A0 has the walls' sign, so the body breathes twice below A0, where a nearly
closed cavity's f-hole flow cancels the walls'. `bass.A0_CANCELS` sets A0's area from that
cancellation (sum A_i / (m_i w_i^2) = 0); with it the signature modes need their own areas
(`SIGNATURE_REL`, P119 and P237 apart from T1) and the fit balances the registers (`REGISTERS`):
take B (draw 14). B: 62-125 Hz and 500 Hz-2.5 kHz on the bassist, but holes at 157 Hz (-19 dB) and
315-400 Hz (-11 to -12) between modes of opposite sign; the fundamental no better. Not adopted,
awaiting the ear (`A0_CANCELS` off).

**Rosin** (the user: bass rosin is soft and sticky, the hair black and coarse;
`scripts/strings/bass_rosin_probe.py`): no bass rosin measured; W03's thermal law softened over fewer
kelvin (x 0.7, x 0.5) and gripping harder cold (mu_s 1.4, 1.6). The force's brightness moves < 1 dB
(harmonics 8-16 re 1-3: -18.8 to -19.8 dB): not the nasal. mu_s 1.4 lets the open E speak at pp at
Iowa's own 2 kHz loss (3 of 3 seeds) but not at mf, and makes it slip twice at today's loss. The
cello's kept; a lever for the open E later.

Listen: reports/strings/bass/phil_copy/ (ref, session1, A_perNote, B_cancelA0; -20 LUFS). The
listening set (reports/strings/bass/listen/) predates take A.

**The phrase's notes go wrong** (the user heard strings "slipping or going to a higher octave"):
the yin track of take A per note: Bb1 an octave up (97 % of the note), the A1s 16-49 %, C#2 and E2
(40 %) an octave down (period doubling), the second B1 and the last E1 unsettled: ~7 of 19. The
phrase's legato notes are 0.4-0.6 s on the low strings; the held-note screens never saw it. Open,
first after the tone.

## Session 3 (2026-12-09): one note matched

The user: both takes sound low-passed; the bassist has "really nice high frequency energy of rosin";
match one sustained note, whatever it does to the rest. `scripts/strings/bass_note_match.py`: his
E2 (9.10-10.34 s) against ours (E2 on the D string, mf), harmonics to 10 kHz and the noise between
them over the harmonics per band (NHR: the body filters both alike, so it is the string's and the
bow's).
- **The rosin's energy is the grain.** At today's grain (the cello's, 0.25 x the violin's
  `ROSIN_NOISE`) our NHR is 10-13 dB under his over 500 Hz-8 kHz; 2-3 x the violin's, with the bow
  farther out, within ~4 dB rms, no bias. The string's 2 kHz loss and the force barely move it.
- **His tone is the fundamental's**: h2 -16 dB, h4-h9 -26..-44 (ours -8, -16..-20): ours is a
  sawtooth, his falls away; the 300-1300 Hz harmonics are the nasal.
- **His bow sits at 1 / 6 of the string**: harmonics 6, 12, 18, 24 missing (-44, -43, -44, -50; h5 and
  h7 at -26). Ours shows no comb even bowed exactly there with a 5 mm ribbon and no wander: the model
  keeps feeding modes with a node under the bow, where real strings (Schelleng's missing harmonics)
  don't. Open: a string / bow model gap.
- One-note radiation refits reach 5.4-7 dB rms over the harmonic bands (the comb and the body's fine
  structure are left). Renders (reports/strings/bass/note_match/): ref_E2, ours_today, ours_matched
  (grain 3 x violin, bow x 1.7, force x 0.6, the D's 2 kHz T60 0.6 s, the radiation fitted to this
  note), ours_god (matched, then an exact EQ setting each harmonic to his: noise and motion ours).
  The user: "god sounds much closer".
- **The comb's gap is the thermal friction law** (`scripts/strings/bass_comb_probe.py`: E2, the bow at
  exactly 1 / 6, h6's dip under h5 / h7). Today's thermal bow -1 dB; the body nearly rigid -1; the
  friction curve on the ribbon -13, on one point -13; the thermal law on one point -1 (so it is the law
  itself, not a force differing across the ribbon); the string's 500 Hz loss / 5 -6; 5 mm off the node
  -2.5. Under the thermal law a mode with a node at the bow is still fed.
- **Sweep 3: the friction curve (no thermal) at 1 / 6** (18 mm ribbon, grain 2-3 x violin, force
  x 0.6-1): harmonic shape 5.7 dB rms with no refit (the thermal law's best 7.5), 4.7 after a refit
  (5.7), NHR 3.9 (4.3), no bias, h6 dip -5..-7 (thermal +5..-0.5). Force x 1 or grain 3 x at x 0.6
  multiple-slip. Its god EQ still asks h6 -16 dB (the 18 mm ribbon blurs the node: 5 mm gave -13),
  h8 -11, h10-h11 +3 / +9, h20-h21 +9: the body's fine structure. Renders: ours_matched / ours_god now
  the curve's (grain 2 x, force x 0.8, the radiation fitted to this note); the thermal law's in
  note_match/thermal/. The user: "it's subtle, but I think the ours_god in the thermal folder sounds
  best": the thermal law stays. Also: our scratch "isn't as pleasing as the real instrument ... leaning
  towards nails on a chalkboard (slightly)". Handed to Fable 5.2: docs/fable/HANDOFF_BASS_TONE.md (the
  node modes under the thermal law, the harmonic shape's split between string and body, the scratch's
  character, an audit).

## The radiation refit (2026-12-10): the body instead of an EQ

The bowed-tone rounds (docs/fable/BASS_TONE_FABLE.md) were heard through two EQs: the three real
basses' shared curve (`fable_bass_stutter.shared_curve`) and an octave trim onto the bassist's
balance (`fable_bass_attack.ODE_TRIM_DB`). The user: "we shouldn't be using an eq curve to mask the
sound of the instrument". `scripts/strings/bass_radiation_refit.py` refits the body's own radiating
areas to what the curve stood for (the fable's "For the session that acts on this", steps 2-3);
reports/strings/bass/radiation/README.md has the files.

- **The data**: per held mf note and harmonic, the recording's level less the model's bridge force's
  (Philharmonia, Iowa 2001, Iowa 2012; `fable_bass_split.rows_for`), each note's level free, the
  radiativity per sixth octave; scored on left-out notes (every third). The forces: the tone set
  re-rendered under the user's picks (`ode11_7`'s bowing; 100 of 100 notes in Helmholtz).
- **The freedom is physical only**: the four signature modes' areas, the statistical law (stat,
  knee, slope), the draw. Areas leave the string untouched; the draw does not (the modes' masses).
- **What it found** (rms dB, left out; the old body 8.25, a free EQ curve 5.57):
  - P119 and P237 radiated as breathing modes (the area-per-kg rule): freed, P237 falls to its floor
    (Brown 2004's "blind" mode near 240 Hz), P119's sign flips; the 120 / 240 Hz holes go.
  - The curve's narrow 5-9 dB spikes at 1.2, 1.7-1.9 and 3 kHz were draw 1's: twenty draws refitted,
    9 / 10 / 20 best (6.7-7.0), draw 1 7.7.
  - The fall below A0: `A0_CANCELS` on (the cavity's cancellation; GBA08 Fig. 8 digitized from the
    PDF's vector drawing falls ~30 dB from 63 to 40 Hz, Brown likewise). Without it the lowest
    fundamentals stayed 6-17 dB strong.
  - A0 / T1 moved to an ordinary bass's frequencies (A82, B04: 65-70 / 104-112 Hz): no gain; the
    body stays GBA08's.
  - The law bounded by plate radiation below coincidence (areas rising at most as f^1, the knee
    2-12 kHz; provisional: model knowledge, a spruce top's coincidence ~3 / ~11 kHz along / across
    the grain) costs 0.2-0.35 dB against the unbounded fits (slope -3 at its bound).
  - The fit cannot see the areas' common scale (each note's level is free): set so the mf tone set
    radiates today's power (the bass as loud as it was beside the violin and the cello).
- **The pick, by ear** (the user: `ode_draw20_cancel_flip_coincidence` "the best one"): draw 20, A0
  from the cancellation, P119 flipped, the bounded law (stat 18.9, knee 4.4 kHz, slope -1). Now the
  default (`bass.BODY_UNIT` 20, `bass.A0_CANCELS`, config/strings/bass/radiation.json). Left out
  7.0 dB; GBA08 Fig. 8 7.9 -> 5.1 dB (40 Hz +9.5 -> +2.6); the Ode 3.6 dB off the approved take's
  shape (the old body 4.4); its octave balance over the bassist's phrase +2.2 / +3.6 / +5.6 / +6.5 /
  +2.9 dB at 0.5-8 kHz (the approved take +0.7 / +2.3 / +2.8 / +0.9 / +1.6). The open strings bow
  within 0.7 c on draw 20 (no retune); `tests/strings/test_bass.py` passes.
- **Equally good, for the ear**: the same law refitted on draw 20's own forces (7.01 dB both):
  +3..+5 dB at 80-100 Hz, -4.5 at 125, its octave balance within 2.4 dB of the bassist's.
- **Reproducibility note**: `bass.DYNAMICS_POINTS` / `FORCE_RE_CELLO` are computed at import from
  the in-situ tensions, so a draw switched at run time keeps the old draw's dynamics map; the pick's
  render and the default differ by 0.11 dB rms (third octaves).

Open:
- **Brown 2004's sound per bridge acceleration** (four basses, anechoic, force-free): flat 125 Hz-1 kHz
  then -15 dB by 2 kHz. Ours (every candidate, and the old body) is 9-16 dB over it at 1.6-2.5 kHz:
  the right sound from the wrong split, a bridge top that barely moves (60 g, Q 1) and areas that
  rise. The next physical lever is the bridge top (the fable's step 4): it changes what the string
  feels, so it needs a re-render, a refit and the ear.
- The left-out 7.0 dB against the curve's 5.6: what areas cannot do (per-band freedom).

## Step 0: the user's bowed-tone picks are the defaults (2026-12-10)

The user confirmed folding them in. Each is in `tutti/strings/bass/bass.py` with its source line
(BASS_TONE_FABLE.md rounds 3-11):

- the tick: `PROFILE`'s `ROSIN_NOISE` 5 x the violin's at 4-16 kHz, the grain growing as the sliding
  speed's square from 1 m/s (`ROSIN_SLIP_V_M_S`, `ROSIN_SLIP_EXP`, in `bow_model`);
- the hair's longitudinal waves at Q 2 (`HAIR_WAVE_Q`, `bass.hair_waves`, in `bow_model`);
- the bow's inertia, 0.6 kg in a 300 N/m hand, critically damped (`HAND`, passed by `simulate`);
- the bowing: `CHANGE_ACCEL` 7.6, `LEGATO_BITE` 1, `CROSS_SPEED` 0.5, every attack at 4 m/s^2 with
  no per-string margin (`ATTACK_ACCEL` flat, `ATTACK_STRING` None; the margin's figures kept as
  `bass.ATTACK_STRING`);
- the left hand touching an open string the bow has left: a player rule, `player.DAMP_OPEN`
  (`player.damp_open`), 0 (off) for the violin and the cello, 0.4 for the bass.

`scripts/strings/fable_bass_phrase.py`'s settings now default to the bass's own (None); `False`
turns the hair's waves or the hand off, 0 the damping or the tick. The script's own `damp_open` is
gone (the player's rule replaces it); the older sets that meant "no hand" / "no hair waves" by None
say False now.

The proof (`scripts/strings/bass_picks_proof.py`, on the body the take was approved on: draw 1,
A0 not cancelling, the radiation of a8d2d86): `ode11_7` from the defaults alone (the Ode's slurs,
dynamics and vibrato only) is the explicit job's render sample for sample (max |diff| 0), and that
render through the two EQs is the approved file to 1.5e-8 (float32). The violin's and the cello's
controls under the edited `player.py` are HEAD's bit for bit (12 of 12 arrays). On today's body
(draw 20) the open strings bow at -0.1 / -0.5 / -1.8 / -0.7 c with the picks: no retune.
`tests/strings/test_bass.py` 10 passed (two new: the picks are the defaults; the hand damps an
open string left behind).

## Articulations, step 1-2: the bassist's files and the baseline (2026-12-10)

`philharmonia.py` reads the bassist (`instrument="double-bass"`: the folder `double bass`, 852 files
C1-G4; `ANALYSIS` sized for C1: 0.625 Hz bins, 40 ms level windows), the violin's and the cello's
settings untouched. `scripts/strings/bass_articulations.py`: `reference` (his files measured,
reports/strings/bass/articulations/reference.json), `baseline` (every articulation as inherited, on a
scale three notes a string, E1 F#1 G#1 | A1 B1 C#2 | D2 E2 F#2 | G2 A2 B2, its strokes at his
phrases' spacing, seed 7, through `violin_meditation.play(instrument="bass")`), `table`
(reports/strings/bass/articulations/baseline/README_table.md). `bass.simulate` takes the cello's mute,
tratto and struck bow, and a provisional fingerboard (`bass.BOARD`) for snap pizzicato.

His phrases are fast: every stroke 0.32-0.41 s a note (détaché 0.38, legato 0.35, tenuto 0.32,
portato 0.36, staccato 0.36, martelé 0.41, spiccato 0.37, au talon 0.34). His legato, tenuto and
portato have no level onsets (read by pitch).

The baseline, per string (Helmholtz share E / A / D / G; the slow start: notes that never settle):

| take | ours | against his |
|---|---|---|
| held notes, a bow each (1 s) | 0.75 / 0.33 / 1.0 / 1.0, settle 0.11 / 0.19 / 0.08 / 0.09 s | - |
| détaché | 0.33 / 0.67 / 0.67 / 1.0, the E 1 of 3 never settles | attack 0.24 s vs his 0.09 |
| legato (3 to a bow) | 0.67 / 0.67 / 1.0 / 1.0 | |
| tenuto | 0.0 / 0.67 / 0.33 / 0.67, E 2 of 3 never | attack 0.22 vs 0.11 s |
| portato | 0.33 / 1.0 / 0.67 / 1.0 | |
| staccato | 0.0 / 0.33 / 0.33 / 1.0, E 2, A 1, D 2 of 3 never | attack 0.094 vs 0.056 s; fall and end level his |
| martelé | 0.0 / 0.0 / 0.0 / 0.33, 9 of 12 never | the violin's martelé fails on every string |
| accents | 0.0 / 0.0 / 0.0 / 0.33 | |
| spiccato | 0 of 12 settle | attack, fall, end level his (0.042 / 0.164 s / -15.4 dB vs 0.045 / 0.146 / -17.2) |
| tremolo | 4.7-11.5 Hz | his 5.8-10.4 Hz (A1 10.4, F#2 5.8, B2 6.7) |
| trill | 13.9-20.5 Hz | **his F1 trill 4.6 Hz**: the cello's 14 is 3 x his |
| natural harmonics | speak 0.75-1.0 | his read 0-1 (his files' windows: to check) |
| sul tasto | centroid x 1.00 | his x 1.04 |
| sul ponticello | centroid x 4.2, h1 -21.5 dB, no note settles | his x 2.7, h1 -16.6 dB |
| con sordino (the cello's mute) | centroid x 0.99: does nothing on the bass | his x 0.88 |
| col legno tratto | centroid x 1.10, 1 of 12 settles | his x 1.12 |
| col legno battuto (the cello's 80 g beam) | falls 68 dB/s, centroid 113 Hz | his 9 dB/s (his room's ring), 186 Hz |
| pizzicato | falls 27 dB/s, centroid 106 Hz | his 18 dB/s, 115 Hz (single notes, 0.25 s) |
| snap pizzicato | **9 x the playback's full scale**: the violin's pluck forces on the bass's tension | his 1 file |
| glissando | E 0.5, A 1.0 | |

What it says: the E and A strings' slow start (BASS_ARTICULATIONS_HANDOFF.md "What will go wrong")
limits every short stroke at his spacing; the D and G strings hold everything but martelé, accents,
spiccato. The trill is 3 x too fast; the mute is the cello's and does nothing here; the snap's force
is the violin's scaled and far too strong. Next: the groups, on the string first (détaché, legato,
tenuto, portato, staccato, martelé, accents), the D and G strings first.

### Group 1, martelé (2026-12-10, in progress)

Swept (`bass_articulations.py sweep --take martele`, 17 settings x 3 seeds,
reports/strings/bass/articulations/sweeps/): the violin's bite (x 2.5 the force before the bow
moves) gives his quick attack (0.05 s; his 0.042) but no string settles; no bite holds the D and G
(0.78 / 1.0 at 10 m/s^2) but speaks in 0.12 s. The bite's ease over 0.15 s (the violin's, most of a
0.4 s bass note) is part of the fault: eased over 30 ms, x 1.5 keeps D / G at 0.78 / 0.67. His notes
fall later and end louder (fall10 0.158 s, end -19.5 dB): stopping at 3/4 of the note puts ours at
0.10-0.12 s and -21 to -23 dB (half: 0.09 s, -30 dB). The E and A strings stay at 0-0.44 whatever
the setting (the slow start). A / B for the ear: reports/strings/bass/articulations/listen/
group1_martele/ (his phrase, the inherited, the gentle bite, the full bite with the short ease).

### Group 1: martelé and the trill adopted, the tremolo by ear (2026-12-10)

- Martelé: the user chose take 4 ("this one works"): bite x 2.5 eased over 30 ms, 10 m/s^2, stopped
  at 3/4 of the note (`bass.PROFILE`'s MARTELE_*, BITE_EASE_S).
- The trill: his F1 trill is 9.2 notes a second, not 4.6 (`philharmonia.trill_track` misreads a trill
  whose notes are 5 Hz apart; `bass_articulations.trill_rate` reads it from the 4th harmonics,
  checked on synthetic trills, and his level's modulation agrees). `TRILL_RATE` 9.2 (the cello's 14).
- The tremolo scratches by ear (the user). Energy between the harmonics doesn't show it (his own
  tremolo is as noisy, his room's), the autocorrelation's roughness neither (his reads 99 % rough:
  every reversal breaks the period). His strokes are 5.8-10.4 a second against the cellist's ~12.
  Candidates at 12 / 8 / 8 lighter / 6 strokes a second await the ear:
  reports/strings/bass/articulations/listen/group1_trill_tremolo/.
- The tremolo (the user, 2026-12-10: his own tremolo and trill are "very messy and scratchy as
  well", so matching his speed is enough): `TREMOLO_RATE` 6.7 strokes a second at every dynamic (the
  median of his three mf phrases, 5.8-10.4). The candidates' renders deleted but the 6 a second one.

### Group 1 finished: the strokes, the short strokes' slow start (2026-12-10)

Today's defaults, seed 7 (`bass_articulations.py baseline`), and three seeds per sweep. Our scale
is E1-B2, three notes a string, at his phrases' spacing.

- Staccato: STACCATO_SHARE x STACCATO_STOP_S swept against his four staccato phrases' whole stroke
  envelope (`envelope_err_db`, his median, clipped at -30 dB, over his next note's 0.34 s; the
  cello's method), 4 x 3 settings x 3 seeds (`sweeps/staccato_share_stop.json`). The best (0.5 /
  0.06 s, 2.51 dB) is within seed noise of the cello's 0.4 / 0.15 s (2.67 dB), which stays. Fall
  0.109 s / end -26.6 dB against his 0.121 / -25.5.
- The attack is the slow start, not the bow. A staccato start acceleration (4-14 m/s^2, tried as a
  player option and taken out again, `sweeps/staccato_accel.json`) made the measured attack longer
  (0.094 -> 0.116 s): the level keeps growing while the string finds its motion. Per string
  (`scripts/strings/bass_attack_by_string.py`, three seeds, `attack_by_string.json`; onset to 3 dB
  under the note's peak):

  | take | E | A | D | G | his (all strings) |
  |---|---|---|---|---|---|
  | staccato | 0.156 s | 0.134 | 0.112 | 0.072 | 0.056 |
  | martelé | 0.173 | 0.098 | 0.138 | 0.044 | 0.042 |
  | accent | 0.202 | 0.167 | 0.178 | 0.063 | (no file) |

  Only the G speaks at his speed. Martelé on the G is his. This is the handoff's "What will go
  wrong", reported and not tuned around. The lever would be the string (its losses, Guettler's
  Z0 / f0), not the bow.
- Accents: no file of his. The eased bite (BITE_EASE_S 30 ms, martelé's) took them from 1 to 6 of
  12 notes in Helmholtz.
- Détaché, legato, tenuto, portato: the defaults, unfitted (his phrases' level onsets don't
  separate his slurred notes). For the ear: reports/strings/bass/articulations/listen/group1_strokes/.

### The mute (group 2's first, 2026-12-10)

The bass's own mute: 25 g on a 1.3 kHz clip, Q 4 (`bass.MUTE_*`; the cello's was 2 g at 2.8 kHz),
fitted through the bass's body by the cello's closed form R / (1 + Y Z) (`scripts/strings/bass_mute.py`,
`mute/fit.json`; mass 3-80 g, clip 150-3000 Hz, Q 1-14). It was fitted on his con sordino notes
re his ordinary ones: 21 pairs, third octaves 250 Hz-8 kHz. Re the cello's 400-1250 Hz band, his
muted top rises 4-6 dB, because the mute cuts that band. Scored re that band, the best hid a
-12 dB notch inside it. So the score takes a free level offset over every band: rms 1.75 dB
(unmuted 2.9). Played through the engine: 1.81 dB, centroid x 0.944 re ordinary (his 0.875; before,
the cello's mute: x 0.99). His per-band spread is wide (quartiles +-3-5 dB), so the fit is loose.
For the ear: listen/group2_mute/.

### Snap pizzicato (group 4, provisional, 2026-12-10)

The baseline's "9 x full scale" was the violin's pull on the bass's strings. `SNAP_PULL` is a
displacement of the pad, and the violin's moved the bass's string a quarter as far as its
pizzicato (-16 dB re it; his snaps -0.95 dB re his pizzicato). Now the violin's x the tension, as
PIZZ_FORCE (`bass.SNAP_PULL`; the string 13 mm at vel 0.9). `scripts/strings/bass_snap.py` pairs
his one ff snap phrase note for note with his f pizzicato phrase (the same melody, 8 pairs). Against
it, at x 4-6 of the violin's pull, ours is level -4 to -6 dB re pizzicato (his -0.95), peak +2 to
+3.5 (his +4.7), 2-8 kHz click +42 dB in the first 3 ms (his +7), and it falls 46-56 dB/s faster than the
pizzicato (his 8.5 dB/s slower). The board clips the vertical swing to its gap (about 6 mm at the
end on the D): 89-93 impacts in the first 0.12 s, whatever the contact's stiffness (x 0.01) or
loss (r 0-50). With no board, the snap decays like the pizzicato. Open for the plucked group: our
pizzicato's level itself (tension-scaled from the violin's, never fitted to his), the pull's angle
(a purely vertical pull), the polarizations' mixing at the bridge.

### The release (2026-12-10, the user's ear)

The user: his staccato and détaché "ring at the end which sounds like the bow is lifting off the
string", ours "stops dead". On the bass's strings a staccato's bow stopped on the string clamps them,
and our détaché notes were bow changes on the string (each overlapping the next by 10 ms).

- `player.RELEASE_S` (None: the violin's and cello's, untouched). With a time, the bow slows to
  RELEASE_SPEED of its speed, then leaves the string while it still moves (the force to 0 over
  RELEASE_S), and stops in the air. The finger stays down through the ring, until the next note
  or RELEASE_RING_S (1 s). This happens at a staccato's stop (not within a slur), at the last
  key's release, and, with DETACHE_SHARE, after that share of a separate stroke's note
  (unmarked or accented, its own bow, at most DETACHE_MAX_S 0.6 s long).
- The bass (`bass.PROFILE`, design, swept on three seeds against his stroke envelopes): RELEASE_S
  20 ms, RELEASE_SPEED 0.1 (lifting at full speed rang far louder than his: -5 to -10 dB at the
  next note), STACCATO_SHARE 0.25 (2.25 dB; on the string at 0.4: 4.5), DETACHE_SHARE 0.6
  (2.63 dB, the bow off ~80 ms before the next note; 0.7 2.40, ~45 ms; on the string: 4.89).
  A ringing note's next one rises less than the level detector's 10 dB, so our envelope is now
  read at the notes' scheduled starts (`bass_articulations.envelope_at`).
- Our ring is louder than his at the next note (staccato -18 dB, his -25.5; détaché -11, his
  -22): his dies faster than a free bass string. The finger's damping, the bow's partial
  touch and his room are candidates. For the ear: listen/group1_release/.
- A sweep's job, and a listening file's, now starts from the bass's own PROFILE every time
  (`_set_profile`). A pool's worker kept the last job's settings; only grids that mixed `{}`
  with settings were exposed (the `*_release2` reference rows), and they were remeasured
  (`*_norelease.json`: unchanged).
- The first détaché sweep (`detache_release3`) slowed the bow over the staccato's 0.15 s, so
  the lift fell after the next note. The test (`test_the_bow_releases_a_detache_note_and_rings`)
  caught it; the détaché slows over the player's STOP_S, 50 ms.

The tremolo (the user: "slow and not as forceful as his"): his mf phrases run 5.8 / 6.7 / 10.4
strokes a second (his lowest, from A1, the fastest). Ours at p / mf / f, at today's 6.7 x 0.6
force, 8.5 x 1 and 10.4 x 1: listen/group1_tremolo_dynamics/, awaiting the ear.

The release, heard (2026-12-10): "it sounds worse, it just sounds like the string is being plucked
at the end of the note". The slowing bow drags the string aside, and the lift lets it go. The
bass's defaults are back to the bow stopping on the string (`STACCATO_SHARE` the cello's 0.4, no
RELEASE_S); `player.RELEASE_S` stays an option, off everywhere, and the released renders are
deleted. The user's question, whether his "ring" is the room: `scripts/strings/bass_ring_test.py`
lifts the bow at full speed off one staccato and one détaché note on the open D and lets it ring
(listen/ring_test/). The free string falls 11 dB/s. His notes fall ~118 (staccato) and ~50
(détaché) dB/s between notes (his median stroke envelopes, from 6 dB under the peak), so his
strings are damped like ours and the lingering tail is most likely his room's (his files are cut
0.05-0.34 s after the last note: no free tail to measure).

### The hand's damping (2026-12-10, the user's idea)

The user liked the free ring (listen/ring_test/): "It's almost like we need a hand or something to
dampen the sound after the bow lifts off instead of just having the bow stop." `player.RELEASE_DAMP`
(None everywhere by default). After a release, either the right hand's touch at the plucking point
(the pizzicato's damper, `"hand"`), or a stopping finger easing to a light touch (`"finger"`, an open
string gets the hand). It comes RELEASE_DAMP_S after the bow leaves, or RELEASE_DAMP_HOLD_S (60 ms)
before the next note. The pluck controls are emitted when the hand damps. Takes with the bow lifting
at full speed (RELEASE_SPEED 1; staccato share 0.4, détaché 0.6), four ways each, in
listen/hand_damping/, awaiting the ear. Staccato's level before the next note re its peak: the hand
50 ms after the lift -18.0 dB (his -16.7), 60 ms before the next note -10.3, the finger -9.7,
undamped -6.5. The détaché's gap is short, so its four lie within -10.2 to -13.6 (his -10.0). No
click from the touch (above 4 kHz between notes under the undamped take's).

### Clean starts per string (2026-12-10)

The user, of the hand-damped takes: "it still sounds a little weird. I think the main issue is that
we aren't able to get a clean enough bowing to make the string sound fully", and then "a real
player would adjust his bowing depending on what note he was on". The measure (in
`scripts/strings/bass_attack_by_string.py`): a note's first 120 ms (from its onset), the share of
its 0.7 f0-5 kHz power within 0.15 f0 of a harmonic (zero-padded Hann). His staccato notes, the same
way: E 0.69, A 0.87, D 0.94, G 0.96. Ours were E 0.31, A 0.36, D 0.70, G 0.97: the low strings'
starts are noisy, not only slow.

- Force x acceleration (2-16 m/s^2, the map's force x 0.6-1.25; `sweeps/attack_accel_force.json`):
  the attack time hardly moves (~0.1 s everywhere). A lighter force cleans the A and D
  (`attack_clean.json`: x 0.7 A 0.80, D 0.95) but also lowers the held note.
- A light start eased into the note's force (`attack_bite.json`, `attack_bite2.json`; the bow
  place x 0.8 / 1.3 tried too, no consistent gain). Each string's own:
  E start at 0.5 of the force, 16 m/s^2 (0.51); A 0.5, 8 m/s^2 (0.81); D 0.8, 4 m/s^2 (0.91);
  G as before.
- `player.START_STRING` (None for the violin and cello): a start from rest per string, (force x,
  acceleration x), the force eased in over START_EASE_S (the bass 0.12 s) once the bow is at speed.
  It applies only to starts from rest (staccato's strokes, first notes, notes after rests), not to
  bow changes on the string, martelé or accents. With it off, the old path is reproduced sample
  for sample (both rows of the first check identical).
- Five seeds: E 0.30 -> 0.49, A 0.37 -> 0.76, D 0.70 -> 0.79, G 0.97 -> 0.98; attacks E 0.142 ->
  0.128 s, A 0.134 -> 0.128, D 0.110 -> 0.118, G 0.070 (his 0.056); the A's short notes peak
  ~2 dB lower. The E stays short of his: on the bass's E the held force (8-12 N for Helmholtz
  with Iowa's losses) is far above Guettler's window for a start. The next lever is the string
  (its losses), not the bow. For the ear: listen/clean_starts/.

### Unrealistic bows for the fast starts (2026-12-10, the user's idea)

The user: per note and string tuning and an unrealistic bow are fine if they give a cleaner, quicker
grab. Swept on the staccato take, three seeds, per string the first 120 ms's share on the harmonics
and the time to 3 dB under the peak (`scripts/strings/bass_attack_by_string.py --grid`: any
`db.NAME` sets the bass module, restored each job; `reports/strings/bass/articulations/sweeps/
attack_{widebow,widebow2,startpads,stringloss}.json`). His staccato: E 0.69, A 0.87, D 0.94,
G 0.96; 0.056 s.

- **The ribbon's width** (18 mm today; 36, 70, 120 mm, the points 8-16): the D to his (0.79 ->
  0.93-0.95), the A a little (0.76 -> 0.81 at 70 mm), the E unmoved (0.50-0.52; 0.43 at 120 mm).
- **The hair** rigid, its waves off: no change. **The plain friction curve** (S08's 0.8 / 0.4, a
  grippier 1.2 / 0.35): worse everywhere (round 8's finding).
- **Starts on the 70 mm bow** (full force, softer, harder; the bow's place x 0.8 / 1.3; the force
  x 0.8; the ease 0.05 / 0.25 s): within the seeds' spread (the same bow gave the D 0.70-0.95 in two
  sweeps); without the soft starts the E and A fall back (0.32, 0.27).
- **Why no attack moves:** the bow is at its speed in 20 ms; the E's soft start (half force eased up
  over 0.12 s) makes the note swell, and with the full force from the start the level still climbs
  for ~140 ms, the string taking 5-6 periods to settle (his ~2). Round 8-9's finding in a phrase.
- **A lossy pad at the bridge while the note starts** (`player.START_PADS`, off unless set: up to
  two of the pluck's pads, a quarter wave from the bridge at ~500 Hz and ~1.5 kHz, the press giving
  0.5-2 x the string's impedance, held 0.1-0.2 s): meant to take the start's stray waves in one pass
  (a dashpot of Z0 there is a matched end; round 9's "absorber at the bow" was limited to half a
  pass). The E and A unmoved (0.21-0.45 with full-force starts), the D a little.
- **The strings' 500 Hz loss** (round 9's E 0.2 / A 0.4 s, milder 0.3 / 0.6, harder with the A's
  2 kHz 0.1 s): on the phrase's starts no help (the E 0.18-0.41), though it was round 9's one lever on
  single notes.

So the E's and A's start is the model's string, not the bow, as rounds 8-9 concluded for single
notes. The 70 mm and 36 mm ribbons were rendered for the ear; the user chose a
physically plausible bow instead (below); the pad option was taken out of the player again.

### Gentle starts (2026-12-10, the user's idea)

The user: no player reaches the speed in 20 ms; perhaps the bow moves too fast and slips; try the bow
on the string, a gentler acceleration, other forces and force ramps. Staccato take, three seeds
(`sweeps/attack_{gentle,follows}.json`; the acceleration x the map's 4 m/s^2 on every string).

- **The force held while the bow speeds up** (at 0.5, 1, 1.5 x the note's, then eased to it): at
  1 m/s^2 the notes barely sound (peaks -35 to -69 dB against -18 to -20): a slow bow at the full
  force is past Schelleng's maximum (the string dragged); at 2 m/s^2 the E and A 0.16-0.33. The bow
  resting on the string 40 ms first (`SETTLE_S` 0.04): no better. The light start best at every
  acceleration.
- **The force rising with the speed** (`player.START_FORCE_FOLLOWS`, off unless set: from a touch of
  0.1 or 0.3 x, linear with the speed to the note's): 2 m/s^2 E 0.21-0.33, A 0.27-0.32; 4 m/s^2 E
  0.22-0.25, A 0.42-0.48; 8 m/s^2 E 0.27-0.30; 16 m/s^2 E 0.38, A 0.42-0.61. All under today's
  (E 0.52, A 0.76), the attacks no shorter (0.11-0.18 s).

So the model's string wants a fast start under a light force held for ~0.1 s (today's E), round 8's
"slow with more pressure is the worst corner" again; the measured wedge of gentle starts that lock
within a period (Guettler 2002) is what bowed-string simulations miss (Galluzzo 2004). Two gentle
starts were rendered for the ear.

**The user's call (2026-12-10):** "pretty awful"; the best physically plausible version is kept
(today's per-string starts, `bass.PROFILE["START_STRING"]`, on the 18 mm ribbon), the starts to be
fine-tuned later. The wide bow is not adopted; the gentle-start and pad options were taken out of
the player (their renders deleted). The fix, when resumed, is the string's start in the model, not
the bowing.

### Group 2, the colours (2026-12-10)

Each colour against today's ordinary notes on the same seeds (1-3), note by note
(`bass_articulations.py sweep --take tasto|ponticello`: the sweep now renders the ordinary take per
seed first, `sweeps/takes/ordinary_s*.npz`); his figures against his ordinary notes nearest in
pitch and dynamic (`reference.json`).

**Sul ponticello: 30 mm from the bridge** (`PONT_X_M`, was the violin's 8 mm; `sweeps/pont_place.json`):

| place | centroid x | h1 dB | floor dB |
|---|---|---|---|
| his | 2.72 (2.29-3.12) | -16.6 (-19.4 to -12.2) | +8.2 (5.9-10.0) |
| 8 mm | 4.44 | -18.3 | +13.5 |
| 12 / 16 / 20 mm | 4.06 / 4.07 / 3.58 | -20.3 / -19.8 / -20.2 | +13.0 / +12.3 / +11.7 |
| 25 mm | 3.21 | -18.0 | +11.3 |
| **30 mm** | **2.56** | **-16.5** | **+7.6** |
| 16 / 25 mm x 1.5 force | 3.53 / 2.39 | -21.1 / -15.3 | +12.0 / +9.3 |

The bass's ribbon is 18 mm wide: at 8 mm its edge was at the bridge.

**Sul tasto: 0.15 m** (`TASTO_X_M`, was 0.20 m; `sweeps/tasto_place.json`). At 0.20 m today's bowed
tone puts +10.3 dB of floor between the harmonics (the baseline's +0.1 was before the bowed-tone
picks); 0.13 m x 0.99 / 0.0 / +0.5, **0.15 m x 0.99 / 0.0 / +2.8** (his x 1.05 / 0.0 / +2.8),
0.17 m +5.4, 0.23 m +17.9 with Helmholtz on 22-56 % of the notes, 0.26 m the bow losing the string.
His sul tasto is barely a colour (the spectrum within his ordinary's spread): a moderate one, toward
the fingerboard.

**Natural harmonics: right, nothing to fit** (`sweeps/harmonics_{today,touch}.json`). All six (the
octaves on each string, the fifths on E and A) speak at their pitch in Helmholtz motion; the E's and
D's octaves and the E's fifth 0.98-1.00 on the harmonics, the G's octave and the A's fifth 0.75-0.88.
Those two carry the note before still ringing on its own string (the D's octave under the G's, the
E's B2 under the A's fifth, the E's E2 under the A's octave): his harmonics are one file per string,
so nothing rings under his. The touch's damping x 2-8 (the violin's fingertip, 1 N s/m, is a light
end on the bass's 1.4-3.7 kg/s strings), the bow nearer the bridge or slower: no change, as expected
of a ringing neighbour. His long notes (>= 0.3 s: 67 of the 131 pieces his phrase is cut into) speak
on 69 %, nearly all from 0.6 s, the misses on the E string's lower harmonics and the transitions.

The mute was fitted first (above). Left of the colours: col legno tratto (with battuto, group 5).

### Group 3, off the string (2026-12-10)

**The German bow from makers' figures:** 136 g (Dorfler 136.9 g with 22" of hair, CodaBow's German
136 g, 69.6 cm, Hofner AS34 132 g, 55.5 cm of hair; the sources in `bass.PROFILE`), was 140 g; the
inertia scaled with it. The balance stays provisional (the makers' 8-9" are from the stick's end;
ours is from the hand's pivot). No audible change by itself (`sweeps/spiccato_fit.json`).

**Spiccato: on the hair's lower part, from 0.18 m** (`SPICC_HAIR_RANGE_M`, the cello's from 0.26 m).
Today's spiccato already matched his attack and rang a little long:

| | attack s | fall 10 dB s | end dB | envelope err dB |
|---|---|---|---|---|
| his | 0.045 (0.041-0.052) | 0.146 (0.112-0.176) | -17.2 (-18.6 to -16.1) | |
| today, 3 seeds | 0.040 | 0.174 | -15.0 | 1.8-2.8 |
| the peak x 1.5 / x 2.5 | 0.043 / 0.040 | 0.150 / 0.168 | -18.0 / -17.1 | 0.9-2.5 (one seed dropping notes) / 1.7-2.4 |
| the speed x 0.8 | 0.044 | 0.168 | -15.9 | 1.8-2.1 |
| from 0.35 m | 0.050 | 0.155 | -19.1 | notes missing (the spacing 0.56 s) |
| from 0.18 m | 0.040 | 0.138 | -16.5 | 1.1-2.6 |
| **adopted (136 g, from 0.18 m), 5 seeds** | **0.040** | **0.160** | **-16.3** | **1.3-2.3** |

A heavy German bow's spiccato is played low on the hair; sautillé is the same landing (as the
cello's).

**Ricochet: at the hair's middle, 0.28 m** (`RICOCHET_HAIR_M`, the violin's 0.45 m; a take added,
`takes()["ricochet"]`: the scale, four notes a throw at 8 a second; no file of his). No note reaches
Helmholtz motion at any place (contacts of a few periods of the low strings), so the check is the
cello's probe's: the landings against the notes (seed 1). At 0.45 m (19.7 Hz) the throw sits at its
3 N cap and lands at 0, 0.106, 0.208, 0.305, 0.401 s against 0, 0.125, 0.25, 0.375; at 0.28 m (10.2
Hz) 0, 0.128, 0.252, 0.375 s at 2.5-2.9 N; 0.30 and 0.32 m the same. The last throw lands slower
(its notes include the scale's held last note, so the solver aims slower; the cap scaled by the bow's
mass only made it slower: kept at 3 N). For the ear: `listen/group3_off_the_string/`.

### Group 4, plucked (2026-12-10)

**Pizzicato: kept.** Its fall on today's defaults (`sweeps/pizz_today.json`, three seeds) is -30 dB/s
(-48 to -21), his single notes' -18 (-36 to -9): his files scatter as widely (-78 to +11 dB/s, the
0.05-0.25 s window catching the body's beating), so within his spread; the fastest of ours are
stopped notes followed on the same string. The colour 108 Hz (his 115). Its level stays Iowa's fit
(session 1).

**Snap: pulled 55 deg off the bowing plane, the pinch opening over 1 ms** (`player.SNAP_ANGLE_RAD`,
`SNAP_RELEASE_S`, new: pi / 2 and 0 the violin's and cello's, unchanged; `bass_snap.py model --angle`,
`BASS_SNAP_RELEASE_S` for the study). Re his f pizzicato phrase, 8 pairs:

| | level dB | peak dB | colour x | decay dB/s | first 3 ms dB |
|---|---|---|---|---|---|
| his | -0.95 | +4.7 | 1.52 | +8.6 | +7.2 |
| 90 deg, at once (before) | -5.7 | +2.6 | 2.07 | -63.7 | +44.3 |
| 70 deg | -3.4 | +3.5 | 1.62 | -30.4 | +44.2 |
| 55 deg | -0.6 | +4.1 | 1.27 | -10.9 | +41.9 |
| 40 deg | +1.2 | +3.5 | 1.16 | -10.5 | +40.4 |
| 55 deg, 0.5 / 1 / 2 / 4 ms | -1.1 / **-0.8** / -1.6 / -2.6 | +2.9 / **+2.5** / +1.8 / +0.8 | 1.20 / **1.16** / 1.18 / 1.16 | -21.2 / **-1.7** / -7.5 / -6.2 | +18.6 / **+14.5** / +17.2 / +20.3 |

Straight up, all the string's energy was in the swing toward the board, which chattered on it; a
share sideways rings on after the slap. The 3 ms click was the release itself (the first slap comes
about half a period later): a pinch let go in one sample is a perfect step. Left: the peak 2 dB under
his, the decay still under his pizzicato's.

**Pizzicato tremolo: 6.5 plucks a second** (`PIZZ_TREMOLO_RATE`, the cello's 9.3): his two phrases
by `philharmonia.tremolo` 5.97 (f) and 6.95 (p) Hz; the swing per pluck ours 6-12 dB, his 7-11.

**Pizzicato glissando:** the cello's, a take added (`takes()["pizz_gliss"]`); his one phrase for the
ear. Takes `pizz_trem`, `pizz_gliss` added. For the ear: `listen/group4_plucked/`.

### Group 5, col legno (2026-12-10)

**Tratto: kept** (`sweeps/tratto_today.json`, three seeds): vs our ordinary notes centroid x 1.16,
h1 -5.5 dB, floor +7.8 dB; his x 1.12 (0.94-1.19), -0.05 (-10.8 to +0.75), +7.0 (2.8-9.4). The cello's
wood and rosin mix fits the bass.

**Battuto: the bass's own struck bow, a first pass.** Before (the cello's 80 g struck beam at 0.11 m,
`sweeps/battuto_today.json`): the fall -62 dB/s (-76 to -46), his -9.3 (-16 to -1); the colour
112 Hz, his 186 (149-323); the peaks -28 to -32 dB, his -20 to -29. Each strike is one contact of
~25 ms at 3.6-4.4 N, then the stick leaves; the notes fell faster than our own pizzicato on the same
open strings (E1 -23 dB/s). Struck partly sideways (60 / 30 deg) the fall is the same: not the
vertical polarization's loss.

Now (`bass.bass_bow()`, `bass.struck_bow()`, the default when `ce.BATTUTO_BOW`):
- the bow: a German bass bow, 0.70 m, 136 g (`PROFILE["BOW_MASS_KG"]`, the makers' figures), the
  stick 11 -> 7.5 mm over 0.55 m (provisional: model knowledge), the wood and the head's and
  fittings' masses as the cello's `struck_bow.BowSpec`, the frog making up the mass (51 g), held by
  the hand. Free modes 56 / 163 / 315 / 514 Hz; effective mass at the hit 19-28 g. Struck at
  `BATTUTO_BOW_X_M` 0.32 m from the frog (the hair's middle), the string's Spirocore diameter;
- the body's vertical answer: the cello's (`ce.VERTICAL_STIFFNESS_N_M`, `VERTICAL_A0_RATIO`,
  `BRIDGE_BOUNCE_Q`) on the bass's modes, the bridge's bounce at 2 x `BRIDGE_HZ` (1.1 kHz).

`sweeps/battuto_bassbow.json` (three seeds): the fall -34 to -62 dB/s (median -43; E1 -34, G2 -20),
the colour 104 Hz, the peaks -33 to -37 dB. Better than the cello's bow on the fall, still far from
his. Swept (`sweeps/battuto_place.json` and the studies): the top's vertical stiffness x 0.5 / x 2,
A0 x 1 / x 5: little change; the place on the string 0.2 / 0.3 m: fall -46 / -33, quieter; the hit on
the stick 0.5 / 0.62 of its length: fall -50 / -43, darker; the throw's speed x 2: peak -29.8, the
fall unchanged. Kept: the bass's bow. Listening: `listen/group5_col_legno/`.

**Gap (battuto):** our notes die 3-5 x faster than his and are duller. The level is not judged here
(absolute peaks of single notes against his phrase files mislead; the violin fitted its battuto's
level against its own ordinary notes, the way to do it here too). To look at: what takes the energy
out after the contact (the string's vertical loss on the low strings, the stick resting on the
string longer than ours, the body's damping of the vertical push), his notes' spectra in the first
50 ms (the knock's band) against ours.

### The first pass's rest (2026-12-10)

Listening: `listen/group6_rest/`.

- **Glissando: fitted.** His arco-glissando phrase (`cello_gliss_ref`'s YIN at 10 ms and its
  held-note / move rules, reports/strings/bass/articulations/gliss/reference.json): 7 glides of
  2.1-9.6 semitones taking 0.17-0.79 s, 0.081 + 0.079 s a semitone (r 0.91, 0.09 s rms): the
  violinist's law, not the cellist's flat 0.215 s. The player's slide is a raised cosine; measured
  the same way (from 0.3 semitones off to within 0.3) it is 0.735 of its length (median of 5 of
  ours), so `PROFILE`'s `GLISS_S0` 0.110 and `GLISS_S_PER_SEMITONE` 0.107. Ours then: 2 semitones
  0.18 s (his law 0.22), 4: 0.35 (0.40), 5: 0.47 (0.49), 7: 0.58 (0.62), 9: ~0.85 (0.80; the
  tracker reads 1.26, our F1's vibrato leaving its window before the slide).
- **Vibrato marks: fitted.** His marked phrases mean their marks (the cellist's didn't). Per held
  note of 0.6 s or more (YIN at 5 ms, the swing's half by its rms, the rate by the 3-9 Hz peak):
  molto 8.8 c at 6.37 Hz (10 notes), his ordinary phrases 5.1 c at 4.88 Hz (19 notes), non vibrato
  3.3 c with no rate peak. `vibrato_rules.MOLTO["bass"]` (1.73, 1.31), the bass no longer borrowing
  the cello's (1.43, 1.14). Ours, the same measure: ordinary 10.3 c at 5.5 Hz, molto 14.4 c at
  7.2 Hz (x 1.39, x 1.31), non 3.3 c. **Open:** our ordinary vibrato (M25's bassists, 9.5 c) is
  twice his ordinary phrases' swing, so our molto is wider than his in absolute terms. His
  ordinary notes are phrase notes under a second, where our vibrato is still blooming; which one
  sets the bass's ordinary level is the user's call.
- **Au talon: no build.** His three au talon phrases (attack 0.054 s, fall10 0.12 s, end -19 dB)
  are his martelé within a few hundredths (0.042 / 0.158 / -19.5), so a score's au talon plays as
  the adopted martelé. The score has no mark for it.
- **Double stops: a fix.** Two-second pairs on three seeds: the open fourths, the fifths G1/D2 and
  A1/E2, the octave E1/E2. The lower open string of A1/D2 and D2/G2 was 21-24 dB under the upper
  (silent): the left hand's open-string damping (`player.damp_open`, the bass's `DAMP_OPEN` 0.4)
  read only each chord's top note, so climbing E/A -> A/D it damped the A the new pair bows. Now
  a chord's strings are never damped while it sounds, and each open string a chord leaves is
  (`damp_open`; the violin and cello have it off, single notes bit for bit). After: every pair
  both voices, the two within 1.5-8 dB; the fifths pure (G1/D2's voices within 2 c of 3:2). He has
  no double stops to compare.
- **The C extension:** built afterwards, on by default since heard ("The C extension" below).

### The orchestral leftovers (2026-12-10)

Never checked on the bass before; the shared player's, through new takes (`sul_string`, `slides`,
`tremolo_pp`, `trem_pont`). Listening: `listen/group7_orchestral/`. Seed 7.

- A string mark (`sul:D`, A2-E3 on the D string): the plan places every note on the D; all in tune
  (median within 0.1 semitone), speaking in 50-60 ms.
- Expressive slides (`port`, one with `sul:D`): placed on one string each; 0.11-0.20 s pitch to
  pitch by YIN, which loses the pitch mid-slide. No file of his: by ear.
- Tremolo at pp (vel 0.15): 14-16 dB under the mf tremolo, 6.2-6.7 strokes a second (the rate is
  the same at every dynamic, the user's call). His levels can't check it: his pp single notes lie
  only 1.3-6.7 dB under his mf ones, so the files look normalized each.
- Tremolo sul ponticello (`trem pont`): x 1.8 (A1) to x 4.5-5.0 (D2-B2) brighter than the mf
  tremolo, 7-17 dB quieter; brighter than our held ponticello (x 2.6, his x 2.7), likely the
  tremolo's force (`TREMOLO_FORCE`) at the 30 mm place. No file of his: by ear.

### The C extension (2026-12-10, DB3, on by default)

`bass.EXTENSION` (True: the user heard
listen/group8_c_extension/ and "it works", 2026-12-10, gate's shorter open-E ring included). The E string is the same string carried past the nut to C1: its grid
1.3355 m (`extension_m`), its tension and losses unchanged. To the player C1-D#1 are the E string's
"open" notes with negative offsets (`bass.place`: no finger, no vibrato, no shift, as a mechanical
extension's keys); `bass.gate` turns the plan into contacts on the E string, each a finger column of
its own: the gate at the old nut (1.06 m less the stop's correction) for every E-string note from
E1 up, the keys at D#1 / D1 / C#1's places, none for C1, set 30 ms before their note, pressed over
10 ms; behind the closed gate a light damping touch (press 0.25) on the extension's string. All are
the E string's finger model (`FINGER`: a padded stop; provisional). The player's speaking length
for an open note is now `stop_m(length, offset)` (the extension's real length: with the nut's 1.06
m the bowed C1 sat 24 c flat and never settled; 0 offset is bit for bit, the violin and cello
unchanged). `test_the_c_extension_gates_the_e_string`.

Measured (`listen/group8_c_extension/`; three seeds bowed, YIN at 5 ms; speaking = first 60 ms
within 0.3 semitone), against his C1, D1, E1, F1 (mf):

| | C1 | C#1 | D1 | D#1 | E1 | F1 |
|---|---|---|---|---|---|---|
| ours bowed, speaks (s) | 0.19-0.85 | 0.28-0.37 | 0.16-0.35 | 0.19-0.23 | 0.12-0.28 | 0.21-0.34 |
| his (s) | 0.10 | - | 0.10 | - | 0.08 | 0.10 |
| ours bowed, cents | -3..+2 | +2..+11 | +2..+9 | +8..+9 | +6..+7 | +6..+19 |
| his, cents | +18 | - | +17 | - | +15 | +7 |

The extension's notes are in tune and speak, slowly: the E string's slow start (group 1), worse the
lower. Plucked: in tune (+8..+22 c, as the plucked E1's +13). Through the gate the open E1's pluck
falls 32 dB/s (25 without) and is 1 dB quieter: the gate damps as a fingertip; bowed it is within
0.3 dB. The user heard it and made it the default (2026-12-10); the Iowa 2012 bass, which has an
extension, is the reference to check its ring against if it is ever questioned.

### Gaps heard by the user, for later (2026-12-10)

The user, on groups 2-4's listening files: document these and come back once they have thought about
how to tackle them. The fits above stay the defaults; each gap is what the ear hears that the
measures did not catch.

1. **Natural harmonics don't work and sound nothing like his** (`listen/group2_colours/` 7-9). The
   measure (`philharmonia.harmonicity`, share on the harmonic's partials) said they speak (0.98-1.00
   on four of six, the rest the previous note ringing); the ear says no. To look at: what the
   touch leaves of the open string's other partials (the measure counts the harmonic's partials,
   not the open string's fundamental under it), the touch's place and pressure (`HARMONIC_TOUCH_R`,
   the violin's fingertip on far heavier strings), the bow's place on the segment, his notes' own
   spectra note by note against ours.
2. **Spiccato sounds like plucking, not bowing** (`listen/group3_off_the_string/` 2). The envelope
   matched his (attack 0.040 s, fall 0.160, end -16.3 dB), so the fault is inside the note: no note
   of the take reaches Helmholtz motion (0 of 15 per string, `sweeps/spiccato_new.json`), each
   contact too short for the bowed motion to form on the low strings, so what sounds is the string's
   free ring after a bump. To look at: the contact's length against the string's period (a slower
   bounce, the hair's place), the bow's speed during the contact, his notes' bowed share (the floor
   between harmonics in the contact), the same as the low strings' slow start (group 1).
3. **Our pizzicato is much darker than his.** The measure: centroid 108 Hz against his 115 on single
   notes, close; the ear hears more. To look at: the spectrum above 500 Hz note by note (the
   centroid is dominated by the fundamental's band), the pluck's place (`PIZZ_X_M`) and the finger's
   width and slip (the pad 16 mm, slip 2.4 ms: a soft wide pluck), the stopped notes' finger loss,
   the radiation's top on plucks. His are one player's mp3s; Iowa's two basses as a second opinion.
4. **His snaps hit the fingerboard audibly; ours don't.** Since the angle (55 deg) and the 1 ms
   pinch, the board chatter is gone and so is the slap. Straight up, ours chattered (~90 impacts in
   0.12 s) and died. To look at: one clear slap then the ring, i.e. the board's contact (stiffness,
   loss, `BOARD` heights at the end) such that the string bounces off it once or twice; the pull's
   size at 55 deg (its vertical share may no longer reach the board); his slap's band and level in
   the first 20 ms.
5. **Battuto is a dark knock** (the user, 2026-12-10: "kind of like a dark knock, but this is a
   malady of the other string instruments as well"; then: ours "sound like if you were to put your
   ear on the string and listen to someone knock on it, and his sounds like hitting the string but
   listening to it in the room"; his "bright, almost like he's snapping the string back"; filed
   away). Not the room: the measure that matches the ear is the knock against the ring (rms over
   the first 15 ms re 60-300 ms after the onset): his 10 notes -11.7 to +5.1 dB (median ~-5), ours
   +3 to +13 (median ~+8); and the ring's h3-h8 re h1-h3: his -8 to -28 dB, ours -21 to -41. (A
   spectral centroid over the whole note hid it: the fundamental dominates.) The cause found: **our
   stick stays on the string 21-28 ms** on every note (`out["strike_n"]`), a push as long as an
   E1's period, which excites little above the fundamental and leaves the knock. His harmonics need
   a contact of ~3 ms or less. Nothing tried changes it (seed 7, the battuto take): the contact's
   stiffness x 0.07-3, the strike's angle 30-90 deg, the stick sliding across the string with
   wood's friction (the cello's `BATTUTO_SLIDE`, x 1 and x 2 lateral), the body's vertical
   stiffness x 4, the place on the string 0.05 m, the grip's stiffness x 0.2-5, a bow with no hand:
   contact 21-28 ms, knock over ring +1 to +13 dB throughout. It is the physics as modelled: a heavy,
   mostly rigid bow (effective mass tens of grams at low frequency) landing on a string whose
   impedance is a few kg/s, so the string can't throw it back quickly. What a real stroke does that
   ours doesn't is the open question (the player's hand lifting the bow, the hair striking with the
   stick, the string rolling off the round stick, the stick's flexure at the hit). The violin's and
   cello's battuto share the model and likely the gap. Their contacts are worth measuring the same
   way first.

   **The stick held on the string** (the user's idea, same day: the bow hits and stays until the
   string's vibration, striking it again and again, is damped). `engine.StruckBow.hold_n` /
   `hold_s` (0: off; the violin and cello unchanged), the bass's `BATTUTO_HOLD_N` / `_S` (off; 0.5
   s): the hand's force toward the string at the contact, the stick not counted as gone while held.
   Seed 7, the battuto take, knock re ring / the ring's h3-8 / h9-16 (dB): none +3..+13 / -21..-41 /
   -27..-60; 0.5 N -13..+7 / -20..-35 / -18..-43; 1 N -10..+1 / -30..-35 / -27..-36; 2 N -9..-1 /
   -27..-35 / -24..-37; 4 N -2..+4 / -22..-40 / -21..-35 (the stick down 0.3 s at a time); his
   -12..+5 (median -5) / -8..-28 / -27..-54. At 1-2 N the knock no longer leads and the top rings as
   his; the middle (h3-8) stays 10-20 dB under his. Not a fast buzz: the stick re-lands a few times
   a note, each contact ~30-40 ms. Unheard: `listen/group5_col_legno/` 7 (1 N), 8 (2 N). The user
   (same day): closer to real physics but too gentle: "a fast whack and really press down". A ramp,
   harder each time (`listen/group5_col_legno/` 9, 10; the render script is a scratch one): strike
   speed / hold 1.8 m/s 1 N to 14 m/s 35 N in six levels (the default mf strike 0.38 m/s), peak
   contact 34 -> 309 N, stable throughout. Pressed that hard the string reaches the fingerboard
   (its end 0.2 m from the bridge, E 8 mm over it): the bass's `BATTUTO_BOARD` (off) puts `BOARD`
   under struck strings as under snap pizzicato; 9 with it, 10 without (+4-15 dB of peak). The user:
   "weird, still sounds gentle, something is obviously wrong": even 309 N of contact sounds
   gentle, so the fault is likely downstream of the strike (how the struck string's motion reaches
   the bridge and the radiation: the vertical polarization's path, `Body.bv` / `cv`, fitted for the
   cello's boom), not the hit. Parked: today's default stays; revisit before rendering Holst's Mars.
