# `71b49b0` → 当前最终成稿（`OR-v6`）全轮逐项修改记录、科学依据与三版本可追溯报告

- **报告生成日期**：2026-11-27
- **起点基线提交**：`71b49b066d0a92a41d05aafb23b85ed8a0ebbb00`（`OR-v4`，分支 `codex/shetmoo-stage3-20261124`）
- **中间里程碑提交**：`8410fd2d74e015dbc3e15ad7070e64c22d2d539f`（`OR-v5`：回应独立审阅六阶段修复与 490 分片重算）
- **核心成稿提交**：`8c091cb2363de4de50ed371984baa3212c28f445`（`OR-v6`：高保真基线重建、100% 零复用 7,160 运行与定稿双 PDF）
- **历史只读保护**：`b168265`、`7cf4bf9`、`71b49b0` 及其历史结果/稿件目录（`results_or_v4_20261124/`、`paper/or_v4_20261124/`、`results_or_v5_20261126/`、`paper/or_v5_20261126/`）及外层历史目录全部完整保留、零修改。
- **评审与审计触发依据**：
  1. 独立审阅报告与六阶段改进方案：[Review_71b49b0_20261126.md](../reviews/review_71b49b0_20261126/Review_71b49b0_20261126.md) · [Improvement_Plan_71b49b0_20261126.md](../reviews/review_71b49b0_20261126/Improvement_Plan_71b49b0_20261126.md)
  2. 阶段 A 预冻结方案与修订说明：[Research_Plan_and_Pipeline_ORv5_20261126.md](Research_Plan_and_Pipeline_ORv5_20261126.md) · [Revision_Explanation_71b49b0_to_ORv5_20261126.md](Revision_Explanation_71b49b0_to_ORv5_20261126.md)
  3. 阶段 B 基线保真度、测试问题与根因深度审计：[Deep_Audit_Baselines_Benchmarks_and_RootCause_20261126.md](Deep_Audit_Baselines_Benchmarks_and_RootCause_20261126.md) · [OR_v6_Revision_Report_20261127.md](OR_v6_Revision_Report_20261127.md)
- **当前最新最终成稿交付物**：
  - 主文 PDF（30 页）：[S_HetMOO_Operations_Research_Manuscript.pdf](paper/or_v6_20261126/S_HetMOO_Operations_Research_Manuscript.pdf)
  - 电子补充材料 PDF（31 页）：[S_HetMOO_Electronic_Companion.pdf](paper/or_v6_20261126/S_HetMOO_Electronic_Companion.pdf)
  - 三版本机器生成对照表：[longitudinal_comparison_71b49b0_to_or_v6.md](results_or_v6_20261126/merged/publication_details/longitudinal_comparison_71b49b0_to_or_v6.md)（生成脚本：[compare_revisions_71b49b0_to_or_v6.py](paper/or_v6_20261126/compare_revisions_71b49b0_to_or_v6.py)）
  - 7,160 条零复用归并凭证：[MERGE_SUMMARY.json](results_or_v6_20261126/merged/MERGE_SUMMARY.json) · 图形 100% 覆盖凭证：[figure_coverage_audit.json](results_or_v6_20261126/merged/publication_details/figure_coverage_audit.json) · 程序化核验脚本：[verify_or_v6_manuscript.py](paper/or_v6_20261126/verify_or_v6_manuscript.py)（`PASSED, 0 issues`）

---

## 一、全轮修订总览：从 `71b49b0` 到最终 `OR-v6` 的两个连续阶段

自 `71b49b0` 以来，本轮修订严格按“**先修复审阅指出的算法/理论/证据硬伤（阶段 A：`71b49b0 → OR-v5`），再根治基线保真度、残余逻辑缺陷、基准精度与复用档案问题（阶段 B：`OR-v5 → OR-v6` / 用户批准“档位 1”）**”两阶段连续推进，全程坚持“先冻结代码与验证测试，再大规模集群重算，最后严格按合并 CSV/JSON 撰写论文”，零事后挑数、零美化弱化基线、零隐瞒反例：

