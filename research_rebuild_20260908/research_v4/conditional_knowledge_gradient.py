"""One-response KG diagnostics using continuous conditional Gaussian/probit paths.

The two Gaussian objective outputs and the probit risk output are independent
working posteriors. Noise variances and fitted model parameters stay fixed.
"""

from time import perf_counter

import numpy as np
from scipy.linalg import eigh
from scipy.special import ndtr
from scipy.stats import binom

from .conditional_paths import gaussian_condition_paths, probit_condition_paths
from .terminal import expected_hypervolume_2d, greedy_terminal_selection


def _draw_paths(mean, covariance, rng, n_paths):
    values, vectors = eigh(.5 * (covariance + covariance.T))
    if values[0] < -1e-8 * max(1., float(np.max(np.abs(values)))):
        raise FloatingPointError("materially indefinite latent covariance")
    root = vectors * np.sqrt(np.maximum(values, 0.))[None, :]
    return mean + rng.standard_normal((n_paths, len(mean))) @ root.T


def _outer_standard_error(values):
    return float(np.std(values, ddof=1) / np.sqrt(len(values))) if len(values) > 1 else None


def explicit_set_utility(objectives, probabilities, indices, reference, cutoff, n_validation, alpha):
    """Score a fixed set in original-pool index order with no tolerance."""
    indices = np.sort(np.asarray(indices, dtype=int))
    risks = probabilities[:, indices]
    retention = (risks <= alpha) * binom.cdf(cutoff, n_validation, risks)
    return expected_hypervolume_2d(objectives[:, indices], retention, reference)


