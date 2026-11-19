from decimal import Decimal
from fractions import Fraction as F
import inspect

import pytest

from research_v3.certified_numeric import Interval
from research_v3.radial_recommendation import prepare_margins, recommend_from_snapshot
from research_v3.regression_information import RegressionPublicProblem, Z_PLUS


def public(n=1, capacity=3, objectives=None):
    return RegressionPublicProblem(
        features=((1, 0, 0, 0, 0, 0),) * n,
        scales=(1,) * n, offsets=(0,) * n,
        objectives=objectives or ((F(1, 2), F(1, 2)),) * n, capacity=capacity)


def snapshot(location, sse=3119):
    return {'coefficient_intervals': (Interval.point(location),) + (Interval.point(0),) * 5,
            'sse': Interval.point(sse)}


def test_square_roots_enclose_exact_margin_and_use_residual_degrees():
    problem = public()
    margin, = prepare_margins(problem, ['4'], '3')
    exact_margin = Z_PLUS + 6
    assert F(margin.lo) <= exact_margin <= F(margin.hi)
    result = recommend_from_snapshot(problem, snapshot(-20, 4 * 3119), (margin,))
    exact_risk = -20 + 2 * exact_margin
    q = F(result['risk_quantum_exact'])
    assert result['lower_risk_grid'][0] * q <= exact_risk <= result['upper_risk_grid'][0] * q
    lo, hi = map(F, result['noise_scale_estimate_interval'])
    assert lo <= 2 <= hi and lo * lo <= 4 <= hi * hi
    assert result['degrees'] == 3119 and result['budget'] == 3125


def test_adjacent_threshold_values_do_not_get_rounded_into_acceptance():
    problem = public()
    margins = prepare_margins(problem, [1], 1)
    for epsilon, accepted, ambiguous in ((-F(1, 10**50), [0], 0),
                                         (F(1, 10**50), [], 0), (F(0), [], 1)):
        result = recommend_from_snapshot(problem, snapshot(-Z_PLUS - 1 + epsilon), margins)
        assert result['accepted_keys'] == accepted
        assert result['ambiguous_numeric_designs_abstained'] == ambiguous
        assert (result['upper_risk_grid'][0] <= 0) == bool(accepted)


@pytest.mark.parametrize('capacity,keys,hv', [(1, [1], F(3, 8)),
                                             (2, [0, 2], F(1, 2)),
                                             (3, [0, 1, 2], F(9, 16))])
def test_capacity_constrained_hypervolume_selection(capacity, keys, hv):
    problem = public(4, capacity, tuple((F(i, 4), F(3-i, 4)) for i in range(4)))
    result = recommend_from_snapshot(problem, snapshot(-10), prepare_margins(problem, [1]*4, 1))
    assert result['accepted_keys'] == list(range(4))
    assert result['recommended_keys'] == keys and F(result['hypervolume_exact']) == hv


def test_statistic_interval_crossing_zero_is_numerical_abstention():
    problem = public()
    stats = snapshot(-10)
    stats['sse'] = Interval(Decimal(0), Decimal(1))
    result = recommend_from_snapshot(problem, stats, prepare_margins(problem, [1], 1))
    assert result['numerical_abstention'] and not result['empty_parameter_intersection']
    assert result['recommended_keys'] == result['upper_risk_grid'] == []


def test_wrong_degrees_are_rejected_and_interface_excludes_truth():
    problem = public()
    with pytest.raises(ValueError, match='df=3119'):
        recommend_from_snapshot(problem, snapshot(-10), prepare_margins(problem, [1], 1), degrees=3125)
    assert tuple(inspect.signature(recommend_from_snapshot).parameters) == (
        'public', 'snapshot', 'margins', 'degrees', 'quantum')


def test_coefficient_intervals_propagate_through_all_six_features():
    problem = RegressionPublicProblem(features=((1, F(1, 4), F(1, 2), F(3, 4), 1, 1),),
                                      scales=(1,), offsets=(0,), objectives=((0, 0),))
    stats = {'coefficient_intervals': (Interval(Decimal(-3), Decimal(-2)),) * 6,
             'sse': Interval.point(3119)}
    result = recommend_from_snapshot(problem, stats, prepare_margins(problem, [1], 1))
    q = F(result['risk_quantum_exact'])
    total = sum(problem.features[0])
    assert result['lower_risk_grid'][0] * q <= -3 * total + Z_PLUS + 1
    assert result['upper_risk_grid'][0] * q >= -2 * total + Z_PLUS + 1
    assert result['accepted_keys'] == [0]
