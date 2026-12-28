"""Local A0 verification and single-worker profiling. Print results to stdout.

--quick runs the full 300-call policy on one operational problem with a
low-resolution diagnostic. Omit it for the 800-call profile and the nested
high-resolution reference. No simulation observations enter the reference.
For distributed integration, save-snapshots runs the policy once. Each
regret-shard reads one snapshot and uses half-open scramble and action intervals.
merge-regret checks coverage and computes the same two nested contrasts.
"""
from __future__ import annotations

import argparse
from copy import copy, deepcopy
from dataclasses import replace
import json
from pathlib import Path
import sys
from time import perf_counter
from types import SimpleNamespace
from unittest.mock import patch

if __package__ in (None, ""):
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    __package__ = "s_hetmoo_v8"

import numpy as np
from scipy.fft import dct
from scipy.special import ndtr, ndtri
from scipy.stats import qmc, t as student
from threadpoolctl import threadpool_limits

from .optimizer_v8 import (RPRHetKGOptimizer, build_problem, check_seed, parent_equivalence,
                           DEV_SEEDS, _menu, _join)
from .pareto_dp_v8 import (solve_robust_pareto_all_deletions as hull,
                           solve_robust_pareto_cubic as cubic)
from . import analytic_switch_v8 as switch, surrogate_v8 as surrogate
from .analytic_switch_v8 import Menu, T
from .surrogate_v8 import CachedWoodburyGP
from s_hetmoo_v2.woodbury_reml import recondition_woodbury_reml_model
from s_hetmoo_v7_2 import optimizer_v7_2 as old

PROBLEMS = ("Microgrid-BESS-24", "ED-Staff-24", "Het-RZDT2")
FRACTIONS = (0., .25, .50, .75, .95)


def plain(x):
    return x.item() if isinstance(x, np.generic) else x.tolist()


def emit(label, record):
    print(json.dumps({label: record}, allow_nan=False, default=plain), flush=True)


def _timed(call, prepare=lambda: (), repeats=5):
    times = []
    for _ in range(repeats):
        args = prepare()
        start = perf_counter()
        result = call(*args)
        times.append(perf_counter()-start)
    return 1000*float(np.median(times)), result


def benchmarks(seed):
    """Wall times on a dense strict antichain and a fixed REML fixture."""
    check_seed(seed)
    rng = np.random.default_rng(seed)
    for m in (200, 600):
        f = np.column_stack((np.arange(m), np.arange(m)[::-1])) / m
        p = rng.uniform(.75, 1., m)
        slow, a = _timed(lambda: cubic(f, p), repeats=3)
        fast, b = _timed(lambda: hull(f, p), repeats=3)
        error = float(np.max(abs(a.deletion_values-b.deletion_values)))
        if error > 1.e-10 or abs(a.lower-b.lower) > 1.e-10 or abs(a.upper-b.upper) > 1.e-10:
            raise ArithmeticError("inconsistent pair DP")
        emit("DP", dict(m=m, cubic_ms=slow, hull_ms=fast, speedup=slow/fast, max_error=error))
    m, dim = 300, 24
    prev = SimpleNamespace(basis_type="box", y_shift=0., y_scale=1., z_center=np.full(dim,.5),
        dim=dim, log_sf2=0., log_slin2=-1., log_phi=np.log(.05+.2*np.cos(np.arange(dim)/3)**2),
        psi_mean=np.zeros(dim+1), psi_std=np.ones(dim+1), sel_var_cols=[0,1],
        beta_eta=np.array([-2., .1, -.3]), c_kappa=1., jitter=1.e-6, ell_reml_hom=0.,
        eta_bounds=(-6.,1.))
    u = rng.integers(11, size=(m+1, dim))/10.
    n = 1.+(np.arange(m)%7 == 0)
    y = np.sin(np.arange(m)*.42)
    ss = .1*(n-1.)
    gp = recondition_woodbury_reml_model(prev, u[:m], n, y, ss)
    cache = CachedWoodburyGP(gp)
    for edit in ("repeat", "append"):
        if edit == "repeat":
            nc, yc = n.copy(), y.copy()
            nc[3] += 1
            yc[3] = .7
            args = u[:m], nc, yc, ss
        else:
            args = u, np.r_[n, 1.], np.r_[y, .2], np.r_[ss, 0.]
        slow, a = _timed(lambda: recondition_woodbury_reml_model(gp, *args))
        fast, b = _timed(lambda g: g.recondition(*args), lambda: (deepcopy(cache),))
        error = max(np.max(np.abs(getattr(b, k)-getattr(a, k)))
                    for k in ("Py", "P_diag", "cov_beta_eta", "C_inv_1", "beta0"))
        if error >= 1.e-9 or b.fallback_count:
            raise ArithmeticError("cache fixture failed")
        emit("cache", dict(m=m, edit=edit, full_ms=slow, rank_ms=fast, speedup=slow/fast,
                           max_error=error, legacy_mean_gap=b.legacy_mean_gap))


