"""Record reviewed results and the next bounded scientific task, without new integrals."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def new(path, content):
    with (ROOT / path).open('x', encoding='utf-8') as handle:
        handle.write(content)


def main():
    for name in ('reviews/second_order_quantile_output_independent_audit.json',
                 'reviews/second_order_quantile_report_check.json',
                 'reviews/second_order_quantile_next_candidate_check.json'):
        assert json.loads((ROOT / name).read_text(encoding='utf-8'))['status'].startswith('passed')
    image = ROOT / 'outputs/second_order_quantile_summary/precision_comparison.png'
    qa = {
        'status': 'passed', 'checked_at_utc': datetime.now(timezone.utc).isoformat(),
        'image_sha256': hashlib.sha256(image.read_bytes()).hexdigest(),
        'image_dimensions': [1980, 1350],
        'method': 'Root visually inspected the rendered PNG through view_image; independent data checker separately verified all plot sources.',
        'checks': ['Four panels and legends readable; no clipping or overlap',
                   'Both full-domain maximum-width histories shown with logarithmic scale and 1e-4 target',
                   'Old and new probabilities shown for all five fixed c values in each geometry',
                   'Different precision outcomes visible; p2 not depicted as attaining target'],
        'new_integral_evaluations': 0,
    }
    new('audit/second_order_quantile_visual_qa.json', json.dumps(qa, ensure_ascii=False, indent=2) + '\n')
    progress = """# 活动分支二阶积分界：实际进展与下一任务

2026-09-10。内部研究及复现档案，采用研究方案与统一执行管线 v3.17。

本轮预定计算与完整核查已经完成：一维达到精度要求且计算时间显著下降；二维五项均改善，但仍未达到内部概率宽 1e-4。完整 Operations Research 投稿目标尚未完成。

## 固定对象与实际结果

两个公开合成例均有一个控制变量 t、九个候选水平；p=1/2 表示未知均值系数个数及 Gaussian 积分维数。原问题仍为五个控制变量、每维五值、3125 个候选设计，以及六个未知均值系数。本轮验证的是可靠概率积分构件，不是原问题推荐性能。

| 积分维数 | 旧 / 新计算秒数 | 旧 / 新计算叶数 | 旧 / 新最大内部宽 | 本轮精度结论 |
|---|---:|---:|---:|---|
| p=1 | 111.118490 / 1.606212 | 11162 / 116 | 9.999848e-5 / 9.963958e-5 | 五项均达标 |
| p=2 | 120.049048 / 120.045705 | 5477 / 1492 | 0.021685075 / 0.002944580 | 五项均未达标 |

同两几何、同五个 c=0,2,4,8,c₀、同每例 120 秒及 65536 当前计算叶上限；准备时间计入计算预算。二维实际计算半域，1492 叶代表原域 2984 个对称区域，表内概率宽均已还原完整域。一次原子拆分在截止前启动、结束时超出 0.045705 秒，完整保留，未额外重跑。

一维实际达标时间由约 111.12 秒降至 1.61 秒；这是本机各一次运行的描述，尚无重复测速。二维最大宽缩小约 7.36 倍，但仍约为目标的 29.45 倍；旧方法未达标，不能把两个截止时间当成达到同精度的速度比较。新方法同时含分支化简、对称折叠和二阶展开，不能单独归因于某一个公式。

全部十项概率见 [完整比较报告](outputs/second_order_quantile_summary/REPORT.md)。一维 c=8 和 c₀ 因共享树更早停止，最终宽度反而略大于旧值，但两项仍在目标内；不能宣称十项全部缩窄或新旧区间必然嵌套。二维全部五项缩窄。两个几何仍有 F(4)<0.95<F(8)；因此固定 c=8 的共同覆盖可认证，临界值只保留粗区间 (4,8]，本轮没有执行紧分位数搜索。

解析 c₀ 分别为 8.805644128564 和 8.928454763601，其解析共同覆盖下界为 0.950625。该解析下界未注入积分结果。截断尾上界约为 1.9732e-9 和 3.9464e-9；当前主要精度缺口来自截断域内的区间宽度。

## 验证与成本

新增二阶核保留旧有效范围，与带符号 Gaussian 中心矩及已证明的 Taylor 余项取交；活动分支必须在全盒上可靠证明，分支未定保留范围界。负自变量采用常数延拓，跨零及驻点的导数上界保持有效。源、推导和测试的实际记录见 [理论契约](reviews/second_order_quantile_theory_contract.md)、[实现独审](reviews/second_order_quantile_implementation_independent_review.md)。

