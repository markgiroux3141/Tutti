# Bassoon physical modelling: the C3 pianissimo cliff

**Technical handoff for Claude Code — December 2026**  
Scope: diagnose the existing simulation and identify physically plausible changes that enable soft, stable fundamental-register playing. This is a research and experiment plan, not a validated solution or a specification for an uninspected codebase.

## 1. Problem statement and working hypothesis

The simulation uses airflow through a vibrating double reed coupled to a conical bore with tone holes. On many notes, pp occurs in a very narrow blowing-pressure interval. This is manageable numerically. On certain notes, notably C3, the second and third bore impedance peaks exceed the fundamental peak. The simulated reed goes from silence to a high-amplitude, beating/closing state that sounds ff, with no obvious intermediate pp state. Similar difficulty has been observed in artificial-mouth work according to the project owner. Actual waveforms, code, impedance magnitudes and measured output levels have not been supplied.

**Main hypothesis:** the issue is not necessarily insufficient pressure precision. The coupled system may undergo a subcritical oscillation onset, a register transition, or a finite-amplitude instability. Embouchure changes may alter the nonlinear characteristic, stabilize a different branch, or reduce acoustic power on a beating-reed branch. The missing control may be a combination of mean pressure, preloaded aperture, mechanical compliance/damping, reed geometry and acoustic loading.

Do not solve this with a post-output volume knob, automatic gain normalization, or arbitrary per-note resonance attenuation. Those can hide the problem but cannot explain soft physical oscillation. Temporary nonphysical parameter changes are useful as diagnostic experiments only.

## 2. Bifurcation and mode competition

![Supercritical and subcritical onset](diagrams/01_bifurcations.png)

Figure 1. Schematic amplitude branches from a scalar normal form, not bassoon measurements. Stable branches are solid; unstable branches dashed. At a subcritical onset, slowly raising pressure can yield a finite jump; lowering pressure from an established note can reach a different extinction threshold. Real multimode systems can be more complicated.

For a scalar illustrative normal form,

```text
 dA/dt = mu*A + beta*A^3 - eta*A^5,   eta > 0
 mu ~ Pmouth - Pthreshold
```

A negative cubic coefficient can produce continuous onset; a positive one can produce a stable finite-amplitude branch and an unstable small-amplitude branch. This is a conceptual amplitude model, not a proposed replacement for the physical reed.

C3 at A4 = 440 Hz has harmonic frequencies 130.81, 261.63 and 392.44 Hz (the third is the harmonic twelfth, approximately G4). Use measured/simulated peak locations, not these ideal harmonic frequencies, to quantify bore inharmonicity.

![Illustrative impedance peaks](diagrams/02_impedance.png)

Figure 2. Hypothetical C3 impedance magnitude. Measure the complex input impedance, including phase and damping, at the actual model's reed/bocal reference plane. Peak heights alone cannot establish which mode is unstable. The second and third harmonics may be components of a normal C3 waveform, not separate registers.

Dalmont et al. [1] discuss a two-mode conical resonator in which relative modal admittances and the nonlinear flow characteristic govern onset. If the octave peak exceeds the first, the desired fundamental branch can be connected to the octave branch and appear abruptly, despite a different fundamental branch bifurcating directly. This is particularly relevant to the reported symptom, but saxophone results do not prove the same mechanism in a double reed. The third mode and reed dynamics should also be considered.

Useful distinction: (a) fundamental branch with a finite-amplitude onset, (b) octave/twelfth instability first, followed by register switching, (c) an existing quiet branch missed by the initial conditions or ramp protocol, (d) numerical artifacts, (e) a high internal amplitude but relatively low radiated power. Several can coexist.

## 3. Bassoon-specific experimental evidence

Grothe and Baumgart (2015) [2] report artificial-mouth tuning experiments. Their Figure 6 describes C3 and a near-flat in-tune lip-force versus mouth-pressure relationship in the interval 3.2–4 kPa. This is evidence of unusual tuning behavior for this particular note; it is **not** a measurement of a Hopf bifurcation or a universal pressure cliff. The article's example uses a synthetic reed and its C3 reference is about 131.7 Hz, not exactly the A440 value above.

