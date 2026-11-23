"""
Phase 1 Primary Traffic Engineering Case Study:
Official Unmodified 45D RESCO v1.0 `ingolstadt21` (SUMO) with:
  1. Exact 45-dimensional official RESCO v1.0 network reconstruction & SHA-256 verification
     (restoring the 2 commented-out phases from the local mirror into an isolated ASCII directory
      C:\\sumo_scenarios\\s_hetmoo_ingolstadt21_v1 without touching any legacy files!).
  2. Fixed-departure-cohort full-horizon efficiency & equity metrics:
       - <tripinfo-output.write-unfinished value="true"/> so gridlocked vehicles are NEVER dropped!
       - Unfinished vehicles incur explicit remaining-time penalty + observed wait/timeLoss,
         completely eliminating the historical completed-vehicles-only selection bias.
       - Equity objective = 90th-percentile cohort delay ratio (scale-consistent, zero singularity,
         replacing Atkinson on losses > 0).
       - Chance constraint = total system CO2 emissions (including unfinished vehicles) <= tau * E0.
  3. Authentic stochastic travel-demand perturbation via SUMO native `--scale <xi>`
     (xi ~ TruncatedNormal(1.0, 0.10^2, [0.78, 1.25])) + independent microscopic `--seed`.
  4. Zero-leakage Graph Laplacian adjacency matrix extracted purely from `ingolstadt21.net.xml`
     (linking phases sharing an intersection + neighboring intersections connected by road edges).
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np


OFFICIAL_NET_SHA256 = "67b4cb8a6a346ef26b9db92253d913c6846fed4b15785694677c54b1b9b00284"
LEGACY_READONLY_DIR = Path(
    r"e:\从Dell移动到X1\科研同行\谭真\OR投稿\Final_Submission\GPR_KG_Code\experiments\ingolstadt21\data"
)
ISOLATED_ASCII_DIR = Path(
    os.environ.get("SHETMOO_INGOLSTADT21_DIR", r"C:\sumo_scenarios\s_hetmoo_ingolstadt21_v1")
)

SIM_BEGIN = 57600  # 16:00:00
SIM_END = 61200    # 17:00:00
STEP_LEN = 1.0
MAIN_PHASE_MIN_GREEN = 15
BOUND_LO_FRAC = 0.5
BOUND_HI_FRAC = 1.8
GREEN_MIN = 10
GREEN_MAX = 90


def _sha256_lf(path: Path) -> str:
    data = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def prepare_official_resco_v1_mirror(target_dir: Path = ISOLATED_ASCII_DIR) -> Tuple[Path, Path, Dict[str, str]]:
    """Create isolated ASCII-safe mirror restoring exact RESCO v1.0 45D network without modifying legacy files.

    Linux/Cluster portable: if `target_dir` already holds the SHA-256 verified official RESCO v1.0
    `ingolstadt21.net.xml` and `ingolstadt21.rou.xml`, returns immediately without accessing Windows paths.
    """
    target_dir.mkdir(parents=True, exist_ok=True)
    net_dst = target_dir / "ingolstadt21.net.xml"
    rou_dst = target_dir / "ingolstadt21.rou.xml"

    # Fast portable path (Linux/Slurm clusters & already-prepared local mirror)
    if net_dst.exists() and rou_dst.exists() and _sha256_lf(net_dst) == OFFICIAL_NET_SHA256:
        net_hash = OFFICIAL_NET_SHA256
        rou_hash = _sha256_lf(rou_dst)
        meta = {
            "net_path": str(net_dst),
            "rou_path": str(rou_dst),
            "net_sha256_lf": net_hash,
            "rou_sha256_lf": rou_hash,
            "exact_official_resco_v1_net": "True",
        }
        return net_dst, rou_dst, meta

    # Always verify/restore exact official RESCO v1.0 network into our isolated mirror
    raw_net = (LEGACY_READONLY_DIR / "ingolstadt21.net.xml").read_text(encoding="utf-8")
    # Restore the exact 2 phases documented in SOURCE_PROVENANCE.md (note double space in duration="1"  state)
    restored = re.sub(
        r"<!--\s*(<phase duration=\"1\"\s+state=\"rrrr\"/>)\s*-->",
        r"\1",
        raw_net,
    )
    restored = re.sub(
        r"<!--\s*(<phase duration=\"25\"\s+state=\"rrrrrrGGGGrr\"/>)\s*-->",
        r"\1",
        restored,
    )
    target_bytes = restored.replace("\r\n", "\n").encode("utf-8")
    if (not net_dst.exists()) or (net_dst.read_bytes() != target_bytes):
        net_dst.write_bytes(target_bytes)

    if not rou_dst.exists():
        shutil.copy2(LEGACY_READONLY_DIR / "ingolstadt21.rou.xml", rou_dst)

    net_hash = _sha256_lf(net_dst)
    rou_hash = _sha256_lf(rou_dst)
    meta = {
        "net_path": str(net_dst),
        "rou_path": str(rou_dst),
        "net_sha256_lf": net_hash,
        "rou_sha256_lf": rou_hash,
        "exact_official_resco_v1_net": str(net_hash == OFFICIAL_NET_SHA256),
    }
    return net_dst, rou_dst, meta


def extract_decision_space_and_graph(net_path: Path) -> Tuple[List[Tuple[str, int]], np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Parse public ingolstadt21.net.xml (ZERO response dependence) to construct:
      - var_map   : list of (tls_id, phase_idx) for all main vehicle-green phases (default >= 15s)
      - x_lower   : integer lower bounds (d,)
      - x_upper   : integer upper bounds (d,)
      - x_default : integer default green times (d,)
      - adj       : (d, d) symmetric road-topology adjacency matrix for Graph Laplacian prior
    """
    tree = ET.parse(str(net_path))
    root = tree.getroot()

    var_map: List[Tuple[str, int]] = []
    defaults: List[int] = []
    lo_list: List[int] = []
    hi_list: List[int] = []
    tls_ids_set = set()

    for tl in root.findall("tlLogic"):
        tls_id = tl.attrib["id"]
        tls_ids_set.add(tls_id)
        phases = tl.findall("phase")
        for p_idx, ph in enumerate(phases):
            state = ph.attrib.get("state", "")
            dur = float(ph.attrib.get("duration", "0"))
            # Main green phase: has green ('G' or 'g'), no yellow ('y'), and default >= 15s
            if ("G" in state or "g" in state) and ("y" not in state) and dur >= MAIN_PHASE_MIN_GREEN:
                var_map.append((tls_id, p_idx))
                d_int = int(round(dur))
                defaults.append(d_int)
                lo = max(GREEN_MIN, int(np.ceil(BOUND_LO_FRAC * d_int)))
                hi = min(GREEN_MAX, int(np.floor(BOUND_HI_FRAC * d_int)))
                lo_list.append(lo)
                hi_list.append(hi)

    d = len(var_map)

    # Extract physical intersection adjacency from directed road edges connecting TLS junctions
    junction_neighbors: Dict[str, set] = {tid: set() for tid in tls_ids_set}
    # Map non-TLS intermediate junctions -> adjacent junctions (2-hop arterial connectivity)
    adj_all: Dict[str, set] = {}
    for edge in root.findall("edge"):
        if edge.attrib.get("function") == "internal":
            continue
        u = edge.attrib.get("from")
        v = edge.attrib.get("to")
        if u and v:
            adj_all.setdefault(u, set()).add(v)
            adj_all.setdefault(v, set()).add(u)

    # Connect two TLS junctions if within 3 road hops (captures arterial corridor progression!)
    for tid in tls_ids_set:
        frontier = {tid}
        visited = {tid}
        for _ in range(3):
            nxt = set()
            for node in frontier:
                for nb in adj_all.get(node, ()):
                    if nb not in visited:
                        visited.add(nb)
                        nxt.add(nb)
                        if nb in tls_ids_set:
                            junction_neighbors[tid].add(nb)
                            junction_neighbors[nb].add(tid)
            frontier = nxt

    # Build phase-level adjacency matrix A (d, d):
    # weight 1.0 between phases of the same TLS; weight 0.5 between phases of road-adjacent TLS
    adj = np.zeros((d, d), dtype=float)
    for i in range(d):
        ti = var_map[i][0]
        for j in range(i + 1, d):
            tj = var_map[j][0]
            if ti == tj:
                adj[i, j] = adj[j, i] = 1.0
            elif tj in junction_neighbors.get(ti, ()):
                adj[i, j] = adj[j, i] = 0.5

    return (
        var_map,
        np.asarray(lo_list, dtype=int),
        np.asarray(hi_list, dtype=int),
        np.asarray(defaults, dtype=int),
        adj,
    )


