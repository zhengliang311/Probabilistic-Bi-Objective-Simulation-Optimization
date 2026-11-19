import json
from pathlib import Path
import uuid
import pytest
from research_v3.journal import AttemptJournal


@pytest.fixture
def journal_path():
    # pytest's restrictive Windows temp ACL is incompatible with this sandbox.
    path=Path(__file__).resolve().parents[1]/'audit'/'journal_tests'/str(uuid.uuid4())/'attempts.jsonl'
    path.parent.mkdir(parents=True)
    return path


def test_failure_and_unknown_completion_consume_key(journal_path):
    path=journal_path;j=AttemptJournal(path)
    with pytest.raises(RuntimeError):
        j.attempt(0,(1,2),{'mean':0},lambda _: (_ for _ in ()).throw(RuntimeError()))
    with pytest.raises(ValueError): j.attempt(0,(1,2),{},lambda _:1)
    with path.open('a') as f:
        f.write(json.dumps({'state':'reserved','index':1,'key':[2,3]})+'\n')
    recovered=AttemptJournal(path)
    assert len(recovered.failed)==2
    with pytest.raises(ValueError): recovered.attempt(1,(2,3),{},lambda _:1)


def test_pre_response_record_exists_when_simulation_starts(journal_path):
    path=journal_path;j=AttemptJournal(path)
    def simulate(_):
        r=json.loads(path.read_text().splitlines()[-1])
        assert r['state']=='reserved' and r['pre_response_prediction']['probability']==.5
        return 1.2
    assert j.attempt(0,(1,2),{'probability':.5},simulate)==1.2
    assert len(AttemptJournal(path).completed)==1


def test_integer_key_and_index_consistency(journal_path):
    j=AttemptJournal(journal_path,domain_keys=[(1,2)])
    with pytest.raises(ValueError): j.attempt(0,(1.2,2),{},lambda _:1)
    with pytest.raises(ValueError): j.attempt(0,(1,3),{},lambda _:1)
    assert not j.reserved
