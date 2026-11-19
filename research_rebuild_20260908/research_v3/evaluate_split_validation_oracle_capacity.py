import json,gzip,time,sys
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal
from research_v3.regression_information import RegressionPublicProblem
from research_v3.certified_numeric import Interval
from research_v3.split_validation_recommendation import _risks
from research_v3.budget_hypervolume import optimal_hypervolume

phase=sys.argv[1];start=time.perf_counter()
base=Path('outputs/split_validation_oracle_capacity')
source=Path('outputs/split_validation_development')
models=[f'g{g}_s{s}' for g in range(3) for s in range(3)]
def read(path):
 with (gzip.open(path,'rt',encoding='utf8') if str(path).endswith('.gz') else open(path,encoding='utf8')) as f:return json.load(f)
def save(path,data):
 path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('x',encoding='utf8') as f:json.dump(data,f,ensure_ascii=False,separators=(',',':'))
def interval(pair):return Interval(Decimal(pair[0]),Decimal(pair[1]))
if phase=='first':
 if base.exists():raise RuntimeError('Existing oracle diagnosis is retained')
 base.mkdir()
else:
 assert phase=='remaining' and read(base/'first_run_summary.json')['status']=='passed'
publics={};margins={}
for scale in ('s0','s1','s2'):
 p=read(Path('outputs/model_structure_panel/public')/(scale+'.json.gz'))
 publics[scale]=RegressionPublicProblem(**{k:p[k] for k in ('features','scales','objectives','offsets','intercept_bounds','variance_bounds','capacity')})
 factors=read(Path('outputs/split_validation_geometry')/(scale+'_factors.json.gz'))['rows']
 assert [x['key'] for x in factors]==list(range(3125))
 margins[scale]=[interval(x['validation_factor_interval']) for x in factors]
truths={t['model_id']:t for t in read(Path('outputs/model_structure_panel/evaluation_inputs/truths.json'))['worlds']}
for t in truths.values():assert not t['uncertain_keys'] and t['optimum_lower_exact']==t['optimum_upper_exact']
rows=[]
for model in models:
 pub=publics[model[-2:]];feasible=set(truths[model]['feasible_keys']);href=F(truths[model]['optimum_lower_exact'])
 for rep in ([0] if phase=='first' else range(1,32)):
  tick=time.perf_counter();folder=source/'models'/model/f'rep{rep:02d}'
  rec=read(folder/'recommendation.json');ev=read(folder/'evaluation.json')
  assert (rec['model_id'],rec['replication'],rec['degrees'])==(model,rep,2337)
  stats=rec['statistics']
  snapshot={'coefficient_intervals':tuple(interval(x) for x in stats['coefficient_estimate_intervals']),'sse':interval(stats['sse_interval'])}
  risks,calculation=_risks(pub,snapshot,margins[model[-2:]],range(3125),2337)
  assert calculation['status']=='complete' and len(risks)==3125
  for k in rec['selected_keys']:assert [str(risks[k].lo),str(risks[k].hi)]==rec['risk_intervals_by_key'][str(k)]
  accepted={k for k,r in risks.items() if r.hi<=0};possible={k for k,r in risks.items() if r.lo<=0}
  correct=accepted&feasible;correct_possible=possible&feasible
  assert not ev['split_validation']['unsafe'] and set(rec['recommended_keys'])<=correct
  hv,_=optimal_hypervolume(pub.objectives,sorted(correct),3);calls=1
  if correct_possible==correct:hvpossible=hv
  else:hvpossible,_=optimal_hypervolume(pub.objectives,sorted(correct_possible),3);calls+=1
  actual=F(ev['split_validation']['feasible_hypervolume_exact'])
  assert actual<=hv<=hvpossible<=href
  success=bool(correct) and hv>=F(9,10)*href
  possible_success=bool(correct_possible) and hvpossible>=F(9,10)*href
  assert not ev['split_validation']['safe_quality_success']['9/10'] or success
  row={'model_id':model,'replication':rep,'status':'completed','fixed_rule_accepted_design_count':len(accepted),'fixed_rule_accepted_truly_feasible_count':len(correct),'fixed_rule_accepted_truly_infeasible_count':len(accepted-feasible),'numeric_cross_zero_design_count':len(possible-accepted),'numeric_cross_zero_truly_feasible_count':len(correct_possible-correct),'evaluator_oracle_hypervolume_exact':str(hv),'evaluator_oracle_relative_hypervolume_exact':str(hv/href),'evaluator_oracle_primary_success':success,'numeric_possible_oracle_hypervolume_exact':str(hvpossible),'numeric_possible_oracle_primary_success':possible_success,'original_split_primary_success':ev['split_validation']['safe_quality_success']['9/10'],'original_directional_primary_success':ev['directional_tolerance']['safe_quality_success']['9/10'],'original_joint_likelihood_primary_success':ev['joint_likelihood']['safe_quality_success']['9/10'],'original_split_hypervolume_exact':str(actual),'original_validated_subset_inside_fixed_accepted_and_truth':True,'original_P_risk_endpoints_matched':len(rec['selected_keys']),'costs':{'risk_calculations':3125,'reference_optimizations':calls,'saved_V_snapshots_read':1,'raw_response_records_read':0,'new_simulation_evaluations':0,'statistical_fits':0,'algorithm_runs':0,'path_calculation_seconds':time.perf_counter()-tick}}
  save(base/'models'/model/f'rep{rep:02d}'/'summary.json',row);rows.append(row)
 print(json.dumps({'phase':phase,'model_id':model,'paths_completed':len(rows),'risk_calculations':3125*len(rows)}),flush=True)
