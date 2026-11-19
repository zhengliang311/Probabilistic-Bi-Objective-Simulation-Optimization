# 异方差仿真优化：问题表达、相关算法与跨设计信息共享审查

2026-09-24。内部研究资料；结合当前代码、研究方案、既有结果及一手论文和公开实现。本文提供研究判断和后续设计建议，本轮没有修改算法、新增仿真或更改已完成实验的结论。

## 一、结论

当前问题表达在数学上正确，但它是**具有确定双目标、正确设定的高斯线性约束均值、已知相对标准差和未知全局尺度的有限设计域机会约束仿真优化特例**。它并未代表一般的未知均值、未知异方差、随机多目标黑箱优化问题。

“统计模型共享不同设计之间的仿真信息”是合理且成熟的建模思想。当前实现通过共同回归系数共享信息；随机克里金、异方差高斯过程和线性/核化序贯决策也采用共享结构。需要论证的是所选结构是否适合问题、其不确定性是否校准、最终推荐是否可靠，而不是共享本身是否被允许。共享本身不足以构成论文的新颖性。

已找到多目标随机输入鲁棒优化的概率处理与作者代码、输出异方差优化的作者代码，以及物理机会约束仿真优化案例。**尚未核实到与当前完整设定完全对应、可以直接运行并继承其安全质量保证的现成实现。**这不能作为“前人没有研究过”的证据。

当前应先完成既定风险误差诊断，再决定如何减少信息损失或调整建模。直接更换为 GP、继续微调工作评分，均不能由本轮文献证据推出必然改善。

## 二、问题怎样表达才准确

一般的双目标仿真优化可以写成

\[
\min_{x\in\mathcal X}\big(F_1(x),F_2(x)\big),\qquad
F_j(x)=\mathbb E_\xi[Y_j(x,\xi)],\qquad
\Pr_\xi\{G_k(x,\xi)\le0\}\ge1-\alpha_k.
\]

其中目标也可以是已知确定函数，或者明确指定的其他风险泛函。异方差是指随机响应的条件方差随设计变化，例如

\[
G(x,\xi)=m(x)+s_G(x)\varepsilon,\quad
\mathbb E[\varepsilon\mid x]=0,\quad
\operatorname{Var}(\varepsilon\mid x)=1,
\]

且 \(s_G^2(x)\) 非常数。上述位置—尺度写法并不单独确定尾部分布，不能在未规定正态性时仅用均值和方差计算准确违约概率。如果实际要求多个约束同时成立，应写联合机会约束；将边际概率相乘需要相应独立条件。

当前程序实际使用

\[
\mathcal X=\{0,1/4,1/2,3/4,1\}^5,\quad |\mathcal X|=3125,
\]
\[
G(x,\xi)=\phi(x)^\top\beta+\sigma s(x)\xi,
\quad\phi(x)=(1,x_1,\ldots,x_5)^\top,\quad\xi\sim N(0,1).
\]

两个目标已知且确定；六个均值系数及全局方差 \(\sigma^2\) 未知，\(s(x)\) 是公开的相对标准差函数。当前九模型改变均值斜率和已知尺度形状，但均值生成器始终属于拟合的线性族，真实全局方差均为 1。因而这组实验可以研究强结构条件下的推断和推荐，却没有测试未知方差曲面学习或均值模型失配。

物理机会约束为

\[
\Pr_\theta\{G(x,\xi)\le0\}\ge0.9
\iff r_\theta(x):=\phi(x)^\top\beta+z_{0.9}\sigma s(x)\le0.
\]

这与当前代码一致。另有统计安全要求 0.95、最多推荐三个设计，以及相对于真实可行域容量三最优超体积的 90% 质量标准。**物理满足概率、统计安全覆盖和推荐质量比例是三个不同量。**

代码与公式的逐项定位见[当前表达审计](current_heteroscedastic_formulation_audit_20260924.md)，尤其是 `regression_information.py`、`model_structure_panel.py` 和 `run_model_structure_development.py`。

### 三种方差不能混用

| 数量 | 含义 | 更多观测的影响 |
|---|---|---|
| \(\operatorname{Var}[G(x,\xi)\mid\theta]=\sigma^2s^2(x)\) | 系统运行的物理随机性 | 参数估计改善不会使它消失 |
| \(\operatorname{Var}[\bar G_n(x)\mid\theta]=\sigma^2s^2(x)/n\) | 同设计独立复制均值的估计方差 | 随复制数减少 |
| \(\operatorname{Var}[\widehat m_D(x)-m(x)]=\sigma^2\phi_x^\top C_D\phi_x\) | 当前共享回归的均值估计误差 | 随相关方向的信息增加减少 |

