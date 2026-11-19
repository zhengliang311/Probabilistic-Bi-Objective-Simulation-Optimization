"""Resumable single-response KG learning, with simulation calls kept explicit."""

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.special import ndtr, ndtri

from .candidates import draw_joint, propose_candidates
from .conditional_knowledge_gradient import _draw_paths, conditional_path_kg
from .diagnose_knowledge_gradient import choose_actions, terminal_leave_one_out_support
from .fixed_search import _arrays, _json, write_json
from .incumbent_policy import augment_with_incumbent
from .objective_models import fit_objective, update_objective
from .prefix_utility_evaluation import evaluate_policy_prefixes
from .problem import EvaluationBudget, Observation
from .risk_model import fit_risk
from .statistics import ReplicateStatistics
from .terminal import greedy_terminal_selection
from .terminal_archive import replace_terminal_archive


STREAM_ROLES = ("initial_design", "initial_response", "learning", "validation",
                "candidate", "selection", "fantasy", "evaluation", "terminal")


@dataclass(frozen=True)
class SequentialKGConfig:
    total_calls: int = 8192
    initial_designs: int = 16
    initial_replications: int = 8
    max_selected: int = 8
    validation_replications: int = 512
    delta: float = .05
    objective_refit_every: int = 128
    risk_amplitude_every: int = 8
    global_proposals: int = 64
    guided_proposals: int = 192
    archive_cap: int = 256
    search_paths: int = 4
    selection_paths: int = 128
    fantasies: int = 8
    evaluation_paths: int = 2048
    ard: bool = False
    zero_utility_fallback: bool = False
    all_zero_paired_fallback: bool = False
    kg_numeric_rule: str = "legacy"
    candidate_rule: str = "baseline"
    shortlist_rule: str = "baseline"
    action_allocation_rule: str = "baseline"

    @property
    def initialization_calls(self):
        return self.initial_designs * self.initial_replications

    @property
    def learning_calls(self):
        return self.total_calls - self.max_selected * self.validation_replications

    def __post_init__(self):
        if self.kg_numeric_rule not in ("legacy", "explicit_active"):
            raise ValueError("kg_numeric_rule must be legacy or explicit_active")
        if self.candidate_rule not in ("baseline", "coordinate"):
            raise ValueError("candidate_rule must be baseline or coordinate")
        if self.shortlist_rule not in ("baseline", "terminal_support"):
            raise ValueError("shortlist_rule must be baseline or terminal_support")
        if self.action_allocation_rule not in ("baseline", "periodic_lcb_c16",
                                               "periodic_lcb_c16_feasible"):
            raise ValueError("action_allocation_rule must be baseline, periodic_lcb_c16, "
                             "or periodic_lcb_c16_feasible")
        if self.zero_utility_fallback and self.all_zero_paired_fallback:
            raise ValueError("fallback rules are mutually exclusive")
        if (self.initial_replications < 2 or self.initial_designs < 2
                or self.initialization_calls >= self.learning_calls
                or min(self.objective_refit_every, self.risk_amplitude_every) < 1):
            raise ValueError("initialization and scheduled single-response learning must fit the budget")


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _choose_scored_action(proposal, selected, kg_winner, fallback_enabled, *,
                          evaluated_actions=None, all_zero_paired_fallback=False):
    posterior_values = [value for row in selected["actions"] for value in row["posterior_utilities"]]
    plateau = selected["baseline_utility"] == 0. and all(value == 0. for value in posterior_values)
    paired_values = [row["paired_gain"] for row in evaluated_actions] if evaluated_actions is not None else []
    all_paired_zero = bool(paired_values) and all(value == 0. for value in paired_values)
    winner, acquisition = int(kg_winner), "knowledge_gradient"
    fallback_design = None
    triggered = (fallback_enabled and plateau) or (all_zero_paired_fallback and all_paired_zero)
    if triggered and proposal.selected_design is not None:
        fallback_design = proposal.selected_design
        winner = proposal.pool_designs.index(fallback_design)
        acquisition = "all_zero_paired_scalarization" if all_zero_paired_fallback else "zero_utility_scalarization"
    return winner, {
        "acquisition": acquisition, "kg_selected_design": proposal.pool_designs[kg_winner],
        "fallback_design": fallback_design,
        "fallback_rule": "all_zero_paired_gain" if all_zero_paired_fallback else "zero_utility" if fallback_enabled else None,
        "fallback_triggered": fallback_design is not None,
        "all_zero_paired_evidence": {
            "action_count": len(paired_values), "all_paired_gains_exactly_zero": all_paired_zero,
            "paired_gain_min": min(paired_values) if paired_values else None,
            "paired_gain_max": max(paired_values) if paired_values else None,
        },
        "zero_utility_evidence": {
            "baseline_utility": selected["baseline_utility"],
            "all_posterior_utilities_exactly_zero": all(value == 0. for value in posterior_values),
            "posterior_utility_min": min(posterior_values), "posterior_utility_max": max(posterior_values),
        },
    }


