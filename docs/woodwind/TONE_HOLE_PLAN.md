# The tone holes: each hole's own physics, and the open holes heard by each other (TH0-TH5)

Written 2026-12-06, after the user asked how accurately the clarinet's and the oboe's tone holes are simulated.
It covers the reed instruments on `air.py`'s bore (the clarinet, the oboe, the chalumeau). The flute's holes
(`jet.py`, Dickens's model) are out of scope; they could share the result later.

## Status

- 2026-12-06: written; nothing built.

## In short

- **What the holes get right today.** Each hole is a side branch at its measured or designed position, with its
  own radius and chimney:
  - the open hole's mass (the chimney plus 0.7 b at each end);
  - radiation from its outer end;
  - Bernoulli's jet loss;
  - the chimney's viscous loss;
  - the open area as the curtain under a moving finger or pad;
  - a closed hole adds its chimney's volume to the bore.

  On the clarinet this matches UNSW's measured clarinet: resonance frequencies within a few Hz on every fingering,
  the vented first peaks within 0.1-1.5 dB (WOODWIND_PLAN.md, "The clarion's attacks").
- **What doesn't match.** The oboe's open-hole fingerings are too resonant above the holes' cutoff (about
  1.5 kHz), relative to the first peak:
  - by 5-9 dB against the measured Strasser (B3-G4) and a YOB-441 with every key up;
  - by +3 to +7 dB at 2-3 kHz in the overnight check (OBOE_REED_RESPONSE_PLAN.md, Option 1);
  - while Bb3, with every hole shut, matches five measured Howarths to 1.9 kHz
    (reports/woodwind/oboe/low_body/README.md).

  The excess appears only when holes are open.
- **What has already been ruled out** (low_body, the overnight runs):
  - more wall loss or chimney loss: it lowers the first peak as much as the upper ones, so the ratio doesn't move
    inside physical ranges;
  - the outer end correction scaled uniformly from 0.6 to 0.85 b: within 0.5 dB, about 0 c;
  - the holes' radiation resistance down to 0.1 x: under 2 dB.
- **What is left is physics the model leaves out:**
  1. **External interaction (the main item).** An open hole's radiated sound reaches its neighbours' outer ends
     and pushes back. A 1D lattice of independent branches can't do this. The low_body report points at it, and
     Lefebvre, Scavone & Kergomard 2013 put it at 3-7 dB above the cutoff (the figure as our report quotes it;
     TH0 checks it against the paper).
  2. **Each hole's own end corrections.** The inner and outer corrections depend on the hole's radius relative to
     the bore (delta = b / a) and on its chimney (Dalmont et al. 2002; Lefebvre & Scavone 2012). Today every hole
     gets 0.7 b at both ends.
  3. **The hole's series mass.** A hole also has a small negative mass along the bore (Keefe 1982 / 1990). It
     shifts resonances by cents and moves the cutoff a little. Today the hole is a shunt only.
  4. **The pads.** Raised pads change the outer end correction (Dalmont et al. 2002). Today the curtain area
     carries all of it.
- **Is it worth doing?** Yes for item 1. The repo's own evidence points at it, and it is cheap to test first in
  the frequency domain, against measurements we already have, without touching any cached fit. Items 2-4 are
  correctness polish: mostly cents, which the tuning absorbs. They ride along because they live in the same
  function.
- **Will it sound more accurate?** Only if the impedance gets closer to the measurements; TH1 is that gate.
  - **What it would change:** the upper partials of every note with holes open, where the oboe is too bright
    against real players (fable/HANDOFF_OBOE_DARKNESS.md).
  - **What it won't fix,** already shown overnight: the oboe's register choice or its h1 excess on E4-E5. Those
    are the reed's.
  - **The clarinet:** its upper peaks above the cutoff were never compared with UNSW's (only the first peaks
    were). TH1 does that first, so its share is unknown today.
  - **A caution from overnight:** bringing the upper peaks down with an oversized wall loss (`hf:8`, also 6 dB too
    low on Bb3) left the oboe's top 25-33 dB under Iowa. The fix has to be the right physics, not just less top.

## The physics

### 1. External interaction

- **The law.** The outer end of open hole i sits in the near field of every other open hole j (and of the bell).
  As monopoles in free space (Pierce, "Acoustics", ch. 4: the textbook field of a point source), the added
  pressure at i is:

  p_ext,i = sum over j != i of (rho / (4 pi d_ij)) dU_j/dt (t - d_ij / c)

  - In the frequency domain the mutual impedance is Z_ij = j omega rho e^(-j k d_ij) / (4 pi d_ij).
  - The hole's own term stays its present radiation.
  - TH0 checks whether Lefebvre et al. 2013 use exactly this (free field, or a correction for the body's
    cylinder) and adopts their form.
