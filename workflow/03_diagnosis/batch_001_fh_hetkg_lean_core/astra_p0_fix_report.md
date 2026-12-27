**Round 1 complete. All 27 regression tests passed.**

Implemented P0-1, P0-2, P0-4, P0-5, P0-6 and P0-7. Preserved the intentional P0-3 certification cap.

| Verification | Result |
|---|---:|
| Exact penalized REML gradient | \(3.60\times10^{-12}\) |
| Finite-difference improvements | None |
| H=1 exploration counterexample | Candidate B wins |
| H=2 binding certification | Replication wins |
| Missing 93 receipts | Blocked, exit 1 |
| Matching 93 receipts | Complete, exit 0 |
| HD-Sparse-20, N=500 | 38.174886100 s |
| HD-Sparse-20, N=800 | **160.142515600 s** |

The numerical solver uses exact Fisher scoring with positive-definite Newton acceleration and exact expected Fisher–Laplace evidence. Both timing runs used development seed 100 and single-threaded BLAS.

**Rebuilt and verified** all 56 archive members against the source and refreshed manifest.

- [Source bundle](s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/source_bundle_fh_hetkg_dev.tar.gz)
- [SHA-256 manifest](s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/SOURCE_MANIFEST_SHA256.json)

No protected files changed. The panel and task lists remain byte-identical. No commit, push, or server dispatch was performed.

