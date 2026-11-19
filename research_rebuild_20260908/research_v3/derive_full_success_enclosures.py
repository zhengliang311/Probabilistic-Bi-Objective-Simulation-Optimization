"""Derive 48 fixed-rule success intervals using saved enclosures and Fractions.

No probability routine, integrator, simulator, response reader, or production
mathematics module is imported. The output does not evaluate the complete
recommendation distribution; it uses its proved coverage decomposition.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import platform
import sys
import time


ROOT = Path(__file__).resolve().parents[1]
FULL = "outputs/constructive_attainment_diagnostic/"
INFO = "outputs/gaussian_information_capacity_diagnostic/"
WORLDS = ((F(-1, 20), F(3, 5)), (F(-1, 20), F(7, 5)),
          (F(1, 5), F(3, 5)), (F(1, 5), F(7, 5)))
BUDGETS = (12, 24, 32)
RHOS = (F(1, 2), F(4, 5), F(9, 10), F(1))
DOMAIN = {"theta_bounds": ["-1/5", "3/10"], "variance_multiplier_bounds": ["1/2", "8/5"]}
DELTA, BETA = F(1, 20), F(9, 10)
Z_PLUS = F(1281551565545, 10**12)
CRITICALS = {12: (F(22009851601, 10**10), F(38157482522, 10**10)),
             24: (F(20686576105, 10**10), F(116885519224, 10**10)),
             32: (F(20395134464, 10**10), F(175387385814, 10**10))}
RULE = ("exact radical comparison of clipped fixed-look upper limits and the same rational z_plus; "
        "cardinality-three hypervolume maximization; nonempty tie if accepted set is nonempty")
ALGORITHM_SCOPE = ("same parameter-independent action, stopping, recommendation and randomization kernels; "
                   "at most N raw calls, each full design at most once")
EXPECTED_IDENTITIES = [(w, n, rho) for w in range(4) for n in BUDGETS for rho in RHOS]
INPUTS = (
    FULL + "protocol.json", FULL + "results.json", FULL + "summary.json", FULL + "constants.json",
    INFO + "protocol.json", INFO + "point_quality.json", INFO + "quality_success_bounds.json",
    "reviews/constructive_attainment_output_independent_audit.json",
    "reviews/constructive_attainment_provenance_audit.json",
    "reviews/gaussian_information_capacity_output_independent_audit.json",
    "reviews/full_success_enclosure_derivation_specification.md",
    "reviews/full_recommendation_law_theorem.md",
    "research_v3/derive_full_success_enclosures.py", "research_v3/__init__.py",
)
ZERO_COUNTS = {"new_CDF_evaluations": 0, "production_integration_calls": 0,
               "independent_quadrature_calls": 0, "new_simulation_calls": 0,
               "observed_response_reads": 0, "replayed_response_calls": 0,
               "external_evaluation_calls": 0, "independent_confirmation_samples": 0}


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _fraction(value):
    if isinstance(value, F) or type(value) is int or isinstance(value, str):
        return F(value)
    raise TypeError("Scientific numeric inputs must be exact strings, integers, or Fractions")


def _pair(value):
    _require(isinstance(value, list) and len(value) == 2, "Expected a saved two-endpoint probability enclosure")
    left, right = map(_fraction, value)
    _require(0 <= left <= right <= 1, "Invalid saved probability enclosure")
    return left, right


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write(path, value):
    with path.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def _display(value, *, upper=False):
    value = _fraction(value)
    scaled = value * 10**9
    integer = -(-scaled.numerator // scaled.denominator) if upper else scaled.numerator // scaled.denominator
    text = f"{integer // 10**9}.{integer % 10**9:09d}"
    shown = F(text)
    _require(value <= shown < value + F(1, 10**9) if upper else value - F(1, 10**9) < shown <= value,
             "A nine-place display has the wrong rounding direction")
    return text


def _map(rows):
    result = {}
    for row in rows:
        _require(type(row["world"]) is int and type(row["budget"]) is int, "World and budget must be integer identities")
        key = row["world"], row["budget"], _fraction(row["rho"])
        _require(key not in result, "Duplicate quality identity")
        result[key] = row
    _require(set(result) == set(EXPECTED_IDENTITIES) and len(rows) == 48, "The complete 48 quality identities are required")
    return result


def _public_formula():
    # Independent exact transcription of the declared public 8-by-4 problem.
    means, scales, objectives = [], [], []
    for i in range(8):
        for j in range(4):
            u, r = F(i, 7), F(j, 3)
            means.append(-F(31, 50) - F(13, 100) * r + F(3, 50) * u)
            scales.append(F(53, 100) - F(9, 50) * u - F(2, 25) * r)
            objectives.append((F(1, 20) + F(3, 4) * u + F(3, 20) * r,
                               F(1, 20) + F(3, 4) * (1-u) + F(3, 20) * r))
    order = tuple(sorted(range(32), key=lambda key: (scales[key]**2, key)))
    precisions = {n: sum((1 / scales[key]**2 for key in order[:n]), F(0)) for n in BUDGETS}
    return means, scales, objectives, order, precisions


def _historical_sources(protocol, study):
    sources = []
    for relative, expected in protocol["source_hashes"].items():
        _require(not Path(relative).is_absolute() and (ROOT / relative).resolve().is_relative_to(ROOT), "Historical source leaves the workspace")
        original = ROOT / "outputs" / study / "source_snapshot" / relative
        if not original.is_file() or _sha(original) != expected:
            original = ROOT / relative
        _require(original.is_file() and _sha(original) == expected, f"No matching historical source: {study}/{relative}")
        sources.append({"study": study, "source_path": relative, "sha256": expected,
                        "origin": original.relative_to(ROOT).as_posix(),
                        "snapshot_path": f"source_snapshot/historical/{study}/{relative}"})
    return sources


def _validated_inputs():
    full_protocol, info_protocol = _read(ROOT / (FULL + "protocol.json")), _read(ROOT / (INFO + "protocol.json"))
    worlds = [list(map(str, pair)) for pair in WORLDS]
    means, scales, objectives, order, precisions = _public_formula()
    for protocol in (full_protocol, info_protocol):
        _require(protocol["source_worlds"] == worlds and protocol["budgets"] == list(BUDGETS), "World or budget scope differs")
        _require(protocol["capacity"] == 3 and _fraction(protocol["beta"]) == BETA, "Chance requirement or capacity differs")
    _require(full_protocol["theta_bounds"] == DOMAIN["theta_bounds"] and full_protocol["variance_multiplier_bounds"] == DOMAIN["variance_multiplier_bounds"] and info_protocol["public_domain"] == DOMAIN, "Public parameter domains differ")
    _require(list(map(_fraction, full_protocol["relative_targets"])) == list(RHOS) and list(map(_fraction, info_protocol["relative_quality_targets"])) == list(RHOS), "Relative-quality grid differs")
    _require(full_protocol["sampling_order"] == list(order) and full_protocol["actual_decision"] == RULE, "The fixed order or decision rule differs")
    _require(info_protocol["algorithm_scope"] == ALGORITHM_SCOPE, "The information bound uses another observation/algorithm class")
    _require(_fraction(full_protocol["single_look_one_sided_error"]) == DELTA / 2 and _fraction(full_protocol["single_look_joint_error_bound"]) == DELTA and _fraction(info_protocol["error_probability"]) == DELTA, "Error allocations differ")
    _require(_fraction(full_protocol["z_plus"]) == Z_PLUS and full_protocol["critical_degrees"] == [11, 23, 31], "Terminal constants differ")
    for rel in ("research_v3/location_scale_problem.py", "research_v3/continuous_quality_bounds.py", "research_v3/certified_numeric.py"):
        _require(full_protocol["source_hashes"][rel] == info_protocol["source_hashes"][rel], "The old model, objectives, or numerical definitions differ")
    for rel in ("research_v3/location_scale_problem.py", "research_v3/fixed_look_attainment_decision.py", "research_v3/attainment_distributions.py", "research_v3/continuous_quality_bounds.py"):
        _require(_sha(ROOT / rel) == full_protocol["source_hashes"][rel], "Current rule/model requires a separate equivalence review")
    for rel in (INFO + "point_quality.json", INFO + "quality_success_bounds.json"):
        _require(_sha(ROOT / rel) == full_protocol["source_hashes"][rel], "The previously paired information input changed")
    constants = _read(ROOT / (FULL + "constants.json"))
    _require(set(constants) == {"11", "23", "31"}, "Incomplete terminal constants")
    for n in BUDGETS:
        row, (t, c) = constants[str(n-1)], CRITICALS[n]
        _require(row["sample_size"] == n and row["degrees_of_freedom"] == n-1, "Critical-value identity differs")
        _require(_fraction(row["student_upper_critical"]) == t and _fraction(row["chi_square_lower_critical"]) == c and _fraction(row["z_plus"]) == Z_PLUS, "Critical values differ")
        _require(_fraction(row["one_sided_error_allocation"]) == DELTA/2 and _fraction(row["fixed_look_joint_error_bound"]) == DELTA, "Saved critical error allocation differs")
        _require(_pair(row["student_cdf_interval"])[0] >= 1-DELTA/2 and _pair(row["chi_square_cdf_interval"])[1] <= DELTA/2 and _pair(row["z_plus_cdf_interval"])[0] >= BETA, "Previously saved critical enclosures do not prove the needed directions")
    point_rows = _read(ROOT / (INFO + "point_quality.json"))["source_worlds"]
    _require([row["world"] for row in point_rows] == list(range(4)), "Incomplete point optima")
    h0 = {}
    for world, row in enumerate(point_rows):
        quality = row["quality"]
        _require(row["parameter"] == worlds[world] and quality["domain"] == DOMAIN and quality["reference"] == ["1", "1"] and quality["capacity"] == 3 and _fraction(quality["beta"]) == BETA, "Source optimum geometry differs")
        lo, hi = _fraction(quality["cover_optimum_lower_bound_exact"]), _fraction(quality["quality_upper_bound_exact"])
        _require(0 < lo == hi <= 1 and quality["box_count"] == 1, "The same positive true H0 must be resolved at each source singleton")
        corners = quality["corner_bounds"]
        _require(len(corners) == 1 and (_fraction(corners[0]["theta"]), _fraction(corners[0]["variance_multiplier"])) == WORLDS[world], "A point-quality record is not the exact source singleton")
        _require(corners[0]["proven_feasible_keys"] == corners[0]["possibly_feasible_keys"] and _fraction(corners[0]["optimum_lower_exact"]) == lo == _fraction(corners[0]["optimum_upper_exact"]), "The saved singleton optimum remains unresolved")
        h0[world] = lo
    all_full = _read(ROOT / (FULL + "results.json"))
    _require(len(all_full) == 60, "Require all 60 historical records")
    quality_rows = [row for row in all_full if row["kind"] == "quality"]
    nonempty_rows = [row for row in all_full if row["kind"] == "nonempty"]
    _require(len(nonempty_rows) == 12 and {(r["world"], r["budget"]) for r in nonempty_rows} == {(w, n) for w in range(4) for n in BUDGETS} and all(r["rho"] is None for r in nonempty_rows), "The preserved 12 nonempty identities differ")
    full, info = _map(quality_rows), _map(_read(ROOT / (INFO + "quality_success_bounds.json")))
    summary = _read(ROOT / (FULL + "summary.json"))
    _require(summary["rows"] == 60 and summary["quality_rows"] == 48 and summary["nonempty_rows"] == 12 and summary["results_sha256"] == _sha(ROOT / (FULL + "results.json")), "Historical summary/result identity mismatch")
    audited = _read(ROOT / "reviews/constructive_attainment_output_independent_audit.json")
    provenance = _read(ROOT / "reviews/constructive_attainment_provenance_audit.json")
    _require(audited["status"] == provenance["status"] == "passed", "The historical coverage analysis lacks a passed independent audit")
    _require(audited["observed_results_sha256"] == provenance["result_sha256"] == summary["results_sha256"] and audited["observed_protocol_sha256"] == provenance["protocol_sha256"] == _sha(ROOT / (FULL + "protocol.json")), "Historical independent audit refers to other inputs")
    info_audit = _read(ROOT / "reviews/gaussian_information_capacity_output_independent_audit.json")
    _require(info_audit["all_48_quality_rows_and_12_common_rows_present_and_minimum_upper_candidates_checked"] is True and info_audit["all_quality_witnesses_pass_strict_upper_less_than_target"] is True and info_audit["all_nontrivial_inverse_upper_endpoints_certified_by_independent_rational_log_series"] is True, "Saved information audit is incomplete")
    for world, n, rho in EXPECTED_IDENTITIES:
        old, kl = full[world, n, rho], info[world, n, rho]
        _require(old["source_parameter"] == kl["source_parameter"] == worlds[world], "Paired source parameter mismatch")
        _require(_fraction(old["h0_upper_exact"]) == h0[world] == _fraction(kl["source_optimum_lower_exact"]), "The two geometric events use different H0")
        _require(_fraction(old["geometric_threshold_exact"]) == rho*h0[world] == _fraction(kl["geometric_threshold_exact"]), "Quality event thresholds differ")
        keys = old["sampling_keys"]
        _require(len(keys) == len(set(keys)) == n and all(type(k) is int and 0 <= k < 32 for k in keys) and tuple(keys) == order[:n], "Raw-design uniqueness, budget, or order differs")
        _require(_fraction(old["precision"]) == precisions[n] and old["constants_key"] == str(n-1), "Precision or terminal constants differ")
        lo, hi = _pair(old["coverage_event_probability_interval"])
        uk = _fraction(kl["inversion"]["success_probability_upper_exact"])
        _require(0 <= lo <= uk <= 1 and _fraction(old["information_success_upper"]) == uk and _fraction(old["safe_event_success_lower"]) == lo and _fraction(old["integral_width_exact"]) == hi-lo and _fraction(old["attainability_gap"]) == uk-lo, "Saved coverage/information arithmetic disagrees")
        _require(old["converged"] is True and hi-lo <= _fraction(full_protocol["absolute_probability_tolerance"]), "Historical quality enclosure is not marked complete at its declared precision")
        if kl["selected_candidate_index"] is not None:
            _require(type(kl["selected_candidate_index"]) is int and 0 <= kl["selected_candidate_index"] < 81 and _fraction(kl["alternative_quality_upper_exact"]) < rho*h0[world], "The selected information witness lacks strict separation")
            capacity = kl["capacity"]
            _require(capacity["budget"] == n and capacity["source_parameter"] == worlds[world] and capacity["largest_information_design_keys"] == keys and _fraction(capacity["top_precision_sum_exact"]) == precisions[n] and capacity["kl_direction"] == "source_to_alternative", "The information budget or direction differs")
    history = _historical_sources(full_protocol, "constructive_attainment_diagnostic") + _historical_sources(info_protocol, "gaussian_information_capacity_diagnostic")
    return full, info, all_full, history, {
        "status": "passed", "historical_rows": 60, "quality_rows": 48, "excluded_nonempty_rows": 12,
        "source_H0_exact": {str(w): str(h0[w]) for w in range(4)}, "sampling_order": list(order),
        "precision_by_budget_exact": {str(n): str(precisions[n]) for n in BUDGETS},
        "public_means": list(map(str, means)), "public_scales": list(map(str, scales)),
        "public_objectives": [list(map(str, pair)) for pair in objectives],
        "saved_constant_CDF_directions_checked_without_recomputation": True,
        "historical_snapshot_records": len(history), "checks_scope": "Exact identities, saved enclosure directions, audited source hashes; no CDF or integral computation", **ZERO_COUNTS,
    }


def run(output):
    output = Path(output).resolve()
    _require(output.is_relative_to((ROOT / "outputs").resolve()) and output != (ROOT / "outputs").resolve(), "Choose a new child directory within research outputs")
    if output.exists():
        raise FileExistsError("Existing derived or historical results cannot be overwritten")
    started = time.perf_counter_ns()
    full, info, all_full, history, validation = _validated_inputs()
    print("All 60 historical / 48 quality / 48 information inputs passed exact preflight; zero CDF or integral calls.", flush=True)
    output.mkdir(parents=True)
    source_hashes, manifest = {}, []
    for relative in INPUTS:
        original = ROOT / relative
        target_relative = "source_snapshot/current/" + relative
        target = output / target_relative
        target.parent.mkdir(parents=True, exist_ok=True)
        data = original.read_bytes()
        target.write_bytes(data)
        source_hashes[relative] = hashlib.sha256(data).hexdigest()
        manifest.append({"source_path": relative, "snapshot_path": target_relative, "sha256": source_hashes[relative]})
    for record in history:
        target = output / record["snapshot_path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT / record["origin"]).read_bytes())
        _require(_sha(target) == record["sha256"], "Historical snapshot copy changed")
    _write(output / "source_manifest.json", {"current": manifest, "historical": history})
    _write(output / "input_validation.json", validation)
    protocol = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(), "analysis": "Exact derivation of fixed-rule actual safe-quality success enclosures",
        "source_worlds": [list(map(str, pair)) for pair in WORLDS], "budgets": list(BUDGETS), "rhos": list(map(str, RHOS)),
        "expected_rows": 48, "row_order": "world,budget,rho", "public_domain": DOMAIN, "beta": str(BETA), "capacity": 3,
        "delta_exact": str(DELTA), "one_sided_error_exact": str(DELTA/2), "actual_decision": RULE,
        "formula": "[I_L,min(1,I_U+1/20,U_KL)]", "all_ties_preserved": True, "display": "nine decimal places; lower down, upper up; exact direction checks",
        "source_hashes": source_hashes, "source_snapshot_current_prefix": "source_snapshot/current/", "source_manifest_sha256": _sha(output / "source_manifest.json"),
        "input_validation_sha256": _sha(output / "input_validation.json"),
        "scope": "The new upper bounds this specified fixed rule, not the entire algorithm class. No complete output-distribution integral is evaluated.",
        "eta": None, "new_statistical_samples": 0, "production_mathematics_imported": False,
        "environment": {"python": sys.version, "executable": sys.executable, "platform": platform.platform()}, **ZERO_COUNTS,
    }
    _write(output / "protocol.json", protocol)
    _write(output / "execution_start.json", {"event": "validated_inputs_protocol_and_sources_saved_before_endpoint_derivation",
        "protocol_sha256": _sha(output / "protocol.json"), "input_validation_sha256": _sha(output / "input_validation.json"), **ZERO_COUNTS})
    rows = []
    for world, n, rho in EXPECTED_IDENTITIES:
        old, kl = full[world, n, rho], info[world, n, rho]
        lo, hi = _pair(old["coverage_event_probability_interval"])
        uk = _fraction(kl["inversion"]["success_probability_upper_exact"])
        candidates = {"one": F(1), "coverage_plus_delta": hi+DELTA, "information": uk}
        upper = min(candidates.values())
        _require(lo <= upper, "The specified rule's lower bound exceeds a paired valid upper bound")
        active = [key for key, value in candidates.items() if value == upper]
        rows.append({"world": world, "budget": n, "rho": str(rho), "source_parameter": old["source_parameter"],
            "H0_exact": old["h0_upper_exact"], "geometric_threshold_exact": old["geometric_threshold_exact"],
            "sampling_keys": old["sampling_keys"], "precision_exact": old["precision"],
            "coverage_event_interval": [str(lo), str(hi)], "delta_exact": str(DELTA), "information_upper_exact": str(uk),
            "upper_candidates_exact": {key: str(value) for key, value in candidates.items()}, "active_upper_candidates": active,
            "actual_safe_quality_success_interval": [str(lo), str(upper)], "interval_width_exact": str(upper-lo),
            "coverage_numerical_width_exact": str(hi-lo), "tightening_from_information_exact": str(uk-upper),
            "display_9digits": {"lower": _display(lo), "upper": _display(upper, upper=True)},
            "source_refs": {"coverage_results": FULL+"results.json", "coverage_results_sha256": source_hashes[FULL+"results.json"],
                "coverage_integral_id": old["integral_id"], "coverage_integral_path": FULL+old["integral_path"],
                "information_results": INFO+"quality_success_bounds.json", "information_results_sha256": source_hashes[INFO+"quality_success_bounds.json"]},
            "scope": "Actual safe-quality success of the specified fixed-look rule only; no point estimate or new trial", **ZERO_COUNTS})
    _write(output / "results.json", rows)
    uppers = [F(row["actual_safe_quality_success_interval"][1]) for row in rows]
    lowers = [F(row["actual_safe_quality_success_interval"][0]) for row in rows]
    widths = [F(row["interval_width_exact"]) for row in rows]
    tightenings = [F(row["tightening_from_information_exact"]) for row in rows]
    counts = Counter(name for row in rows for name in row["active_upper_candidates"])
    summary = {"rows": 48, "preserved_historical_rows": len(all_full), "excluded_nonempty_rows": 12,
        "strictly_tightened_information_rows": sum(value > 0 for value in tightenings),
        "active_upper_candidate_counts_including_ties": dict(counts), "tied_upper_candidate_rows": sum(len(row["active_upper_candidates"]) > 1 for row in rows),
        "minimum_lower_exact": str(min(lowers)), "maximum_upper_exact": str(max(uppers)),
        "minimum_width_exact": str(min(widths)), "maximum_width_exact": str(max(widths)),
        "minimum_tightening_exact": str(min(tightenings)), "maximum_tightening_exact": str(max(tightenings)),
        "range_display_9digits": [_display(min(lowers)), _display(max(uppers), upper=True)],
        "maximum_width_display_upper_9digits": _display(max(widths), upper=True),
        "maximum_tightening_display_lower_9digits": _display(max(tightenings)),
        "all48_display_directions_exactly_verified": True, "new_statistical_samples": 0,
        "results_sha256": _sha(output / "results.json"), "protocol_sha256": _sha(output / "protocol.json"),
        "elapsed_seconds_exact": str(F(time.perf_counter_ns()-started, 10**9)),
        "scope": "Exact postprocessing of existing mathematical enclosures for one fixed rule. Not an algorithm improvement or complete-distribution integration.", **ZERO_COUNTS}
    _write(output / "summary.json", summary)
    lines = ["# Derived success enclosures for the specified fixed rule", "",
        "All 48 quality identities are retained. Twelve old nonempty-only records remain preserved in the complete source copy and are excluded from this derivation.",
        "Each interval is [I_L,min(1,I_U+1/20,U_KL)]. Its upper endpoint applies to this specified fixed rule; it is not an upper bound for the entire algorithm class.",
        "No CDF, integral, independent quadrature, simulation, replay, external evaluation, or confirmation sample was computed. No eta was selected.", "",
        "| World | N | rho | Success lower (down) | Success upper (up) | Active upper source |",
        "|---:|---:|---:|---:|---:|---|"]
    for row in rows:
        lines.append(f"| {row['world']} | {row['budget']} | {row['rho']} | {row['display_9digits']['lower']} | {row['display_9digits']['upper']} | {', '.join(row['active_upper_candidates'])} |")
    lines += ["", f"Strict tightening relative to the saved information bound: {summary['strictly_tightened_information_rows']}/48 rows.",
        f"Across all identities the outward nine-place range is [{summary['range_display_9digits'][0]},{summary['range_display_9digits'][1]}]; this is not a common confidence interval.",
        f"Maximum exact width is bounded above by {summary['maximum_width_display_upper_9digits']}; it includes the old integral enclosure error and is not identically 0.05.",
        "The calculation sharpens characterization of the unchanged rule. It neither strengthens the method nor produces empirical success-rate estimates or independent samples.", ""]
    with (output / "REPORT.md").open("x", encoding="utf-8") as handle:
        handle.write("\n".join(lines))
    _write(output / "completion.json", {"event": "all_48_results_saved", "results_sha256": summary["results_sha256"],
        "summary_sha256": _sha(output / "summary.json"), "report_sha256": _sha(output / "REPORT.md"), **ZERO_COUNTS})
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "outputs/full_success_enclosure_derivation")
    run(parser.parse_args().output)
