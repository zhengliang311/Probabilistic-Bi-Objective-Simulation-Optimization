**Patch complete. All 18 tests passed in 37.26 seconds.** The development pilot is packaged and locally verified.

| Verification | Result |
|---|---:|
| Scale-invariance regression | PASS — identical demand at HV 0.01 and 0.60 |
| Feasibility fallback regressions | 3/3 PASS |
| Microgrid N=120, seed 100 | 1.072 s, zero NaNs |
| Development runs | 1,130 |
| Full-panel shards | 93 |
| Separate canary | 1 |
| Verified archive members | 56 |
| Bundle size | 512,227 bytes |

All tasks use `s_hetmoo_v3.runner_v3` and the six specified Slurm-lease nodes. The canary is restricted to `slurm_node001`. Only seeds 100–104 are included.

### Deliverables

[Package directory](./s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/)

- [Source bundle](./s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/source_bundle_fh_hetkg_dev.tar.gz)
- [SHA-256 manifest](./s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/SOURCE_MANIFEST_SHA256.json)
- [1,130-run manifest](./s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/manifests/dev_panel_1130.json)
- [Canary task](./s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/dev_canary_1_task.jsonl)
- [93 full-panel tasks](./s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/dev_panel_93_tasks.jsonl)
- [HPC analyzer](./s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/analyze_dev_on_hpc.py)

### Findings and limitations

- The requested relative thresholds are `5.5e-4` and `1.4e-5` at the respective example scales. Exact proportionality holds above the specified `1e-6` scale floor.
- Microgrid returned one best-effort recommendation and zero admissions because every observed design was outside the HV reference rectangle.
- The analyzer passed complete, incomplete, adverse and unresolved synthetic panel checks. Its four compact outputs totaled 60,249 bytes on the complete fixture.
- G1 flags unresolved statistical equivalence for review. G4 automatically checks timing and speedup, with threshold-cascade assessment remaining a source-review judgment.

No protected source files were modified. **No server tasks were submitted.** The next step is the single Slurm-lease canary.

