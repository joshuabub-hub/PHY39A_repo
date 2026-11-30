A5 is a concise scientific account integrating **theory, experiment, and simulation**, organized around the four questions below. It introduces no new measurements or simulations. The same plot or explanation may answer several questions; cite it once and refer back to it. Do not submit a second set of answers to every stage prompt.

Aim for about **4–6 pages of main explanation, including figures**, plus links to the supporting repository work. This is a guide to concision, not a reason to shrink figures or omit evidence. Use at most four main figure groups (multiple panels are welcome): boundary control, characteristic lengths, spatial fits, and the integrated temperature-history comparison. Combine panels or reuse a figure when helpful. Keep full derivations, additional trials, and diagnostic plots in the repository. No separate slide deck is required; organize the argument so that it can later support a clear oral presentation. **Treat this assignment as preparation for your final presentation.**

#### Part 1: Evidence That The S18 Procedure Was Followed

Your lab team keeps one S18 evidence table in its repository, with one row for each step from S18.1 through S18.10. Each row states the main result, links to the evidence for that step, and notes any departure from the procedure. Items 1–3 below apply to Part 1 of your individual A5 PDF as a whole, and item 1 is a single link to the team's completed table.

Include a short evidence list in your A5 PDF with these three items:

1. **S18 record.** Link to your team's completed [S18 evidence table](https://sethfraden.github.io/Phys39F26-course/labs/lab-09/#s18-evidence-table) in the submitted repository. For example, the S18.9 row links to the 100 s pilot file and fit, identifies the settled interval, and states whether the run passed the settling and sensor checks.  
2. **Data and code.** Link to the raw data used in your A5 figures and to the exact Git commit containing the analysis code that generated them.  
3. **Figure sources.** For each main figure that uses a measurement or simulation, identify the run and the time interval used. You can put this information in the figure caption.

#### Part 2: Measured Boundary-Control Comparison

**Question 1 — What made the measured TEC temperature track the setpoint, and why?** Use the results of S18.3–S18.8 to explain the limitations of uncompensated sinusoidal PWM, static feedforward, and P-only control, and what tuned PI improved. Distinguish a sinusoidal waveform from one with the requested mean, amplitude, and phase. State which conditions approached 16 \+ 40sin(2pit/tau) at 100, 200, and 300 s, using measured results and your numerical acceptance criteria. Explain any failure or safety-limited change rather than claiming the target was achieved.

Reuse one boundary-control figure group and a compact table of gains, units, mean error, amplitude ratio, phase shift, and RMS error. The table should summarize the common-setting feedforward/P/PI comparison and the initial and selected PI settings at the three periods; when no retuning was needed, say so. Use representative traces over at least three settled cycles and identify saturation or distortion where it affects your conclusion. Summarize the two raw-PWM modes using their existing evidence; extra main-text plots of every trial are unnecessary. Use the focused Stage 3 simulation to support the explanation of integral action and tuning. Explain why the measured rod-base T1, rather than the requested setpoint or embedded TEC temperature, supplies the boundary condition for the Angstrom analysis.

#### Part 3: Experiment, Simulation, And Theory

**Question 2 — What do the characteristic lengths mean in T(x,t)?** Present the temperature expression used to interpret your rod data, stating its boundary conditions and which form you used for the mean and oscillation. Reuse your Stage 6 **theoretical characteristic-length plot generated from measured parameters** over 100–500 s, including fitted length estimates and uncertainties. Identify the terms controlling the mean excess temperature, oscillation amplitude, and phase. Interpret l\_mean \= 1/m, l\_amp \= 1/q, and l\_phase \= 1/q\_prime; explain their period dependence and how it affects signal quality and sensor placement. Point to these effects in the temperature histories used for Question 4\. Reference your completed finite-rod checks and derivation in the notes; do not recopy the full derivation into A5.

**Question 3 — How do the measurements determine diffusivity and heat loss?** Reuse the spatial-fit figure and report q, qprime, kappa, and nu with units and uncertainties for all five production periods. Explain the reasoning from measured amplitudes and phase differences to

Kappa \= omega/2qq\_prime, nu \= kappa(q^2 \- q\_prime^2)

Identify the period that departs most from the shared model and say whether the discrepancy exceeds uncertainty. Use the mean-profile fit, residuals, and the existing finite-length and transverse-Biot checks to justify the retained sensors and identify the most important model limitation. Keep detailed fit outputs and algebra in the linked analysis.

**Question 4 — How well do theory, experiment, and simulation agree?** Reuse the single matched comparison from Stage 6\. Explain one agreement and one meaningful discrepancy between the measured histories, analytical rod prediction, and numerical TEC–rod model. Support the explanation with amplitudes, phase, residuals, or uncertainty, and distinguish control/sensor behavior from heat transport in the rod. State which inputs were measured, fitted, or assumed and whether the comparison is an independent test or a consistency check using the same data.

End with a short scientific conclusion: **what you learned about thermal diffusion and heat loss, what evidence supports it, and what limits the conclusion**. If a discrepancy matters, identify the one next measurement or model change that would best resolve it; carrying out that extension is not required for A5.

