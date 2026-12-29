# R3.2 diagnostic evidence

**Outcome — no design cleared the release condition.** This archive contains the review, 40 paired historical contrasts, 50 local Full screens, 8 local channel interventions, 2 numerical drift traces, 12 distinct first-disagreement probes, deterministic checks and source-level diagnostic scripts. The probes were rerun to price label revelation. They are not independent full trajectories. No unified solver diff, shipping build, protected file change or Slurm submission is included.

## Offline verification

Use Python 3.12 and the project numerical dependencies. Run the following from the unpacked evidence directory.

```bash
sha256sum -c SHA256SUMS
python -W error SCAP_R3_2_Summarize.py regenerated.csv
cmp regenerated.csv SCAP_R3_2_Local.csv
python -W error SCAP_R3_2_Checks.py
python -W error SCAP_R3_2_Drift.py diff measurements/drift/default.json measurements/drift/nehalem.json
```

Summarize reads the compact evidence, checks the accounting and recomputes local tables. Checks alone runs the analytical fixtures. Its optional --lab mode requires the matching experimental core and a c41900a checkout. Those failed development cores are deliberately withheld under the conditional release rule. The exact build hashes, measurement files and implementation-specific logs are included for inspection. The archive reconstructs their summary statistics, not standalone reruns of the rejected builds. The screens used the committed Batch 023 SCAP_R3_1_Replay.py and original Immediate summary. Cases 0–5 in order are Microgrid 800, RZDT2 300, Nonlin 500, Spectral 500, Homo-Null 800, ED 300. All case IDs refer to diagnostics only.

## Independent repository checks

Set EVIDENCE to the absolute unpacked directory. Work from the root of the repository pinned to c41900a46b522efaa5ac76b61a3eada4a0ccec10. Keep the Batch 023 and Batch 024 workflow directories in place. The audit reads only the Batch 024 B and C outcome files and the core source. It writes a CSV only if given a fresh destination. The other three scripts execute development simulations locally. The examples use only development IDs. Use a separate Python process for each case. No script submits jobs.

```bash
test "$(git rev-parse HEAD)" = c41900a46b522efaa5ac76b61a3eada4a0ccec10
python -W error "$EVIDENCE/SCAP_R3_2_Audit.py" new_contrasts.csv
cmp new_contrasts.csv "$EVIDENCE/SCAP_R3_2_Contrasts.csv"
python -W error "$EVIDENCE/SCAP_R3_2_Forks.py" 2 103 F2
python -W error "$EVIDENCE/SCAP_R3_2_Forks.py" 1 102 SCOPE
python -W error "$EVIDENCE/SCAP_R3_2_Forks.py" 0 102 SCALE
python -W error "$EVIDENCE/SCAP_R3_2_Channel.py" P4_O2_exact 2 102 obj
python -W error "$EVIDENCE/SCAP_R3_2_Drift.py" run 5 104 Full > current.json
python -W error "$EVIDENCE/SCAP_R3_2_Drift.py" diff "$EVIDENCE/measurements/drift/default.json" current.json
```

Fork filenames encode case, seed and comparison. SCOPE compares paid to all at exact scale, SCALE compares exact to unit in O2, and F2 compares the new to the historical same-size exchange in unit O2. Both sides use common randomness. The script stops before the first differing purchase and does not inspect simulator truth. Reported access and information use the same frozen paid slate. Channel filenames encode the policy and enabled outputs. All local channel probes are on Nonlin 102. The two Linux kernel runs use the default OpenBLAS target and OPENBLAS_CORETYPE=Nehalem. The script records one entry per optional decision, not every compulsory call. Differences across platforms remain possible. Numerical state hashes are intentionally stricter than equality of actions.

The local environment used Linux, Python 3.12.16, NumPy 2.3.5 and SciPy 1.17.0. Tests and scans of the unchanged Lean source do not establish a fresh kernel pass. The 16 theorem checks and full warnings-as-errors suite remain release requirements.
