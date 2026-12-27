Implemented the post-L-BFGS-B refinement in `joint_hetgp.py`, including damped Newton/Fisher retries, residual-reduction acceptance, and the restricted float64 precision-floor exception.

**Verification passed.**

- **32/32 tests passed** in 63.72 seconds.
- The synthetic 450-site unreplicated stall reached strict KKT convergence.
- All 28 comparison cases produced bit-for-bit identical outputs against `2153aee`.
- Nonconvergence rejection remains intact.
- Regenerated the source manifest and bundle. Both panel files are byte-identical.

Only the two authorized Python files and two requested packaging artifacts changed.

**Ready for the four HPC retries.** No HPC jobs were submitted, no full B800 runs were performed locally, and no dev metrics were inspected. Actual recovery of the four failures remains unverified.

