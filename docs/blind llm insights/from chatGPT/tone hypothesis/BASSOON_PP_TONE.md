# Bassoon physical modelling: pianissimo tone and beating-reed closure

**Technical handoff for Claude Code — December 2026**  
Companion to `BASSOON_PP_RESEARCH.md` (the C3 oscillation cliff). This note is self-contained. It proposes experiments, not a validated fix for the existing instrument.

## 1. The additional problem: quiet is not necessarily soft-sounding

The simulated double reed excites a conical bassoon bore with tone holes. C3 is particularly difficult because its second and third input-impedance peaks exceed the fundamental. At a fixed embouchure the instrument may jump from silence to loud beating-reed oscillation. Narrowing the preloaded aperture and adjusting blowing pressure may make the oscillation quieter, but the project owner reports that the beating reed produces an excessively bright tone: the flow waveform has a corner when the aperture reaches zero.

Reducing the amplitude of an otherwise unchanged waveform by a factor of ten reduces its RMS level by 20 dB without changing relative harmonic amplitudes. This is effectively a quiet ff rather than an authentic pp timbre. In a coupled instrument, of course, reducing aperture can change the waveform shape as well, so this is an analogy, not a claim that all clamped-reed solutions scale identically.

**Goal:** generate a stable, in-tune, genuinely quiet and appropriately dark C3 from physical changes to the reed, embouchure and air column. No arbitrary dynamic-dependent low-pass filter, post-output gain, or note-specific resonance attenuation in the production solution. Do not prohibit reed closure merely to remove harmonics. Optical studies of artificially blown bassoon reeds document brief total closure in the lower register [1]; they do not establish that this happens at every pp operating point.

## 2. Complete closure versus abrupt closure

![Hard closure, smoothed closure and grazing closure](figures/01_closure_waveforms.png)

*Figure 1. Prescribed periodic source flow, normalized to peak. The first two waveforms use the same aperture trajectory and contact interval, while the third is a different grazing trajectory. None is a measured bassoon waveform.*

Let `h_raw(t)` be the unconstrained total blade-to-blade opening, and `h = max(0, h_raw)` be the actual gap. The standard quasi-steady valve model has

$$U_{jet}=C_d w h\,\operatorname{sgn}(\Delta p)\sqrt{2|\Delta p|/\rho}.$$

If the gap approaches zero with nonzero velocity and the pressure difference is finite and smooth, the flow reaches zero with a nonzero slope and then becomes constant. Its derivative jumps at the moment of closure. This is the source of a high-frequency harmonic tail, independent of overall output gain. A mechanical hard stop can introduce additional artifacts through the reed velocity itself.

However, closure does not logically require a corner. Three possibilities:

- **Hard closure:** linear aperture-to-flow law with a finite approach velocity.
- **Smooth flow closure:** flow approaches zero with vanishing first derivative, despite the blades reaching contact at finite speed.
- **Grazing contact:** aperture itself just touches zero with vanishing velocity, potentially approaching a sinusoid.

The second mechanism is the most attractive initial test because it need not eliminate beating-reed states or solve the underlying C3 bifurcation first. The third is worth searching for through pressure, preload, stiffness and damping continuation. Avoid treating an algebraically clipped gap as a mechanically valid collision model.

## 3. Near-closure viscous airflow: first implementation experiment

For a narrow rectangular slit of width `w`, height `h` and constriction length `L`, fully developed quasi-steady laminar flow gives

$$U_{visc}=\frac{w h^3}{12\mu L}\Delta p.$$

At bounded smooth pressure and finite closing velocity, the derivative is

$$\dot U_{visc}=\frac{w}{12\mu L}(3h^2\dot h\Delta p+h^3\dot{\Delta p})\to 0.$$

Thus a cubic dependence on gap suppresses the sharp flow corner even when the physical reed contacts completely. Viscosity near beating-reed closure is supported by reed aeroacoustics literature [2]. However, the actual geometry is tapered, wet, moving and not necessarily fully developed or quasi-steady. The following model is a physically motivated **candidate**, not an established quantitative bassoon law.

