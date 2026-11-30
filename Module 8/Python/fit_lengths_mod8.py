"""Characteristic lengths 1/m, 1/q, 1/q' from the Module 8 sinusoid runs.

For each forcing period:
  1. Per-cycle sine-plus-drift fits; retain the longest run of consecutive cycles whose
     cycle-to-cycle change on every rod sensor is < AMP_TOL (amplitude), < PHASE_TOL_DEG
     (phase) and < MEAN_TOL_C (mean).
  2. One time fit T = a + d (t - t_mid) + B sin(w t + phi) per sensor over the retained
     cycles -> a_i, B_i, phi_i. Uncertainty = max(covariance, cycle-to-cycle scatter / sqrt(N)).
  3. Semi-infinite spatial fits  ln B = ln B0 - q x  and  phi = phi0 - q' x  (weighted; the
     position uncertainty enters through the effective-variance method).
  4. Finite insulated-tip check: refit the complex amplitude with
     cosh(k (L - x)) / cosh(k L), k = q + i q'. The semi-infinite q, q' are used if both
     finite-fit values agree within 1 sigma; otherwise the finite-fit values are used.
  5. Angstrom relation m_A = sqrt(q^2 - q'^2) (Monte Carlo propagation).
  6. Mean profile  a(zeta) - T_inf = (a0 - T_inf) cosh(mu (1 - zeta)) / cosh(mu),
     zeta = x / L, fitted for a0 and mu; m = mu / L.

Run from the repo root:  python "Module 8/Python/fit_lengths_mod8.py"
"""

import csv
from pathlib import Path

import matplotlib
import matplotlib.ticker

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
SENSORS = ["rod1_C", "rod2_C", "rod3_C", "rod4_C", "rod5_C"]
ALL_CH = ["tec_C"] + SENSORS

X_M = np.array([0.0, 0.025, 0.050, 0.075, 0.100])  # T1 at x = 0 (README section 1)
SIGMA_X_M = np.array([0.0, 0.003, 0.003, 0.003, 0.003])  # T1 is the reference
L_M, SIGMA_L_M = 0.283, 0.003
D_M = 0.011  # rod diameter (m)
SIGMA_TINF_C = 0.5

# Cycle selection (experimenter's choice, 2026-11-30).
AMP_TOL = 0.05
PHASE_TOL_DEG = 2.0
MEAN_TOL_C = 0.2

# Room temperature: mean of all six channels on the pre-heating plateau (PWM = 0).
# Sensor-to-sensor offset sigma = standard deviation of the five rod readings there.
DAYS = {
    "20261123_104339": (30.0, 107.0),
    "20261129_185238": (120.0, 261.0),
}
# period_s: (stamp, sinusoid segment start, segment end) from the PI log.
RUNS = {
    100: ("20261123_104339", 1250.3, 2389.3),
    200: ("20261123_104339", 2419.7, 4065.4),
    300: ("20261129_185238", 1657.9, 4702.3),
    400: ("20261129_185238", 4705.8, 9161.7),
    500: ("20261129_185238", 9165.9, 13645.9),
}

# Module 7 full-length mean profile (finite insulated tip), Module 7 README.
M7_M, M7_SIGMA_M = 5.35, 0.23

RNG = np.random.default_rng(39)
N_MC = 20000


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def load(stamp):
    rows = read_csv(DATA_DIR / f"raw_mod8_{stamp}.csv")
    t = np.array([float(r["time_s"]) for r in rows])
    return t, {c: np.array([float(r[c]) for r in rows]) for c in ALL_CH}


def wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def time_fit(t, y, w):
    """y = a + d (t - t_mid) + A sin(w t) + B cos(w t). Returns values, sigmas, residuals."""
    tm = 0.5 * (t[0] + t[-1])
    X = np.column_stack([np.ones_like(t), t - tm, np.sin(w * t), np.cos(w * t)])
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    res = y - X @ coef
    cov = res @ res / (len(t) - 4) * np.linalg.inv(X.T @ X)
    a, _, A, B = coef
    amp, phi = np.hypot(A, B), np.arctan2(B, A)
    j_amp = np.array([0, 0, A / amp, B / amp])
    j_phi = np.array([0, 0, -B / amp**2, A / amp**2])
    sig = (np.sqrt(cov[0, 0]), np.sqrt(j_amp @ cov @ j_amp), np.sqrt(j_phi @ cov @ j_phi))
    return (a, amp, phi), sig, res


