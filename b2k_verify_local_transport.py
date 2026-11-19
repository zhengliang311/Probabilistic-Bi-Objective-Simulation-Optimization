#!/usr/bin/env python3
"""Independently verify the transported B2K response-only pair locally."""

from __future__ import annotations

import hashlib
import json
import math
import os
import shutil
from pathlib import Path


CODE_ROOT = Path(
    r"E:\从Dell移动到X1\科研同行\谭真\OR投稿\Final_Submission"
    r"\GPR_KG_Code")
BASE = CODE_ROOT / "results" / "correctness_gate"
PRIMARY = BASE / (
    "post_c10_b2k_structural_atlas_postmortem_v0_primary_20260823")
PRIMARY_LAUNCH = BASE / (
    "post_c10_b2k_structural_atlas_postmortem_v0_primary_20260823_launch")
REPRODUCTION = BASE / (
    "post_c10_b2k_structural_atlas_postmortem_v0_repro_20260823")
REPRODUCTION_LAUNCH = BASE / (
    "post_c10_b2k_structural_atlas_postmortem_v0_repro_20260823_launch")
AUDIT = BASE / (
    "post_c10_b2k_structural_atlas_postmortem_v0_transport_audit_20260823")
ARCHIVE = Path(r"C:\tmp\b2k_structural_atlas_pair_20260823.tar.gz")
TRANSPORT_MANIFEST = Path(
    r"C:\tmp\b2k_structural_atlas_pair_20260823_manifest.json")
FAILED_PREFLIGHT = Path(r"C:\tmp\b2k_deployment_preflight_failed.json")
RUN_IDENTITY = (
    "801905d5ee2174961204d023796347744edf589f029297dee5da8d64e4a9e67d")
OUTPUT_MAP_SHA256 = (
    "3225f735b6a3c90055286b1aad5299e1ed5ea40d5d1b458dcecb0f61562470c7")
PRIMARY_VERIFICATION_IDENTITY = (
    "79c0a951bf3278edee11ec641a7e8e4bf730a67459a3d678e5eddddf02534425")
REPRODUCTION_VERIFICATION_IDENTITY = (
    "a041d2e1da39d9c11d70c5c512973b78f0d5b658ccecb8e5ccbd693d89bdc5e7")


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


def cell_ids():
    return [
        f"c{contract}_r{replicate:03d}_o{output}"
        for contract in range(2)
        for replicate in range(128)
        for output in range(3)
    ]


def verify_cells(output):
    paths = sorted((Path(output) / "cells").glob("*.json"))
    if [path.stem for path in paths] != sorted(cell_ids()):
        return False, 0
    pairs = []
    for path in paths:
        record = read_json(path)
        body = dict(record)
        stored = body.pop("cell_identity", None)
        candidates = body.get("candidates", [])
        scalars = []
        for candidate in candidates:
            scalars.extend([
                candidate.get("bic_reml"), candidate.get("objective"),
                candidate.get("gradient_infinity_norm"),
                candidate.get("support_minimum"),
                candidate.get("support_maximum"),
                candidate.get("hessian_minimum_eigenvalue"),
                candidate.get("hessian_maximum_eigenvalue"),
                candidate.get("hessian_inverse_residual"),
            ])
        selected = [
            candidate for candidate in candidates
            if candidate.get("candidate_id") == body.get(
                "selected_candidate_id")
        ]
        if not all((
                identity(body) == stored,
                body.get("cell_id") == path.stem,
                body.get("operational") is True,
                len(candidates) == 21,
                all(candidate.get("pass") is True
                    for candidate in candidates),
                sorted(candidate.get("candidate_index")
                       for candidate in candidates) == list(range(21)),
                sorted(candidate.get("rank") for candidate in candidates)
                    == list(range(1, 22)),
                len(selected) == 1 and selected[0].get("rank") == 1,
                all(value is None or (
                    isinstance(value, (int, float)) and math.isfinite(value))
                    for value in scalars),
        )):
            return False, len(pairs)
        pairs.append([path.stem, stored])
    registry = read_json(Path(output) / "cell_registry.json")
    return all((
        registry.get("run_identity") == RUN_IDENTITY,
        registry.get("cell_count") == 768,
        registry.get("cell_identities") == dict(pairs),
        registry.get("registry_identity") == identity(pairs),
    )), len(pairs)


