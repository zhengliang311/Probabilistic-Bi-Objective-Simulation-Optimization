# Round 15 reproducibility notes

The inputs are in [the repository](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/8ff23328b9a5dff7b8943cacbc4c832352191bbc). Use a clean checkout with the exact Git blob bytes at that commit. Work from the extracted checks directory and set REPO to the absolute checkout root. Python 3.11 or later, NumPy, SciPy and SymPy are sufficient for the supplied scripts with the repository's import dependencies installed. Run without Python optimization so assertions execute.

```bash
python -B Source15.py "$REPO"
python -B Audit15.py "$REPO"
python -B parent_records15.py "$REPO/workflow/03_diagnosis/batch_009_v6_dev_pilot_100_104/hpc_summary/v6_dev_summary.csv" reproduced.csv
python -B ParentValueProbe.py "$REPO"
python -B ParentCacheProbe.py "$REPO"
python -B Proof15.py
lean Report.lean
```

Audit15 reads the 510 compact rows, summary, paired and factorial tables and merge certificate. It reproduces the gate arithmetic. It does not authenticate each original cluster shard. Source15 verifies 65 file digests and the six-file binding plus the uploaded file digests. ParentCacheProbe uses deterministic matrices. Time varies with CPU, BLAS and load. ParentValueProbe uses the pinned selectors, bivariate CDF and independent scalar integration. Proof15 checks SymPy identities, rational counterexamples and the cubic reference recurrence against exhaustive paths and deletions. None of the scripts invokes a benchmark simulation.

Report.lean uses Lean 4 core only. The included source was accepted via the Lean 4 WebAssembly compiler with Init, and lean.txt records the filtered final frontend output and checked source digest. The six lemmas concern integer-scaled payoff fragments. They do not mechanize the entirety of the paper. No optimized hull, Path A policy or new simulator evidence is included.

The original test log refers to running this from the pinned s_hetmoo_2026 subdirectory with pytest available.

```bash
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -B -m pytest -p no:cacheprovider -q -W error s_hetmoo_v7_2/test_fh_hetkg_v7_2.py
```

