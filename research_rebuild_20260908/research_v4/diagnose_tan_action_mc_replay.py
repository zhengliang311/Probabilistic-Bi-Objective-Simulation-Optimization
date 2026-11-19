"""Zero-simulation numerical replay of saved v4.9 G0 action rankings.

The candidate pool, 16 evaluated actions, response prefix, and model settings
are fixed. Only selection, fantasy, and independent-evaluation random streams
change. This is a numerical stability diagnostic, not a new search run.
"""

import argparse
import json
from pathlib import Path
from unittest.mock import patch

from . import adaptive_b_g0_step as step
from .run_tan_initial_allocation import (
    ACTION_STREAM, OUTPUT_ROOT as SOURCE_ROOT, RESPONSE_STREAM, _action_seed,
    _continuation_history, _read, _selected_blocks,
)
from .run_tan_search import REFERENCES
from .tan_stress_benchmarks import TanStressBenchmark


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_ROOT = ROOT / "outputs/tan_action_mc_replay_20261004"
MC_STREAMS = (20261007, 20261008)
HIGH_PRECISION_OUTPUT_ROOT = ROOT / "outputs/tan_action_mc_high_precision_20261004"
HIGH_PRECISION_MC_STREAMS = (20261011, 20261012)
HIGH_PRECISION_STATES = (("A", 160), ("B", 160), ("C", 129))
HIGH_PRECISION_SELECTION_PATHS = 512
HIGH_PRECISION_FANTASIES = 16
HIGH_PRECISION_EVALUATION_PATHS = 8192
CALLS = (129, 160)
ARMS = ("A", "B", "C")
PROBLEM_CODES = {"RZDT1": 1, "RZDT2": 2}


