"""Deterministic controller fixtures; no formal inversion or random responses."""
from copy import deepcopy
from fractions import Fraction as F

import pytest

from research_v3 import reliable_quantile_inversion as module


class Clock:
    def __init__(self, value=0.0):
        self.value = float(value)

    def __call__(self):
        return self.value

    def advance(self, amount):
        self.value += amount


def bracket():
    return {"lower_exact": "4", "upper_exact": "8",
            "lower_cdf_interval": ["9/10", "47/50"],
            "upper_cdf_interval": ["24/25", "49/50"]}


class FakePartition:
    def __init__(self, intervals, clock, *, tail=F(0), step_seconds=0,
                 fail_step=False, cache=None):
        self.intervals = [tuple(map(F, x)) for x in intervals]
        self.clock, self.tail, self.step_seconds = clock, tail, step_seconds
        self.fail_step, self.cache = fail_step, cache if cache is not None else [0]
        self.initial_cache = self.cache[0]
        self.cache[0] += 1
        self.index = self.state_calls = 0

    def summary(self):
        lo, hi = self.intervals[min(self.index, len(self.intervals)-1)]
        return {"leaf_count": self.index+1, "step_count": self.index,
                "inside_probability_bounds": [[str(lo), str(hi)]],
                "probability_bounds": [[str(lo), str(min(F(1), hi+self.tail))]],
                "maximum_inside_width_exact": str(hi-lo),
                "tail_mass_upper_exact": str(self.tail),
                "target_precision_met": hi-lo <= F(1, 10000),
                "cost_counts": {"synthetic_cache_calls": self.cache[0]-self.initial_cache}}

    def step(self):
        self.clock.advance(self.step_seconds)
        self.cache[0] += 1
        if self.fail_step:
            error = ArithmeticError("injected second-child failure")
            error.partial_record = {"phase": "second_child", "bad_candidate": ["2", "1"]}
            raise error
        self.index += 1
        return {"split_index": self.index, "synthetic": True}

    def state(self):
        self.state_calls += 1
        return {"synthetic_tree_steps": self.index, **self.summary()}


@pytest.mark.parametrize("interval,expected", [
    (("0", "94999/100000"), "below_target"),
    (("19/20", "1"), "at_or_above_target"),
    (("19/20", "19/20"), "at_or_above_target"),
    (("47/50", "19/20"), "undetermined"),
    (("94999999/100000000", "95000001/100000000"), "undetermined"),
])
def test_strict_and_nonstrict_decision_boundaries(interval, expected):
    assert module.cdf_decision(interval) == expected


def test_exact_midpoints_nine_decisions_and_frozen_delayed_states():
    clock, cache, requested, partitions = Clock(), [0], [], []
    crossing = F(37, 6)

    def factory(geometry, critical):
        requested.append(critical)
        interval = (F(47, 50), F(47, 50)) if critical < crossing else (F(24, 25), F(24, 25))
        p = FakePartition([interval], clock, cache=cache)
        partitions.append(p)
        return p

    original = bracket()
    result = module.invert_quantile(object(), original, started=0, clock=clock, partition_factory=factory)
    record = result.record
    assert original == bracket()
    assert record["status"] == "completed" and record["stop_reason"] == "critical_precision_met"
    assert record["successful_bisections"] == record["query_count"] == 9
    assert record["cumulative_leaf_count"] == 9 and record["successful_atomic_split_count"] == 0
    lo, hi = F(4), F(8)
    for critical, query in zip(requested, record["query_records"]):
        assert critical == (lo+hi)/2
        assert F(query["bracket_before"]["lower_exact"]) == lo
        assert F(query["bracket_before"]["upper_exact"]) == hi
        if critical < crossing:
            lo = critical
        else:
            hi = critical
        assert query["status"] == "decided" and len(query["decision_trace"]) == 1
        assert query["cumulative_leaf_count_at_end"] == query["query_id"]+1
    assert hi-lo == F(1, 128) == F(record["critical_bracket_width_exact"])
    assert lo < crossing <= hi
    assert all(p.state_calls == 0 for p in partitions)
    # The old object's dynamic cache summary now includes later queries;
    # the wrapper must preserve its query-local terminal snapshot.
    assert partitions[0].summary()["cost_counts"]["synthetic_cache_calls"] == 9
    for obj, query in zip(result.query_objects, record["query_records"]):
        saved = obj.state()
        assert saved["cost_counts"]["synthetic_cache_calls"] == 1
        assert all(saved[key] == value for key, value in query["final_summary"].items())


def test_ninth_decision_limit_does_not_start_a_tenth_query():
    clock = Clock()
    result = module.invert_quantile(object(), bracket(), started=0, clock=clock,
        critical_width=F(1, 10**6), partition_factory=lambda g, c: FakePartition([(F(24,25), F(24,25))], clock))
    assert result.record["stop_reason"] == "successful_bisection_limit"
    assert result.record["query_count"] == 9 and not result.record["critical_precision_met"]


