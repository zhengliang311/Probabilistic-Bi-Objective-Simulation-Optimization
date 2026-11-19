#!/usr/bin/env python3
"""Verify and package the completed corrected B4 Phase-B audit."""

from __future__ import annotations

import ctypes
import hashlib
import json
import os
import sys
import zipfile
from ctypes import wintypes
from datetime import datetime, timezone
from pathlib import Path


DEPLOYMENT_ROOT = Path(r"D:\B4PB_20260824\C1")
CODE_ROOT = DEPLOYMENT_ROOT / "repo" / "GPR_KG_Code"
BASE = CODE_ROOT / "results" / "correctness_gate"
EXPORT = DEPLOYMENT_ROOT / "exports"
NAME = "post_c10_b4_phase_b_v0_1_audit_20260824"
OUTPUT = BASE / NAME
LAUNCH = BASE / f"{NAME}_launch"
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
AUDIT_RUN_IDENTITY = (
    "f139a4c67c545a3cb444dc29468264e251d44e1233aa0e08afae2c29ee4b5333")
EXPECTED_CLASSIFICATION = "B4_DYNAMIC_BRIDGE_IMPLEMENTATION_FAILURE"
THREAD_KEYS = (
    "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
)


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


def write_json_once(path, payload):
    path = Path(path)
    if path.exists():
        raise FileExistsError(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical(payload))


def self_sealed(payload, key):
    body = dict(payload)
    stored = body.pop(key, None)
    return stored is not None and stored == identity(body)


def all_boolean_leaves_true(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, dict):
        return all(all_boolean_leaves_true(item) for item in value.values())
    if isinstance(value, (list, tuple)):
        return all(all_boolean_leaves_true(item) for item in value)
    return True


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


def transfer_map(roots):
    records = {}
    for root in roots:
        for path in sorted(root.rglob("*"), key=lambda item: item.as_posix()):
            if path.is_file():
                records[path.relative_to(CODE_ROOT).as_posix()] = sha256_file(path)
    return records


