"""Generate once, then compare models on the same counted Tan responses.

Run as ``python -m research_v4.tan_model_diagnostic generate OUTPUT`` or
``python -m research_v4.tan_model_diagnostic analyze OUTPUT --label fit_01``.
This is development prediction evidence, not an optimization experiment.
"""

import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.special import ndtr

from .problem import EvaluationBudget, Observation
from .statistics import ReplicateStatistics
from .tan_benchmarks import TanBenchmark


NAMES = ("RZDT1", "RZDT2", "RZDT5")
OBJECTIVE_MODELS = {
    "feature_pooled": (False, False),
    "residual_pooled": (True, False),
    "residual_spatial": (True, True),
}
VARIANTS = {
    "A_feature": ("feature_pooled", "feature"),
    "B_mean_residual": ("residual_pooled", "feature"),
    "C_risk_residual": ("residual_pooled", "residual"),
    "D_spatial_noise": ("residual_spatial", "residual"),
}


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2,
                               allow_nan=False) + "\n", encoding="utf-8")


def generate(output):
    output.mkdir(parents=True, exist_ok=False)
    protocol = {
        "seed": 2026092401, "names": NAMES, "designs_per_problem": 64,
        "replicates_per_design": 16, "folds": 4, "total_call_budget": 3072,
        "streams": "independent child streams for design, response and folds",
        "comparison": VARIANTS, "primary_split": "leave whole designs out",
        "repeat_diagnostic": "fold 0: reveal first 8 responses, predict last 8; other 48 designs unchanged",
        "truth_use": "evaluation after predictions only; no simulation validation or optimization",
    }
    write_json(output / "protocol.json", protocol)
    receipts = []
    for name, sequence in zip(NAMES, np.random.SeedSequence(protocol["seed"]).spawn(3)):
        design_seed, response_seed, fold_seed = sequence.spawn(3)
        rng = np.random.default_rng(design_seed)
        benchmark = TanBenchmark(name)
        designs = []
        seen = set()
        while len(designs) < 64:
            point = benchmark.domain.sample(rng)
            if point not in seen:
                seen.add(point)
                designs.append(point)
        budget = EvaluationBudget(1024, benchmark.make_simulator(
            np.random.default_rng(response_seed)), benchmark.spec)
        responses = np.empty((64, 16, 3))
        for i, point in enumerate(designs):
            for k in range(16):
                obs = budget.evaluate(point, phase="model_diagnostic")
                responses[i, k] = (*obs.objectives, obs.constraint)
        fold = np.empty(64, dtype=int)
        fold[np.random.default_rng(fold_seed).permutation(64)] = np.arange(64) % 4
        normalized = np.asarray([benchmark.domain.normalize(x) for x in designs])
        with (output / f"{name}.npz").open("xb") as handle:
            np.savez_compressed(handle, designs=designs, x=normalized,
                                responses=responses, fold=fold)
        receipts.append({"problem": name, "dimension": benchmark.domain.dimension,
                         "levels": list(map(len, benchmark.domain.levels)),
                         "cardinality": benchmark.domain.cardinality,
                         "attempted": budget.attempted, "completed": budget.completed,
                         "distinct_designs": len(designs), "seed_spawn_key": sequence.spawn_key})
        write_json(output / "calls.json", receipts)
    print(json.dumps({"output": str(output), "simulator_calls": sum(
        row["attempted"] for row in receipts)}, ensure_ascii=False), flush=True)


def summarize(designs, responses, counts):
    """Only observed training responses enter sufficient statistics."""
    stats = ReplicateStatistics()
    for design, rows, count in zip(designs, responses, counts):
        for y1, y2, g in rows[:count]:
            stats.update(Observation(tuple(design), (y1, y2), g))
    rows = [stats.by_design[tuple(x)] for x in designs]
    return (np.array([s.n for s in rows]), np.array([s.mean for s in rows]),
            np.array([s.M2 for s in rows]), np.array([s.violation_count for s in rows]))


def fit_split(x, designs, responses, counts, emit):
    from .objective_models import fit_objective
    from .risk_model import fit_risk

    n, means, sse, violations = summarize(designs, responses, counts)
    objectives, risks, diagnostics = {}, {}, {}
    for key, (residual, hetero) in OBJECTIVE_MODELS.items():
        models = []
        for j in range(2):
            start = perf_counter()
            model = fit_objective(x, n, means[:, j], sse[:, j], residual, hetero)
            info = {"component": f"{key}_Y{j+1}", "seconds": perf_counter()-start,
                    "fit": model.diagnostics}
            diagnostics[info["component"]] = info
            emit(info)
            models.append(model)
        objectives[key] = models
    for key, residual in (("feature", False), ("residual", True)):
        start = perf_counter()
        model = fit_risk(x, n, violations, residual)
        info = {"component": f"risk_{key}", "seconds": perf_counter()-start,
                "fit": model.diagnostics}
        diagnostics[info["component"]] = info
        emit(info)
        risks[key] = model
    return objectives, risks, diagnostics


