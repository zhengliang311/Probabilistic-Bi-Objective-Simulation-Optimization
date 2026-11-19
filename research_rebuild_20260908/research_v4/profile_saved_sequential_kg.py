"""Profile one acquisition from the saved 168-response state; no simulator."""

import argparse
from collections import Counter, defaultdict
import cProfile
import json
from pathlib import Path
import pstats
from time import perf_counter

import numpy as np

from . import conditional_knowledge_gradient as conditional
from .candidates import propose_candidates
from .discrete import DiscreteDomain
from .fixed_search import _arrays, write_json
from .objective_models import fit_objective, update_objective
from .problem import Observation
from .risk_model import fit_risk
from .sequential_kg_search import SequentialKGConfig, _score_pool
from .statistics import ReplicateStatistics


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def prepare_saved_acquisition(source, *, expected_calls=168):
    """Rebuild the fixed saved state and next pool without any simulator."""
    source = Path(source)
    checkpoint = read(source / "checkpoint.json")
    protocol = read(source / "protocol.json")
    if checkpoint["stage"] != "ready" or checkpoint["completed"] != expected_calls:
        raise ValueError(f"this diagnostic targets the ready {expected_calls}-response state")
    config = SequentialKGConfig(**protocol["config"])
    domain = DiscreteDomain(tuple(tuple(axis) for axis in protocol["domain_levels"]))
    statistics, anchor = ReplicateStatistics(), ReplicateStatistics()
    for line in (source / "events.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row["event"] != "responses":
            continue
        if row["phase"] not in ("initialization", "learning"):
            raise ValueError("only learning responses belong to this saved-state diagnostic")
        for first, second, constraint in row["values"]:
            observation = Observation(tuple(row["design"]), (first, second), constraint)
            statistics.update(observation)
            if statistics.n_observations <= checkpoint["last_objective_refit_calls"]:
                anchor.update(observation)
    if statistics.n_observations != checkpoint["completed"]:
        raise ValueError("response history and checkpoint differ")

    before_models = perf_counter()
    _, ax, counts, means, sse, _ = _arrays(anchor, domain)
    objectives = tuple(fit_objective(ax, counts, means[:, j], sse[:, j], residual=True,
                                     ard=config.ard) for j in range(2))
    designs, x, counts, means, sse, violations = _arrays(statistics, domain)
    objectives = tuple(update_objective(model, x, counts, means[:, j], sse[:, j], refit=False)
                       for j, model in enumerate(objectives))
    amplitude = checkpoint["last_model"]["risk"]["selected_feature_amplitude"]
    risk = fit_risk(x, counts, violations, residual=False, fixed_feature_amplitude=amplitude)
    for current, saved in zip(objectives, checkpoint["last_model"]["objectives"]):
        if not current.diagnostics["converged"]:
            raise RuntimeError("reconstructed objective fit did not converge")
        for key in ("output_offset", "output_scale", "pooled_within_noise_variance",
                    "feature_variance", "residual_variance", "residual_lengthscale"):
            np.testing.assert_allclose(current.diagnostics[key], saved[key], rtol=1e-12, atol=1e-14)
    model_seconds = perf_counter() - before_models

    rngs = {}
    for name, state in checkpoint["rng_states"].items():
        rngs[name] = np.random.default_rng()
        rngs[name].bit_generator.state = state
    before_pool = perf_counter()
    proposal = propose_candidates(
        domain, designs, means, violations / counts, objectives, risk, rngs["candidate"],
        alpha=protocol["alpha"], n_global=config.global_proposals,
        n_guided=config.guided_proposals, archive_cap=config.archive_cap,
        n_paths=config.search_paths, origin_rule="sample_min", weight_rule="standard",
        candidate_rule=config.candidate_rule, reference=protocol["reference"],
        max_selected=config.max_selected,
        validation_replications=config.validation_replications, delta=config.delta)
    proposal_seconds = perf_counter() - before_pool
    return dict(protocol=protocol, checkpoint=checkpoint, config=config,
                statistics=statistics, designs=designs, objectives=objectives, risk=risk,
                rngs=rngs, proposal=proposal, model_seconds=model_seconds, proposal_seconds=proposal_seconds)


def profile_saved(source, output):
    source, output = Path(source), Path(output)
    if output.exists():
        raise FileExistsError(output)
    started = perf_counter()
    state = prepare_saved_acquisition(source)
    protocol, checkpoint, config = (state[key] for key in ("protocol", "checkpoint", "config"))
    statistics, designs = state["statistics"], state["designs"]
    objectives, risk, rngs, proposal = (state[key] for key in ("objectives", "risk", "rngs", "proposal"))
    model_seconds, proposal_seconds = state["model_seconds"], state["proposal_seconds"]

    original_greedy = conditional.greedy_terminal_selection
    greedy_calls = []

    def measured_greedy(*args, **kwargs):
        before = perf_counter()
        answer = original_greedy(*args, **kwargs)
        elapsed = perf_counter() - before
        selected = len(answer.indices)
        # For this fixed alpha=.05, cutoff=13, n_validation=512 state,
        # BinomCDF(cutoff; n,p) is strictly positive whenever p<=alpha.
        # Thus the Boolean support is exact, without a small-value cutoff.
        if (kwargs["alpha"] != .05 or kwargs["n_validation"] != 512
                or answer.cutoff != 13 or kwargs.get("particle_weights") is not None):
            raise ValueError("active-support diagnostic requires the saved uniform-path validation settings")
        supported = ((args[1] <= kwargs["alpha"])
                     & np.all(args[0] < np.asarray(args[2]), axis=2))
        active = np.any(supported, axis=0)
        active_count = int(active.sum())
        limit = min(kwargs["max_selected"], args[0].shape[1])
        greedy_calls.append({"selected_count": selected,
                             "selected_indices": answer.indices.tolist(),
                             "utility_trajectory": answer.utility_trajectory.tolist(),
                             "validation_cutoff": answer.cutoff,
                             "marginal_scans": selected + int(selected < limit),
                             "seconds": elapsed, "candidate_count": len(active),
                             "active_candidate_count": active_count,
                             "exact_zero_candidate_count": len(active) - active_count,
                             "exact_zero_fraction": 1. - active_count / len(active),
                             "all_selected_candidates_active": bool(np.all(active[answer.indices]))})
        return answer

    profiler = cProfile.Profile()
    conditional.greedy_terminal_selection = measured_greedy
    before_score = perf_counter()
    try:
        profiler.enable()
        winner, scores = _score_pool(proposal, objectives, risk, set(designs), rngs,
                                    protocol["reference"], config, protocol["alpha"])
    finally:
        profiler.disable()
        conditional.greedy_terminal_selection = original_greedy
    score_seconds = perf_counter() - before_score
    profile = pstats.Stats(profiler)
    rows = [{"file": Path(filename).name, "line": line, "function": name,
             "primitive_calls": primitive, "total_calls": total,
             "self_seconds": own, "cumulative_seconds": cumulative}
            for (filename, line, name), (primitive, total, own, cumulative, _) in profile.stats.items()]
    names = {"gaussian_condition_paths", "probit_condition_paths", "greedy_terminal_selection",
             "_marginal_gains", "retained_hypervolume_paths", "expected_hypervolume_2d",
             "_draw_paths", "evaluate_policy_prefixes", "conditional_path_kg"}
    targeted = [row for row in rows if row["function"] in names or
                (row["file"] in ("_discrete_distns.py", "_distn_infrastructure.py")
                 and row["function"] in ("cdf", "_cdf"))]
    histogram = Counter(row["selected_count"] for row in greedy_calls[1:])
    active_histogram = Counter(row["active_candidate_count"] for row in greedy_calls[1:])
    seconds_by_size = defaultdict(float)
    for row in greedy_calls[1:]:
        seconds_by_size[row["selected_count"]] += row["seconds"]
    result = {
        "source": str(source), "saved_calls": statistics.n_observations,
        "learning_designs": len(designs), "pool_size": len(proposal.pool_designs),
        "objective_anchor_calls": checkpoint["last_objective_refit_calls"],
        "model_parameter_check": "matches saved fitted parameters to 1e-12 relative tolerance",
        "config": protocol["config"], "new_physical_calls": 0,
        "model_reconstruction_seconds": model_seconds, "candidate_proposal_seconds": proposal_seconds,
        "profiled_score_seconds": score_seconds, "scores": scores,
        "diagnostic_selected_design": proposal.pool_designs[winner],
        "baseline_greedy": greedy_calls[0], "posterior_greedy_calls": len(greedy_calls) - 1,
        "greedy_results": greedy_calls,
        "posterior_selected_size_histogram": dict(sorted(histogram.items())),
        "posterior_active_candidate_histogram": dict(sorted(active_histogram.items())),
        "posterior_exact_zero_fraction_mean": float(np.mean([
            row["exact_zero_fraction"] for row in greedy_calls[1:]])),
        "posterior_active_candidate_min": min(row["active_candidate_count"] for row in greedy_calls[1:]),
        "posterior_active_candidate_max": max(row["active_candidate_count"] for row in greedy_calls[1:]),
        "all_selected_candidates_active": all(row["all_selected_candidates_active"] for row in greedy_calls),
        "active_support_basis": "For each candidate, any path with p<=.05 and both objectives strictly below the reference. Uniform S128 path weights; BinomCDF(13;512,p)>0 throughout p<=.05. No candidate is actually removed.",
        "posterior_seconds_by_selected_size": dict(sorted(seconds_by_size.items())),
        "posterior_marginal_scans": sum(row["marginal_scans"] for row in greedy_calls[1:]),
        "profile_target_functions": sorted(targeted, key=lambda row: -row["cumulative_seconds"]),
        "profile_top_cumulative": sorted(rows, key=lambda row: -row["cumulative_seconds"])[:25],
        "profile_top_self": sorted(rows, key=lambda row: -row["self_seconds"])[:15],
        "total_seconds": perf_counter() - started,
        "interpretation": "One next acquisition on copied saved RNG states, without committing an action or response. cProfile changes timing overhead, not scoring or sample sizes. Cumulative function times overlap and must not be summed. Original files and physical streams are not advanced.",
    }
    write_json(output, result)
    print(json.dumps({key: result[key] for key in (
        "saved_calls", "learning_designs", "pool_size", "new_physical_calls", "profiled_score_seconds",
        "posterior_selected_size_histogram", "posterior_marginal_scans", "profile_target_functions")}), flush=True)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    profile_saved(args.source, args.output)
