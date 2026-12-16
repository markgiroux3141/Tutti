# The clarinet's dynamic range and the clarion's pitch: handoff (2026-12-16)

The user's call (2026-12-16): "let's try these clarinet fixes, the cheapest ones first, and let's
see if we can get the dynamic range and pitch correction." Branch `winds-rust` (main folder), on
5e79136 and the commit that adds this file.

## The two faults

**The range.** Our clarinet's pp to ff is 13 dB (`clarinet_soft_probe.py table`: median pp-ff
12.4 dB over the range). That is Iowa's clarinettist's, the breath law's source (mf - pp 10.9,
ff - mf 2.1; `loudness.CLARINET_PP_DB`). Weinzierl et al. 2018 (JASA 144(3), Table I;
`tutti/rooms/levels.py` `WEINZIERL_2018`) measured clarinettists' sound power over 33 dB
(ff_av 102, pp_av 69; max 110, min 53 dB re 1 pW), the widest of the winds there. Anchored at
ff (WR5's gain), **the missing range is almost all at the soft end: our pp sits ~20 dB over the
players'.** The loud end saturates: ff is mf + ~1.5 dB, fff = ff.

The room makes it audible: in K. 622's Adagio (reports/rooms/k622_adagio/README.md "The balance")
a clarinettist's p is ~13 dB over one violinist's in Weinzierl's numbers. Ours is 17-21 dB over,
so the clarinet stands ~8 dB too loud against the strings. `adagio_mid_detailed_cl-8db.wav` is
that mix corrected by hand, as a comparison only.

**The clarion's pitch at p** (the same README, "The pitch"):
- Bb5 (written C6) is 33-34 c flat (bars 3-6, and the held note in bar 21).
- Ab5 is 21-23 c flat, F5 12-14 c sharp, G5 13-15 c flat.
- The chalumeau and the throat are within 13 c.

Our clarion's pitch follows the breath. The loudness table gives Bb5 -34 c at pp to +2 c at ff,
and F5 +10 to +27 c. The evening, which plays the loud Bb5 softer, takes it 8-10 c flatter still.
A real player corrects this with the lip. Ours has one embouchure for the whole take, so nothing
lips the note into tune.

## What is known (2026-12-16, `scripts/woodwind/clarinet_soft_probe.py`, today's clarinet)

- `table`:
  - The loudness table's softest steady point is a median 6.4 dB under the breath law's pp.
  - Its softest-to-ff span is 18.8 dB.
- `hold`:
  - A note started at pp, then given 2-4 % less breath over 0.5 s, settles 5-10 dB under pp
    and stays within 2 c, held 3 s. With 6 % less it dies.
  - The window is ~0.1 kPa of breath, and the gain is least at the top.
- `ramp`: the same, backed off slowly over 4 s. The note goes softer until a share of the breath
  where it stops.
- So the reed can sound softer than our pp, but only after it has started, and the player never
  asks for it.

## The order (the user's: cheapest first)

### Step 1: start, then settle (the player only, no engine change)

Today's soft end comes from the breath law. A note under pp needs a start at pp and then a settle
to a softer breath, the way the oboe's and the bassoon's practised lines do it.

- **The table.** Per note, `scripts/woodwind/clarinet_soft_probe.py hold` widened to every
  note, written as a table like the evening's (`config/woodwind/clarinet_evening.json` from
  `scripts/woodwind/clarinet_evening.py`). For each note it holds:
  - the softest breath share that holds, judged over several seeds and several held lengths, as
    a whole note: no death, no flip, within ~5 c;
  - a safety margin from it;
  - the settle time;
  - the level reached.
