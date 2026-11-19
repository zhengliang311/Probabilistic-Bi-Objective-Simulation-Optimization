#!/usr/bin/env python3
"""Prepare and detach the frozen B2K structural-atlas primary on CPU2."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import time
from datetime import datetime, timezone
from pathlib import Path

import psutil


PYTHON = Path(r"D:\anaconda_setup\python.exe")
ARCHIVE = Path.home() / "b2k_atlas_minrepo_fe7a201_20260823.tar.gz"
ARCHIVE_SHA256 = (
    "dae77eb8ae92788936cbb5ca3188538acec260783ddbd9c972bb0ac1d7c47293")
REPOSITORY = Path(
    r"D:\OR_B2K_20260823\b2k_atlas_cpu2_minrepo_fe7a201")
ROOT = REPOSITORY / "GPR_KG_Code"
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
OUTPUT = BASE / (
    "post_c10_b2k_structural_atlas_postmortem_v0_primary_20260823")
LAUNCH = BASE / (
    "post_c10_b2k_structural_atlas_postmortem_v0_primary_20260823_launch")
RUNNER = ROOT / "experiments" / (
    "run_post_c10_b2k_structural_atlas_postmortem_v0.py")
SEAL = ROOT / "B2K_STRUCTURAL_ATLAS_POSTMORTEM_OPERATIONAL_SEAL_20260823.json"
SOURCE_REVISION = "fe7a20199fb6abe5bc4505290bed01e6b8ee72fa"
SEAL_IDENTITY = (
    "635eb8d6ab6e97ef53cbefc4dbd8821e23b97a40e473e930c1a6940183876b0c")
SEAL_SHA256 = (
    "61d4ab86359b3c5d10ce923e9cab0c557973e74a059c1aed18a8e29ea069add6")
EXPECTED_SOURCE_HASHES = {
    "POST_C10_B2K_STRUCTURAL_ATLAS_IDENTIFIABILITY_POSTMORTEM_PROTOCOL_20260823.md":
        "58d763b8d72a97beaff3ce5e9f822eaea0ca2eb91e1c81cd4812b269e91e5ab3",
    "b2h_stabilized_reml.py":
        "f7d613ae582126d5afed2ed64ad6d9751fb767b7a3f157e9b5f300eb2dc80e74",
    "b2k_structural_atlas.py":
        "c9946042408a956979ee0694a4cede385b8b86e353c4d73c8980c3e2363739dd",
    "experiments/run_post_c10_b2k_structural_atlas_postmortem_v0.py":
        "5266beb4c9440d78f5dbde43ec7c3dd6405c03fa2c7dbda0e7e8035228758ed7",
    "test_b2k_structural_atlas.py":
        "c2eed864f083dc265385773ddaeae9034d9b774a5e08d9fc19779a3569bb820d",
    "test_b2k_structural_atlas_postmortem_runner.py":
        "75d63f8b705f3a270bb69f8d1b29782ddcd7480bc162a6026598c13f7afd4d07",
}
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


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(
        json.dumps(
            value, sort_keys=True, indent=2, ensure_ascii=True,
            allow_nan=False) + "\n",
        encoding="ascii", newline="\n")
    os.replace(temporary, path)


def safe_extract(archive, destination):
    destination = Path(destination).resolve()
    with tarfile.open(archive, "r:gz") as handle:
        members = handle.getmembers()
        for member in members:
            target = (destination / member.name).resolve()
            if destination != target and destination not in target.parents:
                raise RuntimeError("archive member escapes destination")
        handle.extractall(destination, members=members, filter="data")


def main():
    if REPOSITORY.exists():
        raise FileExistsError(f"refusing existing B2K repository: {REPOSITORY}")
    if not ARCHIVE.is_file() or sha256_file(ARCHIVE) != ARCHIVE_SHA256:
        raise RuntimeError("B2K deployment archive mismatch")
    ROOT.mkdir(parents=True)
    safe_extract(ARCHIVE, ROOT)
    if OUTPUT.exists() or LAUNCH.exists():
        raise FileExistsError("refusing existing B2K primary output or launch")

    sys.path.insert(0, str(ROOT))
    from experiments import (  # noqa: PLC0415
        run_post_c10_b2k_structural_atlas_postmortem_v0 as runner)

    actual_source_hashes = runner.source_hashes(ROOT)
    seal = runner.verify_operational_seal(
        SEAL, SOURCE_REVISION, actual_source_hashes)
    metadata = runner.verify_package(PACKAGE)
    parent = runner.verify_phase_c_parent(PHASE_C, PHASE_C_AUDIT)

    environment = os.environ.copy()
    environment.update({name: "1" for name in THREAD_VARIABLES})
    environment.update({
        "PYTHONHASHSEED": "0",
        "PYTHONDONTWRITEBYTECODE": "1",
        "TEMP": str(REPOSITORY.parent / "tmp"),
        "TMP": str(REPOSITORY.parent / "tmp"),
    })
    Path(environment["TEMP"]).mkdir(parents=True, exist_ok=True)
    test_command = [
        str(PYTHON), "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
        "--basetemp", str(REPOSITORY.parent / "pytest_b2k_primary"),
        "test_b2k_structural_atlas.py",
        "test_b2k_structural_atlas_postmortem_runner.py",
    ]
    test_result = subprocess.run(
        test_command, cwd=ROOT, env=environment, stdin=subprocess.DEVNULL,
        capture_output=True, text=True, timeout=300, check=False)

    scientific = runner.scientific_manifest(
        metadata, parent, SOURCE_REVISION, actual_source_hashes, seal,
        sha256_file(SEAL))
    expected_run_identity = runner.identity(scientific)
    checks = {
        "archive_sha256_exact": sha256_file(ARCHIVE) == ARCHIVE_SHA256,
        "source_hashes_exact": actual_source_hashes == EXPECTED_SOURCE_HASHES,
        "seal_sha256_exact": sha256_file(SEAL) == SEAL_SHA256,
        "seal_identity_exact": seal.get("seal_identity") == SEAL_IDENTITY,
        "seal_source_revision_exact": seal.get("source_revision")
            == SOURCE_REVISION,
        "package_identity_exact": metadata.get("package_identity")
            == runner.PACKAGE_IDENTITY,
        "phase_c_identity_exact": parent["decision"].get("run_identity")
            == runner.PHASE_C_RUN_IDENTITY,
        "phase_c_audit_identity_exact": parent["audit"].get("audit_identity")
            == runner.PHASE_C_AUDIT_IDENTITY,
        "server_test_pass": test_result.returncode == 0,
        "workers_exact": WORKERS == runner.FROZEN_WORKERS,
        "thread_controls_exact": all(
            environment.get(name) == "1" for name in THREAD_VARIABLES),
        "output_absent_before_launch": not OUTPUT.exists(),
        "launch_absent_before_launch": not LAUNCH.exists(),
        "truth_read_authorized_false":
            seal.get("truth_read_authorized") is False,
        "new_response_root_authorized_false":
            seal.get("new_response_root_authorized") is False,
        "stage_2_authorized_false": seal.get("stage_2_authorized") is False,
    }
    preflight = {
        "protocol_id": "POST-C10-B2K-CPU2-PRIMARY-PREFLIGHT-v0",
        "source_revision": SOURCE_REVISION,
        "source_hashes": actual_source_hashes,
        "archive_sha256": sha256_file(ARCHIVE),
        "operational_seal_identity": seal["seal_identity"],
        "operational_seal_sha256": sha256_file(SEAL),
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
        failure = REPOSITORY / "deployment_preflight_failed.json"
        atomic_json(failure, preflight)
        raise RuntimeError(f"B2K deployment preflight failed: {failure}")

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
    launch_record = {
        "protocol_id": "POST-C10-B2K-CPU2-PRIMARY-LAUNCH-v0",
        "worker_pid": process.pid,
        "workers": WORKERS,
        "command": command,
        "creation_flags": FLAGS,
        "source_revision": SOURCE_REVISION,
        "source_hashes": actual_source_hashes,
        "archive_sha256": ARCHIVE_SHA256,
        "operational_seal_identity": SEAL_IDENTITY,
        "operational_seal_sha256": SEAL_SHA256,
        "deployment_preflight_identity": preflight["preflight_identity"],
        "deployment_preflight_sha256": sha256_file(preflight_path),
        "launcher_sha256": sha256_file(launcher_snapshot),
        "expected_run_identity": expected_run_identity,
        "environment_contract": {
            "pythonhashseed": "0",
            "python_dont_write_bytecode": "1",
            "blas_threads_per_worker": 1,
            "thread_variables": {
                name: environment[name] for name in THREAD_VARIABLES
            },
        },
        "host_snapshot": {
            "hostname": os.environ.get("COMPUTERNAME"),
            "logical_cpus": psutil.cpu_count(logical=True),
            "physical_cpus": psutil.cpu_count(logical=False),
            "memory_total": psutil.virtual_memory().total,
            "python": sys.version,
        },
        "launched_at_utc": launched_at,
    }
    atomic_json(LAUNCH / "launch.json", launch_record)
    atomic_json(LAUNCH / "status.json", {
        "status": "launched",
        "worker_pid": process.pid,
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
            manifest = json.loads(manifest_path.read_text(encoding="ascii"))
            break
        if process.poll() is not None:
            break
        time.sleep(1.0)
    expected_manifest = {
        **scientific,
        "run_identity": expected_run_identity,
        "workers": WORKERS,
        "blas_thread_limit": 1,
    }
    manifest_exact = manifest == expected_manifest
    launch_record.update({
        "alive_after_manifest_wait": process.poll() is None,
        "output_created": OUTPUT.is_dir(),
        "manifest_present": manifest is not None,
        "manifest_exact": manifest_exact,
        "run_identity": None if manifest is None else manifest.get(
            "run_identity"),
        "manifest_sha256": None if manifest is None else sha256_file(
            manifest_path),
    })
    launch_record["launch_identity"] = identity(launch_record)
    atomic_json(LAUNCH / "launch.json", launch_record)
    atomic_json(LAUNCH / "status.json", {
        "status": "running" if process.poll() is None else "exited",
        "worker_pid": process.pid,
        "run_identity": launch_record["run_identity"],
        "manifest_exact": manifest_exact,
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
    })
    print(json.dumps(launch_record, sort_keys=True))
    if not all((
            launch_record["alive_after_manifest_wait"],
            launch_record["output_created"],
            launch_record["manifest_present"], manifest_exact,
            launch_record["run_identity"] == expected_run_identity)):
        raise RuntimeError("B2K primary failed detached post-launch check")


if __name__ == "__main__":
    main()
