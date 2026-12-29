import os, sys, json
for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[k] = "1"
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean
root = Path(r"e:\从Dell移动到X1\科研同行\谭真\OR投稿\workflow\03_diagnosis\batch_024_scap_hetkg_r3_2_tail_transport_and_ownership_diagnostics")
sys.path.insert(0, str(root / "exp_b_ownership_ablation"))
sys.path.insert(0, str(root / "exp_c_pruned_r32_screen"))
import run_exp_b as B
import run_f2_o2_factorial as F
F.FACT_ARMS["CombinedAdaptive"] = "O1_exact"

def main():
    b_data = json.loads((root / "exp_b_ownership_ablation" / "exp_b_results.json").read_text("utf8"))
    tasks = [("CombinedAdaptive", c, "NoSplit", s) for c in (2, 3) for s in (100, 101, 102, 103, 104)]
    with ProcessPoolExecutor(max_workers=5) as pool:
        ns_rows = list(pool.map(F.run_one, tasks))
    out = dict(runs=ns_rows, summary={})
    for c, lbl in ((2, "Nonlin"), (3, "Spectral")):
        full_rows = sorted([r for r in b_data["runs"] if r["arm"] == "CombinedAdaptive" and r["cell"] == c and r["mode"] == "Full"], key=lambda x: x["seed"])
        ns_c = sorted([r for r in ns_rows if r["cell"] == c], key=lambda x: x["seed"])
        dp = [f["u_cov"] - n["u_cov"] for f, n in zip(full_rows, ns_c)]
        splits = [f["splits"] for f in full_rows]
        out["summary"][lbl] = dict(mean_dp=mean(dp), per_seed_dp=dp, full_splits=splits,
                                   full_u=[f["u_cov"] for f in full_rows], ns_u=[n["u_cov"] for n in ns_c])
        print(f"{lbl:8s} mean D_P={mean(dp):+.5f} per_seed={[round(x,5) for x in dp]} splits={splits}")
    pooled = [0.5*(out["summary"]["Nonlin"]["per_seed_dp"][i] + out["summary"]["Spectral"]["per_seed_dp"][i]) for i in range(5)]
    loso = [mean([pooled[j] for j in range(5) if j != i]) for i in range(5)]
    out["summary"]["pooled"] = dict(mean_dp=mean(pooled), min_loso=min(loso), per_seed=pooled)
    print(f"Pooled   mean D_P={mean(pooled):+.5f} min_LOSO={min(loso):+.5f}")
    (root / "exp_c_pruned_r32_screen" / "combined_adaptive_nosplit.json").write_text(json.dumps(out, indent=1), "utf8")

if __name__ == "__main__":
    main()
