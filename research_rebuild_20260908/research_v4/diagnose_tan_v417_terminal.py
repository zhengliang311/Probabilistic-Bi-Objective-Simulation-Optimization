"""Zero-response terminal recommendation diagnostic on frozen v4.17 traces.

Run ``recommend`` before ``score``. Recommendation uses only the saved 160
responses per sequential arm and its G0/objective working models; score then
opens analytic benchmark truth. No terminal validation responses are taken.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.special import ndtr

from .adaptive_b_g0_step import _StandardizedG0Risk, _history, _prefix_stats
from .analyze_tan_v417_prospective import _preflight
from .conditional_knowledge_gradient import _draw_paths
from .continuous_constraint_risk import fit_constraint_risk
from .fixed_search import _arrays, _json
from .objective_models import fit_objective, update_objective
from .tan_benchmarks import TanBenchmark
from .terminal import greedy_terminal_selection_active, hypervolume_2d


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "outputs/tan_v417_prospective_20261101"
OUTPUT = ROOT / "outputs/tan_v417_terminal_diagnostic_20260929"
PROBLEM_CODES = {"RZDT1": 1, "RZDT2": 2, "RZDT5": 5}
TERMINAL_STREAM = 20261105
PATHS = 2048
MAX_SELECTED = 8
N_VALIDATION = 512


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _save_new(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2, default=_json)
        handle.write("\n")


def _recommend_block(block):
    problem, seed = block["problem"], block["geometry_seed"]
    reference = block["protocol"]["reference"]
    domain = TanBenchmark(problem).domain
    initial = block["initial"]
    responses = [row for action in block["arms"]["sequential"]["actions"]
                 for row in action["responses"]]
    rows = initial + [{key: row[key] for key in ("call", "design", "response")}
                      for row in responses]
    stats, observations = _history(rows, domain)
    designs, x, counts, means, sse, _ = _arrays(stats, domain)
    anchor = _prefix_stats(observations, 128)
    _, ax, an, am, ase, _ = _arrays(anchor, domain)
    objectives = [update_objective(
        fit_objective(ax, an, am[:, j], ase[:, j], residual=True, ard=False),
        x, counts, means[:, j], sse[:, j], refit=False)
        for j in range(2)]
    raw_designs = [observation.design for observation in observations]
    raw_x = np.asarray([domain.normalize(point) for point in raw_designs])
    raw_g = np.asarray([observation.constraint for observation in observations])
    g0 = fit_constraint_risk(raw_x, raw_designs, raw_g,
                             residual=False, heteroscedastic=False)
    if not all(model.diagnostics["converged"] for model in (*objectives, g0)):
        raise RuntimeError(f"{problem}/{seed}: a 160-response working model did not converge")
    risk = _StandardizedG0Risk(g0).predict(x, covariance=True)
    obj = [model.predict(x) for model in objectives]
    rng = np.random.default_rng(np.random.SeedSequence(
        [TERMINAL_STREAM, PROBLEM_CODES[problem], seed, 1, 160]))
    obj_paths = np.stack([_draw_paths(pred["mean"], pred["covariance"], rng, PATHS)
                          for pred in obj], axis=2)
    risk_paths = ndtr(_draw_paths(risk["latent_mean"], risk["covariance"],
                                  rng, PATHS))
    selected = greedy_terminal_selection_active(
        obj_paths, risk_paths, reference, max_selected=MAX_SELECTED,
        n_validation=N_VALIDATION, alpha=.05, delta=.05)
    return {"problem": problem, "geometry_seed": seed,
            "reference": reference,
            "training_responses": 160, "visited_designs": [list(point) for point in designs],
            "recommended_indices": selected.indices.tolist(),
            "recommended_designs": [list(designs[i]) for i in selected.indices],
            "predicted_utility_trajectory": selected.utility_trajectory.tolist(),
            "validation_cutoff_used_in_working_rule": selected.cutoff,
            "selection_paths": PATHS, "terminal_stream": TERMINAL_STREAM,
            "max_selected": MAX_SELECTED, "nominal_validation_replications": N_VALIDATION,
            "new_physical_calls": 0}


def recommend():
    if (OUTPUT / "recommendations.json").exists():
        return OUTPUT / "recommendations.json"
    blocks = _preflight(SOURCE)
    record = {"source": str(SOURCE), "purpose": "development-only visited-set terminal diagnostic",
              "new_physical_calls": 0, "blocks": [_recommend_block(block) for block in blocks]}
    path = OUTPUT / "recommendations.json"
    _save_new(path, record)
    return path


def _true_hv(designs, benchmark, reference):
    points = [benchmark.mean_response(point)[:2] for point in designs
              if benchmark.violation_probability(point) <= .05]
    return hypervolume_2d(points, reference)


def _oracle_best_8(designs, benchmark, reference):
    """Exact cardinality-eight 2D HV via a Pareto-chain dynamic program."""
    values = sorted((benchmark.mean_response(point)[:2], tuple(point))
                    for point in designs
                    if benchmark.violation_probability(point) <= .05
                    and all(a < b for a, b in zip(benchmark.mean_response(point)[:2],
                                                  reference)))
    front, best_y = [], float("inf")
    for (x, y), point in values:
        if y < best_y:
            front.append((float(x), float(y), point))
            best_y = y
    n = len(front)
    if not n:
        return 0., []
    dp = np.full((MAX_SELECTED + 1, n), -np.inf)
    suffix = [[[] for _ in range(n)] for _ in range(MAX_SELECTED + 1)]
    for j, (x, y, point) in enumerate(front):
        dp[1, j] = (reference[0] - x) * (reference[1] - y)
        suffix[1][j] = [point]
    for k in range(2, min(MAX_SELECTED, n) + 1):
        for j, (x, y, point) in enumerate(front):
            for i in range(j + 1, n):
                candidate = dp[k - 1, i] + (front[i][0] - x) * (reference[1] - y)
                if candidate > dp[k, j]:
                    dp[k, j] = candidate
                    suffix[k][j] = [point, *suffix[k - 1][i]]
    k, j = np.unravel_index(np.argmax(dp), dp.shape)
    return float(dp[k, j]), [list(point) for point in suffix[k][j]]


def score():
    saved = _read(OUTPUT / "recommendations.json")
    results = []
    # Analytic truth is first queried here, after recommendations.json exists.
    from .tan_stress_benchmarks import TanStressBenchmark

    for row in saved["blocks"]:
        benchmark = TanStressBenchmark(row["problem"], "heteroscedastic_gaussian")
        reference = row["reference"]
        front_hv = _true_hv(benchmark.reference_designs(), benchmark, reference)
        recommended_hv = _true_hv(row["recommended_designs"], benchmark, reference)
        visited_hv = _true_hv(row["visited_designs"], benchmark, reference)
        oracle_hv, oracle_designs = _oracle_best_8(row["visited_designs"],
                                                    benchmark, reference)
        results.append({"problem": row["problem"], "geometry_seed": row["geometry_seed"],
                        "recommended_count": len(row["recommended_designs"]),
                        "recommended_designs": row["recommended_designs"],
                        "recommended_true_feasible_count": sum(
                            benchmark.violation_probability(point) <= .05
                            for point in row["recommended_designs"]),
                        "recommended_hv_ratio": recommended_hv/front_hv,
                        "oracle_best_8_visited_hv_ratio": oracle_hv/front_hv,
                        "total_visited_hv_ratio": visited_hv/front_hv,
                        "oracle_best_8_designs": oracle_designs})
    result = {"source_recommendations": str(OUTPUT / "recommendations.json"),
              "new_physical_calls": 0, "independent_terminal_validation_calls": 0,
              "blocks": results}
    path = OUTPUT / "scores.json"
    _save_new(path, result)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("recommend", "score"))
    phase = parser.parse_args().phase
    print(recommend() if phase == "recommend" else score())
