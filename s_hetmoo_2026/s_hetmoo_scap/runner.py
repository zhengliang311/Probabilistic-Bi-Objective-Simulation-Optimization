"""Development-only local solver. Evaluation starts after the complete trajectory."""
import os
for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"

import sys
from copy import copy
from pathlib import Path
from time import perf_counter
import numpy as np
from threadpoolctl import threadpool_limits

# Frozen modules use absolute imports from the experiment root.
base = str(Path(__file__).resolve().parents[1])
if base not in sys.path:
    sys.path.insert(0, base)
from s_hetmoo_cov.coverage_dp import realized_utilities
from .mean_proposals import Archive, MeanModel
from .variance_event import Event, Variance
from .acquisition_report import Policy, Schedule, report

DEV_SEED_ALLOWLIST = (100, 101, 102, 103, 104)
ABLATIONS = ("Hom", "Raw", "ZeroRep", "FixedStage", "ObjOnlyKG", "NoCrossSiteVar")


class BlackBoxProblem:
    __slots__ = ("dim", "x_lower", "x_upper", "tau_e", "alpha", "hv_ref", "domain_type",
                 "normalize", "denormalize_to_int", "simulate", "deterministic_channels")

    def __init__(self, prob, deterministic_channels=None):
        for key in self.__slots__[:-1]:
            setattr(self, key, getattr(prob, key))
        if deterministic_channels is None:
            deterministic_channels = getattr(prob, "deterministic_channels", (False,)*3)
        self.deterministic_channels = tuple(deterministic_channels)


def check(seed, allowed_seeds):
    if seed in range(300, 320) or seed not in DEV_SEED_ALLOWLIST or seed not in allowed_seeds:
        raise ValueError("Only approved development seeds 100–104 are allowed")


def partial(a, model, var, event, x, Y, t):
    """Pending observations count toward the mean and event, never toward contrasts."""
    tmp = copy(a)
    tmp.index, tmp.blocks = a.index.copy(), a.blocks.copy()
    for field in ("n", "ybar", "S", "E"):
        setattr(tmp, field, getattr(a, field).copy())
    for y in Y:
        tmp.add(x, [y], t)
    ids = np.arange(len(tmp.n))
    fitted = copy(model).fit(tmp, var.shared.predict(tmp.u, ids), False, det=var.zero)
    model.rebuilds = fitted.rebuilds
    return report(tmp, fitted, var, copy(event))


@threadpool_limits.wrap(limits=1)
def optimize(prob, budget, method="SCAP-A", seed=100, allowed_seeds=DEV_SEED_ALLOWLIST,
             checkpoints=None, kg_compare_interval=4):
    check(seed, allowed_seeds)
    start = perf_counter()
    route, _, mode = method.removeprefix("SCAP-").partition("-")
    if route not in ("A", "B", "C") or mode not in ("", *ABLATIONS) or budget < 30:
        raise ValueError("Expected SCAP route A/B/C, a supported ablation and budget >= 30")
    zero, local = mode == "ZeroRep", mode == "NoCrossSiteVar"
    schedule = Schedule(prob, budget, zero, np.random.default_rng([seed, 0]))
    policy = Policy(np.random.default_rng([seed, 1]), kg_compare_interval, zero,
                    mode == "FixedStage", mode == "ObjOnlyKG")
    a, model, event = Archive(prob), MeanModel(prob, mode == "Raw"), Event(prob)
    aux, screen = (Archive(prob), MeanModel(prob)) if local else (None, None)
    var = Variance(prob, route, mode == "Hom", local).fit(a, None, False)
    marks = range(50, budget, 50) if checkpoints is None else checkpoints
    marks = set(marks) | {budget}
    t, refresh_at, cross, pairs = 0, 30, 0, 0
    actions, inputs, trace, streams, times = [], [], [], {}, []
    bill = dict(acquisition=0., simulation=0., fitting=0., reporting=0.)
    while t < budget:
        tick = perf_counter()
        due, diag = schedule.next(t, a), {}
        if due:
            x, r, kind = due
        else:
            H = schedule.horizon(t)
            x, r, diag = policy.choose(a, model, var, snap, H, H <= schedule.reserve)
            kind = "repeat" if tuple(x) in a.index else "open"
        idx, U = np.array([a.index.get(tuple(x), -1)]), prob.normalize(x[None])
        if t:
            mu, sd = model.predict(U, idx)
            _, rows, forecasts = event.predict(U, idx, mu[:, 2], sd[:, 2], var, a)
        else:
            rows, forecasts = np.array([[1., 0.]]), np.array([[.5, .5]])
        mandatory, pair = kind == "mandatory", r == 2 and not due
        key = (int(mandatory), *x)
        if key not in streams:
            streams[key] = np.random.default_rng([seed, 2, *key])
        Y, before = [], var.predict(a.u) if pair else None
        bill["acquisition"] += perf_counter()-tick
        for j in range(r):
            clock = perf_counter()
            try:
                y = prob.simulate(x, streams[key])
            except Exception as exc:
                exc.add_note(f"{method} seed={seed} completed={t+j}/{budget} block={j}/{r} x={x.tolist()}")
                raise
            bill["simulation"] += perf_counter()-clock
            Y.append(y)
            event.observe(rows[0], forecasts[0], y[2] > prob.tau_e, y[2] if r == 1 else None)
            if j+1 == r:
                clock = perf_counter()
                i = a.add(x, Y, t, mandatory, pair)
                if local and not pair:
                    aux.add(x, Y, t, mandatory)
                refresh = t+r >= refresh_at
                var.fit(a, None, False, aux)
                if pair:
                    # Direct propagation at fixed nominated axes, before any periodic rescreen.
                    change = np.abs(var.predict(a.u[:len(before)])-before)
                    change[np.arange(len(change)) == i] = 0
                    affected = int((change.max(1) > 1e-12).sum())
                    cross += int(affected > 0)
                    diag.update(other_sites=affected, other_variance_l1=float(change.sum()))
                ids = np.arange(len(a.n))
                # Condition on all means and counts, with shared noise weights.
                model.fit(a, var.shared.predict(a.u, ids), refresh, det=var.zero)
                if refresh:
                    refresh_at += 16
                    if local:
                        var.fit(aux, None, False)
                        screen.fit(aux, var.predict(aux.u, np.arange(len(aux.n))), det=var.zero)
                    var.fit(a, screen or model, True, aux)
                    model.fit(a, var.shared.predict(a.u, ids), False, det=var.zero)
                bill["fitting"] += perf_counter()-clock
            clock = perf_counter()
            snap = report(a, model, var, event) if j+1 == r else partial(a, model, var, event, x, Y, t)
            f, p, sol = snap
            inputs.append((f, p))
            if t+j+1 in marks:
                sites = a.x_int if len(p) == len(a.n) else np.vstack([a.x_int, x])
                trace.append(dict(evals=t+j+1, n_unique=len(p), recommended_x=sites[sol.indices].tolist()))
            bill["reporting"] += perf_counter()-clock
        actions.append(dict(step=t, site=i, kind=kind, x=x.tolist(), cost=r, y=np.array(Y).tolist(),
                            feature=rows[0].tolist(), forecast=forecasts[0].tolist(), **diag))
        t += r
        pairs += int(r == 2)
        times.append(perf_counter()-tick)
    gaps = [b["conv_gap"] for b in actions if "conv_gap" in b]
    return dict(method=method, budget=budget, seed=seed, total_evals=t, n_unique=len(a.n),
                recommended_x=trace[-1]["recommended_x"], actions=actions, report_inputs=inputs, trace=trace,
                n_fresh_pairs=pairs, n_splits_accepted=var.n_splits_accepted, cross_site_var_updates=cross,
                conv_gap_mean=float(np.mean(gaps)) if gaps else None, kg_flips=sum(b.get("kg_flip", 0) for b in actions),
                pending_splits=sum(test is not None for test in var.pending),
                factor_rebuilds=model.rebuilds+(screen.rebuilds if local else 0),
                unresolved_admissions=event.unresolved(a, sol.indices), expert_losses=event.loss.tolist(),
                mix_loss=float(event.mix_loss), variance_axes=[axes.tolist() for axes in var.axes],
                block_p50_sec=float(np.median(times)), block_max_sec=max(times), timing=bill,
                wall_time_sec=perf_counter()-start)


