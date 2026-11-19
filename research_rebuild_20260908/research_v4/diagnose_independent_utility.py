"""Independently score saved conditional policies; no selection or simulation."""

import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.special import ndtr

from .diagnose_conditional_kg import SAVED_STATES, prepare
from .diagnose_knowledge_gradient import TERMINAL_SETTINGS, _stability
from .fixed_search import write_json


SAVED_DIAGNOSTIC = Path("outputs/tan_conditional_kg_diagnostic_20260924_01")


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def check_saved_state(saved, state, actions, parameters):
    """A different fitted state or action mapping would invalidate rescoring."""
    if (Path(saved["source"]) != Path(state["source"])
            or saved["pool_size"] != len(state["pool"])
            or saved["terminal_settings"] != TERMINAL_SETTINGS):
        raise ValueError("saved conditional calculation and reconstructed state differ")
    expected = {a["action_index"]: a["type"] for a in actions}
    probability = ndtr(parameters["risk_mean"] / np.sqrt(
        1 + np.diag(parameters["risk_covariance"])))
    for calculation in saved["calculations"]:
        rows = calculation["actions_ranked"]
        if {a["action_index"]: a["type"] for a in rows} != expected:
            raise ValueError("saved conditional actions differ from original shortlist")
        for row in rows:
            p = probability[row["action_index"]]
            np.testing.assert_allclose(row["branch_probabilities"], [1-p, p],
                                       rtol=1e-12, atol=1e-14)


def evaluate_state(state_name, saved_folder, output, *, n_paths=2048, seed=2026092581):
    from .independent_conditional_utility import evaluate_saved_sets

    started = perf_counter()
    protocol = _read(saved_folder / "protocol.json")
    saved_file = saved_folder / f"{state_name}.json"
    saved = _read(saved_file)
    state, actions, parameters, _ = prepare(state_name, protocol["previous_diagnostic"])
    check_saved_state(saved, state, actions, parameters)
    report = {
        "state": state_name, "source": state["source"], "saved_result_file": str(saved_file),
        "learning_calls": state["learning_calls"], "learning_designs": state["learning_designs"],
        "pool_size": len(state["pool"]), "fit_seconds": state["fit_seconds"],
        "terminal_settings": TERMINAL_SETTINGS, "n_paths": n_paths,
        "new_physical_calls": 0, "source_integrations": [],
    }
    result_file = output / f"{state_name}.json"
    write_json(result_file, report)
    for source in saved["calculations"]:
        integration = {
            "source_repeat": source["repeat"], "source_stream_entropy": source["stream_entropy"],
            "source_baseline_indices": source["baseline_indices"],
            "source_baseline_utility": source["baseline_utility"],
            "source_rankings": source["rankings"], "evaluations": [],
        }
        report["source_integrations"].append(integration)
        for batch in range(2):
            entropy = [seed, state["metadata"]["seed"], source["repeat"], batch]
            print(json.dumps({"state": state_name, "source_repeat": source["repeat"],
                              "batch": batch + 1, "stage": "started"}), flush=True)
            result = evaluate_saved_sets(
                **parameters, saved_calculation=source,
                rng=np.random.default_rng(np.random.SeedSequence(entropy)),
                n_paths=n_paths, **TERMINAL_SETTINGS)
            result.update(batch=batch + 1, stream_entropy=entropy)
            integration["evaluations"].append(result)
            write_json(result_file, report)
            print(json.dumps({"state": state_name, "source_repeat": source["repeat"],
                              "batch": batch + 1, "stage": "completed",
                              "seconds": result["total_seconds"], "rankings": result["rankings"]}), flush=True)
        first, second = integration["evaluations"]
        integration["evaluation_stability"] = {
            "raw": _stability(first, second, "raw", "kg"),
            "paired_gain": _stability(first, second, "paired_gain", "paired_gain"),
        }
        write_json(result_file, report)
    report["total_seconds"] = perf_counter() - started
    write_json(result_file, report)
    return report


