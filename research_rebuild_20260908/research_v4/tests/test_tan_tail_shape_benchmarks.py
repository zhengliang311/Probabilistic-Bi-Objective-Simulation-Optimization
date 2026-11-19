from math import gamma, log

import numpy as np
import pytest

from research_v4.tan_benchmarks import TanBenchmark
from research_v4.tan_tail_shape_benchmarks import (
    TanTailShapeBenchmark, _weibull_violation_probability)


@pytest.mark.parametrize("name,front_size", [
    ("RZDT1", 32), ("RZDT2", 32), ("RZDT5", 13)])
def test_exact_original_feasible_front_with_variable_scale_and_shape(name, front_size):
    base = TanBenchmark(name)
    stress = TanTailShapeBenchmark(name)
    zero_tail = (0,) * 4
    high_tail = tuple(level[-1] for level in stress.domain.levels[1:])

    for first in stress.domain.levels[0]:
        for tail in (zero_tail, high_tail):
            design = (first,) + tail
            assert (stress.violation_probability(design) <= .05) == (
                base.violation_probability(design) <= .05)
            assert stress.mean_response(design)[:2] == base.mean_response(design)[:2]

    assert stress.reference_designs() == base.reference_designs()
    assert len(stress.reference_designs()) == front_size
    low = (0,) * 5
    high = tuple(level[-1] for level in stress.domain.levels)
    assert stress.noise_scale(low) == pytest.approx(.035)
    assert stress.noise_scale(high) == pytest.approx(.085)
    assert stress.tail_shape(low) == pytest.approx(.8)
    assert stress.tail_shape(high) == pytest.approx(2.6)
    assert stress.tail_shape((0,) + zero_tail) != stress.tail_shape(
        stress.reference_designs()[-1])


@pytest.mark.parametrize("shape", [.8, 1.0, 2.6])
def test_quantile_anchor_and_risk_on_both_sides_of_boundary(shape):
    scale = .05
    anchor = (-log(.05)) ** (1 / shape)
    quantile_95 = scale * ((-log(1 - .95)) ** (1 / shape) - anchor)
    assert quantile_95 == pytest.approx(0.0, abs=1e-15)
    assert _weibull_violation_probability(0.0, scale, shape) == pytest.approx(.05)
    assert _weibull_violation_probability(-.01, scale, shape) < .05
    assert _weibull_violation_probability(.01, scale, shape) > .05


def test_tail_shape_changes_even_at_equal_noise_scale():
    stress = TanTailShapeBenchmark("RZDT1")
    left = (0, 100, 100, 100, 100)
    right = (50, 25, 25, 25, 25)
    assert stress.noise_scale(left) == pytest.approx(stress.noise_scale(right))
    left_shape, right_shape = stress.tail_shape(left), stress.tail_shape(right)
    assert left_shape != right_shape
    # The standardized 99th-to-95th quantile gap is a tail-shape diagnostic.
    gap = lambda k: (-log(.01)) ** (1 / k) - (-log(.05)) ** (1 / k)
    assert gap(left_shape) != pytest.approx(gap(right_shape))


def test_response_and_mean_use_weibull_innovation_at_the_design_shape():
    class FixedInnovations:
        def normal(self, loc, scale, size):
            assert loc == 0 and size == 2
            return np.array((scale, -scale))

        def weibull(self, shape):
            assert shape == pytest.approx(expected_shape)
            return (-log(.05)) ** (1 / shape) + 2

    stress = TanTailShapeBenchmark("RZDT5")
    design = (12, 3, 0, 0, 0)
    expected_shape = stress.tail_shape(design)
    scale = stress.noise_scale(design)
    delta = stress.chance_margin(design)
    f1, f2, _ = stress.base.mean_response(design)
    assert stress.make_simulator(FixedInnovations())(design) == pytest.approx(
        (f1 + scale, f2 - scale, delta + 2 * scale))
    assert stress.mean_response(design)[2] == pytest.approx(
        delta + scale * (gamma(1 + 1 / expected_shape)
                         - (-log(.05)) ** (1 / expected_shape)))
