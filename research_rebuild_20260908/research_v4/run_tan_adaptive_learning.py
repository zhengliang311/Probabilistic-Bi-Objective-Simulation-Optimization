"""Resume the bounded Tan B/G0 learning comparison after call 129.

Every decision is saved before its one complete (Y1, Y2, G) response. The
learner reads only the shared first 128 responses and its own earlier calls.
Pending physical attempts stop the run until explicitly reconciled.
"""

import argparse
import json
from math import isfinite
from pathlib import Path

from .adaptive_b_g0_step import AdaptiveStepSettings, choose_next_action
from .run_tan_adaptive_first_responses import execute_policy_response
from .run_tan_adaptive_initialization import (POLICY_CODE, RESPONSE_STREAM,
                                               read_initial_responses)
from .tan_stress_benchmarks import TanStressBenchmark


FIRST_LEARNING_CALL = 129
LAST_PILOT_CALL = 160
POLICIES = ("B", "G0")


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _context(arm_dir, problem, arm_seed):
    arm_dir = Path(arm_dir)
    shared = arm_dir / "shared"
    protocol, summary = _read(shared / "protocol.json"), _read(shared / "summary.json")
    if (protocol["problem"] != problem or protocol["arm_seed"] != arm_seed
            or protocol["response_stream"] != RESPONSE_STREAM
            or summary["completed"] != 128 or summary["attempted"] != 128):
        raise ValueError("shared new-stream initialization is not complete")
    domain = TanStressBenchmark(problem, "heteroscedastic_gaussian").domain
    schedule = _read(shared / "initial_designs.json")["designs"]
    shared_rows = read_initial_responses(shared, tuple(domain.validate_design(row)
                                                       for row in schedule))
    if len(shared_rows) != 128:
        raise ValueError("shared initialization has fewer than 128 responses")
    # The earlier source protocol supplies only the public objective reference;
    # no earlier response or subsequent design is used here.
    reference = _read(Path(protocol["source"]) / "protocol.json")["reference"]
    first = {policy: _read(arm_dir / policy / "decision_129.json") for policy in POLICIES}
    settings = AdaptiveStepSettings(**first["B"]["settings"])
    if any(row["settings"] != first["B"]["settings"] for row in first.values()):
        raise ValueError("B and G0 first-step numerical settings differ")
    return domain, reference, settings, shared_rows


def _unresolved(arm_dir):
    for policy in POLICIES:
        pending = sorted((Path(arm_dir) / policy).glob("pending_*.json"))
        if pending:
            raise RuntimeError(f"{policy} has an unresolved physical attempt: {pending[0].name}")


def _validated_response(arm_dir, policy, call, domain):
    folder = Path(arm_dir) / policy
    decision = _read(folder / f"decision_{call}.json")
    row = _read(folder / f"response_{call}.json")
    return _validated_pair(decision, row, policy, call, domain)


def _validated_pair(decision, row, policy, call, domain):
    """Return one response only when it matches its earlier saved action."""
    design = domain.validate_design(decision["selected_design"])
    if (decision["policy"] != policy or decision["calls_before"] != call-1
            or decision["learning_step"] != call-128
            or decision["response_stream"] != RESPONSE_STREAM
            or list(decision["candidate_pool"][decision["selected_pool_index"]]) != list(design)
            or row["policy"] != policy or row["call"] != call
            or row["design"] != list(design)
            or row["response_stream"] != RESPONSE_STREAM
            or row["policy_code"] != POLICY_CODE[policy]
            or len(row["response"]) != 3
            or not all(isfinite(float(value)) for value in row["response"])):
        raise ValueError(f"{policy} call {call} response differs from its pre-response decision")
    return {"call": call, "design": row["design"], "response": row["response"]}


def _policy_history(arm_dir, policy, next_call, domain, shared_rows):
    rows = list(shared_rows)
    for call in range(FIRST_LEARNING_CALL, next_call):
        path = Path(arm_dir) / policy / f"response_{call}.json"
        if not path.exists():
            raise ValueError(f"{policy} response history stops before call {next_call}")
        rows.append(_validated_response(arm_dir, policy, call, domain))
    return rows


def prepare_pair(arm_dir, problem, arm_seed, call):
    """Save both current decisions without calling either simulator."""
    if type(call) is not int or not FIRST_LEARNING_CALL < call <= LAST_PILOT_CALL:
        raise ValueError("continuation call must lie in 130..160")
    arm_dir = Path(arm_dir)
    _unresolved(arm_dir)
    domain, reference, settings, shared_rows = _context(arm_dir, problem, arm_seed)
    decisions = {}
    for policy in POLICIES:
        rows = _policy_history(arm_dir, policy, call, domain, shared_rows)
        path = arm_dir / policy / f"decision_{call}.json"
        if (arm_dir / policy / f"response_{call}.json").exists() and not path.exists():
            raise ValueError(f"{policy} call {call} has a response without its pre-response decision")
        if path.exists():
            decision = _read(path)
            if (decision["policy"] != policy or decision["calls_before"] != call-1
                    or decision["response_stream"] != RESPONSE_STREAM
                    or decision["settings"] != vars(settings)):
                raise ValueError(f"{policy} saved decision does not match the current prefix")
        else:
            decision = choose_next_action(
                rows, domain, reference, policy, stream=RESPONSE_STREAM,
                problem_code={"RZDT1": 1, "RZDT2": 2, "RZDT5": 5}[problem],
                arm_seed=arm_seed, settings=settings)
        decisions[policy] = decision
    for policy, decision in decisions.items():
        path = arm_dir / policy / f"decision_{call}.json"
        if not path.exists():
            with path.open("x", encoding="utf-8") as stream:
                json.dump(decision, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
    return decisions


def run_adaptive_steps(arm_dir, problem, arm_seed, stop=LAST_PILOT_CALL):
    """Advance both independent policies through an inclusive learning call."""
    if type(stop) is not int or not FIRST_LEARNING_CALL <= stop <= LAST_PILOT_CALL:
        raise ValueError("stop must lie in 129..160")
    arm_dir = Path(arm_dir)
    _unresolved(arm_dir)
    domain, _, _, shared_rows = _context(arm_dir, problem, arm_seed)
    for call in range(FIRST_LEARNING_CALL + 1, stop + 1):
        prepare_pair(arm_dir, problem, arm_seed, call)
        for policy in POLICIES:
            execute_policy_response(arm_dir, problem, arm_seed, call, policy)
        print(json.dumps({"call": call, "B_completed": call,
                          "G0_completed": call}), flush=True)
    counts = {policy: len(_policy_history(arm_dir, policy, stop+1, domain, shared_rows))-128
              for policy in POLICIES}
    return {"shared_calls": 128, "learning_calls": counts,
            "physical_calls": 128+sum(counts.values()),
            "last_completed_call": stop, "terminal_validation_calls": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arm_dir", type=Path)
    parser.add_argument("--problem", required=True, choices=("RZDT1", "RZDT2", "RZDT5"))
    parser.add_argument("--arm-seed", type=int, required=True)
    parser.add_argument("--stop", type=int, default=LAST_PILOT_CALL)
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    if args.prepare_only:
        decisions = prepare_pair(args.arm_dir, args.problem, args.arm_seed, args.stop)
        print(json.dumps({policy: {"design": row["selected_design"],
                                   "type": row["selected_type"]}
                          for policy, row in decisions.items()}), flush=True)
    else:
        print(json.dumps(run_adaptive_steps(args.arm_dir, args.problem,
                                            args.arm_seed, args.stop)), flush=True)


if __name__ == "__main__":
    main()
