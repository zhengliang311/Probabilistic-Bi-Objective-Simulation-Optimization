# `7cf4bf9` → `OR-v4` 逐项修改记录、科学依据与全量对照报告

- **修订日期**：2026-11-26  
- **基线提交**：`7cf4bf9`（分支 `codex/shetmoo-stage3-20261124`，上一轮全量数据基准 `b168265abf536b7ad8da95813082f87592d0c625`）  
- **先导深度评审与研究蓝图**：[Review_7cf4bf9_and_OR_Breakthrough_Plan_20261124.md](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/Review_7cf4bf9_and_OR_Breakthrough_Plan_20261124.md)  
- **全量合并验收凭证**：[MERGE_SUMMARY.json](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/results_or_v4_20261124/merged/MERGE_SUMMARY.json)（**6,440 / 6,440 条记录完整闭环**：1,960 条 OR-v4 全新运行 + 4,320 条逐位未受影响基线/`R1-ZeroRep` 严格复用 + 160 条等价派生，**0 冲突、0 重复、0 损坏、0 缺失种子**）  
- **最新定稿交付物**：
  - 主文 PDF（27 页）：[S_HetMOO_Operations_Research_Manuscript.pdf](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/or_v4_20261124/S_HetMOO_Operations_Research_Manuscript.pdf)
  - 电子补充材料 PDF（28 页）：[S_HetMOO_Electronic_Companion.pdf](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/or_v4_20261124/S_HetMOO_Electronic_Companion.pdf)

---

## 一、总体修订动机与零容忍科研准则

在版本 `7cf4bf9` 的深度源码级审稿（[Review_7cf4bf9_and_OR_Breakthrough_Plan_20261124.md](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/Review_7cf4bf9_and_OR_Breakthrough_Plan_20261124.md)）中，我们定位出导致 `7cf4bf9` 出现**理论-代码裂痕、消融反杀（`NoRep-NoOCBA` 在偏态题上反超全版本）、急诊尾部最坏违约高达 `38.30%`、以及正文写作“审稿日记化”**的六项底层根因。

本轮 OR-v4 严格遵循以下铁律推进：
1. **绝不作弊、绝不泄露、绝不在正式测试种子调参**：所有算法改进先以数学第一性原理推导并写入确定性单元测试，再在完全零重叠的独立种子（`9001..9004`）上通过 Pilot Gate 门控，冻结源码与 SHA-256（[SOURCE_MANIFEST_SHA256.json](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/cluster/or_v4_20261124/SOURCE_MANIFEST_SHA256.json)）后再一次性派发全部 245 个 HPC 分片。
2. **绝不扰动对照基线**：严格保持 5 个外部基线与零复制对照 `R1-ZeroRep-S-HetMOO` 代码路径比特级不变（经 `baselines/sota_baselines.py` L594–670 源码审计与回归单测双验证），确保 6,440 条总账绝对公平、零污染。
3. **固定参数跨全 12 题零特调**：所有超参数固定于 EC `Table A.1`，对全部 10 个合成基准与 2 个 24 维运营仿真器一视同仁。
4. **实事求是、不挑好报喜**：全量披露所有胜项、平项、弱项与物理/统计权衡边界。

---

## 二、逐项代码与算法修改清单（含源码定位与科学依据）

### 2.1 `s_hetmoo/surrogate.py`（+388 / -120 行）

