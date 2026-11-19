# 统一执行管线：完整固定诊断与下一理论工作

2026-09-09，内部执行版本v3.7。配套 `Research_Plan_v3.7.md` 与 `Progress_20260909_CurvedMarginPanel.md`。旧记录及其源码快照保留，本文不进入科学正文或EC。

## 1. 当前可执行对象

| 入口 | 已实现职责 |
|---|---|
| `research_v3/curved_margin_condition.py` | 可靠纯事件积分及完整条件发布；旧源保持原样 |
| `research_v3/curved_margin_geometry.py` | 完整尺度几何，使用同一原CDF/三态/组合工具，不执行积分 |
| `research_v3/run_curved_margin_panel.py` | 五分位前存、240条件、显式精确积分复用、完整来源与输出 |
| `research_v3/tests/test_curved_margin_panel.py` | 28项独立合成及接口测试 |
| `reviews/audit_curved_margin_panel.py` | 只读核对旧48/48/24输入身份 |
| `reviews/audit_curved_margin_panel_numeric.py` | 不导入生产数学模块的独立数值与组合审计 |
| `reviews/full_recommendation_law_candidate.md` | 下一完整输出概率候选，尚无实现命令 |

工作目录为 `research_rebuild_20260908/`，解释器为 `D:/miniconda3/python.exe`。当前正式结果在 `outputs/curved_margin_fixed_panel/`，已经完成，不再重复调用。正式runner没有恢复选项，禁止将 `--resume` 套用到该入口；已有输出会拒绝覆盖。

## 2. 已实际完成的核查与执行

新28项测试通过0.91秒，全套291项通过30.67秒，见 `audit/curved_margin_panel_pytest_result.json`。来源清单的最后三项补充仅改变归档范围，没有数学逻辑变化。以下是可执行的核查命令，只有代码变化或新问题需要验证时才重跑：

```powershell
& 'D:/miniconda3/python.exe' -B -X utf8 -m pytest research_v3/tests/test_curved_margin_panel.py -q -p no:cacheprovider
& 'D:/miniconda3/python.exe' -B -X utf8 -m pytest tests research_v3/tests -q -p no:cacheprovider
```

若另有明确复现任务，必须选择研究outputs下从未存在的新目录；例如下列命令会重新执行完整解析面板，而非读取现有结果。本轮没有再次执行它：

```powershell
& 'D:/miniconda3/python.exe' -B -X utf8 -m research_v3.run_curved_margin_panel --output outputs/curved_margin_fixed_panel_reproduction
```

只读复核也须写新审计文件，以下不重算旧完整积分：

```powershell
& 'D:/miniconda3/python.exe' -B -X utf8 reviews/audit_curved_margin_panel.py --inputs-only --output reviews/curved_margin_panel_inputs_recheck.json
& 'D:/miniconda3/python.exe' -B -X utf8 reviews/audit_curved_margin_panel_numeric.py --source outputs/curved_margin_fixed_panel --output reviews/curved_margin_panel_numeric_recheck.json
```

数值审计会独立计算当前曲线的高精度对照及核对已有包络，不构成新增仿真；本轮完整独立数值审计已通过，无须为增加计数重跑。

## 3. 数据流与完整保存合同

先保存协议、35项当前来源及21项历史来源快照，再验证常数和五个分位。所有分位记录统一保存后才能开始240条件。分位只依赖kappa与固定数值规格；CDF重叠立即停止且保留已证括区，不能反复调精度选择有利方向。

重新以可靠CDF求原概率与余量三态，按全部公开尺度求精确容量三组合。几何失败/未定行始终保留；无前提的行不执行积分，`integral_id=null`。最高proven阈值必须附同一个实际组合及其真实最小尺度。

缓存身份必须含精确N、T、s_min、r、t/c/z、容差、4096上限、Q截止256、80位算术和运行依赖来源。只共享完全相同事件，仍保存每条条件。每项积分的完整子区间、细分轨迹及结果先落盘，再记完成；最后保存全部240行并统一标记结束。

旧48条信息界、旧60条中的48条质量积分、旧24条余量几何均按同世界/N/rho/H0/域/容量/顺序/常数配对。旧历史代码使用原快照，不用较新代码摘要冒认旧实验。新安全下端超过相同对象的旧信息上端或完整事件上端才构成矛盾；两个事件上端不同并非矛盾。

正式结果为240行、147条正下界、93条条件已证不满足、126次唯一积分、21次复用；全部收敛，共8710子区间和8584细分。失败行不计积分。所有仿真、重放、外部评价和独立确认计数为0。

## 4. 下一工作顺序

按 `reviews/full_recommendation_law_candidate.md` 先完成实际推荐R的有限单元证明与四类互斥输出定义，再设计一般上下曲线之间的可靠积分。不得将未证明的单元几何或现有特殊积分核直接解释成完整成功概率。

新模块及测试必须另存，原决策和所有旧输出不改。先验证空交集、位置/方差截断、设计线交点、超体积并列及零质量选择；独立核对每类概率、总和和已有覆盖下界/信息上界的相容性。合成测试过关后，才能前存固定48条原世界评价规格并执行。尚无该候选的生产runner，不给不可执行命令，也不预填结果。

必须单列裁剪后位置/方差饱和面及其共同区域：它们在原Z/Q空间具有正概率，不能作为零概率边界删去。只有原空间中已证明零测的边界才可免除积分；正质量、零超体积和并列输出都沿用原规则。

## 5. 解释和交付

曲线事件的所有可算上端不足旧完整事件下端的一半，说明其充分条件损失，不能称实际算法改善或失败。没有eta时保持应用需求未指定。新研究未改变实际N32响应数量，也不增加独立样本。

本轮科学稿保留全部条件与不利结果；正文/EC不写项目版本、来源摘要、执行和审批语言。实际主文/EC各23页，八步编译通过且无警告；46页全部渲染，35页与此前已检查图像一致，11个变动页本轮逐页目检通过，另原尺寸检查主文17页与EC21/22页。新科学小节独立数字/范围核查通过。编译、视觉检查和最终包由本轮交付审计记录，不能替代科学适用范围、强对照或独立确认。
