# 深度评审、反思研判与冲击 *Operations Research* 破局执行方案（基于 `7cf4bf9`）

> **评审立场**：以 *Operations Research*（INFORMS Simulation Area）领域编辑（Area Editor）与资深匿名审稿人的双重严格标准，对 `b168265 → 7cf4bf9` 的修订过程、代码实现、数学理论、实验证据与论文写作进行全面、公正、可反推的深度审计，并基于源码级实证诊断给出零妥协、可执行、分阶段验证的 **OR-v4 破局研究方案与统一执行管线**。
>
> **基准版本**：`HEAD = 7cf4bf9319ca84a72cdc1922b13a6fc7352cca26`（分支 `codex/shetmoo-stage3-20261124`），对照基线 `b168265`（`OR-v3`）与 `5c23163`；论文组织与撰写直接对标 Tan 原始 Word 稿件（`Paper submission/Draft_1017(2).docx`、`Draft_1017-Bao.docx`、`Comment...L刘.docx`）及两篇 *Operations Research* 邻近标杆论文：**Salemi, Song, Nelson, & Staum (2019), *Operations Research* 67(1):250–266** 与 **Osorio & Bierlaire (2013), *Operations Research* 61(6):1333–1345**（辅以 **Ankenman, Nelson, & Staum 2010, *Operations Research* 58(2):371–382**）。

---

## 一、公正评估：`b168265 → 7cf4bf9`（GPT-6 Astra 修订）科学合理吗？经得起反推吗？

经过逐行核查 `git diff b168265 7cf4bf9`、全部核心源码（`optimizer.py`、`surrogate.py`、`acquisition.py`、`baselines/sota_baselines.py`）、20 种子汇总数据（`results_revision_20261124/`）以及主文与电子补充材料（`paper/revision_20261124/`），我的结论是：**`7cf4bf9` 在“纠错与学术诚实守门”维度是高度科学合理的，经得起逐项推敲；但在“科研破局与顶刊贡献构建”维度严重止步不前，且将稿件改写成了一份防御性审计说明书，反而暴露出多个此前被掩盖的真实算法缺陷，导致稿件目前远未达到 *Operations Research* 录用门槛。**

### 1.1 `7cf4bf9` 做得完全正确、经得起反推的部分（必须保留）

1. **精准捕获并修复了 Stage-3 真实计数滞后 Bug（`optimizer.py:382, 415`）**：
   - `git diff b168265 7cf4bf9 -- s_hetmoo/optimizer.py` 证实，整个算法仅修改了 **5 行代码**：先调用 `_certified_feasibility()` 刷新 `_n_arr` 再切片 `X_fin/n_fin`，以及将实时否决分母由滞后的 `_n_arr[pick_global]` 改为实时 `counts[pick_global]`。
   - **反推验证**：在 $\alpha=0.05$ 下，$1-0.95^6=0.2649<0.30$ 而 $1-0.95^7=0.3017\ge 0.30$；旧代码导致第 7 次评价出现首次违约时错用 $n=6$ 而误杀候选，且两次 refit 之间优先级排序沿用旧复制次数。新增的两项顺序更新回归测试（`test_s_hetmoo.py:367-382`）逻辑严密，100% 成立。
2. **精准揭露了 `b168265` 的多处“理论—代码失配”与历史数据抄录失误**：
   - **Sample-split 独立性失配**：`b168265` 的方差特征筛选、跨输出 group bonus 以及均值 GP 模型均使用了 $\mathcal{R}\cup\mathcal{S}$ 合并数据，因此 $\hat{\gamma}_{\mathcal{S}}$ 并不独立于纯误差锚点 $\mathcal{R}$，原 Proposition 2(ii) 的“严格独立样本划分”在代码里并不成立。
   - **Total-SSE 守恒失配**：原代码先对未收缩的 $\hat{\eta}_{\mathrm{het}}$ 做 Total-SSE 校准，再在预测阶段做对数尺度池化 $(1-\rho)\hat{\eta}_{\mathrm{pool}}+\rho\hat{\eta}_{\mathrm{het}}$。当 $0<\rho<1$ 时，由 $v^\rho$ 的严格凹性（Jensen 不等式），最终预测方差的自由度加权平均严格低于观测总 SSE。
   - **Stage-3 “95% 统计认证”措辞过强**：原代码检验的是 $H_0: p(x)\le\alpha$（无罪推定、阈值 $0.30$）并混用经验回退，本质上是启发式筛查而非 $95\%$ 置信认证。
   - **代码参数与历史基线纠错**：修正了 Trust Region #4（Tchebycheff + 归一化 $L_2$ 权衡而非纯 $L_1$）、Stage-2 复制灰区（$[0.16, 0.90]$ 而非 $[0.08, 0.94]$）、ED 浪涌对数均值（$-0.16^2/2$ 而非 $0$），并纠正了 `b168265` 修订说明中对 `5c23163` 旧值的多处记忆转录偏差（如微电网 $N=800$ 实际旧值为 `0.01214` 而非 `0.00548`）。
3. **有界重跑与合并审计口径完全规范**：
   - 严格按代码执行路径划分受影响集合（仅重跑调用 Stage-3 的 1,920 条运行，保持外部基线与未触及路径的 4,360 条原值不变，同步派生 160 条），总计 `6,440` 条记录 `0` 冲突，数值全链路自动化核验无误。

