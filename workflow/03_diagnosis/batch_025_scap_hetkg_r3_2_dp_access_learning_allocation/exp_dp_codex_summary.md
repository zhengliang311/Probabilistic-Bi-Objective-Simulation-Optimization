**Round 25 已完成。DP4 以 4/6 排名第一，仍未通过 Gate A，继续暂停 Gate B。**

全部 150 条计分轨迹完成，使用开发种子 100–104，共 79,000 次预算调用。12 个归档分歧状态全部复现，覆盖 772 个候选动作。

### 实验结果

| 方案 | Stage 1 | Gate A | Full−NoCross | 最小 LOSO | Full−NoSplit | 最小 LOSO |
|---|---:|---:|---:|---:|---:|---:|
| DP4 | 2/4 | **4/6** | +0.030174 | +0.024894 | +0.000614 | +0.000228 |
| DP2 | 1/4 | 3/6 | +0.040598 | +0.034780 | +0.007449 | −0.000578 |
| DP3 | 1/4 | — | — | — | — | — |
| DP1 | 0/4 | — | — | — | — | — |

DP4 通过 Microgrid、RZDT2、Spectral 和 Null。两项失败保留原始判定。

- **Nonlin** 的 Archive HVr 为 `0.9790963404815467`，低于 `0.980`。
- **ED** 的 U_cov 为 `0.04834399754954759`，正 HV 为 4/5。种子 102 唯一推荐的设计不可行。

### 关键发现

- **F2 承诺兑现率仅为 1/23（4.35%）**。第二个单次动作很少在重新规划后实际执行。
- DP4 的两项消融增益均保持正向，但分裂贡献较小。DP2 的分裂增益依赖种子 100。
- 复制不变性最大误差为 `3.33e−16`，实际最小凸性间隙为 `−6.51e−19`。
- 4,242 次 NoCross 双次动作检查均无跨站漂移，固定动作扰动验证通过。DP4 投影核心代码为 1,099 行。

**数学修正**：复制不变性需要按整数设计身份去重后再均分权重。另有 5 个 DP1 实际状态因预测坐标为负而突破单位面积上界，所有状态均满足一般性的矩形并集面积减去 \(V\) 上界。

### 交付文件

- [英文技术报告（含第一名全部逐种子结果）](./workflow/03_diagnosis/batch_025_scap_hetkg_r3_2_dp_access_learning_allocation/exp_dp_allocation/exp_dp_report.md)
- [完整实验结果 JSON](./workflow/03_diagnosis/batch_025_scap_hetkg_r3_2_dp_access_learning_allocation/exp_dp_allocation/exp_dp_results.json)
- [实验脚本](./workflow/03_diagnosis/batch_025_scap_hetkg_r3_2_dp_access_learning_allocation/exp_dp_allocation/run_exp_dp.py)

仅生成指定的三个文件。`git diff --stat s_hetmoo_2026/` 输出完全为空，未使用确认种子，未启动服务器任务。

