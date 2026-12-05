# Handoff: the reed's leak, then the settled embouchure (2026-12-05)

Written by Claude Opus 5.5 at the end of the reed-deep spike, for a fresh session. Read first:
[REED_MOUTH_DEEP_PLAN.md](REED_MOUTH_DEEP_PLAN.md)'s Status and `reports/woodwind/reed_deep/README.md`
(the spike's numbers), `reports/woodwind/oboe_edge/README.md` (the probe tool and its scores) and
[../fable/HANDOFF_OBOE_SETTLE_ADOPT.md](../fable/HANDOFF_OBOE_SETTLE_ADOPT.md) (step 2).

## Where things stand

The oboe's low notes sound like a kazoo because the reed's flow drops to zero in a few samples, where real
players' flow closes over 0.2-0.4 ms (A#3: model 0.08 ms, Iowa 0.39, Philharmonia 0.28). The cause is the
**fold**: the static flow law against the staple's load (zeta_eff = Z_c max |dU/d dp| = 3.2 on A#3; above 1 the
flow snaps). The spike tested the flow and the reed in depth and ruled them out:

- resolved 2D Navier-Stokes through the closing slit: a free tip snaps like Bernoulli (47 against 51 us);
  a lip-flattened tip moves the fold to a 60-120 um gap (zeta_eff 3.0-3.8) instead of removing it;
- the water film between the blades: no edge;
- a played reed's slit (Almeida 2002 Fig. 10) shuts at our pace (155-186 us from half open; ours 125-135 on
  E4): the slit's motion isn't the difference, the flow on it is.

What works already: the **settled embouchure** (the lips settle to a pinched, more damped cell once the note
sounds) gives the players' edge fully on E4 (fall 0.24 ms, top -39.0 vs Iowa 0.20 / -39.1) and partly on C4-D4;
A#3 only 12 dB down. The user approved it by ear on 2026-12-04, held until the spike reported. **The spike has
reported: the flow won't do it, so the settled embouchure is needed.**

One real feature the engine lacks: **the real reed leaks.** Almeida, Vergez & Causse 2007 (Sec. III, Fig. 13;
`data/datasheets/almeida_2007_fig13.csv`; `reed_deep_real.py curve`): once the blades touch, the flow levels off
at ~9 % of its peak (27 ml/s at 46 kPa rising, 22.6 at 33 falling) through narrow channels between the blades
that never close ("like rigid capillary ducts"), growing as dp^1/2. That is a constant leak area in parallel
with the slit, ~0.10 mm^2 on the bare reed (~3 % of its S0). Our flow is exactly zero while the slit is shut: a
hard corner at every closing, a plausible source of buzz in the top. Whether the lips close the leak is not
measured anywhere.

## Step 1: the leak probe (an hour or two; probes only)

1. Add a hook `lk:share` to `scripts/woodwind/oboe_reed_edge.py` (the `wf` hook is the template: the
   generated `double_reed.simulate` source, every hook off = bit for bit, `check` must still pass). The leak
   area is `share x S0` (S0 the note's slit at rest), added to the slit's effective area in the flow line only
   (`q = (se + S_lk) sqrt(2 dp / rho)` with the staple's recovery on the total), never in the reed's force or
   contact. Source the value: the bare reed's ~0.03 S0 (Almeida 2007, above); bracket 0.01-0.05 for the lips
   (`provisional: model knowledge`, the lips may seal part of it).
2. Before running, time one `screen` run and estimate the sweep from that rate.
3. Screen A#3, C4, D4, E4 at mf on 3 seeds: `today`, `lk:0.01`, `lk:0.03`, `lk:0.05`, and the leak on the
   settled cell (the darkness study's settled values, `reports/woodwind/oboe_darkness/README.md` "The settled
   states from a tongued attack", as `ks:`/`dm:`/`pm:`/`fr:` hooks). Score as before (`score`: fall, top, near_min, level by h1,
   pitch by YIN) against Iowa and Philharmonia (`refs`), and the whole note with `describe.py` / `audit.py`
   (squeaks, wobble, notes that stop speaking).
4. Check against reality: the near-minimum shape (`near_min`) and the top against the players'. The inverted
   players' flows are AC (the radiated pressure has no DC), so their floor can't be read directly; their
   minimum's roundness can.
5. Report with numbers and render a small loudness-matched listening set (-20 LUFS, invented phrases that
   isolate the low notes) for the user. **Nothing in `double_reed.py` changes in this step.**

If the leak helps by ear, it becomes a reduced law for `double_reed.py`: options with numbers to the user first
(both engines and Rust within 1e-9, the oboe's caches re-fit: minutes to ~40 min), the user's go.

## Step 2: build the settled embouchure

Follow [../fable/HANDOFF_OBOE_SETTLE_ADOPT.md](../fable/HANDOFF_OBOE_SETTLE_ADOPT.md) (the move over ~50 ms when
the tongue lets go; robustness on slurs, re-attacks, the breath +-5 %, the grid's neighbours), with the leak in it
if step 1 adopted it. A#3 is short of the edge there too (its tube's harmonicity, f2/f1 1.992): report it,
don't force it.

## Rules

Branch from main (the spike is on `spike/reed-deep`, merged or not as the user says); commit only when the user
says. Every value sourced or tagged. Targeted tests only (`tests/woodwind/test_oboe*.py`,
`tests/woodwind/test_reed_rust.py` if an engine changes). Patch scripts: `encoding="utf-8"`, `newline="\n"`.
Batch cache-invalidating edits (`double_reed.py`, `oboe.py`). Stop any Python that imported `tutti_engines` before
syncing.

## Paste-ready prompt

```
The oboe after the reed-deep spike. Read docs/woodwind/OBOE_LEAK_HANDOFF.md first, then the
files it lists.

The spike showed the kazoo isn't the reed's flow (resolved 2D flow snaps like Bernoulli) but
the embouchure regime, and found one real feature our reed lacks: the real double reed leaks
~9 % of its peak flow through the shut blades (Almeida 2007), where ours shuts to exactly zero.

Step 1: add a leak hook (lk:share, the leak area share x S0 in parallel with the slit, flow line
only) to scripts/woodwind/oboe_reed_edge.py, check it's bit for bit when off, time one run, then
screen A#3, C4, D4, E4 at mf on 3 seeds (today, lk 0.01 / 0.03 / 0.05, and the leak on the
settled cell), scored against Iowa and Philharmonia and the describer. Report with numbers and a
loudness-matched listening set; change nothing in double_reed.py.

Step 2, after my ear: build the settled embouchure per docs/fable/HANDOFF_OBOE_SETTLE_ADOPT.md
(with the leak if adopted). Work on a new branch from main, commit only when I say, every value
sourced or tagged provisional.
```
