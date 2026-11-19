"""Zero-response comparison of isotropic and additive objective residuals.

The ``predict-*`` commands use observed training responses and public query
coordinates only. Separate ``evaluate-*`` commands reveal held-out responses
or analytic Tan labels after predictions have been saved. These are development
diagnostics, not independent optimization results.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial.distance import cdist

from .adaptive_b_g0_step import _history
from .fixed_search import _arrays
from .objective_models import fit_objective
from .tan_benchmarks import TanBenchmark
from .tan_model_diagnostic import summarize


ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "outputs/tan_model_diagnostic_20260924_01"
SIX_STATES = ROOT / "outputs/tan_p1_area_six_state_20261003"
OUTPUT = ROOT / "outputs/tan_additive_residual_diagnostic_20260928"
PROBLEMS = ("RZDT1", "RZDT2", "RZDT5")
SEEDS = (2026092713, 2026092714)
KERNELS = ("isotropic", "additive")
Z95 = 1.959963984540054


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write_new(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


def _fit_summary_pair(x_train, counts, means, sse, x_query):
    result = {}
    for kernel in KERNELS:
        models = []
        for j in range(2):
            args = dict(residual=True, heteroscedastic=False)
            if kernel == "additive":
                args["residual_kernel"] = "additive"
            models.append(fit_objective(x_train, counts, means[:, j], sse[:, j], **args))
        converged = all(model.diagnostics["converged"] for model in models)
        row = {"converged": converged,
               "fits": [model.diagnostics for model in models]}
        if converged:
            predicted = [model.predict(x_query) for model in models]
            for field in ("mean", "latent_variance", "noise_variance"):
                row[field] = np.column_stack([p[field] for p in predicted]).tolist()
        result[kernel] = row
    return result


def _fit_pair(x_train, designs_train, observed, x_query):
    """Only the explicitly sliced training response array is passed here."""
    counts, means, sse, _ = summarize(
        designs_train, observed, np.full(len(designs_train), observed.shape[1]))
    return _fit_summary_pair(x_train, counts, means, sse, x_query)


def _panel_arrays(problem):
    with np.load(PANEL / f"{problem}.npz") as data:
        designs, x, responses, fold = (data[k] for k in
                                       ("designs", "x", "responses", "fold"))
    if (designs.shape != (64, 5) or x.shape != (64, 5)
            or responses.shape != (64, 16, 3) or fold.shape != (64,)
            or np.bincount(fold, minlength=4).tolist() != [16]*4
            or len({tuple(point) for point in designs}) != 64):
        raise ValueError(f"{problem}: expected 64 distinct designs and four fixed 16-design folds")
    return designs, x, responses, fold


def predict_cv():
    """Train on one 16-design fold's first eight responses; query other 48."""
    saved = {"training_calls_per_fit": 128, "new_simulator_calls": 0,
             "split": "one 16-design fold trains; the other 48 designs are held out",
             "problems": {}}
    for problem in PROBLEMS:
        designs, x, responses, fold = _panel_arrays(problem)
        folds = []
        for k in range(4):
            train, test = np.flatnonzero(fold == k), np.flatnonzero(fold != k)
            # The only response slice available to the fitting routine.
            observed = responses[train, :8].copy()
            nearest = cdist(x[test], x[train]).min(axis=1)
            tail_train = x[train, 1:].sum(axis=1)
            tail_test = x[test, 1:].sum(axis=1)
            folds.append({
                "training_design_indices": train.tolist(),
                "query_design_indices": test.tolist(),
                "query_designs": designs[test].tolist(),
                "geometry": {
                    "nearest_normalized_distance": nearest.tolist(),
                    "training_tail_sum_min": float(tail_train.min()),
                    "query_tail_sum_min": float(tail_test.min()),
                    "query_below_training_tail_min": int(np.sum(tail_test < tail_train.min())),
                },
                "models": _fit_pair(x[train], designs[train], observed, x[test]),
            })
        saved["problems"][problem] = {"folds": folds}
    _write_new(OUTPUT / "cv_predictions.json", saved)
    return {problem: {kernel: sum(
        int(row["models"][kernel]["converged"])
        for row in saved["problems"][problem]["folds"])
        for kernel in KERNELS} for problem in PROBLEMS}


