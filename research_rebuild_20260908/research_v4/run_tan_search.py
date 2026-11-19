"""CLI and truth evaluation separated from the black-box search implementation."""

import argparse
import json
from pathlib import Path

import numpy as np

from .fixed_search import SearchConfig, run_fixed_search, write_json
from .tan_benchmarks import TanBenchmark
from .terminal import hypervolume_2d


REFERENCES = {"RZDT1": (1.1, 1.1), "RZDT2": (1.1, 1.1), "RZDT5": (1.1, 4.4)}


def evaluate_saved(output, benchmark, reference):
    """Called only after validation has finished; truth never reaches search."""
    output = Path(output)
    summary = json.loads((output / "summary.json").read_text(encoding="utf-8"))
    selection = json.loads((output / "selection.json").read_text(encoding="utf-8"))
    archive = []
    for line in (output / "events.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row["event"] == "decision" and row["phase"] != "validation":
            archive.append(tuple(row["design"]))

    def safe(designs):
        return [tuple(x) for x in designs if benchmark.violation_probability(x) <= .05]

    def hv(designs):
        return hypervolume_2d(np.asarray([benchmark.mean_response(x)[:2] for x in safe(designs)]).reshape(-1, 2), reference)

    front = benchmark.reference_designs()
    optimum = hv(front)
    selected = selection["designs"]
    returned = [v["design"] for v in summary["validation"] if v["accepted"]]
    unsafe = len(returned) - len(safe(returned))
    metrics = {
        "reference_hv": optimum, "archive_feasible_hv_ratio": hv(archive) / optimum,
        "terminal_pool_feasible_hv_ratio": hv(selection["pool_designs"]) / optimum,
        "selected_feasible_hv_ratio": hv(selected) / optimum,
        "returned_feasible_hv_ratio": hv(returned) / optimum,
        "selected_count": len(selected), "returned_count": len(returned),
        "selected_unsafe_count": len(selected) - len(safe(selected)),
        "returned_unsafe_count": unsafe, "empty_return": not returned,
        "safe_and_90percent_hv": unsafe == 0 and hv(returned) / optimum >= .9,
        "exact_front_designs_evaluated": len(set(archive).intersection(front)),
        "selected_truth": [{"design": x, "mean": benchmark.mean_response(x)[:2],
                            "violation_probability": benchmark.violation_probability(x)} for x in selected],
        "interpretation": "single development run; no success-rate inference",
    }
    write_json(output / "evaluation.json", metrics)
    return metrics


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--problem", choices=REFERENCES, required=True)
    parser.add_argument("--model", choices=("isotropic", "ard"), required=True)
    parser.add_argument("--seed", type=int, required=True)
    args = parser.parse_args()
    benchmark = TanBenchmark(args.problem)
    mode = int(args.model == "ard")
    # Match initial design locations across models, while all physical responses
    # use disjoint model-specific streams (no common-random-number simulation).
    initial_rng = np.random.default_rng(np.random.SeedSequence([args.seed, 0]))
    stream_roles = {"candidate": 1, "utility": 2, "learning_response": 3, "validation_response": 4}
    rngs = {name: np.random.default_rng(np.random.SeedSequence([args.seed, mode, role]))
            for name, role in stream_roles.items()}
    summary = run_fixed_search(
        benchmark.spec, benchmark.make_simulator(rngs["learning_response"]),
        benchmark.make_simulator(rngs["validation_response"]), REFERENCES[args.problem],
        args.output, SearchConfig(ard=bool(mode)), initial_rng, rngs["candidate"], rngs["utility"],
        metadata={"problem": args.problem, "model": args.model, "seed": args.seed,
                  "stream_entropy": {name: [args.seed, mode, role] for name, role in stream_roles.items()},
                  "initial_design_entropy": [args.seed, 0]})
    metrics = evaluate_saved(args.output, benchmark, REFERENCES[args.problem])
    print(json.dumps({"output": str(args.output), "calls": summary["attempted"],
                      "seconds": summary["wall_seconds"], **metrics}), flush=True)


if __name__ == "__main__":
    main()
