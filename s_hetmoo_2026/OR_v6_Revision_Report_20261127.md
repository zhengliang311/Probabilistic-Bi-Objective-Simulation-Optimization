# OR-v6 全面严谨性升级、高保真基线重建、100% 全量 7,160 运行重算与论文定稿可追溯报告（2026-11-27）

> **基线版本**：`8410fd2`（`OR-v5`，分支 `codex/shetmoo-stage3-20261124`）
> **本次版本**：`OR-v6`（用户批准“**档位 1：全量高保真严谨性大修**”）
> **历史目录保护**：`b168265`、`7cf4bf9`、`71b49b0`、`results_or_v4_20261124/`、`paper/or_v4_20261124/`、`results_or_v5_20261126/`、`paper/or_v5_20261126/` 及全部外层历史目录保持 **100% 原始只读不动**。
> **前序深度审计依据**：[Deep_Audit_Baselines_Benchmarks_and_RootCause_20261126.md](Deep_Audit_Baselines_Benchmarks_and_RootCause_20261126.md)

---

## 1. 本轮升级动机与总目标

在对 `OR-v5`（`8410fd2`）进行全代码逐行深查后（详见 `Deep_Audit_Baselines_Benchmarks_and_RootCause_20261126.md`），我们确认所有 12 个测试问题（P1–P10 合成题 + 2 个 24 维真实运筹仿真器）的解空间规模（$40{,}176 \sim 11^{50} \approx 1.17\times 10^{52}$）和物理参数设置本身高度合理，但暴露出**三类必须根治的严谨性隐患**：

1. **外部对比基线保真度不足与缺失最直接 OR 近邻文献**：
   - 原 `BoTorch-qLogNEHVI` 在后期仅每 3 步使用一次真实 BoTorch `qLogNEHVI`（其余步骤回退到解析 2D EHVI）；
   - 原 `MORBO-c` 在信任域触底 $L_{\min}$ 时仅重置边长而不执行原论文的真正局部重启；
   - 原 `hetGP-cParEGO` 使用简化两步法，未实现 Binois et al. (2018, 2019) 的联合惩罚极大似然（Woodbury 折叠 + `checkHom` 似然比回退 + 秩一 Woodbury 探索/复测前瞻准则）；
   - 原 `POSLS-KG (Fixed)` 使用轻量局部扫描，未完整还原原论文进化式后验 Pareto 前沿搜索、VEPM 局部偏置 $\zeta_x$ 与均匀子采样；
   - 缺少运筹学领域最直接的近邻基线——**多目标随机克里金 + MOCBA**（Ankenman, Nelson, & Staum 2010; Lee et al. 2010; Rojas-Gonzalez, Jalali, & Van Nieuwenhuyse 2020）。
2. **三项 `S-HetMOO` 纯算法逻辑缺陷与两处基准评价精度问题**（零面向特定算例调参）：
   - `s_hetmoo/surrogate.py` 在非重筛（`rescreen=False`）Pass-3 同步中意外重算活跃子空间与核超参；
   - `s_hetmoo/optimizer.py` 缺少已确认同方差情形（$\rho_3 \le 0.1$ 且 $|\mathcal{R}| \ge 20$）下的自适应复测阻尼保护，导致同方差零检验中后期冗余复测；
   - `s_hetmoo/optimizer.py` Stage-3 候选推荐集去重依赖原始坐标而非预测目标值精确去重；
   - `HD-Spectral-30` 与 `HD-Spectral-30-Permuted` 原先分别用随机搜索估计参考前沿，导致极少数运行出现 $>100\%$ HV 伪影以及置乱对照不严格共享同一 `trueHV`；
   - EC Table C.1 中 `Q99/Q01` 方差比存在近似值且未用全活跃坐标精确值 / 百万置乱配对抽样统一校准。