def main():
    for key in THREAD_KEYS:
        os.environ[key] = "1"
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    sys.path.insert(0, str(CODE_ROOT))

    import b3_exact_dynamic_fantasy_artifacts as artifacts
    from experiments import b4_phase_b_independent_run_support as support

    status = read_json(OUTPUT / "status.json")
    manifest = read_json(OUTPUT / "run_manifest.json")
    decision = read_json(OUTPUT / "decision.json")
    environment = read_json(OUTPUT / "environment.json")
    counters = read_json(OUTPUT / "execution_counters.json")
    source_audit = read_json(OUTPUT / "source_audit.json")
    input_audit = read_json(OUTPUT / "input_audit.json")
    engineering = read_json(OUTPUT / "input_engineering_checks.json")
    truth_comparison = read_json(OUTPUT / "truth_summary_comparison.json")
    launch_status = read_json(LAUNCH / "status.json")
    launch_record = read_json(LAUNCH / "launch.json")
    preflight = read_json(LAUNCH / "deployment_preflight.json")
    production_seal = read_json(PRODUCTION_SEAL)
    correction_seal = read_json(CORRECTION_SEAL)
    support.verify_operational_seal(
        production_seal, PRODUCTION_SOURCE_REVISION, 32)
    support.verify_validation_correction_seal(
        correction_seal, VALIDATION_SOURCE_REVISION, CODE_ROOT, 32)
    scientific_map = support.verify_output_artifact_map(OUTPUT)
    base_rows = support.read_base_audits(OUTPUT)
    raw_rows = support.read_raw_branches(OUTPUT)
    final_rows = support.read_final_audits(OUTPUT)
    source_snapshot_bad = {
        relative: sha256_file(OUTPUT / "source_snapshot" / relative)
        for relative, expected in sorted(correction_seal["source_files"].items())
        if (not (OUTPUT / "source_snapshot" / relative).is_file()
            or sha256_file(OUTPUT / "source_snapshot" / relative) != expected)
    }
    checks = {
        "status_complete": status.get("state") == "complete",
        "cells_complete": (
            status.get("completed_cells") == 24
            and len(base_rows) == 24 and len(final_rows) == 24),
        "raw_complete": (
            status.get("completed_raw_branches") == 2800
            and len(raw_rows) == 2800),
        "audit_run_identity": (
            manifest.get("run_identity") == AUDIT_RUN_IDENTITY
            == decision.get("run_identity") == status.get("run_identity")),
        "production_run_identity": (
            manifest.get("production_run_identity") == PRODUCTION_RUN_IDENTITY
            == decision.get("production_run_identity")),
        "manifest_self_sealed": self_sealed(manifest, "run_identity"),
        "scientific_artifact_map_valid": bool(scientific_map),
        "status_artifact_map": (
            status.get("detail", {}).get("artifact_map_identity")
            == scientific_map.get("artifact_map_identity")),
        "source_snapshot_exact": (
            len(correction_seal["source_files"]) == 70
            and not source_snapshot_bad),
        "source_audit_exact": (
            source_audit.get("pass") is True
            and source_audit.get("validation_source_revision")
            == VALIDATION_SOURCE_REVISION
            and source_audit.get("validation_correction_seal_identity")
            == CORRECTION_SEAL_IDENTITY
            and source_audit.get("parent_production_source_revision")
            == PRODUCTION_SOURCE_REVISION
            and source_audit.get(
                "parent_production_operational_seal_identity")
            == PRODUCTION_SEAL_IDENTITY),
        "environment_exact": (
            {key: environment[key]
             for key in correction_seal["target_environment"]}
            == correction_seal["target_environment"]
            and environment.get("parallel_workers") == 32),
        "input_audit": (
            input_audit.get("pass") is True
            and self_sealed(input_audit, "input_audit_identity")
            and all(input_audit.get("checks", {}).values())),
        "input_engineering": (
            engineering.get("validation_correction_seal_identity")
            == CORRECTION_SEAL_IDENTITY
            and all_boolean_leaves_true(engineering)),
        "truth_summary_exact": (
            truth_comparison.get("pass") is True
            and decision.get("truth_summary_comparison_pass") is True),
        "execution_counters_exact": counters == support.execution_counters(),
        "classification_exact": (
            decision.get("classification") == EXPECTED_CLASSIFICATION
            == status.get("detail", {}).get("classification")
            and decision.get("independent_audit_pass") is False),
        "later_stages_closed": (
            decision.get("b5_protocol_drafting_authorized") is False
            and decision.get("b5_authorized") is False
            and decision.get("stage_2_authorized") is False
            and decision.get("manuscript_performance_revision_authorized")
            is False),
        "worker_stopped": not process_alive(launch_status.get("worker_pid")),
        "launch_self_sealed": self_sealed(launch_record, "launch_identity"),
        "launch_manifest_valid": (
            launch_record.get("manifest_identity_valid") is True
            and launch_record.get("audit_run_identity") == AUDIT_RUN_IDENTITY),
        "preflight_self_sealed": self_sealed(preflight, "preflight_identity"),
        "preflight_checks": all(preflight.get("checks", {}).values()),
        "stderr_empty": (
            (LAUNCH / "stderr.log").is_file()
            and (LAUNCH / "stderr.log").stat().st_size == 0),
        "stdout_nonempty": (
            (LAUNCH / "stdout.log").is_file()
            and (LAUNCH / "stdout.log").stat().st_size > 0),
    }
    if not all(checks.values()):
        raise RuntimeError(json.dumps({
            "failed_checks": sorted(
                key for key, value in checks.items() if not value)
        }, sort_keys=True))

    completion = attach_identity({
        "protocol_id": (
            "POST-C10-B4-PHASE-B-CORRECTED-INDEPENDENT-AUDIT-COMPLETION-v0.1"),
        "validation_source_revision": VALIDATION_SOURCE_REVISION,
        "validation_correction_seal_identity": CORRECTION_SEAL_IDENTITY,
        "production_source_revision": PRODUCTION_SOURCE_REVISION,
        "production_operational_seal_identity": PRODUCTION_SEAL_IDENTITY,
        "production_run_identity": PRODUCTION_RUN_IDENTITY,
        "audit_run_identity": AUDIT_RUN_IDENTITY,
        "scientific_artifact_map_identity": scientific_map[
            "artifact_map_identity"],
        "classification": decision["classification"],
        "independent_audit_pass": decision["independent_audit_pass"],
        "b5_protocol_drafting_authorized": False,
        "b5_authorized": False,
        "stage_2_authorized": False,
        "manuscript_performance_revision_authorized": False,
        "checks": checks,
        "verified_at_utc": datetime.now(timezone.utc).isoformat(),
    }, "completion_identity")
    write_json_once(LAUNCH / "completion_verification.json", completion)

    files = transfer_map((OUTPUT, LAUNCH))
    transfer = attach_identity({
        "protocol_id": (
            "POST-C10-B4-PHASE-B-CORRECTED-INDEPENDENT-AUDIT-TRANSFER-v0.1"),
        "role": "audit",
        "validation_source_revision": VALIDATION_SOURCE_REVISION,
        "validation_correction_seal_identity": CORRECTION_SEAL_IDENTITY,
        "audit_run_identity": AUDIT_RUN_IDENTITY,
        "completion_identity": completion["completion_identity"],
        "file_count": len(files),
        "files": files,
    }, "transfer_identity")
    EXPORT.mkdir(parents=True, exist_ok=True)
    transfer_path = EXPORT / f"{NAME}.transfer.json"
    zip_path = EXPORT / f"{NAME}.zip"
    sidecar_path = EXPORT / f"{NAME}.zip.json"
    if any(path.exists() for path in (transfer_path, zip_path, sidecar_path)):
        raise FileExistsError("corrected audit export already exists")
    write_json_once(transfer_path, transfer)
    with zipfile.ZipFile(
            zip_path, "x", compression=zipfile.ZIP_DEFLATED,
            compresslevel=6) as archive:
        for root in (OUTPUT, LAUNCH):
            for path in sorted(root.rglob("*"), key=lambda item: item.as_posix()):
                if path.is_file():
                    archive.write(path, path.relative_to(CODE_ROOT).as_posix())
        archive.write(transfer_path, "transfer_manifest.json")
    sidecar = attach_identity({
        "protocol_id": (
            "POST-C10-B4-PHASE-B-CORRECTED-INDEPENDENT-AUDIT-ZIP-v0.1"),
        "role": "audit",
        "zip_name": zip_path.name,
        "zip_bytes": zip_path.stat().st_size,
        "zip_sha256": sha256_file(zip_path),
        "transfer_identity": transfer["transfer_identity"],
    }, "zip_record_identity")
    write_json_once(sidecar_path, sidecar)
    print(json.dumps({"completion": completion, "zip": sidecar},
                     sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
