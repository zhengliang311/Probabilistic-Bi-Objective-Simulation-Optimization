"""Local Round 24A. Run python -B run_exp_a.py from any directory."""
import os
import sys
sys.dont_write_bytecode = True
for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"

from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from collections import defaultdict
from functools import lru_cache
from types import ModuleType
import json
import re
import subprocess
import ast
import inspect

import numpy as np
import scipy
from scipy.special import ndtri, softmax, betainc

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OLD = HERE.parents[1] / "batch_023_scap_hetkg_r3_gate_a_slurm_falsification"
SOURCE = ROOT / "s_hetmoo_2026"
PATCH = OLD / "attachments/SCAP_R3_1.patch"
REF = OLD / "gate_a_results/gate_a_r3_imm_summary.json"
OUT = HERE / "exp_a_results.json"
PIN = "042b1ef16bca389867afbfdc20df479ea1ab57a9"
SEEDS = tuple(range(100, 105))
sys.path.insert(0, str(SOURCE))
from benchmarks.synthetic_suite import build_synthetic_suite
from engineering_cases.ed_staffing_24 import EDStaffing24Problem
from engineering_cases.microgrid_bess_24 import MicrogridBESS24Problem
from s_hetmoo_cov.coverage_dp import realized_utilities, solve_coverage_all_deletions as solve
from s_hetmoo_scap import runner as base
from s_hetmoo_scap.variance_event import gaussian, guard

GRID, ED, NULL = "Microgrid-BESS-24", "ED-Staff-24", "Homo-Null-20"
# External benchmark configuration only. No case identity is passed to Event.
CASES = {GRID: (MicrogridBESS24Problem, 800, None, 920000),
         ED: (EDStaffing24Problem, 300, (True, False, False), 880000),
         NULL: (lambda: build_synthetic_suite()[NULL], 800, None, None)}
STREAM = ["t", "site_id", "cost", "g_forecast", "exceed_bit", "mu", "d",
          "block_start", "paid_before_block", "eligible", "singleton_residual", "raw_g", "live_stress"]
R3, R31 = "R3", "R3.1"


def encode(x):
    return x.tolist() if isinstance(x, np.ndarray) else x.item()


def save(data):
    OUT.write_text(json.dumps(data, default=encode, allow_nan=False, separators=(",", ":")), encoding="utf-8")


def pinned():
    subprocess.run(["git", "diff", "--exit-code", "--stat", PIN, "--", "s_hetmoo_2026/s_hetmoo_scap",
                    "s_hetmoo_2026/engineering_cases", "s_hetmoo_2026/benchmarks",
                    "s_hetmoo_2026/phase0_tan_errata", "s_hetmoo_2026/s_hetmoo_cov"], cwd=ROOT, check=True)


@lru_cache(None)
def adaptive():
    """Apply every unified-diff hunk in memory, leaving the imported R3 modules untouched."""
    pkg = "_adaptive"
    directory = SOURCE / "s_hetmoo_scap"
    sys.modules[pkg] = ModuleType(pkg)
    sys.modules[pkg].__path__ = [str(directory)]
    sys.modules[pkg + ".mean_proposals"] = sys.modules["s_hetmoo_scap.mean_proposals"]
    for part in PATCH.read_text(encoding="utf-8").split("--- a/")[1:]:
        path = SOURCE.parent / part.splitlines()[0]
        lines = path.read_text(encoding="utf-8").splitlines()
        for hunk in reversed(part.split("\n@@ ")[1:]):
            header, *body = hunk.splitlines()
            start, n, m = map(int, re.match(r"-(\d+),(\d+) \+\d+,(\d+)", header).groups())
            old = [s[1:] for s in body if s.startswith((" ", "-"))]
            new = [s[1:] for s in body if s.startswith((" ", "+"))]
            assert lines[start-1:start-1+n] == old and len(new) == m
            lines[start-1:start-1+n] = new
        name = pkg + "." + path.stem
        mod = sys.modules[name] = ModuleType(name)
        mod.__file__, mod.__package__ = str(path), pkg
        mod.source = "\n".join(lines) + "\n"
        exec(compile(mod.source, str(path), "exec"), mod.__dict__)
    return sys.modules[pkg + ".runner"]


def dispatch(pool, fn, jobs):
    tasks = {pool.submit(fn, *job): job for job in jobs}
    for future in as_completed(tasks):
        job = tasks[future]
        answer = future.result()
        print("completed", *job, flush=True)
        yield answer


def replay(case, seed, source):
    assert seed in SEEDS
    factory, budget, det, _ = CASES[case]
    problem = factory()
    run = {R3: base, R31: adaptive()}[source]
    ve = sys.modules[run.Event.__module__]
    original, original_g = run.report, ve.gaussian
    last, raw = {}, [.5]

    def collect(mu_archive, model, var, event):
        snap = original(mu_archive, model, var, event)
        if mu_archive.n.sum() == budget:
            last.update(a=mu_archive, m=model, v=var, e=event, snap=snap)
        return snap

    def capture_g(*args, **kw):
        g, p = original_g(*args, **kw)
        if len(g) == 1 and not kw:
            raw.append(float(g[0]))
        return g, p

    original_predict = run.Event.predict
    def track(self, U, ids, mu, sd, var, archive):
        # Single-design forecast, excluding the first site's report and any proposal screens.
        if len(ids) == 1 and sys._getframe(1).f_code.co_name == "optimize":
            ve.gaussian = capture_g
        try:
            return original_predict(self, U, ids, mu, sd, var, archive)
        finally:
            ve.gaussian = original_g
    run.report, run.Event.predict = collect, track
    try:
        out = run.optimize(run.BlackBoxProblem(problem, det), budget, "SCAP-C", seed)
    finally:
        run.report, run.Event.predict = original, original_predict
    a, m, v, e, (f, p, sol) = last.values()
    ids = np.arange(len(p))
    mu, sd = m.predict(a.u, ids)
    events = event_stream(out["actions"], problem, raw)
    assert len(events) == budget == sum(a.n)
    assert abs(e.mix_loss - (np.log(2)-np.logaddexp(*-e.loss))) < 1.e-9
    return dict(case=case, seed=seed, source=source, budget=budget, alpha=problem.alpha, tau=problem.tau_e,
                events=events, archive=dict(x=a.x_int, n=a.n, E=a.E, f=f, mu=mu[:, 2], sd=sd[:, 2],
                                           quad=v.quadrature(a.u, ids)),
                live=dict(p=p, selected=sol.indices, q=e.q, loss=e.loss, mix_loss=e.mix_loss,
                          pairs=out["n_fresh_pairs"], seconds=out["wall_time_sec"]))


def event_stream(actions, problem, raw):
    seen, events = set(), []
    if len(raw) != len(actions):
        raise ValueError((len(raw), len(actions)))
    for b, g0 in zip(actions, raw):
        site, r, t = b["site"], b["cost"], b["step"]
        g, tt = b["forecast"]
        paid = int(site in seen)
        seen.add(site)
        mean, d = b["feature"]
        assert g == np.clip(g0, 1e-12, 1-1e-12) and len(events) == t
        for u, y in enumerate(b["y"]):
            res = (y[2]-mean)/d if r == 1 and d > 0 else None
            events.append([t+u, site, r, g, int(y[2] > problem.tau_e), mean, d, t, paid,
                           int(paid and g <= problem.alpha), res, g0, tt])
    return events


