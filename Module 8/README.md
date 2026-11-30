Run the GUI from the repo root (use the venv outside iCloud, see Module 7 notes):

```bash
~/.venvs/phy39a_repo/bin/python "Module 8/Python/serial_plot_mod8.py"
```

Module 8 is the Module 7 six-thermistor rig driven with a sinusoidal base temperature (Angstrom method). Control calculations run in the Python GUI; the Arduino reads the sensors, applies signed PWM commands, and enforces the TEC cutoff. Files:

- `Python/serial_plot_mod8.py`: Manual, feedforward-only, P-only, PI, and two diagnostic raw-PWM modes, plus a sinusoidal setpoint `Tset(t) = Ta + Tb sin(2πt/τ)` (τ ≥ 100 s, commanded peak limited to 58 °C), room-temperature entry, and a choice of feedback sensor (TEC or T1). Writes `data/raw_mod8_<time>.csv` and `data/pi_log_mod8_<time>.csv`.
- `Python/feedforward_curve_mod8.py`: inverts the measured susceptibility curves (`data/pwm_steady_state.csv`, from Module 4) into `uff(Tset)`; writes `data/feedforward_uff_mod8.csv/.png`.
- `Python/analyze_angstrom_mod8.py`: boundary metrics, per-sensor amplitude/phase, ordering check, settling criterion, one summary row per run in `data/angstrom_summary_mod8.csv`.
- `Python/calibrate_thermistors_mod8.py`: unchanged copy of the optional relative calibration.

## 1. Channel and safety verification

| Item | Status |
|------|--------|
| Channels | Experimenter confirmed `tec_C` = A0 (embedded TEC thermistor) and `rod1_C`…`rod5_C` = A1…A5 = T1…T5, in increasing distance from the TEC. Temperatures are in °C; time is in seconds. The sketch uses the same conversion for all six channels. |
| Safety limits (sketch) | TEC-temperature software cutoff trips **above** 60 °C and resets **below** 55 °C; a TEC ADC fault outside 10–1013 counts forces output off. PWM is clamped to 0–255. A rod-channel fault reports `nan` but does not itself trip the Arduino cutoff. |
| Physical thermal cutoff | Experimenter reports that it works and cuts off at 60 °C; location and independent test details are not recorded. Do not run near the cutoff. |
| Correction coefficients | The Module 8 GUI and analyzer use raw readings; no Module 8 correction files are present. Two Module 7 calibration tables exist, but their TEC reference varied only from 21.21 to 21.22 °C and their fitted slopes are near zero. They are not validated across the experiment's temperature range and are **not applied**. |
| Common-bath result | Not performed. At the start of the current run, all six channels read 23.71–23.91 °C, a 0.20 °C spread. The experimenter also reports agreement within 1 °C at room temperature. This is not a common-bath test or proof of agreement across the working range. |
| Positions from rod 1 | T1 = 0, T2 = 0.025 m, T3 = 0.050 m, T4 = 0.075 m, T5 = 0.100 m; L = 0.283 m. Positions and analysis length confirmed by the experimenter; position uncertainty not confirmed |
| Initial placement | T1 is in the first hole at x = 0; T2–T5 follow at approximately one-inch intervals. This is the current oscillatory measurement map, separate from the earlier Module 7 stationary-profile map. |

`analyze_angstrom_mod8.py` repeats the ordering check on every sinusoid run (amplitude falls and lag rises from T1 to T5).

### GUI control and logging

Both **Oscillate PWM ±** and **Raw PWM heating** request `ua + ub sin(2πt/τ)`, where `ua` sets the mean signed PWM and `ub` the amplitude. For the zero-centered diagnostic, enter `ua = 0`, `ub = 100 PWM`, and choose a period of 100, 200, or 500 s; press **Start sinusoid**. The requested command ranges from −100 (cooling) to +100 (heating), without feedforward or cooling compensation. For example, `ua = 70`, `ub = 50` requests 20–120 PWM. Commands are clamped to ±255 and may be overridden by safety limits; clipping changes the actual mean. The PWM plot shows cooling as negative. Press **Stop sinusoid** to request zero PWM before changing settings. Both modes require `ub > 0`; heating-only also requires `ua > ub`. Neither mode is temperature-regulated: monitor measured TEC temperature and respect the cutoff.

Feedforward-only interpolates the measured `pwm_steady_state.csv` curve, shifted so its zero-PWM point matches the entered room temperature. A target outside the measured curve is extrapolated linearly from the nearest measured segment (the PWM is still clamped to ±255). Control is stopped only by the over-temperature cutoff: if the TEC thermistor reads above 58 C, the GUI switches to Manual with PWM 0. P and PI optionally add feedforward to their heating-equivalent controller command. The negative combined command is multiplied by the fitted slope ratio `r = χh/χc` before saturation; negative feedforward is converted to the same units first so it is not compensated twice. Conditional integration checks the compensated candidate against saturation. Manual and diagnostic PWM bypass compensation.

The Arduino still sends its original `DATA,time_s,tec_C,rod1_C,rod2_C,rod3_C,rod4_C,rod5_C,pwm,heat_cool,setpoint_C,safety` record; the GUI writes each accepted raw record unchanged to the raw CSV. The separate PI log records the GUI's mode, waveform parameters, controller output, ratio, observed signed PWM, and all rod readings. Its requested command is computed **after** the measurement and sent for a subsequent sample, while observed PWM is from the current Arduino record; they are not an atomic command/measurement pair. A new Arduino-origin combined record with millisecond timestamps and controller metadata has **not** been implemented. Malformed lines and missing records are reported; after more than three seconds without a record the GUI requests PWM zero. This is not a hardware communication watchdog and cannot stop output if the serial link has failed. The Arduino's independent TEC cutoff remains necessary.

