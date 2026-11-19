from decimal import Decimal, localcontext
from fractions import Fraction as F
import math

import pytest

from research_v3.location_scale_reference import LocationScaleReferenceLearner, ParameterBox


def _model(count=8, **kwargs):
    settings = dict(theta_bounds=(F(-1, 5), F(1, 5)),
                    variance_multiplier_bounds=(F(1, 2), F(2)), max_boxes=32, max_profile_evaluations=128)
    settings.update(kwargs)
    return LocationScaleReferenceLearner((F(0),) * count, (F(1, 10),) * count,
        tuple((F(key + 1, count + 2), F(count + 1 - key, count + 2)) for key in range(count)), **settings)


def test_initial_full_cover_and_budget_exhaustion_keep_unresolved_regions():
    model = _model(max_boxes=1, max_profile_evaluations=1)
    assert model.outer_boxes == (model.domain,)
    prepared = model.prepare(0)
    assert prepared["prediction_variance_multiplier"] == "1"
    assert prepared["prediction_location"] == "0"
    with pytest.raises(RuntimeError):
        model.prepare(1)
    model.observe_interval(0, F(0), F(1, 10000))
    assert model.outer_boxes == (model.domain,)
    assert model.state()["last_update_work"]["profile_evaluations"] <= 1
    assert model.state()["last_update_work"]["profile_budget_exhausted"]
    with pytest.raises(ValueError):
        model.prepare(0)


def test_profile_global_minimum_and_log_one_exact_case():
    model = LocationScaleReferenceLearner((F(0),) * 2, (F(1),) * 2, ((F(1, 3), F(1, 3)),) * 2,
        theta_bounds=(F(-1), F(1)), variance_multiplier_bounds=(F(1, 2), F(3)), max_boxes=4, max_profile_evaluations=16)
    for key, observation in enumerate((F(1), F(-1))):
        model.prepare(key)
        model.observe_interval(key, observation, F(0))
    assert model.profile_lower_bound(model.domain) == F(-3, 2)
    box = ParameterBox(F(-1), F(1), F(2), F(3))
    lower = model.profile_lower_bound(box)
    with localcontext() as context:
        context.prec = 120
        reference = Decimal(2).ln() - 2
        actual = Decimal(lower.numerator) / Decimal(lower.denominator)
        assert actual <= reference
        assert reference - actual < Decimal("1e-65")


def test_exact_observation_error_statistics_include_variance_uncertainty():
    model = _model(max_boxes=1, max_profile_evaluations=1)
    radius, midpoint = F(1, 1000), F(1, 20)
    model.prepare(0)
    model.observe_interval(0, midpoint, radius)
    stats = model.state()["statistics"]
    # Domain theta +-1/5, v in [1/2,2], relative variance 1/100.
    expected = radius * (F(1, 4) / F(1, 2) + F(1, 20)) / F(1, 100)
    expected += radius**2 * 1 / (2 * F(1, 100))
    assert F(stats["rounding_error_bound"]) == expected
    assert F(model.prepare(1)["prediction_location"]) == midpoint
    with pytest.raises(TypeError):
        model.observe_interval(1, 0.0, F(0))


def test_complete_continuous_diagonal_sublevel_is_never_lost():
    model = _model()
    def identity(box):
        return tuple(box["theta_bounds"] + box["variance_multiplier_bounds"])
    reconstructed = {identity(model.domain.as_dict())}
    for key in range(6):
        model.prepare(key)
        state = model.observe_interval(key, F(0), F(0))
        for operation in state["last_cover_operations"]:
            if operation["operation"] == "split":
                reconstructed.remove(identity(operation["parent"]))
                reconstructed.update(identity(box) for box in operation["children"])
            else:
                reconstructed.remove(identity(operation["box"]))
                assert F(operation["lower_bound"]) > 3
                assert 1 <= operation["historical_time_index"] <= key + 1
        assert reconstructed == {identity(box) for box in state["outer_boxes"]}
        assert len(model.outer_boxes) <= model.max_boxes
        assert model.state()["last_update_work"]["profile_evaluations"] <= model.max_profile_evaluations
    # At v=1, q equals the true zero-location normal and logE(theta)=300 theta^2.
    # Its entire closed <=3 set is [-1/10,1/10], not merely selected test points.
    intervals = sorted((box.theta_low, box.theta_high) for box in model.outer_boxes if box.variance_low <= 1 <= box.variance_high)
    covered_to = F(-1, 10)
    for low, high in intervals:
        if high < covered_to:
            continue
        assert low <= covered_to
        covered_to = max(covered_to, high)
        if covered_to >= F(1, 10):
            break
    assert covered_to >= F(1, 10)


def test_negative_margin_uses_small_variance_positive_margin_large_variance():
    model = LocationScaleReferenceLearner((F(0), F(-1, 2)), (F(1),) * 2,
        ((F(1, 3), F(1, 3)),) * 2, theta_bounds=(F(1, 10), F(1, 5)),
        variance_multiplier_bounds=(F(1, 2), F(2)))
    bounds = model.probability_lower_bounds()
    correct_z = (-.2 / math.sqrt(.5), .3 / math.sqrt(2))
    for actual, z in zip(bounds, correct_z):
        reference = .5 * math.erfc(-z / math.sqrt(2))
        assert abs(float(actual) - reference) < 2e-15


def test_empty_set_is_absorbing_and_invalid_boxes_fail_closed():
    model = _model()
    for key in range(4):
        model.prepare(key)
        model.observe_interval(key, F(10), F(0))
    assert model.outer_boxes == ()
    assert model.recommend()["status"] == "empty_confidence_set_abstention"
    assert model.recommend()["keys"] == []
    assert model.probability_lower_bounds() == [F(0)] * len(model.means)
    model.prepare(4)
    model.observe_interval(4, F(0), F(0))
    assert model.outer_boxes == ()
    with pytest.raises(ValueError):
        ParameterBox(F(0), F(1), F(0), F(1))
    with pytest.raises(TypeError):
        ParameterBox(0.0, F(1), F(1), F(2))
