"""Compare each saved greedy recommendation with the incumbent on selection paths."""

from copy import deepcopy

import numpy as np

from .conditional_knowledge_gradient import _outer_standard_error


def augment_with_incumbent(result):
    """Return a copied result whose actual sets win the selection-sample comparison.

    Only saved branch utilities from the original selection paths are used.
    Preserve the greedy sets and utilities separately; equal sets or utility
    ties retain the greedy recommendation. Independent evaluation is separate.
    """
    updated = deepcopy(result)
    baseline = updated["baseline_indices"]
    baseline_set = set(baseline)
    total_replacements, total_comparisons = 0, 0
    for action in updated["actions"]:
        action["branch_greedy_indices"] = deepcopy(action["branch_selected_indices"])
        action["branch_greedy_utilities"] = deepcopy(action["branch_utilities"])
        masses = action["branch_probabilities"]
        used, utilities, incumbent_utilities = [], [], []
        comparisons, replacements = 0, 0
        for selections, values, incumbent_values in zip(
                action["branch_selected_indices"], action["branch_utilities"],
                action["incumbent_branch_utilities"]):
            branch_used = [False, False]
            posterior, incumbent = 0., 0.
            for branch, mass in enumerate(masses):
                if mass == 0.:
                    continue
                comparisons += 1
                if (set(selections[branch]) != baseline_set
                        and incumbent_values[branch] > values[branch]):
                    selections[branch] = baseline.copy()
                    values[branch] = incumbent_values[branch]
                    branch_used[branch] = True
                    replacements += 1
                posterior += mass*values[branch]
                incumbent += mass*incumbent_values[branch]
            utilities.append(posterior)
            incumbent_utilities.append(incumbent)
            used.append(branch_used)
        gains = np.asarray(utilities)-incumbent_utilities
        action.update(
            branch_used_incumbent=used, incumbent_replacements=replacements,
            incumbent_comparisons=comparisons, posterior_utilities=utilities,
            incumbent_posterior_utilities=incumbent_utilities, decision_gains=gains.tolist(),
            kg=float(np.mean(utilities)-updated["baseline_utility"]), paired_gain=float(gains.mean()),
            kg_standard_error=_outer_standard_error(utilities),
            paired_gain_standard_error=_outer_standard_error(gains))
        total_replacements += replacements
        total_comparisons += comparisons
    updated.update(incumbent_replacements=total_replacements,
                   incumbent_comparisons=total_comparisons)
    return updated