- **The distances d_ij.**
  - The axial separations come from the geometry: Moers & Kergomard's Table 1 for the Y250, the designed oboe's
    hole positions.
  - The holes' azimuths around the body (thumb holes and side keys sit around the tube) aren't in our sources.
    Until a source or the user's clarinet (CLARINET_MEASUREMENTS_PLAN.md) gives them they are
    `provisional: model knowledge`, with d_ij measured over the body's outer surface.
  - The bell's mouth is a source too, at its own position.
- **Closed holes** carry no outer flow, so they drop out of the interaction by themselves.
- **In the time stepping.** The chalumeau's top holes are about 13 mm apart (`chalumeau.tune`), which is 3.6
  samples at 96 kHz. The clarinet's and the oboe's closest pairs are read from their geometry in TH1. If every
  coupling is delayed by at least a few samples, it can be explicit:
  - a short history of each hole's outer flow;
  - a fractional delay (linear interpolation);
  - a difference for d/dt.

  The 1 / d gain is largest for the nearest pair, so stability has to be checked (TH2).

### 2-4. Each hole's own terms

- **The inner end correction t_i(delta)** replaces 0.7 b. It is a polynomial in delta from Dalmont et al. 2002,
  refined by Lefebvre & Scavone 2012 from finite-element runs.
- **The outer end correction t_o:**
  - for an open hole, on a cylinder's wall, with its chimney;
  - for a pad at height h, by the same papers' pad formula.
- **The series mass t_a(delta)** goes as an added (negative) mass in the cell that holds the hole, split by the
  hole's weights the way its shunt is split today.
  - With dx = 4 mm and t_a a fraction of a mm, the cell's mass changes by a few percent.
  - The Courant margin (0.9) has to be re-checked.
- **A closed hole** has its own small series and shunt masses besides its volume (same papers). They are included
  if TH0 finds them non-negligible at our hole sizes.

**No coefficient is written here.** TH0 transcribes each one from its paper or from open code, with its source,
before any code uses it.

## The code today

The hole law is written out separately in nine places, which TH1 replaces with one function:

- `air.simulate`;
- `double_reed.simulate`;
- `reed_rust._tube` and `crates/tutti-woodwind/src/reeds.rs` (`rho_outer` is one scalar for all holes);
- `oboe_design.input_impedance`;
- `scripts/woodwind/clarinet_impedance_check.py`;
- `scripts/woodwind/oboe_low_body.py`;
- `scripts/woodwind/oboe_radiation.py`;
- `tutti/woodwind/fable/reeds.py`.

`oboe_design.input_impedance` solves a tridiagonal system from the bell up. The interaction adds a dense block
between the open holes' nodes, so it becomes one small dense solve per frequency (about 160 nodes on the oboe).

## Steps

### TH0: the sources (cheap; no code)

- **What to transcribe,** each formula with its paper, equation and range of validity (delta, t / b) into a
  table here:
  - the inner, outer and series corrections, open and closed;
  - the pad's correction;
  - the mutual radiation law.
- **Where from:**
  - Dalmont, Nederveen, Dubos, Ollivier, Meserette & te Sligte, "Experimental determination of the equivalent
    circuit of an open side hole: linear and non linear behaviour", Acta Acustica 88 (2002);
  - Lefebvre & Scavone, "Characterization of woodwind instrument toneholes with the finite element method",
    JASA 131 (2012);
  - Lefebvre, Scavone & Kergomard, "External tonehole interactions in woodwind instruments", Acta Acustica 99
    (2013);
  - Keefe, "Woodwind air column models", JASA 88 (1990);
  - Lefebvre's McGill thesis (open);
  - OpenWInD (Inria, open source), whose tone-hole code is expected to implement some of these (verify; its
    baroque-oboe paper, hal-02984478, is still unread per low_body).
- **Walled papers:** the user fetches them (each URL alone in a code block).
- **Done when** every coefficient has a source, or the term is dropped.

### TH1: the frequency-domain test (the gate; no cache touched)

- **The shared function.** One function returns each hole's terms for a geometry and a set of open areas:
  - `l_in`, `l_out` per hole, the series mass, the viscous terms;
  - the mutual matrix.

  Its switches all start off: off reproduces today's numbers bit for bit (a test).
