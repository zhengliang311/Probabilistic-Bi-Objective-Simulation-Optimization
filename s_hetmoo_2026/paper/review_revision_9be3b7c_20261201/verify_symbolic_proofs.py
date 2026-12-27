"""Companion symbolic (SymPy) and finite-instance numerical checks for OR-v11 EC Appendix B.

Scope statement (explicitly separating check types):
  1. `symbolic_scalar_identities`: Exact SymPy symbolic checks of:
     (a) scalar rank-one UK reduction (Prop 3(ii)),
     (b) 2-point weighted within-design sum-of-squares calibration identity (Prop 2(i)),
     (c) linear blend variance gap factorization (Prop 4(ii)),
     (d) working precision-combination contraction identity (Prop 3(iii)),
     (e) 2D hypervolume perturbation identity (Thm 2),
     (f) ARD Matern-5/2 log-lengthscale closed-form derivative with a continuous zero-distance extension,
     (g) exact trigamma closed forms at z in {1/2, 1}, recurrence at z = 3/2, and phi(2)/phi(3)=2.
  2. `random_spd_ard_uk_checks`: Numerical verification across 25 random 8x8 ARD Matern-5/2
     kernel + trend systems comparing exact direct deletion / refit against full-UK LOO
     and rank-one formulas (Prop 3(i)-(ii)).
  3. `finite_r0_cumulant_table`: Finite evaluation of phi(r) = r * psi_1((r-1)/2) for
     r in {2..10} and constrained integer-budget example (m_min=16, B_pe=55) (Prop 1).
  4. `finite_binomial_screen_checks`: Numerical verification of exact E*(n), binary KL
     Chernoff upper bound, and zero-exceedance exponential bound (Prop 4(iii)).
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import sympy as sp
from scipy.special import digamma, polygamma
from scipy.stats import binom


def check_symbolic_scalar_identities() -> dict:
    # 1. Scalar UK rank-one variance reduction identity (Prop 3(ii))
    d_old, delta, q = sp.symbols("d_old delta q", real=True)
    d_new = d_old + delta
    q_new = q / (1 + delta * q)
    v_old = d_old - d_old**2 * q
    v_new = d_new - d_new**2 * q_new
    r1_res = sp.simplify((v_old - v_new) - (-delta * (1 - d_old * q) ** 2 / (1 + delta * q)))
    assert r1_res == 0

    # 2. 2-point Total-SSE log-shift conservation (Prop 2(i))
    s_obs, nu1, nu2, e1, e2 = sp.symbols("s_obs nu1 nu2 e1 e2", positive=True)
    delta_c = sp.log(s_obs / (nu1 * sp.exp(e1) + nu2 * sp.exp(e2)))
    sse_res = sp.simplify(nu1 * sp.exp(e1 + delta_c) + nu2 * sp.exp(e2 + delta_c) - s_obs)
    assert sse_res == 0

    # 3. Linear blend variance gap factorization (Prop 4(ii))
    w, v1, v2, cov = sp.symbols("w v1 v2 cov", real=True)
    gap_res = sp.simplify(
        ((1 - w) * v1 + w * v2)
        - ((1 - w) ** 2 * v1 + w**2 * v2 + 2 * w * (1 - w) * cov)
        - w * (1 - w) * (v1 + v2 - 2 * cov)
    )
    assert gap_res == 0

    # 4. Working precision-combination contraction identity (Prop 3(iii))
    vs, ve = sp.symbols("vs ve", positive=True)
    comb_res = sp.simplify(1 / (1 / vs + 1 / ve) - (vs * ve) / (vs + ve))
    comb_gap_vs = sp.simplify(vs - (vs * ve) / (vs + ve) - vs**2 / (vs + ve))
    comb_gap_ve = sp.simplify(ve - (vs * ve) / (vs + ve) - ve**2 / (vs + ve))
    assert comb_res == 0 and comb_gap_vs == 0 and comb_gap_ve == 0

    # 5. 2D Hypervolume perturbation algebraic identity (Thm 2)
    W1, W2, eps1, eps2 = sp.symbols("W1 W2 eps1 eps2", nonnegative=True)
    hv_res = sp.simplify((W1 * W2 - (W1 - eps1) * (W2 - eps2)) - (W2 * eps1 + W1 * eps2 - eps1 * eps2))
    assert hv_res == 0

    # 6. ARD Matern-5/2 derivative singularity cancellation wrt log(ell_j)
    # u = sum_m Delta_m^2 / exp(2 * log_ell_m) = Delta_j^2 * exp(-2 * t_j) + u_rest
    t_j, d2_j, u_rest = sp.symbols("t_j d2_j u_rest", positive=True)
    u = d2_j * sp.exp(-2 * t_j) + u_rest
    s = sp.sqrt(5) * sp.sqrt(u)
    k_mat52 = (1 + s + s**2 / 3) * sp.exp(-s)
    dk_dtj = sp.simplify(sp.diff(k_mat52, t_j))
    expected_dk_dtj = sp.Rational(5, 3) * (1 + s) * sp.exp(-s) * d2_j * sp.exp(-2 * t_j)
    ard_grad_res = sp.simplify(dk_dtj - expected_dk_dtj)
    assert ard_grad_res == 0

    # 7. Exact symbolic trigamma values at 1/2, 1 and recurrence at 3/2 (50-digit mpmath check)
    assert sp.simplify(sp.polygamma(1, sp.Rational(1, 2)) - sp.pi**2 / 2) == 0
    assert sp.simplify(sp.polygamma(1, 1) - sp.pi**2 / 6) == 0
    assert sp.simplify((sp.polygamma(1, sp.Rational(1, 2)) - 1 / sp.Rational(1, 2) ** 2) - (sp.pi**2 / 2 - 4)) == 0
    assert abs(complex(sp.N(sp.polygamma(1, sp.Rational(3, 2)) - (sp.pi**2 / 2 - 4), 50))) < 1e-45
    assert sp.simplify((2 * sp.pi**2 / 2) / (3 * sp.pi**2 / 6) - 2) == 0

    return {
        "uk_rank1_scalar_residual": str(r1_res),
        "total_sse_2pt_residual": str(sse_res),
        "linear_blend_gap_factorization_residual": str(gap_res),
        "working_precision_identity_residual": str(comb_res),
        "hv_2d_perturbation_identity_residual": str(hv_res),
        "ard_matern52_singularity_free_grad_residual": str(ard_grad_res),
        "phi_2_over_phi_3_symbolic": 2,
        "trigamma_50digit_check_passed": True,
    }


def _ard_matern52(Z: np.ndarray, ls: np.ndarray, sf2: float) -> np.ndarray:
    diff = Z[:, None, :] - Z[None, :, :]
    r2 = np.sum((diff / ls[None, None, :]) ** 2, axis=-1)
    r = np.sqrt(np.maximum(r2, 0.0))
    s = math.sqrt(5.0) * r
    return sf2 * (1.0 + s + (s**2) / 3.0) * np.exp(-s)


def check_random_spd_ard_uk_identities() -> dict:
    rng = np.random.default_rng(20261130)
    max_loo_err = 0.0
    max_r1_err = 0.0
    n_trials = 25
    for _ in range(n_trials):
        m, d_sub, p = 8, 5, 3
        Z = rng.uniform(-1.0, 1.0, size=(m, d_sub))
        ls = rng.uniform(0.25, 6.0, size=d_sub)
        sf2 = float(rng.uniform(0.5, 2.5))
        K_lat = _ard_matern52(Z, ls, sf2) + 1e-6 * np.eye(m)
        H = rng.normal(size=(m, p))
        H[:, 0] = 1.0
        lam = np.diag([1e-6, 1e-3, 1e-3])
        d_vec = rng.uniform(0.05, 0.5, size=m)
        y = rng.normal(size=m)

        def _Q_mat(dv):
            Ky = K_lat + np.diag(dv)
            Kinv = np.linalg.inv(Ky)
            M = H.T @ Kinv @ H + lam
            return Kinv - Kinv @ H @ np.linalg.inv(M) @ H.T @ Kinv

        Q = _Q_mat(d_vec)
        Qy = Q @ y
        for i in range(m):
            keep = [j for j in range(m) if j != i]
            Ky_m = K_lat[np.ix_(keep, keep)] + np.diag(d_vec[keep])
            H_m = H[keep, :]
            y_m = y[keep]
            k_i = K_lat[i, keep]
            h_i = H[i, :]
            Kinv_m = np.linalg.inv(Ky_m)
            M_m = H_m.T @ Kinv_m @ H_m + lam
            beta_m = np.linalg.solve(M_m, H_m.T @ Kinv_m @ y_m)
            mu_loo = float(h_i @ beta_m + k_i @ (Kinv_m @ (y_m - H_m @ beta_m)))
            u_i = h_i - H_m.T @ (Kinv_m @ k_i)
            var_obs_loo = float(
                K_lat[i, i] + d_vec[i] - k_i @ (Kinv_m @ k_i) + u_i @ np.linalg.solve(M_m, u_i)
            )
            max_loo_err = max(
                max_loo_err,
                abs((y[i] - mu_loo) - float(Qy[i] / Q[i, i])),
                abs(var_obs_loo - float(1.0 / Q[i, i])),
            )

        i0 = 2
        delta_val = -0.5 * d_vec[i0]
        d_new_vec = d_vec.copy()
        d_new_vec[i0] += delta_val
        Q_new = _Q_mat(d_new_vec)
        v_old_num = d_vec[i0] - (d_vec[i0] ** 2) * Q[i0, i0]
        v_new_num = d_new_vec[i0] - (d_new_vec[i0] ** 2) * Q_new[i0, i0]
        vr_formula = -delta_val * (1.0 - d_vec[i0] * Q[i0, i0]) ** 2 / (1.0 + delta_val * Q[i0, i0])
        max_r1_err = max(max_r1_err, abs((v_old_num - v_new_num) - vr_formula))

    assert max_loo_err < 1e-11
    assert max_r1_err < 1e-12
    return {
        "n_random_8x8_ard_matern52_trials": n_trials,
        "max_loo_matrix_error": max_loo_err,
        "max_rank1_matrix_error": max_r1_err,
    }


def check_finite_r0_cumulant_table() -> dict:
    table = {}
    for r0 in range(2, 11):
        nu = r0 - 1
        table[r0] = {
            "df": nu,
            "bias_exact": float(digamma(0.5 * nu) - np.log(0.5 * nu)),
            "var_log_s2_exact": float(polygamma(1, 0.5 * nu)),
            "phi_r": float(r0 * polygamma(1, 0.5 * nu)),
        }
    phi_seq = [table[r]["phi_r"] for r in range(2, 11)]
    assert all(phi_seq[i] > phi_seq[i + 1] > 2.0 for i in range(len(phi_seq) - 1))
    budget_cap, min_anchors = 55, 16
    feasible_r = [r for r in range(2, 11) if budget_cap // r >= min_anchors]
    assert feasible_r == [2, 3]
    allocation_cases = {
        r: {
            "n_anchors": budget_cap // r,
            "used_evaluations": r * (budget_cap // r),
            "unused_evaluations": budget_cap % r,
            "exact_average_target_variance": table[r]["var_log_s2_exact"] / (budget_cap // r),
            "budget_normalized_efficiency_proxy": table[r]["phi_r"] / budget_cap,
        }
        for r in feasible_r
    }
    best_r = min(feasible_r, key=lambda r: allocation_cases[r]["exact_average_target_variance"])
    assert best_r == 3
    assert all(case["used_evaluations"] == 54 for case in allocation_cases.values())
    assert math.isclose(
        allocation_cases[3]["exact_average_target_variance"]
        / allocation_cases[2]["exact_average_target_variance"],
        0.5,
        rel_tol=1e-12,
    )
    return {
        "note": "Finite evaluation on r in {2..10}; global monotonicity for all integer r >= 2 and limit -> 2 rest on the integral proof in EC Appendix B.",
        "decreasing_on_r_2_to_10": True,
        "constrained_example_m16_N55_optimum": best_r,
        "constrained_example_integer_allocations": allocation_cases,
        "table_r_2_to_10": table,
    }


def _dkl(a: float, b: float) -> float:
    t1 = 0.0 if a <= 0.0 else a * math.log(a / b)
    t2 = 0.0 if a >= 1.0 else (1.0 - a) * math.log((1.0 - a) / (1.0 - b))
    return t1 + t2


def check_finite_binomial_screen_bounds() -> dict:
    alpha = 0.05
    p_screen = 0.30
    kl_cases = []
    for n in (3, 5, 10, 15, 20):
        e_star = max(e for e in range(n + 1) if e == 0 or float(binom.sf(e - 1, n, alpha)) >= p_screen)
        pass_at_alpha = float(binom.cdf(e_star, n, alpha))
        assert pass_at_alpha >= 1.0 - p_screen - 1e-12
        for p1 in (0.15, 0.25, 0.40):
            if p1 > e_star / n:
                exact_pass = float(binom.cdf(e_star, n, p1))
                chernoff_ub = math.exp(-n * _dkl(e_star / n, p1))
                assert exact_pass <= chernoff_ub + 1e-12
                kl_cases.append(
                    {
                        "n": n,
                        "E_star": e_star,
                        "p1": p1,
                        "exact_pass_prob": round(exact_pass, 8),
                        "kl_chernoff_ub": round(chernoff_ub, 8),
                    }
                )

    zero_exc_ok = all(
        (1.0 - p_true) ** n <= math.exp(-n * p_true) + 1e-15
        for n in (2, 4, 8, 12, 20)
        for p_true in (0.10, 0.15, 0.25)
    )
    assert zero_exc_ok
    return {
        "alpha": alpha,
        "p_screen": p_screen,
        "kl_chernoff_cases_checked": len(kl_cases),
        "kl_chernoff_all_verified": True,
        "zero_exceedance_exp_bound_verified": zero_exc_ok,
        "sample_cases": kl_cases[:6],
    }


def main() -> None:
    res = {
        "symbolic_scalar_identities": check_symbolic_scalar_identities(),
        "random_spd_ard_uk_checks": check_random_spd_ard_uk_identities(),
        "finite_r0_cumulant_table": check_finite_r0_cumulant_table(),
        "finite_binomial_screen_checks": check_finite_binomial_screen_bounds(),
    }
    out = Path(__file__).resolve().parent / "SYMBOLIC_PROOF_AUDIT.json"
    out.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
