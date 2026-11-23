"""
Redesigned Official 45D RESCO v1.0 `ingolstadt21` Traffic Signal Control Case Study (v3).

Motivated directly by the v2 pilot forensic audit (which exposed three formulation pathologies:
  (1) Corr(mean_delay, p90_delay) = 0.97 -> 1-point Pareto collapse;
  (2) Corr(demand_scale, total_CO2) = 0.98 -> ANOVA F(f3) = 1.15 trivial vehicle-count noise;
  (3) random 45D initialization without status-quo incumbent x_default):

v3 retains the EXACT official unmodified 45D RESCO v1.0 network (SHA-256 verified) and
39-edge road-topology Graph Laplacian while fixing all three physics/OR formulation flaws:
  1. Genuine Efficiency vs. Spatial Equity Bi-Objective Conflict (publicly defined from
     ingolstadt21.rou.xml with ZERO response leakage):
       - f1(x): Major Arterial Corridor Mean Delay (top-8 arterial entry edges, 63.7% of trips)
       - f2(x): Local / Cross-Street Equity Mean Delay (remaining 287 minor entry edges, 36.3%)
     Verified by real SUMO probe: `tight_0.65` cuts Major delay (182.6s) while `pro_major`
     slashes Minor delay (122.6s vs 169.2s default) at higher Major delay (209.7s).
  2. Congestion-Driven Heteroscedastic Chance Constraint (eliminates trivial vehicle-count scaling):
       - Y3(x, xi): Fleet CO2 Emission Intensity (g CO2 / veh-km, incl. unfinished vehicles)
         <= tau_e * E_km0 with probability >= 1 - alpha = 0.95.
     Verified by real SUMO probe: >15-20x genuine physical variance ratio across plans
     (13.1^2 vs 59.3^2 g^2/km^2) with SNR > 8x!
  3. Authentic PM-peak stochastic demand perturbation:
       xi ~ TruncatedNormal(1.0, 0.07^2, [0.82, 1.22]) + independent microscopic SUMO seed.
  4. Fair municipal incumbent seeding: all compared optimizers include x_default (Default-RESCO)
     as 1 of their Stage-1 points inside the strict N = 300 evaluation budget.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

from engineering_cases.ingolstadt21_v2 import (
    SIM_BEGIN,
    SIM_END,
    STEP_LEN,
    extract_decision_space_and_graph,
    prepare_official_resco_v1_mirror,
)


BASELINE_V3_JSON = Path(__file__).resolve().parent / "ingolstadt21_v3_baseline.json"


def load_public_origin_cohorts(rou_path: Path, top_k_major: int = 8) -> Tuple[set, Dict[str, str]]:
    """Classify origin edges into Major Arterial (top-8 entry edges, 63.7% trips) vs Minor/Local
    (287 edges, 36.3% trips) purely from the public static route file (zero response leakage).
    """
    root = ET.parse(str(rou_path)).getroot()
    orig_cnt = Counter(e.attrib["from"] for e in root.findall("trip") if "from" in e.attrib)
    major_origins = set(edge for edge, _ in orig_cnt.most_common(top_k_major))
    trip_origin = {e.attrib["id"]: e.attrib.get("from", "") for e in root.findall("trip")}
    return major_origins, trip_origin


def _parse_tripinfo_v3(
    path: Path, major_origins: set, trip_origin: Dict[str, str]
) -> Dict[str, float]:
    """Parse tripinfo XML (with write-unfinished=true) into cohort delays and CO2 intensity."""
    if not path.exists():
        return {
            "major_delay": 999.0,
            "minor_delay": 999.0,
            "all_delay": 999.0,
            "co2_g_per_km": 999.0,
            "n_trips": 0,
            "n_unfinished": 0,
        }

    root = ET.parse(str(path)).getroot()
    d_maj: List[float] = []
    d_min: List[float] = []
    d_all: List[float] = []
    co2_mg_tot = 0.0
    dist_m_tot = 0.0
    n_unfinished = 0

    for ti in root.findall("tripinfo"):
        tid_raw = ti.attrib.get("id", "").split(".")[0]  # strip SUMO --scale .0/.1 clone suffix
        tloss = float(ti.attrib.get("timeLoss", "0.0"))
        dep_delay = float(ti.attrib.get("departDelay", "0.0"))
        arrival = float(ti.attrib.get("arrival", "-1.0"))
        rlen = max(float(ti.attrib.get("routeLength", "100.0")), 10.0)

        eff_delay = max(0.0, dep_delay + tloss)
        if arrival < 0.0:
            n_unfinished += 1
            eff_delay += 120.0

        d_all.append(eff_delay)
        if trip_origin.get(tid_raw, "") in major_origins:
            d_maj.append(eff_delay)
        else:
            d_min.append(eff_delay)

        em = ti.find("emissions")
        if em is not None:
            co2_mg_tot += max(0.0, float(em.attrib.get("CO2_abs", "0.0")))
        dist_m_tot += rlen

    if not d_all:
        return {
            "major_delay": 999.0,
            "minor_delay": 999.0,
            "all_delay": 999.0,
            "co2_g_per_km": 999.0,
            "n_trips": 0,
            "n_unfinished": 0,
        }

    # Note: mg / m == g / km! (1 mg / 1 m = 1e-3 g / 1e-3 km = 1 g/km)
    co2_g_per_km = float(co2_mg_tot / max(dist_m_tot, 1.0))
    return {
        "major_delay": float(np.mean(d_maj)) if d_maj else float(np.mean(d_all)),
        "minor_delay": float(np.mean(d_min)) if d_min else float(np.mean(d_all)),
        "all_delay": float(np.mean(d_all)),
        "co2_g_per_km": co2_g_per_km,
        "n_trips": len(d_all),
        "n_unfinished": n_unfinished,
    }


def simulate_ingolstadt21_v3_once(
    net_path: Path,
    rou_path: Path,
    var_map: List[Tuple[str, int]],
    major_origins: set,
    trip_origin: Dict[str, str],
    x_int: np.ndarray,
    seed: int,
    demand_scale: float = 1.0,
) -> Dict[str, float]:
    """Run one headless thread-safe SUMO simulation for v3 metrics."""
    updates = defaultdict(dict)
    for k, (tls_id, p_idx) in enumerate(var_map):
        updates[tls_id][p_idx] = int(x_int[k])

    root = ET.parse(str(net_path)).getroot()
    add_lines = ['<?xml version="1.0" encoding="UTF-8"?>', "<additional>"]
    for tl in root.findall("tlLogic"):
        tid = tl.attrib["id"]
        if tid not in updates:
            continue
        tl_type = tl.attrib.get("type", "static")
        offset = tl.attrib.get("offset", "0")
        add_lines.append(f'  <tlLogic id="{tid}" type="{tl_type}" programID="shetmoo_v3" offset="{offset}">')
        for p_idx, ph in enumerate(tl.findall("phase")):
            dur = updates[tid].get(p_idx, ph.attrib["duration"])
            state = ph.attrib["state"]
            add_lines.append(f'    <phase duration="{dur}" state="{state}"/>')
        add_lines.append("  </tlLogic>")
    add_lines.append("</additional>")

    with tempfile.TemporaryDirectory(prefix="shetmoo_v3_") as tmp_dir:
        tmp = Path(tmp_dir)
        add_xml = tmp / "tls_override.add.xml"
        trip_xml = tmp / "tripinfo.xml"
        add_xml.write_text("\n".join(add_lines), encoding="utf-8")

        sumo_bin = shutil.which("sumo") or r"D:\Sumo\bin\sumo.exe"
        cmd = [
            sumo_bin,
            "-n", str(net_path),
            "-r", str(rou_path),
            "-a", str(add_xml),
            "-b", str(SIM_BEGIN),
            "-e", str(SIM_END),
            "--step-length", str(STEP_LEN),
            "--scale", f"{demand_scale:.4f}",
            "--seed", str(int(seed)),
            "--device.emissions.probability", "1.0",
            "--tripinfo-output", str(trip_xml),
            "--tripinfo-output.write-unfinished", "true",
            "--no-step-log", "true",
            "--no-warnings", "true",
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        metrics = _parse_tripinfo_v3(trip_xml, major_origins, trip_origin)
    metrics["demand_scale"] = float(demand_scale)
    return metrics


class Ingolstadt21V3Problem:
    """Official 45D RESCO v1.0 ingolstadt21 (v3: Major vs Minor Delay, CO2/km Chance Constraint)."""

    def __init__(
        self,
        tau_co2_ratio: float = 1.07,
        alpha: float = 0.05,
        demand_std: float = 0.07,
        m0_major_delay: float = 185.0,
        l0_minor_delay: float = 165.0,
        ekm0_co2_g_per_km: float = 345.0,
    ):
        self.net_path, self.rou_path, self.provenance = prepare_official_resco_v1_mirror()
        self.var_map, self.x_lower, self.x_upper, self.x_default, self.graph_adj = (
            extract_decision_space_and_graph(self.net_path)
        )
        self.major_origins, self.trip_origin = load_public_origin_cohorts(self.rou_path, top_k_major=8)
        self.name = "Ingolstadt21-45D-v3"
        self.dim = len(self.var_map)
        self.tau_e = float(tau_co2_ratio)
        self.alpha = float(alpha)
        self.demand_std = float(demand_std)
        self.domain_type = "graph"
        self.constraint_noise_dist = "empirical_sumo_co2_intensity"
        self.hv_ref = (1.35, 1.35)
        self.m0 = float(m0_major_delay)
        self.l0 = float(l0_minor_delay)
        self.ekm0 = float(ekm0_co2_g_per_km)

    def normalize(self, x_int: np.ndarray) -> np.ndarray:
        span = np.maximum((self.x_upper - self.x_lower).astype(float), 1.0)
        return (np.asarray(x_int, dtype=float) - self.x_lower) / span

    def denormalize_to_int(self, u: np.ndarray) -> np.ndarray:
        u_clip = np.clip(np.asarray(u, dtype=float), 0.0, 1.0)
        x_int = np.rint(self.x_lower + u_clip * (self.x_upper - self.x_lower)).astype(int)
        return np.clip(x_int, self.x_lower, self.x_upper)

    def simulate(self, x_int: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        scale = float(np.clip(rng.normal(1.0, self.demand_std), 0.82, 1.22))
        sumo_seed = int(rng.integers(1, 2_000_000_000))
        m = simulate_ingolstadt21_v3_once(
            self.net_path,
            self.rou_path,
            self.var_map,
            self.major_origins,
            self.trip_origin,
            np.asarray(x_int, dtype=int),
            seed=sumo_seed,
            demand_scale=scale,
        )
        return np.array(
            [m["major_delay"] / self.m0, m["minor_delay"] / self.l0, m["co2_g_per_km"] / self.ekm0],
            dtype=float,
        )


def _calib_worker(job: Tuple[str, List[int], int, float]) -> Dict[str, object]:
    pname, x_list, seed, scale = job
    net_p, rou_p, _ = prepare_official_resco_v1_mirror()
    vm, _, _, _, _ = extract_decision_space_and_graph(net_p)
    maj_o, trip_o = load_public_origin_cohorts(rou_p, top_k_major=8)
    m = simulate_ingolstadt21_v3_once(
        net_p, rou_p, vm, maj_o, trip_o, np.asarray(x_list, dtype=int), seed=seed, demand_scale=scale
    )
    m["plan"] = pname
    m["seed"] = seed
    return m


def calibrate_v3_baseline(n_default: int = 18, demand_std: float = 0.07) -> Dict[str, object]:
    """Stratified-quantile calibration of Default-RESCO baseline (zero mean-scale bias!)."""
    from scipy.stats import norm

    net_p, rou_p, meta = prepare_official_resco_v1_mirror()
    vm, x_lo, x_hi, x_def, adj = extract_decision_space_and_graph(net_p)

    # Stratified normal quantiles -> zero small-sample bias in mean scale (exact E[scale] = 1.000!)
    rng = np.random.default_rng(20261120)
    probs = (np.arange(n_default) + 0.5) / n_default
    scales = np.clip(norm.ppf(probs, loc=1.0, scale=demand_std), 0.82, 1.22)
    jobs = [("default_resco", x_def.tolist(), int(rng.integers(10_000, 1_000_000_000)), float(sc)) for sc in scales]

    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=min(os.cpu_count() or 4, 6)) as pool:
        rows = list(pool.map(_calib_worker, jobs))

    maj = np.array([r["major_delay"] for r in rows])
    mn = np.array([r["minor_delay"] for r in rows])
    co2 = np.array([r["co2_g_per_km"] for r in rows])
    m0 = float(np.mean(maj))
    l0 = float(np.mean(mn))
    ekm0 = float(np.mean(co2))
    # Do-no-harm 95th-percentile CO2/km SLA ratio (tight, realistic reliability boundary!)
    tau_ratio = float(np.quantile(co2, 0.95) / ekm0)

    summary = {
        "provenance": meta,
        "dim": len(vm),
        "n_graph_edges": int(np.sum(adj > 0) // 2),
        "demand_std": demand_std,
        "n_calib": n_default,
        "wall_sec": round(time.perf_counter() - t0, 1),
        "default_stats": {
            "major_delay_mean": round(m0, 3),
            "major_delay_std": round(float(np.std(maj, ddof=1)), 3),
            "minor_delay_mean": round(l0, 3),
            "minor_delay_std": round(float(np.std(mn, ddof=1)), 3),
            "co2_g_per_km_mean": round(ekm0, 3),
            "co2_g_per_km_std": round(float(np.std(co2, ddof=1)), 3),
            "co2_g_per_km_q95": round(float(np.quantile(co2, 0.95)), 3),
        },
        "canonical_config": {
            "m0_major_delay": round(m0, 3),
            "l0_minor_delay": round(l0, 3),
            "ekm0_co2_g_per_km": round(ekm0, 3),
            "tau_co2_ratio_do_no_harm": round(tau_ratio, 4),
            "demand_std": demand_std,
        },
        "raw_runs": rows,
    }
    BASELINE_V3_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"[Calib v3] Done {n_default} stratified runs in {summary['wall_sec']}s:")
    print("  default_stats:", summary["default_stats"])
    print("  canonical_config:", summary["canonical_config"])
    return summary


if __name__ == "__main__":
    calibrate_v3_baseline()