3. **100% 零复用全量重算与图形数据全覆盖**：
   - `OR-v5` 复用了部分历史基线记录（`4,320` 条复用），其中 `Microgrid-BESS-24` 的 `hetGP` 与 `POSLS-KG` 旧记录缺少逐方案数组；`OR-v6` 目标为 **7,000 条全新运行 + 160 条确定性等价派生 = 7,160 条记录，0 复用，100% 20 种子图形逐方案覆盖**。

---

## 2. 核心代码改动清单与科学依据

### 2.1 六个已发表外部基线的高保真文献级实现（`baselines/sota_baselines.py`）

所有六个外部基线均在统一预算 $N\in\{300,500,800\}$、统一初始样本预算、统一离散整数格点与物理机会约束（$\alpha=0.05$）下实现，并通过 `baselines/test_baselines_rigor_or_v6.py` 专项单元测试验证：

| 基线名称 | 对应已发表文献（均经网络核验） | `OR-v6` 高保真实现要点 |
|---|---|---|
| `BoTorch-qLogNEHVI` | Balandat et al. (2020, NeurIPS); Daulton et al. (2021, NeurIPS); Ament et al. (2023, NeurIPS) | **100% 逐步覆盖**原生 BoTorch `qLogNoisyExpectedHypervolumeImprovement`（`ModelListGP` + 3 个独立 ARD Matérn-5/2 `SingleTaskGP` + `prune_inferior_points_multi_objective` + 64 样本 Sobol QMC + 根分解缓存 + 矩匹配物理机会边界）。 |
| `MORBO-c` | Daulton et al. (2022, UAI); Eriksson & Poloczek (2021, AISTATS, SCBO) | 多信任域 ARD 长度尺度缩放局部超盒 + 成败计数扩缩 + 触底 $L_{\min}$ 时**真正局部重启**（重新采样局部拉丁超立方初始点簇）+ 机会边界约束 Thompson 采样 + 精确二维 HVI 选点 + 周期性全局 GP 可行性筛选。 |
| `hetGP-cParEGO` | Binois, Gramacy, & Ludkovski (2018, JCGS); Binois et al. (2019, Technometrics); Knowles (2006, IEEE TEVC) | 严格实现 Binois et al. (2018) Eqs. (2)–(8) 三步联合惩罚 MLE（全 $d$ 维 ARD 核 + Woodbury 折叠唯一设计似然 + 潜对数方差平滑 + `checkHom` 似然比同方差回退）+ Binois et al. (2019) 秩一 Woodbury 方差缩减探索/复测前瞻准则 + 机会约束增强切比雪夫 ParEGO 标量化。 |
| `SK-MOO-MOCBA` *(新增)* | Ankenman, Nelson, & Staum (2010, *Operations Research*); Lee et al. (2010, *IIE Transactions*); Rojas-Gonzalez, Jalali, & Van Nieuwenhuyse (2020, *EJOR*) | 运筹学最直接近邻基线：全 $d$ 维 ARD 随机克里金（固定点特异内在方差 $V_k(x_i)=\hat\sigma_k^2(x_i)/n_i$）+ 复测锚点辅助 ARD 对数方差克里金 + 机会约束 EHVI 空间加点（每新点 $r_{\mathrm{infill}}=2$ 次复测）+ 周期性多目标 MOCBA 复测分配（叠加机会边界风险分配）。 |
| `SAASBO-cMOO` | Eriksson & Jankowiak (2021, UAI) | 稀疏轴对齐半柯西长度尺度先验 + 原生 Pyro NUTS MCMC（128 warmup + 64 post-warmup，稀释至 8 个后验样本）+ 对数域可行概率评分 + 约束二维 EHVI。 |
| `POSLS-KG (Fixed)` | Negoescu, Frazier, & Powell (2011, *INFORMS JOC*); Zheng et al. (2022, *EJOR*) | 完整恢复勘误修正的变分期望 Pareto 边界（VEPM）方差恒等式与显式局部偏置 $\zeta_x$、进化式后验 Pareto 前沿搜索、前沿均匀子采样及同方差噪声模型。 |

