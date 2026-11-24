"""File-only regressions for the HPC/GPU2 collection block; no experimental data."""

import contextlib
import io
import json
from pathlib import Path
import shutil
import sys
import unittest
from unittest.mock import patch
from uuid import uuid4

from cluster.revision_20261124.build_stage3_manifests import WAVES


HERE = Path(__file__).resolve().parent
SHELL = (HERE / "collect_analyze.sh").read_text(encoding="utf-8")
COLLECT = compile(SHELL.split('"$PYTHON" - "$REV_ROOT" <<\'PY\'\n', 1)[1].split("\nPY\n", 1)[0],
                  "collect_analyze.sh:inline_python", "exec")


class CollectSourcesTest(unittest.TestCase):
    def setUp(self):
        self.root = HERE / f"collect_fixture_{uuid4().hex}"
        self.root.mkdir()
        self.addCleanup(self.remove_fixture)

    def remove_fixture(self):
        self.assertEqual(self.root.resolve().parent, HERE.resolve())
        shutil.rmtree(self.root)

    def shard(self, source, wave, tag, key):
        directory = self.root / source / wave
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"{tag}.jsonl"
        path.write_text(json.dumps({"_item_key": key}) + "\n", encoding="utf-8")
        path.with_suffix(".done.json").write_text(json.dumps({"shard_tag": tag}) + "\n", encoding="utf-8")
        return path

    def collect(self):
        with patch.object(sys, "argv", ["collector", str(self.root)]), contextlib.redirect_stdout(io.StringIO()):
            exec(COLLECT, {"__name__": "__main__"})

    def test_disjoint_sources_copy_and_matching_existing_target_is_retained(self):
        hpc = self.shard("shards_hpc_received", WAVES[0], "shard_a", "item_a")
        gpu = self.shard("gpu2_shards", WAVES[0], "shard_b", "item_b")
        existing = self.shard("shards_received", WAVES[0], "shard_a", "item_a")
        existing_time = existing.stat().st_mtime_ns
        self.collect()
        destination = self.root / "shards_received" / WAVES[0]
        self.assertEqual(len(list(destination.iterdir())), 4)
        for source in (hpc, gpu):
            for path in (source, source.with_suffix(".done.json")):
                self.assertEqual(path.read_bytes(), (destination / path.name).read_bytes())
        self.assertEqual(existing.stat().st_mtime_ns, existing_time)

    def test_same_filename_is_rejected_before_any_copy(self):
        self.shard("shards_hpc_received", WAVES[0], "valid_first_wave", "valid_item")
        self.shard("shards_hpc_received", WAVES[1], "same_name", "item_a")
        self.shard("gpu2_shards", WAVES[1], "same_name", "item_b")
        with self.assertRaisesRegex(ValueError, "filename collision"):
            self.collect()
        self.assertFalse((self.root / "shards_received").exists())

    def test_different_filenames_with_duplicate_identity_are_rejected_before_any_copy(self):
        self.shard("shards_hpc_received", WAVES[0], "valid_first_wave", "valid_item")
        self.shard("shards_hpc_received", WAVES[2], "hpc_name", "same_item")
        self.shard("gpu2_shards", WAVES[2], "gpu_name", "same_item")
        with self.assertRaisesRegex(ValueError, "Duplicate item"):
            self.collect()
        self.assertFalse((self.root / "shards_received").exists())

    def test_different_existing_target_is_not_overwritten(self):
        self.shard("shards_hpc_received", WAVES[0], "shard_a", "new_item")
        self.shard("gpu2_shards", WAVES[0], "shard_b", "other_item")
        existing = self.shard("shards_received", WAVES[0], "shard_a", "preserved_item")
        before = {path.name: path.read_bytes() for path in existing.parent.iterdir()}
        with self.assertRaisesRegex(ValueError, "differs from preserved source"):
            self.collect()
        after = {path.name: path.read_bytes() for path in existing.parent.iterdir()}
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
