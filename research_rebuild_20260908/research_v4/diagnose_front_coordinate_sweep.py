"""Model-only coordinate-sweep candidate diagnostic at saved RZDT2 call 257.

Candidate construction and action shortlists use only saved responses/models.
Analytic Tan truth enters after those objects are fixed, for diagnosis only.
"""

import argparse
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.special import ndtr, ndtri
from scipy.stats import binom

from .candidates import _best_index, _scalarization
from .diagnose_knowledge_gradient import choose_actions
from .diagnose_validation_power import _oracle_greedy
from .discrete import DiscreteDomain
from .fixed_search import write_json
from .profile_saved_sequential_kg import prepare_saved_acquisition
from .tan_benchmarks import TanBenchmark
from .terminal import hypervolume_2d, validation_cutoff


def diagnose(source, output, *, first_coordinate_top=1):
    started = perf_counter()
    source, output = Path(source), Path(output)
    if output.exists():
        raise FileExistsError(output)
    state = prepare_saved_acquisition(source, expected_calls=257)
    protocol, config = state["protocol"], state["config"]
    if protocol["metadata"]["problem"] != "RZDT2":
        raise ValueError("diagnostic targets RZDT2")
    domain = DiscreteDomain(tuple(tuple(axis) for axis in protocol["domain_levels"]))
    models, risk_model = state["objectives"], state["risk"]
    old_pool = tuple(state["proposal"].pool_designs)
    observed = set(state["designs"])
    origin = np.asarray(state["proposal"].diagnostics["objective_origin"])
    scale = np.asarray(state["proposal"].diagnostics["objective_scale"])
    weights = np.column_stack((np.linspace(.05, .95, 9), 1. - np.linspace(.05, .95, 9)))
    # Use the entire pre-existing set from the model-only two-hop anchor rule.
    # Keeping all eight avoids choosing a subset after seeing benchmark truth.
    anchors = ((1, 2, 0, 5, 3), (0, 1, 0, 5, 4), (0, 2, 5, 5, 4),
               (0, 2, 0, 41, 3), (0, 2, 0, 4, 4), (0, 2, 0, 6, 3),
               (85, 1, 0, 5, 3), (0, 2, 31, 5, 4))
    if any(point not in old_pool for point in anchors):
        raise ValueError("fixed model-selected anchors no longer in saved pool")

    prediction_calls = 0
    predicted_rows = 0

    def predict(points):
        nonlocal prediction_calls, predicted_rows
        normalized = np.asarray([domain.normalize(point) for point in points])
        predictions = [model.predict(normalized) for model in models]
        risk = risk_model.predict(normalized)
        prediction_calls += 3
        predicted_rows += 3 * len(points)
        return np.column_stack([row["mean"] for row in predictions]), risk["probability"]

    sweep_started = perf_counter()
    generated, first_coordinate_ranks, retained_first_coordinate = [], [], []
    for anchor in anchors:
        for weight_index, weight in enumerate(weights):
            point = anchor
            for sweep in range(2):
                for coordinate in range(domain.dimension):
                    alternatives = [point[:coordinate] + (value,) + point[coordinate + 1:]
                                    for value in domain.levels[coordinate]]
                    means, risks = predict(alternatives)
                    if coordinate == 0:
                        scalar = _scalarization(means, weight, origin, scale)
                        ranking = np.lexsort((np.arange(len(alternatives)), scalar,
                                              np.maximum(risks - protocol["alpha"], 0.)))
                        first_coordinate_ranks.append({
                            "anchor": list(anchor), "weight_index": weight_index,
                            "sweep": sweep + 1, "tail_before_first_coordinate": list(point[1:]),
                            "ranks": {str(x): int(np.where(ranking == x)[0][0]) + 1
                                      for x in (86, 89, 90)},
                        })
                        if sweep == 1 and first_coordinate_top > 1:
                            retained_first_coordinate.extend(
                                alternatives[int(index)] for index in ranking[:first_coordinate_top])
                    point = alternatives[_best_index(means, risks, weight, origin, scale,
                                                     protocol["alpha"])]
            generated.append(point)
    sweep_seconds = perf_counter() - sweep_started
    candidates = tuple(dict.fromkeys(
        point for point in generated + retained_first_coordinate if point not in old_pool))
    augmented = old_pool + candidates

    normalized = np.asarray([domain.normalize(point) for point in augmented])
    predictions = [model.predict(normalized) for model in models]
    risk_prediction = risk_model.predict(normalized)
    means = np.column_stack([row["mean"] for row in predictions])
    observed_mask = np.asarray([point in observed for point in augmented])
    shortlists = {}
    for risk_rule, risk_values in (("posterior_mean", risk_prediction["probability"]),
                                   ("posterior_median", ndtr(risk_prediction["latent_mean"]))):
        before = choose_actions(normalized[:len(old_pool)], means[:len(old_pool)],
                                risk_values[:len(old_pool)], observed_mask[:len(old_pool)],
                                alpha=protocol["alpha"])
        after = choose_actions(normalized, means, risk_values, observed_mask,
                               alpha=protocol["alpha"])
        shortlists[risk_rule] = {
            "before": [{"index": row["action_index"], "design": list(old_pool[row["action_index"]]),
                        "type": row["type"], "reason": row["selection_reason"]} for row in before],
            "after": [{"index": row["action_index"], "design": list(augmented[row["action_index"]]),
                       "type": row["type"], "reason": row["selection_reason"]} for row in after],
            "generated_in_after": [list(augmented[row["action_index"]]) for row in after
                                   if row["action_index"] >= len(old_pool)],
        }

    # Truth and binomial validation are used only after candidates/shortlists are fixed.
    benchmark = TanBenchmark("RZDT2", dimension=domain.dimension)
    reference = np.asarray(protocol["reference"])
    cutoff = validation_cutoff(config.validation_replications, protocol["alpha"],
                               config.delta, config.max_selected)
    front_hv = hypervolume_2d([benchmark.mean_response(point)[:2]
                               for point in benchmark.reference_designs()], reference)
    archive_points = [benchmark.mean_response(point)[:2] for point in observed
                      if benchmark.violation_probability(point) <= protocol["alpha"]]
    archive_hv = hypervolume_2d(archive_points, reference)
    candidate_rows = []
    for point in candidates:
        index = augmented.index(point)
        truth = benchmark.mean_response(point)[:2]
        true_risk = benchmark.violation_probability(point)
        gain = (hypervolume_2d(archive_points + [truth], reference) - archive_hv
                if true_risk <= protocol["alpha"] else 0.)
        latent_mean = risk_prediction["latent_mean"][index]
        latent_var = risk_prediction["latent_variance"][index]
        retention = (binom.cdf(cutoff, config.validation_replications, true_risk)
                     if true_risk <= protocol["alpha"] else 0.)
        candidate_rows.append({
            "design": list(point), "predicted_mean": means[index].tolist(),
            "predicted_risk_mean": float(risk_prediction["probability"][index]),
            "posterior_feasibility_probability": float(ndtr(
                (ndtri(protocol["alpha"]) - latent_mean) / np.sqrt(latent_var))),
            "true_single_point_hv_gain_over_archive": float(gain),
            "true_validation_retention_probability": float(retention),
            "retention_weighted_single_point_gain_over_fixed_archive": float(retention * gain),
            "exact_true_front": all(value == 0 for value in point[1:]),
        })
    oracle_before = _oracle_greedy(old_pool, benchmark, reference, alpha=protocol["alpha"],
                                   delta=config.delta, k=config.max_selected,
                                   n_validation=config.validation_replications, cutoff=cutoff,
                                   front_hv=front_hv)[0]
    oracle_after = _oracle_greedy(augmented, benchmark, reference, alpha=protocol["alpha"],
                                  delta=config.delta, k=config.max_selected,
                                  n_validation=config.validation_replications, cutoff=cutoff,
                                  front_hv=front_hv)[0]
    zero_tail_ranks = [row for row in first_coordinate_ranks
                       if all(value == 0 for value in row["tail_before_first_coordinate"])]
    result = {
        "source": str(source), "saved_calls": 257, "new_physical_calls": 0,
        "method": "All eight previously model-selected anchors; nine fixed augmented Tchebycheff weights; two full cyclic sweeps of five 101-level coordinates. Model posterior mean risk is prioritized as in the existing candidate rule. If requested, all top-ranked second-pass first-coordinate designs are retained without extra sweep model queries. Truth only labels fixed results.",
        "anchors": [list(point) for point in anchors], "weights": weights.tolist(),
        "first_coordinate_top": first_coordinate_top,
        "second_pass_first_coordinate_retained_raw_count": len(retained_first_coordinate),
        "model_predict_calls_during_sweep": prediction_calls,
        "model_point_predictions_during_sweep": predicted_rows,
        "sweep_seconds": sweep_seconds, "total_seconds": perf_counter() - started,
        "generated_count": len(generated), "distinct_new_count": len(candidates),
        "old_pool_size": len(old_pool), "augmented_pool_size": len(augmented),
        "candidate_rows": candidate_rows, "shortlists": shortlists,
        "first_coordinate_rank_min_over_all_sweeps": {
            str(x): min(row["ranks"][str(x)] for row in first_coordinate_ranks)
            for x in (86, 89, 90)},
        "first_coordinate_rank_min_when_tail_zero": {
            str(x): min((row["ranks"][str(x)] for row in zero_tail_ranks), default=None)
            for x in (86, 89, 90)},
        "first_coordinate_zero_tail_sweeps": zero_tail_ranks,
        "true_oracle_k8": {
            "old_pool_expected_retained_hv_ratio": oracle_before["greedy_expected_retained_hv_ratio"],
            "augmented_pool_expected_retained_hv_ratio": oracle_after["greedy_expected_retained_hv_ratio"],
            "old_pool_designs": oracle_before["true_oracle_greedy_designs"],
            "augmented_pool_designs": oracle_after["true_oracle_greedy_designs"],
            "absolute_expected_hv_gain": oracle_after["greedy_expected_retained_hv"]
                                         - oracle_before["greedy_expected_retained_hv"],
        },
    }
    write_json(output, result)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--first-coordinate-top", type=int, default=1)
    args = parser.parse_args()
    result = diagnose(args.source, args.output, first_coordinate_top=args.first_coordinate_top)
    print({key: result[key] for key in ("generated_count", "distinct_new_count",
          "model_predict_calls_during_sweep", "sweep_seconds", "true_oracle_k8")})
    print({name: arm["generated_in_after"] for name, arm in result["shortlists"].items()})


if __name__ == "__main__":
    main()
