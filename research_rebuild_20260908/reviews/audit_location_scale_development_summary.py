"""Independent aggregation of saved event records; no simulator or model imports."""
from collections import Counter, defaultdict
from fractions import Fraction as F
from pathlib import Path
from statistics import mean
import hashlib
import json

BASE = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    sources = [BASE / "outputs" / name for name in (
        "location_scale_smoke", "location_scale_development_additional_seeds")]
    target = read(BASE / "outputs/location_scale_development_summary/summary.json")
    all_rows, all_completed, scenario_values, source_checks = [], [], {}, []
    protocols, source_seed_sets, run_blocks = [], [], []
    total_charged = 0
    for source in sources:
        rows, protocol, summary = (read(source / name) for name in
                                   ("run_results.json", "protocol.json", "summary.json"))
        protocols.append(protocol)
        seed_set = {row["seed"] for row in rows}
        source_seed_sets.append(seed_set)
        by_run = defaultdict(dict)
        for row in rows:
            assert row["budget"] not in by_run[row["run_id"]]
            by_run[row["run_id"]][row["budget"]] = row
        run_blocks.append(set(by_run))
        records = defaultdict(dict)
        state_counts, source_scenarios = Counter(), set()
        with (source / "execution_events.jsonl").open(encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, 1):
                event = json.loads(line)
                state_counts[event["state"]] += 1
                if event["state"] == "recommendation_frozen":
                    path = source / event["relative_path"]
                    assert digest(path) == event["sha256"]
                    row = by_run[event["run_id"]][event["budget"]]
                    assert row["recommendation_sha256"] == event["sha256"]
                    frozen = read(path)
                    assert frozen["recommendation"] == row["recommendation"]
                    assert frozen["online_keys"] == row["online_keys"]
                    continue
                token = event["run_id"], event["iteration"]
                assert event["state"] not in records[token]
                records[token][event["state"]] = (line_number, event)
                if event["state"] == "online_reserved":
                    total_charged += event["charged_trajectory_calls"]
                if event["state"] == "online_completed":
                    row = by_run[event["run_id"]][24]
                    scenario = row["world_index"], row["seed"], event["key"]
                    source_scenarios.add(scenario)
                    if scenario in scenario_values:
                        assert scenario_values[scenario] == event["returned_response_exact"]
                    else:
                        scenario_values[scenario] = event["returned_response_exact"]
                    all_completed.append((scenario, event["run_id"], event["key"]))
        for token, events in records.items():
            assert set(events) == {"online_reserved", "online_completed", "inference_updated"}
            reserved, completed, updated = (events[name] for name in
                ("online_reserved", "online_completed", "inference_updated"))
            assert reserved[0] < completed[0] < updated[0]
            assert reserved[1]["key"] == completed[1]["key"] == updated[1]["key"]
            assert reserved[1]["pre_response_prediction"] == updated[1]["prediction"]
            assert completed[1]["returned_response_exact"] == updated[1]["response"]["returned_response_exact"]
            true = F(completed[1]["returned_response_exact"])
            mid, rad = F(completed[1]["midpoint"]), F(completed[1]["radius"])
            assert mid-rad <= true <= mid+rad
        for run_id, budgets in by_run.items():
            assert set(budgets) == {12, 24}
            keys = [records[run_id, iteration]["online_completed"][1]["key"] for iteration in range(1, 25)]
            assert len(set(keys)) == 24
            assert budgets[12]["online_keys"] == keys[:12]
            assert budgets[24]["online_keys"] == keys
        assert state_counts["online_reserved"] == state_counts["online_completed"] == len(by_run)*24
        assert state_counts["online_reserved"] == summary["counts"]["online_reserved"]
        assert state_counts["online_completed"] == summary["counts"]["online_completed"]
        assert len(source_scenarios) == summary["unique_generated_online_scenarios"]
        assert summary["counts"]["independent_evaluation_calls"] == 0
        for name, recorded in summary["source_hashes"].items():
            assert digest(source / "source_snapshot" / name) == recorded
        assert digest(source / "protocol.json") == summary["protocol_sha256"]
        source_checks.append({"source": source.name, "seeds": sorted(seed_set), "runs": len(by_run),
                              "nested_rows": len(rows), "event_counts": dict(state_counts),
                              "unique_scenarios": len(source_scenarios),
                              "results_sha256": digest(source / "run_results.json")})
        all_rows.extend(rows)
    assert not source_seed_sets[0] & source_seed_sets[1]
    assert not run_blocks[0] & run_blocks[1]
    for key in ("public_problem", "worlds", "policies", "nested_budgets", "learner_parameters",
                "quantization_resolution", "sampling_order_seed", "raw_sampler_seed"):
        assert protocols[0][key] == protocols[1][key]
    for name in ("location_scale_reference.py", "location_scale_problem.py", "certified_numeric.py",
                 "run_continuous_reference.py", "continuous_reference.py"):
        assert protocols[0]["source_hashes"][name] == protocols[1]["source_hashes"][name]
    assert total_charged == len(all_completed) == target["online_trajectory_calls"] == 768
    assert len(scenario_values) == target["unique_design_specific_noise_scenarios"] == 492
    assert len(all_rows) == target["nested_terminal_rows"] == 64
    assert len(set.union(*run_blocks)) == target["runs"] == 32
    for row in all_rows:
        value, oracle = F(row["feasible_hypervolume_exact"]), F(row["oracle_hypervolume_exact"])
        assert float(value/oracle) == row["relative_hypervolume"]
        assert float(oracle-value) == row["regret"]
        assert row["abstention"] == (not row["recommendation"]["keys"])
    for group in target["groups"]:
        subset = [row for row in all_rows if (row["policy"],row["budget"]) == (group["policy"],group["budget"])]
        assert len(subset) == group["runs"] == 16
        for name in ("abstention", "unsafe_terminal", "unsafe_anytime", "true_parameter_excluded_anytime",
                     "probability_band_failure_with_1e_12_diagnostic_tolerance"):
            assert sum(row[name] for row in subset) == group[name]
        for name in ("relative_hypervolume", "regret", "terminal_candidate_count"):
            assert mean(row[name] for row in subset) == group["mean_"+name]
    for comparison in target["paired_comparisons"]:
        subset = {(row["world_index"],row["seed"],row["policy"]):row for row in all_rows if row["budget"] == comparison["budget"]}
        differences = [subset[w,s,"known_precision_order"]["relative_hypervolume"]-
                       subset[w,s,"uniform_without_replacement"]["relative_hypervolume"]
                       for w in range(4) for s in range(4)]
        assert len(differences) == comparison["paired_seed_world_blocks"] == 16
        assert mean(differences) == comparison["mean_relative_hypervolume_difference_precision_minus_uniform"]
        assert sum(d>0 for d in differences) == comparison["strict_improvement_count"]
        assert sum(d==0 for d in differences) == comparison["exact_tie_count"]
        assert sum(d<0 for d in differences) == comparison["strict_deterioration_count"]
    multiplicities = Counter(scenario for scenario, _, _ in all_completed)
    result = {"passed": True, "new_simulation_calls": 0, "online_reserved_and_completed": total_charged,
              "unique_design_specific_scenarios": len(scenario_values),
              "scenario_multiplicities": dict(Counter(multiplicities.values())),
              "runs": 32, "nested_terminal_rows": 64, "source_checks": source_checks,
              "groups": target["groups"], "paired_comparisons": target["paired_comparisons"],
              "maximum_recorded_probability_lower_minus_truth": max(row["maximum_probability_lower_minus_truth"] for row in all_rows),
              "source_hashes": {name: digest(BASE/name) for name in (
                  "analyze_location_scale_study.py", "Research_Plan_v3.1.md", "Unified_Pipeline_v3.1.md")},
              "scope": "Raw accounting, preserved recommendations, aggregation and dependency scope checked. Not an independent confirmation study or reproof of the learning model."}
    destination = BASE / "reviews/location_scale_development_summary_independent_check.json"
    destination.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k not in ("groups", "source_hashes")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