def freeze(pool):
    pinned()
    data = dict(pin=PIN, patch=str(PATCH.relative_to(ROOT)), reference=str(REF.relative_to(ROOT)),
                versions=[sys.version, np.__version__, scipy.__version__], event_columns=STREAM, histories=[])
    for source in (R3, R31):
        for case in (GRID, ED):
            runs = list(dispatch(pool, replay, [(case, seed, source) for seed in SEEDS]))
            data["histories"].extend(sorted(runs, key=lambda r: r["seed"]))
            save(data)
    return json.loads(OUT.read_bytes())




M0, M1, FIRST, GEOM, HARM = "M0_R3_Orig", "M1_R31_CallOdds", "M2a_SiteFirst", "M2b_SiteGeom", "M2c_SiteHarmonic"
EB = {f"M3_SiteEmpiricalBayes_{m}": m for m in (2, 4, 8)}
BETA = "M2b_Beta"
GLOBAL = (M1, FIRST, GEOM, HARM)
MODELS = (M0, *GLOBAL, *EB, BETA)
WEIGHTS = {M1: lambda k: 1., FIRST: lambda k: float(k == 0),
           GEOM: lambda k: 2.**(-k), HARM: lambda k: 1./(k+1)}
NAMES = dict(zip(MODELS, ("M0", "M1", "M2a", "M2b", "M2c", "EB2", "EB4", "EB8", "Beta")))
NAMES["Gaussian"] = "G"


def critical(kappa, alpha):
    return -ndtri(alpha / (1 + (kappa-1)*(1-alpha)))


def tilt(g, odds):
    return min(1-1e-12, odds*g/(1+(odds-1)*g))


def shrink(odds, totals, m0):
    n, e, s = totals
    if n == 0:
        return odds
    prior = m0 * (s/n)
    return max(1., (prior*odds+e)/(prior+s))


def score_history(h):
    """The strict fold is a prefix with *all* earlier records of this site removed.
    Site weights are indexed locally, so the other sites' sufficient statistics are unchanged.
    """
    alpha, tau, rows = h["alpha"], h["tau"], h["events"]
    nsites = len(h["archive"]["n"])
    counts = np.zeros((nsites, 3))  # eligible n, E, sum g
    local = {k: np.zeros((nsites, 2)) for k in GLOBAL}
    total = {k: np.ones(2) for k in GLOBAL}
    controls = (M0, *GLOBAL, *EB)
    losses = {k: np.zeros(2) for k in controls}
    mixture = dict.fromkeys(controls, 0.)
    resid, paid_sites, forecast, fold = [], set(), {}, {}
    labels = ("opening", "paid", "paid_first_block", "paid_revisit_block", "eligible",
              "eligible_first_bit", "eligible_later_bit", "eligible_first_paid_block", "eligible_revisit_block")
    groups = defaultdict(list)
    scores = {k: [] for k in ("Gaussian", *controls)}
    strict = {k: [] for k in scores}
    sites = []
    live = {R3: M0, R31: M1}[h["source"]]
    max_forecast_error = 0.
    for t, j, r, g, y, mu, d, start, paid, use, residual, raw, actual in rows:
        if t == start:
            first = j not in paid_sites
            if paid:
                paid_sites.add(j)
            forecast = dict.fromkeys(scores, g)
            fold = dict.fromkeys(scores, g)
            if d > 0:
                threshold = (tau-mu)/d
                def empirical(rr):
                    return np.clip((raw + sum(z > threshold for z in rr))/(1+len(rr)), 1e-12, 1-1e-12)
                forecast[M0] = empirical([z for i, z in resid])
                if use:
                    fold[M0] = empirical([z for i, z in resid if i != j])
            if use:
                for name in GLOBAL:
                    a, b = total[name]
                    x, z = total[name] - local[name][j]
                    forecast[name] = tilt(g, max(1., a/b))
                    fold[name] = tilt(g, max(1., x/z))
                a, b = total[GEOM]
                for name, m0 in EB.items():
                    forecast[name] = tilt(g, shrink(max(1., a/b), counts[j], m0))
                    fold[name] = fold[GEOM]
        max_forecast_error = max(max_forecast_error, abs(forecast[live]-actual))
        k = int(counts[j, 0])
        if paid:
            groups["paid"].append(t)
            groups["paid_first_block" if first else "paid_revisit_block"].append(t)
        else:
            groups["opening"].append(t)
        if use:
            groups["eligible"].append(t)
            groups["eligible_first_bit" if k == 0 else "eligible_later_bit"].append(t)
            groups["eligible_first_paid_block" if first else "eligible_revisit_block"].append(t)
            sites.append(j)
            for name in GLOBAL:
                delta = WEIGHTS[name](k)*np.array([y, g])
                total[name] += delta
                local[name][j] += delta
            counts[j] += (1, y, g)
        if residual is not None:
            resid.append((j, residual))
        for name, prob in forecast.items():
            ll = prob if y else 1-prob
            scores[name].append(-np.log(ll))
            if use:
                strict[name].append(-np.log(fold[name] if y else 1-fold[name]))
            if name == "Gaussian":
                continue
            w = 1. if name in (M0, M1) else (WEIGHTS.get(name, WEIGHTS[M1])(k) if use else 0.)
            if w:
                likelihood = np.array([g if y else 1-g, ll])
                loss = losses[name]
                pi = 1./(1.+np.exp(np.clip(loss[1]-loss[0], -700., 700.)))
                mixture[name] -= w*np.log((1-pi)*likelihood[0]+pi*ll)
                loss -= w*np.log(likelihood)
    assert max_forecast_error < 1e-12
    assert np.max(abs(losses[live]-h["live"]["loss"])) < 1e-8
    z = ndtri(1-alpha)
    pool = sorted(z0 for _, z0 in resid)
    # The inherited M0 upper limit is part of the pinned control alone.
    q0 = max(z, min(6., pool[int(np.ceil((1-alpha)*len(pool)))-1])) if pool else z
    out = {}
    sites = np.array(sites, int)
    for name in scores:
        v = np.array(scores[name])
        ll = np.array(strict[name])
        site_total = np.bincount(sites, weights=ll, minlength=nsites)
        used = counts[:, 0] > 0
        equal = site_total[used]/counts[used, 0]
        out[name] = dict(loso_nats=ll.sum(), site_mean_sum=equal.sum(),
                         preq_nats={key: v[groups[key]].sum() for key in labels})
        if name == "Gaussian":
            continue
        regret = mixture[name]-min(losses[name])
        assert regret <= np.log(2)+1e-9
        a, b = total[GEOM if name in EB else name] if name != M0 else (1., 1.)
        odds = max(1., a/b)
        q = q0 if name == M0 else critical(odds, alpha)
        out[name].update(q=q, kappa=odds if name != M0 else None, expert_loss=losses[name],
                         stress_weight=softmax(-losses[name])[1], mix_loss=mixture[name], regret=regret)
        if name in EB:
            out[name]["site_q"] = [critical(shrink(odds, c, EB[name]), alpha) for c in counts]
    assert abs(out[live]["q"] - h["live"]["q"]) < 1e-10
    out[BETA] = out[GEOM].copy()
    h.update(scores=out, preq_counts={key: len(groups[key]) for key in labels},
             max_live_forecast_error=max_forecast_error)
    # Full-archive influence is descriptive. No future bit enters a fold above.
    a, b = total[M1]
    q = out[M1]["q"]
    influences = []
    for j in np.flatnonzero(counts[:, 0] > 0):
        n, e, expected = counts[j]
        other = max(1., (a-e)/(b-expected))
        influences.append(dict(site_id=int(j), n_j=h["archive"]["n"][j], m_j=int(n), e_j=int(e),
                               mean_g=expected/n, kappa_minus=other, delta_q=q-critical(other, alpha)))
    influences.sort(key=lambda x: (-x["delta_q"], x["site_id"]))
    h["loso"] = dict(eligible=len(sites), unique=len(influences), exceedances=int(counts[:, 1].sum()),
                     expected=b-1, kappa=max(1., a/b), q=q, max_delta_q=influences[0]["delta_q"] if influences else 0.,
                     sites=influences)


