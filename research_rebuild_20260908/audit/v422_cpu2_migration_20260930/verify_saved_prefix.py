"""Read saved prefixes and reproduce two completed actions, with no simulation."""

from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
OUTPUT = ROOT / "outputs/tan_v422_full_budget_20260930"
DESTINATION = OUTPUT / "continuation/cpu2_migration_verification.json"
for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[variable] = "1"
report = {"host": platform.node(), "python": platform.python_version(),
          "baseline_completed_physical_calls": 2538, "new_physical_calls": 0,
          "analytic_truth_queries": 0, "success": False, "blocks": [], "actions": {}}

try:
    import numpy as np
    from threadpoolctl import threadpool_info, threadpool_limits
    from research_v4 import run_tan_v422_full_budget as source
    from research_v4.adaptive_b_g0_step import choose_next_action
    from research_v4.analyze_tan_v422_full_budget import _runtime_cost
    from research_v4.validate_tan_v422_full_budget import _domain

    report["versions"] = {name: version(name) for name in
                          ("numpy", "scipy", "psutil", "threadpoolctl")}
    attempts = list(OUTPUT.rglob("pending_*.json")) + list(OUTPUT.rglob("failure_*.json"))
    report["open_attempt_files"] = [str(path.relative_to(OUTPUT)) for path in attempts]
    if attempts:
        raise ValueError("saved migration baseline has failed or unresolved attempts")
    saved_arms = {}
    total = 0
    for problem, seed in source.BLOCKS:
        folder = source.block_dir(problem, seed, OUTPUT)
        if source._read(folder / "protocol.json") != source._protocol(problem, seed):
            raise ValueError("transferred scientific protocol differs")
        geometry = source._read(folder / "geometry.json")
        shared = source._shared_rows(folder, geometry)
        first = (problem, seed) == ("RZDT1", 2026100423)
        if len(shared) != (128 if first else 0):
            raise ValueError("transferred shared prefix has unexpected length")
        block = {"problem": problem, "geometry_seed": seed, "shared_calls": len(shared), "arms": {}}
        total += len(shared)
        for policy, expected in (("G0", 1408), ("G1", 1258)):
            branch = folder / policy
            if not first:
                if (list(branch.glob("response_*.json")) or list(branch.glob("decision_*.json"))
                        or list(branch.glob("recommendation_*.json"))):
                    raise ValueError("an unstarted block contains search records")
                block["arms"][policy] = {"completed_learning_calls": 0}
                continue
            domain = _domain(problem)
            rows, _ = source._load_arm_history(folder, shared, domain, problem, seed, policy)
            if len(rows) != expected:
                raise ValueError(f"{policy} prefix does not end at saved call {expected}")
            for checkpoint in (128, 512, 1024):
                source._check_checkpoint(folder, geometry, domain, problem, seed, policy, rows[:checkpoint])
            cost = _runtime_cost(branch)
            if not cost["wall_seconds_is_lower_bound"]:
                raise ValueError("interrupted local runtime is not marked as a lower bound")
            block["arms"][policy] = {"logical_responses": len(rows),
                                      "completed_learning_calls": len(rows) - 128, "runtime_cost": cost}
            saved_arms[policy] = (domain, rows, source._read(branch / f"decision_{expected}.json"))
            total += len(rows) - 128
        report["blocks"].append(block)
    report["verified_completed_physical_calls"] = total
    if total != 2538:
        raise ValueError("transferred completed-call accounting differs from 2538")
    with threadpool_limits(limits=1):
        report["threadpools"] = threadpool_info()
        for policy, (domain, rows, saved) in saved_arms.items():
            rebuilt = choose_next_action(rows[:-1], domain, source.REFERENCES["RZDT1"], policy,
                stream=source.ACTION_STREAM, problem_code=saved["problem_code"],
                arm_seed=saved["arm_seed"], settings=source.SETTINGS)
            exact = {key: rebuilt[key] == saved[key] for key in
                     ("selected_design", "selected_type", "selected_pool_index", "candidate_pool")}
            old_scores = sorted(saved["independent_action_scores"], key=lambda row: row["action_index"])
            new_scores = sorted(rebuilt["independent_action_scores"], key=lambda row: row["action_index"])
            identities = lambda scores: [(row["action_index"], row["design"], row["type"]) for row in scores]
            exact["scored_action_identity"] = identities(old_scores) == identities(new_scores)
            fields = ("paired_gain", "paired_gain_standard_error", "kg", "kg_standard_error")
            old = np.asarray([[row[key] for key in fields] for row in old_scores])
            new = np.asarray([[row[key] for key in fields] for row in new_scores])
            matched = old.shape == new.shape and bool(np.allclose(old, new, rtol=1e-6, atol=1e-9))
            report["actions"][policy] = {"completed_action_call": rows[-1]["call"], "exact_discrete_matches": exact,
                "score_fields": list(fields), "saved_scores": old.tolist(), "server_scores": new.tolist(),
                "numeric_scores_match": matched, "relative_tolerance": 1e-6, "absolute_tolerance": 1e-9,
                "max_abs_score_difference": float(np.max(np.abs(old-new))) if old.shape == new.shape else None,
                "bitwise_equivalence_claimed": False}
            if not all(exact.values()) or not matched:
                raise ValueError(f"{policy} saved action reconstruction differs on server")
    report["success"] = True
except Exception as error:
    report["error_type"], report["error"] = type(error).__name__, str(error)
    raise
finally:
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    with DESTINATION.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps({"success": report["success"], "verification_file": str(DESTINATION),
                      "new_physical_calls": 0, "error": report.get("error")}), flush=True)
