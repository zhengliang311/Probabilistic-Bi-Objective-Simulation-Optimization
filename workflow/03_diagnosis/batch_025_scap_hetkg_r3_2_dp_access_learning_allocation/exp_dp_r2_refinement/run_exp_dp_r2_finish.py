"""Round 25B Finish: Complete Stage-2 for DP4c_Union_K2 & DP4a_Anti, AND test S-curve concave-hull DP-KG max_{k in {1,2}} KG_k/(k*r)."""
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
sys.path.insert(0, str(HERE))
import run_exp_c as C
import run_exp_dp as D
import run_exp_dp_r2 as R2
from run_exp_c import B, acq, runner, variance_event, np, CELLS, LABEL, SEEDS, HD, HET

# Add S-curve concave-hull DP-KG variants: max_{k in Ks} KG([h]*k) / (k * r)
# (name, scope_all, ks_tuple, top_k_per_class)
HULL_SPECS = {
    "DP4f_Hull12_Union":  (True,  (1, 2),    1),
    "DP4g_Hull124_Union": (True,  (1, 2, 4), 1),
    "DP4h_Hull12_Paid":   (False, (1, 2),    1),
    "DP4i_Union_K2_Top2": (True,  (2,),      2),
}


def make_hull_direct(ks_tuple, top_k):
    ks_str = repr(ks_tuple)
    if top_k == 1:
        pick_block = (
            "                j = min(subset, key=lambda i: (-gains[i], tuple(X[i])))\n"
            "                menu.add(int(j+offset))\n"
        )
    else:
        pick_block = (
            f"                for j in sorted(subset, key=lambda i: (-gains[i], tuple(X[i])))[:{top_k}]:\n"
            "                    menu.add(int(j+offset))\n"
        )
    return (
        "def compare(self, plan, rng, incumbent, X):\n"
        "    m = self.m\n"
        "    key = lambda h: (tuple(X[h % m]), 1+h//m)\n"
        "    menu = {plan[0]}\n"
        "    for offset, gains in self.nominees:\n"
        "        for paid in (False, True):\n"
        "            subset = np.flatnonzero(self.paid == paid)\n"
        "            if len(subset):\n"
        f"{pick_block}"
        "    z = rng.standard_normal((16, m)); normals = np.vstack([z, -z])\n"
        f"    scores = {{h: max(float(self.kg([h]*k, normals, incumbent).mean())/(k*(1+h//m)) for k in {ks_str}) for h in sorted(menu, key=key)}}\n"
        "    best = plan[0] if max(scores.values()) < 1e-12 else max(scores, key=scores.get)\n"
        "    return [best], list(scores.values()), best != plan[0]\n"
    )


def sources_any(arm):
    if arm in R2.SPECS:
        return R2.sources_r2(arm)
    scope_all, ks_tuple, top_k = HULL_SPECS[arm]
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
    swap("class Plan:", inspect.getsource(D.inside) + "\nclass Plan:")
    swap("np.array([solve(self.f[opened], row[opened]).value for row in p])", "inside(self.f[opened], p[:, opened])")
    swap("            i, j = int(gains.argmax())", "            if not plan:\n"
         "                self.nominees = [(0, gains)] + ([(m, pairs)] if H >= 2 else [])\n"
         "            i, j = int(gains.argmax())")
    swap(inspect.getsource(acq.Plan.compare), indent(make_hull_direct(ks_tuple, top_k), "    "))
    swap("opt.compare(plan, rng, current)", "opt.compare(plan, rng, current, X)")
    swap("kg_compare_interval=4", "kg_compare_interval=1")
    run_src = B.patched(runner, [104]).replace("kg_compare_interval=4", "kg_compare_interval=1")
    modules = {acq: src, variance_event: B.patched(variance_event, [322, 353]), runner: run_src}
    return {m: D.compact(s) for m, s in modules.items()}


def loc_any(arm):
    files = ("runner.py", "acquisition_report.py", "variance_event.py", "mean_proposals.py", "__init__.py")
    old = {n: len((C.CORE / n).read_bytes().splitlines()) for n in files}
    sizes = {**old, **{Path(m.__file__).name: len(s.splitlines()) for m, s in sources_any(arm).items()}}
    return sum(sizes.values())


def configure_any(arm, unsplit=False, stats=None):
    scopes = {}
    for mod, src in sources_any(arm).items():
        scope = scopes[mod] = vars(mod).copy()
        exec(compile(src, mod.__file__, "exec"), scope)
    r, v, aq = scopes[runner], scopes[variance_event], scopes[acq]
    if unsplit:
        v["Variance"]._screen = lambda *args: None
    if stats is not None and (arm in HULL_SPECS or R2.SPECS[arm][1]):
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
    C.configure = lambda arm, unsplit=False: configure_any(arm, unsplit, stats)
    row = C.run(task)
    return dict(row, audit=stats)


