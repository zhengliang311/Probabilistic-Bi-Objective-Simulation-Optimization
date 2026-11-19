"""Describe the six fixed KG states and three computational supplements."""

import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median

from .fixed_search import write_json


SUPPLEMENTS = (
    ("continuous_RZDT1_isotropic", "RZDT1_isotropic", "continuous outer fantasies", 128, 8, "continuous"),
    ("outer64_RZDT2_isotropic", "RZDT2_isotropic", "outer fantasy count", 128, 64, "particle"),
    ("particles512_RZDT5_isotropic", "RZDT5_isotropic", "inner particle count", 512, 8, "particle"),
)


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _negative_counts(values):
    values = list(values)
    return {
        "negative_beyond_roundoff": sum(value < -1e-12 for value in values),
        "negative_roundoff_only": sum(-1e-12 <= value < 0 for value in values),
        "zero": sum(value == 0 for value in values),
        "positive": sum(value > 0 for value in values),
    }


def _ess(rows, kind):
    values = [value for row in rows if row["type"] == kind for value in row["ess"]]
    return {"count": len(values), "minimum": min(values), "median": median(values)}


def _state(directory, state_name, suffix):
    path = directory / f"{state_name}_{suffix}.json"
    source = _read(path)
    protocol = _read(directory / "protocol.json")
    if "stability" not in source or len(source["calculations"]) != 2:
        raise RuntimeError(f"both integrations must finish before summarization: {directory.name}")
    actions = {action["action_index"]: action for action in source["actions"]}
    if len(actions) != 16 or Counter(action["type"] for action in actions.values()) != {"new": 8, "repeat": 8}:
        raise RuntimeError(f"expected fixed eight-new/eight-repeat actions: {directory.name}")
    integrations, all_rows = [], []
    for calculation in source["calculations"]:
        rows = calculation["actions_ranked"]
        if len(rows) != 16 or {row["action_index"] for row in rows} != set(actions):
            raise RuntimeError(f"integration actions differ from fixed actions: {directory.name}")
        if any(len(row["ess"]) != source["n_fantasies"] for row in rows):
            raise RuntimeError(f"fantasy count differs from settings: {directory.name}")
        all_rows.extend(rows)
        integration = {
            "repeat": calculation["repeat"], "draw_seconds": calculation["draw_seconds"],
            "kg_seconds": calculation["kg_seconds"], "baseline_utility": calculation["baseline_utility"],
            "ess_by_action_type": {kind: _ess(rows, kind) for kind in ("new", "repeat")},
        }
        for ranking, metric, error in (("raw", "kg", "kg_standard_error"),
                                       ("control_variate", "kg_control_variate", "decision_gain_standard_error")):
            order = calculation["rankings"][ranking]
            leader = next(row for row in rows if row["action_index"] == order["leading_action"])
            integration[ranking] = {
                "leading_action": order["leading_action"], "leading_type": order["leading_type"],
                "leading_design": actions[order["leading_action"]]["design"],
                "leading_value": leader[metric], "leading_standard_error": leader[error],
                "top_gap": order["top_gap"], "top_gap_paired_mcse": order["top_gap_paired_mcse"],
                "value_counts": _negative_counts(row[metric] for row in rows),
            }
        integrations.append(integration)
    summary = {
        "state": state_name, "directory": str(directory), "result_file": str(path),
        "source": source["source"], "source_seed": source["source_seed"],
        "problem": source["problem"], "model": source["model"],
        "particles": source["n_particles"], "fantasies_per_action": source["n_fantasies"],
        "fantasy_source": source["fantasy_source"], "integration_seed": protocol["seed"],
        "actions_new": 8, "actions_repeat": 8, "integrations": integrations,
        "ess_by_action_type": {kind: _ess(all_rows, kind) for kind in ("new", "repeat")},
        "value_counts": {"raw": _negative_counts(row["kg"] for row in all_rows),
                         "control_variate": _negative_counts(row["kg_control_variate"] for row in all_rows)},
        "stability": source["stability"], "fit_seconds": source["fit_seconds"],
        "calculation_seconds": source["calculation_seconds"],
        "total_seconds": source["fit_seconds"] + source["calculation_seconds"],
        "action_estimates": len(all_rows), "fantasy_updates": len(all_rows) * source["n_fantasies"],
        "new_physical_calls": source["new_physical_calls"],
    }
    return summary, source


