"""Run locally with python -B run_exp_c.py. Reuse completed dev histories in exp_c_results.json."""
import os
import sys
sys.dont_write_bytecode = True
THREADS = ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS")
for key in THREADS:
    os.environ[key] = "1"

import inspect
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
OUTPUT = HERE / "exp_c_results.json"
sys.path.insert(0, str(HERE.parent / "exp_b_ownership_ablation"))
import run_exp_b as B
from run_exp_b import acq, runner, variance_event, np, CELLS, LABEL, SEEDS, HD, HET

ARMS = dict(P1_O1="O1_paid_only", P2_O1_exact="O1_exact", P3_O2="O2_all_slate", P4_O2_exact="O2_exact")
FIRST, NEXT = (2, 0, 1), (3, 4, 5)
REFERENCES = ("Base", "Adaptive", "CombinedAdaptive")
RANK = "Descending Full cells passed, equal-cell mean Full U_cov, number of positive cell mean Full - NoCross contrasts."
CORE = Path(acq.__file__).parent


def sources(arm):
    """Specialize a single ownership rule. Only collapse doubled blank lines in touched modules."""
    mode, scale = B.OWN[ARMS[arm]]
    mask = "paid" if mode == "paid" else "np.ones_like(paid)"
    factor = "" if scale == 1 else "(1 / (.25 * np.sqrt(2*np.pi)))*"
    src = B.patched(acq, [122, 143, 211])
    changes = [
        ("rng, local_only=False):", "rng, p, local_only=False):"),
        ("tangent, rng, var.local_only)", "tangent, rng, prob_f, var.local_only)"),
        ("area = (1-f).clip(0).prod(axis=1)", f"area = ownership_area(f, p, {mask})"),
        ("np.divide(area*np.exp", f"np.divide({factor}area*np.exp"),
        ("class Plan:", inspect.getsource(B.ownership_area) + "\nclass Plan:")]
    for old, new in changes:
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    assert inspect.getsource(acq.Plan.compare) in src and "key=initial" not in src
    modules = {acq: src, variance_event: B.patched(variance_event, [322, 353]),
               runner: B.patched(runner, [104])}
    return {m: s.replace("\n\n\n", "\n\n") for m, s in modules.items()}


def configure(arm, unsplit=False):
    scopes = {}
    for mod, source in sources(arm).items():
        scope = scopes[mod] = vars(mod).copy()
        exec(compile(source, mod.__file__, "exec"), scope)
    r, v = scopes[runner], scopes[variance_event]
    if unsplit:
        v["Variance"]._screen = lambda *args: None
    r.update(Policy=scopes[acq]["Policy"], Event=v["Event"], Variance=v["Variance"])
    return r