### 3.1 Combine viscous and inertial losses

Let positive flow be from mouth to bore, and define pressure difference between the appropriate upstream/downstream reference planes. The candidate pressure-loss equation is

$$\Delta p=R(h)U+B(h)U|U|,$$

$$R(h)=\frac{12\mu L}{wh^3},\qquad B(h)=\frac{\rho}{2 C_d^2 w^2 h^2}.$$

For positive gap, set `p = abs(dp)` and solve the quadratic using a cancellation-resistant expression:

$$U=\operatorname{sgn}(\Delta p)\frac{2p}{R+\sqrt{R^2+4Bp}}.$$

Multiply numerator and denominator by `w h^3` to avoid divergent intermediate coefficients near closure. With `a = 12 mu L`:

$$U=\operatorname{sgn}(\Delta p)\frac{2pwh^3}{a+\sqrt{a^2+2\rho p h^4/C_d^2}}.$$

This preserves the Bernoulli limit as `L → 0` at finite positive gap and tends to the viscous cubic limit as `h → 0` for `L > 0`. It dissipates power, since `dp*U >= 0`. That does not guarantee stability of the full coupled reed–bore system, which is powered by mean mouth pressure.

### 3.2 C++ reference implementation

```cpp
#include <cmath>

// SI units. h is TOTAL blade-to-blade gap, not one blade displacement.
// w and L are effective slit width and constriction length.
// Preconditions: w > 0, L >= 0, Cd > 0, rho > 0, mu > 0;
// validate finite inputs and configuration outside the sample loop.
inline double reedJetFlow(double h, double dp, double w,
                          double L, double Cd,
                          double rho = 1.2, double mu = 1.81e-5)
{
    if (h <= 0.0 || dp == 0.0) return 0.0;
    const double p = std::abs(dp);
    const double a = 12.0 * mu * L;
    const double b = h * h * std::sqrt(2.0 * rho * p) / Cd;
    const double denom = a + std::hypot(a, b);
    const double q = 2.0 * p * w * h * h * h / denom;
    return std::copysign(q, dp);
}
```

Reference values: air density `rho = 1.2 kg/m³`, dynamic viscosity `mu = 1.81e-5 Pa s`. Use actual air state when available. `w`, `L`, `Cd` and gap must be calibrated; do not assume the effective constriction length equals the full blade length. Symmetric reverse flow is a convenient baseline, not necessarily physically accurate for a double-reed diffuser.

**Integration caution:** if the present model has an implicit pressure/flow coupling, substitute this constitutive equation into that solver, not into an explicit one-sample-delayed pressure update. Maintain consistent pressure reference planes and reed force. Do not double-count existing viscous losses, displacement flow or diffuser recovery. If the existing model already has flow inertia, do not remove it by silently replacing it with this quasi-steady relation. Inspect first.

### 3.3 Quantitative crossover example

Define crossover by equality of the two losses, `R*U = B*U²`. Then `U = R/B`, and at equal loss `p = 2R²/B`. Hence

$$h_{eq}=\left(\frac{576\mu^2L^2 C_d^2}{\rho p}\right)^{1/4}.$$

At `L = 1 mm`, `Cd = 0.7`, `p = 3 kPa`, and the air properties above, this is approximately **71 µm**. This corrects the earlier rough conversational estimate of 60 µm. The effective length and pressure drop are illustrative, not measured on the project reed; the actual transition depends on aperture geometry and airflow conditions.

![Flow laws and near-closure detail](figures/02_viscous_inertial_flow.png)

*Figure 2. Calculated candidate law and two limiting cases using the illustrative values above and w = 8 mm. The right panel separately normalizes each waveform, so it compares shape rather than absolute volume.*

### 3.4 Limits of this model

