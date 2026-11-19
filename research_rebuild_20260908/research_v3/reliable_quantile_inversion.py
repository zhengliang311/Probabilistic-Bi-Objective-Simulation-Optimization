"""Bounded inversion using reliable, full single-c CDF enclosures.

The caller authenticates public geometry and the previously computed endpoint
evidence, and starts the clock before clearing caches/building the geometry.
This module performs no file I/O, response generation, fitting or recommendation.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from fractions import Fraction as F
import math
import time

from .directional_quantile_moment_switch import MomentSwitchCDFPartition

TARGET = F(19, 20)


def _exact(value):
    if isinstance(value, bool) or not isinstance(value, (F, int, str)):
        raise TypeError("Require exact Fraction, integer or rational string")
    return F(value)


def _probability_pair(values):
    if not isinstance(values, (tuple, list)) or len(values) != 2:
        raise ValueError("Expected two exact probability endpoints")
    lower, upper = map(_exact, values)
    if not F(0) <= lower <= upper <= F(1):
        raise ValueError("Invalid probability enclosure")
    return lower, upper


def cdf_decision(probability_interval):
    """Equality proves the upper endpoint only when the lower CDF bound is .95."""
    lower, upper = _probability_pair(probability_interval)
    if upper < TARGET:
        return "below_target"
    if lower >= TARGET:
        return "at_or_above_target"
    return "undetermined"


def single_c_partition(geometry, critical):
    """The unchanged moment/switch kernel on one exact c and radius six."""
    critical = _exact(critical)
    if critical < 0:
        raise ValueError("Critical value must be nonnegative")
    return MomentSwitchCDFPartition(geometry, (critical,), radius=F(6))


def _validate_summary(value):
    if type(value["leaf_count"]) is not int or value["leaf_count"] < 1:
        raise ValueError("A query must retain at least one leaf")
    if type(value["step_count"]) is not int or value["step_count"] != value["leaf_count"]-1:
        raise ValueError("A query must contain one root plus binary splits")
    if len(value["probability_bounds"]) != 1 or len(value["inside_probability_bounds"]) != 1:
        raise ValueError("Expected exactly one CDF request per query")
    inside = _probability_pair(value["inside_probability_bounds"][0])
    full = _probability_pair(value["probability_bounds"][0])
    tail = _exact(value["tail_mass_upper_exact"])
    if not 0 <= tail <= 1 or full != (inside[0], min(F(1), inside[1]+tail)):
        raise ValueError("Full CDF must include the single upper-tail enclosure")
    if _exact(value["maximum_inside_width_exact"]) != inside[1]-inside[0]:
        raise ValueError("Saved internal width disagrees with its interval")
    return value


def _summary(partition):
    value = deepcopy(partition.summary())
    try:
        return _validate_summary(value)
    except Exception as error:
        error.partial_record = {"phase": "query_summary_validation",
                                "summary_returned": value,
                                "nested_failure": deepcopy(getattr(error, "partial_record", None))}
        raise


@dataclass
class FrozenQuery:
    """Delay complete-tree serialization while freezing query-local cost counts.

    The old kernel uses global numerical-cache counters. Its summary is captured
    when this query terminates, before another query can add cache operations.
    Calling state() later never re-evaluates an integral or changes that scope.
    """
    partition: object
    terminal_summary: dict | None = None

    def state(self):
        state = self.partition.state()
        if self.terminal_summary is not None:
            state.update(deepcopy(self.terminal_summary))
        state["query_summary_scope"] = (
            "Summary and cache differences frozen at this query's termination; "
            "complete tree materialized after the shared computation budget.")
        return state


@dataclass
class InversionResult:
    record: dict
    query_objects: tuple[FrozenQuery | None, ...]


def invert_quantile(geometry, initial_bracket, *, started, clock=time.perf_counter,
                    seconds=120.0, cumulative_leaves=65536,
                    critical_width=F(1, 100), max_successful_bisections=9,
                    partition_factory=None):
    """Return a preserved valid bracket, including on a numerical query failure.

    A normal resource exit has status ``completed`` and can have unmet critical
    precision. A numerical exception has status ``failed_preserved``; it never
    starts another query. Invalid initial evidence/configuration raises before
    creating any query because it cannot establish a valid initial upper bound.

    All roots and splits share the supplied start time and cumulative leaf
    allowance. The factory(geometry, exact_c) and clock are injectable for small
    deterministic lifecycle tests. No state() calls occur inside this routine.
    """
    width_goal = _exact(critical_width)
    if width_goal <= 0:
        raise ValueError("Critical bracket width target must be positive")
    if type(cumulative_leaves) is not int or cumulative_leaves < 1:
        raise ValueError("Cumulative leaf limit must be a positive integer")
    if type(max_successful_bisections) is not int or not 0 <= max_successful_bisections <= 9:
        raise ValueError("Allow at most nine successful midpoint decisions")
    if isinstance(seconds, bool) or not isinstance(seconds, (float, int)) or not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("Positive finite shared seconds required")
    if isinstance(started, bool) or not isinstance(started, (float, int)) or not math.isfinite(started):
        raise ValueError("Finite common start time required")
    lower, upper = (_exact(initial_bracket[key]) for key in ("lower_exact", "upper_exact"))
    lower_cdf = _probability_pair(initial_bracket["lower_cdf_interval"])
    upper_cdf = _probability_pair(initial_bracket["upper_cdf_interval"])
    if not 0 <= lower < upper or cdf_decision(lower_cdf) != "below_target" or cdf_decision(upper_cdf) != "at_or_above_target":
        raise ValueError("Initial endpoint evidence must prove F(lower)<.95<=F(upper)")
    if lower_cdf[0] > upper_cdf[1]:
        raise ValueError("Initial endpoint evidence conflicts with monotonicity")
    bracket = {
        "lower_exact": str(lower), "upper_exact": str(upper),
        "lower_cdf_interval": [str(x) for x in lower_cdf],
        "upper_cdf_interval": [str(x) for x in upper_cdf],
        "lower_source": deepcopy(initial_bracket.get("lower_source", {"kind": "initial_endpoint", "endpoint": "lower"})),
        "upper_source": deepcopy(initial_bracket.get("upper_source", {"kind": "initial_endpoint", "endpoint": "upper"})),
    }
    queries, objects = [], []
    factory = single_c_partition if partition_factory is None else partition_factory
    last_elapsed = 0.0
    successes = root_attempts = roots_initialized = splits_completed = 0
    root_constructors_returned = split_calls_returned = 0
    failed_roots = failed_splits = 0
    cumulative_count = 0
    overshoots = []

    def elapsed():
        nonlocal last_elapsed
        now = clock()-started
        if not math.isfinite(now) or now < 0 or now < last_elapsed:
            raise ValueError("Injected clock must be finite and monotone after the supplied start")
        last_elapsed = now
        return now

    def finish(reason, *, failure=None):
        now = elapsed()
        current_width = _exact(bracket["upper_exact"])-_exact(bracket["lower_exact"])
        record = {
            "status": "failed_preserved" if failure is not None else "completed",
            "stop_reason": reason, "target_probability_exact": str(TARGET),
            "initial_bracket": deepcopy(initial), "final_bracket": deepcopy(bracket),
            "critical_bracket_width_exact": str(current_width),
            "critical_width_target_exact": str(width_goal),
            "critical_precision_met": current_width <= width_goal,
            "valid_upper_bound_preserved": True,
            "successful_bisections": successes,
            "maximum_successful_bisections": max_successful_bisections,
            "shared_seconds_limit": seconds, "cumulative_leaf_limit": cumulative_leaves,
            "compute_seconds": now, "deadline_overrun_seconds": max(0.0, now-seconds),
            "query_count": len(queries), "query_root_attempt_count": root_attempts,
            "initialized_query_count": roots_initialized,
            "successful_atomic_split_count": splits_completed,
            "root_constructor_return_count": root_constructors_returned,
            "atomic_split_return_count": split_calls_returned,
            "failed_root_attempt_count": failed_roots, "failed_atomic_split_count": failed_splits,
            "cumulative_leaf_count": cumulative_count,
            "atomic_operations_finished_after_deadline": deepcopy(overshoots),
            "query_records": queries, "failure": failure,
            "new_scalar_responses": 0, "new_statistical_fits": 0,
            "new_recommendations": 0, "random_generator_calls": 0,
            "state_serializations_during_computation": 0,
            "scope": ("Reliable midpoint decisions from complete CDF intervals only. "
                      "Initial evidence source authentication belongs to the caller. "
                      "No internal-CDF-width stopping rule, no response data, and no performance claim. "
                      "Cumulative leaves sum retained query terminal leaves, including explicitly unvalidated "
                      "summary leaf counts on failure. Constructor/split returns and successful validation "
                      "counts are separate; failures never authorize an endpoint update."),
        }
        return InversionResult(record, tuple(objects))

    initial = deepcopy(bracket)
    while True:
        now = elapsed()
        if _exact(bracket["upper_exact"])-_exact(bracket["lower_exact"]) <= width_goal:
            return finish("critical_precision_met")
        if successes >= max_successful_bisections:
            return finish("successful_bisection_limit")
        if cumulative_count >= cumulative_leaves:
            return finish("cumulative_leaf_budget_exhausted")
        if now >= seconds:
            return finish("time_budget_exhausted")
        midpoint = (_exact(bracket["lower_exact"])+_exact(bracket["upper_exact"]))/2
        before = elapsed()  # Check immediately before the atomic root constructor.
        if before >= seconds:
            return finish("time_budget_exhausted")
        query_id = len(queries)
        closed_leaves = cumulative_count
        query = {
            "query_id": query_id, "critical_exact": str(midpoint),
            "bracket_before": deepcopy(bracket), "bracket_after": deepcopy(bracket),
            "root_started": True, "root_constructor_returned": False, "initialized": False,
            "root_before_seconds": before, "root_after_seconds": None,
            "atomic_root_seconds": None,
            "cumulative_leaf_count_before_root": closed_leaves,
            "cumulative_leaf_count_after_root": None,
            "initial_summary": None, "final_summary": None,
            "timed_split_trace": [], "decision_trace": [], "decision": "undetermined",
            "decision_cdf_interval": None, "status": "initializing", "failure": None,
            "terminal_seconds": None, "query_compute_seconds": None,
            "cumulative_leaf_count_at_end": None,
            "unvalidated_final_summary": None,
        }
        queries.append(query)
        objects.append(None)
        root_attempts += 1
        operation = "root_initialization"
        operation_phase = "root_constructor"
        operation_before = before
        partition = None
        returned_step = None
        try:
            partition = factory(geometry, midpoint)
            root_constructors_returned += 1
            query["root_constructor_returned"] = True
            objects[-1] = FrozenQuery(partition)
            operation_phase = "root_summary_validation"
            snapshot = _summary(partition)
            if snapshot["leaf_count"] != 1:
                raise ValueError("A newly constructed query must contain exactly one root")
            after = elapsed()
            roots_initialized += 1
            cumulative_count = closed_leaves+1
            query.update(initialized=True, root_after_seconds=after, atomic_root_seconds=after-before,
                         cumulative_leaf_count_after_root=cumulative_count,
                         initial_summary=deepcopy(snapshot), final_summary=deepcopy(snapshot), status="refining")
            if before < seconds <= after:
                overshoots.append({"query_id": query_id, "operation": operation,
                                   "before_seconds": before, "after_seconds": after})
            while True:
                query["final_summary"] = deepcopy(snapshot)
                objects[-1].terminal_summary = deepcopy(snapshot)
                interval = snapshot["probability_bounds"][0]
                decision = cdf_decision(interval)
                query["decision"] = decision
                query["decision_cdf_interval"] = [str(x) for x in _probability_pair(interval)]
                query["decision_trace"].append({
                    "after_successful_splits": snapshot["step_count"],
                    "observed_at_seconds": last_elapsed,
                    "cdf_interval": deepcopy(query["decision_cdf_interval"]),
                    "decision": decision, "cumulative_leaf_count": cumulative_count,
                    "bracket_before": deepcopy(bracket),
                })
                if decision != "undetermined":
                    endpoint = "lower" if decision == "below_target" else "upper"
                    bracket[endpoint+"_exact"] = str(midpoint)
                    bracket[endpoint+"_cdf_interval"] = deepcopy(query["decision_cdf_interval"])
                    bracket[endpoint+"_source"] = {"kind": "query", "query_id": query_id}
                    query.update(status="decided", bracket_after=deepcopy(bracket),
                                 terminal_seconds=last_elapsed,
                                 query_compute_seconds=last_elapsed-query["root_before_seconds"],
                                 cumulative_leaf_count_at_end=cumulative_count)
                    successes += 1
                    break
                now = elapsed()
                if cumulative_count >= cumulative_leaves:
                    query["status"] = "undetermined_resource_exit"
                    query.update(terminal_seconds=now, query_compute_seconds=now-query["root_before_seconds"],
                                 cumulative_leaf_count_at_end=cumulative_count)
                    return finish("cumulative_leaf_budget_exhausted")
                if now >= seconds:
                    query["status"] = "undetermined_resource_exit"
                    query.update(terminal_seconds=now, query_compute_seconds=now-query["root_before_seconds"],
                                 cumulative_leaf_count_at_end=cumulative_count)
                    return finish("time_budget_exhausted")
                before = elapsed()
                if before >= seconds:
                    query["status"] = "undetermined_resource_exit"
                    query.update(terminal_seconds=before, query_compute_seconds=before-query["root_before_seconds"],
                                 cumulative_leaf_count_at_end=cumulative_count)
                    return finish("time_budget_exhausted")
                operation, operation_before = "atomic_split", before
                operation_phase = "split_call"
                returned_step = None
                split = partition.step()
                split_calls_returned += 1
                returned_step = deepcopy(split)
                operation_phase = "split_summary_validation"
                updated = _summary(partition)
                after = elapsed()
                operation_phase = "split_consistency_validation"
                if updated["leaf_count"] != snapshot["leaf_count"]+1:
                    raise ValueError("An atomic split must add exactly one leaf")
                old_pair = _probability_pair(snapshot["probability_bounds"][0])
                new_pair = _probability_pair(updated["probability_bounds"][0])
                if not old_pair[0] <= new_pair[0] <= new_pair[1] <= old_pair[1]:
                    raise ArithmeticError("Refinement did not preserve its previous full CDF enclosure")
                cumulative_count = closed_leaves+updated["leaf_count"]
                splits_completed += 1
                query["timed_split_trace"].append({
                    "before_seconds": before, "after_seconds": after,
                    "atomic_step_seconds": after-before, "split": deepcopy(split),
                    "leaf_count_after": updated["leaf_count"],
                    "cumulative_leaf_count_after": cumulative_count,
                    "probability_bounds_after": deepcopy(updated["probability_bounds"]),
                    "inside_probability_bounds_after": deepcopy(updated["inside_probability_bounds"]),
                    "maximum_inside_width_exact_after": updated["maximum_inside_width_exact"],
                })
                if before < seconds <= after:
                    overshoots.append({"query_id": query_id, "operation": operation,
                                       "before_seconds": before, "after_seconds": after})
                snapshot = updated
        except Exception as error:
            after = elapsed()
            failed_roots += operation == "root_initialization"
            failed_splits += operation == "atomic_split"
            if partition is not None:
                try:
                    preserved = _summary(partition)
                except Exception as summary_error:
                    preserved = query["final_summary"]
                    summary_failure = getattr(summary_error, "partial_record", None)
                    unvalidated = summary_failure.get("summary_returned") if isinstance(summary_failure, dict) else None
                    query["unvalidated_final_summary"] = deepcopy(unvalidated)
                    # Structural leaf counts describe work, not a valid CDF.
                    if isinstance(unvalidated, dict) and type(unvalidated.get("leaf_count")) is int and unvalidated["leaf_count"] >= 1:
                        cumulative_count = closed_leaves+unvalidated["leaf_count"]
                query["final_summary"] = deepcopy(preserved)
                if objects[-1] is not None:
                    objects[-1].terminal_summary = deepcopy(preserved)
                if preserved is not None and query["unvalidated_final_summary"] is None:
                    cumulative_count = closed_leaves+preserved["leaf_count"]
            failure = {"query_id": query_id, "operation": operation,
                       "operation_phase": operation_phase,
                       "exception_type": type(error).__name__, "message": str(error),
                       "before_seconds": operation_before, "after_seconds": after,
                       "atomic_operation_seconds": after-operation_before,
                       "partial_record": deepcopy(getattr(error, "partial_record", None)),
                       "returned_step_evidence": returned_step,
                       "valid_bracket_preserved": deepcopy(bracket)}
            if operation_before < seconds <= after:
                overshoots.append({"query_id": query_id, "operation": operation,
                                   "before_seconds": operation_before, "after_seconds": after,
                                   "failed": True})
            query.update(status="failed_preserved", failure=failure, bracket_after=deepcopy(bracket),
                         terminal_seconds=after, query_compute_seconds=after-query["root_before_seconds"],
                         cumulative_leaf_count_at_end=cumulative_count)
            if operation == "root_initialization":
                query.update(root_after_seconds=after, atomic_root_seconds=after-query["root_before_seconds"])
            return finish("numerical_failure", failure=failure)
