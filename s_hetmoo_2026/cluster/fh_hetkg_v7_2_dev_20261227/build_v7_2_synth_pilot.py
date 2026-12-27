"""Prepare the remaining three-cell v7.2 synthetic panel on six Scheduleurm Slurm nodes."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from cluster.fh_hetkg_v7_2_dev_20261227 import build_v7_2_dev_pilot as dev

CELLS = (("HD-Skewed-20", 500), ("HD-Spectral-30", 500), ("Homo-Null-20", 500))
METHODS = tuple("FH-HetKG-" + suffix for suffix in (
    "R", "S", "Control", "R-Commit", "R-OneDraw", "R-Gauss", "R-Hom", "S-Gauss", "S-Hom", "S-Commit"))


def panel_for(methods):
    size = len(methods) * len(CELLS) * len(dev.DEV_SEEDS)
    return dev.Panel("synth", CELLS, tuple(methods), min(12, max(1, size // 4)))


PANEL = panel_for(METHODS)
PROJECT, MANIFEST, REMOTE_RESULTS = PANEL.project, PANEL.manifest, PANEL.remote_results
build_items, _shard_lpt = PANEL.build_items, PANEL.shard_lpt
DEV_SEEDS, SLURM_NODES = dev.DEV_SEEDS, dev.SLURM_NODES


if __name__ == "__main__":
    dev.main(PANEL)
