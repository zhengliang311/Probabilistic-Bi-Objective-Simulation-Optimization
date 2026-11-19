"""Independent final text/count/display check; no producer imports or fits."""
import argparse
from collections import Counter
from fractions import Fraction as F
from itertools import combinations
import hashlib
import json
import math
from pathlib import Path
import re
import statistics

ROOT=Path(__file__).resolve().parents[1]
ARMS=('known_slopes_ellipsoid','unknown_slopes_ellipsoid')
ARM_NAMES={'已知斜率（p1）':ARMS[0],'未知斜率（p6）':ARMS[1]}
RHOS=(F(1,2),F(4,5),F(9,10),F(1))
BUDGETS=(60,240,960)


def read(name): return json.loads((ROOT/name).read_text(encoding='utf-8-sig'))
def sha(name): return hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
def text(name): return (ROOT/name).read_text(encoding='utf-8-sig')


def section_rows(document,heading):
    body=document.split('## '+heading,1)[1].split('\n## ',1)[0]
    return [[x.strip() for x in line.strip().strip('|').split('|')]
            for line in body.splitlines() if line.startswith('|') and not line.startswith('|---')]


def counts(table_entry,expected):
    match=re.fullmatch(r'(\d+)/64 \[([\d.]+), ([\d.]+)\]',table_entry)
    assert match and int(match[1])==expected['count']
    lo,hi=map(F,expected['ordinary_unadjusted_95_binomial_reference'])
    displayed_lo,displayed_hi=F(match[2]),F(match[3])
    assert displayed_lo==F(math.floor(lo*1000),1000)
    assert displayed_hi==F(math.ceil(hi*1000),1000)


def approximately(displayed,expected,places):
    assert math.isfinite(float(expected))
    assert abs(F(displayed)-F(float(expected)))<=F(1,2*10**places)+F(1,10**14),(displayed,expected)


