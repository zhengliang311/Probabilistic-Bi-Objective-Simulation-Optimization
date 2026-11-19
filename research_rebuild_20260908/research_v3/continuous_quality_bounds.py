"""Computable portfolio-quality bounds over a continuous Gaussian box cover.

For beta > 1/2, feasibility is theta + Phi^{-1}(beta)*s*sqrt(v)
<= threshold - m. Thus the low/low corner maximizes the feasible set in
each box. This statement concerns feasibility, not variance monotonicity of
the Gaussian CDF for every signed standardized argument.
"""
from __future__ import annotations

from fractions import Fraction as F
from functools import lru_cache
from collections.abc import Mapping

from .certified_numeric import Interval, normal_cdf_interval
from .location_scale_reference import ParameterBox, _rational


def _box(value) -> ParameterBox:
    if isinstance(value, ParameterBox):
        return value
    if not isinstance(value, Mapping):
        raise TypeError("Use a ParameterBox or a dictionary with two exact rational intervals")
    theta, variance = value["theta_bounds"], value["variance_multiplier_bounds"]
    if len(theta) != 2 or len(variance) != 2:
        raise ValueError("A box requires exactly two endpoints per coordinate")
    return ParameterBox(*theta, *variance)


def _hv(objectives, keys) -> F:
    area, previous = F(0), F(1)
    for key in sorted(keys, key=lambda key: (objectives[key][0], objectives[key][1], key)):
        first, second = objectives[key]
        if second < previous:
            area += (1 - first) * (previous - second)
            previous = second
    return area


@lru_cache(maxsize=4096)
def _optimal_hv(objectives, keys, capacity):
    """Exact O(capacity*n^2) dynamic program on nondominated 2D points."""
    frontier, best_second = [], F(2)
    for key in sorted(keys, key=lambda key: (objectives[key][0], objectives[key][1], key)):
        if objectives[key][1] < best_second:
            frontier.append(key)
            best_second = objectives[key][1]
    best_value, best_keys = F(0), ()
    previous = {}
    for size in range(1, min(capacity, len(frontier)) + 1):
        current = {}
        for index, key in enumerate(frontier):
            x, y = objectives[key]
            if size == 1:
                value, chosen = (1-x)*(1-y), (key,)
            else:
                alternatives = [(old_value + (1-x)*(objectives[frontier[old_index]][1]-y), tuple(sorted(old_keys + (key,))))
                                for old_index, (old_value, old_keys) in previous.items() if old_index < index]
                if not alternatives:
                    continue
                value, chosen = min(alternatives, key=lambda item: (-item[0], item[1]))
            current[index] = (value, chosen)
            if value > best_value or value == best_value and chosen < best_keys:
                best_value, best_keys = value, chosen
        previous = current
    return best_value, best_keys


@lru_cache(maxsize=16384)
def _cdf_signed_square(value: F) -> Interval:
    """The exact signed square orders z; only its final square root is enclosed."""
    z = Interval.point(abs(value)).sqrt()
    return normal_cdf_interval(-z if value < 0 else z)


def _signed_square(margin: F, variance: F, sd: F) -> F:
    return (1 if margin >= 0 else -1) * margin**2 / (variance * sd**2)