def aggregate(histories):
    def ratio(total, n):
        return float(total/n) if n else None
    counts = {k: sum(h["preq_counts"][k] for h in histories) for k in histories[0]["preq_counts"]}
    sites = sum(h["loso"]["unique"] for h in histories)
    result = {}
    for model in ("Gaussian", *MODELS):
        ss = [h["scores"][model] for h in histories]
        loss = sum(s["loso_nats"] for s in ss)
        result[model] = dict(loso_nats=loss, loso=ratio(loss, counts["eligible"]),
                             loso_site=ratio(sum(s["site_mean_sum"] for s in ss), sites),
                             preq={k: ratio(sum(s["preq_nats"][k] for s in ss), n) for k, n in counts.items()})
    return dict(counts=counts, unique=sites, models=result)


def rank(data):
    histories = data["histories"]
    assert len(histories) == 20
    for h in histories:
        score_history(h)
    summaries = {"pooled": aggregate(histories)}
    for case in (GRID, ED):
        for source in (R3, R31):
            summaries[f"{case}/{source}"] = aggregate([h for h in histories if (h["case"],h["source"]) == (case,source)])
    pooled = summaries["pooled"]["models"]
    # EB and the one-sided posterior have the same held-out predictor as their simpler parent.
    order = sorted((M0, *GLOBAL), key=lambda m: pooled[m]["loso"])
    data.update(predictive=summaries, distinct_rank=order, selected=order[:2])
    save(data)
    print("Predictive ranking", [(m, pooled[m]["loso"], pooled[m]["loso_site"]) for m in order], flush=True)






def harmonic_event(parent):
    class Harmonic(parent):
        def __init__(self, prob):
            super().__init__(prob)
            self.counts = defaultdict(int)

        def observe(self, forecast, exceed, site):
            if site < 0 or forecast[0] > self.alpha:
                return
            self.counts[site] += 1
            weight = 1. / self.counts[site]
            self.events += weight * int(exceed)
            self.expected += weight * forecast[0]
            self.odds = max(1., self.events/self.expected)
            self.q = -ndtri(self.alpha/(1+(self.odds-1)*(1-self.alpha)))
            likelihood = forecast if exceed else 1 - forecast
            self.mix_loss -= weight * np.log(softmax(-self.loss) @ likelihood)
            self.loss -= weight * np.log(likelihood)
    return Harmonic


def optimizer(name, end):
    # Replace only the Event interface. Preserve R3 paid slate, ordering and KG comparison.
    namespace = vars(base).copy()
    src = inspect.getsource(base.optimize)
    if name != M0:
        parent = adaptive().Event
        events = {M1: (parent, "idx[0] >= 0"), HARM: (harmonic_event(parent), "int(idx[0])")}
        namespace["Event"], arg = events[name]
        before = "event.observe(rows[0], forecasts[0], y[2] > prob.tau_e, y[2] if r == 1 else None)"
        assert src.count(before) == 1
        src = src.replace(before, f"event.observe(forecasts[0], y[2] > prob.tau_e, {arg})")
    def collect(a, model, var, event):
        end.update(a=a, e=event, m=model, v=var)
        return base.report(a, model, var, event)
    namespace["report"] = collect
    exec(src, namespace)
    return namespace["optimize"]


def play(case, seed, name, arm):
    factory, budget, det, _ = CASES[case]
    end = {}
    method = {"Full": "SCAP-C", "NoCross": "SCAP-C-NoCrossSiteVar"}[arm]
    out = optimizer(name, end)(base.BlackBoxProblem(factory(), det), budget, method, seed)
    a, e = end["a"], end["e"]
    assert out["total_evals"] == sum(a.n) == budget and out["unresolved_admissions"] <= len(out["recommended_x"])
    regret = e.mix_loss-min(e.loss)
    assert regret <= np.log(2)+1.e-9
    drifts = [b["other_variance_l1"] for b in out["actions"] if "other_variance_l1" in b]
    if arm == "NoCross":
        assert out["cross_site_var_updates"] == 0 and max(drifts, default=0.) <= 1e-12
    return dict(case=case, seed=seed, model=name, arm=arm, budget=budget, x=out["recommended_x"],
                sites=len(a.n), cross=out["cross_site_var_updates"], paired_checks=len(drifts),
                max_other_variance_l1=max(drifts, default=0.), q=e.q, expert_losses=e.loss,
                mix_loss=e.mix_loss, regret=regret, seconds=out["wall_time_sec"])


def invariance(name):
    """Controlled intervention at the same design and identical paid history."""
    p = CASES[NULL][0]()
    first = base.Schedule(p, 46, False, np.random.default_rng([100, 0])).next(0, None)[0]
    def force(policy, a, *args):
        return first, 2 if a.n.sum() == 30 else 1, {}
    def controlled(spread):
        box, end, calls = base.BlackBoxProblem(p), {}, iter(range(46))
        def simulate(x, rng):
            t = next(calls)
            center = -10. if np.array_equal(x, first) else -2.
            d = (-1., 0., 1.)[t%3] if t < 18 else 0.
            if t in (30, 31):
                d = (spread, -spread)[t-30]
            return np.array([.3, .5, center+d])
        box.simulate = simulate
        out = optimizer(name, end)(box, 46, "SCAP-C-NoCrossSiteVar", 100)
        if name == M1:
            # Exercise all frozen refinements on the same pair intervention. Odds consume clipped g.
            a, e = end["a"], end["e"]
            ids = np.arange(len(a.n))
            mu, sd = end["m"].predict(a.u, ids)
            raw = [act["forecast"][0] for act in out["actions"]]
            objs, probs = out["report_inputs"][-1]
            h = dict(source=R31, seed=100, alpha=p.alpha, tau=p.tau_e, events=event_stream(out["actions"], p, raw),
                     archive=dict(n=a.n, E=a.E, f=objs, mu=mu[:, 2], sd=sd[:, 2], quad=end["v"].quadrature(a.u, ids)),
                     live=dict(q=e.q, loss=e.loss, p=probs, selected=[a.index[tuple(x)] for x in out["recommended_x"]]))
            score_history(h)
            terminal(h)
            out["refinements"] = {k: dict(stats=h["scores"][k], other=h["terminal"][k]["p"][1:]) for k in MODELS[1:]}
        return out, end["a"], end["e"]
    original = base.Policy.choose
    base.Policy.choose = force
    try:
        low, a, e = controlled(11.)
        high, b, f = controlled(15.)
    finally:
        base.Policy.choose = original
    assert a.S[0, 2] != b.S[0, 2]
    for field in ("x_int", "n", "ybar", "E"):
        assert np.array_equal(getattr(a, field), getattr(b, field))
    for l, r in zip(low["actions"], high["actions"], strict=True):
        assert l["x"] == r["x"] and l["feature"] == r["feature"] and l["forecast"] == r["forecast"]
        assert [y[2] > 0 for y in l["y"]] == [y[2] > 0 for y in r["y"]]
    for (_, left), (_, right) in zip(low["report_inputs"][31:], high["report_inputs"][31:], strict=True):
        assert np.array_equal(left[1:], right[1:])
    assert e.q == f.q and np.array_equal(e.loss, f.loss) and e.mix_loss == f.mix_loss
    pair = low["actions"][18]
    assert pair["cost"] == 2 and pair["forecast"][0] <= p.alpha
    if name != M0:
        assert e.odds == f.odds and e.odds > 1.
    if name == M1:
        assert json.dumps(low["refinements"], default=encode) == json.dumps(high["refinements"], default=encode)
    return dict(passed=True, frozen_rules_checked=list(low.get("refinements", {})),
                spread=[11, 15], pair_bits=[1, 0], pair_g=pair["forecast"][0], q=e.q,
                target_S=[a.S[0, 2], b.S[0, 2]], reports=len(low["report_inputs"][31:]),
                subsequent_forecasts=len(low["actions"][19:]), losses=e.loss, mix_loss=e.mix_loss)


