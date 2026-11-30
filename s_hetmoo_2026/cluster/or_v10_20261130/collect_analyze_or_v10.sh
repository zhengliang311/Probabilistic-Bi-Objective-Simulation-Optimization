#!/usr/bin/env bash
# Run on GPU2 through Scheduleurm after ALL 335 OR-v10 HPC shards complete (2,680 fresh runs).
# Merges 2,680 fresh OR-v10 + 4,320 retained untouched external OR-v6 + 160 derived = 7,160 records.
set -euo pipefail

REV_ROOT=/home/erzhu419/shetmoo_or_v10_20261130
ORV6_MERGED=/home/erzhu419/shetmoo_or_v6_20261126/merged
SOURCE="$REV_ROOT/source"
PYTHON=/home/erzhu419/shetmoo_venv/bin/python
HPC=zhengliang01@202.197.46.16
HPC_RESULTS=/home/zhengliang01/shetmoo_or_v10_20261130_results
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export MPLBACKEND=Agg

cd "$SOURCE"
for wave in wave1_eng_and_abl wave2_synth_n300_n500 wave3_synth_n800; do
    mkdir -p "$REV_ROOT/shards_received/$wave"
    rsync -rt --include='*.jsonl' --include='*.done.json' --exclude='*' \
        -e 'ssh -o BatchMode=yes -o ConnectTimeout=20' \
        "$HPC:$HPC_RESULTS/$wave/" "$REV_ROOT/shards_received/$wave/"
done

"$PYTHON" -u -m cluster.or_v10_20261130.merge_or_v10 \
    --manifest-dir "$SOURCE/cluster/or_v10_20261130/manifests" \
    --shards-root "$REV_ROOT/shards_received" \
    --or-v6-merged-root "$ORV6_MERGED" \
    --out-root "$REV_ROOT/merged"

"$PYTHON" -u -m paper.summarize_publication_details --results-root "$REV_ROOT/merged"
"$PYTHON" -u -m paper.summarize_prose_statistics --results-root "$REV_ROOT/merged"
"$PYTHON" -u -m paper.generate_or_v10_tables --results-root "$REV_ROOT/merged" --out-dir "$REV_ROOT/merged/publication_tables"
"$PYTHON" -u -m paper.generate_or_v10_figures --results-root "$REV_ROOT/merged" --out-dir "$REV_ROOT/merged/publication_figures"

# Pack ONLY lightweight summary CSVs/JSONs, tables, and figures (ZERO raw *.jsonl!)
tar -czf "$REV_ROOT/compact_or_v10_outputs.tar.gz" \
    --exclude='*.jsonl' \
    -C "$REV_ROOT" merged
echo "=== OR-v10 GPU2 merge, tables, 6 figures, trajectory summaries & compact archive COMPLETE ==="
