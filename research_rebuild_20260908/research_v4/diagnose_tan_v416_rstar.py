"""Post-response, zero-simulation decomposition of v4.16 R* axis failures."""

import json
from pathlib import Path

import numpy as np
from scipy.special import ndtri

from .diagnose_tan_shrunk_hetero_saved_prefix import (
    _continuous_summary, _rstar_summary)
from .run_tan_v416_prospective import PROBLEM_CODES
from .shrunk_hetero_constraint import fit_shrunk_hetero_constraint
from .tan_stress_benchmarks import TanStressBenchmark
from .tan_v416_risk_shadow import fit_shadow_state


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "outputs/tan_v416_prospective_20261009"
Z95 = float(ndtri(.95))


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _rows(block, arm):
    shared = [json.loads(line) for line in (block / "shared/responses.jsonl")
              .read_text(encoding="utf-8").splitlines()]
    extension = [_read(block / arm / f"response_{call}.json")
                 for call in range(129, 161)]
    return [{key: row[key] for key in ("call", "design", "response")}
            for row in shared + extension]


def _axis_cases(points, benchmark):
    candidates = []
    for point in points:
        if point["visited"]:
            continue
        design = point["design"]
        true_p = benchmark.violation_probability(design)
        candidates.append((point, true_p))
    severe = [(point, p) for point, p in candidates
              if point["Rstar"]["Q"] >= .95 and p > .10]
    misses = [(point, p) for point, p in candidates if p <= .05
              and point["Rstar"]["Q"] < .95 and point["G0"]["Q"] >= .95]
    # Fixed, transparent choice of representative examples, not a new model fit.
    chosen = {}
    if severe:
        chosen["severe_false_accept"] = max(
            severe, key=lambda pair: (pair[1], -pair[0]["design"][0]))[0]
    if misses:
        chosen["missed_feasible"] = max(
            misses, key=lambda pair: (pair[0]["G0"]["Q"]
                                       - pair[0]["Rstar"]["Q"],
                                       -pair[0]["design"][0]))[0]
    return chosen, {"unvisited": len(candidates),
                    "severe_false_accept": len(severe),
                    "missed_feasible_where_G0_accepts": len(misses)}


def diagnose():
    output = {"new_physical_calls": 0, "blocks": []}
    for problem in ("RZDT1", "RZDT2", "RZDT5"):
        benchmark = TanStressBenchmark(problem, "heteroscedastic_gaussian")
        domain = benchmark.domain
        for seed in (2026100415, 2026100416):
            block = DATA / f"{problem}_{seed}"
            initial_ess = _read(block / "shared/shadow_128.json")[
                "rstar_diagnostics"]["importance_ess"]
            record = {"problem": problem, "geometry_seed": seed,
                      "initial_ess": initial_ess, "arms": {}}
            for arm in ("sequential", "fixed8"):
                folder = block / arm
                endpoint = _read(folder / "shadow_terminal_160.json")
                chosen, counts = _axis_cases(
                    endpoint["points"][:len(domain.levels[0])], benchmark)
                starts = range(129, 161) if arm == "sequential" else range(129, 161, 8)
                ess = [_read(folder / f"shadow_{call}.json")[
                    "rstar_diagnostics"]["importance_ess"] for call in starts]
                ess.append(endpoint["rstar_diagnostics"]["importance_ess"])
                arm_result = {"ess_min": min(ess), "ess_max": max(ess),
                              "ess_endpoint": ess[-1], "axis_counts": counts,
                              "examples": {}}
                if chosen:
                    state = fit_shadow_state(
                        _rows(block, arm), domain,
                        problem_code=PROBLEM_CODES[problem],
                        geometry_seed=seed,
                        arm_code=1 if arm == "sequential" else 2)
                    for case, saved in chosen.items():
                        design = saved["design"]
                        x = np.asarray([domain.normalize(design)])
                        pred_r = _rstar_summary(state.rstar, x)
                        pred_g = _continuous_summary(state.g0, x)
                        true_mu = float(benchmark.mean_response(design)[2])
                        true_sd = float(benchmark.noise_scale(design))
                        true_q95 = true_mu + Z95 * true_sd
                        examples = {}
                        for label, pred in (("Rstar", pred_r), ("G0", pred_g)):
                            mu, sd = float(pred["mean_g"][0]), float(pred["mean_noise_sd"][0])
                            q95 = float(pred["mean_q95"][0])
                            if abs(q95 - saved[label]["mean_q95"]) > 1e-8:
                                raise ValueError("reconstructed endpoint differs from saved prediction")
                            examples[label] = {
                                "p_hat": float(pred["p_hat"][0]),
                                "Q": float(pred["Q"][0]),
                                "mean_g": mu, "mean_noise_sd": sd,
                                "mean_q95": q95,
                                "mean_error_contribution": mu - true_mu,
                                "scale_error_contribution": Z95 * (sd - true_sd),
                                "q95_error": q95 - true_q95}
                        arm_result["examples"][case] = {
                            "design": design,
                            "true_p": float(benchmark.violation_probability(design)),
                            "true_mean_g": true_mu, "true_noise_sd": true_sd,
                            "true_q95": true_q95, "models": examples}
                record["arms"][arm] = arm_result
            output["blocks"].append(record)
    return output