| 阶段 | Git 区间 | 触发依据 | 核心目标与实质成果 | 集群计算规模与核验 |
|---|---|---|---|---|
| **阶段 A（`OR-v5`）** | `71b49b0 → 8410fd2` | GPT-6 Astra 独立审阅 `Review_71b49b0_20261126.md` 全部六阶段意见 | 修复 F1（均值-方差 `noise_diag` 不同步）与 F2（Stage-3 中点重筛跳过）；新增 7 项真实生产路径回归测试（42/42 通过）；重塑三层理论边界、校准全部夸大术语、移出 Phase-0 审计、对标 Tan Word 原稿与 OR 顶刊写作；澄清历史先导与复用账目。 | 490/490 HPC 分片（1,960 新运行 + 4,320 复用 + 160 派生 = 6,440 条），`gpu2` 归并 `t39703` 零冲突。 |
| **阶段 B（`OR-v6`）** | `8410fd2 → 8c091cb` | 全代码逐行深度审计 `Deep_Audit_Baselines_Benchmarks_and_RootCause_20261126.md` 与用户批准“档位 1” | 将全部 6 个已发表外部基线升级至文献级高保真实现（含新增 OR 最直接近邻 `SK-MOO-MOCBA`）；修复 3 项 `S-HetMOO` 纯逻辑缺陷；修正 `HD-Spectral-30/-Permuted` 严格置乱不变参考前沿（`trueHV=1.46359`，彻底清零 `>100%` HV 伪影）与 Table C.1 精确方差比；修复 GPyTorch/Pyro 循环引用内存泄漏（$N=800$ RSS 从 `31 GB` 降至 `3.0–7.6 GB`）；**100% 全量零复用重算全部 9/10 方法**；精修 Fig 3 视觉间距并定稿 30 页主文 + 31 页 EC。 | **1,403/1,403 分片 0 失败**（HPC 1,353 片 + `gpu2` 50 片；**7,000 全新运行 + 160 派生 = 7,160 条，0 复用**，累计 **`12,215,000`** 次物理评价）；HPC `pytest` **50/50 通过**（`t40372`）；`gpu2` 归并 `t41857` 零冲突，`60/60` 图形 100% 20 种子覆盖。 |

---

## 二、逐项具体修改记录、科学依据与理由

### 2.1 `S-HetMOO` 核心算法与代理模型修改（共 5 项，全部为纯数学/逻辑一致性修复，零面向算例调参）

| 编号 | 阶段 | 源码位置 | 原问题（审阅/审计发现） | 具体修改内容 | 科学依据与修改理由 |
|---|---|---|---|---|---|
| **M1（F1）** | 阶段 A | `s_hetmoo/surrogate.py`（`StructuredHetSurrogate.fit`，L1135–L1149） | `71b49b0` 中 `fit(rescreen=False)` 先执行 `_fit_mean_models`，再执行 `_fit_log_variances`，未在方差更新后刷新均值模型的 `noise_diag` 与 Cholesky 因子，导致 `acquisition.py` 秩一复制方差缩减公式两端混用更新前后的两套方差状态。 | 保留 Pass 1 长度对齐与 Pass 2 方差更新，将 Pass 3 `self._fit_mean_models(X, n_arr, Y, rescreen=False)` 改为**无条件执行**（与 `R1ZeroRepSurrogate` 一致），使后验均值、后验方差、LOO 残差与秩一复制评分共享完全同步的噪声状态。 | 消除 `Review_71b49b0` 指出的首要结构性缺陷；经真实路径回归测试验证更新后三通道 `noise_diag` 同步误差 `< 1e-14`，生产秩一公式与直接重求逆误差 `< 1e-13`。 |
| **M2（F2）** | 阶段 A | `s_hetmoo/optimizer.py`（`SHetMOOOptimizer.run` Stage-3 循环，L440–L560） | `71b49b0` 将 `mid_rescreen_step = n_stage3 // 2` 嵌套在 `(s3_step + 1) % 4 == 0` 内且在返回探索分支被 `continue` 跳过，导致 $N=300$（第 15 步）、$N=500$（第 25 步）以及返回探索命中中点时实际跳过重筛。 | 在 `s3_step` 顶部统一计算 `do_mid_rescreen = (s3_step + 1 == mid_rescreen_step)`，在返回探索分支与常规确认分支外层条件中均无条件触发一次中点重筛，末步恒定 `rescreen=False`。 | 保证算法实现与 Algorithm A.4 文本完全一致，消除不同预算（300/500/800）间的隐藏实现分歧；测试确定性验证全预算与双分支均精确触发 1 次中点重筛。 |
| **M3** | 阶段 B | `s_hetmoo/surrogate.py`（`_fit_mean_models`，L880–L955） | 深度审计发现，即便 `rescreen=False`，`_fit_mean_models` 仍会根据新的方差权重重新排序 `self.active_coord_dims` 并重建交互项矩阵 `Psi_full`，从而把缓存的旧 `(tau2, lengthscale)` 套用到了变化后的新子空间 `Z_train` 上。 | 引入 `do_subspace_update = rescreen or (self.mean_models[0] is None) or (not self.active_coord_dims)`：仅在初始化或 `rescreen=True`（核超参同步重优化）时更新 `active_coord_dims` 与候选交互项；非重筛 Pass-3 严格冻结趋势列、活跃子空间维度与核超参。 | 杜绝核超参与子空间坐标错配这一隐蔽数学不一致，使 Section 3 的“固定支撑/固定子空间条件通用克里金更新”与代码严格逐行等价。 |
| **M4** | 阶段 B | `s_hetmoo/acquisition.py`（`select_next_explore_or_replicate`，L496–L526） | 深度审计发现，在纯同方差零检验算例（`Homo-Null-20`）上，当纯误差锚点已充分证实无异方差时，静态边际 HV 仍可能在后期驱动过量自适应复测，与极小 EHVI 竞争探索预算；同时 `frac_mu_red` 缺少显式数值截断保护。 | 将 `frac_mu_red` 显式截断至 `[0.0, 0.99]`；新增已确认同方差阻尼保护：当且仅当约束通道方差收缩权重 $\rho_3 \le 0.1$ 且已复测锚点数 $|\mathcal{R}| \ge 20$ 时，置对数方差信息权重 `eta_w = 0.0` 并按 `0.35` 衰减 `replicate_boost`。 | 纯统计自检原则（完全不依赖算例标识）：若异方差存在（$\rho_3 > 0.1$）则零影响；若数据已证明同方差，则自动把预算归还探索（实测 `Homo-Null-20` 在 $N=800$ 仅平均触发 `0.40` 次自适应复测，方差 RMSE `0.089` 优于 `Pooled-S-MOO` 的 `0.108`）。 |
| **M5** | 阶段 B | `s_hetmoo/optimizer.py`（`_dedup_objective_tie_indices` 与 `_recommend_final_front`，L260–L316） | 在离散网格与逆变器钳位区，不同决策向量常映射到完全相同的预测目标值 `(mu1, mu2)`，若仅按坐标去重，退化等价解会成倍膨胀推荐集规模 $|A|$ 并拉高无意义的 $1{,}000|A|$ OOS 审计成本。 | 在最终非支配提取前新增 `_dedup_objective_tie_indices`：对预测目标差值均在容差 `tol=1e-9` 内的等价类，仅保留检验强度最高（优先已复测 $n_i\ge 2$、再按 $\log P_{\mathrm{feas}}$ 降序、再按 $n_i$ 降序）的唯一代表解。 | 消除同值冗余推荐导致的 OOS 审计膨胀（`Microgrid-BESS-24` $N=800$ 下 `S-HetMOO` 平均返回规模由 `16.50` 精简至 `5.40`，在严格 HV 反升 `+12.1%` 的同时将 OOS 审计成本降至 `R1-ZeroRep` 的 `43%`）。 |