def test_narrow_undetermined_cdf_must_refine_and_equality_lower_can_move_upper():
    clock = Clock()
    fake = FakePartition([(F(949999,10**6), F(950001,10**6)), (F(19,20), F(950001,10**6))], clock)
    result = module.invert_quantile(object(), bracket(), started=0, clock=clock,
        max_successful_bisections=1, partition_factory=lambda g,c: fake)
    query = result.record["query_records"][0]
    assert query["initial_summary"]["target_precision_met"] is True
    assert [item["decision"] for item in query["decision_trace"]] == ["undetermined", "at_or_above_target"]
    assert query["decision_trace"][0]["bracket_before"] == query["decision_trace"][1]["bracket_before"]
    assert result.record["final_bracket"]["upper_exact"] == "6"
    assert result.record["successful_atomic_split_count"] == 1


def test_wide_cdf_with_proven_sign_stops_without_refining():
    clock = Clock()
    fake = FakePartition([(F(0), F(9,10))], clock)
    result = module.invert_quantile(object(), bracket(), started=0, clock=clock,
        max_successful_bisections=1, partition_factory=lambda g,c: fake)
    assert result.record["final_bracket"]["lower_exact"] == "6"
    assert not result.record["query_records"][0]["initial_summary"]["target_precision_met"]
    assert fake.index == 0


def test_tail_prevents_false_below_target_decision():
    clock = Clock()
    fake = FakePartition([(F(949,1000), F(949,1000))], clock, tail=F(1,500))
    result = module.invert_quantile(object(), bracket(), started=0, clock=clock,
        cumulative_leaves=1, partition_factory=lambda g,c: fake)
    assert result.record["query_records"][0]["decision"] == "undetermined"
    assert result.record["final_bracket"] == result.record["initial_bracket"]
    assert result.record["valid_upper_bound_preserved"] and not result.record["critical_precision_met"]


def test_cumulative_budget_includes_closed_query_leaves_and_new_root():
    clock, partitions = Clock(), []

    def factory(g,c):
        sequence = [(F(9,10), F(1)), (F(24,25), F(49,50))] if not partitions else [(F(9,10), F(1))]
        p = FakePartition(sequence, clock)
        partitions.append(p)
        return p

    result = module.invert_quantile(object(), bracket(), started=0, clock=clock,
        cumulative_leaves=3, partition_factory=factory)
    assert result.record["stop_reason"] == "cumulative_leaf_budget_exhausted"
    assert [p.index+1 for p in partitions] == [2,1]
    assert result.record["cumulative_leaf_count"] == 3
    assert result.record["query_records"][1]["cumulative_leaf_count_before_root"] == 2
    assert result.record["query_records"][1]["status"] == "undetermined_resource_exit"
    assert result.record["final_bracket"]["upper_exact"] == "6"


def test_preparation_and_immediate_pre_root_deadline_are_shared():
    calls = []
    result = module.invert_quantile(object(), bracket(), started=0, clock=Clock(120),
        partition_factory=lambda g,c: calls.append(c))
    assert result.record["query_count"] == 0 and not calls
    readings = iter((119.0,120.0,120.0))
    result = module.invert_quantile(object(), bracket(), started=0, clock=lambda: next(readings),
        partition_factory=lambda g,c: calls.append(c))
    assert result.record["stop_reason"] == "time_budget_exhausted" and not calls


@pytest.mark.parametrize("overrun_during", ["root", "split"])
def test_atomic_operation_may_finish_after_deadline_but_no_new_operation_starts(overrun_during):
    clock, requested = Clock(), []

    def factory(g,c):
        requested.append(c)
        if overrun_during == "root":
            clock.advance(121)
            return FakePartition([(F(24,25), F(49,50))], clock)
        return FakePartition([(F(9,10), F(1)), (F(24,25), F(49,50))], clock, step_seconds=121)

    result = module.invert_quantile(object(), bracket(), started=0, clock=clock, partition_factory=factory)
    assert requested == [F(6)]
    assert result.record["stop_reason"] == "time_budget_exhausted"
    assert result.record["deadline_overrun_seconds"] == 1
    assert len(result.record["atomic_operations_finished_after_deadline"]) == 1
    assert result.record["final_bracket"]["upper_exact"] == "6"


def test_root_failure_after_decided_query_preserves_upper_source_and_no_restart():
    clock, requested = Clock(), []

    def factory(g,c):
        requested.append(c)
        if len(requested) == 2:
            error = ArithmeticError("injected root failure")
            error.partial_record = {"box": ["-6","6"], "candidate": ["2","1"]}
            raise error
        return FakePartition([(F(24,25), F(49,50))], clock)

    result = module.invert_quantile(object(), bracket(), started=0, clock=clock, partition_factory=factory)
    r = result.record
    assert r["status"] == "failed_preserved" and r["stop_reason"] == "numerical_failure"
    assert r["successful_bisections"] == 1 and r["cumulative_leaf_count"] == 1
    assert r["final_bracket"]["upper_exact"] == "6"
    assert r["final_bracket"]["upper_source"] == {"kind":"query", "query_id":0}
    assert r["failed_root_attempt_count"] == 1
    assert r["failure"]["partial_record"]["candidate"] == ["2","1"]
    assert result.query_objects[0] is not None and result.query_objects[1] is None
    assert requested == [F(6), F(5)]


