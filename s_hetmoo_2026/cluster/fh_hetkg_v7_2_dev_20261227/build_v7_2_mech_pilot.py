"""Prepare the six-cell v7.2 mechanism panel on six Scheduleurm Slurm nodes."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from cluster.fh_hetkg_v7_2_dev_20261227 import build_v7_2_dev_pilot as dev

CELLS = tuple((name, budget) for name in (*dev.OPS_PROBLEMS, "Het-RZDT2") for budget in (300, 800))
METHODS = tuple("FH-HetKG-" + suffix for suffix in (
    "R", "RewardOnly", "PriceOnly", "Control", "S", "R-Joint", "R-Joint0",
    "R-Commit", "R-OneDraw", "R-Gauss", "R-Hom"))
PANEL = dev.Panel("mech", CELLS, METHODS, 24)
PROJECT, MANIFEST, REMOTE_RESULTS = PANEL.project, PANEL.manifest, PANEL.remote_results
build_items, _shard_lpt = PANEL.build_items, PANEL.shard_lpt
DEV_SEEDS, SLURM_NODES = dev.DEV_SEEDS, dev.SLURM_NODES


if __name__ == "__main__":
    dev.main(PANEL)