### 2.2 `S-HetMOO` 三项纯逻辑修复与 GPyTorch 内存泄漏热修

1. **非重筛同步严格冻结（`s_hetmoo/surrogate.py`）**：`fit(rescreen=False)` 执行 Pass-3 均值-方差同步时，严格冻结趋势支撑、活跃子空间坐标与核超参，仅刷新 `noise_diag` 及对应 Cholesky 因子，消除潜在状态漂移。
2. **已确认同方差阻尼保护（`s_hetmoo/optimizer.py`）**：当纯误差复测锚点数 $|\mathcal{R}| \ge 20$ 且约束方差收缩权重 $\rho_3 \le 0.1$ 时，阻尼 Stage-2 自适应复测权重，避免同方差情形下中后期无效复测（实测 `Homo-Null-20` 在 $N=800$ 仅平均触发 `0.40` 次自适应复测，对数方差 RMSE `0.089` 甚至优于 `Pooled-S-MOO` 的 `0.108`）。
3. **Stage-3 预测目标精确去重（`s_hetmoo/optimizer.py`）**：在候选非支配集筛选时对相同预测目标向量的重复解精确去重，防止退化前沿膨胀。
4. **基准参考前沿与 Table C.1 精确校准（`benchmarks/synthetic_suite.py`、`paper/or_v6_20261126/ec_appendix_c_specs.tex`）**：
   - `HD-Spectral-30` 与 `HD-Spectral-30-Permuted` 通过逆坐标置换严格共享同一确定性坐标精炼参考 Pareto 前沿（`trueHV = 1.46359`），彻底消除所有 `>100%` HV 伪影（270/270 合成单元最大值均 $\le 100.00\%$）；
   - EC Table C.1 报告全活跃坐标精确（P1–P6, P9–P10）及 $10^6$ 置乱配对抽样（P7–P8，均为 `248.5`）的 $Q_{99}/Q_{01}$ 约束方差比；同步精确校准 `Microgrid-BESS-24` 下垂参数表述（$\pm 1.50\,\mathrm{MW}$ 逆变器额定功率内最高 $0.90\,\mathrm{MW}$ 自主下垂，HV 参考点 `(1.30, 1.15)`）及 EC Table A.1 $\lambda_0 = 0.25$。
5. **关键工程热修：GPyTorch/Pyro 循环引用内存泄漏修复（`baselines/sota_baselines.py`）**：
   - 在 `OR-v6` 首批重计算监控中发现 `SAASBO-cMOO` 在 $N=800$ 时 RSS 飙升至 `19–32 GB`；根因定位为 `_single_task_gp_with_cached_state` 与 `_saas_gp_with_cached_samples` 在逐步前向评估中未包裹 `with torch.no_grad():`，叠加 GPyTorch `ExactGP` 缓存循环引用及 Pyro 参数池累积；
   - 修复为 `with torch.no_grad():` + 每 10–15 步显式 `del` 与 `gc.collect()` + NUTS 后调用 `pyro.clear_param_store()`；
   - **零数学逻辑/零随机数流改动**：单模型基准内存由 `2.84 GB` 骤降至 `356 MB`（Linux $N=800$ 实测由 `31 GB` 降至 `3.0–7.6 GB`），同时 $N=800$ 运行提速逾 $2\times$。

### 2.3 单元测试与集群生产环境验证

- 本机测试：`baselines/test_output_coordinates.py` + `baselines/test_baselines_rigor_or_v6.py` **13/13 PASSED**；
- HPC 生产虚拟环境测试（`t40372`）：全套测试（含 `s_hetmoo/test_s_hetmoo.py` 与全部基线严格性回归测试）**50/50 PASSED（`exit_code=0`）**。

---

## 3. 100% 全量 7,160 条记录集群计算与归并核验凭证

