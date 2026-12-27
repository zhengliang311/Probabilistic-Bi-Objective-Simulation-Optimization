**Fix complete. All 32 tests passed in 63.44 seconds.**

- Increased refinement iterations from 20 to 80.
- Implemented the matrix-size-scaled precision floor and exhausted-damping fallback.
- Preserved strict KKT, RMS, field and small-matrix rejection thresholds.
- Verified bit-identical outputs against `6faeef5` for representative already-converged primary and L-BFGS-B solves.

**Bundle rebuilt successfully.** All 1,130 panel entries, 93-shard JSONL and canary JSONL are byte-identical.

[Rebuilt source bundle](./s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/source_bundle_fh_hetkg_dev.tar.gz)

No full B800 simulations or HPC submissions were performed. The remaining four runs await HPC validation.