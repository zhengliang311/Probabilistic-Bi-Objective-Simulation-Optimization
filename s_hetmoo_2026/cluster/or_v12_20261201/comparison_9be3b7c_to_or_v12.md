# `9be3b7c (OR-v11) → OR-v12` 机器生成零仿真修改对照、零未发表泄露核查与 SHA-256 账本（2026-12-01）

## 1. 零仿真、零逻辑改动与零未发表前身泄露验证
- **新增仿真运行数**：`0`（受保护路径与 `results_or_v10_20261130/merged/` 相对 `9be3b7c` 改动数 = `0`）。
- **未发表前身残留扫描**（`paper/or_v12_20261201/` 全目录 `.tex/.md/.json/.lean`）：`0` 处命中（严格 `0` 处 `Anonymous2023Working` / `POSLS-KG` / `VEPM` / `RZDT` / `Tan-GPR-KG-Fixed` / `unpublished precursor`）。
- **核心求解器 AST 抽象语法树等价性**：
  - `s_hetmoo_2026/s_hetmoo/optimizer.py`：相对 `9be3b7c` `ast_identical = True`（`+0 / -0` 行）；相对 `b72d1f1` `ast_identical = True`（仅注释 `+3 / -3` 行）。
  - `s_hetmoo_2026/s_hetmoo/surrogate.py`：相对 `9be3b7c` `ast_identical = True`（`+0 / -0` 行）；相对 `b72d1f1` `ast_identical = True`（仅注释 `+6 / -6` 行）。

## 2. 外部比较器收口对账（6 外部 → 5 项已发表外部基线，精确双精度 Holm 重算）
| 口径项 | `OR-v11`（含 1 项未发表前身） | `OR-v12`（100% 已发表外部基线） | 差值 / 说明 |
|---|---:|---:|---|
| 去重源运行数 | 7,000 | 6,280 | 剔除 720 次未发表比较器运行（600 合成 + 120 工程） |
| 含共享消融别名表行数 | 7,160 | 6,440 | 保留全部 160 条共享消融行 |
| 优化 + 单次终态 OOS 部署调用 | 13,120,000 | 11,447,000 | 剔除未发表比较器 1,673,000 次部署调用 |
| 工程轨迹诊断额外 OOS 调用 | 5,858,000 | 5,858,000 | 仅属 `S-HetMOO` 轨迹检查点（含 842,000 终态重复），不变 |
| **本报告源运行及其轨迹诊断总调用** | **18,978,000** | **17,305,000** | 精确守恒，零新增仿真 |
| 主文参考文献数（精确双射） | 71 | 70 | 移除 `Anonymous2023Working`；59 条附核实 DOI + 11 条已发表会议/图书 |
| EC 参考文献数（精确双射） | 16 | 13 | 移除 `Anonymous2023Working, Negoescu2011, Zheng2022` |

### Holm 检验家族缩小后全部显著性边界变化（100% 诚实披露）
| 样本组 | 问题 | 预算 $N$ | 比较器 | 6-外部 $p_{\mathrm{Holm}}$ | 5-外部 $p_{\mathrm{Holm}}$ | 变化与正文披露 |
|---|---|---:|---|---:|---:|---|
| `original20` | `Het-ZDT5-Smooth` | 800 | `BoTorch-qLogNEHVI` | 0.0598 | 0.0498 | NS -> Loss (disclosed in Main §5.1.1 & Table 2) |
| `original20` | `Microgrid-BESS-24` | 500 | `Unrep-HetMOO` | 0.0561 | 0.0491 | NS -> Loss (disclosed in Main §5.2.2 & Table 4) |
| `exclude_pilot5` | `Het-ZDT1` | 800 | `hetGP-cParEGO` | 0.0566 | 0.0472 | NS -> Win (reflected in EC Table C.21: 3/0/2) |

