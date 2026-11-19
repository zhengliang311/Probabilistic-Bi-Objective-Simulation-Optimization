"""Deterministic sampling lifecycle and complete paired analysis fixtures."""
from copy import deepcopy
from fractions import Fraction as F
import math

import pytest

from research_v3 import full_domain_budget_performance as m


@pytest.fixture(autouse=True)
def no_formal_rng(monkeypatch):
    def stop(*args,**kwargs):
        raise AssertionError('Tests cannot construct a formal generator')
    monkeypatch.setattr(m.np.random,'Generator',stop)
    monkeypatch.setattr(m.np.random,'SeedSequence',stop)


def cache(source=lambda:0.,world=0,rep=0,orders=None):
    return m.SharedResponseCache([(1,0,0,0,0,0)]*3125,[F(1,2)]*3125,
        orders or {m.METHODS[0]:list(range(960)),m.METHODS[1]:list(range(500,1460)),
                   'full_domain':list(range(3125))},world,rep,normal_source=source)


def test_all_views_share_each_key_once_and_costs_are_not_inflated():
    calls=[]
    c=cache(lambda: calls.append(1) or .25)
    with pytest.raises(RuntimeError): c.prefix_view(m.METHODS[0],960)
    raw=[c.draw_next() for _ in range(3125)]
    assert [r['key'] for r in raw]==list(range(3125))
    assert [r['scalar_call_index'] for r in raw]==list(range(1,3126))
    views={method:c.prefix_view(method,n) for method,n in m.VIEWS}
    assert len(calls)==3125 and c.complete
    assert views[m.METHODS[0]][500] == views[m.METHODS[1]][0] == views['full_domain'][500]
    counts=c.counts()
    assert counts['new_scalar_responses']==counts['distinct_cached_keys_returned']==3125
    assert counts['view_response_reads']==counts['unique_method_key_reads']==5045
    assert counts['repeated_budget_view_reads']==0 and counts['prefix_views_created']==3
    assert raw[0]['response_hex']==(-.55+.5*.25).hex()
    with pytest.raises(StopIteration): c.draw_next()
    with pytest.raises(ValueError): c.prefix_view('full_domain',3125)
    with pytest.raises(ValueError): c.prefix_view(m.METHODS[0],3125)


@pytest.mark.parametrize('bad',[float('nan'),float('inf'),-float('inf')])
def test_invalid_draw_is_consumed_and_cannot_be_replaced(bad):
    c=cache(lambda:bad)
    with pytest.raises(ValueError): c.draw_next()
    assert c.counts()['scalar_calls_attempted']==1 and c.counts()['new_scalar_responses']==0
    with pytest.raises(RuntimeError): c.draw_next()
    with pytest.raises(RuntimeError): c.prefix_view('full_domain',3125)


def test_ascending_order_and_duplicate_keys_are_enforced():
    c=cache()
    with pytest.raises(ValueError): c.draw(1)
    c.draw(0)
    with pytest.raises(ValueError): c.draw(0)
    assert c.counts()['scalar_calls_attempted']==1


@pytest.mark.parametrize('world,rep',[(-1,0),(3,0),(True,0),(0,-1),(0,64),(0,0.0)])
def test_invalid_identity_cannot_initialize_a_stream(world,rep):
    with pytest.raises(ValueError): cache(world=world,rep=rep)


def test_stream_namespace_has_192_distinct_unused_identities_without_formal_draws():
    assert m.NAMESPACE==(20260910,1500910)
    assert m.NAMESPACE!=(20260909,1300913)
    states=[cache(world=w,rep=r) for w in range(3) for r in range(64)]
    assert len({c.stream_id for c in states})==192
    assert sum(c.counts()['scalar_calls_attempted'] for c in states)==0


@pytest.mark.parametrize('change',['duplicate_prefix','reorder_full','wrong_full_size','missing_view'])
def test_bad_view_definition_is_rejected(change):
    orders={m.METHODS[0]:list(range(960)),m.METHODS[1]:list(range(960)), 'full_domain':list(range(3125))}
    if change=='duplicate_prefix': orders[m.METHODS[0]][1]=0
    elif change=='reorder_full': orders['full_domain'].reverse()
    elif change=='wrong_full_size': orders['full_domain'].pop()
    else: del orders['full_domain']
    with pytest.raises(ValueError): cache(orders=orders)