Grothe's Vienna Talk paper (2015) [3] provides more detail on artificial playing: an artificial lip on a rigid tooth-like support with cellular rubber and a glycerin-filled balloon intended to reproduce dynamic lip behavior. The experiments found in-tune sustained states across the range of five bassoons, varying blowing pressure and lip force while controlling pitch (about ±5 cents). The pressure range considered was roughly 1–9 kPa. This supports testing a passive mechanical embouchure before assuming a human-only active feedback mechanism. It does not establish that the exact C3 pp behavior in our model is reproduced by those experiments.

The prior chat included approximate C3 force/pressure digitizations from Figure 6. They are not included as calibration data here because the figure could not be independently retrieved in full during packaging. Consult the original plot if actual values are needed. Force from an experimental one-sided lip apparatus is not directly interchangeable with a simulated per-blade force.

**Practical translation:** establish the note first, then reduce the mean blowing pressure while adjusting lip preload to preserve tuning. Also approach from silence to distinguish attack from sustain. Scan the two-dimensional operating region, rather than searching along pressure alone.

![Parameter space exploration](diagrams/03_parameter_space.png)

Figure 3. A schematic operating map with a hypothetical in-tune trajectory. No actual lip forces, pressure thresholds or stability regions are inferred by the diagram.

## 4. A beating reed is not necessarily loud

For a simplified Bernoulli valve (positive pressure drop),

```text
 U = Cd * w * max(h, 0) * sqrt(2*dP/rho)
 dP = Pmouth - Pbore
```

`U` is volume flow (m³/s), `w` effective slit width (m), `h` total aperture (m), `rho` density (kg/m³), and `Cd` a dimensionless discharge factor. The closing reed may periodically touch even at quiet dynamics. Reduce available aperture with lip preload and the admitted flow can become much smaller while retaining closure. Whether this reduces sound depends on the coupled pressure/flow phase and radiation, not mean flow alone.

![Illustrative beating reed waveforms](diagrams/04_beating_reed.png)

Figure 4. Two hypothetical beating apertures, with different peak openings; neither trace is measured. Track closure fraction, contact velocity, flow and radiated SPL separately. Do not classify pp or ff solely by the occurrence of closure, displacement amplitude, or an internal pressure reading.

Compute acoustic power at the bore input as `mean(p_ac * U_ac)` where appropriate. This is not necessarily radiated power: some energy is dissipated. Prefer the sum of radiated power across tone holes and bell (with mutual interactions if modeled), or calibrated microphone pressure at a defined location. For relative microphone SPL use `20*log10(p_rms/p_rms_reference)` after removing DC. Keep audio playback gain constant. A quiet sustained fundamental need not correspond to arbitrarily small internal motion.

## 5. Model the embouchure as mechanical impedance

![Coupled physical model](diagrams/05_coupled_system.png)

Figure 5. Proposed model boundary and candidate extensions. The actual implementation may already include some blocks; audit the code first.

A simple single-effective-mode reed model, defining `x` positive in the closing direction:

```text
 m*x_ddot + r*x_dot + k*x = S_eff*dP + F_lip - F_contact
 h = max(h_free - x, 0)
```

`x` is total closure coordinate here; if two explicit blades move symmetrically, the total gap change is the sum of their displacements. `m` in kg, `r` in N·s/m, `k` in N/m, effective pressure area `S_eff` in m². Avoid counting static preload twice if `h_free` is already adjusted by embouchure. Use the correct reed-channel pressure distribution if available, not necessarily the bocal pressure alone.

Expose or identify these controls:

| Parameter | Physical meaning |
|---|---|
| Free/preloaded gap | Equilibrium opening before acoustic excitation (m) |
| Lip preload | Mean compressive force (N) |
| Effective stiffness | Reed and lip elasticity (N/m) |
| Effective damping | Mechanical energy loss (N·s/m) |
| Effective mass | Vibrating blade and coupled tissue mass (kg) |
| Contact location / extent | Changes effective unsupported blade length and modal response |
| Contact compliance | Blade-to-blade collision stiffness and dissipation |
| Lip compliance / inertia | Dynamic mechanical impedance, rather than static force only |

