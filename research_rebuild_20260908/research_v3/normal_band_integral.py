"""Reliable finite-interval integration between two general normal boundaries.

The caller proves that the true lower boundary is no larger than the true
upper boundary on the entire interval. Coefficient intervals alone do not
establish that geometric premise. This module supplies no actual-success
interpretation, partition proof, or tail allocation.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction as F
from functools import lru_cache
import heapq

from .attainment_distributions import (
    SUPPORTED_DEGREES, chi_square_density_interval, chi_square_mass_interval,
)
from .certified_numeric import Interval, normal_cdf_interval, pi_interval
from .location_scale_reference import _rational


SCOPE = ("A pure normal-band integral on a finite positive q interval. The caller "
         "has proved that fixed true coefficients lie in the supplied intervals "
         "and that the true lower boundary is at most the true upper boundary "
         "throughout this interval. No actual recommendation event, complete "
         "partition, or safe-success guarantee is established here.")


@dataclass(frozen=True)
class NormalBoundary:
    """Enclosures of fixed coefficients in A-B*sqrt(q); either sign of B is valid."""

    A: Interval
    B: Interval

    def __post_init__(self):
        if not isinstance(self.A, Interval) or not isinstance(self.B, Interval):
            raise TypeError("Boundary coefficients must be explicit reliable Interval objects")


def _boundary(value):
    if value is None or isinstance(value, NormalBoundary):
        return value
    if isinstance(value, tuple) and len(value) == 2:
        return NormalBoundary(*value)
    raise TypeError("Use NormalBoundary, a pair of Intervals, or the side-specific None infinity")


def _closed(left, right):
    return Interval(Interval.point(left).lo, Interval.point(right).hi)


def _json_interval(value):
    return [str(F(value.lo)), str(F(value.hi))]


def _unit_intersection(value):
    # This is intersection with a known probability range under the geometric
    # premise, not integration of max(upper CDF-lower CDF,0).
    if value.hi < 0 or value.lo > 1:
        raise ValueError("The boundary enclosures contradict the asserted nonnegative ordered band")
    return Interval(max(Decimal(0), value.lo), min(Decimal(1), value.hi))


@lru_cache(maxsize=1)
def _normal_density_at_zero():
    return 1 / (2 * pi_interval()).sqrt()


def _phi_at(value):
    return _normal_density_at_zero() * (-Interval.point(value).square() / 2).exp()


def _boundary_bounds(boundary, left, right, *, upper_side):
    if boundary is None:
        return {
            "infinity": "+infinity" if upper_side else "-infinity",
            "argument_range": None, "probability_range": Interval.point(1 if upper_side else 0),
            "B_magnitude": F(0), "phi_upper": F(0), "z_phi_upper": F(0),
            "first_derivative_bound": F(0), "second_derivative_bound": F(0),
        }
    argument = boundary.A - boundary.B * _closed(left, right).sqrt()
    lo, hi = F(argument.lo), F(argument.hi)
    closest = F(0) if lo <= 0 <= hi else min(abs(lo), abs(hi))
    phi_upper = F(_phi_at(closest).hi)
    candidates = [abs(lo), abs(hi)]
    if lo <= -1 <= hi or lo <= 1 <= hi:
        candidates.append(F(1))
    z_phi_upper = max(F((Interval.point(point) * _phi_at(point)).hi) for point in candidates)
    magnitude = max(abs(F(boundary.B.lo)), abs(F(boundary.B.hi)))
    root_left = Interval.point(left).sqrt()
    first = Interval.point(magnitude * phi_upper) / (2 * root_left)
    second = Interval.point(magnitude * phi_upper) / (4 * Interval.point(left) * root_left)
    second = second + Interval.point(magnitude * magnitude * z_phi_upper) / (4 * Interval.point(left))
    return {
        "infinity": None, "argument_range": argument,
        "probability_range": normal_cdf_interval(argument),
        "B_magnitude": magnitude, "phi_upper": phi_upper, "z_phi_upper": z_phi_upper,
        "first_derivative_bound": F(first.hi), "second_derivative_bound": F(second.hi),
    }


def _conditional_probability(lower, upper, q):
    root = Interval.point(q).sqrt()
    lo = Interval.point(0) if lower is None else normal_cdf_interval(lower.A - lower.B * root)
    hi = Interval.point(1) if upper is None else normal_cdf_interval(upper.A - upper.B * root)
    return _unit_intersection(hi - lo)


def normal_band_leaf_enclosure(degrees, left, right, lower, upper):
    """Return native Fraction/Interval evidence for one caller-proved smooth band.

    degrees is 11, 23, or 31; 0<left<right<=256 are exact rational inputs.
    lower=None denotes -infinity; upper=None denotes +infinity. Wide or
    overlapping coefficient enclosures remain valid conditional on the true
    ordering premise, and may prevent numerical convergence.
    """
    left, right = map(_rational, (left, right))
    lower, upper = _boundary(lower), _boundary(upper)
    if type(degrees) is not int or degrees not in SUPPORTED_DEGREES:
        raise ValueError("Only degrees 11, 23, and 31 are supported")
    if not 0 < left < right <= 256:
        raise ValueError("Require an exact positive finite interval within (0,256]")
    middle, width = (left + right) / 2, right - left
    mass = chi_square_mass_interval(left, right, degrees)
    base = {
        "left": left, "right": right, "degrees": degrees,
        "lower_boundary": lower, "upper_boundary": upper,
        "mass": mass, "scope": SCOPE,
    }
    if lower is None and upper is None:
        return dict(base, lower=F(mass.lo), upper=F(mass.hi),
                    conditional_range=Interval.point(1), midpoint_integrand=None,
                    second_derivative_bound=None, midpoint_error=None, midpoint_integral=None,
                    range_mass_integral=mass, boundary_bounds=None, components=None,
                    method="all_real_normal_band_exact_chi_square_mass")
    lower_evidence = _boundary_bounds(lower, left, right, upper_side=False)
    upper_evidence = _boundary_bounds(upper, left, right, upper_side=True)
    conditional = _unit_intersection(upper_evidence["probability_range"] - lower_evidence["probability_range"])
    g0 = F(conditional.hi)
    g1 = lower_evidence["first_derivative_bound"] + upper_evidence["first_derivative_bound"]
    g2 = lower_evidence["second_derivative_bound"] + upper_evidence["second_derivative_bound"]
    density = chi_square_density_interval(_closed(left, right), degrees)
    shape = F(degrees, 2) - 1
    k1 = max(abs(shape / left - F(1, 2)), abs(shape / right - F(1, 2)))
    candidates = [left, right]
    critical = 2 * (shape - 1)
    if left <= critical <= right:
        candidates.append(critical)
    k2 = max(abs(shape * (shape - 1) / (point * point) - shape / point + F(1, 4))
             for point in candidates)
    second = Interval.point(density.hi) * (Interval.point(g2) + 2 * Interval.point(k1 * g1)
                                         + Interval.point(k2 * g0))
    second_upper = F(second.hi)
    midpoint = _conditional_probability(lower, upper, middle) * chi_square_density_interval(middle, degrees)
    error = second_upper * width**3 / 24
    midpoint_integral = Interval.point(width) * midpoint + _closed(-error, error)
    direct = conditional * mass
    result_lower = max(F(0), F(midpoint_integral.lo), F(direct.lo))
    result_upper = min(F(midpoint_integral.hi), F(direct.hi), F(mass.hi))
    if result_lower > result_upper:
        raise ArithmeticError("The independent integral enclosures have an empty intersection")
    return dict(base, lower=result_lower, upper=result_upper,
                conditional_range=conditional, midpoint_integrand=midpoint,
                second_derivative_bound=second_upper, midpoint_error=error,
                midpoint_integral=midpoint_integral, range_mass_integral=direct,
                boundary_bounds={"lower": lower_evidence, "upper": upper_evidence},
                components={"G0": g0, "G1": g1, "G2": g2,
                            "fmax": F(density.hi), "K1": k1, "K2": k2},
                method="smooth_midpoint_second_derivative_intersected_with_probability_range")


def _serialize_boundary(value, *, upper_side):
    if value is None:
        return {"infinity": "+infinity" if upper_side else "-infinity"}
    return {"A_interval": _json_interval(value.A), "B_interval": _json_interval(value.B)}


def serialize_normal_band_leaf(cell):
    """Convert the complete local evidence to JSON without rounding Fractions."""
    evidence = None
    if cell["boundary_bounds"] is not None:
        evidence = {}
        for side, values in cell["boundary_bounds"].items():
            evidence[side] = {key: (_json_interval(value) if isinstance(value, Interval)
                                   else str(value) if isinstance(value, F) else value)
                              for key, value in values.items()}
    return {
        "left": str(cell["left"]), "right": str(cell["right"]), "degrees": cell["degrees"],
        "lower_boundary": _serialize_boundary(cell["lower_boundary"], upper_side=False),
        "upper_boundary": _serialize_boundary(cell["upper_boundary"], upper_side=True),
        "integral_interval": [str(cell["lower"]), str(cell["upper"])],
        "conditional_probability_range": _json_interval(cell["conditional_range"]),
        "chi_square_mass_interval": _json_interval(cell["mass"]),
        "midpoint_integrand_interval": None if cell["midpoint_integrand"] is None else _json_interval(cell["midpoint_integrand"]),
        "second_derivative_bound_exact": None if cell["second_derivative_bound"] is None else str(cell["second_derivative_bound"]),
        "midpoint_error_exact": None if cell["midpoint_error"] is None else str(cell["midpoint_error"]),
        "midpoint_integral_interval": None if cell["midpoint_integral"] is None else _json_interval(cell["midpoint_integral"]),
        "range_mass_integral_interval": _json_interval(cell["range_mass_integral"]),
        "boundary_derivative_evidence": evidence,
        "derivative_bound_components": None if cell["components"] is None else {key: str(value) for key, value in cell["components"].items()},
        "method": cell["method"], "scope": cell["scope"],
    }


def integrate_normal_band(sample_size, left, right, lower, upper, *,
                          tolerance=F(1, 10**6), max_leaves=4096):
    """Bound one finite band with a scalar work budget; no tail is allocated.

    A future complete-distribution implementation must call the pure leaf
    interface with its own shared global budget and one shared omitted tail.
    Summing separate scalar tolerance claims does not prove a global tolerance.
    """
    if type(sample_size) is not int or sample_size not in (12, 24, 32):
        raise ValueError("Only sample sizes 12, 24, and 32 are supported")
    tolerance = _rational(tolerance)
    if tolerance <= 0 or type(max_leaves) is not int or not 1 <= max_leaves <= 4096:
        raise ValueError("Require positive exact tolerance and an integer work limit from 1 to 4096")
    initial = normal_band_leaf_enclosure(sample_size - 1, left, right, lower, upper)
    leaves, heap = {0: initial}, [(-(initial["upper"] - initial["lower"]), initial["left"], 0)]
    total_lower, total_upper = initial["lower"], initial["upper"]
    mass_upper = F(initial["mass"].hi)
    serial, trace = 1, []
    while min(total_upper, mass_upper) - total_lower > tolerance and len(leaves) < max_leaves:
        _, _, identity = heapq.heappop(heap)
        parent = leaves.pop(identity)
        if parent["upper"] == parent["lower"]:
            leaves[identity] = parent
            break
        midpoint = (parent["left"] + parent["right"]) / 2
        total_lower -= parent["lower"]
        total_upper -= parent["upper"]
        children = []
        for a, b in ((parent["left"], midpoint), (midpoint, parent["right"])):
            child = normal_band_leaf_enclosure(sample_size - 1, a, b,
                                              parent["lower_boundary"], parent["upper_boundary"])
            leaves[serial] = child
            heapq.heappush(heap, (-(child["upper"] - child["lower"]), a, serial))
            total_lower += child["lower"]
            total_upper += child["upper"]
            children.append({"leaf_id": serial, "left": str(a), "right": str(b),
                             "integral_interval": [str(child["lower"]), str(child["upper"])]})
            serial += 1
        trace.append({"split": len(trace) + 1, "parent_id": identity,
                      "parent_left": str(parent["left"]), "parent_right": str(parent["right"]),
                      "parent_uncertainty": str(parent["upper"] - parent["lower"]), "children": children})
    final_upper = min(total_upper, mass_upper)
    if total_lower > final_upper:
        raise ArithmeticError("The sum of local enclosures contradicts the total chi-square mass")
    width = final_upper - total_lower
    return {
        "sample_size": sample_size, "degrees": sample_size - 1,
        "left_exact": str(initial["left"]), "right_exact": str(initial["right"]),
        "integral_interval": [str(total_lower), str(final_upper)], "integral_width_exact": str(width),
        "tolerance_exact": str(tolerance), "max_leaves": max_leaves, "converged": width <= tolerance,
        "leaves": len(leaves), "splits": len(trace), "initial_leaf": serialize_normal_band_leaf(initial),
        "split_trace": trace,
        "final_leaves": [dict(serialize_normal_band_leaf(cell), leaf_id=identity)
                         for identity, cell in sorted(leaves.items(), key=lambda pair: pair[1]["left"])],
        "tail_included": False, "outside_interval_included": False,
        "scope": SCOPE, "global_budget_scope": "Scalar band only; no shared multi-category precision claim",
        "new_simulation_calls": 0, "observed_response_reads": 0,
    }