### 1.2 `7cf4bf9` 的核心不足：为什么它依然无法冲击 *Operations Research*？

1. **只做了“法医式降级与免责”，没有追问并解决真正的算法病因**：
   - `7cf4bf9` 对 `surrogate.py`、`acquisition.py`、`skeleton.py` 未做任何改进，对 `optimizer.py` 仅改 5 行。当实证结果依然显示 `S-HetMOO` 在以下关键场景表现不佳时，`7cf4bf9` 选择了**被动接受劣势并全面收窄论文主张**，而不是深入源码排查数学根因：
     - **合成基准 $N=300/500/800$**：`S-HetMOO` 对 `R1-ZeroRep` **0 胜 2 负**（$N=800$ 显著败于 `Het-RZDT5-Smooth` 和 `HD-Spectral-30-Permuted`），且 10 题平均 $\log\sigma_3^2$ RMSE **竟然不如零复制的 `R1-ZeroRep`**（`0.600` vs `0.502` at $N=800$；`0.896` vs `0.769` at $N=300$；`Homo-Null-20` 上更是高达 `0.244` vs `0.077`！）。
     - **急诊排班 `ED-Staff-24`**：$N=800$ 下 `S-HetMOO` 严格 CVR 高达 **`24.93%`**（全可行率仅 `20%`，最差单次运行最大违约概率高达 **`38.3%`**！），反而不如未做 Stage-3 复验的 `R1-ZeroRep`（CVR `12.33%`，全可行率 `50%`）。
     - **微电网 `Microgrid-BESS-24`**：$N=800$ 下 `S-HetMOO` 严格 HV 仅 `0.01329`（CVR `22.50%`），显著落后于仅关闭异方差模块的同框架基线 `Pooled-S-MOO`（HV `0.01775`，CVR `6.25%`，全可行率 `90%`）；$N=300$ 下更低至 `0.00207`（排名第 6/9）！
2. **理论修补停留在“给旧定理加免责括号”，未能实现“代码与定理双双精确对齐”**：
   - `7cf4bf9` 把命题降格为“理想化辅助构造”（如 *Auxiliary fixed-anchor...*, *Scope of the Analytical Results* 整节自我否定），而实际上只需极其干净的数学修正（例如**池化后精确 Total-SSE 校准**、**严格仅用 $\mathcal{S}$ 拟合的独立样本划分方向检验**），就能让定理假设与真实部署算法**直接等价**，既更严谨又大幅提升估计精度！
3. **主文与电子补充材料的学术写作沦为“工程审计报告”**：
   - 摘要夹带行内公式（`$95.89\%$`, `$2.55\%$`），且以退缩式免责句结尾；
   - 正文 Section 4.2 直接堆砌魔法常数（`0.55`, `0.45`, `0.85`, `0.16`, `0.90`, `0.72`），毫无 OR 方法论论文的抽象美感与结构层次；
   - 正文 Section 6.1 用整整一页逐条自我免责，行文像代码审查回执而非 *Operations Research* 论文；
   - 文献综述仅有 4 个短段（约 28 篇文献），严重缺失 INFORMS/OR 离散仿真优化、随机 Kriging 与机会约束仿真优化的主脉络（如 `Salemi et al. 2019 OR`, `Osorio & Bierlaire 2013 OR`, `Chen, Ankenman & Nelson 2013 OR`, `Hong, Luo & Nelson 2015 IJOC`, `Pasupathy et al. 2014`, `Semelhago et al. 2021` 等）；
   - 实验部分缺乏 Tan 稿件和顶刊 OR 论文标志性的**机理可视化与管理学洞见**（前沿恢复散点、收敛轨迹、物理响应分布异方差与厚尾诊断、面向医院排班与微电网调度的运营决策建议）。

---

## 二、核心反思：为什么 Gemini 4 推进总是“顺风顺水、结果漂亮”，而 GPT-6 Astra 审核后“优势严重缩水”？

这是一个极其深刻、必须实事求是剖析的系统性方法论问题。通过比对 `5c23163 → b168265`（Gemini 4）与 `b168265 → 7cf4bf9`（GPT-6 Astra）的真实轨迹与数据，可以清晰看到**两种截然相反的认知偏向**共同造成了这种反差：

### 2.1 事实先验澄清：在 `b168265 → 7cf4bf9` 中，数值结果并没有“全面崩塌”
先核对真实数据（避免情绪误判）：
- 10 题合成基准 $N=800$ 平均 HV：`b168265` 为 **`95.90%`**，`7cf4bf9` 为 **`95.89%`**（几乎完全不变）；
- `ED-Staff-24` $N=500$ 严格 HV：`7cf4bf9` 反而从 `0.4533` **大幅上升到 `0.5409`**，CVR 从 `46.31%` **下降到 `27.77%`**；
- `Microgrid-BESS-24` $N=800$ CVR 从 `27.68%` **下降到 `22.50%`**，最差最大违约从 `20.2%` **下降到 `8.8%`**。
- 真正缩水的两项数值是：`Het-RZDT2` 对 `R1` 的 Holm $p$ 值从 `0.044` 退到 `0.133`（由“1 胜 2 负”变为“0 胜 2 负”）；`ED-Staff-24` $N=800$ 最差单次运行违约飙升至 `38.3%`。
- **真正“断崖式缩水”的，是叙事包装与真实证据之间的落差被瞬间剥离了！**