class FrozenStates:
    """Retain only five in-memory pre-purchase states, never advance the search RNG."""
    def __init__(self, budget):
        self.budget = budget
        self.records = []
        self.copy_sec = 0.

    def __call__(self, opt, s):
        if len(self.records) == len(FRACTIONS):
            return
        fraction = FRACTIONS[len(self.records)]
        target = opt.t0 + round((self.budget-opt.t0)*fraction)
        if s.spent < target:
            return
        start = perf_counter()
        snapshot = copy(opt)
        snapshot.models, snapshot.tail_model = deepcopy((opt.models, opt.tail_model))
        snapshot._key_to_idx = opt._key_to_idx.copy()
        snapshot.on_decision = None
        snapshot.clock = type(opt.clock)()
        self.records.append((fraction, snapshot, s))
        self.copy_sec += perf_counter()-start


def _unique_join(a, b):
    x = np.vstack((a, b))
    return x[np.sort(np.unique(x, axis=0, return_index=True)[1])]


def coverage(opt, s, seed):
    """Compare both frozen proposal operators under one switch index.

    The 640 parent pool is an offline control. The live optimizer always
    generates the full 1,600. v7.2 receives the common ARD and paid report.
    """
    rng = np.random.default_rng(np.random.SeedSequence([seed, s.spent, 640]))
    dim = opt.problem.dim
    axes = np.vstack((np.eye(dim), dct(np.eye(dim), norm="ortho", axis=0)))
    features = [SimpleNamespace(phi=np.exp(.5*g.log_phi), basis=opt.active_basis)
                for g in opt.models]
    paid = s.f, s.v, s.noise, s.p, ndtri(s.p)
    parents = old._parents(paid, s.solution.indices, None, .25, max(s.horizons))
    seen = {x.tobytes() for x in s.x}
    pool, _ = old._pool(opt.problem, old.FHHetKGConfig(), features, s.x[parents], axes, seen,
                        deepcopy(rng))
    small = copy(opt)
    small.cfg = replace(opt.cfg, n_candidates=640)
    subset = small._generate_candidates(s.x, s.pred, s.solution.indices, rng)

    def score(x, k):
        menu = opt.menu_for(s, x, include_paid=False)
        best = opt._price(s, menu, k)
        ids = menu.site_ids[best.top_openings]-len(s.p)
        return float(best.scores[best.winner]), x[ids]

    out = dict(spent=s.spent)
    for name, raw in (("v72_640", pool), ("parent_640", subset), ("parent_1600", s.proposals)):
        before, origins = score(raw, 4 if name == "v72_640" else 3)
        if name == "v72_640":
            sweep = np.vstack((axes, -axes))
            extra = old.projected_lines(np.repeat(origins, len(sweep), axis=0),
                                         np.tile(sweep, (len(origins),1)),
                                         opt.problem.x_lower, opt.problem.x_upper)
            new = old._unique(extra, seen, len(extra))
            extra = np.array(new).reshape(-1, dim)
        elif name == "parent_640":
            snap = replace(s, proposals=raw)
            small._state = snap
            small._polish_top_candidates(origins, s.f[s.solution.indices],
                                         (0., opt.ref[0], 0., opt.ref[1]), False, 0.)
            extra = snap.polish
            small._state = None
        else:
            extra = s.polish
        after = max(before, score(extra, 1)[0]) if len(extra) else before
        out[name] = dict(unique_raw=len(raw), unique_polished=len(_unique_join(raw, extra)),
                         best_raw=before, best_polished=after)
    return out


