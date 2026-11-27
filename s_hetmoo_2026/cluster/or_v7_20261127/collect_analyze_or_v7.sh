#!/usr/bin/env bash
# Run on GPU2 through Scheduleurm after ALL 240 OR-v7 HPC shards complete (1,920 fresh runs).
# Merges 1,920 fresh OR-v7 + 5,080 retained OR-v6 + 160 derived = 7,160 canonical records.
set -euo pipefail

REV_ROOT=/home/erzhu419/shetmoo_or_v7_20261127
ORV6_MERGED=/home/erzhu419/shetmoo_or_v6_20261126/merged
SOURCE="$REV_ROOT/source"
PYTHON=/home/erzhu419/shetmoo_venv/bin/python
HPC=zhengliang01@202.197.46.16
HPC_RESULTS=/home/zhengliang01/shetmoo_or_v7_20261127_results
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export MPLBACKEND=Agg

cd "$SOURCE"
for wave in wave1_eng_and_abl wave2_synth_n300_n500 wave3_synth_n800; do
    mkdir -p "$REV_ROOT/shards_received/$wave"
    rsync -rt --include='*.jsonl' --include='*.done.json' --exclude='*' \
        -e 'ssh -o BatchMode=yes -o ConnectTimeout=20' \
        "$HPC:$HPC_RESULTS/$wave/" "$REV_ROOT/shards_received/$wave/"
done

"$PYTHON" -u -m cluster.or_v7_20261127.merge_or_v7 \
    --manifest-dir "$SOURCE/cluster/or_v7_20261127/manifests" \
    --shards-root "$REV_ROOT/shards_received" \
    --or-v6-merged-root "$ORV6_MERGED" \
    --out-root "$REV_ROOT/merged"

"$PYTHON" -u -m cluster.or_v7_20261127.audit_figure_coverage \
    --results-root "$REV_ROOT/merged"

"$PYTHON" -u -m paper.summarize_publication_details --results-root "$REV_ROOT/merged"
"$PYTHON" -u -m paper.summarize_prose_statistics --results-root "$REV_ROOT/merged"
"$PYTHON" -u -m paper.generate_result_tables \
    --results-root "$REV_ROOT/merged" --out-dir "$REV_ROOT/paper/tables"
"$PYTHON" -u -m paper.generate_or_v7_figures \
    --results-root "$REV_ROOT/merged" --out-dir "$REV_ROOT/paper/figures"

# Pack ONLY lightweight summary CSVs/JSONs, LaTeX tables, and figures (ZERO raw *.jsonl!)
tar -czf "$REV_ROOT/compact_or_v7_outputs.tar.gz" \
    --exclude='*.jsonl' \
    -C "$REV_ROOT" merged paper
echo "=== OR-v7 GPU2 merge, coverage audit, forensic audits, tables & figures COMPLETE ==="
