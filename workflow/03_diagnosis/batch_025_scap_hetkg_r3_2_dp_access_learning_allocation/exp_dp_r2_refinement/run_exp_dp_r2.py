"""Round 25B: Clean zero-lease ablation of DP4 (antithetic draws, DP1_union nominator, K=2/4 lookahead) + DP1_union."""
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
OUTPUT = HERE / "exp_dp_r2_results.json"
sys.path.insert(0, str(R24 / "exp_c_pruned_r32_screen"))
sys.path.insert(0, str(R25))
import run_exp_c as C
import run_exp_dp as D
from run_exp_c import B, acq, runner, variance_event, np, CELLS, LABEL, SEEDS, HD, HET

# (name, scope_all, use_direct, lookahead_k, antithetic)
SPECS = {
    "DP4a_Anti":       (False, True,  1, True),
    "DP4b_UnionNom":   (True,  True,  1, True),
    "DP4c_Union_K2":   (True,  True,  2, True),
    "DP4d_Paid_K2":    (False, True,  2, True),
    "DP4e_Union_K4":   (True,  True,  4, True),
    "DP1_Union_Only":  (True,  False, 1, False),
}


def make_direct(lookahead_k, antithetic):
    if antithetic:
        draw_line = "    z = rng.standard_normal((16, m)); normals = np.vstack([z, -z])"
    else:
        draw_line = "    normals = rng.standard_normal((32, m))"
    act_expr = "[h]" if lookahead_k == 1 else f"[h]*{lookahead_k}"
    return (
        "def compare(self, plan, rng, incumbent, X):\n"
        "    m = self.m\n"
        "    key = lambda h: (tuple(X[h % m]), 1+h//m)\n"
        "    menu = {plan[0]}\n"
        "    for offset, gains in self.nominees:\n"
        "        for paid in (False, True):\n"
        "            subset = np.flatnonzero(self.paid == paid)\n"
        "            if len(subset):\n"
        "                j = min(subset, key=lambda i: (-gains[i], tuple(X[i])))\n"
        "                menu.add(int(j+offset))\n"
        f"{draw_line}\n"
        f"    scores = {{h: float(self.kg({act_expr}, normals, incumbent).mean())/(1+h//m) for h in sorted(menu, key=key)}}\n"
        "    best = plan[0] if max(scores.values()) < 1e-12 else max(scores, key=scores.get)\n"
        "    return [best], list(scores.values()), best != plan[0]\n"
    )


def sources_r2(arm):
    scope_all, use_direct, lookahead_k, antithetic = SPECS[arm]
    src = B.patched(acq, [122, 143, 211])
    def swap(old, new):
        nonlocal src
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    swap("rng, local_only=False):", "rng, p, local_only=False):")
    swap("tangent, rng, var.local_only)", "tangent, rng, prob_f, var.local_only)")
    scope = "np.ones_like(paid)" if scope_all else "paid"
    code = inspect.getsource(D.revelation)
    code = code.split("    opening =")[0] + "    return info, sol.value\n"
    code = code.replace(", access=False", "")
    swap("class Plan:", code + "\nclass Plan:")
    begin, end = src.index("        z = g /"), src.index("        labels =")
    src = (src[:begin] + f"        info, self.base = revelation(f, p, paid, {scope})\n"
           "        self.w = np.divide(info, sd, out=np.zeros_like(sd), where=sd>0)\n" + src[end:])
    swap("current = solve(geom[paid], p[old]).value", "current = opt.base")
    run_src = B.patched(runner, [104])
    if use_direct:
        swap("class Plan:", inspect.getsource(D.inside) + "\nclass Plan:")
        swap("np.array([solve(self.f[opened], row[opened]).value for row in p])", "inside(self.f[opened], p[:, opened])")
        swap("            i, j = int(gains.argmax())", "            if not plan:\n"
             "                self.nominees = [(0, gains)] + ([(m, pairs)] if H >= 2 else [])\n"
             "            i, j = int(gains.argmax())")
        swap(inspect.getsource(acq.Plan.compare), indent(make_direct(lookahead_k, antithetic), "    "))
        swap("opt.compare(plan, rng, current)", "opt.compare(plan, rng, current, X)")
        swap("kg_compare_interval=4", "kg_compare_interval=1")
        run_src = run_src.replace("kg_compare_interval=4", "kg_compare_interval=1")
    modules = {acq: src, variance_event: B.patched(variance_event, [322, 353]), runner: run_src}
    return {m: D.compact(s) for m, s in modules.items()}


