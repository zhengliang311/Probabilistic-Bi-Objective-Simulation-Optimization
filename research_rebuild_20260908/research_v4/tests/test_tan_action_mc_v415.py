"""Fixed joint fantasy construction and saved-state numerical boundary."""

import numpy as np
import pytest
from scipy.special import ndtr

from research_v4 import diagnose_tan_action_mc_v415 as diagnostic


def test_joint_quadrature_reuses_two_objective_draws_at_each_fixed_g_node():
    first = diagnostic.quadrature_fantasies("RZDT1", "Y0")
    repeated = diagnostic.quadrature_fantasies("RZDT1", "Y0")
    other_stream = diagnostic.quadrature_fantasies("RZDT1", "Y1")
    assert all(np.array_equal(first[key], repeated[key]) for key in first)
    assert not np.array_equal(
        first["objective_normals"], other_stream["objective_normals"])
    assert np.array_equal(first["risk_normals"], other_stream["risk_normals"])
    np.testing.assert_array_equal(first["objective_draw_index_by_fantasy"],
                                  np.tile([0, 1], 16))
    np.testing.assert_array_equal(first["risk_node_index_by_fantasy"],
                                  np.repeat(np.arange(16), 2))
    for node in range(16):
        np.testing.assert_array_equal(first["objective_normals"][2*node:2*node+2],
                                      first["objective_normals"][:2])
        assert first["risk_normals"][2*node] == first["risk_normals"][2*node+1]
    expected_u = np.r_[.95*(np.arange(12)+.5)/12,
                       .95+.05*(np.arange(4)+.5)/4]
    np.testing.assert_allclose(first["risk_uniforms"], np.repeat(expected_u, 2))
    np.testing.assert_allclose(ndtr(first["risk_normals"]),
                               first["risk_uniforms"])
    np.testing.assert_allclose(first["fantasy_weights"],
                               np.r_[np.full(24, .95/24), np.full(8, .05/8)])
    assert np.isclose(first["fantasy_weights"].sum(), 1.)


def test_reference_batches_cover_each_constraint_stratum_once():
    first = diagnostic.reference_fantasies("RZDT2", "F0")
    repeated = diagnostic.reference_fantasies("RZDT2", "F0")
    second = diagnostic.reference_fantasies("RZDT2", "F1")
    assert all(np.array_equal(first[key], repeated[key]) for key in first)
    np.testing.assert_array_equal(
        np.sort(first["stratum_index_by_fantasy"]), np.arange(64))
    stratum = np.floor(64*first["risk_uniforms"]).astype(int)
    np.testing.assert_array_equal(stratum, first["stratum_index_by_fantasy"])
    np.testing.assert_allclose(ndtr(first["risk_normals"]),
                               first["risk_uniforms"])
    np.testing.assert_allclose(first["fantasy_weights"], np.full(64, 1/64))
    assert not np.array_equal(first["objective_normals"],
                              second["objective_normals"])
    assert not np.array_equal(first["risk_uniforms"],
                              second["risk_uniforms"])


@pytest.mark.skipif(
    not (diagnostic.SOURCE_ROOT / "completion.json").exists(),
    reason="saved Tan response panel is absent")
def test_three_saved_b160_states_rebuild_without_call160_response():
    for problem, expected_pool in (("RZDT1", 314), ("RZDT2", 314),
                                   ("RZDT5", 309)):
        state = diagnostic.prepare_state(diagnostic.SOURCE_ROOT, problem)
        assert state["pool"] == state["original"]["candidate_pool"]
        assert len(state["parameters"]["action_indices"]) == 16
        assert len(state["pool"]) == expected_pool
        assert state["original"]["calls_before"] == 159
