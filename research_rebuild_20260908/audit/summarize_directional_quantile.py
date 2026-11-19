"""Read-only numerical feasibility presentation; no new probability integration."""
from __future__ import annotations
from datetime import datetime, timezone
from fractions import Fraction as F
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from research_v3.run_directional_quantile_numeric import save, sha


def rounded(value, places=6, upper=False):
    value = F(value)
    unit = 10**places
    q = value * unit
    scaled = -((-q.numerator)//q.denominator) if upper else q.numerator//q.denominator
    return str(scaled//unit) + '.' + str(scaled % unit).zfill(places)


def main():
    source = ROOT / 'outputs/directional_quantile_feasibility'
    output = ROOT / 'outputs/directional_quantile_summary'
    output.mkdir(exist_ok=False)
    started = time.perf_counter()
    summary = json.loads((source/'summary.json').read_text(encoding='utf-8'))
    audit_path = ROOT/'reviews/directional_quantile_output_independent_audit.json'
    audit = json.loads(audit_path.read_text(encoding='utf-8'))
    if not str(audit['status']).startswith('passed'):
        raise ValueError('Independent numerical validity review must pass before presentation')
    records, plot_data, runs = [], [], []
    for rank in (1, 2):
        run = json.loads((source/f'rank{rank}/result.json').read_text(encoding='utf-8'))
        baseline = json.loads((source/f'rank{rank}/baseline.json').read_text(encoding='utf-8'))
        runs.append(run)
        for index, (c, inside, total) in enumerate(zip(run['critical_values_exact'],
                run['final_summary']['inside_probability_bounds'], run['final_summary']['probability_bounds'])):
            lo, hi = map(F, total)
            row = {
                'rank': rank, 'residual_degrees': 9-rank,
                'label': ('c0' if index == 4 else str(c)), 'c_exact': c,
                'cdf_bounds_exact': total,
                'inside_width_exact': str(F(inside[1])-F(inside[0])),
                'total_width_exact': str(hi-lo),
                'cdf_lower_display': rounded(lo), 'cdf_upper_display': rounded(hi, upper=True),
                'integral_confirms_at_least_95_percent': lo >= F(19,20),
                'integral_confirms_below_95_percent': hi < F(19,20),
                'coverage_threshold_numerically_unresolved': lo < F(19,20) <= hi,
                'analytic_coverage_lower_exact': baseline['analytic_coverage_lower_exact'] if index == 4 else None,
            }
            records.append(row)
        history = [(run['geometry_baseline_and_partition_initialization_seconds'],
                    float(F(run['initial_summary']['maximum_inside_width_exact'])))]
        history.extend((x['after_seconds'], float(F(x['maximum_inside_width_exact_after'])))
                       for x in run['timed_split_trace'])
        plot_data.append({'rank': rank, 'width_history': history,
                          'cdf_points': [{'label': r['label'], 'c': float(F(r['c_exact'])),
                                          'lo': float(F(r['cdf_bounds_exact'][0])),
                                          'hi': float(F(r['cdf_bounds_exact'][1]))}
                                         for r in records if r['rank']==rank]})
    save(output/'probabilities.json', records)
    save(output/'plot_data.json', plot_data)

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.4), constrained_layout=True)
    colors = ['#166E8F', '#C6622F']
    for col, (run, data) in enumerate(zip(runs, plot_data)):
        ax = axes[0, col]
        points = data['cdf_points']
        mids = [(x['lo']+x['hi'])/2 for x in points]
        errors = [[mid-x['lo'] for mid,x in zip(mids,points)],
                  [x['hi']-mid for mid,x in zip(mids,points)]]
        ax.errorbar(range(5), mids, yerr=errors, fmt='o', color=colors[col],
                    ecolor=colors[col], capsize=5, markersize=5)
        ax.axhline(.95, color='#565656', ls='--', lw=1, label='0.95 coverage')
        ax.set_xticks(range(5), ['0', '2', '4', '8', '$c_0$\n'+f"{points[4]['c']:.4f}"])
        ax.set_ylim(0, 1.035)
        ax.set_xlabel('Predeclared c values (shared integration partition)')
        ax.set_ylabel('Simultaneous coverage probability')
        ax.set_title(f"p = {run['rank']}, N = 9, residual df = {9-run['rank']}")
        ax.grid(axis='y', alpha=.18)
        ax.legend(loc='lower right', frameon=False, fontsize=9)
        ax = axes[1, col]
        ax.plot([x[0] for x in data['width_history']], [x[1] for x in data['width_history']],
                color=colors[col], lw=1.7)
        ax.axhline(1e-4, color='#565656', ls='--', lw=1, label='Required internal width')
        ax.set_yscale('log')
        ax.set_xlabel('Computation time including preparation (seconds)')
        ax.set_ylabel('Largest internal CDF enclosure width')
        ax.set_xlim(left=0)
        ax.set_title(f"{run['final_summary']['leaf_count']:,} final boxes; " +
                     ('precision attained' if run['stop_reason']=='precision_target_met' else 'resource limit reached'))
        ax.grid(alpha=.18)
        ax.legend(loc='best', frameon=False, fontsize=9)
    fig.suptitle('Directional simultaneous quantile bounds: numerical feasibility', fontsize=14)
    fig.savefig(output/'coverage_and_precision.png', dpi=180)
    fig.savefig(output/'coverage_and_precision.svg')
    plt.close(fig)

    lines = [
        '# 方向性共同分位数上界：两个公开几何的完整数值结果', '',
        '本报告是研究复现材料。两个合成例均为一个控制变量t、九个候选水平、共9个设计；p=1和p=2指未知均值系数个数及Gaussian积分维数，分别对应常数均值和线性均值，不是两个决策空间维数。原优化问题仍为五个变量各五个水平、3125候选，均值系数个数为6。本轮新增响应、拟合、推荐、性能评价和真实域新校准均为0。', '',
        '每例五个c共用120秒和65536个当前盒预算，计算包含几何及保守常数准备。根盒为[-6,6]^p；内部概率宽目标1e-4，外部尾目标1e-6。下表CDF下端向下、上端向上显示至六位小数，精确有理端点见 probabilities.json。', '',
        '| p | c | 可靠CDF区间 | 内部宽 | 总宽 | 由积分认证≥.95 |',
        '|---|---:|---|---:|---:|---|',
    ]
    for row in records:
        label = row['label'] if row['label']!='c0' else 'c0='+f"{float(F(row['c_exact'])):.12f}"
        verdict = '是' if row['integral_confirms_at_least_95_percent'] else (
            '否，已证低于.95' if row['integral_confirms_below_95_percent'] else '数值未定')
        lines.append(f"| {row['rank']} | {label} | [{row['cdf_lower_display']}, {row['cdf_upper_display']}] | "
                     f"{float(F(row['inside_width_exact'])):.8g} | {float(F(row['total_width_exact'])):.8g} | {verdict} |")
    lines += ['', '| p | 当前盒/分裂 | 计算秒数 | 准备秒数 | 超时秒数 | 最大内部宽 | 停止原因 |',
              '|---|---:|---:|---:|---:|---:|---|']
    for run in runs:
        s = run['final_summary']
        lines.append(f"| {run['rank']} | {s['leaf_count']}/{s['step_count']} | {run['compute_seconds']:.6f} | "
                     f"{run['geometry_baseline_and_partition_initialization_seconds']:.6f} | "
                     f"{run['deadline_overrun_seconds']:.6f} | {float(F(s['maximum_inside_width_exact'])):.8g} | {run['stop_reason']} |")
    lines += ['', '![共同覆盖概率与包络宽度](coverage_and_precision.png)', '',
              '完整计算路径和最后全部盒均保留；没有删除未达精度区域。超时若来自已开始的单次原子分裂，完成后立即停止，不继续下一步。序列化和独立审查另计，不把二者说成包含在120秒以内。', '',
              '每例c0由两个独立概率至少.975的事件构造，解析覆盖下界1521/1600=.950625。该证明与数值积分是否达精度分别成立；积分程序没有把解析下界直接并入其包络。', '',
              '独立审查复核完整分区、精确矩阵、逐盒概率及累计。另以50位Gauss–Legendre 32/48阶在[-8,8]^p作十点参考，全部参考共同限180秒；两阶差仅是收敛诊断，不是严格误差上界，不能替代可靠积分。其完成状态和成本见独立审查JSON。', '',
              '这些结果仅评估固定Gaussian模型下低维可靠概率计算。共同安全覆盖不保证非空或高质量推荐，不能据此宣称六维积分可扩展、优于联合似然比法，或完整Operations Research投稿已就绪。', '',
              '正式结果只来自两个几何各一次计算。研究解释和唯一下一项见根目录的实际进展文件。', '']
    (output/'REPORT.md').write_text('\n'.join(lines), encoding='utf-8')
    source_files = [source/'protocol.json', source/'summary.json', source/'complete.json']
    source_files += [source/f'rank{rank}/{name}.json' for rank in (1,2) for name in ('result','baseline','costs')]
    save(output/'provenance.json', {
        'status': 'complete_read_only_presentation',
        'report_generator_sha256': sha(Path(__file__)),
        'source_hashes': {p.relative_to(ROOT).as_posix(): sha(p) for p in source_files},
        'independent_audit_sha256': sha(audit_path),
        'new_integral_evaluations': 0, 'new_scalar_responses': 0,
        'wall_seconds_before_provenance_write': time.perf_counter()-started,
        'created_at_utc': datetime.now(timezone.utc).isoformat(),
    })
    files = {p.name: sha(p) for p in sorted(output.iterdir()) if p.is_file()}
    save(output/'completion.json', {'status': 'complete_read_only_presentation', 'files': files})
    print(json.dumps({'status':'completed', 'probability_rows':len(records), 'geometries':len(runs),
                      'report':str(output/'REPORT.md')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
