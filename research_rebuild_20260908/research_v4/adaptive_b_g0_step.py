"""One pre-response B, G0 or G1 decision on a saved vector-response prefix.

This module performs no simulation. The caller saves its returned decision
before making exactly one subsequent (Y1, Y2, G) simulator call.
"""

from dataclasses import asdict, dataclass
import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.special import ndtr, ndtri

from .candidates import propose_candidates
from .conditional_knowledge_gradient import _draw_paths, conditional_path_kg
from .continuous_constraint_risk import fit_constraint_risk
from .diagnose_knowledge_gradient import choose_actions, terminal_leave_one_out_support
from .fixed_search import _arrays, _json
from .g0_continuous_kg_pilot import (augment_continuous_with_incumbent,
                                     continuous_path_kg, evaluate_continuous_sets,
                                     standardized_g0_moments)
from .incumbent_policy import augment_with_incumbent
from .objective_models import fit_objective, update_objective
from .prefix_utility_evaluation import evaluate_policy_prefixes
from .problem import Observation
from .risk_model import fit_risk
from .sequential_kg_search import _choose_scored_action
from .statistics import ReplicateStatistics
from .terminal import greedy_terminal_selection_active


POLICY_CODES = {"B": 1, "G0": 2, "G1": 3}
ACTION_ROLES = {"candidate": 11, "selection": 12, "fantasy": 13, "evaluation": 14}


@dataclass(frozen=True)
class AdaptiveStepSettings:
    selection_paths: int = 128
    fantasies: int = 8
    evaluation_paths: int = 2048
    search_paths: int = 4
    global_proposals: int = 64
    guided_proposals: int = 192
    archive_cap: int = 256
    max_selected: int = 8
    validation_replications: int = 512
    delta: float = .05


def action_rngs(stream, problem_code, arm_seed, policy, one_based_step):
    """Use distinct role-coded streams, separate from physical response RNGs."""
    if policy not in POLICY_CODES or one_based_step < 1:
        raise ValueError("known policy and positive learning-step index required")
    keys = (int(stream), int(problem_code), int(arm_seed),
            POLICY_CODES[policy], int(one_based_step))
    return {role: np.random.default_rng(np.random.SeedSequence([*keys, code]))
            for role, code in ACTION_ROLES.items()}


class _StandardizedG0Risk:
    """Expose the fitted continuous-G posterior as h_i=M_i/sigma_i.

    G0 uses one constant scale; G1 uses the fitted design-dependent scale
    field. Both keep that field fixed during a conditional fantasy update.
    """

    def __init__(self, model):
        self.model = model

    def predict(self, x, *, covariance=False):
        fitted = self.model.predict(x)
        h, cov_h, sigma = standardized_g0_moments(fitted)
        variance = np.diag(cov_h).copy()
        answer = {"probability": ndtr(h / np.sqrt(1. + variance)),
                  "latent_mean": h, "latent_variance": variance,
                  "noise_sd": sigma}
        if covariance:
            answer["covariance"] = cov_h
        return answer


def _history(rows, domain):
    stats = ReplicateStatistics()
    observations = []
    for expected, row in enumerate(rows, 1):
        if row["call"] != expected:
            raise ValueError("response history must contain consecutive physical calls")
        design = domain.validate_design(row["design"])
        y1, y2, g = row["response"]
        observation = Observation(design, (y1, y2), g)
        stats.update(observation)
        observations.append(observation)
    if stats.n_observations < 128:
        raise ValueError("the adaptive comparison starts after 128 shared responses")
    return stats, observations


def _prefix_stats(observations, calls):
    stats = ReplicateStatistics()
    for observation in observations[:calls]:
        stats.update(observation)
    return stats


