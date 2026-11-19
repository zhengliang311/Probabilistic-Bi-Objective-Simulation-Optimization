"""Metropolis-corrected HMC diagnosis of the saved D128 Bayesian ALD state."""

import json
from itertools import islice
from pathlib import Path
from time import perf_counter

import numpy as np

from .bayesian_ald_constraint import (
    BayesianALDConstraint, TAU, _TAIL, _BETA_MEAN, _BETA_SD,
    _ETA_MEAN, _ETA_SD, _scale_features, initial_g_normalization)
from .diagnose_tan_bayesian_ald_sampler import (
    _rough_autocorrelation_diagnostics, _split_rhat)
from .features import tan_features
from .fixed_search import write_json
from .run_tan_tail_shape_standardized_fixed_sequences import arm_dir
from .tan_tail_shape_standardized_benchmarks import TanTailShapeStandardizedBenchmark


ROOT = Path(__file__).resolve().parents[1]
SOURCE = arm_dir("RZDT2", 2026092714)
OUTPUT = ROOT / "outputs/tan_bayesian_ald_hmc_20260928/summary.json"
CHAINS, WARMUP, PARTICLES, THIN, LEAPFROG = 4, 1024, 512, 2, 24
INITIAL_STEP, TARGET_ACCEPT = .02, .8
MIN_STEP, MAX_STEP = 1e-4, .25


def logposterior_and_gradient(z, phi, psi, g, center, scale):
    """ALD log posterior and its a.e. gradient in prior-whitened coordinates."""
    z = np.asarray(z, dtype=float)
    if z.shape != (17,) or not np.isfinite(z).all():
        return -np.inf, np.full(17, np.nan)
    beta = _BETA_MEAN + _BETA_SD * z[:11]
    eta = _ETA_MEAN + _ETA_SD * z[11:]
    q = center + scale * (phi @ beta)
    log_b = np.log(scale) + psi @ eta
    residual = g - q
    rho = TAU * np.maximum(residual, 0.) + _TAIL * np.maximum(-residual, 0.)
    with np.errstate(over="ignore", under="ignore", invalid="ignore"):
        inverse_b = np.exp(-log_b)
        scaled_loss = rho * inverse_b
        log_terms = np.log(TAU * _TAIL) - log_b - scaled_loss
        prior_quadratic = z @ z
        derivative_q = np.where(residual >= 0., TAU, -_TAIL) * inverse_b
        derivative_log_b = -1. + scaled_loss
        gradient = np.r_[
            scale * _BETA_SD * (phi.T @ derivative_q) - z[:11],
            _ETA_SD * (psi.T @ derivative_log_b) - z[11:],
        ]
    if (not np.isfinite(log_terms).all() or not np.isfinite(gradient).all()
            or not np.isfinite(prior_quadratic)):
        return -np.inf, np.full(17, np.nan)
    return float(np.sum(log_terms) - .5 * prior_quadratic), gradient


def leapfrog(z, momentum, logp, gradient, target, step_size, n_steps):
    """Reversible leapfrog proposal with unit mass; return evaluation count."""
    position = np.array(z, dtype=float, copy=True)
    velocity = np.array(momentum, dtype=float, copy=True)
    velocity += .5 * step_size * gradient
    evaluations = 0
    for index in range(n_steps):
        position += step_size * velocity
        proposed_logp, proposed_gradient = target(position)
        evaluations += 1
        if not np.isfinite(proposed_logp) or not np.isfinite(proposed_gradient).all():
            return None, evaluations
        if index + 1 < n_steps:
            velocity += step_size * proposed_gradient
        else:
            velocity += .5 * step_size * proposed_gradient
    return (position, velocity, proposed_logp, proposed_gradient), evaluations


def hmc_transition(z, logp, gradient, target, rng, step_size, n_steps):
    """One exact MH correction of a leapfrog proposal for the fixed target."""
    momentum = rng.normal(size=len(z))
    proposal, evaluations = leapfrog(
        z, momentum, logp, gradient, target, step_size, n_steps)
    if proposal is None:
        return z, logp, gradient, False, 0., evaluations, True
    proposed_z, proposed_p, proposed_logp, proposed_gradient = proposal
    log_ratio = (proposed_logp - .5 * (proposed_p @ proposed_p)
                 - logp + .5 * (momentum @ momentum))
    acceptance = float(np.exp(min(0., log_ratio)))
    accepted = bool(rng.random() < acceptance)
    if accepted:
        return (proposed_z, proposed_logp, proposed_gradient, True,
                acceptance, evaluations, False)
    return z, logp, gradient, False, acceptance, evaluations, False


