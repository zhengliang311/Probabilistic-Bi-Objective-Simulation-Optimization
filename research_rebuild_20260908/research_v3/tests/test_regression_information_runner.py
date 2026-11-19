"""Artificial small runner fixtures only; no old response or simulator access."""
from copy import deepcopy
from fractions import Fraction as F
import json
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

from research_v3 import run_regression_information as runner


@pytest.fixture
def tmp_path():
    path = Path(__file__).resolve().parents[2]/'reviews/regression_runner_unit_fixtures'/uuid4().hex
    path.mkdir(parents=True, exist_ok=False)
    (path/'UNIT_FIXTURE_ONLY.txt').write_text('Artificial fixed constants; no old responses or new Gaussian sampling.\n', encoding='utf-8')
    return path


def old_public():
    return {'controls': [[0,0,0,0,0], [4,0,0,0,0], [0,4,0,0,0]],
            'scales': ['1/2']*3, 'means': ['-1/2','-11/25','-31/50'],
            'objectives': [['1/4','1/2'],['1/2','1/4'],['1/8','1/8']],
            'theta_bounds':['-1/5','3/10'], 'variance_bounds':['1/2','8/5'], 'capacity':3}


def test_public_models_share_priors_but_unknown_slopes_receive_no_offset():
    old = old_public()
    models = runner.public_models({'public_problem': old})
    known, unknown = (models[arm] for arm in runner.ARMS)
    assert known.rank == 1 and unknown.rank == 6
    assert known.intercept_bounds == unknown.intercept_bounds == (F(-7,10),F(-1,5))
    assert known.variance_bounds == unknown.variance_bounds == (F(1,2),F(8,5))
    assert known.offsets == tuple(F(x)+F(1,2) for x in old['means'])
    assert unknown.offsets == (F(0),)*3
    assert unknown.features[1] == (1,1,0,0,0,0)
    altered = deepcopy(old); altered['means'] = ['999']*3
    assert runner.public_models({'public_problem':altered})[runner.ARMS[1]].public_identity == unknown.public_identity


def fixture_truth():
    return {'feasible_keys':[0,1], 'possibly_feasible_keys':[0,1], 'uncertain_keys':[],
            'optimum_lower_exact':'1/2', 'optimum_upper_exact':'1/2', 'theta':'0', 'variance':'1'}


def fixture_rec(selected, *, empty_set=False):
    return {'recommended_keys':list(selected), 'accepted_keys':list(selected),
            'coefficient_estimate_intervals':[['-1/2','-1/2']],
            'variance_estimate_interval':['1','1'],
            'upper_risk_grid':[] if empty_set else [-1,-2,3], 'risk_quantum_exact':'1/100',
            'empty_parameter_intersection':empty_set, 'support_branch_counts':{'fixture':3},
            'ambiguous_numeric_designs_abstained':0}


@pytest.mark.parametrize('keys,unsafe,empty,hv', [([0,1],False,False,F(1,2)),([0],False,False,F(3,8)),
    ([0,2],True,False,F(3,8)),([2],True,False,F(0)),([],False,True,F(0))])
def test_evaluate_feasible_only_hv_and_entire_output_safety(keys,unsafe,empty,hv):
    old = old_public(); p = runner.public_models({'public_problem':old})[runner.ARMS[0]]
    result = runner.evaluate(p,fixture_rec(keys),fixture_truth(),old,{'known_slopes':{'optimum_lower_exact':'1/4'}})
    assert (result['unsafe'], result['empty']) == (unsafe,empty)
    assert F(result['feasible_hypervolume_exact']) == hv
    assert F(result['feasible_hypervolume_loss_exact']) == F(1,2)-hv
    for rho in runner.RHOS:
        assert result['safe_quality_success'][str(rho)] is (not unsafe and not empty and hv >= rho/2)


def test_empty_parameter_set_has_no_grid_and_no_success():
    old=old_public();p=runner.public_models({'public_problem':old})[runner.ARMS[0]]
    result=runner.evaluate(p,fixture_rec([],empty_set=True),fixture_truth(),old,{'known_slopes':{'optimum_lower_exact':'1/4'}})
    assert result['empty'] and result['risk_upper_excess_diagnostic'] is None
    assert not any(result['safe_quality_success'].values())


