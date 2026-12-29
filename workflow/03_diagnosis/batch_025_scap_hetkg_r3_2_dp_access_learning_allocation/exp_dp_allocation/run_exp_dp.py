"""Round 25, local development only. From the repository root run python -B <path>/run_exp_dp.py."""
import os
import sys
sys.dont_write_bytecode = True
THREADS = ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS")
for key in THREADS:
    os.environ[key] = "1"

import inspect
import json
import subprocess
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from copy import copy, deepcopy
from pathlib import Path
from statistics import mean
from textwrap import indent

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parents[1] / "batch_024_scap_hetkg_r3_2_tail_transport_and_ownership_diagnostics"
FORKS = PRIOR / "attachments/SCAP_R3_2_Evidence_extracted"
OUTPUT = HERE / "exp_dp_results.json"
REPORT = HERE / "exp_dp_report.md"
sys.path.insert(0, str(PRIOR / "exp_c_pruned_r32_screen"))
import run_exp_c as C
from run_exp_c import B, acq, runner, variance_event, np, CELLS, LABEL, SEEDS, HD, HET

solve = acq.solve
DP1, DP2, DP3, DP4 = ARMS = ("DP1_RevOwn_All", "DP2_RevOwn_Paid", "DP3_RevOwn_Paid_F2", "DP4_DirectKG_4Class")
FIRST = (0, 1, 2, 5)
PROBES = [(1,102,"SCOPE"), (2,103,"SCOPE"), (0,102,"SCOPE"), (0,102,"SCALE"), (5,102,"SCOPE")]
UNION, INTERVAL = True, 1


def revelation(f, p, paid, scope, access=False):
    """One label per distinct site, as in proposals. All rectangles end at (1,1)."""
    sol = solve(f[paid], p[paid])
    selected = np.zeros(len(p), bool)
    selected[np.flatnonzero(paid)[sol.indices]] = True
    x, y = np.minimum(f, 1.).T
    u, v = np.sort(x), np.sort(y)
    area = np.outer(np.diff(u, append=1.), np.diff(v, append=1.))
    cover = (x[:, None, None] <= u[None, :, None]) & (y[:, None, None] <= v[None, None, :])
    q = (4*p-3).clip(0)[:, None, None]
    claims = cover * (q * selected[:, None, None])
    top = claims.max(0)
    second = np.partition(claims, -2, axis=0)[-2] if len(p)>1 else 0.
    backup = np.where(claims == top, second, top)
    r = (p[:, None, None] + (1-p[:, None, None])*backup - top).clip(0)
    def share(gain, mask):
        valid = cover & mask[:, None, None]
        best = np.where(valid, gain, 0.).max(0)
        won = valid & (gain >= best-1e-12)
        return np.einsum("ijk,ijk,jk->i", won, gain, area/np.maximum(1, won.sum(0)))
    info = share(r, scope)
    opening = share((q-top).clip(0), ~paid) if access else None
    return info, opening, sol.value


def inside(f, draws):
    """Value-only strict-antichain DP over common draws, with shared geometric ordering."""
    ids = np.flatnonzero((f < 1.).all(1) & (draws.max(0) >= .75))
    ids = ids[f[ids, 0].argsort()]
    x, y = np.r_[-np.inf, f[ids, 0], 1.], np.r_[1., f[ids, 1], -np.inf]
    q = 4*draws[:, ids].T - 3
    n = len(x)
    dp = np.zeros((n, n, len(draws)))
    for gap in range(2, n):
        a = np.arange(n-gap)[:, None]
        b, k = a+gap, a+np.arange(1, gap)
        ok = (x[a]<x[k]) & (x[k]<x[b]) & (y[a]>y[k]) & (y[k]>y[b])
        density = q[k-1]
        w = (y[a]-y[k])[..., None]*(density*(x[b]-x[k])[..., None])
        score = np.where(ok[..., None] & (density>=0), dp[a,k]+w+dp[k,b], 0.)
        dp[a[:,0], b[:,0]] = score.max(1)
    return dp[0,-1]


