"""Small deterministic mathematical checks, never the formal two integrations."""
from decimal import Decimal, localcontext
from fractions import Fraction as F
import json

import mpmath as mp
import pytest

from research_v3 import directional_quantile_numeric as core
from research_v3.certified_numeric import Interval


def _mp(value):
    value = F(value)
    return mp.mpf(value.numerator)/value.denominator


def _contains(interval, value):
    assert _mp(interval.lo) <= value <= _mp(interval.hi)


@pytest.mark.parametrize("degrees", [1, 2, 7, 8])
def test_survival_recurrence_and_cdf_against_independent_incomplete_gamma(degrees):
    with mp.workdps(110):
        for q in (F(1, 5), F(2), F(9), F(36), F(121)):
            reference = mp.gammainc(mp.mpf(degrees)/2, _mp(q)/2, mp.inf)/mp.gamma(mp.mpf(degrees)/2)
            _contains(core.chi_square_sf_interval(q, degrees), reference)
            _contains(core.chi_square_cdf_interval(q, degrees), 1-reference)
        argument = Interval(Decimal("0.75"), Decimal("8.125"))
        enclosure = core.chi_square_sf_interval(argument, degrees)
        for q in (F(3, 4), F(17, 8), F(65, 8)):
            _contains(enclosure, mp.gammainc(mp.mpf(degrees)/2, _mp(q)/2, mp.inf)/mp.gamma(mp.mpf(degrees)/2))


def test_zero_invalid_arguments_and_context_independence():
    for degrees in core.SUPPORTED_DEGREES:
        assert core.chi_square_sf_interval(0, degrees) == Interval.point(1)
        assert core.chi_square_cdf_interval(0, degrees) == Interval.point(0)
    for degrees in (0, 3, True, 7.0):
        with pytest.raises(ValueError):
            core.chi_square_sf_interval(1, degrees)
    for value in (-1, Interval(Decimal(-1), Decimal(1))):
        with pytest.raises(ValueError):
            core.chi_square_sf_interval(value, 7)
    with pytest.raises(TypeError):
        core.chi_square_sf_interval(1.0, 8)
    reference = core.chi_square_sf_interval(F(11, 3), 7)
    core.clear_numerical_caches()
    with localcontext() as context:
        context.prec = 9
        assert core.chi_square_sf_interval(F(11, 3), 7) == reference


@pytest.mark.parametrize("rank", [1, 2])
def test_public_exact_gram_inverse_and_normalized_directions(rank):
    # Building exact geometry is not a formal CDF partition or calibration run.
    geometry = core.build_public_geometry(rank)
    record = geometry.as_dict()["metadata"]
    features = [[F(x) for x in row] for row in record["features_exact"]]
    scales = list(map(F, record["scales_exact"]))
    matrix = [[F(x) for x in row] for row in record["information_matrix_exact"]]
    inverse = [[F(x) for x in row] for row in record["covariance_matrix_exact"]]
    for i in range(rank):
        for j in range(rank):
            assert matrix[i][j] == sum(row[i]*row[j]/s**2 for row, s in zip(features, scales))
            assert sum(matrix[i][k]*inverse[k][j] for k in range(rank)) == (i == j)
    with mp.workdps(110):
        for row, s, direction, k, a_record in zip(features, scales, geometry.directions,
                                                 geometry.k, record["a_intervals"]):
            exact_h = sum(row[i]*inverse[i][j]*row[j] for i in range(rank) for j in range(rank))
            a = mp.sqrt(_mp(exact_h))
            assert _mp(a_record[0]) <= a <= _mp(a_record[1])
            values = [mp.sqrt(_mp(inverse[j][j]))*_mp(row[j])/a for j in range(rank)]
            for enclosure, value in zip(direction, values):
                _contains(enclosure, value)
            assert abs(sum(value**2 for value in values)-1) < mp.mpf("1e-100")
            _contains(k, _mp(core.Z_PLUS)*_mp(s)/a)