The slit approximation assumes `h << w`, developed laminar velocity profile, smooth walls and a suitable effective length. In reality entrance/exit losses, pressure recovery, unsteady boundary layers, acoustic compressibility, cane motion, flow separation and saliva can matter. Quantify whether quasi-steady conditions are plausible using local Reynolds number (e.g. based on hydraulic diameter ≈ 2h for a wide slit), and compare viscous diffusion time across the gap with acoustic period. Treat the two terms as a testable closure model, not a complete CFD description. For the double reed, pressure recovery in its expanding downstream passage is experimentally documented [3]; keep this distinct from the viscous-loss hypothesis.

## 4. Progressive closure across the reed width

![Progressive contact cross sections](figures/03_progressive_contact.png)

*Figure 3. Schematic of a curved aperture closing from its edges inward; not a measured bassoon contact pattern.*

The usual lumped aperture `A = w max(0,h)` assumes all of the opening closes simultaneously. The flexible curved blades may contact progressively, potentially changing both opening height and opening width. Instead use

$$A=\int_{-w/2}^{w/2}[h(y)]_+\,dy.$$

For a local parabolic remaining gap `h(y) = [H - kappa*y²]_+` with `kappa > 0`, as long as the open region fits inside the reed width,

$$w_{open}=2\sqrt{H/\kappa},\qquad A=\frac{4}{3\sqrt{\kappa}}H^{3/2}.$$

This leads to `U ∝ H^(3/2)` even in an inertial Bernoulli model. Its derivative tends to zero at closure (for bounded pressure difference and finite closing speed). For a purely viscous approximation with independent parallel strips of common constriction length, `U ∝ integral(h(y)^3 dy) ∝ H^(7/2)` under this geometry. These are idealized local scalings only. Do not replace `h` with `A/w` indiscriminately in a viscous model; that generally changes the conductance incorrectly. If modelling both terms together, integrate strip flows at a common pressure drop as a first approximation and refine strip resolution. Use measured or plausible blade geometry, and vary curvature with lip position/preload if supported.

A reduced-order geometry can test this before a full shell/finite-element reed model. It must match the existing aperture in its open regime and transition smoothly where the open region spans the full reed width. Nonuniform wet contact, edge leakage and tip geometry are open questions. A related method in *The Feathered Clarinet Reed* [4] addresses airflow cutoff during valve closure; it provides an analogy and useful numerical precedent, not direct evidence of bassoon lip action.

## 5. What smoothness predicts about harmonics

![Idealized harmonic envelopes](figures/04_harmonic_slopes.png)

*Figure 4. Theoretical envelope slopes; intercepts are arbitrarily aligned for comparison. These are asymptotic trends, not actual instrument spectra.*

For a piecewise smooth periodic waveform with isolated jumps in the indicated derivative, and no slower-decaying feature elsewhere, the typical high-harmonic envelope is:

| Local closure behaviour | Fourier amplitude envelope | Approximate slope |
|---|---:|---:|
| Jump in flow | 1/n | −6 dB/octave |
| Linear cutoff / jump in slope | 1/n² | −12 dB/octave |
| Quadratic cutoff / jump in second derivative | 1/n³ | −18 dB/octave |
| Cubic cutoff / jump in third derivative | 1/n⁴ | −24 dB/octave |

Special symmetries and interference between multiple closure events can create harmonic zeros or oscillations in the envelope. A parabolic aperture with `H^(3/2)` gives an ideal local contribution of order `n^(-5/2)` under the same regularity assumptions. These results concern the excitation waveform, not the radiated pressure.

**Important:** smoother cutoff does not guarantee a darker total spectrum. A cubic law over the full cycle can narrow the main pulse and strengthen low-order harmonics even while suppressing the asymptotic tail. C3 is especially sensitive to H2 and H3 because of its bore impedance peaks. Therefore examine individual harmonics, not merely spectral slope or centroid, and compare the actual radiation at matched SPL. Pressure and reed velocity might themselves develop discontinuities; the assumptions behind the ideal slopes then fail.

## 6. Displacement flow from moving blades

![Reed displacement flow](figures/05_displacement_flow.png)

*Figure 5. Moving blades squeeze the air within the reed. Dashed lines show an illustrative compressed configuration.*

