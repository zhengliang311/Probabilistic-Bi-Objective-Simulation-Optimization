#!/usr/bin/env bash
# Run through Scheduleurm on gpu2 only after the 605 formal shards finish.
set -euo pipefail
REV_ROOT=/home/erzhu419/shetmoo_revision_20261123
SOURCE="$REV_ROOT/source"
PYTHON=/home/erzhu419/shetmoo_venv/bin/python
HPC=zhengliang01@202.197.46.16
HPC_RESULTS=/home/zhengliang01/shetmoo_revision_20261123_results

# Read only completion metadata on HPC. No intermediate scientific metrics.
ssh -o BatchMode=yes -o ConnectTimeout=20 "$HPC" /home/zhengliang01/shetmoo_venv/bin/python - <<'PY'
import json
from pathlib import Path
source=Path('/home/zhengliang01/scheduleurm_work/s_hetmoo_revision_20261123')
results=Path('/home/zhengliang01/shetmoo_revision_20261123_results')
counts={}
for wave in ['wave1_eng_and_abl','wave2_synth_n300_n500','wave3_synth_n800']:
    manifest=json.loads((source/'cluster/manifests/revision_20261123'/f'{wave}.json').read_text())
    items=manifest['items']
    count=0
    for start in range(0,len(items),8):
        end=min(start+8,len(items))
        tag=f'shard_{start:05d}_{end:05d}'
        marker=results/wave/f'{tag}.done.json'
        if not marker.is_file() or not (results/wave/f'{tag}.jsonl').is_file():
            raise SystemExit(f'Collection deferred: missing completed shard {wave}/{tag}')
        data=json.loads(marker.read_text())
        expected=[item['item_key'] for item in items[start:end]]
        if (data.get('actual_item_keys')!=sorted(expected)
                or data.get('expected_items')!=items[start:end]
                or data.get('actual_count')!=len(expected)):
            raise SystemExit(f'Collection stopped: completion identity mismatch {wave}/{tag}')
        count+=1
    counts[wave]=count
print(json.dumps({'completed_shards':counts,'total':sum(counts.values())}))
PY

# Only flat compact result records and completion records cross to GPU2.
for wave in wave1_eng_and_abl wave2_synth_n300_n500 wave3_synth_n800; do
    mkdir -p "$REV_ROOT/shards_received/$wave"
    rsync -rt --stats -e 'ssh -o BatchMode=yes -o ConnectTimeout=20' \
        --include='*.jsonl' --include='*.done.json' --exclude='*' \
        "$HPC:$HPC_RESULTS/$wave/" "$REV_ROOT/shards_received/$wave/"
done

export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
cd "$SOURCE"
"$PYTHON" -u -m cluster.verify_and_merge_shards \
    --manifest-dir "$SOURCE/cluster/manifests/revision_20261123" \
    --shards-root "$REV_ROOT/shards_received" \
    --baseline-root "$REV_ROOT/baseline_18e9e2e" \
    --out-root "$REV_ROOT/merged"
"$PYTHON" -u -m paper.summarize_publication_details --results-root "$REV_ROOT/merged"
"$PYTHON" -u -m paper.generate_result_tables --results-root "$REV_ROOT/merged"
"$PYTHON" -u -m paper.generate_figures \
    --results-root "$REV_ROOT/merged" \
    --out-dir "$REV_ROOT/paper/figures"
