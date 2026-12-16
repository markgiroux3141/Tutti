# The clarinet's lip as a live control: handoff for step 2 (2026-12-16)

Step 2 of docs/woodwind/CLARINET_RANGE_HANDOFF.md. Its job is **the clarion's pitch**: a player
lips each clarion note into tune at every dynamic, and ours has one embouchure for the whole take.
After that, as far as the lip reaches, the soft end and the loud end. Branch `winds-rust` (main
folder), on 5ec980f and the commit that adds this file.

## Where step 1 left things

- **The soft end is the rule** (2026-12-16, the user: "this sounds good and should be the new
  pp-ff range"):
  - `Habits.soft_db` 8 in `PLAIN`, 0 in `UNEVEN` / `UNPRACTISED`.
  - A note under the law's pp starts at pp's breath and settles to its share.
  - The table is `config/woodwind/clarinet_settle.json`, frozen in `player.json`; Python and Rust
    agree to the bit.
  - pp to ff: 14.5 -> 20.6 dB (Weinzierl's players 33).
  - Details: CLARINET_DEPTH_PLAN.md "The range", reports/woodwind/clarinet/soft_end/README.md.
- **K. 622's Adagio with more life** is the heard reference. The user: "perfect, sounding a lot
  better".
  - `reports/rooms/k622_adagio/alive/`, from `data/scores/mozart/k622/adagio_1-24_alive.ly` and its
    sidecar (`scripts/rooms/k622_adagio_alive.py`).
  - On its screen, 21 clarinet notes are more than 15 c out. They are all the clarion, and all of
    this step's job.
- **The fault, measured** (reports/rooms/k622_adagio/README.md "The pitch"; the soft end moved each
  clarion note 1-3 c flatter):
  - At p, Bb5 (written C6) is 33-34 c flat, Ab5 21-23 c flat, G5 13-15 c flat, and F5 12-14 c
    sharp.
  - The chalumeau and the throat are within 13 c.
  - The pitch follows the breath. The loudness table has Bb5 at -34 c at pp and +2 c at ff, and F5
    at +10 c to +27 c.

## The engine today

- **Python** (`tutti/woodwind/air.py`): the embouchure is module constants. `clarinet.air_reed()`
  sets `REED_OPENING_M` (H0) and `REED_CLOSING_PA` (p_M) from `clarinet.EMBOUCHURE = (6000 Pa,
  0.6 mm, 13.3 mm)` (Dalmont, Gilbert & Ollivier 2003). `air.simulate` derives four terms from them:
  - `mu = p_M / H0 / w2`, the stiffness per area;
  - `h_curl = CURL_START * H0`, where the reed curls onto the lay;
  - `h_roll = ROLL_START * H0`, where the roll starts;
  - `roll = w2 * H0 * ROLL_GAIN`.

  `air.simulate` also reads H0 per step (`shut = x + H0`, `h = x + H0`).
- **Rust**: `crates/tutti-woodwind/src/reeds.rs`, `run_single(r, mouth, tongue, area)`, built by
  `reed_rust.simulate_single` / `single_model`. The same terms are fields of `SingleReed`
  (`opening_m`, `mu`, `h_curl`, `h_roll`, `roll`). The composer's session reaches it through
  `crates/tutti-session/src/wind.rs` (cache key `TUTTI_WIND_HASH`).
- **The breath law** is written as gamma x p_M (`air.perform`, line ~581: `... * REED_CLOSING_PA`).
  A lip that moves p_M therefore moves every breath the player asks for. Decide whether the law
  stays on the take's base p_M (recommended: the breath is the player's lungs, the lip is separate).
- **The precedent**: the double reed's loop takes per-sample tracks (`reed_rust.simulate_double`:
  `reed_hz`, `damping_s`), and the bassoon's `LiveReed` (`scripts/woodwind/bassoon_lip_live.py`,
  `shell.rs` `Live`) took the lip's height per step.

## What the sources say (docs/woodwind/CLARINET_LIP_SOURCES.md; nothing built yet)

