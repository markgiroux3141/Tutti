# The reed alone, aimed at the closing edge (2026-12-04)

From [OBOE_EMITTER_HANDOFF.md](../../../docs/woodwind/OBOE_EMITTER_HANDOFF.md). `scripts/woodwind/oboe_reed_edge.py`
(the instrument) and `oboe_reed_edge_cone.py` (A#3's plain cone) wrote everything here. Probes only: no engine,
instrument or config change. `double_reed.simulate`'s source with hooks in its reed lines: every hook off is the
reference to the last bit (`check`, max |diff| 0). A held mf note (tongued, 1.8 s), scored on 0.6-1.6 s, or 0.25 s
after a hook's ramp ends (`@t0-t1`: the hook moved in once the note sounds, as Fable's `settled`).

The measures (`score`): `oboe_emitter`'s `coherent` / `align` / `fit_pulse` / `shape_stats` on the reed's flow at
the note's own pitch (YIN, unconstrained); the radiated top (4-16 kHz share of the harmonics, frame-wise f0); the
level three ways (radiated rms, the flow's h1, the loudness by BS.1770): **a darker note measures quieter in rms
and LUFS with the same fundamental** (the radiated pressure goes as w U), so the flow's h1 is the level that
doesn't count the top. The targets (`references.json`; the players' flows through our body, last session):

| note | fall (ms) model / Iowa mf / Phil mf | steepest fall (per period, p-p units) model / Iowa / Phil | top (dB) model / Iowa mf / Phil mf |
|---|---|---|---|
| A#3 | 0.08 / 0.39 / 0.28 | 50 / 16 / 7 | -22.2 / -45.7 / -53.0 |
| C4 | 0.05 / 0.21 / 0.29 | 45 / 11 / 9 | -20.3 / -37.3 / -44.7 |
| D4 | 0.10 / 0.17 / 0.20 | 32 / 13 / 14 | -26.8 / -32.5 / -46.7 |
| E4 | 0.13 / 0.20 / 0.21 | 33 / 14 / 12 | -18.6 / -39.1 / -45.9 |

## The answer: the edge is the fold, not the reed's motion

One period of today's A#3 (`t_period` in the session's scratch; the figure's numbers below): the slit closes
gradually (S from 0.75 to 0 S0 over ~0.5 ms), but the flow holds ~140 ml/s, even rising, until S is almost 0, then
drops in a few samples. As S shrinks the staple's pressure dives (dp from 0.2 to 2.4 p_M), the jet's speed
sqrt(2 dp / rho) rises and Bernoulli keeps the flow the tube demands. On the static law the flow
U = S0 (1 - x) sqrt(2 p_M x / rho) (x = dp / p_M) has a falling branch steeper than the staple's load line:

| note | S0 (mm^2) | smoothing (x S0) | zeta_eff = Z_c x max \|dU/d dp\| | fall (ms) |
|---|---|---|---|---|
| A#3 | 2.45 | 0.1 | 3.2 | 0.08 |
| C4 | 1.75 | 0.1 | 2.3 | 0.05 |
| D4 | 1.25 | 0.3 | 1.2 | 0.10 |
| E4 | 1.25 | 0.5 | 1.0 | 0.13 |
| G4 | 1.54 | 0.5 | 1.1 | 0.17 |

