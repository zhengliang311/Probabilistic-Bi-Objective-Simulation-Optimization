"""Controlled heteroscedastic extensions of the three Tan discrete problems.

The learner receives ``spec`` and ``make_simulator`` only. The analytic
probabilities, response means, and reference front are evaluator information.
Both regimes retain the original chance-feasible set and Pareto front while
design-dependent scales change the violation-probability surface.
"""

from dataclasses import dataclass
from math import erfc, exp, log, sqrt
from statistics import NormalDist
from typing import Sequence

from .tan_benchmarks import TanBenchmark


_ALPHA = .05
_Z95 = NormalDist().inv_cdf(1 - _ALPHA)


@dataclass(frozen=True)
class TanStressBenchmark:
    name: str
    regime: str
    dimension: int = 5

    def __post_init__(self):
        TanBenchmark(self.name, self.dimension)
        if self.regime not in ("heteroscedastic_gaussian", "heteroscedastic_skew"):
            raise ValueError("unknown Tan stress regime")

    @property
    def base(self) -> TanBenchmark:
        return TanBenchmark(self.name, self.dimension)

    @property
    def domain(self):
        return self.base.domain

    @property
    def spec(self):
        return self.base.spec

    def noise_scale(self, design: Sequence[int]) -> float:
        """Known to the evaluator; varies over both first and tail coordinates."""
        x = self.domain.validate_design(design)
        first_max = 30 if self.name == "RZDT5" else 100
        tail_max = 5 if self.name == "RZDT5" else 100
        tail_mean = sum(value / tail_max for value in x[1:]) / (self.dimension - 1)
        return .05 * (.7 + .6 * x[0] / first_max + .4 * tail_mean)

    def violation_probability(self, design: Sequence[int]) -> float:
        delta = self._chance_margin(design)
        scale = self.noise_scale(design)
        if self.regime == "heteroscedastic_gaussian":
            return .5 * erfc(-((delta / scale) - _Z95) / sqrt(2))
        return min(1., _ALPHA * exp(delta / scale))

    def _chance_margin(self, design: Sequence[int]) -> float:
        c0 = self.base.mean_response(design)[2]
        c_alpha = -self.base.noise_sd * _Z95
        return c0 - c_alpha

    def mean_response(self, design: Sequence[int]) -> tuple[float, float, float]:
        """Actual expected vector response, including the shifted constraint."""
        f1, f2, _ = self.base.mean_response(design)
        scale = self.noise_scale(design)
        delta = self._chance_margin(design)
        if self.regime == "heteroscedastic_gaussian":
            g_mean = delta - scale * _Z95
        else:
            g_mean = delta + scale * (1 + log(_ALPHA))
        return f1, f2, g_mean

    def reference_designs(self) -> tuple[tuple[int, ...], ...]:
        tail = (0,) * (self.dimension - 1)
        return tuple((first,) + tail for first in self.domain.levels[0]
                     if self.violation_probability((first,) + tail)
                     <= self.spec.max_violation_probability)

    def make_simulator(self, rng):
        """A call returns three independent innovations; calls use fresh draws."""
        def simulate(design):
            f1, f2, _ = self.base.mean_response(design)
            scale = self.noise_scale(design)
            delta = self._chance_margin(design)
            if self.regime == "heteroscedastic_gaussian":
                y1, y2, z_noise = rng.normal(0.0, scale, size=3)
                g = delta + z_noise - scale * _Z95
            else:
                y1, y2 = rng.normal(0.0, scale, size=2)
                g = delta + scale * log(_ALPHA) + rng.exponential(scale)
            return float(f1 + y1), float(f2 + y2), float(g)
        return simulate
