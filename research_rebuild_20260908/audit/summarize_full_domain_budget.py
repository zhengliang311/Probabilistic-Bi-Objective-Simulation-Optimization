"""Read-only presentation of the complete, independently checked budget study.

No learner, sampler, calibration, or raw-response reader is imported. Missing
risk grids and missing lower bounds stay missing rather than becoming zero.
"""
from __future__ import annotations

import argparse
from collections import Counter
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path
import shutil
import time

ROOT = Path(__file__).resolve().parents[1]
VIEWS = (('existing_fixed_order',960),('greedy_information_order',960),('full_domain',3125))
RHOS = ('1/2','4/5','9/10','1')
CP_KEY = 'pointwise_95_clopper_pearson_interval'
LABELS = {'existing_fixed_order':'原固定序列960', 'greedy_information_order':'信息贪心序列960',
          'full_domain':'全域3125'}
ENGLISH = {'existing_fixed_order':'Fixed order, N=960',
           'greedy_information_order':'Information-based order, N=960',
           'full_domain':'Full domain, N=3125'}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def save(path,value):
    with Path(path).open('x',encoding='utf-8') as file:
        json.dump(value,file,ensure_ascii=False,indent=2,allow_nan=False)
        file.write('\n')


def require(condition,message):
    if not condition: raise ValueError(message)


def bound(base,relative):
    path=(base/relative).resolve()
    require(path.is_relative_to(base),'Artifact escaped its declared source directory')
    return path


def decimal(value,mode='nearest',digits=6):
    """Exact rational display; CP endpoints and p upper endpoints are directed."""
    value=F(value);factor=10**digits
    if mode=='upper':integer=math.ceil(value*factor)
    elif mode=='lower':integer=math.floor(value*factor)
    else:
        sign=-1 if value<0 else 1
        q,r=divmod(abs(value.numerator)*factor,value.denominator)
        integer=sign*(q+int(2*r>=value.denominator))
    sign='-' if integer<0 else '';integer=abs(integer)
    return f'{sign}{integer//factor}.{integer%factor:0{digits}d}'


def cp_text(entry):
    lo,hi=entry[CP_KEY]
    return f'[{decimal(lo,"lower")}, {decimal(hi,"upper")}]'


def check_structure(rows,summary):
    expected={(w,r,m,n) for w in range(3) for r in range(64) for m,n in VIEWS}
    found=[(r['world_index'],r['replication'],r['method'],r['budget']) for r in rows]
    require(len(rows)==576 and len(set(found))==576 and set(found)==expected,'Require all 576 distinct prescribed records')
    require(summary['status']=='completed','Study must be complete')
    require(len(summary['cells'])==9 and len(summary['budget_pairs'])==24 and len(summary['primary_tests'])==6,
            'Require all nine cells, 24 comparisons, and six primary tests')
    cells={(c['world_index'],c['method'],c['budget']):c for c in summary['cells']}
    require(set(cells)=={(w,m,n) for w in range(3) for m,n in VIEWS},'Missing or duplicate cell')
    pairs={(p['world_index'],p['prefix_method'],p['rho']) for p in summary['budget_pairs']}
    require(len(pairs)==24 and pairs=={(w,m,rho) for w in range(3) for m,_ in VIEWS[:2] for rho in RHOS},
            'Missing or duplicate paired comparison')
    require({(t['world_index'],t['prefix_method'],t['rho']) for t in summary['primary_tests']}
            =={(w,m,'9/10') for w in range(3) for m,_ in VIEWS[:2]},'Primary test family changed')
    for cell in cells.values():
        require(cell['replications']==64 and set(cell['success'])==set(RHOS),'All four quality targets are required')
        for entry in [cell['unsafe'],cell['empty'],*cell['success'].values()]:
            lo,hi=entry[CP_KEY]
            require(entry['replications']==64 and 0<=lo<=entry['count']/64<=hi<=1,
                    'Malformed pointwise interval or count')
    return cells


