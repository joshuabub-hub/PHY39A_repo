"""Stage 3 focused simulation (A5 Q1): 100 s, Tset = 40 + 16 sin(wt) C, feedforward on.
Feedforward only vs P-only (Kp = 3) vs PI (same Kp = 3, Ki = 0.1): only Ki changes between P and PI.
Uses the coupled TEC-rod model of simulate_tec_rod_mod8.py (G fitted at 400 s, nothing refitted here)
and compares each case with the matching measured run, phased to the requested setpoint.

Run from the repo root:  python "Module 8/Python/simulate_focused_pi_mod8.py"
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
import simulate_tec_rod_mod8 as S  # noqa: E402

DATA_DIR = HERE.parents[0] / "data"
P, TA, TB = 100, 40.0, 16.0
T_INF = 23.8  # pre-heating plateau, 11/18 and 11/23 (23.85 and 23.79 C)
ROOM_ENTRY = 23.8  # GUI room entry for these runs (README section 3)
# label, Kp, Ki, measured stamp, measured window (settled cycles), mode in the log
CASES = [("Feedforward only", 0.0, 0.0, "20261118_105010", (1639.8, 2539.8), "OPEN"),
         ("P only, Kp = 3", 3.0, 0.0, "20261118_114015", (515.6, 1115.6), "P"),
         ("PI, Kp = 3, Ki = 0.1", 3.0, 0.1, "20261123_104339", (510.4, 910.4), "PI")]
INK, INK2, GRID = "#1f1f1f", "#5c5c5c", "#e6e6e6"
C_SP, C_SIM = "#00b894", "#257de0"


def metrics(t, sp, y, u):
    w = 2 * np.pi / P
    (cs, As, ps), _, _ = FL.time_fit(t, sp, w)
    (cy, Ay, py), _, res = FL.time_fit(t, y, w)
    return dict(mean_err=cy - TA, ratio=Ay / As, lag=np.degrees(FL.wrap(ps - py)),
                rms=np.sqrt(np.mean((sp - y) ** 2)), resid_amp=0.5 * np.ptp(res),
                sat=np.mean(np.abs(u) >= 255), umin=u.min(), umax=u.max())


def measured(stamp, window, mode):
    raw = FL.read_csv(DATA_DIR / f"raw_mod8_{stamp}.csv")
    log = FL.read_csv(DATA_DIR / f"pi_log_mod8_{stamp}.csv")
    t = np.array([float(r["time_s"]) for r in raw])
    # Sinusoid start of this segment: first SINUSOID record in this mode before the window.
    start = max(float(r["time_s"]) for r, r0 in zip(log[1:], log[:-1])
                if r["run_segment"] == "SINUSOID" and r0["run_segment"] != "SINUSOID"
                and r["mode"] == mode and float(r["time_s"]) < window[0])
    m = (t >= window[0]) & (t < window[1])
    sign = np.where(np.array([int(r["heat_cool"]) for r in raw]) == 1, 1.0, -1.0)
    u = np.array([float(r["pwm"]) for r in raw]) * sign
    sp = np.array([float(r["setpoint_C"]) for r in log])
    tec = np.array([float(r["tec_C"]) for r in raw])
    return start, t[m], sp[m], tec[m], u[m]


def main():
    G, _ = S.fit_G()
    print(f"TEC-rod model with G = {G:.3f} W/K (fitted at 400 s), T_inf = {T_INF}, room entry = {ROOM_ENTRY}")
    rows, panels = [], []
    for label, kp, ki, stamp, win, mode in CASES:
        start, tm, spm, tecm, um = measured(stamp, win, mode)
        # Simulate the same segment (same sinusoid start) with a long pre-roll; compare on the same window.
        sim = S.simulate(P, G, t_inf=T_INF, kp=kp, ki=ki, ta=TA, tb=TB, room_entry=ROOM_ENTRY,
                         t_start=start, window=win)
        mm = metrics(tm, spm, tecm, um)
        ms = metrics(sim[:, 0], sim[:, 1], sim[:, 2], sim[:, 3])
        print(f"{label:22} measured: mean err {mm['mean_err']:+.2f} C, ratio {mm['ratio']:.3f}, lag {mm['lag']:.1f} deg, "
              f"RMS {mm['rms']:.2f} C, PWM {mm['umin']:.0f}..{mm['umax']:.0f} | simulated: mean err {ms['mean_err']:+.2f}, "
              f"ratio {ms['ratio']:.3f}, lag {ms['lag']:.1f}, RMS {ms['rms']:.2f}, PWM {ms['umin']:.0f}..{ms['umax']:.0f}")
        for src, d in (("measured", mm), ("simulated", ms)):
            rows.append({"case": label, "source": src, "Kp_PWM_per_C": kp, "Ki_PWM_per_C_s": ki,
                         "run": stamp if src == "measured" else "model", "window_s": f"{win[0]}-{win[1]}",
                         **{k: f"{v:.3f}" for k, v in d.items()}})
        panels.append((label, tm, spm, tecm, sim, mm, ms))

    # PI controller terms in the simulation (heating-equivalent PWM): rebuild from the simulated record.
    label, tm, spm, tecm, sim, mm, ms = panels[2]
    curve = S.GUI.load_susceptibility_curve(S.GUI.STEADY_STATE_CSV)
    ff = np.array([S.GUI.interpolate_feedforward(s, ROOM_ENTRY, curve) for s in sim[:, 1]])
    ff = np.where(ff < 0, ff / S.RATIO, ff)
    p_term = 3.0 * (sim[:, 1] - sim[:, 2])
    i_term = np.array([np.nan] * len(sim))
    u_eq = np.where(sim[:, 3] < 0, sim[:, 3] / S.RATIO, sim[:, 3])
    i_term = u_eq - ff - p_term  # what the integral contributed (up to PWM rounding/clamp)

    with open(DATA_DIR / "focused_pi_sim_100s_mod8.csv", "w", newline="") as f:
        wtr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wtr.writeheader()
        wtr.writerows(rows)

    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    for ax, (label, tm, spm, tecm, sim, mm, ms) in zip(axes.flat[:3], panels):
        t0 = tm[-1] - 3 * P
        k = tm >= t0
        ks = sim[:, 0] >= t0
        ax.plot(tm[k] - t0, spm[k], color=C_SP, lw=2, ls="--", label="requested Tset")
        ax.plot(tm[k] - t0, tecm[k], color=INK, lw=2.2, label="measured TEC")
        ax.plot(sim[ks, 0] - t0, sim[ks, 2], color=C_SIM, lw=2, label="simulated TEC")
        ax.set_title(f"{label}\nmeasured: ratio {mm['ratio']:.2f}, lag {mm['lag']:.0f}°, mean err {mm['mean_err']:+.1f} °C, "
                     f"RMS {mm['rms']:.1f} °C\nsimulated: ratio {ms['ratio']:.2f}, lag {ms['lag']:.0f}°, "
                     f"mean err {ms['mean_err']:+.1f} °C, RMS {ms['rms']:.1f} °C", fontsize=10.5, loc="left")
        ax.set_ylabel("Temperature (°C)")
    ax = axes[1, 1]
    t0 = sim[-1, 0] - 3 * P
    ks = sim[:, 0] >= t0
    ax.plot(sim[ks, 0] - t0, ff[ks], color=C_SP, lw=2, label="feedforward")
    ax.plot(sim[ks, 0] - t0, p_term[ks], color="#f47230", lw=2, label="P term, Kp·e")
    ax.plot(sim[ks, 0] - t0, i_term[ks], color=C_SIM, lw=2, label="I term, Ki·∫e dt")
    ax.axhline(0, color=INK2, lw=1)
    ax.set_title("Simulated PI (Kp = 3, Ki = 0.1): controller terms (heating-equivalent PWM)", fontsize=10.5, loc="left")
    ax.set_ylabel("PWM counts")
    axes[0, 0].legend(frameon=False, fontsize=10, loc="lower left")
    ax.legend(frameon=False, fontsize=10, loc="lower left")
    for a in axes.flat:
        a.set_xlabel("Time in the last three settled cycles (s)")
        a.grid(True, color=GRID)
        a.set_axisbelow(True)
        for sp_ in ("top", "right"):
            a.spines[sp_].set_visible(False)
    fig.suptitle(f"Focused Stage 3 simulation, τ = 100 s, Tset = 40 + 16 sin(ωt) °C, feedforward on; P vs PI change only Ki. "
                 f"Model G = {G:.2f} W/K (400 s fit)", fontsize=12, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(DATA_DIR / "A5_1b_focused_pi_sim_100s.png", dpi=120)
    print("Saved A5_1b_focused_pi_sim_100s.png and focused_pi_sim_100s_mod8.csv")


if __name__ == "__main__":
    main()
