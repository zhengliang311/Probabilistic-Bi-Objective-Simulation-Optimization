"""Reliable Gaussian second moments and affine-switch corrections.

This is a new local integration method.  Earlier sources remain unchanged.
Moment intervals enclose exact, unnormalised Gaussian integrals; interval matrix
entries are not asserted to be independent or individually define a PSD matrix.
The public shared tree, folded geometry and atomic commits are inherited.
"""
from __future__ import annotations

from collections import Counter
from decimal import Decimal
from fractions import Fraction as F
from functools import lru_cache

from . import directional_quantile_second_order as previous
from .certified_numeric import Interval

old = previous.old
AffineLine = previous.AffineLine
build_public_geometry = previous.build_public_geometry
conservative_constant = previous.conservative_constant


def _numeric_failure(message, evidence):
    error = ArithmeticError(message)
    error.partial_record = evidence
    raise error


def _nonnegative(value, label):
    if value.hi < 0:
        _numeric_failure(label+" upper endpoint is negative", {"quantity": label, "raw_interval": old._record(value)})
    return Interval(max(Decimal(0), value.lo), value.hi)


class GaussianBoxMoments(previous._BoxMoments):
    """Compute all first/second central moments once per nonempty box."""

    def __init__(self, box, count=None):
        super().__init__(box)
        self._second = None
        self._evidence = None
        self._count = count or (lambda name: None)

    def _ensure(self):
        if self._evidence is not None:
            return
        self._count("full_gaussian_moment_attempts")
        marginal, first, second, evidence = [], [], [], []
        for left, right in self.box:
            middle = (left+right)/2
            mass = old._probability(old._normal_endpoint(right)-old._normal_endpoint(left))
            density_left, density_right = previous._normal_density(left), previous._normal_density(right)
            a = density_left-density_right-middle*mass
            raw_b = ((1+middle*middle)*mass+(left-2*middle)*density_left
                     -(right-2*middle)*density_right)
            b = _nonnegative(raw_b, "Univariate central second moment")
            marginal.append(mass)
            first.append(a)
            second.append(b)
            evidence.append({"left_exact": str(left), "right_exact": str(right),
                             "midpoint_exact": str(middle), "mass_interval": old._record(mass),
                             "density_left_interval": old._record(density_left),
                             "density_right_interval": old._record(density_right),
                             "first_central_interval": old._record(a),
                             "second_central_raw_interval": old._record(raw_b),
                             "second_central_interval": old._record(b)})
        dimension = len(self.box)
        moments, matrix = [], []
        for i in range(dimension):
            m = first[i]
            for k in range(dimension):
                if k != i:
                    m = m*marginal[k]
            moments.append(m)
            row = []
            for j in range(dimension):
                value = second[i] if i == j else first[i]*first[j]
                for k in range(dimension):
                    if k != i and k != j:
                        value = value*marginal[k]
                row.append(value)
            matrix.append(tuple(row))
        self._moments = tuple(moments)
        self._second = tuple(matrix)
        self._evidence = {"mass_interval": old._record(self.mass), "one_dimensional_factors": evidence,
                          "first_central_moment_intervals": [old._record(value) for value in self._moments],
                          "second_central_moment_intervals": [[old._record(value) for value in row] for row in self._second],
                          "scope": "Unnormalised exact Gaussian moments enclosed outward; off-diagonal entries and first moments retain their signs."}

    def central_moments(self):
        self._ensure()
        return self._moments

    def second_moments(self):
        self._ensure()
        return self._second

    def as_dict(self):
        self._ensure()
        return self._evidence


def gaussian_box_moments(box):
    exact = tuple((old._fraction(left), old._fraction(right)) for left, right in box)
    return GaussianBoxMoments(exact).as_dict()


