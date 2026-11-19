"""Independent fixed-policy utility evaluation with nested fantasy prefixes."""

from time import perf_counter

import numpy as np
from scipy.special import ndtr
from scipy.stats import binom

from .conditional_knowledge_gradient import _draw_paths
from .conditional_paths import gaussian_condition_paths, probit_condition_paths
from .independent_conditional_utility import _mcse, _ranking
from .terminal import retained_hypervolume_paths, validation_cutoff


def _metrics(matrix):
    path_average = matrix.mean(axis=0)
    fantasy_average = matrix.mean(axis=1)
    return (float(path_average.mean()), _mcse(path_average),
            _mcse(fantasy_average) if len(fantasy_average) > 1 else None)


def evaluate_policy_prefixes(objective_means, objective_covariances, noise_variances,
                             risk_mean, risk_covariance, action_indices, reference,
                             saved_calculation, rng, *, prefixes=(8, 32), n_paths=2048,
                             max_selected=8, n_validation=512, alpha=.05, delta=.05,
                             include_path_samples=False):
    """Score saved greedy and incumbent-compared policies on one fresh path batch.

    Actual policy values follow only saved branch_used_incumbent decisions.
    Branch probabilities are integrated before averaging the saved fantasies.
    Path MCSE is conditional on saved fantasies/sets; conditional outer MCSE
    describes fantasy variation given both selection and evaluation randomness.
    These are separate error diagnostics, not components of a claimed total SE.
    Optional _path_samples exposes only in-memory largest-prefix path averages;
    callers must remove it before writing their compact JSON result.
    """
    started = perf_counter()
    means, covariances, noise, mean_h, covariance_h = map(np.asarray, (
        objective_means, objective_covariances, noise_variances, risk_mean, risk_covariance))
    actions = np.asarray(action_indices, dtype=int)
    prefixes = tuple(prefixes)
    if n_paths < 2 or not prefixes or prefixes[0] < 1 or any(a >= b for a, b in zip(prefixes, prefixes[1:])):
        raise ValueError("at least two evaluation paths and increasing positive prefixes are required")
    maximum = prefixes[-1]
    records = {row["action_index"]: row for row in saved_calculation["actions_ranked"]}
    if set(actions) != set(records) or len(actions) != len(records):
        raise ValueError("evaluate every saved action exactly once")
    baseline_indices = np.asarray(saved_calculation["baseline_indices"], dtype=int)
    baseline_set = set(baseline_indices.tolist())
    if len(baseline_indices) > max_selected:
        raise ValueError("saved baseline exceeds terminal capacity")
    cutoff = validation_cutoff(n_validation, alpha, delta, max_selected)
    before_draw = perf_counter()
    base_objectives = np.stack([_draw_paths(means[:, j], covariances[j], rng, n_paths)
                                for j in range(2)], axis=2)
    base_risk = _draw_paths(mean_h, covariance_h, rng, n_paths)
    objective_auxiliary = rng.standard_normal((n_paths, 2))
    risk_auxiliary, truncation_uniforms = rng.standard_normal(n_paths), rng.random(n_paths)
    draw_seconds = perf_counter() - before_draw
    counts = dict(fixed_set_evaluations=0, posterior_branch_evaluations=0, saved_objective_fantasies=0)

    def utility(objectives, probabilities, indices):
        counts["fixed_set_evaluations"] += 1
        risk = probabilities[:, indices]
        retention = (risk <= alpha) * binom.cdf(cutoff, n_validation, risk)
        return retained_hypervolume_paths(objectives[:, indices], retention, reference)

    before_baseline = perf_counter()
    baseline_paths = utility(base_objectives, ndtr(base_risk), baseline_indices)
    baseline_seconds = perf_counter() - before_baseline
    samples, action_metadata = {}, {}
    prefix_times = {prefix: 0. for prefix in prefixes}
    risk_seconds = 0.
    for action in actions:
        action_started = perf_counter()
        saved = records[int(action)]
        masses = np.asarray(saved["branch_probabilities"], dtype=float)
        pbar = float(ndtr(mean_h[action] / np.sqrt(1. + covariance_h[action, action])))
        if not np.allclose(masses, [1.-pbar, pbar], rtol=1e-10, atol=1e-12):
            raise ValueError("saved branch probabilities differ from the working posterior")
        observations = np.asarray(saved["fantasy_objective_observations"], dtype=float)
        choices = saved["branch_used_incumbent"]
        greedy_sets = saved["branch_greedy_indices"]
        if min(len(observations), len(choices), len(greedy_sets)) < maximum:
            raise ValueError("saved fantasies and fixed choices must cover the largest prefix")
        before_risk = perf_counter()
        risks = {branch: ndtr(probit_condition_paths(
                    base_risk, mean_h, covariance_h, int(action), branch, rng,
                    auxiliary_normals=risk_auxiliary, truncation_uniforms=truncation_uniforms))
                 for branch, mass in enumerate(masses) if mass != 0.}
        risk_seconds += perf_counter() - before_risk
        arrays = {name: np.zeros((maximum, n_paths)) for name in ("actual", "greedy", "incumbent")}
        for fantasy, observation in enumerate(observations[:maximum]):
            before_fantasy = perf_counter()
            objectives = np.stack([
                gaussian_condition_paths(
                    base_objectives[:, :, j], covariances[j], int(action), observation[j],
                    noise[action, j], rng, standard_normals=objective_auxiliary[:, j])
                for j in range(2)], axis=2)
            for branch, mass in enumerate(masses):
                if mass == 0.:
                    continue
                selected = np.asarray(greedy_sets[fantasy][branch], dtype=int)
                if len(selected) > max_selected:
                    raise ValueError("saved greedy set exceeds terminal capacity")
                incumbent = utility(objectives, risks[branch], baseline_indices)
                greedy = (incumbent if set(selected.tolist()) == baseline_set else
                          utility(objectives, risks[branch], selected))
                actual = incumbent if choices[fantasy][branch] else greedy
                arrays["incumbent"][fantasy] += mass * incumbent
                arrays["greedy"][fantasy] += mass * greedy
                arrays["actual"][fantasy] += mass * actual
                counts["posterior_branch_evaluations"] += 1
            counts["saved_objective_fantasies"] += 1
            elapsed = perf_counter() - before_fantasy
            for prefix in prefixes:
                if fantasy < prefix:
                    prefix_times[prefix] += elapsed
        samples[int(action)] = arrays
        action_metadata[int(action)] = {"type": saved["type"], "seconds": perf_counter() - action_started}

    estimates, path_means = [], {}
    metric_sources = {
        "kg": ("actual", None), "paired_gain": ("actual", "incumbent"),
        "greedy_kg": ("greedy", None), "greedy_paired_gain": ("greedy", "incumbent"),
        "policy_improvement": ("actual", "greedy"),
    }
    for prefix in prefixes:
        rows = []
        prefix_paths = {name: {} for name in metric_sources}
        for action in actions:
            action = int(action)
            arrays, saved = samples[action], records[action]
            row = {"action_index": action, "type": action_metadata[action]["type"]}
            for name, (left, right) in metric_sources.items():
                difference = arrays[left][:prefix] - (baseline_paths if right is None else arrays[right][:prefix])
                value, error, outer_error = _metrics(difference)
                row.update({name: value, f"{name}_standard_error": error,
                            f"{name}_conditional_outer_mcse": outer_error})
                prefix_paths[name][action] = difference.mean(axis=0)
            masses = saved["branch_probabilities"]
            flags = saved["branch_used_incumbent"][:prefix]
            row["incumbent_replacements"] = sum(bool(flag[branch]) for flag in flags
                                                for branch, mass in enumerate(masses) if mass != 0.)
            row["incumbent_comparisons"] = prefix * sum(mass != 0. for mass in masses)
            row["incumbent_probability_weighted_frequency"] = sum(
                mass * bool(flag[branch]) for flag in flags for branch, mass in enumerate(masses) if mass != 0.) / prefix
            rows.append(row)
        rankings = {"raw": _ranking(rows, "kg", prefix_paths["kg"]),
                    "paired_gain": _ranking(rows, "paired_gain", prefix_paths["paired_gain"])}
        greedy_rankings = {"raw": _ranking(rows, "greedy_kg", prefix_paths["greedy_kg"]),
                           "paired_gain": _ranking(rows, "greedy_paired_gain", prefix_paths["greedy_paired_gain"])}
        ranked = sorted(rows, key=lambda row: (-row["kg"], row["action_index"]))
        for rank, row in enumerate(ranked, 1):
            row["rank"] = rank
        estimates.append({"n_fantasies": prefix, "actions_ranked": ranked, "rankings": rankings,
                          "greedy_rankings": greedy_rankings,
                          "core_arithmetic_seconds": prefix_times[prefix]})
        path_means[prefix] = prefix_paths
    differences = []
    for prefix in prefixes[1:]:
        for action in actions:
            action = int(action)
            row = {"from_n_fantasies": prefixes[0], "to_n_fantasies": prefix,
                   "action_index": action, "type": action_metadata[action]["type"]}
            for metric in metric_sources:
                delta_paths = path_means[prefix][metric][action] - path_means[prefixes[0]][metric][action]
                row.update({f"{metric}_difference": float(delta_paths.mean()),
                            f"{metric}_difference_standard_error": _mcse(delta_paths)})
            differences.append(row)
    result = {
        "prefixes": estimates, "prefix_differences": differences, "n_paths": n_paths,
        "baseline_utility": float(baseline_paths.mean()), "baseline_standard_error": _mcse(baseline_paths),
        "baseline_indices": baseline_indices.tolist(), "validation_cutoff": int(cutoff),
        "joint_draw_seconds": draw_seconds, "baseline_seconds": baseline_seconds,
        "shared_risk_conditioning_seconds": risk_seconds,
        "action_seconds": {str(action): metadata["seconds"] for action, metadata in action_metadata.items()},
        "total_seconds": perf_counter() - started, **counts, "new_physical_calls": 0, "greedy_solves": 0,
        "interpretation": "Policies are fixed by saved selection-sample decisions. Evaluation values never select sets. Prefix differences use paired evaluation paths; conditional outer and evaluation-path MCSEs are separate diagnostics. Prefix core arithmetic times exclude shared setup and are not independent-run elapsed times.",
    }
    if include_path_samples:
        result["_path_samples"] = path_means[prefixes[-1]]
        result["_path_samples"].update({
            "posterior_policy_utility": {action: arrays["actual"].mean(axis=0)
                                         for action, arrays in samples.items()},
            "incumbent_posterior_utility": {action: arrays["incumbent"].mean(axis=0)
                                           for action, arrays in samples.items()},
            "prior_incumbent_utility": {action: baseline_paths for action in samples},
        })
    return result
