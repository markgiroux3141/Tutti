# Violin bodies from a seed: one measured violin, endlessly varied

**Status (2026-12-05): planned, nothing built.** This plan came from the user's ask: give the
players in a section different violins, so the section doesn't sound like one violin with its
resonances stacked eight times. The user's idea is a spread of body parameters drawn from a seed.
If the ranges are realistic, that gives as many different violins as there are seeds. **The user
judges each variant by ear** ("does it still sound like a good violin?"). Machine checks screen the
variants first.

## Where we start

The violin body is one measured violin (VIOLIN_PLAN.md "VN2"). It is the CNSM Stoppani's bridge
admittance fitted as 67 modes. Each mode has a frequency, a Q and an effective mass at the bridge
(`config/strings/violin/bodies/stoppani_p1.json`, `body_fit.py`). The bridge hill is part of those
modes. Above 6 kHz the modes are drawn statistically per `unit`, and the radiation law is fitted to
the Stoppani's recordings (unit 53).

What varies today, and what doesn't:
- `unit` redraws the modes above 6 kHz and every mode's random radiating-area factor
  (`body.with_areas`). It does **not** move a single measured resonance below 6 kHz.
- Klimke and Levaggi are fitted too (`klimke_p1.json`, `levaggi_p1.json`). They are three real
  violins, but only three, and their radiation is still Stoppani's law (the open call in
  STRING_SECTION_PLAN.md, in the `string-section` worktree).
- The section script (`scripts/strings/violin_ensemble.py`, `string-section` worktree) gives each
  player their own seed. That seed covers intonation, vibrato, bow wander and onsets, but every
  player still plays the same body with the same unit.

## What real violins tell us

