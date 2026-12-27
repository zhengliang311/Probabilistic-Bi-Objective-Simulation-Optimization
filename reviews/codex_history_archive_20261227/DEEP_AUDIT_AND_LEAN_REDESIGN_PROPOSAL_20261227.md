# 项目全景复盘、Codex 三大历史对话深度剖析与精简破局研究方案（2026-12-27）

> **本地基线安全快照**：已完成全项目本地 Git Commit `cb47fc5`（分支 `codex/shetmoo-stage3-20261124`，含 932 个历史审阅/修订/结果文件与 `OR-v14` 全部产物，仅本地提交、未推送远端）。
> **已完整拉取并归档的三条 Codex 历史对话与外部设计文档**：均已整理至 `reviews/codex_history_archive_20261227/`。

---

## 一、已拉取的 Codex 历史对话与核心设计文档总清单

| 序号 | Codex 原始对话名 | Thread ID | 时间跨度 | 对话规模（纯人工消息 / 总轮次） | 本地归档路径 |
| :---: | :--- | :--- | :---: | :---: | :--- |
| **1** | **评审OR论文可发表性** | `019e2add-aaf7-7891-a897-c71c4a0cadc4` | 2026-05-15 → 2026-09-08 | 325 人工消息 / 351 轮（原日志 1.40 GB） | `01_评审OR论文可发表性_CURATED_HUMAN_LOG.md` / `KEY_ASST_01_pivotal.md` |
| **2** | **分析算法效果差原因** | `019f205b-1c97-7312-84e1-60a0381e3efd` | 2026-07-02 → 2026-07-23 | 90 人工消息 / 91 轮（原日志 51.7 MB） | `02_分析算法效果差原因_HUMAN_IDEAS.md` / `KEY_ASST_02_pivotal.md` |
| **3** | **审查并落地OR投稿方案** | `01a07f59-b70e-7182-87c7-77a13f4871f3` | 2026-09-08 → 2026-12-01 | 196 人工消息 / 1,271 轮（原日志 668.5 MB） | `03_审查并落地OR投稿方案_CURATED_HUMAN_LOG.md` / `KEY_ASST_03_pivotal.md` |
| **4** | **外部设计图与参考文稿** | Desktop + Tan Word 原稿 | 2022–2026 | 2 张用户结构剖面图 + `Desktop/main.pdf` + `supplement.pdf` + Tan `Section1–6` | `external_referenced_docs/` & `TAN_ORIGINAL_MANUSCRIPT_EXTRACTED.md` |

---

## 二、从三条历史对话还原出的“初心”与四次路线漂移复盘

通读三条 Codex 对话中的每一条人工设想与关键评审，以及 Tan 的原始 Word 文稿，可以极其清晰地看出**您的原始学术初心从未改变**，而项目之所以反复未达预期，是因为经历了四次明显的路线漂移：

### 2.1 您的原始学术初心（一以贯之的核心愿景）
1. **问题根基（承接 Tan 稿件设定，但投稿正文不引用未发表 Tan 稿）**：面向**巨大离散解空间**（$10^{10} \sim 10^{60}$）、**双目标随机仿真优化 + 物理机会约束**、**未知输入相关异方差（及非高斯尾险）**、**紧至中等仿真预算**（$N \in \{300, 500, 800\}$），允许跨设计共享与必要重复评价。
2. **核心直觉（您在对话中亲手提出的三大洞见）**：
   - *对话 1（2026-05-24）*：**对未知方差场也做类似 GP/结构化的平滑代理建模**（不要停留在粗糙的硬网格分区 VEPM）。
   - *对话 2（2026-07-13/14）& 对话 1（2026-08-11/29）*：在巨大离散空间下引入**大结构先验（可加性、正交性、稀疏性、主频性/有序剖面骨架）**，通过少量观测恢复低复杂度有效结构。
   - *对话 3（2026-09-24 / 10-16）*：回归**一般黑箱大离散域问题**，同时权衡“探索新设计”与“重复已有设计”，并追求**优美的理论收敛性质**，在人工与工程问题上的 **HV、GD、IGD、CVR** 全面压过最新外部基线与内部消融基线。

### 2.2 为什么 Codex 端与前几轮 Antigravity 推进均未完全达到预期？

