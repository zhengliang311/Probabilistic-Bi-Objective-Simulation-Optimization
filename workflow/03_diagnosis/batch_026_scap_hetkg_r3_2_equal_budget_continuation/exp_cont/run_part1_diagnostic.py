"""Round 26 Part 1. Run locally with python -B run_part1_diagnostic.py."""
import os
import sys

sys.dont_write_bytecode = True
THREADS = ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS")
for key in THREADS:
    os.environ[key] = "1"

import json
import platform
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from time import perf_counter_ns as clock

import numpy as np
import scipy
from scipy.special import ndtr
from threadpoolctl import threadpool_info

HERE = Path(__file__).resolve().parent
R25 = HERE.parents[1] / "batch_025_scap_hetkg_r3_2_dp_access_learning_allocation"
sys.path.insert(0, str(R25 / "exp_dp_r2_refinement"))
import run_dp4c_64anti as ref

RESULTS = HERE / "part1_fixed_history_results.json"
REPORT = HERE / "part1_fixed_history_report.md"
CELLS = {1: "Het-RZDT2", 5: "ED-Staff-24"}
SEEDS = range(100, 105)
VARIANTS = ("Cont1_Exact", "Cont2_TwoPair", "ContQ_QuarterH", "ContH_FullCommit", "Cont1_ProbWeighted")
EPS = 1e-12


def complete(self, H, prefix):
    """Unrestricted c64 greedy rule, with a forced prefix and no writes to the live plan."""
    m = self.m
    assert prefix and all(0 <= h < 2*m for h in prefix)
    assert sum(1 + (h >= m) for h in prefix) <= H
    M, L = self.M.copy(), self.L.copy()
    opened, mass = self.paid.copy(), self.mass.copy()
    t2, disc = self.t**2, mass @ self.cover
    left, actions = H, []
    while left:
        if len(actions) < len(prefix):
            h = prefix[len(actions)]
        else:
            v = M.diagonal()+t2*L.diagonal()
            sq = M*M
            single = v[:, None] - sq/(M.diagonal()+self.noise)
            pair = v[:, None] - sq/(M.diagonal()+self.noise/2) - t2[:, None]*L*L/(2+L.diagonal())
            base = self.w @ np.sqrt(v.clip(0))
            gains = base - self.w @ np.sqrt(single.clip(0)) + disc
            pairs = (base - self.w @ np.sqrt(pair.clip(0)) + disc)/2
            i, j = int(gains.argmax()), int(pairs.argmax())
            h = m+j if left >= 2 and pairs[j] > gains[i] else i
        i, r = h % m, 1 + (h >= m)
        if h >= m:
            L -= np.outer(L[i], L[i])/(2+L[i, i])
        M -= np.outer(M[i], M[i])/(M[i, i]+self.noise[i]/r)
        actions.append(h)
        left -= r
        if not opened[i]:
            opened[i] = True
            mass *= 1-self.cover[:, i]
            disc = mass @ self.cover
    assert sum(1 + (h >= m) for h in actions) == H
    return actions


def nominate(opt, p, X):
    """Reconstruct the paid witness from the exact probability inputs to revelation."""
    f, paid = opt.f, opt.paid
    paid_idx, u = np.flatnonzero(paid), p[paid]
    sol = ref.acq.solve(f[paid], u)
    assert sol.value == opt.base
    selected = np.zeros(len(p), bool)
    selected[paid_idx[sol.indices]] = True
    win = ref.D.inside(f[paid], np.maximum(u, np.eye(len(u)))) if len(u) else u
    prize = np.where(selected[paid], 0., win - sol.value)

    def winner(scores):
        if scores.max(initial=0.) <= EPS:
            return None
        j = min(range(len(u)), key=lambda j: (-scores[j], tuple(X[paid_idx[j]])))
        return int(paid_idx[j])

    upside = np.zeros(len(p))
    upside[paid_idx] = prize
    return winner(prize), winner(u*prize), upside, len(sol.indices) == 0


def price(opt, actions, normals):
    M, L, opened = opt.state(actions)
    post = M + L*np.outer(opt.t, opt.t)
    future = opt.g + normals @ ref.acq.root(opt.K_plan - post)
    sd = np.sqrt(post.diagonal().clip(0))
    p = np.where(sd > 0, ndtr(-future / np.where(sd > 0, sd, 1.)), future <= 0)
    tick = clock()
    vals = ref.D.inside(opt.f[opened], p[:, opened])
    return vals, p, opened, clock() - tick


