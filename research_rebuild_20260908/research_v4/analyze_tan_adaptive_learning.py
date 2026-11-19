"""Score the completed six-arm adaptive pilot; never score a partial arm."""

import argparse
import json
from pathlib import Path
from statistics import median

from .tan_stress_benchmarks import TanStressBenchmark
from .terminal import hypervolume_2d


PROBLEMS = ("RZDT1", "RZDT2", "RZDT5")
SEEDS = (2026092713, 2026092714)
POLICIES = ("B", "G0")


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _preflight(root):
    """Reject missing decisions, incomplete responses, or unresolved calls."""
    for problem in PROBLEMS:
        for seed in SEEDS:
            arm = root / f"{problem}_{seed}"
            shared = [_read_line for _read_line in
                      (arm / "shared/responses.jsonl").read_text(encoding="utf-8").splitlines()]
            summary = _read(arm / "shared/summary.json")
            if len(shared) != 128 or summary["attempted"] != 128 or summary["completed"] != 128:
                raise ValueError(f"{arm}: incomplete shared initialization")
            for policy in POLICIES:
                folder = arm / policy
                if list(folder.glob("pending_*.json")) or list(folder.glob("failure_*.json")):
                    raise ValueError(f"{folder}: unresolved physical call")
                for call in range(129, 161):
                    decision = _read(folder / f"decision_{call}.json")
                    response = _read(folder / f"response_{call}.json")
                    if (decision["calls_before"] != call-1 or decision["policy"] != policy
                            or response["call"] != call or response["policy"] != policy
                            or response["design"] != decision["selected_design"]
                            or len(response["response"]) != 3):
                        raise ValueError(f"{folder}: action/response chronology differs at {call}")


def _hv(designs, benchmark, reference, alpha):
    points = [benchmark.mean_response(design)[:2] for design in designs
              if benchmark.violation_probability(design) <= alpha]
    return float(hypervolume_2d(points, reference))


def _dominated(design, prior, benchmark, alpha):
    target = benchmark.mean_response(design)[:2]
    return any(benchmark.violation_probability(other) <= alpha
               and all(a <= b for a, b in zip(benchmark.mean_response(other)[:2], target))
               and any(a < b for a, b in zip(benchmark.mean_response(other)[:2], target))
               for other in prior)


def _policy(arm, policy, initial, benchmark, reference, front_hv, alpha):
    seen = set(initial)
    starting_hv = _hv(seen, benchmark, reference, alpha)
    actions = []
    compute_seconds = {part: 0. for part in ("fit", "candidate", "selection", "evaluation")}
    pool_sizes = []
    zero_support_steps = 0
    zero_baseline_utility_steps = 0
    for call in range(129, 161):
        decision = _read(arm / policy / f"decision_{call}.json")
        response = _read(arm / policy / f"response_{call}.json")
        zero_support_steps += len(decision["terminal_support"]["indices"]) == 0
        zero_baseline_utility_steps += decision["independent_baseline_utility"] == 0
        for part in compute_seconds:
            compute_seconds[part] += decision["seconds"][part]
        pool_sizes.append(len(decision["candidate_pool"]))
        design = tuple(decision["selected_design"])
        if decision["selected_type"] != ("repeat" if design in seen else "new"):
            raise ValueError(f"{arm}/{policy}: new/repeat identity differs at {call}")
        truth = benchmark.violation_probability(design)
        prediction = decision["selected_predictive_violation_probability"]
        actions.append({
            "call": call, "design": design, "type": decision["selected_type"],
            "fallback": bool(decision["acquisition"]["fallback_triggered"]),
            "predicted_p": prediction, "true_p": truth,
            "observed_violation": response["response"][2] > 0,
            "dominated_by_prior_true_safe": bool(
                truth <= alpha and _dominated(design, seen, benchmark, alpha)),
            "new_true_safe": bool(design not in seen and truth <= alpha),
        })
        seen.add(design)
    final_hv = _hv(seen, benchmark, reference, alpha)
    return {
        "new": sum(row["type"] == "new" for row in actions),
        "repeat": sum(row["type"] == "repeat" for row in actions),
        "fallback": sum(row["fallback"] for row in actions),
        "zero_terminal_support_steps": zero_support_steps,
        "zero_baseline_utility_steps": zero_baseline_utility_steps,
        "new_true_safe": sum(row["new_true_safe"] for row in actions),
        "true_unsafe_queries": sum(row["true_p"] > alpha for row in actions),
        "true_severely_unsafe_queries": sum(row["true_p"] > .10 for row in actions),
        "predicted_safe_but_true_unsafe_queries": sum(
            row["predicted_p"] <= alpha < row["true_p"] for row in actions),
        "observed_violations": sum(row["observed_violation"] for row in actions),
        "true_safe_dominated_by_prior": sum(row["dominated_by_prior_true_safe"] for row in actions),
        "selected_risk_mae": sum(abs(row["predicted_p"]-row["true_p"])
                                 for row in actions)/len(actions),
        "initial_archive_hv": starting_hv, "final_archive_hv": final_hv,
        "archive_hv_gain": final_hv-starting_hv,
        "final_archive_hv_ratio": final_hv/front_hv,
        "unique_true_safe_visited": sum(benchmark.violation_probability(design) <= alpha
                                        for design in seen),
        "compute_seconds": compute_seconds,
        "median_candidate_pool_size": median(pool_sizes),
        "actions": actions,
    }


def analyze(root):
    root = Path(root)
    _preflight(root)
    arms = []
    for problem in PROBLEMS:
        for seed in SEEDS:
            arm = root / f"{problem}_{seed}"
            protocol = _read(arm / "shared/protocol.json")
            benchmark = TanStressBenchmark(problem, "heteroscedastic_gaussian")
            reference = _read(Path(protocol["source"]) / "protocol.json")["reference"]
            alpha = benchmark.spec.max_violation_probability
            initial = {tuple(json.loads(line)["design"]) for line in
                       (arm / "shared/responses.jsonl").read_text(encoding="utf-8").splitlines()}
            front_hv = _hv(benchmark.reference_designs(), benchmark, reference, alpha)
            policies = {policy: _policy(arm, policy, initial, benchmark, reference,
                                        front_hv, alpha) for policy in POLICIES}
            overlaps = []
            for call in range(129, 161):
                pools = [{tuple(point) for point in _read(arm / policy /
                         f"decision_{call}.json")["candidate_pool"]} for policy in POLICIES]
                overlaps.append(len(pools[0] & pools[1])/len(pools[0] | pools[1]))
            arms.append({"problem": problem, "seed": seed, "reference": reference,
                         "front_hv": front_hv, "median_candidate_jaccard": median(overlaps),
                         "policies": policies})
    return {"physical_calls": 6*(128+32+32), "calls_per_policy_per_arm": 160,
            "terminal_validation_calls": 0,
            "B_minus_G0_final_hv": [arm["policies"]["B"]["final_archive_hv"]
                                   - arm["policies"]["G0"]["final_archive_hv"] for arm in arms],
            "B_minus_G0_final_hv_ratio": [
                arm["policies"]["B"]["final_archive_hv_ratio"]
                - arm["policies"]["G0"]["final_archive_hv_ratio"] for arm in arms],
            "arms": arms}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = analyze(args.root)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps({"physical_calls": result["physical_calls"],
                      "B_minus_G0_final_hv_ratio": result["B_minus_G0_final_hv_ratio"]}))


if __name__ == "__main__":
    main()
