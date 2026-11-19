"""Compare one- and two-coordinate candidate reach at a saved learning state.

Only saved responses and fitted working models generate candidates. Tan's
analytic evaluator is called after all pools are fixed, solely for diagnosis.
"""

import argparse
from copy import deepcopy
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.special import ndtr, ndtri

from .candidates import _best_index, _neighbor, _retain_archive, draw_joint
from .diagnose_knowledge_gradient import choose_actions
from .discrete import DiscreteDomain
from .fixed_search import _arrays, write_json
from .profile_saved_sequential_kg import prepare_saved_acquisition
from .tan_benchmarks import TanBenchmark
from .terminal import hypervolume_2d


def _two_hop(domain, anchor, first_coordinate, move):
    choices = [i for i, levels in enumerate(domain.levels)
               if len(levels) > 1 and i != first_coordinate]
    coordinate = choices[min(int(move[0] * len(choices)), len(choices) - 1)]
    levels = domain.levels[coordinate]
    old = levels.index(anchor[coordinate])
    adjacent = move[3]
    if adjacent:
        new = old + (1 if old == 0 else -1 if old == len(levels) - 1
                     else 1 if move[1] >= .5 else -1)
    else:
        rank = min(int(move[2] * (len(levels) - 1)), len(levels) - 2)
        new = rank + (rank >= old)
    point = list(anchor)
    point[coordinate] = levels[new]
    return tuple(point)


def _assess(pool, archive, benchmark, alpha, reference, archive_points, archive_hv, front_hv):
    new = pool[len(archive):]
    safe = []
    positive = []
    inside = 0
    for point in new:
        means = benchmark.mean_response(point)[:2]
        if benchmark.violation_probability(point) > alpha:
            continue
        safe.append(means)
        if all(a < b for a, b in zip(means, reference)):
            inside += 1
            gain = hypervolume_2d(archive_points + [means], reference) - archive_hv
            if gain > 0.:
                positive.append((point, float(gain)))
    return {
        "new_count": len(new), "safe_inside_reference": inside,
        "positive_single_point_gain_count": len(positive),
        "best_positive_single_point_gain": max((gain for _, gain in positive), default=0.),
        "top_positive_designs": [dict(design=list(point), gain=gain)
                                 for point, gain in sorted(positive, key=lambda x: -x[1])[:5]],
        "archive_plus_pool_true_hv_ratio":
            hypervolume_2d(archive_points + safe, reference) / front_hv,
    }


