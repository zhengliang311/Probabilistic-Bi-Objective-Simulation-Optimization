"""Timing-only P0+G0 decisions on 256/512 saved Tan response pairs.

The histories interleave distinct *physical* responses from two RZDT2 blocks;
the shared 64-call prefix in each block is counted once. Their order is
artificial and supports computational profiling only, not search inference.
"""

import argparse
from collections import Counter
import json
from pathlib import Path
import threading
from time import perf_counter

import psutil

from .adaptive_b_g0_step import AdaptiveStepSettings, choose_next_action
from .analyze_tan_initial_allocation import _preflight
from .run_tan_initial_allocation import OUTPUT_ROOT as SOURCE_ROOT, ROOT
from .tan_stress_benchmarks import TanStressBenchmark


PROBLEM = "RZDT2"
SEEDS = (2026100413, 2026100414)
SOURCE_RESPONSE_STREAM = 20261004
TIMING_ACTION_STREAM = 20261010
OUTPUT_ROOT = ROOT / "outputs/tan_g0_history_scale_20261004"
BUDGETS = (256, 512)
ARMS = ("A", "B", "C")
ARM_CODES = {"A": 1, "B": 2, "C": 3}


def _event(seed, code, row, category):
    return {"physical_identity": (seed, code, row["call"]),
            "category": category, "design": row["design"],
            "response": row["response"]}


def _round_robin(groups):
    return [group[index] for index in range(max(map(len, groups)))
            for group in groups if index < len(group)]


def _block_events(block):
    seed = block["geometry_seed"]
    arms = block["arms"]
    shared = arms["A"]["initial"][:64]
    if any(arms[arm]["initial"][:64] != shared for arm in ARMS):
        raise ValueError("three arms disagree on the physically shared responses")
    groups = [[_event(seed, 0, row, "shared") for row in shared]]
    for arm in ARMS:
        groups.append([_event(seed, ARM_CODES[arm], row, f"{arm}_initial")
                       for row in arms[arm]["initial"][64:]])
    for arm in ARMS:
        groups.append([_event(seed, ARM_CODES[arm], response, f"{arm}_learning")
                       for _, response in arms[arm]["actions"]])
    if [len(group) for group in groups] != [64, 64, 64, 64, 32, 32, 32]:
        raise ValueError("the saved block does not contain 352 distinct physical calls")
    return _round_robin(groups)


def physical_events(source=SOURCE_ROOT):
    """Return 704 unique RZDT2 physical observations without evaluator truth."""
    completion, blocks = _preflight(source)
    if completion["actual_physical_calls"] != 2112:
        raise ValueError("the v4.9 study is not complete")
    selected = {block["geometry_seed"]: block for block in blocks
                if block["problem"] == PROBLEM}
    if set(selected) != set(SEEDS):
        raise ValueError("the two RZDT2 source blocks are missing")
    if any(selected[seed]["protocol"]["response_stream"] != SOURCE_RESPONSE_STREAM
           for seed in SEEDS):
        raise ValueError("physical response streams differ from the saved study")
    per_seed = [_block_events(selected[seed]) for seed in SEEDS]
    events = _round_robin(per_seed)
    identities = [row["physical_identity"] for row in events]
    if (len(events) != 704 or len(set(identities)) != 704
            or Counter(seed for seed, _, _ in identities) != dict.fromkeys(SEEDS, 352)):
        raise ValueError("shared responses were duplicated or source calls are missing")
    return events


def timing_history(budget, source=SOURCE_ROOT):
    if budget not in BUDGETS:
        raise ValueError("timing budget must be 256 or 512 real responses")
    events = physical_events(source)[:budget]
    rows = [{"call": index, "design": row["design"],
             "response": row["response"]}
            for index, row in enumerate(events, 1)]
    if len({row["physical_identity"] for row in events}) != budget:
        raise ValueError("timing prefix repeats a physical observation")
    return rows, events