def panel():
    rows=[]
    for w in range(3):
        for r in range(64):
            for j,(method,n) in enumerate(m.VIEWS):
                empty=(r+w+j)%13==0
                unsafe=not empty and (r+2*w+j)%17==0
                ratio=F(0) if empty else F((7*r+31*j+11*w)%101,100)
                h0=F(w+2,5)
                rows.append({'world_index':w,'replication':r,'method':method,'budget':n,
                    'empty':empty,'unsafe':unsafe,'accepted_count':0 if empty else 3,
                    'empty_parameter_intersection':False,'numerical_abstention':False,
                    'ambiguous_numeric_designs_abstained':0,'inference_seconds':.1,
                    'feasible_hypervolume_exact':str(ratio*h0),'relative_hypervolume_exact':str(ratio),
                    'feasible_hypervolume_loss_exact':str((1-ratio)*h0),
                    'safe_quality_success':{rho:not empty and not unsafe and ratio>=F(rho) for rho in m.RHOS},
                    'nonconverged_design_count':0,'missing_finite_lower_count':0,
                    'reliable_point_evaluations':3125,'complete_risk_grid_design_count':3125})
    return rows


def test_complete_panel_has_one_full_view_and_six_paired_tests_with_all_worsening():
    rows=panel(); result=m.summarize_results(rows)
    assert len(result['cells'])==9 and len(result['budget_pairs'])==24 and len(result['primary_tests'])==6
    assert sum(c['replications'] for c in result['cells'] if c['method']=='full_domain')==192
    index={(r['world_index'],r['replication'],r['method']):r for r in rows}
    for pair in result['budget_pairs']:
        w,method,rho=pair['world_index'],pair['prefix_method'],pair['rho']
        a=[index[w,r,method]['safe_quality_success'][rho] for r in range(64)]
        b=[index[w,r,'full_domain']['safe_quality_success'][rho] for r in range(64)]
        assert pair['full_only_success']==sum(y and not x for x,y in zip(a,b))
        assert pair['prefix_only_success']==sum(x and not y for x,y in zip(a,b))
        assert sum(pair[k] for k in ('full_only_success','prefix_only_success','both_success','both_failure'))==64
        assert sum(pair['relative_hypervolume_'+k+'_count'] for k in ('worsened','equal','improved'))==64
    assert all(t['rho']=='9/10' for t in result['primary_tests'])
    assert m.summarize_results(list(reversed(rows)))==result


@pytest.mark.parametrize('change',['duplicate','missing','bad_budget','wrong_success','unsafe_empty','wrong_ratio','missing_rho','negative_time'])
def test_incomplete_or_inconsistent_panel_is_rejected(change):
    rows=deepcopy(panel())
    if change=='duplicate': rows[-1]=rows[0]
    elif change=='missing': rows.pop()
    elif change=='bad_budget': rows[0]['budget']=3125
    elif change=='wrong_success': rows[0]['safe_quality_success']['9/10']=True
    elif change=='unsafe_empty': rows[0]['unsafe']=True
    elif change=='wrong_ratio': rows[1]['relative_hypervolume_exact']='1/2'
    elif change=='missing_rho': del rows[0]['safe_quality_success']['1']
    else: rows[0]['inference_seconds']=-1
    with pytest.raises(ValueError): m.summarize_results(rows)


def test_conditional_probabilities_and_holm_six_test_boundary():
    for total in range(17):
        for k in range(total+1):
            expected=F(sum(math.comb(total,j) for j in range(total+1) if math.comb(total,j)<=math.comb(total,k)),2**total)
            assert m.exact_conditional_pvalue(k,total-k)==expected
    assert all(x['reject'] for x in m.holm_adjust([F(1,120)]*6))
    assert not any(x['reject'] for x in m.holm_adjust([F(1,119)]*6))