def predictions(models, x):
    objectives, risks, _ = models
    result = {}
    for key, pair in objectives.items():
        pred = [model.predict(x) for model in pair]
        for field in ("mean", "latent_variance", "noise_variance"):
            result[f"{key}_{field}"] = np.column_stack([p[field] for p in pred])
    for key, model in risks.items():
        for field, value in model.predict(x).items():
            if field in ("probability", "latent_mean", "latent_variance"):
                result[f"risk_{key}_{field}"] = value
    return result


def objective_scores(pred, key, raw, true_mean, true_variance):
    mean = pred[f"{key}_mean"]
    latent = np.maximum(pred[f"{key}_latent_variance"], 0)
    noise = pred[f"{key}_noise_variance"]
    variance = latent + noise
    error = mean-true_mean
    scores = []
    for j in range(2):
        score = {
            "mean_rmse": float(np.sqrt(np.mean(error[:, j]**2))),
            "mean_bias": float(np.mean(error[:, j])),
            "latent_95_coverage": float(np.mean(np.abs(error[:, j]) <= 1.96*np.sqrt(latent[:, j]))),
            "latent_95_mean_width": float(np.mean(3.92*np.sqrt(latent[:, j]))),
            "mean_noise_ratio": float(np.mean(noise[:, j]/true_variance)),
            "noise_ratio_range": [float(np.min(noise[:, j]/true_variance)),
                                  float(np.max(noise[:, j]/true_variance))],
        }
        if raw is not None:
            delta = raw[:, :, j] - mean[:, j, None]
            # Gaussian prediction conditional on fitted noise/hyperparameters;
            # latent mean uncertainty is included, parameter uncertainty is not.
            nlpd = .5*(np.log(2*np.pi*variance[:, j, None]) + delta**2/variance[:, j, None])
            score.update(response_nlpd=float(np.mean(np.mean(nlpd, axis=1))),
                         response_95_coverage=float(np.mean(np.mean(
                             np.abs(delta) <= 1.96*np.sqrt(variance[:, j, None]), axis=1))))
        scores.append(score)
    return scores


def risk_scores(pred, key, raw, truth, alpha=.05):
    p = pred[f"risk_{key}_probability"]
    m = pred[f"risk_{key}_latent_mean"]
    sd = np.sqrt(np.maximum(pred[f"risk_{key}_latent_variance"], 0))
    lo, hi = ndtr(m-1.96*sd), ndtr(m+1.96*sd)
    unsafe, declared = truth > alpha, p <= alpha
    near = (truth >= .01) & (truth <= .15)
    score = {
        "probability_rmse": float(np.sqrt(np.mean((p-truth)**2))),
        "probability_95_coverage": float(np.mean((lo <= truth) & (truth <= hi))),
        "probability_95_mean_width": float(np.mean(hi-lo)),
        "unsafe_predicted_feasible": int(np.sum(unsafe & declared)),
        "true_unsafe_designs": int(np.sum(unsafe)),
        "near_boundary_designs": int(np.sum(near)),
        "near_boundary_unsafe_predicted_feasible": int(np.sum(near & unsafe & declared)),
        "near_boundary_true_unsafe_designs": int(np.sum(near & unsafe)),
        "safe_predicted_infeasible": int(np.sum(~unsafe & ~declared)),
        "true_safe_designs": int(np.sum(~unsafe)),
    }
    if raw is not None:
        b = (raw[:, :, 2] > 0).astype(float)
        clipped = np.clip(p, 1e-15, 1-1e-15)
        score.update(brier=float(np.mean(np.mean((b-p[:, None])**2, axis=1))),
                     log_score=float(np.mean(np.mean(-b*np.log(clipped[:, None])
                                    -(1-b)*np.log1p(-clipped[:, None]), axis=1))))
    return score


def score_panel(pred, raw, true_mean, true_risk, true_variance):
    return {variant: {"objectives": objective_scores(pred, om, raw, true_mean, true_variance),
                      "risk": risk_scores(pred, rm, raw, true_risk)}
            for variant, (om, rm) in VARIANTS.items()}


