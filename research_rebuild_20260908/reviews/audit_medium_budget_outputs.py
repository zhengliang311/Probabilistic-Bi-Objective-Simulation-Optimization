"""Independent complete audit of saved medium-budget responses and results.

No sampler, RNG, fitted producer, production CDF or production HV is called.
WLS is reconstructed with common-denominator integer sums. Square roots use
integer-root rational enclosures; accepted portfolios use exhaustive integer
frontier enumeration. CP display endpoints are checked by mpmath beta CDF.
"""
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations
from math import lcm, isqrt, fsum, isclose, isfinite, sqrt
from pathlib import Path
import datetime
import hashlib
import importlib.util
import json
import time
import mpmath as mp

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'outputs/medium_budget_development'
OUTPUT = ROOT/'reviews/medium_budget_output_independent_audit.json'
_spec = importlib.util.spec_from_file_location('independent_preparation_audit',ROOT/'reviews/audit_medium_budget_pre_execution.py')
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)
optimum = _module.optimum
sha = _module.sha


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def close(a,b):
    assert isclose(float(a),float(b),rel_tol=2e-12,abs_tol=2e-13),(a,b)


def interval(row):
    lo,hi=map(F,row)
    assert lo<=hi
    return lo,hi


def sqrt_bounds(value):
    assert value>=0
    denominator=10**110
    numerator=isqrt(value.numerator*denominator**2//value.denominator)
    low=F(numerator,denominator)
    high=low if low*low==value else F(numerator+1,denominator)
    assert low*low<=value<=high*high
    return low,high


def add(a,b):
    return a[0]+b[0],a[1]+b[1]


def scale(a,b):
    assert b>=0
    return a[0]*b,a[1]*b


def cap(a,b):
    return min(a[0],b[0]),min(a[1],b[1])


def contains(serial,expected):
    lo,hi=interval(serial)
    assert lo<=expected[0]<=expected[1]<=hi,(serial,tuple(map(str,expected)))


def fixed_value(value):
    return value,value


def hv(objectives,keys):
    return sum(((-1)**(count+1)*(1-max(objectives[k][0] for k in group))
                *(1-max(objectives[k][1] for k in group))
                for count in range(1,len(keys)+1) for group in combinations(keys,count)),F(0))


def exact_statistics(responses,means,integer_weights,weight_denominator,budgets):
    # Future response exponents only choose an arithmetic common denominator;
    # each returned statistic uses precisely its own prefix observations.
    rational_responses=[F.from_float(value) for _,value in responses]
    common=lcm(400,*(value.denominator for value in rational_responses))
    weighted=squares=total_weight=0
    states={}
    for n,((key,_),value) in enumerate(zip(responses,rational_responses),1):
        centered=(value-means[key])*common
        assert centered.denominator==1
        number=centered.numerator
        weight=integer_weights[key]
        weighted+=weight*number
        squares+=weight*number*number
        total_weight+=weight
        if n in budgets:
            precision=F(total_weight,weight_denominator)
            theta=F(weighted,common*total_weight)
            sse=F(squares*total_weight-weighted*weighted,total_weight*weight_denominator*common*common)
            assert sse>=0
            states[n]=(theta,sse,precision)
    assert set(states)==set(budgets)
    return states


@lru_cache(maxsize=None)
def beta_endpoint_check(value,a,b,target):
    with mp.workdps(70):
        p=mp.mpf(float(value))
        result=mp.betainc(a,b,0,p,regularized=True)
        assert abs(result-mp.mpf(str(target)))<mp.mpf('3e-11'),(value,a,b,target,result)


def cp_check(record,count,n=64):
    assert record['count']==count
    close(record['proportion'],F(count,n))
    low,high=record['pointwise_two_sided_95_cp']
    if count==0:
        assert low==0
    else:
        beta_endpoint_check(low,count,n-count+1,.025)
    if count==n:
        assert high==1
    else:
        beta_endpoint_check(high,count+1,n-count,.975)


def main():
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    clock=time.monotonic()
    protocol,ready,summary,rows,geometry,calibration=(read(SOURCE/name) for name in
        ('protocol.json','ready.json','summary.json','results.json','geometry.json','calibration.json'))
    preparation=read(ROOT/'reviews/medium_budget_pre_execution_audit.json')
    assert preparation['status']=='passed'
    assert preparation['protocol_sha256']==summary['protocol_sha256']==sha(SOURCE/'protocol.json')
    assert preparation['ready_sha256']==summary['ready_sha256']==sha(SOURCE/'ready.json')
    assert summary['source_hashes']==protocol['source_hashes']==ready['source_hashes']
    for name,digest in ready['source_hashes'].items():
        assert sha(ROOT/name)==sha(SOURCE/'source_snapshot'/name)==digest
    for name,digest in ready['input_hashes'].items():
        assert sha(SOURCE/name)==digest
    assert not (SOURCE/'failure.json').exists()
    started=read(SOURCE/'started.json')
    assert started['ready_sha256']==sha(SOURCE/'ready.json') and started['state']=='started_once'
    assert summary['events_sha256']==sha(SOURCE/'events.jsonl')
    public=protocol['public_problem']
    means=tuple(map(F,public['means']));scales=tuple(map(F,public['scales']))
    objectives=tuple(tuple(map(F,p)) for p in public['objectives'])
    order=protocol['order'];budgets=protocol['budgets'];methods=protocol['methods'];rhos=protocol['rhos']
    expected_ids=[f'world{w}_seed{s:02d}' for w in range(3) for s in range(64)]
    by_run={run_id:{'responses':[],'recommendations':{},'pending':None,'evaluated':False}
            for run_id in expected_ids}
    event_counts=Counter();completed_order=[];recommendation_events={}
    total_reserved=total_completed=0
    current_run=0
    for event_index,line in enumerate((SOURCE/'events.jsonl').open(encoding='utf-8')):
        event=json.loads(line)
        event_counts[event['event']]+=1
        run_id=event['run_id']
        assert run_id==expected_ids[current_run]
        assert run_id==f"world{event['world_index']}_seed{event['seed']:02d}"
        state=by_run[run_id]
        assert not state['evaluated']
        if event['event']=='reserved':
            assert state['pending'] is None
            position=len(state['responses'])
            assert event['start_index']==position
            keys=event['keys'];assert 1<=len(keys)<=64
            assert keys==order[position:position+len(keys)]
            next_budget=next(n for n in budgets if n>position)
            assert position+len(keys)<=next_budget
            assert len(keys)==min(64,next_budget-position)
            state['pending']=(position,keys)
            total_reserved+=len(keys)
        elif event['event']=='completed':
            position,keys=state['pending']
            assert event['start_index']==position
            assert [r['key'] for r in event['responses']]==keys
            for record in event['responses']:
                value=float.fromhex(record['response_hex'])
                assert isfinite(value) and value.hex()==record['response_hex']
                state['responses'].append((record['key'],value))
            total_completed+=len(keys);state['pending']=None
        elif event['event']=='recommendation_saved':
            assert state['pending'] is None
            n,method=event['budget'],event['method']
            assert n in budgets and method in methods and len(state['responses'])==n
            assert (n,method) not in state['recommendations']
            expected_name=f'{run_id}_n{n}_{method}.json'
            path=SOURCE/event['path']
            assert path.parent==SOURCE/'recommendations' and path.name==expected_name
            assert sha(path)==event['sha256']
            record=read(path)
            assert record['run_id']==run_id and record['budget']==n and record['method']==method
            state['recommendations'][n,method]=record
            recommendation_events[run_id,n,method]=event
        elif event['event']=='run_evaluated':
            assert state['pending'] is None
            assert event['records']==6 and event['all_keys_unique'] is True
            assert len(state['responses'])==len({key for key,_ in state['responses']})==960
            assert set(state['recommendations'])=={(n,m) for n in budgets for m in methods}
            state['evaluated']=True;completed_order.append(run_id);current_run+=1
        else:
            raise AssertionError('Unexpected execution event: '+event['event'])
    assert current_run==len(expected_ids)==192 and completed_order==expected_ids
    assert total_reserved==total_completed==summary['counts']['reserved']==summary['counts']['completed']==184320
    assert summary['counts']['runs_completed']==192 and summary['counts']['independent_evaluation_calls']==0
    assert event_counts=={'reserved':3072,'completed':3072,'recommendation_saved':1152,'run_evaluated':192}
    assert len(rows)==summary['method_budget_records']==1152
    identities=[(row['run_id'],row['budget'],row['method']) for row in rows]
    assert len(set(identities))==1152
    assert set(identities)==set(recommendation_events)
    row_map=dict(zip(identities,rows))
    assert len(list((SOURCE/'recommendations').glob('*.json')))==1152
    assert len(list((SOURCE/'evaluations').glob('*.json')))==192
    for run_id in expected_ids:
        evaluation_rows=read(SOURCE/'evaluations'/f'{run_id}.json')
        assert len(evaluation_rows)==6
        assert evaluation_rows==[row_map[run_id,n,m] for n in budgets for m in methods]
    weights=tuple(1/(s*s) for s in scales)
    weight_denominator=lcm(*(weight.denominator for weight in weights))
    integer_weights=tuple(weight.numerator*(weight_denominator//weight.denominator) for weight in weights)
    theta_max=F(public['theta_bounds'][1]);vmax=F(public['variance_bounds'][1])
    theta_min=F(public['theta_bounds'][0]);vmin=F(public['variance_bounds'][0])
    unique_scales=sorted(set(scales));multiplicity=Counter(scales)
    z=F('1.281551565545');zmid=(z+F('1.281551565544'))/2
    prior_sd=sqrt_bounds(vmax)
    hp=F(geometry['prior']['optimum_lower_exact'])
    hv_cache={};narrow_q_intervals=acceptance_point_checks=0
    total_inference_time=0.0
    for run_index,run_id in enumerate(expected_ids):
        world=run_index//64;seed=run_index%64
        state=by_run[run_id];responses=state['responses']
        statistics=exact_statistics(responses,means,integer_weights,weight_denominator,budgets)
        truth=geometry['worlds'][world]
        feasible=set(truth['feasible_keys']);h0=F(truth['optimum_lower_exact'])
        source_theta,source_v=F(truth['theta']),F(truth['variance'])
        assert source_v==1
        for n in budgets:
            theta,sse,precision=statistics[n]
            assert precision==F(calibration[str(n)]['precision_exact'])
            se=sqrt_bounds(sse/((n-1)*precision))
            innovation=[(value-float(means[k]+source_theta))/float(scales[k]) for k,value in responses[:n]]
            innovation_mean=fsum(innovation)/n
            centered=[v-innovation_mean for v in innovation]
            m2=fsum(v*v for v in centered)/n
            moments={'mean':innovation_mean,'centered_second_moment':m2,
                     'skewness':fsum(v**3 for v in centered)/n/m2**1.5,
                     'excess_kurtosis':fsum(v**4 for v in centered)/n/m2**2-3}
            for method in methods:
                rec=state['recommendations'][n,method]
                row=row_map[run_id,n,method]
                assert row['world_index']==world and row['seed']==seed
                event=recommendation_events[run_id,n,method]
                assert row['recommendation_path']==event['path'] and row['recommendation_sha256']==event['sha256']
                assert rec['inference_seconds']==row['inference_seconds']>=0
                total_inference_time+=rec['inference_seconds']
                contains(rec['theta_estimate_interval'],fixed_value(theta))
                contains(rec['sse_interval'],fixed_value(sse))
                contains(rec['variance_estimate_interval'],fixed_value(sse/(n-1)))
                contains(rec['standard_error_interval'],se)
                assert F(rec['precision_exact'])==precision
                table={F(item['scale']):item for item in rec['q_bound_table']}
                assert len(table)==len(rec['q_bound_table'])==len(unique_scales)==100
                assert set(table)==set(unique_scales)
                if method==methods[0]:
                    constants=calibration[str(n)]['rectangle']
                    t,c=F(constants['student_upper']),F(constants['chi_square_lower'])
                    theta_raw=add(fixed_value(theta),scale(se,t))
                    variance_raw=sse/c
                    sd_raw=sqrt_bounds(variance_raw)
                    theta_used=cap(theta_raw,fixed_value(theta_max))
                    sd_used=sqrt_bounds(min(variance_raw,vmax))
                    diagnostic=rec['bound_diagnostics']
                    contains(diagnostic['theta_upper_uncapped'],theta_raw)
                    contains(diagnostic['variance_upper_uncapped'],fixed_value(variance_raw))
                    used_theta=min(F(diagnostic['theta_upper_uncapped'][1]),theta_max)
                    used_variance=min(F(diagnostic['variance_upper_uncapped'][1]),vmax)
                    assert F(diagnostic['theta_upper_used'])==used_theta
                    assert F(diagnostic['variance_upper_used'])==used_variance
                    empty=used_theta<theta_min or used_variance<vmin
                else:
                    constants=calibration[str(n)]['endpoint']
                    kmin,kmax=(F(constants[label]['critical_upper']) for label in ('minimum_scale','maximum_scale'))
                    low=add(fixed_value(theta),scale(se,kmin))
                    high=add(fixed_value(theta),scale(se,kmax))
                    contains(rec['bound_diagnostics']['minimum_scale_upper_uncapped'],low)
                    contains(rec['bound_diagnostics']['maximum_scale_upper_uncapped'],high)
                    empty=False
                assert rec['empty_parameter_rectangle'] is empty
                for s,item in table.items():
                    prior=add(fixed_value(theta_max),scale(prior_sd,z*s))
                    if method==methods[0]:
                        raw=add(theta_raw,scale(sd_raw,z*s))
                        used=add(theta_used,scale(sd_used,z*s))
                    else:
                        lam=(s-unique_scales[0])/(unique_scales[-1]-unique_scales[0])
                        raw=add(scale(low,1-lam),scale(high,lam))
                        used=cap(raw,prior)
                    contains(item['raw_interval'],raw);contains(item['used_interval'],used)
                    assert F(item['raw_upper'])==F(item['raw_interval'][1])
                    assert F(item['used_upper'])==F(item['used_interval'][1])
                    narrow_q_intervals+=2
                accepted=[];ambiguous=0
                if not empty:
                    for key,(m,s) in enumerate(zip(means,scales)):
                        lower,upper=interval(table[s]['used_interval'])
                        if m+upper<=0: accepted.append(key)
                        elif m+lower<=0: ambiguous+=1
                assert rec['accepted_keys']==accepted
                assert rec['ambiguous_numeric_designs_abstained']==ambiguous
                acceptance_point_checks+=3125
                signature=tuple(accepted)
                if signature not in hv_cache:
                    hv_cache[signature]=optimum(objectives,signature)
                exact_hv,chosen,_,_=hv_cache[signature]
                if accepted and not chosen: chosen=(accepted[0],)
                assert F(rec['hypervolume_exact'])==exact_hv
                assert rec['recommended_keys']==list(chosen)
                safe_keys=tuple(key for key in chosen if key in feasible)
                hsafe=hv(objectives,safe_keys)
                unsafe=any(key not in feasible for key in chosen);is_empty=not chosen
                assert row['unsafe'] is unsafe and row['empty'] is is_empty
                assert F(row['feasible_hypervolume_exact'])==hsafe
                assert F(row['relative_hypervolume_exact'])==hsafe/h0
                assert F(row['feasible_hypervolume_loss_exact'])==h0-hsafe
                assert F(row['prior_gain_exact'])==hsafe-hp
                close(row['relative_hypervolume'],hsafe/h0)
                close(row['feasible_hypervolume_loss'],h0-hsafe)
                close(row['prior_relative_hypervolume'],hp/h0)
                assert row['accepted_count']==len(accepted)
                assert row['safe_quality_success']=={rho:bool(not is_empty and not unsafe and hsafe>=F(rho)*h0) for rho in rhos}
                margin=min((-(means[k]+source_theta+zmid*scales[k]) for k in chosen),default=None)
                if margin is None: assert row['minimum_selected_true_quantile_margin_diagnostic'] is None
                else: close(row['minimum_selected_true_quantile_margin_diagnostic'],margin)
                close(row['theta_estimate_error_diagnostic'],F(rec['theta_estimate_interval'][1])-source_theta)
                close(row['variance_estimate_error_diagnostic'],F(rec['variance_estimate_interval'][1])-source_v)
                for kind in ('raw','used'):
                    values={s:F(table[s][kind+'_upper'])-source_theta-zmid*s for s in unique_scales}
                    diagnostic=row['quantile_bound_excess_diagnostic'][kind]
                    close(diagnostic['minimum'],min(values.values()))
                    close(diagnostic['maximum'],max(values.values()))
                    close(diagnostic['mean'],sum((value*multiplicity[s] for s,value in values.items()),F(0))/3125)
                    assert diagnostic['undercoverage_count']==sum(multiplicity[s] for s,value in values.items() if value<0)
                for name,value in moments.items(): close(row['standardized_innovations_diagnostic'][name],value)
        if (run_index+1)%32==0: print(f'Independently checked {run_index+1}/192 saved paths',flush=True)
    close(summary['counts']['inference_seconds'],total_inference_time)
    assert len(summary['cells'])==18 and len(summary['paired_method_success'])==36 and len(summary['paired_budget_success'])==48
    cell_keys=set()
    for cell in summary['cells']:
        identity=cell['world_index'],cell['budget'],cell['method']
        assert identity not in cell_keys;cell_keys.add(identity)
        selected=[row for row in rows if (row['world_index'],row['budget'],row['method'])==identity]
        assert cell['replications']==len(selected)==64 and {r['seed'] for r in selected}==set(range(64))
        for name in ('unsafe','empty'):
            count=sum(row[name] for row in selected);cp_check(cell[name],count)
        count=cell['unsafe']['count'];upper=cell['unsafe']['pointwise_one_sided_95_upper']
        if count==64: assert upper==1
        else: beta_endpoint_check(upper,count+1,64-count,.95)
        for rho in rhos: cp_check(cell['success'][rho],sum(row['safe_quality_success'][rho] for row in selected))
        for metric in ('relative_hypervolume','feasible_hypervolume_loss','accepted_count','prior_relative_hypervolume','inference_seconds'):
            close(cell['mean_'+metric],fsum(row[metric] for row in selected)/64)
        for kind in ('raw','used'):
            close(cell['mean_quantile_upper_excess'][kind],fsum(row['quantile_bound_excess_diagnostic'][kind]['mean'] for row in selected)/64)
    for pairing in summary['paired_method_success']:
        w,n,rho=pairing['world_index'],pairing['budget'],pairing['rho']
        differences=[int(row_map[f'world{w}_seed{s:02d}',n,methods[1]]['safe_quality_success'][rho])-int(row_map[f'world{w}_seed{s:02d}',n,methods[0]]['safe_quality_success'][rho]) for s in range(64)]
        assert (pairing['band_only_success'],pairing['rectangle_only_success'],pairing['same_outcome'])==(differences.count(1),differences.count(-1),differences.count(0))
        close(pairing['paired_mean_difference'],F(sum(differences),64))
    for pairing in summary['paired_budget_success']:
        w,method,rho=pairing['world_index'],pairing['method'],pairing['rho']
        nlo,nhi=pairing['low_budget'],pairing['high_budget']
        assert (nlo,nhi) in ((60,240),(240,960))
        differences=[int(row_map[f'world{w}_seed{s:02d}',nhi,method]['safe_quality_success'][rho])-int(row_map[f'world{w}_seed{s:02d}',nlo,method]['safe_quality_success'][rho]) for s in range(64)]
        assert (pairing['improved_count'],pairing['worsened_count'],pairing['same_count'])==(differences.count(1),differences.count(-1),differences.count(0))
        close(pairing['paired_mean_difference'],F(sum(differences),64))
    result={'status':'passed','checked_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'source_directory':str(SOURCE),'results_sha256':sha(SOURCE/'results.json'),
            'summary_sha256':sha(SOURCE/'summary.json'),'events_sha256':sha(SOURCE/'events.jsonl'),
            'protocol_sha256':sha(SOURCE/'protocol.json'),'ready_sha256':sha(SOURCE/'ready.json'),
            'source_hashes':ready['source_hashes'],'prepared_input_hashes':ready['input_hashes'],
            'pre_execution_audit_sha256':sha(ROOT/'reviews/medium_budget_pre_execution_audit.json'),
            'actual_raw_response_records_read':total_completed,'reserved_designs_checked':total_reserved,
            'independent_saved_paths_checked':192,'nested_wls_states_recomputed_exactly':576,
            'method_budget_recommendations_checked':1152,'raw_or_used_scale_bound_intervals_checked':narrow_q_intervals,
            'full_design_acceptance_checks':acceptance_point_checks,'distinct_accepted_set_hv_recomputations':len(hv_cache),
            'portfolio_candidates_exhaustively_enumerated':sum(value[3] for value in hv_cache.values()),
            'individual_evaluation_files_checked':192,'event_counts':dict(event_counts),'events_checked':sum(event_counts.values()),
            'condition_cells_checked':18,'quality_count_cells_checked':72,
            'paired_method_comparisons_checked':36,'paired_budget_comparisons_checked':48,
            'cp_interval_records_checked':108,'unsafe_one_sided_records_checked':18,
            'unique_beta_cdf_endpoint_checks':beta_endpoint_check.cache_info().currsize,
            'new_raw_draws':0,'sampler_calls':0,'production_inference_calls':0,'production_hv_calls':0,
            'audit_seconds':time.monotonic()-clock,
            'audit_source_hashes':{'reviews/audit_medium_budget_outputs.py':sha(Path(__file__)),
                                   'reviews/audit_medium_budget_pre_execution.py':sha(ROOT/'reviews/audit_medium_budget_pre_execution.py')},
            'limitations':['All claims remain fixed-world known-shape development, not independent problem instances or confirmation.',
                           'Exact WLS and integer-root intervals validate inference arithmetic, not ideal-real Gaussian equivalence of a finite PRNG.',
                           'Saved CP double display endpoints checked using independent 70-digit beta CDF, with stated numerical tolerance; not machine-certified outward endpoint intervals.',
                           'Sampling/statistics/evaluation elapsed times are producer measurements; inference totals independently match all saved per-recommendation times.']}
    OUTPUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':'passed','output':str(OUTPUT),'raw_records':total_completed,
                      'recommendations':1152,'accepted_sets':len(hv_cache),'seconds':result['audit_seconds']},ensure_ascii=False),flush=True)


if __name__=='__main__':
    main()
