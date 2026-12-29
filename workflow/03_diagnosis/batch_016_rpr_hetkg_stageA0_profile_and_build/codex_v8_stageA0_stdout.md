Implemented all seven files in the isolated `s_hetmoo_v8` package and completed local Stage A0 verification.

**[Detailed quantitative build report](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/codex_v8_stageA0_build_report.md>)**

### Verification results

| Check | Result |
|---|---:|
| `pytest -W error` | **36 passed, zero warnings** |
| Exhaustive archives | 2,187 |
| Enumerated paths | 75,087 |
| Deletion queries | 13,122 |
| False prunes across 50 menus | 0 |
| Parent replay equivalence | 3/3 |
| Five-arm smoke tests | 15/15 |
| Protected directories modified | 0 |

### Local quick profile — Microgrid, B=300, seed 100

| Metric | Result |
|---|---:|
| DP speedup at 600 eligible sites | 2.175× |
| Cache repeat / append speedup | 1.926× / 2.840× |
| Acquisition pruning rate | 36.10% |
| Relative same-state regret | 3.92% |
| Regret lower confidence bound | 2.06% |
| SHetKG wall time | 27.33 s |
| Cached parent wall time | 33.02 s |
| A11 wall time | 151.38 s |

**Stage A1 remains closed.** The quick regret diagnostic stayed below the 10% veto. Runtime remains the primary obstacle, with prediction and acquisition consuming 86.56% of A11 time. Formal B=800 A11 Slurm profiling and high-resolution operational verification remain outstanding.

All task-created files are within the whitelist. The pre-existing `workflow/ROADMAP.md` diff was preserved exactly. No remote jobs or blind-seed experiments were launched.