def quadratic_moment(coefficients, matrix):
    """Retain signed cross terms, then use nonnegativity of the true integral.

    The input must enclose one true symmetric PSD Gaussian central-moment
    matrix J.  This premise is supplied by GaussianBoxMoments; an arbitrary
    matrix does not acquire that property merely by using this helper.
    """
    coefficients = tuple(previous._iv(value) for value in coefficients)
    if len(coefficients) != len(matrix) or any(len(row) != len(coefficients) for row in matrix):
        raise ValueError("Quadratic moment dimensions disagree")
    total = Interval.point(0)
    terms = []
    for i, coefficient in enumerate(coefficients):
        diagonal = coefficient.square()*matrix[i][i]
        total = total+diagonal
        terms.append({"i": i, "j": i, "multiplicity": 1, "interval": old._record(diagonal)})
        for j in range(i+1, len(coefficients)):
            term = 2*coefficient*coefficients[j]*matrix[i][j]
            total = total+term
            terms.append({"i": i, "j": j, "multiplicity": 2, "interval": old._record(term)})
    clipped = _nonnegative(total, "Quadratic central moment")
    return clipped, {"raw_interval": old._record(total), "nonnegative_interval": old._record(clipped),
                     "signed_terms": terms}


@lru_cache(maxsize=2)
def _first_derivative_peak(degrees):
    previous._derivative_constants(degrees)
    return Interval.point(F(degrees-1, degrees)).sqrt()


def first_derivative_bound(argument, degrees):
    argument = previous._iv(argument)
    constant, _ = previous._derivative_constants(degrees)
    if argument.hi <= 0:
        return {"argument_interval": old._record(argument), "upper_exact": "0", "candidates": []}
    lower, upper = max(F(0), F(argument.lo)), F(argument.hi)
    candidates = []
    for kind, value in (("left_endpoint", Interval.point(lower)), ("right_endpoint", Interval.point(upper)),
                        ("positive_stationary_point", _first_derivative_peak(degrees))):
        if kind == "positive_stationary_point" and (F(value.hi) < lower or F(value.lo) > upper):
            continue
        magnitude = constant*previous._positive_power(value, degrees-1)*(-degrees*value.square()/2).exp()
        candidates.append({"kind": kind, "argument_interval": old._record(value),
                           "absolute_derivative_interval": old._record(magnitude)})
    return {"argument_interval": old._record(argument), "upper_exact": str(max(F(item["absolute_derivative_interval"][1]) for item in candidates)),
            "candidates": candidates}


def clear_numerical_caches():
    previous.clear_numerical_caches()
    _first_derivative_peak.cache_clear()


def _difference_coefficients(line, anchor):
    if line.rational_slope_factors is not None and anchor.rational_slope_factors is not None \
            and line.shared_slope_bases == anchor.shared_slope_bases:
        slopes = tuple((a-b)*base for a, b, base in zip(line.rational_slope_factors,
                       anchor.rational_slope_factors, line.shared_slope_bases))
    else:
        slopes = tuple(a-b for a, b in zip(line.slopes, anchor.slopes))
    return line.intercept-anchor.intercept, slopes