def loc_r2(arm):
    files = ("runner.py", "acquisition_report.py", "variance_event.py", "mean_proposals.py", "__init__.py")
    old = {n: len((C.CORE / n).read_bytes().splitlines()) for n in files}
    sizes = {**old, **{Path(m.__file__).name: len(s.splitlines()) for m, s in sources_r2(arm).items()}}
    return sum(sizes.values())


def configure_r2(arm, unsplit=False, stats=None):
    scopes = {}
    for mod, src in sources_r2(arm).items():
        scope = scopes[mod] = vars(mod).copy()
        exec(compile(src, mod.__file__, "exec"), scope)
    r, v, aq = scopes[runner], scopes[variance_event], scopes[acq]
    if unsplit:
        v["Variance"]._screen = lambda *args: None
    if stats is not None and SPECS[arm][1]:
        compare = aq["Plan"].compare
        def logged(self, plan, rng, incumbent, X):
            act, scores, flip = compare(self, plan, rng, incumbent, X)
            stats["decisions"] += 1
            stats["fallback"] += int(max(scores) < 1e-12)
            return act, scores, flip
        aq["Plan"].compare = logged
    r.update(Policy=aq["Policy"], Event=v["Event"], Variance=v["Variance"])
    return r


def run_one(task):
    stats = dict(decisions=0, fallback=0)
    C.configure = lambda arm, unsplit=False: configure_r2(arm, unsplit, stats)
    row = C.run(task)
    return dict(row, audit=stats)


def save(data):
    OUTPUT.write_text(json.dumps(data, indent=1, default=lambda x: x.tolist(), allow_nan=False) + "\n", "utf8")


