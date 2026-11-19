#!/usr/bin/env python3
import json
from pathlib import Path

import psutil


PID = 32536
ROOT = Path(
    r"D:\OR_B2K_20260823\b2k_atlas_cpu2_minrepo_fe7a201_v2"
    r"\GPR_KG_Code\results\correctness_gate")
OUTPUT = ROOT / (
    "post_c10_b2k_structural_atlas_postmortem_v0_primary_20260823")
LAUNCH = ROOT / (
    "post_c10_b2k_structural_atlas_postmortem_v0_primary_20260823_launch")


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="ascii"))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return None


def tail(path, count=8):
    try:
        return Path(path).read_text(
            encoding="utf-8", errors="replace").splitlines()[-count:]
    except OSError:
        return []


process = None
try:
    process = psutil.Process(PID)
except (psutil.NoSuchProcess, psutil.AccessDenied):
    pass

cells = sorted((OUTPUT / "cells").glob("*.json"))
payload = {
    "worker_pid": PID,
    "worker_alive": process is not None and process.is_running(),
    "worker_status": None if process is None else process.status(),
    "worker_cpu_seconds": None if process is None else sum(process.cpu_times()[:2]),
    "worker_create_time": None if process is None else process.create_time(),
    "status": read_json(OUTPUT / "status.json"),
    "decision": read_json(OUTPUT / "decision.json"),
    "launch_status": read_json(LAUNCH / "status.json"),
    "completed_cell_files": len(cells),
    "expected_cell_files": 768,
    "output_sealed": (OUTPUT / "artifact_hashes.json").is_file(),
    "stdout_bytes": (LAUNCH / "stdout.log").stat().st_size
        if (LAUNCH / "stdout.log").is_file() else 0,
    "stderr_bytes": (LAUNCH / "stderr.log").stat().st_size
        if (LAUNCH / "stderr.log").is_file() else 0,
    "stdout_tail": tail(LAUNCH / "stdout.log"),
    "stderr_tail": tail(LAUNCH / "stderr.log"),
}
print(json.dumps(payload, sort_keys=True, separators=(",", ":")))
