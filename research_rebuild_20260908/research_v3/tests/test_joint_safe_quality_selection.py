from fractions import Fraction as F
from itertools import combinations, product

import numpy as np

from research_v3 import joint_safe_quality_selection as core
from research_v3.tests.test_model_structure_panel_reference import portfolio_area


def test_static_integer_reference_matches_all_small_feasible_subsets():
    objectives = [('1/9', '4/5'), ('1/3', '1/2'), ('2/3', '1/9'),
                  ('1/3', '1/2'), ('4/5', '9/10'), ('1', '1')]
    prepared = core.prepare_objectives(objectives)
    masks = np.array(list(product((False, True), repeat=len(objectives))))
    values = prepared.reference_hv(masks)
    for mask, value in zip(masks, values):
        eligible = np.flatnonzero(mask).tolist()
        expected = max((portfolio_area(objectives, keys) for size in range(min(3, len(eligible))+1)
                        for keys in combinations(eligible, size)), default=F(0))
        assert F(int(value), prepared.area_denominator) == expected


def test_joint_event_excludes_unsafe_empty_quality_loss_and_zero_reference():
    objectives = [(0, F(1, 2)), (F(1, 2), 0), (F(1, 4), F(1, 4))]
    prepared = core.prepare_objectives(objectives)
    phi = np.array([[1, 0, 0, 0, 0, 0], [1, 1, 0, 0, 0, 0], [1, 0, 1, 0, 0, 0]])
    physical = [[1, 1, 1], [1, 0, 1], [1, 1, 1], [1, 1, 1], [0, 0, 0], [1, 1, 1]]
    retained = [[1, 1, 1], [1, 1, 1], [1, 0, 0], [0, 0, 0], [0, 0, 0], [1, 1, 0]]
    def coefficients(flags):
        means = np.where(flags, -1., 1.)
        return np.column_stack((means[:, 0], means[:, 1]-means[:, 0], means[:, 2]-means[:, 0], np.zeros((6, 3))))
    draws = {'beta_theta': coefficients(physical), 'beta_v': coefficients(retained),
             'sigma': np.ones(6), 'sigmahat_v': np.ones(6)}
    result = core.score_portfolios(prepared, phi, np.zeros(3), np.full(3, .1), np.full(3, .1),
                                  draws, [(0, 1, 2), (0,), (1, 2), ()])
    assert result['reference_hv_numerators'].tolist() == [13, 11, 13, 13, 0, 13]
    assert result['area_denominator'] == 16 and result['reference_zero_count'] == 1
    assert result['joint_success'][:, 0].tolist() == [True, False, False, False, False, True]
    assert result['unsafe_retention'][:, 0].tolist() == [False, True, False, False, False, False]
    assert result['empty'][:, 0].tolist() == [False, False, False, True, True, False]
    assert result['candidate_hv_numerators'][:, 0].tolist() == [13, 13, 8, 0, 0, 12]
    assert not result['joint_success'][:, 3].any() and result['empty'][:, 3].all()
    assert result['counts'] == {'physical_risk_calculations': 18, 'validation_risk_calculations': 18,
                                'reference_HV_optimizations': 6}
    restricted = core.score_portfolios(prepared, phi, np.zeros(3), np.full(3, .1), np.full(3, .1), draws, [(0,)])
    assert restricted['union_keys'] == [0] and restricted['counts']['validation_risk_calculations'] == 6
    np.testing.assert_array_equal(restricted['reference_hv_numerators'], result['reference_hv_numerators'])
    zero = core.score_portfolios(core.prepare_objectives([(1, 1)]), phi[:1], np.zeros(1),
                                 np.full(1, .1), np.full(1, .1),
                                 {k: v[:1] for k, v in draws.items()}, [(0,)])
    assert zero['reference_zero_count'] == 1
    assert not zero['empty'][0, 0] and not zero['unsafe_retention'][0, 0]
    assert not zero['joint_success'][0, 0]


def test_hierarchical_draw_order_shared_scale_and_covariances(monkeypatch):
    plus_minus = np.vstack((np.eye(6), -np.eye(6)))*np.sqrt(12)
    zs = np.vstack((plus_minus, np.zeros((12, 6))))
    zv = np.vstack((np.zeros((12, 6)), plus_minus))
    calls = []
    class Fake:
        normals = 0
        def chisquare(self, degrees, size):
            calls.append(('Q', degrees, size))
            return np.full(size, degrees*(9 if degrees == 2337 else 1), dtype=float)
        def standard_normal(self, shape):
            calls.append(('Z', shape))
            self.normals += 1
            return zs if self.normals == 1 else zv
    monkeypatch.setattr(core.np.random, 'Generator', lambda bitgen: Fake())
    cs, cv = np.diag(np.arange(1, 7))+.2, np.diag(np.arange(6, 0, -1))+.3
    result = core.draw_joint(np.zeros(6), 4*776, cs, cv, 24, (41, 35))
    theta, innovation = result['beta_theta'], result['beta_v']-result['beta_theta']
    np.testing.assert_allclose(theta.T@theta/24, 4*cs, rtol=2e-15, atol=2e-15)
    np.testing.assert_allclose(innovation.T@innovation/24, 4*cv, rtol=2e-15, atol=2e-15)
    np.testing.assert_allclose(theta.T@innovation/24, 0, atol=0)
    np.testing.assert_array_equal(result['sigma'], np.full(24, 2.))
    np.testing.assert_array_equal(result['sigmahat_v'], np.full(24, 6.))
    assert calls == [('Q', 776, 24), ('Q', 2337, 24), ('Z', (24, 6)), ('Z', (24, 6))]