def test_quantile_bracket_is_verified_and_unresolved_does_not_move(monkeypatch):
    # An alternative scalar median with deliberately coarse test precision.
    record = core.chi_square_quantile_bracket(2, F(1, 2), width=F(1, 2**18))
    with mp.workdps(110):
        assert _mp(record["lower_exact"]) <= 2*mp.log(2) <= _mp(record["upper_exact"])
    assert F(record["lower_cdf_interval"][1]) <= F(1, 2)
    assert F(record["upper_cdf_interval"][0]) >= F(1, 2)
    assert record["cdf_requests"] == len(record["trace"])+2
    original = core.chi_square_cdf_interval
    monkeypatch.setattr(core, "chi_square_cdf_interval", lambda q, df:
                        Interval(Decimal("0.4"), Decimal("0.6")) if q == 32 else original(q, df))
    with pytest.raises(ArithmeticError) as captured:
        core.chi_square_quantile_bracket(2, F(1, 2))
    partial = captured.value.partial_record
    assert partial["trace"] == []
    assert partial["initial_bracket"]["lower_exact"] == "0"
    assert partial["initial_bracket"]["upper_exact"] == "64"


def test_conservative_constant_uses_outer_quantiles_and_upward_grid(monkeypatch):
    geometry = core.build_public_geometry(1)
    calls = []

    def fixed_bracket(degrees, target):
        calls.append((degrees, target))
        # Synthetic enclosing endpoints validate direction, not formal constants.
        return {"lower_exact": "3/2", "upper_exact": "5/2"}

    monkeypatch.setattr(core, "chi_square_quantile_bracket", fixed_bracket)
    record = core.conservative_constant(geometry)
    assert calls == [(1, F(39, 40)), (8, F(1, 40))]
    c0 = F(record["c0_exact"])
    assert c0 >= F(record["c0_interval"][1])
    assert c0-F(record["c0_interval"][1]) < core.C0_QUANTUM
    assert c0/core.C0_QUANTUM == int(c0/core.C0_QUANTUM)
    assert record["analytic_coverage_lower_exact"] == "1521/1600"
    assert record["critical_values_exact"][:4] == ["0", "2", "4", "8"]


def _synthetic_geometry(rank=2):
    directions = ((F(1), F(0)), (F(0), F(-1))) if rank == 2 else ((F(1),), (F(-1),))
    return core.DirectionalGeometry(directions, (F(1), F(2)), 7 if rank == 2 else 8)


def test_small_box_encloses_independent_corner_integrands():
    geometry = _synthetic_geometry()
    box = ((F(-1, 3), F(1, 5)), (F(1, 7), F(1, 2)))
    values = (F(0), F(2), F(5))
    result = core.box_enclosure(geometry, values, box)
    with mp.workdps(110):
        mass = mp.mpf(1)
        for left, right in box:
            mass *= (mp.erf(_mp(right)/mp.sqrt(2))-mp.erf(_mp(left)/mp.sqrt(2)))/2
        assert _mp(result["mass_interval"][0]) <= mass <= _mp(result["mass_interval"][1])
        for c, record in zip(values, result["cdf_enclosures"]):
            for x in (box[0][0], sum(box[0])/2, box[0][1]):
                for y in (box[1][0], sum(box[1])/2, box[1][1]):
                    radius = max(F(0), (-x+1)/(c+1), (y+2)/(c+2))
                    sf = mp.gammainc(mp.mpf("3.5"), 7*_mp(radius)**2/2, mp.inf)/mp.gamma(mp.mpf("3.5"))
                    assert _mp(record["survival_interval"][0]) <= sf <= _mp(record["survival_interval"][1])
                    assert _mp(record["integral_interval"][0]) <= mass*sf <= _mp(record["integral_interval"][1])


def _verify_tree(state):
    nodes = state["nodes"]
    leaves = []
    for node in reversed(nodes):
        original = [tuple(map(F, pair)) for pair in node["intrinsic_bounds"]]
        actual = [tuple(map(F, pair)) for pair in node["effective_bounds"]]
        if not node["children"]:
            leaves.append(node["id"])
            assert actual == original
        else:
            child_bounds = [[tuple(map(F, pair)) for pair in nodes[i]["effective_bounds"]] for i in node["children"]]
            assert actual == [(max(old[0], a[0]+b[0]), min(old[1], a[1]+b[1]))
                              for old, a, b in zip(original, *child_bounds)]
    assert sorted(leaves) == state["leaf_ids"]
    assert state["inside_probability_bounds"] == nodes[0]["effective_bounds"]
    assert len(nodes) == 2*state["step_count"]+1
    assert len(leaves) == state["step_count"]+1


