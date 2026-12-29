"""Complete the 2x3 factorial: test F1 + F2 + {O2_exact, O2} + Adaptive Event on all 6 Gate A cells + NoSplit."""
import os
import sys
sys.dont_write_bytecode = True
for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"

import inspect
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
OUTPUT = HERE / "f2_o2_factorial_results.json"
sys.path.insert(0, str(HERE.parent / "exp_b_ownership_ablation"))
sys.path.insert(0, str(HERE))
import run_exp_b as B
import run_exp_c as C
from run_exp_b import acq, runner, variance_event, np, CELLS, LABEL, SEEDS, HD, HET

FACT_ARMS = dict(F2_O2_exact="O2_exact", F2_O2="O2_all_slate")


def sources_with_f2(arm):
    mode, scale = B.OWN[FACT_ARMS[arm]]
    mask = "paid" if mode == "paid" else "np.ones_like(paid)"
    factor = "" if scale == 1 else "(1 / (.25 * np.sqrt(2*np.pi)))*"
    # Apply all 4 SCAP_R3_1 acquisition_report hunks (122, 143, 157=F2, 211=F1)
    src = B.patched(acq, [122, 143, 157, 211])
    changes = [
        ("rng, local_only=False):", "rng, p, local_only=False):"),
        ("tangent, rng, var.local_only)", "tangent, rng, prob_f, var.local_only)"),
        ("area = (1-f).clip(0).prod(axis=1)", f"area = ownership_area(f, p, {mask})"),
        ("np.divide(area*np.exp", f"np.divide({factor}area*np.exp"),
        ("class Plan:", inspect.getsource(B.ownership_area) + "\nclass Plan:"),
    ]
    for old, new in changes:
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    assert "alt.append" in src and "key=initial" not in src
    modules = {
        acq: src,
        variance_event: B.patched(variance_event, [322, 353]),
        runner: B.patched(runner, [104]),
    }
    return {m: s.replace("\n\n\n", "\n\n") for m, s in modules.items()}


def configure_f2(arm, unsplit=False):
    scopes = {}
    for mod, source in sources_with_f2(arm).items():
        scope = scopes[mod] = vars(mod).copy()
        exec(compile(source, mod.__file__, "exec"), scope)
    r, v = scopes[runner], scopes[variance_event]
    if unsplit:
        v["Variance"]._screen = lambda *args: None
    r.update(Policy=scopes[acq]["Policy"], Event=v["Event"], Variance=v["Variance"])
    return r


def run_one(task):
    arm, cell, mode, seed = task
    assert seed in SEEDS
    name, budget = CELLS[cell]
    if cell in B.BANKS:
        factory, det, _ = B.BANKS[cell]
        prob = factory()
    else:
        prob, det = B.build_synthetic_suite()[name], None
    r = configure_f2(arm, mode == "NoSplit")
    end = {}

    def report(a, model, var, event):
        if a.n.sum() == budget:
            end["splits"] = [len(t) for t in var.trees]
            end["slope_counts"] = [len(ch.theta) - len(ch.labels) for ch in var.channels]
            end["odds"] = float(event.odds)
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
    gaps = [a["conv_gap"] for a in actions if "conv_gap" in a]
    assert min(gaps) >= -1e-10
    mix = abs(out["mix_loss"] - np.log(2) + np.logaddexp(*-np.array(out["expert_losses"])))
    assert mix < 1e-9
    ref = B.SUMMARY["cells"][f"{name}|B{budget}"]["methods"]["SCAP-C"]
    metrics = B.evaluate(cell, seed, prob, out, ref)
    return dict(
        arm=arm, cell=cell, mode=mode, seed=seed, problem=name, budget=budget,
        **metrics, **end, splits_G=end["splits"][2], cross=out["cross_site_var_updates"],
        pair_checks=len(drifts), nonzero_drift=sum(x != 0 for x in drifts),
        max_other_variance_l1=max(drifts, default=0.0), unique=out["n_unique"],
        pairs=out["n_fresh_pairs"], kg_flips=out["kg_flips"],
        repeat_calls=sum(a["cost"] for a in actions if a["kind"] == "repeat"),
        wall_sec=out["wall_time_sec"], min_gap=min(gaps), plans=len(gaps), mix_error=mix,
    )


