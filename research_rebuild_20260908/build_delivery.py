"""Build a local research handoff archive without changing historical results."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import zipfile


def selected_paths(root):
    paths = set()
    for pattern in ("*.md", "*.py", "requirements.txt"):
        paths.update(p for p in root.glob(pattern) if p.is_file())
    for folder in ("research_v3", "tests", "reviews", "manuscript", "OR_ConstrainedBiObjectives_v2.0", "outputs"):
        for p in (root / folder).rglob("*"):
            if not p.is_file() or "__pycache__" in p.parts:
                continue
            if p.suffix.lower() in {".pyc", ".pyo", ".aux", ".bbl", ".blg", ".log", ".out"}:
                continue
            paths.add(p)
    for p in (root / "audit").iterdir():
        if p.is_file() and p.suffix.lower() in {".json", ".jsonl", ".py"} and p.name != "delivery_manifest.json":
            paths.add(p)
    for folder in ("legacy_document_text", "pdf_visual_qa"):
        paths.update(p for p in (root / "audit" / folder).rglob("*") if p.is_file())
    return sorted(paths, key=lambda p: p.relative_to(root).as_posix())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("deliverables/OR_Research_Rebuild_20260908.zip"))
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    output = args.output.resolve()
    if not output.is_relative_to(root) or output.exists():
        raise ValueError("Use a new archive filename inside this research directory")
    output.parent.mkdir(parents=True, exist_ok=True)
    files = selected_paths(root)
    records = []
    prefix = root.name + "/"
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for source in files:
            data = source.read_bytes()
            relative = source.relative_to(root).as_posix()
            archive.writestr(prefix + relative, data)
            records.append({"path": relative, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
        manifest = {
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "scope": "Local research handoff: current plans, reviewed ZIP contents, implementation and tests, completed development results including negative results, scientific core excerpts, and audit records.",
            "not_a_submission_ready_manuscript": True,
            "not_a_full_copy_of_original_project": True,
            "excluded": ["Original parent project and its 7.57 GB inventory source files; these remain unchanged locally", "Transient test directories and Python caches", "TeX intermediate and log files", "This archive and previous generated archives"],
            "historical_reproduction_scope": "Original project file inventories and selected extracted text are included; the original 95,070 source files are not. Historical runs must be interpreted with the provenance limitations in the review reports.",
            "code_scope": "Current source is included. Do not substitute its current hashes for a historical experiment's recorded source hashes; revised logging and recovery fixes are documented separately.",
            "file_count_excluding_manifest": len(records),
            "uncompressed_bytes_excluding_manifest": sum(r["bytes"] for r in records),
            "manifest_self_hash_omitted": True,
            "files": records
        }
        manifest_bytes = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        archive.writestr(prefix + "audit/delivery_manifest.json", manifest_bytes)
    # Read every archived entry and verify content digests; do not just trust ZIP CRC.
    with zipfile.ZipFile(output) as archive:
        for record in records:
            actual = archive.read(prefix + record["path"])
            if hashlib.sha256(actual).hexdigest() != record["sha256"]:
                raise RuntimeError("Archive verification failed: " + record["path"])
        if archive.read(prefix + "audit/delivery_manifest.json") != manifest_bytes:
            raise RuntimeError("Archive manifest verification failed")
    (root / "audit/delivery_manifest.json").write_bytes(manifest_bytes)
    archive_hash = hashlib.sha256(output.read_bytes()).hexdigest()
    output.with_suffix(".zip.sha256").write_text(archive_hash + "  " + output.name + "\n", encoding="utf-8")
    print(json.dumps({"archive": str(output), "bytes": output.stat().st_size,
                      "archived_files_including_manifest": len(records) + 1,
                      "every_file_digest_verified": True, "sha256": archive_hash}, ensure_ascii=False))


if __name__ == "__main__":
    main()