| 演进阶段 | 代表版本 | 做了什么 | 为什么没有达到 *Operations Research* 理想预期 |
| :--- | :--- | :--- | :--- |
| **阶段 I（2026-05–09-08）** | `Final_Submission` → `DSC-HetEVSI` / `POSLS-KG`（对话 1 & 2） | 审计出旧稿 11 项理论漏洞后，锁死在“严格每点只评一次（$r=1$）”下做了 60+ 轮微门控与专家聚合 | **$r=1$ 撞上统计可识别性下界**：$(Y-\hat{\mu})^2 = \varepsilon^2 + (\mu-\hat{\mu})^2 + 2\varepsilon(\mu-\hat{\mu})$ 把均值误设当噪声；且保护全局 log-loss 不等于控制局部机会约束边界，单批核算爆炸到 11,152 核时 |
| **阶段 II（2026-09-08–10-16）** | `v2.0–v3.36` → `v4.0–v4.23`（对话 3 前半） | 先退化为 3,125 点已知相对方差线性特例；回归大域后又走向另一极端——每决赛点 512 次独立二项验证 | **预算与算力严重脱节**：总预算拉爆到 **8,192 次/臂**、单臂算力 **4–5.4 天**，嵌套 MC-KG 排序 68.8% 翻转，完全背离 300–800 次昂贵仿真预算 |
| **阶段 III（2026-11-19–12-01）** | `S-HetMOO` `OR-v1 → OR-v13`（对话 3 后半 + AGY） | 回归 300/500/800 预算，三阶段分配（微重复锚点 + 信赖域 + 决赛精筛） | **性能优势不锋利、内消融倒挂**：对 5 个外部基线 HV 仅 `14W/7L/29T`、IGD 仅赢 `23/60`；且**主方法在 HV 上显著输给自己的无重复消融 `R1-ZeroRep`（6 题 Holm 显著落败！）**；理论仅为固定样本条件恒等式，缺少真正的序列收敛定理 |
| **阶段 IV（2026-12-26）** | `SHetKG` `OR-v14`（最新 6,560 次未触碰种子 `200..219`） | 重写 Woodbury REML + SECTP + 统一双变量正态 `cHV-KG` | **外部对比实现跨越式飞跃（HV `136W/44T/0L`，10 题合成全部指标第一且 $>2.67\times$ 样本效率），但暴露出 4 项根本性结构缺陷**（见第三节逐条解剖！） |

---

## 三、对当前最新 `OR-v14`（`SHetKG`）的残酷客观诊断（为什么仍必须精简重构？）

基于 `results_or_v14_shetkg_20261226/` 的全量 6,560 次未触碰测试数据与 `s_hetmoo_v2/` 源码（共 **3,807 行 Python**）的逐行审计，发现四大硬伤，且每一条都有极其清晰的数学根因：

### 硬伤 1：**结构臃肿、像工程补丁堆叠（违反 OR 顶刊对简洁深刻的审美）**
当前 `s_hetmoo_v2/` 实际包含 **15 个互相耦合的工程规则与阈值**：
- `woodbury_reml.py`（976 行）：Woodbury REML + Huber 截断 $|r|\le 3$ + 前向 Rao 筛选 + 峰度封顶 Quasi-eBIC（目标 `4.5` / 约束 `2.0` 两个硬阈值）+ 高维纯线性截断（$d>8$）+ 聚合均值特征 $d^{-1/2}\sum(z_j-0.5)$ + 可识别性下限 $\max(18,\min(2d,48))$ + 确定性目标守卫 + 嵌套 Sobolev LRT（$1.5\log m$）+ ARD Bayes 因子（$>2.0$ nats）；
- `tail_process.py`（619 行）：LODO 下更新 + Probit 衰减 $c_i$ + 非对称右尾超额 $\Delta_q$ + James–Stein Bahadur 收缩 + 1D Probit MAP + Laplace 空间尾 GP + BMA（固定零权重 `0.50`）；
- `optimizer_v2.py`（925 行）：6 纯误差锚点 + 动态参考点填充 + EFI 切换 + Chick–Frazier 4 批包络 $b\in\{1,2,4,8\}$ + 4 路混合变异生成器 + Top-3 局部抛光。

**审稿人视角**：真正有原创价值的数学思想被埋在十几层启发式护栏下面，既显得像“拼凑”，又导致 $N=800$ 时单次运行壁钟耗时反弹至 `1,385 s`（与 `BoTorch` `1,495 s` 持平）。

