# SCAP-HetKG R3 development package

The two patches are alternatives. Start from a separate clean checkout of 864bdb4c394757f5fbadde2b644191a04db2eddc for each. Run commands from the checkout root. Supply the paths to the extracted package and the unmodified R2 summary and targets. Use the repository environment with its test dependencies. No Slurm commands or Git pushes are included. All case arguments are hard-coded development scenarios. Do not pass confirmation files to any script.

```bash
P=/absolute/path/to/extracted/package
S=/absolute/path/to/stage2a_r2_summary.json
T=/absolute/path/to/SCAP_R2_Targets.csv
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
# Optional baseline replays on an unchanged checkout
for i in 0 1 2 3 4 5; do python -W error "$P/SCAP_R2_Replay.py" "$S" "$i"; done
# Select one variant per checkout
tag=SCAP_R3
# Use tag=SCAP_R3_Horizon in the other checkout
git apply --check "$P/$tag.patch"
git apply "$P/$tag.patch"
git apply --reverse --check "$P/$tag.patch"
python -W error "$P/${tag}_Checks.py"
python -W error "$P/${tag}_Gate.py" "$S" "$T"
# Only after a certified R3 run, supply a fourth argument
# python -W error "$P/${tag}_Gate.py" "$S" "$T" /absolute/path/to/stage2a_r3_summary.json
```

The gates use the supplied summary and targets byte digests. They expect exactly the corresponding core source hash in the future R3 certificate. The historical negative-control mode prints failures and exits normally. A future outcome gate checks both routes and exits unsuccessfully if neither passes. Summary-level success leaves the independent raw receipt, selection, mechanism, and engineering checks in the review outstanding. The archived same-seed timing data reflect parallel local execution.

## Reproduce the selected local runs

The R2 replay runner uses the six original cases. For the immediate candidate, run the following after applying its patch.

```bash
for i in 0 1 2 3 4 5; do python -W error "$P/SCAP_R3_Canary.py" "$S" "$i"; done
for i in 6 7 8 9; do python -W error "$P/SCAP_R3_Contrasts.py" "$S" "$i" Full; done
for i in 0 1 2 3 4 5 6 7 8 9; do python -W error "$P/SCAP_R3_Contrasts.py" "$S" "$i" NoCrossSiteVar; done
python -W error "$P/SCAP_R3_Contrasts.py" "$S" 2 NoSplit
```

For the horizon candidate, run the following after applying its patch.

```bash
for i in 2 6 7 8 9; do
  for arm in Full NoCrossSiteVar; do python -W error "$P/SCAP_R3_Contrasts.py" "$S" "$i" "$arm"; done
done
for i in 2 8; do python -W error "$P/SCAP_R3_Contrasts.py" "$S" "$i" NoSplit; done
```

The two check scripts use artificial data. The case runners execute real development simulations locally. Evaluation occurs once the final report is frozen. NoSplit is a diagnostic monkeypatch disabling forward screening in an isolated process. It does not edit the solver. The CSV flags cases with no crossing for which pathwise identity supplies the unsplit result. For Microgrid, physical HV and empirical OOS labels use the existing bank. Synthetic values are ratios based on the frozen reference unit. In the R2 replay JSON, b denotes the signed probit coefficient. In the ceiling CSV, failed_only_b is normalized failed-only area.

The bundle contains 6 R2 replay summaries, 21 immediate and 12 horizon summaries. Elapsed times need not match. Check integrity from the extracted directory with `sha256sum --check SHA256SUMS`. The Python runner, policy, mean and variance modules are the only files modified by each patch. Do not copy scripts into the core package. No source tree, environment or production test migrations are bundled.
