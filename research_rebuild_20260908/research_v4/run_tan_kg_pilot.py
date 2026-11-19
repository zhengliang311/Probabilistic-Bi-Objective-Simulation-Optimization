"""Advance one of Tan's isotropic single-response KG development runs."""

import argparse
import json
from pathlib import Path

from .sequential_kg_search import SequentialKGConfig, run_sequential_kg
from .tan_benchmarks import TanBenchmark


REFERENCES = {"RZDT1": (1.1, 1.1), "RZDT2": (1.1, 1.1), "RZDT5": (1.1, 4.4)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--new-learning-calls", type=int, default=8)
    parser.add_argument("--seed", type=int, default=2026092611)
    parser.add_argument("--problem", choices=tuple(REFERENCES), default="RZDT2")
    parser.add_argument("--kg-numeric-rule", choices=("legacy", "explicit_active"), default="legacy")
    parser.add_argument("--candidate-rule", choices=("baseline", "coordinate"), default="baseline")
    parser.add_argument("--shortlist-rule", choices=("baseline", "terminal_support"), default="baseline")
    parser.add_argument("--action-allocation-rule", choices=("baseline", "periodic_lcb_c16",
                                                          "periodic_lcb_c16_feasible"),
                        default="baseline")
    fallback = parser.add_mutually_exclusive_group()
    fallback.add_argument("--zero-utility-fallback", action="store_true")
    fallback.add_argument("--all-zero-paired-fallback", action="store_true")
    args = parser.parse_args()
    benchmark = TanBenchmark(args.problem)
    result = run_sequential_kg(
        benchmark.spec, benchmark.make_simulator, REFERENCES[args.problem], args.output,
        config=SequentialKGConfig(zero_utility_fallback=args.zero_utility_fallback,
                                  all_zero_paired_fallback=args.all_zero_paired_fallback,
                                  kg_numeric_rule=args.kg_numeric_rule,
                                  candidate_rule=args.candidate_rule,
                                  shortlist_rule=args.shortlist_rule,
                                  action_allocation_rule=args.action_allocation_rule),
        seed=args.seed, max_new_learning_calls=args.new_learning_calls,
        resume=args.resume, metadata={"problem": args.problem, "model": "isotropic"})
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
