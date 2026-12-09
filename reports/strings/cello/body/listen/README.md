# The body and its radiation, raw (session 7, second half, 2026-12-08)

The physics instead of the approved take's EQ curve (docs/strings/CELLO_PLAN.md "The body and its
radiation"). -20 LUFS, seed 7, dry:

- `_4_draw10_raw`: **the default, heard 2026-12-08: "I think that's it. sounds amazing."** The body
  fitted to two measured cellos (Wofford 2018), the radiation fitted to the Philharmonia cello (Iowa
  and URMP held out), the C's gentler attack, and the body's fine high-mode detail on draw 10 (draw 1
  had a 13-14 dB hole at 1.9-2.5 kHz that the user heard as "a little muffled"). No curve.
- `_3_approved`: the earlier reference (session 7's bowing through the fixed EQ curve), kept as the
  record of what the physics replaced. The curve is not in the code.

The superseded raws (the Iowa-fitted radiation, and draw 1) are deleted.

Regenerate: `fable_cello_onsets.py v0 --take <take> --conds defaults --wav defaults --seeds 7 --redo`
for each take, then `scripts/strings/cello_body_listen.py`.
