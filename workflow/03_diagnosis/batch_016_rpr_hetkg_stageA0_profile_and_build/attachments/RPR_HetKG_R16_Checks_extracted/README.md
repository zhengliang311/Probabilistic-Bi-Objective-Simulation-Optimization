# Round 16 reproduction notes

The files in this directory accompany RPR_HetKG_R16_Verdict.md. No simulator, cluster, development panel or confirmation run is required. Use Python with assertions enabled. I ran these checks with Python 3.12.16, NumPy 2.3.5 and SciPy 1.17.0. Set REPO to a local copy of the following revision.

[Reviewed commit](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/921a37303ddf5a63961ac968d9984d27ef09ace0)

### Algebra and exact finite enumeration

```bash
python -B -W error CoverageDP16.py
python -B -W error R16Witness.py
```

CoverageDP16.py is a standard-library exact integer check of a proposed alternative utility. It verifies the inside and outside recurrences by enumerating every strict antichain on three six-site fixtures for all 729 score vectors per fixture. This is a different experiment from the legacy DP enumeration in the repository. R16Witness.py adds NumPy and SciPy. It tests the realized identity, an illustrative pair, an acquisition ranking reversal, the eligibility jump, and a vanishing-correlation example. The analytic proofs are in the report. The numerical integral truncates standardized univariate tails at 12 for verification. Tolerance for a probability threshold allows floating-point errors proportional to machine precision divided by the loading.

### Pinned source and archived evidence

```bash
REPO=/absolute/path/to/repository
python -B -W error R16Witness.py "$REPO"
python -B -W error R16Evidence.py "$REPO" reproduced.csv
```

The optional repository argument to R16Witness.py also compares to the v3 realized utility, the v8 solver and the v8 analytic switch index. R16Evidence.py reads the compact committed JSON outputs, the dossier, source files and frozen dependency manifest. It recomputes the point losses, state weights, leave-one-state sensitivities, profile comparisons and aggregate identities. The four-mode values are transcribed from the rounded dossier table. The lower endpoints come from the compact reports. Without held-out scramble vectors there is no independent variance estimate. CSV values are proportions, with gains in normalized area per call. The supplied logs and CSV record the local results.

### Independent warning-strict subset

Use a clean checkout with the project's test dependencies, pytest, mpmath, and a C compiler for the offline reference checks. This subset is distinct from the team's full 111-test sign-off.

```bash
cd "$REPO/s_hetmoo_2026"
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -B -m pytest -p no:cacheprovider -q -W error s_hetmoo_v8/test_rpr_hetkg_v8.py -k "all_six_point or sparse_dp or compact_dp or strict_ties or coupled_batch or regret_signed or reference_updates or bvnorm or hinge or switch_vs or threshold_jump or scalar_exclusive or prequential or poincare or regret_batch or empty_rare or paid_repeat_nonempty or full_reoptimization or convex_switch or prefix_admission or offline_batch_hull or large_prefix or reflected_signal or extreme_normalized"
```

