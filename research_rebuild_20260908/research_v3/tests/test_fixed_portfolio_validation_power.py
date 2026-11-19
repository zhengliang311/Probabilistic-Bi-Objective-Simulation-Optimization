from fractions import Fraction as F

import numpy as np
import pytest

from research_v3 import fixed_portfolio_validation_power as core


def test_fixed_nonunit_variance_and_covariance_direction(monkeypatch):
    z = np.vstack((np.eye(6), -np.eye(6))) * np.sqrt(6)
    q = 2337 * np.linspace(1, 4, 12)
    calls = []
    class Fake:
        def chisquare(self, degrees, size):
            calls.append(('Q', degrees, size))
            return q
        def standard_normal(self, shape):
            calls.append(('Z', shape))
            return z
    monkeypatch.setattr(core.np.random, 'Generator', lambda bitgen: Fake())
    truth = np.arange(6) / 10
    covariance = np.diag(np.arange(1, 7)) + np.ones((6, 6)) / 5
    beta, sigma = core.draw_validation_statistics(truth, F(9, 4), covariance, 12, (41, 32))
    centered = beta-truth
    np.testing.assert_allclose(centered.T @ centered / 12, 2.25*covariance,
                               rtol=2e-15, atol=2e-15)
    np.testing.assert_allclose(sigma, np.sqrt(2.25*q/2337), rtol=0, atol=0)
    assert calls == [('Q', 2337, 12), ('Z', (12, 6))]


def test_all_patterns_count_partial_success_and_exact_quality_boundary():
    objectives = [(0, F(1, 2)), (F(1, 2), 0), (F(1, 4), F(1, 4))]
    accepted = np.array([[bool(mask & (1 << j)) for j in range(3)]
                         for mask in range(8) for _ in range(mask + 1)])
    outcome = core.outcome_counts(objectives, accepted, F(5, 6))
    expected = [F(0), F(1, 2), F(1, 2), F(3, 4), F(9, 16), F(11, 16), F(11, 16), F(13, 16)]
    assert list(map(F, outcome['pattern_hv_exact'])) == expected
    assert outcome['acceptance_pattern_counts'] == list(range(1, 9))
    assert outcome['quality_patterns'] == [3, 7]
    assert outcome['quality_count'] == 12 > outcome['all_retained_count'] == 8
    assert outcome['empty_count'] == 1 and outcome['retained_size_counts'] == [1, 10, 17, 8]
    assert F(outcome['mean_HV_exact']) == sum(value*(mask+1) for mask, value in enumerate(expected))/36
    # A change below binary64 resolution must still remove the boundary subset.
    stricter = core.outcome_counts(objectives, accepted, F(5, 6)+F(1, 10**20))
    assert stricter['quality_patterns'] == [7] and stricter['quality_count'] == 8


def test_full_retention_precondition_and_empty_outcomes():
    objectives = [(0, F(1, 2))]
    out = core.outcome_counts(objectives, np.array([[False], [False], [True]]), F(1, 2))
    assert out['quality_count'] == out['all_retained_count'] == 1
    assert out['empty_count'] == 2 and out['retained_size_counts'] == [2, 1]
    with pytest.raises(ValueError, match='full fixed portfolio'):
        core.outcome_counts(objectives, np.ones((2, 1), dtype=bool), F(1))
