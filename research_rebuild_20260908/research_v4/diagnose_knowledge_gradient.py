"""Finite-particle new-design/replication diagnostics on six saved learning states.

Only training responses and the saved prevalidation candidate geometry enter
this calculation. There is no simulator, benchmark truth or accepted-set input.
"""

import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.special import ndtr
from scipy.stats import rankdata

from .candidates import _best_index, draw_joint
from .discrete import DiscreteDomain
from .fixed_search import _arrays, write_json
from .objective_models import fit_objective
from .problem import Observation
from .risk_model import fit_risk
from .statistics import ReplicateStatistics
from .terminal import expected_hypervolume_2d, greedy_terminal_selection


DEFAULT_BATCH = Path("outputs/tan_archive_ablation_20260924_01")
TERMINAL_SETTINGS = dict(max_selected=8, n_validation=512, alpha=.05, delta=.05)
ACTION_RULE = (
    "Separately for fresh and observed designs: take predicted-risk-prioritized "
    "augmented Tchebycheff representatives with weights (.05,.95), (.5,.5), (.95,.05), "
    "using full-pool predicted mean minima and ranges; add the predicted probability "
    "closest to alpha; deduplicate and fill to eight by maximin Euclidean distance "
    "in normalized public decision coordinates. Pool order breaks ties. The same "
    "sixteen actions are reused for both integrations, independent of particle and fantasy counts."
)


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def reconstruct(source):
    source = Path(source)
    protocol, selection = _read(source / "protocol.json"), _read(source / "selection.json")
    domain = DiscreteDomain(tuple(tuple(axis) for axis in protocol["domain_levels"]))
    stats, last_fit = ReplicateStatistics(), None
    with (source / "events.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if row["event"] == "terminal_candidates":
                break
            if row["event"] == "responses" and row["phase"] in ("initialization", "learning"):
                for first, second, constraint in row["values"]:
                    stats.update(Observation(tuple(row["design"]), (first, second), constraint))
            elif row["event"] == "fit":
                last_fit = row
    designs, x, counts, means, sse, violations = _arrays(stats, domain)
    if counts.sum() != selection["learning_calls"] or not last_fit["full_objective_refit"]:
        raise ValueError("requires complete learning responses ending in a full refit")
    started = perf_counter()
    objectives = tuple(fit_objective(x, counts, means[:, j], sse[:, j], residual=True,
                                    ard=protocol["config"]["ard"]) for j in range(2))
    risk = fit_risk(x, counts, violations, residual=False)
    fit_seconds = perf_counter() - started
    if not all(model.diagnostics["converged"] for model in (*objectives, risk)):
        raise RuntimeError("saved-state model reconstruction did not converge")
    fields = ("feature_variance", "residual_variance", "residual_lengthscale",
              "output_offset", "output_scale", "pooled_within_noise_variance")
    for model, previous in zip(objectives, last_fit["objectives"]):
        for field in fields:
            np.testing.assert_allclose(model.diagnostics[field], previous[field], rtol=1e-8, atol=1e-10)
    for field in ("selected_feature_amplitude", "selected_lengthscale", "training_observations"):
        if risk.diagnostics[field] != last_fit["risk"][field]:
            raise RuntimeError(f"saved risk fit differs in {field}")
    pool = tuple(tuple(point) for point in selection["pool_designs"])
    return {
        "source": str(source), "metadata": protocol["metadata"], "reference": protocol["reference"],
        "pool": pool, "normalized": np.asarray([domain.normalize(point) for point in pool]),
        "observed": set(designs), "objectives": objectives, "risk": risk,
        "learning_calls": int(counts.sum()), "learning_designs": len(designs), "fit_seconds": fit_seconds,
    }


def terminal_leave_one_out_support(objectives, probabilities, reference, *, max_selected=8,
                                   n_validation=512, alpha=.05, delta=.05,
                                   terminal_selector=None):
    """Score A0 members by their loss in expected retained hypervolume.

    Inputs are shared joint latent paths from the working models. The fixed
    set's utility and every leave-one-out utility use the same paths and
    validation rule; benchmark truth never enters this calculation.
    """
    from scipy.stats import binom

    select = greedy_terminal_selection if terminal_selector is None else terminal_selector
    answer = select(objectives, probabilities, reference, max_selected=max_selected,
                    n_validation=n_validation, alpha=alpha, delta=delta)
    probabilities = np.asarray(probabilities)
    objectives = np.asarray(objectives)
    indices = np.sort(answer.indices)

    def utility(subset):
        risks = probabilities[:, subset]
        retention = (risks <= alpha) * binom.cdf(answer.cutoff, n_validation, risks)
        return expected_hypervolume_2d(objectives[:, subset], retention, reference)

    baseline = utility(indices)
    contributions = {int(index): baseline - utility(indices[indices != index])
                     for index in indices}
    return {"indices": indices.tolist(), "contributions": contributions,
            "utility": baseline, "validation_cutoff": int(answer.cutoff)}


def choose_actions(x, means, probabilities, observed, *, alpha=.05, terminal_support=None):
    """Deterministic eight-per-type shortlist with optional terminal support."""
    x, means, probabilities = map(np.asarray, (x, means, probabilities))
    origin, span = means.min(axis=0), np.ptp(means, axis=0)
    scale = np.where(span > 1e-12, span, 1.)
    actions = []
    for kind, membership in (("new", ~np.asarray(observed)), ("repeat", np.asarray(observed))):
        eligible = np.flatnonzero(membership)
        if len(eligible) < 8:
            raise ValueError("diagnostic requires eight fresh and eight observed designs in the saved pool")
        chosen, reasons = [], []

        def add(index, reason):
            if index not in chosen:
                chosen.append(int(index))
                reasons.append(reason)

        for first_weight in (.05, .5, .95):
            local = _best_index(means[eligible], probabilities[eligible],
                                [first_weight, 1. - first_weight], origin, scale, alpha)
            add(eligible[local], f"objective_representative_{first_weight:g}")
        add(eligible[np.argmin(np.abs(probabilities[eligible] - alpha))], "risk_boundary")
        while len(chosen) < 8:
            remaining = np.asarray([index for index in eligible if index not in chosen])
            distance = np.sum((x[remaining, None, :] - x[chosen][None, :, :]) ** 2, axis=2).min(axis=1)
            add(remaining[np.argmax(distance)], "geometric_maximin")
        if terminal_support is not None:
            contributions = terminal_support["contributions"]
            available = [index for index in terminal_support["indices"]
                         if membership[index] and index not in chosen]
            if available:
                replacement = min(available, key=lambda index: (-contributions[index], index))
                chosen[-1] = int(replacement)
                reasons[-1] = "terminal_leave_one_out"
        actions.extend({"action_index": index, "type": kind, "selection_reason": reason}
                       for index, reason in zip(chosen, reasons))
    return actions


def _ranking(entries, metric, samples):
    ordered = sorted(entries, key=lambda action: (-action[metric], action["action_index"]))
    paired = np.asarray(ordered[0][samples]) - np.asarray(ordered[1][samples])
    return {
        "action_indices": [action["action_index"] for action in ordered],
        "leading_action": ordered[0]["action_index"], "leading_type": ordered[0]["type"],
        "top_gap": ordered[0][metric] - ordered[1][metric],
        "top_gap_paired_mcse": float(np.std(paired, ddof=1) / np.sqrt(len(paired))),
    }


def _stability(first, second, ranking, metric):
    left, right = first["rankings"][ranking], second["rankings"][ranking]
    values = [{row["action_index"]: row[metric] for row in calculation["actions_ranked"]}
              for calculation in (first, second)]
    ranks = [rankdata([values[repeat][index] for index in sorted(values[repeat])]) for repeat in range(2)]
    return {
        "leading_action_agrees": left["leading_action"] == right["leading_action"],
        "leading_type_agrees": left["leading_type"] == right["leading_type"],
        "top_four_overlap": len(set(left["action_indices"][:4]) & set(right["action_indices"][:4])),
        "spearman": (float(np.corrcoef(ranks)[0, 1]) if all(np.ptp(rank) > 0 for rank in ranks) else None),
    }


def calculate_state(state, *, n_particles=128, n_fantasies=8, seed=2026092561,
                    fantasy_source="particle", save_path=None):
    from .knowledge_gradient import finite_particle_kg

    started = perf_counter()
    x, pool = state["normalized"], state["pool"]
    predictions = [model.predict(x) for model in state["objectives"]]
    risk_prediction = state["risk"].predict(x)
    means = np.column_stack([prediction["mean"] for prediction in predictions])
    variance = np.column_stack([prediction["latent_variance"] for prediction in predictions])
    noise = np.column_stack([prediction["noise_variance"] for prediction in predictions])
    observed = np.asarray([point in state["observed"] for point in pool], dtype=bool)
    actions = choose_actions(x, means, risk_prediction["probability"], observed)
    for action in actions:
        index = action["action_index"]
        action.update(design=pool[index], normalized=x[index], predicted_means=means[index],
                      predicted_probability=float(risk_prediction["probability"][index]),
                      objective_latent_variances=variance[index], response_noise_variances=noise[index],
                      latent_to_noise_variance_ratio=variance[index] / noise[index])
    indices = np.asarray([action["action_index"] for action in actions], dtype=int)
    metadata = state["metadata"]
    report = {
        "source": state["source"], "problem": metadata["problem"], "model": metadata["model"],
        "source_seed": metadata["seed"], "learning_calls": state["learning_calls"],
        "learning_designs": state["learning_designs"], "pool_size": len(pool),
        "fit_seconds": state["fit_seconds"], "new_physical_calls": 0,
        "n_particles": n_particles, "n_fantasies": n_fantasies, "actions": actions,
        "fantasy_source": fantasy_source, "calculations": [], "terminal_settings": TERMINAL_SETTINGS,
    }
    if save_path is not None:
        write_json(save_path, report)
    for repeat in range(2):
        entropy = [seed, int(metadata["seed"]), int(metadata["model"] == "ard"), repeat]
        draw_seed, fantasy_seed, outer_seed = np.random.SeedSequence(entropy).spawn(3)
        draw_rng = np.random.default_rng(draw_seed)
        draw_started = perf_counter()
        objectives = np.stack([draw_joint(model, x, draw_rng, n_particles)
                               for model in state["objectives"]], axis=2)
        probabilities = ndtr(draw_joint(state["risk"], x, draw_rng, n_particles, risk=True))
        external = {}
        if fantasy_source == "continuous":
            outer_rng = np.random.default_rng(outer_seed)
            latent = np.stack([draw_joint(model, x[indices], outer_rng, n_fantasies)
                               for model in state["objectives"]], axis=2)
            outer_probabilities = ndtr(draw_joint(state["risk"], x[indices], outer_rng,
                                                  n_fantasies, risk=True))
            responses = latent + outer_rng.normal(size=(n_fantasies, 1, 2)) * np.sqrt(noise[indices])
            events = outer_rng.random((n_fantasies, 1)) < outer_probabilities
            external["fantasy_observations"] = np.concatenate((responses, events[..., None]), axis=2)
        draw_seconds = perf_counter() - draw_started
        print(json.dumps({"source": Path(state["source"]).name, "repeat": repeat + 1,
                          "stage": "integration_started", "fantasy_source": fantasy_source}), flush=True)
        result = finite_particle_kg(
            objectives, probabilities, noise, indices, state["reference"],
            np.random.default_rng(fantasy_seed), n_fantasies=n_fantasies,
            **TERMINAL_SETTINGS, **external)
        entries = sorted(result["actions"], key=lambda action: (-action["kg"], action["action_index"]))
        labels = {action["action_index"]: action["type"] for action in actions}
        compact = []
        for rank, action in enumerate(entries, 1):
            ess = np.asarray(action["ess"])
            parent = action["generating_particle_weight"]
            compact.append({
                "action_index": action["action_index"], "type": labels[action["action_index"]],
                "rank": rank, "kg": action["kg"], "seconds": action["seconds"],
                "kg_control_variate": action["kg_control_variate"],
                "kg_standard_error": action["kg_standard_error"],
                "decision_gain_standard_error": action["decision_gain_standard_error"],
                "ess": ess.tolist(), "ess_min": float(ess.min()), "ess_mean": float(ess.mean()),
                "max_particle_weight": action["max_particle_weight"],
                "generating_particle_weight_mean": float(np.mean(parent)) if parent is not None else None,
                "generating_particle_weight_max": float(np.max(parent)) if parent is not None else None,
                "posterior_utilities": action["posterior_utilities"],
                "incumbent_posterior_utilities": action["incumbent_posterior_utilities"],
                "decision_gains": action["decision_gains"],
            })
        rankings = {"raw": _ranking(compact, "kg", "posterior_utilities"),
                    "control_variate": _ranking(compact, "kg_control_variate", "decision_gains")}
        report["calculations"].append({
            "repeat": repeat + 1, "stream_entropy": entropy, "draw_seconds": draw_seconds,
            "kg_seconds": result["total_seconds"], "baseline_seconds": result["baseline_seconds"],
            "baseline_utility": result["baseline_utility"], "baseline_indices": result["baseline_indices"],
            "validation_cutoff": result["validation_cutoff"], "actions_ranked": compact,
            "rankings": rankings,
        })
        if save_path is not None:
            write_json(save_path, report)
        print(json.dumps({"source": Path(state["source"]).name, "repeat": repeat + 1,
                          "stage": "integration_completed", "seconds": result["total_seconds"],
                          "rankings": rankings}), flush=True)
    first, second = report["calculations"]
    report["stability"] = {
        "raw": _stability(first, second, "raw", "kg"),
        "control_variate": _stability(first, second, "control_variate", "kg_control_variate"),
    }
    report["calculation_seconds"] = perf_counter() - started
    if save_path is not None:
        write_json(save_path, report)
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--batch", type=Path, default=DEFAULT_BATCH)
    parser.add_argument("--problem", choices=("RZDT1", "RZDT2", "RZDT5"))
    parser.add_argument("--model", choices=("isotropic", "ard"))
    parser.add_argument("--particles", type=int, default=128)
    parser.add_argument("--fantasies", type=int, default=8)
    parser.add_argument("--seed", type=int, default=2026092561)
    parser.add_argument("--fantasy-source", choices=("particle", "continuous"), default="particle")
    args = parser.parse_args()
    problems = [args.problem] if args.problem else ["RZDT1", "RZDT2", "RZDT5"]
    models = [args.model] if args.model else ["isotropic", "ard"]
    sources = [args.batch / f"{problem}_{model}_predicted_front_1"
               for problem in problems for model in models]
    args.output.mkdir(parents=True, exist_ok=False)
    write_json(args.output / "protocol.json", {
        "sources": [str(source) for source in sources], "action_rule": ACTION_RULE,
        "particles": args.particles, "fantasies_per_action": args.fantasies,
        "fantasy_source": args.fantasy_source,
        "independent_integrations_per_state": 2, "seed": args.seed,
        "terminal_settings": TERMINAL_SETTINGS, "new_physical_calls": 0,
        "conditioning": "Fixed fitted objective/risk hyperparameters, offsets, scales and estimated response-noise variances; latent function uncertainty only.",
        "purpose": "Computational and integration-stability diagnostic, not a new search or returned-set validation.",
    })
    for source in sources:
        state = reconstruct(source)
        report = calculate_state(state, n_particles=args.particles, n_fantasies=args.fantasies,
                                 seed=args.seed, fantasy_source=args.fantasy_source,
                                 save_path=args.output / f"{source.name}.json")
        print(json.dumps({"source": source.name, "fit_seconds": report["fit_seconds"],
                          "calculation_seconds": report["calculation_seconds"],
                          "stability": report["stability"]}), flush=True)


if __name__ == "__main__":
    main()
