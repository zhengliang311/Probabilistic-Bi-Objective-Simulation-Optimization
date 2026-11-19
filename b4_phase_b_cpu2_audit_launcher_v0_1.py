#!/usr/bin/env python3
"""Launch the corrected B4 Phase-B independent audit on CPU2."""

from __future__ import annotations

import ctypes
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from ctypes import wintypes
from datetime import datetime, timezone
from pathlib import Path


DEPLOYMENT_ROOT = Path(r"D:\B4PB_20260824\C1")
CODE_ROOT = DEPLOYMENT_ROOT / "repo" / "GPR_KG_Code"
BASE = CODE_ROOT / "results" / "correctness_gate"
PRODUCTION_BASE = (
    Path(r"D:\B4PB_20260824\P0\repo\GPR_KG_Code\results\correctness_gate"))
TRUTH_DATA = Path(r"D:\B4PB_20260824\T1\data")
AUDIT_ROOT = Path(r"D:\B4PB_20260824\A1")
INPUT_ROOT = AUDIT_ROOT / "inputs"
PYTHON = Path(r"C:\Users\erzhu419\g15_py313\python.exe")
PRIMARY = BASE / "post_c10_b4_phase_b_v0_primary_20260824"
REPRODUCTION = BASE / "post_c10_b4_phase_b_v0_reproduction_20260824"
EVALUATION = BASE / "post_c10_b4_phase_b_v0_1_evaluation_20260824"
EVALUATION_LAUNCH = BASE / (
    "post_c10_b4_phase_b_v0_1_evaluation_20260824_launch")
RESPONSE_SOURCE = (
    PRODUCTION_BASE / "post_c10_b2n_response_free_v0_1_inputs_20260823"
    / "response_only")
TRUTH_SOURCE = (
    TRUTH_DATA / "GPR_KG_Code" / "results" / "correctness_gate"
    / "post_c10_b2n_response_free_v0_1_inputs_20260823" / "truth_only")
OUTPUT = BASE / "post_c10_b4_phase_b_v0_1_audit_20260824"
LAUNCH = BASE / "post_c10_b4_phase_b_v0_1_audit_20260824_launch"
RUNNER = CODE_ROOT / "experiments" / "audit_post_c10_b4_phase_b_v0.py"
PRODUCTION_SEAL = CODE_ROOT / "B4_PHASE_B_OPERATIONAL_SEAL_V0_20260824.json"
CORRECTION_SEAL = (
    CODE_ROOT / "B4_PHASE_B_VALIDATION_CORRECTION_SEAL_V0_1_20260824.json")

PRODUCTION_SOURCE_REVISION = (
    "9ca875d1e16cd737d4f05aeb28bf0e77c7143ae3")
VALIDATION_SOURCE_REVISION = (
    "d4b7f6191bcc5502028ae17c3da0f97ef0038ab6")
PRODUCTION_SEAL_IDENTITY = (
    "c0c6f6d74c5ecb260843528ca9357a337d6186b5bd6f3b71a771ed62db58aaf7")
CORRECTION_SEAL_IDENTITY = (
    "70001a29543140319ae9389fc66d70e284865beca600504a4c59dcd0d4b39e61")
PRODUCTION_RUN_IDENTITY = (
    "00da12cc69e350d404513e5506ba1fd08f66831f10c33176a338f1d2c01a0bf7")
EVALUATION_ARTIFACT_MAP_IDENTITY = (
    "245b2cf14075af35b51d034623ad94a603a8fd874b711fa3d3ca6adc3f296dfa")
EVALUATION_COMPLETION_IDENTITY = (
    "cb1ed4c92b33bd7711e14e90efe7f0b94d7b18a6f53b2b3033852479335aed0b")
RESPONSE_IDENTITY = (
    "a9cbb1924eab9c6f63ccf53cc2a8bf6c4a7d690215f5b49b83e1dd09bdf61578")
TRUTH_IDENTITY = (
    "536c945a49ea13bf6f3b18cfab31ad790bc5c0361f43fc78bd825cb22d9277f3")
WORKERS = 32
THREAD_KEYS = (
    "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
)
CREATION_FLAGS = 0x00000008 | 0x00000200 | 0x01000000 | 0x08000000


def canonical(payload):
    return (json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
        allow_nan=False) + "\n").encode("ascii")


