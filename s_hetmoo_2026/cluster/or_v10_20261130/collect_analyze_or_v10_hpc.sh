#!/usr/bin/env bash
# Run on HPC (node002/node004/node005) through Scheduleurm after ALL 335 OR-v10 shards complete.
# Merges 2,680 fresh OR-v10 + 4,320 retained untouched external OR-v6 + 160 derived = 7,160 records,
# generates publication tables, 6 publication figures, trajectory summaries, and a compact tarball (ZERO *.jsonl).
set -euo pipefail

REV_ROOT=/home/zhengliang01/shetmoo_or_v10_20261130_merged_pkg
SOURCE=/home/zhengliang01/scheduleurm_work/s_hetmoo_or_v10_20261130_prod/source
SHARDS_ROOT=/home/zhengliang01/shetmoo_or_v10_20261130_results
ORV6_MERGED=/home/zhengliang01/shetmoo_or_v6_20261126_merged_ref
PYTHON=/home/zhengliang01/shetmoo_venv/bin/python
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export MPLBACKEND=Agg

mkdir -p "$REV_ROOT"
cd "$SOURCE"

"$PYTHON" -u -m cluster.or_v10_20261130.merge_or_v10 \
    --manifest-dir "$SOURCE/cluster/or_v10_20261130/manifests" \
    --shards-root "$SHARDS_ROOT" \
    --or-v6-merged-root "$ORV6_MERGED" \
    --out-root "$REV_ROOT/merged"

"$PYTHON" -u -m paper.summarize_publication_details --results-root "$REV_ROOT/merged"
"$PYTHON" -u -m paper.summarize_prose_statistics --results-root "$REV_ROOT/merged"
"$PYTHON" -u -m paper.generate_or_v10_tables --results-root "$REV_ROOT/merged" --out-dir "$REV_ROOT/merged/publication_tables"
"$PYTHON" -u -m paper.generate_or_v10_figures --results-root "$REV_ROOT/merged" --out-dir "$REV_ROOT/merged/publication_figures"

# Pack ONLY lightweight summary CSVs/JSONs, tables, and 6 figures (ZERO raw *.jsonl!)
tar -czf "$REV_ROOT/compact_or_v10_outputs.tar.gz" \
    --exclude='*.jsonl' \
    -C "$REV_ROOT" merged
ls -lh "$REV_ROOT/compact_or_v10_outputs.tar.gz"
echo "=== OR-v10 HPC merge, tables, 6 figures, trajectory summaries & compact archive COMPLETE ==="
