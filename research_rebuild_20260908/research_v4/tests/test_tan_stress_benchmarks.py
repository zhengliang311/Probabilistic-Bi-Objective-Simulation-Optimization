from math import erfc, exp, log, sqrt
from statistics import NormalDist

import numpy as np
import pytest

from research_v4.tan_benchmarks import TanBenchmark
from research_v4.tan_stress_benchmarks import TanStressBenchmark


Z95 = NormalDist().inv_cdf(.95)


@pytest.mark.parametrize("name", ["RZDT1", "RZDT2", "RZDT5"])
@pytest.mark.parametrize("regime", ["heteroscedastic_gaussian", "heteroscedastic_skew"])
def test_stress_retains_exact_chance_front_and_changes_response_scale(name, regime):
    base = TanBenchmark(name)
    stress = TanStressBenchmark(name, regime)
    tail = (0,) * 4
    boundary = (12, 13) if name == "RZDT5" else (15, 16, 84, 85)
    for first in boundary:
        design = (first,) + tail
        p = stress.violation_probability(design)
        delta = base.mean_response(design)[2] + .05 * Z95
        scale = stress.noise_scale(design)
        expected = (.5 * erfc(-(delta / scale - Z95) / sqrt(2))
                    if regime == "heteroscedastic_gaussian"
                    else min(1., .05 * exp(delta / scale)))
        assert p == pytest.approx(expected)
        assert (p <= .05) == (base.violation_probability(design) <= .05)
        assert stress.mean_response(design)[:2] == base.mean_response(design)[:2]
    for first in stress.domain.levels[0]:
        for remaining in (tail, tuple(level[-1] for level in stress.domain.levels[1:])):
            design = (first,) + remaining
            assert (stress.violation_probability(design) <= .05) == (
                base.violation_probability(design) <= .05)
    assert stress.reference_designs() == base.reference_designs()
    assert len(stress.reference_designs()) == (13 if name == "RZDT5" else 32)
    low = (0,) * 5
    high = tuple(level[-1] for level in stress.domain.levels)
    assert stress.noise_scale(low) == pytest.approx(.05 * .7)
    assert stress.noise_scale(high) == pytest.approx(.05 * 1.7)
    same_first_different_tail = (10,) + tail, (10,) + high[1:]
    assert stress.violation_probability(same_first_different_tail[0]) != pytest.approx(
        stress.violation_probability(same_first_different_tail[1]), abs=1e-6)


def test_skew_mean_and_single_response_use_exponential_shift():
    class FixedInnovations:
        def normal(self, loc, scale, size):
            assert loc == 0 and size == 2
            return np.array((scale, -scale))

        def exponential(self, scale):
            return 2 * scale

    problem = TanStressBenchmark("RZDT2", "heteroscedastic_skew")
    design = (15, 50, 0, 0, 0)
    scale = problem.noise_scale(design)
    baseline = problem.base.mean_response(design)
    delta = baseline[2] + .05 * Z95
    response = problem.make_simulator(FixedInnovations())(design)
    assert response == pytest.approx((baseline[0] + scale, baseline[1] - scale,
                                      delta + scale * (log(.05) + 2)))
    assert problem.mean_response(design)[2] == pytest.approx(delta + scale * (log(.05) + 1))


def test_gaussian_response_uses_design_scale_and_three_separate_innovations():
    class FixedInnovations:
        def normal(self, loc, scale, size):
            assert loc == 0 and size == 3
            return np.array((scale, -scale, 2 * scale))

    problem = TanStressBenchmark("RZDT5", "heteroscedastic_gaussian")
    design = (13, 0, 0, 0, 0)
    scale = problem.noise_scale(design)
    baseline = problem.base.mean_response(design)
    delta = baseline[2] + .05 * Z95
    response = problem.make_simulator(FixedInnovations())(design)
    assert response == pytest.approx((baseline[0] + scale, baseline[1] - scale,
                                      delta + scale * (2 - Z95)))
    assert problem.mean_response(design)[2] == pytest.approx(delta - scale * Z95)
