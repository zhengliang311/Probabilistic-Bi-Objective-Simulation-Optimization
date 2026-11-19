"""One fixed residual-kernel G1 candidate on saved v4.17 shared prefixes.

``predict`` uses raw G alone for design-level leave-one-design-out scoring and
freezes both model predictions before ``score`` reads analytic benchmark truth.
No simulator or action policy is called. No optimizer retries are made.
"""

import argparse
from collections import Counter
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.special import ndtr, ndtri

from .continuous_constraint_risk import fit_constraint_risk
from .tan_benchmarks import TanBenchmark
from .tan_stress_benchmarks import TanStressBenchmark


ROOT = Path(__file__).resolve().parents[1] / "outputs/tan_v417_prospective_20261101"
BLOCKS = tuple((problem, seed) for problem in ("RZDT1", "RZDT2", "RZDT5")
               for seed in (2026100417, 2026100418))
Z95 = float(ndtri(.95))
MODELS = {"G1": False, "G1_residual": True}


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _write_new(path, result):
    if path.exists():
        raise FileExistsError(path)
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")


def _summary(prediction):
    mean = np.asarray(prediction["mean"])
    latent = np.asarray(prediction["latent_variance"])
    noise = np.asarray(prediction["noise_variance"])
    sd = np.sqrt(noise)
    return {"p_hat": ndtr(mean / np.sqrt(noise + latent)),
            "Q": np.where(latent > 0,
                          ndtr((-Z95 * sd - mean) / np.sqrt(np.maximum(latent, 1e-300))),
                          (mean <= -Z95 * sd).astype(float)),
            "mean_q95": mean + Z95 * sd}


def _fit(rows, domain, residual):
    designs = [domain.validate_design(row["design"]) for row in rows]
    x = np.asarray([domain.normalize(point) for point in designs])
    g = np.asarray([row["response"][2] for row in rows])
    start = perf_counter()
    fit = fit_constraint_risk(x, designs, g, residual=residual,
                              heteroscedastic=True)
    return fit, perf_counter() - start


def _lodo(rows, domain):
    designs = sorted(set(tuple(row["design"]) for row in rows))
    folds = []
    for held in designs:
        train = [row for row in rows if tuple(row["design"]) != held]
        observed = np.asarray([row["response"][2] for row in rows
                               if tuple(row["design"]) == held])
        fold = {"held_design": list(held), "held_responses": len(observed),
                "models": {}}
        for name, residual in MODELS.items():
            start = perf_counter()
            try:
                fit, seconds = _fit(train, domain, residual)
                p = fit.predict(np.asarray([domain.normalize(held)]))
                mean = float(p["mean"][0])
                variance = float(p["noise_variance"][0] + p["latent_variance"][0])
                q95 = mean + Z95 * np.sqrt(variance)
                nll = .5 * (np.log(2 * np.pi * variance)
                            + (observed - mean) ** 2 / variance)
                delta = observed - q95
                pinball = np.maximum(.95 * delta, -.05 * delta)
                fold["models"][name] = {
                    "converged": bool(fit.diagnostics["converged"]),
                    "seconds": seconds, "raw_G_nll": float(nll.mean()),
                    "predictive_q95_pinball": float(pinball.mean())}
            except Exception as exc:
                fold["models"][name] = {"converged": False,
                                        "seconds": perf_counter() - start,
                                        "error": f"{type(exc).__name__}: {exc}"}
        folds.append(fold)
    return folds