def _rank_update(q, corr, z):
    """Gaussian rank posterior, including the fully informative threshold."""
    sd = np.sqrt((1.-corr)*(1.+corr))
    x = q + corr*z
    return np.where(sd == 0., x >= 0., ndtr(x/np.where(sd > 0., sd, 1.)))


def _reference_inputs(opt, s):
    # One site for each physical alternative. Include every generated opening,
    # also the ones screened out by the policy, and every repeat and feasible b.
    x = np.vstack((s.x, _unique_join(s.proposals, s.polish)))
    n = len(s.x)
    u = opt.problem.normalize(x)
    f, v, noise = opt._objectives(u[n:])
    tail = opt.tail_model.predict(u[n:])
    paid = opt.tail_model.predict(u[:n], is_train=True)
    menu = _join([_menu(np.arange(n), s.f, s.v, s.noise, s.p, paid.rho, s.horizons),
                  _menu(np.arange(n, len(u)), f, v, noise, tail.pi, tail.rho, s.horizons)])
    original = np.vstack((s.x, s.proposals, s.polish))
    chosen_x = original[s.menu.site_ids[s.winner]]
    chosen_id = int(np.flatnonzero((x == chosen_x).all(1))[0])
    chosen = int(np.flatnonzero((menu.site_ids == chosen_id) & (menu.b == s.menu.b[s.winner]))[0])
    # Full GP conditional covariance to the site whose batch mean is observed.
    # One common Gaussian innovation per response, shared across all paid sites.
    v = np.vstack((s.v, v))
    noise = np.vstack((s.noise, noise))
    objective_load = []
    for k, gp in enumerate(opt.models[:2]):
        cov = gp.posterior_cov(u).T / opt.ref[k]**2
        if opt.deterministic[k]:
            cov.fill(0.)
        cov[np.arange(n), np.arange(n)] = s.v[:, k]
        objective_load.append(cov)
    # The coupled rank law keeps the candidate's prescribed marginal signal
    # while propagating it through the G/T latent crossing correlations.
    corr = opt.tail_model.crossing_correlation(u).T
    corr[np.arange(n), np.arange(n)] = 1.
    return menu, chosen, objective_load, v, noise, corr


