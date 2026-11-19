"""Gaussian-weighted second-order bounds on verified active affine cells.

The previous numerical kernel is imported unchanged.  This module does not
generate responses, calibrate the original high-dimensional problem, or choose
recommendations.  Its public examples have one symmetric root each; the
two-dimensional root is folded and all reported full probabilities account for
the factor two exactly once.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction as F
from functools import lru_cache

from . import directional_quantile_numeric as old
from .certified_numeric import Interval, _normal_density_factor, pi_interval

build_public_geometry = old.build_public_geometry
conservative_constant = old.conservative_constant
Z_PLUS = old.Z_PLUS


def _iv(value):
    return value if isinstance(value, Interval) else Interval.point(old._fraction(value))


def _positive_power(value, exponent):
    if value.lo < 0 or type(exponent) is not int or exponent < 0:
        raise ValueError("Require a nonnegative interval and integer exponent")
    answer = Interval.point(1)
    while exponent:
        if exponent % 2:
            answer = answer*value
        value = value.square()
        exponent //= 2
    return answer


def _absolute_upper(value):
    return max(abs(F(value.lo)), abs(F(value.hi)))


def _symmetric(radius):
    outer = Interval.point(radius)
    return Interval(outer.hi.copy_negate(), outer.hi)


@lru_cache(maxsize=16384)
def _normal_density(value):
    point = Interval.point(value)
    return (-point.square()/2).exp()*_normal_density_factor()


@lru_cache(maxsize=2)
def _derivative_constants(degrees):
    if degrees == 8:
        constant = Interval.point(F(256, 3))
    elif degrees == 7:
        constant = F(16, 15)*F(7, 2)**3*(Interval.point(F(7, 2))/pi_interval()).sqrt()
    else:
        raise ValueError("The second-order extension supports residual degrees 7 and 8")
    discriminant = Interval.point(8*degrees-7).sqrt()
    roots = (((2*degrees-1-discriminant)/(2*degrees)).sqrt(),
             ((2*degrees-1+discriminant)/(2*degrees)).sqrt())
    return constant, roots


def clear_numerical_caches():
    old.clear_numerical_caches()
    _normal_density.cache_clear()
    _derivative_constants.cache_clear()


def extended_survival_and_derivative(argument, degrees):
    """g(max(0,r)) and its derivative; the negative half-axis is constant."""
    constant, _ = _derivative_constants(degrees)
    argument = _iv(argument)
    if argument.hi <= 0:
        return Interval.point(1), Interval.point(0)
    positive = Interval(max(Decimal(0), argument.lo), argument.hi)
    value = old.chi_square_sf_interval(degrees*positive.square(), degrees)
    derivative = -constant*_positive_power(positive, degrees-1)*(-degrees*positive.square()/2).exp()
    return value, derivative


def _second_derivative(positive_argument, degrees):
    constant, _ = _derivative_constants(degrees)
    r = positive_argument
    return (constant*_positive_power(r, degrees-2)*(-degrees*r.square()/2).exp()
            *(degrees*r.square()-(degrees-1)))


def second_derivative_bound(argument, degrees):
    """Finite endpoint/stationary-point enclosure of |gtilde''|, without search."""
    _, roots = _derivative_constants(degrees)
    argument = _iv(argument)
    if argument.hi <= 0:
        return {"upper_exact": "0", "argument_interval": old._record(argument), "candidates": []}
    lower, upper = max(F(0), F(argument.lo)), F(argument.hi)
    candidates = []
    for name, point in (("left_endpoint", Interval.point(lower)),
                        ("right_endpoint", Interval.point(upper)),
                        ("stationary_minus", roots[0]), ("stationary_plus", roots[1])):
        if name.startswith("stationary") and (F(point.hi) < lower or F(point.lo) > upper):
            continue
        value = _second_derivative(point, degrees)
        candidates.append({"kind": name, "argument_interval": old._record(point),
                           "second_derivative_interval": old._record(value),
                           "absolute_upper_exact": str(_absolute_upper(value))})
    return {"upper_exact": str(max(F(item["absolute_upper_exact"]) for item in candidates)),
            "argument_interval": old._record(argument), "candidates": candidates}


@dataclass(frozen=True)
class AffineLine:
    """An affine coefficient enclosure with optional shared exact algebra.

    If rational_slope_factors/shared_slope_bases are supplied, they assert the
    same true slopes are those rational factors times the shared true bases.
    This is a caller premise, not something interval overlap can establish.
    The public builder derives it exactly for c=0; external callers must not
    attach unrelated factorizations to arbitrary slope enclosures.
    """
    key: int
    intercept: Interval
    slopes: tuple
    source_keys: tuple = ()
    rational_slope_factors: tuple | None = None
    shared_slope_bases: tuple | None = None

    def __post_init__(self):
        if type(self.key) is not int or not self.slopes:
            raise ValueError("Require an integer identity and a nonempty slope vector")
        object.__setattr__(self, "intercept", _iv(self.intercept))
        object.__setattr__(self, "slopes", tuple(_iv(x) for x in self.slopes))

    def evaluate(self, arguments):
        return self.intercept+sum((b*z for b, z in zip(self.slopes, arguments)), Interval.point(0))

    def difference_range(self, other, arguments):
        if self.rational_slope_factors is not None and other.rational_slope_factors is not None \
                and self.shared_slope_bases == other.shared_slope_bases:
            differences = [(a-b)*base for a, b, base in
                           zip(self.rational_slope_factors, other.rational_slope_factors, self.shared_slope_bases)]
        else:
            differences = [a-b for a, b in zip(self.slopes, other.slopes)]
        return self.intercept-other.intercept+sum((b*z for b, z in zip(differences, arguments)), Interval.point(0))

    def as_dict(self):
        return {"key": self.key, "source_keys": list(self.source_keys),
                "intercept_interval": old._record(self.intercept),
                "slope_intervals": [old._record(x) for x in self.slopes],
                "rational_slope_factors": None if self.rational_slope_factors is None else
                    [str(x) for x in self.rational_slope_factors],
                "shared_slope_bases": None if self.shared_slope_bases is None else
                    [old._record(x) for x in self.shared_slope_bases]}


class _BoxMoments:
    def __init__(self, box):
        self.box = box
        self.mass = old.gaussian_box_mass(box)
        self._moments = None

    def central_moments(self):
        if self._moments is None:
            marginal = [old._probability(old._normal_endpoint(right)-old._normal_endpoint(left))
                        for left, right in self.box]
            moments = []
            for j, (left, right) in enumerate(self.box):
                moment = _normal_density(left)-_normal_density(right)-(left+right)/2*marginal[j]
                for i, mass in enumerate(marginal):
                    if i != j:
                        moment = moment*mass
                moments.append(moment)
            self._moments = tuple(moments)
        return self._moments


def gaussian_box_central_moments(box):
    exact_box = tuple((old._fraction(l), old._fraction(u)) for l, u in box)
    helper = _BoxMoments(exact_box)
    return {"mass_interval": old._record(helper.mass),
            "central_moment_intervals": [old._record(x) for x in helper.central_moments()]}


def _proof(lines, arguments, box, critical, p1_extrema):
    if p1_extrema is not None:
        minimum_key, maximum_key = p1_extrema
        if box[0][1] <= -critical:
            key, side = minimum_key, "left_of_exact_switch"
        elif box[0][0] >= -critical:
            key, side = maximum_key, "right_of_exact_switch"
        else:
            return None, {"kind": "p1_exact_switch", "status": "unresolved_crossing", "switch_exact": str(-critical)}
        return next(line for line in lines if line.key == key), {
            "kind": "p1_exact_switch", "status": side, "switch_exact": str(-critical),
            "minimum_k_key": minimum_key, "maximum_k_key": maximum_key}
    centers = tuple(Interval.point((l+u)/2) for l, u in box)
    # A center value proposes one candidate only.  Acceptance of that branch
    # requires every full-box difference below, never just the center ordering.
    proposed = min(lines, key=lambda line: (-F(line.evaluate(centers).lo), line.key))
    checks = [{"other_key": line.key,
               "difference_interval": old._record(proposed.difference_range(line, arguments))}
              for line in lines if line.key != proposed.key]
    verified = all(F(check["difference_interval"][0]) >= 0 for check in checks)
    return (proposed if verified else None), {
        "kind": "all_affine_differences_nonnegative", "proposed_key": proposed.key,
        "checks": checks, "status": "verified" if verified else "unresolved"}


def _leaf_one(lines, degrees, critical, box, moments, p1_extrema, count):
    count("critical_enclosure_attempts")
    arguments = tuple(Interval(Interval.point(left).lo, Interval.point(right).hi) for left, right in box)
    ranges = [line.evaluate(arguments) for line in lines]
    radius = Interval(max(Decimal(0), max(x.lo for x in ranges)),
                      max(Decimal(0), max(x.hi for x in ranges)))
    chi_argument = degrees*radius.square()
    count("survival_interval_requests")
    survival = old.chi_square_sf_interval(chi_argument, degrees)
    original = old._probability(moments.mass*survival)
    result = {"critical_exact": str(critical), "r_interval": old._record(radius),
              "chi_square_argument_interval": old._record(chi_argument),
              "survival_interval": old._record(survival),
              "integral_interval": old._record(original),
              "line_ranges": [{"key": line.key, "interval": old._record(value)} for line, value in zip(lines, ranges)],
              "active_key": None, "branch_proof": None, "taylor": None}
    if max(value.hi for value in ranges) <= 0:
        result.update(branch_status="verified_zero", final_interval=old._record(moments.mass))
        count("verified_zero_attempts")
        return result, old._pair(moments.mass)
    count("activity_verification_attempts")
    active, proof = _proof(lines, arguments, box, critical, p1_extrema)
    result["branch_proof"] = proof
    if active is None:
        result.update(branch_status="unresolved_range_fallback", final_interval=old._record(original))
        count("range_fallback_attempts")
        return result, old._pair(original)
    count("taylor_enclosure_attempts")
    centers = tuple(Interval.point((left+right)/2) for left, right in box)
    middle = active.evaluate(centers)
    count("center_function_attempts")
    if middle.hi > 0:
        count("survival_interval_requests")
    value, derivative = extended_survival_and_derivative(middle, degrees)
    second = second_derivative_bound(active.evaluate(arguments), degrees)
    central = moments.central_moments()
    linear_moment = sum((slope*moment for slope, moment in zip(active.slopes, central)), Interval.point(0))
    linear_integral = value*moments.mass+derivative*linear_moment
    displacement = sum((_absolute_upper(slope)*(right-left)/2
                        for slope, (left, right) in zip(active.slopes, box)), F(0))
    remainder = F(second["upper_exact"])*displacement**2*F(moments.mass.hi)/2
    taylor = linear_integral+_symmetric(remainder)
    lower = max(F(0), F(original.lo), F(taylor.lo))
    upper = min(F(moments.mass.hi), F(original.hi), F(taylor.hi))
    if lower > upper:
        raise ArithmeticError("Second-order and original leaf bounds are disjoint")
    result.update(branch_status="verified_active", active_key=active.key,
                  final_interval=[str(lower), str(upper)],
                  taylor={"midpoint_argument_interval": old._record(middle),
                          "value_interval": old._record(value), "first_derivative_interval": old._record(derivative),
                          "central_moment_intervals": [old._record(x) for x in central],
                          "linear_moment_interval": old._record(linear_moment),
                          "linear_integral_interval": old._record(linear_integral),
                          "second_derivative_bound": second,
                          "maximum_displacement_exact": str(displacement),
                          "remainder_upper_exact": str(remainder), "interval": old._record(taylor)})
    return result, (lower, upper)


def second_order_box_enclosure(lines, degrees, critical, box):
    """Pure box interface; any optional AffineLine algebra must be valid."""
    lines = tuple(lines)
    box = tuple((old._fraction(l), old._fraction(u)) for l, u in box)
    critical = old._fraction(critical)
    if not lines or critical < 0 or any(len(line.slopes) != len(box) for line in lines):
        raise ValueError("Require matching nonempty affine geometry and nonnegative c")
    if len({line.key for line in lines}) != len(lines):
        raise ValueError("Line keys must be unique; equal functions need explicit preprocessing")
    _derivative_constants(degrees)
    counts = Counter()
    helper = _BoxMoments(box)
    record, bounds = _leaf_one(lines, degrees, critical, box, helper, None,
                               lambda name: counts.update([name]))
    return {"mass_interval": old._record(helper.mass), "record": record,
            "final_interval": old._pair_record(bounds), "attempt_counts": dict(counts)}


def _public_families(geometry, critical_values):
    metadata = geometry.metadata or {}
    if metadata.get("construction") != "nine_point_public_geometry" or geometry.degrees != 9-geometry.rank:
        raise ValueError("Second-order shared partition requires the public nine-point geometry")
    points = tuple(F(x) for x in metadata["points_exact"])
    scales = tuple(F(x) for x in metadata["scales_exact"])
    if len(points) != 9 or points != tuple(F(-1)+F(j, 4) for j in range(9)):
        raise ValueError("Public design points changed")
    if scales != tuple(F(1, 2)+t*t/4 for t in points):
        raise ValueError("Public relative scales changed")
    families, preprocessing = [], {"rank": geometry.rank, "root_policy": "one_root_no_presplits"}
    if geometry.rank == 1:
        minimum_key = min(range(9), key=lambda i: (scales[i], i))
        maximum_scale = max(scales)
        maximum_key = min(i for i in range(9) if scales[i] == maximum_scale)
        extrema = minimum_key, maximum_key
        retained = sorted(extrema)
        groups = {str(s): [i for i, value in enumerate(scales) if value == s] for s in sorted(set(scales))}
        preprocessing.update(kind="p1_exact_extreme_k_identity", equal_k_groups=groups,
                             retained_keys=retained, minimum_k_key=minimum_key, maximum_k_key=maximum_key)
        for c in critical_values:
            lines = []
            for key in retained:
                k = geometry.k[key]
                denominator = c+k
                lines.append(AffineLine(key, Interval.point(1) if c == 0 else k/denominator,
                                        (-1/denominator,), tuple(groups[str(scales[key])])))
            families.append(tuple(lines))
    else:
        covariance = tuple(tuple(F(x) for x in row) for row in metadata["covariance_matrix_exact"])
        if covariance[0][1] != 0 or covariance[1][0] != 0:
            raise ValueError("The folding formula requires the proved diagonal covariance")
        bases = tuple(Interval.point(covariance[j][j]).sqrt() for j in range(2))
        groups = [(t, tuple(i for i, value in enumerate(points) if abs(value) == t))
                  for t in sorted(set(map(abs, points)))]
        preprocessing.update(kind="p2_symmetry_max_fold", fold_axis=1, fold_factor=2,
                             groups=[{"absolute_t_exact": str(t), "source_keys": list(keys),
                                      "representative_key": min(keys)} for t, keys in groups])
        extrema = None
        for c in critical_values:
            lines = []
            for t, keys in groups:
                scale = F(1, 2)+t*t/4
                size = Interval.point(covariance[0][0]+t*t*covariance[1][1]).sqrt()
                denominator = c*size+Z_PLUS*scale
                factors = (F(-1)/(Z_PLUS*scale), t/(Z_PLUS*scale)) if c == 0 else None
                slopes = tuple(factor*base for factor, base in zip(factors, bases)) if c == 0 else (
                    -bases[0]/denominator, t*bases[1]/denominator)
                lines.append(AffineLine(min(keys), Interval.point(1) if c == 0 else Z_PLUS*scale/denominator,
                                        slopes, keys, factors, bases if c == 0 else None))
            families.append(tuple(sorted(lines, key=lambda line: line.key)))
    return tuple(families), extrema, preprocessing


class SecondOrderCDFPartition(old.SharedCDFPartition):
    """The old atomic shared-tree algorithm with new reliable leaf bounds."""

    def __init__(self, geometry, critical_values, *, radius=F(6)):
        if not isinstance(geometry, old.DirectionalGeometry):
            raise TypeError("Require a public DirectionalGeometry")
        self.geometry = geometry
        self.critical_values = tuple(old._fraction(c) for c in critical_values)
        self.radius = old._fraction(radius)
        if not self.critical_values or any(c < 0 for c in self.critical_values) or self.radius <= 0:
            raise ValueError("Require nonnegative critical values and positive radius")
        self._sf_initial = old._sf_scalar.cache_info()
        self._normal_initial = old._normal_endpoint.cache_info()
        self._density_initial = _normal_density.cache_info()
        self._attempt_counts = Counter()
        self._families, self._p1_extrema, self._preprocessing = _public_families(geometry, self.critical_values)
        self.fold_factor = 1 if geometry.rank == 1 else 2
        self._nodes, self._heap, self._trace = [], [], []
        self._leaf_ids = set()
        root_box = ((-self.radius, self.radius),) if geometry.rank == 1 else (
            (-self.radius, self.radius), (F(0), self.radius))
        self._commit_node(self._build_node(root_box, None, 0))
        self.tail_mass_upper = max(F(0), 1-self.fold_factor*F(self._nodes[0]["mass_interval"][0]))

    def _build_node(self, box, parent_id, node_id):
        self._attempt_counts.update(["node_enclosure_attempts"])
        helper = _BoxMoments(box)
        records, bounds = [], []
        for critical, lines in zip(self.critical_values, self._families):
            record, bound = _leaf_one(lines, self.geometry.degrees, critical, box, helper,
                                       self._p1_extrema, lambda name: self._attempt_counts.update([name]))
            records.append(record)
            bounds.append(bound)
        return {"id": node_id, "parent_id": parent_id, "box": box,
                "mass_interval": old._record(helper.mass), "cdf_enclosures": records,
                "intrinsic_bounds": tuple(bounds), "effective_bounds": tuple(bounds), "children": []}

    def step(self):
        trace = super().step()
        unfolded = [[str(self.fold_factor*F(x)) for x in pair] for pair in trace["root_inside_bounds_after"]]
        # The inherited field is explicitly a folded/root-node quantity.  The
        # runner's resource target uses the full-domain quantity below/summary.
        self._trace[-1]["root_unfolded_inside_bounds_after"] = unfolded
        self._trace[-1]["root_inside_bounds_after_scope"] = "stored_root_folded_domain"
        return dict(self._trace[-1])

    def summary(self):
        raw = self._nodes[0]["effective_bounds"]
        inside = tuple((self.fold_factor*lo, self.fold_factor*hi) for lo, hi in raw)
        width = max(hi-lo for lo, hi in inside)
        sf, normal, density = old._sf_scalar.cache_info(), old._normal_endpoint.cache_info(), _normal_density.cache_info()
        # Counting committed branch statuses is done only at state() time;
        # summary remains O(number of fixed c), not O(number of nodes).
        return {"leaf_count": len(self._leaf_ids), "step_count": len(self._trace),
                "fold_factor": self.fold_factor,
                "folded_inside_probability_bounds": [old._pair_record(x) for x in raw],
                "inside_probability_bounds": [old._pair_record(x) for x in inside],
                "probability_bounds": [old._pair_record((lo, min(F(1), hi+self.tail_mass_upper))) for lo, hi in inside],
                "tail_mass_upper_exact": str(self.tail_mass_upper),
                "maximum_inside_width_exact": str(width),
                "target_precision_met": width <= old.INTERNAL_WIDTH and self.tail_mass_upper <= old.TAIL_LIMIT,
                "cost_counts": {"node_enclosure_count": len(self._nodes),
                                "committed_critical_enclosures": len(self._nodes)*len(self.critical_values),
                                "all_attempts": dict(self._attempt_counts),
                                "sf_scalar_cache_misses_since_initialization": sf.misses-self._sf_initial.misses,
                                "sf_scalar_cache_hits_since_initialization": sf.hits-self._sf_initial.hits,
                                "normal_endpoint_cache_misses_since_initialization": normal.misses-self._normal_initial.misses,
                                "normal_endpoint_cache_hits_since_initialization": normal.hits-self._normal_initial.hits,
                                "normal_density_cache_misses_since_initialization": density.misses-self._density_initial.misses,
                                "normal_density_cache_hits_since_initialization": density.hits-self._density_initial.hits,
                                "response_calls": 0, "simulation_calls": 0}}

    def state(self):
        state = super().state()
        committed = Counter(record["branch_status"] for node in self._nodes for record in node["cdf_enclosures"])
        leaves = Counter(record["branch_status"] for i in self._leaf_ids for record in self._nodes[i]["cdf_enclosures"])
        state.update(preprocessing=self._preprocessing,
                     affine_families=[{"critical_exact": str(c), "lines": [line.as_dict() for line in lines]}
                                      for c, lines in zip(self.critical_values, self._families)],
                     committed_branch_status_counts=dict(committed), leaf_branch_status_counts=dict(leaves),
                     scope="Ideal low-dimensional Gaussian integral. Nodes contain folded-domain mass/bounds; summary full-domain bounds multiply the fold factor once. One original-domain tail is added only to the upper bound. Unknown active cells retain range bounds; no responses or recommendations.")
        return state
