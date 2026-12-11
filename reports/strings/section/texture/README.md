# The section's texture: four violins stacked sound nasal (2026-12-10/11)

The user, on `../telemann201_adagio/telemann_4parts.wav`: "a weird nasally unpleasant texture",
the scratch doesn't smooth out and resonances build up. `scripts/strings/section_texture.py`
works on audio already on disk (no rendering): `reference` ~2.5 min, `remix` ~30 s, one core.

## The spectrum check (`reference`: reference.json, reference.png)

The metric: the long-term spectrum's 0.8-1.7 kHz band over its 2-4 kHz band (the "hump"), each file
energy-normalized.

| group | n | pooled | median | range |
| --- | --- | --- | --- | --- |
| ours: Telemann takes | 4 | +8.9 | +9.0 | 8.0..9.8 |
| ours: solo renders (Air, Canzonetta, theme) | 3 | +7.9 | +7.9 | 7.1..8.7 |
| URMP violin stems (pieces) | 21 | +7.0 | +9.8 | -2.3..11.6 |
| URMP violins summed dry, per piece | 10 | +7.0 | +7.5 | 1.9..10.6 |
| CNSM Klimke / Levaggi / Stoppani (real players, scales) | 95 / 51 / 90 | +7.4 / +6.9 / +5.7 | | |
| Iowa MIS mf / ff (scales) | 12 / 11 | +3.3 / +1.8 | | |
| Philharmonia mf / f (single notes) | 145 / 179 | +3.1 / +1.9 | | |

A first look (Iowa and Philharmonia only) said our hump was ~6 dB over real violins. That was the
note content: chromatic scales and single notes weigh the top register evenly, while pieces don't.
Against real violins playing pieces (URMP), and against real players on the violin we model (CNSM
Stoppani), ours is 2-3 dB over, inside the real spread. From 400 Hz to 6 kHz our takes follow
the real Stoppani within ~3 dB, except a 4-5 dB plateau at 1.3-1.7 kHz (the plot). **The long-term
spectrum doesn't explain the stack's nasality.** What it doesn't see: four players through one
body share every resonance's exact frequency (a 1/6-octave spectrum averages them away), and the
mix is mono, dry and at 1 m.

## The remixes (`remix`: remix.json), all at -20 LUFS, the plate

- `mono`: the original mix again (it matches it to 3e-8 of peak);
- `mono_match`: **diagnostic, not a fix**: the EQ putting our takes' pooled spectrum on URMP's
  violins' (0.6-5 kHz, half-octave smoothed): +3..+5 dB at 0.75-0.95 kHz and 2.1-2.4 kHz, -3 dB
  at 1.3-1.7 kHz, -5 dB at 3.8-4.2 kHz;
- `mono_cut`: that EQ's cuts only (1.3-1.7 kHz and 3.4-4.8 kHz);
- `seated`: stereo, the four players on an arc (4 m, I-IV at -40 / -13 / +13 / +40 deg;
  provisional) through an ORTF pair, the plate per channel; L / R correlation 0.31;
- `seated_match`: the two together.

What each answer means: if `mono_match` or `mono_cut` fixes the nasality, it's the violin's tone
(sourced options before any model change). If `seated` helps most, it's the presentation (the room
and the seating are the section layer's work). If neither helps, it's the shared body's fine
structure (the body pool: VIOLIN_BODY_SPREAD_PLAN.md) or the players' sameness.
