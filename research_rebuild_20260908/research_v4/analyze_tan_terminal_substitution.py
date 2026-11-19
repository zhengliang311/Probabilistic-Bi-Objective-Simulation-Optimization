"""Post hoc fixed-pool target/risk attribution for saved Tan action-allocation arms.

Analytic truth changes only hypothetical terminal selection in this diagnostic;
it never changes the saved search or produces a simulator response.
"""

import argparse
from pathlib import Path

import numpy as np
from scipy.special import ndtr

from .analyze_tan_action_allocation import _check_arm
from .analyze_tan_prospective_panel import (
    _expected_true_retained_ratio, _read, _resolve, SAVED_CALLS,
)
from .candidates import draw_joint
from .fixed_search import _arrays, write_json
from .profile_saved_sequential_kg import prepare_saved_acquisition
from .terminal import greedy_terminal_selection, hypervolume_2d
from .terminal_archive import replace_terminal_archive


def _arm(source, problem, seed, rule, saved):
    protocol, _, benchmark = _check_arm(source, problem, seed, rule)
    state = prepare_saved_acquisition(source, expected_calls=SAVED_CALLS)
    config = state["config"]
    archive, _, counts, means, _, violations = _arrays(
        state["statistics"], benchmark.domain)
    proposal = replace_terminal_archive(
        state["proposal"], benchmark.domain, archive, means,
        violations / counts, state["objectives"], state["risk"],
        alpha=protocol["alpha"], archive_cap=config.archive_cap)
    pool = proposal.pool_designs
    x = proposal.normalized
    reference = np.asarray(protocol["reference"], dtype=float)
    alpha = protocol["alpha"]
    objective_paths = np.stack([
        draw_joint(model, x, state["rngs"]["terminal"], 128)
        for model in state["objectives"]], axis=2)
    risk_paths = ndtr(draw_joint(
        state["risk"], x, state["rngs"]["terminal"], 128, risk=True))
    true_objectives = np.asarray([benchmark.mean_response(p)[:2] for p in pool])
    true_risks = np.asarray([benchmark.violation_probability(p) for p in pool])
    true_front = [benchmark.mean_response(p)[:2]
                  for p in benchmark.reference_designs()]
    front_hv = hypervolume_2d(true_front, reference)
    true_objective_paths = np.broadcast_to(true_objectives, objective_paths.shape)
    true_risk_paths = np.broadcast_to(true_risks, risk_paths.shape)
    settings = dict(max_selected=config.max_selected,
                    n_validation=config.validation_replications,
                    alpha=alpha, delta=config.delta)
    choices = {
        "model": (objective_paths, risk_paths),
        "risk_truth_only": (objective_paths, true_risk_paths),
        "objective_truth_only": (true_objective_paths, risk_paths),
        "both_truth": (true_objectives[None, :, :], true_risks[None, :]),
    }
    results = {}
    for name, (objectives, risks) in choices.items():
        selected = greedy_terminal_selection(objectives, risks, reference,
                                             **settings)
        indices = np.asarray(selected.indices, dtype=int)
        results[name] = {
            "expected_true_safe_validated_hv_ratio":
                _expected_true_retained_ratio(
                    true_objectives, true_risks, indices, reference, front_hv,
                    selected.cutoff, config.validation_replications, alpha),
            "true_unsafe_selected": int(np.count_nonzero(true_risks[indices] > alpha)),
            "designs": [list(pool[int(i)]) for i in indices],
        }
    for name, expected in (
        ("model", saved["model_terminal"]),
        ("both_truth", saved["true_oracle_greedy_terminal"]),
    ):
        actual = results[name]
        np.testing.assert_allclose(
            actual["expected_true_safe_validated_hv_ratio"],
            expected["expected_true_safe_validated_hv_ratio"],
            rtol=1e-11, atol=1e-13)
        if actual["designs"] != expected["designs"]:
            raise ValueError(f"{source}: {name} saved selection differs")
    return results


def analyze(manifest, saved_analysis, output):
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    entries = _read(manifest)["pairs"]
    saved = {(row["problem"], row["seed"]): row
             for row in _read(saved_analysis)["pairs"]}
    if len(entries) != 6 or len(saved) != 6:
        raise ValueError("expected six saved pairs")
    rows = []
    for entry in entries:
        key = (entry["problem"], entry["seed"])
        if key not in saved:
            raise ValueError(f"missing saved pair {key}")
        arms = {}
        for rule in ("baseline", "explore"):
            source = _resolve(entry[rule])
            arms[rule] = _arm(source, *key, rule, saved[key][rule])
        rows.append({"problem": key[0], "seed": key[1], **arms})
    result = {"new_physical_responses": 0, "pairs": rows,
              "interpretation": "Fixed-pool analytic-truth substitutions are post hoc attribution, not usable search or terminal decisions. Single-side effects need not add to the both-truth result."}
    write_json(output, result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("saved_analysis", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = analyze(args.manifest, args.saved_analysis, args.output)
    print(f"analyzed {len(result['pairs'])} pairs; new physical responses: 0")


if __name__ == "__main__":
    main()
