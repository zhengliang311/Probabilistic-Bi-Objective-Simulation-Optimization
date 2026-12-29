"""Local development replay. Run with python -B run_exp_b.py from the 042b1ef solver tree."""
import os
import sys
sys.dont_write_bytecode = True
for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"

import json
import re
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from copy import copy, deepcopy
from pathlib import Path
from statistics import mean

import numpy as np
import scipy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PRIOR = HERE.parents[1] / "batch_023_scap_hetkg_r3_gate_a_slurm_falsification"
OUTPUT = HERE / "exp_b_results.json"
SUMMARY = json.loads((PRIOR / "gate_a_results/gate_a_r3_imm_summary.json").read_bytes())
PATCH = (PRIOR / "attachments/SCAP_R3_1.patch").read_text(encoding="utf8")
sys.path.insert(0, str(ROOT / "s_hetmoo_2026"))
from s_hetmoo_scap import runner, variance_event, acquisition_report as acq
from s_hetmoo_cov.coverage_dp import realized_utilities, _union_area
from benchmarks.synthetic_suite import build_synthetic_suite
from engineering_cases.ed_staffing_24 import EDStaffing24Problem
from engineering_cases.microgrid_bess_24 import MicrogridBESS24Problem
from phase0_tan_errata.problems import compute_hv_2d

# Ordering and engineering evaluation banks from SCAP_R3_1_Replay.py.
CELLS = (("Microgrid-BESS-24", 800), ("Het-RZDT2", 300), ("HD-Nonlin-20", 500),
         ("HD-Spectral-30", 500), ("Homo-Null-20", 800), ("ED-Staff-24", 300))
BANKS = {0: (MicrogridBESS24Problem, None, 920000),
         5: (EDStaffing24Problem, (True, False, False), 880000)}
SEEDS = tuple(range(100, 105))
HD, HET, KEY = (2, 3), (0, 2, 3), (2, 3, 1)
LABEL = ("Microgrid", "RZDT2", "Nonlin", "Spectral", "Null", "ED")
SCALE = 1 / (.25 * np.sqrt(2*np.pi))
OWN = {"O1_paid_only": ("paid", 1.), "O2_all_slate": ("all", 1.),
       "O1_exact": ("paid", SCALE), "O2_exact": ("all", SCALE),
       "O3_paid_plus_unpaid_delta": ("delta", 1.)}
PART2 = ("Base", "F1_PaidSlate", "F2_PairVs2Singles", *OWN)
PART3 = ("Base", "Adaptive", "CombinedOriginal", "CombinedAdaptive")
TARGETS = (60, 150, 250, 350, 450)


def ownership_area(f, p, mask):
    """Upper clip as in discovery. Each active rectangle starts a suffix on each axis."""
    x, y = np.minimum(f, 1.).T
    ux, uy = np.unique(np.r_[x[x < 1], 1.]), np.unique(np.r_[y[y < 1], 1.])
    A = np.outer(np.diff(ux), np.diff(uy))
    active = mask & (x < 1.) & (y < 1.)
    cover = (ux[None, :-1, None] >= x[:, None, None]) & (uy[None, None, :-1] >= y[:, None, None])
    cover &= active[:, None, None]
    top = np.max(np.where(cover, p[:, None, None], -np.inf), axis=0, initial=-np.inf)
    winners = cover & (p[:, None, None] >= top - 1e-12)
    shares = A / np.maximum(1, winners.sum(axis=0))
    return np.einsum("ijk,jk->i", winners, shares)


def areas(f, p, paid, variant):
    if variant == "Base":
        return (1-f).clip(0).prod(axis=1)
    mode, _ = OWN[variant]
    if mode == "delta":
        # Paid ownership has priority on every covered cell. Unpaid wins only outside it.
        return ownership_area(f, p+2.*paid, np.ones_like(paid))
    return ownership_area(f, p, paid if mode == "paid" else np.ones_like(paid))


def weights(area, sd, z, variant):
    scale = OWN[variant][1] if variant in OWN else 1.
    return np.divide(scale*area*np.exp(-.5*z*z), sd, out=np.zeros_like(sd), where=sd > 0)


def patched(module, hunks):
    """Apply only selected original-line hunks of the reviewed patch to a string."""
    path = Path(module.__file__)
    source = path.read_text(encoding="utf8").splitlines()
    block = PATCH.split("/"+path.name+"\n+++ ")[1].split("\n--- ")[0]
    changes = re.findall(r"^@@ -(\d+),\d+ .*?@@\n(.*?)(?=^@@ |\Z)", block, re.M | re.S)
    found = set()
    for start, chunk in reversed(changes):
        if int(start) not in hunks:
            continue
        found.add(int(start))
        lines = chunk.splitlines()
        before = [x[1:] for x in lines if not x.startswith("+")]
        after = [x[1:] for x in lines if not x.startswith("-")]
        pos = int(start)-1
        assert source[pos:pos+len(before)] == before, (path, start)
        source[pos:pos+len(before)] = after
    assert found == set(hunks)
    return "\n".join(source)+"\n"


def configure(arm, best, capture):
    """Private module namespaces prevent one worker's previous arm leaking into the next."""
    combined = arm.startswith("Combined")
    f1 = arm in ("F1_PaidSlate", "Adaptive") or combined
    f2 = arm in ("F2_PairVs2Singles", "Adaptive") or combined
    odds = arm in ("Adaptive", "CombinedAdaptive")
    variant = best if combined else arm if arm in OWN else "Base"
    h = ([211] if f1 else []) + ([122, 143, 157] if f2 else [])
    src = patched(acq, h)
    if variant in OWN:
        src = src.replace("rng, local_only=False):", "rng, local_only=False, p=None):")
        src = src.replace("tangent, rng, var.local_only)", "tangent, rng, var.local_only, prob_f)")
        src = src.replace("area = (1-f).clip(0).prod(axis=1)",
                          "area = areas(f, p, paid, variant)\n        observe_area(f, area)")
        src = src.replace("np.divide(area*np.exp(-.5*z*z), sd, out=np.zeros_like(sd), where=sd>0)",
                          "weights(area, sd, z, variant)")
    stats = dict(max_union=0., negative_slates=0, over_one=0)
    def observe_area(f, area):
        union = float(area.sum())
        stats["max_union"] = max(stats["max_union"], union)
        stats["negative_slates"] += int(f.min() < 0)
        stats["over_one"] += int(union > 1+1e-12)
    if capture is not None:
        src = src.replace("        if self.zero or self.fixed:",
                          "        capture(locals())\n        if self.zero or self.fixed:")
    a = dict(vars(acq), areas=areas, weights=weights, variant=variant,
             observe_area=observe_area, capture=capture)
    exec(compile(src, acq.__file__, "exec"), a)
    v = vars(variance_event).copy()
    if odds:
        exec(compile(patched(variance_event, [322, 353]), variance_event.__file__, "exec"), v)
    r = vars(runner).copy()
    exec(compile(patched(runner, [104] if odds else []), runner.__file__, "exec"), r)
    r.update(Policy=a["Policy"], Event=v["Event"])
    return r, stats


