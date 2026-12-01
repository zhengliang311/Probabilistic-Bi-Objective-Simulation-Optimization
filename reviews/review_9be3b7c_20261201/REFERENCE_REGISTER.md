# 当前71项题录与继承的引用支持记录

题录直接摘自本次实际修订副本；支持性说明继承已提交的前轮逐项原文核对。本轮重新核对两篇OR标的和Tan原Word的相关内容，未声称再次逐页精读全部71篇。
DOI及其余出版字段沿用已核实资料；未列DOI不是已证明不存在DOI。源记录中提到的旧未跟踪缓存有部分当前不可读，相关阅读范围与结论已经保存在受控Markdown中。

## 1. Adcock2022

Adcock, B., Brugiapaglia, S., & Webster, C. G. (2022). *Sparse Polynomial Approximation of High-Dimensional Functions*. SIAM, Philadelphia. [doi:10.1137/1.9781611976885](https://doi.org/10.1137/1.9781611976885).

**支持性记录：** §2.3：高维稀疏多项式近似可利用可压缩结构。；[SIAM 第7章摘要](https://epubs.siam.org/doi/10.1137/1.9781611976885.ch7)；[作者书籍网站](https://sites.google.com/view/sparse-hd-book/home)的内容介绍。未逐章通读全书。；支持概念定位。书中是近似与采样条件下的理论；本稿结构字典的具体效果仍来自本稿实验。

## 2. Amaran2016

Amaran, S., Sahinidis, N. V., Sharda, B., & Bury, S. J. (2016). Simulation optimization: A review of algorithms and applications. *Annals of Operations Research*, 240(1), 351–380. [doi:10.1007/s10479-015-2019-x](https://doi.org/10.1007/s10479-015-2019-x).

**支持性记录：** 引言：仿真优化适用于昂贵随机系统；§2.1：SO 方法分类。；本地 ID 011，综述摘要、引言与方法分类正文。；支持。已移除把该综述笼统挂在“本稿两目标+物理机会约束”整句后的歧义。

## 3. Ament2023

Ament, S., Daulton, S., Eriksson, D., Balandat, M., & Bakshy, E. (2023). Unexpected improvements to expected improvement for Bayesian optimization. *Advances in Neural Information Processing Systems*, 36, 20577–20612. [doi:10.52202/075280-0904](https://doi.org/10.52202/075280-0904).

**支持性记录：** 引言/§2.3/基线表：对 EI 类准则进行对数域计算，改善数值退化；qLogNEHVI 来源。；[NeurIPS 官方论文](https://proceedings.neurips.cc/paper_files/paper/2023/file/419f72cbd568ad62183f8132a3605a2a-Paper-Conference.pdf)，摘要与方法起始部分；原文明确处理 EI/EHVI 近零数值问题。；支持。应与 Daulton2021 的 NEHVI 来源分开；本稿已分开。

## 4. Ankenman2010

Ankenman, B., Nelson, B. L., & Staum, J. (2010). Stochastic kriging for simulation metamodeling. *Operations Research*, 58(2), 371–382. [doi:10.1287/opre.1090.0754](https://doi.org/10.1287/opre.1090.0754).

**支持性记录：** 引言/§2.2：内禀噪声与响应面不确定性；§3：固定参数建模→未知参数估计的写作组织；EC：SK 比较器来源。；本地 ID 050 全文、方程、实验与图表；[OR 原文入口](https://doi.org/10.1287/opre.1090.0754)。；支持且是最紧密的建模标的之一。SK 本身不是本稿的新贡献；响应特异均值结构与方差共享/分配耦合是本稿增量。

## 5. Anonymous2023Working

Anonymous (2023). A probabilistically constrained bi-objective simulation-based stochastic optimization framework for urban transportation problems. Unpublished working manuscript. Author details withheld for double-blind review.

**支持性记录：** §2.3/EC：Tan 未发表线性信念与 VEPM 的直接来源。；原始 Word 解出全文段落 `literature/tan_original_paragraphs.txt`，尤其段落4/27/31及算法/方差模型相关段落，并与本地前身代码沿革对照。；支持直接谱系。POSLS-KG 是本项目对比较器的描述性标签，非 Tan 的已发表算法名称；已在主文首次出现处明确。匿名书目用于审稿，不能声称已发表。

## 6. Applegate2020

Applegate, E. A., Feldman, G., Hunter, S. R., & Pasupathy, R. (2020). Multi-objective ranking and selection: Optimal sampling laws and tractable approximations via SCORE. *Journal of Simulation*, 14(1), 21–40. [doi:10.1080/17477778.2019.1633891](https://doi.org/10.1080/17477778.2019.1633891).

**支持性记录：** §2.1：MO-SCORE 为多目标有限候选 R&S 分配样本以控制误分类。；[期刊原始摘要](https://www.tandfonline.com/doi/full/10.1080/17477778.2019.1633891)；[作者预印本](https://web.ics.purdue.edu/~pasupath/PAPERS/2018moo.pdf)摘要与引言。；支持。原文重点为三及以上目标、有限系统集、渐近分配；不应借此声称本稿巨大域发现或机会可行性有相同保证。

## 7. Balandat2020

Balandat, M., Karrer, B., Jiang, D. R., Daulton, S., Letham, B., Wilson, A. G., & Bakshy, E. (2020). BoTorch: A framework for efficient Monte-Carlo Bayesian optimization. *Advances in Neural Information Processing Systems*, 33, 21524–21538.

**支持性记录：** §2.3/实验/EC：BoTorch 的 MC acquisition 与实现平台来源。；[NeurIPS 官方摘要](https://proceedings.neurips.cc/paper/2020/hash/f5b1b89d98b7286673128a5fb112cb9a-Abstract.html)。；支持平台描述；不是 qNEHVI/qLogNEHVI 原始算法的替代引文。相关算法已另外引用。

## 8. Bickel2009

Bickel, P. J., Ritov, Y., & Tsybakov, A. B. (2009). Simultaneous analysis of Lasso and Dantzig selector. *The Annals of Statistics*, 37(4), 1705–1732. [doi:10.1214/08-aos620](https://doi.org/10.1214/08-aos620).

**支持性记录：** §2.3：稀疏估计与 oracle 型误差分析的理论背景；辅助 Lasso 条件的来源。；出版商存入 Crossref 的原始摘要（本地 `references/Bickel2009.json`）。本次未逐行重读整篇证明。；支持高维稀疏估计的概念背景；不能自动覆盖重筛、自适应样本、估计权重和异方差残差的整套程序。具体辅助引理条件由本稿理论审阅单独核对。

## 9. Binois2018

Binois, M., Gramacy, R. B., & Ludkovski, M. (2018). Practical heteroscedastic Gaussian process modeling for large simulation experiments. *Journal of Computational and Graphical Statistics*, 27(4), 808–821. [doi:10.1080/10618600.2018.1458625](https://doi.org/10.1080/10618600.2018.1458625).

**支持性记录：** 引言/§2.2/EC：通过重复评价和潜在方差过程联合估计异方差 GP；比较器的建模来源。；[作者原始预印本摘要](https://arxiv.org/abs/1611.05902)，明确 Woodbury、复制设计、潜变量方差、单一联合似然及梯度。；支持。联合似然与方差模型来源清楚；“高保真重建”是否达到实现逐项一致不能仅靠此引文证明，须由源码审阅决定。

## 10. Binois2019

Binois, M., Huang, J., Gramacy, R. B., & Ludkovski, M. (2019). Replication or exploration? Sequential design for stochastic simulation experiments. *Technometrics*, 61(1), 7–23. [doi:10.1080/00401706.2018.1469433](https://doi.org/10.1080/00401706.2018.1469433).

**支持性记录：** 引言/§2.2/EC：以 IMSPE 比较新位置与重复评价，并用 lookahead 设计。；[作者全文](https://arxiv.org/html/1710.03206)，§3 的 IMSPE 与 add-one 设计段落、摘要。；支持。它解决的是设计/预测误差准则，不等同于本稿机会约束帕累托效用；当前定位准确。

## 11. Buhlmann2011

B\"uhlmann, P., & van de Geer, S. (2011). *Statistics for High-Dimensional Data: Methods, Theory and Applications*. Springer, Berlin. [doi:10.1007/978-3-642-20192-9](https://doi.org/10.1007/978-3-642-20192-9).

**支持性记录：** §2.3：Lasso、变量选择及高维概率工具背景。；[Springer 原始书籍页面](https://link.springer.com/book/10.1007/978-3-642-20192-9)，内容说明与第2、6、7、14章目录；未通读全书。；支持一般背景。若把本稿某条精确不等式归于此书，须增加具体章/定理定位；当前概述没有这样声称。

## 12. Chen2000

Chen, C.-H., Lin, J., Y\"ucesan, E., & Chick, S. E. (2000). Simulation budget allocation for further enhancing the efficiency of ordinal optimization. *Discrete Event Dynamic Systems*, 10(3), 251–270. [doi:10.1023/a:1008349927281](https://doi.org/10.1023/a:1008349927281).

**支持性记录：** §2.1：OCBA 将有限复制预算分配给候选系统。；[Springer 原始摘要](https://link.springer.com/article/10.1023/A:1008349927281)，其目标是通过复制数分配提高 ordinal optimization 效率。；支持分配方法谱系；未核其渐近公式的逐字重用，本稿此处也未重用。

## 13. ChenChen2008

Chen, J., & Chen, Z. (2008). Extended Bayesian information criteria for model selection with large model spaces. *Biometrika*, 95(3), 759–771. [doi:10.1093/biomet/asn034](https://doi.org/10.1093/biomet/asn034).

**支持性记录：** §2.3与方差学习：eBIC 的模型复杂度惩罚思路。；[出版社摘要](https://academic.oup.com/biomet/article-abstract/95/3/759/217626)；[作者原文](https://www.stat.ubc.ca/~jhchen/paper/Bio08.pdf)起始部分。；支持 eBIC 背景。本稿以加权有效样本量及筛选字典代入，是本稿工作选择，不应继承原文模型选择一致性；修订稿对此已限定。

## 14. Chen2019

Chen, X., He, X., Xiong, C., Zhu, Z., & Zhang, L. (2019). A Bayesian stochastic kriging optimization model dealing with heteroscedastic simulation noise for freeway traffic management. *Transportation Science*, 53(2), 545–565. [doi:10.1287/trsc.2018.0819](https://doi.org/10.1287/trsc.2018.0819).

**支持性记录：** §2.2：贝叶斯 SK 估计。；本地 ID 052，摘要与引言中的参数不确定性、贝叶斯 SK 说明。；支持。不是对本稿 UK 的全部参数后验积分实现的声明。

## 15. ChenKim2016

Chen, X., & Kim, K.-K. (2016). Efficient VaR and CVaR measurement via stochastic kriging. *INFORMS Journal on Computing*, 28(4), 629–644. [doi:10.1287/ijoc.2016.0705](https://doi.org/10.1287/ijoc.2016.0705).

**支持性记录：** §2.2：SK 用于风险敏感输出（VaR/CVaR）而不仅是均值。；出版商原始摘要（`references/ChenKim2016.json`）。；支持风险函数 metamodeling；VaR/CVaR 目标不同于本稿对每次响应越界概率的约束。

## 16. ChenZhou2017

Chen, X., & Zhou, Q. (2017). Sequential design strategies for mean response surface metamodeling via stochastic kriging with adaptive exploration and exploitation. *European Journal of Operational Research*, 262(2), 575–585. [doi:10.1016/j.ejor.2017.03.042](https://doi.org/10.1016/j.ejor.2017.03.042).

**支持性记录：** §2.2：固定预算下以积分均方预测误差协调均值表面探索与利用。；[出版社摘要和引言](https://www.sciencedirect.com/science/article/abs/pii/S0377221717302643)；[作者接受稿](https://repository.arizona.edu/bitstream/10150/626021/1/3_12_2017_DesignSK_EJOR_R2%20_nohighlight.pdf)摘要。；支持。修订副本已把它从“distributional constraints”笼统并列中移到 mean-surface experimental design，避免误归类。

## 17. ChowdhuryGopalan2017

Chowdhury, S. R., & Gopalan, A. (2017). On kernelized multi-armed bandits. *Proceedings of the 34th International Conference on Machine Learning (ICML)*, PMLR 70, 844–853.

**支持性记录：** §2.3：核函数学习中的自归一化集中界背景。；[PMLR 原始论文](https://proceedings.mlr.press/v70/chowdhury17a.html)，摘要和模型起始部分。；支持条件化 RKHS 理论背景；原文不能直接保证自适应重筛、核超参估计后的置信区间。稿件不应跨越这一条件，本轮理论分层已保留。

## 18. CohenMigliorati2017

Cohen, A., & Migliorati, G. (2017). Optimal weighted least-squares methods. *SMAI Journal of Computational Mathematics*, 3, 181–203. [doi:10.5802/smai-jcm.24](https://doi.org/10.5802/smai-jcm.24).

**支持性记录：** §2.3及初始化：加权最小二乘与采样分布匹配的启发。；[作者摘要](https://arxiv.org/abs/1608.00512)；[原文 §4](https://archive.numdam.org/item/10.5802/smai-jcm.24.pdf)中采样/权重设计。；支持 leverage/Christoffel 型设计思想。具体 ridge leverage、候选子集和复制配额是本稿设计，不能表述为原文稳定性定理已经直接覆盖。

## 19. CooperHunter2020

Cooper, K., & Hunter, S. R. (2020). PyMOSO: Software for multi-objective simulation optimization with R-PERLE and R-MinRLE. *INFORMS Journal on Computing*, 32(4), 1101–1108. [doi:10.1287/ijoc.2019.0902](https://doi.org/10.1287/ijoc.2019.0902).

**支持性记录：** §2.1：PyMOSO 提供多目标仿真优化算法、问题与实验软件。；本地 ID 126，摘要、架构与示例章节。；支持。软件论文的存在不构成本稿当前算法收敛证明。

## 20. Cooper2020

Cooper, K., Hunter, S. R., & Nagaraj, K. (2020). Biobjective simulation optimization on integer lattices using the epsilon-constraint method in a retrospective approximation framework. *INFORMS Journal on Computing*, 32(4), 1080–1100. [doi:10.1287/ijoc.2019.0918](https://doi.org/10.1287/ijoc.2019.0918).

**支持性记录：** §2.1：retrospective approximation、局部有效集的双目标随机优化。；本地 ID 083，算法叙事、理论条件、实验、Fig.11–12；[IJOC 原文](https://doi.org/10.1287/ijoc.2019.0918)。；支持，且是比一般 BO 更直接的 MOSO 理论邻居。修订稿正确写 locally efficient sets，没有偷换全局前沿。

## 21. Daulton2021

Daulton, S., Balandat, M., & Bakshy, E. (2021). Parallel Bayesian optimization of multiple noisy objectives with expected hypervolume improvement. *Advances in Neural Information Processing Systems*, 34, 2187–2200.

**支持性记录：** 引言/§2.3/基线：噪声下对不确定帕累托前沿积分的 NEHVI/qNEHVI。；[NeurIPS 原文](https://proceedings.neurips.cc/paper_files/paper/2021/file/11704817e347269b7254e744b5e22dac-Paper.pdf)，摘要、首节。；支持 noisy EHVI；qLog 归 Ament2023，不能互换。

## 22. Daulton2022

Daulton, S., Eriksson, D., Balandat, M., & Bakshy, E. (2022). Multi-objective Bayesian optimization over high-dimensional search spaces. *Proceedings of the 38th Conference on Uncertainty in Artificial Intelligence (UAI)*, PMLR 180, 507–517.

**支持性记录：** 引言/§2.3/EC：MORBO 的多个协调局部信赖域。；[PMLR 官方页](https://proceedings.mlr.press/v180/daulton22a.html)，摘要及论文首节。；支持机制定位。加入机会约束、离散取整和外部推荐规则属于本项目比较器适配。

## 23. Eckman2023SimOpt

Eckman, D. J., Henderson, S. G., & Shashaani, S. (2023a). SimOpt: A testbed for simulation-optimization experiments. *INFORMS Journal on Computing*, 35(2), 495–508. [doi:10.1287/ijoc.2023.1273](https://doi.org/10.1287/ijoc.2023.1273).

**支持性记录：** §2.1：共同测试床和可复现实验软件。；本地 ID 004，整篇组织、软件组成、示例。；支持。不是某一独立优化策略的性能结论。

## 24. Eckman2023Diag

Eckman, D. J., Henderson, S. G., & Shashaani, S. (2023b). Diagnostic tools for evaluating and comparing simulation-optimization algorithms. *INFORMS Journal on Computing*, 35(2), 350–367. [doi:10.1287/ijoc.2022.1261](https://doi.org/10.1287/ijoc.2022.1261).

**支持性记录：** §2.1：固定预算、进展曲线与算法比较诊断。；本地 ID 005，指标/数据剖面/实验设计相关正文与图；[IJOC 原文](https://doi.org/10.1287/ijoc.2022.1261)。；支持轨迹和可比实验的写法。对本稿需固定推荐对象、统一评价次数并报告缺失覆盖，不能用终点插值替代真实轨迹。

## 25. Emmerich2011

Emmerich, M. T. M., Deutz, A. H., & Klinkenberg, J. W. (2011). Hypervolume-based expected improvement: Monotonicity properties and exact computation. *IEEE Congress on Evolutionary Computation*, 2147–2154. [doi:10.1109/cec.2011.5949880](https://doi.org/10.1109/cec.2011.5949880).

**支持性记录：** §2.3/新点评分：EHVI 定义及可精确计算的双目标形式。；[IEEE CEC 官方会议摘要](https://ewh.ieee.org/conf/cec/2011/program.pdf)；作者上传原论文的摘要/公式相关段落；作者 [Leiden 出版清单](https://liacs.leidenuniv.nl/~emmerichmtm/moda/proceedings.html)。；支持 EHVI 来源与精确积分思想。本稿具体条带公式、目标独立性和实现对应已交理论/源码审阅，不以题名替代公式核查。

## 26. Eriksson2019

Eriksson, D., Pearce, M., Gardner, J., Turner, R. D., & Poloczek, M. (2019). Scalable global optimization via local Bayesian optimization. *Advances in Neural Information Processing Systems*, 32, 5496–5507.

**支持性记录：** §2.3：TuRBO 局部 GP 与全局资源分配。；[作者预印本摘要](https://arxiv.org/abs/1910.01739)。；支持该概念。当前一般性描述不声称本项目逐字实现 TuRBO 全部机制。

## 27. Eriksson2021

Eriksson, D., & Jankowiak, M. (2021). High-dimensional Bayesian optimization with sparse axis-aligned subspaces. *Proceedings of the 37th Conference on Uncertainty in Artificial Intelligence (UAI)*, PMLR 161, 493–503.

**支持性记录：** §2.3/EC：SAAS 高维稀疏轴向子空间、HMC/NUTS 推断。；[PMLR 原文](https://proceedings.mlr.press/v161/eriksson21a.html)，摘要和首节。；支持原生 SAAS。多目标标量化、约束处理和离散候选策略均须标适配；当前 EC 已作区分。

## 28. ErikssonPoloczek2021

Eriksson, D., & Poloczek, M. (2021). Scalable constrained Bayesian optimization. *Proceedings of the 24th International Conference on Artificial Intelligence and Statistics (AISTATS)*, PMLR 130, 730–738.

**支持性记录：** §2.3/EC：SCBO 信赖域约束优化。；[PMLR 原文与补充材料](https://proceedings.mlr.press/v130/eriksson21a.html)，摘要、初始方法与补充材料中的参数/条件。；支持约束局部搜索背景；其特定噪声/模型条件下的结论不外推为本稿物理机会约束保证。

## 29. FanHu2018

Fan, Q., & Hu, J. (2018). Surrogate-based promising area search for Lipschitz continuous simulation optimization. *INFORMS Journal on Computing*, 30(4), 677–693. [doi:10.1287/ijoc.2017.0801](https://doi.org/10.1287/ijoc.2017.0801).

**支持性记录：** §2.1：连续 Lipschitz 目标的 promising-area search。；本地 ID 151，问题定义、方法、实验结构。；支持。已明确 continuous；不能因为名称有 stochastic promising area 就归入一般巨大离散域 GMRF 方法。

## 30. Feliot2017

Feliot, P., Bect, J., & Vazquez, E. (2017). A Bayesian approach to constrained single- and multi-objective optimization. *Journal of Global Optimization*, 67(1–2), 97–133. [doi:10.1007/s10898-016-0427-3](https://doi.org/10.1007/s10898-016-0427-3).

**支持性记录：** §2.3：单/多目标约束 Bayesian optimization 的统一 domination/EHVI 视角。；本地 ID 167，摘要、问题设置、统一框架与 acquisition 相关部分。；支持。当前一并用于 EHVI 谱系合理；不能取代本稿自己的二项验证分析。

## 31. Frazier2008

Frazier, P. I., Powell, W. B., & Dayanik, S. (2008). A knowledge-gradient policy for sequential information collection. *SIAM Journal on Control and Optimization*, 47(5), 2410–2439. [doi:10.1137/070693424](https://doi.org/10.1137/070693424).

**支持性记录：** §2.2：KG 的一步信息价值定义。；出版商原始摘要（`references/Frazier2008.json`），明确独立正态先验、已知采样方差及特定最优性情境。；支持信息价值背景。不能把本稿启发式复制分数称作此文证明的精确 KG。

## 32. Frazier2009

Frazier, P., Powell, W., & Dayanik, S. (2009). The knowledge-gradient policy for correlated normal beliefs. *INFORMS Journal on Computing*, 21(4), 599–613. [doi:10.1287/ijoc.1080.0314](https://doi.org/10.1287/ijoc.1080.0314).

**支持性记录：** §2.2：相关正态信念的 KG。；出版商原始摘要（`references/Frazier2009.json`）。；支持 correlated belief 背景；与当前自适应 UK 重估不同。

## 33. Gelbart2014

Gelbart, M. A., Snoek, J., & Adams, R. P. (2014). Bayesian optimization with unknown constraints. *Proceedings of the 30th Conference on Uncertainty in Artificial Intelligence (UAI)*, 250–259.

**支持性记录：** §2.3：未知约束、可行性加权 improvement，以及二项成功概率约束。；[作者原文](https://scholar.harvard.edu/files/hips/files/gelbart-constrained-uai-2014.pdf)，摘要、§1 示例、§2.4 binomial likelihood。；支持。原文已经处理物理成功概率，不能反向说该类方法“只有均值约束”。已在修订副本明确承认，核心定位改为连续异方差/结构共享与预算分配。

## 34. Gramacy2016

Gramacy, R. B., Gray, G. A., Le Digabel, S., Lee, H. K. H., Ranjan, P., Wells, G., & Wild, S. M. (2016). Modeling an augmented Lagrangian for blackbox constrained optimization. *Technometrics*, 58(1), 1–11. [doi:10.1080/00401706.2015.1014065](https://doi.org/10.1080/00401706.2015.1014065).

**支持性记录：** §2.3：GP/EI 与 augmented Lagrangian 结合处理黑箱约束。；[出版商原始摘要](https://www.tandfonline.com/doi/full/10.1080/00401706.2015.1014065)。；支持；文中水文例及约束昂贵的动机清楚。不是对本稿概率约束校准的独立证据。

## 35. GreenKolesarWhitt2007

Green, L. V., Kolesar, P. J., & Whitt, W. (2007). Coping with time-varying demand when setting staffing requirements for a service system. *Production and Operations Management*, 16(1), 13–39. [doi:10.1111/j.1937-5956.2007.tb00164.x](https://doi.org/10.1111/j.1937-5956.2007.tb00164.x).

**支持性记录：** 引言与 ED 例：随时间变化的到达率和服务能力配置。；出版商原始摘要（`references/GreenKolesarWhitt2007.json`），非平稳排队与 modified offered load 的介绍。；支持动机与时间结构。已把引用移到 staffing/time-varying demand 语句，不声称该文提出本稿的 24 维双目标机会约束模拟器。

## 36. GreenSoares2006

Green, L. V., Soares, J., Giglio, J. F., & Green, R. A. (2006). Using queueing theory to increase the effectiveness of emergency department provider staffing. *Academic Emergency Medicine*, 13(1), 61–68. [doi:10.1197/j.aem.2005.07.034](https://doi.org/10.1197/j.aem.2005.07.034).

**支持性记录：** 引言与 ED 例：急诊需求变化、人员配置和患者流。；出版商原始摘要（`references/GreenSoares2006.json`），医院排班实证与 Lag SIPP。；支持应用背景。该文实际医院结果不是本项目仿真器的校准数据，也不能据此声称本稿有真实医院外部验证。

## 37. Gu2024

Gu, Z., Li, Y., Saberi, M., & Liu, Z. (2024). Simulation-based robust and adaptive optimization method for heteroscedastic transportation problems. *Transportation Science*, 58(4), 860–875. [doi:10.1287/trsc.2023.0485](https://doi.org/10.1287/trsc.2023.0485).

**支持性记录：** §2.2：异方差交通仿真中的 adaptive replication。；本地 ID 054，摘要、引言和算法安排；NoisyDIRECT 分配与正确选择相关说明。；支持。已明确交通/连续优化背景，未归成离散 R&S 或已解决本稿全部模型。

## 38. HongNelson2006

Hong, L. J., & Nelson, B. L. (2006). Discrete optimization via simulation using COMPASS. *Operations Research*, 54(1), 115–129. [doi:10.1287/opre.1050.0237](https://doi.org/10.1287/opre.1050.0237).

**支持性记录：** §2.1：COMPASS 自适应邻域离散搜索。；本地 ID 090，问题模型、邻域定义及算法结构。；支持局部离散搜索定位；不声称它自动输出全局帕累托集。

## 39. Huang2006

Huang, D., Allen, T. T., Notz, W. I., & Zeng, N. (2006). Global optimization of stochastic black-box systems via sequential kriging meta-models. *Journal of Global Optimization*, 34(3), 441–466. [doi:10.1007/s10898-005-2454-3](https://doi.org/10.1007/s10898-005-2454-3).

**支持性记录：** §2.2：随机黑箱中的 sequential kriging/augmented EI。；[Springer 原始摘要](https://link.springer.com/article/10.1007/s10898-005-2454-3)。页面列有 2012 erratum，本次未将其旧公式复制入本稿。；支持概念背景；若以后重用具体 AEI 公式须一并查勘误，当前综述不因此失效。

## 40. Hunter2019

Hunter, S. R., Applegate, E. A., Arora, V., Chong, B., Cooper, K., Rinc\'on-Guevara, O., & Vivas-Valencia, C. (2019). An introduction to multiobjective simulation optimization. *ACM Transactions on Modeling and Computer Simulation*, 29(1), Article 7, 7:1–7:36. [doi:10.1145/3299872](https://doi.org/10.1145/3299872).

**支持性记录：** 引言/综述：MOSO 的基本问题与研究范围。；本地 ID 078，摘要、引言及 Problem S：期望目标与期望约束。；支持一般 MOSO。它不直接支持把本稿物理越界概率写成一般 MOSO 标准约束。引文挂接已修正。

## 41. Jalali2017

Jalali, H., Van Nieuwenhuyse, I., & Picheny, V. (2017). Comparison of kriging-based algorithms for simulation optimization with heterogeneous noise. *European Journal of Operational Research*, 261(1), 279–301. [doi:10.1016/j.ejor.2017.01.035](https://doi.org/10.1016/j.ejor.2017.01.035).

**支持性记录：** §2.2：异方差强度/结构影响算法表现，需要认真分配重复评价。；[出版社摘要、highlights 与引言](https://www.sciencedirect.com/science/article/pii/S037722171730070X)。；支持。原文还有不利结论：需要方差信息的方法未必显著更强；本稿不能只引用它来断言显式方差模型必然优越。当前句子没有此夸大。

## 42. Kish1965

Kish, L. (1965). *Survey Sampling*. John Wiley & Sons, New York.

**支持性记录：** §2.3/方差估计：不等权的有效样本量。；Wiley 原始书籍目录/说明与原始书目；**未获得 1965 原书中目标公式的具体页**。；经典 attribution 可保留，但“逐页核实 Kish 原式”尚未完成。稿件可明确定义权重集中度 `(sum w)^2/sum w^2`，说明其是工作有效样本量，而不声称对当前异方差残差有精确自由度结论。无需重跑实验。

## 43. Knowles2006

Knowles, J. (2006). ParEGO: A hybrid algorithm with on-line landscape approximation for expensive multiobjective optimization problems. *IEEE Transactions on Evolutionary Computation*, 10(1), 50–66. [doi:10.1109/tevc.2005.851274](https://doi.org/10.1109/tevc.2005.851274).

**支持性记录：** §2.3/EC：ParEGO 的每次随机 scalarization。；[作者主页与原稿链接](https://staff.cs.manchester.ac.uk/~jknowles/parego/)；[作者技术报告 §4](https://staff.cs.manchester.ac.uk/~jknowles/parego/ParEGO-TR3.pdf)，明确每次从离散权重集合均匀选取。技术报告为前身，题录仍引用正式 2006 论文。；支持随机标量化；本稿与 hetGP 组合并非原版 ParEGO，也已在 EC 定位为适配。

## 44. LamZhang2025

Lam, H., & Zhang, J. (2025). Distributionally constrained black-box stochastic gradient estimation and optimization. *Operations Research*, 73(5), 2680–2694. [doi:10.1287/opre.2021.0307](https://doi.org/10.1287/opre.2021.0307).

**支持性记录：** §2.2：分布约束下梯度估计和仿真优化。；本地 ID 008，概率单纯形/分布约束问题定义与方法结构。；支持。不能把 probability simplex constraint 翻译成物理机会约束；修订稿已分清。

## 45. Lee2010

Lee, L. H., Chew, E. P., Teng, S., & Goldsman, D. (2010). Finding the non-dominated Pareto set for multi-objective simulation models. *IIE Transactions*, 42(9), 656–674. [doi:10.1080/07408171003705367](https://doi.org/10.1080/07408171003705367).

**支持性记录：** §2.1/EC：MOCBA 分配以控制 Pareto/non-Pareto 误分类。；[出版商原始摘要](https://www.tandfonline.com/doi/abs/10.1080/07408171003705367)。；支持有限设计集、渐近复制分配。当前 SK-EHVI-Rep 的空间选点与额外约束是项目适配，不是该文原样算法。

## 46. Letham2019

Letham, B., Karrer, B., Ottoni, G., & Bakshy, E. (2019). Constrained Bayesian optimization with noisy experiments. *Bayesian Analysis*, 14(2), 495–519. [doi:10.1214/18-ba1110](https://doi.org/10.1214/18-ba1110).

**支持性记录：** §2.3：带噪声观测和带噪约束的 EI/qMC。；[作者原始预印本摘要](https://arxiv.org/abs/1706.07094)。；支持。现实 A/B 实验说明了方法目标；不是本稿工程模拟器的实证结果。

## 47. Li2015

Li, H., Lee, L. H., Chew, E. P., & Lendermann, P. (2015). MO-COMPASS: A fast convergent search algorithm for multi-objective discrete optimization via simulation. *IIE Transactions*, 47(11), 1153–1169. [doi:10.1080/0740817x.2015.1005778](https://doi.org/10.1080/0740817x.2015.1005778).

**支持性记录：** §2.1：MO-COMPASS 扩展离散仿真局部搜索到多目标。；本地 ID 115，摘要、引言与算法。；支持；不应用“global metamodel indispensable”抹去这条无需全局 GP 的路线。

## 48. Lu2020

Lu, X., Rudi, A., Borgonovo, E., & Rosasco, L. (2020). Faster kriging: Facing high-dimensional simulators. *Operations Research*, 68(1), 233–249. [doi:10.1287/opre.2019.1860](https://doi.org/10.1287/opre.2019.1860).

**支持性记录：** §2.2：SK 大规模预测的可扩展近似。；本地 ID 053，摘要、结构与实验。；支持可扩展 SK 背景。不能据此把本稿有限特征字典当作同一种近似。

## 49. Massart1990

Massart, P. (1990). The tight constant in the Dvoretzky–Kiefer–Wolfowitz inequality. *The Annals of Probability*, 18(3), 1269–1283. [doi:10.1214/aop/1176990746](https://doi.org/10.1214/aop/1176990746).

**支持性记录：** §2.3/EC 量位数参考引理：独立同分布样本经验 CDF 的 DKW 界与 sharp constant。；出版商原始摘要（`references/Massart1990.json`）明确给出 `2 exp(-2 n epsilon^2)`；本稿引理的变换另由理论审阅。；支持独立样本参考。当前残差经过拟合、共享和自适应选择，不能因此获得无分布有限样本覆盖；本稿已集中说明。

## 50. Negoescu2011

Negoescu, D. M., Frazier, P. I., & Powell, W. B. (2011). The knowledge-gradient algorithm for sequencing experiments in drug discovery. *INFORMS Journal on Computing*, 23(3), 346–363. [doi:10.1287/ijoc.1100.0417](https://doi.org/10.1287/ijoc.1100.0417).

**支持性记录：** §2.2/EC：大规模备选项、相关/线性信念的 KG 背景。；[出版社摘要](https://pubsonline.informs.org/doi/10.1287/ijoc.1100.0417)；[作者原 EC](https://optimallearning.princeton.edu/Papers/Negoescu%20Frazier%20Powell_drug_discovery_JOC_August10_2010_online_supplement.pdf)的参数化例子；作者出版说明。；支持线性信念/相关学习背景；**不支持把 Tan 的 VEPM 直接归于 Negoescu**。本轮恢复单独 Anonymous2023Working 解决了这个谱系问题。

## 51. Nelson2010

Nelson, B. L. (2010). Optimization via simulation over discrete decision variables. *INFORMS Tutorials in Operations Research*, 193–207. [doi:10.1287/educ.1100.0069](https://doi.org/10.1287/educ.1100.0069).

**支持性记录：** §2.1：离散仿真优化综述、搜索与 R&S 的一般背景。；[INFORMS 原始摘要](https://pubsonline.informs.org/doi/10.1287/educ.1100.0069)。；支持离散 O(v)S 背景；直接搜索、随机逼近与元模型的分类主要由并列的 Amaran2016 综述支撑。

## 52. OsorioBierlaire2013

Osorio, C., & Bierlaire, M. (2013). A simulation-based optimization framework for urban transportation problems. *Operations Research*, 61(6), 1333–1345. [doi:10.1287/opre.2013.1226](https://doi.org/10.1287/opre.2013.1226).

**支持性记录：** §2.1：利用交通系统解析知识的 metamodel。；出版商原始摘要（`references/OsorioBierlaire2013.json`），解析排队与局部灵活模型相结合。；支持 analytical metamodel 定位；不能归为一般离散枚举 R&S。

## 53. Pedrielli2020

Pedrielli, G., Wang, S., & Ng, S. H. (2020). An extended two-stage sequential optimization approach: Properties and performance. *European Journal of Operational Research*, 287(3), 929–945. [doi:10.1016/j.ejor.2020.04.045](https://doi.org/10.1016/j.ejor.2020.04.045).

**支持性记录：** §2.2：eTSSO 改进两阶段搜索/分配，关注每轮复制数。；[作者机构原始摘要](https://asu.elsevierpure.com/en/publications/an-extended-two-stage-sequential-optimization-approach-properties/)。；支持；原文专门指出预先固定每轮复制数影响性能，作为本稿新点/重复权衡动机合适。

## 54. Picheny2013

Picheny, V., Ginsbourger, D., Richet, Y., & Caplin, G. (2013). Quantile-based optimization of noisy computer experiments with tunable precision. *Technometrics*, 55(1), 2–13. [doi:10.1080/00401706.2012.707580](https://doi.org/10.1080/00401706.2012.707580).

**支持性记录：** §2.2：有可调精度的随机模拟器，量位数 infill 和计算时间分配。；[作者上传原稿摘要](https://www.researchgate.net/profile/David-Ginsbourger/publication/254331259_Quantile-Based_Optimization_of_Noisy_Computer_Experiments_With_Tunable_Precision/links/00b4951ad79fb39de5000000/Quantile-Based-Optimization-of-Noisy-Computer-Experiments-With-Tunable-Precision.pdf)。；支持噪声/精度调节背景。“quantile”是其 noisy acquisition 的设计，不能自动等同本稿物理机会尾量位数。

## 55. Qu2015

Qu, H., Ryzhov, I. O., Fu, M. C., & Ding, Z. (2015). Sequential selection with unknown correlation structures. *Operations Research*, 63(4), 931–948. [doi:10.1287/opre.2015.1395](https://doi.org/10.1287/opre.2015.1395).

**支持性记录：** §2.2：未知相关性下 Bayesian value of information。；出版商原始摘要（`references/Qu2015.json`）及 [OR 页面](https://pubsonline.informs.org/doi/10.1287/opre.2015.1395)。；支持 Bayesian learning/VOI 背景。其政策和机会成本准则不同于本稿启发式复制分数；当前概括未宣称等同。

## 56. Quan2013

Quan, N., Yin, J., Ng, S. H., & Lee, L. H. (2013). Simulation optimization via kriging: A sequential search using expected improvement with computing budget constraints. *IIE Transactions*, 45(7), 763–780. [doi:10.1080/0740817x.2012.706377](https://doi.org/10.1080/0740817x.2012.706377).

**支持性记录：** §2.2：异方差条件下 kriging + EI + OCBA 的两阶段预算分配。；[出版商原始摘要](https://www.tandfonline.com/doi/abs/10.1080/0740817X.2012.706377)。；支持。是新点搜索与复制的近邻，综述保留合理。

## 57. RojasGonzalezJalali2020

Rojas-Gonzalez, S., Jalali, H., & Van Nieuwenhuyse, I. (2020). A multiobjective stochastic simulation optimization algorithm. *European Journal of Operational Research*, 284(1), 212–226. [doi:10.1016/j.ejor.2019.12.014](https://doi.org/10.1016/j.ejor.2019.12.014).

**支持性记录：** §2.2/EC：SK、MEI 与 MOCBA 的多目标结合。；[出版社原始引言与摘要](https://www.sciencedirect.com/science/article/abs/pii/S037722171931015X)。；支持。原方法用 MEI；本项目用 EHVI 的适配应叫 SK-EHVI-Rep 并解释差异，修订稿已保留该区分。

## 58. RojasGonzalez2020

Rojas-Gonzalez, S., & Van Nieuwenhuyse, I. (2020). A survey on kriging-based infill algorithms for multiobjective simulation optimization. *Computers & Operations Research*, 116, 104869. [doi:10.1016/j.cor.2019.104869](https://doi.org/10.1016/j.cor.2019.104869).

**支持性记录：** §2.2：kriging-based noisy MOSO infill 的综述。；[出版社摘要和分类/组织段落](https://www.sciencedirect.com/science/article/abs/pii/S0305054819303119)；[作者机构稿摘要](https://backoffice.biblio.ugent.be/download/01JVYCRGJBNA0JGQ76D1G2DFHN/01JVYE51GRHY69Y3Y7PB7VC1TS)。；支持。2019/2020 综述描述的是当时缺口，不能据此断言 2026 年仍无人解决任何异方差问题。当前仅引用综述范围。

## 59. RojasGonzalez2025

Rojas Gonzalez, S., Branke, J., & Van Nieuwenhuyse, I. (2025). Bi-objective ranking and selection using stochastic kriging. *European Journal of Operational Research*, 322(2), 599–614. [doi:10.1016/j.ejor.2024.11.008](https://doi.org/10.1016/j.ejor.2024.11.008).

**支持性记录：** §2.1：SK 用于有限候选双目标 R&S。；[作者接受稿](https://documentserver.uhasselt.be/bitstream/1942/45150/1/ejor_MORS_final%20accepted%20version.pdf)，摘要、问题定义及结论相关段落。；支持相关性与误纳/漏纳定位；不属于巨大域中的新点发现。

## 60. Salemi2019

Salemi, P. L., Song, E., Nelson, B. L., & Staum, J. (2019). Gaussian Markov random fields for discrete optimization via simulation: Framework and algorithms. *Operations Research*, 67(1), 250–266. [doi:10.1287/opre.2018.1778](https://doi.org/10.1287/opre.2018.1778).

**支持性记录：** 引言/§2.1：GMRF、complete EI、巨大离散域。；本地 ID 101 全文与实验图表；[OR 原文](https://doi.org/10.1287/opre.2018.1778)。；支持，第二篇最接近 OR 标的。它解决的搜索难点与本稿共享，但不直接给本稿异方差双目标物理约束完整解答。

## 61. Scott2011

Scott, W., Frazier, P., & Powell, W. (2011). The correlated knowledge gradient for simulation optimization of continuous parameters using Gaussian process regression. *SIAM Journal on Optimization*, 21(3), 996–1026. [doi:10.1137/100801275](https://doi.org/10.1137/100801275).

**支持性记录：** §2.2：连续全局优化的 GP/KG 扩展。；出版商原始摘要（`references/Scott2011.json`）。；支持 KG 谱系；不能把本稿 approximate frontier relevance score 标成其全局最优策略。

## 62. Semelhago2021

Semelhago, M., Nelson, B. L., Song, E., & W\"achter, A. (2021). Rapid discrete optimization via simulation with Gaussian Markov random fields. *INFORMS Journal on Computing*, 33(3), 915–930. [doi:10.1287/ijoc.2020.0971](https://doi.org/10.1287/ijoc.2020.0971).

**支持性记录：** 引言/§2.1：加速 GMRF 推断及每点复制数量仍需研究。；本地 ID 128，相关算法章节和结论 §8 原文。；支持；结论准确缺口是每次选中位置的复制数及其对后续搜索的影响，不应扩大成作者已定义/证明本稿具体跨模型新点—重复评分。

## 63. Smyth2004

Smyth, G. K. (2004). Linear models and empirical Bayes methods for assessing differential expression in microarray experiments. *Statistical Applications in Genetics and Molecular Biology*, 3(1), Article 3. [doi:10.2202/1544-6115.1027](https://doi.org/10.2202/1544-6115.1027).

**支持性记录：** §2.2/方差估计：经验贝叶斯方差 moderation 的启发。；出版商原始摘要（`references/Smyth2004.json`），残差方差后验缩减、增广自由度和 moderated t。；支持 moderation 思路。其线性模型方差后验不自动证明本稿跨点预测锚定、选择后权重和共轭近似有同样分布；稿件宜说 working adaptation。

## 64. TayOsorio2024

Tay, T., & Osorio, C. (2024). A sampling strategy for high-dimensional, simulation-based transportation optimization problems. *Transportation Science*, 58(5), 947–972. [doi:10.1287/trsc.2023.0110](https://doi.org/10.1287/trsc.2023.0110).

**支持性记录：** §2.1：面向高维连续交通仿真优化的专门采样机制。；本地 ID 057，摘要与基于系统结构的采样设计正文。；支持。修订后没有将其表述为一般巨大离散黑箱保证。

## 65. Wan2021

Wan, X., Nguyen, V., Ha, H., Ru, B., Lu, C., & Osborne, M. A. (2021). Think global and act local: Bayesian optimisation over high-dimensional categorical and mixed search spaces. *Proceedings of the 38th International Conference on Machine Learning (ICML)*, PMLR 139, 10663–10674.

**支持性记录：** §2.3：针对高维 categorical/mixed variables 的局部优化与定制 kernel。；[作者 Oxford 项目原始摘要](https://www.cs.ox.ac.uk/oatml/publications.html)中的对应论文条目；PMLR 题录、补充材料起始模型部分。；支持局部/全局与混合变量背景；不将其原始收敛保证移植给本稿。

## 66. Wang2020

Wang, J., Clark, S. C., Liu, E., & Frazier, P. I. (2020). Parallel Bayesian global optimization of expensive functions. *Operations Research*, 68(6), 1850–1865. [doi:10.1287/opre.2019.1966](https://doi.org/10.1287/opre.2019.1966).

**支持性记录：** §2.3：parallel Bayesian global optimization。；本地 ID 123，摘要与 acquisition/实验结构。；支持批量 global BO 方向。它是 single-objective parallel 方法，不应误写成原始 noisy multi-objective EHVI；修订句与 Daulton2021 分工清楚。

## 67. WangNgHaskell2022

Wang, S., Ng, S. H., & Haskell, W. B. (2022). A multilevel simulation optimization approach for quantile functions. *INFORMS Journal on Computing*, 34(1), 569–585. [doi:10.1287/ijoc.2020.1049](https://doi.org/10.1287/ijoc.2020.1049).

**支持性记录：** §2.2：量位数优化与 sequential co-kriging。；本地 ID 066 及 EC 067，量位数问题与多层预测设计。；支持 risk-sensitive response 研究线；不是本稿 Gaussian 工作机会约束的证明。

## 68. WuFrazier2016

Wu, J., & Frazier, P. I. (2016). The parallel knowledge gradient method for batch Bayesian optimization. *Advances in Neural Information Processing Systems*, 29, 3126–3134.

**支持性记录：** §2.2：并行 KG 的一步批量信息价值。；[NeurIPS 原文](https://proceedings.neurips.cc/paper_files/paper/2016/file/18d10dc6e666eab6de9215ae5b3d54df-Paper.pdf)，摘要与引言。；支持 one-step batch KG 背景。当前程序的复制启发式仍需靠自己的实验，不能由该引用获得“KG 最优”标签。

## 69. ZhangZhengLavaei2025

Zhang, H., Zheng, Z., & Lavaei, J. (2025). Stochastic localization methods for convex discrete optimization via simulation. *Operations Research*, 73(2), 927–948. [doi:10.1287/opre.2022.0030](https://doi.org/10.1287/opre.2022.0030).

**支持性记录：** §2.1：凸离散问题的随机定位、概率近优与样本复杂度。；本地 ID 148，问题假设、理论主线与数值结构。；支持。修订副本已加 convex discrete，避免把其保证描述成一般非凸巨大域的结果。

## 70. Zheng2019

Zheng, L., Xue, X., Xu, C., & Ran, B. (2019). A stochastic simulation-based optimization method for equitable and efficient network-wide signal timing under uncertainties. *Transportation Research Part B: Methodological*, 122, 287–308. [doi:10.1016/j.trb.2019.03.001](https://doi.org/10.1016/j.trb.2019.03.001).

**支持性记录：** §2.2：随机交通仿真的双目标效率/公平性优化。；[出版社引言/摘要与组织段落](https://www.sciencedirect.com/science/article/pii/S019126151830403X)。；支持 stochastic biobjective 背景；没有 VEPM 归属依据，不能用它替代 Tan 未发表直接来源。

## 71. Zheng2022

Zheng, L., Bao, J., Xu, C., & Tan, Z. (2022). Biobjective robust simulation-based optimization for unconstrained problems. *European Journal of Operational Research*, 299(1), 249–262. [doi:10.1016/j.ejor.2021.08.040](https://doi.org/10.1016/j.ejor.2021.08.040).

**支持性记录：** §2.2：输入实施误差与参数扰动下 robust efficient biobjective 方法。；[出版社摘要、引言、模型节摘录](https://www.sciencedirect.com/science/article/abs/pii/S0377221721007323)。；支持 robust simulation optimization 谱系；worst-case robustness 不等于异方差物理机会约束，也不直接来源于 VEPM。
