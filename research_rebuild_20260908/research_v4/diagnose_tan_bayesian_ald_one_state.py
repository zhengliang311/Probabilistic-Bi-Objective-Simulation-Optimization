"""Saved-response D128 to G129 numerical check for the finite-feature ALD model."""

import json
from pathlib import Path

import numpy as np

from .analyze_tan_tail_shape_quantile import _read_arm
from .bayesian_ald_constraint import (
    fit_bayesian_ald_constraint, initial_g_normalization)
from .fixed_search import write_json
from .run_tan_tail_shape_standardized_fixed_sequences import arm_dir


ROOT = Path(__file__).resolve().parents[1]
SOURCE = arm_dir("RZDT2", 2026092714)
OUTPUT = ROOT / "outputs/tan_bayesian_ald_one_state_20260928/summary.json"
PARTICLES, BURN, THIN = 256, 256, 2


def _fit(rows, domain, n, center, scale, chain):
    x = np.asarray([domain.normalize(row[0]) for row in rows[:n]])
    g = np.asarray([row[1] for row in rows[:n]])
    rng = np.random.default_rng(np.random.SeedSequence(
        [20260928, 2, 2026092714, chain]))
    return fit_bayesian_ald_constraint(
        x, g, response_center=center, response_scale=scale,
        rng=rng, n_particles=PARTICLES, burn=BURN, thin=THIN)


def _summarize(model, candidate_x):
    summary = model.summarize(candidate_x)
    return {key: value.tolist() for key, value in summary.items()}


def run(source=SOURCE):
    benchmark, _, rows = _read_arm(source, standardized=True)
    domain = benchmark.domain
    center, scale = initial_g_normalization([row[1] for row in rows[:128]])
    candidate_designs = [rows[index][0] for index in (128, 129, 130)]
    candidate_x = np.asarray([domain.normalize(x) for x in candidate_designs])
    action_x = candidate_x[:1]

    chains = [_fit(rows, domain, 128, center, scale, chain) for chain in (1, 2)]
    paths = chains[0].joint_paths(candidate_x)
    if not np.array_equal(paths["event_probability"] <= .05,
                          paths["quantile_95"] <= 0.):
        raise ValueError("joint ALD paths disagree on chance feasibility")
    pre = [_summarize(model, candidate_x) for model in chains]
    q_covariance = np.cov(paths["quantile_95"], rowvar=False).tolist()

    # Reading the held-back response starts only after every D128 prediction.
    observed_g = rows[128][1]
    updated = chains[0].reweight_after_raw_g(action_x, observed_g)
    refitted = _fit(rows, domain, 129, center, scale, 3)
    return {
        "purpose": "opened-response single-state numerical contract, not predictive confirmation",
        "source": str(source), "training_calls_before_response": 128,
        "held_back_call": 129, "new_physical_responses": 0,
        "candidate_designs": [list(x) for x in candidate_designs],
        "response_normalization": {"center": center, "scale": scale},
        "sampler": {"particles_per_chain": PARTICLES, "burn": BURN,
                    "thin": THIN, "independent_chains": 2},
        "pre_response": pre, "pre_response_q95_covariance_chain_1": q_covariance,
        "observed_g_129": observed_g,
        "reweighted": _summarize(updated, candidate_x),
        "importance_weight_ess": updated.effective_sample_size,
        "refitted_d129": _summarize(refitted, candidate_x),
        "posterior_note": "conditioned on fixed ALD likelihood, finite features, prior and normalization; particle and MCMC error remain",
    }


def main():
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    result = run()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    write_json(OUTPUT, result)
    print(json.dumps({"output": str(OUTPUT),
                      "importance_weight_ess": result["importance_weight_ess"],
                      "new_physical_responses": 0}, ensure_ascii=False))


if __name__ == "__main__":
    main()
