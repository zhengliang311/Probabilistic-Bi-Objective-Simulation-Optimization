"""Verify the first eight completed items per wave without computing research summaries."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import socket

from cluster.revision_20261124.build_stage3_manifests import WAVES
from cluster.revision_20261124.merge_stage3_revision import load_fresh


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest-dir", type=Path, required=True)
    parser.add_argument("--shards-root", type=Path, required=True)
    parser.add_argument("--out-receipt", type=Path, required=True)
    args = parser.parse_args()
    receipt = {
        "ok": False, "checked_on": socket.gethostname(),
        "manifest_dir": str(args.manifest_dir.resolve()),
        "shards_root": str(args.shards_root.resolve()),
        "expected_count": 24, "total_count": 0, "waves": {},
    }
    try:
        for wave in WAVES:
            original = json.loads((args.manifest_dir / f"{wave}.json").read_text(encoding="utf-8"))
            # Retain the exact manifest objects and original indices used by the worker.
            data = {**original, "items": original["items"][:8]}
            if data["wave"] != wave or len(data["items"]) != 8:
                raise ValueError(f"Expected the original first eight items of {wave}")
            records, markers = load_fresh(data, args.shards_root / wave)
            if len(markers) != 1 or (markers[0]["start"], markers[0]["end"]) != (0, 8):
                raise ValueError(f"Expected one completed [0, 8) shard for {wave}")
            optimization = sum(record["total_evals"] for record in records.values())
            oos = sum(record.get("oos_evals", 0) for record in records.values())
            receipt["waves"][wave] = {
                "host": markers[0]["host"], "shard_tag": markers[0]["shard_tag"],
                "count": len(records), "optimization_evals": optimization,
                "oos_evals": oos, "physical_evals": optimization + oos,
            }
            receipt["total_count"] += len(records)
        if receipt["total_count"] != 24:
            raise ValueError("The first three shards did not supply exactly 24 records")
        receipt["ok"] = True
    except Exception as exc:
        receipt["error"] = f"{type(exc).__name__}: {exc}"
    receipt["checked_utc"] = datetime.now(timezone.utc).isoformat()
    args.out_receipt.parent.mkdir(parents=True, exist_ok=True)
    args.out_receipt.write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(receipt, allow_nan=False), flush=True)
    return 0 if receipt["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