The [placement rationale](https://sethfraden.github.io/Phys39F26-course/labs/lab-09/#choose-sensor-positions-for-the-quantity-being-measured) balances a measurable downstream amplitude against enough separation to resolve phase and amplitude differences. After short- and long-period pilots, move sensors closer if the downstream signal is too small, or farther apart if neighboring changes are too small to resolve. Remeasure and record all positions and uncertainties after any change; retain at least three sensors with measurable amplitude and phase at each selected period. No pilot-based changes have yet been recorded.

**Trial safety:** The experimenter has changed the stop criterion to use the TEC temperature (also called T0), rather than a T1 threshold. The existing Arduino software cutoff forces PWM off above 60 °C and resets only below 55 °C; preserve this hysteresis and the independent physical cutoff. Do not run near the cutoff: choose a lower target and allow for overshoot. Use periods of at least 100 s, monitor sensor validity and safety status, and stop the trial if a safety limit or the physical cutoff is reached. The current GUI permits a commanded sinusoidal peak up to 58 °C; that setpoint limit does not guarantee the measured TEC temperature will stay below the cutoff.

## 2. Prediction: a periodically heated rod

### Model and boundary

Following [Module 7, Part III](https://sethfraden.github.io/Phys39F26-course/labs/lab-08/#model), let the excess temperature be θ(x,t) = T(x,t) − T∞. Here T∞ is the surrounding room temperature: the room is treated as a large reservoir whose temperature is not appreciably changed by the rod. Initially model the rod as semi-infinite, x ≥ 0:

```text
∂θ/∂t = κ ∂²θ/∂x² − νθ
```

The left side is local thermal storage, the first term on the right is axial diffusion, and the second is lateral heat loss to the room. Every term has units K/s. Thermal diffusivity κ = α = k/(ρc) has units m²/s; Module 7 used α for the same quantity. The lateral loss rate ν = hP/(ρcA) has units s⁻¹, where k is thermal conductivity, ρ density, c specific heat, h the lateral heat-transfer coefficient, P the perimeter, and A the cross-sectional area. Assume constant material properties, linear lateral heat loss, constant T∞, and uniform temperature across each cross section.

The measured rod temperature T1 at the first hole defines the analysis base, not the TEC setpoint or its embedded thermistor. For the oscillating component, choose the time origin so that

```text
θosc(0,t) = θb cos(ωt),       ω = 2π/τ,
```

where τ is the period in seconds, ω is in rad/s, and θb is the measured T1 oscillation amplitude. We seek the settled periodic response, after initial transients have decayed. If T1 oscillates about a mean above room temperature, the total excess temperature also has a stationary mean profile: θ = θmean(x) + θosc(x,t). Linearity permits treating the two separately; the boundary above applies to the oscillating component, not necessarily the total excess temperature.

### Qualitative prediction, before solving

Sketch of the **oscillating component** versus time at the base and two increasing distances, 0 < xa < xb. All three rows use the same vertical scale and their own zero line; the symbols are schematic, not measurements:

```text
time →       0               τ
T1           █ ▇ ▄ ▂ ▁ ▂ ▄ ▇ █ ▇ ▄ ▂ ▁
at xa        ▆ ▆ ▆ ▄ ▂ ▂ ▂ ▄ ▆ ▆ ▆ ▄ ▂
at xb        ▄ ▅ ▅ ▅ ▄ ▃ ▃ ▃ ▄ ▅ ▅ ▅ ▄
```

Predict that all locations eventually oscillate at the **same period** as T1, but their amplitudes decrease and their peaks occur later as distance increases. Their mean temperatures need not be equal: the stationary mean profile is separate from the oscillation. A **shorter period** should make the oscillation attenuate more rapidly with distance and increase the phase lag at a fixed distance. The corresponding time delay need not increase: phase lag and delay in seconds are related by Δt = Δφ/ω.

### Check against the solution

Write θosc = Re[θb exp(iωt − qx)], with q = a + ib and a > 0 so the response remains bounded as x → ∞. Substitution gives κq² = ν + iω. For ω > 0,

```text
a = sqrt((sqrt(ν² + ω²) + ν)/(2κ))
b = sqrt((sqrt(ν² + ω²) − ν)/(2κ))

θosc(x,t) = θb exp(−ax) cos(ωt − bx).
```

Thus the amplitude ratio relative to T1 is exp(−ax), the phase lag is bx radians, and the delay is bx/ω seconds. Both a and b increase with ω, supporting the shorter-period prediction for attenuation and phase. Compare phases without confusing a lag modulo one cycle with the accumulated lag; unwrap phases where necessary.

This is a **semi-infinite** prediction, not a guarantee for the actual finite rod. The tip's importance for an oscillation depends on the period. Departures from the sketch can reflect finite-length effects, transients, imperfect base forcing, sensor uncertainty, or limitations of the model.

### Quantitative predictions

Use the Module 7 planning values k = 167 W/(m K) and h = 10 W/(m² K), with estimated aluminum properties ρ = 2700 kg/m³ and c = 900 J/(kg K). These are **assumed planning inputs**, not measured properties. For the confirmed diameter d = 0.011 m, P/A = 4/d, giving

```text
κ = k/(ρc) = 6.87 × 10⁻⁵ m²/s
ν = 4h/(dρc) = 1.50 × 10⁻³ s⁻¹.
```

The periods below are examples, not claims about the current run. At 150 s, ω = 0.04189 rad/s, a = 17.77 m⁻¹ and b = 17.15 rad/m. At 100 s, ω = 0.06283 rad/s, a = 21.64 m⁻¹ and b = 21.13 rad/m. The resulting predictions use measured T1 as the base; multiply a listed amplitude ratio by the fitted T1 amplitude to obtain the amplitude in °C or K.

| Sensor | x (m) | 150 s amplitude / T1 | 150 s phase lag (°) | 150 s delay (s) | 100 s amplitude / T1 | 100 s phase lag (°) | 100 s delay (s) |
|--------|-------|----------------------|---------------------|-----------------|----------------------|---------------------|-----------------|
| T1 | 0.000 | 1.000 | 0.0 | 0.0 | 1.000 | 0.0 | 0.0 |
| T2 | 0.025 | 0.641 | 24.6 | 10.2 | 0.582 | 30.3 | 8.4 |
| T3 | 0.050 | 0.411 | 49.1 | 20.5 | 0.339 | 60.5 | 16.8 |
| T4 | 0.075 | 0.264 | 73.7 | 30.7 | 0.197 | 90.8 | 25.2 |
| T5 | 0.100 | 0.169 | 98.3 | 40.9 | 0.115 | 121.1 | 33.6 |

For example, at T5 the shorter period lowers the predicted amplitude ratio from 0.169 to 0.115 and increases the phase lag from 98.3° to 121.1°, even though the delay in seconds decreases. At these periods aL is about 5.0 and 6.1, respectively, so the oscillation is already strongly attenuated by the tip in the semi-infinite prediction. That does not establish the tip condition or the validity of the stationary profile.

For an absolute-temperature prediction, a room-temperature estimate and the measured T1 mean are also needed. With an insulated-tip assumption the stationary component is

```text
Tmean(x) = T∞ + (T1,mean − T∞) cosh[m(L − x)] / cosh(mL),
m = sqrt(ν/κ) = 4.67 m⁻¹.
```

Add θosc(x,t) to this mean, using the fitted T1 amplitude and phase. The beginning of `raw_mod8_20261109_103950.csv` has PWM off and rod readings 23.71–23.91 °C; their first-sample average is 23.83 °C. Use this only as a **room-temperature proxy** for that run, assuming the rod was equilibrated with the room; the log does not independently measure room temperature. Do not apply it to a different day's run.

### Return to the sketch: current run

The current `20261109_103950` recording, checked through 522.25 s, was in MANUAL mode with PWM = 0 and a constant 30 °C setpoint. It therefore supplies a baseline, **not a sinusoidal pilot**. Measured amplitudes, lags, and a comparison with the predictions cannot yet be determined from it. The prediction table above uses the confirmed current sensor positions and assumed material and loss parameters; it does not use a previous run.

For a settled pilot, plot measured T1 and two farther rod temperatures on the same time axis, subtracting each fitted mean and drift to compare oscillations. Record the actual period, window, amplitudes and phase lags relative to T1, and compare with the table. Check base-waveform quality and settling before interpreting disagreements. Repeat at a shorter period, provided the signal remains measurable. The analyzer's printed diffusivity estimate assumes zero side loss; it is not the κ estimate for the model above when ν is nonzero.

## 3. Feedforward (steady-state inversion)

The GUI's feedforward curve was calibrated on the TEC alone, before the current rod configuration; it is a controller input, not a measurement of this run. Enter the measured room temperature in the GUI. The attached rod adds side and axial loss, so expect extra droop in open loop.

### Open-loop sinusoid: prediction vs. measurement

Run `20261118_105010`, second sinusoid segment (started at 1139.8 s), feedforward-only (OPEN) with `Tset(t) = 40 + 16 sin(2πt/100 s)` °C, feedback and temperature from `tec_C`.

| | u_a (PWM) | u_b (PWM) | Mean temperature (°C) | Oscillation amplitude (°C) | Temperature phase lag relative to set point (°) |
|---|---|---|---|---|---|
| Steady-state prediction | 31.3 | 31.0 | 40.0 | 16.0 | 0 |
| Measured response | 31.2 | 31.4 | 40.9 | 4.03 | 79.0 |

- **Prediction:** u_a = (T_a − T_room)/χ_h and u_b = T_b/χ_h, using the Module 4 heating susceptibility χ_h = 0.516 °C/PWM. T_room = 23.85 °C is the average of all six channels during the first 9 s of the log, when PWM was 0 (range 23.66–23.97 °C). The room-temperature entry in the GUI for this segment, inferred from the logged feedforward (the entry itself is not logged), was ≈ 23.8 °C, consistent with this value. The predicted temperature response follows from the same steady-state susceptibility: mean = T_room + χ_h·u_a = 23.85 + 0.516 × 31.3 = 40.0 °C, and oscillation amplitude = χ_h·u_b = 0.516 × 31.0 = 16.0 °C. A steady-state (quasi-static) model assumes the temperature follows the command instantly, so the predicted phase lag is 0°.
- **Measured:** least-squares fit of `mean + A sin(ωt) + B cos(ωt)` at the commanded 100 s period over the 9 complete steady-state cycles, 1639.8–2539.8 s (1282 samples). Each of these cycles meets the settling criterion relative to the previous cycle (change in mean < 0.15 °C, amplitude < 2%, phase < 2°). The first five cycles (from 1139.8 s) were still warming (fitted means 33.5, 38.4, 39.8, 40.3, 40.6 °C) and are excluded. Per-cycle fits over the steady window range from 40.69 to 41.12 °C in mean (a slow upward drift of ≈ 0.4 °C over 9 cycles), 4.02–4.04 °C in amplitude, and 78.5–79.5° in lag. u_a and u_b are the mean and fundamental amplitude of the applied signed PWM (`u_applied`, range 0 to +63, so it never switched to cooling).
- The feedforward command matches the prediction (u_a, u_b within about 1%), and the mean temperature comes within 1 °C of T_a. The oscillation does not: at τ = 100 s the TEC's thermal lag cuts the amplitude to 25% of the set-point amplitude and delays it by 79° (≈ 22 s). The quasi-static prediction holds for the mean but not for the oscillation at this period.
- An earlier sinusoid segment in the same log (18.8–625 s) had only one cycle that met the settling criterion, and its GUI room entry was ≈ 22 °C, giving u_a ≈ 34.7 PWM and mean ≈ 42.3 °C. It is not used here.

### P / PI control with the sinusoid

All runs: `Tset(t) = 40 + 16 sin(2πt/τ)` °C, feedforward on, room entry 23.8 °C, feedback from `tec_C`. Requested amplitude is 16 °C. Each row is fitted at the commanded period over complete cycles that meet the settling criterion (change from the previous cycle in mean < 0.15 °C, amplitude < 2%, phase < 2°). RMS tracking error is `sqrt(mean((Tset − T_TEC)²))` over the same samples. PWM saturation is the fraction of samples with |applied PWM| = 255.

| Period (s) | Trial | Kp (PWM/°C) | Ki (PWM/(°C·s)) | Sample intervals | Mean TEC temp (°C) | Amplitude ratio (fitted/requested) | Phase lag (°) | RMS tracking error (°C) | PWM saturation | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| 100 | P only | 3 | 0 | 515.6–1115.6 s (6 cycles, 852 samples) | 40.2 | 0.554 (8.87 / 16 °C) | 58.0 (≈ 16 s) | 9.6 | 0% (applied −140 to +100) | Run `20261118_114015`. Settled from the 3rd cycle. Compared with open loop (0.25, 79°), amplitude ratio more than doubled, lag fell by 21°. Matches the linear prediction for Kp = 3 (0.56, 60°). TEC range 31.6–49.2 °C. |
| 100 | Initial PI | 3 | 0.1 | 510.4–910.4 s (4 cycles, 568 samples) | 40.0 | 0.682 (10.91 / 16 °C) | 68.7 (≈ 19 s) | 11.1 | 0% (applied −206 to +115; no anti-windup holds) | Run `20261123_104339`. Only 4 settled cycles (run stopped at 926 s), one short of the 5-cycle target. Settled from the 4th cycle. Compared with P only: mean offset removed (40.2 → 40.0 °C) and amplitude ratio up (0.55 → 0.68), but lag rose by 11° and RMS error rose by 1.5 °C. Matches the linear prediction for Ki = 0.1 (0.68, 70°). I term ±25 PWM. TEC range 29.4–51.0 °C in steady state; 53.4 °C peak in the first cycle. |
| 100 | PI tuning | 5 | 0.03 | 1750.3–2350.3 s (6 cycles, 853 samples) | 40.1 | 0.711 (11.38 / 16 °C) | 49.9 (≈ 14 s) | 8.7 | 0% (applied −218 to +119; no anti-windup holds) | Run `20261123_104339`, sinusoid from 1250.3 s. Amplitude and lag settled after the 1st cycle. The mean drifted down ≈ 0.2 °C/cycle until the 6th cycle, as the small Ki slowly removed the offset (40.8 → 40.0 °C). Best of the 100 s runs: lowest lag and RMS error, highest amplitude ratio. Matches the linear prediction for Kp = 5, Ki = 0.03 (0.71, 51°, cooling peak ≈ −216). I term −9 to +5 PWM. TEC range 29.0–51.7 °C in steady state; 52.3 °C peak in the first cycle. |
| 200 | PI with selected 100 s gains | 5 | 0.03 | 2819.7–3819.7 s (5 cycles, 1423 samples) | 40.0 | 0.898 (14.37 / 16 °C) | 31.5 (≈ 17.5 s) | 5.9 | 0% (applied −143 to +96; no anti-windup holds) | Run `20261123_104339`, sinusoid from 2419.7 s. Settled from the 3rd cycle, faster than at 100 s. Compared with the same gains at 100 s: amplitude ratio up (0.71 → 0.90), phase lag down (50° → 31.5°), RMS error down (8.7 → 5.9 °C); the time delay is slightly longer (14 → 17.5 s). The last cycle's mean dipped 0.14 °C with no setting change, together with a similar drop at T5, probably an ambient disturbance. I term −12 to +4 PWM. TEC range 25.8–54.5 °C in steady state; 55.3 °C peak in the first cycle, within 3 °C of the 58 °C cutoff. |
| 200 | PI retuning if needed | | | | | | | | | |
| 300 | PI with selected 200 s gains | 5 | 0.03 | 4668.9–4968.9 and 5268.9–6168.9 s (4 cycles: 2, 4, 5, 6; 1706 samples) | 40.0 | 0.975 (15.60 / 16 °C) | 22.7 (≈ 19 s) | 4.4 | 0% (applied −105 to +87; no anti-windup holds) | Run `20261123_104339`, sinusoid from 4068.9 s, stopped at 6280 s. Cycle 3 (4968.9–5268.9 s) excluded as an outlier: its mean jumped +0.36 °C (amplitude +0.5%, lag +0.3°), consistent with an ambient warm-up; the integral term pulled the mean back by cycle 4. Compared with the same gains at 200 s: amplitude ratio 0.90 → 0.975, lag 31.5° → 22.7°, RMS error 5.9 → 4.4 °C; the time delay is about the same (17.5 → 19 s). I term −13 to +8 PWM. TEC range 24.5–55.9 °C, about 2 °C below the 58 °C cutoff. |
| 300 | PI tuning if needed | | | | | | | | | |

Conventions: PWM > 0 with direction HEAT drives pin 9 (heating); direction COOL drives pin 10 (cooling); the GUI shows applied PWM from the Arduino record and the sign from `heat_cool` (1 = heat). Confirm with TEC power off and a small command before energizing.

## 4. Ångström analysis and A5 figure groups

The A5 draft is [A5_draft.md](A5_draft.md), and the S18 evidence table is [S18_evidence_table.md](S18_evidence_table.md). Stage 2 and Stage 3 extras:
- `Python/summarize_raw_pwm_mod8.py` → `data/raw_pwm_mod8.csv`
- `Python/simulate_focused_pi_mod8.py` → `data/A5_1b_focused_pi_sim_100s.png`

Regenerate everything from the repo root, in this order (the later scripts read the earlier CSVs):

```bash
PY=~/.venvs/phy39a_repo/bin/python
$PY "Module 8/Python/fit_lengths_mod8.py"            # time fits, spatial fits, q, q', kappa, nu, mean profile
$PY "Module 8/Python/plot_boundary_control_mod8.py"  # group 1
$PY "Module 8/Python/plot_theory_traces_mod8.py"     # theory-only traces (300 s)
$PY "Module 8/Python/plot_theory_traces_mod8.py" --overlay   # theory vs measured (300 s)
$PY "Module 8/Python/simulate_tec_rod_mod8.py"       # group 4: numerical TEC-rod model
```

**Analysis inputs.**
- **Periods:** 100 s and 200 s come from `20261123_104339` (Tb = 16 °C). 300, 400 and 500 s come from `20261129_185238` (Tb = 10 °C). Both are PI runs with Kp = 5 and Ki = 0.03.
- **Positions:** T1 = 0, then 25, 50, 75, 100 mm, each ±3 mm (assumed). L = 0.283 ± 0.003 m.
- **Room temperature T∞:** the mean of all six channels on the pre-heating plateau, ±0.5 °C: 23.79 °C on 11/23 and 21.12 °C on 11/29.
- **Retained cycles:** the longest run of consecutive cycles whose cycle-to-cycle change is below 5% in amplitude, 2° in phase and 0.2 °C in mean, on every rod sensor. This gives 100 s cycles 6–7, 200 s cycles 2–5, 300 s cycles 7–9, 400 s cycles 3–6, and 500 s cycles 5–7.
- **Departure:** 100 s has only two settled cycles. No other period has five.

| Group | Figures | Data and per-sensor diagnostics |
|---|---|---|
| 1. Boundary control (A5 Q1) | [A5_1_boundary_control.png](data/A5_1_boundary_control.png); raw-PWM S18.3 traces: [100 s](data/S18_zero_100_20261119.png), [200 s](data/S18_zero_200_20261119.png), [300 s](data/S18_zero_300_20261119.png) | [boundary_control_mod8.csv](data/boundary_control_mod8.csv); table in section 3 |
| 2. Characteristic lengths (A5 Q2) | [lengths_model_mod8.png](data/lengths_model_mod8.png) (shared κ, ν curves and fitted points); [lengths_mod8.png](data/lengths_mod8.png) (fitted points and Module 7 band) | [kappa_nu_mod8.csv](data/kappa_nu_mod8.csv), [lengths_mod8.csv](data/lengths_mod8.csv) |
| 3. Spatial fits (A5 Q3) | [lengths_spatial_fits_mod8.png](data/lengths_spatial_fits_mod8.png) (ln B, unwrapped phase, mean profile, normalized residuals, all five periods) | [lengths_sensor_fits_mod8.csv](data/lengths_sensor_fits_mod8.csv) (a_i, B_i, φ_i, time-fit residual RMS, spatial residuals) |
| 4. Integrated comparison (A5 Q4) | [theory_vs_measured_300s_mod8.png](data/theory_vs_measured_300s_mod8.png), [A5_4_integrated_comparison_300s.png](data/A5_4_integrated_comparison_300s.png); theory only: [theory_traces_300s_mod8.png](data/theory_traces_300s_mod8.png) | [integrated_comparison_300s_mod8.csv](data/integrated_comparison_300s_mod8.csv) |

### Where the analysis shows each required item

The primary method has two stages. First, each sensor trace is fitted for a_i, B_i and φ_i. Then those values are fitted against position. [fit_lengths_mod8.py](Python/fit_lengths_mod8.py) runs both stages and the optional global fit, and prints every number below.

| Required item | Shown in |
|---|---|
| Imported raw data and selected fitting interval | [lengths_raw_intervals_mod8.png](data/lengths_raw_intervals_mod8.png): full sinusoid segment for each period; retained cycles in blue, excluded cycles in grey, ✓/✗ cycle test |
| TEC tracking and measured rod-base waveform | [A5_1_boundary_control.png](data/A5_1_boundary_control.png): Tset, TEC and T1; [boundary_control_mod8.csv](data/boundary_control_mod8.csv) |
| Sinusoid fit for every retained sensor | `data/lengths_timefits_{100,200,300,400,500}s_mod8.png`: data, fit and time residuals for T1–T5; a_i, B_i, φ_i in the legend |
| a_i against position and finite-rod fit giving mL and m | [lengths_spatial_fits_mod8.png](data/lengths_spatial_fits_mod8.png), right column (legend gives mL and m ± σ) |
| Amplitude and unwrapped phase against position | Same figure, left and centre columns |
| q and q′ with units and uncertainty | Same figure legends; [lengths_mod8.csv](data/lengths_mod8.csv) |
| κ and ν | [kappa_nu_mod8.csv](data/kappa_nu_mod8.csv); group 2 below |
| Characteristic-length plot from measured parameters, fitted lengths, temperature histories | [lengths_model_mod8.png](data/lengths_model_mod8.png); [theory_traces_300s_mod8.png](data/theory_traces_300s_mod8.png) and [theory_vs_measured_300s_mod8.png](data/theory_vs_measured_300s_mod8.png) |
| Residuals and exclusions | Time residuals in the time-fit figures; normalized spatial residuals in the spatial-fit figure; exclusions listed below |
| Finite-length and transverse-Biot checks | [lengths_validity_mod8.png](data/lengths_validity_mod8.png), [validity_checks_mod8.csv](data/validity_checks_mod8.csv) |
| Optional global fit | [global_fit_mod8.csv](data/global_fit_mod8.csv) and the table below |

**Exclusions.**
- **Start-up cycles:** cycles before each retained window are excluded as start-up transients, because their cycle-to-cycle change failed the settling test.
- **Later cycles:**
  - 100 s cycles 8–10 fail the mean and phase tests.
  - 200 s cycles 6–7 fail the mean test because of the end-of-run warm-up.
  - 400 s cycles 7–10 fail on a uniform ambient warm-up of about 0.6 °C.
- **500 s mean profile:** excluded from the m comparison. The profile flattened after about 7600 s while the TEC mean and the oscillation stayed unchanged.
- **Not excluded but flagged:**
  - 100 s keeps only two cycles, and its T1 time residual (0.15 °C RMS) shows harmonic distortion.
  - T2's mean sits 0.26–0.49 °C below the cosh fit at every period, most likely a sensor offset. Removing T2 is not justified by any independent check, so it stays in.

**Validity checks.**
- **Transverse Biot (supports the 1-D model):** Bi⊥ = hR/(2k) = νd²/(16κ) = 2.8 × 10⁻⁴ from the shared κ and ν, and 2.5–5 × 10⁻⁴ at each period, all ≪ 1.
  - The oscillation's thermal penetration depth √(2κ/ω) is 42–95 mm, against R = 5.5 mm (R/δ = 0.06–0.13).
  - So each cross section is isothermal, and a surface thermistor reads the cross-section mean.
- **Finite length, oscillation (supports semi-infinite fits):** the tip reflection |e^(−2k(L−x))| at T5 is 0.0002 at 100 s, rising to 0.015 at 500 s. The finite-tip complex fits change q and q′ by at most 0.35σ.
  - The limit shows at the longest period: at 500 s the 1.5% correction at T5 is comparable to T5's amplitude uncertainty (about 2%).
  - Longer periods, or sensors beyond about 0.12 m, would need the finite-tip expression.
- **Finite length, mean profile (limits semi-infinite):** with mL ≈ 1.6, the insulated tip raises the mean profile at T5 by 4–8% above e^(−mx). That is well above the mean uncertainty, so the mean must use the finite cosh model, as it does here.

**Global fit compared with the two-stage fit.** All five T_i(t) of a period are fitted at once. They share q, q′, B₀ and φ₀; each sensor keeps its own mean and drift, and is weighted by its time-fit residual RMS.
- **Uncertainty handling:** the residuals are strongly autocorrelated (lag-1 correlation 0.88–0.99). The formal σ (0.01–0.04 m⁻¹) is inflated by √((1+ρ)/(1−ρ)).
- **Like-for-like comparison:** neither column includes the ±3 mm position systematic, which is shared by both methods and dominates the two-stage total.

| τ (s) | q global | q two-stage (stat) | q′ global | q′ two-stage (stat) | Global χ²/dof |
|---|---|---|---|---|---|
| 100 | 23.56 ± 0.15 | 23.97 ± 0.20 | 22.35 ± 0.15 | 22.56 ± 0.37 | 1.42 |
| 200 | 17.36 ± 0.16 | 17.39 ± 0.16 | 15.94 ± 0.16 | 15.97 ± 0.15 | 1.11 |
| 300 | 14.37 ± 0.26 | 14.34 ± 0.14 | 12.85 ± 0.27 | 12.85 ± 0.10 | 1.04 |
| 400 | 12.50 ± 0.11 | 12.50 ± 0.09 | 11.08 ± 0.11 | 11.08 ± 0.05 | 1.07 |
| 500 | 11.53 ± 0.13 | 11.55 ± 0.18 | 9.69 ± 0.13 | 9.69 ± 0.08 | 1.04 |

- **200–500 s:** the two methods agree to within 0.03 m⁻¹. The global residual RMS per sensor is within 0.005 °C of the two-stage value.
- **100 s:** the global q is 0.41 m⁻¹ lower, about 1.6σ. Here the global fit weights T1 most heavily, and T1 is distorted at 100 s (residual 0.18 °C against 0.15 °C).
- **Conclusion:** the two-stage method gives the same parameters with comparable uncertainty, and it keeps the per-sensor behaviour, phase unwrapping and exclusions visible. It stays the primary method.

**What each length means physically (300 s theory traces).**
- **l_mean = 1/m = 178 mm:** the steady side-loss length, √(κ/ν), the balance of axial conduction against lateral loss. It has no ω, so it doesn't depend on period. Across one l_mean, the insulated tip leaves 0.46 of the excess, not 1/e.
- **l_amp = 1/q = 69.7 mm:** the oscillation amplitude falls by 1/e over this distance.
- **l_phase = 1/q′ = 77.8 mm:** the phase lag grows by 1 rad over this distance; Δt = Δφ/ω = 47.7 s at 300 s.
- **Period dependence:** both oscillation lengths come from κk² = ν + iω, so they grow roughly as √τ. Because ω/ν ≈ 10 at 300 s, the response is nearly pure diffusion, with l_phase slightly longer than l_amp.
- **Resolvability:** a 1 rad lag occurs at x = 78 mm, where the amplitude is still 1.4 °C. That is far above the 0.05 °C fit residual, so it is resolvable within the sensor span.

### Group 1: boundary control

At 100 s, with matched settings (Ta = 40 °C, Tb = 16 °C, feedforward on), the TEC amplitude ratio and lag were:

| Controller | Amplitude ratio | Lag | RMS error |
|---|---|---|---|
| Feedforward only | 0.25 | 79° | 11.2 °C |
| P (Kp = 3) | 0.55 | 58° | 9.6 °C |
| Initial PI (Kp = 3, Ki = 0.1) | 0.68 | 69° | 11.1 °C |
| Selected PI (Kp = 5, Ki = 0.03) | 0.71 | 50° | 8.7 °C |

With the same selected gains and no retuning, tracking improves at longer periods:

| Period | Amplitude ratio | Lag | RMS error |
|---|---|---|---|
| 200 s | 0.90 | 31.5° | 5.9 °C |
| 300 s (cycles 4–6) | 0.975 | 22.8° | 4.4 °C |
| 300 s production (Tb = 10 °C) | 0.99 | 22° | 2.7 °C |
| 400 s production | 1.03 | 17° | 2.2 °C |
| 500 s production | 1.05 | 14° | 1.7 °C |

No interval saturated the PWM. The TEC delay stays about 14–19 s, so the lag in degrees falls as the period grows. The rod analysis uses measured T1 as its boundary, so these tracking errors set how large the rod drive is, but they don't bias q, q′ or m.

### Group 2: characteristic lengths

κ = ω/(2qq′) and ν = κ(q² − q′²) agree across all five periods: χ² = 8.0 for 8 dof (p = 0.43), using statistical covariances.
- **Most departing period:** 400 s, against the other four: χ² = 4.0 for 2 dof (p = 0.13). That is not beyond the uncertainty.
- **Shared pair:** κ = 56.6 ± 3.2 mm²/s and ν = 2.08 ± 0.22 ks⁻¹, the covariance-weighted mean. The ± includes the ±3 mm position error, which is common to every period and dominates σ_κ.
- **Curves:** the model 1/q and 1/q′ curves pass through all ten fitted points. Those points also produced κ and ν, so this checks only that one pair describes all five periods.
- **Independent check:** the model gives 1/m = √(κ/ν) = 0.165 ± 0.009 m. The mean-profile fits give m = 5.55 ± 0.14 m⁻¹ for 100–400 s, and Module 7 gives 5.35 ± 0.23 m⁻¹. Both are 1.5–1.8σ below the model's 6.07 ± 0.32 m⁻¹, so the mean profile implies slightly less side loss than the oscillation does.
- **500 s mean profile (excluded):** after about 7600 s the mean profile flattened with no change in TEC mean or in the oscillation. Its m = 4.36 ± 0.18 m⁻¹ is excluded from this comparison.

### Group 3: spatial fits

| τ (s) | q (m⁻¹) | q′ (m⁻¹) | κ (mm²/s) | ν (ks⁻¹) | μ = mL | m = μ/L (m⁻¹) |
|---|---|---|---|---|---|---|
| 100 | 23.97 ± 0.55 | 22.56 ± 0.50 | 58.1 ± 1.1 | 3.8 ± 1.2 | 1.69 ± 0.12 | 5.98 ± 0.42 |
| 200 | 17.39 ± 0.38 | 15.97 ± 0.35 | 56.6 ± 0.7 | 2.7 ± 0.4 | 1.47 ± 0.09 | 5.19 ± 0.31 |
| 300 | 14.34 ± 0.33 | 12.85 ± 0.30 | 56.8 ± 0.7 | 2.3 ± 0.3 | 1.59 ± 0.06 | 5.63 ± 0.23 |
| 400 | 12.50 ± 0.29 | 11.08 ± 0.25 | 56.7 ± 0.5 | 1.9 ± 0.1 | 1.57 ± 0.06 | 5.55 ± 0.23 |
| 500 | 11.55 ± 0.32 | 9.69 ± 0.21 | 56.1 ± 1.0 | 2.2 ± 0.2 | 1.23 ± 0.05 | 4.36 ± 0.18 (drifted) |

- **Uncertainties:** κ and ν are statistical; the position systematic is in [lengths_mod8.csv](data/lengths_mod8.csv).
- **Finite-tip check:** the insulated-tip complex fit gives the same q and q′ within 1σ, and the tip reflection is at most 1.5% at T5. So the semi-infinite amplitude and phase fits are used.
- **Systematic residual:** T2's mean sits 0.26–0.49 °C below the cosh fit at every period.

### Group 4: integrated comparison (300 s, `20261129_185238`, 3757.9–4657.9 s)

**Theory against experiment.** The analytical traces are:

T = T∞ + (a₀ − T∞) cosh[(L − x)/l_mean]/cosh(L/l_mean) + B₀ e^(−x/l_amp) cos(ωt − x/l_phase + φ₀)

- **Lengths:** l_mean = 178 mm, l_amp = 69.7 mm, l_phase = 77.8 mm.
- **Boundary values:** a₀, B₀ and φ₀ are from the T1 fit, which also aligns the traces in time.
- **Independence:** the lengths are fitted to this same interval, so this is a consistency check, not an independent test.
- **Agreement:** peak timing. The measured delays behind T1 are 15.5, 30.4, 46.3 and 61.2 s, against predicted 15.3, 30.7, 46.0 and 61.3 s (Δφ = x/l_phase, Δt = Δφ/ω). Amplitudes agree within 1.1%.
- **Discrepancy:** T2's mean is 0.33 °C below the prediction (33.15 against 33.47 °C), and its residual RMS is 0.33 °C against 0.08–0.12 °C at T3–T5.
  - This exceeds T2's effective mean uncertainty of 0.21 °C and is 3.5× the 0.09 °C rod-to-rod offset spread.
  - It has the same sign at every period, so it is most likely a T2 offset or a position error, not rod physics.

**Numerical model** ([simulate_tec_rod_mod8.py](Python/simulate_tec_rod_mod8.py)). No matching Stage 3 TEC–rod simulation existed, so this is a new one at the same settings as the run.
- **Settings:** Tset = 40 + 10 sin(2π(t − 1657.9 s)/300 s) °C, PI with Kp = 5 and Ki = 0.03, feedforward from the measured curve with the logged room entry of 21.3 °C, cooling ratio 3.76, PWM 0–255 sampled every 0.7 s.
- **TEC block:** one lump with C = 55.2 J/K and H = 0.690 W/K from the Module 6 inversion, driven by the measured susceptibilities χ_h = 0.516 and χ_c = 0.137 °C/PWM.
- **Rod:** a 1 mm Crank–Nicolson finite-volume rod with an insulated tip, d = 11 mm, and assumed ρc = 2.43 MJ/(m³ K).
- **Correspondence to the apparatus:**

| Model | Apparatus |
|---|---|
| TEC node | `tec_C` (A0), the feedback sensor |
| Rod node x = 0 | T1, the first hole |
| Nodes at 25, 50, 75, 100 mm | T2–T5 |
| x = L = 0.283 m, insulated | Rod tip |
| Conductance G | Contact plus the unmeasured rod stub from the TEC face to the T1 hole |

- **What is fitted, and to what:** κ = 56.6 mm²/s and ν = 2.05 ks⁻¹ come from the 100, 200, 400 and 500 s spatial fits, with 300 s excluded. G = 0.20 W/K is the only fitted parameter, fitted to the measured T1 trace on the **400 s** interval. So this comparison tests a different interval and period. The simulation is phased to the requested setpoint, so boundary-lag differences stay visible.

| Channel | Amplitude, measured / simulated (°C) | Lag behind Tset, measured / simulated | Mean, measured / simulated (°C) |
|---|---|---|---|
| TEC | 9.92 / 9.56 | 22.4° / 26.5° | 40.00 / 40.00 |
| T1 | 4.38 / 4.58 | 52.0° / 50.0° | 35.16 / 34.99 |
| T3 | 2.12 / 2.24 | 88.4° / 87.0° | 31.98 / 31.65 |
| T5 | 1.05 / 1.10 | 125.4° / 123.9° | 29.86 / 29.28 |

- **Boundary first:** the simulated rod base is 4.6% too large in amplitude, leads by 2°, and is 0.17 °C low in mean (RMS 0.26 °C).
  - These are boundary-model errors: the TEC lump and G. The simulated TEC lags 4° more than measured, and the simulation needs a mean PWM of 39 against 35 measured.
  - Raising G by 20% raises T1's amplitude by 10%, so G mostly sets the base amplitude.
- **Feature reproduced:** the oscillation's travel along the rod. Relative to each source's own T1, the amplitude ratios at T2–T5 match to within 0.01 (T5: 0.240 for both). The lags behind T1 match to within 0.6° (T5: 73.5° measured, 73.9° simulated).
  - The absolute T5 errors (+4.8% amplitude, −1.5° phase) equal the T1 boundary errors carried downstream, not rod-model errors.
- **Discrepancy:** the mean excess decays faster in the model than measured. The T5 mean-excess ratio is 0.589 simulated against 0.622 measured.
  - The sim − measured mean residual grows along the rod: −0.17 °C at T1, −0.33 °C at T3, −0.58 °C at T5. After removing the T1 offset, that leaves −0.41 °C at T5.
  - The growth with distance makes this a rod-model error in the steady heat loss, m = √(ν/κ).
  - It is about 1σ of the model's own inputs: ν ± 1σ moves the T5 mean by 0.42 °C, and T∞ ± 0.5 °C moves it by 0.29 °C. It matches the 1.5σ m tension in group 2, but on its own it doesn't show the model is wrong.

## Run procedure (hardware steps still to do)

For the A5-prioritized status of completed runs and remaining requirements,
see [S18_run_plan.md](S18_run_plan.md).

1. Start the GUI, confirm six temperatures, mode, setpoint and applied PWM update and a new `raw_mod8_*` / `pi_log_mod8_*` pair appears. Enter the measured room temperature.
2. Select Ta and Tb with a target well below the TEC cutoff to leave room for overshoot, and choose τ ≥ 100 s. Run **Open loop**, **P-only**, and **PI** with the same drive settings (same Ta, Tb, period, feedback sensor and feedforward setting), for at least 8 cycles each unless a stop condition is reached. Inspect measured TEC and T1, not just the command; a lower commanded peak does not guarantee the TEC stays below the cutoff.
3. For each run, from the repo root: `~/.venvs/phy39a_repo/bin/python "Module 8/Python/analyze_angstrom_mod8.py" <stamp> --t0 <s> --t1 <s> --period <s> --label OPEN|P|PI --positions 0 0.025 0.05 0.075 0.1`, then run the script with `--compare`. The explicit positions are essential: the script's defaults still use the old T4 and T5 positions.
4. If no mode gives an adequate T1 sinusoid, try P = 150 s or Tb = 10 °C and retune Kp, Ki. Never use P < 100 s (the GUI enforces it).
5. Keep ≥ 5 complete settled cycles (settling criterion in `analyze_angstrom_mod8.py`: per-cycle change in amplitude < 2%, phase < 2°, mean < 0.15 °C on every sensor) with measurable amplitude and phase on ≥ 3 rod sensors.
6. Pick a second period from the attenuation, phase lag and base tracking; repeat, wait for the transient to settle, retain ≥ 5 cycles.