def run_single_experiment(prob_name, budget, method, seed, n_oos=1000, allowed_seeds=DEV_SEED_ALLOWLIST, **kw):
    check(seed, allowed_seeds)
    start = perf_counter()
    from benchmarks.synthetic_suite import build_synthetic_suite
    from engineering_cases.ed_staffing_24 import EDStaffing24Problem
    from engineering_cases.microgrid_bess_24 import MicrogridBESS24Problem
    from phase0_tan_errata.problems import compute_hv_2d, compute_gd, compute_igd, pareto_nondominated_mask
    ops = {"ED-Staff-24": EDStaffing24Problem, "Microgrid-BESS-24": MicrogridBESS24Problem}
    prob = ops[prob_name]() if prob_name in ops else build_synthetic_suite()[prob_name]
    box = BlackBoxProblem(prob, (True, False, False) if prob_name == "ED-Staff-24" else None)
    out = optimize(box, budget, method, seed, allowed_seeds, **kw)
    t = perf_counter()
    sites = sorted({tuple(x) for row in out["trace"] for x in row["recommended_x"]})
    X = np.array(sites, int).reshape(-1, prob.dim)
    index = {x: i for i, x in enumerate(sites)}
    if prob_name in ops:
        bank = (880000 if prob_name == "ED-Staff-24" else 920000)+seed
        F, viol, _ = prob.evaluate_oos(X, n_oos=n_oos, seed=bank)
        feasible = viol <= prob.alpha + 1e-9
        out.update(oos_evals=n_oos*len(X), oos_seed=bank)
    else:
        _, ref, area = prob.reference_front()
        F, feasible = prob.true_means(X)[:, :2], prob.is_truly_feasible(X)
    for row in out["trace"]:
        i = np.array([index[tuple(x)] for x in row["recommended_x"]], int)
        ok = feasible[i]
        f = F[i[ok]]
        nd = f[pareto_nondominated_mask(f)] if len(f) else f
        hv = compute_hv_2d(nd, prob.hv_ref)
        u = realized_utilities(F[i]/prob.hv_ref, ok)
        metrics = dict(hv=hv, cvr=float(1-ok.mean()) if len(i) else 1., u_cov=float(u.u_cov),
                       u_excl=u.u_excl, hv_ratio=None, gd_feas=None, gd_nd=None, igd_feas=None)
        if prob_name not in ops:
            metrics.update(hv_ratio=hv/area, gd_feas=compute_gd(f, ref), gd_nd=compute_gd(nd, ref),
                           igd_feas=compute_igd(nd, ref))
        row.update(metrics)
    return dict(out, problem=prob_name, **metrics, eval_time_sec=perf_counter()-t, total_time_sec=perf_counter()-start)