def evaluate_quality_bounds(means, standard_deviations, objectives, boxes, *, domain,
                            threshold=F(0), beta=F(9, 10), capacity=3,
                            recommendation_keys=(), target_relative=None, target_additive=None):
    """Return JSON-ready exact bounds, conditional on model and coverage.

    The lower optimization endpoint describes sup over the *box union* only;
    it is not a lower bound on the optimum in the unknown true world or in
    an enclosed smaller confidence set. An uncertified input recommendation
    never receives a regret/relative-quality guarantee or a positive stop flag.
    Empty covers receive no numerical quality guarantee.
    """
    means = tuple(_rational(value) for value in means)
    scales = tuple(_rational(value) for value in standard_deviations)
    objectives = tuple(tuple(_rational(value) for value in row) for row in objectives)
    threshold, beta = _rational(threshold), _rational(beta)
    domain, boxes = _box(domain), tuple(_box(value) for value in boxes)
    keys = tuple(recommendation_keys)
    if not means or len(means) != len(scales) or len(means) != len(objectives):
        raise ValueError("Every design requires one offset, relative scale, and objective pair")
    if any(scale <= 0 for scale in scales):
        raise ValueError("Relative standard deviations must be strictly positive")
    if any(len(row) != 2 or any(not 0 <= value <= 1 for value in row) for row in objectives):
        raise ValueError("Two minimization objectives must lie in [0,1]^2; reference is (1,1)")
    if not F(1, 2) < beta < 1 or type(capacity) is not int or not 1 <= capacity <= 3:
        raise ValueError("Require beta in (1/2,1) and exact integer capacity in {1,2,3}")
    if len(keys) > capacity or any(type(key) is not int or not 0 <= key < len(means) for key in keys) or len(set(keys)) != len(keys):
        raise ValueError("Recommendation keys must be distinct exact integers within the design set and capacity")
    for box in boxes:
        if not (domain.theta_low <= box.theta_low <= box.theta_high <= domain.theta_high and
                domain.variance_low <= box.variance_low <= box.variance_high <= domain.variance_high):
            raise ValueError("Every closed box must be contained in the public domain")
    relative = None if target_relative is None else _rational(target_relative)
    additive = None if target_additive is None else _rational(target_additive)
    if relative is not None and not 0 < relative <= 1:
        raise ValueError("The relative target must lie in (0,1]")
    if additive is not None and additive < 0:
        raise ValueError("The additive target must be nonnegative")
    result = {"status": "empty_confidence_set_abstention", "box_count": len(boxes),
        "domain": domain.as_dict(), "beta": str(beta), "capacity": capacity, "reference": ["1", "1"],
        "recommendation_keys": list(keys), "recommendation_hypervolume_exact": None,
        "quality_upper_bound_exact": None, "cover_optimum_lower_bound_exact": None,
        "corner_classification_width_exact": None, "recommendation_certified_feasible_on_cover": None,
        "additive_regret_upper_bound_exact": None, "relative_quality_lower_bound_exact": None,
        "target_relative": None if relative is None else str(relative), "target_additive": None if additive is None else str(additive),
        "target_relative_met": False, "target_additive_met": False,
        "corner_bounds": [], "recommendation_probability_lower_bounds": [],
        "unique_lower_corners": 0, "nondominated_lower_corners": 0, "dominated_lower_corners_removed": 0,
        "cdf_interval_requests": 0, "distinct_standardized_arguments": 0, "uncertain_corner_design_classifications": 0,
        "scope": "conditional_Gaussian_model_and_true_parameter_in_the_nonempty_box_cover",
        "lower_endpoint_scope": "supremum_of_world_optimal_HV_over_the_box_union_only; not_the_true_world_optimum",
        "stop_scope": "sufficient_quality_condition_only; failure_to_meet_it_does_not_prove_unattainability"}
    if not boxes:
        return result
    corners = sorted({(box.theta_low, box.variance_low) for box in boxes})
    frontier, smallest_variance = [], None
    for theta, variance in corners:
        if smallest_variance is None or variance < smallest_variance:
            frontier.append((theta, variance))
            smallest_variance = variance
    result.update(unique_lower_corners=len(corners), nondominated_lower_corners=len(frontier),
                  dominated_lower_corners_removed=len(corners)-len(frontier))
    arguments = set()

    def probability(argument):
        result["cdf_interval_requests"] += 1
        arguments.add(argument)
        return _cdf_signed_square(argument)

    upper, lower = F(0), F(0)
    for theta, variance in frontier:
        proven, possible, uncertain, classifications = [], [], [], []
        for key, (mean, scale) in enumerate(zip(means, scales)):
            argument = _signed_square(threshold-mean-theta, variance, scale)
            interval = probability(argument)
            lo, hi = F(interval.lo), F(interval.hi)
            if lo >= beta:
                label = "proven_feasible"
                proven.append(key)
                possible.append(key)
            elif hi < beta:
                label = "proven_infeasible"
            else:
                label = "undetermined_included_in_upper"
                possible.append(key)
                uncertain.append(key)
            classifications.append({"key": key, "probability_interval": [str(interval.lo), str(interval.hi)], "classification": label})
        corner_lower, lower_keys = _optimal_hv(objectives, tuple(proven), capacity)
        corner_upper, upper_keys = _optimal_hv(objectives, tuple(possible), capacity)
        lower, upper = max(lower, corner_lower), max(upper, corner_upper)
        result["uncertain_corner_design_classifications"] += len(uncertain)
        result["corner_bounds"].append({"theta": str(theta), "variance_multiplier": str(variance),
            "proven_feasible_keys": proven, "possibly_feasible_keys": possible, "undetermined_keys": uncertain,
            "optimum_lower_exact": str(corner_lower), "optimum_upper_exact": str(corner_upper),
            "lower_optimizer_keys": list(lower_keys), "upper_optimizer_keys": list(upper_keys),
            "design_classifications": classifications})
    safe = True
    for key in keys:
        arguments_for_key = []
        for box in boxes:
            margin = threshold-means[key]-box.theta_high
            variance = box.variance_high if margin >= 0 else box.variance_low
            arguments_for_key.append(_signed_square(margin, variance, scales[key]))
        worst = min(arguments_for_key)
        bound = F(probability(worst).lo)
        safe = safe and bound >= beta
        result["recommendation_probability_lower_bounds"].append({"key": key, "probability_lower_bound": str(bound), "worst_signed_square": str(worst)})
    recommendation_hv = _hv(objectives, keys)
    result.update(status="certified_quality_bound" if safe else "recommendation_feasibility_not_certified",
        recommendation_hypervolume_exact=str(recommendation_hv), quality_upper_bound_exact=str(upper),
        cover_optimum_lower_bound_exact=str(lower), corner_classification_width_exact=str(upper-lower),
        recommendation_certified_feasible_on_cover=safe, distinct_standardized_arguments=len(arguments))
    if safe:
        if recommendation_hv > upper:
            raise ArithmeticError("A uniformly feasible portfolio cannot exceed the cover optimum upper bound")
        regret = upper-recommendation_hv
        result["additive_regret_upper_bound_exact"] = str(regret)
        result["target_additive_met"] = additive is not None and regret <= additive
        if upper:
            result["relative_quality_lower_bound_exact"] = str(recommendation_hv/upper)
            result["target_relative_met"] = relative is not None and recommendation_hv >= relative*upper
        else:
            result["status"] = "zero_cover_optimum_relative_quality_undefined"
    return result
