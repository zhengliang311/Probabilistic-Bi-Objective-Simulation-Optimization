"""Artificial LR runner fixtures: no raw values, fitting, RNG or performance panel."""
from copy import deepcopy
from fractions import Fraction as F
import hashlib
from io import StringIO
import json
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

from research_v3 import run_regression_lr as runner


@pytest.fixture
def tmp_path():
    path=Path(__file__).resolve().parents[2]/'reviews/lr_runner_unit_fixtures'/uuid4().hex
    path.mkdir(parents=True,exist_ok=False)
    (path/'UNIT_FIXTURE_ONLY.txt').write_text('Artificial metadata/statistics only; no historical response value read or fitting.\n',encoding='utf-8')
    return path


def stat_input():
    return {'coefficient_estimate_intervals':[['-.5','-.4']]+[['0','0']]*5,
            'sse_interval':['0','2'],'sse_natural_interval':['-1','2'],
            'sse_nonnegative_intersection_applied':True}


def test_snapshot_preserves_all_intervals_and_never_uses_midpoints():
    result=runner.snapshot(stat_input())
    assert len(result['coefficient_intervals'])==6
    assert F(result['coefficient_intervals'][0].lo)==F(-1,2)
    assert F(result['coefficient_intervals'][0].hi)==F(-2,5)
    assert F(result['sse'].lo)==0 and F(result['sse'].hi)==2
    assert F(result['sse_natural'].lo)==-1
    assert result['sse_nonnegative_intersection_applied']
    invalid=stat_input();invalid['sse_interval']=['2','1']
    with pytest.raises(ValueError): runner.snapshot(invalid)


def public():
    return SimpleNamespace(objectives=((F(1,4),F(1,2)),(F(1,2),F(1,4)),(F(1,8),F(1,8)))+((F(1),F(1)),)*3122,
                           features=((1,),)*3125,capacity=3)


def truth():
    return {'feasible_keys':[0,1],'possibly_feasible_keys':[0,1],'uncertain_keys':[],
            'optimum_lower_exact':'1/2','optimum_upper_exact':'2/4'}


def recommendation(keys=(),*,kind='ordinary'):
    abstained=kind in ('numeric','empty_set')
    return {'recommended_keys':list(keys),'accepted_keys':list(keys),
            'upper_risk_grid':[] if abstained else [-1]*3125,
            'empty_parameter_intersection':kind=='empty_set','numerical_abstention':kind=='numeric',
            'ambiguous_numeric_designs_abstained':0}


@pytest.mark.parametrize('keys,unsafe,empty,hv', [([0,1],False,False,F(1,2)),([0],False,False,F(3,8)),
    ([0,2],True,False,F(3,8)),([2],True,False,F(0)),([],False,True,F(0))])
def test_evaluation_counts_whole_portfolio_safety_and_feasible_hv(keys,unsafe,empty,hv):
    result=runner.evaluate(public(),recommendation(keys),truth())
    assert (result['unsafe'],result['empty'])==(unsafe,empty)
    assert F(result['feasible_hypervolume_exact'])==hv
    for rho in runner.RHOS:
        assert result['safe_quality_success'][str(rho)] is (not unsafe and not empty and hv>=rho/2)


@pytest.mark.parametrize('kind',['numeric','empty_set','ordinary'])
def test_numerical_abstention_parameter_empty_and_empty_accepted_set_are_distinct(kind):
    result=runner.evaluate(public(),recommendation(kind=kind),truth())
    assert result['empty'] and not result['unsafe']
    assert result['numerical_abstention'] is (kind=='numeric')
    assert result['empty_parameter_intersection'] is (kind=='empty_set')
    assert not any(result['safe_quality_success'].values())


@pytest.mark.parametrize('change',['short_grid','missing_grid','abstained_with_keys','abstained_with_grid',
    'duplicate_key','invalid_key','unaccepted_key','unresolved_truth','nonpositive_h0','unequal_h0'])
def test_evaluation_rejects_inconsistent_grid_recommendation_or_truth(change):
    rec=recommendation([0]);target=truth()
    if change=='short_grid': rec['upper_risk_grid']=[1]
    elif change=='missing_grid': rec['upper_risk_grid']=[]
    elif change=='abstained_with_keys': rec=recommendation([0],kind='numeric')
    elif change=='abstained_with_grid': rec['numerical_abstention']=True
    elif change=='duplicate_key': rec['recommended_keys']=[0,0]
    elif change=='invalid_key': rec['recommended_keys']=[True]
    elif change=='unaccepted_key': rec['accepted_keys']=[]
    elif change=='unresolved_truth': target['uncertain_keys']=[2]
    elif change=='nonpositive_h0': target['optimum_lower_exact']=target['optimum_upper_exact']='0'
    else: target['optimum_upper_exact']='3/4'
    with pytest.raises(ValueError): runner.evaluate(public(),rec,target)


