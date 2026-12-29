"""Round 26 local screen and conditional Gate A. Run with python -B run_part2_contq.py."""
import os
import sys

sys.dont_write_bytecode = True
THREADS = ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS")
for key in THREADS + ("PYTHONDONTWRITEBYTECODE",):
    os.environ[key] = "1"

import json
import platform
from concurrent.futures import ProcessPoolExecutor, as_completed
from hashlib import sha256
from pathlib import Path
from statistics import mean
from textwrap import indent

import numpy as np
import scipy

HERE = Path(__file__).resolve().parent
R25 = HERE.parents[1] / "batch_025_scap_hetkg_r3_2_dp_access_learning_allocation"
ARCHIVE = R25 / "attachments/SCAP_Round25_Evidence_extracted/rows25"
sys.path.insert(0, str(R25 / "exp_dp_r2_refinement"))
import run_dp4c_64anti as ref
from run_dp4c_64anti import B, C, CELLS, LABEL, HD, HET, acq, runner, variance_event
from s_hetmoo_scap import mean_proposals

ARM = "ContQ_HalfHorizon"
RESULTS = HERE / "part2_contq_results.json"
REPORT = HERE / "part2_contq_report.md"
SEEDS = tuple(range(100, 105))
SCREEN = (5, 1)
FILES = ("runner.py", "acquisition_report.py", "variance_event.py", "mean_proposals.py", "__init__.py")


def sources_contq():
    """Specialize c64 in memory. Use a single greedy loop for all three plans."""
    src = ref.sources_64()
    a = src[acq]

    def swap(old, new):
        nonlocal a
        assert a.count(old) == 1, old
        a = a.replace(old, new)

    swap("def revelation(f, p, paid, scope):", "def revelation(f, p, paid, scope, X):")
    # Inline c64's only call to share(r, scope), preserving the ownership mask.
    a = a[:a.index("    def share(")] + """    valid = cover & scope[:, None, None]
    best = np.where(valid, r, 0.).max(0)
    won = valid & (r >= best-1e-12)
    info = np.einsum("ijk,ijk,jk->i", won, r, area/np.maximum(1, won.sum(0)))
""" + a[a.index("    return info, sol.value"):]
    swap("    return info, sol.value", """    u, ids = p[paid], np.flatnonzero(paid)
    win = inside(f[paid], np.maximum(u, np.eye(len(u)))) if len(u) else u
    prize = np.where(selected[paid], 0., win - sol.value)
    label = None
    if prize.max(initial=0.) > 1e-12:
        label = int(ids[min(range(len(u)), key=lambda j: (-prize[j], tuple(X[ids[j]])))])
    return info, sol.value, label""")
    swap("rng, p, local_only=False):", "rng, p, X, local_only=False):")
    swap("tangent, rng, prob_f, var.local_only)", "tangent, rng, prob_f, X, var.local_only)")
    swap("info, self.base = revelation(f, p, paid, np.ones_like(paid))",
         "info, self.base, self.label = revelation(f, p, paid, np.ones_like(paid), X)")

    # Keep the original gradient bound on the unrestricted-prefix path only.
    m, limits, init, loop, select, update, gap, kg = [a.index(s) for s in (
        "        M, L, m =", "        if repeats_only and", "        left, plan, opened =",
        "        while left:", "            if left >= 2", "            M -=",
        "        g = self.gradient(plan)", "    def kg(")]
    a = (a[:m] + a[limits:init] +
         "        m, plan = self.m, self.complete(H, (), openings_only, repeats_only)\n" +
         a[gap:kg] + "    def complete(self, H, prefix, openings_only=False, repeats_only=False):\n" +
         a[m:limits] + a[init:loop] + """        while left:
            if len(plan) < len(prefix):
                h = prefix[len(plan)]
            else:
""" + indent(a[loop:select].split("\n", 1)[1], "    ") + """                h = m+j if left >= 2 and pairs[j] > gains[i] else i
            i, r = h % m, 1 + (h >= m)
            if r == 2:
                L -= np.outer(L[i], L[i])/(2+L[i, i])
            plan.append(h)
""" + a[update:gap] + "        return plan\n" + a[kg:])
    # Leave the short comparison, its nominees and its draw order intact.
    pos = a.index("    def compare(")
    a = a[:pos] + """    def continuation(self, a, H, cont_rng):
        m = self.m
        if H < 2 or self.label is None or (b := m + self.label) == a:
            return a, None, False
        na = self.complete(H, [a])
        nb = self.complete(H, [b] * max(1, H // 4))
        if np.array_equal(np.bincount(na, minlength=2*m), np.bincount(nb, minlength=2*m)):
            return a, 0.0, True
        z = cont_rng.standard_normal((32, m))
        nc = np.vstack([z, -z])
        delta = float((self.kg(nb, nc, 0.0) - self.kg(na, nc, 0.0)).mean())
        return (b if delta > 1e-12 else a), delta, False
""" + a[pos:]
    swap("        self.rng, self.interval,", "        self.cont = rng.spawn(1)[0]\n        self.rng, self.interval,")
    swap("            current = opt.base\n", "")
    swap("""            plan, gains, flip = opt.compare(plan, rng, current, X, H)
            diag.update(kg=gains, kg_flip=bool(flip))""",
         """            short, gains, _ = opt.compare(plan, rng, opt.base, X, H)
            h, delta, degen = opt.continuation(short[0], H, self.cont)
            diag.update(kg=gains, kg_flip=h != plan[0], cont_delta=delta, cont_degen=degen, cont_flip=h != short[0])
            plan = [h]""")
    src[acq] = a
    src[mean_proposals] = ref.D.compact(Path(mean_proposals.__file__).read_text("utf8"))
    return src


