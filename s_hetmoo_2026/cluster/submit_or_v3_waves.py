"""
Submit ultra-high-parallel fine-grained OR-v3 S-HetMOO shards to `scheduleurm`
across all 7 Linux HPC compute nodes (node001..node007, shared NFS /home/zhengliang01).

Isolated paths (zero overlap with 18e9e2e or 5c23163):
  - Code CWD:    /home/zhengliang01/scheduleurm_work/s_hetmoo_or_v3_20261123
  - Results out: /home/zhengliang01/shetmoo_or_v3_20261123_results/{wave}
  - Interpreter: /home/zhengliang01/shetmoo_venv/bin/python

Usage:
    python -u -m cluster.submit_or_v3_waves --wave gate_v3_pilot --shard-size 8 --cpu 8 --ram-mb 10240
    python -u -m cluster.submit_or_v3_waves --wave wave1_eng_and_abl --shard-size 8 --cpu 8 --ram-mb 12288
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
HPC_CWD = "/home/zhengliang01/scheduleurm_work/s_hetmoo_or_v3_20261123"
HPC_PY = "/home/zhengliang01/shetmoo_venv/bin/python"
HPC_OUT_ROOT = "/home/zhengliang01/shetmoo_or_v3_20261123_results"


def _sched_env() -> dict:
    env = dict(os.environ)
    env["SCHEDULEURM_STATE_DIR"] = str(SCHED_ROOT / "state")
    env["SCHEDULEURM_NODES_FILE"] = str(SCHED_ROOT / "state" / "nodes.json")
    env["SCHEDULEURM_RESULT_SYNC_MAX_ATTEMPTS"] = "0"
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def main() -> None:
    parser = argparse.ArgumentParser(description="Submit fine-grained OR-v3 S-HetMOO shards via scheduleurm")
    parser.add_argument("--wave", required=True, type=str)
    parser.add_argument("--shard-size", default=8, type=int)
    parser.add_argument("--cpu", default=8, type=int)
    parser.add_argument("--ram-mb", default=12288, type=int)
    parser.add_argument("--priority", default="normal", choices=["low", "normal", "high"])
    parser.add_argument("--nodes", nargs="+", default=HPC_NODES)
    parser.add_argument("--start-idx", default=0, type=int)
    parser.add_argument("--end-idx", default=-1, type=int)
    parser.add_argument("--cwd", default=HPC_CWD, type=str)
    parser.add_argument("--py", default=HPC_PY, type=str)
    parser.add_argument("--out-root", default=HPC_OUT_ROOT, type=str)
    parser.add_argument("--sig-prefix", default="S-HetMOO-ORv3", type=str)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--no-dispatch", action="store_true")
    args = parser.parse_args()

    manifest_rel = f"cluster/manifests/or_v3_20261123/{args.wave}.json"
    manifest_local = ROOT / manifest_rel
    m_data = json.loads(manifest_local.read_text(encoding="utf-8"))
    total_all = int(m_data["total_items"])
    range_start = max(0, int(args.start_idx))
    range_end = total_all if args.end_idx < 0 else min(total_all, int(args.end_idx))
    span = max(0, range_end - range_start)
    n_shards = math.ceil(span / args.shard_size)

    print(
        f"[Submit OR-v3] wave={args.wave} slice=[{range_start}:{range_end}]/{total_all} shard_size={args.shard_size} "
        f"-> {n_shards} shards x ({args.cpu} cores, {args.ram_mb} MB, prio={args.priority}) across {args.nodes}",
        flush=True,
    )

    env = _sched_env()
    submitted: List[str] = []

    for idx in range(n_shards):
        s_idx = range_start + idx * args.shard_size
        e_idx = min(range_end, range_start + (idx + 1) * args.shard_size)
        tag = f"shard_{s_idx:05d}_{e_idx:05d}"
        sig = f"{args.sig_prefix}/{args.wave}/{tag}"
        desc = f"S-HetMOO ORv3 {args.wave} {tag} ({e_idx - s_idx} runs, {args.cpu}w)"

        cmd = (
            f"OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 "
            f"{args.py} -u -m cluster.shard_worker "
            f"--manifest {manifest_rel} "
            f"--start {s_idx} --end {e_idx} --workers {args.cpu} "
            f"--out-dir {args.out_root}/{args.wave} --shard-tag {tag}"
        )

        cli = [
            str(SCHED_EXE), "submit",
            "--description", desc,
            "--cmd", cmd,
            "--cwd", args.cwd,
            "--signature", sig,
            "--project", "S-HetMOO-ORv3",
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
            f"PYTHONPATH={args.cwd}",
        ]
        for n in args.nodes:
            cli.extend(["--allowed-node", n])

        if args.dry_run:
            if idx < 2 or idx == n_shards - 1:
                print(f"  [DRY-RUN {idx+1}/{n_shards}] {sig} | {cmd}")
            continue

        r = None
        for attempt in range(40):
            r = subprocess.run(cli, env=env, capture_output=True, text=True, encoding="utf-8")
            if r.returncode == 0:
                break
            combined_err = (r.stdout or "") + "\n" + (r.stderr or "")
            if "waiting for scheduler state lock" in combined_err:
                import time as _t
                if attempt % 5 == 0:
                    print(f"    [lock-wait shard {idx+1}/{n_shards} attempt {attempt+1}]...", flush=True)
                _t.sleep(2.0)
                continue
            if "already queued/running" in combined_err:
                break
            raise RuntimeError(f"Submit failed for {sig}: rc={r.returncode}\nSTDOUT: {r.stdout}\nSTDERR: {r.stderr}")
        if r is not None and r.returncode != 0 and "already queued/running" not in ((r.stdout or "") + (r.stderr or "")):
            raise RuntimeError(f"Submit timed out on lock for {sig}: {r.stderr}")
        out_line = r.stdout.strip().splitlines()[0] if (r and r.stdout.strip()) else "OK"
        submitted.append(out_line)
        print(f"  Submitted {idx+1}/{n_shards}: {out_line}", flush=True)

    if not args.dry_run and not args.no_dispatch:
        print("\n[Dispatch] Triggering non-blocking `scheduleurm dispatch` (watcher also auto-dispatches)...", flush=True)
        rd = subprocess.run([str(SCHED_EXE), "dispatch"], env=env, capture_output=True, text=True, encoding="utf-8")
        if rd.stdout.strip():
            print(rd.stdout.strip()[:600])
        if rd.stderr.strip() and "waiting for scheduler state lock" not in rd.stderr:
            print("DISPATCH STDERR:", rd.stderr.strip()[:400])


if __name__ == "__main__":
    main()
