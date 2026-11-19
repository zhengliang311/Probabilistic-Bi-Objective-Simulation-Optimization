from fractions import Fraction as F

import pytest
from scipy.stats import nct

from research_v3.split_validation_tolerance import (
    DEGREES, TARGET, calibrate_bin, centered_cdf_enclosure,
    conditional_argument, lambda_bin,
)


def test_degenerate_bin_contains_independent_noncentral_t_cdf():
    result = centered_cdf_enclosure(40, 40, 3, max_bins=512)
    expected = float(nct.cdf(43, DEGREES, 40))
    assert float(F(result['cdf_lower'])) <= expected <= float(F(result['cdf_upper']))
    assert result['verified'] and F(result['cdf_lower']) >= TARGET
    assert F(result['omitted_tail_upper_exact']) >= 0


def test_switch_direction_monotonicity_and_shared_coverage():
    a, b, critical = F(40), F(41), F(3)
    values = []
    for q in (F(DEGREES, 2), F(DEGREES - 1), F(DEGREES), F(DEGREES + 1), F(2 * DEGREES)):
        argument = conditional_argument(q, a, b, critical)
        chosen = b if q < DEGREES else a
        other = a if q < DEGREES else b
        expected = (float(critical + chosen) * (float(q) / DEGREES)**.5 - float(chosen))
        assert float(argument.lo) == pytest.approx(expected, abs=1e-12)
        # The selected lambda gives the smaller normal cutoff on each side.
        other_value = float(critical + other) * (float(q) / DEGREES)**.5 - float(other)
        assert float(argument.lo) <= other_value + 1e-12
        values.append(argument)
    assert all(left.hi <= right.lo for left, right in zip(values, values[1:]))
    assert conditional_argument(DEGREES, a, b, critical).lo == 3
    result = centered_cdf_enclosure(a, b, critical, max_bins=512)
    assert result['verified']
    for noncentrality in (40, 40.25, 40.5, 40.75, 41):
        marginal_cdf = nct.cdf(3 + noncentrality, DEGREES, noncentrality)
        assert float(F(result['cdf_lower'])) <= marginal_cdf
        assert marginal_cdf >= float(TARGET)


def test_low_critical_fails_and_calibration_returns_only_verified_attempts():
    rejected = centered_cdf_enclosure(40, 41, 0, max_bins=512)
    assert rejected['proved_below_target'] and not rejected['verified']
    result = calibrate_bin(40, 41, max_bins=2048)
    assert result['verified'] and F(result['cdf_lower']) >= TARGET
    assert result['attempts'][-1]['verified']
    assert result['attempts'][-1]['critical_upper_exact'] == result['critical_upper_exact']
    assert result['degrees'] == 2343 - 6
    assert lambda_bin(F(1600)) == (40, 41)
    assert lambda_bin(F(1600) - F(1, 10**30)) == (39, 40)
    assert lambda_bin(F(1600) + F(1, 10**30)) == (40, 41)
    with pytest.raises(ArithmeticError) as failure:
        calibrate_bin(40, 41, max_bins=1)
    assert len(failure.value.attempts) == 3
    assert all(not attempt['verified'] for attempt in failure.value.attempts)
