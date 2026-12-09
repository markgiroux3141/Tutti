# The ring: the new stop, adopted (session 9, 2026-12-08)

docs/strings/CELLO_PLAN.md "The ring". Every file at -20 LUFS, 48 kHz, dry, seed 7, on the stop adopted
by the user ("stop9 sounds proper", 2026-12-08): k 5e4 N/m, r 100 kg/s, fitted to Iowa's and the
Philharmonia cellist's stopped pizzicato decays. Session 8's stop (k 2.6e5, r 30) rang 3-7 x too long
on stopped notes' low partials; its renders (the A side) are deleted.

- `pizz_*`, `spiccato*`: beside `real_pizz-*` and `real_spiccato_*`. `spiccato_repeated` is on an open
  string, which the stop doesn't touch.
- `bach_1007`, `scale_c`, `legato_tenor`, `open_strings`, `dynamics_g2`: the bowed takes on the new stop.
- `../note/`: single stopped notes (F#2 on the C, E3 on the D) beside Iowa's and the cellist's, matched on
  the first 100 ms (`scripts/strings/cello_pizz_note.py`).

Measured against the old stop:
- pizz, Iowa's stopped T20 x 1.68 -> x 0.71; the cellist's p phrase +6.8 -> +2.9 dB at 0.3 s; single
  notes: F#2 -14.6 -> -29.2 dB at 1.2 s (Iowa -31.7), E3 -23.1 -> -39.1 (Iowa -25.1).
- spiccato's tail at the next stroke -13.1 -> -15.9 dB (his -26), its fall to -10 dB 292 -> 178 ms
  (his 108). The open-string wedges don't move.
- staccato's tail -20.2 -> -20.4 (his -28.5): unchanged, so it is the resting bow's, not the free string's.
- the tone set: mf / ff spectra within 0.9 dB per third octave, Helmholtz 100 %; pp 42 -> 41 of 42 (C#4
  high on the C string at pp, 2 of 6 seeds in Helmholtz, was 6 of 6).
- the phrases over 5 seeds (`cello_ring_seeds.py`): Bach stopped notes in Helmholtz 134 -> 130 of 200
  (octaves 36 -> 39), the scale's 91 -> 86 of 105 (octaves 0 -> 5), the legato 40 / 40 both (+2.8 ->
  +4.6 c).

The first A / B render had a bug: the pool's workers kept the last job's stop, so the pizz and spiccato B
files were played on A's stop (the user: "almost no difference"). Fixed (every job sets its stop) and
re-rendered before the verdict.