(Z_c = rho c / S at the staple's top, r 0.91 mm: 1.6e8 Pa s / m^3.) Past 1 the closure is a fold: the operating
point jumps shut whatever the reed's mass or damping; the kazoo notes are the deepest folds. And it holds itself:
a sharp edge launches a deep staple swing, which comes back as the next period's steep dp sweep.

## The candidates on A#3 (`s1`-`s10_*.json`)

(`s1_As3.json` predates the unconstrained pitch: its rows at "cents -50" were analysed at the wrong f0 and read
falsely dark; `s2_As3.json` reruns those variants. Its squeeze-film, contact and volume rows played within the old
search and stand.)

| family | variants | result |
|---|---|---|
| (b) the reed can't follow | dp 0.05-0.16 ms, fr x0.5-0.9, dm x2-16 | edge unchanged (fall 0.05-0.17, steepest 40-50, top -20 to -22); dp >= 0.13, dm >= 5 silent (ramped in too) |
| (b) squeeze film (g ~ 1/h^3) | g_ref 3e3-3e5 1/s at h 0.05-0.3 S0 | the smooth minimum (S bottoms at 0.02-0.03 S0, no plateau) but the flow still drops in a few samples; top -23 |
| (a) soft progressive contact | k 1-10 x w_r^2 from 0.1-0.3 S0, with damping, without the wall | edge unchanged (steepest 35-50, top -21.6 to -23.3) |
| (c) flow-area low-pass (non-physical) | 0.05-0.3 ms | **0.1 ms: fall 0.29, steepest 22, top -31.2, flow h1 unchanged, -54 c**; 0.05: top -26.7; >= 0.13 silent, ramped in too |
| slit viscosity (Poiseuille, w 5.5 mm) | l 1-64 mm, share 0-1 | l 8 mm: fall 0.22, top -25.7, -1 dB h1; 12 mm: -25.9; >= 16 silent or squeak |
| jet inertia (unsteady Bernoulli) | l 0.5-32 mm | fall to 0.15 but brighter (top -18 to -21); 32 mm silent |
| (d) the reed's channel as a duct | 5-20 mm x 4-10 mm^2, the lumped volume reduced | brighter (top -13.8 to -21.7): the volume is the slit's high-frequency shunt |
| (d) the reed's volume | x0.15-2.5 | smaller: brighter (-12 to -17); larger: -25 at x2, -45 c |
| (d) the staple's wall loss | x2-16 over 25-50 mm, x2-3 whole bore | edge unchanged; x4 near the reed or x3 whole: silent |
| stiffer reed at the same zeta | p_M x1.2-2 with k_s on the zeta line | silent (gamma too low) |

**No reed-side mechanism moves A#3's edge while it plays in today's regime.** What softens the edge either leaves
the flow's fold in place (the reed's dynamics, the contact, the squeeze film: they reshape S near 0, not the flow),
or stops the note. The non-physical low-pass is the furthest the loop goes: 0.29 ms, top -31 dB, the flow's
fundamental intact.

## The regime has the edge (`s4_settled.json`, `s8_levels.json`, `seeds.json`)

Fable's settled states (`oboe_darkness.SETTLED`: the opening pinched, the lips' damping up, moved after the note
speaks) close like the players, three seeds alike, the describer "note" / "onset" only:

| note | state (k_s, p_M, damping, f_r x) | top | fall (ms) | steepest | flow h1 | LUFS | cents |
|---|---|---|---|---|---|---|---|
| A#3 | today | -22.2 | 0.08 | 50 | 0 | 0 | -30 |
| | 3.0, 0.8, 2, 1 (S0 0.65 mm^2) | **-39.8** | **0.23** | **13** | **-13.5 dB** | **-11.8 dB** | +16 |
| | lp 0.1 ms (non-physical) | -31.2 | 0.29 | 22 | 0.0 | -4.9 | -84 |
| C4 | today | -20.3 | 0.05 | 45 | 0 | 0 | -2 |
| | 2.2, 1.3, 1, 1 (S0 1.03 mm^2) | -26.8 | 0.26 | 22 | -7.6 | -4.4 | +8 |
| D4 | today | -26.8 | 0.10 | 32 | 0 | 0 | -3 |
| | 1.5, 1, 4, 1.25 (S0 0.83 mm^2) | -27.3 | 0.21-0.32 | 19 | -4.7 | -4.8 | -1 |
| E4 | today | -18.6 | 0.13 | 33 | 0 | 0 | +7 |
| | 1.5, 1, 4, 1 (S0 0.83 mm^2) | **-39.0** | **0.24** | **17** | -3.5 | -4.4 | -2 |

(Iowa mf -> ff is 0-5 dB of level.) E4 reaches Iowa's edge and top for about Iowa's mf step; C4 and D4 get the edge
with part of the top; **A#3 gets the edge only 12 dB down**: the pinch lowers zeta (~ S0 / sqrt(p_M)) and the flow
(~ S0 sqrt(p_M)) together. The flow-side hooks don't carry across notes: lp 0.1 silences C4 and D4, viscosity 8 mm
D4 and E4.

## A#3's cone: the harmonicity decides whether a slow edge is accepted (`cone.json`)