def _cv_scores(folds, raw, truth_mean, kernel):
    """Average each held-out design over its three test folds, then designs."""
    per_design = [[] for _ in range(64)]
    for fold in folds:
        prediction = fold["models"][kernel]
        if not prediction["converged"]:
            return {"status": "fit_failed", "failed_training_folds": [
                k for k, row in enumerate(folds)
                if not row["models"][kernel]["converged"]]}
        mean = np.asarray(prediction["mean"])
        latent = np.asarray(prediction["latent_variance"])
        noise = np.asarray(prediction["noise_variance"])
        for i, design_index in enumerate(fold["query_design_indices"]):
            y = raw[design_index, :, :2]
            ybar = y.mean(axis=0)
            sample_var = y.var(axis=0, ddof=1)
            predictive_var = latent[i] + noise[i]
            delta = y - mean[i]
            nlpd = .5*(np.log(2*np.pi*predictive_var)
                       + delta**2/predictive_var).mean(axis=0)
            per_design[design_index].append({
                "error": mean[i]-ybar,
                "truth_error": mean[i]-truth_mean[design_index],
                "nlpd": nlpd,
                "sample_mean_covered": np.abs(mean[i]-ybar) <= Z95*np.sqrt(
                    latent[i] + sample_var/len(y)),
                "latent_truth_covered": np.abs(mean[i]-truth_mean[design_index])
                    <= Z95*np.sqrt(latent[i]),
                "response_covered": (np.abs(delta) <= Z95*np.sqrt(predictive_var)).mean(axis=0),
            })
    if any(len(rows) != 3 for rows in per_design):
        raise ValueError("each design must appear in exactly three held-out folds")
    fields = ("error", "truth_error", "nlpd", "sample_mean_covered", "latent_truth_covered",
              "response_covered")
    by_design = {field: np.asarray([
        np.asarray([row[field] for row in rows]).mean(axis=0)
        for rows in per_design]) for field in fields}
    squared_error = np.asarray([
        np.mean(np.asarray([row["error"] for row in rows])**2, axis=0)
        for rows in per_design])
    truth_squared_error = np.asarray([
        np.mean(np.asarray([row["truth_error"] for row in rows])**2, axis=0)
        for rows in per_design])
    sample_mae = np.asarray([
        np.mean(np.abs([row["error"] for row in rows]), axis=0)
        for rows in per_design])
    truth_mae = np.asarray([
        np.mean(np.abs([row["truth_error"] for row in rows]), axis=0)
        for rows in per_design])
    return {"status": "scored", "distinct_test_designs": 64,
            "design_fold_predictions": 192,
            "per_design": [{
                "design_index": i,
                "analytic_mean_absolute_error": truth_mae[i].tolist(),
                "holdout_sample_mean_absolute_error": sample_mae[i].tolist(),
                "raw_response_nlpd": by_design["nlpd"][i].tolist(),
                "analytic_latent_mean_95_coverage":
                    by_design["latent_truth_covered"][i].tolist(),
            } for i in range(64)],
            "objectives": [{
                "holdout_sample_mean_rmse": float(np.sqrt(squared_error[:, j].mean())),
                "holdout_sample_mean_mae": float(sample_mae[:, j].mean()),
                "holdout_sample_mean_bias": float(by_design["error"][:, j].mean()),
                "analytic_mean_rmse": float(np.sqrt(truth_squared_error[:, j].mean())),
                "analytic_mean_mae": float(truth_mae[:, j].mean()),
                "analytic_mean_bias": float(by_design["truth_error"][:, j].mean()),
                "raw_response_nlpd": float(by_design["nlpd"][:, j].mean()),
                "holdout_sample_mean_95_approx_coverage":
                    float(by_design["sample_mean_covered"][:, j].mean()),
                "analytic_latent_mean_95_coverage":
                    float(by_design["latent_truth_covered"][:, j].mean()),
                "raw_response_95_coverage": float(by_design["response_covered"][:, j].mean()),
            } for j in range(2)]}