def fit_prefix_objectives(stats, observations, domain):
    """Fit the current prefix with the search's fixed 128-response refit rhythm.

    Between refit points, reconstruct the model from the most recent anchor
    prefix and update its sufficient statistics using only the current prefix.
    """
    calls = stats.n_observations
    _, x, counts, means, sse, _ = _arrays(stats, domain)
    last_refit = 128 + 128*((calls-128)//128)
    if calls == last_refit:
        objectives = tuple(fit_objective(x, counts, means[:, j], sse[:, j],
                                         residual=True, ard=False) for j in range(2))
    else:
        anchor = _prefix_stats(observations, last_refit)
        _, anchor_x, anchor_n, anchor_mean, anchor_sse, _ = _arrays(anchor, domain)
        objectives = tuple(update_objective(
            fit_objective(anchor_x, anchor_n, anchor_mean[:, j], anchor_sse[:, j],
                          residual=True, ard=False),
            x, counts, means[:, j], sse[:, j], refit=False) for j in range(2))
    return objectives, last_refit


def _objective_area_fallback(proposal, predictions, objective_paths, reference,
                             scores, acquisition):
    """Use objective reference area only when every evaluated paired gain is zero."""
    if not scores or not all(row["paired_gain"] == 0. for row in scores):
        return None, acquisition
    if not np.any(np.all(objective_paths < reference, axis=2)):
        return None, acquisition
    widths = []
    for prediction, limit in zip(predictions, reference):
        mean = np.asarray(prediction["mean"])
        sd = np.sqrt(np.maximum(np.diag(prediction["covariance"]), 0.))
        width = np.maximum(limit - mean, 0.)
        positive = sd > 0.
        z = (limit - mean[positive]) / sd[positive]
        width[positive] = ((limit - mean[positive])*ndtr(z)
                           + sd[positive]*np.exp(-.5*z*z)/np.sqrt(2.*np.pi))
        widths.append(width)
    area = widths[0]*widths[1]
    if float(np.max(area)) == 0.:
        return None, acquisition
    index = int(np.argmax(area))
    return index, {**acquisition,
                   "acquisition": "all_zero_paired_objective_area",
                   "fallback_design": proposal.pool_designs[index],
                   "fallback_rule": "all_zero_paired_gain",
                   "fallback_triggered": True,
                   "selected_expected_single_point_objective_area": float(area[index])}


def _objective_reference_path_support(objective_paths, reference):
    hits = np.all(objective_paths < np.asarray(reference), axis=2)
    return {"paths_total": int(hits.shape[0]),
            "paths_with_any_candidate": int(np.count_nonzero(np.any(hits, axis=1))),
            "candidate_path_pairs": int(np.count_nonzero(hits)),
            "candidates_with_any_path": int(np.count_nonzero(np.any(hits, axis=0)))}


def choose_next_action(rows, domain, reference, policy, *, stream=20260930,
                       problem_code, arm_seed, settings=None,
                       proposal_builder=None, objective_area_fallback=False):
    """Fit a prefix and score one complete-vector new/repeat action.

    ``rows`` contains consecutive calls 1..128 for the common initialization,
    then this policy's own learning responses. It contains no future responses.
    The returned record is ready to save before the next simulator call.
    """
    if policy not in POLICY_CODES:
        raise ValueError("policy must be B, G0 or G1")
    settings = settings or AdaptiveStepSettings()
    started = perf_counter()
    stats, observations = _history(rows, domain)
    calls = stats.n_observations
    step = calls - 127
    rngs = action_rngs(stream, problem_code, arm_seed, policy, step)
    designs, x, counts, means, sse, violations = _arrays(stats, domain)
    objectives, last_objective_refit = fit_prefix_objectives(stats, observations, domain)
    if policy == "B":
        last_risk_selection = 128 + 8*((calls-128)//8)
        if calls == last_risk_selection:
            risk = fit_risk(x, counts, violations, residual=False)
        else:
            anchor = _prefix_stats(observations, last_risk_selection)
            _, anchor_x, anchor_n, _, _, anchor_violations = _arrays(anchor, domain)
            amplitude = fit_risk(anchor_x, anchor_n, anchor_violations,
                                 residual=False).diagnostics["selected_feature_amplitude"]
            risk = fit_risk(x, counts, violations, residual=False,
                            fixed_feature_amplitude=amplitude)
        risk_diagnostics = risk.diagnostics
    else:
        last_risk_selection = None
        response_designs = [observation.design for observation in observations]
        g_values = np.asarray([observation.constraint for observation in observations])
        response_x = np.asarray([domain.normalize(design) for design in response_designs])
        g0 = fit_constraint_risk(response_x, response_designs, g_values,
                                 residual=False, heteroscedastic=(policy == "G1"))
        risk = _StandardizedG0Risk(g0)
        risk_diagnostics = g0.diagnostics
    if not all(model.diagnostics["converged"] for model in objectives) or not risk_diagnostics["converged"]:
        raise RuntimeError("one or more prefix model fits did not converge")
    fit_seconds = perf_counter() - started

    proposal = (proposal_builder or propose_candidates)(
        domain, designs, means, violations/counts, objectives, risk, rngs["candidate"],
        alpha=.05, n_global=settings.global_proposals,
        n_guided=settings.guided_proposals, archive_cap=settings.archive_cap,
        n_paths=settings.search_paths, origin_rule="sample_min", weight_rule="standard",
        candidate_rule="coordinate", reference=reference,
        max_selected=settings.max_selected,
        validation_replications=settings.validation_replications, delta=settings.delta)
    x_pool = proposal.normalized
    objective_predictions = [model.predict(x_pool) for model in objectives]
    risk_prediction = risk.predict(x_pool, covariance=True)
    objective_means = np.column_stack([row["mean"] for row in objective_predictions])
    observed = np.asarray([point in stats.by_design for point in proposal.pool_designs])
    parameters = dict(
        objective_means=objective_means,
        objective_covariances=np.stack([row["covariance"] for row in objective_predictions]),
        noise_variances=np.column_stack([row["noise_variance"] for row in objective_predictions]),
        risk_mean=risk_prediction["latent_mean"],
        risk_covariance=risk_prediction["covariance"], reference=reference)
    terminal = dict(max_selected=settings.max_selected,
                    n_validation=settings.validation_replications,
                    alpha=.05, delta=settings.delta)
    selection_draws = {
        "base_objectives": np.stack([
            _draw_paths(objective_means[:, j], parameters["objective_covariances"][j],
                        rngs["selection"], settings.selection_paths)
            for j in range(2)], axis=2),
        "base_risk": _draw_paths(parameters["risk_mean"], parameters["risk_covariance"],
                                 rngs["selection"], settings.selection_paths),
        "objective_auxiliary": rngs["selection"].standard_normal((settings.selection_paths, 2)),
        "risk_auxiliary": rngs["selection"].standard_normal(settings.selection_paths),
        "risk_truncation_uniforms": rngs["selection"].random(settings.selection_paths),
    }
    objective_reference_support = _objective_reference_path_support(
        selection_draws["base_objectives"], reference)
    support = terminal_leave_one_out_support(
        selection_draws["base_objectives"], ndtr(selection_draws["base_risk"]),
        reference, terminal_selector=greedy_terminal_selection_active, **terminal)
    actions = choose_actions(x_pool, objective_means, risk_prediction["probability"],
                             observed, alpha=.05, terminal_support=support)
    action_indices = np.asarray([row["action_index"] for row in actions], dtype=int)
    parameters["action_indices"] = action_indices
    candidate_seconds = perf_counter() - started - fit_seconds
    if policy == "B":
        selection = conditional_path_kg(
            **parameters, rng=rngs["selection"], fantasy_rng=rngs["fantasy"],
            n_paths=settings.selection_paths, n_fantasies=settings.fantasies,
            set_scoring="explicit", terminal_selector=greedy_terminal_selection_active,
            selection_draws=selection_draws, **terminal)
    else:
        selection = continuous_path_kg(
            **parameters, selection_rng=rngs["selection"],
            fantasy_rng=rngs["fantasy"], sigma=risk_prediction["noise_sd"],
            n_paths=settings.selection_paths, n_fantasies=settings.fantasies,
            selection_draws=selection_draws, **terminal)
    labels = {row["action_index"]: row["type"] for row in actions}
    for row in selection["actions"]:
        row["type"] = labels[row["action_index"]]
    selection = (augment_with_incumbent(selection) if policy == "B"
                 else augment_continuous_with_incumbent(selection))
    selection_seconds = perf_counter() - started - fit_seconds - candidate_seconds
    if policy == "B":
        evaluation = evaluate_policy_prefixes(
            **parameters, saved_calculation={**selection,
                                              "actions_ranked": selection["actions"]},
            rng=rngs["evaluation"], prefixes=(settings.fantasies,),
            n_paths=settings.evaluation_paths, **terminal)
        scores = evaluation["prefixes"][0]["actions_ranked"]
        evaluation_gap = evaluation["prefixes"][0]["rankings"]["paired_gain"]["top_gap_paired_mcse"]
    else:
        evaluation = evaluate_continuous_sets(
            **parameters, saved=selection, rng=rngs["evaluation"],
            sigma=risk_prediction["noise_sd"], n_paths=settings.evaluation_paths,
            **terminal)
        scores = evaluation["actions"]
        evaluation_gap = evaluation["top_gap_paired_mcse"]
    kg_winner = min(scores, key=lambda row: (-row["paired_gain"], row["action_index"]))
    index, acquisition = _choose_scored_action(
        proposal, selection, int(kg_winner["action_index"]), False,
        evaluated_actions=scores, all_zero_paired_fallback=True)
    if objective_area_fallback:
        area_index, acquisition = _objective_area_fallback(
            proposal, objective_predictions, selection_draws["base_objectives"],
            reference, scores, acquisition)
        if area_index is not None:
            index = area_index
    latent_variance = max(float(risk_prediction["latent_variance"][index]), 0.)
    latent_mean = float(risk_prediction["latent_mean"][index])
    safety = (float(ndtr((ndtri(.05) - latent_mean) / np.sqrt(latent_variance)))
              if latent_variance > 0 else float(latent_mean <= ndtri(.05)))
    scored = [{"action_index": int(row["action_index"]),
               "design": list(proposal.pool_designs[row["action_index"]]),
               "type": row["type"], "paired_gain": float(row["paired_gain"]),
               "paired_gain_standard_error": float(row["paired_gain_standard_error"]),
               "kg": float(row["kg"]),
               "kg_standard_error": float(row["kg_standard_error"])} for row in scores]
    record = {
        "policy": policy, "response_stream": int(stream), "problem_code": int(problem_code),
        "arm_seed": int(arm_seed), "learning_step": step, "calls_before": calls,
        "selected_design": list(proposal.pool_designs[index]),
        "selected_type": "repeat" if observed[index] else "new",
        "selected_pool_index": index, "selected_predictive_violation_probability":
            float(risk_prediction["probability"][index]),
        "selected_model_conditional_safety_probability": safety,
        "candidate_pool": [list(point) for point in proposal.pool_designs],
        "candidate_diagnostics": proposal.diagnostics, "actions": actions,
        "terminal_support": support, "acquisition": acquisition,
        "objective_reference_path_support": objective_reference_support,
        "independent_action_scores": scored,
        "evaluation_top_gap_paired_mcse": evaluation_gap,
        "evaluation_standard_error_scope": (
            "independent evaluation paths conditional on saved fantasies and sets"),
        "selection_baseline_utility": float(selection["baseline_utility"]),
        "independent_baseline_utility": float(evaluation["baseline_utility"]),
        "risk_training_responses": calls,
        "model_diagnostics": {"objectives": [model.diagnostics for model in objectives],
                              "risk": risk_diagnostics},
        "settings": asdict(settings), "action_rng_roles": ACTION_ROLES,
        "model_refit_calls": {"objectives": last_objective_refit,
                              "risk_amplitude": last_risk_selection},
        "seconds": {"fit": fit_seconds, "candidate": candidate_seconds,
                    "selection": selection_seconds,
                    "evaluation": perf_counter()-started-fit_seconds-candidate_seconds-selection_seconds},
    }
    if policy == "G1":
        record["constraint_fantasy_noise_field"] = "fixed_at_prefix_fit"
    return json.loads(json.dumps(record, ensure_ascii=False, default=_json))


def prepare_first_decisions(shared_dir, output_root, domain, reference, *,
                            problem_code, arm_seed, settings=None):
    """Save both call-129 decisions before either policy receives a new response."""
    shared_dir, output_root = Path(shared_dir), Path(output_root)
    rows = [json.loads(line) for line in
            (shared_dir / "responses.jsonl").read_text(encoding="utf-8").splitlines()]
    if len(rows) != 128:
        raise ValueError("first-step decisions require exactly 128 shared responses")
    policies = ("B", "G0")
    destinations = {policy: output_root / policy / "decision_129.json"
                    for policy in policies}
    if any(path.exists() for path in destinations.values()):
        raise FileExistsError("a first-step decision is already saved")
    decisions = {policy: choose_next_action(
        rows, domain, reference, policy, problem_code=problem_code,
        arm_seed=arm_seed, settings=settings) for policy in policies}
    for policy, path in destinations.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8") as stream:
            json.dump(decisions[policy], stream, ensure_ascii=False, indent=2)
            stream.write("\n")
    return decisions


def main():
    from .tan_benchmarks import TanBenchmark

    parser = argparse.ArgumentParser(description="Save first B and G0 decisions without simulation")
    parser.add_argument("--shared", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--problem", choices=("RZDT1", "RZDT2", "RZDT5"), required=True)
    parser.add_argument("--arm-seed", type=int, required=True)
    parser.add_argument("--reference", type=float, nargs=2, required=True)
    args = parser.parse_args()
    decisions = prepare_first_decisions(
        args.shared, args.output_root, TanBenchmark(args.problem).domain, args.reference,
        problem_code={"RZDT1": 1, "RZDT2": 2, "RZDT5": 5}[args.problem],
        arm_seed=args.arm_seed)
    print(json.dumps({policy: {"selected_design": row["selected_design"],
                               "selected_type": row["selected_type"],
                               "pool_size": len(row["candidate_pool"])}
                      for policy, row in decisions.items()}), flush=True)


if __name__ == "__main__":
    main()