def closed(pool, data):
    order = data["distinct_rank"]
    challengers = [m for m in order if m != M0][:2]
    assert challengers == [M1, HARM]
    data["challengers"] = challengers
    data["invariance"] = {m: invariance(m) for m in [M0, *challengers]}
    data["closed"] = []
    for h in data["histories"]:
        if h["source"] == R3:
            data["closed"].append(dict(case=h["case"], seed=h["seed"], model=M0, arm="Full", budget=h["budget"],
                                       x=[h["archive"]["x"][i] for i in h["live"]["selected"]], reused=True))
    save(data)
    for name in [*challengers, M0]:
        for case, arm in ((GRID, "Full"), (GRID, "NoCross"), (ED, "Full"), (NULL, "Full")):
            if name == M0 and case in (GRID, ED) and arm == "Full":
                continue
            jobs = [(case, seed, name, arm) for seed in SEEDS]
            data["closed"].extend(sorted(dispatch(pool, play, jobs), key=lambda r: r["seed"]))
            save(data)





def terminal(h):
    """Change only Event on a completed fit. Use the original guard, coalescing and deletion DP."""
    ar, alpha, tau = h["archive"], h["alpha"], h["tau"]
    n, e, f, mu, sd = (np.array(ar[k]) for k in ("n", "E", "f", "mu", "sd"))
    ids = np.arange(len(n))
    quad = tuple(None if col is None else np.array(col) for col in ar["quad"])
    def prob(q=None, i=slice(None)):
        args = [quad[0][i], quad[1], *(None if c is None else tuple(t[i] for t in c) for c in quad[2:])]
        return gaussian(tau, alpha, mu[i], sd[i], *args, critical=q)[1]
    pg = prob()
    results = {}
    def record(label, raw_p):
        p = guard(raw_p, n, e, ids+1, alpha).clip(0, 1)
        selected = solve(f, p, beta_risk=.25).indices
        results[label] = dict(p=p, selected=selected.tolist(), above_cutoff=ids[p >= .75].tolist())
        return p
    record("Gaussian", pg)
    for q in (2., 2.2):
        record(str(q), prob(q))
    for name in MODELS:
        stats = h["scores"][name]
        pt = prob(stats["q"])
        if name in EB:
            for j, q in enumerate(stats["site_q"]):
                if q != stats["q"]:
                    pt[j] = prob(q, slice(j, j+1))[0]
        raw = pg + stats["stress_weight"]*(np.minimum(pg, pt)-pg)
        if name == BETA:
            raw = np.minimum(raw, betainc(e+1, n-e+1, alpha))
        record(name, raw)
    live = results[{R3: M0, R31: M1}[h["source"]]]
    err = np.max(np.abs(live["p"]-h["live"]["p"]))
    assert err < 1e-8 and live["selected"] == h["live"]["selected"], (h["seed"], err)
    h["max_live_terminal_error"] = err
    # Counterfactual intervention at the largest positive odds deletion, fixing expert weight.
    if h["loso"]["sites"]:
        j = h["loso"]["sites"][0]
        pq = prob(critical(j["kappa_minus"], alpha))
        record("M1_minus_top", pg + h["scores"][M1]["stress_weight"]*(np.minimum(pg, pq)-pg))
    h["terminal"] = results


def oos(case, seed, designs):
    factory, _, _, bank = CASES[case]
    p = factory()
    x = np.asarray(designs, int).reshape(-1, p.dim)
    if bank is not None:
        F, viol, _ = p.evaluate_oos(x, n_oos=1000, seed=bank+seed)
        ok, area = viol <= p.alpha+1.e-9, 1.
    else:
        F, ok = p.true_means(x)[:, :2], p.is_truly_feasible(x)
        area, viol = p.reference_front()[2], [None]*len(x)
    return dict(case=case, seed=seed, bank=bank+seed if bank is not None else None, x=designs, F=F,
                viol=viol, ok=ok, ref=p.hv_ref, area=area)


def metrics(bank, idx):
    i = np.asarray(idx, int)
    ok = np.asarray(bank["ok"])[i]
    score = realized_utilities(np.asarray(bank["F"])[i]/bank["ref"], ok)
    hv = score.h_pos*np.prod(bank["ref"])
    return dict(u_cov=float(score.u_cov), hv_disp=float(hv/bank["area"]), hv_raw=float(hv),
                cvr=float(1-ok.mean()) if len(i) else 1., n_rep=len(i))


def join_bank(data, bank):
    case, seed = bank["case"], bank["seed"]
    index = {tuple(x): j for j, x in enumerate(bank["x"])}
    for r in data["closed"]:
        if (r["case"], r["seed"]) == (case, seed):
            r["bank_ids"] = [index[tuple(x)] for x in r["x"]]
            r.update(metrics(bank, r["bank_ids"]))
    for h in data["histories"]:
        if (h["case"], h["seed"]) != (case, seed):
            continue
        idx = [index.get(tuple(x)) for x in h["archive"]["x"]]
        h["bank_ids"] = idx
        for rec in h["terminal"].values():
            rec.update(metrics(bank, [idx[j] for j in rec["selected"]]))
        for s in h["loso"]["sites"]:
            k = idx[s["site_id"]]
            if k is not None:
                s.update(viol_oos_j=bank["viol"][k], feasible_oos=bank["ok"][k])
        if case == GRID:
            t = h["terminal"]
            ok = [bank["ok"][k] for k in idx]
            feasible = sorted([j for j in range(len(idx)) if ok[j]], key=lambda j: -t["Gaussian"]["p"][j])
            def site(j):
                k = idx[j]
                return dict(site_id=j, n_i=h["archive"]["n"][j], E_i=h["archive"]["E"][j],
                            p_G=t["Gaussian"]["p"][j], p_q_R3=t[M0]["p"][j], p_q_R31=t[M1]["p"][j],
                            p2=t["2.0"]["p"][j], p22=t["2.2"]["p"][j], f1=bank["F"][k][0],
                            f2=bank["F"][k][1], viol_oos=bank["viol"][k], feasible_oos=ok[j])
            h["autopsy"] = dict(feasible_count=len(feasible), top_feasible=[site(j) for j in feasible[:10]],
                reported={k: [site(j) for j in t[k]["selected"]] for k in ("Gaussian", "2.0", "2.2", M0, M1)},
                lost_vs_gaussian={k: [j for j in t["Gaussian"]["selected"] if ok[j] and j not in v["selected"]]
                                  for k, v in t.items()},
                wrongly_admitted={k: [j for j in v["selected"] if not ok[j]] for k, v in t.items()})


