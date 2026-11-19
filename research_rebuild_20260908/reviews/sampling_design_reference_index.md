# 公开采样设计诊断：一手来源索引

核对日期：2026-09-09。先读取本地 `OR_ConstrainedBiObjectives_v2.0/References_v2.0.md`，其中 C14 已列 SPEED；随后只使用作者、官方会议/出版社和作者机构来源核对。以下不是新颖性穷尽检索，也不将被引定理自动移植到本项目。

| 来源 | 本次实际核对 | 可支持的范围及不可外推之处 |
|---|---|---|
| J. Kiefer and J. Wolfowitz (1960), *The Equivalence of Two Extremum Problems*, Canadian Journal of Mathematics 12, 363–366, DOI 10.4153/CJM-1960-030-4。 [出版社原文 PDF](https://www.cambridge.org/core/services/aop-cambridge-core/content/view/B8B0626C11F52B0FD8C67C5D54BDDD43/S0008414X00010002a.pdf/the-equivalence-of-two-extremum-problems.pdf) | 阅读 4 页原文的测度类、信息矩阵、极值问题与末页整数比例/一般测度的区别。 | 核对经典行列式与最大预测方差等价的对象。原文的测度优化不证明本次固定唯一点数、无重复子集贪心全局最优。 |
| S. Boyd and L. Vandenberghe, *Convex Optimization*, 作者官方课件第 7 章 Statistical Estimation。 [Stanford 官方 PDF](https://web.stanford.edu/~boyd/cvxbook/bv_cvxslides.pdf) | 核对实验设计的信息逆矩阵、估计协方差及整数设计的连续放松说明。未以下载失败的整本书 PDF 冒充已读。 | 支持标准术语及放松/整数问题的区别；不是当前算法的原创新定理来源。本文中的行列式恒等式和 63 主子式判据另给自含证明。 |
| W. G. Cochran (1934), *The distribution of quadratic forms in a normal system, with applications to the analysis of covariance*, Mathematical Proceedings of the Cambridge Philosophical Society 30(2), 178–191, DOI 10.1017/S0305004100016595。 [出版社官方页面](https://www.cambridge.org/core/journals/mathematical-proceedings-of-the-cambridge-philosophical-society/article/abs/distribution-of-quadratic-forms-in-a-normal-system-with-applications-to-the-analysis-of-covariance/FCF2DDAA07FB7CBB85DF06ABF7A3304B) | 核对题名、作者、1934 年卷期页码、DOI 及关于正态二次型联合分布的官方摘要；未声称阅读全文。 | 标识 Gaussian 正交投影/卡方结果的经典来源。当前固定满秩 WLS 残差结论已在数学审查中从正交对角化直接证明，不依赖摘要充当证明。 |
| S. Mukherjee, Q. Xie, J. P. Hanna and R. Nowak (2024), *SPEED: Experimental Design for Policy Evaluation in Linear Heteroscedastic Bandits*, AISTATS, PMLR 238, 2962–2970。 [官方题录](https://proceedings.mlr.press/v238/mukherjee24a.html)；[作者论文 PDF](https://proceedings.mlr.press/v238/mukherjee24a/mukherjee24a.pdf) | 核对正式题录、摘要、§3 的加权最小二乘/信息矩阵/策略价值 MSE 定义及附录对应证明范围。未复验全部算法或 regret 定理。 | 说明异方差下按信息配置观测已有直接相关研究。其策略价值估计目标及重复采样条件不等于本项目无重复采样、概率可行性与终端超体积。 |

本次未依赖搜索结果中的百科、商业聚合页或第三方转载。四个来源用于核对术语、经典性和任务边界；当前小型矩阵诊断的具体等式与判据由配套数学审查自含推导。

