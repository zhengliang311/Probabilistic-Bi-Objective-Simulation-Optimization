"""Rational outer confidence intervals for one continuous Gaussian location.

Only a common location is unknown. Offsets, heteroscedastic standard deviations,
objective means and a compact parameter domain are public and fixed. Under the
declared conditional Gaussian law, a predictable density-ratio martingale is
bounded below pathwise using the observed rounding intervals. That lower
envelope is not itself asserted to be a likelihood-ratio martingale.
"""
from __future__ import annotations

from fractions import Fraction as F
from itertools import combinations


def _rational(value) -> F:
    if isinstance(value, bool) or not isinstance(value, (F, int, str)):
        raise TypeError("Public model values and observation intervals must be explicit rationals")
    return F(value)


def _exp_partial(value: F, degree: int = 32) -> F:
    """Positive-term lower bound on exp(value), for value >= 0."""
    if value < 0:
        raise ValueError("The positive-term exponential bound requires a nonnegative argument")
    total = term = F(1)
    for index in range(1, degree + 1):
        term *= value / index
        total += term
    return total


def _outer_sublevel(A: F, B: F, C: F, domain: tuple[F, F]) -> tuple[F, F] | None:
    """An exact-rational outer enclosure of A*x*x+B*x+C <= 3 on domain."""
    low, high = domain
    if A == 0 and B == 0:
        return domain if C <= 3 else None
    if A <= 0:
        raise ValueError("The observed Gaussian location quadratic must be strictly convex")
    vertex = min(high, max(low, -B / (2 * A)))

    def excess(value: F) -> F:
        return A * value * value + B * value + C - 3

    if excess(vertex) > 0:
        return None
    left, right = low, high
    if excess(low) > 0:
        outside, inside = low, vertex
        for _ in range(64):
            middle = (outside + inside) / 2
            if excess(middle) > 0:
                outside = middle
            else:
                inside = middle
        left = outside  # Always on or to the left of the exact left root.
    if excess(high) > 0:
        inside, outside = vertex, high
        for _ in range(64):
            middle = (inside + outside) / 2
            if excess(middle) > 0:
                outside = middle
            else:
                inside = middle
        right = outside  # Always on or to the right of the exact right root.
    return left, right


def _hypervolume(objectives: tuple[tuple[F, F], ...], keys) -> F:
    area, previous = F(0), F(1)
    for key in sorted(keys, key=lambda key: (objectives[key][0], objectives[key][1], key)):
        first, second = objectives[key]
        if second < previous:
            area += (1 - first) * (previous - second)
            previous = second
    return area