def evaluate_cv():
    saved = _read(OUTPUT / "cv_predictions.json")
    scores = {"source": "cv_predictions.json", "new_simulator_calls": 0,
              "evaluation": "16 held-out responses per design; design-level mean over three test folds",
              "problems": {}}
    for problem in PROBLEMS:
        designs, _, raw, fold = _panel_arrays(problem)
        # Analytic means are evaluator-only and never enter predict_cv.
        benchmark = TanBenchmark(problem)
        truth_mean = np.asarray([benchmark.mean_response(point)[:2]
                                 for point in designs])
        rows = saved["problems"][problem]["folds"]
        if any(set(row["training_design_indices"]) != set(np.flatnonzero(fold == k))
               or set(row["query_design_indices"]) != set(np.flatnonzero(fold != k))
               for k, row in enumerate(rows)):
            raise ValueError(f"{problem}: saved fold identities differ from original panel")
        nearest = np.concatenate([np.asarray(row["geometry"]
                                  ["nearest_normalized_distance"]) for row in rows])
        scores["problems"][problem] = {
            "geometry": {
                "nearest_distance_min_median_max": [float(f(nearest)) for f in
                    (np.min, np.median, np.max)],
                "folds": [row["geometry"] for row in rows],
            },
            "models": {kernel: _cv_scores(rows, raw, truth_mean, kernel)
                       for kernel in KERNELS},
        }
    _write_new(OUTPUT / "cv_scores.json", scores)
    return {problem: {kernel: scores["problems"][problem]["models"][kernel]["status"]
                      for kernel in KERNELS} for problem in PROBLEMS}


def _shared_prefix(problem, seed):
    arm = SIX_STATES / f"{problem}_{seed}"
    protocol = _read(arm / "shared/protocol.json")
    if protocol["response_stream"] != 20261003:
        raise ValueError(f"{problem}/{seed}: expected 20261003 response stream")
    domain = TanBenchmark(problem).domain
    rows = [json.loads(line) for line in
            (arm / "shared/responses.jsonl").read_text(encoding="utf-8").splitlines()]
    if len(rows) != 128:
        raise ValueError(f"{problem}/{seed}: expected 128 complete responses")
    stats, _ = _history(rows, domain)
    designs, x, counts, means, sse, _ = _arrays(stats, domain)
    if len(designs) != 16 or not np.all(counts == 8):
        raise ValueError(f"{problem}/{seed}: expected 16 designs with 8 responses each")
    return designs, x, counts, means, sse


def predict_cross():
    """Each heteroscedastic 16×8 start predicts the other geometry's designs."""
    saved = {"source": "six 20261003 heteroscedastic shared prefixes",
             "new_simulator_calls": 0,
             "split": "disjoint 16-design starts exchanged within each problem",
             "opened_development_states": True, "directed_comparisons": {}}
    for problem in PROBLEMS:
        domain = TanBenchmark(problem).domain
        for train_seed, test_seed in ((SEEDS[0], SEEDS[1]), (SEEDS[1], SEEDS[0])):
            designs, x_train, counts, means, sse = _shared_prefix(problem, train_seed)
            # Only the opposite state's fixed design schedule enters prediction.
            schedule = _read(SIX_STATES / f"{problem}_{test_seed}"
                             / "shared/initial_designs.json")["designs"]
            query_designs = list(dict.fromkeys(domain.validate_design(d) for d in schedule))
            if len(query_designs) != 16 or set(query_designs) & set(designs):
                raise ValueError(f"{problem}: directed cross-state test is not disjoint 16 by 16")
            x_query = np.asarray([domain.normalize(point) for point in query_designs])
            distances = cdist(x_query, x_train).min(axis=1)
            saved["directed_comparisons"][f"{problem}_{train_seed}_to_{test_seed}"] = {
                "problem": problem, "training_seed": train_seed,
                "test_seed": test_seed, "training_calls": 128,
                "training_designs": [list(point) for point in designs],
                "query_designs": [list(point) for point in query_designs],
                "nearest_normalized_distance": distances.tolist(),
                "training_tail_sum_min": float(x_train[:, 1:].sum(axis=1).min()),
                "query_tail_sum_min": float(x_query[:, 1:].sum(axis=1).min()),
                "models": _fit_summary_pair(x_train, counts, means, sse, x_query),
            }
    _write_new(OUTPUT / "cross_predictions.json", saved)
    return {key: {kernel: cell["models"][kernel]["converged"] for kernel in KERNELS}
            for key, cell in saved["directed_comparisons"].items()}


def _test_response_panel(problem, seed, designs):
    domain = TanBenchmark(problem).domain
    path = SIX_STATES / f"{problem}_{seed}" / "shared/responses.jsonl"
    grouped = {tuple(point): [] for point in designs}
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        point = domain.validate_design(row["design"])
        if point not in grouped:
            raise ValueError("test response design differs from saved query coordinates")
        grouped[point].append(row["response"])
    if any(len(values) != 8 for values in grouped.values()):
        raise ValueError("each test design needs eight held-out complete responses")
    return np.asarray([grouped[tuple(point)] for point in designs], dtype=float)


