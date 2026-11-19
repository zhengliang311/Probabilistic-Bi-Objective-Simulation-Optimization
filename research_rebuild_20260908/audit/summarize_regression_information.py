"""Present completed matched regression results without refitting responses.

Both methods use the same development observations. Ordinary binomial
reference intervals are unadjusted for post-development procedure selection.
This script imports no research inference, distribution calibration or sampler.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
from fractions import Fraction as F
from itertools import combinations
import hashlib
import json
import math
from pathlib import Path
import shutil
import statistics
import sys

from scipy.stats import beta

ROOT=Path(__file__).resolve().parents[1]
BUDGETS=(60,240,960)
RHOS=(F(1,2),F(4,5),F(9,10),F(1))
ARMS=('known_slopes_ellipsoid','unknown_slopes_ellipsoid')
SHORT={ARMS[0]:'已知斜率（p1）',ARMS[1]:'未知斜率（p6）'}
LABELS={ARMS[0]:'Known slopes: one mean coefficient',ARMS[1]:'Unknown slopes: six mean coefficients'}
CP_KEY='ordinary_unadjusted_95_binomial_reference'
COLORS=('#1261A0','#D55E00')
METRICS=('relative_hypervolume','feasible_hypervolume_loss','accepted_count',
         'own_prior_relative_hypervolume','mean_surface_rmse_diagnostic',
         'mean_surface_max_abs_error_diagnostic','variance_estimate_error_diagnostic','inference_seconds')


def sha(path):
    value=hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda:handle.read(1024*1024),b''): value.update(block)
    return value.hexdigest()


def inside(root,path):
    root=Path(root).resolve();path=Path(path)
    result=(path if path.is_absolute() else root/path).resolve()
    if not result.is_relative_to(root): raise ValueError('Path escapes its declared workspace')
    return result


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def save(path,value):
    with Path(path).open('x',encoding='utf-8') as handle:
        json.dump(value,handle,ensure_ascii=False,indent=2,allow_nan=False)
        handle.write('\n')


def close(actual,expected,label,tolerance=2e-11):
    if not math.isfinite(float(actual)) or abs(float(actual)-float(expected))>tolerance:
        raise ValueError('Inconsistent saved value: '+label)


def cp(k,n=64):
    return [0.0 if k==0 else float(beta.ppf(.025,k,n-k+1)),
            1.0 if k==n else float(beta.ppf(.975,k+1,n-k))]


def moments(values):
    values=[float(v) for v in values]
    if not values or any(not math.isfinite(v) for v in values): raise ValueError('Invalid descriptive values')
    sd=statistics.stdev(values) if len(values)>1 else 0.
    return {'count':len(values),'mean':statistics.fmean(values),'sample_standard_deviation':sd,
            'ordinary_standard_error_descriptive_only':sd/math.sqrt(len(values)),
            'minimum':min(values),'maximum':max(values)}


def union_hypervolume(objectives,keys):
    """Exact area of at most three frozen rectangles, without optimization."""
    total=F(0)
    for size in range(1,len(keys)+1):
        for subset in combinations(keys,size):
            total+=(-1)**(size+1)*(1-max(F(objectives[k][0]) for k in subset))*(1-max(F(objectives[k][1]) for k in subset))
    return total


def verify_inputs(source):
    if (source/'failure.json').exists(): raise ValueError('Incomplete/failed study is not a complete result panel')
    protocol,ready,summary,rows,information,prior,models=[load(source/name) for name in
        ('protocol.json','ready.json','summary.json','results.json','information.json','prior_reference.json','public_models.json')]
    geometry=load(source/'source_inputs/geometry.json')
    if (tuple(protocol['budgets'])!=BUDGETS or tuple(protocol['arms'])!=ARMS
            or tuple(map(F,protocol['rhos']))!=RHOS or protocol['seeds']!=list(range(64))
            or len(protocol['worlds'])!=3 or protocol['mean_ranks']!=dict(zip(ARMS,(1,6)))):
        raise ValueError('Incomplete or changed declared matched panel')
    if (protocol['design_count']!=3125 or protocol['decision_dimensions']!=5
            or protocol['levels_per_dimension']!=[5]*5 or set(protocol['order'])!=set(range(3125))
            or len(protocol['order'])!=3125 or F(protocol['beta'])!=F(9,10)
            or F(protocol['delta'])!=F(1,20) or protocol['capacity']!=3):
        raise ValueError('Public domain/risk specification differs from this report')
    if protocol['analysis_role']!='same_data_post_development_selection_information_ablation':
        raise ValueError('The development-selection scope cannot be silently changed')
    names=('protocol.json','ready.json','started.json','summary.json','results.json','information.json',
           'prior_reference.json','public_models.json','prepared_designs.json','calibration.json','analysis_events.jsonl')
    hashes={name:sha(source/name) for name in names}
    if load(source/'started.json')['ready_sha256']!=hashes['ready.json']:
        raise ValueError('Execution did not use the saved preparation')
    for name,digest in ready['input_hashes'].items():
        if sha(inside(source,name))!=digest: raise ValueError('Prepared input changed: '+name)
    if (summary['protocol_sha256']!=hashes['protocol.json']
            or summary['analysis_events_sha256']!=hashes['analysis_events.jsonl']
            or summary['new_source_hashes']!=ready['new_source_hashes']
            or protocol['new_source_hashes']!=ready['new_source_hashes']
            or protocol['source_hashes']!=ready['old_source_hashes']):
        raise ValueError('Source/completion identities disagree')
    for name,digest in ready['new_source_hashes'].items():
        if sha(inside(source/'source_snapshot',name))!=digest:
            raise ValueError('Frozen executed source changed: '+name)
    # The current producer checkout is not substituted for executed snapshots.
    historical_source=inside(ROOT,protocol['source_directory'])
    for name,digest in ready['old_source_hashes'].items():
        path=historical_source/name if name=='events.jsonl' else inside(source/'source_inputs',name)
        if sha(path)!=digest: raise ValueError('Retained historical input changed: '+name)
        hashes['historical/'+name]=digest
    if summary['source_events_sha256']!=ready['old_source_hashes']['events.jsonl']:
        raise ValueError('Response-path source identity differs')
    counts=summary['counts']
    if (counts['formal_response_records_read']!=184320 or counts['runs_completed']!=192
            or counts['new_simulator_calls']!=0 or counts['new_independent_confirmation_samples']!=0
            or summary['method_budget_records']!=1152 or len(rows)!=1152
            or len(summary['cells'])!=18 or len(summary['paired_knowledge_comparisons'])!=36
            or len(summary['paired_budget_comparisons'])!=48):
        raise ValueError('Incomplete counts or unexpectedly new samples')
    if (prior['unknown_slopes']['guaranteed_feasible_keys']!=[]
            or F(prior['unknown_slopes']['guaranteed_hypervolume_exact'])!=0):
        raise ValueError('Unknown-slope prior reference must remain zero')
    for arm,rank in zip(ARMS,(1,6)):
        model=models[arm]
        if (len(model['features'])!=3125 or any(len(row)!=rank or F(row[0])!=1 for row in model['features'])
                or len(model['scales'])!=3125 or len(model['objectives'])!=3125 or len(model['offsets'])!=3125):
            raise ValueError('Missing complete public regression model')
        if rank==6 and any(F(x) for x in model['offsets']): raise ValueError('Unknown slopes were given a mean offset')
    if models[ARMS[0]]['objectives']!=models[ARMS[1]]['objectives'] or models[ARMS[0]]['scales']!=models[ARMS[1]]['scales']:
        raise ValueError('Matched arms do not share their objectives and relative scales')
    worlds={w['world_index']:w for w in geometry['worlds']}
    if set(worlds)!={0,1,2}: raise ValueError('Wrong source worlds')
    for w,world in worlds.items():
        if (tuple(map(F,protocol['worlds'][w]))!=(F(world['theta']),F(world['variance']))
                or F(world['optimum_lower_exact'])<=0
                or F(world['optimum_lower_exact'])!=F(world['optimum_upper_exact']) or world['uncertain_keys']):
            raise ValueError('Quality reference is changed, unresolved or zero')
    by_cell=defaultdict(list);index={};rec_ids={}
    for row in rows:
        key=(row['world_index'],row['budget'],row['arm'],row['seed'])
        if (key in index or key[0] not in worlds or key[1] not in BUDGETS or key[2] not in ARMS
                or type(key[3]) is not int or not 0<=key[3]<64): raise ValueError('Duplicate/non-prescribed row')
        if row['run_id']!=f'world{key[0]}_seed{key[3]:02d}': raise ValueError('Incorrect paired run identity')
        index[key]=row;by_cell[key[:3]].append(row)
        path=inside(source,row['recommendation_path'])
        if sha(path)!=row['recommendation_sha256']: raise ValueError('Recommendation changed')
        rec=load(path)
        if any(rec[field]!=row[field] for field in ('world_index','seed','run_id','arm','budget','inference_seconds')):
            raise ValueError('Recommendation identity and result differ')
        if rec['public_identity']!=models[row['arm']]['public_identity']:
            raise ValueError('Recommendation refers to a different public information set')
        rec_ids[(row['run_id'],row['budget'],row['arm'])]=(path,row['recommendation_sha256'])
        accepted=rec['accepted_keys'];selected=rec['recommended_keys'];grid=rec['upper_risk_grid']
        if (len(accepted)!=len(set(accepted)) or len(selected)!=len(set(selected))
                or any(type(k) is not int or not 0<=k<3125 for k in accepted)
                or not set(selected)<=set(accepted) or len(selected)>3
                or row['accepted_count']!=len(accepted) or row['empty']!=(not selected)):
            raise ValueError('Incomplete or inconsistent recommendation set')
        if rec['empty_parameter_intersection']:
            if grid or accepted or selected: raise ValueError('Empty parameter set produced a nonempty decision')
        else:
            if len(grid)!=3125 or any(type(v) is not int for v in grid): raise ValueError('Missing full integer risk grid')
            if accepted!=[i for i,v in enumerate(grid) if v<=0]: raise ValueError('Acceptance did not use the full upper-risk grid')
        if row['empty_parameter_intersection']!=rec['empty_parameter_intersection']:
            raise ValueError('Empty-set diagnostic differs from frozen decision')
        if row['support_branch_counts']!=rec['support_branch_counts']:
            raise ValueError('Support branch counts changed')
        h0=F(worlds[key[0]]['optimum_lower_exact']);hv=F(row['feasible_hypervolume_exact'])
        hp=F(prior['known_slopes']['optimum_lower_exact']) if key[2]==ARMS[0] else F(0)
        feasible=set(worlds[key[0]]['feasible_keys'])
        if row['unsafe'] is not any(k not in feasible for k in selected):
            raise ValueError('Unsafe indicator differs from the entire frozen recommendation')
        if hv!=union_hypervolume(models[key[2]]['objectives'],[k for k in selected if k in feasible]):
            raise ValueError('Feasible hypervolume differs from frozen recommended rectangles')
        if (not 0<=hv<=h0 or F(row['relative_hypervolume_exact'])!=hv/h0
                or F(row['feasible_hypervolume_loss_exact'])!=h0-hv or F(row['gain_from_own_prior_exact'])!=hv-hp):
            raise ValueError('Exact outcome/own-prior hypervolume mismatch')
        for field,value in [('relative_hypervolume',hv/h0),('feasible_hypervolume_loss',h0-hv),('own_prior_relative_hypervolume',hp/h0)]:
            close(row[field],value,field)
        if type(row['unsafe']) is not bool or type(row['empty']) is not bool: raise ValueError('Outcome flags must be boolean')
        if set(map(F,row['safe_quality_success']))!=set(RHOS): raise ValueError('A prescribed rho was omitted')
        for rho in RHOS:
            if row['safe_quality_success'][str(rho)] is not (not row['empty'] and not row['unsafe'] and hv>=rho*h0):
                raise ValueError('Safety and complete quality were not jointly required')
    # Every new decision of each path must have been recorded before evaluation.
    pending=None;saved=set();completed=[]
    with (source/'analysis_events.jsonl').open(encoding='utf-8') as handle:
        for line in handle:
            event=json.loads(line);kind=event['event'];run_id=event['run_id']
            if kind=='source_path_loaded':
                if pending is not None or run_id in completed or event['response_count']!=960: raise ValueError('Overlapping or repeated path')
                pending=run_id;saved=set()
            elif kind=='recommendation_saved':
                identity=(run_id,event['budget'],event['arm'])
                if run_id!=pending or identity in saved or identity not in rec_ids: raise ValueError('Incorrect decision event sequence')
                path,digest=rec_ids[identity]
                if inside(source,event['path'])!=path or event['sha256']!=digest: raise ValueError('Decision event hash differs')
                saved.add(identity)
            elif kind=='run_evaluated':
                if run_id!=pending or len(saved)!=6 or event['recommendations']!=6: raise ValueError('Evaluation preceded all six new decisions')
                completed.append(run_id);pending=None
            else: raise ValueError('Unexpected analysis event')
    if pending is not None or len(completed)!=192: raise ValueError('Incomplete analysis event log')
    cells={};descriptive=[]
    for cell in summary['cells']:
        key=cell['world_index'],cell['budget'],cell['arm'];selected=by_cell[key]
        if key in cells or len(selected)!=64 or cell['replications']!=64: raise ValueError('Invalid aggregate cell')
        cells[key]=cell
        entries=[(cell[name],[r[name] for r in selected]) for name in ('unsafe','empty')]
        entries +=[(cell['success'][str(rho)],[r['safe_quality_success'][str(rho)] for r in selected]) for rho in RHOS]
        for entry,flags in entries:
            k=sum(flags)
            if entry['count']!=k: raise ValueError('Reference count does not retain all seeds')
            close(entry['proportion'],k/64,'proportion')
            for observed,expected in zip(entry[CP_KEY],cp(k)): close(observed,expected,CP_KEY)
        unsafe=cell['unsafe']['count']
        close(cell['unsafe']['ordinary_unadjusted_one_sided_95_upper'],1. if unsafe==64 else beta.ppf(.95,unsafe+1,64-unsafe),'unsafe one-sided reference')
        values={metric:moments([r[metric] for r in selected]) for metric in METRICS}
        for metric,value in values.items():
            if 'mean_'+metric in cell: close(cell['mean_'+metric],value['mean'],'mean '+metric,tolerance=1e-9)
        branches=Counter()
        for row in selected: branches.update(row['support_branch_counts'])
        available=[r['risk_upper_excess_diagnostic'] for r in selected if r['risk_upper_excess_diagnostic'] is not None]
        if dict(branches)!=cell['support_branch_counts'] or len(available)!=cell['risk_grid_available_count']:
            raise ValueError('Support/risk-grid aggregate differs')
        if available: close(cell['mean_risk_upper_excess_on_available_grids'],statistics.fmean(x['mean_excess'] for x in available),'risk excess')
        elif cell['mean_risk_upper_excess_on_available_grids'] is not None: raise ValueError('Missing grids were imputed')
        descriptive.append({'world_index':key[0],'budget':key[1],'arm':key[2],'metrics':values,
            'safe_nonempty_count':sum(not r['empty'] and not r['unsafe'] for r in selected),
            'empty_parameter_intersection_count':sum(r['empty_parameter_intersection'] for r in selected),
            'risk_grid_available_count':len(available),'risk_excess_mean_on_available':None if not available else moments([x['mean_excess'] for x in available]),
            'interpretation':'descriptive_same_development_observations; no_selection_adjusted_confidence_statement'})
    method_keys=set()
    for pair in summary['paired_knowledge_comparisons']:
        w,n,rho=pair['world_index'],pair['budget'],F(pair['rho']);key=(w,n,rho)
        if key in method_keys or w not in worlds or n not in BUDGETS or rho not in RHOS: raise ValueError('Invalid method pair')
        method_keys.add(key)
        delta=[int(index[(w,n,ARMS[1],s)]['safe_quality_success'][str(rho)])-int(index[(w,n,ARMS[0],s)]['safe_quality_success'][str(rho)]) for s in range(64)]
        if [pair[x] for x in ('unknown_only_success','known_only_success','same_outcome')]!=[delta.count(1),delta.count(-1),delta.count(0)]:
            raise ValueError('Methods are not paired on the same observations')
        close(pair['paired_difference_unknown_minus_known'],statistics.fmean(delta),'method paired difference')
    existing_budget={(p['world_index'],p['arm'],p['low_budget'],p['high_budget'],F(p['rho'])):p for p in summary['paired_budget_comparisons']}
    if len(existing_budget)!=48: raise ValueError('Duplicate or missing adjacent-budget comparisons')
    all_budget=[]
    for w in range(3):
        for arm in ARMS:
            for lo,hi in combinations(BUDGETS,2):
                for rho in RHOS:
                    delta=[int(index[(w,hi,arm,s)]['safe_quality_success'][str(rho)])-int(index[(w,lo,arm,s)]['safe_quality_success'][str(rho)]) for s in range(64)]
                    row={'world_index':w,'arm':arm,'low_budget':lo,'high_budget':hi,'rho':str(rho),
                        'improved':delta.count(1),'worsened':delta.count(-1),'same':delta.count(0),'paired_difference':statistics.fmean(delta)}
                    if (lo,hi)!=(60,960):
                        saved=existing_budget[(w,arm,lo,hi,rho)]
                        if any(saved[x]!=row[x] for x in ('improved','worsened','same')): raise ValueError('Adjacent-budget pair differs')
                        close(saved['paired_difference'],row['paired_difference'],'budget difference')
                    row['scope']='same_path_descriptive_pair; no_new_samples'
                    all_budget.append(row)
    if len(information)!=6 or {(r['arm'],r['budget']) for r in information}!={(a,n) for a in ARMS for n in BUDGETS}:
        raise ValueError('Missing fixed-design information records')
    return {'protocol':protocol,'ready':ready,'summary':summary,'rows':rows,'information':information,'prior':prior,
            'geometry':geometry,'cells':cells,'descriptive_cells':descriptive,'all_budget_pairs':all_budget,'hashes':hashes}


def outward(value,places=3,upper=True):
    factor=Decimal(10)**places
    return format((Decimal(str(value))*factor).to_integral_value(rounding=ROUND_CEILING if upper else ROUND_FLOOR)/factor,f'.{places}f')


def probability_entry(entry):
    lo,hi=entry[CP_KEY]
    return f"{entry['count']}/64 [{outward(lo,upper=False)}, {outward(hi)}]"


def make_figures(output,data):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FixedLocator,FixedFormatter
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.titlesize':11,'legend.fontsize':9,
                         'pdf.fonttype':42,'ps.fonttype':42,'savefig.facecolor':'white'})
    cells=data['cells'];worlds={w['world_index']:w for w in data['geometry']['worlds']}
    def decorate(ax,w):
        ax.set_xscale('log',base=4);ax.set_xlim(48,1200);ax.set_ylim(-.025,1.025);ax.grid(alpha=.22)
        ax.xaxis.set_major_locator(FixedLocator(BUDGETS));ax.xaxis.set_major_formatter(FixedFormatter([str(n) for n in BUDGETS]))
        ax.set_xlabel('Number of original responses, N')
    fig,axes=plt.subplots(2,3,figsize=(12,7.2),sharex=True,sharey=True)
    for i,rho in enumerate((F(4,5),F(9,10))):
        for w in range(3):
            ax=axes[i,w]
            for j,arm in enumerate(ARMS):
                entries=[cells[(w,n,arm)]['success'][str(rho)] for n in BUDGETS]
                y=[r['proportion'] for r in entries]
                err=[[max(0,p-r[CP_KEY][0]) for p,r in zip(y,entries)],
                     [max(0,r[CP_KEY][1]-p) for p,r in zip(y,entries)]]
                ax.errorbar([n*(.965 if j==0 else 1.035) for n in BUDGETS],y,yerr=err,
                    color=COLORS[j],marker=('o','s')[j],capsize=3,linewidth=1.6,label=LABELS[arm])
            decorate(ax,w)
            ax.set_title(rf"$\theta={float(F(worlds[w]['theta'])):.2f},\ v={float(F(worlds[w]['variance'])):.1f}$; $\rho={float(rho):.1f}$")
            if w==0: ax.set_ylabel('Observed safe quality success proportion')
    handles,labels=axes[0,0].get_legend_handles_labels()
    fig.legend(handles,labels,loc='lower center',bbox_to_anchor=(.5,.052),ncol=2,frameon=False)
    fig.suptitle('Matched Gaussian regression: information and budget',y=.975,fontsize=13)
    fig.text(.5,.018,'Same development observations; 64 paired paths per condition.\nOrdinary 95% Clopper–Pearson reference intervals, unadjusted for method selection.',ha='center',fontsize=9)
    fig.subplots_adjust(left=.085,right=.99,top=.905,bottom=.20,hspace=.40,wspace=.15)
    for ext in ('png','pdf'): fig.savefig(output/f'safe_quality_budget.{ext}',dpi=200)
    plt.close(fig)
    fig,axes=plt.subplots(1,3,figsize=(12,4.4),sharey=True)
    for w,ax in enumerate(axes):
        for j,arm in enumerate(ARMS):
            ax.plot(BUDGETS,[cells[(w,n,arm)]['mean_relative_hypervolume'] for n in BUDGETS],
                    color=COLORS[j],marker=('o','s')[j],linewidth=1.7,label=LABELS[arm])
        hp=F(data['prior']['known_slopes']['optimum_lower_exact'])/F(worlds[w]['optimum_lower_exact'])
        ax.axhline(float(hp),color=COLORS[0],linestyle='--',linewidth=1.2,label='Known-slope zero-observation reference')
        ax.axhline(0,color=COLORS[1],linestyle=':',linewidth=1.2,label='Unknown-slope zero-observation reference')
        decorate(ax,w)
        ax.set_title(rf"$\theta={float(F(worlds[w]['theta'])):.2f},\ v={float(F(worlds[w]['variance'])):.1f}$")
    axes[0].set_ylabel('Mean feasible hypervolume / optimal hypervolume')
    handles,labels=axes[0].get_legend_handles_labels()
    fig.legend(handles,labels,loc='lower center',bbox_to_anchor=(.5,.055),ncol=2,frameon=False)
    fig.suptitle('Feasible recommendation quality, including all outcomes',y=.98,fontsize=13)
    fig.text(.5,.012,'Same development observations; descriptive means, not independent confirmation.',ha='center',fontsize=9)
    fig.subplots_adjust(left=.085,right=.99,top=.85,bottom=.32,wspace=.15)
    for ext in ('png','pdf'): fig.savefig(output/f'feasible_hypervolume_budget.{ext}',dpi=200)
    plt.close(fig)


def make_report(data):
    summary=data['summary'];counts=summary['counts'];worlds=data['geometry']['worlds']
    cells=sorted(summary['cells'],key=lambda c:(c['world_index'],c['budget'],ARMS.index(c['arm'])))
    details={(c['world_index'],c['budget'],c['arm']):c for c in data['descriptive_cells']}
    lines=['# 均值结构知识与预算：同数据匹配回归诊断','',
        '**这是旧开发观测上的事后选择分析，不是新增独立确认。** 两臂使用完全相同的原始响应与固定预算前缀。方法是在先前开发结果之后选择；普通二项参考区间未调整这种选择，也不是跨预算、世界或方法的同时保证。所有18个条件、四个rho和64个种子完整保留。','',
        '## 信息条件、计数与成本','',
        '五个决策坐标各五值，共3125个设计。N60/240/960覆盖1.92%/7.68%/30.72%。p1公开五个斜率对应的均值偏移，仅截距和方差倍率未知；p6只公开六个基函数、相对尺度和确定性目标，六个均值系数与方差倍率未知。两臂采用同类.975均值椭球和覆盖至少.975的方差上界（χ²下尾误差.025），并共同保留截距[-.7,-.2]、v∈[.5,1.6]。','',
        f"正式重读原响应{counts['formal_response_records_read']:,}条，来自{counts['runs_completed']}条原始路径；新推荐{summary['method_budget_records']}条。新模拟调用{counts['new_simulator_calls']}、新独立确认样本{counts['new_independent_confirmation_samples']}。另有准备前格式检查读取60条旧记录，该开销不是60个新样本。不能将两臂或三个嵌套预算再乘入独立样本数。",'',
        f"准备{summary['preparation_seconds']:.3f}秒，正式重放执行{summary['wall_seconds']:.3f}秒；统计更新{counts['statistics_seconds']:.3f}秒、推断{counts['inference_seconds']:.3f}秒、评价{counts['evaluation_seconds']:.3f}秒。总执行时间还包含输入输出等开销。",'',
        '| 世界 | 原位置theta | v | 精确最优H0 | p1零观测HV/H0 | p6零观测HV/H0 |','|---:|---:|---:|---|---:|---:|']
    for w in worlds:
        h0=F(w['optimum_lower_exact']);hp=F(data['prior']['known_slopes']['optimum_lower_exact'])
        lines.append(f"| {w['world_index']} | {w['theta']} | {w['variance']} | {h0} | {float(hp/h0):.6f} | 0 |")
    lines+=['','p6的五个斜率无界：任何非零控制均可被某个允许斜率变成不安全；全零控制在允许截距与方差下也不获保证，因此其零观测组合为空。零参照不同是知识差异的一部分，不能把p1原有的先验保护误当作学习增益。','',
        '| 模型 | N | rank | 残差自由度 | 全域h最小/平均/最大 | 加权设计条件数（诊断） | 方差估计CV |','|---|---:|---:|---:|---|---:|---:|']
    for r in sorted(data['information'],key=lambda x:(ARMS.index(x['arm']),x['budget'])):
        h='/'.join(f"{float(F(r[name])):.6g}" for name in ('minimum_prediction_variance_factor_exact','mean_prediction_variance_factor_exact','maximum_prediction_variance_factor_exact'))
        lines.append(f"| {SHORT[r['arm']]} | {r['budget']} | {r['rank_exact']} | {r['residual_degrees']} | {h} | {r['weighted_design_condition_number_diagnostic']:.5g} | {r['variance_estimator_cv']:.6f} |")
    lines+=['','## 完整安全质量结果','',
        '每格为成功次数/64及普通未调整双侧95% Clopper–Pearson参考区间，字段为`ordinary_unadjusted_95_binomial_reference`。端点依据保存的浮点值向外显示三位，不宣称其为可靠数值证明。方法事后选择后，不能赋予这些区间独立确认或选择后覆盖率解释。成功要求非空、全部推荐真实可行且HV≥rho H0；95%只是参考区间名义水平，不是用户应用要求。','',
        '| 世界 | N | 模型 | rho=.5 | rho=.8 | rho=.9 | rho=1 |','|---:|---:|---|---|---|---|---|']
    for c in cells:
        entries=' | '.join(probability_entry(c['success'][str(r)]) for r in RHOS)
        lines.append(f"| {c['world_index']} | {c['budget']} | {SHORT[c['arm']]} | {entries} |")
    lines+=['','![Safe quality across budgets](safe_quality_budget.png)','',
        '图只为清晰展示rho=.8/.9；四个目标均列于上表，没有按结果挑目标。水平微移仅区分两臂，真实N不变。误差线为同开发数据的普通未调整参考范围。','',
        '## 风险、弃权与质量损失','',
        '| 世界 | N | 模型 | 不安全推荐及参考区间 | 不安全率单侧95%参考上端 | 空推荐及参考区间 | 安全且非空/64 | 参数交集已证空/64 | 平均可行HV/H0 ± 样本SD | 平均HV损失 | 平均接受数 | 推断秒/次 |',
        '|---:|---:|---|---|---:|---|---:|---:|---|---:|---:|---:|']
    for c in cells:
        d=details[(c['world_index'],c['budget'],c['arm'])];m=d['metrics']['relative_hypervolume']
        lines.append(f"| {c['world_index']} | {c['budget']} | {SHORT[c['arm']]} | {probability_entry(c['unsafe'])} | {outward(c['unsafe']['ordinary_unadjusted_one_sided_95_upper'],6)} | {probability_entry(c['empty'])} | {d['safe_nonempty_count']}/64 | {d['empty_parameter_intersection_count']}/64 | {m['mean']:.6f} ± {m['sample_standard_deviation']:.6f} | {c['mean_feasible_hypervolume_loss']:.6f} | {c['mean_accepted_count']:.3f} | {c['mean_inference_seconds']:.5f} |")
    lines+=['','![Feasible hypervolume](feasible_hypervolume_budget.png)','',
        '真可行HV仅计算推荐中的真可行点；推荐若含不安全点，剩余可行HV不能把整次运行改判为安全成功。空推荐作为HV=0保留。均值、样本标准差及附表标准误仅作描述，后者不是选择后有效的置信区间。','',
        '## 全域预测误差与上界诊断','',
        '| 世界 | N | 模型 | 均值面RMSE均值 ± SD | 最大绝对均值误差均值 | 方差估计误差均值 ± SD | 风险数组有效数/64 | 可用数组平均风险上界超额 | 数值未定未接受设计总数 |',
        '|---:|---:|---|---|---:|---|---:|---:|---:|']
    for c in cells:
        d=details[(c['world_index'],c['budget'],c['arm'])];m=d['metrics'];a=m['mean_surface_rmse_diagnostic'];v=m['variance_estimate_error_diagnostic']
        excess=c['mean_risk_upper_excess_on_available_grids'];text='NA' if excess is None else f'{excess:.6f}'
        lines.append(f"| {c['world_index']} | {c['budget']} | {SHORT[c['arm']]} | {a['mean']:.6f} ± {a['sample_standard_deviation']:.6f} | {m['mean_surface_max_abs_error_diagnostic']['mean']:.6f} | {v['mean']:.6f} ± {v['sample_standard_deviation']:.6f} | {d['risk_grid_available_count']}/64 | {text} | {c['ambiguous_numeric_designs_abstained']} |")
    lines+=['','参数交集已证空时无风险数组；超额均值只在有数组运行中描述，分母已逐格报告，不将缺失数组填零。均值面误差与超额是后评价浮点诊断，不承担接受证明。`descriptive_statistics.json`保留各指标的均值、样本SD、描述性标准误和范围。','',
        '## 同数据两臂配对','',
        '差值为p6减p1，同世界、种子和N配对；不把两臂当独立样本。36项全部保留。','',
        '| 世界 | N | rho | 仅p6成功 | 仅p1成功 | 相同结局 | 成功比例配对差 |','|---:|---:|---:|---:|---:|---:|---:|']
    for p in summary['paired_knowledge_comparisons']:
        lines.append(f"| {p['world_index']} | {p['budget']} | {float(F(p['rho'])):g} | {p['unknown_only_success']} | {p['known_only_success']} | {p['same_outcome']} | {p['paired_difference_unknown_minus_known']:.6f} |")
    lines+=['','## 同路径全部预算配对','',
        '三个预算的三种配对均列出，共72项。48项相邻预算配对核对原汇总；另24项N60→960仅由同一完整结果表计算描述性差值。增加预算后的新增和丧失成功都保留。','',
        '| 世界 | 模型 | N变化 | rho | 新增成功 | 丧失成功 | 相同结局 | 成功比例配对差 |','|---:|---|---|---:|---:|---:|---:|---:|']
    for p in data['all_budget_pairs']:
        lines.append(f"| {p['world_index']} | {SHORT[p['arm']]} | {p['low_budget']}→{p['high_budget']} | {float(F(p['rho'])):g} | {p['improved']} | {p['worsened']} | {p['same']} | {p['paired_difference']:.6f} |")
    lines+=['','## 条件与限度','',
        '- 主比较仅p1与p6的匹配椭球。旧Student/chi-square矩形及端点noncentral-t方法属于历史参考，未混入这18格或两臂主图；不能把不同置信构造的差异全归因于知识移除。',
        '- 正确理想Gaussian、公开相对尺度、正确线性基、响应无关固定设计和事先固定规则/单N下，两个.025事件的并集界给delta=.05。它不是三个预算任意停止保证，也不是条件于本次开发数据选择方法后的覆盖保证；共享W不能用.975平方宣称更强结果。',
        '- 定向区间包住原始binary64所定义的精确WLS统计，并在全3125点计算风险上界；有限伪随机生成器没有因此成为理想实数Gaussian试验。经验错误率与数学条件必须分开。',
        '- p6未知的是这个正确、固定六项线性模型的系数。未知稀疏结构、未知异方差形状、随机双目标、模型失配和工程响应成本均未解决。三个固定世界不构成独立广泛问题分布。',
        '- N960仍只占30.72%且不是预算充足性保证。保留不利结果，并联合先验、全域预测误差、质量损失和成本评判。未声称达到Operations Research投稿完成标准。','',
        '本整理只核对既有记录、计数及普通二项参考端点；新模拟、原响应拟合、分布校准、事件积分和独立确认样本均为0。来源与完整性检查见`provenance.json`，全部描述统计和配对见独立JSON。','']
    return '\n'.join(lines)


def run(input_path,output_path):
    source=inside(ROOT,input_path);output=inside(ROOT,output_path)
    if not source.is_dir(): raise FileNotFoundError(source)
    if output.exists(): raise FileExistsError('Refusing to overwrite '+str(output))
    if output==ROOT or output.is_relative_to(source) or source.is_relative_to(output):
        raise ValueError('Input and new output must be disjoint research directories')
    data=verify_inputs(source)
    output.mkdir(parents=True,exist_ok=False)
    (output/'source_snapshot').mkdir();shutil.copyfile(__file__,output/'source_snapshot/summarize_regression_information.py')
    (output/'saved_inputs').mkdir()
    for name in ('protocol.json','ready.json','summary.json','information.json','prior_reference.json'):
        shutil.copyfile(source/name,output/'saved_inputs'/name)
    save(output/'provenance.json',{'input_directory':str(source),'input_hashes':data['hashes'],
        'formatter_sha256':sha(__file__),'executed_producer_hashes':data['summary']['new_source_hashes'],
        'retained_result_rows':1152,'retained_cells':18,'retained_rhos':[str(r) for r in RHOS],
        'complete_seed_sets_checked':True,'decision_before_evaluation_log_checked':True,
        'paired_knowledge_rows':36,'all_paired_budget_rows':72,'previous_adjacent_budget_rows_checked':48,
        'ordinary_unadjusted_CP_references_recomputed':True,'raw_response_values_not_parsed_or_refit':True,
        'historical_response_file_bytes_hashed_only':True,'new_simulator_calls':0,'new_response_draws':0,
        'new_calibrations':0,'new_event_integrals':0,'new_independent_confirmation_samples':0,
        'scope':'same_development_observations; post_development_selected_methods; no_selection_adjusted_or_independent_confirmation',
        'environment':{'python':sys.version}})
    save(output/'checked_summary.json',data['summary'])
    save(output/'descriptive_statistics.json',data['descriptive_cells'])
    save(output/'all_paired_budget_comparisons.json',data['all_budget_pairs'])
    (output/'REPORT.md').write_text(make_report(data),encoding='utf-8')
    make_figures(output,data)
    files={p.relative_to(output).as_posix():sha(p) for p in sorted(output.rglob('*')) if p.is_file()}
    save(output/'completion.json',{'status':'complete_descriptive_same_data_presentation','files':files,
        'source_results_sha256':data['hashes']['results.json'],'new_simulator_calls':0})
    return {'status':'complete','output':str(output),'rows':1152,'cells':18,'quality_levels':4,
        'knowledge_pairs':36,'budget_pairs':72,'new_simulator_calls':0}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,default=Path('outputs/regression_information_ablation'))
    parser.add_argument('--output',type=Path,default=Path('outputs/regression_information_summary'))
    args=parser.parse_args()
    print(json.dumps(run(args.input,args.output),ensure_ascii=False,indent=2))


if __name__=='__main__': main()
