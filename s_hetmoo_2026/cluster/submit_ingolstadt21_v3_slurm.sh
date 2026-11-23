#!/bin/bash
#SBATCH --job-name=shetmoo_ingo_v3
#SBATCH --output=logs/shetmoo_ingo_v3_%A_%a.out
#SBATCH --error=logs/shetmoo_ingo_v3_%A_%a.err
#SBATCH --array=0-4
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=12:00:00
##SBATCH --partition=cpu

set -euo pipefail

export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1

# Point SUMO to the unpacked Linux scenario directory (contains official RESCO v1.0 ingolstadt21.net.xml & .rou.xml)
export SHETMOO_INGOLSTADT21_DIR="${SHETMOO_INGOLSTADT21_DIR:-$(pwd)/cluster/ingolstadt21_resco_v1_data}"

mkdir -p logs

SEEDS=(5001 5002 5003 5004 5005)
SEED="${SEEDS[$SLURM_ARRAY_TASK_ID]}"

echo "[$(date)] Starting official 45D ingolstadt21 v3 4-arm N=300 run: seed=${SEED}"
python3 -u -m engineering_cases.run_ingolstadt21_v3_pilot \
  --budget 300 \
  --seed "${SEED}" \
  --n-oos 30
echo "[$(date)] Completed ingolstadt21 v3 seed=${SEED}"
