# `30f27f0 (OR-v12) → OR-v13` 机器生成零仿真修改对照、全量 Holm 审计与 SHA-256 账本（2026-12-25）

## 1. 零仿真、AST 不变性与零未发表泄露核验
- **新增仿真运行数**：`0`（受保护路径及 `results_or_v10_20261130/merged/` 相对 `30f27f0` 改动数 = `0`）。
- **未发表前身残留扫描**（`paper/or_v13_20261225/` 全目录 `.tex/.md/.json/.lean`）：`0` 处命中。
- **全量 Holm 审计（零硬编码）**：输入 `588` 项、保留 `516` 项（`72` 组），原家族复算最大误差 `0.0e+00`，全部跨 0.05 阈值状态变化 = **`11` 项**（与 GPU2 `t43832` 逐位比对最大误差 `0.0e+00`）。
- **核心求解器 AST 抽象语法树等价性**：
  - `s_hetmoo_2026/s_hetmoo/optimizer.py`：相对 `30f27f0` `ast_identical = True`（`+0 / -0` 行）；相对 `b72d1f1` `ast_identical = True`（仅注释 `+3 / -3` 行）。
  - `s_hetmoo_2026/s_hetmoo/surrogate.py`：相对 `30f27f0` `ast_identical = True`（`+0 / -0` 行）；相对 `b72d1f1` `ast_identical = True`（仅注释 `+6 / -6` 行）。

## 2. 机器生成的全部 11 项 Holm 显著性状态变化（零硬编码，20 种子 5 项 + 15 种子 6 项）
| 样本组 | 问题 | $N$ | 比较器 | HV 差值 | 旧 $p_{\mathrm{Holm}}$ | 新 $p_{\mathrm{Holm}}$ | 状态变化 |
|---|---|---:|---|---:|---:|---:|---|
| `exclude_pilot5` | `HD-Skewed-20` | 500 | `hetGP-cParEGO` | -2.5508 pp | 0.050171 | 0.041809 | `NS → Loss` |
| `exclude_pilot5` | `HD-Sparse-50` | 300 | `MORBO-c` | -3.0920 pp | 0.051270 | 0.041016 | `NS → Loss` |
| `exclude_pilot5` | `HD-Sparse-50` | 300 | `Hom-S-MOO` | +4.2041 pp | 0.051270 | 0.041016 | `NS → Win` |
| `exclude_pilot5` | `Het-ZDT1` | 800 | `MORBO-c` | +5.0475 pp | 0.051270 | 0.041016 | `NS → Win` |
| `exclude_pilot5` | `Het-ZDT1` | 800 | `Unrep-HetMOO` | -2.2357 pp | 0.051270 | 0.041016 | `NS → Loss` |
| `exclude_pilot5` | `Het-ZDT5-Smooth` | 300 | `hetGP-cParEGO` | -0.5102 pp | 0.057224 | 0.042918 | `NS → Loss` |
| `original20` | `HD-Spectral-30-Permuted` | 500 | `MORBO-c` | +2.2026 pp | 0.051544 | 0.034363 | `NS → Win` |
| `original20` | `HD-Spectral-30-Permuted` | 500 | `Hom-S-MOO` | +1.1536 pp | 0.079979 | 0.039989 | `NS → Win` |
| `original20` | `Het-ZDT1` | 300 | `BoTorch-qLogNEHVI` | +6.5947 pp | 0.058159 | 0.049850 | `NS → Win` |
| `original20` | `Het-ZDT5-Smooth` | 800 | `BoTorch-qLogNEHVI` | -0.3887 pp | 0.058095 | 0.049795 | `NS → Loss` |
| `original20` | `Microgrid-BESS-24` | 500 | `Unrep-HetMOO` | -0.0095 | 0.055200 | 0.049067 | `NS → Loss` |

## 3. 参考文献与核心文件行变动（`OR-v12 → OR-v13`）
- **主文参考文献**：`70 → 73`（新增 `Herzel2021, MullerDay2019, Zitzler2000`；含 `62` 条官方核实 DOI）。
- **EC 参考文献**：`13 → 14`（新增 `Zitzler2000`）。

