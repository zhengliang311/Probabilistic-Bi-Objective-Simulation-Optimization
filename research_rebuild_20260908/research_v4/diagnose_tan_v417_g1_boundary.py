"""Retrospective mean/scale diagnosis of terminal G0/G1 false acceptance.

Only saved v4.17 responses and shadow predictions are read. Analytic benchmark
moments enter after the complete response ledger has been checked; no simulator
or action policy is called. Counterfactual replacements hold latent variance
fixed and describe model error rather than an attainable oracle policy.
"""

import json
from pathlib import Path

import numpy as np
from scipy.special import ndtri

from .tan_stress_benchmarks import TanStressBenchmark
from .tan_v417_risk_shadow import fit_shadow_state, predict_shadow


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "outputs/tan_v417_prospective_20261101"
PROBLEMS = ("RZDT1", "RZDT2")
SEEDS = (2026100417, 2026100418)
ARMS = ("sequential", "fixed8")
Z95 = float(ndtri(.95))


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _frozen_records(root):
    completion = _read(root / "completion.json")
    if (completion["actual_physical_calls"] != 1152
            or completion["unresolved_attempts"] != 0
            or not (root / "analysis.json").is_file()):
        raise ValueError("v4.17 response and scoring records are incomplete")
    records = []
    for problem in PROBLEMS:
        for seed in SEEDS:
            folder = root / f"{problem}_{seed}"
            geometry = _read(folder / "geometry.json")
            shared = [json.loads(line) for line in
                      (folder / "shared/responses.jsonl").read_text(
                          encoding="utf-8").splitlines()]
            if len(shared) != 128 or any(row["call"] != i + 1
                                         for i, row in enumerate(shared)):
                raise ValueError(f"{folder}: shared prefix is incomplete")
            for arm in ARMS:
                continuation = [_read(folder / arm / f"response_{i}.json")
                                for i in range(129, 161)]
                rows = shared + continuation
                shadow = _read(folder / arm / "shadow_terminal_160.json")
                if (any(row["call"] != i + 1 for i, row in enumerate(rows))
                        or shadow["training_responses"] != 160
                        or shadow["phase"] != "checkpoint"
                        or shadow["arm"] != arm):
                    raise ValueError(f"{folder}/{arm}: terminal record is incomplete")
                records.append((problem, seed, arm, geometry, rows, shadow))
    return records


def _margin(mean, scale, latent, criterion):
    if criterion == "p_hat_at_most_005":
        return mean + Z95 * np.sqrt(scale**2 + latent)
    return mean + Z95 * scale + Z95 * np.sqrt(latent)


def diagnose(root=OUTPUT):
    root = Path(root)
    records = _frozen_records(root)
    groups = {}
    for problem, seed, arm, geometry, rows, saved in records:
        benchmark = TanStressBenchmark(problem, "heteroscedastic_gaussian")
        domain = benchmark.domain
        axis = [(first,) + (0,) * 4 for first in domain.levels[0]]
        panel = [tuple(x) for x in geometry["panel"]]
        designs = axis + panel
        if [tuple(point["design"]) for point in saved["points"]] != designs:
            raise ValueError(f"{problem}/{seed}/{arm}: fixed panel differs")
        state = fit_shadow_state(rows, domain, problem_code=int(problem[-1]),
                                 geometry_seed=seed, arm_code=1 if arm == "sequential" else 2)
        rebuilt = predict_shadow(state, designs, domain,
                                 visited_designs=[row["design"] for row in rows],
                                 phase="checkpoint", arm=arm)
        for old, new in zip(saved["points"], rebuilt["points"]):
            for model in ("G0", "G1"):
                if any(abs(old[model][key] - new[model][key]) > 1e-7
                       for key in ("p_hat", "Q", "mean_q95")):
                    raise ValueError(f"{problem}/{seed}/{arm}: reconstructed shadow differs")
        x = np.asarray([domain.normalize(design) for design in designs])
        for model, fitted in (("G0", state.g0), ("G1", state.g1)):
            prediction = fitted.predict(x)
            for i, (design, point) in enumerate(zip(designs, saved["points"])):
                if point["visited"]:
                    continue
                area = "axis_unvisited" if i < len(axis) else "panel_unvisited"
                true_p = benchmark.violation_probability(design)
                true_mean = benchmark.mean_response(design)[2]
                true_scale = benchmark.noise_scale(design)
                mean = float(prediction["mean"][i])
                scale = float(np.sqrt(prediction["noise_variance"][i]))
                latent = float(prediction["latent_variance"][i])
                for criterion in ("p_hat_at_most_005", "posterior_Q_at_least_095"):
                    key = (problem, arm, area, model, criterion)
                    group = groups.setdefault(key, {"designs": 0, "true_severe": 0,
                                                    "accepted": 0, "false_accepted": 0,
                                                    "severe_false_accepted": 0,
                                                    "repair_counts": {}, "by_seed": {},
                                                    "worst_cases": []})
                    by_seed = group["by_seed"].setdefault(str(seed),
                                                         {"false_accepted": 0,
                                                          "severe_false_accepted": 0})
                    accepted = (point[model]["p_hat"] <= .05 if criterion.startswith("p_hat")
                                else point[model]["Q"] >= .95)
                    group["designs"] += 1
                    group["true_severe"] += true_p > .10
                    group["accepted"] += accepted
                    if not accepted or true_p <= .05:
                        continue
                    group["false_accepted"] += 1
                    by_seed["false_accepted"] += 1
                    if true_p <= .10:
                        continue
                    group["severe_false_accepted"] += 1
                    by_seed["severe_false_accepted"] += 1
                    margins = {
                        "fitted": _margin(mean, scale, latent, criterion),
                        "true_mean": _margin(true_mean, scale, latent, criterion),
                        "true_scale": _margin(mean, true_scale, latent, criterion),
                        "both_true": _margin(true_mean, true_scale, latent, criterion),
                    }
                    mean_repairs = margins["true_mean"] > 0
                    scale_repairs = margins["true_scale"] > 0
                    category = ("either_alone" if mean_repairs and scale_repairs else
                                "mean_only" if mean_repairs else
                                "scale_only" if scale_repairs else "joint_required")
                    group["repair_counts"][category] = group["repair_counts"].get(category, 0) + 1
                    group["worst_cases"].append({
                        "seed": seed, "design": list(design), "true_p": true_p,
                        "predicted_p": point[model]["p_hat"], "predicted_Q": point[model]["Q"],
                        "mean_error": mean - true_mean,
                        "scale_ratio": scale / true_scale,
                        "latent_sd": float(np.sqrt(latent)),
                        "margins": margins, "repair": category,
                    })
    output = []
    for (problem, arm, area, model, criterion), group in sorted(groups.items()):
        group["worst_cases"] = sorted(group["worst_cases"],
                                      key=lambda row: row["true_p"], reverse=True)[:3]
        output.append({"problem": problem, "arm": arm, "area": area,
                       "model": model, "criterion": criterion, **group})
    return {"new_simulator_calls": 0, "source": str(root),
            "interpretation": "Mean/scale replacements hold fitted latent variance fixed; descriptive only.",
            "groups": output}


def main():
    path = OUTPUT / "g1_boundary_diagnostic.json"
    if path.exists():
        raise FileExistsError(path)
    result = diagnose()
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(path)


if __name__ == "__main__":
    main()