def run(task):
    arm, cell, mode, seed = task
    assert seed in SEEDS
    name, budget = CELLS[cell]
    if cell in B.BANKS:
        factory, det, _ = B.BANKS[cell]
        prob = factory()
    else:
        prob, det = B.build_synthetic_suite()[name], None
    r = configure(arm, mode == "NoSplit")
    end = {}
    def report(a, model, var, event):
        if a.n.sum() == budget:
            end["splits"] = [len(t) for t in var.trees]
            end["slope_counts"] = [len(ch.theta)-len(ch.labels) for ch in var.channels]
            end["odds"] = event.odds
        return acq.report(a, model, var, event)
    r["report"] = report
    method = "SCAP-C-NoCrossSiteVar" if mode == "NoCross" else "SCAP-C"
    out = r["optimize"](runner.BlackBoxProblem(prob, det), budget, method, seed)
    actions = out["actions"]
    assert out["total_evals"] == sum(a["cost"] for a in actions) == budget
    assert sum(end["splits"]) == out["n_splits_accepted"]
    if mode == "NoSplit":
        assert not (out["n_splits_accepted"] or out["pending_splits"])
    drifts = [a["other_variance_l1"] for a in actions if "other_variance_l1" in a]
    assert len(drifts) == sum(a["cost"] == 2 and a["kind"] != "mandatory" for a in actions)
    gaps = [a["conv_gap"] for a in actions if "conv_gap" in a]
    assert min(gaps) >= -1e-10
    mix = abs(out["mix_loss"] - np.log(2) + np.logaddexp(*-np.array(out["expert_losses"])))
    assert mix < 1e-9
    ref = B.SUMMARY["cells"][f"{name}|B{budget}"]["methods"]["SCAP-C"]
    metrics = B.evaluate(cell, seed, prob, out, ref)
    return dict(arm=arm, cell=cell, mode=mode, seed=seed, problem=name, budget=budget,
                **metrics, **end, splits_G=end["splits"][2], cross=out["cross_site_var_updates"],
                pair_checks=len(drifts), nonzero_drift=sum(x != 0 for x in drifts),
                max_other_variance_l1=max(drifts, default=0.), unique=out["n_unique"],
                pairs=out["n_fresh_pairs"], kg_flips=out["kg_flips"], axes=out["variance_axes"],
                repeat_calls=sum(a["cost"] for a in actions if a["kind"] == "repeat"),
                blocks=dict(Counter(a["kind"]+str(a["cost"]) for a in actions)),
                wall_sec=out["wall_time_sec"], min_gap=min(gaps), plans=len(gaps), mix_error=mix)


def save(data):
    OUTPUT.write_text(json.dumps(data, indent=1, default=lambda x: x.tolist(), allow_nan=False)+"\n",
                      encoding="utf8")


def identity(row):
    return tuple(row[k] for k in ("arm", "cell", "mode", "seed"))


def tasks(arms, cells):
    return [t[:4] for t in B.tasks(arms, cells)]


def execute(pool, work, data):
    done = {identity(row) for row in data["runs"]}
    jobs = {pool.submit(run, t): t for t in work if t not in done}
    for job in as_completed(jobs):
        row = job.result()
        assert identity(row) == jobs[job]
        data["runs"].append(row)
        save(data)
        print(len(data["runs"]), *jobs[job], f'{row["wall_sec"]:.2f}s', flush=True)


def summarize(data, arm, cells):
    s = {LABEL[c]: B.cell_summary(data, arm, c) for c in cells}
    if 4 in cells:
        null = s[LABEL[4]]
        null["Full"]["total_splits"] = sum(sum(r["splits"]) for r in B.panel(data, arm, 4))
        null["checks"]["zero_splits"] = null["Full"]["total_splits"] == 0
        null["pass"] = all(null["checks"].values())
    out = dict(cells=s, passes=sum(x["pass"] for x in s.values()),
               utility=mean(x["Full"]["u_cov"] for x in s.values()),
               positive_cells=sum(x["contrast"]["mean"] > 0 for x in s.values() if "contrast" in x))
    if len(cells) == 6:
        pooled = B.paired([mean(z) for z in zip(*(B.contrast(data, arm, c) for c in HET))])
        splits = sum(s[LABEL[c]]["Full"]["splits_G"] for c in HD)
        checks = dict(positive_mean=pooled["mean"] > 0, positive_min_loso=pooled["min_loso"] > 0,
                      zero_cross=all(s[LABEL[c]]["NoCross"]["max_cross"] == 0 for c in HET),
                      hd_constraint_split=splits >= 1)
        out.update(pooled=pooled, hd_splits=splits, global_checks=checks,
                   gate_a=out["passes"] == 6 and all(checks.values()))
    return out


def ranking(scores):
    return sorted(scores, key=lambda a: tuple(scores[a][k] for k in ("passes", "utility", "positive_cells")),
                  reverse=True)


