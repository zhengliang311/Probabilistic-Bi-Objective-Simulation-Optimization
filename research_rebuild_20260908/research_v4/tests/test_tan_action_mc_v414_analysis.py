"""The fixed Y/G crossing preserves each source marginal and rank pairing."""

import numpy as np
import pytest

from research_v4 import analyze_tan_action_mc_v414 as audit
from research_v4 import diagnose_tan_action_mc_v413 as old_run


def _cross(y, g):
    mapping = audit.rank_matched_indices(y, g)
    return {
        "objective_normals": y["objective_normals"].copy(),
        "risk_normals": g["risk_normals"][mapping].copy(),
        "risk_uniforms": g["risk_uniforms"][mapping].copy(),
        "stratum_by_fantasy": y["stratum_by_fantasy"].copy(),
        "fantasy_weights": y["fantasy_weights"].copy(),
        "objective_source_indices": np.arange(16),
        "risk_source_indices": mapping.copy(),
    }


def test_crossed_draws_preserve_stratified_marginals_and_match_ranks():
    y = old_run.weighted_fantasy_draws("F4")
    g = old_run.weighted_fantasy_draws("F5")
    crossed = _cross(y, g)
    mapping = audit._check_cross_draw(crossed, y, g, "Y4G5")
    np.testing.assert_array_equal(mapping, crossed["risk_source_indices"])
    for stratum in (0, 1):
        target = np.flatnonzero(y["stratum_by_fantasy"] == stratum)
        source = np.flatnonzero(g["stratum_by_fantasy"] == stratum)
        np.testing.assert_array_equal(np.sort(mapping[target]), np.sort(source))
        np.testing.assert_array_equal(
            np.sort(crossed["risk_normals"][target]),
            np.sort(g["risk_normals"][source]))
        y_order = np.argsort(y["risk_normals"][target], kind="stable")
        g_order = np.argsort(crossed["risk_normals"][target], kind="stable")
        np.testing.assert_array_equal(y_order, g_order)


def test_crossed_draw_audit_rejects_wrong_within_stratum_permutation():
    y = old_run.weighted_fantasy_draws("F4")
    g = old_run.weighted_fantasy_draws("F5")
    crossed = _cross(y, g)
    body = np.flatnonzero(crossed["stratum_by_fantasy"] == 0)
    a, b = body[:2]
    for key in ("risk_normals", "risk_uniforms", "risk_source_indices"):
        crossed[key][[a, b]] = crossed[key][[b, a]]
    with pytest.raises(ValueError, match="rank mapping"):
        audit._check_cross_draw(crossed, y, g, "Y4G5")


def test_crossed_observation_audit_separates_objective_and_constraint_sources():
    objective = {"selection": {"actions": [{
        "action_index": 7,
        "fantasy_objective_observations": [[1., 2.], [3., 4.]],
        "fantasy_g_observations": [11., 12.],
    }]}}
    constraint = {"selection": {"actions": [{
        "action_index": 7,
        "fantasy_objective_observations": [[5., 6.], [7., 8.]],
        "fantasy_g_observations": [21., 22.],
    }]}}
    crossed = {"selection": {"actions": [{
        "action_index": 7,
        "fantasy_objective_observations": [[1., 2.], [3., 4.]],
        "fantasy_g_observations": [22., 21.],
    }]}}
    audit._check_observations(crossed, objective, constraint, [1, 0], "test")
    crossed["selection"]["actions"][0]["fantasy_g_observations"][0] = 21.
    with pytest.raises(ValueError, match="fantasy observations"):
        audit._check_observations(crossed, objective, constraint, [1, 0], "test")
