"""Paired P1/B pilot: scalarization versus objective-area zero-gain fallback.

Preparation saves both decisions before either complete (Y1, Y2, G) response.
Physical calls occur only through the explicit run-initialization or run-steps
commands. Each learning policy uses its own earlier responses after the shared
128-call initialization.
"""

import argparse
import json
from math import isfinite
from pathlib import Path

import numpy as np

from .adaptive_b_g0_step import AdaptiveStepSettings, choose_next_action
from .candidates import CandidateProposal, propose_candidates
from .diagnose_tan_objective_progress_branch import _objective_progress_coordinate_points
from .run_tan_adaptive_initialization import (INITIAL_CALLS,
                                               initial_designs_from_source,
                                               seeded_response_rng)
from .run_tan_tail_shape_fixed_sequences import MANIFEST
from .tan_stress_benchmarks import TanStressBenchmark


RESPONSE_STREAM = 20261001
OUTPUT_ROOT = Path(__file__).resolve().parents[1] / "outputs/tan_p1_area_pilot_20261001"
POLICIES = ("P1_B", "P1_B_AREA")
POLICY_CODES = {"shared": 0, "P1_B": 1, "P1_B_AREA": 2}
LAST_CALL = 160
PROBLEM_CODES = {"RZDT1": 1, "RZDT2": 2, "RZDT5": 5}
SETTINGS = AdaptiveStepSettings()


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write_new(path, record):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        json.dump(record, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def p1_candidates(domain, archive_designs, observed_means, observed_risks,
                  objective_models, risk_model, rng, **kwargs):
    """The same bounded P1 search used by the saved fixed-state comparison."""
    reference = kwargs["reference"]
    base = propose_candidates(
        domain, archive_designs, observed_means, observed_risks,
        objective_models, risk_model, rng,
        **{**kwargs, "candidate_rule": "baseline"})
    added, branch = _objective_progress_coordinate_points(
        domain, base.pool_designs, base.new_indices, archive_designs,
        np.asarray(base.diagnostics["objective_origin"]),
        np.asarray(base.diagnostics["objective_scale"]),
        objective_models, risk_model, reference)
    pool = base.pool_designs + tuple(added)
    normalized = np.asarray([domain.normalize(point) for point in pool])
    first_new = int(base.new_indices[0])
    diagnostics = {**base.diagnostics, **branch, "candidate_rule": "P1",
                   "pool_size": len(pool)}
    return CandidateProposal(pool, normalized, np.arange(first_new, len(pool)),
                             base.selected_design, diagnostics)


def prepare_initialization(arm_dir, problem, arm_seed, manifest=MANIFEST, *,
                           response_stream=RESPONSE_STREAM):
    """Copy only source decision identities into a fresh response block."""
    source, designs = initial_designs_from_source(manifest, problem, arm_seed)
    shared = Path(arm_dir) / "shared"
    protocol = {"problem": problem, "arm_seed": arm_seed,
                "source": str(source.resolve()), "response_stream": response_stream,
                "regime": "heteroscedastic_gaussian", "initial_calls": INITIAL_CALLS,
                "policies": list(POLICIES), "policy_codes": POLICY_CODES,
                "last_learning_call": LAST_CALL, "settings": vars(SETTINGS)}
    schedule = {"designs": [list(point) for point in designs]}
    if shared.exists():
        if (_read(shared / "protocol.json") != protocol
                or _read(shared / "initial_designs.json") != schedule):
            raise ValueError("existing shared pilot has a different protocol")
    else:
        _write_new(shared / "protocol.json", protocol)
        _write_new(shared / "initial_designs.json", schedule)
    return designs


def _shared_rows(arm_dir, designs):
    path = Path(arm_dir) / "shared/responses.jsonl"
    if not path.exists():
        return []
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    if (len(rows) > INITIAL_CALLS or any(
            row["call"] != i or row["design"] != list(designs[i-1])
            or len(row["response"]) != 3
            or not all(isfinite(float(value)) for value in row["response"])
            for i, row in enumerate(rows, 1))):
        raise ValueError("shared responses differ from saved initial decisions")
    return rows


def run_initialization(arm_dir, problem, arm_seed, stop=INITIAL_CALLS, *,
                       response_stream=RESPONSE_STREAM):
    """Explicitly spend at most ``stop`` shared complete-vector calls."""
    if type(stop) is not int or not 0 <= stop <= INITIAL_CALLS:
        raise ValueError("stop must be an integer in 0..128")
    designs = prepare_initialization(arm_dir, problem, arm_seed,
                                     response_stream=response_stream)
    shared = Path(arm_dir) / "shared"
    rows = _shared_rows(arm_dir, designs)
    if (shared / "pending.json").exists():
        raise RuntimeError("unresolved shared physical attempt")
    if len(rows) > stop:
        raise ValueError("stop precedes completed shared calls")
    simulator = TanStressBenchmark(problem, "heteroscedastic_gaussian")
    with (shared / "responses.jsonl").open("a", encoding="utf-8") as out:
        for call in range(len(rows)+1, stop+1):
            design = designs[call-1]
            _write_new(shared / "pending.json", {"call": call, "design": design})
            rng = seeded_response_rng(response_stream, problem, arm_seed, 0, call)
            response = simulator.make_simulator(rng)(design)
            if len(response) != 3 or not all(isfinite(float(v)) for v in response):
                raise ValueError("simulator returned an invalid complete response")
            row = {"call": call, "design": list(design),
                   "response": [float(v) for v in response]}
            out.write(json.dumps(row) + "\n")
            out.flush()
            rows.append(row)
            (shared / "pending.json").unlink()
    summary = {"completed": len(rows), "attempted": len(rows),
               "response_stream": response_stream}
    (shared / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def _context(arm_dir, problem, arm_seed, response_stream=RESPONSE_STREAM):
    arm_dir = Path(arm_dir)
    protocol = _read(arm_dir / "shared/protocol.json")
    summary = _read(arm_dir / "shared/summary.json")
    if (protocol["problem"] != problem or protocol["arm_seed"] != arm_seed
            or protocol["response_stream"] != response_stream
            or summary["completed"] != INITIAL_CALLS
            or summary["attempted"] != INITIAL_CALLS
            or (arm_dir / "shared/pending.json").exists()):
        raise ValueError("shared initialization is incomplete or differs from pilot")
    domain = TanStressBenchmark(problem, "heteroscedastic_gaussian").domain
    designs = tuple(domain.validate_design(row) for row in
                    _read(arm_dir / "shared/initial_designs.json")["designs"])
    rows = _shared_rows(arm_dir, designs)
    if len(rows) != INITIAL_CALLS:
        raise ValueError("shared response log is incomplete")
    reference = _read(Path(protocol["source"]) / "protocol.json")["reference"]
    return domain, reference, rows


def _history(arm_dir, policy, call, shared, domain,
             response_stream=RESPONSE_STREAM):
    rows = list(shared)
    for earlier in range(INITIAL_CALLS+1, call):
        decision = _read(Path(arm_dir) / policy / f"decision_{earlier}.json")
        response = _read(Path(arm_dir) / policy / f"response_{earlier}.json")
        design = domain.validate_design(decision["selected_design"])
        if (decision["policy"] != policy or decision["calls_before"] != earlier-1
                or decision["response_stream"] != response_stream
                or decision["candidate_pool"][decision["selected_pool_index"]]
                != list(design)
                or response["policy"] != policy or response["call"] != earlier
                or response["response_stream"] != response_stream
                or response["policy_code"] != POLICY_CODES[policy]
                or response["design"] != list(design)
                or len(response["response"]) != 3
                or not all(isfinite(float(v)) for v in response["response"])):
            raise ValueError(f"{policy} call {earlier} response differs from decision")
        rows.append({"call": earlier, "design": list(design),
                     "response": response["response"]})
    return rows


def prepare_pair(arm_dir, problem, arm_seed, call, *, action_stream=None,
                 response_stream=RESPONSE_STREAM):
    """Persist both pre-response decisions for one learning call."""
    if type(call) is not int or not INITIAL_CALLS < call <= LAST_CALL:
        raise ValueError("learning call must lie in 129..160")
    arm_dir = Path(arm_dir)
    if list(arm_dir.glob("*/pending*.json")):
        raise RuntimeError("an unresolved physical attempt must be reconciled")
    action_stream = response_stream if action_stream is None else action_stream
    domain, reference, shared = _context(arm_dir, problem, arm_seed,
                                         response_stream)
    decisions = {}
    for policy in POLICIES:
        rows = _history(arm_dir, policy, call, shared, domain, response_stream)
        path = arm_dir / policy / f"decision_{call}.json"
        if (arm_dir / policy / f"response_{call}.json").exists() and not path.exists():
            raise ValueError("response exists without its pre-response decision")
        if path.exists():
            decision = _read(path)
            if (decision["policy"] != policy or decision["calls_before"] != call-1
                    or decision["response_stream"] != response_stream
                    or decision.get("action_stream", response_stream) != action_stream
                    or decision["settings"] != vars(SETTINGS)):
                raise ValueError("saved pre-response decision differs from pilot")
        else:
            decision = choose_next_action(
                rows, domain, reference, "B", stream=action_stream,
                problem_code=PROBLEM_CODES[problem], arm_seed=arm_seed,
                settings=SETTINGS, proposal_builder=p1_candidates,
                objective_area_fallback=(policy == "P1_B_AREA"))
            decision["policy"] = policy
            decision["response_stream"] = response_stream
            if action_stream != response_stream:
                decision["action_stream"] = action_stream
        decisions[policy] = decision
    for policy, decision in decisions.items():
        path = arm_dir / policy / f"decision_{call}.json"
        if not path.exists():
            _write_new(path, decision)
    return decisions


def execute_response(arm_dir, problem, arm_seed, call, policy, *,
                     response_stream=RESPONSE_STREAM):
    """Spend one complete-vector call only after both choices were saved."""
    if policy not in POLICIES or not INITIAL_CALLS < call <= LAST_CALL:
        raise ValueError("invalid policy or learning-call index")
    arm_dir = Path(arm_dir)
    if any(not (arm_dir / other / f"decision_{call}.json").exists()
           for other in POLICIES):
        raise ValueError("both policy decisions must precede either response")
    domain, _, shared = _context(arm_dir, problem, arm_seed, response_stream)
    _history(arm_dir, policy, call, shared, domain, response_stream)
    decision = _read(arm_dir / policy / f"decision_{call}.json")
    design = domain.validate_design(decision["selected_design"])
    if (decision["policy"] != policy or decision["response_stream"] != response_stream
            or decision["calls_before"] != call-1
            or decision["selected_design"] != decision["candidate_pool"][
                decision["selected_pool_index"]]):
        raise ValueError("saved action identity differs from requested call")
    folder = arm_dir / policy
    response_path, pending = (folder / f"response_{call}.json",
                              folder / f"pending_{call}.json")
    if pending.exists():
        raise RuntimeError("unresolved physical attempt")
    if response_path.exists():
        saved = _read(response_path)
        if (saved["policy"] != policy or saved["call"] != call
                or saved["design"] != list(design)
                or saved["response_stream"] != response_stream
                or saved["policy_code"] != POLICY_CODES[policy]):
            raise ValueError("saved response differs from pre-response decision")
        return saved
    _write_new(pending, {"policy": policy, "call": call, "design": design})
    rng = seeded_response_rng(response_stream, problem, arm_seed,
                              POLICY_CODES[policy], call)
    response = TanStressBenchmark(problem, "heteroscedastic_gaussian").make_simulator(rng)(design)
    if len(response) != 3 or not all(isfinite(float(v)) for v in response):
        raise ValueError("simulator returned an invalid complete response")
    saved = {"policy": policy, "call": call, "design": list(design),
             "response": [float(v) for v in response],
             "response_stream": response_stream,
             "policy_code": POLICY_CODES[policy]}
    _write_new(response_path, saved)
    pending.unlink()
    return saved


def run_steps(arm_dir, problem, arm_seed, stop=LAST_CALL, *,
              action_stream=None, response_stream=RESPONSE_STREAM):
    """Advance both policies to ``stop`` under an equal complete-call budget."""
    if type(stop) is not int or not INITIAL_CALLS < stop <= LAST_CALL:
        raise ValueError("stop must lie in 129..160")
    for call in range(INITIAL_CALLS+1, stop+1):
        prepare_pair(arm_dir, problem, arm_seed, call,
                     action_stream=action_stream, response_stream=response_stream)
        for policy in POLICIES:
            execute_response(arm_dir, problem, arm_seed, call, policy,
                             response_stream=response_stream)
    return {"shared_calls": INITIAL_CALLS,
            "learning_calls_per_policy": stop-INITIAL_CALLS,
            "total_physical_calls": INITIAL_CALLS+len(POLICIES)*(stop-INITIAL_CALLS)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare-initialization", "run-initialization",
                                           "prepare-step", "run-steps"))
    parser.add_argument("--arm-dir", type=Path, required=True)
    parser.add_argument("--problem", choices=tuple(PROBLEM_CODES), required=True)
    parser.add_argument("--arm-seed", type=int, required=True)
    parser.add_argument("--stop", type=int, default=LAST_CALL)
    parser.add_argument("--call", type=int, default=INITIAL_CALLS+1)
    args = parser.parse_args()
    if args.command == "prepare-initialization":
        result = {"scheduled": len(prepare_initialization(
            args.arm_dir, args.problem, args.arm_seed)), "physical_calls": 0}
    elif args.command == "run-initialization":
        result = run_initialization(args.arm_dir, args.problem,
                                    args.arm_seed, stop=min(args.stop, INITIAL_CALLS))
    elif args.command == "prepare-step":
        decisions = prepare_pair(args.arm_dir, args.problem, args.arm_seed, args.call)
        result = {policy: {"design": row["selected_design"],
                           "type": row["selected_type"]}
                  for policy, row in decisions.items()}
    else:
        result = run_steps(args.arm_dir, args.problem, args.arm_seed, args.stop)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