def stage_one(pool, data):
    execute(pool, tasks(ARMS, FIRST), data)
    scores = data["stage1"] = {a: summarize(data, a, FIRST) for a in ARMS}
    order = data["stage1_order"] = ranking(scores)
    data["advanced"] = [a for i, a in enumerate(order) if i < 2 or scores[a]["passes"] >= 2]
    save(data)
    print("Stage 1", order, "advance", data["advanced"], flush=True)


def line_counts(arm):
    names = ("runner.py", "acquisition_report.py", "variance_event.py", "mean_proposals.py", "__init__.py")
    old = {n: len((CORE/n).read_bytes().splitlines()) for n in names}
    changes = {Path(m.__file__).name: len(src.splitlines()) for m, src in sources(arm).items()}
    new = {**old, **changes}
    raw = sum(old.values()) - 4 + 1 + 1 + len(inspect.getsource(B.ownership_area).splitlines()) + 1
    return dict(base=old, proposed=new, before_blank_collapse=raw, total=sum(new.values()),
                within_limit=sum(new.values()) <= 1100)


def invariance(arm):
    """Experiment A's independent fixed-action pair intervention on the adaptive control."""
    p = B.build_synthetic_suite()[CELLS[4][0]]
    first = runner.Schedule(p, 46, False, np.random.default_rng([100, 0])).next(0, None)[0]
    def force(policy, a, *args):
        return first, 2 if a.n.sum() == 30 else 1, {}
    def replay(spread):
        r = configure(arm)
        box, calls, end = runner.BlackBoxProblem(p), iter(range(46)), {}
        def simulate(x, rng):
            t = next(calls)
            center = -10. if np.array_equal(x, first) else -2.
            d = (-1., 0., 1.)[t%3] if t < 18 else 0.
            if t in (30, 31):
                d = (spread, -spread)[t-30]
            return np.array([.3, .5, center+d])
        def report(a, model, var, event):
            end.update(a=a, event=event)
            return acq.report(a, model, var, event)
        box.simulate = simulate
        r["Policy"].choose = force
        r["report"] = report
        out = r["optimize"](box, 46, "SCAP-C-NoCrossSiteVar", 100)
        return out, end["a"], end["event"]
    lo, a, e = replay(11.)
    hi, b, f = replay(15.)
    actions = list(zip(lo["actions"], hi["actions"], strict=True))
    reports = list(zip(lo["report_inputs"][31:], hi["report_inputs"][31:], strict=True))
    pair = lo["actions"][18]
    bits = lambda row: [int(y[2] > p.tau_e) for y in row["y"]]
    checks = dict(
        intervention=a.S[0, 2] != b.S[0, 2] and pair["cost"] == 2 and bits(pair) == [1, 0],
        archive=all(np.array_equal(getattr(a, k), getattr(b, k)) for k in ("x_int", "n", "ybar", "E")),
        actions=all(l["x"] == h["x"] and bits(l) == bits(h) for l, h in actions),
        forecasts=all(l["feature"] == h["feature"] and l["forecast"] == h["forecast"] for l, h in actions),
        other_probabilities=all(np.array_equal(l[1:], h[1:]) for (_, l), (_, h) in reports),
        losses=np.array_equal(e.loss, f.loss) and e.mix_loss == f.mix_loss,
        adaptive=pair["forecast"][0] <= p.alpha and e.odds == f.odds > 1 and e.q == f.q)
    return dict(checks=checks, passed=all(checks.values()), seed=100, budget=46, spreads=[11, 15],
                target_S=[a.S[0, 2], b.S[0, 2]], pair_bits=bits(pair), odds=e.odds,
                reports=len(reports), subsequent_forecasts=len(actions[19:]), q=e.q, mix_loss=e.mix_loss)