Air entering the bocal is not necessarily just the jet traversing the aperture. For a moving control volume between the tip and the bore reference plane, incompressible mass balance gives

$$U_{bore}=U_{jet}-\frac{dV_{reed}}{dt}.$$

If an internal geometric volume grows with total gap, `V_reed ≈ V0 + S_eff*h_state`, the displacement contribution is `-S_eff*dh_state/dt`. The actual volume is a function of the two blade shapes, not just the tip gap. `S_eff` is an effective area and must be derived or calibrated with the same coordinates as the reed dynamics. Do not use the derivative of an arbitrary clipped flow aperture as a proxy for blade volume. If compressibility is included, the full mass balance must also account for changes in gas density / acoustic storage. Avoid adding this term twice if the existing acoustic coupling already conserves moving-boundary volume.

As blades close, internal volume decreases and air can be displaced toward the bore. This might partially compensate for the decline of jet flow near closure; phase and magnitude determine whether it smooths or worsens the total source. Displacement flow is an established concern in reed aeroacoustics [2], but cancellation of the bright C3 harmonics is a hypothesis. It could also introduce extra high harmonics if a hard mechanical stop causes velocity to jump.

## 7. Distinguish excitation, internal pressure and radiation

![Signal chain](figures/07_source_bore_radiation.png)

*Figure 6. Measurement planes of the coupled system. The reed–bore feedback is physical, not a feed-forward equalizer.*

For a linear bore and periodic source, its input pressure harmonics satisfy

$$P_n=Z_{in}(n\omega_0)U_{bore,n}.$$

The radiated pressure instead depends on the transfer from source flow to the bell and all open tone holes (including phase, positions and microphone geometry). Do not use the input impedance magnitude as a radiation filter, and do not assume the bocal pressure spectrum is the listening spectrum. Bassoon studies document different formants at the bocal entrance and in the radiated sound [1], as well as the frequency-dependent effect of the tone-hole lattice on radiated spectra [5].

For C3 at A4 = 440 Hz, H1 ≈ 130.81 Hz, H2 ≈ 261.63 Hz, H3 ≈ 392.44 Hz (a harmonic twelfth close to G4). Measure actual impedance peaks and their phases. Strong H2/H3 in a C3 spectrum do not by themselves indicate a register jump; check periodicity and mode stability. Report amplitude and phase of each significant harmonic at the following planes:

1. Jet flow, displacement flow and combined bore flow.
2. Internal pressure near reed/bocal.
3. Radiated pressure or a clearly documented radiation proxy.

Compare the three planes to identify whether brightness originates at the valve, contact event, modal amplification, tone-hole/bell radiation, or a numerical defect.

## 8. Reproducible source-only waveform experiment

![Calculated fixed-motion Fourier experiment](figures/06_waveform_spectrum_experiment.png)

*Figure 7. Computed FFTs of periodic prescribed motion; 16,384 phase samples. This is a numerical demonstration of the valve law, not a self-sustaining reed/bore simulation or a measurement.*

The supplied `generate_figures.py` reproduces all figures using NumPy and Matplotlib. Run it from any directory:

```bash
python -m pip install numpy matplotlib
python generate_figures.py
```

Equivalent dimensionless test for the interactive demonstration in the conversation:

```python
import numpy as np
N = 16384
phase = np.arange(N) / N
compression = 1.8
h = np.maximum(0, 1 + compression*np.cos(2*np.pi*phase))
for v in [0, 0.3, 1.0]:
    q = np.zeros_like(h)
    positive = h > 0
    x = h[positive]
    q[positive] = 2*x**3/(v+np.sqrt(v*v+4*x**4))
    spec = np.abs(np.fft.rfft(q))
    rel_db = 20*np.log10(np.maximum(spec[1:65]/spec[1], 1e-12))
    print(v, 'contact fraction:', np.mean(h == 0),
          'H2/H1 and H3/H1 (dB):', rel_db[1:3])
```