def targeted_full_refits(result, n_particles=2048):
    """Check whether re-proposing scale particles repairs three observed failures."""
    targets = {("RZDT1", 2026100415, "fixed8", "missed_feasible"),
               ("RZDT1", 2026100416, "sequential", "severe_false_accept"),
               ("RZDT2", 2026100415, "fixed8", "severe_false_accept")}
    refits = []
    for block_result in result["blocks"]:
        problem, seed = block_result["problem"], block_result["geometry_seed"]
        benchmark = TanStressBenchmark(problem, "heteroscedastic_gaussian")
        domain = benchmark.domain
        block = DATA / f"{problem}_{seed}"
        for arm, arm_result in block_result["arms"].items():
            case_names = [case for case in arm_result["examples"]
                          if (problem, seed, arm, case) in targets]
            if not case_names:
                continue
            rows = _rows(block, arm)
            x = np.asarray([domain.normalize(row["design"]) for row in rows])
            raw_g = np.asarray([row["response"][2] for row in rows])
            rng = np.random.default_rng(np.random.SeedSequence(
                [20261011, PROBLEM_CODES[problem], seed, 99]))
            refit = fit_shrunk_hetero_constraint(
                x, raw_g, rng=rng, initial_count=128, n_particles=n_particles)
            axis = _read(block / arm / "shadow_terminal_160.json")[
                "points"][:len(domain.levels[0])]
            unvisited = [point for point in axis if not point["visited"]]
            axis_x = np.asarray([domain.normalize(point["design"])
                                 for point in unvisited])
            q = refit.summarize(axis_x)["posterior_feasibility_probability"]
            p = np.asarray([benchmark.violation_probability(point["design"])
                            for point in unvisited])
            cases = {}
            for case in case_names:
                saved = arm_result["examples"][case]
                pred = _rstar_summary(refit, np.asarray(
                    [domain.normalize(saved["design"])]))
                cases[case] = {field: float(pred[field][0]) for field in
                               ("p_hat", "Q", "mean_q95", "mean_g", "mean_noise_sd")}
            refits.append({"problem": problem, "geometry_seed": seed, "arm": arm,
                           "particles": n_particles,
                           "importance_ess": refit.effective_sample_size,
                           "axis_unvisited_severe_false_accept": int(
                               np.sum((q >= .95) & (p > .10))),
                           "axis_unvisited_true_feasible_covered": int(
                               np.sum((q >= .95) & (p <= .05))),
                           "examples": cases})
    return refits


if __name__ == "__main__":
    result = diagnose()
    result["targeted_full_refits"] = targeted_full_refits(result)
    path = DATA / "rstar_axis_failure_diagnostic.json"
    path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(path)
