# Reproducing the corrected S-HetMOO study

The original commit `18e9e2e` and its result directories remain the historical record. Current execution is specified in [Research_Plan_Revision_20261123.md](Research_Plan_Revision_20261123.md) and [Unified_Pipeline_Revision_20261123.md](Unified_Pipeline_Revision_20261123.md). Use their bounded manifest and new result locations; do not run the historical launch commands against the original output directories.

## Environment and execution

Formal simulations, numerical verification, result merging, statistical analysis and figure generation run on the servers through Scheduleurm. The analysis stage uses GPU2 (CPU execution). Before dispatch, verify the required source files, CAISO data and Python packages on every eligible compute node. The recorded historical environment was Python 3.11.15, NumPy 2.0.2, SciPy 1.14.1, pandas 2.2.3, PyTorch 2.4.1+cpu, BoTorch 0.17.2, GPyTorch 1.15.2, Pyro 1.9.2 and pymoo 0.6.1; this is provenance, not evidence that a new node is already configured. The revision preflight records the actual environment.

The corrected worker receives `--manifest`, `--start`, `--end`, `--workers`, `--out-dir` and `--shard-tag`; it has no `--shard-id` argument. For example, a scheduler task command has the form:

```bash
python -u -m cluster.shard_worker \
  --manifest /absolute/path/to/frozen_revision_manifest.json \
  --start 0 --end 8 --workers 8 \
  --out-dir /absolute/path/to/new_revision_shards \
  --shard-tag shard_00000_00008
```

The dispatcher assigns disjoint manifest slices and unique shard tags. Each shard retains started, completed and failed item records. Corrupt, duplicate or conflicting records stop recovery; interrupted or failed items are not automatically re-evaluated. Already completed child results can be collected after a parent interruption without repeating simulation. Fit-failure response arrays stay on the server. New random streams are not substituted for failures.

The collector checks identities, missing/duplicate records and actual optimization/OOS costs before writing `MERGE_SUMMARY.json`. The corrected publication panel contains 6,320 records, including explicitly identified reused and derived records; that count is not a count of newly simulated runs. Its source directories are directly below the new merged root:

```text
MERGE_SUMMARY.json
results_phase4_20seeds/
results_ablations_sensitivity_20seeds/
results_ed24_v23_20seeds/
results_microgrid24_caiso2024_20seeds/
```

A complete panel is required before the current four-figure build. The receipt distinguishes new evaluations from reused and derived records. The original `MERGE_AUDIT_CERTIFICATE_20SEEDS.json` belongs to the original study and cannot certify the corrected results.

## Code verification

Submit the revision's targeted tests through Scheduleurm using the revision execution plan. The deterministic UK, output-scale, ED event-order and shard-persistence tests address the identified failures. Some older tests execute optimization or Monte Carlo calculations; they are server computations, not part of the archive-only rebuild below. A successful test run does not by itself establish comparative experimental performance.

## Rebuilding figures and PDFs from the corrected merge

Run these commands within the revision source directory on the analysis server as Scheduleurm task commands. Replace the example absolute paths with the frozen execution paths:

```bash
python -m paper.generate_figures \
  --results-root /absolute/path/to/new_corrected_merge \
  --out-dir /absolute/path/to/new_revision_paper/figures

python run_replication.py \
  --results-root /absolute/path/to/new_corrected_merge \
  --out-dir /absolute/path/to/new_revision_paper
```

Both commands require a complete `MERGE_SUMMARY.json` for the 6,320-record corrected panel. There is no fallback to development or historical results. Without `--out-dir`, figure output is `paper/revision_20261123/figures/`, and the combined build writes PDFs to `paper/revision_20261123/`. Historical `paper/figures/` and PDFs are preserved.

`run_replication.py` regenerates four PDF/PNG figures and, when requested, compiles the current manuscript and electronic companion with `pdflatex`. It reports actual steps in `rebuild_status.json`, checks that both PDFs exist and that cross-references resolve, and reports a failed build when a requested dependency or step fails. Use `--skip-pdf` for an explicit figure-only build. The former unused `--fast` argument has been removed.

This rebuild consumes existing merged tables: it copies the nine analyzed TeX fragments from `publication_tables/` into the new paper output's `tables/` directory before compilation. It does not run experiments, unit tests or the statistical table generators, and it does not independently certify the manuscript's numerical statements. Statistical tables are produced by the server-side collector/analysis stage. After compilation, inspect the PDFs visually and reconcile the text and tables with the completed analysis before publication.

## Archived final outputs and local document build

The completed revision used simulation source commit `0e2cf78`, 605 original shards and 4,840 new runs. The GPU2 analysis task `t35846` merged 6,320 records, including 1,320 unchanged historical records and 160 derived table rows; the latter incur no additional simulation calls. Its actual exit code was zero. See `results_revision_20261123/MERGE_SUMMARY.json` for identity and cost accounting and `../reviews/review_18e9e2e_20261123/revision_execution/analysis_submission_receipt.json` for the execution record. The final local archive contains summaries and publication assets. Per-run JSONL needed for a full remerge and run-level plot aggregation, and response arrays retained for numerical investigations, remain on the servers.

GPU2 generates the statistical tables and figures. The current analysis environment has no LaTeX installation, so the final PDFs are compiled locally from those finished assets. This is document compilation only; do not invoke `run_replication.py` locally to regenerate research figures. The checked-in `paper/revision_20261123/tables/` and `figures/` contain the corresponding final inputs. From the project root, the native PowerShell build is:

```powershell
Set-Location paper/revision_20261123
$env:TEXINPUTS = (Get-Location).Path + ';' + (Resolve-Path ..).Path + ';'
foreach ($stem in @('S_HetMOO_Operations_Research_Manuscript', 'S_HetMOO_Electronic_Companion')) {
    1..3 | ForEach-Object {
        pdflatex -interaction=nonstopmode -halt-on-error (Join-Path .. ($stem + '.tex'))
        if ($LASTEXITCODE -ne 0) { throw "Document compilation failed: $stem" }
    }
}
```

Inspect the final logs for unresolved references and the PDFs for table width, page breaks and figure readability. This route uses the final server-generated inputs and preserves the historical PDFs under `paper/`.

## Interpretation and retained evidence

The engineering primary HV and recommendation-risk metrics use the physical 5% threshold. The existing 6.5% tolerance metrics remain sensitivity analyses. Mean run-maximum violation probability and worst run-maximum violation probability are separate quantities; the fraction of infeasible recommended designs is not a probability to compare to the physical 5% threshold. Each engineering design has 1,000 independent OOS response evaluations, accounted for separately from optimization. CAISO scenarios resample held-out days with the stated additional simulation randomness; they are not 1,000 distinct historical days.

Plots retain R1 as an implementable strategy, disclose the adapted baseline names and include unfavorable results. Fixed victory annotations, cropped data-dependent performance axes and claims of causal isolation from multi-component contrasts have been removed. Figure 4 shows strict-threshold feasible HV, the infeasible-recommendation fraction and design-level violation probabilities in separate panels.

Only compact final summaries, figures, PDFs and build/merge receipts are brought back to the local project. Raw responses, checkpoints and full result trees remain on the servers.
