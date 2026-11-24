"""Prepare explicit GPU2 placements of selected original shards; never change queue state."""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import shlex

from cluster.revision_20261124.build_stage3_manifests import WAVES

HERE = Path(__file__).resolve().parent
GPU2_SOURCE = "/home/erzhu419/shetmoo_revision_20261124/source"
GPU2_RESULTS = "/home/erzhu419/shetmoo_revision_20261124/gpu2_shards"
GPU2_PYTHON = "/home/erzhu419/shetmoo_revision_20261124/compute_venv/bin/python"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--signatures-file", type=Path, required=True, help="JSON list of explicitly selected original signatures")
    parser.add_argument("--source-tasks", type=Path, default=HERE / "remaining_tasks.jsonl")
    parser.add_argument("--submission-receipt", type=Path, default=HERE / "FORMAL_SUBMISSION_RECEIPT.json")
    parser.add_argument("--out-tasks", type=Path, required=True)
    parser.add_argument("--out-mapping", type=Path, required=True)
    args = parser.parse_args()
    selected = json.loads(args.signatures_file.read_text(encoding="utf-8"))
    if not isinstance(selected, list) or not 1 <= len(selected) <= 12 or len(set(selected)) != len(selected):
        raise ValueError("Select 1-12 distinct original signatures explicitly")
    original_tasks = [json.loads(line) for line in args.source_tasks.read_text(encoding="utf-8").splitlines() if line.strip()]
    original_by_sig = {task["signature"]: task for task in original_tasks}
    submitted = json.loads(args.submission_receipt.read_text(encoding="utf-8"))["submitted"]
    ids = {task["signature"]: task["id"] for task in submitted}
    tasks, mapping, counts = [], [], Counter()
    for signature in selected:
        original = original_by_sig[signature]
        tokens = shlex.split(original["cmd"])
        if tokens[tokens.index("-m") + 1] != "cluster.shard_worker":
            raise ValueError(f"Not an original shard worker: {signature}")
        manifest_arg = tokens[tokens.index("--manifest") + 1]
        manifest = json.loads((HERE.parents[1] / manifest_arg).read_text(encoding="utf-8"))
        wave = manifest["wave"]
        start = int(tokens[tokens.index("--start") + 1])
        end = int(tokens[tokens.index("--end") + 1])
        tag = tokens[tokens.index("--shard-tag") + 1]
        if wave not in WAVES or start < 8 or start % 8 or end != start + 8 or end > len(manifest["items"]):
            raise ValueError(f"Not a remaining original eight-item slice: {signature}")
        if tag != f"shard_{start:05d}_{end:05d}" or not signature.endswith(f"/{wave}/{tag}"):
            raise ValueError(f"Shard identity does not match original command: {signature}")
        counts[wave] += 1
        if counts[wave] > 4:
            raise ValueError(f"At most four relocated shards per wave: {wave}")
        tokens[tokens.index("-u") - 1] = GPU2_PYTHON
        tokens[tokens.index("--workers") + 1] = "1"
        tokens[tokens.index("--out-dir") + 1] = f"{GPU2_RESULTS}/{wave}"
        task = dict(original)
        task.pop("allowed_nodes", None)
        task.update(
            cmd=shlex.join(tokens), cwd=GPU2_SOURCE, signature=signature + "/gpu2-relocated",
            description=original["description"] + " (GPU2 placement)", require_node="gpu2",
            cpu=1, ram_mb=2048, vram=0, priority="high", max_auto_retry=0, skip_launch_staging=True,
            reroute_on_node_down=False, env_spec="none",
        )
        task["wait_for_files"] = [*original.get("wait_for_files", []), str(HERE / "receipts/gpu2_compute_aligned.ready")]
        tasks.append(task)
        mapping.append({
            "original_task_id": ids[signature], "original_signature": signature,
            "replacement_signature": task["signature"], "wave": wave,
            "start": start, "end": end, "shard_tag": tag,
            "item_keys": [item["item_key"] for item in manifest["items"][start:end]],
            "original_cmd": original["cmd"], "replacement_cmd": task["cmd"],
        })
    if len({key for entry in mapping for key in entry["item_keys"]}) != 8 * len(mapping):
        raise ValueError("Selected shards overlap in experiment identities")
    for path in (args.out_tasks, args.out_mapping):
        path.parent.mkdir(parents=True, exist_ok=True)
    args.out_tasks.write_text("".join(json.dumps(task) + "\n" for task in tasks), encoding="utf-8")
    args.out_mapping.write_text(json.dumps({
        "status": "prepared_only", "source_tasks": str(args.source_tasks.resolve()),
        "shard_count": len(tasks), "item_count": 8 * len(tasks), "per_wave": dict(counts),
        "gpu2_results_root": GPU2_RESULTS, "placements": mapping,
        "execution_prerequisite": "Operator must confirm each original task never started and cancel it before submitting its replacement; this generator does not inspect or change scheduler state.",
    }, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"prepared_shards": len(tasks), "per_wave": dict(counts), "scheduler_mutations": 0}), flush=True)


if __name__ == "__main__":
    main()
