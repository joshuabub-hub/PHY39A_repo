# Module 8 A5 Run Plan

This plan is limited to evidence required for [Lab 9 A5](https://sethfraden.github.io/Phys39F26-course/labs/lab-09/#a5-s18-evidence-boundary-control-analysis-and-angstrom-theory).
A5 itself introduces no new measurements or simulations; complete missing
required Stage work before writing it. Reuse an existing interval whenever it
meets the requirements below. Do not add optional frequency schedules, global
fits, extra control comparisons, or repeat the Module 7 mean-profile
measurement.

## Status from existing records

| A5 evidence | Existing record | Assessment |
|---|---|---|
| 100 s boundary control: feedforward, P, and PI | `20261118_105010` OPEN: 9 settled cycles; `20261118_114015` P: 6; `20261123_104339` initial PI: 4 and tuned PI: 6. | Candidate evidence for A5 Q1. The initial PI run is usable for the comparison if the analyzer confirms at least 3 consecutive settled cycles; do not repeat it solely because it missed an older 5-cycle target. |
| PI at 200 s | `20261123_104339`, selected 100 s gains, 5 settled cycles. | Candidate evidence for the 200 s result and a pilot/production interval, subject to the final-map and data-quality checks below. |
| PI at 300 s | `20261123_104339`, accepted cycles 2, 4, 5, and 6; cycle 3 was excluded. Cycles 4–6 form a three-cycle interval. | Candidate evidence for A5 Q1 if those three cycles pass analysis. It is not enough for five-cycle production data. |
| S18.3 zero-centered PWM | `20261119_102636`: 200 s has five settled cycles; 100 s has none; 300 s has only the final adjacent-cycle comparison settled. | Keep 200 s if its amplitude and settings match the period sweep. Repeat 100 s and 300 s for settled S18.3 results. |
| S18.4 positive-only PWM | `ua=55, ub=50` and `ua=55, ub=40` trials approached 58 °C and did not settle. The `ub=40` trial also lacks a matched zero-centered baseline. | No usable positive-only comparison. Do not repeat either setting. |
| Production rod records | Candidate 100 s and 200 s control intervals exist. No five-settled-cycle 300 s production interval is documented; no 400 s or 500 s interval is present. | Verify whether 100 s and 200 s can be reused. Obtain only the production intervals that remain missing. |

The existing S18.3 model table covers six one-lump cases, but uses assumed
room/initial temperatures and susceptibility values. Reuse it where those
inputs match; update only the comparisons that need to use measured inputs or
changed safe PWM settings. The Module 7 full-length mean-profile measurement
is a reuse item, not a new Module 8 run.

## Required work, in order

### 1. Complete S18.1–S18.2 evidence before acquiring more data

- Complete and document the common-bath check if it has not been done.
  Record the channel map, units, measured oscillatory sensor positions and
  uncertainties, correction choice, and measured room temperature.
  Room-temperature agreement alone is not the common-bath check.
- Verify and document the active safety limits and the existing cutoff
  behavior; do not run near a cutoff to test it.
- The procedure requires one Arduino record containing the listed timing,
  run/control metadata, setpoint/PWM, TEC, and T1–T5 fields. The current
  Arduino record is shorter and some metadata is in a separate PI log. Make
  the required record work and verify a saved sample before new production
  acquisition; preserve raw records unchanged.
- Create or update the team S18 evidence table with one evidence link, result,
  and any departure for each of S18.1–S18.10. Record the acquisition and
  analysis code version/commit used for A5.

### 2. Finish the required raw-PWM comparisons (S18.3–S18.4)

| Run to retain or collect | Required settings and acceptance |
|---|---|
| Zero-centered 200 s | Reuse the existing five-cycle settled interval if the selected PWM amplitude, sensor map, and saved metadata match the 100 s and 300 s S18.3 runs. |
| Zero-centered 100 s | Repeat/extend the existing unsettled trial until a settled fit interval is available. |
| Zero-centered 300 s | Repeat/extend the existing trial until a settled fit interval is available. |
| Positive-only 100 s | After a safety review, collect a settled, positive and unclipped waveform at the same `ub` as the zero-centered 100 s baseline. No safe numeric setting is established; do not reuse `ua=55` with `ub=50` or `ub=40`. If safety requires a different `ub`, match the zero-centered baseline and keep the S18.3 amplitude comparison consistent. |

Use the common time fit and the applied PWM. The A5 control comparison needs
at least three complete settled cycles; an interval also used as pilot or
production data must meet that use's five-cycle requirement. Reuse the
existing six-case S18.3 one-lump table and the paired S18.4 simulations where
their settings match. If safe settings change, update only the affected
model rows and plots. Save the S18.3 experimental table and S18.4 experimental
and simulation tables and their required aligned plots/residuals.

### 3. Complete the control evidence for A5 Question 1 (S18.5–S18.8)

- Analyze and reuse the existing **100 s feedforward/P/PI comparison** at
  common safe setpoint settings. Include the initial and selected PI trials,
  measured mean error, amplitude ratio, phase, RMS error, saturation, and
  representative traces over at least three settled cycles.
- Reuse the existing **200 s and 300 s PI** trials for the frequency-dependent
  results and selected-gain rows. Verify at least three consecutive settled
  cycles in the selected intervals; for 300 s, use cycles 4–6 if confirmed.
  State when no retuning was needed, and report the excluded 300 s cycle.
- Do **not** add OPEN or P-only runs at 200 s or 300 s: A5 asks for the
  common-setting feedforward/P/PI comparison at 100 s and PI settings/results
  at all three periods.
- Complete the single focused 100 s control simulation required for A5:
  P-only versus PI at the same `Kp`, changing only `Ki`, with at least three
  settled cycles. Reuse it in the A5 explanation of integral action.

Repeat a control run only if the existing interval fails the A5 three-cycle
check, lacks the required matched settings/evidence, or cannot support a
safe, truthful conclusion. A run stopped for safety is evidence of that
limitation; do not continue it to reach a cycle target.

### 4. Qualify pilots and complete the five-period production set

The 100 s and 200 s pilot checks can reuse qualifying control intervals; do
not schedule separate pilot runs if those records meet the checks. Reuse an
existing 100 s or 200 s interval for production only if it has the final
sensor map and operating settings, complete metadata, at least five complete
settled cycles, and measurable amplitude and phase at three or more rod
sensors.

| Production period | Current status | Required action |
|---:|---|---|
| 100 s | Candidate control intervals have at least five settled cycles. | Analyze and reuse one if it meets all production conditions; otherwise acquire one production interval. |
| 200 s | The PI interval has five settled cycles; the raw-PWM interval also has a five-cycle settled window. | Analyze and reuse one if it matches the final production map/settings and has complete metadata; otherwise acquire one production interval. |
| 300 s | Existing records do not document five consecutive settled production cycles. | Acquire one qualifying 300 s production interval. It may also refresh the selected 300 s PI result if run with those settings. |
| 400 s | No qualifying record identified. | Acquire one qualifying 400 s production interval. |
| 500 s | No qualifying record identified. | Acquire one qualifying 500 s production interval. |

Keep the final rod geometry and sensor map fixed for the five-period set.
Use the selected operating settings, changing only the period unless safety
or tracking requires a documented adjustment. For each period, wait for the
pilot-defined settling criterion, then retain five complete settled cycles;
confirm measurable amplitude and phase on at least three rod sensors. Preserve
startup transients, frequency changes, safety events, and unmodified raw
records. The optional automatic frequency schedule is not needed.

### 5. Finish the analysis and A5 synthesis

- For all five production periods, fit every retained sensor in time, inspect
  residuals, fit amplitude and unwrapped phase versus measured position, and
  report `q`, `q_prime`, `kappa`, and `nu` with units and uncertainty.
- Generate the measured-parameter characteristic-length plot and fitted
  length estimates with uncertainty. Include frequency consistency, the
  Module 7 mean-profile comparison, finite-length and transverse-Biot checks,
  and any exclusions. Do not reacquire the Module 7 mean profile.
- Use one matched settled run, normally 300 s, for the theory/experiment/
  numerical-model temperature-history comparison. Reuse a matching Stage 3
  TEC–rod simulation; if none matches, complete the single simulation needed
  for this A5 comparison. Compare the simulation's rod-base waveform with
  measured T1 before interpreting downstream differences.
- Prepare the four A5 figure groups: boundary control, characteristic
  lengths, spatial fits, and integrated comparison. Write the individual
  4–6 page A5 account with the S18 evidence-table link, raw-data and exact
  code-commit links, and run/interval sources in figure captions. Submit the
  individual PDF as `A5_Lastname.pdf`.

## Minimum remaining run list

1. Zero-centered 100 s and 300 s settled S18.3 runs.
2. One safe, settled positive-only 100 s S18.4 run, matched to a zero-centered
   100 s baseline.
3. One five-cycle 300 s production interval, plus five-cycle 400 s and 500 s
   production intervals. Reuse 100 s and 200 s production records if their
   final map, settings, metadata, settling, and sensor-signal checks pass.

The existing 100 s control comparison, 200 s PI result, 300 s PI result, and
200 s raw-PWM result are candidates for reuse, not automatic repeat runs.
Reuse the required focused P/PI simulation and S18.3/S18.4 one-lump results
where their settings match. The only standalone coupled TEC–rod simulation
needed is the matched comparison if no existing Stage 3 simulation fits it.
Do not schedule optional extensions or duplicate runs listed above.
