**Part 1 completed.** All ten frozen `c64` histories reproduced exactly against the committed ledger. Every continuation variant had negative mean Δ in both cells.

### Key results

Win rates show positive Δ / Δ exceeding two paired SE. Cost is the mean number of fresh openings displaced.

| Continuation | ED win % | RZDT2 win % | Cost ED / RZ | Mean Δ ×10³ ED / RZ | Added s/run¹ |
|---|---:|---:|---:|---:|---:|
| Cont1_Exact | 28.45 / 4.31 | 27.68 / 3.66 | 0.058 / 0.064 | −0.193 / −0.175 | 1.560 |
| Cont2_TwoPair | 26.35 / 4.31 | 29.85 / 2.58 | 0.123 / 0.096 | −0.383 / −0.200 | 1.571 |
| ContQ_QuarterH | 5.05 / 0.00 | 29.72 / 2.44 | 0.860 / 0.919 | −5.083 / −0.841 | 1.411 |
| ContH_FullCommit | 0.74 / 0.00 | 6.78 / 0.95 | 6.778 / 4.664 | −41.986 / −18.528 | 1.116 |
| Cont1_ProbWeighted | 29.43 / 7.76 | 27.68 / 10.18 | 0.036 / 0.050 | −0.026 / −0.025 | 1.456 |

¹ Measured component times with equal-count skipping, excluding nomination. Witness reconstruction and both nominations added 0.236 s/run.

### Verified invariants

- Replay maximum absolute difference **0.0** across all committed non-timing fields.
- **1,582** optional decisions, zero duplicate slate rows.
- **9,294/9,294** completions spent exactly H calls.
- **950/7,745** comparisons degenerate, maximum absolute Δ **0.0**.
- Baseline and all three projected implementations compile at **1,099/1,100 physical LOC** after removing 21 blank lines from the projected mean module. Before compaction, each projection totals 1,120 lines.
- Core Git diff empty. No new policy trajectories or Slurm jobs.

An additional Linux-trace check matched 448/449 recorded choices. One RZDT2 s104 slate-index discrepancy remains unresolved because the Linux trace omits the fresh design coordinates. The same ten frozen histories were replayed again after this check interrupted the initial collection.

### Mechanical interpretation

**ED s102:** Among 47 empty-report states, Cont1 won 20 while FullCommit won zero and displaced 5.85 fresh openings on average.

**RZDT2:** Upside nominated the all-zero design on 334/339 targeted late states. Probability weighting nominated it zero times. On s104, 24 of 28 Cont1 wins occurred without that design reaching eligibility under either completion.

The opportunity cost is substantial for long commitments. Part 2 remains pending Neon predeclaration.

### Deliverables

[Diagnostic script](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/workflow/03_diagnosis/batch_026_scap_hetkg_r3_2_equal_budget_continuation/exp_cont/run_part1_diagnostic.py>) · [Full JSON telemetry](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/workflow/03_diagnosis/batch_026_scap_hetkg_r3_2_equal_budget_continuation/exp_cont/part1_fixed_history_results.json>) · [Markdown report](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/workflow/03_diagnosis/batch_026_scap_hetkg_r3_2_equal_budget_continuation/exp_cont/part1_fixed_history_report.md>)

`E:\从Dell移动到X1\科研同行\谭真\OR投稿\workflow\03_diagnosis\batch_026_scap_hetkg_r3_2_equal_budget_continuation\exp_cont\`