`v` is a dimensionless viscous-loss parameter, not viscosity in Pa·s. At `v=0`, the expression reduces to `q=h` for positive h; at sufficiently small h and positive v it becomes cubic. All curves have identical closure fraction; normalized spectra isolate shape. Vary compression near 1 (grazing) and above 1 (finite contact), and extend the comparison to the real recorded `h(t)` and `dp(t)` from the existing simulator. First hold kinematics fixed to isolate source-law differences; only then enable coupled dynamics. Fixed-kinematics results cannot establish onset, stability, or actual achievable pp.

## 9. Ordered implementation and validation plan

Start with a reproducible C3 baseline, plus a nearby fingering with satisfactory pp. Save actual audio, input impedance, solver parameters and raw traces. Make isolated changes behind feature flags. Run the earlier pressure/preload sweeps and stability tests again after changing the valve model: the flow law affects nonlinear feedback and onset, not just timbre.

| ID | Experiment | What to look for |
|---|---|---|
| T0 | Audit flow equation, gap conventions, contact, pressure/flow solver, displacement and radiation | Existing features, potential double counting, pressure planes and numerical artifacts |
| T1 | Replay fixed h(t) and dp(t) with original and combined viscous/inertial law | Local flow derivative, H2/H3, upper harmonic tail, real flow level |
| T2 | Couple the new law to the bore; sweep blowing pressure vs lip preload and constriction length | Stable pp C3, hysteresis, pitch, contact fraction, dynamic span, spectral differences |
| T3 | Test progressive aperture geometry, first separately, then with viscous/inertial law | Does closure soften naturally at plausible curvature? |
| T4 | Derive moving-volume coupling and test displacement flow separately | Harmonic phase, sign, amplitude, energy consistency; possible cancellation or aggravation |
| T5 | Test compliant contact and nonlinear lip/reed damping | Avoid artificial velocity jumps and excessive high frequencies; verify convergence |
| T6 | Compare actual radiation against internal pressure; inspect H2/H3 and upper band | Identify whether output path, rather than source, causes brightness |
| T7 | Sample-rate/oversampling and solver convergence; check audio-rate antialiasing | Distinguish physical harmonics from aliased closure transients and numerical stiffness |
| T8 | Combine only validated mechanisms; test pp–ff sweeps, attacks, adjacent notes | Robust, in-tune physical dynamics and realistic timbral evolution |

### Diagnostics and acceptance criteria

Record `h_raw`, actual gap, blade velocities, lip preload, `Pmouth`, `P_bore`, `dp`, `U_jet`, `U_displacement`, `U_bore`, contact fraction and contact approach velocity. For each steady state, measure pitch via periodicity or harmonic fitting (largest FFT bin is insufficient), radiated RMS/SPL at fixed gain, mean flow, total harmonic energies and individual H2/H1, H3/H1 and upper-band ratios. Use enough settled cycles, phase-aligned harmonic analysis or appropriate windowing and repeat across sample rates. Inspect `dp*U_jet`, reed mechanical energy and bore energy consistency where possible.

Use both of these comparisons:

- **Fixed output gain / physical level:** can the model produce quiet, sustained C3 without a cosmetic gain change?
- **Matched radiated SPL or normalized harmonic ratios:** does the candidate have a more realistic pp spectrum independently of loudness? Select operating points at comparable SPL where possible. Offline normalization for analysis/listening comparisons is acceptable; it is not a production fix.

Compare with actual bassoon recordings of pp, mf and ff, ideally same player/instrument/fingering, consistent microphone placement and fixed recording gain. If calibrated targets are absent, report relative levels and avoid inventing universal dB or spectral thresholds. A candidate may improve the tail but worsen H2 or H3; report such failures. Verify pitch and regime stability with pressure ramps in both directions, long settling, and perturbation recovery. Validate on at least one other fingering before considering a global production change.

Suggested result fields (adapt to repository):

