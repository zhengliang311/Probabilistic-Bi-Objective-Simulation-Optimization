# Tan 原配套代码：“特征空间”与巨大离散域

2026-09-24；只读 `Multiobj-KG_Tan` 中的 MATLAB 源码，未运行仿真或拟合。该目录含 18 个 `.m` 文件，未见 README；实际入口为 `example_with_post_process.m`。

**结论：原代码本身已经面向巨大隐式离散设计域，使用低维特征回归及动态候选搜索，不枚举整个 X。应继承这一算法结构，而不能把后续小域全枚举案例当作原算法的规模上限。原配套实现有明确接线错误，需修正后重建。**

## 四种不同的“维数/规模”

| 对象 | 原例的具体实现及证据 |
|---|---|
| 决策空间 X | `n=5`，每维整数 0,…,100，因此有 101⁵=10,510,100,501 个设计；内部拟归一化到 [0,1]。[入口第4行](E:/从Dell移动到X1/科研同行/谭真/OR投稿/Multiobj-KG_Tan/example_with_post_process.m:4)、[整数化第5–6行](E:/从Dell移动到X1/科研同行/谭真/OR投稿/Multiobj-KG_Tan/cand_sample.m:5) |
| 均值特征 | 每个输出可有自己的 `key{i}`；原例三个输出均设 `[eye(5),2*eye(5)]`，即 10 个非截距特征 x₁,…,x₅,x₁²,…,x₅²，加截距共 11。通用 `feat` 支持按指数列构造单项式，原例没有交互项。[入口第5–6行](E:/从Dell移动到X1/科研同行/谭真/OR投稿/Multiobj-KG_Tan/example_with_post_process.m:5)、[feat第5–11行](E:/从Dell移动到X1/科研同行/谭真/OR投稿/Multiobj-KG_Tan/feat.m:5) |
| 回归状态 | 初始化每个输出构造 N₀×11 特征矩阵并 `regress`；之后每遇到新的已采样设计，增加一个专属偏差系数及协方差行列。理想一致索引下维数为 11+d，d 为初始化之后已采样不同设计数，而非固定11或全部|X|。[pre_sample第17–30行](E:/从Dell移动到X1/科研同行/谭真/OR投稿/Multiobj-KG_Tan/pre_sample.m:17)、[update_coeff第9–25行](E:/从Dell移动到X1/科研同行/谭真/OR投稿/Multiobj-KG_Tan/update_coeff.m:9) |
| 方差分区 | 每个非截距特征配置断点 [0,.5,1]，10个特征的名义组合数为 2¹⁰=1024/输出；不是1024个设计，也不是|X|。多项式特征相互依赖，有些组合不可达。[入口第7–12行](E:/从Dell移动到X1/科研同行/谭真/OR投稿/Multiobj-KG_Tan/example_with_post_process.m:7)、[part_id](E:/从Dell移动到X1/科研同行/谭真/OR投稿/Multiobj-KG_Tan/part_id.m:5) |

## 跨设计共享究竟怎样发生

均值是公共特征系数加设计专属偏差。一次响应经 `B*f'` 更新系数，由公共特征把信息传播给其他设计；偏差项用于已采样设计的局部修正。它不是“所有设计独立估计”，也不是一般非参数 GP；可解释为带公共特征部分的线性高斯更新结构。[update_coeff第21–25行](E:/从Dell移动到X1/科研同行/谭真/OR投稿/Multiobj-KG_Tan/update_coeff.m:21)

噪声方差使用另一种共享：未采样设计取其特征组合分区的池化方差，已采样设计取其自己的方差估计；`update_var` 尝试按重复次数汇总同分区样本。这不是对数方差 GP，也没有天然证明均值特征就是合理的噪声分区特征。[var_x第4–11行](E:/从Dell移动到X1/科研同行/谭真/OR投稿/Multiobj-KG_Tan/var_x.m:4)、[update_var第12–38行](E:/从Dell移动到X1/科研同行/谭真/OR投稿/Multiobj-KG_Tan/update_var.m:12)

约束代理使用 `预测均值−tau_e+alph*sqrt(预测噪声方差)≤0`；例中 `alph=1.645` 是近似标准正态分位数，不是允许违约概率本身。式中没有加入 `B` 所表示的均值估计不确定性；它是分布形式下的插入式机会约束判断，不能直接当作统计置信保证。[nonlcon第8–18行](E:/从Dell移动到X1/科研同行/谭真/OR投稿/Multiobj-KG_Tan/nonlcon.m:8)

## 候选生成与 acquisition 求解

每轮先生成 K₁=20 个 LHS 离散化设计；再作 K₂=2 次系数抽样，每次以代理目标调用 `gamultiobj`，将近似 Pareto 解合入候选 S。前20轮候选优化不使用约束；后续仅这部分 Pareto 候选使用约束，随机候选仍保留。[cand_sample第4–30行](E:/从Dell移动到X1/科研同行/谭真/OR投稿/Multiobj-KG_Tan/cand_sample.m:4)

