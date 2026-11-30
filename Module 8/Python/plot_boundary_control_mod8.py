"""A5 figure group 1: boundary control. TEC tracking of the requested sinusoid for the selected
Stage 2-3 control intervals and the 11/29 production intervals.

Metrics per interval (sine-plus-drift fit at the commanded period): mean TEC temperature,
amplitude ratio (TEC / requested), TEC lag behind the setpoint, RMS(Tset - TEC), fraction of
samples with |PWM| = 255, applied PWM range, and the rod-boundary T1 amplitude and lag.

Run from the repo root:  python "Module 8/Python/plot_boundary_control_mod8.py"
"""

import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fit_lengths_mod8 as FL  # noqa: E402

DATA_DIR = HERE.parents[0] / "data"
# label, stamp, period, window (complete settled cycles), Kp, Ki, feedforward
RUNS = [
    ("100 s feedforward only (OPEN)", "20261118_105010", 100, (1639.8, 2539.8), 0, 0),
    ("100 s P", "20261118_114015", 100, (515.6, 1115.6), 3, 0),
    ("100 s PI, initial", "20261123_104339", 100, (510.4, 910.4), 3, 0.1),
    ("100 s PI, selected", "20261123_104339", 100, (1750.3, 2350.3), 5, 0.03),
    ("200 s PI, selected", "20261123_104339", 200, (2819.7, 3819.7), 5, 0.03),
    ("300 s PI, selected (cycles 4-6)", "20261123_104339", 300, (5268.9, 6168.9), 5, 0.03),
    ("300 s PI, production", "20261129_185238", 300, (3757.9, 4657.9), 5, 0.03),
    ("400 s PI, production", "20261129_185238", 400, (5905.8, 7505.8), 5, 0.03),
    ("500 s PI, production", "20261129_185238", 500, (11665.9, 13165.9), 5, 0.03),
]
INK, INK2, GRID = "#1f1f1f", "#5c5c5c", "#e6e6e6"
C_SP, C_TEC, C_T1 = "#00b894", "#1f1f1f", "#257de0"


def fit(t, y, w):
    (a, amp, phi), _, res = FL.time_fit(t, y, w)
    return a, amp, phi, res


