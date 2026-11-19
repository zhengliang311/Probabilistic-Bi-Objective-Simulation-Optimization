"""Bounded synthetic checks; no formal two-geometry integration or c0 search."""
from decimal import Decimal, localcontext
from fractions import Fraction as F

import mpmath as mp
import pytest

from research_v3 import directional_quantile_second_order as core
from research_v3.certified_numeric import Interval


def _mp(value):
    value = F(value)
    return mp.mpf(value.numerator)/value.denominator


def _inside(record, value):
    assert _mp(record[0]) <= value <= _mp(record[1])


def _g(value, degrees):
    if value <= 0:
        return mp.mpf(1)
    return mp.gammainc(mp.mpf(degrees)/2, degrees*value**2/2, mp.inf)/mp.gamma(mp.mpf(degrees)/2)


@pytest.mark.parametrize("degrees", [7, 8])
def test_extended_derivatives_and_stationary_second_derivative_bound(degrees):
    with mp.workdps(100):
        for rational in (F(-1), F(0), F(1, 7), F(3, 4), F(2)):
            value, derivative = core.extended_survival_and_derivative(Interval.point(rational), degrees)
            r = _mp(rational)
            _inside(core.old._record(value), _g(r, degrees))
            constant = 2*(mp.mpf(degrees)/2)**(mp.mpf(degrees)/2)/mp.gamma(mp.mpf(degrees)/2)
            exact_derivative = 0 if r <= 0 else -constant*r**(degrees-1)*mp.exp(-degrees*r*r/2)
            _inside(core.old._record(derivative), exact_derivative)
        result = core.second_derivative_bound(Interval(Decimal("-0.2"), Decimal("2")), degrees)
        assert {row["kind"] for row in result["candidates"]} == {
            "left_endpoint", "right_endpoint", "stationary_minus", "stationary_plus"}
        for j in range(41):
            r = mp.mpf(j)/20
            second = constant*r**(degrees-2)*mp.exp(-degrees*r*r/2)*(degrees*r*r-(degrees-1))
            assert abs(second) <= _mp(result["upper_exact"])
        for sign in (-1, 1):
            squared = (2*degrees-1+sign*mp.sqrt(8*degrees-7))/(2*degrees)
            assert abs(degrees**2*squared**2-degrees*(2*degrees-1)*squared+(degrees-1)*(degrees-2)) < mp.mpf("1e-95")
    assert core.second_derivative_bound(Interval(Decimal(-2), Decimal(-1)), degrees)["upper_exact"] == "0"


def test_signed_gaussian_central_moments_with_independent_quadrature():
    box = ((F(-1, 2), F(1, 4)), (F(1, 5), F(3, 5)))
    result = core.gaussian_box_central_moments(box)
    with mp.workdps(80):
        density = lambda z: mp.exp(-z*z/2)/mp.sqrt(2*mp.pi)
        masses = [mp.quad(density, [_mp(l), _mp(u)]) for l, u in box]
        moments = [mp.quad(lambda z: (z-_mp((l+u)/2))*density(z), [_mp(l), _mp(u)])
                   for l, u in box]
        _inside(result["mass_interval"], masses[0]*masses[1])
        _inside(result["central_moment_intervals"][0], moments[0]*masses[1])
        _inside(result["central_moment_intervals"][1], moments[1]*masses[0])
    assert F(result["central_moment_intervals"][0][0]) > 0
    assert F(result["central_moment_intervals"][1][1]) < 0


@pytest.mark.parametrize("intercept", [F(0), F(3, 4)])
def test_taylor_intersection_contains_independent_small_integral(intercept):
    line = core.AffineLine(0, intercept, (F(1, 3),))
    other = core.AffineLine(1, F(-2), (F(1, 7),))
    box = ((F(-1, 10), F(1, 10)),)
    result = core.second_order_box_enclosure([line, other], 7, F(3), box)
    record = result["record"]
    assert record["branch_status"] == "verified_active"
    assert record["active_key"] == 0
    with mp.workdps(80):
        exact = mp.quad(lambda z: _g(_mp(intercept)+z/3, 7)*mp.exp(-z*z/2)/mp.sqrt(2*mp.pi),
                        [mp.mpf("-0.1"), 0, mp.mpf("0.1")])
        _inside(result["final_interval"], exact)
        _inside(record["taylor"]["interval"], exact)
    lo, hi = map(F, result["final_interval"])
    old_lo, old_hi = map(F, record["integral_interval"])
    assert old_lo <= lo <= hi <= old_hi
    # At the flat r=0 extension the original high-order range can already be
    # tighter than this second-order remainder.  Intersection must retain it.
    if intercept > 0:
        assert hi-lo < old_hi-old_lo


