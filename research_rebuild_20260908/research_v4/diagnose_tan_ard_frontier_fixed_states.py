"""Zero-response isotropic-versus-ARD objective check on six saved shared prefixes.

The four candidate pools are reconstructed with the original isotropic model.
All predictions are saved before analytic benchmark truth is consulted.
"""

import json
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.stats import binom

from .adaptive_b_g0_step import AdaptiveStepSettings, _history, action_rngs
from .candidates import propose_candidates
from .diagnose_tan_adaptive_crossed_pool_risk import (
    ALPHA, DELTA, K, N_VALIDATION, SELECTION_PATHS, STREAM,
    _draw_objectives, _draw_risk, _models,
)
from .diagnose_tan_objective_progress_branch import (
    PROBLEM_CODES, _objective_progress_coordinate_points, _seeds,
)
from .fixed_search import _arrays, _json
from .objective_models import fit_objective
from .tan_benchmarks import TanBenchmark
from .tan_stress_benchmarks import TanStressBenchmark
from .terminal import validation_cutoff


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "outputs/tan_ard_frontier_six_states_20260930"
STATES = tuple((problem, arm_seed) for problem in ("RZDT1", "RZDT2", "RZDT5")
               for arm_seed in (2026092713, 2026092714))


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _pools(problem, arm_seed):
    started = perf_counter()
    arm = ROOT / f"outputs/tan_adaptive_learning_{STREAM}/{problem}_{arm_seed}"
    prior = _read(ROOT / f"outputs/tan_objective_progress_four_pool_{problem}_{arm_seed}_{STREAM}.json")
    rows = [json.loads(line) for line in (arm / "shared/responses.jsonl").read_text(
        encoding="utf-8").splitlines()]
    if len(rows) != 128 or prior["shared_training_responses"] != 128:
        raise ValueError("expected the fixed shared128 prefix")
    domain = TanBenchmark(problem).domain
    stats, _ = _history(rows, domain)
    designs, x, counts, means, sse, violations = _arrays(stats, domain)
    fitted_at = perf_counter()
    isotropic, risks = _models(rows, domain)
    fit_seconds = perf_counter() - fitted_at
    saved = {policy: _read(arm / policy / "decision_129.json") for policy in ("B", "G0")}
    settings = AdaptiveStepSettings(**saved["B"]["settings"])
    if saved["G0"]["settings"] != saved["B"]["settings"]:
        raise ValueError("first-step B/G0 settings differ")
    reference = tuple(prior["reference"])
    args = dict(alpha=ALPHA, n_global=settings.global_proposals,
                n_guided=settings.guided_proposals, archive_cap=settings.archive_cap,
                n_paths=settings.search_paths, origin_rule="sample_min",
                weight_rule="standard", reference=reference, max_selected=K,
                validation_replications=N_VALIDATION, delta=DELTA)
    pools = {}
    for policy in ("B", "G0"):
        pool = tuple(domain.validate_design(point) for point in saved[policy]["candidate_pool"])
        base = propose_candidates(
            domain, designs, means, violations / counts, isotropic, risks[policy],
            action_rngs(STREAM, PROBLEM_CODES[problem], arm_seed, policy, 1)["candidate"],
            candidate_rule="baseline", **args)
        if base.pool_designs != pool[:len(base.pool_designs)]:
            raise RuntimeError(f"{problem}/{arm_seed}/{policy}: saved pool prefix differs")
        added, diagnostic = _objective_progress_coordinate_points(
            domain, base.pool_designs, base.new_indices, designs,
            np.asarray(base.diagnostics["objective_origin"]),
            np.asarray(base.diagnostics["objective_scale"]), isotropic,
            risks[policy], reference)
        p1 = tuple(base.pool_designs) + tuple(added)
        pools[f"P0_{policy}"] = pool
        pools[f"P1_{policy}"] = p1
        if diagnostic["coordinate_scans"] != 360:
            raise RuntimeError("coordinate scan budget changed")
    union = tuple(dict.fromkeys(point for pool in pools.values() for point in pool))
    if len(union) != prior["candidate_union_size"]:
        raise RuntimeError(f"{problem}/{arm_seed}: candidate union size differs")
    index = {point: i for i, point in enumerate(union)}
    subsets = {name: np.asarray([index[point] for point in pool], dtype=int)
               for name, pool in pools.items()}
    for name, subset in subsets.items():
        if len(subset) != prior["cells"][f"{name}_pool__B_risk"]["pool_size"]:
            raise RuntimeError(f"{problem}/{arm_seed}/{name}: pool size differs")
    return (prior, domain, x, counts, means, sse, isotropic, risks,
            union, subsets, reference,
            {"isotropic_and_risk_fit": fit_seconds,
             "candidate_reconstruction": perf_counter() - started - fit_seconds})


def _support(predictions, risks, subsets, reference, problem, arm_seed):
    seeds = _seeds(PROBLEM_CODES[problem], arm_seed)
    y = _draw_objectives(predictions, seeds["selection_objectives"], SELECTION_PATHS)
    cutoff = validation_cutoff(N_VALIDATION, ALPHA, DELTA, K)
    summary = {}
    for risk_name, risk in risks.items():
        p = _draw_risk(risk, seeds["selection_risk"], SELECTION_PATHS)
        for pool_name, ix in subsets.items():
            rectangle = np.all(y[:, ix] < reference, axis=2)
            retention = (p[:, ix] <= ALPHA) * binom.cdf(
                cutoff, N_VALIDATION, p[:, ix])
            summary[f"{pool_name}_pool__{risk_name}_risk"] = {
                "objective_paths": int(rectangle.any(axis=1).sum()),
                "joint_paths": int((rectangle & (retention > 0)).any(axis=1).sum()),
            }
    return summary