def positive_part_moment(line, anchor, box, moments):
    intercept, slopes = _difference_coefficients(line, anchor)
    arguments = tuple(Interval(Interval.point(left).lo, Interval.point(right).hi) for left, right in box)
    centers = tuple(Interval.point((left+right)/2) for left, right in box)
    difference = intercept+sum((b*x for b, x in zip(slopes, arguments)), Interval.point(0))
    center = intercept+sum((b*x for b, x in zip(slopes, centers)), Interval.point(0))
    linear = sum((b*m for b, m in zip(slopes, moments.central_moments())), Interval.point(0))
    quadratic, quadratic_evidence = quadratic_moment(slopes, moments.second_moments())
    alpha = center*moments.mass+linear
    raw_beta = center.square()*moments.mass+2*center*linear+quadratic
    beta = _nonnegative(raw_beta, "Squared affine difference integral")
    range_upper = F(moments.mass.hi)*max(F(0), F(difference.hi))
    cauchy = (alpha+(moments.mass*beta).sqrt())/2
    if cauchy.hi < 0:
        _numeric_failure("Positive-part moment upper endpoint is negative",
                         {"other_key": line.key, "alpha_interval": old._record(alpha),
                          "beta_interval": old._record(beta), "cauchy_interval": old._record(cauchy)})
    if difference.hi <= 0:
        status, upper = "proved_nonpositive", F(0)
    elif difference.lo >= 0:
        if alpha.hi < 0:
            _numeric_failure("Nonnegative affine integral has a negative upper bound",
                             {"other_key": line.key, "alpha_interval": old._record(alpha),
                              "difference_range_interval": old._record(difference)})
        status, upper = "proved_nonnegative", min(F(alpha.hi), range_upper)
    else:
        status, upper = "sign_unresolved_moment_bound", min(F(cauchy.hi), range_upper)
    if upper < 0:
        _numeric_failure("Final positive-part upper bound is negative", {"other_key": line.key, "upper_exact": str(upper)})
    return {"other_key": line.key, "difference_intercept_interval": old._record(intercept),
            "difference_slope_intervals": [old._record(value) for value in slopes],
            "difference_range_interval": old._record(difference), "difference_center_interval": old._record(center),
            "linear_central_integral_interval": old._record(linear), "quadratic_moment": quadratic_evidence,
            "alpha_interval": old._record(alpha), "beta_raw_interval": old._record(raw_beta),
            "beta_interval": old._record(beta), "cauchy_positive_part_interval": old._record(cauchy),
            "range_positive_part_upper_exact": str(range_upper), "status": status,
            "positive_part_upper_exact": str(upper)}


