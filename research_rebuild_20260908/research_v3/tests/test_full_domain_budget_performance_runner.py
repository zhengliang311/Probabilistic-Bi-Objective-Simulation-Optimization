"""Lifecycle failures and truth isolation; only deterministic test doubles."""
from fractions import Fraction as F
import json
from pathlib import Path
from types import SimpleNamespace
import time

import pytest

from research_v3 import run_full_domain_budget_performance as runner
from research_v3.certified_numeric import Interval


@pytest.fixture
def tmp_path():
    p=Path(__file__).resolve().parents[2]/'audit/full_domain_runner_fixtures'/str(time.time_ns())
    p.mkdir(parents=True)
    return p


@pytest.fixture(autouse=True)
def forbid_rng(monkeypatch):
    def stop(*args,**kwargs): raise AssertionError('No actual RNG in lifecycle tests')
    monkeypatch.setattr(runner.np.random,'Generator',stop)
    monkeypatch.setattr(runner.np.random,'SeedSequence',stop)


def test_failed_calibration_or_preparation_is_preserved_with_cost_and_no_replay(tmp_path,monkeypatch):
    monkeypatch.setattr(runner,'ROOT',tmp_path)
    monkeypatch.setattr(runner,'SOURCES',())
    def fail(output): raise ArithmeticError('synthetic unresolved reliable calibration')
    monkeypatch.setattr(runner,'_prepare',fail)
    out=tmp_path/'output'
    with pytest.raises(ArithmeticError): runner.prepare(out)
    failure=runner.load(out/'preparation_failure.json')
    assert failure['new_scalar_calls']==0 and failure['elapsed_seconds']>=0
    with pytest.raises(FileExistsError): runner.prepare(out)


@pytest.fixture
def lifecycle(tmp_path,monkeypatch):
    monkeypatch.setattr(runner,'ROOT',tmp_path)
    views=(('a',2),('b',2),('full_domain',3))
    monkeypatch.setattr(runner,'VIEWS',views)
    out=tmp_path/'output'; shard=out/'worlds/world0'; shard.mkdir(parents=True)
    runner.save(out/'evaluation_inputs/geometry.json',{'worlds':[{'truth':True}]*3})
    keys={'a':(0,1),'b':(1,2),'full_domain':(0,1,2)}
    state={'draws':0,'attempts':0,'recommendations':0,'evaluations':0,'updates':0,
           'fail_draw':None,'fail_infer':None,'test_source':False,'bad_view':False}
    class Cache:
        union_keys=(0,1,2); seed_entropy=(0,999999,0,0); stream_id='mock'
        def __init__(self,*args): self.normal_source='injected_test_source' if state['test_source'] else 'numpy_generator_standard_normal'
        @property
        def complete(self): return state['draws']==3
        def counts(self): return {'new_scalar_responses':state['draws'],'scalar_calls_attempted':state['attempts']}
        def draw_next(self):
            assert (shard/'reservation/rep00.json').exists()
            state['attempts']+=1
            if state['fail_draw']==state['attempts']: raise OSError('mock draw failure')
            k=state['draws']; state['draws']+=1
            return {'key':k,'response_hex':float(k).hex()}
        def prefix_view(self,m,n):
            assert self.complete and (shard/'raw/rep00.jsonl').exists()
            seq=tuple(reversed(keys[m])) if state['bad_view'] else keys[m]
            return tuple((k,float(k)) for k in seq)
    class Stats:
        def __init__(self,p): self.keys=[]
        def observe(self,k,y): self.keys.append(k); state['updates']+=1
        def snapshot(self,d):
            assert tuple(self.keys)==d.sampling_keys
            return {'coefficient_intervals':[Interval.point(0)]*6,'sse':Interval.point(1),
                    'sse_natural':Interval.point(1),'sse_nonnegative_intersection_applied':False}
    class Design:
        def __init__(self,m): self.sampling_keys=keys[m]
        def as_dict(self): return {'prepared_identity':'mock'}
    def infer(*args,**kwargs):
        state['recommendations']+=1
        if state['fail_infer']==state['recommendations']: raise ArithmeticError('mock inference failure')
        assert state['evaluations']==0
        return {'nonconverged_design_count':0,'missing_finite_lower_count':0,
                'evaluations_per_design':[1]*3,'upper_risk_grid':[-1]*3}
    original_load=runner.load
    def guarded_load(path):
        if Path(path).name=='geometry.json':
            assert len(list((shard/'recommendations').glob('*.json')))==3
            assert 'all_three_recommendations_saved' in (shard/'events.jsonl').read_text()
        return original_load(path)
    def evaluate(*args): state['evaluations']+=1; return {'mock':True}
    monkeypatch.setattr(runner,'SharedResponseCache',Cache)
    monkeypatch.setattr(runner,'RegressionStatistics',Stats)
    monkeypatch.setattr(runner,'recommend_from_snapshot',infer)
    monkeypatch.setattr(runner,'evaluate',evaluate)
    monkeypatch.setattr(runner,'load',guarded_load)
    public=SimpleNamespace(features=[],scales=[],public_identity='mock')
    designs={m:{n:Design(m)} for m,n in views}
    def run():
        with (shard/'events.jsonl').open('x') as journal:
            return runner.run_pair(out,shard,0,0,public,keys,designs,{'2':{},'3':{}},journal,time.monotonic())
    return state,shard,run