```text
run_id, note, sample_rate, solver_tolerance, ramp_direction,
pressure_Pa, lip_preload, h0_m, flow_model, w_m, L_m, Cd,
aperture_curvature, displacement_model, contact_model,
regime, pitch_Hz, pitch_error_cents, contact_fraction,
mean_flow_m3_s, radiated_rms, radiated_SPL_if_calibrated,
jet_H2_H1_dB, jet_H3_H1_dB, bore_flow_H2_H1_dB,
radiated_H2_H1_dB, radiated_H3_H1_dB, upper_band_ratio,
waveform_path, audio_path
```

## 10. Working hypothesis and Claude Code instructions

A possible explanation of the human player's control is that lip pressure changes the aperture and mechanical impedance, so at pp the stable beating reed operates with a narrower and possibly more progressively closing passage. Viscous losses become relatively more important and flow approaches zero more smoothly. At ff, the larger aperture may spend more of the cycle in an inertial-flow regime, supporting stronger nonlinear excitation. Reed displacement, pressure recovery, mechanical compliance and radiation may also contribute. This explanation is attractive because dynamics and timbre could emerge from one physical model, but **it has not been established that real bassoonists achieve C3 pp by this exact mechanism**. Closure smoothness and the existence of a stable quiet branch are two separate, coupled problems.

Claude Code should first inspect the actual repository and identify relevant file paths/functions; compare existing mechanisms to this note rather than assuming they are missing. Preserve baseline. Implement fixed-kinematics T1 first if feasible, then coupled T2. Test the simplest plausible extensions, not all at once. Validate results and report negative outcomes. Keep the physical changes globally consistent, not hard-coded to C3. If a simpler correction to the radiation or contact model explains the issue, prioritize it over speculative new physics.

## References and evidence limits

1. *Reed vibration and sound pressure at the bocal entrance of a bassoon* (1985; Japanese article with English abstract), Journal of the Acoustical Society of Japan. [J-STAGE](https://www.jstage.jst.go.jp/article/jasj/41/11/41_KJ00001453827/_article/-char/ja). Optical observation of complete closure in low tones and different internal/radiated spectra; not proof about all pp tones.
2. Fabre et al. (2012), *Aeroacoustics of Musical Instruments*, Annual Review of Fluid Mechanics. [Review PDF](https://www.lam.jussieu.fr/Publications/Articles/annurev-fluid-Fabre2012.pdf). Indexed discussion of strong viscous effects near beating closure and displacement flow. Supports motivation; the additive slit-loss equation here is a proposed reduced-order test.
3. *Quasistatic nonlinear characteristics of double-reed instruments* (2007). [PubMed](https://pubmed.ncbi.nlm.nih.gov/17297807/). Measured pressure–flow characteristics and diffuser pressure recovery.
4. *The Feathered Clarinet Reed* (2004), DAFx proceedings. [Official paper archive](https://www.dafx.de/paper-archive/details/TwfrMsu_GdIo_iqjEqA9SA). Related work on smoothing valve cutoff and flow dynamics in a single reed, not direct bassoon experimental validation.
5. *The bassoon tonehole lattice: Links between the open and closed holes and the radiated sound spectrum* (2021). [PubMed](https://pubmed.ncbi.nlm.nih.gov/34340486/). Radiation characteristics of bassoon tone-hole lattice.
6. UNSW Music Acoustics, *Double reed acoustics: oboe, bassoon and others*. [Resource](https://phys.unsw.edu.au/jw/double-reed-acoustics.html). General double-reed dynamics and radiation background.
7. Grothe & Baumgart (2015), *Assessment of Bassoon Tuning Quality from Measurements under Playing Conditions*. [DOI](https://doi.org/10.3813/AAA.918822). C3 artificial-mouth tuning behavior, discussed in the companion document; no proof that a particular closure model explains its dynamics.

The reference descriptions are based on accessible abstracts, indexed text and resource summaries, not a new full-text literature review. All seven figures are original calculations or schematics; none are measured bassoon data. The source-only script was executed to generate the plots, but the actual bassoon code and measurements were not available. No production fix or self-sustaining simulation has been validated here.
