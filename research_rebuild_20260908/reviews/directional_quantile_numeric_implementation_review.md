# 方向共同分位数数值核实施记录

2026-09-10。本文件记录新增数值核、合成数学测试与接口范围；不是独立数学审查，也不是两项正式积分的结果。旧源与旧输出未修改。

## 已实现接口

新增 `research_v3/directional_quantile_numeric.py`。`build_public_geometry(rank)` 对 rank=1/2 构造九个公开点的精确有理信息矩阵、逆矩阵、预测方差及向外方向系数。二维非对角项以有理数验证为零；没有浮点 Cholesky。`DirectionalGeometry` 也支持小型纯数值测试，但其直接构造接口不自行证明一般输入方向的单位长度；正式路径由公共构造器及独立来源审核提供这一事实。

`chi_square_sf_interval`/`chi_square_cdf_interval` 只支持自由度1、2、7、8。偶数情形用非负 Erlang 有限和，奇数情形用正态尾加非负递推项，区间参数按单调性评价端点。零参数精确返回CDF零/SF一；负参数与未经明确转换的浮点参数拒绝。超越函数保证继承原80位定向区间库；高精度数学对照不代替其证明。

`chi_square_quantile_bracket` 从预定[0,64]括号可靠二分。CDF上端不超过目标才提高下端，CDF下端不小于目标才降低上端。重叠未定不移动端点并抛出含已完成轨迹的异常。`conservative_constant` 使用范数上分位括号的上端、残差下分位括号的下端、向外平方根及向上1e-12量化。返回的 `c0_interval` 是**量化前表达式**的区间，`c0_exact` 才是最终有理常数。`residual_scale_lower_interval.lo` 是实际可用的保守残差尺度下端。解析覆盖下界1521/1600另列，不用于缩窄数值积分。

## 共享分区及保存字段

`SharedCDFPartition(geometry, critical_values, radius=6)` 同时处理所有预定c。每叶使用全盒仿射区间、非负最大值、卡方尾单调性及可靠正态盒质量构造贡献区间。尾部只加到概率上端。内点/尾部精度分别判断；代码不把覆盖下端是否达到.95与全积分达到精度混为一谈。

所有节点保留 `box`、`mass_interval`、`cdf_enclosures`、`intrinsic_bounds`、`effective_bounds`、父子编号。内部当前区间是自身原生区间与两子当前区间和的交集。累计和及交集用精确有理端点，父与后代不会重复累计。优先级是叶五个原生贡献宽度的最大值；平局取最小编号。最长边中点细分，轴平局取最小轴。它是固定数值启发式，不承诺最快收敛。

每个 `step` 先构造两个子盒和整条祖先更新，再一次提交树、叶集合、堆与轨迹。第二子盒求值失败或任何交集不一致时，原完整分区不变。异常前已发生的特殊函数调用会影响缓存计数，这反映真实已付计算，不能要求这些计数回滚。

`summary()` 只读取根的五个当前区间，不遍历所有节点；`state()` 才最终序列化完整树。运行时限及叶上限由独立runner在几何准备阶段间和每步开始前检查。本核不另设悄然重新启动的预算，不舍弃资源退出时的叶。

`clear_numerical_caches()` 清除可变SF和正态端点缓存。正式每例计时开始后调用，避免第二例借用第一例已付端点计算。原数值库的pi及正态密度归一常数仍为几何无关的共享缓存。`cost_counts` 区分已完成节点/条件SF区间请求与实际标量缓存命中、未命中；不把这些数学求值称为响应或模拟调用。

## 实际验证

执行命令：

```text
D:/miniconda3/python.exe -B -X utf8 -m pytest -q -p no:cacheprovider research_v3/tests/test_directional_quantile_numeric.py research_v3/tests/test_directional_quantile_runner.py
```

实际 `25 passed in 0.29s`，执行输出编号 `38651c`。其中新增数值15项、根代理资源生命周期10项。数值测试使用110位独立不完全Gamma函数核四种自由度、区间单调及外端；精确重算两个公共矩阵/逆与方向归一化；以另一个粗精度标量分位例核二分；以注入合成分位括号核保守常数方向；在少数合成盒与五步共享树上检查积分、尾、优先级、原生/当前界及原子故障恢复。

测试没有执行两个正式几何的实际c0校准或120秒积分，没有生成响应、拟合估计、选择推荐、解析历史性能或运行真实3125域。公共矩阵与固定z上端的检查不是正式积分实验。

## 保存时来源

| 文件 | SHA-256 |
|---|---|
| research_v3/directional_quantile_numeric.py | c47cb57b6fc5df4943ec2d5e61aa4bdf328a352ace19db398757afce4e96ae44 |
| research_v3/tests/test_directional_quantile_numeric.py | f169283cfb72f7cce3f468226cac532197547e7e0a2ebab162c5090edb49597c |
| research_v3/certified_numeric.py（原文件，未改） | add73a1732962fe358b63fb5d558dc6db7cccb414c38889e4a690eeed417f33e |

配套runner在本次测试时的摘要为 `340fe491ccbccd18b01155f489bea67089c8d7d2141ef61a38c7d002b356f230`；资源测试摘要为 `34619a25c82c685939409f0e8fc5fd58124983f8e5b8973cde6ccd6d84407b38`。若runner之后只更新来源列表，正式执行仍须另绑定实际最终摘要，不能让本条测试来源替代正式快照。

## 保留限制

可靠性以理想独立Gaussian/卡方模型和Python Decimal库的已述舍入语义为条件；本核没有验证实际随机源。数值宽度可能在固定资源内未达标，届时保存的包络仍有效，不能宣传计算已经足够精细。两个一维/二维例只检查有限方向共同覆盖的计算可行性，不证明六维推断可算、终端质量改善、任选停止保证或一般未知异方差/稀疏模型结果。
