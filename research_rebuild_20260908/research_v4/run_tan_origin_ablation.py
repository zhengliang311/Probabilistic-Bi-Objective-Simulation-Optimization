"""Fresh fixed-budget comparisons of scoring origins, weights or terminal archives."""

import argparse
import json
from pathlib import Path

import numpy as np

from .fixed_search import SearchConfig, run_fixed_search
from .run_tan_search import REFERENCES, evaluate_saved
from .tan_benchmarks import TanBenchmark


def experiment_streams(seed, model, origin_rule, *, weight_rule=None, terminal_archive_rule=None):
    """Match initial locations, with disjoint physical response streams.

    Numerical candidate/utility streams share starting seeds across
    comparison arms. Physical simulation innovations never use common random numbers.
    """
    model_index = ("isotropic", "ard").index(model)
    if terminal_archive_rule is not None:
        arm = ("chronological", "predicted_front").index(terminal_archive_rule)
    elif weight_rule is not None:
        arm = ("standard", "extreme").index(weight_rule)
    else:
        arm = ("observed", "sample_min").index(origin_rule)
    entropy = {"candidate": [seed, model_index, 1],
               "utility": [seed, model_index, 2],
               "learning_response": [seed, model_index, 3, arm],
               "validation_response": [seed, model_index, 4, arm]}
    initial_entropy = [seed, 0]
    rngs = {name: np.random.default_rng(np.random.SeedSequence(value))
            for name, value in entropy.items()}
    return (np.random.default_rng(np.random.SeedSequence(initial_entropy)), rngs,
            {"model": model, "origin_rule": origin_rule,
             "weight_rule": weight_rule or "standard", "seed": seed,
             "terminal_archive_rule": terminal_archive_rule or "chronological",
             "stream_entropy": entropy, "initial_design_entropy": initial_entropy})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--problem", choices=REFERENCES, required=True)
    parser.add_argument("--model", choices=("isotropic", "ard"), required=True)
    comparison = parser.add_mutually_exclusive_group(required=True)
    comparison.add_argument("--origin-rule", choices=("observed", "sample_min"))
    comparison.add_argument("--weight-rule", choices=("standard", "extreme"))
    comparison.add_argument("--terminal-archive-rule", choices=("chronological", "predicted_front"))
    parser.add_argument("--seed", type=int, required=True)
    args = parser.parse_args()
    benchmark = TanBenchmark(args.problem)
    origin_rule = args.origin_rule or "sample_min"
    initial_rng, rngs, metadata = experiment_streams(
        args.seed, args.model, origin_rule, weight_rule=args.weight_rule,
        terminal_archive_rule=args.terminal_archive_rule)
    metadata["problem"] = args.problem
    summary = run_fixed_search(
        benchmark.spec, benchmark.make_simulator(rngs["learning_response"]),
        benchmark.make_simulator(rngs["validation_response"]), REFERENCES[args.problem],
        args.output, SearchConfig(ard=args.model == "ard", origin_rule=origin_rule,
                                  weight_rule=args.weight_rule or "standard",
                                  terminal_archive_rule=args.terminal_archive_rule or "chronological"),
        initial_rng, rngs["candidate"], rngs["utility"], metadata=metadata)
    metrics = evaluate_saved(args.output, benchmark, REFERENCES[args.problem])
    print(json.dumps({"output": str(args.output), "calls": summary["attempted"],
                      "wall_seconds": summary["wall_seconds"],
                      **{key: metrics[key] for key in (
                          "archive_feasible_hv_ratio", "terminal_pool_feasible_hv_ratio",
                          "selected_feasible_hv_ratio", "returned_feasible_hv_ratio",
                          "returned_unsafe_count", "safe_and_90percent_hv")}}), flush=True)


if __name__ == "__main__":
    main()
