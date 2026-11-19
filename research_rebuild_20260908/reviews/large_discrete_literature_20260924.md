# 巨大离散空间的信息共享与候选搜索：三项一手对照

2026-09-24；内部研究资料。核对原论文和作者仓库的有关实现；未克隆、安装或执行外部代码，未改主研究文档。此处不判断Tan代码所指“特征空间”，其含义须由本地原文及数据接线确认。

**结论：巨大解空间可以用有限观测共享信息，并在组合域内搜索候选；不需要给每个设计单独估计一个均值，也不需要每步遍历全部设计。三篇文献采用的表示不同，均不能直接称为已经解决本项目的未知异方差、物理机会约束双目标优化。**

| 方法 | 表示与跨设计共享 | 避免全空间枚举的方式 | 论文实际例子 |
|---|---|---|---|
| BOCS，Baptista–Poloczek，ICML 2018 | 二进制设计使用`φ(x)=(1,x_i,x_ix_j)`，共享贝叶斯回归系数，Horseshoe先验促进稀疏；参数数`1+d+d(d−1)/2`。这是相对指数规模函数表的结构压缩，却是相对原始d维输入的特征提升。 | 从系数后验抽样；二次代理上的SDP松弛与随机舍入，或模拟退火寻找候选，不遍历`2^d`。 | Ising 24二进制变量；污染控制25二进制变量，约3355万设计；不能把论文关于数百维SDP计算潜力当成数百维实证。 |
| COMBO，Oh–Tomczak–Gavves–Welling，NeurIPS 2019 | 每变量类别建完全图，序数水平可建路径图；扩散核利用小图谱基与核乘积分解，ARD及Horseshoe先验调节共享。不是先学习一个低维连续潜空间。 | 特征分解成本由全图指数规模降为`Σ_i |V_i|³`；按需计算观测/候选间核。论文用2万随机候选的采集值筛选20个起点后邻域搜索；2万次是代理计算，不是2万次真实评价。 | 原文Pest为21变量×5水平，约`4.77×10^14`，320评价含20初始化；MaxSAT 60二进制变量，约`1.15×10^18`，270评价含20初始化。 |
| CASMOPOLITAN，Wan等，ICML 2021 | 类别相等关系的指数变换核，在原d个变量上共享GP信息；混合域组合类别核与连续核。Hamming信赖域减轻全局模型难以拟合的困难。 | 信赖域内局部邻域采集搜索，配合扩张、收缩、重启；论文明确说明示意全图无需实际构造。不是把所有联合类别编码成一个巨大独热向量。 | Pest 25变量×5水平，约`2.98×10^17`；MaxSAT 60二进制变量。注意此Pest维数与COMBO原文21维不同。 |

以上分别据[BOCS原文§2–4](https://proceedings.mlr.press/v80/baptista18a/baptista18a.pdf)、[COMBO原文§2.3–4.3](https://papers.neurips.cc/paper/8557-combinatorial-bayesian-optimization-using-the-graph-cartesian-product.pdf)、[CASMOPOLITAN原文§3–4](https://proceedings.mlr.press/v139/wan21b/wan21b.pdf)。论文的组合表示建立了可用归纳结构；无法由此推断任意黑箱在很少评价下都可学会。

## 官方代码核实与可复用边界

- **BOCS**：[作者仓库](https://github.com/baptistar/BOCS)，GPL-3.0；原MATLAB依赖CVX，Python版`BOCSpy`的README列Python 2.7/3.5及CVXPY/CVXOPT。已读[`LinReg.py`](https://github.com/baptistar/BOCS/blob/master/BOCSpy/LinReg.py)的`order_effects`：只对已有训练设计构造交互特征；已读[`BOCS.py`](https://github.com/baptistar/BOCS/blob/master/BOCSpy/BOCS.py)的模拟退火与SDP。**直接移植会发生的重复数据问题：`setupData`第19–22行以`np.unique(...,return_index=True)`只保留同设计的首次响应，并未聚合全部重复测量。** 因而本项目不能把该代码原样接入重复仿真接口。原文观测模型为单目标、同方差Gaussian误差；二次截断也会丢失更高阶交互。
- **COMBO**：[作者仓库](https://github.com/QUVA-Lab/COMBO)，[BSD两条款许可](https://github.com/QUVA-Lab/COMBO/blob/master/LICENSE.txt)，README建议Python 3.7。已读[`DiffusionKernel.forward`](https://github.com/QUVA-Lab/COMBO/blob/master/COMBO/graphGP/kernels/diffusionkernel.py)：读取每个变量所需谱基行，逐变量形成并乘合Gram因子，没有构造全设计空间Gram矩阵。可借鉴小图核及按需核计算；采集搜索依据原论文核查，未完整逐文件执行其搜索器。核拟合仍随已观测点数增长，变量水平数很大时小图谱分解本身也有成本。
- **CASMOPOLITAN**：[作者仓库](https://github.com/xingchenwan/Casmopolitan)，MIT；README列Python 3.6、PyTorch 1.6、GPyTorch .3.5等旧依赖。已读[`kernels.py`](https://github.com/xingchenwan/Casmopolitan/blob/main/bo/kernels.py)的`TransformedCategorical`与[`localbo_utils.py`](https://github.com/xingchenwan/Casmopolitan/blob/main/bo/localbo_utils.py)的`local_search`：类别匹配直接生成核值、局部采集比较按需生成邻居。原论文问题定义是标量目标加可学习的单个Gaussian噪声方差，不是未知位置相关方差的双目标机会约束模型；重启收敛结论有假设，不能移作有限预算质量保证。

## 对当前主线的具体含义

1. 应保留“巨大笛卡尔积离散域”作为主问题，441点域承担概率语义与采样机制诊断。实际大域实现须按需编码`x`、构造`φ(x)`或计算`k(x,x')`，并用邻域/信赖域/组合优化生成候选；每一步遍历全部设计的现有小域逻辑不能直接放大。
2. 如果Tan确实已有可解释特征映射，先确认它能否在未评价设计上仅由决策变量计算、是否保留与目标及违约风险相关的信息，再比较原特征、结构交互特征和类别/序数核。特征由真均值、真方差或末端数据构造会改变可用信息，不能当作普通跨设计学习。
3. 新点候选搜索与重复设计的价值比较可以共用一个终端价值准则；但上述三篇提供的是表示/搜索组件。物理违约概率学习、未知异方差处理、两目标Pareto集合价值以及独立末端验证仍须在本项目明确实现和检验。可移植结构并不等于整体算法已通过验证。
4. 大域无法枚举真前沿时须另定可信参照及其误差，不能把“已采样候选中最好”冒充整个解空间的全局最优。保留小域精确参照作为诊断，并报告大域的真实评价次数、访问设计数和候选搜索开销；不要求评价次数与指数空间大小成固定比例。

## 补充的一手入口

根代理补充的 **DASSO：Dice and Slice Simulation Optimization for High-Dimensional Discrete Problems**（Avci、Nelson、Song、Wächter；EJOR 2026，DOI `10.1016/j.ejor.2026.01.005`）更直接针对巨大离散随机仿真优化。已核[作者稿摘要与引言](https://facultyweb.kennesaw.edu/havci/docs/DASSO.pdf)：利用FANOVA及低维GMRF表示，在dice与完整维度slice之间迭代，并避免逐个计算全域采集值；作者报告超过万亿可行设计的实例。这里不把摘要所述维度分解误读成真实目标可分，也不把内部Pareto候选筛选当成双目标优化。其模型假设、代码和与Tan方法的具体关系由根代理继续核查，本备忘录不扩展评审。