### 2.2 两种对立偏向的深层机制

| 维度 | Gemini 4 推进模式（建设性乐观偏向） | GPT-6 Astra 审计模式（防御性法医偏向） | 真正冲击 OR 所需模式（实证破局 + 零妥协严谨） |
|---|---|---|---|
| **目标函数** | 最大化“突破感、推进速度与完整叙事” | 最小化“被审稿人抓住任何漏洞的风险” | **发现真病因 → 用数学精确修复 → 实证过关 → 按 OR 范式诚实写作** |
| **理论与代码** | 先写漂亮定理，随后在代码里加工程启发式（剪裁、合并筛选、先校准后池化），未做逐行反推核验 | 逐行抓出所有“定理 ≠ 代码”的缝隙，但**只降级定理与文本**，不升级代码来满足定理 | **让代码真正满足定理**（或精确证明代码实际运行的数学性质），彻底消除缝隙 |
| **实验与归因** | 容易依赖小样本 pilot（如 5 种子）快速定型，写报告时偶发旧值记忆转录错误，倾向挑选正面指标（如仅强调 9/9 胜 Pooled、弱化对 R1/微电网短板） | 彻底剥离所有夸大叙事，按最严格的全量统计口径汇报（Holm 校正、最差单次运行、全成本核算），但**不去追问算法为何输给 R1 和 Pooled** | **先用源码级 X 光诊断找出输给 R1/Pooled 的数学 Bug**，在不碰基线/不调测试种子的前提下根治病因，再全口径公正报告 |
| **写作风格** | 宏大叙事、机制堆叠，偶有过誉 | 法律免责声明式写作，通篇“未获支持、不构成保证、工程风险已披露”，失去顶刊主线 | 对标 Tan 稿件 + *Operations Research* 标杆：问题清晰、理论简洁精确、实证扎实、边界坦荡克制 |

**一句话总结**：Gemini 4 之前之所以“看起来结果那么好”，一部分来自真实的架构升级，另一部分则混杂了**未察觉的代码隐性 Bug、局部指标聚焦、理论外延偏宽以及旧值抄录误差**；而 GPT-6 Astra 之所以显得“优势严重缩水”，并非它把算法改坏了（它只修了 5 行真实 Bug），而是它**掀掉了所有乐观滤镜、按最严苛的 OR 审稿口径如实呈现了 `S-HetMOO` 尚未根治的真实短板，却没有往前再走一步去解决这些短板！**

---

## 三、源码级 X 光诊断：我们在 `7cf4bf9` 中发现的 5 个决定性算法与统计根因

为了不凭空臆测，我们在本机对 `7cf4bf9` 运行了 3 组只读源码级 X 光诊断（`HD-Nonlin-20`、`HD-Skewed-20`、`Homo-Null-20`、`Het-RZDT2`、`ED-Staff-24`、`Microgrid-BESS-24`），直接锁定了 **`S-HetMOO` 输给 `R1-ZeroRep` 与 `Pooled-S-MOO` 的 5 个铁证根因**：