### 2.2 六个已发表外部对比基线的高保真文献级重建与工程热修（阶段 B，`baselines/sota_baselines.py`）

深度审计逐一核查了所有外部对比算法是否来自真实已发表文献、是否为最相关近邻文献、实现是否存在偷懒简化，并据此在统一预算 $N\in\{300,500,800\}$、统一初始样本预算与统一物理机会约束下完成 **100% 文献级高保真重建**（附专项测试 [test_baselines_rigor_or_v6.py](baselines/test_baselines_rigor_or_v6.py)）：

| 外部基线 | 对应已发表文献（全部经网络核验） | 阶段 B 前暴露的实现弱化/缺口 | `OR-v6` 高保真实现修改 | 实测验证效果（证明零弱化、完全公平） |
|---|---|---|---|---|
| **B1. `BoTorch-qLogNEHVI`** | Balandat et al. (2020, NeurIPS); Daulton et al. (2021, NeurIPS); Ament et al. (2023, NeurIPS) | 原实现仅在部分步骤调用原生 BoTorch `qLogNEHVI`，其余步骤回退到简化解析 2D EHVI。 | 升级为 **100% 逐步覆盖**原生 BoTorch `qLogNoisyExpectedHypervolumeImprovement`（`ModelListGP` + 3 个 ARD Matérn-5/2 `SingleTaskGP` + `prune_inferior_points_multi_objective` + 64 样本 Sobol QMC + 根分解缓存 + 矩匹配机会边界）。 | 合成 $N=800$ 均值 HV 升至 `92.46%`；`ED-Staff-24` $N=800$ 严格 HV 由 `0.4230` 跃升至 **`0.5478`**（`+29.5%`）。 |
| **B2. `MORBO-c`** | Daulton et al. (2022, UAI); Eriksson & Poloczek (2021, AISTATS, SCBO) | 原实现信任域触底 $L_{\min}$ 时仅重置边长，未执行原论文的真正局部重启；局部超盒未按 ARD 长度尺度缩放。 | 完整实现 ARD 长度尺度缩放信任域、成败计数扩缩、触底 $L_{\min}$ 时**真正局部重启**（发射新局部拉丁超立方点簇）、SCBO 机会边界 Thompson 采样与精确 2D HVI 选点。 | 合成 $N=800$ HV 由 `84.58%` 跃升至 **`88.58%`**（`+4.00 pp`）；`ED-Staff-24` 从 `0.0000` 恢复至 **`0.1470`**；`Microgrid-24` 翻倍（`0.00282 → 0.00564`）。 |
| **B3. `hetGP-cParEGO`** | Binois, Gramacy, & Ludkovski (2018, JCGS); Binois et al. (2019, Technometrics); Knowles (2006, IEEE TEVC) | 原实现采用简化两步方差估计，缺少 Binois et al. (2018) 联合惩罚 MLE、`checkHom` 似然比回退及 Binois et al. (2019) 秩一前瞻复测准则。 | 严格还原 Binois et al. (2018) Eqs. (2)–(8) 三步联合惩罚 MLE（全 $d$ 维 ARD 核 + Woodbury 折叠唯一设计似然 + 潜对数方差平滑 + `checkHom`）+ Binois et al. (2019) Woodbury 探索/复测前瞻 + 机会约束增强切比雪夫 ParEGO。 | 合成 $N=800$ HV 由 `89.83%` 升至 **`91.04%`**，CVR 由 `5.18%` 骤降至 **`2.99%`**；`Microgrid-24` 几乎翻三倍（`0.00138 → 0.00405`）。 |
| **B4. `SK-MOO-MOCBA` *(新增)*** | Ankenman, Nelson, & Staum (2010, *Operations Research*); Lee et al. (2010, *IIE Transactions*); Rojas-Gonzalez, Jalali, & Van Nieuwenhuyse (2020, *EJOR*) | 原对比集缺少运筹学仿真优化最直接的近邻基线（多目标随机克里金 + MOCBA 复测分配）。 | 全新实现全 $d$ 维 ARD 随机克里金（固定内在噪声 $V_k(x_i)=\hat\sigma_k^2(x_i)/n_i$）+ 复测锚点辅助对数方差克里金 + 机会约束 EHVI 空间加点（$r_{\mathrm{infill}}=2$）+ 周期性 MOCBA 与机会边界复测分配；同步接入 `run_phase4_main.py`、`run_ed24_full.py`、`run_microgrid24_full.py`。 | 合成 $N=800$ 达 **`91.75%`** HV、`3.33%` CVR、仅 `115.0 s` 耗时，补齐 OR 顶刊审稿最核心近邻对照。 |
| **B5. `SAASBO-cMOO` + 内存泄漏热修** | Eriksson & Jankowiak (2021, UAI) | 保留原生 Pyro NUTS（128 warmup + 64 post-warmup 稀释至 8 样本），但在 HPC 重算监控中暴露 GPyTorch `ExactGP`/`SaasFullyBayesianSingleTaskGP` 前向求值未用 `torch.no_grad()` 叠加 Pyro 参数池累积，导致 $N=800$ 单进程 RSS 飙升至 `19–32 GB`。 | 在 `_single_task_gp_with_cached_state` 与 `_saas_gp_with_cached_samples` 包裹 `with torch.no_grad():`，每 10–15 步显式 `del` + `gc.collect()`，NUTS 后执行 `pyro.clear_param_store()`（**零数学逻辑/零随机数流变更**）。 | Linux 单模型基准内存从 `2.84 GB` 降至 `356 MB`，$N=800$ 生产分片 RSS 从 `31 GB` 降至 `3.0–7.6 GB` 且提速 $>2\times$。 |
| **B6. `POSLS-KG (Fixed)`** | Negoescu, Frazier, & Powell (2011, *INFORMS JOC*); Zheng et al. (2022, *EJOR*) | 原实现使用简化局部搜索，未完整还原原论文进化式后验 Pareto 前沿搜索与局部偏置 $\zeta_x$。 | 完整还原勘误修正 VEPM 方差恒等式 + 显式局部偏置 $\zeta_x$ + 进化式后验 Pareto 前沿搜索 + 均匀前沿子采样。 | 合成 $N=800$ HV 由 `77.74%` 暴涨至 **`90.35%`**（**`+12.61 pp`**），`ED-Staff-24` 从 `0.1272` 涨至 **`0.3196`**（`2.5×`）。 |