### 硬伤 2：**内部消融严重倒挂——`SHetKG-FixedStage` 在大预算和工程题上反杀 `Full SHetKG`！**
真实数据铁证（未触碰种子 `200..219`）：
- **`ED-Staff-24`（$N=800$）**：`Full` HV `0.5375`（CVR `20.2%`，重复 `95.4` 次） vs **`FixedStage` HV `0.6113`（CVR `7.9%`，重复仅 `80.0` 次！）** — `FixedStage` 在 $U_\beta$ 上对 `Full` 取得 **Holm 显著胜利（$\Delta U = +0.3300, p_{\mathrm{Holm}} = 0.0279$）**！
- **`Microgrid-BESS-24`（$N=800$）**：`Full` HV `0.00587`（CVR `43.3%`，落后于 `BoTorch 0.00734` 与 `MORBO 0.00675`） vs **`FixedStage` HV `0.01035`（提升 +76%！CVR `27.3%`，全面碾压所有外部基线！）**
- **`HD-Nonlin-20`（$N=300$）**：`FixedStage` 在 HV 上对 `Full` **Holm 显著胜出（$p_{\mathrm{Holm}} = 0.0079$）**；在 `HD-Skewed-20`、`HD-Sparse-50`、`HD-Spectral-30` 的 $N=500$ 上 `FixedStage` 也同时拿到更高 HV 和更低 CVR！

**数学根因（极其深刻！）**：`SHetKG` 的 `cHV-KG` 是**时间平稳、无剩余预算视野（Horizon-Blind）的短视策略**！
1. 它在搜索中期（$t=100\dots 600$）就过早把 `95` 次重复浪费在**随后会被支配淘汰的中间前沿点**上（Obsolescence Waste）；
2. 而在预算尾声（$t=750\dots 800$）仍无视“剩余预算 $H_t = B - t$ 已无法认证新点”的事实，继续采入未认证的 $n_i=1$ 乐观噪声点进入最终前沿，拉爆终选 CVR！

### 硬伤 3：**`Het-RZDT2` 严重掉队（落后 `SAASBO` `-9.5 pp`、落后 `SHetKG-Hom` `-8.5 pp`）**
数据铁证：`Het-RZDT2` 上 `Full SHetKG` 在 $N=500/800$ 上疯狂花费 **`231/500`（46%）和 `360/800`（45%）次预算去重复**，HV 停在 `83.1%–85.2%`（而 `SAASBO` 为 `92.6%`，`SHetKG-Hom` 为 `91.6%`）。
**数学根因**：`optimizer_v2.py:715` 对未探索的新点用了有限步 `rho_batch` 衰减，导致尚未探索的第二个孤立可行岛（$P_{\mathrm{feas}} \approx 0.35\text{–}0.55 < 1-\beta = 0.75$）的探索得分趋近于 0，而第一座岛边界上 $P_{\mathrm{feas}}\approx 0.75$ 的旧点不断触发 `KG_rep` 峰值，造成**“单岛重复陷阱”**！

### 硬伤 4：**线性对数方差模型在真实工程非线性异方差上失效（`ED-Staff-24` 几乎退化为同方差、`Microgrid` 反而输给 `Hom`）**
数据铁证：
- `ED-Staff-24` 上 `nv3_mean = 0.10 / 0.15 / 0.25`（80%–90% 的运行根本没选出任何方差项，因为排队拥堵的异方差是非线性的，线性 Rao+eBIC 根本检不出！）；
- `Microgrid-BESS-24` 上一旦选出线性方差项（`nv3=1.15`），因为逆变器 3.10 MW 钳位导致方差呈非单调非线性突变，线性外推反而把边界方差估炸，导致 `SHetKG-Hom` 在 3 个预算上全线小幅高于 `Full`（$N=800$：`Hom` CVR `24.1%` vs `Full` `43.3%`）！

### 硬伤 5：**理论停留在“静态代数恒等式”，缺少真正的 *Operations Research* 序列收敛与最优性理论**
当前 `OR-v14` 的 Theorem 1–3 本质是“Woodbury 矩阵压缩恒等式 + Laplace 凹性 + 单步双变量正态 KG 闭式与极限”，**没有证明算法的渐近收敛性（$\mathrm{HV}\to\mathrm{HV}^*,\;\mathrm{GD}\to 0,\;\mathrm{IGD}\to 0,\;\mathrm{CVR}\to 0$）、没有有限样本简单遗憾（Simple Regret）率、也没有解释有限预算下“先探索、后认证”的最优视野律**。这正是冲刺 *Operations Research* 最缺的一锤定音的理论皇冠！

---