def partition(data, arm):
    rows, cells = [], {}
    for c in HD:
        full, control = (B.panel(data, arm, c, m) for m in ("Full", "NoSplit"))
        deltas = []
        for r, s in zip(full, control):
            dp = r["u_cov"]-s["u_cov"]
            deltas.append(dp)
            rows.append(dict(cell=LABEL[c], seed=r["seed"], splits=r["splits"],
                             full=r["u_cov"], unsplit=s["u_cov"], D_P=dp,
                             slopes=s["slope_counts"], unsplit_splits=s["splits"]))
        cells[LABEL[c]] = B.paired(deltas)
    groups = {}
    for name, test in (("any split", lambda x: any(x)), ("no split", lambda x: not any(x)),
                       ("G split", lambda x: x[2]), ("no G split", lambda x: not x[2])):
        values = [r["D_P"] for r in rows if test(r["splits"])]
        groups[name] = dict(n=len(values), mean=mean(values) if values else None,
                            nonzero=sum(v != 0 for v in values))
    pooled = B.paired([mean(z) for z in zip(*(x["by_seed"] for x in cells.values()))])
    return dict(arm=arm, rows=rows, cells=cells, groups=groups, pooled=pooled,
                zero_splits=not any(any(r["unsplit_splits"]) for r in rows),
                fitted_slopes=all(min(r["slopes"]) > 0 for r in rows))


def complete(pool, data):
    advanced = data["advanced"]
    second = tasks(advanced, NEXT)
    execute(pool, second, data)
    results = data["stage2"] = {a: summarize(data, a, FIRST+NEXT) for a in advanced}
    # Use the specified Stage 1 order to break ties in the six-cell score.
    order = sorted(advanced, key=lambda a: (results[a]["gate_a"], results[a]["passes"]), reverse=True)
    top = data["selected"] = order[0]
    data["final_order"] = order
    data["selection_final"] = "Joint Gate A, then six-cell pass count, then the Stage 1 order."
    print("Six-cell order", order, "NoSplit", top, flush=True)
    save(data)
    replay = [(top, c, "NoSplit", seed) for c in HD for seed in SEEDS]
    execute(pool, replay, data)
    rows = data["runs"]
    expected = tasks(ARMS, FIRST) + second + replay
    assert Counter(map(identity, rows)) == Counter(expected)
    rows.sort(key=identity)
    data["partition"] = partition(data, top)
    prior = json.loads(B.OUTPUT.read_bytes())
    data["references"] = {a: summarize(prior, a, FIRST+NEXT) for a in REFERENCES}
    data["reference_file"] = "../exp_b_ownership_ablation/exp_b_results.json"
    data["hv_divisors"] = prior["hv_divisors"]
    assert prior["selected"] == ARMS["P2_O1_exact"]
    p2 = results.get("P2_O1_exact", data["stage1"]["P2_O1_exact"])
    data["pruning"] = {}
    for label in p2["cells"]:
        c = LABEL.index(label)
        pairs = list(zip(B.panel(data, "P2_O1_exact", c), B.panel(prior, "CombinedAdaptive", c)))
        data["pruning"][label] = {k: mean(x[k]-y[k] for x, y in pairs)
                                  for k in ("u_cov", "arch", "hv_disp", "cvr", "unique", "kg_flips")
                                  if pairs[0][0][k] is not None}
    controls = [r for r in rows if r["mode"] == "NoCross"]
    data["checks"] = dict(complete=len(rows), stage1=100, stage2=len(second), nosplit=len(replay),
                          plans=sum(r["plans"] for r in rows), min_gap=min(r["min_gap"] for r in rows),
                          control_runs=len(controls), max_cross=max(r["cross"] for r in controls),
                          control_pairs=sum(r["pair_checks"] for r in controls),
                          nonzero_drift=sum(r["nonzero_drift"] for r in controls),
                          max_other_variance_l1=max(r["max_other_variance_l1"] for r in controls),
                          intervention=invariance(top), loc=line_counts(top))
    save(data)
    (HERE/"exp_c_report.md").write_text(report_text(data), encoding="utf8")
    print("Completed", len(rows), "Gate A", results[top]["gate_a"], flush=True)