def manifest(src):
    files = {n: (C.CORE / n).read_bytes() for n in FILES}
    files.update({Path(m.__file__).name: s.encode() for m, s in src.items()})
    assert set(files) == set(FILES)
    for name, body in files.items():
        compile(body, name, "exec")
    loc = {n: len(body.splitlines()) for n, body in files.items()}
    manifest_text = "".join(f"s_hetmoo_scap/{n}:{sha256(files[n]).hexdigest()}\n" for n in sorted(files))
    return loc, sha256(manifest_text.encode()).hexdigest()


def configure(arm, unsplit=False):
    assert arm == ARM
    scopes = {}
    for mod, source in sources_contq().items():
        scope = scopes[mod] = vars(mod).copy()
        exec(compile(source, mod.__file__, "exec"), scope)
    r, v, aq, mp = (scopes[m] for m in (runner, variance_event, acq, mean_proposals))
    aq.update({k: mp[k] for k in ("initial_design", "structural", "proposals")})
    v["_matern"] = mp["_matern"]
    if unsplit:
        v["Variance"]._screen = lambda *args: None
    r.update(Policy=aq["Policy"], Schedule=aq["Schedule"], report=aq["report"],
             Archive=mp["Archive"], MeanModel=mp["MeanModel"], Event=v["Event"], Variance=v["Variance"])
    return r


