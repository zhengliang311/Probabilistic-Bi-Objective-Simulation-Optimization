"""Saved-D128 ALD HMC diagnosis with warmup-only covariance adaptation."""

import json
from pathlib import Path
from time import perf_counter

import numpy as np

from .bayesian_ald_constraint import (
    BayesianALDConstraint, _BETA_MEAN, _BETA_SD, _ETA_MEAN,
    _ETA_SD, _scale_features, initial_g_normalization)
from .diagnose_tan_bayesian_ald_hmc import (
    INITIAL_STEP, LEAPFROG, MAX_STEP, MIN_STEP, PARTICLES, TARGET_ACCEPT,
    THIN, _saved_state, logposterior_and_gradient)
from .diagnose_tan_bayesian_ald_sampler import (
    _rough_autocorrelation_diagnostics, _split_rhat)
from .features import tan_features
from .fixed_search import write_json
from .run_tan_tail_shape_standardized_fixed_sequences import arm_dir


ROOT = Path(__file__).resolve().parents[1]
SOURCE = arm_dir("RZDT2", 2026092714)
OUTPUT = ROOT / "outputs/tan_bayesian_ald_mass_hmc_20260928/summary.json"
CHAINS, FIRST_WARMUP, SECOND_WARMUP = 4, 512, 512


def kinetic(momentum, inverse_mass):
    """K(p)=p' M^{-1} p / 2, with inverse_mass approximating target covariance."""
    return .5 * float(momentum @ inverse_mass @ momentum)


def mass_leapfrog(z, momentum, gradient, target, step_size, n_steps,
                  inverse_mass):
    position = np.array(z, dtype=float, copy=True)
    velocity = np.array(momentum, dtype=float, copy=True)
    velocity += .5 * step_size * gradient
    evaluations = 0
    for index in range(n_steps):
        position += step_size * (inverse_mass @ velocity)
        proposed_logp, proposed_gradient = target(position)
        evaluations += 1
        if not np.isfinite(proposed_logp) or not np.isfinite(proposed_gradient).all():
            return None, evaluations
        if index + 1 < n_steps:
            velocity += step_size * proposed_gradient
        else:
            velocity += .5 * step_size * proposed_gradient
    return (position, velocity, proposed_logp, proposed_gradient), evaluations


def mass_hmc_transition(z, logp, gradient, target, rng, step_size,
                        n_steps, inverse_mass, mass_cholesky):
    momentum = mass_cholesky @ rng.normal(size=len(z))
    proposal, evaluations = mass_leapfrog(
        z, momentum, gradient, target, step_size, n_steps, inverse_mass)
    if proposal is None:
        return z, logp, gradient, False, 0., evaluations, True
    proposed_z, proposed_p, proposed_logp, proposed_gradient = proposal
    log_ratio = (proposed_logp - kinetic(proposed_p, inverse_mass)
                 - logp + kinetic(momentum, inverse_mass))
    acceptance = float(np.exp(min(0., log_ratio)))
    accepted = bool(rng.random() < acceptance)
    if accepted:
        return (proposed_z, proposed_logp, proposed_gradient, True,
                acceptance, evaluations, False)
    return z, logp, gradient, False, acceptance, evaluations, False


def _warmup(target, rng, state, inverse_mass, mass_cholesky, *,
            iterations, collect_last=0, n_steps=LEAPFROG):
    z, logp, gradient = state
    log_step = np.log(INITIAL_STEP)
    log_step_average = log_step
    mu = np.log(10. * INITIAL_STEP)
    h_bar = 0.
    positions = []
    accepted_total = numerical_rejections = evaluations = 0
    for iteration in range(1, iterations + 1):
        z, logp, gradient, accepted, acceptance, count, numerical = mass_hmc_transition(
            z, logp, gradient, target, rng, np.exp(log_step), n_steps,
            inverse_mass, mass_cholesky)
        evaluations += count
        accepted_total += accepted
        numerical_rejections += numerical
        if iteration > iterations - collect_last:
            positions.append(z.copy())
        weight = 1. / (iteration + 10.)
        h_bar = (1. - weight) * h_bar + weight * (TARGET_ACCEPT - acceptance)
        log_step = np.clip(mu - np.sqrt(iteration) * h_bar / .05,
                           np.log(MIN_STEP), np.log(MAX_STEP))
        smoothing = iteration ** -.75
        log_step_average = (smoothing * log_step
                            + (1. - smoothing) * log_step_average)
    return ((z, logp, gradient), float(np.exp(log_step_average)), positions,
            {"acceptance_rate": accepted_total / iterations,
             "numerical_rejections": int(numerical_rejections),
             "evaluations": evaluations})


def conservative_inverse_mass(positions):
    """Predetermined shrinkage of warmup position covariance, always SPD."""
    sample_covariance = np.cov(np.asarray(positions).T, ddof=1)
    inverse_mass = (.8 * sample_covariance
                    + .2 * np.diag(np.diag(sample_covariance))
                    + .01 * np.eye(17))
    eigenvalues = np.linalg.eigvalsh(inverse_mass)
    mass_cholesky = np.linalg.cholesky(np.linalg.inv(inverse_mass))
    return inverse_mass, mass_cholesky, {
        "inverse_mass_min_eigenvalue": float(eigenvalues[0]),
        "inverse_mass_max_eigenvalue": float(eigenvalues[-1]),
        "inverse_mass_condition_number": float(eigenvalues[-1] / eigenvalues[0]),
    }