def comparison_rows():
    result=[];pattern={(60,0):{0},(60,1):{0,1},(240,0):{0,1},(240,1):{0},(960,0):{0,1,2,3},(960,1):{0,1,2,3}}
    for w in range(3):
        for n in runner.BUDGETS:
            for j,method in enumerate(runner.METHODS):
                for seed in range(64):
                    success=seed%4 in pattern[n,j]
                    result.append({'world_index':w,'seed':seed,'budget':n,'method':method,
                        'unsafe':False,'empty':not success,'safe_quality_success':{str(r):success for r in runner.RHOS},
                        'relative_hypervolume':float(success),'feasible_hypervolume_loss':float(not success),
                        'accepted_count':int(success),'inference_seconds':0.0,'empty_parameter_intersection':False,
                        'numerical_abstention':not success and method==runner.METHODS[1],
                        'ambiguous_numeric_designs_abstained':0})
    return result


def test_summary_complete_four_rhos_correct_pairs_and_separate_numerical_counts():
    result=runner.summarize(comparison_rows())
    assert (len(result['cells']),len(result['paired_method_comparisons']),len(result['paired_budget_comparisons']))==(18,36,48)
    for p in result['paired_method_comparisons']:
        assert p['paired_difference']=={60:.25,240:-.25,960:0}[p['budget']]
        assert p['joint_only_success']+p['ellipsoid_only_success']+p['same']==64
    for c in result['cells']:
        assert set(c['success'])=={str(r) for r in runner.RHOS}
        assert c['empty_parameter_intersection_count']==0
        assert c['numerical_abstention_count']==(c['empty']['count'] if c['method']==runner.METHODS[1] else 0)
        assert c['unsafe']['ordinary_unadjusted_one_sided_95_upper']==pytest.approx(1-.05**(1/64),abs=1e-14)


@pytest.mark.parametrize('mode',['missing','duplicate','unexpected'])
def test_summary_does_not_drop_incomplete_or_duplicate_identities(mode):
    rows=comparison_rows()
    if mode=='missing': rows.pop()
    elif mode=='duplicate': rows.append(dict(rows[0]))
    else: rows[0]['seed']=999
    with pytest.raises(ValueError): runner.summarize(rows)