- **Dalmont & Frappé 2007**, via Dalmont, Guillemain & Taillard 2012, Table 1: an artificial
  mouth's lip, seven embouchures.
  - A firmer lip lowers h0 strongly and p_M weakly. K rises ~9.9e6 -> 1.85e7 Pa/m as h0 goes
    0.68 -> 0.28 mm.
  - Ours (p_M 6 kPa, H0 0.6 mm, K 1e7) sits between their 0.68 mm and 0.49 mm rows.
  - The pitch at beating rises +21 c from 0.68 mm to 0.28 mm, on a cylinder at 141 Hz. The authors
    say "not more than ±10 cent" for realistic h0. **The clarion is an inference from this.**
- **Gazengel et al. 2025** (tenor saxophone, 24 reeds): every lip force's characteristic falls on
  one curve of the opening against Δp + F/Ar, with Ar ≈ 3 cm².
  - So a lip force is a static pressure on the reed: the opening shifts by F/(Ar K), with K
    constant until the reed curls near the lay.
  - That is the cheapest physical model, and our curl and roll already give the stiffening near
    the lay.
- **Almeida et al. 2013** (a robot on a YCL250, 0.25-1.5 N, 2-7 kPa): pitch rises with lip force
  over the whole playing region.
  - The equal-pitch lines slope "a few cm²" (1 N ~ 3 kPa).
  - A crescendo at constant pitch is more pressure with less lip force, possible only away from
    extinction.
  - Written G5 plays over a smaller range of lip force than G4 (it squeaks at high force).
- **Chen, Smith & Wolfe 2009**: the reed's equivalent volume is 1.1 ml with a tight lip and
  1.7 ml relaxed, about 10 c in the clarion (arithmetic).
- **Not found** (so it would be design): players' lip force by dynamic, cents per newton for a
  clarion note in numbers, and how far a player lips a note.

**The question to settle first: is ±10-20 c of lip enough for Bb5's 34 c?** Almeida's contours and
Dalmont's +21 c say it may be close. Measure the reach in the model before building the player.

## The plan

1. **The cheap check, before any engine edit.** The model's own reach: play Bb5, Ab5, G5, F5 and
   one chalumeau note at p and at f over a grid of embouchures. Do it by `clarinet.air_reed(p_m_pa,
   opening_m)` per take, which costs nothing in the engine. Run two variants:
   - (a) Gazengel's: H0 moved, K fixed (`p_M = K·H0`);
   - (b) Dalmont's table interpolated: H0 and p_M both moved.

   Read the cents per step, the level, and where the note dies or squeaks. If no embouchure puts
   Bb5 within ~5 c at p while holding, say so and stop: the lip alone isn't the clarion's fix. The
   other levers are the tube (the register vents, the bore) and step 3, and those are the user's
   call.

   **Beware:** `air_reed` changes the tuning's cache key (`clarinet.py` line ~324 tags the take).
   Measure pitch straight from the take with the probe's own reader, not through the fitted tuning.
2. **The engine**, if step 1 says yes: an optional per-sample lip track in the controls, in both
   loops (`air.simulate` and `reeds.rs` `run_single`).
   - Write it as the lip's static pressure on the reed (Gazengel), or as H0(t) with K(t) if step
     1's variant (b) was clearly better.
   - Settle per sample which derived terms follow, from the sources: `mu`, `h_curl`, `h_roll` and
     `roll` all scale with H0 today.
   - **With no track every take is bit for bit today's.** Check K. 622's takes and
     `tests/woodwind/test_winds_rust.py` unpinned. Keep the Python reference and an agreement test.
   - Freeze the spec (`python -m tutti.woodwind.spec --freeze`, unpinned) and run
     `uv sync --extra digitize`.
3. **The map.** For each note, a lip x breath map of pitch, level, and whether the note holds,
   over seeds. The bassoon's `bassoon_lip_map.py` is the pattern. From the map, in-tune lines from
   the softest to the loudest:
   - the clarion in tune at every dynamic;
   - the soft end: does a firmer lip reach under step 1's settle floor?
   - the loud end: does a looser lip with more breath stop ff saturating (ff = mf + ~1.5 dB today)?
