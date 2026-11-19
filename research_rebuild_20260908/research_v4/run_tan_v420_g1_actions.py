"""G0/G1 action comparison on saved v4.18 prefixes and candidate pools.

This development replay performs no physical response evaluation. The G0
reconstruction must reproduce its source decision before G1 is evaluated.
Both models use the saved pool and identical internal Monte Carlo streams.
"""

import argparse
import json
from math import isfinite
from pathlib import Path
from unittest.mock import patch

import numpy as np

from . import adaptive_b_g0_step as step_module
from .adaptive_b_g0_step import AdaptiveStepSettings
from .candidates import CandidateProposal
from .discrete import DiscreteDomain
from .fixed_search import _json
from .tan_v417_risk_shadow import fit_shadow_state, predict_shadow


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "outputs/tan_v418_prospective_20261111"
OUTPUT = ROOT / "outputs/tan_v420_g1_actions_20260930"
PROBLEMS = ("RZDT1", "RZDT2", "RZDT5")
SEEDS = (2026100419, 2026100420)
BLOCKS = tuple((problem, seed) for problem in PROBLEMS for seed in SEEDS)
PROBLEM_CODES = {"RZDT1": 1, "RZDT2": 2, "RZDT5": 5}
SOURCE_CALLS = (129, 161, 192)
ACTION_STREAM = 20261112
RESPONSE_STREAM = 20261111
SETTINGS = AdaptiveStepSettings()
REPRODUCED_FIELDS = (
    "selected_design", "selected_type", "selected_pool_index",
    "selected_predictive_violation_probability",
    "selected_model_conditional_safety_probability", "candidate_pool",
    "candidate_diagnostics", "actions", "terminal_support", "acquisition",
    "objective_reference_path_support", "independent_action_scores",
    "selection_baseline_utility", "independent_baseline_utility",
    "risk_training_responses", "model_diagnostics", "settings",
    "model_refit_calls")


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write_new(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2, default=_json)
        handle.write("\n")


def _save_or_match(path, value):
    path = Path(path)
    if path.exists():
        if _read(path) != value:
            raise ValueError(f"saved replay input differs: {path}")
    else:
        _write_new(path, value)


def _selected_blocks(problem=None, geometry_seed=None):
    if (problem is None) != (geometry_seed is None):
        raise ValueError("problem and geometry seed must be supplied together")
    if problem is None:
        return BLOCKS
    if (problem, geometry_seed) not in BLOCKS:
        raise ValueError("unknown source block")
    return ((problem, geometry_seed),)


def _domain(problem):
    return DiscreteDomain((range(31),) + (range(6),) * 4 if problem == "RZDT5"
                          else (range(101),) * 5)


def _canonical(row):
    return {key: row[key] for key in ("call", "design", "response")}


def _source_states(source, problem, seed):
    source = Path(source)
    completion = _read(source / "completion.json")
    if (completion["actual_physical_calls"] != 1152
            or completion["unresolved_attempts"] != 0):
        raise ValueError("source response experiment is incomplete")
    block = source / f"{problem}_{seed}"
    protocol = _read(block / "protocol.json")
    if (protocol["problem"] != problem or protocol["geometry_seed"] != seed
            or protocol["response_stream"] != RESPONSE_STREAM
            or protocol["action_stream"] != ACTION_STREAM
            or protocol["regime"] != "heteroscedastic_gaussian"
            or protocol["settings"] != vars(SETTINGS)):
        raise ValueError(f"{block}: source settings differ")
    domain = _domain(problem)
    rows = [_canonical(json.loads(line)) for line in
            (block / "shared/responses.jsonl").read_text(
                encoding="utf-8").splitlines()]
    if len(rows) != 128:
        raise ValueError("source initialization requires 128 responses")
    states = []
    for call in SOURCE_CALLS:
        for previous_call in range(len(rows) + 1, call):
            rows.append(_canonical(_read(block / "sequential" /
                                          f"response_{previous_call}.json")))
        for index, row in enumerate(rows, 1):
            if (row["call"] != index or len(row["response"]) != 3
                    or not all(isfinite(float(v)) for v in row["response"])):
                raise ValueError("source prefix is nonconsecutive or invalid")
            domain.validate_design(row["design"])
        relative = f"{problem}_{seed}/sequential/decision_{call}.json"
        decision = _read(source / relative)
        if (decision["calls_before"] != call - 1 or decision["policy"] != "G0"
                or decision["action_stream"] != ACTION_STREAM
                or decision["response_stream"] != RESPONSE_STREAM
                or decision["arm_seed"] != seed * 10 + 9
                or decision["settings"] != vars(SETTINGS)
                or decision["problem_code"] != PROBLEM_CODES[problem]
                or decision["geometry_seed"] != seed):
            raise ValueError(f"{relative}: source decision differs")
        pool = tuple(domain.validate_design(point) for point in decision["candidate_pool"])
        if (not pool or len(set(pool)) != len(pool)
                or list(pool[decision["selected_pool_index"]]) != decision["selected_design"]):
            raise ValueError("source candidate pool or selected index differs")
        states.append((call, domain, protocol["reference"], list(rows), decision, relative))
    return states