def sample_mass_hmc(target, rng, *, start,
                    first_warmup=FIRST_WARMUP, second_warmup=SECOND_WARMUP,
                    n_particles=PARTICLES, thin=THIN, n_steps=LEAPFROG):
    z = np.asarray(start, dtype=float).copy()
    logp, gradient = target(z)
    if not np.isfinite(logp) or not np.isfinite(gradient).all():
        raise ValueError("initial HMC state has nonfinite density or gradient")
    started = perf_counter()
    identity = np.eye(17)
    state, _, positions, first = _warmup(
        target, rng, (z, logp, gradient), identity, identity,
        iterations=first_warmup, collect_last=first_warmup // 2,
        n_steps=n_steps)
    inverse_mass, mass_cholesky, matrix_details = conservative_inverse_mass(positions)
    state, frozen_step, _, second = _warmup(
        target, rng, state, inverse_mass, mass_cholesky,
        iterations=second_warmup, n_steps=n_steps)
    z, logp, gradient = state
    draws = np.empty((n_particles, 17))
    accepted_total = numerical_rejections = evaluations = 0
    for iteration in range(thin * n_particles):
        z, logp, gradient, accepted, _, count, numerical = mass_hmc_transition(
            z, logp, gradient, target, rng, frozen_step, n_steps,
            inverse_mass, mass_cholesky)
        evaluations += count
        accepted_total += accepted
        numerical_rejections += numerical
        if (iteration + 1) % thin == 0:
            draws[(iteration + 1) // thin - 1] = z
    return draws, {
        **matrix_details,
        "first_warmup_acceptance_rate": first["acceptance_rate"],
        "second_warmup_acceptance_rate": second["acceptance_rate"],
        "sampling_acceptance_rate": accepted_total / (thin * n_particles),
        "numerical_rejections": int(first["numerical_rejections"]
                                    + second["numerical_rejections"]
                                    + numerical_rejections),
        "frozen_step_size": frozen_step,
        "gradient_and_likelihood_evaluations":
            1 + first["evaluations"] + second["evaluations"] + evaluations,
        "seconds": perf_counter() - started,
    }


def run(source=SOURCE):
    x, g, candidates, candidate_x = _saved_state(source)
    center, scale = initial_g_normalization(g)
    phi, psi = tan_features(x), _scale_features(x)
    target = lambda z: logposterior_and_gradient(z, phi, psi, g, center, scale)
    details, q_chains, p_chains = [], [], []
    for chain in range(1, CHAINS + 1):
        rng = np.random.default_rng(np.random.SeedSequence(
            [20260928, 4, 2026092714, chain]))
        start = np.zeros(17) if chain == 1 else rng.normal(size=17)
        draws, diagnostics = sample_mass_hmc(target, rng, start=start)
        posterior = BayesianALDConstraint(
            _BETA_MEAN + draws[:, :11] * _BETA_SD,
            _ETA_MEAN + draws[:, 11:] * _ETA_SD,
            np.full(PARTICLES, 1. / PARTICLES), center, scale, len(g))
        paths = posterior.joint_paths(candidate_x)
        q, p = paths["quantile_95"], paths["event_probability"]
        feasible = (q <= 0.).astype(float)
        details.append({
            "chain": chain,
            "start_standard_normal_norm": float(np.linalg.norm(start)),
            **diagnostics,
            "mean_quantile_95": q.mean(axis=0).tolist(),
            "mean_event_probability": p.mean(axis=0).tolist(),
            "posterior_feasibility_probability": feasible.mean(axis=0).tolist(),
            "q129_diagnostic": _rough_autocorrelation_diagnostics(q[:, 0]),
            "event_p129_diagnostic": _rough_autocorrelation_diagnostics(p[:, 0]),
            "feasibility129_diagnostic":
                _rough_autocorrelation_diagnostics(feasible[:, 0]),
            "q129_quarter_means":
                [float(np.mean(block)) for block in np.split(q[:, 0], 4)],
        })
        q_chains.append(q)
        p_chains.append(p)
    q_means = np.asarray([d["mean_quantile_95"] for d in details])
    p_means = np.asarray([d["mean_event_probability"] for d in details])
    f_means = np.asarray([d["posterior_feasibility_probability"] for d in details])
    return {
        "purpose": "warmup-mass HMC numerical diagnosis; not predictive confirmation",
        "source": str(source), "training_calls": 128,
        "new_physical_responses": 0,
        "candidate_designs": [list(d) for d in candidates],
        "response_normalization": {"center": center, "scale": scale},
        "configuration": {
            "chains": CHAINS, "first_warmup": FIRST_WARMUP,
            "second_warmup": SECOND_WARMUP,
            "particles_per_chain": PARTICLES, "thin": THIN,
            "leapfrog_steps": LEAPFROG, "target_acceptance": TARGET_ACCEPT,
            "inverse_mass": ".8 sample covariance + .2 diagonal + .01 I",
            "feasibility_resolution": 1. / PARTICLES,
        },
        "chains": details,
        "q95_chain_mean_range": np.ptp(q_means, axis=0).tolist(),
        "event_risk_chain_mean_range": np.ptp(p_means, axis=0).tolist(),
        "feasibility_chain_mean_range": np.ptp(f_means, axis=0).tolist(),
        "q95_split_rhat": _split_rhat(q_chains),
        "event_risk_split_rhat": _split_rhat(p_chains),
        "total_seconds": float(sum(d["seconds"] for d in details)),
        "total_gradient_and_likelihood_evaluations": int(sum(
            d["gradient_and_likelihood_evaluations"] for d in details)),
        "note": "same fixed ALD target, fixed shrinkage chosen before this run",
    }


def main():
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    result = run()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    write_json(OUTPUT, result)
    print(json.dumps({
        "output": str(OUTPUT),
        "q129_chain_mean_range": result["q95_chain_mean_range"][0],
        "q129_split_rhat": result["q95_split_rhat"][0],
        "new_physical_responses": 0,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