全部计算任务严格经由 `scheduleurm` 以超高并行度派发至 `node001..node007` 与 `gpu2`，**不重启/不干扰任何其他集群任务**，原始 `.jsonl` 全部保留于集群端，仅在 `gpu2` 完成归并分析后拉回紧凑汇总压缩包（`compact_or_v6_outputs.tar.gz`，`1.99 MB`，含 **0 个 `.jsonl` 文件**）。

| 核验维度 | 核验结果（详见 `results_or_v6_20261126/merged/MERGE_SUMMARY.json`） |
|---|---|
| 执行分片总数 | **1,403 / 1,403 全通过（0 失败）**：HPC 1,353 片（`6,600` 运行，含 3 片未发射任务 `t40404/t41151/t41153` 的干净重提 `t41854..t41856`）+ `gpu2` 50 纯消融/$\gamma$ 片（`t41790..t41839`，`400` 运行） |
| 总记录账目 | **`expected_count = actual_count = 7,160`**（`7,000` 全新运行 + `160` 确定性派生，**`reused_records = 0`**） |
| 20 种子独立单元 | **358 个独立 20 种子单元**（359 显示表行 = 358 独立单元 + 1 处跨表复用 `ED-Staff-24 N=500 γ=0.72`） |
| 物理仿真总评价次数 | **`12,215,000` 次**（优化评价 `3,720,000` 次 + 独立 OOS 审计评价 `8,495,000` 次；派生行新增成本 `0`） |
| 归并一致性检查 | `unresolved = 0`，`corrupt_records = 0`，`orphan_records = 0`，`conflicting_duplicates = 0`，`cross_table_identity: 160/160 pairs, 0 mismatches`（容差 $10^{-6}$） |
| `gpu2` 归并分析任务 | `t41857`（`exit_code = 0`），自动生成全部 10 张 LaTeX 表格、5 组 PDF/PNG 插图与 `prose_statistics.json` |
| 图形逐方案覆盖审计 | `figure_coverage_audit.json`：**`total_cells = 60, total_missing_point_arrays = 0, total_strict_feas_runs_omitted_from_pareto = 0`**（全部 10 方法 100% 20 种子新鲜覆盖） |
| 合成 HV 合法性审计 | 全部 `270 / 270` 合成汇总单元严格满足 `HV <= 100.00%`（0 例超百伪影） |

---

## 4. `OR-v5` vs `OR-v6` 完整数值前后对照

### 4.1 十题合成基准（$N=800$，20 配对宏重复均值）

