"""Read completed medium-domain results and write a separate report and figures.

No inference, calibration, raw-response generation, or simulator is imported.
All prescribed worlds, seeds, budgets, methods and quality levels are retained.
Run only after completion and independent inspection of the source study.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from decimal import Decimal, ROUND_FLOOR, ROUND_CEILING
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys

from scipy.stats import beta


ROOT = Path(__file__).resolve().parents[1]
BUDGETS = (60, 240, 960)
RHOS = (F(1, 2), F(4, 5), F(9, 10), F(1))
METHODS = ('student_chi_square_rectangle', 'endpoint_noncentral_t_band')
LABELS = {'student_chi_square_rectangle': 'Student/chi-square rectangle',
          'endpoint_noncentral_t_band': 'Endpoint noncentral-t band'}
SHORT = {'student_chi_square_rectangle': '矩形', 'endpoint_noncentral_t_band': '端点'}
COLORS = ('#1261A0', '#D55E00')


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1024*1024), b''):
            digest.update(block)
    return digest.hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def save(path, value):
    with Path(path).open('x', encoding='utf-8') as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write('\n')


def inside(root, value):
    candidate = Path(value)
    path = (candidate if candidate.is_absolute() else root/candidate).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError('A path escapes its declared workspace/source directory')
    return path


def cp(count, total):
    return (0.0 if count == 0 else float(beta.ppf(.025, count, total-count+1)),
            1.0 if count == total else float(beta.ppf(.975, count+1, total-count)))


def require_close(actual, expected, name, tolerance=2e-12):
    if not math.isfinite(float(actual)) or abs(float(actual)-float(expected)) > tolerance:
        raise ValueError(f'Saved aggregate disagrees with complete rows: {name}')


def verify_inputs(source):
    """Check completeness, source identities and all aggregates without refitting."""
    if (source/'failure.json').exists():
        raise ValueError('A failed study cannot be rendered as a complete performance panel')
    protocol, ready, geometry, summary, rows, information = [load(source/name) for name in
        ('protocol.json', 'ready.json', 'geometry.json', 'summary.json', 'results.json', 'information.json')]
    if tuple(protocol['budgets']) != BUDGETS or tuple(protocol['methods']) != METHODS:
        raise ValueError('The prescribed budgets/methods do not match this formatter')
    if tuple(map(F, protocol['rhos'])) != RHOS or protocol['seeds'] != list(range(64)):
        raise ValueError('Every prescribed quality level and seed is required')
    if len(protocol['fixed_worlds']) != 3 or F(protocol['beta']) != F(9,10) or F(protocol['delta']) != F(1,20):
        raise ValueError('Unexpected world count or per-look risk specification')
    if len(protocol['public_problem']['controls']) != 3125 or len(set(protocol['order'])) != 3125:
        raise ValueError('The complete 3125-design domain/order is required')
    if any(len(x) != 5 or any(type(v) is not int or not 0 <= v <= 4 for v in x)
           for x in protocol['public_problem']['controls']):
        raise ValueError('Unexpected control coordinates')
    if len(set(map(tuple,protocol['public_problem']['controls']))) != 3125:
        raise ValueError('Duplicate controls in the declared full domain')
    if set(protocol['order']) != set(range(3125)):
        raise ValueError('Design order is not a complete permutation')
    hashes = {}
    for name in ('protocol.json','ready.json','calibration.json','information.json','geometry.json',
                 'results.json','summary.json','events.jsonl','started.json'):
        hashes[name] = sha(source/name)
    for name, expected in ready['input_hashes'].items():
        if sha(inside(source,name)) != expected:
            raise ValueError('Prepared study input changed: '+name)
    if summary['protocol_sha256'] != hashes['protocol.json'] or summary['ready_sha256'] != hashes['ready.json']:
        raise ValueError('Completion summary refers to different prepared inputs')
    if summary['events_sha256'] != hashes['events.jsonl']:
        raise ValueError('Recorded response/decision log changed')
    if summary['source_hashes'] != ready['source_hashes'] or protocol['source_hashes'] != ready['source_hashes']:
        raise ValueError('Saved source identities disagree')
    for name, expected in ready['source_hashes'].items():
        if sha(inside(source/'source_snapshot',name)) != expected:
            raise ValueError('Historical source snapshot changed: '+name)
    # Current checkout source may legitimately have moved on; it is not used
    # to authenticate what the completed study actually ran.
    counts = summary['counts']
    if (counts['reserved'] != 184320 or counts['completed'] != 184320 or counts['runs_completed'] != 192
            or counts['independent_evaluation_calls'] != 0 or summary['method_budget_records'] != 1152):
        raise ValueError('Incomplete or unexpected primitive-call totals')
    if len(rows) != 1152 or len(summary['cells']) != 18 or len(summary['paired_method_success']) != 36 or len(summary['paired_budget_success']) != 48:
        raise ValueError('Incomplete prescribed result or comparison tables')
    world_map = {w['world_index']:w for w in geometry['worlds']}
    if set(world_map) != {0,1,2}:
        raise ValueError('Missing or duplicated source world')
    for w, world in world_map.items():
        if tuple(map(F,protocol['fixed_worlds'][w])) != (F(world['theta']),F(world['variance'])):
            raise ValueError('World parameters do not match the prepared design')
        if F(world['optimum_lower_exact']) <= 0 or world['optimum_lower_exact'] != world['optimum_upper_exact'] or world['uncertain_keys']:
            raise ValueError('An unresolved/zero oracle reference cannot be silently substituted')
    by_cell, identities = defaultdict(list), {}
    for row in rows:
        identity = row['world_index'],row['budget'],row['method'],row['seed']
        if (identity in identities or identity[0] not in world_map or identity[1] not in BUDGETS
                or identity[2] not in METHODS or type(identity[3]) is not int or not 0 <= identity[3] < 64):
            raise ValueError('Duplicated or non-prescribed result identity')
        identities[identity] = row
        by_cell[identity[:3]].append(row)
        if row['run_id'] != f'world{identity[0]}_seed{identity[3]:02d}':
            raise ValueError('Run identity does not match its paired cell')
        if sha(inside(source,row['recommendation_path'])) != row['recommendation_sha256']:
            raise ValueError('Saved recommendation changed')
        h0 = F(world_map[identity[0]]['optimum_lower_exact'])
        hp = F(geometry['prior']['optimum_lower_exact'])
        hv = F(row['feasible_hypervolume_exact'])
        if not 0 <= hv <= h0 or F(row['relative_hypervolume_exact']) != hv/h0 or F(row['feasible_hypervolume_loss_exact']) != h0-hv:
            raise ValueError('Inconsistent exact hypervolume metrics')
        if F(row['prior_gain_exact']) != hv-hp:
            raise ValueError('Prior gain refers to a different zero-observation reference')
        if type(row['unsafe']) is not bool or type(row['empty']) is not bool:
            raise ValueError('Outcome indicators must be actual booleans')
        require_close(row['relative_hypervolume'],hv/h0,'relative hypervolume')
        require_close(row['feasible_hypervolume_loss'],h0-hv,'hypervolume loss')
        require_close(row['prior_relative_hypervolume'],hp/h0,'prior ratio')
        if set(map(F,row['safe_quality_success'])) != set(RHOS):
            raise ValueError('Missing prescribed quality outcomes')
        for rho in RHOS:
            expected = not row['empty'] and not row['unsafe'] and hv >= rho*h0
            if row['safe_quality_success'][str(rho)] is not expected:
                raise ValueError('Success classification does not use the complete safe outcome')
    cells = {}
    for cell in summary['cells']:
        key = cell['world_index'],cell['budget'],cell['method']
        selected = by_cell[key]
        if key in cells or len(selected) != 64 or cell['replications'] != 64:
            raise ValueError('Incomplete/duplicated aggregate cell')
        cells[key] = cell
        metrics = [(name,cell[name],[r[name] for r in selected]) for name in ('unsafe','empty')]
        metrics += [(str(rho),cell['success'][str(rho)],[r['safe_quality_success'][str(rho)] for r in selected]) for rho in RHOS]
        for name, recorded, indicators in metrics:
            count = sum(indicators)
            if recorded['count'] != count:
                raise ValueError('Count differs from all 64 retained seeds')
            require_close(recorded['proportion'],count/64,name+' proportion')
            for actual, expected in zip(recorded['pointwise_two_sided_95_cp'],cp(count,64)):
                require_close(actual,expected,name+' CP endpoint')
        unsafe = cell['unsafe']['count']
        require_close(cell['unsafe']['pointwise_one_sided_95_upper'],
            1.0 if unsafe==64 else beta.ppf(.95,unsafe+1,64-unsafe),'one-sided unsafe bound')
        for name in ('relative_hypervolume','feasible_hypervolume_loss','accepted_count','prior_relative_hypervolume','inference_seconds'):
            require_close(cell['mean_'+name],sum(r[name] for r in selected)/64,'mean '+name,tolerance=1e-10)
    method_ids, budget_ids = set(), set()
    for paired in summary['paired_method_success']:
        w,n,rho = paired['world_index'],paired['budget'],F(paired['rho'])
        key=w,n,rho
        if key in method_ids or w not in world_map or n not in BUDGETS or rho not in RHOS:
            raise ValueError('Invalid/duplicate method comparison')
        method_ids.add(key)
        delta=[int(identities[(w,n,METHODS[1],s)]['safe_quality_success'][str(rho)])-
               int(identities[(w,n,METHODS[0],s)]['safe_quality_success'][str(rho)]) for s in range(64)]
        if [paired[x] for x in ('band_only_success','rectangle_only_success','same_outcome')] != [delta.count(1),delta.count(-1),delta.count(0)]:
            raise ValueError('Method pairing is not within the same world/seed/budget')
        require_close(paired['paired_mean_difference'],sum(delta)/64,'paired method difference')
    for paired in summary['paired_budget_success']:
        w,m,lo,hi,rho = paired['world_index'],paired['method'],paired['low_budget'],paired['high_budget'],F(paired['rho'])
        key=w,m,lo,hi,rho
        if key in budget_ids or w not in world_map or m not in METHODS or (lo,hi) not in ((60,240),(240,960)) or rho not in RHOS:
            raise ValueError('Invalid/duplicate adjacent-budget comparison')
        budget_ids.add(key)
        delta=[int(identities[(w,hi,m,s)]['safe_quality_success'][str(rho)])-
               int(identities[(w,lo,m,s)]['safe_quality_success'][str(rho)]) for s in range(64)]
        if [paired[x] for x in ('improved_count','worsened_count','same_count')] != [delta.count(1),delta.count(-1),delta.count(0)]:
            raise ValueError('Budget pairing is not within the same world/seed/method')
        require_close(paired['paired_mean_difference'],sum(delta)/64,'paired budget difference')
    return protocol,geometry,summary,rows,information,cells,hashes


def outward(value, places, upper):
    factor=Decimal(10)**places
    return format((Decimal(str(value))*factor).to_integral_value(rounding=ROUND_CEILING if upper else ROUND_FLOOR)/factor,f'.{places}f')


def probability_entry(entry):
    lo,hi=entry['pointwise_two_sided_95_cp']
    return f"{entry['count']}/64 [{outward(lo,3,False)}, {outward(hi,3,True)}]"


def make_figures(output, geometry, cells):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FixedLocator, FixedFormatter
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.titlesize':11,
                         'axes.labelsize':10,'legend.fontsize':9,'pdf.fonttype':42,
                         'ps.fonttype':42,'savefig.facecolor':'white'})
    worlds={w['world_index']:w for w in geometry['worlds']}
    fig,axes=plt.subplots(2,3,figsize=(12,7),sharex=True,sharey=True,layout='constrained')
    for row,rho in enumerate((F(4,5),F(9,10))):
        for w in range(3):
            ax=axes[row,w]
            for index,method in enumerate(METHODS):
                entries=[cells[(w,n,method)]['success'][str(rho)] for n in BUDGETS]
                y=[e['proportion'] for e in entries]
                lower=[max(0.0,p-e['pointwise_two_sided_95_cp'][0]) for p,e in zip(y,entries)]
                upper=[max(0.0,e['pointwise_two_sided_95_cp'][1]-p) for p,e in zip(y,entries)]
                shift=.965 if index==0 else 1.035
                ax.errorbar([n*shift for n in BUDGETS],y,yerr=[lower,upper],color=COLORS[index],
                            marker=('o','s')[index],linewidth=1.6,capsize=3,markersize=5,label=LABELS[method])
            ax.set_xscale('log',base=4)
            ax.xaxis.set_major_locator(FixedLocator(BUDGETS));ax.xaxis.set_major_formatter(FixedFormatter([str(n) for n in BUDGETS]))
            ax.set_xlim(48,1200);ax.set_ylim(-.025,1.025);ax.grid(alpha=.22)
            ax.set_title(rf"$\theta={float(F(worlds[w]['theta'])):.2f},\ v={float(F(worlds[w]['variance'])):.1f}$; $\rho={float(rho):.1f}$")
            if w==0: ax.set_ylabel('Safe quality success probability')
            if row==1: ax.set_xlabel('Number of original responses, N')
    handles,labels=axes[0,0].get_legend_handles_labels()
    fig.legend(handles,labels,loc='outside lower center',ncol=2,frameon=False)
    fig.suptitle('Fixed-sample success across budgets\n64 paired replications per condition; pointwise two-sided 95% Clopper–Pearson intervals',fontsize=12)
    for ext in ('png','pdf'): fig.savefig(output/f'safe_quality_budget.{ext}',dpi=200)
    plt.close(fig)
    fig,axes=plt.subplots(1,3,figsize=(12,3.9),sharey=True,layout='constrained')
    for w,ax in enumerate(axes):
        for index,method in enumerate(METHODS):
            values=[cells[(w,n,method)]['mean_relative_hypervolume'] for n in BUDGETS]
            ax.plot(BUDGETS,values,color=COLORS[index],marker=('o','s')[index],linewidth=1.7,label=LABELS[method])
        prior=float(F(worlds[w]['prior_relative_hypervolume_exact']))
        ax.axhline(prior,color='#666666',linestyle='--',linewidth=1.3,label='Zero-observation reference')
        ax.set_xscale('log',base=4)
        ax.xaxis.set_major_locator(FixedLocator(BUDGETS));ax.xaxis.set_major_formatter(FixedFormatter([str(n) for n in BUDGETS]))
        ax.set_xlim(48,1200);ax.set_ylim(-.025,1.025);ax.grid(alpha=.22)
        ax.set_xlabel('Number of original responses, N')
        ax.set_title(rf"$\theta={float(F(worlds[w]['theta'])):.2f},\ v={float(F(worlds[w]['variance'])):.1f}$")
    axes[0].set_ylabel('Mean feasible hypervolume / oracle hypervolume')
    handles,labels=axes[0].get_legend_handles_labels()
    fig.legend(handles,labels,loc='outside lower center',ncol=3,frameon=False)
    fig.suptitle('Feasible recommendation quality, including all outcomes',fontsize=12)
    for ext in ('png','pdf'): fig.savefig(output/f'feasible_hypervolume_budget.{ext}',dpi=200)
    plt.close(fig)


def make_report(geometry, summary, information):
    worlds={w['world_index']:w for w in geometry['worlds']}
    cells=sorted(summary['cells'],key=lambda c:(c['world_index'],c['budget'],METHODS.index(c['method'])))
    count=summary['counts']
    lines=['# 五维有限控制的预算与推断开发结果','',
        '完整保留三个预定世界、64个种子、三个嵌套预算、两种方法及四个质量要求。下列结果属于已知均值偏移与相对尺度、仅共同位置和方差倍率未知的合成Gaussian模型；不是未知五维响应面学习或工程性能验证。','',
        '## 范围、资源与零观测参照','',
        f"五维各五值，共3125个合法合成设计；N=60/240/960对应1.92%/7.68%/30.72%。完成{count['runs_completed']}条最大960响应路径，{count['completed']:,}次原始标量调用，预留{count['reserved']:,}次；两方法共享原始前缀，不能再乘二。共有1152条推荐，外部评价仿真{count['independent_evaluation_calls']}次。三个世界是固定条件，不是三个随机独立问题实例。",'',
        f"准备耗时{summary['preparation_seconds']:.3f}秒；执行耗时{summary['wall_seconds']:.3f}秒。累计采样{count['sampling_seconds']:.3f}秒、统计更新{count['statistics_seconds']:.3f}秒、推断{count['inference_seconds']:.3f}秒、评价{count['evaluation_seconds']:.3f}秒；记录、输入输出等余项仍包含在总执行时间中。",'',
        '| 世界 | theta | v | 精确H0 | 零观测HV/H0 |', '|---|---|---|---|---|']
    for w in range(3):
        x=worlds[w]
        lines.append(f"| {w} | {x['theta']} | {x['variance']} | {x['optimum_lower_exact']} | {float(F(x['prior_relative_hypervolume_exact'])):.6f} |")
    lines += ['', '零观测基线利用公开参数域最坏角，已经可能产生安全组合；只有相对它的增益才可解释为采样后改善，不能将先验保护当作学习发现。', '',
              '| N | T_N（近似显示） | theta标准误（v=1） | 方差估计变异系数 |', '|---:|---:|---:|---:|']
    for row in sorted(information,key=lambda x:x['budget']):
        lines.append(f"| {row['budget']} | {float(F(row['precision_exact'])):.6f} | {row['theta_sd_at_v1']:.6f} | {row['variance_estimator_coefficient_of_variation']:.6f} |")
    lines += ['', '## 全部安全质量成功结果', '',
        '每格为成功次数/64与点态双侧95% Clopper–Pearson区间；显示端点向外保留三位小数（基于保存的数值区间端点，不额外声称可靠算术证明）。成功必须非空、全部推荐真可行且HV≥rho H0。0.95是区间覆盖水平，不是用户给定的应用成功要求。','',
        '| 世界 | N | 方法 | rho=.5 | rho=.8 | rho=.9 | rho=1 |', '|---:|---:|---|---|---|---|---|']
    for cell in cells:
        entries=' | '.join(probability_entry(cell['success'][str(r)]) for r in RHOS)
        lines.append(f"| {cell['world_index']} | {cell['budget']} | {SHORT[cell['method']]} | {entries} |")
    lines += ['', '![Safe quality budget curve](safe_quality_budget.png)', '',
        '图展示rho=.8/.9，完整四rho及18个条件均在表内，没有按结果挑选种子或删除失败。同一预算的两个方法在图中略作水平错开以便区分，实际预算均为60、240、960。误差线逐条件有效，不是跨图、跨预算或跨方法的同时区间。','',
        '## 风险、弃权与质量损失', '',
        '| 世界 | N | 方法 | 错误推荐（CP双侧95%） | 错误率单侧95%上端 | 空推荐（CP双侧95%） | 平均真可行HV/H0 | 平均HV损失 | 平均接受数 | 推断秒/次 |',
        '|---:|---:|---|---|---:|---|---:|---:|---:|---:|']
    for c in cells:
        lines.append(f"| {c['world_index']} | {c['budget']} | {SHORT[c['method']]} | {probability_entry(c['unsafe'])} | {outward(c['unsafe']['pointwise_one_sided_95_upper'],6,True)} | {probability_entry(c['empty'])} | {c['mean_relative_hypervolume']:.6f} | {c['mean_feasible_hypervolume_loss']:.6f} | {c['mean_accepted_count']:.3f} | {c['mean_inference_seconds']:.6f} |")
    lines += ['', '![Feasible hypervolume budget curve](feasible_hypervolume_budget.png)', '',
        '质量图展示全部运行的平均值，未画均值置信区间。真可行HV只计算推荐中的真可行设计；若推荐包含不安全点，该部分HV不能把整次运行改判为安全成功。零错误的64次也不是错误概率为零的证明：单侧95%上端与双侧95%区间不能混用。','',
        '## 同运行配对的方法差异', '',
        '以下只比较同世界、同种子、同N的两个方法。差值为端点减矩形的成功比例，计数保留两种方向；不将1152行当独立样本。','',
        '| 世界 | N | rho | 仅端点成功 | 仅矩形成功 | 相同结局 | 配对均值差 |', '|---:|---:|---:|---:|---:|---:|---:|']
    for p in summary['paired_method_success']:
        lines.append(f"| {p['world_index']} | {p['budget']} | {float(F(p['rho'])):g} | {p['band_only_success']} | {p['rectangle_only_success']} | {p['same_outcome']} | {p['paired_mean_difference']:.6f} |")
    lines += ['', '## 同运行配对的预算变化', '',
        '以下预算前缀共享响应，增加预算后也可能由成功变为失败；两方向都报告。每个单独N的0.05理论错荐保证不等于查看三个N后任意停止的保证。','',
        '| 世界 | 方法 | N变化 | rho | 新增成功 | 丧失成功 | 相同结局 | 配对均值差 |', '|---:|---|---|---:|---:|---:|---:|---:|']
    for p in summary['paired_budget_success']:
        lines.append(f"| {p['world_index']} | {SHORT[p['method']]} | {p['low_budget']}→{p['high_budget']} | {float(F(p['rho'])):g} | {p['improved_count']} | {p['worsened_count']} | {p['same_count']} | {p['paired_mean_difference']:.6f} |")
    lines += ['', '## 数值解释与研究限制', '',
        '- 所有m、s和确定性目标公开，五个控制坐标均影响机制，但未知统计参数仍只有两个。预算结果不能证明未知稀疏均值/异方差面的有效学习，也不代表10/20维、随机目标或非Gaussian尾部。',
        '- 两方法都是响应无关固定顺序下的传统统计对照，按同一0.05错误要求比较；端点法若有改善，只能解释为本族分位数推断差异，不是自适应采集优势或新统计构造首创。',
        '- 原始binary64数原样定义WLS统计，定向区间只保证包住这些机器数的精确统计；有限伪随机生成器不等同理想实数Gaussian试验。',
        '- 大预算带来的改善、不改善、错误推荐及弃权均应与零观测参照、约束分位数余量和计算成本一起解释。N960不是预算充分性定理，不以单一世界或rho宣布一般研究成功。',
        '- 三个世界、64个种子属于预定义开发诊断。没有独立工程确认，没有更换不利种子；本报告不声称已达到Operations Research投稿目标。','',
        '全部源身份和重新核对的计数见 `provenance.json`、`checked_summary.json`。本次整理新增模拟响应、分布校准和事件积分均为0；Clopper–Pearson端点仅由既有二项计数复核。', '']
    return '\n'.join(lines)


def run(input_path, output_path):
    source,output=inside(ROOT,input_path),inside(ROOT,output_path)
    if not source.is_dir(): raise FileNotFoundError(source)
    if output.exists(): raise FileExistsError('Refusing to overwrite '+str(output))
    if output==ROOT or output.is_relative_to(source) or source.is_relative_to(output):
        raise ValueError('Input and new output directories must be disjoint')
    protocol,geometry,summary,rows,information,cells,hashes=verify_inputs(source)
    output.mkdir(parents=True,exist_ok=False)
    snapshot=output/'source_snapshot';snapshot.mkdir()
    shutil.copyfile(__file__,snapshot/'summarize_medium_budget.py')
    inputs=output/'saved_inputs';inputs.mkdir()
    for name in ('protocol.json','ready.json','geometry.json','information.json','summary.json'):
        shutil.copyfile(source/name,inputs/name)
    save(output/'provenance.json',{'input_directory':str(source),'input_hashes':hashes,
        'formatter_sha256':sha(__file__),'historical_producer_hashes':summary['source_hashes'],
        'retained_rows':len(rows),'retained_cells':len(cells),'retained_quality_levels':[str(r) for r in RHOS],
        'complete_seed_sets_checked':True,'all_method_and_adjacent_budget_pairs_checked':True,
        'pointwise_CP_endpoints_recomputed_from_counts':True,'raw_response_values_not_refit':True,
        'new_simulator_calls':0,'new_response_draws':0,'new_calibrations':0,'new_event_integrals':0,
        'scope':'completed_prespecified_development_results_only; no_new_performance_claim',
        'environment':{'python':sys.version}})
    save(output/'checked_summary.json',summary)
    (output/'REPORT.md').write_text(make_report(geometry,summary,information),encoding='utf-8')
    make_figures(output,geometry,cells)
    files={p.relative_to(output).as_posix():sha(p) for p in sorted(output.rglob('*')) if p.is_file()}
    save(output/'completion.json',{'status':'complete_result_presentation','files':files,
                                  'source_results_sha256':hashes['results.json'],'new_simulator_calls':0})
    return {'status':'complete','output':str(output),'result_rows':len(rows),'cells':len(cells),
            'figures':['safe_quality_budget.png','safe_quality_budget.pdf','feasible_hypervolume_budget.png','feasible_hypervolume_budget.pdf'],
            'new_simulator_calls':0}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    print(json.dumps(run(args.input,args.output),ensure_ascii=False,indent=2))


if __name__=='__main__': main()
