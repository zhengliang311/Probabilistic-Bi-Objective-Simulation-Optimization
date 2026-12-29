# FH-HetKG Round 13 diagnostics

This is a read-only review package. It does not implement v7.2. Local runs are supplemental exploratory tests. The archived Slurm experiments remain the primary record. No confirmation searches are included. Use a separate working directory for regenerated outputs if retaining the snapshots.

## Requirements

Use a complete checkout of zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization at `c6cd8c31c68fa6fe3d058e5de0fa7c7351712ca9` with the pinned CAISO data and its Python dependencies. The directory ROOT contains `s_hetmoo_2026` and `workflow`. No network access is needed by these scripts. The local probe environment used Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0 and threadpoolctl 3.6.0. Use Python 3.11 or newer with assertions enabled. Use one process per search. Floating-point and BLAS differences can change paths and measured times.

## Reproducing the review

Run from this extracted directory with ROOT set to the absolute checkout path. The first four commands use stored local outputs and the original published summaries without rerunning searches. The remaining commands are non-simulator probes.

```bash
python -B VerifyManifest.py "$ROOT"
python -B ReviewChecks.py "$ROOT" > new-results.json
python -B FirstCheck.py > new-first.json
python -B NullCheck.py "$ROOT"
python -B MathematicalChecks.py "$ROOT"
python -B aux/Crossing72.py "$ROOT"
python -B aux/Cost72.py "$ROOT"
python -B RateKernel.py "$ROOT"
```

The deliberately separated Gaussian mixture reproduces the guarded Newton overflow in `MathematicalChecks.py`. The result is accurate after the fallback. `RateKernel.py` is a well-conditioned toy benchmark with generated emission and payoff arrays and no physical rollout. Timings will change. `aux/Crossing72.py` includes a mathematical mixed-law equivalence check in its feasible crossing domain. The recommended fit uses a latent mixture of endpoints.

## Regenerating the optional local searches

The following commands overwrite local JSON snapshots in the extracted folder. Run in a fresh copy. Every invocation uses an explicit 100–104 seed checked by the tracked optimizer. The passive scripts consume ordinary dev simulation calls and no validation calls. `LatentPilot.py` uses the standard paired 1,000-scenario evaluation on ED and MG only after each search, and analytic synthetic scoring on RZ.

```bash
set -eu
for case_name in ED MG RZ
do
  for seed in 100 101 102 103 104
  do
    python -B ScreenReplay.py "$ROOT" "$case_name" "$seed" > "runs/${case_name}_${seed}.json"
    for arm in base latent
    do
      python -B LatentPilot.py "$ROOT" "$case_name" "$seed" 300 "$arm" > "pilot/${case_name}_${seed}_300_${arm}.json"
    done
    python -B FirstDraw.py "$ROOT" "$case_name" "$seed" > "draw/${case_name}_${seed}.json"
  done
  python -B aux/Stops72.py "$ROOT" "$case_name" 102 300 > "aux/${case_name}_102_300_stop.json"
done
python -B ReviewChecks.py "$ROOT" > results.json
python -B FirstCheck.py > first.json
```

## Reading the results

- `results.json` contains win counts ordered HV, lower CVR, raw U, certified U, all first three strictly. The RZ arrays are left proposed, shortlisted, positive, sampled, eligible, admitted, retained, right retained, both feasible islands, HV at least .99, and mean unique. The leave-one-out arrays are rounded diagnostic estimates in order HV gain, CVR reduction and utility gain, dropping seeds 100 through 104 respectively.
- `runs` contains cloned-RNG comparisons on Full histories, not independently optimized JointScreen results. The cached-moment comparison can include batch rounding. `pilot` contains independent base and fixed-latent-area searches. Each passive path is compared with the corresponding independent base by a digest of the site sequence and paid lengths. The modified arm is intentionally diagnostic. Its original screen bounds are invalid for certification, and its timer includes duplicate work. Never use these outputs as production receipts.
- `aux` contains passive forced-root checks on the historical prefixes of local Full runs at seed 102. The label `undefined` counts cases with no positive first increment or no usable decomposition. A proposal to continue past a historical stop has no observed future duration.
- `draw` contains B800 passive first-mark data. `first.json` counts violations on first draws in selected episodes, not OOS risk. The sign pairs give total draws and positive signs by bin in order exceedance, high safe, mid safe, deep safe. The auxiliary leave-one-seed-out regression is a descriptive test on actually continued episodes. It is not a causal test or a confirmatory p-value. One local MG104 overflow warning is retained.
- The raw published files contain rounded per-seed numbers. No inference of the original HPC random histories from local simulations is intended. Diagnostic scripts are not part of the signed production source.

## Test-suite fixture

The historical `test_twenty_development_prefixes` expects the previous `FH_HetKG_v7_1_Verification.zip` member `verification/refined.json` at `workflow/03_diagnosis/batch_011_v7_ident_pilot_100_104/attachments/FH_HetKG_v7_1_Verification_extracted/verification/refined.json` in a scratch checkout. Its SHA-256 is `b5e1ed7bce47933b9e8e85d93f850f3bd6c96e68e7e831f8417377870f5dc5eb`. This historical fixture is not required by the scripts above. The fixture and checkout are not redistributed here. The two included pytest logs document the difference.

```bash
cd "$ROOT/s_hetmoo_2026"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
python -B -m pytest -p no:cacheprovider -q s_hetmoo_v7_1/test_fh_hetkg_v7_1.py
```