**How much the low modes differ (17 violins, bad to excellent, 3 of them old Italian).** Bissinger,
"Structural acoustics of good and bad violins", JASA 124 (2008) 1764, sec. III.A.1 (web:
http://strad3d.org/files/bissinger/JASA%202008%20Struct%20Acoust%20good%20bad%20violins.pdf):

| mode | mean +- s.d. | range | s.d. / mean |
| --- | --- | --- | --- |
| A0 (air) | 275 +- 9 Hz | 253-282 | 3.3 % |
| A1 (2nd air) | 469 +- 19 Hz | 430-494 | 4.1 % |
| CBR | 407 +- 31 Hz | 363-452 | 7.6 % |
| B1- | 475 +- 16 Hz | 439-500 | 3.4 % |
| B1+ | 541 +- 22 Hz | 511-591 | 4.1 % |

Other figures from the same paper:
- The ratio A1 / A0 is 1.71 +- 0.05.
- "No obvious quality trends for mode frequencies or total damping": a violin anywhere in these
  ranges can be a good one. This is what makes the idea feasible.
- Total damping falls as f^x with x = -0.40 (excellent) to -0.45 +- 0.05 (bad).
- The effective critical frequency is 3.9 kHz on average (3.5 kHz for the excellent violins,
  4.3 kHz for the bad).
- The bridge hill's peak is near 2.4 kHz.

**Our three measured violins** (lightest mode in `body.SIGNATURE_BANDS_HZ`'s bands; the hill is the
peak of the smoothed |Y| between 1 and 5 kHz; Q is the median over 0.8-6 kHz):

| violin | A0 | CBR band | B1- band | B1+ band | hill | median Q |
| --- | --- | --- | --- | --- | --- | --- |
| Klimke | 267 | 446 | 536 | 602 | 2590 | 45 |
| Levaggi | 273 | 438 | 528 | 599 | 2390 | 40 |
| Stoppani | 278 | 432 | 535 | 599 | 2400 | 45 |

Caution: the band names are the code's own and may not match Bissinger's labels. Our "B1-" band
peak (~530 Hz) sits near his B1+ mean, so the labels need checking (BS0). The hill spreads about 8 %
across the three, and the median Q about 12 %. Three violins are too few to give a spread, but they
are a reality check for one.

**How much is audible.** Fritz, Cross, Moore & Woodhouse, "Perceptual thresholds for detecting
modifications applied to the acoustical properties of a violin", JASA 122 (2007) 3640 (web:
https://www.lam.jussieu.fr/Membres/Fritz/HomePage/PostDoc/Fritzetal_JASA07.pdf). These figures come
from search summaries and must be checked in the PDF (BS0):
- **Frequency:** about 1 % when all modes shift together (0.3 % for the best listener); 3-5 % for
  one mode; 1-3 % for the first three Dünnwald bands, and the 4th band's shifts were not detected.
- **Amplitude:** 3-5 dB for one mode, 1-3 dB for a band.

So the real spread between violins (3-8 % s.d. per mode) is several times the threshold. Variants
drawn at the real spread will be audibly different violins, which is what a section needs. Whether
they still sound *good* is the ear's question.

## The design: what a seed changes

A variant is the Stoppani's modes, changed as real violins differ. The changes are grouped by the
cause behind them, so each draw is a physical difference, not noise on a filter:

1. **The air (A0, A1):** cavity volume and f-hole size. A0 shifts by its own draw (3.3 % s.d.,
   Bissinger), and the A1 mode in the fit moves with A0 within the ratio's 0.05 s.d.
2. **The corpus's low modes (CBR, B1-, B1+):** plate thickness, arching, bass bar and soundpost.
   Each mode gets its own draw at Bissinger's s.d., plus a shared corpus factor (see 3). His
   per-mode correlations aren't published, so independent draws are provisional.
3. **The wood (all corpus modes, 800 Hz-6 kHz):** stiffness and density, f ~ sqrt(E / rho) times
   thickness. One shared frequency factor moves every corpus mode. On top of it, each mode gets a
   jitter that grows with frequency, from a few percent near 1 kHz to about one local mode spacing
   by 2-3 kHz. Above about 1 kHz real violins' modes are individual, which is why Woodhouse &
   Langley treat them statistically. The size of both is provisional, calibrated in BS2 so that a
   variant differs from the Stoppani in third-octave bands about as much as the Klimke and the
   Levaggi do.
4. **The bridge (the hill's modes, about 2-3.2 kHz):** the bridge's cut and mass. The modes forming
   the hill share one frequency factor, sized so the hill moves within the three violins' range
   (provisional: no published spread across violins has been found yet, BS0).
5. **The damping (wood, varnish, joints):** one Q factor for all modes plus a small per-mode
   scatter, sized from the three violins' Q spread (provisional). The Fritz et al. damping paper is
   the source to get (BS0).
6. **The radiation:** the seed also picks a `unit`. It only picks among units whose radiation came
   close to the recordings in `violin_radiation_fit.py` (BS0 checks whether the fit keeps every
   unit's score).

A mode's effective mass stays as measured. A stiffness change at fixed modal mass leaves it, so the
level at each peak changes only through Q. Every draw is clipped to the published range (for the
table above, Bissinger's min and max).

**Strength.** One scalar `spread` multiplies every s.d.: 0 gives the Stoppani exactly, and 1 gives
real violins' spread. The ear ladder (BS3) sets the default.

**Code** (sketch):
- `body_fit.vary(modes, seed, spread) -> modes`, seeded per item through
  `tutti.core.common.rng(seed, "violin body <cause>")` (the Hard rules).
- `violin.body(unit=None, violin="default", variant=None, spread=1.0)`.
- `violin.simulate(..., body_seed=)`.
- Each draw's factors are logged in the take's JSON, so a bad violin can be traced to its cause.

The violin code is outside every render cache key, so nothing is re-fitted. The mode count doesn't
change, so a take costs what it does now.

## Steps

- **BS0, sources (an hour, cheap):**
  - Check Fritz et al. 2007's thresholds in the PDF.
  - Look for a spread of the bridge hill across violins: Jansson's bridge-hill papers;
    Woodhouse, Acta Acustica 91 (2005); Malvermi et al., arXiv 2103.14895 (7 Cremonese violins,
    read: no numeric spread).
  - Look for a spread of modal damping across violins: Fritz et al., "Perceptual studies of violin
    body damping and vibrato", hal-00468019. HAL refuses automated fetches, so the user fetches it.
  - Check the CNSM paper (arXiv 2605.18305) for its own comparison of the three violins.
  - Match our signature-band peaks to Bissinger's names.
  - Find whether the radiation fit kept every unit's distance to the recordings.
- **BS1, the generator:** `vary` and its plumbing. Tests (`tests/strings/test_violin_body.py`):
  - spread 0 gives the base bit for bit;
  - a seed gives the same body every time;
  - 1000 draws have the configured s.d. and stay inside the clip ranges;
  - every mode keeps a positive mass and Q.
- **BS2, the machine screen:** for 32 seeds at spread 1:
  - plot each admittance over the three measured ones (`reports/strings/violin/body_spread/`);
  - check that the third-octave distance from the Stoppani falls in the range of the
    Klimke-Stoppani and Levaggi-Stoppani distances (this calibrates item 3's jitter);
  - check that the radiated scale's spectrum stays within the recordings' scatter
    (`body_fit.modal_radiativity`, closed form, no render);
  - render one held note per string and check, with the violin's own analysis, that the
    Helmholtz share and settle times are unchanged. The body feeds back on the bow, so a body that
    breaks the playing is rejected here.
- **BS3, the ear ladder (the user):** one invented phrase that shows off the body, the same player
  seed for every take, changing only the body:
  - the phrase: a slow G major scale G3-G6 with vibrato, then a short legato phrase across the
    strings, about 15 s;
  - 8 seeds at spread 1, 3 seeds each at spread 0.5 / 1.5 / 2, and the three measured violins as
    anchors (the Stoppani among them unlabelled);
  - blind file names, with the key in a separate file; every take at -20 LUFS;
  - the user marks each one good / odd / not a violin, with a word on what's off;
  - cost: about 20 takes x 15 s x ~15x real time = ~75 core-minutes, about 6 minutes on 15 idle
    cores.
  - The default spread becomes the largest at which every seed stays "good". If a seed fails, its
    logged factors point to the cause, and that cause's range is narrowed, not hand-tuned on that
    seed.
- **BS4, the section:** `violin_ensemble.py` gives each player a body seed derived from their
  player seed. The test is the Air's violin I at 8 players, rendered twice from the same player
  seeds: same body versus varied bodies, loudness-matched, judged by the user. Render on an idle
  machine (8 takes of 152 s at 13-16x is about 5.5 hours of CPU, about 40 minutes on 8 cores).
- **BS5 (later, the user's call):**
  - other bases: Klimke and Levaggi as starting points, once their radiation is refitted;
  - the strings per player (brand, age);
  - Weinreich's directional tone colour (VIOLIN_PLAN.md L3). It differs per variant automatically
    if its patterns are drawn per unit.

## Open calls for the user

- Spread around the Stoppani only (its radiation is fitted), or around all three violins once
  their radiation laws are refitted. Suggested: the Stoppani first.
- Whether a variant may move beyond Bissinger's min and max (his 17 violins aren't every good
  violin), if the ear says it's still good.