def _fixed_proposal(source_decision):
    """Reconstruct the source pool and original scalarization fallback point."""
    def builder(domain, designs, *_args, **_kwargs):
        pool = tuple(domain.validate_design(point)
                     for point in source_decision["candidate_pool"])
        seen = set(designs)
        new = np.asarray([i for i, point in enumerate(pool) if point not in seen], dtype=int)
        fallback = source_decision["candidate_diagnostics"]["selected_pool_index"]
        return CandidateProposal(pool, np.asarray([domain.normalize(point) for point in pool]),
                                 new, pool[fallback] if fallback is not None else None,
                                 source_decision["candidate_diagnostics"])
    return builder


def _assert_same(source, reconstructed, *, rtol=1e-8, atol=1e-10):
    """Stop on scientific drift before computing the G1 contrast."""
    differences = []
    def compare(left, right, label):
        if isinstance(left, dict):
            if not isinstance(right, dict) or left.keys() != right.keys():
                raise ValueError(f"G0 source reconstruction differs: {label} keys")
            for key in left:
                compare(left[key], right[key], f"{label}.{key}")
        elif isinstance(left, list):
            if not isinstance(right, list) or len(left) != len(right):
                raise ValueError(f"G0 source reconstruction differs: {label} length")
            for index, (a, b) in enumerate(zip(left, right)):
                compare(a, b, f"{label}[{index}]")
        elif isinstance(left, float):
            if not np.isclose(left, right, rtol=rtol, atol=atol):
                raise ValueError(f"G0 source reconstruction differs: {label}: {left} vs {right}")
            differences.append(abs(left - right))
        elif left != right:
            raise ValueError(f"G0 source reconstruction differs: {label}: {left} vs {right}")
    for field in REPRODUCED_FIELDS:
        compare(source[field], reconstructed[field], field)
    return {"passed": True, "relative_tolerance": rtol, "absolute_tolerance": atol,
            "max_abs_numeric_difference": max(differences, default=0.)}


def _replay(rows, domain, reference, source_decision, policy):
    original_rngs = step_module.action_rngs
    def source_rngs(stream, problem_code, arm_seed, _policy, one_based_step):
        return original_rngs(stream, problem_code, arm_seed, "G0", one_based_step)
    with patch.object(step_module, "action_rngs", source_rngs):
        return step_module.choose_next_action(
            rows, domain, reference, policy, stream=ACTION_STREAM,
            problem_code=source_decision["problem_code"],
            arm_seed=source_decision["arm_seed"], settings=SETTINGS,
            proposal_builder=_fixed_proposal(source_decision))


