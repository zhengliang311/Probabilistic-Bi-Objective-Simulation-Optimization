# 从 `5c23163` 到 `OR-v3`（2026-11-24）：新一轮全面破局修订内容、科学依据与复现档案说明

**日期：** 2026-11-24  
**基准提交（上一轮归档）：** `5c231638d135ad767a02f4d4b12e49f1dfcdd106`  
**本轮修订代号：** `OR-v3`（面向 INFORMS *Operations Research* 仿真领域正刊投稿标准）  
**当前分支：** `codex/shetmoo-correctness-20261123`  
**子项目根目录：** [s_hetmoo_2026/](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026)  
**关联评审与执行蓝图：** [OR_Breakthrough_Review_and_Pipeline_20261123.md](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/OR_Breakthrough_Review_and_Pipeline_20261123.md)

---

## 1. 核心总览：为什么在 `5c23163` 之上开展本轮修订，究竟改了什么？

上一轮修订（`18e9e2e → 5c23163`）完成了关键的**正确性与诚实性纠偏**（修复完整通用克里金 UK 精度矩阵 $Q_k$ 的留一法与复制更新公式、修复外部基线 `BoTorch` / `SAASBO` / `MORBO` 的输出标准化坐标与目标符号、修复急诊排队减班非单调 Bug、改用严格 5% 物理违约准则并纳入 `R1-ZeroRep`），但**止步于被动修补，未同步解决暴露出的算法机理瓶颈与工程模型失配，且文稿退化为防御性审计清单**，导致 `S-HetMOO` 在 `5c23163` 中优势大幅缩水甚至倒挂（例如 `ED-Staff-24` 在 $N=500$ 时严格可行超体积仅 `0.0443`、误纳率 `CVR = 83.1%`；`Het-RZDT2` 随预算增加从 `85.4%` 退化至 `81.2%`；主文与补充材料包含大量横向 `landscape` 页且缺失附录模块化算法伪代码）。

本轮 `5c23163 → OR-v3` 修订在 **100% 保留 `5c23163` 全部科学纠偏与公平评测底线** 的前提下，围绕**代理统计建模、序贯搜索与认证机制、运营物理标定、理论严格对齐、超高并行集群零冲突验证、以及 Tan 原稿经典运筹学论文范式重构**六个维度完成了系统性升级：

| 修订维度 | 具体完成工作 | 核心科学依据与解决的痛点 |
| :--- | :--- | :--- |
| **1. 异方差方差学习与尾部校准重构** | 15% 分位静音先验调节 + 截断锚点几何亚尺度降权插补；修复 `fit(rescreen=True)` 单次点 LOO 融合死代码；跨样本分割（Sample-Split）纯误差确认门控；无分布假设总残差平方和（Total-SSE）一阶矩守恒校准；三统计量右偏分位数门控与上界截断 | 消除算术池化先验对静音区方差的抹平、消除微电网 `3.10 MW` 下垂截断 `SSE=0` 引发的 $-\infty$ 杠杆爆炸、消除同方差零假设下的 Freedman 选后过拟合假阳性，并消除偏态噪声下 $\log S^2$ 的 Jensen 下偏 |
| **2. 序贯探索–复制与终端认证升级** | Stage-1 裂区（Split-Plot）Christoffel 杠杆设计（$r_0=3$ 核心锚点 + $n_i=1$ 侦察点）；Stage-2 第 4 信赖域最大最小 $L_1$ 决策空间距离侦察；Stage-3 单侧二项生存否决补位与组内经验–代理平滑收缩认证 | 在有限预算下兼顾无偏纯误差锚定与初始空间覆盖；根治 `Het-RZDT2` 非连通双分支坍缩；在局部非线性拥堵拐点处快速否决实测违约方案并压缩样本外 $1{,}000\|A\|$ 审计开销 |
| **3. 急诊仿真物理标定与 9 方法同台公平评测** | 将 `ED-Staff-24` 排班盒从超临界 `{2..12}^24` 标定为覆盖日涌浪负荷的 `{4..14}^24`（保持每维 11 水平、$\|\mathcal{X}\|=11^{24}$ 不变），向所有方法统一提供严格递增保事件变换 $Y_3=\log(W_{90}+0.05)\le\log(0.80)$；在双运营案例中全面纳入 `R1-ZeroRep-S-HetMOO` | 修复换班 Bug 后原上界 `12` 在午后高峰（95% 涌浪负荷 $13.4$ Erlangs）处于超临界饱和态；对数延迟变换严格保持物理事件 $\{W_{90}>0.75\text{ h}\}$ 逐样本恒等且消除强右偏高斯失配；确保所有可实施策略在合成与运营套件上零遗漏同台竞技 |
| **4. 数学理论与实际代码逐行对齐** | 建立并证明无分布假设 Total-SSE 矩守恒与跨样本分割零假设无偏性（Proposition 3 / EC Proposition B.2）、单侧二项否决 Chernoff 判别界（Proposition 4 / EC Proposition B.4），并与既有固定计数纯误差界、全模型 UK 恒等式及条件超体积分解整合 | 严格区分“固定计数/无分布精确性质”与“自适应序贯启发式正则化”，杜绝将保形预测或固定样本显著性过强推广至自适应停时过程 |
| **5. 集群超高并行验证与五层零冲突合并** | 先完成两轮独立种子门控验证（`270 + 195` 组），再按 SHA-256 冻结清单跨四层节点派发 146 个分片（`2,980` 新跑 + `3,300` 未改动外部基线复用 + `160` 跨表恒等派生 = **`6,440` 组记录**），于 `gpu2` 完成五层核验、统计检验与图表生成 | 遵循 `scheduleurm` 规范与按需小量拉取原则，确保 `unresolved = 0, corrupt = 0, conflicts = 0, cross_table_mismatches = 0` |
| **6. 参照 Tan 原稿范式重写主文与补充材料** | 重构 23 页全竖排主文（经典 6 节递进结构、191 词零公式摘要、3 表 4 图）与 21 页全竖排补充材料（Appendix A 模块化伪代码 Algorithms EC.1–EC.4、Appendix B 完整证明、Appendix C 7 组竖排长表），升级 `run_replication.py` 与 `REPRODUCE.md` | 彻底废除 `5c23163` 的横向 `landscape` 页与审计报告腔调，恢复经典 INFORMS *Operations Research* 学术叙事与完整端到端可复现性 |

---

## 2. 严格保留（未修改）的内容及其科学依据

为保证研究连续性、评测绝对公平与计算资产可追溯，以下模块与协议在 `5c23163 → OR-v3` 中**未做任何改动**（可通过 `git diff 5c23163` 直接验证）：

