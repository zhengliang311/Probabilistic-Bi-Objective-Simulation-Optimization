"""Conservative fixed-order Gaussian inference at exactly N=12 and N=24.

The four one-sided events (location/variance at each of two fixed looks) each
receive delta=1/80. This requires a response-independent design order and the
correct Gaussian common-location/common-variance-multiplier model. It is not
an arbitrary-stopping or response-adaptive-design confidence sequence.
"""
from __future__ import annotations

from decimal import Decimal
from fractions import Fraction as F
from functools import lru_cache
from math import factorial

from .certified_numeric import Interval, normal_cdf_interval, pi_interval
from .location_scale_reference import _rational, _hypervolume
from itertools import combinations


def _atan_interval(value: Interval) -> Interval:
    if value.lo < 0 or value.hi >= 1:
        raise ValueError("This finite-reference atan implementation is restricted to [0,1)")
    term = total = value
    square = value.square()
    for index in range(4000):
        following = term * square * (2 * index + 1) / (2 * index + 3)
        signed = -following if (index + 1) % 2 else following
        if following.hi < Decimal("1e-50"):
            endpoint = total + signed
            return Interval(min(total.lo, endpoint.lo), max(total.hi, endpoint.hi))
        total = total + signed
        term = following
    raise ArithmeticError("The atan remainder bound was not reached")


def student_cdf_interval(candidate: F, degrees: int) -> Interval:
    """Finite odd-degree recurrence, limited to the two predeclared critical points."""
    candidate = _rational(candidate)
    if degrees not in (11, 23) or candidate < 0:
        raise ValueError("Only nonnegative t candidates for degrees 11 or 23 are supported")
    k = (degrees - 1) // 2
    a = Interval.point(candidate) / Interval.point(degrees).sqrt()
    integral = _atan_interval(a)
    base, power = 1 + a.square(), Interval.point(1)
    for index in range(2, k + 2):
        power = power * base
        integral = a / (2 * (index - 1) * power) + F(2 * index - 3, 2 * (index - 1)) * integral
    coefficient = Interval.point(F(4**k * factorial(k)**2, factorial(2*k))) / pi_interval()
    return Interval.point(F(1, 2)) + coefficient * integral


