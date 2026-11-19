#!/usr/bin/env python3
"""Package the independently sealed B2K primary/reproduction pair."""

from __future__ import annotations

import hashlib
import json
import os
import tarfile
from pathlib import Path


BASE = Path(
    r"D:\OR_B2K_20260823\b2k_atlas_cpu2_minrepo_fe7a201_v2"
    r"\GPR_KG_Code\results\correctness_gate")
NAMES = (
    "post_c10_b2k_structural_atlas_postmortem_v0_primary_20260823",
    "post_c10_b2k_structural_atlas_postmortem_v0_primary_20260823_launch",
    "post_c10_b2k_structural_atlas_postmortem_v0_repro_20260823",
    "post_c10_b2k_structural_atlas_postmortem_v0_repro_20260823_launch",
)
ARCHIVE = Path.home() / "b2k_structural_atlas_pair_20260823.tar.gz"
MANIFEST = Path.home() / "b2k_structural_atlas_pair_20260823_manifest.json"
RUN_IDENTITY = (
    "801905d5ee2174961204d023796347744edf589f029297dee5da8d64e4a9e67d")
OUTPUT_MAP_SHA256 = (
    "3225f735b6a3c90055286b1aad5299e1ed5ea40d5d1b458dcecb0f61562470c7")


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


def atomic_json(path, value):
    temporary = Path(str(path) + ".tmp")
    temporary.write_text(
        json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n",
        encoding="ascii", newline="\n")
    os.replace(temporary, path)


def main():
    if ARCHIVE.exists() or MANIFEST.exists():
        raise FileExistsError("refusing existing B2K transport package")
    directories = [BASE / name for name in NAMES]
    if not all(path.is_dir() and artifact_map_valid(path)
               for path in directories):
        raise RuntimeError("B2K source directory or artifact map invalid")
    primary_map = sha256_file(directories[0] / "artifact_hashes.json")
    reproduction_map = sha256_file(directories[2] / "artifact_hashes.json")
    if primary_map != reproduction_map or primary_map != OUTPUT_MAP_SHA256:
        raise RuntimeError("B2K scientific output maps are not byte exact")
    primary_verification = read_json(
        directories[1] / "remote_verification.json")
    reproduction_verification = read_json(
        directories[3] / "remote_verification.json")
    if not all((
            primary_verification.get("pass") is True,
            reproduction_verification.get("pass") is True,
            primary_verification.get("run_identity") == RUN_IDENTITY,
            reproduction_verification.get("run_identity") == RUN_IDENTITY,
            reproduction_verification.get("checks", {}).get(
                "primary_reproduction_byte_exact") is True,
    )):
        raise RuntimeError("B2K remote verification is not authorized")
    records = {}
    for directory in directories:
        files = [path for path in directory.rglob("*") if path.is_file()]
        records[directory.name] = {
            "file_count": len(files),
            "total_bytes": sum(path.stat().st_size for path in files),
            "artifact_map_sha256": sha256_file(
                directory / "artifact_hashes.json"),
        }
    with tarfile.open(ARCHIVE, "w:gz", compresslevel=6) as archive:
        for directory in directories:
            archive.add(directory, arcname=directory.name, recursive=True)
    payload = {
        "protocol_id": "B2K-STRUCTURAL-ATLAS-PAIR-TRANSPORT-v0",
        "run_identity": RUN_IDENTITY,
        "source_base": str(BASE),
        "directory_order": list(NAMES),
        "directories": records,
        "archive_name": ARCHIVE.name,
        "archive_bytes": ARCHIVE.stat().st_size,
        "archive_sha256": sha256_file(ARCHIVE),
        "primary_reproduction_scientific_byte_exact": True,
        "truth_reads": 0,
        "stage_2_calls": 0,
    }
    payload["transport_identity"] = identity(payload)
    atomic_json(MANIFEST, payload)
    print(json.dumps(payload, sort_keys=True))


if __name__ == "__main__":
    main()