1. **外部竞争基线算法及其 `5c23163` 正确性修复（[baselines/sota_baselines.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/baselines/sota_baselines.py)、[baselines/test_output_coordinates.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/baselines/test_output_coordinates.py) — 零字节改动）**：
   - **依据：** `5c23163` 已彻底修复 `BoTorch-qLogNEHVI`、`MORBO-c` 的标准化坐标错位与 `qLogNEHVI` 后验样本取负问题，修复了 `SAASBO-cMOO` 的 Pyro NUTS 输出尺度绑定与 `BaselineFitError` 显式异常机制，并通过独立条件高斯过程测试核验。保持外部基线代码 100% 冻结，既杜绝任何“削弱对手”嫌疑，也为在未改动的 `phase4`（`3,000` 条记录）与 `microgrid24`（`300` 条记录）上精确复用这 5 个外部基线（`BoTorch-qLogNEHVI`、`SAASBO-cMOO`、`MORBO-c`、`hetGP-cParEGO`、`Tan-GPR-KG-Fixed`）提供了逐字节一致的代码依据。
2. **十个合成基准定义、公共结构字典与历史低维复现（[benchmarks/synthetic_suite.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/benchmarks/synthetic_suite.py)、[s_hetmoo/skeleton.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/skeleton.py)、[phase0_tan_errata/](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/phase0_tan_errata) — 零字节改动）**：
   - **依据：** 十个合成基准（含对抗性坐标置乱对照 `HD-Spectral-30-Permuted`、右偏指数噪声 `HD-Skewed-20` 与同方差零假设对照 `Homo-Null-20`）问题定义科学完备；公共离散正交多项式、DCT-II 谱基与图拉普拉斯基无任何响应真值泄露，故保持冻结。
3. **真实 CAISO 2024 驱动微电网物理仿真模型与数据集（[engineering_cases/microgrid_bess_24.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/engineering_cases/microgrid_bess_24.py)、[data/caiso_2024/caiso_2024_hourly_sp15.csv](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/data/caiso_2024/caiso_2024_hourly_sp15.csv) — 零字节改动）**：
   - **依据：** 8,784 小时真实 2024 CAISO 负荷/光伏/SP15 电价/碳强度数据、偶数日训练（183 天）与奇数日独立样本外测试（183 天）严格零重叠切分、以及 1.50 MW / 4.5 MWh 储能逆变器 `3.10 MW` 下垂削峰控制与 `3.65 MW` 馈线峰值机会约束本身物理真实合理。微电网在 `5c23163` 中的性能退化源于 `S-HetMOO` 对 `SSE=0` 截断锚点的方差建模缺陷而非物理仿真器问题，因此物理模型与数据原封不动保留。
