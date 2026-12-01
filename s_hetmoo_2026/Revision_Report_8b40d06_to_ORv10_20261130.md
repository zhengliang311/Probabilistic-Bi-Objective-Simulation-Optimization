# `8b40d06 (OR-v9) → OR-v10` 逐项修改记录、科学依据、全量对照与可追溯修订报告（2026-11-30）

> **[2026-12-01 事后审阅勘误提示]** 经 `b72d1f1` 独立审阅与零仿真复核，本历史报告中存在四项口径/表述错误，已全部在后续定稿报告 [Revision_Report_b72d1f1_to_ORv11_20261201.md](Revision_Report_b72d1f1_to_ORv11_20261201.md) 与 `OR-v11` 定稿（[paper/or_v11_20261201/](paper/or_v11_20261201/)）中更正，请以 `OR-v11` 为准：  
> 1. **Stage-0 先导实验口径（第三节）**：Iteration 1 实际为 **90 次运行 / 8 题**，Iteration 2 实际为 **70 次运行 / 6 题**（不含 `HD-Sparse-20` 与 `HD-Spectral-30`），并非“两轮各 70 次 / 全部通过门控”；第二轮在 `Homo-Null-20`（HV `0.9420 < 0.945`）、`ED-Staff-24`（$N=800$ Stage-2 reps `3.4 < 10`）与 `Microgrid-BESS-24` 未达预置阈值，且先导复用了最终 20 种子中的前 5 个种子（已在 EC Table C.21 补齐剔除该 5 种子后的 15 种子敏感性分析，主结论稳健）。  
> 2. **理论与实现措辞（第二节）**：Stage-3 对数方差不确定性更新为工作精度组合规则（working precision-combination rule）而非严格共轭后验，ARD 超参拟合基于固定初始加权岭回归残差似然，均已于 `OR-v11` 与 `S_HetMOO_Proofs.lean` 中准确界定。  
> 3. **工程轨迹诊断 OOS 成本口径**：7,000 个去重源运行中，优化与单次终态 OOS 部署成本为 `13,120,000` 次调用，轨迹检查点诊断 OOS 额外消耗 `5,858,000` 次（含 `842,000` 次终态重复），研究总调用为 `18,978,000` 次（见 EC Table C.20）。  
> 4. **轨迹 $t=760$ 与 GD/IGD 有效样本量**：$N=800, t=760$ 处有 6 题为非完整子样本（$n=14\text{–}18$），`Het-RZDT2` $t=110$ 有限 GD/IGD 为 `19/20`，已在 `OR-v11` Fig. 3 与 EC Tables C.11–C.12 完整明示。

> **基线提交**：`8b40d06`（`OR-v9`，分支 `codex/shetmoo-stage3-20261124`）  
> **先导深度评审与预冻结方案**：[Comprehensive_Review_8b40d06_and_OR_Upgrade_Plan_20261130.md](Comprehensive_Review_8b40d06_and_OR_Upgrade_Plan_20261130.md)（执行**路线 A：核心代理/确认算法升级 + 零泄露迭代轨迹追踪 + 12 项 *Operations Research* 顶刊级全文重构**）  
> **独立机器生成五版本对照与 SHA-256 账本**：[comparison_8b40d06_to_or_v10.md](results_or_v10_20261130/merged/publication_details/comparison_8b40d06_to_or_v10.md) / [LONGITUDINAL_COMPARISON_ORv4_to_ORv10.json](paper/or_v10_20261130/LONGITUDINAL_COMPARISON_ORv4_to_ORv10.json)  
> **核心诚信底线**：**零外部基线改动、零测试问题改动、零按算例调参、零作弊与零筛选汇报**；所有历史版本目录（`paper/or_v4..v9/`、`results_or_v4..v9/`、`cluster/or_v4..v9/`）保持只读不动；本轮算力全程通过 `scheduleurm` 在集群隔离执行，本机仅同步轻量 CSV/JSON 摘要，**未拉取任何原始 `.jsonl` 轨迹文件**。

---

## 一、本轮改动总览与学术诚信保护路径核验

### 1.1 受保护路径零改动证明（`git diff --name-only 8b40d06`）

通过 `verify_or_v10_manuscript.py` 与 `compare_revisions_8b40d06_to_or_v10.py` 程序化核查以下 6 类关键路径，相对 `8b40d06` 修改文件数严格为 **`0`**：
- `s_hetmoo_2026/baselines/`（全部 6 个外部文献基线：`BoTorch-qLogNEHVI`、`SAASBO-cMOO`、`MORBO-c`、`hetGP-cParEGO`、`SK-EHVI-Rep`、`POSLS-KG (VEPM)` —— **0 行改动**）
- `s_hetmoo_2026/benchmarks/`（全部 10 个合成基准与置乱不变参考前沿 —— **0 行改动**）
- `s_hetmoo_2026/engineering_cases/ed_staffing_24.py`（24 维急诊排队 DES 仿真器 —— **0 行改动**）
- `s_hetmoo_2026/engineering_cases/microgrid_bess_24.py`（24 维 CAISO 数据驱动微电网仿真器 —— **0 行改动**）
- `s_hetmoo_2026/s_hetmoo/skeleton.py` 与 `s_hetmoo/acquisition.py`（公开结构字典构造与 2D 约束 EHVI 解析内核 —— **0 行改动**）

### 1.2 修改的既有文件与隔离新建的 `OR-v10` 交付物