def contrast(opt, X, a, label, k, H, na, ca, leader, normals):
    """Time the fast path up to the count test. Still price every tie independently."""
    b = opt.m + label
    tick = clock()
    nb = opt.complete(H, [b]*k)
    built = clock()
    degen = np.array_equal(ca, np.bincount(nb, minlength=2*opt.m))
    checked = clock()
    va, pa, oa, inside_a = leader
    vb, pb, ob, inside_b = price(opt, nb, normals)
    diff = 0.5 * ((vb[:32] - va[:32]) + (vb[32:] - va[32:]))
    delta, se = float(diff.mean()), float(diff.std(ddof=1) / np.sqrt(32))
    elapsed = clock() - checked
    if degen:
        assert abs(delta) == 0.0 and np.array_equal(va, vb)
    elig_a, elig_b = (q[:, label] >= .75 for q in (pa, pb))
    lost = (pa[:, oa & ~ob] >= .75).any(axis=1)
    return dict(b=b, k=k, label=label, x_b=X[label].tolist(), degen=degen, a_eq_b=a == b,
                b_in_na_count=na.count(b), b_in_nb_count=nb.count(b),
                fresh_a=int((oa & ~opt.paid).sum()), fresh_b=int((ob & ~opt.paid).sum()),
                fresh_opp_cost=int(oa.sum() - ob.sum()), delta=delta, se=se,
                delta_pos=delta > EPS, delta_sig=delta > max(EPS, 2*se),
                first_report_b_enters=float(elig_b.mean()), elig_b_on_na=float(elig_a.mean()),
                elig_gain=float(elig_b.mean() - elig_a.mean()), mean_elig_lost_on_na_only=float(lost.mean()),
                value_gained=float(((vb > 0) & (va == 0)).mean()),
                value_lost=float(((va > 0) & (vb == 0)).mean()),
                timing_ns=dict(complete_b=built-tick, count_b=checked-built, price_b_and_diff=elapsed,
                               inside_a=inside_a, inside_b=inside_b))


