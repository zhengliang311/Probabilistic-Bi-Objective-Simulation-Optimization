#!/usr/bin/env python3
"""Read-only independent verification of the sealed B2J Phase-D primary."""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path


REPOSITORY = Path(r"D:\OR_B2J_20260822\b2j_phase_d_cpu2_minrepo_20e4c61")
ROOT = REPOSITORY / "GPR_KG_Code"
BASE = ROOT / "results" / "correctness_gate"
OUTPUT = BASE / "post_c10_b2j_fresh_calibration_phase_d_v0_primary_20260822"
LAUNCH = BASE / "post_c10_b2j_fresh_calibration_phase_d_v0_primary_20260822_launch"
PACKAGE = BASE / "post_c10_b2j_fresh_calibration_data_v0_primary_20260822" / "fit_package"
PHASE_C = BASE / "post_c10_b2j_fresh_calibration_phase_c_v0_primary_20260822"
SEAL = ROOT / "B2J_PHASE_D_OPERATIONAL_SEAL_20260822.json"
REPORT = Path(r"C:\Users\erzhu419\b2j_phase_d_primary_remote_verification.json")

EXPECTED_RUN = "fa28cb28b689e2e1e2f68161f84b0217c5f769db8e082a88665aa809673eda1b"
EXPECTED_REVISION = "20e4c61eabc8bf12426abfc2fe400fbeebc635d1"
EXPECTED_PROTOCOL = "POST-C10-B2J-FRESH-SMOOTH-EN-REML-PBMAXT-CALIBRATION-v0"
EXPECTED_PACKAGE = "c4fee0cbf519764672af6b5a3010bb44c97ae12424d7ca4485aa16d068ef553f"
EXPECTED_PACKAGE_MAP = "13fd1b3ae5524d5b92f9f99ddc8f7647d81bad2ca3aedd5d71b319fda0342387"
EXPECTED_PHASE_C = "557863c95047873cfd02a05edd2f98edd031459e45ab540787945d9386a138b1"
EXPECTED_PHASE_C_MAP = "343964ab16d0f70a2b8b9a455b8650b9c4a365d289e5e3803168150229c64ba8"
EXPECTED_SEAL_SHA = "b6391811cd4ea7069ef99fe661ebf975812c2ae72426face1b81f280bba95b8b"
EXPECTED_OUTPUT_MAP = "4cbebd60255303c9f8d52523de06aa6dd68be3cbab01734e3dd8fcc211117ca4"
EXPECTED_LAUNCH_MAP = "5163d54dfedaa5cc79fe33652929e35885f406b1e60c97a8c0498cc7f94336f7"
EXPECTED_BOOTSTRAP = "6a04bd6683478c86e13f3b42127ab800cb5a13bbbce85c77c8838a891ae96b95"
EXPECTED_CELLS = 768
EXPECTED_ROWS_PER_CELL = 499
EXPECTED_ROWS = EXPECTED_CELLS * EXPECTED_ROWS_PER_CELL
MODELS = ("primary", "ridge_control", "pooled")
FORBIDDEN_COUNTERS = (
    "truth_reads", "response_seed_reads", "confirmation_seed_reads",
    "simulator_calls", "candidate_generator_calls", "design_optimizer_calls",
    "b3_calls", "stage_2_calls",
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_json(path: Path):
    return json.loads(path.read_text(encoding="ascii"))


def canonical(payload) -> bytes:
    return json.dumps(
        payload, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("ascii")


def identity_valid(payload: dict, key: str) -> bool:
    identity = payload.get(key)
    body = {name: value for name, value in payload.items() if name != key}
    return identity == hashlib.sha256(canonical(body)).hexdigest()


def artifact_map_observed(directory: Path) -> dict[str, str]:
    return {
        item.relative_to(directory).as_posix(): sha256_file(item)
        for item in sorted(directory.rglob("*"))
        if item.is_file() and item.name != "artifact_hashes.json"
    }


def source_path(relative: str) -> Path:
    if relative.startswith("experiments/"):
        return ROOT / relative
    if relative.startswith("test_"):
        return ROOT / relative
    return ROOT / relative


def main() -> None:
    checks: dict[str, bool] = {}
    details: dict[str, object] = {}

    output_map_path = OUTPUT / "artifact_hashes.json"
    launch_map_path = LAUNCH / "artifact_hashes.json"
    output_map = load_json(output_map_path)
    launch_map = load_json(launch_map_path)
    observed_output_map = artifact_map_observed(OUTPUT)
    observed_launch_map = artifact_map_observed(LAUNCH)
    checks["output_artifact_map_valid"] = output_map == observed_output_map
    checks["launch_artifact_map_valid"] = launch_map == observed_launch_map
    checks["output_artifact_map_sha_exact"] = sha256_file(output_map_path) == EXPECTED_OUTPUT_MAP
    checks["launch_artifact_map_sha_exact"] = sha256_file(launch_map_path) == EXPECTED_LAUNCH_MAP

    manifest = load_json(OUTPUT / "run_manifest.json")
    decision = load_json(OUTPUT / "decision.json")
    status = load_json(LAUNCH / "status.json")
    launch = load_json(LAUNCH / "launch.json")
    preflight = load_json(LAUNCH / "deployment_preflight.json")
    seal = load_json(SEAL)
    package_manifest = load_json(PACKAGE / "metadata.json")
    phase_c_manifest = load_json(PHASE_C / "run_manifest.json")

    checks["run_identity_exact"] = (
        manifest.get("run_identity") == decision.get("run_identity")
        == status.get("run_identity") == launch.get("run_identity") == EXPECTED_RUN
    )
    checks["source_revision_exact"] = (
        manifest.get("source_revision") == decision.get("source_revision")
        == launch.get("source_revision") == preflight.get("source_revision")
        == EXPECTED_REVISION
    )
    checks["protocol_exact"] = (
        manifest.get("protocol_id") == decision.get("protocol_id") == EXPECTED_PROTOCOL
    )
    checks["package_identity_exact"] = (
        manifest.get("fit_package_identity") == launch.get("fit_package_identity")
        == preflight.get("fit_package_identity") == package_manifest.get("package_identity")
        == EXPECTED_PACKAGE
    )
    checks["package_map_sha_exact"] = (
        launch.get("fit_package_map_sha256") == preflight.get("fit_package_map_sha256")
        == sha256_file(PACKAGE / "artifact_hashes.json") == EXPECTED_PACKAGE_MAP
    )
    checks["package_map_valid"] = (
        load_json(PACKAGE / "artifact_hashes.json") == artifact_map_observed(PACKAGE)
    )
    checks["phase_c_identity_exact"] = (
        manifest.get("phase_c_run_identity") == phase_c_manifest.get("run_identity")
        == EXPECTED_PHASE_C
    )
    checks["phase_c_map_exact_and_valid"] = (
        sha256_file(PHASE_C / "artifact_hashes.json") == EXPECTED_PHASE_C_MAP
        and load_json(PHASE_C / "artifact_hashes.json") == artifact_map_observed(PHASE_C)
    )
    checks["seal_sha_exact"] = sha256_file(SEAL) == EXPECTED_SEAL_SHA
    checks["seal_parent_exact"] = all((
        seal.get("fit_package_identity") == EXPECTED_PACKAGE,
        seal.get("fit_package_map_sha256") == EXPECTED_PACKAGE_MAP,
        seal.get("phase_c_run_identity") == EXPECTED_PHASE_C,
        seal.get("phase_c_primary_artifact_map_sha256") == EXPECTED_PHASE_C_MAP,
        seal.get("phase_d_execution_authorized") is True,
        seal.get("bootstrap_root_authorized") is True,
        seal.get("bootstrap_root_opened") is False,
        seal.get("confirmation_authorized") is False,
        seal.get("stage_2_authorized") is False,
    ))
    checks["preflight_identity_valid"] = identity_valid(preflight, "preflight_identity")
    checks["preflight_authorized"] = all((
        preflight.get("pass") is True,
        preflight.get("complete") is True,
        all(preflight.get("checks", {}).values()),
        preflight.get("workers") == 32,
        all(value == 0 for value in preflight.get("execution_counters", {}).values()),
    ))
    checks["launch_identity_valid"] = identity_valid(launch, "launch_identity")
    checks["detached_launch_exact"] = all((
        launch.get("alive_after_detached_handshake") is True,
        launch.get("manifest_identity_valid") is True,
        launch.get("workers") == 32,
        launch.get("creation_flags") == 150995464,
    ))

    environment = manifest.get("environment", {})
    thread_controls = environment.get("thread_controls", {})
    checks["environment_exact"] = all((
        environment.get("python") == "3.12.7",
        environment.get("numpy") == "1.26.4",
        environment.get("scipy") == "1.13.1",
        environment.get("device") == "cpu",
        environment.get("dtype") == "float64",
        all(value == "1" for value in thread_controls.values()),
        manifest.get("workers") == 32,
    ))

    source_hashes = launch.get("source_hashes", {})
    checks["source_hashes_exact"] = all(
        source_path(relative).is_file()
        and sha256_file(source_path(relative)) == expected
        for relative, expected in source_hashes.items()
    )
    checks["manifest_staged_hashes_exact"] = all(
        source_path(relative if relative != "run_post_c10_b2j_fresh_calibration_phase_d_v0.py"
                    else "experiments/" + relative).is_file()
        and sha256_file(source_path(
            relative if relative != "run_post_c10_b2j_fresh_calibration_phase_d_v0.py"
            else "experiments/" + relative)) == expected
        for relative, expected in manifest.get("staged_source_hashes", {}).items()
    )

    counters = decision.get("execution_counters", {})
    checks["decision_complete"] = all((
        decision.get("classification") == "B2J_PHASE_D_PBMAXT_SEALED",
        decision.get("complete") is True,
        decision.get("full_phase_d") is True,
        decision.get("bootstrap_root_opened") is True,
        decision.get("failed_cell_ids") == [],
        decision.get("confirmation_authorized") is False,
        decision.get("b3_authorized") is False,
        decision.get("stage_2_authorized") is False,
    ))
    checks["execution_counters_exact"] = all((
        counters.get("requested_cells") == EXPECTED_CELLS,
        counters.get("completed_cells") == EXPECTED_CELLS,
        counters.get("nonoperational_cells") == 0,
        counters.get("bootstrap_refits") == EXPECTED_ROWS,
        counters.get("formal_bootstrap_streams") == 128,
        counters.get("formal_bootstrap_variates") == 9580800,
        counters.get("bootstrap_refits_by_model")
        == {model: 127744 for model in ("pooled", "primary", "ridge_control")},
        all(counters.get(name) == 0 for name in FORBIDDEN_COUNTERS),
    ))
    checks["status_exact"] = status == {
        "classification": "B2J_PHASE_D_PBMAXT_SEALED",
        "complete": True,
        "completed_bootstrap_refits": EXPECTED_ROWS,
        "completed_cells": EXPECTED_CELLS,
        "run_identity": EXPECTED_RUN,
        "total_bootstrap_refits": EXPECTED_ROWS,
        "total_cells": EXPECTED_CELLS,
    }

    bootstrap_meta = load_json(LAUNCH / "bootstrap_innovations.json")
    bootstrap_identity = load_json(OUTPUT / "bootstrap_identity.json")
    bootstrap_npy = LAUNCH / "bootstrap_innovations.npy"
    checks["bootstrap_array_exact"] = (
        sha256_file(bootstrap_npy) == bootstrap_meta.get("array_sha256")
        == bootstrap_identity.get("array_sha256") == EXPECTED_BOOTSTRAP
    )
    checks["bootstrap_metadata_exact"] = all((
        bootstrap_meta == bootstrap_identity,
        bootstrap_meta.get("shape") == [128, 499, 150],
        len(bootstrap_meta.get("row_hashes", [])) == 128,
        bootstrap_meta.get("generator_calls") == 128,
        bootstrap_meta.get("standard_normal_variates") == 9580800,
    ))

    registry = load_json(OUTPUT / "cell_registry.json").get("cells", [])
    registry_by_id = {row["cell_id"]: row for row in registry}
    expected_order = [
        f"c{contract}_r{replicate:03d}_{model}"
        for contract in (0, 1)
        for replicate in range(128)
        for model in MODELS
    ]
    checks["manifest_cell_order_exact"] = manifest.get("cell_order") == expected_order
    checks["registry_exact_count_unique"] = (
        len(registry) == len(registry_by_id) == EXPECTED_CELLS
        and set(registry_by_id) == set(expected_order)
    )

    cell_ids: list[str] = []
    model_counts = Counter()
    contract_counts = Counter()
    replicate_groups: dict[tuple[int, int], list[tuple[str, str]]] = defaultdict(list)
    row_count = 0
    cell_failures: list[str] = []
    for cell_id in expected_order:
        cell_dir = OUTPUT / "cells" / cell_id
        cell_path = cell_dir / "cell.json"
        journal_path = cell_dir / "bootstrap_journal.jsonl"
        try:
            cell = load_json(cell_path)
            registry_row = registry_by_id[cell_id]
            contract_text, replicate_text, model = cell_id.split("_", 2)
            contract = int(contract_text[1:])
            replicate = int(replicate_text[1:])
            cell_hash = sha256_file(cell_path)
            journal_hash = sha256_file(journal_path)
            if not all((
                cell.get("cell_id") == cell_id,
                cell.get("contract_index") == contract,
                cell.get("replicate_index") == replicate,
                cell.get("model") == model,
                cell.get("operational") is True,
                cell.get("completed_bootstrap_rows") == EXPECTED_ROWS_PER_CELL,
                identity_valid(cell, "cell_identity"),
                cell.get("journal_sha256") == journal_hash,
                cell.get("bootstrap_replicate_sha256")
                == bootstrap_meta["row_hashes"][replicate],
                registry_row.get("cell_identity") == cell.get("cell_identity"),
                registry_row.get("file_sha256") == cell_hash,
                registry_row.get("journal_sha256") == journal_hash,
                registry_row.get("operational") is True,
                output_map.get(f"cells/{cell_id}/cell.json") == cell_hash,
                output_map.get(f"cells/{cell_id}/bootstrap_journal.jsonl") == journal_hash,
            )):
                cell_failures.append(cell_id + ":cell")
                continue
            raw = journal_path.read_bytes()
            lines = raw.splitlines()
            if not raw.endswith(b"\n") or len(lines) != EXPECTED_ROWS_PER_CELL:
                cell_failures.append(cell_id + ":row_count")
                continue
            for index, line in enumerate(lines):
                row = json.loads(line)
                if row.get("bootstrap_index") != index or not identity_valid(row, "row_identity"):
                    cell_failures.append(f"{cell_id}:row:{index}")
                    break
            else:
                row_count += len(lines)
                cell_ids.append(cell_id)
                model_counts[model] += 1
                contract_counts[contract] += 1
                replicate_groups[(contract, replicate)].append(
                    (model, cell.get("bootstrap_replicate_sha256")))
        except Exception as error:  # report exact failure without mutating evidence
            cell_failures.append(f"{cell_id}:{type(error).__name__}:{error}")

    checks["all_cell_and_row_seals_valid"] = not cell_failures and row_count == EXPECTED_ROWS
    checks["cell_factor_counts_exact"] = (
        model_counts == Counter({model: 256 for model in MODELS})
        and contract_counts == Counter({0: 384, 1: 384})
        and len(replicate_groups) == 256
    )
    checks["common_bootstrap_pairing_exact"] = all(
        sorted(model for model, _ in members) == sorted(MODELS)
        and len({digest for _, digest in members}) == 1
        and next(iter({digest for _, digest in members}))
        == bootstrap_meta["row_hashes"][replicate]
        for (contract, replicate), members in replicate_groups.items()
    )

    details.update({
        "output_artifact_map_sha256": sha256_file(output_map_path),
        "launch_artifact_map_sha256": sha256_file(launch_map_path),
        "output_files_hashed": len(observed_output_map),
        "launch_files_hashed": len(observed_launch_map),
        "cells_verified": len(cell_ids),
        "rows_verified": row_count,
        "cell_failures": cell_failures[:20],
        "model_counts": dict(model_counts),
        "contract_counts": dict(contract_counts),
    })
    passed = all(checks.values())
    report = {
        "classification": (
            "REMOTE_B2J_PHASE_D_PRIMARY_INDEPENDENT_PASS"
            if passed else "REMOTE_B2J_PHASE_D_PRIMARY_INDEPENDENT_FAIL"
        ),
        "complete": True,
        "pass": passed,
        "run_identity": EXPECTED_RUN,
        "checks": checks,
        "check_count": len(checks),
        "details": details,
        "verified_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    report["verification_identity"] = hashlib.sha256(canonical(report)).hexdigest()
    REPORT.write_text(
        json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="ascii", newline="\n",
    )
    print(json.dumps({
        "classification": report["classification"],
        "pass": passed,
        "check_count": len(checks),
        "failed_checks": [name for name, value in checks.items() if not value],
        "details": details,
        "verification_identity": report["verification_identity"],
        "report_sha256": sha256_file(REPORT),
    }, sort_keys=True))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