def preflight():
    r = configure(ARM)
    Policy = r["Policy"]
    aq = Policy.choose.__globals__
    Plan = aq["Plan"]
    empty = aq["revelation"](np.full((3, 2), .3), np.full(3, .5), np.zeros(3, bool),
                             np.ones(3, bool), np.arange(3)[:, None])
    assert empty[2] is None

    # Equal upside, reverse coordinate order. Both prefixes give the same two pairs.
    rng = np.random.default_rng([100, 1])
    policy = Policy(rng)
    twin = np.random.default_rng([100, 1])
    assert policy.rng is rng and policy.cont is not rng and rng.bit_generator.state == twin.bit_generator.state
    assert policy.cont.bit_generator.state == twin.spawn(1)[0].bit_generator.state
    opt = Plan(np.tile([.2, .3], (2, 1)), np.ones(2, bool), np.zeros(2), np.ones(2),
               1e-6*np.eye(2), np.eye(2), np.ones(2), rng, np.full(2, .5), np.array([[2], [1]]))
    na, nb = opt.complete(4, [2]), opt.complete(4, [3])
    assert opt.label == 1 and na == [2, 3] and nb == [3, 2]
    before = policy.cont.bit_generator.state
    h, delta, degen = opt.continuation(2, 4, policy.cont)
    assert degen and delta == 0.0 and h == 2 and before == policy.cont.bit_generator.state

    C.configure = configure
    iv = C.invariance(ARM)
    assert iv["passed"], iv

    # Check every plan and both streams during the single B=46 smoke history.
    counts = dict(plans=0, forced=0, decisions=0, draw_blocks=0)
    child = np.random.default_rng([100, 1]).spawn(1)[0]
    complete, compare, continuation = Plan.complete, Plan.compare, Plan.continuation
    choose, proposals, init = Policy.choose, aq["proposals"], Plan.__init__
    live = None

    def observe(self, *args):
        nonlocal live
        live = self
        result = choose(self, *args)
        assert self.cont.bit_generator.state == child.bit_generator.state
        return result

    def slate(*args):
        assert args[4] is live.rng
        return proposals(*args)

    def discover(self, *args):
        assert args[7] is live.rng
        init(self, *args)

    def price(self, plan, rng, incumbent, X, H):
        assert rng is live.rng
        return compare(self, plan, rng, incumbent, X, H)

    def checked(self, H, prefix, *args):
        plan = complete(self, H, prefix, *args)
        assert sum(1 + (h >= self.m) for h in plan) == H
        assert plan[:len(prefix)] == list(prefix)
        counts["plans"] += 1
        counts["forced"] += int(bool(prefix))
        return plan

    def isolated(self, a, H, cont_rng):
        assert cont_rng is live.cont and cont_rng is not live.rng
        assert cont_rng.bit_generator.state == child.bit_generator.state
        state = live.rng.bit_generator.state
        h, d, tie = continuation(self, a, H, cont_rng)
        assert live.rng.bit_generator.state == state
        counts["decisions"] += 1
        if d is not None and not tie:
            child.standard_normal((32, self.m))
            counts["draw_blocks"] += 1
        assert h == (self.m + self.label if d is not None and d > 1e-12 else a)
        return h, d, tie

    Policy.choose, aq["proposals"], Plan.__init__ = observe, slate, discover
    Plan.complete, Plan.compare, Plan.continuation = checked, price, isolated
    out = r["optimize"](ref.D.problem(1), 46, "SCAP-C", 100)
    assert out["total_evals"] == 46 and counts["draw_blocks"] > 0
    assert counts["plans"] == counts["decisions"] + counts["forced"]
    return dict(empty_label=empty[2], tie_label=opt.label, degenerate_plans=[na, nb], delta=delta,
                retained=h, rng_isolated=True, smoke=dict(cell=1, seed=100, budget=46, **counts)), iv


def tasks(cells, mode="Full"):
    return [(ARM, c, mode, s) for c in cells for s in SEEDS]


PART2 = tasks(SCREEN)
PART3 = tasks((0, 2, 3, 4)) + tasks(HET, "NoCross") + tasks(HD, "NoSplit")


