# 语义符号对象清单：主文与电子补充材料

对象：`b72d1f1` 导出的审阅修订副本。清单由逐节人工归类形成；脚本只负责定位和计数，不负责证明对象有意义或彼此不同。

## 计数规则

一个条目表示一个有明确数学/物理角色的对象族。通道、设计、时刻和复制索引的实例不重复计数；同一统计量的向量堆叠、固定通道省略及更新态加撇号作为同族。不同定义、不同数据来源或不同统计角色分开列出。标准算子单独计数，数值常量、计量单位、纯排版宏不计作论文自创符号。局部积分变量及求和指标按明确绑定的作用域登记，不能用全文禁用同一个字母代替作用域判断。

| 类别 | 语义对象条目数 |
|---|---:|
| 模型、算法与具体仿真器对象 | 216 |
| 局部定理、证明与绑定变量 | 106 |
| 性能指标、验证与统计汇报对象 | 30 |
| 标准函数、分布、算子及排队记号 | 30 |
| 合计 | 382 |

“位置”给出当前源码首次可定位的代表性记号，不等同于该行必为完整定义；完整角色在同行释义，主文/EC 的继承关系由专项人工阅读确定。这是命名对象和局部绑定角色的审阅清单，不把 179 个词法切分当作 179 个已证明独立的物理量。

## 下标、上标与作用域约定

- k∈{1,2,3} 为响应通道，k∈{1,2} 为目标通道；i 为访问设计；j、l 依所属集合表示设计、坐标或字典列，求和上下限给出其作用域。r 在观测 Y_{k,i,r} 中为复制索引，在固定复制定理中为固定复制数。
- 1:2 表示两个目标分量；辅助系数的 1: 表示去掉第 0 个截距系数后的部分；协方差元素 (0,0) 是截距不确定性。这些索引是矩阵/向量约定，不是额外物理量。
- 帽号表示由数据估计或选中的对象；横线表示观测均值；波浪号表示 moderated 或混合中间量；new/撇号是增加一次复制后的同一对象；上标 + 仅用于含截距的辅助增广字典。
- mu 与 eta 分别区分响应期望和 log-variance；spatial、pe、comb 分别指空间、局部纯误差和工作精度组合；hyb 指终端混合；OOS 指独立样本评估；s 是宏重复索引。
- ref、ret、adm、vis 分别表示参考、返回、准入、已访问集合；prior、pool、het、final、prev 区分先验、pooled、异方差、最终校准和上次拟合；mu/v 字典下标分别表示均值和方差学习。
- tau 是单次物理响应阈值，alpha 是允许超限概率，gamma_term 是算法的终端证据阈值，p_screen 是经验二项筛查阈值；四者含义不同，保持分开是正确的。

## 明确的复核结论

- 模型层的真实均值/固有方差、均值认知方差、log-variance 认知方差及终端混合预测已分别命名；下标 μ、η、spatial、pe、comb 的作用不同，不能互换。
- 新 ARD 参数使用 vartheta_ARD,k，方差回归仍使用 theta_k；新初始残差使用粗体 r_k。这些定义正确且未引入同一符号的全局重载。
- 原稿纯误差中性目标和残差融合使用两个不同 anchor 子集，却共用 s_geom,k。修订稿已分别定义 s_geom,k 与 s_geom,k,fus。
- EC 的 z_HV 与主文 (R1,R2) 是同一 HV 参考点的两种写法，现已统一为 R=(R1,R2)；OOS p_s 与 p_OOS 已统一为 p_OOS,s，且写明何时省略运行索引。该问题影响读者对齐，不改变数值。
- 随机误差 A/B 与 HV 证明的有限集合 A 属于不同局部证明；建议加集合下标以减少阅读回跳，但这不是数学结论错误。固定迭代 t 与 cumulant 参数 t、求和索引 a 与求积索引 a 亦有明确局部绑定，不是实现冲突。加撇号或 new 表示同一协方差对象增加一次复制后的状态，不另计一种物理量。
- 辅助 Lasso 原先混用了零均值 d_v 维字典和包含截距的字典；现显式使用增广字典 φ_v^+、维数 d_v^+=d_v+1、矩阵 H_v^+，并说明该参考 Lasso 对截距也加惩罚。概率联合界和优化空间已同步，生产算法不变。
- 距离小于容差不构成等价关系。EC A 已把 equivalence class 改为按选中代表逐次屏蔽邻域，准确对应去重实现。

## 覆盖范围与边界

覆盖主文的模型、算法、全部 Lemma/Proposition/Theorem 及其 EC 证明；EC A 的完整更新、融合、收缩、复制、确认与参数表；实验正文与 EC C 的指标、统计记号、独立验证、运行成本，以及两项实际模拟器的显式公式。主文和 EC 所引入的具名变量均在清单中归类，新增公式和局部证明变量亦已纳入。图内标签由图表审阅另行视觉核对，其 HV/GD/IGD/CVR、均值、标准误及 OOS 量采用本清单中的对象；图中数值刻度、颜色和方法专名不计作新数学符号。没有扫描参考文献题名中的数学符号，也没有把源代码内部变量纳入稿件符号总数。

这是可审阅的有限清单；它不声称自动证明所有自然语言表达式一一映射。真正需要统一的同义记号上列，其余已定义对象的同族变体与局部绑定均有可解释的数学角色。

## M. 模型、算法与具体仿真器对象

