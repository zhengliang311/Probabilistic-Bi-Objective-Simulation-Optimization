"""Recovery correctness and small lifecycle fixtures, not research replications."""
from copy import deepcopy
from fractions import Fraction as F
import json
import sys
from uuid import uuid4

import pytest

from research_v3 import finalize_sampling_design_information as finalizer
from research_v3.sampling_design_information import PublicInformation, diagnose_design, compare_designs


def toy_rows():
    public=PublicInformation([[1,0],[1,'1/4'],[1,'1/2'],[1,'3/4'],[1,1]], ['1/2']*5)
    return diagnose_design(public,[0,1,2]),diagnose_design(public,[0,2,4])


def test_prescribed_metrics_match_original_comparison_exactly():
    old,new=toy_rows(); original=compare_designs(old,new)
    fixed=finalizer.prescribed_comparison(old,new)
    expected=deepcopy(original)
    del expected['h_pointwise_ratio_statistics']['mean_exact']
    expected['unprescribed_pointwise_ratio_mean_omitted']=True
    assert fixed==expected
    assert F(fixed['h_mean_new_over_old_exact'])==sum(map(F,new['h_exact']))/sum(map(F,old['h_exact']))


def test_ratio_of_means_is_not_mean_of_ratios():
    old,new=toy_rows()
    old['h_exact']=['1','4'];new['h_exact']=['1','2']
    result=finalizer.prescribed_comparison(old,new)
    assert result['h_mean_new_over_old_exact']=='3/5'
    assert sum(map(F,result['h_pointwise_new_over_old_exact']))/2==F(3,4)
    assert 'mean_exact' not in result['h_pointwise_ratio_statistics']


def test_large_unrequested_mean_never_blocks_prescribed_metrics():
    old,new=toy_rows()
    integers=[10**1000+i for i in (1,3,7,9,13)]
    old['h_exact']=[str(i) for i in integers];new['h_exact']=['1']*5
    if sys.get_int_max_str_digits()==4300:
        with pytest.raises(ValueError,match='4300 digits'):
            str(sum((F(1,i) for i in integers),F(0))/5)
    result=finalizer.prescribed_comparison(old,new)
    assert result['h_decreased_count']==5
    assert F(result['h_mean_new_over_old_exact'])==F(5,sum(integers))
    assert [F(s) for s in result['h_pointwise_new_over_old_exact']]==[F(1,i) for i in integers]


@pytest.mark.parametrize('field,value',[('public_identity','different'),('budget',4),('h_exact',[]),('h_exact',['0']*5)])
def test_mismatched_or_nonpositive_records_rejected(field,value):
    old,new=toy_rows();new[field]=value
    with pytest.raises(ValueError): finalizer.prescribed_comparison(old,new)


@pytest.fixture
def deployment(monkeypatch):
    root=finalizer.ROOT/'reviews/sampling_finalizer_unit_fixtures'/uuid4().hex
    root.mkdir(parents=True)
    monkeypatch.setattr(finalizer,'ROOT',root)
    monkeypatch.setattr(finalizer,'NEW_SOURCES',('code.py',))
    monkeypatch.setattr(finalizer,'AUDITOR','auditor.py')
    monkeypatch.setattr(finalizer,'BUDGETS',(3,4,5))
    (root/'code.py').write_text('# synthetic recovery source\n',encoding='utf-8')
    (root/'auditor.py').write_text('# synthetic independent reviewer\n',encoding='utf-8')
    source=root/'source';source.mkdir()
    public=PublicInformation([[1,0],[1,'1/4'],[1,'1/2'],[1,'3/4'],[1,1]], ['1/2']*5)
    for method,order in zip(finalizer.METHODS,((0,1,2,3,4),(0,4,2,1,3))):
        for n in finalizer.BUDGETS:
            row=diagnose_design(public,order[:n]);row['method']=method
            finalizer.save(source/f'rows/{method}_n{n}.json',row)
    failure={'execution_body_seconds':1.,'counts':{'initial_design_keys':2,'steps_completed':3,
        'selection_records_saved':3,'candidate_scores_evaluated':6,'rows_completed':6,'comparisons_completed':0,
        'response_values_parsed':0,'new_simulator_calls':0,'new_fits':0,'new_recommendations':0}}
    for name,record in [('failure.json',failure),('ready.json',{}),('public_inputs.json',{'public_identity':public.public_identity}),
                        ('selected_order.json',{}),('selection_steps.jsonl',{})]:
        finalizer.save(source/name,record)
    def original_state(path):
        assert path==source
        hashes={p.relative_to(root).as_posix():finalizer.sha(p) for p in source.rglob('*') if p.is_file()}
        return deepcopy(failure),hashes
    monkeypatch.setattr(finalizer,'original_state',original_state)
    output=root/'recovered';finalizer.prepare(source,output)
    pre=root/'pre.json'
    finalizer.save(pre,{'status':'passed','prepared_ready_sha256':finalizer.sha(output/'ready.json'),
                       'audit_source_sha256':finalizer.sha(root/'auditor.py')})
    return root,source,output,pre


