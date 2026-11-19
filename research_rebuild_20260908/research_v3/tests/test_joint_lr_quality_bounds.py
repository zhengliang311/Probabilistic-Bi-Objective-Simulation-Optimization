from decimal import Decimal
from fractions import Fraction as F
from functools import lru_cache
from itertools import product

import mpmath as mp

from research_v3.certified_numeric import Interval as I
from research_v3.joint_lr_quality_bounds import risk_enclosures
from research_v3.regression_information import RegressionPublicProblem, prepare_design, _slab_support


@lru_cache(None)
def context():
    rows = tuple(product((0, 1), repeat=5))
    public = RegressionPublicProblem(
        features=tuple((1, *row) for row in rows), scales=tuple(F(2, 5)+F(row[0], 50) for row in rows),
        offsets=(0,)*32, objectives=tuple((F(i, 32), F(31-i, 32)) for i in range(32)))
    return public, prepare_design(public, range(32))


def snapshot(intercept=F(-9, 20), width=F(0), sse_width=F(0)):
    coefficients = (intercept, F(1, 25), F(-1, 10), F(-3, 50), F(-3, 100), F(-1, 50))
    def enclosure(center, delta):
        return I(I.point(center-delta).lo, I.point(center+delta).hi)
    return {'coefficient_intervals': tuple(enclosure(b, width) for b in coefficients),
            'sse': enclosure(F(26), sse_width)}


def number(value):
    value = F(value)
    return mp.mpf(value.numerator)/value.denominator


def independent_slice_extrema(public, design, key, estimates, w, critical, variance):
    """Direct fixed-intercept section formula, using independent high precision."""
    b = list(map(number, estimates)); v, w, critical = map(number, (variance, w, critical))
    phi = list(map(number, public.features[key]))
    c = [[number(x) for x in row] for row in design.inverse_precision]
    d = c[0][0]
    h = sum(phi[i]*c[i][j]*phi[j] for i in range(6) for j in range(6))
    cross = sum(c[0][j]*phi[j] for j in range(6))
    perpendicular = h-cross**2/d
    radius = v*(critical+32-32*mp.log(32*v/w))-w
    left, right = map(number, public.intercept_bounds)
    distance = max(left-b[0], b[0]-right, mp.mpf(0))
    if radius < distance**2/d:
        return None
    mean = sum(x*y for x, y in zip(phi, b))
    noise = mp.sqrt(2)*mp.erfinv(mp.mpf('.8'))*number(public.scales[key])*mp.sqrt(v)
    values = []
    for sign in (-1, 1):
        face = min(right, max(left, b[0]+sign*cross*mp.sqrt(radius/h)))
        remaining = max(mp.mpf(0), radius-(face-b[0])**2/d)
        values.append(mean+cross*(face-b[0])/d+sign*mp.sqrt(max(mp.mpf(0), perpendicular)*remaining)+noise)
    return values


def test_reflection_uses_same_direction_and_reversed_intercept_bounds():
    public, design = context()
    estimates = snapshot(F(1, 10))['coefficient_intervals']
    radius = F(7)
    reflected = tuple(-b for b in estimates)
    support, _ = _slab_support(public.features[0], design.geometry[0], design.inverse_precision,
                               reflected, I.point(radius), (-public.intercept_bounds[1], -public.intercept_bounds[0]))
    with mp.workdps(100):
        expected_minimum = max(number(public.intercept_bounds[0]),
                               number(F(1, 10))-mp.sqrt(number(radius*design.inverse_precision[0][0])))
        assert number(F((-support).lo)) <= expected_minimum <= number(F((-support).hi))


def test_variance_boxes_enclose_physical_extrema_for_interval_statistics():
    public, design = context()
    for center in (F(-9, 20), F(1, 10)):
        stats = snapshot(center, F(1, 10000), F(1, 1000))
        result = risk_enclosures(public, stats, design, F(8), variance_bins=16, keys=(0, 9, 31))
        assert result['status'] == 'complete_risk_enclosures'
        assert result['support_evaluations'] == 6*result['retained_variance_bins']
        cells = result['variance_cells']
        assert F(cells[0]['left_exact']) == F(1, 2) and F(cells[-1]['right_exact']) == F(8, 5)
        assert all(a['right_exact'] == b['left_exact'] for a, b in zip(cells, cells[1:]))
        compared = 0
        with mp.workdps(100):
            for side in ('lo', 'hi'):
                b = [F(getattr(value, side)) for value in stats['coefficient_intervals']]
                w = F(getattr(stats['sse'], side))
                for variance in (F(1, 2), F(3, 4), F(1), F(5, 4), F(3, 2), F(8, 5)):
                    for row in result['rows']:
                        values = independent_slice_extrema(public, design, row['key'], b, w, 8, variance)
                        if values is not None:
                            compared += 1
                            assert number(row['risk_lower_exact']) <= values[0] <= values[1] <= number(row['risk_upper_exact'])
        assert compared >= 6


def test_interval_center_feasibility_and_empty_numeric_states_are_distinct():
    public, design = context()
    stats = snapshot()
    stats['coefficient_intervals'] = (I(Decimal('-.5'), Decimal('.5')),) + stats['coefficient_intervals'][1:]
    # Midpoint distance would falsely exclude this small-radius region, whereas
    # some enclosed centers belong to the public intercept interval.
    result = risk_enclosures(public, stats, design, F(1, 100), variance_bins=1, keys=(0,))
    assert not result['empty_parameter_intersection'] and result['retained_variance_bins'] == 1
    empty = risk_enclosures(public, snapshot(F(10)), design, F(8), variance_bins=4, keys=(0,))
    assert empty['empty_parameter_intersection'] and not empty['numerical_abstention'] and not empty['rows']
    stats['sse'] = I(Decimal(0), Decimal(1))
    unresolved = risk_enclosures(public, stats, design, F(8), keys=(0,))
    assert unresolved['numerical_abstention'] and not unresolved['empty_parameter_intersection']
    assert unresolved['radius_evaluations'] == unresolved['support_evaluations'] == 0
