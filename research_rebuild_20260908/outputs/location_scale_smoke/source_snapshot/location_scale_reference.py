"""A complete two-dimensional Gaussian location/variance-multiplier reference.

The parameter is (theta, v), with v > 0 multiplying public s(x)^2. A union
of rational boxes encloses the continuous confidence set. Boxes are removed
only by a globally valid profiled lower bound on a past log density ratio;
unfinished work remains in the cover. This is not a particle approximation.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction as F
import heapq
from itertools import combinations
from math import factorial

from .certified_numeric import Interval, normal_cdf_interval


def _rational(value) -> F:
    if isinstance(value, bool) or not isinstance(value, (F, int, str)):
        raise TypeError("Specify public inputs and response intervals using exact rationals")
    return F(value)


@dataclass(frozen=True)
class ParameterBox:
    theta_low: F
    theta_high: F
    variance_low: F
    variance_high: F

    def __post_init__(self) -> None:
        for name in ("theta_low", "theta_high", "variance_low", "variance_high"):
            object.__setattr__(self, name, _rational(getattr(self, name)))
        if self.theta_low > self.theta_high or not 0 < self.variance_low <= self.variance_high:
            raise ValueError("A parameter box must have ordered theta bounds and strictly positive ordered variance bounds")

    def as_dict(self) -> dict:
        return {"theta_bounds": [str(self.theta_low), str(self.theta_high)],
                "variance_multiplier_bounds": [str(self.variance_low), str(self.variance_high)]}


@dataclass(frozen=True)
class _Statistics:
    count: int
    precision: F
    weighted_location: F
    weighted_square: F
    predictive_square_loss: F
    rounding_error_bound: F

    def as_dict(self) -> dict:
        return {"count": self.count, "precision": str(self.precision),
                "weighted_location": str(self.weighted_location), "weighted_square": str(self.weighted_square),
                "predictive_square_loss": str(self.predictive_square_loss),
                "rounding_error_bound": str(self.rounding_error_bound)}


def _hypervolume(objectives, keys) -> F:
    value, previous = F(0), F(1)
    for key in sorted(keys, key=lambda key: (objectives[key][0], objectives[key][1], key)):
        first, second = objectives[key]
        if second < previous:
            value += (1 - first) * (previous - second)
            previous = second
    return value


class LocationScaleReferenceLearner:
    delta = F(1, 20)
    log_threshold_upper = F(3)

    def __init__(self, means, standard_deviations, objectives, *, theta_bounds,
                 variance_multiplier_bounds, threshold=F(0), alpha=F(1, 20), capacity=3,
                 max_boxes=128, max_profile_evaluations=512):
        self.means = tuple(_rational(value) for value in means)
        self.standard_deviations = tuple(_rational(value) for value in standard_deviations)
        self.objectives = tuple(tuple(_rational(value) for value in row) for row in objectives)
        self.theta_bounds = tuple(_rational(value) for value in theta_bounds)
        self.variance_multiplier_bounds = tuple(_rational(value) for value in variance_multiplier_bounds)
        self.threshold, self.alpha = _rational(threshold), _rational(alpha)
        if not self.means or len(self.means) != len(self.standard_deviations) or len(self.means) != len(self.objectives):
            raise ValueError("Each design needs one offset, positive relative scale, and two public objectives")
        if any(value <= 0 for value in self.standard_deviations):
            raise ValueError("Relative standard deviations must be positive")
        if len(self.theta_bounds) != 2 or self.theta_bounds[0] >= self.theta_bounds[1]:
            raise ValueError("A nonempty compact theta interval is required")
        if len(self.variance_multiplier_bounds) != 2 or not 0 < self.variance_multiplier_bounds[0] < self.variance_multiplier_bounds[1]:
            raise ValueError("A nonempty compact, strictly positive variance-multiplier interval is required")
        if any(len(row) != 2 or any(not 0 <= value <= 1 for value in row) for row in self.objectives):
            raise ValueError("Two public minimization objectives must lie in [0,1]^2 with reference (1,1)")
        if not 0 < self.alpha < F(1, 2) or type(capacity) is not int or not 1 <= capacity <= 3:
            raise ValueError("Require 0 < alpha < 1/2 and integer capacity between 1 and 3")
        if any(type(value) is not int or value < 1 for value in (max_boxes, max_profile_evaluations)):
            raise ValueError("Box and profile-evaluation limits must be positive integers")
        if sum(F(3)**index / factorial(index) for index in range(9)) <= 20:
            raise ArithmeticError("The exact bound 3 > log(20) was not established")
        self.capacity = capacity
        self.max_boxes, self.max_profile_evaluations = max_boxes, max_profile_evaluations
        self.domain = ParameterBox(*self.theta_bounds, *self.variance_multiplier_bounds)
        self._cover = [(self.domain, 0)]  # second component: historical prefix already checked
        self._statistics = _Statistics(0, F(0), F(0), F(0), F(0), F(0))
        self._history = []
        self._pending = None
        self._reserved = set()
        self._log_lower_cache = {}
        self._probability_cache = None
        self._last_work = {"profile_evaluations": 0, "boxes_discarded": 0, "boxes_split": 0,
                           "profile_budget_exhausted": False, "box_capacity_reached": max_boxes == 1}
        self._total_profile_evaluations = 0
        self._last_cover_operations = []

    @property
    def observed_count(self) -> int:
        return self._statistics.count

    @property
    def outer_boxes(self) -> tuple[ParameterBox, ...]:
        return tuple(box for box, _ in self._cover)

    def prepare(self, key: int) -> dict:
        if type(key) is not int or not 0 <= key < len(self.means):
            raise ValueError("Unknown exact integer design key")
        if self._pending is not None:
            raise RuntimeError("The preceding prepared response is unresolved")
        if key in self._reserved:
            raise ValueError("A reserved online design cannot be repeated")
        stats = self._statistics
        prediction = stats.weighted_location / stats.precision if stats.precision else F(0)
        self._reserved.add(key)
        self._pending = (key, prediction)
        return {"key": key, "prediction_location": str(prediction),
                "prediction_variance_multiplier": "1", "known_offset": str(self.means[key]),
                "known_relative_sd": str(self.standard_deviations[key]),
                "prediction_uses_only_prior_observations": True}

    def observe_interval(self, key: int, midpoint, radius) -> dict:
        if self._pending is None or type(key) is not int or key != self._pending[0]:
            raise ValueError("A matching prediction must precede the response")
        midpoint, radius = _rational(midpoint), _rational(radius)
        if radius < 0:
            raise ValueError("The known response-interval radius must be nonnegative")
        prediction = self._pending[1]
        centered = midpoint - self.means[key]
        relative_variance = self.standard_deviations[key]**2
        variance_low, variance_high = self.variance_multiplier_bounds
        largest_center_distance = max(abs(centered - endpoint) for endpoint in self.theta_bounds)
        linear_error = radius * (largest_center_distance / variance_low + abs(centered - prediction)) / relative_variance
        curvature_error = radius**2 * max(abs(1 / variance_low - 1), abs(1 / variance_high - 1)) / (2 * relative_variance)
        old = self._statistics
        self._statistics = _Statistics(old.count + 1, old.precision + 1 / relative_variance,
            old.weighted_location + centered / relative_variance,
            old.weighted_square + centered**2 / relative_variance,
            old.predictive_square_loss + (centered - prediction)**2 / (2 * relative_variance),
            old.rounding_error_bound + linear_error + curvature_error)
        self._history.append(self._statistics)
        self._pending = None
        self._probability_cache = None
        self._refine_cover()
        return self.state()

    def _profile_lower(self, box: ParameterBox, stats: _Statistics) -> F:
        if stats.count == 0:
            return F(0)
        theta = min(box.theta_high, max(box.theta_low, stats.weighted_location / stats.precision))
        residual_square = stats.weighted_square - 2 * theta * stats.weighted_location + theta**2 * stats.precision
        if residual_square < 0:
            raise ArithmeticError("Exact weighted residual sum of squares cannot be negative")
        variance = min(box.variance_high, max(box.variance_low, residual_square / stats.count))
        if variance not in self._log_lower_cache:
            self._log_lower_cache[variance] = F(Interval.point(variance).log().lo)
        return (F(stats.count, 2) * self._log_lower_cache[variance]
                + residual_square / (2 * variance) - stats.predictive_square_loss - stats.rounding_error_bound)

    def profile_lower_bound(self, box: ParameterBox, *, time_index: int | None = None) -> F:
        """Reliable global lower bound on one historical logE envelope over a box."""
        if not isinstance(box, ParameterBox) or not (self.domain.theta_low <= box.theta_low <= box.theta_high <= self.domain.theta_high
                and self.domain.variance_low <= box.variance_low <= box.variance_high <= self.domain.variance_high):
            raise ValueError("The requested box must lie in the public domain")
        if time_index is None:
            stats = self._statistics
        elif type(time_index) is int and 1 <= time_index <= len(self._history):
            stats = self._history[time_index - 1]
        else:
            raise ValueError("Historical time_index must refer to an observed prefix")
        return self._profile_lower(box, stats)

    def _widths(self, box: ParameterBox) -> tuple[F, F]:
        return ((box.theta_high - box.theta_low) / (self.domain.theta_high - self.domain.theta_low),
                (box.variance_high - box.variance_low) / (self.domain.variance_high - self.domain.variance_low))

    def _split(self, box: ParameterBox) -> tuple[ParameterBox, ParameterBox]:
        theta_width, variance_width = self._widths(box)
        if theta_width >= variance_width:
            midpoint = (box.theta_low + box.theta_high) / 2
            return (ParameterBox(box.theta_low, midpoint, box.variance_low, box.variance_high),
                    ParameterBox(midpoint, box.theta_high, box.variance_low, box.variance_high))
        midpoint = (box.variance_low + box.variance_high) / 2
        return (ParameterBox(box.theta_low, box.theta_high, box.variance_low, midpoint),
                ParameterBox(box.theta_low, box.theta_high, midpoint, box.variance_high))

    def _refine_cover(self) -> None:
        queue, kept, serial = [], [], 0
        work = {"profile_evaluations": 0, "boxes_discarded": 0, "boxes_split": 0}
        operations = []

        def enqueue(box, checked):
            nonlocal serial
            serial += 1
            heapq.heappush(queue, (-max(self._widths(box)), serial, box, checked))

        for box, checked in self._cover:
            enqueue(box, checked)
        while queue:
            if work["profile_evaluations"] >= self.max_profile_evaluations:
                kept.extend((box, checked) for _, _, box, checked in queue)
                queue.clear()
                break
            _, _, box, checked = heapq.heappop(queue)
            excluded = False
            fully_checked = True
            # Children start at prefix zero; surviving parent checks remain valid forever.
            for index in range(len(self._history) - 1, checked - 1, -1):
                if work["profile_evaluations"] >= self.max_profile_evaluations:
                    fully_checked = False
                    break
                lower = self._profile_lower(box, self._history[index])
                work["profile_evaluations"] += 1
                if lower > self.log_threshold_upper:
                    excluded = True
                    work["boxes_discarded"] += 1
                    operations.append({"operation": "discard", "box": box.as_dict(),
                                       "historical_time_index": index + 1, "lower_bound": str(lower)})
                    break
            if excluded:
                continue
            if not fully_checked:
                kept.append((box, checked))
                continue
            checked = len(self._history)
            if len(kept) + len(queue) + 1 < self.max_boxes and work["profile_evaluations"] < self.max_profile_evaluations:
                children = self._split(box)
                for child in children:
                    enqueue(child, 0)
                work["boxes_split"] += 1
                operations.append({"operation": "split", "parent": box.as_dict(),
                                   "children": [child.as_dict() for child in children]})
            else:
                kept.append((box, checked))
        self._cover = sorted(kept, key=lambda item: (item[0].theta_low, item[0].variance_low, item[0].theta_high, item[0].variance_high))
        work["profile_budget_exhausted"] = work["profile_evaluations"] >= self.max_profile_evaluations
        work["box_capacity_reached"] = len(kept) >= self.max_boxes
        self._last_work = work
        self._last_cover_operations = operations
        self._total_profile_evaluations += work["profile_evaluations"]

    def probability_lower_bounds(self) -> list[F]:
        if self._probability_cache is not None:
            return list(self._probability_cache)
        result = []
        for mean, sd in zip(self.means, self.standard_deviations):
            if not self._cover:
                result.append(F(0))
                continue
            worst = None
            for box, _ in self._cover:
                margin = self.threshold - mean - box.theta_high
                variance = box.variance_high if margin >= 0 else box.variance_low
                signed_square = (1 if margin >= 0 else -1) * margin**2 / (variance * sd**2)
                if worst is None or signed_square < worst[0]:
                    worst = (signed_square, margin, variance)
            _, margin, variance = worst
            z_interval = Interval.point(margin) / (Interval.point(variance).sqrt() * Interval.point(sd))
            lower = F(normal_cdf_interval(z_interval).lo)
            if lower > 1:
                raise ArithmeticError("The CDF arithmetic returned an impossible lower probability above one")
            result.append(max(F(0), lower))
        self._probability_cache = tuple(result)
        return result

    def state(self) -> dict:
        return {"parameterization": "theta_and_variance_multiplier_v", "statistics": self._statistics.as_dict(),
                "outer_boxes": [dict(box.as_dict(), historical_prefix_checked=checked) for box, checked in self._cover],
                "outer_box_count": len(self._cover), "observed_count": self.observed_count,
                "reserved_keys": sorted(self._reserved), "pending_key": self._pending[0] if self._pending is not None else None,
                "last_update_work": dict(self._last_work), "total_profile_evaluations": self._total_profile_evaluations,
                "last_cover_operations": list(self._last_cover_operations),
                "boxes_not_checked_through_current_time": sum(checked < self.observed_count for _, checked in self._cover),
                "max_boxes": self.max_boxes, "max_profile_evaluations_per_update": self.max_profile_evaluations,
                "delta": "1/20", "log_threshold_upper": "3",
                "coverage_scope": "two_continuous_parameters_conditional_Gaussian_and_valid_observation_intervals",
                "numerical_scope": "rational_statistics_and_full_box_cover_with_outward_Decimal_log_and_CDF_intervals"}

    def recommend(self) -> dict:
        probabilities = self.probability_lower_bounds()
        candidates = tuple(key for key, value in enumerate(probabilities) if value >= 1 - self.alpha)
        winner, best_value = (), F(0)
        for size in range(1, min(self.capacity, len(candidates)) + 1):
            for keys in combinations(candidates, size):
                value = _hypervolume(self.objectives, keys)
                if value > best_value:
                    winner, best_value = keys, value
        status = "empty_confidence_set_abstention" if not self._cover else (
            "model_conditional_feasible_recommendation" if winner else "no_accepted_design_abstention")
        return {"keys": list(winner), "candidate_keys": list(candidates),
                "lower_probabilities": [str(value) for value in probabilities],
                "status": status, "exact_hypervolume": str(best_value)}
