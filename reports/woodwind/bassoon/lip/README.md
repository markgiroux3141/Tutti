# The human lip against Grothe's artificial one (decision 12 (c), 2026-12-07)

**Result: a human lip's measured damping, put on our reed, darkens 1-4 kHz by 0-5 dB and leaves the
dynamic's tilt where it was (pp -> ff +2.1-2.4 dB at 1-1.4 kHz; TinySOL +13.3). It is not the missing
mechanism.** Nothing in the model changed; the probe sets the reed's Q per run.

## The sources

- **Grothe's lip** (thesis Sec. 3.3.3, pp. 54-55): a rigid rib (the teeth) sheathed in 3 mm of cellular
  rubber under a glycerin-filled balloon, after [70], the lip characterisation that found "a compound of
  an air balloon filled with foam and glycerin" best. One lip, at 10.75 mm from the tip (an overbite's
  lower lip), on a plastic reed (Selmer 270M).
- **Gazengel, Guimezanes, Dalmont et al., ISMA 2007** (`cache/woodwind/sources/oboe/EXPERIMENTAL_...pdf`),
  Table 1, human lip / glycerin artificial lip (small / medium / high tension):

  | | human | glycerin |
  |---|---|---|
  | mass (g) | 6.3 / 2 / 2 | 1.8 / 2.8 / 2.6 |
  | damping (N s/m) | 5.8 / 13 / 29 | 0.7 / 1.15 / 2.7 |
  | compliance (um/N) | 300 / 55 / 11 | 1400 / 434 / 163 |
  | Q with the plate | 1.61 / 1.45 / 1.55 | 5.8 / 6.3 / 4.35 |

  The glycerin lip has 5-11x too little damping and is 3-15x too soft. "The damping of the artificial lip
  is too low compared with the damping of the natural lip." On a clarinet reed the glycerin lip gives two
  modes, ~1.2 kHz (heavily damped) and ~4 kHz (the blade pinched at the lip).
- The firmest human lip on a clarinet reed: q_r 1.54, Q 0.65 (Gazengel as cited by Karkar, Vergez &
  Cochelin 2012; the clarinet's source in `clarinet.py`).
- No measurement of a human lip on a double reed was found (the oboe's search 2026-12-04; the bassoon
  player README).
- The oboe's lip work (reports/woodwind/oboe_lips/README.md): damping alone 2-3 dB; a lip mass on the blade
  freezes it or captures the pitch (one heavy reed at ~270 Hz); 1050 contact layers, none darker with the
  pitch held.

## The probe (`scripts/woodwind/bassoon_lip_probe.py` -> `probe.json`, `probe_run.txt`; 533 s)

All 60 notes (Bb1-F3 x pp/mf/ff), the reed's Q replaced:
- `q1.5`: Gazengel's human lip + plate;
- `q0.65`: the firmest human lip;
- `g_x5` / `g_x11`: the lip's share of our damping (Fig. 4's Q against the loosest lip's 10.1, taken as
  the reed's own, provisional) times Gazengel's human / glycerin ratio.

Band tilt re 50-500 Hz, ours minus TinySOL, medians (dB, 0.5-1 / 1-1.4 / 1.4-2 / 2-4 kHz):

| variant | whole | low notes median abs c | pp | mf | ff | pp->ff 1-1.4k (TinySOL +13.3) | Bb1 ff - DAGA (1-1.4 / 1.4-2 / 2-4k) |
|---|---|---|---|---|---|---|---|
| base | 44/60 | 13 | -1.2 / +13.4 / +23.7 / +24.9 | -0.6 / +8.3 / +10.5 / +16.0 | -3.7 / +5.8 / +7.9 / +12.5 | +2.4 | +6.0 / +16.2 / +17.3 |
| q1.5 | 44/60 | 16 | -1.7 / +12.4 / +22.3 / +25.8 | -1.7 / +5.8 / +10.2 / +13.7 | -3.9 / +3.9 / +8.1 / +11.1 | +2.1 | +4.7 / +14.9 / +15.6 |
| q0.65 | 41/60 | 24 | -3.0 / +12.2 / +20.4 / +24.1 | -2.8 / +3.7 / +10.1 / +14.4 | -4.0 / +5.2 / +4.4 / +9.6 | +2.3 | +4.9 / +11.4 / +14.1 |
| g_x5 | 44/60 | 14 | -1.5 / +12.6 / +22.6 / +25.7 | -2.0 / +6.7 / +10.3 / +15.4 | -3.7 / +5.8 / +8.3 / +11.4 | +2.4 | +5.2 / +15.4 / +16.2 |
| g_x11 | 42/60 | 15 | -2.3 / +12.6 / +21.3 / +24.5 | -1.0 / +2.3 / +10.0 / +12.6 | -3.1 / +5.8 / +7.2 / +9.9 | +2.3 | +4.1 / +14.3 / +15.1 |

(The medians are over the notes whole in each variant, so the sets differ by a few notes.)

- The most a human lip's damping does: 1-5 dB darker at 1-4 kHz, at the cost of whole notes (44 -> 41)
  and the low notes' pitch (median |c| 13 -> 24) at Q 0.65.
- The pp -> ff growth stays at ~2 dB. The damping is linear in the reed's motion, and our reed beats at
  every dynamic, so its corners don't change with the breath.
- As lead 3 found at pp, and the oboe's E0 / E1: the brightness isn't the reed's resonance.

## What's left of the human lip

- **Where the lips sit.** A real embouchure has two lips, the upper near the first wire and the lower
  nearer the tip (an overbite; model knowledge, Grothe's thesis p. 1779 for the overbite). Grothe's
  tables cover one lip at 7-12 mm. Video stills of players (the user's offer) would give the lips'
  places, scaled by the reed's length.
- **The reed alone** (the crow, squeak to crow): its pitch and spectrum are the lipped reed's own, with
  no tube. The players' crows (the user's offer of YouTube clips) against our reed alone under Grothe's
  lip would measure the human lip in vivo, which no paper does for a double reed.
- The lip's stiffness (3-15x the glycerin's) pinches the blade (Gazengel's 4 kHz mode). That needs a blade
  model (the oboe's `oboe_blade.py`), whose oboe version froze the blade or captured the pitch.
