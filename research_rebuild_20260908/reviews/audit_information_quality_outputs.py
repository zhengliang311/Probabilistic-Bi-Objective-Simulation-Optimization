"""Independent fixed-problem arithmetic check; no simulation or production imports.

CDF comparisons use a 100-digit independent reference, not an interval proof.
All portfolio values and subsequent ratio/target comparisons use Fraction.
"""
from __future__ import annotations

import argparse
from fractions import Fraction as F
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

import mpmath as mp


def public_problem():
    means, scales, objectives = [], [], []
    for i in range(8):
        for j in range(4):
            u, r = F(i, 7), F(j, 3)
            means.append(-F(31, 50)-F(13, 100)*r+F(3, 50)*u)
            scales.append(F(53, 100)-F(9, 50)*u-F(2, 25)*r)
            objectives.append((F(1, 20)+F(3, 4)*u+F(3, 20)*r,
                               F(1, 20)+F(3, 4)*(1-u)+F(3, 20)*r))
    return tuple(means), tuple(scales), tuple(objectives)


def exact_hv(objectives, keys):
    result = F(0)
    for size in range(1, len(keys)+1):
        for subset in combinations(keys, size):
            result += (-1)**(size+1) * (1-max(objectives[k][0] for k in subset)) * (1-max(objectives[k][1] for k in subset))
    return result


def numeric(value):
    value = F(value)
    return mp.mpf(value.numerator)/value.denominator


def records(value):
    if isinstance(value, dict):
        if "quality_upper_bound_exact" in value and "corner_bounds" in value:
            yield value
        else:
            for child in value.values():
                yield from records(child)
    elif isinstance(value, list):
        for child in value:
            yield from records(child)


