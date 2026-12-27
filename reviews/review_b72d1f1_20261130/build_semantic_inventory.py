"""Text-only, manually curated notation inventory; no experiment or proof execution."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / "s_hetmoo_2026/paper/review_revision_b72d1f1_20261130"
OUT = Path(__file__).with_name("SEMANTIC_SYMBOL_INVENTORY.md")

# Each row is one mathematical object family, not one glyph or occurrence.
# Subscripts that merely select a channel/site/replication belong to their family.
# The final column is a literal source locator, not a proof of semantic validity.
DATA = r"""
M|\mathcal X|有限整数设计域|\Xcal
M|d|设计坐标维数|$d
M|x_{L,j}|第 j 个坐标的整数下界|x_{L,j}
M|x_{U,j}|第 j 个坐标的整数上界|x_{U,j}
M|x,x_i,x^*|设计及访问/最优设计实例；索引不产生新的对象族|x\in
M|\xi|一次仿真的随机输入|\xi
M|Y_k(x,\xi),Y_{k,i,r}|响应通道 k 的单次随机观测|Y_k
M|\mu_k(x)|响应的真实期望|\mu_k
M|\sigma_k(x),\sigma_k^2(x)|真实固有标准差及其平方方差|\sigma_k
M|\eta_k(x)|真实 log-variance：log σ²|\eta_k
M|\varepsilon_k(x,\xi)|标准化、均值零方差一的响应创新|\varepsilon_k
M|\tau|建模约束响应的物理阈值|\tau
M|W(x,\xi)|变换前的原始物理约束量|W(x,\xi)
M|\tau_W|原始物理约束阈值|\tau_W
M|g|保持超限事件的严格递增变换|g(W
M|\alpha|允许的物理超限概率|\alpha
M|p(x)|真实物理超限概率|p(x)
M|\mathcal F^*|真实机会可行设计集|\Fcal^*
M|\mathcal P^*|真实机会可行 Pareto 设计集|\mathcal{P}^*
M|\widehat{\mathcal P}|算法返回的设计集|\widehat{\mathcal{P}}
M|q(x)|标准化约束创新的真实 (1−α) 分位数|q(x)
M|\hat q_{1-\alpha}|算法校准的共用尾分位数|\hat q_{1-\alpha}
M|z_{1-\alpha}|标准正态 (1−α) 分位数|z_{1-\alpha}
M|c(x)|真实机会约束裕量|c(x)
M|\hat c(x),\hat c_i|估计的机会裕量；i 代表在 x_i 处求值|\hat c(x)
M|\vartheta_{dom}|公开域结构类型 box/profile/graph|\vartheta_{\mathrm{dom}}
M|\phi_{j,l}|坐标 j 上阶数 l 的离散正交多项式|\phi_{j,1}
M|\varphi_v(x)|公开方差字典向量|\varphi_v(x)
M|d_v|方差字典列数|d_v
M|\varphi_\mu(x)|公开均值字典向量|\varphi_\mu(x)
M|d_\mu|均值字典列数|d_\mu
M|A_G|公开图邻接矩阵|A_G
M|k_g|保留的低频图特征向量数量|$k_g$
M|\mathcal D_t|截至阶段索引 t 的观测档案|\mathcal{D}_t
M|m|当前档案中不同访问设计数量；固定样本定理中为固定 anchor 数|$m$
M|n_i|设计 i 的累计复制数|n_i
M|\bar Y_{k,i},\bar Y_k|样本均值及按访问设计堆叠的向量|\bar{Y}_{k,i}
M|\mathrm{SSE}_{k,i}|设计内响应平方离差和|\mathrm{SSE}_{k,i}
M|H_k|通道 k 的均值趋势设计矩阵|H_k
M|d_k|保留的均值趋势系数总数，含截距与交互项|d_k
M|h_k(x)|新设计 x 的趋势向量|h_k(x)
M|\beta_k|随机趋势系数|\beta_k
M|\hat\beta_k|条件 UK 趋势系数估计|\hat\beta_k
M|\Lambda_{\mu,k}|趋势先验精度矩阵|\Lambda_{\mu,k}
M|\widehat{\mathcal J}_{\mu,k}|通道 k 被选中的均值特征支撑|\widehat{\mathcal{J}}_{\mu,k}
M|\mathcal Z_k|通道 k 的均值核投影子空间|\mathcal{Z}_k
M|\tilde x_k(x)|设计在通道 k 均值子空间的投影|\tilde x_k(x)
M|d_{sub}|均值核子空间大小上限|d_{\mathrm{sub}}
M|\mathcal A_{mean}|所有通道均值选中组的并集|\mathcal{A}_{\mathrm{mean}}
M|\mathcal A_{search}|均值与方差组的搜索子空间并集|\mathcal{A}_{\mathrm{search}}
M|K_{f,k}|均值残差 GP 的 ARD 核协方差矩阵|K_{f,k}
M|k_{f,k}(x),k_{f,k}(x,x)|新设计到档案的核协方差向量及自身协方差|k_{f,k}(x)
M|\varsigma_k^2|残差 GP 信号方差|\varsigma_k^2
M|\boldsymbol\ell_k,\ell_{k,j}|通道 k 的 ARD 长度尺度向量及分量|\boldsymbol{\ell}_k
M|f_k|访问设计上的均值残差 GP 向量|f_k
M|e_k|观测样本均值的噪声向量|e_k
M|D_k|样本均值工作噪声对角矩阵|D_k
M|d_{k,i}|D_k 的第 i 个对角元|d_{k,i}
M|d_{min}|样本均值噪声方差下限|d_{\min}
M|\epsilon_{reg}|核数值正则项|\epsilon_{\mathrm{reg}}
M|K_k|残差核协方差加工作噪声 K_f+D|K_k=
M|M_k|条件趋势后验精度矩阵|M_k=
M|Q_k|积分趋势后观测向量的完整边际精度|Q_k
M|u_k(x)|用于传播趋势估计不确定性的残差趋势向量|u_k(x)
M|\hat\mu_k(x)|预测的响应期望|\hat\mu_k(x)
M|\hat v_{\mu,k}(x)|响应期望的工作后验方差|\hat v_{\mu,k}(x)
M|\hat\eta_k(x)|预测的 log-variance|\hat\eta_k(x)
M|\hat\sigma_k^2(x),\hat\sigma_{k,surr}^2|由预测 log-variance 给出的固有方差；surr 明确空间来源|\hat\sigma_k^2
M|\hat v_{\eta,k}(x)|log-variance 的工作后验不确定性|\hat v_{\eta,k}(x)
M|\zeta_a^{GH}|第 a 个 physicists' Hermite 求积节点|\zeta_a^{\mathrm{GH}}
M|\omega_a^{GH}|除以 √π 后的 Hermite 求积权重|\omega_a^{\mathrm{GH}}
M|\eta_a(x)|在 log-variance 工作分布上的求积节点值|\eta_a(x)
M|\sigma_a(x)|求积节点对应的固有标准差|\sigma_a(x)
M|\widehat P_{feas}(x),P_i|模型工作可行概率；P_i 为设计 i 的简写|\widehat{P}_{\mathrm{feas}}
M|\widehat P_{hyb}(x)|终端混合预测的工作可行概率|\widehat{P}_{\mathrm{hyb}}
M|N|优化仿真评价总预算|$N$
M|N_1|初始化预算|N_1
M|N_2|自适应搜索预算|N_2
M|N_3|终端确认预算上限|N_3
M|\pi_1|初始化预算比例|\pi_1
M|\pi_3|终端确认预算比例|\pi_3
M|N_{1,max}|初始化预算上限|N_{1,\max}
M|\mathcal R|至少两次复制的设计索引集|\mathcal{R}
M|\mathcal S|只有一次观测的设计索引集|\mathcal{S}
M|m_0|初始化访问的不同设计数量|m_0
M|m_{pe}|纯误差复制核心设计数量|m_{\mathrm{pe}}
M|m_{sc}|单复制空间探索设计数量|m_{\mathrm{sc}}
M|r_0|初始核心设计的固定复制数|r_0
M|\mathcal L_0|初始化整数 LHD 候选池|\mathcal{L}_0
M|L_{lev,t}(x)|第 t 次选择的 ridge 杠杆得分|L_{\mathrm{lev},t}
M|H_{v,t}|已选初始化设计的方差字典行矩阵|H_{v,t}
M|\lambda_0|初始化杠杆矩阵的 ridge 正则强度|\lambda_0
M|\mathcal C_k|被判为零变化 ties 的 anchor 集|\mathcal{C}_k
M|S_{k,i}^2|设计内无偏样本方差 SSE/(n−1)|S_{k,i}^2
M|\nu_i|设计 i 的纯误差自由度 n_i−1|\nu_i
M|\hat\sigma_{pool,k}^2|自由度加权 pooled 固有方差估计|\hat\sigma_{\mathrm{pool},k}^2
M|s_{0,k}^2|非 tie 方差下分位数的 moderation 先验尺度|s_{0,k}^2
M|\alpha_{prior}|先验尺度所用下分位数水平|\alpha_{\mathrm{prior}}
M|s_{geom,k}^2|纯误差中性目标的几何方差尺度|s_{\mathrm{geom},k}^2
M|s_{geom,k,fus}^2|残差融合目标的几何方差尺度，具有单独 anchor 条件|s_{\mathrm{geom},k,\mathrm{fus}}^2
M|\nu_0|纯误差 moderation 的先验自由度|\nu_0
M|\tilde\nu_i|加入先验自由度后的有效自由度|\tilde\nu_i
M|y_{v,k,i}|方差回归的偏差修正 log-variance 目标|y_{v,k,i}
M|\tilde\omega_{k,i}|cap 前的纯误差精度权重|\tilde\omega_{k,i}
M|\omega_{k,i}|cap 后的方差回归权重|\omega_{k,i}
M|w_{tie}|零变化 anchor 的形状权重衰减|w_{\mathrm{tie}}
M|c_{cap}|anchor 精度相对中位数的上限倍数|c_{\mathrm{cap}}
M|\mathcal M_{\mu,k}|同步后的通道均值 UK 模型|\mathcal{M}_{\mu,k}
M|I_{ref}|是否重新选择支撑和核参数的指示量|I_{\mathrm{ref}}
M|y_{v,k,j}^{\mathcal S}|仅用单复制数据形成的辅助方差目标|y_{v,k,j}^{\mathcal{S}}
M|\tilde s_{med,k}^2|由 LOO 残差中位数得到的尺度|\tilde{s}_{\mathrm{med},k}^2
M|\tilde e_{k,j}^2|单复制辅助方向的 moderated 平方残差|\tilde{e}_{k,j}^2
M|\widehat{\mathcal J}_{v,k}^{\mathcal S}|仅在单复制集上选出的方差支撑|\widehat{\mathcal{J}}_{v,k}^{\mathcal{S}}
M|\hat\theta_k^{\mathcal S}|仅在单复制集上拟合的方差方向系数|\hat\theta_k^{\mathcal{S}}
M|\hat d_{v,k,i}|辅助方差方向在 anchor i 的预测值|\hat d_{v,k,i}
M|\hat s_{proj,k}|辅助方向与独立纯误差目标的加权投影斜率|\hat s_{\mathrm{proj},k}
M|p_{1-sided}|单侧方向检验的尾量|p_{1\text{-sided}}
M|p_{split}|允许融合的单侧尾量阈值|p_{\mathrm{split}}
M|s_{min}|允许融合的最低方向斜率|s_{\min}
M|c_{eBIC}^{\mathcal S}|辅助方向筛选的 eBIC 系数|c_{\mathrm{eBIC}}^{\mathcal{S}}
M|M_{cal,k}|anchor LOO 平方残差的归一化中位数比率|M_{\mathrm{cal},k}
M|\kappa_{cal,k}|anchor 残差一致性给出的信任权重|\kappa_{\mathrm{cal},k}
M|v_{epi,k,j}|单复制 LOO 观测方差扣除旧固有方差后的 epistemic 分量|v_{\mathrm{epi},k,j}
M|\hat\sigma_{k,prev}^2|融合更新前一次拟合的固有方差|\hat\sigma_{k,\mathrm{prev}}^2
M|s_{max,k,j}^2|pooled 与旧局部方差的最大尺度包络|s_{\max,k,j}^2
M|\kappa_{epi}|允许融合的 epistemic 比例阈值|\kappa_{\mathrm{epi}}
M|\mathcal S_k^\star|通过 epistemic 过滤的单复制设计集|\mathcal S_k^\star
M|\pi_{rel,k,j}|残差融合的相对精度折扣|\pi_{\mathrm{rel},k,j}
M|c_{\chi^2_{1,eb}}|融合 log-chi-square 参考分布的偏差修正|c_{\chi^2_{1,\mathrm{eb}}}
M|\widehat{\mathcal J}_{v,k}|最终选择的方差字典支撑|\widehat{\mathcal{J}}_{v,k}
M|\hat\theta_k|Bayesian ridge 方差趋势系数点估计|\hat\theta_k
M|\Sigma_{\theta,k}|方差趋势系数的工作后验协方差|\Sigma_{\theta,k}
M|\Lambda_{v,k}|方差趋势先验精度|\Lambda_{v,k}
M|n_{eff}|Kish 有效样本量|n_{\mathrm{eff}}
M|c_{eBIC}|最终方差支撑筛选的 eBIC 系数|c_{\mathrm{eBIC}}
M|s_{v,max}|方差特征数量上限|s_{v,\max}
M|\mathrm{RSS}_1|选中方差模型的加权残差平方和|\mathrm{RSS}_1
M|\mathrm{RSS}_0|pooled 方差模型的加权残差平方和|\mathrm{RSS}_0
M|\mathrm{df}_1|F 工作分数的非恒定特征数量|\mathrm{df}_1
M|\mathrm{df}_2|拟合目标数扣除系数数的残差自由度|\mathrm{df}_2
M|F_k|F 参考收缩统计量|F_k
M|p_{raw}|F 参考分布的原始上尾量|p_{\mathrm{raw}}
M|p_{adj}|维数调整后的工作收缩分数|p_{\mathrm{adj}}
M|d_{eff}|F 收缩的维数调整因子|d_{\mathrm{eff}}
M|p_{thresh}|允许非 pooled 收缩的工作分数阈值|p_{\mathrm{thresh}}
M|\rho_k|heteroscedastic 与 pooled log-variance 的混合权重|\rho_k
M|h_{v,k}(x)|带截距的选中方差特征向量|h_{v,k}(x)
M|\hat\eta_{het,k}(x)|收缩之前的异方差回归预测|\hat\eta_{\mathrm{het},k}(x)
M|\tilde\eta_k(x)|pooled 混合后、聚合校准前的 log-variance|\tilde\eta_k(x)
M|\delta_{post,k}|使聚合纯误差守恒的 log-scale 平移|\delta_{\mathrm{post},k}
M|\hat\sigma_{final}^2|恒等式中最终校准方差的显式别名|\hat\sigma_{\mathrm{final}}^2
M|W_k|初始均值 ridge 的截断逆样本均值噪声权重矩阵|$W_k$
M|\beta_{0,k}|ARD 拟合之前的初始 ridge 趋势系数|\beta_{0,k}
M|\boldsymbol r_k|初始趋势残差向量|\boldsymbol r_k
M|\vartheta_{ARD,k}|ARD 核的对数信号方差与对数长度尺度参数|\vartheta_{\mathrm{ARD},k}
M|\mathcal L_k|实际 ARD 残差负 log-likelihood 加长度尺度惩罚|\mathcal L_k
M|s_{\mu,max}|均值特征数量上限|s_{\mu,\max}
M|\ell_{rng}|允许的 ARD 长度尺度区间|\ell_{\mathrm{rng}}
M|T_{ref}|支撑/核参数重新筛选的周期|T_{\mathrm{ref}}
M|R_{TR}|trust-region 数量|R_{\mathrm{TR}}
M|\Delta_{TR,j_{TR}}|第 j_TR 个 trust-region 的离散半径|\Delta_{\mathrm{TR},j_{\mathrm{TR}}}
M|\mathcal P_t|模型判为可行的预测非支配目标集|\mathcal{P}_t
M|\alpha_{cEHVI}(x)|新点采样的约束 EHVI 得分|\alpha_{\mathrm{cEHVI}}
M|\alpha_{rep}(x_i)|重复评价的预算竞争得分|\alpha_{\mathrm{rep}}
M|\mathcal C_{rep}|Stage-2 允许复制的设计索引集|\mathcal{C}_{\mathrm{rep}}
M|S_{front,i}|设计 i 的预测前沿利益量|S_{\mathrm{front},i}
M|\Delta\mathrm{HV}_i|加入/删除设计 i 的预测 HV 变化|\Delta\mathrm{HV}_i
M|\Delta v_{\mu,i}|复制一次的约束均值方差精确条件减少量|\Delta v_{\mu,i}
M|u_{\mu,i}|复制的约束均值方差相对减少量|u_{\mu,i}
M|u_{\eta,i}|复制的纯误差 log-variance 信息减少代理|u_{\eta,i}
M|\mathcal H_{bin,i}|归一化二元可行性熵|\mathcal{H}_{\mathrm{bin},i}
M|\omega_{var}|复制分数的方差信息分量权重|\omega_{\mathrm{var}}
M|I_i|复制的合成信息利益量|I_i
M|d_{pool}|已确认近同方差时的复制得分阻尼|d_{\mathrm{pool}}
M|e_{-i,k}|固定模型下的 leave-one-design-out 残差|e_{-i,k}
M|v_{-i,k}^{LOO}|固定模型下的 leave-one-design-out 观测预测方差|v_{-i,k}^{\mathrm{LOO}}
M|V_k|访问设计上的潜在均值后验协方差|V_k
M|\delta_{k,i}|增加一次复制所引起的样本均值噪声对角变化|\delta_{k,i}
M|v_{spatial,i}|固定空间 log-variance 工作不确定性输入|v_{\mathrm{spatial},i}
M|v_{pe,i}|固定次数 Gaussian 纯误差 log-variance 采样方差|v_{\mathrm{pe},i}
M|v_{comb,i}|空间与局部纯误差的工作精度组合|v_{\mathrm{comb},i}
M|K_{fin}|Stage-3 活跃 finalist 数量上限|K_{\mathrm{fin}}
M|\varepsilon_{tie}|预测目标距离去重容差|\varepsilon_{\mathrm{tie}}
M|w_{hyb,i}|终端约束经验量的混合权重|w_{\mathrm{hyb},i}
M|\tilde s_{3,i}^2|终端约束的 moderated 局部样本方差|\tilde s_{3,i}^2
M|\nu_{mod}|终端 moderation 的先验复制数 4|\nu_{\mathrm{mod}}
M|\mu_{3,i}^{hyb}|单侧风险 safeguard 后的约束均值|\mu_{3,i}^{\mathrm{hyb}}
M|\sigma_{3,i}^{2,hyb}|单侧风险 safeguard 后的固有约束方差|\sigma_{3,i}^{2,\mathrm{hyb}}
M|v_{\mu,3,i}^{hyb}|终端约束均值的工作不确定性|v_{\mu,3,i}^{\mathrm{hyb}}
M|v_{\eta,3,i}^{hyb}|终端约束 log-variance 的工作不确定性|v_{\eta,3,i}^{\mathrm{hyb}}
M|\pi_{pe,i}|终端局部纯误差的精度贡献；单复制为零|\pi_{\mathrm{pe},i}
M|\mathcal A_{t_3}|当前活跃 finalist 设计集|\mathcal{A}_{t_3}
M|\mathcal V_{excl}|终端确认中已排除的设计集|\mathcal{V}_{\mathrm{excl}}
M|t_{mid}|Stage-3 中点重新筛选时刻|t_{\mathrm{mid}}
M|I_{mid}|当前是否处于中点的指示量|I_{\mathrm{mid}}
M|U_{s3}|是否有尚未进入模型拟合的终端观测|U_{\mathrm{s3}}
M|E_i|设计 i 物理超限事件累计次数|E_i=
M|p_{bin}(E;n,\alpha)|在基准风险 α 下的二项上尾量|p_{\mathrm{bin}}
M|p_{screen}|经验超限筛查的尾量阈值|p_{\mathrm{screen}}
M|\mathcal E_i|设计 i 是否通过实际经验超限筛查|\mathcal E_i
M|\gamma_{term}|终端可行概率准入阈值|\gamma_{\mathrm{term}}
M|\Delta_{unrep}|对单复制终端候选增加的准入阈值|\Delta_{\mathrm{unrep}}
M|\mathcal A_{exc}|通过经验超限筛查的候选索引集|\mathcal{A}_{\mathrm{exc}}
M|L_{feas,i}|终端混合可行概率的对数|L_{\mathrm{feas},i}
M|w_{obj,i}|终端目标经验均值的混合权重|w_{\mathrm{obj},i}
M|\widetilde\mu_{k,i}|终端排序与非支配提取使用的目标混合均值|\widetilde\mu_{k,i}
M|s_{c,i}|用于确认优先级的 delta-method 机会裕量标准误|s_{c,i}
M|\phi_{rep}(n_i)|终端确认对低复制设计的优先倍数|\phi_{\mathrm{rep}}
M|d_{cert,i}|已较充分确认的设计的优先级阻尼|d_{\mathrm{cert},i}
M|\alpha_{conf}(x_i)|终端确认选择优先级|\alpha_{\mathrm{conf}}
M|\Upsilon_{day}|ED 仿真每日 lognormal 到达激增乘子|\Upsilon_{\mathrm{day}}
M|W_{90}(x,\xi)|ED 单日等待延迟的 90 分位数|W_{90}
M|G_{grid,\iota}(x,\xi)|微电网第 ι 小时馈线购电/导入功率|G_{\mathrm{grid},\iota}
M|n_0|外部比较器的初始设计数|n_0=
M|r_{infill}|SK 比较器新点的固定复制数|r_{\mathrm{infill}}
M|\zeta_x|VEPM 比较器的局部方差偏离项|\zeta_x
L|i|主要为访问设计索引；矩阵元素中继承同一设计顺序|n_i
L|j|坐标/字典或单复制设计索引，由该式所属集合局部绑定|j=1
L|l|多项式阶数或中位数求和设计索引，作用域在所在式内|l\in
L|k|响应通道索引 k∈{1,2,3}，目标子式使用 {1,2}|k\in
L|r|单次复制索引；纯误差定理中明确绑定为固定复制数|r=1
L|t (迭代)|初始化/搜索迭代索引|t=1
L|t_3|终端确认迭代索引|t_3
L|t (cumulant)|cumulant 生成函数的局部变换参数|K_{\epsilon_v}(t)
L|a (GH)|Hermite 求积节点索引 1,…,7|a=1
L|a (Poisson)|非中心分布混合公式中的整数求和变量|a=1}^\infty
L|j_{TR}|trust-region 索引|j_{\mathrm{TR}}
L|\iota|物理运行小时索引 1,…,24|\iota
L|s|宏重复索引，p_max^(s) 等的运行编号|macroreplication $s$
L|x_A,x_B|示例中的两个具体设计|x_A
L|x_6|示例中的第六个控制坐标|x_6
L|F_{\varepsilon,x}|给定设计的标准化创新 CDF|F_{\varepsilon,x}
L|z (quantile)|广义分位数集合中的实数变量|\inf
L|u (CDF)|经验 CDF 一致界中的实数阈值|\sup_u
L|y (trigamma)|复制数 r 经线性变换得到的正参数；同名 Taylor 局部参数局部绑定|y=(r-1)/2
L|v (integral)|trigamma 积分表示的正实数积分变量|\gamma_0(v)
L|C_k|UK 证明中积分趋势后的总观测协方差|C_k=
L|c_k(x)|UK 证明中新设计到观测向量的完整交叉协方差|c_k(x)
L|\nu|纯误差定理中固定复制数 r−1|\nu=r-1
L|S^2|纯误差定理中单一固定设计的样本方差|S^2=
L|c_r|固定复制数下 log-variance 的 digamma 偏差修正|c_r=
L|\epsilon_v|纯误差目标的中心化 log-variance 误差；回归中按 anchor 堆叠|\epsilon_v
L|\kappa_{sub,\nu}^2|sub-exponential 二次增长界参数|\kappa_{\mathrm{sub},\nu}^2
L|\beta_{sub,\nu}|sub-exponential 变换范围参数|\beta_{\mathrm{sub},\nu}
L|G|标准 Gamma 混合随机变量|G\sim
L|K_{\epsilon_v}|log-Gamma 误差的 cumulant 生成函数|K_{\epsilon_v}
L|N_{pe}|固定 anchor 总复制预算 m_pe r|N_{\mathrm{pe}}
L|\phi(r)|每单位固定预算的 log-variance 效率因子|\phi(r)
L|B_{pe}|覆盖约束命题中的固定纯误差预算上限|B_{\mathrm{pe}}
L|m_r,m_2,m_3|每个固定复制数 r 所允许的 anchor 数|m_r=
L|m_{min}|覆盖约束所需的最少 anchor 数|m_{\min}
L|r_0^\star|该覆盖约束命题中的最优固定复制数|r_0^\star
L|\gamma_0(v)|trigamma 积分表示的辅助函数|\gamma_0(v)
L|s_0|整数预算除以 3 的余数，取 0、1、2|s_0\in
L|e|独立预测器与单次观测的误差|e=Y
L|\delta_{nc}|标准化均值失配的非中心参数|\delta_{\mathrm{nc}}
L|c_{res}|单自由度 log-chi-square 偏差修正|c_{\mathrm{res}}
L|B_{nc}|非中心平方残差 log 目标的偏差函数|B_{\mathrm{nc}}
L|J|非中心 chi-square 的 Poisson 混合随机指标|J\sim
L|m'|digamma 有限求和中的整数索引|m'=0
L|v_i|Hölder 比较中校准前的正方差值|v_i>0
L|T|Hölder 证明中的聚合 SSE 总量|v_i=T
L|\bar v_{pool}|Hölder 证明中自由度加权平均方差|\bar v_{\mathrm{pool}}
L|\rho|固定通道下用于守恒/收缩命题的泛化混合权重|\rho\in
L|\sigma_0^2|独立方向检验命题中的同方差 Gaussian 真实方差|\sigma_0^2
L|\mathcal D_{\mathcal S}|仅含单复制设计的数据集|\mathcal{D}_{\mathcal{S}}
L|\bar d_\omega|方向检验中加权中心化所用的方向均值|\bar d_\omega
L|\theta|辅助固定样本 log-variance 真实稀疏系数|\eta(x)=
L|\hat\theta^{Lasso}|辅助固定样本 Lasso 系数估计|\hat\theta^{\mathrm{Lasso}}
L|\mathcal J_v^*|辅助真系数非零支撑|\mathcal{J}_v^*
L|s_v^*|辅助真系数非零数量|s_v^*
L|\varphi_v^+|辅助 Lasso 的增广公开字典，明确包含截距|\varphi_v^+(x)
L|d_v^+|增广字典维数 d_v+1|d_v^+
L|B_\psi|辅助增广字典的逐坐标绝对值上界|B_\psi
L|\kappa_{RE}|规定稀疏锥上的 restricted-eigenvalue 常数|\kappa_{\mathrm{RE}}
L|\lambda_{Lasso}|Bernstein 界给出的辅助 Lasso 惩罚|\lambda_{\mathrm{Lasso}}
L|H_v^+|固定 anchor 增广字典矩阵，含截距，共 d_v+1 列|H_v^+\theta
L|y_v|固定 anchor 的未经 moderation 的 log-variance 目标向量|y_v=H_v
L|\Delta|Lasso 系数误差向量|\Delta=\hat\theta
L|\vartheta|Lasso 优化中局部系数变量；不同于加下标的 ARD/域参数|\vartheta\in
L|\delta|固定样本集中界的失败概率|\delta\in
L|t_\delta|列联合界的对数因子 log(2d_v/δ)|t_\delta
L|B_{f,k}|UK 秩一证明中的潜在均值先验协方差|B_{f,k}=
L|\mathbf e_i|秩一扰动所用的第 i 个标准坐标向量|\mathbf e_i
L|F (DKW)|固定创新分布的 CDF|CDF $F$
L|f (DKW)|该 CDF 的密度|density $f(u)
L|q (DKW)|固定创新分布的真实分位数，q(x) 的固定设计简写|q=F^{-1}
L|q_0|DKW 混合中的参考分位数|reference quantile $q_0$
L|\tilde q|DKW 中参考值与经验分位数的凸混合|\tilde q=
L|\varrho_q|DKW 的正密度邻域半径|\varrho_q
L|f_{min}|DKW 邻域内的密度下界|f_{\min}
L|a_\delta|DKW 经验 CDF 误差半径|a_\delta
L|\tilde\varepsilon_i|DKW 中被扰动的创新样本|\tilde\varepsilon_i
L|\Delta_{\tilde\varepsilon}|逐样本扰动上界|\Delta_{\tilde\varepsilon}
L|E_{\tilde\varepsilon}|扰动上界成立的事件|E_{\tilde\varepsilon}
L|q_{\tilde\varepsilon}|扰动样本的经验广义逆分位数|q_{\tilde\varepsilon}
L|w|DKW/线性混合命题中固定于 [0,1] 的混合系数|w\in
L|\widehat F_n|DKW 中经验 CDF|\widehat F_n
L|u_+|DKW 的右侧分位数界位置|u_+
L|u_{-,h}|严格 CDF 左界使用的下侧位置|u_{-,h}
L|h (DKW)|下侧位置严格化并趋于零的正偏移|h>0
L|A (error)|线性混合命题中空间均值预测误差|A=\hat\mu
L|B (error)|线性混合命题中本地样本均值误差|B=\bar
L|n (reference)|固定样本集中/二项命题中的样本数，n_i 的固定设计简写|count $n$
L|E (reference)|固定次数二项命题的随机超限数，E_i 的固定设计简写|E\sim
L|E^\star(n)|单独二项筛查允许的最大超限次数|E^\star(n)
L|p_1|二项误纳上界中的不可行风险下界|p_1
L|G_{bin}(E;n)|证明中单独二项筛查的通过指标，与实际完整 E_i 区分|G_{\mathrm{bin}}
L|c_1|标准化残差正仿射不变性的正尺度|c_1>0
L|c_0|标准化残差正仿射不变性的位移|c_0
L|\mathcal U_{vis}|HV 分解定理中的已访问设计集|\mathcal{U}_{\mathrm{vis}}
L|L_1,L_2|HV 误差几何界使用的目标矩形下界|L_1
L|\epsilon_c|已访问集合上的统一机会裕量误差界|\epsilon_c
L|\epsilon_k|已访问集合上的目标均值误差界|\epsilon_k
L|a_{buf}|HV 定理中用于准入的安全裕量缓冲|a_{\mathrm{buf}}
L|\mathcal I|满足更严格真实裕量条件的安全内部|\mathcal{I}=
L|\mathcal I_{vis}|被访问的安全内部|\mathcal{I}_{\mathrm{vis}}
L|\mathcal C_{adm}|HV 定理假定的已准入设计集|\mathcal{C}_{\mathrm{adm}}
L|\delta_{sel}|已准入集到返回集的预测 HV 选择损失|\delta_{\mathrm{sel}}
L|A\subseteq\mathcal U_{vis}|HV 几何证明中的任意有限设计子集，与误差变量 A 作用域分离|finite $A
L|\mathcal D(A),\widehat{\mathcal D}(A)|真实与预测目标形成的支配区域|\mathcal{D}(A)
L|L_{HV}|目标统一误差引起的 HV 面积误差上界|L_{\mathrm{HV}}
E|R=(R_1,R_2)|固定 HV 参考点，EC 与理论已统一|R_1,R_2
E|\HV|固定参考点下的可行目标支配面积|\HV
E|\widehat{\HV}|相同参考点下用预测目标计算的 HV|\widehat{\HV}
E|\mathrm{HV}_{ref}|参考前沿对应的 HV 归一化常数|\mathrm{HV}_{\mathrm{ref}}
E|\mathcal Y_{ret}|真实可行返回设计的目标向量集|\mathcal{Y}_{\mathrm{ret}}
E|\mathcal Y_{ref}|有限参考目标前沿点集|\mathcal{Y}_{\mathrm{ref}}
E|\lambda_2|二维 Lebesgue 面积|\lambda_2
E|y,z|GD/IGD 中分别取自返回/参考前沿的目标向量|y\in\mathcal{Y}_{\mathrm{ret}}
E|\mathrm{GD}|返回可行点到参考集的平均最近 Euclidean 距离|\mathrm{GD}
E|\mathrm{IGD}|参考集到返回可行集的平均最近 Euclidean 距离|\mathrm{IGD}
E|\mathrm{CVR},\mathrm{CVR}_{5\%}|按宏重复平均的不可行返回设计比例；下标指验证阈值|\mathrm{CVR}
E|Margin|单次返回集中最大正真实机会裕量|``Margin''
E|RMSE|独立 probe 上约束 log-variance 均方根误差|RMSE
E|SD|宏重复之间的样本标准差|standard deviations (SD)
E|SE|均值标准误，有限距离指标使用有效样本数|standard error (SE)
E|p_{test}|Wilcoxon 原始显著性尾量，文中 scalar p；不是物理 p(x)|adjusted $p
E|p_{Holm}|Holm 逐步调整后的显著性尾量|adjusted $p
E|\hat\mu_k^{OOS}(x)|独立 OOS 情景的目标样本均值|\hat\mu_k^{\mathrm{OOS}}
E|\hat p_{OOS,s}(x),\hat p_{OOS}(x)|独立 OOS 超限频率；讨论单个方案时省略宏重复 s|\hat p_{\mathrm{OOS}}
E|p_{max}^{(s)}|运行 s 返回集内的最大 OOS 超限频率|p_{\max}^{(s)}
E|All Feas.|所有返回设计均通过指定 OOS 阈值的运行比例|``All Feas.''
E|Mean Max|跨运行平均的 p_max^(s)|``Mean Max''
E|Worst Max|所有运行中最大的 p_max^(s)|``Worst Max''
E|Q_{0.99}(\sigma_3^2)/Q_{0.01}(\sigma_3^2)|均匀域抽样的约束方差尾分位数比|Q_{0.99}
E|\mathrm{CV}|ED 服务时间标准差/均值比|\mathrm{CV}
E|N+1000|\widehat{\mathcal P}||优化与一次最终返回集 OOS 验证的总评价成本|N+1{,}000
E|100(1-\hat p_{OOS})|图中的每方案 OOS 经验可靠率|100(1-\hat p
E|wall-clock|优化阶段实际耗时，不是额外物理评价次数|wall-clock
E|^\star (结果表)|S-HetMOO 在配对 Holm 检验中显著更优的表注标记|^\star
E|^\dagger (结果表)|比较器在配对 Holm 检验中显著更优的表注标记|^\dagger
O|\Phi|标准正态 CDF|\Phi
O|\psi|digamma 函数|digamma function
O|\psi_1|trigamma 函数|trigamma function
O|\Gamma|Gamma 特殊函数|\log\Gamma
O|\mathrm{Quant}_p|给定有限样本的 p 分位数算子|\mathrm{Quant}
O|\mathrm{EHVI}|后验期望超体积改进算子|\mathrm{EHVI}
O|\operatorname{LSE}|log-sum-exp 稳定计算算子|log-sum-exp
O|\operatorname{trunc}_{[a,b]}|投影/截断到闭区间|\operatorname{trunc}
O|\mathbb I|事件的 0/1 指示函数|\mathbb I
O|I|与矩阵相容的单位阵|$I$
O|\mathrm{diag}|从对角元构造对角阵|\mathrm{diag}
O|\mathrm{median}|有限样本中位数算子|\mathrm{median}
O|\mathrm{round}|整数舍入算子|\mathrm{round}
O|D_{KL}|Bernoulli 参数之间的二元 Kullback–Leibler 散度|D_{\mathrm{KL}}
O|\mathcal N|正态分布族|\mathcal{N}
O|\chi^2_\nu(\delta)|自由度 ν、非中心参数 δ 的 chi-square 分布；δ=0 为中心|\chi^2_1
O|\mathrm{Gamma}(a,b)|shape a、scale b 的 Gamma 分布|\mathrm{Gamma}
O|\mathrm{Poisson}(\lambda)|均值 λ 的 Poisson 分布|\mathrm{Poisson}
O|\mathrm{Bin}(n,p)|固定次数 n、事件概率 p 的二项分布|\mathrm{Bin}
O|F_{df_1,df_2}|两项自由度给定的 F 参考分布|F_{\mathrm{df}_1,\mathrm{df}_2}
O|\mathrm{Exp}(1)|均值 1 的指数分布|\mathrm{Exp}(1)
O|\Pr,\Prob|概率算子，宏是字体排版别名|\Prob
O|\E|期望算子|\E[
O|\mathrm{Var}|方差算子|\mathrm{Var}
O|\mathrm{Cov}|协方差算子|\mathrm{Cov}
O|\lVert\cdot\rVert_1,\lVert\cdot\rVert_2,\lVert\cdot\rVert_\infty|标准向量范数|\|_\infty
O|\mathbb R|实数域；正文用 R 宏表示|\R
O|\mathbb Z|整数集合，有限 lattice 为其 d 次积子集|\mathbb{Z}
O|\mathbb N|自然数数域；形式化范围在正文以文字描述|natural numbers
O|M_t/G/s_t|非平稳 Poisson 到达、一般服务时间、随时间变化服务器数的排队记号|M_t/G/s_t
"""

def rows():
    parsed=[]
    for line in DATA.strip().splitlines():
        # One cost symbol contains bars; split roles from the right.
        cat, tail=line.split('|',1)
        symbol,meaning,needle=tail.rsplit('|',2)
        parsed.append((cat,symbol,meaning,needle))
    return parsed

FILES=[
    "main_sec1_to_4.tex", "S_HetMOO_Operations_Research_Manuscript.tex",
    "ec_appendix_a_algorithms.tex", "ec_appendix_b_proofs.tex",
    "ec_appendix_c_specs.tex", "ec_appendix_c_tables.tex",
    "tables/main_synthetic.tex",
]

def source_location(needle):
    for fname in FILES:
        s=(PAPER/fname).read_text(encoding='utf-8')
        if fname.startswith('S_HetMOO_Operations'):
            start=s.index(r'\input{main_sec1_to_4}')
        else:
            start=0
        pos=s.find(needle,start)
        if pos>=0:
            return fname,s.count('\n',0,pos)+1
    # Whitespace/font spelling variants are recorded as requiring a locator,
    # not silently accepted as a first-definition check.
    return '',0

def main():
    rr=rows()
    cats={'M':'模型、算法与具体仿真器对象','L':'局部定理、证明与绑定变量','E':'性能指标、验证与统计汇报对象','O':'标准函数、分布、算子及排队记号'}
    lines=['# 语义符号对象清单：主文与电子补充材料','',
      '对象：`b72d1f1` 导出的审阅修订副本。清单由逐节人工归类形成；脚本只负责定位和计数，不负责证明对象有意义或彼此不同。', '',
      '## 计数规则','',
      '一个条目表示一个有明确数学/物理角色的对象族。通道、设计、时刻和复制索引的实例不重复计数；同一统计量的向量堆叠、固定通道省略及更新态加撇号作为同族。不同定义、不同数据来源或不同统计角色分开列出。标准算子单独计数，数值常量、计量单位、纯排版宏不计作论文自创符号。局部积分变量及求和指标按明确绑定的作用域登记，不能用全文禁用同一个字母代替作用域判断。','',
      '| 类别 | 语义对象条目数 |','|---|---:|']
    for c,label in cats.items():lines.append(f'| {label} | {sum(r[0]==c for r in rr)} |')
    lines.append(f'| 合计 | {len(rr)} |')
    lines += ['',
      '“位置”给出当前源码首次可定位的代表性记号，不等同于该行必为完整定义；完整角色在同行释义，主文/EC 的继承关系由专项人工阅读确定。这是命名对象和局部绑定角色的审阅清单，不把 179 个词法切分当作 179 个已证明独立的物理量。', '',
      '## 下标、上标与作用域约定','',
      '- k∈{1,2,3} 为响应通道，k∈{1,2} 为目标通道；i 为访问设计；j、l 依所属集合表示设计、坐标或字典列，求和上下限给出其作用域。r 在观测 Y_{k,i,r} 中为复制索引，在固定复制定理中为固定复制数。',
      '- 1:2 表示两个目标分量；辅助系数的 1: 表示去掉第 0 个截距系数后的部分；协方差元素 (0,0) 是截距不确定性。这些索引是矩阵/向量约定，不是额外物理量。',
      '- 帽号表示由数据估计或选中的对象；横线表示观测均值；波浪号表示 moderated 或混合中间量；new/撇号是增加一次复制后的同一对象；上标 + 仅用于含截距的辅助增广字典。',
      '- mu 与 eta 分别区分响应期望和 log-variance；spatial、pe、comb 分别指空间、局部纯误差和工作精度组合；hyb 指终端混合；OOS 指独立样本评估；s 是宏重复索引。',
      '- ref、ret、adm、vis 分别表示参考、返回、准入、已访问集合；prior、pool、het、final、prev 区分先验、pooled、异方差、最终校准和上次拟合；mu/v 字典下标分别表示均值和方差学习。',
      '- tau 是单次物理响应阈值，alpha 是允许超限概率，gamma_term 是算法的终端证据阈值，p_screen 是经验二项筛查阈值；四者含义不同，保持分开是正确的。', '',
      '## 明确的复核结论','',
      '- 模型层的真实均值/固有方差、均值认知方差、log-variance 认知方差及终端混合预测已分别命名；下标 μ、η、spatial、pe、comb 的作用不同，不能互换。',
      '- 新 ARD 参数使用 vartheta_ARD,k，方差回归仍使用 theta_k；新初始残差使用粗体 r_k。这些定义正确且未引入同一符号的全局重载。',
      '- 原稿纯误差中性目标和残差融合使用两个不同 anchor 子集，却共用 s_geom,k。修订稿已分别定义 s_geom,k 与 s_geom,k,fus。',
      '- EC 的 z_HV 与主文 (R1,R2) 是同一 HV 参考点的两种写法，现已统一为 R=(R1,R2)；OOS p_s 与 p_OOS 已统一为 p_OOS,s，且写明何时省略运行索引。该问题影响读者对齐，不改变数值。',
      '- 随机误差 A/B 与 HV 证明的有限集合 A 属于不同局部证明；建议加集合下标以减少阅读回跳，但这不是数学结论错误。固定迭代 t 与 cumulant 参数 t、求和索引 a 与求积索引 a 亦有明确局部绑定，不是实现冲突。加撇号或 new 表示同一协方差对象增加一次复制后的状态，不另计一种物理量。',
      '- 辅助 Lasso 原先混用了零均值 d_v 维字典和包含截距的字典；现显式使用增广字典 φ_v^+、维数 d_v^+=d_v+1、矩阵 H_v^+，并说明该参考 Lasso 对截距也加惩罚。概率联合界和优化空间已同步，生产算法不变。',
      '- 距离小于容差不构成等价关系。EC A 已把 equivalence class 改为按选中代表逐次屏蔽邻域，准确对应去重实现。', '',
      '## 覆盖范围与边界','',
      '覆盖主文的模型、算法、全部 Lemma/Proposition/Theorem 及其 EC 证明；EC A 的完整更新、融合、收缩、复制、确认与参数表；实验正文与 EC C 的指标、统计记号、独立验证、运行成本，以及两项实际模拟器的显式公式。主文和 EC 所引入的具名变量均在清单中归类，新增公式和局部证明变量亦已纳入。图内标签由图表审阅另行视觉核对，其 HV/GD/IGD/CVR、均值、标准误及 OOS 量采用本清单中的对象；图中数值刻度、颜色和方法专名不计作新数学符号。没有扫描参考文献题名中的数学符号，也没有把源代码内部变量纳入稿件符号总数。','',
      '这是可审阅的有限清单；它不声称自动证明所有自然语言表达式一一映射。真正需要统一的同义记号上列，其余已定义对象的同族变体与局部绑定均有可解释的数学角色。']
    missing=[]
    for c,label in cats.items():
        lines += ['',f'## {c}. {label}','', '| 编号 | 符号/同族记法 | 明确含义 | 当前首次代表位置 |','|---|---|---|---|']
        for n,r in enumerate([r for r in rr if r[0]==c],1):
            _,symbol,meaning,needle=r
            f,ln=source_location(needle)
            loc=f'`{f}:{ln}`' if f else '见该对象所在定义段（字形/空格变体）'
            if not f:missing.append((c,n,symbol,needle))
            symbol=symbol.replace('|',r'\|')
            lines.append(f'| {c}{n:03d} | `{symbol}` | {meaning} | {loc} |')
    OUT.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('rows',len(rr),'counts',{c:sum(r[0]==c for r in rr) for c in cats})
    print('missing source locators',missing)
    print(OUT)

if __name__=='__main__':main()
