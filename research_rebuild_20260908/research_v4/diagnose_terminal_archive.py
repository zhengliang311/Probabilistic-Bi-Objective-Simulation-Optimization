"""Compare terminal archive membership on saved learning data, without simulation.

The replacement pools are written before evaluator truth is accessed. The old
selected and returned sets remain historical results, not results of the new pool.
"""

import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np

from .candidates import CandidateProposal
from .discrete import DiscreteDomain
from .fixed_search import SearchConfig, _arrays, write_json
from .objective_models import fit_objective
from .problem import Observation
from .risk_model import fit_risk
from .statistics import ReplicateStatistics
from .terminal_archive import replace_terminal_archive


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def reconstruct(source):
    """Use only pre-validation responses and the public saved candidate geometry."""
    source = Path(source)
    protocol, selection = _read(source / "protocol.json"), _read(source / "selection.json")
    config = SearchConfig(**protocol["config"])
    domain = DiscreteDomain(tuple(tuple(axis) for axis in protocol["domain_levels"]))
    stats, last_fit, old_diagnostics = ReplicateStatistics(), None, None
    for line in (source / "events.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row["event"] == "responses" and row["phase"] != "validation":
            for y1, y2, g in row["values"]:
                stats.update(Observation(tuple(row["design"]), (y1, y2), g))
        elif row["event"] == "fit":
            last_fit = row
        elif row["event"] == "terminal_candidates":
            old_diagnostics = row.copy()
            old_diagnostics.pop("event")
    designs, x, counts, means, sse, violations = _arrays(stats, domain)
    if int(counts.sum()) != selection["learning_calls"] or not last_fit["full_objective_refit"]:
        raise ValueError("diagnosis requires the complete learning history and a final full refit")

    started = perf_counter()
    objectives = tuple(fit_objective(x, counts, means[:, j], sse[:, j], residual=True,
                                     ard=config.ard) for j in range(2))
    risk = fit_risk(x, counts, violations, residual=False)
    fit_seconds = perf_counter() - started
    if not all(model.diagnostics["converged"] for model in (*objectives, risk)):
        raise RuntimeError("saved-state model reconstruction did not converge")
    # Detect a changed model/state before interpreting membership differences.
    fields = ("feature_variance", "residual_variance", "residual_lengthscale",
              "output_offset", "output_scale", "pooled_within_noise_variance")
    maximum_difference = 0.0
    for model, old in zip(objectives, last_fit["objectives"]):
        for field in fields:
            actual, expected = np.asarray(model.diagnostics[field]), np.asarray(old[field])
            np.testing.assert_allclose(actual, expected, rtol=1e-8, atol=1e-10)
            maximum_difference = max(maximum_difference, float(np.max(np.abs(actual - expected))))
    for field in ("selected_feature_amplitude", "selected_lengthscale", "training_observations"):
        if risk.diagnostics[field] != last_fit["risk"][field]:
            raise RuntimeError(f"saved risk fit differs in {field}")

    old_pool = tuple(tuple(point) for point in selection["pool_designs"])
    retained = old_diagnostics["archive_retained"]
    proposal = CandidateProposal(old_pool, np.asarray([domain.normalize(p) for p in old_pool]),
                                 np.arange(retained, len(old_pool)), None, old_diagnostics)
    started = perf_counter()
    replacement = replace_terminal_archive(
        proposal, domain, designs, means, violations / counts, objectives, risk,
        alpha=protocol["alpha"], archive_cap=config.archive_cap)
    replacement_seconds = perf_counter() - started
    new_retained = replacement.diagnostics["archive_retained"]
    old_new = tuple(old_pool[i] for i in proposal.new_indices)
    new_new = tuple(replacement.pool_designs[i] for i in replacement.new_indices)
    if old_new != new_new or retained != new_retained:
        raise RuntimeError("terminal replacement changed fresh candidates or archive capacity")
    state = {
        "source": str(source), "problem": protocol["metadata"]["problem"],
        "model": protocol["metadata"]["model"], "alpha": protocol["alpha"],
        "reference": protocol["reference"], "training_designs": len(designs),
        "training_responses": int(counts.sum()), "new_simulation_calls": 0,
        "fit_converged": True, "maximum_objective_parameter_difference": maximum_difference,
        "risk_fit_matches_saved": True, "fit_seconds": fit_seconds,
        "replacement_seconds": replacement_seconds, "archive_retained": retained,
        "fresh_candidates": len(old_new), "fresh_candidate_order_unchanged": True,
        "archive_count_unchanged": True,
        "replacement_diagnostics": replacement.diagnostics,
        "new_pool_reconstruction": {
            "retained_archive_designs": replacement.pool_designs[:new_retained],
            "append_fresh_candidates_from": str(source / "selection.json"),
            "original_pool_suffix_start": retained,
        },
    }
    return state, old_pool, replacement.pool_designs


def evaluate_membership(state, old_pool, new_pool):
    """Evaluator-only truth, called after all replacement membership is saved."""
    from .tan_benchmarks import TanBenchmark
    from .terminal import hypervolume_2d

    benchmark = TanBenchmark(state["problem"])
    front = set(benchmark.reference_designs())
    reference = state["reference"]
    optimum = hypervolume_2d([benchmark.mean_response(p)[:2] for p in front], reference)

    def metrics(pool):
        safe = [p for p in pool if benchmark.violation_probability(p) <= state["alpha"]]
        hv = hypervolume_2d([benchmark.mean_response(p)[:2] for p in safe], reference)
        return {"feasible_hv_ratio": hv / optimum,
                "exact_front_designs": len(set(pool) & front)}

    state["old_pool"], state["new_pool"] = metrics(old_pool), metrics(new_pool)
    state["front_designs_added"] = sorted((set(new_pool) - set(old_pool)) & front)
    state["front_designs_removed"] = sorted((set(old_pool) - set(new_pool)) & front)
    historical = _read(Path(state["source"]) / "evaluation.json")
    state["historical_only"] = {key: historical[key] for key in (
        "archive_feasible_hv_ratio", "terminal_pool_feasible_hv_ratio",
        "selected_feasible_hv_ratio", "returned_feasible_hv_ratio", "returned_unsafe_count")}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("sources", type=Path, nargs="+")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    reconstructed = [reconstruct(source) for source in args.sources]
    report = {"status": "replacement_membership_saved_before_truth_evaluation",
              "new_simulation_calls": 0,
              "interpretation": "Saved-state pool comparison only; no new terminal selection or validation",
              "states": [state for state, _, _ in reconstructed]}
    write_json(args.output, report)
    for state, old_pool, new_pool in reconstructed:
        evaluate_membership(state, old_pool, new_pool)
    report["status"] = "completed"
    write_json(args.output, report)
    for state in report["states"]:
        print(json.dumps({"source": state["source"], "old_pool": state["old_pool"],
                          "new_pool": state["new_pool"],
                          "front_designs_added": state["front_designs_added"],
                          "front_designs_removed": state["front_designs_removed"],
                          "fit_seconds": state["fit_seconds"],
                          "replacement_seconds": state["replacement_seconds"]}))


if __name__ == "__main__":
    main()