def evaluate(cell, seed, prob, out, ref):
    """Terminal truth is accessed only after the final report. Use Gate A's HV units."""
    X = np.asarray(out["recommended_x"], int).reshape(-1, prob.dim)
    arch = dual = discovered = omission = None
    if cell in BANKS:
        F, viol, _ = prob.evaluate_oos(X, n_oos=1000, seed=BANKS[cell][2]+seed)
        ok = viol <= prob.alpha+1e-9
        unit = 1.
    else:
        F, ok = prob.true_means(X)[:, :2], prob.is_truly_feasible(X)
        unit = ref["hv_raw"]/ref["hv_disp"]
        all_x = np.array(sorted({tuple(b["x"]) for b in out["actions"]}))
        good = prob.is_truly_feasible(all_x)
        arch_raw = compute_hv_2d(prob.true_means(all_x)[good, :2], prob.hv_ref)
        arch = arch_raw/unit
        discovered = arch_raw/np.prod(prob.hv_ref)
    hv = compute_hv_2d(F[ok], prob.hv_ref)
    if cell == 1:
        left = F[ok, 0] < .5
        dual = all(compute_hv_2d(F[ok][side], prob.hv_ref) < hv for side in (left, ~left))
    u = float(realized_utilities(F/prob.hv_ref, ok).u_cov)
    reported = hv/np.prod(prob.hv_ref)
    if arch is not None:
        omission = discovered-reported
    return dict(u_cov=u, hv_raw=hv, hv_disp=hv/unit, arch=arch, dual=dual, pos_hv=int(hv > 0),
                cvr=float(1-ok.mean()) if len(ok) else 1., size=len(X),
                discovered=discovered, omission=omission, charge=reported-u)


def run(task):
    arm, cell, mode, seed, best = task
    assert seed in SEEDS
    name, N = CELLS[cell]
    method = {"Full": "SCAP-C", "NoCross": "SCAP-C-NoCrossSiteVar"}[mode]
    if cell in BANKS:
        factory, det, _ = BANKS[cell]
        prob = factory()
    else:
        prob, det = build_synthetic_suite()[name], None
    matched = arm == "Base" and mode == "Full" and cell in KEY and seed == 100
    states = []
    targets = sorted([t for t in TARGETS if t < N] + ([100, 200] if N == 300 else []))
    def capture(d):
        t = int(d["a"].n.sum())
        if targets and t >= targets[0]:
            front = d["front"]
            top = int(np.flatnonzero(d["paid"])[0]) if len(front) else None
            states.append((targets.pop(0), t, d["opt"], d["prob_f"], d["H"], top,
                           d["self"].step % d["self"].interval == 0, deepcopy(d["rng"]), d["X"]))
    r, stats = configure(arm, best, capture if matched else None)
    final = {}
    def report(a, model, var, event):
        if a.n.sum() == N:
            final["splits"] = [len(tree) for tree in var.trees]
        return acq.report(a, model, var, event)
    r["report"] = report
    out = r["optimize"](runner.BlackBoxProblem(prob, det), N, method, seed)
    actions = out["actions"]
    assert out["total_evals"] == sum(b["cost"] for b in actions) == N
    assert mode == "Full" or out["cross_site_var_updates"] == 0
    assert sum(final["splits"]) == out["n_splits_accepted"]
    mix_error = abs(out["mix_loss"]-np.log(2)+np.logaddexp(*-np.asarray(out["expert_losses"])))
    assert mix_error < 1e-9
    ref = SUMMARY["cells"][f"{name}|B{N}"]["methods"]
    metrics = evaluate(cell, seed, prob, out, ref["SCAP-C"])
    gaps = [a["conv_gap"] for a in actions if "conv_gap" in a]
    assert min(gaps) >= -1e-10
    row = dict(arm=arm, cell=cell, problem=name, budget=N, mode=mode, seed=seed, best=best,
               **metrics, **final, splits_G=final["splits"][2], cross=out["cross_site_var_updates"],
               unique=out["n_unique"], pairs=out["n_fresh_pairs"], kg_flips=out["kg_flips"],
               repeat_calls=sum(a["cost"] for a in actions if a["kind"] == "repeat"),
               blocks=dict(Counter(a["kind"]+str(a["cost"]) for a in actions)),
               wall_sec=out["wall_time_sec"], min_gap=min(gaps), plans=len(gaps), mix_error=mix_error,
               geometry=stats if arm in OWN or best else None)
    if arm == "Base":
        old = ref[method]["per_seed"][str(seed)]
        row["reference_errors"] = {k: abs(row[k]-old[k]) for k in ("u_cov", "hv_disp", "hv_raw", "cvr")}
    if matched:
        assert not targets
        history = {a["step"]: a for a in actions}
        row["matched"] = [audit(*s, history[s[1]]) for s in states]
    return row


def tasks(arms, cells, best=None):
    return [(arm, c, mode, seed, best) for arm in arms for c in cells
            for mode in (("Full", "NoCross") if c in HET else ("Full",)) for seed in SEEDS]


def save(data):
    OUTPUT.write_text(json.dumps(data, indent=1, allow_nan=False, default=lambda x: x.item())+"\n",
                      encoding="utf8")


def execute(pool, work, data):
    done = {(r["arm"], r["cell"], r["mode"], r["seed"], r["best"]) for r in data["runs"]}
    jobs = {pool.submit(run, t): t for t in work if t not in done}
    for job in as_completed(jobs):
        row = job.result()
        data["runs"].append(row)
        save(data)
        print(len(data["runs"]), jobs[job], round(row["wall_sec"], 2),
              max(row.get("reference_errors", {}).values(), default=0.), flush=True)


