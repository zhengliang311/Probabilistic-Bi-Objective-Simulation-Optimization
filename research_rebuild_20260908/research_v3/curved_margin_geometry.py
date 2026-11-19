"""Geometry-only counterpart of the verified curved-margin wrapper.

No integral, quantile selection, response, or simulator is evaluated here.
The formulas and exact tie-breaking match check_curved_margin_condition;
separation permits explicit reuse of identical pure event integrals.
"""
from fractions import Fraction as F
from functools import lru_cache

from .certified_numeric import Interval, normal_cdf_interval
from .fixed_look_attainment_decision import _public_inputs
from .location_scale_reference import _rational
from .margin_sufficient_condition import (
    BETA, SATISFIED, NOT_SATISFIED, UNDETERMINED,
    _at_least, _source, _portfolio_bounds,
)


@lru_cache(maxsize=16)
def _source_probabilities(means, scales, theta, variance):
    result = []
    for mean, scale in zip(means, scales):
        argument = Interval.point(-mean - theta) / Interval.point(variance * scale * scale).sqrt()
        result.append((argument, normal_cdf_interval(argument)))
    return tuple(result)


def _serialized(value):
    return [str(F(value.lo)), str(F(value.hi))]


def evaluate_curved_margin_geometry(means, standard_deviations, objectives, *,
                                    source_parameter, domain, rho, kappa, capacity=3):
    """Return the complete base/margin and finite-scale evidence, without integration."""
    means, scales, objectives, domain = _public_inputs(means, standard_deviations, objectives, domain, capacity)
    theta, variance = _source(source_parameter, domain)
    rho, kappa = map(_rational, (rho, kappa))
    if not 0 < rho <= 1 or not 0 < kappa < F(1, 10):
        raise ValueError("Require rho in (0,1] and kappa in (0,1/10)")
    base_statuses, margin_statuses, per_design = [], [], []
    for key, (argument, probability) in enumerate(_source_probabilities(means, scales, theta, variance)):
        base_status = _at_least(probability, BETA)
        margin_status = _at_least(probability, BETA + kappa)
        base_statuses.append(base_status)
        margin_statuses.append(margin_status)
        per_design.append({"key": key, "source_standardized_argument_interval": _serialized(argument),
                           "source_probability_interval": _serialized(probability),
                           "base_status": base_status, "margin_status": margin_status})
    base = _portfolio_bounds(objectives, base_statuses, capacity)
    margin = _portfolio_bounds(objectives, margin_statuses, capacity)
    base_lower, base_upper = F(base["H_L_exact"]), F(base["H_U_exact"])
    records = []
    selected_threshold, selected_scale, proof_keys = None, None, []
    for threshold in sorted(set(scales), reverse=True):
        classifications = [status if scale >= threshold else NOT_SATISFIED
                           for status, scale in zip(margin_statuses, scales)]
        bounds = _portfolio_bounds(objectives, classifications, capacity)
        lower, upper = F(bounds["H_L_exact"]), F(bounds["H_U_exact"])
        proven = lower > 0 and lower >= rho * base_upper
        records.append(dict(bounds, minimum_scale_threshold_exact=str(threshold), quality_proven=proven,
                            possible_quality_not_excluded=(upper >= rho * base_lower if base_lower > 0 else None)))
        if proven and selected_threshold is None:
            proof_keys = bounds["lower_optimizer_keys"]
            if not proof_keys:
                raise ArithmeticError("Positive hypervolume requires a nonempty witness")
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
    return {
        "quality_status": quality_status, "proof_portfolio_keys": proof_keys,
        "selected_minimum_scale_exact": None if selected_scale is None else str(selected_scale),
        "selected_scale_threshold_exact": None if selected_threshold is None else str(selected_threshold),
        "scale_thresholds": records, "base": base, "margin": margin, "per_design": per_design,
        "H_base_L": base["H_L_exact"], "H_base_U": base["H_U_exact"],
        "H_margin_L": margin["H_L_exact"], "H_margin_U": margin["H_U_exact"],
        "source_parameter": {"theta": str(theta), "variance_multiplier": str(variance)},
        "public_domain": domain.as_dict(), "rho": str(rho), "kappa": str(kappa),
        "capacity": capacity, "beta": str(BETA),
        "integrals_evaluated": 0, "new_simulation_calls": 0, "observed_response_reads": 0,
    }