## 四、根本性破局方案：精简、统一、深理论的全新架构（`FH-HetKG` / 极简异方差机会约束知识梯度）

不再堆叠 15 个补丁！我们把整个算法压缩为**“一个统一生成模型 + 一个有限视野最优决策律”**，核心代码从 ~2,500 行逻辑精简至 **~600 行极净数学内核**，且从根源上同时解决上述 5 大硬伤：

### 支柱一：统一压缩联合异方差高斯过程（Unified Compressed Heteroscedastic GP，彻底删除 10 个线性筛选补丁！）
- **单一数学模型**：对每个输出 $k\in\{1,2,3\}$，均值与对数方差同时采用**结构化 ARD 高斯过程先验**（主效应可加核 + 低秩交互 ARD Matérn-5/2 核，天然融合您提出的**可加性 + 稀疏性**；有序域通过**单一精确边际似然 Bayes 因子**在原始盒坐标与正交 DCT-II 谱坐标间二选一，融合**正交性 + 主频性**）：
  $$f_k \sim \mathcal{GP}\!\bigl(\mu_{k,0},\, K_{f,k}\bigr), \qquad \eta_k = \log \sigma_k^2 \sim \mathcal{GP}\!\bigl(\eta_{k,0},\, \tau_{\eta,k}^2 K_{\eta,k}\bigr)$$
- **单一精确压缩目标函数**：直接最大化利用充分统计量 $(n_i, \bar{y}_{i,k}, \mathrm{SSE}_{i,k})$ 压缩到 $m \times m$ 的**精确联合 REML-Laplace 对数边际似然**（零信息损失！）：
  $$\mathcal{L}_{\mathrm{joint}}(\boldsymbol{\eta}_k) = -\frac{1}{2}\sum_{i=1}^m\bigl[(n_i-1)\eta_{i,k} + \mathrm{SSE}_{i,k}\,e^{-\eta_{i,k}}\bigr] - \frac{1}{2}\log|\mathbf{C}_k(\boldsymbol{\eta}_k)| - \frac{1}{2}\bar{\mathbf{y}}_k^\top\mathbf{P}_k(\boldsymbol{\eta}_k)\bar{\mathbf{y}}_k - \frac{1}{2\tau_{\eta,k}^2}\|\boldsymbol{\eta}_k-\eta_{k,0}\mathbf{1}\|_{\mathbf{K}_{\eta,k}^{-1}}^2$$
- **为什么立刻破局？**
  1. **彻底删掉 10 个补丁**：不再需要 Huber 截断、Rao 前向筛选、Quasi-eBIC、峰度 `4.5/2.0` 分档、高维线性截断、聚合特征补丁、可识别性下限、Sobolev 独立检验！
  2. **攻克工程非线性异方差**：非参数平滑 GP $\eta_k(x)$ 天然拟合 `ED-Staff-24` 的非线性排队方差与 `Microgrid-BESS-24` 的钳位方差，绝不像线性斜率那样在边界外推爆炸！
  3. **自动零过拟合保护**：在 `Homo-Null-20` 上，精确 Laplace 边际似然自动将振幅超参 $\tau_{\eta,k}^2 \to 0$（贝叶斯奥卡姆剃刀），零阈值实现同方差保护！

### 支柱二：单一严格凹 Probit 残差尾过程（Single Concave Semiparametric Tail GP，彻底删掉 4 层叠加尾校准！）
- 将约束物理越界概率统一写成：
  $$p(x) = \Pr_\xi\!\bigl(G(x,\xi) > \tau\bigr) = \Phi\!\Bigl(\frac{f_3(x) - \tau}{\exp(\eta_3(x)/2)} + \delta(x)\Bigr), \qquad \delta \sim \mathcal{GP}\!\bigl(0,\, \sigma_0^2 \mathbf{1}\mathbf{1}^\top + \tau_\delta^2 K_\delta\bigr)$$
- 常数核 $\sigma_0^2\mathbf{1}\mathbf{1}^\top$ 吸收全局偏态位移（如 `HD-Skewed-20`），空间核 $\tau_\delta^2 K_\delta$ 吸收局部钳位非高斯性（如 `Microgrid-BESS-24`）；在精确 LODO 条件下仅需一次严格凹的 6 步 Newton–Raphson，并在高斯问题上由 Laplace 证据自动收缩 $\sigma_0^2=\tau_\delta^2=0$。**删掉 $\Delta_q$、James–Stein Bahadur、1D MAP、固定 0.50 BMA 四个冗余补丁！**