def _leaf_one_impl(lines, degrees, critical, box, moments, p1_extrema, count, evidence):
    # Compute the previous method on exactly this cell once and retain all of
    # its range, activity-proof and Taylor evidence.  No previous run is read.
    record, previous_bounds = previous._leaf_one(lines, degrees, critical, box, moments, p1_extrema, count)
    evidence["partial_leaf_record"] = record
    prior_status = record["branch_status"]
    record["old_branch_status"] = prior_status
    record["same_cell_previous_interval"] = old._pair_record(previous_bounds)
    stages = {"range": record["integral_interval"], "previous_second_order": old._pair_record(previous_bounds),
              "moment_without_switch": None, "switch_corrected": None, "final": None}
    record["stage_intervals"] = stages
    record["moment_switch"] = None
    if prior_status == "verified_zero":
        stages["final"] = old._pair_record(previous_bounds)
        return record, previous_bounds
    count("moment_anchor_attempts")
    centers = tuple(Interval.point((left+right)/2) for left, right in box)
    arguments = tuple(Interval(Interval.point(left).lo, Interval.point(right).hi) for left, right in box)
    anchor = (next(line for line in lines if line.key == record["active_key"]) if prior_status == "verified_active"
              else min(lines, key=lambda line: (-F(line.evaluate(centers).lo), line.key)))
    if record["taylor"] is not None:
        prior_taylor = record["taylor"]
        middle = Interval(Interval.point(F(prior_taylor["midpoint_argument_interval"][0])).lo,
                          Interval.point(F(prior_taylor["midpoint_argument_interval"][1])).hi)
        value = Interval(Interval.point(F(prior_taylor["value_interval"][0])).lo,
                         Interval.point(F(prior_taylor["value_interval"][1])).hi)
        derivative = Interval(Interval.point(F(prior_taylor["first_derivative_interval"][0])).lo,
                              Interval.point(F(prior_taylor["first_derivative_interval"][1])).hi)
        second = prior_taylor["second_derivative_bound"]
        linear_integral = Interval(Interval.point(F(prior_taylor["linear_integral_interval"][0])).lo,
                                   Interval.point(F(prior_taylor["linear_integral_interval"][1])).hi)
        displacement = F(prior_taylor["maximum_displacement_exact"])
    else:
        middle = anchor.evaluate(centers)
        count("center_function_attempts")
        if middle.hi > 0:
            count("survival_interval_requests")
        value, derivative = previous.extended_survival_and_derivative(middle, degrees)
        second = previous.second_derivative_bound(anchor.evaluate(arguments), degrees)
        linear_moment = sum((b*m for b, m in zip(anchor.slopes, moments.central_moments())), Interval.point(0))
        linear_integral = value*moments.mass+derivative*linear_moment
        displacement = sum((previous._absolute_upper(b)*(right-left)/2 for b, (left, right) in zip(anchor.slopes, box)), F(0))
    quadratic, quadratic_record = quadratic_moment(anchor.slopes, moments.second_moments())
    box_second_upper = F(moments.mass.hi)*displacement**2
    used_second_upper = min(F(quadratic.hi), box_second_upper)
    h2 = F(second["upper_exact"])
    old_remainder, remainder = h2*box_second_upper/2, h2*used_second_upper/2
    anchor_taylor = linear_integral+previous._symmetric(remainder)
    anchor_bounds = (max(F(0), F(anchor_taylor.lo)), min(F(moments.mass.hi), F(anchor_taylor.hi)))
    if anchor_bounds[0] > anchor_bounds[1]:
        _numeric_failure("Anchor moment integral is disjoint from its probability range",
                         {"candidate_anchor_bounds": old._pair_record(anchor_bounds),
                          "anchor_taylor_interval": old._record(anchor_taylor),
                          "moment_remainder_upper_exact": str(remainder)})
    stages["moment_without_switch"] = old._pair_record(anchor_bounds)
    count("moment_remainder_attempts")
    positive_parts, first, penalty = [], None, F(0)
    if prior_status != "verified_active":
        count("switch_correction_attempts")
        line_ranges = [line.evaluate(arguments) for line in lines]
        all_values = Interval(min(value.lo for value in line_ranges), max(value.hi for value in line_ranges))
        count("first_derivative_bound_attempts")
        first = first_derivative_bound(all_values, degrees)
        for line in lines:
            if line.key != anchor.key:
                count("positive_part_moment_attempts")
                positive_parts.append(positive_part_moment(line, anchor, box, moments))
        penalty = F(first["upper_exact"])*sum((F(item["positive_part_upper_exact"]) for item in positive_parts), F(0))
    corrected = (max(F(0), anchor_bounds[0]-penalty), anchor_bounds[1])
    if corrected[0] > corrected[1]:
        _numeric_failure("Switch-corrected target interval is empty",
                         {"candidate_corrected_bounds": old._pair_record(corrected), "penalty_upper_exact": str(penalty)})
    stages["switch_corrected"] = old._pair_record(corrected)
    final = (max(previous_bounds[0], corrected[0]), min(previous_bounds[1], corrected[1]))
    if final[0] > final[1]:
        _numeric_failure("Moment/switch and previous method intervals are disjoint",
                         {"candidate_final_bounds": old._pair_record(final),
                          "previous_bounds": old._pair_record(previous_bounds),
                          "switch_corrected_bounds": old._pair_record(corrected)})
    stages["final"] = old._pair_record(final)
    record["final_interval"] = stages["final"]
    record["branch_status"] = "verified_active" if prior_status == "verified_active" else "moment_switch_corrected"
    record["moment_switch"] = {
        "anchor_key": anchor.key, "anchor_activity_proven": prior_status == "verified_active",
        "midpoint_argument_interval": old._record(middle), "value_interval": old._record(value),
        "first_derivative_interval": old._record(derivative), "linear_integral_interval": old._record(linear_integral),
        "second_derivative_bound": second, "quadratic_central_moment": quadratic_record,
        "box_displacement_second_moment_upper_exact": str(box_second_upper),
        "used_second_moment_upper_exact": str(used_second_upper),
        "old_remainder_upper_exact": str(old_remainder), "moment_remainder_upper_exact": str(remainder),
        "old_remainder_scope": "Previous active remainder" if prior_status == "verified_active" else
            "Worst-displacement remainder of this anchor; the previous method used range only on this cell",
        "anchor_taylor_interval": old._record(anchor_taylor), "anchor_integral_interval": old._pair_record(anchor_bounds),
        "first_derivative_bound_for_switch": first, "positive_part_records": positive_parts,
        "switch_penalty_upper_exact": str(penalty),
        "scope": "The anchor integral before penalty is not a target lower bound unless activity is proved."}
    return record, final