@pytest.mark.parametrize('change', ['short_grid','missing_grid','uncertain_truth','unequal_hv','zero_hv','unequal_feasible'])
def test_evaluate_rejects_incomplete_grid_or_unresolved_truth(change):
    old=old_public();p=runner.public_models({'public_problem':old})[runner.ARMS[0]]
    rec=fixture_rec([]);truth=fixture_truth()
    if change=='short_grid': rec['upper_risk_grid']=[1]
    elif change=='missing_grid': rec['upper_risk_grid']=[]
    elif change=='uncertain_truth': truth['uncertain_keys']=[2]
    elif change=='unequal_hv': truth['optimum_upper_exact']='3/4'
    elif change=='zero_hv': truth['optimum_lower_exact']=truth['optimum_upper_exact']='0'
    else: truth['possibly_feasible_keys']=[0,1,2]
    with pytest.raises(ValueError):
        runner.evaluate(p,rec,truth,old,{'known_slopes':{'optimum_lower_exact':'1/4'}})


def source_events():
    events=[];order=(0,2,1,3)
    for seed in range(2):
        context={'world_index':0,'seed':seed,'run_id':f'world0_seed{seed:02d}'}
        for start,end in ((0,2),(2,4)):
            keys=order[start:end]
            events.append({'event':'reserved',**context,'start_index':start,'keys':keys})
            events.append({'event':'completed',**context,'start_index':start,
                           'responses':[{'key':key,'response_hex':float(key+seed/8).hex()} for key in keys]})
            for method in runner.HISTORICAL_METHODS:
                events.append({'event':'recommendation_saved',**context,'budget':end,'method':method})
        events.append({'event':'run_evaluated',**context})
    return events,order


def write_events(path,events):
    path.write_text(''.join(json.dumps(row)+'\n' for row in events),encoding='utf-8')


def test_source_runs_preserves_original_binary64_and_each_prefix_once(tmp_path):
    events,order=source_events();path=tmp_path/'artificial.jsonl';write_events(path,events)
    result=list(runner.source_runs(path,order,budgets=(2,4),replications=2,worlds=1))
    assert len(result)==2
    for seed,row in enumerate(result):
        assert row['seed']==seed and row['responses']==tuple((k,float(k+seed/8)) for k in order)
        assert row['source_first_line']==1+seed*9 and row['source_last_line']==9+seed*9


@pytest.mark.parametrize('change',['identity','reservation','missing_reservation','noncanonical_float','nonfinite',
                                    'unknown_method','duplicate_method','truncated','unknown_event'])
def test_source_runs_rejects_malformed_artificial_logs(tmp_path,change):
    events,order=source_events()
    if change=='identity': events[0]['seed']=1
    elif change=='reservation': events[0]['keys']=[0,1]
    elif change=='missing_reservation': events.pop(0)
    elif change=='noncanonical_float': events[1]['responses'][0]['response_hex']='0x0p+0'
    elif change=='nonfinite': events[1]['responses'][0]['response_hex']='inf'
    elif change=='unknown_method': events[2]['method']='unrecognized'
    elif change=='duplicate_method': events[3]['method']=events[2]['method']
    elif change=='truncated': events.pop()
    else: events[0]['event']='new_event'
    path=tmp_path/'artificial.jsonl';write_events(path,events)
    with pytest.raises(ValueError):
        list(runner.source_runs(path,order,budgets=(2,4),replications=2,worlds=1))


def artificial_rows():
    rows=[]
    success_sets={(2,0):{0},(2,1):{0,1},(3,0):{0,1},(3,1):{0},(4,0):{0,1,2,3},(4,1):{0,1,2,3}}
    for n in (2,3,4):
        for a,arm in enumerate(runner.ARMS):
            for seed in range(4):
                success=seed in success_sets[(n,a)]
                rows.append({'world_index':0,'budget':n,'arm':arm,'seed':seed,'unsafe':False,'empty':not success,
                    'safe_quality_success':{str(r):success for r in runner.RHOS},
                    'relative_hypervolume':float(success),'feasible_hypervolume_loss':float(not success),
                    'accepted_count':int(success),'own_prior_relative_hypervolume':0.0,
                    'mean_surface_rmse_diagnostic':0.0,'mean_surface_max_abs_error_diagnostic':0.0,'inference_seconds':0.0,
                    'support_branch_counts':{'fixture':3},'risk_upper_excess_diagnostic':None,
                    'ambiguous_numeric_designs_abstained':0})
    return rows


