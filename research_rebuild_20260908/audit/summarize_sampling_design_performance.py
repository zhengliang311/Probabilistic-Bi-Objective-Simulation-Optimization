"""Render the complete paired comparison without changing any observations."""
from fractions import Fraction as F
import argparse
import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
METHODS = ('existing_fixed_order', 'greedy_information_order')
LABELS = {METHODS[0]:'原固定序列', METHODS[1]:'信息贪心序列'}
RHOS = ('1/2','4/5','9/10','1')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def render(summary):
    cells = summary['cells']
    primary = summary['primary_rho_09_tests']
    if (summary['status'] != 'completed' or len(cells) != 18 or len(primary) != 9
            or len(summary['paired_method_comparisons']) != 36
            or len(summary['paired_budget_comparisons']) != 48):
        raise ValueError('Complete prescribed comparison required')
    better = sum(t['greedy_improvement_significant'] for t in primary)
    worse = sum(t['greedy_deterioration_significant'] for t in primary)
    lines = ['# 固定采样设计与安全推荐质量：完整新观测比较', '',
        '本文件为研究与复现报告，不是投稿稿件。所有条件按事先固定的规则报告。', '',
        f'九项主要比较中，信息贪心序列有{better}项经Holm校正后显著提高rho=0.9质量标准下的安全推荐成功率，'
        f'有{worse}项显著降低，其余{9-better-worse}项未拒绝两方法成功概率相等。'
        '未拒绝不等于证明等效；显著改善也不等于绝对成功率足够。', '',
        '五维各五值，共3125候选设计；六个未知均值系数和未知方差倍率，相对异方差函数已知。'
        '两条固定采样序列使用相同联合似然推断、参数范围、容量3和数值精度。'
        '三个真实参数情形各64个新噪声重复，预算N=60、240、960。', '',
        '各决策水平的公开采样分配见下图。每行是同一批N个观测在一个决策维度上的边际计数，'
        '不能把五行相加作为新增观测数；图中没有使用本轮响应或性能结果。', '',
        '![各预算和决策维度的固定采样分配](../sampling_design_performance_setup/sampling_allocations.png)', '',
        '成功要求推荐非空、整组真实可行且可行超体积达到指定比例的最优值。'
        '三种情形的最优可行超体积为5367/10000、16749/40000、11041/32000。', '',
        '## 主要九项比较', '',
        '下表均为rho=0.9；两个独有成功计数来自同一情形/预算的64个方法对。'
        '双侧精确条件McNemar检验以九项Holm校正共同控制族错误率0.05。'
        '判定使用Fraction精确p值；下表小数仅供展示，全部精确p值见checked_summary.json。', '',
        '| 情形 | N | 仅新序列成功 | 仅原序列成功 | 原始p | Holm调整p | 判定 |',
        '|---:|---:|---:|---:|---:|---:|---|']
    for t in primary:
        decision = '新序列显著提高' if t['greedy_improvement_significant'] else (
            '新序列显著降低' if t['greedy_deterioration_significant'] else '未拒绝相等')
        lines.append(f"| {t['world_index']+1} | {t['budget']} | {t['greedy_only_success']} | "
                     f"{t['existing_only_success']} | {t['p_two_sided']:.6g} | {t['holm_adjusted_p']:.6g} | {decision} |")
    lines += ['', '## 所有方法、预算和质量水平', '',
        '下表次数均以64为分母。四个质量比例按0.5、0.8、0.9、1.0列出；后三类数值状态与全部二项区间见下表及checked_summary.json。'
        '均值可行超体积比例只计算推荐中真实可行点的超体积，因此须结合不安全推荐数一起解释。', '',
        '| 情形 | N | 方法 | 50%成功 | 80%成功 | 90%成功 | 100%成功 | 空推荐 | 不安全推荐 | 平均可行HV/H0 |',
        '|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|']
    for c in cells:
        counts = ' | '.join(str(c['success'][r]['count']) for r in RHOS)
        lines.append(f"| {c['world_index']+1} | {c['budget']} | {LABELS[c['method']]} | {counts} | "
                     f"{c['empty']['count']} | {c['unsafe']['count']} | {c['mean_relative_hypervolume']:.6f} |")
    lines += ['', '每个成功率、不安全率和空推荐率的95% Clopper–Pearson区间均保留于机器可读完整汇总；'
        '这些是逐条件描述性区间，不是覆盖整张表的同时区间。', '',
        '## 数值状态', '',
        '| 情形 | N | 方法 | 空参数交集 | 整体数值弃权 | 歧义候选弃权 | 未收敛候选 | 缺有限下界 | 实际风险格点 | 可靠点评价 |',
        '|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|']
    for c in cells:
        keys = ('empty_parameter_intersection_count','numerical_abstention_count',
                'ambiguous_numeric_designs_abstained','nonconverged_design_count_total',
                'missing_finite_lower_count_total','complete_risk_grid_design_count_total','reliable_point_evaluations_total')
        lines.append(f"| {c['world_index']+1} | {c['budget']} | {LABELS[c['method']]} | "+
                     ' | '.join(str(c[k]) for k in keys)+' |')
    lines += ['', '未达到优化容差不自动等于错误接受；推荐安全性使用有效风险上界，实际不收敛条目的符号、接受关系和审计结果需一起解释。'
        '合法空参数交集或整体数值弃权可没有风险网格，不能虚报它们已评价3125个候选。', '',
        '## 完整方法配对', '',
        '| 情形 | N | rho | 双成功 | 仅新成功 | 仅原成功 | 双失败 | 成功率差(新−原) |',
        '|---:|---:|---:|---:|---:|---:|---:|---:|']
    for p in summary['paired_method_comparisons']:
        lines.append(f"| {p['world_index']+1} | {p['budget']} | {float(F(p['rho'])):g} | {p['both_success']} | "
            f"{p['greedy_only_success']} | {p['existing_only_success']} | {p['both_failure']} | {p['paired_difference']:.6f} |")
    lines += ['', '## 完整嵌套预算配对', '',
        '| 情形 | 方法 | 预算变化 | rho | 改善次数 | 变差次数 | 相同次数 |',
        '|---:|---|---|---:|---:|---:|---:|']
    for p in summary['paired_budget_comparisons']:
        lines.append(f"| {p['world_index']+1} | {LABELS[p['method']]} | {p['low_budget']}→{p['high_budget']} | "
            f"{float(F(p['rho'])):g} | {p['improved']} | {p['worsened']} | {p['same']} |")
    lines += ['', '## 样本成本和计算', '',
        f"新增标量响应{summary['new_scalar_responses']}；新增推荐{summary['new_recommendations']}；"
        f"增量统计观测使用{summary['new_statistics_updates']}；完整前缀读取{summary['view_response_reads']}，"
        f"其中重复预算引用{summary['repeated_budget_view_reads']}。没有额外终端独立复验样本。", '',
        '三个预算下的累计并集成本分别为23040、88896、312384，不相加。'
        '同一候选跨方法共享响应；每方法只用自己的当前前缀。保存潜在标准正态创新用于记录核验，不构成第二份仿真响应。', '',
        '各情形执行主体秒数：'+', '.join(f'{x:.3f}' for x in summary['world_body_seconds'])+'。'
        f"最早开始到最后结束的观测跨度{summary['observed_execution_span_seconds']:.3f}秒；"
        f"逐推荐推断耗时之和{summary['inference_seconds_sum']:.3f}秒。并发部分重叠，耗时之和不是实际等待时间。", '',
        '## 解释范围', '',
        '固定预算置信域的理想模型安全误差与Monte Carlo比较的检验错误率是不同概念。'
        '192个情形/重复身份是不同随机流身份，方法和嵌套预算并非更多独立重复。'
        'PCG64的有限精度实现不构成理想独立Gaussian随机源的数学证明。', '',
        '本轮以新噪声检验此前开发面板上的两条已选定序列。结果不支持对未知异方差形状、非线性模型、'
        '随机多目标或工程应用的一般化断言。平均预测方差改善不替代最终决策质量证据。'
        '全部不利结果保留，完整Operations Research投稿目标尚未达到。', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT/'outputs/sampling_design_performance')
    parser.add_argument('--audit', type=Path, default=ROOT/'reviews/sampling_design_performance_output_independent_audit.json')
    parser.add_argument('--output', type=Path, default=ROOT/'outputs/sampling_design_performance_summary')
    args = parser.parse_args()
    source, output = args.source.resolve(), args.output.resolve()
    if not source.is_relative_to(ROOT) or not output.is_relative_to(ROOT) or output.exists():
        raise ValueError('Use an existing source and a new report directory inside research root')
    completion, audit = read(source/'complete.json'), read(args.audit)
    if completion['status'] != 'completed' or audit['status'] != 'passed':
        raise ValueError('Complete study and passed independent audit required')
    for name in ('results','summary'):
        if sha(source/(name+'.json')) != completion[name+'_sha256'] or sha(source/(name+'.json')) != audit[name+'_sha256']:
            raise ValueError('Report inputs differ from the independent completed audit')
    summary = read(source/'summary.json')
    text = render(summary)
    setup = ROOT/'outputs/sampling_design_performance_setup'
    allocation = read(setup/'allocation_counts.json')
    for name, digest in allocation['input_hashes'].items():
        if sha(source/name) != digest:
            raise ValueError('Public allocation figure belongs to a different prepared input')
    for name, digest in allocation['figure_sha256'].items():
        if sha(setup/name) != digest:
            raise ValueError('Public allocation figure changed')
    output.mkdir(parents=True, exist_ok=False)
    (output/'REPORT.md').write_text(text, encoding='utf-8')
    shutil.copyfile(source/'summary.json', output/'checked_summary.json')
    shutil.copyfile(__file__, output/'summary_source.py')
    provenance = {'source_directory':source.relative_to(ROOT).as_posix(),
        'report_sha256':sha(output/'REPORT.md'), 'summary_sha256':sha(output/'checked_summary.json'),
        'results_sha256':sha(source/'results.json'), 'audit_sha256':sha(args.audit),
        'summary_source_sha256':sha(__file__), 'new_simulator_calls':0,
        'new_recommendations':0,'scope':'Read-only reporting of the complete independently audited experiment.'}
    provenance['public_allocation_counts_sha256'] = sha(setup/'allocation_counts.json')
    provenance['public_allocation_figure_hashes'] = allocation['figure_sha256']
    (output/'provenance.json').write_text(json.dumps(provenance, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(provenance, ensure_ascii=False))


if __name__ == '__main__':
    main()