| 文件（相对 `paper/or_v13_20261225/`） | v12 行数 | v13 行数 | +行 | -行 | v13 SHA-256（前 16 位） |
|---|---:|---:|---:|---:|---|
| `S_HetMOO_Operations_Research_Manuscript.tex` | 214 | 210 | +33 | -37 | `8daac0f81a91131c` |
| `main_sec1_to_4.tex` | 354 | 390 | +57 | -21 | `0d62133bb00f7534` |
| `S_HetMOO_Electronic_Companion.tex` | 57 | 57 | +0 | -0 | `679a72d9e68e3c14` |
| `ec_appendix_a_algorithms.tex` | 295 | 316 | +29 | -8 | `d5779bdafa214cfc` |
| `ec_appendix_b_proofs.tex` | 211 | 211 | +0 | -0 | `4d7f998f83ce3d75` |
| `ec_appendix_c_specs.tex` | 79 | 118 | +39 | -0 | `6a37b47c5be73b7c` |
| `ec_appendix_c_tables.tex` | 64 | 64 | +8 | -8 | `269dff28afe36ee5` |
| `bibliography_or_v10.tex` | 215 | 224 | +9 | -0 | `c14b88fa7a860144` |
| `bibliography_ec_or_v10.tex` | 44 | 47 | +3 | -0 | `3d9d9475c5211ceb` |
| `S_HetMOO_Proofs.lean` | 311 | 311 | +0 | -0 | `9133ebeaa1d32392` |
| `verify_symbolic_proofs.py` | 274 | 274 | +0 | -0 | `aa0fdc0ccecab6ab` |
| `generate_sfa_audit.py` | 259 | 260 | +3 | -2 | `fc132df095fa98ca` |
| `Cover_Letter_OR_Draft.md` | 23 | 23 | +0 | -0 | `36d80474d2950e7e` |
| `REBUILD.md` | 41 | 40 | +16 | -17 | `9319f0b93cbee814` |
| `SCOPED_SYMBOL_REGISTER.md` | 404 | 414 | +10 | -0 | `eb11cf6c7c37a3e7` |
| `tables/ec_pairwise.tex` | 105 | 105 | +36 | -36 | `b4e17eaebbe3bdb0` |

## 4. `OR-v13` 核心交付物 SHA-256 指纹账本
| 交付文件 | Bytes | SHA-256（前 16 位） |
|---|---:|---|
| `paper/or_v13_20261225/S_HetMOO_Operations_Research_Manuscript.pdf` | 1,184,102 | `3ce07256b3231566` |
| `paper/or_v13_20261225/S_HetMOO_Electronic_Companion.pdf` | 680,641 | `110ee5c1489ca110` |
| `paper/or_v13_20261225/S_HetMOO_Proofs.lean` | 15,726 | `9133ebeaa1d32392` |
| `paper/or_v13_20261225/SYMBOLIC_PROOF_AUDIT.json` | 4,163 | `5c98fdc6b16a2e2f` |
| `paper/or_v13_20261225/verify_or_v13_manuscript.py` | 16,976 | `22c00f62a2e6554c` |
| `paper/or_v13_20261225/generate_sfa_audit.py` | 20,177 | `fc132df095fa98ca` |
| `paper/or_v13_20261225/NOTATION_AND_EQUATION_CATALOG.md` | 32,089 | `bbe0a4598fb60966` |
| `paper/or_v13_20261225/SCOPED_SYMBOL_REGISTER.md` | 41,057 | `eb11cf6c7c37a3e7` |
| `paper/or_v13_20261225/figures/fig1_scaling_synthetic.pdf` | 55,147 | `4cb5bb1b1fa0a25a` |
| `paper/or_v13_20261225/figures/fig2_mechanism_diagnostics.pdf` | 45,586 | `4ba1a70cd9e634ae` |
| `paper/or_v13_20261225/figures/fig3_iterative_trajectories.pdf` | 78,482 | `8ea1e3b4c7cd59bc` |
| `paper/or_v13_20261225/figures/fig4_ablation_sensitivity.pdf` | 49,028 | `6d1dc48b0eb38130` |
| `paper/or_v13_20261225/figures/fig5_ed24_operational.pdf` | 66,312 | `b5ebc98e53bcef01` |
| `paper/or_v13_20261225/figures/fig6_microgrid24_operational.pdf` | 55,363 | `b1e166a3631a6007` |
| `paper/or_v13_20261225/figures/FIGURE_INPUT_AND_COVERAGE.json` | 8,579 | `975cc307b54b162d` |
| `paper/or_v13_20261225/tables/ec_pairwise.tex` | 11,858 | `b4e17eaebbe3bdb0` |
| `paper/or_v13_20261225/Cover_Letter_OR_Draft.md` | 2,291 | `36d80474d2950e7e` |
| `paper/or_v13_20261225/REBUILD.md` | 5,165 | `9319f0b93cbee814` |