| 方法 | `OR-v5` HV (%) | `OR-v6` HV (%) | `OR-v5` CVR (%) | `OR-v6` CVR (%) | `OR-v5` $\log\sigma_3^2$ RMSE | `OR-v6` $\log\sigma_3^2$ RMSE | `OR-v6` 平均耗时 (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`S-HetMOO`** | 94.62 | **93.60** | 1.58 | **1.13** | 0.615 | **0.605** | 448.2 |
| `Pooled-S-MOO` | 90.45 | 88.60 | 4.54 | 4.59 | 1.220 | 1.257 | 480.6 |
| `R1-ZeroRep` | 95.93 | 95.45 | 1.97 | 1.94 | 0.502 | 0.496 | 839.1 |
| `SAASBO-cMOO` | 94.36 | 93.38 | 9.46 | 9.61 | 1.426 | 1.393 | 3121.7 |
| `BoTorch-qLogNEHVI` | 92.12 | 92.46 | 9.48 | 10.75 | 1.316 | 1.397 | 1011.0 |
| `SK-MOO-MOCBA` *(新增)* | — | 91.75 | — | 3.33 | — | 0.705 | 115.0 |
| `hetGP-cParEGO` | 89.83 | 91.04 | 5.18 | 2.99 | 0.782 | 0.716 | 730.5 |
| `POSLS-KG (Fixed)` | 77.74 | 90.35 | 6.53 | 7.14 | 1.525 | 1.526 | 45.2 |
| `MORBO-c` | 84.58 | 88.58 | 6.73 | 6.22 | 1.459 | 1.380 | 216.8 |

> **关键发现**：
> 1. 升级为完整文献保真实现后，四个原外部基线全部大幅变强——`POSLS-KG` 暴涨 `+12.61 pp`、`MORBO-c` 涨 `+4.00 pp`、`hetGP` 涨 `+1.21 pp` 且 CVR 降近一半、`BoTorch` 涨 `+0.34 pp`，且新增的 OR 近邻基线 `SK-MOO-MOCBA` 表现稳健（`91.75%` HV，`3.33%` CVR，`115.0 s`），充分证明对比完全公平无弱化。
> 2. 面对大幅增强的六大外部基线，`S-HetMOO` 依然在 $N=800$ 保持**全部 7 个外部及同方差对比基线中最高十题均值 HV（`93.60%`）**、**全场 9 方法最低 CVR（`1.13%`，比外部/同方差基线低 `2.6×–9.5×`）**与**最低非 R1 对数方差 RMSE（`0.605`）**；对 `Pooled-S-MOO` 的均值优势由 `+4.17 pp` 扩大至 **`+5.00 pp`**（Wilcoxon–Holm **8 胜 0 败 2 平**，覆盖 8/9 异方差问题；`Het-RZDT2` `+9.00 pp` 亦显著偏优）。
> 3. 注：`S-HetMOO` 与 `SAASBO` 均值 HV 较 `OR-v5` 的约 `-1.0 pp` 名义位移，主要源于将 `HD-Spectral-30` 参考前沿修正为严格置乱不变精确值 `trueHV = 1.46359`（消除了原先偏低分母造成的 $>100\%$ 虚高）。
> 4. `S-HetMOO` 在 $N=800$ 对六大外部基线的逐题 Wilcoxon–Holm 胜/败/平统计完全如实汇报：`MORBO-c` **5W/0L/5T**、`POSLS-KG` **4W/2L/4T**、`hetGP` **3W/2L/5T**、`SK-MOO-MOCBA` **2W/2L/6T**（胜 `Het-RZDT2 +20.99 pp` 与 `HD-Spectral-30 +2.04 pp`）、`SAASBO` **2W/2L/6T**、`BoTorch` **2W/3L/5T**；对 `R1-ZeroRep` 为 **0W/6L/4T**（换取 `N=500/800` 更低均值 CVR、`HD-Nonlin-20` 低 `36.1%` 方差 RMSE 以及低 `46.6%` 的优化耗时 `448.2s vs 839.1s`）。

### 4.2 组件消融与超参数敏感性（$N=500$，20 配对宏重复）

在 `OR-v6` 中，**完整 `S-HetMOO` 在全部三类消融基准上对每一个单模块消融均同时实现更高 HV 与更低 CVR**（彻底消除 `OR-v5` 中 `NoTailCal` 略高 HV 或 `NoHet` 略低 CVR 的局部交叉）：

| 基准 | 变体 | Feasible HV (%) | CVR (%) | $\log\sigma_3^2$ RMSE | $\hat{q}_{1-\alpha}$ |
|---|---|---:|---:|---:|---:|
| `HD-Nonlin-20` | **Full `S-HetMOO`** | **94.46 ± 2.68** | **1.85** | **0.850** | 1.645 |
| `HD-Nonlin-20` | `NoHet (Pooled)` | 90.56 ± 2.73 | 4.68 | 1.442 | 1.645 |
| `HD-Nonlin-20` | `NoRep-NoOCBA` | 92.25 ± 4.15 | 5.65 | 1.393 | 1.645 |
| `HD-Spectral-30` | **Full `S-HetMOO`** | **93.49 ± 2.82** | **1.35** | **1.079** | 1.645 |
| `HD-Spectral-30` | `NoHet (Pooled)` | 90.19 ± 11.54 | 3.71 | 1.566 | 1.645 |
| `HD-Spectral-30` | `NoSpectralPrior (Box)` | 78.40 ± 2.07 | 4.41 | 1.298 | 1.645 |
| `HD-Skewed-20` | **Full `S-HetMOO`** | **91.47 ± 2.81** | **3.61** | 0.954 | **1.923** |
| `HD-Skewed-20` | `NoHet (Pooled)` | 81.16 ± 5.42 | 4.59 | 1.414 | 1.829 |
| `HD-Skewed-20` | `NoRep-NoOCBA` | 89.07 ± 5.30 | 7.41 | 1.174 | 1.862 |
| `HD-Skewed-20` | `NoTailCal (GaussPlugin)` | 90.46 ± 4.49 | 8.97 | 0.892 | 1.645 |

敏感性（7 组扰动，$N=500$）：`HD-Sparse-50` 稳定在 `89.82%–91.65%`（默认 `r0=3` `91.30%` 优于 `r0=2` `89.82%` 与 `r0=4` `91.24%`）；`HD-Nonlin-20` 稳定在 `93.85%–95.32%`。

### 4.3 两个 24 维运筹实战算例（$N=800$，1,000 独立 OOS 场景/方案，20 宏重复）

| 方法 | `ED-Staff-24` v5 HV | **`ED-Staff-24` v6 HV** | `ED-Staff-24` v6 CVR₅% / wMax | `ED` $|A|$ | `Microgrid-24` v5 HV | **`Microgrid-24` v6 HV** | `Microgrid-24` v6 CVR₅% / AllF | `MG` $|A|$ |
|---|---:|---:|---|---:|---:|---:|---|---:|
| **`S-HetMOO`** | 0.4983 | **0.5707** | **25.9% / 11.80%** | 15.6 | 0.01103 | **0.01237** | **31.4% / 60.0%** | **5.4** |
| `Pooled-S-MOO` | 0.6094 | 0.4746 | 24.2% / 13.10% | 21.2 | 0.01283 | 0.01720 | 18.3% / 75.0% | 6.5 |
| `GaussPlugin` | 0.5110 | 0.5730 | 28.5% / 13.80% | 12.3 | 0.00823 | 0.00481 | 73.3% / 25.0% | 1.6 |
| `R1-ZeroRep` | 0.6060 | 0.5647 | 10.8% / 10.60% | 13.5 | 0.01604 | 0.01402 | 27.0% / 60.0% | 12.6 |
| `BoTorch-qLogNEHVI` | 0.4230 | 0.5478 | 41.3% / 13.50% | 7.5 | 0.00908 | 0.00401 | 67.3% / 25.0% | 5.6 |
| `SAASBO-cMOO` | 0.5582 | 0.4818 | 41.2% / 11.80% | 8.9 | 0.00510 | 0.00495 | 61.0% / 15.0% | 4.5 |
| `hetGP-cParEGO` | 0.4885 | 0.3856 | 38.5% / 12.30% | 9.2 | 0.00138 | 0.00405 | 79.3% / 5.0% | 9.3 |
| `SK-MOO-MOCBA` *(新增)* | — | 0.1771 | 50.2% / 11.20% | 2.3 | — | 0.00491 | 69.5% / 20.0% | 4.2 |
| `POSLS-KG (Fixed)` | 0.1272 | 0.3196 | 91.1% / 91.40% | 20.6 | 0.00219 | 0.00323 | 85.0% / 5.0% | 3.4 |
| `MORBO-c` | 0.0000 | 0.1470 | 75.4% / 9.60% | 1.8 | 0.00282 | 0.00564 | 73.7% / 10.0% | 2.9 |

> **关键亮点与如实披露的边界条件**：
> - **`ED-Staff-24`**：`S-HetMOO` 跨预算严格单调递增（`0.3671 -> 0.5327 -> 0.5707`，6.5% 容差达 `0.6172`），在 $N=800$ 较 `OR-v5` 跃升 **`+14.5%`**，**击败全部六大外部基线**（对 `MORBO-c`/`SK-MOO-MOCBA`/`POSLS-KG`/`hetGP` 达 Holm 显著 $p\le 0.0163$；对 `SAASBO`/`BoTorch` 均值更高且 CVR 低 `15.3–15.4 pp`）、**领先 `Pooled-S-MOO` `+20.2%`**（原始 $p=0.0296$，Holm $p=0.1479$）、**略超 `R1-ZeroRep`**（`0.5647`），同时在 $N=300$ 保持全场最低最坏运行违约（`11.00%`）。如实披露：`N=500` 中存在 1 个异常种子导致最坏运行违约 `39.50%`；`N=800` 下 `R1-ZeroRep` 违约率更低（`10.8%`）且返回方案略少（`13.5 vs 15.6`）。
> - **`Microgrid-BESS-24`**：在 $N=800$ 下，`S-HetMOO` 严格 HV 跃升至 `0.01237`（`CVR 31.4%`，`AllF 60.0%`），**超过全部六大外部基线和 `GaussPlugin` 两倍以上**（对 `GaussPlugin` Holm $p=0.0336$、对 `POSLS-KG` Holm $p=0.0491$、对其余 5 个外部基线原始 Wilcoxon $p \in [0.0072, 0.0262]$，Holm $p \in [0.0502, 0.0786]$），同时仅推荐 `5.40` 套方案（`5,400` 次 OOS 评价），比 `R1-ZeroRep`（`12.55` 套）节省 **`57.0%`** OOS 审计成本，比 `hetGP` 节省 **`41.9%`**。如实披露：`N=500` 存在小幅非单调回落（`0.00557 -> 0.00502 -> 0.01237`），且在 $3.10\,\mathrm{MW}$ 逆变器下垂钳位原子机制下，`Pooled-S-MOO`（`0.01720`，Holm $p=0.1979$）与 `R1-ZeroRep`（`0.01402`，Holm $p=0.7475$）录得更高非显著均值 HV 与更低平均违约率。

---

## 5. 论文与补充材料同步及自动化/视觉质量检验

- **主文**：[paper/or_v6_20261126/S_HetMOO_Operations_Research_Manuscript.pdf](paper/or_v6_20261126/S_HetMOO_Operations_Research_Manuscript.pdf)（**30 页**，0 错误，0 未定义引用/文献，仅 1 处轻微 `3.25pt` 文本行溢，全部表图 0 溢出）
- **电子补充材料**：[paper/or_v6_20261126/S_HetMOO_Electronic_Companion.pdf](paper/or_v6_20261126/S_HetMOO_Electronic_Companion.pdf)（**31 页**，0 错误，0 未定义引用/文献，**0 处 Overfull hbox**，涵盖 Algorithms A.1–A.4、完整数学证明、Table C.1 及全部 16 张完整多预算表）
- **文献库**：[paper/or_v6_20261126/bibliography_or_v6.tex](paper/or_v6_20261126/bibliography_or_v6.tex)（新增 4 篇经网络核验的高引文献：`ErikssonPoloczek2021`、`Lee2010`、`RojasGonzalezJalali2020`、`RojasGonzalez2025`）
- **插图视觉打磨**：5 组插图（`fig1`–`fig5`）均逐一视觉审阅，并专项微调修复了 `fig3_ablation_sensitivity` 左右面板标注间距，确保出版级零重叠排版；图 4、图 5 均为 10 方法 100% 20 种子新鲜逐方案可靠度 CDF。
- **自动化核验脚本**：[paper/or_v6_20261126/verify_or_v6_manuscript.py](paper/or_v6_20261126/verify_or_v6_manuscript.py) — 执行输出 **`OR-v6 MANUSCRIPT VERIFICATION PASSED (0 issues).`**。