def scan_recommendations(source,rows,anomaly_path):
    hashes={};records=[];missing=[];unsafe=[];totals=Counter()
    max_grid_gap=None;max_saved_gap=None;anomaly_count=0
    by_cell={(w,m,n):Counter() for w in range(3) for m,n in VIEWS}
    with anomaly_path.open('x',encoding='utf-8') as anomalies:
        for row in sorted(rows,key=lambda r:(r['world_index'],r['replication'],r['budget'],r['method'])):
            identity={k:row[k] for k in ('world_index','replication','method','budget')}
            shard=bound(source,row['world_directory'])
            path=bound(shard,row['recommendation_path'])
            digest=sha(path)
            require(digest==row['recommendation_sha256'],'A saved recommendation changed')
            relative=path.relative_to(source).as_posix();hashes[relative]=digest
            rec=read(path)
            require(all(rec[k]==v for k,v in identity.items()),'Recommendation identity differs from results')
            require(rec['numerical_abstention']==row['numerical_abstention']
                    and rec['empty_parameter_intersection']==row['empty_parameter_intersection'],
                    'Whole-record numerical status differs from results')
            q=F(rec['risk_quantum_exact']);tol=F(rec['optimization_tolerance_exact'])
            require(q>0 and tol>0,'Invalid risk quantum or optimization tolerance')
            upper=rec['upper_risk_grid'];lower=rec['lower_risk_grid']
            converged=rec['optimization_converged'];evaluations=rec['evaluations_per_design']
            gaps=rec['per_design_gap_grid'];tangents=rec['tangent_counts_per_design']
            size=len(upper)
            require(all(len(x)==size for x in (lower,converged,evaluations,gaps,tangents)),
                    'Risk and resource vectors have inconsistent lengths')
            require(size in (0,3125),'A partial candidate pool is not a complete risk grid')
            require(size or rec['numerical_abstention'] or rec['empty_parameter_intersection'],
                    'An absent risk grid lacks a whole-record status')
            require(size==row['complete_risk_grid_design_count'],'Risk-grid count differs from summary input')
            accepted=set(rec['accepted_keys']);recommended=set(rec['recommended_keys'])
            require(recommended<=accepted and accepted=={i for i,u in enumerate(upper) if u<=0},
                    'Accepted keys are inconsistent with the saved upper risk bounds')
            require(len(accepted)==row['accepted_count'],'Accepted count differs from results')
            require(sum(evaluations)==row['reliable_point_evaluations'],'Saved evaluation cost differs from results')
            cell=by_cell[identity['world_index'],identity['method'],identity['budget']]
            local=Counter(actual_grid_entries=size,absent_grid_entries=3125-size,
                          reliable_point_evaluations=sum(evaluations),tangent_count=sum(tangents),
                          whole_record_numerical_abstentions=int(rec['numerical_abstention']),
                          empty_parameter_intersections=int(rec['empty_parameter_intersection']))
            if size==0:
                missing.append(identity|{'recommendation_path':relative,'recommendation_sha256':digest,
                    'status':rec['status'],'absent_grid_entries':3125})
            if row['unsafe']:
                unsafe.append(identity|{'recommendation_path':relative,'recommendation_sha256':digest,
                    'recommended_keys':rec['recommended_keys'],'nonconverged_design_count':rec['nonconverged_design_count'],
                    'missing_finite_lower_count':rec['missing_finite_lower_count']})
            for key,(lo,hi,done,evaluated,gap,tangent) in enumerate(zip(lower,upper,converged,evaluations,gaps,tangents)):
                require(type(hi) is int and (lo is None or type(lo) is int) and type(done) is bool,
                        'Risk endpoints or convergence flags have wrong types')
                require(type(evaluated) is int and 1<=evaluated<=rec['max_evaluations_per_design']
                        and type(tangent) is int and 0<=tangent<=evaluated,'Invalid bounded evaluation cost')
                if lo is None:
                    require(gap is None and not done,'Missing lower bound cannot establish finite convergence')
                    local['missing_finite_lower_entries']+=1
                    sign='missing_lower'
                else:
                    require(lo<=hi and gap==hi-lo,'Risk interval is reversed or gap inconsistent')
                    width=(hi-lo)*q
                    max_grid_gap=width if max_grid_gap is None else max(max_grid_gap,width)
                    local['finite_lower_entries']+=1
                    sign='upper_nonpositive' if hi<=0 else ('lower_positive' if lo>0 else 'crosses_zero')
                    if done: require(width<=tol+2*q,'Converged saved gap exceeds its quantization allowance')
                local['all_'+sign]+=1
                if not done:
                    local['nonconverged_designs']+=1;local['nonconverged_'+sign]+=1
                    local['nonconverged_accepted']+=int(key in accepted)
                    local['nonconverged_recommended']+=int(key in recommended)
                    anomaly=identity|{'design_key':key,'recommendation_path':relative,
                        'recommendation_sha256':digest,'lower_grid':lo,'upper_grid':hi,
                        'risk_quantum_exact':str(q),'lower_exact':None if lo is None else str(lo*q),
                        'upper_exact':str(hi*q),'quantized_gap_exact':None if lo is None else str((hi-lo)*q),
                        'sign_status':sign,'accepted':key in accepted,'recommended':key in recommended,
                        'point_evaluations':evaluated,'tangent_count':tangent}
                    anomalies.write(json.dumps(anomaly,ensure_ascii=False,allow_nan=False)+'\n')
                    anomaly_count+=1
            require(local['nonconverged_designs']==rec['nonconverged_design_count']==row['nonconverged_design_count'],
                    'Unmet-precision count differs across saved records')
            require(local['missing_finite_lower_entries']==rec['missing_finite_lower_count']==row['missing_finite_lower_count'],
                    'Missing-lower count differs across saved records')
            if rec['max_unrounded_gap_exact'] is not None:
                candidate=F(rec['max_unrounded_gap_exact'])
                require(candidate>=0,'Negative saved gap')
                max_saved_gap=candidate if max_saved_gap is None else max(max_saved_gap,candidate)
            totals.update(local);cell.update(local)
            records.append(identity|{'recommendation_path':relative,'recommendation_sha256':digest,
                'status':rec['status'],'counts':dict(local),'inference_seconds':rec['inference_seconds'],
                'maximum_saved_unrounded_gap_exact':rec['max_unrounded_gap_exact']})
    require(len(hashes)==576,'Recommendation paths were reused')
    return {'maximum_possible_risk_entries':576*3125,'recommendations_checked':576,
            'counts':dict(totals),'maximum_finite_quantized_gap_exact':None if max_grid_gap is None else str(max_grid_gap),
            'maximum_reported_unrounded_gap_exact':None if max_saved_gap is None else str(max_saved_gap),
            'absent_grid_records':missing,'unsafe_recommendations':unsafe,
            'nonconverged_rows_saved':anomaly_count,
            'cells':[{'world_index':w,'method':m,'budget':n,'counts':dict(by_cell[w,m,n])}
                     for w in range(3) for m,n in VIEWS],
            'records':records,'recommendation_hashes':hashes,
            'scope':'Saved-grid inspection only; finite positive lower bound proves rule rejection, not actual infeasibility. No likelihood, point support, sufficient statistics, or raw response was recomputed.'}