- **Where it lives.** In a new module, so that `air.py` and `double_reed.py` don't change yet; editing them
  re-fits every cached tuning. The two impedance checks and `input_impedance` call it.
- **The comparisons,** each term alone, then together:
  - **the clarinet:** every fingering against UNSW's measured clarinet, up to 4 kHz this time (the peaks above the
    cutoff, not only the first two);
  - **the oboe:** Bb3 against the five Howarths (absolute), E4 and B3-G4 against the Strasser, every key up
    against the YOB-441 (the `imp` check in `scripts/woodwind/oboe_register.py` and `oboe_low_body.py`'s `fig7` /
    `ps`);
  - **the reports:** per band (150-1200 / 1200-2000 / 2000-3000 Hz, as the overnight check), the peak frequencies
    in cents, and the upper peaks' level relative to the first.
- **The predictions that test it:**
  - Bb3 (every hole shut) barely moves;
  - the open fingerings' 2-3 kHz peaks come down relative to the first;
  - the measured curves' irregular upper peaks ("a lattice above its cutoff when the holes interact", low_body
    2c) appear.
- **Gate.** A term goes on only if it moves the model toward the measurements on several fingerings and both
  instruments without moving the first peaks' frequencies more than retuning can absorb.
  - If the interaction leaves the oboe's upper peaks within 2 dB of today, the lead is falsified and this plan
    stops there, with the result recorded.
- **Cost:** the existing checks' run times (measure before calling it quick) plus a day of code.

### TH2: the time-domain engine (only the terms that passed TH1)

- **The Python references.** In `air.simulate` and `double_reed.simulate`, behind switches. Off means bit for bit
  as before (the existing tests).
  - This is the batch of cache-invalidating edits: the edits to `air.py` / `double_reed.py` go in at once.
- **The Rust port.** The same terms in `reeds.rs` (`reed_rust._tube` passes them in), with
  `tests/woodwind/test_reed_rust.py` extended to agree with the references (hard rule).
- **Checks:**
  - the engine against its frequency domain: the `td` probe of low_body, within 0.1-0.6 dB as today;
  - stability: every fingering held 2 s, pp to ff, no growth;
  - the Courant margin with the series mass.

### TH3: retuning (expensive; estimate first)

- **The clarinet:** refit its one tuned value (the mouthpiece's length) and run `survey` (every note against equal
  temperament). Its pitches remain predictions of the measured Y250.
- **The oboe:** its holes are *designed*, and today's design compensates the old hole law, so the design fit
  (`oboe_design.design` / `loop`) re-runs on the new law. Then the embouchures (`most_secure`) and the frozen
  `config/woodwind/oboe.json`.
- **Before starting:**
  - estimate each refit from its logged rate (CLAUDE.md: minutes to about 40 min a cache; the oboe's design loop
    longer);
  - tell the user the total;
  - pin BLAS to one thread if another job is running.

### TH4: the played check, then the ear

- **Screen** with `describe.py` / `audit.py`: no new squeaks, warbles or flips; whole notes, pp / mf / ff.
- **The numbers:**
  - K. 622 still 508 of 508 in tune;
  - the oboe's notes in tune and secure;
  - the tone bands (1.5-4 / 4-8 / >8 kHz) against Iowa MIS, per note: the open-hole notes should move toward
    Iowa, and Bb3 / the clarinet's low E3 shouldn't move.
- **For the user,** at -20 LUFS, old against new:
  - an invented phrase that walks from all-closed notes into many-holes-open notes (the symptom isolated);
  - then K. 622 and K. 314.

### TH5: adopt or record

The user's call: options with numbers (options-before-model-changes). Either way:

- if heard as better, it becomes the default, and the worse renders are deleted;
- otherwise the result is recorded here and in the clarinet / oboe plans, with the switches kept off.

## Risks

- **Retuning can hide a gain.** The oboe's design may re-learn around the new law and land where it is today. So
  TH1 judges the tube before any refit, and TH4 judges the tone after.
- **The interaction may need the body's diffraction** (holes on a cylinder, not in free air). If the free-field
  form overshoots the measured curves, TH0's paper form decides; nothing is fitted to close the gap.
- **The azimuths are provisional** until sourced. TH1 reports how much d_ij's uncertainty moves the result
  (axial-only distances against the provisional around-the-body ones).
- **None of this touches the oboe's open reed questions** (OBOE_REED_RESPONSE_PLAN.md, "What is left").