def summarize(reports):
    """Equal-size independent evaluation batches, with fixed original scores."""
    integrations = []
    total_seconds = 0.
    for report in reports:
        for source in report["source_integrations"]:
            batches = source["evaluations"]
            total_seconds += sum(batch["total_seconds"] for batch in batches)
            maps = [{a["action_index"]: a for a in batch["actions_ranked"]}
                    for batch in batches]
            rows = []
            for index in sorted(maps[0]):
                row = {"action_index": index, "type": maps[0][index]["type"]}
                for metric in ("kg", "paired_gain"):
                    values = [entry[index][metric] for entry in maps]
                    errors = [entry[index][metric + "_standard_error"] for entry in maps]
                    row[metric] = float(np.mean(values))
                    row[metric + "_standard_error"] = float(np.linalg.norm(errors) / len(errors))
                    row["original_" + metric] = maps[0][index]["original_" + metric]
                    row[metric + "_minus_original"] = row[metric] - row["original_" + metric]
                    row[metric + "_batch_values"] = values
                    row[metric + "_batch_difference_standard_error"] = float(np.linalg.norm(errors))
                rows.append(row)
            integrations.append({
                "state": report["state"], "source_repeat": source["source_repeat"],
                "source_rankings": source["source_rankings"],
                "evaluation_rankings": [b["rankings"] for b in batches],
                "evaluation_stability": source["evaluation_stability"],
                "baseline_utility": float(np.mean([b["baseline_utility"] for b in batches])),
                "baseline_standard_error": float(np.linalg.norm(
                    [b["baseline_standard_error"] for b in batches]) / len(batches)),
                "source_baseline_utility": source["source_baseline_utility"],
                "actions": rows,
            })
    batches = [b for r in reports for s in r["source_integrations"] for b in s["evaluations"]]
    return {"integrations": integrations, "evaluation_seconds": total_seconds,
            "total_seconds": sum(r["total_seconds"] for r in reports),
            "new_physical_calls": 0, "new_objective_fantasies": 0,
            "new_terminal_selections": 0,
            "evaluation_batches": len(batches),
            "joint_evaluation_paths": sum(b["n_paths"] for b in batches),
            "fixed_set_evaluations": sum(b["fixed_set_evaluations"] for b in batches),
            "posterior_branch_evaluations": sum(b["posterior_branch_evaluations"] for b in batches),
            "interpretation": "Batch averages evaluate the same saved policies. Their Monte Carlo standard errors condition on the finite saved fantasies and sets. Source integrations have different policies and fantasies and are not pooled."}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--saved", type=Path, default=SAVED_DIAGNOSTIC)
    parser.add_argument("--state", choices=SAVED_STATES)
    parser.add_argument("--paths", type=int, default=2048)
    parser.add_argument("--seed", type=int, default=2026092581)
    args = parser.parse_args()
    states = [args.state] if args.state else list(SAVED_STATES)
    args.output.mkdir(parents=True, exist_ok=False)
    write_json(args.output / "protocol.json", {
        "states": states, "saved_diagnostic": str(args.saved), "n_paths": args.paths,
        "evaluation_batches_per_source_integration": 2, "seed": args.seed,
        "terminal_settings": TERMINAL_SETTINGS, "new_physical_calls": 0,
        "fixed_objects": "All saved actions, baseline sets, objective fantasies, branch masses and branch-specific posterior sets; no greedy selection or policy change.",
        "evaluation": "New joint paths independent of saved selection and fantasy streams; common evaluation random quantities across actions, branches and fantasies. Integrate branches then average fantasies within each path before computing paired Monte Carlo standard errors.",
        "interpretation": "Evaluation errors condition on saved finite fantasies and sets, and fitted working-model parameters. Descriptive ranks are not used to select actions or sets. No claim about outer-fantasy error, exact optimal KG or physical search performance.",
    })
    reports = []
    for state_name in states:
        report = evaluate_state(state_name, args.saved, args.output,
                                n_paths=args.paths, seed=args.seed)
        reports.append(report)
        print(json.dumps({"state": state_name, "stage": "state_completed",
                          "total_seconds": report["total_seconds"]}), flush=True)
    write_json(args.output / "diagnostic_summary.json", summarize(reports))


if __name__ == "__main__":
    main()