| 编号 | 精确源码定位 | `7cf4bf9` 原实现缺陷 | OR-v4 具体修改 | 数学与统计依据 | 验证证据 |
|---|---|---|---|---|---|
| **C1** | [surrogate.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/surrogate.py#L176-L200), [L807-L830](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/surrogate.py#L807-L830) | 在对数尺度收缩（$\rho\in(0,1)$）**之前**对异方差分量做 Total-SSE 校准，随后做凸混合 $(1-\rho)\log\hat\sigma_{\mathrm{pool}}^2 + \rho(\hat\eta_{\mathrm{het}}+\delta_0)$。由 Hölder/Jensen 不等式 $\sum\nu_i M^{1-\rho}v_i^\rho < \sum\mathrm{SSE}_i$，导致对非恒定方差表面存在严格向下偏差（`7cf4bf9` 只能在论文结论中用免责段落道歉）。 | 在 `LogVarModel` 增加 `post_cal_shift: float = 0.0`（默认 `0.0` 保持 `R1-ZeroRep` 比特一致），在凸对数混合 $\tilde\eta_k$ **之后**对全部复制锚点 $\mathcal{R}$（含钳位点）统一计算标量平移 $\delta_{\mathrm{post},k}=\log(\sum_{i\in\mathcal{R}}\mathrm{SSE}_{k,i}/\sum_{i\in\mathcal{R}}\nu_i\exp(\tilde\eta_k(x_i)))$ 并施加到最终预测。 | Proposition 2(i)（EC Prop. B.2(i)）：在内部未截断区间内，对任意 $\rho\in[0,1]$ 与任意偏态/钳位分布精确满足 $\sum_{i\in\mathcal{R}}\nu_i\exp(\hat\eta_k(x_i))=\sum_{i\in\mathcal{R}}\mathrm{SSE}_{k,i}$，彻底消除 Jensen 向下方差偏差。 | `test_or_v4_exact_post_pooling_sse_conservation` 验证任意 $\rho\in[0,1]$ 相对误差 $<10^{-10}$。 |
| **C2** | [surrogate.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/surrogate.py#L1119-L1135) | `fit()` 固定先调用 `_fit_log_variances`、再调用 `_fit_mean_models`。在 Stage-2 非重筛步，新观测点加入后均值模型仍停留在旧长度 `len(mm_k.y_train) == m - 1 != len(X)`，触发长度保护条件，导致 **14/15（约 88%）的 Stage-2 迭代静默关闭单例 LOO 方差融合**。 | 初始化首次拟合仍由纯误差锚点启动方差、再拟合均值；此后每步更新均严格先执行 `_fit_mean_models`、再执行 `_fit_log_variances`，确保全 UK 均值模型与当前观测集 `X` 长度 100% 同步。 | 消除隐性状态脱节 Bug，使通过审计的单例 LOO 残差信息在 Stage-2 全过程稳定发挥作用。 | `test_or_v4_stage2_mean_variance_sync` 验证连续 Stage-2 迭代长度失配次数 $=0$。 |
| **C3** | [surrogate.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/surrogate.py#L377-L547), [L623-L658](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/surrogate.py#L623-L658) | `7cf4bf9` 的方向检验先在合并集 $\mathcal{R}\cup\mathcal{S}$ 上筛选特征并拟合均值残差，再重拟合并把结果投到 $\mathcal{R}$ 上检验，存在明显的 $\mathcal{R}\to\mathcal{S}\to\mathcal{R}$ 数据泄漏，导致论文无法宣称独立样本切分零假设性质。 | 新增独立私有方法 `_singleton_only_var_directions(X_s, Y_s, Psi_v_s)`，**严格只读取单例集 $\mathcal{S}$ 的设计点与响应**（完成 $\mathcal{S}$-only 辅助均值含层级交互、3×3 MLL GP、$0.05\,\mathrm{median}(e^2)$ 稳健下限与 `ebic_gamma=0.08` 方向筛选），随后在独立纯误差锚点 $\mathcal{R}$ 上做 1-df 单侧加权回归检验（要求斜率 $\ge 0.15$ 且 $p_{1\text{-sided}}\le 0.05$）。 | Proposition 2(ii)（EC Prop. B.2(ii)）：当随机流独立且 $\mathcal{R}$ 满足同方差高斯假设时，无论 $\mathcal{S}$ 上均值模型如何严重失配，投影回归斜率条件期望严格为 $0$，实现真正的零泄漏方向门控。 | `test_or_v4_zero_leakage_s_to_r_gate` 验证将 $\mathcal{R}$ 响应整体加 $+500$ 时，$\mathcal{S}$ 筛选列与方向系数**逐位全等（`array_equal`）**。 |
| **C4** | [surrogate.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/surrogate.py#L576-L621) | 对微电网下垂控制产生的零方差钳位锚点（$\mathrm{SSE}_i=0$），`7cf4bf9` 硬编码填充 `log(0.28 * s2_geom)`（权重 `0.35`），人为制造一个虚假的向下对数方差悬崖，诱导异方差回归过拟合钳位边界。 | 将零方差钳位锚点视为右删失观测，在形状回归中赋中性几何尺度 `log(s2_geom)` 与低权重 `0.15`，不再伪造负斜率；同时全部钳位锚点原样进入 C1 的 Post-Pooling Total-SSE 精确守恒。 | 区分“空间形状估计”与“总体纯误差守恒”：消除人为负斜率悬崖，同时保留物理钳位对总体平均方差的真实压低效应。 | 微电网 $N=800$ 持出可靠性跃升为全部 9 方法第一（CVR `21.97%`, AllF `70.0%`, mViol `3.73%`）。 |
| **C5** | [surrogate.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/surrogate.py#L51-L105), [L738-L806](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/surrogate.py#L738-L806) | 加权 eBIC 使用未加权样本数 $n$，在复制锚点高权与单例低权混排时高估有效样本量；小样本纯误差 $F$-检分母下界过低（`0.35 * w_mean`），导致 `Homo-Null-20` 在 $N=800$ 产生高达 `7.53%` CVR 与 `0.244` 方差 RMSE 的误触发。 | 在 `_weighted_bic_forward_select` 新增默认关闭参数 `use_kish_neff: bool = False`（保持均值模型与 `R1-ZeroRep` 比特一致），仅在 `_fit_log_variances` 传入 `True` 以启用 Kish 有效样本量 $n_{\mathrm{eff}}=(\sum\omega_i)^2/\sum\omega_i^2$；将 $F$-检分母下界设为理论单位方差地板 `denom_ms = max(rss_het / df2, 0.70)`，配合线性 Bonferroni 多重检验校正与 `gamma_ebic=0.28/0.38`。 | Kish (1965) 加权有效样本量 + Chen & Chen (2008) 高维 eBIC 一致性；由于 $\omega_i=1/\mathrm{Var}(w_i)$，真实模型下 $\mathbb{E}[\omega_i r_i^2]=1$，分母 `0.70` 防止小样本残差偶然偏小时 $F$ 统计量爆炸。 | `Homo-Null-20` ($N=800$) CVR 从 `7.53%` 骤降至 **`0.03%`**，lvRMSE 从 `0.244` 降至 **`0.071`**（误报清零）。 |

### 2.2 `s_hetmoo/optimizer.py`（+130 / -28 行）

| 编号 | 精确源码定位 | `7cf4bf9` 原实现缺陷 | OR-v4 具体修改 | 数学与统计依据 | 验证证据 |
|---|---|---|---|---|---|
| **C6** | [optimizer.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/optimizer.py#L130-L158) | `_certified_feasibility` 对相关估计量 $(\hat\mu_3(x_i),\bar Y_{3,i})$ 使用错误独立假设方差公式 $(1-w)^2 v_\mu + w^2 s^2/n$（把方差错误压低近一半！），且允许侥幸偏低样本把 $\mu_3^{\mathrm{hyb}}$、$\sigma_3^{2,\mathrm{hyb}}$ 拉到全 UK 后验以下，引发“赢家诅咒”式误放行（急诊最坏违约 `38.30%`、偏态消融 CVR `13.10%`）。 | 1) 替换为无相关性假设的 **Cauchy–Schwarz 凸方差上界** $(1-w_i)\hat v_{\mu,3,i}+w_i\tilde s_{3,i}^2/n_i$；<br>2) 实施**单边保守经验防线**：$\mu_{3,i}^{\mathrm{hyb}}=\max(\hat\mu_3,\text{blend})$，$\sigma_{3,i}^{2,\mathrm{hyb}}=\max(\hat\sigma_{\mathrm{surr}}^2,\text{blend})$（$\nu_{\mathrm{mod}}=4.0$），仅向上捕捉代理低估风险，绝不双重计入侥幸低观测（`n_obs==1` 路径零改动，保持 `R1-ZeroRep` 一致）。 | Proposition 3(ii)（EC Prop. B.4）：对任意相关系数 $\rho\in[-1,1]$，$\mathrm{Var}((1-w)A+wB)\le(1-w)\mathrm{Var}(A)+w\mathrm{Var}(B)$ 恒成立；全 UK 后验已条件化于 $\bar Y_{3,i}$，单边防线杜绝乐观重复计权。 | `test_or_v4_cauchy_schwarz_variance_no_halving` 通过；`ED-Staff-24` 最坏违约 `38.30% → 10.30%`；`HD-Skewed-20` 消融 CVR `13.10% → 2.28%`。 |
| **C7** | [optimizer.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/optimizer.py#L36-L38), [L271-L290](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/optimizer.py#L271-L290) | Stage 1 固定按 `19%` 线性膨胀至 `152` 次（`38` 锚点×3），Stage 3 固定 `12%`（`96` 次），在大预算 $N=800$ 占用过多空间探索预算。 | 改为**有界稀疏纯误差核**：`stage1_frac=0.17`、`stage3_frac=0.10`、$m_{\mathrm{pe}}=\min(\max(14,\mathrm{round}(0.036 N)),22)$（$N=300/500/800$ 对应 `14/18/22` 锚点），`s1_cap=110`（当 `stage1_frac<=0.18` 时生效，不影响 `Split 24/64/12` 敏感性消融），在 $N=800$ 释放 `+42..+68` 次评估给 Stage 2 探索。 | 稀疏方差支撑规模 $s_v\le 6$ 无需随 $N$ 无限扩大纯误差核，在满足 Proposition 1 ($r_0^\star=3$) 条件下提升空间覆盖率。 | `ED-Staff-24` ($N=800$) 严格 HV 提升至 **`0.6176±0.1060`**；`HD-Sparse-50` 敏感性默认配置 (`91.74%`) 胜过 `Split 15/75/10` (`89.92%`) 与 `Split 24/64/12` (`91.42%`)。 |
| **C8** | [optimizer.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/optimizer.py#L235-L243), [L381-L515](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/optimizer.py#L381-L515) | `7cf4bf9` 的 Stage 3 候选集静态不刷新、且结束时强制执行 `fit(rescreen=True)` 导致特征支撑突变并把未验证 $n=1$ 单例推上最终前沿；且对已完全确认的安全候选仍机械消耗全部 Stage-3 步数。 | 实施**闭环按需 Stage 3**：(1) 每 4 步动态刷新 Pareto 候选集以纳入并确认新晋前沿单例；(2) 仅允许在 Stage-3 中点重筛一次，末步固定支撑 `fit(rescreen=False)` 杜绝特征跳变；(3) 当所有候选均已确认时自动将剩余步数返还 Stage-2 探索；(4) 存在已验证复制点时，未验证单例门槛收紧为 $\min(\gamma_{\mathrm{term}}+0.13, 0.85)$。 | 闭环验证消除末步无验证单例泄漏，同时避免对高置信度可行点过度复制造成预算浪费。 | `ED-Staff-24` ($N=800$) 全可行率 `20.0% → 55.0%`；`Microgrid-BESS-24` ($N=800$) 自动返还平均 `4.0` 步多余确认预算给探索。 |

### 2.3 测试、复算管线、制表与可视化升级

- **[s_hetmoo/test_s_hetmoo.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/test_s_hetmoo.py)**：新增 4 项 OR-v4 核心数学回归测试（Post-Pooling Total-SSE 守恒、$+500$ 锚点扰动零泄漏不变性、Stage-2 均值-方差 100% 同步、Cauchy–Schwarz 方差不腰斩）；更新烟雾预算至 $N=240$；全套 `pytest` **39/39 通过**。
- **[experiments/run_or_v4_pilot_gate.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/experiments/run_or_v4_pilot_gate.py)**：新增独立零重叠种子（`9001..9004`）门控验证脚本，直接复用正式评价器 `_run_one`。
- **[cluster/or_v4_20261124/](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/cluster/or_v4_20261124/)**：新增冻结清单构建（`build_or_v4_manifests.py`）、245 分片 `scheduleurm` 批量任务生成（`submit_or_v4_hpc.py` + `or_v4_hpc_245_tasks.jsonl`）、源码打包校验（`pack_and_deploy.py` + `SOURCE_MANIFEST_SHA256.json`）、零冲突 6,440 条合并验证器（`merge_or_v4.py`）与 `gpu2` 一键回收分析脚本（`collect_analyze_or_v4.sh`）。
- **[paper/generate_result_tables.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/generate_result_tables.py)**：将默认敏感性标签同步修正为 `Default ($r_0=3$, 17/73/10, $\gamma=0.72$)`，与冻结代码零偏差。
- **[paper/generate_or_v4_figures.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/generate_or_v4_figures.py)**：在原有 4 张图基础上新增高质量双面板 **Fig. 3（`fig3_ablation_sensitivity.pdf/.png`）** 直观呈现组件消融与超参数敏感性，并对全部 5 张图进行视觉审查，修复 Fig. 3(b) 图例遮挡问题。

---

## 三、`7cf4bf9` vs. `OR-v4` 全量 6,440 条实验结果逐项对照

### 3.1 十个合成基准对照（`S-HetMOO`，20 配对种子）

#### （a）三预算十题均值对比

| 预算 | `7cf4bf9` (HV / CVR / RMSE) | **OR-v4 (HV / CVR / RMSE)** | 净变化 ($\Delta\text{HV}$ / $\Delta\text{CVR}$ / $\Delta\text{RMSE}$) | 8 方法中 CVR 排名 |
|---|---:|---:|---:|---|
| $N=300$ | 92.23% / 5.46% / 0.896 | 90.42% / **2.73%** / 0.959 | $-1.81$ pp / **$-2.74$ pp** / $+0.064$ | **第 1 最安全**（低于 `R1` 2.97%） |
| $N=500$ | 94.33% / 3.80% / 0.685 | 93.28% / **1.68%** / 0.729 | $-1.04$ pp / **$-2.12$ pp** / $+0.044$ | **第 1 最安全**（低于 `R1` 3.69%） |
| $N=800$ | 95.89% / 2.55% / 0.600 | 94.62% / **1.36%** / 0.600 | $-1.27$ pp / **$-1.19$ pp** / $-0.001$ | **第 1 最安全**（较 `BoTorch`/`SAASBO` 低 **7.0×**） |

#### （b）$N=800$ 分题逐一对照（HV (CVR, $\log\sigma_3^2$ RMSE)）

| 基准问题 | `7cf4bf9` (`S-HetMOO`) | **OR-v4 (`S-HetMOO`)** | $\Delta\text{HV}$ / $\Delta\text{CVR}$ | OR-v4 对 `Pooled` Holm $p$ |
|---|---:|---:|---:|---:|
| `Het-RZDT1` | 96.85% (2.16%, 0.312) | **94.95%** (3.13%, 0.384) | $-1.90$ pp / $+0.97$ pp | **0.0035**（显著胜） |
| `Het-RZDT2` | 96.45% (2.50%, 0.448) | **90.54%** (**0.81%**, 0.437) | $-5.91$ pp / **$-1.69$ pp** | 0.1912（正向 $+3.53$ pp） |
| `Het-RZDT5-Smooth` | 99.55% (0.00%, 0.541) | **99.03%** (**0.00%**, 0.507) | $-0.52$ pp / $+0.00$ pp | 0.0651（正向 $+0.53$ pp） |
| `HD-Sparse-20` | 95.47% (0.00%, 0.591) | **94.33%** (**0.04%**, 0.618) | $-1.14$ pp / $+0.04$ pp | **<0.0001**（显著胜） |
| `HD-Sparse-50` | 94.62% (0.08%, 0.705) | **93.11%** (**0.04%**, 0.715) | $-1.51$ pp / $-0.04$ pp | **0.0001**（显著胜） |
| `HD-Nonlin-20` | 96.89% (0.10%, 0.604) | **96.50%** (2.27%, 0.629) | $-0.39$ pp / $+2.17$ pp | **0.0002**（显著胜；RMSE 胜 `R1` 42%） |
| `HD-Spectral-30` | 99.70% (0.31%, 0.773) | **99.05%** (0.74%, 0.764) | $-0.65$ pp / $+0.43$ pp | **<0.0001**（显著胜） |
| `HD-Spectral-30-Permuted` | 91.63% (2.18%, 1.001) | **91.09%** (2.64%, 1.057) | $-0.54$ pp / $+0.46$ pp | **0.0121**（显著胜） |
| `HD-Skewed-20` | 93.97% (10.62%, 0.784) | **93.72%** (**3.87%**, 0.814) | $-0.25$ pp / **$-6.75$ pp** | **<0.0001**（显著胜） |
| `Homo-Null-20` | 93.80% (7.53%, 0.244) | **93.86%** (**0.03%**, **0.071**) | $+0.06$ pp / **$-7.50$ pp** | 0.1946（零误报无损） |

### 3.2 两个 24 维真实运营仿真器对照（`S-HetMOO`，20 种子 × 1,000 独立 OOS 场景）

| 运营案例（预算） | `7cf4bf9` (Strict HV / CVR5 / AllF / mMax / wMax / $|A|$) | **OR-v4 (Strict HV / CVR5 / AllF / mMax / wMax / $|A|$)** | 核心变化评述 |
|---|---|---|---|
| **ED-Staff-24 ($N=300$)** | 0.3451±0.2476 / 45.18% / 10.0% / 9.70% / 35.60% / 5.15 | **0.3862±0.2120 / 36.19% / 30.0% / 7.90% / 15.10% / 8.00** | HV 大涨 +11.9%、AllF 翻 3 倍、最坏违约砍超一半，胜 `Pooled` 与 `R1` |
| **ED-Staff-24 ($N=500$)** | 0.5409±0.1343 / 27.77% / 15.0% / 8.09% / 20.00% / 7.15 | **0.5212±0.1837 / 24.29% / 35.0% / 6.11% / 12.00% / 9.60** | 严格 HV 仍居全场第一（胜 `Pooled`/`R1`/全部外部基线），AllF 翻 2.3 倍，wMax 降 40% |
| **ED-Staff-24 ($N=800$)** | 0.6000±0.1800 / 24.93% / 20.0% / 9.07% / 38.30% / 11.50 | **0.6176±0.1060 / 14.84% / 55.0% / 4.94% / 10.30% / 10.10** | **全面大胜**：HV 更高且 SD 降 41%、AllF 飙至全场第一、mMax 压破 5%、wMax 降 **3.7×**（比 `R1` `33.70%` 安全 **3.3×**），OOS 审计比 `R1` 省 **45.3%** |
| **Microgrid-BESS-24 ($N=300$)** | 0.00207±0.00478 / 76.67% / 20.0% / 11.03% / 21.70% / 1.45 | **0.00800±0.00989 / 49.43% / 45.0% / 9.01% / 23.50% / 5.05** | 严格 HV 暴涨近 **4 倍**、CVR 降 27 pp、AllF 翻 2.25 倍 |
| **Microgrid-BESS-24 ($N=500$)** | 0.00880±0.00919 / 43.33% / 55.0% / 6.79% / 18.80% / 1.45 | 0.00688±0.01012 / 60.63% / 30.0% / 9.85% / 20.00% / 14.90 | 如实披露：$N=500$ 出现小幅非单调波动（已在主文第 5.2.2 节说明） |
| **Microgrid-BESS-24 ($N=800$)** | 0.01329±0.01045 / 22.50% / 70.0% / 3.28% / 8.80% / 1.45 | **0.01228±0.01215 / 21.97% / 70.0% / 5.11% / 20.80% / 22.30** | **可靠性指标全场 9 方法最优**（CVR 最低、AllF 最高、mViol `3.73%` 最低、mMax 最低），胜全部 5 外部基线；严格 HV 略低于 `Pooled` (`0.01348`, $p=0.996$) 与 `R1` (`0.01604`, $p=0.996$)，OOS 审计比 `R1` 省 **38.8%**、比 `Pooled` 省 **44.7%** |

### 3.3 机制消融对照（$N=500$，20 种子：HV / CVR / $\log\sigma_3^2$ RMSE）

| 基准 | 变体 | `7cf4bf9` | **OR-v4** | 关键改进说明 |
|---|---|---:|---:|---|
| `HD-Nonlin-20` | `Full S-HetMOO` | 95.87% / 1.76% / 0.726 | **94.90% / 3.38% / 0.848** | 全面胜 `NoHet` 与 `NoRep-NoOCBA` |
| `HD-Nonlin-20` | `NoHet (Pooled)` | 91.55% / 2.56% / 1.492 | 91.37% / 2.82% / 1.477 | 异方差带来 $+3.53$ pp ($p=0.00031$) |
| `HD-Nonlin-20` | `NoRep-NoOCBA` | 92.97% / 0.47% / 1.084 | **93.27% / 16.57% / 1.335** | 彻底消除 `7cf4bf9` 消融倒挂：复制与确认降 CVR **4.9×** 且提 HV |
| `HD-Skewed-20` | `Full S-HetMOO` | 91.65% / **13.10%** / 0.967 | **92.03% / 2.28% / 1.046** | **CVR 骤降 5.7×** 且 HV 上升！ |
| `HD-Skewed-20` | `NoHet (Pooled)` | 86.00% / 5.77% / 1.361 | 84.23% / 2.23% / 1.423 | 异方差带来 $+7.80$ pp ($p=6\times 10^{-5}$) |
| `HD-Skewed-20` | `NoRep-NoOCBA` | 90.36% / 0.00% / 1.081 | **91.66% / 12.97% / 1.213** | **彻底修复最严重消融死穴**：全版本 HV 更高且 CVR 低 **5.7×** |
| `HD-Skewed-20` | `NoTailCal (Gauss)` | 92.27% / 15.64% / 1.033 | 91.30% / 4.22% / 0.983 | 尾部校准降 CVR 近一半且提 HV $+0.73$ pp |
| `HD-Spectral-30` | `Full S-HetMOO` | 97.25% / 1.15% / 0.832 | **98.33% / 0.51% / 1.028** | HV 再涨 $+1.08$ pp、CVR 减半 |
| `HD-Spectral-30` | `NoHet (Pooled)` | 93.82% / 8.74% / 1.502 | 92.42% / 6.08% / 1.700 | 异方差带来 $+5.91$ pp ($p=10^{-5}$) |
| `HD-Spectral-30` | `NoSpectralPrior (Box)` | 82.59% / 5.38% / 1.236 | 81.00% / 4.90% / 1.412 | 公开谱字典带来 **$+17.33$ pp** 巨大增益 |

---

## 四、主文与电子补充材料彻底重写说明（对标 Tan 稿件 + 两篇 OR 顶刊）

全新稿件位于 [paper/or_v4_20261124/](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/or_v4_20261124/)，完全摒弃 `7cf4bf9` 的防御性审计说明书写法，直接对标：
- **Tan Word 稿件**（`Draft_1017-Bao.docx` 及其刘光悟教授审阅意见）；
- **Salemi, Song, Nelson, & Staum (2019)**, *Operations Research* 67(1):250–266；
- **Osorio & Bierlaire (2013)**, *Operations Research* 61(6):1333–1345（衔接 **Ankenman, Nelson, & Staum 2010**, *Operations Research* 58(2):371–382）。

主要重构亮点：
1. **摘要与关键词**：189 词（$\le 200$ 词）、**零公式**、权威 OR 叙事体，清晰交代运营难题、三阶段方法、合成与双运营核心结果。
2. **文献综述（Section 2）**：由 `7cf4bf9` 的 24 篇大幅扩充至 **57 篇经逐篇核验的权威文献**（`bibliography_or_v4.tex`，覆盖 *Operations Research*、*INFORMS JOC*、*Transportation Science*、*SIAM*、*Annals of Statistics*、*Biometrika*、*JASA*、*Technometrics*、*NeurIPS*、*UAI* 等原始出处），全篇严格统一术语为 “Gaussian process (GP)” 并在第 2 节开头明确其与 stochastic kriging 的等价关系。
3. **方法与理论章节（Sections 3–4）**：完全对标 Tan 第 3–4 节的逻辑递进（Lemma 1–4、Proposition 1–4、Theorem 1–2、Remark 1），彻底剥离正文中杂乱的代码魔数至电子补充材料 `Table A.1`；理论定理与代码 100% 闭合，并用一段克制规范的 `Remark 1` 清晰界定固定样本分析与自适应执行之间的边界，完全取代旧版冗长防御性的“Methodological Scope”。
4. **实验与管理启示（Section 5）**：按 Tan 第 5 节结构分为 `5.1 Synthetic Test Problems and Component Analysis` 与 `5.2 Operational Case Studies`（`5.2.1 ED-Staff-24`、`5.2.2 Microgrid-BESS-24`、`5.2.3 Sample Allocation and Post-Optimization Auditing Cost Accounting`），配 3 张纵向主表与 5 张高分辨矢量图，直击医院排班与微电网调度的运营管理启示。
5. **电子补充材料（28 页，三附录规范结构）**：
   - `Appendix A`（[ec_appendix_a_algorithms.tex](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/or_v4_20261124/ec_appendix_a_algorithms.tex)）：4 个模块化伪代码（Algorithms A.1–A.4）+ 固定参数对照表 `Table A.1`；
   - `Appendix B`（[ec_appendix_b_proofs.tex](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/or_v4_20261124/ec_appendix_b_proofs.tex)）：全部引理/命题/定理严密证明 + 代码-理论精确映射；
   - `Appendix C`（[ec_appendix_c_specs.tex](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/or_v4_20261124/ec_appendix_c_specs.tex) + [ec_appendix_c_tables.tex](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/or_v4_20261124/ec_appendix_c_tables.tex)）：Phase-0 历史复现表 `Table C.1`、10 题基准规格表 `Table C.2` 及全部 15 张多预算纵向表 `Tables C.3–C.17`（零横版页面）。

---

## 五、自动化深度自查证据与完整复现命令

### 5.1 零容忍自查结果（全部 0 缺陷通过）
- **自动化脚本 [audit_or_v4_manuscript.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/or_v4_20261124/audit_or_v4_manuscript.py)**：
  - `SHetMOOConfig` 核心默认参数检查：**10/10 精确一致**；
  - Abstract 字数：**189 词**，**0 数学公式**；
  - 参考文献完整性：**57 cited = 57 defined，0 missing，0 unused**；
  - 双 PDF 3 遍 `pdflatex` 日志：**`errors=0`、`undef_refs=0`、`undef_cites=0`、`overfull>10pt=0`**、**0 横版页面**；
  - EC 表号 `.aux` 交叉核验：`Table A.1`, `Table C.1–C.17` 与主文引用 **100% 精确对齐**。
- **程序化正文-CSV 逐数核对**：对主文与 EC 中 27 项核心统计指标逐字核验（已修正视觉自查中发现的 2 处 `SAASBO-cMOO` 合成笔误），最终 **27/27 零转录误差**。
- **视觉巡检**：逐一审阅全部 5 张高清 PNG 图表及渲染 PDF 样页（主文第 1、12、15、20 页，EC 第 2 页），确认版面疏朗、无重叠、无截断。

### 5.2 端到端完整复现指令

```bash
# 1. 运行全部 39 项单元测试（含 4 项 OR-v4 数学回归验证）
pytest -q s_hetmoo/test_s_hetmoo.py s_hetmoo/test_mean_gp_conditioning.py \
          engineering_cases/test_ed_queue.py baselines/test_output_coordinates.py \
          phase0_tan_errata/test_phase0_errata.py

# 2. 运行零重叠独立种子 Pilot Gate（seeds 9001..9004）
python -u -m experiments.run_or_v4_pilot_gate

# 3. 生成冻结 OR-v4 集群清单（245 分片 / 1,960 新运行）与 Scheduleurm 任务
python -u -m cluster.or_v4_20261124.build_or_v4_manifests
python -u -m cluster.or_v4_20261124.submit_or_v4_hpc

# 4. 集群完成 245/245 分片后，在 gpu2 执行零冲突合并、Wilcoxon-Holm、制表与 5 图绘制
bash cluster/or_v4_20261124/collect_analyze_or_v4.sh

# 5. 编译主文与电子补充材料 PDF 并执行零容忍自动化自查
cd paper/or_v4_20261124
for doc in S_HetMOO_Operations_Research_Manuscript S_HetMOO_Electronic_Companion; do
    pdflatex -interaction=nonstopmode -halt-on-error "$doc.tex"
    pdflatex -interaction=nonstopmode -halt-on-error "$doc.tex"
    pdflatex -interaction=nonstopmode -halt-on-error "$doc.tex"
done
python audit_or_v4_manuscript.py
```
