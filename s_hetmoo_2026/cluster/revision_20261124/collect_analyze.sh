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
    mkdir -p "$REV_ROOT/shards_hpc_received/$wave"
    rsync -rt --include='*.jsonl' --include='*.done.json' --exclude='*' \
        -e 'ssh -o BatchMode=yes -o ConnectTimeout=20' \
        "$HPC:$HPC_RESULTS/$wave/" "$REV_ROOT/shards_hpc_received/$wave/"
done

# Preserve both source directories. Reject duplicate shard names or item identities
# before assembling the small results; the existing merge performs full validation once.
"$PYTHON" - "$REV_ROOT" <<'PY'
import filecmp
import json
from pathlib import Path
import shutil
import sys

from cluster.revision_20261124.build_stage3_manifests import WAVES

root = Path(sys.argv[1])
copies = []
for wave in WAVES:
    names, identities = {}, set()
    for source in (root / "shards_hpc_received" / wave, root / "gpu2_shards" / wave):
        results = {path.stem: path for path in source.glob("*.jsonl")}
        done = {path.name.removesuffix(".done.json"): path for path in source.glob("*.done.json")}
        if set(results) != set(done):
            raise ValueError(f"Unpaired results/completion markers in {source}")
        for tag, path in results.items():
            if path.name in names:
                raise ValueError(f"HPC/GPU2 shard filename collision: {wave}/{tag}")
            with path.open(encoding="utf-8") as stream:
                for line in stream:
                    if line.strip():
                        key = json.loads(line)["_item_key"]
                        if key in identities:
                            raise ValueError(f"Duplicate item across collected shard sources: {key}")
                        identities.add(key)
            names[path.name] = path
            names[done[tag].name] = done[tag]
    destination = root / "shards_received" / wave
    existing = {path.name for pattern in ("*.jsonl", "*.done.json") for path in destination.glob(pattern)}
    if existing - set(names):
        raise ValueError(f"Unexpected earlier collected shards in {destination}: {sorted(existing - set(names))}")
    for name, source in names.items():
        target = destination / name
        if target.exists() and not filecmp.cmp(source, target, shallow=False):
            raise ValueError(f"Collected shard differs from preserved source: {target}")
        copies.append((source, target))

for source, target in copies:
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        shutil.copy2(source, target)
print(f"Assembled {len(copies)} disjoint result/completion files from HPC and GPU2", flush=True)
PY

"$PYTHON" -u -m cluster.revision_20261124.merge_stage3_revision \
    --manifest-dir "$SOURCE/cluster/revision_20261124/manifests" \
    --shards-root "$REV_ROOT/shards_received" \
    --baseline-merged-root "$BASELINE_MERGED" \
    --out-root "$REV_ROOT/merged"
"$PYTHON" -u -m paper.summarize_publication_details --results-root "$REV_ROOT/merged"
"$PYTHON" -u -m paper.summarize_prose_statistics --results-root "$REV_ROOT/merged"
"$PYTHON" -u -m paper.generate_result_tables \
    --results-root "$REV_ROOT/merged" --out-dir "$REV_ROOT/paper/tables"
"$PYTHON" -u -m paper.generate_or_v3_figures \
    --results-root "$REV_ROOT/merged" --out-dir "$REV_ROOT/paper/figures"
