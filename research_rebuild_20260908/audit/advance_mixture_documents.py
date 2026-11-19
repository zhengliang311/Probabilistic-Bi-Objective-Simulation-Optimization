"""Record the completed mixture study without changing prior plans or data."""
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("Expected one unambiguous document passage: " + old[:60])
    return text.replace(old, new, 1)


MIXTURE_FINDINGS = """**公共混合预测比较现已完成。** 公开域原坐标等距5×3节点、初始1/15，后续按已声明的2^48整数质量规则精确归一化；节点仅定义预测分子。全历史中点更新只是可预测规则，不冒称精确后验或继承理想posterior的log15界。当前响应的log密度下/上界分别用各分量最远/最近距离构造，连续分母的原解析剖面不变。保持δ=0.05、阈值3、128盒/512剖面及原768响应，新增仿真0。

| 顺序、预算（各16行） | 原q弃权 | 混合q弃权 | 传统弃权 | 原/混合/传统平均相对HV |
|---|---:|---:|---:|---|
| 均匀，12 | 16 | 15 | 12 | 0 / 0.005599 / 0.068305 |
| 均匀，24 | 13 | 10 | 6 | 0.035570 / 0.060630 / 0.217626 |
| 已知精度，12 | 14 | 12 | 10 | 0.050559 / 0.053566 / 0.153126 |
| 已知精度，24 | 10 | 8 | 6 | 0.118321 / 0.177742 / 0.295514 |

混合使总弃权53/64降到45/64，16行HV提高、45行相同、3行下降；四组平均均提高，但并非每个世界改善。N12精度顺序的世界1平均HV下降，最难世界3在两顺序N24仍全部弃权。三方法的原推荐及负结果完整保留；传统保护范围仍较窄。

全部768前缀、9646次细分、5616次排除已经独立复算；全部排除另由有理对数级数支持。全路径未观察到真参数排除、错误候选、错误推荐或概率下界失效。零观测错误不是经验风险证明，64嵌套结果不是64个独立试验。全套104项针对性测试通过。

新q在N24的32条路径中有26条累计预测评分可靠提高，但仅13条的所有前缀评分差均非负，不能宣称置信集合普遍嵌套。N24混合18条弃权中10条有同一全设计不可行参数保留的严格证明。旧保留14与新保留10交集为9：旧14中5条被新q排除，另新增1条保留，其中3条虽排除旧见证仍弃权。故更好预测与有用推荐是不同结果。

完整结果见 `outputs/location_scale_mixture_predictive_summary/REPORT.md`，全量诊断及数学复核见 `reviews/mixture_predictive_output_independent_audit.json`、`reviews/mixture_predictive_theory_review.md`。此研究是原开发数据再分析，不是独立确认；已有比较结果不能自动赋予事后选中方法一个联合5%声明。

**下一项限定为信息、概率余量与组合质量的连接。** 保留混合q作为后续候选，不继续在当前面板增密节点、调先验或增加种子寻找成功。定义H*(κ)为每个设计p≥0.9+κ的容量三最优HV；研究可解释的条件H*(κ)≥ρH*(0)，并建立可靠概率投影误差不超过κ时的质量充分条件。该标准条件引理只连接量，不提供样本复杂度或当前12/24足够的证明。随后必须结合唯一设计总数、位置/方差可辨识信息和置信收缩明确是否有非空研究问题，再另定机制与实例隔离的确认设计。

固定四角点及κ={0,.005,.01,.02,.03,.05}的24行解析诊断已完成，128点的768个阈值分类又经独立外向CDF验证，全部最优值与并列组合由两种有理算法相符。平均H*(κ)/H*(0)依次为1、0.988003、0.884856、0.862003、0.724864、0.606599；最难角点在κ=.05没有可行设计。此表不用于挑选有利κ、修改混合或缩小本次参数域。见 `reviews/location_scale_margin_quality_diagnostic.md` 与 `audit/location_scale_margin_quality_check.json`。"""