def _reference_draws(s, inputs, normals):
    """One value per action and common-random-number draw, in normalized area/call."""
    from ._batch_dp_c_v8 import solve_batch

    menu, _, cov, v, noise, corr = inputs
    n, samples = len(s.p), len(normals)
    gains = np.empty((len(menu.b), samples))
    q = ndtri(s.p)
    # Limit working set in (actions, draws, sites), independent of resolution.
    block = max(1, 600000 // ((n+1)*samples))
    for start in range(0, len(menu.b), block):
        ix = slice(start, start+block)
        ids, b, rho = menu.site_ids[ix], menu.b[ix], menu.rho[ix]
        f = np.empty((len(ids), samples, n+1, 2))
        for k in range(2):
            denom = np.sqrt(v[ids,k]+noise[ids,k]/b)
            slope = np.divide(cov[k][ids], denom[:,None], out=np.zeros((len(ids), n)),
                              where=denom[:,None] > 0.)
            f[:, :, :n, k] = s.f[:, k] + slope[:,None,:]*normals[None,:,k,None]
        f[:, :, n] = menu.means[ix,None,:] + menu.sds[ix,None,:]*normals[None,:,:2]
        pi = np.empty((len(ids), samples, n+1))
        pi[:, :, :n] = _rank_update(q, (corr[ids]*rho[:,None])[:,None,:], normals[None,:,2,None])
        pi[:, :, n] = _rank_update(ndtri(menu.admission[ix,None]), rho[:,None], normals[None,:,2])
        pi[ids < n, :, n] = 0.   # repeats already appear among the n paid sites
        values = solve_batch(f.reshape(-1,n+1,2), pi.reshape(-1,n+1), s.solution.indices)
        gains[ix] = (values.reshape(len(b), samples)-s.solution.lower)/b[:,None]
    return gains


def _reference_estimates(s, inputs, seed, power, start, end):
    estimates = []
    for r in range(start, end):
        # Numerical randomization only. The same first half is retained at 2x.
        seq = np.random.SeedSequence([seed, 3, s.spent, r])
        points = qmc.Sobol(3, scramble=True, seed=np.random.default_rng(seq)).random_base2(power+1)
        normals = ndtri(np.clip(points, np.finfo(float).tiny, np.nextafter(1.,0.)))
        values = _reference_draws(s, inputs, normals)
        estimates.append((values[:, :2**power].mean(1), values.mean(1)))
    return np.array(estimates)


def _reference_report(s, menu, chosen, estimates, power):
    scrambles = len(estimates)
    records, validation = [], []
    for level in range(2):
        draws = estimates[:, level]
        scores = draws.mean(0)
        best, runner = np.argsort(-scores, kind="stable")[:2]
        # Use held-out scrambles for the loss contrast. The in-sample max
        # is optimistic even under common random numbers.
        split = scrambles//2
        selection = draws[:split].mean(0)
        challenger = selection.argmax()
        # Choose both the challenger and the positive-gain state indicator
        # before seeing any of the scrambles used for inference.
        active = bool(selection[challenger] > 0.)
        check = draws[split:, challenger]
        validation.append((check-draws[split:, chosen], check))

        def detail(i):
            return dict(site=int(menu.site_ids[i]), b=int(menu.b[i]), gain=scores[i],
                        p=float(menu.admission[i]), prob_admit=float(T(menu.admission[i], menu.rho[i], .75)))

        records.append(dict(samples_per_scramble=2**(power+level), best=detail(best),
                            chosen=detail(chosen), loss=scores[best]-scores[chosen],
                            top_two_margin=scores[best]-scores[runner],
                            numerical_ties=int(np.sum(scores[best]-scores <= 1.e-12)),
                            heldout_challenger=detail(challenger), reference_active=active))
    gain = dict(spent=s.spent, actions=len(menu.b), paid_sites=len(s.p),
                eligible=len(s.solution.eligible), current=s.solution.lower, analytic=s.score,
                scrambles=scrambles, levels=records)
    return gain, np.array(validation)


def reference(opt, s, seed, power, scrambles):
    inputs = _reference_inputs(opt, s)
    estimates = _reference_estimates(s, inputs, seed, power, 0, scrambles)
    return _reference_report(s, inputs[0], inputs[1], estimates, power)


def regret_summary(results, quick):
    """Numerical uncertainty conditional on this trajectory, across scrambles.

    Estimate the best gain on the full grid. Test potential vetoes with
    independent evaluation of the selected challenger. The one-sided paired
    contrast is loss minus 10% of the positive reference gain.
    """
    records, draws = zip(*results)
    draws = np.array(draws)
    tcrit = student.ppf(.95, draws.shape[-1]-1)

    def lcb(x):
        return x.mean()-tcrit*x.std(ddof=1)/np.sqrt(len(x))

    def relative_lcb(loss, positive):
        # Lower Fieller endpoint for the ratio of means. It inverts the
        # same one-sided paired test used below at the registered 10%.
        vl, cov, _, vp = (tcrit**2*np.cov(loss, positive)/len(loss)).ravel()
        a = positive.mean()**2 - vp
        b = loss.mean()*positive.mean() - cov
        c = loss.mean()**2 - vl
        return (b - np.sqrt(max(0., b*b - a*c)))/a

    # Keep each held-out estimate signed. Inactive states contribute zero
    # to the gain, and all states remain in the average and the paired loss.
    active = np.array([[r["reference_active"] for r in row["levels"]] for row in records])
    losses = draws[:,:,0].mean(0)
    gains = (draws[:,:,1] * active[:,:,None]).mean(0)
    contrasts = losses - .10*gains
    summary = []
    for level in (0,1):
        avg = np.mean([r["levels"][level]["loss"] for r in records])
        gain = np.mean([max(0., r["levels"][level]["best"]["gain"]) for r in records])
        loss, positive = losses[level], gains[level]
        lower_gain = lcb(positive)
        identified = lower_gain > 0.
        contrast = lcb(contrasts[level])
        summary.append(dict(mean_loss=avg, mean_positive_gain=gain,
                            relative_loss=avg/gain if gain > 0. else None,
                            heldout_mean_loss=loss.mean(), heldout_positive_gain=positive.mean(),
                            relative_lcb=relative_lcb(loss, positive) if identified else None,
                            contrast_lcb=contrast, positive_gain_lcb=lower_gain,
                            identified=bool(identified), exceeds_10pct=bool(identified and contrast>0.)))
    # Stability of the paired contrast under doubling, at the uncertainty
    # scale of the independent fine-grid estimates.
    delta = contrasts[1]-contrasts[0]
    stable = abs(delta.mean()) <= tcrit*delta.std(ddof=1)/np.sqrt(len(delta)) + 1.e-12
    identified = all(x["identified"] for x in summary)
    same = summary[0]["exceeds_10pct"] == summary[1]["exceeds_10pct"]
    decision = ("diagnostic_only" if quick else "unidentified" if not identified
                else "unresolved" if not (stable and same)
                else "veto" if summary[1]["exceeds_10pct"] else "no_veto_detected")
    return dict(levels=summary, doubling_shift=delta.mean(), stable=bool(stable),
                decision=decision, threshold=.10)


_SNAPSHOT_FIELDS = ("problem", "seed", "budget", "fraction_idx", "fraction", "power", "scrambles",
                    "spent", "n_actions", "n_paid", "n_eligible", "chosen", "lower", "score")


def _snapshot_path(args, i):
    return args.snapshot_dir / f"{args.problem}_s{args.seed}_frac{i}.npz"


def _write_json(path, record):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, default=plain, allow_nan=False, indent=2)+"\n", encoding="utf-8")


