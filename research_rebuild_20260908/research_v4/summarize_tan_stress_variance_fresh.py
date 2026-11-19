"""Aggregate the prespecified fresh-response three-model stress comparison."""

import argparse
from collections import defaultdict
import json
from pathlib import Path

import numpy as np

from .analyze_tan_prequential_constraint_risk import _scores
from .analyze_tan_stress_prequential import _feasibility_scores
from .fixed_search import write_json


MODELS = ("event_probit", "continuous_g_gaussian",
          "continuous_g_heteroscedastic")
DECISIONS = ("event_probit_posterior_feasibility",
             "continuous_g_posterior_feasibility",
             "heteroscedastic_posterior_feasibility")


def _summarize(records):
    true_safe = sum(row["true_chance_feasible"] for row in records)
    true_unsafe = len(records) - true_safe
    decisions = {}
    for name in DECISIONS:
        scores = _feasibility_scores(records, name)
        severe = sum(not row["true_chance_feasible"] and
                     row["true_violation_probability"] > .10 and
                     row["predictions"][name] >= .5 for row in records)
        q = np.asarray([row["predictions"][name] for row in records])
        labels = np.asarray([row["true_chance_feasible"] for row in records])
        decisions[name] = {**scores,
                           "false_safe_rate_among_unsafe": scores["false_safe"] / true_unsafe,
                           "true_safe_coverage": (true_safe - scores["false_excluded"]) / true_safe,
                           "false_safe_risk_above_.10": severe,
                           "safe_label_brier": float(np.mean((q - labels) ** 2))}
    return {"first_visit_tests": len(records), "true_safe": true_safe,
            "true_unsafe": true_unsafe,
            "models": {name: _scores(records, name) for name in MODELS},
            "decisions": decisions}


def summarize(paths):
    arms = [json.loads(Path(path).read_text(encoding="utf-8")) for path in paths]
    keys = {(arm["problem"], arm["seed"], arm["regime"]) for arm in arms}
    expected = {(p, s, r) for p in ("RZDT1", "RZDT2", "RZDT5")
                for s in (2026092713, 2026092714)
                for r in ("heteroscedastic_gaussian", "heteroscedastic_skew")}
    if len(arms) != 12 or keys != expected:
        raise ValueError("expected the 12 distinct fresh-response stress arms")
    by_regime, by_problem_regime = defaultdict(list), defaultdict(list)
    per_arm = []
    for arm in arms:
        if (arm["source_rule"] != "feasible" or arm["new_physical_responses"] != 257
                or arm["first_visit_tests"] != len(arm["predictions"])):
            raise ValueError("arm does not match the fixed comparison")
        records = arm["predictions"]
        by_regime[arm["regime"]].extend(records)
        by_problem_regime[(arm["problem"], arm["regime"])].extend(records)
        per_arm.append({"problem": arm["problem"], "seed": arm["seed"],
                        "regime": arm["regime"], **_summarize(records)})
    per_arm.sort(key=lambda row: (row["regime"], row["problem"], row["seed"]))
    return {"new_physical_responses": sum(arm["new_physical_responses"] for arm in arms),
            "per_arm": per_arm,
            "by_regime": {regime: _summarize(rows)
                          for regime, rows in by_regime.items()},
            "by_problem_regime": {
                f"{problem}_{regime}": _summarize(rows)
                for (problem, regime), rows in by_problem_regime.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", nargs="+", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    result = summarize(args.inputs)
    write_json(args.output, result)
    print(json.dumps({"output": str(args.output), "new_physical_responses":
                      result["new_physical_responses"], "first_visit_tests":
                      sum(row["first_visit_tests"] for row in result["by_regime"].values())},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
