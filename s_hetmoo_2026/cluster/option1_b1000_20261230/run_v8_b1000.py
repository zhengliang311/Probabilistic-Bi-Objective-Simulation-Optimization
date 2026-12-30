"""Run the frozen v8 A11 policy at N=1000, saving prequential profile + 5 fraction snapshots.

Uses the exact untouched `RPRHetKGOptimizer`, `FrozenStates`, `_profile_policy`,
and `_reference_inputs` from `s_hetmoo_v8`, writing outputs to isolated B=1000 paths.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[name] = "1"
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
from threadpoolctl import threadpool_limits

from s_hetmoo_v8.optimizer_v8 import DEV_SEEDS, RPRHetKGOptimizer, build_problem, check_seed
from s_hetmoo_v8.stageA0_verify import (
    FRACTIONS,
    PROBLEMS,
    FrozenStates,
    _profile_policy,
    _reference_inputs,
    _write_json,
    plain,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--problem", choices=PROBLEMS, required=True)
    parser.add_argument("--seed", choices=DEV_SEEDS, type=int, default=100)
    parser.add_argument("--budget", type=int, default=1000)
    parser.add_argument("--power", type=int, default=9)
    parser.add_argument("--scrambles", type=int, default=16)
    parser.add_argument("--snapshot-dir", type=Path, required=True)
    parser.add_argument("--profile-out", type=Path, required=True)
    args = parser.parse_args()

    check_seed(args.seed)
    if args.budget < 12:
        raise ValueError("Budget must be at least 12")

    with threadpool_limits(limits=1, user_api="blas"):
        problem = build_problem(args.problem)
        states = FrozenStates(args.budget)
        opt = RPRHetKGOptimizer(problem, "A11", args.budget, on_decision=states)
        result, counts = _profile_policy(opt, args.seed)
        if result.total_evals != args.budget:
            raise RuntimeError(f"Expected {args.budget} evaluations, got {result.total_evals}")
        if len(states.records) != len(FRACTIONS):
            raise RuntimeError(f"Expected {len(FRACTIONS)} snapshots, got {len(states.records)}")

        e = result.extra
        profile = {
            name: e[name]
            for name in (
                "n_init",
                "n_seq_explore",
                "n_seq_rep",
                "n_eligible",
                "n_admitted",
                "n_audits",
                "n_exact_evals",
                "n_pruned",
                "n_area_pruned",
                "tier_pruned",
                "legacy_mean_gap",
                "n_rebuilds",
                "first_failures",
                "fit_nonconverged_count",
                "expert_logloss_G",
                "expert_logloss_T",
                "expert_logloss_agg",
                "fallback",
                "wall_breakdown",
                "calls",
            )
        }
        profile.update(
            elapsed=result.wall_time_sec,
            total_evals=result.total_evals,
            evaluations=counts,
            tier_names=e["tier_names"],
            n_tail_fits=len(e["tail_fits"]),
            tier_rates=[n / (e["n_pruned"] + e["n_exact_evals"]) for n in e["tier_pruned"]],
            n_decisions=len(e["per_decision"]),
            n_unique=result.n_unique_designs,
            proposals_before_dedup=sorted({j["n_generated"] for j in e["per_decision"]}),
            distinct_origins=sorted({j["n_origins"] for j in e["per_decision"]}),
            basis=result.selected_basis,
            cache_rebuilds=len(e["cache_fallbacks"]),
            snapshot_sec=states.copy_sec,
            largest_tilt_gradient=max(r["gradient"] for r in e["tail_fits"]),
            failed_edits=[r["spent"] for r in e["tail_fits"] if not r["converged"]],
            pruning_rate=e["n_pruned"] / (e["n_pruned"] + e["n_exact_evals"]),
        )

        setup = dict(
            problem=args.problem,
            seed=args.seed,
            budget=args.budget,
            quick=False,
            stage="profile_and_save_snapshots",
            numerical_entropy="[dev seed, 3, spent, scramble index]",
            scrambles=args.scrambles,
            draws=[2**args.power, 2 ** (args.power + 1)],
        )
        args.profile_out.parent.mkdir(parents=True, exist_ok=True)
        args.profile_out.write_text(
            json.dumps({"setup": setup}, allow_nan=False, default=plain)
            + "\n"
            + json.dumps({"A11": profile}, allow_nan=False, default=plain)
            + "\n",
            encoding="utf-8",
        )

        args.snapshot_dir.mkdir(parents=True, exist_ok=True)
        for i, (fraction, snap_opt, s) in enumerate(states.records):
            menu, chosen, cov, v, noise, corr = _reference_inputs(snap_opt, s)
            meta = dict(
                problem=args.problem,
                seed=args.seed,
                budget=args.budget,
                fraction_idx=i,
                fraction=fraction,
                power=args.power,
                scrambles=args.scrambles,
                spent=s.spent,
                n_actions=len(menu.b),
                n_paid=len(s.p),
                n_eligible=len(s.solution.eligible),
                chosen=chosen,
                lower=s.solution.lower,
                score=s.score,
            )
            path = args.snapshot_dir / f"{args.problem}_s{args.seed}_frac{i}.npz"
            np.savez(
                path,
                **meta,
                **vars(menu),
                objective_load=cov,
                v=v,
                noise=noise,
                corr=corr,
                f=s.f,
                p=s.p,
                witness_ids=s.solution.indices,
            )
            _write_json(path.with_suffix(".json"), meta)
            print(json.dumps({"snapshot": dict(path=str(path), **meta)}, allow_nan=False, default=plain), flush=True)


if __name__ == "__main__":
    main()
