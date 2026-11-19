"""Check a sufficient margin condition for one fixed Gaussian terminal rule.

Only public design quantities and an analysis source parameter are consumed.
No responses, simulator, files, or learner state are accessed. The source
parameter is for evaluating this condition, never an input to the actual
terminal decision. Exact input validation and outward probability intervals
retain three-way classifications when a comparison cannot be resolved.
"""
from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal
from fractions import Fraction as F

from .attainment_distributions import (
    chi_square_cdf_interval,
    verified_single_look_constants,
)
from .certified_numeric import Interval, normal_cdf_interval
from .continuous_quality_bounds import _optimal_hv
from .fixed_look_attainment_decision import _public_inputs
from .location_scale_reference import _rational


BETA = F(9, 10)
SUPPORTED_SAMPLE_SIZES = (12, 24, 32)
SATISFIED = "proven_satisfied"
NOT_SATISFIED = "proven_not_satisfied"
UNDETERMINED = "undetermined"


def _serialized_interval(value):
    return [str(F(value.lo)), str(F(value.hi))]


def _probability(value):
    """Intersect a proved probability enclosure with its mathematical range."""
    lower, upper = max(Decimal(0), value.lo), min(Decimal(1), value.hi)
    if lower > upper:
        raise ArithmeticError("The probability enclosure contradicts [0,1]")
    return Interval(lower, upper)


def _at_least(value, threshold):
    if F(value.lo) >= threshold:
        return SATISFIED
    if F(value.hi) < threshold:
        return NOT_SATISFIED
    return UNDETERMINED


def _at_most(value, threshold):
    if F(value.hi) <= threshold:
        return SATISFIED
    if F(value.lo) > threshold:
        return NOT_SATISFIED
    return UNDETERMINED


def _joint(first, second):
    if first == SATISFIED and second == SATISFIED:
        return SATISFIED
    if first == NOT_SATISFIED or second == NOT_SATISFIED:
        return NOT_SATISFIED
    return UNDETERMINED


def _source(value, domain):
    if isinstance(value, Mapping):
        if "theta" not in value or "variance_multiplier" not in value:
            raise ValueError("A source mapping requires theta and variance_multiplier")
        coordinates = (value["theta"], value["variance_multiplier"])
    else:
        if isinstance(value, (str, bytes)):
            raise TypeError("Use a source mapping or a pair of exact coordinates")
        coordinates = tuple(value)
        if len(coordinates) != 2:
            raise ValueError("A source requires exactly two coordinates")
    theta, variance = map(_rational, coordinates)
    if not (domain.theta_low <= theta <= domain.theta_high and
            domain.variance_low <= variance <= domain.variance_high):
        raise ValueError("The source parameter must lie in the entire public domain")
    return theta, variance


def _rectangle(sample_size, q_star, z_star):
    if type(sample_size) is not int or sample_size not in SUPPORTED_SAMPLE_SIZES:
        raise ValueError("Use one specified sample size 12, 24, or 32")
    q_star, z_star = map(_rational, (q_star, z_star))
    degrees = sample_size - 1
    critical = verified_single_look_constants(degrees)
    student = F(critical["student_upper_critical"])
    chi = F(critical["chi_square_lower_critical"])
    if not chi < q_star <= 256:
        raise ValueError("Require c < q_star <= 256")
    a0_squared = student * student * chi / degrees
    # For z < 0, z > -sqrt(a0_squared) iff z^2 < a0_squared.
    # Equality is excluded. Positive z, including zero, is always allowed.
    if z_star < 0 and z_star * z_star >= a0_squared:
        raise ValueError("Require z_star > -t*sqrt(c/nu), with strict real comparison")
    a0 = Interval.point(a0_squared).sqrt()
    chi_at_c = chi_square_cdf_interval(chi, degrees)
    chi_at_q = chi_square_cdf_interval(q_star, degrees)
    phi_at_z = normal_cdf_interval(Interval.point(z_star))
    phi_at_minus_a0 = normal_cdf_interval(-a0)
    phi_at_a0 = normal_cdf_interval(a0)
    chi_mass = _probability(chi_at_q - chi_at_c)
    normal_mass = _probability(phi_at_z - phi_at_minus_a0)
    pi = _probability(chi_mass * normal_mass)
    supremum = _probability((1 - chi_at_c) * phi_at_a0)
    return {
        "sample_size": sample_size,
        "degrees": degrees,
        "q_star": q_star,
        "z_star": z_star,
        "student": student,
        "chi": chi,
        "a0_squared": a0_squared,
        "a0": a0,
        "pi": pi,
        "supremum": supremum,
        "critical": critical,
        "chi_at_c": chi_at_c,
        "chi_at_q": chi_at_q,
        "phi_at_z": phi_at_z,
        "phi_at_minus_a0": phi_at_minus_a0,
        "phi_at_a0": phi_at_a0,
        "chi_mass": chi_mass,
        "normal_mass": normal_mass,
    }


