"""Read-only final text/data checks; no producer inference or response parsing."""
from pathlib import Path
from fractions import Fraction as F
from collections import defaultdict
import datetime
import hashlib
import json
import math
import re
import statistics

ROOT=Path(__file__).resolve().parents[1]
FILES=('Progress_20260909_JointLikelihood.md','Research_Plan_v3.11.md','Unified_Pipeline_v3.11.md',
       'README.md','Review_and_Decisions.md','reviews/regression_lr_zip_theory_crosswalk.md',
       'reviews/regression_sampling_design_candidate.md',
       'outputs/regression_joint_likelihood_summary_revised/REPORT.md')
SOURCE=ROOT/'outputs/regression_joint_likelihood_serial'
METHODS={'椭球与方差上界':'ellipsoid_and_variance_upper','联合似然域':'joint_likelihood_region'}
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def close(a,b,tol):assert abs(float(a)-float(b))<=tol,(a,b,tol)

def main():
    output=ROOT/'reviews/regression_lr_delivery_text_check.json'
    if output.exists():raise FileExistsError(output)
    texts={name:(ROOT/name).read_text(encoding='utf-8') for name in FILES}
    summary=read(SOURCE/'summary.json');rows=read(SOURCE/'comparison_results.json')
    post=read(ROOT/'reviews/regression_lr_postchecks_independent_audit.json')
    audit=read(ROOT/'reviews/regression_lr_output_independent_audit.json')
    assert audit['status']==post['status']=='passed' and audit['audit_unresolved_count']==0
    assert audit['results_sha256']==sha(SOURCE/'results.json')
    cells={(c['world_index'],c['budget'],c['method']):c for c in summary['cells']}
    groups=defaultdict(list)
    for row in rows:groups[row['world_index'],row['budget'],row['method']].append(row)
    assert sum(c['empty']['count'] for c in cells.values() if c['method']=='joint_likelihood_region')==157
    assert [cells[w,960,'joint_likelihood_region']['success']['4/5']['count'] for w in range(3)]==[47,30,18]
    assert [cells[w,960,'joint_likelihood_region']['success']['9/10']['count'] for w in range(3)]==[4,2,0]
    assert {(r['world_index'],r['seed'],r['budget']) for r in rows if r['unsafe']}=={(2,45,240)}
    assert sum(r['unsafe'] for r in rows)==2
    assert post['nonconverged_designs']==18 and post['all_nonconverged_lower_risk_integers_positive']
    assert post['accepted_nonconverged_designs']==post['recommended_nonconverged_designs']==0
    sections=defaultdict(list);section=None
    for line in texts[FILES[-1]].splitlines():
        if line.startswith('## '):section=line[3:]
        if line.startswith('|'):
            fields=[x.strip() for x in line.split('|')[1:-1]]
            if fields and fields[0].isdigit():sections[section].append(fields)
    quality=sections['完整安全质量结果'];assert len(quality)==18
    for fields in quality:
        w,n=int(fields[0]),int(fields[1]);cell=cells[w,n,METHODS[fields[2]]]
        for rho,text in zip(('1/2','4/5','9/10','1'),fields[3:]):
            match=re.fullmatch(r'(\d+)/64 \[([\d.]+), ([\d.]+)\]',text);assert match
            count,lo,hi=match.groups();ref=cell['success'][rho]
            assert int(count)==ref['count']
            assert F(lo)<=F.from_float(ref['ordinary_unadjusted_95_binomial_reference'][0])
            assert F(hi)>=F.from_float(ref['ordinary_unadjusted_95_binomial_reference'][1])
    safety=sections['安全、空推荐及质量损失'];assert len(safety)==18
    for fields in safety:
        w,n=int(fields[0]),int(fields[1]);method=METHODS[fields[2]];cell=cells[w,n,method];selected=groups[w,n,method]
        assert int(fields[3])==cell['unsafe']['count'] and int(fields[5])==cell['empty']['count']
        assert F(fields[4])>=F.from_float(cell['unsafe']['ordinary_unadjusted_one_sided_95_upper'])
        assert int(fields[6])==sum(not r['empty'] and not r['unsafe'] for r in selected)
        assert int(fields[7])==int(fields[8])==0
        mean,sd=fields[9].split(' ± ')
        close(mean,cell['mean_relative_hypervolume'],5.01e-7)
        close(sd,statistics.stdev(r['relative_hypervolume'] for r in selected),5.01e-7)
        for value,key,tol in zip(fields[10:],('feasible_hypervolume_loss','accepted_count','inference_seconds'),(5.01e-7,5.01e-4,5.01e-6)):
            close(value,cell['mean_'+key],tol)
    methodrows=sections['完整方法配对'];assert len(methodrows)==36
    methodindex={(x['world_index'],x['budget'],F(x['rho'])):x for x in summary['paired_method_comparisons']}
    for fields in methodrows:
        row=methodindex[int(fields[0]),int(fields[1]),F(fields[2])]
        assert list(map(int,fields[3:6]))==[row[k] for k in ('joint_only_success','ellipsoid_only_success','same')]
        close(fields[6],row['paired_difference'],5.01e-7)
    budgetrows=sections['完整相邻预算配对'];assert len(budgetrows)==48
    budgetindex={(x['world_index'],x['method'],x['low_budget'],x['high_budget'],F(x['rho'])):x for x in summary['paired_budget_comparisons']}
    for fields in budgetrows:
        lo,hi=map(int,fields[2].split('→'));row=budgetindex[int(fields[0]),METHODS[fields[1]],lo,hi,F(fields[3])]
        assert list(map(int,fields[4:7]))==[row[k] for k in ('improved','worsened','same')]
        close(fields[7],row['paired_difference'],5.01e-7)
    riskrows=sections['同设计风险上端变化'];assert len(riskrows)==9
    riskcounts=defaultdict(lambda:{'smaller':0,'equal':0,'larger':0})
    for row in post['paired_rows']:
        for key,value in row['risk_integer_sign_counts'].items():riskcounts[row['world_index'],row['budget']][key]+=value
    for fields in riskrows:
        group=riskcounts[int(fields[0]),int(fields[1])]
        assert int(fields[2])==64 and int(fields[3])==200000
        assert list(map(int,fields[4:7]))==[group[k] for k in ('smaller','equal','larger')]
    numericrows=sections['联合似然的全域数值诊断'];assert len(numericrows)==9
    nc=defaultdict(int)
    for row in post['nonconverged_records']:nc[row['world_index'],row['budget']]+=1
    assert sum(int(row[8]) for row in numericrows)==audit['point_evaluations_checked']
    assert sum(int(row[9]) for row in numericrows)==audit['concave_tangents_checked']
    for fields in numericrows:
        w,n=int(fields[0]),int(fields[1]);assert int(fields[2])==64
        assert int(fields[4])==nc[w,n] and int(fields[3])+int(fields[4])==200000
        assert int(fields[5])==int(fields[7])==0
    byid={(r['world_index'],r['seed'],r['budget'],r['method']):r for r in rows}
    differences=[]
    for w in range(3):
        for seed in range(64):
            for n in (60,240,960):
                differences.append(F(byid[w,seed,n,'joint_likelihood_region']['feasible_hypervolume_exact'])-
                    F(byid[w,seed,n,'ellipsoid_and_variance_upper']['feasible_hypervolume_exact']))
    hvcounts={'increase':sum(x>0 for x in differences),'equal':sum(x==0 for x in differences),'decrease':sum(x<0 for x in differences)}
    assert hvcounts=={'increase':418,'equal':158,'decrease':0}
    assert sum(3125-t for t in range(6,960))==2520945
    candidate=texts['reviews/regression_sampling_design_candidate.md']
    assert '尚未执行' in candidate and '采纳' in candidate
    result={'status':'passed','checked_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'source_hashes':{name:sha(ROOT/name) for name in FILES},'audit_source_sha256':sha(Path(__file__)),
        'evidence_hashes':{name:sha(ROOT/name) for name in ('reviews/regression_lr_output_independent_audit.json',
            'reviews/regression_lr_postchecks_independent_audit.json','reviews/regression_lr_output_independent_review.md',
            'audit/regression_lr_presentation_revision.json')},
        'full_report_quality_cells_checked':18,'full_report_quality_binomial_displays_checked':72,
        'full_report_safety_hypervolume_cells_checked':18,'full_report_method_pair_rows_checked':36,
        'full_report_budget_pair_rows_checked':48,'full_report_risk_sign_rows_checked':9,'full_report_numeric_rows_checked':9,
        'new_empty_recommendations':157,'same_unsafe_identity':[2,45,240],
        'new_N960_rho_08_success_counts':[47,30,18],'new_N960_rho_09_success_counts':[4,2,0],
        'paired_true_feasible_hypervolume_changes':hvcounts,'nonconverged_positive_lower_entries':18,
        'next_task_rows':6,'next_task_scoring_count':2520945,'next_task_executed':False,
        'raw_response_values_parsed':0,'sampler_calls':0,'visual_scope':'parent visual review record read; no independent visual claim by this reviewer',
        'text_scope':'manual read of current v3.11 entries, protocol/theory crosswalk, next-task definition and full report; historical entries in README/Review retained, not a new whole-project inventory',
        'scope_judgment':'consistent: one shared fixed order, same-data postselection limitation, fixed-N correct-family coverage, no confidence-set inclusion/causal-factor claim; exact vs high-precision audit and retained startup failure/nonconvergence distinguished; next six-row public-matrix task only planned',
        'numerical_display_scope':'all report quality/safety/pair counts, CP outward displays, mean/SD/cost rounded displays, risk sign counts and numerical-status totals checked; underlying full risk/construction checks inherited from the independent full audit'}
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':result['status'],'source_files':len(FILES),'report_quality_cells':18}))

if __name__=='__main__':main()
