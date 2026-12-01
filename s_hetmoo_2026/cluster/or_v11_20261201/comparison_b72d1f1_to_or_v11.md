# `fb3ac0f / b72d1f1 (OR-v10) → OR-v11` 机器生成零仿真修改对照与不变性核验表（2026-12-01）

## 1. 零仿真与算法逻辑不变性验证
- **新增仿真运行数**：`0`（7,160 条规范记录 / 7,000 个去重源运行与 `b72d1f1` 比特级一致，`protected_and_merged_diff_count = 0`）。
- **核心求解器 AST 抽象语法树等价性证明**（`b72d1f1` vs `OR-v11`）：
  - `s_hetmoo_2026/s_hetmoo/optimizer.py`：`ast_identical = True`（仅注释变动 `+3 / -3` 行，0 行可执行逻辑改动）。
  - `s_hetmoo_2026/s_hetmoo/surrogate.py`：`ast_identical = True`（仅注释变动 `+6 / -6` 行，0 行可执行逻辑改动）。

## 2. 20 种子主结果 vs 剔除 5 个先导种子的 15 种子敏感性对照（$N=800$，零新增仿真）
| Problem | Endpoint | HV (20) | HV (15) | CVR (15,%) | $\Delta_{\mathrm{Hom}}$ (15) | $p_{\mathrm{Holm}}$ (15) | Ext. W/L/NS (15) | No feas. (15) |
|---|---|---:|---:|---:|---:|---:|---|---:|
| `ED-Staff-24` | strict OOS HV | 0.6005 | 0.5859 | 18.25 | +0.0448 | 1.0000 | 4/0/2 | 0/15 |
| `HD-Nonlin-20` | feasible HV (%) | 96.6951 | 96.5248 | 0.74 | +4.5432 | 0.0005 | 1/0/5 | 0/15 |
| `HD-Skewed-20` | feasible HV (%) | 92.8774 | 92.8179 | 0.00 | +6.8727 | 0.0342 | 0/0/6 | 0/15 |
| `HD-Sparse-20` | feasible HV (%) | 94.1593 | 94.1869 | 0.00 | +7.0882 | 0.0010 | 0/0/6 | 0/15 |
| `HD-Sparse-50` | feasible HV (%) | 93.3556 | 92.6965 | 0.00 | +6.2848 | 0.0005 | 1/0/5 | 0/15 |
| `HD-Spectral-30` | feasible HV (%) | 96.3386 | 96.2977 | 0.06 | +3.9734 | 0.0017 | 6/0/0 | 0/15 |
| `HD-Spectral-30-Permuted` | feasible HV (%) | 89.1100 | 88.8696 | 0.57 | +2.0090 | 0.0134 | 3/3/0 | 0/15 |
| `Het-RZDT1` | feasible HV (%) | 95.2643 | 95.2443 | 2.51 | +6.7534 | 0.0010 | 2/0/4 | 0/15 |
| `Het-RZDT2` | feasible HV (%) | 87.3211 | 86.6898 | 0.00 | +1.3709 | 1.0000 | 1/0/5 | 0/15 |
| `Het-RZDT5-Smooth` | feasible HV (%) | 99.6113 | 99.5667 | 0.00 | +0.9562 | 0.0226 | 0/0/6 | 0/15 |
| `Homo-Null-20` | feasible HV (%) | 92.8520 | 92.4013 | 2.41 | -0.7911 | 0.2838 | 0/5/1 | 0/15 |
| `Microgrid-BESS-24` | strict OOS HV | 0.0084 | 0.0074 | 66.41 | -0.0011 | 1.0000 | 0/0/6 | 9/15 |

## 3. 部署成本 vs 轨迹诊断 OOS 成本对账（7,000 去重运行）
- 优化 + 单次终态 OOS 部署成本：**`13,120,000`** 次仿真调用
- 工程轨迹检查点额外诊断 OOS 调用：**`5,858,000`** 次（含终态快照重复评估 **`842,000`** 次）
- 研究实际总调用：**`18,978,000`** 次

| Problem | $N$ | Runs | Terminal OOS/run | Trace OOS/run | Duplicate final/run | Total research/run |
|---|---:|---:|---:|---:|---:|---:|
| `ED-Staff-24` | 300 | 20 | 5600 | 31650 | 5600 | 37550 |
| `ED-Staff-24` | 500 | 20 | 9200 | 62100 | 9200 | 71800 |
| `ED-Staff-24` | 800 | 20 | 10400 | 78700 | 10400 | 89900 |
| `Microgrid-BESS-24` | 300 | 20 | 5500 | 25650 | 5500 | 31450 |
| `Microgrid-BESS-24` | 500 | 20 | 2650 | 34550 | 2650 | 37700 |
| `Microgrid-BESS-24` | 800 | 20 | 8750 | 60250 | 8750 | 69800 |

## 4. 轨迹非完整子样本与有限 GD/IGD 覆盖对照（$N=800$）
| Problem | Evals $t$ | Stage | `n_seeds` | `gd_valid` | `igd_valid` | `OR-v11` 处理方式 |
|---|---:|---|---:|---:|---:|---|
| `HD-Nonlin-20` | 760 | stage3 | 17 | 17 | 17 | 断线空心点 + 表格列示 $n$ |
| `HD-Skewed-20` | 760 | stage3 | 17 | 17 | 17 | 断线空心点 + 表格列示 $n$ |
| `HD-Sparse-20` | 760 | stage3 | 18 | 18 | 18 | 断线空心点 + 表格列示 $n$ |
| `HD-Sparse-50` | 760 | stage3 | 14 | 14 | 14 | 断线空心点 + 表格列示 $n$ |
| `Het-RZDT2` | 110 | stage1 | 20 | 19 | 19 | 上标 `[19]` + 有效样本 SE |
| `Het-RZDT5-Smooth` | 760 | stage3 | 17 | 17 | 17 | 断线空心点 + 表格列示 $n$ |
| `Microgrid-BESS-24` | 760 | stage3 | 17 | 0 | 0 | 断线空心点 + 表格列示 $n$ |

