"""Read-only comparison of second-order and Gaussian-moment switching integrators."""
from fractions import Fraction as F
import json
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from research_v3.run_moment_switch_quantile import save,sha


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def outward(value,upper=False):
    q=F(value)*10**6
    n=-((-q.numerator)//q.denominator) if upper else q.numerator//q.denominator
    return f'{n//10**6}.{n%10**6:06d}'


def history(run):
    return [(run['geometry_baseline_and_partition_initialization_seconds'],
             float(F(run['initial_summary']['maximum_inside_width_exact'])))] + [
            (t['after_seconds'],float(F(t['maximum_inside_width_exact_after'])))
            for t in run['timed_split_trace']]


def main():
    start=time.perf_counter()
    old=ROOT/'outputs/second_order_quantile_feasibility'
    new=ROOT/'outputs/moment_switch_quantile_feasibility'
    output=ROOT/'outputs/moment_switch_quantile_summary'
    audit_path=ROOT/'reviews/moment_switch_quantile_output_independent_audit.json'
    audit=read(audit_path)
    if not str(audit['status']).startswith('passed'):
        raise ValueError('New probability records require completed independent review')
    for name in ('complete','summary','protocol'):
        key='source_complete_sha256' if name=='complete' else name+'_sha256'
        if audit[key]!=sha(new/(name+'.json')):
            raise ValueError('Independent audit belongs to different production evidence: '+name)
    output.mkdir(exist_ok=False)
    rows=[];geometries=[];plots=[];inputs=[]
    for rank in (1,2):
        old_path=old/f'rank{rank}/result.json';new_path=new/f'rank{rank}/result.json'
        previous,current=read(old_path),read(new_path)
        inputs += [old_path,new_path,new/f'rank{rank}/costs.json']
        assert previous['critical_values_exact']==current['critical_values_exact']
        before,after=previous['final_summary'],current['final_summary']
        assert after['fold_factor']==rank
        for i,c in enumerate(current['critical_values_exact']):
            old_bounds=before['probability_bounds'][i];new_bounds=after['probability_bounds'][i]
            old_inside=F(before['inside_probability_bounds'][i][1])-F(before['inside_probability_bounds'][i][0])
            new_inside=F(after['inside_probability_bounds'][i][1])-F(after['inside_probability_bounds'][i][0])
            assert max(F(old_bounds[0]),F(new_bounds[0]))<=min(F(old_bounds[1]),F(new_bounds[1]))
            verdict='at_least_0.95' if F(new_bounds[0])>=F(19,20) else (
                    'below_0.95' if F(new_bounds[1])<F(19,20) else 'unresolved_at_0.95')
            rows.append({'rank':rank,'label':'c0' if i==4 else c,'c_exact':c,
                'old_cdf_bounds_exact':old_bounds,'new_cdf_bounds_exact':new_bounds,
                'old_inside_width_exact':str(old_inside),'new_inside_width_exact':str(new_inside),
                'old_total_width_exact':str(F(old_bounds[1])-F(old_bounds[0])),
                'new_total_width_exact':str(F(new_bounds[1])-F(new_bounds[0])),
                'inside_width_ratio_exact':str(old_inside/new_inside) if new_inside else None,
                'ratio_scope':'old internal width divided by new internal width at their actual final partitions',
                'old_lower_display':outward(old_bounds[0]),'old_upper_display':outward(old_bounds[1],True),
                'new_lower_display':outward(new_bounds[0]),'new_upper_display':outward(new_bounds[1],True),
                'new_cdf_verdict':verdict,'new_intersects_old':True,
                'new_leaf_diagnostic':current['branch_diagnostics']['rows'][i],
                'moment_switch_diagnostic':current['moment_switch_diagnostics']['rows'][i]})
        geometries.append({'rank':rank,'old_compute_seconds':previous['compute_seconds'],
            'new_compute_seconds':current['compute_seconds'],
            'old_leaf_count':before['leaf_count'],'new_leaf_count':after['leaf_count'],
            'new_represented_original_domain_regions':current['represented_original_domain_regions'],
            'old_stop_reason':previous['stop_reason'],'new_stop_reason':current['stop_reason'],
            'old_maximum_inside_width_exact':before['maximum_inside_width_exact'],
            'new_maximum_inside_width_exact':after['maximum_inside_width_exact'],
            'new_deadline_overrun_seconds':current['deadline_overrun_seconds'],
            'new_preparation_seconds':current['geometry_baseline_and_partition_initialization_seconds'],
            'new_serialization_seconds':read(new/f'rank{rank}/costs.json')['state_conversion_and_four_artifact_writes_seconds'],
            'new_cost_counts':after['cost_counts'],
            'observed_time_ratio_when_both_attained_target':previous['compute_seconds']/current['compute_seconds']
                  if previous['stop_reason']==current['stop_reason']=='precision_target_met' else None})
        plots.append({'rank':rank,'old_width_history':history(previous),'new_width_history':history(current),
            'cdf_points':[{'label':r['label'],'old':[float(F(x)) for x in r['old_cdf_bounds_exact']],
                          'new':[float(F(x)) for x in r['new_cdf_bounds_exact']]} for r in rows if r['rank']==rank]})
    comparison={'status':'completed_read_only_comparison','rows':rows,'geometries':geometries,
        'fixed_reference_scope':'Reuse seven completed two-order reference conditions; retain three unfinished conditions; no new reference integration.',
        'new_integral_evaluations':0,'new_scalar_responses':0}
    save(output/'comparison.json',comparison);save(output/'plot_data.json',plots)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,2,figsize=(11,7.5),constrained_layout=True)
    colors=['#176B91','#C66331']
    for col,(g,p) in enumerate(zip(geometries,plots)):
        ax=axes[0,col]
        for name,color,label in [('old','#777777','Active-branch second order'),('new',colors[col],'Moments and switching')]:
            values=p[name+'_width_history']
            ax.plot([x[0] for x in values],[x[1] for x in values],color=color,label=label,lw=1.8)
        ax.axhline(1e-4,color='#3B3B3B',ls='--',lw=1,label='Required internal width')
        ax.set_yscale('log');ax.set_xlim(left=0)
        ax.set_xlabel('Computation time including preparation (seconds)')
        ax.set_ylabel('Largest internal CDF enclosure width')
        ax.set_title(f"p = {g['rank']}: {g['old_leaf_count']:,} vs {g['new_leaf_count']:,} computed boxes")
        ax.grid(alpha=.18);ax.legend(fontsize=8,frameon=False)
        ax=axes[1,col]
        for name,shift,color,label in [('old',-.10,'#777777','Active-branch second order'),('new',.10,colors[col],'Moments and switching')]:
            bounds=[x[name] for x in p['cdf_points']];mid=[(l+h)/2 for l,h in bounds]
            ax.errorbar([i+shift for i in range(5)],mid,
                yerr=[[m-l for m,(l,h) in zip(mid,bounds)],[h-m for m,(l,h) in zip(mid,bounds)]],
                fmt='o',markersize=4,capsize=4,color=color,label=label)
        ax.axhline(.95,color='#3B3B3B',ls='--',lw=1)
        ax.set_ylim(0,1.04);ax.set_xticks(range(5),['0','2','4','8','$c_0$'])
        ax.set_xlabel('Predeclared c values (shared partition per method)')
        ax.set_ylabel('Simultaneous coverage probability')
        ax.set_title('New precision attained' if g['new_stop_reason']=='precision_target_met' else 'New resource limit reached')
        ax.grid(axis='y',alpha=.18);ax.legend(loc='lower right',fontsize=9,frameon=False)
    fig.suptitle('Reliable Gaussian integration: moments and branch switching',fontsize=14)
    fig.savefig(output/'precision_comparison.png',dpi=180);fig.savefig(output/'precision_comparison.svg');plt.close(fig)
    lines=['# Gaussian 矩积分与分支切换：完整可行性比较','',
        '两个合成例各有一个t控制变量、九个水平；p=1/2是均值系数及Gaussian积分维数，原五维3125候选问题不变。本轮只计算概率，没有生成响应、拟合、推荐或原六维校准。', '',
        '每例五个固定c共用120秒、65536个当前计算叶；内部概率宽目标1e-4，尾目标1e-6。旧法为活动分支二阶界；新法保持同分支化简、折叠和树策略，增加可靠Gaussian二阶矩及锚定分支切换修正。最终分割可不同，局部非增不等于同时间最终宽度必然更小。概率下端向下、上端向上显示至六位；宽度和比值为近似展示，判断取精确有理值。', '',
        '| p | c | 旧可靠CDF区间 | 新可靠CDF区间 | 旧内部宽 | 新内部宽 | 旧宽/新宽 | 新覆盖判断 |',
        '|---|---|---|---|---:|---:|---:|---|']
    for r in rows:
        label=r['label'] if r['label']!='c0' else 'c0='+f"{float(F(r['c_exact'])):.12f}"
        verdict={'at_least_0.95':'已证≥0.95','below_0.95':'已证<0.95','unresolved_at_0.95':'数值未定'}[r['new_cdf_verdict']]
        ratio=f"{float(F(r['inside_width_ratio_exact'])):.6g}" if r['inside_width_ratio_exact'] else 'NA'
        lines.append(f"| {r['rank']} | {label} | [{r['old_lower_display']}, {r['old_upper_display']}] | "
            f"[{r['new_lower_display']}, {r['new_upper_display']}] | {float(F(r['old_inside_width_exact'])):.8g} | "
            f"{float(F(r['new_inside_width_exact'])):.8g} | {ratio} | {verdict} |")
    lines += ['', '| p | 旧/新计算秒数 | 旧/新计算叶 | 新代表原域区域数 | 新超时秒数 | 新停止原因 |',
              '|---|---:|---:|---:|---:|---|']
    for g in geometries:
        lines.append(f"| {g['rank']} | {g['old_compute_seconds']:.6f}/{g['new_compute_seconds']:.6f} | "
            f"{g['old_leaf_count']}/{g['new_leaf_count']} | {g['new_represented_original_domain_regions']} | "
            f"{g['new_deadline_overrun_seconds']:.6f} | {g['new_stop_reason']} |")
    lines += ['', '| p | c标签 | 活动 / 切换修正 / 零分支 / 回退叶 | 严格收紧叶 | 全域新叶宽度之和 | 切换修正叶宽 / 回退叶宽之和 |',
              '|---|---|---:|---:|---:|---:|']
    for r in rows:
        d=r['new_leaf_diagnostic'];s=d['leaf_status_counts']
        counts='/'.join(str(s.get(k,0)) for k in ('verified_active','moment_switch_corrected','verified_zero','unresolved_range_fallback'))
        fallback=F(d['full_domain_final_leaf_width_sums_by_status_exact'].get('unresolved_range_fallback','0'))
        switching=F(d['full_domain_final_leaf_width_sums_by_status_exact'].get('moment_switch_corrected','0'))
        lines.append(f"| {r['rank']} | {r['label']} | {counts} | {d['strictly_tightened_leaf_count']} | "
            f"{float(F(d['full_domain_final_leaf_width_sum_exact'])):.8g} | {float(switching):.8g}/{float(fallback):.8g} |")
    lines += ['', '| p | c标签 | 同盒旧法叶宽之和 | 新法叶宽之和 | 同盒宽缩减 | 旧/新余项上界之和 | 切换惩罚上界之和 |',
              '|---|---|---:|---:|---:|---:|---:|']
    for r in rows:
        d=r['moment_switch_diagnostic']
        lines.append(f"| {r['rank']} | {r['label']} | {float(F(d['full_domain_previous_leaf_width_sum_exact'])):.8g} | "
            f"{float(F(d['full_domain_final_leaf_width_sum_exact'])):.8g} | {float(F(d['full_domain_same_cell_width_reduction_exact'])):.8g} | "
            f"{float(F(d['full_domain_old_remainder_upper_sum_exact'])):.8g}/{float(F(d['full_domain_moment_remainder_upper_sum_exact'])):.8g} | "
            f"{float(F(d['full_domain_switch_penalty_upper_sum_exact'])):.8g} |")
    lines += ['', '同盒比较只在新方法最终分割上重建旧有效局部界，未重新执行旧积分。余项列比较同一锚定线的最坏位移界与矩界；未证活动时旧方法并未实际采用该锚定展开。余项和惩罚是积分误差上界之和，不是最终根宽的精确分解；锚定积分未扣切换惩罚时不能作为目标下界。', '']
    lines += ['', '![精度与概率比较](precision_comparison.png)', '',
        '叶宽度之和不必等于实际树包络宽：父节点与子和的交集还可能额外收紧。二维节点和计算叶按半域保存，报告的概率及宽度已乘2，尾仅加入上端一次。未证活动的盒始终保留，不能将其丢弃。', '',
        '旧方法是一轮已保存运行，新方法各几何正式运行一次。墙钟差是本机实际描述，不是重复测速结论；旧例未达精度时不把其截止时间当成达标时间来报告速度倍数。序列化及最终叶诊断成本另外保存，不隐入或省略为零。', '',
        '解析c0的共同覆盖下界为0.950625；此解析下界没有注入数值积分。覆盖认证、积分精度、紧临界值搜索、原六维可扩展性与高质量推荐收益是不同结论。', '',
        '完整新节点已独立审查；旧七项完成的高精度参考直接用于一致性对照，另三项仍保留为参考未完成，没有补算。普通高精度参考的两阶差不是严格误差界，也不替代生产向外算术与余项证明。', '',
        '全部不利结果与未达目标项均保留。下一具体科学判断见本轮进展文件；完整Operations Research投稿目标尚未完成。','']
    (output/'REPORT.md').write_text('\n'.join(lines),encoding='utf-8')
    inputs += [new/'summary.json',new/'protocol.json',new/'complete.json',old/'summary.json',
               ROOT/'reviews/directional_quantile_reference_integrals.json']
    save(output/'provenance.json',{'status':'complete_read_only_presentation',
        'report_generator_sha256':sha(Path(__file__)),'independent_audit_sha256':sha(audit_path),
        'source_hashes':{p.relative_to(ROOT).as_posix():sha(p) for p in inputs},
        'new_integral_evaluations':0,'new_scalar_responses':0,
        'wall_seconds_before_provenance_write':time.perf_counter()-start})
    save(output/'completion.json',{'status':'complete_read_only_presentation',
        'files':{p.name:sha(p) for p in sorted(output.iterdir()) if p.is_file()}})
    print(json.dumps({'status':'completed','comparison_rows':10,'diagnostic_rows':20,'report':str(output/'REPORT.md')},ensure_ascii=False))


if __name__=='__main__':
    main()