def run_one(task):
    arm, cell, mode, seed = task
    assert task in PART2 + PART3
    r = configure(arm, mode == "NoSplit")
    optimize = r["optimize"]
    audit, extra = {}, {}

    def observe(*args):
        out = optimize(*args)
        actions = out["actions"]
        optional = [a for a in actions if "kg" in a]
        flips = [a for a in optional if a["cont_flip"]]
        assert all(a["kind"] == "repeat" and a["cost"] == 2 for a in flips)
        audit.update(decisions=len(optional), fallback=sum(max(a["kg"]) < 1e-12 for a in optional),
                     cont_checked=sum(a["cont_delta"] is not None for a in optional),
                     cont_degen=sum(a["cont_degen"] for a in optional), cont_flips=len(flips),
                     first_flip_at=flips[0]["step"] if flips else None, unique_sites=out["n_unique"],
                     repeat_calls=sum(a["cost"] for a in actions if a["kind"] == "repeat"))
        if cell in HD and mode in ("Full", "NoSplit") and not out["n_splits_accepted"]:
            extra["action_path"] = [[a["x"], a["cost"]] for a in actions]
        if cell in SCREEN:
            p = out["report_inputs"][-1][1]
            audit.update(eligible=int((p >= .75).sum()), max_p=float(p.max()))
            if cell == 1:
                # Post-run evidence only. RZDT2's first objective is the normalized first coordinate.
                sites = np.asarray(list(dict.fromkeys(tuple(a["x"]) for a in actions)))
                left = args[0].normalize(sites)[:, 0] < .5
                assert len(left) == len(p)
                audit.update(left_eligible=int((p[left] >= .75).sum()),
                             left_reported=sum(x[0] < 50 for x in out["recommended_x"]),
                             left_flips=sum(a["x"][0] < 50 for a in flips),
                             origin_p=next((float(y) for x, y in zip(sites, p) if not x.any()), None))
        return out

    r["optimize"] = observe
    C.configure = lambda arm, unsplit=False: r
    row = C.run(task)
    assert row["plans"] == audit["decisions"] and row["repeat_calls"] == audit["repeat_calls"]
    return dict(row, audit=audit, **extra)


def screen(data, arm=ARM):
    cells = {}
    for c in SCREEN:
        rows = B.panel(data, arm, c)
        x = B.cell_summary(data, arm, c)
        x["audit"] = {k: sum(r["audit"][k] for r in rows) for k in rows[0]["audit"]
                      if k in ("decisions", "fallback", "cont_checked", "cont_degen", "cont_flips")}
        cells[LABEL[c]] = x
    return dict(cells=cells, passes=sum(x["pass"] for x in cells.values()))


def gate(data, arm):
    result = C.summarize(data, arm, tuple(range(6)))
    split = C.partition(data, arm)
    dx = {LABEL[c]: result["cells"][LABEL[c]]["contrast"] for c in HET}
    dp = dict(split["cells"], pooled=split["pooled"])
    for x in dp.values():
        total = sum(x["by_seed"])
        x["s104_share"] = x["by_seed"][-1] / total if total else None
    controls = [r for r in data["runs"] if r["mode"] == "NoCross"]
    drift = dict(pair_checks=sum(r["pair_checks"] for r in controls),
                 cross=sum(r["cross"] for r in controls),
                 nonzero=sum(r["nonzero_drift"] for r in controls),
                 max_l1=max(r["max_other_variance_l1"] for r in controls))
    paths = []
    for c in HD:
        full, ctrl = (B.panel(data, arm, c, m) for m in ("Full", "NoSplit"))
        for f, n in zip(full, ctrl, strict=True):
            if not any(f["splits"]):
                same = f["action_path"] == n["action_path"] if arm == ARM else None
                paths.append(dict(cell=LABEL[c], seed=f["seed"], same_path=same,
                                  same_blocks=f["blocks"] == n["blocks"], delta=f["u_cov"]-n["u_cov"]))
    checks = result["global_checks"]
    checks.update(positive_DP=dp["pooled"]["mean"] > 0 and dp["pooled"]["min_loso"] > 0,
                  zero_drift=drift["nonzero"] == drift["max_l1"] == drift["cross"] == 0,
                  nosplit=split["zero_splits"] and all(r["slopes"] == [4]*3 for r in split["rows"]),
                  identity=all(x["same_path"] is not False and x["same_blocks"] and x["delta"] == 0
                               for x in paths))
    result.update(D_X=dict(dx, pooled=result["pooled"]), D_P=dp, drift=drift, zero_split_paths=paths,
                  gate_a=result["passes"] == 6 and all(checks.values()))
    return result


