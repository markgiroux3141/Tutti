# Martelé on the bass: the bite against a clean start (2026-12-10)

All at -20 LUFS, dry, no EQ, seed 7. Ours: the scale three notes a string (E1 F#1 G#1 | A1 B1 C#2 |
D2 E2 F#2 | G2 A2 B2) at his phrases' spacing (0.41 s), `scripts/strings/bass_articulations.py`.

| file | what | Helmholtz E / A / D / G (3 seeds) | attack / fall / end (his 0.042 s / 0.158 s / -19.5 dB) |
|---|---|---|---|
| 1_his_martele_E2 | the Philharmonia bassist's martelé phrase on E2 | | |
| 2_ours_inherited_violins_martele | the violin's: bite x 2.5 eased over 0.15 s, 6 m/s^2, stopped at half the note | 0 / 0 / 0 / 0.22 | 0.056 / 0.09 / -30.8 |
| 3_ours_gentle_bite_longer_stroke | bite x 1.5 eased over 30 ms, 10 m/s^2, stopped at 3/4 | 0.44 / 0.33 / 0.78 / 0.67 | 0.14* / 0.10 / -23.3 |
| 4_ours_full_bite_short_ease_longer_stroke | bite x 2.5 eased over 30 ms, 10 m/s^2, stopped at 3/4 | 0.11 / 0.33 / 0.44 / 0.44 | 0.13* / 0.12 / -21.1 |

\* with the stroke at 3/4 the notes join, and the level onsets merge (the attack reads long).
The sweeps: reports/strings/bass/articulations/sweeps/martele_*.json (17 settings x 3 seeds).
