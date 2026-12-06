# The 1-2 mm end from string 28 down; the harmonic differences left (2026-12-06)

After tone2's listening you asked for two things:
- set the 1-2 mm fingertip end only from string 28 down;
- find any harmonic differences from the real recordings that aren't accounted for yet, and say
  how to resolve them.

The first is built and re-measured. The second found three patterns. Two are new, and the third
puts several open items into one picture. Everything is measured against TU Berlin (anechoic,
mic 2), RWC and VCSL. The listening sets are at −28 LUFS.

## Built: the end from string 28 down

- **The change:** `finger.TIP_LOW_FROM = 28` and `TIP_LOW_GRIP_POINTS`: p 1 / mf 1.5 / f 2 mm.
  It still grows with the press, so string 30 stays as close as it can to Chadefaux's kinetic
  share. Strings 14-27 keep 3 / 4 / 5 mm.
- **Re-measured:** the 141 reference notes were re-rendered and re-measured (`step0.json`, the
  atlas, `partials.json`).
  - The treble renders differ from tone2's only below −110 dB and at the loud window's end,
    where tone2's had the click. Nothing else moved there.
- **Chadefaux:** string 30 at his position reads p 0.379 / mf 0.379 / f 0.352 against his
  bound of < 0.375. `test_kinetic_share_within_chadefaux` is a strict xfail with these numbers.
  - p would need ≤ 0.8 mm and mf ≤ 1.2 mm. The old 3 / 4 / 5 mm gave 0.51 / 0.48 / 0.40.

What it did to the onset spectrum: partial n re the strongest, the model minus the references'
median (dB). The count in brackets is strings above every reference / below every reference.

| | partial 6 | 7 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|
| low middle f, tone2 (3-5 mm) | −9.1 | −10.4 | −17.2 | −5.8 | −9.8 | −14.0 |
| low middle f, now (2 mm) | −3.8 | −4.1 | −6.7 | **+3.9** (2/2) | −1.7 | −23.8 |
| low middle p, now (1 mm) | −5.4 | −6.5 | +1.6 | **+9.2** (3/2) | −13.8 | −11.4 |
| wound f, tone2 | +2.2 | −9.5 | −3.0 | +2.8 | −1.6 | −1.8 |
| wound f, now (2 mm) | +4.0 | −8.2 | −0.0 | +4.7 (5/0) | +2.4 | +3.0 |
| wound p, tone2 | −2.3 | −18.1 | −6.7 | +4.2 | −6.8 | −0.4 |
| wound p, now (1 mm) | +0.8 | −11.5 | −1.3 | **+12.7** (7/0) | +2.2 | **+9.4** (7/1) |

- **At f** the 2 mm end moved the low middle's partials 6-11 from below the references toward
  their median. Partial 10 overshoots: at 0.25 it sits on an antinode.
- **At p** the 1 mm end made the wound strings brighter than at f. Their partials 8-12 are
  9-13 dB over the references' median, above every reference on 7 strings. Real p notes are
  darker than f, so this is backwards.
- **A 2 mm end at p** (`probes/tip_p.json`) takes partials 6-12 down 3-9 dB on strings 30-36
  and 1-5 dB on 38-44. Some of the overshoot predates the tip: A#2 p's partial 10 was −25.5 dB
  in tone2, now −13.4, −20.9 at 2 mm, against the references' −54 to −30.

**Set 1** (`listen/1_p_end_*`), C#3 / A#2 / D#2 / B1 / E1 at p: now (1 mm), 2 mm, TU Berlin pp,
RWC P.

## The harmonic differences left

The tools:
- `scripts/strings/harp_partials_compare.py`: per register and partial (n ≤ 12), the onset
  level, the 0.5-1 s level, the decay and B, the model against the three harps;
- `scripts/strings/harp_partials_probe.py`: one note's variants partial by partial against the
  same string's references.

Before it, an aside on the decays. The atlas's single decay fit reads string 3's partial 1 at
2.75 /s, while its coupled modes decay at 4.3-4.9 /s. The fit blends a two-slope envelope, so
for the decays below I read the slices' level drops as well as the fit. The direction is the
same either way.