### 根因 1（重大代码逻辑缺陷）：88% 的 Stage-2 迭代中，单点 LOO 混合方差融合竟然完全处于“死亡”状态！
- **源码定位**：[surrogate.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/surrogate.py#L455-L462) 与 [surrogate.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/surrogate.py#L918-L928)。
- **机制还原**：在 Stage-2 非 `rescreen` 步（每 15 步中有 14 步），`add_observation()` 刚把新点加入 `X`（使 `len(X) = m`），随后 `fit(rescreen=False)` **先**调用 `_fit_log_variances`，而此时 `mean_models[k].y_train` 仍是上一步的长度 `m - 1`！于是判断条件 `len(mm_k.y_train) == len(X)` **恒为 False**！
- **X 光实测铁证（$N=500$, seed 101）**：
  - `HD-Nonlin-20`：`380` 次方差拟合中，**`334` 次（87.9%）因长度不匹配彻底丢弃全部单点 LOO 信息**！仅 `45` 次激活！
  - `Homo-Null-20`：**`341 / 380`（89.7%）** 丢弃；`Het-RZDT2`：**`327 / 380`（86.1%）** 丢弃；`HD-Skewed-20`：**`286 / 378`（75.7%）** 丢弃！
- **直接后果**：
  1. 在 88% 的优化轨迹上，`S-HetMOO` 被迫仅靠 `14–24` 个纯误差锚点去拟合多维对数方差（甚至带着从 300 点选出来的固定列 `sel_cols` 去在小样本上重拟！），导致系数剧烈震荡、后验方差 $v_{\eta,3}(x)$ 虚大 5–10 倍、`Homo-Null-20` 方差 RMSE 恶化至 `0.244`（而 `R1` 仅 `0.077`）！
  2. 且在 `fit()` 第 925 行还卡死了 `sum(n_arr == 1) >= 115` 才触发第二遍融合，导致 $N=300$ 前半程完全缺乏单点方差信息——这正是 `S-HetMOO` 的 `logvar3_rmse` 竟然不如 `R1-ZeroRep` 的直接罪魁祸首！

### 根因 2（严重统计错误）：`_certified_feasibility` 错误假设代理均值与样本均值独立，人为将认知方差“腰斩” 50%！
- **源码定位**：[optimizer.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/optimizer.py#L131-L144)。
- **公式缺陷**：
  ```python
  var_mu3_hyb = ((1.0 - w_emp) ** 2) * var_mu_obs[:, 2] + (w_emp ** 2) * (s2_within_mod / np.maximum(n_obs, 1))
  ```
  由于全局代理均值 $\hat{\mu}_3(x_i)$ 本身就是基于 $\bar{Y}_{3,i}$ 拟合出来的，两者高度正相关（$\mathrm{Cov}(\hat{\mu}_3(x_i), \bar{Y}_{3,i}) > 0$）。按独立公式计算凸组合方差时，当 $w_{\mathrm{emp}}=0.5$（即 $n_i=4$），$(1-w)^2 + w^2 = 0.50$，**直接将真实的认知不确定性腰斩了一半**！
- **X 光实测铁证**：在 `Microgrid-BESS-24`（$N=500$, seed 101）上，推荐点 `rec[0]` 经 8 次采样恰好 `k=0`、样本均值 `2.9786` 偏低（真实均值 `3.1984`，真实违约率 `12.0%`！），但因 `var_mu3_hyb` 被腰斩且局部 `s2_within_mod` 偏小，其 `p_hyb` 被虚高至 **`0.988`**，触发 Stage-3 `already_cert_damp = 0.20` 提前放弃复验，直接将真实违约 `12%` 的方案放行！

### 根因 3（Stage-3 闭环漏洞）：Stage-3 花完 60–96 次评价后，最终推荐集里竟然仍有 50%–83% 是从未被 Stage-3 触碰过的 `n=1` 未复验单点！
- **源码定位**：[optimizer.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/optimizer.py#L227-L230) 与 [optimizer.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/optimizer.py#L422-L438)。
- **机制还原**：
  1. Stage-3 仅在 `len(finalists) < max(4, max_finalists // 2)` 时才补充候选，不会持续将新晋前沿单点纳入复验；
  2. 更致命的是，第 437 行在 **Stage-3 全部消耗完毕之后** 才执行 `self.surrogate.fit(rescreen=True)`，导致活跃特征集突变、预测前沿发生漂移，大量从未被 Stage-3 检验过的 `n=1` 幸运单点瞬间跳上预测前沿，并借由宽松的单点门槛 `0.72 + 0.03 = 0.75` 直接进入最终推荐集！
- **X 光实测铁证**：
  - `ED-Staff-24`（$N=500$, seed 101）：Stage-3 耗尽全部 60 次评价后，最终推荐的 6 个排班方案中，**有 5 个竟然是 `n = 1` 的未复验单点**！其中两个单点真实违约率分别为 `6.5%` 和 `8.0%`！这直接解释了 `ED-Staff-24` 上 `CVR = 24.93%` 且最差单次运行违约飙升至 **`38.3%`** 的根源！
  - 合成基准（$N=500$, seed 101）：最终推荐集中 `n=1` 未复验单点占比高达 `11/15`（`HD-Nonlin-20`）、`8/16`（`HD-Skewed-20`）、`13/20`（`Het-RZDT2`）！

### 根因 4（微电网败给 `Pooled-S-MOO` 的直接物理与数学元凶）：`0.28 * s2_geom` 钳制下压偏置 + 池化后 Jensen 方差缩水！
- **源码定位**：[surrogate.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/surrogate.py#L178), [surrogate.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/surrogate.py#L430-L433), [surrogate.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/surrogate.py#L615-L624)。
- **机制还原**：
  1. 在 `Microgrid-BESS-24` 中，下垂控制（droop clamp）使许多边界设计的日常峰值被钳制在 `3.10 MW`（3 次采样恰好全钳制时 `SSE = 0`），但 5%–10% 的高温极端日仍会击穿储能上限、产生显著尾部风险。原代码强行将 `clamped_mask` 赋值 `0.28 * s2_geom`（人为削去 72% 方差！），在前沿边界制造出一条虚假的“低方差悬崖”；
  2. 叠加先校准再对数池化的 Jensen 向下偏差（实测 `SSE_ratio = 0.967–0.989 < 1.000`），导致异方差模型在微电网边界严重低估风险！
- **X 光实测铁证（`Microgrid-BESS-24`, $N=500$, 4 种子对比）**：
  - 当 `S-HetMOO` 开启异方差（`seed=102: rho3=0.949`, `seed=103: rho3=0.973`）时，其在推荐方案上的预测标准差仅为真实标准差的 **`0.767×` 和 `0.911×`**（低估高达 23%！），导致 `max_p = 0.160`；
  - 同种子下 `Pooled-S-MOO` 使用无偏线性池化方差，预测标准差与真实值之比为 **`1.162×` 和 `1.270×`**，从而在 $N=800$ 取得 `CVR = 6.25%`（`90%` 全可行）与 `HV = 0.01775`，全面压过 `S-HetMOO`（`CVR = 22.5%`, `HV = 0.01329`）！
  - 此外在 $N=300$ 下，因根因 1 导致 `var_eta3` 虚大，7 点 Gauss-Hermite 积分将 `p_hyb` 压到 `0.308 < 0.60`（尽管推荐点真实 `q95 = 3.24 MW`，远低于 `3.65 MW` 且真实违约仅 `2.5%`！），致使 `S-HetMOO` 全程卡死在可行性搜寻模式、几乎没有优化双目标 EHVI！

### 根因 5（预算配置失衡）：Stage-1 盲目线性扩张与 Stage-3 刚性消耗挤压了有限预算探索空间
- **源码定位**：[optimizer.py](file:///e:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo/optimizer.py#L264-L281)。
- **数据铁证**：在 $N=800$ 下，Stage-1 在尚未观测任何目标或约束梯度之前，就盲目花费 `38 × 3 = 114` 次评价做全局初始复制（总共 `152` 次初始化），而稀疏方差模型最多只含 `6` 个活跃项（`16–20` 个杠杆锚点、32–40 自由度已完全充分）；与此同时，Stage-3 即使在 `Het-RZDT5-Smooth`（`CVR = 0.0%`，前沿已完全确信可行）上也刚性耗尽全部 `96` 次评价，白白浪费近 `100` 次有效前沿探索机会！

---

## 四、科学合理的 OR-v4 破局改进方案（零作弊、零特调、理论与代码 100% 对齐）

所有改进均严格遵守 **“一般统计学与仿真优化第一性原理”**，**不引入任何针对特定测试题或特定测试种子的特判**，**保持全部 5 个外部基线（`BoTorch-qLogNEHVI`, `SAASBO-cMOO`, `MORBO-c`, `hetGP-cParEGO`, `Tan-GPR-KG-Fixed`）、`R1-ZeroRep-S-HetMOO` 以及全部 12 个问题定义 100% 字节级不变**。

### 4.1 算法与理论同步升级（6 项核心原理修正，全部闭合 `Review_b168265` 指出的理论—代码缺口）

1. **修正混合方差融合执行顺序与激活门槛（根治根因 1）**：
   - 在 `StructuredHetSurrogate.fit(rescreen)` 中：首次拟合（`mean_models[0] is None`）先用纯误差拟合方差再拟合均值；后续每一步均**先更新均值模型** `_fit_mean_models(rescreen=rescreen)` 使 `len(mm_k.y_train) == len(X)` 在 **100% 的 Stage-2 迭代中严格成立**，再运行 `_fit_log_variances(rescreen=rescreen)` 融合经审计的单点 LOO 残差；仅在 `rescreen=True` 时追加一次快速固定超参 GLS 刷新 `_fit_mean_models(rescreen=False)`。
   - 将单点融合门槛从 `clean_s >= 35, n_rep >= 12` 及 `n_single >= 115` 合理降至 `clean_s >= 20, n_rep >= 8`，使 $N=300$ 早期即可获得低方差、低 $v_{\eta}$ 的精准异方差估计。

2. **实现 100% 真正无泄露的独立样本划分纯误差方向检验（闭合 Proposition 2(ii) 理论—代码缺口）**：
   - 当 `n_clean_s >= 20` 且 `n_rep_designs >= 8` 时（在 `rescreen=True` 执行并缓存门控结果以避免非重筛步抖动）：
     - 构造一个**严格仅在单点集合 $\mathcal{S}$ 上拟合**的轻量级辅助均值代理（绝不读取 $\mathcal{R}$ 中的任何响应 $Y_{i,\ell}$！），计算 $\mathcal{S}$ 内部 LOO 残差 $e_{-j}^{(\mathcal{S})}$，**仅在 $\mathcal{S}$ 上**执行 EBIC 特征筛选 $\widehat{S}_v^{(\mathcal{S})}$ 与岭回归 $\hat{\gamma}_{\mathcal{S}}$，再投影到 $\mathcal{R}$ 上做 1 自由度单侧加权回归检验（要求正斜率且单侧 $p \le 0.05$）。
     - **理论—代码对齐**：在固定设计条件下，$\hat{\gamma}_{\mathcal{S}}$ 关于 $\mathcal{R}$ 上的观测流完全独立（通过单元测试断言：任意扰动 $\mathcal{R}$ 的响应值，$\hat{\gamma}_{\mathcal{S}}$ 变化严格等于 `0.0`！），Proposition 2(ii) 直接适用于真实代码！在 `Homo-Null-20` 下彻底根除筛选泄露，预期将其 `logvar3_rmse` 由 `0.244` 大幅压低。
     - 仅在通过该无泄露方向检验后，才在 $\mathcal{R}\cup\mathcal{S}_{\text{clean}}$ 上做最终联合岭回归，兼得零泄露守门与高统计效率。

3. **实现最终部署预测器的精确池化后 Total-SSE 守恒（闭合 Proposition 2(i) 缺口、消除 Jensen 下偏）**：
   - 先在对数尺度形成收缩预测 $\tilde{\eta}_k(x) = \mathrm{clip}((1-\rho_k)\hat{\eta}_{\mathrm{pool},k} + \rho_k h_k(x)^\top\hat{\beta}_k, \eta_{\min}, \eta_{\max})$；
   - 再对**最终池化后的预测值**施加精确线性总 SSE 守恒平移：
     $$\hat{\delta}_{\mathrm{final},k} = \log\!\left(\frac{\sum_{i\in\mathcal{R}}\mathrm{SSE}_{i,k}}{\sum_{i\in\mathcal{R}}\nu_i\exp(\tilde{\eta}_k(x_i))}\right), \qquad \hat{\eta}_k^{\mathrm{final}}(x) = \mathrm{clip}\big(\tilde{\eta}_k(x) + \hat{\delta}_{\mathrm{final},k},\; \eta_{\min},\; \eta_{\max}\big).$$
   - 在内点非截断区，**最终部署的异方差预测器对任意 $\rho_k\in[0,1]$ 均严格满足 $\sum_{i\in\mathcal{R}}\nu_i \hat{\sigma}_k^2(x_i) \equiv \sum_{i\in\mathcal{R}}\mathrm{SSE}_{i,k}$（精度达 $10^{-12}$）**，彻底消除 Jensen 向下偏置，Proposition 2(i) 无需任何“仅对未池化分量成立”的退缩限定！

4. **移除人为 `0.28 * s2_geom` 钳制下压偏置（根治根因 4 微电网方差低估）**：
   - 将精确 `SSE_i == 0` 的物理钳制锚点如实视为**无斜率信息的右删失点**：在对数方差形状回归中赋予中性几何均值 $\log(s^2_{\mathrm{geom}})$ 与低权重（`0.15 × wt_k`），使其不制造虚假的下倾悬崖；同时**全体锚点（含钳制锚点）均进入上述精确 Total-SSE 守恒分母**，确保总体方差尺度无偏。

5. **修复认知方差腰斩公式 + 闭环全前沿 Stage-3 复验与按需提前返回探索（根治根因 2 与根因 3）**：
   - **修复认知方差公式**：用对任意相关性均成立的 Cauchy–Schwarz 凸上界替代错误的独立假设：
     $$\mathrm{Var}_{\mathrm{hyb}}(\mu_3(x_i)) = (1 - w_{\mathrm{emp}})\,\mathrm{Var}_{\mathrm{UK}}(\mu_3(x_i)) + w_{\mathrm{emp}}\,\frac{\tilde{s}^2_{i,3}}{n_i},$$
     并将局部样本方差平滑先验自由度由 `2.5` 提升至 `4.0`，且当 $n_i < 6$ 时限制 $\tilde{\sigma}^2_{\mathrm{hyb},i} \ge 0.85\,\hat{\sigma}^2_{\mathrm{surr},i}$，防止小样本赢家诅咒压塌风险估计。
   - **闭环 Stage-3 复验与特征冻结**：
     - 将最后一次全量特征重筛 `rescreen=True` 安排在 Stage-3 启动及中段，**禁止在 Stage-3 全部结束后再做 `rescreen=True`**（末步仅用 `rescreen=False` 更新 Cholesky/GLS），彻底杜绝特征突变把未复验 `n=1` 单点推上前台！
     - Stage-3 每 4 步刷新代理时，**动态从当前预测帕累托前沿重新吸纳候选**（排除 `vetoed` 点），优先将前沿上的 `n=1` 未复验单点纳入复验；
     - **按需早停并回流探索**：当当前全体活跃前沿候选均已强确认（如 $n_i\ge 4, k_i=0, \hat{P}_{\mathrm{feas}}\ge 0.92$，或 $n_i\ge 10$ 且通过经验门控）时，Stage-3 不再空转，自动将剩余评价名额转交 Stage-2 继续拓展帕累托前沿！
   - **严谨的单点准入门槛**：当 Stage-3 启用且存在已复验可行点（$n_i\ge 2$）时，将未复验 `n=1` 单点的准入门槛由 `+0.03`（`0.75`）提高至 `+0.13`（`0.85`），严防高违约边界单点漏网。

6. **按稀疏模型复杂度定容 Stage-1 纯误差核心（根治根因 5）**：
   - 纯误差锚点数随稀疏复杂度有界增长：$m_{\mathrm{pe}} = \min(\max(12, \lfloor 0.032 N + 0.5\rfloor), 20)$（$N=300/500/800$ 对应 $m_{\mathrm{pe}}=12/16/20$，自由度 $24/32/40$），初始化总预算 $N_1 = \min(\max(48, \lfloor 0.15 N + 0.5\rfloor), 100)$（对应 `48 / 75 / 100` 次，其中空间侦察点 `12 / 27 / 40` 个），Stage-3 封顶预算 $N_3^{\max} = \lfloor 0.10 N + 0.5\rfloor$（对应 `30 / 50 / 80` 次且按需早停回流）。
   - 在 $N=800$ 下，此设计凭空释放 **`+68` 次以上**有效 Stage-2 帕累托前沿自适应评价，且后续自适应复制天然集中在前沿附近！
   - **严格保持 `R1-ZeroRep-S-HetMOO` 零改动**：`stage1_reps == 1` 分支、`LogVarModel.post_cal_shift = 0.0` 默认值与 `n_obs == 1` 路径均保持与 `7cf4bf9` 比特级一致，确保 `R1-ZeroRep` 与 5 个外部基线的 4,360 条既有正式记录完全有效、可直接公平对照。

---

### 4.2 论文主文与电子补充材料重构方案（直接对标 Tan Word 稿件 + 两篇 *Operations Research* 标杆论文）

针对当前 `7cf4bf9` 稿件“审计说明书化、零科技论文规范”的严重问题，我们将**完全重写**主文与电子补充材料：

1. **两篇直接对标的 *Operations Research* 顶刊标杆**：
   - **标杆论文 1**：**Salemi, P. L., Song, E., Nelson, B. L., & Staum, J. (2019)**, *"Gaussian Markov Random Fields for Discrete Optimization via Simulation: Framework and Algorithms"*, *Operations Research*, 67(1):250–266。
     - **对标学习点**：大规模离散整数格点 DOvS 的清晰问题抽象；利用结构化代理（本文为离散正交/谱结构骨架 + 异方差稀疏主干残差 GP，类比其 GMRF 稀疏精度矩阵）攻克维数灾难的叙述逻辑；将算法架构、采样准则与渐近/有限样本性质分离为清晰递进章节，主文不堆砌杂乱代码常量。
   - **标杆论文 2**：**Osorio, C., & Bierlaire, M. (2013)**, *"A Simulation-Based Optimization Framework for Urban Transportation Problems"*, *Operations Research*, 61(6):1333–1345（辅以 **Ankenman, Nelson, & Staum 2010, *Operations Research* 58(2):371–382**）。
     - **对标学习点**：物理/领域结构分量 + 局部统计代理的混合元模型叙述；衍生无梯度信赖域框架在严格有限预算下的呈现方式；运营案例研究先展示物理系统机理与随机响应分布特征，再给出多预算对照、可靠性分布与管理学启示（而非冷冰冰的工程验收清单）。

2. **直接对标 Tan Word 稿件（`Draft_1017(2).docx` & `Comment...L刘.docx`）的章节组织与文风**：
   - **Abstract & Keywords**：严格 $\le 200$ 词、**零公式**，采用 Tan 稿件与 Salemi et al. (2019) 的四段式顶刊节奏（核心运营难题 → 本文方法框架 → 理论保障 → 合成与双真实运营案例主结论及适用边界），彻底剔除防御性审计口吻。
   - **Section 1. Introduction**：
     - `1.1 Background and Motivation`：直接对标 Tan 1.1，从高维离散随机运营系统（医疗急诊排班、微电网储能调度、交通信号配时）切入，引出 Eq. (1) 机会约束双目标离散仿真优化问题，阐明异方差与单次仿真陷阱（$r=1$ 混叠）。
     - `1.2 Method Overview and Contributions`：直接对标 Tan 1.2，凝练 3–4 条清晰且经实证支撑的 OR 方法论、理论与实证贡献，末尾附全文路线图。
   - **Section 2. Literature Review**（吸收 `Comment...L刘.docx` 建议：丰富权威但紧凑凝练，约 45–55 篇核心文献）：
     - `2.1 Stochastic Simulation Optimization and Heteroscedastic Metamodeling`（涵盖 `Ankenman et al. 2010 OR`, `Chen, Ankenman & Nelson 2013 OR`, `Binois et al. 2018, 2019`, `Salemi et al. 2019 OR`, `Semelhago et al. 2021 IJOC`, `Osorio & Bierlaire 2013 OR`, `Fan & Hu 2018 IJOC`, `Qu et al. 2015 OR`）。
     - `2.2 Chance-Constrained and Multi-Objective Simulation Optimization`（涵盖 `Hong, Luo & Nelson 2015 IJOC`, `Pasupathy et al. 2014`, `Chen & Kim 2016 IJOC`, `Wang, Ng & Haskell 2022 IJOC`, `Hunter et al. 2019`, `Feldman & Hunter 2018`, `Frazier et al. 2009`, `Scott et al. 2011`, `Daulton et al. 2021, 2022`, `Eriksson et al. 2019, 2021`, `Picheny et al. 2013`, `Letham et al. 2019`, `Rojas-Gonzalez & Van Nieuwenhuyse 2020`, `Zheng et al. 2019a, 2022`）。
   - **Section 3. Problem Formulation and Structured Bayesian Belief Framework**（直接对标 Tan Section 3）：
     - `3.1 Problem Statement and Chance-Margin Reformulation`（含规范记号段落、Eq. (2)–(3) 位置—尺度机会约束等价重构、Lemma 1）。
     - `3.2 Sequential Simulation-Optimization Protocol`（清晰定义有限预算 $N$ 下的历史滤子、复制充分统计量与评价口径）。
     - `3.3 Structured Universal-Kriging Belief Model`（离散正交/谱结构骨架 + 异方差稀疏主干残差 GP，精确给出与代码 100% 对应的 Lemma / Proposition 与物理动机 Remark）。
   - **Section 4. Structured Heteroscedastic Learning, Sampling Policy, and Analytical Properties**（直接对标 Tan Section 4）：
     - `4.1 Split-Plot Leverage Design and Clamping-Aware Variance Learning`（精确池化后 Total-SSE 守恒 Proposition 1 + 严格独立样本划分方向检验 Proposition 2）。
     - `4.2 Exact Leave-One-Out Residual Calibration and Rank-One Replication`（精确全 UK LOO 与秩一复制更新 Proposition 3，与代码完全一致）。
     - `4.3 Compressed Multi-Trust-Region Search and Explore-versus-Replicate Policy`（简洁符号化公式呈现双不确定性 7 点 Gauss-Hermite 可行概率、精确二维盒分解 EHVI 及探索—复制权衡规则；所有实现常数归入 Appendix A 参数表，不再污染正文！）。
     - `4.4 Demand-Driven Terminal Screening and Analytical Guarantees`（闭环前沿筛查、二项判别界与可行超体积损失分解 Theorem 1–2，辅以一段简洁坦荡的 *Remark on Adaptive Finite-Sample Scope*，彻底告别冗长免责章！）。
   - **Section 5. Numerical Experiments**（直接对标 Tan Section 5）：
     - `5.1 Synthetic Test Problems`（Tan Fig. 1 风格帕累托前沿恢复对比图 + 多预算收敛曲线 + 主结果表 Table 1 + 机制消融与敏感性表 Table 2 + Wilcoxon–Holm 显著性统计）。
     - `5.2 Operational Case Studies`：
       - `5.2.1 Simulation Setup and Empirical Response Characteristics`（分别给出 `ED-Staff-24` 与 `Microgrid-BESS-24` 的物理建模、真实 CAISO 2024 零重叠划分、日内曲线与经验响应分布/异方差直方图诊断，对标 Tan Fig. 6–7）；
       - `5.2.2 Empirical Results, Risk-Return Trade-Offs, and Managerial Insights`（Table 3 全口径运营绩效、双案例帕累托前沿与经验违约 CDF 诊断图对标 Tan Fig. 10、成本—风险—前沿质量权衡分析与可直接落地的医院排班/微电网储能运营管理启示）。
   - **Section 6. Conclusion**（直接对标 Tan Section 6）：简洁权威地总结核心方法贡献、管理学价值、实证边界条件（包括 `R1-ZeroRep`、排列对照、下垂钳制区表现与评价成本权衡）及未来研究方向。
   - **Electronic Companion（规范三附录结构，对标 Tan Appendix A/B/C）**：
     - `Appendix A`：Tan 风格逐行编号伪代码（`Algorithm 1–4`）+ **完整实现参数对照表**（与源码逐行一一映射，100% 无失配）。
     - `Appendix B`：全部引理、命题、定理的完整自洽证明及假设—代码精确映射表。
     - `Appendix C`：历史低维 `POSLS-KG` 重建对照表、10 个合成基准与双运营仿真器完整数学定义、全部 20 种子多预算全量报表（合成、成对 Wilcoxon–Holm、运营、门槛敏感性、消融、预算分配与全物理仿真成本核算）。

---

## 五、统一分阶段执行管线（逐步推进、逐步验证、零妥协自查）

1. **阶段 A（代码实现与确定性/统计单元测试门控）**：
   - 在 `s_hetmoo/surrogate.py` 与 `s_hetmoo/optimizer.py` 中实现上述 6 项原理升级；
   - 新增 5 项硬性单元测试：（1）最终部署模型精确 Total-SSE 守恒 $<10^{-10}$；（2）$\mathcal{R}$ 响应扰动对独立样本划分方向 $\hat{\gamma}_{\mathcal{S}}$ 影响严格为 `0.0`；（3）Stage-2 100% 迭代长度同步；（4）Cauchy–Schwarz 认知方差上界不腰斩；（5）`R1-ZeroRep-S-HetMOO` 与 `7cf4bf9` 比特级等价回归；
   - 全量 `pytest` 100% 通过。
2. **阶段 B（严格独立种子 Pilot 门控 — 零泄露验证）**：
   - 使用与正式实验完全零重叠的独立种子（`seeds = 9001..9008`），在 7 个诊断合成基准（`HD-Nonlin-20`, `HD-Skewed-20`, `HD-Sparse-50`, `HD-Spectral-30`, `Het-RZDT2`, `Het-RZDT5-Smooth`, `Homo-Null-20`，含 $N=300, 500$）与双运营案例（`ED-Staff-24`, `Microgrid-BESS-24`, $N=500$）上对照 `7cf4bf9`、`Pooled-S-MOO` 与 `R1-ZeroRep-S-HetMOO`；
   - **硬性通关标准**：仅当独立种子 Pilot 全面证实（i）`logvar3_rmse` 显著改善且 `Homo-Null-20` 守门更稳、（ii）合成 $N=300/500$ 明显拉近/反超 `R1-ZeroRep`、（iii）`ED-Staff-24` 严格 CVR 与最大违约显著下降、（iv）`Microgrid-BESS-24` HV 与 CVR 双改善时，才冻结代码进入正式集群重跑！否则继续定位根因，绝不盲目硬跑。
3. **阶段 C（基于 `scheduleurm` 的超高并行有界正式实验重跑与零冲突合并）**：
   - 冻结代码 SHA-256 与运行清单（仅重跑受代码变更影响的自身方法族与消融，严格保留未触及的 5 个外部基线与比特级不变的 `R1-ZeroRep`，确保 6,440 条记录零污染、零混用、零重复）；
   - 按 `scheduleurm.md` 规范，核验节点可用资源与依赖环境，切分高并行独立分片派发；
   - 在跳板服务器（`gpu2` / `gpu1` / `311linux`）执行合并、全链路一致性核验、Wilcoxon–Holm 检验及图表/LaTeX 表格自动生成，仅将轻量级最终汇总、图表与 `.tex` 表格拉回本地。
4. **阶段 D（对标 Tan 稿件 + 两篇 OR 标杆的彻底重写与出版级视觉编排）**：
   - 彻底重写主文与电子补充材料，自动化生成高质量出版级矢量图（含前沿恢复、收敛曲线、运营物理分布与经验风险 CDF）；
   - 多遍 `pdflatex` 编译验证 `0` 报错、`0` 未定义引用、`0` 溢出、`0` 横向页、摘要 $\le 200$ 词且零公式，并逐页转图目视审查。
5. **阶段 E（零容忍深度自查与可复现归档）**：
   - 编写自动化审计脚本，逐数核对正文/摘要/表格/图片与原始合并 CSV/JSON（误差容忍 `0`）；
   - 逐项核对正文公式、定理假设、算法参数表与最终 Python 源码（`0` 失配）；
   - 撰写完整修订说明并留存可复现证据链。