def chi_square_cdf_interval(candidate: F, degrees: int) -> Interval:
    """Odd-degree chi-square CDF using normal-CDF and finite recurrence bounds."""
    candidate = _rational(candidate)
    if degrees not in (11, 23) or candidate <= 0:
        raise ValueError("Only positive chi-square candidates for degrees 11 or 23 are supported")
    x = Interval.point(candidate)
    probability = 2 * normal_cdf_interval(x.sqrt()) - 1
    decrement = (2 * x / pi_interval()).sqrt() * (-x / 2).exp()
    for index in range((degrees - 1) // 2):
        probability = probability - decrement
        decrement = decrement * x / (2 * index + 3)
    return probability


@lru_cache(maxsize=2)
def verified_critical_values(degrees: int) -> dict:
    candidates = {11: (F(2593093, 10**6), F(3219211, 10**6)),
                  23: (F(2397876, 10**6), F(10529003, 10**6))}
    if degrees not in candidates:
        raise ValueError("Only the predeclared sample sizes 12 and 24 are supported")
    student, chi_square = candidates[degrees]
    student_cdf = student_cdf_interval(student, degrees)
    chi_square_cdf = chi_square_cdf_interval(chi_square, degrees)
    if F(student_cdf.lo) < F(79, 80) or F(chi_square_cdf.hi) > F(1, 80):
        raise ArithmeticError("The proposed rational critical values failed rigorous CDF checks")
    return {"degrees_of_freedom": degrees, "student_upper_critical": str(student),
            "chi_square_lower_critical": str(chi_square),
            "student_cdf_interval": [str(student_cdf.lo), str(student_cdf.hi)],
            "chi_square_cdf_interval": [str(chi_square_cdf.lo), str(chi_square_cdf.hi)],
            "one_sided_error_allocation": "1/80"}


class FixedOrderGaussianReference:
    allowed_budgets = (12, 24)
    simultaneous_error_bound = F(1, 20)

    def __init__(self, means, standard_deviations, objectives, *, theta_bounds,
                 variance_multiplier_bounds, sampling_order, threshold=F(0), alpha=F(1, 10), capacity=3):
        self.means = tuple(_rational(value) for value in means)
        self.standard_deviations = tuple(_rational(value) for value in standard_deviations)
        self.objectives = tuple(tuple(_rational(value) for value in pair) for pair in objectives)
        self.theta_bounds = tuple(_rational(value) for value in theta_bounds)
        self.variance_multiplier_bounds = tuple(_rational(value) for value in variance_multiplier_bounds)
        self.sampling_order = tuple(sampling_order)
        self.threshold, self.alpha = _rational(threshold), _rational(alpha)
        if len(self.means) < 24 or len(self.means) != len(self.standard_deviations) or len(self.means) != len(self.objectives):
            raise ValueError("The two fixed looks require at least 24 complete designs")
        if any(value <= 0 for value in self.standard_deviations):
            raise ValueError("Public relative standard deviations must be positive")
        if len(self.theta_bounds) != 2 or self.theta_bounds[0] >= self.theta_bounds[1]:
            raise ValueError("A nonempty compact location domain is required")
        if len(self.variance_multiplier_bounds) != 2 or not 0 < self.variance_multiplier_bounds[0] < self.variance_multiplier_bounds[1]:
            raise ValueError("A positive compact variance-multiplier domain is required")
        if any(len(pair) != 2 or any(not 0 <= value <= 1 for value in pair) for pair in self.objectives):
            raise ValueError("Two public objectives in the unit square are required")
        if len(self.sampling_order) < 24 or len(set(self.sampling_order)) != len(self.sampling_order) or any(type(key) is not int or not 0 <= key < len(self.means) for key in self.sampling_order):
            raise ValueError("Supply a predeclared response-independent sequence of distinct full design keys")
        if not 0 < self.alpha < F(1, 2) or type(capacity) is not int or not 1 <= capacity <= 3:
            raise ValueError("Require 0 < alpha < 1/2 and integer portfolio capacity from 1 to 3")
        self.capacity = capacity
        self._rows = []
        self._checkpoint_state = None
        self._checkpoint_probabilities = None
        # Establish both critical inequalities before processing any response.
        self.critical_values = {degrees: dict(verified_critical_values(degrees)) for degrees in (11, 23)}

    def observe_interval(self, key: int, midpoint, radius) -> dict:
        if len(self._rows) >= 24 or type(key) is not int or key != self.sampling_order[len(self._rows)]:
            raise ValueError("Observations must follow the declared order through at most 24 unique designs")
        midpoint, radius = _rational(midpoint), _rational(radius)
        if radius < 0:
            raise ValueError("The raw response-interval radius must be nonnegative")
        self._rows.append((key, midpoint - self.means[key], radius))
        self._checkpoint_state = None
        self._checkpoint_probabilities = None
        if len(self._rows) in self.allowed_budgets:
            self._make_checkpoint()
        return self.state()

    def _make_checkpoint(self):
        count = len(self._rows)
        weights = [1 / self.standard_deviations[key]**2 for key, _, _ in self._rows]
        precision = sum(weights, F(0))
        mean = sum(weight * value for weight, (_, value, _) in zip(weights, self._rows)) / precision
        mean_upper = mean + sum(weight * radius for weight, (_, _, radius) in zip(weights, self._rows)) / precision
        residual_square = sum(weight * (value - mean)**2 for weight, (_, value, _) in zip(weights, self._rows))
        residual_square_upper = residual_square + sum(
            weight * (2 * abs(value - mean) * radius + radius**2)
            for weight, (_, value, radius) in zip(weights, self._rows))
        critical = self.critical_values[count - 1]
        student = F(critical["student_upper_critical"])
        chi_square = F(critical["chi_square_lower_critical"])
        theta_interval = Interval.point(mean_upper) + student * Interval.point(residual_square_upper / ((count - 1) * precision)).sqrt()
        theta_upper = min(self.theta_bounds[1], F(theta_interval.hi))
        variance_upper = min(self.variance_multiplier_bounds[1], residual_square_upper / chi_square)
        empty = theta_upper < self.theta_bounds[0] or variance_upper < self.variance_multiplier_bounds[0]
        self._checkpoint_state = {"observed_count": count, "weighted_precision": str(precision),
            "weighted_midpoint_mean": str(mean), "response_interval_mean_upper": str(mean_upper),
            "midpoint_residual_sum_squares": str(residual_square), "response_interval_residual_sum_squares_upper": str(residual_square_upper),
            "theta_upper": str(theta_upper), "variance_multiplier_upper": str(variance_upper),
            "outer_rectangle": None if empty else {"theta_bounds": [str(self.theta_bounds[0]), str(theta_upper)],
                "variance_multiplier_bounds": [str(self.variance_multiplier_bounds[0]), str(variance_upper)]},
            "critical_values": critical, "simultaneous_error_bound_over_two_looks_and_two_parameters": "1/20",
            "coverage_scope": "correct_Gaussian_response_independent_order_only_at_N12_and_N24"}

    def state(self) -> dict:
        if self._checkpoint_state is None:
            return {"observed_count": len(self._rows), "status": "not_a_predeclared_inference_time", "allowed_budgets": [12, 24]}
        return dict(self._checkpoint_state)

    def probability_lower_bounds(self) -> list[F]:
        if self._checkpoint_state is None:
            raise RuntimeError("Inference is permitted only at the two predeclared sample sizes")
        if self._checkpoint_probabilities is not None:
            return list(self._checkpoint_probabilities)
        rectangle = self._checkpoint_state["outer_rectangle"]
        if rectangle is None:
            values = [F(0)] * len(self.means)
        else:
            theta_upper = F(rectangle["theta_bounds"][1])
            variance_upper = F(rectangle["variance_multiplier_bounds"][1])
            values = []
            for mean, sd in zip(self.means, self.standard_deviations):
                margin = self.threshold - mean - theta_upper
                variance = variance_upper if margin >= 0 else self.variance_multiplier_bounds[0]
                z = Interval.point(margin) / (Interval.point(variance).sqrt() * sd)
                values.append(F(normal_cdf_interval(z).lo))
        self._checkpoint_probabilities = tuple(values)
        return values

    def recommend(self) -> dict:
        probabilities = self.probability_lower_bounds()
        candidates = tuple(key for key, value in enumerate(probabilities) if value >= 1 - self.alpha)
        winner, best = (), F(0)
        for size in range(1, min(self.capacity, len(candidates)) + 1):
            for keys in combinations(candidates, size):
                value = _hypervolume(self.objectives, keys)
                if value > best:
                    winner, best = keys, value
        status = "empty_rectangle_abstention" if self._checkpoint_state["outer_rectangle"] is None else (
            "fixed_order_two_look_conditional_recommendation" if winner else "no_accepted_design_abstention")
        return {"keys": list(winner), "candidate_keys": list(candidates),
                "lower_probabilities": [str(value) for value in probabilities], "status": status,
                "exact_hypervolume": str(best)}
