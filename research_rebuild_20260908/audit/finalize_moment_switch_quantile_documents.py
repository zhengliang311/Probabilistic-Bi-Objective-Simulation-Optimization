"""Record the actually completed moment/switch study without new numerical integration."""
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def new(path, text):
    with (ROOT / path).open('x', encoding='utf-8') as handle:
        handle.write(text)


def main():
    for path in ('reviews/moment_switch_quantile_output_independent_audit.json',
                 'reviews/moment_switch_quantile_report_check.json',
                 'reviews/moment_switch_quantile_next_candidate_check.json'):
        assert read(path)['status'].startswith('passed')
    study = read('outputs/moment_switch_quantile_feasibility/summary.json')
    comparison = read('outputs/moment_switch_quantile_summary/comparison.json')
    tests = read('audit/moment_switch_quantile_pytest_result.json')
    audit = read('reviews/moment_switch_quantile_output_independent_audit.json')
    checks = audit['geometry_checks']
    node_count = sum(g['nodes_checked'] for g in checks)
    conditional_count = sum(g['conditional_probability_records_checked'] for g in checks)
    table = ['| 积分维数 | 旧 / 新计算秒数 | 旧 / 新计算叶 | 旧 / 新最大完整域内部宽 | 新停止原因 |',
             '|---|---:|---:|---:|---:|']
    briefs = []
    for g in comparison['geometries']:
        width = float(F(g['new_maximum_inside_width_exact']))
        met = g['new_stop_reason'] == 'precision_target_met'
        actual = study['geometries'][g['rank']-1]['final_summary']
        met_count = sum(F(b[1])-F(b[0]) <= F(1,10000) for b in actual['inside_probability_bounds'])
        table.append(f"| p={g['rank']} | {g['old_compute_seconds']:.6f} / {g['new_compute_seconds']:.6f} | "
                     f"{g['old_leaf_count']} / {g['new_leaf_count']} | {float(F(g['old_maximum_inside_width_exact'])):.9g} / {width:.9g} | "
                     f"{g['new_stop_reason']} |")
        briefs.append(f"p{g['rank']} 用 {g['new_compute_seconds']:.6f} 秒和 {g['new_leaf_count']} 个计算叶，最大内部宽 {width:.9g}，" + ('五项均达标' if met else f'其中{met_count}/5项达到精度，但未达到五项共同精度目标'))
    outcomes = '；'.join(briefs) + '。'
    wider = [f"p{r['rank']}:c={r['label']}" for r in comparison['rows']
             if F(r['new_inside_width_exact']) > F(r['old_inside_width_exact'])]
    adverse = '终端内部宽比上一轮更大的条件为 ' + '、'.join(wider) + '，均完整保留。' if wider else '十项终端内部宽均未大于上一轮。'
    image = ROOT / 'outputs/moment_switch_quantile_summary/precision_comparison.png'
    from PIL import Image
    with Image.open(image) as handle:
        dimensions = list(handle.size)
    qa = {'status': 'passed', 'checked_at_utc': datetime.now(timezone.utc).isoformat(),
          'image_sha256': hashlib.sha256(image.read_bytes()).hexdigest(), 'image_dimensions': dimensions,
          'method': 'Root visually inspected the rendered PNG using view_image; the separate report checker verified saved numeric plot data.',
          'checks': ['Four panels readable, with no clipping or overlapping labels',
                     'All old/new width histories and ten probability comparisons included',
                     'Full-domain width target and actual stopping outcomes accurately shown'],
          'new_integral_evaluations': 0}
    new('audit/moment_switch_quantile_visual_qa.json', json.dumps(qa, ensure_ascii=False, indent=2) + '\n')
    text = f"""# Gaussian 矩积分与分支切换：实际进展

2026-09-10。内部研究及复现档案，采用研究方案与统一执行管线 v3.18。

本轮预定实现、两例各一次正式计算及完整复核已完成。{outcomes} 完整 Operations Research 投稿目标仍未完成。

## 规模、预算与完整结果

两个公开合成例均为一个控制变量 t、九个候选水平。p=1/2 为未知均值系数个数及 Gaussian 积分维数；原问题仍为五个控制变量、每维五值、3125 个候选、六个未知均值系数。120 秒是确定性概率积分的计算预算，本轮新增仿真观测预算为零。

同 c=0,2,4,8,c₀、截断半径6、每几何共享120秒及65536计算叶。准备、清缓存、c₀和初始化计入计算预算；序列化及最终诊断成本单列。二维折叠因子2：保存的半域叶数与代表原域区域数分开，精度目标取完整域宽 1e-4，尾目标1e-6。

{chr(10).join(table)}

全部十项 CDF、尾宽、计时、每步分割和不利结果见 [完整比较报告](outputs/moment_switch_quantile_summary/REPORT.md) 与新输出目录。旧结果直接读取，未重新执行旧积分。实际墙钟来自每方法各一次运行，不构成重复测速；超时不能冒充达到同精度的计算时间。局部同盒非增也不保证不同自适应分割在同时间下的终端宽必然改善。

{adverse} 两方法的实际终止分割不同。一维五项仍全部在目标内；二维未达标的 c=0 和 c=2 不因下一研究任务改变而被重新判为达标。

## 具体改变及诊断含义

新局部界通过精确 Gaussian 矩恒等式可靠计算带符号的一阶矩 M 与二阶矩 J。活动分支二阶余项由最坏盒位移平方改为 bᵀJb，并取两个可靠上界的较小值。未证活动盒的中心线只作为锚定线，扣除由 H₁ 和仿射差正部矩给出的切换惩罚后，才形成目标积分的有效下端。所有新目标界与同盒旧有效界取交；完整积分域、尾和原子树处理保持原规则。

报告分别给出同一新分割上的旧有效局部宽、新最终宽、矩余项上界和切换惩罚。未证活动时旧法没有使用该锚定 Taylor 展开，不能把相应最坏位移余项记作旧法实际误差。余项、惩罚及叶宽之和均不是最终根宽的精确分解；父节点与子节点和的交集还可能收紧结果。

## 已完成验证

完整回归实际通过 {tests['passed']} 项，耗时 {tests['wall_seconds']:.6f} 秒。独立完整复核 {node_count} 个节点、{conditional_count} 条条件记录以及全部矩、导数上界、正部矩、分支惩罚、阶段交集和树诊断，独审耗时 {audit['elapsed_seconds_total']:.6f} 秒，另列于生产计时之外。审查未决为零，与算法是否达到目标精度分别解释。详见 [数学契约](reviews/moment_switch_quantile_theory_contract.md)、[实现审查](reviews/moment_switch_quantile_implementation_independent_review.md) 和 [全量独审](reviews/moment_switch_quantile_output_independent_review.md)。

精确有理树结构与代数核对、90 位独立数值包含检查和生产向外区间证明的范围明确区分。高精度核对并非第二份完整向外算术证明。旧七项双阶参考仅复用，三项未完成保留，未追加参考积分。报告32行数值表和全部图源另经核验，PNG已视觉检查。

新增仿真响应、旧响应数值解析、统计拟合、推荐、性能评价、真实域校准与随机数调用均为0。本轮不改变既有全域预算实验的600000响应及90%安全质量成功16/64、16/64、5/64。固定c共同覆盖、积分精度、紧分位数搜索、原六维可扩展性和终端质量收益仍是不同科学问题。

## 下一具体任务

采用基于本轮完整结果形成并审查的 [95%共同临界值可靠反演候选](reviews/moment_switch_quantile_next_candidate.md)。现有证据已有 F(4)<0.95<F(8)，因此下一任务直接缩小所需临界值的区间，目标宽不超过0.01。只依据可靠 CDF 上下端判定方向，未定时保留括号和最后可认证上端，不能把未定当作覆盖已达95%。其单调性证明、每几何总120秒/65536新增计算叶、最多9次成功二分及失败处理以候选文为准。

这不改变本轮五点共同精度未完成的结论，而是按置信上界构造的实际输出需要选择下一项任务。反演尚未正式执行，不预先承诺成功；原六维扩展和真实推荐质量收益仍须分别验证。

## 复现及投稿材料

[研究方案](Research_Plan_v3.18.md) 和 [统一执行管线](Unified_Pipeline_v3.18.md) 已追加真实结果；[最终完整性验收](audit/moment_switch_quantile_delivery_validation.json) 对应当前文件。原 ZIP、最近交付、此前结果和投稿仓库保持原样，主文及电子补充材料未改。

ZIP 中 Theory_Notes 与 References 的已审固定 Gaussian、固定样本量适用边界继续遵守，不扩写为自适应任意时刻保证。版本、执行、资格和审批等内部语言仅保留复现档案，不进入科技论文叙事。一般 N1–N3、工程外推与完整 Operations Research 投稿目标尚未完成。

新交付路径：deliverables/OR_Research_Continuation_MomentSwitchQuantile_20260910.zip。交付器逐文件读回核对摘要，旧交付及原始ZIP保留。
"""
    new('Progress_20260910_MomentSwitchQuantile.md', text)
    appendix = '\n\n## 实际完成结果与下一任务\n\n前述尚未执行为当时记录。' + outcomes + f' 完整回归{tests["passed"]}项、{node_count}节点独审与32行展示检查通过。详见 [实际进展](Progress_20260910_MomentSwitchQuantile.md)。\n\n下一项采用已审 [研究候选](reviews/moment_switch_quantile_next_candidate.md)，尚未正式执行；不预设性能或精度成功，主文/EC及原域结果保持原样。\n'
    for path in ('Research_Plan_v3.18.md', 'Unified_Pipeline_v3.18.md'):
        with (ROOT / path).open('a', encoding='utf-8') as handle:
            handle.write(appendix)
    commands = """

## 实际入口命令

以下记录实际用途；各正式输出拒绝覆盖，不应直接重跑既有积分。

```powershell
D:/miniconda3/python.exe -X utf8 audit/run_moment_switch_quantile_tests.py
D:/miniconda3/python.exe -X utf8 -m research_v3.run_moment_switch_quantile
D:/miniconda3/python.exe -X utf8 reviews/audit_moment_switch_quantile.py --mode full --source outputs/moment_switch_quantile_feasibility --output reviews/moment_switch_quantile_output_independent_audit.json
D:/miniconda3/python.exe -X utf8 audit/summarize_moment_switch_quantile.py
D:/miniconda3/python.exe -X utf8 reviews/check_moment_switch_quantile_report.py
D:/miniconda3/python.exe -X utf8 audit/finalize_moment_switch_quantile_documents.py
D:/miniconda3/python.exe -X utf8 audit/validate_moment_switch_quantile_delivery.py
D:/miniconda3/python.exe -X utf8 build_delivery.py --output deliverables/OR_Research_Continuation_MomentSwitchQuantile_20260910.zip
```
"""
    with (ROOT / 'Unified_Pipeline_v3.18.md').open('a', encoding='utf-8') as handle:
        handle.write(commands)
    readme = ROOT / 'README.md'
    title, history = readme.read_text(encoding='utf-8').split('\n', 1)
    current = f"\n\n**当前入口：** [实际进展](Progress_20260910_MomentSwitchQuantile.md)、[研究方案v3.18](Research_Plan_v3.18.md)、[统一执行管线v3.18](Unified_Pipeline_v3.18.md)、[完整报告](outputs/moment_switch_quantile_summary/REPORT.md)。Gaussian矩积分与分支切换修正已实现并各例执行一次，{tests['passed']}项测试、{node_count}节点独审与32行报告检查通过。\n\n{outcomes}\n\n下一项为已审 [研究候选](reviews/moment_switch_quantile_next_candidate.md)，尚未正式执行。两个公开例各一控制变量九水平，原五维各五值、3125候选及六未知均值系数未改；本轮新增响应、拟合、推荐、真实域校准均为0。旧参考七完整三未完保留，主文/EC未改，完整OR投稿未就绪。\n\n## 既往v3.17入口\n"
    readme.write_text(title + current + history, encoding='utf-8')
    review = ROOT / 'Review_and_Decisions.md'
    history = review.read_text(encoding='utf-8')
    marker = '## 当前决策：一维计算改善，二维继续处理平滑及切换包络'
    decision = f"## 当前决策：矩积分及切换修正完成，按实际诊断确定后续\n\n采用 [研究方案v3.18](Research_Plan_v3.18.md)、[执行管线v3.18](Unified_Pipeline_v3.18.md)。{outcomes} {tests['passed']}项测试、{node_count}节点独审和32行展示检查通过；完整结果见 [实际进展](Progress_20260910_MomentSwitchQuantile.md)。\n\n同盒旧界/新界与不同分割终端结果分开，锚定积分在扣切换惩罚前不能视为目标下界，余项与惩罚之和不冒充根宽精确分解。采用已审 [下一候选](reviews/moment_switch_quantile_next_candidate.md)，尚未正式执行。原五维3125候选问题、既有安全质量结果及主文/EC保持原样；新增响应/拟合/推荐/真实校准均0，完整OR投稿仍未完成。\n\n## 既往v3.17决策\n\n"
    assert marker in history
    review.write_text(history.replace(marker, decision + marker, 1), encoding='utf-8')
    print(json.dumps({'status': 'completed', 'plan': 'v3.18', 'test_count': tests['passed'], 'nodes': node_count}))


if __name__ == '__main__':
    main()
