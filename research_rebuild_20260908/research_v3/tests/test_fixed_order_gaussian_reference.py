from fractions import Fraction as F

import mpmath as mp
import pytest

from research_v3.fixed_order_gaussian_reference import (
    FixedOrderGaussianReference, verified_critical_values, student_cdf_interval, chi_square_cdf_interval)


def _model():
    return FixedOrderGaussianReference((F(-1, 2),) * 24, (F(1),) * 24,
        tuple((F(key + 1, 26), F(25 - key, 26)) for key in range(24)),
        theta_bounds=(F(-3), F(3)), variance_multiplier_bounds=(F(1, 10), F(5)),
        sampling_order=tuple(range(24)))


@pytest.mark.parametrize("degrees", [11, 23])
def test_rational_critical_values_have_verified_probability_directions(degrees):
    critical = verified_critical_values(degrees)
    assert F(critical["student_cdf_interval"][0]) >= F(79, 80)
    assert F(critical["chi_square_cdf_interval"][1]) <= F(1, 80)
    t_value, chi_value = F(critical["student_upper_critical"]), F(critical["chi_square_lower_critical"])
    t_interval = student_cdf_interval(t_value, degrees)
    chi_interval = chi_square_cdf_interval(chi_value, degrees)
    with mp.workdps(150):
        t = mp.mpf(t_value.numerator) / t_value.denominator
        x = mp.mpf(chi_value.numerator) / chi_value.denominator
        t_reference = 1 - mp.betainc(mp.mpf(degrees)/2, mp.mpf('0.5'), 0, degrees/(degrees+t*t), regularized=True)/2
        chi_reference = mp.gammainc(mp.mpf(degrees)/2, 0, x/2, regularized=True)
        assert mp.mpf(str(t_interval.lo)) <= t_reference <= mp.mpf(str(t_interval.hi))
        assert mp.mpf(str(chi_interval.lo)) <= chi_reference <= mp.mpf(str(chi_interval.hi))


def test_only_predeclared_order_and_two_inference_times_are_allowed():
    model = _model()
    with pytest.raises(RuntimeError):
        model.recommend()
    with pytest.raises(ValueError):
        model.observe_interval(1, F(0), F(0))
    for key in range(12):
        model.observe_interval(key, F(-1, 2) + (-1)**key, F(0))
        if key < 11:
            with pytest.raises(RuntimeError):
                model.recommend()
    assert model.state()["observed_count"] == 12
    assert model.state()["outer_rectangle"] is not None
    model.recommend()
    model.observe_interval(12, F(0), F(0))
    with pytest.raises(RuntimeError):
        model.recommend()


def test_mean_and_residual_upper_bounds_enclose_interval_endpoint_data():
    model = _model()
    midpoints = [F((-1)**key * (key + 1), 20) for key in range(12)]
    radii = [F(key + 1, 10000) for key in range(12)]
    for key in range(12):
        model.observe_interval(key, F(-1, 2) + midpoints[key], radii[key])
    state = model.state()
    for signs in ((1,) * 12, (-1,) * 12, tuple((-1)**key for key in range(12))):
        values = [value + sign * radius for value, sign, radius in zip(midpoints, signs, radii)]
        mean = sum(values, F(0)) / 12
        sse = sum((value - mean)**2 for value in values)
        assert mean <= F(state["response_interval_mean_upper"])
        assert sse <= F(state["response_interval_residual_sum_squares_upper"])
    exact_midpoint_sse = sum((value - sum(midpoints, F(0))/12)**2 for value in midpoints)
    assert F(state["midpoint_residual_sum_squares"]) == exact_midpoint_sse


def test_empty_intersection_abstains_instead_of_clamping_to_public_lower_bound():
    model = _model()
    for key in range(12):
        model.observe_interval(key, F(-1, 2), F(0))
    assert model.state()["variance_multiplier_upper"] == "0"
    assert model.state()["outer_rectangle"] is None
    assert model.recommend()["keys"] == []
    assert model.recommend()["status"] == "empty_rectangle_abstention"


def test_distribution_functions_reject_unimplemented_degrees_and_domains():
    with pytest.raises(ValueError):
        verified_critical_values(12)
    with pytest.raises(ValueError):
        chi_square_cdf_interval(F(0), 11)
    with pytest.raises(ValueError):
        student_cdf_interval(F(-1), 11)