def missed(c, z, individual=False):
    """Describe the actual failed conditions. Count criteria are evaluated over five seeds."""
    items = []
    def lower(key, title, limit, positive=False):
        value = z[key]
        if value < limit or (positive and value == limit):
            op = "≤" if positive else "<"
            items.append(f"{title} {value} {op} {limit}")
    if c in HD:
        lower("arch", "Arch", .980 if c == 2 else .955)
    if c in (0, 2, 3, 4):
        limit = .25 if c == 0 else .10
        if z["cvr"] > limit:
            items.append(f"CVR {z['cvr']} > {limit}")
    if c == 1:
        lower("hv_disp", "HVr", .960)
        if individual and not z["dual"]:
            items.append("single or no island")
        if not individual and z["dual"] < 4:
            items.append(f"dual {z['dual']}/5 < 4/5")
    if c == 4:
        splits = sum(z["splits"]) if individual else z["total_splits"]
        if splits:
            items.append(f"{splits} splits")
    if c in (0, 5):
        lower("u_cov", "U", 0 if c == 0 else .15, c == 0)
        minimum = 4 if c == 0 else 5
        if individual and not z["pos_hv"]:
            items.append("empty report" if z["size"] == 0 else "zero HV")
        if not individual and z["pos_hv"] < minimum:
            items.append(f"Pos {z['pos_hv']}/5 < {minimum}/5")
    return ", ".join(items) or None