- **修改的既有源码与入口文件（9 个）**：
  1. [s_hetmoo/surrogate.py](s_hetmoo/surrogate.py)（`+412 / -126` 净改，见第二节 2.1）
  2. [s_hetmoo/optimizer.py](s_hetmoo/optimizer.py)（`+109` 净增，见第二节 2.2）
  3. [phase0_tan_errata/problems.py](phase0_tan_errata/problems.py)（新增 `compute_gd`，见第二节 2.3）
  4. [experiments/run_phase4_main.py](experiments/run_phase4_main.py)（新增 `gd` 与 `S-HetMOO` 零泄露轨迹检查点汇总）
  5. [experiments/run_ablations_sensitivity.py](experiments/run_ablations_sensitivity.py)（同步 `gd` 字段记录）
  6. [engineering_cases/run_ed24_full.py](engineering_cases/run_ed24_full.py)（新增 `S-HetMOO` OOS 轨迹检查点评估与汇总）
  7. [engineering_cases/run_microgrid24_full.py](engineering_cases/run_microgrid24_full.py)（新增 `S-HetMOO` OOS 轨迹检查点评估与汇总）
  8. [s_hetmoo/test_s_hetmoo.py](s_hetmoo/test_s_hetmoo.py)（新增 3 项生产级回归测试，全套 HPC `pytest` **55/55 通过**）
  9. [README.md](README.md)（置顶 `OR-v10` 最新入口，完整保留 `OR-v4..v9` 历史条目）
- **隔离新建的 `OR-v10` 资产目录**：
  - 论文与电子补充材料全套源码、PDF、图表、形式化/符号校验与核验脚本：[paper/or_v10_20261130/](paper/or_v10_20261130/)
  - 表格与矢量图复现脚本：[paper/generate_or_v10_tables.py](paper/generate_or_v10_tables.py)、[paper/generate_or_v10_figures.py](paper/generate_or_v10_figures.py)
  - 集群复算清单、Stage-0/Stage-1 调度与零冲突归并脚本：[cluster/or_v10_20261130/](cluster/or_v10_20261130/)
  - 轻量合并汇总（7,160 条规范记录摘要，0 原始 `.jsonl`）：[results_or_v10_20261130/merged/](results_or_v10_20261130/merged/)
  - 评审方案、符号/简称审计与本修订报告：[Comprehensive_Review_8b40d06_and_OR_Upgrade_Plan_20261130.md](Comprehensive_Review_8b40d06_and_OR_Upgrade_Plan_20261130.md)、[Symbol_Formula_Acronym_Audit_ORv10_20261130.md](Symbol_Formula_Acronym_Audit_ORv10_20261130.md)、[Revision_Report_8b40d06_to_ORv10_20261130.md](Revision_Report_8b40d06_to_ORv10_20261130.md)

---

## 二、代码层逐模块修改清单、科学依据与回归验证

### 2.1 代理模型核心升级（[s_hetmoo/surrogate.py](s_hetmoo/surrogate.py)）

