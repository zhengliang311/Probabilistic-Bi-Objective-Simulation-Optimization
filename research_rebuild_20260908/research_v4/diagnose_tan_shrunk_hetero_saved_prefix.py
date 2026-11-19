"""Zero-response R*/G0/G1 predictions on six opened Tan shared-128 states.

Model-only P0/P1 candidate pools and a prespecified first-axis slice are
formed before analytic benchmark labels are read. This is developmental
diagnosis, never independent evidence of calibrated chance feasibility.
"""

import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.special import ndtr, ndtri

from .adaptive_b_g0_step import AdaptiveStepSettings, _history, action_rngs
from .candidates import propose_candidates
from .continuous_constraint_risk import fit_constraint_risk
from .diagnose_tan_adaptive_crossed_pool_risk import _models
from .diagnose_tan_objective_progress_branch import (
    PROBLEM_CODES, _objective_progress_coordinate_points)
from .fixed_search import _arrays
from .shrunk_hetero_constraint import fit_shrunk_hetero_constraint
from .tan_stress_benchmarks import TanStressBenchmark


STREAM = 20260930
ROOT = Path(__file__).resolve().parents[1]
ARMS = tuple((problem, seed) for problem in ("RZDT1", "RZDT2", "RZDT5")
             for seed in (2026092713, 2026092714))


def _existing_candidate_union(arm, rows, domain, reference):
    """Rebuild only P1; verify its P0 base against saved call-129 decisions."""
    stats, _ = _history(rows, domain)
    designs, _, counts, means, _, violations = _arrays(stats, domain)
    objectives, risks = _models(rows, domain)
    saved = {policy: json.loads((arm / policy / "decision_129.json").read_text(
        encoding="utf-8")) for policy in ("B", "G0")}
    settings = AdaptiveStepSettings(**saved["B"]["settings"])
    if saved["G0"]["settings"] != saved["B"]["settings"]:
        raise ValueError("different fixed-state candidate settings")
    args = dict(alpha=.05, n_global=settings.global_proposals,
                n_guided=settings.guided_proposals, archive_cap=settings.archive_cap,
                n_paths=settings.search_paths, origin_rule="sample_min",
                weight_rule="standard", reference=reference,
                max_selected=settings.max_selected,
                validation_replications=settings.validation_replications,
                delta=settings.delta)
    pools, checks = {}, {}
    for policy in ("B", "G0"):
        rng = action_rngs(STREAM, PROBLEM_CODES[arm.name.split("_")[0]],
                          int(arm.name.split("_")[1]), policy, 1)["candidate"]
        base = propose_candidates(domain, designs, means, violations/counts,
                                  objectives, risks[policy], rng,
                                  candidate_rule="baseline", **args)
        p0 = tuple(domain.validate_design(point)
                   for point in saved[policy]["candidate_pool"])
        checks[policy] = base.pool_designs == p0[:len(base.pool_designs)]
        if not checks[policy]:
            raise RuntimeError("saved candidate base did not reconstruct")
        added, _ = _objective_progress_coordinate_points(
            domain, base.pool_designs, base.new_indices, designs,
            np.asarray(base.diagnostics["objective_origin"]),
            np.asarray(base.diagnostics["objective_scale"]),
            objectives, risks[policy], reference)
        pools[f"P0_{policy}"] = p0
        pools[f"P1_{policy}"] = tuple(base.pool_designs) + tuple(added)
    return sorted(set().union(*pools.values())), {k: len(v) for k,v in pools.items()}, checks


def _continuous_summary(model, x):
    prediction = model.predict(x)
    mean = np.asarray(prediction["mean"])
    latent = np.asarray(prediction["latent_variance"])
    sd = np.sqrt(np.asarray(prediction["noise_variance"]))
    threshold = ndtri(.05) * sd
    q = np.where(latent > 0., ndtr((threshold - mean)
                                   / np.sqrt(np.maximum(latent, 1e-300))),
                 (mean <= threshold).astype(float))
    return {"p_hat": np.asarray(prediction["probability"]),
            "Q": q, "mean_q95": mean + ndtri(.95) * sd,
            "mean_g": mean, "mean_noise_sd": sd}


def _rstar_summary(model, x):
    result = model.summarize(x)
    phi = np.column_stack((np.ones(len(x)), x, x*x))
    psi = np.column_stack((np.ones(len(x)), 2*x-1))
    mean_g = (model.response_center + model.response_scale
              * (model.weights @ model.beta_means @ phi.T))
    mean_sd = (model.response_scale * model.weights
               @ np.exp(model.gamma_particles @ psi.T))
    return {"p_hat": result["posterior_mean_event_probability"],
            "Q": result["posterior_feasibility_probability"],
            "mean_q95": result["posterior_mean_quantile_95"],
            "mean_g": mean_g, "mean_noise_sd": mean_sd}


def _prediction_rows(designs, predictions):
    return [{"design": list(design), **{
        model: {field: float(values[field][i])
                for field in ("p_hat", "Q", "mean_q95", "mean_g", "mean_noise_sd")}
        for model, values in predictions.items()}}
        for i, design in enumerate(designs)]


