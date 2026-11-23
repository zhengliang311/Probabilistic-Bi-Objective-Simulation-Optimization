#!/bin/bash
#SBATCH --job-name=shetmoo_p4
#SBATCH --output=logs/shetmoo_p4_%A_%a.out
#SBATCH --error=logs/shetmoo_p4_%A_%a.err
#SBATCH --array=0-9
#SBATCH --cpus-per-task=16
#SBATCH --mem=32G
#SBATCH --time=24:00:00
# Uncomment & set partition/account for your Linux Slurm cluster (e.g., CPU partition):
##SBATCH --partition=cpu
##SBATCH --account=your_account

set -euo pipefail

# Ensure single-threaded BLAS/OpenMP/PyTorch inside each ProcessPoolExecutor worker
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1

# Activate your conda/venv environment if needed:
# source ~/miniconda3/etc/profile.d/conda.sh
# conda activate shetmoo

mkdir -p logs experiments/results_phase4_full

PROBLEMS=(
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
)

PROB="${PROBLEMS[$SLURM_ARRAY_TASK_ID]}"
WORKERS="${SLURM_CPUS_PER_TASK:-16}"
OUT_DIR="experiments/results_phase4_full/${PROB}"

echo "[$(date)] Starting Phase 4 shard: problem=${PROB}, budgets=300 500 800, n_seeds=20, workers=${WORKERS}"

python3 -u -m experiments.run_phase4_main \
  --problems "${PROB}" \
  --budgets 300 500 800 \
  --n-seeds 20 \
  --seed-start 4000 \
  --workers "${WORKERS}" \
  --out-dir "${OUT_DIR}"

echo "[$(date)] Completed Phase 4 shard: ${PROB}"