def conditional_path_kg(objective_means, objective_covariances, noise_variances,
                        risk_mean, risk_covariance, action_indices, reference, rng, *,
                        n_paths=128, n_fantasies=8, max_selected=8,
                        n_validation=512, alpha=.05, delta=.05, fantasy_rng=None,
                        selection_draws=None, set_scoring="trajectory", terminal_selector=None):
    """Condition on one (Y1,Y2,B); optimize each B branch before averaging.

    Shapes are (N,2), (2,N,N), (N,2), (N,), (N,N), and (A,).
    Inner base paths, conditional auxiliary draws and outer Gaussian fantasies
    are independently generated. Corresponding base random numbers are shared
    across actions/fantasies. Both B branches use their exact predictive mass.
    An optional fantasy_rng draws only outer normals, allowing a shared
    fantasy prefix without changing the selection-path random stream.
    Optional selection_draws supplies base_objectives, base_risk,
    objective_auxiliary, risk_auxiliary and risk_truncation_uniforms; no
    selection random quantities are drawn when these arrays are supplied.
    Diagnostic set_scoring="explicit" scores G and A0 with the same fixed-set
    utility in original-pool order. An optional selector permits a separately
    tested exact candidate reduction. Defaults retain the original behavior.

    ``paired_gain`` subtracts the fixed baseline set's posterior utility; it is
    a finite-inner-sample diagnostic, not a strict tower-property control
    variate. Reported MCSEs measure outer variation conditional on the shared
    inner random quantities. Independent complete integrations are needed to
    assess inner error and finite-MC terminal-optimization bias remains.
    """
    started = perf_counter()
    if set_scoring not in ("trajectory", "explicit"):
        raise ValueError("set_scoring must be trajectory or explicit")
    select_terminal = greedy_terminal_selection if terminal_selector is None else terminal_selector
    means, covariances, noise, mean_h, covariance_h = map(np.asarray, (
        objective_means, objective_covariances, noise_variances, risk_mean, risk_covariance))
    actions = np.asarray(action_indices, dtype=int)
    n_points = len(means)
    if (means.shape != (n_points, 2) or covariances.shape != (2, n_points, n_points)
            or noise.shape != means.shape or mean_h.shape != (n_points,)
            or covariance_h.shape != (n_points, n_points) or np.any(noise <= 0)
            or not np.isfinite(noise).all() or n_paths < 1 or n_fantasies < 1):
        raise ValueError("matching Gaussian/probit moments, positive single-response variances and sample counts required")
    draw_started = perf_counter()
    if selection_draws is None:
        base_objectives = np.stack([_draw_paths(means[:, j], covariances[j], rng, n_paths)
                                    for j in range(2)], axis=2)
        base_risk = _draw_paths(mean_h, covariance_h, rng, n_paths)
        objective_auxiliary = rng.standard_normal((n_paths, 2))
        risk_auxiliary = rng.standard_normal(n_paths)
        risk_truncation_uniforms = rng.random(n_paths)
    else:
        shapes = {"base_objectives": (n_paths, n_points, 2), "base_risk": (n_paths, n_points),
                  "objective_auxiliary": (n_paths, 2), "risk_auxiliary": (n_paths,),
                  "risk_truncation_uniforms": (n_paths,)}
        arrays = {key: np.asarray(selection_draws[key]) for key in shapes}
        if any(arrays[key].shape != shape for key, shape in shapes.items()):
            raise ValueError("selection draws must match n_paths and candidate-pool size")
        base_objectives, base_risk = arrays["base_objectives"], arrays["base_risk"]
        objective_auxiliary = arrays["objective_auxiliary"]
        risk_auxiliary = arrays["risk_auxiliary"]
        risk_truncation_uniforms = arrays["risk_truncation_uniforms"]
    # Fresh outer normals never select or reuse an inner latent path.
    outer_normals = (rng if fantasy_rng is None else fantasy_rng).standard_normal((n_fantasies, 2))
    joint_draw_seconds = perf_counter() - draw_started
    settings = dict(max_selected=max_selected, n_validation=n_validation, alpha=alpha, delta=delta)
    before_baseline = perf_counter()
    baseline_probabilities = ndtr(base_risk)
    baseline = select_terminal(base_objectives, baseline_probabilities, reference, **settings)
    baseline_utility = (float(baseline.utility_trajectory[-1]) if set_scoring == "trajectory" else
                        explicit_set_utility(base_objectives, baseline_probabilities, baseline.indices,
                                             reference, baseline.cutoff, n_validation, alpha))
    incumbent_indices = baseline.indices if set_scoring == "trajectory" else np.sort(baseline.indices)
    baseline_seconds = perf_counter() - before_baseline
    results, posterior_solves = [], 0
    for action in actions:
        before_action = perf_counter()
        pbar = float(ndtr(mean_h[action] / np.sqrt(1. + covariance_h[action, action])))
        masses = (1. - pbar, pbar)
        conditioned_risks = {}
        incumbent_retention = {}
        for branch, mass in enumerate(masses):
            if mass == 0.:
                continue
            h = probit_condition_paths(
                base_risk, mean_h, covariance_h, int(action), branch, rng,
                auxiliary_normals=risk_auxiliary, truncation_uniforms=risk_truncation_uniforms)
            probabilities = ndtr(h)
            conditioned_risks[branch] = probabilities
            incumbent_risks = probabilities[:, incumbent_indices]
            incumbent_retention[branch] = ((incumbent_risks <= alpha)
                                            * binom.cdf(baseline.cutoff, n_validation, incumbent_risks))
        predictive_variance = np.asarray([covariances[j, action, action] + noise[action, j]
                                          for j in range(2)])
        observations = means[action] + outer_normals * np.sqrt(predictive_variance)
        utilities, incumbent_utilities, branches, incumbent_branches, branch_indices = [], [], [], [], []
        cumulative_branches = []
        action_solves = 0
        action_setup_seconds = perf_counter()-before_action
        fantasy_seconds = []
        for observation in observations:
            before_fantasy = perf_counter()
            conditional_objectives = np.stack([
                gaussian_condition_paths(
                    base_objectives[:, :, j], covariances[j], int(action), observation[j],
                    noise[action, j], rng, standard_normals=objective_auxiliary[:, j])
                for j in range(2)], axis=2)
            branch_values, incumbent_values, selected = [None, None], [None, None], [None, None]
            cumulative_values = [None, None]
            combined, incumbent_combined = 0., 0.
            for branch, mass in enumerate(masses):
                if mass == 0.:
                    continue
                answer = select_terminal(
                    conditional_objectives, conditioned_risks[branch], reference, **settings)
                action_solves += 1
                cumulative_values[branch] = float(answer.utility_trajectory[-1])
                selected[branch] = answer.indices.tolist()
                incumbent_values[branch] = expected_hypervolume_2d(
                    conditional_objectives[:, incumbent_indices], incumbent_retention[branch], reference)
                if set_scoring == "trajectory":
                    branch_values[branch] = cumulative_values[branch]
                elif set(answer.indices.tolist()) == set(baseline.indices.tolist()):
                    branch_values[branch] = incumbent_values[branch]
                else:
                    branch_values[branch] = explicit_set_utility(
                        conditional_objectives, conditioned_risks[branch], answer.indices, reference,
                        baseline.cutoff, n_validation, alpha)
                combined += mass * branch_values[branch]
                incumbent_combined += mass * incumbent_values[branch]
            utilities.append(combined)
            incumbent_utilities.append(incumbent_combined)
            branches.append(branch_values)
            incumbent_branches.append(incumbent_values)
            branch_indices.append(selected)
            cumulative_branches.append(cumulative_values)
            fantasy_seconds.append(perf_counter()-before_fantasy)
        posterior_solves += action_solves
        gains = np.asarray(utilities) - incumbent_utilities
        results.append({
            "action_index": int(action), "branch_probabilities": list(masses),
            "fantasy_objective_observations": observations.tolist(),
            "branch_utilities": branches, "branch_selected_indices": branch_indices,
            "incumbent_branch_utilities": incumbent_branches,
            "greedy_cumulative_branch_utilities": cumulative_branches,
            "posterior_utilities": utilities, "incumbent_posterior_utilities": incumbent_utilities,
            "decision_gains": gains.tolist(), "kg": float(np.mean(utilities) - baseline_utility),
            "paired_gain": float(gains.mean()), "kg_standard_error": _outer_standard_error(utilities),
            "paired_gain_standard_error": _outer_standard_error(gains),
            "action_setup_seconds": action_setup_seconds, "fantasy_seconds": fantasy_seconds,
            "posterior_terminal_solves": action_solves, "seconds": perf_counter() - before_action,
        })
    return {
        "baseline_utility": baseline_utility, "baseline_indices": baseline.indices.tolist(),
        "validation_cutoff": int(baseline.cutoff), "n_paths": n_paths, "n_fantasies": n_fantasies,
        "actions": results, "joint_draw_seconds": joint_draw_seconds, "baseline_seconds": baseline_seconds,
        "posterior_terminal_solves": posterior_solves, "total_seconds": perf_counter() - started,
        "new_physical_calls": 0,
        "set_scoring": set_scoring,
        "interpretation": "Raw KG and fixed-incumbent paired gain are finite-inner-sample diagnostics. MCSE describes conditional outer variation only; no finite-sample tower identity or correction of terminal-optimization bias is asserted.",
    }