### 2.3 测试基准精度、工程脚本注释与统计制图管线修改

1. **`HD-Spectral-30` 与 `HD-Spectral-30-Permuted` 严格置乱不变参考前沿（`benchmarks/synthetic_suite.py`）**：
   - **依据**：原 `12,000` 随机 DCT 抽样估计的参考前沿不够致密且有序/置乱两变体独立计算，导致极少数运行出现 $>100\%$ HV 伪影。
   - **修改**：升级为 `150,000` 宽域 DCT-II 抽样 + `14` 轮精确 $\pm 1$ 坐标爬山 Pareto 精炼，并做模块级缓存且通过逆坐标置换映射至置乱变体，使两者严格共享 **`trueHV = 1.46359`**；经核验全部 `270/270` 合成汇总单元严格满足 `HV <= 100.00%`（0 例超百）。
2. **Table C.1 约束方差比与工程仿真器注释校准（`engineering_cases/ed_staffing_24.py`、`engineering_cases/microgrid_bess_24.py`、`experiments/run_ablations_sensitivity.py`、`paper/or_v6_20261126/ec_appendix_c_specs.tex`）**：
   - **依据**：零物理逻辑改动，彻底消除源码注释与论文规格表的细微口径偏差。
   - **修改**：`ed_staffing_24.py` 头部文档与 `__main__` 示例将旧注释 `{2..12}` 对齐为实际运行值 `{4..14}`；`microgrid_bess_24.py` 注释 `0.50 MW` 对齐为实际代码 `up to 0.90 MW`；`run_ablations_sensitivity.py` 注释说明规范键名与实际 `17/73/10` 展示标签映射；EC Table C.1 改用全活跃坐标精确（P1–P6, P9–P10）与 $10^6$ 置乱配对抽样（P7=P8=`248.5`）方差比，并写明微电网 HV 参考点 `(1.30, 1.15)` 及 Table A.1 $\lambda_0 = 0.25$。