def baselines():
    local = json.loads(ref.OUTPUT.read_bytes())
    saved = {"c64": local}
    for tag in ("upside64", "c64"):
        rows = []
        for _, c, mode, seed in PART2:
            row = json.loads((ARCHIVE / f"{tag}_{c}_{mode}_{seed}.json").read_bytes())
            assert C.identity(row) == (ref.ARM if tag == "c64" else tag, c, mode, seed)
            rows.append(row)
        saved[tag if tag == "upside64" else "c64_linux"] = dict(runs=rows)
    return saved


def save(data):
    tmp = RESULTS.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=1, allow_nan=False, default=lambda v: v.tolist()) + "\n", "utf8")
    tmp.replace(RESULTS)


def execute(data, work):
    done = {C.identity(r) for r in data["runs"]}
    remaining = [t for t in work if t not in done]
    if not remaining:
        return
    with ProcessPoolExecutor(max_workers=5) as pool:
        jobs = {pool.submit(run_one, t): t for t in remaining}
        for job in as_completed(jobs):
            row = job.result()
            assert C.identity(row) == jobs[job]
            data["runs"].append(row)
            save(data)
            a = row["audit"]
            print(f'{len(data["runs"])} {jobs[job]} U={row["u_cov"]} HV={row["hv_disp"]} '
                  f'flips={a["cont_flips"]}/{a["cont_checked"]} {row["wall_sec"]:.2f}s', flush=True)


def prepare():
    if not __debug__:
        raise RuntimeError("Run without -O so that the verification assertions are enabled.")
    loc, sha = manifest(sources_contq())
    total = sum(loc.values())
    print("Physical LOC", loc, total, "manifest", sha, flush=True)
    assert total <= 1100
    refs = baselines()
    if RESULTS.exists():
        data = json.loads(RESULTS.read_bytes())
        assert data["arm"] == ARM and data["manifest_sha256"] == sha
        assert data["invariance_passed"] and data["unit_checks"]["rng_isolated"]
    else:
        units, iv = preflight()
        print("Unit checks", units, "NoCross", iv, flush=True)
        data = dict(arm=ARM, loc=loc, total_loc=total, manifest_sha256=sha,
                    environment=dict(platform=sys.platform, python=platform.python_version(),
                                     numpy=np.__version__, scipy=scipy.__version__, workers=5,
                                     threads={k: os.environ[k] for k in THREADS}, bytecode=False),
                    unit_checks=units, invariance=iv, invariance_passed=iv["passed"],
                    part2_passed=None, part3_executed=False, summary={}, runs=[])
        save(data)
    return data, refs


def main():
    data, refs = prepare()
    rows = data["runs"]
    done = {C.identity(r) for r in rows}
    assert len(done) == len(rows) and done <= set(PART2 + PART3)
    if done.intersection(PART3):
        assert set(PART2) <= done and screen(data)["passes"] == 2
    execute(data, PART2)
    rows.sort(key=C.identity)
    summary = data["summary"]
    summary["part2"] = s = screen(data)
    summary["references"] = {k: screen(v, "upside64" if k == "upside64" else ref.ARM)
                             for k, v in refs.items()}
    data["part2_passed"] = s["passes"] == 2
    print(f'Part 2 {s["passes"]}/2', flush=True)
    save(data)
    if data["part2_passed"]:
        data["part3_executed"] = True
        save(data)
        execute(data, PART3)
        rows.sort(key=C.identity)
        assert len(rows) == 55 and {C.identity(r) for r in rows} == set(PART2 + PART3)
        summary["gate_a"] = gate(data, ARM)
        summary["c64_gate_a"] = gate(refs["c64"], ref.ARM)
        print("Gate A cells", summary["gate_a"]["passes"], "joint", summary["gate_a"]["gate_a"])
        save(data)
    else:
        assert len(rows) == 10 and not data["part3_executed"]
        print("STOP. No Part 3 tasks submitted.", flush=True)
    REPORT.write_text(report(data, refs), "utf8")


