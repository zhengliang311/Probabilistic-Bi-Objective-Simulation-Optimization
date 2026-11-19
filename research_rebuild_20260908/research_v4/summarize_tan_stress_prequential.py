"""Summarize paired prequential predictions on the fixed stress sequences."""

import argparse
from collections import defaultdict
import json
from pathlib import Path

from .analyze_tan_prequential_constraint_risk import _scores
from .analyze_tan_stress_prequential import _feasibility_scores
from .fixed_search import write_json


def _summarize(records):
    binary = _scores(records, "event_probit")
    continuous = _scores(records, "continuous_g_gaussian")
    return {"first_visit_tests": len(records),
            "true_safe": sum(row["true_chance_feasible"] for row in records),
            "chance_boundary_tests": sum(row["chance_boundary"] for row in records),
            "event_probit": binary, "continuous_g_gaussian": continuous,
            "continuous_minus_binary_log_loss":
                continuous["log_loss"] - binary["log_loss"],
            "continuous_minus_binary_expected_log_loss":
                continuous["expected_log_loss"] - binary["expected_log_loss"],
            "posterior_feasibility": {
                label: _feasibility_scores(records, label)
                for label in ("event_probit_posterior_feasibility",
                              "continuous_g_posterior_feasibility")}}


def summarize(paths):
    arms = [json.loads(Path(path).read_text(encoding="utf-8")) for path in paths]
    keys = {(arm["problem"], arm["seed"], arm["regime"]) for arm in arms}
    expected = {(p, s, r) for p in ("RZDT1", "RZDT2", "RZDT5")
                for s in (2026092713, 2026092714)
                for r in ("heteroscedastic_gaussian", "heteroscedastic_skew")}
    if len(arms) != 12 or keys != expected:
        raise ValueError("expected the 12 distinct, prespecified stress arms")
    by_regime = defaultdict(list)
    by_problem_regime = defaultdict(list)
    per_arm = []
    for arm in arms:
        if arm["new_physical_responses"] != 257 or arm["first_visit_tests"] != len(arm["predictions"]):
            raise ValueError("arm has incomplete response or prediction accounting")
        records = arm["predictions"]
        by_regime[arm["regime"]].extend(records)
        by_problem_regime[(arm["problem"], arm["regime"])].extend(records)
        per_arm.append({"problem": arm["problem"], "seed": arm["seed"],
                        "regime": arm["regime"], **_summarize(records)})
    per_arm.sort(key=lambda row: (row["regime"], row["problem"], row["seed"]))
    return {"physical_responses": sum(arm["new_physical_responses"] for arm in arms),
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
    print(json.dumps({"output": str(args.output), "physical_responses":
                      result["physical_responses"], "by_regime": {
                          regime: {"first_visit_tests": row["first_visit_tests"],
                                   "continuous_minus_binary_log_loss":
                                       row["continuous_minus_binary_log_loss"],
                                   "continuous_minus_binary_expected_log_loss":
                                       row["continuous_minus_binary_expected_log_loss"]}
                          for regime, row in result["by_regime"].items()}},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
