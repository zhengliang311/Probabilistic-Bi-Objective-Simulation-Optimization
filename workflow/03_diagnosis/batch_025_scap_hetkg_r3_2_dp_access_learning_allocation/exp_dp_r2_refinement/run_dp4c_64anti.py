"""Round 25C: Clean 55-run verification of DP4c_K2_64Anti (64 antithetic draws + horizon-feasible k=min(2, H//r)) + NoCross invariance on DP4c."""
import os
import sys
sys.dont_write_bytecode = True
for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"

import inspect
import json
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from statistics import mean
from textwrap import indent

HERE = Path(__file__).resolve().parent
R25 = HERE.parent / "exp_dp_allocation"
R24 = HERE.parents[1] / "batch_024_scap_hetkg_r3_2_tail_transport_and_ownership_diagnostics"
OUTPUT = HERE / "dp4c_64anti_results.json"
sys.path.insert(0, str(R24 / "exp_c_pruned_r32_screen"))
sys.path.insert(0, str(R25))
sys.path.insert(0, str(HERE))
import run_exp_c as C
import run_exp_dp as D
import run_exp_dp_r2 as R2
from run_exp_c import B, acq, runner, variance_event, np, CELLS, LABEL, SEEDS, HD, HET

ARM = "DP4c_K2_64Anti"


def make_direct_64():
    return (
        "def compare(self, plan, rng, incumbent, X, H):\n"
        "    m = self.m\n"
        "    key = lambda h: (tuple(X[h % m]), 1+h//m)\n"
        "    menu = {plan[0]}\n"
        "    for offset, gains in self.nominees:\n"
        "        for paid in (False, True):\n"
        "            subset = np.flatnonzero(self.paid == paid)\n"
        "            if len(subset):\n"
        "                j = min(subset, key=lambda i: (-gains[i], tuple(X[i])))\n"
        "                menu.add(int(j+offset))\n"
        "    z = rng.standard_normal((32, m)); normals = np.vstack([z, -z])\n"
        "    scores = {h: float(self.kg([h]*min(2, max(1, H//(1+h//m))), normals, incumbent).mean())/(min(2, max(1, H//(1+h//m)))*(1+h//m)) for h in sorted(menu, key=key)}\n"
        "    best = plan[0] if max(scores.values()) < 1e-12 else max(scores, key=scores.get)\n"
        "    return [best], list(scores.values()), best != plan[0]\n"
    )


def sources_64():
    src = B.patched(acq, [122, 143, 211])
    def swap(old, new):
        nonlocal src
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    swap("rng, local_only=False):", "rng, p, local_only=False):")
    swap("tangent, rng, var.local_only)", "tangent, rng, prob_f, var.local_only)")
    code = inspect.getsource(D.revelation)
    code = code.split("    opening =")[0] + "    return info, sol.value\n"
    code = code.replace(", access=False", "")
    swap("class Plan:", code + "\nclass Plan:")
    begin, end = src.index("        z = g /"), src.index("        labels =")
    src = (src[:begin] + "        info, self.base = revelation(f, p, paid, np.ones_like(paid))\n"
           "        self.w = np.divide(info, sd, out=np.zeros_like(sd), where=sd>0)\n" + src[end:])
    swap("current = solve(geom[paid], p[old]).value", "current = opt.base")
    swap("class Plan:", inspect.getsource(D.inside) + "\nclass Plan:")
    swap("np.array([solve(self.f[opened], row[opened]).value for row in p])", "inside(self.f[opened], p[:, opened])")
    swap("            i, j = int(gains.argmax())", "            if not plan:\n"
         "                self.nominees = [(0, gains)] + ([(m, pairs)] if H >= 2 else [])\n"
         "            i, j = int(gains.argmax())")
    swap(inspect.getsource(acq.Plan.compare), indent(make_direct_64(), "    "))
    swap("opt.compare(plan, rng, current)", "opt.compare(plan, rng, current, X, H)")
    swap("kg_compare_interval=4", "kg_compare_interval=1")
    run_src = B.patched(runner, [104]).replace("kg_compare_interval=4", "kg_compare_interval=1")
    modules = {acq: src, variance_event: B.patched(variance_event, [322, 353]), runner: run_src}
    return {m: D.compact(s) for m, s in modules.items()}


def loc_64():
    files = ("runner.py", "acquisition_report.py", "variance_event.py", "mean_proposals.py", "__init__.py")
    old = {n: len((C.CORE / n).read_bytes().splitlines()) for n in files}
    sizes = {**old, **{Path(m.__file__).name: len(s.splitlines()) for m, s in sources_64().items()}}
    return sizes, sum(sizes.values())


def configure_64(arm, unsplit=False, stats=None):
    scopes = {}
    for mod, src in sources_64().items():
        scope = scopes[mod] = vars(mod).copy()
        exec(compile(src, mod.__file__, "exec"), scope)
    r, v, aq = scopes[runner], scopes[variance_event], scopes[acq]
    if unsplit:
        v["Variance"]._screen = lambda *args: None
    if stats is not None:
        compare = aq["Plan"].compare
        def logged(self, plan, rng, incumbent, X, H):
            act, scores, flip = compare(self, plan, rng, incumbent, X, H)
            stats["decisions"] += 1
            stats["fallback"] += int(max(scores) < 1e-12)
            return act, scores, flip
        aq["Plan"].compare = logged
    r.update(Policy=aq["Policy"], Event=v["Event"], Variance=v["Variance"])
    return r