- 完整测试实际通过 1009 项，耗时 147.974150 秒。最初合成测试误要求平坦区域严格收紧，修正为可靠非增；失败记录与由日志反向重建的初始测试文本如实区分并保留。
- 每个几何正式执行一次，两例含序列化至返回共 129.265403 秒；准备分别约 0.111570 / 0.103312 秒。最终叶诊断、状态转换及文件写入另存成本，不当作零成本。
- 独立完整复核耗时 112.401269 秒：3214 节点、1608 叶、1606 拆分、16070 条条件记录、200 条分位 CDF 记录及全部 10 组分支诊断一致。未决审查项为 0，与算法合法保留的未证活动叶不是同一概念。
- 独审中的树、交集、分支区间、折叠、余项代数和计数采用精确有理核对；特殊函数、真实方向和矩另以 90 位精度作独立数值包含检查。后者不冒充第二套完整向外算术证明。
- 旧七项双阶高精度参考直接用于一致性核对；三项未完成状态保留，没有追加参考积分。两阶差不替代严格误差界。
- 比较报告 22 行数值表、40 个端点、8040 个最终叶条件记录、18247 个新旧图源点核验通过；PNG 已视觉检查。

新增仿真响应、旧响应数值解析、统计拟合、推荐、性能评价、真实域校准及随机数调用均为 0。此前全域预算研究的 600000 个响应和 90% 安全质量成功 16/64、16/64、5/64 保持原结论，不被本轮积分改善改写。

## 为什么下一项同时处理矩余项与分支切换

二维 c=0 的已证活动叶最终宽之和约 0.00182624，未证活动叶约 0.00111834；其余四项未证活动叶占比更大。这是最终区间宽度的分组和，不能称为单独 Taylor 余项的精确分解。

保持当前分割、内部原生区间与未证活动叶固定，只收紧活动叶时，根宽至少为 max(0,当前根宽−活动叶宽之和)。当前二维五项下界均大于 1e-4。这给出下一改进方向的依据，但不是允许改变分割或内部界后的普遍计算下界。

采纳唯一下一项 [Gaussian 矩积分包络及分支切换修正](reviews/second_order_quantile_next_candidate.md)。用未归一化精确矩恒等式可靠计算 bᵀJb，替换最坏盒位移平方乘概率质量的余项；未证活动盒采用锚定仿射分支，借助导数上界与仿射差正部矩控制切换惩罚，仍与旧有效界取交。候选证明及已存算术已核对，尚未实现或执行下一轮正式积分。

下一步先实现并独立验证非对称盒、带符号交叉矩、尾部抵消、跨零、并列及切换分支等局部情形，再按同两几何、同五 c 和同资源各执行一次。全部结果与不利项保留。此方案只保证可靠性设计，不保证收紧幅度、时间改善或达标。低维可行性、原六维扩展、紧临界值与实际安全质量收益仍需分别验证。

## 文件与投稿边界

当前 [研究方案](Research_Plan_v3.17.md) 与 [执行管线](Unified_Pipeline_v3.17.md) 已追加实际结果及下一任务；[独审记录](reviews/second_order_quantile_output_independent_audit.json)、[展示检查](reviews/second_order_quantile_report_check.json)、[最终完整性验收](audit/second_order_quantile_delivery_validation.json) 对应本轮内容。

原 ZIP 的 Theory_Notes 与 References 继续作为已审适用性材料：此处固定 Gaussian 模型及固定样本量结论不能写成自适应任意时刻保证。主文与电子补充材料保持原稿；尚未将当前低维开发结果纳入最终投稿论证。版本、执行记录及内部项目用语仅留复现档案，一般 N1–N3 与完整 Operations Research 目标仍未完成。

新交付路径为 deliverables/OR_Research_Continuation_SecondOrderQuantile_20260910.zip；归档命令及最终状态见执行管线与校验记录，旧交付和原 ZIP 保留。
"""
    new('Progress_20260910_SecondOrderQuantile.md', progress)
    plan_append = """

## 本轮实际完成结果与后续

前述“执行前状态”是当时记录。现在两几何各一次正式计算及完整复核已完成：1009 项测试、全部 3214 节点和 16070 条条件记录独审、22 行报告及图源检查通过。p1 用 1.606212 秒和 116 叶达到全部内部宽 1e-4；p2 用 120.045705 秒和 1492 半域叶，最大完整域内部宽 0.002944580，五项仍未达标。详见 [实际进展](Progress_20260910_SecondOrderQuantile.md)。

采纳下一项 [Gaussian 矩积分包络及分支切换修正](reviews/second_order_quantile_next_candidate.md)：以可靠二阶矩改善余项，并对未证活动盒增加锚定线切换修正。候选数学与已存算术已核对，下一实现及正式积分尚未执行。仍先局部正确性，再同两几何和同资源比较。主文/EC及原3125域性能结论未改；整体投稿仍未就绪。
"""
    pipe_append = """

## 实际完成记录与可复现入口

上述“尚未执行”是执行前记录。本轮已完成两例各一次正式积分及完整核验；结果见 [实际进展](Progress_20260910_SecondOrderQuantile.md)。以下命令记录用途，各输出拒绝覆盖既有结果，不应直接重跑正式计算：