def predict(root=ROOT):
    root = Path(root)
    if (_read(root / "completion.json")["actual_physical_calls"] != 1152
            or not (root / "analysis.json").is_file()):
        raise ValueError("v4.17 records are incomplete")
    blocks = []
    for problem, seed in BLOCKS:
        folder = root / f"{problem}_{seed}"
        geometry = _read(folder / "geometry.json")
        saved = _read(folder / "shared/shadow_128.json")
        rows = [json.loads(line) for line in
                (folder / "shared/responses.jsonl").read_text(
                    encoding="utf-8").splitlines()]
        domain = TanBenchmark(problem).domain
        axis = [(first,) + (0,) * 4 for first in domain.levels[0]]
        designs = axis + [tuple(point) for point in geometry["panel"]]
        if (len(rows) != 128 or
                Counter(tuple(row["design"]) for row in rows) !=
                {tuple(point): 8 for point in geometry["initial_designs"]} or
                [row["call"] for row in rows] != list(range(1, 129)) or
                [tuple(point["design"]) for point in saved["points"]] != designs):
            raise ValueError(f"{folder}: shared raw G/panel mismatch")
        folds = _lodo(rows, domain)
        x = np.asarray([domain.normalize(point) for point in designs])
        full = {}
        for name, residual in MODELS.items():
            try:
                fit, seconds = _fit(rows, domain, residual)
                summary = _summary(fit.predict(x))
                full[name] = {"converged": bool(fit.diagnostics["converged"]),
                              "seconds": seconds,
                              "predictions": [{key: float(values[i]) for key, values in summary.items()}
                                              for i in range(len(designs))]}
            except Exception as exc:
                full[name] = {"converged": False,
                              "error": f"{type(exc).__name__}: {exc}"}
        if "predictions" in full["G1"]:
            discrepancy = max(abs(a[key] - b["G1"][key])
                              for a, b in zip(full["G1"]["predictions"], saved["points"])
                              for key in ("p_hat", "Q", "mean_q95"))
            if discrepancy > 1e-8:
                raise ValueError(f"{folder}: G1 reconstruction differs from frozen shadow")
        blocks.append({"problem": problem, "geometry_seed": seed,
                       "lodo": folds, "full_fits": full})
    result = {"new_simulator_calls": 0,
              "lodo_score": "held-out raw-G Gaussian predictive NLL and 95% pinball loss; 8 responses per held design",
              "models": {"G1": "feature-only heteroscedastic",
                         "G1_residual": "feature plus isotropic residual, heteroscedastic"},
              "blocks": blocks}
    target = root / "g1_residual_shared128_predictions.json"
    _write_new(target, result)
    return target


def _score(points, model, benchmark):
    p = np.asarray([point[model]["p_hat"] for point in points])
    q = np.asarray([point[model]["Q"] for point in points])
    q95 = np.asarray([point[model]["mean_q95"] for point in points])
    truth_p = np.asarray([benchmark.violation_probability(point["design"])
                          for point in points])
    truth_q95 = np.asarray([benchmark.mean_response(point["design"])[2]
                            + Z95 * benchmark.noise_scale(point["design"])
                            for point in points])
    feasible, severe = truth_p <= .05, truth_p > .10
    result = {"designs": len(points), "true_feasible": int(feasible.sum()),
              "probability_mae": float(np.mean(abs(p - truth_p))),
              "conditional_q95_mae": float(np.mean(abs(q95 - truth_q95)))}
    for key, selected in (("p_hat_at_most_005", p <= .05),
                          ("Q_at_least_095", q >= .95)):
        result[key] = {"true_feasible_covered": int((selected & feasible).sum()),
                       "false_accepted": int((selected & ~feasible).sum()),
                       "severe_false_accepted": int((selected & severe).sum())}
    return result


def score(root=ROOT):
    root = Path(root)
    frozen = _read(root / "g1_residual_shared128_predictions.json")
    scored = []
    for block in frozen["blocks"]:
        problem, seed = block["problem"], block["geometry_seed"]
        saved = _read(root / f"{problem}_{seed}/shared/shadow_128.json")
        full = block["full_fits"]
        if any("predictions" not in full[name] for name in MODELS):
            scored.append({"problem": problem, "geometry_seed": seed,
                           "panels": None, "reason": "full model fit failed"})
            continue
        points = []
        for i, point in enumerate(saved["points"]):
            points.append({"design": point["design"], "visited": point["visited"],
                           **{name: full[name]["predictions"][i] for name in MODELS}})
        benchmark = TanStressBenchmark(problem, "heteroscedastic_gaussian")
        axis_len = len(benchmark.domain.levels[0])
        panels = {}
        for name, candidates in (("axis_unvisited", points[:axis_len]),
                                 ("panel_unvisited", points[axis_len:])):
            subset = [point for point in candidates if not point["visited"]]
            panels[name] = {model: _score(subset, model, benchmark)
                            for model in MODELS}
        scored.append({"problem": problem, "geometry_seed": seed,
                       "panels": panels})
    target = root / "g1_residual_shared128_scores.json"
    _write_new(target, {"new_simulator_calls": 0,
                        "source_predictions": str(root / "g1_residual_shared128_predictions.json"),
                        "blocks": scored})
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("predict", "score"))
    args = parser.parse_args()
    print(predict() if args.phase == "predict" else score())


if __name__ == "__main__":
    main()