def test_three_decisions_precede_truth_read_and_full_view_is_not_duplicated(lifecycle):
    state,shard,run=lifecycle
    rows,counts=run()
    assert len(rows)==3 and state['recommendations']==state['evaluations']==3
    assert state['updates']==counts['new_statistics_updates']==7
    events=[json.loads(s) for s in (shard/'events.jsonl').read_text().splitlines()]
    assert len(events)==11
    assert [e['event'] for e in events][-3:]==['all_three_recommendations_saved','evaluation_saved','replication_completed']


@pytest.mark.parametrize('which,index',[('fail_draw',1),('fail_draw',2),('fail_infer',1),('fail_infer',3)])
def test_failed_identity_preserves_calls_and_does_not_evaluate_or_replace(lifecycle,which,index):
    state,shard,run=lifecycle; state[which]=index
    with pytest.raises((ArithmeticError,OSError)): run()
    record=json.loads((shard/'pair_failures/rep00.json').read_text())
    assert record['cache_counts']['scalar_calls_attempted']==state['attempts']
    assert state['evaluations']==0 and not (shard/'evaluations').exists()
    assert (shard/'raw/rep00.jsonl').exists()


def test_injected_source_rejected_before_any_draw(lifecycle):
    state,shard,run=lifecycle; state['test_source']=True
    with pytest.raises(ValueError): run()
    assert state['draws']==state['attempts']==0


def test_wrong_view_rejected_before_inference(lifecycle):
    state,shard,run=lifecycle; state['bad_view']=True
    with pytest.raises(ValueError): run()
    assert state['draws']==3 and state['recommendations']==state['evaluations']==0


@pytest.mark.parametrize('which',['source','snapshot','input','predecessor','audit_status','audit_ready','audit_source','audit_inputs'])
def test_authentication_detects_tampering_before_world_creation(tmp_path,monkeypatch,which):
    monkeypatch.setattr(runner,'ROOT',tmp_path); monkeypatch.setattr(runner,'AUDITOR','auditor.py')
    out=tmp_path/'out'; out.mkdir()
    for p in [tmp_path/'source.py',tmp_path/'auditor.py',tmp_path/'old.json',out/'input.json',out/'source_snapshot/source.py']:
        p.parent.mkdir(parents=True,exist_ok=True); p.write_text('{}')
    ready={'predecessor_hashes':{'old.json':runner.sha(tmp_path/'old.json')},
           'new_source_hashes':{'source.py':runner.sha(tmp_path/'source.py')},
           'input_hashes':{'input.json':runner.sha(out/'input.json')}}
    runner.save(out/'ready.json',ready)
    audit={'status':'passed','prepared_ready_sha256':runner.sha(out/'ready.json'),
           'audit_source_sha256':runner.sha(tmp_path/'auditor.py'),'prepared_input_hashes':ready['input_hashes']}
    paths={'source':tmp_path/'source.py','snapshot':out/'source_snapshot/source.py',
           'input':out/'input.json','predecessor':tmp_path/'old.json'}
    if which in paths: paths[which].write_text('changed')
    else: audit[{'audit_status':'status','audit_ready':'prepared_ready_sha256',
                 'audit_source':'audit_source_sha256','audit_inputs':'prepared_input_hashes'}[which]]='changed'
    pre=tmp_path/'audit.json'; runner.save(pre,audit)
    with pytest.raises(ValueError): runner.execute_world(out,0,pre)
    assert not (out/'worlds').exists()
