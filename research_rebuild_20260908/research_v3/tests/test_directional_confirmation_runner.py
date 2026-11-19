import gzip
import json
from pathlib import Path
import time
from types import SimpleNamespace

import pytest

from research_v3 import run_directional_confirmation as runner


@pytest.fixture
def project_tmp():
    # pytest's owner-only temp directories are unreadable in this Windows sandbox.
    path=Path(__file__).resolve().parents[2]/'audit'/'confirmation_unit'/str(time.time_ns())
    path.mkdir(parents=True)
    return path


def setup(monkeypatch,directory,fail_at=None):
    observed,seen = [],[]
    snapshot = {'shared':'one sufficient statistic'}
    class Sampler:
        normal_source_kind='numpy_generator_standard_normal'
        seed_entropy=(20260921,2300921,1,100)
        failed_key=None
        def __init__(self,*args): self.attempted=self.completed=0
        def draw(self,key):
            self.attempted+=1
            if key==fail_at:
                self.failed_key=key
                raise RuntimeError('injected scalar failure')
            self.completed+=1
            return {'key':key,'standard_normal_hex':float(0).hex(),'response_hex':float(1).hex()}
    class Statistics:
        def __init__(self,*args): pass
        def observe(self,key,value): observed.append((key,value))
        def snapshot(self,design): return snapshot
    def recommend(public,snap,*args,**kwargs):
        assert snap is snapshot and len(observed)==3125
        seen.append(snap)
        return {'nonconverged_design_count':0,'missing_finite_lower_count':0}
    def truth(path):
        assert all((directory/(m+'.json.gz')).exists() for m in runner.METHODS)
        return {'worlds':[None,'evaluation truth',None]}
    monkeypatch.setattr(runner,'ConfirmationSampler',Sampler)
    monkeypatch.setattr(runner,'RegressionStatistics',Statistics)
    monkeypatch.setattr(runner,'snapshot_record',lambda s:{'fixture':True})
    monkeypatch.setattr(runner,'recommend_directional',recommend)
    monkeypatch.setattr(runner,'recommend_lr',recommend)
    monkeypatch.setattr(runner,'read',truth)
    monkeypatch.setattr(runner,'evaluate',lambda p,r,t:{'unsafe':False,'empty':False})
    context={'public':SimpleNamespace(features=[],scales=[],public_identity='public'),
             'design':object(),'prepared_identity':'prepared','margins':(), 'lr_calibration':{}}
    return context,observed,seen


def test_two_recommendations_share_one_complete_observation_set_before_evaluation(monkeypatch,project_tmp):
    directory=project_tmp/'pair'
    ctx,observed,seen=setup(monkeypatch,directory)
    row,cost=runner.run_pair(directory,1,100,ctx)
    assert len(observed)==3125 and observed[0]==(0,1.) and observed[-1]==(3124,1.)
    assert len(seen)==2 and seen[0] is seen[1]
    assert cost['new_simulation_evaluations']==cost['simulator_calls_attempted']==3125
    assert cost['new_statistics_updates']==3125 and cost['new_recommendations']==2
    assert row['world_index']==1 and row['replication']==100
    with gzip.open(directory/'responses.jsonl.gz','rt') as handle:
        assert sum(1 for line in handle)==3125


def test_failed_draw_retains_consumed_attempt_and_cannot_replay_pair(monkeypatch,project_tmp):
    directory=project_tmp/'failed_pair'
    ctx,observed,seen=setup(monkeypatch,directory,fail_at=2)
    with pytest.raises(RuntimeError,match='scalar failure'):
        runner.run_pair(directory,1,100,ctx)
    failure=json.loads((directory/'failure.json').read_text())
    assert failure['simulator_calls_attempted']==3 and failure['new_simulation_evaluations']==2
    assert failure['new_statistics_updates']==2 and failure['saved_recommendations']==0
    assert failure['failed_key']==2 and not seen
    with pytest.raises(FileExistsError):
        runner.run_pair(directory,1,100,ctx)