def table(lines, headers, rows):
    def line(row):
        return "| " + " | ".join("—" if x is None else str(x) for x in row) + " |"
    lines.extend(["", line(headers), line(["---"]*len(headers)), *map(line, rows), ""])


def fmt(x):
    return f"{x:.6f}" if x is not None else None


def verdict(flag):
    return "PASS" if flag else "FAIL"


def gate_report(lines, summary):
    g, ref_g = summary["gate_a"], summary["c64_gate_a"]
    lines.extend(["## Gate A", "", f"Full passed {g['passes']}/6 cells. Joint verdict **{verdict(g['gate_a'])}**. "
                  f"Constraint splits across the two HD cells totalled {g['hd_splits']}."])
    rows = []
    for c, (name, budget) in enumerate(CELLS):
        for tag, panel in (("ContQ", g), ("c64", ref_g)):
            cell = panel["cells"][LABEL[c]]
            x = cell["Full"]
            rows.append([name, budget, tag, *(fmt(x[k]) for k in ("u_cov", "hv_disp", "arch", "cvr")),
                         x["pos_hv"], x["dual"], x["splits_G"], x.get("total_splits"), verdict(cell["pass"])])
    table(lines, ["Cell", "B", "Method", "U", "HVr", "Arch", "CVR", "Pos", "Dual", "G", "Null splits", "Cell test"], rows)
    for contrast, mode in (("D_X", "NoCrossSiteVar"), ("D_P", "NoSplit")):
        lines.extend([f"### {contrast} · Full − {mode}", "",
                      "Each entry uses paired U differences. Pooling averages cells within seed. "
                      "Each leave-one-seed-out mean drops that seed from all contributing cells."])
        rows = []
        for tag, panel in (("ContQ", g), ("c64", ref_g)):
            for cell, x in panel[contrast].items():
                rows.append([tag, cell, x["mean"], x["min_loso"], *x["by_seed"]] +
                            ([x["s104_share"]] if contrast == "D_P" else []))
        table(lines, ["Method", "Cell", "Mean", "Min LOSO", *SEEDS] +
              (["s104 / sum"] if contrast == "D_P" else []), rows)
    d, paths = g["drift"], g["zero_split_paths"]
    match = sum(x["same_path"] and x["delta"] == 0 for x in paths)
    lines.extend([f"NoCross had {d['cross']} cross-site updates and {d['nonzero']} nonzero off-site changes "
                  f"over {d['pair_checks']} pairs. Maximum off-site L1 change was {d['max_l1']}. "
                  f"NoSplit zero splits and four slopes per channel {verdict(g['global_checks']['nosplit'])}. "
                  f"Of the Full histories without splits, {match}/{len(paths)} matched the complete ordered "
                  "design and cost sequence and final U under NoSplit.", ""])
    if paths:
        table(lines, ["Cell", "Seed", "Path equal", "ΔU"],
              [[x["cell"], x["seed"], x["same_path"], x["delta"]] for x in paths])