def test_recovery_uses_saved_rows_and_counts_only_new_comparisons(deployment):
    _,source,output,pre=deployment
    before={p.name:finalizer.sha(p) for p in (source/'rows').iterdir()}
    result=finalizer.execute(source,output,pre)
    assert result['status']=='complete_public_information_diagnostic'
    assert result['new_counts']['comparisons_completed']==3
    assert all(v==0 for k,v in result['new_counts'].items() if k!='comparisons_completed')
    assert result['counts']['steps_completed']==3 and result['counts']['rows_completed']==6
    assert before=={p.name:finalizer.sha(p) for p in (source/'rows').iterdir()}
    assert not (source/'summary.json').exists() and not (output/'rows').exists()
    for row in finalizer.load(output/'results.json'):
        assert row['sha256']==finalizer.sha(source/row['path'])


@pytest.mark.parametrize('target',['source','recovery_source','preaudit'])
def test_changed_source_or_review_refused_before_start(deployment,target):
    root,source,output,pre=deployment
    path={'source':source/'ready.json','recovery_source':root/'code.py','preaudit':pre}[target]
    if target=='preaudit':
        data=finalizer.load(pre);data['status']='failed';finalizer.save(pre,data,replace=True)
    else:
        with path.open('a',encoding='utf-8') as handle: handle.write(' ')
    with pytest.raises(ValueError): finalizer.execute(source,output,pre)
    assert not (output/'started.json').exists()


def test_cumulative_limit_does_not_reset_previous_work(deployment,monkeypatch):
    _,source,output,pre=deployment
    monkeypatch.setattr(finalizer,'TOTAL_TIME_LIMIT',.5)
    result=finalizer.execute(source,output,pre)
    assert result['status']=='resource_limit_incomplete'
    assert result['previous_execution_body_seconds']==1.
    assert result['new_counts']['comparisons_completed']==0
    assert not (output/'summary.json').exists()


def test_no_overwrite_or_replay(deployment):
    _,source,output,pre=deployment
    with pytest.raises(FileExistsError): finalizer.prepare(source,output)
    finalizer.execute(source,output,pre);before=finalizer.sha(output/'summary.json')
    with pytest.raises(ValueError): finalizer.execute(source,output,pre)
    assert finalizer.sha(output/'summary.json')==before


def test_failure_retains_already_saved_comparison(deployment,monkeypatch):
    _,source,output,pre=deployment
    compare=finalizer.prescribed_comparison
    calls=0
    def fail_second(old,new):
        nonlocal calls
        calls+=1
        if calls==2: raise ArithmeticError('synthetic second comparison failure')
        return compare(old,new)
    monkeypatch.setattr(finalizer,'prescribed_comparison',fail_second)
    with pytest.raises(ArithmeticError): finalizer.execute(source,output,pre)
    saved=finalizer.load(output/'failure.json')
    assert saved['new_counts']['comparisons_completed']==1
    assert (output/'comparisons/n3.json').exists()
    assert not (output/'summary.json').exists()
