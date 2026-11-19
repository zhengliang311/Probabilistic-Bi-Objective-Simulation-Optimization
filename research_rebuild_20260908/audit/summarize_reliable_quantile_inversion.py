"""Read-only report of saved deterministic calibration, with both work and time."""
from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'outputs/reliable_quantile_inversion'
OUTPUT = ROOT/'outputs/reliable_quantile_inversion_summary'


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def save(path, data):
    with Path(path).open('x', encoding='utf-8') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2, allow_nan=False)


def outward_text(value, upper=False):
    scaled = F(value)*10**12
    integer = -(-scaled.numerator//scaled.denominator) if upper else scaled.numerator//scaled.denominator
    return f'{integer//10**12}.{integer%10**12:012d}'


def exact_decimal(value):
    scaled = F(value)*10**12
    assert scaled.denominator == 1 and scaled >= 0
    return outward_text(value).rstrip('0').rstrip('.')


def main():
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    audit_path = ROOT/'reviews/reliable_quantile_inversion_output_independent_audit.json'
    audit = read(audit_path)
    assert audit['status'].startswith('passed')
    complete = read(SOURCE/'complete.json')
    assert complete['status'] == 'completed'
    assert audit['source_complete_sha256'] == sha(SOURCE/'complete.json')
    for name, digest in complete['files'].items():
        assert sha(SOURCE/name) == digest, name
    OUTPUT.mkdir()
    source_paths = [SOURCE/'complete.json', SOURCE/'summary.json', SOURCE/'protocol.json', audit_path]
    query_rows, geometries, history, work_rows = [], [], [], []
    for rank in (1,2):
        result_path, cost_path = SOURCE/f'rank{rank}/result.json', SOURCE/f'rank{rank}/costs.json'
        source_paths.extend([result_path,cost_path])
        result, costs = read(result_path), read(cost_path)
        counts = Counter()
        width = F(4)
        points = [dict(rank=rank, cumulative_leaves=0, compute_seconds=0., width_exact='4',
                       source='initial_authenticated_endpoints', query_id=None)]
        for query in result['query_records']:
            summary = query['final_summary']
            for key, value in summary['cost_counts'].items():
                if key == 'all_attempts':
                    for operation, count in value.items():
                        assert type(count) is int and count >= 0
                        counts['all_attempts.'+operation] += count
                else:
                    assert type(value) is int and value >= 0
                    counts[key] += value
            interval = query['decision_cdf_interval']
            before = query['bracket_before']
            for trace in query['decision_trace']:
                points.append(dict(rank=rank, query_id=query['query_id'],
                    cumulative_leaves=trace['cumulative_leaf_count'],
                    compute_seconds=trace['observed_at_seconds'], width_exact=str(width), source='decision_before_update'))
            after = query['bracket_after']
            width = F(after['upper_exact'])-F(after['lower_exact'])
            points.append(dict(rank=rank, query_id=query['query_id'],
                cumulative_leaves=query['cumulative_leaf_count_at_end'],
                compute_seconds=query['terminal_seconds'], width_exact=str(width), source='query_terminal'))
            query_rows.append(dict(rank=rank, query_id=query['query_id'], critical_exact=query['critical_exact'],
                cdf_interval_exact=interval, cdf_display=[outward_text(interval[0]),outward_text(interval[1], True)],
                decision=query['decision'], status=query['status'],
                lower_before_exact=before['lower_exact'], upper_before_exact=before['upper_exact'],
                lower_after_exact=after['lower_exact'], upper_after_exact=after['upper_exact'],
                bracket_width_after_exact=str(width),
                query_terminal_leaves=summary['leaf_count'], query_nodes=2*summary['leaf_count']-1,
                cumulative_leaves=query['cumulative_leaf_count_at_end'],
                query_compute_seconds=query['query_compute_seconds'],
                cumulative_compute_seconds=query['terminal_seconds'], cost_counts=summary['cost_counts']))
        points.append(dict(rank=rank, query_id=None, cumulative_leaves=result['cumulative_leaf_count'],
            compute_seconds=result['compute_seconds'], width_exact=str(width), source='controller_terminal'))
        history.extend(points)
        final = result['final_bracket']
        geometries.append(dict(rank=rank, initial_bracket=result['initial_bracket'], final_bracket=final,
            critical_bracket_width_exact=str(width), critical_precision_met=result['critical_precision_met'],
            valid_upper_bound_preserved=result['valid_upper_bound_preserved'],
            successful_bisections=result['successful_bisections'], query_count=result['query_count'],
            cumulative_leaf_count=result['cumulative_leaf_count'], node_count=counts['node_enclosure_count'],
            stop_reason=result['stop_reason'], compute_seconds=result['compute_seconds'],
            deadline_overrun_seconds=result['deadline_overrun_seconds'], costs=costs,
            cumulative_query_cost_counts=dict(counts),
            upper_relative_reduction_from_eight_exact=str((F(8)-F(final['upper_exact']))/8)))
        work_rows.extend(dict(rank=rank, counter=key, count=value) for key,value in sorted(counts.items()))
    data = dict(geometries=geometries, query_rows=query_rows, critical_width_history=history, work_count_rows=work_rows,
                simulation_evaluations=0, probability_display_decimal_places=12,
                probability_display_rounding='outward: lower floor, upper ceiling',
                work_count_scope='Sum of query-local frozen counters; related categories overlap and must not be summed into equivalent simulation calls.',
                no_new_integrals_or_reference_evaluations=True)
    save(OUTPUT/'report_data.json', data)
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    fig, axes = plt.subplots(1,2,figsize=(12,4.6),layout='constrained')
    for rank, color in ((1,'#2563eb'),(2,'#c2410c')):
        points = [point for point in history if point['rank']==rank]
        y = [float(F(point['width_exact'])) for point in points]
        axes[0].step([point['cumulative_leaves'] for point in points], y, where='post', color=color,label=f'p = {rank}')
        axes[1].step([point['compute_seconds'] for point in points], y, where='post', color=color,label=f'p = {rank}')
    for ax in axes:
        ax.set_yscale('log')
        ax.axhline(.01, color='#111827', ls='--',lw=1,label='Width target 0.01')
        ax.set_ylabel('Width of the reliable critical-value bracket')
        ax.grid(True,alpha=.2)
        ax.legend(loc='upper right',fontsize=9)
    axes[0].set_xlabel('Cumulative terminal leaves across queries')
    axes[1].set_xlabel('Calibration computation time (seconds)')
    fig.suptitle('Deterministic calibration: numerical work and time (0 simulation evaluations)',fontsize=12)
    fig.savefig(OUTPUT/'critical_width_work_and_time.png', dpi=180)
    plt.close(fig)
    table = ['| 积分维数 | 最终临界区间 | 宽度 | 达到≤0.01 | 查询/成功二分 | 累计叶/全部节点 | 计算秒数 |',
             '|---|---|---:|---|---:|---:|---:|']
    costs_table = ['| p | 旧端点加载与身份核对秒数 | 几何准备秒数（已含在计算中） | 校准计算秒数 | 延迟转换及写入秒数 | 停止原因 |',
                   '|---|---:|---:|---:|---:|---|']
    for row in geometries:
        bracket = row['final_bracket']; costs = row['costs']
        table.append(f"| {row['rank']} | ({exact_decimal(bracket['lower_exact'])}, {exact_decimal(bracket['upper_exact'])}] | {float(F(row['critical_bracket_width_exact'])):.9g} | {'是' if row['critical_precision_met'] else '否'} | {row['query_count']}/{row['successful_bisections']} | {row['cumulative_leaf_count']}/{row['node_count']} | {row['compute_seconds']:.6f} |")
        costs_table.append(f"| {row['rank']} | {costs['old_endpoint_loading_and_identity_check_seconds']:.6f} | {costs['geometry_preparation_seconds']:.6f} | {row['compute_seconds']:.6f} | {costs['deferred_state_conversion_and_artifact_writes_seconds']:.6f} | {row['stop_reason']} |")
    query_table = ['| p | 查询序号 | c | 完整CDF包络（向外12位小数） | 判定 | 更新后区间 | 本查询叶数 | 累计叶数 | 累计秒数 |',
                   '|---|---:|---:|---|---|---|---:|---:|---:|']
    for row in query_rows:
        query_table.append(f"| {row['rank']} | {row['query_id']} | {exact_decimal(row['critical_exact'])} | [{row['cdf_display'][0]}, {row['cdf_display'][1]}] | {row['decision']} | ({exact_decimal(row['lower_after_exact'])}, {exact_decimal(row['upper_after_exact'])}] | {row['query_terminal_leaves']} | {row['cumulative_leaves']} | {row['cumulative_compute_seconds']:.6f} |")
    work_table = ['| p | 数值工作计数项 | 次数 |','|---|---|---:|']
    work_table.extend(f"| {row['rank']} | {row['counter']} | {row['count']} |" for row in work_rows)
    text = f'''# 95%共同临界值可靠反演的完整结果

2026-09-10。内部研究与复现报告，不是投稿文本。两例各执行一次；新增仿真评价、统计拟合、推荐、性能实验及原六维校准均为0。

主仿真优化以实际仿真复制次数 B_sim 为主要预算，重复候选观测及初始化观测逐次计入。配对共享只降低实验总生成成本，不让某方法免费获得数据。当前120秒与65536累计叶控制确定性校准内核，不能替代 B_sim；叶、节点、特殊函数请求也不是仿真调用。完整讨论及一手出处见 [预算复核](../../reviews/reliable_quantile_inversion_budget_review.md)。

两个合成例均为一个控制变量、九候选水平；p=1/2是均值系数及积分维数。原问题为5个控制变量，每维5个候选值，共3125个候选设计、6个未知均值系数。两个小例不能替代原问题的规模与质量验证。

{chr(10).join(table)}

有效上端 u 满足完整CDF下端≥0.95，下端 l 有完整CDF上端<0.95。由单调连续性，最小共同临界值 c* 在 (l,u]。只有 u−l≤0.01 才达到本轮精度；即使未达该精度，既有有效上端仍被保留。0.01仅控制同一上界族额外项≤0.01 aₓS，与物理可行概率0.9、终端90%质量和完整研究成功不同。

{chr(10).join(query_table)}

表中CDF包含完整域尾，显示端点分别向下/向上舍入到12位小数；全部精确有理数、端点来源与逐次判号见 report_data.json 和原始查询。只用完整CDF判号，没有以内部概率宽达标替代判号。区间未定时不更新上端。

![可靠临界宽随数值工作量和耗时](critical_width_work_and_time.png)

图显示包括未定查询的全部资源轨迹；未发生有效判号时，已有临界括号保持不变。左图计数的是跨查询终态叶数累计，右图是同次校准的时间；两者不是仿真预算曲线。不同计数项可能重叠，不能相加成等价调用次数。

{chr(10).join(costs_table)}

旧端点读取、输出转换、写文件及后续独立核查在数学计算上限外单列；几何准备已包含在计算时间内，不能重复相加。核查来源/证据及整个执行过程耗时另见 protocol.json 和 summary.json。此次同机各一次耗时不构成重复测速结论。若时间先触发，65536叶并未耗尽；失败或超时都不证明统计不可能。未来固定公共校准若复用，应同时报告首次未摊销开销、实际复用次数和相应摊销开销。

{chr(10).join(work_table)}

计数保存所有新查询节点，已退出查询的缓存差分在查询结束时冻结，再延迟保存完整树。共享缓存可能改变实际计算量；命中/未命中均如实保留。

全量独立数学校核见 [独审结果](../../reviews/reliable_quantile_inversion_output_independent_audit.json)。精确树/代数复核和90位特殊函数检查范围分开；高精度检查不冒充第二份向外算术证明。旧七项完成参考和三项未完只保留原身份，新中点并非原参考条件，不能说旧参考已直接核对这些新查询；新增参考积分0。

之前二维五点面板中c=0/2未达旧精度的事实保持不变。原N3125实验的90%安全质量成功16/64、16/64、5/64也未改变，不能以低维临界值成功宣称质量研究或OR投稿已完成。投稿主文及电子补充材料保持原稿；内部版本、执行记录和审计语言只保留于复现档案。
'''
    with (OUTPUT/'REPORT.md').open('x',encoding='utf-8') as stream:
        stream.write(text)
    save(OUTPUT/'provenance.json', dict(created_at_utc=datetime.now(timezone.utc).isoformat(),
        source_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in source_paths},
        report_generator_sha256=sha(__file__), new_integral_evaluations=0,
        reference_integrals_executed=0, simulation_evaluations=0))
    save(OUTPUT/'completion.json',dict(status='completed',files={p.name:sha(p) for p in sorted(OUTPUT.iterdir()) if p.is_file()}))
    print(json.dumps(dict(status='completed', query_rows=len(query_rows), work_rows=len(work_rows),
                         history_points=len(history), report=str(OUTPUT/'REPORT.md')),ensure_ascii=False))


if __name__ == '__main__':
    main()
