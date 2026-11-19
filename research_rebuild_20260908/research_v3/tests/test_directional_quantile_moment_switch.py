"""Small fixed mathematical fixtures; no formal partition or calibration run."""
from decimal import Decimal
from fractions import Fraction as F
import json

import mpmath as mp
import pytest

from research_v3 import directional_quantile_moment_switch as core
from research_v3.certified_numeric import Interval


def _mp(value):
    value = F(value)
    return mp.mpf(value.numerator)/value.denominator


def _inside(bounds, value):
    assert _mp(bounds[0]) <= value <= _mp(bounds[1])


def _density(z):
    return mp.exp(-z*z/2)/mp.sqrt(2*mp.pi)


def _g(z, degrees=7):
    return mp.mpf(1) if z <= 0 else mp.gammainc(mp.mpf(degrees)/2, degrees*z*z/2, mp.inf)/mp.gamma(mp.mpf(degrees)/2)


def _moments_1d(left, right):
    left, right = _mp(left), _mp(right)
    width = right-left
    # A rescaled integral retains tiny intervals and their central cancellation.
    return tuple(width**(order+1)*mp.quad(lambda t: (t-mp.mpf("0.5"))**order*_density(left+width*t), [0, 1])
                 for order in range(3))


def test_signed_full_moment_matrix_and_negative_cross_term():
    box = ((F(-1, 2), F(1, 4)), (F(1, 5), F(3, 5)))
    helper = core.GaussianBoxMoments(box)
    record = helper.as_dict()
    with mp.workdps(100):
        a, b = [_moments_1d(*pair) for pair in box]
        expected_m = [a[1]*b[0], b[1]*a[0]]
        expected_j = [[a[2]*b[0], a[1]*b[1]], [a[1]*b[1], a[0]*b[2]]]
        _inside(record["mass_interval"], a[0]*b[0])
        for observed, expected in zip(record["first_central_moment_intervals"], expected_m):
            _inside(observed, expected)
        for i in range(2):
            for j in range(2):
                _inside(record["second_central_moment_intervals"][i][j], expected_j[i][j])
        quadratic, evidence = core.quadratic_moment((1, 1), helper.second_moments())
        _inside(core.old._record(quadratic), sum(sum(row) for row in expected_j))
    assert F(record["first_central_moment_intervals"][0][0]) > 0
    assert F(record["first_central_moment_intervals"][1][1]) < 0
    assert F(record["second_central_moment_intervals"][0][1][1]) < 0
    assert F(evidence["signed_terms"][1]["interval"][1]) < 0
    assert helper.as_dict() is record


def test_extremely_narrow_tail_box_keeps_safe_moments_and_displacement_cap():
    box = ((F(6), F(6)+F(1, 10**18)),)
    helper = core.GaussianBoxMoments(box)
    record = helper.as_dict()
    with mp.workdps(140):
        exact = _moments_1d(*box[0])
        _inside(record["mass_interval"], exact[0])
        _inside(record["first_central_moment_intervals"][0], exact[1])
        _inside(record["second_central_moment_intervals"][0][0], exact[2])
        q, evidence = core.quadratic_moment((1,), helper.second_moments())
        cap = F(helper.mass.hi)*((box[0][1]-box[0][0])/2)**2
        assert min(_mp(q.hi), _mp(cap)) >= exact[2] >= 0
        assert F(evidence["nonnegative_interval"][0]) >= 0
    # The raw B expression can be wide from cancellation; it is never silently
    # replaced by zero or advertised as a high-relative-accuracy tail moment.
    assert F(record["one_dimensional_factors"][0]["second_central_interval"][1]) > 0


@pytest.mark.parametrize("degrees", [7, 8])
def test_first_derivative_endpoint_and_stationary_bound(degrees):
    result = core.first_derivative_bound(Interval(Decimal("-0.5"), Decimal("2")), degrees)
    assert {row["kind"] for row in result["candidates"]} == {
        "left_endpoint", "right_endpoint", "positive_stationary_point"}
    with mp.workdps(100):
        constant = 2*(mp.mpf(degrees)/2)**(mp.mpf(degrees)/2)/mp.gamma(mp.mpf(degrees)/2)
        for j in range(21):
            r = mp.mpf(j)/10
            assert constant*r**(degrees-1)*mp.exp(-degrees*r*r/2) <= _mp(result["upper_exact"])
    assert core.first_derivative_bound(Interval(Decimal(-2), Decimal(-1)), degrees)["upper_exact"] == "0"


@pytest.mark.parametrize("offset,slope,status", [
    (F(-1), F(0), "proved_nonpositive"),
    (F(1), F(0), "proved_nonnegative"),
    (F(0), F(0), "proved_nonpositive"),
    (F(0), F(1), "sign_unresolved_moment_bound"),
])
def test_positive_part_bounds_signed_cases_and_ties(offset, slope, status):
    box = ((F(-2, 5), F(3, 10)),)
    anchor = core.AffineLine(0, 1, (0,))
    line = core.AffineLine(1, 1+offset, (slope,))
    result = core.positive_part_moment(line, anchor, box, core.GaussianBoxMoments(box))
    assert result["status"] == status
    with mp.workdps(100):
        exact = mp.quad(lambda z: max(mp.mpf(0), _mp(offset)+_mp(slope)*z)*_density(z),
                        [_mp(box[0][0]), 0, _mp(box[0][1])])
        assert 0 <= exact <= _mp(result["positive_part_upper_exact"])
        alpha = mp.quad(lambda z: (_mp(offset)+_mp(slope)*z)*_density(z), [_mp(box[0][0]), _mp(box[0][1])])
        beta = mp.quad(lambda z: (_mp(offset)+_mp(slope)*z)**2*_density(z), [_mp(box[0][0]), _mp(box[0][1])])
        _inside(result["alpha_interval"], alpha)
        _inside(result["beta_interval"], beta)
    if status == "proved_nonpositive":
        assert result["positive_part_upper_exact"] == "0"


