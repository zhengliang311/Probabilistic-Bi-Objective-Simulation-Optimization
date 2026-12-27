Implemented FH-HetKG v4, including Route A, Route B1, Risk01 and all six ablations.

**All 34 tests passed.** The local B=800 timing gate passed with a mean wall time of **32.158 seconds**.

### Verification

| Check | Result |
|---|---:|
| Deterministic mathematical tests | 18/18 |
| B=120 integration runs | 15/15 |
| B=800 timing runs | 3/3 |
| Development manifest | 705 runs |
| Slurm-only shards | 45 |
| Verified bundle entries | 65 |
| Modified protected files | 0 |

### B=800 timing

Seed 100, single-threaded BLAS, in seconds.

| Subsystem | ED-Staff-24 | Microgrid-BESS-24 | Het-RZDT2 |
|---|---:|---:|---:|
| Rebuild | 8.400399 | 8.049737 | 6.373625 |
| Online update | 2.083798 | 2.142716 | 1.745930 |
| Candidate prediction | 22.432858 | 22.594843 | 10.838586 |
| Allocation | 3.630298 | 2.479920 | 5.063160 |
| Simulation | 0.471888 | 0.066880 | 0.041366 |
| Terminal | 0.007133 | 0.005095 | 0.006668 |
| Other | 0.013532 | 0.013264 | 0.011972 |
| **Total** | **37.039906** | **35.352456** | **24.081308** |

### Deliverables

- [V4 implementation](s_hetmoo_2026/s_hetmoo_v4/)
- [Verification suite](s_hetmoo_2026/s_hetmoo_v4/test_fh_hetkg_v4.py)
- [Development manifest](s_hetmoo_2026/cluster/fh_hetkg_v4_dev_20261227/manifests/dev_panel_705.json)
- [Source bundle](s_hetmoo_2026/cluster/fh_hetkg_v4_dev_20261227/source_bundle_fh_hetkg_v4_dev.tar.gz)
- [SHA-256 manifest](s_hetmoo_2026/cluster/fh_hetkg_v4_dev_20261227/SOURCE_MANIFEST_SHA256.json)
- [Receipt-gated analyzer](s_hetmoo_2026/cluster/fh_hetkg_v4_dev_20261227/analyze_v4_dev_on_hpc.py)

### Remaining limitations

- The isolated 800-site variance fit measured approximately **120 ms**, exceeding the requested 2 ms target. The full optimizer comfortably satisfies the runtime gate.
- Half-normal amplitude integration uses numerical quadrature. Non-Gaussian online conditioning uses local quadratic approximations.
- At B=800, ED made zero sequential repeats. Both operational benchmarks selected the common-scale variance model. At B=120, all three variants used the safest-design fallback on both operational benchmarks. These adverse findings warrant investigation during the development evaluation.

The analyzer passed an in-memory 1,215-record merge exercise. **No HPC jobs were submitted, no scientific gate verdict was issued, and confirmation seeds 300–319 remain untouched.** All pre-existing untracked files were preserved.

