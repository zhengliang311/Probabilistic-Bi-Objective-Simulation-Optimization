#!/usr/bin/env python3
"""Independent response-only verification of the sealed B2K primary."""

from __future__ import annotations

import hashlib
import json
import math
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(
    r"D:\OR_B2K_20260823\b2k_atlas_cpu2_minrepo_fe7a201_v2"
    r"\GPR_KG_Code")
BASE = ROOT / "results" / "correctness_gate"
OUTPUT = BASE / (
    "post_c10_b2k_structural_atlas_postmortem_v0_primary_20260823")
LAUNCH = BASE / (
    "post_c10_b2k_structural_atlas_postmortem_v0_primary_20260823_launch")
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
SEAL = ROOT / "B2K_STRUCTURAL_ATLAS_POSTMORTEM_OPERATIONAL_SEAL_20260823.json"
EXPECTED_REVISION = "fe7a20199fb6abe5bc4505290bed01e6b8ee72fa"
EXPECTED_RUN_IDENTITY = (
    "801905d5ee2174961204d023796347744edf589f029297dee5da8d64e4a9e67d")
EXPECTED_SEAL_IDENTITY = (
    "635eb8d6ab6e97ef53cbefc4dbd8821e23b97a40e473e930c1a6940183876b0c")
EXPECTED_SEAL_SHA256 = (
    "61d4ab86359b3c5d10ce923e9cab0c557973e74a059c1aed18a8e29ea069add6")
EXPECTED_PACKAGE_MAP = (
    "13fd1b3ae5524d5b92f9f99ddc8f7647d81bad2ca3aedd5d71b319fda0342387")
EXPECTED_PHASE_C_MAP = (
    "343964ab16d0f70a2b8b9a455b8650b9c4a365d289e5e3803168150229c64ba8")
EXPECTED_PHASE_C_AUDIT_MAP = (
    "939d883d466db56cba858100073ab586272adfbc99bb23d1d80395663c4cc5ae")