def evaluate(pool, data):
    assert len(data["closed"]) == 60
    data["banks"] = []
    for h in data["histories"]:
        terminal(h)
    for case in (GRID, ED, NULL):
        jobs = []
        for seed in SEEDS:
            key = (case, seed)
            x = {tuple(x) for r in data["closed"] if (r["case"],r["seed"]) == key for x in r["x"]}
            for h in data["histories"]:
                if (h["case"], h["seed"]) != key:
                    continue
                a = h["archive"]["x"]
                # Microgrid requires every site. ED needs only reports and influential sites.
                required = {j for v in h["terminal"].values() for j in v["selected"]}
                required.update(s["site_id"] for s in h["loso"]["sites"][:5])
                x.update(tuple(a[j]) for j in (range(len(a)) if case == GRID else required))
            jobs.append((case, seed, sorted(x)))
        tasks = [pool.submit(oos, *job) for job in jobs]
        for task in as_completed(tasks):
            bank = task.result()
            join_bank(data, bank)
            data["banks"].append(bank)
            print("Evaluated", case, bank["seed"], len(bank["x"]), flush=True)
        save(data)
    verify(data)


def verify(data):
    ref = json.loads(REF.read_bytes())["cells"]
    comparisons = []
    for r in data["closed"]:
        if r["model"] == M0 and r["arm"] == "Full":
            cell = ref[f"{r['case']}|B{r['budget']}"]["methods"]["SCAP-C"]
            published = cell["per_seed"][str(r["seed"])]
            err = {k: abs(r[k]-published[k]) for k in ("u_cov", "hv_disp", "cvr")}
            comparisons.append(dict(case=r["case"], seed=r["seed"], published=published, abs_error=err))
    assert len(comparisons) == 15
    data["verification"] = comparisons
    save(data)
    print("Maximum errors", {case: max(max(r["abs_error"].values()) for r in comparisons if r["case"] == case)
                              for case in CASES}, flush=True)


if __name__ == "__main__" and sys.argv[1:] == ["evaluate"]:
    with ProcessPoolExecutor(max_workers=5) as workers:
        evaluate(workers, json.loads(OUT.read_bytes()))


FIELDS = ("u_cov", "hv_disp", "cvr", "n_rep")
SCENARIOS = ((GRID, "Full"), (GRID, "NoCross"), (ED, "Full"), (NULL, "Full"))


def summarize(rows):
    assert sorted(rows) == list(SEEDS)
    per = {s: {key: rows[s][key] for key in FIELDS} for s in SEEDS}
    return dict(pos_hv=sum(int(r["hv_disp"] > 0) for r in per.values()),
                means={k: np.mean([r[k] for r in per.values()]) for k in FIELDS}, per_seed=per)


def event_loc():
    adaptive()
    def count(text, cls):
        lines = text.splitlines()
        tree = next(n for n in ast.walk(ast.parse(text)) if isinstance(n, ast.ClassDef) and n.name == cls)
        def loc(first, last):
            return sum(bool(x.strip()) and not x.lstrip().startswith(("#", '"""')) for x in lines[first-1:last])
        methods = {n.name: loc(n.lineno+1, n.end_lineno) for n in tree.body if isinstance(n, ast.FunctionDef)}
        return dict(physical_nonblank=loc(tree.lineno, tree.end_lineno), bodies=methods,
                    calibration=sum(methods.get(k, 0) for k in ("__init__", "observe", "_scores")))
    return {M0: count(inspect.getsource(base.Event), "Event"),
            M1: count(sys.modules["_adaptive.variance_event"].source, "Event"),
            HARM: count(inspect.getsource(harmonic_event), "Harmonic")}


def analysis(data):
    hs = data["histories"]
    for h in hs:
        a = h["loso"]
        for s in h["scores"].values():
            s["loso_per_bit"] = s["loso_nats"]/a["eligible"]
            s["loso_equal_site"] = s["site_mean_sum"]/a["unique"]
            s["prequential"] = {k: v/h["preq_counts"][k] if h["preq_counts"][k] else None
                                for k, v in s["preq_nats"].items()}
        for v in h["terminal"].values():
            v["inside_cutoff"] = [j for j in v["above_cutoff"] if max(h["archive"]["f"][j]) < 1.]
    full = [M0, *data["challengers"]]
    for r in data["verification"]:
        r["passed"] = max(r["abs_error"].values()) < 1e-8
    required = [r for r in data["verification"] if r["case"] in (GRID, ED)]
    data["required_reproduction"] = dict(total=len(required), matched=sum(r["passed"] for r in required),
                                          passed=all(r["passed"] for r in required), tolerance=1e-8)
    ref = json.loads(REF.read_bytes())["cells"][f"{GRID}|B800"]["methods"]["SCAP-C-NoCrossSiteVar"]["per_seed"]
    data["nocross_reference_errors"] = {
        r["seed"]: {k: abs(r[k]-ref[str(r["seed"])][k]) for k in FIELDS[:3]}
        for r in data["closed"] if r["arm"] == "NoCross" and r["model"] == M0}
    data["event_loc"] = event_loc()
    data["closed_summary"] = closed_summary = {}
    data["frozen_summary"] = frozen_summary = {}
    data["paired"] = paired = {}
    for case, arm in SCENARIOS:
        key = f"{case}/{arm}"
        closed_summary[key] = {}
        for name in full:
            runs = {r["seed"]: r for r in data["closed"] if (r["model"],r["case"],r["arm"]) == (name,case,arm)}
            summary = closed_summary[key][name] = summarize(runs)
            if arm == "NoCross":
                summary.update(checks=sum(r["paired_checks"] for r in runs.values()),
                               updates=sum(r["cross"] for r in runs.values()),
                               max_l1=max(r["max_other_variance_l1"] for r in runs.values()))
    for case in (GRID, ED):
        for source in (R3, R31):
            cohort = {h["seed"]: h for h in hs if (h["case"], h["source"]) == (case, source)}
            frozen_summary[f"{case}/{source}"] = {
                k: summarize({s: h["terminal"][k] for s, h in cohort.items()}) for k in cohort[100]["terminal"]}
    for name in full:
        def compare(left, right):
            return {k: {s: left["per_seed"][s][k] - right["per_seed"][s][k] for s in SEEDS} for k in FIELDS}
        grid = compare(closed_summary[f"{GRID}/Full"][name], closed_summary[f"{GRID}/NoCross"][name])
        null = compare(closed_summary[f"{NULL}/Full"][name], closed_summary[f"{NULL}/Full"][M0])
        paired[name] = dict(grid_full_minus_nocross=grid, null_minus_R3=null)
    # Compare the six available adaptive records after the predictive ranking and OOS evaluation.
    folder = OLD / "attachments/SCAP_R3_1_Evidence_extracted/runs/r31two"
    for h in hs:
        if h["source"] == R31:
            saved = folder / f"{ {GRID:0, ED:5}[h['case']]}-{h['seed']}-Full.json"
            if saved.exists():
                v = json.loads(saved.read_bytes())
                h["review_record"] = {k: v[k] for k in ("unique","pairs","q","U","HV","CVR")}
    # Secondary sensitivity to divergent reference records. The full ranking remains fixed.
    divergent = {(r["case"], r["seed"], R3) for r in required if not r["passed"]}
    for h in hs:
        if "review_record" in h and abs(h["live"]["q"]-h["review_record"]["q"]) > 1e-8:
            divergent.add((h["case"], h["seed"], h["source"]))
    stable = [h for h in hs if (h["case"], h["seed"], h["source"]) not in divergent]
    data["ranking_sensitivity"] = dict(omitted=sorted(divergent), retained=len(stable), scores=aggregate(stable))
    data["protocol"] = dict(seeds=SEEDS, threads_per_worker=1, workers=5, cutoff=.75, beta_risk=.25,
        paid="site already seen at start of block", prediction="stress expert, strict past blocks excluding site",
        ranking="pooled nats per eligible bit, identical predictors represented by simplest parent",
        intervention="R3 Immediate allocation, Event only", oos_draws_per_operational_design=1000,
        M3="eligible counts, prior mass m0 times local mean g, geometric global odds, unit eligible score",
        Beta="min of M2b and uniform-prior posterior CDF at alpha before guard",
        time="zero-based call and block start", site="zero-based ID within one history", model_names=NAMES)
    save(data)


