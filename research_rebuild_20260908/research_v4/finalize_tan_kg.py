"""Finalize a completed Tan KG learning run using its fixed saved protocol."""

import argparse
import json
from pathlib import Path

from .sequential_kg_search import finalize_sequential_kg
from .tan_benchmarks import TanBenchmark


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--new-validation-calls", type=int)
    args = parser.parse_args()
    protocol = json.loads((args.output / "protocol.json").read_text(encoding="utf-8"))
    benchmark = TanBenchmark(protocol["metadata"]["problem"])
    result = finalize_sequential_kg(benchmark.spec, benchmark.make_simulator, args.output,
                                    max_new_validation_calls=args.new_validation_calls)
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