| 编号 | 符号/同族记法 | 明确含义 | 当前首次代表位置 |
|---|---|---|---|
| M001 | `\mathcal X` | 有限整数设计域 | `main_sec1_to_4.tex:61` |
| M002 | `d` | 设计坐标维数 | `main_sec1_to_4.tex:61` |
| M003 | `x_{L,j}` | 第 j 个坐标的整数下界 | `main_sec1_to_4.tex:61` |
| M004 | `x_{U,j}` | 第 j 个坐标的整数上界 | `main_sec1_to_4.tex:61` |
| M005 | `x,x_i,x^*` | 设计及访问/最优设计实例；索引不产生新的对象族 | `main_sec1_to_4.tex:61` |
| M006 | `\xi` | 一次仿真的随机输入 | `main_sec1_to_4.tex:61` |
| M007 | `Y_k(x,\xi),Y_{k,i,r}` | 响应通道 k 的单次随机观测 | `main_sec1_to_4.tex:61` |
| M008 | `\mu_k(x)` | 响应的真实期望 | `main_sec1_to_4.tex:61` |
| M009 | `\sigma_k(x),\sigma_k^2(x)` | 真实固有标准差及其平方方差 | `main_sec1_to_4.tex:61` |
| M010 | `\eta_k(x)` | 真实 log-variance：log σ² | `main_sec1_to_4.tex:90` |
| M011 | `\varepsilon_k(x,\xi)` | 标准化、均值零方差一的响应创新 | `main_sec1_to_4.tex:73` |
| M012 | `\tau` | 建模约束响应的物理阈值 | `main_sec1_to_4.tex:61` |
| M013 | `W(x,\xi)` | 变换前的原始物理约束量 | `main_sec1_to_4.tex:87` |
| M014 | `\tau_W` | 原始物理约束阈值 | `main_sec1_to_4.tex:87` |
| M015 | `g` | 保持超限事件的严格递增变换 | `main_sec1_to_4.tex:87` |
| M016 | `\alpha` | 允许的物理超限概率 | `main_sec1_to_4.tex:61` |
| M017 | `p(x)` | 真实物理超限概率 | `main_sec1_to_4.tex:76` |
| M018 | `\mathcal F^*` | 真实机会可行设计集 | `main_sec1_to_4.tex:76` |
| M019 | `\mathcal P^*` | 真实机会可行 Pareto 设计集 | `main_sec1_to_4.tex:76` |
| M020 | `\widehat{\mathcal P}` | 算法返回的设计集 | `main_sec1_to_4.tex:69` |
| M021 | `q(x)` | 标准化约束创新的真实 (1−α) 分位数 | `main_sec1_to_4.tex:78` |
| M022 | `\hat q_{1-\alpha}` | 算法校准的共用尾分位数 | `main_sec1_to_4.tex:136` |
| M023 | `z_{1-\alpha}` | 标准正态 (1−α) 分位数 | `main_sec1_to_4.tex:90` |
| M024 | `c(x)` | 真实机会约束裕量 | `main_sec1_to_4.tex:84` |
| M025 | `\hat c(x),\hat c_i` | 估计的机会裕量；i 代表在 x_i 处求值 | `main_sec1_to_4.tex:327` |
| M026 | `\vartheta_{dom}` | 公开域结构类型 box/profile/graph | `main_sec1_to_4.tex:95` |
| M027 | `\phi_{j,l}` | 坐标 j 上阶数 l 的离散正交多项式 | `main_sec1_to_4.tex:97` |
| M028 | `\varphi_v(x)` | 公开方差字典向量 | `main_sec1_to_4.tex:97` |
| M029 | `d_v` | 方差字典列数 | `main_sec1_to_4.tex:97` |
| M030 | `\varphi_\mu(x)` | 公开均值字典向量 | `main_sec1_to_4.tex:97` |
| M031 | `d_\mu` | 均值字典列数 | `main_sec1_to_4.tex:97` |
| M032 | `A_G` | 公开图邻接矩阵 | `main_sec1_to_4.tex:99` |
| M033 | `k_g` | 保留的低频图特征向量数量 | `main_sec1_to_4.tex:99` |
| M034 | `\mathcal D_t` | 截至阶段索引 t 的观测档案 | `main_sec1_to_4.tex:103` |
| M035 | `m` | 当前档案中不同访问设计数量；固定样本定理中为固定 anchor 数 | `main_sec1_to_4.tex:103` |
| M036 | `n_i` | 设计 i 的累计复制数 | `main_sec1_to_4.tex:103` |
| M037 | `\bar Y_{k,i},\bar Y_k` | 样本均值及按访问设计堆叠的向量 | `main_sec1_to_4.tex:103` |
| M038 | `\mathrm{SSE}_{k,i}` | 设计内响应平方离差和 | `main_sec1_to_4.tex:103` |
| M039 | `H_k` | 通道 k 的均值趋势设计矩阵 | `main_sec1_to_4.tex:103` |
| M040 | `d_k` | 保留的均值趋势系数总数，含截距与交互项 | `main_sec1_to_4.tex:103` |
| M041 | `h_k(x)` | 新设计 x 的趋势向量 | `main_sec1_to_4.tex:122` |
| M042 | `\beta_k` | 随机趋势系数 | `main_sec1_to_4.tex:107` |
| M043 | `\hat\beta_k` | 条件 UK 趋势系数估计 | `main_sec1_to_4.tex:124` |
| M044 | `\Lambda_{\mu,k}` | 趋势先验精度矩阵 | `main_sec1_to_4.tex:105` |
| M045 | `\widehat{\mathcal J}_{\mu,k}` | 通道 k 被选中的均值特征支撑 | `main_sec1_to_4.tex:273` |
| M046 | `\mathcal Z_k` | 通道 k 的均值核投影子空间 | `main_sec1_to_4.tex:103` |
| M047 | `\tilde x_k(x)` | 设计在通道 k 均值子空间的投影 | `main_sec1_to_4.tex:103` |
| M048 | `d_{sub}` | 均值核子空间大小上限 | `main_sec1_to_4.tex:103` |
| M049 | `\mathcal A_{mean}` | 所有通道均值选中组的并集 | `ec_appendix_a_algorithms.tex:113` |
| M050 | `\mathcal A_{search}` | 均值与方差组的搜索子空间并集 | `main_sec1_to_4.tex:103` |
| M051 | `K_{f,k}` | 均值残差 GP 的 ARD 核协方差矩阵 | `main_sec1_to_4.tex:105` |
| M052 | `k_{f,k}(x),k_{f,k}(x,x)` | 新设计到档案的核协方差向量及自身协方差 | `main_sec1_to_4.tex:125` |
| M053 | `\varsigma_k^2` | 残差 GP 信号方差 | `main_sec1_to_4.tex:105` |
| M054 | `\boldsymbol\ell_k,\ell_{k,j}` | 通道 k 的 ARD 长度尺度向量及分量 | `main_sec1_to_4.tex:105` |
| M055 | `f_k` | 访问设计上的均值残差 GP 向量 | `main_sec1_to_4.tex:107` |
| M056 | `e_k` | 观测样本均值的噪声向量 | `main_sec1_to_4.tex:107` |
| M057 | `D_k` | 样本均值工作噪声对角矩阵 | `main_sec1_to_4.tex:105` |
| M058 | `d_{k,i}` | D_k 的第 i 个对角元 | `main_sec1_to_4.tex:105` |
| M059 | `d_{min}` | 样本均值噪声方差下限 | `main_sec1_to_4.tex:105` |
| M060 | `\epsilon_{reg}` | 核数值正则项 | `main_sec1_to_4.tex:105` |
| M061 | `K_k` | 残差核协方差加工作噪声 K_f+D | `main_sec1_to_4.tex:117` |
| M062 | `M_k` | 条件趋势后验精度矩阵 | `main_sec1_to_4.tex:117` |
| M063 | `Q_k` | 积分趋势后观测向量的完整边际精度 | `main_sec1_to_4.tex:119` |
| M064 | `u_k(x)` | 用于传播趋势估计不确定性的残差趋势向量 | `main_sec1_to_4.tex:61` |
| M065 | `\hat\mu_k(x)` | 预测的响应期望 | `main_sec1_to_4.tex:122` |
| M066 | `\hat v_{\mu,k}(x)` | 响应期望的工作后验方差 | `main_sec1_to_4.tex:122` |
| M067 | `\hat\eta_k(x)` | 预测的 log-variance | `main_sec1_to_4.tex:228` |
| M068 | `\hat\sigma_k^2(x),\hat\sigma_{k,surr}^2` | 由预测 log-variance 给出的固有方差；surr 明确空间来源 | `main_sec1_to_4.tex:105` |
| M069 | `\hat v_{\eta,k}(x)` | log-variance 的工作后验不确定性 | `ec_appendix_a_algorithms.tex:88` |
| M070 | `\zeta_a^{GH}` | 第 a 个 physicists' Hermite 求积节点 | `main_sec1_to_4.tex:136` |
| M071 | `\omega_a^{GH}` | 除以 √π 后的 Hermite 求积权重 | `main_sec1_to_4.tex:136` |
| M072 | `\eta_a(x)` | 在 log-variance 工作分布上的求积节点值 | `main_sec1_to_4.tex:136` |
| M073 | `\sigma_a(x)` | 求积节点对应的固有标准差 | `main_sec1_to_4.tex:136` |
| M074 | `\widehat P_{feas}(x),P_i` | 模型工作可行概率；P_i 为设计 i 的简写 | `main_sec1_to_4.tex:138` |
| M075 | `\widehat P_{hyb}(x)` | 终端混合预测的工作可行概率 | `main_sec1_to_4.tex:178` |
| M076 | `N` | 优化仿真评价总预算 | `main_sec1_to_4.tex:69` |
| M077 | `N_1` | 初始化预算 | `main_sec1_to_4.tex:170` |
| M078 | `N_2` | 自适应搜索预算 | `main_sec1_to_4.tex:170` |
| M079 | `N_3` | 终端确认预算上限 | `main_sec1_to_4.tex:170` |
| M080 | `\pi_1` | 初始化预算比例 | `main_sec1_to_4.tex:170` |
| M081 | `\pi_3` | 终端确认预算比例 | `main_sec1_to_4.tex:170` |
| M082 | `N_{1,max}` | 初始化预算上限 | `main_sec1_to_4.tex:170` |
| M083 | `\mathcal R` | 至少两次复制的设计索引集 | `main_sec1_to_4.tex:186` |
| M084 | `\mathcal S` | 只有一次观测的设计索引集 | `main_sec1_to_4.tex:186` |
| M085 | `m_0` | 初始化访问的不同设计数量 | `main_sec1_to_4.tex:186` |
| M086 | `m_{pe}` | 纯误差复制核心设计数量 | `main_sec1_to_4.tex:171` |
| M087 | `m_{sc}` | 单复制空间探索设计数量 | `main_sec1_to_4.tex:171` |
| M088 | `r_0` | 初始核心设计的固定复制数 | `main_sec1_to_4.tex:171` |
| M089 | `\mathcal L_0` | 初始化整数 LHD 候选池 | `main_sec1_to_4.tex:186` |
| M090 | `L_{lev,t}(x)` | 第 t 次选择的 ridge 杠杆得分 | `main_sec1_to_4.tex:171` |
| M091 | `H_{v,t}` | 已选初始化设计的方差字典行矩阵 | `main_sec1_to_4.tex:186` |
| M092 | `\lambda_0` | 初始化杠杆矩阵的 ridge 正则强度 | `main_sec1_to_4.tex:186` |
| M093 | `\mathcal C_k` | 被判为零变化 ties 的 anchor 集 | `main_sec1_to_4.tex:222` |
| M094 | `S_{k,i}^2` | 设计内无偏样本方差 SSE/(n−1) | `ec_appendix_a_algorithms.tex:37` |
| M095 | `\nu_i` | 设计 i 的纯误差自由度 n_i−1 | `main_sec1_to_4.tex:227` |
| M096 | `\hat\sigma_{pool,k}^2` | 自由度加权 pooled 固有方差估计 | `main_sec1_to_4.tex:224` |
| M097 | `s_{0,k}^2` | 非 tie 方差下分位数的 moderation 先验尺度 | `ec_appendix_a_algorithms.tex:37` |
| M098 | `\alpha_{prior}` | 先验尺度所用下分位数水平 | `main_sec1_to_4.tex:222` |
| M099 | `s_{geom,k}^2` | 纯误差中性目标的几何方差尺度 | `ec_appendix_a_algorithms.tex:37` |
| M100 | `s_{geom,k,fus}^2` | 残差融合目标的几何方差尺度，具有单独 anchor 条件 | `ec_appendix_a_algorithms.tex:75` |
| M101 | `\nu_0` | 纯误差 moderation 的先验自由度 | `ec_appendix_a_algorithms.tex:37` |
| M102 | `\tilde\nu_i` | 加入先验自由度后的有效自由度 | `ec_appendix_a_algorithms.tex:37` |
| M103 | `y_{v,k,i}` | 方差回归的偏差修正 log-variance 目标 | `ec_appendix_a_algorithms.tex:39` |
| M104 | `\tilde\omega_{k,i}` | cap 前的纯误差精度权重 | `main_sec1_to_4.tex:222` |
| M105 | `\omega_{k,i}` | cap 后的方差回归权重 | `main_sec1_to_4.tex:222` |
| M106 | `w_{tie}` | 零变化 anchor 的形状权重衰减 | `ec_appendix_a_algorithms.tex:42` |
| M107 | `c_{cap}` | anchor 精度相对中位数的上限倍数 | `ec_appendix_a_algorithms.tex:42` |
| M108 | `\mathcal M_{\mu,k}` | 同步后的通道均值 UK 模型 | `ec_appendix_a_algorithms.tex:36` |
| M109 | `I_{ref}` | 是否重新选择支撑和核参数的指示量 | `ec_appendix_a_algorithms.tex:36` |
| M110 | `y_{v,k,j}^{\mathcal S}` | 仅用单复制数据形成的辅助方差目标 | `ec_appendix_a_algorithms.tex:49` |
| M111 | `\tilde s_{med,k}^2` | 由 LOO 残差中位数得到的尺度 | `ec_appendix_a_algorithms.tex:51` |
| M112 | `\tilde e_{k,j}^2` | 单复制辅助方向的 moderated 平方残差 | `ec_appendix_a_algorithms.tex:49` |
| M113 | `\widehat{\mathcal J}_{v,k}^{\mathcal S}` | 仅在单复制集上选出的方差支撑 | `ec_appendix_a_algorithms.tex:54` |
| M114 | `\hat\theta_k^{\mathcal S}` | 仅在单复制集上拟合的方差方向系数 | `ec_appendix_a_algorithms.tex:54` |
| M115 | `\hat d_{v,k,i}` | 辅助方差方向在 anchor i 的预测值 | `main_sec1_to_4.tex:223` |
| M116 | `\hat s_{proj,k}` | 辅助方向与独立纯误差目标的加权投影斜率 | `main_sec1_to_4.tex:223` |
| M117 | `p_{1-sided}` | 单侧方向检验的尾量 | `ec_appendix_a_algorithms.tex:55` |
| M118 | `p_{split}` | 允许融合的单侧尾量阈值 | `ec_appendix_a_algorithms.tex:267` |
| M119 | `s_{min}` | 允许融合的最低方向斜率 | `ec_appendix_a_algorithms.tex:267` |
| M120 | `c_{eBIC}^{\mathcal S}` | 辅助方向筛选的 eBIC 系数 | `ec_appendix_a_algorithms.tex:54` |
| M121 | `M_{cal,k}` | anchor LOO 平方残差的归一化中位数比率 | `ec_appendix_a_algorithms.tex:59` |
| M122 | `\kappa_{cal,k}` | anchor 残差一致性给出的信任权重 | `ec_appendix_a_algorithms.tex:62` |
| M123 | `v_{epi,k,j}` | 单复制 LOO 观测方差扣除旧固有方差后的 epistemic 分量 | `ec_appendix_a_algorithms.tex:65` |
| M124 | `\hat\sigma_{k,prev}^2` | 融合更新前一次拟合的固有方差 | `ec_appendix_a_algorithms.tex:65` |
| M125 | `s_{max,k,j}^2` | pooled 与旧局部方差的最大尺度包络 | `ec_appendix_a_algorithms.tex:65` |
| M126 | `\kappa_{epi}` | 允许融合的 epistemic 比例阈值 | `ec_appendix_a_algorithms.tex:67` |
| M127 | `\mathcal S_k^\star` | 通过 epistemic 过滤的单复制设计集 | `ec_appendix_a_algorithms.tex:72` |
| M128 | `\pi_{rel,k,j}` | 残差融合的相对精度折扣 | `ec_appendix_a_algorithms.tex:75` |
| M129 | `c_{\chi^2_{1,eb}}` | 融合 log-chi-square 参考分布的偏差修正 | `ec_appendix_a_algorithms.tex:75` |
| M130 | `\widehat{\mathcal J}_{v,k}` | 最终选择的方差字典支撑 | `ec_appendix_a_algorithms.tex:54` |
| M131 | `\hat\theta_k` | Bayesian ridge 方差趋势系数点估计 | `ec_appendix_a_algorithms.tex:54` |
| M132 | `\Sigma_{\theta,k}` | 方差趋势系数的工作后验协方差 | `ec_appendix_a_algorithms.tex:78` |
| M133 | `\Lambda_{v,k}` | 方差趋势先验精度 | `ec_appendix_a_algorithms.tex:78` |
| M134 | `n_{eff}` | Kish 有效样本量 | `ec_appendix_a_algorithms.tex:78` |
| M135 | `c_{eBIC}` | 最终方差支撑筛选的 eBIC 系数 | `ec_appendix_a_algorithms.tex:54` |
| M136 | `s_{v,max}` | 方差特征数量上限 | `ec_appendix_a_algorithms.tex:268` |
| M137 | `\mathrm{RSS}_1` | 选中方差模型的加权残差平方和 | `ec_appendix_a_algorithms.tex:79` |
| M138 | `\mathrm{RSS}_0` | pooled 方差模型的加权残差平方和 | `ec_appendix_a_algorithms.tex:79` |
| M139 | `\mathrm{df}_1` | F 工作分数的非恒定特征数量 | `ec_appendix_a_algorithms.tex:79` |
| M140 | `\mathrm{df}_2` | 拟合目标数扣除系数数的残差自由度 | `ec_appendix_a_algorithms.tex:79` |
| M141 | `F_k` | F 参考收缩统计量 | `ec_appendix_a_algorithms.tex:81` |
| M142 | `p_{raw}` | F 参考分布的原始上尾量 | `ec_appendix_a_algorithms.tex:82` |
| M143 | `p_{adj}` | 维数调整后的工作收缩分数 | `ec_appendix_a_algorithms.tex:83` |
| M144 | `d_{eff}` | F 收缩的维数调整因子 | `main_sec1_to_4.tex:224` |
| M145 | `p_{thresh}` | 允许非 pooled 收缩的工作分数阈值 | `ec_appendix_a_algorithms.tex:85` |
| M146 | `\rho_k` | heteroscedastic 与 pooled log-variance 的混合权重 | `main_sec1_to_4.tex:224` |
| M147 | `h_{v,k}(x)` | 带截距的选中方差特征向量 | `ec_appendix_a_algorithms.tex:86` |
| M148 | `\hat\eta_{het,k}(x)` | 收缩之前的异方差回归预测 | `main_sec1_to_4.tex:225` |
| M149 | `\tilde\eta_k(x)` | pooled 混合后、聚合校准前的 log-variance | `main_sec1_to_4.tex:225` |
| M150 | `\delta_{post,k}` | 使聚合纯误差守恒的 log-scale 平移 | `main_sec1_to_4.tex:227` |
| M151 | `\hat\sigma_{final}^2` | 恒等式中最终校准方差的显式别名 | `main_sec1_to_4.tex:240` |
| M152 | `W_k` | 初始均值 ridge 的截断逆样本均值噪声权重矩阵 | `ec_appendix_a_algorithms.tex:124` |
| M153 | `\beta_{0,k}` | ARD 拟合之前的初始 ridge 趋势系数 | `ec_appendix_a_algorithms.tex:126` |
| M154 | `\boldsymbol r_k` | 初始趋势残差向量 | `ec_appendix_a_algorithms.tex:127` |
| M155 | `\vartheta_{ARD,k}` | ARD 核的对数信号方差与对数长度尺度参数 | `ec_appendix_a_algorithms.tex:129` |
| M156 | `\mathcal L_k` | 实际 ARD 残差负 log-likelihood 加长度尺度惩罚 | `ec_appendix_a_algorithms.tex:131` |
| M157 | `s_{\mu,max}` | 均值特征数量上限 | `ec_appendix_a_algorithms.tex:269` |
| M158 | `\ell_{rng}` | 允许的 ARD 长度尺度区间 | `ec_appendix_a_algorithms.tex:269` |
| M159 | `T_{ref}` | 支撑/核参数重新筛选的周期 | `main_sec1_to_4.tex:176` |
| M160 | `R_{TR}` | trust-region 数量 | `main_sec1_to_4.tex:174` |
| M161 | `\Delta_{TR,j_{TR}}` | 第 j_TR 个 trust-region 的离散半径 | `ec_appendix_a_algorithms.tex:108` |
| M162 | `\mathcal P_t` | 模型判为可行的预测非支配目标集 | `main_sec1_to_4.tex:260` |
| M163 | `\alpha_{cEHVI}(x)` | 新点采样的约束 EHVI 得分 | `main_sec1_to_4.tex:262` |
| M164 | `\alpha_{rep}(x_i)` | 重复评价的预算竞争得分 | `main_sec1_to_4.tex:267` |
| M165 | `\mathcal C_{rep}` | Stage-2 允许复制的设计索引集 | `main_sec1_to_4.tex:265` |
| M166 | `S_{front,i}` | 设计 i 的预测前沿利益量 | `main_sec1_to_4.tex:268` |
| M167 | `\Delta\mathrm{HV}_i` | 加入/删除设计 i 的预测 HV 变化 | `main_sec1_to_4.tex:271` |
| M168 | `\Delta v_{\mu,i}` | 复制一次的约束均值方差精确条件减少量 | `ec_appendix_a_algorithms.tex:163` |
| M169 | `u_{\mu,i}` | 复制的约束均值方差相对减少量 | `main_sec1_to_4.tex:271` |
| M170 | `u_{\eta,i}` | 复制的纯误差 log-variance 信息减少代理 | `main_sec1_to_4.tex:271` |
| M171 | `\mathcal H_{bin,i}` | 归一化二元可行性熵 | `main_sec1_to_4.tex:268` |
| M172 | `\omega_{var}` | 复制分数的方差信息分量权重 | `ec_appendix_a_algorithms.tex:171` |
| M173 | `I_i` | 复制的合成信息利益量 | `main_sec1_to_4.tex:268` |
| M174 | `d_{pool}` | 已确认近同方差时的复制得分阻尼 | `main_sec1_to_4.tex:268` |
| M175 | `e_{-i,k}` | 固定模型下的 leave-one-design-out 残差 | `main_sec1_to_4.tex:281` |
| M176 | `v_{-i,k}^{LOO}` | 固定模型下的 leave-one-design-out 观测预测方差 | `main_sec1_to_4.tex:282` |
| M177 | `V_k` | 访问设计上的潜在均值后验协方差 | `main_sec1_to_4.tex:283` |
| M178 | `\delta_{k,i}` | 增加一次复制所引起的样本均值噪声对角变化 | `main_sec1_to_4.tex:285` |
| M179 | `v_{spatial,i}` | 固定空间 log-variance 工作不确定性输入 | `main_sec1_to_4.tex:290` |
| M180 | `v_{pe,i}` | 固定次数 Gaussian 纯误差 log-variance 采样方差 | `main_sec1_to_4.tex:290` |
| M181 | `v_{comb,i}` | 空间与局部纯误差的工作精度组合 | `main_sec1_to_4.tex:292` |
| M182 | `K_{fin}` | Stage-3 活跃 finalist 数量上限 | `main_sec1_to_4.tex:178` |
| M183 | `\varepsilon_{tie}` | 预测目标距离去重容差 | `main_sec1_to_4.tex:311` |
| M184 | `w_{hyb,i}` | 终端约束经验量的混合权重 | `main_sec1_to_4.tex:311` |
| M185 | `\tilde s_{3,i}^2` | 终端约束的 moderated 局部样本方差 | `main_sec1_to_4.tex:311` |
| M186 | `\nu_{mod}` | 终端 moderation 的先验复制数 4 | `ec_appendix_a_algorithms.tex:271` |
| M187 | `\mu_{3,i}^{hyb}` | 单侧风险 safeguard 后的约束均值 | `main_sec1_to_4.tex:313` |
| M188 | `\sigma_{3,i}^{2,hyb}` | 单侧风险 safeguard 后的固有约束方差 | `main_sec1_to_4.tex:314` |
| M189 | `v_{\mu,3,i}^{hyb}` | 终端约束均值的工作不确定性 | `main_sec1_to_4.tex:315` |
| M190 | `v_{\eta,3,i}^{hyb}` | 终端约束 log-variance 的工作不确定性 | `main_sec1_to_4.tex:317` |
| M191 | `\pi_{pe,i}` | 终端局部纯误差的精度贡献；单复制为零 | `ec_appendix_a_algorithms.tex:218` |
| M192 | `\mathcal A_{t_3}` | 当前活跃 finalist 设计集 | `ec_appendix_a_algorithms.tex:193` |
| M193 | `\mathcal V_{excl}` | 终端确认中已排除的设计集 | `ec_appendix_a_algorithms.tex:183` |
| M194 | `t_{mid}` | Stage-3 中点重新筛选时刻 | `ec_appendix_a_algorithms.tex:183` |
| M195 | `I_{mid}` | 当前是否处于中点的指示量 | `ec_appendix_a_algorithms.tex:194` |
| M196 | `U_{s3}` | 是否有尚未进入模型拟合的终端观测 | `ec_appendix_a_algorithms.tex:183` |
| M197 | `E_i` | 设计 i 物理超限事件累计次数 | `ec_appendix_a_algorithms.tex:150` |
| M198 | `p_{bin}(E;n,\alpha)` | 在基准风险 α 下的二项上尾量 | `ec_appendix_a_algorithms.tex:188` |
| M199 | `p_{screen}` | 经验超限筛查的尾量阈值 | `main_sec1_to_4.tex:332` |
| M200 | `\mathcal E_i` | 设计 i 是否通过实际经验超限筛查 | `ec_appendix_a_algorithms.tex:186` |
| M201 | `\gamma_{term}` | 终端可行概率准入阈值 | `main_sec1_to_4.tex:319` |
| M202 | `\Delta_{unrep}` | 对单复制终端候选增加的准入阈值 | `ec_appendix_a_algorithms.tex:272` |
| M203 | `\mathcal A_{exc}` | 通过经验超限筛查的候选索引集 | `ec_appendix_a_algorithms.tex:207` |
| M204 | `L_{feas,i}` | 终端混合可行概率的对数 | `ec_appendix_a_algorithms.tex:207` |
| M205 | `w_{obj,i}` | 终端目标经验均值的混合权重 | `ec_appendix_a_algorithms.tex:233` |
| M206 | `\widetilde\mu_{k,i}` | 终端排序与非支配提取使用的目标混合均值 | `ec_appendix_a_algorithms.tex:234` |
| M207 | `s_{c,i}` | 用于确认优先级的 delta-method 机会裕量标准误 | `ec_appendix_a_algorithms.tex:242` |
| M208 | `\phi_{rep}(n_i)` | 终端确认对低复制设计的优先倍数 | `ec_appendix_a_algorithms.tex:247` |
| M209 | `d_{cert,i}` | 已较充分确认的设计的优先级阻尼 | `ec_appendix_a_algorithms.tex:247` |
| M210 | `\alpha_{conf}(x_i)` | 终端确认选择优先级 | `main_sec1_to_4.tex:319` |
| M211 | `\Upsilon_{day}` | ED 仿真每日 lognormal 到达激增乘子 | `S_HetMOO_Operations_Research_Manuscript.tex:143` |
| M212 | `W_{90}(x,\xi)` | ED 单日等待延迟的 90 分位数 | `S_HetMOO_Operations_Research_Manuscript.tex:143` |
| M213 | `G_{grid,\iota}(x,\xi)` | 微电网第 ι 小时馈线购电/导入功率 | `S_HetMOO_Operations_Research_Manuscript.tex:159` |
| M214 | `n_0` | 外部比较器的初始设计数 | `ec_appendix_c_specs.tex:68` |
| M215 | `r_{infill}` | SK 比较器新点的固定复制数 | `ec_appendix_c_specs.tex:71` |
| M216 | `\zeta_x` | VEPM 比较器的局部方差偏离项 | `ec_appendix_c_specs.tex:73` |

