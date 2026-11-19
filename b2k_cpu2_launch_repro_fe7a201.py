#!/usr/bin/env python3
"""Detach the frozen B2K reproduction after primary verification."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import psutil


PYTHON = Path(r"D:\anaconda_setup\python.exe")
ROOT = Path(
    r"D:\OR_B2K_20260823\b2k_atlas_cpu2_minrepo_fe7a201_v2"
    r"\GPR_KG_Code")
BASE = ROOT / "results" / "correctness_gate"
PARENT_BASE = Path(
    r"D:\OR_B2J_20260822\b2j_phase_d_cpu2_minrepo_20e4c61"
    r"\GPR_KG_Code\results\correctness_gate")
PACKAGE = (
    PARENT_BASE / "post_c10_b2j_fresh_calibration_data_v0_primary_20260822"
    / "fit_package")
PHASE_C = PARENT_BASE / (
    "post_c10_b2j_fresh_calibration_phase_c_v0_primary_20260822")
PHASE_C_AUDIT = PARENT_BASE / (
    "post_c10_b2j_fresh_calibration_phase_c_v0_independent_audit_20260822")
PRIMARY = BASE / (
    "post_c10_b2k_structural_atlas_postmortem_v0_primary_20260823")
PRIMARY_LAUNCH = BASE / (
    "post_c10_b2k_structural_atlas_postmortem_v0_primary_20260823_launch")
OUTPUT = BASE / (
    "post_c10_b2k_structural_atlas_postmortem_v0_repro_20260823")
LAUNCH = BASE / (
    "post_c10_b2k_structural_atlas_postmortem_v0_repro_20260823_launch")
RUNNER = ROOT / "experiments" / (
    "run_post_c10_b2k_structural_atlas_postmortem_v0.py")
SEAL = ROOT / "B2K_STRUCTURAL_ATLAS_POSTMORTEM_OPERATIONAL_SEAL_20260823.json"
SOURCE_REVISION = "fe7a20199fb6abe5bc4505290bed01e6b8ee72fa"
RUN_IDENTITY = (
    "801905d5ee2174961204d023796347744edf589f029297dee5da8d64e4a9e67d")
PRIMARY_OUTPUT_MAP_SHA256 = (
    "3225f735b6a3c90055286b1aad5299e1ed5ea40d5d1b458dcecb0f61562470c7")
PRIMARY_LAUNCH_MAP_SHA256 = (
    "d0d726e82d5aecffd9558c307e52d7c5a864c638abf8aeb80497fc045399a120")
PRIMARY_VERIFICATION_IDENTITY = (
    "79c0a951bf3278edee11ec641a7e8e4bf730a67459a3d678e5eddddf02534425")
PRIMARY_VERIFICATION_SHA256 = (
    "1e416a1c20c840d49791259e44e08b6da1a1a4e670f0739afebf3f1f66db5c9d")
SEAL_SHA256 = (
    "61d4ab86359b3c5d10ce923e9cab0c557973e74a059c1aed18a8e29ea069add6")
WORKERS = 32
FLAGS = 0x00000008 | 0x00000200 | 0x01000000 | 0x08000000
THREAD_VARIABLES = (
    "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS", "BLIS_NUM_THREADS",
)


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"),
        ensure_ascii=True, allow_nan=False).encode("ascii")


def identity(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="ascii"))


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(
        json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n",
        encoding="ascii", newline="\n")
    os.replace(temporary, path)


def directory_hashes(directory):
    directory = Path(directory)
    return {
        path.relative_to(directory).as_posix(): sha256_file(path)
        for path in sorted(directory.rglob("*"))
        if path.is_file() and path.name != "artifact_hashes.json"
        and ".tmp." not in path.name
    }


def artifact_map_valid(directory):
    directory = Path(directory)
    return read_json(directory / "artifact_hashes.json") == directory_hashes(
        directory)


def identity_field_valid(record, field):
    body = dict(record)
    stored = body.pop(field, None)
    return stored == identity(body)


def main():
    if OUTPUT.exists() or LAUNCH.exists():
        raise FileExistsError("refusing existing B2K reproduction output")
    primary_verification_path = PRIMARY_LAUNCH / "remote_verification.json"
    primary_verification = read_json(primary_verification_path)
    primary_ready = all((
        artifact_map_valid(PRIMARY),
        artifact_map_valid(PRIMARY_LAUNCH),
        sha256_file(PRIMARY / "artifact_hashes.json")
            == PRIMARY_OUTPUT_MAP_SHA256,
        sha256_file(PRIMARY_LAUNCH / "artifact_hashes.json")
            == PRIMARY_LAUNCH_MAP_SHA256,
        sha256_file(primary_verification_path) == PRIMARY_VERIFICATION_SHA256,
        primary_verification.get("verification_identity")
            == PRIMARY_VERIFICATION_IDENTITY,
        identity_field_valid(primary_verification, "verification_identity"),
        primary_verification.get("classification")
            == "REMOTE_B2K_PRIMARY_RESPONSE_ONLY_PASS",
        primary_verification.get("pass") is True,
        primary_verification.get("run_identity") == RUN_IDENTITY,
    ))
    if not primary_ready:
        raise RuntimeError("B2K primary is not independently authorized")

    sys.path.insert(0, str(ROOT))
    from experiments import (  # noqa: PLC0415
        run_post_c10_b2k_structural_atlas_postmortem_v0 as runner)

    source_hashes = runner.source_hashes(ROOT)
    seal = runner.verify_operational_seal(
        SEAL, SOURCE_REVISION, source_hashes)
    metadata = runner.verify_package(PACKAGE)
    parent = runner.verify_phase_c_parent(PHASE_C, PHASE_C_AUDIT)
    scientific = runner.scientific_manifest(
        metadata, parent, SOURCE_REVISION, source_hashes, seal,
        sha256_file(SEAL))
    expected_run_identity = runner.identity(scientific)

    environment = os.environ.copy()
    environment.update({name: "1" for name in THREAD_VARIABLES})
    environment.update({
        "PYTHONHASHSEED": "0",
        "PYTHONDONTWRITEBYTECODE": "1",
        "TEMP": str(ROOT.parent / "tmp_repro"),
        "TMP": str(ROOT.parent / "tmp_repro"),
    })
    Path(environment["TEMP"]).mkdir(parents=True, exist_ok=True)
    test_command = [
        str(PYTHON), "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
        "--basetemp", str(ROOT.parent / "pytest_b2k_repro"),
        "test_b2k_structural_atlas.py",
        "test_b2k_structural_atlas_postmortem_runner.py",
    ]
    test_result = subprocess.run(
        test_command, cwd=ROOT, env=environment, stdin=subprocess.DEVNULL,
        capture_output=True, text=True, timeout=300, check=False)
    checks = {
        "primary_independent_authorization": primary_ready,
        "source_hashes_exact": source_hashes == seal["source_hashes"],
        "seal_sha256_exact": sha256_file(SEAL) == SEAL_SHA256,
        "run_identity_exact": expected_run_identity == RUN_IDENTITY,
        "server_test_pass": test_result.returncode == 0,
        "workers_exact": WORKERS == runner.FROZEN_WORKERS,
        "thread_controls_exact": all(
            environment.get(name) == "1" for name in THREAD_VARIABLES),
        "output_absent": not OUTPUT.exists(),
        "launch_absent": not LAUNCH.exists(),
        "truth_authorized_false": seal.get("truth_read_authorized") is False,
        "new_response_root_authorized_false":
            seal.get("new_response_root_authorized") is False,
        "stage_2_authorized_false": seal.get("stage_2_authorized") is False,
    }
    preflight = {
        "protocol_id": "POST-C10-B2K-CPU2-REPRO-PREFLIGHT-v0",
        "source_revision": SOURCE_REVISION,
        "source_hashes": source_hashes,
        "operational_seal_identity": seal["seal_identity"],
        "primary_output_map_sha256": PRIMARY_OUTPUT_MAP_SHA256,
        "primary_launch_map_sha256": PRIMARY_LAUNCH_MAP_SHA256,
        "primary_verification_identity": PRIMARY_VERIFICATION_IDENTITY,
        "expected_run_identity": expected_run_identity,
        "checks": checks,
        "server_test": {
            "command": test_command,
            "returncode": test_result.returncode,
            "stdout": test_result.stdout,
            "stderr": test_result.stderr,
        },
        "complete": True,
        "pass": all(checks.values()),
        "formal_random_root_reads": 0,
        "truth_reads": 0,
        "simulator_calls": 0,
        "stage_2_calls": 0,
    }
    preflight["preflight_identity"] = identity(preflight)
    if not preflight["pass"]:
        raise RuntimeError("B2K reproduction preflight failed")

    LAUNCH.mkdir(parents=True)
    launcher_snapshot = LAUNCH / "launch_helper.py"
    shutil.copyfile(Path(__file__).resolve(), launcher_snapshot)
    preflight_path = LAUNCH / "deployment_preflight.json"
    atomic_json(preflight_path, preflight)
    shutil.copyfile(SEAL, LAUNCH / SEAL.name)
    stdout_path = LAUNCH / "stdout.log"
    stderr_path = LAUNCH / "stderr.log"
    command = [
        str(PYTHON), "-B", str(RUNNER),
        "--package", str(PACKAGE),
        "--phase-c", str(PHASE_C),
        "--phase-c-audit", str(PHASE_C_AUDIT),
        "--output", str(OUTPUT),
        "--source-revision", SOURCE_REVISION,
        "--operational-seal", str(SEAL),
        "--workers", str(WORKERS),
    ]
    with stdout_path.open("wb", buffering=0) as stdout, stderr_path.open(
            "wb", buffering=0) as stderr:
        process = subprocess.Popen(
            command, cwd=ROOT, env=environment, stdin=subprocess.DEVNULL,
            stdout=stdout, stderr=stderr, close_fds=True,
            creationflags=FLAGS)
    launched_at = datetime.now(timezone.utc).isoformat()
    record = {
        "protocol_id": "POST-C10-B2K-CPU2-REPRO-LAUNCH-v0",
        "worker_pid": process.pid,
        "workers": WORKERS,
        "command": command,
        "creation_flags": FLAGS,
        "source_revision": SOURCE_REVISION,
        "source_hashes": source_hashes,
        "operational_seal_sha256": SEAL_SHA256,
        "deployment_preflight_identity": preflight["preflight_identity"],
        "primary_verification_identity": PRIMARY_VERIFICATION_IDENTITY,
        "expected_run_identity": expected_run_identity,
        "launcher_sha256": sha256_file(launcher_snapshot),
        "host_snapshot": {
            "hostname": os.environ.get("COMPUTERNAME"),
            "logical_cpus": psutil.cpu_count(logical=True),
            "physical_cpus": psutil.cpu_count(logical=False),
            "memory_total": psutil.virtual_memory().total,
            "python": sys.version,
        },
        "environment_contract": {
            "pythonhashseed": "0",
            "python_dont_write_bytecode": "1",
            "blas_threads_per_worker": 1,
            "thread_variables": {
                name: environment[name] for name in THREAD_VARIABLES
            },
        },
        "launched_at_utc": launched_at,
    }
    atomic_json(LAUNCH / "launch.json", record)
    atomic_json(LAUNCH / "status.json", {
        "status": "launched", "worker_pid": process.pid,
        "expected_run_identity": expected_run_identity,
        "launched_at_utc": launched_at,
    })
    atomic_json(LAUNCH / "initial_artifact_hashes.json", {
        "launch_helper.py": sha256_file(launcher_snapshot),
        "deployment_preflight.json": sha256_file(preflight_path),
        SEAL.name: sha256_file(LAUNCH / SEAL.name),
    })

    manifest_path = OUTPUT / "run_manifest.json"
    deadline = time.time() + 120.0
    manifest = None
    while time.time() < deadline:
        if manifest_path.is_file():
            manifest = read_json(manifest_path)
            break
        if process.poll() is not None:
            break
        time.sleep(1.0)
    expected_manifest = runner.normalize({
        **scientific,
        "run_identity": expected_run_identity,
        "workers": WORKERS,
        "blas_thread_limit": 1,
    })
    manifest_exact = manifest == expected_manifest
    record.update({
        "alive_after_manifest_wait": process.poll() is None,
        "output_created": OUTPUT.is_dir(),
        "manifest_present": manifest is not None,
        "manifest_exact": manifest_exact,
        "run_identity": None if manifest is None else manifest.get(
            "run_identity"),
        "manifest_sha256": None if manifest is None else sha256_file(
            manifest_path),
    })
    record["launch_identity"] = identity(record)
    atomic_json(LAUNCH / "launch.json", record)
    atomic_json(LAUNCH / "status.json", {
        "status": "running" if process.poll() is None else "exited",
        "worker_pid": process.pid,
        "run_identity": record["run_identity"],
        "manifest_exact": manifest_exact,
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
    })
    print(json.dumps(record, sort_keys=True))
    if not all((
            record["alive_after_manifest_wait"], record["output_created"],
            record["manifest_present"], manifest_exact,
            record["run_identity"] == RUN_IDENTITY)):
        raise RuntimeError("B2K reproduction failed detached launch check")


if __name__ == "__main__":
    main()