def _save_predictions(problem, arm_seed, output):
    (prior, domain, x, counts, means, sse, isotropic, risks,
     union, subsets, reference, times) = _pools(problem, arm_seed)
    started = perf_counter()
    ard = tuple(fit_objective(x, counts, means[:, j], sse[:, j],
                              residual=True, heteroscedastic=False, ard=True)
                for j in range(2))
    times["ard_fit"] = perf_counter() - started
    prediction_at = perf_counter()
    x_union = np.asarray([domain.normalize(point) for point in union])
    risk_predictions = {name: model.predict(x_union, covariance=True)
                        for name, model in risks.items()}
    predictions = {name: [model.predict(x_union) for model in models]
                   for name, models in (("isotropic", isotropic), ("ard", ard))}
    support = {name: _support(value, risk_predictions, subsets, reference,
                              problem, arm_seed)
               for name, value in predictions.items()}
    for cell, saved in prior["cells"].items():
        if support["isotropic"][cell]["joint_paths"] != saved["selection_paths_with_joint_support"]:
            raise RuntimeError(f"{problem}/{arm_seed}/{cell}: original path support differs")
    times["posterior_prediction_and_paths"] = perf_counter() - prediction_at
    matrices = {f"{name}_{field}": np.column_stack([row[field] for row in value])
                for name, value in predictions.items()
                for field in ("mean", "latent_variance")}
    matrices.update(designs=np.asarray(union, dtype=int),
                    membership=np.column_stack([np.isin(np.arange(len(union)), ix)
                                                for ix in subsets.values()]))
    output.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(output / f"{problem}_{arm_seed}_predictions.npz", **matrices)
    metadata = {
        "problem": problem, "arm_seed": arm_seed, "reference": reference,
        "candidate_union_size": len(union), "pool_order": list(subsets),
        "pool_sizes": {name: len(ix) for name, ix in subsets.items()},
        "shared_training_responses": 128, "new_physical_calls": 0,
        "fit": {"isotropic": [model.diagnostics for model in isotropic],
                "ard": [model.diagnostics for model in ard]},
        "path_support": support, "seconds": times,
    }
    (output / f"{problem}_{arm_seed}_predictions.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2, default=_json) + "\n",
        encoding="utf-8")
    return metadata


def _scores(mean, truth):
    error = mean - truth
    return {"n": len(error), "bias": np.mean(error, axis=0).tolist(),
            "mae": np.mean(np.abs(error), axis=0).tolist(),
            "rmse": np.sqrt(np.mean(error**2, axis=0)).tolist()}


def _score_truth(problem, arm_seed, output, metadata):
    benchmark = TanStressBenchmark(problem, "heteroscedastic_gaussian")
    with np.load(output / f"{problem}_{arm_seed}_predictions.npz") as prediction:
        designs = [tuple(map(int, row)) for row in prediction["designs"]]
        truth = np.asarray([benchmark.mean_response(point)[:2] for point in designs])
        true_risk = np.asarray([benchmark.violation_probability(point) for point in designs])
        relevant = (true_risk <= ALPHA) & np.all(truth < metadata["reference"], axis=1)
        pool_masks = {name: prediction["membership"][:, j].astype(bool)
                      for j, name in enumerate(metadata["pool_order"])}
        result = {"true_relevant_in_union": int(relevant.sum()), "models": {}}
        for name in ("isotropic", "ard"):
            mean = prediction[f"{name}_mean"]
            predicted_inside = np.all(mean < metadata["reference"], axis=1)
            model = {"all_union": _scores(mean, truth),
                     "true_relevant": (_scores(mean[relevant], truth[relevant])
                                       if relevant.any() else None),
                     "relevant_mean_misses": int((relevant & ~predicted_inside).sum()),
                     "true_objective_outside_predicted_inside": int((~np.all(
                         truth < metadata["reference"], axis=1) & predicted_inside).sum()),
                     "pools": {}}
            for pool_name, mask in pool_masks.items():
                r = relevant & mask
                model["pools"][pool_name] = {
                    "true_relevant": int(r.sum()),
                    "relevant_mean_misses": int((r & ~predicted_inside).sum()),
                    "relevant_second_objective_bias": float(np.mean(mean[r, 1] - truth[r, 1]))
                    if r.any() else None,
                }
            result["models"][name] = model
        for pool_name, mask in pool_masks.items():
            if int((relevant & mask).sum()) != _read(
                    ROOT / f"outputs/tan_objective_progress_four_pool_{problem}_{arm_seed}_{STREAM}.json"
                )["posthoc_truth_by_pool"][pool_name]["true_safe_inside_reference_count"]:
                raise RuntimeError(f"{problem}/{arm_seed}/{pool_name}: posthoc truth count differs")
    return result


def run(output=OUTPUT):
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    output.mkdir(parents=True)
    records = {}
    for problem, arm_seed in STATES:
        label = f"{problem}_{arm_seed}"
        print(f"{label}: fitting and saving pre-truth predictions", flush=True)
        records[label] = _save_predictions(problem, arm_seed, output)
    # Analytic truth is first queried only after every state's predictions exist.
    result = {"status": "completed", "new_physical_calls": 0, "states": {}}
    for problem, arm_seed in STATES:
        label = f"{problem}_{arm_seed}"
        result["states"][label] = {**records[label],
                                   "posthoc": _score_truth(problem, arm_seed, output, records[label])}
    (output / "summary.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, default=_json) + "\n",
        encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps({"states": list(run()["states"]), "new_physical_calls": 0}))
