"""Pack clean OR-v4 source bundle with SHA-256 verification."""

from __future__ import annotations

import hashlib
import json
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def main() -> None:
    files = set()
    for dirname in ["s_hetmoo", "baselines", "benchmarks", "engineering_cases", "experiments", "phase0_tan_errata"]:
        files.update(
            p
            for p in (ROOT / dirname).rglob("*.py")
            if not any(part in ("__pycache__",) or "tmp" in part for part in p.relative_to(ROOT).parts)
        )
    files.update((ROOT / "cluster").glob("*.py"))
    files.update((ROOT / "paper").glob("*.py"))
    files.update(HERE.glob("*.py"))
    files.update(HERE.glob("*.sh"))
    files.update((HERE / "manifests").glob("*.json"))
    files.update((ROOT / "cluster/manifests/or_v3_20261123").glob("wave*.json"))
    files.update((ROOT / "data/caiso_2024").glob("*"))
    if (ROOT / "cluster/requirements_cluster.txt").exists():
        files.add(ROOT / "cluster/requirements_cluster.txt")
    # Also ensure __init__.py in cluster/or_v4_20261124
    init_p = HERE / "__init__.py"
    if not init_p.exists():
        init_p.write_text("", encoding="utf-8")
    files.add(init_p)

    files = sorted(p for p in files if p.is_file())
    bundle = HERE / "source_bundle_or_v4.tar.gz"
    sha_map = {}
    with tarfile.open(bundle, "w:gz") as tar:
        for p in files:
            rel = p.relative_to(ROOT).as_posix()
            tar.add(p, arcname=rel)
            sha_map[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    (HERE / "SOURCE_MANIFEST_SHA256.json").write_text(
        json.dumps(sha_map, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({"files": len(files), "bundle_bytes": bundle.stat().st_size}))


if __name__ == "__main__":
    main()
