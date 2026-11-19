"""Independently evaluate saved conditional sets without selecting any set again."""

from time import perf_counter

import numpy as np
from scipy.special import ndtr
from scipy.stats import binom

from .conditional_knowledge_gradient import _draw_paths
from .conditional_paths import gaussian_condition_paths, probit_condition_paths
from .terminal import retained_hypervolume_paths, validation_cutoff


def _mcse(paths):
    return float(np.std(paths, ddof=1) / np.sqrt(len(paths)))


def _ranking(rows, metric, paths):
    ordered = sorted(rows, key=lambda row: (-row[metric], row["action_index"]))
    first = ordered[0]
    pair = (paths[first["action_index"]] - paths[ordered[1]["action_index"]]
            if len(ordered) > 1 else None)
    return {
        "action_indices": [row["action_index"] for row in ordered],
        "leading_action": first["action_index"], "leading_type": first["type"],
        "top_gap": first[metric] - ordered[1][metric] if len(ordered) > 1 else None,
        "top_gap_paired_mcse": _mcse(pair) if pair is not None else None,
    }


def evaluate_saved_sets(objective_means, objective_covariances, noise_variances,
                        risk_mean, risk_covariance, action_indices, reference,
                        saved_calculation, rng, *, n_paths=2048, max_selected=8,
                        n_validation=512, alpha=.05, delta=.05):
    """Evaluate fixed A0 and every saved (Y1,Y2,B)-conditional recommendation.

    The caller supplies a fresh RNG independent of the saved integration.
    Bernoulli branches are averaged first on each new evaluation path, then
    the saved Gaussian fantasies are averaged. MCSEs use those path-level
    paired differences and are conditional on the saved fantasies and sets.
    No outer fantasies, new recommended sets or physical responses are drawn.
    """
    started = perf_counter()
    means, covariances, noise, mean_h, covariance_h = map(np.asarray, (
        objective_means, objective_covariances, noise_variances, risk_mean, risk_covariance))
    actions = np.asarray(action_indices, dtype=int)
    if n_paths < 2:
        raise ValueError("independent utility MCSE requires at least two evaluation paths")
    records = {row["action_index"]: row for row in saved_calculation["actions_ranked"]}
    if set(actions) != set(records) or len(actions) != len(records):
        raise ValueError("all saved actions must be evaluated exactly once")
    baseline_indices = np.asarray(saved_calculation["baseline_indices"], dtype=int)
    if len(baseline_indices) > max_selected:
        raise ValueError("saved baseline exceeds terminal set size")
    baseline_set = set(baseline_indices.tolist())
    cutoff = validation_cutoff(n_validation, alpha, delta, max_selected)
    draw_started = perf_counter()
    base_objectives = np.stack([_draw_paths(means[:, j], covariances[j], rng, n_paths)
                                for j in range(2)], axis=2)
    base_risk = _draw_paths(mean_h, covariance_h, rng, n_paths)
    objective_auxiliary = rng.standard_normal((n_paths, 2))
    risk_auxiliary = rng.standard_normal(n_paths)
    risk_truncation_uniforms = rng.random(n_paths)
    joint_draw_seconds = perf_counter() - draw_started
    counts = dict(fixed_set_evaluations=0, posterior_branch_evaluations=0, saved_objective_fantasies=0)

    def fixed_utility(objectives, probabilities, indices):
        counts["fixed_set_evaluations"] += 1
        risk = probabilities[:, indices]
        retention = (risk <= alpha) * binom.cdf(cutoff, n_validation, risk)
        return retained_hypervolume_paths(objectives[:, indices], retention, reference)

    before_baseline = perf_counter()
    baseline_paths = fixed_utility(base_objectives, ndtr(base_risk), baseline_indices)
    baseline_seconds = perf_counter() - before_baseline
    results, raw_paths, paired_paths = [], {}, {}
    for action in actions:
        before_action = perf_counter()
        saved = records[int(action)]
        masses = np.asarray(saved["branch_probabilities"], dtype=float)
        pbar = float(ndtr(mean_h[action] / np.sqrt(1. + covariance_h[action, action])))
        if not np.allclose(masses, [1. - pbar, pbar], rtol=1e-10, atol=1e-12):
            raise ValueError("saved Bernoulli probabilities differ from the reconstructed working posterior")
        observations = np.asarray(saved["fantasy_objective_observations"], dtype=float)
        selected_branches = saved["branch_selected_indices"]
        if observations.ndim != 2 or observations.shape[1] != 2 or len(observations) != len(selected_branches):
            raise ValueError("saved fantasies and branch recommendations must correspond")
        risks_by_branch = {}
        for branch, mass in enumerate(masses):
            if mass == 0.:
                continue
            risks_by_branch[branch] = ndtr(probit_condition_paths(
                base_risk, mean_h, covariance_h, int(action), branch, rng,
                auxiliary_normals=risk_auxiliary, truncation_uniforms=risk_truncation_uniforms))
        posterior_paths, incumbent_paths = np.zeros(n_paths), np.zeros(n_paths)
        action_branch_count = 0
        for observation, selections in zip(observations, selected_branches):
            conditional_objectives = np.stack([
                gaussian_condition_paths(
                    base_objectives[:, :, j], covariances[j], int(action), observation[j],
                    noise[action, j], rng, standard_normals=objective_auxiliary[:, j])
                for j in range(2)], axis=2)
            for branch, mass in enumerate(masses):
                if mass == 0.:
                    continue
                selected = np.asarray(selections[branch], dtype=int)
                if len(selected) > max_selected:
                    raise ValueError("saved conditional recommendation exceeds terminal set size")
                incumbent = fixed_utility(conditional_objectives, risks_by_branch[branch], baseline_indices)
                # Equal sets have identical paired utility even if their saved
                # ordering differs, and need only one fixed-set calculation.
                posterior = (incumbent if set(selected.tolist()) == baseline_set else
                             fixed_utility(conditional_objectives, risks_by_branch[branch], selected))
                posterior_paths += mass * posterior
                incumbent_paths += mass * incumbent
                action_branch_count += 1
        posterior_paths /= len(observations)
        incumbent_paths /= len(observations)
        raw = posterior_paths - baseline_paths
        paired = posterior_paths - incumbent_paths
        raw_paths[int(action)], paired_paths[int(action)] = raw, paired
        counts["posterior_branch_evaluations"] += action_branch_count
        counts["saved_objective_fantasies"] += len(observations)
        results.append({
            "action_index": int(action), "type": saved["type"],
            "kg": float(raw.mean()), "kg_standard_error": _mcse(raw),
            "paired_gain": float(paired.mean()), "paired_gain_standard_error": _mcse(paired),
            "original_kg": saved["kg"], "original_paired_gain": saved["paired_gain"],
            "kg_minus_original": float(raw.mean() - saved["kg"]),
            "paired_gain_minus_original": float(paired.mean() - saved["paired_gain"]),
            "posterior_utility": float(posterior_paths.mean()),
            "incumbent_posterior_utility": float(incumbent_paths.mean()),
            "branch_probabilities": masses.tolist(), "n_saved_fantasies": len(observations),
            "posterior_branch_evaluations": action_branch_count,
            "seconds": perf_counter() - before_action,
        })
    rankings = {"raw": _ranking(results, "kg", raw_paths),
                "paired_gain": _ranking(results, "paired_gain", paired_paths)}
    ranked = sorted(results, key=lambda row: (-row["kg"], row["action_index"]))
    for rank, row in enumerate(ranked, 1):
        row["rank"] = rank
    return {
        "baseline_utility": float(baseline_paths.mean()), "baseline_standard_error": _mcse(baseline_paths),
        "baseline_indices": baseline_indices.tolist(), "validation_cutoff": int(cutoff),
        "n_paths": n_paths, "actions_ranked": ranked, "rankings": rankings,
        "joint_draw_seconds": joint_draw_seconds, "baseline_seconds": baseline_seconds,
        "total_seconds": perf_counter() - started, **counts,
        "new_physical_calls": 0, "greedy_solves": 0,
        "interpretation": "Independent path evaluation of fixed saved sets and fantasies. Rankings are descriptive. MCSE measures evaluation-path error conditional on those saved objects, excluding outer-fantasy approximation and original set-selection error.",
    }
