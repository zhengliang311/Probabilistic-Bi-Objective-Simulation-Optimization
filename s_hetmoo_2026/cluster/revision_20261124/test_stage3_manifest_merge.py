"""Small bookkeeping fixtures; no simulation or statistical analysis is executed."""

import json
import unittest
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

from cluster.revision_20261124.build_stage3_manifests import ROOT, build_all
from cluster.revision_20261124.merge_stage3_revision import load_fresh, validate_record


@contextmanager
def fixture_directory():
    directory = Path(__file__).parent / f"test_fixture_{uuid4().hex}"
    directory.mkdir()
    try:
        yield directory
    finally:
        for path in directory.iterdir():
            path.unlink()
        directory.rmdir()


class RevisionBookkeepingTests(unittest.TestCase):
    def test_preserve_original_identities_and_budget(self):
        source_dir = ROOT / "cluster/manifests/or_v3_20261123"
        manifests, summary = build_all(source_dir)
        self.assertEqual(summary["fresh_optimization_evals"], 1012000)
        for wave, data in manifests.items():
            old = json.loads((source_dir / f"{wave}.json").read_text(encoding="utf-8"))
            original = {it["item_key"]: it for group in ("items", "reused_items", "derived_items") for it in old[group]}
            for group in ("items", "reused_items", "derived_items"):
                for item in data[group]:
                    reconstructed = {k: v for k, v in item.items() if k not in ("source_manifest_idx", "source_wave")}
                    reconstructed["idx"] = item["source_manifest_idx"]
                    self.assertEqual(reconstructed, original[item["item_key"]])
            reused_methods = {it.get("method") for it in data["reused_items"]}
            self.assertNotIn("S-HetMOO", reused_methods)
            self.assertNotIn("Pooled-S-MOO", reused_methods)

    @staticmethod
    def fixture(directory):
        item = {"item_key": "fixture", "task_type": "phase4", "idx": 0,
                "problem": "Fixture", "method": "S-HetMOO", "seed": 7, "budget": 8}
        record = {"_item_key": "fixture", "_task_type": "phase4", "_manifest_idx": 0,
                  "_host": "node001", "problem": "Fixture", "method": "S-HetMOO", "seed": 7,
                  "budget": 8, "total_evals": 8, "n_rec": 1, "n_feas": 1, "cvr": 0.0,
                  "hv_ratio": 0.5, "hv_feas": 0.5, "true_hv": 1.0, "logvar3_rmse": 0.2,
                  "igd_feas": 0.3, "max_viol": 0.0, "wall_time_sec": 0.1}
        marker = {"wave": "fixture", "shard_tag": "shard_0_1", "start": 0, "end": 1,
                  "expected_items": [item], "expected_count": 1, "actual_count": 1,
                  "actual_item_keys": ["fixture"], "expected_optimization_evals": 8,
                  "actual_optimization_evals": 8, "actual_oos_evals": 0,
                  "actual_physical_evals": 8, "host": "node001"}
        (directory / "shard_0_1.jsonl").write_text(json.dumps(record) + "\n", encoding="utf-8")
        marker_path = directory / "shard_0_1.done.json"
        marker_path.write_text(json.dumps(marker), encoding="utf-8")
        return {"wave": "fixture", "items": [item]}, marker, marker_path

    def test_valid_completion_marker_and_record_merge(self):
        with fixture_directory() as tmp:
            data, _, _ = self.fixture(Path(tmp))
            records, markers = load_fresh(data, Path(tmp))
            self.assertEqual(list(records), ["fixture"])
            self.assertEqual(markers[0]["actual_count"], 1)

    def test_missing_marker_is_not_completion(self):
        with fixture_directory() as tmp:
            data, _, path = self.fixture(Path(tmp))
            path.unlink()
            with self.assertRaisesRegex(ValueError, "completion marker mismatch"):
                load_fresh(data, Path(tmp))

    def test_completion_cost_must_match_consumed_records(self):
        with fixture_directory() as tmp:
            data, marker, path = self.fixture(Path(tmp))
            marker["actual_optimization_evals"] = 7
            path.write_text(json.dumps(marker), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "count/cost mismatch"):
                load_fresh(data, Path(tmp))

    def test_new_engineering_record_requires_consistent_per_design_risks(self):
        item = {"item_key": "oos", "task_type": "ed24", "idx": 0, "budget": 8, "n_oos": 1000}
        record = {"_item_key": "oos", "_task_type": "ed24", "_manifest_idx": 0, "budget": 8,
                  "total_evals": 8, "n_rec": 1, "n_oos": 1000, "oos_evals": 1000,
                  "total_physical_evals": 1008, "n_feas_strict": 1, "n_feas_tol": 1,
                  "oos_cvr_strict": 0.0, "oos_cvr_tol": 0.0, "oos_hv_strict": 0.1,
                  "oos_hv_tol": 0.1, "oos_mean_viol": 0.04, "oos_max_viol": 0.04,
                  "wall_time_sec": 0.1, "oos_viol_probs": [0.20],
                  "recommended_x": [[4] * 24], "oos_f12": [[0.5, 0.5]]}
        with self.assertRaisesRegex(ValueError, "feasible count differs"):
            validate_record(record, item, "fixture")


if __name__ == "__main__":
    unittest.main()