def sample_hmc(target, rng, *, start, warmup=WARMUP, n_particles=PARTICLES,
               thin=THIN, n_steps=LEAPFROG, initial_step=INITIAL_STEP):
    """Freeze acceptance-adapted step size after warmup; return joint draws."""
    z = np.asarray(start, dtype=float).copy()
    logp, gradient = target(z)
    if not np.isfinite(logp) or not np.isfinite(gradient).all():
        raise ValueError("initial HMC state has nonfinite density or gradient")
    evaluations = 1
    started = perf_counter()
    log_step = np.log(initial_step)
    log_step_average = log_step
    mu = np.log(10. * initial_step)
    h_bar = 0.
    warmup_acceptances = []
    warmup_numerical_rejections = 0
    for iteration in range(1, warmup + 1):
        z, logp, gradient, accepted, acceptance, count, numerical = hmc_transition(
            z, logp, gradient, target, rng, np.exp(log_step), n_steps)
        evaluations += count
        warmup_acceptances.append(accepted)
        warmup_numerical_rejections += numerical
        weight = 1. / (iteration + 10.)
        h_bar = (1. - weight) * h_bar + weight * (TARGET_ACCEPT - acceptance)
        log_step = np.clip(mu - np.sqrt(iteration) * h_bar / .05,
                           np.log(MIN_STEP), np.log(MAX_STEP))
        smoothing = iteration ** -.75
        log_step_average = (smoothing * log_step
                            + (1. - smoothing) * log_step_average)
    frozen_step = float(np.exp(log_step_average))
    draws = np.empty((n_particles, 17))
    accepted_total = 0
    numerical_rejections = 0
    for iteration in range(thin * n_particles):
        z, logp, gradient, accepted, _, count, numerical = hmc_transition(
            z, logp, gradient, target, rng, frozen_step, n_steps)
        evaluations += count
        accepted_total += accepted
        numerical_rejections += numerical
        if (iteration + 1) % thin == 0:
            draws[(iteration + 1) // thin - 1] = z
    return draws, {
        "warmup_acceptance_rate": float(np.mean(warmup_acceptances)),
        "sampling_acceptance_rate": accepted_total / (thin * n_particles),
        "warmup_numerical_rejections": int(warmup_numerical_rejections),
        "sampling_numerical_rejections": int(numerical_rejections),
        "frozen_step_size": frozen_step,
        "gradient_and_likelihood_evaluations": evaluations,
        "seconds": perf_counter() - started,
    }


def _saved_state(source):
    """Read only D128 response values and the next three saved design labels."""
    domain = TanTailShapeStandardizedBenchmark("RZDT2").domain
    training, candidates = [], []
    with (Path(source) / "responses.jsonl").open(encoding="utf-8") as stream:
        for call, line in enumerate(islice(stream, 131), start=1):
            row = json.loads(line)
            if row["call"] != call:
                raise ValueError("saved arm calls are not sequential")
            design = tuple(row["design"])
            if call <= 128:
                training.append((design, float(row["response"][2])))
            else:
                candidates.append(design)
            del row
    if len(training) != 128 or len(candidates) != 3:
        raise ValueError("saved arm lacks calls 1..131")
    x = np.asarray([domain.normalize(design) for design, _ in training])
    g = np.asarray([response for _, response in training])
    candidate_x = np.asarray([domain.normalize(design) for design in candidates])
    return x, g, candidates, candidate_x


def run(source=SOURCE, *, warmup=WARMUP, n_particles=PARTICLES,
        thin=THIN, n_steps=LEAPFROG):
    x, g, candidates, candidate_x = _saved_state(source)
    center, scale = initial_g_normalization(g)
    phi, psi = tan_features(x), _scale_features(x)
    target = lambda z: logposterior_and_gradient(z, phi, psi, g, center, scale)
    details, q_chains, p_chains, feasibility_chains = [], [], [], []
    for chain in range(1, CHAINS + 1):
        rng = np.random.default_rng(np.random.SeedSequence(
            [20260928, 3, 2026092714, chain]))
        start = np.zeros(17) if chain == 1 else rng.normal(size=17)
        draws, diagnostics = sample_hmc(
            target, rng, start=start, warmup=warmup,
            n_particles=n_particles, thin=thin, n_steps=n_steps)
        posterior = BayesianALDConstraint(
            _BETA_MEAN + draws[:, :11] * _BETA_SD,
            _ETA_MEAN + draws[:, 11:] * _ETA_SD,
            np.full(n_particles, 1. / n_particles), center, scale, len(g))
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
        feasibility_chains.append(feasible)
    q_means = np.asarray([d["mean_quantile_95"] for d in details])
    p_means = np.asarray([d["mean_event_probability"] for d in details])
    f_means = np.asarray([d["posterior_feasibility_probability"] for d in details])
    return {
        "purpose": "saved-response HMC numerical diagnosis; not predictive confirmation",
        "source": str(source), "training_calls": 128,
        "new_physical_responses": 0,
        "candidate_designs": [list(d) for d in candidates],
        "response_normalization": {"center": center, "scale": scale},
        "configuration": {
            "chains": CHAINS, "warmup": warmup, "particles_per_chain": n_particles,
            "thin": thin, "leapfrog_steps": n_steps,
            "initial_step_size": INITIAL_STEP, "target_acceptance": TARGET_ACCEPT,
            "mass_matrix": "identity", "feasibility_resolution": 1. / n_particles,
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
        "note": "same fixed likelihood/prior; different compute from elliptical slicing",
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
