"""Saved-D128 numerical comparison of blocked and joint elliptical slicing."""

import json
from pathlib import Path
from time import perf_counter

import numpy as np

from .analyze_tan_tail_shape_quantile import _read_arm
from .bayesian_ald_constraint import (
    BayesianALDConstraint, _BETA_MEAN, _BETA_SD, _ETA_MEAN, _ETA_SD,
    _elliptical_slice, _scale_features, _training_log_likelihood,
    initial_g_normalization)
from .features import tan_features
from .fixed_search import write_json
from .run_tan_tail_shape_standardized_fixed_sequences import arm_dir


ROOT = Path(__file__).resolve().parents[1]
SOURCE = arm_dir("RZDT2", 2026092714)
OUTPUT = ROOT / "outputs/tan_bayesian_ald_sampler_compare_20260928/summary.json"
PARTICLES, BURN, THIN, CHAINS = 512, 512, 2, 4


def fit_sampler(x, g, center, scale, *, rng, method, n_particles=PARTICLES,
                burn=BURN, thin=THIN):
    """Use unchanged model and priors, varying only the ESS update block."""
    if method not in {"blocked", "joint"}:
        raise ValueError("method must be blocked or joint")
    phi, psi = tan_features(x), _scale_features(x)
    beta_z, eta_z = np.zeros(11), np.zeros(6)
    evaluations = 0

    def likelihood(bz, ez):
        nonlocal evaluations
        evaluations += 1
        return _training_log_likelihood(
            phi, psi, g, center, scale,
            _BETA_MEAN + _BETA_SD * bz, _ETA_MEAN + _ETA_SD * ez)

    loglike = likelihood(beta_z, eta_z)
    if not np.isfinite(loglike):
        raise FloatingPointError("initial likelihood is nonfinite")
    betas = np.empty((n_particles, 11))
    etas = np.empty((n_particles, 6))
    saved = 0
    started = perf_counter()
    for sweep in range(burn + thin * n_particles):
        if method == "blocked":
            beta_z, loglike = _elliptical_slice(
                beta_z, loglike, lambda z: likelihood(z, eta_z), rng)
            eta_z, loglike = _elliptical_slice(
                eta_z, loglike, lambda z: likelihood(beta_z, z), rng)
        else:
            state, loglike = _elliptical_slice(
                np.r_[beta_z, eta_z], loglike,
                lambda z: likelihood(z[:11], z[11:]), rng)
            beta_z, eta_z = state[:11], state[11:]
        if sweep >= burn and (sweep - burn + 1) % thin == 0:
            betas[saved] = _BETA_MEAN + _BETA_SD * beta_z
            etas[saved] = _ETA_MEAN + _ETA_SD * eta_z
            saved += 1
    elapsed = perf_counter() - started
    posterior = BayesianALDConstraint(
        betas, etas, np.full(n_particles, 1. / n_particles),
        float(center), float(scale), len(g))
    return posterior, {"seconds": elapsed, "likelihood_evaluations": evaluations}