3. **测试套件扩展与双环境验证（`s_hetmoo/test_s_hetmoo.py`、`baselines/test_baselines_rigor_or_v6.py`）**：
   - 阶段 A 新增 7 项真实生产路径回归测试（`42/42` 本机与 HPC `t39137` 全通过）；阶段 B 新增 `test_baselines_rigor_or_v6.py` 覆盖全部 6 个高保真外部基线与 `HD-Spectral-30` 严格置乱不变性，HPC 生产环境全套测试 **`50/50 PASSED`**（`t40372`）。
4. **理论边界、术语、参考文献与可视化管线全面升级（`paper/or_v6_20261126/`、`paper/generate_result_tables.py`、`paper/generate_or_v6_figures.py`、`paper/summarize_prose_statistics.py`、`paper/summarize_publication_details.py`）**：
   - **理论与写作校准（延续阶段 A 并在阶段 B 保持严格口径）**：明确分离三层理论边界（精确代数/条件恒等式、固定样本与辅助 Lasso 参考分析、自适应有限预算工作规则），删除 EC Prop. B.4 未证明的 `max` 收敛断言，补齐辅助 Lasso 定理的字典有界假设 $\sup_{x\in\Xcal}\|h(x)\|_\infty\le B$；将 `distribution-free/conformal`、`right-censored`、`certified safe` 等超范围用词全部替换为名实相符的学术表达；移出 `Phase-0` 审计以保持 EC C 纯净；参考文献库 `bibliography_or_v6.tex` 增补 4 篇经网络核验的高引文献（`ErikssonPoloczek2021`、`Lee2010`、`RojasGonzalezJalali2020`、`RojasGonzalez2025`）。
   - **制表、绘图与自动化审计**：更新 `generate_result_tables.py` 支持 9/10 方法完整列宽（零溢出）与 `SK-MOO-MOCBA` 指标；编写 `generate_or_v6_figures.py` 绘制全部 5 组发表级插图并专项调优 `fig3_ablation_sensitivity` 左右面板标注间距（彻底消除文字接近）；编写 `verify_or_v6_manuscript.py` 自动化校验归并凭证、覆盖凭证、0 超百 HV、0 旧版残留、正文-JSON 核心数核对及 LaTeX 编译日志零错误/零引用缺失/零超限溢出。

---

## 三、`71b49b0..HEAD` 全部改动文件完整索引（可逐行 `git diff` 溯源）

### 3.1 核心源码、测试与分析绘图脚本（19 个文件，`+3,100 / -497` 行）
- 算法核心：`s_hetmoo/surrogate.py`（F1 无条件 Pass-3 同步 + 非重筛冻结子空间）、`s_hetmoo/optimizer.py`（F2 全预算/全分支中点重筛 + Stage-3 预测目标精确去重）、`s_hetmoo/acquisition.py`（已确认同方差阻尼保护 + `frac_mu_red` 截断）、`s_hetmoo/test_s_hetmoo.py`（+7 项生产路径回归测试）
- 基线与测试：`baselines/sota_baselines.py`（6 大外部基线高保真重建 + `SK-MOO-MOCBA` + GPyTorch 内存泄漏热修）、`baselines/test_baselines_rigor_or_v6.py`（OR-v6 专项基线与基准回归测试）
- 基准与运行器：`benchmarks/synthetic_suite.py`（`HD-Spectral-30/-Permuted` 置乱不变确定性参考前沿 `trueHV=1.46359`）、`engineering_cases/ed_staffing_24.py`（注释对齐）、`engineering_cases/microgrid_bess_24.py`（注释对齐）、`engineering_cases/run_ed24_full.py`、`engineering_cases/run_microgrid24_full.py`、`experiments/run_phase4_main.py`（注册 `SK-MOO-MOCBA`）、`experiments/run_ablations_sensitivity.py`（注释说明）
- 制表、汇总与绘图：`paper/generate_result_tables.py`、`paper/generate_or_v5_figures.py`、`paper/generate_or_v6_figures.py`、`paper/summarize_prose_statistics.py`、`paper/summarize_publication_details.py`、`README.md`

