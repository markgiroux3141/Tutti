# The cellist's bowing (session 7, 2026-12-07)

The cello's new defaults (docs/strings/CELLO_PLAN.md "The cellist's bowing"): the bow not slowed
at slurred crossings, 72 mm from the bridge at mf, W18's small lean at mf (G 1.4, D 1.2, A 1.1 N),
more lean at pp, a little at ff, the rosin's grain x 0.25. The approved take was
`reports/strings/cello/fable/bach_fullspeed_6_default_body_low_rosin.wav`.

Each phrase twice, -20 LUFS, seed 7, dry:

- `_1_raw`: the instrument as it is now.
- `_2_curve`: through the fixed third-octave curve every Fable Bach file was heard through
  (a preview of the radiation's refit, option B, not yet in the instrument). Compare
  `bach_2_curve` with `bach_fullspeed_6`: they should sound alike (the same bowing; the tuning was
  re-run since, the lean changed at pp / ff only).

| file | what to listen for | measured (pitch after the start; Helmholtz after) |
|---|---|---|
| `bach_*` | the approved bowing as the default | +12.3 c median; 48 % |
| `scale_c_*` | the C string's notes at the bottom (the lean gives the open C 1.3-1.6 N, it had 5.3) | +5.4 c; 66 % |
| `legato_tenor_*` | slurred notes on the D and A | +2.1 c; 90 % |
| `open_strings_*` | the first note (the open C: 0.8 s to settle by the slip measure, which has misled before) | +1.2 c; 75 % |
| `swell_g2_*` | the open G pp -> ff -> pp; the first note (vel 0.15) lands on the octave in every bowing tried | -0.7 c; 57 % |

The questions: does the Bach match what you approved; is the C slow to speak; does the raw
version's balance make the curve (option B) the next thing to do.

Regenerate: `fable_cello_onsets.py v0 --take <take> --conds defaults --wav defaults --seeds 7` for
each take, then `scripts/strings/cello_bowing_listen.py`.
