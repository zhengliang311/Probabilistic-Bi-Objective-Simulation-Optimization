"""Prepare and run the shared 128-response start of a Tan adaptive pilot.

Only the first 128 *decision* identities are read from an earlier run. Earlier
responses and all later designs are outside this input. A response is recorded
once, and an unresolved physical attempt is never silently repeated.
"""

import argparse
import json
from collections import Counter
from math import isfinite
from pathlib import Path

import numpy as np

from .run_tan_stress_fixed_sequences import PROBLEM_CODE, ROOT, _source_from_manifest
from .run_tan_tail_shape_fixed_sequences import MANIFEST
from .tan_stress_benchmarks import TanStressBenchmark


RESPONSE_STREAM = 20260930
INITIAL_CALLS = 128
OUTPUT_ROOT = ROOT / "outputs/tan_adaptive_learning_20260930"
POLICY_CODE = {"shared": 0, "B": 1, "G0": 2}
SEED_SCHEME = (
    "SeedSequence([response_stream, problem_code, arm_seed, policy_code, "
    "one_based_call])")


def seeded_response_rng(stream, problem, arm_seed, policy_code, one_based_call):
    """Independent full-vector response stream for each actual simulator call."""
    if (problem not in PROBLEM_CODE or policy_code not in POLICY_CODE.values()
            or any(type(value) is not int or value < 0
            for value in (stream, arm_seed, policy_code, one_based_call))
            or one_based_call == 0):
        raise ValueError("invalid response-stream identity")
    return np.random.default_rng(np.random.SeedSequence(
        [stream, PROBLEM_CODE[problem], arm_seed, policy_code, one_based_call]))