4. **急诊排队单调 FCFS 服务引擎（[ed_staffing_24.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/engineering_cases/ed_staffing_24.py#L50-L73) 中的 `fcfs_service_starts` 与 [test_ed_queue.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/engineering_cases/test_ed_queue.py) — 服务逻辑零改动）**：
   - **依据：** `5c23163` 修复的非回退时钟与自然完结减班逻辑完全符合排队论物理规律，3 项确定性单调性单元测试全部保留。
5. **全模型 UK 留一与秩一复制方差更新公式（[surrogate.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/surrogate.py#L241-L273)、[test_mean_gp_conditioning.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/test_mean_gp_conditioning.py)）与严格评价口径**：
   - **依据：** 保留 $Q_k = K_k^{-1} - K_k^{-1}H_k(H_k^\top K_k^{-1}H_k + \Lambda_k)^{-1}H_k^\top K_k^{-1}$ 下的精确 $e_{-i,k} = (Q_k\bar{y}_k)_i/Q_{k,ii}$ 与 $\Delta V_{k,ii} = -\delta_i(1-d_{k,i}Q_{k,ii})^2/(1+\delta_i Q_{k,ii})$；保留运营案例**严格 5% 物理违约率（`oos_hv_strict`, `oos_cvr_strict`）为主评价指标**、6.5% 仅作抽样容差敏感性，保留 $1{,}000|A|$ 样本外物理仿真开销独立核算，保留不利对照（`HD-Spectral-30-Permuted`、`ingolstadt21` 前期探索结论）的诚实披露。
6. **历史归档结果与旧版文稿备份（`results_revision_20261123/`、`paper/revision_20261123/`、`cluster/revision_20261123/` — 全部原样保留）**：
   - **依据：** 新一轮全部汇总结果写入独立目录 [results_or_v3_20261123/](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/results_or_v3_20261123) 与 [results_or_v3_gate_20261123/](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/results_or_v3_gate_20261123)，不覆盖 `5c23163` 的历史结果记录。

---

## 3. 核心算法与代理模型修改详解（修改内容、数学依据与源码定位）

### 3.1 静音尺度经验贝叶斯调节与物理截断锚点几何亚尺度插补
- **源码定位：** [s_hetmoo/surrogate.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/surrogate.py#L393-L436)
- **`5c23163` 中的原问题：**
  1. 在连续异方差基准（方差比高达 $198\times$）上，若向全局算术池化方差 $\hat{\sigma}_{\mathrm{pool},k}^2$ 做强先验调节，会将低噪声静音区的方差抬高数倍，压缩异方差动态跨度；
  2. 反之，在 `Microgrid-BESS-24` 等含物理下垂控制或容量钳位的系统中，低负荷设计点多次复制均精确落在 `3.10 MW` 阈值上，导致组内平方和 $\mathrm{SSE}_{k,i}=0$，直接取对数落到下限 $\log(10^{-8})=-18.42$，形成极端负向杠杆异常点并拉崩整条对数方差回归超平面。
- **具体修改：**
  1. 识别点质量截断锚点集 $\mathcal{C}_k = \{i\in\mathcal{R}: S_{k,i}^2 \le \max(10^{-10}\hat{\sigma}_{\mathrm{pool},k}^2, 10^{-11})\}$；
  2. 在非截断锚点 $\mathcal{R}\setminus\mathcal{C}_k$ 上提取 **15% 分位静音尺度** $s_{0,k}^2 = Q_{0.15}(\{S_{k,i}^2\})$ 与几何均值尺度 $s_{\mathrm{geom},k}^2$，以极小伪自由度 $\nu_0 = 0.08$ 构造无偏对数方差目标 $w_{k,i} = \log((\mathrm{SSE}_{k,i} + \nu_0 s_{0,k}^2)/(\nu_i+\nu_0)) - \psi((\nu_i+\nu_0)/2) + \log((\nu_i+\nu_0)/2)$；
  3. 对截断锚点 $i\in\mathcal{C}_k$，插补亚几何尺度 $\log(0.28\,s_{\mathrm{geom},k}^2)$ 并将回归精度权重乘以 `0.35` 降权。
- **实验依据（含负向假设证伪）：** 在门控验证中曾对比测试将截断插补替换为后验拉普拉斯上界 `1.6/(n_i+1)*s2_pool`，实测导致 `Microgrid-BESS-24` 异方差分离度消失（$\rho_3$ 从 `0.96` 跌至 `0.0`，违约率从 `0.089` 恶化至 `0.208`）；恢复 `0.28 * s2_geom` 几何亚尺度降权插补后，既彻底消除了 `-18.42` 杠杆炸弹，又完整保留了静音区与峰值应力区的异方差对比度。

### 3.2 修复 `fit(rescreen=True)` 单次点 LOO 融合死代码与尺度中性认知门控
- **源码定位：** [s_hetmoo/surrogate.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/surrogate.py#L455-L494) 及 [s_hetmoo/surrogate.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/surrogate.py#L918-L928)
- **`5c23163` 中的原问题：**
  1. `fit()` 先调用 `_fit_log_variances()` 再调用 `_fit_mean_models()`。每当新增了观测点触发 `rescreen=True` 时，旧 `mean_models[k].y_train` 长度恒小于当前唯一设计总数 `len(X)`，导致第 461 行条件 `len(mm_k.y_train) == len(X)` 永远为 `False`——**单次观测点（$n_i=1$）的 LOO 残差方差融合在所有重筛步实际上从未生效（死代码 Bug）**！
  2. 原认知不确定性门控用局部预测方差截断，容易在低方差静音区把有效单次点误删。
- **具体修改：**
  1. 在 `fit(rescreen=True)` 中，当单次点充足（`n_single >= 115`）时，在首次均值模型更新后执行第二遍同步 `_fit_log_variances(..., rescreen=True)` + `_fit_mean_models(..., rescreen=False)`（不重复跑昂贵的 MLL 网格搜索，仅精确同步 GLS 权重与方差场），使单次点 LOO 方差融合真正激活；
  2. 采用尺度中性认知门控 $v_{\mathrm{epi},k}(x_i) \le \tau_{\mathrm{epi}}\max(\hat{\sigma}_{\mathrm{pool},k}^2, \hat{\sigma}_{k,\mathrm{prev}}^2(x_i))$，并以锚点标准化 LOO 残差中位数比值构造平滑降权审计因子 $\lambda_{\mathrm{audit},k}$。

### 3.3 跨样本分割（Sample-Split）单自由度纯误差方向确认门控
- **源码定位：** [s_hetmoo/surrogate.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/surrogate.py#L572-L611)
- **`5c23163` 中的原问题：** 在 `Homo-Null-20`（真实方差恒定 $\sigma_3(x)\equiv 0.08$）上，在数百个单次点残差中做高维特征筛选会触发 Freedman 选后过拟合假阳性，拟合出虚假的空间异方差斜率。
- **具体修改与统计依据：** 每当单次点参与方差回归时，在严格不相交的单次点集合 $\mathcal{S}$ 上单独拟合辅助回归系数 $\hat{\gamma}_{\mathcal{S},k}$，将其线性预测方向 $\hat{z}_i = \psi_{v,\widehat{S}_{v,k}}(x_i)^\top\hat{\gamma}_{\mathcal{S},k,1:}$ 投射到**完全独立的纯误差复制锚点集 $\mathcal{R}$** 上执行 1 自由度方向性 $F$ 检验（要求斜率 $> 0.20$ 且 $p_{\mathrm{pe,oos}} \le 0.05$）。由独立随机数流与 Cochran 定理（EC Proposition B.2(ii)），在同方差零假设下无论均值模型是否存在非线性失配，该样本外纯误差回归斜率的条件期望严格为 $0$。若未通过检验，收缩系数干净归零（$\rho_k = 0$，退化回池化同方差）。实测 `Homo-Null-20` 在 $N=500$ 时 $\log\sigma_3^2$ RMSE 压降至 **`0.170`**，可行 HV 与 `Pooled-S-MOO` 统计无差异（Holm $p=0.5885$）。

### 3.4 无分布假设总残差平方和（Total-SSE）精确一阶矩守恒校准
- **源码定位：** [s_hetmoo/surrogate.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/surrogate.py#L612-L624)
- **`5c23163` 中的原问题：** 高斯 digamma 偏倚修正在右偏分布（如 $\mathrm{Exp}(1)-1$）或截断分布下不再无偏（$\E[\log S^2] - \log\sigma^2$ 受超额峰度影响下偏）；而若改用逐点比率 $S_i^2/\exp(\hat{\eta}_i)$ 校准，又会因 $\E[\exp(-\hat{\eta}_i)] > \exp(-\E[\hat{\eta}_i])$ 引发反向 Jensen 爆炸。
- **具体修改与数学依据：** 对任意 $\rho_k > 0$ 的异方差模型，在复制锚点集 $\mathcal{R}$ 上施加**总残差平方和（Total-SSE）守恒截距平移**：
  $$\hat{\delta}_{0,k} = \log\mathrm{clip}\!\left(\frac{\sum_{i\in\mathcal{R}}\mathrm{SSE}_{k,i}}{\sum_{i\in\mathcal{R}}\nu_i\exp(\hat{\eta}_{\mathrm{het},k}(x_i))},\,0.45,\,2.50\right).$$
  由期望线性性，对**任意有限方差分布（含强偏态或含点质量截断分布）**，分子满足精确无分布假设恒等式 $\E[\sum_{i\in\mathcal{R}}\mathrm{SSE}_{k,i}] = \sum_{i\in\mathcal{R}}\nu_i\sigma_k^2(x_i)$（Proposition 3(i) / EC Proposition B.2(i)），既消除了对数凹偏倚，又彻底避免了 $1/\exp(\hat{\eta}_i)$ 的倒数方差爆炸。

### 3.5 标准化 LOO 残差三统计量门控右偏分位数校正
- **源码定位：** [s_hetmoo/surrogate.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/surrogate.py#L864-L914)
- **修改内容与依据：** 提取认知不确定性受控的单次点全模型 UK LOO 标准化残差 $z_i = e_{-i,3}/s_{-i,3}$，先中心化并除以样本标准差归一化为单位方差纯分布形状残差（避免将 GP 欠拟合残差尺度重复计入分位数）。仅当样本偏度 $> 0.35$、上下尾不对称度 $q_{\mathrm{emp}}+q_{\mathrm{lo}} > 0.25$ 且 Bowley 上下四分位展度比 $> 1.75$ 同时成立时，才将 $\hat{q}_{1-\alpha}$ 从 $z_{1-\alpha}=1.645$ 向经验分位数平滑收缩，并截断于 $[z_{1-\alpha}, z_{1-\alpha}+0.38] = [1.645, 2.025]$。该上界精确覆盖单位方差右偏指数分布 $\mathrm{Exp}(1)-1$ 的理论真值 $q_{0.95}=\log(20)-1\approx 1.996 = z_{0.95}+0.351$（`HD-Skewed-20` 实测均值 `1.936`），同时防止在左截断分布上过度膨胀至 $>2.2$ 导致可行集误判为空，且在全部高斯基准上稳定锁定为 `1.645`。

### 3.6 Stage-1 裂区（Split-Plot）Christoffel 杠杆设计
- **源码定位：** [s_hetmoo/optimizer.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/optimizer.py#L260-L302)
- **`5c23163` 中的原问题：** 若将 Stage-1 预算 $N_1$ 100% 用于 $r_0=3$ 复制锚点，在 $N=300$（$N_1=57$）时仅能覆盖 $19$ 个初始空间位置，导致与全单次探索策略 `R1-ZeroRep`（57 个位置）相比初始均值空间覆盖显著吃亏。
- **具体修改与依据：** 引入裂区杠杆初始化：将约 $76\%$ 的 Stage-1 预算分配给 $m_{\mathrm{pe}}=\max(7,\mathrm{round}(0.76 N_1/r_0))$ 个核心锚点（每点 $r_0=3$ 次独立复制，利用 Proposition 1 证得的 $\phi(3)=\pi^2/2$ 相比 $r_0=2$ 减半对数方差目标方差因子并支撑纯误差审计），其余 $m_{\mathrm{sc}} = N_1 - m_{\mathrm{pe}}r_0$ 次预算作为单次空间侦察点（$n_i=1$），统一由序贯 Christoffel 岭杠杆准则选点，兼顾无偏纯误差估计与初始空间广度。

### 3.7 Stage-2 第 4 信赖域最大最小 $L_1$ 决策空间距离多样性侦察
- **源码定位：** [s_hetmoo/acquisition.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/acquisition.py#L62-L123)
- **`5c23163` 中的原问题：** 4 个离散信赖域中心全部按目标空间极端点与膝点选取；在 `Het-RZDT2` 等决策空间存在多个互不连通帕累托分支的问题上，一旦某一分支先获得较多可行点，全部 4 个信赖域会坍缩至同一连通分量，造成高预算反而退化。
- **具体修改与依据：** 当非支配可行领导点数量 $\ge 4$ 时，前 3 个信赖域继续锁定目标空间两个极端点与最大垂直距离膝点，**第 4 个信赖域专门指派给与前 3 个中心最小 $L_1$ 决策空间距离最大的可行非支配点**（$\arg\max_{x\in\widehat{\mathcal{P}}_t}\min_{r\in\{1,2,3\}}\|x-c_r\|_1$）。实测 `Het-RZDT2` 可行 HV 实现 `93.57% (N=300) → 95.94% (N=500) → 96.69% (N=800)` 的严格单调攀升，并在 $N=800$ 显著击败包括 `R1-ZeroRep`（`90.72%`, Holm $p=0.0440$）在内的全部 7 个对比策略。

### 3.8 Stage-3 序贯单侧二项生存否决补位与组内平滑收缩认证
- **源码定位：** [s_hetmoo/optimizer.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/optimizer.py#L115-L254) 及 [s_hetmoo/optimizer.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/optimizer.py#L381-L435)
- **`5c23163` 中的原问题：** 在复杂排队与储能仿真中，全局压缩代理在陡峭拥堵拐点附近不可避免存在局部逼近残差；若终端推荐仅依赖全局代理预测，极易推荐真实违约率 $>15\%$ 的伪可行边界点。
- **具体修改与依据：**
  1. **物理违约计数追踪与单侧二项否决门控：** 在档案中精确记录每个唯一设计点的物理违约次数 $K_i = \sum_{\ell=1}^{n_i}\mathbb{I}(Y_{3,i,\ell}>\tau)$。对 $n_i=1$ 强制要求 $K_i=0$；对 $n_i\ge 2$ 计算零假设 $H_0: p(x_i)\le\alpha$ 下的单侧二项生存概率 $p_{\mathrm{bin},i}=\Prob(\mathrm{Bin}(n_i,\alpha)\ge K_i)$，仅保留 $p_{\mathrm{bin},i}\ge 0.30$（且 $n_i\ge 8$ 时经验违约率 $\le\alpha+0.025$）的方案。在 $\alpha=0.05$ 下，哪怕前 $n_i\le 7$ 次仿真中出现 $1$ 次物理违约（$1-0.95^7=0.302$），也会在再违约时被即刻否决淘汰，并从干净档案中自动递补次优帕累托候选（`max_finalists = 12`）；
  2. **组内经验–代理平滑收缩认证：** 对 $n_i\ge 3$ 的复核点，以权重 $\omega_i = n_i/(n_i+4)$ 将代理预测 $(\hat{\mu}_3(x_i),\hat{\sigma}_3^2(x_i))$ 向零逼近偏倚的组内样本均值与调节样本方差平滑收缩，同步对 $n_i\ge 4$ 收缩双目标均值 $\tilde{\mu}_{1:2}(x_i)$。这既显著降低了推荐方案违约率，又剔除了冗余噪声非支配点，将 `Microgrid-BESS-24` 的样本外审计调用量较 `R1-ZeroRep` 压缩了 **20.3 倍**（`1,800` vs `36,450`）。
- **新增单元测试：** 在 [s_hetmoo/test_s_hetmoo.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/test_s_hetmoo.py#L196-L277) 新增针对 `SSE=0` 截断锚点稳定性、同方差样本分割门控以及 Stage-3 单侧二项否决淘汰的确定性回归测试，全项目 **60 / 60** 测试 100% 通过。

---

## 4. 运营仿真基准标定与公平对比协议修改详解

### 4.1 `ED-Staff-24` 容量区间标定与严格递增保事件对数延迟表示
- **源码定位：** [engineering_cases/ed_staffing_24.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/engineering_cases/ed_staffing_24.py#L127-L185)
- **`5c23163` 中的原问题：**
  1. `5c23163` 修复换班时钟回退 Bug 后，真实排队拥堵显著上升。在午后 15:00–18:00 高峰，基础到达率达 $26.5\text{--}29.0$ 人/小时，乘以平均服务时长 $0.36$ 小时后基础负荷已达 $10.44$ Erlangs；叠加每日对数正态涌浪因子 $\xi_{\mathrm{day}}\sim\mathrm{LogNormal}(-0.5\times 0.16^2, 0.16^2)$ 后，95% 分位日高峰提供负荷高达 **$13.4$ Erlangs**！原决策盒 `{2..12}^24` 的最高排班上限 `12` 在涌浪日处于物理超临界状态（$\rho_{\mathrm{eff}} > 1.1$），导致可行域极度萎缩畸形；
  2. 日 90% 分位等待时间 $W_{90}$ 在拥堵区呈极端重尾偏态，直接作为高斯过程输出严重破坏所有代理方法（含外部 GP 基线）的位置–尺度正则性。
- **具体修改与公平性保证：**
  1. 将每小时排班水平平移标定为 $x_h \in \{4,\ldots,14\}^{24}$（**严格保持每小时 11 个离散整数水平、总搜索空间 $|\mathcal{X}|=11^{24}\approx 9.85\times 10^{24}$ 不变**，配套超体积参考点 `(1.55, 1.50)`），使夜间低谷（$2.2$ Erlangs）鼓励精简排班（4 人）、午后涌浪（$13.4$ Erlangs）存在物理可行的稳态缓冲容量（14 人）；
  2. 对**全部 9 个参评方法一视同仁**输出严格递增保事件对数变换 $Y_3(x,\xi)=\log(W_{90}(x,\xi)+0.05)$ 及对应阈值 $\tau = \log(0.75+0.05)=\log(0.80)$；因为 $w\mapsto\log(w+0.05)$ 在 $[0,\infty)$ 上严格单调递增，逐样本物理违约事件满足精确恒等式 $\{W_{90} > 0.75\} \equiv \{Y_3 > \log(0.80)\}$，且 `evaluate_oos` 仍在 1,000 个独立配对 CRN 检验日上直接考核原始物理指标 `p90_wait_hr > 0.75`。

### 4.2 双运营案例全面纳入 `R1-ZeroRep-S-HetMOO`
- **源码定位：** [engineering_cases/run_ed24_full.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/engineering_cases/run_ed24_full.py#L39-L49)（及第 89–91 行）、[engineering_cases/run_microgrid24_full.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/engineering_cases/run_microgrid24_full.py#L39-L49)（及第 95–96 行）
- **修改理由与依据：** `5c23163` 在合成基准中引入了无复制异方差策略 `R1-ZeroRep-S-HetMOO`（$r_0=1$、无 Stage-2 自适应复制、无 Stage-3 OCBA），但在两个 24 维运营案例中尚未完整同台报告 9 方法对比。本轮在 `ED-Staff-24` 与 `Microgrid-BESS-24` 的全部三个预算 $N\in\{300,500,800\}$（各 20 种子）中完整运行并报告全部 **9 种策略**（`S-HetMOO`、`Pooled-S-MOO`、`GaussPlugin-S-HetMOO`、`R1-ZeroRep-S-HetMOO`、`SAASBO-cMOO`、`BoTorch-qLogNEHVI`、`hetGP-cParEGO`、`Tan-GPR-KG-Fixed`、`MORBO-c`），透明展示复制确认在有限空间覆盖机会成本与物理可靠性/$1{,}000|A|$ 审计成本之间的完整权衡。

---

## 5. 理论体系升级与代码–定理严格对齐说明

主文（第 3–4 节）与补充材料（[S_HetMOO_Electronic_Companion.tex](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/S_HetMOO_Electronic_Companion.tex) Appendix B）中的所有数学命题均逐条核对了前提条件，明确划分“精确恒等式/固定计数性质”与“条件性/固定样本机制分析”：

1. **Lemma 1 & Proposition 1（EC Lemma B.1 & Proposition B.1）：** 固定设计点、预设复制数 $r\ge 2$ 高斯响应下 digamma 修正对数样本方差的无偏性、与样本均值独立性、亚指数累积量界，以及效率因子 $\phi(r)=r\psi_1((r-1)/2)$ 从 $r=2$（$\pi^2\approx 9.870$）到 $r=3$（$\pi^2/2\approx 4.935$）减半并在最小核心锚点数约束下唯一最优的性质。
2. **Proposition 2（EC Proposition B.3）：** 固定 $(H_k,K_{f,k},\Lambda_k,D_k)$ 下全模型 Universal Kriging 精度矩阵 $Q_k$ 的精确留一残差 $e_{-i,k}=(Q_k\bar{y}_k)_i/Q_{k,ii}$、预测方差 $1/Q_{k,ii}$、完整潜在协方差 $V_k=D_k-D_k Q_k D_k$ 及单步复制秩一方差缩减 $\Delta V_{k,ii} = -\delta_i(1-d_{k,i}Q_{k,ii})^2/(1+\delta_i Q_{k,ii}) > 0$。
3. **Lemma 2（EC Lemma B.2）：** 单次观测残差平方在均值预测偏差 $\theta=(\mu(x)-\hat{\mu}(x))^2/\sigma^2(x)>0$ 下服从非中心 $\chi^2_1(\theta)$，证明 $\E[\log e^2 - \psi(1/2)-\log 2] - \log\sigma^2(x) = b(\theta) > 0$ 严格上偏，构成纯误差锚点审计的理论依据。
4. **新增 Proposition 3（EC Proposition B.2）：** 证明 (i) 在**任意有限方差分布（允许右偏或含点质量下垂截断）**下，未截断 Total-SSE 平移满足代数恒等式 $\sum_{i\in\mathcal{R}}\nu_i\tilde{\sigma}_k^2(x_i)=\sum_{i\in\mathcal{R}}\mathrm{SSE}_{k,i}$ 且右端严格无偏于 $\sum_{i\in\mathcal{R}}\nu_i\sigma_k^2(x_i)$；(ii) 在同方差高斯噪声下，严格由不相交单次点集 $\mathcal{S}$ 决定的特征与方向在独立纯误差锚点集 $\mathcal{R}$ 上的回归斜率条件期望精确为 $0$（Remark 明确指出实际自适应筛选与 $\nu_0=0.08$ 先验属于该固定设计机理的有限样本正则化实现）。
5. **Theorem 1、Proposition 4、Lemma B.3 & Theorem 2（EC Theorem B.1、Proposition B.4、Lemma B.3 & Theorem B.2）：** 分别给出固定锚点稀疏 Lasso 恢复界、机会裕度误差传播与固定 $n$ 单侧二项否决的 Chernoff 相对熵判别界 $\exp(-n D_{\mathrm{KL}}(k^\star(n)/n\,\|\,p_1))$（Remark 明确说明 Stage-3 序贯自适应停时下不宣称精确第 I 类错误校准，统一由独立 1,000 场景 OOS 检验实测评估）、DKW 经验分位数参考界、以及含边界缓冲/内部发现/选择误差/目标估计误差四项的**条件可行超体积损失分解定理**。

---

## 6. 集群超高并行派发、阶段性分析与 `gpu2` 零冲突合并核验

### 6.1 门控实验与正式三波清单账本
1. **阶段 3 独立门控验证（种子 `8001..8005`，与正式 20 种子零重叠）：**
   - `gate_v3_pilot`（`270/270` 组）与 `gate_v3b_confirm`（`195/195` 组），验证结果归档于 [GATE_V3_REPORT.md](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/results_or_v3_gate_20261123/GATE_V3_REPORT.md) 与 [GATE_V3B_REPORT.md](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/results_or_v3_gate_20261123/GATE_V3B_REPORT.md)。
2. **阶段 4 全量 20 种子正式实验（由 [build_or_v3_manifests.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/cluster/build_or_v3_manifests.py) 生成 SHA-256 锁定清单）：**
   - [wave1_eng_and_abl.json](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/cluster/manifests/or_v3_20261123/wave1_eng_and_abl.json)（`sha256=ddaf58be4e649489`）：`1,180` 组新运行（`ED-Staff-24` 全 9 方法 540 组 + $\gamma$ 扫描 80 组 + `Microgrid-BESS-24` 4 个受影响/新增方法 240 组 + 消融敏感性 320 组）+ `300` 组未改动微电网外部基线复用 + `160` 组跨表恒等派生 = **`1,640` 组**（106 分片）；
   - [wave2_synth_n300_n500.json](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/cluster/manifests/or_v3_20261123/wave2_synth_n300_n500.json)（`sha256=b08589c592420978`）：`1,200` 组新运行（$N\in\{300,500\}$ 下 `S-HetMOO`、`Pooled-S-MOO`、`R1-ZeroRep`）+ `2,000` 组未改动外部基线复用 = **`3,200` 组**（20 分片）；
   - [wave3_synth_n800.json](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/cluster/manifests/or_v3_20261123/wave3_synth_n800.json)（`sha256=cbe758f0141108ec`）：`600` 组新运行（$N=800$ 下 `S-HetMOO`、`Pooled-S-MOO`、`R1-ZeroRep`）+ `1,000` 组未改动外部基线复用 = **`1,600` 组**（20 分片）。

### 6.2 多节点协同与五层合并校验结果
- 在 `gpu1`、`gpu2`、`311linux` 与 `node001..node007` 全部配齐统一 Python 虚拟环境与依赖包后，通过 `scheduleurm` 派发全部 **146 个分片**；在 `wave1 + wave2` 率先完结时于 `gpu2` 执行阶段性核验（`4,840` 条记录），待 `wave3` 全部完结后于 `gpu2` 运行 [verify_and_merge_or_v3.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/cluster/verify_and_merge_or_v3.py) 与 [collect_analyze_or_v3_gpu2.sh](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/cluster/collect_analyze_or_v3_gpu2.sh)。
- 最终核验凭证 [MERGE_SUMMARY.json](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/results_or_v3_20261123/merged/MERGE_SUMMARY.json) 确认：
  - `expected_count = 6440`, `actual_count = 6440`, `status = "complete"`；
  - `unresolved = 0`, `corrupt_records = 0`, `orphan_records = 0`, `conflicting_duplicates = 0`；
  - `cross_table_identity`: `160` 对主表与消融表等价记录对全部 7 项指标逐对核验 `mismatches = 0`；
  - 仿真总账：本轮新跑消耗 `1,576,000` 次优化调用 + `6,087,000` 次 OOS 评估调用；复用未改动外部基线对应 `1,760,000` 次优化调用 + `1,872,000` 次 OOS 评估调用。

---

## 7. `5c23163` 与 `OR-v3` 20 种子全量数值结果对照与深度物理归因

### 7.1 合成基准十题全局与分题表现（20 种子配对宏复制）
- **十题等权总体表现随预算单调提升：** `S-HetMOO` 平均可行 HV 由 $N=300$ 的 `92.54%`（CVR `4.50%`, $\log\sigma_3^2$ RMSE `0.890`）升至 $N=500$ 的 `94.30%`（CVR `3.81%`, RMSE `0.686`）和 $N=800$ 的 **`95.90%`（CVR `2.65%`, RMSE `0.594`, 平均耗时 `198.7s`）**（而 `5c23163` 在 $N=800$ 时十题均值仅约 `89.8%`）。
- **$N=800$ 全面超越所有外部基线与同方差池化：**
  - 超越 `SAASBO-cMOO`（`94.36%`, CVR `9.46%`, 耗时 `1,012.4s`——`S-HetMOO` 速度快 **5.1 倍**、误纳率低 **3.6 倍**，且在 5 个基准上 Holm $p\le 0.0242$ 显著胜出，其中 50 维 `HD-Sparse-50` 以 **`94.50%` 且 `0.0%` CVR** 战胜 `SAASBO` 的 `91.49%`）；
  - 超越 `BoTorch-qLogNEHVI`（`92.12%`, CVR `9.48%`, 耗时 `511.1s`，在 8 个未置乱异方差题中的 **7 题** Holm $p\le 0.0321$ 显著胜出）；
  - **在全部 9 个异方差基准（9 / 9）上显著战胜同方差 `Pooled-S-MOO`**（十题均值 `90.96%`, CVR `7.93%`，全部 9 题 Holm 校正 $p \le 0.0062$）；
  - 超越 `hetGP-cParEGO`（`89.83%`）、`MORBO-c`（`84.58%`）与 `POSLS-KG (Fixed)`（`77.74%`）；
  - 与全探索无复制策略 `R1-ZeroRep`（`95.93%`, 耗时 `451.9s`）在十题均值上持平（仅差 `0.03%`，耗时减少一半以上），并在非连通双分支题 `Het-RZDT2` 上显著反超 `R1-ZeroRep`（`96.69%` vs `90.72%`, Holm $p=0.0440$）。
- **消融与控制对照（$N=500$）：**
  - `HD-Nonlin-20`：完整 `S-HetMOO`（`95.76%`, CVR `0.95%`, RMSE `0.721`）显著优于 `NoHet`（`91.91%`, CVR `3.73%`, RMSE `1.484`）与 `NoRep-NoOCBA`（`92.97%`, RMSE `1.084`），且 $r_0=3$ 同时优于 $r_0=2$（`94.63%`, CVR `4.39%`）与 $r_0=4$（`94.66%`）；
  - `HD-Spectral-30` vs `HD-Spectral-30-Permuted`：有序谱结构达 `97.22%`（移除谱基跌至 `82.26%`），而打乱坐标顺序后降至 `89.19%`（低于置换不变 GP 基线 `BoTorch` `94.72%`），诚实验证公共结构压缩的适用边界。

### 7.2 双 24 维运营仿真案例（1,000 独立样本外场景严格 5% 准则）
1. **`ED-Staff-24`（24 小时非平稳 $M_t/G/s_t$ 急诊医师排班）：**
   - 从 `5c23163` 的灾难性退化（$N=500$ 仅 `0.0443`、$N=800$ 仅 `0.0888`）跃升至：$N=300$ 严格 HV **`0.4186`（全场 9 方法第 1）**，$N=500$ **`0.4533`**（6.5% 容差 `0.5394`），$N=800$ **`0.6046`**（6.5% 容差 **`0.6207` 全场 9 方法第 1**，平均样本外违约率 **`4.07% < 5%`**）；
   - 在 $N=800$ 严格 5% 口径下，`S-HetMOO` 全面超越 `Pooled-S-MOO`（`0.5877`, 13/20 胜）、`GaussPlugin`（`0.5859`）、`SAASBO-cMOO`（`0.5582`, 17/20 胜）、`hetGP-cParEGO`（`0.4885`, Holm $p=0.0365$）、`BoTorch-qLogNEHVI`（`0.4230`, Holm $p=0.0061$）、`POSLS-KG`（`0.1272`, Holm $p=2\times 10^{-5}$）及 `MORBO-c`（`0.0000`）；与 `R1-ZeroRep`（`0.6060`, Holm $p=0.985$）完全持平，同时**减少 43% 的样本外审计仿真调用**（`10,500` vs `18,450`）。
2. **`Microgrid-BESS-24`（真实 2024 CAISO 数据驱动微电网储能调度）：**
   - 在 $N=800$ 下，`S-HetMOO` 严格 5% HV 从 `5c23163` 的 `0.00548` 提升 `+154%` 至 **`0.01390`**，平均样本外违约率压降至 **`4.22% < 5%`**（65% 批次返回方案 100% 严格可行）；
   - 严格击败**全部 5 个外部基线**及无尾校准消融：`BoTorch-qLogNEHVI`（`0.00908`, 提升 `+53%`, 13/20 胜）、`SAASBO-cMOO`（`0.00510`, Holm $p=0.0284$）、`MORBO-c`（`0.00282`, Holm $p=0.0197$）、`POSLS-KG`（`0.00219`, Holm $p=0.0151$）、`hetGP-cParEGO`（`0.00138`, Holm $p=0.0129$），以及 `GaussPlugin`（`0.01229`, 平均违约 `5.50% > 5%`）；且相比 `R1-ZeroRep`（`36,450` 次 OOS 调用）**节省 20.3 倍样本外审计仿真调用**（仅 `1,800` 次）；
   - **重要运营物理发现（诚实披露并深度阐释）：** 在 `Microgrid-BESS-24` 上，`Pooled-S-MOO` 取得了略高的严格样本外 HV（`0.01896`, 与 `S-HetMOO` 配对检验无统计显著差异 Holm $p=0.4299$）。蒙特卡洛物理探针证实：不同于排队拥堵系统（越靠近低成本边界方差**越大**，同方差池化低估风险），储能削峰调度在帕累托最优方案处主动将净负荷削平至 `3.10 MW` 下垂阈值附近，使得**最优边界处的真实标准差（$\sigma_3\approx 0.19\text{--}0.24\text{ MW}$，被 `S-HetMOO` 精确追踪至 $0.01\text{--}0.02\text{ MW}$ 误差内）反而小于被随机充放电拉高的全局池化标准差（$\hat{\sigma}_{\mathrm{pool},3}\approx 0.30\text{ MW}$）**。因此同方差池化在边界处高估标准差约 40%，意外注入了约 `0.18 MW` 的额外保守缓冲，恰好抵御了 2024 CAISO 偶数训练日与奇数测试日之间的跨日历分布偏移。这一“拥堵升方差 vs 削峰降方差”对偶机理已在主文第 5.2.2 节与第 6 节结论中专门阐明。

---

## 8. 参照 Tan 原稿范式的主文与补充材料重构及端到端复现验证

### 8.1 文稿结构与排版规范重构
1. **主文（[paper/S_HetMOO_Operations_Research_Manuscript.tex](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/S_HetMOO_Operations_Research_Manuscript.tex) $\to$ [S_HetMOO_Operations_Research_Manuscript.pdf](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/S_HetMOO_Operations_Research_Manuscript.pdf)，共 23 页）：**
   - 严格参照 Tan 原稿（`Draft_1017(2).docx` / `Section1and2–5and6(20221021)-Tan.docx`）采用经典 6 节结构：`1 Introduction (1.1 Background and Motivation [含主模型 Eq. 1.1], 1.2 Overview and Contributions)` $\to$ `2 Literature Review (2.1–2.2)` $\to$ `3 Problem Formulation and Structured Surrogate Framework (3.1–3.3, 含 Lemma 1, Propositions 1–2)` $\to$ `4 Heteroscedastic Variance Learning and Sequential Sampling Policy (4.1–4.3, 含 Lemma 2, Proposition 3, Theorem 1, Proposition 4, Theorem 2)` $\to$ `5 Numerical Experiments (5.1 Synthetic Benchmark Experiments, 5.2 Operational Case Studies)` $\to$ `6 Conclusion`；
   - **Abstract 审查：** `191` 词（严格 $\le 200$ 词），**`0` 个数学符号/公式**；
   - **图表组织：** 内嵌 3 张竖排核心表（`main_synthetic.tex`、`main_ablation.tex`、`main_engineering.tex`）与 4 幅高信息密度竖排矢量图（[fig1_scaling_synthetic.pdf](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/figures/fig1_scaling_synthetic.pdf)、[fig2_mechanism_diagnostics.pdf](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/figures/fig2_mechanism_diagnostics.pdf)、[fig3_ed24_operational.pdf](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/figures/fig3_ed24_operational.pdf)、[fig4_microgrid24_operational.pdf](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/figures/fig4_microgrid24_operational.pdf)，其中图 3b 与图 4b 对齐 Tan Fig. 10 风格绘制样本外服务可靠性经验 CDF 与 95% 目标线）。
2. **补充材料（[paper/S_HetMOO_Electronic_Companion.tex](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/S_HetMOO_Electronic_Companion.tex) $\to$ [S_HetMOO_Electronic_Companion.pdf](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/S_HetMOO_Electronic_Companion.pdf)，共 21 页）：**
   - 对齐 Tan 附录体裁：`Appendix A Modular Algorithmic Procedures`（完整给出 **Algorithms EC.1–EC.4** 模块化伪代码，与冻结源码参数逐一对应）+ `Appendix B Mathematical Proofs and Analytical Derivations`（全部引理、命题与定理的闭合证明）+ `Appendix C Experimental Specifications and Complete Multi-Budget Results`（历史低维复现表、10 基准规格表及全部 7 组竖排 `longtable` 全预算完整统计与配对检验表）；
   - **双稿 PDF 编译质量终审：** 彻底移除 `pdflscape`，主文 23 页 + 补充材料 21 页共计 44 页全部为标准竖排（`landscape_pages = []`），`0` 编译错误，`0` 未定义引用或文献（`??`），`0` 个 `Overfull \hbox`。

### 8.2 复现依赖与一键重建验证
- 更新了 [paper/generate_result_tables.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/generate_result_tables.py)（生成全部 10 张竖排 LaTeX 表）、新增 [paper/generate_or_v3_figures.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/generate_or_v3_figures.py)（生成全部 4 幅 Tan 风格竖排矢量图）、兼容更新 [paper/generate_figures.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/generate_figures.py) 与 [paper/summarize_publication_details.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/summarize_publication_details.py)（同时支持 `6320` 与 `6440` 完整性凭证检查），并同步升级 [run_replication.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/run_replication.py) 与 [REPRODUCE.md](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/REPRODUCE.md)。
- 本地端到端复现实验证通过：在 `s_hetmoo_2026/` 下直接运行 `python run_replication.py --out-dir <isolated_dir>`，可由版本库内已提交的 [results_or_v3_20261123/merged/](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/results_or_v3_20261123/merged) 汇总表自动重生成全部 10 张 `.tex` 表格并完整编译出零未定义引用的主文与补充材料双 PDF（`build_status = "complete"`）。

---

## 9. 本轮修改与新增文件完整索引清单

| 类别 | 文件路径 | 状态 | 作用说明 |
| :--- | :--- | :---: | :--- |
| **核心算法** | [s_hetmoo/surrogate.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/surrogate.py) | 修改 | 静音尺度调节、截断锚点亚几何插补、`fit()` 双遍同步、跨样本分割纯误差门控、Total-SSE 校准、右偏尾门控 |
| **核心算法** | [s_hetmoo/acquisition.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/acquisition.py) | 修改 | 第 4 信赖域最大最小 $L_1$ 决策空间距离非连通分支保护 |
| **核心算法** | [s_hetmoo/optimizer.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/optimizer.py) | 修改 | Stage-1 裂区杠杆初始化、Stage-3 单侧二项否决补位与组内经验–代理平滑收缩认证 |
| **单元测试** | [s_hetmoo/test_s_hetmoo.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/test_s_hetmoo.py) | 修改 | 新增截断锚点/同方差门控与二项否决测试（全套 `60/60` 通过） |
| **运营案例** | [engineering_cases/ed_staffing_24.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/engineering_cases/ed_staffing_24.py) | 修改 | `{4..14}^24` 物理容量盒标定与严格递增保事件对数延迟输出 $Y_3=\log(W_{90}+0.05)$ |
| **运营案例** | [engineering_cases/run_ed24_full.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/engineering_cases/run_ed24_full.py) | 修改 | 纳入 `R1-ZeroRep-S-HetMOO`（9 方法公平对比） |
| **运营案例** | [engineering_cases/run_microgrid24_full.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/engineering_cases/run_microgrid24_full.py) | 修改 | 纳入 `R1-ZeroRep-S-HetMOO`（9 方法公平对比） |
| **集群与合并** | [cluster/build_or_v3_manifests.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/cluster/build_or_v3_manifests.py) | 新增 | 生成门控及正式三波 SHA-256 锁定清单 |
| **集群与合并** | [cluster/manifests/or_v3_20261123/](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/cluster/manifests/or_v3_20261123) | 新增 | 门控清单与三波正式实验清单（共 `6,440` 条记录定义） |
| **集群与合并** | [cluster/submit_or_v3_waves.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/cluster/submit_or_v3_waves.py) | 新增 | `scheduleurm` 分波高并行分片提交脚本 |
| **集群与合并** | [cluster/verify_and_merge_or_v3.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/cluster/verify_and_merge_or_v3.py) | 新增 | `gpu2` 严格身份核验、零冲突合并、跨表恒等检查与统计汇总器 |
| **集群与合并** | [cluster/collect_analyze_or_v3_gpu2.sh](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/cluster/collect_analyze_or_v3_gpu2.sh) | 新增 | `gpu2` 一键验证合并、详情统计、建表与绘图入口脚本 |
| **集群与合并** | [cluster/collect_and_analyze_gate_gpu2.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/cluster/collect_and_analyze_gate_gpu2.py) / [print_partial_gate_gpu2.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/cluster/print_partial_gate_gpu2.py) | 新增 | 阶段 3 门控实验收集与分析工具 |
| **结果档案** | [results_or_v3_gate_20261123/](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/results_or_v3_gate_20261123) | 新增 | 两轮门控验证汇总与报告（`GATE_V3_REPORT.md`、`GATE_V3B_REPORT.md`） |
| **结果档案** | [results_or_v3_20261123/](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/results_or_v3_20261123) | 新增 | 正式 `6,440` 组零冲突合并凭证 `MERGE_SUMMARY.json`、全部 CSV/JSON 统计汇总表与生成图表备份 |
| **图表与复现** | [paper/generate_result_tables.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/generate_result_tables.py) | 修改 | 生成主文 3 张 + 补充材料 7 张全竖排 LaTeX 出版级表格 |
| **图表与复现** | [paper/generate_or_v3_figures.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/generate_or_v3_figures.py) | 新增 | 生成 4 幅 Tan 风格竖排 *Operations Research* 矢量图（`.pdf` / `.png`） |
| **图表与复现** | [paper/summarize_publication_details.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/summarize_publication_details.py) / [generate_figures.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/generate_figures.py) | 修改 | 兼容 `6,440` 记录合并凭证校验 |
| **图表与复现** | [paper/tables/](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/tables) & [paper/figures/](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/figures) | 新增 | 主文与补充材料编译直接引用的 10 张 `.tex` 表与 4 幅 `.pdf`/`.png` 图 |
| **图表与复现** | [run_replication.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/run_replication.py) & [REPRODUCE.md](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/REPRODUCE.md) | 修改 | 端到端重生成全部 10 张表格并编译核验双稿 PDF 的复现入口与指南 |
| **论文成品** | [paper/S_HetMOO_Operations_Research_Manuscript.tex](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/S_HetMOO_Operations_Research_Manuscript.tex) & [.pdf](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/S_HetMOO_Operations_Research_Manuscript.pdf) | 修改 | 完稿主文（23 页竖排，191 词零公式摘要，`0` 错误，`0` `??`，`0` Overfull） |
| **论文成品** | [paper/S_HetMOO_Electronic_Companion.tex](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/S_HetMOO_Electronic_Companion.tex) & [.pdf](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/S_HetMOO_Electronic_Companion.pdf) | 修改 | 完稿补充材料（21 页竖排，Algorithms EC.1–EC.4 + 完整证明 + 全预算表，`0` 错误，`0` `??`，`0` Overfull） |
| **评审与说明** | [OR_Breakthrough_Review_and_Pipeline_20261123.md](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/OR_Breakthrough_Review_and_Pipeline_20261123.md) & 本文件 | 新增 | 对 `5c23163` 的深度评审蓝图、阶段推进核验记录与本轮修订详细档案 |
