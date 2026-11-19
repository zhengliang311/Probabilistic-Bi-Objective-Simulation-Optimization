"""Targeted checks for empirical constraint-tail calibration; no simulator calls."""

import numpy as np
import pytest

from research_v4 import constraint_tail_risk as tail


def test_initial_oof_excludes_every_replication_of_held_out_design(monkeypatch):
    designs = [tuple([i] * 5) for i in range(16) for _ in range(8)]
    x = np.asarray([np.full(5, design[0] / 15) for design in designs])
    g = np.arange(len(designs), dtype=float) / len(designs)
    fit_groups = []

    class UnitModel:
        def predict(self, held_out_x):
            return {"mean": np.zeros(len(held_out_x)),
                    "noise_variance": np.ones(len(held_out_x))}

    def fit_stub(training_x, training_designs, training_g, *, residual, heteroscedastic):
        assert residual is False and heteroscedastic is True
        assert len(training_x) == len(training_designs) == len(training_g) == 96
        fit_groups.append(set(training_designs))
        return UnitModel()

    monkeypatch.setattr(tail, "fit_constraint_risk", fit_stub)
    actual = tail.initial_oof_standardized_residuals(x, designs, g)

    np.testing.assert_array_equal(actual, g)
    assert len(fit_groups) == 4
    for fold, training_designs in enumerate(fit_groups):
        expected_held_out = {tuple([i] * 5) for i in range(fold, 16, 4)}
        assert training_designs.isdisjoint(expected_held_out)
        assert len(training_designs) == 12


def test_tail_quantile_event_probability_and_prequential_append():
    calibration = np.array([0., 1., 2., 3.])
    predicted = tail.tail_predict(np.array([-2., -4.]), np.array([1., 1.]), calibration)
    np.testing.assert_allclose(predicted["quantile_95"], [.85, -1.15])
    np.testing.assert_allclose(predicted["event_probability"], [2 / 6, 1 / 6])
    assert predicted["residual_quantile_95"] == pytest.approx(2.85)
    assert predicted["residual_count"] == 4

    updated = tail.append_prequential_residual(calibration, 0., -2., 1.)
    np.testing.assert_array_equal(calibration, [0., 1., 2., 3.])
    np.testing.assert_array_equal(updated, [0., 1., 2., 3., 2.])


def test_actual_heteroscedastic_initial_fit_is_finite():
    design_vectors = [tuple(((i * k) % 16) for k in (1, 3, 5, 7, 9))
                      for i in range(16)]
    innovations = np.array([-1.5, -1., -.5, 0., .25, .5, 1., 2.])
    designs = [design for design in design_vectors for _ in range(8)]
    x = np.asarray(designs, dtype=float) / 15
    g = np.asarray([.02 * np.sin(i) + .04 * (1 + i / 16) * z
                    for i in range(16) for z in innovations])

    residuals = tail.initial_oof_standardized_residuals(x, designs, g)
    predicted = tail.tail_predict(-.04, .05, residuals)
    assert residuals.shape == (128,)
    assert np.isfinite(residuals).all()
    assert np.isfinite(predicted["quantile_95"])
    assert 0 < predicted["event_probability"] < 1