def plan(source=SOURCE_ROOT):
    events = physical_events(source)
    prefixes = {}
    for budget in BUDGETS:
        part = events[:budget]
        prefixes[str(budget)] = {
            "physical_responses": len(part),
            "unique_designs": len({tuple(row["design"]) for row in part}),
            "source_blocks": dict(Counter(str(row["physical_identity"][0])
                                          for row in part)),
            "categories": dict(Counter(row["category"] for row in part)),
        }
    return {"problem": PROBLEM, "available_unique_physical_responses": len(events),
            "source_response_stream": SOURCE_RESPONSE_STREAM,
            "prefixes": prefixes, "physical_calls_added": 0,
            "analytic_truth_queries": 0,
            "interpretation": "Artificially reordered saved physical responses; timing only."}


def _profile(call):
    """Measure internal decision timing and sampled peak process RSS."""
    process = psutil.Process()
    before = process.memory_info().rss
    peak = [before]
    stop = threading.Event()

    def sample():
        while not stop.wait(.02):
            peak[0] = max(peak[0], process.memory_info().rss)

    sampler = threading.Thread(target=sample, daemon=True)
    sampler.start()
    started = perf_counter()
    try:
        answer = call()
    finally:
        elapsed = perf_counter() - started
        stop.set()
        sampler.join()
        peak[0] = max(peak[0], process.memory_info().rss)
    return answer, elapsed, before, peak[0]


def run_timing(budget, source=SOURCE_ROOT, output_root=OUTPUT_ROOT):
    """Run exactly one model decision; no simulator or Tan evaluator is called."""
    output = Path(output_root) / f"{PROBLEM}_{budget}.json"
    if output.exists():
        raise FileExistsError(output)
    rows, events = timing_history(budget, source)
    domain = TanStressBenchmark(PROBLEM, "heteroscedastic_gaussian").domain
    settings = AdaptiveStepSettings()
    decision, wall, rss_before, rss_peak = _profile(lambda: choose_next_action(
        rows, domain, (1.1, 1.1), "G0", stream=TIMING_ACTION_STREAM,
        problem_code=2, arm_seed=2026100499, settings=settings))
    if (decision["calls_before"] != budget or decision["policy"] != "G0"
            or decision["candidate_diagnostics"]["candidate_rule"] != "coordinate"
            or len(decision["actions"]) != 16):
        raise ValueError("timed decision differs from P0+G0 numeric settings")
    result = {
        "problem": PROBLEM, "response_budget": budget,
        "physical_source_pairs": len(events),
        "distinct_training_designs": len({tuple(row["design"]) for row in rows}),
        "source_blocks": dict(Counter(str(row["physical_identity"][0])
                                      for row in events)),
        "source_response_stream": SOURCE_RESPONSE_STREAM,
        "diagnostic_action_stream": TIMING_ACTION_STREAM,
        "candidate_pool_size": len(decision["candidate_pool"]),
        "evaluated_actions": len(decision["actions"]),
        "numeric_settings": decision["settings"],
        "candidate_attempts": {
            "global": decision["candidate_diagnostics"]["global_attempts"],
            "guided": decision["candidate_diagnostics"]["guided_attempts"]},
        "decision_component_seconds": decision["seconds"],
        "decision_wall_seconds": wall,
        "rss_before_bytes": rss_before,
        "sampled_peak_rss_bytes": rss_peak,
        "sampled_peak_rss_increment_bytes": max(0, rss_peak - rss_before),
        "rss_sampling_interval_seconds": .02,
        "selected_type": decision["selected_type"],
        "physical_calls_added": 0, "validation_calls_added": 0,
        "analytic_truth_queries": 0,
        "evidence_scope": "computational timing only; assembled responses are not a search trajectory",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("plan", "run"))
    parser.add_argument("--source", type=Path, default=SOURCE_ROOT)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--budget", type=int, choices=BUDGETS)
    args = parser.parse_args()
    if args.command == "plan":
        result = plan(args.source)
    else:
        if args.budget is None:
            parser.error("run requires --budget 256 or 512")
        result = run_timing(args.budget, args.source, args.output_root)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
