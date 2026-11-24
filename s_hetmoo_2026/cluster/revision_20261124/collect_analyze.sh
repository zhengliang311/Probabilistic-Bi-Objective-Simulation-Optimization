#!/usr/bin/env bash
# Run on GPU2 through Scheduleurm after the 240 frozen shards have terminated.
# Transfer only small shard results and completion records; fail on incomplete evidence.
set -euo pipefail

REV_ROOT=/home/erzhu419/shetmoo_revision_20261124
SOURCE="$REV_ROOT/source"
PYTHON=/home/erzhu419/shetmoo_venv/bin/python
HPC=zhengliang01@202.197.46.16
HPC_RESULTS=/home/zhengliang01/shetmoo_revision_20261124_results
BASELINE_MERGED=/home/erzhu419/shetmoo_or_v3_20261123/merged
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export MPLBACKEND=Agg

cd "$SOURCE"
for wave in wave1_eng_and_abl wave2_synth_n300_n500 wave3_synth_n800; do
    mkdir -p "$REV_ROOT/shards_received/$wave"
    rsync -rt --include='*.jsonl' --include='*.done.json' --exclude='*' \
        -e 'ssh -o BatchMode=yes -o ConnectTimeout=20' \
        "$HPC:$HPC_RESULTS/$wave/" "$REV_ROOT/shards_received/$wave/"
done

"$PYTHON" -u -m cluster.revision_20261124.merge_stage3_revision \
    --manifest-dir "$SOURCE/cluster/revision_20261124/manifests" \
    --shards-root "$REV_ROOT/shards_received" \
    --baseline-merged-root "$BASELINE_MERGED" \
    --out-root "$REV_ROOT/merged"
"$PYTHON" -u -m paper.summarize_publication_details --results-root "$REV_ROOT/merged"
"$PYTHON" -u -m paper.generate_result_tables \
    --results-root "$REV_ROOT/merged" --out-dir "$REV_ROOT/paper/tables"
"$PYTHON" -u -m paper.generate_or_v3_figures \
    --results-root "$REV_ROOT/merged" --out-dir "$REV_ROOT/paper/figures"