def _cross_scores(model, raw, truth_mean):
    if not model["converged"]:
        return {"status": "fit_failed"}
    mean = np.asarray(model["mean"])
    latent = np.asarray(model["latent_variance"])
    noise = np.asarray(model["noise_variance"])
    y = raw[:, :, :2]
    sample_mean = y.mean(axis=1)
    sample_var = y.var(axis=1, ddof=1)
    predictive_var = latent + noise
    error = mean - sample_mean
    truth_error = mean - truth_mean
    delta = y - mean[:, None, :]
    nlpd = .5*(np.log(2*np.pi*predictive_var[:, None, :])
               + delta**2/predictive_var[:, None, :])
    covered = np.abs(error) <= Z95*np.sqrt(latent + sample_var/y.shape[1])
    latent_truth_covered = np.abs(mean-truth_mean) <= Z95*np.sqrt(latent)
    return {"status": "scored", "distinct_test_designs": len(y),
            "test_responses": int(np.prod(y.shape[:2])),
            "per_design": [{
                "query_index": i,
                "analytic_mean_absolute_error": np.abs(truth_error[i]).tolist(),
                "holdout_sample_mean_absolute_error": np.abs(error[i]).tolist(),
                "raw_response_nlpd": nlpd[i].mean(axis=0).tolist(),
                "analytic_latent_mean_95_coverage": latent_truth_covered[i].tolist(),
            } for i in range(len(y))],
            "objectives": [{
                "holdout_sample_mean_rmse": float(np.sqrt(np.mean(error[:, j]**2))),
                "holdout_sample_mean_mae": float(np.abs(error[:, j]).mean()),
                "holdout_sample_mean_bias": float(error[:, j].mean()),
                "analytic_mean_rmse": float(np.sqrt(np.mean(truth_error[:, j]**2))),
                "analytic_mean_mae": float(np.abs(truth_error[:, j]).mean()),
                "analytic_mean_bias": float(truth_error[:, j].mean()),
                "raw_response_nlpd": float(nlpd[:, :, j].mean()),
                "holdout_sample_mean_95_approx_coverage": float(covered[:, j].mean()),
                "analytic_latent_mean_95_coverage":
                    float(latent_truth_covered[:, j].mean()),
                "raw_response_95_coverage": float((np.abs(delta[:, :, j]) <=
                    Z95*np.sqrt(predictive_var[:, j, None])).mean()),
            } for j in range(2)]}


def evaluate_cross():
    from .tan_stress_benchmarks import TanStressBenchmark

    saved = _read(OUTPUT / "cross_predictions.json")
    report = {"source": "cross_predictions.json", "new_simulator_calls": 0,
              "opened_development_states": True,
              "note": "test responses were not available to the opposite-geometry fit",
              "directed_comparisons": {}}
    for key, row in saved["directed_comparisons"].items():
        raw = _test_response_panel(row["problem"], row["test_seed"],
                                   row["query_designs"])
        benchmark = TanStressBenchmark(row["problem"], "heteroscedastic_gaussian")
        truth_mean = np.asarray([benchmark.mean_response(point)[:2]
                                 for point in row["query_designs"]])
        report["directed_comparisons"][key] = {
            "geometry": {field: row[field] for field in
                         ("nearest_normalized_distance", "training_tail_sum_min",
                          "query_tail_sum_min")},
            "models": {kernel: _cross_scores(row["models"][kernel], raw, truth_mean)
                       for kernel in KERNELS},
        }
    _write_new(OUTPUT / "cross_scores.json", report)
    return {key: {kernel: cell["models"][kernel]["status"] for kernel in KERNELS}
            for key, cell in report["directed_comparisons"].items()}


def _open_state(problem, seed):
    arm = SIX_STATES / f"{problem}_{seed}"
    protocol = _read(arm / "shared/protocol.json")
    screening = _read(arm / "screening.json")
    decision = _read(arm / "P1_B/decision_129.json")
    rows = [json.loads(line) for line in
            (arm / "shared/responses.jsonl").read_text(encoding="utf-8").splitlines()]
    if (len(rows) != 128 or protocol["response_stream"] != 20261003
            or decision["calls_before"] != 128 or decision["policy"] != "P1_B"):
        raise ValueError(f"{problem}/{seed}: expected saved 20261003 call-129 state")
    domain = TanBenchmark(problem).domain
    stats, _ = _history(rows, domain)
    designs, x_train, counts, means, sse, _ = _arrays(stats, domain)
    if len(designs) != 16 or not np.all(counts == 8):
        raise ValueError(f"{problem}/{seed}: expected 16 designs with 8 responses each")
    axis = tuple((value,) + (0,)*(domain.dimension-1) for value in domain.levels[0])
    pool = tuple(domain.validate_design(point) for point in decision["candidate_pool"])
    panel = tuple(dict.fromkeys((*axis, *pool)))
    index = {point: k for k, point in enumerate(panel)}
    return (designs, x_train, counts, means, sse, panel,
            np.asarray([domain.normalize(point) for point in panel]),
            {"first_axis": list(range(len(axis))),
             "saved_P1_B_pool": [index[point] for point in pool]},
            screening["reference"])