### 支柱三：有限视野最优推迟与认证容量知识梯度（Finite-Horizon Deferral `FH-cHV-KG` — 核心 OR 理论创新！）
- 保留极其优雅的**尺度不变贝叶斯机会认证超体积效用 $U_\beta$** 与**精确双变量正态闭式 `KG_rep` / 极限 `EHVI * P_feas`**，但用严格的**有限视野 Bellman 推迟原理**取代短视 1 步/4 批拼接：
  1. **探索项采用剩余视野 $H_t = B - t$ 的真实多步价值**：在剩余预算 $H_t$ 充足时，未探索点 $x \notin \mathcal{U}_t$ 可在后续步骤获得完整验证，其价值等于多步极限 $\mathrm{EHVI}_t(x) \cdot P_{\mathrm{feas}}^{(t)}(x)$（直接打破 `Het-RZDT2` 单岛重复陷阱！）；当 $H_t$ 缩小时，其可达认证步数受 $H_t$ 硬约束而自动衰减。
  2. **复制项服从“推迟最优与认证容量律”（无需任何硬编码 10% 阶段比例！）**：定义当前活跃前沿（含已入选及高潜力待认证边缘点）所需的自适应认证容量 $N_{\mathrm{cert}}(\mathcal{A}_t) = \sum_{i\in\mathcal{A}_t} b_i^*(x_i)$（其中 $b_i^*$ 是令边际 `KG_rep` 降至停止阈值的精确复测次数）。
     - 当 $H_t > N_{\mathrm{cert}}(\mathcal{A}_t)$ 时，系统优先用全额视野探索前沿（仅在极少纯误差锚点或探索收益枯竭时才复制，彻底消灭中期对“即将被淘汰点”的 95 次无效复制！）；
     - 当 $H_t$ 逼近并落入 $N_{\mathrm{cert}}(\mathcal{A}_t)$ 时，有限视野拉格朗日影子价格自动触发，将剩余预算精确按 **`KG_rep(x_i; 1)` 边际收益递减律（多目标异方差机会认证 OCBA）** 精准注入真正的终选前沿！
  3. **一举三得**：
     - 在 `ED-Staff-24` / `Microgrid-BESS-24` 上自动达成甚至超越 `FixedStage` 的终选认证精度（且在预算 $N=300$ 时不浪费 17% 僵化初始化税！）；
     - 在 `Het-RZDT2` 上彻底解除单岛锁死，完整收复双岛前沿；
     - 在容易认证的合成题上只花极少终选复测，把更多预算留给前沿致密化（全面压低 GD 与 IGD！）。

### 支柱四：四条真正达到 *Operations Research* 顶刊水准的严密理论定理
1. **Theorem 1（精确 Woodbury 压缩与耦合均值–对数方差后验一致性）**：证明 $t \to m$ 压缩 REML 精确无损、联合 Laplace 后验严格良定，并给出有限样本集中率（随有效信息增益 $\gamma_N$ 而非 $|\mathcal{X}|=L^d$ 增长）。
2. **Theorem 2（尺度不变机会认证效用下的贝叶斯最优准入与双变量正态 KG 闭式理论）**：证明统一准入阈值 $P_{\mathrm{feas}} \ge 1-\beta$、闭式 `KG_rep` 的非负性/单调性/确定性归零性，以及 $\rho\to 1^-$ 精确坍缩至 $\mathrm{EHVI}\cdot P_{\mathrm{feas}}$（核心代数与单调性继续用 Lean 4 零 `sorry` 机器验证）。
3. **Theorem 3（有限视野前沿认证推迟最优性定理 — OR 特色原创理论！）**：在固定总预算 $B$ 的序贯决策模型下，严格证明**“推迟认证支配不等式（Deferral Dominance Inequality）”**——提前复制可能被未来支配的候选点会产生严格正的淘汰浪费，从而证明基于活跃前沿认证容量 $N_{\mathrm{cert}}(\mathcal{A}_t)$ 的视野感知策略严格支配短视固定权重策略。
4. **Theorem 4（几乎必然帕累托前沿收敛与简单遗憾上界）**：证明当预算 $B \to \infty$ 时，算法输出的机会认证前沿 $\widehat{\mathcal{P}}_B$ 满足：
   $$\mathrm{HV}(\widehat{\mathcal{P}}_B \cap \mathcal{F}^*) \xrightarrow{\text{a.s.}} \mathrm{HV}(\mathcal{P}^*), \quad \mathrm{GD}(\widehat{\mathcal{P}}_B, \mathcal{P}^*) \xrightarrow{\text{a.s.}} 0, \quad \mathrm{IGD}(\widehat{\mathcal{P}}_B, \mathcal{P}^*) \xrightarrow{\text{a.s.}} 0, \quad \mathrm{CVR}(\widehat{\mathcal{P}}_B) \xrightarrow{\text{a.s.}} 0,$$
   并给出有限样本可行超体积简单遗憾分解界，将 HV/IGD 损失显式拆解为均值误差、异方差估计误差、尾形误差与有限视野认证缺口。

