"""Execute the fixed 240-row analytical curved-margin condition panel.

Five rational ordinates are fully saved before any source geometry is
evaluated. Geometry never calls an integrator. Identical exact pure events
reuse one complete integration record. No response data or sampler is used.
"""
from __future__ import annotations

import argparse
import ast
from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import inspect
import json
import os
from pathlib import Path
import platform
import sys
import time

from .attainment_distributions import Z_PLUS, verified_single_look_constants
from .certified_numeric import Interval, PRECISION, normal_cdf_interval
from .curved_margin_condition import curved_probability_bounds
from .curved_margin_geometry import evaluate_curved_margin_geometry
from .location_scale_problem import make_location_scale_problem
from .location_scale_reference import ParameterBox, _rational
from .margin_sufficient_condition import BETA, SATISFIED, UNDETERMINED


ROOT = Path(__file__).resolve().parents[1]
BUDGETS = (12, 24, 32)
KAPPAS = (F(1, 200), F(1, 100), F(1, 50), F(3, 100), F(1, 20))
RHOS = (F(1, 2), F(4, 5), F(9, 10), F(1))
TOLERANCE = F(1, 10**6)
MAX_LEAVES = 4096
BISECTIONS = 40
INFO = "outputs/gaussian_information_capacity_diagnostic/"
FULL = "outputs/constructive_attainment_diagnostic/"
MARGIN = "reviews/margin_existing_sources_check_20260909.json"
CORE_SHA256 = "655a5ffc47836be0cc96070af7705d75683787af0d9681d88ba13a9411da1d81"


def _hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _content_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _save(path, value):
    with path.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def _progress(path, value):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def _interval(value):
    return [str(F(value.lo)), str(F(value.hi))]