## 5. 参考文献对照（`or_v10` → `or_v11`）
- 主文：`71 → 71`（新增 `['Anonymous2023Working']`，移除 `['Lei2018']`，补齐已核实 DOI `59` 篇，保留正式无 DOI 会议/书籍/匿名条目 `12` 篇）。
- 补充材料：`15 → 16`（新增 `['Anonymous2023Working']`，移除 `[]`）。

## 6. 核心文本文件逐文件行变动与 SHA-256 指纹
| 文件 | `or_v10` 行数 | `or_v11` 行数 | 增/删行 | `or_v10` SHA-256 | `or_v11` SHA-256 |
|---|---:|---:|---|---|---|
| `S_HetMOO_Operations_Research_Manuscript.tex` | 216 | 214 | `+54 / -56` | `4445fc06da915743` | `f45d3e618c40731f` |
| `main_sec1_to_4.tex` | 357 | 354 | `+104 / -107` | `7421e34afef6ef92` | `a2d60f2c9898a139` |
| `S_HetMOO_Electronic_Companion.tex` | 56 | 57 | `+2 / -1` | `f088f242bc4806e3` | `0b49899a868a0721` |
| `ec_appendix_a_algorithms.tex` | 241 | 275 | `+94 / -60` | `93517095925f714b` | `97fab7abe2d34d53` |
| `ec_appendix_b_proofs.tex` | 158 | 211 | `+77 / -24` | `53e4d9efecb55eaf` | `13ea1a2e6994bf23` |
| `ec_appendix_c_specs.tex` | 78 | 80 | `+9 / -7` | `fc45e3b9519d8c8b` | `3d4b52e62ef95641` |
| `ec_appendix_c_tables.tex` | 44 | 64 | `+38 / -18` | `86844e2689a7faad` | `40c1aa289b156a5c` |
| `bibliography_or_v10.tex` | 218 | 218 | `+62 / -62` | `009c3e1f07b7dd89` | `e6dfa5af24a86ee3` |
| `bibliography_ec_or_v10.tex` | 50 | 53 | `+13 / -10` | `efb945ebd49b68d8` | `691bf727a632c257` |
| `S_HetMOO_Proofs.lean` | 311 | 311 | `+6 / -5` | `544460a802d5afda` | `9133ebeaa1d32392` |
| `verify_symbolic_proofs.py` | 274 | 274 | `+10 / -10` | `1ac0aeffa5dfe8c2` | `1e15f301b103df0c` |
| `generate_sfa_audit.py` | 260 | 260 | `+5 / -5` | `e719b91e617ceab9` | `524cb473bdbed845` |
| `tables/ec_trace.tex` | 201 | 206 | `+189 / -184` | `ef63f4d06b23bc73` | `0f812997a685e3c7` |
| `tables/ec_costs.tex` | 77 | 77 | `+3 / -3` | `0407c26a50c6d297` | `2469aeac78a51d9f` |
| `tables/lit_position.tex` | 23 | 23 | `+3 / -3` | `37cbc39c16a76bf6` | `9586b11415961725` |
| `tables/main_engineering.tex` | 23 | 23 | `+1 / -1` | `842c4a38e71045d1` | `2e45a009c0f397f6` |

## 7. `OR-v11` 核心交付物 SHA-256 账本
| 交付文件 | Bytes | SHA-256（前 16 位） |
|---|---:|---|
| `paper/or_v11_20261201/S_HetMOO_Operations_Research_Manuscript.pdf` | 1,194,308 | `facd7b12a31a03fe` |
| `paper/or_v11_20261201/S_HetMOO_Electronic_Companion.pdf` | 674,990 | `3ab680ffaa1e8145` |
| `paper/or_v11_20261201/S_HetMOO_Proofs.lean` | 15,726 | `9133ebeaa1d32392` |
| `paper/or_v11_20261201/SYMBOLIC_PROOF_AUDIT.json` | 4,163 | `5c98fdc6b16a2e2f` |
| `paper/or_v11_20261201/verify_or_v11_manuscript.py` | 16,168 | `eef801fd6ebfd78c` |
| `paper/or_v11_20261201/figures/fig3_iterative_trajectories.pdf` | 78,482 | `8ea1e3b4c7cd59bc` |
| `paper/or_v11_20261201/figures/fig3_iterative_trajectories.png` | 516,403 | `6d0d024eb6c5a5fa` |
| `paper/or_v11_20261201/figures/FIGURE_INPUT_AND_COVERAGE.json` | 9,180 | `6b6a5f5ab65f35ec` |
| `paper/or_v11_20261201/tables/ec_trace.tex` | 14,889 | `0f812997a685e3c7` |
| `paper/or_v11_20261201/tables/ec_costs.tex` | 7,581 | `2469aeac78a51d9f` |
| `paper/or_v11_20261201/tables/ec_trace_validation_cost.tex` | 1,345 | `2c86bf5eff0a8458` |
| `paper/or_v11_20261201/tables/ec_sensitivity_pilot_exclusion.tex` | 2,088 | `0f16b4d056e26ec3` |
| `paper/or_v11_20261201/Cover_Letter_OR_Draft.md` | 4,298 | `402c1e8f8996b47f` |
| `paper/or_v11_20261201/REBUILD.md` | 3,669 | `895dbb945ad2d8c0` |