def unit_tests():
    # Two equal coordinates with an exact tie, a dominated site, a near tie and empty rectangles.
    f = np.array([[.1, .6], [.1, .6], [.4, .3], [.6, .7], [.9, .15], [1., .1], [1.1, .4]])
    p = np.array([.9, .9, .8, .1, .8+5e-13, 1., .6])
    masks = [np.zeros(len(p), bool), np.ones(len(p), bool), np.arange(len(p)) < 4]
    errors, gaps, margins, gradients, risks = [], [], [], [], {}
    equal = ownership_area(f, p, masks[1])
    assert equal[0] == equal[1] and equal[3] == 0 and np.all(equal[5:] == 0)
    assert np.max(abs(ownership_area(f[:2], p[:2], masks[1][:2])-.18)) < 1e-12
    for diff, want in ((5e-13, [.18, .18]), (2e-12, [0., .36])):
        assert np.max(abs(ownership_area(f[:2], np.array([.5, .5+diff]), masks[1][:2])-want)) < 1e-12
    for mask in masks:
        owner = ownership_area(f, p, mask)
        assert (owner[~mask] == 0).all()
        errors.append(abs(owner.sum()-_union_area(f[mask & (f < 1).all(axis=1)])))
        for variant in OWN:
            a = areas(f, p, mask, variant)
            active = mask if OWN[variant][0] == "paid" else masks[1]
            errors.append(abs(a.sum()-_union_area(f[active & (f < 1).all(axis=1)])))
    for k in (1, 5, 20):
        # All copies of the paid site have identical prediction and covariance rows.
        idx = np.r_[np.zeros(k, int), 1:4]
        xy = np.array([[.12, .55], [.48, .29], [.71, .7], [.82, .08]])[idx]
        prob = np.array([.91, .64, .25, .82])[idx]
        paid = (idx != 1) & (idx != 3)
        B = np.array([[1., .4], [.2, .9], [.3, .7], [-.5, .8]])[idx]
        M, L = B@B.T, .3*B@B.T
        t = np.array([.4, .7, .2, .6])[idx]
        v = M.diagonal()+t*t*L.diagonal()
        g = -acq.ndtri(prob)*np.sqrt(v)
        for variant in OWN:
            r, _ = configure(variant, None, None)
            cls = r["Policy"].choose.__globals__["Plan"]
            opt = cls(xy, paid, g, np.ones(len(idx)), M, L, t, np.random.default_rng(100), p=prob)
            a = areas(xy, prob, paid, variant)
            active = paid if OWN[variant][0] == "paid" else np.ones_like(paid)
            errors.append(abs(a.sum()-_union_area(xy[active])))
            risk = float(opt.w@np.sqrt(v))
            trial = risks.setdefault(variant, [])
            trial.append(dict(copies=k, area=float(a[0]), w=float(opt.w[0]), risk=risk))
            errors.extend([abs(risk-trial[0]["risk"]), np.max(abs(a[:k]-trial[0]["area"]/k)),
                           np.max(abs(opt.w[:k]-trial[0]["w"]/k))])
            # Independent relaxed objective, including the piecewise linear discovery hinge.
            def relaxed(count):
                n, b = count.reshape(2, -1)
                A = acq.condition(M, (n+2*b)/opt.noise)
                C = acq.condition(L, b/2)
                miss = np.maximum(0., 1-opt.cover@(n+b+paid))
                return opt.w@np.sqrt((A.diagonal()+t*t*C.diagonal()).clip(0))+opt.mass@miss
            m = opt.m
            empty = np.zeros(2*m)
            grad = opt.gradient([])
            gradients.extend(abs((relaxed(h)-relaxed(-h))/2e-5-grad[i])
                             for i, h in enumerate(np.eye(2*m)*1e-5))
            for H in (1, 2, 7, 23):
                plan, gap = opt.greedy(H)
                gaps.append(gap)
                c = np.bincount(plan, minlength=2*m)
                assert np.abs(opt.value(plan)-relaxed(c)) < 1e-12
                assert sum(1+j//m for j in plan) == H
                for x in (empty, c[::-1], c*.5):
                    margins.append(relaxed(x)-opt.value(plan)-opt.gradient(plan)@(x-c))
    assert max(errors) < 1e-12 and min(gaps) >= -1e-10 and min(margins) >= -1e-10
    assert max(gradients) < 1e-8
    return dict(risks=risks, max_abs_error=max(errors), tie_result=equal.tolist(), gap_tests=len(gaps),
                min_gap=min(gaps), min_subgradient_slack=min(margins), max_gradient_error=max(gradients))


def cost_two(opt):
    """Enumerate all pairs and unordered two-single purchases, including repeated singletons."""
    M, L, m, t2 = opt.M, opt.L, opt.m, opt.t**2
    v = M.diagonal()+t2*L.diagonal()
    sd = np.sqrt(v.clip(0))
    d = opt.mass@opt.cover
    def changes(actions, dm, dl, disc):
        mid = np.sqrt((v[:, None]-dm).clip(0))
        post = np.sqrt((v[:, None]-dm-dl).clip(0))
        return actions, sd[:, None]-mid, mid-post, disc
    pair = changes([[m+i] for i in range(m)], M*M/(M.diagonal()+opt.noise/2),
                   t2[:, None]*L*L/(2+L.diagonal()), d)
    i, j = np.triu_indices(m)
    den = M.diagonal()+opt.noise
    r = M[i, j]/den[i]
    dm = M[:, i]**2/den[i]+(M[:, j]-M[:, i]*r)**2/(den[j]-M[i, j]*r)
    disc = d[i]+d[j]-((opt.cover.T*opt.mass)@opt.cover)[i, j]
    singles = changes(np.column_stack((i, j)).tolist(), dm, 0., disc)
    return pair, singles


def prefix(opt, menu, normals, incumbent):
    actions, mean_sd, log_sd, disc = menu
    u, v = opt.w@mean_sd, opt.w@log_sd
    gain = u+v+disc
    j = int(gain.argmax())
    chosen = actions[j]
    assert abs(opt.value([])-opt.value(chosen)-gain[j]) < 1e-10
    return dict(actions=chosen, mean=u[j], log_variance=v[j], discovery=disc[j], total=gain[j],
                kg32=opt.kg(chosen, normals, incumbent).mean())


def audit(target, t, original, p, H, top, compare, rng, X, actual):
    f, paid, m = original.f, original.paid, original.m
    fallback = top is None
    if fallback:
        # Empty report. Take largest p times area on the paid nondominated set.
        active = np.flatnonzero(paid)
        a = f[active]
        dom = (a[:, None] <= a).all(2) & (a[:, None] < a).any(2)
        front = active[~dom.any(0)]
        top = int(front[np.argmax(p[front]*areas(f, p, paid, "Base")[front])])
    sd = np.sqrt(original.K.diagonal().clip(0))
    z = original.g/np.where(sd > 0, sd, 1.)
    incumbent = acq.solve(f[paid], p[paid]).value
    normals = deepcopy(rng).standard_normal((32, m))
    menus = cost_two(original)
    results = {}
    old_area = float(areas(f, p, paid, "Base").sum())
    for name in ("Base", *OWN):
        probes = []
        for copies in (1, 5):
            # Copy only risk rows. Coalesce to the original action IDs before planning.
            ix = np.r_[np.arange(m), np.full(copies-1, top, int)]
            a = areas(f[ix], p[ix], paid[ix], name)
            area = np.bincount(ix, weights=a, minlength=m)
            opt = copy(original)
            opt.w = weights(area, sd, z, name)
            plan, gap = opt.greedy(H)
            assert gap >= -1e-10
            funded = plan[0]
            if compare:
                plan, _, _ = opt.compare(plan, deepcopy(rng), incumbent)
            act = plan[0]
            if name == "Base" and copies == 1:
                assert np.array_equal(opt.w, original.w)
                assert X[act % m].tolist() == actual["x"] and 1+act//m == actual["cost"]
            probes.append(dict(copies=copies, area=area.sum(), risk=opt.w@sd, gap=gap,
                               funded=funded, action=act, pair=prefix(opt, menus[0], normals, incumbent),
                               singles=prefix(opt, menus[1], normals, incumbent)))
        base, dup = probes
        results[name] = dict(inflation=old_area/base["area"] if base["area"] else None,
                             flip=dup["action"] != base["action"], risk_change=dup["risk"]-base["risk"],
                             original=base, duplicated=dup)
    return dict(target=target, t=t, horizon=H, m=m, top=top, empty_front=fallback, kg_step=compare,
                discovery_mass=original.mass.sum(), min_coordinate=f.min(), variants=results)


def panel(data, arm, cell, mode="Full"):
    records = [r for r in data["runs"] if (r["arm"], r["cell"], r["mode"]) == (arm, cell, mode)]
    records.sort(key=lambda r: r["seed"])
    assert tuple(r["seed"] for r in records) == SEEDS
    return records


def avg(rows, key):
    return mean(r[key] for r in rows)


def contrast(data, arm, cell, key="u_cov"):
    a, b = (panel(data, arm, cell, mode) for mode in ("Full", "NoCross"))
    return [r[key]-s[key] for r, s in zip(a, b)]


def choose(data):
    # A single development choice for both Event settings and every problem.
    def priority(arm):
        clean = all(mean(contrast(data, arm, c)) > 0 for c in HD)
        return clean, mean(avg(panel(data, arm, c), "u_cov") for c in KEY)
    return max(OWN, key=priority)


def experiment(data):
    data.update(unit=unit_tests(), cells=CELLS, seeds=SEEDS, scales=OWN, pin="042b1ef",
                versions=dict(python=sys.version, numpy=np.__version__, scipy=scipy.__version__),
                selection="Prefer positive mean paired utility on both HD cells, then maximize "
                          "equal-cell mean Full utility over the three Part 2 cells. One global choice.")
    with ProcessPoolExecutor(max_workers=5) as pool:
        execute(pool, tasks(PART2, KEY), data)
        best = data["selected"] = choose(data)
        save(data)
        print("selected", best, flush=True)
        execute(pool, tasks(["Base", "Adaptive"], range(6)), data)
        execute(pool, tasks(PART3[2:], range(6), best), data)


def bare_check(row):
    """Resolve a failed archive comparison against the directly imported, untouched optimizer."""
    cell, seed = row["cell"], row["seed"]
    name, N = CELLS[cell]
    method = "SCAP-C" if row["mode"] == "Full" else "SCAP-C-NoCrossSiteVar"
    out = runner.run_single_experiment(name, N, method, seed, checkpoints=[])
    scores = dict(u_cov=out["u_cov"], hv_raw=out["hv"], cvr=out["cvr"],
                  hv_disp=out["hv"] if out["hv_ratio"] is None else out["hv_ratio"])
    fields = ("u_cov", "hv_raw", "hv_disp", "cvr")
    error = max(abs(row[k]-scores[k]) for k in fields)
    same = error <= 1e-8 and row["pairs"] == out["n_fresh_pairs"] and row["unique"] == out["n_unique"]
    return dict(cell=cell, mode=row["mode"], seed=seed, max_error_vs_local=error,
                match=same, pairs=out["n_fresh_pairs"], unique=out["n_unique"], **scores)


def paired(gaps):
    loso = [mean(gaps[:i]+gaps[i+1:]) for i in range(5)]
    return dict(by_seed=gaps, mean=mean(gaps), positive=sum(x > 0 for x in gaps),
                loso=loso, min_loso=min(loso))


def score(cell, x):
    if cell == 0:
        return {"U>0": x["u_cov"] > 0, "CVR<=0.25": x["cvr"] <= .25, "positive>=4": x["pos_hv"] >= 4}
    if cell == 1:
        return {"HVr>=0.96": x["hv_disp"] >= .96, "dual>=4": x["dual"] >= 4}
    if cell in HD:
        limit = {2: .98, 3: .955}[cell]
        return {f"arch>={limit}": x["arch"] >= limit, "CVR<=0.10": x["cvr"] <= .1}
    if cell == 4:
        return {"CVR<=0.10": x["cvr"] <= .1}
    return {"U>=0.15": x["u_cov"] >= .15, "positive=5": x["pos_hv"] == 5}


MEANS = ("u_cov", "hv_raw", "hv_disp", "arch", "cvr", "pairs", "unique", "repeat_calls",
         "wall_sec", "discovered", "omission", "charge", "cross", "kg_flips")


def cell_summary(data, arm, c):
    res = {}
    for mode in (("Full", "NoCross") if c in HET else ("Full",)):
        rows = panel(data, arm, c, mode)
        x = {k: avg(rows, k) if rows[0][k] is not None else None for k in MEANS}
        x.update(pos_hv=sum(r["pos_hv"] for r in rows),
                 dual=sum(r["dual"] for r in rows) if c == 1 else None,
                 splits_G=sum(r["splits_G"] for r in rows),
                 split_seeds=[r["seed"] for r in rows if r["splits_G"]],
                 max_cross=max(r["cross"] for r in rows), min_gap=min(r["min_gap"] for r in rows))
        res[mode] = x
    res["checks"] = score(c, res["Full"])
    res["pass"] = all(res["checks"].values())
    if c in HET:
        res["contrast"] = paired(contrast(data, arm, c))
        if c in HD:
            res["archive_contrast"] = paired(contrast(data, arm, c, "arch"))
            res["decomposition"] = {key: sign*mean(contrast(data, arm, c, key))
                                    for key, sign in [("discovered", 1), ("omission", -1), ("charge", -1)]}
            assert abs(sum(res["decomposition"].values())-res["contrast"]["mean"]) < 1e-12
    return res


def historical():
    full, controls, gaps = {}, {}, {}
    for c in HET:
        name, N = CELLS[c]
        z = SUMMARY["cells"][f"{name}|B{N}"]["methods"]
        a, b = z["SCAP-C"], z["SCAP-C-NoCrossSiteVar"]
        full[c], controls[c] = a, b
        gaps[c] = [a["per_seed"][str(s)]["u_cov"]-b["per_seed"][str(s)]["u_cov"] for s in SEEDS]
    ref = np.prod(build_synthetic_suite()[CELLS[2][0]].hv_ref)
    def parts(x):
        h = x["hv_raw"]/ref
        discovered = x["archive_oracle_hv_ratio"]*h/x["hv_disp"]
        return np.array([discovered, h-discovered, x["u_cov"]-h])
    return dict(contrasts={LABEL[c]: paired(gaps[c]) for c in HET},
                pooled=paired([mean(a) for a in zip(*gaps.values())]),
                nonlin_components=(parts(full[2])-parts(controls[2])).tolist(),
                nonlin_arch=[r["archive_oracle_hv_ratio"] for r in (full[2], controls[2])])


def summarize(data):
    rows = data["runs"]
    expected = (tasks(PART2, KEY)+tasks(PART3[:2], range(6))+
                tasks(PART3[2:], range(6), data["selected"]))
    assert len(rows) == len(set(expected)) == 355
    assert {(r["arm"], r["cell"], r["mode"], r["seed"], r["best"]) for r in rows} == set(expected)
    assert data["selected"] == choose(data)
    rows.sort(key=lambda r: (r["arm"], r["cell"], r["mode"], r["seed"]))
    data["historical"] = historical()
    data["references"] = []
    evidence = PRIOR / "attachments/SCAP_R3_1_Evidence_extracted/runs/r31two"
    for r in rows:
        c, seed, mode = r["cell"], r["seed"], r["mode"]
        name, N = CELLS[c]
        if r["arm"] == "Base":
            ref = SUMMARY["cells"][f"{name}|B{N}"]["methods"]
            old = ref["SCAP-C" if mode == "Full" else "SCAP-C-NoCrossSiteVar"]["per_seed"][str(seed)]
            errors = r["reference_errors"]
        elif r["arm"] == "Adaptive":
            path = evidence / f"{c}-{seed}-{mode}.json"
            if not path.exists():
                continue
            ref = json.loads(path.read_bytes())
            old = {k: ref[v] for k, v in [("u_cov", "U"), ("hv_disp", "HV"), ("cvr", "CVR")]}
            errors = {k: abs(r[k]-old[k]) for k in old}
        else:
            continue
        data["references"].append(dict(arm=r["arm"], cell=c, seed=seed, mode=mode, reference=old,
                                       errors=errors, passed=max(errors.values()) <= 1e-8))
    assert len(data["references"]) == 45+37
    data["hv_divisors"] = {}
    for c, (name, budget) in enumerate(CELLS):
        ref = SUMMARY["cells"][f"{name}|B{budget}"]["methods"]["SCAP-C"]
        data["hv_divisors"][name] = ref["hv_raw"]/ref["hv_disp"]
    data["arms"] = {}
    for arm in dict.fromkeys(PART2+PART3):
        cells = range(6) if arm in PART3 else KEY
        s = {LABEL[c]: cell_summary(data, arm, c) for c in cells}
        out = data["arms"][arm] = dict(cells=s, hd_split_histories=sum(len(s[LABEL[c]]["Full"]["split_seeds"]) for c in HD),
                                      passes=sum(a["pass"] for a in s.values()),
                                      full_utility_key=mean(s[LABEL[c]]["Full"]["u_cov"] for c in KEY))
        if arm in PART3:
            out["pooled"] = paired([mean(a) for a in zip(*(contrast(data, arm, c) for c in HET))])
            out["global_checks"] = dict(positive_contrast=out["pooled"]["mean"] > 0,
                                        clean_controls=all(s[LABEL[c]]["NoCross"]["max_cross"] == 0 for c in HET),
                                        G_crossing=out["hd_split_histories"] >= 1)
            out["local_pass"] = out["passes"] == 6 and all(out["global_checks"].values())
            out["preservation"] = dict(dual5=s["RZDT2"]["Full"]["dual"] == 5,
                                        nonlin985=s["Nonlin"]["Full"]["arch"] >= .985,
                                        spectral_U=s["Spectral"]["Full"]["u_cov"] >= .516544,
                                        spectral_CVR=s["Spectral"]["Full"]["cvr"] <= .00625,
                                        gain=out["pooled"]["mean"] >= .029859)
    # Paired effects, including the only two further isolated interventions in the combined panel.
    data["effects"] = {}
    comparisons = [(arm, "Base", KEY) for arm in PART2[1:]]
    comparisons += [("CombinedAdaptive", "Adaptive", range(6)),
                    ("CombinedAdaptive", "CombinedOriginal", range(6))]
    for arm, ref, cells in comparisons:
        impacts = data["effects"][arm+" minus "+ref] = {}
        for c in cells:
            for mode in (("Full", "NoCross") if c in HET else ("Full",)):
                a, b = panel(data, arm, c, mode), panel(data, ref, c, mode)
                impacts[LABEL[c]+" "+mode] = {
                    key: paired([r[key]-t[key] for r, t in zip(a, b)])
                    for key in MEANS+("splits_G", "pos_hv", "dual") if a[0][key] is not None}
    states = [(c, a) for c in KEY for a in panel(data, "Base", c)[0]["matched"]]
    assert len(states) == 15
    data["matched_summary"] = {}
    for variant in ("Base", *OWN):
        v = [a["variants"][variant] for _, a in states]
        factors = [x["inflation"] for x in v if x["inflation"] is not None]
        data["matched_summary"][variant] = dict(
            flips=sum(d["flip"] for d in v), max_risk_change=max(abs(d["risk_change"]) for d in v),
            inflation_range=[min(factors), max(factors)],
            pair_wins=sum(d["original"]["pair"]["total"] > d["original"]["singles"]["total"] for d in v),
            kg_pair_wins=sum(d["original"]["pair"]["kg32"] > d["original"]["singles"]["kg32"] for d in v))
    g = [r["geometry"] for r in rows if r["geometry"]]
    data["checks"] = dict(n=len(rows), plans=sum(r["plans"] for r in rows),
                          min_gap=min(r["min_gap"] for r in rows), total_optimizer_sec=sum(r["wall_sec"] for r in rows),
                          negative_slates=sum(x["negative_slates"] for x in g),
                          over_one=sum(x["over_one"] for x in g), max_union=max(x["max_union"] for x in g),
                          max_control_cross=max(r["cross"] for r in rows if r["mode"] == "NoCross"),
                          earliest_decision="first discretionary block starting at or after target",
                          unavailable={"RZDT2": [350, 450]}, replacements={"RZDT2": [100, 200]})


def display(x):
    return "—" if x is None else str(x)


def verdict(flag):
    return "PASS" if flag else "FAIL"


def table(lines, headings, rows):
    lines.extend(["", "| " + " | ".join(headings) + " |", "|"+"---|"*len(headings)])
    for row in rows:
        assert len(row) == len(headings)
        lines.append("| " + " | ".join(map(display, row)) + " |")
    lines.append("")


SHORT = dict(zip(PART2, ("Base", "F1", "F2", "O1", "O2", "O1 exact", "O2 exact", "O3")))
SHORT.update(Adaptive="Adaptive", CombinedOriginal="Combined R3", CombinedAdaptive="Combined adaptive")


def report_text(data):
    arms, check, unit = data["arms"], data["checks"], data["unit"]
    best = data["selected"]
    def cell(arm, c):
        return arms[arm]["cells"][LABEL[c]]
    def nonlin(arm):
        return cell(arm, 2)
    def delta(arm, c):
        return cell(arm, c)["contrast"]["mean"]
    def hits(arm):
        return arms[arm]["passes"]
    def aggregate(arm):
        return arms[arm]["pooled"]
    winner = "CombinedAdaptive"
    order = (*KEY, 4, 5, 0)
    def cells_by_outcome(pass_flag):
        return ", ".join(LABEL[c] for c in order if cell(winner, c)["pass"] == pass_flag) or "none"
    lines = ["# Frozen ownership and allocation in SCAP-C",
             "",
             f"**{SHORT[best]}** was selected on the three allocation cells. With paid-slate ranking and "
             f"equal-cost KG it cleared **{hits('CombinedOriginal')}/6** local cell criteria under the R3 event "
             f"and **{hits('CombinedAdaptive')}/6** under adaptive odds. "
             f"Base cleared {hits('Base')}/6 and Adaptive cleared {hits('Adaptive')}/6.",
             "",
             f"The combined adaptive arm passed {cells_by_outcome(True)}. Failed cells were "
             f"{cells_by_outcome(False)}. " + ("**Hold Gate B.**" if not arms[winner]["local_pass"] else ""),
             "",
             "The six cells are " + ", ".join(f"{CELLS[c][0]} (B={CELLS[c][1]})" for c in order) + "."]
    table(lines, ["Local arm", *[LABEL[c] for c in order], "Pooled ΔU", "Min LOSO"],
          [[SHORT[a], *[verdict(cell(a, c)["pass"]) for c in order],
            aggregate(a)["mean"], aggregate(a)["min_loso"]] for a in PART3])
    lines.extend(["## Frozen geometry",
             "",
             f"The synthetic slates included ties at and around the tolerance, equal prediction rows, "
             f"a dominated site, empty paid sets and 1, 5 and 20 copies of a frontier site. "
             f"The largest absolute error across union sums, 1/k shares, weights and aggregate risk was "
             f"{unit['max_abs_error']}. The exact two-way tie split 0.36 into 0.18 each. "
             f"The minimum gap was {unit['min_gap']} over {unit['gap_tests']} synthetic plans and "
             f"{check['min_gap']} over {check['plans']} live pre-exchange plans. "
             f"The maximum finite-difference error at the origin was {unit['max_gradient_error']}. "
             f"The minimum supporting-plane slack was {unit['min_subgradient_slack']}.",
             "",
             "Each elementary cell goes to the highest feasibility probability, shared within 1e-12. "
             "O1 uses paid sites, O2 the whole slate. O3 gives paid sites priority and divides the remaining "
             "area among unpaid sites. The unit coefficient is 1/(4β) at β = 0.25. The exact-scale arms "
             f"use 1/(β√(2π)) = {SCALE}, the local Gaussian chain-rule factor for a fixed active envelope. "
             "Frozen nonnegative weights preserve convexity and the planning subgradient, including the zero "
             "subgradient at a discovery hinge.",
             "",
             "## Matched decisions on seed 100",
             "",
             "The first optional decision at or after each target retains the original slate, draws, "
             "horizon, action set and KG schedule. Five copies of the first paid report site by deletion "
             "priority are collapsed onto its existing action ID after weighting. S and P denote a singleton "
             "and a pair at the zero-based slate index. An arrow indicates an executed-action change after "
             "duplication. Area ratios use the old sum over all rectangles. Asterisks mark replacements "
             "for RZDT2 targets 350 and 450 beyond its 300-call budget."])
    states = [(c, a) for c in KEY for a in panel(data, "Base", c)[0]["matched"]]
    def actions(d, m):
        def code(k):
            return ("P" if k >= m else "S")+str(k % m)
        first, last = [code(d[key]["action"]) for key in ("original", "duplicated")]
        return first if first == last else first+"→"+last
    rows = []
    for c, s in states:
        v = s["variants"]
        target = str(s["target"])+("*" if s["target"] not in TARGETS else "")
        ratios = [f"{v[k]['inflation']:.4f}" if v[k]["inflation"] else "—" for k in list(OWN)[:2]]
        rows.append([LABEL[c], target, s["t"], *ratios, *[actions(v[k], s["m"]) for k in ("Base", *OWN)]])
    table(lines, ["Cell", "Target", "Actual", "Old/O1", "Old/O2", *[SHORT[k] for k in ("Base", *OWN)]], rows)
    requested = [a for _, a in states if a["target"] in TARGETS]
    exact = sum(a["t"] == a["target"] for a in requested)
    flips = sum(a["variants"]["Base"]["flip"] for a in requested)
    lines.extend([f"Of {len(requested)} in-budget targets, {exact} were exact and "
                  f"{len(requested)-exact} fell between discretionary decisions. "
                  f"Base flipped at {flips}/{len(requested)} of these probes and "
                  f"{data['matched_summary']['Base']['flips']}/15 including the replacements. "
                  "The ratios measure area duplication. Aggregate risk also depends on the Gaussian weights.", ""])
    lines.append("Mean cost-two gains below use exhaustive minimization of J over every pair and every two-single "
                 "multiset, including repeats. The mean update is applied first, then the log-variance update. "
                 "Discovery is the mass opened once. The three terms sum to J(∅) − J(prefix). "
                 "The JSON records both prefixes and their common-draw KG at every state before and after duplication.")
    rows = []
    for name, summary in data["matched_summary"].items():
        terms = [mean(s["variants"][name]["original"][block][term] for _, s in states)
                 for block in ("pair", "singles") for term in ("mean", "log_variance", "discovery")]
        rows.append([SHORT[name], summary["flips"], f"{summary['max_risk_change']:.5g}",
                     summary["pair_wins"], *[f"{v:.7g}" for v in terms]])
    table(lines, ["Arm", "Flips /15", "Max abs Δrisk", "Pair wins /15", "P mean", "P log-var",
                  "P discovery", "SS mean", "SS log-var", "SS discovery"], rows)
    lines.extend(["## One-factor allocation effects", "",
        "Each row averages seeds 100–104. F1 changes only paid ranking after report priority to p·ΔHV. "
        "F2 uses the patch’s opposite-payment singleton and, against a funded pair, its best unrestricted "
        "second singleton. It compares the two prefixes with 32 common draws every fourth optional decision. "
        "O1–O3 change only the frozen risk weights. All use the original event in this table.",
        "",
        "HV is physical for ED and Microgrid and a reference ratio elsewhere. Arch is synthetic feasible "
        "archive HVr. Positive HV and dual-island service count seeds out of five. G sums constraint splits. "
        "Pairs include mandatory pairs. Repeats count optional repeat calls, including both calls of a repeat "
        "pair. Seconds measure mean optimizer wall time. ΔU is paired Full minus NoCross. LOSO deletes one "
        "seed at a time. The outcome applies to Full."])
    heads = ["Cell", "Arm", "Mode", "U_cov", "HV or HVr", "Arch", "CVR", "Pos", "Dual", "G", "Pairs",
             "Unique", "Repeats", "Seconds", "ΔU", "Min LOSO", "Cell outcome"]
    def metric_rows(order, cells):
        for c in cells:
            for arm in order:
                y = cell(arm, c)
                for mode in ("Full", "NoCross"):
                    if mode not in y:
                        continue
                    z = y[mode]
                    g = y.get("contrast", {}) if mode == "Full" else {}
                    yield [LABEL[c], SHORT[arm], mode, z["u_cov"], z["hv_disp"], z["arch"], z["cvr"],
                           z["pos_hv"], z["dual"], z["splits_G"], z["pairs"], z["unique"], z["repeat_calls"],
                           f"{z['wall_sec']:.2f}", g.get("mean"), g.get("min_loso"),
                           verdict(y["pass"]) if mode == "Full" else None]
    table(lines, heads, metric_rows(PART2, KEY))
    hist = data["historical"]
    parts = hist["nonlin_components"]
    base, f1 = nonlin("Base"), nonlin("F1_PaidSlate")
    resolved = [SHORT[a] for a in OWN if nonlin(a)["archive_contrast"]["mean"] > 0 and delta(a, 2) > 0]
    lines.extend(["### Nonlin search and reporting", "",
        f"Archived Base Full spent 127.4 calls on optional repeats against 59.8 in NoCross. "
        f"Archive HVr was {hist['nonlin_arch'][0]} versus {hist['nonlin_arch'][1]}. "
        f"In normalized area the discovery deficit ({parts[0]:+.9f}) was offset by less feasible area "
        f"omitted from the report ({parts[1]:+.9f}) and a smaller failed-only penalty ({parts[2]:+.9f}). "
        f"The archived ΔU was {hist['contrasts']['Nonlin']['mean']}. "
        f"Locally, Full visited {base['Full']['unique']} sites versus {base['NoCross']['unique']} and "
        f"ΔU was {delta('Base', 2)}. F1 alone reversed the archive ordering despite "
        f"{f1['Full']['repeat_calls']} Full repeat calls. This implicates the choice of sites as well as "
        "the number of repeats.", "",
        ("Ownership alone produced both a higher Full archive and positive ΔU for " + ", ".join(resolved)+"."
         if resolved else "No ownership-only arm produced both a higher Full archive and positive ΔU."),
        f"{SHORT[best]} raised Nonlin archive HVr over NoCross by {nonlin(best)['archive_contrast']['mean']} "
        f"and utility by {delta(best, 2)}. Its minimum utility gain after deleting one seed was "
        f"{nonlin(best)['contrast']['min_loso']}. "
        "The decomposition below uses Full minus NoCross. Saved omission and saved charge enter with positive signs."])
    table(lines, ["Arm", "ΔArch HVr", "ΔDiscovery", "Saved omission", "Saved charge", "ΔU"],
          [[SHORT[a], nonlin(a)["archive_contrast"]["mean"], *nonlin(a)["decomposition"].values(), delta(a, 2)]
           for a in (*PART2, *PART3[1:])])
    lines.extend([f"F1 alone had the highest three-cell mean Full utility ({arms['F1_PaidSlate']['full_utility_key']}). "
        f"F2 alone cut Nonlin pairs to {nonlin('F2_PairVs2Singles')['Full']['pairs']} but reversed the utility "
        f"gain to {delta('F2_PairVs2Singles', 2)}. "
        f"On RZDT2, {SHORT[best]} found archive HVr {cell(best, 1)['Full']['arch']} yet reported only "
        f"{cell(best, 1)['Full']['hv_disp']}. The largest loss there occurred between discovery and reporting.",
        "", "## Six-cell comparison", "",
        f"Selection first favored positive paired ΔU on both HD cells, then maximum equal-cell Full U_cov "
        f"over Nonlin, Spectral and RZDT2. {SHORT[best]} averaged {arms[best]['full_utility_key']}. "
        "Adaptive combines F1 and F2 with R3.1 adaptive odds and the original rectangles. "
        f"Both combined arms add {SHORT[best]} to F1 and F2. Their only difference is the event model.", "",
        "Nonlin and Spectral require Arch ≥ 0.980 and 0.955 respectively, both with CVR ≤ 0.10. "
        "RZDT2 requires HVr ≥ 0.960 and dual ≥ 4. Null requires CVR ≤ 0.10. "
        "ED requires U ≥ 0.15 and five positive reports. Microgrid requires U > 0, CVR ≤ 0.25 and "
        "at least four positive reports. All comparisons use the unrounded means."])
    table(lines, heads, metric_rows(PART3, (*KEY, 4, 5, 0)))
    lines.append("The pooled gain averages the Nonlin, Spectral and Microgrid differences within each seed. "
                 "The minimum LOSO removes the same seed in all three cells. The split requirement counts "
                 "Full Gaussian HD histories with at least one constraint split.")
    table(lines, ["Arm", "Cells", "Pooled ΔU", "Min LOSO", "Positive /5", "ΔU > 0", "Clean controls",
                  "G histories /10", "G ≥ 1", "Joint local"],
          [[SHORT[a], f"{hits(a)}/6", aggregate(a)["mean"], aggregate(a)["min_loso"], aggregate(a)["positive"],
            verdict(arms[a]["global_checks"]["positive_contrast"]), verdict(arms[a]["global_checks"]["clean_controls"]),
            arms[a]["hd_split_histories"], verdict(arms[a]["global_checks"]["G_crossing"]),
            verdict(arms[a]["local_pass"])] for a in PART3])
    lines.append("The review also specified stronger targets for preservation, assessed separately.")
    table(lines, ["Arm", "Dual 5/5", "Nonlin Arch ≥ 0.985", "Spectral U ≥ 0.516544",
                  "Spectral CVR ≤ 0.00625", "ΔU ≥ 0.029859"],
          [[SHORT[a], *[verdict(v) for v in arms[a]["preservation"].values()]] for a in PART3])
    z = nonlin(winner)
    ed = panel(data, "CombinedOriginal", 5)
    grid = panel(data, winner, 0)
    bad_ed = ", ".join(f"{r['seed']} ({r['size']} designs)" for r in ed if not r["pos_hv"] and r["size"])
    bad_grid = ", ".join(f"{r['seed']} ({r['size']} designs, CVR {r['cvr']})" for r in grid if r["cvr"])
    g_splits = sum(cell(winner, c)["Full"]["splits_G"] for c in HD)
    lines.extend([
        f"With adaptive odds, adding ownership raised RZDT2 reported HVr from "
        f"{cell('Adaptive', 1)['Full']['hv_disp']} to {cell('CombinedAdaptive', 1)['Full']['hv_disp']} "
        "with both islands represented on all five seeds. It also reversed the Nonlin utility contrast "
        f"from {delta('Adaptive', 2)} to {delta('CombinedAdaptive', 2)}. "
        f"The combined Nonlin archive contrast was {z['archive_contrast']['mean']} HVr. "
        f"The Nonlin utility gain came mainly from reduced omission ({z['decomposition']['omission']:+.9f}), "
        f"and its minimum LOSO was {z['contrast']['min_loso']}. "
        f"The two HD families recorded {g_splits} constraint splits across {arms[winner]['hd_split_histories']}/10 histories.",
        "",
        f"With combined allocation held fixed, adaptive odds changed ED service from "
        f"{cell('CombinedOriginal', 5)['Full']['pos_hv']}/5 to {cell(winner, 5)['Full']['pos_hv']}/5. "
        f"The original event returned only infeasible designs on ED seeds {bad_ed}. "
        f"Under adaptive odds, the entire Microgrid CVR of {avg(grid, 'cvr')} came from seeds {bad_grid}.",
        ""])
    lines.append("Two comparisons isolate the marginal effect of ownership given F1, F2 and adaptive odds, "
                 "and the effect of adaptive odds given the combined allocation. Each entry is a paired change in utility.")
    table(lines, ["Cell", "Add ownership, Full", "Change event, Full", "Add ownership, NoCross", "Change event, NoCross"],
          [[LABEL[c], *[data["effects"]["CombinedAdaptive minus "+a].get(LABEL[c]+" "+mode, {}).get("u_cov", {}).get("mean")
                        for mode in ("Full", "NoCross") for a in ("Adaptive", "CombinedOriginal")]]
           for c in (*KEY, 4, 5, 0)])

    lines.extend(["## Reproduction and limitations", "",
        "The 355 local trajectories use the 042b1ef solver, route C, a fixed 0.75 threshold, five workers "
        "and one numerical thread per worker. All in-memory changes are in run_exp_b.py. "
        "Evaluation uses terminal reports only, with 1,000 common out-of-sample draws per reported "
        "engineering design. The synthetic HV divisor is the archived raw-to-displayed ratio. "
        "Operational archive HVr is undefined. All NoCross runs retained the original isolation logic. "
        f"The maximum observed NoCross propagation count was {check['max_control_cross']}.", ""])
    for arm in ("Base", "Adaptive"):
        rows = [r for r in data["references"] if r["arm"] == arm]
        bad = [r for r in rows if not r["passed"]]
        lines.append(f"{arm} reproduced {len(rows)-len(bad)}/{len(rows)} available reference histories within "
                     f"1e-8. Maximum absolute metric difference was {max(max(r['errors'].values()) for r in rows)}.")
    failures = [r for r in data["references"] if not r["passed"]]
    if failures:
        table(lines, ["Arm", "Cell", "Mode", "Seed", "Reference U", "Local U", "Max absolute error"],
              [[r["arm"], LABEL[r["cell"]], r["mode"], r["seed"], r["reference"]["u_cov"],
                panel(data, r["arm"], r["cell"], r["mode"])[SEEDS.index(r["seed"])]["u_cov"],
                max(r["errors"].values())] for r in failures])
    if data["bare_checks"]:
        count = sum(row["match"] for row in data["bare_checks"])
        lines.append(f"The unmodified R3 runner and its own terminal evaluator reproduced {count}/{len(data['bare_checks'])} "
                     "discrepant local Base runs within tolerance on all metrics. "
                     "Local contrasts pair only locally replayed histories. "
                     f"The historical Base three-cell gain was {hist['pooled']['mean']} "
                     f"with minimum LOSO {hist['pooled']['min_loso']}.")
        for x in data["bare_checks"]:
            if x["match"]:
                continue
            row = panel(data, "Base", x["cell"], x["mode"])[SEEDS.index(x["seed"])]
            lines.append(f"{row['problem']} {x['mode']} seed {x['seed']} had identical raw HV, U, "
                         f"CVR, pairs and unique sites. The regenerated reference HV was {x['hv_raw']/x['hv_disp']} "
                         f"against {data['hv_divisors'][row['problem']]} in the archived scale. This explains "
                         f"the {x['max_error_vs_local']} difference in local HVr. The larger differences "
                         "against historical trajectories remain unresolved.")
    lines.extend(["", "The specified upper clip matches discovery. "
        f"{check['negative_slates']} ownership slates contained negative predictions, "
        f"{check['over_one']} had union above one by more than 1e-12 and the maximum was {check['max_union']}. "
        "The unit-square bound assumes nonnegative coordinates. Identical copies preserve total union. "
        "A tie with distinct predictions can redistribute ownership. The local scaling argument supplies "
        "neither a global derivative for the optimized antichain nor the original full-rectangle risk bound.", "",
        "These five development seeds support paired policy comparisons. Changed actions also change later "
        "forecasts and archives. The selected variant was assessed on the same seeds. This local screen "
        "does not establish a partition effect or replace an independent unsplit replay."])
    return "\n".join(lines)+"\n"


def finish(data):
    summarize(data)
    failures = [r for r in data["runs"] if max(r.get("reference_errors", {}).values(), default=0.) > 1e-8]
    if "bare_checks" not in data:
        with ProcessPoolExecutor(max_workers=5) as pool:
            data["bare_checks"] = list(pool.map(bare_check, failures))
    for x in data["bare_checks"]:
        row = panel(data, "Base", x["cell"], x["mode"])[SEEDS.index(x["seed"])]
        x["local_differences"] = {k: x[k]-row[k] for k in ("u_cov", "hv_raw", "hv_disp", "cvr", "pairs", "unique")}
        x["reference_hv"] = x["hv_raw"]/x["hv_disp"] if x["hv_disp"] else None
    save(data)
    (HERE/"exp_b_report.md").write_text(report_text(data), encoding="utf8")


if __name__ == "__main__":
    import subprocess
    subprocess.run(["git", "diff", "--exit-code", "042b1ef", "--", "s_hetmoo_2026/s_hetmoo_scap"],
                   cwd=ROOT, check=True)
    results = {"runs": []}
    experiment(results)
    finish(results)
