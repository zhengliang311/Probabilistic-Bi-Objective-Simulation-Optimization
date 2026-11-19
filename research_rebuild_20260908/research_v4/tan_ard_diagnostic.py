"""One same-data ordinal ARD comparison; reuse other fit_02 components."""

import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np

from .objective_models import fit_objective
from .tan_benchmarks import TanBenchmark
from .tan_model_diagnostic import NAMES, objective_scores, summarize, write_json


def fit_pair(x, designs, raw, counts, emit):
    n, means, sse, _ = summarize(designs, raw, counts)
    models = []
    for j in range(2):
        start = perf_counter()
        model = fit_objective(x, n, means[:, j], sse[:, j], True, False, ard=True)
        emit({"objective": j+1, "seconds": perf_counter()-start, "fit": model.diagnostics})
        models.append(model)
    return models


def predict_pair(models, x):
    predictions = [model.predict(x) for model in models]
    return {f"ard_{field}": np.column_stack([p[field] for p in predictions])
            for field in ("mean", "latent_variance", "noise_variance")}


def run(output, baseline_label, label):
    target = output / label
    target.mkdir(exist_ok=False)
    baseline = json.loads((output/baseline_label/"summary.json").read_text(encoding="utf-8"))
    result = {"status": "running", "simulator_calls": 0, "baseline": baseline_label,
              "change": "isotropic Matern52 objective residual to ARD; all coordinate scales trained symmetrically",
              "unchanged": "data, folds, features, pooled noise, risk models, scoring",
              "problems": {}}
    write_json(target / "settings.json", {
        "baseline": baseline_label, "initial_lengthscale_each_coordinate": .5,
        "lengthscale_bounds_each_coordinate": [.03, 3.],
        "learning": "training-only Gaussian marginal likelihood, no evaluator inputs",
        "additional_simulator_calls": 0,
    })
    with (target / "events.jsonl").open("x", encoding="utf-8") as log:
        for name in NAMES:
            with np.load(output / f"{name}.npz") as arrays:
                designs, x, raw, folds = (arrays[k] for k in ("designs", "x", "responses", "fold"))
            cv, fit_info = {}, []
            for fold in range(4):
                train, test = folds != fold, folds == fold

                def emit(event):
                    row = {"problem": name, "fold": fold, **event}
                    fit_info.append(row)
                    log.write(json.dumps(row, allow_nan=False)+"\n")
                    log.flush()
                    print(f"{name} fold={fold} Y{event['objective']} {event['seconds']:.2f}s", flush=True)

                models = fit_pair(x[train], designs[train], raw[train], np.full(sum(train), 16), emit)
                pred = predict_pair(models, x[test])
                for key, values in pred.items():
                    if key not in cv:
                        cv[key] = np.empty((64, 2))
                    cv[key][test] = values
                if fold == 0:
                    before = pred
                    benchmark = TanBenchmark(name)
                    front_designs = benchmark.reference_designs()
                    front_x = np.array([benchmark.domain.normalize(d) for d in front_designs])
                    front = predict_pair(models, front_x)
                    np.savez_compressed(target/f"{name}_front_predictions.npz", **front)
            np.savez_compressed(target/f"{name}_cv_predictions.npz", **cv)
            test = folds == 0

            def emit_repeat(event):
                row = {"problem": name, "phase": "reveal_8", **event}
                fit_info.append(row)
                log.write(json.dumps(row, allow_nan=False)+"\n")
                log.flush()

            repeated = fit_pair(x, designs, raw, np.where(test, 8, 16), emit_repeat)
            after = predict_pair(repeated, x[test])
            np.savez_compressed(target/f"{name}_repeat_predictions.npz", **after)
            # Evaluator only: truth is evaluated after all predictions are saved.
            truth = np.array([benchmark.mean_response(d)[:2] for d in designs])
            front_truth = np.array([benchmark.mean_response(d)[:2] for d in front_designs])
            variance = benchmark.noise_sd**2
            panels = {
                "unseen_designs": objective_scores(cv, "ard", raw, truth, variance),
                "front_extrapolation_fold0": objective_scores(front, "ard", None, front_truth, variance),
                "repeat_before_reveal": objective_scores(before, "ard", raw[test, 8:], truth[test], variance),
                "repeat_after_reveal": objective_scores(after, "ard", raw[test, 8:], truth[test], variance),
            }
            result["problems"][name] = {
                panel: {"isotropic": baseline["problems"][name][panel]["B_mean_residual"]["objectives"], "ard": score}
                for panel, score in panels.items()}
            result["problems"][name]["fits"] = fit_info
            write_json(target / "summary.json", result)
    result["status"] = "completed"
    write_json(target / "summary.json", result)
    print(json.dumps({"summary": str(target/"summary.json"), "simulator_calls": 0}), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--baseline", default="fit_02")
    parser.add_argument("--label", default="ard_01")
    args = parser.parse_args()
    run(args.output, args.baseline, args.label)