def predecessor_fixture(tmp_path,monkeypatch,*,change=None):
    root=tmp_path;previous=root/'previous';original=root/'original';blobs={}
    def put(path,value): blobs[str(path)]=(json.dumps(value,sort_keys=True) if not isinstance(value,str) else value).encode()
    def digest(path): return hashlib.sha256(blobs[str(Path(path))]).hexdigest()
    def read(path): return json.loads(blobs[str(Path(path))])
    rows=[];events=[];first_rec=None
    for w in range(3):
        for seed in range(64):
            run_id=f'world{w}_seed{seed:02d}'
            for n in (60,240,960):
                rel=f'recommendations/{run_id}_n{n}.json';path=previous/rel
                rec={'world_index':w,'seed':seed,'run_id':run_id,'budget':n,'arm':runner.OLD_ARM,
                     'regression_rank':6,'degrees':n-6,'public_identity':'fixture-public',**stat_input()}
                if first_rec is None:
                    first_rec=path
                    if change=='stat_identity': rec['degrees']=n-5
                put(path,rec);hashed=digest(path)
                rows.append({'world_index':w,'seed':seed,'run_id':run_id,'budget':n,'arm':runner.OLD_ARM,
                             'recommendation_path':rel,'recommendation_sha256':hashed})
                events.append({'event':'recommendation_saved','world_index':w,'seed':seed,'run_id':run_id,
                               'budget':n,'arm':runner.OLD_ARM,'path':rel,'sha256':hashed})
    if change=='missing_row': rows.pop()
    if change=='duplicate_event': events.append(deepcopy(events[0]))
    for name in ('protocol.json','public_models.json','prepared_designs.json','calibration.json'):
        put(previous/name,{'fixture_only':name})
    put(previous/'results.json',rows);put(previous/'summary.json',{'fixture_only':True})
    put(previous/'analysis_events.jsonl',''.join(json.dumps(e)+'\n' for e in events))
    previous_source='research_v3/fixture_previous.py'
    put(root/previous_source,'# artificial source')
    put(previous/'source_snapshot'/previous_source,'# artificial source')
    for name in ('protocol.json','geometry.json'):
        put(original/name,{'fixture_original':name});put(previous/'source_inputs'/name,{'fixture_original':name})
    put(original/'events.jsonl','RAW RESPONSE VALUES MUST NOT BE PARSED')
    ready={'input_hashes':{name:digest(previous/name) for name in ('protocol.json','public_models.json','prepared_designs.json','calibration.json')},
           'new_source_hashes':{previous_source:digest(root/previous_source)},
           'old_source_hashes':{name:digest(original/name) for name in ('protocol.json','geometry.json','events.jsonl')}}
    put(previous/'ready.json',ready)
    audit={'status':'failed' if change=='audit_status' else 'passed','prepared_input_hashes':ready['input_hashes'],
           'exact_WLS_coefficient_and_SSE_states_checked':1152,'raw_response_records_read':184320,
           **{stem+'_sha256':digest(previous/(stem+suffix)) for stem,suffix in (('results','.json'),('summary','.json'),('analysis_events','.jsonl'))}}
    put(root/'reviews/regression_information_output_independent_audit.json',audit)
    put(root/'audit/regression_information_delivery_validation.json',{'status':'passed','file_sha256':{}})
    if change=='recommendation_bytes': blobs[str(first_rec)]+=b' '
    elif change=='source_snapshot': blobs[str(previous/'source_snapshot'/previous_source)]+=b' '
    elif change=='copied_input': blobs[str(previous/'source_inputs/geometry.json')]+=b' '
    elif change=='audited_results': blobs[str(previous/'results.json')]+=b' '
    original_open=Path.open; opened=[]
    def guarded_open(path,*args,**kwargs):
        if str(path)==str(previous/'analysis_events.jsonl'):
            opened.append(str(path));return StringIO(blobs[str(path)].decode())
        if str(path)==str(original/'events.jsonl'): pytest.fail('Never parse or open raw values as text')
        return original_open(path,*args,**kwargs)
    monkeypatch.setattr(runner,'ROOT',root);monkeypatch.setattr(runner,'PREVIOUS',previous);monkeypatch.setattr(runner,'ORIGINAL',original)
    monkeypatch.setattr(runner,'sha',digest);monkeypatch.setattr(runner,'load',read);monkeypatch.setattr(Path,'open',guarded_open)
    return opened,original


def test_predecessor_binds_all_576_statistics_without_parsing_raw_values(tmp_path,monkeypatch):
    opened,original=predecessor_fixture(tmp_path,monkeypatch)
    hashes,inputs,rows=runner.predecessor()
    assert len(inputs)==len(rows)==576
    assert len({(r['world_index'],r['seed'],r['budget']) for r in inputs})==576
    assert all(r['regression_rank']==6 and r['degrees']==r['budget']-6 for r in inputs)
    assert all(len(r['coefficient_estimate_intervals'])==6 for r in inputs)
    assert str((original/'events.jsonl').relative_to(tmp_path)).replace('\\','/') in hashes
    assert len(opened)==1


@pytest.mark.parametrize('change',['audit_status','stat_identity','missing_row','duplicate_event',
                                   'recommendation_bytes','source_snapshot','copied_input','audited_results'])
def test_predecessor_rejects_broken_statistics_binding(tmp_path,monkeypatch,change):
    predecessor_fixture(tmp_path,monkeypatch,change=change)
    with pytest.raises(ValueError): runner.predecessor()


def ready(path,*,sources=None,prior=None,inputs=None):
    runner.save(path/'ready.json',{'new_source_hashes':sources or {},'predecessor_hashes':prior or {},
                                  'input_hashes':inputs or {},'preparation_seconds':0.0})


def test_prepare_refuses_overwrite_before_any_predecessor_access(tmp_path,monkeypatch):
    monkeypatch.setattr(runner,'predecessor',lambda:pytest.fail('No predecessor reads on rejected overwrite'))
    with pytest.raises(FileExistsError): runner.prepare(tmp_path)