def predict_open():
    saved = {"source": "six 20261003 shared prefixes and saved P1_B pools",
             "new_simulator_calls": 0, "opened_development_states": True,
             "states": {}}
    for problem in PROBLEMS:
        for seed in SEEDS:
            (designs, x_train, counts, means, sse, panel, x_query,
             slices, reference) = _open_state(problem, seed)
            models = _fit_summary_pair(x_train, counts, means, sse, x_query)
            saved["states"][f"{problem}_{seed}"] = {
                "problem": problem, "seed": seed, "reference": reference,
                "training_designs": [list(point) for point in designs],
                "training_replicates": 128,
                "panel": [list(point) for point in panel], "slices": slices,
                "models": models,
            }
    _write_new(OUTPUT / "open_predictions.json", saved)
    return {state: {kernel: row["models"][kernel]["converged"]
                    for kernel in KERNELS} for state, row in saved["states"].items()}


def _open_scores(saved, truth_mean, safe):
    reference = np.asarray(saved["reference"])
    inside = np.all(truth_mean < reference, axis=1)
    scores = {}
    for kernel, model in saved["models"].items():
        if not model["converged"]:
            scores[kernel] = {"status": "fit_failed"}
            continue
        predicted = np.asarray(model["mean"])
        predicted_inside = np.all(predicted < reference, axis=1)
        slices = {}
        for label, indices in saved["slices"].items():
            ix = np.asarray(indices)
            relevant = safe[ix] & inside[ix]
            error = predicted[ix] - truth_mean[ix]
            slices[label] = {
                "designs": len(ix), "true_safe_inside_reference": int(relevant.sum()),
                "predicted_inside_reference": int(predicted_inside[ix].sum()),
                "missed_true_safe_inside_reference": int(np.sum(relevant & ~predicted_inside[ix])),
                "false_predicted_inside_reference": int(np.sum(predicted_inside[ix] & ~inside[ix])),
                "objective_mae": np.abs(error).mean(axis=0).tolist(),
                "objective_bias": error.mean(axis=0).tolist(),
                "f2_mae_true_safe_inside_reference": float(np.abs(error[relevant, 1]).mean())
                    if relevant.any() else None,
            }
        scores[kernel] = {"status": "scored", "slices": slices}
    return scores


def evaluate_open():
    # Analytic labels enter only this phase, after open_predictions.json exists.
    from .tan_stress_benchmarks import TanStressBenchmark

    saved = _read(OUTPUT / "open_predictions.json")
    report = {"source": "open_predictions.json", "new_simulator_calls": 0,
              "opened_development_states": True, "states": {}}
    for state, row in saved["states"].items():
        benchmark = TanStressBenchmark(row["problem"], "heteroscedastic_gaussian")
        panel = [tuple(point) for point in row["panel"]]
        truth_mean = np.asarray([benchmark.mean_response(point)[:2] for point in panel])
        safe = np.asarray([benchmark.violation_probability(point) <= .05 for point in panel])
        report["states"][state] = _open_scores(row, truth_mean, safe)
    _write_new(OUTPUT / "open_scores.json", report)
    return {state: {kernel: row[kernel]["status"] for kernel in KERNELS}
            for state, row in report["states"].items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("predict-cv", "evaluate-cv",
                                          "predict-cross", "evaluate-cross",
                                          "predict-open", "evaluate-open"))
    args = parser.parse_args()
    action = {"predict-cv": predict_cv, "evaluate-cv": evaluate_cv,
              "predict-cross": predict_cross, "evaluate-cross": evaluate_cross,
              "predict-open": predict_open, "evaluate-open": evaluate_open}[args.phase]
    print(json.dumps(action(), ensure_ascii=False))


if __name__ == "__main__":
    main()