除非原问题明确约束的是复制平均性能，否则不能把 \(\sigma s(x)/\sqrt n\) 放进物理机会约束。工程接口若一次返回长运行均值，必须首先明确概率约束针对单次系统性能、有限时域平均性能，还是估计量；这决定应建模哪一个分布。

普通约束 BO 中的 \(\Pr\{c(x)\le0\mid D\}\) 通常是对未知潜在函数的后验概率。它与 \(\Pr_\xi\{G(x,\xi)\le0\mid\theta\}\) 的概率空间不同。只有先把 \(c\) 明确定义为物理风险函数或相应分位数，才可能通过该接口研究本项目问题；后验置信程度也不能直接替代频率学安全保证。[BoTorch 官方约束示例](https://botorch.org/docs/v0.14.0/tutorials/constrained_multi_objective_bo)、[Trieste 的 PoF 定义](https://secondmind-labs.github.io/trieste/4.5.1/autoapi/trieste/acquisition/function/index.html)

## 三、哪些论文和代码真正接近

下表分别判断建模机制和可复用程度；效果数值均为作者报告，不是本项目复现结果。

| 方法与一手来源 | 解决了什么 | 对当前任务的适用性与代码 |
|---|---|---|
| Ankenman、Nelson、Staum (2010)，[Stochastic Kriging for Simulation Metamodeling，Operations Research](https://users.iems.northwestern.edu/~nelsonb/Publications/AnkenmanNelsonStaumSK.pdf) | 在仿真均值响应面中同时表达跨设计相关结构和异方差复制噪声 | 共享信息的基础依据；不是现成的机会约束多目标终端推荐算法。实现及后续异方差模型见下行。 |
| Binois、Gramacy、Ludkovski，[异方差 GP (2018)](https://arxiv.org/abs/1611.05902) / [hetGP 官方包](https://cran.r-project.org/web/packages/hetGP/index.html) | 学习均值与噪声结构，利用重复设计，并支持序贯设计 | 不要求每个设计都有重复，但识别依赖共同结构。提供 [JSS 论文与复现脚本](https://www.jstatsoft.org/article/view/v098i13)及 [CRAN GitHub 镜像](https://github.com/cran/hetGP)。LGPL；不能仅凭模型包获得机会约束或多目标保证。 |
| Makarova 等 (2021)，[RAHBO，NeurIPS](https://proceedings.neurips.cc/paper/2021/file/8f97d1d7e02158a83ceb2c14ff5372cd-Paper.pdf) | 对未知均值与未知噪声建模，优化标量风险厌恶效用 | [作者 GitHub](https://github.com/Avidereta/risk-averse-hetero-bo)，MIT；使用重复。不是带物理机会约束的多目标实现。 |
| Rojas Gonzalez 等，SK-MOCBA / SK-MORS，[双目标排序选择作者稿](https://arxiv.org/abs/2209.03919) | 随机克里金结合多目标仿真分配或有限集合 Pareto 识别 | 直接支持多目标下跨设计共享及重复分配；两种算法不可混为同一方法。尚未找到可核实的相应作者代码；不含本项目物理机会约束保证。 |
| Daulton 等 (2022)，[MARS / Robust Multi-Objective Bayesian Optimization under Input Noise，ICML](https://proceedings.mlr.press/v162/daulton22a.html) | 多目标随机输入风险及约束；附录 A.4 确有目标达标与可行性的联合物理概率处理 | [robust_mobo](https://github.com/facebookresearch/robust_mobo)，MIT；两个 hetero 算例是输入扰动异方差，默认观测模型近乎无输出噪声。不是学习未知输出方差的直接对照。 |
| Amini、Van Nieuwenhuyse (2023)，[A Bayesian Optimization Algorithm for Constrained Simulation Optimization Problems with Heteroscedastic Noise](https://link.springer.com/chapter/10.1007/978-3-031-44505-7_6) | SK 和采集函数处理单目标、约束与输出异方差；每设计重复 | 已读作者上传全文。概率写法与实验中确定性真可行判定需区分；尚未找到可核实的作者代码。 |
| Garrido-Merchán、Hernández-Lobato，[PESMOC](https://arxiv.org/abs/1609.01051) / [PPESMOC](https://arxiv.org/abs/2004.00601) | 含未知约束的多目标信息采样 | [PESMOC 作者代码](https://github.com/EduardoGarrido90/Spearmint)、[PPESMOC 作者代码](https://github.com/EduardoGarrido90/spearmint_ppesmoc)；所核实现是同方差观测噪声和潜在函数约束，旧 Python 环境且限学术/非商业用途。不能直接当作物理机会约束算法。 |
| Daulton 等 (2021)，[qNEHVI](https://arxiv.org/abs/2105.08195) / [BoTorch](https://github.com/meta-pytorch/botorch) | 噪声多目标后验积分与超体积采样，支持约束样本接口 | 优先借鉴联合后验抽样及离散候选采集函数。逐观测已知 `train_Yvar` 与学习未知方差曲面不同；普通约束教程不自动解决本项目物理风险。 |
| Angün、Kleijnen (2024)，[Black-box Simulation-Optimization with Quantile Constraints: An Inventory Case Study](https://informs-sim.org/wsc24papers/con187.pdf) | 最小化期望库存成本并限制服务不足的 90% 分位数，显式对应物理机会约束，采用 SK 和重复分配 | 单目标；可借鉴分位数约束建模。作者在该案例未发现两种 EGO 方法有显著差异。没有核实到公开作者实现。 |
| Chen、Zheng、Tan (2024)，[Roadside LiDAR placement ... chance constrained stochastic simulation optimization，TR-C](https://www.sciencedirect.com/science/article/pii/S0968090X24003590) | CARLA–SUMO 随机仿真下最大化期望 mAP，要求 recall 满足物理机会约束；GPR-AKG 与分区方差估计利用设计相似性 | 是与当前研究高度相关的单目标工程先例；尚未核实到配套作者代码。不能用其他 LiDAR 仓库冒充其实现。 |
| Huo 等 (2025)，[A Heteroscedastic Robust Bayesian Optimization Method for Solving Simulation-Based Transportation Problems，Transportation Science，作者全文](https://purehost.bath.ac.uk/ws/files/368633786/2025.07.08.HRBO_final_version.pdf) | 分别估计期望和方差，并分配仿真复制；含排队及 SUMO 案例 | 其物理约束是响应方差上限；采集规则中的概率针对该方差函数的后验不确定性。不是当前的原始响应机会约束。未核实到作者公开代码。 |
| Inatsu 等 (2022)，[Distributionally Robust Chance-constrained BO，ICML](https://proceedings.mlr.press/v162/inatsu22a.html)；Inatsu 等 (2024)，[Multi-objective BO of Risk Measures under Input Uncertainty，AISTATS](https://proceedings.mlr.press/v238/inatsu24a.html) | 前者研究分布鲁棒物理机会约束，后者研究随机输入下多目标风险泛函 | 理论和风险表示值得对照；前者单目标，后者不是本项目完整设定，均未核实到可直接采用的作者实现。 |

另有 Zheng、Bao、Tan 的 [CMRSO：Robust simulation-based optimization for multiobjective problems with constraints](https://link.springer.com/article/10.1007/s10479-024-05963-0)。已核部分采用扰动邻域及局部鲁棒方向机制，与给定概率分布下的机会约束不同。其可访问内容主要为摘要和附录，本轮不对完整数值证据作判断。

关于 MARS 输入扰动生成、默认 GP 噪声、Amini 的具体实验口径、PESMOC 噪声核、BoTorch/Trieste 接口与各仓库许可，见[交集文献和代码核查](literature_chance_mobo_20260924.md)。

[异方差模型代码说明](literature_heteroscedastic_models_20260924.md)还核到了两个 RAHBO 适配问题：其方差估计误差的次高斯假设不能直接用于有限高斯样本产生的中心化卡方误差；随机 sine 示例的相应迭代路径两次调用目标函数，实际生成两批各 k 个响应。前者要求重新论证理论适用性，后者要求按真实仿真调用核算预算，不能照搬迭代数。

## 四、共享信息为何合理，何时有风险

当前模型的加权信息矩阵和估计量为

\[
M_D=\sum_{i\in D}\frac{\phi_i\phi_i^\top}{s_i^2},\quad
C_D=M_D^{-1},\quad
\widehat\beta_D=C_D\sum_{i\in D}\frac{\phi_iG_i}{s_i^2}.
\]

一个设计的观测更新共同的 \(\beta\)，进而改变其他设计的均值估计。具体传递强弱由 \(\phi_x^\top C_D\phi_i/s_i^2\) 决定，属于回归推断；不是把一次仿真算成多个独立重复，也不要求原始仿真噪声跨设计相关。

在正确线性模型、已知相对尺度、独立正态噪声及满秩固定设计条件下，

\[
\widehat\beta_D\sim N(\beta,\sigma^2C_D),\qquad
\mathrm{SSE}_D/\sigma^2\sim\chi^2_{|D|-6}.
\]

因此每设计一次仍可估计共同系数和全局尺度。当前全数据、选择样本和验证样本的残差自由度分别是 3119、776、2337。**该结论来自结构假设，不能推广成“一次观测足够估计任意设计的任意未知方差”。**异方差也不要求禁止重复；复制与新增设计如何分配，本来就是仿真优化的一部分。

GP/SK 通过核函数对未知响应面的相似性建模，当前 WLS 通过有限维特征共享系数。它们是不同的结构选择，不能只因为 GP 更灵活便断定其在当前正确线性模型下更优。线性及核化序贯决策也有成熟的共享参数与置信界理论，见 [Abbasi-Yadkori 等 (2011)](https://papers.nips.cc/paper_files/paper/2011/file/e1d5be1c7f2f456670de3d53c7b54f4a-Paper.pdf) 和 [Chowdhury、Gopalan (2017)](https://proceedings.mlr.press/v70/chowdhury17a.html)；这些结果的条件和优化目标不直接覆盖当前终端安全与超体积质量事件。

最实质的风险是错误结构带来的共同偏差。若真实均值为 \(\phi_x^\top\beta+b(x)\)，则

\[
\mathbb E\widehat m_D(x)-m_{\rm true}(x)
=\phi_x^\top C_D\Phi_D^\top W_Db_D-b(x).
\]

增加数据可以缩小方差，却不一定消除这个偏差。错误的方差形状、非正态尾部或未建模的相关噪声也会破坏当前枢轴推断。边界附近很小的风险偏差就可能改变可行性和最优组合；整体 RMSE 小并不足以证明推荐可靠。

## 五、其他领域是否有有效案例

[Reiker 等 (2021)，Nature Communications](https://www.nature.com/articles/s41467-021-27486-z) 在 OpenMalaria 个体仿真模型校准中，用异方差 GP 等代理模型共享参数设计之间的信息。其问题有 23 个校准参数和 11 个拟合目标，并采用加权总损失；正文报告既有遗传算法结果为 63.7，GP-BO 为 58.3。它提供了真实复杂仿真中有效共享的实例，但不是机会约束 Pareto 集推荐。作者发布了[算法代码](https://github.com/reikth/BayesOpt_Calibration)及[归档版本](https://zenodo.org/records/5595100)。

上述交通和库存案例也表明，共享响应面、方差或分位数信息并非仅用于合成函数。不过，跨设计共享能否转化成可靠的终端选择仍需单独验证：Amini 的作者全文报告，25 次试验中有 21 次曾采到真最优设计，而最终没有一次选中。原文把这一差异联系到目标与可行性估计误差。这与当前研究困难相似，但不是对当前失败原因的直接证明。[作者上传全文](https://www.researchgate.net/publication/374955107_A_Bayesian_Optimization_Algorithm_for_Constrained_Simulation_Optimization_Problems_with_Heteroscedastic_Noise)

Jalali、Van Nieuwenhuyse、Picheny (2017) 的[异方差仿真优化算法比较](https://www.sciencedirect.com/science/article/pii/S037722171730070X)也未发现利用方差信息的方法在所有设置中都显著更好。因此，论文证据支持“共享具有价值且值得检验”，不支持“只要共享就一定成功”。

## 六、如何据此推进当前项目

### 1. 先定位现有模型内的信息与选择问题

最近一轮九个模型的工作评分改善没有转化为真实质量容量改善，仍为 3/9；该量是理想安全删除后的质量上限，不是实际验证成功率。当前全部 3125 个设计已有一次观测，选择使用 782 个，剩余 2343 个用于独立验证。这里首先面对的是**固定预算后的统计推断与终端推荐**，当前结果并非一般 BO 的探索效率试验。[已完成结果](../Progress_20260923_JointSafeQualitySelection.md)

保留并执行既定[风险误差诊断方案](../Research_Plan_v3.36.md)：固定已保存的 124 个模型—设计对，比较选择样本与全样本的均值误差、尺度误差、总风险误差及可行性误判。这项分析不需要新仿真，能区分后续方向：

- 如果全数据明显纠正关键设计误判，优先研究减少样本分割损失，并给出允许数据复用的有效统计论证；不能把全数据估计直接放回原独立验证流程。
- 如果全数据仍不能区分关键点，进一步分析可行边界间隔、质量贡献和信息需求，而不是仅增加内部数值抽样。
- 如果点估计已较准确而推荐仍差，应转向可行性不确定性与容量受限超体积决策的耦合。

这三种判断须来自实际诊断。本轮没有执行该项，也未预先认定预算不足或分割必然是主因。

### 2. 保留解析基准，另建逐步放宽假设的实验

当前强结构案例适合验证公式和区分推断方法，应该保留。一般异方差主张则需要另外设计：先隐藏相对方差函数，再加入均值非线性，最后检查非正态响应或相应分位数模型。不要同时修改全部因素，否则无法定位效果来源。

未知均值和方差的可执行起点是 SK/hetGP；也可对均值与对数方差分别建模。在固定总仿真预算下允许新点探索和已有点复制，明确区分它与当前一次观测规则。非正态情况下应直接研究分位数或违约概率估计，不能沿用正态分位数替换公式并继续声称准确机会约束。

是否把两个目标也改成随机响应，取决于最终论文希望解决的对象：保留确定目标可形成合理且清楚的专门问题；若主张一般随机多目标方法，就需要增加相应目标噪声实验。无需为了贴上“多目标 BO”名称而对已知目标再次拟合代理模型。

### 3. 同一科学问题、同一可用信息与预算下比较

在当前结构基准中，各主要方法都应获知相同特征、目标和相对尺度。未知尺度实验中，各方法都须从各自允许观测学习尺度。禁止共享可作为消融，但不能将其因缺少信息而失败包装为对成熟一般方法的优势。

优先采用一套异方差建模实现和一套多目标决策实现建立基准，例如 hetGP 的建模思路及 BoTorch 的联合抽样/超体积接口。先将约束输入定义成真正的物理风险 \(m(x)+z_{.9}s_G(x)\) 或相应分位数，再比较采集与推荐方法。MARS 仅在明确引入随机输入扰动时成为直接模型对照；RAHBO 的标量均值—方差效用可作为邻近方法或组件，不能替代原问题。

主要预算为独立系统评价总次数 \(B_{\rm sim}=\sum_x n_x\)。若单次返回向量响应，应按一次系统运行计费并明确输出；内部后验抽样、采集函数计算、代理拟合和运行时间单独报告。对外部代码，应核对实际仿真调用位置，不能将迭代次数直接当作评价次数。

### 4. 评价与理论围绕最终决策

同时报告真实违约/错误推荐率、非空推荐率、容量受限真实超体积、达到主要质量要求的频率及仿真预算曲线。均值与方差拟合误差、约束边界校准用来解释机制；它们不能代替最终指标。保留不利结果，已有九模型开发数据不再充当独立确认数据。

理论的潜在增量应落在明确的命题上：如何从跨设计共享推断得到安全的终端集合、何种边界间隔和信息量足以支持高质量推荐、数据复用或失配条件下还能保证什么。现有精确正态线性推断可以保留为特例；不能因为 GP、RAHBO 或线性 bandit 有定理就直接继承本项目保证。

## 七、检索范围与局限

本轮按 `heteroscedastic/heteroskedastic simulation optimization`、`stochastic kriging`、`chance constrained multi-objective Bayesian optimization`、`risk measures input uncertainty` 以及题名、作者和 GitHub 组合检索，并沿原文和作者仓库核查。Google Scholar 直接访问连续失败，因此没有完成 Scholar 站内穷尽检索，也不报告其命中数量或引文统计；判断依据是可取得的一手论文、出版社/会议页面、作者材料和官方代码。

外部代码只作静态阅读，没有安装、运行或大规模下载，兼容性与复现实验效果尚未验证。OpenMalaria 核到了论文代码声明、仓库目录及归档入口，未逐行审完其 R 源码。CMRSO 正文实验部分未完整取得；没有找到作者代码的论文仅记为未核实，不能据此断言代码不存在。所有方法效果均有各自实验范围；本轮不作普遍优势或完整交集无人研究的结论。

配套资料：[当前问题表达与理论审计](current_heteroscedastic_formulation_audit_20260924.md)、[多目标与概率约束代码核查](literature_chance_mobo_20260924.md)、[异方差建模及仿真分配文献](literature_heteroscedastic_models_20260924.md)。