def main():
    if AUDIT.exists():
        raise FileExistsError(AUDIT)
    transport = read_json(TRANSPORT_MANIFEST)
    transport_identity_valid = identity_field_valid(
        transport, "transport_identity")
    primary_remote = read_json(PRIMARY_LAUNCH / "remote_verification.json")
    reproduction_remote = read_json(
        REPRODUCTION_LAUNCH / "remote_verification.json")
    primary_cells_valid, primary_cells = verify_cells(PRIMARY)
    reproduction_cells_valid, reproduction_cells = verify_cells(REPRODUCTION)
    primary_hashes = directory_hashes(PRIMARY)
    reproduction_hashes = directory_hashes(REPRODUCTION)
    checks = {
        "transport_archive_sha256_exact": sha256_file(ARCHIVE)
            == transport.get("archive_sha256"),
        "transport_archive_size_exact": ARCHIVE.stat().st_size
            == transport.get("archive_bytes"),
        "transport_identity_exact": transport_identity_valid,
        "primary_artifact_map_valid": artifact_map_valid(PRIMARY),
        "primary_launch_artifact_map_valid": artifact_map_valid(
            PRIMARY_LAUNCH),
        "reproduction_artifact_map_valid": artifact_map_valid(REPRODUCTION),
        "reproduction_launch_artifact_map_valid": artifact_map_valid(
            REPRODUCTION_LAUNCH),
        "primary_output_map_sha256_exact": sha256_file(
            PRIMARY / "artifact_hashes.json") == OUTPUT_MAP_SHA256,
        "reproduction_output_map_sha256_exact": sha256_file(
            REPRODUCTION / "artifact_hashes.json") == OUTPUT_MAP_SHA256,
        "primary_reproduction_scientific_byte_exact": primary_hashes
            == reproduction_hashes,
        "primary_cells_and_registry_valid": primary_cells_valid
            and primary_cells == 768,
        "reproduction_cells_and_registry_valid": reproduction_cells_valid
            and reproduction_cells == 768,
        "primary_remote_verification_valid": all((
            primary_remote.get("pass") is True,
            primary_remote.get("verification_identity")
                == PRIMARY_VERIFICATION_IDENTITY,
            identity_field_valid(primary_remote, "verification_identity"),
        )),
        "reproduction_remote_verification_valid": all((
            reproduction_remote.get("pass") is True,
            reproduction_remote.get("verification_identity")
                == REPRODUCTION_VERIFICATION_IDENTITY,
            identity_field_valid(reproduction_remote, "verification_identity"),
            reproduction_remote.get("checks", {}).get(
                "primary_reproduction_byte_exact") is True,
        )),
        "run_identity_exact": read_json(
            PRIMARY / "decision.json").get("run_identity")
            == read_json(REPRODUCTION / "decision.json").get("run_identity")
            == RUN_IDENTITY,
        "failed_preflight_preserved": FAILED_PREFLIGHT.is_file()
            and read_json(FAILED_PREFLIGHT).get("checks", {}).get(
                "server_test_pass") is False,
    }
    report = {
        "protocol_id": "LOCAL-B2K-PAIR-TRANSPORT-AUDIT-v0",
        "classification": (
            "LOCAL_B2K_PAIR_TRANSPORT_PASS"
            if all(checks.values()) else
            "LOCAL_B2K_PAIR_TRANSPORT_FAIL"),
        "pass": all(checks.values()),
        "complete": True,
        "checks": checks,
        "run_identity": RUN_IDENTITY,
        "archive_sha256": sha256_file(ARCHIVE),
        "transport_identity": transport.get("transport_identity"),
        "primary_remote_verification_identity":
            primary_remote.get("verification_identity"),
        "reproduction_remote_verification_identity":
            reproduction_remote.get("verification_identity"),
        "primary_output_map_sha256": sha256_file(
            PRIMARY / "artifact_hashes.json"),
        "reproduction_output_map_sha256": sha256_file(
            REPRODUCTION / "artifact_hashes.json"),
        "scientific_file_count": len(primary_hashes),
        "primary_cells_verified": primary_cells,
        "reproduction_cells_verified": reproduction_cells,
        "truth_reads": 0,
        "stage_2_calls": 0,
    }
    report["local_verification_identity"] = identity(report)
    AUDIT.mkdir(parents=True)
    shutil.copyfile(TRANSPORT_MANIFEST, AUDIT / "transport_manifest.json")
    shutil.copyfile(
        FAILED_PREFLIGHT, AUDIT / "failed_deployment_preflight_v1.json")
    shutil.copyfile(Path(__file__).resolve(), AUDIT / "local_verifier.py")
    atomic_json(AUDIT / "local_verification.json", report)
    atomic_json(AUDIT / "artifact_hashes.json", directory_hashes(AUDIT))
    if not artifact_map_valid(AUDIT):
        raise RuntimeError("local B2K transport audit map failed")
    print(json.dumps(report, sort_keys=True))
    if not report["pass"]:
        raise RuntimeError(report["classification"])


if __name__ == "__main__":
    main()