def save(data):
    OUTPUT.write_text(json.dumps(data, indent=1, default=lambda x: x.tolist(), allow_nan=False) + "\n", "utf8")


def eval_stage1(data, arm):
    p4, us = 0, []
    parts = []
    for cell, lbl in ((0, "MG"), (1, "RZ"), (2, "NL"), (5, "ED")):
        rows = sorted([r for r in data["runs"] if r["arm"] == arm and r["cell"] == cell and r["mode"] == "Full"], key=lambda x: x["seed"])
        u = mean(r["u_cov"] for r in rows)
        hv = mean(r["hv_disp"] for r in rows)
        cvr = mean(r["cvr"] for r in rows)
        pos = sum(1 for r in rows if r["pos_hv"])
        us.append(u)
        if cell == 0:
            ok = (u > 0 and pos >= 4 and cvr <= 0.25)
            parts.append(f"MG({'P' if ok else 'F'}:{u:+.4f},{pos}/5,cvr={cvr:.2f})")
        elif cell == 1:
            dual = sum(1 for r in rows if r["dual"])
            ok = (hv >= 0.96 and dual >= 4)
            parts.append(f"RZ({'P' if ok else 'F'}:{hv:.4f},{dual}/5,cvr={cvr:.3f})")
        elif cell == 2:
            arch = mean(r["arch"] for r in rows)
            ok = (arch >= 0.98 and cvr <= 0.10)
            parts.append(f"NL({'P' if ok else 'F'}:arch={arch:.5f},cvr={cvr:.3f},U={u:.4f})")
        elif cell == 5:
            ok = (u >= 0.15 and pos == 5)
            parts.append(f"ED({'P' if ok else 'F'}:{u:+.4f},{pos}/5,cvr={cvr:.3f})")
        p4 += int(ok)
    return p4, mean(us), " ".join(parts)


def main():
    for arm in HULL_SPECS:
        print(f"LOC {arm:20s} = {loc_any(arm)}/1100", flush=True)
    data = json.loads(OUTPUT.read_text("utf8")) if OUTPUT.exists() else dict(runs=[])
    done = {C.identity(r) for r in data["runs"]}

    # Phase 1: Stage-1 4-cell screen on the 4 new Hull/Top2 variants (80 runs) + finish DP4c_Union_K2 Stage-2 (35 runs)
    work = [(arm, cell, "Full", seed) for arm in HULL_SPECS for cell in (0, 1, 2, 5) for seed in SEEDS]
    for arm in ("DP4c_Union_K2",):
        for cell in (3, 4):
            for seed in SEEDS:
                work.append((arm, cell, "Full", seed))
        for cell in HET:
            for seed in SEEDS:
                work.append((arm, cell, "NoCross", seed))
        for cell in HD:
            for seed in SEEDS:
                work.append((arm, cell, "NoSplit", seed))

    with ProcessPoolExecutor(max_workers=5) as pool:
        jobs = {pool.submit(run_one, t): t for t in work if t not in done}
        for job in as_completed(jobs):
            row = job.result()
            data["runs"].append(row)
            save(data)
            print(f"[P1 {len(data['runs'])}] {jobs[job]} U={row['u_cov']:+.5f} HV={row['hv_disp']:.4f} Arch={row['arch']} CVR={row['cvr']:.3f} G={row['splits_G']} fb={row['audit']['fallback']}/{row['audit']['decisions']} ({row['wall_sec']:.1f}s)", flush=True)

        print("\n=== STAGE 1 SCORECARD (ALL 10 ROUND-25B VARIANTS) ===", flush=True)
        ranked = []
        for arm in list(R2.SPECS.keys()) + list(HULL_SPECS.keys()):
            p4, mu, desc = eval_stage1(data, arm)
            ranked.append((p4, mu, arm))
            print(f"{arm:20s} [{p4}/4] {desc}", flush=True)
        ranked.sort(reverse=True)
        # Advance EVERY Hull/Top2 arm scoring >= 3/4 (or top 2 overall) to full Stage-2!
        advance = ["DP4c_Union_K2"]
        for p4, _, arm in ranked:
            if arm not in advance and (p4 >= 3 or len(advance) < 2):
                advance.append(arm)
        print(f"\nFull 6-Cell + NoCross + NoSplit arms: {advance}", flush=True)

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
            print(f"[P2 {len(data['runs'])}] {jobs[job]} U={row['u_cov']:+.5f} HV={row['hv_disp']:.4f} Arch={row['arch']} CVR={row['cvr']:.3f} G={row['splits_G']} ({row['wall_sec']:.1f}s)", flush=True)

    print("\n=== FINAL 6-CELL GATE A + CAUSAL SCORECARD ===", flush=True)
    for arm in advance:
        s = C.summarize(data, arm, tuple(range(6)))
        print(f"\nARM: {arm} (LOC={loc_any(arm)}/1100) -> Gate A: {s['passes']}/6")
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
