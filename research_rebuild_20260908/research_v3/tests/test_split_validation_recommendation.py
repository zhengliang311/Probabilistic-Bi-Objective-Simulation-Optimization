from decimal import Decimal
from fractions import Fraction as F
import inspect

from research_v3.certified_numeric import Interval as I
from research_v3.regression_information import RegressionPublicProblem
from research_v3.split_validation_recommendation import select_portfolio, validate_portfolio


def public(n=4, scales=None):
    return RegressionPublicProblem(
        features=((1, 0, 0, 0, 0, 0),) * n, offsets=(0,) * n,
        scales=scales or (1,) * n,
        objectives=tuple((F(k, 4), F(3-k, 4)) for k in range(n)))


def snapshot(location, sse):
    location = location if isinstance(location, I) else I.point(location)
    sse = sse if isinstance(sse, I) else I.point(sse)
    return {'coefficient_intervals': (location,) + (I.point(0),) * 5, 'sse': sse}


def test_selection_is_independent_of_validation_and_validation_cannot_refill():
    p, margins = public(), (I.point(1),) * 4
    selection_snapshot = snapshot(-10, 776)
    original = select_portfolio(p, selection_snapshot, margins)
    assert original['selected_keys'] == [0, 1, 2]
    assert original['eligible_count'] == original['risk_evaluations'] == 4
    assert F(original['hypervolume_exact']) == F(9, 16)
    for validation_snapshot in (snapshot(-10, 2337), snapshot(10, 2337)):
        result = validate_portfolio(p, validation_snapshot, margins, original['selected_keys'])
        assert set(result['recommended_keys']) <= set(original['selected_keys'])
        assert set(result['upper_risk_by_key']) == {'0', '1', '2'}
        assert result['risk_evaluations'] == 3
        assert select_portfolio(p, selection_snapshot, margins) == original
    assert result['recommended_keys'] == [] and result['deleted_keys'] == [0, 1, 2]
    assert tuple(inspect.signature(select_portfolio).parameters) == ('public', 'snapshot', 'margins')
    assert tuple(inspect.signature(validate_portfolio).parameters) == ('public', 'snapshot', 'margins', 'selected_keys')


def test_both_residual_degrees_and_heteroscedastic_margin_are_used_once():
    p, margins = public(2, scales=(1, 3)), (I.point(1), I.point(4))
    selected = select_portfolio(p, snapshot(-5, 4 * 776), margins)
    assert selected['selected_keys'] == [0] and selected['eligible_count'] == 1
    verified = validate_portfolio(p, snapshot(-5, 4 * 2337), margins, [0, 1])
    assert verified['recommended_keys'] == [0] and verified['deleted_keys'] == [1]
    for result, degrees in ((selected, 776), (verified, 2337)):
        lo, hi = map(F, result['noise_scale_estimate_interval'])
        assert lo <= 2 <= hi and hi - lo < F(1, 10**60)
        assert result['degrees'] == degrees
    for key, exact in (('0', -3), ('1', 3)):
        lo, hi = map(F, verified['risk_intervals_by_key'][key])
        assert lo <= exact <= hi and hi - lo < F(1, 10**60)


def test_uncertain_and_positive_risks_are_deleted_and_empty_state_is_explicit():
    p, margins = public(2), (I.point(1), I.point(3))
    validation_snapshot = snapshot(I(Decimal('-1.1'), Decimal('-.9')), 2337)
    result = validate_portfolio(p, validation_snapshot, margins, [0, 1])
    assert result['recommended_keys'] == [] and result['deleted_keys'] == [0, 1]
    assert result['ambiguous_numeric_designs_abstained'] == 1
    assert not result['numerical_abstention'] and result['status'] == 'empty_validated_portfolio'
    empty = validate_portfolio(p, validation_snapshot, margins, [])
    assert empty['risk_evaluations'] == 0 and empty['upper_risk_by_key'] == {}
    assert empty['status'] == 'empty_preselected_portfolio'
    bad_sse = snapshot(-10, I(Decimal(0), Decimal(1)))
    for output in (select_portfolio(p, bad_sse, margins), validate_portfolio(p, bad_sse, margins, [0])):
        assert output['numerical_abstention'] and output['risk_evaluations'] == 0
        assert output['status'] == 'sse_interval_not_strictly_positive'