phase_record={'status':'passed','phase':phase,'completed_paths':len(rows),'risk_calculations':sum(r['costs']['risk_calculations'] for r in rows),'reference_optimizations':sum(r['costs']['reference_optimizations'] for r in rows),'elapsed_seconds':time.perf_counter()-start,'numeric_cross_zero_designs':sum(r['numeric_cross_zero_design_count'] for r in rows),'original_P_risk_endpoints_matched':sum(r['original_P_risk_endpoints_matched'] for r in rows),'oracle_primary_success_counts':{m:sum(r['evaluator_oracle_primary_success'] for r in rows if r['model_id']==m) for m in models}}
save(base/('first_run_summary.json' if phase=='first' else 'remaining_run_summary.json'),phase_record)
if phase=='remaining':
 rows=[read(base/'models'/m/f'rep{r:02d}'/'summary.json') for m in models for r in range(32)]
 cells=[]
 for m in models:
  rr=[r for r in rows if r['model_id']==m]; ratios=[F(r['evaluator_oracle_relative_hypervolume_exact']) for r in rr]
  cells.append({'model_id':m,'replications':32,'oracle_primary_success':sum(r['evaluator_oracle_primary_success'] for r in rr),'numeric_possible_oracle_primary_success':sum(r['numeric_possible_oracle_primary_success'] for r in rr),'original_directional_primary_success':sum(r['original_directional_primary_success'] for r in rr),'original_split_primary_success':sum(r['original_split_primary_success'] for r in rr),'original_joint_likelihood_primary_success':sum(r['original_joint_likelihood_primary_success'] for r in rr),'directional_success_impossible_under_fixed_validation':sum(r['original_directional_primary_success'] and not r['numeric_possible_oracle_primary_success'] for r in rr),'directional_success_with_oracle_capacity_but_original_split_failure':sum(r['original_directional_primary_success'] and r['evaluator_oracle_primary_success'] and not r['original_split_primary_success'] for r in rr),'oracle_capacity_available_but_original_split_failed':sum(r['evaluator_oracle_primary_success'] and not r['original_split_primary_success'] for r in rr),'oracle_relative_hypervolume_minimum_exact':str(min(ratios)),'oracle_relative_hypervolume_mean_exact':str(sum(ratios,F(0))/32),'oracle_relative_hypervolume_maximum_exact':str(max(ratios)),'numeric_cross_zero_design_count':sum(r['numeric_cross_zero_design_count'] for r in rr)})
 counts={k:sum(r['costs'][k] for r in rows) for k in rows[0]['costs']}
 totals={k:sum(c[k] for c in cells) for k in ('oracle_primary_success','numeric_possible_oracle_primary_success','original_directional_primary_success','original_split_primary_success','original_joint_likelihood_primary_success','directional_success_impossible_under_fixed_validation','directional_success_with_oracle_capacity_but_original_split_failure','oracle_capacity_available_but_original_split_failed')}
 total={'status':'completed','completed_paths':288,'scope':'Evaluator-only diagnostic on fixed saved V statistics and original calibrated margins. A_V={x:U_V(x)<=0} is a fixed-rule acceptance set, not a simultaneous safety confidence set; true feasibility is supplied only to this evaluator. No oracle keys or deployable recommendations are saved.','necessary_condition':'Any capacity-three safe final subset retained under these same V statistics and acceptance rule lies in A_V intersect F, hence its HV is at most the evaluator oracle HV. If numerical cross-zero intervals occur, the additional possible-set oracle is the conservative upper comparison.','fixed_public_margin_unchanged':True,'original_subsets_and_P_risk_endpoints_all_matched':True,'aggregate_descriptive_counts':totals,'cells':cells,'costs':counts,'total_two_phase_elapsed_seconds':read(base/'first_run_summary.json')['elapsed_seconds']+phase_record['elapsed_seconds']}
 save(base/'summary.json',total)
 print(json.dumps(total),flush=True)
else:print(json.dumps(phase_record),flush=True)