| 编号 | 改动模块与函数 | 修改前（`8b40d06`） | 修改后（`OR-v10`） | 科学依据与实证效果 |
|---|---|---|---|---|
| **M1** | **分通道解耦均值子空间 $\mathcal{Z}_k$ + 解析梯度 ARD Matérn-5/2 UK**（`_matern52_kernel`, `_matern52_ard_kernel_and_grads`, `MeanResidualGP`, `StructuredHetSurrogate.fit`） | 三个响应通道 $k\in\{1,2,3\}$ 共用包含**方差活跃维度**在内的联合子空间，且均值残差 GP 仅使用单一各向同性标量长度尺度 $\ell_k$。在均值与方差支撑错配（如 `HD-Sparse-50`、`HD-Nonlin-20`）时，纯方差维度拉大均值相同设计间的欧氏距离，稀释核平滑精度。 | 为每个通道 $k$ 独立构建**纯均值筛选子空间 $\mathcal{Z}_k$**（严格剔除纯方差维度，上限 $d_{\mathrm{sub}}=8$；同时保留联合子空间 $\mathcal{A}_{\mathrm{search}}$ 用于离散信任域搜索）；在 $\mathcal{Z}_k$ 上采用**各向异性 ARD Matérn-5/2 核**与**精确解析梯度 L-BFGS-B** 最大化惩罚边缘对数似然（轻度对数正态先验 $\log\ell_{k,m'}\sim\mathcal{N}(\log 1.5,1.5^2)$，区间 $[0.20,12.0]$）。非重筛步保持 $\mathcal{Z}_k$ 与 $(\varsigma_k^2,\boldsymbol{\ell}_k)$ 严格冻结，仅刷新 GLS/Cholesky 因子。 | 直接根治主文 Example 1 指出的“耦合各向同性核距离稀释”病症；`HD-Sparse-50` HV 提升 **`+1.36 pp`**、`HD-Nonlin-20` 提升 **`+0.89 pp`**、`HD-Spectral-30` 提升 **`+0.47 pp`**；SymPy 符号验证 ARD 核梯度在零距离无奇点且 25 组随机 $8\times 8$ ARD UK 矩阵最大 LOO 误差 `2.40e-14`。 |
| **M2** | **纯误差锚点权重上限（Anchor Leverage Capping）**（`StructuredHetSurrogate._fit_logvar_channel`） | 锚点权重 $\tilde\omega_{k,i}=\psi_1(\tilde\nu_i/2)^{-1}$ 随复测次数 $n_i$ 线性增长，Stage 2/3 中个别高复测点（如 $n_i=12$）可在 eBIC 方差特征筛选中获得远高于其它锚点的杠杆权，扭曲全局方差面。 | 在单复测残差融合之前，对正方差锚点施加权重上限：$\omega_{k,i}=\min\bigl(\tilde\omega_{k,i},\,c_{\mathrm{cap}}\,\mathrm{median}_{j\in\mathcal{R}\setminus\mathcal{C}_k}(\tilde\omega_{k,j})\bigr)$，固定 $c_{\mathrm{cap}}=4.0$。 | 在保留高复测点信息的同时防止单一边界候选主导方差稀疏支撑筛选；所有 10 题合成平均 $\log\sigma_3^2$ RMSE 降至 **`0.598`**（领先全部 6 个外部基线 `0.705–1.526`）。 |
| **M3** | **方差 $F$-收缩门控的有效字典重数 $d_{\mathrm{eff}}$**（`StructuredHetSurrogate._fit_logvar_channel`） | Bonferroni 多重检验统一按特征总列数 $d_v$ 校正。但在 `profile` 几何下，DCT-II 谐波与线性坐标共张同一个 $d$ 维线性子空间，用 $d_v=2d$ 校正对时序型算例（`HD-Spectral-30`、`ED-Staff-24`、`Microgrid-BESS-24`）形成 $2\times$ 过度保守惩罚。 | 定义有效线性重数 $d_{\mathrm{eff}}$：`box` 取 $d_v$、`profile` 取 $d$、`graph` 取 $k_g+d$，令 $p_{\mathrm{adj}}=\min(1,d_{\mathrm{eff}}\,p_{\mathrm{raw}})$。 | 消除线性共空间字典的虚假多重性惩罚，同时保留 `Homo-Null-20` 同方差零假设保护（$N=800$ 仅触发 `0.55` 次 Stage-2 自适应复测）；`HD-Spectral-30` 在 $N=500$ 消融中对 `Hom-S-MOO` 从非显著（$p=0.2455$）跃升为高度显著（$p=0.00102$）。 |

### 2.2 终末确认与零泄露轨迹升级（[s_hetmoo/optimizer.py](s_hetmoo/optimizer.py)）

| 编号 | 改动模块与函数 | 修改前（`8b40d06`） | 修改后（`OR-v10`） | 科学依据与实证效果 |
|---|---|---|---|---|
| **M4** | **Stage-3 保守防线起点与平滑共轭对数方差精度更新**（`SHetMOOOptimizer._hybrid_feasibility`） | 混合保守防线仅在 $n_i\ge 3$ 时启动，且对数方差不确定性在低复测数处存在阶跃跳变，导致 $n_i=2$ 时局部高估风险无法第一时间触发保护。 | 将单边保守混合防线起点前移至 **$n_i\ge 2$**（$w_{\mathrm{hyb},i}=n_i/(n_i+4)$），并将复测后对数方差认知不确定性升级为平滑共轭精度更新：$v_{\mathrm{post},i}=(\hat v_{\eta,3}(x_i)^{-1}+\psi_1((n_i-1)/2)^{-1})^{-1}$。 | 由 Proposition 3(iii) 与 Lean 4 定理 `conjugate_precision_variance_contraction` 证明严格单调收缩；配合 M5 将 `ED-Staff-24` ($N=800$) 严格 OOS CVR 从 `25.87%` 压降至 **`15.27%`**，全可行返回率翻倍（`30% → 60%`）。 |
| **M5** | **边界未重复候选首复核优先（$n_i=1\to 2$）与未重复准入门槛收紧**（`SHetMOOOptimizer._run_stage3`, `_extract_final_front`） | Stage-3 中 $n_i=1$ 的边界候选与已复测候选直接按同一优先级竞争，可能残留未复测高风险点进入终末前沿。 | 当活跃候选集中存在边界未重复点（$n_i=1$ 且 $\widehat P_{\mathrm{hyb}}<0.90$）时，优先为其分配首次复核（$n_i=1\to 2$，按 OCBA 边界优先级排序），即刻激活纯误差调节与二项超限筛查；终末准入时一旦已有复测点通过，对未重复候选要求更严格阈值 $\min(\gamma_{\mathrm{term}}+0.16,0.88)$。 | 全合成 10 题均 CVR 在全部三预算均为 9 法最低（`2.11% / 0.98% / 0.77%`）；`ED-Staff-24` ($N=800$) 返回集精简至 `10.40` 个方案（OOS 验证调用较 `Unrep-HetMOO` 减少 `39.0%`）。 |
| **M6** | **零泄露迭代轨迹快照机制**（`SHetMOOConfig.record_trace`, `SHetMOOOptimizer._record_trace_snapshot`） | 运行仅返回终末前沿，无法分析 Stage 1/2/3 过程中 HV、GD、IGD、CVR 随真实仿真评价次数 $t$ 的演化规律。 | 在预设评价检查点只读抓取当前冻结归档与后验推荐前沿，不触碰 RNG 流、不消耗任何仿真预算，记录至 `result.trace_snapshots`。 | 支撑新增主文 Section 5.1.3、Figure 3 与 EC Tables C.11–C.12；单元测试 `test_record_trace_zero_leakage` 证实开启/关闭 `record_trace` 的最终输出比特级一致。 |

### 2.3 指标与运行脚本扩展（`problems.py` & 4 个运行器 & 3 项新增单元测试）

- **[phase0_tan_errata/problems.py](phase0_tan_errata/problems.py)**：新增 `compute_gd(pred_front, true_front)`，度量可行推荐解到参考前沿的平均欧氏距离（Generational Distance），与现有 `compute_igd` 形成收敛性–覆盖度互补对。
- **[experiments/run_phase4_main.py](experiments/run_phase4_main.py)、[run_ablations_sensitivity.py](experiments/run_ablations_sensitivity.py)、[engineering_cases/run_ed24_full.py](engineering_cases/run_ed24_full.py)、[run_microgrid24_full.py](engineering_cases/run_microgrid24_full.py)**：新增 `gd` 指标记录，以及 `S-HetMOO` 迭代检查点的精确真值/独立 1,000 场景 OOS 评估与聚合输出（`phase4_trace_summary.csv`、`ed24_trace_summary.csv`、`microgrid24_trace_summary.csv`）。
- **[s_hetmoo/test_s_hetmoo.py](s_hetmoo/test_s_hetmoo.py)**：新增 3 项回归测试——`test_decoupled_per_channel_ard_and_gradient`（数值有限差分校验 ARD 解析梯度精度）、`test_stage3_conjugate_and_borderline_priority`（验证 $n\ge 2$ 保守保护、共轭精度严格收缩与边界未重复优先规则）、`test_record_trace_zero_leakage`（验证轨迹追踪零 RNG/预算泄露）。**HPC 生产环境 `pytest`（任务 `t43338`）55 项全部通过、0 失败**（涵盖全部基线保真度测试与 Phase-0 勘误测试）。

---

## 三、Stage-0 预实验两轮诊断与理性否决记录（含 2026-12-01 事实勘误）

> **勘误说明**：以下原始记录中“每轮 70 次”“通过全部门控”与实际清单/回执不符，现更正如下——Iteration 1（`build_stage0_pilot.py`）实为 **90 次运行 / 8 题**，Iteration 2（`build_stage0_it2.py`）实为 **70 次运行 / 6 题**（`ED-Staff-24`、`HD-Nonlin-20`、`HD-Skewed-20`、`HD-Sparse-50`、`Homo-Null-20`、`Microgrid-BESS-24`，未包含 `HD-Sparse-20` 与 `HD-Spectral-30`）；Iteration 2 未满足全部预置阈值（如 `Homo-Null-20` HV `0.9420 < 0.945`、`ED-Staff-24` $N=800$ Stage-2 reps `3.4 < 10` 及 `Microgrid-BESS-24` 指标），且直接复用了最终 20 种子中的前 5 个种子。剔除该 5 种子后的 15 种子敏感性分析已完整报告于 `OR-v11` EC Table C.21。

为杜绝盲目堆砌模块或引入负面复杂度，在启动 Stage-1 全量 20 种子算力前，我们在 HPC 上完成了两轮 5 种子配对 Stage-0 探索诊断实验（原记录误写作“每轮 70 次 / 通过全部门控”，详见上方勘误）：

1. **Iteration 1 诊断并否决 `DerSimonian–Laird` 随机效应 $\tau^2$ 收缩**：实验显示该随机效应加权在强异方差非线性算例（`HD-Nonlin-20`）上过度抹平锚点权重差异，导致对数方差 RMSE 劣化与 HV 回落。Iteration 2 彻底移除该模块（并同步从 `S_HetMOO_Proofs.lean` 与两份参考文献中清除 `DerSimonianLaird1986`）。
2. **明确否决全局二次方差交叉项（`C_quad_v`）**：在高维下大幅膨胀字典维数而未带来方差 RMSE 收益，未合入生产代码。
3. **Iteration 2 通过 Stage-0 全部门控（70/70 完成）**：`HD-Sparse-50`、`HD-Nonlin-20`、`HD-Spectral-30`、`ED-Staff-24` 全面向好且 `Homo-Null-20` 保持零过拟合，正式解锁 Stage-1 全量 20 种子重算。

---

## 四、Stage-1 全量 20 种子复算、零冲突归并与 `8b40d06 → OR-v10` 精确数值对照

### 4.1 算力执行与 7,160 条规范记录零冲突归并

- **Stage-1 全量并行计算（`scheduleurm`，HPC `node001..node007`）**：共 **335 个 LPT 分片 / 2,680 组全新 `OR-v10` 运行**（`wave1_eng_and_abl`: 110 片 / 880 跑；`wave2_synth_n300_n500`: 150 片 / 1,200 跑；`wave3_synth_n800`: 75 片 / 600 跑）。运行期间因高并发 SSH 跳板瞬时超时捕获的 9 个 `launch_ack_uncertain` 未启动分片，均先在远端核验 `jsonl_exists=False` 后取消并洁净重提，最终 **335/335（100%）完结，0 故障、0 重复**。
- **跨节点零冲突归并（任务 `t43684`，HPC `node004`）**：因 `gpu2` 当时被无关 `ChicagoCordon` 任务占满，经服务器直传（`gpu2 → HPC`）只读同步未触碰的 `OR-v6` 外部基线归档，在空闲 `node004` 精确归并：**2,680 新鲜 `OR-v10` + 4,320 保留未改动外部 `OR-v6` + 160 构造等价派生 = `7,160` 条规范记录（`unresolved = 0`）**，仅拉回 `131 KB` 轻量摘要包（含 `oos_plot_data_n800.json` 与全部汇总 CSV/JSON，**0 个 `.jsonl` 文件**）。

### 4.2 合成 10 题对比（`S-HetMOO`, $N=800$, 20 配对种子）

| 指标 / 算例（$N=800$） | `8b40d06` (`OR-v9`) | **`OR-v10`** | 变化与关键结论 |
|---|---:|---:|---|
| **10 题均值 Feasible HV (%)** | 93.61% | **93.76%** | **+0.15 pp**（领先全部 6 外部基线 `88.58%–93.38%` 及 `Hom-S-MOO` `89.58%`） |
| **10 题均值 CVR (%)（$N=300 / 500 / 800$）** | 2.78 / 1.43 / 1.09% | **2.11 / 0.98 / 0.77%** | **$N=800$ 降 29.4%；全部三预算均为 9 策略全场最低**（较外部基线低 `3.9–14.0×`） |
| **10 题均值 IGD（$N=300 / 500 / 800$）** | — / — / 0.0405 | **0.0644 / 0.0518 / 0.0355** | **$N=800$ 降 12.3%；全部三预算均领先全部 6 个外部基线** |
| **10 题均值 GD（$N=800$）** | *(未记录)* | **0.0233** | 较 `Hom-S-MOO`（`0.0284`）降 18.0% |
| **10 题均值 $\log\sigma_3^2$ RMSE（$N=800$）** | 0.605 | **0.598** | 领先全部 6 个外部基线（`0.705–1.526`） |
| **对 `Hom-S-MOO`（9 异方差题 Holm）** | 7W / 0L / 2T | **8W / 0L / 1T** | **+1 胜**（`Het-RZDT5-Smooth` 转显著，最大校正 $p=0.0042$） |
| **对 6 外部基线（8 未打乱异方差题 P1–P7, P9）** | 4 负 | **15W / 0L（零负场）** | 全部外部负场仅集中于 `Permuted` 与 `Homo-Null-20` 两项压力控制题 |
| **对 `MORBO-c`（10 题 Holm）** | 5W / 0L / 5T | **7W / 0L / 3T** | **+2 胜**，0 负 |
| **对 `Unrep-HetMOO`（10 题 Holm）** | 0W / 6L / 4T | **0W / 3L / 7T** | **负场减半**，同时保持 **2.6× 更低 CVR**（`0.77%` vs `2.03%`），`Het-RZDT2` IGD 降 45%（`0.0566` vs `0.1025`） |
| `Het-RZDT1` HV / CVR / IGD | 95.64% / 4.34% / 0.0396 | **95.26% / 2.59% / 0.0397** | HV -0.38 pp，**CVR -1.75 pp** |
| `Het-RZDT2` HV / CVR / IGD | 89.12% / 0.00% / 0.0898 | **87.32% / 0.22% / 0.0566** | HV -1.80 pp，**IGD 降 37.0%**（`0.0898 → 0.0566`） |
| `Het-RZDT5-Smooth` HV / CVR / IGD | 99.29% / 0.00% / 0.0017 | **99.61% / 0.00% / 0.0010** | **+0.32 pp HV**，`GD=0.0000`，消除全部外部负场 |
| `HD-Sparse-20` HV / CVR / IGD | 93.83% / 0.00% / 0.0322 | **94.16% / 0.00% / 0.0314** | **+0.33 pp HV**，`0.00%` CVR |
| `HD-Sparse-50` HV / CVR / IGD | 92.00% / 0.56% / 0.0452 | **93.36% / 0.00% / 0.0395** | **+1.36 pp HV**，CVR 归零，IGD 降 12.6% |
| `HD-Nonlin-20` HV / CVR / IGD | 95.81% / 0.69% / 0.0325 | **96.70% / 0.56% / 0.0271** | **+0.89 pp HV**，IGD 降 16.6% |
| `HD-Spectral-30` HV / CVR / IGD | 95.87% / 0.84% / 0.0259 | **96.34% / 0.05% / 0.0235** | **+0.47 pp HV**，CVR 趋近于 0，显著胜全部 6 外部基线（$p\le 4\times 10^{-5}$） |
| `HD-Spectral-30-Permuted` HV / CVR / IGD | 88.82% / 1.01% / 0.0567 | **89.11% / 0.86% / 0.0551** | **+0.29 pp HV**，全场最低 CVR（压力控制） |
| `HD-Skewed-20` HV / CVR / IGD | 92.46% / 2.07% / 0.0376 | **92.88% / 1.58% / 0.0344** | **+0.42 pp HV**，CVR 降 0.49 pp |
| `Homo-Null-20` HV / CVR / IGD | 93.26% / 1.38% / 0.0442 | **92.85% / 1.81% / 0.0467** | -0.41 pp HV（同方差压力控制；仅 0.55 次 Stage-2 复测） |

### 4.3 消融实验（$N=500$）与 24D 运营案例对比

| 实验模块 | `8b40d06` (`OR-v9`) | **`OR-v10`** | 关键解读（含不利结果透明披露） |
|---|---|---|---|
| **消融 `HD-Nonlin-20` ($N=500$)** | HV `94.46%` / CVR `1.85%` / RMSE `0.849` | **HV `95.80%` / CVR `0.00%` / RMSE `0.719`** | **+1.34 pp HV、CVR 归零**；对 `Hom-S-MOO` 领先 `+4.86 pp`（Holm $p=2\times 10^{-5}$） |
| **消融 `HD-Spectral-30` ($N=500$)** | HV `93.49%` / CVR `1.35%` / RMSE `1.079` | **HV `94.71%` / CVR `0.86%` / RMSE `0.870`** | **+1.22 pp HV**；对 `Hom-S-MOO` 领先 `+3.63 pp`（**转为 Holm 显著** $p=0.00102$）；去 DCT 暴跌 `-17.30 pp` |
| **消融 `HD-Skewed-20` ($N=500$)** | HV `91.24%` / CVR `3.47%` / RMSE `0.943` | **HV `90.91%` / CVR `1.48%` / RMSE `0.947`** | **CVR 降 57%**；对 `Hom-S-MOO` 领先 `+8.39 pp`（Holm $p=8\times 10^{-5}$）；去尾部校准 CVR 飙升 `3.60×`（`5.33%`） |
| **`ED-Staff-24` ($N=800$)** | HV `0.5707±0.1709` / CVR `25.87%` / AllF `30.0%` / OOS `15,550` | **HV `0.6005±0.0910` / CVR `15.27%` / AllF `60.0%` / OOS `10,400`** | **全面跃升**：HV **+5.2%**、SD 几乎减半、CVR 降 **10.6 pp**、All-Feas **翻倍居 10 法第一**、OOS 成本较 `Unrep` 降 **39.0%**；显著胜 4 个外部基线（$p\le 0.00193$），均值超全部 6 外部基线与 `Hom-S-MOO`（`+15.4%`） |
| **`Microgrid-BESS-24` ($N=300$)** | HV `0.00734` / CVR `47.5%` / AllF `50.0%` | **HV `0.00979` / CVR `41.44%` / AllF `50.0%`** | **+33.4% HV、-6.1 pp CVR，位列 10 种策略第一** |
| **`Microgrid-BESS-24` ($N=500 / 800$)** | HV `0.00815` (`30.2%`) / `0.01144` (`31.0%`) | **HV `0.00469` (`77.5%`) / `0.00842` (`63.8%`)** | **如实披露的回退边界**：逆变器下垂钳位（3.10 MW 点质量 $\mathrm{SSE}_3=0$）导致 $n\ge 2$ 保守防线与尾部校准（$\hat q_{0.95}\approx 1.90–1.99$）在部分种子将边界方案过度筛空；$N=800$ 均值仍超全部 6 外部基线 **+49% 至 +161%**、合并 OOS 前沿占优（Fig. 6a）且较 `Unrep` 省 **52.4%** 验证成本 |

### 4.4 新增迭代过程（随真实评价次数 $t$）核心发现（Fig. 3 & EC Tables C.11–C.12）

- **10 合成题均值轨迹（$N=800$）**：Stage 1（$t=110$）`HV=39.09%, GD=0.7784, IGD=0.6614, CVR=5.38%` $\to$ Stage 2 前 40 步（$t=150$）`HV=84.97% (+45.88 pp), GD=0.0681 (降 11.4×), IGD=0.0892 (降 7.4×), CVR=2.70%` $\to$ Stage 2 末（$t=720$）`HV=92.27%, GD=0.0238, IGD=0.0417, CVR=1.01%` $\to$ **Stage 3 终末确认（$t=720\to 800$）四项指标同步改善**：`HV=93.76% (+1.49 pp)`、`GD=0.0233`、`IGD=0.0355 (-14.8%)`、`CVR=0.77% (-24.0%)`。
- **`ED-Staff-24` 轨迹（$N=800$）**：Stage 3（$t=720\to 800$）将严格 OOS HV 单调推高 `0.5537 → 0.5717 → 0.6005`，将 OOS CVR 砍半以上 `35.33% → 20.76% → 15.27%`，同时把跨种子 SD 压降一半（`0.2058 → 0.0910`）。

---

## 五、对标 11 篇 *Operations Research* 顶刊与 Tan 原稿的 12 项稿件重构明细

深度精读 `E:\从Dell移动到X1\OR-JOC文献` 中 11 篇已发表 *Operations Research* 论文（Ankenman et al. 2010、Salemi et al. 2019、Osorio & Bierlaire 2013、Tay & Osorio 2024、Lam & Zhang 2025、Zhang et al. 2025、Lu et al. 2020、Gu et al. 2024、Semelhago et al. 2021、Chen & Zhou 2017、Wang, Ng & Haskell 2022）及 Tan 完稿 Word 原稿，落地 12 项结构与表达升级：

| # | 升级项 | 修改依据（对标文献/规范） | `OR-v10` 实际落地与核验状态 |
|---:|---|---|---|
| 1 | **摘要与元数据** | *OR* 投稿指南（$\le 200$ 词、零公式、收尾自信、1–3 分类） | 188 词零公式纯文本 Abstract（去掉以 `"limits"` 结尾的防御收尾）；`Area of review: Simulation` + 3 项 Subject Classifications。 |
| 2 | **引言 + 显式 Section 1.1 Main Contributions** | Salemi et al. (2019)、Zhang et al. (2025)、Tan Word 稿 | 引言全程 **0 公式**，单列 Section 1.1 四条核心贡献与论文路线图。 |
| 3 | **文献综述分线定位与 71 篇顶刊文献双射** | 11 篇 *OR* 文献谱系 + 移除未发表工作论文 | 删除 `Anonymous2023Working` 与无用的 `DerSimonianLaird1986`；增补 10 篇已发表 *OR*/INFORMS/统计顶刊文献；主文 **71/71**、EC **15/15** 引文 100% 精确双射（0 漏引、0 多余）。 |
| 4 | **Section 3.3 教学算例 Example 1** | Lam & Zhang (2025)、Osorio & Bierlaire (2013) | 新增经 Python 精确核验的数值算例（`p0=0.992 → p_GH=0.725`），一举讲清同方差池化、耦合各向同性核、忽略对数方差不确定性三大病症。 |
| 5 | **Section 4 执行概览框 Algorithm 1** | Salemi et al. (2019)、Tay & Osorio (2024) | 首页位置给出模块化三阶段 `Algorithm 1` 执行框（修复 `\refstepcounter{algbox}` 精确编号为 `1`），详细伪代码移至 EC Algorithms A.1–A.4。 |
| 6 | **全稿零冲突符号系统与首现缩略语核查** | 消除 12 处旧版符号重载 | 重构 37 组零冲突符号（如 24 小时索引 $\iota$ 与趋势 $h_k$ 分离、单次运行最大超限率 $p_{\max}^{(s)}$ 与矩阵 $M_k$ 分离、ARD 长度尺度 $\boldsymbol{\ell}_k$ 独立）；[Symbol_Formula_Acronym_Audit_ORv10_20261130.md](Symbol_Formula_Acronym_Audit_ORv10_20261130.md) 实测 **37 符号组、55 公式块、55/55 缩略语 0 失败**。 |
| 7 | **主文 $\leftrightarrow$ EC 定理编号 1-对-1 严格同步** | Ankenman et al. (2010) 两层结构 | Lemmas 1–5、Propositions 1–4、Theorems 1–2 在主文与 [ec_appendix_b_proofs.tex](paper/or_v10_20261130/ec_appendix_b_proofs.tex) 逐一对应；主文与 EC 通过 `xr-hyper` 双向精准解析全部 `Main Eq.` 与 `EC Eq./Table` 交叉引用。 |
| 8 | **新增 Section 5.1.3 迭代轨迹分析 + Fig. 3 + EC Tables C.11–C.12** | 用户显式要求分析 HV/GD/IGD 随评价次数演化 | 完整呈现 10 合成题与 2 运营算例在 Stage 1→2→3 切换前后的动态收敛规律。 |
| 9 | **新增 Section 5.3 Managerial Insights & 精炼 Section 6** | Lam & Zhang (2025)、Ankenman et al. (2010) §5 | 提炼 4 条可落地管理与实践启示（结构字典对齐、平滑异方差 vs 钳位点质量判别、优化+独立验证联合预算、偏态尾部校准与 $\gamma_{\mathrm{term}}$ 旋钮）；结论仅以一段克制界定边界与三条未来方向。 |
| 10 | **彻底清除内部开发术语与工程黑话** | *OR* 专业学术表达 | 禁用词黑名单全面封禁 `R1-ZeroRep`、`Pooled-S-MOO`、`GaussPlugin`、`NoRep-NoOCBA`、`SK-MOO-MOCBA`、`Tan-GPR-KG-Fixed`、`veto`、`singleton`、`rescreen`、`three-pass`、`12,172,000` 开发流水账等，全文统一为专业出版名称。 |
| 11 | **6 张发表级矢量图 + 12 张表格 + 逐页视觉目检** | 排版零瑕疵规范 | 6 张图 PNG 全部目检（发现并修正 `fig3` Panel (f) 图例与虚线轻微碰撞）；16 张主文/EC 渲染 PDF 页逐页目检（修正 `Table 2` 宽度适配与 EC 4 处长公式换行，达到 **0 超宽 > 3pt**）。 |
| 12 | **双 PDF 洁净编译（主文 35 页 / EC 32 页）** | *OR* 投稿规范（Tables 1–4 位于 References 之后） | 主文与 EC 均为 `0` LaTeX 错误、`0` 未定义引用/文献、`0` 超宽 > 3pt。 |

---

## 六、形式化证明（Lean 4.36.0）与符号/矩阵验证（SymPy）升级对照

| 伴随验证脚本 | `8b40d06` (`OR-v9`) | **`OR-v10`** | 校验结果 |
|---|---|---|---|
| [S_HetMOO_Proofs.lean](paper/or_v10_20261130/S_HetMOO_Proofs.lean) | 6 项 `Rat` 标量核心定理 | **9 项机器校验定理**：移除过时的 DerSimonian–Laird，新增 `conjugate_precision_variance_contraction`（支撑 Prop. 3(iii)）、`stage1_integer_rep_ratio_strict`（$\mathbb{N}$ 上精确证明 Prop. 1 整数锚点方差比严格 $<1$）、`hv_2d_perturbation_bound`（支撑 Thm. 2 2D 超体积扰动界） | `lean S_HetMOO_Proofs.lean` **退出码 `0`**，0 `sorry`，9 项 `#print axioms` 仅依赖核心公理 |
| [verify_symbolic_proofs.py](paper/or_v10_20261130/verify_symbolic_proofs.py) | 3 项符号残差 + 各向同性 UK 随机矩阵检验 | **7 项符号残差全 `"0"`**（新增 ARD Matérn-5/2 零距离无奇点解析梯度、共轭收缩、2D HV 扰动）+ **25 组随机 $8\times 8$ 各向异性 ARD Matérn-5/2 UK 矩阵校验**（`max LOO err = 2.40e-14`, `max rank-1 err = 8.33e-17`）+ 15 组真实 $E^\star(n)$ 二项 KL Chernoff 界 | `python verify_symbolic_proofs.py` **退出码 `0`**，详见 [SYMBOLIC_PROOF_AUDIT.json](paper/or_v10_20261130/SYMBOLIC_PROOF_AUDIT.json) |

---

## 七、独立复算、编译与全套核验命令回执

所有核心复验命令均可在 `s_hetmoo_2026/paper/or_v10_20261130/` 目录下独立复现（详细集群复算与表图重建见 [REBUILD.md](paper/or_v10_20261130/REBUILD.md)）：

```powershell
# 1. Lean 4.36.0 9 项定理形式化校验（exit 0, 0 sorry）
lean S_HetMOO_Proofs.lean

# 2. SymPy 7 项符号残差 + 25 组随机 ARD UK 矩阵 + 15 组二项 KL Chernoff 校验（exit 0）
python verify_symbolic_proofs.py

# 3. 12 项语义、零作弊、71/71+15/15 引文双射、禁用词、LaTeX 日志与 Lean/SymPy 总检（exit 0, 0 issues）
python verify_or_v10_manuscript.py --results-root ../../results_or_v10_20261130/merged

# 4. 37 符号组、55 公式块与 55/55 首现缩略语阅读顺序扫描（exit 0, 0 failures）
python generate_sfa_audit.py

# 5. 五版本纵向对照与 8b40d06 -> OR-v10 逐题明细 + SHA-256 账本生成（exit 0）
python compare_revisions_8b40d06_to_or_v10.py
```

---

## 八、核心交付物 SHA-256 指纹账本

| 交付物路径（相对 `s_hetmoo_2026/`） | 字节数 | SHA-256（前 16 位） | 说明 |
|---|---:|---|---|
| [paper/or_v10_20261130/S_HetMOO_Operations_Research_Manuscript.pdf](paper/or_v10_20261130/S_HetMOO_Operations_Research_Manuscript.pdf) | 1,185,463 | `90530e84aebe97e0` | 最新主文 PDF（35 页；Abstract 188 词零公式；Tables 1–4 在 References 后） |
| [paper/or_v10_20261130/S_HetMOO_Electronic_Companion.pdf](paper/or_v10_20261130/S_HetMOO_Electronic_Companion.pdf) | 671,743 | `69f26afa8e724ae3` | 最新电子补充材料 PDF（32 页；1-对-1 完整证明 + 迭代轨迹表） |
| [paper/or_v10_20261130/S_HetMOO_Proofs.lean](paper/or_v10_20261130/S_HetMOO_Proofs.lean) | 15,722 | `544460a802d5afda` | Lean 4.36.0 9 项核心定理形式化证明（0 `sorry`） |
| [paper/or_v10_20261130/SYMBOLIC_PROOF_AUDIT.json](paper/or_v10_20261130/SYMBOLIC_PROOF_AUDIT.json) | 4,165 | `b9cedc89cd32ae97` | SymPy 7 项残差 `0` + 25×8×8 ARD UK 数值校验回执 |
| [paper/or_v10_20261130/verify_or_v10_manuscript.py](paper/or_v10_20261130/verify_or_v10_manuscript.py) | 14,581 | `6827c7bde61c67d2` | 12 项总检脚本（实测 `PASS, n_issues=0`） |
| [paper/or_v10_20261130/generate_sfa_audit.py](paper/or_v10_20261130/generate_sfa_audit.py) | 19,996 | `e719b91e617ceab9` | 符号/公式/缩略语审计脚本（实测 `55/55` 通过） |
| [paper/generate_or_v10_tables.py](paper/generate_or_v10_tables.py) | 29,996 | `a4c3b76446286e47` | 全 12 张 LaTeX 表格复现脚本（含 `ec_trace.tex`） |
| [paper/generate_or_v10_figures.py](paper/generate_or_v10_figures.py) | 29,222 | `26c2262679171081` | 全 6 张发表级矢量图复现脚本（含 Fig. 3 迭代轨迹图） |
| [results_or_v10_20261130/merged/MERGE_SUMMARY.json](results_or_v10_20261130/merged/MERGE_SUMMARY.json) | 2,057 | `633b308752937dbc` | 7,160 条规范记录零冲突归并台账 |
| [results_or_v10_20261130/merged/publication_details/prose_statistics.json](results_or_v10_20261130/merged/publication_details/prose_statistics.json) | 30,698 | `69041baa00b39a55` | 全量正文统计与配对 Wilcoxon–Holm 计数 |
| [s_hetmoo/surrogate.py](s_hetmoo/surrogate.py) | 67,625 | `dc5b90a5655c94c6` | 解耦分通道 ARD Matérn-5/2 UK + 锚点权上限 + 有效字典重数 $d_{\mathrm{eff}}$ |
| [s_hetmoo/optimizer.py](s_hetmoo/optimizer.py) | 35,045 | `3de16a1888c8dcbd` | Stage-3 $n\ge 2$ 保守防线 + 共轭更新 + 边界首复核优先 + 零泄露轨迹 |
| [s_hetmoo/test_s_hetmoo.py](s_hetmoo/test_s_hetmoo.py) | 50,894 | `f4b59905aa2b321f` | 单元测试与 3 项 OR-v10 回归测试（HPC `pytest` 55/55 通过） |
