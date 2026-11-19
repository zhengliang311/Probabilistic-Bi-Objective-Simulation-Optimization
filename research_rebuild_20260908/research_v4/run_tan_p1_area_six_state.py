"""Prospective six-block P1+B versus objective-area fallback comparison.

Only ``run-initializations`` and ``run-triggered`` make complete-vector Tan
simulator calls. The six shared 128-call starts, pre-response screening, and
triggered two-policy continuations are saved separately from earlier trials.
"""

import argparse
import json
from pathlib import Path

from .adaptive_b_g0_step import choose_next_action
from . import run_tan_p1_area_pilot as pilot
from .run_tan_tail_shape_fixed_sequences import arms as source_arms


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_ROOT = ROOT / "outputs/tan_p1_area_six_state_20261003"
RESPONSE_STREAM = 20261003
ARMS = tuple((problem, seed) for problem in ("RZDT1", "RZDT2", "RZDT5")
             for seed in (2026092713, 2026092714))


def _arms():
    if set(source_arms()) != set(ARMS):
        raise ValueError("the source manifest is not the six fixed geometry arms")
    return ARMS


def arm_dir(problem, arm_seed, output_root=OUTPUT_ROOT):
    return Path(output_root) / f"{problem}_{arm_seed}"


def _save_or_match(path, record):
    if path.exists():
        if pilot._read(path) != record:
            raise ValueError(f"existing record differs from fixed experiment: {path}")
    else:
        pilot._write_new(path, record)


def prepare_all(output_root=OUTPUT_ROOT):
    """Save six source design schedules without reading old response values."""
    for problem, arm_seed in _arms():
        pilot.prepare_initialization(arm_dir(problem, arm_seed, output_root),
                                     problem, arm_seed,
                                     response_stream=RESPONSE_STREAM)
    return {"blocks": len(ARMS), "scheduled_shared_calls": 128*len(ARMS),
            "new_physical_calls": 0}


def run_initializations(output_root=OUTPUT_ROOT, stop=128):
    """Make up to ``stop`` shared complete-vector responses per fixed block."""
    prepare_all(output_root)
    summaries = [pilot.run_initialization(
        arm_dir(problem, arm_seed, output_root), problem, arm_seed, stop,
        response_stream=RESPONSE_STREAM) for problem, arm_seed in _arms()]
    return {"blocks": len(summaries),
            "shared_calls_completed": sum(row["completed"] for row in summaries),
            "shared_calls_required": 128*len(ARMS),
            "response_stream": RESPONSE_STREAM}


def _baseline_decision(arm, problem, arm_seed, domain, reference, rows):
    path = arm / "P1_B/decision_129.json"
    if path.exists():
        decision = pilot._read(path)
    else:
        decision = choose_next_action(
            rows, domain, reference, "B", stream=RESPONSE_STREAM,
            problem_code=pilot.PROBLEM_CODES[problem], arm_seed=arm_seed,
            settings=pilot.SETTINGS, proposal_builder=pilot.p1_candidates)
        decision["policy"] = "P1_B"
        pilot._write_new(path, decision)
    if (decision["policy"] != "P1_B" or decision["calls_before"] != 128
            or decision["response_stream"] != RESPONSE_STREAM
            or decision["settings"] != vars(pilot.SETTINGS)):
        raise ValueError(f"saved call-129 decision differs: {arm}")
    return decision


def _screening_record(decision, problem, arm_seed, reference):
    scores = decision["independent_action_scores"]
    support = decision["objective_reference_path_support"]
    diagnostics = decision["candidate_diagnostics"]
    if (len(scores) != 16 or support["paths_total"] != 128
            or diagnostics["candidate_rule"] != "P1"
            or diagnostics["global_attempts"] != 64
            or diagnostics["guided_attempts"] != 192
            or diagnostics["coordinate_scans"] != 360):
        raise ValueError("call-129 candidate or KG budget differs from protocol")
    all_zero = all(row["paired_gain"] == 0. for row in scores)
    supported = support["paths_with_any_candidate"] > 0
    return {
        "problem": problem, "arm_seed": arm_seed,
        "response_stream": RESPONSE_STREAM, "reference": list(reference),
        "candidate_pool_size": len(decision["candidate_pool"]),
        "independent_action_count": len(scores),
        "all_paired_gains_exactly_zero": all_zero,
        "objective_reference_path_support": support,
        "triggered": all_zero and supported,
        "P1_B_selected_design": decision["selected_design"],
        "decision_seconds": decision["seconds"],
    }


