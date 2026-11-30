"""Theoretical rod temperature traces T(x, t) at the five sensor positions (Module 8).

Uses the fitted results written by fit_lengths_mod8.py for one period (default 300 s):
  mean:         T_inf + (a0 - T_inf) cosh[(L - x)/l_mean] / cosh(L/l_mean)   (finite insulated tip)
  oscillation:  B0 exp(-x/l_amp) cos(w t - x/l_phase + phi0)                (semi-infinite), or
                Re[B0 e^{i phi0} cosh(k(L - x))/cosh(kL) e^{i w t}], k = q + i q'  (finite tip)
chosen by the finite-tip check in lengths_mod8.csv. a0, B0, phi0 are the measured T1 mean,
fundamental amplitude and phase. Only theory is plotted; no measured traces.

Run from the repo root:  python "Module 8/Python/plot_theory_traces_mod8.py" [--period 300]
"""

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
X_M = np.array([0.0, 0.025, 0.050, 0.075, 0.100])
L_M = 0.283
INK, INK2, GRID = "#1f1f1f", "#5c5c5c", "#e6e6e6"
RAMP = ["#0e3d7e", "#1757ac", "#2370cd", "#338ced", "#6aabf1"]  # T1 (darkest) -> T5


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--period", type=int, default=300)
    ap.add_argument("--cycles", type=float, default=2.0, help="number of periods to draw")
    ap.add_argument("--overlay", action="store_true",
                    help="overlay the measured temperatures over the whole retained window")
    args = ap.parse_args()
    P = args.period

    row = next(r for r in read_csv(DATA_DIR / "lengths_mod8.csv") if int(r["period_s"]) == P)
    t1 = next(r for r in read_csv(DATA_DIR / "lengths_sensor_fits_mod8.csv")
              if int(r["period_s"]) == P and r["sensor"] == "T1")
    w = 2 * np.pi / P
    t_inf = float(row["T_inf_C"])
    a0, B0 = float(t1["a_C"]), float(t1["B_C"])
    # Time fit: T1 = a + B sin(w t + phi) = a + B cos(w t + phi - pi/2).
    phi0 = np.radians(float(t1["phi_deg"])) - np.pi / 2
    l_mean = float(row["inv_m_m"])
    semi = row["semi_infinite_supported"] == "True"
    q, qp = (float(row["q_per_m"]), float(row["qprime_per_m"])) if semi else \
        (float(row["q_finite"]), float(row["qprime_finite"]))
    l_amp, l_phase = 1 / q, 1 / qp
    k = q + 1j * qp
    tip = np.abs(np.exp(-2 * k * (L_M - X_M)))

    def mean_T(x):
        return t_inf + (a0 - t_inf) * np.cosh((L_M - x) / l_mean) / np.cosh(L_M / l_mean)

    def osc(x, t):
        if semi:
            return B0 * np.exp(-x / l_amp) * np.cos(w * t - x / l_phase + phi0)
        g = np.cosh(k * (L_M - x)) / np.cosh(k * L_M)
        return np.real(B0 * np.exp(1j * phi0) * g * np.exp(1j * w * t))

    win0, win1 = (float(v) for v in row["window_s"].split("-"))
    if args.overlay:
        args.cycles = (win1 - win0) / P
    t = np.linspace(win0, win0 + args.cycles * P, 2000)
    meas = None
    if args.overlay:
        raw = read_csv(DATA_DIR / f"raw_mod8_{row['stamp']}.csv")
        tm = np.array([float(r["time_s"]) for r in raw])
        keep = (tm >= win0) & (tm < win1)
        meas = (tm[keep], [np.array([float(r[f"rod{i}_C"]) for r in raw])[keep] for i in range(1, 6)])

    print(f"Period {P} s ({row['stamp']}, retained window {row['window_s']} s, {row['cycles']} cycles); "
          f"omega = {w:.5f} rad/s")
    print(f"T_inf = {t_inf:.2f} C; T1: a0 = {a0:.2f} C, B0 = {B0:.3f} C, phi0 (cos) = {np.degrees(phi0):.1f} deg")
    print(f"l_mean = {l_mean:.4f} m (finite-tip mean fit, mu/L); l_amp = 1/q = {l_amp:.4f} m; "
          f"l_phase = 1/q' = {l_phase:.4f} m; oscillation model: {'semi-infinite' if semi else 'finite tip'}; "
          f"|tip reflection| T1..T5 = {', '.join(f'{v:.4f}' for v in tip)}")
    print(f"{'':4}{'x (m)':>7}{'mean T':>8}{'excess':>8}{'/T1':>6}{'semi e^-x/l':>12}"
          f"{'amp':>7}{'/T1':>6}{'dphi rad':>9}{'deg':>6}{'dt (s)':>8}")
    th0 = a0 - t_inf
    for i, x in enumerate(X_M):
        th = mean_T(x) - t_inf
        amp = B0 * np.exp(-x / l_amp)
        dphi = x / l_phase
        print(f"T{i + 1:<3}{x:7.3f}{mean_T(x):8.2f}{th:8.2f}{th / th0:6.3f}{np.exp(-x / l_mean):12.3f}"
              f"{amp:7.3f}{amp / B0:6.3f}{dphi:9.3f}{np.degrees(dphi):6.1f}{dphi / w:8.1f}")
    for name, l in (("l_mean", l_mean), ("l_amp", l_amp), ("l_phase", l_phase)):
        print(f"over one {name} = {l:.4f} m: mean excess ratio {(mean_T(l) - t_inf) / th0:.3f} (e^-1 = 0.368), "
              f"amplitude ratio {np.exp(-l / l_amp):.3f}, phase lag {l / l_phase:.3f} rad = {l / l_phase / w:.1f} s")
    x_rad = l_phase
    print(f"1 rad lag at x = l_phase = {x_rad:.4f} m, where amplitude = {B0 * np.exp(-x_rad / l_amp):.2f} C; "
          f"amplitude falls to 0.1 C at x = {l_amp * np.log(B0 / 0.1):.3f} m (phase {l_amp * np.log(B0 / 0.1) / l_phase:.2f} rad)")

    fig, ax = plt.subplots(figsize=(12, 7))
    ax.grid(True, color=GRID, lw=1)
    ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.tick_params(colors=INK2, labelsize=11)
    ax.axhline(t_inf, color=INK2, lw=1, ls=":")
    ax.text(t[0] + 5, t_inf + 0.15, f"T∞ = {t_inf:.2f} °C", color=INK2, fontsize=10)
    peaks = []
    if meas is not None:
        tm, ys = meas
        print("\nTheory vs measured over the retained window (sine-plus-drift fit of each; "
              "peak delay = phase lag behind T1 / omega):")
        print(f"{'':4}{'mean meas':>10}{'theory':>8}{'diff':>7}{'amp meas':>10}{'theory':>8}{'diff %':>8}"
              f"{'delay meas (s)':>15}{'theory':>8}{'RMS th-meas':>12}")
        X = np.column_stack([np.ones_like(tm), tm - tm.mean(), np.sin(w * tm), np.cos(w * tm)])
        ph_m1 = None
        for i, x in enumerate(X_M):
            c = np.linalg.lstsq(X, ys[i], rcond=None)[0]
            amp, ph = np.hypot(c[2], c[3]), np.arctan2(c[3], c[2])
            ph_m1 = ph if i == 0 else ph_m1
            th = mean_T(x) + osc(x, tm)
            amp_t = B0 * np.exp(-x / l_amp)
            dly_m = ((ph_m1 - ph) % (2 * np.pi)) / w
            print(f"T{i + 1:<3}{c[0]:10.2f}{mean_T(x):8.2f}{mean_T(x) - c[0]:+7.2f}{amp:10.3f}{amp_t:8.3f}"
                  f"{100 * (amp_t / amp - 1):+8.1f}{dly_m:15.1f}{x / l_phase / w:8.1f}"
                  f"{np.sqrt(np.mean((th - ys[i]) ** 2)):12.2f}")
    for i, x in enumerate(X_M):
        T = mean_T(x) + osc(x, t)
        if meas is not None:
            ax.plot(meas[0][::6], meas[1][i][::6], "o", color=INK, ms=2.6, zorder=4,
                    label="measured (every 6th sample)" if i == 0 else None)
        ax.plot(t, T, color=RAMP[i], lw=2.6, zorder=3, label="theory" if i == 0 else None)
        ax.hlines(mean_T(x), t[0], t[-1], color=RAMP[i], lw=1, ls="--", alpha=0.7)
        # First maximum in the window: w t - x/l_phase + phi0 = 2 pi n.
        n = np.ceil((w * t[0] + x / l_phase - phi0) / (2 * np.pi))
        tp = (2 * np.pi * n + x / l_phase - phi0) / w
        peaks.append((tp, mean_T(x) + osc(x, np.array([tp]))[0]))
        ax.plot(*peaks[-1], "o", color=RAMP[i], ms=8, mec="white", mew=2, zorder=4)
        ax.text(t[-1] + 8, mean_T(x), f"T{i + 1}  x = {1000 * x:.0f} mm", color=INK, fontsize=10.5, va="center")
    # T1 vs T5 annotation: peak delay.
    (tp1, y1), (tp5, y5) = peaks[0], peaks[-1]
    ax.annotate("", xy=(tp5, y1 + 0.6), xytext=(tp1, y1 + 0.6),
                arrowprops=dict(arrowstyle="->", color=INK, lw=1.5))
    ax.text(0.5 * (tp1 + tp5), y1 + 0.75, f"T1→T5 peak delay Δt = Δφ/ω = {tp5 - tp1:.0f} s",
            ha="center", va="bottom", fontsize=10.5, color=INK)
    ax.set_xlim(t[0], t[-1] + 95)
    ax.set_ylim(t_inf - 0.5, a0 + B0 + 1.6)
    ax.set_xlabel("Arduino time t (s)", fontsize=12, color=INK)
    ax.set_ylabel("Predicted temperature T(x, t) (°C)", fontsize=12, color=INK)
    model = "semi-infinite oscillation" if semi else "finite-tip oscillation"
    head = "Theory vs measured" if meas is not None else "Theory"
    ax.set_title(f"{head}, τ = {P} s: finite-tip mean (l_mean = {1000 * l_mean:.0f} mm) + {model}\n"
                 f"(l_amp = {1000 * l_amp:.1f} mm, l_phase = {1000 * l_phase:.1f} mm); dashed: mean T(x); "
                 f"dots: predicted peaks; run {row['stamp']}, {row['window_s']} s",
                 fontsize=11.5, color=INK, loc="left")
    if meas is not None:
        ax.set_ylabel("Temperature T(x, t) (°C)", fontsize=12, color=INK)
        ax.legend(frameon=False, fontsize=10.5, loc="lower left", bbox_to_anchor=(0.0, 0.08))
    fig.tight_layout()
    out = DATA_DIR / (f"theory_vs_measured_{P}s_mod8.png" if meas is not None else f"theory_traces_{P}s_mod8.png")
    fig.savefig(out, dpi=150)
    print(f"Saved {out.name}")


if __name__ == "__main__":
    main()