def _rough_autocorrelation_diagnostics(values):
    """Positive-sequence truncation is descriptive, not a convergence proof."""
    values = np.asarray(values, dtype=float)
    centered = values - np.mean(values)
    variance_sum = float(centered @ centered)
    if variance_sum == 0.:
        return {"lag1": None, "rough_effective_draws": None}
    correlations = []
    for lag in range(1, len(values) // 2):
        rho = float(centered[:-lag] @ centered[lag:] / variance_sum)
        if rho <= 0.:
            break
        correlations.append(rho)
    tau = 1. + 2. * sum(correlations)
    lag1 = float(centered[:-1] @ centered[1:] / variance_sum)
    return {"lag1": lag1, "rough_effective_draws": float(len(values) / tau)}


def _split_rhat(chains):
    """Basic split-chain variance ratio for each of three fixed candidates."""
    chains = np.asarray(chains, dtype=float)
    half = chains.shape[1] // 2
    split = np.concatenate((chains[:, :half], chains[:, half:2 * half]), axis=0)
    within = np.mean(np.var(split, axis=1, ddof=1), axis=0)
    between = half * np.var(np.mean(split, axis=1), axis=0, ddof=1)
    variance = ((half - 1.) / half) * within + between / half
    return (np.sqrt(variance / within)).tolist()


def _chain_details(posterior, candidate_x, timing):
    paths = posterior.joint_paths(candidate_x)
    details = {"seconds": timing["seconds"],
               "likelihood_evaluations": timing["likelihood_evaluations"],
               "mean_quantile_95": paths["quantile_95"].mean(axis=0).tolist(),
               "mean_ald_scale": paths["ald_scale"].mean(axis=0).tolist(),
               "mean_event_probability": paths["event_probability"].mean(axis=0).tolist(),
               "posterior_feasibility_probability":
                   (paths["quantile_95"] <= 0.).mean(axis=0).tolist(),
               "q129_quarter_means":
                   [float(np.mean(block)) for block in
                    np.split(paths["quantile_95"][:, 0], 4)],
               "q129_chain_diagnostic":
                   _rough_autocorrelation_diagnostics(paths["quantile_95"][:, 0]),
               "p129_chain_diagnostic":
                   _rough_autocorrelation_diagnostics(paths["event_probability"][:, 0])}
    return details, paths


def run(source=SOURCE, *, particles=PARTICLES, burn=BURN, thin=THIN,
        chains=CHAINS):
    benchmark, _, rows = _read_arm(source, standardized=True)
    domain = benchmark.domain
    x = np.asarray([domain.normalize(row[0]) for row in rows[:128]])
    g = np.asarray([row[1] for row in rows[:128]])
    center, scale = initial_g_normalization(g)
    candidate_designs = [rows[index][0] for index in (128, 129, 130)]
    candidate_x = np.asarray([domain.normalize(design) for design in candidate_designs])

    modes = {}
    for method, seed_offset in (("blocked", 10), ("joint", 20)):
        details, q_chains, p_chains = [], [], []
        for chain in range(1, chains + 1):
            rng = np.random.default_rng(np.random.SeedSequence(
                [20260928, 2, 2026092714, seed_offset + chain]))
            posterior, timing = fit_sampler(
                x, g, center, scale, rng=rng, method=method,
                n_particles=particles, burn=burn, thin=thin)
            chain_detail, paths = _chain_details(posterior, candidate_x, timing)
            details.append(chain_detail)
            q_chains.append(paths["quantile_95"])
            p_chains.append(paths["event_probability"])
        q_means = np.asarray([row["mean_quantile_95"] for row in details])
        p_means = np.asarray([row["mean_event_probability"] for row in details])
        modes[method] = {
            "chains": details,
            "q95_chain_mean_range": np.ptp(q_means, axis=0).tolist(),
            "event_risk_chain_mean_range": np.ptp(p_means, axis=0).tolist(),
            "q95_split_rhat": _split_rhat(q_chains),
            "event_risk_split_rhat": _split_rhat(p_chains),
            "total_seconds": float(sum(row["seconds"] for row in details)),
            "total_likelihood_evaluations":
                int(sum(row["likelihood_evaluations"] for row in details)),
        }
    return {
        "purpose": "saved-response posterior sampler diagnosis; no predictive confirmation",
        "source": str(source), "training_calls": 128, "new_physical_responses": 0,
        "candidate_designs": [list(design) for design in candidate_designs],
        "response_normalization": {"center": center, "scale": scale},
        "per_chain": {"particles": particles, "burn": burn, "thin": thin},
        "independent_chains_per_method": chains,
        "modes": modes,
        "note": "same fixed ALD likelihood and priors; MCMC accuracy and model adequacy separate",
    }


def main():
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    result = run()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    write_json(OUTPUT, result)
    print(json.dumps({
        "output": str(OUTPUT),
        "new_physical_responses": 0,
        "q129_chain_mean_range": {
            key: value["q95_chain_mean_range"][0] for key, value in result["modes"].items()},
        "q129_split_rhat": {
            key: value["q95_split_rhat"][0] for key, value in result["modes"].items()},
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
