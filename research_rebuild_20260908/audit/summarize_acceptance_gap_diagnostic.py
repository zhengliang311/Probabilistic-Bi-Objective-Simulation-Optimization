"""Summarize an audited diagnosis; no additional LR point evaluations."""
from collections import Counter
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'outputs/acceptance_gap_diagnostic'
OUTPUT = ROOT/'outputs/acceptance_gap_summary'
METHODS = ('existing_fixed_order','greedy_information_order')
COMPONENTS = ('estimation_error_interval','support_expansion_interval',
              'variance_scale_shift_interval','quantile_bracket_correction_interval')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def save(path, obj):
    with path.open('x',encoding='utf-8') as handle:
        json.dump(obj,handle,ensure_ascii=False,indent=2,allow_nan=False)


def exact_stats(values):
    values = list(map(F,values))
    return None if not values else {'count':len(values),'minimum_exact':str(min(values)),
        'maximum_exact':str(max(values)),'mean_exact':str(sum(values,F(0))/len(values))}


def main():
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    audit_path = ROOT/'reviews/acceptance_gap_output_independent_audit.json'
    audit = read(audit_path)
    complete = read(SOURCE/'complete.json')
    assert audit['status'] == 'passed' and complete['status'] == 'completed'
    assert audit['diagnostic_complete_sha256'] == sha(SOURCE/'complete.json')
    assert audit['diagnostic_output_sha256'] == complete['output_sha256']
    for name,digest in complete['output_sha256'].items():
        assert sha(SOURCE/name) == digest, name
    rows, portfolios, summary, witnesses = [read(SOURCE/name) for name in
        ('rows.json','portfolios.json','summary.json','witnesses.json')]
    assert len(rows) == 3456 and len(portfolios) == 1152 and len(summary['cells']) == 18
    groups = []
    for witness in witnesses:
        for key in witness['keys']:
            for n in (60,240,960):
                for method in METHODS:
                    selected = [r for r in rows if r['world_index'] == witness['world_index']
                                and r['design_key'] == key and r['budget'] == n and r['method'] == method]
                    assert len(selected) == 64
                    displays = [r['point_records'][r['display_point_index']] for r in selected
                                if r['display_point_index'] is not None]
                    components = {}
                    for component in COMPONENTS:
                        ivals = [p['signed_components'][component] for p in displays if p.get('signed_components')]
                        components[component] = {'count':len(ivals),'missing_component_count':64-len(ivals),
                            'mean_interval_exact': None if not ivals else [str(sum((F(v[j]) for v in ivals),F(0))/len(ivals)) for j in (0,1)],
                            'strictly_positive_count':sum(F(v[0])>0 for v in ivals),
                            'strictly_negative_count':sum(F(v[1])<0 for v in ivals),
                            'contains_zero_count':sum(F(v[0])<=0<=F(v[1]) for v in ivals)}
                    groups.append({'world_index':witness['world_index'],'design_key':key,'budget':n,
                        'method':method,'records':64,'accepted_count':sum(r['accepted'] for r in selected),
                        'positive_lower_count':sum(r['risk_classification']=='positive_lower' for r in selected),
                        'physical_region_blocked_count':sum(r['physical_region_blocked'] is True for r in selected),
                        'qL_statistics':exact_stats(r['qL_exact'] for r in selected if r['qL_exact'] is not None),
                        'qU_statistics':exact_stats(r['qU_exact'] for r in selected if r['qU_exact'] is not None),
                        'gap_statistics':exact_stats(r['gap_exact'] for r in selected if r['gap_exact'] is not None),
                        'true_quantile_interval':selected[0]['true_quantile_interval'],
                        'display_point_count':len(displays),'display_branch_counts':dict(Counter(p['branch'] for p in displays)),
                        'signed_component_descriptions':components})
    OUTPUT.mkdir()
    save(OUTPUT/'per_design_summary.json',{'groups':groups,
        'scope':'All 64 repetitions retained; component means use reconstructed members only and report their own count and missing count. Not causal effects or new tests.',
        'new_point_evaluations':0,'new_scalar_responses':0,'new_recommendations':0})
    fig, axes = plt.subplots(3,3,figsize=(12.5,10),sharex=True)
    colors = ('#38699B','#D36A32')
    for w,witness in enumerate(witnesses):
        for j,key in enumerate(witness['keys']):
            ax = axes[w,j]
            for method,color,label in zip(METHODS,colors,('Existing sequence','Information sequence')):
                gs = [next(g for g in groups if g['world_index']==w and g['design_key']==key
                           and g['budget']==n and g['method']==method) for n in (60,240,960)]
                if all(g['qL_statistics'] and g['qL_statistics']['count']==64 for g in gs):
                    ys = [float(F(g['qL_statistics']['mean_exact'])) for g in gs]
                    lo = [float(F(g['qL_statistics']['minimum_exact'])) for g in gs]
                    hi = [float(F(g['qL_statistics']['maximum_exact'])) for g in gs]
                    ax.plot(range(3),ys,marker='o',color=color,label=label,lw=1.6)
                    ax.fill_between(range(3),lo,hi,color=color,alpha=.11)
            truth = next(p for p in witness['per_design'] if p['design_key']==key)['true_quantile_interval']
            ax.axhline(float((F(truth[0])+F(truth[1]))/2),color='#7A6478',ls=':',lw=1.4,label='True quantile')
            ax.axhline(0,color='#444444',lw=.9,ls='--',label='Feasibility boundary')
            ax.set_title(f'Setting {w+1}, design {key}',fontsize=11)
            ax.set_xticks(range(3),['60','240','960'])
            ax.grid(axis='y',alpha=.15)
            if w==2: ax.set_xlabel('Number of observations')
    fig.supylabel('Lower bound on worst-case constraint quantile',x=.015,fontsize=12)
    fig.suptitle('Acceptance of fixed positive-margin designs',fontsize=15,y=.99)
    handles,labels=axes[0,0].get_legend_handles_labels()
    fig.legend(handles,labels,loc='lower center',bbox_to_anchor=(.5,.015),ncol=4,frameon=False)
    fig.text(.5,.065,'Lines: mean over 64 replications. Bands: observed minimum to maximum.',ha='center',fontsize=10)
    fig.tight_layout(rect=(.035,.09,1,.965))
    for extension in ('png','svg'):
        fig.savefig(OUTPUT/f'acceptance_quantile_bounds.{extension}',dpi=160)
    plt.close(fig)
    classes = summary['risk_classification_counts']
    text = ['# 高质量组合的接受缺口诊断','',
        '本文件属于研究结果与复现档案。它解释既有固定面板，不构成新的方法比较、选择后推断或一般不可能性定理。','',
        f'完整检查1152份原推荐、3456个固定见证设计，共18个条件。原规则已接受{classes["accepted"]}项；'
        f'正下界阻断{classes["positive_lower"]}项；跨零{classes["cross_zero"]}项；缺下界{classes["missing_lower"]}项。',
        f'三个见证均接受的记录数为{summary["all_witness_accepted_count"]}；完整目标超体积一致性违例为{summary["optimizer_consistency_violations"]}。',
        f'本轮在原保存坐标上新增{summary["new_fixed_point_arithmetic_evaluations"]}次固定点算术重建；新增响应、拟合、方差搜索和推荐均为0。','',
        '## 全部18个条件','',
        '每条件含64份原推荐、192项见证设计检查。物理阻断是在可靠正态分位数差额修正之后判断；不把正下界解释为真实设计不可行。','',
        '| 情形 | 预算 | 序列 | 见证接受设计/192 | 正下界阻断/192 | 三点均接受/64 | 原90%安全质量成功/64 | 原不安全推荐 |',
        '|---:|---:|---|---:|---:|---:|---:|---:|']
    for cell in summary['cells']:
        c=cell['risk_classification_counts']
        text.append(f'|{cell["world_index"]+1}|{cell["budget"]}|{"原" if cell["method"]==METHODS[0] else "信息"}|'
            f'{c["accepted"]}|{c["positive_lower"]}|{cell["all_witness_accepted_count"]}|'
            f'{cell["original_safe_quality_success_counts"]["9/10"]}|{cell["original_unsafe_count"]}|')
    text += ['','## 各设计的可靠下界','',
        '![固定正裕度设计的分位数界](acceptance_quantile_bounds.png)','',
        '曲线为64次重复的保存下界均值，属于采用保守正态分位数上端的原联合LR规则；物理阻断另按修正后下界判断。阴影为实际最小值至最大值，不是置信区间。水平虚线为零；点线为可靠真实分位数区间的中点，仅供显示。接受决定仍由原上界判断。','',
        '全部54个设计—预算—序列条件及同方差坐标的带符号分量区间见 [逐设计汇总](per_design_summary.json)。分量均值仅对可重建项计算，每项记录实际分母和缺失数；不对未定项补零，不将分量拆成独立的非负因果贡献。','',
        '## 证据范围','',
        '正下界说明同一置信区域内存在不满足机会约束的参数；它不证明所有高质量组合不可接受，也不是任意算法的样本量下界。固定见证全被接受只约束完整确定目标超体积，实际推荐若含真实不可行点，安全质量仍可失败。','',
        '独立审计精确核对来源、整数界、方差坐标和超体积，并以100位算术核查各保存统计区间中点成员的支持函数。后者不是第二套覆盖全部统计输入区间的外向证明。','',
        '已有理论适用条件及原ZIP Theory_Notes/References审查见 ../../reviews/acceptance_gap_theory_contract.md。原先主文和电子补充材料未修改。']
    (OUTPUT/'REPORT.md').write_text('\n'.join(text)+'\n',encoding='utf-8')
    save(OUTPUT/'provenance.json',{'status':'completed','source_complete_sha256':sha(SOURCE/'complete.json'),
        'source_output_sha256':complete['output_sha256'],'independent_audit_sha256':sha(audit_path),
        'generator_sha256':sha(Path(__file__)),'new_point_evaluations':0,'new_scalar_responses':0,
        'output_sha256':{p.name:sha(p) for p in OUTPUT.iterdir() if p.is_file()}})
    print(json.dumps({'status':'completed','design_summary_groups':len(groups),'report':str(OUTPUT/'REPORT.md')}))


if __name__ == '__main__':
    main()
