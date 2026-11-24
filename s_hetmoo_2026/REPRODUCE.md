# Current reproduction: Stage-3 count synchronization (2026-11-24)

The baseline commit `b168265` and its results remain unchanged. Follow
[the current research plan](Research_Plan_Revision_20261124.md) and
[the execution pipeline](Unified_Pipeline_Revision_20261124.md) for the bounded
correction. The new manifests specify 1,920 reruns, 4,360 unchanged records and
160 equivalent derived rows. All 240 shards and 1,920 reruns completed; GPU2 task
`t37452` verified and merged all 6,440 records and generated the statistics,
publication tables and figures. Small final results are in `results_revision_20261124/`,
with the exact scope and costs in `MERGE_SUMMARY.json`. The manuscript sources and
their figure/table dependencies are in `paper/revision_20261124/`. Both final PDFs
have 23 pages and incorporate the corrected results. The final interpretation is
in `cluster/revision_20261124/FINAL_RESULT_INTERPRETATION.md`.
Historical claims below describe the original
package, not completion or guarantees of this correction; interpretation errors
are corrected in [Revision_Notes_20261124.md](Revision_Notes_20261124.md).

The three Stage-3 regressions, five merge/metadata tests and the 24-record first-shard
check were completed on the servers before release of the remaining shards.
Current task identities, node environments, bounded launch recoveries and final
execution evidence are retained under `cluster/revision_20261124/`. The shared
Scheduleurm installation was not modified. Raw per-run result files and server
Python environments remain on the servers; they are not included in the local archive.
The retained runtime bundle records the deployed computation source. The current
table generator additionally avoids displaying positive small p-values as zero;
this is a presentation correction, with no change to stored statistics.

To rebuild the two PDFs from the locally retained sources, run `pdflatex
-interaction=nonstopmode -halt-on-error -file-line-error` twice for each `.tex`
file from `paper/revision_20261124/`. Formal reruns and result analysis use the
current execution pipeline on the servers, not the historical commands below.

---

# Historical reproduction: S-HetMOO (`OR-v3`, 2026-11-24)

Historical commits `18e9e2e` and `5c23163` (together with `results_revision_20261123/` and `paper/revision_20261123/`) are preserved intact as historical archives. The current canonical study (`OR-v3`) is documented in [OR_Breakthrough_Review_and_Pipeline_20261123.md](OR_Breakthrough_Review_and_Pipeline_20261123.md) and [Revision_Explanation_5c23163_to_ORv3_20261124.md](Revision_Explanation_5c23163_to_ORv3_20261124.md).

---

## 1. Unit & Mechanism Verification (`60 / 60` Tests)

From `s_hetmoo_2026/`:

```powershell
pytest -q --ignore=cluster/revision_20261123/atomic_replace_fix/test_atomic_replace.py
```

This executes all 60 project unit and regression tests covering full universal-kriging LOO & rank-one $\Delta V_{ii}$ identities, baseline output-standardization coordinates and `qLogNEHVI` sign conventions, monotone FCFS shift-change mechanics (`ed_staffing_24.py`), clamping-aware variance moderation, sample-split pure-error null gating, Total-SSE moment conservation, multi-branch trust-region exploration, Stage-3 sequential binomial-veto certification, shard persistence, and zero-conflict manifest merging.

---

## 2. Server-Side High-Parallel Shard Execution & `gpu2` Merge (`6,440` Records)

All formal simulations, zero-conflict merging, Wilcoxon signed-rank + Holm--Bonferroni tests, LaTeX table generation, and vector figure generation run on Linux compute nodes via `scheduleurm` with jump-server aggregation on `gpu2` (`/home/erzhu419/shetmoo_or_v3_20261123`):

1. **Deterministic SHA-256 Frozen Manifests** (`cluster/manifests/or_v3_20261123/`, built by `python -m cluster.build_or_v3_manifests`):
   - `wave1_eng_and_abl.json` (`sha256=ddaf58be4e649489`): `1,180` fresh runs + `300` unchanged `5c23163` external baseline runs + `160` exact cross-table derived ablation rows = `1,640` records (`106` shards).
   - `wave2_synth_n300_n500.json` (`sha256=b08589c592420978`): `1,200` fresh runs + `2,000` unchanged external baseline runs = `3,200` records (`20` shards).
   - `wave3_synth_n800.json` (`sha256=cbe758f0141108ec`): `600` fresh runs + `1,000` unchanged external baseline runs = `1,600` records (`20` shards).

2. **Shard Worker Execution** (`cluster/shard_worker.py` / `cluster/submit_or_v3_waves.py`):
   ```bash
   python -u -m cluster.shard_worker \
     --manifest cluster/manifests/or_v3_20261123/wave1_eng_and_abl.json \
     --start 0 --end 12 --workers 12 \
     --out-dir /path/to/results/wave1_eng_and_abl \
     --shard-tag shard_00000_00012
   ```

3. **Zero-Conflict Verification, Statistical Analysis, Tables, and Figures on `gpu2`** (`cluster/collect_analyze_or_v3_gpu2.sh`):
   ```bash
   bash cluster/collect_analyze_or_v3_gpu2.sh formal
   ```
   This runs:
   - `python -u -m cluster.verify_and_merge_or_v3` -> verifies all `6,440` records (`unresolved == 0`, `corrupt_records == 0`, `conflicting_duplicates == 0`, `cross_table_identity.mismatches == 0` across all `160` pairs) and writes `MERGE_SUMMARY.json` + Wilcoxon--Holm summaries;
   - `python -u -m paper.summarize_publication_details` -> writes observed-denominator & evaluation-cost CSVs (`publication_details/`);
   - `python -u -m paper.generate_result_tables` -> generates all **10** portrait LaTeX tables (`publication_tables/*.tex`);
   - `python -u -m paper.generate_or_v3_figures` -> generates all **4** portrait *Operations Research* figures (`fig1_scaling_synthetic`, `fig2_mechanism_diagnostics`, `fig3_ed24_operational`, `fig4_microgrid24_operational` in `.pdf` and `.png`).

Per `scheduleurm` data hygiene rules, raw per-run `.jsonl` archives remain on `gpu2`, while compact verified CSV/JSON summaries, `MERGE_SUMMARY.json`, `.tex` tables, and `.pdf`/`.png` figures are checked into `results_or_v3_20261123/`, `paper/tables/`, and `paper/figures/`.

---

## 3. Local Table Regeneration & Dual Manuscript PDF Compilation

From `s_hetmoo_2026/`, regenerate all 10 LaTeX tables from the committed `results_or_v3_20261123/merged` summaries and compile both PDFs into an isolated verification directory:

```powershell
python run_replication.py --out-dir C:\Temp\shetmoo_or_v3_verify
```

Or compile the canonical manuscripts in `paper/` directly:

```powershell
Set-Location paper
foreach ($stem in @('S_HetMOO_Operations_Research_Manuscript', 'S_HetMOO_Electronic_Companion')) {
    1..2 | ForEach-Object {
        pdflatex -interaction=nonstopmode -halt-on-error ($stem + '.tex')
        if ($LASTEXITCODE -ne 0) { throw "Compilation failed: $stem" }
    }
}
```

Both documents compile cleanly in portrait orientation (`0` undefined references/citations, `0` landscape pages, `0` `Overfull \hbox`).