@pytest.mark.parametrize('which',['current_source','snapshot','predecessor','prepared_input'])
def test_execute_rejects_source_snapshot_or_input_changes_before_start(tmp_path,monkeypatch,which):
    current=tmp_path/'root';output=current/'output';output.mkdir(parents=True)
    (output/'source_snapshot').mkdir()
    for path in (current/'source.py',output/'source_snapshot/source.py',current/'old.json',output/'calibration.json'):
        path.write_text('original',encoding='utf-8')
    ready(output,sources={'source.py':runner.sha(current/'source.py')},prior={'old.json':runner.sha(current/'old.json')},
          inputs={'calibration.json':runner.sha(output/'calibration.json')})
    positions={'current_source':current/'source.py','snapshot':output/'source_snapshot/source.py',
               'predecessor':current/'old.json','prepared_input':output/'calibration.json'}
    positions[which].write_text('changed',encoding='utf-8');monkeypatch.setattr(runner,'ROOT',current)
    with pytest.raises(ValueError,match='changed'): runner.execute(output,workers=1)
    assert not (output/'started.json').exists()


def test_started_output_cannot_resume(tmp_path,monkeypatch):
    ready(tmp_path);runner.save(tmp_path/'started.json',{'old_attempt':True})
    monkeypatch.setattr(runner,'public_model',lambda x:pytest.fail('No initialization after duplicate start'))
    with pytest.raises(FileExistsError): runner.execute(tmp_path,workers=1)


def test_worker_receives_only_numerical_record_and_bound_public_inputs(monkeypatch):
    record={'budget':240,'world_index':999,'seed':999,'source_sha256':'private-origin',
            'old_recommended_keys':[1],'truth':'must not enter worker',**stat_input()}
    numeric=runner.numerical_record(record)
    assert set(numeric)=={'budget','coefficient_estimate_intervals','sse_interval',
                          'sse_natural_interval','sse_nonnegative_intersection_applied'}
    p=object();design=object();calibration={'240':object()};seen=[]
    def fake_core(model,statistics,prepared,critical,**kwargs):
        assert model is p and prepared is design and critical is calibration['240']
        assert F(statistics['coefficient_intervals'][0].lo)==F(-1,2)
        assert F(statistics['coefficient_intervals'][0].hi)==F(-2,5)
        assert kwargs=={'optimization_tolerance':runner.TOLERANCE,
                        'max_evaluations_per_design':runner.MAX_EVALUATIONS,'quantum':runner.QUANTUM}
        seen.append(True);return {'budget':240,'artificial_unit_result':True}
    monkeypatch.setattr(runner,'recommend_from_snapshot',fake_core)
    monkeypatch.setattr(runner,'load',lambda p:pytest.fail('Worker must not read files'))
    runner.initialize_worker(p,{240:design},calibration)
    value,elapsed=runner.compute_record(numeric)
    assert seen==[True] and value['budget']==240 and elapsed>=0


@pytest.mark.parametrize('workers',[True,0,4])
def test_invalid_worker_count_rejected_before_start(tmp_path,workers):
    ready(tmp_path)
    with pytest.raises(ValueError,match='worker count'): runner.execute(tmp_path,workers=workers)
    assert not (tmp_path/'started.json').exists()


def test_prepared_worker_count_is_binding(tmp_path):
    ready(tmp_path);runner.save(tmp_path/'protocol.json',{'compute_workers':3})
    with pytest.raises(ValueError,match='prepared protocol'): runner.execute(tmp_path,workers=1)
    assert not (tmp_path/'started.json').exists()


