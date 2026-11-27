# S-HetMOO 项目全链路深度审计与根因诊断报告（基线算法、测试问题、解空间规模与未全面领先原因）

- **审计基准提交（Git HEAD）**：`8410fd2`（分支 `codex/shetmoo-stage3-20261124`，对应 `OR-v5` 成稿与完整 20-seed 结果目录 `results_or_v5_20261126/`）
- **审计日期**：2026-11-26
- **审计原则**：**100% 只读核查、零美化、零回避、零篡改代码或实验数据**。所有结论均附精确源码行号与独立现场实测证据，作为后续修订与投稿 *Operations Research*（OR）的可追溯档案。

---

## 目录

1. [第一部分：基线对比算法逐项文献溯源与代码实现精准性核查](#1-基线对比算法逐项文献溯源与代码实现精准性核查)
2. [第二部分：全部 12 个测试问题的代码实现、参数设置与正确性核查](#2-全部-12-个测试问题的代码实现参数设置与正确性核查)
3. [第三部分：维度、取值范围、解空间规模与充分性评估](#3-维度取值范围解空间规模与充分性评估)
4. [第四部分：当前结果未实现全面领先（含 ED-Staff-24 掉分）的五大深层根因诊断](#4-当前结果未实现全面领先含-ed-staff-24-掉分的五大深层根因诊断)
5. [第五部分：可追溯分级整改方案与决策建议（待审批，尚未修改源码）](#5-可追溯分级整改方案与决策建议待审批尚未修改源码)

---

## 1. 基线对比算法逐项文献溯源与代码实现精准性核查

### 1.1 总览表：当前 5 个外部文献基线 + 3 个内部对照的真实实现评级

> **核心结论（实话实说）**：当前 5 个外部基线**名义上均源自高水平已发表文献（或谭真原稿）**，但在代码实现层面，**至少有 3 个基线存在严重简化、关键机制缺失或实现 Bug（`MORBO-c`、`hetGP-cParEGO`、`Tan-GPR-KG-Fixed`）**，1 个基线被重度节流（`BoTorch-qLogNEHVI` 实际仅在 3%–16% 的步数上运行 `qLogNEHVI`），1 个基线做了大幅 MCMC 近似（`SAASBO-cMOO` 仅用 4 个后验抽样）。**以 *Operations Research* 顶刊审稿标准衡量，当前基线实现尚未达到“100%忠实于原文献且无可挑剔”的要求，存在被审稿人质疑“弱化/简化基线（strawman baselines）”的高风险。**

| 基线名称 | 对应发表文献 | 源码位置 | 实际实现与原文献的一致性 | 严重程度 | 核心问题摘要 |
|---|---|---|---|---|---|
| `MORBO-c` | Daulton et al. (2022, *UAI*) | `baselines/sota_baselines.py:719-929` | **严重偏离 + 实现 Bug** | 🔴 **严重缺陷** | 1) L800 用单次原始含噪观测 `Y_arr[:,2]` 而非 GP 均值锚定信赖域且不传 `log_p_feas`；2) 完全缺失信赖域缩至 `L_min` 后的**重启（restart）**与 Thompson Sampling。导致 `ED-Staff-24` 三预算 **60/60 全部 `HV5=0.0000`**。 |
| `hetGP-cParEGO` | Binois et al. (2018 *JCGS*; 2019 *Technometrics*) + Knowles (2006 *TEVC*) | `baselines/sota_baselines.py:936-1172` | **手写简化替代，非真正 `hetGP`** | 🔴 **严重简化** | 原版 `hetGP`/`hetGPy` 为 **ARD 各向异性长度尺度 + 联合惩罚 MLE（含单次点潜块金 GP）+ IMSPE 前瞻复制**；当前实现为**各向同性（isotropic）Matérn-5/2 + 4 点标量网格 + `step % 7 == 0` 粗糙复制**，高维下方差预测塌缩为常数，`Microgrid N=500` **0/20 可行**。 |
| `Tan-GPR-KG-Fixed` (`POSLS-KG (Fixed)`) | 谭真原稿（`POSLS-KG`） | `baselines/sota_baselines.py:374-587` vs `phase0_tan_errata/tan_gpr_kg.py` | **适配器简化 + 论文文字误述** | 🔴 **双重错误** | 1) **论文货不对板**：正文 `:61` 与附录 `ec_appendix_c_specs.tex:41` 误将其描述为 *"fixed-variance"*，而代码 L555–559 实际运行 **VEPM Eq.(9a)/(9b) 动态分区方差更新**；2) 相比 Phase 0 删掉了后验 Pareto 演化求解器与局部偏差 `zeta_x`。 |
| `BoTorch-qLogNEHVI` | Daulton et al. (2021 *NeurIPS*); Ament et al. (2023 *NeurIPS*) | `baselines/sota_baselines.py:130-368` | **强节流混合体** | 🟠 **明显偏离** | 底层 `SingleTaskGP`（ARD）实现规范，但 L297 硬截断 `if len(feas_idx) <= 45 and step % 5 == 0:`，仅在 **8.6%（N=300）至 <3%（N=800）** 步数上调用真实 `qLogNEHVI`，其余 83%–97% 运行确定性 plug-in 解析 EHVI；且未用 BoTorch 原生 `constraints=` 接口。 |
| `SAASBO-cMOO` | Eriksson & Jankowiak (2021, *UAI*) | `baselines/sota_baselines.py:1178-1442` | **核心真实，MCMC 大幅缩水** | 🟡 **近似受限** | 使用真实 BoTorch `SaasFullyBayesianSingleTaskGP` + Pyro NUTS，但把官方 `512/256/16`（16 draws）缩为 `64/32/8`（仅 **4 draws**）、每 80 步重采、160 点子采样、二阶矩匹配解析 EHVI。即便如此仍是外部最强竞争者。 |
| `Pooled-S-MOO` | 内部消融（同方差池化） | `s_hetmoo/optimizer.py` (`use_heteroscedastic=False`) | **精准对照** | 🟢 **准确** | 共享同一骨架、压缩子空间、三阶段预算与终局准入，仅强制 `rho=0`（池化常方差）。 |
| `R1-ZeroRep-S-HetMOO` | 内部反事实对照（`r=1` 残差方差） | `baselines/sota_baselines.py:594-712` | **精准对照（存在隐含准入不对称）** | 🟢 **准确（需注意机制差异）** | 严格 `r=1` 不复制，基于 LOO 残差拟合对数方差；因无重复点，既省下全部复制预算用于探索，也绕开了终局准入对 `n_i>=3` 的保守上偏保护与二项否决。 |
| `GaussPlugin-S-HetMOO` | 内部消融（无尾部分位数校准） | `s_hetmoo/optimizer.py` (`use_tail_calibration=False`) | **精准对照** | 🟢 **准确** | 仅关闭经验尾部分位数校准，固定 `q = 1.645`。 |

---

### 1.2 五个外部基线的逐行源码证据与现场诊断

#### (1) `MORBO-c`（`baselines/sota_baselines.py:719-929`）—— 存在致瘫性实现 Bug
- **原文献机制**（Daulton et al. 2022, UAI, *Multi-Objective Bayesian Optimization over High-Dimensional Search Spaces*）：维护多个并行局部信赖域，每个局部 GP 采用 Thompson Sampling 批量采样、基于 HVI 与**后验约束满足概率**选取信赖域中心，并在信赖域边长缩至 `L < L_min` 时**触发全局重启（restart）**以跳出局部陷阱/不可行区。
- **本代码的两处致命偏离**：
  1. **用原始单次含噪观测更新信赖域（L799–806）**：
     ```python
     sig3_est = max(float(np.std(Y_arr[:, 2])) * 0.25, 0.02) if step == 0 else last_sig3_global
     pfeas_arch = norm.cdf((self.problem.tau_e - Y_arr[:, 2] - self.z_crit * sig3_est) / max(sig3_est, 0.02))
     feas_arch = pfeas_arch >= 0.55
     cur_hv = compute_hv_2d(Y_arr[feas_arch, :2], self.problem.hv_ref) if np.any(feas_arch) else 0.0
     tr_bank.update_centers_and_radii(X_arr, Y_arr, pfeas_arch, cur_hv > prev_hv + 1e-4)
     ```
     这里完全没用 GP 后验均值 `m3`，且没传 `log_p_feas`，导致在初始可行率为 `0.0%` 的 `ED-Staff-24` 上，`pfeas_arch` 全部因数值下溢塌缩为 `0` 或由单日随机极小噪声支配，`cur_hv` 永远为 `0.0`，`hv_improved` 永远为 `False`。
  2. **完全没有信赖域重启（restart）**：`DiscreteTrustRegionBank` 在连续失败后将 `tr.length` 缩减到下界 `0.12`（`acquisition.py`），但 `MORBOcBaseline` 从不重启！在 `{4..14}^24` 网格上，半径 `0.5 * 0.12 * 10 = 0.6` 个整数格（每维最多挪动 ±1 名护士），4 个信赖域从第 ~20 步起永久锁死在初始不可行点周围直到 `N=800` 耗尽。
- **现场实测证据**（`diagnose_morbo_and_ties.py`, `ED-Staff-24, N=300, seed=6001`）：
  - 返回 `n_rec = 1`，唯一解 `sum(x) = 230`，真实 OOS 违约率 **`28.5%`**（目标 `<= 5%`），`q95_wait = 1.867 hr`（阈值 `0.75 hr`）。
  - 对应 `ed24_full_summary.csv`：`MORBO-c` 在 `N=300, 500, 800` 共 **60 次运行中 `HV5 = 0.0000`、`CVR5 = 100.0%`**。这并不是 MORBO 算法本身在 24 维排队问题上真的零可行，而是**代码缺少重启 + 原始观测锚定 Bug** 直接导致的。

#### (2) `hetGP-cParEGO`（`baselines/sota_baselines.py:936-1172`）—— 手写各向同性近似，不能代表官方 `hetGP`
- **原文献机制**（Binois, Gramacy & Ludkovski 2018, *JCGS*；Binois et al. 2019, *Technometrics*）：
  1. 均值 GP 与潜对数块金（log-nugget）GP 均支持 **ARD 各向异性核**（`d` 维独立长度尺度，能自动压制无关变量）；
  2. 通过 Woodbury 恒等式联合优化全部观测点（**包含单次观测点**）的惩罚联合极大似然（joint MLE），而不是只用 `n_i >= 2` 的纯重复点拟合独立两步方差 GP；
  3. 采用 **IMSPE（Integrated Mean Squared Prediction Error）** 闭式前瞻准则动态权衡探索与复制。
- **本代码的严重简化**：
  1. L1019–1020 与 L1044–1045 使用 **单一标量各向同性长度尺度** `_matern52_kernel(U, U, ls)`，且仅在 **4 个固定离散网格点** `[0.4, 0.8, 1.5, 3.0]*sqrt(d)`（方差）和 `[0.3, 0.6, 1.2, 2.5]*sqrt(d)`（均值）中选值；
  2. 在 `d=20..50` 的稀疏问题中，无关维主导了欧氏距离，各向同性核完全丧失分辨力；
  3. 复制机制退化为 L1088 的硬编码 `if step % 7 == 0:`。
- **现场实测证据**（`diagnose_morbo_and_ties.py`, `HD-Sparse-20, N=300, seed=4000`）：
  - 真实 `log(sigma_3^2)` 跨度为 `[-8.74, -1.72]`（跨度 7.02），本代码的各向同性 `hetGP-cParEGO` 预测范围严重塌缩至 **`[-5.85, -4.62]`**（跨度仅 1.23，RMSE = `1.140`）。
  - 在 `Microgrid-BESS-24` 上，`N=500` **20/20 全零（`HV5 = 0.0000`, `CVR5 = 100%`）**，`N=800` 仅 `0.00138`（`CVR5 = 94.1%`）。
- **环境核查**：官方 Python 移植包 **`hetGPy`（`pip install hetgpy`）**（O'Gara, Binois, Garnett & Hammond，底层 C++/Eigen）已公开发布在 PyPI，但当前本地环境尚未安装。

#### (3) `BoTorch-qLogNEHVI`（`baselines/sota_baselines.py:130-368`）—— 83%–97% 步数未运行 `qLogNEHVI`
- **正确之处**：底层使用真实 BoTorch `SingleTaskGP`（ARD Matérn-5/2）+ `Standardize(m=1)`，`test_output_coordinates.py` 已验证超参缓存输出坐标与反向变换一致。
- **关键偏离（L297）**：
  ```python
  if len(feas_idx) <= 45 and step % 5 == 0:
      # Direct BoTorch qLogNEHVI evaluation on top-24 discrete candidates
  ```
  1. 一旦可行历史点数超过 `45`（在 `HD-Sparse-20` 等问题约 `t=110` 即超过），直到 `N=800` 结束**永远不再调用 `qLogNoisyExpectedHypervolumeImprovement`**！
  2. 即使在 `len(feas_idx) <= 45` 时，也仅每 5 步调用一次且仅评估预筛出的 24 个候选点。
  3. 现场实测（`diagnose_morbo_and_ties.py`）：
     - `HD-Sparse-20 (N=300, s=4000)`：`qlog_attempts = 22 / 256`（仅 **8.6%** 步数；按同等规律到 `N=800` 仅占 **< 3%** 步数！）；
     - `ED-Staff-24 (N=300, s=6001)`：`qlog_attempts = 41 / 248`（仅 **16.5%** 步数）。
  4. 其余 83%–97% 步数运行的是确定性 plug-in 解析 EHVI × `pfeas_c`（用观测后验均值构成确定性 `pf_obs`，而非 NEHVI 的不确定前沿积分）；且未把机会约束以 `constraints=[...]` 传入 BoTorch 原生平滑对数约束 `qLogNEHVI`（Ament et al. 2023）。
  5. **名称透明度问题**：将其命名为 `BoTorch-qLogNEHVI` 容易让审稿人误以为每步都在跑官方 `qLogNEHVI`；要么取消 `len(feas_idx) <= 45` 截断并每步/高频运行真正的约束 `qLogNEHVI`（使用 `prune_baseline=True` + `cache_root=True`），要么必须改名并在文中如实披露调用比例。

#### (4) `SAASBO-cMOO`（`baselines/sota_baselines.py:1178-1442`）—— 真实 SAAS-GP，但 MCMC 抽样极少
- **正确之处**：调用真实 BoTorch `SaasFullyBayesianSingleTaskGP` 与 Pyro `fit_fully_bayesian_model_nuts`（半柯西马蹄稀疏先验），具备坐标相关性引导局部变异与混合均值/方差预测（L1309–1318）。
- **近似偏差**：
  - Eriksson & Jankowiak (2021, *UAI*) 与 BoTorch 官方默认 `warmup_steps=512, num_samples=256, thinning=16`（16 个后验抽样），且每步更新；
  - 本代码（L1202–1207）设为 `warmup_steps=64, num_samples=32, thinning=8`（仅 **4 个 MCMC 抽样**！）、`max_tree_depth=5`、`refit_mcmc_every=80`、`max_nuts_points=160` 子采样，且采集合并用二阶矩匹配高斯近似的解析 EHVI（非精确 MCMC 混合 NEHVI）。
  - 尽管做了如此强的计算压缩，`SAASBO-cMOO` 仍极其强悍（10 合成题 `N=800` 均值 `94.36%`，`ED-Staff-24 N=800` 达 `0.5582` 超过 `S-HetMOO` 的 `0.4983`，但合成题 CVR 达 `9.46%`、单次耗时 `1012s`）。这说明高维稀疏 ARD 先验在均值拟合上非常有效，但需坦诚披露其 MCMC 配置并在可能时提升至 `num_samples=64..128`（至少 8–16 draws）以防审稿人质疑 MCMC 未收敛。

#### (5) `Tan-GPR-KG-Fixed` / `POSLS-KG (Fixed)`（`baselines/sota_baselines.py:374-587`）—— 论文误写 + 适配器简化
- **严重论文文字错误（货不对板！）**：
  - 主文 `paper/or_v5_20261126/S_HetMOO_Operations_Research_Manuscript.tex:61` 写：*"`POSLS-KG (Fixed)` (a fixed-variance knowledge-gradient adaptation of Tan's parametric-belief method)"*；
  - 附录 `paper/or_v5_20261126/ec_appendix_c_specs.tex:41` 写：*"`Tan-GPR-KG-Fixed` adapts a parametric-belief knowledge-gradient policy with fixed variance scale."*
  - **事实核查**：源码 `sota_baselines.py:555-559` **并非固定方差！**它实际运行了谭真原稿的 **VEPM Eq. (9a)/(9b) 递推样本/分区方差更新**：
    ```python
    th = float(np.dot(phi, b[i][: self.p_dim]) + b[i][self.p_dim + idx])
    lam_new = (lem_s[i][idx] * (s0 + t_prev) + (float(y[i]) - th) ** 2) / (s0 + t_prev + 1.0)
    lem_s[i][idx] = max(float(lam_new), 1e-8)
    lem_part[i][pk] = float(np.mean([lem_s[i][j] for j in part_members[pk]]))
    ```
    名称后缀 `Fixed` 的原始含义是“Phase 0 勘误修复版（errata-fixed）”，后续撰写论文时误读为“固定方差（fixed-variance）”！这是必须立即纠正的文码不一致错误。
- **适配器相对 `phase0_tan_errata/tan_gpr_kg.py` 的简化**：
  1. 删除了原版的后验 Pareto 演化求解器 `solve_posterior_pareto`（`ea_pop=80, ea_gen=45`），替换为单次随机候选池 `120 LHD + 80 mutations`（L457–468）；
  2. 候选生成（L460）与终局推荐（L563）仅调用 `pred_param`（多项式趋势项），**丢弃了已学得的局部随机偏差项 `zeta_x = b[i][p_dim + idx]`**；
  3. 在 `d=50, N=300` 时，`n0 = min(max(p_dim+5, 30), int(0.30*300)) = 90 < p_dim = 101`（线性+二次主效应共 `2d+1 = 101` 维），初始最小二乘处于欠定状态（仅靠岭正则勉强求逆）。

---

### 1.3 最相关近邻发表文献核查（当前实验缺失的高相关对比算法）

面向 *Operations Research* 仿真优化领域（Simulation Optimization / Heteroscedastic Multi-Objective BO），当前最直接的近邻发表文献及对应缺口如下：

1. **Rojas-Gonzalez, Jalali & Van Nieuwenhuyse (2020, *European Journal of Operational Research*, 284(1): 212–226)** — *A multiobjective stochastic simulation optimization algorithm*（以及最新后续 **Rojas-Gonzalez, Branke & Van Nieuwenhuyse 2025, *EJOR*, 322(2): 599–614**, *Bi-objective ranking and selection using stochastic kriging*）
   - **相关性评级：★★★★★（OR 领域最直接近邻！）**
   - 该工作直接采用 **Stochastic Kriging（异方差噪声建模）+ 多目标 Infill + MOCBA/R&S 复制分配** 解决异方差多目标仿真优化问题，与本文的三阶段结构最接近。
   - **当前缺口**：`bibliography_or_v5.tex` 仅引用了同一团队的 2020 *COR* 综述（`RojasGonzalez2020`），**既未引用 2020/2025 *EJOR* 算法论文，也未将其（扩展至机会约束后的 SK-MOO-MOCBA）纳入基线对比**。审稿人极高概率会问“为何未与 Rojas-Gonzalez et al. (2020 EJOR) 对比？”
2. **官方 `hetGPy` / `hetGP`（Binois et al. 2018 *JCGS*; 2019 *Technometrics*）+ 约束 EHVI/ParEGO**
   - **相关性评级：★★★★★（统计/计算机实验领域异方差 GP 金标准）**
   - 应替换为真正的 ARD `hetGPy`（联合惩罚 MLE + 潜块金 GP + IMSPE 或边界不确定复制），而非手写 4 点网格各向同性 GP。
3. **带重启与 GP 后验约束的真 `MORBO`（Daulton et al. 2022 *UAI*）或 `SCBO`（Eriksson & Poloczek 2021 *AISTATS*）与 `CASMOPOLITAN`（Wan et al. 2021 *ICML*）**
   - **相关性评级：★★★★☆（高维/离散信赖域 BO 金标准）**
   - 当前 `MORBO-c` 因无重启与原始观测 Bug 失真；`CASMOPOLITAN`（已在第 2 节引用）专为高维离散空间设计，比连续版 MORBO 更贴合本文的整数格点设定。
4. **无截断 BoTorch 原生约束 `qLogNEHVI`（Daulton et al. 2021 *NeurIPS*; Ament et al. 2023 *NeurIPS*）**
   - **相关性评级：★★★★★（现代多目标 BO 工业界与学术界默认标杆）**
   - 应移除 `len(feas_idx) <= 45` 的硬截断，使用原生 `constraints=` 参数（将 `tau_e - (mu3 + z*sig3)` 作为约束通道）高频运行。

---

## 2. 全部 12 个测试问题的代码实现、参数设置与正确性核查

我们逐行审计了 `benchmarks/synthetic_suite.py`（512 行）、`engineering_cases/ed_staffing_24.py`（251 行）、`engineering_cases/microgrid_bess_24.py`（264 行）、`data/download_caiso_2024.py` 与 `data/caiso_2024/PROVENANCE_AND_CHECKSUMS.json`，并运行了独立的数值验证脚本 `audit_benchmarks_and_tables.py` 与方差比探针。

### 2.1 已确认 100% 正确的核心模块
- **合成基准目标/约束/噪声公式本身无逻辑 Bug**：
  - `Het-RZDT1`、`Het-RZDT2`、`Het-RZDT5-Smooth` 的目标、机会约束与乘性异方差公式与 `reference_front()` 解析/枚举网格匹配。
  - `HD-Sparse-20`、`HD-Sparse-50`、`HD-Nonlin-20`、`HD-Skewed-20`、`Homo-Null-20` 的解析参考前沿经更宽范围随机扰动交叉检验，**误差 `diff = 0.000000`**（确为严格全局最优前沿）。
  - `HD-Skewed-20` 的右偏标准化指数噪声 `eps_3 = Exp(1) - 1`（零均值、单位方差、95% 分位数 `q_0.95 = -ln(0.05) - 1 = 1.99573`）实现完全正确。
  - `HD-Spectral-30-Permuted` 使用固定随机种子置换同一底层问题，确保真前沿 HV 与 `HD-Spectral-30` 严格一致。
- **`ED-Staff-24` 离散事件排队仿真器物理逻辑正确**：
  - 非平稳 $M_t/G/s_t$ 排队仿真器包含 4 小时周期预热、对数正态日需求波动 $\xi_d$（$\mathbb{E}[\xi_d]=1$）、对数正态服务时间（均值 21.6 分钟，CV=0.65）、严格非回退（non-rewinding）换班机制；`test_ed_queue.py` 验证单调性与守恒律通过。
  - 优化采用单调保序变换 $Y_3 = \log(W_{90} + 0.05) \le \log(0.80)$，而独立 OOS 审计在原始物理域直接统计 $\mathbb{I}\{W_{90} > 0.75\text{ hr}\}$（1,000 独立仿真日），事件完全等价，无数据泄漏。
- **`Microgrid-BESS-24` 数据溯源与物理约束正确**：
  - 基于真实 2024 全年 CAISO 小时数据（366 天 / 8,784 小时，SHA-256 校验通过，缺失插值仅 0.18%）；
  - 严格隔离偶日（183 天）用于优化、奇日（183 天）用于独立 OOS 评估；SOC 上下界、充放电功率限制（1.50 MW / 4.5 MWh）、效率损耗与逆变器 3.10 MW 下垂削峰能量守恒均无错误。

### 2.2 核查暴露出的 6 项真实问题/参数瑕疵

1. **🔴 `HD-Spectral-30` 与 `-Permuted` 的 `reference_front()` 宽松 2.12%（`benchmarks/synthetic_suite.py:341`）**：
   - 当前代码用 `12,000` 次受限 DCT 系数抽样估算参考前沿，得 `trueHV = 1.426070`。
   - 我们独立实测：仅用 `100,000` 次稍宽系数抽样即可达到 **`trueHV = 1.456265`（比代码内置分母高出 +2.12%！）**。
   - **直接后果**：导致 `R1-ZeroRep` 在 `HD-Spectral-30 (N=800)` 上出现均值 **`99.94% ± 0.89%`**（大量单次运行的相对 HV 超过 `100%`！），`S-HetMOO` 也虚高约 2.1%（实际约 `96.9%` 而非 `99.04%`）。虽然同题所有算法共用同一分母不影响 Wilcoxon 相对排序，但相对 HV 超过 100% 在 OR 审稿中极易被质疑真前沿构造不严谨。
2. **🟠 `HD-Skewed-20` 与 `HD-Sparse-20` 的真实 Pareto 前沿完全重合（`|PF| = 15, trueHV = 1.230026` 逐位相等）**：
   - 虽然 `HD-Skewed-20` 把噪声改为 `Exp(1)-1`（`q_0.95 = 1.996` vs 高斯 `1.645`），但在最优方差坐标 `x5=0, x6=10` 处 `sigma_3(x) ≈ 0.034`，导致 `(1.996 - 1.645) * 0.034 = 0.012`，不足以翻转网格步长下的任何最优点！
   - 因此，偏态惩罚仅作用于 `x5, x6` 次优的高方差点（依然能测试 `NoTailCal` 导致的 CVR 暴涨：`0.72% → 3.10%`），但最优解集本身未因偏态发生位移。
3. **🟠 `ED-Staff-24` 的 `log(W_90 + 0.05)` 变换将约束异方差比从 `13.0×` 压缩到 `4.5×`（实测验证）**：
   - 我们在 100 个随机排班 × 60 独立日上实测：原始物理等待时间 `W_90` 的条件方差 95/5 分位比高达 **`13.0×`**（属于显著异方差排队系统）；
   - 但 `ed_staffing_24.py` 为了正态化将 `Y_3 = log(W_90 + 0.05)` 传入优化器，**对数变换本身就是方差稳定化变换（variance-stabilizing transformation）**，把 `Y_3` 的 95/5 方差比大幅压扁至 **`4.5×`**（300 随机点下仅 `3.7×`）！
   - **直接后果**：进入代理模型的 `Y_3` 几乎变成弱异方差/近同方差，导致 `S-HetMOO` 的 Bonferroni 检验在 `ED-Staff-24` 上有 **~86% 的运行将 `rho3` 收缩回 `0.0`**（`rho3_mean = 0.096–0.140`），从根源上限制了异方差方差模型在该案例上相对 `Pooled-S-MOO` 的优势空间。
4. **🟡 EC 表 C.1（`ec_appendix_c_specs.tex:21-30`）中的 `Var. Ratio` 存在 MC 随机抖动**：
   - 方差函数完全相同的两对题目报告了明显不同的方差比：`HD-Sparse-20 (188.7)` vs `HD-Skewed-20 (160.8)`；`HD-Spectral-30 (136.1)` vs `HD-Spectral-30-Permuted (120.1)`。原因是用未统一或较小的随机样本估计 98/2 分位比，应改为固定大样本/解析公式确保数学一致性。
5. **🟡 `Microgrid-BESS-24` 参考点 `hv_ref = (1.30, 1.15)` 导致可行 HV 盒子极窄**：
   - 300 随机方案中 `f1 ∈ [1.070, 1.521]`, `f2 ∈ [0.832, 1.128]`，严格可行方案的绝对 HV 仅约 `0.008–0.016`，`std ≈ mean`（信噪比低），单点能否过 5% 阈值就会造成 HV 从 `0.02` 直接跌到 `0.00`，使 20-seed 检验统计功效大幅下降。
6. **🟡 代码注释与附录参数文档存在 4 处陈旧/不一致（不影响运算，但必须清理防审稿抽查）**：
   - `engineering_cases/ed_staffing_24.py:7, 192-194`：注释仍写 `{2..12}^24`（实际代码为 `{4..14}^24`）；
   - `engineering_cases/microgrid_bess_24.py:154`：注释写 `0.50 MW` 下垂裕度（实际代码 L157 为 `min(..., 0.90)` 且上限 `-1.50 MW`）；
   - `paper/or_v5_20261126/ec_appendix_a_algorithms.tex:35`：写 Christoffel 杠杆岭参数 $\lambda_0 = 0.10$（实际代码 `s_hetmoo/skeleton.py:207` 为 `ridge = 0.25`）；
   - `experiments/run_ablations_sensitivity.py:39`：配置标签写 `19/69/12`（实际默认配置与正文为 `17/73/10`）。

---

## 3. 维度、取值范围、解空间规模与充分性评估

### 3.1 全部 12 个测试问题完整规格总表（程序精确验证）

| ID | 测试问题 | 维度 $d$ | 每维整数取值范围 | 离散解空间规模 $\|\mathcal{X}\|$ | $\log_{10}\|\mathcal{X}\|$ | 有效活跃维 ($s_\mu / s_\sigma$) | 真实 $\|\mathrm{PF}\|$ | 随机严格可行率 | 约束方差比 (98/2 或 95/5) | 解空间规模评估 |
|---|---|---:|---|---:|---:|---|---:|---:|---:|---|
| P1 | `Het-RZDT1` | 5 | $\{0,\dots,100\}^5$ | $101^5 \approx 1.05\times 10^{10}$ | 10.0 | 5 / 2 | 26 | 21.5% | 35.1× (极值 66.7×) | 低维大网格（合适） |
| P2 | `Het-RZDT2` | 5 | $\{0,\dots,100\}^5$ | $101^5 \approx 1.05\times 10^{10}$ | 10.0 | 5 / 2 | 28 | 21.9% | 67.4× (极值 145.5×) | 低维大网格（合适） |
| P3 | `Het-RZDT5-Smooth` | 5 | $x_0\in[0,30],\, x_{1..4}\in[0,5]$ | $31\times 6^4 = 40{,}176$ | **4.6** | 5 / 2 | 15 | 46.7% | 95.6× (极值 181.3×) | **偏小，已饱和（全员 98–100%）** |
| P4 | `HD-Sparse-20` | 20 | $\{0,\dots,10\}^{20}$ | $11^{20} \approx 6.73\times 10^{20}$ | 20.8 | 5 (+弱尾) / 4 | 15 | 41.1% | 170.9× (极值 1572×) | 空间大，但有效前沿维偏低 |
| P5 | `HD-Sparse-50` | 50 | $\{0,\dots,10\}^{50}$ | $11^{50} \approx 1.17\times 10^{52}$ | 52.1 | 6 (+弱尾) / 4 | 13 | 39.6% | 190.7× (极值 1939×) | 空间极大，有效前沿维偏低 |
| P6 | `HD-Nonlin-20` | 20 | $\{0,\dots,10\}^{20}$ | $11^{20} \approx 6.73\times 10^{20}$ | 20.8 | 5 (+弱尾) / 4 | 12 | 45.5% | 235.1× (极值 2981×) | 空间大，强非线性均值挑战 $r=1$ |
| P7 | `HD-Spectral-30` | 30 | $\{0,\dots,10\}^{30}$ | $11^{30} \approx 1.74\times 10^{31}$ | 31.2 | DCT 5 模态 + 全维高频 | 347* | 63.3% | 112.5× (极值 2885×) | 空间极大，全维耦合（参考前沿松 2.1%） |
| P8 | `HD-Spectral-30-Permuted` | 30 | $\{0,\dots,10\}^{30}$ | $11^{30} \approx 1.74\times 10^{31}$ | 31.2 | 同 P7（坐标乱序） | 347* | 63.5% | 132.6× (极值 6463×) | 空间极大，负对照设计良好 |
| P9 | `HD-Skewed-20` | 20 | $\{0,\dots,10\}^{20}$ | $11^{20} \approx 6.73\times 10^{20}$ | 20.8 | 同 P4（偏态噪声） | 15 | 38.6% | 174.2× (极值 1604×) | 空间大，但真 PF 与 P4 完全重合 |
| P10 | `Homo-Null-20` | 20 | $\{0,\dots,10\}^{20}$ | $11^{20} \approx 6.73\times 10^{20}$ | 20.8 | 5 (+弱尾) / 0 | 14 | 39.6% | 1.0× (常方差) | 空间大，同方差零检验设计良好 |
| C1 | `ED-Staff-24` | 24 | $\{4,\dots,14\}^{24}$ | $11^{24} \approx 9.85\times 10^{24}$ | 25.0 | **全 24 维耦合** | 未知 | **0.0%** ($\le 10\%$: 1.5%) | 原始 13.0× → 对数后 **4.5×** | **空间极大、可行域极难（OR 级）** |
| C2 | `Microgrid-BESS-24` | 24 | $\{0,\dots,10\}^{24}$ (`[-1,1]` MW) | $11^{24} \approx 9.85\times 10^{24}$ | 25.0 | **全 24 维耦合** | 未知 | 17.0% ($\le 10\%$: 42.5%) | 9.7× (3.10 MW 限幅) | **空间极大、真实数据驱动（OR 级）** |

*\*注：P7/P8 的 `|PF| = 347` 来自代码内 12,000 次 DCT 抽样近似，并非精确全枚举。*

### 3.2 解空间是否足够大？—— 客观诊断

1. **名义离散解空间规模完全足够（甚至超过同类 OR 仿真优化论文）**：
   - 典型离散仿真优化文献（如 COMPASS / GMIA / MO-COMPASS / 谭真原稿）测试维度多为 $d \in [2, 10]$，网格规模 $10^4$–$10^{10}$。
   - 本文高维合成题达到 $d=20, 30, 50$（$|\mathcal{X}| = 10^{20.8}$–$10^{52.1}$），两个工程仿真达到 $d=24$（$|\mathcal{X}| \approx 9.85 \times 10^{24}$），且 `ED-Staff-24` 随机解严格可行率为 **`0.0%`**（10% 容忍可行率仅 `1.5%`），对 300–800 次仿真预算的有限预算算法而言**极具挑战性**。
2. **两个需要注意的结构性短板（可能被审稿人指出）**：
   - **`Het-RZDT5-Smooth`（`40,176`）过小且饱和**：在 300–800 次评估下，连 `MORBO-c` 和 `hetGP-cParEGO` 都达到 `99.7%–100.0%`，缺乏区分度。应明确说明其仅为与前人低维基准的衔接桥（lineage bridge），不应靠它计入主胜率。
   - **`HD-Sparse-20/50`、`HD-Skewed-20`、`HD-Nonlin-20` 的有效 Pareto 维度偏低且“降方差无目标代价”**：在这 4 题中，Pareto 权衡几乎只沿 `u0`（1 维）展开，且最小化方差维 `(u5, u6)` **完全不牺牲目标 $f_1, f_2$**。如果未来增补测试题，增加 1 道“**方差维与目标维存在冲突（mean–variance trade-off，降低波动必须付出成本代价）**”且有效维度 $s_\mu \ge 8$ 的高维算例，说服力将大幅提升。

---

## 4. 当前结果未实现全面领先（含 `ED-Staff-24` 掉分）的五大深层根因诊断

### 4.1 现状盘点（`OR-v5` 20-seed 客观事实）

在 `OR-v5`（`8410fd2`）中，`S-HetMOO` 确实在**综合可行性控制（合成 `N=800` 平均 CVR = `1.58%`，为全场最低，比 `BoTorch 9.48%` 和 `SAASBO 9.46%` 低约 6 倍）**和**对同方差 `Pooled-S-MOO` 的合成题对比（9 个异方差题中 8 胜 0 负，Holm $p \le 0.031$）**上表现稳健，但并未在所有指标与场景全面领先：
- **合成题 `N=800` HV 均分**：`R1-ZeroRep` (`95.93%`) > `S-HetMOO` (`94.62%`) ≈ `SAASBO-cMOO` (`94.36%`) > `BoTorch-qLogNEHVI` (`92.12%`) > `Pooled-S-MOO` (`90.45%`)；对 `R1-ZeroRep` 为 **0 胜 5 负**，对 `SAASBO` 为 **3 胜 2 负**（负于 `Permuted` 与 `Homo-Null`），对 `BoTorch` 为 **4 胜 1 负**（负于 `Permuted`）。
- **`ED-Staff-24` 严格 5% OOS HV**：相比 `71b49b0`（`N=500: 0.5212`, `N=800: 0.6176`），`OR-v5` 明显跌至 **`N=500: 0.4167`、`N=800: 0.4983`**（`N=800` 排第 5，落后于 `Pooled 0.6094`、`R1-ZeroRep 0.6060`、`SAASBO 0.5582`、`GaussPlugin 0.5110`）。
- **`Microgrid-BESS-24` 严格 5% OOS HV**：`N=800` `S-HetMOO` 为 `0.01103`（CVR `42.5%`），落后于 `R1-ZeroRep` (`0.01604`, CVR `32.5%`) 与 `Pooled` (`0.01283`, CVR `39.8%`)。

通过精准的源码追踪与控制变量现场诊断实验，我们锁定了 **5 个 100% 证实的深层根因**：

---

### 4.2 根因 1（核心代码 Bug！）：`F1` 触发了 `surrogate.py` 中隐藏的“非重筛步篡改子空间 `active_coord_dims`” Bug，直接导致 `ED-Staff-24` 掉分！

这是本次审计最重大的发现！
1. **Bug 精确位置**：`s_hetmoo/surrogate.py:886-932` 与 `1025-1027`（`_fit_mean_models(..., rescreen=False)`）：
   - 在 `OR-v5` 中，为响应 GPT-6 审阅意见，我们启用了 `F1` 修复——在 `fit()` 的 Pass 2 更新方差状态后，**每一步**都调用 Pass 3：`_fit_mean_models(X, n_arr, Y, rescreen=False)` 以同步均值 GP 后验。
   - **然而 `_fit_mean_models` 内部存在隐藏缺陷**：即便 `rescreen=False`（此时 L1025–1027 **不会重新优化核超参数 `(tau2, lengthscale)`**），L886–932 依然用刚刚更新的 `vm.beta` 和 `vm.shrinkage_rho` 重新排序 `active_groups_score`，并**直接覆盖 `self.active_coord_dims` 和残差 GP 的输入矩阵 `Z_train`**！
   - 结果导致：**旧的 `(tau2, ls)` 被强行套用到了一个已经换过坐标维度的 `Z_train` 子空间上！**
2. **现场探针监测证实（`task-4857`）**：
   - 在 `ED-Staff-24 (N=300, seed=6001)` 的 `213` 次 `rescreen=False` 调用中，**`active_coord_dims` 被非法篡改了 26 次**！原因是通道 1（未取对数的 `mean_wait`）高度异方差（平均 `rho1 = 0.867`，92% 步数 `>0.1`），每次微调都改写 `active_groups_score`，连带搅乱了通道 2（`log_p90_wait`，本身 `rho2 = 0.000`）的 `Z_train`！
   - 在 `Microgrid-BESS-24 (N=300, seed=7001)` 的 `216` 次 `rescreen=False` 调用中，**`active_coord_dims` 也被非法篡改了 12 次**（受 `ch2` `rho2 = 0.944` 驱动）。
3. **2×2 控制变量因果复现实验（`task-4775` + `task-4933`，`ED-Staff-24, N=500`）**：

| 实验配置 | `seed=6001` (`HV5 / CVR5 / tau2_m3`) | `seed=6002` (`HV5 / CVR5 / tau2_m3`) | `seed=6003` (`HV5 / CVR5 / tau2_m3`) | 机制解释 |
|---|---|---|---|---|
| `71b49b0`（`F1=OFF`，旧版每 12 步才触发 Pass-3） | `0.6904 / 0.00 / 0.0385` | `0.6291 / 0.20 / 0.0332` | `0.5472 / 0.60 / 0.1226` | 3 种子均值 `0.6222`；虽未每步同步，但很少触发子空间漂移 |
| `OR-v5`（`F1=ON`，**含非重筛步篡改子空间 Bug**） | `0.6603 / 0.10 / 0.1815` | **`0.0000 / 1.00 / 0.2096`（6.3× 暴涨！）** | `0.6401 / 0.00 / 0.0651` | 3 种子均值骤降至 `0.4335`；`s=6002` 因 `Z_train` 漂移致 `tau2_m3` 暴涨并全军覆没 |
| **`F1=ON` + 仅冻结非重筛步 `active_coord_dims`** | `0.5501 / 0.36 / 0.0433` | **`0.6500 / 0.20 / 0.0408`（完全恢复！）** | `0.6298 / 0.00 / 0.0000` | **3 种子均值回升至 `0.6099`（+0.1764）、`CVR5` 降至 `0.186`（优于 `71b49b0` 的 `0.267`）**；保持 F1 完全同步，仅修掉子空间漂移，`tau2_m3` 立刻全部回归正常 |
| `Pooled-S-MOO`（`OR-v5`，全通道 `rho=0`） | `0.7129 / 0.15 / 0.1610` | `0.5378 / 0.00 / 0.0000` | `0.6952 / 0.03 / 0.0308` | 3 种子均值 `0.6486`；因全通道 `rho=0`，**天然免疫通道 1 触发的子空间漂移 Bug**！ |

> **一句话总结**：`ED-Staff-24` 从 `0.6176` 掉到 `0.4983`，**不是“均值-方差同步本身不好”，而是同步（F1）暴露并放大了 `_fit_mean_models(..., rescreen=False)` 非法篡改 `active_coord_dims` 的代码 Bug**；叠加对数变换将 `ED-Staff-24` 约束方差比压扁至 `4.5×`（86% 运行 `rho3=0`），才使得天然免疫该 Bug 的 `Pooled-S-MOO` 反超 `S-HetMOO`。

---

### 4.3 根因 2（重大输出后处理缺陷！）：压缩子空间导致的推荐集“精确并列膨胀”（`|A|` 高达 404–467）

- **代码定位**：`phase0_tan_errata/problems.py:150` 的 `pareto_nondominated_mask` 保留所有目标精确并列点（`f2 <= min_f2_curr + tol`），且 `s_hetmoo/optimizer.py:259` 直接原样返回全部并列点。
- **物理机制**：在 `S-HetMOO`、`Pooled-S-MOO` 与 `R1-ZeroRep` 中，均值代理仅依赖 `<= 8` 个活跃维；只要两个不同设计在活跃维取值相同、在其余非活跃维取值不同，其预测均值 `(mu1, mu2)` 就**逐位完全相等**！
- **现场证据（`task-4857` + `synthetic_recommendations.csv`）**：
  - `HD-Sparse-20 (N=500, s=4000)` 上，`S-HetMOO` 返回了 **`n_rec = 50`** 个推荐解，但其中**唯一预测 `(mu1, mu2)` 仅 7 个**！
  - 在真前沿仅 12–15 个点的合成题（`N=800`）中，`R1-ZeroRep` 最多返回 **467** 个解（`HD-Sparse-50` 均数 155.9），`Pooled-S-MOO` 最多返回 **457** 个解（`HD-Nonlin-20` 均数 232.1），`S-HetMOO` 最多返回 **404** 个解（`Homo-Null-20` 均数 103.7）！而全维 ARD 的 `BoTorch`/`SAASBO` 仅返回 25–45 个解。
  - 在 `Microgrid-BESS-24 (N=800)` 上，同样出现 `R1-ZeroRep` 平均返回 **`36.45`** 个解、`Pooled` 返回 **`28.45`** 个解，显著多于 `S-HetMOO` 的 **`16.50`** 个解（在 `N=500` 甚至为 `14.8` vs `4.25`）。由于严格 HV 对集合取并集最大包络，返回解数量越多（广撒网），只要其中有若干点过 5% 线，OOS HV 就会被显著抬高。
- **严谨性警示**：在 13 点真前沿问题上推荐 400+ 个活跃维完全重复的解，既不符合运筹学决策者需要精简 Pareto 推荐集的实践要求，也会在对比全维 GP 基线（仅返回 25–35 解）时引入不公平的集合基数红利。**必须在 `_recommend_final_front` 中对预测目标等价类（精确并列）去重，每个并列等价类仅保留 `p_feas` 与 `n_obs` 最高的唯一代表解！**

---

### 4.4 根因 3：为何合成题 HV 略输给 `R1-ZeroRep`（`94.62%` vs `95.93%`），且 `Homo-Null-20` 出现 `s2_rep_max = 292`？

三大机制共同作用：
1. **探索预算税（约 25%–30% 预算用于重复）**：在 `N=800` 下，`S-HetMOO` 平均消耗 `200–250` 次评估用于重复（Stage-1 额外 44 次 + Stage-2 自适应重复 23–65 次 + Stage-3 确认 80 次，仅探索约 `550–620` 个唯一设计点）；而 `R1-ZeroRep` 将 **100%（800/800）** 全部投入空间探索。在均值曲面平滑的高维合成题上，LOO 残差方差（`R1-ZeroRep`）能以零重复代价粗略拟合方差，从而靠额外 200+ 个新设计点拿到更高 HV。
2. **Stage-2 探索 vs 复制采集函数的尺度失衡与常方差误触发（`s_hetmoo/acquisition.py:505-523`）**：
   - L506 硬编码 `frac_eta_red = 0.35`（当 `n_obs == 1`），**即使在 `rho3 = 0`（已判定同方差）时依然奖励对单点的复制**！
   - L516 将已有 Pareto 点的**静态移除 HV 损失** `marginal_hv`（典型量级 `0.01–0.05`）直接与未观测候选点的**增量期望改进** `ehvi_new`（后期收缩至 `1e-4`–`1e-3`）比大小！导致搜索后期一旦某已有前沿点处于灰区，复制得分必然压倒所有新点探索。
   - **实测证据（`shetmoo_saved_allocation.csv:31`）**：在纯同方差零对照题 `Homo-Null-20 (N=800)` 上，`S-HetMOO` 平均竟花了 `56.55` 次 Stage-2 重复，**最高单个种子高达 `292` 次**（占全部 Stage-2 预算的 48%！），白白浪费了大量探索预算。
3. **终局准入的双重保守非对称（`s_hetmoo/optimizer.py:136-176, 237-240`）**：
   - `S-HetMOO` 对重复点（`n_i >= 3`）施加单边上偏保护 `max(mu_obs, mu_blend)` 和 `max(sig2_surr, sig2_blend)` + Cauchy-Schwarz 方差上界 + 二项否决（`p_binom >= 0.30`），且当存在已验证重复点时将未复制单点的门槛提高到 `0.85`；
   - `R1-ZeroRep` 因为处处 `n_i = 1`，`w_emp = 0`，既无单边上偏、又无二项否决、门槛仅为 `0.72`！
   - **真实权衡**：这正是 `S-HetMOO` 换取更强安全边界的代价——合成题平均 CVR `1.58%` 低于 `R1-ZeroRep` (`1.97%`)，且在 `ED-Staff-24 (N=800)` 上最坏违约 `wMax = 11.9%` 远优于 `R1-ZeroRep` (`33.7%`)，在 `HD-Nonlin-20 (N=500)` 消融中 `NoRep-NoOCBA` 的 CVR 暴涨 **7.4×**（`2.66% → 19.77%`）、`HD-Skewed-20` 暴涨 **30.5×**（`0.72% → 21.96%`）。

---

### 4.5 根因 4：`Microgrid-BESS-24` 物理限幅导致的独特统计结构

- 逆变器在 `3.10 MW` 处实施硬削峰（下垂控制），导致安全方案的日峰值在 `3.10 MW` 形成点质量堆积，而超限方案则呈现右尾突刺（条件方差比 `9.7×`）。
- 在该案例上：`S-HetMOO` 的 Stage-2 自适应重复几乎从不触发（`shetmoo_saved_allocation.csv:35-37` 显示 `N=300/500/800` 均值仅 `0.85 / 1.70 / 1.40` 次），但仍固定付出 Stage-1（44 次）与 Stage-3（29–76 次）复制税；同时学得 `rho3 ≈ 0.45` 后，高斯-埃尔米特积分叠加 `var_eta3` 认知惩罚 + `cal_q ≈ 1.90` + 非重筛步 `active_coord_dims` 漂移（12 次），使终局返回集合缩小（`N=500` 时 `|A|=4.25` vs `Pooled 14.8`），从而在窄 HV 盒子上均值略低于 `Pooled` 与 `R1-ZeroRep`。

---

### 4.6 根因 5：结构边界题（`HD-Spectral-30-Permuted` 与 `Homo-Null-20`）的合理非领先

- **`HD-Spectral-30-Permuted`**：该题是**故意打乱坐标顺序的对抗性负对照**，用于检验 DCT 谱先验失效时的退化行为。`BoTorch` 与 `SAASBO` 采用置换不变的全维 ARD 核，在此题领先 `S-HetMOO`（`93.4% / 94.1%` vs `91.4%`）是**完全符合理论预期的健康结果**。
- **`Homo-Null-20`**：该题是**常方差零假设检验题**（$\sigma_3 \equiv 0.08$）。无异方差可利用时，`S-HetMOO` 的异方差模块主动收缩（`logvar RMSE = 0.083`）并实现 **`0.00%` 零违约**，略逊于 `SAASBO` 的 HV（`93.82%` vs `94.79%`，但 `SAASBO` CVR = `2.98%`），属于合理的零假设代价，不应人为迎合。

---

## 5. 可追溯分级整改方案与决策建议（待审批，尚未修改源码）

基于上述 100% 代码级证据，我们将整改项严格分为三级。**在获得您的明确批准前，我们不改动当前洁净提交 `8410fd2` 中的任何文件。**

### P0 必改项（投稿 *Operations Research* 前不可妥协的严谨性底线）

1. **修复基线实现的真实缺陷与文字货不对板**：
   - **`MORBO-c`**：改为用局部/全局 GP 后验均值 `m3` 锚定信赖域并传入 `log_p_feas`，同时加入 Daulton et al. (2022) 标准的 **信赖域缩至 `L_min` 后全局重启（restart）机制** 与 Thompson Sampling 选点，消除 `ED-Staff-24` 上因 Bug 导致的 60/60 全零假象。
   - **`hetGP-cParEGO`**：安装并在计算节点部署官方 **`hetGPy`（ARD + 联合惩罚 MLE + IMSPE）**（或在 `hetGPy` 不可编译时实现真正的梯度优化 ARD `hetGP` + 潜块金联合优化），替代当前的 4 点网格各向同性玩具 GP。
   - **`BoTorch-qLogNEHVI`**：移除 `len(feas_idx) <= 45` 的硬截断，改用 BoTorch 原生平滑机会约束 `qLogNoisyExpectedHypervolumeImprovement(..., constraints=...)` 并在大部分/全部步数真正调用（利用 `prune_baseline=True` 控制耗时），确保名副其实。
   - **`Tan-GPR-KG-Fixed`（`POSLS-KG (Fixed)`）**：① 立刻更正主文 `:61` 与 `ec_appendix_c_specs.tex:41` 的错误表述（改为如实描述其为“Phase 0 勘误修复的 VEPM Eq. (9a)/(9b) 递推分区方差版本”）；② 在适配器中恢复 `zeta_x` 局部偏差项与轻量后验 Pareto 搜索。
2. **修复测试题与文档瑕疵**：
   - 重建 **`HD-Spectral-30` / `-Permuted` 的高密度严格 `reference_front()`**（例如 200,000+ 次覆盖抽样 + 局部精修），彻底消除相对 HV 超过 `100%` 的现象。
   - 统一修正 EC 表 C.1 的确定性方差比，以及 4 处陈旧注释/参数文档（`{4..14}^24`、`0.90 MW`、$\lambda_0=0.25$、`17/73/10`）。

### P1 强建议项（补齐最直接 OR 近邻基线 + 修复 `S-HetMOO` 三个精确代码 Bug）

3. **增补 OR 领域最直接近邻发表算法**：
   - 引用并实现 **Rojas-Gonzalez, Jalali & Van Nieuwenhuyse (2020, *EJOR*, 284(1):212–226)** 的机会约束扩展版（**`SK-MOO-MOCBA`**：Stochastic Kriging + 约束多目标 EHVI + MOCBA 复制分配），并补充引用 Rojas-Gonzalez, Branke & Van Nieuwenhuyse (2025, *EJOR*) 与 SCBO (Eriksson & Poloczek 2021, *AISTATS*)。
   - 若算力允许，将 `SAASBO-cMOO` 的 NUTS 采样适度上调至 `warmup_steps=128, num_samples=64, thinning=8`（8 draws）或 `256/128/16`（8–16 draws），并在附录完整透明披露 MCMC 参数。
4. **修复 `S-HetMOO` 自身已定位的 3 个算法实现 Bug（不搞任何针对性作弊，纯粹消除数学逻辑错误）**：
   - **Bug Fix A（消除 `ED-Staff-24` 掉分根因）**：在 `s_hetmoo/surrogate.py:_fit_mean_models` 中，当 `rescreen=False` 时**严格冻结 `self.active_coord_dims`**（仅在 `rescreen=True` 重新优化 `(tau2, ls)` 时同步更新子空间），同时保持 `F1` 均值-方差 100% 同步！
   - **Bug Fix B（消除 400+ 并列解膨胀）**：在 `s_hetmoo/optimizer.py:_recommend_final_front`（以及内部对照 `Pooled` / `R1-ZeroRep`）中，对预测目标 `(mu1, mu2)` 精确并列（距离 `< 1e-8`）的等价类去重，每类仅保留最高 `p_feas`（次按最高 `n_obs`）的单一代表解。
   - **Bug Fix C（消除同方差题 `Homo-Null-20` 出现 `s2_rep=292` 的尺度失衡）**：在 `s_hetmoo/acquisition.py:505-516` 中，将 `frac_eta_red` 乘以 `shrinkage_rho3`（同方差 `rho3=0` 时不再奖励方差探索复制），并将复制与探索的比较统一到真实的单步期望决策风险/确定性 HV 增量尺度。

### P2 进阶增强项（可选，进一步提升 *Operations Research* 审稿说服力）

5. **增强测试套件的结构多样性**：
   - 保留 `ED-Staff-24` 的 `log(W_90 + 0.05)` 或在附录补充原始尺度/更强异方差对比诊断，清晰向审稿人解释对数变换的方差稳定化物理效应；
   - 考虑新增 1 道高维 **Mean–Variance Trade-off 合成题**（降低方差必须付出目标成本，且有效维度 $s_\mu \ge 8$），或微调 `HD-Skewed-20` 方差基线使偏态噪声确实改变最优 Pareto 离散前沿，以更充分检验异方差与尾部校准价值。

---

## 附录：本次审计运行的可复现只读诊断脚本记录

所有只读诊断脚本均保存在本地会话工作区 scratch 目录（未污染项目 Git 仓库）：
1. `audit_benchmarks_and_tables.py`：全套 12 题维度/范围/`|X|`/`|PF|`/可行率/方差比校验 + `HD-Spectral-30` 参考前沿紧度检验 + `OR-v5` 汇总复核。
2. `diagnose_morbo_and_ties.py`：合成 `N=800` Wilcoxon-Holm 胜负统计、`MORBO-c` `ED-Staff-24` 零可行复现、`BoTorch-qLogNEHVI` 实际 `qlog_attempts` 计数、`hetGP-cParEGO` `HD-Sparse-20` 预测方差范围检测。
3. `diagnose_causes.py`：`71b49b0` vs `OR-v5` vs `Pooled-S-MOO` 在 `ED-Staff-24 (N=500)` 的配对种子控制变量分解。
4. `diagnose_deep_mechanisms.py`：推荐集并列膨胀实测（`n_rec=50` vs `7` 唯一预测点）+ `ED-Staff-24` / `Microgrid-BESS-24` 非重筛步 `active_coord_dims` 篡改次数实时监测。
5. `test_frozen_subspace.py`：保留 `F1` 完全同步、仅冻结非重筛步 `active_coord_dims` 的 3 种子因果验证实验（证实 `s=6002` `tau2_m3` 从 `0.2096` 回落至 `0.0408`、`HV5` 从 `0.0000` 恢复至 `0.6500`；3 种子均值从 `0.4335 / CVR 0.367` 恢复至 **`0.6099 / CVR 0.186`**）。