4. **The player.** A practised lip per note and dynamic (a table, design-labelled where it is a
   fit), plus a pitch correction from what is heard, as the bassoon's breath correction brought C3
   within a few cents.
   - The lip moves inside a slur where the next note needs another lip. Use the crossing's timing
     (`Habits` sizes, the fingers' 20 ms) as the precedent.
   - A new `Habits` switch, 0 in `UNEVEN` / `UNPRACTISED`.
   - **The soft end's table was measured at the fixed embouchure.** Re-measure it with the lip
     (`clarinet_soft_probe.py sweep` / `settle-table`), or fold it into the map if the lip now
     carries the soft end.
   - Then re-freeze `player.json` and bring the Rust player (`crates/tutti-woodwind/src/player/`)
     level to the bit. The session's `wind.rs` has to pass the track through.
   - No lip vibrato or wander: the user's call ("no lip input wanted" was about a wander; a
     player's lip for the pitch is wanted).
5. **The listening set, then stop for the ear.**
   - Invented phrases that isolate the symptom: a p line in the clarion that holds Bb5 / Ab5 / G5 /
     F5, a swell pp -> ff on Bb5, and a slur chalumeau -> clarion and back. Each before and after,
     loudness-matched at -20 LUFS, except files that judge the range (those keep their levels and
     say so).
   - **K. 622's Adagio with life**:
     `scripts/rooms/k622_adagio.py --score adagio_1-24_alive.ly --tag <new>`. Only the clarinet
     changes, so copy `reports/rooms/k622_adagio/alive/takes/`' string takes into the new folder
     first, or the strings are played again (with `--score`, the script copies no takes).
   - Screen with `describe.py` / `audit.py` and the Adagio's screen: the clarion's 21 notes over
     15 c are the number to beat.
   - Re-run `scripts/rooms/wind_levels.py` if the loud end moved (the gain is anchored at ff).

## Rules for this work (from the range handoff, still binding)

- **Ear gates:** nothing becomes a default before the user hears it. A fix heard as better becomes
  the default; never delete a heard listening file without asking (alive/, soft/, the first
  recording, before_tuning/).
- **Sources:** every value carries a source; design numbers are named as design.
- **Studies keep their players:** `UNEVEN` / `UNPRACTISED` stay as they are.
- **Edits that need more work:**
  - An edit to `clarinet_player.py`, `clarinet.perform`, `air.perform`, the players' law or
    `fingers.py` needs the Rust player level and `player.json` re-frozen.
  - An edit to `air.py` / `clarinet.py` re-fits the cached tuning and the loudness table (minutes
    to ~40 min), so batch them. Estimate a run's time from measured rates before calling it quick.
- **Rust safety:** never edit `crates/` while a Rust batch runs. Never `git stash` around
  `uv run`.
- **Records:** write each result into CLARINET_DEPTH_PLAN.md (a "The lip" section after "The
  range"), the plan's "Status", and CLAUDE.md's clarinet bullet.

## The paste-ready prompt

```
Clarinet step 2: the lip as a live control, to put the clarion in tune at every dynamic. Read
CLAUDE.md, then docs/woodwind/CLARINET_LIP_HANDOFF.md (where step 1 left things, the engine today,
the sources, the plan, the rules), then docs/woodwind/CLARINET_LIP_SOURCES.md. Branch winds-rust,
main folder.

First the cheap check, no engine edit: the model's own reach. Play Bb5, Ab5, G5, F5 and a chalumeau
note at p and f over a grid of embouchures (clarinet.air_reed per take; H0 with K fixed as Gazengel
2025, and H0 with p_M as Dalmont & Frappé's table) and read cents, level and holding. If no lip puts
Bb5 within ~5 c at p, stop and tell me.

If it does: an optional per-sample lip track in both loops (air.simulate and reeds.rs run_single),
bit for bit today's with no track, the Python reference and an agreement test kept. Then per note a
lip x breath map, a practised lip per note and dynamic with a pitch correction (a Habits switch, 0 for
UNEVEN / UNPRACTISED; the soft end's settle table re-measured or folded in), player.json re-frozen and
the Rust player level to the bit, and the loud end if the lip reaches it. Make a listening set
(isolating clarion phrases before / after, and K. 622's Adagio with life:
scripts/rooms/k622_adagio.py --score adagio_1-24_alive.ly --tag <new>, the strings' takes copied from
alive/takes/) and stop for my ear before anything is a default. Step 3 (the shell reed) only with me.
```
