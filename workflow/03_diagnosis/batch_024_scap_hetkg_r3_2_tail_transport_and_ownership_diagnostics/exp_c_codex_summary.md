**Experiment C completed. Gate A remains on HOLD.** All 150 development runs finished locally with exit code 0, using only seeds 100–104.

### Gate A scorecard

| Candidate | Stage 1 | Gate A | Full − NoCross | Minimum LOSO |
|---|---:|---:|---:|---:|
| Base | 0/3 | 1/6 | +0.02489664251876213 | +0.013064045175281853 |
| R3.1 Adaptive | 0/3 | 2/6 | +0.012983912988417765 | +0.004523132726634702 |
| CombinedAdaptive (+F2) | 1/3 | **4/6** | +0.01888646018905641 | +0.01089436901390009 |
| P1_O1 | 0/3 | Eliminated | — | — |
| P2_O1_exact | 0/3 | Eliminated | — | — |
| P3_O2 | 1/3 | 3/6 | +0.01942106923758354 | +0.015045837338783927 |
| **P4_O2_exact** | **1/3** | **3/6** | **+0.02773365790818153** | **+0.023134065488486677** |

P4 ranked first on the Stage 1 utility tiebreak.

### P4 results

| Cell | Decisive metrics | Verdict |
|---|---|---|
| Nonlin | Arch 0.9766664849328133 | FAIL |
| Spectral | Arch 0.9698558768249467, CVR 0.008455640744797367 | PASS |
| RZDT2 | HVr 0.914298463228038, dual 5/5 | FAIL |
| Microgrid | U 0.002852437355943139, CVR 0.2, positive 4/5 | PASS |
| Null | CVR 0.009090909090909084, zero splits | PASS |
| ED | U 0.016993753286181735, positive 3/5 | FAIL |

**The pruning hypothesis received mixed support.** Removing F2 improved P2's Nonlin archive HVr to `0.9798748092931856`, still below 0.980. It also increased both unique sites and KG flips. The best pruned candidate recovered Microgrid but lost RZDT2 and ED relative to CombinedAdaptive.

### Matched NoSplit diagnostic

| Cell | Full − NoSplit |
|---|---:|
| Nonlin | +0.021000573543347077 |
| Spectral | +0.0009000120406113421 |
| **Pooled** | **+0.01095029279197921** |
| Minimum pooled LOSO | +0.0018232183120136525 |

All three splitting histories improved. All seven non-splitting histories reproduced identical utility. The partition premium is positive on this development panel, concentrated primarily in Nonlin seed 101.

### Verification

- **NoCross invariance passed.** All 50 controls and 8,065 discretionary pairs had exactly zero off-site variance change. The separate fixed-action intervention also passed.
- **Projected core LOC: 1,097/1,100**, including the ownership function after collapsing redundant blank lines.
- **`git diff --stat s_hetmoo_2026/` is empty.**
- Only the three whitelisted files were created. Confirmation seeds remained untouched.

### Deliverables

[Technical report](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/workflow/03_diagnosis/batch_024_scap_hetkg_r3_2_tail_transport_and_ownership_diagnostics/exp_c_pruned_r32_screen/exp_c_report.md>) · [Full results JSON](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/workflow/03_diagnosis/batch_024_scap_hetkg_r3_2_tail_transport_and_ownership_diagnostics/exp_c_pruned_r32_screen/exp_c_results.json>) · [Reproduction harness](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/workflow/03_diagnosis/batch_024_scap_hetkg_r3_2_tail_transport_and_ownership_diagnostics/exp_c_pruned_r32_screen/run_exp_c.py>)

