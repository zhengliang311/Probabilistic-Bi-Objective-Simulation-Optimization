"""Local numerical regression against the retained 168-response experiment."""

from pathlib import Path
from time import perf_counter

import numpy as np
import pytest
from threadpoolctl import threadpool_limits

from research_v4.conditional_knowledge_gradient import conditional_path_kg
from research_v4.diagnose_terminal_numeric_equivalence import _clone, compare_arms
from research_v4.incumbent_policy import augment_with_incumbent
from research_v4.prefix_utility_evaluation import evaluate_policy_prefixes
from research_v4.profile_saved_sequential_kg import prepare_saved_acquisition, read
from research_v4.terminal import greedy_terminal_selection_active


# The saved arm B used one BLAS thread. Match that numerical environment for
# fitted covariance/eigenvector replay, then restore the caller's thread count.
@threadpool_limits.wrap(limits=1, user_api="blas")
def test_saved_168_state_active_matches_full_pool_explicit():
    root = Path(__file__).resolve().parents[2]
    source = root / "outputs/tan_sequential_kg_zero_fallback_20260926_01"
    reference = root / "outputs/tan_terminal_numeric_equivalence_20260926_01/arm_B.json"
    if not reference.exists() or not (source / "checkpoint.json").exists():
        pytest.skip("The local saved 168-response experiment is unavailable.")
    previous = read(reference)
    state = prepare_saved_acquisition(source)
    config, proposal = state["config"], state["proposal"]
    predictions = [model.predict(proposal.normalized) for model in state["objectives"]]
    risk = state["risk"].predict(proposal.normalized, covariance=True)
    labels = {row["action_index"]: row["type"] for row in previous["selection"]["actions"]}
    parameters = dict(
        objective_means=np.column_stack([row["mean"] for row in predictions]),
        objective_covariances=np.stack([row["covariance"] for row in predictions]),
        noise_variances=np.column_stack([row["noise_variance"] for row in predictions]),
        risk_mean=risk["latent_mean"], risk_covariance=risk["covariance"],
        action_indices=np.asarray(list(labels)), reference=state["protocol"]["reference"])
    settings = dict(max_selected=config.max_selected, n_validation=config.validation_replications,
                    alpha=state["protocol"]["alpha"], delta=config.delta)
    started = perf_counter()
    selection = conditional_path_kg(
        **parameters, rng=_clone(state["rngs"]["selection"]),
        fantasy_rng=_clone(state["rngs"]["fantasy"]),
        n_paths=config.selection_paths, n_fantasies=config.fantasies,
        set_scoring="explicit", terminal_selector=greedy_terminal_selection_active, **settings)
    for row in selection["actions"]:
        row["type"] = labels[row["action_index"]]
    selection = augment_with_incumbent(selection)
    saved = {**{key: value for key, value in selection.items() if key != "actions"},
             "actions_ranked": selection["actions"]}
    evaluation = evaluate_policy_prefixes(
        **parameters, saved_calculation=saved, rng=_clone(state["rngs"]["evaluation"]),
        prefixes=(config.fantasies,), n_paths=config.evaluation_paths, **settings)
    comparison = compare_arms(previous, {"selection": selection, "evaluation": evaluation})
    assert comparison["baseline_indices_identical"]
    assert comparison["baseline_utility_difference"] == 0.
    for field in ("greedy_branch_index_mismatches", "actual_branch_index_mismatches",
                  "incumbent_flag_mismatches", "maximum_branch_greedy_value_difference"):
        assert comparison[field] == 0, comparison
    assert comparison["all_six_evaluation_fields_exact"], comparison
    assert comparison["rankings_identical"] and comparison["paired_winner_identical"]
    print(f"Saved 168-state B/C exact regression: {perf_counter()-started:.3f}s, "
          f"{selection['posterior_terminal_solves']} branches, zero physical calls.")
