"""Reliable low-dimensional CDF integration for a directional Gaussian pivot.

This module computes probabilities only.  It neither reads observations nor
constructs a recommendation.  The caller supplies the fixed Gaussian geometry;
the public builder below implements precisely the two nine-point examples.
Decimal interval guarantees rely on ``certified_numeric`` and ideal independent
normal/chi-square variables.  Resource limits belong to the outer runner.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction as F
from functools import lru_cache
import heapq
from time import perf_counter

from .certified_numeric import Interval, PRECISION, normal_cdf_interval, pi_interval

Z_PLUS = F(256310313109, 200000000000)
QUANTILE_WIDTH = F(1, 10**12)
C0_QUANTUM = F(1, 10**12)
INTERNAL_WIDTH = F(1, 10**4)
TAIL_LIMIT = F(1, 10**6)
SUPPORTED_DEGREES = (1, 2, 7, 8)


def _fraction(value):
    if isinstance(value, F):
        return value
    if type(value) is int or isinstance(value, (str, Decimal)):
        result = F(value)
        return result
    raise TypeError("Use exact Fraction, integer, string or Decimal inputs")


def _record(interval):
    return [str(F(interval.lo)), str(F(interval.hi))]


def _pair(interval):
    return F(interval.lo), F(interval.hi)


def _pair_record(pair):
    return [str(pair[0]), str(pair[1])]


def _probability(interval):
    lo, hi = max(Decimal(0), interval.lo), min(Decimal(1), interval.hi)
    if lo > hi:
        raise ArithmeticError("A probability enclosure is disjoint from [0,1]")
    return Interval(lo, hi)


def _check_degrees(degrees):
    if type(degrees) is not int or degrees not in SUPPORTED_DEGREES:
        raise ValueError("Only chi-square degrees 1, 2, 7 and 8 are supported")


@lru_cache(maxsize=16384)
def _sf_scalar(q, degrees):
    """A scalar survival enclosure; every recurrence term is nonnegative."""
    if q == 0:
        return Interval.point(1)
    x = Interval.point(q)
    u = x / 2
    exponential = (-u).exp()
    if degrees % 2 == 0:
        term = exponential
        total = term
        for j in range(1, degrees // 2):
            term = term * u / j
            total = total + term
    else:
        total = 2 * normal_cdf_interval(-x.sqrt())
        if degrees > 1:
            term = 2 * (u / pi_interval()).sqrt() * exponential
            for j in range((degrees - 1) // 2):
                total = total + term
                term = term * u / F(2*j + 3, 2)
    return _probability(total)


def chi_square_sf_interval(value, degrees):
    """Enclose SF for all arguments in ``value`` using scalar monotonicity."""
    _check_degrees(degrees)
    interval = value if isinstance(value, Interval) else Interval.point(_fraction(value))
    if interval.lo < 0:
        raise ValueError("Chi-square arguments must be nonnegative")
    low = _sf_scalar(F(interval.hi), degrees).lo
    high = _sf_scalar(F(interval.lo), degrees).hi
    return _probability(Interval(low, high))


def chi_square_cdf_interval(value, degrees):
    return _probability(1 - chi_square_sf_interval(value, degrees))


@lru_cache(maxsize=16384)
def _normal_endpoint(value):
    return normal_cdf_interval(Interval.point(value))


def clear_numerical_caches():
    """Start a geometry with fresh mutable SF/mass endpoint caches.

    The imported, geometry-independent pi and normal-density constants retain
    their library caches.  This function does not perform numerical evaluation.
    """
    _sf_scalar.cache_clear()
    _normal_endpoint.cache_clear()


def gaussian_box_mass(box):
    """Independent standard-normal mass of an exact rational rectangle."""
    if not box:
        raise ValueError("Require a nonempty-dimensional box")
    mass = Interval.point(1)
    for raw_left, raw_right in box:
        left, right = _fraction(raw_left), _fraction(raw_right)
        if left >= right:
            raise ValueError("Require strictly ordered box endpoints")
        mass = mass * _probability(_normal_endpoint(right) - _normal_endpoint(left))
    return _probability(mass)


@dataclass(frozen=True)
class DirectionalGeometry:
    """Interval coefficients for a fixed finite collection of directions.

    Direct construction is useful for small numerical tests.  For the pivot
    interpretation the caller must establish that these boxes contain the true
    normalized directions and k values; mere interval membership does not prove
    a direction is a unit vector.  Only ``build_public_geometry`` supplies the
    public nine-point matrix and its exact normalization identities.
    """

    directions: tuple
    k: tuple
    degrees: int
    metadata: dict | None = None

    def __post_init__(self):
        _check_degrees(self.degrees)
        if not self.directions or len(self.directions) != len(self.k):
            raise ValueError("Require one positive k per direction")
        rank = len(self.directions[0])
        if rank not in (1, 2):
            raise ValueError("This numerical kernel supports dimension one or two")
        directions = tuple(tuple(Interval.point(x) for x in row) for row in self.directions)
        k = tuple(Interval.point(x) for x in self.k)
        if any(len(row) != rank for row in directions) or any(x.lo <= 0 for x in k):
            raise ValueError("Directions must have equal dimension and all k must be positive")
        object.__setattr__(self, "directions", directions)
        object.__setattr__(self, "k", k)

    @property
    def rank(self):
        return len(self.directions[0])

    def as_dict(self):
        return {"rank": self.rank, "degrees": self.degrees,
                "directions": [[_record(x) for x in row] for row in self.directions],
                "k_intervals": [_record(x) for x in self.k],
                "metadata": self.metadata,
                "scope": "Fixed ideal Gaussian geometry; interval directions contain the true directions."}


def build_public_geometry(rank):
    if type(rank) is not int or rank not in (1, 2):
        raise ValueError("Public rank must be 1 or 2")
    points = tuple(F(-1) + F(j, 4) for j in range(9))
    scales = tuple(F(1, 2) + t*t/4 for t in points)
    features = tuple((F(1),) if rank == 1 else (F(1), t) for t in points)
    matrix = tuple(tuple(sum((row[i]*row[j]/(s*s) for row, s in zip(features, scales)), F(0))
                         for j in range(rank)) for i in range(rank))
    if rank == 2 and (matrix[0][1] != 0 or matrix[1][0] != 0):
        raise ArithmeticError("Public symmetry identity failed")
    inverse = tuple(tuple(1/matrix[i][i] if i == j else F(0) for j in range(rank))
                    for i in range(rank))
    square_roots = tuple(Interval.point(inverse[j][j]).sqrt() for j in range(rank))
    h = tuple(sum((row[j]*row[j]*inverse[j][j] for j in range(rank)), F(0)) for row in features)
    a = tuple(Interval.point(value).sqrt() for value in h)
    directions = tuple((Interval.point(1),) if rank == 1 else
                       tuple(square_roots[j]*row[j]/size for j in range(rank))
                       for row, size in zip(features, a))
    k = tuple(Z_PLUS*s/size for s, size in zip(scales, a))
    z_cdf = normal_cdf_interval(Interval.point(Z_PLUS))
    if F(z_cdf.lo) < F(9, 10):
        raise ArithmeticError("The public z_plus has not been proved above the .9 quantile")
    metadata = {
        "construction": "nine_point_public_geometry", "sample_size": 9,
        "points_exact": [str(t) for t in points], "scales_exact": [str(s) for s in scales],
        "features_exact": [[str(x) for x in row] for row in features],
        "information_matrix_exact": [[str(x) for x in row] for row in matrix],
        "covariance_matrix_exact": [[str(x) for x in row] for row in inverse],
        "h_exact": [str(x) for x in h], "a_intervals": [_record(x) for x in a],
        "normalization_identity_exact": ["1"]*9,
        "z_plus_exact": str(Z_PLUS), "z_plus_cdf_interval": _record(z_cdf),
        "precision_decimal_digits": PRECISION,
    }
    return DirectionalGeometry(directions, k, 9-rank, metadata)


def chi_square_quantile_bracket(degrees, target, *, width=QUANTILE_WIDTH):
    """Fixed-bracket bisection; an undecided CDF comparison never moves a bound."""
    _check_degrees(degrees)
    target, width = _fraction(target), _fraction(width)
    if not 0 < target < 1 or width <= 0:
        raise ValueError("Require target in (0,1) and positive bracket width")
    left, right = F(0), F(64)
    left_cdf = chi_square_cdf_interval(left, degrees)
    right_cdf = chi_square_cdf_interval(right, degrees)
    if F(left_cdf.hi) > target or F(right_cdf.lo) < target:
        raise ArithmeticError("The predeclared quantile bracket is not certified")
    initial = {"lower_exact": str(left), "upper_exact": str(right),
               "lower_cdf_interval": _record(left_cdf), "upper_cdf_interval": _record(right_cdf)}
    trace = []
    while right-left > width:
        midpoint = (left+right)/2
        cdf = chi_square_cdf_interval(midpoint, degrees)
        if F(cdf.hi) <= target:
            action = "move_lower"
            left, left_cdf = midpoint, cdf
        elif F(cdf.lo) >= target:
            action = "move_upper"
            right, right_cdf = midpoint, cdf
        else:
            error = ArithmeticError("Quantile CDF comparison is unresolved; no endpoint was moved")
            error.partial_record = {"degrees": degrees, "target_exact": str(target),
                                    "initial_bracket": initial, "trace": trace,
                                    "unresolved_midpoint_exact": str(midpoint),
                                    "unresolved_cdf_interval": _record(cdf)}
            raise error
        trace.append({"midpoint_exact": str(midpoint), "cdf_interval": _record(cdf),
                      "action": action, "lower_after_exact": str(left), "upper_after_exact": str(right)})
    return {"degrees": degrees, "target_exact": str(target), "initial_bracket": initial,
            "lower_exact": str(left), "upper_exact": str(right),
            "lower_cdf_interval": _record(left_cdf), "upper_cdf_interval": _record(right_cdf),
            "width_exact": str(right-left), "trace": trace, "cdf_requests": len(trace)+2}


def conservative_constant(geometry):
    if not isinstance(geometry, DirectionalGeometry) or not geometry.metadata or \
            geometry.metadata.get("construction") != "nine_point_public_geometry":
        raise ValueError("Conservative public constant requires the exact public geometry")
    norm = chi_square_quantile_bracket(geometry.rank, F(39, 40))
    residual = chi_square_quantile_bracket(geometry.degrees, F(1, 40))
    radius = Interval.point(F(norm["upper_exact"])).sqrt()
    scale = (Interval.point(F(residual["lower_exact"]))/geometry.degrees).sqrt()
    scale = Interval(min(Decimal(1), scale.lo), min(Decimal(1), scale.hi))
    if scale.lo <= 0:
        raise ArithmeticError("A positive residual scale lower bound is required")
    k_max = Interval(max(x.lo for x in geometry.k), max(x.hi for x in geometry.k))
    raw = radius/scale + k_max*(1/scale-1)
    scaled = F(raw.hi)/C0_QUANTUM
    c0 = (-(-scaled.numerator//scaled.denominator))*C0_QUANTUM
    return {"c0_exact": str(c0), "critical_values_exact": ["0", "2", "4", "8", str(c0)],
            "c0_interval": _record(raw), "c0_quantum_exact": str(C0_QUANTUM),
            "norm_squared_quantile": norm, "residual_lower_quantile": residual,
            "radius_interval": _record(radius), "residual_scale_lower_interval": _record(scale),
            "k_max_interval": _record(k_max), "analytic_coverage_lower_exact": "1521/1600",
            "scope": "Independent .975 norm and .975 residual events; this analytic bound is not injected into numerical CDF integration."}


def _affine_coefficients(geometry, critical_values):
    return tuple(tuple((k/(c+k), tuple(-d/(c+k) for d in direction))
                       for direction, k in zip(geometry.directions, geometry.k))
                 for c in critical_values)


def _box_enclosure(geometry, critical_values, box, coefficients):
    mass = gaussian_box_mass(box)
    arguments = tuple(Interval(Interval.point(left).lo, Interval.point(right).hi) for left, right in box)
    records, bounds = [], []
    for critical, lines in zip(critical_values, coefficients):
        affine = [intercept + sum((a*z for a, z in zip(slopes, arguments)), Interval.point(0))
                  for intercept, slopes in lines]
        radius = Interval(max(Decimal(0), max(x.lo for x in affine)),
                          max(Decimal(0), max(x.hi for x in affine)))
        argument = geometry.degrees*radius.square()
        survival = chi_square_sf_interval(argument, geometry.degrees)
        integral = _probability(mass*survival)
        records.append({"critical_exact": str(critical), "r_interval": _record(radius),
                        "chi_square_argument_interval": _record(argument),
                        "survival_interval": _record(survival), "integral_interval": _record(integral)})
        bounds.append(_pair(integral))
    return _record(mass), records, tuple(bounds)


def box_enclosure(geometry, critical_values, box):
    """Pure box interface, also usable in deterministic small numerical tests."""
    values = tuple(_fraction(c) for c in critical_values)
    exact_box = tuple((_fraction(left), _fraction(right)) for left, right in box)
    if not values or any(c < 0 for c in values) or len(exact_box) != geometry.rank:
        raise ValueError("Require nonnegative critical values and matching box dimension")
    mass, records, _ = _box_enclosure(geometry, values, exact_box, _affine_coefficients(geometry, values))
    return {"box": [[str(x) for x in pair] for pair in exact_box],
            "mass_interval": mass, "cdf_enclosures": records}


class SharedCDFPartition:
    """One deterministic partition shared by every predeclared critical value.

    The full tree retains intrinsic intervals.  At an internal node its current
    interval is the intersection of its intrinsic enclosure and the sum of its
    two children's current enclosures.  No parent is counted twice.  Runtime
    and live-leaf limits must be checked by the caller before ``step``.
    """

    def __init__(self, geometry, critical_values, *, radius=F(6)):
        if not isinstance(geometry, DirectionalGeometry):
            raise TypeError("Require a DirectionalGeometry")
        self.geometry = geometry
        self.critical_values = tuple(_fraction(c) for c in critical_values)
        self.radius = _fraction(radius)
        if not self.critical_values or any(c < 0 for c in self.critical_values) or self.radius <= 0:
            raise ValueError("Require nonnegative critical values and positive truncation radius")
        self._coefficients = _affine_coefficients(geometry, self.critical_values)
        self._sf_initial = _sf_scalar.cache_info()
        self._normal_initial = _normal_endpoint.cache_info()
        self._nodes = []
        self._heap = []
        self._leaf_ids = set()
        self._trace = []
        root_box = tuple((-self.radius, self.radius) for _ in range(geometry.rank))
        self._commit_node(self._build_node(root_box, None, 0))
        self.tail_mass_upper = 1-F(self._nodes[0]["mass_interval"][0])

    def _build_node(self, box, parent_id, node_id):
        mass, records, bounds = _box_enclosure(self.geometry, self.critical_values, box, self._coefficients)
        return {"id": node_id, "parent_id": parent_id, "box": box,
                "mass_interval": mass, "cdf_enclosures": records,
                "intrinsic_bounds": bounds, "effective_bounds": bounds, "children": []}

    def _commit_node(self, node):
        node_id = node["id"]
        self._nodes.append(node)
        self._leaf_ids.add(node_id)
        priority = max(hi-lo for lo, hi in node["intrinsic_bounds"])
        heapq.heappush(self._heap, (-priority, node_id))
        return node_id

    @staticmethod
    def _intersect_sum(originals, first, second):
        updated = []
        for original, a, b in zip(originals, first, second):
            lower, upper = max(original[0], a[0]+b[0]), min(original[1], a[1]+b[1])
            if lower > upper:
                raise ArithmeticError("Parent/children probability enclosures are disjoint")
            updated.append((lower, upper))
        return tuple(updated)

    def step(self):
        started = perf_counter()
        priority, parent_id = self._heap[0]
        parent = self._nodes[parent_id]
        if parent_id not in self._leaf_ids:
            raise ArithmeticError("Heap contains a non-leaf node")
        lengths = tuple(right-left for left, right in parent["box"])
        axis = max(range(self.geometry.rank), key=lambda j: (lengths[j], -j))
        left, right = parent["box"][axis]
        midpoint = (left+right)/2
        boxes = [list(parent["box"]), list(parent["box"])]
        boxes[0][axis], boxes[1][axis] = (left, midpoint), (midpoint, right)
        # Evaluate both children and the entire propagation path before changing
        # any tree/heap state.  A failed special-function call or inconsistent
        # intersection leaves the preceding complete partition available.
        new_nodes = [self._build_node(tuple(box), parent_id, len(self._nodes)+j)
                     for j, box in enumerate(boxes)]
        updates = {parent_id: self._intersect_sum(parent["intrinsic_bounds"],
                   new_nodes[0]["effective_bounds"], new_nodes[1]["effective_bounds"])}
        child_id, ancestor_id = parent_id, parent["parent_id"]
        while ancestor_id is not None:
            ancestor = self._nodes[ancestor_id]
            child_bounds = [updates[child_id] if i == child_id else self._nodes[i]["effective_bounds"]
                            for i in ancestor["children"]]
            updates[ancestor_id] = self._intersect_sum(ancestor["intrinsic_bounds"], *child_bounds)
            child_id, ancestor_id = ancestor_id, ancestor["parent_id"]
        heapq.heappop(self._heap)
        children = [self._commit_node(node) for node in new_nodes]
        parent["children"] = children
        self._leaf_ids.remove(parent_id)
        for node_id, bounds in updates.items():
            self._nodes[node_id]["effective_bounds"] = bounds
        trace = {"step_index": len(self._trace)+1, "parent_id": parent_id,
                 "priority_width_exact": str(-priority), "axis": axis,
                 "midpoint_exact": str(midpoint), "children_ids": children,
                 "root_inside_bounds_after": [_pair_record(x) for x in self._nodes[0]["effective_bounds"]],
                 "step_seconds": perf_counter()-started}
        self._trace.append(trace)
        return dict(trace)

    def summary(self):
        inside = self._nodes[0]["effective_bounds"]
        width = max(upper-lower for lower, upper in inside)
        sf, normal = _sf_scalar.cache_info(), _normal_endpoint.cache_info()
        return {"leaf_count": len(self._leaf_ids), "step_count": len(self._trace),
                "inside_probability_bounds": [_pair_record(x) for x in inside],
                "probability_bounds": [_pair_record((lo, min(F(1), hi+self.tail_mass_upper))) for lo, hi in inside],
                "tail_mass_upper_exact": str(self.tail_mass_upper),
                "maximum_inside_width_exact": str(width),
                "target_precision_met": width <= INTERNAL_WIDTH and self.tail_mass_upper <= TAIL_LIMIT,
                "cost_counts": {"node_enclosure_count": len(self._nodes),
                                "conditional_survival_interval_requests": len(self._nodes)*len(self.critical_values),
                                "sf_scalar_cache_misses_since_initialization": sf.misses-self._sf_initial.misses,
                                "sf_scalar_cache_hits_since_initialization": sf.hits-self._sf_initial.hits,
                                "normal_endpoint_cache_misses_since_initialization": normal.misses-self._normal_initial.misses,
                                "normal_endpoint_cache_hits_since_initialization": normal.hits-self._normal_initial.hits,
                                "response_calls": 0, "simulation_calls": 0}}

    def state(self):
        nodes = []
        for original in self._nodes:
            node = dict(original)
            node["box"] = [[str(x) for x in pair] for pair in original["box"]]
            node["intrinsic_bounds"] = [_pair_record(x) for x in original["intrinsic_bounds"]]
            node["effective_bounds"] = [_pair_record(x) for x in original["effective_bounds"]]
            nodes.append(node)
        return {**self.summary(), "critical_values_exact": [str(c) for c in self.critical_values],
                "radius_exact": str(self.radius), "geometry": self.geometry.as_dict(),
                "nodes": nodes, "leaf_ids": sorted(self._leaf_ids), "split_trace": list(self._trace),
                "scope": "Ideal independent Gaussian/chi-square integral only. Complete shared partition; exterior tail contributes only to the upper bound. Analytic c0 coverage is not used to tighten numerical intervals."}
