"""Independent deterministic checks; never call a Gaussian source/calibration."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from research_v3 import full_domain_budget_performance as subject


def independent_p(b, c):
    n = b+c
    if not n:
        return F(1)
    # Sum both disjoint symmetric tails, except the central overlap case.
    k = min(b, c)
    if 2*k == n:
        return F(1)
    return F(sum(math.comb(n,j) for j in range(n+1)
                 if j <= k or j >= n-k), 2**n)


def independent_holm(values):
    ordered = sorted(range(len(values)), key=lambda i: (values[i],i))
    answer = [None]*len(values)
    for rank, i in enumerate(ordered):
        answer[i] = min(F(1), max((len(values)-j)*values[ordered[j]]
                                 for j in range(rank+1)))
    return answer


def expect_error(function, *args, **kwargs):
    try:
        function(*args, **kwargs)
    except (ValueError, TypeError, RuntimeError, StopIteration):
        return
    raise AssertionError('Expected rejection')


def check_summary():
    rows=[]
    choices=tuple(map(F, ('2/5','3/5','17/20','19/20','1')))
    for w in range(3):
        for r in range(64):
            for m,(method,n) in enumerate(subject.VIEWS):
                t=(7*r+5*w+11*m)%64
                empty=t%17==0
                unsafe=not empty and t%19==0
                ratio=F(0) if empty else choices[t%5]
                rows.append({'world_index':w,'replication':r,'budget':n,'method':method,
                    'unsafe':unsafe,'empty':empty,'empty_parameter_intersection':empty and t%2==0,
                    'numerical_abstention':empty and t%2!=0,'accepted_count':0 if empty else 3,
                    'ambiguous_numeric_designs_abstained':0,
                    'relative_hypervolume_exact':str(ratio),'feasible_hypervolume_exact':str(ratio),
                    'feasible_hypervolume_loss_exact':str(1-ratio),'inference_seconds':0,
                    'safe_quality_success':{q:not empty and not unsafe and ratio>=F(q) for q in subject.RHOS}})
    result=subject.summarize_results(rows)
    assert (len(result['cells']),len(result['budget_pairs']),len(result['primary_tests']))==(9,24,6)
    lookup={(r['world_index'],r['replication'],r['method']):r for r in rows}
    for cell in result['cells']:
        selected=[lookup[cell['world_index'],r,cell['method']] for r in range(64)]
        for field in ('empty','unsafe'):
            assert cell[field]['count']==sum(x[field] for x in selected)
        for rho in subject.RHOS:
            assert cell['success'][rho]['count']==sum(x['safe_quality_success'][rho] for x in selected)
        exact=sum((F(x['relative_hypervolume_exact']) for x in selected),F(0))/64
        assert F(cell['mean_relative_hypervolume_exact'])==exact
    for pair in result['budget_pairs']:
        w,m,rho=pair['world_index'],pair['prefix_method'],pair['rho']
        c=Counter((lookup[w,r,m]['safe_quality_success'][rho],
                   lookup[w,r,'full_domain']['safe_quality_success'][rho]) for r in range(64))
        assert (pair['full_only_success'],pair['prefix_only_success'],pair['both_success'],pair['both_failure'])==(
            c[False,True],c[True,False],c[True,True],c[False,False])
        assert F(pair['paired_difference_exact'])==F(c[False,True]-c[True,False],64)
        deltas=[F(lookup[w,r,'full_domain']['relative_hypervolume_exact'])-F(lookup[w,r,m]['relative_hypervolume_exact']) for r in range(64)]
        assert F(pair['paired_relative_hypervolume_difference_exact'])==sum(deltas,F(0))/64
        assert [pair['relative_hypervolume_'+s+'_count'] for s in ('worsened','equal','improved')]==[
            sum(x<0 for x in deltas),sum(x==0 for x in deltas),sum(x>0 for x in deltas)]
    values=[independent_p(x['full_only_success'],x['prefix_only_success']) for x in result['primary_tests']]
    adjusted=independent_holm(values)
    for row,p,a in zip(result['primary_tests'],values,adjusted):
        assert F(row['p_exact'])==p and F(row['adjusted_p_exact'])==a
        assert row['reject']==(a<=F(1,20)) and row['rho']=='9/10'
    # Fail closed for incomplete identities, duplicated data, and scientific contradictions.
    expect_error(subject.summarize_results,rows[:-1])
    expect_error(subject.summarize_results,rows[:-1]+rows[:1])
    broken=deepcopy(rows);broken[0]['safe_quality_success']['9/10']=True
    expect_error(subject.summarize_results,broken)
    broken=deepcopy(rows);broken[0]['unsafe']=True
    expect_error(subject.summarize_results,broken)
    broken=deepcopy(rows);broken[1]['relative_hypervolume_exact']='1/7'
    expect_error(subject.summarize_results,broken)
    return {'artificial_rows':len(rows),'cells':9,'budget_pairs':24,'primary_tests':6,'rejection_checks':5}


def check_sampler():
    # These are deliberately synthetic public arrays and a deterministic function.
    # No default generator is created; no old/new performance observations are read.
    features=[(1,0,0,0,0,0)]*3125
    scales=[F(1,2)]*3125
    orders={subject.METHODS[0]:tuple(range(960)),subject.METHODS[1]:tuple(range(500,1460)),
            'full_domain':tuple(range(3125))}
    calls=[]
    def fake():
        calls.append(None)
        return float(len(calls))
    cache=subject.SharedResponseCache(features,scales,orders,0,0,normal_source=fake)
    assert cache.normal_source=='injected_test_source' and cache.seed_entropy==(20260910,1500910,0,0)
    expect_error(cache.prefix_view,subject.METHODS[0],960)
    expect_error(cache.draw,1)
    assert not calls
    for key in range(3125):
        item=cache.draw_next()
        assert item['key']==key and item['scalar_call_index']==key+1
        assert float.fromhex(item['response_hex'])==float(F(-11,20))+0.5*(key+1)
    assert len(calls)==3125 and cache.complete
    views={m:cache.prefix_view(m,n) for m,n in subject.VIEWS}
    assert all(tuple(k for k,_ in views[m])==orders[m] for m in subject.METHODS)
    assert set(dict(views[subject.METHODS[0]]))==set(range(960))
    for key in range(500,960):
        assert dict(views[subject.METHODS[0]])[key]==dict(views[subject.METHODS[1]])[key]
    assert isinstance(views['full_domain'],tuple)
    counts=cache.counts()
    assert counts['scalar_calls_attempted']==counts['new_scalar_responses']==3125
    assert counts['view_response_reads']==counts['unique_method_key_reads']==5045
    assert counts['repeated_budget_view_reads']==0 and counts['prefix_views_created']==3
    assert counts['distinct_cached_keys_returned']==3125
    expect_error(cache.prefix_view,subject.METHODS[0],960)
    expect_error(cache.draw_next)
    failed_calls=[]
    def fail():
        failed_calls.append(None)
        raise RuntimeError('synthetic source failure')
    failed=subject.SharedResponseCache(features,scales,orders,0,1,normal_source=fail)
    expect_error(failed.draw_next)
    expect_error(failed.draw_next)
    assert len(failed_calls)==1 and failed.counts()['failed']
    assert failed.counts()['scalar_calls_attempted']==1 and failed.counts()['scalar_draws_completed']==0
    return {'deterministic_fake_values':3125,'additional_intentional_failed_fake_calls':1,
            'actual_gaussian_rng_calls':0,'formal_scalar_responses':0,'view_member_count':5045,
            'incomplete_and_repeat_rejections':True,'failure_disables_cache':True}


def main():
    total=0
    for d in range(65):
        for b in range(d+1):
            c=d-b
            assert subject.exact_conditional_pvalue(b,c)==independent_p(b,c)
            total+=1
    vectors=((F(0),F(1),F(1,100),F(1,100),F(1,10),F(1,2)),(F(1),)*6,(F(0),)*6,
             (F(1,120),F(1,100),F(1,80),F(1,60),F(1,40),F(1,20)))
    for values in vectors:
        actual=subject.holm_adjust(values)
        for row,expected in zip(actual,independent_holm(values)):
            assert F(row['adjusted_p_exact'])==expected and row['reject']==(expected<=F(1,20))
    report={'status':'PASS_deterministic_independent_design_checks','paired_p_cases':total,
        'holm_boundary_vectors':len(vectors),'summary':check_summary(),'sampler':check_sampler(),
        'no_formal_data_read':True,'critical_values_computed':0,'formal_simulator_calls':0,
        'scope':'Pure artificial outcome tables and injected deterministic sources; no empirical performance evidence.',
        'source_hashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in (
            'research_v3/full_domain_budget_performance.py','reviews/check_full_domain_budget_design_review.py')}}
    destination=ROOT/'reviews/full_domain_budget_design_synthetic_check.json'
    destination.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
