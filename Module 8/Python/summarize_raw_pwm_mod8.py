"""Stage 2 summary (S18.3 zero-centered and S18.4 positive-only raw PWM): TEC mean - room,
fundamental amplitude, lag behind the applied PWM, and residual amplitude (max R - min R)/2,
over the longest run of settled cycles (5% amplitude, 2 deg phase, 0.2 C mean on the TEC channel).

Run from the repo root:  python "Module 8/Python/summarize_raw_pwm_mod8.py"
"""

import csv
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fit_lengths_mod8 as FL  # noqa: E402

DATA_DIR = HERE.parents[0] / "data"
# label, stamp, period, segment start, segment end, ua, ub, room (C)
SEGMENTS = [
    ("S18.3 zero-centered", "20261119_102636", 300, None, None, 0, 50, 22.4),
    ("S18.3 zero-centered", "20261119_102636", 200, None, None, 0, 50, 22.4),
    ("S18.3 zero-centered", "20261119_102636", 100, None, None, 0, 50, 22.4),
    ("S18.3 zero-centered", "20261129_171341", 100, 219.7, 1184.1, 0, 50, 21.56),
    ("S18.3 zero-centered", "20261129_171341", 300, 1317.0, 3150.5, 0, 50, 21.56),
    ("S18.4 positive-only", "20261129_180719", 100, 197.6, 1155.4, 34, 20, 21.56),
]


def segments_from_log(stamp, period):
    """(start, end) of the longest RAW_AC SINUSOID segment at this period."""
    log = FL.read_csv(DATA_DIR / f"pi_log_mod8_{stamp}.csv")
    best, cur = None, None
    for r in log:
        on = r["run_segment"] == "SINUSOID" and r["mode"] == "RAW_AC" and float(r["period_s"]) == period
        t = float(r["time_s"])
        if on and cur is None:
            cur = [t, t]
        elif on:
            cur[1] = t
        if (not on or r is log[-1]) and cur is not None:
            if best is None or cur[1] - cur[0] > best[1] - best[0]:
                best = cur
            cur = None
    return best


def main():
    rows = []
    for label, stamp, P, s0, s1, ua, ub, room in SEGMENTS:
        if s0 is None:
            s0, s1 = segments_from_log(stamp, P)
        raw = FL.read_csv(DATA_DIR / f"raw_mod8_{stamp}.csv")
        t = np.array([float(r["time_s"]) for r in raw])
        tec = np.array([float(r["tec_C"]) for r in raw])
        sign = np.where(np.array([int(r["heat_cool"]) for r in raw]) == 1, 1.0, -1.0)
        u = np.array([float(r["pwm"]) for r in raw]) * sign
        w = 2 * np.pi / P
        n = int((s1 - s0) // P)
        cyc = []
        for k in range(n):
            m = (t >= s0 + k * P) & (t < s0 + (k + 1) * P)
            cyc.append(FL.time_fit(t[m], tec[m], w)[0])
        ok = [abs(cyc[k][1] / cyc[k - 1][1] - 1) < 0.05 and abs(np.degrees(FL.wrap(cyc[k][2] - cyc[k - 1][2]))) < 2
              and abs(cyc[k][0] - cyc[k - 1][0]) < 0.2 for k in range(1, n)]
        run, best = 0, (0, None)
        for k, g in enumerate(ok):
            run = run + 1 if g else 0
            if run and run >= best[0]:
                best = (run, k)
        if best[1] is None:  # nothing settled: report the last two cycles, flagged
            c0, c1, settled = max(n - 2, 0), n - 1, 0
        else:
            c1 = best[1] + 1
            c0, settled = c1 - best[0], best[0] + 1
        w0, w1 = s0 + c0 * P, s0 + (c1 + 1) * P
        m = (t >= w0) & (t < w1)
        (cm, A, ph), _, res = FL.time_fit(t[m], tec[m], w)
        (_, Au, phu), _, _ = FL.time_fit(t[m], u[m], w)
        lag = np.degrees(FL.wrap(phu - ph))
        row = {"step": label, "stamp": stamp, "period_s": P, "ua_pwm": ua, "ub_pwm": ub,
               "segment_s": f"{s0:.1f}-{s1:.1f}", "complete_cycles": n, "settled_cycles": settled,
               "window_s": f"{w0:.1f}-{w1:.1f}", "room_C": room, "mean_minus_room_C": f"{cm - room:.2f}",
               "amp_C": f"{A:.2f}", "lag_behind_pwm_deg": f"{lag:.1f}", "resid_amp_C": f"{0.5 * np.ptp(res):.2f}",
               "pwm_fit_amp": f"{Au:.1f}", "pwm_min": f"{u[m].min():.0f}", "pwm_max": f"{u[m].max():.0f}",
               "tec_max_C": f"{tec[m].max():.1f}"}
        rows.append(row)
        print(f"{label} {stamp} {P} s ua={ua} ub={ub}: {n} cycles, settled {settled} ({row['window_s']}); "
              f"mean-room {row['mean_minus_room_C']}, amp {row['amp_C']}, lag {row['lag_behind_pwm_deg']} deg, "
              f"resid amp {row['resid_amp_C']}, PWM {row['pwm_min']}..{row['pwm_max']}, TEC max {row['tec_max_C']}")
    with open(DATA_DIR / "raw_pwm_mod8.csv", "w", newline="") as f:
        wtr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wtr.writeheader()
        wtr.writerows(rows)
    print("Saved raw_pwm_mod8.csv")


if __name__ == "__main__":
    main()
