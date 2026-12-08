# Cello vibrato: the cellists' rules vs the old sine (2026-12-08)

All files are -20 LUFS, dry, seed 7.

| file | what |
|---|---|
| `model_lyrical_rules.wav` | an invented lyrical phrase with the cellists' vibrato rules (new, now the default) |
| `model_lyrical_sine.wav` | the same with the old vibrato |
| `real_urmp_jerusalem.wav`, `real_urmp_jupiter.wav` | 20 s of URMP's cellists (Jerusalem from 0:23, Jupiter from 0:07) |

The phrase has:
- long notes;
- a run of eighths;
- a held A3 and D3 at open strings' pitches.

The old vibrato is URMP's mean (5.57 Hz, ±13.5 c) on every stopped note, grown in over 0.3 s.

**Listen for:**
- how each long note's vibrato starts (it waits, then blooms) and how it narrows into the next note;
- the held A3 and D3: open and still before, now stopped on the string below and vibrated;
- the eighths: lighter, irregular vibrato.

**What the rules are.** URMP's 11 cello parts were measured as the violin's rules were measured on
Elman (`scripts/strings/cello_vibrato_rules.py`; config/strings/cello/vibrato_rules.json):
- **Each note's swing** comes from its features. The level is 14.1 c and the rate 5.5 Hz, over 884
  notes (5.8 dB rms). The data gave no phrase-end or fast-passage effect, and URMP marks no
  dynamics.
- **The hand** comes from their 81 long vibrated notes. It sits at 0.45 of full depth for 0.25 s,
  then blooms. It narrows to 0.3 over the note's last 0.6 s.
- **Each cycle:** period sd 4.9 %, swing sd 18 %.
- **Open-pitch notes** held 0.8 s or longer, or slurred from the string below, are stopped there so
  they can vibrate (the violin's habit).

**Checked on the render** (YIN on the note's middle):

| note | sine | rules |
|---|---|---|
| D4 (2.7 s) | 14.1 c | 14.9 c |
| A3, held | 0.8 c (open) | 10.9 c |
| D3, held | 0.7 c (open) | 11.3 c |

URMP's cellists' long notes have a median of 13.6 c.
