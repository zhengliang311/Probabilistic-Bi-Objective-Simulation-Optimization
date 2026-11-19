"""Execute the first B and G0 learning responses after both choices are saved."""

import argparse
import json
from math import isfinite
from pathlib import Path

from .run_tan_adaptive_initialization import RESPONSE_STREAM, seeded_response_rng
from .tan_stress_benchmarks import TanStressBenchmark


POLICY_CODES = {"B": 1, "G0": 2}
FIRST_LEARNING_CALL = 129


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _decisions(arm_dir, problem, arm_seed):
    shared = arm_dir / "shared"
    protocol = _read(shared / "protocol.json")
    summary = _read(shared / "summary.json")
    if (protocol["problem"] != problem or protocol["arm_seed"] != arm_seed
            or protocol["response_stream"] != RESPONSE_STREAM
            or summary["completed"] != 128 or summary["attempted"] != 128):
        raise ValueError("the new shared initialization is not complete")
    domain = TanStressBenchmark(problem, "heteroscedastic_gaussian").domain
    decisions = {}
    for policy in POLICY_CODES:
        row = _read(arm_dir / policy / "decision_129.json")
        design = domain.validate_design(row["selected_design"])
        if (row["policy"] != policy or row["calls_before"] != 128
                or row["learning_step"] != 1 or row["response_stream"] != RESPONSE_STREAM
                or row["arm_seed"] != arm_seed
                or list(row["candidate_pool"][row["selected_pool_index"]]) != list(design)):
            raise ValueError(f"{policy} decision does not match the frozen first action")
        decisions[policy] = (row, design)
    return decisions


def execute_policy_response(arm_dir, problem, arm_seed, call, policy):
    """Execute one saved policy decision, leaving an uncertain call pending."""
    if policy not in POLICY_CODES or not FIRST_LEARNING_CALL <= call <= 160:
        raise ValueError("unknown policy or learning-call index")
    arm_dir = Path(arm_dir)
    folder = arm_dir / policy
    decision = _read(folder / f"decision_{call}.json")
    domain = TanStressBenchmark(problem, "heteroscedastic_gaussian").domain
    design = domain.validate_design(decision["selected_design"])
    if (decision["policy"] != policy or decision["calls_before"] != call-1
            or decision["learning_step"] != call-128
            or decision["response_stream"] != RESPONSE_STREAM
            or decision["arm_seed"] != arm_seed
            or list(decision["candidate_pool"][decision["selected_pool_index"]]) != list(design)):
        raise ValueError(f"{policy} decision does not match call {call}")
    response_path = folder / f"response_{call}.json"
    pending_path = folder / f"pending_{call}.json"
    if pending_path.exists():
        raise RuntimeError(f"{policy} unresolved attempt requires reconciliation")
    if response_path.exists():
        saved = _read(response_path)
        if (saved["design"] != list(design) or saved["call"] != call
                or saved["policy"] != policy
                or saved["response_stream"] != RESPONSE_STREAM
                or saved["policy_code"] != POLICY_CODES[policy]):
            raise ValueError(f"{policy} existing response differs from its decision")
        return saved
    pending_path.write_text(json.dumps({
        "policy": policy, "call": call, "design": list(design),
        "response_stream": RESPONSE_STREAM}), encoding="utf-8")
    try:
        rng = seeded_response_rng(RESPONSE_STREAM, problem, arm_seed,
                                  POLICY_CODES[policy], call)
        response = TanStressBenchmark(problem, "heteroscedastic_gaussian").make_simulator(rng)(design)
        if len(response) != 3 or not all(isfinite(float(v)) for v in response):
            raise ValueError("simulator did not return a finite full vector")
    except Exception as exc:
        (folder / f"failure_{call}.json").write_text(json.dumps({
            "policy": policy, "call": call,
            "design": list(design), "error": repr(exc)}), encoding="utf-8")
        raise
    saved = {"policy": policy, "call": call,
             "design": list(design), "response": [float(v) for v in response],
             "response_stream": RESPONSE_STREAM, "policy_code": POLICY_CODES[policy]}
    with response_path.open("x", encoding="utf-8") as out:
        out.write(json.dumps(saved))
    pending_path.unlink()
    return saved


def run_first_responses(arm_dir, problem, arm_seed):
    """Charge one complete response to each policy, with no silent replay."""
    arm_dir = Path(arm_dir)
    _decisions(arm_dir, problem, arm_seed)
    result = {}
    for policy in POLICY_CODES:
        result[policy] = execute_policy_response(
            arm_dir, problem, arm_seed, FIRST_LEARNING_CALL, policy)
    return {"shared_initialization_calls": 128,
            "B_learning_calls": int((arm_dir / "B" / "response_129.json").exists()),
            "G0_learning_calls": int((arm_dir / "G0" / "response_129.json").exists()),
            "actual_physical_calls": 128 + sum(
                (arm_dir / policy / "response_129.json").exists() for policy in POLICY_CODES),
            "responses": result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arm_dir", type=Path)
    parser.add_argument("--problem", required=True, choices=("RZDT1", "RZDT2", "RZDT5"))
    parser.add_argument("--arm-seed", required=True, type=int)
    args = parser.parse_args()
    print(json.dumps(run_first_responses(args.arm_dir, args.problem, args.arm_seed)))


if __name__ == "__main__":
    main()