def _arm_predictions(problem, seed, n_particles):
    arm = ROOT / "outputs/tan_adaptive_learning_20260930" / f"{problem}_{seed}"
    protocol = json.loads((arm / "shared/protocol.json").read_text(encoding="utf-8"))
    if (protocol["problem"], protocol["arm_seed"], protocol["response_stream"]) != (
            problem, seed, STREAM):
        raise ValueError("unexpected fixed-state response protocol")
    benchmark = TanStressBenchmark(problem, "heteroscedastic_gaussian")
    domain = benchmark.domain
    rows = [json.loads(line) for line in (arm / "shared/responses.jsonl").read_text(
        encoding="utf-8").splitlines()]
    if len(rows) != 128 or any(row["call"] != i+1 for i,row in enumerate(rows)):
        raise ValueError("expected 128 consecutive shared responses")
    reference = json.loads((Path(protocol["source"]) / "protocol.json").read_text(
        encoding="utf-8"))["reference"]
    union, pool_sizes, checks = _existing_candidate_union(arm, rows, domain, reference)
    axis = [(first, 0, 0, 0, 0) for first in domain.levels[0]]
    points = sorted(set(axis).union(union))
    x = np.array([domain.normalize(point) for point in points])
    response_designs = [tuple(row["design"]) for row in rows]
    train_x = np.array([domain.normalize(point) for point in response_designs])
    raw_g = np.array([row["response"][2] for row in rows])
    models = {}
    times = {}
    continuous_fit_status = {}
    started = perf_counter()
    rstar = fit_shrunk_hetero_constraint(
        train_x, raw_g, rng=np.random.default_rng(np.random.SeedSequence(
            [STREAM, PROBLEM_CODES[problem], seed, 341])), n_particles=n_particles)
    models["Rstar"] = _rstar_summary(rstar, x)
    times["Rstar"] = perf_counter() - started
    for label, heterogeneous in (("G0", False), ("G1", True)):
        started = perf_counter()
        model = fit_constraint_risk(train_x, response_designs, raw_g,
                                    residual=False, heteroscedastic=heterogeneous)
        models[label] = _continuous_summary(model, x)
        times[label] = perf_counter() - started
        continuous_fit_status[label] = {
            "converged": bool(model.diagnostics["converged"]),
            "optimizer_message": str(model.diagnostics["optimizer_message"]),
            "projected_gradient_inf_norm": float(
                model.diagnostics["projected_gradient_inf_norm"]),
        }
    row_by_design = {point: i for i,point in enumerate(points)}
    return {"problem": problem, "seed": seed, "response_stream": STREAM,
            "shared_training_responses": 128, "new_physical_calls": 0,
            "candidate_pool_sizes": pool_sizes,
            "base_reconstruction": checks, "candidate_union_size": len(union),
            "first_axis_size": len(axis), "fit_and_predict_seconds": times,
            "rstar_diagnostics": rstar.diagnostics,
            "continuous_fit_status": continuous_fit_status,
            "first_axis": _prediction_rows(axis, {name: {
                field: values[field][[row_by_design[p] for p in axis]]
                for field in values} for name,values in models.items()}),
            "candidate_union": _prediction_rows(union, {name: {
                field: values[field][[row_by_design[p] for p in union]]
                for field in values} for name,values in models.items()}),
            "zero": _prediction_rows([(0,0,0,0,0)], {name: {
                field: values[field][[row_by_design[(0,0,0,0,0)]]]
                for field in values} for name,values in models.items()})[0]}


def _score_panel(rows, benchmark):
    # Called only after all six prediction panels have been written.
    true_p = np.array([benchmark.violation_probability(row["design"]) for row in rows])
    true_q = np.array([benchmark._chance_margin(row["design"]) for row in rows])
    safe = true_p <= .05
    result = {"size": len(rows), "true_safe": int(safe.sum())}
    for model in ("Rstar", "G0", "G1"):
        p = np.array([row[model]["p_hat"] for row in rows])
        q = np.array([row[model]["mean_q95"] for row in rows])
        Q = np.array([row[model]["Q"] for row in rows])
        accepted = Q >= .95
        result[model] = {
            "risk_mae": float(np.mean(np.abs(p-true_p))),
            "q95_mae": float(np.mean(np.abs(q-true_q))),
            "accepted": int(accepted.sum()),
            "false_accept": int(np.sum(accepted & ~safe)),
            "severe_false_accept": int(np.sum(accepted & (true_p > .10))),
            "true_safe_covered": int(np.sum(accepted & safe)),
            "true_safe_coverage": float(np.mean(accepted[safe])) if safe.any() else None,
        }
    return result


def run(output, n_particles=256):
    predictions = {f"{problem}_{seed}": _arm_predictions(problem, seed, n_particles)
                   for problem,seed in ARMS}
    output = Path(output)
    prediction_file = output.with_name(output.stem + "_predictions.json")
    prediction_file.write_text(json.dumps(predictions, indent=2), encoding="utf-8")
    scores = {}
    for name, arm in predictions.items():
        benchmark = TanStressBenchmark(arm["problem"], "heteroscedastic_gaussian")
        zero = arm["zero"]
        design = zero["design"]
        scores[name] = {
            "first_axis": _score_panel(arm["first_axis"], benchmark),
            "candidate_union": _score_panel(arm["candidate_union"], benchmark),
            "zero": {"true_p": benchmark.violation_probability(design),
                     "true_q95": benchmark._chance_margin(design),
                     "true_mean_g": benchmark.mean_response(design)[2],
                     "true_noise_sd": benchmark.noise_scale(design)},
            "rstar_importance_ess": arm["rstar_diagnostics"]["importance_ess"],
            "continuous_fit_status": arm["continuous_fit_status"],
            "fit_and_predict_seconds": arm["fit_and_predict_seconds"],
            "candidate_union_size": arm["candidate_union_size"],
        }
    output.write_text(json.dumps(scores, indent=2), encoding="utf-8")
    return scores


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "outputs"
                        / "tan_shrunk_hetero_six_state_saved_prefix_20260930.json")
    parser.add_argument("--particles", type=int, default=256)
    args = parser.parse_args()
    print(json.dumps(run(args.output, args.particles), indent=2))


if __name__ == "__main__":
    main()