## 3. 15 种子剔除先导敏感性（$N=800$，5 项已发表外部基线精确重算）
| Problem | HV (20) | HV (15) | CVR (15,%) | $\Delta_{\mathrm{Hom}}$ (15) | $p_{\mathrm{Holm}}$ (15) | Ext. W/L/NS (15) | No feas. (15) |
|---|---:|---:|---:|---:|---:|---|---:|
| `ED-Staff-24` | 0.6005 | 0.5859 | 18.25 | +0.0448 | 1.0000 | 3/0/2 | 0/15 |
| `HD-Nonlin-20` | 96.6951 | 96.5248 | 0.74 | +4.5432 | 0.0004 | 1/0/4 | 0/15 |
| `HD-Skewed-20` | 92.8774 | 92.8179 | 0.00 | +6.8727 | 0.0299 | 0/0/5 | 0/15 |
| `HD-Sparse-20` | 94.1593 | 94.1869 | 0.00 | +7.0882 | 0.0009 | 0/0/5 | 0/15 |
| `HD-Sparse-50` | 93.3556 | 92.6965 | 0.00 | +6.2848 | 0.0004 | 0/0/5 | 0/15 |
| `HD-Spectral-30` | 96.3386 | 96.2977 | 0.06 | +3.9734 | 0.0017 | 5/0/0 | 0/15 |
| `HD-Spectral-30-Permuted` | 89.1100 | 88.8696 | 0.57 | +2.0090 | 0.0134 | 2/3/0 | 0/15 |
| `Het-ZDT1` | 95.2643 | 95.2443 | 2.51 | +6.7534 | 0.0009 | 3/0/2 | 0/15 |
| `Het-ZDT2` | 87.3211 | 86.6898 | 0.00 | +1.3709 | 1.0000 | 1/0/4 | 0/15 |
| `Het-ZDT5-Smooth` | 99.6113 | 99.5667 | 0.00 | +0.9562 | 0.0198 | 0/0/5 | 0/15 |
| `Homo-Null-20` | 92.8520 | 92.4013 | 2.41 | -0.7911 | 0.2838 | 0/4/1 | 0/15 |
| `Microgrid-BESS-24` | 0.0084 | 0.0074 | 66.41 | -0.0011 | 1.0000 | 0/0/5 | 9/15 |

## 4. 核心源码逐文件行变动（`OR-v11 → OR-v12`）
| 文件（相对 `paper/or_v12_20261201/`） | v11 行数 | v12 行数 | +行 | -行 | v12 SHA-256（前 16 位） |
|---|---:|---:|---:|---:|---|
| `S_HetMOO_Operations_Research_Manuscript.tex` | 214 | 214 | +30 | -30 | `11871075bfe14489` |
| `main_sec1_to_4.tex` | 354 | 354 | +22 | -22 | `219019b285fd2b31` |
| `S_HetMOO_Electronic_Companion.tex` | 57 | 57 | +2 | -2 | `679a72d9e68e3c14` |
| `ec_appendix_a_algorithms.tex` | 275 | 295 | +22 | -2 | `11daade125e4c044` |
| `ec_appendix_b_proofs.tex` | 211 | 211 | +3 | -3 | `4d7f998f83ce3d75` |
| `ec_appendix_c_specs.tex` | 80 | 79 | +5 | -6 | `d53e69b503488567` |
| `ec_appendix_c_tables.tex` | 64 | 64 | +5 | -5 | `9ecfa4fd0729cc0d` |
| `bibliography_or_v10.tex` | 218 | 215 | +0 | -3 | `bc8825758345f5ec` |
| `bibliography_ec_or_v10.tex` | 53 | 44 | +0 | -9 | `cfe6469d991a2ba9` |
| `S_HetMOO_Proofs.lean` | 311 | 311 | +0 | -0 | `9133ebeaa1d32392` |
| `verify_symbolic_proofs.py` | 274 | 274 | +1 | -1 | `aa0fdc0ccecab6ab` |
| `generate_sfa_audit.py` | 260 | 259 | +9 | -10 | `e121db5cf3ee5159` |
| `Cover_Letter_OR_Draft.md` | 33 | 23 | +11 | -21 | `36d80474d2950e7e` |
| `REBUILD.md` | 40 | 41 | +33 | -32 | `29115cfefdab41fc` |
| `tables/lit_position.tex` | 23 | 23 | +2 | -2 | `a18fe952a971751d` |
| `tables/main_synthetic.tex` | 24 | 24 | +16 | -16 | `ece1e9b83acc2d33` |
| `tables/main_engineering.tex` | 23 | 22 | +2 | -3 | `35b6fb23a8b3c2ff` |
| `tables/ec_costs.tex` | 77 | 71 | +0 | -6 | `7deabfd39aa2613a` |
| `tables/ec_trace.tex` | 206 | 206 | +1 | -1 | `4741cd7e082bcfbc` |
| `tables/ec_sensitivity_pilot_exclusion.tex` | 29 | 29 | +13 | -13 | `101244a834a4ac90` |

