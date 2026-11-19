#!/usr/bin/env python3
"""Retry the frozen B2K primary with the complete response-free test bundle."""

from pathlib import Path

import b2k_cpu2_launch_primary_fe7a201 as launcher


launcher.ARCHIVE = (
    Path.home() / "b2k_atlas_minrepo_fe7a201_v2_20260823.tar.gz")
launcher.ARCHIVE_SHA256 = (
    "acd080fdcccb64f91a7d00d65bd3951ca2d9935d59f215b2fa8bfebaa9eeeec6")
launcher.REPOSITORY = Path(
    r"D:\OR_B2K_20260823\b2k_atlas_cpu2_minrepo_fe7a201_v2")
launcher.ROOT = launcher.REPOSITORY / "GPR_KG_Code"
launcher.BASE = launcher.ROOT / "results" / "correctness_gate"
launcher.OUTPUT = launcher.BASE / (
    "post_c10_b2k_structural_atlas_postmortem_v0_primary_20260823")
launcher.LAUNCH = launcher.BASE / (
    "post_c10_b2k_structural_atlas_postmortem_v0_primary_20260823_launch")
launcher.RUNNER = launcher.ROOT / "experiments" / (
    "run_post_c10_b2k_structural_atlas_postmortem_v0.py")
launcher.SEAL = launcher.ROOT / (
    "B2K_STRUCTURAL_ATLAS_POSTMORTEM_OPERATIONAL_SEAL_20260823.json")


if __name__ == "__main__":
    launcher.main()
