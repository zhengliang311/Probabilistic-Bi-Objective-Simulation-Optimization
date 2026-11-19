import pytest
from research_v3 import run_radial_quantile_calibration as r
from research_v3.radial_quantile_numeric import BudgetExceeded


class FakeEngine:
    def __init__(self,**kwargs):pass
    def counts(self):return {'point_attempts':0}
    def state(self):return {'point_records':[],'fake_test':True}
    def check_budget(self,operation):pass


@pytest.mark.parametrize('has_upper',[False,True])
def test_preparation_resource_exit_distinguishes_existing_upper(tmp_path,monkeypatch,has_upper):
    monkeypatch.setattr(r,'RadialCDFEngine',FakeEngine)
    monkeypatch.setattr(r,'build_full_domain_geometry',lambda *args:{'rank':6})
    def prepare(geometry,engine,record):
        record.update(status='preparing',valid_upper_bound_preserved=has_upper)
        if has_upper:record['c0_exact']='8'
        raise BudgetExceeded('point_budget_exhausted',{'phase':'injected_preparation'})
    monkeypatch.setattr(r,'prepare_calibration',prepare)
    result=r.execute({}, {}, tmp_path/'test')
    assert result['status']=='completed' and result['preparation_status']=='incomplete'
    assert result['valid_upper_bound_preserved']==has_upper
    assert result['final_upper_exact']==('8' if has_upper else None)
    assert result['final_bracket'] is None and not result['radial_critical_precision_met']
    assert r.read(tmp_path/'test/preparation.json')['partial_record']['phase']=='injected_preparation'


def test_save_will_not_overwrite_completed_artifact(tmp_path):
    target=tmp_path/'record.json'
    r.save(target,{'original':True})
    with pytest.raises(FileExistsError):r.save(target,{'replacement':True})
    assert r.read(target)=={'original':True}
