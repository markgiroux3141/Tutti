# SO4: the Serenade at nine channels, A / B for the ear (handoff, 2026-12-15)

Written at the end of SO3 (commit 0ecdb9b on `winds-rust`). The plan:
[SECOND_ORDER_PLAN.md](SECOND_ORDER_PLAN.md) "SO4"; the tracker:
[docs/woodwind/WINDS_RUST_PLAN.md](../woodwind/WINDS_RUST_PLAN.md) "Sessions".

## Where things stand

- **The room takes nine channels** (SO1), the strings give nine (SO3: `body.leans2` in every
  frozen spec; `tutti render --channels F` writes nine by default, `--order 1` today's four to
  the bit). The winds are not in the Serenade.
- **The Serenade's recordings are still first order.** `tutti.rooms.ensemble.takes` keeps each
  part's `<part>_wxyz.wav` in reports/rooms/serenade/takes/ (and steady/takes/) and plays a part
  again only when the score or its edits are newer, or with `--fresh`. Those files are four
  channels, made before SO3. **A `--fresh` run today would make them nine and change the
  recordings in place**: the A / B needs its own folder.
- SO3's check (SECOND_ORDER_PLAN.md "SO3's outcome"): with nine each partial's pattern swings
  1-2 dB nearer TU Berlin's players, but D (top over back) falls up to 9 % and the band shapes
  come no nearer (r -0.12..+0.11; ceilings 0.33-0.56, the player's body). **Whether that sounds
  better in a room is the question SO4 puts to the ear.**
- Costs measured: a string take with nine 10-24 % over four; the room x ~2.2 per source
  (SO1: the detailed room 127 s -> ~285 s idle, the basic 31.5 s -> ~70 s).

## The work

1. **The order through `ensemble.takes`**: a parameter `order` (1 | 2, default 2) passed as
   `--order` to `tutti render`, and staleness that knows it: the channels file's row count
   against the order asked (read the header with `soundfile.info`), so a four-channel file is
   played again when nine are asked. The listening take (`<part>.wav`) is the same either way
   (the sound toward the top doesn't move), so both orders can share it, but keep each order's
   takes in its own folder anyway (simplest, and the starts and seeds stay as they were).
2. **`serenade.py --order 1|2`** (or an `--ab` that does both): the mid pair, the detailed room
   (the adopted recording, `serenade_mid_detailed.wav`), into
   **reports/rooms/serenade/second_order/** as `serenade_mid_detailed_o1.wav` and `_o2.wav`, each
   at -20 LUFS (the project's rule; the existing renders' loudness step does this already:
   check). The o1 file should equal today's `serenade_mid_detailed.wav` to the sample or within
   round-off (the room's tail is round-off since the speed work): say which.
3. **Times**: the takes and the room at four and at nine, on an idle machine if the French horn's
   batches allow (check the load; `OPENBLAS_NUM_THREADS=1` and `CARGO_BUILD_JOBS=4` when it's
   busy).
4. **A cheap check before the ear**: the two recordings' level per octave band at each
   microphone, the inter-channel correlation (the pair's width), and the direct-to-room ratio
   from the parts' first notes. Write the numbers in a README in second_order/.
5. **The ear**: give the user the two files (paths) and what to listen for (the image's width,
   the strings' brightness from the room, the cello and the bass behind). Their verdict decides:
   - nine adopted: `ensemble.takes`' default stays 2, every room render goes nine, the
     Serenade's recordings regenerated at nine (keep the first-order ones in
     reports/rooms/serenade/first_order/, never delete a heard file);
   - four kept: the default goes to 1 and SO3's leans stay in the specs, unused by rooms (or
     the user's other call).
6. Wrap up: "SO4's outcome" in SECOND_ORDER_PLAN.md, tick SO4 in WINDS_RUST_PLAN.md, update
   CLAUDE.md's room / directivity bullets if a default moved, commit on `winds-rust`, the next
   handoff (WR3: the clarinet's player in Rust).

## Rules

- **Keep every earlier Serenade render** (the user: "I want to keep those"): new files only.
- Loudness-matched at -20 LUFS. The ear is final; screen first.
- Nothing becomes a default before the user's verdict.
- Targeted tests only (`tests/rooms/`, the session's channel tests if `ensemble.py` or the CLI
  change).

## Paste-ready prompt

```
Work on branch `winds-rust` in the main folder. This session is SO4: the Serenade at nine
channels, A / B for the ear. Read docs/rooms/SO4_HANDOFF.md first, then docs/rooms/SECOND_ORDER_PLAN.md
("SO3's outcome", "SO4") and docs/rooms/ROOM_PLAN.md's Serenade notes.

1. Give `tutti.rooms.ensemble.takes` an `order` (1 | 2) passed to `tutti render --order`, with
   staleness that checks the channels file's row count against the order.
2. `scripts/rooms/serenade.py`: the mid pair in the detailed room at order 1 and order 2, each
   with its own takes folder, into reports/rooms/serenade/second_order/ (`_o1`, `_o2`), at
   -20 LUFS. Check that o1 matches today's serenade_mid_detailed.wav (to the sample or round-off).
3. Time the takes and the room at four and nine; a cheap screen (octave levels per mic, the
   pair's correlation, direct to room) in second_order/README.md.
4. Hand the two files to me for the ear, with what to listen for. Adopt nothing before my verdict.
5. Wrap up: "SO4's outcome" in SECOND_ORDER_PLAN.md, tick SO4 in WINDS_RUST_PLAN.md, commit on
   `winds-rust`, write the next handoff (WR3).

Rules: CLAUDE.md's hard rules and conventions; keep every earlier Serenade render (new files
only); targeted tests only. The French horn may run 14-worker batches in ../Tutti-horn:
CARGO_BUILD_JOBS=4, OPENBLAS_NUM_THREADS=1 when cores are busy, check the load before a heavy job;
`uv sync --extra digitize` after Rust edits; never edit crates/ while a Rust batch runs.
```