def audit(path, expected):
    mp.mp.dps = 100
    payload = path.read_bytes()
    full_payload = json.loads(payload)
    rows = list(records(full_payload))
    assert len(rows) == expected, (len(rows), expected)
    means, scales, objectives = public_problem()
    portfolios = [(F(0), 0, ())]
    for size in (1, 2, 3):
        for keys in combinations(range(32), size):
            portfolios.append((exact_hv(objectives, keys), sum(1 << key for key in keys), keys))
    portfolios.sort(key=lambda item: (-item[0], item[2]))
    cache = {}

    def best(keys, capacity):
        mask = sum(1 << key for key in keys)
        identity = mask, capacity
        if identity not in cache:
            cache[identity] = next(value for value, chosen, subset in portfolios if len(subset) <= capacity and chosen & mask == chosen)
        return cache[identity]

    counts = {"records": 0, "nonempty_covers": 0, "empty_covers": 0,
              "corner_design_cdf_references": 0, "corner_optimizations": 0,
              "safe_recommendations": 0, "uncertified_recommendations": 0,
              "relative_targets_met": 0, "additive_targets_met": 0}
    for row in rows:
        counts["records"] += 1
        if not row["box_count"]:
            counts["empty_covers"] += 1
            assert row["quality_upper_bound_exact"] is None
            assert row["relative_quality_lower_bound_exact"] is None
            assert row["additive_regret_upper_bound_exact"] is None
            assert not row["target_relative_met"] and not row["target_additive_met"]
            continue
        counts["nonempty_covers"] += 1
        beta, capacity = F(row["beta"]), row["capacity"]
        assert beta == F(9, 10) and capacity == 3
        lower, upper = F(0), F(0)
        corners = row["corner_bounds"]
        assert len(corners) == row["nondominated_lower_corners"]
        for index, corner in enumerate(corners):
            theta, variance = F(corner["theta"]), F(corner["variance_multiplier"])
            for other_index, other in enumerate(corners):
                if index != other_index:
                    assert not (F(other["theta"]) <= theta and F(other["variance_multiplier"]) <= variance)
            proven, possible, uncertain = [], [], []
            classifications = corner["design_classifications"]
            assert sorted(item["key"] for item in classifications) == list(range(32))
            for item in classifications:
                key = item["key"]
                z = numeric(-means[key]-theta)/(numeric(scales[key])*mp.sqrt(numeric(variance)))
                probability = mp.erfc(-z/mp.sqrt(2))/2
                lo, hi = map(F, item["probability_interval"])
                assert numeric(lo) <= probability <= numeric(hi), (index, key, lo, probability, hi)
                counts["corner_design_cdf_references"] += 1
                if lo >= beta:
                    label = "proven_feasible"
                    proven.append(key)
                    possible.append(key)
                elif hi < beta:
                    label = "proven_infeasible"
                else:
                    label = "undetermined_included_in_upper"
                    possible.append(key)
                    uncertain.append(key)
                assert item["classification"] == label
            assert sorted(proven) == sorted(corner["proven_feasible_keys"])
            assert sorted(possible) == sorted(corner["possibly_feasible_keys"])
            assert sorted(uncertain) == sorted(corner["undetermined_keys"])
            low_value, high_value = best(proven, capacity), best(possible, capacity)
            assert low_value == F(corner["optimum_lower_exact"])
            assert high_value == F(corner["optimum_upper_exact"])
            assert exact_hv(objectives, tuple(corner["lower_optimizer_keys"])) == low_value
            assert exact_hv(objectives, tuple(corner["upper_optimizer_keys"])) == high_value
            assert set(corner["lower_optimizer_keys"]) <= set(proven)
            assert set(corner["upper_optimizer_keys"]) <= set(possible)
            lower, upper = max(lower, low_value), max(upper, high_value)
            counts["corner_optimizations"] += 2
        assert lower == F(row["cover_optimum_lower_bound_exact"])
        assert upper == F(row["quality_upper_bound_exact"])
        assert upper-lower == F(row["corner_classification_width_exact"])
        keys = tuple(row["recommendation_keys"])
        assert len(keys) == len(set(keys)) and len(keys) <= capacity
        actual = exact_hv(objectives, keys)
        assert actual == F(row["recommendation_hypervolume_exact"])
        reported_bounds = row["recommendation_probability_lower_bounds"]
        assert sorted(item["key"] for item in reported_bounds) == sorted(keys)
        safe = all(F(item["probability_lower_bound"]) >= beta for item in reported_bounds)
        assert safe == row["recommendation_certified_feasible_on_cover"]
        for item in reported_bounds:
            signed = F(item["worst_signed_square"])
            z = mp.sqrt(numeric(abs(signed))) * (-1 if signed < 0 else 1)
            probability = mp.erfc(-z/mp.sqrt(2))/2
            assert numeric(F(item["probability_lower_bound"])) <= probability
        if safe:
            counts["safe_recommendations"] += 1
            assert actual <= upper
            assert upper-actual == F(row["additive_regret_upper_bound_exact"])
            if upper:
                assert actual/upper == F(row["relative_quality_lower_bound_exact"])
            else:
                assert row["relative_quality_lower_bound_exact"] is None
            relative = row["target_relative"]
            additive = row["target_additive"]
            assert row["target_relative_met"] == bool(upper and relative is not None and actual >= F(relative)*upper)
            assert row["target_additive_met"] == bool(additive is not None and upper-actual <= F(additive))
        else:
            counts["uncertified_recommendations"] += 1
            assert row["additive_regret_upper_bound_exact"] is None
            assert row["relative_quality_lower_bound_exact"] is None
            assert not row["target_relative_met"] and not row["target_additive_met"]
        counts["relative_targets_met"] += row["target_relative_met"]
        counts["additive_targets_met"] += row["target_additive_met"]
    source_checks = None
    if isinstance(full_payload, list) and all(isinstance(item, dict) and "quality_bound" in item for item in full_payload):
        expected_ids = {(method, f"world{world}_{policy}_seed{seed}", budget)
                        for method in ("original", "mixture", "baseline") for world in range(4)
                        for policy in ("uniform_without_replacement", "known_precision_order")
                        for seed in range(4) for budget in (12, 24)}
        assert {(item["method"], item["run_id"], item["budget"]) for item in full_payload} == expected_ids
        assert len(full_payload) == len(expected_ids)
        root = path.resolve().parents[2]
        prefixes = {}
        target_counts = {method: {str(target): 0 for target in (F(1, 2), F(4, 5), F(9, 10), F(1))}
                         for method in ("original", "mixture", "baseline")}
        for item in full_payload:
            source = (Path(item["source_experiment"])/item["source_relative_path"]).resolve()
            assert source.is_relative_to(root/"outputs")
            raw = source.read_bytes()
            assert sha256(raw).hexdigest() == item["input_recommendation_sha256"]
            original = json.loads(raw)
            assert original["recommendation"] == item["input_recommendation"]
            assert original["online_keys"] == item["online_keys"]
            assert original["run_id"] == item["run_id"] and original["budget"] == item["budget"]
            state = original["terminal_state"]
            boxes = state.get("outer_boxes")
            if boxes is None:
                rectangle = state["outer_rectangle"]
                boxes = [] if rectangle is None else [rectangle]
            assert boxes == item["input_outer_boxes"]
            bound = item["quality_bound"]
            assert len(boxes) == bound["box_count"]
            raw_corners = {(F(box["theta_bounds"][0]), F(box["variance_multiplier_bounds"][0])) for box in boxes}
            frontier = {corner for corner in raw_corners if not any(other != corner and other[0] <= corner[0] and other[1] <= corner[1] for other in raw_corners)}
            reported = {(F(corner["theta"]), F(corner["variance_multiplier"])) for corner in bound["corner_bounds"]}
            assert frontier == reported
            assert len(raw_corners) == bound["unique_lower_corners"]
            assert len(raw_corners)-len(frontier) == bound["dominated_lower_corners_removed"]
            assert len(item["online_keys"]) == len(set(item["online_keys"])) == item["budget"]
            prefixes[item["method"], item["run_id"], item["budget"]] = item["online_keys"]
            for entry in bound["recommendation_probability_lower_bounds"]:
                key = entry["key"]
                arguments = []
                for box in boxes:
                    margin = -means[key]-F(box["theta_bounds"][1])
                    variance = F(box["variance_multiplier_bounds"][1 if margin >= 0 else 0])
                    arguments.append((1 if margin >= 0 else -1)*margin**2/(variance*scales[key]**2))
                assert min(arguments) == F(entry["worst_signed_square"])
            ratio = bound["relative_quality_lower_bound_exact"]
            for target, flag in item["relative_targets_met"].items():
                assert flag == (ratio is not None and F(ratio) >= F(target))
                target_counts[item["method"]][target] += flag
        for method, run_id, budget in prefixes:
            if budget == 12:
                assert prefixes[method, run_id, 12] == prefixes[method, run_id, 24][:12]
            assert prefixes[method, run_id, budget] == prefixes["original", run_id, budget]
        events = [json.loads(line) for line in path.with_name("execution_events.jsonl").read_text(encoding="utf-8").splitlines()]
        assert [entry["state"] for entry in events] == ["quality_record_frozen"]*192+["all_quality_records_frozen"]+["original_evaluation_read"]*2
        for event in events[:192]:
            saved = path.parent/event["relative_path"]
            assert sha256(saved.read_bytes()).hexdigest() == event["sha256"]
        assert events[192]["sha256"] == sha256(payload).hexdigest()
        protocol = json.loads(path.with_name("protocol.json").read_text(encoding="utf-8"))
        assert sha256(path.with_name("study_specification.md").read_bytes()).hexdigest() == protocol["study_specification_sha256"]
        for name, digest in protocol["source_hashes"].items():
            assert sha256((path.parent/"source_snapshot"/name).read_bytes()).hexdigest() == digest
        actual_rows = json.loads(path.with_name("run_results.json").read_text(encoding="utf-8"))
        originals = {(item["method"], item["run_id"], item["budget"]): item for item in full_payload}
        anchor_parameters = ((F(-1, 20), F(3, 5)), (F(-1, 20), F(7, 5)),
                             (F(1, 5), F(3, 5)), (F(1, 5), F(7, 5)))
        truth = {}
        for world, (theta, variance) in enumerate(anchor_parameters):
            feasible = []
            for key in range(32):
                z = numeric(-means[key]-theta)/(numeric(scales[key])*mp.sqrt(numeric(variance)))
                probability = mp.erfc(-z/mp.sqrt(2))/2
                assert abs(probability-mp.mpf('.9')) > mp.mpf('1e-60')
                if probability >= mp.mpf('.9'):
                    feasible.append(key)
            truth[world] = set(feasible), best(feasible, 3)
        cover_failures = []
        assert len(actual_rows) == 192
        assert {(item["method"], item["run_id"], item["budget"]) for item in actual_rows} == expected_ids
        for item in actual_rows:
            original = originals[item["method"], item["run_id"], item["budget"]]
            assert item["quality_bound"] == original["quality_bound"]
            theta, variance = anchor_parameters[item["world_index"]]
            contained = any(F(box["theta_bounds"][0]) <= theta <= F(box["theta_bounds"][1])
                            and F(box["variance_multiplier_bounds"][0]) <= variance <= F(box["variance_multiplier_bounds"][1])
                            for box in original["input_outer_boxes"])
            assert (not contained) == item["cover_excludes_truth"]
            if not contained:
                cover_failures.append([item["method"], item["run_id"], item["budget"]])
            feasible, oracle = truth[item["world_index"]]
            keys = tuple(original["input_recommendation"]["keys"])
            hv = exact_hv(objectives, tuple(key for key in keys if key in feasible))
            upper = F(item["quality_bound"]["quality_upper_bound_exact"])
            ratio = F(item["quality_bound"]["relative_quality_lower_bound_exact"])
            regret = F(item["quality_bound"]["additive_regret_upper_bound_exact"])
            assert oracle == F(item["true_optimal_hypervolume_exact"])
            assert hv == F(item["true_feasible_recommendation_hypervolume_exact"])
            assert oracle-hv == F(item["actual_regret_exact"])
            assert hv/oracle == F(item["actual_relative_quality_exact"])
            assert item["recommendation_unsafe"] == any(key not in feasible for key in keys)
            assert item["upper_bound_below_true_optimum"] == (upper < oracle)
            assert item["reported_relative_bound_violated"] == (ratio > hv/oracle)
            assert item["reported_additive_bound_violated"] == (regret < oracle-hv)
        summary = json.loads(path.with_name("summary.json").read_text(encoding="utf-8"))
        for group in summary["groups"]:
            selected = [item for item in actual_rows if (item["method"], item["policy"], item["budget"]) == (group["method"], group["policy"], group["budget"])]
            assert len(selected) == group["rows"] == 16
            ratios = [F(item["quality_bound"]["relative_quality_lower_bound_exact"]) for item in selected]
            assert sum(ratios)/len(ratios) == F(group["mean_defined_relative_quality_exact"])
            for target, total in group["relative_target_counts"].items():
                assert total == sum(value >= F(target) for value in ratios)
            for flag in ("cover_excludes_truth", "recommendation_unsafe", "upper_bound_below_true_optimum", "reported_relative_bound_violated", "reported_additive_bound_violated"):
                assert group[flag] == sum(item[flag] for item in selected)
        source_checks = {"input_snapshots_and_hashes": 192, "all_original_corners_checked": True,
                         "actual_cover_safety_arguments_rederived": True, "paired_nested_prefixes_checked": True,
                         "pre_truth_event_order_checked": True, "group_reaggregations": len(summary["groups"]),
                         "method_relative_target_counts": target_counts, "retained_cover_failure_records": cover_failures,
                         "independent_truth_classification": "100-digit reference at all 128 anchor-design probabilities; exact portfolio enumeration"}
    return {"passed": True, "source": str(path.resolve()), "source_sha256": sha256(payload).hexdigest(),
            "new_raw_simulation_calls": 0, "production_modules_imported": [],
            "portfolio_subsets_independently_enumerated": len(portfolios),
            "unique_set_capacity_optimizations": len(cache), "counts": counts, "full_record_checks": source_checks,
            "cdf_scope": "Independent 100-digit mpmath cross-check; not a new reliable-arithmetic proof",
            "remaining_scope": "Execution order also supported by independent read of runner source; source-model validity and ideal Gaussian assumptions remain conditional"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--expected-records", type=int, default=192)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Use a new independent-check output path")
    result = audit(args.source, args.expected_records)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
