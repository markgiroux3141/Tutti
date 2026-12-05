# The oboe's settled embouchure (2026-12-05, built behind a switch; off in the main oboe)

The build of `docs/fable/HANDOFF_OBOE_SETTLE_ADOPT.md` (on branch `spike/reed-deep`), without the leak (the user,
2026-12-05: "no leak"; `reports/woodwind/oboe_leak/README.md`). A note is tongued on its cell; once the tongue lets
go (key + `TONGUE_DELAY_S`) the lips move over 50 ms to a pinched, more damped cell with the breath held, and stay
there to the release. Tool: `scripts/woodwind/oboe_settle.py`; the candidate is
`searched_mix3_config.json` here, played anywhere through `$VARIMU_OBOE`.

## The switch

- `oboe_design.Oboe.settle` (per note: k_s x, p_M x, damping x, reed Hz x on the note's mf cell), `settle_start_s`,
  `settle_s`, `settle_slur` ("straight" | "attack"), `settle_slur_s`; read from a config's `settle` block
  (`main_oboe_from`). Empty in `config/woodwind/oboe.json`: the main oboe is unchanged, bit for bit.
- `oboe_design.settle_embouchure` applies it in `perform` (not for `ideal`, so the fits and `key()` never see it):
  a geometric (log-linear) ramp per control. A raised cosine squeaked A#3's attack; the log-linear one matches
  `oboe_emitter.settled_run` sample for sample.
- `settle_weight(vel)` = (1 - ff share)(1 - pp share): in full from mp to mf, none at pp and ff (ff is today's ff
  cell). `dynamics.oboe_embouchure` follows it through a note's dynamic, the area stiffness included, so a
  crescendo to ff unsettles the note.
- Tests: `tests/woodwind/test_oboe_design.py` (the move, the weights, the config block),
  `tests/woodwind/test_woodwind_dynamics.py` (a crescendo to ff). Targeted run: 61 passed.

## What decided it

1. **The recipe (the darkness study's states, approved by ear on single notes) doesn't survive phrases.**
   `gate.json` (slurs up / down / mixed, 45 ms re-attacks, a fast run; mp / mf / f, 2 seeds; bad notes of 426):
   main 15, recipe 63 (slurred straight), recipe "attack" (back through the attack cell) 33, the move over 100 ms
   65, over 250 ms 63; holding the attack cell 0.04-0.15 s before settling 24-29 of 180 (`gate_hold.json`). Held:
   the mp breath x 0.95 silences 7 of 8 recipe notes (`held_mp_breath.json`). The recipe's states sit on their
   threshold.
2. **A search for robust states** (`search`, `search.json`, log `search.log`, 95 min on 14 cores): every note,
   6 x 5 x 6 x 4 = 720 points (k_s 1.2-3.0, p_M 0.8-1.3, damping 1-6, reed Hz 0.85-1.3), each played tongued and
   settled as it will be. A state passes when it speaks steady (no audit fault, no squeak / octave / twelfth /
   warble / double) and within 10 c (or no further off than today) at the breath x 0.88 (mp less 5 %), x 1.0 and,
   for the survivors, x 0.95 / 1.05 and seeds 2-3; and all its grid neighbours pass too. **11 of 32 notes have one.**
   A#3, C#4, E4, F4, G#4, A#4, D#5, F5, F#5, D#6, F6; none for B3, C4, D4, D#4, F#4, G4, A4, B4, C5 or most of the top.
   The handoff's rule (the level nearest Iowa's mf - ff step under today's, then the swing nearest 1.1 p_M) is in
   `search_states.json`; the darkest robust state in the level window in `search_states_dark.json`.
3. **The gate on the searched states** (`gate_searched.json`, `gate_mix.json`, `gate_mix3.json`; of 426):
   the rule's 18, the darkest 22 (A#3's darkest fails 45 ms re-tonguing at mp / mf: 7 notes), the darkest less A#3 16.
   Straight slurs vs "attack": 23 vs 22, so "attack" stays.
4. **The bench** (`reed_phrases.py` + `oboe_option1.py phrases`, 2 seeds): the darkest less A#3 73 of 688, all 3
   extra on low_tongued's C#4 (break / in-between); C#4 on the rule's state or on today's cell: 48 of 240, main's.
   **The candidate (mix3)** = the darkest states, A#3 and G#4 on today's cell (G#4's robust states are brighter),
   C#4 the rule's state: `search_states_mix3.json` -> `searched_mix3_config.json`, slur "attack".

## The candidate against the main oboe and the players

| | main | candidate |
|---|---|---|
| phrase bench (bad of 688) | 70 | **70** (same breakdown: low_tongued 48, octave_slurs 9, mid scale 11, low_held 2) |
| slur gate (bad of 426) | 15 | 16 (C5 after a slur at f, seed 1) |
| K. 314, 6 takes (bad of 664) | 163 | 162 (5 notes better, 4 worse, all short notes in runs) |
| tops in the Iowa-Philharmonia mf band | 4 of 32 | 5 of 32 (F#5 joins) |
| mf -> ff rise of the top, median (Iowa 10.0 dB) | 0.6 dB | 1.2 dB |
| mf -> ff rise of the level, median (Iowa 2.4 dB) | 1.0 dB | 1.9 dB |

The 9 settled notes at mf (4-16 kHz top, dB; cents on the held note; `checks_searched_mix3.json`):

| note | state (k_s, p_M, damp, Hz) | top today -> settled | cents today -> settled | ff top | Iowa mf / ff | Phil mf |
|---|---|---|---|---|---|---|
| C#4 | 1.4, 0.9, 1.0, 1.0 | -15.7 -> -19.5 | -17 -> 0 | -16.1 | -28.6 / -18.4 | -47.7 |
| E4 | 1.2, 0.9, 6.0, 1.3 | -18.6 -> -25.6 | +7 -> +3 | -18.2 | -39.3 / -34.5 | -48.1 |
| F4 | 2.0, 0.8, 4.0, 0.85 | -13.9 -> -25.6 | -14 -> +4 | -15.3 | -41.3 / -30.4 | -44.5 |
| A#4 | 1.2, 1.0, 1.5, 0.85 | -21.5 -> -25.9 | +18 -> +6 | -18.3 | -37.9 / -28.2 | -50.5 |
| D#5 | 1.2, 0.9, 3.0, 1.3 | -26.5 -> -31.3 | 0 -> +3 | -20.6 | -31.6 / -25.0 | -48.1 |
| F5 | 1.4, 0.9, 6.0, 1.3 | -18.4 -> -31.2 | 0 -> +3 | -23.0 | -34.1 / -29.0 | -49.7 |
| F#5 | 2.0, 1.0, 1.5, 1.15 | -31.4 -> -45.0 | -22 -> +8 | -29.5 | -34.9 / -17.2 | -48.5 |
| D#6 | 2.0, 1.0, 1.0, 1.0 | -27.4 -> -39.8 | -15 -> -6 | -26.3 | -27.3 / -13.4 | -40.6 |
| F6 | 1.7, 0.8, 1.0, 1.0 | -4.5 -> -16.6 | -21 -> -6 | -7.9 | -18.7 / -18.1 | -26.4 |

On those notes the top now rises 3-16 dB from mf to ff, as the players' does (today's cells: about 0), and each
plays 1.5-4.5 dB quieter at mf (the level step the rule aims at). The tuning comes nearer on 7 of 9 notes.

## Listening (`listen/`, dry, -20 LUFS each, 82 files)

- `<note>_<mf|ff>_a_main.wav` / `_b_searched_mix3.wav` / `_z_iowa.wav` / `_z_philharmonia.wav`: held notes,
  the 9 settled notes (the others are identical by construction).
- `scale_tongued_mf_*`, `phrase_slurred_mf_*`: A#3-F5 tongued, C4-A4-C4 slurred.
- `k314_b32-47_*`, `k314_b39-47_*`, `k314_b82-90_*`: Mozart's K. 314 (full takes, plate too, in
  `reports/woodwind/mozart_k314_main1205/` and `mozart_k314_settle/`).