def _one_replay(source_root, output_root, problem, seed, arm, call, replicate, *,
                mc_streams=MC_STREAMS, selection_paths=None, fantasies=None,
                evaluation_paths=None):
    destination = Path(output_root) / f"{problem}_{seed}_{arm}_{call}_{replicate}.json"
    mc_stream = mc_streams[replicate-1]
    high_precision = any(value is not None for value in
                         (selection_paths, fantasies, evaluation_paths))
    if destination.exists():
        saved = _read(destination)
        if (saved["problem"] != problem or saved["geometry_seed"] != seed
                or saved["allocation"] != arm or saved["call"] != call
                or saved["replicate"] != replicate or saved["new_physical_calls"] != 0
                or saved.get("candidate_action_stream") != ACTION_STREAM
                or saved.get("mc_stream") != mc_stream
                or saved.get("response_prefix_calls") != call-1
                or saved.get("scored_actions") != 16
                or "replay_decision_seconds_by_stage" not in saved
                or "replay_process_wall_seconds_total" not in saved):
            raise ValueError(f"existing replay differs from requested state: {destination}")
        source_decision = _read(Path(source_root) / f"{problem}_{seed}" / arm /
                                f"decision_{call}.json")
        if high_precision:
            expected_settings = {**source_decision["settings"]}
            if selection_paths is not None:
                expected_settings["selection_paths"] = selection_paths
            if fantasies is not None:
                expected_settings["fantasies"] = fantasies
            if evaluation_paths is not None:
                expected_settings["evaluation_paths"] = evaluation_paths
            if (saved.get("replay_settings") != expected_settings
                    or saved.get("original_acquisition") != source_decision["acquisition"]
                    or len(saved.get("original_action_scores", [])) != 16
                    or len(saved.get("replay_action_scores", [])) != 16
                    or not isinstance(saved.get("replay_acquisition"), dict)
                    or "fallback_triggered" not in saved["replay_acquisition"]):
                raise ValueError(f"existing replay differs from requested precision: {destination}")
        if (saved.get("model_diagnostics") != source_decision["model_diagnostics"]
                or saved.get("model_refit_calls") != source_decision["model_refit_calls"]):
            raise ValueError(f"cached replay model differs from source state: {destination}")
        return saved
    block = Path(source_root) / f"{problem}_{seed}"
    geometry = _read(block / "geometry.json")
    original = _read(block / arm / f"decision_{call}.json")
    domain = TanStressBenchmark(problem, "heteroscedastic_gaussian").domain
    rows = _continuation_history(block, geometry, arm, call, domain)
    if (len(rows) != call-1 or original["calls_before"] != call-1
            or original["allocation"] != arm
            or original["response_stream"] != RESPONSE_STREAM
            or original["action_stream"] != ACTION_STREAM
            or len(original["actions"]) != 16):
        raise ValueError("saved pre-response state is not the v4.9 16-action G0 decision")
    original_rngs = step.action_rngs
    replay_settings = {**original["settings"]}
    if selection_paths is not None:
        replay_settings["selection_paths"] = selection_paths
    if fantasies is not None:
        replay_settings["fantasies"] = fantasies
    if evaluation_paths is not None:
        replay_settings["evaluation_paths"] = evaluation_paths

    def fixed_candidate_independent_mc(stream, problem_code, arm_seed, policy, index):
        rngs = original_rngs(stream, problem_code, arm_seed, policy, index)
        independent = original_rngs(mc_stream, problem_code, arm_seed, policy, index)
        for role in ("selection", "fantasy", "evaluation"):
            rngs[role] = independent[role]
        return rngs

    with patch.object(step, "action_rngs", fixed_candidate_independent_mc), \
         patch.object(step, "choose_actions", lambda *args, **kwargs: original["actions"]):
        replay = step.choose_next_action(
            rows, domain, REFERENCES[problem], "G0", stream=ACTION_STREAM,
            problem_code=PROBLEM_CODES[problem], arm_seed=_action_seed(seed, arm),
            settings=step.AdaptiveStepSettings(**replay_settings))
    if replay["candidate_pool"] != original["candidate_pool"] or replay["actions"] != original["actions"]:
        raise ValueError("replay did not preserve the saved candidate pool and action set")
    if (replay["model_diagnostics"] != original["model_diagnostics"]
            or replay["model_refit_calls"] != original["model_refit_calls"]):
        raise ValueError("replay model fit differs from the saved frozen state")
    record = {
        "problem": problem, "geometry_seed": seed, "allocation": arm,
        "call": call, "replicate": replicate, "new_physical_calls": 0,
        "candidate_action_stream": ACTION_STREAM, "mc_stream": mc_stream,
        "response_prefix_calls": len(rows),
        "candidate_pool_size": len(original["candidate_pool"]),
        "scored_actions": len(original["actions"]),
        "original_selected_design": original["selected_design"],
        "original_selected_type": original["selected_type"],
        "original_selected_posterior_chance_feasibility_probability":
            original["selected_model_conditional_safety_probability"],
        "replay_selected_design": replay["selected_design"],
        "replay_selected_type": replay["selected_type"],
        "replay_selected_posterior_chance_feasibility_probability":
            replay["selected_model_conditional_safety_probability"],
        "original_action_scores": original["independent_action_scores"],
        "replay_action_scores": replay["independent_action_scores"],
        "original_acquisition": original["acquisition"],
        "replay_acquisition": replay["acquisition"],
        "replay_settings": replay_settings,
        "model_diagnostics": replay["model_diagnostics"],
        "model_refit_calls": replay["model_refit_calls"],
        "replay_decision_seconds_by_stage": replay["seconds"],
        "replay_process_wall_seconds_total": sum(replay["seconds"].values()),
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("x", encoding="utf-8") as out:
        json.dump(record, out, ensure_ascii=False, indent=2)
        out.write("\n")
    return record


def run_block(source_root, output_root, problem, seed):
    if problem not in PROBLEM_CODES or _selected_blocks(problem, seed) != ((problem, seed),):
        raise ValueError("the frozen replay is limited to the four RZDT1/2 v4.9 blocks")
    completion = _read(Path(source_root) / "completion.json")
    if completion["actual_physical_calls"] != 2112:
        raise ValueError("v4.9 response and action study is not complete")
    records = [_one_replay(source_root, output_root, problem, seed, arm, call, replicate)
               for arm in ARMS for call in CALLS for replicate in (1, 2)]
    return {"problem": problem, "geometry_seed": seed,
            "frozen_states": 6, "numerical_replays": len(records),
            "new_physical_calls": 0,
            "exact_selection_agreement": sum(row["original_selected_design"] ==
                                             row["replay_selected_design"] for row in records),
            "new_repeat_agreement": sum(row["original_selected_type"] ==
                                        row["replay_selected_type"] for row in records)}


def run_high_precision(source_root, output_root):
    completion = _read(Path(source_root) / "completion.json")
    if completion["actual_physical_calls"] != 2112:
        raise ValueError("v4.9 response and action study is not complete")
    records = [_one_replay(
        source_root, output_root, "RZDT2", 2026100413, arm, call, replicate,
        mc_streams=HIGH_PRECISION_MC_STREAMS,
        selection_paths=HIGH_PRECISION_SELECTION_PATHS,
        fantasies=HIGH_PRECISION_FANTASIES,
        evaluation_paths=HIGH_PRECISION_EVALUATION_PATHS)
        for arm, call in HIGH_PRECISION_STATES for replicate in (1, 2)]
    return {"frozen_states": len(HIGH_PRECISION_STATES),
            "numerical_replays": len(records), "new_physical_calls": 0,
            "mc_streams": list(HIGH_PRECISION_MC_STREAMS),
            "selection_paths": HIGH_PRECISION_SELECTION_PATHS,
            "fantasies": HIGH_PRECISION_FANTASIES,
            "evaluation_paths": HIGH_PRECISION_EVALUATION_PATHS,
            "fallback_triggered": [bool(row["replay_acquisition"]["fallback_triggered"])
                                   for row in records]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("plan", "run", "plan-high", "run-high"))
    parser.add_argument("--source-root", type=Path, default=SOURCE_ROOT)
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--problem", choices=tuple(PROBLEM_CODES))
    parser.add_argument("--geometry-seed", type=int)
    args = parser.parse_args()
    if args.command == "plan":
        result = {"blocks": 4, "frozen_states": 24,
                  "independent_numerical_replays": 48,
                  "physical_calls": 0, "candidate_and_action_sets": "fixed",
                  "changed_rng_roles": ["selection", "fantasy", "evaluation"]}
    elif args.command == "plan-high":
        result = {"states": [f"RZDT2/2026100413 {arm}{call}"
                             for arm, call in HIGH_PRECISION_STATES],
                  "independent_numerical_replays": 6, "physical_calls": 0,
                  "mc_streams": list(HIGH_PRECISION_MC_STREAMS),
                  "selection_paths": HIGH_PRECISION_SELECTION_PATHS,
                  "fantasies": HIGH_PRECISION_FANTASIES,
                  "evaluation_paths": HIGH_PRECISION_EVALUATION_PATHS,
                  "candidate_and_action_sets": "fixed"}
    elif args.command == "run-high":
        if args.problem is not None or args.geometry_seed is not None:
            parser.error("run-high uses exactly three fixed RZDT2/2026100413 states")
        result = run_high_precision(args.source_root,
                                    args.output_root or HIGH_PRECISION_OUTPUT_ROOT)
    else:
        if args.problem is None or args.geometry_seed is None:
            parser.error("run requires --problem and --geometry-seed")
        result = run_block(args.source_root, args.output_root or OUTPUT_ROOT,
                           args.problem, args.geometry_seed)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