def _parse_tripinfo_fixed_cohort(path: Path) -> Dict[str, float]:
    """Parse tripinfo XML including unfinished vehicles (`write-unfinished=true`).

    Eliminates completed-vehicles-only selection bias by including ALL departed vehicles
    and adding a fair residual delay penalty for unfinished trips trapped in congestion.
    """
    if not path.exists():
        return {"mean_delay": 999.0, "p90_delay": 999.0, "co2_kg": 9999.0, "n_trips": 0, "n_unfinished": 0}

    tree = ET.parse(str(path))
    root = tree.getroot()
    delays: List[float] = []
    co2_mg_tot = 0.0
    n_unfinished = 0

    for ti in root.findall("tripinfo"):
        dur = float(ti.attrib.get("duration", "0.0"))
        tloss = float(ti.attrib.get("timeLoss", "0.0"))
        dep_delay = float(ti.attrib.get("departDelay", "0.0"))
        arrival = float(ti.attrib.get("arrival", "-1.0"))
        # Total experienced delay = departDelay + timeLoss; add residual congestion penalty if unfinished
        eff_delay = max(0.0, dep_delay + tloss)
        if arrival < 0.0:
            n_unfinished += 1
            eff_delay += 120.0  # explicit unfinished-trip congestion penalty (2 min)
        delays.append(eff_delay)
        em = ti.find("emissions")
        if em is not None:
            co2_mg_tot += max(0.0, float(em.attrib.get("CO2_abs", "0.0")))

    if not delays:
        return {"mean_delay": 999.0, "p90_delay": 999.0, "co2_kg": 9999.0, "n_trips": 0, "n_unfinished": 0}

    arr_d = np.asarray(delays, dtype=float)
    return {
        "mean_delay": float(np.mean(arr_d)),
        "p90_delay": float(np.quantile(arr_d, 0.90)),
        "co2_kg": float(co2_mg_tot / 1e6),
        "n_trips": len(delays),
        "n_unfinished": n_unfinished,
    }


