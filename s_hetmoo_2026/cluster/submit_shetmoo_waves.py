"""
Submit ultra-high-parallel fine-grained S-HetMOO experiment shards to `scheduleurm`
across all 7 Linux HPC compute nodes (node001..node007, shared NFS /home/zhengliang01).

Key guarantees:
  1. Fine-grained shards (default 16 cores/shard, 20 GB RAM/shard) pack cleanly across
     all 7 HPC nodes (node001..node007 ~ 579 free physical cores -> ~30-35 concurrent
     shards = ~480-560 active CPU cores simultaneously!).
  2. Uses `--allowed-node node001 .. node007` (soft load-balanced across shared NFS,
     no brittle hard pins!) + `--reroute-on-node-down` + `--skip-launch-staging`
     (since /home/zhengliang01/scheduleurm_work/s_hetmoo_2026 is pre-provisioned on NFS).
  3. Every shard writes ONLY to its own isolated file:
       /home/zhengliang01/shetmoo_results/{wave}/shard_{start:05d}_{end:05d}.jsonl
       /home/zhengliang01/shetmoo_results/{wave}/shard_{start:05d}_{end:05d}.done.json
     Guarantees ZERO concurrent write collisions and 100% idempotent retry/reroute!
  4. Emits exact `SCHEDULEURM_PROGRESS` JSON lines for live ETA tracking.

Usage:
    python -u -m cluster.submit_shetmoo_waves --wave wave1_eng_and_abl --shard-size 40 --cpu 16 --ram-mb 20480
    python -u -m cluster.submit_shetmoo_waves --wave wave2_synth_n300_n500 --shard-size 50 --cpu 16 --ram-mb 20480
    python -u -m cluster.submit_shetmoo_waves --wave wave3_synth_n800 --shard-size 25 --cpu 16 --ram-mb 20480
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
from pathlib import Path
from typing import List


SCHED_ROOT = Path(r"C:\Users\Liang\Documents\Codex\tools\scheduleurm")
SCHED_EXE = SCHED_ROOT / "venv" / "Scripts" / "scheduleurm.exe"
ROOT = Path(__file__).resolve().parent.parent

HPC_NODES = ["node001", "node002", "node003", "node004", "node005", "node006", "node007"]
HPC_CWD = "/home/zhengliang01/scheduleurm_work/s_hetmoo_2026"
HPC_PY = "/home/zhengliang01/shetmoo_venv/bin/python"
HPC_OUT_ROOT = "/home/zhengliang01/shetmoo_results"


def _sched_env() -> dict:
    env = dict(os.environ)
    env["SCHEDULEURM_STATE_DIR"] = str(SCHED_ROOT / "state")
    env["SCHEDULEURM_NODES_FILE"] = str(SCHED_ROOT / "state" / "nodes.json")
    env["SCHEDULEURM_RESULT_SYNC_MAX_ATTEMPTS"] = "0"
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def main() -> None:
    parser = argparse.ArgumentParser(description="Submit fine-grained S-HetMOO shards via scheduleurm")
    parser.add_argument("--wave", required=True, type=str)
    parser.add_argument("--shard-size", required=True, type=int)
    parser.add_argument("--cpu", default=16, type=int)
    parser.add_argument("--ram-mb", default=20480, type=int)
    parser.add_argument("--priority", default="normal", choices=["low", "normal", "high"])
    parser.add_argument("--nodes", nargs="+", default=HPC_NODES)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--no-dispatch", action="store_true")
    args = parser.parse_args()

    manifest_local = ROOT / "cluster" / "manifests" / f"{args.wave}.json"
    m_data = json.loads(manifest_local.read_text(encoding="utf-8"))
    total = int(m_data["total_items"])
    n_shards = math.ceil(total / args.shard_size)

    print(
        f"[Submit] wave={args.wave} total_items={total} shard_size={args.shard_size} "
        f"-> {n_shards} shards x ({args.cpu} cores, {args.ram_mb} MB) across {args.nodes}",
        flush=True,
    )

    env = _sched_env()
    submitted: List[str] = []

    for idx in range(n_shards):
        s_idx = idx * args.shard_size
        e_idx = min(total, (idx + 1) * args.shard_size)
        tag = f"shard_{s_idx:05d}_{e_idx:05d}"
        sig = f"S-HetMOO-OR/{args.wave}/{tag}"
        desc = f"S-HetMOO OR {args.wave} {tag} ({e_idx - s_idx} runs, {args.cpu}w)"

        cmd = (
            f"OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 "
            f"{HPC_PY} -u -m cluster.shard_worker "
            f"--manifest cluster/manifests/{args.wave}.json "
            f"--start {s_idx} --end {e_idx} --workers {args.cpu} "
            f"--out-dir {HPC_OUT_ROOT}/{args.wave} --shard-tag {tag}"
        )

        cli = [
            str(SCHED_EXE), "submit",
            "--description", desc,
            "--cmd", cmd,
            "--cwd", HPC_CWD,
            "--signature", sig,
            "--project", "S-HetMOO-OR",
            "--vram", "0",
            "--cpu", str(args.cpu),
            "--ram-mb", str(args.ram_mb),
            "--priority", args.priority,
            "--max-auto-retry", "2",
            "--skip-launch-staging",
            "--reroute-on-node-down",
            "--allow-no-ckpt",
            "--allow-no-resume",
            "--allow-cpu-training",
            "--cpu-training-justification",
            "CPU-only discrete stochastic simulation optimization (GP + NUTS BO) across independent seeds",
            "--env",
            "OMP_NUM_THREADS=1",
            "MKL_NUM_THREADS=1",
            "OPENBLAS_NUM_THREADS=1",
            "NUMEXPR_NUM_THREADS=1",
            f"PYTHONPATH={HPC_CWD}",
        ]
        for n in args.nodes:
            cli.extend(["--allowed-node", n])

        if args.dry_run:
            if idx < 2 or idx == n_shards - 1:
                print(f"  [DRY-RUN {idx+1}/{n_shards}] {sig} | {cmd}")
            continue

        r = subprocess.run(cli, env=env, capture_output=True, text=True, encoding="utf-8")
        if r.returncode != 0:
            raise RuntimeError(f"Submit failed for {sig}: rc={r.returncode}\nSTDOUT: {r.stdout}\nSTDERR: {r.stderr}")
        out_line = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "OK"
        submitted.append(out_line)
        if (idx + 1) % 10 == 0 or (idx + 1) == n_shards:
            print(f"  Submitted {idx+1}/{n_shards}: {out_line}", flush=True)

    if not args.dry_run and not args.no_dispatch:
        print("\n[Dispatch] Triggering immediate `scheduleurm dispatch`...", flush=True)
        rd = subprocess.run([str(SCHED_EXE), "dispatch"], env=env, capture_output=True, text=True, encoding="utf-8")
        print(rd.stdout.strip())
        if rd.stderr.strip():
            print("DISPATCH STDERR:", rd.stderr.strip())


if __name__ == "__main__":
    main()