## Known limits

- **The kazoo notes aren't reached.** No robust settled state exists for B3, C4, D4, D#4; A#3's darkest robust
  state fails fast re-tonguing, and its rule state isn't darker (-22.9 vs -22.2). The low register stays 6-24 dB
  over Iowa's mf top. Darker states exist there (the recipe's E4 -39.0) but none survive mp's breath less 5 %.
  The handoff predicted this ("This candidate doesn't fix the kazoo").
- **Darkness vs margin:** E4's darkest robust state is -29.5 at the 0.88 floor and -33.1 at 0.95
  (`search_E4_floor.json`); the floor stays at mp less 5 % (robustness first).
- **No source says real oboists move the embouchure after the attack.** Grothe (Sec. 4.3) is the source that a
  tight embouchure with a small slit is the soft one; the states are `design: searched`, never measured.
- The tube was fitted with the attack cells; the settled cells' pitch is the search's (within 10 c), the lips'
  tuning (`lips_tuned`) not redone.

## Files

`search.json` (per note: today, the rule's, the darkest), `search_stage1.json` / `search_stage2.json` (every run;
the search resumes from them), `search_states*.json` (the picks; `_mix3` the candidate), `*_config.json` (the
configs tried), `gate*.json` / `.log`, `held_mp_breath.json`, `players.json` (Iowa / Philharmonia tops and
levels), `checks_searched_mix3.json`, `k314_audit.json` / `.log`, `bench_*.log`. The bench rows:
`reports/woodwind/oboe/option1/phrases_{main1205,mix3}.json`.