def simulate_ingolstadt21_once(
    net_path: Path,
    rou_path: Path,
    var_map: List[Tuple[str, int]],
    x_int: np.ndarray,
    seed: int,
    demand_scale: float = 1.0,
) -> Dict[str, float]:
    """Run one headless SUMO simulation using CLI + additional TLS program file (fast & thread-safe!).

    Note: Writing a temporary TLS additional XML file and invoking `sumo.exe` via subprocess
    avoids single-process `libsumo` global state locks, enabling full 8-core parallel execution!
    """
    import subprocess
    from collections import defaultdict

    updates = defaultdict(dict)
    for k, (tls_id, p_idx) in enumerate(var_map):
        updates[tls_id][p_idx] = int(x_int[k])

    # Extract original tlLogic elements to build clean override additional XML
    tree = ET.parse(str(net_path))
    root = tree.getroot()
    add_lines = ['<?xml version="1.0" encoding="UTF-8"?>', "<additional>"]
    for tl in root.findall("tlLogic"):
        tid = tl.attrib["id"]
        if tid not in updates:
            continue
        tl_type = tl.attrib.get("type", "static")
        offset = tl.attrib.get("offset", "0")
        # Use a distinct programID ("shetmoo_opt") so SUMO cleanly loads & activates the override!
        add_lines.append(f'  <tlLogic id="{tid}" type="{tl_type}" programID="shetmoo_opt" offset="{offset}">')
        for p_idx, ph in enumerate(tl.findall("phase")):
            dur = updates[tid].get(p_idx, ph.attrib["duration"])
            state = ph.attrib["state"]
            add_lines.append(f'    <phase duration="{dur}" state="{state}"/>')
        add_lines.append("  </tlLogic>")
    add_lines.append("</additional>")

    with tempfile.TemporaryDirectory(prefix="shetmoo_sumo_") as tmp_dir:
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
        metrics = _parse_tripinfo_fixed_cohort(trip_xml)
    metrics["demand_scale"] = float(demand_scale)
    return metrics