def identity(payload):
    return hashlib.sha256(canonical(payload)).hexdigest()


def attach_identity(payload, key):
    result = dict(payload)
    result[key] = identity(payload)
    return result


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="ascii"))


def atomic_json(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(canonical(payload))
    os.replace(temporary, path)


def tree_map(root):
    root = Path(root)
    return {
        path.relative_to(root).as_posix(): sha256_file(path)
        for path in sorted(root.rglob("*"), key=lambda item: item.as_posix())
        if path.is_file()
    }


def self_sealed(payload, key):
    body = dict(payload)
    stored = body.pop(key, None)
    return stored is not None and stored == identity(body)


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


def runtime_environment():
    import numpy
    import scipy

    return {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "numpy": numpy.__version__,
        "scipy": scipy.__version__,
        "thread_environment": {key: os.environ.get(key) for key in THREAD_KEYS},
    }


def copy_and_validate_inputs(response_package, truth_package):
    if AUDIT_ROOT.exists():
        raise RuntimeError("corrected independent-audit input root exists")
    INPUT_ROOT.mkdir(parents=True, exist_ok=False)
    response_target = INPUT_ROOT / "response_only"
    truth_target = INPUT_ROOT / "truth_only"
    shutil.copytree(RESPONSE_SOURCE, response_target)
    shutil.copytree(TRUTH_SOURCE, truth_target)
    source_maps = {
        "response": tree_map(RESPONSE_SOURCE),
        "truth": tree_map(TRUTH_SOURCE),
    }
    target_maps = {
        "response": tree_map(response_target),
        "truth": tree_map(truth_target),
    }
    response = response_package.load_response_package(response_target)
    truth = truth_package.load_truth_package(truth_target)
    checks = {
        "response_copy_exact": source_maps["response"] == target_maps["response"],
        "truth_copy_exact": source_maps["truth"] == target_maps["truth"],
        "response_identity": (
            response["manifest"]["package_identity"] == RESPONSE_IDENTITY),
        "truth_identity": truth["manifest"]["package_identity"] == TRUTH_IDENTITY,
    }
    if not all(checks.values()):
        raise RuntimeError("corrected independent-audit copied input differs")
    return response, truth, checks, {
        "response": identity(target_maps["response"]),
        "truth": identity(target_maps["truth"]),
    }


def main():
    if OUTPUT.exists() or LAUNCH.exists() or AUDIT_ROOT.exists():
        raise RuntimeError("corrected independent-audit destination exists")
    for key in THREAD_KEYS:
        os.environ[key] = "1"
    os.environ["PYTHONHASHSEED"] = "0"
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    sys.path.insert(0, str(CODE_ROOT))

    import b2n_response_package as response_package
    import b2n_truth_package as truth_package
    import b3_exact_dynamic_fantasy_artifacts as artifacts
    from experiments import b4_phase_b_independent_run_support as support

    required_dirs = (
        PRIMARY, REPRODUCTION, EVALUATION, RESPONSE_SOURCE, TRUTH_SOURCE)
    required_files = (
        PYTHON, RUNNER, PRODUCTION_SEAL, CORRECTION_SEAL,
        EVALUATION_LAUNCH / "completion_verification.json",
        EVALUATION_LAUNCH / "stderr.log",
    )
    if (not all(path.is_dir() for path in required_dirs)
            or not all(path.is_file() for path in required_files)):
        raise RuntimeError("corrected independent-audit prerequisite missing")

    evaluation_decision = read_json(EVALUATION / "decision.json")
    evaluation_completion = read_json(
        EVALUATION_LAUNCH / "completion_verification.json")
    if not (
            evaluation_decision.get("classification")
            == "B4_PHASE_B_TRUTH_EVALUATION_COMPLETE"
            and evaluation_decision.get("independent_audit_required") is True
            and evaluation_decision.get("final_phase_b_classification_pending")
            is True
            and evaluation_decision.get("validation_correction_seal_identity")
            == CORRECTION_SEAL_IDENTITY
            and self_sealed(evaluation_completion, "completion_identity")
            and evaluation_completion.get("completion_identity")
            == EVALUATION_COMPLETION_IDENTITY
            and all(evaluation_completion.get("checks", {}).values())
            and (EVALUATION_LAUNCH / "stderr.log").stat().st_size == 0):
        raise RuntimeError("corrected truth evaluation does not authorize audit")

    production_seal = artifacts.read_json(PRODUCTION_SEAL)
    correction_seal = artifacts.read_json(CORRECTION_SEAL)
    support.verify_operational_seal(
        production_seal, PRODUCTION_SOURCE_REVISION, WORKERS)
    support.verify_validation_correction_seal(
        correction_seal, VALIDATION_SOURCE_REVISION, CODE_ROOT, WORKERS)
    production = support.validate_production_pair(PRIMARY, REPRODUCTION)
    if not (
            production_seal.get("seal_identity") == PRODUCTION_SEAL_IDENTITY
            and correction_seal.get("seal_identity") == CORRECTION_SEAL_IDENTITY
            and correction_seal.get("parent_production_operational_seal_identity")
            == PRODUCTION_SEAL_IDENTITY
            and production["primary"]["manifest"].get("run_identity")
            == PRODUCTION_RUN_IDENTITY):
        raise RuntimeError("corrected independent-audit sealed identity differs")
    evaluation = support.validate_evaluation_root(
        EVALUATION, PRODUCTION_RUN_IDENTITY, CORRECTION_SEAL_IDENTITY)
    if evaluation["artifact_map"].get("artifact_map_identity") != (
            EVALUATION_ARTIFACT_MAP_IDENTITY):
        raise RuntimeError("corrected evaluation artifact map differs")

    response, truth, copy_checks, input_map_identities = (
        copy_and_validate_inputs(response_package, truth_package))
    manifest = support.audit_manifest(
        VALIDATION_SOURCE_REVISION, correction_seal, production_seal,
        production, evaluation, response["manifest"]["package_identity"],
        truth["manifest"]["package_identity"], WORKERS)
    maximum_snapshot_path = max(
        len(str(OUTPUT / "source_snapshot" / relative))
        for relative in correction_seal["source_files"])
    runtime = runtime_environment()
    checks = {
        "validation_source": (
            manifest.get("source_revision") == VALIDATION_SOURCE_REVISION),
        "validation_correction": (
            manifest.get("operational_seal_identity")
            == CORRECTION_SEAL_IDENTITY),
        "production_source": (
            manifest.get("production_source_revision")
            == PRODUCTION_SOURCE_REVISION),
        "production_seal": (
            manifest.get("production_operational_seal_identity")
            == PRODUCTION_SEAL_IDENTITY),
        "production_identity": (
            manifest.get("production_run_identity") == PRODUCTION_RUN_IDENTITY),
        "production_pair": production.get("pass") is True,
        "evaluation_complete": evaluation["decision"].get("pass") is True,
        "evaluation_identity": (
            manifest.get("evaluation_artifact_map_identity")
            == EVALUATION_ARTIFACT_MAP_IDENTITY),
        "input_copy": all(copy_checks.values()),
        "runtime": runtime == correction_seal["target_environment"],
        "workers": manifest.get("parallel_workers") == WORKERS,
        "path_length": maximum_snapshot_path < 248,
        "later_stages_closed": (
            manifest.get("b5_authorized") is False
            and manifest.get("stage_2_authorized") is False),
    }
    if not all(checks.values()):
        raise RuntimeError("corrected independent-audit preflight failed")

    LAUNCH.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(Path(__file__).resolve(), LAUNCH / "launch_helper.py")
    preflight = attach_identity({
        "protocol_id": (
            "POST-C10-B4-PHASE-B-CORRECTED-INDEPENDENT-AUDIT-PREFLIGHT-v0.1"),
        "validation_source_revision": VALIDATION_SOURCE_REVISION,
        "validation_correction_seal_identity": CORRECTION_SEAL_IDENTITY,
        "production_source_revision": PRODUCTION_SOURCE_REVISION,
        "production_operational_seal_identity": PRODUCTION_SEAL_IDENTITY,
        "production_run_identity": PRODUCTION_RUN_IDENTITY,
        "expected_audit_run_identity": manifest["run_identity"],
        "production_scientific_tree_identity": production[
            "scientific_tree_identity"],
        "evaluation_artifact_map_identity": EVALUATION_ARTIFACT_MAP_IDENTITY,
        "evaluation_completion_identity": EVALUATION_COMPLETION_IDENTITY,
        "input_map_identities": input_map_identities,
        "runtime": runtime,
        "workers": WORKERS,
        "maximum_snapshot_path_length": maximum_snapshot_path,
        "checks": checks,
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
    }, "preflight_identity")
    atomic_json(LAUNCH / "deployment_preflight.json", preflight)

    command = [
        str(PYTHON), "-B", str(RUNNER),
        "--primary", str(PRIMARY),
        "--reproduction", str(REPRODUCTION),
        "--evaluation-root", str(EVALUATION),
        "--input-root", str(INPUT_ROOT),
        "--output", str(OUTPUT),
        "--source-revision", VALIDATION_SOURCE_REVISION,
        "--operational-seal", str(PRODUCTION_SEAL),
        "--validation-correction-seal", str(CORRECTION_SEAL),
        "--workers", str(WORKERS),
    ]
    with (LAUNCH / "stdout.log").open("ab", buffering=0) as stdout, (
            LAUNCH / "stderr.log").open("ab", buffering=0) as stderr:
        process = subprocess.Popen(
            command, cwd=CODE_ROOT, env=dict(os.environ),
            stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
            close_fds=True, creationflags=CREATION_FLAGS)

    launch_body = {
        "protocol_id": (
            "POST-C10-B4-PHASE-B-CORRECTED-INDEPENDENT-AUDIT-LAUNCH-v0.1"),
        "worker_pid": process.pid,
        "command": command,
        "creation_flags": CREATION_FLAGS,
        "validation_source_revision": VALIDATION_SOURCE_REVISION,
        "validation_correction_seal_identity": CORRECTION_SEAL_IDENTITY,
        "production_source_revision": PRODUCTION_SOURCE_REVISION,
        "production_operational_seal_identity": PRODUCTION_SEAL_IDENTITY,
        "production_run_identity": PRODUCTION_RUN_IDENTITY,
        "expected_audit_run_identity": manifest["run_identity"],
        "workers": WORKERS,
        "blas_threads_per_worker": 1,
        "preflight_identity": preflight["preflight_identity"],
        "launcher_sha256": sha256_file(Path(__file__).resolve()),
        "launched_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    atomic_json(LAUNCH / "launch.json", attach_identity(
        launch_body, "launch_identity"))
    atomic_json(LAUNCH / "status.json", {
        "state": "launched",
        "worker_pid": process.pid,
        "expected_run_identity": manifest["run_identity"],
        "updated_at_utc": datetime.now(timezone.utc).isoformat(),
    })

    manifest_path = OUTPUT / "run_manifest.json"
    deadline = time.monotonic() + 120.0
    observed = None
    while time.monotonic() < deadline:
        if manifest_path.is_file():
            observed = read_json(manifest_path)
            break
        if process.poll() is not None:
            break
        time.sleep(2.0)
    output_status = (
        read_json(OUTPUT / "status.json")
        if (OUTPUT / "status.json").is_file() else {})
    survived = process.poll() is None
    manifest_valid = bool(
        observed == artifacts.normalize(manifest)
        and observed.get("run_identity") == manifest["run_identity"])
    final_body = {
        **launch_body,
        "survived_launcher_wait": survived,
        "worker_return_code": process.poll(),
        "output_created": OUTPUT.is_dir(),
        "manifest_present": observed is not None,
        "manifest_identity_valid": manifest_valid,
        "audit_run_identity": observed.get("run_identity") if observed else None,
        "output_state": output_status.get("state"),
        "verified_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    atomic_json(LAUNCH / "launch.json", attach_identity(
        final_body, "launch_identity"))
    atomic_json(LAUNCH / "status.json", {
        "state": (
            "running" if survived else
            "complete" if output_status.get("state") == "complete"
            else "failed"),
        "worker_pid": process.pid,
        "run_identity": final_body["audit_run_identity"],
        "manifest_identity_valid": manifest_valid,
        "output_state": final_body["output_state"],
        "updated_at_utc": datetime.now(timezone.utc).isoformat(),
    })
    print(json.dumps(final_body, sort_keys=True), flush=True)
    if not (
            manifest_valid
            and (survived or output_status.get("state") == "complete")):
        raise RuntimeError(
            "corrected independent-audit detached launch verification failed")


if __name__ == "__main__":
    main()
