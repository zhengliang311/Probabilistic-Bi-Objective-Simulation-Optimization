"""Conditional-path information value on the two preselected saved states.

Reuse learning-only reconstruction and the previous sixteen actions. No
simulator, evaluation truth, validation responses or returned sets are used.
"""

import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np

from .diagnose_knowledge_gradient import TERMINAL_SETTINGS, _ranking, _stability, reconstruct
from .fixed_search import write_json


PRIOR_DIAGNOSTIC = Path("outputs/tan_kg_diagnostic_20260924_01")
SAVED_STATES = ("RZDT2_isotropic", "RZDT5_isotropic")


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def prepare(state_name, prior_folder):
    prior_file = Path(prior_folder) / state_name / f"{state_name}_predicted_front_1.json"
    prior = _read(prior_file)
    state = reconstruct(prior["source"])
    x = state["normalized"]
    objectives = [model.predict(x) for model in state["objectives"]]
    risk = state["risk"].predict(x, covariance=True)
    actions = prior["actions"]
    # A changed pool would invalidate comparison to the previous fixed actions.
    for action in actions:
        point = state["pool"][action["action_index"]]
        if point != tuple(action["design"]):
            raise ValueError("saved action does not match the reconstructed candidate pool")
        if (point in state["observed"]) != (action["type"] == "repeat"):
            raise ValueError("saved action type does not match the learning history")
    if (len(actions) != 16 or sum(a["type"] == "new" for a in actions) != 8
            or len({a["action_index"] for a in actions}) != 16):
        raise ValueError("the comparison requires the same eight new and eight repeat actions")
    parameters = dict(
        objective_means=np.column_stack([p["mean"] for p in objectives]),
        objective_covariances=np.stack([p["covariance"] for p in objectives]),
        noise_variances=np.column_stack([p["noise_variance"] for p in objectives]),
        risk_mean=risk["latent_mean"], risk_covariance=risk["covariance"],
        action_indices=np.asarray([a["action_index"] for a in actions]),
        reference=state["reference"],
    )
    return state, actions, parameters, prior_file


def calculate(state_name, prior_folder, output, *, n_paths=128, n_fantasies=8, seed=2026092571):
    from .conditional_knowledge_gradient import conditional_path_kg

    started = perf_counter()
    state, actions, parameters, prior_file = prepare(state_name, prior_folder)
    labels = {a["action_index"]: a["type"] for a in actions}
    report = {
        "state": state_name, "source": state["source"], "prior_result_file": str(prior_file),
        "learning_calls": state["learning_calls"], "learning_designs": state["learning_designs"],
        "pool_size": len(state["pool"]), "actions": actions,
        "n_paths": n_paths, "n_fantasies": n_fantasies, "terminal_settings": TERMINAL_SETTINGS,
        "new_physical_calls": 0, "fit_seconds": state["fit_seconds"], "calculations": [],
        "error_interpretation": "Within-repeat Monte Carlo standard errors describe outer objective-fantasy variation conditional on common inner paths. Independent full repeats also change the inner paths. Paired gain is a numerical diagnostic, not a fixed-finite-sample tower identity or an unbiased exact KG claim.",
    }
    result_file = Path(output) / f"{state_name}.json"
    write_json(result_file, report)
    for repeat in range(2):
        entropy = [seed, state["metadata"]["seed"], repeat]
        print(json.dumps({"state": state_name, "repeat": repeat + 1, "stage": "started"}), flush=True)
        result = conditional_path_kg(
            **parameters, rng=np.random.default_rng(np.random.SeedSequence(entropy)),
            n_paths=n_paths, n_fantasies=n_fantasies, **TERMINAL_SETTINGS)
        rows = result["actions"]
        for row in rows:
            row["type"] = labels[row["action_index"]]
        rankings = {
            "raw": _ranking(rows, "kg", "posterior_utilities"),
            "paired_gain": _ranking(rows, "paired_gain", "decision_gains"),
        }
        calculation = {k: v for k, v in result.items() if k != "actions"}
        calculation.update(repeat=repeat + 1, stream_entropy=entropy, rankings=rankings,
                           actions_ranked=sorted(rows, key=lambda row: (-row["kg"], row["action_index"])))
        report["calculations"].append(calculation)
        write_json(result_file, report)
        print(json.dumps({"state": state_name, "repeat": repeat + 1, "stage": "completed",
                          "seconds": result["total_seconds"], "rankings": rankings}), flush=True)
    first, second = report["calculations"]
    report["stability"] = {
        "raw": _stability(first, second, "raw", "kg"),
        "paired_gain": _stability(first, second, "paired_gain", "paired_gain"),
    }
    report["total_seconds"] = perf_counter() - started
    write_json(result_file, report)
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--prior", type=Path, default=PRIOR_DIAGNOSTIC)
    parser.add_argument("--state", choices=SAVED_STATES)
    parser.add_argument("--paths", type=int, default=128)
    parser.add_argument("--fantasies", type=int, default=8)
    parser.add_argument("--seed", type=int, default=2026092571)
    args = parser.parse_args()
    states = [args.state] if args.state else list(SAVED_STATES)
    args.output.mkdir(parents=True, exist_ok=False)
    write_json(args.output / "protocol.json", {
        "states": states, "previous_diagnostic": str(args.prior), "n_paths": args.paths,
        "objective_fantasies_per_action": args.fantasies, "independent_integrations": 2,
        "seed": args.seed, "action_rule": "Reuse all sixteen actions from the preceding diagnostic, in the saved order.",
        "terminal_settings": TERMINAL_SETTINGS, "new_physical_calls": 0,
        "method": "Gaussian conditional objective paths and truncated-normal probit augmentation; separately optimize the two Bernoulli branches and integrate with exact working-model probabilities.",
        "conditioning": "Fitted mean/risk hyperparameters, response-noise estimates, offsets and scales fixed; independent output working models.",
        "purpose": "Conditional-distribution and integration-cost diagnostic. No complete search or returned-set validation.",
    })
    for state_name in states:
        report = calculate(state_name, args.prior, args.output, n_paths=args.paths,
                           n_fantasies=args.fantasies, seed=args.seed)
        print(json.dumps({"state": state_name, "total_seconds": report["total_seconds"],
                          "stability": report["stability"]}), flush=True)


if __name__ == "__main__":
    main()