def _rectangle_record(values):
    return {
        "sample_size": values["sample_size"],
        "degrees_of_freedom": values["degrees"],
        "q_star": str(values["q_star"]),
        "z_star": str(values["z_star"]),
        "a0_squared_exact": str(values["a0_squared"]),
        "a0_interval": _serialized_interval(values["a0"]),
        "Pi_interval": _serialized_interval(values["pi"]),
        "rectangle_supremum_interval": _serialized_interval(values["supremum"]),
        "rectangle_supremum_scope": (
            "supremum of this rectangle probability over unrestricted finite "
            "q_star>c and z_star>-a0; also an upper bound under q_star<=256"
        ),
        "rectangle_event": "c <= Q <= q_star and -a0 <= Z <= z_star",
        "probability_components": {
            "chi_square_cdf_at_c": _serialized_interval(values["chi_at_c"]),
            "chi_square_cdf_at_q_star": _serialized_interval(values["chi_at_q"]),
            "normal_cdf_at_z_star": _serialized_interval(values["phi_at_z"]),
            "normal_cdf_at_minus_a0": _serialized_interval(values["phi_at_minus_a0"]),
            "normal_cdf_at_a0": _serialized_interval(values["phi_at_a0"]),
            "chi_square_mass_interval": _serialized_interval(values["chi_mass"]),
            "normal_mass_interval": _serialized_interval(values["normal_mass"]),
        },
        "critical_values": values["critical"],
        "scope": "ideal independent Gaussian responses at one specified response-independent fixed order and sample size",
        "new_simulator_calls": 0,
        "observed_response_reads": 0,
    }


def rectangle_probability_bounds(sample_size, q_star, z_star):
    """Enclose the rectangle probability and its unrestricted supremum.

    This auxiliary calculation does not establish any portfolio-quality or
    application-specific success requirement by itself.
    """
    return _rectangle_record(_rectangle(sample_size, q_star, z_star))


def _portfolio_bounds(objectives, classifications, capacity):
    proven = tuple(key for key, status in enumerate(classifications) if status == SATISFIED)
    possible = tuple(key for key, status in enumerate(classifications) if status != NOT_SATISFIED)
    lower, lower_keys = _optimal_hv(objectives, proven, capacity)
    upper, upper_keys = _optimal_hv(objectives, possible, capacity)
    return {
        "proven_keys": list(proven),
        "possible_keys": list(possible),
        "undetermined_keys": [key for key, status in enumerate(classifications) if status == UNDETERMINED],
        "H_L_exact": str(lower),
        "H_U_exact": str(upper),
        "lower_optimizer_keys": list(lower_keys),
        "upper_optimizer_keys": list(upper_keys),
    }


