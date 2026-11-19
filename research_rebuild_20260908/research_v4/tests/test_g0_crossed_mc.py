"""Focused checks for the crossed continuous-G numerical diagnostic."""

import numpy as np
import pytest

from research_v4.diagnose_g0_crossed_mc import (
    EVALUATION_SEED, FANTASY_SEEDS, SELECTION_SEEDS,
    assert_crossed_controls, crossed_differences)
from research_v4.g0_continuous_kg_pilot import paired_path_contrast


def test_fixed_action_contrast_uses_paired_paths_and_signed_order():
    paths = {314: np.array([2., 4., 8.]), 276: np.array([1., 3., 4.])}
    comparison = paired_path_contrast(paths, 314, 276)
    assert comparison["difference"] == pytest.approx(2.)
    assert comparison["paired_mcse"] == pytest.approx(1.)
    assert paired_path_contrast(paths, 276, 314)["difference"] == pytest.approx(-2.)


def test_crossed_differences_hold_one_random_layer_fixed():
    assert len(set((*SELECTION_SEEDS, *FANTASY_SEEDS, EVALUATION_SEED))) == 5
    seeds = ((2026092812, 2026092823, 1.),
             (2026092812, 2026092824, 3.),
             (2026092813, 2026092823, 5.),
             (2026092813, 2026092824, 8.))
    cells = {f"{selection}_{fantasy}": {
        "evaluation": {"fixed_314_minus_276": {"difference": value}}}
        for selection, fantasy, value in seeds}
    differences = crossed_differences(cells)
    assert differences == {
        "fantasy_change_at_selection_2026092812": 2.,
        "fantasy_change_at_selection_2026092813": 3.,
        "selection_change_at_fantasy_2026092823": 4.,
        "selection_change_at_fantasy_2026092824": 5.,
    }
    baselines, fantasies = {}, {}
    def selection(baseline, observation):
        return {"baseline_indices": baseline, "baseline_utility": 1.,
                "actions": [{"action_index": 314,
                             "fantasy_objective_observations": [[observation, 0.]],
                             "fantasy_g_observations": [observation]}]}
    for row_seed, column_seed, baseline, observation in (
            (12, 13, [1, 2], 3.), (12, 14, [1, 2], 4.),
            (13, 13, [2, 3], 3.), (13, 14, [2, 3], 4.)):
        assert_crossed_controls(selection(baseline, observation), row_seed,
                                column_seed, baselines, fantasies)
    with pytest.raises(RuntimeError, match="selection paths changed"):
        assert_crossed_controls(selection([1, 3], 4.), 12, 14, baselines, fantasies)
