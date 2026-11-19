"""Fixed-replication search with a separate, fixed-sample terminal validation.

The search receives only public inputs and opaque simulators. Benchmark truth
belongs to the separate evaluation command. Every response vector costs a call.
"""

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.special import ndtr

from .candidates import draw_joint, propose_candidates
from .objective_models import fit_objective, update_objective
from .problem import EvaluationBudget
from .risk_model import fit_risk
from .statistics import ReplicateStatistics
from .terminal import greedy_terminal_selection
from .terminal_archive import replace_terminal_archive


@dataclass(frozen=True)
class SearchConfig:
    total_calls: int = 8192
    initial_designs: int = 16
    replications: int = 8
    max_selected: int = 8
    validation_replications: int = 512
    delta: float = .05
    refit_every: int = 16
    global_proposals: int = 64
    guided_proposals: int = 192
    archive_cap: int = 256
    search_paths: int = 4
    terminal_samples: int = 128
    ard: bool = False
    origin_rule: str = "observed"
    weight_rule: str = "standard"
    terminal_archive_rule: str = "chronological"

    @property
    def learning_calls(self):
        return self.total_calls - self.max_selected * self.validation_replications

    def __post_init__(self):
        if self.origin_rule not in ("observed", "sample_min"):
            raise ValueError("origin_rule must be observed or sample_min")
        if self.weight_rule not in ("standard", "extreme"):
            raise ValueError("weight_rule must be standard or extreme")
        if self.terminal_archive_rule not in ("chronological", "predicted_front"):
            raise ValueError("terminal_archive_rule must be chronological or predicted_front")
        if (self.replications < 2 or self.initial_designs < 2
                or self.learning_calls < self.initial_designs * self.replications
                or self.learning_calls % self.replications or self.refit_every < 1):
            raise ValueError("learning budget must fit initialization and complete replicate batches")


def _json(value):
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    raise TypeError(type(value).__name__)


def write_json(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2, default=_json), encoding="utf-8")


def _arrays(stats, domain):
    designs = list(stats.by_design)
    rows = list(stats.by_design.values())
    return (designs, np.asarray([domain.normalize(x) for x in designs]),
            np.asarray([s.n for s in rows]), np.asarray([s.mean for s in rows]),
            np.asarray([s.M2 for s in rows]), np.asarray([s.violation_count for s in rows]))


