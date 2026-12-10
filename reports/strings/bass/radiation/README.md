# The bass's radiation refit (2026-12-10)

The user, on the listening takes going through two EQs (the three basses' shared curve and the
octave trim onto the bassist's balance): "we shouldn't be using an eq curve to mask the sound of the
instrument". So the body's own radiating areas were refitted to what those curves stood for, with no
EQ anywhere. Code: `scripts/strings/bass_radiation_refit.py`. Record: docs/strings/BASS_PLAN.md
"The radiation refit".

## Listening (`listen/`, -20 LUFS, no plate, no EQ unless named)

The Ode as approved (`ode11_7`: the slurs, dynamics, vibrato, the hand on the open string; the
user's bowed-tone picks set at run time):

| file | what |
|---|---|
| `ode_approved_two_eqs.wav` | the approved take, through the two EQs (the target the user had) |
| `ode_raw_no_eq.wav` | the same, the old body (draw 1, session 2's law), no EQ |
| `ode_draw20_cancel_flip_coincidence.wav` | **the user's pick** ("the best one") |
| `ode_draw20_default.wav` | the bass's defaults now (the pick written in): 0.11 dB rms from the pick in third-octave shape (the dynamics map now reads draw 20's tensions at import; the pick's render read draw 1's) |
| `ode_draw20_refit_own_forces.wav` | for the ear: the same law refitted on draw 20's own bridge forces; as good on the data (7.01 dB both), 1.8 dB rms different: +3..+5 dB at 80-100 Hz, -4.5 at 125, -2.7 at 250, its octave balance nearer the bassist's |
| `his_phrase_reference.wav` | the Philharmonia bassist's legato phrase (another tune: a reference for the colour). It lies lower (A1-G#2), with its weight in the 2nd-3rd harmonics, so at the same -20 LUFS it sounds louder than the Ode (the user, 2026-12-10) |
| `his_notes_at_the_odes_pitches.wav` | the like-for-like reference: his own mf single notes at the Ode's pitches (D2 E2 F#2 G2 A2 and down; A2 his 1 s note, the rest 1.5 s), `bass_radiation_refit.py his_notes` |

### Why the phrase sounds louder

Every file is -20.0 LUFS integrated (short-term medians within 1 dB). The loudness is not the
fault; the register and the harmonic balance are. Each harmonic's share of a note (median, dB re
the first ten):

| | h1 | h2 | h3 | h4 | h5 |
|---|---|---|---|---|---|
| his phrase (A1-G#2, 19 notes) | -9.9 | -3.5 | -9.6 | -17.8 | -17.5 |
| his single notes, D2-A2 (8) | -1.1 | -10.8 | -13.3 | -16.9 | -26.0 |
| Iowa 2001, D2-A2 (27) | -1.1 | -7.8 | -21.5 | -19.8 | -26.7 |
| Iowa 2012, D2-A2 (26) | -0.6 | -9.7 | -20.5 | -23.2 | -23.3 |
| ours, the Ode (30) | -0.5 | -11.6 | -22.2 | -22.5 | -21.6 |

At D2-A2 every bass, ours included, puts ~80-90 % of a note in the fundamental (73-110 Hz), where
ears and small speakers are weak; the phrase's fundamentals (55-104 Hz) sit under the body's air
mode and its weight moves to h2-h3. Through a speaker rolling off below 120 / 160 / 200 Hz the
LUFS read: phrase -24.8 / -28.2 / -30.3, his notes at the Ode's pitches -25.5 / -28.6 / -30.5, ours
-27.5 / -31.4 / -33.4. So 2-3 dB of the gap remains like for like: ours sits with the two Iowa
basses at h3-h4, the Philharmonia bassist is 5-9 dB richer there (the fit is the three's consensus).

## Numbers

Harmonic shape against three real basses, left-out notes (rms dB; Philharmonia / Iowa 2001 / Iowa
2012, each note's level free): the old body 8.25 (old bowing's forces); a free EQ curve per sixth
octave 5.57 (the bound); the pick 7.0. GBA08 Fig. 8 (hammer to sound on the model's own bass, 63-500
Hz): 7.9 -> 5.1 dB rms; its 40 Hz band +9.5 -> +2.6 dB. Brown 2004 (sound per bridge acceleration):
8.1 -> 8.7 dB rms, ours 9-16 dB over his at 1.6-2.5 kHz on every candidate (open).

| file | what |
|---|---|
| `check.json` | draw 1: today, the law refitted, the areas free, P119 flipped, the EQ bound |
| `draws.json`, `move.json`, `draws_cancel.json` | the old bowing's forces: 20 draws; A0 / T1 moved (no gain); the cancellation |
| `draws_picks.json`, `draws_picks_coincidence.json` | the picks' forces (draw 1): 20 draws x the variants |
| `draw20_own_forces.json`, `cand_draw20_*.json` | draw 20 on its own forces; the two candidates, level-matched |
| `ode_check*.json` | the Ode's octave balance against his phrase and its shape against the approved take |
