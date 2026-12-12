# Violin ensembles: several parts, and sections playing one part

**2026-12-10/11, the user on `telemann_4parts`: "nasally", the scratch doesn't smooth out,
resonances build up.** Diagnostics, no rendering: `scripts/strings/section_texture.py`,
reports/strings/section/texture/README.md. Our long-term spectrum's 0.8-1.7 kHz hump over 2-4 kHz
is +8.9 dB, real violins playing pieces +5.7..+7.4 (URMP, CNSM's real players on our three
violins): 2-3 dB over, inside the real spread, so the average tone doesn't explain it. Remixes of
the existing takes await the ear: a diagnostic EQ toward URMP (`mono_match`, `mono_cut`), the
players seated in stereo (`seated`, `seated_match`). The user's direction for later (2026-12-10):
a pool of generated bodies (VIOLIN_BODY_SPREAD_PLAN.md), the soloist on the main violin, the
section players each drawing their own.

**Status (2026-12-05): first takes rendered, awaiting the user's ear.** In
`reports/strings/section/` (listen to the `*_plate_lufs20.wav`: -20 LUFS, the plate): Telemann TWV
40:201's Adagio, four parts one player each (`telemann_4parts`; every note Helmholtz); the Air's
violin I at 1 / 4 / 8 players (`air_{1,4,8}players`; 94-97 % Helmholtz per player, as the solo
take); Winter bars 1-11, the solo over 4-player violin I / II sections (`winter_sections`) and with
the viola line on 4 violins (`winter_sections_va`). Onsets spread 22-39 ms median between players
(the provisional 20 ms scatter); `screen.json` per piece. All on the Stoppani body.

 `scripts/strings/violin_ensemble.py` (`take` / `mix` /
`screen` / `clock`; pieces `telemann201_adagio`, `air_violin1`, `winter_opening`). **Measured cost:
a take is ~13-16x real time** (46 s of audio in 611-752 s wall, one core each, 15 of 16 cores busy;
VIOLIN_PLAN.md's "~5x" is out of date). A first try beside other sessions' jobs at BelowNormal
priority got ~4 % of a core and was killed: render only on an idle machine.

**A port bug found and fixed here:** `violin_articulations._vn_defaults` still read
`varimu/violin/violin.py` (VST Experiments' path), so every take's analysis step (`play` ->
`_motion`) crashed after its render. It now reads `tutti/strings/violin/violin.py`. The same bug
is on `main` until this branch merges. `violin_radiation_fit.py` line 202 globs the same old path
for its cache key (finds nothing, no crash): fix it when that script is next run.

To run (from the worktree; until it has its own venv, main's `.venv` with the worktree first on
`sys.path`, `OPENBLAS_NUM_THREADS=1`, one process per take):

    python scripts/strings/violin_ensemble.py take telemann201_adagio --part I --player 0
    (the same for --part II, III, IV: four processes at once)
    python scripts/strings/violin_ensemble.py mix telemann201_adagio --players 1

Time the first take (S0), then estimate S2's 8-player Air from it before starting.

The goal is to hear the violin model in ensemble. First several different parts, one player each.
Then sections, 4 or 8 players on one part, the way a string orchestra's violins play. Only the
violin exists: viola, cello and bass are planned ([BOWED_STRINGS_PLAN.md](BOWED_STRINGS_PLAN.md)).
So the first pieces are ones whose texture is complete, or nearly complete, with violins alone.
The room and recording chain are still in VST Experiments. Until they're ported, every take here
is dry, and the user accepts that: the polished demo comes with the room.

## The scores (cached, ignored)

Everything is from the Mutopia Project (LilyPond source, its MIDI, PDFs, the piece page with its
licence). The new pieces are in `cache/strings/section/sources/<piece>/` in the main checkout. The
Air and Winter were already in `cache/strings/violin/sources/` from the violin sessions. Each part's
range was read from the edition's MIDI. None goes below the violin's G3 except the cello / continuo
lines.

| Piece | Mutopia | Licence | Parts (range) | Length at the MIDI's tempo | What it tests |
|---|---|---|---|---|---|
| Telemann, Concerto in D, 4 violins, TWV 40:202 | [2118](https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=2118) | CC BY-SA 4.0 | 4 violins, nothing else (A3-D6) | I Grave 32 s (16 notes a part), II 69 s, III 87 s, IV 111 s | complete with violins alone: four players, blend, tuning in held chords |
| Telemann, Concerto in G, 4 violins, TWV 40:201 | [2117](https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=2117) | CC BY-SA 4.0 | 4 violins (G3-E6) | I 143 s, II 99 s (a few chords), III Adagio 45 s (15-22 notes a part), IV 119 s | the same, a second piece |
| Telemann, Sonata in C, 4 violins, TWV 40:203 | [2115](https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=2115) | CC BY-SA 4.0 | 4 violins (G3-E6) | I 56 s, II 86 s, III 123 s, IV 122 s | the same, faster passagework |
| Bach, Air, BWV 1068 | 242 | CC BY-SA 3.0 | violin I (A4-C6), violin II (B3-A5), viola (A3-B4: inside the violin's range), continuo | 152 s (76 beats at 30) | violin I as a section, 1 vs 4 vs 8, on a line already rendered solo (`scripts/strings/violin_air.py`) |
| Vivaldi, Winter, Op. 8 No. 4, I | VivaldiA/O8/winter | CC BY-SA 3.0 | solo, violin I (G4-C6), violin II (D#4-A#5), viola (A#3-D5: inside the violin's range), cello | bars 1-11 ~30 s at the script's 88 | sections in repeated eighths (attack sync), the solo over them (`scripts/strings/violin_vivaldi.py` already reads `winter-score.mid`) |
| Pachelbel, Canon per 3 violini e basso | [2047](https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=2047) | CC BY 4.0 | 3 violins (G3-D6), cello (D2-D3) | 245 s (225 beats at 55) | three violin parts in canon, each could be a section; the bass is missing |
| Mozart, Eine kleine Nachtmusik, KV 525 | [2230](https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=2230) | Public domain | violin I (G3-E6), violin II (G3-D6), viola, cello | I 249 s (opening bars in unison) | unison: the hardest test of a section's chorus |
| Bach, Concerto for 2 violins, BWV 1043 | [3](https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=3) | Public domain | 2 solo violins (G3-E6), violins I / II, viola, continuo | I 211 s, II Largo 369 s, III 251 s (86 solo double stops) | two distinct soloists trading lines, ripieno violins as sections |
| Tchaikovsky, Serenade for Strings, Op. 48 | not on Mutopia (IMSLP) | — | full strings, much divisi | — | **after viola / cello / bass exist**: the intro's weight is in the low strings |

How each file maps to a movement is read from the tempos and lengths, not checked against the
PDFs yet. In Telemann's three pieces, `*_score.mid` looks like movement I and `-1`, `-2`, `-3`
like II-IV. Check against the score PDF before using. The MIDI tempos are the typesetters'
(provisional), and the editions print few dynamics.

Not used: Telemann's canonic sonatas for two violins (not on Mutopia; the four-violin pieces above
are better anyway), Bartók's 44 Duos and Barber's Adagio (likely still under US copyright).

## Stages

- **S0, the cost.** Render one Air take (`violin_air.py`, the defaults) alone on an idle machine,
  timed, and note its CPU s per audio s. The only figure on record is "~5x slower than real time
  in Python" (VIOLIN_PLAN.md "Speed"). That figure is early: the engine has grown since (thermal
  friction, the full bow, the fingering's first pass). Estimate every later stage from S0's rate
  before calling it quick.
- **S1, four parts, one player each:** TWV 40:202's Grave (32 s), then TWV 40:201's Adagio
  (45 s). Both are short, with long notes, so tuning between players and the blend are exposed.
  Then one fast movement (40:203 I or 40:202 II) for passagework against passagework.
- **S2, one part as a section:** the Air's violin I at 1 / 4 / 8 players, loudness-matched. Then
  violin I + violin II (+ the viola line on a violin, if the user wants it) as sections.
- **S3, Winter bars 1-11:** violin I and II sections (+ viola on a violin, the user's call) under
  the solo, whose trills are already rendered.
- **S4, repertoire:** Pachelbel's three parts as sections, KV 525's opening in unison, BWV 1043's
  Largo (two soloists + ripieno).
- **S5, the Tchaikovsky intro**, once the lower strings exist.

## The ensemble layer (to build; nothing exists)

Each take today is one violin from one `score.Piece` (`violin_meditation.play`). An ensemble needs:

1. **One clock for every part.** The timing rules are computed from a part's own notes (the
   phrase arch, slurred runs, melodic charge), so two parts timed separately drift apart. Compute
   the timing once (the lead part, or the merged parts' onsets) as a tempo map, and map every part
   through it. Each player then gets only a small random part of their own (`timing_rules`'s noise
   with the player's seed).
2. **A player's identity:** their own seed (`rng(seed, name)` per item, the player in the name);
   their own body. All three CNSM violins are already fitted (`config/strings/violin/bodies/
   klimke_p1.json`, `levaggi_p1.json`, `stoppani_p1.json`; `violin.BODY_VIOLIN`). But the
   radiation law is fitted only on Stoppani (`config/strings/violin/radiation/stoppani.json`).
   Either reuse it for all three (provisional) or refit per body (a run of
   `violin_radiation_fit.py` each). The user's call.
3. **A section player, not a soloist:** no expressive slides (`--slides none`, Elman's are a
   soloist's), a narrower vibrato, the same bowing for everyone (the bowing plan is deterministic
   from the score, so it already is). The section's vibrato depth needs a source; until then it's
   provisional.
4. **The spread between players** in onset and intonation, sourced. Leads (provisional: model
   knowledge, to verify): Rasch, "Synchronization in performed ensemble music", Acustica 43 (1979),
   ensemble asynchrony of some tens of ms; Ternström's unison-choir pitch-scatter studies. Real
   data in reach: the full URMP set (`VST Experiments/real instrument samples/DataDryad/`, 12 GB,
   local) has violin parts of duets and quartets. Its parts were recorded separately to a guide,
   so they give per-player intonation and vibrato, not ensemble timing.
5. **The mix, dry:** each player's take at the fixed playback level (0 dBFS = 2 Pa at 1 m, each),
   summed with a provisional stage layout (a pan and a seat-distance delay per desk). A section is
   louder than a soloist; keep that in the takes. The listening copies go to -20 LUFS for every
   comparison.

## Why stacked violins sound nasal, and what a section player needs (2026-12-10/11)

The user: four violins stacked (`telemann_4parts`) give "a weird nasally unpleasant texture", the
scratch doesn't smooth out, resonances build up. The diagnostics
(`scripts/strings/section_texture.py`, reports/strings/section/texture/README.md, no rendering)
and the reasoning behind the ideas below:

- **The average tone is near real.** The long-term spectrum's 0.8-1.7 kHz over 2-4 kHz is +8.9 dB
  on our takes, +5.7..+7.4 on real players playing our three measured violins (CNSM) and +7.0 on
  URMP's 21 violin stems (pieces; spread -2..+12). From 400 Hz to 6 kHz ours follows the real
  Stoppani within ~3 dB, except a 4-5 dB plateau at 1.3-1.7 kHz. (Iowa's scales and
  Philharmonia's single notes read +2..+3 dB: their note content weighs the top register evenly.
  Compare pieces with pieces.)
- **Stacking doesn't change the average spectrum, but it exposes the body.** Different notes summed
  through one body have that body's long-term spectrum, at any resolution. But four lines sample
  the same fixed resonances densely at once, so they read as a vowel. A solo line with vibrato
  samples them sparsely, and the ear follows the line. Every player today has the Stoppani with
  the same `unit` (the same radiating areas and modes above 6 kHz), heard from the same direction.
- **The scratch can't average out.** Independent bows' noise adds in power, and so do their
  harmonics, so four players have one player's noise-to-tone ratio. In a real section the noise is
  buried by the players' pitch scatter (each harmonic smeared into a band, masking the noise
  between harmonics), by distance and by the room. Our mix is mono, dry, every player at 1 m.
- **Listening (awaits the user's ear):** `mono` (the original), `mono_match` / `mono_cut` (a
  diagnostic EQ toward URMP's violins, not a fix), `seated` / `seated_match` (stereo: an arc and an
  ORTF pair). An EQ that fixes it points at the violin's tone (sourced options before any model
  change); `seated` points at presentation (this layer and the room); neither points at the shared
  body or the players' sameness.

**The section layer's design** (the user's direction, 2026-12-10; to build later, nothing exists):

1. **A pool of generated bodies.** VIOLIN_BODY_SPREAD_PLAN.md (BS0-BS5): variants of the
   measured Stoppani drawn from a seed within real violins' spread (Bissinger, JASA 2008, 17
   violins). The soloist plays the main violin (Stoppani); section players draw from the pool.
   Klimke and Levaggi are real members of the pool and the anchors that check the generated ones.
2. **Sized for every violin on stage at once**, not the largest section: violins I and II play
   together, so a full orchestra needs ~16 + 14 = 30 distinct violins.
3. **Seeds, not bodies, are the pool.** A body is its modes, rebuilt from its seed in
   milliseconds. Cache only what's expensive per body: its radiation fit (the open call below), any
   re-tuning, and the machine screen plus the ear's verdict ("still a good violin?").
4. **A chair owns its body.** Desk 1 outside is always pool violin 1, so a re-render keeps the same
   instruments, and a part's players are reproducible from (piece, part, chair).
5. **Facing, not only the body.** Above ~1 kHz a violin's radiation changes strongly with
   direction (Weinreich's "directional tone colour"), and every player points their violin
   differently relative to the listener: possibly the strongest decorrelator. It's cheap if each
   take saves the bridge force (today `_signals.npz` keeps only `radiated` and `bow_v`): one string
   simulation, then the radiation redone per player and direction afterwards (and a different
   `unit` per player, free). Changing the body's mode frequencies puts them in the string's loop,
   so that needs a real render. Small shifts could be applied afterwards as an approximation,
   checked once against a render (not near the wolf).
6. **A player's habits.** Their own seed already gives intonation, vibrato cycles, bow wander and
   onsets. Still to source: the pitch scatter between section players, a section's vibrato depth,
   each player's own bow place and force inside the shared bowing plan.
7. **Seating and the room.** A stage layout per desk (distance, angle) into a stereo pair, then the
   room from VST Experiments when it's ported (OS2-OS3). `seated` is the first provisional layout.
8. **Cost.** A take is ~13-16x real time in Python per player: 30 violins on a 2-minute piece is
   ~15 CPU-hours, ~1 hour on 15 cores. The strings' Rust port (STRINGS_RUST_PLAN.md) matters here.

## Checks against reality

- **One player in an orchestral part:** the Aalto anechoic orchestra recordings (PHENICX-Anechoic,
  Zenodo 1289821) have orchestral parts played alone in an anechoic room by professional players
  following a conductor video. Their violin parts sit beside the scores (`all.mid` per piece is
  already local in `real instrument samples/PHENICX-Anechoic trumpet/annotations/`). Rendering the
  same violin I part and comparing level, spectrum and vibrato is a direct check. Only the trumpet
  audio was kept. The violins need the zip again (736 MB, academic non-commercial use only, never
  redistributed): the user's call. Whether a section part was played by one player or several is
  not known yet: read Pätynen, Pulkki & Lokki 2008 / the dataset when fetched.
- **A section:** its pitch spread (cents between players per note) and onset spread, against the
  sources in item 4, and the section's held-note spectrum (partials smeared by the spread) against
  a real section, if one is found.
- **Every player:** each take's own analysis (`play`'s JSON: Helmholtz share per note, settle
  times, levels), as for a solo take. A section hides a bad note, so check before mixing.

## Open calls for the user

- The radiation law for the Klimke and Levaggi bodies: Stoppani's for all (provisional) or a
  refit each.
- The viola lines (the Air, Winter) on a violin until the viola exists, or left out.
- Fetching PHENICX's violin parts (736 MB, academic use only).
- Later: the section's vibrato depth and the stage layout, once sourced options are on the table.
- The texture diagnostics' verdict: which of `mono_match`, `mono_cut`, `seated` helps (it decides
  whether the violin's tone, the presentation or the shared body comes first).
- Saving the bridge force in every take (a small change to the violin's take output) so facing and
  radiation can vary per player without re-rendering.

## Where the work happens

Worktree `../Tutti-string-section`, branch `string-section` off `main` (0c12a37). The main
checkout is on `spike/reed-deep` with another session's uncommitted Rust edits: don't `uv run`
or `uv sync` there until that session is done (a sync rebuilds `tutti_engines`). The scores sit in
the main checkout's ignored `cache/`. Copy `cache/strings/section/` and `cache/strings/violin/`
into the worktree (or point the scripts at main's) when building. The worktree needs its own
venv (`uv sync`, which builds the Rust engines) or main's `.venv` with `sys.path` pointed at the
worktree. The violin code itself is outside every render cache key, so no re-fits.