def select_cycles(t, data, w, period, start, end):
    n = int((end - start + 1e-6) // period)
    cyc = []
    for k in range(n):
        m = (t >= start + k * period) & (t < start + (k + 1) * period)
        cyc.append({s: time_fit(t[m], data[s][m], w)[0] for s in SENSORS})
    ok = []
    for k in range(1, n):
        good = True
        for s in SENSORS:
            (c0, a0, p0), (c1, a1, p1) = cyc[k - 1][s], cyc[k][s]
            good &= abs(a1 - a0) / a0 < AMP_TOL
            good &= abs(np.degrees(wrap(p1 - p0))) < PHASE_TOL_DEG
            good &= abs(c1 - c0) < MEAN_TOL_C
        ok.append(bool(good))
    best = (0, None)  # (number of passing transitions, last transition index); ties -> later
    run = 0
    for k, g in enumerate(ok):
        run = run + 1 if g else 0
        if run and run >= best[0]:
            best = (run, k)
    if best[1] is None:
        raise SystemExit(f"period {period}: no settled pair of cycles")
    last_cycle = best[1] + 1
    first_cycle = last_cycle - best[0]
    return first_cycle, last_cycle, n, ok, cyc


def wls_line(x, y, sy, sx, iters=4):
    """Weighted y = b0 + b1 x with effective variance sy^2 + (b1 sx)^2. Errors scaled if chi2/dof > 1."""
    b1 = np.polyfit(x, y, 1)[0]
    for _ in range(iters):
        s = np.sqrt(sy**2 + (b1 * sx) ** 2)
        W = 1 / s**2
        X = np.column_stack([np.ones_like(x), x])
        cov = np.linalg.inv(X.T @ (W[:, None] * X))
        b = cov @ X.T @ (W * y)
        b1 = b[1]
    res = y - X @ b
    chi2 = np.sum(res**2 * W)
    dof = len(x) - 2
    scale = max(1.0, chi2 / dof)
    return b, np.sqrt(np.diag(cov) * scale), chi2, dof, res, s


def finite_complex_fit(x, lnB, phi, s_ln, s_ph, q0, qp0, L):
    """Profile chi2 over k = q + i q' for theta = theta0 cosh(k(L-x))/cosh(kL)."""
    def chi2_grid(qs, qps):
        Q, QP = np.meshgrid(qs, qps, indexing="ij")
        k = (Q + 1j * QP)[..., None]
        g = np.log(np.cosh(k * (L - x)) / np.cosh(k * L))
        w1, w2 = 1 / s_ln**2, 1 / s_ph**2
        r1 = lnB - g.real
        r2 = phi - g.imag
        r1 = r1 - np.sum(w1 * r1, -1, keepdims=True) / w1.sum()
        r2 = r2 - np.sum(w2 * r2, -1, keepdims=True) / w2.sum()
        return np.sum(w1 * r1**2 + w2 * r2**2, -1), Q, QP

    qs = np.linspace(0.6 * q0, 1.4 * q0, 321)
    qps = np.linspace(0.6 * qp0, 1.4 * qp0, 321)
    c2, Q, QP = chi2_grid(qs, qps)
    i = np.unravel_index(np.argmin(c2), c2.shape)
    dof = 2 * len(x) - 4
    scale = max(1.0, c2[i] / dof)
    inside = c2 <= c2[i] + scale
    return Q[i], QP[i], 0.5 * np.ptp(Q[inside]), 0.5 * np.ptp(QP[inside]), c2[i], dof


def cosh_profile(zeta, mu):
    return np.cosh(mu * (1 - zeta)) / np.cosh(mu)


def fit_mu(x, a, s_a, t_inf, L):
    """Fit a - T_inf = theta0 cosh(mu(1-zeta))/cosh(mu). Returns mu, sigma_mu, theta0, chi2, dof, sigma_eff, edge flag."""
    zeta = x / L
    th = a - t_inf
    mus = np.arange(0.0005, 8.0, 0.0005)
    mu_g = 1.5
    for _ in range(4):
        # Effective variance: offset/statistics plus position error mapped through |d theta / dx|.
        slope = th[0] * mu_g / L * np.sinh(mu_g * (1 - zeta)) / np.cosh(mu_g)
        s = np.sqrt(s_a**2 + (slope * SIGMA_X_M) ** 2)
        W = 1 / s**2
        F = cosh_profile(zeta[None, :], mus[:, None])
        t0 = np.sum(W * F * th, 1) / np.sum(W * F * F, 1)
        c2 = np.sum(W * (th - t0[:, None] * F) ** 2, 1)
        k = int(np.argmin(c2))
        mu_g = mus[k]
    dof = len(x) - 2
    scale = max(1.0, c2[k] / dof)
    inside = mus[c2 <= c2[k] + scale]
    edge = inside.min() <= mus[0] or inside.max() >= mus[-1]
    return mus[k], 0.5 * (inside.max() - inside.min()), t0[k], c2[k], dof, s, edge, (inside.min(), inside.max())


def main():
    rooms = {}
    for stamp, (t0, t1) in DAYS.items():
        t, d = load(stamp)
        m = (t >= t0) & (t < t1)
        means = np.array([d[c][m].mean() for c in ALL_CH])
        rooms[stamp] = (means.mean(), means[1:].std(ddof=1))
        print(f"{stamp}: T_inf = {means.mean():.2f} +/- {SIGMA_TINF_C} C (plateau {t0:g}-{t1:g} s), "
              f"rod offset sigma = {means[1:].std(ddof=1):.2f} C")

    sensor_rows, period_rows, plot = [], [], {}
    cache = {}
    for P, (stamp, seg0, seg1) in RUNS.items():
        if stamp not in cache:
            cache[stamp] = load(stamp)
        t, data = cache[stamp]
        w = 2 * np.pi / P
        c0, c1, n, ok, cyc = select_cycles(t, data, w, P, seg0, seg1)
        ncyc = c1 - c0 + 1
        win0, win1 = seg0 + c0 * P, seg0 + (c1 + 1) * P
        win = (t >= win0) & (t < win1)
        t_inf, s_off = rooms[stamp]
        print(f"\n=== {P} s ({stamp}): retained cycles {c0}-{c1} of 0-{n - 1} ({ncyc} cycles), "
              f"{win0:.1f}-{win1:.1f} s; flags {''.join('Y' if g else 'n' for g in ok)}")

        a, sa, B, sB, ph, sph, rms = (np.zeros(5) for _ in range(7))
        seg = (t >= seg0 - 0.3 * P) & (t <= seg1 + 0.1 * P)
        trace = dict(t_seg=t[seg], seg_data={c: data[c][seg] for c in ALL_CH}, seg=(seg0, seg1), n=n, ok=ok,
                     cyc=(c0, c1), win=(win0, win1), tw=t[win], y={}, fit={})
        for i, s in enumerate(SENSORS):
            (ai, Bi, phi_i), (sai, sBi, sphi), res = time_fit(t[win], data[s][win], w)
            trace["y"][s], trace["fit"][s] = data[s][win], data[s][win] - res
            percyc = np.array([cyc[k][s] for k in range(c0, c1 + 1)])
            scat = percyc.std(0, ddof=1) / np.sqrt(ncyc)
            scat_ph = np.std(wrap(percyc[:, 2] - phi_i), ddof=1) / np.sqrt(ncyc)
            a[i], B[i], ph[i], rms[i] = ai, Bi, phi_i, res.std()
            sa[i] = max(sai, scat[0])
            sB[i] = max(sBi, scat[1])
            sph[i] = max(sphi, scat_ph)
        ph = ph[0] + np.unwrap(wrap(ph - ph[0]))  # continuous phase along x

        # Semi-infinite spatial fits.
        bA, sbA, chiA, dofA, resA, effA = wls_line(X_M, np.log(B), sB / B, SIGMA_X_M)
        bP, sbP, chiP, dofP, resP, effP = wls_line(X_M, ph, sph, SIGMA_X_M)
        q, sq, qp, sqp = -bA[1], sbA[1], -bP[1], sbP[1]

        # Finite insulated-tip check on the complex amplitude.
        qf, qpf, sqf, sqpf, chiF, dofF = finite_complex_fit(X_M, np.log(B), ph, effA, effP, q, qp, L_M)
        tip = np.abs(np.exp(-2 * (q + 1j * qp) * (L_M - X_M)))
        semi_ok = abs(qf - q) < sq and abs(qpf - qp) < sqp
        q_use, sq_use, qp_use, sqp_use = (q, sq, qp, sqp) if semi_ok else (qf, sqf, qpf, sqpf)

        # Angstrom m by Monte Carlo (positions shared by amplitude and phase fits).
        scA, scP = np.sqrt(max(1, chiA / dofA)), np.sqrt(max(1, chiP / dofP))
        qa_d, qb_d = np.empty(N_MC // 4), np.empty(N_MC // 4)
        for j in range(N_MC // 4):
            xd = X_M + RNG.normal(0, SIGMA_X_M)
            yA = np.log(B) + RNG.normal(0, scA * sB / B)
            yP = ph + RNG.normal(0, scP * sph)
            qa_d[j] = -np.polyfit(xd, yA, 1, w=B / sB)[0]
            qb_d[j] = -np.polyfit(xd, yP, 1, w=1 / sph)[0]
        if not semi_ok:  # shift by the finite-tip correction
            qa_d, qb_d = qa_d + (qf - q), qb_d + (qpf - qp)
        d2 = qa_d**2 - qb_d**2
        neg = int(np.sum(d2 <= 0))
        mA_draws = np.sqrt(d2[d2 > 0])
        m2 = q_use**2 - qp_use**2
        mA = np.sqrt(m2) if m2 > 0 else np.nan
        lo, hi = np.percentile(mA_draws, [16, 84])
        # kappa = omega / (2 q q'), nu = kappa (q^2 - q'^2); same correlated (q, q') draws.
        kappa = w / (2 * q_use * qp_use)
        nu = kappa * m2
        kap_d = w / (2 * qa_d * qb_d)
        nu_d = kap_d * d2
        cov_kn = np.cov(np.vstack([kap_d, nu_d]))  # total: data noise + positions
        s_kap, s_nu = np.sqrt(np.diag(cov_kn))
        rho_kn = cov_kn[0, 1] / (s_kap * s_nu)
        # Statistical part only (positions fixed). The holes are the same at every period, so
        # position errors are common to all periods and cancel when periods are compared.
        zero = np.zeros(5)
        chiAs, chiPs = wls_line(X_M, np.log(B), sB / B, zero)[2], wls_line(X_M, ph, sph, zero)[2]
        s_lnB_stat = np.sqrt(max(1, chiAs / 3)) * sB / B
        s_ph_stat = np.sqrt(max(1, chiPs / 3)) * sph
        kn_stat = kappa_nu_draws(X_M, np.log(B), s_lnB_stat, ph, s_ph_stat, w, N_MC // 4)
        cov_stat = np.cov(kn_stat)
        s_kap_st, s_nu_st = np.sqrt(np.diag(cov_stat))

        # Finite insulated-tip mean profile.
        s_a = np.sqrt(sa**2 + s_off**2)
        mu, smu_fit, th0, chiM, dofM, effM, edge, (mlo, mhi) = fit_mu(X_M, a, s_a, t_inf, L_M)
        mu_p = fit_mu(X_M, a, s_a, t_inf + SIGMA_TINF_C, L_M)[0]
        mu_m = fit_mu(X_M, a, s_a, t_inf - SIGMA_TINF_C, L_M)[0]
        smu_T = 0.5 * abs(mu_p - mu_m)
        smu = np.hypot(smu_fit, smu_T)
        m = mu / L_M
        sm = m * np.hypot(smu / mu, SIGMA_L_M / L_M)
        # Cross-check: zeta also depends on L, so refit with L +/- sigma_L.
        m_Lp = fit_mu(X_M, a, s_a, t_inf, L_M + SIGMA_L_M)[0] / (L_M + SIGMA_L_M)
        m_Lm = fit_mu(X_M, a, s_a, t_inf, L_M - SIGMA_L_M)[0] / (L_M - SIGMA_L_M)
        # Variant: a0 fixed to the measured T1 mean.
        zeta = X_M / L_M
        th = a - t_inf
        mus = np.arange(0.0005, 8, 0.0005)
        c2fix = np.sum(((th[None, :] - th[0] * cosh_profile(zeta[None, :], mus[:, None])) / effM) ** 2, 1)
        mu_fix = mus[np.argmin(c2fix)]
        resM = th - th0 * cosh_profile(zeta, mu)

        print(" sensor  x(m)   a_i (C)        B_i (C)          phi_i (deg)    resid RMS (C)")
        for i, s in enumerate(SENSORS):
            print(f"  T{i + 1}   {X_M[i]:.3f}  {a[i]:6.2f}+/-{sa[i]:.2f}  {B[i]:5.3f}+/-{sB[i]:.3f}  "
                  f"{np.degrees(ph[i]):7.1f}+/-{np.degrees(sph[i]):.1f}  {rms[i]:.3f}")
            sensor_rows.append({
                "period_s": P, "stamp": stamp, "window_s": f"{win0:.1f}-{win1:.1f}", "cycles": f"{c0}-{c1}",
                "sensor": f"T{i + 1}", "x_m": X_M[i], "a_C": f"{a[i]:.3f}", "sigma_a_C": f"{sa[i]:.3f}",
                "B_C": f"{B[i]:.4f}", "sigma_B_C": f"{sB[i]:.4f}", "phi_deg": f"{np.degrees(ph[i]):.2f}",
                "sigma_phi_deg": f"{np.degrees(sph[i]):.2f}", "time_fit_resid_rms_C": f"{rms[i]:.3f}",
                "lnB_resid": f"{resA[i]:+.4f}", "phi_resid_deg": f"{np.degrees(resP[i]):+.2f}",
                "mean_resid_C": f"{resM[i]:+.3f}", "mean_sigma_eff_C": f"{effM[i]:.3f}",
            })
        print(f" amplitude: q  = {q:.2f} +/- {sq:.2f} 1/m, chi2 = {chiA:.2f}/{dofA}")
        print(f" phase:     q' = {qp:.2f} +/- {sqp:.2f} 1/m, chi2 = {chiP:.2f}/{dofP}")
        print(f" finite tip: q = {qf:.2f} +/- {sqf:.2f}, q' = {qpf:.2f} +/- {sqpf:.2f}, chi2 = {chiF:.2f}/{dofF}; "
              f"|reflection| at T1..T5 = {', '.join(f'{v:.3f}' for v in tip)} -> "
              f"{'semi-infinite supported' if semi_ok else 'USE FINITE'}")
        print(f" Angstrom m = sqrt(q^2 - q'^2) = {mA:.2f} (68% MC {lo:.2f}-{hi:.2f}) 1/m; "
              f"q^2 < q'^2 in {100 * neg / (N_MC // 4):.1f}% of draws")
        print(f" kappa = w/(2 q q') = {kappa * 1e6:.2f} +/- {s_kap_st * 1e6:.2f} (stat) / {s_kap * 1e6:.2f} (total) mm^2/s; "
              f"nu = kappa (q^2 - q'^2) = {nu * 1e3:.3f} +/- {s_nu_st * 1e3:.3f} (stat) / {s_nu * 1e3:.3f} (total) 1/ks; "
              f"stat chi2 amp/phase = {chiAs:.1f}/{chiPs:.1f} (3 dof); corr(total) = {rho_kn:+.2f}; "
              f"MC sigma_q, sigma_q' = {qa_d.std():.2f}, {qb_d.std():.2f}, corr(q, q') = {np.corrcoef(qa_d, qb_d)[0, 1]:+.2f}")
        print(f" mean profile: mu = {mu:.3f} +/- {smu_fit:.3f} (fit) +/- {smu_T:.3f} (T_inf) = {mu:.3f} +/- {smu:.3f}, "
              f"a0 = {th0 + t_inf:.2f} C, chi2 = {chiM:.2f}/{dofM}{' (interval hits grid edge)' if edge else ''}")
        print(f"   m = mu/L = {m:.2f} +/- {sm:.2f} 1/m; L +/- sigma_L refit gives m = {m_Lm:.2f} / {m_Lp:.2f}; "
              f"a0 fixed at T1: mu = {mu_fix:.3f} (m = {mu_fix / L_M:.2f})")
        print(f"   residuals a - fit (C): {', '.join(f'{r:+.3f}' for r in resM)}; sigma_eff: {', '.join(f'{v:.2f}' for v in effM)}")

        period_rows.append({
            "period_s": P, "stamp": stamp, "window_s": f"{win0:.1f}-{win1:.1f}", "cycles": ncyc,
            "T_inf_C": f"{t_inf:.2f}",
            "q_per_m": f"{q:.3f}", "sigma_q": f"{sq:.3f}", "chi2_amp": f"{chiA:.2f}",
            "qprime_per_m": f"{qp:.3f}", "sigma_qprime": f"{sqp:.3f}", "chi2_phase": f"{chiP:.2f}",
            "q_finite": f"{qf:.3f}", "qprime_finite": f"{qpf:.3f}", "semi_infinite_supported": semi_ok,
            "m_angstrom_per_m": f"{mA:.3f}", "m_angstrom_lo68": f"{lo:.3f}", "m_angstrom_hi68": f"{hi:.3f}",
            "kappa_mm2_per_s": f"{kappa * 1e6:.2f}", "sigma_kappa_stat": f"{s_kap_st * 1e6:.2f}",
            "sigma_kappa_total": f"{s_kap * 1e6:.2f}",
            "nu_per_s": f"{nu:.5f}", "sigma_nu_stat": f"{s_nu_st:.5f}", "sigma_nu_total": f"{s_nu:.5f}",
            "corr_kappa_nu_total": f"{rho_kn:+.3f}",
            "mu": f"{mu:.4f}", "sigma_mu_fit": f"{smu_fit:.4f}", "sigma_mu_Tinf": f"{smu_T:.4f}",
            "chi2_mean": f"{chiM:.2f}", "a0_C": f"{th0 + t_inf:.3f}",
            "m_per_m": f"{m:.3f}", "sigma_m": f"{sm:.3f}",
            "inv_m_m": f"{1 / m:.4f}", "sigma_inv_m": f"{sm / m**2:.4f}",
            "inv_q_m": f"{1 / q_use:.4f}", "sigma_inv_q": f"{sq_use / q_use**2:.4f}",
            "inv_qprime_m": f"{1 / qp_use:.4f}", "sigma_inv_qprime": f"{sqp_use / qp_use**2:.4f}",
        })
        plot[P] = dict(B=B, sB=sB, ph=ph, sph=sph, a=a, t_inf=t_inf, effA=effA, effP=effP, effM=effM,
                       bA=bA, bP=bP, mu=mu, th0=th0, resA=resA, resP=resP, resM=resM,
                       m=m, sm=sm, q=q_use, sq=sq_use, qp=qp_use, sqp=sqp_use, day=stamp,
                       kn=np.array([kappa, nu]), cov_kn=cov_kn, cov_stat=cov_stat, w=w,
                       lnB=np.log(B), s_lnB=s_lnB_stat, phs=ph, s_ph=s_ph_stat,
                       q_semi=q, sq_semi=sq, qp_semi=qp, sqp_semi=sqp, q_fin=qf, sq_fin=sqf, qp_fin=qpf,
                       sqp_fin=sqpf, tip=tip, semi_ok=semi_ok, smu=smu, rms=rms, trace=trace, stamp=stamp,
                       sq_stat=wls_line(X_M, np.log(B), s_lnB_stat, zero)[1][1],
                       sqp_stat=wls_line(X_M, ph, s_ph_stat, zero)[1][1])

    for name, rows in (("lengths_sensor_fits_mod8.csv", sensor_rows), ("lengths_mod8.csv", period_rows)):
        with open(DATA_DIR / name, "w", newline="") as f:
            wtr = csv.DictWriter(f, fieldnames=list(rows[0]))
            wtr.writeheader()
            wtr.writerows(rows)

    make_length_plot(plot)
    make_spatial_plot(plot)
    ref, cov_ref = combine_kappa_nu(plot)
    make_model_plot(plot, ref, cov_ref)
    make_raw_plot(plot)
    make_timefit_plots(plot)
    validity_checks(plot, ref)
    global_fit(plot)
    print("\nSaved lengths_mod8.csv, lengths_sensor_fits_mod8.csv, kappa_nu_mod8.csv, validity_checks_mod8.csv, "
          "global_fit_mod8.csv, lengths_mod8.png, lengths_spatial_fits_mod8.png, lengths_model_mod8.png, "
          "lengths_raw_intervals_mod8.png, lengths_timefits_<P>s_mod8.png, lengths_validity_mod8.png")


def make_raw_plot(plot):
    """Imported raw records for each period: full sinusoid segment, retained window, excluded cycles."""
    Ps = sorted(plot)
    fig, axes = plt.subplots(len(Ps), 1, figsize=(15, 3.6 * len(Ps)))
    cols = {"tec_C": INK} | {s: c for s, c in zip(SENSORS, RAMP)}
    for ax, P in zip(axes, Ps):
        tr = plot[P]["trace"]
        seg0, seg1 = tr["seg"]
        for k in range(tr["n"]):
            a0, a1 = seg0 + k * P, seg0 + (k + 1) * P
            kept = tr["cyc"][0] <= k <= tr["cyc"][1]
            ax.axvspan(a0, a1, color="#cfe3f8" if kept else "#f2f2f2", lw=0, zorder=0)
            flag = "" if k == 0 else ("✓" if tr["ok"][k - 1] else "✗")
            ax.text(0.5 * (a0 + a1), 1.0, f"{k}{flag}", transform=ax.get_xaxis_transform(), ha="center",
                    va="bottom", fontsize=9, color=INK if kept else INK2)
        for c in ALL_CH:
            ax.plot(tr["t_seg"], tr["seg_data"][c], color=cols[c], lw=1.4,
                    label="TEC" if c == "tec_C" else f"T{c[3]}")
        ax.axvline(seg0, color=INK2, ls=":", lw=1)
        style(ax)
        ax.set_ylabel("T (°C)", fontsize=11)
        ax.set_title(f"τ = {P} s, run {plot[P]['stamp']}: sinusoid from {seg0:g} s; retained cycles "
                     f"{tr['cyc'][0]}–{tr['cyc'][1]} = {tr['win'][0]:.1f}–{tr['win'][1]:.1f} s (blue); "
                     f"grey = excluded", fontsize=11, loc="left", pad=16)
    axes[0].legend(frameon=False, fontsize=9.5, ncol=6, loc="lower right")
    axes[-1].set_xlabel("Arduino time (s). Cycle labels: index and whether its change from the previous cycle "
                        "passed (✓) the 5% amplitude / 2° phase / 0.2 °C mean test on every rod sensor.\n"
                        "Retained = longest run of ✓ cycles plus the cycle before it (its own ✗ compares it "
                        "with the cycle before, which is excluded).", fontsize=10.5)
    fig.tight_layout()
    fig.savefig(DATA_DIR / "lengths_raw_intervals_mod8.png", dpi=110)
    plt.close(fig)


def make_timefit_plots(plot):
    """Per period: every retained sensor with its sine-plus-drift fit, and the time-fit residuals."""
    for P in sorted(plot):
        d, tr = plot[P], plot[P]["trace"]
        fig, (ax, axr) = plt.subplots(2, 1, figsize=(13, 9), sharex=True, gridspec_kw={"height_ratios": [3, 2]})
        for i, s in enumerate(SENSORS):
            ax.plot(tr["tw"][::3], tr["y"][s][::3], "o", color=RAMP[i], ms=2.5, alpha=0.6)
            ax.plot(tr["tw"], tr["fit"][s], color=RAMP[i], lw=2,
                    label=f"T{i + 1}: a = {d['a'][i]:.2f} °C, B = {d['B'][i]:.3f} °C, "
                          f"φ = {np.degrees(d['ph'][i]):.1f}°")
            off = -0.25 * i
            axr.plot(tr["tw"], tr["y"][s] - tr["fit"][s] + off, color=RAMP[i], lw=1.2)
            axr.text(tr["tw"][-1], off, f"  T{i + 1}  RMS {d['rms'][i]:.3f} °C", va="center", fontsize=9.5)
            axr.axhline(off, color=GRID, lw=1)
        ax.set_ylabel("Temperature (°C)", fontsize=11)
        ax.set_title(f"τ = {P} s, run {d['stamp']}, {tr['win'][0]:.1f}–{tr['win'][1]:.1f} s: points = measured, "
                     f"lines = T = a + d(t − t_mid) + B sin(ωt + φ)", fontsize=11.5, loc="left")
        ax.legend(frameon=False, fontsize=9.5, loc="upper right", ncol=1)
        axr.set_ylabel("Residual (°C), offset 0.25 per sensor", fontsize=10.5)
        axr.set_xlabel("Arduino time (s)", fontsize=11)
        for a in (ax, axr):
            style(a)
        lo, hi = ax.get_ylim()
        ax.set_ylim(lo, hi + 0.35 * (hi - lo))
        fig.tight_layout()
        fig.savefig(DATA_DIR / f"lengths_timefits_{P}s_mod8.png", dpi=110)
        plt.close(fig)


def validity_checks(plot, ref):
    """Finite-length (oscillation and mean) and transverse-Biot checks for the retained sensors."""
    Ps = sorted(plot)
    xs = np.linspace(0, L_M, 300)
    rows = []
    print("\n=== Validity checks")
    bi_ref = ref[1] * D_M**2 / (16 * ref[0])  # Bi_perp = hR/(2k) with h = nu rho c d/4, k = kappa rho c
    for P in Ps:
        d = plot[P]
        k_, n_ = d["kn"]
        bi = n_ * D_M**2 / (16 * k_) if n_ > 0 else np.nan
        delta = np.sqrt(2 * k_ / d["w"])  # thermal penetration depth of the oscillation
        m_osc = np.sqrt(max(n_, 0) / k_)
        mean_tip = cosh_profile(X_M / L_M, m_osc * L_M) / np.exp(-m_osc * X_M)
        rows.append({"period_s": P, "tip_reflection_T1..T5": " ".join(f"{v:.4f}" for v in d["tip"]),
                     "q_semi": f"{d['q_semi']:.3f}", "q_finite": f"{d['q_fin']:.3f}", "sigma_q": f"{d['sq_semi']:.3f}",
                     "qprime_semi": f"{d['qp_semi']:.3f}", "qprime_finite": f"{d['qp_fin']:.3f}",
                     "sigma_qprime": f"{d['sqp_semi']:.3f}", "semi_infinite_supported": d["semi_ok"],
                     "mean_finite_over_semi_T5": f"{mean_tip[-1]:.3f}", "Bi_perp": f"{bi:.2e}",
                     "penetration_depth_m": f"{delta:.4f}", "radius_over_depth": f"{D_M / 2 / delta:.3f}"})
        print(f"  {P} s: tip reflection at T5 {d['tip'][-1]:.4f}; q semi/finite {d['q_semi']:.2f}/{d['q_fin']:.2f} "
              f"(sigma {d['sq_semi']:.2f}), q' {d['qp_semi']:.2f}/{d['qp_fin']:.2f} (sigma {d['sqp_semi']:.2f}); "
              f"mean-profile finite/semi at T5 = {mean_tip[-1]:.3f}; Bi_perp = {bi:.1e}; R/delta = {D_M / 2 / delta:.3f}")
    print(f"  shared (kappa, nu): Bi_perp = {bi_ref:.1e} (<< 1: cross-section isothermal)")
    with open(DATA_DIR / "validity_checks_mod8.csv", "w", newline="") as f:
        wtr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wtr.writeheader()
        wtr.writerows(rows)

    fig, axes = plt.subplots(1, 3, figsize=(18, 6))
    ax = axes[0]
    for j, P in enumerate(Ps):
        d = plot[P]
        k = d["q_semi"] + 1j * d["qp_semi"]
        ax.plot(xs, np.abs(np.exp(-2 * k * (L_M - xs))), color=RAMP[j], lw=2, label=f"τ = {P} s")
        ax.plot(X_M, d["tip"], "o", color=RAMP[j], ms=6)
    ax.axhline(0.01, color=INK2, ls="--", lw=1)
    ax.text(0.002, 0.012, "1%", color=INK2, fontsize=10)
    ax.axvspan(X_M[0], X_M[-1], color="#cfe3f8", alpha=0.5, lw=0)
    ax.set_yscale("log")
    ax.set_xlabel("Position x from T1 (m); shaded = sensors T1–T5", fontsize=11)
    ax.set_ylabel("|tip reflection| = |exp(−2k(L − x))|", fontsize=11)
    ax.set_title("Oscillation: finite-tip correction to the semi-infinite wave", fontsize=12, loc="left")
    ax.legend(frameon=False, fontsize=10)
    ax = axes[1]
    for mm, ls in ((np.sqrt(ref[1] / ref[0]), "-"), (5.55, "--")):
        ax.plot(xs, cosh_profile(xs / L_M, mm * L_M) / np.exp(-mm * xs), color=INK, lw=2, ls=ls,
                label=f"m = {mm:.2f} m⁻¹ ({'oscillation, √(ν/κ)' if ls == '-' else 'mean-profile fits, 100–400 s'})")
    ax.axvspan(X_M[0], X_M[-1], color="#cfe3f8", alpha=0.5, lw=0)
    ax.set_xlabel("Position x from T1 (m)", fontsize=11)
    ax.set_ylabel("cosh[m(L − x)]/cosh(mL) ÷ exp(−mx)", fontsize=11)
    ax.set_title("Mean profile: insulated tip vs semi-infinite (mL ≈ 1.6)", fontsize=12, loc="left")
    ax.legend(frameon=False, fontsize=10)
    ax = axes[2]
    for j, P in enumerate(Ps):
        d = plot[P]
        ax.errorbar(P - 8, d["q_semi"], yerr=d["sq_semi"], fmt="s", color=C_Q, ms=7)
        ax.errorbar(P - 3, d["q_fin"], yerr=d["sq_fin"], fmt="s", color=C_Q, ms=7, mfc="white", alpha=0.7)
        ax.errorbar(P + 3, d["qp_semi"], yerr=d["sqp_semi"], fmt="^", color=C_QP, ms=7)
        ax.errorbar(P + 8, d["qp_fin"], yerr=d["sqp_fin"], fmt="^", color=C_QP, ms=7, mfc="white", alpha=0.7)
    ax.plot([], [], "s", color=C_Q, label="q, semi-infinite (filled) / finite tip (open)")
    ax.plot([], [], "^", color=C_QP, label="q′, semi-infinite (filled) / finite tip (open)")
    ax.set_xticks(Ps)
    ax.set_xlabel("Forcing period τ (s)", fontsize=11)
    ax.set_ylabel("Wavenumber (m⁻¹)", fontsize=11)
    ax.set_title("Semi-infinite vs finite-tip fits", fontsize=12, loc="left")
    ax.legend(frameon=False, fontsize=10)
    for a in axes:
        style(a)
    fig.suptitle(f"Validity checks. Transverse Biot number Bi⊥ = hR/(2k) = νd²/(16κ) = {bi_ref:.1e} ≪ 1 "
                 f"(cross-section isothermal); oscillation penetration depth √(2κ/ω) = "
                 f"{1000 * np.sqrt(2 * ref[0] * 100 / (2 * np.pi)):.0f}–{1000 * np.sqrt(2 * ref[0] * 500 / (2 * np.pi)):.0f} mm "
                 f"≫ R = {1000 * D_M / 2:.1f} mm", fontsize=12, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(DATA_DIR / "lengths_validity_mod8.png", dpi=120)
    plt.close(fig)


def global_fit(plot):
    """Optional extension: fit all five retained T_i(t) of a period at once with shared q, q', B0, phi0
    (per-sensor mean and drift free). Compared with the two-stage result."""
    rows = []
    print("\n=== Global fit (all retained sensors at once) vs two-stage")
    for P in sorted(plot):
        d, tr = plot[P], plot[P]["trace"]
        w = d["w"]
        t = tr["tw"]
        tm = 0.5 * (t[0] + t[-1])
        sig = d["rms"]  # per-sensor weight = its own time-fit residual RMS
        Y = np.concatenate([tr["y"][s] / sig[i] for i, s in enumerate(SENSORS)])
        nt = len(t)

        def design(q, qp):
            X = np.zeros((5 * nt, 12))
            for i in range(5):
                r = slice(i * nt, (i + 1) * nt)
                X[r, i] = 1 / sig[i]
                X[r, 5 + i] = (t - tm) / sig[i]
                e = np.exp(-q * X_M[i]) / sig[i]
                X[r, 10] = e * np.sin(w * t - qp * X_M[i])
                X[r, 11] = e * np.cos(w * t - qp * X_M[i])
            return X

        def chi2(q, qp):
            X = design(q, qp)
            c, *_ = np.linalg.lstsq(X, Y, rcond=None)
            r = Y - X @ c
            return r @ r, c, r

        q0, qp0 = d["q_semi"], d["qp_semi"]
        best = (np.inf, q0, qp0)
        for span, nn in ((0.15, 21), (0.02, 21)):
            for qq in np.linspace(best[1] * (1 - span), best[1] * (1 + span), nn):
                for pp in np.linspace(best[2] * (1 - span), best[2] * (1 + span), nn):
                    c2 = chi2(qq, pp)[0]
                    if c2 < best[0]:
                        best = (c2, qq, pp)
        c2, qg, qpg = best
        _, c, r = chi2(qg, qpg)
        # Covariance from the Jacobian (linear params + q, q'), scaled by chi2/dof.
        h = 1e-4
        J = np.column_stack([design(qg, qpg),
                             (design(qg + h, qpg) @ c - design(qg - h, qpg) @ c) / (2 * h),
                             (design(qg, qpg + h) @ c - design(qg, qpg - h) @ c) / (2 * h)])
        dof = len(Y) - 14
        cov = np.linalg.inv(J.T @ J) * (c2 / dof)
        s_formal = np.sqrt(np.diag(cov)[-2:])
        # Residuals are autocorrelated; inflate by sqrt((1 + rho)/(1 - rho)) with the lag-1 autocorrelation.
        rho = np.mean([np.corrcoef(r[i * nt:(i + 1) * nt - 1], r[i * nt + 1:(i + 1) * nt])[0, 1] for i in range(5)])
        s_corr = s_formal * np.sqrt((1 + rho) / (1 - rho))
        res_rms = np.array([np.std(r[i * nt:(i + 1) * nt]) * sig[i] for i in range(5)])
        print(f"  {P} s: global q = {qg:.2f} +/- {s_corr[0]:.2f} (formal {s_formal[0]:.2f}), "
              f"q' = {qpg:.2f} +/- {s_corr[1]:.2f} (formal {s_formal[1]:.2f}) 1/m, chi2/dof = {c2 / dof:.2f}, "
              f"lag-1 rho = {rho:.3f} | two-stage q = {d['q_semi']:.2f} +/- {d['sq_stat']:.2f} (stat) / "
              f"{d['sq_semi']:.2f} (with positions), q' = {d['qp_semi']:.2f} +/- {d['sqp_stat']:.2f} / {d['sqp_semi']:.2f}; "
              f"residual RMS global/two-stage (C): " + " ".join(f"{a:.3f}/{b:.3f}" for a, b in zip(res_rms, d["rms"])))
        rows.append({"period_s": P, "q_global": f"{qg:.3f}", "sigma_q_global": f"{s_corr[0]:.3f}",
                     "sigma_q_global_formal": f"{s_formal[0]:.3f}", "qprime_global": f"{qpg:.3f}",
                     "sigma_qprime_global": f"{s_corr[1]:.3f}", "sigma_qprime_global_formal": f"{s_formal[1]:.3f}",
                     "chi2_per_dof": f"{c2 / dof:.3f}", "lag1_autocorr": f"{rho:.3f}",
                     "q_two_stage": f"{d['q_semi']:.3f}", "sigma_q_two_stage_stat": f"{d['sq_stat']:.3f}",
                     "sigma_q_two_stage_total": f"{d['sq_semi']:.3f}",
                     "qprime_two_stage": f"{d['qp_semi']:.3f}", "sigma_qprime_two_stage_stat": f"{d['sqp_stat']:.3f}",
                     "sigma_qprime_two_stage_total": f"{d['sqp_semi']:.3f}",
                     "resid_rms_global_C": " ".join(f"{v:.3f}" for v in res_rms),
                     "resid_rms_two_stage_C": " ".join(f"{v:.3f}" for v in d["rms"])})
    with open(DATA_DIR / "global_fit_mod8.csv", "w", newline="") as f:
        wtr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wtr.writeheader()
        wtr.writerows(rows)


def kappa_nu_draws(x, lnB, s_lnB, ph, s_ph, w, n, x_draws=None):
    """(kappa, nu) draws from refitting perturbed amplitudes/phases (and positions if x_draws given)."""
    out = np.empty((2, n))
    for j in range(n):
        xd = x if x_draws is None else x_draws[j]
        qa = -np.polyfit(xd, lnB + RNG.normal(0, s_lnB), 1, w=1 / s_lnB)[0]
        qb = -np.polyfit(xd, ph + RNG.normal(0, s_ph), 1, w=1 / s_ph)[0]
        kap = w / (2 * qa * qb)
        out[:, j] = kap, kap * (qa**2 - qb**2)
    return out


def combine_kappa_nu(plot):
    """Combine per-period (kappa, nu) with statistical covariances (GLS); compatibility from the
    same covariances; position systematic from draws that share one set of position errors across periods."""
    Ps = sorted(plot)

    def gls(sel):
        Wi = {P: np.linalg.inv(plot[P]["cov_stat"]) for P in sel}
        cov = np.linalg.inv(sum(Wi.values()))
        mean = cov @ sum(Wi[P] @ plot[P]["kn"] for P in sel)
        chi = {P: float((plot[P]["kn"] - mean) @ Wi[P] @ (plot[P]["kn"] - mean)) for P in sel}
        return mean, cov, chi, Wi

    mean, cov_st, chi, Wi = gls(Ps)
    tot, dof = sum(chi.values()), 2 * len(Ps) - 2
    p_val = float(np.exp(-tot / 2) * sum((tot / 2) ** k / np.prod(range(1, k + 1)) for k in range(dof // 2)))

    # Shared-position systematic: same x draw for every period, data noise independent.
    n = 4000
    xd = X_M + RNG.normal(0, SIGMA_X_M, (n, 5))
    per = {P: kappa_nu_draws(X_M, plot[P]["lnB"], plot[P]["s_lnB"], plot[P]["phs"], plot[P]["s_ph"],
                             plot[P]["w"], n, xd) for P in Ps}
    comb = np.array([cov_st @ sum(Wi[P] @ per[P][:, j] for P in Ps) for j in range(n)])
    cov_tot = np.cov(comb.T)
    s_st, s_tot = np.sqrt(np.diag(cov_st)), np.sqrt(np.diag(cov_tot))
    print("\n=== Shared (kappa, nu): GLS mean of the five periods (statistical covariances)")
    print(f"  kappa = {mean[0] * 1e6:.2f} +/- {s_st[0] * 1e6:.2f} (stat) -> {s_tot[0] * 1e6:.2f} (with shared positions) mm^2/s")
    print(f"  nu    = {mean[1] * 1e3:.3f} +/- {s_st[1] * 1e3:.3f} (stat) -> {s_tot[1] * 1e3:.3f} (with shared positions) 1/ks")
    print(f"  corr(total) = {cov_tot[0, 1] / (s_tot[0] * s_tot[1]):+.2f}; compatibility chi2 = {tot:.2f}/{dof}, p = {p_val:.2f}")
    print(f"  unweighted spread: kappa {np.std([plot[P]['kn'][0] for P in Ps], ddof=1) * 1e6:.2f} mm^2/s, "
          f"nu {np.std([plot[P]['kn'][1] for P in Ps], ddof=1) * 1e3:.3f} 1/ks")
    rows = []
    for P in Ps:
        k, nu = plot[P]["kn"]
        sk, sn = np.sqrt(np.diag(plot[P]["cov_stat"]))
        m_o, c_o, _, _ = gls([p for p in Ps if p != P])
        d = plot[P]["kn"] - m_o
        chi_loo = float(d @ np.linalg.inv(plot[P]["cov_stat"] + c_o) @ d)
        p_loo = float(np.exp(-chi_loo / 2))  # chi2 with 2 dof
        pk, pn = (k - mean[0]) / sk, (nu - mean[1]) / sn
        print(f"  {P} s: kappa {k * 1e6:.2f} +/- {sk * 1e6:.2f}, nu {nu * 1e3:.3f} +/- {sn * 1e3:.3f} (stat); "
              f"pulls {pk:+.2f}, {pn:+.2f}; 2-D chi2 vs shared {chi[P]:.2f}; vs the other four {chi_loo:.2f} (p = {p_loo:.2f})")
        rows.append({"period_s": P, "kappa_mm2_per_s": f"{k * 1e6:.2f}", "sigma_kappa_stat": f"{sk * 1e6:.2f}",
                     "nu_per_ks": f"{nu * 1e3:.3f}", "sigma_nu_stat": f"{sn * 1e3:.3f}",
                     "corr_stat": f"{plot[P]['cov_stat'][0, 1] / (sk * sn):+.3f}",
                     "pull_kappa": f"{pk:+.2f}", "pull_nu": f"{pn:+.2f}", "chi2_2d_vs_shared": f"{chi[P]:.2f}",
                     "chi2_vs_other_four": f"{chi_loo:.2f}", "p_vs_other_four": f"{p_loo:.3f}"})
    rows.append({"period_s": "shared", "kappa_mm2_per_s": f"{mean[0] * 1e6:.2f}",
                 "sigma_kappa_stat": f"{s_st[0] * 1e6:.2f} (total {s_tot[0] * 1e6:.2f})",
                 "nu_per_ks": f"{mean[1] * 1e3:.3f}", "sigma_nu_stat": f"{s_st[1] * 1e3:.3f} (total {s_tot[1] * 1e3:.3f})",
                 "corr_stat": f"{cov_tot[0, 1] / (s_tot[0] * s_tot[1]):+.3f} (total)", "pull_kappa": "", "pull_nu": "",
                 "chi2_2d_vs_shared": f"{tot:.2f}/{dof}", "chi2_vs_other_four": "", "p_vs_other_four": f"{p_val:.3f} (all)"})
    with open(DATA_DIR / "kappa_nu_mod8.csv", "w", newline="") as f:
        wtr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wtr.writeheader()
        wtr.writerows(rows)
    return mean, cov_tot


def model_lengths(tau, kappa, nu):
    """1/m, 1/q, 1/q' for q + i q' = sqrt((nu + i w)/kappa), principal root (Re > 0)."""
    w = 2 * np.pi / tau
    k = np.sqrt((nu + 1j * w) / kappa)
    k = np.where(k.real < 0, -k, k)
    return 1 / np.sqrt(nu / kappa) * np.ones_like(tau), 1 / k.real, 1 / k.imag


def make_model_plot(plot, ref, cov_ref):
    Ps = np.array(sorted(plot))
    tau = np.linspace(100, 500, 401)
    inv_m, inv_q, inv_qp = model_lengths(tau, *ref)
    draws = RNG.multivariate_normal(ref, cov_ref, 4000)
    draws = draws[(draws[:, 0] > 0) & (draws[:, 1] > 0)]
    curves = np.array([model_lengths(tau, k, n) for k, n in draws])  # (draws, 3, tau)
    lo, hi = np.percentile(curves, [16, 84], axis=0)

    fig, ax = plt.subplots(figsize=(10.5, 7))
    style(ax)
    ax.axhline(L_M, color=INK2, lw=1.5, ls=":")
    ax.text(500, L_M + 0.004, f"analysis length L = {L_M} m", color=INK2, fontsize=10.5, va="bottom", ha="right")
    series = [("1/m", C_M, "o", inv_m, lambda d: (1 / d["m"], d["sm"] / d["m"] ** 2), -5),
              ("1/q", C_Q, "s", inv_q, lambda d: (1 / d["q"], d["sq"] / d["q"] ** 2), 0),
              ("1/q′", C_QP, "^", inv_qp, lambda d: (1 / d["qp"], d["sqp"] / d["qp"] ** 2), 5)]
    for j, (name, col, mk, curve, f, dx) in enumerate(series):
        ax.fill_between(tau, lo[j], hi[j], color=col, alpha=0.18, lw=0)
        ax.plot(tau, curve, color=col, lw=2)
        for P in Ps:
            v, s = f(plot[P])
            old = plot[P]["day"] == "20261123_104339"
            ax.errorbar(P + dx, v, yerr=s, fmt=mk, ms=8, color=col, mfc="white" if old else col,
                        mec=col, mew=2, elinewidth=2, capsize=3, zorder=3)
    ax.text(500, inv_m[-1] + 0.006, "model 1/m = √(κ/ν)", color=INK, fontsize=10.5, ha="right", va="bottom")
    ax.text(500, inv_qp[-1] + 0.005, "model 1/q′", color=INK, fontsize=10.5, ha="right", va="bottom")
    ax.text(500, inv_q[-1] - 0.005, "model 1/q", color=INK, fontsize=10.5, ha="right", va="top")
    for name, col, mk, *_ in series:
        src = "mean profile, μ/L" if name == "1/m" else ("amplitude fit" if name == "1/q" else "phase fit")
        ax.plot([], [], marker=mk, color=col, ms=8, lw=2, label=f"{name}: curve + measured ({src})")
    ax.plot([], [], "o", mfc="white", mec=INK2, mew=2, ms=8, label="open markers: 2026-11-23 run (100, 200 s)")
    ax.fill_between([], [], [], color=INK2, alpha=0.18, label="band: ±1σ from (κ, ν) covariance")
    ax.set_xticks([100, 200, 300, 400, 500])
    ax.set_xlim(85, 515)
    ax.set_ylim(0, 0.37)
    ax.set_xlabel("Forcing period τ (s)", color=INK, fontsize=12)
    ax.set_ylabel("Characteristic length (m)", color=INK, fontsize=12)
    ax.set_title(f"Shared κ = {ref[0] * 1e6:.1f} ± {np.sqrt(cov_ref[0, 0]) * 1e6:.1f} mm²/s, "
                 f"ν = {ref[1] * 1e3:.2f} ± {np.sqrt(cov_ref[1, 1]) * 1e3:.2f} ks⁻¹ (from q, q′ at all five periods)",
                 color=INK, fontsize=12.5, loc="left")
    ax.legend(frameon=False, fontsize=10, loc="upper left")
    fig.tight_layout()
    fig.savefig(DATA_DIR / "lengths_model_mod8.png", dpi=150)
    plt.close(fig)


INK, INK2, GRID = "#1f1f1f", "#5c5c5c", "#e6e6e6"
C_M, C_Q, C_QP = "#257de0", "#f47230", "#00b894"
RAMP = ["#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]  # ordinal: period


def style(ax):
    ax.grid(True, color=GRID, lw=1)
    ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color(INK2)
    ax.tick_params(colors=INK2, labelsize=11)


def make_length_plot(plot):
    Ps = np.array(sorted(plot))
    fig, ax = plt.subplots(figsize=(10, 6.5))
    style(ax)
    ax.axhspan(1 / (M7_M + M7_SIGMA_M), 1 / (M7_M - M7_SIGMA_M), color="#d9d9d9", lw=0, zorder=0)
    ax.axhline(1 / M7_M, color=INK2, lw=1.5, ls="--", zorder=1)
    ax.text(505, 1 / M7_M, "  Module 7 mean profile\n  1/m = 0.187 ± 0.008 m", va="center", color=INK2, fontsize=10)
    series = [("1/m  (mean profile, μ/L)", C_M, "o", lambda d: (1 / d["m"], d["sm"] / d["m"] ** 2), -6),
              ("1/q  (amplitude decay)", C_Q, "s", lambda d: (1 / d["q"], d["sq"] / d["q"] ** 2), 0),
              ("1/q′ (phase)", C_QP, "^", lambda d: (1 / d["qp"], d["sqp"] / d["qp"] ** 2), 6)]
    for label, col, mk, f, dx in series:
        for P in Ps:
            v, s = f(plot[P])
            old = plot[P]["day"] == "20261123_104339"
            ax.errorbar(P + dx, v, yerr=s, fmt=mk, ms=9, color=col, mfc="white" if old else col,
                        mec=col, mew=2, elinewidth=2, capsize=0, zorder=3)
        ax.plot([], [], mk, color=col, ms=9, label=label)
    ax.plot([], [], "o", mfc="white", mec=INK2, mew=2, ms=9, label="open: 2026-11-23 run (Tb = 16 °C)")
    ax.plot([], [], "o", color=INK2, ms=9, label="filled: 2026-11-29 run (Tb = 10 °C)")
    ax.set_xlabel("Forcing period τ (s)", color=INK, fontsize=12)
    ax.set_ylabel("Characteristic length (m)", color=INK, fontsize=12)
    ax.set_xticks(Ps)
    ax.set_xlim(60, 640)
    ax.set_ylim(0, 0.31)
    ax.set_title("Characteristic lengths vs forcing period (error bars: 1σ)", color=INK, fontsize=14, loc="left")
    ax.legend(frameon=False, fontsize=10.5, loc="upper left")
    fig.tight_layout()
    fig.savefig(DATA_DIR / "lengths_mod8.png", dpi=150)
    plt.close(fig)


def make_spatial_plot(plot):
    Ps = sorted(plot)
    fig, axes = plt.subplots(2, 3, figsize=(17, 9.5), sharex=True, gridspec_kw={"height_ratios": [3, 1.4]})
    xs = np.linspace(0, 0.105, 200)
    for j, P in enumerate(Ps):
        d, col, off = plot[P], RAMP[j], (j - 2) * 0.0012
        lab = f"τ = {P} s"
        ax = axes[0, 0]
        ax.errorbar(X_M + off, d["B"], yerr=d["effA"] * d["B"], fmt="o", color=col, ms=7, elinewidth=1.5,
                    label=f"{lab}: q = {d['q_semi']:.2f} ± {d['sq_semi']:.2f} m⁻¹")
        ax.plot(xs, np.exp(d["bA"][0] + d["bA"][1] * xs), color=col, lw=2)
        ax = axes[0, 1]
        lag = np.degrees(d["ph"][0] - d["ph"])
        ax.errorbar(X_M + off, lag, yerr=np.degrees(d["effP"]), fmt="o", color=col, ms=7, elinewidth=1.5,
                    label=f"{lab}: q′ = {d['qp_semi']:.2f} ± {d['sqp_semi']:.2f} m⁻¹")
        ax.plot(xs, -np.degrees(d["bP"][1] * xs + d["bP"][0] - d["ph"][0]), color=col, lw=2)
        ax = axes[0, 2]
        ax.errorbar(X_M + off, d["a"] - d["t_inf"], yerr=d["effM"], fmt="o", color=col, ms=7, elinewidth=1.5,
                    label=f"{lab}: mL = {d['mu']:.2f} ± {d['smu']:.2f}, m = {d['m']:.2f} ± {d['sm']:.2f} m⁻¹"
                          + (" (drifted)" if P == 500 else ""))
        ax.plot(xs, d["th0"] * cosh_profile(xs / L_M, d["mu"]), color=col, lw=2)
        for k, (r, s) in enumerate(((d["resA"], d["effA"]), (d["resP"], d["effP"]), (d["resM"], d["effM"]))):
            axes[1, k].plot(X_M + off, r / s, "o", color=col, ms=7)
    axes[0, 0].set_yscale("log")
    axes[0, 0].yaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter("%g"))
    axes[0, 0].yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    axes[0, 0].set_yticks([0.3, 0.5, 1, 2, 3, 5])
    axes[0, 0].set_ylabel("Fundamental amplitude B (°C)", fontsize=12)
    axes[0, 0].set_title("Amplitude: ln B = ln B₀ − q x", fontsize=13, loc="left")
    axes[0, 1].set_ylabel("Phase lag behind T1, φ₁ − φ (deg)", fontsize=12)
    axes[0, 1].set_title("Phase: φ = φ₀ − q′ x", fontsize=13, loc="left")
    axes[0, 2].set_ylabel("Mean excess a − T∞ (°C)", fontsize=12)
    axes[0, 2].set_title("Mean: insulated-tip cosh fit, m = μ/L", fontsize=13, loc="left")
    for ax in axes[1]:
        ax.axhline(0, color=INK2, lw=1)
        ax.set_ylabel("Residual / σ_eff", fontsize=12)
        ax.set_xlabel("Position x from T1 (m)", fontsize=12)
    for ax in axes.flat:
        style(ax)
    for ax in axes[0]:
        ax.legend(frameon=False, fontsize=9.5, loc="lower left" if ax is not axes[0, 1] else "upper left")
    axes[0, 1].set_ylabel("Unwrapped phase lag behind T1, φ₁ − φ (deg)", fontsize=12)
    fig.suptitle("Spatial fits, all five periods (error bars σ_eff include ±3 mm positions; residual rows "
                 "normalized by σ_eff). Mean fits: T∞ = 23.79 °C (11/23) / 21.12 °C (11/29), L = 0.283 m",
                 fontsize=12, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(DATA_DIR / "lengths_spatial_fits_mod8.png", dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    main()