First sweep static aperture/preload and damping/stiffness independently to learn sensitivities. Then consider a compliant lip contact or an extra mass-spring-damper state; make contact unilateral if the tissue can disengage. A lip-position change may modify mass, stiffness and pressure area together. Side compression may also change slit geometry. Do not assume all control parameters are independent in a real reed.

One diagnostic phenomenological model uses amplitude-dependent damping:

```text
 F_damp = (r0 + r2*(x - x_equilibrium)^2)*x_dot
 r0 >= 0, r2 >= 0
```

Here `r2` has units N·s/m³. This damping dissipates nonnegative power and may suppress large excursions more than small ones. It is a testable hypothesis, not established bassoon lip physiology. It may merely lower the amplitude of a large branch rather than make onset supercritical. Try displacement/contact-dependent damping referenced to a physical lip geometry if supported by the code. Compare linear and nonlinear versions, keeping the measured small-signal reed resonance/damping as comparable as possible.

## 6. Upstream acoustic impedance (mouth and vocal tract)

A prescribed DC pressure reservoir may omit an acoustic feedback path. The mouth has a finite frequency-dependent impedance; tongue configuration, cheeks, throat and airway change its response. In a simplified model with equal volume flow through both ports and negligible reed pumping:

```text
 p_mouth_ac = -Z_mouth * U_ac
 p_bore_ac  =  Z_bore  * U_ac
 dP_ac     = -(Z_mouth + Z_bore) * U_ac
```

These frequency-domain expressions use `U` positive toward the instrument, with impedance defined using flow into each acoustic load. In time domain, multiplication becomes convolution or a state-space realization. Preserve DC pressure separately and account for reed-induced displacement flows if significant. Use passive, stable, causal upstream loads, not arbitrary phase shifts or negative damping. A simple series RLC impedance is `R + s*L + 1/(s*C)`; depending on topology, a parallel resonator or terminated duct can be more appropriate. Apply only to AC flow and avoid a DC integrator accumulating mean flow in an isolated compliance.

Test magnitude and phase near the first three relevant modes and report the upstream/downstream impedance ratio. Vocal-tract control is documented for saxophone and clarinet [4,5], but is less established for bassoon C3; Grothe and Baumgart treated it as a secondary influence. Rank this below the passive lip and aperture experiments unless the existing model already covers them well.

## 7. Reed-channel aerodynamics

The double reed is a changing converging/diverging channel. Static pressure measured at the bocal need not equal the effective pressure on the reed blades. Double-reed measurements [6] associate differences from single reeds with pressure recovery in the diffuser. Model this carefully: avoid double-counting the bocal/staple acoustic impedance already in the resonator.

As a slit narrows, viscous effects may become important. Two limiting laws at positive pressure drop are:

```text
 Inertial: U = Cd*w*h*sqrt(2*dP/rho)
 Laminar:  U = w*h^3*dP/(12*mu_air*L)
```

The laminar expression assumes a long, wide, fully developed rectangular slit, not a universal double-reed law. `L` is effective slit length (m), `mu_air` dynamic viscosity (Pa·s). A candidate dissipative combined pressure-loss model is:

```text
 dP_loss = R(h)*U + K(h)*U*abs(U)
 R(h) = 12*mu_air*L/(w*h^3)
 K(h) = rho/(2*(Cd*w*h)^2)
```

For `h > 0`, positive coefficients give a monotone pressure-flow law with viscous and inertial limits. For `h <= 0`, use contact/closure handling (`U=0` unless a physical leak is explicitly modeled). Use a numerically stable solution, handle signed flow if the model permits reverse flow, and calibrate against real geometry; simple addition is an approximation. Pressure recovery and channel inertance may need separate treatment. Do not add an arbitrary flow gate to force pp.

![Inertial versus viscous flow laws](diagrams/06_flow_laws.png)

Figure 6. Separately normalized limiting laws at fixed pressure drop. They share endpoints solely for comparison; actual coefficients and the crossover depend on geometry and flow. Because the local derivatives of the valve flow curve influence bifurcation behavior, the near-closure law is particularly relevant to pp.

## 8. Ordered diagnostic experiments

