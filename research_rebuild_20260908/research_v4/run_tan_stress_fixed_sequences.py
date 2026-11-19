"""Generate fresh stress responses on saved Tan design sequences.

Each response uses a call-indexed independent random stream. A stopped run
resumes from its saved JSONL without regenerating recorded responses.
"""

import argparse
import json
from math import isfinite
from pathlib import Path

import numpy as np

from .tan_stress_benchmarks import TanStressBenchmark


ROOT = Path(__file__).resolve().parents[1]
TOTAL_CALLS = 257
PROBLEM_CODE = {"RZDT1": 1, "RZDT2": 2, "RZDT5": 5}
REGIME_CODE = {"heteroscedastic_gaussian": 1, "heteroscedastic_skew": 2}
SEED_SCHEME = "SeedSequence([20260927, problem_code, source_seed, regime_code, one_based_call])"
FEASIBLE_SEED_SCHEME = (
    "SeedSequence([20260927, problem_code, source_seed, regime_code, "
    "source_rule_code_2, one_based_call])")
SOURCE_ACTION_RULE = {"blind": "periodic_lcb_c16",
                      "feasible": "periodic_lcb_c16_feasible"}


def _path(value):
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def _source_from_manifest(manifest, problem, seed, source_rule="blind"):
    pairs = json.loads(Path(manifest).read_text(encoding="utf-8"))["pairs"]
    matches = [row for row in pairs if row["problem"] == problem and row["seed"] == seed]
    if len(matches) != 1:
        raise ValueError("manifest must identify exactly one original pair")
    return _path(matches[0][source_rule])


def _fixed_designs(source, problem, seed, domain, source_rule="blind"):
    summary = json.loads((source / "summary.json").read_text(encoding="utf-8"))
    protocol = json.loads((source / "protocol.json").read_text(encoding="utf-8"))
    if (summary["status"] != "paused_learning" or summary["attempted"] != TOTAL_CALLS
            or summary["completed"] != TOTAL_CALLS or summary["validation_calls"] != 0
            or summary["phase_attempted"] != {"initialization": 128, "learning": 129}
            or protocol["seed"] != seed or protocol["metadata"]["problem"] != problem
            or protocol["config"]["action_allocation_rule"] !=
            SOURCE_ACTION_RULE[source_rule]):
        raise ValueError("source is not the requested completed 257-response arm")
    designs = []
    pending = None
    with (source / "events.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            event = json.loads(line)
            if event["event"] == "decision":
                phase = "initialization" if len(designs) < 128 else "learning"
                if (pending is not None or event["phase"] != phase
                        or event["calls_before"] != len(designs)
                        or event["replications"] != 1):
                    raise ValueError("source decision chronology is inconsistent")
                pending = domain.validate_design(event["design"])
            elif event["event"] == "responses":
                phase = "initialization" if len(designs) < 128 else "learning"
                if (pending is None or event["phase"] != phase
                        or event["design"] != list(pending)
                        or event["attempted"] != len(designs) + 1
                        or event["completed"] != len(designs) + 1
                        or len(event["values"]) != 1 or len(event["values"][0]) != 3
                        or not all(isfinite(float(y)) for y in event["values"][0])):
                    raise ValueError("source response chronology is inconsistent")
                designs.append(pending)
                pending = None
    if pending is not None or len(designs) != TOTAL_CALLS:
        raise ValueError("source does not contain exactly 257 completed responses")
    return tuple(designs)


def _existing_responses(path, designs, domain):
    if not path.exists():
        return 0
    count = 0
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if (set(row) != {"call", "design", "response"}
                    or count >= TOTAL_CALLS or row["call"] != count + 1
                    or domain.validate_design(row["design"]) != designs[count]
                    or len(row["response"]) != 3
                    or not all(type(y) in (int, float) and isfinite(y)
                               for y in row["response"])):
                raise ValueError("existing stress response log is inconsistent")
            count += 1
    return count


def _seeded_rng(problem, seed, regime, call, source_rule="blind",
                response_stream=20260927):
    entropy = [response_stream, PROBLEM_CODE[problem], seed, REGIME_CODE[regime]]
    if source_rule == "feasible":
        entropy.append(2)
    entropy.append(call)
    return np.random.default_rng(np.random.SeedSequence(entropy))


def run(manifest, output, problem, seed, regime, stop=TOTAL_CALLS,
        source_rule="blind", response_stream=20260927):
    if (problem not in PROBLEM_CODE or regime not in REGIME_CODE
            or source_rule not in SOURCE_ACTION_RULE):
        raise ValueError("unknown problem, stress regime, or source rule")
    if (type(seed) is not int or type(stop) is not int or not 1 <= stop <= TOTAL_CALLS
            or type(response_stream) is not int or response_stream < 0):
        raise ValueError("seed and response stream must be nonnegative integers; stop must be in 1..257")
    source = _source_from_manifest(manifest, problem, seed, source_rule)
    benchmark = TanStressBenchmark(problem, regime)
    designs = _fixed_designs(source, problem, seed, benchmark.domain, source_rule)
    output = Path(output)
    protocol = {"problem": problem, "seed": seed, "regime": regime,
                "source": str(source.resolve()), "total_calls": TOTAL_CALLS,
                "seed_scheme": SEED_SCHEME if source_rule == "blind"
                else FEASIBLE_SEED_SCHEME}
    if response_stream != 20260927:
        protocol["response_stream"] = response_stream
        protocol["seed_scheme"] = protocol["seed_scheme"].replace(
            "20260927", str(response_stream), 1)
    if source_rule == "feasible":
        protocol["source_rule"] = source_rule
    protocol_path = output / "protocol.json"
    if protocol_path.exists():
        if json.loads(protocol_path.read_text(encoding="utf-8")) != protocol:
            raise ValueError("existing output belongs to another stress sequence")
    else:
        if output.exists() and any(output.iterdir()):
            raise ValueError("nonempty output lacks its stress protocol")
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
                _seeded_rng(problem, seed, regime, call, source_rule,
                            response_stream))(design)
            if len(response) != 3 or not all(isfinite(float(y)) for y in response):
                raise ValueError("stress simulator returned an invalid vector")
            stream.write(json.dumps({"call": call, "design": list(design),
                                     "response": list(response)}) + "\n")
            stream.flush()
            pending_path.unlink()
    summary = {"problem": problem, "seed": seed, "regime": regime,
               "source": str(source.resolve()), "completed": stop,
               "remaining": TOTAL_CALLS - stop}
    if source_rule == "feasible":
        summary["source_rule"] = source_rule
    if response_stream != 20260927:
        summary["response_stream"] = response_stream
    (output / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--problem", required=True, choices=tuple(PROBLEM_CODE))
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--regime", required=True, choices=tuple(REGIME_CODE))
    parser.add_argument("--source-rule", choices=tuple(SOURCE_ACTION_RULE), default="blind")
    parser.add_argument("--response-stream", type=int, default=20260927)
    parser.add_argument("--stop", type=int, default=TOTAL_CALLS)
    args = parser.parse_args()
    print(json.dumps(run(args.manifest, args.output, args.problem, args.seed,
                         args.regime, args.stop, args.source_rule,
                         args.response_stream), indent=2))
