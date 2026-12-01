# A5: Boundary control, characteristic lengths, and the Ångström method

**Author:** Joshua Bub and Eli Spielman · **Team repository:** `joshuabub-hub/PHY39A_repo`, `Module 8/` 

---

## Part 1: Evidence that the S18 procedure was followed

1. **S18 record:** [S18 evidence table](https://github.com/joshuabub-hub/PHY39A_repo/blob/29b7a220b7786d0e29392f3b08c7194ffd66eeb1/Module%208/S18_evidence_table.md). It has one row for each of S18.1–S18.10, with the result, the evidence link and any departure. The main departures are:
   - a two-file record instead of the required single record (S18.2);
   - positive-only PWM at u_b = 20 rather than 50, for safety (S18.4);
   - pilots and production retain 2–4 settled cycles rather than 5, under our settling test (S18.9–S18.10, Stage 5).
2. **Data and code:**
   - Raw data: [`Module 8/data/`](https://github.com/joshuabub-hub/PHY39A_repo/tree/29b7a220b7786d0e29392f3b08c7194ffd66eeb1/Module%208/data), files `raw_mod8_<run>.csv` and `pi_log_mod8_<run>.csv` for runs `20261118_105010`, `20261118_114015`, `20261119_102636`, `20261123_104339`, `20261129_171341`, `20261129_180719` and `20261129_185238`.
   - Analysis code at commit [`29b7a220b7786d0e29392f3b08c7194ffd66eeb1`](https://github.com/joshuabub-hub/PHY39A_repo/tree/29b7a220b7786d0e29392f3b08c7194ffd66eeb1/Module%208/Python): `fit_lengths_mod8.py` (fits, κ and ν, validity checks, global fit), `plot_boundary_control_mod8.py`, `summarize_raw_pwm_mod8.py`, `simulate_focused_pi_mod8.py`, `plot_theory_traces_mod8.py` and `simulate_tec_rod_mod8.py`.
   - The README, [§4](https://github.com/joshuabub-hub/PHY39A_repo/blob/29b7a220b7786d0e29392f3b08c7194ffd66eeb1/Module%208/README.md#4-ångström-analysis-and-a5-figure-groups), gives the commands and maps every required display to its file.
3. **Figure sources:** each caption below names the run and the time interval.

---

## Part 2: Measured boundary control

### Question 1: What made the measured TEC temperature track the setpoint, and why?

**Target and criteria.** The request was T_set = 40 + 16 sin(2πt/τ) °C at τ = 100, 200 and 300 s. A sinusoidal TEC temperature is not enough: tracking also needs the requested mean, amplitude and phase. We accept a condition when all of these hold, over at least three settled cycles:
- mean error |T̄_TEC − 40| ≤ 0.5 °C;
- amplitude ratio (fitted/requested) between 0.90 and 1.10;
- lag behind T_set ≤ 30°;
- no PWM saturation.

![Boundary control](data/A5_1_boundary_control.png)

**Figure 1a.** Requested T_set, measured TEC and rod-boundary T1, over the last two settled cycles of each interval:
- 100 s: feedforward only, `20261118_105010`, 1639.8–2539.8 s; P only, `20261118_114015`, 515.6–1115.6 s; initial PI, `20261123_104339`, 510.4–910.4 s; selected PI, `20261123_104339`, 1750.3–2350.3 s.
- 200 s selected PI: `20261123_104339`, 2819.7–3819.7 s.
- 300 s selected PI: `20261123_104339`, 5268.9–6168.9 s (cycles 4–6; cycle 3 excluded as an ambient outlier).
- Bottom row: production runs at Tb = 10 °C, `20261129_185238`.

![Focused simulation](data/A5_1b_focused_pi_sim_100s.png)

**Figure 1b.** The focused Stage 3 simulation at 100 s: the coupled TEC–rod model (see Q4) against the same three measured 100 s intervals as Figure 1a. P and PI share Kp = 3 and differ only in Ki. The bottom-right panel shows the simulated PI controller terms.

**Table 1.** Tracking at Ta = 40 °C, Tb = 16 °C, feedforward on, feedback from `tec_C`, sample interval about 0.7 s. Kp is in PWM/°C and Ki in PWM/(°C·s). Phase lag is TEC behind T_set. RMS is √⟨(T_set − T_TEC)²⟩. No interval saturated (|PWM| < 255 throughout).

| τ (s) | Trial | Kp | Ki | Mean error (°C) | Amplitude ratio | Phase lag | RMS (°C) | Meets criteria? |
|---|---|---|---|---|---|---|---|---|
| 100 | Feedforward only | 0 | 0 | +0.94 | 0.25 | 79° | 11.2 | No |
| 100 | P only | 3 | 0 | +0.21 | 0.55 | 58° | 9.6 | No |
| 100 | PI, initial | 3 | 0.1 | +0.02 | 0.68 | 69° | 11.1 | No |
| 100 | PI, selected | 5 | 0.03 | +0.10 | 0.71 | 50° | 8.7 | No (ratio, lag) |
| 200 | PI, selected gains, no retuning | 5 | 0.03 | −0.02 | 0.90 | 31.5° | 5.9 | Narrowly no (0.898, 31.5°) |
| 300 | PI, selected gains, no retuning | 5 | 0.03 | +0.07 | 0.975 | 22.8° | 4.4 | **Yes** |

**Raw PWM (Stage 2, [raw_pwm_mod8.csv](data/raw_pwm_mod8.csv)).**
- **Zero-centered PWM** (u = 50 sin ωt; runs `20261119_102636` and `20261129_171341`) gave a sinusoid-like TEC trace with the wrong mean. The mean rose 6.5–7.9 °C above room although the average PWM was zero. The amplitude grew and the lag shrank with period: 4.1 °C at 75° (100 s), 6.9 °C at 61° (200 s), 8.9 °C at 52° (300 s). The residual amplitude was 0.6–1.5 °C, about 15–17% of the fundamental.
- **Positive-only PWM** (u_a = 34, u_b = 20; `20261129_180719`, 497.6–1097.6 s) kept the TEC on the heating branch. Its residual fell to 0.12 °C (4.7% of the amplitude).

**Explanation**

1. **Uncompensated PWM gives a sinusoid, but not the requested one**: The TEC heats about 3.8 times more effectively per PWM count than it cools (χ_h/χ_c = 0.516/0.137 °C/PWM), partly because Joule heating adds in both directions. A zero-mean PWM therefore delivers a positive mean heat input, which raises the mean, and it switches between two different gains each cycle. Staying on one branch (positive-only) removes the switching, so the waveform becomes much cleaner. But the mean is then set by u_a, not by the request, and safety limited how large u_a and u_b could be.

2. **Static feedforward fixes the mean but not the dynamics**: Inverting the steady-state curve gave the right mean (+0.9 °C), but only 25% of the amplitude with a 79° lag. A static inverse assumes the TEC responds instantly. The block actually has some lag with τ_th ≈ 80 s, and at 100 s, ωτ_th ≈ 5. A one-lump response then predicts 1/√(1 + (ωτ)²) ≈ 0.20 and arctan(ωτ) ≈ 79°, close to what we measured.

3. **P control only**: Feedback with Kp = 3 doubled the amplitude ratio, to 0.55, and cut the lag to 58°. Proportional action alone, however, cannot remove the lag without a very high gain. Higher gains drive the cooling side toward saturation (−218 of −255 counts with the selected gains) and push the TEC peak toward the 58 °C limit.

4. **What the integral term does**: At the same Kp, adding Ki = 0.1 removed the small mean error (+0.21 → +0.02 °C) and raised the ratio (0.55 → 0.68). But the lag grew (58° → 69°) and the RMS error rose. The simulation reproduces each of these directions (Figure 1b): ratio 0.45 → 0.54, lag 63° → 76°, mean error −0.5 → 0.0 °C. Its bottom-right panel shows why: the I term is the integral of the error, so it trails the P term by about 90° and adds lag at the forcing frequency. The simulated amplitudes run about 20% low at 100 s because the one-lump TEC model is too sluggish there, so we use the simulation for trends, not exact values.

5. **The tuned PI**: The selected PI (Kp = 5, Ki = 0.03) uses more proportional gain for amplitude and phase, and only a small integral gain to hold the mean. With these gains, we approached the target at 200 s and met it at 300 s, because the lag matters less at lower ω. The TEC delay stayed at about 14–19 s, so the phase lag in degrees falls as the period grows. The 300 s run reached 55.9 °C at the TEC, about 2 °C below the GUI's 58 °C limit. That safety margin is why we did not raise the gains further.

**Why measured T1 is the Ångström boundary condition.** The Ångström analysis models heat transport in the rod, so its boundary must be the temperature the rod actually experiences at x = 0.
- The setpoint is only a request; the TEC misses it by 14–79° and 3–75% in amplitude, depending on the period and controller.
- The embedded TEC thermistor is inside the block, separated from the rod by a contact resistance and a short stub.
- At 300 s, T1's amplitude is only 0.44 of the TEC's, with about 30° more lag (Figure 1a, bottom row).


---

## Part 3: Experiment, simulation, and theory

### Question 2: What do the characteristic lengths mean in T(x,t)?

**Model.** The excess temperature θ = T − T∞ obeys ∂θ/∂t = κ ∂²θ/∂x² − νθ, where κ = k/(ρc) is the diffusivity and ν = hP/(ρcA) the side-loss rate. Linearity lets us split θ into a steady mean part and an oscillation:

> T(x,t) = T∞ + (a₀ − T∞) cosh[(L − x)/ℓ_mean] / cosh(L/ℓ_mean) + B₀ e^(−x/ℓ_amp) cos(ωt + φ₀ − x/ℓ_phase)

- **Mean, finite insulated tip.** The conditions are θ(0) = a₀ − T∞, the measured T1 mean, and ∂θ/∂x = 0 at x = L = 0.283 m. The finite form is required because mL ≈ 1.6. ℓ_mean = 1/m with m² = ν/κ.
- **Oscillation, semi-infinite.** The conditions are the measured T1 amplitude B₀ and phase φ₀ at x = 0, and a wave that stays bounded as x → ∞. The wavenumber is q + iq′ = √((ν + iω)/κ), and ℓ_amp = 1/q, ℓ_phase = 1/q′. The finite-tip check (Q3) shows that the reflection from the tip is at most 1.5% at the sensors, so the semi-infinite form is used. The derivation and finite-rod checks are in the [README §2](README.md#2-prediction-a-periodically-heated-rod) and [§4](README.md#4-ångström-analysis-and-a5-figure-groups).

![Characteristic lengths](data/lengths_model_mod8.png)

**Figure 2.** Characteristic lengths against forcing period.
- **Curves:** the shared measured pair κ = 56.6 ± 3.2 mm²/s and ν = 2.08 ± 0.22 ks⁻¹ (Q3), evaluated on a fine grid from 100 to 500 s. Bands are ±1σ from the (κ, ν) covariance.
- **Points:** fitted 1/q and 1/q′ come from the amplitude and phase fits; fitted 1/m comes from the independent mean-profile fits (μ/L). Error bars are 1σ.
- **Sources:** open markers are `20261123_104339` (100 and 200 s); filled markers are `20261129_185238` (300, 400 and 500 s). Retained intervals are listed in Figure 3.
- **Reference line:** dotted, at L = 0.283 m.

| τ (s) | ℓ_amp = 1/q (mm) | ℓ_phase = 1/q′ (mm) | ℓ_mean from mean fit (mm) | T5/T1 amplitude | T1→T5 lag |
|---|---|---|---|---|---|
| 100 | 41.7 ± 1.0 | 44.3 ± 1.0 | 167 ± 12 | 0.09 | 2.22 rad |
| 200 | 57.5 ± 1.3 | 62.6 ± 1.4 | 193 ± 11 | 0.18 | 1.60 rad |
| 300 | 69.7 ± 1.6 | 77.8 ± 1.8 | 178 ± 7 | 0.24 | 1.28 rad |
| 400 | 80.0 ± 1.9 | 90.3 ± 2.0 | 180 ± 7 | 0.29 | 1.11 rad |
| 500 | 86.6 ± 2.4 | 103.2 ± 2.2 | 229 ± 9 (drifted, excluded) | 0.32 | 0.97 rad |

The model's mean-decay length is √(κ/ν) = 165 ± 9 mm.

**Interpretation**
- **ℓ_mean controls the mean excess temperature.** It is the distance over which axial conduction and side loss balance. It is set by κ/ν alone, with no ω, so it does not depend on the period: the 100–400 s mean fits scatter around 0.18 m with no trend. 
- **ℓ_amp controls the oscillation amplitude**, which falls by 1/e over each ℓ_amp.
- **ℓ_phase controls the phase**: the lag grows by one radian per ℓ_phase, and Δt = Δφ/ω converts it to a time delay.
- **Period dependence.** Both oscillation lengths come from κk² = ν + iω, so they grow roughly as √τ: a slower wave diffuses farther before it decays. ℓ_phase is always slightly longer than ℓ_amp because ν > 0.
- **Signal quality and sensor placement.**
  - At 100 s, T5 keeps only 9% of the T1 amplitude (0.34 °C) and lags 2.2 rad. That is past the 0.5–2 rad planning range and close to the noise floor.
  - At 500 s the far signal is large (32%), but the T1→T5 phase difference shrinks to 0.97 rad, and the tip reflection grows to 1.5%.
  - 300 s sits in between: T5/T1 = 0.24 (about e^−1.4) and a T1→T5 lag of 1.28 rad, so the fixed 0–100 mm sensor span resolves both amplitude decay and phase. This is why 300 s is the default for Q4.
  - The same effects appear in the Q4 histories (Figure 4a): the traces bunch together at their troughs, the peaks fall from 4.4 to 1.0 °C, and the peaks arrive 15 s later at each successive sensor.

### Question 3: How do the measurements determine diffusivity and heat loss?

![Spatial fits](data/lengths_spatial_fits_mod8.png)

**Figure 3.** Two-stage fits for all five production periods. Each sensor's trace was first fitted with T_i = a_i + d_i(t − t_mid) + B_i sin(ωt + φ_i); the per-sensor fits and residuals are in `data/lengths_timefits_<τ>s_mod8.png`. The panels then show three spatial fits, with normalized residuals below each:
- left: ln B against x;
- centre: unwrapped phase against x;
- right: the mean excess a_i − T∞ with the insulated-tip cosh fit.

Retained cycles: 100 s, `20261123_104339`, 1850.3–2050.3 s; 200 s, 2819.7–3619.7 s; 300 s, `20261129_185238`, 3757.9–4657.9 s; 400 s, 5905.8–7505.8 s; 500 s, 11665.9–13165.9 s. T∞ is 23.79 °C (11/23) and 21.12 °C (11/29), each ± 0.5 °C.

**From amplitudes and phases to κ and ν.** Write the oscillation as θ̂ e^(iωt − kx) with k = q + iq′. Substituting into the rod equation gives κk² = ν + iω. Separating the real and imaginary parts:
- κ(q² − q′²) = ν
- 2κqq′ = ω

The amplitude fit gives q, the slope of −ln B against x. The phase fit gives q′, the slope of the unwrapped lag against x. So:

> κ = ω/(2qq′),  ν = κ(q² − q′²)

Diffusion alone (ν = 0) would make q = q′. The measured q > q′ at every period is the signature of side loss, and the size of the gap sets ν.

**Table 2.** Fit results per period. q and q′ are in m⁻¹, with uncertainties that include the ±3 mm positions. κ and ν are given as stat (total): "stat" is the fit scatter; "total" adds the shared position error.

| τ (s) | q | q′ | κ (mm²/s) | ν (ks⁻¹) | μ = mL | m (m⁻¹) |
|---|---|---|---|---|---|---|
| 100 | 23.97 ± 0.55 | 22.56 ± 0.50 | 58.1 ± 1.1 (6.4) | 3.8 ± 1.2 (3.0) | 1.69 ± 0.12 | 5.98 ± 0.42 |
| 200 | 17.39 ± 0.38 | 15.97 ± 0.35 | 56.6 ± 0.7 (3.5) | 2.68 ± 0.41 (1.45) | 1.47 ± 0.09 | 5.19 ± 0.31 |
| 300 | 14.34 ± 0.33 | 12.85 ± 0.30 | 56.8 ± 0.7 (3.2) | 2.31 ± 0.27 (0.72) | 1.59 ± 0.06 | 5.63 ± 0.23 |
| 400 | 12.50 ± 0.29 | 11.08 ± 0.25 | 56.7 ± 0.5 (2.8) | 1.90 ± 0.14 (0.16) | 1.57 ± 0.06 | 5.55 ± 0.23 |
| 500 | 11.55 ± 0.32 | 9.69 ± 0.21 | 56.1 ± 1.0 (4.3) | 2.23 ± 0.22 (0.53) | 1.23 ± 0.05 | 4.36 ± 0.18 (excluded) |

**Shared model and the most departing period.**
- The five (κ, ν) pairs are compatible: χ² = 8.0 for 8 degrees of freedom (p = 0.43). Their covariance-weighted mean gives κ = 56.6 ± 3.2 mm²/s and ν = 2.08 ± 0.22 ks⁻¹ (correlation +0.31).
- The period that departs most is 400 s, tested against the combined other four: χ² = 4.0 for 2 degrees of freedom (p = 0.13). That is within uncertainty. 100 s has the largest individual pulls (+1.4σ in κ, +1.5σ in ν), but its errors are large.
- κ is the same within 1 mm²/s at every period, so frequency consistency is good.
- With the assumed ρc = 2.43 MJ/(m³·K), these imply k ≈ 138 W/(m·K) and h = νρcd/4 ≈ 14 W/(m²·K). Both depend on that assumed ρc.

**Retained sensors and checks** ([lengths_validity_mod8.png](data/lengths_validity_mod8.png), [lengths_raw_intervals_mod8.png](data/lengths_raw_intervals_mod8.png)).
- *Transverse Biot.* Bi⊥ = hR/(2k) = νd²/(16κ) = 2.8 × 10⁻⁴ ≪ 1. The oscillation's penetration depth √(2κ/ω) is 42–95 mm, against R = 5.5 mm. Each cross-section is therefore isothermal, and a surface thermistor reads the cross-section mean.
- *Finite length.* For the oscillation, the tip reflection |e^(−2k(L−x))| at T5 is 0.0002 at 100 s and rises to 0.015 at 500 s. Finite-tip fits move q and q′ by at most 0.35σ, so all five sensors are kept with the semi-infinite form. At 500 s the correction is already comparable to T5's 2% amplitude uncertainty, which is the edge of that approximation. For the mean, the tip raises T5 by 4–8% above e^(−mx), so the mean must use the finite cosh form.
- *Residuals.* The time-fit residuals are 0.01–0.06 °C RMS. The exception is T1 at 100 s (0.15 °C), where the boundary is distorted. The spatial residuals are small, with χ² of about 0.1, which suggests the assumed ±3 mm position uncertainty is generous. That uncertainty dominates κ's total error, because κ scales roughly with the position scale squared.
- *Mean profile.* T2 sits 0.26–0.49 °C below the cosh fit at every period, most likely a sensor offset, since no common-bath check was run. The 500 s mean profile flattened after about 7600 s with no change in the TEC mean or the oscillation, so it is excluded.
- *Most important limitation.* The heat-loss estimate from the mean profile depends on an unmeasured room temperature (±0.5 °C, worth ±0.05 in μ) and on uncalibrated sensor offsets. The 100–400 s mean fits give m = 5.55 ± 0.14 m⁻¹, and Module 7 gave 5.35 ± 0.23 m⁻¹. The oscillation gives √(ν/κ) = 6.07 ± 0.32 m⁻¹. That is a 1.5–1.8σ tension, which suggests but doesn't show that the mean profile implies less heat loss.
- *Global-fit cross-check.* Fitting all five traces at once with shared q and q′ reproduces the two-stage values within 0.03 m⁻¹ at 200–500 s, and within 1.6σ at 100 s, with comparable uncertainty ([global_fit_mod8.csv](data/global_fit_mod8.csv)).

### Question 4: How well do theory, experiment, and simulation agree?

![Theory vs measured](data/theory_vs_measured_300s_mod8.png)

**Figure 4a.** Analytical T(x,t) for T1–T5 (lines) against the measured traces (points) at 300 s, run `20261129_185238`, 3757.9–4657.9 s.
- Lengths are from the 300 s fits: ℓ_mean = 178 mm, ℓ_amp = 69.7 mm, ℓ_phase = 77.8 mm.
- a₀, B₀ and φ₀ come from the T1 fit, which also aligns theory and measurement in time.
- Dashed lines mark each sensor's predicted mean; dots mark the predicted peaks.

![Integrated comparison](data/A5_4_integrated_comparison_300s.png)

**Figure 4b.** Same run and interval: measured histories, the analytical prediction (measured T1 boundary) and the numerical TEC–rod model, at the TEC, T1, T3 and T5. The bottom panel shows the model − measured residuals.
- The model is phased to the requested setpoint, so any difference in boundary lag stays visible.
- **The model:**
  - a one-lump TEC block (C = 55.2 J/K, H = 0.690 W/K, measured χ_h and χ_c) driven by the logged PI law and feedforward;
  - a 1 mm finite-volume rod with an insulated tip;
  - a contact conductance G between them.
- **How model nodes correspond to the apparatus:** TEC node ↔ `tec_C`; x = 0 ↔ T1, the first hole; 25, 50, 75 and 100 mm ↔ T2–T5; G represents the contact plus the unmeasured stub from the TEC face to the T1 hole.

**Which inputs are measured, fitted, or assumed.**
- *Measured:* sensor positions, L, d, controller settings and setpoint, the room entry (21.3 °C), T∞ (21.12 °C, pre-heating plateau), and χ_h and χ_c (Module 4).
- *Fitted elsewhere:*
  - κ = 56.6 mm²/s and ν = 2.05 ks⁻¹ come from the 100, 200, 400 and 500 s spatial fits, with 300 s excluded.
  - G = 0.20 W/K is fitted to measured T1 on the 400 s interval.
- *Assumed:* τ_th = 80 s and the Module 6 heat-balance inversion for C and H, and ρc.

The numerical model is therefore an **independent test** at 300 s. The analytical traces use lengths fitted to this same interval, so Figure 4a is a **consistency check**.

**Boundary first.**
- The simulated TEC has amplitude 9.56 °C against 9.92 measured, and lags 26.5° against 22.4° measured.
- The simulated T1 is 4.6% too large (4.58 against 4.38 °C), leads by 2°, and is 0.17 °C low in mean (RMS 0.26 °C).
- These are errors in the control and boundary model (TEC lump, contact G), not in the rod. Raising G by 20% raises T1's amplitude by 10%. The model also needs 13% more mean PWM than the apparatus did.

**Agreement: how the oscillation travels down the rod.**
- Relative to each source's own T1, the amplitude ratios match to within 0.01 at every sensor (T5: 0.240 measured and simulated).
- The lags behind T1 match to within 0.6° (T5: 73.5° measured, 73.9° simulated).
- The absolute errors at T5 (+4.8% amplitude, −1.5° phase) equal the T1 boundary errors carried downstream.
- The analytical prediction agrees with the measured peak delays to within 0.3 s (15.5, 30.4, 46.3, 61.2 s measured; 15.3, 30.7, 46.0, 61.3 s predicted), and with the amplitudes to within 1.1%.

So one κ and ν taken from other periods reproduce wave transport in the rod at 300 s.

**Discrepancy: the mean decays faster in the model than in the rod.**
- The model − measured mean residual grows with distance: −0.17 °C at T1, −0.33 °C at T3, −0.58 °C at T5. The T5 mean-excess ratio is 0.589 in the model against 0.622 measured.
- Because the error grows along the rod after the T1 offset is removed (−0.41 °C at T5), it is a rod-model error in the steady heat loss m = √(ν/κ), not a boundary error.
- It is about 1σ of the model's own inputs: ν ± 1σ shifts the T5 mean by 0.42 °C, and T∞ ± 0.5 °C by 0.29 °C. It matches the 1.5σ m tension from Q3.
- The analytical prediction shows its own mean discrepancy at T2: it reads 0.33 °C below theory, beyond T2's 0.21 °C uncertainty. The same sign at every period points to a sensor offset.

---

## Conclusion

**What we learned.** Heat in the aluminum rod moves by diffusion with κ = 56.6 ± 3.2 mm²/s, and is lost from the surface at a rate ν = 2.08 ± 0.22 ks⁻¹ (h ≈ 14 W/(m²·K) with the assumed ρc). Three pieces of evidence support this:
- the same (κ, ν) pair describes the amplitude decay and phase lag at all five periods from 100 to 500 s (χ² = 8.0 for 8 dof);
- the √τ growth of ℓ_amp and ℓ_phase follows κk² = ν + iω;
- a TEC–rod simulation using κ and ν from other periods reproduces the 300 s amplitude ratios and lags along the rod within 0.01 and 0.6°.

The oscillation analysis is robust: Bi⊥ ≈ 3 × 10⁻⁴, the tip reflection is ≤ 1.5%, and the global and two-stage fits agree.

**What limits it.**
- κ's uncertainty is dominated by the assumed ±3 mm sensor positions. This error is typical for hand-measured lengths, but might be too much.
- The steady heat-loss comparison is limited by an varring room temperature (over multiple days) and unacounted for sensor offsets (deemed unecessary earlier). The mean profile implies a slightly lower m (5.55 ± 0.14 m⁻¹) than the oscillation (6.07 ± 0.32 m⁻¹).
- The 100 s data are distorted at the boundary.


**Next step.** The single most useful next measurement is to log room temperature with an independent thermometer during a production run, and to impliment thermistor calibration against the TEC. Together those remove the T∞ and T2-offset uncertainties that limit the mean-profile m. We could then tell whether the mean and the oscillation really imply different heat loss (for example, h depending on temperature) or the tension is a calibration artifact. Re-measuring the hole positions with calipers would also shrink κ's systematic error.