def main():
    cache, rows, panels = {}, [], []
    for label, stamp, P, (w0, w1), kp, ki in RUNS:
        if stamp not in cache:
            raw = FL.read_csv(DATA_DIR / f"raw_mod8_{stamp}.csv")
            log = FL.read_csv(DATA_DIR / f"pi_log_mod8_{stamp}.csv")
            t = np.array([float(r["time_s"]) for r in raw])
            sign = np.where(np.array([int(r["heat_cool"]) for r in raw]) == 1, 1.0, -1.0)
            cache[stamp] = dict(
                t=t, tec=np.array([float(r["tec_C"]) for r in raw]), t1=np.array([float(r["rod1_C"]) for r in raw]),
                u=np.array([float(r["pwm"]) for r in raw]) * sign,
                sp=np.array([float(r["setpoint_C"]) for r in log]), mode=np.array([r["mode"] for r in log]),
                kp=np.array([r["kp"] for r in log]), ki=np.array([r["ki"] for r in log]),
                amp_req=np.array([r["wave_amplitude_C"] for r in log]))
        d = cache[stamp]
        m = (d["t"] >= w0) & (d["t"] < w1)
        t, w = d["t"][m], 2 * np.pi / P
        cs, As, ps, _ = fit(t, d["sp"][m], w)
        ct, At, pt, rt = fit(t, d["tec"][m], w)
        c1, A1, p1, _ = fit(t, d["t1"][m], w)
        lag = np.degrees(FL.wrap(ps - pt))
        lag1 = np.degrees(FL.wrap(ps - p1)) % 360
        rms = np.sqrt(np.mean((d["sp"][m] - d["tec"][m]) ** 2))
        u = d["u"][m]
        modes = sorted(set(d["mode"][m]))
        row = {"interval": label, "stamp": stamp, "period_s": P, "window_s": f"{w0}-{w1}",
               "cycles": round((w1 - w0) / P), "mode_logged": "/".join(modes),
               "kp_logged": "/".join(sorted(set(d["kp"][m]))), "ki_logged": "/".join(sorted(set(d["ki"][m]))),
               "requested_mean_C": f"{cs:.2f}", "requested_amp_C": f"{As:.2f}",
               "tec_mean_C": f"{ct:.2f}", "amp_ratio": f"{At / As:.3f}", "tec_lag_deg": f"{lag:.1f}",
               "tec_lag_s": f"{lag / 360 * P:.1f}", "rms_error_C": f"{rms:.2f}",
               "tec_resid_rms_C": f"{rt.std():.2f}", "frac_saturated": f"{np.mean(np.abs(u) >= 255):.3f}",
               "pwm_min": f"{u.min():.0f}", "pwm_max": f"{u.max():.0f}",
               "t1_mean_C": f"{c1:.2f}", "t1_amp_C": f"{A1:.2f}", "t1_lag_deg": f"{lag1:.1f}"}
        rows.append(row)
        print(f"{label:34} {stamp} {w0:g}-{w1:g}: modes {row['mode_logged']}, Kp {row['kp_logged']}, Ki {row['ki_logged']}; "
              f"mean {ct:.2f}, ratio {At / As:.3f}, lag {lag:.1f} deg ({lag / 360 * P:.1f} s), RMS {rms:.2f}, "
              f"sat {100 * np.mean(np.abs(u) >= 255):.1f}%, PWM {u.min():.0f}..{u.max():.0f}; T1 amp {A1:.2f} lag {lag1:.1f}")
        tail = t >= w1 - 2 * P  # last two cycles for the figure
        panels.append((label, kp, ki, P, t[tail] - (w1 - 2 * P), d["sp"][m][tail], d["tec"][m][tail],
                       d["t1"][m][tail], row))

    with open(DATA_DIR / "boundary_control_mod8.csv", "w", newline="") as f:
        wtr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wtr.writeheader()
        wtr.writerows(rows)

    fig, axes = plt.subplots(3, 3, figsize=(17, 14))
    for ax, (label, kp, ki, P, tt, sp, tec, t1, r) in zip(axes.flat, panels):
        ax.plot(tt, sp, color=C_SP, lw=2, ls="--", label="requested Tset")
        ax.plot(tt, tec, color=C_TEC, lw=2, label="TEC (tec_C, feedback)")
        ax.plot(tt, t1, color=C_T1, lw=2, label="rod boundary T1")
        gains = "feedforward only" if kp == 0 else (f"Kp = {kp:g}" + (f", Ki = {ki:g}" if ki else "")) + ", FF on"
        ax.set_title(f"{label}\n{gains}; run {r['stamp']}\n"
                     f"ratio {float(r['amp_ratio']):.2f}, lag {float(r['tec_lag_deg']):.0f}°, "
                     f"RMS {float(r['rms_error_C']):.1f} °C, saturated {100 * float(r['frac_saturated']):.0f}%",
                     fontsize=10.5, loc="left", color=INK)
        ax.set_xticks(np.arange(0, 2 * P + 1, P / 2))
        ax.grid(True, color=GRID)
        ax.set_axisbelow(True)
        for sp_ in ("top", "right"):
            ax.spines[sp_].set_visible(False)
        ax.tick_params(colors=INK2, labelsize=9.5)
    for ax in axes[:, 0]:
        ax.set_ylabel("Temperature (°C)", fontsize=11)
    for ax in axes[-1]:
        ax.set_xlabel("Time in the last two settled cycles (s)", fontsize=11)
    fig.legend(*axes[0, 0].get_legend_handles_labels(), frameon=False, fontsize=11, ncol=3,
               loc="upper right", bbox_to_anchor=(0.99, 0.985))
    fig.suptitle("A5 group 1, boundary control (ratio = TEC/requested amplitude; lag = TEC behind Tset)",
                 fontsize=12.5, x=0.01, y=0.985, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(DATA_DIR / "A5_1_boundary_control.png", dpi=120)
    print("Saved A5_1_boundary_control.png and boundary_control_mod8.csv")


if __name__ == "__main__":
    main()
