"""Full-resolution (16 scrambles x 1,024 Sobol draws) Study-1 replication on MG B=1000 frac1.

Uses the exact frozen `s_hetmoo_cov` and `s_hetmoo_v8` primitives without touching any
protected directory. Supports sharded full-menu integration for `sharp_w`, `neutral_l2`,
and `legacy_l2`, merge + full-rank export, and paired causal attribution on the top
legacy-vs-chosen and sharp-W-leader contrasts.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[name] = "1"
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
from threadpoolctl import threadpool_limits

from s_hetmoo_cov._coverage_dp_c import solve_batch_coverage_w, solve_batch_neutral_l2
from s_hetmoo_cov.coverage_dp import (
    evaluate_neutral_l2,
    solve_coverage_all_deletions,
    solve_neutral_l2,
)
from s_hetmoo_cov.offline_studies import (
    _TAG,
    _lcb,
    _menu_level,
    _normals,
    _posterior,
    _ratio,
    _regret,
    _write_json,
)
from s_hetmoo_v8._batch_dp_c_v8 import solve_batch as _legacy_batch
from s_hetmoo_v8.pareto_dp_v8 import solve_robust_pareto_all_deletions


def _load_b1000_snapshot(path: Path) -> SimpleNamespace:
    with np.load(path) as data:
        s = SimpleNamespace(**{k: data[k].item() if data[k].ndim == 0 else data[k] for k in data.files})
    if (s.problem, s.seed, s.budget, s.fraction_idx) != ("Microgrid-BESS-24", 100, 1000, 1):
        raise ValueError(f"Expected MG s100 B=1000 frac1 snapshot, got {(s.problem, s.seed, s.budget, s.fraction_idx)}")
    return s


def run_shard(args: argparse.Namespace) -> None:
    s = _load_b1000_snapshot(args.snapshot_file)
    start, end = args.scramble_start, args.scramble_end
    first, last = args.action_start, (s.n_actions if args.action_end is None else args.action_end)
    if not (0 <= start < end <= args.scrambles and 0 <= first < last <= s.n_actions):
        raise ValueError("Invalid scramble or action range")

    pre_l2 = solve_robust_pareto_all_deletions(s.f, s.p)
    witness = getattr(s, "witness_ids", pre_l2.indices)
    if args.objective == "sharp_w":
        current = solve_coverage_all_deletions(s.f, s.p).value
        batch_fn = lambda f, p: solve_batch_coverage_w(f, p)
    elif args.objective == "neutral_l2":
        current = solve_neutral_l2(s.f, s.p).value
        batch_fn = lambda f, p: solve_batch_neutral_l2(f, p)
    elif args.objective == "legacy_l2":
        current = pre_l2.lower
        batch_fn = lambda f, p: _legacy_batch(f, p, witness)
    else:
        raise ValueError(args.objective)

    coupled = np.empty((end - start, 2, last - first))
    single = np.empty_like(coupled)
    for r in range(start, end):
        z = _normals(s, r, args.power)
        for a in range(first, last):
            for local, dest in ((False, coupled), (True, single)):
                f, p = _posterior(s, a, z, single=local)
                gain = (batch_fn(f, p) - current) / s.b[a]
                dest[r - start, :, a - first] = gain[: 2**args.power].mean(), gain.mean()
    args.out_file.parent.mkdir(parents=True, exist_ok=True)
    np.savez(
        args.out_file,
        problem=s.problem,
        seed=s.seed,
        budget=s.budget,
        fraction_idx=s.fraction_idx,
        fraction=s.fraction,
        spent=s.spent,
        n_actions=s.n_actions,
        n_paid=s.n_paid,
        n_eligible=s.n_eligible,
        chosen=s.chosen,
        objective=args.objective,
        seed_tag=_TAG,
        power=args.power,
        scrambles=args.scrambles,
        scramble_start=start,
        scramble_end=end,
        action_start=first,
        action_end=last,
        estimates=coupled,
        single_estimates=single,
    )


def _assemble(s: SimpleNamespace, shard_dir: Path, objective: str, scrambles: int, power: int):
    seen = np.zeros((scrambles, s.n_actions), bool)
    coupled = np.empty((scrambles, 2, s.n_actions))
    single = np.empty((scrambles, 2, s.n_actions))
    for path in sorted(shard_dir.glob("*.npz")):
        with np.load(path) as sh:
            if sh["objective"].item() != objective:
                continue
            if (sh["problem"].item(), sh["budget"].item(), sh["fraction_idx"].item(), sh["power"].item()) != (
                s.problem,
                s.budget,
                s.fraction_idx,
                power,
            ):
                raise ValueError(f"Metadata mismatch in {path}")
            st, en = sh["scramble_start"].item(), sh["scramble_end"].item()
            fi, la = sh["action_start"].item(), sh["action_end"].item()
            if seen[st:en, fi:la].any():
                raise ValueError(f"Overlapping tile in {path}")
            coupled[st:en, :, fi:la] = sh["estimates"]
            single[st:en, :, fi:la] = sh["single_estimates"]
            seen[st:en, fi:la] = True
    if not seen.all():
        r, a = np.unravel_index(seen.argmin(), seen.shape)
        raise ValueError(f"Missing coverage for {objective} at scramble={r}, action={a}")
    return coupled, single


def run_merge_and_attribute(args: argparse.Namespace) -> None:
    s = _load_b1000_snapshot(args.snapshot_file)
    out_dir = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    tables = {}
    for obj in ("legacy_l2", "neutral_l2", "sharp_w"):
        coupled, single = _assemble(s, args.shard_dir, obj, args.scrambles, args.power)
        tables[obj] = (coupled, single)
        levels = [_menu_level(s, coupled[:, i], single[:, i], 2 ** (args.power + i)) for i in (0, 1)]
        if obj == "sharp_w":
            current = solve_coverage_all_deletions(s.f, s.p).value
        elif obj == "neutral_l2":
            current = solve_neutral_l2(s.f, s.p).value
        else:
            current = solve_robust_pareto_all_deletions(s.f, s.p).lower
        frac_rec = dict(
            fraction=s.fraction,
            spent=s.spent,
            actions=s.n_actions,
            paid_sites=s.n_paid,
            current=current,
            levels=levels,
        )
        summary = dict(
            objective=obj,
            seed=s.seed,
            budget=s.budget,
            problem=s.problem,
            seed_tag=_TAG,
            scrambles=args.scrambles,
            power=args.power,
            fractions=[frac_rec],
            regret={k: _regret([frac_rec], k) for k in ("chosen", "single_site")},
        )
        _write_json(out_dir / f"full_menu_MG_B1000_frac1_{obj}.json", summary)

    # Full-resolution (1,024 draws) rankings across all three objectives
    leg_scores = tables["legacy_l2"][0][:, 1].mean(0)
    neu_scores = tables["neutral_l2"][0][:, 1].mean(0)
    w_scores = tables["sharp_w"][0][:, 1].mean(0)
    best_l2_act = int(np.argmax(leg_scores))
    best_w_act = int(np.argmax(w_scores))
    chosen_act = int(s.chosen)
    single_w_act = int(np.argmax(tables["sharp_w"][1][:, 1].mean(0)))

    def _rank_summary(scores: np.ndarray, tracked_acts: list[int]):
        order = np.argsort(-scores, kind="stable")
        rank_of = {int(a): i + 1 for i, a in enumerate(order)}
        top20 = [
            dict(
                rank=i + 1,
                action=int(a),
                site=int(s.site_ids[a]),
                b=int(s.b[a]),
                coupled_gain=float(scores[a]),
            )
            for i, a in enumerate(order[:20])
        ]
        tracked = {
            str(a): dict(
                rank=rank_of[a],
                action=a,
                site=int(s.site_ids[a]),
                b=int(s.b[a]),
                coupled_gain=float(scores[a]),
            )
            for a in tracked_acts
        }
        return dict(top20=top20, tracked=tracked)

    tracked_ids = sorted({best_l2_act, best_w_act, chosen_act, single_w_act})
    ranks_out = dict(
        problem=s.problem,
        budget=s.budget,
        spent=s.spent,
        n_actions=s.n_actions,
        legacy_l2=_rank_summary(leg_scores, tracked_ids),
        neutral_l2=_rank_summary(neu_scores, tracked_ids),
        sharp_w=_rank_summary(w_scores, tracked_ids),
    )
    _write_json(out_dir / "full_menu_MG_B1000_frac1_ranks.json", ranks_out)

    # Exact paired causal attribution (including locked neutral repricing) on best_l2 vs chosen AND best_w vs chosen!
    pre = solve_robust_pareto_all_deletions(s.f, s.p)
    witness = getattr(s, "witness_ids", pre.indices)
    baseline = dict(
        leg=float(pre.lower),
        neu=float(solve_neutral_l2(s.f, s.p).value),
        w=float(solve_coverage_all_deletions(s.f, s.p).value),
        locked=float(evaluate_neutral_l2(s.f, s.p, witness)),
    )
    actions_of_interest = sorted({best_l2_act, chosen_act, best_w_act})
    arrays = {}
    for r in range(args.scrambles):
        z = _normals(s, r, args.power)
        for act in actions_of_interest:
            b = s.b[act]
            f, p = _posterior(s, act, z)
            leg = _legacy_batch(f, p, witness)
            locked = np.empty_like(leg)
            for k, (fk, pk) in enumerate(zip(f, p)):
                sol = solve_robust_pareto_all_deletions(fk, pk)
                if abs(sol.lower - leg[k]) > 1e-12:
                    raise ArithmeticError("Legacy reference and witness optimum disagree")
                locked[k] = evaluate_neutral_l2(fk, pk, sol.indices)
            for name, sc in (
                ("leg", leg),
                ("locked", locked),
                ("neu", solve_batch_neutral_l2(f, p)),
                ("w", solve_batch_coverage_w(f, p)),
            ):
                key = f"{name}_{act}"
                g = (sc - baseline[name]) / b
                if key not in arrays:
                    arrays[key] = np.empty((2, args.scrambles))
                arrays[key][:, r] = g[: 2**args.power].mean(), g.mean()

    levels_attr = []
    for li, draws in ((0, 2**args.power), (1, 2 ** (args.power + 1))):
        raw = {k: v[li] for k, v in arrays.items()}
        old = raw[f"leg_{best_l2_act}"] - raw[f"leg_{chosen_act}"]
        comps = {}
        for key in ("locked", "neu", "w"):
            new = raw[f"{key}_{best_l2_act}"] - raw[f"{key}_{chosen_act}"]
            comps[key] = dict(
                gap=float(new.mean()),
                gap_lcb95=float(_lcb(new)),
                gap_ucb95=float(-_lcb(-new)),
                fraction_removed=_ratio(old - new, old),
                rank_reversal=bool(old.mean() > 0.0 > new.mean()),
            )
        w_lead_vs_chosen = {}
        for key in ("leg", "locked", "neu", "w"):
            diff = raw[f"{key}_{best_w_act}"] - raw[f"{key}_{chosen_act}"]
            w_lead_vs_chosen[key] = dict(
                gain_best_w=float(raw[f"{key}_{best_w_act}"].mean()),
                gain_chosen=float(raw[f"{key}_{chosen_act}"].mean()),
                diff=float(diff.mean()),
                lcb95=float(_lcb(diff)),
                ucb95=float(-_lcb(-diff)),
            )
        levels_attr.append(
            dict(
                samples_per_scramble=draws,
                raw=raw,
                legacy_gap=float(old.mean()),
                legacy_gap_lcb95=float(_lcb(old)),
                comparisons_best_l2_vs_chosen=comps,
                comparisons_best_w_vs_chosen=w_lead_vs_chosen,
            )
        )

    attr_out = dict(
        problem=s.problem,
        seed=s.seed,
        budget=s.budget,
        spent=s.spent,
        fraction=s.fraction,
        n_paid=s.n_paid,
        n_eligible=s.n_eligible,
        n_actions=s.n_actions,
        seed_tag=_TAG,
        scrambles=args.scrambles,
        power=args.power,
        pre_state=baseline,
        named_actions=dict(
            best_l2=dict(action=best_l2_act, site=int(s.site_ids[best_l2_act]), b=int(s.b[best_l2_act])),
            chosen=dict(action=chosen_act, site=int(s.site_ids[chosen_act]), b=int(s.b[chosen_act])),
            best_w=dict(action=best_w_act, site=int(s.site_ids[best_w_act]), b=int(s.b[best_w_act])),
            single_w=dict(action=single_w_act, site=int(s.site_ids[single_w_act]), b=int(s.b[single_w_act])),
        ),
        levels=levels_attr,
    )
    _write_json(out_dir / "attribution_mg_b1000.json", attr_out)
    print(json.dumps(dict(named_actions=attr_out["named_actions"], fine_comparisons=levels_attr[1]["comparisons_best_l2_vs_chosen"], best_w_vs_chosen=levels_attr[1]["comparisons_best_w_vs_chosen"], ranks_tracked={k: v["tracked"] for k, v in (("legacy_l2", ranks_out["legacy_l2"]), ("neutral_l2", ranks_out["neutral_l2"]), ("sharp_w", ranks_out["sharp_w"]))}), indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sh = sub.add_parser("shard")
    sh.add_argument("--snapshot-file", type=Path, required=True)
    sh.add_argument("--objective", choices=("legacy_l2", "neutral_l2", "sharp_w"), required=True)
    sh.add_argument("--scrambles", type=int, default=16)
    sh.add_argument("--power", type=int, default=9)
    sh.add_argument("--scramble-start", type=int, required=True)
    sh.add_argument("--scramble-end", type=int, required=True)
    sh.add_argument("--action-start", type=int, default=0)
    sh.add_argument("--action-end", type=int)
    sh.add_argument("--out-file", type=Path, required=True)

    mg = sub.add_parser("merge")
    mg.add_argument("--snapshot-file", type=Path, required=True)
    mg.add_argument("--shard-dir", type=Path, required=True)
    mg.add_argument("--out-dir", type=Path, required=True)
    mg.add_argument("--scrambles", type=int, default=16)
    mg.add_argument("--power", type=int, default=9)

    args = parser.parse_args()
    with threadpool_limits(1):
        if args.cmd == "shard":
            run_shard(args)
        else:
            run_merge_and_attribute(args)


if __name__ == "__main__":
    main()
