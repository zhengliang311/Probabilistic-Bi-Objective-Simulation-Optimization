"""Evaluate frozen portfolios on their saved continuous covers without simulation."""
from __future__ import annotations

import argparse
from fractions import Fraction as F
import hashlib
import json
import os
from pathlib import Path
import sys
import time

from .continuous_quality_bounds import evaluate_quality_bounds, _hv
from .location_scale_reference import ParameterBox, _rational

METHODS = ("original", "mixture", "baseline")
POLICIES = ("uniform_without_replacement", "known_precision_order")
TARGETS = (F(1,2), F(4,5), F(9,10), F(1))
PARAMETERS = ("means", "standard_deviations", "objectives", "theta_bounds", "variance_multiplier_bounds", "threshold", "alpha", "capacity")


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def _event(handle, payload):
    handle.write(json.dumps(payload, ensure_ascii=False, allow_nan=False) + "\n")
    handle.flush()
    os.fsync(handle.fileno())


def _expected_identities():
    return {(f"world{world}_{policy}_seed{seed}", budget) for world in range(4)
            for policy in POLICIES for seed in range(4) for budget in (12,24)}


def _load_inputs(original_sources, mixture_source, baseline_source):
    records, manifests, common = [], [], None
    seen = {method: set() for method in METHODS}
    for method, sources in (("original", original_sources), ("mixture", (mixture_source,)), ("baseline", (baseline_source,))):
        for source in sources:
            protocol = _read(source / "protocol.json")
            raw_parameters = protocol["public_parameters" if method == "baseline" else "learner_parameters"]
            parameters = {name: raw_parameters[name] for name in PARAMETERS}
            if common is not None and common != parameters:
                raise ValueError("All three methods must share the same full public problem and parameter domain")
            common = parameters
            if protocol["fixed_budgets" if method == "baseline" else "nested_budgets"] != [12,24]:
                raise ValueError("Only the two existing N12/N24 looks are included")
            manifest = {"method": method, "path": str(source), "protocol_sha256": _sha(source / "protocol.json"),
                        "events_sha256": _sha(source / "execution_events.jsonl")}
            if method != "original":
                manifest["original_response_sources"] = protocol["sources"]
            manifests.append(manifest)
            with (source / "execution_events.jsonl").open(encoding="utf-8") as handle:
                for line in handle:
                    event = json.loads(line)
                    if event["state"] != "recommendation_frozen":
                        continue
                    identity = (event["run_id"], event["budget"])
                    if identity in seen[method] or identity not in _expected_identities():
                        raise ValueError("Duplicate or unexpected frozen recommendation identity")
                    seen[method].add(identity)
                    path = (source / event["relative_path"]).resolve()
                    if not path.is_relative_to(source) or _sha(path) != event["sha256"]:
                        raise ValueError("A frozen recommendation path or hash is invalid")
                    frozen = _read(path)
                    if (frozen["run_id"], frozen["budget"]) != identity:
                        raise ValueError("Frozen payload identity differs from its recorded event")
                    if (len(frozen["online_keys"]) != identity[1] or len(set(frozen["online_keys"])) != identity[1]
                            or any(type(key) is not int or not 0 <= key < len(parameters["means"]) for key in frozen["online_keys"])):
                        raise ValueError("The saved recommendation does not contain its full unique-design prefix")
                    state = frozen["terminal_state"]
                    if state["observed_count"] != identity[1]:
                        raise ValueError("Terminal inference count differs from the fixed budget")
                    if method == "baseline":
                        rectangle = state["outer_rectangle"]
                        boxes = [] if rectangle is None else [rectangle]
                    else:
                        boxes = state["outer_boxes"]
                    records.append({"method": method, "run_id": identity[0], "budget": identity[1],
                        "source_experiment": str(source), "source_relative_path": event["relative_path"],
                        "input_recommendation_sha256": event["sha256"], "input_recommendation": frozen["recommendation"],
                        "input_outer_boxes": boxes, "online_keys": frozen["online_keys"],
                        "original_recommendation_sha256": event["sha256"] if method == "original" else frozen["original_recommendation_sha256"]})
    expected = _expected_identities()
    if any(identities != expected for identities in seen.values()):
        raise ValueError("All three methods must contain exactly the complete paired panel")
    originals = {(record["run_id"],record["budget"]): record for record in records if record["method"] == "original"}
    original_manifest = [{key: value for key,value in item.items() if key != "method"} for item in manifests if item["method"] == "original"]
    for manifest in manifests:
        if manifest["method"] != "original" and manifest["original_response_sources"] != original_manifest:
            raise ValueError("A comparator uses different original protocol/events hashes")
    for record in records:
        original = originals[(record["run_id"],record["budget"])]
        if record["original_recommendation_sha256"] != original["input_recommendation_sha256"] or record["online_keys"] != original["online_keys"]:
            raise ValueError("Methods must use the identical frozen original and observation prefix")
    return records, common, manifests