@pytest.mark.parametrize('workers',[1,3])
def test_execution_saves_all_three_before_truth_and_keeps_failure_without_retry(tmp_path,monkeypatch,workers):
    """One artificial path succeeds; the next stops. No numerical fit is run."""
    # The production deployment may be serial; retain this abstract scheduler
    # test without requiring or attempting an operating-system process launch.
    if workers==3: monkeypatch.setattr(runner,'WORKERS',3)
    ready(tmp_path);runner.save(tmp_path/'protocol.json',{'compute_workers':workers})
    runner.save(tmp_path/'public_model.json',{'artificial':True})
    runner.save(tmp_path/'prepared_designs.json',{str(n):{'budget':n} for n in runner.BUDGETS})
    runner.save(tmp_path/'calibration.json',{str(n):{'budget':n} for n in runner.BUDGETS})
    inputs=[{'world_index':w,'seed':s,'run_id':f'world{w}_seed{s:02d}','budget':n,
             'public_identity':'fixture-public','source_sha256':f'fixture-{w}-{s}-{n}',
             **stat_input()} for w in range(3) for s in range(64) for n in runner.BUDGETS]
    runner.save(tmp_path/'statistical_inputs.json',inputs)
    runner.save(tmp_path/'evaluation_inputs/geometry.json',{'worlds':[{'fixture_truth':w} for w in range(3)]})
    model=SimpleNamespace(public_identity='fixture-public');calls=[];events=[];truth_reads=[]
    monkeypatch.setattr(runner,'public_model',lambda r:model)
    monkeypatch.setattr(runner,'load_prepared_design',lambda p,r:('fixture-design',r['budget']))
    original_load=runner.load;original_save=runner.save
    def guarded_load(path):
        path=Path(path)
        if path.name=='geometry.json':
            saved=list((tmp_path/'recommendations').glob('*.json'))
            assert len(saved)==3
            assert [e[1] for e in events if e[0]=='saved']==list(runner.BUDGETS)
            truth_reads.append(True)
        if path.name=='baseline_results.json': pytest.fail('Failure must not proceed to aggregation')
        return original_load(path)
    def tracked_save(path,value):
        if Path(path).parent.name=='recommendations': events.append(('saved',value['budget']))
        return original_save(path,value)
    def fake_core(p,statistics,design,calibration,**kwargs):
        assert p is model and design[1]==calibration['budget']
        assert F(statistics['coefficient_intervals'][0].lo)==F(-1,2)
        calls.append(calibration['budget'])
        if len(calls)>3: raise ArithmeticError('Deliberate artificial second-path failure')
        return {'budget':calibration['budget'],'fixture_only':True}
    def fake_evaluate(p,rec,target):
        assert target=={'fixture_truth':0} and len(list((tmp_path/'recommendations').glob('*.json')))==3
        events.append(('evaluated',rec['budget']))
        return {'fixture_evaluation_only':True}
    monkeypatch.setattr(runner,'load',guarded_load);monkeypatch.setattr(runner,'save',tracked_save)
    monkeypatch.setattr(runner,'recommend_from_snapshot',fake_core);monkeypatch.setattr(runner,'evaluate',fake_evaluate)
    if workers>1:
        class Future:
            def __init__(self,fn,record):
                self.result_value=None;self.error=None
                try: self.result_value=fn(record)
                except BaseException as error: self.error=error
            def result(self):
                if self.error: raise self.error
                return self.result_value
        class Executor:
            def __init__(self,*,max_workers,initializer,initargs):
                assert max_workers==3;initializer(*initargs)
            def __enter__(self): return self
            def __exit__(self,*args): return False
            def submit(self,fn,record):
                assert set(record)=={'budget','coefficient_estimate_intervals','sse_interval',
                                      'sse_natural_interval','sse_nonnegative_intersection_applied'}
                events.append(('submitted',record['budget']))
                return Future(fn,record)
        monkeypatch.setattr(runner,'ProcessPoolExecutor',Executor)
    with pytest.raises(ArithmeticError,match='artificial second-path'): runner.execute(tmp_path,workers=workers)
    failure=original_load(tmp_path/'failure.json')
    assert failure['context']['seed']==1 and failure['no_resampling_or_automatic_replay']
    assert failure['counts']['statistical_inputs_submitted']==6
    assert failure['counts']['statistical_inputs_used']==3
    assert failure['counts']['new_recommendations']==3 and failure['counts']['paths_completed']==1
    assert failure['counts']['raw_response_values_read']==failure['counts']['new_simulator_calls']==0
    assert failure['counts']['new_independent_confirmation_samples']==0
    assert calls[:3]==list(runner.BUDGETS) and len(calls)==(4 if workers==1 else 6)
    assert truth_reads==[True]
    assert [e for e in events if e[0] in ('saved','evaluated')]==[
        *(('saved',n) for n in runner.BUDGETS),*(('evaluated',n) for n in runner.BUDGETS)]
    if workers>1: assert events[:3]==[('submitted',n) for n in runner.BUDGETS]
    assert len(original_load(tmp_path/'evaluations/world0_seed00.json'))==3
    assert not (tmp_path/'results.json').exists() and not (tmp_path/'summary.json').exists()
    old_calls=list(calls)
    with pytest.raises(FileExistsError): runner.execute(tmp_path,workers=workers)
    assert calls==old_calls
