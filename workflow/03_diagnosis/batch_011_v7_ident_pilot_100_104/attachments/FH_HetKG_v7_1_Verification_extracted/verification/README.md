# Round 11 reproducibility guide

Use an unchanged checkout of [edd602c484b704faecabcbca98d22bcb0473a717](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/edd602c484b704faecabcbca98d22bcb0473a717). The report is in the zip root. Run commands from the extracted verification directory with ROOT set to the absolute path to that repository. The diagnostics use the repository's frozen public benchmark data. No network, Slurm lease, secret or Git write is needed for the tests after checkout. Keep Python assertions enabled. Use a separate working copy of this directory if regenerating outputs.

I used Linux, Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0, threadpoolctl and pytest. Use the repository environment and set OPENBLAS_NUM_THREADS, MKL_NUM_THREADS and OMP_NUM_THREADS to 1. Host, BLAS and library changes can change discrete search paths. No production certification or signed receipt generation is claimed. The scripts are diagnostic experiments. They do not install v7.1. Development simulations are limited to 100 through 104.

## Read-only checks and summaries

```bash
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
python -B FH_HetKG_v71_Checks.py "$ROOT"
python -B Auxiliary71.py "$ROOT"
python -B Orientation71.py "$ROOT"
python -B prices/FH_HetKG_v71_Flat_Tie.py "$ROOT"
python -B tail/V71_Admission_Checks.py "$ROOT"
python -B tail/V71_Tail_Weights.py tail/RZ.json tail/MG.json tail/ED.json tail/Null.json tail/Skew.json tail/Spectral.json
python -B Summarize71.py
python -B Timing71.py
python -B Eval71.py
python -B Screen71.py
```

The first command checks 64 file hashes, six source hashes, the identification grid and certificate, the pooled CSV results, 640 deletion comparisons, count DP versus ordered histories, static and one-probe lower bounds, LP upper bounds and an objective-filtration witness. When Hybrid71.py is alongside it, it also checks sign integrals. The second script uses a synthetic validator fixture and checks moment and scoring identities. Orientation71.py changes arbitrary eigensystem signs in a local fixture to expose finite-experiment sensitivity. Run the pinned pytest suite separately if desired. It includes short simulations.

```bash
(cd "$ROOT/s_hetmoo_2026" && python -B -m pytest -p no:cacheprovider -q s_hetmoo_v7/test_fh_hetkg_v7.py)
```

## Individual development replays

```bash
python -B V71_Prefix.py "$ROOT"
python -B V71_Entry.py "$ROOT"
python -B prices/FH_HetKG_v71_Outside_Replay.py "$ROOT" MG 101 300
python -B prices/FH_HetKG_v71_Outside_Replay.py "$ROOT" RZ 101 300
python -B kernel/FH_HetKG_v71_Kernel.py "$ROOT"
python -B kernel/FH_HetKG_v71_Kernel.py "$ROOT" --replay ED
python -B kernel/FH_HetKG_v71_Kernel.py "$ROOT" --replay RZ
python -B tail/V71_Anchor_Correlation.py "$ROOT"
for c in RZ ED MG; do python -B tail/V71_Shadow_Replay.py "$ROOT" "$c" 100 300; done
for c in Null Skew Spectral; do python -B tail/V71_Shadow_Replay.py "$ROOT" "$c" 100 500; done
for a in gauss hybridG; do python -B Hybrid71.py "$ROOT" HN 100 180 "$a"; done
```

## Reproduce the local experimental arms

Each invocation prints one JSON document. The directory names below identify the recorded outputs. Redirect each run to a separate file in a new copy if recalculating summaries. Use one process per invocation because local imports are instrumented in memory. The optional --dev-eval switch runs the paired operational OOS evaluator only after search, at 1,000 development days per distinct returned design. It is inactive for synthetic problems.

```bash
for s in 100 101 102 103 104; do
  for c in RZ MG ED HN; do
    b=300
    if [ "$c" = HN ]; then b=500; fi
    for a in hybrid joint; do
      python -B Hybrid71.py "$ROOT" "$c" "$s" "$b" "$a" --dev-eval
    done
  done
  for c in RZ ED MG; do
    python -B Smoke71.py "$ROOT" "$c" "$s" 800
    if [ "$c" != RZ ]; then python -B Smoke71.py "$ROOT" "$c" "$s" 800 --dev-eval; fi
    python -B Smoke71.py "$ROOT" "$c" "$s" 800 --dev-eval --full-screen
  done
done
```

- `paired/CASE_SEED_B_ARM.json` holds the 40 matched ordinary-tercile tests. `joint` observes two first-reading signs and delegates rare scaled tables to the same ordinary model. It is a lower-information comparator to unrestricted continuous observation. `results.json` pools those files.
- `smoke/CASE_SEED.json` holds the 15 fast timing tests. `ops/CASE_SEED.json` holds ten separate search replays with post-search OOS. `Eval71.py` verifies their path hashes before summarizing. `fullscreen/CASE_SEED.json` holds the 15 original-screen tests. `screen.json` compares the two procedures. The fast screen modifies both polish and retention, so differences cannot isolate a single numerical operation.
- `replay/` contains the two Null 180 comparisons. `prices/` contains the passive counterfactual replay and four-ULP witness. The trajectories are development-only local replays and do not reconstruct private cluster data.
- `kernel/` and `tail/` contain raw endpoint, admission, score and correlation diagnostics. `pytest.log` records the pinned suite with one external plugin warning. All JSON in the archive is generated from these local tests or summaries.

