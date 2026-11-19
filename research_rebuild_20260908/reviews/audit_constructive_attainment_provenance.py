"""Independent provenance/structure audit, without production math imports.

This verifies inputs, identities, directed arithmetic aggregation, and the
recorded adaptive partition. A separate mathematical review checks the
underlying probability/derivative enclosures.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import heapq
import json
from pathlib import Path


WORLDS = ((F(-1, 20), F(3, 5)), (F(-1, 20), F(7, 5)),
          (F(1, 5), F(3, 5)), (F(1, 5), F(7, 5)))
BUDGETS = (12, 24, 32)
RHOS = (F(1, 2), F(4, 5), F(9, 10), F(1))
Z_PLUS = F(1281551565545, 10**12)
CRITICALS = {11: (F(22009851601, 10**10), F(38157482522, 10**10)),
             23: (F(20686576105, 10**10), F(116885519224, 10**10)),
             31: (F(20395134464, 10**10), F(175387385814, 10**10))}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pair(value, *, probability=False):
    assert isinstance(value, list) and len(value) == 2
    lower, upper = map(F, value)
    assert lower <= upper
    if probability:
        assert 0 <= lower <= upper <= 1
    return lower, upper


def public_problem():
    means, scales, objectives = [], [], []
    for i in range(8):
        for j in range(4):
            u, r = F(i, 7), F(j, 3)
            means.append(-F(31, 50)-F(13, 100)*r+F(3, 50)*u)
            scales.append(F(53, 100)-F(9, 50)*u-F(2, 25)*r)
            objectives.append((F(1, 20)+F(3, 4)*u+F(3, 20)*r,
                               F(1, 20)+F(3, 4)*(1-u)+F(3, 20)*r))
    order = tuple(sorted(range(32), key=lambda key: (scales[key]**2, key)))
    precisions = {n: sum((1/scales[key]**2 for key in order[:n]), F(0)) for n in BUDGETS}
    return tuple(means), tuple(scales), tuple(objectives), order, precisions


def curve_function(curve):
    """Ignore target labels and duplicate-design labels, preserving the function."""
    return (curve["attainable"], tuple(F(value) for value in curve["r_bounds"]),
            tuple((F(line["left"]), F(line["right"]), F(line["intercept"]), F(line["slope"]))
                  for line in curve["segments"]))


def audit_curve(curve, means, scales):
    assert type(curve["attainable"]) is bool
    assert F(curve["z_plus"]) == Z_PLUS
    assert tuple(map(F, curve["r_bounds"])) == (F(0), F(2))
    assert F(curve["maximum_capacity_hypervolume"]) == F(9649, 19600)
    assert curve["kind"] in ("nonempty", "positive_hypervolume")
    if curve["kind"] == "nonempty":
        assert curve["threshold"] is None and curve["attainable"]
    else:
        threshold = F(curve["threshold"])
        assert threshold > 0
        assert curve["attainable"] == (threshold <= F(9649, 19600))
    segments = curve["segments"]
    if not curve["attainable"]:
        assert not segments
        return
    assert segments and F(segments[0]["left"]) == 0 and F(segments[-1]["right"]) == 2
    previous = None
    for line in segments:
        left, right, intercept, slope = (F(line[name]) for name in ("left", "right", "intercept", "slope"))
        key = line["design_key"]
        assert type(key) is int and 0 <= key < 32
        assert 0 <= left < right <= 2
        assert intercept == -means[key] and slope == -Z_PLUS*scales[key] < 0
        if previous is not None:
            assert previous[1] == left
            assert previous[2]+previous[3]*left == intercept+slope*left
        previous = left, right, intercept, slope


def audit_initial_partition(segments, curve, theta, variance, degrees):
    """Reconstruct every branch boundary using only rational comparisons."""
    chi, cutoff, variance_max, theta_max = CRITICALS[degrees][1], F(256), F(8,5), F(3,10)
    if not curve["attainable"]:
        assert not segments
        return
    variance_cap = variance_max*chi/variance
    breaks = {chi, cutoff}
    if chi < variance_cap < cutoff:
        breaks.add(variance_cap)
    lines = [{key: (value if key == "design_key" else F(value)) for key, value in line.items()}
             for line in curve["segments"]]
    for line in lines:
        for root in (line["left"], line["right"]):
            point = chi*root*root/variance
            if chi < point < min(cutoff, variance_cap):
                breaks.add(point)
        for level in (theta, theta_max):
            root = (level-line["intercept"])/line["slope"]
            if root >= 0 and line["left"] <= root <= line["right"]:
                point = chi*root*root/variance
                if chi < point < min(cutoff, variance_cap):
                    breaks.add(point)
    ordered = sorted(breaks)
    assert len(segments) == len(ordered)-1
    for segment, left, right in zip(segments, ordered, ordered[1:]):
        assert (F(segment["left"]), F(segment["right"])) == (left, right)
        middle = (left+right)/2
        capped = middle >= variance_cap
        assert segment["variance_capped"] is capped
        a = variance_max if capped else variance*middle/chi
        line = segment["active_line"]
        intercept, slope = F(line["intercept"]), F(line["slope"])
        assert any((item["intercept"], item["slope"], item["design_key"]) ==
                   (intercept, slope, line["design_key"]) and item["left"]**2 <= a <= item["right"]**2
                   for item in lines)
        def at_least(level):
            difference = intercept-level
            return difference >= 0 and difference*difference >= slope*slope*a
        branch = ("unbounded_location" if at_least(theta_max) else
                  "finite_location" if at_least(theta) else "zero_success")
        assert segment["branch"] == branch


def audit_integration(integration, curve, degrees, theta, variance):
    """Replay saved priority decisions with exact rationals, not the integrator."""
    assert integration["new_simulation_calls"] == 0
    assert integration["integral_upper_is_not_actual_success_upper"] is True
    assert F(integration["tail_cutoff"]) == 256
    assert F(integration["tolerance_exact"]) == F(1, 10**6)
    assert integration["max_leaves"] == 4096
    segments = integration["initial_segments"]
    initial = integration["initial_cell_intervals"]
    trace = integration["split_trace"]
    final = integration["final_leaves"]
    audit_initial_partition(segments, curve, theta, variance, degrees)
    tail_low, tail_upper = pair(integration["tail_success_interval"], probability=True)
    raw_tail_low, raw_tail_upper = pair(integration["raw_tail_probability_interval"], probability=True)
    assert tail_low == 0 and raw_tail_upper < F(1, 10**30)
    assert tail_upper == (raw_tail_upper if curve["attainable"] else 0)
    if curve["attainable"]:
        assert segments and F(segments[0]["left"]) == CRITICALS[degrees][1]
        assert F(segments[-1]["right"]) == 256
        for first, second in zip(segments, segments[1:]):
            assert F(first["right"]) == F(second["left"])
    else:
        assert not segments
    assert len(initial) == len(segments)
    active, queue, serial = {}, [], 0
    total_lower, total_upper = F(0), tail_upper
    for index, (cell, segment) in enumerate(zip(initial, segments)):
        left, right = F(cell["left"]), F(cell["right"])
        low, high = pair(cell["integral_interval"], probability=True)
        assert (left, right) == (F(segment["left"]), F(segment["right"]))
        assert 0 < left < right <= 256
        assert segment["branch"] in ("zero_success", "unbounded_location", "finite_location")
        for field in ("A_interval", "B_interval", "D_interval"):
            pair(segment[field])
        assert pair(segment["D_interval"])[0] > 0
        assert pair(segment["B_interval"])[0] > 0
        if segment["branch"] == "zero_success":
            assert low == high == 0
        active[left, right] = (low, high, index, serial)
        heapq.heappush(queue, (-(high-low), left, serial, right))
        serial += 1
        total_lower += low
        total_upper += high
    assert len(active) == len(initial)
    for index, event in enumerate(trace, 1):
        assert event["split"] == index
        assert total_upper-total_lower > F(1, 10**6)
        assert len(active) < 4096
        negative_uncertainty, selected_left, selected_serial, selected_right = heapq.heappop(queue)
        left, right = F(event["parent_left"]), F(event["parent_right"])
        assert (left, right) == (selected_left, selected_right)
        low, high, segment_index, saved_serial = active.pop((left, right))
        assert saved_serial == selected_serial
        assert -negative_uncertainty == high-low == F(event["parent_uncertainty"]) > 0
        assert len(event["children"]) == 2
        middle = (left+right)/2
        total_lower -= low
        total_upper -= high
        for child, endpoints in zip(event["children"], ((left, middle), (middle, right))):
            a, b = F(child["left"]), F(child["right"])
            assert (a, b) == endpoints and (a, b) not in active
            child_low, child_high = pair(child["integral_interval"], probability=True)
            active[a, b] = (child_low, child_high, segment_index, serial)
            heapq.heappush(queue, (-(child_high-child_low), a, serial, b))
            serial += 1
            total_lower += child_low
            total_upper += child_high
    assert integration["splits"] == len(trace)
    assert integration["leaves"] == len(final) == len(active) == len(initial)+len(trace) <= 4096
    assert len({(F(cell["left"]), F(cell["right"])) for cell in final}) == len(final)
    for first, second in zip(final, final[1:]):
        assert F(first["right"]) == F(second["left"])
    for cell in final:
        left, right = F(cell["left"]), F(cell["right"])
        low, high, segment_index, _ = active[left, right]
        assert pair(cell["integral_interval"], probability=True) == (low, high)
        assert cell["segment_index"] == segment_index
        segment = segments[segment_index]
        assert cell["branch"] == segment["branch"]
        assert F(segment["left"]) <= left < right <= F(segment["right"])
        pair(cell["midpoint_integrand_interval"])
        pair(cell["conditional_probability_range"], probability=True)
        assert F(cell["second_derivative_bound_exact"]) >= 0
        if cell["branch"] == "zero_success":
            assert low == high == 0 and cell["derivative_bound_components"] is None
        else:
            pair(cell["chi_square_mass_interval"], probability=True)
            assert all(F(value) >= 0 for value in cell["derivative_bound_components"].values())
    assert pair(integration["integral_interval"], probability=True) == (total_lower, min(F(1), total_upper))
    assert F(integration["actual_safe_success_probability_lower_exact"]) == total_lower
    assert F(integration["integral_width_exact"]) == total_upper-total_lower
    assert integration["converged"] == (total_upper-total_lower <= F(1, 10**6))
    if not integration["converged"] and len(active) < 4096:
        assert all(low == high for low, high, _, _ in active.values())
    return {"initial_segments": len(initial), "leaves": len(final), "splits": len(trace),
            "converged": integration["converged"], "max_leaf_count": len(final)}


def audit_constants(constants):
    assert set(constants) == {str(value) for value in CRITICALS}
    for key, value in constants.items():
        degrees = int(key)
        assert value["degrees_of_freedom"] == degrees and value["sample_size"] == degrees+1
        assert F(value["student_upper_critical"]) == CRITICALS[degrees][0]
        assert F(value["chi_square_lower_critical"]) == CRITICALS[degrees][1]
        assert value["one_sided_error_allocation"] == "1/40"
        assert value["fixed_look_joint_error_bound"] == "1/20"
        assert F(value["z_plus"]) == Z_PLUS
        assert pair(value["student_cdf_interval"], probability=True)[0] >= F(39, 40)
        assert pair(value["chi_square_cdf_interval"], probability=True)[1] <= F(1, 40)
        assert pair(value["z_plus_cdf_interval"], probability=True)[0] >= F(9, 10)


def audit_rows(directory, rows, geometry, constants, information_directory):
    means, scales, objectives, order, precisions = public_problem()
    audit_constants(constants)
    base = geometry["geometry"]
    assert base["design_count"] == 32 and base["portfolio_count_including_empty"] == 5489
    assert base["capacity"] == 3 and F(base["z_plus"]) == Z_PLUS
    assert tuple(map(F, base["r_bounds"])) == (F(0), F(2))
    assert F(base["maximum_capacity_hypervolume"]) == F(9649, 19600)
    curves = {entry["curve_id"]: entry["curve"] for entry in geometry["named_curves"]}
    assert len(curves) == len(geometry["named_curves"])
    for curve in curves.values():
        audit_curve(curve, means, scales)
    quality_bounds = read(information_directory/"quality_success_bounds.json")
    nonempty_bounds = read(information_directory/"common_bad_world_bounds.json")
    upper_bounds = {(item["world"], item["budget"], "quality", F(item["rho"])):
                    F(item["inversion"]["success_probability_upper_exact"]) for item in quality_bounds}
    upper_bounds.update({(item["world"], item["budget"], "nonempty", None):
                         F(item["inversion"]["success_probability_upper_exact"]) for item in nonempty_bounds})
    expected = {(world, n, "quality", rho) for world in range(4) for n in BUDGETS for rho in RHOS}
    expected |= {(world, n, "nonempty", None) for world in range(4) for n in BUDGETS}
    identities, integrals, groups, signature_functions = set(), {}, {}, {}
    positive_rows, converged_rows = 0, 0
    for row in rows:
        assert type(row["world"]) is int and type(row["budget"]) is int
        world, budget, kind = row["world"], row["budget"], row["kind"]
        rho = None if row["rho"] is None else F(row["rho"])
        identity = world, budget, kind, rho
        assert identity in expected and identity not in identities
        identities.add(identity)
        assert tuple(map(F, row["source_parameter"])) == WORLDS[world]
        h0 = F(row["h0_upper_exact"])
        assert h0 == (F(9649,19600), F(547,1225), F(989,2450), F(3469,19600))[world]
        curve = curves[row["curve_id"]]
        if kind == "quality":
            assert F(row["geometric_threshold_exact"]) == rho*h0 == F(curve["threshold"])
            assert curve["kind"] == "positive_hypervolume"
        else:
            assert row["geometric_threshold_exact"] is None
            assert curve["kind"] == "nonempty"
        function = curve_function(curve)
        integral_id = row["integral_id"]
        path = (directory/row["integral_path"]).resolve()
        assert path.is_relative_to((directory/"integration_records").resolve())
        if integral_id not in integrals:
            value = read(path)
            assert value["integral_id"] == integral_id
            assert value["world"] == world and value["budget"] == budget
            assert tuple(map(F, value["source_parameter"])) == WORLDS[world]
            assert F(value["precision"]) == precisions[budget]
            assert value["sampling_keys"] == list(order[:budget])
            assert str(value["constants_key"]) == str(budget-1)
            assert curve_function(curves[value["curve_id"]]) == function
            signature = value["curve_signature"]
            signature_data = [[[str(F(line[key])) for key in ("left", "right", "intercept", "slope")],
                               line["design_key"]] for line in curves[value["curve_id"]]["segments"]]
            assert signature == hashlib.sha256(json.dumps(signature_data, separators=(",", ":")).encode()).hexdigest()
            if signature in signature_functions:
                assert signature_functions[signature] == function
            signature_functions[signature] = function
            check = audit_integration(value["integration"], curves[value["curve_id"]], budget-1, *WORLDS[world])
            integrals[integral_id] = {"path": path, "value": value, "check": check, "function": function}
        saved = integrals[integral_id]
        assert saved["path"] == path and saved["function"] == function
        assert saved["value"]["world"] == world and saved["value"]["budget"] == budget
        group = world, budget, function
        if group in groups:
            assert groups[group] == integral_id
        groups[group] = integral_id
        integration = saved["value"]["integration"]
        lower, integration_upper = pair(row["coverage_event_probability_interval"], probability=True)
        assert (lower, integration_upper) == pair(integration["integral_interval"], probability=True)
        assert lower == F(row["safe_event_success_lower"])
        upper = F(row["information_success_upper"])
        assert upper == upper_bounds[identity]
        assert lower <= upper <= 1
        assert upper-lower == F(row["attainability_gap"])
        assert row["converged"] == integration["converged"]
        assert row["leaves"] == integration["leaves"]
        assert F(row["precision"]) == precisions[budget]
        assert row["sampling_keys"] == list(order[:budget])
        assert str(row["constants_key"]) == str(budget-1)
        assert F(row["integral_width_exact"]) == F(integration["integral_width_exact"])
        positive_rows += lower > 0
        converged_rows += row["converged"]
    assert identities == expected and len(rows) == 60
    assert set(path.resolve() for path in (directory/"integration_records").glob("*.json")) == {value["path"] for value in integrals.values()}
    return integrals, {"result_rows": len(rows), "quality_rows": 48, "nonempty_rows": 12,
                       "named_curves": len(curves), "unique_integrations": len(integrals),
                       "reused_result_rows": len(rows)-len(integrals), "positive_lower_rows": positive_rows,
                       "converged_rows": converged_rows,
                       "converged_integrations": sum(item["check"]["converged"] for item in integrals.values()),
                       "total_initial_segments": sum(item["check"]["initial_segments"] for item in integrals.values()),
                       "total_final_leaves": sum(item["check"]["leaves"] for item in integrals.values()),
                       "priority_splits_independently_replayed": sum(item["check"]["splits"] for item in integrals.values()),
                       "largest_leaf_count": max(item["check"]["max_leaf_count"] for item in integrals.values())}


def audit_protocol(directory, root):
    protocol = read(directory/"protocol.json")
    sources = {
        "research_v3/run_constructive_attainment.py", "research_v3/constructive_attainment.py",
        "research_v3/attainment_distributions.py", "research_v3/attainment_geometry.py",
        "research_v3/fixed_look_attainment_decision.py", "research_v3/continuous_quality_bounds.py",
        "research_v3/certified_numeric.py", "research_v3/location_scale_reference.py",
        "research_v3/location_scale_problem.py", "Research_Plan_v3.3.md",
        "reviews/constructive_attainment_study_specification.md",
        "outputs/gaussian_information_capacity_diagnostic/point_quality.json",
        "outputs/gaussian_information_capacity_diagnostic/quality_success_bounds.json",
        "outputs/gaussian_information_capacity_diagnostic/common_bad_world_bounds.json"}
    assert set(protocol["source_hashes"]) == sources
    snapshot_root = (directory/"source_snapshot").resolve()
    for relative, digest in protocol["source_hashes"].items():
        snapshot = (snapshot_root/relative).resolve()
        current = (root/relative).resolve()
        assert snapshot.is_relative_to(snapshot_root) and current.is_relative_to(root)
        assert len(digest) == 64 and sha(snapshot) == digest == sha(current)
    assert {path.relative_to(snapshot_root).as_posix() for path in snapshot_root.rglob("*") if path.is_file()} == sources
    assert tuple(tuple(map(F, world)) for world in protocol["source_worlds"]) == WORLDS
    assert protocol["budgets"] == list(BUDGETS)
    assert tuple(map(F, protocol["relative_targets"])) == RHOS
    assert protocol["expected_quality_rows"] == 48 and protocol["expected_nonempty_rows"] == 12
    _, _, _, order, _ = public_problem()
    assert protocol["sampling_order"] == list(order)
    assert tuple(map(F, protocol["theta_bounds"])) == (F(-1,5),F(3,10))
    assert tuple(map(F, protocol["variance_multiplier_bounds"])) == (F(1,2),F(8,5))
    assert F(protocol["beta"]) == F(9,10) and protocol["capacity"] == 3
    assert F(protocol["z_plus"]) == Z_PLUS
    assert F(protocol["single_look_one_sided_error"]) == F(1,40)
    assert F(protocol["single_look_joint_error_bound"]) == F(1,20)
    assert protocol["critical_degrees"] == [11,23,31]
    assert protocol["precision_digits"] == 80
    assert F(protocol["tail_cutoff"]) == 256
    assert protocol["max_leaves_per_integral"] == 4096
    assert F(protocol["absolute_probability_tolerance"]) == F(1,10**6)
    assert protocol["observed_response_files_read"] == []
    assert protocol["new_simulation_calls"] == protocol["independent_confirmation_samples"] == 0
    assert protocol["python_version"] and "not joint coverage across N" in protocol["scope"]
    return protocol


def audit_events(directory, integrals):
    events = [json.loads(line) for line in (directory/"execution_events.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(events) == len(integrals)+3
    assert events[0] == {"event":"protocol_saved", "sha256":sha(directory/"protocol.json")}
    assert events[1] == {"event":"public_geometry_and_constants_saved",
                         "geometry_sha256":sha(directory/"geometry.json"),
                         "constants_sha256":sha(directory/"constants.json")}
    identities = set()
    for index, event in enumerate(events[2:-1]):
        identity = event["integral_id"]
        assert identity == f"integral_{index:03d}" and identity not in identities
        identities.add(identity)
        path = (directory/event["path"]).resolve()
        assert event["event"] == "integral_saved" and path == integrals[identity]["path"]
        assert event["sha256"] == sha(path)
    assert identities == set(integrals)
    assert events[-1] == {"event":"all_results_saved", "rows":60,
                          "results_sha256":sha(directory/"results.json"),
                          "summary_sha256":sha(directory/"summary.json")}
    return {"events":len(events), "sequence":"protocol -> geometry/constants -> all unique integrals -> results/summary",
            "all_recorded_hashes_match":True}


def audit_summary(directory, rows, checks):
    summary = read(directory/"summary.json")
    mappings = {"rows":"result_rows", "quality_rows":"quality_rows", "nonempty_rows":"nonempty_rows",
                "unique_integrals":"unique_integrations", "converged_rows":"converged_rows",
                "converged_unique_integrals":"converged_integrations", "positive_lower_bound_rows":"positive_lower_rows",
                "total_unique_final_leaves":"total_final_leaves", "maximum_unique_final_leaves":"largest_leaf_count"}
    for key, independently_calculated in mappings.items():
        assert summary[key] == checks[independently_calculated]
    assert summary["unconverged_rows"] == 60-checks["converged_rows"]
    assert F(summary["max_interval_width_exact"]) == max(F(row["integral_width_exact"]) for row in rows)
    for key in ("new_simulation_calls", "new_raw_calls", "replayed_response_calls", "external_evaluation_calls", "independent_confirmation_samples"):
        assert summary[key] == 0
    assert summary["elapsed_seconds"] >= 0 and summary["results_sha256"] == sha(directory/"results.json")
    assert "three separate single-look procedures" in summary["scope"]
    return summary


def audit_report(directory, rows):
    """Check every displayed lower/upper against exact values and direction."""
    lines = [line for line in (directory/"REPORT.md").read_text(encoding="utf-8").splitlines()
             if line.startswith("| ") and line.split("|")[1].strip().isdigit()]
    assert len(lines) == len(rows) == 60
    for line, row in zip(lines, rows):
        columns = [item.strip() for item in line.split("|")[1:-1]]
        world, budget, event, lower, upper, width, converged = columns
        assert int(world) == row["world"] and int(budget) == row["budget"]
        assert event == (row["rho"] or "nonempty")
        assert F(lower) <= F(row["safe_event_success_lower"]) < F(lower)+F(1,10**6)
        assert F(upper)-F(1,10**6) < F(row["information_success_upper"]) <= F(upper)
        assert converged == str(row["converged"])
        # Scientific notation is a diagnostic display, not a directed bound.
        assert abs(float(width)-float(F(row["integral_width_exact"]))) <= max(1e-300, abs(float(width))*0.000501)
    return {"display_rows_checked":60, "lower_display_direction":"downward", "information_upper_display_direction":"upward"}


def audit_corruption_rejection(integrals, geometry):
    """Change only in-memory copies; no original file is ever altered."""
    curves = {entry["curve_id"]:entry["curve"] for entry in geometry["named_curves"]}
    candidate = min((item["value"] for item in integrals.values() if item["value"]["integration"]["splits"] > 0),
                    key=lambda item:item["integration"]["splits"])
    changes = {
        "wrong_priority_uncertainty":lambda data:data["split_trace"][0].__setitem__("parent_uncertainty", "1"),
        "wrong_initial_branch":lambda data:data["initial_segments"][0].__setitem__("branch", "invalid_branch"),
        "wrong_final_leaf_endpoint":lambda data:data["final_leaves"][0].__setitem__("left", "0"),
        "wrong_aggregate_width":lambda data:data.__setitem__("integral_width_exact", "1"),
        "mislabelled_success_upper":lambda data:data.__setitem__("integral_upper_is_not_actual_success_upper", False),
    }
    rejected = []
    for name, modify in changes.items():
        changed = deepcopy(candidate["integration"])
        modify(changed)
        try:
            audit_integration(changed, curves[candidate["curve_id"]], candidate["budget"]-1, *WORLDS[candidate["world"]])
        except (AssertionError, KeyError):
            rejected.append(name)
        else:
            raise AssertionError(f"The auditor accepted corrupted evidence: {name}")
    return rejected


def run(directory, output):
    directory, output = Path(directory).resolve(), Path(output).resolve()
    root = Path(__file__).resolve().parents[1]
    if output == directory or output.is_relative_to(directory):
        raise ValueError("The independent audit must not write into the original results directory")
    protocol = audit_protocol(directory, root)
    rows = read(directory/"results.json")
    geometry = read(directory/"geometry.json")
    integrals, checks = audit_rows(directory, rows, geometry, read(directory/"constants.json"),
                                  root/"outputs/gaussian_information_capacity_diagnostic")
    events = audit_events(directory, integrals)
    summary = audit_summary(directory, rows, checks)
    display = audit_report(directory, rows)
    rejection_checks = audit_corruption_rejection(integrals, geometry)
    report = {
        "status":"passed", "checked_at_utc":datetime.now(timezone.utc).isoformat(),
        "auditor_sha256":sha(Path(__file__)), "source_directory":str(directory),
        "result_sha256":sha(directory/"results.json"), "protocol_sha256":sha(directory/"protocol.json"),
        "checks":{**checks, **events, **display, "source_snapshot_files_checked":len(protocol["source_hashes"]),
                  "current_source_matches_saved_snapshot":True, "public_initial_partition_reconstructed_with_exact_rationals":True,
                  "in_memory_corruption_cases_rejected":rejection_checks,
                  "new_simulation_calls":0, "original_response_files_used":0,
                  "max_interval_width_exact":summary["max_interval_width_exact"]},
        "scope":["Public inputs, complete 60-case identities, exact information-bound pairing and source/spec/input hashes.",
                 "Exact branch boundaries and all priority-queue decisions, dyadic splits, final leaves, sums, tail, convergence and work limit.",
                 "Saved event order, snapshot/current-source identity, all final report display directions.",
                 "No production numerical module was imported. Probability/derivative enclosures and max-min optimality are independently audited in the separate mathematical review."],
        "limits":["Saved artifacts and read-only source inspection establish reproducible provenance; they are not a trusted operating-system execution attestation.",
                  "The integral upper endpoint bounds the coverage-and-attainment event, not the full algorithm success probability.",
                  "These are deterministic analytical results, not new response samples or an independent confirmation experiment."]}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps({"status":report["status"], "checks":checks, "output":str(output)}, ensure_ascii=False))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1]/"outputs/constructive_attainment_diagnostic")
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().with_name("constructive_attainment_provenance_audit.json"))
    args = parser.parse_args()
    run(args.source, args.output)
