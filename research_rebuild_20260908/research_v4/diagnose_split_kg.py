"""Compare coupled fantasy prefixes with independent selection and evaluation."""

import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np

from .diagnose_conditional_kg import PRIOR_DIAGNOSTIC, SAVED_STATES, prepare
from .diagnose_knowledge_gradient import TERMINAL_SETTINGS, _stability
from .fixed_search import write_json


PREFIXES = (8, 32)


def calculate(state_name, prior_folder, output, *, selection_paths=128,
              evaluation_paths=2048, seed=2026092591):
    from .conditional_knowledge_gradient import conditional_path_kg
    from .incumbent_policy import augment_with_incumbent
    from .prefix_utility_evaluation import evaluate_policy_prefixes

    started = perf_counter()
    state, actions, parameters, prior_file = prepare(state_name, prior_folder)
    labels = {a["action_index"]: a["type"] for a in actions}
    report = {
        "state": state_name, "source": state["source"], "prior_result_file": str(prior_file),
        "learning_calls": state["learning_calls"], "learning_designs": state["learning_designs"],
        "pool_size": len(state["pool"]), "actions": actions, "fit_seconds": state["fit_seconds"],
        "selection_paths": selection_paths, "evaluation_paths": evaluation_paths,
        "fantasy_prefixes": PREFIXES, "terminal_settings": TERMINAL_SETTINGS,
        "new_physical_calls": 0, "calculations": [],
    }
    result_file = output / f"{state_name}.json"
    write_json(result_file, report)
    for repeat in range(2):
        before = perf_counter()
        entropy = [seed, state["metadata"]["seed"], repeat]
        streams = np.random.SeedSequence(entropy).spawn(3)
        print(json.dumps({"state": state_name, "repeat": repeat + 1,
                          "stage": "selection_started"}), flush=True)
        selected = conditional_path_kg(
            **parameters, rng=np.random.default_rng(streams[0]),
            fantasy_rng=np.random.default_rng(streams[1]),
            n_paths=selection_paths, n_fantasies=max(PREFIXES), **TERMINAL_SETTINGS)
        for action in selected["actions"]:
            action["type"] = labels[action["action_index"]]
        selected = augment_with_incumbent(selected)
        selection_file = output / f"{state_name}_selection_{repeat + 1}.json"
        selected.update(stream_entropy=entropy,
                        stream_roles={"selection": [0], "fantasies": [1], "evaluation": [2]})
        write_json(selection_file, selected)
        selection_seconds = perf_counter() - before
        print(json.dumps({"state": state_name, "repeat": repeat + 1,
                          "stage": "evaluation_started", "selection_seconds": selection_seconds,
                          "incumbent_replacements": selected["incumbent_replacements"]}), flush=True)
        saved = {key: value for key, value in selected.items() if key != "actions"}
        saved["actions_ranked"] = selected["actions"]
        evaluated = evaluate_policy_prefixes(
            **parameters, saved_calculation=saved, rng=np.random.default_rng(streams[2]),
            prefixes=PREFIXES, n_paths=evaluation_paths, **TERMINAL_SETTINGS)
        selection_prefix_seconds = {
            str(n): selected["joint_draw_seconds"] + selected["baseline_seconds"] + sum(
                row["action_setup_seconds"] + sum(row["fantasy_seconds"][:n])
                for row in selected["actions"])
            for n in PREFIXES
        }
        record = {
            "repeat": repeat + 1, "stream_entropy": entropy, "selection_file": str(selection_file),
            "selection_seconds": selection_seconds,
            "selection_prefix_arithmetic_seconds": selection_prefix_seconds,
            "posterior_terminal_solves": selected["posterior_terminal_solves"],
            "incumbent_replacements": selected["incumbent_replacements"],
            "evaluation": evaluated, "total_seconds": perf_counter() - before,
        }
        report["calculations"].append(record)
        write_json(result_file, report)
        print(json.dumps({"state": state_name, "repeat": repeat + 1, "stage": "completed",
                          "total_seconds": record["total_seconds"],
                          "prefix_rankings": [{"n_fantasies": p["n_fantasies"],
                                               "rankings": p["rankings"]}
                                              for p in evaluated["prefixes"]]}), flush=True)
    report["stability"] = {}
    for n in PREFIXES:
        repeats = [next(p for p in c["evaluation"]["prefixes"] if p["n_fantasies"] == n)
                   for c in report["calculations"]]
        report["stability"][str(n)] = {
            "raw": _stability(*repeats, "raw", "kg"),
            "paired_gain": _stability(*repeats, "paired_gain", "paired_gain"),
        }
    report["total_seconds"] = perf_counter() - started
    write_json(result_file, report)
    return report


def summarize(reports):
    calculations = [c for r in reports for c in r["calculations"]]
    states = [{"state": r["state"], "stability": r["stability"],
               "calculations": r["calculations"]} for r in reports]
    return {
        "states": states, "full_integrations": len(calculations),
        "objective_fantasies": sum(len(r["actions"]) * max(PREFIXES) * len(r["calculations"])
                                   for r in reports),
        "posterior_terminal_solves": sum(c["posterior_terminal_solves"] for c in calculations),
        "selection_seconds": sum(c["selection_seconds"] for c in calculations),
        "evaluation_seconds": sum(c["evaluation"]["total_seconds"] for c in calculations),
        "total_seconds": sum(r["total_seconds"] for r in reports),
        "new_physical_calls": 0,
        "interpretation": "Two independent full numerical integrations per fixed state. Prefix comparisons share selection, fantasy and evaluation quantities at corresponding indices. Path MCSE and conditional outer MCSE describe different conditional errors and are not total uncertainty. Timed prefix arithmetic is not a separately executed end-to-end run.",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--prior", type=Path, default=PRIOR_DIAGNOSTIC)
    parser.add_argument("--state", choices=SAVED_STATES)
    parser.add_argument("--selection-paths", type=int, default=128)
    parser.add_argument("--evaluation-paths", type=int, default=2048)
    parser.add_argument("--seed", type=int, default=2026092591)
    args = parser.parse_args()
    states = [args.state] if args.state else list(SAVED_STATES)
    args.output.mkdir(parents=True, exist_ok=False)
    write_json(args.output / "protocol.json", {
        "states": states, "prior_diagnostic": str(args.prior),
        "selection_paths": args.selection_paths, "evaluation_paths": args.evaluation_paths,
        "fantasy_prefixes": PREFIXES, "independent_full_integrations": 2, "seed": args.seed,
        "terminal_settings": TERMINAL_SETTINGS, "new_physical_calls": 0,
        "randomization": "Three independent child streams per integration: selection paths, objective fantasies, evaluation paths. Prefix 8 reuses the first eight of 32 fantasies; branch probabilities are integrated analytically.",
        "policy": "Use only selection-path utilities to compare each branch's greedy set and A0; evaluate the resulting fixed set and original greedy set on independent paths. Retain negative evaluated gains.",
        "scope": "Same saved learning states, fixed sixteen actions and working-model parameters. No physical search, held-out validation responses or evaluator truth.",
    })
    reports = []
    for state_name in states:
        report = calculate(state_name, args.prior, args.output,
                           selection_paths=args.selection_paths, evaluation_paths=args.evaluation_paths,
                           seed=args.seed)
        reports.append(report)
        print(json.dumps({"state": state_name, "stage": "state_completed",
                          "total_seconds": report["total_seconds"], "stability": report["stability"]}), flush=True)
    write_json(args.output / "diagnostic_summary.json", summarize(reports))


if __name__ == "__main__":
    main()