def audit(report_directory):
    root_rel='outputs/regression_information_ablation/'
    results=read(root_rel+'results.json');summary=read(root_rel+'summary.json')
    information=read(root_rel+'information.json')
    report=text(report_directory+'/REPORT.md')
    plan=text('Research_Plan_v3.10.md');pipeline=text('Unified_Pipeline_v3.10.md')
    progress=text('Progress_20260909_RegressionInformation.md')
    crosswalk=text('reviews/regression_information_zip_theory_crosswalk.md')
    index={(r['world_index'],r['budget'],r['arm'],r['seed']):r for r in results}
    cells={(r['world_index'],r['budget'],r['arm']):r for r in summary['cells']}
    assert len(index)==1152 and len(cells)==18
    assert summary['counts']['formal_response_records_read']==184320
    assert summary['counts']['runs_completed']==192
    assert summary['counts']['new_simulator_calls']==summary['counts']['new_independent_confirmation_samples']==0
    selected={key:[index[(*key,seed)] for seed in range(64)] for key in cells}
    for key,rows in selected.items():
        cell=cells[key]
        for name in ('unsafe','empty'): assert sum(r[name] for r in rows)==cell[name]['count']
        for rho in RHOS:
            assert sum(r['safe_quality_success'][str(rho)] for r in rows)==cell['success'][str(rho)]['count']
    empty={a:sum(r['empty'] for r in results if r['arm']==a) for a in ARMS}
    assert empty=={ARMS[0]:0,ARMS[1]:191}
    assert sum(r['empty_parameter_intersection'] for r in results)==0
    assert sum(r['ambiguous_numeric_designs_abstained'] for r in results)==0
    branches=Counter()
    for row in results: branches.update(row['support_branch_counts'])
    assert branches.get('conservative_prior_cauchy_outer',0)==0
    assert sum(branches.values())==3600000
    information_index={(r['arm'],r['budget']):r for r in information}
    information_rows=[r for r in section_rows(report,'信息条件、计数与成本') if r[0] in ARM_NAMES]
    assert len(information_rows)==6
    for row in information_rows:
        source=information_index[(ARM_NAMES[row[0]],int(row[1]))]
        assert int(row[2])==source['rank_exact'] and int(row[3])==source['residual_degrees']
        expected='/'.join(f"{float(F(source[name])):.6g}" for name in (
            'minimum_prediction_variance_factor_exact','mean_prediction_variance_factor_exact','maximum_prediction_variance_factor_exact'))
        assert row[4]==expected
        assert row[5]==f"{source['weighted_design_condition_number_diagnostic']:.5g}"
        approximately(row[6],source['variance_estimator_cv'],6)
    quality=section_rows(report,'完整安全质量结果')[1:]
    assert len(quality)==18
    for row in quality:
        key=(int(row[0]),int(row[1]),ARM_NAMES[row[2]])
        for entry,rho in zip(row[3:],RHOS): counts(entry,cells[key]['success'][str(rho)])
    risk=section_rows(report,'风险、弃权与质量损失')[1:]
    assert len(risk)==18
    for row in risk:
        key=(int(row[0]),int(row[1]),ARM_NAMES[row[2]]);cell=cells[key];rows=selected[key]
        counts(row[3],cell['unsafe']);counts(row[5],cell['empty'])
        unsafe_upper=F(cell['unsafe']['ordinary_unadjusted_one_sided_95_upper'])
        assert F(row[4])==F(math.ceil(unsafe_upper*10**6),10**6)
        assert row[6]==str(sum(not r['empty'] and not r['unsafe'] for r in rows))+'/64'
        assert row[7]=='0/64'
        mu,sd=row[8].split(' ± ')
        exact_mean=sum((F(r['relative_hypervolume_exact']) for r in rows),F(0))/64
        approximately(mu,exact_mean,6)
        approximately(sd,statistics.stdev(float(F(r['relative_hypervolume_exact'])) for r in rows),6)
        approximately(row[9],sum((F(r['feasible_hypervolume_loss_exact']) for r in rows),F(0))/64,6)
        approximately(row[10],sum(r['accepted_count'] for r in rows)/64,3)
        approximately(row[11],statistics.fmean(r['inference_seconds'] for r in rows),5)
    diagnostics=section_rows(report,'全域预测误差与上界诊断')[1:]
    assert len(diagnostics)==18
    for row in diagnostics:
        key=(int(row[0]),int(row[1]),ARM_NAMES[row[2]]);rows=selected[key]
        for column,field in [(3,'mean_surface_rmse_diagnostic'),(5,'variance_estimate_error_diagnostic')]:
            mu,sd=row[column].split(' ± ')
            approximately(mu,statistics.fmean(r[field] for r in rows),6)
            approximately(sd,statistics.stdev(r[field] for r in rows),6)
        approximately(row[4],statistics.fmean(r['mean_surface_max_abs_error_diagnostic'] for r in rows),6)
        assert row[6]=='64/64' and row[8]=='0'
        approximately(row[7],statistics.fmean(r['risk_upper_excess_diagnostic']['mean_excess'] for r in rows),6)
    pairs=section_rows(report,'同数据两臂配对')[1:]
    assert len(pairs)==36
    for row in pairs:
        w,n,rho=int(row[0]),int(row[1]),F(row[2])
        delta=[int(index[(w,n,ARMS[1],s)]['safe_quality_success'][str(rho)])-int(index[(w,n,ARMS[0],s)]['safe_quality_success'][str(rho)]) for s in range(64)]
        assert list(map(int,row[3:6]))==[delta.count(1),delta.count(-1),delta.count(0)]
        assert F(row[6])==F(sum(delta),64)
    budget=section_rows(report,'同路径全部预算配对')[1:]
    assert len(budget)==72;budget_keys=set()
    for row in budget:
        w,arm=int(row[0]),ARM_NAMES[row[1]];lo,hi=map(int,row[2].split('→'));rho=F(row[3])
        assert (lo,hi) in tuple(combinations(BUDGETS,2))
        key=(w,arm,lo,hi,rho);assert key not in budget_keys;budget_keys.add(key)
        delta=[int(index[(w,hi,arm,s)]['safe_quality_success'][str(rho)])-int(index[(w,lo,arm,s)]['safe_quality_success'][str(rho)]) for s in range(64)]
        assert list(map(int,row[4:7]))==[delta.count(1),delta.count(-1),delta.count(0)]
        assert F(row[7])==F(sum(delta),64)
    # Progress's nine condition rows independently reconstructed from source.
    progress_rows=section_rows(progress,'完整比较的主要结果')[1:]
    assert len(progress_rows)==9
    theta_world={F('-0.05'):0,F('0.1'):1,F('0.2'):2}
    for row in progress_rows:
        w=theta_world[F(row[0].replace('−','-'))];n=int(row[1])
        expected=[cells[(w,n,ARMS[0])]['success']['9/10']['count'],cells[(w,n,ARMS[1])]['success']['9/10']['count'],
                  cells[(w,n,ARMS[1])]['empty']['count'],cells[(w,n,ARMS[1])]['unsafe']['count']]
        assert row[2:]==[str(x)+'/64' for x in expected]
    assert [cells[(w,960,ARMS[1])]['success']['9/10']['count'] for w in range(3)]==[2,1,0]
    assert [cells[(w,960,ARMS[0])]['success']['9/10']['count'] for w in range(3)]==[45,50,38]
    assert [cells[(w,960,ARMS[1])]['success']['4/5']['count'] for w in range(3)]==[36,18,13]
    assert all(cells[(w,960,ARMS[1])]['success']['1/2']['count']==64 for w in range(3))
    exact_winners=[(r['world_index'],r['budget'],r['arm']) for r in results if r['safe_quality_success']['1']]
    assert exact_winners==[(0,240,ARMS[0])]
    for w in range(3):
        shown=f"{cells[(w,960,ARMS[1])]['mean_relative_hypervolume']:.6f}"
        assert shown[1:] in progress
    for value in (summary['preparation_seconds'],summary['wall_seconds'],summary['counts']['statistics_seconds'],summary['counts']['inference_seconds'],summary['counts']['evaluation_seconds']):
        assert f'{value:.3f}' in progress and f'{value:.3f}' in report
    assert read('audit/regression_information_pytest_result.json')['passed']==604
    assert read('reviews/regression_information_output_independent_audit.json')['status']=='passed'
    assert read('reviews/regression_information_output_independent_audit.json')['full_risk_grid_entries_checked']==3600000
    assert '108个双侧二项参考区间（216个端点）及18个单侧参考上端' in progress
    assert '覆盖至少.975的方差上界（χ²下尾误差.025）' in report
    assert 'k_+≥k' in plan and 'c_-≤' in plan and '.9875右分位点' in pipeline
    for document in (plan,progress):
        assert '尚未' in document and '联合均值—方差似然推断' in document
        assert 'reviews/regression_joint_likelihood_candidate.md' in document
        assert '不' in document and '独立确认' in document
    assert '标准' in progress and '原创贡献' in progress
    assert '没有执行预测似然e过程' in crosswalk and '不能继承时间一致保证' in crosswalk
    for document in (plan,pipeline,progress,crosswalk,report):
        assert '复现' in document or '开发' in document
    return {'status':'passed','scope':'independent source-result arithmetic and Markdown display/claim inspection; no production imports or raw response fits',
        'result_rows':1152,'condition_cells':18,'quality_count_and_reference_display_cells':72,
        'risk_and_empty_reference_display_cells':36,'one_sided_reference_displays':18,
        'mean_loss_and_error_table_rows':36,'knowledge_pairs':36,'all_budget_pairs':72,
        'progress_condition_rows':9,'known_arm_empty_recommendations':0,'unknown_arm_empty_recommendations':191,
        'empty_parameter_intersections':0,'risk_grid_entries_confirmed_from_branch_totals':3600000,
        'original_simulator_calls':0,'new_random_responses':0,'raw_response_records_parsed':0,
        'new_CDF_evaluations':0,'new_inference_runs':0,'report_directory':report_directory,
        'manual_semantic_scope':['fixed-look ideal Gaussian theorem versus saved binary64 arithmetic',
            'same-data post-development selection; unadjusted binomial references only',
            'different prior information retained; old two constructions only historical references',
            'standard WLS/ellipsoid tools are not claimed novel',
            'joint likelihood comparison is a future theoretical candidate, not executed',
            'unknown heteroscedastic shape, stochastic objectives and independent confirmation remain unresolved']}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report-directory',default='outputs/regression_information_summary_revised')
    parser.add_argument('--output',default='reviews/regression_information_delivery_text_check.json')
    args=parser.parse_args()
    report_directory=Path(args.report_directory).as_posix()
    result=audit(report_directory)
    names=['Research_Plan_v3.10.md','Unified_Pipeline_v3.10.md','Progress_20260909_RegressionInformation.md',
           report_directory+'/REPORT.md','reviews/regression_information_zip_theory_crosswalk.md',
           'README.md','Review_and_Decisions.md','reviews/regression_joint_likelihood_candidate.md',
           'outputs/regression_information_ablation/results.json','outputs/regression_information_ablation/summary.json',
           'outputs/regression_information_ablation/information.json','reviews/regression_information_output_independent_audit.json',
           'audit/regression_information_pytest_result.json','reviews/audit_regression_information_text.py',
           'audit/regression_information_presentation_revision.json',
           'OR_ConstrainedBiObjectives_v2.0/Theory_Notes_v2.0.md','OR_ConstrainedBiObjectives_v2.0/References_v2.0.md']
    result['source_hashes']={name:sha(name) for name in names}
    result['README_and_Review_scope']='Current opening sections manually inspected; historical narrative retained and not recast as current results'
    path=ROOT/args.output
    if path.exists(): raise FileExistsError(path)
    path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:result[k] for k in ('status','quality_count_and_reference_display_cells','all_budget_pairs','raw_response_records_parsed')},ensure_ascii=False))


if __name__=='__main__':main()