def replay(original_sources, mixture_source, baseline_source, output):
    original_sources = tuple(Path(value).resolve() for value in original_sources)
    mixture_source, baseline_source, output = (Path(value).resolve() for value in (mixture_source,baseline_source,output))
    if output.exists():
        raise FileExistsError("Use a new directory; previous quality diagnostics are preserved")
    all_sources = original_sources + (mixture_source,baseline_source)
    if len(original_sources) != 2 or len(set(all_sources)) != len(all_sources):
        raise ValueError("Provide two distinct original sources and distinct mixture/baseline sources")
    records, parameters, manifests = _load_inputs(original_sources,mixture_source,baseline_source)
    specification = Path(__file__).resolve().parents[1] / "reviews" / "information_quality_study_specification.md"
    output.mkdir(parents=True,exist_ok=False)
    hashes = {}
    for name in ("replay_continuous_quality_bounds.py","continuous_quality_bounds.py","location_scale_reference.py","certified_numeric.py"):
        target = output / "source_snapshot" / name
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(Path(__file__).with_name(name).read_bytes())
        hashes[name] = _sha(target)
    (output / "study_specification.md").write_bytes(specification.read_bytes())
    protocol = {"evidence_role": "same_frozen_portfolios_quality_diagnostic_no_new_inference_or_trajectories",
        "public_parameters": parameters,"methods": list(METHODS),"nested_budgets": [12,24],
        "relative_targets": [str(value) for value in TARGETS],"planned_quality_records": len(records),
        "sources": manifests,"source_hashes": hashes,"study_specification_sha256": _sha(output / "study_specification.md"),
        "truth_read_policy": "all quality records and their aggregate file persisted before reading original evaluator results",
        "new_online_trajectory_calls": 0,"new_independent_evaluation_calls": 0,"replayed_response_calls": 0,
        "environment": {"python":sys.version,"platform":sys.platform},
        "scope": "conditional quality on each method's actual saved nonempty parameter cover; inherited coverage scopes differ"}
    _write(output / "protocol.json",protocol)
    domain = ParameterBox(*(parameters["theta_bounds"]+parameters["variance_multiplier_bounds"]))
    objectives = tuple(tuple(F(value) for value in pair) for pair in parameters["objectives"])
    arguments = dict(means=parameters["means"],standard_deviations=parameters["standard_deviations"],objectives=parameters["objectives"],
                     domain=domain,threshold=parameters["threshold"],beta=1-_rational(parameters["alpha"]),capacity=parameters["capacity"])
    started, frozen_quality = time.monotonic(), []
    context = {"operation":"quality_bounds"}
    try:
        with (output / "execution_events.jsonl").open("w",encoding="utf-8") as handle:
            for record in records:
                context = {"operation":"quality_bounds","method":record["method"],"run_id":record["run_id"],"budget":record["budget"]}
                bound = evaluate_quality_bounds(**arguments,boxes=record["input_outer_boxes"],recommendation_keys=record["input_recommendation"]["keys"])
                ratio = bound["relative_quality_lower_bound_exact"]
                targets = {str(target):ratio is not None and F(ratio)>=target for target in TARGETS}
                result = {**record,"quality_bound":bound,"relative_targets_met":targets,"new_trajectory_calls":0}
                path = output / "quality_records" / f"{record['method']}_{record['run_id']}_n{record['budget']}.json"
                _write(path,result)
                frozen_quality.append(result)
                _event(handle,{"state":"quality_record_frozen",**context,"relative_path":str(path.relative_to(output)),"sha256":_sha(path)})
                if len(frozen_quality)%16==0:
                    print(f"{len(frozen_quality)}/{len(records)} quality records frozen",flush=True)
            _write(output / "quality_records.json",frozen_quality)
            _event(handle,{"state":"all_quality_records_frozen","records":len(frozen_quality),"relative_path":"quality_records.json","sha256":_sha(output / "quality_records.json"),"new_trajectory_calls":0})
            context = {"operation":"post_freeze_truth_evaluation"}
            truth = {}
            for source in original_sources:
                original_rows = _read(source / "run_results.json")
                _event(handle,{"state":"original_evaluation_read","source":str(source),"results_sha256":_sha(source / "run_results.json")})
                for row in original_rows:
                    identity = (row["run_id"],row["budget"])
                    if identity in truth or identity not in _expected_identities():
                        raise ValueError("Duplicate or unexpected original truth identity")
                    truth[identity] = row
            if set(truth) != _expected_identities():
                raise ValueError("Original evaluator results must exactly match the fixed panel")
            rows = []
            for frozen in frozen_quality:
                original = truth[(frozen["run_id"],frozen["budget"])]
                theta,variance = F(original["theta"]),F(original["variance_multiplier"])
                contained = any(F(box["theta_bounds"][0])<=theta<=F(box["theta_bounds"][1]) and F(box["variance_multiplier_bounds"][0])<=variance<=F(box["variance_multiplier_bounds"][1]) for box in frozen["input_outer_boxes"])
                keys,feasible = frozen["input_recommendation"]["keys"],set(original["true_feasible_keys"])
                hv,oracle = _hv(objectives,tuple(key for key in keys if key in feasible)),F(original["oracle_hypervolume_exact"])
                actual_regret,actual_ratio = oracle-hv,None if oracle==0 else hv/oracle
                quality = frozen["quality_bound"]
                upper,ratio,regret = (None if quality[name] is None else F(quality[name]) for name in ("quality_upper_bound_exact","relative_quality_lower_bound_exact","additive_regret_upper_bound_exact"))
                rows.append({"method":frozen["method"],"run_id":frozen["run_id"],"budget":frozen["budget"],
                    **{name:original[name] for name in ("world_index","policy","seed","theta","variance_multiplier")},
                    "input_recommendation_sha256":frozen["input_recommendation_sha256"],"recommendation_keys":keys,
                    "quality_bound":quality,"relative_targets_met":frozen["relative_targets_met"],
                    "cover_excludes_truth":not contained,"recommendation_unsafe":any(key not in feasible for key in keys),
                    "true_optimal_hypervolume_exact":str(oracle),"true_feasible_recommendation_hypervolume_exact":str(hv),
                    "actual_regret_exact":str(actual_regret),"actual_relative_quality_exact":None if actual_ratio is None else str(actual_ratio),
                    "upper_bound_below_true_optimum":upper is not None and upper<oracle,
                    "reported_relative_bound_violated":ratio is not None and actual_ratio is not None and ratio>actual_ratio,
                    "reported_additive_bound_violated":regret is not None and actual_regret>regret,"new_trajectory_calls":0})
            groups = []
            for method in METHODS:
                for policy in POLICIES:
                    for budget in (12,24):
                        selected = [row for row in rows if (row["method"],row["policy"],row["budget"])==(method,policy,budget)]
                        ratios = [F(row["quality_bound"]["relative_quality_lower_bound_exact"]) for row in selected if row["quality_bound"]["relative_quality_lower_bound_exact"] is not None]
                        groups.append({"method":method,"policy":policy,"budget":budget,"rows":len(selected),
                            "relative_target_counts":{str(target):sum(row["relative_targets_met"][str(target)] for row in selected) for target in TARGETS},
                            "defined_relative_quality_count":len(ratios),"mean_defined_relative_quality_exact":None if not ratios else str(sum(ratios)/len(ratios)),
                            **{name:sum(row[name] for row in selected) for name in ("cover_excludes_truth","recommendation_unsafe","upper_bound_below_true_optimum","reported_relative_bound_violated","reported_additive_bound_violated")}})
            summary = {"quality_records":len(rows),"records_per_method":{method:sum(row["method"]==method for row in rows) for method in METHODS},
                "relative_targets":[str(value) for value in TARGETS],"groups":groups,"elapsed_seconds":time.monotonic()-started,
                "total_lower_corners":sum(row["quality_bound"]["unique_lower_corners"] for row in rows),
                "total_nondominated_lower_corners":sum(row["quality_bound"]["nondominated_lower_corners"] for row in rows),
                "total_cdf_interval_requests":sum(row["quality_bound"]["cdf_interval_requests"] for row in rows),
                "new_online_trajectory_calls":0,"new_independent_evaluation_calls":0,"replayed_response_calls":0,
                "protocol_sha256":_sha(output / "protocol.json"),"quality_records_sha256":_sha(output / "quality_records.json"),
                "source_hashes":hashes,"scope":"paired dependent development diagnostics; no independent performance replication; all coverage exclusions retained"}
            _write(output / "run_results.json",rows)
            _write(output / "summary.json",summary)
    except BaseException as error:
        _write(output / "failure.json",{"exception":type(error).__name__,**context,"quality_records_frozen":len(frozen_quality),"new_trajectory_calls":0})
        raise
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original-sources",type=Path,nargs=2,required=True)
    parser.add_argument("--mixture-source",type=Path,required=True)
    parser.add_argument("--baseline-source",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    print(json.dumps(replay(args.original_sources,args.mixture_source,args.baseline_source,args.output),ensure_ascii=False,indent=2))
