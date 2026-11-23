# Resumable Local Windows Overnight Runner for Phase 4 Multi-Budget Confirmation
# Usage (from s_hetmoo_2026/):
#   powershell -ExecutionPolicy Bypass -File cluster\run_local_phase4_overnight.ps1

$ErrorActionPreference = "Stop"
$PY = "D:\miniconda3\python.exe"
$WORKERS = 6

$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
$env:OPENBLAS_NUM_THREADS = "1"
$env:NUMEXPR_NUM_THREADS = "1"

Write-Host "=== [Tier 1] Core High-D & Nonlinear Benchmarks (N=300, 500, 800 x 10 seeds) ==="
& $PY -u -m experiments.run_phase4_main `
  --problems HD-Sparse-50 HD-Nonlin-20 HD-Skewed-20 Homo-Null-20 `
  --budgets 300 500 800 `
  --n-seeds 10 `
  --seed-start 4000 `
  --workers $WORKERS `
  --out-dir experiments/results_phase4_local

Write-Host "=== [Tier 2] Spectral + 20D + Het-RZDT Benchmarks (N=300, 500, 800 x 10 seeds) ==="
& $PY -u -m experiments.run_phase4_main `
  --problems HD-Spectral-30 HD-Spectral-30-Permuted HD-Sparse-20 Het-RZDT1 Het-RZDT2 Het-RZDT5-Smooth `
  --budgets 300 500 800 `
  --n-seeds 10 `
  --seed-start 4000 `
  --workers $WORKERS `
  --out-dir experiments/results_phase4_local

Write-Host "=== [Tier 3] Top-up to Full 20 Seeds (seeds 4010..4019, resumable!) ==="
& $PY -u -m experiments.run_phase4_main `
  --budgets 300 500 800 `
  --n-seeds 20 `
  --seed-start 4000 `
  --workers $WORKERS `
  --out-dir experiments/results_phase4_local

Write-Host "=== All Local Phase 4 Tiers Complete! ==="
