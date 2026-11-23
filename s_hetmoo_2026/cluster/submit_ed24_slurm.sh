#!/bin/bash
#SBATCH --job-name=shetmoo_ed24
#SBATCH --output=logs/shetmoo_ed24_%j.out
#SBATCH --error=logs/shetmoo_ed24_%j.err
#SBATCH --cpus-per-task=16
#SBATCH --mem=16G
#SBATCH --time=06:00:00
##SBATCH --partition=cpu

set -euo pipefail

export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1

mkdir -p logs engineering_cases/results_ed24_full

echo "[$(date)] Starting 20-seed ED-Staff-24 full SOTA benchmark (N=300, 500, 800)"
python3 -u -m engineering_cases.run_ed24_full \
  --budgets 300 500 800 \
  --n-seeds 20 \
  --seed-start 6001 \
  --n-oos 200 \
  --workers "${SLURM_CPUS_PER_TASK:-16}" \
  --out-dir engineering_cases/results_ed24_full
echo "[$(date)] Completed ED-Staff-24 full benchmark"
