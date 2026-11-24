#!/usr/bin/env bash
# Strictly verify shard completion on HPC (any shard_size partition), transfer ONLY
# compact .jsonl/.done.json to GPU2, run zero-conflict verified merge, statistical
# tests, publication tables, and Tan-style portrait Operations Research figures on GPU2.
set -euo pipefail

MODE="${1:-formal}"
REV_ROOT=/home/erzhu419/shetmoo_or_v3_20261123
SOURCE="$REV_ROOT/source"
PYTHON=/home/erzhu419/shetmoo_venv/bin/python
HPC=zhengliang01@202.197.46.16
HPC_SOURCE=/home/zhengliang01/scheduleurm_work/s_hetmoo_or_v3_20261123
HPC_RESULTS=/home/zhengliang01/shetmoo_or_v3_20261123_results
BASELINE_MERGED=/home/erzhu419/shetmoo_revision_20261123/merged

export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1

if [ "$MODE" = "gate" ]; then
    mkdir -p "$REV_ROOT/shards_received/gate_v3_pilot"
    cd "$SOURCE"
    "$PYTHON" -u -m cluster.collect_and_analyze_gate_gpu2 \
        --manifest "$SOURCE/cluster/manifests/or_v3_20261123/gate_v3_pilot.json" \
        --shards-dir "$REV_ROOT/shards_received/gate_v3_pilot" \
        --out-dir "$REV_ROOT/gate_summary"
    exit 0
fi

cd "$SOURCE"
"$PYTHON" -u -m cluster.verify_and_merge_or_v3 \
    --manifest-dir "$SOURCE/cluster/manifests/or_v3_20261123" \
    --shards-root "$REV_ROOT/shards_received" \
    --baseline-merged-root "$BASELINE_MERGED" \
    --out-root "$REV_ROOT/merged"
"$PYTHON" -u -m paper.summarize_publication_details --results-root "$REV_ROOT/merged"
"$PYTHON" -u -m paper.generate_result_tables --results-root "$REV_ROOT/merged"
"$PYTHON" -u -m paper.generate_or_v3_figures \
    --results-root "$REV_ROOT/merged" \
    --out-dir "$REV_ROOT/paper/figures"
