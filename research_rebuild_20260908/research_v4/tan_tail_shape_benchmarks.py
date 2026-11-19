"""Tan stress problems with design-dependent constraint tail shape.

Only ``spec`` and ``make_simulator`` are supplied to the learner. The scale,
shape, response mean, risk and reference front are evaluator information.
The 95th constraint quantile is anchored to the original chance margin.
"""

from dataclasses import dataclass
from math import exp, gamma, log
from statistics import NormalDist
from typing import Sequence

from .tan_benchmarks import TanBenchmark


_ALPHA = .05
_Z95 = NormalDist().inv_cdf(1 - _ALPHA)
_LOG_INV_ALPHA = -log(_ALPHA)


def _weibull_violation_probability(delta: float, scale: float, shape: float) -> float:
    """P[delta + scale * (Weibull(shape) - q95(shape)) > 0]."""
    threshold = _LOG_INV_ALPHA ** (1 / shape) - delta / scale
    return exp(-threshold ** shape) if threshold > 0 else 1.0


@dataclass(frozen=True)
class TanTailShapeBenchmark:
    name: str
    dimension: int = 5

    def __post_init__(self):
        TanBenchmark(self.name, self.dimension)

    @property
    def base(self) -> TanBenchmark:
        return TanBenchmark(self.name, self.dimension)

    @property
    def domain(self):
        return self.base.domain

    @property
    def spec(self):
        return self.base.spec

    def _normalized_coordinates(self, design: Sequence[int]) -> tuple[float, float]:
        x = self.domain.validate_design(design)
        first_max = 30 if self.name == "RZDT5" else 100
        tail_max = 5 if self.name == "RZDT5" else 100
        return (x[0] / first_max,
                sum(value / tail_max for value in x[1:]) / (self.dimension - 1))

    def noise_scale(self, design: Sequence[int]) -> float:
        """Same heteroscedastic scale as the existing Tan stress problems."""
        first, tail_mean = self._normalized_coordinates(design)
        return .05 * (.7 + .6 * first + .4 * tail_mean)

    def tail_shape(self, design: Sequence[int]) -> float:
        """Weibull shape, spanning 0.8 to 2.6 across the design domain."""
        first, tail_mean = self._normalized_coordinates(design)
        return .8 + 1.2 * first + .6 * tail_mean

    def chance_margin(self, design: Sequence[int]) -> float:
        """Evaluator-only true conditional 95th quantile of G."""
        return self.base.mean_response(design)[2] + self.base.noise_sd * _Z95

    def violation_probability(self, design: Sequence[int]) -> float:
        return _weibull_violation_probability(
            self.chance_margin(design), self.noise_scale(design),
            self.tail_shape(design))

    def mean_response(self, design: Sequence[int]) -> tuple[float, float, float]:
        f1, f2, _ = self.base.mean_response(design)
        scale = self.noise_scale(design)
        shape = self.tail_shape(design)
        g_mean = self.chance_margin(design) + scale * (
            gamma(1 + 1 / shape) - _LOG_INV_ALPHA ** (1 / shape))
        return f1, f2, g_mean

    def reference_designs(self) -> tuple[tuple[int, ...], ...]:
        tail = (0,) * (self.dimension - 1)
        return tuple((first,) + tail for first in self.domain.levels[0]
                     if self.violation_probability((first,) + tail)
                     <= self.spec.max_violation_probability)

    def make_simulator(self, rng):
        """Each call draws independent objective and constraint innovations."""
        def simulate(design):
            f1, f2, _ = self.base.mean_response(design)
            scale = self.noise_scale(design)
            shape = self.tail_shape(design)
            y1, y2 = rng.normal(0.0, scale, size=2)
            g = (self.chance_margin(design)
                 + scale * (rng.weibull(shape) - _LOG_INV_ALPHA ** (1 / shape)))
            return float(f1 + y1), float(f2 + y2), float(g)
        return simulate
