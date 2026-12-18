# The first strokes: TI5's first listening set (2026-12-18)

`scripts/percussion/timpani_first.py levels | render` -> `levels.json`, `screen.json`, `listen/`.
**Heard (2026-12-18): "pitch and decay seem ok, but the sound is still very off ... almost no top end and it sounds a bit like someone tapping their knuckles on a large drum filled with water." Kept as the "before" of the next set. Nothing here is a default.**

The large Kolberg drum (Fleischer's replica, kettle A, the 0.19 mm Mylar head) tuned to E2 / A2 /
D3 (1175 / 2700 / 4981 N/m), struck 12 cm from the rim (Fleischer 1/05 5.4.2) by Rhaouti's felt
mallet (reports/percussion/timpani/mallet/README.md), heard at 3 m, 60 deg from the head's axis,
on the side away from the strike (`stroke.Listener`), anechoic, 6 s. Every mode the stroke plays
is in reports/percussion/timpani/response/README.md; the losses in .../loss/README.md.

## The files (`listen/`, 48 kHz float, one loudness for the whole set)

| | pp (0.16 m/s) | mf (1.4 m/s) | ff (5.16 m/s) |
|---|---|---|---|
| E2 | `E2_pp` | `E2_mf`, `E2_mf_head_only` | `E2_ff` |
| A2 | `A2_pp` | `A2_mf`, `A2_mf_head_only` | `A2_ff` |
| D3 | `D3_pp` | `D3_mf`, `D3_mf_head_only` | `D3_ff` |

Beside each, `<note>_<dyn>_vcsl_<drum>`: VCSL "Timpani 2"'s drum nearest the note (E2
Timpani1C 82.2 Hz, A2 Timpani2B 112.4 Hz (+37 c), D3 Timpani3C 146.9 Hz), its velocity layers 2 /
3 / 5 for pp / mf / ff, round robin 1, the "main" microphone in a room. `_head_only` is the same
stroke without the stand-in for the stand's and joints' loss (the head's film and the air only).

**Loudness:** each file is put at -20 LUFS, then the whole set is lowered by the one amount that
keeps the loudest peak under 0.99 (`screen.json` "set_lufs"): a single stroke is all transient
(VCSL's A2 ff peaks 7.7 dB over full scale at -20 LUFS), and lowering only the files that clip
would unmatch the pairs. **The set is at -27.8 LUFS.** The dynamics are heard as timbre, not level.

**The dynamics:** mf is Rhaouti's measured stroke (1.4 m/s); pp and ff are the velocities that put
the sound power (first second) on Weinzierl 2018's timpani pp and ff (58 / 108 dB re 1 pW): pp
puts the quietest note (D3) at 58, ff the loudest (D3) at 108. As played, L_W(1 s): E2 69.5 /
92.2 / 98.9, A2 68.2 / 96.0 / 105.8, D3 57.9 / 95.0 / 108.0 dB.

## The screen

**Pitch.** Every principal on its note (82.4 / 110.0 / 146.8 Hz).

**Decays** (T60 of (1,1) / (2,1) / (3,1) in s, mf; the stand-in is fitted to Fleischer, so his
agreement is by construction and VCSL is the independent check):

| | ours | Fleischer (kettle A, mean of three methods) | VCSL (another drum, a room) |
|---|---|---|---|
| E2 | 4.8 / 11.0 / 7.6 | (D2 4.9 / 12.1 / 7.3) | 3.2 / 12.1 / 11.0 |
| A2 | 3.7 / 7.8 / 9.0 | 3.7 / 7.9 / 9.2 | 2.5 / 9.0 / 11.2 |
| D3 | 1.2 / 3.0 / 4.3 | 1.24 / 3.0 / 4.9 | 1.9 / 5.8 / 3.0 |

Without the stand-in (`_head_only`) E2 rings twice as long (11.3 / 21.8 / 16.1 s).

**The partials' balance.** Against the one measured spectrum of this drum (Fleischer 1/08
Abb. 18: A2, kettle A, anechoic at 3 m, a long-window magnitude spectrum, read off the plot:
fifth -1.7 dB re the principal, octave -19, the 2.5 -22) on the same measure: our A2's fifth
-5.1 to -6.9 dB, octave -13.5 to -19.6, the 2.5 -26 to -29. So the fifth 3-5 dB weak, the octave
right, the 2.5 4-7 dB weak, at one stroke strength and one microphone place each (Fleischer:
partial levels "depend on so many imponderables of the stroke and the measurement"). VCSL's
drums are no balance reference: their fifths stand 2-24 dB **over** their principals on the
same measure.

**The top.** Rhaouti's measured drum: lines above 700 Hz about 60 dB under the main peaks
(3 s spectrum; his model ~5 dB over that). Ours at mf: the strongest line 0.7-1.5 kHz -48 to
-71 dB (E2 -68, A2 -71, D3 -48). **Above 1.5 kHz ours is nearly empty** (-80 to -150 dB re the main
line; VCSL's ff -39 to -51), and in the first 60 ms the energy above 2 kHz is -43 to -105 dB re
below 700 Hz against VCSL's -14 to -61. The model is Rhaouti's, which leaves out the felt's
hysteresis, the stick, and a contact patch that grows from a point during the stroke (a fixed
3.6 cm patch averages away wavelengths under ~5 cm: above ~2 kHz at A2). Expect the strokes to
sound soft-edged, without the felt's "thock".

**The glide.** Berger's tension: 1-5 c at 30 ms, under 1 c by 0.1 s, at every dynamic. VCSL has
no clean glide to compare with (`analysis.glide_cents`'s first reading, a median +47 c at ff,
was that measure jumping between peaks): tracked in a +-80 c band, one D3 ff stroke goes +44 c at
30 ms to +7 c at 0.4 s (the sign and shape of a tension glide), its round-robin pair is flat, A2
ff is flat, E2's principal is a beating pair (strokes of the same drum disagree by 50 c at 1.5 s).
No published timpani glide was found (Rossing's 16 % is the tsuzumi, its cords loosened by hand).

**Not in the model, audible in VCSL:** the beating of split partials (a real head's tension is
not uniform: Rhaouti 1999 Fig. 13-14), the room, the stick's noise.

## Open

- The top above 1.5 kHz and the attack (the contact model above).
- The fifth 3-5 dB weak against Abb. 18; D3's (0,1) 12-13 dB weak at the strike point.
- pp extrapolates the felt law under Rhaouti's fitted force range (~1 N peak).
- E2 cannot reach 108 dB (100 at 8 m/s).
- One listening point; the room's nine channels are not built.