def diagnose(source, output, *, expected_calls=257, return_pools=False):
    source = Path(source)
    output = None if output is None else Path(output)
    if output is not None and output.exists():
        raise FileExistsError(output)
    state = prepare_saved_acquisition(source, expected_calls=expected_calls)
    protocol, config = state["protocol"], state["config"]
    if protocol["metadata"].get("problem") != "RZDT2":
        raise ValueError("this analytic coverage diagnostic targets RZDT2")
    if config.global_proposals != 64 or config.guided_proposals != 192:
        raise ValueError("diagnostic expects 64 global and 192 guided attempts")
    domain = DiscreteDomain(tuple(tuple(axis) for axis in protocol["domain_levels"]))
    archive, _, counts, means, _, violations = _arrays(state["statistics"], domain)
    archive = tuple(archive)
    risks, alpha = violations / counts, protocol["alpha"]
    first_weights = np.linspace(.05, .95, 9)
    weights = np.column_stack((first_weights, 1. - first_weights))
    origin = means.min(axis=0)
    observed_range = np.ptp(means, axis=0)
    scale = np.where(observed_range > 1e-12, observed_range, 1.)
    retained = _retain_archive(means, risks, weights, origin, scale, alpha,
                               config.archive_cap)
    seed_indices = []
    for weight in weights[np.linspace(0, len(weights) - 1, 4, dtype=int)]:
        index = _best_index(means[retained], risks[retained], weight, origin, scale, alpha)
        seed_indices.append(int(retained[index]))
    seed_indices = list(dict.fromkeys(seed_indices))

    rng = np.random.default_rng()
    rng.bit_generator.state = deepcopy(state["checkpoint"]["rng_states"]["candidate"])
    other = [int(i) for i in retained if i not in seed_indices]
    if other:
        seed_indices += rng.choice(other, size=min(8 - len(seed_indices), len(other)),
                                   replace=False).tolist()
    seed_indices = seed_indices[:8]
    pool = [archive[i] for i in retained]
    seen = set(archive)
    pool_set = set(pool)
    for _ in range(64):
        point = domain.sample(rng)
        if point not in seen and point not in pool_set:
            pool.append(point)
            pool_set.add(point)
    global_end = len(pool)
    first_hops = []
    for attempt in range(96):
        seed = archive[seed_indices[attempt % len(seed_indices)]]
        point = _neighbor(domain, seed, rng,
                          adjacent=(attempt // len(seed_indices)) % 2 == 0)
        if point not in seen and point not in pool_set:
            pool.append(point)
            pool_set.add(point)
            changed = next(i for i, (a, b) in enumerate(zip(seed, point)) if a != b)
            first_hops.append((point, changed))
    if not first_hops:
        raise ValueError("no first-hop candidate to extend")
    prefix = tuple(pool)
    original = state["proposal"].pool_designs
    if tuple(original[:len(prefix)]) != prefix or global_end != len(retained) + 64:
        raise ValueError("common global and first-hop prefix did not replay")

    anchor_started = perf_counter()
    anchor_rng = np.random.default_rng(np.random.SeedSequence(
        [protocol["seed"], expected_calls, 1]))
    x = np.asarray([domain.normalize(point) for point in prefix])
    objectives = np.stack([draw_joint(model, x, anchor_rng, config.search_paths)
                           for model in state["objectives"]], axis=-1)
    risk_paths = ndtr(draw_joint(state["risk"], x, anchor_rng,
                                 config.search_paths, risk=True))
    first_indices = np.arange(global_end, len(prefix), dtype=int)
    selected = []
    for path in range(config.search_paths):
        path_origin = objectives[path].min(axis=0)
        for weight in weights:
            offset = _best_index(objectives[path, first_indices],
                                 risk_paths[path, first_indices], weight,
                                 path_origin, scale, alpha)
            index = int(first_indices[offset] - global_end)
            if index not in selected:
                selected.append(index)
    model_anchors = [first_hops[i] for i in selected]
    anchor_seconds = perf_counter() - anchor_started
    random_rng = np.random.default_rng(np.random.SeedSequence(
        [protocol["seed"], expected_calls, 2]))
    random_indices = random_rng.choice(len(first_hops), size=len(model_anchors),
                                       replace=False)
    random_anchors = [first_hops[int(i)] for i in random_indices]

    # Identical coordinate/direction/span uniforms and move schedule for both
    # two-hop arms. Only the model-selected versus random first-hop anchor varies.
    moves = [(float(rng.random()), float(rng.random()), float(rng.random()),
              ((96 + attempt) // len(seed_indices)) % 2 == 0)
             for attempt in range(96)]
    pools, mutation_seconds = {"old_one_hop": tuple(original)}, {}
    for name, anchors in (("random_two_hop", random_anchors),
                          ("model_two_hop", model_anchors)):
        started = perf_counter()
        current = list(prefix)
        current_set = set(current)
        for attempt, move in enumerate(moves):
            anchor, first_coordinate = anchors[attempt % len(anchors)]
            point = _two_hop(domain, anchor, first_coordinate, move)
            if point not in seen and point not in current_set:
                current.append(point)
                current_set.add(point)
        pools[name] = tuple(current)
        mutation_seconds[name] = perf_counter() - started

    if return_pools:
        return {"state": state, "pools": pools, "global_end": global_end,
                "candidate_rng_state": deepcopy(rng.bit_generator.state)}

    benchmark = TanBenchmark("RZDT2", dimension=domain.dimension)
    reference = protocol["reference"]
    archive_points = [benchmark.mean_response(point)[:2] for point in archive
                      if benchmark.violation_probability(point) <= alpha]
    archive_hv = hypervolume_2d(archive_points, reference)
    front_hv = hypervolume_2d([benchmark.mean_response(point)[:2]
                               for point in benchmark.reference_designs()], reference)
    raw = {name: _assess(pool, archive, benchmark, alpha, reference,
                         archive_points, archive_hv, front_hv)
           for name, pool in pools.items()}
    guided_limit = min(len(pool) - global_end for pool in pools.values())
    matched = {name: _assess(pool[:global_end + guided_limit], archive,
                             benchmark, alpha, reference, archive_points,
                             archive_hv, front_hv)
               for name, pool in pools.items()}
    model_pool = pools["model_two_hop"][:global_end + guided_limit]
    model_prediction = None
    if matched["model_two_hop"]["positive_single_point_gain_count"]:
        model_x = np.asarray([domain.normalize(point) for point in model_pool])
        objective_predictions = [model.predict(model_x) for model in state["objectives"]]
        predicted_means = np.column_stack([row["mean"] for row in objective_predictions])
        risk_prediction = state["risk"].predict(model_x)
        predicted_risks = risk_prediction["probability"]
        latent_mean = risk_prediction["latent_mean"]
        latent_variance = risk_prediction["latent_variance"]
        feasibility = np.empty(len(model_pool))
        positive_variance = latent_variance > 0.
        feasibility[positive_variance] = ndtr(
            (ndtri(alpha) - latent_mean[positive_variance])
            / np.sqrt(latent_variance[positive_variance]))
        feasibility[~positive_variance] = (
            latent_mean[~positive_variance] <= ndtri(alpha)).astype(float)
        actions = choose_actions(model_x, predicted_means, predicted_risks,
                                 np.asarray([point in seen for point in model_pool]), alpha=alpha)
        shortlisted = {row["action_index"] for row in actions}
        shortlisted_new = [row for row in actions if row["type"] == "new"]
        predicted_archive = [predicted_means[i] for i in range(len(archive))
                             if predicted_risks[i] <= alpha]
        predicted_archive_hv = hypervolume_2d(predicted_archive, reference)
        new_feasibility = feasibility[len(archive):]

        # Joint objective paths preserve cross-design correlation while keeping
        # the risk and physical evaluator out of this objective-only diagnostic.
        objective_rng = np.random.default_rng(np.random.SeedSequence(
            [protocol["seed"], expected_calls, 3]))
        probe_indices = [model_pool.index(tuple(row["design"])) for row in
                         matched["model_two_hop"]["top_positive_designs"]]
        probe_indices += [row["action_index"] for row in shortlisted_new
                          if row["action_index"] not in probe_indices]
        joint_indices = list(range(len(archive))) + probe_indices
        joint_x = model_x[joint_indices]
        objective_paths = np.stack([
            draw_joint(model, joint_x, objective_rng, 512)
            for model in state["objectives"]], axis=-1)
        archive_safe_indices = [i for i in range(len(archive))
                                if predicted_risks[i] <= alpha]
        objective_gains = {index: [] for index in probe_indices}
        for path in objective_paths:
            incumbent = path[archive_safe_indices]
            baseline_hv = hypervolume_2d(incumbent, reference)
            for probe_position, index in enumerate(probe_indices):
                gain = hypervolume_2d(
                    np.vstack((incumbent, path[len(archive) + probe_position])), reference)
                objective_gains[index].append(max(0., gain - baseline_hv))

        def objective_potential(index):
            gains = np.asarray(objective_gains[index])
            return {"positive_objective_hv_probability": float(np.mean(gains > 0.)),
                    "mean_objective_hv_gain": float(gains.mean())}

        positives = []
        for row in matched["model_two_hop"]["top_positive_designs"]:
            point = tuple(row["design"])
            index = model_pool.index(point)
            predicted_gain = (hypervolume_2d(predicted_archive + [predicted_means[index]],
                                             reference) - predicted_archive_hv
                              if predicted_risks[index] <= alpha else 0.)
            changed_risks = predicted_risks.copy()
            changed_risks[index] = benchmark.violation_probability(point)
            counterfactual = choose_actions(
                model_x, predicted_means, changed_risks,
                np.asarray([item in seen for item in model_pool]), alpha=alpha)
            counterfactual_entry = next((action for action in counterfactual
                                         if action["action_index"] == index), None)
            positives.append({"index": index, "design": list(point),
                              "true_single_point_gain": row["gain"],
                              "true_mean": list(benchmark.mean_response(point)[:2]),
                              "true_violation_probability":
                                  benchmark.violation_probability(point),
                              "predicted_mean": predicted_means[index].tolist(),
                              "predicted_violation_probability": float(predicted_risks[index]),
                              "latent_risk_mean": float(latent_mean[index]),
                              "latent_risk_variance": float(latent_variance[index]),
                              "posterior_feasibility_probability": float(feasibility[index]),
                              "feasibility_rank_among_new":
                                  int(1 + np.sum(new_feasibility > feasibility[index])),
                              "predicted_single_point_gain": float(predicted_gain),
                              "shortlisted": index in shortlisted,
                              "objective_potential": objective_potential(index),
                              "counterfactual_true_risk_shortlisted":
                                  counterfactual_entry is not None,
                              "counterfactual_true_risk_selection_reason":
                                  None if counterfactual_entry is None
                                  else counterfactual_entry["selection_reason"]})
        model_prediction = {"shortlist_indices": [row["action_index"] for row in actions],
                            "shortlist_new": sum(row["type"] == "new" for row in actions),
                            "new_posterior_feasibility_quantiles":
                                np.quantile(new_feasibility,
                                            [0., .1, .25, .5, .75, .9, 1.]).tolist(),
                            "shortlisted_new": [{"index": row["action_index"],
                                                  "design": list(model_pool[row["action_index"]]),
                                                  "selection_reason": row["selection_reason"],
                                                  "predicted_violation_probability":
                                                      float(predicted_risks[row["action_index"]]),
                                                  "posterior_feasibility_probability":
                                                      float(feasibility[row["action_index"]]),
                                                  "objective_potential":
                                                      objective_potential(row["action_index"])}
                                                 for row in shortlisted_new],
                            "positive_truth_candidates": positives}
    result = {
        "source": str(source), "saved_calls": expected_calls, "new_physical_calls": 0,
        "reference": reference, "alpha": alpha,
        "archive_true_hv_ratio": archive_hv / front_hv,
        "common_prefix": {"archive": len(retained), "global_new": global_end - len(retained),
                          "first_hop_new": len(first_hops)},
        "attempts_per_arm": {"global": 64, "guided": 192,
                             "guided_first_hop": 96, "guided_second_hop": 96},
        "model_anchor_count": len(model_anchors),
        "random_anchor_count": len(random_anchors),
        "model_anchor_designs": [list(point) for point, _ in model_anchors],
        "anchor_model_seconds": anchor_seconds,
        "old_full_proposal_seconds": state["proposal_seconds"],
        "second_hop_mutation_seconds": mutation_seconds,
        "raw": raw, "matched_guided_new": guided_limit, "matched": matched,
        "matched_model_prediction": model_prediction,
        "interpretation": "All three candidate pools were fixed using saved responses and working models. Analytic truth is used only for post hoc pool coverage; no KG computation, simulator call, or checkpoint update occurs.",
    }
    write_json(output, result)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--expected-calls", type=int, default=257)
    args = parser.parse_args()
    result = diagnose(args.source, args.output, expected_calls=args.expected_calls)
    print({key: result[key] for key in ("saved_calls", "new_physical_calls",
          "common_prefix", "model_anchor_count", "raw", "matched_guided_new", "matched")})


if __name__ == "__main__":
    main()
