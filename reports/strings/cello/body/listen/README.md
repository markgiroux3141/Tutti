# The body and its radiation, raw (session 7, second half, 2026-12-08)

The physics instead of the approved take's EQ curve (docs/strings/CELLO_PLAN.md "The body and its
radiation"). No curve on 1 or 2. Each phrase three times, -20 LUFS, seed 7, dry:

- `_1_before_raw`: session 7's bowing commit (2cc3f03): the body from the sources' peaks, the radiation
  fitted to Iowa. This is the "considerably rougher" raw version.
- `_2_after_raw`: now. The body fitted to two measured cellos (Wofford 2018), the radiation's top and
  A0's level fitted to the Philharmonia cello (Iowa and URMP held out, Iowa found bright at 1.5-3 kHz),
  the C string's gentler attack (the open C was slow to speak).
- `_3_approved`: the reference you approved: the before take through the fixed curve.

| file | what to listen for |
|---|---|
| `bach_*` | the balance: does 2 sound like a cello without a curve; is it closer to 3 than 1 is |
| `scale_c_*` | the C string's notes at the bottom: boom or thin |
| `legato_tenor_*` | the D and A: the upper register's air (2 has more above 3 kHz than 3, less at 2-2.5 kHz) |
| `open_strings_*` | the first note, the open C: it settled in 0.4 s before, 0.12 s now |
| `swell_g2_*` | the open G pp -> ff -> pp |

Known, measured, not yet fixed: 2 is 4-8 dB short at 2-2.5 kHz against all three recordings (the
bridge's second mode, next); pp's open C from rest is still slow.

The questions: is 2 better than 1; how far from 3 is it, and where (dull, boomy, nasal, harsh).

Regenerate: `fable_cello_onsets.py v0 --take <take> --conds defaults --wav defaults --seeds 7 --redo`
for each take, then `scripts/strings/cello_body_listen.py`.