Run baseline first, one-factor changes next, then combinations. Compare C3 against at least one nearby note that already exhibits controllable pp, and eventually other low-register notes. Use physically consistent parameters across fingerings wherever possible.

| ID | Experiment | Expected diagnostic output |
|---|---|---|
| E0 | Audit equations, signs, units, aperture definition, collision, coupling, bore losses, output radiation | Inventory of existing model and potential numerical artifacts |
| E1 | Pressure sweep up/down at fixed embouchure, with several ramp rates, small perturbations and long settling; repeat from saved sustained states | Onset/extinction thresholds, hysteresis, branch accessibility |
| E2 | Small-signal linearization or narrowband perturbations around equilibrium at candidate pressures; fit early growth rates | Which modes first become unstable; distinguish octave/twelfth competition |
| E3 | Vary first three modal strengths and detuning one at a time in a diagnostic resonator; preserve phase/causality and passivity | Sensitivity of cliff and competing regimes to individual peaks; never ship arbitrary per-note filtering |
| E4 | Two-dimensional pressure versus lip preload/preloaded gap grid, seeded from silence and established C3; extract in-tune trajectories | Region of stable low-radiation C3, contact fraction, pitch/dynamic tradeoff |
| E5 | Sweep reed/lip stiffness, damping and contact location; then test passive nonlinear damping or compliant contact | Identify whether a physical embouchure extension reduces jump or opens stable branch |
| E6 | Add near-closure viscous loss and/or diffuser pressure recovery separately if absent | Changes to flow curve, onset and minimum output |
| E7 | Add finite upstream impedance using passive RLC or acoustic duct; sweep plausible magnitude and frequency | Whether upstream loading stabilizes fundamental without unrealistic impedance |
| E8 | Combine supported mechanisms; test note attacks, decays, crescendo/diminuendo and nearby fingerings | Generalization and continuous playable dynamics |

### Experimental controls and instrumentation

- Re-run representative cases at smaller time steps / higher oversampling and stricter nonlinear solver tolerances. Inspect collision treatment, delay interpolation, pressure/flow algebraic-loop solver and any artificial smoothing or normalization. Ensure the numerical scheme does not inject energy. A discontinuity at closure can be physical, numerical or both.
- At each parameter point log mouth pressure (DC and AC separately if available), reed-side pressure, total gap vs time, lip settings, volume flow, pressure-flow phase, contact duration and velocity, modal amplitude and radiated pressure/power. Store short raw waveforms for representative states.
- Measure fundamental using periodicity/autocorrelation and harmonic fitting, not largest FFT bin alone. Strong second/third harmonics do not imply register jumping. Flag silence, fundamental, octave, twelfth, quasiperiodic, irregular and uncertain cases.
- Calculate pitch error in cents: `1200*log2(f_est/f_target)`. For comparability with [3], ±5 cents is a useful initial filter, not a final product constraint.
- Record onset and extinction pressures, minimum stable radiated RMS/SPL, dB span, stability duration and dependence on initial conditions. Near threshold, convergence can be very slow; verify plateau and perturbation recovery. A fixed short simulation can misclassify a slowly growing or decaying note.
- Use small perturbations about the equilibrium and fit slopes of log amplitude before nonlinear saturation. For definitive branch stability, consider numerical continuation (periodic orbit / harmonic balance) and Floquet multipliers. Time sweeps alone cannot reveal unstable branches.
- For any candidate improvement verify sustained C3 remains periodic, reasonably in tune, and soft at fixed output gain; pp can be approached from an established note, and preferably attacked directly. Compare against baseline and a well-behaved note. The target dynamic span should come from project requirements or measured bassoon recordings, not invented universal dB thresholds.

Suggested result schema (adapt to the actual repository):

```text
note, run_id, sample_rate, solver_config, seed, ramp_direction,
Pmouth_Pa, lip_force_N, gap_m, reed_mass_kg, reed_stiffness_N_m,
reed_damping_Ns_m, mode_settings, upstream_settings, flow_model,
regime, pitch_Hz, pitch_cents, radiated_rms_Pa_or_relative,
reed_pressure_rms_Pa, mean_flow_m3_s, contact_fraction,
contact_velocity_m_s, growth_rates_per_s, stable, waveform_path
```