def figure_data(summary):
    cells={(c['world_index'],c['method'],c['budget']):c for c in summary['cells']}
    return {'figure_stem':'safe_quality_by_view','world_indices':[0,1,2],'rho_order':list(RHOS),
            'views':[{'method':m,'budget':n,'label':ENGLISH[m]} for m,n in VIEWS],
            'series':[{'world_index':w,'method':m,'budget':n,
                'success':[{'rho':rho,**cells[w,m,n]['success'][rho]} for rho in RHOS]}
                for w in range(3) for m,n in VIEWS],
            'interval_scope':'Pointwise 95% Clopper-Pearson intervals; not simultaneous.',
            'pairing_scope':'The three views share observations within each world and replication.'}


def draw_figure(data,output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'svg.fonttype':'none'})
    colors=('#2166ac','#15865d','#d66b14');markers=('o','s','^')
    fig,axes=plt.subplots(1,3,figsize=(14.4,4.7),sharey=True)
    lookup={(s['world_index'],s['method']):s for s in data['series']}
    for w,ax in enumerate(axes):
        for j,(method,_) in enumerate(VIEWS):
            entries=lookup[w,method]['success'];x=[i+(j-1)*.18 for i in range(4)]
            y=[v['count']/64 for v in entries]
            err=[[v-entry[CP_KEY][0] for v,entry in zip(y,entries)],
                 [entry[CP_KEY][1]-v for v,entry in zip(y,entries)]]
            ax.errorbar(x,y,yerr=err,fmt=markers[j],color=colors[j],capsize=3,
                        markersize=5,label=ENGLISH[method],elinewidth=1.2)
        ax.set_title(f'World {w+1}');ax.set_xticks(range(4),['0.5','0.8','0.9','1.0'])
        ax.set_xlabel(r'Quality target $\rho$');ax.set_ylim(-.025,1.025)
        ax.set_xlim(-.45,3.45);ax.grid(axis='y',alpha=.22)
        ax.spines[['top','right']].set_visible(False)
    axes[0].set_ylabel('Safe quality success proportion')
    handles,labels=axes[0].get_legend_handles_labels()
    fig.legend(handles,labels,loc='upper center',ncol=3,bbox_to_anchor=(.5,1.0),frameon=False)
    fig.text(.5,.025,'Pointwise 95% Clopper–Pearson intervals; paired views share the same observations.',
             ha='center',fontsize=9)
    fig.subplots_adjust(left=.065,right=.99,top=.82,bottom=.18,wspace=.16)
    for extension in ('png','svg'):
        fig.savefig(output/f'safe_quality_by_view.{extension}',dpi=200)
    plt.close(fig)