### 1. Fixed comb nulls: the plucking position (new)

Every fixed position gives a whole register the same null:

| register (position) | the partial nulled | below every reference |
|---|---|---|
| top 00-2 (0.33) | 3: −10 dB at f, −24 dB at p | 5-7 strings |
| upper-middle 14-20 (0.47) | 2: −13 / −14 dB in the 0.5-1 s slice | 5 strings |
| low middle 28-33 (0.25) | 4 and 8: −20 to −35 dB | 4-5 strings |
| wound 34-45 (0.43) | 7: −8 to −12 dB onset, −15 to −20 dB late | 7-11 strings |

The real harps' combs move from note to note:
- low middle: TU Berlin's middle half spans 0.19-0.34, RWC's 0.22-0.26;
- wound: TU Berlin's spans 0.29-0.47, RWC's 0.43-0.44;
- the model's spread is ±0.003.

Their medians are 0.18-0.24 on the low middle (TU 0.239, RWC 0.224, VCSL 0.179) and 0.41-0.45
on the wound strings (`reference/spectra.json`, `beta`).

What the probes say (`probes/pos_low.json`, `pos_wound.json`, `pos_um.json`):
- **Every fixed position trades one null for another:**
  - 0.22 lifts C#3 / A#2's partials 4 and 8 by 10-20 dB, but nulls 9;
  - 0.28 lifts 4 and 8, but nulls 7;
  - on the wound strings 0.40 nulls 5 and 10, and 0.45 keeps 7 low;
  - on B4, 0.40 brings partials 2 and 4 into the references' range, but nulls 5.
- **A scatter fills them.** A pluck at 0.25 ± 0.02 leaves partial 4 at −12 dB re its maximum
  instead of −∞. That's the depth the references show.
- **The wound strings' real mismatch isn't the comb:** partials 4-6 are 10-14 dB too strong
  relative to the rest at any position.

**How to resolve it:** a per-pluck scatter of the plucking position around each register's
point, drawn through `tutti.core.common.rng(seed, f"harp position {label} {pluck}")`.
- The size would be provisional: about RWC's spread, ±0.03 of L, which is 1-3 cm of the hand on
  these strings.
- It is one parameter. It changes no register's mean, so your 0.47 and 0.25 stay.

**Set 2** (`listen/2_position_*`), C#3 / A#2 at f and p: 0.25 (now), 0.22, 0.28, TU Berlin, RWC.
It lets you hear what moving a null does.

### 2. The decays' frequency slope (new as a picture: it joins calls 2 and 4)

The decay error against the partial's frequency, all strings: log2 of the model's rate over the
references' median, by octave. Negative means the model rings longer.

| f | 62- | 125- | 250- | 500- | 1k- | 2k- | 4k-8k Hz |
|---|---|---|---|---|---|---|---|
| nylon (00-6) | | | | | −0.2 | −0.6 | −1.2 |
| gut (7-33) | +0.2 | +0.8 | +0.6 | 0.0 | −0.5 | −0.7 | −0.8 |
| wound (34-45) | −0.7 | −0.6 | −0.7 | −1.3 | | | |

p reads the same (gut +0.6 → −0.7, nylon −0.6 → −0.9, wound −0.6 → −1.1).

The model's loss law has too little slope across frequency:
- **Below 500 Hz on gut, it loses too fast.** This is tone2's call 4: W&LA's (d + 0.2) on the
  thick strings.
- **Above 1 kHz on every material, it rings too long.**
  - In the top register, partials 1-3 fall 3 dB from the first 50 ms to the 50-200 ms slice.
    The references fall 6-11 dB.
  - The upper and upper-middle registers ring about 1.2-1.6x too long over the first half
    second.
  - Two of the references are rooms, which only lengthen their tails, so the real gap is if
    anything larger.

Which lever fits which band (`probes/air_treble.json`; scratch numbers from the strings'
modal law):
- **Not the air law in the treble.** The Stokes law makes it ring longer (string 3's partial 1
  goes from 0.85x to 0.62x the references' rate). Dropping (d + 0.2) helps only a little: the
  factor is below 1 on thin strings.
- **The wound strings: their eta_E.** Its 0.002 is a guess with no source. 3-10x covers
  0.5-2 kHz. That is tone2's call 2 (`wound_eta_x10`, eta_E 0.02, in W&LA 2019's polymer range
  0.02-0.04; tone2 set 2).
