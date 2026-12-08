# The body and its radiation, raw (session 7, second half, 2026-12-08)

The physics instead of the approved take's EQ curve (docs/strings/CELLO_PLAN.md "The body and its
radiation"). No curve on 1, 2 or 4. -20 LUFS, seed 7, dry:

- `_1_before_raw`: session 7's bowing commit (2cc3f03), the radiation fitted to Iowa: the
  "considerably rougher" version.
- `_2_after_raw`: 84716fc: the body fitted to two measured cellos, the radiation fitted to the
  Philharmonia cello, the C's gentler attack. Heard: "a lot better ... a little muffled like we're
  missing some top end".
- `_3_approved`: the reference you approved (the before take through the fixed curve).
- `_4_draw10_raw`: now. The muffle traced to a hole in the body's radiation at 1.9-2.5 kHz (13-14 dB,
  neighbouring high modes cancelling in the random draw of the body's fine detail): another draw
  (10 of 12 screened, the best match to Philharmonia and to URMP, held out), retuned, the radiation
  refitted. Against 3: 2-2.5 kHz -2 to -5 dB (2 was -8 to -10).

The question: is 4 less muffled than 2? If it still sounds dull, the next lever is the low mids:
4 carries ~10 dB more at 150-400 Hz than 3. That matches Philharmonia (the fit's target) but not
Iowa (whose balance the approved curve carried).

Regenerate: `fable_cello_onsets.py v0 --take <take> --conds defaults --wav defaults --seeds 7 --redo`
for each take, then `scripts/strings/cello_body_listen.py` (2 is kept as written when current).