def test_summarize_same_seed_pairing_all_rhos_and_budget_directions():
    result=runner.summarize(artificial_rows(),replications=4,worlds=1,budgets=(2,3,4))
    assert (len(result['cells']),len(result['paired_knowledge_comparisons']),len(result['paired_budget_comparisons']))==(6,12,16)
    for row in result['paired_knowledge_comparisons']:
        assert row['paired_difference_unknown_minus_known']=={2:.25,3:-.25,4:0}[row['budget']]
        assert row['unknown_only_success']+row['known_only_success']+row['same_outcome']==4
    for row in result['paired_budget_comparisons']:
        if row['arm']==runner.ARMS[1] and row['low_budget']==2:
            assert row['worsened']==1 and row['paired_difference']==-.25
    for cell in result['cells']:
        assert set(cell['success'])=={str(r) for r in runner.RHOS}
        assert cell['risk_grid_available_count']==0 and cell['mean_risk_upper_excess_on_available_grids'] is None
        assert cell['unsafe']['ordinary_unadjusted_one_sided_95_upper']==pytest.approx(1-.05**.25)
    assert runner.binomial_reference(0,4)==pytest.approx([0,1-.025**.25])
    assert runner.binomial_reference(4,4)==pytest.approx([.025**.25,1])


@pytest.mark.parametrize('change',['missing','duplicate','extra'])
def test_summary_rejects_incomplete_or_duplicate_panel(change):
    rows=artificial_rows()
    if change=='missing': rows.pop()
    elif change=='duplicate': rows.append(dict(rows[0]))
    else: rows.append({**rows[0],'world_index':99})
    with pytest.raises((ValueError,KeyError)):
        runner.summarize(rows,replications=4,worlds=1,budgets=(2,3,4))


def ready(path,*,new=None,old=None,inputs=None):
    runner.save(path/'ready.json',{'new_source_hashes':new or {},'old_source_hashes':old or {},
                                  'input_hashes':inputs or {},'preparation_seconds':0.0})


def test_save_and_prepare_refuse_overwrite(tmp_path,monkeypatch):
    path=tmp_path/'result.json';runner.save(path,{'unit':1});before=path.read_bytes()
    with pytest.raises(FileExistsError): runner.save(path,{'unit':2})
    assert path.read_bytes()==before
    monkeypatch.setattr(runner,'ROOT',tmp_path)
    monkeypatch.setattr(runner,'load',lambda *a:pytest.fail('Rejected overwrite must precede input reads'))
    with pytest.raises(FileExistsError): runner.prepare(tmp_path)


@pytest.mark.parametrize('changed',['current_source','snapshot','original_input','copied_input','prepared_input'])
def test_execute_rejects_any_source_or_input_mismatch_before_start(tmp_path,monkeypatch,changed):
    current=tmp_path/'current';historical=tmp_path/'historical';output=tmp_path/'output'
    for path in (current,historical,output/'source_snapshot',output/'source_inputs'):
        path.mkdir(parents=True,exist_ok=True)
    for path in (current/'module.py',output/'source_snapshot/module.py',historical/'geometry.json',
                 output/'source_inputs/geometry.json',output/'calibration.json'):
        path.write_text('original',encoding='utf-8')
    ready(output,new={'module.py':runner.sha(current/'module.py')},old={'geometry.json':runner.sha(historical/'geometry.json')},
          inputs={'calibration.json':runner.sha(output/'calibration.json')})
    locations={'current_source':current/'module.py','snapshot':output/'source_snapshot/module.py',
               'original_input':historical/'geometry.json','copied_input':output/'source_inputs/geometry.json',
               'prepared_input':output/'calibration.json'}
    locations[changed].write_text('changed',encoding='utf-8')
    monkeypatch.setattr(runner,'ROOT',current);monkeypatch.setattr(runner,'SOURCE',historical)
    with pytest.raises(ValueError,match='changed'): runner.execute(output)
    assert not (output/'started.json').exists()


