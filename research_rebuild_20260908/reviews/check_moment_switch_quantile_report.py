"""Read-only display checks using saved endpoints, never numerical integration.

This checker is independent of the report writer.  The numerical core author
also wrote this display checker; numerical validity belongs to the separately
authored full output review.  No production module is imported here.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import time

ROOT = Path(__file__).resolve().parents[1]
ZERO_FIELDS = ("new_scalar_responses", "old_response_values_parsed", "new_statistical_fits",
               "new_recommendations", "new_performance_evaluations", "real_domain_calibrations",
               "random_generator_calls")


def read(path):
    with Path(path).open(encoding="utf-8") as handle:
        return json.load(handle)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024*1024), b""):
            digest.update(block)
    return digest.hexdigest()


def pair(values):
    assert len(values) == 2
    lower, upper = map(F, values)
    assert 0 <= lower <= upper <= 1
    return lower, upper


def decimal_outward(value, places=6, upper=False):
    scaled = F(value)*10**places
    integer = -((-scaled.numerator)//scaled.denominator) if upper else scaled.numerator//scaled.denominator
    sign = "-" if integer < 0 else ""
    integer = abs(integer)
    return f"{sign}{integer//10**places}.{integer%10**places:0{places}d}"


def bindings(directory, manifest):
    assert isinstance(manifest["files"], dict) and manifest["files"]
    for name, digest in manifest["files"].items():
        target = (directory/name).resolve()
        assert target.is_relative_to(directory.resolve())
        assert sha(target) == digest, str(target)


def branch_totals(state):
    """Only sums saved leaf widths/statuses; does not re-evaluate a leaf."""
    factor = state["fold_factor"]
    assert factor in (1, 2)
    assert len(set(state["leaf_ids"])) == len(state["leaf_ids"])
    rows = []
    for index, critical in enumerate(state["critical_values_exact"]):
        counts, original_widths, final_widths = Counter(), {}, {}
        tightened = 0
        for leaf_id in state["leaf_ids"]:
            node = state["nodes"][leaf_id]
            assert node["id"] == leaf_id and node["children"] == []
            record = node["cdf_enclosures"][index]
            assert F(record["critical_exact"]) == F(critical)
            status = record["branch_status"]
            assert status in ("verified_active", "moment_switch_corrected", "verified_zero", "unresolved_range_fallback")
            old_lo, old_hi = pair(record["integral_interval"])
            lo, hi = pair(record["final_interval"])
            assert old_lo <= lo <= hi <= old_hi
            old_width, width = factor*(old_hi-old_lo), factor*(hi-lo)
            counts[status] += 1
            original_widths[status] = original_widths.get(status, F(0))+old_width
            final_widths[status] = final_widths.get(status, F(0))+width
            tightened += width < old_width
            if status == "unresolved_range_fallback":
                assert (lo, hi) == (old_lo, old_hi) and record["taylor"] is None
        root_lo, root_hi = pair(state["inside_probability_bounds"][index])
        total = sum(final_widths.values(), F(0))
        assert total >= root_hi-root_lo
        rows.append({"critical_exact": critical, "leaf_status_counts": dict(counts),
                     "strictly_tightened_leaf_count": tightened,
                     "full_domain_final_leaf_width_sums_by_status_exact": {k: str(v) for k, v in final_widths.items()},
                     "full_domain_original_leaf_width_sums_by_status_exact": {k: str(v) for k, v in original_widths.items()},
                     "full_domain_final_leaf_width_sum_exact": str(total),
                     "full_domain_original_leaf_width_sum_exact": str(sum(original_widths.values(), F(0))),
                     "actual_tree_inside_width_exact": str(root_hi-root_lo),
                     "additional_tree_intersection_width_reduction_exact": str(total-(root_hi-root_lo))})
    return rows


def moment_totals(state):
    """Re-sum saved same-cell bounds, without recomputing moments or integrals."""
    factor = state["fold_factor"]
    rows = []
    for index, critical in enumerate(state["critical_values_exact"]):
        sums = {name: F(0) for name in ("previous", "final", "old_remainder", "moment_remainder", "penalty")}
        improved = remainder_improved = 0
        for leaf_id in state["leaf_ids"]:
            record = state["nodes"][leaf_id]["cdf_enclosures"][index]
            stages = record["stage_intervals"]
            assert set(stages) == {"range", "previous_second_order", "moment_without_switch", "switch_corrected", "final"}
            assert stages["range"] == record["integral_interval"]
            assert stages["previous_second_order"] == record["same_cell_previous_interval"]
            assert stages["final"] == record["final_interval"]
            previous = pair(record["same_cell_previous_interval"])
            final = pair(record["final_interval"])
            assert previous[0] <= final[0] <= final[1] <= previous[1]
            before, after = previous[1]-previous[0], final[1]-final[0]
            sums["previous"] += factor*before
            sums["final"] += factor*after
            improved += after < before
            detail = record["moment_switch"]
            if detail is None:
                assert record["branch_status"] == "verified_zero"
                assert stages["moment_without_switch"] is stages["switch_corrected"] is None
                continue
            old, new, penalty = (F(detail[name]) for name in
                ("old_remainder_upper_exact", "moment_remainder_upper_exact", "switch_penalty_upper_exact"))
            assert 0 <= new <= old and penalty >= 0
            # The uncorrected anchor integral is deliberately NOT compared as
            # a target lower bound. It may be invalid for that purpose.
            assert stages["moment_without_switch"] is not None
            corrected = pair(stages["switch_corrected"])
            assert final == (max(previous[0], corrected[0]), min(previous[1], corrected[1]))
            if detail["anchor_activity_proven"]:
                assert penalty == 0
            sums["old_remainder"] += factor*old
            sums["moment_remainder"] += factor*new
            sums["penalty"] += factor*penalty
            remainder_improved += new < old
        rows.append({"critical_exact": critical,
            "full_domain_previous_leaf_width_sum_exact": str(sums["previous"]),
            "full_domain_final_leaf_width_sum_exact": str(sums["final"]),
            "full_domain_same_cell_width_reduction_exact": str(sums["previous"]-sums["final"]),
            "strictly_improved_same_cell_leaf_count": improved,
            "strictly_improved_remainder_leaf_count": remainder_improved,
            "full_domain_old_remainder_upper_sum_exact": str(sums["old_remainder"]),
            "full_domain_moment_remainder_upper_sum_exact": str(sums["moment_remainder"]),
            "full_domain_switch_penalty_upper_sum_exact": str(sums["penalty"])})
    return rows


def validate_run(directory, rank, *, moment_switch):
    run = read(directory/"result.json")
    costs = read(directory/"costs.json")
    baseline = read(directory/"baseline.json")
    bindings(directory, read(directory/"complete.json"))
    assert run["status"] == "completed" and run["rank"] == rank
    assert run["design_count"] == run["sample_count"] == 9
    assert run["residual_degrees_of_freedom"] == 9-rank
    assert all(run[field] == 0 for field in ZERO_FIELDS)
    criticals = list(map(F, run["critical_values_exact"]))
    assert len(criticals) == 5 and criticals[:4] == [F(0), F(2), F(4), F(8)]
    assert criticals == list(map(F, baseline["critical_values_exact"]))
    assert criticals[-1] == F(baseline["c0_exact"])
    final = run["final_summary"]
    assert final["step_count"] == len(run["timed_split_trace"])
    assert final["leaf_count"] == final["step_count"]+1 <= 65536
    inside = list(map(pair, final["inside_probability_bounds"]))
    total = list(map(pair, final["probability_bounds"]))
    tail = F(final["tail_mass_upper_exact"])
    assert len(inside) == len(total) == 5 and 0 <= tail <= F(1, 10**6)
    assert total == [(lo, min(F(1), hi+tail)) for lo, hi in inside]
    width = max(hi-lo for lo, hi in inside)
    assert width == F(final["maximum_inside_width_exact"])
    assert final["target_precision_met"] is (width <= F(1, 10**4))
    stop = "precision_target_met" if width <= F(1, 10**4) else (
        "leaf_budget_exhausted" if final["leaf_count"] >= 65536 else "time_budget_exhausted")
    assert run["stop_reason"] == stop
    if stop == "time_budget_exhausted":
        assert run["compute_seconds"] >= 120
    assert run["shared_seconds_limit"] == 120 and run["live_leaf_limit"] == 65536
    assert run["deadline_overrun_seconds"] == max(0, run["compute_seconds"]-120)
    assert costs["compute_seconds"] == run["compute_seconds"]
    assert costs["geometry_baseline_and_partition_initialization_seconds"] == run["geometry_baseline_and_partition_initialization_seconds"]
    assert costs["state_conversion_and_four_artifact_writes_seconds"] >= 0
    history = [[run["geometry_baseline_and_partition_initialization_seconds"],
                float(F(run["initial_summary"]["maximum_inside_width_exact"]))]]
    previous = list(map(pair, run["initial_summary"]["inside_probability_bounds"]))
    for index, step in enumerate(run["timed_split_trace"], 1):
        assert step["before_seconds"] < 120 and step["after_seconds"] >= step["before_seconds"]
        now = list(map(pair, step["inside_probability_bounds_after"]))
        assert all(a <= c <= d <= b for (a, b), (c, d) in zip(previous, now))
        assert step["leaf_count_after"] == index+1
        assert F(step["maximum_inside_width_exact_after"]) == max(b-a for a, b in now)
        history.append([step["after_seconds"], float(F(step["maximum_inside_width_exact_after"]))])
        previous = now
    assert previous == inside
    # Both methods use the same folded-tree representation.
    state = read(directory/"partition.json")
    factor = 1 if rank == 1 else 2
    assert state["fold_factor"] == run["fold_factor"] == factor
    assert run["represented_original_domain_regions"] == factor*final["leaf_count"]
    root_pairs = list(map(pair, state["nodes"][0]["effective_bounds"]))
    assert inside == [(factor*lo, factor*hi) for lo, hi in root_pairs]
    assert F(state["tail_mass_upper_exact"]) == 1-factor*F(state["nodes"][0]["mass_interval"][0])
    assert branch_totals(state) == run["branch_diagnostics"]["rows"]
    assert costs["serialization_includes_final_leaf_diagnostics"] is True
    assert run["branch_diagnostics"]["new_integral_evaluations"] == 0
    if moment_switch:
        assert moment_totals(state) == run["moment_switch_diagnostics"]["rows"]
        assert run["moment_switch_diagnostics"]["fold_factor"] == factor
        assert run["moment_switch_diagnostics"]["new_integral_evaluations"] == 0
        assert "do not decompose the final root width" in run["moment_switch_diagnostics"]["scope"]
    return {"run": run, "baseline": baseline, "costs": costs, "history": history,
            "inside": inside, "total": total, "criticals": criticals}


def check(source, previous, report, audit_path):
    started = time.perf_counter()
    for directory in (source, previous):
        complete = read(directory/"complete.json")
        summary = read(directory/"summary.json")
        protocol = read(directory/"protocol.json")
        assert complete["status"] == summary["status"] == "completed"
        assert complete["formal_geometry_executions"] == summary["formal_geometry_executions"] == 2
        assert protocol["ranks_in_execution_order"] == [1, 2]
        assert protocol["formal_executions_per_rank"] == 1
        assert protocol["five_c_values_share_partition_and_geometry_seconds_limit"] is True
        assert protocol["seconds_per_geometry_including_preparation"] == 120
        assert protocol["max_live_leaves_per_geometry"] == 65536
        for record in (complete, summary, protocol):
            assert all(type(record[field]) is int and record[field] == 0 for field in ZERO_FIELDS)
        bindings(directory, complete)
        # Historical code is authenticated against its historical snapshot;
        # current source need not impersonate an earlier computation.
        for name, digest in protocol["source_hashes"].items():
            assert sha(directory/"source_snapshot"/name) == digest
    audit = read(audit_path)
    assert str(audit["status"]).startswith("passed")
    assert audit["source_complete_sha256"] == sha(source/"complete.json")
    assert audit["summary_sha256"] == sha(source/"summary.json")
    assert audit["protocol_sha256"] == sha(source/"protocol.json")
    assert audit["events_sha256"] == sha(source/"events.jsonl")
    assert audit["output_sha256"] == read(source/"complete.json")["files"]

    completion = read(report/"completion.json")
    assert completion["status"] == "complete_read_only_presentation"
    bindings(report, completion)
    provenance = read(report/"provenance.json")
    assert provenance["status"] == "complete_read_only_presentation"
    assert provenance["new_integral_evaluations"] == provenance["new_scalar_responses"] == 0
    assert provenance["report_generator_sha256"] == sha(ROOT/"audit/summarize_moment_switch_quantile.py")
    assert provenance["independent_audit_sha256"] == sha(audit_path)
    for name, digest in provenance["source_hashes"].items():
        target = (ROOT/name).resolve()
        assert target.is_relative_to(ROOT) and sha(target) == digest
    required_inputs = [source/"summary.json", source/"protocol.json", source/"complete.json",
                       previous/"summary.json"]
    required_inputs += [directory/f"rank{rank}/result.json" for rank in (1, 2) for directory in (source, previous)]
    required_inputs += [source/f"rank{rank}/costs.json" for rank in (1, 2)]
    for path in required_inputs:
        assert provenance["source_hashes"][path.relative_to(ROOT).as_posix()] == sha(path)

    comparison, plots = read(report/"comparison.json"), read(report/"plot_data.json")
    assert comparison["status"] == "completed_read_only_comparison"
    assert comparison["new_integral_evaluations"] == comparison["new_scalar_responses"] == 0
    assert len(comparison["rows"]) == 10 and len(comparison["geometries"]) == len(plots) == 2
    assert [plot["rank"] for plot in plots] == [1, 2]
    probability_table, cost_table, diagnostic_table, moment_table = [], [], [], []
    condition_checks, cost_checks, leaf_entries_checked, history_points = [], [], 0, 0
    for rank in (1, 2):
        old = validate_run(previous/f"rank{rank}", rank, moment_switch=False)
        new = validate_run(source/f"rank{rank}", rank, moment_switch=True)
        assert old["criticals"] == new["criticals"]
        for directory, saved in ((previous, old), (source, new)):
            expected = {key: value for key, value in saved["run"].items()
                        if key not in ("timed_split_trace", "initial_summary")}
            assert read(directory/"summary.json")["geometries"][rank-1] == expected
        previous_run, current_run = old["run"], new["run"]
        before, after = previous_run["final_summary"], current_run["final_summary"]
        expected_geometry = {
            "rank": rank, "old_compute_seconds": previous_run["compute_seconds"],
            "new_compute_seconds": current_run["compute_seconds"],
            "old_leaf_count": before["leaf_count"], "new_leaf_count": after["leaf_count"],
            "new_represented_original_domain_regions": rank*after["leaf_count"],
            "old_stop_reason": previous_run["stop_reason"], "new_stop_reason": current_run["stop_reason"],
            "old_maximum_inside_width_exact": before["maximum_inside_width_exact"],
            "new_maximum_inside_width_exact": after["maximum_inside_width_exact"],
            "new_deadline_overrun_seconds": current_run["deadline_overrun_seconds"],
            "new_preparation_seconds": current_run["geometry_baseline_and_partition_initialization_seconds"],
            "new_serialization_seconds": new["costs"]["state_conversion_and_four_artifact_writes_seconds"],
            "new_cost_counts": after["cost_counts"],
            "observed_time_ratio_when_both_attained_target": previous_run["compute_seconds"]/current_run["compute_seconds"]
                if previous_run["stop_reason"] == current_run["stop_reason"] == "precision_target_met" else None,
        }
        assert comparison["geometries"][rank-1] == expected_geometry
        cost_checks.append(expected_geometry)
        cost_table.append(
            f"| {rank} | {previous_run['compute_seconds']:.6f}/{current_run['compute_seconds']:.6f} | "
            f"{before['leaf_count']}/{after['leaf_count']} | {rank*after['leaf_count']} | "
            f"{current_run['deadline_overrun_seconds']:.6f} | {current_run['stop_reason']} |")
        plot = plots[rank-1]
        assert plot["old_width_history"] == old["history"]
        assert plot["new_width_history"] == new["history"]
        history_points += len(old["history"])+len(new["history"])
        assert len(plot["cdf_points"]) == 5
        for index, critical in enumerate(new["criticals"]):
            row = comparison["rows"][(rank-1)*5+index]
            label = "c0" if index == 4 else str(critical)
            old_bounds, new_bounds = old["total"][index], new["total"][index]
            old_width = old["inside"][index][1]-old["inside"][index][0]
            new_width = new["inside"][index][1]-new["inside"][index][0]
            ratio = old_width/new_width if new_width else None
            verdict = "at_least_0.95" if new_bounds[0] >= F(19, 20) else (
                "below_0.95" if new_bounds[1] < F(19, 20) else "unresolved_at_0.95")
            assert row["rank"] == rank and row["label"] == label and F(row["c_exact"]) == critical
            assert pair(row["old_cdf_bounds_exact"]) == old_bounds
            assert pair(row["new_cdf_bounds_exact"]) == new_bounds
            assert F(row["old_inside_width_exact"]) == old_width
            assert F(row["new_inside_width_exact"]) == new_width
            assert F(row["old_total_width_exact"]) == old_bounds[1]-old_bounds[0]
            assert F(row["new_total_width_exact"]) == new_bounds[1]-new_bounds[0]
            assert (F(row["inside_width_ratio_exact"]) if row["inside_width_ratio_exact"] is not None else None) == ratio
            assert row["ratio_scope"] == "old internal width divided by new internal width at their actual final partitions"
            for method, values in (("old", old_bounds), ("new", new_bounds)):
                assert row[method+"_lower_display"] == decimal_outward(values[0])
                assert row[method+"_upper_display"] == decimal_outward(values[1], upper=True)
                assert F(row[method+"_lower_display"]) <= values[0] <= values[1] <= F(row[method+"_upper_display"])
            assert row["new_cdf_verdict"] == verdict
            assert row["new_intersects_old"] is True
            assert max(old_bounds[0], new_bounds[0]) <= min(old_bounds[1], new_bounds[1])
            assert row["new_leaf_diagnostic"] == current_run["branch_diagnostics"]["rows"][index]
            assert row["moment_switch_diagnostic"] == current_run["moment_switch_diagnostics"]["rows"][index]
            assert plot["cdf_points"][index] == {"label": label,
                "old": [float(x) for x in old_bounds], "new": [float(x) for x in new_bounds]}

            scaled = critical*10**12
            assert scaled.denominator == 1
            c_label = label if index != 4 else "c0="+decimal_outward(critical, 12)
            verdict_label = {"at_least_0.95": "已证≥0.95", "below_0.95": "已证<0.95",
                             "unresolved_at_0.95": "数值未定"}[verdict]
            ratio_label = f"{float(ratio):.6g}" if ratio is not None else "NA"
            probability_table.append(
                f"| {rank} | {c_label} | [{decimal_outward(old_bounds[0])}, {decimal_outward(old_bounds[1], upper=True)}] | "
                f"[{decimal_outward(new_bounds[0])}, {decimal_outward(new_bounds[1], upper=True)}] | "
                f"{float(old_width):.8g} | {float(new_width):.8g} | {ratio_label} | {verdict_label} |")
            diagnostic = row["new_leaf_diagnostic"]
            statuses = diagnostic["leaf_status_counts"]
            assert sum(statuses.values()) == after["leaf_count"]
            counts_text = "/".join(str(statuses.get(key, 0)) for key in
                ("verified_active", "moment_switch_corrected", "verified_zero", "unresolved_range_fallback"))
            fallback = F(diagnostic["full_domain_final_leaf_width_sums_by_status_exact"].get("unresolved_range_fallback", "0"))
            switching = F(diagnostic["full_domain_final_leaf_width_sums_by_status_exact"].get("moment_switch_corrected", "0"))
            final_sum = F(diagnostic["full_domain_final_leaf_width_sum_exact"])
            diagnostic_table.append(f"| {rank} | {label} | {counts_text} | {diagnostic['strictly_tightened_leaf_count']} | "
                                    f"{float(final_sum):.8g} | {float(switching):.8g}/{float(fallback):.8g} |")
            moment = row["moment_switch_diagnostic"]
            moment_table.append(
                f"| {rank} | {label} | {float(F(moment['full_domain_previous_leaf_width_sum_exact'])):.8g} | "
                f"{float(F(moment['full_domain_final_leaf_width_sum_exact'])):.8g} | "
                f"{float(F(moment['full_domain_same_cell_width_reduction_exact'])):.8g} | "
                f"{float(F(moment['full_domain_old_remainder_upper_sum_exact'])):.8g}/"
                f"{float(F(moment['full_domain_moment_remainder_upper_sum_exact'])):.8g} | "
                f"{float(F(moment['full_domain_switch_penalty_upper_sum_exact'])):.8g} |")
            leaf_entries_checked += sum(statuses.values())
            condition_checks.append({"rank": rank, "label": label, "c_exact": str(critical),
                "old_bounds_exact": [str(x) for x in old_bounds], "new_bounds_exact": [str(x) for x in new_bounds],
                "old_inside_width_exact": str(old_width), "new_inside_width_exact": str(new_width),
                "old_divided_by_new_inside_width_exact": str(ratio) if ratio is not None else None,
                "new_cdf_verdict": verdict, "leaf_status_counts": statuses,
                "saved_leaf_width_sum_exact": str(final_sum), "saved_fallback_leaf_width_sum_exact": str(fallback),
                "saved_switch_corrected_leaf_width_sum_exact": str(switching),
                "moment_switch_diagnostic": moment})

    markdown = (report/"REPORT.md").read_text(encoding="utf-8")
    actual_tables = [line for line in markdown.splitlines() if line.startswith(("| 1 |", "| 2 |"))]
    assert actual_tables == probability_table+cost_table+diagnostic_table+moment_table
    assert len(actual_tables) == 32
    for phrase in ("一个t控制变量", "九个水平", "五个固定c共用120秒", "65536", "尾目标1e-6",
                   "宽度和比值为近似展示", "尾仅加入上端一次", "未证活动的盒始终保留",
                   "旧例未达精度时不把其截止时间当成达标时间", "序列化及最终叶诊断成本另外保存",
                   "不是严格误差界", "另三项仍保留为参考未完成", "全部不利结果与未达目标项均保留",
                   "旧法为活动分支二阶界", "同盒比较只在新方法最终分割上", "未重新执行旧积分",
                   "旧方法并未实际采用该锚定展开", "不是最终根宽的精确分解",
                   "锚定积分未扣切换惩罚时不能作为目标下界"):
        assert phrase in markdown, phrase
    references = read(ROOT/"reviews/directional_quantile_reference_integrals.json")
    assert len(references["rows"]) == 10
    completed_references = sum(row["status"] == "both_fixed_orders_completed" for row in references["rows"])
    assert completed_references == 7
    assert provenance["source_hashes"]["reviews/directional_quantile_reference_integrals.json"] == sha(ROOT/"reviews/directional_quantile_reference_integrals.json")
    assert "seven completed" in comparison["fixed_reference_scope"]
    assert "three unfinished" in comparison["fixed_reference_scope"]
    assert "no new reference integration" in comparison["fixed_reference_scope"]
    assert (report/"precision_comparison.png").read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    svg = (report/"precision_comparison.svg").read_text(encoding="utf-8")
    assert "<svg" in svg and "Largest internal CDF enclosure width" in svg
    assert "Simultaneous coverage probability" in svg
    for forbidden in ("pipeline", "certificate", "version gate", "audit"):
        assert forbidden not in svg.lower()

    tracked = [source/"complete.json", source/"summary.json", source/"protocol.json", previous/"complete.json",
               previous/"summary.json", audit_path, ROOT/"audit/summarize_moment_switch_quantile.py", Path(__file__)]
    tracked += [report/name for name in ("comparison.json", "plot_data.json", "REPORT.md", "provenance.json", "completion.json")]
    tracked += [directory/f"rank{rank}/{name}.json" for directory in (previous, source)
                for rank in (1, 2) for name in ("result", "costs", "baseline")]
    return {"status": "passed_read_only_display_check", "checked_at_utc": datetime.now(timezone.utc).isoformat(),
            "probability_comparison_rows_checked": 10, "probability_endpoints_checked": 40,
            "geometry_cost_rows_checked": 2, "diagnostic_rows_checked": 20, "markdown_numeric_rows_checked": 32,
            "same_cell_moment_switch_rows_checked": 10,
            "saved_new_final_leaf_condition_entries_summed": leaf_entries_checked,
            "saved_old_and_new_history_points_checked": history_points,
            "old_reference_conditions_retained_completed": 7, "old_reference_conditions_retained_unfinished": 3,
            "new_integral_evaluations": 0, "new_special_function_evaluations": 0,
            "new_response_values_read": 0, "old_performance_raw_values_read": 0,
            "scope": "Independent of presentation writer only. Core author also authored this display checker. Numerical reliability is covered by the separately authored full output audit; saved interval endpoints and branch widths are not re-evaluated here.",
            "conditions": condition_checks, "costs": cost_checks,
            "source_hashes": {path.relative_to(ROOT).as_posix(): sha(path) for path in tracked},
            "wall_seconds": time.perf_counter()-started}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=ROOT/"outputs/moment_switch_quantile_feasibility")
    parser.add_argument("--previous", type=Path, default=ROOT/"outputs/second_order_quantile_feasibility")
    parser.add_argument("--report", type=Path, default=ROOT/"outputs/moment_switch_quantile_summary")
    parser.add_argument("--audit", type=Path, default=ROOT/"reviews/moment_switch_quantile_output_independent_audit.json")
    parser.add_argument("--output", type=Path, default=ROOT/"reviews/moment_switch_quantile_report_check.json")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Refusing to overwrite an existing report check")
    result = check(args.input.resolve(), args.previous.resolve(), args.report.resolve(), args.audit.resolve())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps({"status": result["status"], "output": str(args.output)}))


if __name__ == "__main__":
    main()