## L. 局部定理、证明与绑定变量

| 编号 | 符号/同族记法 | 明确含义 | 当前首次代表位置 |
|---|---|---|---|
| L001 | `i` | 主要为访问设计索引；矩阵元素中继承同一设计顺序 | `main_sec1_to_4.tex:103` |
| L002 | `j` | 坐标/字典或单复制设计索引，由该式所属集合局部绑定 | `main_sec1_to_4.tex:61` |
| L003 | `l` | 多项式阶数或中位数求和设计索引，作用域在所在式内 | `ec_appendix_a_algorithms.tex:51` |
| L004 | `k` | 响应通道索引 k∈{1,2,3}，目标子式使用 {1,2} | `main_sec1_to_4.tex:61` |
| L005 | `r` | 单次复制索引；纯误差定理中明确绑定为固定复制数 | `main_sec1_to_4.tex:103` |
| L006 | `t (迭代)` | 初始化/搜索迭代索引 | `main_sec1_to_4.tex:172` |
| L007 | `t_3` | 终端确认迭代索引 | `main_sec1_to_4.tex:178` |
| L008 | `t (cumulant)` | cumulant 生成函数的局部变换参数 | `ec_appendix_b_proofs.tex:39` |
| L009 | `a (GH)` | Hermite 求积节点索引 1,…,7 | `main_sec1_to_4.tex:139` |
| L010 | `a (Poisson)` | 非中心分布混合公式中的整数求和变量 | `ec_appendix_b_proofs.tex:65` |
| L011 | `j_{TR}` | trust-region 索引 | `ec_appendix_a_algorithms.tex:108` |
| L012 | `\iota` | 物理运行小时索引 1,…,24 | `S_HetMOO_Operations_Research_Manuscript.tex:143` |
| L013 | `s` | 宏重复索引，p_max^(s) 等的运行编号 | `ec_appendix_c_tables.tex:36` |
| L014 | `x_A,x_B` | 示例中的两个具体设计 | `main_sec1_to_4.tex:148` |
| L015 | `x_6` | 示例中的第六个控制坐标 | `main_sec1_to_4.tex:148` |
| L016 | `F_{\varepsilon,x}` | 给定设计的标准化创新 CDF | `ec_appendix_b_proofs.tex:12` |
| L017 | `z (quantile)` | 广义分位数集合中的实数变量 | `main_sec1_to_4.tex:78` |
| L018 | `u (CDF)` | 经验 CDF 一致界中的实数阈值 | `ec_appendix_b_proofs.tex:136` |
| L019 | `y (trigamma)` | 复制数 r 经线性变换得到的正参数；同名 Taylor 局部参数局部绑定 | `ec_appendix_b_proofs.tex:45` |
| L020 | `v (integral)` | trigamma 积分表示的正实数积分变量 | `ec_appendix_b_proofs.tex:45` |
| L021 | `C_k` | UK 证明中积分趋势后的总观测协方差 | `ec_appendix_b_proofs.tex:31` |
| L022 | `c_k(x)` | UK 证明中新设计到观测向量的完整交叉协方差 | `ec_appendix_b_proofs.tex:27` |
| L023 | `\nu` | 纯误差定理中固定复制数 r−1 | `main_sec1_to_4.tex:190` |
| L024 | `S^2` | 纯误差定理中单一固定设计的样本方差 | `main_sec1_to_4.tex:190` |
| L025 | `c_r` | 固定复制数下 log-variance 的 digamma 偏差修正 | `main_sec1_to_4.tex:190` |
| L026 | `\epsilon_v` | 纯误差目标的中心化 log-variance 误差；回归中按 anchor 堆叠 | `main_sec1_to_4.tex:190` |
| L027 | `\kappa_{sub,\nu}^2` | sub-exponential 二次增长界参数 | `main_sec1_to_4.tex:196` |
| L028 | `\beta_{sub,\nu}` | sub-exponential 变换范围参数 | `main_sec1_to_4.tex:196` |
| L029 | `G` | 标准 Gamma 混合随机变量 | `ec_appendix_b_proofs.tex:37` |
| L030 | `K_{\epsilon_v}` | log-Gamma 误差的 cumulant 生成函数 | `ec_appendix_b_proofs.tex:39` |
| L031 | `N_{pe}` | 固定 anchor 总复制预算 m_pe r | `main_sec1_to_4.tex:201` |
| L032 | `\phi(r)` | 每单位固定预算的 log-variance 效率因子 | `main_sec1_to_4.tex:201` |
| L033 | `B_{pe}` | 覆盖约束命题中的固定纯误差预算上限 | `main_sec1_to_4.tex:201` |
| L034 | `m_r,m_2,m_3` | 每个固定复制数 r 所允许的 anchor 数 | `main_sec1_to_4.tex:201` |
| L035 | `m_{min}` | 覆盖约束所需的最少 anchor 数 | `main_sec1_to_4.tex:201` |
| L036 | `r_0^\star` | 该覆盖约束命题中的最优固定复制数 | `main_sec1_to_4.tex:199` |
| L037 | `\gamma_0(v)` | trigamma 积分表示的辅助函数 | `ec_appendix_b_proofs.tex:45` |
| L038 | `s_0` | 整数预算除以 3 的余数，取 0、1、2 | `ec_appendix_b_proofs.tex:57` |
| L039 | `e` | 独立预测器与单次观测的误差 | `main_sec1_to_4.tex:213` |
| L040 | `\delta_{nc}` | 标准化均值失配的非中心参数 | `main_sec1_to_4.tex:213` |
| L041 | `c_{res}` | 单自由度 log-chi-square 偏差修正 | `main_sec1_to_4.tex:213` |
| L042 | `B_{nc}` | 非中心平方残差 log 目标的偏差函数 | `main_sec1_to_4.tex:215` |
| L043 | `J` | 非中心 chi-square 的 Poisson 混合随机指标 | `ec_appendix_b_proofs.tex:61` |
| L044 | `m'` | digamma 有限求和中的整数索引 | `ec_appendix_b_proofs.tex:61` |
| L045 | `v_i` | Hölder 比较中校准前的正方差值 | `main_sec1_to_4.tex:240` |
| L046 | `T` | Hölder 证明中的聚合 SSE 总量 | `ec_appendix_b_proofs.tex:77` |
| L047 | `\bar v_{pool}` | Hölder 证明中自由度加权平均方差 | `ec_appendix_b_proofs.tex:77` |
| L048 | `\rho` | 固定通道下用于守恒/收缩命题的泛化混合权重 | `main_sec1_to_4.tex:240` |
| L049 | `\sigma_0^2` | 独立方向检验命题中的同方差 Gaussian 真实方差 | `ec_appendix_b_proofs.tex:84` |
| L050 | `\mathcal D_{\mathcal S}` | 仅含单复制设计的数据集 | `main_sec1_to_4.tex:241` |
| L051 | `\bar d_\omega` | 方向检验中加权中心化所用的方向均值 | `ec_appendix_b_proofs.tex:84` |
| L052 | `\theta` | 辅助固定样本 log-variance 真实稀疏系数 | `main_sec1_to_4.tex:247` |
| L053 | `\hat\theta^{Lasso}` | 辅助固定样本 Lasso 系数估计 | `main_sec1_to_4.tex:247` |
| L054 | `\mathcal J_v^*` | 辅助真系数非零支撑 | `ec_appendix_b_proofs.tex:93` |
| L055 | `s_v^*` | 辅助真系数非零数量 | `main_sec1_to_4.tex:247` |
| L056 | `\varphi_v^+` | 辅助 Lasso 的增广公开字典，明确包含截距 | `main_sec1_to_4.tex:247` |
| L057 | `d_v^+` | 增广字典维数 d_v+1 | `main_sec1_to_4.tex:247` |
| L058 | `B_\psi` | 辅助增广字典的逐坐标绝对值上界 | `main_sec1_to_4.tex:247` |
| L059 | `\kappa_{RE}` | 规定稀疏锥上的 restricted-eigenvalue 常数 | `main_sec1_to_4.tex:247` |
| L060 | `\lambda_{Lasso}` | Bernstein 界给出的辅助 Lasso 惩罚 | `main_sec1_to_4.tex:250` |
| L061 | `H_v^+` | 固定 anchor 增广字典矩阵，含截距，共 d_v+1 列 | `ec_appendix_b_proofs.tex:93` |
| L062 | `y_v` | 固定 anchor 的未经 moderation 的 log-variance 目标向量 | `ec_appendix_b_proofs.tex:93` |
| L063 | `\Delta` | Lasso 系数误差向量 | `ec_appendix_b_proofs.tex:97` |
| L064 | `\vartheta` | Lasso 优化中局部系数变量；不同于加下标的 ARD/域参数 | `ec_appendix_b_proofs.tex:97` |
| L065 | `\delta` | 固定样本集中界的失败概率 | `main_sec1_to_4.tex:247` |
| L066 | `t_\delta` | 列联合界的对数因子 log(2d_v/δ) | `ec_appendix_b_proofs.tex:93` |
| L067 | `B_{f,k}` | UK 秩一证明中的潜在均值先验协方差 | `ec_appendix_b_proofs.tex:107` |
| L068 | `\mathbf e_i` | 秩一扰动所用的第 i 个标准坐标向量 | `ec_appendix_b_proofs.tex:111` |
| L069 | `F (DKW)` | 固定创新分布的 CDF | `main_sec1_to_4.tex:302` |
| L070 | `f (DKW)` | 该 CDF 的密度 | `main_sec1_to_4.tex:302` |
| L071 | `q (DKW)` | 固定创新分布的真实分位数，q(x) 的固定设计简写 | `main_sec1_to_4.tex:302` |
| L072 | `q_0` | DKW 混合中的参考分位数 | `main_sec1_to_4.tex:302` |
| L073 | `\tilde q` | DKW 中参考值与经验分位数的凸混合 | `main_sec1_to_4.tex:302` |
| L074 | `\varrho_q` | DKW 的正密度邻域半径 | `main_sec1_to_4.tex:302` |
| L075 | `f_{min}` | DKW 邻域内的密度下界 | `main_sec1_to_4.tex:302` |
| L076 | `a_\delta` | DKW 经验 CDF 误差半径 | `main_sec1_to_4.tex:302` |
| L077 | `\tilde\varepsilon_i` | DKW 中被扰动的创新样本 | `main_sec1_to_4.tex:302` |
| L078 | `\Delta_{\tilde\varepsilon}` | 逐样本扰动上界 | `main_sec1_to_4.tex:302` |
| L079 | `E_{\tilde\varepsilon}` | 扰动上界成立的事件 | `main_sec1_to_4.tex:302` |
| L080 | `q_{\tilde\varepsilon}` | 扰动样本的经验广义逆分位数 | `main_sec1_to_4.tex:302` |
| L081 | `w` | DKW/线性混合命题中固定于 [0,1] 的混合系数 | `main_sec1_to_4.tex:302` |
| L082 | `\widehat F_n` | DKW 中经验 CDF | `ec_appendix_b_proofs.tex:136` |
| L083 | `u_+` | DKW 的右侧分位数界位置 | `ec_appendix_b_proofs.tex:138` |
| L084 | `u_{-,h}` | 严格 CDF 左界使用的下侧位置 | `ec_appendix_b_proofs.tex:138` |
| L085 | `h (DKW)` | 下侧位置严格化并趋于零的正偏移 | `ec_appendix_b_proofs.tex:138` |
| L086 | `A (error)` | 线性混合命题中空间均值预测误差 | `main_sec1_to_4.tex:331` |
| L087 | `B (error)` | 线性混合命题中本地样本均值误差 | `main_sec1_to_4.tex:331` |
| L088 | `n (reference)` | 固定样本集中/二项命题中的样本数，n_i 的固定设计简写 | `main_sec1_to_4.tex:332` |
| L089 | `E (reference)` | 固定次数二项命题的随机超限数，E_i 的固定设计简写 | `main_sec1_to_4.tex:332` |
| L090 | `E^\star(n)` | 单独二项筛查允许的最大超限次数 | `main_sec1_to_4.tex:332` |
| L091 | `p_1` | 二项误纳上界中的不可行风险下界 | `main_sec1_to_4.tex:332` |
| L092 | `G_{bin}(E;n)` | 证明中单独二项筛查的通过指标，与实际完整 E_i 区分 | `ec_appendix_b_proofs.tex:171` |
| L093 | `c_1` | 标准化残差正仿射不变性的正尺度 | `ec_appendix_b_proofs.tex:163` |
| L094 | `c_0` | 标准化残差正仿射不变性的位移 | `ec_appendix_b_proofs.tex:163` |
| L095 | `\mathcal U_{vis}` | HV 分解定理中的已访问设计集 | `main_sec1_to_4.tex:341` |
| L096 | `L_1,L_2` | HV 误差几何界使用的目标矩形下界 | `main_sec1_to_4.tex:341` |
| L097 | `\epsilon_c` | 已访问集合上的统一机会裕量误差界 | `main_sec1_to_4.tex:341` |
| L098 | `\epsilon_k` | 已访问集合上的目标均值误差界 | `main_sec1_to_4.tex:341` |
| L099 | `a_{buf}` | HV 定理中用于准入的安全裕量缓冲 | `main_sec1_to_4.tex:341` |
| L100 | `\mathcal I` | 满足更严格真实裕量条件的安全内部 | `main_sec1_to_4.tex:341` |
| L101 | `\mathcal I_{vis}` | 被访问的安全内部 | `main_sec1_to_4.tex:341` |
| L102 | `\mathcal C_{adm}` | HV 定理假定的已准入设计集 | `main_sec1_to_4.tex:341` |
| L103 | `\delta_{sel}` | 已准入集到返回集的预测 HV 选择损失 | `main_sec1_to_4.tex:341` |
| L104 | `A\subseteq\mathcal U_{vis}` | HV 几何证明中的任意有限设计子集，与误差变量 A 作用域分离 | `ec_appendix_b_proofs.tex:180` |
| L105 | `\mathcal D(A),\widehat{\mathcal D}(A)` | 真实与预测目标形成的支配区域 | `ec_appendix_b_proofs.tex:182` |
| L106 | `L_{HV}` | 目标统一误差引起的 HV 面积误差上界 | `ec_appendix_b_proofs.tex:190` |

