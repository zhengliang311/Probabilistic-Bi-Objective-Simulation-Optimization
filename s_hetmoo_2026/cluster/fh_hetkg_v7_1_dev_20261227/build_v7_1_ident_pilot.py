"""Prepare the nine-cell v7.1 identification panel on six Scheduleurm Slurm nodes."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from cluster.fh_hetkg_v7_1_dev_20261227 import build_v7_1_dev_pilot as dev

CELLS = tuple((name, budget) for name in (*dev.OPS_PROBLEMS, "Het-RZDT2")
              for budget in (300, 800)) + (
    ("HD-Spectral-30", 500), ("HD-Skewed-20", 500), ("Homo-Null-20", 500))
METHODS = tuple("FH-HetKG" + suffix for suffix in (
    "", "-FirstSign", "-Commit", "-DoubleH", "-JointScreen", "-RawTilt", "-Gauss", "-Hom"))
PANEL = dev.Panel("ident", CELLS, METHODS, 360, 24)
PROJECT, MANIFEST, REMOTE_RESULTS = PANEL.project, PANEL.manifest, PANEL.remote_results
build_items, _shard_lpt = PANEL.build_items, PANEL.shard_lpt
DEV_SEEDS, SLURM_NODES = dev.DEV_SEEDS, dev.SLURM_NODES


if __name__ == "__main__":
    dev.main(PANEL)