def report_text(d):
    top, check = d["selected"], d["checks"]
    first, second, refs = d["stage1"], d["stage2"], d["references"]
    order = FIRST+NEXT
    lead, diag = second[top], d["partition"]
    names = dict(Base="Base", Adaptive="R3.1 Adaptive", CombinedAdaptive="CombinedAdaptive (+F2)")
    def gain(x):
        return ("+" if x > 0 else "")+str(x)
    def score_row(a, x):
        cells = x["cells"]
        marks = [B.verdict(cells[LABEL[c]]["pass"]) if LABEL[c] in cells else None for c in order]
        n = marks[:3].count("PASS")
        joint = x.get("pooled", {})
        return [names.get(a, a), f"{n}/3", *marks, f'{x["passes"]}/6' if joint else None,
                joint.get("mean"), joint.get("min_loso"), x.get("hd_splits"),
                B.verdict(x["gate_a"]) if joint else "Eliminated"]
    def change(x):
        return f'{gain(x["mean"])} (minimum LOSO {gain(x["min_loso"])})'
    lines = ["# Round 24C · Pruned SCAP-C", "",
             f"**{top} cleared {lead['passes']}/6 cells. Gate A {B.verdict(lead['gate_a'])}.** "
             f"Pooled Full − NoCross was {change(lead['pooled'])}. "
             f"Full − NoSplit across the two HD cells was {change(diag['pooled'])}.", ""]
    misses = []
    for c in order:
        x = lead["cells"][LABEL[c]]
        issue = missed(c, x["Full"])
        assert bool(issue) == (not x["pass"])
        if issue:
            misses.append(f"{LABEL[c]} failed on {issue}.")
    if misses:
        lines.extend([" ".join(misses), ""])
    old = refs["CombinedAdaptive"]
    changed = {flag: [LABEL[c] for c in order if lead["cells"][LABEL[c]]["pass"] == flag
                      and old["cells"][LABEL[c]]["pass"] != flag] for flag in (True, False)}
    if changed[True] and changed[False]:
        lines.extend([f"Relative to CombinedAdaptive ({old['passes']}/6), {top} gained "
                      +", ".join(changed[True])+" and lost "+" and ".join(changed[False])+". "
                      f"The pooled utility gain was positive on {lead['pooled']['positive']}/5 seed averages. "
                      "The pruned screen failed to improve the six-cell score.", ""])
    failed = [k.replace("_", " ") for k, ok in lead["global_checks"].items() if not ok]
    if failed:
        lines.extend(["Failed joint requirements include "+", ".join(failed)+".", ""])
    lines.append("## Gate A scorecard")
    B.table(lines, ["Arm", "Stage 1", *[LABEL[c] for c in order], "Cells", "Pooled ΔU",
                    "Min LOSO", "HD G-splits", "Gate A"],
            [score_row(a, x) for a, x in refs.items()]+[score_row(a, second.get(a, first[a])) for a in ARMS])
    lines.extend(["The first three rows use the local Experiment B histories. Dashes mark unrun cells or "
                  "inapplicable metrics. Joint passage requires six cells, positive pooled ΔU and minimum "
                  "LOSO, zero NoCross updates and at least one HD constraint split. "
                  "Pooling averages Nonlin, Spectral and Microgrid within seed. Each deletion removes "
                  "one seed from all three cells.", "",
                  "Stage 1 ranked candidates by cells passed, then equal-cell mean Full U_cov, then the count "
                  "of positive paired cell means. The top two and all candidates passing at least two cells "
                  "advanced. Final selection used joint passage, then six-cell count, then Stage 1 rank."])
    B.table(lines, ["Rank", "Candidate", "Ownership", "Scale", "Passes", "Mean U_cov", "Positive ΔU", "Advance"],
            [[i, a, *B.OWN[ARMS[a]], f"{first[a]['passes']}/3", first[a]["utility"],
              f"{first[a]['positive_cells']}/2", "Yes" if a in second else "No"]
             for i, a in enumerate(d["stage1_order"], 1)])
    lines.extend(["All candidates use the paid p × added HV ranking, frozen elementary-cell weights "
                  "and adaptive odds at the original 0.75 threshold. R3 compares opening and repeating "
                  "at the same block size. Its exchanges still count as KG flips. The greedy plan omits "
                  "the initial reordering.", "", "## Effect of removing the two-single challenger", "",
                  "Only P2 has the same ownership and scale as CombinedAdaptive. Entries below are "
                  "P2 Full minus CombinedAdaptive Full on the same five seeds."])
    B.table(lines, ["Cell", "ΔU_cov", "ΔHV or HVr", "ΔArch", "ΔCVR", "ΔUnique", "ΔKG flips"],
            [[label, *[z.get(k) for k in ("u_cov", "hv_disp", "arch", "cvr", "unique", "kg_flips")]]
             for label, z in d["pruning"].items()])
    p2 = first["P2_O1_exact"]["cells"]
    grid, rz = p2["Microgrid"]["Full"], p2["RZDT2"]["Full"]
    if all(d["pruning"][label][k] > 0 for label in ("Nonlin", "Microgrid") for k in ("unique", "kg_flips")):
        lines.extend(["P2 visited more distinct sites on both Nonlin and Microgrid while making more KG "
                      "exchanges. The increase in exploration therefore cannot be attributed to a reduction "
                      "in the number of exchanges.", ""])
    bad_grid = [f"{r['seed']} ({'empty' if not r['size'] else 'zero feasible HV'})"
                for r in B.panel(d, "P2_O1_exact", 0) if not r["pos_hv"]]
    lost = [str(r["seed"]) for r in B.panel(d, "P2_O1_exact", 1) if not r["dual"]]
    lines.extend([f"Microgrid served {grid['pos_hv']}/5, with CVR {grid['cvr']}. "
                  + ("Failures occurred on "+", ".join(bad_grid)+". " if bad_grid else "")
                  + f"RZDT2 archive HVr was {rz['arch']}, yet report HVr was {rz['hv_disp']}. "
                  + ("Dual service failed on seeds "+", ".join(lost)+"." if lost else "Dual service held on all seeds."), ""])
    lines.extend(["## Stage 1 · Decisive cells", "",
                  "Each row averages seeds 100–104 except for positive HV reports, dual-island reports "
                  "and constraint splits, which are totals. HV is physical for engineering cases. "
                  "Synthetic report and feasible archive HVr use Experiment B's divisors. "
                  "Pairs include mandatory pairs. Repeats count discretionary repeat calls. "
                  "Seconds are mean optimizer wall time. ΔU is paired Full − NoCross. Decisions use "
                  "unrounded Full values.", "",
                  "The six cells are "+", ".join(f"{CELLS[c][0]} (B={CELLS[c][1]})" for c in order)+"."])
    metrics = ("u_cov", "hv_disp", "arch", "cvr", "pos_hv", "dual", "splits_G", "pairs",
               "unique", "repeat_calls", "kg_flips", "wall_sec")
    columns = ["U_cov", "HV or HVr", "Arch", "CVR", "Pos", "Dual", "G-splits", "Pairs", "Unique",
               "Repeats", "KG_flips", "Seconds"]
    def stage_table(scores, cells):
        rows = []
        for c in cells:
            for a, result in scores.items():
                x = result["cells"][LABEL[c]]
                for m in ("Full", "NoCross"):
                    if m in x:
                        z = x[m]
                        delta = x.get("contrast", {}) if m == "Full" else {}
                        rows.append([LABEL[c], a, m, *[z[k] if k != "wall_sec" else f'{z[k]:.2f}' for k in metrics],
                                     delta.get("mean"), delta.get("min_loso"), B.verdict(x["pass"]) if m == "Full" else None])
        B.table(lines, ["Cell", "Arm", "Mode", *columns, "Full − NoCross", "Min LOSO", "Cell"], rows)
    stage_table(first, FIRST)
    lines.append("## Stage 2 · Remaining cells")
    stage_table(second, NEXT)
    rz_row = max(B.panel(d, top, 1), key=lambda r: r["arch"]-r["hv_disp"])
    lines.extend([f"The largest RZDT2 gap for {top} occurred on seed {rz_row['seed']}. "
                  f"Feasible archive HVr reached {rz_row['arch']}, while the final report captured "
                  f"{rz_row['hv_disp']}. The report covered both islands on "
                  f"{lead['cells']['RZDT2']['Full']['dual']}/5 seeds.", ""])
    lines.extend([f"## {top} by seed", "",
                  "These are Full runs. The last column flags individual values outside the cell targets. "
                  "Passage depends on the five-seed means and service counts."])
    rows = []
    for c in order:
        x = lead["cells"][LABEL[c]]
        gaps = x.get("contrast", {}).get("by_seed", [None]*5)
        for r, delta in zip(B.panel(d, top, c), gaps):
            rows.append([LABEL[c], r["seed"], r["size"],
                         *[r[k] if k != "wall_sec" else f'{r[k]:.2f}' for k in metrics],
                         delta, missed(c, r, True)])
    B.table(lines, ["Cell", "Seed", "Size", *columns, "Full − NoCross", "Below target or adverse"], rows)
    lines.extend(["## Matched partition effect", "",
                  "NoSplit disables only Variance._screen. Axis nomination and global linear slopes remain "
                  "active. Split and slope counts are ordered by objective 1, objective 2 and constraint. "
                  "D_P equals Full U_cov minus NoSplit U_cov."])
    control_rows = []
    for c in HD:
        group = B.panel(d, top, c, "NoSplit")
        z = {k: B.avg(group, k) for k in metrics if k != "dual"}
        z.update(dual=None, pos_hv=sum(r["pos_hv"] for r in group), splits_G=sum(r["splits_G"] for r in group))
        control_rows.append([LABEL[c], *[z[k] if k != "wall_sec" else f'{z[k]:.2f}' for k in metrics]])
    B.table(lines, ["NoSplit", *columns], control_rows)
    B.table(lines, ["Cell", "Seed", "Full splits", "NoSplit slopes", "Full", "NoSplit", "D_P"],
            [[r["cell"], r["seed"], "/".join(map(str, r["splits"])), "/".join(map(str, r["slopes"])),
              r["full"], r["unsplit"], r["D_P"]] for r in diag["rows"]])
    B.table(lines, ["HD cell", "Mean D_P", "Minimum LOSO", "Positive seeds"],
            [[k, x["mean"], x["min_loso"], x["positive"]] for k, x in
             {**diag["cells"], "Equal-cell mean": diag["pooled"]}.items()])
    B.table(lines, ["Full histories", "Runs", "Nonzero D_P", "Mean D_P"],
            [[k, x["n"], x["nonzero"], x["mean"]] for k, x in diag["groups"].items()])
    biggest = max(diag["rows"], key=lambda r: abs(r["D_P"]))
    stable = diag["groups"]["no split"]
    lines.extend([f"The largest absolute change was on {biggest['cell']} seed {biggest['seed']} "
                  f"({gain(biggest['D_P'])}). Utility changed on {stable['nonzero']}/{stable['n']} "
                  "histories without a Full split. "
                  f"Zero splits in all NoSplit runs **{B.verdict(diag['zero_splits'])}**. "
                  f"Slopes fitted in every channel **{B.verdict(diag['fitted_slopes'])}**.", ""])
    lines.extend(["## Control invariance and implementation", ""])
    test, loc = check["intervention"], check["loc"]
    lines.extend([f"The maximum cross count was {check['max_cross']} over {check['control_runs']} NoCross "
                  f"runs. The off-site L1 variance change before rescreening was nonzero in "
                  f"{check['nonzero_drift']}/{check['control_pairs']:,} discretionary pairs "
                  f"(maximum {check['max_other_variance_l1']}).", "",
                  f"Fixed-action intervention **{B.verdict(test['passed'])}**. On the separate seed-100 "
                  f"46-call control, pair spread changed from 11 to 15 with a fixed mean and bits [1, 0]. "
                  f"Target S changed from {test['target_S'][0]} to {test['target_S'][1]}. "
                  f"Exact comparisons covered {test['reports']} post-pair off-site probability vectors, "
                  f"{test['subsequent_forecasts']} subsequent forecasts, archive means and counts, "
                  "event odds, critical value and losses.", "",
                  f"**Projected core {loc['total']}/1,100 physical lines.** "
                  +", ".join(f"{n} {v}" for n, v in loc["proposed"].items())+". "
                  f"The in-memory sources include the complete ownership function and collapse doubled "
                  f"blank lines in the three modified modules ({loc['before_blank_collapse']} lines before "
                  "formatting).", "",
                  f"Run `python -B run_exp_c.py` here. The {check['complete']} optimization histories comprise "
                  f"{check['stage1']} Stage 1, {check['stage2']} Stage 2 and {check['nosplit']} matched "
                  "NoSplit runs with five local workers and one numerical thread each. Engineering reports "
                  "use the same 1,000-draw terminal evaluation banks as Experiment B.", "",
                  "## Limitations", "",
                  "Selection and evaluation share five development seeds. The two-cell partition estimate "
                  "includes zero-split histories. Split subgroups are descriptive because split acceptance "
                  "depends on the trajectory. Comparisons use Experiment B's local reruns throughout. "
                  "Some historical server trajectories differed from those reruns."])
    return "\n".join(lines)+"\n"


def main():
    data = json.loads(OUTPUT.read_bytes()) if OUTPUT.exists() else dict(
        runs=[], seeds=SEEDS, cells=CELLS, candidates={a: B.OWN[k] for a, k in ARMS.items()},
        selection=RANK, workers=5, threads={k: os.environ[k] for k in THREADS},
        versions=dict(python=sys.version, numpy=np.__version__, scipy=B.scipy.__version__))
    with ProcessPoolExecutor(max_workers=5) as pool:
        stage_one(pool, data)
        if "--stage1" not in sys.argv:
            complete(pool, data)


if __name__ == "__main__":
    main()