def check_margin_condition(means, standard_deviations, objectives, *, source_parameter,
                           domain, sampling_keys, rho, kappa, eta=None,
                           q_star, z_star, capacity=3):
    """Return a JSON-ready, bounded sufficient-condition assessment.

    The complete joint eligible set is optimized, not just an optimizer of
    the margin set. A failed or unresolved condition does not prove that the
    terminal algorithm fails. Order independence and ideal Gaussian sampling
    are caller assumptions; this function has no observations with which to
    verify them. Its source parameter is exclusively an analysis input.
    """
    means, scales, objectives, domain = _public_inputs(
        means, standard_deviations, objectives, domain, capacity)
    keys = tuple(sampling_keys)
    if (len(keys) not in SUPPORTED_SAMPLE_SIZES or len(keys) > len(means) or
            any(type(key) is not int or not 0 <= key < len(means) for key in keys) or
            len(set(keys)) != len(keys)):
        raise ValueError("Sampling keys must be distinct valid exact integers at N=12,24,32, with N<=design count")
    theta, variance = _source(source_parameter, domain)
    rho, kappa = map(_rational, (rho, kappa))
    eta = None if eta is None else _rational(eta)
    if not 0 < rho <= 1 or not 0 < kappa < F(1, 10):
        raise ValueError("Require rho in (0,1] and kappa in (0,1/10)")
    if eta is not None and not 0 <= eta <= 1:
        raise ValueError("A supplied application probability target must lie in [0,1]")
    rectangle = _rectangle(len(keys), q_star, z_star)
    precision = sum((1 / (scales[key] * scales[key]) for key in keys), F(0))
    student = rectangle["student"]
    root_term = Interval.point(student * student * rectangle["q_star"] / rectangle["degrees"]).sqrt()
    A = (Interval.point(rectangle["z_star"]) + root_term) / Interval.point(precision).sqrt()
    # q_star>c and z_star>-a0 establish strict positivity exactly. A lower
    # endpoint can still cross zero when finite precision cannot resolve it.
    if A.hi <= 0:
        raise ArithmeticError("The numerical A interval contradicts its proved strict positivity")
    A = Interval(max(Decimal(0), A.lo), A.hi)
    z_plus = F(rectangle["critical"]["z_plus"])
    B = Interval.point(z_plus * z_plus * rectangle["q_star"] / rectangle["chi"]).sqrt()
    margin_probability = BETA + kappa
    base_statuses, margin_statuses, joint_statuses, per_design = [], [], [], []
    for key, (mean, scale) in enumerate(zip(means, scales)):
        source_argument = Interval.point(-mean - theta) / Interval.point(variance * scale * scale).sqrt()
        probability = normal_cdf_interval(source_argument)
        acceptance_argument = A / Interval.point(scale) + B
        acceptance_probability = normal_cdf_interval(acceptance_argument)
        base_status = _at_least(probability, BETA)
        margin_status = _at_least(probability, margin_probability)
        acceptance_status = _at_most(acceptance_probability, margin_probability)
        joint_status = _joint(margin_status, acceptance_status)
        base_statuses.append(base_status)
        margin_statuses.append(margin_status)
        joint_statuses.append(joint_status)
        per_design.append({
            "key": key,
            "source_standardized_argument_interval": _serialized_interval(source_argument),
            "source_probability_interval": _serialized_interval(probability),
            "acceptance_argument_interval": _serialized_interval(acceptance_argument),
            "acceptance_cdf_interval": _serialized_interval(acceptance_probability),
            "base_status": base_status,
            "margin_status": margin_status,
            "acceptance_status": acceptance_status,
            "joint_status": joint_status,
        })
    base = _portfolio_bounds(objectives, base_statuses, capacity)
    margin = _portfolio_bounds(objectives, margin_statuses, capacity)
    joint = _portfolio_bounds(objectives, joint_statuses, capacity)
    base_lower, base_upper = F(base["H_L_exact"]), F(base["H_U_exact"])
    joint_lower, joint_upper = F(joint["H_L_exact"]), F(joint["H_U_exact"])
    if base_upper == 0:
        quality_status = "relative_reference_undefined"
    elif joint_lower > 0 and joint_lower >= rho * base_upper:
        quality_status = SATISFIED
    elif base_lower > 0 and joint_upper < rho * base_lower:
        quality_status = NOT_SATISFIED
    else:
        quality_status = UNDETERMINED
    eta_status = "not_specified" if eta is None else _at_least(rectangle["pi"], eta)
    result = _rectangle_record(rectangle)
    result.update({
        "quality_status": quality_status,
        "quality_condition_proven": quality_status == SATISFIED,
        "eta_status": eta_status,
        "eta_condition_proven": None if eta is None else eta_status == SATISFIED,
        "application_requirement_proven": None if eta is None else (
            quality_status == SATISFIED and eta_status == SATISFIED),
        "safe_success_lower_exact": str(F(rectangle["pi"].lo)) if quality_status == SATISFIED else "0",
        "conditional_safe_success_lower_exact": str(F(rectangle["pi"].lo)),
        "conditional_lower_scope": "applies only if the positive joint-set quality condition is true",
        "source_parameter": {"theta": str(theta), "variance_multiplier": str(variance)},
        "source_parameter_role": "analysis_only; must_not_be_used_by_the_terminal_decision",
        "public_domain": domain.as_dict(),
        "means": [str(value) for value in means],
        "standard_deviations": [str(value) for value in scales],
        "objectives": [[str(value) for value in row] for row in objectives],
        "sampling_keys": list(keys),
        "capacity": capacity,
        "reference": ["1", "1"],
        "beta": str(BETA),
        "rho": str(rho),
        "kappa": str(kappa),
        "margin_probability": str(margin_probability),
        "eta": None if eta is None else str(eta),
        "T_exact": str(precision),
        "A_interval": _serialized_interval(A),
        "A_strictly_positive_exactly_established": True,
        "B_interval": _serialized_interval(B),
        "base": base,
        "margin": margin,
        "joint": joint,
        "H_base_L": base["H_L_exact"],
        "H_base_U": base["H_U_exact"],
        "H_margin_L": margin["H_L_exact"],
        "H_margin_U": margin["H_U_exact"],
        "H_joint_L": joint["H_L_exact"],
        "H_joint_U": joint["H_U_exact"],
        "proof_portfolio_keys": joint["lower_optimizer_keys"] if quality_status == SATISFIED else [],
        "per_design": per_design,
        "failure_scope": "failure_or_nonverification_of_this_sufficient_condition_does_not_imply_algorithm_failure",
        "relative_reference_scope": "true-source beta-feasible capacity-constrained hypervolume optimum; undefined if zero",
        "sampling_assumptions_checked": False,
        "sampling_assumptions": "ideal independent Gaussian responses and an order fixed independently of responses are caller assumptions",
        "arithmetic": "exact rational inputs and hypervolume; outward Decimal CDF and radical intervals",
    })
    return result
