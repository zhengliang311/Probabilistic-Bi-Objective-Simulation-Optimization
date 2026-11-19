"""Development-only G1 and G0-location/G1-scale shadow check on v4.16 shared-128 panels.

`predict` writes model outputs without analytic labels. `score` subsequently
reads that file and uses benchmark truth; neither stage calls the simulator.
The hybrid is a plug-in composition of two fits to the same raw G data, not a
joint posterior and not an additional likelihood update.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.special import ndtr, ndtri

from .continuous_constraint_risk import fit_constraint_risk
from .run_tan_v416_prospective import BLOCKS
from .tan_stress_benchmarks import TanStressBenchmark


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "outputs/tan_v416_prospective_20261009"
OUTPUT = ROOT / "outputs/tan_v417_g1_hybrid_shared128_20260929"
Z95 = float(ndtri(.95))


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _summary(mean, latent_variance, noise_variance):
    mean = np.asarray(mean, dtype=float)
    latent = np.maximum(np.asarray(latent_variance, dtype=float), 0.)
    noise = np.asarray(noise_variance, dtype=float)
    if np.any(noise <= 0.) or not np.isfinite(noise).all():
        raise ValueError("fitted G noise variances must be finite and positive")
    sd = np.sqrt(noise)
    threshold = -Z95 * sd
    q = np.where(latent > 0., ndtr((threshold - mean)
                                  / np.sqrt(np.maximum(latent, 1e-300))),
                 (mean <= threshold).astype(float))
    return {"p_hat": ndtr(mean / np.sqrt(latent + noise)),
            "Q": q, "mean_q95": mean + Z95 * sd}


def _prediction_block(problem, seed):
    block = SOURCE / f"{problem}_{seed}"
    benchmark = TanStressBenchmark(problem, "heteroscedastic_gaussian")
    domain = benchmark.domain
    geometry = _read(block / "geometry.json")
    saved = _read(block / "shared/shadow_128.json")
    rows = [json.loads(line) for line in (block / "shared/responses.jsonl")
            .read_text(encoding="utf-8").splitlines()]
    axis = [(first,) + (0,)*4 for first in domain.levels[0]]
    panel = [domain.validate_design(point) for point in geometry["panel"]]
    points = axis + panel
    if (len(rows) != 128 or len(panel) != 256 or len(set(points)) != len(points)
            or [row["call"] for row in rows] != list(range(1, 129))
            or [tuple(row["design"]) for row in rows] !=
            [tuple(point) for point in geometry["schedule"]]
            or [tuple(point["design"]) for point in saved["points"]] != points
            or saved["training_responses"] != 128):
        raise ValueError(f"shared-128 prefix or fixed panel mismatch: {block}")
    response_designs = [domain.validate_design(row["design"]) for row in rows]
    train_x = np.asarray([domain.normalize(point) for point in response_designs])
    raw_g = np.asarray([row["response"][2] for row in rows], dtype=float)
    panel_x = np.asarray([domain.normalize(point) for point in points])
    g0 = fit_constraint_risk(train_x, response_designs, raw_g,
                             residual=False, heteroscedastic=False)
    g1 = fit_constraint_risk(train_x, response_designs, raw_g,
                             residual=False, heteroscedastic=True)
    pred0, pred1 = g0.predict(panel_x), g1.predict(panel_x)
    summaries = {
        "G0": _summary(pred0["mean"], pred0["latent_variance"],
                       pred0["noise_variance"]),
        "G1": _summary(pred1["mean"], pred1["latent_variance"],
                       pred1["noise_variance"]),
        "hybrid_G0_location_G1_scale": _summary(
            pred0["mean"], pred0["latent_variance"], pred1["noise_variance"]),
    }
    # A disagreement would indicate the wrong response prefix, feature mapping,
    # or prediction formula, and invalidate the comparison before truth scoring.
    discrepancy = max(abs(float(summaries["G0"][field][i])
                          - float(saved["points"][i]["G0"][field]))
                      for field in ("p_hat", "Q", "mean_q95")
                      for i in range(len(points)))
    if discrepancy > 1e-8:
        raise ValueError(f"recomputed G0 differs from pre-response record: {discrepancy}")
    predictions = []
    for i, point in enumerate(points):
        predictions.append({
            "design": list(point), "panel": "axis" if i < len(axis) else "sample256",
            "visited": bool(saved["points"][i]["visited"]),
            **{name: {field: float(values[field][i]) for field in values}
               for name, values in summaries.items()},
            "Rstar": saved["points"][i]["Rstar"],
        })
    return {"problem": problem, "geometry_seed": seed,
            "training_responses": 128, "new_physical_calls": 0,
            "g0_saved_max_absolute_difference": discrepancy,
            "g1_fit": {key: g1.diagnostics[key] for key in
                       ("converged", "optimizer_message",
                        "projected_gradient_inf_norm", "fitted_noise_range")},
            "points": predictions}


def predict():
    result = {"purpose": "opened-state shadow development diagnostic",
              "source": str(SOURCE), "new_physical_calls": 0,
              "models": ["G0", "Rstar", "G1", "hybrid_G0_location_G1_scale"],
              "hybrid_interpretation": "G0 location posterior and G1 fitted noise variance; same raw G used once per fit; plug-in, not joint posterior",
              "blocks": [_prediction_block(problem, seed) for problem, seed in BLOCKS]}
    OUTPUT.mkdir(parents=True, exist_ok=True)
    target = OUTPUT / "predictions.json"
    if target.exists():
        if _read(target) != result:
            raise ValueError("existing prediction file differs; preserve the earlier result")
    else:
        target.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return target


def _score_points(points, benchmark):
    if not points:
        return {"designs": 0}
    p_true = np.asarray([benchmark.violation_probability(point["design"])
                         for point in points])
    q_true = np.asarray([benchmark.mean_response(point["design"])[2]
                         + Z95 * benchmark.noise_scale(point["design"])
                         for point in points])
    feasible = p_true <= .05
    severe = p_true > .10
    models = {}
    for label in ("G0", "Rstar", "G1", "hybrid_G0_location_G1_scale"):
        p = np.asarray([point[label]["p_hat"] for point in points])
        q = np.asarray([point[label]["mean_q95"] for point in points])
        Q = np.asarray([point[label]["Q"] for point in points])
        thresholds = {}
        for name, selected in (("p_hat_at_most_005", p <= .05),
                               ("posterior_Q_at_least_095", Q >= .95)):
            thresholds[name] = {
                "accepted": int(selected.sum()),
                "true_feasible_covered": int((selected & feasible).sum()),
                "false_accepted": int((selected & ~feasible).sum()),
                "severe_false_accepted": int((selected & severe).sum())}
        models[label] = {
            "physical_probability_mae": float(np.mean(np.abs(p-p_true))),
            "conditional_q95_mae": float(np.mean(np.abs(q-q_true))),
            "conditional_q95_bias": float(np.mean(q-q_true)),
            **thresholds}
    return {"designs": len(points), "true_feasible": int(feasible.sum()),
            "true_severely_unsafe": int(severe.sum()), "models": models}


def score():
    predictions = _read(OUTPUT / "predictions.json")
    blocks = []
    for block in predictions["blocks"]:
        benchmark = TanStressBenchmark(block["problem"], "heteroscedastic_gaussian")
        panels = {}
        for name in ("axis", "sample256"):
            for status, visited in (("unvisited", False), ("visited", True)):
                subset = [point for point in block["points"]
                          if point["panel"] == name and point["visited"] == visited]
                panels[f"{name}_{status}"] = _score_points(subset, benchmark)
        blocks.append({"problem": block["problem"],
                       "geometry_seed": block["geometry_seed"],
                       "g0_saved_max_absolute_difference":
                           block["g0_saved_max_absolute_difference"],
                       "g1_fit": block["g1_fit"], "panels": panels})
    result = {"source_predictions": str(OUTPUT / "predictions.json"),
              "new_physical_calls": 0, "blocks": blocks}
    target = OUTPUT / "scores.json"
    if target.exists():
        if _read(target) != result:
            raise ValueError("existing score file differs; preserve the earlier result")
    else:
        target.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=("predict", "score"))
    args = parser.parse_args()
    print(predict() if args.phase == "predict" else score())