def render(summary,numeric):
    tests=summary['primary_tests'];cells=summary['cells']
    improved=sum(t['reject'] and t['full_only_success']>t['prefix_only_success'] for t in tests)
    worsened=sum(t['reject'] and t['full_only_success']<t['prefix_only_success'] for t in tests)
    lines=['# 全域观测预算与安全推荐质量', '',
        '这是完整预定义新观测研究的结果整理，不是投稿完成声明。全部情形、质量水平及不利结果均保留。', '',
        f'在预先规定的六项ρ=0.9比较中，全域预算有{improved}项经Holm校正显著提高安全质量成功率，'
        f'有{worsened}项显著降低，另{6-improved-worsened}项未拒绝相等。未拒绝相等不等于证明等效，'
        '显著改善也不等于已达到某个应用所需的绝对成功率。', '',
        '问题为五个决策维度、每维五个值，共3125个离散设计；六个未知均值系数和未知方差倍率，'
        '已知相对异方差函数，两个确定性目标，推荐容量至多三。每个情形64个新噪声重复，'
        '比较原固定序列960、信息贪心序列960和唯一的全域3125推荐。全域结果不能复制成两条独立方法。', '',
        '成功定义为推荐非空、全部推荐点真实可行，且可行部分的超体积达到真实最优值的指定比例。'
        '平均可行超体积须与不安全推荐次数同时解读，不能把含不安全点的集合当作安全质量成功。', '',
        '![Safe quality success by observation view](safe_quality_by_view.png)', '',
        '## 六项主要配对检验', '',
        '每项使用同一情形的64个配对重复。双侧精确条件McNemar检验仅对ρ=0.9的六项比较作Holm校正，'
        '共同族错误率为0.05。下表p值向上显示六位；判定仍用保存的精确有理数，完整值见checked_summary.json。', '',
        '| 情形 | 960对照 | 仅全域成功 | 仅前缀成功 | 原始p↑ | Holm p↑ | 判定 |',
        '|---:|---|---:|---:|---:|---:|---|']
    for t in tests:
        direction='全域显著提高' if t['reject'] and t['full_only_success']>t['prefix_only_success'] else (
            '全域显著降低' if t['reject'] else '未拒绝相等')
        lines.append(f"| {t['world_index']+1} | {LABELS[t['prefix_method']]} | {t['full_only_success']} | "
            f"{t['prefix_only_success']} | {decimal(t['p_exact'],'upper')} | {decimal(t['adjusted_p_exact'],'upper')} | {direction} |")
    lines+=['','## 全部九组与四个质量水平','',
        '次数分母均为64；方括号为逐条件95% Clopper–Pearson区间，小数显示向外六位。'
        '区间不同时覆盖整张表；图中误差棒也不是置信带。', '',
        '| 情形 | 观测视图 | ρ | 成功次数 | 成功率 | 点态95%区间 |',
        '|---:|---|---:|---:|---:|---|']
    for c in cells:
        for rho in RHOS:
            v=c['success'][rho]
            lines.append(f"| {c['world_index']+1} | {LABELS[c['method']]} | {float(F(rho)):g} | {v['count']} | "
                         f"{decimal(F(v['count'],64))} | {cp_text(v)} |")
    lines+=['','## 安全、空推荐和可行超体积','',
        '| 情形 | 视图 | 不安全数[点态95%区间] | 空推荐数[点态95%区间] | 平均可行HV | 平均HV/H0 | HV/H0标准差 | HV/H0均值标准误 | 平均HV损失 |',
        '|---:|---|---|---|---:|---:|---:|---:|---:|']
    for c in cells:
        stats=c['relative_hypervolume_statistics']
        lines.append(f"| {c['world_index']+1} | {LABELS[c['method']]} | {c['unsafe']['count']} {cp_text(c['unsafe'])} | "
            f"{c['empty']['count']} {cp_text(c['empty'])} | {decimal(c['mean_feasible_hypervolume_exact'])} | "
            f"{decimal(c['mean_relative_hypervolume_exact'])} | {decimal(stats['sample_standard_deviation'])} | "
            f"{decimal(stats['pointwise_monte_carlo_standard_error'])} | {decimal(c['mean_feasible_hypervolume_loss_exact'])} |")
    lines+=['','不安全率的单侧95%参考上端、全部均值/标准差/标准误/范围和精确均值都保存在checked_summary.json。'
        '这些Monte Carlo离散性描述不替代单次推荐的理论安全保证。', '',
        '## 全部24项预算配对','',
        '差值方向一律为全域3125减对应960视图。其余三个ρ仅作预先规定的次要比较，不另加入主要检验族。'
        '可行HV变差次数按同一重复的实际差值计，不能因总体均值提高而删去。', '',
        '| 情形 | 960对照 | ρ | 双成功 | 仅全域成功 | 仅前缀成功 | 双失败 | 成功率差 | 平均HV/H0差 | HV变差/相同/改善 |',
        '|---:|---|---:|---:|---:|---:|---:|---:|---:|---|']
    for p in summary['budget_pairs']:
        lines.append(f"| {p['world_index']+1} | {LABELS[p['prefix_method']]} | {float(F(p['rho'])):g} | "
            f"{p['both_success']} | {p['full_only_success']} | {p['prefix_only_success']} | {p['both_failure']} | "
            f"{decimal(p['paired_difference_exact'])} | {decimal(p['paired_relative_hypervolume_difference_exact'])} | "
            f"{p['feasible_hypervolume_worsened_count']}/{p['feasible_hypervolume_equal_count']}/{p['feasible_hypervolume_improved_count']} |")
    lines+=['','## 保存的数值状态与实际计算范围','',
        '| 情形 | 视图 | 空参数交集 | 整体数值弃权 | 歧义候选弃权 | 未达精度候选 | 缺有限下界 | 实际风险条目 | 可靠点评价 |',
        '|---:|---|---:|---:|---:|---:|---:|---:|---:|']
    for c in cells:
        names=('empty_parameter_intersection_count','numerical_abstention_count',
               'ambiguous_numeric_designs_abstained','nonconverged_design_count_total',
               'missing_finite_lower_count_total','complete_risk_grid_design_count_total','reliable_point_evaluations_total')
        lines.append(f"| {c['world_index']+1} | {LABELS[c['method']]} | "+' | '.join(str(c[k]) for k in names)+' |')
    total=numeric['counts']
    lines+=['',f"576份推荐最多对应{numeric['maximum_possible_risk_entries']}个风险条目；实际保存{total.get('actual_grid_entries',0)}个，"
        f"整记录缺失{total.get('absent_grid_entries',0)}个。实际网格中有限下界{total.get('finite_lower_entries',0)}个，"
        f"缺有限下界{total.get('missing_finite_lower_entries',0)}个；没有把缺失项补为零。", '',
        f"未达优化精度共{total.get('nonconverged_designs',0)}个方向：有限正下界{total.get('nonconverged_lower_positive',0)}个，"
        f"非正上界{total.get('nonconverged_upper_nonpositive',0)}个，跨零{total.get('nonconverged_crosses_zero',0)}个，"
        f"缺下界{total.get('nonconverged_missing_lower',0)}个；其中被接受{total.get('nonconverged_accepted',0)}个，"
        f"进入终端推荐{total.get('nonconverged_recommended',0)}个。全部条目在nonconverged_designs.jsonl保留。", '',
        '有限正下界说明原规则的风险最大值严格为正，足以排除相应候选；这不证明该候选真实不可行。'
        '未达精度但可靠上端非正仍可合法接受；数值未收敛不自动代表安全错误。风险格间距含向上/向下量化影响，'
        '不等同未量化的优化误差。完整最大值和逐记录状态见numerical_status.json。', '',
        '## 响应成本与时间','',
        f"新增标量响应{summary['new_scalar_responses']}，新增推荐{summary['new_recommendations']}；"
        f"统计更新及视图读取分别为{summary['new_statistics_updates']}和{summary['view_response_reads']}，"
        f"不同方法-键读取{summary['unique_method_key_reads']}，重复预算视图读取{summary['repeated_budget_view_reads']}。"
        '每情形/重复只生成3125条响应，两个960前缀共享其中的对应响应，不构成额外抽样。没有独立终端复验。', '',
        '三个情形执行主体秒数：'+', '.join(f'{x:.3f}' for x in summary['world_body_seconds'])+'。'
        f"最早开始至最后结束跨度{summary['observed_execution_span_seconds']:.3f}秒，"
        f"逐推荐推断时间之和{summary['inference_seconds_sum']:.3f}秒。并发进程的时间存在重叠，二者不能互换。", '',
        '## 科学范围','',
        '单个规定N、固定且与响应无关的满秩设计、理想Gaussian模型、已知相对尺度和正确参数范围下，'
        '联合似然推断的安全误差控制为0.05。这不是三种视图同时安全、任意停止、未知异方差函数、'
        '非Gaussian响应或随机目标下的保证。PCG64流身份不证明理想独立性，浮点运算与可靠数值包络也不能替代该随机模型假设。', '',
        '全域预算达到每个设计一次观测，仍不是每点成功概率的无限精度估计；不同视图分享数据，因此不应将576份推荐'
        '作为576个独立重复。六项配对检验回答相对改变，不能将数学示例中的0.95当作未经给定的应用要求。'
        '本轮未改变学习模型或推荐算法，也不构成原未知稀疏函数、随机双目标与真实工程问题的完整验证。', '']
    return '\n'.join(lines)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input','--source',dest='source',type=Path,default=ROOT/'outputs/full_domain_budget_performance')
    parser.add_argument('--audit',type=Path,default=ROOT/'reviews/full_domain_budget_output_independent_audit.json')
    parser.add_argument('--output',type=Path,default=ROOT/'outputs/full_domain_budget_summary')
    args=parser.parse_args()
    source=args.source.resolve();output=args.output.resolve();audit_path=args.audit.resolve()
    require(source.is_relative_to(ROOT) and output.is_relative_to(ROOT) and audit_path.is_relative_to(ROOT),
            'All inputs and the new report directory must stay inside research root')
    if output.exists(): raise FileExistsError(output)
    completion=read(source/'complete.json');audit=read(audit_path)
    require(completion['status']=='completed' and audit['status']=='passed'
            and audit['audit_unresolved_count']==0,'Complete study and passed full independent audit required')
    require(audit['prepared_ready_sha256']==completion['ready_sha256']==sha(source/'ready.json'),
            'Independent audit refers to another prepared study')
    for name in ('results','summary'):
        require(sha(source/f'{name}.json')==completion[f'{name}_sha256']==audit[f'{name}_sha256'],
                'Completed results changed or differ from the independent audit')
    rows=read(source/'results.json');summary=read(source/'summary.json')
    check_structure(rows,summary)
    output.mkdir(parents=True,exist_ok=False)
    started=time.monotonic()
    try:
        numeric=scan_recommendations(source,rows,output/'nonconverged_designs.jsonl')
        hashes=numeric.pop('recommendation_hashes')
        save(output/'recommendation_hashes.json',hashes)
        save(output/'numerical_status.json',numeric)
        save(output/'checked_summary.json',summary)
        data=figure_data(summary);save(output/'figure_data.json',data)
        draw_figure(data,output)
        with (output/'REPORT.md').open('x',encoding='utf-8') as file:file.write(render(summary,numeric))
        shutil.copyfile(__file__,output/'summary_source.py')
        shutil.copyfile(audit_path,output/'independent_audit.json')
        source_hashes={name:sha(source/name) for name in ('complete.json','ready.json','protocol.json',
                                                       'results.json','summary.json','calibration.json')}
        provenance={'status':'complete_read_only_presentation','source_directory':source.relative_to(ROOT).as_posix(),
            'source_hashes':source_hashes,'independent_audit_path':audit_path.relative_to(ROOT).as_posix(),
            'independent_audit_sha256':sha(audit_path),'summary_source_sha256':sha(__file__),
            'recommendation_hash_manifest_sha256':sha(output/'recommendation_hashes.json'),
            'recommendations_read':576,'raw_response_values_read':0,'new_simulator_calls':0,
            'new_calibration_evaluations':0,'new_inference_calls':0,'new_recommendations':0,
            'display_scope':'CP endpoints directed outward to six decimals relative to saved endpoints; p values upward to six decimals; other rational means nearest with half ties away from zero; exact values retained in JSON',
            'elapsed_seconds':time.monotonic()-started}
        save(output/'provenance.json',provenance)
        files={p.relative_to(output).as_posix():sha(p) for p in sorted(output.iterdir()) if p.is_file()}
        save(output/'completion.json',{'status':'complete_read_only_presentation','files':files,
            'results_sha256':source_hashes['results.json'],'summary_sha256':source_hashes['summary.json'],
            'new_simulator_calls':0,'new_inference_calls':0})
    except BaseException as exc:
        save(output/'failure.json',{'status':'failed','exception_type':type(exc).__name__,
             'exception':str(exc),'elapsed_seconds':time.monotonic()-started,
             'new_simulator_calls':0,'new_inference_calls':0})
        raise
    print(json.dumps({'status':'complete_read_only_presentation','output':str(output),
                      'recommendations_read':576,'new_simulator_calls':0},ensure_ascii=False))


if __name__=='__main__':main()