class ContinuousLocationLearner:
    delta = F(1, 20)
    log_threshold_upper = F(3)

    def __init__(self, means, standard_deviations, objectives, *,
                 theta_bounds=(F(-2, 5), F(2, 5)), threshold=F(0), alpha=F(1, 20), capacity=3):
        self.means = tuple(_rational(value) for value in means)
        self.standard_deviations = tuple(_rational(value) for value in standard_deviations)
        self.objectives = tuple(tuple(_rational(value) for value in row) for row in objectives)
        self.theta_bounds = tuple(_rational(value) for value in theta_bounds)
        self.threshold, self.alpha = _rational(threshold), _rational(alpha)
        if not self.means or len(self.means) != len(self.standard_deviations) or len(self.means) != len(self.objectives):
            raise ValueError("Every design needs an offset, positive known scale, and two public objectives")
        if any(value <= 0 for value in self.standard_deviations):
            raise ValueError("All known standard deviations must be positive")
        if len(self.theta_bounds) != 2 or self.theta_bounds[0] >= self.theta_bounds[1]:
            raise ValueError("A nonempty fixed compact parameter interval is required")
        if any(len(row) != 2 or any(not 0 <= value <= 1 for value in row) for row in self.objectives):
            raise ValueError("Public minimization objectives must lie in the unit square")
        if not 0 < self.alpha < F(1, 2) or type(capacity) is not int or not 1 <= capacity <= 3:
            raise ValueError("Require 0 < alpha < 1/2 and integer capacity from 1 to 3")
        if _exp_partial(F(3), 8) <= 20:
            raise ArithmeticError("The exact proof that 3 > log(20) failed")
        self.capacity = capacity
        self.A = self.B = self.C = F(0)
        self.outer_interval = self.theta_bounds
        self._precision = self._weighted_location = F(0)
        self._pending = None
        self._reserved = set()
        self.observed_count = 0

    def prepare(self, key: int) -> dict:
        if type(key) is not int or not 0 <= key < len(self.means):
            raise ValueError("Unknown exact integer design key")
        if self._pending is not None:
            raise RuntimeError("The previous prepared response remains unresolved")
        if key in self._reserved:
            raise ValueError("A reserved online design cannot be repeated")
        prediction = self._weighted_location / self._precision if self._precision else F(0)
        self._reserved.add(key)
        self._pending = (key, prediction)
        return {"key": key, "prediction_location": str(prediction),
                "known_offset": str(self.means[key]), "known_sd": str(self.standard_deviations[key]),
                "prediction_uses_only_prior_observations": True}

    def observe_interval(self, key: int, midpoint, radius) -> dict:
        if self._pending is None or type(key) is not int or key != self._pending[0]:
            raise ValueError("A matching prediction must be prepared before the response")
        midpoint, radius = _rational(midpoint), _rational(radius)
        if radius < 0:
            raise ValueError("The known observation-interval radius must be nonnegative")
        prediction = self._pending[1]
        centered = midpoint - self.means[key]
        variance = self.standard_deviations[key]**2
        maximum_distance = max(abs(endpoint - prediction) for endpoint in self.theta_bounds)
        self.A += F(1, 2) / variance
        self.B -= centered / variance
        self.C += (prediction * centered - prediction**2 / 2 - radius * maximum_distance) / variance
        current = _outer_sublevel(self.A, self.B, self.C, self.theta_bounds)
        if self.outer_interval is not None:
            if current is None:
                self.outer_interval = None
            else:
                low = max(self.outer_interval[0], current[0])
                high = min(self.outer_interval[1], current[1])
                self.outer_interval = (low, high) if low <= high else None
        self._precision += 1 / variance
        self._weighted_location += centered / variance
        self.observed_count += 1
        self._pending = None
        return self.state()

    def state(self) -> dict:
        return {"quadratic_lower": {"A": str(self.A), "B": str(self.B), "C": str(self.C)},
                "outer_interval": [str(value) for value in self.outer_interval] if self.outer_interval is not None else None,
                "observed_count": self.observed_count, "reserved_keys": sorted(self._reserved),
                "pending_key": self._pending[0] if self._pending is not None else None,
                "delta": str(self.delta), "log_threshold_upper": "3",
                "numerical_scope": "exact_rational_outer_enclosure_for_one_location_with_known_scales"}

    def probability_lower_bounds(self) -> list[F]:
        if self.outer_interval is None:
            return [F(0)] * len(self.means)
        worst_location = self.outer_interval[1]
        result = []
        for mean, sd in zip(self.means, self.standard_deviations):
            z = (self.threshold - mean - worst_location) / sd
            result.append(F(0) if z < 0 else 1 - F(1, 2) / _exp_partial(z*z / 2))
        return result

    def recommend(self) -> dict:
        probabilities = self.probability_lower_bounds()
        candidates = tuple(key for key, probability in enumerate(probabilities) if probability >= 1 - self.alpha)
        winner, value = (), F(0)
        for size in range(1, min(self.capacity, len(candidates)) + 1):
            for subset in combinations(candidates, size):
                candidate_value = _hypervolume(self.objectives, subset)
                if candidate_value > value:
                    winner, value = subset, candidate_value
        status = "empty_confidence_set_abstention" if self.outer_interval is None else (
            "model_conditional_feasible_recommendation" if winner else "no_accepted_design_abstention")
        return {"keys": list(winner), "candidate_keys": list(candidates),
                "lower_probabilities": [str(value) for value in probabilities],
                "status": status, "exact_hypervolume": str(value)}
