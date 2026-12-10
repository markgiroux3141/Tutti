# The trill and the tremolo on the bass (2026-12-10)

All -20 LUFS, dry, no EQ, seed 7. `scripts/strings/bass_articulations.py`; the renders by
`_listen_job` (settings over `bass.PROFILE`).

## The trill (the user: "fix the trill to match his speed")

His F1 trill read by the two notes' 4th harmonics (`bass_articulations.trill_rate`; the old reader,
`philharmonia.trill_track`, misreads a trill 5 Hz apart): 9.2 notes a second on his mp3, 9.8 on this
48 kHz copy; his level's modulation 4.4-4.9 Hz a cycle (8.8-9.8 notes). `bass.PROFILE["TRILL_RATE"]`
9.2 is the default now.

| file | notes a second (F1, B1, E2, A2) |
|---|---|
| trill_1_his_F1 | 9.8 |
| trill_2_ours_9_a_second_now | 9.2 / 9.8 / 8.4 / 7.8 |
| trill_3_ours_14_a_second_the_cellos | 14.6 / 13.9 / 12.0 / 11.2 (the old default) |

## The tremolo (the user: "pretty much scratches and doesn't sound cleanly")

His three tremolo phrases: strokes 10.4 (A1), 5.8 (F#2), 6.7 (B2) a second. The energy between the
harmonics does not show the scratch: his own tremolo is as noisy (500 Hz -1 to -2 dB, 1 kHz -4 to -5
re the harmonics, his room's) as ours (-6 to -12). The candidates (notes A1, D2, F#2, B2, 2 s each):

| file | strokes a second (measured) | noise 500 / 1000 Hz re harmonics, dB |
|---|---|---|
| tremolo_1_his_F#2, tremolo_1_his_A1 | 5.8, 10.4 | -1.1 / -3.7, -2.0 / -5.3 |
| tremolo_2_ours_inherited_cellists_12_a_second | 5.5-11.6 (the level reads it unevenly) | -6 to -8 / -6 to -9 |
| tremolo_3_ours_8_a_second | 6.7-8.5 | -7 to -9.5 / -5 to -10.6 |
| tremolo_4_ours_8_a_second_lighter_dip_at_the_turn (force x 0.4, the cello's turn dip) | 4.6-8.7 | -6 to -9 / -5 to -10 |
| tremolo_5_ours_6_a_second | 5.0-6.7 | -8 to -12 / -5.5 to -11 |

The tremolo candidates at 12 and 8 a second and the trill at 14 were deleted once the user chose his speeds (2026-12-10).