def test_failed_atomic_split_preserves_tree_bracket_and_attempt_cost():
    clock = Clock()
    fake = FakePartition([(F(9,10), F(1))], clock, step_seconds=.25, fail_step=True)
    result = module.invert_quantile(object(), bracket(), started=0, clock=clock,
        partition_factory=lambda g,c: fake)
    r = result.record
    assert r["status"] == "failed_preserved" and fake.index == 0
    assert r["final_bracket"] == r["initial_bracket"]
    assert r["failed_atomic_split_count"] == 1 and r["successful_atomic_split_count"] == 0
    assert r["cumulative_leaf_count"] == 1
    assert r["failure"]["partial_record"]["phase"] == "second_child"
    assert r["query_records"][0]["timed_split_trace"] == []
    assert result.query_objects[0].state()["cost_counts"]["synthetic_cache_calls"] == 2


def test_constructor_return_then_invalid_summary_retains_paid_root_and_failure_evidence():
    clock = Clock()

    class BadSummary(FakePartition):
        def summary(self):
            result = super().summary()
            result["probability_bounds"] = [["0","1"], ["0","1"]]
            return result

    fake = BadSummary([(F(9,10), F(1))], clock)
    result = module.invert_quantile(object(), bracket(), started=0, clock=clock,
        partition_factory=lambda g,c: fake)
    r, q = result.record, result.record["query_records"][0]
    assert r["status"] == "failed_preserved"
    assert r["root_constructor_return_count"] == 1 and r["initialized_query_count"] == 0
    assert r["cumulative_leaf_count"] == 1 and r["failed_root_attempt_count"] == 1
    assert q["root_constructor_returned"] and not q["initialized"]
    assert q["final_summary"] is None and q["unvalidated_final_summary"]["leaf_count"] == 1
    assert q["failure"]["partial_record"]["phase"] == "query_summary_validation"
    assert r["final_bracket"] == r["initial_bracket"]
    assert result.query_objects[0] is not None


def test_returned_but_nonnested_split_is_not_successful_validation():
    clock = Clock()
    fake = FakePartition([(F(94,100), F(96,100)), (F(93,100), F(97,100))], clock)
    result = module.invert_quantile(object(), bracket(), started=0, clock=clock,
        partition_factory=lambda g,c: fake)
    r, q = result.record, result.record["query_records"][0]
    assert r["status"] == "failed_preserved" and fake.index == 1
    assert r["atomic_split_return_count"] == 1 and r["successful_atomic_split_count"] == 0
    assert r["cumulative_leaf_count"] == 2 and r["failed_atomic_split_count"] == 1
    assert q["timed_split_trace"] == []
    assert q["failure"]["operation_phase"] == "split_consistency_validation"
    assert q["failure"]["returned_step_evidence"]["split_index"] == 1
    assert r["final_bracket"] == r["initial_bracket"]


def test_invalid_initial_evidence_and_inexact_inputs_never_construct_root():
    def forbidden(*args):
        raise AssertionError("Invalid inputs reached a numerical query")

    for update in ({"lower_cdf_interval":["9/10","19/20"]},
                   {"upper_cdf_interval":["949/1000","1"]},
                   {"lower_exact":4.0}, {"upper_exact":True}, {"upper_exact":"4"}):
        source = {**bracket(), **update}
        with pytest.raises((ValueError, TypeError)):
            module.invert_quantile(object(), source, started=0, clock=Clock(), partition_factory=forbidden)
    for config in ({"cumulative_leaves":0}, {"critical_width":0}, {"max_successful_bisections":10},
                   {"seconds":float("inf")}, {"critical_width":.01}):
        with pytest.raises((ValueError, TypeError)):
            module.invert_quantile(object(), bracket(), started=0, clock=Clock(), partition_factory=forbidden, **config)


def test_real_single_c_kernel_entry_only_no_refinement_or_quantile_search():
    from research_v3.directional_quantile_moment_switch import build_public_geometry
    # This is one root at a non-study c, not either formal inversion run.
    geometry = build_public_geometry(1)
    partition = module.single_c_partition(geometry, F(7,3))
    summary = module._summary(partition)
    assert partition.critical_values == (F(7,3),)
    assert summary["leaf_count"] == 1 and summary["step_count"] == 0
    assert len(summary["probability_bounds"]) == 1
    assert summary["cost_counts"]["response_calls"] == summary["cost_counts"]["simulation_calls"] == 0
