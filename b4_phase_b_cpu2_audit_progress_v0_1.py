#!/usr/bin/env python3
"""Read-only progress report for the corrected B4 Phase-B audit."""

from __future__ import annotations

import ctypes
import json
from ctypes import wintypes
from pathlib import Path


BASE = Path(
    r"D:\B4PB_20260824\C1\repo\GPR_KG_Code\results\correctness_gate")
NAME = "post_c10_b4_phase_b_v0_1_audit_20260824"
OUTPUT = BASE / NAME
LAUNCH = BASE / f"{NAME}_launch"


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="ascii"))
    except Exception as error:
        return {"read_error": type(error).__name__, "message": str(error)}


def rows(path):
    if not path.is_file():
        return 0
    with path.open("rb") as handle:
        return sum(1 for line in handle if line.strip())


def tail(path, size=2000):
    if not path.is_file():
        return ""
    return path.read_bytes()[-size:].decode("utf-8", errors="replace")


def process_alive(pid):
    if not pid:
        return False
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.argtypes = (
        wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.GetExitCodeProcess.argtypes = (
        wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
    kernel32.GetExitCodeProcess.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
    handle = kernel32.OpenProcess(0x1000, False, int(pid))
    if not handle:
        return False
    code = wintypes.DWORD()
    ok = kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
    kernel32.CloseHandle(handle)
    return bool(ok and int(code.value) == 259)


launch_status = read_json(LAUNCH / "status.json")
pid = launch_status.get("worker_pid")
decision = (
    read_json(OUTPUT / "decision.json")
    if (OUTPUT / "decision.json").is_file() else None)
print(json.dumps({
    "launch_status": launch_status,
    "output_status": read_json(OUTPUT / "status.json"),
    "worker_pid": pid,
    "pid_alive": process_alive(pid),
    "journals": {
        "base": rows(OUTPUT / "base_audit_journal.jsonl"),
        "raw": rows(OUTPUT / "raw_branch_journal.jsonl"),
        "final": rows(OUTPUT / "candidate_journal.jsonl"),
        "runtime": rows(OUTPUT / "runtime.jsonl"),
    },
    "decision": decision,
    "logs": {
        "stdout_bytes": (
            (LAUNCH / "stdout.log").stat().st_size
            if (LAUNCH / "stdout.log").is_file() else 0),
        "stderr_bytes": (
            (LAUNCH / "stderr.log").stat().st_size
            if (LAUNCH / "stderr.log").is_file() else 0),
        "stdout_tail": tail(LAUNCH / "stdout.log"),
        "stderr_tail": tail(LAUNCH / "stderr.log"),
    },
}, sort_keys=True))