@pytest.mark.parametrize("case", ["active", "cross_zero", "switch", "triple_tie", "zero"])
def test_local_target_integrals_stages_and_retention(case):
    if case == "active":
        lines = [core.AffineLine(0, F(3, 4), (F(1, 3),)), core.AffineLine(1, -2, (0,))]
        exact_lines = [(F(3, 4), F(1, 3)), (-2, 0)]
    elif case == "cross_zero":
        lines = [core.AffineLine(0, 0, (F(1, 3),))]
        exact_lines = [(0, F(1, 3))]
    elif case == "zero":
        lines = [core.AffineLine(0, -2, (1,)), core.AffineLine(1, -3, (-1,))]
        exact_lines = [(-2, 1), (-3, -1)]
    else:
        lines = [core.AffineLine(0, 1, (1,)), core.AffineLine(1, 1, (-1,))]
        exact_lines = [(1, 1), (1, -1)]
        if case == "triple_tie":
            lines.append(core.AffineLine(2, 1, (0,)))
            exact_lines.append((1, 0))
    box = ((F(-1, 10), F(1, 10)),)
    result = core.moment_switch_box_enclosure(lines, 7, 3, box)
    record = result["record"]
    stages = record["stage_intervals"]
    assert set(stages) == {"range", "previous_second_order", "moment_without_switch", "switch_corrected", "final"}
    with mp.workdps(80):
        exact = mp.quad(lambda z: _g(max(_mp(a)+_mp(b)*z for a, b in exact_lines))*_density(z),
                        [mp.mpf("-0.1"), 0, mp.mpf("0.1")])
        _inside(result["final_interval"], exact)
        _inside(stages["previous_second_order"], exact)
    lo, hi = map(F, result["final_interval"])
    prior_lo, prior_hi = map(F, stages["previous_second_order"])
    assert prior_lo <= lo <= hi <= prior_hi
    if case == "zero":
        assert record["branch_status"] == "verified_zero" and record["moment_switch"] is None
    else:
        detail = record["moment_switch"]
        assert F(detail["moment_remainder_upper_exact"]) <= F(detail["old_remainder_upper_exact"])
        if case in ("switch", "triple_tie"):
            assert record["old_branch_status"] == "unresolved_range_fallback"
            assert record["branch_status"] == "moment_switch_corrected"
            assert detail["anchor_activity_proven"] is False
            assert F(detail["switch_penalty_upper_exact"]) > 0
            assert F(stages["switch_corrected"][0]) <= F(stages["moment_without_switch"][0])
        else:
            assert detail["switch_penalty_upper_exact"] == "0"


def test_invalid_degrees_negative_moment_and_empty_intersection_evidence(monkeypatch):
    with pytest.raises(ValueError):
        core.moment_switch_box_enclosure([core.AffineLine(0, -2, (0,))], 1, 0, ((F(-1), F(1)),))
    with pytest.raises(ArithmeticError) as negative:
        core.quadratic_moment((1,), ((Interval.point(-1),),))
    assert negative.value.partial_record["quantity"] == "Quadratic central moment"
    lines = [core.AffineLine(0, 1, (1,)), core.AffineLine(1, 1, (-1,))]
    monkeypatch.setattr(core.previous, "extended_survival_and_derivative", lambda *args: (Interval.point(2), Interval.point(0)))
    with pytest.raises(ArithmeticError) as empty:
        core.moment_switch_box_enclosure(lines, 7, 3, ((F(-1, 100), F(1, 100)),))
    evidence = empty.value.partial_record
    assert evidence["phase"] == "moment_switch_leaf"
    assert evidence["partial_leaf_record"]["stage_intervals"]["previous_second_order"] is not None
    assert evidence["nested_failure_evidence"]["candidate_anchor_bounds"] is not None
    json.dumps(evidence)


def test_small_folded_tree_and_atomic_failure_keep_pending_evidence(monkeypatch):
    geometry = core.build_public_geometry(2)
    partition = core.MomentSwitchCDFPartition(geometry, [0, 3], radius=F(1, 4))
    partition.step()
    before, heap = partition.state(), list(partition._heap)
    assert before["fold_factor"] == 2
    for raw, full in zip(before["nodes"][0]["effective_bounds"], before["inside_probability_bounds"]):
        assert [2*F(x) for x in raw] == list(map(F, full))
    assert F(before["tail_mass_upper_exact"]) == 1-2*F(before["nodes"][0]["mass_interval"][0])
    original, calls = core._leaf_one_impl, 0

    def faulty(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 4:
            raise ArithmeticError("synthetic second-child last-critical failure")
        return original(*args, **kwargs)

    monkeypatch.setattr(core, "_leaf_one_impl", faulty)
    with pytest.raises(ArithmeticError) as error:
        partition.step()
    after = partition.state()
    for key in ("nodes", "leaf_ids", "split_trace", "inside_probability_bounds"):
        assert after[key] == before[key]
    assert partition._heap == heap
    evidence = error.value.partial_record
    assert evidence["phase"] == "uncommitted_moment_switch_node"
    assert len(evidence["completed_critical_records"]) == 1
    assert evidence["leaf_failure_evidence"]["critical_exact"] == "3"
    assert after["cost_counts"]["all_attempts"]["node_enclosure_attempts"] > before["cost_counts"]["all_attempts"]["node_enclosure_attempts"]
    json.dumps(evidence)