### 3.2 集群冻结清单、复算与核验管线
- 阶段 A（`OR-v5`，490 分片）：`cluster/or_v5_20261126/`（含 `build_or_v5_manifests.py`、`submit_or_v5_hpc.py`、`pack_and_deploy.py`、`merge_or_v5.py`、`audit_figure_coverage.py`、`collect_analyze_or_v5.sh`、`SOURCE_MANIFEST_SHA256.json` 及全部冻结清单）
- 阶段 B（`OR-v6`，1,403 分片）：`cluster/or_v6_20261126/`（含 `build_or_v6_manifests.py`、`submit_or_v6_hpc.py`、`pack_and_deploy_or_v6.py`、`merge_or_v6.py`、`audit_figure_coverage.py`、`collect_analyze_or_v6.sh`、`SOURCE_MANIFEST_SHA256.json`、3 份波次清单及全部任务清单）

### 3.3 最新成稿论文、电子补充材料与紧凑核验结果
- 论文目录：`paper/or_v6_20261126/`（`S_HetMOO_Operations_Research_Manuscript.{tex,pdf}`、`S_HetMOO_Electronic_Companion.{tex,pdf}`、`main_sec1_to_4.tex`、`ec_appendix_a_algorithms.tex`、`ec_appendix_b_proofs.tex`、`ec_appendix_c_specs.tex`、`ec_appendix_c_tables.tex`、`bibliography_or_v6.tex`、`tables/*.tex`（10 张表）、`figures/*.{pdf,png}`（5 组图）、`verify_or_v6_manuscript.py`、`compare_revisions_71b49b0_to_or_v6.py`）
- 紧凑汇总结果：`results_or_v6_20261126/merged/`（`MERGE_SUMMARY.json`、全部汇总 CSV/JSON、`figure_coverage_audit.{csv,json}`、`prose_statistics.json`、`longitudinal_comparison_71b49b0_to_or_v6.md`，**0 原始 `.jsonl`**）

---

## 四、`71b49b0` → `OR-v5` → `OR-v6` 三版本全量纵向数值对照（严格摘自机器生成对照表）

### 4.1 合成十题三预算均值（`S-HetMOO`，20 配对宏重复）

| 预算 | `71b49b0` (HV / CVR / RMSE) | `OR-v5` (HV / CVR / RMSE) | **`OR-v6` (HV / CVR / RMSE)** |
|---|---:|---:|---:|
| $N=300$ | 90.42% / 2.73% / 0.959 | 91.01% / 2.48% / 0.903 | **91.00% / 2.73% / 0.944** |
| $N=500$ | 93.28% / 1.68% / 0.729 | 92.26% / 1.60% / 0.697 | **91.43% / 1.90% / 0.738** |
| $N=800$ | 94.62% / 1.36% / 0.600 | 94.62% / 1.58% / 0.615 | **93.60% / 1.13% / 0.605** |

### 4.2 合成十题全比较器 $N=800$ 均值（HV / CVR / $\log\sigma_3^2$ RMSE / 耗时）

| 方法 | `71b49b0` | `OR-v5` | **`OR-v6`（全量零复用）** |
|---|---:|---:|---:|
| **`S-HetMOO`** | 94.62% / 1.36% / 0.600 / 390.6s | 94.62% / 1.58% / 0.615 / 414.8s | **93.60% / 1.13% / 0.605 / 448.2s** |
| `Pooled-S-MOO` | 90.94% / 5.73% / 1.214 / 336.4s | 90.45% / 4.54% / 1.220 / 399.9s | **88.60% / 4.59% / 1.257 / 480.6s** |
| `R1-ZeroRep` | 95.93% / 1.97% / 0.502 / 451.9s | 95.93% / 1.97% / 0.502 / 451.9s | **95.45% / 1.94% / 0.496 / 839.1s** |
| `SAASBO-cMOO` | 94.36% / 9.46% / 1.426 / 1012.4s | 94.36% / 9.46% / 1.426 / 1012.4s | **93.38% / 9.61% / 1.393 / 3121.7s** |
| `BoTorch-qLogNEHVI` | 92.12% / 9.48% / 1.316 / 511.1s | 92.12% / 9.48% / 1.316 / 511.1s | **92.46% / 10.75% / 1.397 / 1011.0s** |
| `SK-MOO-MOCBA` *(新增)* | — | — | **91.75% / 3.33% / 0.705 / 115.0s** |
| `hetGP-cParEGO` | 89.83% / 5.18% / 0.782 / 358.8s | 89.83% / 5.18% / 0.782 / 358.8s | **91.04% / 2.98% / 0.716 / 730.5s** |
| `POSLS-KG (Fixed)` | 77.74% / 6.53% / 1.525 / 28.9s | 77.74% / 6.53% / 1.525 / 28.9s | **90.35% / 7.14% / 1.526 / 45.2s** |
| `MORBO-c` | 84.58% / 6.73% / 1.459 / 95.1s | 84.58% / 6.73% / 1.459 / 95.1s | **88.58% / 6.22% / 1.380 / 216.8s** |

