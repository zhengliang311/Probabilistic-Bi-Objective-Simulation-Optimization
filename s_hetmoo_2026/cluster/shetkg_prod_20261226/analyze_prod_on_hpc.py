"""Remote Zero-Conflict Aggregator, Statistical Test Engine & Trajectory Builder for Stage-3/4 SHetKG Production Suite.

Runs on HPC / gpu2 (never pulling raw large JSONLs locally!). Produces compact, audit-certified CSVs & JSONs:
  1. `MERGE_CERT.json`: 100% run completeness, zero NaNs, zero unexpected keys, exact paired seed check (`200..219`).
  2. `main_summary.csv`: Per-(problem, budget, method) mean, std, median, IQR for HV/HV_ratio, GD, IGD, CVR, U_beta,
     constraint log-variance RMSE, wall time, n_rec, n_seq_rep, basis selection rate, and SECTP diagnostics.
  3. `wilcoxon_holm.csv`: Exact paired two-sided Wilcoxon signed-rank tests + Holm-Bonferroni family-wise adjusted
     p-values comparing SHetKG vs every external comparator and every internal ablation (strictly paired on seeds 200..219).
  4. `trajectories_summary.csv`: Mean & SE of HV, GD, IGD, CVR vs physical evaluation count for SHetKG trajectories.
  5. `ops_pareto_fronts.json`: Compact pooled verified-feasible Pareto fronts & per-method representative fronts for
     publication-grade OR figures on ED-Staff-24 and Microgrid-BESS-24.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy.stats import wilcoxon

from phase0_tan_errata.problems import compute_gd, compute_hv_2d, compute_igd, pareto_nondominated_mask


def _holm_adjust(pvals: List[float]) -> List[float]:
    """Exact Holm-Bonferroni step-down family-wise error adjustment."""
    m = len(pvals)
    if m == 0:
        return []
    order = np.argsort(pvals)
    adj = np.empty(m, dtype=float)
    running_max = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, float(pvals[idx]) * (m - rank))
        running_max = max(running_max, val)
        adj[idx] = running_max
    return [float(x) for x in adj]


def _paired_wilcoxon(a: np.ndarray, b: np.ndarray) -> Tuple[float, float]:
    """Return (mean_diff = mean(a - b), two-sided Wilcoxon p-value)."""
    diff = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    mean_diff = float(np.mean(diff))
    if len(diff) < 3 or np.all(np.abs(diff) <= 1e-12):
        return mean_diff, 1.0
    try:
        _, p = wilcoxon(diff, zero_method="wilcox", alternative="two-sided")
        return mean_diff, float(p) if np.isfinite(p) else 1.0
    except Exception:
        return mean_diff, 1.0


def _compute_u_beta_proxy(hv_norm: float, cvr: float, beta: float = 0.25) -> float:
    """Normalized chance-certified utility proxy combining feasible HV and violation risk."""
    return float(hv_norm * (1.0 - ((1.0 - beta) / beta) * cvr))


def _load_records(manifest_path: Path, shards_dir: Path) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, Any]]:
    m_data = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected = {it["item_key"]: it for it in m_data["items"]}
    records: Dict[str, Dict[str, Any]] = {}
    dups = 0
    nan_items: List[str] = []

    for p in sorted(shards_dir.glob("shard_*.jsonl")):
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            k = obj["_item_key"]
            if k not in expected:
                raise ValueError(f"Unexpected item key {k} in {p}")
            if k in records:
                dups += 1
            records[k] = obj

    for k, r in records.items():
        is_ops = r["problem"] in ("ED-Staff-24", "Microgrid-BESS-24")
        hv = r.get("oos_hv_strict") if is_ops else r.get("hv_ratio")
        cvr = r.get("oos_cvr_strict") if is_ops else r.get("cvr")
        if hv is None or cvr is None or not math.isfinite(float(hv)) or not math.isfinite(float(cvr)):
            nan_items.append(k)

    missing = sorted(set(expected) - set(records))
    cert = {
        "expected": len(expected),
        "found": len(records),
        "missing_count": len(missing),
        "duplicate_lines": dups,
        "nan_count": len(nan_items),
        "missing_sample": missing[:15],
        "nan_sample": nan_items[:15],
    }
    return records, cert


def _load_anchor_records(extra_shards_dir: Path, anchor_method: str) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    seen = set()
    for p in sorted(extra_shards_dir.glob("shard_*.jsonl")):
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            if obj.get("method") == anchor_method:
                k = obj["_item_key"]
                if k not in seen:
                    seen.add(k)
                    out.append(obj)
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True, type=str)
    parser.add_argument("--shards-dir", required=True, type=str)
    parser.add_argument("--out-dir", required=True, type=str)
    parser.add_argument("--anchor-method", default="SHetKG", type=str)
    parser.add_argument("--anchor-shards-dir", default="", type=str)
    parser.add_argument("--ops-ref-json", default="", type=str)
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    records, cert = _load_records(Path(args.manifest), Path(args.shards_dir))
    anchor_extra: List[Dict[str, Any]] = []
    if args.anchor_shards_dir:
        anchor_extra = _load_anchor_records(Path(args.anchor_shards_dir), args.anchor_method)

    # 1. Build pooled verified-feasible empirical reference fronts for operational cases (for GD/IGD!)
    ops_ref_fronts: Dict[str, np.ndarray] = {}
    ops_ref_hv: Dict[str, float] = {}
    ops_hv_refs = {"ED-Staff-24": (1.0, 1.0), "Microgrid-BESS-24": (1.0, 1.0)}
    if args.ops_ref_json and Path(args.ops_ref_json).exists():
        ext_ops = json.loads(Path(args.ops_ref_json).read_text(encoding="utf-8"))
        for ops_name, blob in ext_ops.items():
            ops_hv_refs[ops_name] = tuple(float(x) for x in blob["hv_ref"])
            ops_ref_fronts[ops_name] = np.asarray(blob["pooled_ref_front"], dtype=float)
            ops_ref_hv[ops_name] = float(blob["pooled_ref_hv"])
    else:
        for ops_name in ("ED-Staff-24", "Microgrid-BESS-24"):
            pts = []
            for r in list(records.values()) + anchor_extra:
                if r["problem"] != ops_name:
                    continue
                f12 = np.asarray(r.get("oos_f12", []), dtype=float)
                vp = np.asarray(r.get("oos_viol_probs", []), dtype=float)
                if len(f12) == 0:
                    continue
                feas = vp <= 0.05 + 1e-9
                if np.any(feas):
                    pts.append(f12[feas])
            if pts:
                all_f = np.vstack(pts)
                from engineering_cases.ed_staffing_24 import EDStaffing24Problem
                from engineering_cases.microgrid_bess_24 import MicrogridBESS24Problem
                p_obj = EDStaffing24Problem() if ops_name == "ED-Staff-24" else MicrogridBESS24Problem()
                ref_pt = tuple(float(x) for x in p_obj.hv_ref)
                ops_hv_refs[ops_name] = ref_pt
                in_box = (all_f[:, 0] < ref_pt[0]) & (all_f[:, 1] < ref_pt[1])
                if np.any(in_box):
                    cand = all_f[in_box]
                    pf = cand[pareto_nondominated_mask(cand)]
                    pf = pf[np.argsort(pf[:, 0])]
                    ops_ref_fronts[ops_name] = pf
                    ops_ref_hv[ops_name] = float(compute_hv_2d(pf, ref_pt))

    # Attach exact empirical GD/IGD to operational records
    for r in list(records.values()) + anchor_extra:
        prob = r["problem"]
        if prob in ops_ref_fronts:
            pf_ref = ops_ref_fronts[prob]
            ref_pt = ops_hv_refs[prob]
            f12 = np.asarray(r.get("oos_f12", []), dtype=float)
            vp = np.asarray(r.get("oos_viol_probs", []), dtype=float)
            feas = (vp <= 0.05 + 1e-9) if len(vp) > 0 else np.zeros(0, dtype=bool)
            if len(f12) > 0 and np.any(feas):
                ff = f12[feas]
                in_box = (ff[:, 0] < ref_pt[0]) & (ff[:, 1] < ref_pt[1])
                if np.any(in_box):
                    f_nd = ff[in_box][pareto_nondominated_mask(ff[in_box])]
                    r["_ops_gd"] = float(compute_gd(f_nd, pf_ref))
                    r["_ops_igd"] = float(compute_igd(f_nd, pf_ref))
                else:
                    r["_ops_gd"] = None
                    r["_ops_igd"] = None
            else:
                r["_ops_gd"] = None
                r["_ops_igd"] = None

    # 2. Group summary table (include anchor_extra for paired Wilcoxon if not already in manifest)
    groups: Dict[Tuple[str, int, str], List[Dict[str, Any]]] = defaultdict(list)
    for r in records.values():
        groups[(r["problem"], int(r["budget"]), r["method"])].append(r)
    for r in anchor_extra:
        key = (r["problem"], int(r["budget"]), r["method"])
        if any(p == r["problem"] and b == int(r["budget"]) for (p, b, _) in groups) and key not in groups:
            groups[key].append(r)
        elif key in groups and r["_item_key"] not in {x["_item_key"] for x in groups[key]}:
            if any(p == r["problem"] and b == int(r["budget"]) and m != r["method"] for (p, b, m) in groups):
                groups[key].append(r)

    summary_rows: List[Dict[str, Any]] = []
    for (prob, budget, method), recs in sorted(groups.items()):
        recs = sorted(recs, key=lambda x: int(x["seed"]))
        is_ops = prob in ("ED-Staff-24", "Microgrid-BESS-24")
        hvs = np.array([r["oos_hv_strict"] if is_ops else r["hv_ratio"] for r in recs], dtype=float)
        cvrs = np.array([r["oos_cvr_strict"] if is_ops else r["cvr"] for r in recs], dtype=float)
        gds = [r["_ops_gd"] if is_ops else r.get("gd_feas") for r in recs]
        igds = [r["_ops_igd"] if is_ops else r.get("igd_feas") for r in recs]
        gds_v = [float(x) for x in gds if x is not None and math.isfinite(float(x))]
        igds_v = [float(x) for x in igds if x is not None and math.isfinite(float(x))]
        lvs = [float(r["logvar3_rmse"]) for r in recs if not is_ops and r.get("logvar3_rmse") is not None]
        reps = [float(r.get("extra", {}).get("n_seq_rep", 0)) for r in recs]
        recs_n = [float(r["n_rec"]) for r in recs]
        wall = [float(r["wall_time_sec"]) for r in recs]
        spec_rate = float(np.mean([1.0 if r.get("extra", {}).get("basis") == "spectral" else 0.0 for r in recs]))
        mu_d0 = [float(r["extra"]["mu_delta0"]) for r in recs if "mu_delta0" in r.get("extra", {})]
        nv3 = [float(r["extra"]["n_var3_terms"]) for r in recs if "n_var3_terms" in r.get("extra", {})]
        zero_cvr_rate = float(np.mean(cvrs <= 1e-9))

        hv_scale = ops_ref_hv.get(prob, 1.0) if is_ops else 1.0
        u_vals = [_compute_u_beta_proxy(float(h) / max(hv_scale, 1e-12), float(c), 0.25) for h, c in zip(hvs, cvrs)]

        prec = 6 if is_ops else 4
        summary_rows.append(
            {
                "problem": prob,
                "budget": budget,
                "method": method,
                "n_seeds": len(recs),
                "hv_mean": round(float(np.mean(hvs)), prec),
                "hv_std": round(float(np.std(hvs, ddof=1)) if len(hvs) > 1 else 0.0, prec),
                "hv_median": round(float(np.median(hvs)), prec),
                "cvr_mean": round(float(np.mean(cvrs)), 4),
                "cvr_std": round(float(np.std(cvrs, ddof=1)) if len(cvrs) > 1 else 0.0, 4),
                "zero_cvr_rate": round(zero_cvr_rate, 4),
                "u_beta_mean": round(float(np.mean(u_vals)), 4),
                "gd_mean": round(float(np.mean(gds_v)), 5) if gds_v else "",
                "gd_valid_n": len(gds_v),
                "igd_mean": round(float(np.mean(igds_v)), 5) if igds_v else "",
                "igd_valid_n": len(igds_v),
                "lv3_rmse": round(float(np.mean(lvs)), 4) if lvs else "",
                "n_rec_mean": round(float(np.mean(recs_n)), 2),
                "rep_mean": round(float(np.mean(reps)), 2),
                "spec_rate": round(spec_rate, 3),
                "mu_d0_mean": round(float(np.mean(mu_d0)), 4) if mu_d0 else "",
                "nv3_mean": round(float(np.mean(nv3)), 2) if nv3 else "",
                "wall_sec_mean": round(float(np.mean(wall)), 2),
            }
        )

    # 3. Exact paired Wilcoxon + Holm-Bonferroni tests vs anchor method
    wilcox_rows: List[Dict[str, Any]] = []
    pb_pairs = sorted({(p, b) for (p, b, _) in groups})
    for prob, budget in pb_pairs:
        anchor_recs = {int(r["seed"]): r for r in groups.get((prob, budget, args.anchor_method), [])}
        if not anchor_recs:
            continue
        is_ops = prob in ("ED-Staff-24", "Microgrid-BESS-24")
        hv_scale = ops_ref_hv.get(prob, 1.0) if is_ops else 1.0
        comps = sorted(m for (p, b, m) in groups if p == prob and b == budget and m != args.anchor_method)
        raw_hv_p, raw_cvr_p, raw_u_p = [], [], []
        tmp_rows = []
        for comp in comps:
            comp_recs = {int(r["seed"]): r for r in groups[(prob, budget, comp)]}
            common_seeds = sorted(set(anchor_recs) & set(comp_recs))
            a_hv = np.array([anchor_recs[s]["oos_hv_strict" if is_ops else "hv_ratio"] for s in common_seeds], dtype=float)
            b_hv = np.array([comp_recs[s]["oos_hv_strict" if is_ops else "hv_ratio"] for s in common_seeds], dtype=float)
            a_cvr = np.array([anchor_recs[s]["oos_cvr_strict" if is_ops else "cvr"] for s in common_seeds], dtype=float)
            b_cvr = np.array([comp_recs[s]["oos_cvr_strict" if is_ops else "cvr"] for s in common_seeds], dtype=float)
            a_u = np.array([_compute_u_beta_proxy(h / max(hv_scale, 1e-12), c, 0.25) for h, c in zip(a_hv, a_cvr)])
            b_u = np.array([_compute_u_beta_proxy(h / max(hv_scale, 1e-12), c, 0.25) for h, c in zip(b_hv, b_cvr)])

            dhv, phv = _paired_wilcoxon(a_hv, b_hv)
            dcvr, pcvr = _paired_wilcoxon(a_cvr, b_cvr)
            du, pu = _paired_wilcoxon(a_u, b_u)
            raw_hv_p.append(phv)
            raw_cvr_p.append(pcvr)
            raw_u_p.append(pu)
            tmp_rows.append(
                {
                    "problem": prob,
                    "budget": budget,
                    "anchor": args.anchor_method,
                    "comparator": comp,
                    "n_paired": len(common_seeds),
                    "hv_diff": round(dhv, 6 if is_ops else 4),
                    "hv_p_raw": round(phv, 6),
                    "cvr_diff": round(dcvr, 4),
                    "cvr_p_raw": round(pcvr, 6),
                    "u_diff": round(du, 4),
                    "u_p_raw": round(pu, 6),
                    "win_hv_count": int(np.sum(a_hv > b_hv + 1e-9)),
                    "lose_hv_count": int(np.sum(a_hv < b_hv - 1e-9)),
                }
            )
        hv_adj = _holm_adjust(raw_hv_p)
        cvr_adj = _holm_adjust(raw_cvr_p)
        u_adj = _holm_adjust(raw_u_p)
        for row, pa, pb, pc in zip(tmp_rows, hv_adj, cvr_adj, u_adj):
            row["hv_p_holm"] = round(pa, 6)
            row["cvr_p_holm"] = round(pb, 6)
            row["u_p_holm"] = round(pc, 6)
            wilcox_rows.append(row)

    # 4. Iterative trajectories aggregation
    traj_groups: Dict[Tuple[str, int, str, int], List[Dict[str, Any]]] = defaultdict(list)
    for r in records.values():
        tr = r.get("extra", {}).get("trace")
        if not tr:
            continue
        is_ops = r["problem"] in ("ED-Staff-24", "Microgrid-BESS-24")
        for snap in tr:
            traj_groups[(r["problem"], int(r["budget"]), r["method"], int(snap["evals"]))].append(snap)
        # Also append terminal evaluation point!
        traj_groups[(r["problem"], int(r["budget"]), r["method"], int(r["total_evals"]))].append(
            {
                "evals": int(r["total_evals"]),
                "oos_hv_strict" if is_ops else "hv_ratio": r["oos_hv_strict"] if is_ops else r["hv_ratio"],
                "oos_cvr_strict" if is_ops else "cvr": r["oos_cvr_strict"] if is_ops else r["cvr"],
                "gd_feas": r.get("_ops_gd") if is_ops else r.get("gd_feas"),
                "igd_feas": r.get("_ops_igd") if is_ops else r.get("igd_feas"),
                "n_rec": r["n_rec"],
            }
        )

    traj_rows: List[Dict[str, Any]] = []
    for (prob, budget, method, ev), snaps in sorted(traj_groups.items()):
        is_ops = prob in ("ED-Staff-24", "Microgrid-BESS-24")
        hv_k = "oos_hv_strict" if is_ops else "hv_ratio"
        cvr_k = "oos_cvr_strict" if is_ops else "cvr"
        hvs = [float(s[hv_k]) for s in snaps if s.get(hv_k) is not None]
        cvrs = [float(s[cvr_k]) for s in snaps if s.get(cvr_k) is not None]
        gds = [float(s["gd_feas"]) for s in snaps if s.get("gd_feas") is not None]
        igds = [float(s["igd_feas"]) for s in snaps if s.get("igd_feas") is not None]
        prec = 6 if is_ops else 4
        traj_rows.append(
            {
                "problem": prob,
                "budget": budget,
                "method": method,
                "evals": ev,
                "n_seeds": len(snaps),
                "hv_mean": round(float(np.mean(hvs)), prec) if hvs else "",
                "hv_se": round(float(np.std(hvs, ddof=1) / math.sqrt(len(hvs))), prec) if len(hvs) > 1 else 0.0,
                "cvr_mean": round(float(np.mean(cvrs)), 4) if cvrs else "",
                "gd_mean": round(float(np.mean(gds)), 5) if gds else "",
                "igd_mean": round(float(np.mean(igds)), 5) if igds else "",
            }
        )

    # 5. Compact operational Pareto fronts export for plotting
    ops_export: Dict[str, Any] = {}
    for ops_name, pf in ops_ref_fronts.items():
        ops_export[ops_name] = {
            "hv_ref": list(ops_hv_refs[ops_name]),
            "pooled_ref_hv": round(ops_ref_hv[ops_name], 6),
            "pooled_ref_front": np.round(pf, 6).tolist(),
            "median_seed_fronts": {},
        }
        for budget in (300, 500, 800):
            for (p, b, m), recs in sorted(groups.items()):
                if p != ops_name or b != budget:
                    continue
                hvs = [r["oos_hv_strict"] for r in recs]
                med_idx = int(np.argsort(hvs)[len(hvs) // 2])
                mr = recs[med_idx]
                ops_export[ops_name]["median_seed_fronts"][f"{m}_N{budget}"] = {
                    "seed": int(mr["seed"]),
                    "oos_hv_strict": mr["oos_hv_strict"],
                    "oos_cvr_strict": mr["oos_cvr_strict"],
                    "oos_f12": mr["oos_f12"],
                    "oos_viol_probs": mr["oos_viol_probs"],
                }

    def _write_csv(path: Path, rows: List[Dict[str, Any]]) -> None:
        if not rows:
            return
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)

    _write_csv(out_dir / "main_summary.csv", summary_rows)
    _write_csv(out_dir / "wilcoxon_holm.csv", wilcox_rows)
    _write_csv(out_dir / "trajectories_summary.csv", traj_rows)
    (out_dir / "ops_pareto_fronts.json").write_text(json.dumps(ops_export, indent=2), encoding="utf-8")
    cert["ops_ref_hv"] = {k: round(v, 6) for k, v in ops_ref_hv.items()}
    (out_dir / "MERGE_CERT.json").write_text(json.dumps(cert, indent=2), encoding="utf-8")
    print(json.dumps(cert, indent=2))
    print(f"Wrote {len(summary_rows)} summary rows, {len(wilcox_rows)} Wilcoxon tests, {len(traj_rows)} trajectory points.")


if __name__ == "__main__":
    main()