def summarize(folder):
    folder = Path(folder)
    plan = _read(folder / "batch_plan.json")
    main, sources = [], {}
    for name in plan["states"]:
        summary, source = _state(folder / name, name, plan["source_suffix"])
        initial = plan["initial_computation"]
        if (summary["particles"], summary["fantasies_per_action"], summary["fantasy_source"],
                summary["integration_seed"]) != (
                initial["particles"], initial["fantasies_per_action"], initial["fantasy_source"], initial["seed"]):
            raise RuntimeError(f"main integration settings differ from batch plan: {name}")
        main.append(summary)
        sources[name] = source
    supplements = []
    for directory, name, changed, particles, fantasies, origin in SUPPLEMENTS:
        summary, source = _state(folder / directory, name, plan["source_suffix"])
        baseline = sources[name]
        identity = lambda data: [(row["action_index"], row["type"], row["design"]) for row in data["actions"]]
        if source["source"] != baseline["source"] or identity(source) != identity(baseline):
            raise RuntimeError(f"supplement changed learning state or selected actions: {directory}")
        if (summary["particles"], summary["fantasies_per_action"], summary["fantasy_source"],
                summary["integration_seed"]) != (particles, fantasies, origin, initial["seed"]):
            raise RuntimeError(f"supplement settings differ from planned numerical contrast: {directory}")
        summary.update(changed_computational_component=changed,
                       baseline_result_file=str(folder / name / f"{name}_{plan['source_suffix']}.json"))
        supplements.append(summary)
    rows = main + supplements
    if len(main) != 6 or sum(row["action_estimates"] for row in main) != 192:
        raise RuntimeError("expected six main states, twelve integrations and 192 action estimates")
    if sum(row["new_physical_calls"] for row in rows) != 0:
        raise RuntimeError("computational diagnostics unexpectedly include physical calls")
    value_counts = {
        ranking: {name: sum(row["value_counts"][ranking][name] for row in main)
                  for name in main[0]["value_counts"][ranking]}
        for ranking in ("raw", "control_variate")}
    report = {
        "main_state_count": len(main), "main_integrations": 2 * len(main),
        "main_action_estimates": sum(row["action_estimates"] for row in main),
        "main_fantasy_updates": sum(row["fantasy_updates"] for row in main),
        "main_value_counts": value_counts,
        "main_stability_counts": {
            ranking: {field: sum(row["stability"][ranking][field] for row in main)
                      for field in ("leading_action_agrees", "leading_type_agrees")}
            for ranking in ("raw", "control_variate")},
        "main_total_seconds": sum(row["total_seconds"] for row in main),
        "supplement_count": len(supplements), "supplement_integrations": 2 * len(supplements),
        "supplement_action_estimates": sum(row["action_estimates"] for row in supplements),
        "supplement_fantasy_updates": sum(row["fantasy_updates"] for row in supplements),
        "supplement_total_seconds": sum(row["total_seconds"] for row in supplements),
        "new_physical_calls": 0, "roundoff_tolerance": 1e-12,
        "main_states": main, "supplements": supplements,
        "interpretation": "Six fixed saved learning states with two integration repeats each. The three supplements recalculate those same states and fixed actions, changing only the stated computational component. They are not independent optimization runs or validated returned sets.",
    }
    write_json(folder / "diagnostic_summary.json", report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    report = summarize(parser.parse_args().folder)
    print(json.dumps({key: value for key, value in report.items()
                      if key not in ("main_states", "supplements", "interpretation")}))
    print("state source particles fantasies new_ess_min/median repeat_ess_min/median raw_action_agrees cv_action_agrees seconds")
    for row in report["main_states"] + report["supplements"]:
        ess = row["ess_by_action_type"]
        print(Path(row["directory"]).name, row["fantasy_source"], row["particles"], row["fantasies_per_action"],
              *(f"{ess[kind]['minimum']:.3f}/{ess[kind]['median']:.3f}" for kind in ("new", "repeat")),
              row["stability"]["raw"]["leading_action_agrees"],
              row["stability"]["control_variate"]["leading_action_agrees"], round(row["total_seconds"], 2))
