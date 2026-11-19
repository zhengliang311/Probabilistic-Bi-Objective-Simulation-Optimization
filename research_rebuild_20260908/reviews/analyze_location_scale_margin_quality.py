"""Independent fixed-margin oracle diagnostic; no production model or simulator."""
from datetime import datetime, timezone
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
import hashlib
import json

import mpmath as mp

BASE = Path(__file__).resolve().parents[1]
PRECISION = 160
MARGINS = (F(0), F(1,200), F(1,100), F(1,50), F(3,100), F(1,20))
WORLDS = tuple((theta,v) for theta in (F(-1,20),F(1,5)) for v in (F(3,5),F(7,5)))


def real(value):
    value = F(value)
    return mp.mpf(value.numerator)/value.denominator


def hypervolume(points, keys):
    total = F(0)
    for size in range(1,len(keys)+1):
        for subset in combinations(keys,size):
            total += (-1)**(size+1)*(1-max(points[k][0] for k in subset))*(1-max(points[k][1] for k in subset))
    return total


def main():
    mp.mp.dps = PRECISION
    # Rewritten directly from the public definitions; no production factory.
    controls = tuple((i,j) for i in range(8) for j in range(4))
    objectives = tuple((F(1,20)+F(3*i,28)+F(j,20), F(4,5)-F(3*i,28)+F(j,20)) for i,j in controls)
    means = tuple(-F(31,50)-F(13*j,300)+F(3*i,350) for i,j in controls)
    scales = tuple(F(53,100)-F(9*i,350)-F(2*j,75) for i,j in controls)
    catalog = [((),F(0))]
    for size in (1,2,3):
        catalog.extend((keys,hypervolume(objectives,keys)) for keys in combinations(range(32),size))
    assert len(catalog)==5489
    worlds, rows = [], []
    minimum_gap = mp.inf
    for world_index,(theta,v) in enumerate(WORLDS):
        probabilities = tuple((1+mp.erf(real(-means[k]-theta)/(mp.sqrt(2*real(v))*real(scales[k]))))/2 for k in range(32))
        world_rows = []
        for kappa in MARGINS:
            target = F(9,10)+kappa
            gaps = tuple(abs(p-real(target)) for p in probabilities)
            nearest = min(range(32),key=lambda key:gaps[key])
            minimum_gap = min(minimum_gap,gaps[nearest])
            # A numerical caution for this diagnostic, not a rigorous error bound.
            if gaps[nearest] <= mp.mpf('1e-120'):
                raise ArithmeticError('A probability is too close to the threshold for this numerical classification policy')
            feasible = frozenset(key for key,p in enumerate(probabilities) if p>=real(target))
            valid = [(keys,hv) for keys,hv in catalog if all(key in feasible for key in keys)]
            best = max(hv for keys,hv in valid)
            optima = tuple(keys for keys,hv in valid if hv==best)
            assert optima
            row = {'world_index':world_index,'theta':str(theta),'variance_multiplier':str(v),
                   'kappa':str(kappa),'probability_requirement':str(target),
                   'feasible_count':len(feasible),'feasible_keys':sorted(feasible),
                   'optimal_hypervolume_exact':str(best),'optimal_hypervolume':float(best),
                   'all_optimal_portfolios':[list(keys) for keys in optima],
                   'exact_optimum_tie_count':len(optima),
                   'representative_only_for_display':list(min(optima)),
                   'nearest_threshold_key':nearest,
                   'nearest_threshold_probability_160_digits':mp.nstr(probabilities[nearest],PRECISION),
                   'minimum_absolute_distance_to_requirement':mp.nstr(gaps[nearest],PRECISION),
                   'classification':'160-digit normal CDF numerical evaluation; not a formally verified bound'}
            world_rows.append(row)
        zero = F(world_rows[0]['optimal_hypervolume_exact'])
        assert zero>0
        for row in world_rows:
            value = F(row['optimal_hypervolume_exact'])
            row['relative_to_original_optimum_exact']=str(value/zero)
            row['relative_to_original_optimum']=float(value/zero)
        rows.extend(world_rows)
        worlds.append({'world_index':world_index,'theta':str(theta),'variance_multiplier':str(v),
                       'probabilities_160_digits':[mp.nstr(p,PRECISION) for p in probabilities],
                       'original_optimum_exact':str(zero)})
    for world in worlds:
        subset=[row for row in rows if row['world_index']==world['world_index']]
        assert all(set(b['feasible_keys'])<=set(a['feasible_keys']) for a,b in zip(subset,subset[1:]))
        assert all(F(b['optimal_hypervolume_exact'])<=F(a['optimal_hypervolume_exact']) for a,b in zip(subset,subset[1:]))
    averages=[]
    for margin in MARGINS:
        subset=[row for row in rows if row['kappa']==str(margin)]
        ratio=sum((F(row['relative_to_original_optimum_exact']) for row in subset),F(0))/4
        averages.append({'kappa':str(margin),'mean_relative_hypervolume_exact':str(ratio),
                         'mean_relative_hypervolume':float(ratio),
                         'worlds_without_feasible_design':sum(not row['feasible_keys'] for row in subset)})
    source=BASE/'outputs/location_scale_design_audit/candidate_1_analysis.json'
    old=json.loads(source.read_text(encoding='utf-8'))
    for row in rows:
        if row['kappa']=='0':
            match=next(w for w in old['worlds'] if w['theta']==row['theta'] and w['variance_multiplier']==row['variance_multiplier'])
            assert F(match['optimal_hypervolume'])==F(row['optimal_hypervolume_exact'])
            assert {tuple(s) for s in match['all_optimal_portfolios']}=={tuple(s) for s in row['all_optimal_portfolios']}
    result={'recorded_at_utc':datetime.now(timezone.utc).isoformat(),
            'role':'fixed-margin known-parameter evaluation-only diagnostic',
            'new_raw_trajectory_calls':0,'new_random_observations':0,'production_model_or_solver_imported':False,
            'predeclared_margin_values':[str(v) for v in MARGINS], 'mpmath_decimal_digits':PRECISION,
            'designs_per_world':32,'fixed_worlds':4,'world_margin_rows':24,'all_subsets_checked_per_row':5489,
            'minimum_absolute_probability_distance_across_all_thresholds':mp.nstr(minimum_gap,PRECISION),
            'numeric_scope':'CDF is a high-precision numerical reference, not a machine-verified enclosure; HV and all ties are exact rational values conditional on the recorded classifications.',
            'not_used_to_select_mixture_or_margin_or_restrict_current_domain':True,
            'source_structure_audit_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
            'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'worlds':worlds,'rows':rows,'equally_weighted_four_world_summary':averages}
    (BASE/'reviews/location_scale_margin_quality_diagnostic.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    lines=['# 固定四角点的概率余量—组合质量解析诊断','',
        '2026-09-08。本诊断只使用预定四个原角点、全部32个公开设计及κ={0,0.005,0.01,0.02,0.03,0.05}。它是评价器真值分析，新增原始调用0；不改变当前混合节点、权重、参数域、概率要求或实例面板。','',
        '定义 H*(κ)=max HV(S)，其中|S|≤3且每个x∈S满足p(x)≥0.9+κ，参考点为(1,1)。全部目标为精确有理数。下表的相对值为各世界H*(κ)/H*(0)；四个世界不是随机总体样本。','',
        '| 世界(theta,v) | κ | 可行数 | 精确HV | 相对H*(0) | 全部并列最优组合 |',
        '|---|---:|---:|---:|---:|---|']
    for row in rows:
        combinations_text='；'.join('('+','.join(map(str,s))+')' if s else '空集' for s in row['all_optimal_portfolios'])
        lines.append(f"| ({row['theta']},{row['variance_multiplier']}) | {float(F(row['kappa'])):g} | {row['feasible_count']} | {row['optimal_hypervolume_exact']} | {row['relative_to_original_optimum']:.9f} | {combinations_text} |")
    lines.extend(['','独立脚本`reviews/analyze_location_scale_margin_quality.py`从公开公式重写m、s及目标，用160位mpmath正态CDF判断概率；没有导入生产机制、学习器、模拟器或超体积求解器。每行对大小0至3的全部5489个子集计算有理数矩形包含排除公式，保留全部精确并列最优组合。κ=0四行与既有结构审查的最优值及完整答案集合一致。','',
        f'分类之前核查了128个真概率距六个阈值的差；所有768个概率/阈值比较中最小绝对差为{mp.nstr(minimum_gap,16)}。每行最近设计及160位概率、间隔已保存于JSON。高精度一致性和远离阈值是数值诊断，不是正式机器包络证明；超体积及并列关系则在所记录分类条件下精确。','',
        '增加κ只能缩小真实可行集合，最优HV不能上升；全部行已通过该单调性检查。空可行集合时H*=0，唯一最优集合记为空集，不能隐去该世界后重新平均。','',
        '这个结果用于讨论“具有安全余量的近最优组合是否存在”。它不是新优化算法的推荐、学习效果或独立确认，不允许依据表格挑选一个有利κ来提高当前结果、删去困难世界或缩小既定参数域。未来若要限定概率余量和可保留质量，应另行预先声明可解释的条件H*(κ)≥ρH*(0)，并继续论证有限唯一设计预算是否提供足够信息。'])
    (BASE/'reviews/location_scale_margin_quality_diagnostic.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k not in ('worlds','rows')},ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