## E. 性能指标、验证与统计汇报对象

| 编号 | 符号/同族记法 | 明确含义 | 当前首次代表位置 |
|---|---|---|---|
| E001 | `R=(R_1,R_2)` | 固定 HV 参考点，EC 与理论已统一 | `main_sec1_to_4.tex:341` |
| E002 | `\HV` | 固定参考点下的可行目标支配面积 | `main_sec1_to_4.tex:341` |
| E003 | `\widehat{\HV}` | 相同参考点下用预测目标计算的 HV | `main_sec1_to_4.tex:341` |
| E004 | `\mathrm{HV}_{ref}` | 参考前沿对应的 HV 归一化常数 | `ec_appendix_c_specs.tex:12` |
| E005 | `\mathcal Y_{ret}` | 真实可行返回设计的目标向量集 | `ec_appendix_c_tables.tex:6` |
| E006 | `\mathcal Y_{ref}` | 有限参考目标前沿点集 | `ec_appendix_c_tables.tex:6` |
| E007 | `\lambda_2` | 二维 Lebesgue 面积 | `ec_appendix_c_tables.tex:6` |
| E008 | `y,z` | GD/IGD 中分别取自返回/参考前沿的目标向量 | `ec_appendix_c_tables.tex:8` |
| E009 | `\mathrm{GD}` | 返回可行点到参考集的平均最近 Euclidean 距离 | `ec_appendix_c_tables.tex:15` |
| E010 | `\mathrm{IGD}` | 参考集到返回可行集的平均最近 Euclidean 距离 | `ec_appendix_c_tables.tex:19` |
| E011 | `\mathrm{CVR},\mathrm{CVR}_{5\%}` | 按宏重复平均的不可行返回设计比例；下标指验证阈值 | `S_HetMOO_Operations_Research_Manuscript.tex:138` |
| E012 | `Margin` | 单次返回集中最大正真实机会裕量 | `ec_appendix_c_tables.tex:24` |
| E013 | `RMSE` | 独立 probe 上约束 log-variance 均方根误差 | `S_HetMOO_Operations_Research_Manuscript.tex:70` |
| E014 | `SD` | 宏重复之间的样本标准差 | `S_HetMOO_Operations_Research_Manuscript.tex:75` |
| E015 | `SE` | 均值标准误，有限距离指标使用有效样本数 | `S_HetMOO_Operations_Research_Manuscript.tex:80` |
| E016 | `p_{test}` | Wilcoxon 原始显著性尾量，文中 scalar p；不是物理 p(x) | `S_HetMOO_Operations_Research_Manuscript.tex:75` |
| E017 | `p_{Holm}` | Holm 逐步调整后的显著性尾量 | `S_HetMOO_Operations_Research_Manuscript.tex:75` |
| E018 | `\hat\mu_k^{OOS}(x)` | 独立 OOS 情景的目标样本均值 | `S_HetMOO_Operations_Research_Manuscript.tex:138` |
| E019 | `\hat p_{OOS,s}(x),\hat p_{OOS}(x)` | 独立 OOS 超限频率；讨论单个方案时省略宏重复 s | `S_HetMOO_Operations_Research_Manuscript.tex:138` |
| E020 | `p_{max}^{(s)}` | 运行 s 返回集内的最大 OOS 超限频率 | `ec_appendix_c_tables.tex:38` |
| E021 | `All Feas.` | 所有返回设计均通过指定 OOS 阈值的运行比例 | `ec_appendix_c_tables.tex:40` |
| E022 | `Mean Max` | 跨运行平均的 p_max^(s) | `ec_appendix_c_tables.tex:40` |
| E023 | `Worst Max` | 所有运行中最大的 p_max^(s) | `ec_appendix_c_tables.tex:40` |
| E024 | `Q_{0.99}(\sigma_3^2)/Q_{0.01}(\sigma_3^2)` | 均匀域抽样的约束方差尾分位数比 | `ec_appendix_c_specs.tex:17` |
| E025 | `\mathrm{CV}` | ED 服务时间标准差/均值比 | `S_HetMOO_Operations_Research_Manuscript.tex:143` |
| E026 | `N+1000\|\widehat{\mathcal P}\|` | 优化与一次最终返回集 OOS 验证的总评价成本 | `ec_appendix_c_tables.tex:53` |
| E027 | `100(1-\hat p_{OOS})` | 图中的每方案 OOS 经验可靠率 | `S_HetMOO_Operations_Research_Manuscript.tex:148` |
| E028 | `wall-clock` | 优化阶段实际耗时，不是额外物理评价次数 | `S_HetMOO_Operations_Research_Manuscript.tex:87` |
| E029 | `^\star (结果表)` | S-HetMOO 在配对 Holm 检验中显著更优的表注标记 | `main_sec1_to_4.tex:199` |
| E030 | `^\dagger (结果表)` | 比较器在配对 Holm 检验中显著更优的表注标记 | `tables/main_synthetic.tex:9` |