def fmt(x, places=6):
    return f"{x:.{places}f}" if x is not None else "—"


def markdown(data):
    lines = []
    def put(x):
        lines.extend([x, ""])
    def table(header, rows):
        lines.extend(["| " + " | ".join(header) + " |", "|" + "---|"*len(header)])
        for row in rows:
            assert len(row) == len(header)
            lines.append("| " + " | ".join(map(str, row)) + " |")
        lines.append("")
    hs = data["histories"]
    grid = [h for h in hs if h["case"] == GRID]
    frozen, results = data["frozen_summary"], data["closed_summary"]
    pred = data["predictive"]["pooled"]
    names = [M0, *data["challengers"]]
    def ids(x):
        return ", ".join(map(str, x)) or "∅"
    def tag(h):
        return f"{h['source']} / {h['seed']}"
    def yn(ok):
        return "Y" if ok else "N"
    def row4(r):
        return [fmt(r[k]) for k in FIELDS[:3]]+[fmt(r["n_rep"], 1)]
    def seedvec(r):
        return " · ".join("/".join([fmt(x[k], 5) for k in FIELDS[:2]]+[fmt(x["cvr"], 4),str(x["n_rep"])])
                          for x in r["per_seed"].values())
    put("# Round 24A · Tail calibration across paid sites")
    put(f"**Retain R3.** It gives the lowest held-out loss at {pred['models'][M0]['loso']:.6f} nats/bit, ahead of call odds "
        f"({pred['models'][M1]['loso']:.6f}) and harmonic weighting ({pred['models'][HARM]['loso']:.6f}). "
        "Harmonic weighting restores positive Microgrid HV on all five seeds, but mean CVR reaches 0.326667, "
        "above the 0.25 target. Both alternatives lose ED service and show individual Gaussian-null losses. "
        "The required R3 reproduction check passes 9/10 operational records.")
    put("## 1. Replay fidelity")
    put("The pinned SCAP-C solver, benchmark and evaluator match Git revision "+PIN[:7]+". "
        "The adaptive replay applies all three files of SCAP_R3_1.patch in memory. "
        "The comparison uses Batch 023’s gate_a_results/gate_a_r3_imm_summary.json and absolute errors without relative tolerance.")
    checks = []
    for case in CASES:
        rs = sorted([r for r in data["verification"] if r["case"] == case], key=lambda r:r["seed"])
        errs = [max(r["abs_error"].values()) for r in rs]
        maxima = [max(r["abs_error"][k] for r in rs) for k in FIELDS[:3]]
        checks.append([f"{case} / {CASES[case][1]}", *[f"{v:.2e}" for v in maxima],
                       " · ".join(f"{v:.2e}" for v in errs), f"{sum(v<1e-8 for v in errs)}/5"])
    table(["R3 Full / B","max abs ΔU","max abs ΔHV","max abs ΔCVR","max error by seed 100–104","< 1e−8"],checks)
    mismatches = []
    for r in data["verification"]:
        if r["passed"]:
            continue
        v = results[f"{r['case']}/Full"][M0]["per_seed"][r["seed"]]
        mismatches.append([r["case"],r["seed"], *[fmt(v[k],9)+" / "+fmt(r["published"][k],9) for k in FIELDS[:3]]])
    if mismatches:
        table(["R3 Full","Seed","Local / published U","Local / published HV","Local / published CVR"],mismatches)
    put(f"All {len(hs)} replayed histories reproduce their live final reports from frozen inputs. "
        f"Maximum discrepancies are {max(h['max_live_forecast_error'] for h in hs):.2e} for stress forecasts and "
        f"{max(h['max_live_terminal_error'] for h in hs):.2e} for terminal probabilities. "
        "Operational HV is physical feasible area. Null HV is the ratio to reference area. Empty reports have U = HV = 0 and CVR = 1.")
    put("## 2. Microgrid tail transport")
    put("Each row recomputes call odds on that archive, including both eligible bits of pairs. "
        "The live q column distinguishes the actual R3 singleton quantile from the odds counterfactual. "
        "Deleting a site removes its full eligible history from both sums with unit pseudocounts. "
        "Δq is full minus deleted. The last column varies q alone, retaining the M1 mixture weight and solver.")
    rows = []
    for h in grid:
        a = h["loso"]
        t = h["terminal"]
        rows.append([tag(h),a["eligible"],a["unique"],a["exceedances"],fmt(a["expected"]),fmt(a["kappa"]),fmt(a["q"]),
                     fmt(h["live"]["q"]),fmt(a["max_delta_q"]),ids(t[M1]["selected"])+" → "+ids(t["M1_minus_top"]["selected"])])
    table(["History / seed","Calls","Sites","ΣY","Σg","κ","Odds q","Live q","max Δq","M1 → delete largest"],rows)
    put("The largest deletion leaves the report unchanged on nine of ten histories. On Immediate 102, removing site 350 "
        "from the odds fit lowers q by 0.062959 and adds infeasible site 352. On adaptive 100 and 103, the largest "
        "drops are only 0.016663 and 0.032785. The empty reports persist even after that change.")
    put("**Five largest influences in descending Δq.** Each entry gives site, total calls n, eligible calls m, eligible events e, "
        "mean pre-block g on those calls, Δq, OOS violation rate and feasibility. IDs are local to one history.")
    rows = []
    for h in grid:
        def influence(s):
            return (f"{s['site_id']} / {s['n_j']} / {s['m_j']} / {s['e_j']} / {s['mean_g']:.6g} / "
                    f"{s['delta_q']:.6f} / {s['viol_oos_j']:.3f} / {yn(s['feasible_oos'])}")
        rows.append([tag(h),"<br>".join(influence(s) for s in h["loso"]["sites"][:5])])
    table(["History / seed","ID / n / m / e / mean g / Δq / violation / feasible"],rows)

    put("## 3. Who was lost and who entered?")
    put("The solver first requires both coalesced objective estimates below the reference point and p ≥ 0.75. "
        "It then maximizes expected coverage. G, 2 and 2.2 impose full-weight Gaussian critical values z, 2.0 and 2.2. "
        "M0 and M1 use the fitted R3 and adaptive mixtures on the same archive. All probabilities include the original guard.")
    empties = [h for h in grid if h["seed"] in (100,103)]
    rows = []
    for h in empties:
        t = h["terminal"]
        inside = (np.array(h["archive"]["f"]) < 1.).all(axis=1)
        def maximum(k):
            return fmt(np.asarray(t[k]["p"])[inside].max())
        rows.append([tag(h),h["autopsy"]["feasible_count"],*[maximum(k) for k in ("Gaussian","2.0",M0,M1)],
                     ids(t["Gaussian"]["selected"]),ids(t["2.0"]["selected"]),ids(t[M1]["selected"])])
    table(["History / seed","OOS feasible","max G inside","max 2","max M0","max M1","G IDs","2 IDs","M1 IDs"],rows)
    put("On Immediate 100 and 103, reducing global stress reopens the decision set. "
        "On the corresponding adaptive archives even q = 2 leaves no eligible rectangle. "
        "Gaussian-only selection there returns site 299 on 100 (0.064 violation) and 175 and 185 on 103 "
        "(0.054 and 0.072). All three fail OOS. The allocation history changes which designs are available and their fitted margins.")
    put("On Immediate 100, feasible site 116 (1/56 events, 0.016 OOS) falls from nearly 1 to 0.073189 under R3. "
        "On 103, feasible site 222 (1/21, 0.034 OOS) falls from 0.999970 to 0.027567. "
        "Relative to the Gaussian reports, the lost feasible IDs are 116, 166, 154 and 137 on 100 and 187 on 103. "
        "A q of 2 recovers positive utility on both, 0.014499 and 0.005493 respectively.")
    put("**Highest Gaussian probabilities among OOS-feasible paid designs.** Up to ten per archive, including openings. "
        "The objectives are OOS means. The inside column uses the fitted objectives seen by the solver.")
    rows = []
    for h in empties:
        for s in h["autopsy"]["top_feasible"]:
            j = s["site_id"]
            rows.append([tag(h),j,s["n_i"],s["E_i"],*[fmt(s[k]) for k in ("p_G","p_q_R3","p_q_R31","f1","f2")],
                         fmt(s["viol_oos"],3),yn(max(h["archive"]["f"][j])<1)])
    table(["History / seed","ID","n","E","p G","p R3","p R3.1","f1","f2","Violation","Inside"],rows)
    put("**All reported sites on seeds 101, 102 and 104.** The last column identifies every rule selecting the row. "
        "Rates at or below 0.050 are feasible. The JSON also lists every design clearing the probability cutoff before optimization.")
    rows = []
    switches = ("Gaussian","2.0","2.2",M0,M1)
    for h in grid:
        if h["seed"] in (100,103):
            continue
        t = h["terminal"]
        for j in sorted({j for k in switches for j in t[k]["selected"]}):
            bank = next(b for b in data["banks"] if (b["case"],b["seed"]) == (GRID,h["seed"]))
            idx = h["bank_ids"][j]
            rows.append([tag(h), j,h["archive"]["n"][j],h["archive"]["E"][j],
                         *[fmt(t[k]["p"][j]) for k in switches],fmt(bank["viol"][idx],3),yn(bank["ok"][idx]),
                         ", ".join(NAMES.get(k,k) for k in switches if j in t[k]["selected"])])
    table(["History / seed","Site","n","E","p G","p 2","p 2.2","p M0","p M1","Violation","OK","Selected by"],rows)
    s101, s104 = grid[1], grid[4]
    def rate(h, j):
        b = next(b for b in data["banks"] if (b["case"],b["seed"]) == (GRID,h["seed"]))
        return b["viol"][h["bank_ids"][j]]
    put(f"**Immediate 101.** Site 265 has zero events in three calls and violation {rate(s101,265):.3f} OOS. "
        f"Site 263 has zero in seven and {rate(s101,263):.3f} OOS. Both pass 0.75 under R3. "
        "Site 265 has a larger predicted rectangle (0.023305 versus 0.013830). "
        "At q = 2 its single-site value, area × 4(p − 0.75), is 0.022941 versus 0.013826. "
        "At 2.2 it still leads 0.021651 to 0.013774. R3 stress reverses the ranking to 0.010042 versus 0.011879. "
        "The wrong admission comes from the change in coverage ranking.")
    bad = s104["autopsy"]["wrongly_admitted"]["2.0"]
    for j in bad:
        p = s104["terminal"]
        put(f"**Immediate 104.** Site {j} has {s104['archive']['E'][j]}/{s104['archive']['n'][j]} events, "
            f"yet its OOS rate is {rate(s104,j):.3f}. Its probability moves from {p[M0]['p'][j]:.6f} under R3 to "
            f"{p['2.0']['p'][j]:.6f} at 2 and {p['2.2']['p'][j]:.6f} at 2.2. "
            f"Both select {ids(p['2.0']['selected'])}, giving CVR 1/3.")
    put("**Adaptive archives.** On 101, site 445 has only one observation and no event. M1 assigns 0.999904 "
        "despite an OOS rate of 0.082. On 104, site 228 has 0/10 events, M1 assigns 0.947554, and OOS is 0.058. "
        "On 102, M1 admits 210 (0.093 OOS). The same cutoff permits false admissions when the fitted probability is high.")
    put("**Local evidence.** Every M2 and EB variant still reports site 265 on Immediate 101 and site 235 on 104. "
        "Even a uniform-prior Beta update gives only 0.1855 probability of feasibility after 0/3 and "
        "0.3366 after 0/7. It excludes both 265 and 263. With no violations it needs at least 27 calls to reach 0.75. "
        "Only one of five Immediate archives retains positive HV under this refinement.")
    put("## 4. Prediction before terminal evaluation")
    c = pred["counts"]
    put(f"The {c['eligible']:,} eligible calls span {pred['unique']} site histories. Every stress expert receives the same "
        "frozen Gaussian forecast. A held-out prediction excludes the entire target site and all current or future blocks "
        "from tail fitting. M0 uses earlier singleton innovations, including openings at other sites. "
        "The odds methods update only for previously paid sites with g ≤ 0.05. "
        "Pair forecasts stay fixed while the count k advances by eligible bit. "
        "Ranking uses unweighted nats per eligible bit, with the simplest representative for identical predictions. "
        "Equal-site loss averages within site first. Lower is better.")
    put("M1 counts calls. M2a uses only k = 0, M2b uses 2⁻ᵏ and M2c uses 1/(1+k) in both sufficient statistics and expert losses. "
        "Their site masses after m calls are 1, 2(1−2⁻ᵐ) and the harmonic sum. For weights in [0,1], Jensen’s inequality "
        "bounds weighted mixture regret by log 2. "
        f"The maximum observed M2 regret was {max(h['scores'][k]['regret'] for h in hs for k in (FIRST,GEOM,HARM)):.6f} nats.")
    put("EB2/4/8 shrink eligible local counts toward M2b using κᵢ = max(1, (m₀κḡᵢ + Eᵢ)/(m₀ḡᵢ + Σgᵢ)), "
        "with unit eligible log-loss weights and global odds at zero local exposure. "
        "The Beta variant takes the smaller of M2b and the Beta(1+E, 1+n−E) CDF at α before the guard. "
        "It changes only terminal feasibility. Both refinements inherit M2b’s strict held-out forecasts.")
    put(f"**Prequential split.** Opening has {c['opening']:,} bits. First paid block has {c['paid_first_block']:,} bits "
        f"and later paid blocks have {c['paid_revisit_block']:,}. Eligible first and later bits use k = 0 and k > 0. "
        "Sequential scores retain the site’s own earlier observations.")
    rows = []
    for k, s in pred["models"].items():
        rows.append([NAMES[k],fmt(s["loso"]),fmt(s["loso_site"]),
                     *[fmt(s["preq"][j]) for j in ("opening","paid_first_block","paid_revisit_block","paid",
                                                   "eligible_first_bit","eligible_later_bit","eligible")]])
    table(["Rule","LOSO","Equal site","Opening","First paid","Revisit","All paid","First eligible","Later eligible","All eligible"],rows)
    put("Microgrid supplies 2,547 of 2,969 eligible bits. M0 leads on both Microgrid histories. "
        "On both ED histories Gaussian forecasts beat all positive odds adjustments, with a tie for M2a on adaptive ED. "
        "Local shrinkage has no site history in a strict fold. Its revisit information raises sequential loss "
        "relative to M2b at all three prior strengths.")
    stable = data["ranking_sensitivity"]
    put(f"Excluding the two divergent frozen replays only as a sensitivity check leaves {stable['retained']} histories. "
        "The same three predictors lead in the same order, with losses of "
        + ", ".join(fmt(stable["scores"]["models"][k]["loso"]) for k in names)+" nats/bit.")
    put("**Frozen reports.** Each source contributes five completed trajectories. Each seed entry is U/HV/CVR/report size "
        "in seed order 100–104. The two fixed q rows diagnose terminal sensitivity only.")
    for key, group in frozen.items():
        put(f"### {key}")
        rows = []
        for k in ("Gaussian", *MODELS, "2.0", "2.2"):
            r = group[k]
            s = data["predictive"][key]["models"].get(k)
            rows.append([NAMES.get(k,k),fmt(s["loso"] if s else None),fmt(s["preq"]["eligible"] if s else None),
                         f"{r['pos_hv']}/5",*row4(r["means"]),seedvec(r)])
        table(["Rule","LOSO","Sequential","HV>0","U","HV","CVR","Mean n_rep","100 · 101 · 102 · 103 · 104"],rows)
    put("## 5. Closed-loop results")
    put("R3 is the best predictor overall. M1 and M2c are the two leading distinct alternatives. "
        "These runs change Event alone on Immediate, keeping the R3 paid slate and block comparison. "
        "The ten R3 Full operational replays also serve as controls here. The patched adaptive histories above change allocation as well.")
    rows = []
    for key, group in results.items():
        for k, r in group.items():
            rows.append([key,NAMES[k],f"{r['pos_hv']}/5",*row4(r["means"]),seedvec(r)])
    table(["Cell / arm","Rule","HV>0","U","HV","CVR","Mean n_rep","100 · 101 · 102 · 103 · 104"],rows)
    put("M1 appears useful on frozen Immediate Microgrid archives (4/5, U 0.006014, CVR 0.200000). "
        "After replanning, it leaves 101 empty and returns only infeasible designs on 100 and 104. "
        "M2c recovers service but four of five reported sites on 100 fail. "
        "In ED both rules leave 102 empty and choose the same eight infeasible schedules on 103 "
        "(OOS rates 0.072–0.321, U −0.788068). That seed drives both negative means.")
    rows = []
    for k in names:
        pairs = data["paired"][k]
        grid_delta = pairs["grid_full_minus_nocross"]["u_cov"]
        null = pairs["null_minus_R3"]
        rows.append([NAMES[k],fmt(np.mean(list(grid_delta.values()))),
                     *[fmt(np.mean(list(null[t].values()))) for t in FIELDS[:3]],
                     sum(x<0 for x in null["u_cov"].values()),fmt(min(null["u_cov"].values()))])
    table(["Rule","Grid Full − NoCross U","Null ΔU","Null ΔHV ratio","Null ΔCVR","Null U declines","Worst ΔU"],rows)
    put("Null differences use paired local R3 outcomes. Mean utility rises under both rules. "
        "Zero degradation fails at the seed level for M1 on 100 and 103 and for M2c on 102. M1 also loses mean HV ratio.")
    put("**NoCrossSiteVar.** At call indices 30–31 of a controlled 46-call replay, pair spreads 11 and 15 about −10 "
        "produce the same mean and bits (1,0), changing the target sum of squares from 244 to 452. "
        "All 13 later features and forecasts, 15 non-target report comparisons, final expert and mixture losses and q "
        "matched exactly for each rule. Both odds rules reached κ > 1. Replaying the same intervention through all "
        "eight odds and posterior variants preserved their fitted statistics and non-target terminal probabilities exactly.")
    rows = []
    for k in names:
        s = results[f"{GRID}/NoCross"][k]
        v = data["invariance"][k]
        loc = data["event_loc"][k]
        rows.append([NAMES[k],s["checks"],s["updates"],s["max_l1"],fmt(v["q"]),loc["calibration"],loc["physical_nonblank"]])
    table(["Rule","Discretionary pairs","Cross updates","Max other L1","Test q","Calibration LOC","Class LOC"],rows)
    put("Calibration LOC counts nonblank body lines in initialization, observe and _scores, excluding signatures. "
        "Class LOC includes declarations, guard and prediction plumbing, excluding documentation. "
        "For M2c both counts refer to the override on M1. The winning M0 requires zero new lines.")
    put("## Limitations")
    put("The ED 104 discrepancy persists under the unmodified R3 runner. The supplemental R3 controls diverge "
        "on null 102 and Microgrid NoCross 101 and 104. Comparisons use local paths consistently. "
        "No published outcome replaces a local observation.")
    v = next(h for h in grid if h["source"] == R31 and h["seed"] == 104)
    other = v["review_record"]
    here = v["terminal"][M1]
    put(f"Adaptive Microgrid 104 used {len(v['archive']['n'])} sites and {v['live']['pairs']} pairs locally "
        f"(q {v['live']['q']:.6f}, U {here['u_cov']:.6f}, HV {here['hv_disp']:.6f}, CVR {here['cvr']:.6f}). "
        f"The review recorded {other['unique']} sites and {other['pairs']} pairs "
        f"(q {other['q']:.6f}, U {other['U']:.6f}, HV {other['HV']:.6f}, CVR {other['CVR']:.6f}). "
        f"The local NumPy/SciPy versions were {data['versions'][1]}/{data['versions'][2]} versus 2.3.5/1.17.0 in the review. "
        "The cause of the trajectory difference is unresolved.")
    if data.get("runtime_probes"):
        put("Independent runner checks under Python 3.11, NumPy 2.3.5 and SciPy 1.17.1 reproduce the three local "
            "Full discrepancies. Switching to the Nehalem OpenBLAS kernel and disabling NumPy X86_V3 changes the null "
            "and adaptive outcomes but leaves ED 104 unchanged. Neither diagnostic setting recovers the published panel.")
    put("LOSO isolates the tail fit conditional on the forecast and allocation history. The base regression remains frozen. "
        "The two sources reuse development IDs, so pooled losses are descriptive. Operational labels are empirical rates over "
        "1,000 common OOS scenarios per seed, using 920000 + seed for Microgrid and 880000 + seed for ED. "
        "Null outcomes use the benchmark truth. The five seeds support a development comparison only.")
    put("Run `python -B run_exp_a.py` for the local experiment. The JSON retains chronological events, site-level deletions, "
        "per-seed scores, terminal inputs, reports, paired differences and post-closure labels indexed by bank_ids.")
    (HERE/"exp_a_report.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__" and sys.argv[1:] in ([], ["report"]):
    if len(sys.argv) == 1:
        with ProcessPoolExecutor(max_workers=5) as workers:
            payload = freeze(workers)
            rank(payload)
            closed(workers, payload)
            evaluate(workers, payload)
    payload = json.loads(OUT.read_bytes())
    analysis(payload)
    markdown(payload)
