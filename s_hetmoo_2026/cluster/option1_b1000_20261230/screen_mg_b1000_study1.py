"""Quick Slurm compute-node diagnostic screening MG B=1000 frac0..2 under L2 vs W."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace

for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[name] = "1"
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
from threadpoolctl import threadpool_limits

from s_hetmoo_cov._coverage_dp_c import solve_batch_coverage_w, solve_batch_neutral_l2
from s_hetmoo_cov.coverage_dp import solve_coverage_all_deletions, solve_neutral_l2
from s_hetmoo_cov.offline_studies import _normals, _posterior
from s_hetmoo_v8._batch_dp_c_v8 import solve_batch as legacy_batch
from s_hetmoo_v8.pareto_dp_v8 import solve_robust_pareto_all_deletions


def main() -> None:
    sdir = Path("/home/zhengliang01/option1_b1000_20261230_results/v8_b1000/snapshots")
    out_path = Path("/home/zhengliang01/option1_b1000_20261230_results/aggregated/mg_b1000_study1_screen.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    with threadpool_limits(1):
        for frac_i in (0, 1, 2):
            p = sdir / f"Microgrid-BESS-24_s100_frac{frac_i}.npz"
            with np.load(p) as data:
                s = SimpleNamespace(**{k: data[k].item() if data[k].ndim == 0 else data[k] for k in data.files})
            z = _normals(s, 0, 5)[:64]
            pre_l2 = solve_robust_pareto_all_deletions(s.f, s.p)
            pre_n = solve_neutral_l2(s.f, s.p)
            pre_w = solve_coverage_all_deletions(s.f, s.p)
            witness = s.witness_ids
            t0 = time.perf_counter()
            leg_g = np.empty(s.n_actions)
            neu_g = np.empty(s.n_actions)
            w_g = np.empty(s.n_actions)
            for a in range(s.n_actions):
                f, pi = _posterior(s, a, z)
                leg_g[a] = ((legacy_batch(f, pi, witness) - pre_l2.lower) / s.b[a]).mean()
                neu_g[a] = ((solve_batch_neutral_l2(f, pi) - pre_n.value) / s.b[a]).mean()
                w_g[a] = ((solve_batch_coverage_w(f, pi) - pre_w.value) / s.b[a]).mean()
            dt = time.perf_counter() - t0
            bl, bn, bw, ch = int(np.argmax(leg_g)), int(np.argmax(neu_g)), int(np.argmax(w_g)), int(s.chosen)
            row = dict(
                fraction_idx=frac_i,
                fraction=float(s.fraction),
                spent=int(s.spent),
                n_paid=int(s.n_paid),
                n_eligible=int(s.n_eligible),
                n_actions=int(s.n_actions),
                wall_sec=round(dt, 2),
                chosen=dict(act=ch, site=int(s.site_ids[ch]), b=int(s.b[ch]), l2=float(leg_g[ch]), n=float(neu_g[ch]), w=float(w_g[ch])),
                best_l2=dict(act=bl, site=int(s.site_ids[bl]), b=int(s.b[bl]), l2=float(leg_g[bl]), n=float(neu_g[bl]), w=float(w_g[bl]), rank_in_w=int(np.sum(w_g > w_g[bl]) + 1)),
                best_w=dict(act=bw, site=int(s.site_ids[bw]), b=int(s.b[bw]), l2=float(leg_g[bw]), n=float(neu_g[bw]), w=float(w_g[bw]), rank_in_l2=int(np.sum(leg_g > leg_g[bw]) + 1)),
                gap_l2_minus_chosen_l2=float(leg_g[bl] - leg_g[ch]),
                gap_l2_minus_chosen_w=float(w_g[bl] - w_g[ch]),
                reversed=bool((leg_g[bl] - leg_g[ch]) > 0.0 and (w_g[bl] - w_g[ch]) < 0.0),
            )
            rows.append(row)
            print(json.dumps(row), flush=True)
    out_path.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