- **The player.** Under pp (new `ppp` / `pppp` velocities, or the breath law's soft end
  remapped: the user's call), it starts at pp and settles to the table's breath.
  - Short notes keep pp, as the evening keeps short tongued notes as written.
  - Slurred notes inside a soft line arrive at the settled breath; check that slurs and the
    crossing still land (`clarinet_break.py`'s counts).
  - It belongs in `clarinet_player.py` beside `evened` (`Habits` fields with their sources).
  - The table and the habits are frozen in `player.json` (`python -m
    tutti.woodwind.player_spec --freeze clarinet`), with Rust `crates/tutti-woodwind/src/player/`
    brought level (tests/woodwind/test_clarinet_player_rust.py, to the bit).
- **Judge it by:**
  - the range pp to ff (target: toward Weinzierl's 33 dB, at least the p's 13 dB over a
    violinist);
  - every note's pitch at the new soft steps;
  - notes lost across several seeds;
  - the audit (`tutti/woodwind/audit.py`).
- **What it won't do:** fix the clarion's pitch. That needs step 2.

### Step 2: the lip as a live control (an engine change, Python and Rust)

The embouchure is one triple for the whole take: `clarinet.EMBOUCHURE = (p_M 6000 Pa, H0 0.6 mm,
w 13.3 mm)` (Dalmont, Gilbert & Ollivier 2003). `air_reed()` sets it on `air`, and `air.simulate`
reads `REED_OPENING_M` / `REED_CLOSING_PA` as constants. Rust `reeds.rs` `run_single(r, mouth,
tongue, area)` reads `SingleReed.opening_m`, with `mu`, `h_roll` and `h_curl` derived from it.

A player's lip moves H0 (the rest opening) and the stiffness it adds, so p_M = K·H0. A firmer lip
plays softer at the same breath and moves the pitch. That is how players tune the clarion, and it
is the lever that gave the oboe and the bassoon their range: lip and breath set per note
(docs/woodwind/double_reed/; the bassoon's `LiveReed`). The double reed's Rust loop already takes
per-sample tracks (`reed_rust.simulate_double`: `reed_hz`, `damping_s`), so that is the precedent.

- **The engine.** An optional per-sample lip track in `cl.Controls`, in both loops: the opening
  H0(t), with p_M following through K. Decide from the sources whether the lip changes K or only
  H0. Dalmont 2003 and Dalmont & Frappé 2007 vary the embouchure; search for measured
  lip-force-to-opening data before inventing one.
  - With no track, every take must be bit for bit today's. Check it on K. 622's takes and on
    `tests/woodwind/test_winds_rust.py`, unpinned.
  - Keep the Python reference and its agreement test.
- **The map.** Per note, a lip x breath map (pitch, level, and whether the note holds), as the
  bassoon's `bassoon_lip_map.py` did. In-tune lines from the softest to the loudest:
  - **The soft end:** a firmer lip, which may reach further than step 1's settle.
  - **The loud end:** a looser lip with more breath. Does ff then stop saturating?
  - **The clarion:** the lip that puts Bb5 / Ab5 / F5 / G5 in tune at every dynamic.
- **The player.** A practised lip per note and dynamic, a pitch correction from what is heard
  (the bassoon's breath correction did C3 within a few cents), frozen and ported like step 1.
  Players' lip vibrato and its noise stay off: the user's earlier call, "no lip input wanted",
  was about a wander, not the pitch.
- **Sources to anchor against:**
  - Weinzierl's range;
  - Iowa's and the Philharmonia's clarinettists' level per dynamic (`scripts/woodwind/` has their
    readers; the Philharmonia cresc-decresc files give a single take's range at a fixed gain);
  - the players' pitch: a real clarion at p is in tune within a few cents (URMP's clarinet
    parts).

### Step 3, only if step 2 fails: the shell reed with the oboe's recipe

The shell reed was rejected by ear (C-010 to C-012, "buzzy"). It ran one embouchure for all notes,
at a high lip force. The oboe's success came from a damped lip pad and a practised lip and breath
per note (docs/woodwind/OBOE_DEEP_REED_PLAN.md, O-157 on). The price is ~3 x the compute, and the
ff's 10-12 dB excess above 4 kHz is still to fix. Do not start it without the user.

## Rules for this work

- Ear gates:
  - Every step ends in a listening set the user hears before anything becomes the default:
    invented phrases that isolate the symptom (a soft held note per register; a p line in the
    clarion; a swell pp -> ff), and K. 622's Adagio in the room
    (`scripts/rooms/k622_adagio.py --fresh`).
  - Loudness-matched at -20 LUFS, except where the range itself is judged: those files keep
    their levels and say so.
  - Screen with `describe.py` / `audit.py` first.
- Every value carries a source. Each step's design numbers (margins, settle times) are named as
  design.
- **Studies keep their players:** `UNEVEN` / `UNPRACTISED` stay as they are, so the stored results
  of the crossing's and the marks' studies reproduce. A new rule gets a switch at 0 for them, as
  `even` has.
- An edit to `clarinet_player.py`, `clarinet.perform`, `air.perform`, the players' law or
  `fingers.py` needs the Rust player level and `player.json` re-frozen. An edit to `air.py` /
  `clarinet.py` re-fits the cached tuning and the loudness table (minutes to ~40 min): batch them.
- Changing the soft end moves the room's levels:
  - Re-run `scripts/rooms/wind_levels.py` (the gain is anchored at ff, so it should hardly
    move).
  - Then `scripts/rooms/k622_adagio.py --fresh`.
- Never delete a heard listening file without asking (K. 622's no-tongue Adagio, the room's
  sets). The Adagio's first recording awaits the ear; leave it in place, and write the new one
  beside it.
- Never edit `crates/` while a Rust batch runs. After a Rust edit, run
  `uv sync --extra digitize`. Never `git stash` around `uv run` (it rebuilds the engines from the
  stashed tree).
- Write each result into docs/woodwind/CLARINET_DEPTH_PLAN.md (a "The range" section), the
  plan's "Status", and CLAUDE.md's clarinet bullet.

## The paste-ready prompt

```
Clarinet: its dynamic range and the clarion's pitch at p, cheapest fix first. Read CLAUDE.md, then
docs/woodwind/CLARINET_RANGE_HANDOFF.md (the faults, what is known, the order, the rules), then
reports/rooms/k622_adagio/README.md "The pitch" and "The balance". Branch winds-rust, main folder.

Step 1, start then settle (player only): widen scripts/woodwind/clarinet_soft_probe.py hold to every
note and several seeds, build the per-note table of the softest breath that holds (whole notes judged:
no death or flip, in tune), put the rule in clarinet_player.py beside the evening (a Habits switch,
0 for UNEVEN / UNPRACTISED), freeze player.json and bring the Rust player level to the bit. Measure the
range pp to ff against Weinzierl's 33 dB and every note's pitch at the new soft steps. Make a listening
set (isolating phrases + K. 622's Adagio in the room, the old recording kept) and stop for my ear.

Then step 2, the lip as a live control (engine change, Python and Rust, bit for bit with no track): find
sources for how a lip moves the opening and stiffness first, then the per-note lip x breath map, a
practised lip per note that puts the clarion in tune at every dynamic, and the loud end. Stop for my ear
before anything is a default. Step 3 (the shell reed) only with me.
```