- **The low-middle gut:** eta_E would need 1.7-2.5x Woodhouse's 0.04. That's outside the source.
- **The treble and upper strings: not eta_E.** Bending is 1-8% of their loss at 1-2 kHz, so
  even 9-68x wouldn't do it.
  - What's left is the body. At string 3's in-plane fundamental the coupled modes take only
    +0.66 /s from it, 16% over the string's own loss.
  - This is the same shortfall call 4 (c) runs into in the middle band ("the body takes too
    little").

**How to resolve it:** one fit, not three patches, inside the papers' ranges ("replicate, then
relax"). It is step D (the body's refit, which call 4 (c) needs anyway) with a second target:
- the free levers: the air law's form (call 4), the wound strings' eta_E (call 2), and the
  body's loss above ~1 kHz (HP2's levers: the board's extra loss, the rib, the board's
  thickness);
- the targets: Le Carrou's in-plane decays (string 31: 0.54-0.68 /s), and the slices' drops by
  octave above (the early 0-0.2 s drop, not the single fit).

### 3. What's left is known

- **The treble release's brightness.** Upper / upper-middle partials 9-12 are 6-23 dB over the
  references at f. The upper register at p is 18-22 dB over on partials 6, 9 and 10.
- **The upper-middle at p is too pure:** partials 2-12 are 5-20 dB under.
- **The middle at f:** partials 6-7 are +7 to +8 dB.
- **The low middle's partial 1:** +5 dB at the onset, +12 dB late. That's the body's T1 / A0
  (step D).
- **The onset's ~6 ms build-up.** The real notes are at full size in their first half-cycle
  (`docs/strings/HARP_TONE3_HANDOFF.md`).

## Your calls

1. **The end at p from string 28 down** (set 1): keep p 1 mm, or make it 2 mm at every
   dynamic. 2 mm takes 3-9 dB off the wound / low-middle p overshoot. It moves string 30's
   kinetic share further past Chadefaux's bound (p needs ≤ 1.2 mm). My pick: 2 mm, if set 1
   sounds closer to TU Berlin / RWC. The kinetic share is one study's bound on one string, and
   the brightness sits against three harps.
2. **The plucking position's scatter** (set 2 shows a moved null; the scatter itself isn't
   rendered yet):
   - (a) keep the fixed points;
   - (b) a per-pluck scatter of ±0.03 L around them, seeded;
   - (c) move the low middle to 0.22 or 0.28.

   My pick: (b). It is the only one that fills the nulls without making new ones, and it keeps
   your points.
3. **The decays' slope:** answer tone2's calls 2 (the wound eta_E, set 2 there) and 4 (the air
   law, set 3 there). Then step D is the next session, with the treble's early drops as a second
   target. Nothing to build before that.

## Reproduce

```sh
PY="D:/Claude Code Projects/Tutti Physics Based Instruments/.venv/Scripts/python.exe"
export PYTHONPATH="D:/Claude Code Projects/Tutti-pedal-harp" OPENBLAS_NUM_THREADS=2
"$PY" scripts/strings/harp_reference_render.py <labels>           # 4 shards, ~25 min
"$PY" scripts/strings/harp_reference_atlas.py model; "$PY" scripts/strings/harp_reference_spectra.py
"$PY" scripts/strings/harp_timbre.py; "$PY" scripts/strings/harp_tone_table.py    # -> tone3/step0.json
"$PY" scripts/strings/harp_partials_compare.py                                     # -> tone3/partials.json
"$PY" scripts/strings/harp_tone_probe.py render pos_0.22 30:f 32:f 30:p 32:p      # and the others
"$PY" scripts/strings/harp_partials_probe.py pos_low model,pos_0.22,pos_0.28 30:f 32:f 30:p 32:p
"$PY" scripts/strings/harp_tone_probe.py listen 1_p_end model,tip_2mm 30:p 32:p 36:p 38:p 42:p
```
