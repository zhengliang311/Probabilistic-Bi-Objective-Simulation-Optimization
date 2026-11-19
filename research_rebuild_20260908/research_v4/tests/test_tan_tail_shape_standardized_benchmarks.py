"""Analytic checks for the separate SD-standardized Weibull regime."""

from math import log, sqrt

import numpy as np
import pytest
from scipy.stats import weibull_min

from research_v4.tan_tail_shape_benchmarks import TanTailShapeBenchmark
from research_v4.tan_tail_shape_standardized_benchmarks import (
    TanTailShapeStandardizedBenchmark, _weibull_sd)


@pytest.mark.parametrize("name,front_size", [
    ("RZDT1", 32), ("RZDT2", 32), ("RZDT5", 13)])
def test_original_shape_scale_quantile_margin_and_reference_front(name, front_size):
    original = TanTailShapeBenchmark(name)
    standardized = TanTailShapeStandardizedBenchmark(name)
    assert standardized.reference_designs() == original.reference_designs()
    assert len(standardized.reference_designs()) == front_size
    for first in standardized.domain.levels[0]:
        for tail in ((0,) * 4, tuple(axis[-1] for axis in standardized.domain.levels[1:])):
            design = (first,) + tail
            assert standardized.tail_shape(design) == original.tail_shape(design)
            assert standardized.noise_scale(design) == original.noise_scale(design)
            assert standardized.chance_margin(design) == original.chance_margin(design)
            assert (standardized.violation_probability(design) <= .05) == (
                original.violation_probability(design) <= .05)


@pytest.mark.parametrize("design", [
    (0, 0, 0, 0, 0), (50, 25, 25, 25, 25), (100, 100, 100, 100, 100)])
def test_physical_sd_mean_quantile_and_risk_against_scipy_distribution(design):
    benchmark = TanTailShapeStandardizedBenchmark("RZDT1")
    shape = benchmark.tail_shape(design)
    scale = benchmark.noise_scale(design)
    delta = benchmark.chance_margin(design)
    mean_w, var_w = weibull_min.stats(shape, moments="mv")
    sd_w = sqrt(float(var_w))
    q_w = float(weibull_min.ppf(.95, shape))
    assert _weibull_sd(shape) == pytest.approx(sd_w)
    assert scale * sqrt(float(var_w)) / _weibull_sd(shape) == pytest.approx(scale)
    assert benchmark.mean_response(design)[2] == pytest.approx(
        delta + scale * (float(mean_w) - q_w) / sd_w)
    assert delta + scale * (q_w - (-log(.05)) ** (1 / shape)) / sd_w == pytest.approx(delta)
    threshold = q_w - sd_w * delta / scale
    assert benchmark.violation_probability(design) == pytest.approx(
        weibull_min.sf(threshold, shape))


def test_deterministic_innovation_is_scaled_by_exact_weibull_sd():
    benchmark = TanTailShapeStandardizedBenchmark("RZDT5")
    design = (12, 3, 0, 0, 0)
    shape = benchmark.tail_shape(design)
    scale = benchmark.noise_scale(design)
    delta = benchmark.chance_margin(design)

    class FixedInnovations:
        def normal(self, loc, noise_sd, size):
            assert loc == 0 and noise_sd == scale and size == 2
            return np.array((scale, -scale))

        def weibull(self, requested_shape):
            assert requested_shape == shape
            return float(weibull_min.ppf(.95, shape)) + 2 * _weibull_sd(shape)

    f1, f2, _ = benchmark.base.mean_response(design)
    assert benchmark.make_simulator(FixedInnovations())(design) == pytest.approx(
        (f1 + scale, f2 - scale, delta + 2 * scale))
