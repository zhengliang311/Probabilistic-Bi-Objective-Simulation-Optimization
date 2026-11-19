"""Replay the fixed prospective candidate/action rule at a saved learning state."""

import argparse
from dataclasses import replace
import json
from pathlib import Path
from time import perf_counter

import numpy as np

from .candidates import propose_candidates
from .discrete import DiscreteDomain
from .fixed_search import _arrays, write_json
from .profile_saved_sequential_kg import prepare_saved_acquisition
from .sequential_kg_search import _score_pool


def replay(source, output, *, expected_calls=257):
    started = perf_counter()
    state = prepare_saved_acquisition(source, expected_calls=expected_calls)
    protocol, checkpoint, baseline = (state[key] for key in ("protocol", "checkpoint", "proposal"))
    config = replace(state["config"], candidate_rule="coordinate", shortlist_rule="terminal_support")
    domain = DiscreteDomain(tuple(tuple(axis) for axis in protocol["domain_levels"]))
    designs, _, counts, means, _, violations = _arrays(state["statistics"], domain)
    candidate_rng = np.random.default_rng()
    candidate_rng.bit_generator.state = checkpoint["rng_states"]["candidate"]
    proposed_at = perf_counter()
    proposal = propose_candidates(
        domain, designs, means, violations / counts, state["objectives"], state["risk"],
        candidate_rng, alpha=protocol["alpha"], n_global=config.global_proposals,
        n_guided=config.guided_proposals, archive_cap=config.archive_cap,
        n_paths=config.search_paths, origin_rule="sample_min", weight_rule="standard",
        candidate_rule=config.candidate_rule, reference=protocol["reference"],
        max_selected=config.max_selected, validation_replications=config.validation_replications,
        delta=config.delta)
    proposal_seconds = perf_counter() - proposed_at
    baseline_prefix_preserved = proposal.pool_designs[:len(baseline.pool_designs)] == baseline.pool_designs
    candidate_stream_preserved = (json.dumps(candidate_rng.bit_generator.state, sort_keys=True)
                                  == json.dumps(state["rngs"]["candidate"].bit_generator.state,
                                                sort_keys=True))
    scalarization_fallback_preserved = proposal.selected_design == baseline.selected_design
    if not (baseline_prefix_preserved and candidate_stream_preserved
            and scalarization_fallback_preserved):
        raise AssertionError("the prospective rule altered its matched baseline proposal")
    if len(proposal.pool_designs) - len(baseline.pool_designs) > 64:
        raise AssertionError("coordinate candidate cap exceeded")
    score_at = perf_counter()
    winner, scores = _score_pool(
        proposal, state["objectives"], state["risk"], set(designs), state["rngs"],
        protocol["reference"], config, protocol["alpha"])
    report = {
        "source": str(source), "saved_calls": expected_calls, "new_physical_calls": 0,
        "baseline_pool_size": len(baseline.pool_designs),
        "prospective_pool_size": len(proposal.pool_designs),
        "baseline_prefix_preserved": baseline_prefix_preserved,
        "candidate_stream_preserved": candidate_stream_preserved,
        "scalarization_fallback_preserved": scalarization_fallback_preserved,
        "candidate_diagnostics": proposal.diagnostics,
        "terminal_support": scores["terminal_support"],
        "actions": scores["actions"], "selected_design": proposal.pool_designs[winner],
        "selected_type": "repeat" if proposal.pool_designs[winner] in set(designs) else "new",
        "acquisition": scores["acquisition"],
        "proposal_seconds": proposal_seconds, "score_seconds": perf_counter() - score_at,
        "pool_prediction_seconds": scores["pool_prediction_seconds"],
        "selection_seconds": scores["selection_seconds"],
        "evaluation_seconds": scores["evaluation_seconds"],
        "total_seconds": perf_counter() - started,
    }
    write_json(output, report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--expected-calls", type=int, default=257)
    args = parser.parse_args()
    result = replay(args.source, args.output, expected_calls=args.expected_calls)
    print(json.dumps({key: result[key] for key in (
        "saved_calls", "new_physical_calls", "baseline_pool_size", "prospective_pool_size",
        "candidate_stream_preserved", "selected_design", "selected_type", "acquisition",
        "proposal_seconds", "score_seconds")}, ensure_ascii=False), flush=True)