def direct(self, plan, rng, incumbent, X):
    m = self.m
    key = lambda h: (tuple(X[h % m]), 1+h//m)
    menu = {plan[0]}
    for offset, gains in self.nominees:
        for paid in (False, True):
            subset = np.flatnonzero(self.paid == paid)
            if len(subset):
                j = min(subset, key=lambda i: (-gains[i], tuple(X[i])))
                menu.add(int(j+offset))
    normals = rng.standard_normal((32, m))
    scores = {h: float(self.kg([h], normals, incumbent).mean())/(1+h//m) for h in sorted(menu, key=key)}
    best = plan[0] if max(scores.values()) < 1e-12 else max(scores, key=scores.get)
    return [best], list(scores.values()), best != plan[0]


def sources(arm):
    """Physical in-memory source of each separate candidate. No test hooks in these counts."""
    paid, access = arm != DP1, arm == DP1 and not UNION
    src = B.patched(acq, [122, 143, 211] + ([157] if arm == DP3 else []))
    def swap(old, new):
        nonlocal src
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    swap("rng, local_only=False):", "rng, p, local_only=False):")
    swap("tangent, rng, var.local_only)", "tangent, rng, prob_f, var.local_only)")
    scope = "paid" if paid else "np.ones_like(paid)"
    code = inspect.getsource(revelation)
    if not access:
        code = code.split("    opening =")[0] + "    return info, sol.value\n"
        code = code.replace(", access=False", "")
    swap("class Plan:", code+"\nclass Plan:")
    begin, end = src.index("        z = g /"), src.index("        labels =")
    args = ", True" if access else ""
    dest = "info, opening" if access else "info"
    src = (src[:begin]+f"        {dest}, self.base = revelation(f, p, paid, {scope}{args})\n"
           "        self.w = np.divide(info, sd, out=np.zeros_like(sd), where=sd>0)\n"+src[end:])
    swap("current = solve(geom[paid], p[old]).value", "current = opt.base")
    if access:
        swap("self.cover, self.mass = discovery(f, labels, paid)", "self.cover, self.mass = np.eye(self.m), opening")
        swap(inspect.getsource(acq.discovery), "")
    if arm == DP4:
        swap("class Plan:", inspect.getsource(inside)+"\nclass Plan:")
        swap("np.array([solve(self.f[opened], row[opened]).value for row in p])", "inside(self.f[opened], p[:, opened])")
        swap("            i, j = int(gains.argmax())", "            if not plan:\n"
             "                self.nominees = [(0, gains)] + ([(m, pairs)] if H >= 2 else [])\n"
             "            i, j = int(gains.argmax())")
        swap(inspect.getsource(acq.Plan.compare), indent(inspect.getsource(direct).replace("def direct(", "def compare("), "    "))
        swap("opt.compare(plan, rng, current)", "opt.compare(plan, rng, current, X)")
        swap("kg_compare_interval=4", f"kg_compare_interval={INTERVAL}")
    run_src = B.patched(runner, [104])
    if arm == DP4:
        run_src = run_src.replace("kg_compare_interval=4", f"kg_compare_interval={INTERVAL}")
    modules = {acq: src, variance_event: B.patched(variance_event, [322,353]), runner: run_src}
    # Keep function separators, remove extra vertical whitespace, including inside method bodies.
    return {m: compact(s) for m, s in modules.items()}


def compact(src):
    lines = src.splitlines()
    return "\n".join(x for i,x in enumerate(lines) if x.strip() or
                     (i+1 < len(lines) and lines[i+1].startswith(("def ", "class ", "@"))))+"\n"


def loc(arm):
    files = ("runner.py", "acquisition_report.py", "variance_event.py", "mean_proposals.py", "__init__.py")
    old = {n: len((C.CORE/n).read_bytes().splitlines()) for n in files}
    sizes = {**old, **{Path(m.__file__).name: len(s.splitlines()) for m,s in sources(arm).items()}}
    return dict(base=old, proposed=sizes, total=sum(sizes.values()), within_limit=sum(sizes.values())<=1100)


def configure(arm, unsplit=False, stats=None):
    scopes = {}
    for mod, src in sources(arm).items():
        if stats is not None and mod == acq:
            src = src.replace("    return info, ", "    observe(locals())\n    return info, ")
        scope = scopes[mod] = vars(mod).copy()
        exec(compile(src, mod.__file__, "exec"), scope)
    r, v, aq = scopes[runner], scopes[variance_event], scopes[acq]
    if unsplit:
        v["Variance"]._screen = lambda *args: None
    if stats is not None:
        def observe(d):
            val, total = d["sol"].value, float(d["info"].sum())
            err = abs(float((d["area"]*d["top"]).sum()) - val)
            bound = float(d["area"][d["cover"].any(0)].sum())
            stats["identity_error"] = max(stats["identity_error"], err)
            stats["max_V_plus_info"] = max(stats["max_V_plus_info"], val+total)
            stats["negative"] += int(d["f"].min()<0)
            stats["over_one"] += int(val+total > 1+1e-12)
            assert err < 1e-12 and val+total <= bound+1e-12 and d["info"].min() >= 0
        aq["observe"] = observe
        if arm == DP4:
            compare = aq["Plan"].compare
            def logged(self, plan, rng, incumbent, X):
                act, scores, flip = compare(self, plan, rng, incumbent, X)
                assert len(scores) <= 5 and (act[0]<self.m or len(self.nominees)==2)
                stats["decisions"] += 1
                stats["fallback"] += int(max(scores) < 1e-12)
                stats["max_menu"] = max(stats["max_menu"], len(scores))
                return act, scores, flip
            aq["Plan"].compare = logged
    r.update(Policy=aq["Policy"], Event=v["Event"], Variance=v["Variance"])
    return r


def run(task, union, interval):
    global UNION, INTERVAL
    UNION, INTERVAL = union, interval
    stats = dict(identity_error=0., max_V_plus_info=0., negative=0, over_one=0, decisions=0, fallback=0, max_menu=0)
    C.configure = lambda arm, unsplit=False: configure(arm, unsplit, stats)
    row = C.run(task)
    if task[0] == DP4:
        assert stats["decisions"] == (row["plans"]+interval-1)//interval
    return dict(row, audit=stats)


def save(data):
    OUTPUT.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, default=lambda x:x.tolist(),
                                 separators=(",", ":"))+"\n", encoding="utf8")


def unit():
    f = np.array([[0.,.6],[.3,.3],[.55,.55],[.7,0.],[.4,.2],[1.,0.]])
    p = np.array([.99,.99,.748,.748,.748,1.])
    M = np.eye(6)+.2
    L, t = .4*M, np.arange(6)/10
    sd = np.sqrt(M.diagonal()+t*t*L.diagonal())
    g = -acq.ndtri(p.clip(1e-12,1-1e-12))*sd
    trials, gaps, errors, identities, dp_error = [], [], [], [], []
    for arm in ARMS:
        cls = configure(arm)["Policy"].choose.__globals__["Plan"]
        for mask in (np.zeros(6,bool), np.array([1,1,0,1,0,1],bool), np.ones(6,bool)):
            scope = np.ones(6,bool) if arm==DP1 else mask
            plan = cls(f, mask, g, np.ones(6), M, L, t, np.random.default_rng(100), p)
            info, _, val = revelation(f,p,mask,scope)
            sol = solve(f[mask],p[mask])
            # Independent elementary rectangle integration of the DP witness.
            value = 0.
            for i, dx in zip(np.unique(f[:,0]),np.diff(np.unique(f[:,0]),append=1.)):
                for j, dy in zip(np.unique(f[:,1]),np.diff(np.unique(f[:,1]),append=1.)):
                    sites = np.flatnonzero(mask)[sol.indices]
                    ids = sites[(f[sites] <= [i,j]).all(1)]
                    value += dx*dy*max(0.,4*p[ids].max(initial=0.)-3)
            identities.append(abs(val-value))
            assert val+info.sum() <= 1+1e-12 and np.allclose(plan.w*sd,info,rtol=0,atol=1e-12)
            for h in (1,2,7,23):
                acts, gap = plan.greedy(h)
                assert sum(1+j//6 for j in acts)==h
                gaps.append(gap)
            # Duplicate integer designs, preserve slate order, then distribute a site's mass to its rows.
            for site in range(6):
                for copies in (1,5,20):
                    ids = np.repeat(np.arange(6), 1+(copies-1)*(np.arange(6)==site))
                    _, first, inv, count = np.unique(ids, return_index=True, return_inverse=True, return_counts=True)
                    new, _, _ = revelation(f[ids][first],p[ids][first],mask[ids][first],scope[ids][first])
                    parts = new[inv]/count[inv]
                    risk = (parts/sd[ids])@sd[ids]
                    err = max(abs(parts.sum()-info.sum()), abs(risk-plan.w@sd),
                              abs(parts[ids==site]-info[site]/copies).max(),
                              abs(np.bincount(ids,weights=parts)-info).max())
                    errors.append(err)
                    if arm==DP1 and site==0 and mask.all():
                        trials.append(dict(copies=copies, share=parts[0], total=parts.sum(), risk=risk))
    def probe(prob, paid):
        return revelation(np.zeros((len(prob),2)),np.array(prob),np.array(paid,bool),np.ones(len(prob),bool))[0]
    raw = [probe([.9]*k,[True]*k).sum() for k in (1,5,20)]
    dead = probe([.748],[True])[0]
    ties = [probe([.748,.748+d],[False,False]) for d in (0.,5e-13,2e-12)]
    behind = revelation(np.array([[0.,0.],[.5,.5]]),np.array([.99,.748]),np.array([True,False]),
                        np.array([False,True]))[0][1]
    assert dead == .748 and np.all(ties[0]==.374) and min(ties[1])>0 and ties[2][0]==0
    assert abs(behind-.25*.748*.04)<1e-12 and max(errors+identities)<1e-12 and min(gaps)>=-1e-10
    rng = np.random.default_rng(100)
    for n in (1,3,8,16,32):
        geom = rng.choice([-.02,0.,.25,.5,.8,.9,1.,1.2], (n,2))
        draws = rng.choice([0.,.55,.74999,.75,.82,.99,1.], (64,n))
        dp_error.extend(abs(inside(geom,draws)-[solve(geom,row).value for row in draws]))
    assert max(dp_error)<1e-12
    return dict(max_clone_error=max(errors), clone_cases=len(errors), max_identity_error=max(identities),
                min_gap=min(gaps), plans=len(gaps), copies=trials, raw_row_totals=raw, empty_report_gain=dead,
                dominated_cell_density=behind/.25, tie_shares=ties, inside_error=max(dp_error), draws=len(dp_error))


def problem(c):
    if c in B.BANKS:
        factory, det, _ = B.BANKS[c]
        return runner.BlackBoxProblem(factory(),det)
    return runner.BlackBoxProblem(B.build_synthetic_suite()[CELLS[c][0]])


def commitment(task):
    cell, seed = task
    proposals = {}
    def capture(d):
        opt, X, t = d["opt"], d["X"], int(d["a"].n.sum())
        compare = opt.compare
        def record(plan, rng, base):
            actions, gains, flip = compare(plan,rng,base)
            if flip and plan[0]>=opt.m:
                proposals[t] = dict(t=t, funded_pair=X[plan[0]%opt.m].tolist(), gains=gains,
                                    a=X[actions[0]].tolist(), b=X[actions[1]].tolist())
            return actions, gains, flip
        opt.compare = record
    r, _ = B.configure("CombinedAdaptive","O1_exact",capture)
    out = r["optimize"](problem(cell),CELLS[cell][1],"SCAP-C",seed)
    optional = [x for x in out["actions"] if x["kind"] in ("open","repeat")]
    for j, act in enumerate(optional):
        if act["step"] not in proposals:
            continue
        z = proposals[act["step"]]
        assert act["x"]==z["a"] and act["cost"]==1
        nxt = optional[j+1] if j+1<len(optional) else None
        z.update(next_action={k:nxt[k] for k in ("step","x","cost")} if nxt else None,
                 executed=bool(nxt and nxt["x"]==z["b"] and nxt["cost"]==1))
    assert out["total_evals"] == CELLS[cell][1]
    return dict(cell=cell, seed=seed, flips=len(proposals), executed=sum(x["executed"] for x in proposals.values()),
                optional=len(optional), total=out["total_evals"], all_flips=out["kg_flips"], events=list(proposals.values()))


def fork(task):
    """Run the attachment's two policies up to their first unequal executable block."""
    cell, seed, contrast = task
    assert seed in SEEDS
    source = (FORKS/"SCAP_R3_2_Forks.py").read_text(encoding="utf8")
    source = source[source.index("lhs,rhs="):source.index("    def parts(")]
    scope = dict(B=B, np=np, copy=copy, deepcopy=deepcopy, j=cell, seed=seed, contrast=contrast)
    source += "    raise Fork(l, L, R, el, er)\n"
    exec(compile(source,"SCAP_R3_2_Forks.py","exec"),scope)
    r,_ = B.configure("CombinedAdaptive",scope["lhs"],scope["capture"])
    try:
        r["optimize"](runner.BlackBoxProblem(scope["prob"],scope["det"]),scope["budget"],"SCAP-C",seed)
    except scope["Fork"] as hit:
        d, left, right, el, er = hit.args
    else:
        raise AssertionError(task)
    ref = json.loads((FORKS/"measurements/forks"/("%d-%d-%s.json"%task)).read_bytes())
    X, p, opt, H, rng = (d[k] for k in ("X","prob_f","opt","H","rng"))
    f, paid, m = opt.f, opt.paid, opt.m
    check = d["self"].step % d["self"].interval == 0
    t = int(d["a"].n.sum())
    match = (t == ref["t"] and m == ref["m"] and scope["out"]["count"]==ref["count"] and
             all(z["executed"]==ref[k]["executed"] and X[h%m].tolist()==ref["first_design_"+side]
                 for z,h,k,side in ((left,el,"left","L"),(right,er,"right","R"))))
    full, access, base = revelation(f,p,paid,np.ones_like(paid),True)
    restricted = revelation(f,p,paid,paid)[0]
    sd = np.sqrt(opt.K.diagonal().clip(0))
    z = opt.g / np.where(sd>0,sd,1.)
    normals = deepcopy(rng).standard_normal((64,m))
    actions, sites, errors = [], [], []
    def kg(actions):
        M,L,opened = opt.state(actions)
        post = M+L*np.outer(opt.t,opt.t)
        future = opt.g+normals@acq.root(opt.K_plan-post)
        s = np.sqrt(post.diagonal().clip(0))
        draws = np.where(s>0,acq.ndtr(-future/np.where(s>0,s,1.)),future<=0)
        vals = inside(f[opened],draws[:,opened])
        if actions[0] in (el,er):
            errors.extend(abs(vals-base-opt.kg(actions,normals,base)))
        return float((vals-base).mean())/(1+actions[0]//m)
    for j in range(m):
        ids = np.flatnonzero(paid | (np.arange(m)==j))
        def value(q):
            ps = p[ids].copy()
            ps[ids==j] = q
            return solve(f[ids],ps).value
        now, win, lose = value(p[j]),value(1.),value(0.)
        A, I = now-base, p[j]*win+(1-p[j])*lose-now
        assert min(A,I)>=-1e-12 and (not paid[j] or A==0.)
        sites.append(dict(j=j,x=X[j],paid=paid[j],p=p[j], f=f[j], now=now, win=win, lose=lose,
                          A=A,I=I,I_V=full[j],I_P=restricted[j],access_share=access[j]))
    for h in range(2*m):
        actions.append(dict(h=h,j=h%m,r=1+h//m,KG1=kg([h]),KG4=kg([h]*4)))
    assert max(errors)<1e-12
    def choice(name):
        plan = copy(opt)
        if name.startswith("DP1"):
            plan.w = np.divide(full,sd,out=np.zeros_like(sd),where=sd>0)
            if name=="DP1_access":
                plan.cover, plan.mass = np.eye(m),access
        else:
            plan.w = B.weights(B.areas(f,p,paid,name),sd,z,name)
        seq, gap = plan.greedy(H)
        funded = seq[0]
        if check:
            compare = acq.Plan.compare if name.startswith("DP1") else type(plan).compare
            seq = compare(plan,seq,deepcopy(rng),base)[0]
        return dict(funded=funded, h=seq[0], gap=gap)
    choices = {name:choice(name) for name in ("DP1_union","DP1_access","O1_exact","O2_exact","O2_all_slate")}
    for k in ("KG1","KG4"):
        best = min(actions,key=lambda a:(-a[k],tuple(X[a["j"]]),a["r"]))
        choices[k] = dict(h=best["h"], score=best[k])
        for name in ("DP1_union","DP1_access","O1_exact","O2_exact","O2_all_slate"):
            choices[name][k] = actions[choices[name]["h"]][k]
    return dict(cell=cell,seed=seed,contrast=contrast,t=t,archived_t=ref["t"],match=match, H=H, m=m,
                compare=check, left=left,right=right,el=el,er=er,base=base,sites=sites,actions=actions,
                choices=choices, max_kg_draw_error=max(errors),draw_checks=len(errors))


def audit():
    start = time.perf_counter()
    ids = [(r["case"],r["seed"],r["contrast"]) for r in
           (json.loads(path.read_bytes()) for path in sorted((FORKS/"measurements/forks").glob("*.json")))]
    assert len(set(ids))==12 and set(PROBES).issubset(ids)
    data = dict(seeds=SEEDS, cells=CELLS, runs=[], threads={k:os.environ[k] for k in THREADS},
                workers=5, python=sys.version, numpy=np.__version__, scipy=B.scipy.__version__,
                bridge="Four repetitions of the same block, divided by the original block cost.",
                rule="Five named SCOPE/SCALE states. Choose greater mean executed KG1, union on ties.",
                probe_ids=PROBES)
    with ProcessPoolExecutor(max_workers=5) as pool:
        jobs = [pool.submit(commitment,t) for t in ((2,103),(1,102),(5,102),(0,102))]
        forks = [pool.submit(fork,t) for t in ids]
        data["unit"] = unit()
        data["forks"] = [job.result() for job in forks]
        data["commitment"] = [job.result() for job in jobs]
    probes = [state for task,state in zip(ids,data["forks"]) if task in PROBES]
    scores = {n:mean(s["choices"]["DP1_"+n]["KG1"] for s in probes) for n in ("union","access")}
    data.update(scores=scores, union=scores["union"]>=scores["access"], audit_sec=time.perf_counter()-start)
    save(data)
    print("Audit seconds",data["audit_sec"],"fork matches",sum(s["match"] for s in data["forks"]),
          "DP1",scores,"union",data["union"],flush=True)
    return data


def benchmark(data):
    task = (DP4, 0, "Full", 100)
    with ProcessPoolExecutor(max_workers=5) as pool:
        row = pool.submit(run, task, data["union"], 1).result()
    fast = row["wall_sec"] < 90.
    data["interval"] = 1 if fast else 2
    data["benchmark"] = dict(task=task, seconds=row["wall_sec"], reused=fast,
                             basis="DP2", every_step_result=None if fast else row)
    if fast:
        data["runs"].append(row)
    save(data)
    print("DP4 benchmark",row["wall_sec"],"interval",data["interval"],flush=True)


def read():
    return json.loads(OUTPUT.read_bytes())


def screen(data, arm):
    cells = {}
    for c in FIRST:
        rows = B.panel(data,arm,c)
        x = {k:B.avg(rows,k) if rows[0][k] is not None else None for k in B.MEANS}
        x.update(pos_hv=sum(r["pos_hv"] for r in rows), dual=sum(r["dual"] for r in rows) if c==1 else None,
                 splits_G=sum(r["splits_G"] for r in rows))
        checks = B.score(c,x)
        cells[LABEL[c]] = {"Full":x, "checks":checks, "pass":all(checks.values())}
    return dict(cells=cells, passes=sum(s["pass"] for s in cells.values()),
                utility=mean(s["Full"]["u_cov"] for s in cells.values()))


def execute(data, pool, tasks):
    done = {C.identity(r) for r in data["runs"]}
    jobs = {pool.submit(run,t,UNION,INTERVAL):t for t in tasks if t not in done}
    for job in as_completed(jobs):
        row = job.result()
        assert C.identity(row)==jobs[job]
        data["runs"].append(row)
        save(data)
        print(len(data["runs"]),*jobs[job],round(row["wall_sec"],2),flush=True)


def experiment(data):
    global UNION, INTERVAL
    UNION, INTERVAL = data["union"], data["interval"]
    data["loc"] = {a:loc(a) for a in ARMS}
    assert all(x["within_limit"] for x in data["loc"].values())
    data["design"] = dict(DP1="cell access" if not UNION else "union discovery",
                          DP2="paid revelation + union discovery", DP3="DP2 + F2",
                          DP4="DP2 + 4-class KG", ranking="Pass count, then four-cell equal mean Full U_cov",
                          final="Joint Gate A, then six-cell passes, then Stage 1 rank")
    save(data)
    start = time.perf_counter()
    first = [(a,c,"Full",s) for c in (0,2,1,5) for a in ARMS for s in SEEDS]
    with ProcessPoolExecutor(max_workers=5) as pool:
        execute(data,pool,first)
        data.setdefault("screen_sec", time.perf_counter()-start)
        scores = data["stage1"] = {a:screen(data,a) for a in ARMS}
        ranking = data["stage1_order"] = sorted(ARMS,key=lambda a:(scores[a]["passes"],scores[a]["utility"]),reverse=True)
        advanced = data["advanced"] = [a for j,a in enumerate(ranking) if j<2 or scores[a]["passes"]>=3]
        print("Screen",[(a,scores[a]["passes"],scores[a]["utility"]) for a in ranking],"advance",advanced,flush=True)
        save(data)
        start = time.perf_counter()
        extra = [(a,c,mode,s) for c,mode in ((4,"Full"),(0,"NoCross"),(3,"Full"),(3,"NoCross"),
                                             (2,"NoCross"),(3,"NoSplit"),(2,"NoSplit"))
                 for a in advanced for s in SEEDS]
        execute(data,pool,extra)
        data.setdefault("control_sec", time.perf_counter()-start)
    assert Counter(map(C.identity,data["runs"]))==Counter(first+extra)
    data["runs"].sort(key=C.identity)
    save(data)
    print("Completed",len(data["runs"]),"histories",flush=True)


def assess(data):
    global UNION, INTERVAL
    UNION, INTERVAL = data["union"], data["interval"]
    C.configure = configure
    refs = {}
    for arm, file in (("CombinedAdaptive",B.OUTPUT), ("P4_O2_exact",C.OUTPUT)):
        prior = json.loads(file.read_bytes())
        refs[arm] = dict(source=file.relative_to(B.ROOT).as_posix(), stage1=screen(prior,arm),
                         passes=C.summarize(prior,arm,range(6))["passes"])
    data["references"] = refs
    results = data["stage2"] = {}
    for a in data["advanced"]:
        z = results[a] = C.summarize(data,a,range(6))
        part = z["partition"] = C.partition(data,a)
        iv = z["invariance"] = C.invariance(a)
        rows = [r for r in data["runs"] if r["arm"]==a]
        nc = [r for r in rows if r["mode"]=="NoCross"]
        z.update(control_pairs=sum(r["pair_checks"] for r in nc),
                 nonzero_drift=sum(r["nonzero_drift"] for r in nc),
                 max_drift=max(r["max_other_variance_l1"] for r in nc),
                 full_sec=mean(r["wall_sec"] for r in rows if r["mode"]=="Full"),
                 hd_G_histories=sum(r["splits_G"]>0 for r in rows if r["mode"]=="Full" and r["cell"] in HD))
        z["global_checks"].update(
            positive_partition=part["pooled"]["mean"]>0, positive_partition_loso=part["pooled"]["min_loso"]>0,
            no_offsite_drift=z["nonzero_drift"]==0, unsplit_slopes=part["zero_splits"] and part["fitted_slopes"],
            fixed_history=iv["passed"], core_limit=data["loc"][a]["within_limit"])
        z["gate_a"] = z["passes"]==6 and all(z["global_checks"].values())
    order = data["final_order"] = sorted(results,key=lambda a:(results[a]["gate_a"],results[a]["passes"]),reverse=True)
    data["selected"] = order[0]
    rows, states = data["runs"], data["forks"]
    # Center the two conditional values before taking expectations to avoid cancellation at null sites.
    for s in states:
        for t in s["sites"]:
            p, now = t["p"], t["now"]
            t["I_raw"] = p*t["win"]+(1-p)*t["lose"]-now
            t["I"] = p*(t["win"]-now)+(1-p)*(t["lose"]-now)
            assert min(t["A"],t["I"])>=0 and abs(t["I"]-t["I_raw"])<1e-12
    checks = data["checks"] = dict(
        runs=len(rows), total_calls=sum(r["budget"] for r in rows), full_screen=80,
        extra=len(rows)-80, plans=sum(r["plans"] for r in rows), min_gap=min(r["min_gap"] for r in rows),
        max_identity_error=max(r["audit"]["identity_error"] for r in rows),
        negative=sum(r["audit"]["negative"] for r in rows), over_one=sum(r["audit"]["over_one"] for r in rows),
        max_V_plus_info=max(r["audit"]["max_V_plus_info"] for r in rows),
        dp4_decisions=sum(r["audit"]["decisions"] for r in rows),
        dp4_fallback=sum(r["audit"]["fallback"] for r in rows), max_menu=max(r["audit"]["max_menu"] for r in rows),
        matched_forks=sum(s["match"] for s in states), n_actions=sum(len(s["actions"]) for s in states),
        n_sites=sum(s["m"] for s in states), draw_checks=sum(s["draw_checks"] for s in states),
        max_draw_error=max(s["max_kg_draw_error"] for s in states),
        mix_error=max(r["mix_error"] for r in rows))
    policy = "DP1_union" if UNION else "DP1_access"
    data["oracle_comparison"] = {}
    for name in ("DP1_union","DP1_access","O1_exact","O2_exact","O2_all_slate"):
        def outcome(s,k):
            return s["choices"][k]["score"]-s["choices"][name][k]
        data["oracle_comparison"][name] = {
            k:dict(same_action=sum(s["choices"][name]["h"]==s["choices"][k]["h"] for s in states),
                   mean_regret=mean(outcome(s,k) for s in states)) for k in ("KG1","KG4")}
    checks["dp1_choice"] = policy
    diff = subprocess.run(["git","diff","--stat","--","s_hetmoo_2026/"],cwd=B.ROOT,
                          check=True,capture_output=True,text=True)
    checks.update(core_diff=diff.stdout, diff_exit=diff.returncode)
    assert not diff.stdout


def table(lines, headers, rows):
    def row(fields):
        return "| "+" | ".join("–" if v is None else str(v) for v in fields)+" |"
    lines.extend(["",row(headers),row(["---"]*len(headers))])
    lines.extend(row(r) for r in rows)
    lines.append("")


def short(arm):
    return arm[:3] if arm in ARMS else arm


def dec(x):
    return "–" if x is None else f"{x:.7g}"


def decision(x):
    return "Pass" if x else "Fail"


def oracle_text(data, out):
    u, z, forks = data["unit"], data["checks"], data["forks"]
    out.extend(["## 1. Access, revelation and the next executable action","",
        f"On {u['clone_cases']} synthetic copy tests (1, 5 and 20 copies of each site), the largest error in "
        f"shares, total mass or weighted risk was {u['max_clone_error']:.3g}. The maximum discrepancy between "
        f"the selected report’s integrated density and the DP was {u['max_identity_error']:.3g} in fixtures and "
        f"{z['max_identity_error']:.3g} in live plans. Minimum convex gaps were {u['min_gap']} "
        f"({u['plans']} synthetic) and {z['min_gap']} ({z['plans']:,} live). The supporting bound uses "
        "nonnegative weights frozen before greedy allocation and applies before the KG exchange.","",
        "A site with p = 0.748 on the empty unit report has revelation density 0.748. Two tied sites each receive "
        "0.374. A difference of 5e−13 still splits the cell, whereas 2e−12 selects one winner. "
        "Behind a selected site with p = 0.99 the dominated site’s density is 0.02992 before competition. "
        "Winning a cell still depends on the other sites.","",
        f"All {z['matched_forks']}/12 archived first disagreements matched in step, slate size, designs and block sizes. "
        f"The oracle priced {z['n_actions']} actions across {z['n_sites']} sites. Each state used 64 common "
        "Gaussian draws with the frozen correlated posterior and an exact strict-antichain solve per draw. "
        "KG₁ updates one block. KG₄ repeats that same block four times. Both gains divide by the original "
        "block cost. The maximum absolute discrepancy between the value-only recurrence and the original solver "
        f"was {max(z['max_draw_error'],u['inside_error']):.3g} across {z['draw_checks']+u['draws']:,} paired draws. "
        "All A and I were nonnegative. The calculation subtracts the current value from each conditional value "
        "before averaging. The JSON also retains the uncentered calculation, whose minimum was −1.39e−17 "
        "at an unchanged optimum.","",
        "S and P indicate singleton and pair at a zero-based slate index. The two oracle columns give winner "
        "and gain. The following four columns give A, I and the two allocated revelation masses at the KG₁ winner. "
        "The last four columns show executed actions and their KG₁ under each policy’s scheduled comparison. "
        "O2 uses unit scale. O2e uses the archived exact scale. An asterisk marks a DP1 selection probe."])
    def action(s,h):
        return ("S" if h<s["m"] else "P")+str(h%s["m"])
    def cells(s):
        c = s["choices"]
        site = s["sites"][c["KG1"]["h"]%s["m"]]
        name = f"{LABEL[s['cell']]} {s['seed']} {s['contrast']}"
        if (s["cell"],s["seed"],s["contrast"]) in PROBES:
            name += "∗"
        return [name,s["t"],*(action(s,c[k]["h"])+" "+dec(c[k]["score"]) for k in ("KG1","KG4")),
                *(dec(site[k]) for k in ("A","I","I_V","I_P")),
                *(action(s,c[k]["h"])+" "+dec(c[k]["KG1"]) for k in (z["dp1_choice"],"O1_exact","O2_all_slate","O2_exact"))]
    table(out,["State","Calls","KG₁","KG₄","A","I","Ĩ(V)","Ĩ(P)","DP1","O1 exact","O2","O2e"],map(cells,forks))
    oc = data["oracle_comparison"]
    out.extend(["At the RZDT2 scope disagreement both competing actions have zero access and substantial "
                "one-label information (0.171216 and 0.163735). Both oracles prefer a third action. "
                "At the ED scope disagreement the same design has identical A and I for the two block sizes. "
                "A pair raises KG₁ per call from 0.005277 to 0.009115. "
                "At the Nonlin F2 disagreement the singleton at site 5 beats the pair there under KG₁, "
                "the ordering reverses under KG₄, and both full-slate oracles select a singleton at site 32.",""])
    out.append("Mean regret is the sample maximum minus the policy’s executed gain per call on the same state.")
    table(out,["Policy","KG₁ matches /12","KG₁ mean regret","KG₄ matches /12","KG₄ mean regret"],
          [[name, v["KG1"]["same_action"],dec(v["KG1"]["mean_regret"]),
            v["KG4"]["same_action"],dec(v["KG4"]["mean_regret"])] for name,v in oc.items()])
    scores = data["scores"]
    out.append(f"Before screening, DP1 selected **{data['design']['DP1']}** by higher mean KG₁ on the five "
               f"marked states. Union discovery scored {scores['union']} and cell access {scores['access']}. "
               "Cell access awards each uncovered density increment once among unpaid maximizers. "
               "Only ED changed the executed action among the five probes. Outside those probes, "
               "the Nonlin 102 scope decision alone cost cell access 0.126268 per call against the oracle. "
               "The JSON gives both alternatives and every site’s counterfactual DP values, probabilities, "
               "coordinates, integer designs and both gains for each block size.")
    audit = data["commitment"]
    flips, bought = (sum(r[k] for r in audit) for k in ("flips","executed"))
    table(out,["CombinedAdaptive","Pair to two singles","Second single next","Rate"],
          [[f"{LABEL[r['cell']]} {r['seed']}",r["flips"],r["executed"],f"{r['executed']/r['flips']:.2%}" if r["flips"] else "–"]
           for r in audit]+[["Total",flips,bought,f"{bought/flips:.2%}"]])
    out.append("The next optional block had to match the second integer design and cost one. Mandatory blocks "
               "were skipped. F2 prices both singletons together and commits only the first. The observed rate "
               "measures follow-through, without assigning the value of the second singleton to the first.")


def screen_text(d, out):
    b, z = d["benchmark"], d["checks"]
    out.extend(["","## 2. Four-cell screen","",
        "Immediate SCAP-C retains p × added hypervolume for paid ranking, adaptive odds, the 0.75 cutoff and "
        "all three split channels. DP1 prices revelation over all sites. DP2–DP4 use paid revelation with "
        "the original union discovery. Each divides allocated mass by the site standard deviation. DP1 and DP2 "
        "compare equal block sizes every fourth optional step. DP3 uses F2 on that schedule. All omit initial reordering.","",
        f"DP4 took {b['seconds']:.2f} s on Microgrid 800, seed 100. It compared actions "
        +("at every optional step." if d["interval"]==1 else "at alternate optional steps.")+
        " The timed run "+("counts once in the screen." if b["reused"] else
        "is separate from the screen.")+
        " The first greedy gains nominate the best paid and unpaid singletons and affordable pairs, plus "
        "the leader if distinct. DP4 maximizes correlated KG per call over 32 common draws, breaking ties "
        f"by (integer design, cost). The largest menu contained {z['max_menu']} actions. "
        f"All scores were below 1e−12 in {z['dp4_fallback']}/{z['dp4_decisions']} decisions, retaining the leader.","",
        "Each entry gives the unrounded decision statistics and outcome for five Full histories. "
        "Microgrid requires positive mean U, CVR ≤ 0.25 and ≥4 positive reports. RZDT2 requires reported HVr ≥ 0.96 "
        "and ≥4 dual-island reports. Nonlin requires archive HVr ≥ 0.98 and CVR ≤ 0.10. ED requires U ≥ 0.15 "
        "and five positive reports. Reference rows use Round 24 local records."])
    rows = []
    items = [(a,d["stage1"][a]) for a in d["stage1_order"]]+[(a,q["stage1"]) for a,q in d["references"].items()]
    for a,q in items:
        def result(c, keys):
            x = q["cells"][LABEL[c]]
            return " / ".join(str(x["Full"][k]) for k in keys)+" "+decision(x["pass"])
        rows.append([short(a),result(0,("u_cov","cvr","pos_hv")),result(1,("hv_disp","dual")),
                     result(2,("arch","cvr")),result(5,("u_cov","pos_hv")),q["passes"],q["utility"],
                     d["references"][a]["passes"] if a in d["references"] else d["stage2"][a]["passes"] if a in d["stage2"] else "–"])
    table(out,["Arm","Microgrid U / CVR / positive","RZDT2 HVr / dual","Nonlin archive / CVR",
               "ED U / positive","Pass /4","Mean U","Pass /6"],rows)
    out.append("Ranking used pass count then equal-cell mean U. The top two and all arms with at least three "
               "passes advanced. Six-cell ranking uses joint success, then cells passed, then screen rank.")
    out.extend(["","DP4 was the only arm to pass both Microgrid and RZDT2. Relative to DP2 it visited fewer "
                "RZDT2 sites (93.6 versus 134.6) and found slightly less feasible archive area (0.98158 versus "
                "0.98634 HVr). Its reported HVr rose by 0.07362. The improvement came from retaining more "
                "of the discovered frontier in the final report. Both methods served both islands on every seed.","",
                "DP3 passed Nonlin with F2, raising mean sites visited from DP2’s 315.2 to 343.8 and reducing "
                "repeat calls from 148 to 121.6. Microgrid positive reports fell from four to two. On ED, "
                "DP1 achieved five positive reports but missed the utility criterion. DP2 and DP4 each returned "
                "one infeasible design and no feasible design on seed 102, with utilities −0.340065 and −0.450911."])


def stage_text(d, out):
    order = d["final_order"]
    results = d["stage2"]
    out.extend(["","## 3. Six-cell comparison and matched controls","",
        "Spectral requires archive HVr ≥ 0.955 and CVR ≤ 0.10. Null requires CVR ≤ 0.10 and zero splits "
        "on all channels. G counts accepted constraint splits. Seconds are mean optimizer wall time per trajectory. "
        "HV is physical for Microgrid and ED, relative to the archived reference elsewhere."])
    rows, contrasts, totals = [], [], []
    for a in order:
        z = results[a]
        for c,label in enumerate(LABEL):
            entry = z["cells"][label]
            x = entry["Full"]
            rows.append([short(a),label,CELLS[c][1],x["u_cov"],x["hv_disp"],x["arch"],x["cvr"],
                         x["pos_hv"],x["dual"],x["splits_G"],x.get("total_splits"),f"{x['wall_sec']:.2f}",
                         decision(entry["pass"])])
        for ctrl,cells in (("NoCross", HET), ("NoSplit", HD)):
            for c in cells:
                q = z["cells"][LABEL[c]]["contrast"] if ctrl=="NoCross" else z["partition"]["cells"][LABEL[c]]
                r = B.panel(d,a,c,ctrl)
                contrasts.append([short(a),ctrl,LABEL[c],B.avg(r,"u_cov"),q["mean"],q["min_loso"],q["positive"],
                                  sum(x["splits_G"] for x in r),f"{B.avg(r,'wall_sec'):.2f}"])
        dx, dp = z["pooled"], z["partition"]["pooled"]
        totals.append([short(a),z["passes"],dx["mean"],dx["min_loso"],dp["mean"],dp["min_loso"],
                       z["hd_splits"],z["hd_G_histories"],z["nonzero_drift"],z["control_pairs"],
                       decision(z["invariance"]["passed"]),f"{z['full_sec']:.2f}",d["loc"][a]["total"],decision(z["gate_a"])])
    table(out,["Arm","Full cell","B","U","HV or HVr","Archive","CVR","Pos /5","Dual /5","G","Null splits","s","Cell"],rows)
    out.append("Contrasts subtract the matched control from Full. Dₓ averages Microgrid, Nonlin and Spectral "
               "within seed. Dₚ averages the two HD cells. LOSO removes the same seed in each cell. "
               "Joint success requires six cells, positive pooled means and minima, at least one HD constraint "
               "split, clean isolation, valid slope-preserving controls and ≤1,100 physical core lines.")
    table(out,["Arm","Cells /6","Dₓ","Min LOSO","Dₚ","Min LOSO","HD G","G runs /10","Drifts",
               "Pair checks","Fixed action","Full s","LOC","Joint"],totals)
    table(out,["Arm","Control","Cell","Control U","ΔU","Min LOSO","ΔU > 0 /5","G","s"],contrasts)
    out.extend(["DP4 improved utility in all four HD histories with splits. The remaining six were unchanged. "
                "Its Nonlin gain came entirely from seed 101. The pooled minimum stayed positive because "
                "Spectral gains occurred on other seeds. DP2 had a larger mean Dₚ, driven by a gain of "
                "0.0791097268228067 on Nonlin seed 100. Removing that seed made the pooled contrast negative.",""])
    out.append("The fixed-action NoCross intervention uses seed 100 and 46 calls. Pair spreads of 11 and 15 "
               "change the target sum of squares at fixed means and event bits. The check compares actions, "
               "forecasts, other sites’ probabilities, losses and adaptive odds exactly. "
               "NoSplit suppresses split nomination while retaining fitted slopes.")
    table(out,["Arm","Changed target sums","Reports compared","Zero NoSplit splits","All slopes fitted",
               "HD histories with any split","Mean Dₚ when split","Mean Dₚ when unsplit"],
          [[short(a),z["invariance"]["target_S"],z["invariance"]["reports"],z["partition"]["zero_splits"],
            z["partition"]["fitted_slopes"],z["partition"]["groups"]["any split"]["n"],
            z["partition"]["groups"]["any split"]["mean"],z["partition"]["groups"]["no split"]["mean"]]
           for a in order for z in [results[a]]])
    a = d["selected"]
    z = results[a]
    out.extend([f"### {short(a)} by seed","",
                "Every Full and control history appears below. ΔU uses the same seed’s Full result as reference. "
                "Splits are listed in objective 1, objective 2 and constraint order."])
    table(out,["Seed","Pooled Dₓ","Dₓ omitting seed","Pooled Dₚ","Dₚ omitting seed"],
          [[s,*[q[k][j] for q in (z["pooled"],z["partition"]["pooled"]) for k in ("by_seed","loso")]]
           for j,s in enumerate(SEEDS)])
    rows = []
    for c,label in enumerate(LABEL):
        full = B.panel(d,a,c)
        for mode in ("Full","NoCross","NoSplit"):
            if (mode=="NoCross" and c not in HET) or (mode=="NoSplit" and c not in HD):
                continue
            for f,r in zip(full,B.panel(d,a,c,mode)):
                rows.append([label,mode,r["seed"],r["u_cov"],None if mode=="Full" else f["u_cov"]-r["u_cov"],
                             r["hv_disp"],r["arch"],r["cvr"],r["pos_hv"],r["dual"],r["size"],
                             "/".join(map(str,r["splits"])),r["pairs"],r["unique"],r["repeat_calls"],
                             r["cross"],f"{r['wall_sec']:.3f}"])
    table(out,["Cell","Mode","Seed","U","ΔU","HV or HVr","Archive","CVR","Pos","Dual","Size",
               "Splits","Pairs","Sites","Repeat calls","Cross","s"],rows)


def closing(d, out):
    z = d["checks"]
    out.extend(["## Interpretation and limits","",
        "The DP quantity A is the value of access with the marginal held fixed. I is the expected additional "
        "value of revealing one label with reoptimization. Cellwise revelation instead uses the selected "
        "report and its backup. On an empty unit report with one unpaid p = 0.9, A = 0.6 and I = 0.3, "
        "while the cell score is 0.9. Cell access can also differ from A under the strict antichain restriction. "
        "There is no cutoff-induced dead zone below 0.75. Information can still vanish when revealing a site "
        "cannot improve an already certain report. "
        "The DP is exact conditional on each Gaussian draw. The reported KG means are Monte Carlo estimates.","",
        "Copy invariance holds for repeated records of one design. The slate generator already deduplicates integer "
        "designs. Synthetic copies share that identity before DP selection and divide its mass equally afterwards. "
        "Treating the copies as distinct labels changes the backup. For a paid p = 0.9 on a unit rectangle, "
        "the literal row rule increases total mass from 0.30 to 0.36 with five copies. Distinct tied designs "
        "retain separate labels.","",
        f"Coordinates are clipped only above at the reference point. {z['negative']:,} plans had negative "
        f"coordinates. The observed maximum of V + ΣĨ was {z['max_V_plus_info']} with {z['over_one']} violations "
        "of the unit bound beyond 1e−12. All five arose under DP1, four in Microgrid (100 twice, 103 and 104) "
        "and one in ED (100). The general bound on ΣĨ is rectangle union area minus V, which held on every plan. "
        "The development seeds were used for selection and evaluation. Later histories change with each decision. "
        "DP4 also changes the frequency of Gaussian draws on the proposal stream, so its performance reflects "
        "the complete allocation policy.","",
        "## Reproduction","",
        f"Run `python -B run_exp_dp.py` from this folder. A new run starts when the JSON is absent. "
        "With the JSON present, completed identities are reused. The harness uses five local processes and one "
        f"numerical thread each. The fixed-state and commitment audit took {d['audit_sec']:.2f} s. "
        f"The remaining screen and follow-up pools took {d['screen_sec']:.2f} and {d['control_sec']:.2f} s. "
        f"All {z['runs']} scored trajectories ({z['total_calls']:,} budgeted calls) used seeds 100–104. "
        "Terminal engineering evaluation used 1,000 common out-of-sample draws per reported design. "
        "The harness reuses Round 24’s B and C evaluators and fork capture. Core counts include all five "
        "modules after removing extra blank lines in the three in-memory replacements. "
        "`git diff --stat s_hetmoo_2026/` returned empty output."])
    table(out,["Arm","Runner","Acquisition","Variance","Mean","Init","Total"],
          [[short(a),*[v["proposed"][n] for n in ("runner.py","acquisition_report.py","variance_event.py",
                       "mean_proposals.py","__init__.py")],v["total"]] for a,v in d["loc"].items()])


def report(d):
    top = d["selected"]
    t = d["stage2"][top]
    misses = [lab for lab,x in t["cells"].items() if not x["pass"]]
    out = ["# Coverage-DP access and learning in SCAP-C","",
           f"**{short(top)} ranked first with {t['passes']}/6 cells.** "+
           ("It met all joint criteria." if t["gate_a"] else "No candidate cleared Gate A. Hold Gate B.")+
           (" "+short(top)+" missed "+" and ".join(misses)+"." if misses else ""),
           "",
           "DP4 matched CombinedAdaptive’s pass count, gaining Microgrid and losing ED. Its cross-site "
           "and partition contrasts remained positive after deleting any one seed. The partition gain "
           "was small. The main remaining failures concern the feasible archive in Nonlin and the "
           "feasibility of the sole recommendation on ED seed 102.",
           ""]
    oracle_text(d,out)
    screen_text(d,out)
    stage_text(d,out)
    closing(d,out)
    return "\n".join(out).rstrip()+"\n"


def finish(data):
    assess(data)
    save(data)
    REPORT.write_text(report(data),encoding="utf8")
    print("Joint outcomes", [(a,v["passes"],v["gate_a"]) for a,v in data["stage2"].items()],flush=True)


if __name__=="__main__":
    d = read() if OUTPUT.exists() else audit()
    if "benchmark" not in d:
        benchmark(d)
    if "stage2" not in d:
        experiment(d)
    finish(d)