def analyze(output, label):
    destination = output / label
    destination.mkdir(exist_ok=False)
    write_json(destination / "settings.json", {
        "objective": "Tan feature total kernel; optional isotropic Matern52; training-only marginal likelihood",
        "constant_noise": "sum(training SSE) / sum(training count - 1)",
        "spatial_noise": "whitened log-variance MAP; unit prior variance, fixed lengthscale 0.5; full replicate likelihood",
        "risk": "Binomial-probit Laplace; training-only approximate marginal likelihood",
        "risk_feature_amplitudes": [1, 10, 100, 1000, 10000, 100000],
        "risk_residual_lengthscales": [.2, .5, 1.],
        "risk_residual_variance": 1.,
        "intervals": "conditional plug-in approximations, not calibrated confidence intervals",
        "near_boundary_risk_band": [.01, .15],
    })
    result = {"status": "running", "extra_simulator_calls": 0, "problems": {},
              "interpretation": "same-data development diagnostics; posterior intervals condition on fitted hyperparameters",
              "variants": VARIANTS}
    with (destination / "events.jsonl").open("x", encoding="utf-8") as log:
        for name in NAMES:
            with np.load(output / f"{name}.npz") as data:
                designs, x, raw, folds = (data[k] for k in ("designs", "x", "responses", "fold"))
            crossvalidated = {}
            first_predictions = None
            fold_diagnostics = []
            for fold in range(4):
                train, test = folds != fold, folds == fold

                def emit(info):
                    event = {"problem": name, "fold": fold, **info}
                    log.write(json.dumps(event, ensure_ascii=False, allow_nan=False) + "\n")
                    log.flush()
                    print(f"{name} fold={fold} {info['component']} {info['seconds']:.2f}s", flush=True)

                models = fit_split(x[train], designs[train], raw[train], np.full(sum(train), 16), emit)
                pred = predictions(models, x[test])
                for key, values in pred.items():
                    if key not in crossvalidated:
                        crossvalidated[key] = np.empty((64,) + values.shape[1:])
                    crossvalidated[key][test] = values
                fold_diagnostics.append(models[2])
                if fold == 0:
                    first_predictions = pred
                    # Evaluator locations supplied only after fitting. No oracle
                    # objective, noise or risk is a model-fitting argument.
                    benchmark = TanBenchmark(name)
                    front_designs = benchmark.reference_designs()
                    front_x = np.array([benchmark.domain.normalize(d) for d in front_designs])
                    front_predictions = predictions(models, front_x)
                    np.savez_compressed(destination / f"{name}_front_predictions.npz", **front_predictions)
            np.savez_compressed(destination / f"{name}_cv_predictions.npz", **crossvalidated)
            test = folds == 0
            counts = np.where(test, 8, 16)

            def emit_repeats(info):
                log.write(json.dumps({"problem": name, "phase": "reveal_8", **info},
                                     ensure_ascii=False, allow_nan=False) + "\n")
                log.flush()
                print(f"{name} reveal_8 {info['component']} {info['seconds']:.2f}s", flush=True)

            repeated_models = fit_split(x, designs, raw, counts, emit_repeats)
            repeat_predictions = predictions(repeated_models, x[test])
            np.savez_compressed(destination / f"{name}_repeat_predictions.npz", **repeat_predictions)
            # Save predictions first, then compute evaluator-only truth.
            benchmark = TanBenchmark(name)
            truth_mean = np.array([benchmark.mean_response(d)[:2] for d in designs])
            truth_risk = np.array([benchmark.violation_probability(d) for d in designs])
            front_mean = np.array([benchmark.mean_response(d)[:2] for d in front_designs])
            front_risk = np.array([benchmark.violation_probability(d) for d in front_designs])
            variance = benchmark.noise_sd**2
            result["problems"][name] = {
                "unseen_designs": score_panel(crossvalidated, raw, truth_mean, truth_risk, variance),
                "front_extrapolation_fold0": score_panel(front_predictions, None, front_mean, front_risk, variance),
                "repeat_before_reveal": score_panel(first_predictions, raw[test, 8:], truth_mean[test], truth_risk[test], variance),
                "repeat_after_reveal": score_panel(repeat_predictions, raw[test, 8:], truth_mean[test], truth_risk[test], variance),
                "fold_fits": fold_diagnostics, "repeat_fits": repeated_models[2],
                "note": "repeat comparison reveals 128 already counted responses; it is not an equal-training-data comparison",
            }
            write_json(destination / "summary.json", result)
    result["status"] = "completed"
    write_json(destination / "summary.json", result)
    print(json.dumps({"status": "completed", "summary": str(destination / "summary.json"),
                      "extra_simulator_calls": 0}, ensure_ascii=False), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("generate", "analyze"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--label", default="fit_01")
    args = parser.parse_args()
    if args.action == "generate":
        generate(args.output)
    else:
        analyze(args.output, args.label)


if __name__ == "__main__":
    main()