def test_unverified_positive_switch_keeps_range_and_negative_region_is_mass():
    lines = [core.AffineLine(0, 1, (1,)), core.AffineLine(1, 1, (-1,))]
    result = core.second_order_box_enclosure(lines, 8, 0, ((F(-1, 10), F(1, 10)),))
    record = result["record"]
    assert record["branch_status"] == "unresolved_range_fallback"
    assert record["taylor"] is None
    assert record["final_interval"] == record["integral_interval"]
    zero = core.second_order_box_enclosure([core.AffineLine(0, -2, (F(1, 2),))], 7, 0,
                                          ((F(-1), F(1)),))
    assert zero["record"]["branch_status"] == "verified_zero"
    assert zero["final_interval"] == zero["mass_interval"]


def test_remainder_negation_is_outward_under_disturbed_decimal_context():
    radius = F(1, 7)
    with localcontext() as context:
        context.prec = 6
        interval = core._symmetric(radius)
    assert F(interval.lo) <= -radius < radius <= F(interval.hi)


def test_exact_public_reductions_and_folded_envelope_identity():
    p1 = core.build_public_geometry(1)
    families, extrema, metadata = core._public_families(p1, (F(0), F(3)))
    assert extrema == (4, 0)
    assert all(len(lines) == 2 for lines in families)
    assert metadata["equal_k_groups"]["3/4"] == [0, 8]
    assert all(line.intercept == Interval.point(1) for line in families[0])
    for box, expected in (((F(-4), F(-3)), 4), ((F(-3), F(-2)), 0)):
        arguments = (Interval(Interval.point(box[0]).lo, Interval.point(box[1]).hi),)
        line, proof = core._proof(families[1], arguments, (box,), F(3), extrema)
        assert line.key == expected
        assert proof["switch_exact"] == "-3"
    p2 = core.build_public_geometry(2)
    families, _, metadata = core._public_families(p2, (F(0), F(3)))
    assert all(len(lines) == 5 for lines in families)
    assert sorted(key for row in metadata["groups"] for key in row["source_keys"]) == list(range(9))
    assert all(line.intercept == Interval.point(1) for line in families[0])
    # At the common origin c=0, every difference is exactly zero, rather than
    # becoming an artificial interval caused by subtracting two copies of 1.
    origin = (Interval.point(0), Interval.point(0))
    assert families[0][0].difference_range(families[0][1], origin) == Interval.point(0)
    covariance = [[F(x) for x in row] for row in p2.metadata["covariance_matrix_exact"]]
    with mp.workdps(100):
        for c, lines in zip((F(0), F(3)), families):
            for x, y in ((F(-2, 3), F(1, 2)), (F(1, 7), F(-4, 5))):
                original = []
                for tstr, sstr in zip(p2.metadata["points_exact"], p2.metadata["scales_exact"]):
                    t, s = _mp(tstr), _mp(sstr)
                    a = mp.sqrt(_mp(covariance[0][0])+t*t*_mp(covariance[1][1]))
                    original.append((-mp.sqrt(_mp(covariance[0][0]))*_mp(x)
                                     -t*mp.sqrt(_mp(covariance[1][1]))*_mp(y)+_mp(core.Z_PLUS)*s)
                                    /(_mp(c)*a+_mp(core.Z_PLUS)*s))
                ranges = [line.evaluate((Interval.point(x), Interval.point(abs(y)))) for line in lines]
                assert max(_mp(v.lo) for v in ranges) <= max(original) <= max(_mp(v.hi) for v in ranges)


def test_small_folded_shared_tree_counts_full_width_and_atomic_failure(monkeypatch):
    # Different radius and thresholds from the formal experiment, only 2 steps.
    geometry = core.build_public_geometry(2)
    partition = core.SecondOrderCDFPartition(geometry, [1, 3, 5, 7, 9], radius=F(1, 2))
    for _ in range(2):
        partition.step()
    state = partition.state()
    assert state["fold_factor"] == 2
    assert state["nodes"][0]["box"] == [["-1/2", "1/2"], ["0", "1/2"]]
    assert state["leaf_count"] == 3 and state["step_count"] == 2
    assert F(state["tail_mass_upper_exact"]) == 1-2*F(state["nodes"][0]["mass_interval"][0])
    for folded, full in zip(state["folded_inside_probability_bounds"], state["inside_probability_bounds"]):
        assert list(map(F, full)) == [2*F(value) for value in folded]
    assert F(state["maximum_inside_width_exact"]) == max(F(u)-F(l) for l, u in state["inside_probability_bounds"])
    assert sum(state["committed_branch_status_counts"].values()) == 25
    before = partition.state()
    heap = list(partition._heap)
    original = core._leaf_one
    calls = 0

    def faulty(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 6:
            raise ArithmeticError("second child failure")
        return original(*args, **kwargs)

    monkeypatch.setattr(core, "_leaf_one", faulty)
    with pytest.raises(ArithmeticError):
        partition.step()
    after = partition.state()
    for key in ("nodes", "leaf_ids", "split_trace", "inside_probability_bounds"):
        assert after[key] == before[key]
    assert partition._heap == heap
    assert after["cost_counts"]["all_attempts"]["node_enclosure_attempts"] > before["cost_counts"]["all_attempts"]["node_enclosure_attempts"]
