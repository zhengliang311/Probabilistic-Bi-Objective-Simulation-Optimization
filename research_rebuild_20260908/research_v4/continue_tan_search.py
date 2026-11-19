"""Continue the observed complete-batch fitting failure without repeating calls.

This command restores the original proposal random stream from recorded geometry
and random draw sizes. It supports failures during scheduled full refits, before any
terminal sampling. The raw response history remains fixed after numerical repair.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from . import candidates
from .fixed_search import SearchConfig, _arrays, run_fixed_search
from .problem import Observation
from .run_tan_search import REFERENCES, evaluate_saved
from .statistics import ReplicateStatistics
from .tan_benchmarks import TanBenchmark


def restore_candidate_rng(source, domain, rng, config, alpha):
    """Replay data-dependent geometry and draw counts, with no fits or responses.

    Candidate geometry depends on observed summaries and random proposals;
    posterior values only choose an action, which is already in the log.
    """
    stats = ReplicateStatistics()
    original_draw = candidates.draw_joint

    def consume_draw(model, x, draw_rng, n_samples=1, *, risk=False):
        unique, inverse = np.unique(x, axis=0, return_inverse=True)
        return draw_rng.standard_normal((int(n_samples), len(unique)))[:, inverse]

    candidates.draw_joint = consume_draw
    pending_design = None
    try:
        for line in (Path(source) / "events.jsonl").read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if row["event"] == "responses":
                for y1, y2, g in row["values"]:
                    stats.update(Observation(tuple(row["design"]), (y1, y2), g))
            elif row["event"] == "candidate":
                designs, _, counts, means, _, violations = _arrays(stats, domain)
                proposal = candidates.propose_candidates(
                    domain, designs, means, violations / counts, (None, None), None, rng,
                    alpha=alpha, n_global=config.global_proposals, n_guided=config.guided_proposals,
                    archive_cap=config.archive_cap, n_paths=config.search_paths,
                    origin_rule=config.origin_rule, weight_rule=config.weight_rule)
                for field in ("pool_size", "global_new", "guided_new", "selected_path", "selected_weight_index"):
                    if row[field] != proposal.diagnostics[field]:
                        raise RuntimeError(f"proposal stream replay differs in {field}")
                pending_design = proposal.pool_designs[row["selected_pool_index"]]
            elif row["event"] == "decision" and row["phase"] == "learning":
                if tuple(row["design"]) != pending_design:
                    raise RuntimeError("recorded action is not reproduced by proposal geometry")
    finally:
        candidates.draw_joint = original_draw
    return rng


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    protocol = json.loads((args.source / "protocol.json").read_text(encoding="utf-8"))
    failure = json.loads((args.source / "failure.json").read_text(encoding="utf-8"))
    config, metadata = SearchConfig(**protocol["config"]), protocol["metadata"]
    benchmark = TanBenchmark(metadata["problem"])
    rngs = {name: np.random.default_rng(np.random.SeedSequence(entropy))
            for name, entropy in metadata["stream_entropy"].items()}
    restore_candidate_rng(args.source, benchmark.domain, rngs["candidate"], config,
                          benchmark.spec.max_violation_probability)
    # Advance the known Tan innovation generator; no black-box evaluation occurs.
    # Every already completed response remains the saved observed vector.
    rngs["learning_response"].normal(0., benchmark.noise_sd, (failure["completed"], 3))
    summary = run_fixed_search(
        benchmark.spec, benchmark.make_simulator(rngs["learning_response"]),
        benchmark.make_simulator(rngs["validation_response"]), REFERENCES[benchmark.name], args.output,
        config, np.random.default_rng(np.random.SeedSequence(metadata["initial_design_entropy"])),
        rngs["candidate"], rngs["utility"], metadata=metadata, resume_from=args.source)
    metrics = evaluate_saved(args.output, benchmark, REFERENCES[benchmark.name])
    print(json.dumps({"output": str(args.output), "fresh_calls": summary["fresh_attempted"],
                      "cumulative_calls": summary["attempted"], **metrics}), flush=True)


if __name__ == "__main__":
    main()
