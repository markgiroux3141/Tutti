# Handoff: the bassoon's fizz, reed or path? (2026-12-09)

**Status (2026-12-09, branch `bassoon-passive`): steps 1-4 done, step 5 waits for the user.** Results:
[reports/woodwind/bassoon/passive/README.md](../../reports/woodwind/bassoon/passive/README.md), LEDGER B-150 to B-154.
- **The decision rule: no passive variant brings the ff within 3 dB.**
- **D3's excess is made in the path,** but "D3 alone" was partly our one abeam listener. In sound power the
  fizz is on every note.
- **The players' steep fall above ~1.4 kHz is missing in ours, even at the mouthpiece.**
- **Overnight (B-155 to B-161):** the variants played closed loop on 23 notes, still no; an artificially blown
  source (Ishibashi 1985) is not darker than ours above 1.4 kHz. Next:
  [BASSOON_SOURCE_EDGE_HANDOFF.md](BASSOON_SOURCE_EDGE_HANDOFF.md).

Start from `main`: the `bassoon` branch was merged into it on 2026-12-09 (f21b0a9) and the work continues there,
fresh. This is NEXT_STEPS step 1, sharpened by the reed walk's last result. It is written for a fresh session;
the paste-ready prompt is at the end.

**The branch for this work:** make a new one from `main`, `bassoon-passive`, and commit there. Merging back
is the user's call. Main gained the cello and the Danse arabe in the merge, and its Rust engines changed, so
the first `uv run` rebuilds `tutti_engines` (a few minutes; stop any Python that imported it first).

## Read first: the double-reed record

