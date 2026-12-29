**Part 2 passed 1/2 cells. The mandatory stop was enforced.** All 10 trajectories completed successfully. No Part 3 runs or Slurm jobs were launched.

### Part 2 results

| Cell | ContQ | c64 | upside64 | Secondary criterion | Verdict |
|---|---:|---:|---:|---|---|
| ED-Staff-24 · U | 0.191022 | 0.172490 | 0.142874 | Positive HV 5/5 | PASS |
| Het-RZDT2 · HVr | 0.958538 | 0.853315 | 0.973784 | Dual 5/5 | **FAIL** |

The unrounded Het-RZDT2 mean was **0.9585384312230064**, falling short of 0.960 by 0.001461568777.

### Per-seed highlights

| Seed | ED U | ED flips/checked | RZDT2 HVr | RZDT2 flips/checked |
|---|---:|---:|---:|---:|
| 100 | 0.256404 | 10/171 | 0.939988 | 16/154 |
| 101 | 0.130840 | 4/164 | 0.944936 | 9/142 |
| 102 | 0.230168 | 13/172 | 0.938469 | 16/144 |
| 103 | 0.184336 | 5/191 | 0.978167 | 9/124 |
| 104 | 0.153361 | 5/159 | 0.991132 | 21/125 |

- **ED s102** recovered from upside64’s empty report, with 136 unique sites and 115 repeat calls.
- **RZDT2 s100–102** achieved archive HVr of at least 0.976194. All 41 continuation flips targeted left-side pairs, yet the all-zero design remained below the 0.75 eligibility threshold. The resulting report coverage loss prevented passage.

The comparison uses Part 1’s local c64 histories and the archived Linux upside64 results. The report documents the Linux c64 discrepancy.

### Verification

| Check | Result |
|---|---|
| Core physical LOC | **1,100/1,100** |
| Budget conservation | PASS, 18/18 |
| Degeneracy | PASS, Δ = 0.0 |
| Empty-paid guard and RNG isolation | PASS |
| Fixed-action NoCross | PASS, 7/7 |
| Resume without additional runs | PASS |
| Core Git diff | Empty |

### Deliverables

[Resumable script](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/workflow/03_diagnosis/batch_026_scap_hetkg_r3_2_equal_budget_continuation/exp_cont/run_part2_contq.py>) · [Full scored JSON](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/workflow/03_diagnosis/batch_026_scap_hetkg_r3_2_equal_budget_continuation/exp_cont/part2_contq_results.json>) · [Forensic Markdown report](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/workflow/03_diagnosis/batch_026_scap_hetkg_r3_2_equal_budget_continuation/exp_cont/part2_contq_report.md>)

`E:\从Dell移动到X1\科研同行\谭真\OR投稿\workflow\03_diagnosis\batch_026_scap_hetkg_r3_2_equal_budget_continuation\exp_cont\`

**Final verdict:** `ContQ_HalfHorizon` failed the predeclared stop-screen. The remaining 45 trajectories were withheld.