def main():
    for arm in SPECS:
        print(f"LOC {arm:16s} = {loc_r2(arm)}/1100", flush=True)
    data = json.loads(OUTPUT.read_text("utf8")) if OUTPUT.exists() else dict(runs=[])
    done = {C.identity(r) for r in data["runs"]}
    # Stage 1: 4 decisive cells (Microgrid=0, RZDT2=1, Nonlin=2, ED=5), Full only (120 runs)
    stage1 = [(arm, cell, "Full", seed) for arm in SPECS for cell in (0, 1, 2, 5) for seed in SEEDS]
    with ProcessPoolExecutor(max_workers=5) as pool:
        jobs = {pool.submit(run_one, t): t for t in stage1 if t not in done}
        for job in as_completed(jobs):
            row = job.result()
            data["runs"].append(row)
            save(data)
            print(f"[S1 {len(data['runs'])}/{len(stage1)}] {jobs[job]} U={row['u_cov']:+.5f} HV={row['hv_disp']:.4f} Arch={row['arch']} CVR={row['cvr']:.3f} G={row['splits_G']} fb={row['audit']['fallback']}/{row['audit']['decisions']} ({row['wall_sec']:.1f}s)", flush=True)

        # Rank Stage 1 arms
        print("\n=== STAGE 1 SUMMARY (4 DECISIVE CELLS: Microgrid, RZDT2, Nonlin, ED) ===", flush=True)
        scores = []
        for arm in SPECS:
            s = C.summarize(data, arm, (0, 1, 2, 5))
            c = s["cells"]
            mg, rz, nl, ed = c["Microgrid"]["Full"], c["RZDT2"]["Full"], c["Nonlin"]["Full"], c["ED"]["Full"]
            p4 = s["passes"]
            scores.append((p4, s["utility"], arm))
            print(f"{arm:16s} [{p4}/4] MG({'P' if c['Microgrid']['pass'] else 'F'}:{mg['u_cov']:+.4f},{mg['pos_hv']}/5,cvr={mg['cvr']:.2f}) "
                  f"RZ({'P' if c['RZDT2']['pass'] else 'F'}:{rz['hv_disp']:.4f},{rz['dual']}/5) "
                  f"NL({'P' if c['Nonlin']['pass'] else 'F'}:arch={nl['arch']:.5f},cvr={nl['cvr']:.3f},U={nl['u_cov']:.4f}) "
                  f"ED({'P' if c['ED']['pass'] else 'F'}:{ed['u_cov']:+.4f},{ed['pos_hv']}/5)", flush=True)
        scores.sort(reverse=True)
        advance = [arm for p4, _, arm in scores if p4 >= 3]
        if len(advance) < 2:
            for _, _, arm in scores:
                if arm not in advance:
                    advance.append(arm)
                if len(advance) >= 2:
                    break
        print(f"\nAdvancing to FULL 6-cell Gate A + NoCross + NoSplit: {advance}", flush=True)

        # Stage 2: Remaining Full cells (Spectral=3, Null=4) + NoCross (0,2,3) + NoSplit (2,3)
        stage2 = []
        for arm in advance:
            for cell in (3, 4):
                for seed in SEEDS:
                    stage2.append((arm, cell, "Full", seed))
            for cell in HET:
                for seed in SEEDS:
                    stage2.append((arm, cell, "NoCross", seed))
            for cell in HD:
                for seed in SEEDS:
                    stage2.append((arm, cell, "NoSplit", seed))
        done = {C.identity(r) for r in data["runs"]}
        jobs = {pool.submit(run_one, t): t for t in stage2 if t not in done}
        for job in as_completed(jobs):
            row = job.result()
            data["runs"].append(row)
            save(data)
            print(f"[S2 {len(data['runs'])}] {jobs[job]} U={row['u_cov']:+.5f} HV={row['hv_disp']:.4f} Arch={row['arch']} CVR={row['cvr']:.3f} G={row['splits_G']} ({row['wall_sec']:.1f}s)", flush=True)

    print("\n=== FULL 6-CELL GATE A + CAUSAL SCORECARD ===", flush=True)
    for arm in advance:
        s = C.summarize(data, arm, tuple(range(6)))
        print(f"\nARM: {arm} (LOC={loc_r2(arm)}/1100) -> Gate A: {s['passes']}/6")
        for lbl, cs in s["cells"].items():
            f = cs["Full"]
            c_str = f"dU={cs['contrast']['mean']:+.5f} (minLOSO={cs['contrast']['min_loso']:+.5f})" if "contrast" in cs else ""
            arch_s = f"Arch={f['arch']:.5f}" if f.get("arch") is not None else ""
            dual_s = f"dual={f['dual']}/5" if f.get("dual") is not None else ""
            print(f"  {lbl:10s} [{'PASS' if cs['pass'] else 'FAIL'}] U={f['u_cov']:+.5f} HV={f['hv_disp']:.5f} {arch_s:13s} CVR={f['cvr']:.4f} pos={f['pos_hv']}/5 {dual_s:8s} G={f['splits_G']} {c_str}")
        dx = B.paired([mean(z) for z in zip(*(B.contrast(data, arm, c) for c in HET))])
        print(f"  3-cell Full-NoCross: {dx['mean']:+.5f} (min LOSO={dx['min_loso']:+.5f})")
        dps = []
        for c in HD:
            fu = [r["u_cov"] for r in sorted(B.panel(data, arm, c, "Full"), key=lambda x: x["seed"])]
            nu = [r["u_cov"] for r in sorted(B.panel(data, arm, c, "NoSplit"), key=lambda x: x["seed"])]
            dp = [a - b for a, b in zip(fu, nu)]
            dps.append(dp)
            print(f"  NoSplit {LABEL[c]:8s}: mean D_P={mean(dp):+.5f}, per-seed={[round(x,5) for x in dp]}")
        p_dp = B.paired([0.5 * (dps[0][i] + dps[1][i]) for i in range(5)])
        print(f"  2-cell Pooled Full-NoSplit: {p_dp['mean']:+.5f} (min LOSO={p_dp['min_loso']:+.5f})")


if __name__ == "__main__":
    main()
