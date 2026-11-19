"""A curved Gaussian sufficient event and separately verified quality witness.

The pure probability interface never returns an actual-success lower bound.
The wrapper publishes such a bound only after source-margin, positive quality,
and a conservative rational normal-ordinate check all pass. No observation or
simulator is accessed, and the analytical source never reaches a decision rule.
"""
from __future__ import annotations

from fractions import Fraction as F
import heapq

from .attainment_distributions import chi_square_tail_interval, verified_single_look_constants
from .certified_numeric import Interval, normal_cdf_interval
from .constructive_attainment import leaf_enclosure
from .fixed_look_attainment_decision import _public_inputs
from .location_scale_reference import _rational
from .margin_sufficient_condition import (
    BETA, SUPPORTED_SAMPLE_SIZES, SATISFIED, NOT_SATISFIED, UNDETERMINED,
    _at_least, _at_most, _source, _portfolio_bounds,
)


def _json_interval(value):
    return [str(F(value.lo)), str(F(value.hi))]


def _work_bounds(tolerance, max_leaves):
    tolerance = _rational(tolerance)
    if tolerance <= 0 or type(max_leaves) is not int or not 1 <= max_leaves <= 4096:
        raise ValueError("Require positive exact tolerance and integer max_leaves in [1,4096]")
    return tolerance


def _cell_record(cell):
    return {
        "left": str(cell["left"]), "right": str(cell["right"]),
        "branch": cell["branch"],
        "integral_interval": [str(cell["lower"]), str(cell["upper"])],
        "midpoint_integrand_interval": _json_interval(cell["midpoint_integrand"]),
        "second_derivative_bound_exact": str(cell["second_derivative_bound"]),
        "conditional_probability_range": _json_interval(cell["conditional_range"]),
        "chi_square_mass_interval": _json_interval(cell["mass"]),
        "derivative_bound_components": {name: str(value) for name, value in cell["components"].items()},
        "method": cell["method"],
    }


def curved_probability_bounds(sample_size, precision, minimum_scale, r, *,
                              tolerance=F(1, 10**6), max_leaves=4096):
    """Enclose only the event probability for exact N,T,s,r inputs.

    No quantile or source-quality premise is asserted by this function.
    In particular, it has no actual safe-success field. When r<=z_plus the
    sufficient event is defined to be empty before any squaring of r.
    """
    tolerance = _work_bounds(tolerance, max_leaves)
    if type(sample_size) is not int or sample_size not in SUPPORTED_SAMPLE_SIZES:
        raise ValueError("Use a specified sample size 12,24,32")
    precision, minimum_scale, r = map(_rational, (precision, minimum_scale, r))
    if precision <= 0 or minimum_scale <= 0:
        raise ValueError("Precision and minimum scale must be strictly positive")
    degrees = sample_size - 1
    critical = verified_single_look_constants(degrees)
    student, chi, z_plus = (F(critical[name]) for name in
                            ("student_upper_critical", "chi_square_lower_critical", "z_plus"))
    empty = r <= z_plus
    result = {
        "sample_size": sample_size, "degrees_of_freedom": degrees,
        "precision_exact": str(precision), "minimum_scale_exact": str(minimum_scale),
        "r_exact": str(r), "q_max_exact": None,
        "finite_integration_upper_exact": str(chi), "tail_cutoff": "256",
        "empty_event": empty, "integral_interval": ["0", "0"],
        "integral_width_exact": "0", "converged": True,
        "tolerance_exact": str(tolerance), "max_leaves": max_leaves,
        "leaves": 0, "splits": 0, "final_leaves": [], "split_trace": [],
        "initial_segments": [], "initial_cell_intervals": [],
        "tail_success_interval": ["0", "0"],
        "raw_tail_probability_interval": None,
        "critical_values": critical,
        "probability_scope": "pure_curved_event_only; no_source_margin_or_quality_premise_established",
        "upper_endpoint_scope": "upper_bound_for_this_r_event_only; not_for_actual_algorithm_success_or_the_exact_quantile_event",
        "event_definition": "c<=Q<=c*(r/z_plus)^2 and -t*sqrt(Q/nu)<=Z<=sqrt(T)*s*r-(t/sqrt(nu)+sqrt(T/c)*s*z_plus)*sqrt(Q), when r>z_plus",
        "arithmetic": "exact rational inputs and endpoints; outward Decimal coefficients and smooth midpoint enclosures",
        "new_simulation_calls": 0, "observed_response_reads": 0,
    }
    if empty:
        result["empty_reason"] = "r_not_strictly_above_z_plus; squaring_r_does_not_define_a_positive_event"
        return result
    q_max = chi * (r / z_plus)**2
    upper_endpoint = min(F(256), q_max)
    D = Interval.point(student * student / degrees).sqrt()
    A = Interval.point(precision).sqrt() * (minimum_scale * r)
    B = D + Interval.point(precision / chi).sqrt() * (minimum_scale * z_plus)
    segment = {"left": chi, "right": upper_endpoint, "branch": "finite_location", "A": A, "B": B, "D": D}
    result.update(q_max_exact=str(q_max), finite_integration_upper_exact=str(upper_endpoint),
        initial_segments=[{"left": str(chi), "right": str(upper_endpoint), "branch": "finite_location",
                           "A_interval": _json_interval(A), "B_interval": _json_interval(B), "D_interval": _json_interval(D)}])
    tail_upper = F(0)
    if q_max > 256:
        tail = chi_square_tail_interval(degrees, cutoff=F(256))
        tail_upper = F(tail.hi)
        result["raw_tail_probability_interval"] = _json_interval(tail)
    result["tail_success_interval"] = ["0", str(tail_upper)]
    initial = leaf_enclosure(segment, chi, upper_endpoint, degrees)
    leaves = {0: initial}
    heap = [(-(initial["upper"] - initial["lower"]), chi, 0)]
    lower, upper = initial["lower"], initial["upper"] + tail_upper
    serial, splits, trace = 1, 0, []
    result["initial_cell_intervals"] = [{"left": str(chi), "right": str(upper_endpoint),
                                          "integral_interval": [str(initial["lower"]), str(initial["upper"])]}]
    while min(F(1), upper) - lower > tolerance and len(leaves) < max_leaves:
        _, _, identity = heapq.heappop(heap)
        parent = leaves.pop(identity)
        if parent["upper"] == parent["lower"]:
            leaves[identity] = parent
            break
        midpoint = (parent["left"] + parent["right"]) / 2
        lower -= parent["lower"]
        upper -= parent["upper"]
        children = []
        for left, right in ((parent["left"], midpoint), (midpoint, parent["right"])):
            cell = leaf_enclosure(segment, left, right, degrees)
            leaves[serial] = cell
            heapq.heappush(heap, (-(cell["upper"] - cell["lower"]), left, serial))
            serial += 1
            lower += cell["lower"]
            upper += cell["upper"]
            children.append({"left": str(left), "right": str(right),
                             "integral_interval": [str(cell["lower"]), str(cell["upper"])]})
        splits += 1
        trace.append({"split": splits, "parent_left": str(parent["left"]), "parent_right": str(parent["right"]),
                      "parent_uncertainty": str(parent["upper"] - parent["lower"]), "children": children})
    upper = min(F(1), upper)
    if not 0 <= lower <= upper <= 1:
        raise ArithmeticError("The completed probability enclosure contradicts [0,1]")
    result.update(integral_interval=[str(lower), str(upper)], integral_width_exact=str(upper - lower),
                  converged=upper - lower <= tolerance, leaves=len(leaves), splits=splits,
                  split_trace=trace, final_leaves=[_cell_record(cell) for cell in sorted(leaves.values(), key=lambda cell: cell["left"])])
    return result


