# The new stop's two costs, for the ear (session 9, 2026-12-08)

`scripts/strings/cello_ring_costs.py`; -20 LUFS, dry. `new` = the adopted stop (k 5e4, r 100), `old` =
sessions 1-8's (k 2.6e5, r 30). The label at the end of each C#4 file is the motion over 0.8-1.9 s.

## C#4 sul C at pp (25 semitones up the C string, ~16 cm speaking length, the bow at 0.4 N)

| | seeds 1061-1066 |
|---|---|
| `old` | 6 / 6 Helmholtz |
| `new` | 2 / 6 (1061, 1066 multiple; 1063, 1065 raucous) |
| `new_pp_x1.3` (pp's force x 1.3, ~0.52 N) | 6 / 6 Helmholtz |
| `Cs4_sulC_pp_iowa_real.wav` | Iowa's cellist on the same note (the middle of his held note) |

## The C major scale (`scale_c`, mf, 0.55 s a note), five seeds each

Notes out of Helmholtz motion or on the octave, by seed (the last note, C2 at 15.6 s, is flagged in all
ten: the measure reads the release, ignore it):

| | out of Helmholtz | of which on the octave |
|---|---|---|
| `old` | 22 | 2 (G2 at 2.4 s, seeds 7, 8) |
| `new` | 27 | 8 (all on the G string) |

Where to listen for the octave (the same spots on `old` for comparison):
- `scale_c_new_seed9`: B2 at 3.5 s, C3 at 4.05 s, G2 at 13.4 s;
- `scale_c_new_seed7`: G2 at 2.4 s, A2 at 12.85 s;
- `scale_c_new_seed11`: G2 at 2.4 s, A2 at 2.95 s;
- `scale_c_new_seed10`: C3 at 4.05 s.

The raucous notes (C3 at 4.05 / 11.75 s, G3 at 6.25 s, F3 at 10.1 s) come on both stops.
The full list is in `costs.json`.
