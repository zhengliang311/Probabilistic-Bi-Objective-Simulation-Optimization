Implemented **FH-HetKG v5** in the isolated [optimizer package](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo_v5/>) and [Slurm-lease harness](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/cluster/fh_hetkg_v5_dev_20261227/>).

All eight requested Python files and five generated deployment artifacts are complete.

### Verification

```text
25 passed in 74.07s (0:01:14)
```

All 12 mandatory properties passed, including nine live variant smoke tests. Zero pytest warnings or failures.

### HD-Spectral-30 — B=500, seed 100

| Metric | Result |
|---|---:|
| **logvar3_rmse** | **0.319280085820** |
| HV ratio | 0.946252493652 |
| CVR | 0.023255813953 |
| Wall time | 85.342859 s |
| Replications | 20 |
| Selected basis | Spectral |

Both RMSE targets, 0.35 and 0.333, were met. The implementation uses a common information-based active-trend selection rule and rank-scaled half-normal residual prior across every problem.

### B=800 single-threaded results — seed 100

| Problem | Wall (s) | HV¹ | CVR | Uβ | Reps | Link saturation | Fit nonconvergence |
|---|---:|---:|---:|---:|---:|---:|---:|
| ED-Staff-24 | 73.379080 | 0.631032 | 0.074074 | 0.271412 | 101 | 9,715 | 40 |
| Microgrid-BESS-24 | 63.935388 | 0.015533 | 0.000000 | 0.010390 | 175 | 0 | 13 |
| Het-RZDT2 | 35.689727 | 0.987493 | 0.000000 | 0.534559 | 559 | 0 | 0 |

**Mean wall time = 57.668065 seconds**, comfortably below 148 seconds.

¹ Operational results use strict OOS metrics with 1,000 scenarios per design. Het-RZDT2 uses analytic HV ratio and CVR. Timing follows the frozen runner convention, excluding OOS evaluation.

### B=300 comparative diagnostics

All **20/20** requested runs completed with zero NaNs. Each cell reports HV / CVR.

| Problem | Full | Stop | Cut | Hom | Gauss |
|---|---:|---:|---:|---:|---:|
| ED-Staff-24 | .6044 / 0 | .6757 / 0 | .6291 / 0 | .4764 / .1818 | .3784 / .6667 |
| Microgrid-BESS-24 | .0191 / .2500 | .0153 / .1250 | .0124 / 0 | .0141 / 0 | .0130 / 0 |
| HD-Skewed-20 | .9481 / .0435 | .9523 / 0 | .9646 / 0 | .9421 / 0 | .9610 / .0769 |
| Homo-Null-20 | .9341 / 0 | .9296 / 0 | .9023 / 0 | .9515 / 0 | .9534 / 0 |

**Remaining concerns:** Calibration and ablation dominance remain unresolved. Microgrid's flagship predicted 1.85% mean violation probability against 6.44% observed over 264 sequential draws. Gauss outperformed Full in both HV and utility on HD-Skewed, and Hom did so on Homo-Null. The ED saturation and fit nonconvergence counts also warrant review.

### Deployment build

```text
dev_panel_705.json contains 705 runs in 45 shards (dev_panel_45_tasks.jsonl)
dev_canary_1_task.jsonl contains one separate canary for Microgrid-BESS-24|B300|FH-HetKG|s100
source_bundle_fh_hetkg_v5_dev.tar.gz contains 575,519 bytes
```

- Verified nine variants, seeds `100..104`, and Slurm nodes `001..006`.
- Analyzer enforces 705 new plus 510 frozen records and G1–G5 reporting.
- **Zero modified tracked files in all protected directories.** Two pre-existing untracked historical bundles remain untouched.
- No cluster submissions or blind-seed access.

**Verdict:** The implementation, mathematical suite, spectral target and local timing target pass. Scientific acceptance remains open pending the independent audit and full development panel.