def check_curved_margin_condition(means, standard_deviations, objectives, *, source_parameter,
                                  domain, sampling_keys, rho, kappa, r, eta=None, capacity=3,
                                  tolerance=F(1, 10**6), max_leaves=4096):
    """Verify a complete positive-quality witness before releasing a lower bound.

    Every public scale threshold is considered, highest first. Each uses the
    complete proven/possible margin set and an exact capacity-constrained HV
    optimization. The selected witness is an analysis device, never supplied
    to the recommendation rule. An insufficient event does not disprove the
    actual algorithm's success probability.
    """
    tolerance = _work_bounds(tolerance, max_leaves)
    means, scales, objectives, domain = _public_inputs(means, standard_deviations, objectives, domain, capacity)
    keys = tuple(sampling_keys)
    if (len(keys) not in SUPPORTED_SAMPLE_SIZES or len(keys) > len(means) or
            any(type(key) is not int or not 0 <= key < len(means) for key in keys) or
            len(set(keys)) != len(keys)):
        raise ValueError("Use distinct valid integer sampling keys with N=12,24,32 and N<=design count")
    theta, variance = _source(source_parameter, domain)
    rho, kappa, r = map(_rational, (rho, kappa, r))
    eta = None if eta is None else _rational(eta)
    if not 0 < rho <= 1 or not 0 < kappa < F(1, 10):
        raise ValueError("Require rho in (0,1] and kappa in (0,1/10)")
    if eta is not None and not 0 <= eta <= 1:
        raise ValueError("A supplied probability requirement must lie in [0,1]")
    critical = verified_single_look_constants(len(keys) - 1)
    r_probability = normal_cdf_interval(Interval.point(r))
    r_status = _at_most(r_probability, BETA + kappa)
    base_statuses, margin_statuses, per_design = [], [], []
    for key, (mean, scale) in enumerate(zip(means, scales)):
        argument = Interval.point(-mean - theta) / Interval.point(variance * scale * scale).sqrt()
        probability = normal_cdf_interval(argument)
        base_status = _at_least(probability, BETA)
        margin_status = _at_least(probability, BETA + kappa)
        base_statuses.append(base_status)
        margin_statuses.append(margin_status)
        per_design.append({"key": key, "source_standardized_argument_interval": _json_interval(argument),
                           "source_probability_interval": _json_interval(probability),
                           "base_status": base_status, "margin_status": margin_status})
    base = _portfolio_bounds(objectives, base_statuses, capacity)
    margin = _portfolio_bounds(objectives, margin_statuses, capacity)
    base_lower, base_upper = F(base["H_L_exact"]), F(base["H_U_exact"])
    threshold_records = []
    selected_threshold, selected_scale, proof_keys = None, None, []
    for threshold in sorted(set(scales), reverse=True):
        classifications = [status if scale >= threshold else NOT_SATISFIED
                           for status, scale in zip(margin_statuses, scales)]
        bounds = _portfolio_bounds(objectives, classifications, capacity)
        lower, upper = F(bounds["H_L_exact"]), F(bounds["H_U_exact"])
        proven = lower > 0 and lower >= rho * base_upper
        row = dict(bounds, minimum_scale_threshold_exact=str(threshold), quality_proven=proven,
                   possible_quality_not_excluded=(upper >= rho * base_lower if base_lower > 0 else None))
        threshold_records.append(row)
        if proven and selected_threshold is None:
            proof_keys = bounds["lower_optimizer_keys"]
            if not proof_keys:
                raise ArithmeticError("A positive hypervolume proof requires a nonempty witness")
            selected_threshold = threshold
            selected_scale = min(scales[key] for key in proof_keys)
    if base_upper == 0:
        quality_status = "relative_reference_undefined"
    elif selected_threshold is not None:
        quality_status = SATISFIED
    elif base_lower > 0 and F(margin["H_U_exact"]) < rho * base_lower:
        quality_status = NOT_SATISFIED
    else:
        quality_status = UNDETERMINED
    precision = sum((1 / (scales[key] * scales[key]) for key in keys), F(0))
    premises = quality_status == SATISFIED and r_status == SATISFIED
    integration = None
    safe_lower = F(0)
    if premises:
        integration = curved_probability_bounds(len(keys), precision, selected_scale, r,
                                                tolerance=tolerance, max_leaves=max_leaves)
        safe_lower = F(integration["integral_interval"][0])
    eta_status = "not_specified" if eta is None else (SATISFIED if premises and safe_lower >= eta else UNDETERMINED)
    if eta is None:
        event_eta_status = "not_specified"
    elif integration is None:
        event_eta_status = "not_evaluated"
    else:
        lo, hi = map(F, integration["integral_interval"])
        event_eta_status = SATISFIED if lo >= eta else NOT_SATISFIED if hi < eta else UNDETERMINED
    return {
        "quality_status": quality_status, "r_status": r_status,
        "eta_status": eta_status, "event_eta_status": event_eta_status,
        "application_requirement_proven": None if eta is None else (premises and eta_status == SATISFIED),
        "safe_success_lower_exact": str(safe_lower),
        "proof_portfolio_keys": proof_keys,
        "selected_minimum_scale_exact": None if selected_scale is None else str(selected_scale),
        "selected_scale_threshold_exact": None if selected_threshold is None else str(selected_threshold),
        "scale_thresholds": threshold_records, "base": base, "margin": margin,
        "H_base_L": base["H_L_exact"], "H_base_U": base["H_U_exact"],
        "H_margin_L": margin["H_L_exact"], "H_margin_U": margin["H_U_exact"],
        "per_design": per_design, "r_CDF_interval": _json_interval(r_probability),
        "integration": integration,
        "sample_size": len(keys), "degrees_of_freedom": len(keys) - 1,
        "T_exact": str(precision), "r_exact": str(r),
        "r_strictly_above_z_plus": r > F(critical["z_plus"]),
        "rho": str(rho), "kappa": str(kappa), "beta": str(BETA),
        "eta": None if eta is None else str(eta),
        "sampling_keys": list(keys), "capacity": capacity, "reference": ["1", "1"],
        "means": [str(value) for value in means],
        "standard_deviations": [str(value) for value in scales],
        "objectives": [[str(value) for value in row] for row in objectives],
        "source_parameter": {"theta": str(theta), "variance_multiplier": str(variance)},
        "public_domain": domain.as_dict(), "critical_values": critical,
        "tolerance_exact": str(tolerance), "max_leaves": max_leaves,
        "source_parameter_role": "analysis_only; never_used_by_the_terminal_decision",
        "probability_scope": "the_same_ideal_Gaussian_fixed_sample_rule_at_parameters_with_a_proven_positive_margin_quality_witness",
        "r_scope": "given_r_CDF_checked_without_inverse; its_event_may_be_a_strict_subset_of_the_exact_margin_quantile_event",
        "event_eta_scope": "failure_of_this_sufficient_event_to_reach_eta_does_not_bound_actual_algorithm_success",
        "sampling_assumptions_checked": False,
        "sampling_assumptions": "ideal independent Gaussian responses and an order fixed independently of responses are caller assumptions",
        "new_simulation_calls": 0, "observed_response_reads": 0,
    }
