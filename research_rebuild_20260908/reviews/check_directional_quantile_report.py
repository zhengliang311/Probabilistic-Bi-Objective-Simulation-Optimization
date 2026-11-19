"""Independently check saved ten-row presentation; never integrate or infer.

Only Python's standard library is used.  Figure coordinates are checked against
saved exact endpoints, not claimed to be an additional outward numerical proof.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import time

ROOT = Path(__file__).resolve().parents[1]
ZERO_FIELDS = (
    "new_scalar_responses", "old_response_values_parsed", "new_statistical_fits",
    "new_recommendations", "new_performance_evaluations",
    "real_domain_calibrations", "random_generator_calls",
)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read(path):
    with Path(path).open(encoding="utf-8") as handle:
        return json.load(handle)


def probability(pair):
    assert len(pair) == 2
    lo, hi = map(F, pair)
    assert 0 <= lo <= hi <= 1
    return lo, hi


def floor_decimal(value, places=6):
    q = F(value) * 10 ** places
    n = q.numerator // q.denominator
    return f"{n // 10 ** places}.{n % 10 ** places:0{places}d}"


def ceil_decimal(value, places=6):
    q = F(value) * 10 ** places
    n = (q.numerator + q.denominator - 1) // q.denominator
    return f"{n // 10 ** places}.{n % 10 ** places:0{places}d}"


def exact_grid_decimal(value, places):
    q = F(value) * 10 ** places
    assert q.denominator == 1 and q >= 0
    return f"{q.numerator // 10 ** places}.{q.numerator % 10 ** places:0{places}d}"


def check_bindings(directory, record):
    assert isinstance(record["files"], dict) and record["files"]
    for name, expected in record["files"].items():
        path = (directory / name).resolve()
        assert path.is_relative_to(directory.resolve())
        assert sha(path) == expected, str(path)


def check(source, report):
    started = time.perf_counter()
    source, report = source.resolve(), report.resolve()
    summary = read(source / "summary.json")
    protocol = read(source / "protocol.json")
    complete = read(source / "complete.json")
    assert summary["status"] == complete["status"] == "completed"
    assert summary["formal_geometry_executions"] == complete["formal_geometry_executions"] == 2
    assert protocol["ranks_in_execution_order"] == [1, 2]
    assert protocol["formal_executions_per_rank"] == 1
    assert protocol["five_c_values_share_partition_and_geometry_seconds_limit"] is True
    assert protocol["seconds_per_geometry_including_preparation"] == 120
    assert protocol["max_live_leaves_per_geometry"] == 65536
    assert protocol["fixed_c_prefix_exact"] == ["0", "2", "4", "8"]
    assert F(protocol["radius_exact"]) == 6
    assert F(protocol["inside_width_target_exact"]) == F(1, 10000)
    assert F(protocol["tail_target_exact"]) == F(1, 1000000)
    for item in (summary, protocol):
        assert all(type(item[f]) is int and item[f] == 0 for f in ZERO_FIELDS)
    check_bindings(source, complete)
    for name, expected in protocol["source_hashes"].items():
        assert sha(source / "source_snapshot" / name) == expected
        assert sha(ROOT / name) == expected

    audit_path = ROOT / "reviews/directional_quantile_output_independent_audit.json"
    audit = read(audit_path)
    assert str(audit["status"]).startswith("passed")
    presentation = read(report / "completion.json")
    assert presentation["status"] == "complete_read_only_presentation"
    check_bindings(report, presentation)
    provenance = read(report / "provenance.json")
    assert provenance["status"] == "complete_read_only_presentation"
    assert provenance["new_integral_evaluations"] == provenance["new_scalar_responses"] == 0
    assert provenance["independent_audit_sha256"] == sha(audit_path)
    assert provenance["report_generator_sha256"] == sha(ROOT / "audit/summarize_directional_quantile.py")
    for name, expected in provenance["source_hashes"].items():
        assert sha(ROOT / name) == expected

    records = read(report / "probabilities.json")
    plots = read(report / "plot_data.json")
    assert len(records) == 10 and len(plots) == 2
    assert [p["rank"] for p in plots] == [1, 2]
    expected_table, expected_cost_table = [], []
    condition_rows = []
    cost_rows = []
    checked_curve_points = 0
    for rank in (1, 2):
        directory = source / f"rank{rank}"
        run = read(directory / "result.json")
        baseline = read(directory / "baseline.json")
        costs = read(directory / "costs.json")
        check_bindings(directory, read(directory / "complete.json"))
        assert run["status"] == "completed"
        assert run["rank"] == rank and run["design_count"] == run["sample_count"] == 9
        assert run["residual_degrees_of_freedom"] == 9 - rank
        assert all(type(run[f]) is int and run[f] == 0 for f in ZERO_FIELDS)
        expected_summary_run = {k: v for k, v in run.items()
                                if k not in ("timed_split_trace", "initial_summary")}
        assert summary["geometries"][rank - 1] == expected_summary_run
        criticals = list(map(F, run["critical_values_exact"]))
        assert len(criticals) == 5 and criticals[:4] == list(map(F, [0, 2, 4, 8]))
        assert criticals == list(map(F, baseline["critical_values_exact"]))
        assert criticals[-1] == F(baseline["c0_exact"])
        assert F(baseline["analytic_coverage_lower_exact"]) == F(1521, 1600)
        q = F(baseline["c0_interval"][1]) * 10 ** 12
        assert criticals[-1] == F((q.numerator + q.denominator - 1) // q.denominator, 10 ** 12)

        final, initial = run["final_summary"], run["initial_summary"]
        inside = [probability(v) for v in final["inside_probability_bounds"]]
        total = [probability(v) for v in final["probability_bounds"]]
        assert len(inside) == len(total) == 5
        tail = F(final["tail_mass_upper_exact"])
        assert 0 <= tail <= F(1, 1000000)
        widths = [hi - lo for lo, hi in inside]
        assert F(final["maximum_inside_width_exact"]) == max(widths)
        assert final["step_count"] == len(run["timed_split_trace"])
        assert final["leaf_count"] == final["step_count"] + 1
        assert 1 <= final["leaf_count"] <= 65536
        precision = max(widths) <= F(1, 10000) and tail <= F(1, 1000000)
        assert final["target_precision_met"] is precision
        expected_stop = ("precision_target_met" if precision else
                         "leaf_budget_exhausted" if final["leaf_count"] >= 65536 else
                         "time_budget_exhausted" if run["compute_seconds"] >= 120 else None)
        assert expected_stop is not None and run["stop_reason"] == expected_stop
        assert run["shared_seconds_limit"] == 120 and run["live_leaf_limit"] == 65536
        assert run["deadline_overrun_seconds"] == max(0.0, run["compute_seconds"] - 120.0)
        assert costs["compute_seconds"] == run["compute_seconds"]
        assert costs["geometry_baseline_and_partition_initialization_seconds"] == \
            run["geometry_baseline_and_partition_initialization_seconds"]
        assert costs["state_conversion_and_four_artifact_writes_seconds"] >= 0

        expected_history = [[run["geometry_baseline_and_partition_initialization_seconds"],
                             float(F(initial["maximum_inside_width_exact"]))]]
        previous_time = expected_history[0][0]
        previous_bounds = [probability(v) for v in initial["inside_probability_bounds"]]
        atomic_overruns = 0
        for index, step in enumerate(run["timed_split_trace"], 1):
            assert previous_time <= step["before_seconds"] < 120
            assert step["before_seconds"] <= step["after_seconds"] <= run["compute_seconds"]
            assert step["leaf_count_after"] == index + 1
            assert step["atomic_step_seconds"] == step["after_seconds"] - step["before_seconds"]
            now = [probability(v) for v in step["inside_probability_bounds_after"]]
            assert len(now) == 5
            assert all(pl <= nl <= nh <= ph for (pl, ph), (nl, nh) in zip(previous_bounds, now))
            assert F(step["maximum_inside_width_exact_after"]) == max(hi-lo for lo, hi in now)
            expected_history.append([step["after_seconds"], float(F(step["maximum_inside_width_exact_after"]))])
            atomic_overruns += int(step["before_seconds"] < 120 <= step["after_seconds"])
            previous_time, previous_bounds = step["after_seconds"], now
        assert atomic_overruns <= 1
        assert run["splits_started_before_deadline_and_finished_after"] == atomic_overruns
        assert previous_bounds == inside
        plot = plots[rank - 1]
        assert plot["width_history"] == expected_history
        assert len(plot["cdf_points"]) == 5
        checked_curve_points += len(expected_history)

        for index, (c, inside_pair, full_pair) in enumerate(zip(criticals, inside, total)):
            row = records[(rank - 1) * 5 + index]
            label = "c0" if index == 4 else str(c)
            lo, hi = full_pair
            assert full_pair == (inside_pair[0], min(F(1), inside_pair[1] + tail))
            assert row["rank"] == rank and row["residual_degrees"] == 9 - rank
            assert row["label"] == label and F(row["c_exact"]) == c
            assert probability(row["cdf_bounds_exact"]) == full_pair
            assert F(row["inside_width_exact"]) == inside_pair[1] - inside_pair[0]
            assert F(row["total_width_exact"]) == hi - lo
            assert row["cdf_lower_display"] == floor_decimal(lo)
            assert row["cdf_upper_display"] == ceil_decimal(hi)
            assert F(row["cdf_lower_display"]) <= lo <= hi <= F(row["cdf_upper_display"])
            confirmed = lo >= F(19, 20)
            excluded = hi < F(19, 20)
            unresolved = not (confirmed or excluded)
            assert row["integral_confirms_at_least_95_percent"] is confirmed
            assert row["integral_confirms_below_95_percent"] is excluded
            assert row["coverage_threshold_numerically_unresolved"] is unresolved
            assert sum((confirmed, excluded, unresolved)) == 1
            expected_anchor = "1521/1600" if index == 4 else None
            assert row["analytic_coverage_lower_exact"] == expected_anchor
            if index == 4 and precision:
                assert confirmed
            point = plot["cdf_points"][index]
            assert point == {"label": label, "c": float(c), "lo": float(lo), "hi": float(hi)}
            printed_c = "c0=" + exact_grid_decimal(c, 12) if index == 4 else label
            verdict = "是" if confirmed else "否，已证低于.95" if excluded else "数值未定"
            expected_table.append(
                f"| {rank} | {printed_c} | [{floor_decimal(lo)}, {ceil_decimal(hi)}] | "
                f"{float(inside_pair[1]-inside_pair[0]):.8g} | {float(hi-lo):.8g} | {verdict} |")
            condition_rows.append({"rank": rank, "index": index, "c_exact": str(c),
                                   "lower_exact": str(lo), "upper_exact": str(hi),
                                   "inside_width_exact": str(widths[index]),
                                   "total_width_exact": str(hi-lo),
                                   "certified_by_integral": confirmed, "below_by_integral": excluded,
                                   "unresolved_by_integral": unresolved})
        expected_cost_table.append(
            f"| {rank} | {final['leaf_count']}/{final['step_count']} | {run['compute_seconds']:.6f} | "
            f"{run['geometry_baseline_and_partition_initialization_seconds']:.6f} | "
            f"{run['deadline_overrun_seconds']:.6f} | {float(max(widths)):.8g} | {run['stop_reason']} |")
        cost_rows.append({"rank": rank, "compute_seconds": run["compute_seconds"],
                          "preparation_seconds": run["geometry_baseline_and_partition_initialization_seconds"],
                          "serialization_seconds": costs["state_conversion_and_four_artifact_writes_seconds"],
                          "leaf_count": final["leaf_count"], "step_count": final["step_count"],
                          "stop_reason": run["stop_reason"], "deadline_overrun_seconds": run["deadline_overrun_seconds"]})

    report_text = (report / "REPORT.md").read_text(encoding="utf-8")
    actual_numeric_rows = [line for line in report_text.splitlines()
                           if line.startswith("| 1 |") or line.startswith("| 2 |")]
    assert actual_numeric_rows == expected_table + expected_cost_table
    # A leading zero is optional in an explicitly decimal probability.
    assert ("0.950625" in report_text or "=.950625" in report_text)
    assert "不是严格误差上界" in report_text
    assert "不保证非空或高质量推荐" in report_text and "3125" in report_text
    assert (report / "coverage_and_precision.png").stat().st_size > 0
    assert (report / "coverage_and_precision.svg").stat().st_size > 0
    hashes = {
        str(path.relative_to(ROOT)).replace("\\", "/"): sha(path)
        for path in [source/"summary.json", source/"protocol.json", source/"complete.json",
                     report/"probabilities.json", report/"plot_data.json", report/"REPORT.md",
                     report/"provenance.json", report/"completion.json",
                     report/"coverage_and_precision.png", report/"coverage_and_precision.svg", audit_path]
    }
    return {"status": "passed", "checked_at_utc": datetime.now(timezone.utc).isoformat(),
            "probability_rows": 10, "outward_display_endpoints": 20,
            "cdf_plot_points": 10, "width_curve_points": checked_curve_points,
            "width_columns_checked": ["inside width", "total width", "maximum internal width"],
            "numeric_report_rows": 12, "geometries": 2, "condition_checks": condition_rows,
            "cost_checks": cost_rows, "source_hashes": hashes,
            "checker_sha256": sha(Path(__file__)), "elapsed_seconds": time.perf_counter()-started,
            "new_integrals": 0, "new_cdf_evaluations": 0, "new_critical_values": 0,
            "raw_response_values_parsed": 0, "new_scalar_responses": 0,
            "scope": "Independent standard-library checks of saved exact values, classifications, outward decimal endpoints, displayed approximate widths and plot-source coordinates; no repeated probability integration or visual pixel inspection."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT/"outputs/directional_quantile_feasibility")
    parser.add_argument("--report", type=Path, default=ROOT/"outputs/directional_quantile_summary")
    parser.add_argument("--output", type=Path, default=ROOT/"reviews/directional_quantile_report_check.json")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    try:
        result = check(args.source, args.report)
    except BaseException as exc:
        failed = args.output.with_name(args.output.stem + "_failed.json")
        with failed.open("x", encoding="utf-8") as handle:
            json.dump({"status": "failed_preserved", "exception": repr(exc),
                       "checker_sha256": sha(Path(__file__)), "new_integrals": 0,
                       "new_scalar_responses": 0}, handle, ensure_ascii=False, indent=2)
        raise
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps({"status": result["status"], "probability_rows": result["probability_rows"],
                      "elapsed_seconds": result["elapsed_seconds"], "output": str(args.output)},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