def _leaf_one(lines, degrees, critical, box, moments, p1_extrema, count):
    evidence = {"partial_leaf_record": None}
    try:
        return _leaf_one_impl(lines, degrees, critical, box, moments, p1_extrema, count, evidence)
    except Exception as error:
        evidence.update(phase="moment_switch_leaf", box=[[str(x) for x in pair] for pair in box],
                        critical_exact=str(critical), degrees=degrees,
                        lines=[line.as_dict() for line in lines])
        evidence["nested_failure_evidence"] = getattr(error, "partial_record", None)
        evidence["gaussian_moments"] = moments._evidence
        error.partial_record = evidence
        raise


def moment_switch_box_enclosure(lines, degrees, critical, box):
    lines = tuple(lines)
    box = tuple((old._fraction(left), old._fraction(right)) for left, right in box)
    critical = old._fraction(critical)
    if not lines or critical < 0 or any(len(line.slopes) != len(box) for line in lines):
        raise ValueError("Require matching finite affine geometry and nonnegative c")
    if len({line.key for line in lines}) != len(lines):
        raise ValueError("Affine keys must be distinct")
    previous._derivative_constants(degrees)
    counts = Counter()
    counter = lambda name: counts.update([name])
    moments = GaussianBoxMoments(box, counter)
    record, final = _leaf_one(lines, degrees, critical, box, moments, None, counter)
    return {"mass_interval": old._record(moments.mass),
            "gaussian_moments": moments.as_dict() if moments._evidence is not None else None,
            "record": record, "final_interval": old._pair_record(final), "attempt_counts": dict(counts)}


class MomentSwitchCDFPartition(previous.SecondOrderCDFPartition):
    def __init__(self, geometry, critical_values, *, radius=F(6)):
        self._peak_initial = _first_derivative_peak.cache_info()
        super().__init__(geometry, critical_values, radius=radius)

    def _build_node(self, box, parent_id, node_id):
        self._attempt_counts.update(["node_enclosure_attempts"])
        counter = lambda name: self._attempt_counts.update([name])
        moments = GaussianBoxMoments(box, counter)
        records, bounds = [], []
        for critical, lines in zip(self.critical_values, self._families):
            try:
                record, bound = _leaf_one(lines, self.geometry.degrees, critical, box, moments, self._p1_extrema, counter)
            except Exception as error:
                error.partial_record = {"phase": "uncommitted_moment_switch_node", "node_id": node_id,
                    "parent_id": parent_id, "box": [[str(x) for x in pair] for pair in box],
                    "failed_critical_exact": str(critical), "completed_critical_records": records,
                    "leaf_failure_evidence": getattr(error, "partial_record", None)}
                raise
            records.append(record)
            bounds.append(bound)
        return {"id": node_id, "parent_id": parent_id, "box": box,
                "mass_interval": old._record(moments.mass),
                "gaussian_moments": moments.as_dict() if moments._evidence is not None else None,
                "cdf_enclosures": records, "intrinsic_bounds": tuple(bounds),
                "effective_bounds": tuple(bounds), "children": []}

    def summary(self):
        result = super().summary()
        peak = _first_derivative_peak.cache_info()
        result["cost_counts"]["first_derivative_peak_cache_hits_since_initialization"] = peak.hits-self._peak_initial.hits
        result["cost_counts"]["first_derivative_peak_cache_misses_since_initialization"] = peak.misses-self._peak_initial.misses
        return result

    def state(self):
        state = super().state()
        state["scope"] = ("Ideal fixed low-dimensional Gaussian integral. Shared unnormalised moments enclose true values. "
                          "An unproved anchor branch receives a Lipschitz positive-part correction before becoming a target interval. "
                          "Every final cell is intersected with the previous method on that same cell. "
                          "Nodes use folded mass; summary unfolds once and adds one upper tail. No responses or recommendations.")
        return state
