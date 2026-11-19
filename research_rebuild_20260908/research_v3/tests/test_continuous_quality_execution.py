"""Small deterministic archives exercise persistence and source validation."""
import json
from pathlib import Path
import uuid

import pytest

from research_v3 import replay_continuous_quality_bounds as module


def _fixture(monkeypatch):
    root = Path(__file__).resolve().parents[2] / 'audit' / 'quality_execution_tests' / uuid.uuid4().hex
    root.mkdir(parents=True)
    original = (root/'original_12',root/'original_24')
    mixture,baseline = root/'mixture',root/'baseline'
    run_id = 'world0_uniform_without_replacement_seed0'
    monkeypatch.setattr(module,'_expected_identities',lambda:{(run_id,12),(run_id,24)})
    public = dict(means=['-4']*32,standard_deviations=['1']*32,objectives=[['1/2','1/2']]*32,
                  theta_bounds=['0','1/10'],variance_multiplier_bounds=['1','2'],threshold='0',alpha='1/10',capacity=3)
    box = {key:public[key] for key in ('theta_bounds','variance_multiplier_bounds')}
    hashes = {}
    for source,budget in zip(original,(12,24)):
        module._write(source/'protocol.json',{'learner_parameters':public,'nested_budgets':[12,24]})
        frozen = dict(run_id=run_id,budget=budget,terminal_state={'observed_count':budget,'outer_boxes':[box]},
                      recommendation={'keys':[0]},online_keys=list(range(budget)))
        path=source/'recommendations'/f'n{budget}.json'
        module._write(path,frozen)
        hashes[budget]=module._sha(path)
        with (source/'execution_events.jsonl').open('w',encoding='utf-8') as handle:
            module._event(handle,{'state':'recommendation_frozen','run_id':run_id,'budget':budget,
                                 'relative_path':str(path.relative_to(source)),'sha256':hashes[budget]})
        module._write(source/'run_results.json',[{'run_id':run_id,'budget':budget,'world_index':0,
             'policy':'uniform_without_replacement','seed':0,'theta':'1/20','variance_multiplier':'1',
             'true_feasible_keys':list(range(32)),'oracle_hypervolume_exact':'1/4'}])
    sources=[{'path':str(source.resolve()),'protocol_sha256':module._sha(source/'protocol.json'),
              'events_sha256':module._sha(source/'execution_events.jsonl')} for source in original]
    for method,source in (('mixture',mixture),('baseline',baseline)):
        module._write(source/'protocol.json',{'public_parameters' if method=='baseline' else 'learner_parameters':public,
                       'fixed_budgets' if method=='baseline' else 'nested_budgets':[12,24],'sources':sources})
        with (source/'execution_events.jsonl').open('w',encoding='utf-8') as handle:
            for budget in (12,24):
                state={'observed_count':budget}
                if method=='baseline':
                    state['outer_rectangle']={'theta_bounds':['0','1/100'],'variance_multiplier_bounds':['1','2']}
                else:
                    state['outer_boxes']=[box]
                path=source/'recommendations'/f'n{budget}.json'
                module._write(path,dict(run_id=run_id,budget=budget,terminal_state=state,recommendation={'keys':[0]},
                    online_keys=list(range(budget)),original_recommendation_sha256=hashes[budget]))
                module._event(handle,{'state':'recommendation_frozen','run_id':run_id,'budget':budget,
                    'relative_path':str(path.relative_to(source)),'sha256':module._sha(path)})
    return original,mixture,baseline,root/'output'


def test_all_quality_records_freeze_before_truth_and_exclusions_remain(monkeypatch):
    original,mixture,baseline,output=_fixture(monkeypatch)
    actual=module._read
    reads=[]
    def guarded(path):
        if path.name=='run_results.json':
            events=[json.loads(line) for line in (output/'execution_events.jsonl').read_text(encoding='utf-8').splitlines()]
            frozen=[e for e in events if e['state']=='quality_record_frozen']
            assert len(frozen)==6
            assert any(e['state']=='all_quality_records_frozen' for e in events)
            assert len(actual(output/'quality_records.json'))==6
            for event in frozen:
                assert module._sha(output/event['relative_path'])==event['sha256']
            reads.append(path)
        return actual(path)
    monkeypatch.setattr(module,'_read',guarded)
    summary=module.replay(original,mixture,baseline,output)
    assert len(reads)==2 and summary['quality_records']==6
    assert summary['new_online_trajectory_calls']==summary['new_independent_evaluation_calls']==summary['replayed_response_calls']==0
    rows=actual(output/'run_results.json')
    assert sum(r['cover_excludes_truth'] for r in rows if r['method']=='baseline')==2
    assert not any(r['cover_excludes_truth'] for r in rows if r['method']!='baseline')
    assert all(r['relative_targets_met']=={'1/2':True,'4/5':True,'9/10':True,'1':True} for r in rows)
    with pytest.raises(FileExistsError):
        module.replay(original,mixture,baseline,output)


@pytest.mark.parametrize('corruption',['source_hash','recommendation_hash'])
def test_corrupt_archives_are_rejected_before_output_or_truth(monkeypatch,corruption):
    original,mixture,baseline,output=_fixture(monkeypatch)
    if corruption=='source_hash':
        path=baseline/'protocol.json'; protocol=module._read(path)
        protocol['sources'][0]['events_sha256']='0'*64
        module._write(path,protocol)
    else:
        path=mixture/'recommendations/n12.json'
        path.write_text('{}',encoding='utf-8')
    actual=module._read
    def guarded(path):
        assert path.name!='run_results.json'
        return actual(path)
    monkeypatch.setattr(module,'_read',guarded)
    with pytest.raises(ValueError):
        module.replay(original,mixture,baseline,output)
    assert not output.exists()
