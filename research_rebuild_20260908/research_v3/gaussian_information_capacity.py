"""Finite observation information bounds for a common Gaussian location/scale.

These calculations concern any common, parameter-independent algorithm using
at most N original responses without repeating a full design. They do not
measure the information actually used by a particular fitted predictor.
"""
from __future__ import annotations

from fractions import Fraction as F

from .certified_numeric import Interval
from .location_scale_reference import _rational


def gaussian_kl_capacity(scales, source_parameter, alternative_parameter, budget):
    scales = tuple(_rational(value) for value in scales)
    if not scales or any(value <= 0 for value in scales):
        raise ValueError("Every public relative standard deviation must be positive")
    if type(budget) is not int or not 0 <= budget <= len(scales):
        raise ValueError("Budget counts original responses and cannot exceed the unique design count")
    theta0, variance0 = map(_rational, source_parameter)
    theta1, variance1 = map(_rational, alternative_parameter)
    if variance0 <= 0 or variance1 <= 0:
        raise ValueError("Variance multipliers must be positive")
    order = tuple(sorted(range(len(scales)), key=lambda key: (scales[key]**2, key)))
    precision = sum((1 / scales[key]**2 for key in order[:budget]), F(0))
    constant = (Interval.point(variance1 / variance0).log() + Interval.point(variance0 / variance1 - 1)) / Interval.point(2)
    variable = (theta0 - theta1)**2 / (2 * variance1)
    capacity = Interval.point(budget) * constant + Interval.point(variable * precision)
    lower, upper = max(F(0), F(capacity.lo)), max(F(0), F(capacity.hi))
    return {"budget": budget, "source_parameter": [str(theta0), str(variance0)],
            "alternative_parameter": [str(theta1), str(variance1)],
            "kl_direction": "source_to_alternative", "capacity_interval": [str(lower), str(upper)],
            "largest_information_design_keys": list(order[:budget]), "top_precision_sum_exact": str(precision),
            "variance_term_interval": [str(F(constant.lo)), str(F(constant.hi))],
            "location_term_coefficient_exact": str(variable),
            "scope": "upper bound on raw-response transcript KL for any common adaptive algorithm, at most N calls, each full design at most once"}


def binary_kl_interval(probability, reference_probability):
    probability, reference_probability = _rational(probability), _rational(reference_probability)
    if not 0 <= probability <= 1 or not 0 < reference_probability < 1:
        raise ValueError("Invalid binary probabilities")
    value = Interval.point(0)
    if probability > 0:
        value = value + Interval.point(probability) * Interval.point(probability / reference_probability).log()
    if probability < 1:
        value = value + Interval.point(1 - probability) * Interval.point((1 - probability) / (1 - reference_probability)).log()
    return (max(F(0), F(value.lo)), max(F(0), F(value.hi)))


def success_probability_upper(capacity_upper, *, alternative_event_probability_upper=F(1, 20), iterations=56):
    capacity_upper, delta = _rational(capacity_upper), _rational(alternative_event_probability_upper)
    if capacity_upper < 0 or not 0 < delta < 1:
        raise ValueError("Nonnegative information and an alternative event bound in (0,1) are required")
    if type(iterations) is not int or not 1 <= iterations <= 256:
        raise ValueError("The fixed arithmetic work count must be a positive integer no larger than 256")
    if capacity_upper == 0:
        return {"success_probability_upper_exact": str(delta), "inverse_root_bracket": [str(delta), str(delta)],
                "nontrivial_bound": True, "bisections": 0, "reason": "zero information implies identical event probability"}
    endpoint_lower, _ = binary_kl_interval(F(1), delta)
    if capacity_upper >= endpoint_lower:
        return {"success_probability_upper_exact": "1", "inverse_root_bracket": [str(delta), "1"],
                "nontrivial_bound": False, "bisections": 0, "reason": "information is not proved below log(1/delta)"}
    lower, upper = delta, F(1)
    count = 0
    undecided = False
    for _ in range(iterations):
        midpoint = (lower + upper) / 2
        kl_lower, kl_upper = binary_kl_interval(midpoint, delta)
        count += 1
        if kl_lower > capacity_upper:
            upper = midpoint
        elif kl_upper <= capacity_upper:
            lower = midpoint
        else:
            undecided = True
            break
    return {"success_probability_upper_exact": str(upper), "inverse_root_bracket": [str(lower), str(upper)],
            "nontrivial_bound": upper < 1, "bisections": count, "arithmetic_comparison_unresolved": undecided,
            "reason": "directed inversion of increasing binary KL on [delta,1] using an upper transcript KL bound"}


def required_information_for_success(target_success, *, error_probability=F(1, 20)):
    target_success, error_probability = _rational(target_success), _rational(error_probability)
    if not 0 < error_probability < target_success <= 1:
        raise ValueError("Target success must exceed the error bound")
    lower, upper = binary_kl_interval(target_success, error_probability)
    return {"target_success": str(target_success), "required_information_interval": [str(lower), str(upper)],
            "interpretation": "necessary information only; a smaller achievable KL upper bound proves the target impossible under the stated safety class"}
