# The tuba's T4: the first listening set (2026-12-16)

`scripts/brass/tuba_listen.py listen --nl 1` and `reference`; docs/brass/TUBA_PLAN.md "T4". Every
file dry and in the project's plate (`_plate`), at -20 LUFS, 48 kHz. All at mf (the provisional
breath), the "tuba" lip on the main slide pushed in 6.3 mm (`t3/table_tuba_slide.json`), the
bore's steepening on (as on the horn's set), the player `brass.perform` (pistons, tongue, the
lips' glide at a slur).

`listen/`:

| File | What it isolates |
|---|---|
| `scale_power.wav` | a B flat scale B flat 1-B flat 3, tongued, up and back, heard as the sound power |
| `scale_side_90.wav` | the same take heard 90 deg off the bell's axis at 1 m (darker at 1.5-4 kHz, too dark at 4-8 kHz) |
| `low_line_power.wav` | F2, C2, B flat 1, G1, F1 held 1.5 s: the bottom's weight and its fundamental |
| `call_power.wav` | a call over the open notes, tongued, then B flat 1 long |
| `slur_power.wav` | the same call slurred: the lips' move between partials |

`reference/`: TinySOL's tubist's own mf notes laid out as each phrase (each note its file's held
part cut to the phrase's length, 20 ms fades): `<phrase>_tinysol.wav`. Their room and microphone.

The screen (each note's pitch and steadiness over 35-90 % of it, `listen/listen.json`): every note
speaks, all within 6 c of pitch; three short tongued notes still settling (the scale's F2 0.87 dB
cycle to cycle, the call's F2 0.64 and B flat 2 0.55; the pass line 0.5).

Known before listening: from B flat 2 up the top above 1.5 kHz is 15-30 dB brighter than TinySOL's
mf (the playbook's first stop point; docs/fable/HANDOFF_TUBA_TOP.md). The low notes' bands are
TinySOL's within a few dB; F sharp 1-G sharp 1's fundamental is stronger than the players'.