def prepare(source=SOURCE, output=OUTPUT, *, problem=None, geometry_seed=None):
    source, output = Path(source), Path(output)
    selected = _selected_blocks(problem, geometry_seed)
    for item_problem, seed in selected:
        states = _source_states(source, item_problem, seed)
        folder = output / f"{item_problem}_{seed}"
        _save_or_match(folder / "protocol.json", {
            "source": str(source), "problem": item_problem, "geometry_seed": seed,
            "source_calls": list(SOURCE_CALLS), "source_prefix_lengths": [128, 160, 191],
            "policies": ["G0", "G1"], "settings": vars(SETTINGS),
            "action_stream": ACTION_STREAM, "internal_rng_policy": "G0",
            "candidate_rule": "fixed original full candidate pool",
            "new_physical_calls": 0})
        for call, _domain_, reference, rows, decision, relative in states:
            _save_or_match(folder / f"state_{call}.json", {
                "problem": item_problem, "geometry_seed": seed, "source_call": call,
                "training_responses": call - 1, "response_prefix": rows,
                "reference": reference, "candidate_pool": decision["candidate_pool"],
                "source_decision": relative, "source_action_stream": ACTION_STREAM,
                "source_response_stream": RESPONSE_STREAM,
                "source_arm_seed": decision["arm_seed"], "new_physical_calls": 0})
    return {"blocks": len(selected), "states": 3 * len(selected), "new_physical_calls": 0}


def run(source=SOURCE, output=OUTPUT, *, problem=None, geometry_seed=None):
    source, output = Path(source), Path(output)
    selected = _selected_blocks(problem, geometry_seed)
    prepare(source, output, problem=problem, geometry_seed=geometry_seed)
    for item_problem, seed in selected:
        folder = output / f"{item_problem}_{seed}"
        for call, domain, reference, rows, original, relative in _source_states(source, item_problem, seed):
            paths = {policy: folder / f"decision_{policy}_{call}.json" for policy in ("G0", "G1")}
            g0 = _read(paths["G0"]) if paths["G0"].exists() else _replay(
                rows, domain, reference, original, "G0")
            reproduction = _assert_same(original, g0)
            for policy in ("G0", "G1"):
                if paths[policy].exists():
                    if _read(paths[policy])["replay"]["source_decision"] != relative:
                        raise ValueError("saved replay decision source differs")
                    continue
                record = g0 if policy == "G0" else _replay(rows, domain, reference, original, "G1")
                record["replay"] = {"source_decision": relative, "source_call": call,
                                    "problem": item_problem, "geometry_seed": seed,
                                    "training_responses": call - 1,
                                    "internal_rng_policy": "G0", "new_physical_calls": 0,
                                    "g0_source_reproduction": reproduction}
                _write_new(paths[policy], record)
            risk_path = folder / f"risk_pool_{call}.json"
            if not risk_path.exists():
                fitted = fit_shadow_state(rows, domain, problem_code=PROBLEM_CODES[item_problem],
                                          geometry_seed=seed, arm_code=1)
                risk = predict_shadow(fitted, original["candidate_pool"], domain,
                                      visited_designs=[row["design"] for row in rows],
                                      phase="checkpoint", arm="fixed_candidate_pool")
                risk.update(source_call=call, source_decision=relative, new_physical_calls=0)
                _write_new(risk_path, risk)
            print(json.dumps({"problem": item_problem, "geometry_seed": seed,
                              "source_call": call, "new_physical_calls": 0}), flush=True)
    expected = [output / f"{problem}_{seed}" / name
                for problem, seed in BLOCKS for call in SOURCE_CALLS
                for name in (f"decision_G0_{call}.json", f"decision_G1_{call}.json",
                             f"state_{call}.json", f"risk_pool_{call}.json")]
    if all(path.exists() for path in expected):
        _save_or_match(output / "completion.json", {"source": str(source), "blocks": 6,
                       "states": 18, "decisions": 36, "new_physical_calls": 0})
    return {"blocks": len(selected), "states": 3 * len(selected),
            "decisions": 6 * len(selected), "new_physical_calls": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "run"))
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--output-root", "--output", dest="output", type=Path, default=OUTPUT)
    parser.add_argument("--problem", choices=PROBLEMS)
    parser.add_argument("--geometry-seed", type=int, choices=SEEDS)
    args = parser.parse_args()
    result = (prepare if args.command == "prepare" else run)(
        args.source, args.output, problem=args.problem, geometry_seed=args.geometry_seed)
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