`gamultiobj` 在连续归一化盒内运行，人口数200，之后四舍五入至整数格点；这是启发式搜索与离散投影，不是全域精确优化。[perato第3–6行](E:/从Dell移动到X1/科研同行/谭真/OR投稿/Multiobj-KG_Tan/perato.m:3)、[perato_con第3–8行](E:/从Dell移动到X1/科研同行/谭真/OR投稿/Multiobj-KG_Tan/perato_con.m:3)

KG仅针对当轮 S 遍历；每个候选的更新价值也只在 S 上比较，得到两个目标的 KG，筛出 KG 非支配者，再以等权平均 **log KG** 选取一个设计。不是全 X 的 KG，也不是联合安全超体积 acquisition。[KG_sol第6–30行](E:/从Dell移动到X1/科研同行/谭真/OR投稿/Multiobj-KG_Tan/KG_sol.m:6)、[KG_factor第4–43行](E:/从Dell移动到X1/科研同行/谭真/OR投稿/Multiobj-KG_Tan/KG_factor.m:4)

主循环每轮只调用一次向量仿真，初始化额外 N₀=50 次，示例 N=100，因此主算法为150次调用；后处理另调用零噪声真值函数画图，不能混入 learner 信息或称作无需真值的评价。[sim_test第28–58行](E:/从Dell移动到X1/科研同行/谭真/OR投稿/Multiobj-KG_Tan/sim_test.m:28)、[后处理第24–32行](E:/从Dell移动到X1/科研同行/谭真/OR投稿/Multiobj-KG_Tan/example_with_post_process.m:24)

## 原实现中不能照搬的问题

- **坐标不一致：** `sim_test:76` 把物理尺度 `x_star_scale` 存入 `sampled`，但 `:62` 用归一化 `x_star` 查找，`:44–47` 又把它送作代理搜索初始点；原例尺度100时即会破坏重复身份、偏差索引和特征取值。[sim_test第62行](E:/从Dell移动到X1/科研同行/谭真/OR投稿/Multiobj-KG_Tan/sim_test.m:62)、[第76行](E:/从Dell移动到X1/科研同行/谭真/OR投稿/Multiobj-KG_Tan/sim_test.m:76)
- **抽样特征维数错误：** `cand_sample:12` 用 `size(key,2)+1`，原例 `key` 是1×3 cell，因此得4，实际应按当前输出特征数得到11；后验抽样只改变前4个系数。[cand_sample第12–21行](E:/从Dell移动到X1/科研同行/谭真/OR投稿/Multiobj-KG_Tan/cand_sample.m:12)
- **分区特征错位：** `part_id` 声明 M 不含截距，但第15、19行读取 `F_x{i}(j)`，把截距作为第一个分区输入并遗漏最后一个实际特征；应与非截距特征一一对应。[part_id第7–20行](E:/从Dell移动到X1/科研同行/谭真/OR投稿/Multiobj-KG_Tan/part_id.m:7)
- **方差池化索引错误：** 同分区汇总使用 `Lem_s(k)`，是3×d矩阵的线性索引，而非当前输出 i、设计 k 的元素；会混合输出与设计。[update_var第30–36行](E:/从Dell移动到X1/科研同行/谭真/OR投稿/Multiobj-KG_Tan/update_var.m:30)
- **重复设计 KG 的方向向量错误：** `KG_factor` 在构造 F_t 时反复覆盖 f_t；之后仅“新设计”分支将其设为被评价行。已见设计跳过此分支，第43行可能沿用 S 最后一个设计的 f_t，而非当前候选。[KG_factor第18–43行](E:/从Dell移动到X1/科研同行/谭真/OR投稿/Multiobj-KG_Tan/KG_factor.m:18)

上述均为源码直接可见问题，不是已执行复现结果。另需替换或明确：整数投影后重新核查代理约束；噪声更新使用拟合后残差，不能等同于独立重复样本方差；原 `sim_func` 的噪声标准差仅随输出改变，示例本身是同方差，不能验证异方差能力。[sim_func第4–10行](E:/从Dell移动到X1/科研同行/谭真/OR投稿/Multiobj-KG_Tan/sim_func.m:4)

## 下一实现应继承和替换的边界

继承：隐式整数域、可解释/可扩充的输出特征、跨设计统计共享、允许重复的序贯向量评价、随机探索与代理引导相结合的动态候选、仅对小候选池求 acquisition。候选池近似质量应单独检验，不要求枚举巨大 X。

替换：上述索引/尺度错误；将噪声共享结构与均值特征分开核查；将原正态插入式约束和双 log-KG 选择改造成与目标研究任务一致、明确处理概率约束不确定性的策略；保持真实调用预算与辅助计算分账。原11维特征是示例表达能力，不是巨大空间上任意响应的正确模型，更不能把后来6参数真模型回归当作该方法的完整继承。
