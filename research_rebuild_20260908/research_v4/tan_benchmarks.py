"""Tan's three reconstructed additive-noise benchmarks and evaluator truth.

Source reconciliation is in reviews/tan_three_benchmarks_theory_20260924.md.
The learner receives only spec and the callable from make_simulator; evaluator
means, probabilities and the reference front are not learner inputs.
"""

from dataclasses import dataclass
from math import erfc, isfinite, sqrt
from typing import Sequence

from .discrete import DiscreteDomain
from .problem import DiscreteProblemSpec


@dataclass(frozen=True)
class TanBenchmark:
    name: str
    dimension: int = 5
    noise_sd: float = 0.05

    def __post_init__(self):
        if self.name not in ("RZDT1", "RZDT2", "RZDT5"):
            raise ValueError("unknown Tan benchmark")
        if isinstance(self.dimension, bool) or not isinstance(self.dimension, int) or self.dimension < 2:
            raise ValueError("dimension must be an integer at least two")
        if not isfinite(self.noise_sd) or self.noise_sd <= 0:
            raise ValueError("noise_sd must be positive and finite")

    @property
    def domain(self) -> DiscreteDomain:
        levels = ((range(31),) + (range(6),) * (self.dimension - 1)
                  if self.name == "RZDT5" else (range(101),) * self.dimension)
        return DiscreteDomain(levels)

    @property
    def spec(self) -> DiscreteProblemSpec:
        return DiscreteProblemSpec(self.domain, max_violation_probability=0.05)

    def mean_response(self, design: Sequence[int]) -> tuple[float, float, float]:
        """Evaluator only; the third entry is the centered constraint mean."""
        x = self.domain.validate_design(design)
        if self.name == "RZDT5":
            first = x[0] / 30
            second = sum(1 + value / 5 for value in x[1:]) / (x[0] + 1)
            constraint = first - 0.5
        else:
            first = x[0] / 100
            g = 1 + 9 * sum(value / 100 for value in x[1:]) / (self.dimension - 1)
            second = (g - sqrt(first * g) if self.name == "RZDT1"
                      else g - first * first / g)
            constraint = 0.04 - (first - 0.5) ** 2
        return first, second, constraint

    def violation_probability(self, design: Sequence[int]) -> float:
        mu = self.mean_response(design)[2]
        return 0.5 * erfc(-mu / (self.noise_sd * sqrt(2)))

    def reference_designs(self) -> tuple[tuple[int, ...], ...]:
        """Exact discrete front by dominance, scanning only the first axis.

        Both problems with g increase strictly in all remaining coordinates;
        RZDT5's numerator also increases strictly. Risk and f1 depend only
        on the first coordinate, so every nonzero tail is dominated by zero.
        """
        tail = (0,) * (self.dimension - 1)
        return tuple((first,) + tail for first in self.domain.levels[0]
                     if self.violation_probability((first,) + tail)
                     <= self.spec.max_violation_probability)

    def make_simulator(self, rng):
        """One call uses three independent normal innovations, with no CRN."""
        def simulate(design):
            mean = self.mean_response(design)
            innovations = rng.normal(0.0, self.noise_sd, size=3)
            return tuple(float(mu + noise) for mu, noise in zip(mean, innovations))
        return simulate
