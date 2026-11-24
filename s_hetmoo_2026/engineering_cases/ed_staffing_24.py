"""
Candidate Secondary Operations Research Engineering Case Study:
24-Hour Cyclic Emergency Department Multi-Server Queueing Simulation (ED-Staff-24).

Classic OR service-operations domain (non-stationary M_t / G / s_t queue with random
daily arrival surge factor):
  - Decision vector x in {2, 3, ..., 12}^24 : discrete staffing level in each hour h = 0..23
    (|X| = 11^24 ~ 9.8e24, ordered cyclic 24-hour profile -> natural spectral/DCT prior!).
  - Stochasticity:
      (1) Random daily surge multiplier xi_day ~ LogNormal(mean=1.0, sigma_log=0.16)
      (2) Non-homogeneous Poisson patient arrivals with diurnal rate lambda(h) * xi_day
      (3) LogNormal service durations (mean ~ 22 min, right-skewed clinical care times)
  - Bi-objective minimization:
      f1(x) = normalized total daily staffing cost (hourly wage + night premium + ramp cost)
      f2(x) = expected mean patient waiting time (hours)
  - Chance constraint (clinical safety SLA):
      Pr(daily 90th-percentile waiting time <= tau_wait) >= 0.95
    Naturally exhibits extreme congestion-induced heteroscedasticity & right-skewed tails
    when staffing dips near the diurnal arrival surge!
"""

from __future__ import annotations

import heapq
from dataclasses import dataclass
from typing import Tuple

import numpy as np

from benchmarks.synthetic_suite import HetDiscreteMOOProblem


# Realistic diurnal ED arrival profile (patients/hour across 24 hours: overnight lull -> afternoon peak)
_DIURNAL_BASE_RATE = np.array([
    9.0, 7.5, 6.5, 6.0, 6.0, 7.0,
    9.5, 13.5, 18.0, 22.0, 25.0, 26.5,
    27.0, 26.0, 25.5, 26.5, 28.0, 29.0,
    27.5, 24.5, 21.0, 17.5, 14.0, 11.5,
], dtype=float)

# Hourly staffing cost weight (night shift differential 00:00-06:00 and 22:00-24:00)
_HOURLY_WAGE = np.array([
    1.25, 1.25, 1.25, 1.25, 1.25, 1.25,
    1.00, 1.00, 1.00, 1.00, 1.00, 1.00,
    1.00, 1.00, 1.00, 1.00, 1.00, 1.00,
    1.05, 1.10, 1.15, 1.15, 1.25, 1.25,
], dtype=float)


def fcfs_service_starts(staffing: np.ndarray, arrivals: np.ndarray,
                        durations: np.ndarray) -> np.ndarray:
    """FCFS starts for ordered arrivals and cyclic hourly capacity.

    The clock never moves backwards. At a shift decrease, ongoing services finish
    normally; no new service starts until occupancy is below the new capacity.
    Processing arrivals in order represents the FCFS queue without reordering it.
    """
    busy_ends: list[float] = []
    starts = np.empty(len(arrivals), dtype=float)
    clock = float(arrivals[0]) if len(arrivals) else 0.0
    for i, (arrival, duration) in enumerate(zip(arrivals, durations)):
        clock = max(clock, float(arrival))
        while True:
            while busy_ends and busy_ends[0] <= clock:
                heapq.heappop(busy_ends)
            capacity = int(staffing[int(np.floor(clock)) % 24])
            if len(busy_ends) < capacity:
                break
            clock = min(busy_ends[0], float(np.floor(clock) + 1.0))
        starts[i] = clock
        heapq.heappush(busy_ends, clock + float(duration))
    return starts


def simulate_ed_day(
    staffing: np.ndarray,
    rng: np.random.Generator,
    mean_service_hr: float = 0.36,
    service_cv: float = 0.65,
    surge_log_std: float = 0.16,
) -> Tuple[float, float, float]:
    """Run one 24-hour discrete-event simulation of the non-stationary M_t/G/s_t ED queue.

    Uses a finite 4-hour warm-up (hours 20..23 of prior day), then tracks
    the exact fixed 24-hour arrival cohort (no selection bias: all arrivals during [0, 24)
    are served to completion!).

    Returns (norm_cost, mean_wait_hr, p90_wait_hr).
    """
    s = np.asarray(staffing, dtype=int)
    # Daily random arrival volume shock (causes strong congestion-regime heteroscedasticity)
    surge = float(rng.lognormal(mean=-0.5 * surge_log_std ** 2, sigma=surge_log_std))

    # Generate non-homogeneous Poisson arrivals: 4h warmup [-4, 0) + 24h main cohort [0, 24)
    arr_times = []
    for h_ext in range(-4, 24):
        h_mod = h_ext % 24
        rate = _DIURNAL_BASE_RATE[h_mod] * surge
        n_arr = int(rng.poisson(rate))
        if n_arr > 0:
            t_in_hr = rng.uniform(0.0, 1.0, size=n_arr) + float(h_ext)
            arr_times.append(t_in_hr)
    if arr_times:
        arr = np.sort(np.concatenate(arr_times))
    else:
        arr = np.empty(0, dtype=float)

    # Log-normal service times with mean `mean_service_hr` and CV `service_cv`
    sig_s = float(np.sqrt(np.log(1.0 + service_cv ** 2)))
    mu_s = float(np.log(mean_service_hr) - 0.5 * sig_s ** 2)
    serv = rng.lognormal(mean=mu_s, sigma=sig_s, size=len(arr))

    starts = fcfs_service_starts(s, arr, serv)
    waits = (starts - arr)[arr >= 0.0]
    if not len(waits):
        waits = np.zeros(1)
    mean_wait = float(np.mean(waits))
    p90_wait = float(np.quantile(waits, 0.90))

    # Deterministic staffing cost + mild shift-changeover penalty (encourages smooth shifts)
    wage_cost = float(np.dot(s, _HOURLY_WAGE))
    ramp_cost = 0.15 * float(np.sum(np.abs(np.diff(np.append(s, s[0])))))
    norm_cost = (wage_cost + ramp_cost) / 220.0  # ~0.4 to 1.4 scale
    return norm_cost, mean_wait, p90_wait