def _save_snapshots(args, states, power, scrambles):
    args.snapshot_dir.mkdir(parents=True, exist_ok=True)
    for i, (fraction, opt, s) in enumerate(states.records):
        menu, chosen, cov, v, noise, corr = _reference_inputs(opt, s)
        meta = dict(problem=args.problem, seed=args.seed, budget=states.budget, fraction_idx=i,
                    fraction=fraction, power=power, scrambles=scrambles, spent=s.spent,
                    n_actions=len(menu.b), n_paid=len(s.p), n_eligible=len(s.solution.eligible),
                    chosen=chosen, lower=s.solution.lower, score=s.score)
        path = _snapshot_path(args, i)
        # Uncompressed, numeric arrays. Workers need no model objects, pickle or policy replay.
        np.savez(path, **meta, **vars(menu), objective_load=cov, v=v, noise=noise, corr=corr,
                 f=s.f, p=s.p, witness_ids=s.solution.indices)
        _write_json(path.with_suffix(".json"), meta)
        emit("snapshot", dict(path=str(path), **meta))


def _read_snapshot(path, args, i, power, scrambles, *, for_shard):
    with np.load(path) as data:
        meta = {k: data[k].item() for k in _SNAPSHOT_FIELDS}
        check_seed(meta["seed"])
        idx = meta["fraction_idx"]
        if (meta["problem"] not in PROBLEMS or args.problem not in (None, meta["problem"])
                or args.seed not in (None, meta["seed"]) or i not in (None, idx)
                or idx not in range(len(FRACTIONS)) or meta["fraction"] != FRACTIONS[idx]
                or meta["budget"] != (300 if args.quick else 800)
                or (meta["power"], meta["scrambles"]) != (power, scrambles)):
            raise ValueError(f"Snapshot identity or resolution mismatch in {path}")
        menu = Menu(**{k: data[k] for k in Menu.__dataclass_fields__})
        s = SimpleNamespace(spent=meta["spent"], score=meta["score"], f=data["f"], p=data["p"],
                            solution=SimpleNamespace(lower=meta["lower"], eligible=range(meta["n_eligible"])))
        if (len(s.p) != meta["n_paid"] or len(menu.b) != meta["n_actions"]
                or not 0 <= meta["chosen"] < len(menu.b)):
            raise ValueError(f"Snapshot dimensions disagree with metadata in {path}")
        inputs = (menu, meta["chosen"])
        if for_shard:
            s.solution.indices = (data["witness_ids"] if "witness_ids" in data
                                  else hull(s.f, s.p).indices)
            inputs += tuple(data[k] for k in ("objective_load", "v", "noise", "corr"))
    return meta, s, inputs