**`docs/woodwind/double_reed/` is the record for all oboe and bassoon reed work (the user's "bible").** Read it
before touching anything, and write every result back into it. At least:

- [README.md](double_reed/README.md): the problem in plain words, where things stand, how to use the folder.
- [NEXT_STEPS.md](double_reed/NEXT_STEPS.md): the plan this handoff carries out (step 1), and what to stop.
- [OPEN.md](double_reed/OPEN.md) A1 (the fizz: passive or not), A9 (nonlinear hole losses), the contradictions.
- [FAMILIES.md](double_reed/FAMILIES.md): every hypothesis family, so nothing already falsified is retried.
- [ESTABLISHED.md](double_reed/ESTABLISHED.md) (B4, B6, C5, C7) and [TOOLS.md](double_reed/TOOLS.md) (the
  scripts, their run times, the lessons).
- [LEDGER.md](double_reed/LEDGER.md): one row per experiment (O-, B-, X-). Search it, don't read it whole. The
  newest bassoon rows are B-141 to B-149; the next new row is **B-150**.

Also follow the project's [CLAUDE.md](../../CLAUDE.md) (hard rules, conventions, gotchas).

## Why this, now

The goal stays the human handoff's ([BASSOON_HUMAN_PP_HANDOFF.md](BASSOON_HUMAN_PP_HANDOFF.md)): a pp
a human would make, and a pp-ff range near TinySOL's 17.3 dB (ours 5-7). The practising player reaches the pp
**level** on C3, C#3, D3 and G3, but no held pp passes the **tone** test. Every one is 8-14 dB too bright
above 1.4 kHz, and the ff carries the same excess: "the fizz".

The reed walk (B-145) searched eight build dimensions of the deep reed over ~20 reeds. It plateaued, and was
stopped on 2026-12-09. As a search it failed; as a check it gave the sharpest clue yet:

| note | ours minus the players' ff, 1.4-2 kHz | 2-4 kHz | reeds that played ff |
|---|---|---|---|
| **D3** | **+11.0 .. +21.1 dB** | +2.8 .. +19.4 | 13 |
| C2 | +1.4 .. +6.3 | +3.6 .. +8.5 | 12 |
| G3 | -2.3 .. +5.9 | -1.2 .. +14.3 | 8 |

(Bands re 50-500 Hz; the players' ff = the mean of TinySOL and Iowa, `ff_miss` in
`scripts/woodwind/bassoon_reed_walk.py`.)

**The excess depends on the note, and no reed build removes it.** That favours the passive path: the
fingering's open holes, the closed holes' chimneys, the radiation. It is not proof: the reed's coupling to
D3's impedance could also be note-specific. Telling those apart is this session's job. If part of the fizz is
passive, every reed search so far was asked to fix something it can't, and "0 / 34" may partly flip without
touching the reed.

## The work, in order

Estimate each run's time from one measured run before launching more. Nothing here changes a default.

### 1. Where D3's excess appears: the mouthpiece or the path (minutes)

`scripts/woodwind/bassoon_fizz_split.py <note>` (~2 min a note) plays the note as the practising player's ff
reference on the deep reed. It gives the bands re < 500 Hz of the reed's flow factors (S, v, q), the
**mouthpiece pressure** and the **radiated sound**, with the players' ff as the bar.

- Run it on **D3, C2, G3** (and keep D2's existing numbers from hb/README section 10).
- **Read it as a difference of differences.** Is D3's 1.4-2 kHz excess over C2 / G3 already there in the
  mouthpiece pressure, or does it appear only between mouthpiece and room?
  - In the mouthpiece already: the source, or the reed's coupling to D3's impedance (look at D3's input
    impedance peaks between 1.4 and 2 kHz).
  - Only radiated: the passive path. Go on to 2.
- The players have only radiated sound, so the mouthpiece comparison is between our notes, not against them.

### 2. The passive transfer on D3, with variants (an hour or two)

`scripts/woodwind/bassoon_reed_to_room.py` computes our reed-to-room transfer `hsr` (a flow pulse in place of
the reed) for the variants base / chim (the closed holes' chimneys) / wall (Grothe's measured wall loss) /
chim_wall. Its `NOTES` covers only Bb1 and F3, the notes Grothe & Amengual Garí 2019 measured.

- Add D3, C2 and G3 **behind an argument** (for example `--notes`). The default stays Bb1 / F3.
  - Those three have no measurement, so they compare the variants with each other and against the players'
    radiated ff, not against Grothe.
  - The npz files go in `reports/woodwind/bassoon/reed_to_room/`, beside the 8 existing untracked ones.
- Apply each variant's transfer to the saved ff mouthpiece spectra (step 1), Bb1 and F3 included. Compare the
  radiated 1.4-2 / 2-4 / 4-5 kHz bands with the players' ff.
- **What the files already say:**
  - Closing the chimneys cuts Bb1 by 9.2 dB at 2-4 kHz, and F3 by 2.5 dB.
  - The wall loss is ~-1.5 dB, flat.
- **Look at what is special about D3's path:**
  - Which holes are open (`bassoon.hole_fractions("D3")`), and where.
  - Whether its open-hole lattice radiates more of 1.4-2 kHz than C2's or G3's does.
- Our lattice cutoff is 330-530 Hz (B-147), already ruled out as "too high". Don't redo it.

### 3. A reference above 1.4 kHz (an hour; reading and arithmetic)

- **Grothe & Amengual Garí 2019:** check whether the paper has `hsr` data past 1404 Hz. Our digitized curve
  (`data/datasheets/grothe_2019_fig3.csv`) stops there. If it does, extend the match.
- **DAGA 2021's human Bb1** (B-031) reaches 10 kHz. Compare its tilt above 1.4 kHz with our radiated Bb1
  through each variant.
- If a paper is walled, ask the user to fetch it: each URL alone in a code block.

### 4. The radiation model (if 1-3 leave it open)

- Our end-fire lobes come from an unfolded line, not a folded bassoon whose holes radiate (TOOLS, D). Above
  ~1.5 kHz this is where the model can most plausibly be wrong.
- Check it against **Grothe & Kob 2019's directivity**. It has been used only at F3, to 2.1 kHz (B-030).
- Write what the comparison shows; don't build a new radiator without the user.

### 5. Only with the user: the ear

- **Hear the closed chimneys again, on the deep reed at ff,** loudness-matched at -20 LUFS. The 2026-12-06
  rejection ("no chim is better for sure") was on the lumped reed at mf, before the fizz was found.
- **The ear's queue, untouched since 2026-12-07:**
  - Run 1's `reports/woodwind/bassoon/practice/listen/D3_*.wav` and `G2_*.wav`.
  - `reed_walk/walk1_best_*.wav`.
  - `reed_walk/walk2_best_{C2,D3,G3}.wav` (gen 2's reed).
- Screen every render with `tutti/woodwind/describe.py` before the user listens.

### The decision rule (from NEXT_STEPS)

**If a passive correction brings our ff within ~3 dB of the players at 1.4-4 kHz** (D3 above all):

1. Re-score runs 3-4's held pp states through the corrected transfer: how many of the 34 pass?
2. Bring that to the user. Changing the tube's or the radiation's default is their call, after their ear.

**If no passive variant does,** the fizz belongs to the source or to its coupling with D3. Say so plainly; that
is worth knowing before any more reed search.

### After step 1's report, if nothing waits on the user (cheap checks, minutes each)

These are in the harmonic-balance model, with no shell runs and no defaults touched.

- **[OPEN](double_reed/OPEN.md) A9: localized nonlinear losses** (Szwarcberg et al. 2024, B-149; the PDF is in
  `cache/woodwind/sources/bassoon/physics/`).
  - Put p = rho C_nl v|v| (C_nl ~0.7, measured) at the first two or three open holes and the bell, on C3, D3, E2,
    G2.
  - Do onset conditions 1-3 move ([FAMILIES](double_reed/FAMILIES.md) 4)?
  - Does it touch the ff's 1.4-4 kHz bands? It acts more at ff, and D3's open holes are the place to look.
- **NEXT_STEPS step 3: `lip_loss` 3 as a physical lag.**
  - Run `bassoon_hb_lipdump.py` with `lip_loss` 3, then `bassoon_hb_kind.py ... file:<npz>` on C3, D3, E2, G2.
  - The one physical candidate for the lag that was never tested for it (B-133).

## What not to do

- **No more reed searches** (walks, practising-player runs, lip damping or mass passes) until the path above
  1.4 kHz is settled. The walk's score mixes the source with an error it can't fix (B-145, FAMILIES 12).
- **No lumped-reed variants.** The playing reed is the deep shell (DECISIONS; the user, 2026-12-07).
- **Don't treat "a reed that lives nearly shut" as a target.** It came from a flow-law artifact ([OPEN](double_reed/OPEN.md) C1).
- **Nothing becomes a default without the user's ear.**

## Standing rules (from the user and CLAUDE.md)

- **Physics only.** No hand-added force; the player moves only what a human moves, within sourced ranges.
- **Every value carries a source**, or is tagged `provisional: ...`.
- **Experiments go in check scripts and switches** that default to today's behaviour.
- **Don't edit** `air.py`, `double_reed.py` or `oboe.py`. Caches keyed on code re-fit for minutes to ~40 min.
- **Targeted tests only:** `tests/woodwind/test_bassoon*.py`, `test_bore_impedance.py`. Add a test for each new
  mechanism or switch.
- **Patch files with Write / Edit only.** No Bash heredocs, no `sed -i`, no `python -c` with backticks. LF line
  endings, utf-8.
- **Run ruff on named files only** (`uv run ruff check <files> && uv run ruff format --check <files>`).
- **Machine:** `OPENBLAS_NUM_THREADS=1` when jobs run in parallel. No new dependencies.
- **Commit at milestones on `bassoon-passive`** (branched from `main`).
- **Write every result into `docs/woodwind/double_reed/`:**
  - a LEDGER row (B-150 onward, the ledger's fields);
  - OPEN A1's evidence (and A9 if run);
  - the family's line in FAMILIES;
  - the README's "where things stand";
  - NEXT_STEPS, marked done or changed.
- **Report each step with numbers** against the players (and against H0's table where it applies), then stop
  for the user's decisions.

## Where things are

| what | where |
|---|---|
| the reed walk's per-reed results | `reports/woodwind/bassoon/reed_walk/walk{1,2}.json` (`tried[i].per[note].ff_d`) |
| the human target (H0, per note) | `reports/woodwind/bassoon/human/target.json` (`scripts/woodwind/bassoon_human.py`) |
| the fizz split's first result (D2) | `reports/woodwind/bassoon/hb/README.md` section 10 |
| the passive transfers | `reports/woodwind/bassoon/reed_to_room/*.npz` (untracked), `scripts/woodwind/bassoon_reed_to_room.py` |
| the practising player (the ff reference mode) | `scripts/woodwind/bassoon_practice_live.py` (`session`, mode `ff`) |
| runs 3-4's held pp states | `reports/woodwind/bassoon/practice/` (B-136, B-137) |
| the deep reed on the tube | `tutti/woodwind/depth/shell_reed.py`, `scripts/woodwind/bassoon_shell_play.py` |
| the expert emails (drafts for the user to send) | `docs/woodwind/expert_emails/` |

---

## Paste-ready prompt

```
We're starting fresh from `main` (the `bassoon` branch was merged into it on 2026-12-09). Make a new branch,
`bassoon-passive`, from main and commit there; merging back is my call. We're working on the bassoon's double
reed. Before anything else, read the double-reed
record in docs/woodwind/double_reed/ (README, NEXT_STEPS, OPEN, FAMILIES, ESTABLISHED, TOOLS; search LEDGER
as needed). It is our bible for all oboe and bassoon reed work: read from it, and write every result back into
it (LEDGER row from B-150, OPEN, FAMILIES, README's state, NEXT_STEPS).

Then carry out docs/woodwind/BASSOON_PASSIVE_PATH_HANDOFF.md: settle whether the bassoon's fizz above 1.4 kHz
is made by the reed or by the passive path. The reed walk showed D3's ff stays +11..+21 dB over the players at
1.4-2 kHz with every reed build while C2 and G3 sit near them, so D3 is the test note, C2 and G3 the controls.
In order: (1) bassoon_fizz_split.py on D3, C2, G3: is D3's excess already in the mouthpiece pressure or only
radiated? (2) the reed-to-room transfers (base / chim / wall / chim_wall) on D3, C2, G3 behind a new argument,
applied to the ff mouthpiece spectra, against the players' ff; (3) references above 1.4 kHz (Grothe & Amengual
Gari 2019 past 1404 Hz, DAGA 2021's human Bb1); (4) the radiation model against Grothe & Kob 2019 if still open.
Report with the decision rule's answer. Estimate run times first, change no defaults, follow the handoff's
standing rules, and stop for my ear before anything is heard or adopted.
```