class EDStaffing24Problem(HetDiscreteMOOProblem):
    """S-HetMOO-compatible 24-hour Emergency Department DES problem.

    Hourly integer staffing x_h in {4, ..., 14}^24 (11 levels/hour, |X| = 11^24 ~ 9.8e24),
    sized so peak capacity (14 servers) covers the 95th-percentile afternoon surge offered
    load (~13.4 erlangs) while overnight trough (2.2 erlangs) rewards lean staffing (4 servers).
    Uses the strictly monotone log-delay constraint representation
        Y_3(x, xi) = log(p90_wait_hr(x, xi) + 0.05) <= log(tau_p90_wait_hr + 0.05),
    which preserves the exact physical daily SLA event {p90_wait_hr <= tau_p90_wait_hr}
    identically for every design and scenario across all compared methods.
    """

    def __init__(self, tau_p90_wait_hr: float = 0.75, alpha: float = 0.05, wait_log_shift: float = 0.05):
        self.tau_p90_wait_hr = float(tau_p90_wait_hr)
        self.wait_log_shift = float(wait_log_shift)
        super().__init__(
            name="ED-Staff-24",
            dim=24,
            x_lower=np.full(24, 4, dtype=int),
            x_upper=np.full(24, 14, dtype=int),
            tau_e=float(np.log(self.tau_p90_wait_hr + self.wait_log_shift)),
            alpha=float(alpha),
            domain_type="profile",
            constraint_noise_dist="empirical_des",
            hv_ref=(1.55, 1.50),
            description=(
                "24-hour cyclic M_t/G/s_t Emergency Department staffing DES: "
                "min (staffing_cost, E[mean_wait]) s.t. Pr(p90_wait <= 0.75h) >= 0.95."
            ),
        )

    def simulate(self, x_int: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        x = np.asarray(x_int, dtype=int)
        if x.ndim == 1:
            c, mw, p90 = simulate_ed_day(x, rng)
            return np.array([c, mw, float(np.log(max(p90, 0.0) + self.wait_log_shift))], dtype=float)
        rows = [simulate_ed_day(row, rng) for row in x]
        return np.array(
            [[c, mw, float(np.log(max(p90, 0.0) + self.wait_log_shift))] for c, mw, p90 in rows],
            dtype=float,
        )

    def evaluate_oos(
        self, X_int: np.ndarray, n_oos: int = 1000, seed: int = 77777
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Independent paired CRN OOS validation returning (mean_f12, viol_prob, p95_g3_hr)."""
        X = np.atleast_2d(np.asarray(X_int, dtype=int))
        f12 = np.zeros((len(X), 2), dtype=float)
        viol = np.zeros(len(X), dtype=float)
        q95 = np.zeros(len(X), dtype=float)
        for i, row in enumerate(X):
            # Exact per-design paired CRN across all candidate schedules and methods
            rng = np.random.default_rng(seed)
            ys = np.array([simulate_ed_day(row, rng) for _ in range(n_oos)], dtype=float)
            f12[i] = np.mean(ys[:, :2], axis=0)
            viol[i] = float(np.mean(ys[:, 2] > self.tau_p90_wait_hr))
            q95[i] = float(np.quantile(ys[:, 2], 1.0 - self.alpha))
        return f12, viol, q95


if __name__ == "__main__":
    import time
    prob = EDStaffing24Problem()
    rng = np.random.default_rng(0)
    # Compare 3 realistic shift plans: tight (lean), balanced diurnal, generous
    x_lean = np.clip(np.rint(_DIURNAL_BASE_RATE * 0.36 * 0.95), 2, 12).astype(int)
    x_bal = np.clip(np.rint(_DIURNAL_BASE_RATE * 0.36 * 1.15), 2, 12).astype(int)
    x_gen = np.clip(np.rint(_DIURNAL_BASE_RATE * 0.36 * 1.35), 2, 12).astype(int)
    t0 = time.perf_counter()
    for lbl, x in [("Lean", x_lean), ("Balanced", x_bal), ("Generous", x_gen)]:
        ys = np.array([prob.simulate(x, rng) for _ in range(100)])
        print(
            f"{lbl:10s} | cost={ys[:,0].mean():.3f} | wait={ys[:,1].mean():.3f}±{ys[:,1].std():.3f}h "
            f"| p90={ys[:,2].mean():.3f}±{ys[:,2].std():.3f}h | Pr(p90>0.75)={np.mean(ys[:,2]>0.75):.2f} "
            f"| var_p90={ys[:,2].var():.5f}"
        )
    print(f"300 DES calls completed in {time.perf_counter() - t0:.2f}s")