def _summary(records):
    triggered = [f"{row['problem']}_{row['arm_seed']}" for row in records
                 if row["triggered"]]
    return {"screened_blocks": len(records), "triggered_blocks": len(triggered),
            "triggered_arm_ids": triggered,
            "shared_physical_calls": 128*len(records),
            "continuation_calls_if_completed": 64*len(triggered),
            "total_calls_if_completed": 128*len(records)+64*len(triggered),
            "response_stream": RESPONSE_STREAM}


def screen_all(output_root=OUTPUT_ROOT):
    """Save all six call-129 model decisions and the response-before trigger."""
    blocks = []
    # Do not make any first decisions until every fresh shared prefix is full.
    for problem, arm_seed in _arms():
        arm = arm_dir(problem, arm_seed, output_root)
        domain, reference, rows = pilot._context(
            arm, problem, arm_seed, RESPONSE_STREAM)
        blocks.append((arm, problem, arm_seed, domain, reference, rows))
    records = []
    for arm, problem, arm_seed, domain, reference, rows in blocks:
        decision = _baseline_decision(arm, problem, arm_seed,
                                      domain, reference, rows)
        record = _screening_record(decision, problem, arm_seed, reference)
        if record["triggered"]:
            pair = pilot.prepare_pair(
                arm, problem, arm_seed, 129, response_stream=RESPONSE_STREAM)
            if (pair["P1_B"] != decision
                    or pair["P1_B_AREA"]["acquisition"]["acquisition"]
                    != "all_zero_paired_objective_area"):
                raise ValueError("triggered two-policy first decisions differ")
            record["P1_B_AREA_selected_design"] = pair["P1_B_AREA"]["selected_design"]
        _save_or_match(arm / "screening.json", record)
        records.append(record)
    result = _summary(records)
    _save_or_match(Path(output_root) / "screening_summary.json", result)
    return result


def run_triggered(output_root=OUTPUT_ROOT, stop=160):
    """Resume only the pre-response triggered blocks to an equal arm budget."""
    if type(stop) is not int or not 129 <= stop <= 160:
        raise ValueError("continuation stop must lie in 129..160")
    root = Path(output_root)
    records = [pilot._read(arm_dir(problem, arm_seed, root) / "screening.json")
               for problem, arm_seed in _arms()]
    summary = _summary(records)
    if pilot._read(root / "screening_summary.json") != summary:
        raise ValueError("six-block screening summary differs from saved records")
    completed = []
    for (problem, arm_seed), record in zip(_arms(), records):
        expected = _screening_record(
            pilot._read(arm_dir(problem, arm_seed, root)
                        / "P1_B/decision_129.json"),
            problem, arm_seed, record["reference"])
        if record["triggered"]:
            expected["P1_B_AREA_selected_design"] = record["P1_B_AREA_selected_design"]
        if record != expected:
            raise ValueError("screening differs from the saved first decision")
        if record["triggered"]:
            arm = arm_dir(problem, arm_seed, root)
            if (not (arm / "P1_B_AREA/decision_129.json").exists()
                    or pilot._read(arm / "P1_B_AREA/decision_129.json")
                    ["selected_design"] != record["P1_B_AREA_selected_design"]):
                raise ValueError("triggered area decision is absent or differs")
            pilot.run_steps(arm, problem, arm_seed, stop,
                            response_stream=RESPONSE_STREAM)
            completed.append(f"{problem}_{arm_seed}")
    return {"triggered_blocks": len(completed),
            "continuations_advanced": completed,
            "shared_physical_calls": 128*len(ARMS),
            "total_calls_if_advanced_to_stop": 128*len(ARMS)
            +2*(stop-128)*len(completed), "response_stream": RESPONSE_STREAM}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare-all", "run-initializations",
                                           "screen-all", "run-triggered"))
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--stop", type=int)
    args = parser.parse_args()
    if args.command == "prepare-all":
        result = prepare_all(args.output_root)
    elif args.command == "run-initializations":
        result = run_initializations(args.output_root,
                                     stop=128 if args.stop is None else args.stop)
    elif args.command == "screen-all":
        result = screen_all(args.output_root)
    else:
        result = run_triggered(args.output_root,
                               stop=160 if args.stop is None else args.stop)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