The A#3 cell on the main oboe's fitted cone, hooks ramped in once it sounds. Out of the window (f2/f1 2.000, the
designed A#3's 1.992), lp 0.2-0.3 ms mostly silences or flips it; **in the window (2.013) it plays with the players'
edge**: gamma 0.37, lp 0.2 / 0.3 ms: fall 0.29 / 0.39 ms, steepest 12 / 10, top -40 / -45 dB (the reed no longer
shuts; 50-70 c flat). On the instrument A#3 is 1.992, C4 2.000, D4 2.001, E4 2.007, and their 2nd and 3rd
impedance peaks stand 4-5 dB over the 1st (A#3 169.7 / 173.8 / 174.3 dB). The reed's volume moves the harmonicity
(x0.5: A#3 2.001, C4 2.011) but removes the slit's shunt and brightens; the instrument's harmonicity wasn't moved
cleanly here.

## Listening (`listen/`, whole notes, -20 LUFS, dry)

`<note>_0_today`, the hooks, `_mf_z_iowa`, `_mf_z_philharmonia`:
- `As3_1_flow_lowpass_0.1ms` (non-physical, 54 c flatter than today), `As3_2_slit_viscosity_8mm`,
  `As3_3_pinched_damped` (the edge, 12 dB down before the loudness match);
- `C4_1_slit_viscosity_8mm`, `C4_2_pinched`;
- `E4_1_flow_lowpass_0.1ms`, `E4_2_pinched_damped` (Iowa's edge and top).

The pinched files are Fable's settled states held (the same states as `oboe_emitter/listen_early/`'s
`_c_settled_with_tongue`, moved later here).

**The user's ear (2026-12-04):** the pinched files darken audibly, "although there is some jankiness due to the
notes needing to settle" (the move at 0.2-0.45 s). Wanted: the most robust version. Paused for a spike on a deeper
reed and mouth simulation first: if the deep flow at closure isn't the fold assumed here, the pinch isn't needed.
On `oboe_emitter/listen_early/*_c_settled_with_tongue` (the move with the tongue, over 50 ms): "quite good
actually": the adoption route after the spike (`docs/fable/HANDOFF_OBOE_SETTLE_ADOPT.md`'s status);
the spike: `docs/woodwind/REED_MOUTH_DEEP_PLAN.md`.

## Options (the user's call; nothing changed, no cache invalidated)

1. **C4-E4: the lipped opening as the mf embouchure** (no engine change; Fable's
   [HANDOFF_OBOE_SETTLE_ADOPT.md](../../../docs/fable/HANDOFF_OBOE_SETTLE_ADOPT.md), moved with the tongue as
   `oboe_emitter early` found). The edge comes with it: S0 0.83 mm^2 on D4 / E4 (k_s x1.5 at p_M 13 kPa), 1.03 mm^2
   on C4 (k_s x2.2, p_M 16.9 kPa), the lips' damping 12,000 1/s on D4 / E4 (x4). Physical reading: a tight
   embouchure closes the slit under the lip (Grothe's bassoon thesis, Sec. 4.3,
   `cache/woodwind/sources/oboe/experimental investigation of bassoon acoustics.pdf`: the closing pressure proportional to the slit
   height under the lip; "tight embouchures, with small slit heights, are required to play softly"); Almeida et
   al. 2007's ~2 mm^2 is the free reed's. The values themselves: `design: searched` (Fable's frontier), not
   measured. Gate: the user's ear on `listen/E4_2_pinched_damped` and `oboe_emitter/listen_early/`.
2. **A#3 (and C4): the tube first.** The loop takes a slow edge only with the low notes' f2/f1 in the window
   (~2.01; the cone above) and, by Fable's lead, upper peaks nearer a measured oboe's (Almeida 2016 Fig. 7, a
   YOB-441: ours 5-9 dB taller at 1.5-2.6 kHz). Numbers: A#3 f2/f1 1.992 -> ~2.01, C4 2.000 -> ~2.01, f1 held.
   The tube re-fit (`oboe_design`'s `harm2_c`; DIFFERENTIABLE_TUNING_PLAN.md RT0) re-keys the oboe's caches (fits of
   minutes to ~40 min). A cheaper probe first (one session, no cache touched): a bore perturbation near the reed
   that moves A#3's f2/f1 into the window with f1 held, then the settled state and the low-pass on it, on the
   instrument.
3. **The smooth minimum alone: squeeze-film damping on the closing blades** (Reynolds' squeeze film,
   F = mu W L^3 / h^3 dh/dt: mu 1.81e-5 Pa s, W 5.5 mm (Almeida et al. 2002), L the blades' overlap at the tip, 1-2 mm
   `provisional: model knowledge`). It gives the players' smooth bottom (no flat plateau) and leaves the tone
   (top -23 vs -22): fidelity, not the kazoo. Not now.

Not recommended: the slit's viscosity (partway on A#3 at l 8 mm, silences D4 / E4), the jet's inertia (brighter),
the reed's channel as a duct (brighter), the staple's loss (nothing until silent), the reed's mass / damping /
contact (no edge).