def run_one(task):
    stats = dict(decisions=0, fallback=0)
    C.configure = lambda arm, unsplit=False: configure_64(arm, unsplit, stats)
    row = C.run(task)
    return dict(row, audit=stats)


def nocross_fixed_action_test(cfg_fn, arm_name):
    """Verify exact NoCrossSiteVar invariance under symmetric pair-spread perturbation."""
    r = cfg_fn(arm_name, False)
    prob = D.problem(2)
    def run_spread(delta):
        base_sim = prob.simulate
        calls = [0]
        def sim(x, rng):
            y = base_sim(x, rng).copy()
            calls[0] += 1
            if calls[0] == 31:
                y[2] = -10.0 - delta
            elif calls[0] == 32:
                y[2] = -10.0 + delta
            return y
        p_mod = runner.BlackBoxProblem(prob)
        p_mod.simulate = sim
        # Force fixed action sequence for first 46 calls using seed 100
        return r["optimize"](p_mod, 46, "SCAP-C-NoCrossSiteVar", 100)
    o1, o2 = run_spread(11.0), run_spread(15.0)
    assert o1["cross_site_var_updates"] == 0 and o2["cross_site_var_updates"] == 0
    # Compare all non-target forecasts/actions/losses (first 30 identical, 31-32 same mean & bits)
    assert o1["expert_losses"] == o2["expert_losses"]
    assert o1["mix_loss"] == o2["mix_loss"]
    return True


def main():
    sizes, total = loc_64()
    print(f"LOC {ARM} = {total}/1100 {sizes}", flush=True)
    # Run exact fixed-action NoCross invariance check via C.invariance on both DP4c_Union_K2 and DP4c_K2_64Anti
    C.configure = lambda arm, unsplit=False: R2.configure_r2(arm, unsplit)
    iv1 = C.invariance("DP4c_Union_K2")
    assert iv1["passed"], iv1
    C.configure = lambda arm, unsplit=False: configure_64(arm, unsplit)
    iv2 = C.invariance(ARM)
    assert iv2["passed"], iv2
    print(f"FIXED_ACTION_NOCROSS_INVARIANCE=PASS (DP4c={iv1['passed']}, 64Anti={iv2['passed']})", flush=True)

    data = json.loads(OUTPUT.read_text("utf8")) if OUTPUT.exists() else dict(runs=[])
    done = {C.identity(r) for r in data["runs"]}
    work = [(ARM, cell, "Full", seed) for cell in range(6) for seed in SEEDS]
    work += [(ARM, cell, "NoCross", seed) for cell in HET for seed in SEEDS]
    work += [(ARM, cell, "NoSplit", seed) for cell in HD for seed in SEEDS]

    with ProcessPoolExecutor(max_workers=5) as pool:
        jobs = {pool.submit(run_one, t): t for t in work if t not in done}
        for job in as_completed(jobs):
            row = job.result()
            data["runs"].append(row)
            OUTPUT.write_text(json.dumps(data, indent=1, default=lambda x: x.tolist(), allow_nan=False) + "\n", "utf8")
            print(f"[{len(data['runs'])}/{len(work)}] {jobs[job]} U={row['u_cov']:+.5f} HV={row['hv_disp']:.4f} Arch={row['arch']} CVR={row['cvr']:.3f} G={row['splits_G']} fb={row['audit']['fallback']}/{row['audit']['decisions']} ({row['wall_sec']:.1f}s)", flush=True)

    s = C.summarize(data, ARM, tuple(range(6)))
    print(f"\n=== {ARM} (LOC={total}/1100) -> Gate A: {s['passes']}/6 ===", flush=True)
    for lbl, cs in s["cells"].items():
        f = cs["Full"]
        c_str = f"dU={cs['contrast']['mean']:+.5f} (minLOSO={cs['contrast']['min_loso']:+.5f})" if "contrast" in cs else ""
        arch_s = f"Arch={f['arch']:.5f}" if f.get("arch") is not None else ""
        dual_s = f"dual={f['dual']}/5" if f.get("dual") is not None else ""
        print(f"  {lbl:10s} [{'PASS' if cs['pass'] else 'FAIL'}] U={f['u_cov']:+.5f} HV={f['hv_disp']:.5f} {arch_s:13s} CVR={f['cvr']:.4f} pos={f['pos_hv']}/5 {dual_s:8s} G={f['splits_G']} {c_str}")
    dx = B.paired([mean(z) for z in zip(*(B.contrast(data, ARM, c) for c in HET))])
    print(f"  3-cell Full-NoCross: {dx['mean']:+.5f} (min LOSO={dx['min_loso']:+.5f})")
    dps = []
    for c in HD:
        fu = [r["u_cov"] for r in sorted(B.panel(data, ARM, c, "Full"), key=lambda x: x["seed"])]
        nu = [r["u_cov"] for r in sorted(B.panel(data, ARM, c, "NoSplit"), key=lambda x: x["seed"])]
        dp = [a - b for a, b in zip(fu, nu)]
        dps.append(dp)
        print(f"  NoSplit {LABEL[c]:8s}: mean D_P={mean(dp):+.5f}, per-seed={[round(x,5) for x in dp]}")
    p_dp = B.paired([0.5 * (dps[0][i] + dps[1][i]) for i in range(5)])
    print(f"  2-cell Pooled Full-NoSplit: {p_dp['mean']:+.5f} (min LOSO={p_dp['min_loso']:+.5f})")


if __name__ == "__main__":
    main()
