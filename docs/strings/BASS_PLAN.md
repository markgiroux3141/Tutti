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
- The C extension (DB3): the E string as a 1.3355 m C1 string with a gate stop at E1; the engine
  carries one finger per string, so the gate needs a second contact or a reshaped string.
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