def run_fixed_search(spec, simulator, validation_simulator, reference, output,
                     config, initial_rng, candidate_rng, utility_rng, metadata=None,
                     resume_from=None):
    """Execute one run. Final responses cannot be queried until selection is saved."""
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    started = perf_counter()
    budget = EvaluationBudget(config.total_calls, simulator, spec)
    stats = ReplicateStatistics()
    timing = dict(fit=0., candidate=0., terminal=0., terminal_archive=0., simulation=0.)
    proxy = dict(candidate_rounds=0, candidate_points=0, posterior_prediction_points=0,
                 scalarization_point_evaluations=0, terminal_prediction_points=0,
                 terminal_archive_prediction_points=0)
    fit_records = []
    proposal = None
    prior_calls, prior_wall, prior_log = 0, 0., ""
    if resume_from is not None:
        source = Path(resume_from)
        failure = json.loads((source / "failure.json").read_text(encoding="utf-8"))
        protocol = json.loads((source / "protocol.json").read_text(encoding="utf-8"))
        prior_log = (source / "events.jsonl").read_text(encoding="utf-8")
        prior_events = [json.loads(line) for line in prior_log.splitlines()]
        if (SearchConfig(**protocol["config"]) != config
                or failure["attempted"] != failure["completed"]
                or failure["attempted"] % config.replications
                or (failure["attempted"] // config.replications - config.initial_designs) % config.refit_every
                or any(r["event"] in ("selection", "terminal_candidates") for r in prior_events)):
            raise ValueError("continuation requires unchanged settings at a scheduled full-refit boundary before terminal selection")
        for row in prior_events:
            if row["event"] == "responses":
                from .problem import Observation
                for y1, y2, g in row["values"]:
                    stats.update(Observation(tuple(row["design"]), (y1, y2), g))
            elif row["event"] == "fit":
                fit_records.append(row)
            elif row["event"] == "candidate":
                proxy["candidate_rounds"] += 1
                proxy["candidate_points"] += row["pool_size"]
                proxy["posterior_prediction_points"] += row["posterior_prediction_points"]
                proxy["scalarization_point_evaluations"] += row["scalarization_point_evaluations"]
        prior_calls = budget.attempted = budget.completed = failure["attempted"]
        budget.phase_attempted = failure["phase_attempted"].copy()
        budget.phase_completed = budget.phase_attempted.copy()
        timing.update(failure["timing_seconds"])
        prior_wall = failure["wall_seconds"]
    write_json(output / "protocol.json", {
        "config": asdict(config), "metadata": metadata or {},
        "alpha": spec.max_violation_probability, "reference": reference,
        "domain_levels": [list(axis) for axis in spec.domain.levels],
        "domain_cardinality": spec.domain.cardinality,
        "noise_model": "pooled within-design variance; refreshed on full refit",
        "risk_model": "feature Binomial-probit Laplace; reestimated every batch",
        "objective_update": "all observations conditioned each batch; kernel/noise/offset/scale held between full refits",
        "candidate_search": "finite neighborhood batch on shared joint latent paths",
        "terminal_integration": "independent latent sample stream; analytic validation-retention integration",
        "purpose": "development end-to-end and cost diagnostic",
        "continued_from": str(resume_from) if resume_from is not None else None,
    })
    with (output / "events.jsonl").open("x", encoding="utf-8") as stream:
        if prior_log:
            stream.write(prior_log)
        def event(kind, **fields):
            stream.write(json.dumps({"event": kind, **fields}, ensure_ascii=False, default=_json) + "\n")
            stream.flush()

        def evaluate_batch(design, n, phase):
            event("decision", phase=phase, design=design, replications=n,
                  calls_before=budget.attempted)
            observations = []
            before = perf_counter()
            try:
                for _ in range(n):
                    observation = budget.evaluate(design, phase)
                    observations.append(observation)
                    if phase != "validation":
                        stats.update(observation)
            finally:
                timing["simulation"] += perf_counter() - before
                event("responses", phase=phase, design=design,
                      values=[[*o.objectives, o.constraint] for o in observations],
                      attempted=budget.attempted, completed=budget.completed)
            return observations

        def models(previous, full):
            designs, x, counts, means, sse, violations = _arrays(stats, spec.domain)
            before = perf_counter()
            objectives = tuple(
                fit_objective(x, counts, means[:, j], sse[:, j], residual=True, ard=config.ard)
                if previous is None else update_objective(
                    previous[j], x, counts, means[:, j], sse[:, j], refit=full)
                for j in range(2))
            risk = fit_risk(x, counts, violations, residual=False)
            timing["fit"] += perf_counter() - before
            details = {"calls": budget.attempted, "full_objective_refit": full,
                       "objectives": [m.diagnostics for m in objectives], "risk": risk.diagnostics}
            fit_records.append(details)
            event("fit", **details)
            if any(not m.diagnostics["converged"] for m in objectives):
                raise RuntimeError("objective hyperparameter fit did not converge; retain this run for diagnosis")
            return objectives, risk, designs, means, violations / counts

        def candidates(objectives, risk, designs, means, risks):
            before = perf_counter()
            answer = propose_candidates(
                spec.domain, designs, means, risks, objectives, risk, candidate_rng,
                alpha=spec.max_violation_probability, n_global=config.global_proposals,
                n_guided=config.guided_proposals, archive_cap=config.archive_cap,
                n_paths=config.search_paths, origin_rule=config.origin_rule,
                weight_rule=config.weight_rule)
            timing["candidate"] += perf_counter() - before
            proxy["candidate_rounds"] += 1
            proxy["candidate_points"] += len(answer.pool_designs)
            proxy["posterior_prediction_points"] += answer.diagnostics["posterior_prediction_points"]
            proxy["scalarization_point_evaluations"] += answer.diagnostics.get("scalarization_point_evaluations", 0)
            return answer

        try:
            while stats.n_designs < config.initial_designs:
                point = spec.domain.sample(initial_rng)
                if point not in stats.by_design:
                    evaluate_batch(point, config.replications, "initialization")
            objectives, risk, designs, means, risks = models(None, True)
            rounds = (config.learning_calls - budget.attempted) // config.replications
            previous_rounds = (budget.attempted // config.replications) - config.initial_designs
            for step in range(rounds):
                proposal = candidates(objectives, risk, designs, means, risks)
                event("candidate", calls=budget.attempted, **proposal.diagnostics)
                if proposal.selected_design is None:
                    raise RuntimeError("no new action in finite proposal pool")
                if proposal.selected_design in stats.by_design:
                    raise RuntimeError("fixed-new-design baseline proposed an already evaluated design")
                evaluate_batch(proposal.selected_design, config.replications, "learning")
                objectives, risk, designs, means, risks = models(
                    objectives, (previous_rounds + step + 1) % config.refit_every == 0 or step + 1 == rounds)
                if (step + 1) % 16 == 0 or step + 1 == rounds:
                    print(json.dumps({"output": output.name, "learning_calls": budget.attempted,
                                      "designs": stats.n_designs,
                                      "seconds": round(perf_counter() - started, 2)}), flush=True)
            proposal = candidates(objectives, risk, designs, means, risks)
            if config.terminal_archive_rule == "predicted_front":
                before = perf_counter()
                proposal = replace_terminal_archive(
                    proposal, spec.domain, designs, means, risks, objectives, risk,
                    alpha=spec.max_violation_probability, archive_cap=config.archive_cap)
                timing["terminal_archive"] += perf_counter() - before
                proxy["terminal_archive_prediction_points"] = proposal.diagnostics[
                    "terminal_archive_prediction_points"]
            else:
                proposal.diagnostics["terminal_archive_rule"] = "chronological"
            event("terminal_candidates", **proposal.diagnostics)
            before = perf_counter()
            samples = np.stack([draw_joint(m, proposal.normalized, utility_rng,
                                           config.terminal_samples) for m in objectives], axis=2)
            probabilities = ndtr(draw_joint(risk, proposal.normalized, utility_rng,
                                           config.terminal_samples, risk=True))
            proxy["terminal_prediction_points"] = 3 * len(proposal.pool_designs)
            selection = greedy_terminal_selection(
                samples, probabilities, reference, max_selected=config.max_selected,
                n_validation=config.validation_replications,
                alpha=spec.max_violation_probability, delta=config.delta)
            selected = [proposal.pool_designs[i] for i in selection.indices]
            timing["terminal"] += perf_counter() - before
            selection_record = dict(designs=selected, indices=selection.indices,
                                    cutoff=selection.cutoff, utility_trajectory=selection.utility_trajectory,
                                    learning_calls=budget.attempted,
                                    pool_designs=proposal.pool_designs)
            write_json(output / "selection.json", selection_record)
            event("selection", designs=selected, cutoff=selection.cutoff, calls=budget.attempted)
            # The independent simulator becomes accessible only after the fixed
            # shortlist has been written. The whole budget object is retained.
            budget.simulator = validation_simulator
            validation = []
            for point in selected:
                rows = evaluate_batch(point, config.validation_replications, "validation")
                count = sum(o.violation for o in rows)
                validation.append({"design": point, "violations": count,
                                   "n": len(rows), "accepted": count <= selection.cutoff})
            summary = {"status": "completed", "attempted": budget.attempted,
                       "completed": budget.completed, "phase_attempted": budget.phase_attempted,
                       "prior_attempted": prior_calls, "fresh_attempted": budget.attempted - prior_calls,
                       "unused_reserved_validation": config.total_calls - budget.attempted,
                       "learning_designs": stats.n_designs,
                       "learning_first_evaluations": stats.n_designs,
                       "learning_repeated_evaluations": stats.n_observations - stats.n_designs,
                       "validation": validation, "timing_seconds": timing,
                       "wall_seconds": prior_wall + perf_counter() - started, "proxy_evaluations": proxy,
                       "full_objective_fit_rounds": sum(r["full_objective_refit"] for r in fit_records),
                       "model_update_rounds": len(fit_records)}
            write_json(output / "summary.json", summary)
            return summary
        except Exception as error:
            write_json(output / "failure.json", {
                "error": f"{type(error).__name__}: {error}", "attempted": budget.attempted,
                "completed": budget.completed, "phase_attempted": budget.phase_attempted,
                "prior_attempted": prior_calls, "fresh_attempted": budget.attempted - prior_calls,
                "timing_seconds": timing, "wall_seconds": prior_wall + perf_counter() - started})
            raise