def _periodic_lcb_action(proposal, objectives, learning_step, candidate_indices=None):
    """Select a fresh full-pool design by alternating objective-tail exploration."""
    indices = np.asarray(proposal.new_indices if candidate_indices is None else candidate_indices,
                         dtype=int)
    x = proposal.normalized[indices]
    predictions = [model.predict(x) for model in objectives]
    lcb = np.column_stack([
        row["mean"] - np.sqrt(np.maximum(row["latent_variance"], 0.))
        for row in predictions])
    primary = (learning_step // 4 - 1) % 2
    secondary = 1 - primary
    top = sorted(range(len(indices)), key=lambda i: (lcb[i, primary], indices[i]))[:16]
    chosen = min(top, key=lambda i: (lcb[i, secondary], indices[i]))
    winner = int(indices[chosen])
    return winner, {
        "primary_objective": primary + 1, "new_pool_designs": len(proposal.new_indices),
        "top_count": len(top),
        "top_primary": [{"pool_index": int(indices[i]), "design": proposal.pool_designs[indices[i]],
                         "objective_lcb": lcb[i].tolist()} for i in top],
        "selected_pool_index": winner, "selected_design": proposal.pool_designs[winner],
        "selected_objective_lcb": lcb[chosen].tolist(),
    }


def _posterior_risk_feasibility(prediction, alpha):
    """Posterior probability that the latent violation probability is at most alpha."""
    mean = np.asarray(prediction["latent_mean"], dtype=float)
    variance = np.maximum(np.asarray(prediction["latent_variance"], dtype=float), 0.)
    threshold = ndtri(alpha)
    probability = np.empty_like(mean)
    uncertain = variance > 0.
    probability[uncertain] = ndtr((threshold - mean[uncertain]) /
                                  np.sqrt(variance[uncertain]))
    probability[~uncertain] = (mean[~uncertain] <= threshold).astype(float)
    return probability


def _risk_aware_periodic_lcb_action(proposal, objectives, risk, learning_step, alpha,
                                    original_index):
    prediction = risk.predict(proposal.normalized)
    risk_feasibility = _posterior_risk_feasibility(prediction, alpha)
    eligible = np.asarray(proposal.new_indices, dtype=int)
    eligible = eligible[risk_feasibility[eligible] >= .5]
    if len(eligible):
        index, allocation = _periodic_lcb_action(proposal, objectives, learning_step,
                                                  candidate_indices=eligible)
    else:
        index = int(original_index)
        allocation = {
            "primary_objective": (learning_step // 4 - 1) % 2 + 1,
            "new_pool_designs": len(proposal.new_indices), "top_count": 0,
            "top_primary": [], "selected_pool_index": index,
            "selected_design": proposal.pool_designs[index], "selected_objective_lcb": None,
        }
    return index, {
        **allocation, "eligible_new_designs": len(eligible),
        "risk_screen_fallback": not bool(len(eligible)),
        "selected_risk_feasibility_probability": float(risk_feasibility[index]),
        "selected_predicted_violation_probability": float(prediction["probability"][index]),
    }


def _score_pool(proposal, objectives, risk, observed, rngs, reference, config, alpha):
    prediction_started = perf_counter()
    x = proposal.normalized
    predictions = [model.predict(x) for model in objectives]
    probability = risk.predict(x, covariance=True)
    means = np.column_stack([row["mean"] for row in predictions])
    observed_flags = np.asarray([point in observed for point in proposal.pool_designs])
    selection_draws, support = None, None
    numeric_settings = {}
    if config.kg_numeric_rule == "explicit_active":
        from .terminal import greedy_terminal_selection_active
        numeric_settings = dict(set_scoring="explicit", terminal_selector=greedy_terminal_selection_active)
    if config.shortlist_rule == "terminal_support":
        covariances = np.stack([row["covariance"] for row in predictions])
        selection_rng = rngs["selection"]
        count = config.selection_paths
        selection_draws = {
            "base_objectives": np.stack([
                _draw_paths(means[:, j], covariances[j], selection_rng, count)
                for j in range(2)], axis=2),
            "base_risk": _draw_paths(probability["latent_mean"], probability["covariance"],
                                     selection_rng, count),
            "objective_auxiliary": selection_rng.standard_normal((count, 2)),
            "risk_auxiliary": selection_rng.standard_normal(count),
            "risk_truncation_uniforms": selection_rng.random(count),
        }
        support = terminal_leave_one_out_support(
            selection_draws["base_objectives"], ndtr(selection_draws["base_risk"]),
            reference, max_selected=config.max_selected,
            n_validation=config.validation_replications, alpha=alpha, delta=config.delta,
            terminal_selector=numeric_settings.get("terminal_selector"))
    actions = choose_actions(x, means, probability["probability"], observed_flags,
                             alpha=alpha, terminal_support=support)
    parameters = dict(
        objective_means=means, objective_covariances=np.stack([row["covariance"] for row in predictions]),
        noise_variances=np.column_stack([row["noise_variance"] for row in predictions]),
        risk_mean=probability["latent_mean"], risk_covariance=probability["covariance"],
        action_indices=np.asarray([row["action_index"] for row in actions]), reference=reference)
    pool_prediction_seconds = perf_counter() - prediction_started
    settings = dict(max_selected=config.max_selected, n_validation=config.validation_replications,
                    alpha=alpha, delta=config.delta)
    if selection_draws is not None:
        numeric_settings["selection_draws"] = selection_draws
    selected = conditional_path_kg(
        **parameters, rng=rngs["selection"], fantasy_rng=rngs["fantasy"],
        n_paths=config.selection_paths, n_fantasies=config.fantasies, **settings, **numeric_settings)
    labels = {row["action_index"]: row["type"] for row in actions}
    for row in selected["actions"]:
        row["type"] = labels[row["action_index"]]
    selected = augment_with_incumbent(selected)
    saved = {**{key: value for key, value in selected.items() if key != "actions"},
             "actions_ranked": selected["actions"]}
    evaluated = evaluate_policy_prefixes(
        **parameters, saved_calculation=saved, rng=rngs["evaluation"], prefixes=(config.fantasies,),
        n_paths=config.evaluation_paths, **settings)
    prefix = evaluated["prefixes"][0]
    kg_winner = prefix["rankings"]["paired_gain"]["leading_action"]
    winner, acquisition = _choose_scored_action(
        proposal, selected, kg_winner, config.zero_utility_fallback,
        evaluated_actions=prefix["actions_ranked"], all_zero_paired_fallback=config.all_zero_paired_fallback)
    retained_fields = ("action_index", "type", "kg", "kg_standard_error", "paired_gain",
                       "paired_gain_standard_error", "paired_gain_conditional_outer_mcse")
    scores = [{**{key: row[key] for key in retained_fields}, "design": proposal.pool_designs[row["action_index"]]}
              for row in prefix["actions_ranked"]]
    return int(winner), {
        **acquisition,
        **({"terminal_support": support} if support is not None else {}),
        "actions": scores, "rankings": prefix["rankings"],
        "selection_seconds": selected["total_seconds"], "evaluation_seconds": evaluated["total_seconds"],
        "pool_prediction_seconds": pool_prediction_seconds,
        "posterior_terminal_solves": selected["posterior_terminal_solves"],
        "incumbent_replacements": selected["incumbent_replacements"],
    }


def _update_models(stats, domain, config, calls, previous=None, fixed_risk_amplitude=None):
    designs, x, counts, means, sse, violations = _arrays(stats, domain)
    full = previous is None or calls % config.objective_refit_every == 0
    objectives = tuple(
        fit_objective(x, counts, means[:, j], sse[:, j], residual=True, ard=config.ard)
        if previous is None else update_objective(previous[0][j], x, counts, means[:, j], sse[:, j], refit=full)
        for j in range(2))
    reselect_risk = previous is None or calls % config.risk_amplitude_every == 0
    amplitude = fixed_risk_amplitude
    if amplitude is None and not reselect_risk:
        amplitude = previous[1].diagnostics["selected_feature_amplitude"]
    risk = fit_risk(x, counts, violations, residual=False, fixed_feature_amplitude=amplitude)
    if not all(model.diagnostics["converged"] for model in (*objectives, risk)):
        raise RuntimeError("model fit did not converge; response retained for continuation")
    return (objectives, risk), dict(calls=calls, objective_full_refit=full,
                                   risk_amplitude_reselected=amplitude is None,
                                   objectives=[model.diagnostics for model in objectives], risk=risk.diagnostics)


def run_sequential_kg(spec, simulator_factory, reference, output, *, config=None, seed=2026092611,
                      max_new_learning_calls=8, resume=False, metadata=None, action_scorer=None):
    """Advance a learning run; a finite stop never performs terminal validation.

    simulator_factory(rng) returns the opaque vector simulator. Separate RNGs
    serve initialization, learning and validation. Checkpoints contain only
    counters, small model diagnostics and RNG states; responses stay in JSONL.
    The first pilot stops during learning. Reaching the reserved validation
    boundary records learning_complete without making a final recommendation.
    """
    config = config or SequentialKGConfig()
    output = Path(output)
    if resume:
        protocol = _read(output / "protocol.json")
        if SequentialKGConfig(**protocol["config"]) != config or protocol["seed"] != seed:
            raise ValueError("continuation must retain original configuration and seed")
        if ([list(axis) for axis in spec.domain.levels] != protocol["domain_levels"]
                or spec.max_violation_probability != protocol["alpha"]
                or list(reference) != protocol["reference"]
                or (metadata or {}) != protocol["metadata"]):
            raise ValueError("continuation must retain the original problem and reference")
        if (output / "selection.json").exists():
            raise ValueError("terminal selection is already fixed; use finalize_sequential_kg to continue validation")
    else:
        output.mkdir(parents=True, exist_ok=False)
        write_json(output / "protocol.json", {
            "config": asdict(config), "seed": seed, "metadata": metadata or {},
            "reference": reference, "domain_levels": [list(axis) for axis in spec.domain.levels],
            "alpha": spec.max_violation_probability, "stream_roles": STREAM_ROLES,
            "candidate_configuration": "sample_min origin, standard weights; predicted_front reserved for final terminal pool",
            "purpose": "single-response learning and continuation pilot; no final-set validation before completed learning",
        })
    rngs = {name: np.random.default_rng(child) for name, child in
            zip(STREAM_ROLES, np.random.SeedSequence(seed).spawn(len(STREAM_ROLES)))}
    budget = EvaluationBudget(config.total_calls, simulator_factory(rngs["initial_response"]), spec)
    stats, anchor_stats = ReplicateStatistics(), ReplicateStatistics()
    model_state, last_model, last_refit = None, None, config.initialization_calls
    prior_seconds, checkpoint = 0., None
    started = perf_counter()
    if resume:
        checkpoint = _read(output / "checkpoint.json")
        if (output / "failure.json").exists() and _read(output / "failure.json")["attempted"] > checkpoint["attempted"]:
            raise ValueError("an uncheckpointed physical attempt must be reconciled before continuation")
        for name, state in checkpoint["rng_states"].items():
            rngs[name].bit_generator.state = state
        for name in ("attempted", "completed", "phase_attempted", "phase_completed"):
            setattr(budget, name, checkpoint[name])
        if budget.attempted != budget.completed:
            raise ValueError("a failed physical call needs diagnosis before continuing")
        prior_seconds = checkpoint["wall_seconds"]
        last_refit = checkpoint["last_objective_refit_calls"]
        if checkpoint["stage"] == "response_saved" and budget.completed % config.objective_refit_every == 0:
            last_refit = budget.completed
        with (output / "events.jsonl").open(encoding="utf-8") as stream:
            pending_decision = None
            for line in stream:
                row = json.loads(line)
                if row["event"] == "decision":
                    if pending_decision is not None:
                        raise ValueError("an unfinished physical decision must be reconciled before continuation")
                    pending_decision = row
                elif row["event"] == "responses":
                    for first, second, constraint in row["values"]:
                        observation = Observation(tuple(row["design"]), (first, second), constraint)
                        stats.update(observation)
                        if stats.n_observations <= last_refit:
                            anchor_stats.update(observation)
                    pending_decision = None
        if pending_decision is not None:
            raise ValueError("an unfinished physical decision must be reconciled before continuation")
        if stats.n_observations != budget.completed:
            raise ValueError("resume requires the exact checkpointed physical-response history")
        if budget.completed >= config.initialization_calls:
            _, ax, ac, am, ass, _ = _arrays(anchor_stats, spec.domain)
            objectives = tuple(fit_objective(ax, ac, am[:, j], ass[:, j], residual=True, ard=config.ard)
                               for j in range(2))
            _, x, counts, means, sse, violations = _arrays(stats, spec.domain)
            if budget.completed > last_refit:
                objectives = tuple(update_objective(previous, x, counts, means[:, j], sse[:, j], refit=False)
                                   for j, previous in enumerate(objectives))
            previous_diagnostics = checkpoint["last_model"]
            reselect = (previous_diagnostics is None or
                        (checkpoint["stage"] == "response_saved" and budget.completed % config.risk_amplitude_every == 0))
            amplitude = None if reselect else previous_diagnostics["risk"]["selected_feature_amplitude"]
            risk = fit_risk(x, counts, violations, residual=False, fixed_feature_amplitude=amplitude)
            if not all(model.diagnostics["converged"] for model in (*objectives, risk)):
                raise RuntimeError("continuation model reconstruction did not converge")
            model_state = (objectives, risk)
            last_model = dict(calls=budget.completed, objective_full_refit=budget.completed == last_refit,
                              risk_amplitude_reselected=reselect,
                              objectives=[model.diagnostics for model in objectives], risk=risk.diagnostics)
    budget.simulator = simulator_factory(rngs["learning"] if resume else rngs["initial_response"])
    scorer = action_scorer or _score_pool
    invocation_calls = 0
    with (output / "events.jsonl").open("a" if resume else "x", encoding="utf-8") as stream:
        def event(kind, **data):
            stream.write(json.dumps({"event": kind, **data}, ensure_ascii=False, default=_json) + "\n")
            stream.flush()

        def save_checkpoint(stage):
            value = {
                "stage": stage, "attempted": budget.attempted, "completed": budget.completed,
                "phase_attempted": budget.phase_attempted, "phase_completed": budget.phase_completed,
                "last_objective_refit_calls": last_refit, "last_model": last_model,
                "rng_states": {name: rng.bit_generator.state for name, rng in rngs.items()},
                "wall_seconds": prior_seconds + perf_counter() - started,
            }
            temporary = output / "checkpoint.tmp.json"
            write_json(temporary, value)
            temporary.replace(output / "checkpoint.json")

        def response(point, phase):
            event("decision", phase=phase, design=point, replications=1, calls_before=budget.attempted)
            observation = budget.evaluate(point, phase)
            stats.update(observation)
            event("responses", phase=phase, design=point,
                  values=[[*observation.objectives, observation.constraint]],
                  attempted=budget.attempted, completed=budget.completed)

        try:
            if model_state is None:
                budget.simulator = simulator_factory(rngs["initial_response"])
                while budget.completed < config.initialization_calls:
                    partial = [point for point, values in stats.by_design.items() if values.n < config.initial_replications]
                    if partial:
                        point = partial[0]
                    else:
                        point = spec.domain.sample(rngs["initial_design"])
                        if point in stats.by_design:
                            continue
                    remaining = config.initial_replications - (stats.by_design[point].n if point in stats.by_design else 0)
                    for _ in range(remaining):
                        response(point, "initialization")
                        save_checkpoint("initializing")
                save_checkpoint("response_saved")
                model_started = perf_counter()
                model_state, last_model = _update_models(stats, spec.domain, config, budget.completed)
                event("model", model_update_seconds=perf_counter() - model_started, **last_model)
                save_checkpoint("ready")
                budget.simulator = simulator_factory(rngs["learning"])
            else:
                event("resumed", calls=budget.completed, stage=checkpoint["stage"])
                save_checkpoint("ready")
            while budget.completed < config.learning_calls and (
                    max_new_learning_calls is None or invocation_calls < max_new_learning_calls):
                step_started = perf_counter()
                designs, _, counts, means, _, violations = _arrays(stats, spec.domain)
                objectives, risk = model_state
                candidate_started = perf_counter()
                proposal = propose_candidates(
                    spec.domain, designs, means, violations / counts, objectives, risk, rngs["candidate"],
                    alpha=spec.max_violation_probability, n_global=config.global_proposals,
                    n_guided=config.guided_proposals, archive_cap=config.archive_cap,
                    n_paths=config.search_paths, origin_rule="sample_min", weight_rule="standard",
                    candidate_rule=config.candidate_rule, reference=reference,
                    max_selected=config.max_selected,
                    validation_replications=config.validation_replications, delta=config.delta)
                event("candidate", calls=budget.completed,
                      candidate_seconds=perf_counter() - candidate_started, **proposal.diagnostics)
                index, scores = scorer(proposal, objectives, risk, set(designs), rngs, reference,
                                       config, spec.max_violation_probability)
                learning_step = budget.completed - config.initialization_calls + 1
                if (config.action_allocation_rule in ("periodic_lcb_c16",
                                                      "periodic_lcb_c16_feasible")
                        and learning_step % 4 == 0):
                    original_index = index
                    if config.action_allocation_rule == "periodic_lcb_c16_feasible":
                        index, allocation = _risk_aware_periodic_lcb_action(
                            proposal, objectives, risk, learning_step,
                            spec.max_violation_probability, original_index)
                    else:
                        index, allocation = _periodic_lcb_action(
                            proposal, objectives, learning_step)
                    scores = {**scores,
                              "acquisition": (scores.get("acquisition", "knowledge_gradient")
                                              if allocation.get("risk_screen_fallback")
                                              else config.action_allocation_rule),
                              "periodic_lcb_allocation": {
                                  **allocation,
                                  "action_changed": index != original_index,
                                  "original_action_design": proposal.pool_designs[original_index],
                                  "original_kg_design": scores.get("kg_selected_design"),
                                  "original_acquisition": scores.get("acquisition", "knowledge_gradient"),
                              }}
                point = proposal.pool_designs[index]
                event("action_scores", calls=budget.completed, selected_design=point,
                      selected_type="repeat" if point in stats.by_design else "new",
                      kg_numeric_rule=config.kg_numeric_rule, **scores)
                response(point, "learning")
                invocation_calls += 1
                save_checkpoint("response_saved")
                model_started = perf_counter()
                model_state, last_model = _update_models(stats, spec.domain, config, budget.completed, model_state)
                if last_model["objective_full_refit"]:
                    last_refit = budget.completed
                event("model", model_update_seconds=perf_counter() - model_started, **last_model)
                save_checkpoint("ready")
                print(json.dumps({"output": output.name, "learning_calls_this_invocation": invocation_calls,
                                  "total_physical_calls": budget.completed, "step_seconds": perf_counter() - step_started,
                                  "selected_type": "repeat" if point in designs else "new"}), flush=True)
            summary = {
                "status": "learning_complete" if budget.completed == config.learning_calls else "paused_learning",
                "attempted": budget.attempted, "completed": budget.completed,
                "phase_attempted": budget.phase_attempted, "new_learning_calls_this_invocation": invocation_calls,
                "learning_designs": stats.n_designs, "validation_calls": 0,
                "remaining_learning_calls": config.learning_calls - budget.completed,
                "reserved_validation_calls": config.max_selected * config.validation_replications,
                "wall_seconds": prior_seconds + perf_counter() - started,
                "interpretation": "Learning-only executor state; no final shortlist, validation or optimization quality result yet.",
            }
            write_json(output / "summary.json", summary)
            return summary
        except Exception as error:
            write_json(output / "failure.json", {
                "error": f"{type(error).__name__}: {error}", "attempted": budget.attempted,
                "completed": budget.completed, "phase_attempted": budget.phase_attempted,
                "response_retained": stats.n_observations == budget.completed,
            })
            raise


def finalize_sequential_kg(spec, simulator_factory, output, *, max_new_validation_calls=None):
    """Fix the terminal set after completed learning, then resume independent validation.

    The protocol supplies the original budget and settings. Each validation
    response includes its post-response RNG state, so a saved response can be
    recovered even if checkpoint writing subsequently fails. An unresolved
    physical attempt is never silently replayed.
    """
    started = perf_counter()
    output = Path(output)
    protocol, checkpoint = _read(output / "protocol.json"), _read(output / "checkpoint.json")
    config = SequentialKGConfig(**protocol["config"])
    selection_path = output / "selection.json"
    if max_new_validation_calls is not None and max_new_validation_calls < 0:
        raise ValueError("validation call limit must be nonnegative")
    if ([list(axis) for axis in spec.domain.levels] != protocol["domain_levels"]
            or spec.max_violation_probability != protocol["alpha"]):
        raise ValueError("finalization must retain the learning problem specification")
    if not selection_path.exists() and (checkpoint["stage"] != "ready"
                                        or checkpoint["completed"] != config.learning_calls):
        raise ValueError("terminal selection requires completed learning and a ready checkpoint")
    events = [json.loads(line) for line in (output / "events.jsonl").read_text(encoding="utf-8").splitlines()]
    learning, anchor, validation = ReplicateStatistics(), ReplicateStatistics(), ReplicateStatistics()
    phase_counts, pending, last_response = {}, None, None
    for row in events:
        if row["event"] == "decision":
            if pending is not None:
                raise ValueError("unfinished physical decision must be reconciled before finalization")
            pending = row
        elif row["event"] == "responses":
            for first, second, constraint in row["values"]:
                observation = Observation(tuple(row["design"]), (first, second), constraint)
                if row["phase"] == "validation":
                    validation.update(observation)
                elif row["phase"] in ("initialization", "learning"):
                    learning.update(observation)
                    if learning.n_observations <= checkpoint["last_objective_refit_calls"]:
                        anchor.update(observation)
                phase_counts[row["phase"]] = phase_counts.get(row["phase"], 0) + 1
            pending, last_response = None, row
    if pending is not None:
        raise ValueError("unfinished physical decision must be reconciled before finalization")
    if learning.n_observations != config.learning_calls:
        raise ValueError("terminal selection requires the complete learning response history")
    completed = learning.n_observations + validation.n_observations
    if ((output / "failure.json").exists()
            and _read(output / "failure.json")["attempted"] > completed):
        raise ValueError("a failed physical attempt must be reconciled before finalization")
    if checkpoint["attempted"] != checkpoint["completed"] or checkpoint["completed"] > completed:
        raise ValueError("checkpoint and retained physical responses disagree")
    rngs = {name: np.random.default_rng() for name in STREAM_ROLES}
    for name, state in checkpoint["rng_states"].items():
        rngs[name].bit_generator.state = state
    if completed > checkpoint["completed"]:
        if last_response["phase"] != "validation" or "validation_rng_state" not in last_response:
            raise ValueError("a newer response lacks the validation RNG state required for continuation")
        rngs["validation"].bit_generator.state = last_response["validation_rng_state"]
    prior_seconds = checkpoint["wall_seconds"]
    invocation_calls = 0
    budget = None

    with (output / "events.jsonl").open("a", encoding="utf-8") as stream:
        def event(kind, **data):
            stream.write(json.dumps({"event": kind, **data}, ensure_ascii=False, default=_json) + "\n")
            stream.flush()

        def save(stage):
            value = {**checkpoint, "stage": stage,
                     "attempted": completed if budget is None else budget.attempted,
                     "completed": completed if budget is None else budget.completed,
                     "phase_attempted": phase_counts if budget is None else budget.phase_attempted,
                     "phase_completed": phase_counts if budget is None else budget.phase_completed,
                     "rng_states": {name: rng.bit_generator.state for name, rng in rngs.items()},
                     "wall_seconds": prior_seconds + perf_counter() - started}
            temporary = output / "checkpoint.tmp.json"
            write_json(temporary, value)
            temporary.replace(output / "checkpoint.json")

        try:
            if selection_path.exists():
                selection = _read(selection_path)
                for name, state in selection["rng_states_after_selection"].items():
                    rngs[name].bit_generator.state = state
            else:
                _, ax, ac, am, ass, _ = _arrays(anchor, spec.domain)
                objectives = tuple(fit_objective(ax, ac, am[:, j], ass[:, j], residual=True, ard=config.ard)
                                   for j in range(2))
                designs, x, counts, means, sse, violations = _arrays(learning, spec.domain)
                if learning.n_observations > checkpoint["last_objective_refit_calls"]:
                    objectives = tuple(update_objective(model, x, counts, means[:, j], sse[:, j], refit=False)
                                       for j, model in enumerate(objectives))
                risk = fit_risk(x, counts, violations, residual=False, fixed_feature_amplitude=
                                checkpoint["last_model"]["risk"]["selected_feature_amplitude"])
                if not all(model.diagnostics["converged"] for model in (*objectives, risk)):
                    raise RuntimeError("terminal model reconstruction did not converge")
                proposal = propose_candidates(
                    spec.domain, designs, means, violations / counts, objectives, risk, rngs["candidate"],
                    alpha=protocol["alpha"], n_global=config.global_proposals,
                    n_guided=config.guided_proposals, archive_cap=config.archive_cap,
                    n_paths=config.search_paths, origin_rule="sample_min", weight_rule="standard",
                    candidate_rule=config.candidate_rule, reference=protocol["reference"],
                    max_selected=config.max_selected,
                    validation_replications=config.validation_replications, delta=config.delta)
                proposal = replace_terminal_archive(
                    proposal, spec.domain, designs, means, violations / counts, objectives, risk,
                    alpha=protocol["alpha"], archive_cap=config.archive_cap)
                event("terminal_candidates", calls=completed, **proposal.diagnostics)
                samples = np.stack([draw_joint(model, proposal.normalized, rngs["terminal"], 128)
                                    for model in objectives], axis=2)
                probabilities = ndtr(draw_joint(risk, proposal.normalized, rngs["terminal"], 128, risk=True))
                answer = greedy_terminal_selection(
                    samples, probabilities, protocol["reference"], max_selected=config.max_selected,
                    n_validation=config.validation_replications, alpha=protocol["alpha"], delta=config.delta)
                selection = dict(
                    designs=[proposal.pool_designs[index] for index in answer.indices], indices=answer.indices,
                    cutoff=answer.cutoff, utility_trajectory=answer.utility_trajectory,
                    learning_calls=completed, pool_designs=proposal.pool_designs, terminal_samples=128,
                    terminal_archive_rule="predicted_front", validation_replications=config.validation_replications,
                    rng_states_after_selection={name: rngs[name].bit_generator.state for name in ("candidate", "terminal")})
                temporary = output / "selection.tmp.json"
                write_json(temporary, selection)
                temporary.replace(selection_path)
                event("selection", designs=selection["designs"], cutoff=selection["cutoff"], calls=completed)
            selected = [tuple(point) for point in selection["designs"]]
            if (selection["learning_calls"] != config.learning_calls
                    or len(selected) > config.max_selected
                    or any(point not in selected or row.n > config.validation_replications
                           for point, row in validation.by_design.items())):
                raise ValueError("saved validation must follow the fixed terminal selection")
            save("validating")
            # Validation randomness becomes accessible only after selection.json exists.
            budget = EvaluationBudget(config.total_calls, simulator_factory(rngs["validation"]), spec)
            budget.attempted = budget.completed = completed
            budget.phase_attempted, budget.phase_completed = phase_counts.copy(), phase_counts.copy()
            for point in selected:
                while (validation.by_design[point].n if point in validation.by_design else 0) < config.validation_replications:
                    if max_new_validation_calls is not None and invocation_calls >= max_new_validation_calls:
                        break
                    event("decision", phase="validation", design=point, replications=1, calls_before=budget.attempted)
                    observation = budget.evaluate(point, "validation")
                    validation.update(observation)
                    invocation_calls += 1
                    event("responses", phase="validation", design=point,
                          values=[[*observation.objectives, observation.constraint]],
                          attempted=budget.attempted, completed=budget.completed,
                          validation_rng_state=rngs["validation"].bit_generator.state)
                    save("validating")
                if max_new_validation_calls is not None and invocation_calls >= max_new_validation_calls:
                    break
            finished = validation.n_observations == len(selected) * config.validation_replications
            validation_rows = []
            for point in selected:
                row = validation.by_design.get(point)
                n, count = (row.n, row.violation_count) if row is not None else (0, 0)
                validation_rows.append({"design": point, "n": n, "violations": count,
                                        "accepted": count <= selection["cutoff"] if n == config.validation_replications else None})
            summary = dict(
                status="completed" if finished else "paused_validation", attempted=budget.attempted,
                completed=budget.completed, phase_attempted=budget.phase_attempted,
                learning_designs=learning.n_designs, learning_calls=learning.n_observations,
                validation_calls=validation.n_observations, new_validation_calls_this_invocation=invocation_calls,
                unused_reserved_validation=config.total_calls - budget.attempted,
                validation=validation_rows,
                returned_designs=[row["design"] for row in validation_rows if row["accepted"]] if finished else None,
                wall_seconds=prior_seconds + perf_counter() - started)
            save("completed" if finished else "validating")
            write_json(output / "summary.json", summary)
            return summary
        except Exception as error:
            write_json(output / "failure.json", {
                "error": f"{type(error).__name__}: {error}",
                "attempted": completed if budget is None else budget.attempted,
                "completed": completed if budget is None else budget.completed,
                "phase_attempted": phase_counts if budget is None else budget.phase_attempted,
                "stage": "finalization"})
            raise