def main():
    data = json.loads(OUTPUT.read_text("utf8")) if OUTPUT.exists() else dict(runs=[])
    done = {C.identity(r) for r in data["runs"]}
    work = C.tasks(list(FACT_ARMS.keys()), tuple(range(6)))
    with ProcessPoolExecutor(max_workers=5) as pool:
        jobs = {pool.submit(run_one, t): t for t in work if t not in done}
        for job in as_completed(jobs):
            row = job.result()
            data["runs"].append(row)
            OUTPUT.write_text(json.dumps(data, indent=1, default=lambda x: x.tolist(), allow_nan=False) + "\n", "utf8")
            print(f"[{len(data['runs'])}/{len(work)}] {jobs[job]} U={row['u_cov']:+.5f} HV={row['hv_disp']:.5f} Arch={row['arch']} CVR={row['cvr']:.3f} G={row['splits_G']} ({row['wall_sec']:.1f}s)", flush=True)
        # Also run NoSplit on Nonlin & Spectral for both arms (20 runs)
        ns_work = [(arm, cell, "NoSplit", seed) for arm in FACT_ARMS for cell in HD for seed in SEEDS]
        done = {C.identity(r) for r in data["runs"]}
        jobs = {pool.submit(run_one, t): t for t in ns_work if t not in done}
        for job in as_completed(jobs):
            row = job.result()
            data["runs"].append(row)
            OUTPUT.write_text(json.dumps(data, indent=1, default=lambda x: x.tolist(), allow_nan=False) + "\n", "utf8")
            print(f"[NS {len(data['runs'])}] {jobs[job]} U={row['u_cov']:+.5f} ({row['wall_sec']:.1f}s)", flush=True)

    print("\n=== FACTORIAL SUMMARY (F1 + F2 + Ownership + Adaptive) ===")
    for arm in FACT_ARMS:
        s = C.summarize(data, arm, tuple(range(6)))
        print(f"\nARM: {arm} -> Gate A passes: {s['passes']}/6")
        for lbl, cs in s["cells"].items():
            f = cs["Full"]
            c_str = f"dU={cs['contrast']['mean']:+.5f} (minLOSO={cs['contrast']['min_loso']:+.5f})" if "contrast" in cs else ""
            arch_s = f"Arch={f['arch']:.5f}" if f.get("arch") is not None else ""
            dual_s = f"dual={f['dual']}/5" if f.get("dual") is not None else ""
            print(f"  {lbl:10s} [{'PASS' if cs['pass'] else 'FAIL'}] U={f['u_cov']:+.5f} HV={f['hv_disp']:.5f} {arch_s:13s} CVR={f['cvr']:.4f} pos={f['pos_hv']}/5 {dual_s:8s} G={f['splits_G']} {c_str}")
        # Pooled Full-NoCross & NoSplit
        pooled = B.paired([mean(z) for z in zip(*(B.contrast(data, arm, c) for c in HET))])
        print(f"  Pooled 3-cell Full-NoCross: {pooled['mean']:+.5f} (min LOSO={pooled['min_loso']:+.5f})")
        for c in HD:
            full_u = [r["u_cov"] for r in sorted(B.panel(data, arm, c, "Full"), key=lambda x: x["seed"])]
            ns_u = [r["u_cov"] for r in sorted(B.panel(data, arm, c, "NoSplit"), key=lambda x: x["seed"])]
            dp = [a - b for a, b in zip(full_u, ns_u)]
            print(f"  NoSplit {LABEL[c]:8s}: mean D_P={mean(dp):+.5f}, per-seed={[round(x,5) for x in dp]}")


if __name__ == "__main__":
    main()
