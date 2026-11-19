"""Rank-matched crossing must retain the saved weighted fantasy design."""

import numpy as np

from research_v4 import diagnose_tan_action_mc_v413 as v413
from research_v4 import diagnose_tan_action_mc_v414 as diagnostic


def test_rank_cross_preserves_source_marginals_and_within_stratum_order():
    source = {label: v413.weighted_fantasy_draws(label)
              for label in ("F4", "F5")}
    originals = {
        label: {key: value.copy() for key, value in draw.items()}
        for label, draw in source.items()}
    crosses = diagnostic.cross_batches(source)
    for label, (y_label, g_label) in diagnostic.CROSSES.items():
        crossed = crosses[label]
        y, g = source[y_label], source[g_label]
        np.testing.assert_array_equal(
            crossed["objective_normals"], y["objective_normals"])
        np.testing.assert_array_equal(
            crossed["objective_source_indices"], np.arange(16))
        np.testing.assert_array_equal(
            np.sort(crossed["risk_source_indices"]), np.arange(16))
        np.testing.assert_array_equal(
            crossed["risk_normals"], g["risk_normals"][
                crossed["risk_source_indices"]])
        np.testing.assert_array_equal(
            crossed["risk_uniforms"], g["risk_uniforms"][
                crossed["risk_source_indices"]])
        np.testing.assert_array_equal(
            crossed["fantasy_weights"], y["fantasy_weights"])
        for stratum, expected_count, expected_mass in ((0, 12, .95), (1, 4, .05)):
            y_indices = np.flatnonzero(y["stratum_by_fantasy"] == stratum)
            g_indices = np.flatnonzero(g["stratum_by_fantasy"] == stratum)
            assert len(y_indices) == len(g_indices) == expected_count
            np.testing.assert_array_equal(
                crossed["stratum_by_fantasy"][y_indices], stratum)
            np.testing.assert_array_equal(
                np.sort(crossed["risk_normals"][y_indices]),
                np.sort(g["risk_normals"][g_indices]))
            y_sorted = y_indices[np.argsort(
                y["risk_normals"][y_indices], kind="stable")]
            g_sorted = g_indices[np.argsort(
                g["risk_normals"][g_indices], kind="stable")]
            np.testing.assert_array_equal(
                crossed["risk_source_indices"][y_sorted], g_sorted)
            assert np.isclose(
                crossed["fantasy_weights"][y_indices].sum(), expected_mass)
    for label in source:
        for key in source[label]:
            np.testing.assert_array_equal(source[label][key], originals[label][key])
