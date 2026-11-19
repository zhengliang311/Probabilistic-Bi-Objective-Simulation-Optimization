"""Post hoc action/risk diagnostic for the fixed Tan allocation pairs; no simulation."""

import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np
from scipy.special import ndtr, ndtri

from .analyze_tan_action_allocation import _check_arm
from .analyze_tan_prospective_panel import _resolve
from .fixed_search import _arrays, _json
from .problem import Observation
from .risk_model import fit_risk
from .statistics import ReplicateStatistics


def _events(source):
    with (source / "events.jsonl").open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def _dominated_by_prior_safe(design, prior, benchmark, alpha):
    target = benchmark.mean_response(design)[:2]
    for other in prior:
        if benchmark.violation_probability(other) > alpha:
            continue
        objectives = benchmark.mean_response(other)[:2]
        if all(a <= b for a, b in zip(objectives, target)) and any(
                a < b for a, b in zip(objectives, target)):
            return True
    return False


def _summarize_forced(rows, alpha):
    summary = {}
    for objective in (1, 2):
        group = [row for row in rows if row["primary_objective"] == objective]
        x0 = [row["selected_design"][0] for row in group]
        summary[str(objective)] = {
            "count": len(group),
            "selected_true_unsafe": sum(row["selected_true_p"] > alpha for row in group),
            "selected_predicted_unsafe": sum(row["selected_predicted_p"] > alpha for row in group),
            "selected_posterior_feasibility_below_half": sum(
                row["selected_posterior_feasibility"] < .5 for row in group),
            "selected_false_safe": sum(row["selected_predicted_p"] <= alpha
                                       and row["selected_true_p"] > alpha for row in group),
            "original_action_true_unsafe": sum(row["original_true_p"] > alpha for row in group),
            "original_action_predicted_unsafe": sum(row["original_predicted_p"] > alpha for row in group),
            "original_action_repeat": sum(row["original_action_repeat"] for row in group),
            "observed_G_positive": sum(row["observed_G_positive"] for row in group),
            "selected_x0_range": [min(x0), max(x0)],
            "selected_x0_counts": dict(sorted(Counter(x0).items())),
            "selected_zero_tail": sum(row["selected_zero_tail"] for row in group),
            "selected_true_safe_dominated_by_prior_true_safe": sum(
                row["dominated_by_prior_true_safe"] is True for row in group),
            "top16_with_predicted_safe": sum(row["top16_predicted_safe_count"] > 0 for row in group),
            "top16_with_posterior_feasibility_at_least_half": sum(
                row["top16_posterior_feasibility_at_least_half_count"] > 0 for row in group),
            "q_half_within_top16_fallback_to_original": sum(
                row["q_half_within_top16_fallback"] for row in group),
            "q_half_within_top16_true_unsafe": sum(
                row["q_half_within_top16_true_p"] > alpha for row in group),
            "top16_with_true_safe": sum(row["top16_true_safe_count"] > 0 for row in group),
            "top16_with_predicted_and_true_safe_zero_tail": sum(
                row["top16_predicted_and_true_safe_zero_tail_count"] > 0 for row in group),
        }
    return summary


