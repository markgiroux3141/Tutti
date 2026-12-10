# One note each, the bow lifting off at full speed, nothing damping the string

Open D, mf, 4 s of ring, -20 LUFS, no EQ, no plate. The bow doesn't slow before it leaves (so it
doesn't drag the string aside and pluck it). No finger, no hand damping.

- ours_staccato_open_D_bow_lifts_free: bowed 0.16 s, then off.
- ours_detache_open_D_bow_lifts_free: bowed the whole 0.4 s note, then off.

The free string's ring falls 11 dB a second (its own losses, fitted to Iowa's open strings).
Between his notes, his staccato falls ~118 dB a second and his détaché ~50: his strings are
damped (the bow stopping on them), and what lingers under about -20 dB is most likely his room.
His phrase files are cut 0.05-0.34 s after the last note, so there is no free tail of his to
compare with. Source: scripts/strings/bass_ring_test.py, ring.json.
