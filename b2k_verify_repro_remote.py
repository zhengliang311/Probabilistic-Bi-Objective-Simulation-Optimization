#!/usr/bin/env python3
"""Verify the B2K reproduction and primary/reproduction byte identity."""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

import b2k_verify_primary_remote as common


ROOT = common.ROOT
BASE = common.BASE
PRIMARY = BASE / (
    "post_c10_b2k_structural_atlas_postmortem_v0_primary_20260823")
PRIMARY_LAUNCH = BASE / (
    "post_c10_b2k_structural_atlas_postmortem_v0_primary_20260823_launch")
OUTPUT = BASE / (
    "post_c10_b2k_structural_atlas_postmortem_v0_repro_20260823")
LAUNCH = BASE / (
    "post_c10_b2k_structural_atlas_postmortem_v0_repro_20260823_launch")
PRIMARY_MAP_SHA256 = (
    "3225f735b6a3c90055286b1aad5299e1ed5ea40d5d1b458dcecb0f61562470c7")
PRIMARY_VERIFICATION_IDENTITY = (
    "79c0a951bf3278edee11ec641a7e8e4bf730a67459a3d678e5eddddf02534425")


def main():
    common.OUTPUT = OUTPUT
    common.LAUNCH = LAUNCH
    manifest = common.read_json(OUTPUT / "run_manifest.json")
    scientific = dict(manifest)
    run_identity = scientific.pop("run_identity", None)
    workers = scientific.pop("workers", None)
    blas_limit = scientific.pop("blas_thread_limit", None)
    seal = common.read_json(common.SEAL)
    preflight = common.read_json(LAUNCH / "deployment_preflight.json")
    decision = common.read_json(OUTPUT / "decision.json")
    counters = common.read_json(OUTPUT / "execution_counters.json")
    status = common.read_json(OUTPUT / "status.json")
    environment = common.read_json(OUTPUT / "environment.json")
    registry_valid, cells_verified, failed_cell = common.verify_cells()
    source_hashes = {
        relative: common.sha256_file(ROOT / relative)
        for relative in seal["source_hashes"]
    }
    primary_hashes = common.directory_hashes(PRIMARY)
    reproduction_hashes = common.directory_hashes(OUTPUT)
    stdout = (LAUNCH / "stdout.log").read_text(
        encoding="utf-8", errors="replace")
    stderr = (LAUNCH / "stderr.log").read_text(
        encoding="utf-8", errors="replace")
    checks = {
        "reproduction_artifact_map_valid": common.artifact_map_valid(OUTPUT),
        "primary_artifact_map_valid": common.artifact_map_valid(PRIMARY),
        "primary_reproduction_byte_exact": primary_hashes
            == reproduction_hashes,
        "artifact_map_files_byte_exact": common.sha256_file(
            PRIMARY / "artifact_hashes.json") == common.sha256_file(
                OUTPUT / "artifact_hashes.json") == PRIMARY_MAP_SHA256,
        "package_artifact_map_valid": common.artifact_map_valid(
            common.PACKAGE),
        "phase_c_artifact_map_valid": common.artifact_map_valid(
            common.PHASE_C),
        "phase_c_audit_artifact_map_valid": common.artifact_map_valid(
            common.PHASE_C_AUDIT),
        "source_hashes_exact": source_hashes == seal["source_hashes"],
        "source_revision_exact": manifest.get("source_revision")
            == common.EXPECTED_REVISION,
        "seal_identity_exact": seal.get("seal_identity")
            == common.EXPECTED_SEAL_IDENTITY and common.identity_field_valid(
                seal, "seal_identity"),
        "manifest_identity_exact": run_identity
            == common.EXPECTED_RUN_IDENTITY
            and common.identity(scientific) == common.EXPECTED_RUN_IDENTITY,
        "manifest_workers_exact": workers == 32 and blas_limit == 1,
        "manifest_cell_order_exact": manifest.get("cell_order")
            == common.expected_cell_ids(),
        "manifest_atlas_exact": len(manifest.get("atlas", [])) == 21
            and [item.get("candidate_index") for item in manifest["atlas"]]
            == list(range(21)),
        "manifest_forbidden_contract_zero": set(
            manifest.get("forbidden_call_contract", {}).values()) == {0},
        "preflight_identity_exact": preflight.get("pass") is True
            and common.identity_field_valid(preflight, "preflight_identity")
            and all(preflight.get("checks", {}).values())
            and preflight.get("primary_verification_identity")
            == PRIMARY_VERIFICATION_IDENTITY,
        "cells_and_registry_valid": registry_valid and cells_verified == 768,
        "decision_complete_operational": all((
            decision.get("classification")
                == "B2K_STRUCTURAL_ATLAS_RESPONSE_ONLY_COMPLETE",
            decision.get("complete") is True,
            decision.get("operational") is True,
            decision.get("failed_cell_ids") == [],
            decision.get("run_identity") == common.EXPECTED_RUN_IDENTITY,
        )),
        "counters_exact": all((
            counters.get("atlas_cells") == 768,
            counters.get("atlas_candidate_fits") == 16128,
            counters.get("archived_anonymous_response_scalar_reads") == 115200,
            counters.get("operational_cells") == 768,
            counters.get("nonoperational_cells") == 0,
            all(counters.get(name) == 0
                for name in common.FORBIDDEN_COUNTERS),
        )),
        "status_complete": status == {
            "status": "complete",
            "run_identity": common.EXPECTED_RUN_IDENTITY,
            "completed_cells": 768,
            "requested_cells": 768,
            "remaining_cells": 0,
            "failed_cells": 0,
            "workers": 32,
        },
        "environment_exact": environment.get("workers") == 32
            and environment.get("blas_thread_limit") == 1
            and set(environment.get("thread_variables", {}).values()) == {"1"},
        "stderr_empty": stderr == "",
        "stdout_decision_present":
            "B2K_STRUCTURAL_ATLAS_RESPONSE_ONLY_COMPLETE" in stdout,
    }
    report = {
        "protocol_id": "INDEPENDENT-B2K-REPRO-BYTE-EXACT-AUDIT-v0",
        "classification": (
            "REMOTE_B2K_REPRO_BYTE_EXACT_PASS"
            if all(checks.values()) else
            "REMOTE_B2K_REPRO_IMPLEMENTATION_OR_OPERATIONAL_FAIL"),
        "pass": all(checks.values()),
        "complete": True,
        "checks": checks,
        "run_identity": run_identity,
        "source_revision": manifest.get("source_revision"),
        "source_hashes": source_hashes,
        "operational_seal_identity": seal.get("seal_identity"),
        "primary_artifact_map_sha256": common.sha256_file(
            PRIMARY / "artifact_hashes.json"),
        "reproduction_artifact_map_sha256": common.sha256_file(
            OUTPUT / "artifact_hashes.json"),
        "scientific_file_count": len(reproduction_hashes),
        "cells_verified": cells_verified,
        "failed_cell": failed_cell,
        "forbidden_calls": {
            name: counters.get(name) for name in common.FORBIDDEN_COUNTERS
        },
        "truth_reads": 0,
        "verification_time_utc": datetime.now(timezone.utc).isoformat(),
    }
    report["verification_identity"] = common.identity(report)
    snapshot = LAUNCH / "independent_remote_verifier.py"
    helper_snapshot = LAUNCH / "independent_common_verifier.py"
    shutil.copyfile(Path(__file__).resolve(), snapshot)
    shutil.copyfile(Path(common.__file__).resolve(), helper_snapshot)
    common.atomic_json(LAUNCH / "remote_verification.json", report)
    common.atomic_json(LAUNCH / "status.json", {
        "status": "complete" if report["pass"] else "failed",
        "classification": report["classification"],
        "run_identity": run_identity,
        "cells_verified": cells_verified,
        "verification_identity": report["verification_identity"],
    })
    common.atomic_json(
        LAUNCH / "artifact_hashes.json", common.directory_hashes(LAUNCH))
    if not common.artifact_map_valid(LAUNCH):
        raise RuntimeError("B2K reproduction launch artifact map failed")
    print(json.dumps(report, sort_keys=True))
    if not report["pass"]:
        raise RuntimeError(report["classification"])


if __name__ == "__main__":
    main()
