"""Conditional P1+B versus P1+B+AREA continuation of one saved all-zero state.

The 128 old responses are a fixed common prefix. Decision/MC roles retain the
20260930 stream to reproduce the opened state; only complete physical responses
after call 128 use a fresh 20261002 stream with separate policy codes. `prepare`
saves both call-129 decisions and checks the opened-state contract without
simulation. Only the explicit `run` command can produce physical responses.
This selected-state mechanism experiment is not a prospective population test.
"""

import argparse
import json
from pathlib import Path

from . import run_tan_p1_area_pilot as pilot


ROOT = Path(__file__).resolve().parents[1]
PROBLEM = "RZDT2"
ARM_SEED = 2026092714
ACTION_STREAM = SHARED_RESPONSE_STREAM = 20260930
PHYSICAL_RESPONSE_STREAM = 20261002
SOURCE_ARM = (ROOT / "outputs/tan_adaptive_learning_20260930"
              / f"{PROBLEM}_{ARM_SEED}")
ARM = (ROOT / "outputs/tan_p1_area_conditional_20261002"
       / f"{PROBLEM}_{ARM_SEED}")
EXPECTED_B = [94, 9, 17, 18, 66]
EXPECTED_AREA = [0, 0, 0, 0, 0]


def prepare_common_prefix(arm=ARM):
    """Copy only the saved 128-response prefix into this separate experiment."""
    arm = Path(arm)
    source_protocol = pilot._read(SOURCE_ARM / "shared/protocol.json")
    source_summary = pilot._read(SOURCE_ARM / "shared/summary.json")
    schedule = pilot._read(SOURCE_ARM / "shared/initial_designs.json")
    designs = tuple(tuple(point) for point in schedule["designs"])
    rows = pilot._shared_rows(SOURCE_ARM, designs)
    if (source_protocol["problem"] != PROBLEM
            or source_protocol["arm_seed"] != ARM_SEED
            or source_protocol["response_stream"] != SHARED_RESPONSE_STREAM
            or source_summary["completed"] != 128
            or source_summary["attempted"] != 128
            or len(rows) != 128):
        raise ValueError("saved common prefix differs from selected state")
    protocol = {
        "problem": PROBLEM, "arm_seed": ARM_SEED,
        "source": source_protocol["source"],
        "shared_source": str(SOURCE_ARM.resolve()),
        "shared_response_stream": SHARED_RESPONSE_STREAM,
        "action_stream": ACTION_STREAM,
        "response_stream": PHYSICAL_RESPONSE_STREAM,
        "regime": "heteroscedastic_gaussian", "initial_calls": 128,
        "last_learning_call": 160, "policies": list(pilot.POLICIES),
        "policy_codes": pilot.POLICY_CODES, "settings": vars(pilot.SETTINGS),
        "interpretation": "conditional selected-state mechanism experiment",
    }
    shared = arm / "shared"
    records = {
        "protocol.json": json.dumps(protocol, ensure_ascii=False, indent=2) + "\n",
        "initial_designs.json": json.dumps(schedule, ensure_ascii=False, indent=2) + "\n",
        "responses.jsonl": "".join(json.dumps(row) + "\n" for row in rows),
        "summary.json": json.dumps({"completed": 128, "attempted": 128,
                                    "shared_response_stream": SHARED_RESPONSE_STREAM,
                                    "new_physical_calls": 0}, indent=2) + "\n",
    }
    shared.mkdir(parents=True, exist_ok=True)
    for name, content in records.items():
        path = shared / name
        if path.exists():
            if path.read_text(encoding="utf-8") != content:
                raise ValueError(f"existing conditional prefix differs: {name}")
        else:
            with path.open("x", encoding="utf-8") as out:
                out.write(content)
    return arm


def verify_first_step(decisions):
    """The first two decisions must recreate the opened P1+B all-zero state."""
    baseline, area = (decisions[policy] for policy in pilot.POLICIES)
    if (any(row["action_stream"] != ACTION_STREAM
            or row["response_stream"] != PHYSICAL_RESPONSE_STREAM
            or row["calls_before"] != 128 for row in (baseline, area))
            or len(baseline["candidate_pool"]) != 296
            or baseline["candidate_pool"] != area["candidate_pool"]
            or baseline["candidate_diagnostics"]["candidate_rule"] != "P1"
            or len(baseline["independent_action_scores"]) != 16
            or any(row["paired_gain"] != 0.
                   for row in baseline["independent_action_scores"])
            or len(area["independent_action_scores"]) != 16
            or any(row["paired_gain"] != 0.
                   for row in area["independent_action_scores"])
            or baseline["acquisition"]["acquisition"]
            != "all_zero_paired_scalarization"
            or baseline["selected_design"] != EXPECTED_B
            or area["acquisition"]["acquisition"]
            != "all_zero_paired_objective_area"
            or area["selected_design"] != EXPECTED_AREA):
        raise ValueError("first step did not reproduce the selected all-zero state")
    return {
        "candidate_pool_size": 296, "ordinary_action_count": 16,
        "ordinary_paired_gains_exactly_zero": True,
        "P1_B": baseline["selected_design"],
        "P1_B_AREA": area["selected_design"],
        "shared_physical_calls": 128, "new_physical_calls": 0,
        "action_stream": ACTION_STREAM,
        "shared_response_stream": SHARED_RESPONSE_STREAM,
        "future_physical_response_stream": PHYSICAL_RESPONSE_STREAM,
    }


def prepare(arm=ARM):
    arm = prepare_common_prefix(arm)
    decisions = pilot.prepare_pair(arm, PROBLEM, ARM_SEED, 129,
                                   action_stream=ACTION_STREAM,
                                   response_stream=PHYSICAL_RESPONSE_STREAM)
    return verify_first_step(decisions)


def run(arm=ARM, stop=160):
    arm = Path(arm)
    decisions = {policy: pilot._read(arm / policy / "decision_129.json")
                 for policy in pilot.POLICIES}
    verify_first_step(decisions)
    result = pilot.run_steps(arm, PROBLEM, ARM_SEED, stop,
                             action_stream=ACTION_STREAM,
                             response_stream=PHYSICAL_RESPONSE_STREAM)
    return {**result, "conditioned_shared_calls": 128,
            "new_physical_calls": 2*(stop-128)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "run"))
    parser.add_argument("--stop", type=int, default=160)
    args = parser.parse_args()
    result = prepare() if args.command == "prepare" else run(stop=args.stop)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