def report(data, refs):
    summary = data["summary"]
    s = summary["part2"]
    status = "Part 3 ran all 45 additional histories." if data["part3_executed"] else "Stopped after 10 runs. Part 3 was not launched."
    lines = [f"# Round 26 · {ARM}", "", f"**Part 2 passed {s['passes']}/2 cells.** {status}", "",
             "## Stop-screen at B = 300", "",
             "The decision uses unrounded means and counts over seeds 100–104."]
    ed, rz = (s["cells"][k]["Full"] for k in ("ED", "RZDT2"))
    table(lines, ["Cell", "Mean", "Count", "Result"],
          [["ED-Staff-24", f"U = {ed['u_cov']}, requires ≥ 0.15", f"Positive HV = {ed['pos_hv']}/5, requires 5",
            verdict(s["cells"]["ED"]["pass"])],
           ["Het-RZDT2", f"HVr = {rz['hv_disp']}, requires ≥ 0.960", f"Dual = {rz['dual']}/5, requires ≥4",
            verdict(s["cells"]["RZDT2"]["pass"])]])
    if rz["hv_disp"] < .960:
        lines.extend([f"Mean reported HVr fell short by {0.960 - rz['hv_disp']:.12f}. "
                      f"Mean archive HVr was {rz['arch']:.6f}, a gap of {rz['arch']-rz['hv_disp']:.6f} "
                      "between the feasible sites sampled and the final recommendations.", ""])
    panels = [(data, ARM), (refs["c64"], ref.ARM), (refs["upside64"], "upside64")]
    series = [[r[k] for r in B.panel(d, name, c)]
              for c, k in ((5, "u_cov"), (1, "hv_disp")) for d, name in panels]
    table(lines, ["Seed", "ED U", "c64 U", "upside64 U", "RZDT2 HVr", "c64 HVr", "upside64 HVr"],
          [[seed, *(fmt(v[i]) for v in series)] for i, seed in enumerate(SEEDS)] +
          [["Mean", *(fmt(mean(v)) for v in series)]])
    for c in SCREEN:
        key = LABEL[c]
        rows = B.panel(data, ARM, c)
        a = s["cells"][key]["audit"]
        lines.extend([f"### {CELLS[c][0]}", "",
                      f"ContQ reversed the short-price choice {a['cont_flips']} times in {a['cont_checked']} "
                      f"comparisons. Equal-count ties accounted for {a['cont_degen']} of these comparisons. "
                      f"The short comparison used the greedy fallback on {a['fallback']} of {a['decisions']} decisions."])
        if c == 5:
            x, y, z = [B.panel(d, name, c)[2] for d, name in panels]
            lines.extend(["", f"On seed 102 ContQ reported {x['size']} sites with CVR {fmt(x['cvr'])}. "
                          f"It spent {x['repeat_calls']} calls on repeats versus {y['repeat_calls']} for c64 "
                          f"and {z['repeat_calls']} for upside64. The three archives held {x['unique']}, "
                          f"{y['unique']} and {z['unique']} distinct sites, respectively. The upside64 report was empty."])
        else:
            low = [r for r in rows if r["hv_disp"] < .960]
            high = [r for r in rows if r["hv_disp"] >= .960]
            if low and high and all(r["dual"] for r in rows):
                lines.extend(["", "Both islands contributed on every seed. "
                              f"Seeds {', '.join(str(r['seed']) for r in low)} had reported HVr below 0.960 "
                              f"despite archive HVr of at least {min(r['arch'] for r in low):.6f}. "
                              f"Their combined deficit of {sum(.96-r['hv_disp'] for r in low):.9f} exceeded "
                              f"the other seeds’ combined surplus of {sum(r['hv_disp']-.96 for r in high):.9f}. "
                              "Only the five-seed mean enters the HVr test."])
        comparisons = []
        for triplet in zip(rows, B.panel(refs["c64"], ref.ARM, c),
                           B.panel(refs["upside64"], "upside64", c), strict=True):
            for tag, r in zip(("ContQ", "c64", "upside64"), triplet):
                t = r["audit"]
                rate = f"{t['cont_flips']}/{t['cont_checked']}" if tag == "ContQ" else None
                comparisons.append([r["seed"], tag, *(fmt(r[k]) for k in ("u_cov", "hv_disp", "arch", "cvr")),
                                    r["size"], r["pos_hv"], r["dual"], r["splits_G"], rate,
                                    r["unique"], r["repeat_calls"], f"{r['wall_sec']:.3f}"])
        table(lines, ["Seed", "Method", "U", "HVr", "Arch", "CVR", "Size", "Pos", "Dual", "G",
                      "Flips/checked", "Unique sites", "Repeat calls", "Wall s"], comparisons)
        if c == 5:
            for r in rows:
                if not r["pos_hv"]:
                    lines.append(f"Seed {r['seed']} had zero positive hypervolume with report size {r['size']}, "
                                 f"{r['audit']['eligible']} eligible sites and maximum p = {r['audit']['max_p']}.")
        else:
            if all(r["audit"]["origin_p"] is not None for r in rows):
                missed = [r for r in rows if r["audit"]["origin_p"] < .75]
                if missed:
                    seeds = ", ".join(str(r["seed"]) for r in missed)
                    repeats = [r["repeat_calls"] for r in missed]
                    left, flips = (sum(r["audit"][k] for r in missed) for k in ("left_flips", "cont_flips"))
                    lines.append("The all-zero design was sampled on every seed. Its final probability fell below "
                                 f"the 0.75 eligibility threshold on seeds {seeds}. Those runs spent "
                                 f"{min(repeats)}–{max(repeats)} calls on repeats, and {left}/{flips} flips chose "
                                 "left-side pairs. The histories show which sites were eligible, but cannot "
                                 "isolate the effect of any one flip.")
            table(lines, ["Seed", "Arch − HVr", "p at origin", "Left flips", "Left eligible", "Left reported"],
                  [[r["seed"], fmt(r["arch"]-r["hv_disp"]), fmt(r["audit"]["origin_p"]),
                    *(r["audit"][k] for k in ("left_flips", "left_eligible", "left_reported"))] for r in rows])
    if data["part3_executed"]:
        gate_report(lines, summary)
    u, iv = data["unit_checks"], data["invariance"]
    t = u["smoke"]
    lines.append("## Implementation checks")
    table(lines, ["In-memory core file", "Physical lines"],
          [[f"\x60{k}\x60", v] for k, v in data["loc"].items()] + [["Total", f"{data['total_loc']:,} / 1,100"]])
    lines.extend([f"Manifest SHA-256 \x60{data['manifest_sha256']}\x60, using the Round 25 alternatives25.py formula. "
                  "The mean module uses Round 25 whitespace compaction. All five files compiled before execution.", "",
                  "- ContQ compared a leader prefix of one block with max(1, H // 4) pairs at the "
                  "highest-upside unselected paid site. Both plans spent H calls using the same greedy "
                  "completion. Only the first block was executed, switching for Δ > 1e−12.",
                  f"- Equal-count plans {u['degenerate_plans']} gave Δ = {u['delta']}. The leader was retained "
                  "without drawing. The empty paid set returned no label and the coordinate tie chose site 1.",
                  f"- Het-RZDT2, seed 100, B = 46 spent exactly H on {t['plans']}/{t['plans']} plans, including "
                  f"{t['forced']} forced completions. Only the spawned child drew the {t['draw_blocks']} "
                  "continuation blocks of 32 normals and their negatives. Proposals, discovery and short prices "
                  "used the parent stream.",
                  f"- Fixed-action NoCross **{verdict(iv['passed'])}** on {sum(iv['checks'].values())}/"
                  f"{len(iv['checks'])} checks at seed 100, B = 46. Pair spreads 11 and 15 changed target S "
                  f"from {iv['target_S'][0]} to {iv['target_S'][1]} with {iv['reports']} matched reports and "
                  f"{iv['subsequent_forecasts']} subsequent forecasts.", "",
                  "## Reading the comparisons", "",
                  "U is coverage utility. HVr is the displayed report hypervolume (raw HV for ED). Arch is the "
                  "archive ratio. G counts constraint splits. A dual report has strictly positive hypervolume "
                  "contributions from both islands. Repeat calls count optional calls at previously paid sites. "
                  "Unique sites count distinct archive locations. Dashes denote inapplicable fields.", "",
                  "The c64 rows come from Round 25 exp_dp_r2_refinement/dp4c_64anti_results.json, the local "
                  "DP4c_K2_64Anti history used in Part 1. The upside64 rows come from the Linux rows25 archive. "
                  "Wall times include host-specific effects. The archived Linux c64 result differs on Het-RZDT2 "
                  f"seed 103. Its mean HVr is {summary['references']['c64_linux']['cells']['RZDT2']['Full']['hv_disp']} "
                  f"versus {summary['references']['c64']['cells']['RZDT2']['Full']['hv_disp']} locally.", ""])
    return "\n".join(lines)


if __name__ == "__main__":
    main()
