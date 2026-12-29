# R3.1 evidence | HOLD

This package contains research code and a failed dev screen. There is no launch command. Keep confirmation IDs 300–319 sealed. No raw slurm receipts or user-supplied files are bundled.

## Recompute the local tables without a repository

From the unpacked evidence folder, use Python 3.12 and a new CSV filename.

```bash
sha256sum -c SHA256SUMS
python -W error SCAP_R3_1_Aggregate.py runs regenerated.csv
cmp regenerated.csv SCAP_R3_1_Results.csv
python -W error SCAP_R3_1_Gate_A.py runs/r31one
```

There are 95 case JSON files. runs/r31base contains eight published Immediate controls, runs/r31one contains 50 Fixed cases and runs/r31two contains 37 Adaptive cases. Case numbers 0 through 5 are Microgrid 800, RZDT2 300, Nonlin 500, Spectral 500, Homo-Null 800 and ED 300. Full is SCAP-C and NoCross is SCAP-C-NoCrossSiteVar. The aggregator deliberately keeps partial cells separate. The Gate A reader rejects a partial directory. Historical and local modes print HOLD on failure and are diagnostic. Do not treat process exit zero as approval.

Each JSON file contains compact terminal results. CVR is one when the report is empty. HV is physical for the operational cases and a ratio for the synthetics. Archive HVr is synthetic only. Loss deltas are Gaussian minus stress cumulative log loss. Pair counts include mandatory pairs. Repeat calls count only optional repeat purchases, including both members of a repeat pair. Split vectors are ordered by objective one, objective two and constraint. The original Microgrid controls include the three post-closure reports. No output here is a certified lease result.

## Clean adaptive build

Set EVIDENCE to the absolute unpacked directory and DATA to the location of the original supplied summaries and CSV. Change to a fresh repository root at the pinned build. Use the project's normal dependencies. Local diagnostics here used Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0 and one BLAS thread per process.

```bash
set -eu
test "$(git rev-parse HEAD)" = 042b1ef16bca389867afbfdc20df479ea1ab57a9
git diff --exit-code HEAD -- s_hetmoo_2026/s_hetmoo_scap
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export PYTHONPATH="$PWD/s_hetmoo_2026${PYTHONPATH:+:$PYTHONPATH}"
git apply --check "$EVIDENCE/SCAP_R3_1.patch"
git apply "$EVIDENCE/SCAP_R3_1.patch"
python -W error "$EVIDENCE/SCAP_R3_1_Checks.py"
git apply --check "$EVIDENCE/SCAP_R3_1_Test_Migration.patch"
git apply "$EVIDENCE/SCAP_R3_1_Test_Migration.patch"
python -W error "$EVIDENCE/SCAP_R3_1_Selected.py"
```

The test-only migration is separate and specific to Adaptive. It changes tests tied to the old Event signature, singleton quantile, and same-size exchange. The direct harness extracts selected functions with AST and supplies fixtures for those functions. It does not run pytest collection or hooks. Source digests cover only the five core files. The alternate SCAP_R3_1_Fixed.patch requires a separate unmodified checkout at the same SHA. Apply it alone and use SCAP_R3_1_Checks.py. Never stack the two core patches or use the Horizon overlay with them.

## Release checks still required

Use the full repository checkout. The following two checks were **not run** in this environment. Keep normal manifest checks, dependency allowlists and independent audits in force. A test failure must be investigated.

```bash
python -m pytest -W error -q s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py
lean --version
lean s_hetmoo_2026/s_hetmoo_scap/lean/SCAPTheorems.lean
```

Verify Lean 4.37.1, all 16 theorem dependency reports, no admitted proofs, and no protected diffs. The mathematical note describes the scope of the identities and the analytical amendments. The old Stage-2A manifest and clean audit do not authorize a new source hash.

## Optional development replay

From a checkout with the intended core, use the original Immediate summary as the terminal unit reference. On an unpatched Immediate checkout this additionally checks the published per-seed score and computes the Microgrid sensitivity table. Data from that file enter only after optimization ends. The optional NoSplit arm disables screening in the replay process solely for a diagnostic. Use the production receipt and evaluation pipeline for certification.

```bash
python -W error "$EVIDENCE/SCAP_R3_1_Replay.py" "$DATA/gate_a_r3_imm_summary.json" 0 100 Full
python -W error "$EVIDENCE/SCAP_R3_1_Replay.py" "$DATA/gate_a_r3_imm_summary.json" 3 100 NoCross
```

To reproduce the exact set of local runs, use the matching checkout for each of r31base, r31one and r31two. Each input filename in that folder supplies the three command arguments CASE-SEED-ARM. Compare outcomes with numerical tolerances across platforms. The original outcomes use 1e-8 absolute tolerance in the script. Small changes in BLAS and numerical ties can propagate to different adaptive paths. Use full precision for gates.

## Historical outcome readers

```bash
python -W error "$EVIDENCE/SCAP_R3_1_Gate_A.py" "$DATA/gate_a_r3_imm_summary.json"
python -W error "$EVIDENCE/SCAP_R3_1_Gate_A.py" "$DATA/gate_a_r3_hor_summary.json"
python -W error "$EVIDENCE/SCAP_R3_1_Gate_B.py" "$DATA/stage2a_r2_summary.json" "$DATA/SCAP_R2_Targets.csv"
```

The third command is a negative control. The proposed new phase labels are gate_a_r3_1 and stage2a_r3_1. The Gate A reader accepts one new summary in the original Gate A schema. For Gate B append the new 200-record summary as a third argument. Both bind the adaptive source digest. These are outcome screens only. Changes to solver, schema, phase or digests require a new prospective freeze. Crossings by channel, split prediction, clean-stream invariance, nested results and raw receipt verification remain separate. No new phase is approved by this review.
