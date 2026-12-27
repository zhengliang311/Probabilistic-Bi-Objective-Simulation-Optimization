**Fixed and verified. All four local seed runs completed successfully with zero `ArithmeticError` exceptions.**

### Root cause and fix

Two distinct failures were reproduced locally.

- **Het-RZDT2 s102** exhausted the Newton line search at 677 sites, with a whitened gradient of `1.141e-6`.
- **ED-Staff-24 s101** exhausted 100 iterations at 440 sites, with whitened and RKHS residuals of `3.663e-6` and `1.415e-5`.

The solver now retries stalled Newton steps with expected Fisher scoring, then uses whitened L-BFGS-B when necessary. It retains qualifying stationary trials lost to floating-point line-search errors and independently verifies both KKT residuals before returning.

The original strict convergence path remains intact. **All 12 primary-path comparisons were bit-for-bit identical**, including predictive means and variances.

### Final verification

| Problem | Budget | Method | Seed | Evaluations | Wall time |
|---|---:|---|---:|---:|---:|
| Het-RZDT2 | 800 | FH-HetKG | 102 | 800/800 | 328.22 s |
| ED-Staff-24 | 500 | FH-HetKG-Unrep | 101 | 500/500 | 280.57 s |
| ED-Staff-24 | 800 | FH-HetKG-Unrep | 100 | 800/800 | 275.20 s |
| ED-Staff-24 | 800 | FH-HetKG-Unrep | 101 | 800/800 | 638.54 s |

- **Pytest — 30/30 passed in 136.13 seconds.**
- Original REML mode, evidence and covariance test passed without relaxation.
- Added ill-conditioned 400-site regression and explicit nonconvergence rejection tests.
- Regenerated the source bundle successfully. Both panel files and the canary remain byte-identical to `HEAD`.

### Exact tracked diff

| File | Added | Removed |
|---|---:|---:|
| `joint_hetgp.py` | 68 | 22 |
| `test_fh_hetkg.py` | 78 | 0 |
| `SOURCE_MANIFEST_SHA256.json` | 2 | 2 |

The regenerated archive contains 517,980 bytes. No protected files changed.

**Verification boundary:** ED seed 100 also completed on the original local solver, so its specific server-side coefficient failure remains unconfirmed locally. The regression independently verifies that failure mechanism. An intermediate implementation encountered a separate Cholesky error on ED seed 101, which did not recur with the final solver. Mean-kernel fitting remains unchanged.

No comparative development scores were inspected. The full 60-failure server recovery has not been dispatched.