## O. 标准函数、分布、算子及排队记号

| 编号 | 符号/同族记法 | 明确含义 | 当前首次代表位置 |
|---|---|---|---|
| O001 | `\Phi` | 标准正态 CDF | `main_sec1_to_4.tex:90` |
| O002 | `\psi` | digamma 函数 | `main_sec1_to_4.tex:186` |
| O003 | `\psi_1` | trigamma 函数 | `main_sec1_to_4.tex:186` |
| O004 | `\Gamma` | Gamma 特殊函数 | `ec_appendix_b_proofs.tex:39` |
| O005 | `\mathrm{Quant}_p` | 给定有限样本的 p 分位数算子 | `ec_appendix_a_algorithms.tex:37` |
| O006 | `\mathrm{EHVI}` | 后验期望超体积改进算子 | `main_sec1_to_4.tex:262` |
| O007 | `\operatorname{LSE}` | log-sum-exp 稳定计算算子 | `ec_appendix_a_algorithms.tex:139` |
| O008 | `\operatorname{trunc}_{[a,b]}` | 投影/截断到闭区间 | `ec_appendix_a_algorithms.tex:85` |
| O009 | `\mathbb I` | 事件的 0/1 指示函数 | `ec_appendix_a_algorithms.tex:187` |
| O010 | `I` | 与矩阵相容的单位阵 | `main_sec1_to_4.tex:186` |
| O011 | `\mathrm{diag}` | 从对角元构造对角阵 | `main_sec1_to_4.tex:105` |
| O012 | `\mathrm{median}` | 有限样本中位数算子 | `ec_appendix_a_algorithms.tex:44` |
| O013 | `\mathrm{round}` | 整数舍入算子 | `ec_appendix_a_algorithms.tex:19` |
| O014 | `D_{KL}` | Bernoulli 参数之间的二元 Kullback–Leibler 散度 | `main_sec1_to_4.tex:334` |
| O015 | `\mathcal N` | 正态分布族 | `main_sec1_to_4.tex:108` |
| O016 | `\chi^2_\nu(\delta)` | 自由度 ν、非中心参数 δ 的 chi-square 分布；δ=0 为中心 | `main_sec1_to_4.tex:213` |
| O017 | `\mathrm{Gamma}(a,b)` | shape a、scale b 的 Gamma 分布 | `ec_appendix_b_proofs.tex:37` |
| O018 | `\mathrm{Poisson}(\lambda)` | 均值 λ 的 Poisson 分布 | `ec_appendix_b_proofs.tex:61` |
| O019 | `\mathrm{Bin}(n,p)` | 固定次数 n、事件概率 p 的二项分布 | `main_sec1_to_4.tex:332` |
| O020 | `F_{df_1,df_2}` | 两项自由度给定的 F 参考分布 | `ec_appendix_a_algorithms.tex:82` |
| O021 | `\mathrm{Exp}(1)` | 均值 1 的指数分布 | `main_sec1_to_4.tex:90` |
| O022 | `\Pr,\Prob` | 概率算子，宏是字体排版别名 | `main_sec1_to_4.tex:65` |
| O023 | `\E` | 期望算子 | `main_sec1_to_4.tex:61` |
| O024 | `\mathrm{Var}` | 方差算子 | `main_sec1_to_4.tex:61` |
| O025 | `\mathrm{Cov}` | 协方差算子 | `ec_appendix_b_proofs.tex:169` |
| O026 | `\lVert\cdot\rVert_1,\lVert\cdot\rVert_2,\lVert\cdot\rVert_\infty` | 标准向量范数 | `main_sec1_to_4.tex:247` |
| O027 | `\mathbb R` | 实数域；正文用 R 宏表示 | `main_sec1_to_4.tex:61` |
| O028 | `\mathbb Z` | 整数集合，有限 lattice 为其 d 次积子集 | `main_sec1_to_4.tex:61` |
| O029 | `\mathbb N` | 自然数数域；形式化范围在正文以文字描述 | `ec_appendix_b_proofs.tex:211` |
| O030 | `M_t/G/s_t` | 非平稳 Poisson 到达、一般服务时间、随时间变化服务器数的排队记号 | `S_HetMOO_Operations_Research_Manuscript.tex:143` |