def _regret_shard(args, power, scrambles):
    path = args.snapshot_file or _snapshot_path(args, args.fraction_idx)
    meta, s, inputs = _read_snapshot(path, args, args.fraction_idx, power, scrambles, for_shard=True)
    start, end = args.scramble_start, args.scramble_end
    if not 0 <= start < end <= scrambles:
        raise ValueError(f"Expected 0 <= scramble-start < scramble-end <= {scrambles}")
    first = args.action_start
    last = meta["n_actions"] if args.action_end is None else args.action_end
    if not 0 <= first < last <= meta["n_actions"]:
        raise ValueError(f"Expected 0 <= action-start < action-end <= {meta['n_actions']}")
    # Keep global site IDs for the covariance lookups. Each tile generates
    # the same Sobol normals from (seed, 3, spent, scramble) as the full menu.
    menu = Menu(**{k: a[first:last] for k, a in vars(inputs[0]).items()})
    estimates = _reference_estimates(s, (menu, *inputs[1:]), meta["seed"], power, start, end)
    args.out_file.parent.mkdir(parents=True, exist_ok=True)
    meta.update(scramble_start=start, scramble_end=end, action_start=first, action_end=last)
    np.savez(args.out_file, **meta, estimates=estimates)
    emit("shard", dict(path=str(args.out_file), **meta))


def _merge_regret(args, power, scrambles):
    frozen = [_read_snapshot(_snapshot_path(args, i), args, i, power, scrambles, for_shard=False)
              for i in range(len(FRACTIONS))]
    estimates = [np.empty((scrambles, 2, meta["n_actions"])) for meta, _, _ in frozen]
    seen = [np.zeros((scrambles, meta["n_actions"]), bool) for meta, _, _ in frozen]
    for path in sorted(args.shard_dir.glob("*.npz")):
        with np.load(path) as shard:
            if (shard["problem"].item(), shard["seed"].item()) != (args.problem, args.seed):
                continue   # One shard directory may hold all three problems.
            i = shard["fraction_idx"].item()
            if i not in range(len(FRACTIONS)) or any(
                    shard[k].item() != value for k, value in frozen[i][0].items()):
                raise ValueError(f"Shard and snapshot metadata disagree in {path}")
            start, end = shard["scramble_start"].item(), shard["scramble_end"].item()
            first, last = shard["action_start"].item(), shard["action_end"].item()
            if not (0 <= start < end <= scrambles and 0 <= first < last <= seen[i].shape[1]):
                raise ValueError(f"Invalid scramble or action interval in {path}")
            tile = seen[i][start:end, first:last]
            if tile.any():
                raise ValueError(f"Overlapping or duplicate scramble/action tile in {path}")
            target = estimates[i][start:end, :, first:last]
            values = shard["estimates"]
            if values.shape != target.shape or not np.isfinite(values).all():
                raise ValueError(f"Invalid estimates in {path}")
            target[:] = values
            tile[:] = True
    for i, covered in enumerate(seen):
        if not covered.all():
            r, a = np.unravel_index(covered.argmin(), covered.shape)
            raise ValueError(f"Missing coverage at fraction {i}, scramble {r}, action {a}")

    results = [_reference_report(s, *inputs, values, power)
               for (_, s, inputs), values in zip(frozen, estimates)]
    records = [dict(fraction=f, **row) for f, (row, _) in zip(FRACTIONS, results)]
    summary = regret_summary(results, args.quick)
    _write_json(args.out_json, dict(problem=args.problem, seed=args.seed, budget=frozen[0][0]["budget"],
                                     quick=args.quick, fractions=records, regret=summary))
    for row in records:
        emit("A0.3b", row)
    emit("regret", summary)