---

## 五、严格防作弊、可逐步验证的分阶段执行管线（需您确认后启动）

> **铁律**：绝对禁止在已经看过的 `200..219` 测试种子上调参或复用为“未触碰结果”！一切研发与快速验证严格限于开发种子 **`100..104`**，冻结求解器 SHA-256 锁后，在**全新未触碰测试种子 `300..319`**（20 种子）上与 100% 未改动的 5 个已发表外部基线一次性正式决战！

| 阶段 | 具体目标与工作内容 | 严格硬门控（Go/No-Go 验收线） | 预计算力 |
| :--- | :--- | :--- | :--- |
| **Stage 1：极简内核原型与数学自检** | 在独立新包 `s_hetmoo_v3/` 实现 3 个干净核心文件（`joint_hetgp.py` + `tail_gp.py` + `fh_chv_kg.py`，总核心代码 $\le 800$ 行），完成数值梯度、Woodbury 精确性、Laplace 凹性、$\Phi_2$ 精度与快速运行（$N=800$ 壁钟 $<250$ s）单元测试 | 所有单元测试 100% PASS；无任何临时补丁阈值；单步决策毫秒级 | 本地 0 仿真 |
| **Stage 2：开发种子（`100..104`）四项硬门控快速验证** | 聚焦当前全部 4 个痛点题 + 2 个代表题（`Het-RZDT2`, `ED-Staff-24`, `Microgrid-BESS-24`, `HD-Nonlin-20`, `HD-Skewed-20`, `Homo-Null-20`），对比 `Full` vs 5 内部消融（`Hom/Gauss/Unrep/FixedStage/NoBasis`）与强基线 | **G1**：`Full` 在 `ED-Staff-24` & `Microgrid-BESS-24` 上全面追平/超越 `FixedStage` 且 HV/CVR/$U_\beta$ 压过全部外部基线；<br>**G2**：`Het-RZDT2` 突破 `92%+` HV（打赢 `SAASBO` 与 `Hom`）；<br>**G3**：`Homo-Null-20` 自动收缩零退化；<br>**G4**：`Full` 不在任何题上显著输给任何内部消融！ | `scheduleurm` HPC 并行（~15 分钟） |
| **Stage 3：冻结锁 + 完整理论证明（含 Lean 4 + SymPy）** | 锁定 `s_hetmoo_v3/FROZEN_LOCK_SHA256.json`（一字节不改），完成 Theorem 1–4 的完整严谨证明 + SymPy 符号核验 + Lean 4 零 `sorry` 机器校验 | 0 证明跳跃、0 符号冲突、代码与定理 100% 逐行一致 | 本地 |
| **Stage 4：全新未触碰 20 种子（`300..319`）全量正式实验** | 通过 `scheduleurm` 高并行分片运行全套 12 题 × 3 预算（`300/500/800`）×（主方法 + 5 外部基线 + 5 内部消融 + 完整迭代过程轨迹），在 HPC 端汇总并拉回轻量认证结果 | 100% 完整无 NaN 合并认证；评估 HV、GD、IGD、CVR、$U_\beta$ 及随仿真次数 $t$ 的收敛演化曲线 | `scheduleurm` 576 核集群（~2–3 小时） |
| **Stage 5：对标 *Operations Research* 标杆论文精写主文、EC 与顶刊级图表** | 严格参照 `E:\从Dell移动到X1\OR-JOC文献` 中 OR 已发表论文（Ankenman 2010、Salemi 2019、Wang 2025 等）的叙事逻辑、段落平铺直叙风格、公式逐行阐释与极简出版级图表风格（零代码字体、零冗余防御、零未发表 Tan 引用），完成 30 页主文 + EC 交付 | 全部 12 项稿件审计 0 错误、0 overfull、逐图逐表人工渲染核查通过 | 本地 |
