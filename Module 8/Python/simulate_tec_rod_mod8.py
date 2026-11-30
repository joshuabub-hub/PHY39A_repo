"""Coupled TEC-rod simulation of a Module 8 PI sinusoid run, compared with experiment and
the analytical rod prediction (A5 integrated comparison).

Model (excess temperatures over T_inf):
  TEC block (node measured by tec_C):  C dT0/dt = P(u) - H (T0 - T_inf) - G (T0 - T_rod(0))
  Rod, x = 0 (T1 hole) ... L (insulated tip), Crank-Nicolson finite volumes, dx = 1 mm:
      dT/dt = kappa d2T/dx2 - nu (T - T_inf);  base flux into the rod = G (T0 - T_rod(0))
  P(u) = chi_h H u for heating, chi_c H u for cooling (TEC-alone susceptibilities, Module 4).
  C, H from the Module 6 TEC heat-balance inversion (chi_c, chi_h, tau = 80 s, 10 V, 1.5 ohm).
  Controller: the GUI's PI law (feedforward from the measured curve with the logged room entry,
  Kp, Ki, conditional integration, cooling ratio r, integer PWM 0-255), sampled every DT_CTRL.
  G (TEC block to the T1 hole: contact plus the rod stub) is the only fitted parameter, fitted on
  the 400 s interval; kappa, nu exclude the 300 s spatial fits.

Run from the repo root:  python "Module 8/Python/simulate_tec_rod_mod8.py"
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
import serial_plot_mod8 as GUI  # noqa: E402

DATA_DIR = HERE.parents[0] / "data"
STAMP = "20261129_185238"
T_INF = 21.12  # room estimate (pre-heating plateau), C
ROOM_ENTRY = 21.3  # GUI room entry inferred from the logged u_ff
KP, KI = 5.0, 0.03
TA, TB = 40.0, 10.0
SEGMENTS = {300: (1657.9, (3757.9, 4657.9)), 400: (4705.8, (5905.8, 7505.8))}  # start, retained window
L_M, D_M = 0.283, 0.011
AREA = np.pi * D_M**2 / 4
RHO_C = 2700 * 900  # J/(m^3 K), assumed 6061 aluminum
KAPPA, NU = 56.58e-6, 2.050e-3  # GLS of 100, 200, 400, 500 s (300 s excluded)
SIG_KAPPA, SIG_NU = 3.2e-6, 0.22e-3  # include the shared position systematic
C_TEC, H_TEC = 55.18, 0.6898  # J/K, W/K (Module 6 inversion)
CHI_H, CHI_C, _ = GUI.load_susceptibility(GUI.STEADY_STATE_CSV)
RATIO = CHI_H / CHI_C
DX = 0.001
DT, SUB = 0.35, 2  # integration step and steps per controller sample (0.70 s, as logged)
PRE_ROLL_S = 3000.0
SENSOR_X = FL.X_M


def build(G, kappa, nu, dt):
    n = int(round(L_M / DX)) + 1
    N = n + 1  # node 0 = TEC block, nodes 1..n = rod x = 0..L
    A = np.zeros((N, N))
    A[0, 0] = -(H_TEC + G) / C_TEC
    A[0, 1] = G / C_TEC
    r = kappa / DX**2
    for j in range(n):
        i = j + 1
        A[i, i] -= nu
        if j == 0:  # half cell at the base, fed by the TEC block
            g = 2 * G / (RHO_C * AREA * DX)
            A[i, i] -= g + 2 * r
            A[i, 0] += g
            A[i, i + 1] += 2 * r
        elif j == n - 1:  # insulated tip, half cell
            A[i, i] -= 2 * r
            A[i, i - 1] += 2 * r
        else:
            A[i, i] -= 2 * r
            A[i, i - 1] += r
            A[i, i + 1] += r
    I = np.eye(N)
    inv = np.linalg.inv(I - 0.5 * dt * A)
    return inv @ (I + 0.5 * dt * A), inv * dt, n


def simulate(period, G, kappa=KAPPA, nu=NU, t_inf=T_INF, t_end=None, kp=None, ki=None, ta=TA, tb=TB,
             room_entry=ROOM_ENTRY, t_start=None, window=None):
    """Closed-loop run. Defaults reproduce the 11/29 production settings; kp, ki, ta, tb, room_entry,
    t_start and window (w0, w1) override them for other runs (e.g. the focused 100 s P/PI study)."""
    KP_, KI_ = (KP if kp is None else kp), (KI if ki is None else ki)
    if t_start is None:
        t_start, (w0, w1) = SEGMENTS[period]
    else:
        w0, w1 = window
    t_end = w1 if t_end is None else t_end
    M, B, n = build(G, kappa, nu, DT)
    idx = [1 + int(round(x / DX)) for x in SENSOR_X]
    curve = GUI.load_susceptibility_curve(GUI.STEADY_STATE_CSV)
    y = np.zeros(n + 1)  # excess temperatures, start at room
    integral, t = 0.0, t_start - PRE_ROLL_S
    out = []
    while t < t_end:
        tec = y[0] + t_inf
        sp = ta + tb * np.sin(2 * np.pi * (t - t_start) / period)  # same phase as the GUI waveform
        phys_ff = GUI.interpolate_feedforward(sp, room_entry, curve)
        u_ff = phys_ff / RATIO if phys_ff < 0 else phys_ff
        e = sp - tec
        dtc = DT * SUB
        cand = u_ff + KP_ * e + KI_ * (integral + e * dtc)
        if KI_ > 0 and not (abs(GUI.compensated_pwm(cand, RATIO)) > GUI.PWM_MAX and e * cand > 0):
            integral += e * dtc
        u_req = u_ff + KP_ * e + KI_ * integral
        u_phys = GUI.compensated_pwm(u_req, RATIO)
        u = np.sign(u_phys) * GUI.clamp_pwm(int(round(abs(u_phys))))
        if t >= w0 - 1e-9:
            out.append([t, sp, tec, u] + [y[i] + t_inf for i in idx])
        p = (CHI_H if u >= 0 else CHI_C) * H_TEC * u
        src = np.zeros(n + 1)
        src[0] = p / C_TEC
        for _ in range(SUB):
            y = M @ y + B @ src
        t += dtc
    return np.array(out)  # columns: t, setpoint, tec, u, T1..T5


def load_measured(period):
    _, (w0, w1) = SEGMENTS[period]
    raw = FL.read_csv(DATA_DIR / f"raw_mod8_{STAMP}.csv")
    log = FL.read_csv(DATA_DIR / f"pi_log_mod8_{STAMP}.csv")
    t = np.array([float(r["time_s"]) for r in raw])
    m = (t >= w0) & (t < w1)
    cols = {c: np.array([float(r[c]) for r in raw])[m] for c in FL.ALL_CH}
    cols["setpoint"] = np.array([float(r["setpoint_C"]) for r in log])[m]
    cols["u"] = np.array([float(r["observed_signed_pwm"]) for r in log])[m]
    return t[m], cols


def fit_G():
    tm, meas = load_measured(400)
    best = None
    for G in np.geomspace(0.05, 5.0, 13):
        s = simulate(400, G)
        rms = np.sqrt(np.mean((np.interp(tm, s[:, 0], s[:, 4]) - meas["rod1_C"]) ** 2))
        if best is None or rms < best[1]:
            best = (G, rms)
    lo, hi = best[0] / 1.5, best[0] * 1.5
    f = lambda G: np.sqrt(np.mean((np.interp(tm, *simulate(400, G)[:, [0, 4]].T) - meas["rod1_C"]) ** 2))
    gr = (np.sqrt(5) - 1) / 2
    a, b = lo, hi
    c, d = b - gr * (b - a), a + gr * (b - a)
    fc, fd = f(c), f(d)
    for _ in range(14):
        if fc < fd:
            b, d, fd = d, c, fc
            c = b - gr * (b - a)
            fc = f(c)
        else:
            a, c, fc = c, d, fd
            d = a + gr * (b - a)
            fd = f(d)
    G = 0.5 * (a + b)
    return G, f(G)


def harmonics(t, y, w):
    (a, amp, phi), (sa, samp, sphi), res = FL.time_fit(t, y, w)
    return a, amp, phi, res


def main():
    G, rms400 = fit_G()
    print(f"Fitted G = {G:.3f} W/K on the 400 s interval {SEGMENTS[400][1]} (T1 RMS {rms400:.3f} C)")
    print(f"Fixed: kappa = {KAPPA * 1e6:.2f} mm^2/s, nu = {NU * 1e3:.3f} 1/ks (300 s excluded), "
          f"C = {C_TEC} J/K, H = {H_TEC} W/K, chi_h = {CHI_H:.3f}, chi_c = {CHI_C:.3f} C/PWM, "
          f"rho c = {RHO_C:.3g} J/m^3K, kA = {KAPPA * RHO_C * AREA:.4f} W m/K, T_inf = {T_INF}, room entry = {ROOM_ENTRY}")

    P = 300
    w = 2 * np.pi / P
    sim = simulate(P, G)
    tm, meas = load_measured(P)
    ts = sim[:, 0]
    _, sp_amp, sp_phi, _ = harmonics(tm, meas["setpoint"], w)

    # Analytical prediction (measured T1 boundary, 300 s fitted lengths).
    row = next(r for r in FL.read_csv(DATA_DIR / "lengths_mod8.csv") if int(r["period_s"]) == P)
    l_mean, q, qp = float(row["inv_m_m"]), float(row["q_per_m"]), float(row["qprime_per_m"])
    a1, B1, ph1, _ = harmonics(tm, meas["rod1_C"], w)

    def analytic(x, t):
        mean = T_INF + (a1 - T_INF) * np.cosh((L_M - x) / l_mean) / np.cosh(L_M / l_mean)
        return mean + B1 * np.exp(-q * x) * np.sin(w * t + ph1 - qp * x)

    names = ["TEC"] + [f"T{i}" for i in range(1, 6)]
    mcols = ["tec_C"] + FL.SENSORS
    rows, table = [], {}
    print(f"\n300 s window {SEGMENTS[P][1]}; phases relative to the requested setpoint "
          f"(setpoint amp {sp_amp:.2f} C). lag > 0 = behind setpoint.")
    print(f"{'':5}{'mean meas/sim/ana':>22}{'amp meas/sim/ana':>22}{'lag deg meas/sim/ana':>26}{'RMS sim-meas':>14}{'RMS ana-meas':>14}")
    for k, (nm, mc) in enumerate(zip(names, mcols)):
        ym = meas[mc]
        ys = np.interp(tm, ts, sim[:, 2 if k == 0 else 3 + k])  # columns: t, sp, tec, u, T1..T5
        am, Bm, pm, _ = harmonics(tm, ym, w)
        as_, Bs, ps, _ = harmonics(tm, ys, w)
        lag_m, lag_s = np.degrees(FL.wrap(sp_phi - pm)), np.degrees(FL.wrap(sp_phi - ps))
        if k == 0:
            aa = Ba = lag_a = np.nan
            rms_a = np.nan
        else:
            ya = analytic(SENSOR_X[k - 1], tm)
            aa, Ba, pa, _ = harmonics(tm, ya, w)
            lag_a = np.degrees(FL.wrap(sp_phi - pa))
            rms_a = np.sqrt(np.mean((ya - ym) ** 2))
        if k > 0 and lag_m < -90:
            lag_m += 360
        if k > 0 and lag_s < -90:
            lag_s += 360
        if k > 0 and lag_a < -90:
            lag_a += 360
        rms_s = np.sqrt(np.mean((ys - ym) ** 2))
        print(f"{nm:5}{am:7.2f}/{as_:6.2f}/{aa:6.2f}  {Bm:6.2f}/{Bs:6.2f}/{Ba:6.2f}  "
              f"{lag_m:7.1f}/{lag_s:6.1f}/{lag_a:6.1f}  {rms_s:12.2f}  {rms_a:12.2f}")
        table[nm] = dict(mean_meas=am, mean_sim=as_, mean_ana=aa, amp_meas=Bm, amp_sim=Bs, amp_ana=Ba,
                         lag_meas=lag_m, lag_sim=lag_s, lag_ana=lag_a, rms_sim=rms_s, rms_ana=rms_a)
        rows.append({"channel": nm, "x_m": "" if k == 0 else SENSOR_X[k - 1],
                     **{kk: f"{v:.3f}" for kk, v in table[nm].items()}})
    # Downstream ratios relative to each model's own T1: separates boundary from rod errors.
    print("\nRelative to each source's own T1 (rod response only):")
    for nm in names[2:]:
        d = table[nm]
        print(f"  {nm}: amp ratio meas {d['amp_meas'] / table['T1']['amp_meas']:.3f}, sim {d['amp_sim'] / table['T1']['amp_sim']:.3f}; "
              f"lag vs T1 meas {d['lag_meas'] - table['T1']['lag_meas']:.1f}, sim {d['lag_sim'] - table['T1']['lag_sim']:.1f} deg; "
              f"mean excess ratio meas {(d['mean_meas'] - T_INF) / (table['T1']['mean_meas'] - T_INF):.3f}, "
              f"sim {(d['mean_sim'] - T_INF) / (table['T1']['mean_sim'] - T_INF):.3f}")
    u_m, u_s = meas["u"], np.interp(tm, ts, sim[:, 3])
    print(f"PWM: measured {u_m.min():.0f}..{u_m.max():.0f} (mean {u_m.mean():.1f}), simulated {u_s.min():.0f}..{u_s.max():.0f} (mean {u_s.mean():.1f})")

    # Sensitivity of the simulation to its fixed inputs.
    print("\nSensitivity (300 s): T1 amp, T5 amp, T5 lag vs T1 (deg), T5 mean")
    def summary(s):
        y1, y5 = np.interp(tm, s[:, 0], s[:, 4]), np.interp(tm, s[:, 0], s[:, 8])
        _, b1, p1, _ = harmonics(tm, y1, w)
        m5, b5, p5, _ = harmonics(tm, y5, w)
        return b1, b5, np.degrees(FL.wrap(p1 - p5)), m5
    base = summary(sim)
    print(f"  nominal            {base[0]:.2f} {base[1]:.2f} {base[2]:.1f} {base[3]:.2f}")
    sens = [("kappa +1 sigma", dict(kappa=KAPPA + SIG_KAPPA)), ("nu +1 sigma", dict(nu=NU + SIG_NU)),
            ("G x 1.2", dict(G=G * 1.2)), ("T_inf + 0.5 C", dict(t_inf=T_INF + 0.5))]
    for label, kw in sens:
        kw2 = dict(G=G)
        kw2.update(kw)
        Gv = kw2.pop("G")
        print(f"  {label:18} " + " ".join(f"{v:.2f}" if i != 2 else f"{v:.1f}" for i, v in enumerate(summary(simulate(P, Gv, **kw2)))))

    with open(DATA_DIR / "integrated_comparison_300s_mod8.csv", "w", newline="") as f:
        wtr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wtr.writeheader()
        wtr.writerows(rows)
    make_figure(tm, meas, sim, analytic, table, G)


INK, INK2, GRID = "#1f1f1f", "#5c5c5c", "#e6e6e6"
C_SIM, C_ANA, C_SP = "#257de0", "#f47230", "#00b894"


def make_figure(tm, meas, sim, analytic, table, G):
    ts = sim[:, 0]
    panels = [("Requested setpoint and TEC block (tec_C)", "TEC", "tec_C", 2, None),
              ("Rod boundary T1, x = 0 (first hole)", "T1", "rod1_C", 4, 0.0),
              ("T3, x = 50 mm", "T3", "rod3_C", 6, 0.05),
              ("T5, x = 100 mm", "T5", "rod5_C", 8, 0.10)]
    fig, axes = plt.subplots(5, 1, figsize=(16, 15), sharex=True,
                             gridspec_kw={"height_ratios": [3, 3, 3, 3, 2]})
    for ax, (title, nm, mc, col, x) in zip(axes, panels):
        if nm == "TEC":
            ax.plot(tm, meas["setpoint"], color=C_SP, lw=2, ls="--", label="requested setpoint")
        ax.plot(tm, meas[mc], color=INK, lw=2.2, label="measured")
        if x is not None:
            ax.plot(tm, analytic(x, tm), color=C_ANA, lw=2, ls="--",
                    label="analytical (measured T1 boundary)" if nm != "T1" else "analytical boundary = T1 fit")
        ax.plot(ts, sim[:, col], color=C_SIM, lw=2, label="numerical TEC-rod model")
        d = table[nm]
        txt = (f"amplitude  meas {d['amp_meas']:.2f}  sim {d['amp_sim']:.2f}"
               + ("" if nm == "TEC" else f"  ana {d['amp_ana']:.2f}") + " °C\n"
               f"lag vs setpoint  meas {d['lag_meas']:.0f}°  sim {d['lag_sim']:.0f}°"
               + ("" if nm == "TEC" else f"  ana {d['lag_ana']:.0f}°") + "\n"
               f"mean  meas {d['mean_meas']:.2f}  sim {d['mean_sim']:.2f}"
               + ("" if nm == "TEC" else f"  ana {d['mean_ana']:.2f}") + " °C")
        ax.text(1.01, 0.5, txt, transform=ax.transAxes, fontsize=9.5, color=INK, va="center", family="monospace")
        ax.set_title(title, fontsize=12, loc="left", color=INK)
        ax.set_ylabel("T (°C)", fontsize=11)
        ax.legend(frameon=False, fontsize=9.5, loc="upper left", ncol=4)
        lo, hi = ax.get_ylim()
        ax.set_ylim(lo, hi + 0.25 * (hi - lo))
    ax = axes[4]
    for nm, mc, col, c in (("T1", "rod1_C", 4, "#0e3d7e"), ("T3", "rod3_C", 6, "#2370cd"), ("T5", "rod5_C", 8, "#6aabf1")):
        ax.plot(tm, np.interp(tm, ts, sim[:, col]) - meas[mc], color=c, lw=1.8, label=f"{nm}: sim − meas")
    ax.axhline(0, color=INK2, lw=1)
    ax.set_title("Residuals, numerical model − measured", fontsize=12, loc="left", color=INK)
    ax.set_ylabel("ΔT (°C)", fontsize=11)
    ax.set_xlabel("Arduino time t (s); simulation phased to the requested setpoint", fontsize=11)
    ax.legend(frameon=False, fontsize=9.5, ncol=3, loc="upper left")
    for a in axes:
        a.grid(True, color=GRID)
        a.set_axisbelow(True)
        for sp in ("top", "right"):
            a.spines[sp].set_visible(False)
        a.tick_params(colors=INK2)
    fig.suptitle(f"τ = 300 s, PI Kp = {KP:g}, Ki = {KI:g}, Tset = {TA:g} + {TB:g} sin(ωt) °C; run {STAMP}, "
                 f"window {SEGMENTS[300][1][0]}–{SEGMENTS[300][1][1]} s\nModel: G = {G:.2f} W/K fitted at 400 s; "
                 f"κ = {KAPPA * 1e6:.1f} mm²/s, ν = {NU * 1e3:.2f} ks⁻¹ from 100/200/400/500 s", fontsize=12, x=0.02, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(DATA_DIR / "A5_4_integrated_comparison_300s.png", dpi=130)
    print("\nSaved A5_4_integrated_comparison_300s.png and integrated_comparison_300s_mod8.csv")


if __name__ == "__main__":
    main()