def main():
    targets = [BASE / "Research_Plan_v3.2.md", BASE / "Unified_Pipeline_v3.2.md"]
    if any(path.exists() for path in targets):
        raise FileExistsError("The new plan files already exist")
    plan = (BASE / "Research_Plan_v3.1.md").read_text(encoding="utf-8").replace("v3.1", "v3.2")
    plan = plan.replace("v3.0保留为上一轮方案", "v3.0与v3.1保留为既往方案")
    old = next(line for line in plan.splitlines() if line.startswith("**下一项具体研究为预测密度效率。**"))
    plan = replace_once(plan, old, MIXTURE_FINDINGS)
    pipeline = (BASE / "Unified_Pipeline_v3.1.md").read_text(encoding="utf-8").replace("v3.1", "v3.2")
    pipeline = pipeline.replace("v3.0保留为上一轮执行档案", "v3.0与v3.1保留为既往执行档案")
    pipeline = pipeline.replace("| `analyze_location_scale_study.py`", "| `research_v3/mixture_predictive_reference.py` | 有理权重的公共混合分子及整个响应区间的log密度包络 |\n| `research_v3/replay_mixture_predictive_reference.py` | 在同一768响应上比较两种时间一致推断与传统对照，零新增调用 |\n| `analyze_mixture_predictive_study.py` | 完整四世界配对结果、各世界均值及精确HV重新汇总 |\n| `analyze_location_scale_study.py`")
    old = next(line for line in pipeline.splitlines() if line.startswith("**工作包 A："))
    new = """**工作包 A：信息、可行性余量与组合质量。** 公共15节点混合已经完成：相同保护范围下弃权53→45/64，16行改善、3行恶化；768前缀及全部盒操作已独立核查，新增调用0。N24仍18/32弃权，其中10条有共同不可行参数保留证明，不能以更多盒细分解释掉。停止本面板的节点/权重搜索；保留原q、混合与传统基线。下一产物为H*(κ)≥ρH*(0)问题条件、可靠投影误差与HV的条件引理及唯一设计信息需求。高斯模型的概率Lipschitz界可以连接参数域直径与κ，但这不是收缩率或样本复杂度。先证明存在与现实目标一致的有用性范围，再确定新的独立机制与实例；不能据既有真值表挑有利κ删难世界。"""
    pipeline = replace_once(pipeline, old, new)
    old = next(line for line in pipeline.splitlines() if line.startswith("| S2 统计与可靠性"))
    pipeline = replace_once(pipeline, old, "| S2 统计与可靠性 | 原q、公共混合及传统固定时点对照均完成；N24弃权23/32、18/32、12/32 | 概率余量—近最优质量条件与唯一设计信息需求；一般未知尺度函数/支持仍未完成 |")
    commands = """# 公共预测混合同数据比较；不重新生成原响应
python -m research_v3.replay_mixture_predictive_reference --sources outputs/location_scale_smoke outputs/location_scale_development_additional_seeds --baseline outputs/location_scale_fixed_order_baseline --output outputs/new_mixture_replay
python analyze_mixture_predictive_study.py --source outputs/new_mixture_replay --output outputs/new_mixture_summary

"""
    pipeline = replace_once(pipeline, "# 当前同数据开发面板的重演", commands + "# 当前同数据开发面板的重演")
    pipeline = pipeline.replace("共同位置—方差倍率连续模型的完整条件论证已加入主文，EC说明外向概率计算；", "共同位置—方差倍率连续模型及规范化混合扩展已加入主文，EC说明有理权重、响应区间密度包络及连续分母证明；")
    pipeline += "\n本轮完整验证为104 tests passed，科学核心主文12页、EC9页，仍非完整投稿稿。当前正式混合输出不可覆盖；其snapshot为实际执行代码。独立复核脚本在reviews，重运行会刷新派生审计文件，须先保留需要追溯的旧记录。来源身份全集及传统结果的原协议关联，本轮由独立审查另行核对，不能把任意外部结果文件作为同数据基线。\n"
    targets[0].write_text(plan, encoding="utf-8")
    targets[1].write_text(pipeline, encoding="utf-8")
    readme_path = BASE / "README.md"
    readme = readme_path.read_text(encoding="utf-8").replace("v3.1", "v3.2")
    readme = readme.replace("上一轮v3.0方案及交付包保留", "既往v3.0/v3.1方案及交付包保留")
    old = next(line for line in readme.splitlines() if line.startswith("当前结论："))
    readme = replace_once(readme, old, "当前结论：已在完整连续参数域上继续实现并独立核查公共混合预测。在原768响应上，混合q将弃权53/64降到45/64，16行HV改善、3行下降，新增调用0；N24仍18/32弃权，传统固定时点对照12/32。问题尚未解决。当前转向概率余量、近最优组合质量与唯一设计信息条件，不继续盲目增加混合配置。一般稀疏未知尺度及完整OR论文仍未完成。")
    readme = readme.replace("## 关键输出\n", "## 关键输出\n\n- `Progress_20260908_Mixture.md`：本轮实测结论、验证与下一项。\n- `outputs/location_scale_mixture_predictive_summary/REPORT.md`：同数据三方法、64条完整结果，逐世界保留负结果。\n- `reviews/mixture_predictive_output_independent_audit.json`：768前缀/9646细分/5616排除的全量独立核查。\n- `reviews/location_scale_margin_quality_diagnostic.md`：概率余量与近最优质量的解析取舍。\n")
    readme_path.write_text(readme, encoding="utf-8")
    decisions_path = BASE / "Review_and_Decisions.md"
    decisions = decisions_path.read_text(encoding="utf-8").replace("v3.1.md", "v3.2.md")
    decisions = decisions.replace("v3.0保留为上一轮方案", "v3.0/v3.1保留为既往方案")
    marker = "## 六、下一步的科学取舍"
    decisions = replace_once(decisions, marker, "本轮进一步完成混合预测扩展，主文现12页、EC9页。规范化条件、有理权重、整个响应区间log密度上下界与连续分母修正已迁入科学文本，独立数学审查通过；当前验证与逐页检查见最新audit记录。既往11+7页记录保留在上一轮交付档案。\n\n" + marker)
    old = next(line for line in decisions.splitlines() if line.startswith("1. 两未知参数、最优组合迁移"))
    decisions = replace_once(decisions, old, "1. 公共混合同数据比较及独立核查也已完成：弃权53→45/64、16行改善/3行下降。下一项为概率余量—近最优质量条件、可靠投影误差与唯一设计信息需求；不继续在原四角点上扩节点或调权重寻找成功。")
    decisions += "\n## 本轮继续推进补记：公共混合预测\n\n" + MIXTURE_FINDINGS + "\n"
    decisions_path.write_text(decisions, encoding="utf-8")
    print("Created v3.2 plans and updated current research entry points.")


if __name__ == "__main__":
    main()