FORBIDDEN_COUNTERS = (
    "new_response_root_reads", "bootstrap_root_reads", "truth_reads",
    "simulator_calls", "candidate_generator_calls", "design_optimizer_calls",
    "b3_calls", "stage_2_calls",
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


def expected_cell_ids():
    return [
        f"c{contract}_r{replicate:03d}_o{output}"
        for contract in range(2)
        for replicate in range(128)
        for output in range(3)
    ]


def verify_cells():
    expected = expected_cell_ids()
    paths = sorted((OUTPUT / "cells").glob("*.json"))
    if [path.stem for path in paths] != sorted(expected):
        return False, 0, None
    registry_pairs = []
    for path in paths:
        record = read_json(path)
        body = dict(record)
        stored_identity = body.pop("cell_identity", None)
        candidates = body.get("candidates", [])
        ranks = sorted(item.get("rank") for item in candidates)
        indices = sorted(item.get("candidate_index") for item in candidates)
        selected = [
            item for item in candidates
            if item.get("candidate_id") == body.get("selected_candidate_id")
        ]
        scalar_values = []
        for item in candidates:
            scalar_values.extend([
                item.get("bic_reml"), item.get("objective"),
                item.get("gradient_infinity_norm"),
                item.get("support_minimum"), item.get("support_maximum"),
                item.get("hessian_minimum_eigenvalue"),
                item.get("hessian_maximum_eigenvalue"),
                item.get("hessian_inverse_residual"),
            ])
        if not all((
                stored_identity == identity(body),
                body.get("cell_id") == path.stem,
                body.get("operational") is True,
                len(candidates) == 21,
                all(item.get("pass") is True for item in candidates),
                ranks == list(range(1, 22)),
                indices == list(range(21)),
                len(selected) == 1,
                selected[0].get("rank") == 1,
                all(value is None or (
                    isinstance(value, (int, float)) and math.isfinite(value))
                    for value in scalar_values),
        )):
            return False, len(registry_pairs), path.stem
        registry_pairs.append([path.stem, stored_identity])
    registry = read_json(OUTPUT / "cell_registry.json")
    valid_registry = all((
        registry.get("run_identity") == EXPECTED_RUN_IDENTITY,
        registry.get("cell_count") == 768,
        registry.get("registry_identity") == identity(registry_pairs),
        registry.get("cell_identities") == dict(registry_pairs),
    ))
    return valid_registry, len(registry_pairs), None


def main():
    manifest = read_json(OUTPUT / "run_manifest.json")
    scientific = dict(manifest)
    run_identity = scientific.pop("run_identity", None)
    workers = scientific.pop("workers", None)
    blas_limit = scientific.pop("blas_thread_limit", None)
    seal = read_json(SEAL)
    preflight = read_json(LAUNCH / "deployment_preflight.json")
    decision = read_json(OUTPUT / "decision.json")
    counters = read_json(OUTPUT / "execution_counters.json")
    status = read_json(OUTPUT / "status.json")
    environment = read_json(OUTPUT / "environment.json")
    registry_valid, cells_verified, failed_cell = verify_cells()
    source_hashes = {
        relative: sha256_file(ROOT / relative)
        for relative in seal["source_hashes"]
    }
    stdout = (LAUNCH / "stdout.log").read_text(
        encoding="utf-8", errors="replace")
    stderr = (LAUNCH / "stderr.log").read_text(
        encoding="utf-8", errors="replace")
    checks = {
        "output_artifact_map_valid": artifact_map_valid(OUTPUT),
        "package_artifact_map_valid": artifact_map_valid(PACKAGE),
        "phase_c_artifact_map_valid": artifact_map_valid(PHASE_C),
        "phase_c_audit_artifact_map_valid": artifact_map_valid(PHASE_C_AUDIT),
        "package_map_sha256_exact": sha256_file(
            PACKAGE / "artifact_hashes.json") == EXPECTED_PACKAGE_MAP,
        "phase_c_map_sha256_exact": sha256_file(
            PHASE_C / "artifact_hashes.json") == EXPECTED_PHASE_C_MAP,
        "phase_c_audit_map_sha256_exact": sha256_file(
            PHASE_C_AUDIT / "artifact_hashes.json")
            == EXPECTED_PHASE_C_AUDIT_MAP,
        "source_hashes_exact": source_hashes == seal["source_hashes"],
        "source_revision_exact": manifest.get("source_revision")
            == EXPECTED_REVISION,
        "seal_sha256_exact": sha256_file(SEAL) == EXPECTED_SEAL_SHA256,
        "seal_identity_exact": seal.get("seal_identity")
            == EXPECTED_SEAL_IDENTITY and identity_field_valid(
                seal, "seal_identity"),
        "manifest_identity_exact": run_identity == EXPECTED_RUN_IDENTITY
            and identity(scientific) == EXPECTED_RUN_IDENTITY,
        "manifest_workers_exact": workers == 32 and blas_limit == 1,
        "manifest_cell_order_exact": manifest.get("cell_order")
            == expected_cell_ids(),
        "manifest_atlas_exact": len(manifest.get("atlas", [])) == 21
            and [item.get("candidate_index") for item in manifest["atlas"]]
            == list(range(21)),
        "manifest_forbidden_contract_zero": set(
            manifest.get("forbidden_call_contract", {}).values()) == {0},
        "preflight_identity_exact": preflight.get("pass") is True
            and identity_field_valid(preflight, "preflight_identity")
            and all(preflight.get("checks", {}).values()),
        "cells_and_registry_valid": registry_valid and cells_verified == 768,
        "decision_complete_operational": all((
            decision.get("classification")
                == "B2K_STRUCTURAL_ATLAS_RESPONSE_ONLY_COMPLETE",
            decision.get("complete") is True,
            decision.get("operational") is True,
            decision.get("failed_cell_ids") == [],
            decision.get("run_identity") == EXPECTED_RUN_IDENTITY,
        )),
        "counters_exact": all((
            counters.get("atlas_cells") == 768,
            counters.get("atlas_candidate_fits") == 16128,
            counters.get("archived_anonymous_response_scalar_reads") == 115200,
            counters.get("operational_cells") == 768,
            counters.get("nonoperational_cells") == 0,
            all(counters.get(name) == 0 for name in FORBIDDEN_COUNTERS),
        )),
        "status_complete": status == {
            "status": "complete",
            "run_identity": EXPECTED_RUN_IDENTITY,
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
        "protocol_id": "INDEPENDENT-B2K-PRIMARY-RESPONSE-ONLY-AUDIT-v0",
        "classification": (
            "REMOTE_B2K_PRIMARY_RESPONSE_ONLY_PASS"
            if all(checks.values()) else
            "REMOTE_B2K_PRIMARY_IMPLEMENTATION_OR_OPERATIONAL_FAIL"),
        "pass": all(checks.values()),
        "complete": True,
        "checks": checks,
        "run_identity": run_identity,
        "source_revision": manifest.get("source_revision"),
        "source_hashes": source_hashes,
        "operational_seal_identity": seal.get("seal_identity"),
        "output_artifact_map_sha256": sha256_file(
            OUTPUT / "artifact_hashes.json"),
        "cells_verified": cells_verified,
        "failed_cell": failed_cell,
        "forbidden_calls": {
            name: counters.get(name) for name in FORBIDDEN_COUNTERS
        },
        "truth_reads": 0,
        "verification_time_utc": datetime.now(timezone.utc).isoformat(),
    }
    report["verification_identity"] = identity(report)
    snapshot = LAUNCH / "independent_remote_verifier.py"
    shutil.copyfile(Path(__file__).resolve(), snapshot)
    atomic_json(LAUNCH / "remote_verification.json", report)
    atomic_json(LAUNCH / "status.json", {
        "status": "complete" if report["pass"] else "failed",
        "classification": report["classification"],
        "run_identity": run_identity,
        "cells_verified": cells_verified,
        "verification_identity": report["verification_identity"],
    })
    atomic_json(LAUNCH / "artifact_hashes.json", directory_hashes(LAUNCH))
    if not artifact_map_valid(LAUNCH):
        raise RuntimeError("B2K primary launch artifact map failed")
    print(json.dumps(report, sort_keys=True))
    if not report["pass"]:
        raise RuntimeError(report["classification"])


if __name__ == "__main__":
    main()
