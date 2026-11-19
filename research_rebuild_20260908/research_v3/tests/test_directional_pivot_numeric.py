from fractions import Fraction as F

import numpy as np
import pytest

from research_v3.certified_numeric import Interval as I
from research_v3.directional_pivot_numeric import prepare_geometry, score_bounds, pivot_bounds


def geometry():
    # Exact L=[[2,0],[1,3]]: using L phi instead of L.T phi fails this example.
    phi = [[1, 0], [0, 1], [1, 1]]
    return prepare_geometry([[4, 2], [2, 10]], phi, [4, 10, 18], [1, 2, 1], F(5, 4))


def test_non_diagonal_cholesky_direction_and_gram():
    g = geometry()
    expected = np.array([[1, 0], [1/np.sqrt(10), 3/np.sqrt(10)], [3/np.sqrt(18), 3/np.sqrt(18)]])
    assert np.max(np.abs(g.d-expected)) < 3e-16
    assert np.max(np.abs(np.linalg.norm(g.d, axis=1)-1)) < 3e-16
    for i, (left, right) in enumerate(((2, 0), (1, 3), (3, 3))):
        for j, value in enumerate((left, right)):
            exact = I.point(value)/I.point((4, 10, 18)[i]).sqrt()
            lo, hi = F(g.d[i, j])-F(g.delta_d), F(g.d[i, j])+F(g.delta_d)
            assert lo <= F(exact.lo) <= F(exact.hi) <= hi


def test_batch_bounds_contain_interval_scores():
    g = geometry()
    zs = np.array([[0., 0.], [2.25, -1.5], [-0.125, 3.], [2e-310, -1e-309]])
    qs, cs = np.array([3119., 3100., 4000., 2000.]), [F(0), F(7, 3), F(9, 2)]
    low, high = score_bounds(zs, qs, cs, g)
    for row, (z, q) in enumerate(zip(zs, qs)):
        r = (I.point(F(q))/3119).sqrt()
        for column, c in enumerate(cs):
            exact = []
            for (a, b), h, scale in zip(((2, 0), (1, 3), (3, 3)), (4, 10, 18), (1, 2, 1)):
                root = I.point(h).sqrt()
                exact.append(-(a*I.point(F(z[0]))+b*I.point(F(z[1])))/root+
                             (F(5, 4)*scale/root)*(1-r)-c*r)
            assert F(low[row, column]) <= max(F(v.lo) for v in exact)
            assert max(F(v.hi) for v in exact) <= F(high[row, column])


def test_boundary_classification_is_conservative():
    g = prepare_geometry([[1]], [[1]], [1], [1], 1)
    low, high = score_bounds(np.array([[-2.], [-2.+1e-12], [-2.-1e-12]]), np.array([3119.]*3), [F(2)], g)
    assert low[0, 0] <= 0 <= high[0, 0]
    assert high[1, 0] < 0 < low[2, 0]
    assert (low[:, 0] <= 0).tolist() == [True, True, False]
    assert (high[:, 0] <= 0).tolist() == [False, True, False]


def test_invalid_geometry_and_actual_sample_domain_fail():
    with pytest.raises(ArithmeticError):
        prepare_geometry([[0]], [[1]], [1], [1], 1)
    with pytest.raises(TypeError):
        prepare_geometry([[1.0]], [[1]], [1], [1], 1)
    with pytest.raises(ValueError):
        score_bounds(np.zeros((1, 2)), np.array([0.]), [F(2)], geometry())


def test_pivot_bounds_contain_direct_interval_values():
    zs = np.array([[0., 0.], [2.25, -1.5], [-0.125, 3.], [7., 8.]])
    qs = np.array([3119., 3100., 4000., 2000.])
    low, high = pivot_bounds(zs, qs, geometry())
    assert low.shape == high.shape == (4,)
    for row, (z, q) in enumerate(zip(zs, qs)):
        r = (I.point(F(q))/3119).sqrt()
        values = []
        for (a, b), h, scale in zip(((2, 0), (1, 3), (3, 3)), (4, 10, 18), (1, 2, 1)):
            root = I.point(h).sqrt()
            values.append((-(a*I.point(F(z[0]))+b*I.point(F(z[1])))/root+
                           F(5, 4)*scale/root*(1-r))/r)
        assert F(low[row]) <= max(F(v.lo) for v in values)
        assert max(F(v.hi) for v in values) <= F(high[row])


def test_pivot_signed_division_and_sample_order():
    g = prepare_geometry([[1]], [[1]], [1], [1], 1)
    # R=2, with positive, zero-crossing and negative numerators; R=1/2 last.
    low, high = pivot_bounds(np.array([[-5.], [-1.], [3.], [3.]]),
                             np.array([4*3119., 4*3119., 4*3119., 3119/4]), g)
    for lower, truth, upper in zip(low, (2, 0, -2, -5), high):
        assert lower <= truth <= upper
    assert low[0] > high[1] and low[1] > high[2] and low[2] > high[3]
    assert low[1] < 0 < high[1]
