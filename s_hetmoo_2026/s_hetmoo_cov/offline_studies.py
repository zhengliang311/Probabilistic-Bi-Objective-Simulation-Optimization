"""Offline report and action comparisons on frozen archives.

Run with python -B -m s_hetmoo_cov.offline_studies from s_hetmoo_2026.
All action gains are differences from the corresponding pre-state optimum,
in normalized area per call. Scrambles are the units of numerical inference.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from fractions import Fraction
import json
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

import numpy as np
from scipy.special import ndtr, ndtri
from scipy.stats import qmc, rankdata, t as student
from threadpoolctl import threadpool_limits

from s_hetmoo_v8._batch_dp_c_v8 import solve_batch as _legacy_batch
from s_hetmoo_v8.pareto_dp_v8 import solve_robust_pareto_all_deletions
from ._coverage_dp_c import solve_batch_coverage_w, solve_batch_neutral_l2
from .coverage_dp import (evaluate_neutral_l2, evaluate_sharp_w, realized_utilities,
                          solve_coverage_all_deletions, solve_neutral_l2)


PROBLEMS = ("Microgrid-BESS-24", "ED-Staff-24", "Het-RZDT2")
FRACTIONS = (0., .25, .50, .75, .95)
_TAG = 99
_META = ("problem", "seed", "budget", "fraction_idx", "fraction", "spent", "n_actions",
         "n_paid", "n_eligible", "chosen", "lower", "score", "power", "scrambles")
_SOLVERS = {"sharp_w": (solve_coverage_all_deletions, solve_batch_coverage_w),
            "neutral_l2": (solve_neutral_l2, solve_batch_neutral_l2)}


def _write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, allow_nan=False, default=lambda x: x.tolist())
                    + "\n", encoding="utf-8")


def _load_snapshot(path, *, menu_only=False):
    with np.load(path) as data:
        fields = (*_META, "site_ids", "b", "f", "p") if menu_only else data.files
        s = SimpleNamespace(**{k: data[k].item() if k in _META else data[k] for k in fields})
    if (s.problem not in PROBLEMS or s.seed not in range(100, 105) or s.budget not in (300, 800)
            or s.fraction_idx not in range(len(FRACTIONS)) or s.fraction != FRACTIONS[s.fraction_idx]
            or s.f.shape != (s.n_paid, 2) or s.p.shape != (s.n_paid,)
            or s.site_ids.shape != (s.n_actions,) or s.b.shape != (s.n_actions,)
            or not 0 <= s.chosen < s.n_actions):
        raise ValueError(f"Invalid Stage-A0 snapshot metadata in {path}")
    return s


def _normals(s, r, power):
    seq = np.random.SeedSequence([s.seed, _TAG, s.spent, r])
    u = qmc.Sobol(3, scramble=True, seed=np.random.default_rng(seq)).random_base2(power + 1)
    return ndtri(np.clip(u, np.finfo(float).tiny, np.nextafter(1., 0.)))


def _rank_update(p, a, z):
    sd = np.sqrt((1. - a) * (1. + a))
    x = ndtri(p) + a * z
    return np.where(sd == 0., x >= 0., ndtr(x / np.where(sd > 0., sd, 1.)))


def _posterior(s, action, normals, *, single=False):
    """Stage-A0 common innovations, optionally moving only the queried site."""
    sid, b, rho = s.site_ids[action], s.b[action], s.rho[action]
    n = len(s.p)
    pi = np.empty((len(normals), n + 1))
    f = np.empty((*pi.shape, 2))
    f[:, n] = s.means[action] + s.sds[action] * normals[:, :2]
    pi[:, n] = _rank_update(s.admission[action], rho, normals[:, 2])
    if single:
        f[:, :n], pi[:, :n] = s.f, s.p
        if sid < n:
            f[:, sid], pi[:, sid] = f[:, n], pi[:, n]
    else:
        denom = np.sqrt(s.v[sid] + s.noise[sid] / b)
        load = s.objective_load[:, sid].T
        slope = np.divide(load, denom, out=np.zeros_like(load), where=denom > 0.)
        f[:, :n] = s.f + normals[:, None, :2] * slope
        pi[:, :n] = _rank_update(s.p, s.corr[sid] * rho, normals[:, 2, None])
    if sid < n:
        pi[:, n] = 0.  # A repeat already appears among the paid sites.
    return f, pi


def _margin(x):
    return student.ppf(.95, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))


def _lcb(x):
    return x.mean() - _margin(x)


def _ratio(num, den):
    """Paired one-sided Fieller bound, identified by a positive denominator LCB."""
    mean_num, mean_den = num.mean(), den.mean()
    estimate = mean_num / mean_den if mean_den > 0. else None
    lower = None
    if _lcb(den) > 0.:
        scale = student.ppf(.95, len(num) - 1)**2 / len(num)
        cov, vd = np.cov(num, den)[:, 1] * scale
        # Center at the point estimate to avoid cancellation near exact ratios.
        a = mean_den**2 - vd
        h = estimate * vd - cov
        residual = scale * np.var(num - estimate * den, ddof=1)
        lower = estimate + (h - np.sqrt(h*h + a*residual)) / a
    return dict(estimate=estimate, fieller_lcb95=lower)


def _mg_level(raw, draws):
    old = raw["leg_226"] - raw["leg_1755"]
    gaps = {}
    for key in ("neu", "locked", "w"):
        new = raw[key + "_226"] - raw[key + "_1755"]
        contrast = .5 * old - new
        gaps[key] = dict(gap=new.mean(), gap_lcb95=_lcb(new), gap_ucb95=-_lcb(-new),
                         fraction_removed=_ratio(old - new, old),
                         signed_half_contrast=contrast.mean(), signed_half_lcb95=_lcb(contrast),
                         rank_reversal=bool(old.mean() > 0. > new.mean()))
    forbidden = {k: dict(share_of_gain=_ratio(raw[k], raw["leg_226"]),
                         share_of_gap=_ratio(raw[k], old)) for k in ("pair_226", "cluster_226")}
    return dict(samples_per_scramble=draws, raw=raw, means={k: v.mean() for k, v in raw.items()},
                lcb95={k: _lcb(v) for k, v in raw.items()}, legacy_gap=old.mean(),
                legacy_gap_lcb95=_lcb(old), comparisons=gaps, forbidding=forbidden)


def attribution_mg(snapshot_file, out_json, scrambles=16, power=9):
    s = _load_snapshot(snapshot_file)
    if ((s.problem, s.budget, s.seed, s.fraction_idx) != ("Microgrid-BESS-24", 800, 100, 1)
            or (s.site_ids[s.chosen], s.b[s.chosen]) != (1755, 2) or not 211 < len(s.p) <= 226):
        raise ValueError("Expected MG seed 100 fraction .25 with paid 210/211 and chosen (1755, 2)")
    if scrambles < 2 or power < 0:
        raise ValueError("Need at least two scrambles and nonnegative power")
    challenger, = np.flatnonzero((s.site_ids == 226) & (s.b == 1))
    pre = solve_robust_pareto_all_deletions(s.f, s.p)
    if abs(pre.lower - s.lower) > 1.e-12:
        raise ValueError("Legacy optimum disagrees with frozen pre-state")
    witness = getattr(s, "witness_ids", pre.indices)
    baseline = dict(leg=pre.lower, neu=solve_neutral_l2(s.f, s.p).value,
                    w=solve_coverage_all_deletions(s.f, s.p).value,
                    locked=evaluate_neutral_l2(s.f, s.p, witness))
    arrays = {}
    for r in range(scrambles):
        z = _normals(s, r, power)
        values = {}
        for action in (challenger, s.chosen):
            sid, b = s.site_ids[action], s.b[action]
            f, p = _posterior(s, action, z)
            # Locked neutral prices use legacy optimizers both before and after
            # the update. Obtain the witnesses and deletion queries together.
            leg = _legacy_batch(f, p, witness)
            locked = np.empty_like(leg)
            deletions = np.empty((len(z), 2))
            for k, (fk, pk) in enumerate(zip(f, p)):
                sol = solve_robust_pareto_all_deletions(fk, pk)
                if abs(sol.lower - leg[k]) > 1.e-12:
                    raise ArithmeticError("Legacy reference and witness optimum disagree")
                locked[k] = evaluate_neutral_l2(fk, pk, sol.indices)
                if sid == 226:
                    # Site 226 is an opening, stored in the FINAL column.
                    deletions[k] = sol.deletion_values[[-1, 211]]
            for name, scores in (("leg", leg), ("locked", locked),
                                 ("neu", solve_batch_neutral_l2(f, p)),
                                 ("w", solve_batch_coverage_w(f, p))):
                values[f"{name}_{sid}"] = (scores - baseline[name]) / b
            if sid == 226:
                values["pair_226"] = (leg - deletions.max(axis=1)) / b
                p[:, [210, 211]] = 0.
                without_group = _legacy_batch(f, p, witness)
                values["cluster_226"] = (leg - np.maximum(deletions[:, 0], without_group)) / b
        for key, v in values.items():
            if r == 0:
                arrays[key] = np.empty((2, scrambles))
            arrays[key][:, r] = v[:2**power].mean(), v.mean()
    levels = [_mg_level({k: v[i] for k, v in arrays.items()}, 2**(power+i)) for i in (0, 1)]
    result = dict(problem=s.problem, seed=s.seed, budget=s.budget, spent=s.spent, fraction=s.fraction,
                  seed_tag=_TAG, scrambles=scrambles, power=power, pre_state=baseline, levels=levels)
    _write_json(out_json, result)
    return result


def _identity(s, args):
    meta = {k: getattr(s, k) for k in _META}
    meta.update(snapshot_power=s.power, snapshot_scrambles=s.scrambles, seed_tag=_TAG,
                power=args.power, scrambles=args.scrambles, objective=args.objective)
    return meta


def _snapshots(args, *, shard=False):
    if args.snapshot_file is not None:
        s = _load_snapshot(args.snapshot_file, menu_only=not shard)
        if (args.problem not in (None, s.problem) or args.seed not in (None, s.seed)
                or args.fraction_idx not in (None, s.fraction_idx)):
            raise ValueError("Requested snapshot identity does not match file")
        return [s]
    if args.snapshot_dir is None or args.problem is None or (shard and args.fraction_idx is None):
        raise ValueError("Use --snapshot-file or --snapshot-dir --problem [--fraction-idx for shard]")
    seed = 100 if args.seed is None else args.seed
    indices = range(len(FRACTIONS)) if args.fraction_idx is None else [args.fraction_idx]
    snapshots = []
    for i in indices:
        s = _load_snapshot(args.snapshot_dir / f"{args.problem}_s{seed}_frac{i}.npz",
                           menu_only=not shard)
        if (s.problem, s.seed, s.fraction_idx) != (args.problem, seed, i):
            raise ValueError(f"Wrong snapshot metadata for fraction {i}")
        snapshots.append(s)
    if len({s.budget for s in snapshots}) > 1:
        raise ValueError("Cannot pool different budgets")
    return snapshots


def full_menu_shard(args):
    s, = _snapshots(args, shard=True)
    start, end, first = args.scramble_start, args.scramble_end, args.action_start
    last = s.n_actions if args.action_end is None else args.action_end
    if not (0 <= start < end <= args.scrambles and 0 <= first < last <= s.n_actions):
        raise ValueError("Invalid scramble or action interval")
    solver, batch = _SOLVERS[args.objective]
    current = solver(s.f, s.p).value
    coupled = np.empty((end - start, 2, last - first))
    single = np.empty_like(coupled)
    for r in range(start, end):
        z = _normals(s, r, args.power)
        for a in range(first, last):
            for local, dest in ((False, coupled), (True, single)):
                # Full report reoptimization in both experiments. In the
                # single-site experiment no other paid site changes.
                f, p = _posterior(s, a, z, single=local)
                gain = (batch(f, p) - current) / s.b[a]
                dest[r-start, :, a-first] = gain[:2**args.power].mean(), gain.mean()
    args.out_file.parent.mkdir(parents=True, exist_ok=True)
    np.savez(args.out_file, **_identity(s, args), scramble_start=start, scramble_end=end,
             action_start=first, action_end=last, estimates=coupled, single_estimates=single)


def _assembled(args, snapshots):
    meta = {s.fraction_idx: _identity(s, args) for s in snapshots}
    seen = {i: np.zeros((args.scrambles, t["n_actions"]), bool) for i, t in meta.items()}
    tables = {i: np.empty((2, args.scrambles, 2, t["n_actions"])) for i, t in meta.items()}
    for path in sorted(args.shard_dir.glob("*.npz")):
        with np.load(path) as shard:
            if "objective" not in shard:  # The input directory may also contain snapshots.
                continue
            i = shard["fraction_idx"].item()
            if i not in meta or any(shard[k].item() != meta[i][k] for k in ("objective", "seed", "problem")):
                continue
            if any(shard[k].item() != v for k, v in meta[i].items()):
                raise ValueError(f"Shard metadata mismatch in {path}")
            start, end, first, last = (shard[k].item() for k in
                                       ("scramble_start", "scramble_end", "action_start", "action_end"))
            if not (0 <= start < end <= args.scrambles and 0 <= first < last <= seen[i].shape[1]):
                raise ValueError(f"Invalid scramble or action interval in {path}")
            tile = seen[i][start:end, first:last]
            if tile.any():
                raise ValueError(f"Overlapping or duplicate tile in {path}")
            for dest, name in zip(tables[i], ("estimates", "single_estimates")):
                target = dest[start:end, :, first:last]
                data = shard[name]
                if data.shape != target.shape or not np.isfinite(data).all():
                    raise ValueError(f"Invalid {name} in {path}")
                target[:] = data
            tile[:] = True
    for i, covered in seen.items():
        if not covered.all():
            r, a = np.unravel_index(covered.argmin(), covered.shape)
            raise ValueError(f"Missing coverage at fraction {i}, scramble {r}, action {a}")
    return tables


def _menu_level(s, draws, local, samples):
    scores, single = draws.mean(0), local.mean(0)
    best, best_local = scores.argmax(), single.argmax()
    split = len(draws) // 2
    # Select both competitors and fix the activity indicator without seeing
    # any of the second-half coupled draws used to compare them.
    selection = draws[:split].mean(0)
    challenger, local_choice = selection.argmax(), local[:split].mean(0).argmax()
    active = bool(selection[challenger] > 0.)
    check = draws[split:, challenger]
    raw = {"challenger": check, "positive_gain": check * active}
    for key, a in (("chosen", s.chosen), ("single_site", local_choice)):
        raw[key] = draws[split:, a]
        raw["loss_" + key] = check - raw[key]
        raw["contrast_" + key] = raw["loss_" + key] - .10 * raw["positive_gain"]

    def detail(a):
        return dict(action=a, site=s.site_ids[a], b=s.b[a], gain=scores[a], single_gain=single[a])

    def heldout_detail(a):
        gain = float(draws[split:, a].mean())
        single_gain = float(local[split:, a].mean())
        return dict(action=a, site=s.site_ids[a], b=s.b[a], gain=gain, single_gain=single_gain,
                    selection_gain=float(selection[a]), selection_single_gain=float(local[:split, a].mean()),
                    heldout_gain=gain, heldout_single_gain=single_gain,
                    all_scramble_gain=float(scores[a]), all_scramble_single_gain=float(single[a]))

    return dict(samples_per_scramble=samples, best=detail(best), chosen=detail(s.chosen),
                single_site=detail(best_local), heldout_challenger=heldout_detail(challenger),
                heldout_single_site=heldout_detail(local_choice), reference_active=active, heldout=raw,
                loss_chosen=scores[best]-scores[s.chosen], loss_single_site=scores[best]-scores[best_local])


def _regret(fractions, key):
    levels = []
    contrasts = []
    for level in (0, 1):
        rows = [f["levels"][level] for f in fractions]
        loss = np.mean([r["loss_" + key] for r in rows])
        gain = np.mean([max(0., r["best"]["gain"]) for r in rows])
        raw = {k: np.mean([r["heldout"][k] for r in rows], axis=0)
               for k in ("loss_" + key, "positive_gain", "contrast_" + key)}
        den, num = raw["positive_gain"], raw["loss_" + key]
        contrasts.append(raw["contrast_" + key])
        levels.append(dict(samples_per_scramble=rows[0]["samples_per_scramble"],
                           mean_loss=loss, mean_positive_gain=gain,
                           relative_loss=loss/gain if gain > 0. else None,
                           heldout=raw, heldout_mean_loss=num.mean(), heldout_positive_gain=den.mean(),
                           heldout_relative_loss=_ratio(num, den), loss_lcb95=_lcb(num),
                           positive_gain_lcb95=_lcb(den), contrast_lcb95=_lcb(contrasts[-1])))
    delta = contrasts[1] - contrasts[0]
    return dict(levels=levels, doubling_shift=delta.mean(),
                stable=bool(abs(delta.mean()) <= _margin(delta) + 1.e-12))


def full_menu_merge(args):
    snapshots = _snapshots(args)
    tables = _assembled(args, snapshots)
    fractions = []
    for s in snapshots:
        coupled, single = tables[s.fraction_idx]
        levels = [_menu_level(s, coupled[:, i], single[:, i], 2**(args.power + i)) for i in (0, 1)]
        current = _SOLVERS[args.objective][0](s.f, s.p).value
        fractions.append(dict(fraction=s.fraction, spent=s.spent, actions=s.n_actions,
                              paid_sites=s.n_paid, current=current, levels=levels))
    result = dict(objective=args.objective, seed=snapshots[0].seed, budget=snapshots[0].budget,
                  problem=snapshots[0].problem, seed_tag=_TAG, scrambles=args.scrambles, power=args.power,
                  fractions=fractions, regret={k: _regret(fractions, k) for k in ("chosen", "single_site")})
    _write_json(args.out_json, result)
    return result


_EXTERNAL = ("BoTorch-qLogNEHVI", "SAASBO-cMOO", "MORBO-c", "hetGP-cParEGO", "SK-MOO-MOCBA")


def _signed_rank(diff):
    """Exact two-sided Wilcoxon test by sign permutations, including tied ranks."""
    diff = diff[diff != 0.]
    ranks = np.rint(2 * rankdata(np.abs(diff))).astype(int)
    # A polynomial coefficient counts assignments with that positive rank sum.
    counts = np.zeros(ranks.sum() + 1, dtype=np.int64)
    counts[0] = 1
    for r in ranks:
        counts[r:] += counts[:-r]
    smaller = min(ranks[diff < 0].sum(), ranks[diff > 0].sum())
    return min(1., 2 * int(counts[:smaller+1].sum()) / (2 ** len(diff)))


def _contrasts(groups):
    """Pair by seed. Each problem, budget and utility has five planned comparisons."""
    rows = []
    for (problem, budget, method), anchor in sorted(groups.items()):
        if method != "SHetKG":
            continue
        family = []
        for other in _EXTERNAL:
            comp = groups.get((problem, budget, other), {})
            seeds = sorted(anchor.keys() & comp.keys())
            if not seeds:
                continue
            row = dict(problem=problem, budget=budget, comparator=other,
                       n_paired=len(seeds), seeds=seeds)
            for metric in ("u_excl", "u_cov"):
                diff = np.array([getattr(anchor[s][0], metric) - getattr(comp[s][0], metric)
                                 for s in seeds])
                row[metric + "_diff"] = diff.mean()
                row[metric + "_p"] = _signed_rank(diff)
            family.append(row)
        for metric in ("u_excl", "u_cov"):
            adjusted = 0.
            for i, row in enumerate(sorted(family, key=lambda x: x[metric + "_p"])):
                adjusted = max(adjusted, min(1., (len(_EXTERNAL)-i) * row[metric + "_p"]))
                row[metric + "_holm"] = adjusted
        for row in family:
            row["sign_flip"] = bool(row["u_excl_diff"] * row["u_cov_diff"] < 0.)
            row["significance_flip"] = (row["u_excl_holm"] <= .05) != (row["u_cov_holm"] <= .05)
        rows.extend(family)
    return rows


def _score_record(record, prob):
    """Use the final saved report. Operational outcomes are never resimulated."""
    sites = record["recommended_x"]
    ops = record["problem"] in PROBLEMS[:2]
    if ops:
        f = np.asarray(record["oos_f12"], float).reshape(-1, 2)
        v = np.asarray(record["oos_viol_probs"], float)
        if not np.isfinite(v).all():
            raise ValueError("Missing OOS violation probabilities")
        feasible = v <= prob.alpha
    elif len(sites):
        x = np.asarray(sites, dtype=int)
        f, feasible = prob.true_means(x)[:, :2], prob.is_truly_feasible(x)
    else:
        f, feasible = np.empty((0, 2)), np.empty(0, bool)
    n = len(sites)
    if (len(f) != n or feasible.shape != (n,) or record.get("n_rec", n) != n
            or not np.isfinite(f).all()):
        raise ValueError("Incomplete report outcomes")
    ref = np.asarray(prob.hv_ref)
    u = realized_utilities(f / ref, feasible)
    cvr = Fraction(n - int(feasible.sum()), n) if n else Fraction(1)
    hv = u.h_pos * ref.prod()
    if not ops:
        # The frozen synthetic tables report the ratio to the reference front.
        if record.get("hv_ratio") is not None:
            hv = float(record["hv_ratio"])
        else:
            hv /= record.get("true_hv") or prob.reference_front()[2]
    return u, cvr, float(hv)


def _summarize(key, runs):
    problem, budget, method = key
    u, cvr, hv = zip(*runs.values())
    risk = sum(cvr) / len(cvr)
    bonus = [v.redundancy_bonus for v in u]
    excl = np.mean([v.u_excl for v in u])
    cov = np.mean([v.u_cov for v in u])
    return dict(problem=problem, budget=budget, method=method, n_runs=len(u),
                hv_mean=np.mean(hv), cvr_exact=str(risk), cvr_mean=float(risk),
                u_excl_mean=excl, u_cov_mean=cov, redundancy_bonus_mean=np.mean(bonus),
                redundancy_bonus_max=max(bonus),
                b_ge2_positive_rate=np.mean([v.b_ge2 > 1e-12 for v in u]),
                u_excl_minus_u_cov_share=np.mean(bonus) / excl if excl != 0. else None)


def dual_utility_audit(results_dir, dataset, out_json, out_csv):
    """Deduplicate completed rows by problem, budget, method and seed."""
    from s_hetmoo_v2.runner_v2 import _build_problem

    seeds = range(200, 220) if dataset == "shetkg_prod" else range(100, 105)
    problems, groups = {}, defaultdict(dict)
    duplicates = checked = incomplete = 0
    max_error = 0.
    missing, verified = set(), set()
    fields = ("problem", "budget", "method", "seed")
    for path in sorted(Path(results_dir).rglob("*.jsonl")):
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                if not line.strip():
                    continue
                rec = json.loads(line)
                if not all(k in rec for k in fields) or rec["seed"] not in seeds:
                    continue
                key = tuple(rec[k] for k in fields)
                problem, budget, method, seed = key
                if rec.get("total_evals", budget) != budget or rec.get("error"):
                    incomplete += 1
                    continue
                if rec.get("recommended_x") is None:
                    missing.add(key)
                    continue
                if problem not in problems:
                    problems[problem] = _build_problem(problem)
                scored = _score_record(rec, problems[problem])
                if "u_beta" in rec:
                    err = abs(scored[0].u_excl - float(rec["u_beta"]))
                    if not err <= 1.e-9:
                        raise ValueError(f"u_beta mismatch for {key} in {path}: {err:g}")
                    max_error = max(max_error, err)
                    verified.add(key)
                    checked += 1
                runs = groups[key[:3]]
                if seed in runs:
                    if runs[seed] != scored:
                        raise ValueError(f"Conflicting completed reports for {key}")
                    duplicates += 1
                runs[seed] = scored
    if not groups:
        raise ValueError(f"No completed {dataset} records with recommended_x in {results_dir}")
    cells = [_summarize(key, runs) for key, runs in sorted(groups.items())]
    incomplete_cells = [dict(problem=p, budget=b, method=m, missing_seeds=sorted(set(seeds) - runs.keys()))
                        for (p, b, m), runs in sorted(groups.items()) if len(runs) < len(seeds)]
    absent = Counter((p, b, m) for p, b, m, s in missing if s not in groups.get((p, b, m), {}))
    result = dict(dataset=dataset, n_runs=sum(r["n_runs"] for r in cells),
                  duplicate_rows=duplicates, incomplete_rows=incomplete, incomplete_cells=incomplete_cells,
                  missing_reports=[dict(problem=p, budget=b, method=m, count=n)
                                   for (p, b, m), n in sorted(absent.items())],
                  stored_u_beta_checked=len(verified), stored_rows_checked=checked,
                  max_stored_error=max_error if checked else None, cells=cells, contrasts=_contrasts(groups),
                  hv_units="Physical feasible HV for operational cases, reference HV ratio for synthetic cases",
                  share_definition="Mean redundancy bonus divided by mean U_excl, null at zero",
                  inference="Exact two-sided signed ranks, Holm within problem, budget and utility across five baselines")
    _write_json(out_json, result)
    out_csv = Path(out_csv)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(cells[0]))
        writer.writeheader()
        writer.writerows(cells)
    return result


def _legacy_score(f, p, indices):
    """Last-two strip price of a fixed portfolio in increasing x order."""
    if not len(indices):
        return 0.
    ids = indices[np.argsort(f[indices, 0])]
    x, y = f[ids].T
    prev_y = np.r_[1., y[:-1]]
    density = (prev_y - y) * (4*p[ids] - 3)
    density += (1. - prev_y) * np.maximum(p[ids], np.r_[0., p[ids[:-1]]])
    return float(np.diff(x, append=1.) @ density)


def _selectors(f, p):
    from s_hetmoo_v2.voi_kg import select_bayes_optimal_frontier

    eligible = (p >= .75) & np.all(f < 1., axis=1)
    rows = {}
    for name, selector in (("mean_pareto", select_bayes_optimal_frontier),
                           ("l2", solve_robust_pareto_all_deletions),
                           ("w", solve_coverage_all_deletions)):
        start = perf_counter()
        sol = selector(f, p, beta_risk=.25)
        ms = 1000 * (perf_counter() - start)
        ids = sol[0] if name == "mean_pareto" else sol.indices
        dominated, safer = [], []
        for i in ids:
            dom = eligible & (f <= f[i]).all(1) & (f < f[i]).any(1)
            if dom.any():
                dominated.append(i)
                if p[i] > p[dom].max():
                    safer.append(i)
        l2, w = _legacy_score(f, p, ids), evaluate_sharp_w(f, p, ids)
        if ((name == "l2" and abs(sol.lower - l2) > 1e-12)
                or (name == "w" and abs(sol.value - w) > 1e-12)):
            raise ArithmeticError(f"{name} portfolio disagrees with the optimum")
        rows[name] = dict(wall_ms=ms, size=len(ids), indices=ids,
                          dominated_eligible=len(dominated), dominated_eligible_indices=dominated,
                          dominated_safer=len(safer), dominated_indices=safer, l2=l2, w=w)
    return dict(n_paid=len(p), n_eligible=int(eligible.sum()), selectors=rows,
                w_gap=rows["w"]["w"] - rows["mean_pareto"]["w"],
                l2_gap=rows["l2"]["l2"] - rows["mean_pareto"]["l2"])


def terminal_selector_audit(snapshot_dir, out_json):
    """Only paid archive fields are needed. Do not load the action covariance arrays."""
    snapshots = []
    for problem in PROBLEMS:
        for i, fraction in enumerate(FRACTIONS):
            path = Path(snapshot_dir) / f"{problem}_s100_frac{i}.npz"
            with np.load(path) as data:
                f, p = data["f"], data["p"]
                fields = ("problem", "seed", "budget", "fraction_idx", "fraction", "n_paid")
                if tuple(data[k].item() for k in fields) != (problem, 100, 800, i, fraction, len(p)):
                    raise ValueError(f"Wrong paid archive identity in {path}")
                result = _selectors(f, p)
                if (result["n_eligible"] != data["n_eligible"].item()
                        or abs(result["selectors"]["l2"]["l2"] - data["lower"].item()) > 1e-12):
                    raise ValueError(f"Paid archive differs from the frozen solution in {path}")
                snapshots.append(dict(problem=problem, fraction=fraction, spent=data["spent"].item(),
                                      **result))
    report = dict(seed=100, budget=800, beta_risk=.25, mean_pareto_min_excl_hv=1.e-4,
                  snapshots=snapshots)
    _write_json(out_json, report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    mg = commands.add_parser("attribution-mg")
    mg.add_argument("--snapshot-file", type=Path, required=True)
    shard = commands.add_parser("full-menu-shard")
    merge = commands.add_parser("full-menu-merge")
    for p in (mg, shard, merge):
        p.add_argument("--scrambles", type=int, default=16)
        p.add_argument("--power", type=int, default=9, help="log2 coarse sample count, doubled for fine")
    for p in (shard, merge):
        p.add_argument("--objective", choices=_SOLVERS, required=True)
        src = p.add_mutually_exclusive_group(required=True)
        src.add_argument("--snapshot-file", type=Path)
        src.add_argument("--snapshot-dir", type=Path)
        p.add_argument("--problem", choices=PROBLEMS)
        p.add_argument("--seed", type=int, choices=range(100, 105))
        p.add_argument("--fraction-idx", type=int, choices=range(len(FRACTIONS)))
    shard.add_argument("--scramble-start", type=int, required=True)
    shard.add_argument("--scramble-end", type=int, required=True, help="Exclusive")
    shard.add_argument("--action-start", type=int, default=0)
    shard.add_argument("--action-end", type=int, help="Exclusive")
    shard.add_argument("--out-file", type=Path, required=True)
    merge.add_argument("--shard-dir", type=Path, required=True)
    dual = commands.add_parser("dual-utility-audit")
    dual.add_argument("--results-dir", type=Path, required=True)
    dual.add_argument("--dataset", choices=("fh_dev", "shetkg_prod", "v72_mech"), required=True)
    dual.add_argument("--out-csv", type=Path, required=True)
    terminal = commands.add_parser("terminal-selector-audit")
    terminal.add_argument("--snapshot-dir", type=Path, required=True)
    for p in (mg, merge, dual, terminal):
        p.add_argument("--out-json", type=Path, required=True)
    args = parser.parse_args(argv)
    with threadpool_limits(1):
        if args.command == "attribution-mg":
            attribution_mg(args.snapshot_file, args.out_json, args.scrambles, args.power)
        elif args.command in ("full-menu-shard", "full-menu-merge"):
            if args.scrambles < 4 or args.scrambles % 2 or args.power < 0:
                parser.error("Use an even number of scrambles >= 4 and nonnegative power")
            if args.command == "full-menu-shard":
                full_menu_shard(args)
            else:
                full_menu_merge(args)
        elif args.command == "dual-utility-audit":
            dual_utility_audit(args.results_dir, args.dataset, args.out_json, args.out_csv)
        else:
            terminal_selector_audit(args.snapshot_dir, args.out_json)


if __name__ == "__main__":
    main()