def _arm(source, benchmark, rule):
    alpha = benchmark.spec.max_violation_probability
    events = _events(source)
    learning = {row["completed"] - 1: row for row in events
                if row["event"] == "responses" and row["phase"] == "learning"}
    if len(learning) != 129 or sorted(learning) != list(range(128, 257)):
        raise ValueError(f"{source}: incomplete learning responses")
    stats, seen = ReplicateStatistics(), set()
    activity = Counter()
    forced, calls, current_model = [], [], None
    for row in events:
        if row["event"] == "responses":
            point = tuple(row["design"])
            if row["phase"] == "learning":
                activity["observed_G_positive"] += row["values"][0][2] > 0
                activity["true_unsafe_evaluations"] += benchmark.violation_probability(point) > alpha
            for first, second, constraint in row["values"]:
                stats.update(Observation(point, (first, second), constraint))
            seen.add(point)
        elif row["event"] == "model":
            current_model = row
        elif row["event"] == "action_scores":
            q = row["calls"]
            calls.append(q)
            selected = tuple(row["selected_design"])
            response = learning[q]
            if (tuple(response["design"]) != selected or len(response["values"]) != 1
                    or row["selected_type"] != ("repeat" if selected in seen else "new")
                    or stats.n_observations != q):
                raise ValueError(f"{source}: action/response history differs at {q}")
            activity[row["selected_type"]] += 1
            allocation = row.get("periodic_lcb_allocation")
            if allocation is None:
                continue
            if rule != "explore" or current_model is None or current_model["calls"] != q:
                raise ValueError(f"{source}: missing pre-action risk-model record at {q}")
            _, x, counts, _, _, violations = _arrays(stats, benchmark.domain)
            diagnostic = current_model["risk"]
            risk = fit_risk(x, counts, violations, residual=False,
                            fixed_feature_amplitude=diagnostic["selected_feature_amplitude"])
            if (risk.diagnostics["training_observations"] != q
                    or risk.diagnostics["training_violations"] != diagnostic["training_violations"]):
                raise ValueError(f"{source}: pre-action risk fit differs at {q}")
            original = tuple(allocation["original_action_design"])
            top16 = [tuple(item["design"]) for item in allocation["top_primary"]]
            designs = [selected, original, *top16]
            normalized = np.asarray([benchmark.domain.normalize(point) for point in designs])
            prediction = risk.predict(normalized)
            predicted = prediction["probability"]
            mean, variance = prediction["latent_mean"], prediction["latent_variance"]
            posterior_feasibility = np.where(
                variance > 1e-12,
                ndtr((ndtri(alpha) - mean) / np.sqrt(np.maximum(variance, 1e-12))),
                (mean <= ndtri(alpha)).astype(float))
            true = [benchmark.violation_probability(point) for point in designs]
            eligible = [i for i, value in enumerate(posterior_feasibility[2:]) if value >= .5]
            secondary = 2 - allocation["primary_objective"]
            if eligible:
                chosen = min(eligible, key=lambda i: (
                    allocation["top_primary"][i]["objective_lcb"][secondary],
                    allocation["top_primary"][i]["pool_index"]))
                filtered_design, filtered_p, fallback = top16[chosen], true[chosen + 2], False
            else:
                filtered_design, filtered_p, fallback = original, true[1], True
            forced.append({
                "call": q + 1, "primary_objective": allocation["primary_objective"],
                "selected_design": selected, "selected_true_p": true[0],
                "selected_predicted_p": float(predicted[0]),
                "selected_posterior_feasibility": float(posterior_feasibility[0]),
                "observed_G_positive": response["values"][0][2] > 0,
                "selected_zero_tail": all(value == 0 for value in selected[1:]),
                "dominated_by_prior_true_safe": (
                    _dominated_by_prior_safe(selected, seen, benchmark, alpha)
                    if true[0] <= alpha else None),
                "original_action_design": original, "original_true_p": true[1],
                "original_predicted_p": float(predicted[1]),
                "original_posterior_feasibility": float(posterior_feasibility[1]),
                "original_action_repeat": original in seen,
                "top16_predicted_safe_count": int(np.count_nonzero(predicted[2:] <= alpha)),
                "top16_posterior_feasibility_at_least_half_count": int(
                    np.count_nonzero(posterior_feasibility[2:] >= .5)),
                "q_half_within_top16_design": filtered_design,
                "q_half_within_top16_true_p": filtered_p,
                "q_half_within_top16_fallback": fallback,
                "top16_true_safe_count": sum(value <= alpha for value in true[2:]),
                "top16_predicted_and_true_safe_zero_tail_count": sum(
                    pred <= alpha and truth <= alpha and all(value == 0 for value in point[1:])
                    for point, pred, truth in zip(top16, predicted[2:], true[2:])),
            })
    if calls != list(range(128, 257)):
        raise ValueError(f"{source}: incomplete action sequence")
    forced_calls = [row["call"] for row in forced]
    expected = list(range(132, 257, 4)) if rule == "explore" else []
    if forced_calls != expected:
        raise ValueError(f"{source}: intervention schedule differs")
    return {"new": activity["new"], "repeat": activity["repeat"],
            "observed_G_positive": activity["observed_G_positive"],
            "true_unsafe_evaluations": activity["true_unsafe_evaluations"],
            "forced_by_objective": _summarize_forced(forced, alpha) if forced else {},
            "forced_actions": forced}


def analyze(manifest, output):
    output = Path(output)
    entries = json.loads(Path(manifest).read_text(encoding="utf-8"))["pairs"]
    if len(entries) != 6:
        raise ValueError("expected six prospectively fixed pairs")
    pairs = []
    for entry in entries:
        problem, seed = entry["problem"], entry["seed"]
        sources = {rule: _resolve(entry[rule]) for rule in ("baseline", "explore")}
        benchmark = _check_arm(sources["baseline"], problem, seed, "baseline")[2]
        _check_arm(sources["explore"], problem, seed, "explore")
        pairs.append({"problem": problem, "seed": seed,
                      "baseline": _arm(sources["baseline"], benchmark, "baseline"),
                      "explore": _arm(sources["explore"], benchmark, "explore")})
    result = {"manifest": str(manifest), "new_physical_responses": 0,
              "risk_reconstruction": "At each forced action, refit the binomial-probit model on prior responses using the amplitude logged at that call; no post-action observations enter the prediction.",
              "interpretation": "Analytic chance probabilities and objectives are post hoc diagnostics. Original KG and q>=0.5 top16-filtered actions on exploration states are unevaluated one-step counterfactuals; they do not define a simulated learning trajectory. Full-pool filtering before top16 cannot be reconstructed from saved action logs, which retain only the top16 designs.",
              "pairs": pairs}
    payload = json.dumps(result, ensure_ascii=False, indent=2, default=_json) + "\n"
    with output.open("x", encoding="utf-8") as stream:
        stream.write(payload)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = analyze(args.manifest, args.output)
    print(json.dumps({"new_physical_responses": 0, "pairs": len(result["pairs"])}))


if __name__ == "__main__":
    main()
