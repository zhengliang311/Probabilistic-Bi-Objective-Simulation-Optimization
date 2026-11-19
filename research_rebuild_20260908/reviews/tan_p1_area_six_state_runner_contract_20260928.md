# Tan 六区组新响应比较：执行契约

固定区组为 RZDT1、RZDT2、RZDT5 各两条源几何设计序列（种子 `2026092713`、`2026092714`）。只读取旧试验的前 128 个**设计身份**和源协议中的逐题目标参考点；新共享响应、行动抽样和两臂后续响应使用 `20261003`。输出独立保存于 `outputs/tan_p1_area_six_state_20261003/`。每个完整 `(Y1,Y2,G)` 响应计一次物理评价。

从项目目录依次运行：

```powershell
python -m research_v4.run_tan_p1_area_six_state prepare-all
python -m research_v4.run_tan_p1_area_six_state run-initializations
python -m research_v4.run_tan_p1_area_six_state screen-all
python -m research_v4.run_tan_p1_area_six_state run-triggered
```

`run-initializations` 逐区组取得 128 次共享评价，共 768 次，可用 `--stop N` 先运行每组前 `N≤128` 次。六组均完整后，`screen-all` 仅用已保存响应拟合 P1+B，在第 129 次保存各组候选、16 项独立评价的配对 KG 增益，以及 128 条联合目标后验路径中至少一个候选同时低于逐题参考点的路径数。仅当 16 项增益**精确全零**且支持路径数大于零，该组才同时保存面积后备的第 129 次决策。`run-triggered` 只续跑这些组的两臂，各追加 32 次独立完整评价；可用 `--stop 129..160` 分段恢复。总物理评价为 `768+64m`，`m` 为六组中实际触发数。未触发组保留在六组触发率分母中。

截至本次零物理准备，六份新日程存在，新共享及学习响应文件均为零；`screening_summary.json` 尚不存在。12 项定向测试通过，覆盖联合目标路径计数、精确全零触发、非触发组不续跑和旧 pilot 默认行为。实际产生新响应后，先检查新 RZDT2/14 前缀与旧 `20261001` 前缀确有差异，再解释筛选结果；该检查只比较响应文件，不使用解析真值。解析真值仅在决策与对应响应保存后用于访问集评分。两臂第 129 次之后使用独立响应，因此末端差异只作描述性比较；当前没有独立终端推荐验证。