def initial_designs_from_source(manifest, problem, arm_seed):
    """Extract initial decision identities without parsing old response lines."""
    if problem not in PROBLEM_CODE or type(arm_seed) is not int:
        raise ValueError("unknown Tan arm")
    source = _source_from_manifest(manifest, problem, arm_seed, "feasible")
    protocol = json.loads((source / "protocol.json").read_text(encoding="utf-8"))
    summary = json.loads((source / "summary.json").read_text(encoding="utf-8"))
    config = protocol["config"]
    if (protocol["seed"] != arm_seed or protocol["metadata"]["problem"] != problem
            or config["initial_designs"] != 16 or config["initial_replications"] != 8
            or config["action_allocation_rule"] != "periodic_lcb_c16_feasible"
            or summary["phase_attempted"]["initialization"] != INITIAL_CALLS
            or summary["phase_attempted"]["learning"] < 1):
        raise ValueError("source is not the specified feasible Tan arm")
    domain = TanStressBenchmark(problem, "heteroscedastic_gaussian").domain
    designs = []
    with (source / "events.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            # The producer writes an event key first. Leave all response values
            # uninterpreted and stop before any learning-stage decision.
            if not line.startswith('{"event": "decision"'):
                continue
            event = json.loads(line)
            if (event["phase"] != "initialization"
                    or event["calls_before"] != len(designs)
                    or event["replications"] != 1):
                raise ValueError("source initial-design chronology is inconsistent")
            designs.append(domain.validate_design(event["design"]))
            if len(designs) == INITIAL_CALLS:
                break
    counts = Counter(designs)
    if (len(designs) != INITIAL_CALLS or len(counts) != 16
            or any(count != 8 for count in counts.values())
            or any(len(set(designs[i:i + 8])) != 1 for i in range(0, INITIAL_CALLS, 8))):
        raise ValueError("source is not 16 distinct designs with eight replications each")
    return source, tuple(designs)


def prepare_initialization(manifest, output, problem, arm_seed):
    """Save the complete initial design schedule before any fresh response."""
    source, designs = initial_designs_from_source(manifest, problem, arm_seed)
    output = Path(output)
    protocol = {
        "problem": problem, "arm_seed": arm_seed, "source": str(source.resolve()),
        "regime": "heteroscedastic_gaussian", "response_stream": RESPONSE_STREAM,
        "initial_calls": INITIAL_CALLS, "policy_codes": POLICY_CODE,
        "seed_scheme": SEED_SCHEME,
    }
    schedule = {"problem": problem, "arm_seed": arm_seed,
                "designs": [list(design) for design in designs]}
    protocol_path = output / "protocol.json"
    schedule_path = output / "initial_designs.json"
    if output.exists():
        if (not protocol_path.exists() or not schedule_path.exists()
                or json.loads(protocol_path.read_text(encoding="utf-8")) != protocol
                or json.loads(schedule_path.read_text(encoding="utf-8")) != schedule):
            raise ValueError("existing initialization output has another schedule")
    else:
        output.mkdir(parents=True)
        protocol_path.write_text(json.dumps(protocol, indent=2), encoding="utf-8")
        schedule_path.write_text(json.dumps(schedule, indent=2), encoding="utf-8")
    return designs


def read_initial_responses(output, designs):
    """Read only new-stream observations and verify their call order."""
    path = Path(output) / "responses.jsonl"
    if not path.exists():
        return []
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    if (len(rows) > INITIAL_CALLS or any(
            set(row) != {"call", "design", "response"}
            or row["call"] != index + 1
            or row["design"] != list(designs[index])
            or len(row["response"]) != 3
            or not all(type(value) in (int, float) and isfinite(value)
                       for value in row["response"])
            for index, row in enumerate(rows))):
        raise ValueError("initialization response log does not match its schedule")
    return rows


def run_initialization(manifest, output, problem, arm_seed, stop=INITIAL_CALLS):
    """Evaluate an affordable prefix; one call yields the full (Y1,Y2,G)."""
    if type(stop) is not int or not 0 <= stop <= INITIAL_CALLS:
        raise ValueError("stop must be an integer in 0..128")
    designs = prepare_initialization(manifest, output, problem, arm_seed)
    output = Path(output)
    rows = read_initial_responses(output, designs)
    if (output / "pending.json").exists():
        raise RuntimeError("unresolved physical attempt; reconcile pending.json")
    if stop < len(rows):
        raise ValueError("requested stop precedes completed responses")
    benchmark = TanStressBenchmark(problem, "heteroscedastic_gaussian")
    with (output / "responses.jsonl").open("a", encoding="utf-8") as stream:
        for index in range(len(rows), stop):
            call = index + 1
            design = designs[index]
            (output / "pending.json").write_text(
                json.dumps({"call": call, "design": list(design)}), encoding="utf-8")
            try:
                rng = seeded_response_rng(RESPONSE_STREAM, problem, arm_seed,
                                          POLICY_CODE["shared"], call)
                response = benchmark.make_simulator(rng)(design)
                if len(response) != 3 or not all(isfinite(float(value)) for value in response):
                    raise ValueError("simulator returned an invalid full response")
            except Exception as exc:
                (output / "failure.json").write_text(json.dumps({
                    "attempted": call, "completed": len(rows), "error": repr(exc)}),
                    encoding="utf-8")
                raise
            row = {"call": call, "design": list(design),
                   "response": [float(value) for value in response]}
            stream.write(json.dumps(row) + "\n")
            stream.flush()
            rows.append(row)
            (output / "pending.json").unlink()
    summary = {"problem": problem, "arm_seed": arm_seed,
               "response_stream": RESPONSE_STREAM, "attempted": len(rows),
               "completed": len(rows), "remaining_initial_calls": INITIAL_CALLS - len(rows)}
    (output / "summary.json").write_text(json.dumps(summary, indent=2),
                                            encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--problem", choices=tuple(PROBLEM_CODE), required=True)
    parser.add_argument("--arm-seed", type=int, required=True)
    parser.add_argument("--stop", type=int, default=INITIAL_CALLS)
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    if args.prepare_only:
        designs = prepare_initialization(args.manifest, args.output,
                                         args.problem, args.arm_seed)
        print(json.dumps({"initial_designs_saved": len(designs),
                          "output": str(args.output)}))
    else:
        print(json.dumps(run_initialization(args.manifest, args.output,
                                            args.problem, args.arm_seed, args.stop)))


if __name__ == "__main__":
    main()