def test_started_output_never_resumes(tmp_path,monkeypatch):
    ready(tmp_path);runner.save(tmp_path/'started.json',{'old_attempt':True})
    monkeypatch.setattr(runner,'public_models',lambda *a:pytest.fail('No reinitialization on repeat attempt'))
    with pytest.raises(FileExistsError): runner.execute(tmp_path)


def test_artificial_execute_shared_prefix_six_freezes_then_evaluation_and_failure(tmp_path,monkeypatch):
    # Four fixed constants; no actual regression, optimizer, simulator or old log.
    budgets=(2,3,4);models={arm:SimpleNamespace(arm=arm) for arm in runner.ARMS}
    observation_calls=[];recommended=[];evaluated=[]
    class Stats:
        def __init__(self,public): self.public=public;self.keys=[]
        def observe(self,key,response):
            self.keys.append(key);observation_calls.append((self.public.arm,key,response))
    def fake_recommend(public,stats,design,calibration,quantum):
        assert calibration=={'arm':public.arm,'n':len(stats.keys)}
        assert design==(public.arm,len(stats.keys))
        recommended.append((public.arm,tuple(stats.keys)))
        return {'recommended_keys':[],'budget':len(stats.keys),'unit_fixture_only':True}
    def fake_evaluate(public,rec,truth,old,prior):
        assert len(list((tmp_path/'recommendations').glob('*.json')))==6
        assert len(observation_calls)==8
        evaluated.append((public.arm,rec['budget']))
        return {'unit_fixture_only':True}
    def fake_sources(*args,**kwargs):
        yield {'world_index':0,'seed':0,'run_id':'world0_seed00','responses':tuple((k,float(k)) for k in range(4)),
               'source_first_line':1,'source_last_line':1}
    ready(tmp_path)
    runner.save(tmp_path/'source_inputs/protocol.json',{'order':list(range(4)),'public_problem':{}})
    runner.save(tmp_path/'source_inputs/geometry.json',{'worlds':[{}]})
    runner.save(tmp_path/'prior_reference.json',{})
    runner.save(tmp_path/'prepared_designs.json',{arm:{str(n):[arm,n] for n in budgets} for arm in runner.ARMS})
    runner.save(tmp_path/'calibration.json',{arm:{str(n):{'arm':arm,'n':n} for n in budgets} for arm in runner.ARMS})
    original_load=runner.load
    def guarded_load(path):
        if str(path).endswith('source_inputs\\geometry.json') or Path(path).as_posix().endswith('source_inputs/geometry.json'):
            assert len(list((tmp_path/'recommendations').glob('*.json')))==6
        return original_load(path)
    monkeypatch.setattr(runner,'BUDGETS',budgets);monkeypatch.setattr(runner,'public_models',lambda old:models)
    monkeypatch.setattr(runner,'RegressionStatistics',Stats);monkeypatch.setattr(runner,'recommend',fake_recommend)
    monkeypatch.setattr(runner,'load_prepared_design',lambda public,record:tuple(record))
    monkeypatch.setattr(runner,'source_runs',fake_sources);monkeypatch.setattr(runner,'evaluate',fake_evaluate)
    monkeypatch.setattr(runner,'load',guarded_load)
    with pytest.raises(ArithmeticError,match='Incomplete reuse'): runner.execute(tmp_path)
    assert recommended==[(arm,tuple(range(n))) for n in budgets for arm in runner.ARMS]
    assert evaluated==[(arm,n) for n in budgets for arm in runner.ARMS]
    assert len(observation_calls)==8
    failure=original_load(tmp_path/'failure.json')
    assert failure['context']=={'operation':'final_aggregation'}
    assert failure['counts']['formal_response_records_read']==4 and failure['counts']['runs_completed']==1
    assert failure['counts']['new_simulator_calls']==failure['counts']['new_independent_confirmation_samples']==0
    assert failure['no_resampling_or_automatic_replay']
    with pytest.raises(FileExistsError): runner.execute(tmp_path)