## 5. `OR-v12` 核心交付物 SHA-256 指纹账本
| 交付文件 | Bytes | SHA-256（前 16 位） |
|---|---:|---|
| `paper/or_v12_20261201/S_HetMOO_Operations_Research_Manuscript.pdf` | 1,179,071 | `1caad1b96ab1af6f` |
| `paper/or_v12_20261201/S_HetMOO_Electronic_Companion.pdf` | 668,662 | `76cd73ffedaca898` |
| `paper/or_v12_20261201/S_HetMOO_Proofs.lean` | 15,726 | `9133ebeaa1d32392` |
| `paper/or_v12_20261201/SYMBOLIC_PROOF_AUDIT.json` | 4,163 | `5c98fdc6b16a2e2f` |
| `paper/or_v12_20261201/verify_or_v12_manuscript.py` | 16,369 | `c92412df988c2caa` |
| `paper/or_v12_20261201/NOTATION_AND_EQUATION_CATALOG.md` | 28,915 | `bc5820952abff20d` |
| `paper/or_v12_20261201/SCOPED_SYMBOL_REGISTER.md` | 40,301 | `90516e62402cc88b` |
| `paper/or_v12_20261201/figures/fig1_scaling_synthetic.pdf` | 55,147 | `439b44957fe82825` |
| `paper/or_v12_20261201/figures/fig2_mechanism_diagnostics.pdf` | 45,586 | `c03fff406f6bdfe9` |
| `paper/or_v12_20261201/figures/fig3_iterative_trajectories.pdf` | 78,482 | `8ea1e3b4c7cd59bc` |
| `paper/or_v12_20261201/figures/fig4_ablation_sensitivity.pdf` | 49,028 | `6d1dc48b0eb38130` |
| `paper/or_v12_20261201/figures/fig5_ed24_operational.pdf` | 66,312 | `27ef860367d59e95` |
| `paper/or_v12_20261201/figures/fig6_microgrid24_operational.pdf` | 55,363 | `4554f3ea26a62269` |
| `paper/or_v12_20261201/figures/FIGURE_INPUT_AND_COVERAGE.json` | 8,579 | `975cc307b54b162d` |
| `paper/or_v12_20261201/tables/lit_position.tex` | 2,531 | `a18fe952a971751d` |
| `paper/or_v12_20261201/tables/main_synthetic.tex` | 2,961 | `ece1e9b83acc2d33` |
| `paper/or_v12_20261201/tables/main_engineering.tex` | 2,545 | `35b6fb23a8b3c2ff` |
| `paper/or_v12_20261201/tables/ec_synthetic.tex` | 28,275 | `5cea38905e7d06c5` |
| `paper/or_v12_20261201/tables/ec_pairwise.tex` | 11,652 | `234c1f334b2f547f` |
| `paper/or_v12_20261201/tables/ec_engineering.tex` | 7,101 | `26440f3bc69dc9b2` |
| `paper/or_v12_20261201/tables/ec_costs.tex` | 6,921 | `7deabfd39aa2613a` |
| `paper/or_v12_20261201/tables/ec_trace.tex` | 15,095 | `4741cd7e082bcfbc` |
| `paper/or_v12_20261201/tables/ec_sensitivity_pilot_exclusion.tex` | 2,246 | `101244a834a4ac90` |
| `paper/or_v12_20261201/Cover_Letter_OR_Draft.md` | 2,291 | `36d80474d2950e7e` |
| `paper/or_v12_20261201/REBUILD.md` | 4,184 | `29115cfefdab41fc` |