## 9. Implementation handoff for Claude Code

1. Read this note and inspect the current code before recommending changes. Identify the reed dynamics/flow solver, embouchure controls, bore impedance model, tone-hole/radiation calculation, and signal scaling. Cite actual file paths/functions in the findings.
2. Reproduce the reported C3 cliff and a control fingering. Preserve baseline configuration and audio. If there is no existing headless experiment runner, propose a minimal one.
3. Implement E1, E2 and E4 instrumentation first using existing physics, including pressure sweeps in both directions and a pressure/preload map. If necessary, start with a coarse grid and refine candidate boundaries. Keep experiments reproducible and separate from production instrument controls.
4. Use E3 to isolate modal contributions, then implement the smallest physically justified extension from E5–E7 behind a feature flag. Change one mechanism at a time; compare plots/audio and report failures as well as successes. Do not hard-code C3-specific gain or silently retune the bore.
5. Propose production changes only after identifying a repeatable route to low-radiation C3, with comparison against other notes and a numerical convergence check.

### Priority and open questions

Highest priority: determine whether C3 has a stable, quieter solution through preload and pressure together, and whether mode competition is the real cliff. Next: test mechanical compliance/damping and aperture-dependent aerodynamics. Then test upstream impedance and, if warranted, amplitude-dependent tone-hole losses (also discussed as a confound in [1]). This ordering is a suggested research strategy, not a known solution.

The key question is not "how precisely can we balance breath pressure?" but "can we physically reconfigure the coupled reed so the stable C3 oscillation injects and radiates less acoustic energy?" A stable pp branch could still involve complete reed closure. Alternatively, actual quiet oscillation might be unavailable for the chosen reed/embouchure; the model should not force it by cosmetic gain scaling.

## References and evidence limits

1. Dalmont et al. (2023), *The bichromator as the quintessence of a saxophone and the question of harmonicity*, Forum Acusticum. [Open paper](https://dael.euracoustics.org/confs/fa2023/data/articles/000508.pdf). Particularly figures 2–4 and discussion of octave-first onset; nonlinear side-hole losses are discussed in §5. A useful supporting study, not a direct bassoon C3 result.
2. Grothe & Baumgart (2015), *Assessment of Bassoon Tuning Quality from Measurements under Playing Conditions*, Acta Acustica 101. [DOI](https://doi.org/10.3813/AAA.918822) · [Publisher](https://dael.euracoustics.org/landing_pages/aaua/52022.html) · [Figure 6 page](https://dael.euracoustics.org/bin/EAA/aaua_dl?document_id=52022#page=6). C3 interval verified through indexed page text; full figure not available for re-digitization during this handoff.
3. Grothe (2015), *Parameter Ranges for Artificial Bassoon Playing*, Vienna Talk on Music Acoustics. [Open paper](https://viennatalk2015.mdw.ac.at/proceedings/ViennaTalk2015_submission_78.pdf). Artificial-lip construction, operating parameters and sustained-playing procedure.
4. Wolfe et al., *Vocal tract resonances in speech, singing, and playing musical instruments*. [Open paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC2689615/). Upstream/downstream loading context.
5. UNSW Music Acoustics, *Double reed acoustics: oboe, bassoon and others*. [Reference](https://phys.unsw.edu.au/jw/double-reed-acoustics.html). Discusses embouchure and uncertainties about vocal-tract effects in double reeds.
6. *Quasistatic nonlinear characteristics of double-reed instruments* (2007). [PubMed](https://pubmed.ncbi.nlm.nih.gov/17297807/). Experimental pressure-flow behavior and interpretation in terms of diffuser pressure recovery.
7. *Minimal blowing pressure allowing periodic oscillations in a simplified reed musical instrument model: Bouasse-Benade prescription assessed through numerical continuation* (2020). [DOI](https://doi.org/10.1051/aacus/2020026). Numerical continuation methodology for related reed models.

All figures in this package are original illustrative diagrams; none are copied from research papers or based on measurements of the user's instrument. No source code has been inspected and no simulation has been run. The physical hypotheses and priority order are proposed tests, not confirmed fixes.