```powershell
D:/miniconda3/python.exe -X utf8 audit/run_second_order_quantile_tests.py
D:/miniconda3/python.exe -X utf8 -m research_v3.run_second_order_quantile
D:/miniconda3/python.exe -X utf8 reviews/audit_second_order_quantile.py --mode full --source outputs/second_order_quantile_feasibility --output reviews/second_order_quantile_output_independent_audit.json
D:/miniconda3/python.exe -X utf8 audit/summarize_second_order_quantile.py
D:/miniconda3/python.exe -X utf8 reviews/check_second_order_quantile_report.py
D:/miniconda3/python.exe -X utf8 audit/finalize_second_order_quantile_documents.py
D:/miniconda3/python.exe -X utf8 audit/validate_second_order_quantile_delivery.py
D:/miniconda3/python.exe -X utf8 build_delivery.py --output deliverables/OR_Research_Continuation_SecondOrderQuantile_20260910.zip
```

完整测试1009通过；独审全部3214节点/16070条件记录、展示22行/18247曲线点通过。p1达标、p2未达标，七项旧完整参考与三项未完成参考原样保留。最终验收重新核对5660个旧文件（仅两入口文件更新）、原ZIP、旧交付和原投稿Git；交付器逐条读回并核对ZIP内内容摘要。

下一任务采用 [矩积分及切换修正候选](reviews/second_order_quantile_next_candidate.md)，先实现局部接口、完成独立数学与必要测试，再同几何同资源各执行一次。下一项尚未运行；不追加旧参考积分、不直接扩为六维、不生成新仿真响应。
"""
    for path, content in (('Research_Plan_v3.17.md', plan_append), ('Unified_Pipeline_v3.17.md', pipe_append)):
        with (ROOT / path).open('a', encoding='utf-8') as handle:
            handle.write(content)
    readme = ROOT / 'README.md'
    old = readme.read_text(encoding='utf-8')
    title, rest = old.split('\n', 1)
    current = """

**当前入口：** [实际进展](Progress_20260910_SecondOrderQuantile.md)、[研究方案v3.17](Research_Plan_v3.17.md)、[统一执行管线v3.17](Unified_Pipeline_v3.17.md)、[完整比较报告](outputs/second_order_quantile_summary/REPORT.md)。活动分支二阶积分界已实现并完成两例各一次正式计算，1009项测试、3214节点独审与22行报告核验通过。

p1用1.606212秒、116叶达到内部概率宽1e-4；p2用120.045705秒、1492半域叶，最大完整域内部宽从约0.0216851降至0.00294458，但五项仍未达精度目标。一维c=8/c₀两项宽度略大于旧值，不能说全部十项缩窄。新旧各一次墙钟描述不等于重复测速，两例仍有F(4)<0.95<F(8)。

下一项为已给出证明的 [Gaussian矩积分包络及分支切换修正](reviews/second_order_quantile_next_candidate.md)，尚未实现或执行。两个合成例各一个控制变量、九水平；原五维各五值、3125设计与六个未知均值系数不变。本轮新增响应/拟合/推荐/真实域校准均为0，旧参考七完成三未完成状态保留；主文/EC未改，整体OR投稿仍未就绪。

## 既往v3.16入口
"""
    readme.write_text(title + current + rest, encoding='utf-8')
    review = ROOT / 'Review_and_Decisions.md'
    old = review.read_text(encoding='utf-8')
    marker = '## 当前决策：低维覆盖可认证，继续改进局部积分界'
    decision = """## 当前决策：一维计算改善，二维继续处理平滑及切换包络

采用 [研究方案v3.17](Research_Plan_v3.17.md) 和 [执行管线v3.17](Unified_Pipeline_v3.17.md)。二阶核及同两几何正式计算完成，1009项测试、全部3214节点/16070条件记录独审与22行报告检查通过。p1达标时间由111.118490秒降至1.606212秒；p2最大宽由0.021685075降至0.002944580，120.045705秒退出后五项仍未达1e-4。详见 [完整进展](Progress_20260910_SecondOrderQuantile.md)。

新方案同时改变分支化简、折叠和局部界，不能单独归因某公式；一次测速不证明普遍速度倍数，一维两项宽度略增也完整保留。二维活动叶最终宽和与未证活动叶宽均有实质贡献；只收紧当前活动叶，在固定分割和其余原生区间条件下，五项仍不可能达标。这是受限数值诊断，不是任意新分割或全局算法下界。

采纳下一项 [Gaussian矩积分与锚定分支切换修正](reviews/second_order_quantile_next_candidate.md)，用同一组未归一化矩同时改善平滑余项和未证活动盒。候选推导及已存算术已核对，下一实现和正式积分尚未执行；不预设达标。固定c=8共同覆盖可认证、内部精度、紧分位数、原六维扩展与高质量推荐分别解释。两个公开例各一变量九水平，原五维3125设计问题未改；新增响应/拟合/推荐/真实校准均0，主文/EC与一般N1–N3状态不变，完整OR投稿未完成。

## 既往v3.16决策

"""
    assert marker in old
    review.write_text(old.replace(marker, decision + marker, 1), encoding='utf-8')
    print(json.dumps({'status': 'completed', 'new_progress': 'Progress_20260910_SecondOrderQuantile.md',
                      'visual_qa': 'passed', 'current_plan': 'v3.17'}))


if __name__ == '__main__':
    main()