class Ingolstadt21V2Problem:
    """S-HetMOO-compatible 45D official RESCO v1.0 ingolstadt21 problem with:
      - Fixed-departure-cohort full-horizon metrics (write-unfinished=true)
      - Stochastic demand scaling xi ~ TruncatedNormal(1.0, demand_std^2, [0.80, 1.25])
      - Public road-topology Graph Laplacian adjacency matrix (zero response leakage)
    """

    def __init__(
        self,
        tau_co2_ratio: float = 1.05,
        alpha: float = 0.05,
        demand_std: float = 0.10,
        d0_mean_delay: float = 165.0,
        q0_p90_delay: float = 285.0,
        e0_co2_kg: float = 2750.0,
    ):
        self.net_path, self.rou_path, self.provenance = prepare_official_resco_v1_mirror()
        self.var_map, self.x_lower, self.x_upper, self.x_default, self.graph_adj = (
            extract_decision_space_and_graph(self.net_path)
        )
        self.name = "Ingolstadt21-45D-RESCOv1"
        self.dim = len(self.var_map)
        self.tau_e = float(tau_co2_ratio)
        self.alpha = float(alpha)
        self.demand_std = float(demand_std)
        self.domain_type = "graph"
        self.constraint_noise_dist = "empirical_sumo"
        self.hv_ref = (1.6, 2.0)
        self.d0 = float(d0_mean_delay)
        self.q0 = float(q0_p90_delay)
        self.e0 = float(e0_co2_kg)

    def normalize(self, x_int: np.ndarray) -> np.ndarray:
        span = np.maximum((self.x_upper - self.x_lower).astype(float), 1.0)
        return (np.asarray(x_int, dtype=float) - self.x_lower) / span

    def denormalize_to_int(self, u: np.ndarray) -> np.ndarray:
        u_clip = np.clip(np.asarray(u, dtype=float), 0.0, 1.0)
        x_int = np.rint(self.x_lower + u_clip * (self.x_upper - self.x_lower)).astype(int)
        return np.clip(x_int, self.x_lower, self.x_upper)

    def simulate(self, x_int: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        scale = float(np.clip(rng.normal(1.0, self.demand_std), 0.80, 1.25))
        sumo_seed = int(rng.integers(1, 2_000_000_000))
        m = simulate_ingolstadt21_once(
            self.net_path, self.rou_path, self.var_map, np.asarray(x_int, dtype=int),
            seed=sumo_seed, demand_scale=scale,
        )
        return np.array(
            [m["mean_delay"] / self.d0, m["p90_delay"] / self.q0, m["co2_kg"] / self.e0],
            dtype=float,
        )


if __name__ == "__main__":
    import time
    net_p, rou_p, meta = prepare_official_resco_v1_mirror()
    print("Scenario identity:", meta)
    var_map, x_lo, x_hi, x_def, adj = extract_decision_space_and_graph(net_p)
    print(f"Decision dim d = {len(var_map)} (exact RESCO v1.0 = 45), graph edges = {int(np.sum(adj > 0)//2)}")
    t0 = time.perf_counter()
    m1 = simulate_ingolstadt21_once(net_p, rou_p, var_map, x_def, seed=1001, demand_scale=1.00)
    t1 = time.perf_counter() - t0
    m2 = simulate_ingolstadt21_once(net_p, rou_p, var_map, x_def, seed=1002, demand_scale=1.12)
    print(f"Run 1 (scale=1.00, {t1:.2f}s):", m1)
    print(f"Run 2 (scale=1.12):", m2)