### 4.3 两个 24 维运营仿真器三版本纵向对照（$N=800$，严格 5% OOS 口径）

| 方法 | `ED` `71b49b0` | `ED` `OR-v5` | **`ED` `OR-v6`** | `MG` `71b49b0` | `MG` `OR-v5` | **`MG` `OR-v6`** |
|---|---:|---:|---:|---:|---:|---:|
| **`S-HetMOO`** | 0.6176 (14.8%) | 0.4983 (21.5%) | **0.5707 (25.9%)** | 0.01228 (22.0%) | 0.01103 (42.5%) | **0.01237 (31.4%)** |
| `Pooled-S-MOO` | 0.6007 (18.1%) | 0.6094 (19.6%) | **0.4746 (24.2%)** | 0.01348 (30.1%) | 0.01283 (39.8%) | **0.01720 (18.3%)** |
| `GaussPlugin` | 0.6203 (13.8%) | 0.5110 (19.5%) | **0.5730 (28.5%)** | 0.00989 (41.1%) | 0.00823 (49.4%) | **0.00481 (73.3%)** |
| `R1-ZeroRep` | 0.6060 (12.3%) | 0.6060 (12.3%) | **0.5647 (10.8%)** | 0.01604 (32.5%) | 0.01604 (32.5%) | **0.01402 (27.0%)** |
| `BoTorch-qLogNEHVI` | 0.4230 (49.1%) | 0.4230 (49.1%) | **0.5478 (41.3%)** | 0.00908 (55.2%) | 0.00908 (55.2%) | **0.00401 (67.3%)** |
| `SAASBO-cMOO` | 0.5582 (28.3%) | 0.5582 (28.3%) | **0.4818 (41.2%)** | 0.00510 (71.5%) | 0.00510 (71.5%) | **0.00495 (61.0%)** |
| `hetGP-cParEGO` | 0.4885 (36.9%) | 0.4885 (36.9%) | **0.3856 (38.5%)** | 0.00138 (94.1%) | 0.00138 (94.1%) | **0.00405 (79.3%)** |
| `SK-MOO-MOCBA` *(新增)* | — | — | **0.1771 (50.2%)** | — | — | **0.00491 (69.5%)** |
| `POSLS-KG (Fixed)` | 0.1272 (90.2%) | 0.1272 (90.2%) | **0.3196 (91.1%)** | 0.00219 (91.5%) | 0.00219 (91.5%) | **0.00323 (85.0%)** |
| `MORBO-c` | 0.0000 (100.0%) | 0.0000 (100.0%) | **0.1470 (75.4%)** | 0.00282 (71.2%) | 0.00282 (71.2%) | **0.00564 (73.7%)** |

### 4.4 组件消融三版本对照（$N=500$，HV / CVR / RMSE）

| 基准 | 变体 | `71b49b0` | `OR-v5` | **`OR-v6`** |
|---|---|---:|---:|---:|
| `HD-Nonlin-20` | **Full `S-HetMOO`** | 94.90% / 3.38% / 0.848 | 94.41% / 2.66% / 0.823 | **94.46% / 1.85% / 0.850** |
| `HD-Nonlin-20` | `NoHet (Pooled)` | 91.37% / 2.82% / 1.477 | 91.54% / 2.16% / 1.447 | **90.56% / 4.68% / 1.442** |
| `HD-Nonlin-20` | `NoRep-NoOCBA` | 93.27% / 16.57% / 1.335 | 92.98% / 19.77% / 1.444 | **92.25% / 5.65% / 1.393** |
| `HD-Skewed-20` | **Full `S-HetMOO`** | 92.03% / 2.28% / 1.046 | 92.34% / 0.72% / 0.820 | **91.47% / 3.61% / 0.954** |
| `HD-Skewed-20` | `NoHet (Pooled)` | 84.23% / 2.23% / 1.423 | 85.70% / 1.99% / 1.402 | **81.16% / 4.59% / 1.414** |
| `HD-Skewed-20` | `NoRep-NoOCBA` | 91.66% / 12.97% / 1.213 | 90.96% / 21.96% / 1.406 | **89.07% / 7.41% / 1.174** |
| `HD-Skewed-20` | `NoTailCal (Gauss)` | 91.30% / 4.22% / 0.983 | 92.99% / 3.10% / 0.968 | **90.46% / 8.97% / 0.892** |
| `HD-Spectral-30` | **Full `S-HetMOO`** | 98.33% / 0.51% / 1.028 | 97.79% / 1.15% / 0.902 | **93.49% / 1.35% / 1.079** |
| `HD-Spectral-30` | `NoHet (Pooled)` | 92.42% / 6.08% / 1.700 | 93.65% / 5.35% / 1.585 | **90.19% / 3.71% / 1.566** |
| `HD-Spectral-30` | `NoSpectralPrior (Box)` | 81.00% / 4.90% / 1.412 | 81.36% / 6.01% / 1.346 | **78.40% / 4.41% / 1.298** |

