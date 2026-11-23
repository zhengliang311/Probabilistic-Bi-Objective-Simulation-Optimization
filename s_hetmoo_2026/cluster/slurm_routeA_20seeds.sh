#!/bin/bash
#SBATCH --job-name=shetmoo_or_20seeds
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=24:00:00
#SBATCH --array=0-11
#SBATCH --output=logs/or20_%A_%a.out
#SBATCH --error=logs/or20_%A_%a.err

# Route A (Operations Research) 20-Seed Macro-Replication Slurm Array Launcher (P1-4 + P1-5 Complete)
# Covers: ALL 10 Synthetic Benchmarks (N in {300, 500, 800}) + ED-Staff-24 (1000-day CRN, N in {300, 500, 800})
#         + Real CAISO 2024 CSV Microgrid-BESS-24 (1000-day disjoint OOS CRN, N in {300, 500, 800})
#         including genuine BoTorch/Pyro NUTS SAASBO-cMOO baseline (8 methods total).
set -euo pipefail
mkdir -p logs

export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1

PYTHON="${PYTHON:-python3}"

PROBS=(
  "Het-RZDT1"
  "Het-RZDT2"
  "Het-RZDT5-Smooth"
  "HD-Sparse-20"
  "HD-Sparse-50"
  "HD-Nonlin-20"
  "HD-Spectral-30"
  "HD-Spectral-30-Permuted"
  "HD-Skewed-20"
  "Homo-Null-20"
  "ED-Staff-24"
  "Microgrid-BESS-24"
)

TASK="${PROBS[$SLURM_ARRAY_TASK_ID]}"
echo "[Slurm Task $SLURM_ARRAY_TASK_ID] Running 20-seed benchmark (N in {300,500,800}, 8 methods incl. SAASBO-cMOO): $TASK"

if [[ "$TASK" == "ED-Staff-24" ]]; then
  $PYTHON -u -m engineering_cases.run_ed24_full \
    --budgets 300 500 800 --n-seeds 20 --n-oos 1000 --workers 7 \
    --methods S-HetMOO BoTorch-qLogNEHVI SAASBO-cMOO hetGP-cParEGO MORBO-c Pooled-S-MOO GaussPlugin-S-HetMOO Tan-GPR-KG-Fixed \
    --out-dir engineering_cases/results_ed24_v23_20seeds
elif [[ "$TASK" == "Microgrid-BESS-24" ]]; then
  $PYTHON -u -m engineering_cases.run_microgrid24_full \
    --budgets 300 500 800 --n-seeds 20 --n-oos 1000 --workers 7 \
    --methods S-HetMOO BoTorch-qLogNEHVI SAASBO-cMOO hetGP-cParEGO MORBO-c Pooled-S-MOO GaussPlugin-S-HetMOO Tan-GPR-KG-Fixed \
    --out-dir engineering_cases/results_microgrid24_caiso2024_20seeds
else
  $PYTHON -u -m experiments.run_phase4_main \
    --problems "$TASK" --budgets 300 500 800 --n-seeds 20 --workers 7 \
    --methods S-HetMOO BoTorch-qLogNEHVI SAASBO-cMOO MORBO-c hetGP-cParEGO Tan-GPR-KG-Fixed Pooled-S-MOO R1-ZeroRep-S-HetMOO \
    --out-dir experiments/results_phase4_20seeds
fi
