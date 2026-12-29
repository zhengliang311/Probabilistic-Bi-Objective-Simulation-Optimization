**Protocol B completed. Protocol A stopped at A1a as registered. Neither candidate qualifies for release.** Both runners exited with code 0.

## Protocol B — ContQ descriptive profile

All 45 incremental runs completed. The ten existing Windows ED and RZDT2 records were joined read-only.

| Cell | ContQ U | ContQ HV/HVr | Arch | ContQ | Windows c64 |
|---|---:|---:|---:|---|---|
| Microgrid | 0.008823 | 0.013191 | — | PASS | PASS |
| RZDT2 | 0.517206 | 0.958538 | 0.986785 | FAIL | FAIL |
| Nonlin | 0.589579 | 0.964093 | 0.975909 | FAIL | PASS |
| Spectral | 0.517528 | 0.954805 | 0.965842 | PASS | PASS |
| Null | 0.510301 | 0.951435 | 0.977927 | PASS | PASS |
| ED | 0.191022 | 0.464848 | — | PASS | PASS |
| **Total** | | | | **4/6** | **5/6** |

### Exact matched contrasts

| Contrast | Cell | Mean | Minimum LOSO |
|---|---|---:|---:|
| D_X | Microgrid | 0.005744580338014164 | 0.0014395622716509731 |
| D_X | Nonlin | 0.005096520335500632 | −0.002601603427446697 |
| D_X | Spectral | 0.022720713153891126 | 0.009778140496902343 |
| **D_X** | **Pooled** | **0.011187271275801974** | **0.009275418778915696** |
| D_P | Nonlin | −0.0010280725162761684 | −0.0012850906453452104 |
| D_P | Spectral | 0.0008091960175919954 | −0.000004567543487210557 |
| **D_P** | **Pooled** | **−0.00010943824934208645** | **−0.0006448290944162105** |

Variance sharing retained a positive pooled effect across all five seed-deletion folds. Adaptive partitioning failed both positivity requirements.

- **NoCross:** zero drift across 2,544 pair checks.
- **NoSplit:** 10/10 controls retained four slopes per channel. All 4/4 zero-split histories matched exactly.
- **Splits:** five HD constraint splits and zero Null splits.
- **Round 26 remains permanently ≤5/6 and non-releasing.**

The report contains every seed vector, LOSO fold, utility decomposition and coverage-loss decomposition. Spectral uses its local benchmark reference for coverage loss while preserving the historical divisor for Gate A comparisons.

## Protocol A — Untuned falsification

| Stage | Result | Requirement | Verdict |
|---|---|---|---|
| A1a ED mean U | 0.0261646754089926 | ≥0.17 | FAIL |
| A1a positive HV | 4/5 | 5/5 | FAIL |
| Official ED cell | 0.0261646754089926 | ≥0.15 and 5/5 | FAIL |
| A1b RZDT2 | 0 scored runs | A1a pass | Withheld |
| A2 controls | 0 runs | A1b pass | Withheld |

**Seed 104 was particularly adverse.** Its utility was −0.487318190162791, with zero feasible HV and CVR 1.0.

Path A selected full depth in 545/716 nominations and produced 523/4,240 duplicate allocation prices. Its D_X and D_P remain unmeasured.

### Verified invariants

- Both candidates matched their exact registered SHA-256 manifests and 1,100 LOC.
- Path A fixed-action NoCross passed 7/7 checks.
- Smoke budget conservation passed 39/39 completions. Maximum anchor error was `2.7755575615628914e-17`, minimum centered score was `−5.551115123125783e-17`, and RNG isolation passed.
- All 50 new scored histories conserved their budgets.
- Zero Slurm jobs, zero confirmation seeds and zero solver edits. The original Round 26 JSON remains byte-identical to commit `86791f4`.

## Deliverables

**Directory**

`E:\从Dell移动到X1\科研同行\谭真\OR投稿\workflow\03_diagnosis\batch_027_scap_hetkg_r3_2_pathb_profile_and_patha_unified\`

| Protocol | Report | Results | Runner |
|---|---|---|---|
| B | [Markdown](./workflow/03_diagnosis/batch_027_scap_hetkg_r3_2_pathb_profile_and_patha_unified/exp_pathb_contq_profile/pathb_contq_profile_report.md) | [JSON](./workflow/03_diagnosis/batch_027_scap_hetkg_r3_2_pathb_profile_and_patha_unified/exp_pathb_contq_profile/pathb_contq_profile_results.json) | [Python](./workflow/03_diagnosis/batch_027_scap_hetkg_r3_2_pathb_profile_and_patha_unified/exp_pathb_contq_profile/run_pathb_profile.py) |
| A | [Markdown](./workflow/03_diagnosis/batch_027_scap_hetkg_r3_2_pathb_profile_and_patha_unified/exp_patha_unified/patha_unified_report.md) | [JSON](./workflow/03_diagnosis/batch_027_scap_hetkg_r3_2_pathb_profile_and_patha_unified/exp_patha_unified/patha_unified_results.json) | [Python](./workflow/03_diagnosis/batch_027_scap_hetkg_r3_2_pathb_profile_and_patha_unified/exp_patha_unified/run_patha_falsification.py) |