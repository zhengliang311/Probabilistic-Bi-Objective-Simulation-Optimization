"""Independent, read-only presentation check; no production imports or CDF calls.

The controller's author wrote this checker independently of the report writer.
Numerical validity is supplied by the separately authored complete output audit.
Only saved exact endpoints, decisions, resource counts and displays are checked.
"""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import time

ROOT = Path(__file__).resolve().parents[1]
TARGET = F(19, 20)
ZERO_FIELDS = ("new_scalar_responses", "old_response_values_parsed", "new_statistical_fits",
               "new_recommendations", "new_performance_evaluations", "real_domain_calibrations",
               "random_generator_calls")


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(path):
    result = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024*1024), b""):
            result.update(block)
    return result.hexdigest()


def pair(value):
    assert len(value) == 2
    lo, hi = map(F, value)
    assert 0 <= lo <= hi <= 1
    return lo, hi


def decision(value):
    lo, hi = pair(value)
    return "below_target" if hi < TARGET else "at_or_above_target" if lo >= TARGET else "undetermined"


def outward(value, upper=False):
    scaled = F(value)*10**12
    integer = -((-scaled.numerator)//scaled.denominator) if upper else scaled.numerator//scaled.denominator
    assert integer >= 0
    return f"{integer//10**12}.{integer%10**12:012d}"


def exact_decimal(value):
    q = F(value)
    assert q >= 0 and (q*10**12).denominator == 1
    text = outward(q).rstrip("0").rstrip(".")
    assert F(text) == q
    return text


def bind(directory, files):
    assert files
    for name, digest in files.items():
        path = (directory/name).resolve()
        assert path.is_relative_to(directory.resolve())
        assert sha(path) == digest, str(path)


def check_bracket(value):
    lo, hi = F(value["lower_exact"]), F(value["upper_exact"])
    assert 0 <= lo < hi
    assert decision(value["lower_cdf_interval"]) == "below_target"
    assert decision(value["upper_cdf_interval"]) == "at_or_above_target"
    return lo, hi


def check_summary(value, rank):
    assert value["fold_factor"] == rank
    n = value["leaf_count"]
    assert type(n) is int and n >= 1 and value["step_count"] == n-1
    assert len(value["inside_probability_bounds"]) == len(value["probability_bounds"]) == 1
    inside, total = pair(value["inside_probability_bounds"][0]), pair(value["probability_bounds"][0])
    folded = pair(value["folded_inside_probability_bounds"][0])
    assert inside == tuple(rank*x for x in folded)
    tail = F(value["tail_mass_upper_exact"])
    assert 0 <= tail <= F(1, 10**6)
    assert total == (inside[0], min(F(1), inside[1]+tail))
    assert F(value["maximum_inside_width_exact"]) == inside[1]-inside[0]
    assert value["cost_counts"]["node_enclosure_count"] == 2*n-1
    assert value["cost_counts"]["committed_critical_enclosures"] == 2*n-1
    return inside, total


def flat_counts(value):
    counts = {}
    for key, item in value.items():
        entries = (("all_attempts."+k, v) for k, v in item.items()) if key == "all_attempts" else ((key, item),)
        for name, number in entries:
            assert type(number) is int and number >= 0
            assert name not in counts
            counts[name] = number
    return counts


def check_geometry(source, rank):
    folder = source/f"rank{rank}"
    result, costs = read(folder/"result.json"), read(folder/"costs.json")
    complete = read(folder/"complete.json")
    assert complete["status"] == result["status"] == "completed"
    bind(folder, complete["files"])
    assert result["rank"] == rank and result["design_count"] == result["sample_count"] == 9
    assert result["residual_degrees_of_freedom"] == 9-rank and result["fold_factor"] == rank
    assert result["control_variables"] == 1 and result["candidate_levels"] == 9
    assert all(result[name] == 0 for name in ZERO_FIELDS)
    assert result["simulation_evaluation_budget_used"] == result["state_serializations_during_computation"] == 0
    assert result["failure"] is None
    assert F(result["target_probability_exact"]) == TARGET
    assert F(result["critical_width_target_exact"]) == F(1,100)
    assert result["shared_seconds_limit"] == 120 and result["cumulative_leaf_limit"] == 65536
    assert result["maximum_successful_bisections"] == 9
    bracket = deepcopy(result["initial_bracket"])
    assert check_bracket(bracket) == (F(4),F(8))
    old = ROOT/"outputs/moment_switch_quantile_feasibility"
    old_run = read(old/f"rank{rank}/result.json")
    assert pair(bracket["lower_cdf_interval"]) == pair(old_run["final_summary"]["probability_bounds"][2])
    assert pair(bracket["upper_cdf_interval"]) == pair(old_run["final_summary"]["probability_bounds"][3])
    initial = result["initial_evidence"]
    assert initial["source_complete_sha256"] == sha(old/"complete.json")
    assert initial["audit_sha256"] == sha(ROOT/"reviews/moment_switch_quantile_output_independent_audit.json")
    for name, digest in initial["endpoint_file_hashes"].items():
        assert sha(old/name) == digest
    assert initial["old_endpoint_integrals_repeated"] == initial["old_conservative_constants_recomputed"] == 0

    count = successful = splits = decision_count = 0
    counters = Counter()
    rows = []
    points = [{"rank":rank,"cumulative_leaves":0,"compute_seconds":0.0,"width_exact":"4",
               "source":"initial_authenticated_endpoints","query_id":None}]
    last_terminal = result["geometry_preparation_seconds"]
    overshoots = []
    for index, query in enumerate(result["query_records"]):
        qdir = folder/"queries"/f"query{index:03d}"
        assert read(qdir/"record.json") == query
        assert (qdir/"partition.json").is_file()  # Its contents are bound by the full numeric audit.
        assert query["query_id"] == index and query["bracket_before"] == bracket
        lo, hi = check_bracket(bracket)
        width = hi-lo
        critical = F(query["critical_exact"])
        assert critical == (lo+hi)/2
        assert successful < 9 and width > F(1,100)
        assert query["root_started"] and query["root_constructor_returned"] and query["initialized"]
        assert query["failure"] is query["unvalidated_final_summary"] is None
        root_before, root_after = query["root_before_seconds"], query["root_after_seconds"]
        assert last_terminal <= root_before < 120 and root_before <= root_after
        assert query["atomic_root_seconds"] == root_after-root_before
        assert query["cumulative_leaf_count_before_root"] == count < 65536
        assert query["cumulative_leaf_count_after_root"] == count+1
        if root_before < 120 <= root_after:
            overshoots.append({"query_id":index,"operation":"root_initialization",
                               "before_seconds":root_before,"after_seconds":root_after})
        start, final = query["initial_summary"], query["final_summary"]
        old_inside, old_cdf = check_summary(start, rank)
        assert start["leaf_count"] == 1
        final_inside, final_cdf = check_summary(final, rank)
        trace = query["timed_split_trace"]
        assert len(trace) == final["leaf_count"]-1
        observations = [(root_after, count+1, old_cdf, 0)]
        last_step_end = root_after
        for step_index, item in enumerate(trace, 1):
            assert decision(old_cdf) == "undetermined"
            assert last_step_end <= item["before_seconds"] < 120
            assert item["after_seconds"] >= item["before_seconds"]
            assert count+step_index < 65536
            assert item["atomic_step_seconds"] == item["after_seconds"]-item["before_seconds"]
            inside = pair(item["inside_probability_bounds_after"][0])
            cdf = pair(item["probability_bounds_after"][0])
            assert old_inside[0] <= inside[0] <= inside[1] <= old_inside[1]
            assert old_cdf[0] <= cdf[0] <= cdf[1] <= old_cdf[1]
            assert cdf == (inside[0], min(F(1), inside[1]+F(start["tail_mass_upper_exact"])))
            assert F(item["maximum_inside_width_exact_after"]) == inside[1]-inside[0]
            assert item["leaf_count_after"] == step_index+1
            assert item["cumulative_leaf_count_after"] == count+step_index+1
            assert pair(item["split"]["root_unfolded_inside_bounds_after"][0]) == inside
            assert tuple(rank*x for x in pair(item["split"]["root_inside_bounds_after"][0])) == inside
            observations.append((item["after_seconds"], count+step_index+1, cdf, step_index))
            if item["before_seconds"] < 120 <= item["after_seconds"]:
                overshoots.append({"query_id":index,"operation":"atomic_split",
                                   "before_seconds":item["before_seconds"],"after_seconds":item["after_seconds"]})
            old_inside, old_cdf, last_step_end = inside, cdf, item["after_seconds"]
        assert (old_inside,old_cdf) == (final_inside,final_cdf)
        assert len(query["decision_trace"]) == len(observations)
        for item, (when, leaves, interval, step_index) in zip(query["decision_trace"], observations):
            assert item["after_successful_splits"] == step_index
            assert item["observed_at_seconds"] == when and item["cumulative_leaf_count"] == leaves
            assert pair(item["cdf_interval"]) == interval and item["decision"] == decision(interval)
            assert item["bracket_before"] == bracket
            points.append({"rank":rank,"query_id":index,"cumulative_leaves":leaves,
                           "compute_seconds":when,"width_exact":str(width),"source":"decision_before_update"})
        verdict = decision(final_cdf)
        assert query["decision"] == verdict and pair(query["decision_cdf_interval"]) == final_cdf
        if verdict == "undetermined":
            assert index == len(result["query_records"])-1
            assert query["status"] == "undetermined_resource_exit"
            assert count+final["leaf_count"] >= 65536 or query["terminal_seconds"] >= 120
        else:
            assert query["status"] == "decided"
            endpoint = "lower" if verdict == "below_target" else "upper"
            bracket[endpoint+"_exact"] = str(critical)
            bracket[endpoint+"_cdf_interval"] = [str(x) for x in final_cdf]
            bracket[endpoint+"_source"] = {"kind":"query","query_id":index}
            successful += 1
        assert query["bracket_after"] == bracket
        width = check_bracket(bracket)[1]-check_bracket(bracket)[0]
        count += final["leaf_count"]
        splits += len(trace)
        decision_count += len(observations)
        assert count == query["cumulative_leaf_count_at_end"] <= 65536
        assert query["terminal_seconds"] >= last_step_end
        assert query["query_compute_seconds"] == query["terminal_seconds"]-root_before
        last_terminal = query["terminal_seconds"]
        points.append({"rank":rank,"query_id":index,"cumulative_leaves":count,
                       "compute_seconds":last_terminal,"width_exact":str(width),"source":"query_terminal"})
        counters.update(flat_counts(final["cost_counts"]))
        rows.append({"rank":rank,"query_id":index,"critical_exact":query["critical_exact"],
            "cdf_interval_exact":query["decision_cdf_interval"],
            "cdf_display":[outward(final_cdf[0]),outward(final_cdf[1],True)],
            "decision":verdict,"status":query["status"],
            "lower_before_exact":query["bracket_before"]["lower_exact"],
            "upper_before_exact":query["bracket_before"]["upper_exact"],
            "lower_after_exact":bracket["lower_exact"],"upper_after_exact":bracket["upper_exact"],
            "bracket_width_after_exact":str(width),"query_terminal_leaves":final["leaf_count"],
            "query_nodes":2*final["leaf_count"]-1,"cumulative_leaves":count,
            "query_compute_seconds":query["query_compute_seconds"],
            "cumulative_compute_seconds":last_terminal,"cost_counts":final["cost_counts"]})
    assert result["final_bracket"] == bracket
    width = F(bracket["upper_exact"])-F(bracket["lower_exact"])
    assert F(result["critical_bracket_width_exact"]) == width == F(4,2**successful)
    assert result["successful_bisections"] == successful
    query_count = len(rows)
    for key in ("query_count","initialized_query_count","query_root_attempt_count","root_constructor_return_count"):
        assert result[key] == query_count
    assert result["cumulative_leaf_count"] == count == query_count+splits
    assert result["successful_atomic_split_count"] == result["atomic_split_return_count"] == splits
    assert result["failed_root_attempt_count"] == result["failed_atomic_split_count"] == 0
    assert result["valid_upper_bound_preserved"] is True
    assert result["critical_precision_met"] is (width <= F(1,100))
    assert result["compute_seconds"] >= last_terminal
    assert result["deadline_overrun_seconds"] == max(0,result["compute_seconds"]-120)
    assert result["atomic_operations_finished_after_deadline"] == overshoots and len(overshoots) <= 1
    expected_reason = "critical_precision_met" if width <= F(1,100) else (
        "successful_bisection_limit" if successful >= 9 else
        "cumulative_leaf_budget_exhausted" if count >= 65536 else "time_budget_exhausted")
    assert result["stop_reason"] == expected_reason
    if expected_reason == "time_budget_exhausted":
        assert result["compute_seconds"] >= 120
    assert costs["compute_seconds"] == result["compute_seconds"]
    assert costs["geometry_preparation_seconds"] == result["geometry_preparation_seconds"]
    assert costs["state_serializations_during_computation"] == 0
    for key in ("old_endpoint_loading_and_identity_check_seconds","geometry_preparation_seconds",
                "deferred_state_conversion_and_artifact_writes_seconds"):
        assert costs[key] >= 0
    points.append({"rank":rank,"query_id":None,"cumulative_leaves":count,
                   "compute_seconds":result["compute_seconds"],"width_exact":str(width),"source":"controller_terminal"})
    geometry = {"rank":rank,"initial_bracket":result["initial_bracket"],"final_bracket":bracket,
        "critical_bracket_width_exact":str(width),"critical_precision_met":result["critical_precision_met"],
        "valid_upper_bound_preserved":True,"successful_bisections":successful,"query_count":query_count,
        "cumulative_leaf_count":count,"node_count":counters["node_enclosure_count"],
        "stop_reason":result["stop_reason"],"compute_seconds":result["compute_seconds"],
        "deadline_overrun_seconds":result["deadline_overrun_seconds"],"costs":costs,
        "cumulative_query_cost_counts":dict(counters),
        "upper_relative_reduction_from_eight_exact":str((F(8)-F(bracket["upper_exact"]))/8)}
    assert geometry["node_count"] == 2*count-query_count
    return geometry, rows, points, [{"rank":rank,"counter":k,"count":v} for k,v in sorted(counters.items())], splits, decision_count


def check(source, report, audit_path):
    start = time.perf_counter()
    complete, protocol, summary, audit = (read(p) for p in
        (source/"complete.json",source/"protocol.json",source/"summary.json",audit_path))
    assert complete["status"] == summary["status"] == "completed"
    assert str(audit["status"]).startswith("passed") and audit["audit_unresolved_count"] == 0
    for key,name in (("source_complete_sha256","complete.json"),("summary_sha256","summary.json"),
                     ("protocol_sha256","protocol.json"),("events_sha256","events.jsonl")):
        assert audit[key] == sha(source/name)
    assert audit["output_sha256"] == complete["files"]
    bind(source,complete["files"])
    assert protocol["ranks_in_execution_order"] == [1,2] and protocol["formal_executions_per_rank"] == 1
    assert protocol["seconds_per_geometry_including_preparation"] == 120
    assert protocol["cumulative_leaf_limit_per_geometry"] == 65536
    assert protocol["initial_bracket_exact"] == ["4","8"] and protocol["maximum_successful_bisections"] == 9
    assert F(protocol["critical_width_target_exact"]) == F(1,100) and F(protocol["target_probability_exact"]) == TARGET
    assert protocol["previous_integrals_repeated"] == protocol["new_reference_integrals"] == 0
    assert summary["formal_geometry_executions"] == complete["formal_geometry_executions"] == 2
    for item in (protocol,summary,complete):
        assert all(item[key] == 0 for key in ZERO_FIELDS)
    for name,digest in protocol["source_hashes"].items():
        assert sha(source/"source_snapshot"/name) == digest
    for name,digest in protocol["previous_artifact_hashes"].items():
        assert sha(ROOT/name) == digest
    completion, provenance = read(report/"completion.json"), read(report/"provenance.json")
    assert completion["status"] == "completed"
    bind(report,completion["files"])
    assert provenance["report_generator_sha256"] == sha(ROOT/"audit/summarize_reliable_quantile_inversion.py")
    assert provenance["new_integral_evaluations"] == provenance["reference_integrals_executed"] == provenance["simulation_evaluations"] == 0
    for name,digest in provenance["source_hashes"].items():
        assert sha(ROOT/name) == digest
    required = [source/"complete.json",source/"summary.json",source/"protocol.json",audit_path]
    required += [source/f"rank{rank}/{name}.json" for rank in (1,2) for name in ("result","costs")]
    for path in required:
        assert provenance["source_hashes"][path.relative_to(ROOT).as_posix()] == sha(path)
    geometries, queries, history, work = [], [], [], []
    split_count = decisions = 0
    for rank in (1,2):
        g,q,h,w,s,d = check_geometry(source,rank)
        geometries.append(g);queries.extend(q);history.extend(h);work.extend(w)
        split_count += s; decisions += d
        saved = read(source/f"rank{rank}/result.json")
        assert summary["geometries"][rank-1] == {k:v for k,v in saved.items() if k != "query_records"}
    data = read(report/"report_data.json")
    assert data["geometries"] == geometries
    assert data["query_rows"] == queries
    assert data["critical_width_history"] == history
    assert data["work_count_rows"] == work
    assert data["simulation_evaluations"] == 0 and data["probability_display_decimal_places"] == 12
    assert data["probability_display_rounding"] == "outward: lower floor, upper ceiling"
    assert data["no_new_integrals_or_reference_evaluations"] is True
    assert "overlap" in data["work_count_scope"] and "equivalent simulation calls" in data["work_count_scope"]
    table, cost_table, query_table, work_table = [], [], [], []
    for g in geometries:
        b,c = g["final_bracket"],g["costs"]
        table.append(f"| {g['rank']} | ({exact_decimal(b['lower_exact'])}, {exact_decimal(b['upper_exact'])}] | {float(F(g['critical_bracket_width_exact'])):.9g} | {'是' if g['critical_precision_met'] else '否'} | {g['query_count']}/{g['successful_bisections']} | {g['cumulative_leaf_count']}/{g['node_count']} | {g['compute_seconds']:.6f} |")
        cost_table.append(f"| {g['rank']} | {c['old_endpoint_loading_and_identity_check_seconds']:.6f} | {c['geometry_preparation_seconds']:.6f} | {g['compute_seconds']:.6f} | {c['deferred_state_conversion_and_artifact_writes_seconds']:.6f} | {g['stop_reason']} |")
    for q in queries:
        assert F(q["cdf_display"][0]) <= F(q["cdf_interval_exact"][0]) <= F(q["cdf_interval_exact"][1]) <= F(q["cdf_display"][1])
        query_table.append(f"| {q['rank']} | {q['query_id']} | {exact_decimal(q['critical_exact'])} | [{q['cdf_display'][0]}, {q['cdf_display'][1]}] | {q['decision']} | ({exact_decimal(q['lower_after_exact'])}, {exact_decimal(q['upper_after_exact'])}] | {q['query_terminal_leaves']} | {q['cumulative_leaves']} | {q['cumulative_compute_seconds']:.6f} |")
    work_table = [f"| {w['rank']} | {w['counter']} | {w['count']} |" for w in work]
    markdown = (report/"REPORT.md").read_text(encoding="utf-8")
    actual = [line for line in markdown.splitlines() if line.startswith(("| 1 |","| 2 |"))]
    assert actual == table+query_table+cost_table+work_table
    for phrase in ("实际仿真复制次数 B_sim", "不能替代 B_sim", "一个控制变量、九候选水平",
                   "原问题为5个控制变量", "区间未定时不更新上端", "不能相加成等价调用次数",
                   "几何准备已包含在计算时间内"):
        assert phrase in markdown, phrase
    for phrase in ("不能说旧参考已直接核对这些新查询", "新增参考积分0", "原N3125实验",
                   "16/64、16/64、5/64", "内部版本、执行记录和审计语言只保留于复现档案"):
        assert phrase in markdown, phrase
    assert (report/"critical_width_work_and_time.png").read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    tracked = required+[Path(__file__),ROOT/"audit/summarize_reliable_quantile_inversion.py"]
    tracked += [report/name for name in ("REPORT.md","report_data.json","provenance.json","completion.json","critical_width_work_and_time.png")]
    return {"status":"passed_read_only_display_check","checked_at_utc":datetime.now(timezone.utc).isoformat(),
        "geometry_rows_checked":2,"query_rows_checked":len(queries),"probability_endpoints_checked":2*len(queries),
        "work_count_rows_checked":len(work),"critical_width_history_points_checked":len(history),
        "decision_records_checked":decisions,"timed_splits_checked":split_count,
        "markdown_numeric_rows_checked":len(actual),
        "cumulative_query_terminal_leaves_checked":sum(g["cumulative_leaf_count"] for g in geometries),
        "saved_query_nodes_from_summary_counts":sum(g["node_count"] for g in geometries),
        "new_integral_evaluations":0,"new_special_function_evaluations":0,
        "new_response_values_read":0,"old_performance_raw_values_read":0,
        "scope":"Independent of report writer. Controller author also wrote this display checker. Frozen tree validity belongs to the separate full numeric audit; no moment, derivative, CDF or integral recomputation here. PNG format and plot source checked; visual appearance is reviewed separately.",
        "geometries":geometries,"source_hashes":{p.relative_to(ROOT).as_posix():sha(p) for p in tracked},
        "wall_seconds":time.perf_counter()-start}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input",type=Path,default=ROOT/"outputs/reliable_quantile_inversion")
    parser.add_argument("--report",type=Path,default=ROOT/"outputs/reliable_quantile_inversion_summary")
    parser.add_argument("--audit",type=Path,default=ROOT/"reviews/reliable_quantile_inversion_output_independent_audit.json")
    parser.add_argument("--output",type=Path,default=ROOT/"reviews/reliable_quantile_inversion_report_check.json")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Refusing to overwrite a completed display check")
    result = check(args.input.resolve(),args.report.resolve(),args.audit.resolve())
    with args.output.open("x",encoding="utf-8") as handle:
        json.dump(result,handle,ensure_ascii=False,indent=2);handle.write("\n")
    print(json.dumps({"status":result["status"],"output":str(args.output)},ensure_ascii=False))


if __name__ == "__main__":
    main()