def _profile_policy(opt, seed):
    """Count actual special-function arguments and switch rows in this run."""
    counts = dict(moment_calls=0, moment_terms=0, cdf_calls=0, cdf_terms=0,
                  switch_calls=0, switch_rows=0)
    owen = surrogate.owens_t
    exact_switch = switch._switch

    def moments(a, h, **kw):
        counts["moment_calls"] += 1
        counts["moment_terms"] += np.count_nonzero(kw["where"]) if "where" in kw else a.size
        return owen(a, h, **kw)

    def cdf(a, h):
        counts["cdf_calls"] += 1
        counts["cdf_terms"] += a.size
        return owen(a, h)

    def price(f, p, sol, menu, rows, deletion, beta, *probits):
        counts["switch_calls"] += 1
        counts["switch_rows"] += len(rows)
        return exact_switch(f, p, sol, menu, rows, deletion, beta, *probits)

    with (patch.object(surrogate, "owens_t", moments), patch.object(switch, "owens_t", cdf),
          patch.object(switch, "_switch", price)):
        result = opt.run(seed)
    return result, counts


def verify(args):
    power, scrambles = (3, 8) if args.quick else (9, 16)
    if args.stage == "regret-shard":
        return _regret_shard(args, power, scrambles)
    check_seed(args.seed)
    if args.stage == "merge-regret":
        return _merge_regret(args, power, scrambles)
    budget = 300 if args.quick else 800
    problem = build_problem(args.problem)
    verify_both = args.stage == "all"
    diagnostic = verify_both or args.stage in ("coverage", "regret", "save-snapshots")
    emit("setup", dict(problem=args.problem, seed=args.seed, budget=budget, quick=args.quick,
                       stage=args.stage, numerical_entropy="[dev seed, 3, spent, scramble index]",
                       scrambles=scrambles, draws=[2**power, 2**(power+1)]))
    if verify_both or args.stage == "algebra":
        benchmarks(args.seed)
    if verify_both or args.stage == "parent":
        replay = parent_equivalence(problem, budget, args.seed)
        emit("A0.1", replay)
    if not diagnostic and args.stage != "profile":
        return
    states = FrozenStates(budget) if diagnostic else None
    opt = RPRHetKGOptimizer(problem, "A11", budget, on_decision=states)
    result, counts = _profile_policy(opt, args.seed)
    e = result.extra
    profile = {name: e[name] for name in (
        "n_init", "n_seq_explore", "n_seq_rep", "n_eligible", "n_admitted", "n_audits",
        "n_exact_evals", "n_pruned", "n_area_pruned", "tier_pruned", "legacy_mean_gap", "n_rebuilds",
        "first_failures", "fit_nonconverged_count", "expert_logloss_G", "expert_logloss_T", "expert_logloss_agg",
        "fallback", "wall_breakdown", "calls")}
    profile.update(elapsed=result.wall_time_sec, total_evals=result.total_evals, evaluations=counts,
                   tier_names=e["tier_names"], n_tail_fits=len(e["tail_fits"]),
                   tier_rates=[n/(e["n_pruned"]+e["n_exact_evals"]) for n in e["tier_pruned"]],
                   n_decisions=len(e["per_decision"]), n_unique=result.n_unique_designs,
                   proposals_before_dedup=sorted({j["n_generated"] for j in e["per_decision"]}),
                   distinct_origins=sorted({j["n_origins"] for j in e["per_decision"]}),
                   basis=result.selected_basis,
                   cache_rebuilds=len(e["cache_fallbacks"]), snapshot_sec=states.copy_sec if states else 0.,
                   largest_tilt_gradient=max(r["gradient"] for r in e["tail_fits"]),
                   failed_edits=[r["spent"] for r in e["tail_fits"] if not r["converged"]],
                   pruning_rate=e["n_pruned"]/(e["n_pruned"]+e["n_exact_evals"]))
    emit("A11", profile)
    if diagnostic:
        if len(states.records) != len(FRACTIONS):
            raise RuntimeError("Incomplete frozen trajectory")
        if args.stage == "save-snapshots":
            return _save_snapshots(args, states, power, scrambles)
        if verify_both or args.stage == "coverage":
            for fraction, opt, s in states.records:
                emit("A0.3a", dict(fraction=fraction, **coverage(opt,s,args.seed)))
        if verify_both or args.stage == "regret":
            results = []
            for fraction, opt, s in states.records:
                row = reference(opt,s,args.seed,power,scrambles)
                results.append(row)
                emit("A0.3b", dict(fraction=fraction, **row[0]))
            emit("regret", regret_summary(results, args.quick))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="B=300 diagnostic, smaller integration grid")
    stage = parser.add_mutually_exclusive_group()
    stage.add_argument("--stage", choices=["all", "algebra", "parent", "coverage", "regret", "profile",
                                          "save-snapshots", "regret-shard", "merge-regret"],
                       default="all", help="profile measures A11 alone without frozen callbacks")
    stage.add_argument("--merge-regret", action="store_const", const="merge-regret", dest="stage")
    parser.add_argument("--seed", choices=DEV_SEEDS, type=int)
    parser.add_argument("--problem", choices=PROBLEMS)
    parser.add_argument("--snapshot-dir", type=Path)
    parser.add_argument("--snapshot-file", type=Path)
    parser.add_argument("--fraction-idx", type=int, choices=range(len(FRACTIONS)),
                        help="Select a shard input by index in --snapshot-dir")
    parser.add_argument("--scramble-start", type=int)
    parser.add_argument("--scramble-end", type=int, help="Exclusive upper bound")
    parser.add_argument("--scramble-range", metavar="START:END")
    parser.add_argument("--action-start", type=int, default=0, help="First menu row (default 0)")
    parser.add_argument("--action-end", type=int, help="Exclusive menu row (default all actions)")
    parser.add_argument("--out-file", type=Path)
    parser.add_argument("--shard-dir", type=Path)
    parser.add_argument("--out-json", type=Path)
    args = parser.parse_args(argv)
    if args.stage != "regret-shard" or args.snapshot_file is None:
        args.seed = 100 if args.seed is None else args.seed
        args.problem = args.problem or PROBLEMS[0]
    if args.stage in ("save-snapshots", "merge-regret") and args.snapshot_dir is None:
        parser.error("--snapshot-dir is required")
    if args.stage == "merge-regret" and (args.shard_dir is None or args.out_json is None):
        parser.error("merge-regret requires --shard-dir and --out-json")
    if args.stage == "regret-shard":
        if args.snapshot_file is None and (args.snapshot_dir is None or args.fraction_idx is None):
            parser.error("Specify --snapshot-file or both --snapshot-dir and --fraction-idx")
        if args.scramble_range is not None:
            if args.scramble_start is not None or args.scramble_end is not None:
                parser.error("Use one scramble interval syntax")
            try:
                args.scramble_start, args.scramble_end = map(int, args.scramble_range.split(":"))
            except ValueError:
                parser.error("Expected --scramble-range START:END")
        if args.scramble_start is None or args.scramble_end is None or args.out_file is None:
            parser.error("regret-shard requires a scramble interval and --out-file")
    with threadpool_limits(limits=1, user_api="blas"):
        verify(args)


if __name__ == "__main__":
    main()