def test_shared_five_cdf_tree_priority_mass_and_parent_intersection():
    partition = core.SharedCDFPartition(_synthetic_geometry(), [0, 1, 3, 6, 9], radius=F(2))
    for _ in range(5):
        old = partition.state()
        widths = {i: max(F(hi)-F(lo) for lo, hi in old["nodes"][i]["intrinsic_bounds"])
                  for i in old["leaf_ids"]}
        expected = min(widths, key=lambda i: (-widths[i], i))
        trace = partition.step()
        assert trace["parent_id"] == expected
        state = partition.state()
        _verify_tree(state)
        assert all(F(new[0]) >= F(before[0]) and F(new[1]) <= F(before[1])
                   for new, before in zip(state["inside_probability_bounds"], old["inside_probability_bounds"]))
    # No float summation and no analytic coverage lower is substituted.
    json.dumps(state, allow_nan=False)
    assert len(state["critical_values_exact"]) == 5
    assert state["cost_counts"]["conditional_survival_interval_requests"] == 55
    assert state["cost_counts"]["response_calls"] == 0
    assert state["split_trace"][0]["axis"] == 0
    for inside, full in zip(state["inside_probability_bounds"], state["probability_bounds"]):
        assert F(full[0]) == F(inside[0])
        assert F(full[1]) == min(F(1), F(inside[1])+F(state["tail_mass_upper_exact"]))


def test_six_sigma_tail_and_constant_integrand_enclosure():
    # d=0 is an auxiliary constant-integrand numerical fixture, not a unit-
    # direction public pivot geometry or a formal five-CDF computation.
    geometry = core.DirectionalGeometry(((F(0),),), (F(2),), 8)
    partition = core.SharedCDFPartition(geometry, [F(3)], radius=F(6))
    assert F(partition.summary()["tail_mass_upper_exact"]) <= core.TAIL_LIMIT
    with mp.workdps(110):
        radius = mp.mpf(2)/5
        sf = mp.gammainc(4, 8*radius**2/2, mp.inf)/mp.gamma(4)
        for _ in range(3):
            lower, upper = map(_mp, partition.summary()["probability_bounds"][0])
            assert lower <= sf <= upper
            partition.step()


@pytest.mark.parametrize("failure", ["second_child", "inconsistent_intersection"])
def test_atomic_split_failure_keeps_complete_parent_and_can_continue(monkeypatch, failure):
    geometry = core.DirectionalGeometry(((F(0),),), (F(2),), 8)
    partition = core.SharedCDFPartition(geometry, [F(3)], radius=F(1))
    before = partition.state()
    heap_before = list(partition._heap)
    original = core._box_enclosure
    calls = 0

    def faulty(*args, **kwargs):
        nonlocal calls
        calls += 1
        if failure == "second_child" and calls == 2:
            raise ArithmeticError("injected second-child failure")
        mass, records, bounds = original(*args, **kwargs)
        if failure == "inconsistent_intersection":
            bounds = tuple((F(0), F(0)) for _ in bounds)
        return mass, records, bounds

    monkeypatch.setattr(core, "_box_enclosure", faulty)
    with pytest.raises(ArithmeticError):
        partition.step()
    after = partition.state()
    for field in ("nodes", "leaf_ids", "split_trace", "inside_probability_bounds", "leaf_count", "step_count"):
        assert after[field] == before[field]
    assert partition._heap == heap_before
    monkeypatch.setattr(core, "_box_enclosure", original)
    partition.step()
    _verify_tree(partition.state())


def test_cache_reset_does_not_evaluate_any_special_function():
    core.clear_numerical_caches()
    assert core._sf_scalar.cache_info().currsize == 0
    assert core._normal_endpoint.cache_info().currsize == 0
    assert core._sf_scalar.cache_info().misses == 0
    assert core._normal_endpoint.cache_info().misses == 0