def shadow(opt, X, H, a, p, seed, step, cell, greedy):
    start = clock()
    label, pw, upside, empty = nominate(opt, p, X)
    nomination = clock() - start
    row = dict(label=label, label_pw=pw, report_empty=empty, nomination_ns=nomination, variants={})
    if label is None:
        assert pw is None
        return row
    tick = clock()
    na = opt.complete(H, [a])
    built = clock()
    ca = np.bincount(na, minlength=2*opt.m)
    counted = clock()
    z = np.random.default_rng(seed * 1000003 + step).standard_normal((32, opt.m))
    normals = np.vstack([z, -z])
    drawn = clock()
    leader = price(opt, na, normals)
    priced = clock()
    if a == greedy[0]:
        assert na == greedy
    row.update(complete_a_ns=built-tick, count_a_ns=counted-built,
               draw_ns=drawn-counted, price_a_ns=priced-drawn)
    prefixes = [(label, 1), (label, min(2, H//2)), (label, max(1, H//4)), (label, H//2), (pw, 1)]
    for name, (site, k) in zip(VARIANTS, prefixes, strict=True):
        if site is None:
            continue
        v = contrast(opt, X, a, site, k, H, na, ca, leader, normals)
        v.update(p=float(p[site]), upside=float(upside[site]))
        tm = v["timing_ns"]
        # Standalone costs share one measured leader and draw block across diagnostics.
        setup = counted - tick + tm["complete_b"] + tm["count_b"]
        tm["full"] = setup + priced - counted + tm["price_b_and_diff"]
        tm["skip"] = setup if v["degen"] else tm["full"]
        if cell == 1:
            v.update(is_all_zero_left=bool(np.all(X[site] == 0)), is_left_island=bool(X[site, 0] == 0))
        row["variants"][name] = v
    return row


def plain(x):
    return x.tolist()


def verify_replay(row, expected):
    """Compare every committed field except elapsed time, including action aggregates."""
    assert row.keys() == expected.keys()
    errors = {}
    for key, value in expected.items():
        if key == "wall_sec":
            continue
        if isinstance(value, float):
            errors[key] = abs(row[key] - value)
            assert errors[key] < EPS, (row["problem"], row["seed"], key, row[key], value)
        else:
            assert row[key] == value, (row["problem"], row["seed"], key, row[key], value)
    return max(errors.values())


def replay(expected):
    arm, cell, mode, seed = task = ref.C.identity(expected)
    assert arm == ref.ARM and mode == "Full" and cell in CELLS and seed in SEEDS
    assert ref.CELLS[cell] == (CELLS[cell], 300)
    frames, executed = [], []
    audit = dict(decisions=0, fallback=0)
    runner = ref.configure_64(arm, stats=audit)
    aq = runner["Policy"].choose.__globals__
    Plan = aq["Plan"]
    revelation, compare, optimize = aq["revelation"], Plan.compare, runner["optimize"]
    prob = None

    def capture(f, p, paid, scope):
        nonlocal prob
        prob = p.copy()
        return revelation(f, p, paid, scope)

    def observe(self, plan, rng, incumbent, X, H):
        answer = compare(self, plan, rng, incumbent, X, H)
        frames.append((self, X.copy(), int(H), int(answer[0][0]), prob, plan))
        return answer

    def record(*args):
        out = optimize(*args)
        executed.extend({k: b[k] for k in ("step", "kind", "site", "cost", "x")} for b in out["actions"])
        return out

    aq["revelation"], Plan.compare, runner["optimize"] = capture, observe, record
    ref.C.configure = lambda arm, unsplit=False: runner
    row = dict(ref.C.run(task), audit=audit)
    row = json.loads(json.dumps(row, default=plain, allow_nan=False))
    error = verify_replay(row, expected)
    optional = [b for b in executed if b["kind"] in ("open", "repeat")]
    assert len(frames) == len(optional) == row["plans"]
    print(f'{cell} s{seed}: {len(frames)} decisions, replay max diff {error:.3g}', flush=True)

    # All ten histories use only the original c64 return values. No solver RNG is in the shadow.
    Plan.complete = complete
    steps = []
    start = clock()
    for step, (frame, action) in enumerate(zip(frames, optional, strict=True)):
        opt, X, H, a, p, greedy = frame
        assert action["x"] == X[a % opt.m].tolist() and action["cost"] == 1 + (a >= opt.m)
        duplicates = len(X) - len(set(map(tuple, X)))
        state = dict(step=step, t=action["step"], H=H, m=opt.m, a=a, greedy=greedy[0],
                     duplicate_slate_rows_count=duplicates, variants={})
        if H >= 2:
            state.update(shadow(opt, X, H, a, p, seed, step, cell, greedy))
        steps.append(state)
    elapsed = (clock() - start) / 1e9
    # These ancillary Linux traces use platform-specific slate positions.
    trace, mismatches = [], []
    if cell == 1 and seed in (100, 102, 104):
        path = R25 / "attachments" / "SCAP_Round25_Evidence_extracted" / f"rztrace_{seed}.json"
        linux = json.loads(path.read_text("utf8"))
        trace = linux["states"]
        sites = {s["i"]: s["x"] for s in linux["sites"]}
        for s, action, other in zip(steps, optional, trace, strict=True):
            ch = next(h for h in other["menu"] if h["h"] == other["chosen"])
            site = action["site"] if action["kind"] == "repeat" else -1
            here = (s["t"], s["H"], s["a"], site, action["cost"], action["x"][0] < 50)
            there = (other["t"], other["H"], ch["h"], ch["id"], ch["cost"], ch["left"])
            if here != there or (ch["id"] in sites and sites[ch["id"]] != action["x"]):
                mismatches.append(dict(step=s["step"], replay=here, linux=there,
                                       replay_x=action["x"], linux_x=sites.get(ch["id"])))
    return dict(cell=cell, seed=seed, replay=row, max_abs_diff=error, actions=executed, steps=steps,
                linux_trace_n=len(trace), linux_differences=mismatches, shadow_wall_sec=elapsed)


def projected_loc():
    """Compile five-file projections in memory only. No projected policy runs."""
    from textwrap import indent
    sizes, total = ref.loc_64()
    files = {n: (ref.C.CORE / n).read_text("utf8") for n in sizes}
    files.update({Path(m.__file__).name: s for m, s in ref.sources_64().items()})
    assert {n: len(s.splitlines()) for n, s in files.items()} == sizes
    result = {"c64": dict(files=sizes, total=total, fits_1100=total <= 1100,
                          total_before_blank_compaction=total)}
    # Extend Round 25's whitespace convention to the previously untouched mean module.
    files["mean_proposals.py"] = ref.D.compact(files["mean_proposals.py"])
    saved = sizes["mean_proposals.py"] - len(files["mean_proposals.py"].splitlines())
    files["runner.py"] = files["runner.py"].replace('mode == "ObjOnlyKG")', 'mode == "ObjOnlyKG", seed=seed)')
    src = files["acquisition_report.py"]

    # c64 always invokes revelation on the full slate. Inline that one call to share().
    start, end = src.index("    def share("), src.index("\ndef inside(")
    src = src[:start] + '''    best = np.where(cover, r, 0.).max(0)
    won = cover & (r >= best-1e-12)
    info = np.einsum("ijk,ijk,jk->i", won, r, area/np.maximum(1, won.sum(0)))
    u = p[paid]
    win = inside(f[paid], np.maximum(u, np.eye(len(u)))) if len(u) else u
    return info, sol.value, np.where(selected[paid], 0., win-sol.value)
''' + src[end:]
    src = src.replace("p, paid, scope):", "p, paid):").replace(
        "info, self.base = revelation(f, p, paid, np.ones_like(paid))",
        "info, self.base, self.prize = revelation(f, p, paid)")
    # Factor a common greedy loop. The original gap calculation stays on the empty-prefix path.
    m, limits, init, loop, select, update, gap, end = [src.index(s) for s in (
        "        M, L, m =", "        if repeats_only and", "        left, plan, opened =",
        "        while left:", "            if left >= 2", "            M -=",
        "        g = self.gradient(plan)", "    def kg(")]
    src = (src[:m] + src[limits:init] +
           "        m, plan = self.m, self.complete(H, (), openings_only, repeats_only)\n" +
           src[gap:end] + "    def complete(self, H, prefix, openings_only=False, repeats_only=False):\n" +
           src[m:limits] + src[init:loop] + '''        while left:
            if len(plan) < len(prefix):
                h = prefix[len(plan)]
            else:
''' + indent(src[loop:select].split("\n", 1)[1], "    ") + '''                h = m+j if left >= 2 and pairs[j] > gains[i] else i
            i, r = h % m, 1+h//m
            if r == 2:
                L -= np.outer(L[i], L[i])/(2+L[i, i])
            plan.append(h)
''' + src[update:gap] + '''        assert sum(1+h//m for h in plan) == H
        return plan
''' + src[end:])
    src = src.replace("obj_only_kg=False):", "obj_only_kg=False, *, seed):")
    src = src.replace("self.rng, self.interval, self.step = rng,", "self.seed, self.rng, self.interval, self.step = seed, rng,")
    src = src.replace("incumbent, X, H):", "incumbent, X, H, seed):")
    src = src.replace("            current = opt.base\n", "").replace(
        "opt.compare(plan, rng, current, X, H)", "opt.compare(plan, rng, opt.base, X, H, self.seed*1000003+self.step)")
    pos = src.index("        return [best]")
    for name, lengths in (("Cont1_Exact", "(1,)"), ("ContH_FullCommit", "(H//2,)"),
                          ("max(Cont1,ContH)", "dict.fromkeys((1, H//2))")):
        files["acquisition_report.py"] = src[:pos] + f'''        if H >= 2 and self.prize.max(initial=0.) > 1e-12:
            paid = np.flatnonzero(self.paid)
            j = min(range(len(paid)), key=lambda i: (-self.prize[i], tuple(X[paid[i]])))
            b = int(m + paid[j])
            leader = self.complete(H, [best])
            base = None
            for k in {lengths}:
                alt = self.complete(H, [b]*k)
                if np.array_equal(np.bincount(leader, minlength=2*m), np.bincount(alt, minlength=2*m)):
                    continue
                if base is None:
                    z = np.random.default_rng(seed).standard_normal((32, m))
                    draws = np.vstack([z, -z])
                    base = self.kg(leader, draws, 0.)
                diff = self.kg(alt, draws, 0.) - base
                if ((diff[:32]+diff[32:])/2).mean() > 1e-12:
                    best = b
                    break
''' + src[pos:]
        for path, source in files.items():
            compile(source, path, "exec")
        lengths_by_file = {path: len(source.splitlines()) for path, source in files.items()}
        count = sum(lengths_by_file.values())
        result[name] = dict(files=lengths_by_file, total=count, fits_1100=count <= 1100,
                            total_before_blank_compaction=count + saved)
    return result


def collect():
    plan = projected_loc()
    print("Compiled projections", {k: v["total"] for k, v in plan.items()}, flush=True)
    ledger = json.loads(ref.OUTPUT.read_text("utf8"))["runs"]
    tasks = [(ref.ARM, cell, "Full", seed) for cell in CELLS for seed in SEEDS]
    expected = [r for r in ledger if ref.C.identity(r) in tasks]
    assert sorted(ref.C.identity(r) for r in expected) == tasks
    runs = []
    start = clock()
    with ProcessPoolExecutor(max_workers=5) as pool:
        jobs = [pool.submit(replay, row) for row in sorted(expected, key=ref.C.identity)]
        for job in as_completed(jobs):
            run = job.result()
            runs.append(run)
            print(f'{len(runs)}/10  {run["replay"]["problem"]} s{run["seed"]}  '
                  f'shadow {run["shadow_wall_sec"]:.3f}s', flush=True)
    runs.sort(key=lambda r: (r["cell"], r["seed"]))
    return dict(arm=ref.ARM, budget=300, workers=5, panel_wall_sec=(clock()-start)/1e9,
                environment=dict(python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                                 platform=sys.platform, threads={k: os.environ[k] for k in THREADS},
                                 blas=[{k: lib[k] for k in ("internal_api", "version", "num_threads")}
                                       for lib in threadpool_info() if lib["user_api"] == "blas"]),
                reference=ref.OUTPUT.relative_to(HERE.parents[1]).as_posix(), projected_loc=plan, runs=runs)


def save(data):
    RESULTS.write_text(json.dumps(data, default=plain, separators=(",", ":"), allow_nan=False) + "\n", "utf8")


def summarize(values):
    n = len(values)
    if not n:
        return dict(n=0)
    wins = [v["delta"] for v in values if v["delta_pos"]]
    ties = [abs(v["delta"]) for v in values if v["degen"]]
    other_sites = [v for v in values if v["delta_pos"] and v["first_report_b_enters"] == v["elig_b_on_na"] == 0]
    def mean(key):
        return sum(v[key] for v in values) / n
    avg = {key: mean(key) for key in (
        "fresh_opp_cost", "fresh_a", "fresh_b", "delta", "elig_b_on_na", "first_report_b_enters",
        "elig_gain", "mean_elig_lost_on_na_only", "value_gained", "value_lost",
        "b_in_na_count", "b_in_nb_count", "a_eq_b")}
    return dict(n=n, degenerate=len(ties), degen_rate=len(ties)/n, max_degenerate_abs_delta=max(ties, default=0.),
                p90_fresh_opp_cost=float(np.percentile([v["fresh_opp_cost"] for v in values], 90)),
                wins=len(wins), wins_2se=sum(v["delta_sig"] for v in values),
                wins_b_never_eligible=len(other_sites),
                wins_2se_b_never_eligible=sum(v["delta_sig"] for v in other_sites),
                win_rate=len(wins)/n, win_rate_2se=mean("delta_sig"),
                mean_positive_delta=sum(wins)/len(wins) if wins else None,
                nondegenerate_wins=len(wins)/(n-len(ties)) if n > len(ties) else None,
                **avg)


def groups(steps, cell):
    rows = [s for s in steps if s["H"] >= 2]
    def group(states, flag=None):
        return {name: summarize([v for s in states if (v := s["variants"].get(name)) is not None
                                 and (not flag or v[flag])]) for name in VARIANTS}

    out = dict(decisions=len(steps), pair_eligible=len(rows), no_challenger=sum(s["label"] is None for s in rows),
               duplicate_slate_rows_count=sum(s["duplicate_slate_rows_count"] for s in steps),
               same_nominee=sum(s["label"] is not None and s["label"] == s["label_pw"] for s in rows),
               all=group(rows))
    if cell == 5:
        for empty, key in ((True, "report_empty"), (False, "report_nonempty")):
            states = [s for s in rows if s["report_empty"] == empty]
            out[key] = group(states)
            out[key + "_steps"] = len(states)
    else:
        late = [s for s in rows if s["t"] >= 100]
        out.update(late_pair_eligible=len(late), late=group(late),
                   all_zero=group(rows, "is_all_zero_left"), late_all_zero=group(late, "is_all_zero_left"),
                   left_island=group(rows, "is_left_island"),
                   late_on_upside_zero=group([s for s in late if s["variants"] and
                                              s["variants"][VARIANTS[0]]["is_all_zero_left"]]))
    return out


def timings(runs):
    steps = [s for r in runs for s in r["steps"]]
    nr = len(runs)
    result = dict(replay_sec_per_run=sum(r["replay"]["wall_sec"] for r in runs)/nr,
                  all_shadow_sec_per_run=sum(r["shadow_wall_sec"] for r in runs)/nr,
                  nomination_sec_per_run=sum(s.get("nomination_ns", 0) for s in steps)/nr/1e9)
    for name in VARIANTS:
        rows = [s for s in steps if name in s["variants"]]
        times = [s["variants"][name]["timing_ns"] for s in rows]
        ms = len(rows) * 1e6
        def total(key):
            return sum(t[key] for t in times)
        result[name] = dict(n=len(rows), complete_a_ms=sum(s["complete_a_ns"] for s in rows)/ms,
                            complete_b_ms=total("complete_b")/ms, two_inside_ms=(total("inside_a")+total("inside_b"))/ms,
                            full_ms=total("full")/ms, skip_ms=total("skip")/ms,
                            full_sec_per_run=total("full")/nr/1e9, skip_sec_per_run=total("skip")/nr/1e9)
    return result


def aggregate(data):
    runs = data["runs"]
    for run in runs:
        run["summary"] = groups(run["steps"], run["cell"])
        run["timings"] = timings([run])
    data["aggregate"] = {}
    for cell, name in CELLS.items():
        panel = [r for r in runs if r["cell"] == cell]
        steps = [s for r in panel for s in r["steps"]]
        stats = groups(steps, cell)
        stats["timings"] = timings(panel)
        if cell == 1:
            focused = [s for r in panel if r["seed"] in (100, 102, 104) for s in r["steps"] if s["t"] >= 100]
            stats["late_100_102_104"] = groups(focused, 1)
        data["aggregate"][name] = stats
    steps = [s for r in runs for s in r["steps"]]
    vals = [v for s in steps for v in s["variants"].values()]
    deg = [abs(v["delta"]) for v in vals if v["degen"]]
    data["invariants"] = dict(histories=len(runs), max_abs_diff=max(r["max_abs_diff"] for r in runs),
                              decisions=len(steps), pair_eligible=sum(s["H"] >= 2 for s in steps),
                              nominated=sum(bool(s["variants"]) for s in steps),
                              duplicate_slate_rows_count=sum(s["duplicate_slate_rows_count"] for s in steps),
                              comparisons=len(vals), completions=len(vals)+sum(bool(s["variants"]) for s in steps),
                              degenerate=len(deg), max_degenerate_abs_delta=max(deg, default=0.),
                              linux_trace_n=sum(r["linux_trace_n"] for r in runs),
                              linux_differences=sum(len(r["linux_differences"]) for r in runs))
    data["timings"] = timings(runs)
    data["conventions"] = dict(step="zero-based optional decision", t="prior simulator calls",
        draws="default_rng(seed * 1000003 + step), stack 32 normals and their negatives",
        rate_unit="fraction of nominated decisions, with degenerate ties included",
        delta="mean difference across 32 antithetic pairs, challenger minus leader",
        delta_sig="delta > max(1e-12,2*se)", first_report_b_enters="fraction eligible under challenger",
        elig_b_on_na="fraction eligible under leader", value_gained="P(V_b>0 and V_a=0)",
        value_lost="P(V_a>0 and V_b=0)", late="t >= 100 and H >= 2",
        all_zero="each variant's own nominated design is the five-dimensional zero vector",
        linux_differences=["t", "H", "slate_action", "paid_id_or_minus_one", "cost", "left_half"],
        timing="Standalone measured components, shared leader, skip excludes draws and pricing on equal counts. Nomination separate.")
    return data


def report(data):
    inv, pool, tm = data["invariants"], data["aggregate"], data["timings"]
    ed, rz = pool[CELLS[5]], pool[CELLS[1]]
    by_seed = {(r["cell"], r["seed"]): r["summary"] for r in data["runs"]}
    e102 = by_seed[5, 102]
    late = rz["late_100_102_104"]
    one, two, q, full, pw = VARIANTS
    short = dict(zip(VARIANTS, ("1", "2", "Q", "H", "PW")))
    empty1, emptyh = (e102["report_empty"][k] for k in (one, full))
    lines = [
        "# Round 26 Part 1 · Equal budgets on fixed c64 histories",
        "",
        "**One forced pair changes the allocation on most decisions.** All five comparisons have negative "
        "mean Δ in both cells. Full commitment raises challenger eligibility most, but displaces the most "
        "fresh sites and has the lowest win rate.",
        "",
        "## Replay and accounting",
        "",
        f"Both B = 300 cells, seeds 100–104. All {inv['histories']} Full replays match every committed "
        f"non-time field in `dp4c_64anti_results.json` (max |difference| = {inv['max_abs_diff']}, tolerance < 10⁻¹²). "
        f"All {inv['decisions']:,} optional actions executed the c64 choice at its stated cost. "
        f"Duplicate integer slate rows = {inv['duplicate_slate_rows_count']}. "
        f"Of {inv['pair_eligible']:,} steps with H ≥ 2, {inv['nominated']:,} had positive upside "
        f"(ED {ed['pair_eligible']-ed['no_challenger']}/{ed['pair_eligible']}, "
        f"RZDT2 {rz['pair_eligible']-rz['no_challenger']}/{rz['pair_eligible']}).",
        "",
        f"All {inv['completions']:,} completions spent H calls. Of {inv['comparisons']:,} paired comparisons, "
        f"{inv['degenerate']:,} matched by action counts. Independent evaluation of both sides gave "
        f"max |Δ| = {inv['max_degenerate_abs_delta']} on these ties. Each shadow used a separate generator "
        "after replay, seeded by 1000003 × seed + zero-based optional step. Each state shared 32 independent "
        "Gaussian vectors and their negatives across completions.",
        "",
        "## Paired comparisons",
        "",
        " · ".join(f"**{code}** `{name}`" for name, code in short.items()) + ".",
        "",
        "N counts nominated steps, including equal-count ties. Δ is challenger minus leader in frozen "
        "report value. Cost is the leader’s fresh openings minus "
        "the challenger’s. Win requires Δ > 10⁻¹² and the second rate also requires Δ > 2 paired SE. "
        "Δ columns use 10⁻³ units, first among wins and then over all N. Eligibility is the fraction of "
        "draws with the nominated site at p′ ≥ .75 under each plan. Lost is the fraction with any eligible "
        "site opened only by the leader.",
    ]

    def table(cuts):
        lines.extend(["", "| State | Rule | N | Ties % | Cost mean / p90 | Win / >2SE % | Δ wins / all (×10⁻³) | Eligible a → b % | Gain pp | Lost % |",
                      "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"])
        for label, group in cuts:
            for key, code in short.items():
                v = group[key]
                if not v["n"]:
                    lines.append(f"| {label} | {code} | 0 | — | — | — | — | — | — | — |")
                    continue
                pos = v["mean_positive_delta"]
                positive = "—" if pos is None else f"{1000*pos:.4f}"
                lines.append(f"| {label} | {code} | {v['n']} | {100*v['degen_rate']:.1f} "
                             f"| {v['fresh_opp_cost']:.3f} / {v['p90_fresh_opp_cost']:g} "
                             f"| {100*v['win_rate']:.2f} / {100*v['win_rate_2se']:.2f} "
                             f"| {positive} / {1000*v['delta']:+.4f} "
                             f"| {100*v['elig_b_on_na']:.2f} → {100*v['first_report_b_enters']:.2f} "
                             f"| {100*v['elig_gain']:+.3f} | {100*v['mean_elig_lost_on_na_only']:.2f} |")

    table([("ED-Staff-24", ed["all"]), ("Het-RZDT2", rz["all"])])
    lines.extend(["", "### ED-Staff-24", "",
        f"On s102 with an empty paid-slate report, one pair won {empty1['wins']}/{empty1['n']} comparisons. "
        f"Full commitment won {emptyh['wins']}/{emptyh['n']} and displaced {emptyh['fresh_opp_cost']:.2f} openings "
        f"on average. In these states full commitment turned positive leader value into zero on "
        f"{100*emptyh['value_lost']:.2f}% of draws and zero into positive value on "
        f"{100*emptyh['value_gained']:.2f}%. The corresponding one-pair rates were "
        f"{100*empty1['value_lost']:.2f}% and {100*empty1['value_gained']:.2f}%."])
    table([("Empty", ed["report_empty"]), ("Nonempty", ed["report_nonempty"]),
           ("s102", e102["all"]), ("s102 empty", e102["report_empty"])])
    lines.extend(["", "Win % / mean fresh openings displaced, by seed and current paid-slate report.", "",
                  "| Seed | Report | N | 1 | 2 | Q | H | PW |", "|---|---|---:|---:|---:|---:|---:|---:|"])
    for seed in SEEDS:
        for status in ("empty", "nonempty"):
            g = by_seed[5, seed]["report_" + status]
            cells = [f"{100*v['win_rate']:.1f} / {v['fresh_opp_cost']:.3f}" for v in g.values()]
            lines.append(f"| {seed} | {status} | {g[one]['n']} | " + " | ".join(cells) + " |")

    z = late["all_zero"]
    z104 = by_seed[1, 104]["late_all_zero"][one]
    lines.extend(["", "### Het-RZDT2", "",
        f"Late follows Round 25 §4.5, with at least 100 calls spent and H ≥ 2. On seeds 100, 102 and 104, "
        f"upside nominated the all-zero design on {z[one]['n']}/{late['pair_eligible']} late steps, "
        f"probability weighting on {z[pw]['n']}/{late['pair_eligible']}. One pair changed counts on "
        f"all {late['all'][one]['n']} late steps. Of the {late['all'][q]['wins_2se']} late Q wins "
        f"above two SE, {by_seed[1, 100]['late'][q]['wins_2se']} came from s100. "
        "Rows marked zero condition on each rule’s own nomination.", "",
        f"On s104, one pair won {z104['wins']}/{z104['n']} late comparisons at the all-zero design. "
        f"In {z104['wins_b_never_eligible']} wins, including {z104['wins_2se_b_never_eligible']} of "
        f"{z104['wins_2se']} above two SE, the site never reached .75 on any draw under either completion. "
        "Those gains came from other sites in the optimized report."])
    table([(f"s{seed} late", by_seed[1, seed]["late"]) for seed in (100, 102, 104)] +
          [("Three late", late["all"]), ("Three late zero", z), ("All seeds zero", rz["all_zero"])])

    lines.extend(["", "## Added wall time and physical lines", "",
        "Measured with five local workers and one thread per BLAS and numerical library. Each standalone "
        "comparison includes the shared leader once. Skip sums measured stages through the count test on "
        "ties and the full comparison otherwise. Times exclude nomination, shown separately.",
        "", "| Rule | Build a ms | Build b ms | Two inside calls ms | Full / skip ms per comparison | Full / skip s per 300 calls | ED skip s | RZ skip s |",
        "|---|---:|---:|---:|---:|---:|---:|---:|"])
    for name, code in short.items():
        t = tm[name]
        lines.append(f"| {code} | {t['complete_a_ms']:.3f} | {t['complete_b_ms']:.3f} | {t['two_inside_ms']:.3f} "
                     f"| {t['full_ms']:.3f} / {t['skip_ms']:.3f} "
                     f"| {t['full_sec_per_run']:.3f} / {t['skip_sec_per_run']:.3f} "
                     f"| {ed['timings'][name]['skip_sec_per_run']:.3f} | {rz['timings'][name]['skip_sec_per_run']:.3f} |")
    lines.extend(["",
        f"Mean per history was {tm['replay_sec_per_run']:.3f} s for c64 optimization and "
        f"{tm['all_shadow_sec_per_run']:.3f} s for all five shadows together, including "
        f"{tm['nomination_sec_per_run']:.3f} s for witness reconstruction and both nominations. "
        f"The full local panel took {data['panel_wall_sec']:.2f} s.",
        "", "| In-memory source | runner | acquisition_report | variance_event | mean_proposals | `__init__` | Total | ≤ 1,100 |",
        "|---|---:|---:|---:|---:|---:|---:|---|"])
    for name, loc in data["projected_loc"].items():
        sizes = " | ".join(map(str, loc["files"].values()))
        lines.append(f"| `{name}` | {sizes} | {loc['total']:,} | {'Yes' if loc['fits_1100'] else 'No'} |")
    lines.extend(["",
        "The baseline uses `loc_64()`. Each compile-only projection shares the greedy loop, simplifies "
        "the full-slate mask and isolates comparison draws. Each totals 1,120 before applying Round 25’s "
        "`compact()` to 21 blank lines in `mean_proposals.py`. No source was installed.",
        "", "## Interpretation and limits", "",
        "The one-pair comparison usually changes the completion while preserving most openings. On the "
        "three late RZDT2 histories, weighting by current probability removes the all-zero option. "
        "Longer commitments can improve its eligibility, but can also forgo more valuable opportunities "
        "elsewhere. Eligibility alone does not determine the optimized report.",
        "",
        "The committed ledger contains action aggregates. Separate Linux traces agree on "
        f"{inv['linux_trace_n']-inv['linux_differences']}/{inv['linux_trace_n']} recorded choices "
        "on RZDT2 seeds 100, 102 and 104."])
    for run in data["runs"]:
        for diff in run["linux_differences"]:
            here, there = diff["replay"], diff["linux"]
            if here[3:] == there[3:] == (-1, 2, False):
                lines.append(f"At s{run['seed']}, t = {here[0]}, both chose a fresh right-side pair "
                             f"(local index {here[2]}, Linux {there[2]}). The Linux trace omits its "
                             "coordinates, so design identity remains unresolved.")
    lines.extend(["",
        "These are dependent decisions on frozen development histories. The paired SE measures only draw "
        "variation at a state. Δ measures open-loop value under the planning model. Policy performance "
        "after changing a decision remains unknown. Part 2 awaits Neon predeclaration."])
    REPORT.write_text("\n".join(lines) + "\n", "utf8")


if __name__ == "__main__":
    result = aggregate(collect())
    save(result)
    report(result)
    print(result["invariants"])