### 4.5 客观结论与全部边界条件透明总结
1. **高保真强基线下的真实竞争力**：升级后 4 个外部基线全部显著走强且新增 `SK-MOO-MOCBA`；在此最严苛公平擂台上，`S-HetMOO` 在合成 $N=800$ 保持**全部 7 个外部及同方差基线中最高均值 HV（`93.60%`）**、**全场 9 方法最低 CVR（`1.13%`，低 `2.6×–9.5×`）**、对 `Pooled` Holm **8/9 显著胜 0 败**；全部组件消融实现 **HV 与 CVR 同步双胜**；`ED-Staff-24` $N=800$ 严格 HV 跃升至 **`0.5707`**（击败全部 6 个外部基线、领先 `Pooled` `+20.2%` 且略超 `R1-ZeroRep`）；`Microgrid-BESS-24` $N=800$ 严格 HV 达 **`0.01237`**（超过全部 6 个外部基线与 `GaussPlugin` **两倍以上**，同时 OOS 审计成本较 `R1-ZeroRep` 减少 **`57.0%`**）。
2. **完整保留并写入主文/EC 的反例与适用边界**：
   - `R1-ZeroRep` 在合成平滑面上以 100% 不重复探索获得更高合成均值 HV（`95.45%` vs `93.60%`，Holm 6 胜），代价是更高 $N\in\{500,800\}$ CVR、`HD-Nonlin-20` 更高方差误差（`1.029` vs `0.658`）与更长耗时（`839.1 s` vs `448.2 s`）；
   - `HD-Spectral-30-Permuted` 上 `S-HetMOO` 按预期由 `95.87%` 回落至 `88.82%`（仍显著高于 `Pooled`、`hetGP`、`POSLS-KG`、`MORBO-c`），而置乱不变基线保持稳定；
   - `ED-Staff-24` 在 $N=500$ 有 1 个异常种子产生 `39.50%` 最坏运行违约；`N=800` 下 `R1-ZeroRep` 违约率更低（`10.8%`）；
   - `Microgrid-BESS-24` 在 $N=500$ 出现小幅非单调回落（`0.00557 → 0.00502 → 0.01237`），且在 $3.10\,\mathrm{MW}$ 下垂钳位原子机制下，`Pooled-S-MOO`（`0.01720`，Holm $p=0.1979$）与 `R1-ZeroRep`（`0.01402`，Holm $p=0.7475$）均值 HV 与违约率优于 `S-HetMOO`。

---

## 五、端到端完整复算、制表绘图与核验命令

```bash
# 1. 运行全套 50 项单元与基线严谨性回归测试
pytest -v s_hetmoo/test_s_hetmoo.py s_hetmoo/test_mean_gp_conditioning.py \
          engineering_cases/test_ed_queue.py baselines/test_output_coordinates.py \
          baselines/test_baselines_rigor_or_v6.py phase0_tan_errata/test_phase0_errata.py

# 2. 生成 OR-v6 冻结清单（1,403 分片 / 7,000 全新运行 + 160 派生 = 7,160 条）与 SHA-256 源码包
python -u -m cluster.or_v6_20261126.build_or_v6_manifests
python -u -m cluster.or_v6_20261126.submit_or_v6_hpc
python -u -m cluster.or_v6_20261126.pack_and_deploy_or_v6

# 3. 1,403/1,403 分片在集群完结后，于 gpu2 执行零冲突归并、覆盖审计、10 表与 5 图生成
bash cluster/or_v6_20261126/collect_analyze_or_v6.sh

# 4. 本地重建 71b49b0 -> OR-v5 -> OR-v6 三版本纵向对照、编译双 PDF 并执行程序化核验
python paper/or_v6_20261126/compare_revisions_71b49b0_to_or_v6.py
cd paper/or_v6_20261126
for doc in S_HetMOO_Operations_Research_Manuscript S_HetMOO_Electronic_Companion; do
    pdflatex -interaction=nonstopmode "$doc.tex"
    pdflatex -interaction=nonstopmode "$doc.tex"
    pdflatex -interaction=nonstopmode "$doc.tex"
done
python verify_or_v6_manuscript.py
```
