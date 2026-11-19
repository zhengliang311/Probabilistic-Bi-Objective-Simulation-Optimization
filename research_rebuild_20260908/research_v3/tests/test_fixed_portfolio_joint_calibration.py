from fractions import Fraction as F
from types import SimpleNamespace

import numpy as np

from research_v3 import fixed_portfolio_joint_calibration as core
from research_v3.certified_numeric import Interval as I


def test_fixed_content_and_rank_use_outward_allowance():
    p = core.fixed_parameters()
    assert (p['samples'], p['order_statistic']) == (131072, 125305)
    assert F(p['calibration_error_exact']) == F(1, 9000)
    content, epsilon = F(p['conditional_content_exact']), F(p['hoeffding_error_upper_exact'])
    assert content == F(8550, 8999)
    assert F(125304, 131072) < content+epsilon <= F(125305, 131072)
    assert F(p['order_content_lower_exact']) >= content
    assert F(p['marginal_coverage_lower_exact']) == F(19, 20)


def test_small_pivot_sign_radius_and_margin_enclosures():
    covariance = [[F(i == j) for j in range(6)] for i in range(6)]
    features = [(1, 0, 0, 0, 0, 0), (1, 1, 0, 0, 0, 0)]
    h, scales = [F(1), F(2)], [F(1, 2), F(3, 4)]
    geometry = core.prepare_geometry(covariance, features, h, scales, core.Z_HIGH)
    z = np.array([[2., -1., 0., 0., 0., 0.], [-1., 3., 0., 0., 0., 0.], [0., 0., 0., 0., 0., 0.]])
    q = np.array([2337., 4*2337., 2337./4])
    lo, hi = core.pivot_bounds(z, q, geometry, degrees=2337)
    for i in range(3):
        radius = (I.point(F(q[i]))/2337).sqrt()
        values = []
        for phi, v, s in zip(features, h, scales):
            numerator = -sum((I.point(F(value))*p for value, p in zip(z[i], phi)), I.point(0))
            values.append((numerator + core.Z_HIGH*s*(1-radius))/(I.point(v).sqrt()*radius))
        assert F(lo[i]) <= max(F(value.lo) for value in values)
        assert F(hi[i]) >= max(F(value.hi) for value in values)
    margins = core.margin_intervals(scales, h, F(3, 2))
    exact_first = core.Z_HIGH*scales[0]+F(3, 2)
    assert F(margins[0].lo) <= exact_first <= F(margins[0].hi)
    assert (F(margins[1].lo)-core.Z_HIGH*scales[1])**2 <= F(9, 4)*h[1]
    assert (F(margins[1].hi)-core.Z_HIGH*scales[1])**2 >= F(9, 4)*h[1]


def test_calibrate_keeps_fixed_size_rank_and_Q_then_Z_without_sampling(monkeypatch):
    calls = []
    geometry = SimpleNamespace(d=np.zeros((2, 6)), diagnostics={'fixture': True})
    monkeypatch.setattr(core, 'prepare_geometry', lambda *args: geometry)
    class Fake:
        def chisquare(self, degrees, size):
            calls.append(('Q', degrees, size))
            return np.broadcast_to(2337., (size,))
        def standard_normal(self, shape):
            calls.append(('Z', shape))
            return np.broadcast_to(0., shape)
    monkeypatch.setattr(core.np.random, 'Generator', lambda bitgen: Fake())
    def bounds(z, q, prepared, degrees):
        assert degrees == 2337 and prepared is geometry
        assert z.shape == (131072, 6) and q.shape == (131072,)
        return np.broadcast_to(1., (131072,)), np.broadcast_to(2., (131072,))
    monkeypatch.setattr(core, 'pivot_bounds', bounds)
    result = core.calibrate([], [], [], [], (41, 33))
    assert calls == [('Q', 2337, 131072), ('Z', (131072, 6))]
    assert result['order_statistic'] == 125305
    assert result['critical_lower_exact'] == '1' and result['critical_upper_exact'] == '2'
    assert result['critical_interval_width_exact'] == '1'
    assert result['counts']['direction_projections_computed'] == 262144
    assert result['counts']['new_simulation_evaluations'] == 0
