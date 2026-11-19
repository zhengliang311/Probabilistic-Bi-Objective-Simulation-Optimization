"""Fresh design-dependent Weibull tail responses on six saved feasible paths.

The first arm can stop after 136 calls and then resume to 257. Each complete
vector response has its own call-indexed random stream and is saved once.
"""

import argparse
import json
from math import isfinite
from pathlib import Path

import numpy as np

from .run_tan_stress_fixed_sequences import (
    PROBLEM_CODE, ROOT, TOTAL_CALLS, _existing_responses, _fixed_designs,
    _source_from_manifest)
from .tan_tail_shape_benchmarks import TanTailShapeBenchmark


MANIFEST = ROOT / "reviews/tan_risk_aware_action_manifest_20260927.json"
OUTPUT_ROOT = ROOT / "outputs/tan_tail_shape_fixed_20260928"
REGIME = "heteroscedastic_weibull_shape"
SEED_SCHEME = (
    "SeedSequence([20260928, problem_code, source_seed, 3, one_based_call])")


def _seeded_rng(problem, source_seed, call):
    return np.random.default_rng(np.random.SeedSequence(
        [20260928, PROBLEM_CODE[problem], source_seed, 3, call]))


def run(manifest, output, problem, source_seed, stop=TOTAL_CALLS):
    if problem not in PROBLEM_CODE:
        raise ValueError("unknown Tan problem")
    if (type(source_seed) is not int or source_seed < 0
            or type(stop) is not int or not 1 <= stop <= TOTAL_CALLS):
        raise ValueError("source_seed must be nonnegative; stop must be in 1..257")

    source = _source_from_manifest(manifest, problem, source_seed, "feasible")
    benchmark = TanTailShapeBenchmark(problem)
    designs = _fixed_designs(source, problem, source_seed, benchmark.domain,
                             "feasible")
    output = Path(output)
    protocol = {
        "problem": problem, "source_seed": source_seed,
        "regime": REGIME, "source_rule": "feasible",
        "source": str(source.resolve()), "total_calls": TOTAL_CALLS,
        "seed_scheme": SEED_SCHEME,
    }
    protocol_path = output / "protocol.json"
    if protocol_path.exists():
        if json.loads(protocol_path.read_text(encoding="utf-8")) != protocol:
            raise ValueError("existing output belongs to another tail-shape sequence")
    else:
        if output.exists() and any(output.iterdir()):
            raise ValueError("nonempty output lacks its tail-shape protocol")
        output.mkdir(parents=True, exist_ok=True)
        protocol_path.write_text(json.dumps(protocol, indent=2), encoding="utf-8")

    responses_path = output / "responses.jsonl"
    completed = _existing_responses(responses_path, designs, benchmark.domain)
    pending_path = output / "pending.json"
    if pending_path.exists():
        pending = json.loads(pending_path.read_text(encoding="utf-8"))
        if (completed == 0 or pending.get("call") != completed
                or pending.get("design") != list(designs[completed - 1])):
            raise RuntimeError("unresolved physical response; reconcile pending.json")
        pending_path.unlink()
    if stop < completed:
        raise ValueError("requested stop precedes already saved responses")

    with responses_path.open("a", encoding="utf-8") as stream:
        for index in range(completed, stop):
            design = designs[index]
            call = index + 1
            pending_path.write_text(json.dumps({"call": call, "design": list(design)}),
                                    encoding="utf-8")
            response = benchmark.make_simulator(
                _seeded_rng(problem, source_seed, call))(design)
            if len(response) != 3 or not all(isfinite(float(y)) for y in response):
                raise ValueError("tail-shape simulator returned an invalid vector")
            stream.write(json.dumps({"call": call, "design": list(design),
                                     "response": list(response)}) + "\n")
            stream.flush()
            pending_path.unlink()

    summary = {
        "problem": problem, "source_seed": source_seed,
        "regime": REGIME, "source_rule": "feasible",
        "source": str(source.resolve()), "completed": stop,
        "remaining": TOTAL_CALLS - stop,
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2),
                                         encoding="utf-8")
    return summary


def arms(manifest=MANIFEST):
    pairs = json.loads(Path(manifest).read_text(encoding="utf-8"))["pairs"]
    result = tuple((row["problem"], row["seed"]) for row in pairs)
    if len(result) != 6 or len(set(result)) != 6:
        raise ValueError("expected six distinct saved Tan feasible paths")
    return result


def arm_dir(problem, source_seed, output_root=OUTPUT_ROOT):
    return Path(output_root) / "arms" / f"{problem}_{source_seed}_{REGIME}"


def pilot(manifest=MANIFEST, output_root=OUTPUT_ROOT):
    problem, source_seed = arms(manifest)[0]
    return run(manifest, arm_dir(problem, source_seed, output_root),
               problem, source_seed, stop=136)


def complete(manifest=MANIFEST, output_root=OUTPUT_ROOT):
    summaries = [run(manifest, arm_dir(problem, source_seed, output_root),
                     problem, source_seed)
                 for problem, source_seed in arms(manifest)]
    return {"arms": len(summaries),
            "completed_physical_responses": sum(row["completed"] for row in summaries),
            "regime": REGIME}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("pilot", "complete"))
    args = parser.parse_args()
    print(json.dumps(globals()[args.stage](), ensure_ascii=False))


if __name__ == "__main__":
    main()
