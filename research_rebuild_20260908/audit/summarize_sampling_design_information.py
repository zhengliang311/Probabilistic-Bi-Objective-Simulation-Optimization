"""Present independently checked public sampling-design information tables.

No response, random generator, design selector, matrix inverse or determinant
computation is invoked. In particular, the arithmetic mean of pointwise ratios
is neither evaluated nor displayed; only the ratio of the two h means is used.
"""
from __future__ import annotations

import argparse
from fractions import Fraction as F
import hashlib
import json
from math import isqrt
import os
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
BUDGETS = (60, 240, 960)
METHODS = ('existing_fixed_order', 'greedy_information_order')
LABELS = dict(zip(METHODS, ('原有固定顺序', '确定性贪心信息顺序')))


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def save(path, value):
    with Path(path).open('x', encoding='utf-8') as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write('\n')


def sha(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def inside(root, value):
    root = Path(root).resolve()
    value = Path(value)
    path = (value if value.is_absolute() else root / value).resolve()
    if not path.is_relative_to(root):
        raise ValueError('Path escapes the declared research directory')
    return path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def decimal_integer(value, places=6):
    sign = '-' if value < 0 else ''
    whole, part = divmod(abs(value), 10**places)
    return f'{sign}{whole}.{part:0{places}d}'


def decimal_upper(value, places=6):
    value = F(value)
    scaled = -((-value.numerator * 10**places) // value.denominator)
    return decimal_integer(scaled, places)


def sqrt_decimal_enclosure(value, places=6):
    """Exact isqrt brackets; no floating square root or arbitrary epsilon."""
    value = F(value)
    if value < 0 or type(places) is not int or not 0 <= places <= 20:
        raise ValueError('Use a nonnegative rational and zero-to-twenty decimal places')
    scale = 10**places
    integer = isqrt(value.numerator * scale**2 // value.denominator)
    upper = integer if integer**2 * value.denominator == value.numerator * scale**2 else integer + 1
    return {'lower': decimal_integer(integer, places), 'upper': decimal_integer(upper, places),
            'lower_exact': str(F(integer, scale)), 'upper_exact': str(F(upper, scale)),
            'squared_value_exact': str(value), 'arithmetic': 'exact_integer_square_comparison'}


def verify(source, audit_path):
    """Bind recovered tables to the completed audit and preserved execution."""
    audit = load(audit_path)
    require(audit['status'] == 'passed' and audit['audit_mode'] == 'recovery-full'
            and audit['selection_steps_checked'] == 954
            and audit['candidate_scores_independently_recomputed'] == 2520945
            and audit['rows_checked'] == 6 and audit['full_h_entries_checked'] == 18750
            and audit['full_ell_entries_checked'] == 18750
            and audit['cross_method_principal_minors_checked'] == 189,
            'Require the completed exact full audit of all prescribed work')
    hashes = {'full_audit': sha(audit_path)}
    for name in ('results.json', 'summary.json'):
        hashes[name] = sha(source / name)
        require(hashes[name] == audit[name.replace('.json', '_sha256')], 'Recovered result changed: ' + name)
    summary = load(source / 'summary.json')
    original = inside(ROOT, summary['source_directory'])
    if 'recovery_directory' in audit:
        require(inside(ROOT, audit['recovery_directory']) == source, 'Audit refers to a different recovered result')
    if 'source_directory' in audit:
        require(inside(ROOT, audit['source_directory']) == original, 'Audit refers to a different original execution')
    ready, original_ready = load(source / 'ready.json'), load(original / 'ready.json')
    require(sha(source / 'ready.json') == audit['prepared_ready_sha256']
            and sha(original / 'ready.json') == audit['original_prepared_ready_sha256'], 'Preparation identity differs')
    require(sha(original / 'failure.json') == audit['retained_failure_sha256'], 'Preserved failure changed')
    for name, digest in original_ready['new_source_hashes'].items():
        require(sha(inside(original / 'source_snapshot', name)) == digest, 'Original executed source changed: ' + name)
    for name, digest in original_ready['input_hashes'].items():
        require(sha(inside(original, name)) == digest, 'Original prepared public input changed: ' + name)
    # Recovery-specific source/input fields are authenticated before rendering.
    for name, digest in ready['new_source_hashes'].items():
        require(sha(inside(source / 'source_snapshot', name)) == digest, 'Recovery source changed: ' + name)
    for name, digest in ready['input_hashes'].items():
        require(sha(inside(source, name)) == digest, 'Recovery prepared input changed: ' + name)
    require(set(ready['input_hashes']) == {'protocol.json'}, 'Unexpected recovery prepared-input inventory')
    for name, digest in ready['inherited_hashes'].items():
        require(sha(inside(ROOT, name)) == digest, 'Inherited original source or result changed: ' + name)
    recovery_protocol = load(source / 'protocol.json')
    require(recovery_protocol['new_source_hashes'] == ready['new_source_hashes']
            and recovery_protocol['inherited_hashes'] == ready['inherited_hashes']
            and inside(ROOT, recovery_protocol['source_directory']) == original,
            'Recovery source inventory disagrees with preparation')
    auditor_path = ROOT / 'reviews/audit_sampling_design_information.py'
    require(sha(auditor_path) == audit['audit_source_sha256'], 'Full audit source identity changed')
    result_index = load(source / 'results.json')
    failure = load(original / 'failure.json')
    original_protocol = load(original / 'protocol.json')
    require(tuple(original_protocol['budgets']) == BUDGETS and tuple(original_protocol['methods']) == METHODS
            and original_protocol['initial_keys'] == [0, 4, 20, 100, 500, 2500]
            and original_protocol['expected_candidate_scores'] == 2520945
            and original_protocol['design_count'] == 3125 and original_protocol['mean_parameter_count'] == 6,
            'The prescribed public problem or fixed work changed')
    require(failure['counts']['steps_completed'] == 954 and failure['counts']['rows_completed'] == 6
            and failure['counts']['comparisons_completed'] == 0, 'Original incomplete execution was relabeled')
    expected_counts = {'initial_design_keys': 6, 'steps_completed': 954, 'selection_records_saved': 954,
                       'candidate_scores_evaluated': 2520945, 'rows_completed': 6, 'comparisons_completed': 3,
                       'response_values_parsed': 0, 'new_simulator_calls': 0, 'new_fits': 0, 'new_recommendations': 0}
    expected_new_counts = {'steps_completed': 0, 'candidate_scores_evaluated': 0, 'matrix_rows_computed': 0,
                           'comparisons_completed': 3, 'response_values_parsed': 0, 'new_simulator_calls': 0,
                           'new_fits': 0, 'new_recommendations': 0}
    require(summary['status'] == 'complete_public_information_diagnostic'
            and summary['counts'] == expected_counts and summary['new_counts'] == expected_new_counts
            and tuple(summary['budgets']) == BUDGETS and tuple(summary['methods']) == METHODS
            and summary['rows'] == result_index, 'Incomplete cumulative or recovery-only work')
    require(summary['original_failure_sha256'] == audit['retained_failure_sha256']
            and summary['selected_order_sha256'] == sha(original / 'selected_order.json')
            and summary['selection_steps_sha256'] == audit['selection_steps_sha256']
            == sha(original / 'selection_steps.jsonl'), 'Preserved selected sequence identity differs')
    rows = []
    for method in METHODS:
        for n in BUDGETS:
            name = f'rows/{method}_n{n}.json'
            require(sha(original / name) == audit['row_hashes'][name], 'An audited original matrix row changed')
            row = load(original / name)
            require(row['method'] == method and row['budget'] == n and row['rank_exact'] == 6
                    and row['unique_key_count'] == n and len(set(row['sampling_keys'])) == n
                    and len(row['h_exact']) == len(row['ell_exact']) == 3125
                    and F(row['hat_trace_exact']) == 6 and F(row['in_sample_mean_hat_exact']) == F(6, n)
                    and F(row['variance_multiplier_estimator_squared_cv_exact']) == F(2, n - 6),
                    'A saved full-domain matrix diagnostic is incomplete')
            row['source_path'] = str(original / name)
            row['variance_multiplier_cv_interval'] = sqrt_decimal_enclosure(F(2, n - 6))
            rows.append(row)
            hashes['original/' + name] = audit['row_hashes'][name]
    comparisons = []
    for n in BUDGETS:
        name = f'comparisons/n{n}.json'
        require(sha(source / name) == audit['comparison_hashes'][name], 'An audited covariance comparison changed')
        row = load(source / name)
        require(row['budget'] == n and len(row['h_pointwise_new_over_old_exact']) == 3125
                and len(row['principal_minors']) == 63
                and sum(row[f'h_{v}_count'] for v in ('decreased', 'equal', 'increased')) == 3125,
                'Missing pointwise ratios or principal-minor comparison')
        require({m['mask'] for m in row['principal_minors']} == set(range(1, 64)), 'Missing nonleading principal minor')
        negative = sum(F(m['determinant_exact']) < 0 for m in row['principal_minors'])
        require(row['covariance_difference_psd'] == (negative == 0), 'PSD label contradicts the saved exact minors')
        row['negative_principal_minor_count'] = negative
        row['source_path'] = str(source / name)
        comparisons.append(row)
        hashes[name] = audit['comparison_hashes'][name]
    require(len(result_index) == 6 and [(r['method'], r['budget']) for r in result_index]
            == [(m, n) for m in METHODS for n in BUDGETS], 'The recovered six-row index is incomplete')
    for row in result_index:
        name = f"rows/{row['method']}_n{row['budget']}.json"
        require(row['path'] == name and row['sha256'] == audit['row_hashes'][name], 'Original row index identity differs')
    require([r['budget'] for r in summary['comparisons']] == list(BUDGETS), 'Missing comparison index')
    for row in summary['comparisons']:
        name = f"comparisons/n{row['budget']}.json"
        require(row['path'] == name and row['sha256'] == audit['comparison_hashes'][name], 'Recovered comparison index differs')
    for name, path in (('original_ready', original / 'ready.json'), ('ready', source / 'ready.json'),
                       ('original_failure', original / 'failure.json'), ('original_protocol', original / 'protocol.json')):
        hashes[name] = sha(path)
    return {'summary': summary, 'rows': rows, 'comparisons': comparisons, 'audit': audit,
            'audit_path': str(audit_path), 'original': original, 'failure': failure,
            'original_ready': original_ready, 'ready': ready, 'input_hashes': hashes}


def relative_link(path, output, label):
    relative = Path(os.path.relpath(path, output)).as_posix()
    return f'[{label}]({relative})'


def report(data, output):
    rows = data['rows']; comparisons = data['comparisons']; summary = data['summary']
    lines = ['# 固定预算下的公开采样设计信息诊断', '',
        '本轮只比较原有唯一固定顺序与一条预先指定的确定性贪心顺序。五个离散控制各五值，共3125个设计，六个均值系数及共同方差倍率仍未知；正的相对尺度公开。目标值、真实系数、响应、保存估计和成功结果均不参与选择。', '',
        'N=60、240、960分别占全部设计的1.92%、7.68%、30.72%。初始六个设计(0,4,20,100,500,2500)计入预算；954次新增选择完整评分2,520,945个未选候选，精确并列取最小整数键，无重复。六行是两条确定顺序的矩阵结果，不是64次随机设计重复，没有Monte Carlo标准误、置信区间或CP区间。', '',
        '## 实际执行与结果保存', '',
        f"原执行完成954步及六行诊断，在首次比较中，额外计算的逐点比算术均值因精确分数转字符串长度限制失败；当时已保存比较0条，原记录及失败保留。原执行体耗时{data['failure']['execution_body_seconds']:.6f}秒。后续只读取这六行完成预定三组比较，不重新选择、拟合或生成响应；去掉候选规格未要求的mean(pointwise ratios)，保留全部逐点比及mean(h_new)/mean(h_old)。", '',
        '恢复阶段实际时间与执行计数见下列完整保存字段；没有把部分失败运行写为一次成功执行：', '', '```json',
        json.dumps({k: v for k, v in summary.items() if ('seconds' in k or 'counts' in k or 'status' == k)},
                   ensure_ascii=False, indent=2), '```', '',
        f"完整独立检查通过：954步、2,520,945次候选评分、18,750条h、18,750条ell及三组189个主子式。该独立检查总耗时{data['audit']['elapsed_seconds']:.6f}秒，属于审查计算，不是新增样本。", '',
        '## 完整六行信息量', '',
        'h(x)=φ(x)ᵀM⁻¹φ(x)是物理均值预测方差除以v；ell(x)=h(x)/s(x)²是白化方向的信息量。下表标量由精确有理数向上显示六位，完整精确数组与矩阵见每行链接。行列式只引用原JSON中的determinant_exact，以免抄写长整数改变精度。', '',
        '| 顺序 | N | h最小/均值/最大 | ell最小/均值/最大 | M00 | 精确det(M)、矩阵及数组 |',
        '|---|---:|---|---|---:|---|']
    for row in rows:
        h = '/'.join(decimal_upper(row['h_statistics'][f'{s}_exact']) for s in ('minimum', 'mean', 'maximum'))
        ell = '/'.join(decimal_upper(row['ell_statistics'][f'{s}_exact']) for s in ('minimum', 'mean', 'maximum'))
        link = relative_link(row['source_path'], output, '精确原记录')
        lines.append(f"| {LABELS[row['method']]} | {row['budget']} | {h} | {ell} | {decimal_upper(row['M00_exact'])} | {link} |")
    lines += ['', '| 顺序 | N | 全部h最大键 | 全部ell最大键 | 已选ell之和 | 已选ell均值6/N | 所选尺度范围 |',
              '|---|---:|---|---|---:|---|---|']
    for row in rows:
        lines.append(f"| {LABELS[row['method']]} | {row['budget']} | {row['h_statistics']['maximum_keys']} | {row['ell_statistics']['maximum_keys']} | {row['hat_trace_exact']} | {row['in_sample_mean_hat_exact']} | [{row['selected_scale_minimum_exact']}, {row['selected_scale_maximum_exact']}] |")
    lines += ['', '已选样本满足0<ell≤1且总和为6；未选设计的ell不必≤1。固定帽子迹恒等式本身不是信息改善证据。M00是截距精度之和，在六参数模型中不能替代完整矩阵。', '',
        '## 同预算的三组比较', '',
        '全部比值均为新顺序除以旧顺序；均值比是mean(h_new)/mean(h_old)，不是逐点比的算术均值。比值属于方差比，不是标准差比。', '',
        '| N | h均值比 | h最大值比 | det(M)新/旧 | 逐点下降/相等/上升 | 逐点比最小/最大 | Cov_old−Cov_new为PSD | 负主子式数/63 | 精确比较 |',
        '|---:|---:|---:|---:|---|---|---|---:|---|']
    for row in comparisons:
        ratios = row['h_pointwise_ratio_statistics']
        link = relative_link(row['source_path'], output, '精确原记录')
        lines.append(f"| {row['budget']} | {decimal_upper(row['h_mean_new_over_old_exact'])} | {decimal_upper(row['h_maximum_new_over_old_exact'])} | {decimal_upper(row['determinant_new_over_old_exact'])} | {row['h_decreased_count']}/{row['h_equal_count']}/{row['h_increased_count']} | {decimal_upper(ratios['minimum_exact'])}/{decimal_upper(ratios['maximum_exact'])} | {'是' if row['covariance_difference_psd'] else '否'} | {row['negative_principal_minor_count']}/63 | {link} |")
    lines += ['', '这里Cov表示去掉共同正倍率v后的M⁻¹。只有全部63个非空主子式非负时，才可认定跨方法的所有线性方向协方差不增；行列式增加或某个h汇总改善不能代替该判据。一个顺序自身嵌套增加样本的协方差不增，与跨顺序比较是不同结论。', '',
        '## 方差倍率估计的共同自由度成本', '',
        '相同N及满秩p=6下，未裁剪W/(N−6)的相对标准差平方为2/(N−6)，不随本次固定顺序改变。它来自正确Gaussian模型的精确分布，不是新观测结果或样本下界。下面的平方根端点通过整数isqrt及精确平方比较向外给出六位。', '',
        '| N | 残差自由度 | 精确CV² | CV可靠区间（两顺序相同） |', '|---:|---:|---|---|']
    for n in BUDGETS:
        row = next(r for r in rows if r['budget'] == n)
        interval = row['variance_multiplier_cv_interval']
        lines.append(f"| {n} | {n-6} | {interval['squared_value_exact']} | [{interval['lower']}, {interval['upper']}] |")
    lines += ['', '## 科学范围', '',
        '- 贪心规则逐步最大化白化行列式增量，是预定无重复设计启发式；未证明最终子集全局D最优或G最优，也未据结果交换点、调整权重或选择初始化。',
        '- 比较的原顺序只是已有唯一随机排列的实现；两条固定顺序的差异不能代表随机设计分布的平均效果。',
        '- 均值信息几何改善不保证截距裁剪后的联合似然风险上界、真实可行概率、超体积或安全质量改善。本轮不产生新的终端推荐或成功率，不能填充尚未观测的新设计响应。',
        '- 未新增均值先验、未知稀疏结构、异方差形状学习或随机双目标；这是一项预算分配的公开信息诊断，不作为新的Operations Research方法贡献或投稿完成声明。',
        '- 新响应、模拟调用、WLS拟合和新推荐均为0。来源及完整性检查单独保存；本整理器未重算选择序列、矩阵逆或主子式。', '']
    return '\n'.join(lines)


def run(input_path, output_path, audit_path):
    source, output, audit_path = inside(ROOT, input_path), inside(ROOT, output_path), inside(ROOT, audit_path)
    if output.exists():
        raise FileExistsError('Refusing to overwrite ' + str(output))
    require(output != ROOT and not output.is_relative_to(source) and not source.is_relative_to(output),
            'Use disjoint source and new presentation directories')
    data = verify(source, audit_path)
    output.mkdir(parents=True, exist_ok=False)
    (output / 'source_snapshot').mkdir()
    shutil.copyfile(__file__, output / 'source_snapshot/summarize_sampling_design_information.py')
    shutil.copyfile(audit_path, output / 'source_snapshot/full_independent_audit.json')
    compact_rows = [{k: v for k, v in r.items() if k not in
                    ('h_exact', 'ell_exact', 'integer_matrix_exact', 'integer_adjugate_exact',
                     'precision_matrix_exact', 'covariance_factor_exact')} for r in data['rows']]
    compact_comparisons = [{k: v for k, v in r.items() if k not in
                           ('h_pointwise_new_over_old_exact', 'covariance_difference_exact', 'principal_minors')}
                          for r in data['comparisons']]
    save(output / 'checked_summary.json', {'source_summary': data['summary'],
         'rows': compact_rows, 'comparisons': compact_comparisons, 'independent_audit_status': 'passed'})
    save(output / 'provenance.json', {'source_directory': str(source), 'original_directory': str(data['original']),
         'input_hashes': data['input_hashes'], 'formatter_sha256': sha(__file__),
         'full_audit_sha256': sha(audit_path), 'rows_retained': 6, 'comparisons_retained': 3,
         'new_simulator_calls': 0, 'response_values_parsed': 0, 'new_fits': 0, 'new_recommendations': 0,
         'selection_steps_recomputed': 0, 'matrix_inverses_recomputed': 0, 'principal_minors_recomputed': 0,
         'mean_of_pointwise_ratios_computed': False, 'monte_carlo_intervals': False,
         'scope': 'two fixed sequences; public information geometry, not performance evidence',
         'environment': {'python': sys.version}})
    (output / 'REPORT.md').write_text(report(data, output), encoding='utf-8')
    files = {p.relative_to(output).as_posix(): sha(p) for p in sorted(output.rglob('*')) if p.is_file()}
    save(output / 'completion.json', {'status': 'complete_public_information_presentation', 'files': files,
         'source_results_sha256': data['input_hashes']['results.json'], 'rows': 6, 'comparisons': 3,
         'new_simulator_calls': 0, 'figures_generated': 0})
    return {'status': 'complete', 'output': str(output), 'rows': 6, 'comparisons': 3, 'new_simulator_calls': 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=Path('outputs/sampling_design_information_recovered'))
    parser.add_argument('--output', type=Path, default=Path('outputs/sampling_design_information_summary'))
    parser.add_argument('--audit', type=Path, default=Path('reviews/sampling_design_output_independent_audit.json'))
    args = parser.parse_args()
    print(json.dumps(run(args.input, args.output, args.audit), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