def _decimal(value, upper=False, places=6):
    scaled = F(value) * 10**places
    integer = -(-scaled.numerator // scaled.denominator) if upper else scaled.numerator // scaled.denominator
    return f"{integer // 10**places}.{integer % 10**places:0{places}d}"


def generate_quantile_record(kappa, *, cdf=normal_cdf_interval):
    """Fixed 40-step rational bisection; cdf injection is for boundary tests only."""
    kappa = _rational(kappa)
    if not 0 < kappa < F(1, 10):
        raise ValueError("Require a positive margin below one tenth")
    target, left, right = BETA + kappa, Z_PLUS, F(2)
    left_cdf, right_cdf = cdf(Interval.point(left)), cdf(Interval.point(right))
    verified = F(left_cdf.hi) <= target and F(right_cdf.lo) > target
    result = {"kappa": str(kappa), "target": str(target),
        "initial_bracket": [str(left), str(right)],
        "initial_left_CDF_interval": _interval(left_cdf), "initial_right_CDF_interval": _interval(right_cdf),
        "initial_bracket_proven": verified, "initial_bracket_verified": verified,
        "r_exact": None, "r_CDF_interval": None, "r_status": UNDETERMINED,
        "usable_for_positive_event": False, "completed_bisections": 0,
        "trace": [], "termination_reason": "initial_bracket_unproved", "width_below_1e_12_proved": False,
        "arithmetic_digits": PRECISION, "configured_bisections": BISECTIONS,
        "dependency_scope": "only kappa, beta, fixed z_plus, initial bracket and fixed arithmetic; no world, budget, rho, geometry or response input"}
    if verified:
        result["termination_reason"] = "completed_40_bisections"
        for step in range(1, BISECTIONS + 1):
            midpoint = (left + right) / 2
            bound = cdf(Interval.point(midpoint))
            record = {"step": step, "left_before": str(left), "right_before": str(right),
                      "midpoint": str(midpoint), "cdf_interval": _interval(bound)}
            if F(bound.hi) <= target:
                left, left_cdf = midpoint, bound
                action = "move_left"
            elif F(bound.lo) > target:
                right, right_cdf = midpoint, bound
                action = "move_right"
            else:
                action = "undetermined_stop"
                result["termination_reason"] = "early_CDF_interval_undetermined"
            record.update(action=action, left_after=str(left), right_after=str(right))
            result["trace"].append(record)
            if action == "undetermined_stop":
                break
            result["completed_bisections"] += 1
        result.update(r_exact=str(left), r_CDF_interval=_interval(left_cdf), r_status=SATISFIED,
                      usable_for_positive_event=left > Z_PLUS)
        if result["completed_bisections"] == BISECTIONS:
            if not right - left < F(1, 10**12):
                raise ArithmeticError("The completed fixed bracket did not achieve its exact width claim")
            result["width_below_1e_12_proved"] = True
    result.update(final_bracket=[str(left), str(right)], bracket_width_exact=str(right - left),
                  final_width_exact=str(right - left))
    return result


def integration_identity(sample_size, precision, minimum_scale, r, *, critical_values,
                         source_hashes, tolerance=TOLERANCE, max_leaves=MAX_LEAVES):
    """Canonical complete event identity, independent of source-world labels."""
    precision, minimum_scale, r, tolerance = map(_rational, (precision, minimum_scale, r, tolerance))
    if type(sample_size) is not int or sample_size not in BUDGETS or precision <= 0 or minimum_scale <= 0:
        raise ValueError("Invalid pure-event sample size, precision, or minimum scale")
    if tolerance <= 0 or type(max_leaves) is not int or not 1 <= max_leaves <= 4096:
        raise ValueError("Invalid numerical configuration")
    if critical_values["degrees_of_freedom"] != sample_size - 1:
        raise ValueError("Critical values and sample size differ")
    return {"sample_size": sample_size, "degrees_of_freedom": sample_size - 1,
        "precision_exact": str(precision), "minimum_scale_exact": str(minimum_scale), "r_exact": str(r),
        "student_critical_exact": str(F(critical_values["student_upper_critical"])),
        "chi_square_critical_exact": str(F(critical_values["chi_square_lower_critical"])),
        "z_plus_exact": str(F(critical_values["z_plus"])), "tolerance_exact": str(tolerance),
        "max_leaves": max_leaves, "tail_cutoff": "256", "arithmetic_digits": PRECISION,
        "integration_rule": "outward smooth midpoint plus range-mass intersection; largest uncertainty first, left endpoint and stable id tie breaks",
        "numerical_source_hashes": dict(sorted(source_hashes.items()))}


def _local_dependencies(initial):
    """Find local Python imports recursively without importing those modules."""
    found, pending = set(), list(initial)
    while pending:
        relative = pending.pop()
        if relative in found:
            continue
        path = (ROOT / relative).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file():
            raise ValueError(f"Missing local dependency: {relative}")
        found.add(relative)
        if path.suffix != ".py":
            continue
        package = Path(relative).parent.parts
        init = Path(*package) / "__init__.py"
        if (ROOT / init).exists() and init.as_posix() not in found:
            pending.append(init.as_posix())
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            candidates = []
            if isinstance(node, ast.ImportFrom):
                base = package[:len(package) - node.level + 1] if node.level else ()
                if node.module:
                    candidates.append(Path(*base, *node.module.split(".")))
                elif node.level:
                    candidates.extend(Path(*base, *alias.name.split(".")) for alias in node.names)
            elif isinstance(node, ast.Import):
                candidates.extend(Path(*alias.name.split(".")) for alias in node.names)
            for candidate in candidates:
                for file in (candidate.with_suffix(".py"), candidate / "__init__.py"):
                    if (ROOT / file).is_file() and file.as_posix() not in found:
                        pending.append(file.as_posix())
    return sorted(found)


def _snapshot_sources(output):
    runtime = _local_dependencies(["research_v3/run_curved_margin_panel.py"])
    documents = ["Research_Plan_v3.6.md", "Unified_Pipeline_v3.6.md",
        "reviews/curved_margin_fixed_panel_next_task.md", "reviews/curved_margin_panel_execution_review.md",
        "reviews/curved_margin_success_theorem.md", "reviews/curved_margin_numeric_design.md",
        "reviews/curved_margin_verification_specification.md", "reviews/curved_margin_implementation_independent_review.md",
        "reviews/curved_margin_panel_inputs_independent_check.json",
        "reviews/curved_margin_panel_input_review.md", "research_v3/tests/test_curved_margin_panel.py",
        "audit/curved_margin_panel_pytest_result.json", MARGIN,
        INFO + "protocol.json", INFO + "point_quality.json", INFO + "quality_success_bounds.json",
        FULL + "protocol.json", FULL + "results.json", FULL + "summary.json", FULL + "constants.json"]
    # The separately audited 24-row margin record names its source data. These
    # are immutable analytical inputs, not historical code selected for execution.
    margin_sources = _read(ROOT / MARGIN)["source_hashes"]
    for relative, expected in margin_sources.items():
        if _hash(ROOT / relative) != expected:
            raise ValueError(f"The saved margin reference source changed: {relative}")
    current = sorted(set(runtime + documents + list(margin_sources)))
    manifest = []
    hashes = {}
    for relative in current:
        original = ROOT / relative
        target_relative = "source_snapshot/current/" + relative
        target = output / target_relative
        target.parent.mkdir(parents=True, exist_ok=True)
        data = original.read_bytes()
        target.write_bytes(data)
        digest = hashlib.sha256(data).hexdigest()
        hashes[relative] = digest
        manifest.append({"source_path": relative, "snapshot_path": target_relative, "sha256": digest,
                         "role": "current_runtime" if relative in runtime else "current_specification_or_analytical_input"})
    historical = []
    for study in ("gaussian_information_capacity_diagnostic", "constructive_attainment_diagnostic"):
        directory = ROOT / "outputs" / study
        prior = _read(directory / "protocol.json")
        for relative, expected in prior["source_hashes"].items():
            stored = directory / "source_snapshot" / relative
            origin = stored if stored.exists() and _hash(stored) == expected else ROOT / relative
            if _hash(origin) != expected:
                raise ValueError(f"No matching historical source for {study}: {relative}")
            target_relative = f"source_snapshot/historical/{study}/{relative}"
            target = output / target_relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(origin.read_bytes())
            historical.append({"study": study, "source_path": relative, "snapshot_path": target_relative,
                "sha256": expected, "copied_from": origin.relative_to(ROOT).as_posix(),
                "current_source_matches_historical": (ROOT / relative).exists() and _hash(ROOT / relative) == expected})
    _save(output / "source_manifest.json", {"current": manifest, "historical": historical})
    return hashes, {relative: hashes[relative] for relative in runtime}, historical


def _reference_maps(problem, order):
    """Read complete compatible saved analyses; no values influence r generation."""
    worlds = [list(map(str, values)) for values in problem.corner_parameters]
    domain = ParameterBox(*problem.theta_bounds, *problem.variance_multiplier_bounds).as_dict()
    info_protocol, full_protocol = _read(ROOT / (INFO + "protocol.json")), _read(ROOT / (FULL + "protocol.json"))
    if info_protocol["source_worlds"] != worlds or full_protocol["source_worlds"] != worlds:
        raise ValueError("Historical source worlds differ")
    if info_protocol["public_domain"] != domain or full_protocol["theta_bounds"] != domain["theta_bounds"] or full_protocol["variance_multiplier_bounds"] != domain["variance_multiplier_bounds"]:
        raise ValueError("Historical domains differ")
    for protocol in (info_protocol, full_protocol):
        if protocol["budgets"] != list(BUDGETS) or protocol["capacity"] != 3 or F(protocol["beta"]) != BETA:
            raise ValueError("Historical budget, capacity or chance requirement differs")
    if list(map(F, info_protocol["relative_quality_targets"])) != list(RHOS) or list(map(F, full_protocol["relative_targets"])) != list(RHOS):
        raise ValueError("Historical relative targets differ")
    if F(info_protocol["error_probability"]) != F(1, 20) or F(full_protocol["single_look_joint_error_bound"]) != F(1, 20) or F(full_protocol["single_look_one_sided_error"]) != F(1, 40):
        raise ValueError("Historical uniform-error and fixed-look allocations differ")
    if full_protocol["sampling_order"] != list(order) or F(full_protocol["z_plus"]) != Z_PLUS:
        raise ValueError("The fixed look uses another order or normal constant")
    for relative in ("research_v3/location_scale_problem.py", "research_v3/fixed_look_attainment_decision.py", "research_v3/attainment_distributions.py"):
        declared = full_protocol["source_hashes"][relative]
        if _hash(ROOT / relative) != declared:
            raise ValueError(f"The historical decision/model dependency needs an explicit equivalence review: {relative}")
    points = _read(ROOT / (INFO + "point_quality.json"))["source_worlds"]
    if [item["world"] for item in points] != list(range(4)) or [item["parameter"] for item in points] != worlds:
        raise ValueError("Incomplete or different four-world point reference")
    h0 = {}
    for point in points:
        q = point["quality"]
        lower, upper = F(q["cover_optimum_lower_bound_exact"]), F(q["quality_upper_bound_exact"])
        if not 0 < lower == upper:
            raise ValueError("Prior quality reference must contain resolved positive source optima")
        h0[point["world"]] = upper
    information = _read(ROOT / (INFO + "quality_success_bounds.json"))
    all_full = _read(ROOT / (FULL + "results.json"))
    full_summary = _read(ROOT / (FULL + "summary.json"))
    if len(all_full) != 60 or full_summary["results_sha256"] != _hash(ROOT / (FULL + "results.json")):
        raise ValueError("The complete historical 60-row result changed")
    full_rows = [row for row in all_full if row["kind"] == "quality"]
    expected = {(w, n, rho) for w in range(4) for n in BUDGETS for rho in RHOS}
    maps = []
    for records in (information, full_rows):
        mapping = {(row["world"], row["budget"], F(row["rho"])): row for row in records}
        if len(records) != 48 or len(mapping) != 48 or set(mapping) != expected:
            raise ValueError("Historical 48-row quality comparison is incomplete or duplicated")
        maps.append(mapping)
    prior_constants = _read(ROOT / (FULL + "constants.json"))
    for n in BUDGETS:
        current = verified_single_look_constants(n - 1)
        for name in ("student_upper_critical", "chi_square_lower_critical", "z_plus"):
            if F(prior_constants[str(n - 1)][name]) != F(current[name]):
                raise ValueError("Historical terminal constants differ")
    for key in expected:
        world, n, rho = key
        information_row, full_row = maps[0][key], maps[1][key]
        if information_row["source_parameter"] != worlds[world] or full_row["source_parameter"] != worlds[world]:
            raise ValueError("An old comparison row belongs to a different parameter")
        if F(information_row["source_optimum_lower_exact"]) != h0[world] or F(full_row["h0_upper_exact"]) != h0[world]:
            raise ValueError("An old comparison uses a different source optimum")
        if F(information_row["geometric_threshold_exact"]) != rho * h0[world] or F(full_row["geometric_threshold_exact"]) != rho * h0[world]:
            raise ValueError("An old comparison uses a different geometric event")
        precision = sum((1 / problem.standard_deviations[x]**2 for x in order[:n]), F(0))
        if full_row["sampling_keys"] != list(order[:n]) or F(full_row["precision"]) != precision:
            raise ValueError("An old full event uses different fixed samples or precision")
        if not 0 <= F(information_row["inversion"]["success_probability_upper_exact"]) <= 1:
            raise ValueError("Invalid information upper bound")
        lo, hi = map(F, full_row["coverage_event_probability_interval"])
        if not 0 <= lo <= hi <= 1:
            raise ValueError("Invalid old full-event probability enclosure")
    margin_review = _read(ROOT / MARGIN)
    margin_rows = margin_review["rows"]
    margin_map = {(row["world"], F(row["kappa"])): row for row in margin_rows}
    if margin_review["status"] != "passed" or len(margin_rows) != 24 or len(margin_map) != 24 or set(margin_map) != {(w, k) for w in range(4) for k in (F(0), *KAPPAS)}:
        raise ValueError("The previous complete margin reference is missing or duplicated")
    for (world, kappa), row in margin_map.items():
        if row["source_parameter"] != worlds[world] or F(row["h0_exact"]) != h0[world] or F(row["probability_requirement"]) != BETA + kappa:
            raise ValueError("Prior margin-reference identity differs")
    return maps[0], maps[1], margin_map, h0, margin_review


def _check_old_geometry(geometry, old_base, old_margin):
    statuses = []
    for label, old in (("base", old_base), ("margin", old_margin)):
        current = geometry[label]
        value = F(old["h_kappa_exact"])
        lower, upper = F(current["H_L_exact"]), F(current["H_U_exact"])
        old_keys = set(old["feasible_keys"])
        if not lower <= value <= upper or not set(current["proven_keys"]) <= old_keys <= set(current["possible_keys"]):
            raise ArithmeticError("New reliable geometry contradicts the preserved old margin reference")
        statuses.append("same_resolved_exact_value" if lower == upper == value else "old_reference_inside_current_enclosure")
    return dict(zip(("base", "margin"), statuses))


def run(output):
    output = Path(output).resolve()
    if not output.is_relative_to((ROOT / "outputs").resolve()):
        raise ValueError("Use a new directory under the research outputs directory")
    if output.exists():
        raise FileExistsError("An existing analytical result cannot be overwritten")
    defaults = inspect.signature(curved_probability_bounds).parameters
    if PRECISION != 80 or defaults["tolerance"].default != TOLERANCE or defaults["max_leaves"].default != MAX_LEAVES:
        raise ValueError("The frozen numerical defaults differ from the fixed panel")
    if _hash(ROOT / "research_v3/curved_margin_condition.py") != CORE_SHA256:
        raise ValueError("The independently reviewed curved core changed")
    start = time.perf_counter()
    output.mkdir(parents=True)
    for name in ("integration_records", "condition_records", "geometry_records"):
        (output / name).mkdir()
    source_hashes, runtime_hashes, historical = _snapshot_sources(output)
    problem = make_location_scale_problem()
    if len(problem.keys) != 32 or problem.capacity != 3 or problem.reference != (F(1), F(1)) or problem.threshold != 0 or problem.minimum_probability != BETA:
        raise ValueError("The original public problem differs")
    expected_worlds = ((F(-1, 20), F(3, 5)), (F(-1, 20), F(7, 5)), (F(1, 5), F(3, 5)), (F(1, 5), F(7, 5)))
    if problem.corner_parameters != expected_worlds:
        raise ValueError("The four fixed worlds differ")
    order = tuple(sorted(problem.keys, key=lambda key: (problem.standard_deviations[key]**2, key)))
    domain = ParameterBox(*problem.theta_bounds, *problem.variance_multiplier_bounds)
    protocol = {"created_at_utc": datetime.now(timezone.utc).isoformat(),
        "analysis": "fixed complete curved-margin sufficient-condition panel", "expected_rows": 240,
        "row_order": "world, budget, kappa, rho", "source_worlds": [list(map(str, pair)) for pair in expected_worlds],
        "budgets": list(BUDGETS), "kappas": list(map(str, KAPPAS)), "rhos": list(map(str, RHOS)),
        "sampling_order": list(order), "public_domain": domain.as_dict(), "beta": str(BETA), "capacity": 3,
        "public_means": list(map(str, problem.means)), "public_scales": list(map(str, problem.standard_deviations)),
        "public_objectives": [list(map(str, row)) for row in problem.objectives], "reference": ["1", "1"],
        "source_hashes": source_hashes, "source_manifest_sha256": _hash(output / "source_manifest.json"),
        "historical_source_records": historical, "source_snapshot_current_prefix": "source_snapshot/current/",
        "quantile_rule": {"initial_bracket": [str(Z_PLUS), "2"], "bisections": BISECTIONS,
            "midpoint": "exact rational midpoint", "left_update": "CDF upper <= beta+kappa",
            "right_update": "CDF lower > beta+kappa", "uncertainty": "stop and retain prior proved endpoints",
            "fixed_before_conditions": True, "precision_digits": PRECISION},
        "integration_configuration": {"tolerance": str(TOLERANCE), "max_leaves": MAX_LEAVES, "tail_cutoff": "256", "arithmetic_digits": PRECISION},
        "integral_reuse": "identical exact N,T,s_min,r,critical constants, numerical configuration and runtime source hashes",
        "eta": None, "new_simulation_calls": 0, "observed_response_files_read": [],
        "replayed_response_calls": 0, "external_evaluation_calls": 0, "independent_confirmation_samples": 0,
        "scope": "fixed analytical development comparisons; same fixed-look algorithm; no independent experiments or joint guarantee across N",
        "environment": {"python": sys.version, "executable": sys.executable, "platform": platform.platform(),
                        "decimal_precision": PRECISION},
        "r_does_not_depend_on": ["world", "N", "rho", "geometry", "responses", "integral_result"]}
    _save(output / "protocol.json", protocol)
    events_path = output / "execution_events.jsonl"
    sequence = 0

    def event(name, **details):
        nonlocal sequence
        sequence += 1
        with events_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({"sequence": sequence, "event": name,
                "elapsed_seconds": time.perf_counter() - start, **details}, ensure_ascii=False) + "\n")
            handle.flush()

    rows, integrals, geometry_cache = [], {}, {}
    actual_calls = 0
    active = None
    try:
        event("protocol_saved", sha256=_hash(output / "protocol.json"))
        constants = {str(n): verified_single_look_constants(n - 1) for n in BUDGETS}
        _save(output / "constants.json", constants)
        quantiles = [generate_quantile_record(kappa) for kappa in KAPPAS]
        _save(output / "quantile_records.json", quantiles)
        event("all_quantiles_saved", count=5, sha256=_hash(output / "quantile_records.json"))
        info_map, full_map, margin_map, old_h0, old_margin_review = _reference_maps(problem, order)
        _save(output / "prior_margin_reference.json", old_margin_review)
        event("prior_comparisons_validated", information_rows=48, full_quality_rows=48, preserved_margin_rows=24)
        _progress(output / "progress.json", {"status": "running", "completed_rows": 0, "unique_integrals": 0})
        for world, parameter in enumerate(expected_worlds):
            for n in BUDGETS:
                sampling_keys = order[:n]
                precision = sum((1 / problem.standard_deviations[key]**2 for key in sampling_keys), F(0))
                for k_index, kappa in enumerate(KAPPAS):
                    quantile = quantiles[k_index]
                    for rho in RHOS:
                        condition_id = f"condition_{len(rows):03d}"
                        active = condition_id
                        event("condition_started", condition_id=condition_id, world=world, budget=n, kappa=str(kappa), rho=str(rho))
                        geometry_key = (world, kappa, rho)
                        if geometry_key not in geometry_cache:
                            geometry = evaluate_curved_margin_geometry(problem.means, problem.standard_deviations, problem.objectives,
                                source_parameter=parameter, domain=domain, rho=rho, kappa=kappa, capacity=3)
                            comparison = _check_old_geometry(geometry, margin_map[world, F(0)], margin_map[world, kappa])
                            geometry_path = f"geometry_records/geometry_{len(geometry_cache):03d}.json"
                            _save(output / geometry_path, {"world": world, "kappa": str(kappa), "rho": str(rho),
                                                          "geometry": geometry, "old_margin_comparison": comparison})
                            geometry_cache[geometry_key] = (geometry, geometry_path, comparison)
                        geometry, geometry_path, old_geometry_comparison = geometry_cache[geometry_key]
                        old_info, old_full = info_map[world, n, rho], full_map[world, n, rho]
                        information_upper = F(old_info["inversion"]["success_probability_upper_exact"])
                        full_lower, full_upper = map(F, old_full["coverage_event_probability_interval"])
                        valid = geometry["quality_status"] == SATISFIED and quantile["usable_for_positive_event"] and quantile["r_status"] == SATISFIED
                        integral_id, integral_path, interval, signature = None, None, None, None
                        reused, converged = False, None
                        lower = F(0)
                        if valid:
                            identity = integration_identity(n, precision, geometry["selected_minimum_scale_exact"], quantile["r_exact"],
                                critical_values=constants[str(n)], source_hashes=runtime_hashes)
                            signature = _content_hash(identity)
                            reused = signature in integrals
                            if not reused:
                                integral_id = f"integral_{len(integrals):03d}"
                                integral_path = f"integration_records/{integral_id}.json"
                                event("integral_started", integral_id=integral_id, condition_id=condition_id,
                                      integration_signature=signature, integration_identity=identity)
                                _progress(output / "progress.json", {"status": "integrating", "completed_rows": len(rows),
                                    "unique_integrals": len(integrals), "active_condition": condition_id, "active_integral": integral_id})
                                t0 = time.perf_counter()
                                actual_calls += 1
                                integration = curved_probability_bounds(n, precision, F(geometry["selected_minimum_scale_exact"]), F(quantile["r_exact"]),
                                    tolerance=TOLERANCE, max_leaves=MAX_LEAVES)
                                record = {"integral_id": integral_id, "integration_signature": signature,
                                    "integration_identity": identity, "first_condition_id": condition_id,
                                    "elapsed_seconds": time.perf_counter() - t0, "integration": integration}
                                _save(output / integral_path, record)
                                integrals[signature] = (record, integral_path)
                                event("integral_saved", integral_id=integral_id, path=integral_path, sha256=_hash(output / integral_path))
                                print(json.dumps({"integral_id": integral_id, "condition_id": condition_id,
                                    "leaves": integration["leaves"], "converged": integration["converged"],
                                    "elapsed_seconds": record["elapsed_seconds"]}), flush=True)
                            record, integral_path = integrals[signature]
                            integral_id, integration = record["integral_id"], record["integration"]
                            interval = integration["integral_interval"]
                            lower = F(interval[0])
                            converged = integration["converged"]
                            if lower > information_upper or lower > full_upper:
                                raise ArithmeticError("A published curve lower bound contradicts a compatible saved information or full-event upper bound")
                        comparison_status = "not_evaluated_no_proved_event" if interval is None else (
                            "curve_event_strictly_below_full_event_from_disjoint_bounds" if F(interval[1]) < full_lower else "enclosures_overlap_or_touch; no_strict_numerical_comparison")
                        row = {"condition_id": condition_id, "world": world, "budget": n, "kappa": str(kappa), "rho": str(rho),
                            "source_parameter": list(map(str, parameter)), "sampling_keys": list(sampling_keys), "precision_exact": str(precision),
                            "quantile_index": k_index, "r_exact": quantile["r_exact"], "r_status": quantile["r_status"],
                            "r_usable_for_positive_event": quantile["usable_for_positive_event"], "quality_status": geometry["quality_status"],
                            "geometry": geometry, "geometry_path": geometry_path,
                            "integral_id": integral_id, "integral_path": integral_path, "integration_signature": signature,
                            "integral_evaluated": valid, "integral_reused": reused,
                            "curve_event_probability_interval": interval, "safe_success_lower_exact": str(lower), "converged": converged,
                            "eta": None, "eta_status": "not_specified", "application_requirement_proven": None,
                            "nonpublication_reason": None if valid else ("no_proved_positive_quality_witness" if geometry["quality_status"] != SATISFIED else "r_bracket_or_positive_event_not_proved"),
                            "comparison": {"old_margin": old_geometry_comparison, "source_h0_exact": str(old_h0[world]),
                                "geometric_target_exact": str(rho * old_h0[world]), "information_success_upper_exact": str(information_upper),
                                "old_full_event_probability_interval": old_full["coverage_event_probability_interval"],
                                "old_full_integral_id": old_full["integral_id"], "old_full_integral_path": old_full["integral_path"],
                                "old_information_source_sha256": source_hashes[INFO + "quality_success_bounds.json"],
                                "old_full_results_sha256": source_hashes[FULL + "results.json"],
                                "published_lower_not_above_information_upper": lower <= information_upper,
                                "published_lower_not_above_full_event_upper": lower <= full_upper,
                                "curve_vs_full_event_comparison": comparison_status},
                            "interpretation": "curve upper bounds this sufficient event only; only the published lower is a safe quality-success bound",
                            "new_simulation_calls": 0, "observed_response_reads": 0}
                        row_path = f"condition_records/{condition_id}.json"
                        _save(output / row_path, row)
                        rows.append(row)
                        event("condition_saved", condition_id=condition_id, path=row_path, sha256=_hash(output / row_path), integral_id=integral_id, integral_reused=reused)
                        _progress(output / "progress.json", {"status": "running", "completed_rows": len(rows), "unique_integrals": len(integrals),
                            "actual_integration_calls": actual_calls, "last_condition": condition_id})
        if len(rows) != 240 or actual_calls != len(integrals):
            raise ArithmeticError("Incomplete condition grid or inconsistent unique-integral accounting")
        _save(output / "results.json", rows)
        evaluated = [row for row in rows if row["integral_evaluated"]]
        summary = {"rows": len(rows), "quantile_records": 5, "geometry_records": len(geometry_cache),
            "integral_evaluated_rows": len(evaluated), "integral_not_evaluated_rows": len(rows) - len(evaluated),
            "actual_integration_calls": actual_calls, "unique_integrals": len(integrals),
            "reused_integral_rows": sum(row["integral_reused"] for row in rows),
            "converged_evaluated_rows": sum(row["converged"] for row in evaluated),
            "unconverged_evaluated_rows": sum(not row["converged"] for row in evaluated),
            "converged_unique_integrals": sum(record["integration"]["converged"] for record, _ in integrals.values()),
            "positive_published_lower_rows": sum(F(row["safe_success_lower_exact"]) > 0 for row in rows),
            "quality_status_counts": dict(Counter(row["quality_status"] for row in rows)),
            "r_status_counts": dict(Counter(row["r_status"] for row in rows)),
            "total_unique_final_leaves": sum(record["integration"]["leaves"] for record, _ in integrals.values()),
            "preserved_old_quality_information_rows": 48, "preserved_old_full_quality_rows": 48, "preserved_old_margin_rows": 24,
            "results_sha256": _hash(output / "results.json"), "quantile_records_sha256": _hash(output / "quantile_records.json"),
            "protocol_sha256": _hash(output / "protocol.json"), "elapsed_seconds": time.perf_counter() - start,
            "new_simulation_calls": 0, "observed_response_files_read": [], "replayed_response_calls": 0,
            "external_evaluation_calls": 0, "independent_confirmation_samples": 0,
            "scope": "240 fixed dependent analytical condition identities, not independent trials; event upper is not actual success upper"}
        _save(output / "summary.json", summary)
        lines = ["# Fixed curved-margin condition panel", "",
            "All 240 predeclared identities are retained. Five rational ordinates were saved before source geometry or integration.",
            "No simulated responses, replay, external evaluation, or confirmation samples were used.",
            "L is a safe quality-success lower bound only with a proved source-margin witness and ordinate. Its displayed value is rounded down; the saved information U is rounded up.",
            "Curve intervals describe the sufficient event only. Failed conditions do not prove algorithm failure. No application eta was supplied.", "",
            "| World | N | kappa | rho | Quality | r usable | Integral | Reused | L | Information U | Converged |",
            "|---:|---:|---:|---:|---|---|---|---|---:|---:|---|"]
        for row in rows:
            lines.append(f"| {row['world']} | {row['budget']} | {row['kappa']} | {row['rho']} | {row['quality_status']} | {row['r_usable_for_positive_event']} | {row['integral_id'] or 'not evaluated'} | {row['integral_reused']} | {_decimal(row['safe_success_lower_exact'])} | {_decimal(row['comparison']['information_success_upper_exact'], upper=True)} | {row['converged'] if row['converged'] is not None else 'not evaluated'} |")
        lines += ["", f"{len(evaluated)} condition rows use {len(integrals)} actual unique integrals; {summary['reused_integral_rows']} rows reuse a saved identical event.",
            "All five margins and all difficult cases remain visible. Comparisons share source worlds, nested budgets, and reused integrals; they are not independent performance experiments.", ""]
        (output / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")
        _progress(output / "progress.json", {"status": "complete", "completed_rows": 240, "unique_integrals": len(integrals), "actual_integration_calls": actual_calls})
        event("all_results_saved", rows=240, results_sha256=summary["results_sha256"], summary_sha256=_hash(output / "summary.json"))
        print(json.dumps(summary, ensure_ascii=True), flush=True)
        return summary
    except Exception as error:
        event("execution_failed", active_condition=active, completed_rows=len(rows), completed_unique_integrals=len(integrals),
              actual_integration_calls=actual_calls, error_type=type(error).__name__, message=str(error))
        _progress(output / "progress.json", {"status": "failed", "active_condition": active, "completed_rows": len(rows),
            "completed_unique_integrals": len(integrals), "actual_integration_calls": actual_calls,
            "error_type": type(error).__name__, "message": str(error)})
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "outputs/curved_margin_fixed_panel")
    run(parser.parse_args().output)
