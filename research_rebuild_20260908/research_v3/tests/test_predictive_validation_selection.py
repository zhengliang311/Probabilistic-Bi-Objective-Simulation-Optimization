from fractions import Fraction as F
from itertools import combinations, product

import numpy as np

from research_v3 import predictive_validation_selection as core


def area(objectives, keys):
    points = sorted(tuple(map(F, objectives[k])) for k in keys)
    total, last_x, best_y = F(0), F(0), F(1)
    for x, y in points:
        total += (x-last_x)*(1-best_y)
        last_x, best_y = x, min(best_y, y)
    return total+(1-last_x)*(1-best_y)


def mean_area(objectives, accepted, keys):
    return sum((area(objectives, [k for k in keys if row[k]]) for row in accepted), F(0))/len(accepted)


def test_exact_subset_areas_and_every_greedy_step_match_brute_force():
    objectives = [('1/9', '2/3'), ('1/3', '1/3'), ('2/3', '1/9'),
                  ('1/3', '1/3'), ('1', '0')]
    accepted = np.array(list(product((False, True), repeat=5)) + [(True, True, False, True, False)]*7)
    for size in range(4):
        for keys in combinations(range(5), size):
            sample, denominator = core.sample_hv(objectives, accepted, keys)
            assert sample.dtype == np.int64
            assert [F(int(v), denominator) for v in sample] == [area(objectives, [k for k in keys if row[k]]) for row in accepted]
            assert core.empirical_hv(objectives, accepted, keys) == mean_area(objectives, accepted, keys)
    selected, value, gains = core.greedy_expected_hv(objectives, accepted)
    prefix, previous, expected_gains = (), F(0), []
    for key in selected:
        candidates = [(mean_area(objectives, accepted, prefix+(k,))-previous, k) for k in range(5) if k not in prefix]
        gain, best = min(candidates, key=lambda x: (-x[0], x[1]))
        assert key == best and gain > 0
        prefix += (key,)
        previous += gain
        expected_gains.append(gain)
    assert gains == tuple(expected_gains)
    assert value == previous == mean_area(objectives, accepted, selected)


def test_zero_gain_empty_and_smallest_key_ties():
    objective = [('1/3', '1/3'), ('1/3', '1/3'), ('1', '0')]
    a = np.ones((4, 3), dtype=bool)
    assert core.greedy_expected_hv(objective, a) == ((0,), F(4, 9), (F(4, 9),))
    assert core.greedy_expected_hv(objective, np.zeros_like(a)) == ((), F(0), ())
    assert core.greedy_expected_hv(objective, a, capacity=0) == ((), F(0), ())
    assert core.empirical_hv(objective, a, ()) == 0
    assert core.greedy_expected_hv([], np.empty((4, 0), dtype=bool)) == ((), F(0), ())


def test_shared_draw_covariance_direction_and_degrees(monkeypatch):
    z = np.vstack((np.eye(6), -np.eye(6)))*np.sqrt(6)
    calls = []
    class Fake:
        def chisquare(self, degrees, size):
            calls.append(('chi', degrees, size))
            return np.full(size, degrees, dtype=float)
        def standard_normal(self, shape):
            calls.append(('normal', shape))
            return z
    monkeypatch.setattr(core.np.random, 'Generator', lambda bitgen: Fake())
    beta = np.arange(6)/10
    covariance = np.diag(np.arange(1, 7)) + np.ones((6, 6))/5
    predicted, scales = core.draw_validation_predictive(beta, 776, covariance, 12, (41, 7))
    centered = predicted-beta
    np.testing.assert_allclose(centered.T@centered/12, covariance, rtol=2e-15, atol=2e-15)
    np.testing.assert_array_equal(scales, np.ones(12))
    assert calls == [('chi', 776, 12), ('chi', 2337, 12), ('normal', (12, 6))]
    features = np.array([[1, 1, 0, 0, 0, 0], [1, 1, 0, 0, 0, 0]])
    accepted = core.acceptance(features, [0, 0], [.2, .2], predicted, scales)
    np.testing.assert_array_equal(accepted[:, 0], accepted[:, 1])
    np.testing.assert_array_equal(accepted[:, 0], predicted[:, 0]+predicted[:, 1]+.2 <= 0)


def test_qs_scales_both_parameters_and_qv_only_validation_scale(monkeypatch):
    class Fake:
        def chisquare(self, degrees, size):
            return np.array([776/4, 776*4]) if degrees == 776 else np.array([2337*4, 2337/4])
        def standard_normal(self, shape):
            return np.ones(shape)
    monkeypatch.setattr(core.np.random, 'Generator', lambda bitgen: Fake())
    beta, scale = core.draw_validation_predictive(np.zeros(6), 776, np.eye(6), 2, (41, 8))
    np.testing.assert_array_equal(beta, np.array([[2]*6, [.5]*6]))
    np.testing.assert_array_equal(scale, [4, .25])
