"""Pack a self-contained Linux/Slurm cluster bundle (`cluster/s_hetmoo_2026_cluster_bundle.tar.gz`).

Includes:
  - All s_hetmoo_2026 source packages (phase0_tan_errata, benchmarks, baselines, s_hetmoo,
    engineering_cases, experiments, cluster) + docs
  - SHA-256 verified official RESCO v1.0 ingolstadt21.net.xml & ingolstadt21.rou.xml
    placed in `s_hetmoo_2026/cluster/ingolstadt21_resco_v1_data/` so Linux SUMO runs
    with ZERO Windows path dependencies!
  - Excludes large local result caches / __pycache__ for a lean ~1-2 MB archive.
"""

from __future__ import annotations

import tarfile
from pathlib import Path

from engineering_cases.ingolstadt21_v2 import prepare_official_resco_v1_mirror


ROOT = Path(__file__).resolve().parent.parent
OUT_TAR = ROOT / "cluster" / "s_hetmoo_2026_cluster_bundle.tar.gz"

INCLUDE_DIRS = [
    "data",
    "phase0_tan_errata",
    "benchmarks",
    "baselines",
    "s_hetmoo",
    "engineering_cases",
    "experiments",
    "paper",
    "cluster",
]
INCLUDE_TOP_FILES = [
    "README.md",
    "PLAN.md",
    "REPRODUCE.md",
    "run_replication.py",
    "THEORY_SKETCH.md",
    "THEORY_PROOFS_EC.md",
    "DEV_LOG_AND_EVIDENCE_20261120.md",
    "ROUTE_A_REVISION_CHANGELOG_20261122.md",
    "CHANGE_RECORD_FROM_31a475b_20261123.md",
]
SKIP_SUBSTRINGS = [
    "__pycache__",
    ".pytest_cache",
    "results_",
    ".tar.gz",
    ".aux",
    ".log",
    ".out",
    ".toc",
]


def _should_skip(rel: str) -> bool:
    return any(s in rel for s in SKIP_SUBSTRINGS)


def main() -> None:
    net_p, rou_p, meta = prepare_official_resco_v1_mirror()
    assert meta["exact_official_resco_v1_net"] == "True", f"Network SHA-256 mismatch: {meta}"

    n_files = 0
    with tarfile.open(OUT_TAR, "w:gz") as tf:
        for fname in INCLUDE_TOP_FILES:
            fp = ROOT / fname
            if fp.exists():
                tf.add(fp, arcname=f"s_hetmoo_2026/{fname}")
                n_files += 1

        for dname in INCLUDE_DIRS:
            dp = ROOT / dname
            if not dp.exists():
                continue
            for fp in sorted(dp.rglob("*")):
                if not fp.is_file():
                    continue
                rel = fp.relative_to(ROOT).as_posix()
                if _should_skip(rel):
                    continue
                # Keep baseline calibration JSONs, skip heavy pilot traces
                tf.add(fp, arcname=f"s_hetmoo_2026/{rel}")
                n_files += 1

        # Embed exact SHA-256 verified official RESCO v1.0 SUMO files
        tf.add(net_p, arcname="s_hetmoo_2026/cluster/ingolstadt21_resco_v1_data/ingolstadt21.net.xml")
        tf.add(rou_p, arcname="s_hetmoo_2026/cluster/ingolstadt21_resco_v1_data/ingolstadt21.rou.xml")
        n_files += 2

    size_mb = OUT_TAR.stat().st_size / (1024 * 1024)
    print(f"[Pack Cluster Bundle] Packed {n_files} files -> {OUT_TAR} ({size_mb:.2f} MB)")
    print(f"  Verified official RESCO v1.0 SHA-256: {meta['net_sha256_lf']}")


if __name__ == "__main__":
    main()
