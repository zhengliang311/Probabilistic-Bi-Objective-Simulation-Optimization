from fractions import Fraction as F
from types import SimpleNamespace

import mpmath as mp
import pytest

from research_v3 import run_model_structure_calibration as calibration


def test_fixed_rank_and_family_error():
    p=calibration.tolerance_parameters()
    eps=F(p['hoeffding_error_upper_exact'])
    q=F(p['conditional_content_exact']); r=p['order_statistic']; m=p['samples']
    assert F(r-1,m)-eps<q<=F(r,m)-eps
    assert q*(1-F(p['calibration_error_exact']))==F(19,20)
    assert 3*F(p['calibration_error_exact'])==F(1,1000)
    with mp.workdps(100):
        assert mp.mpf(eps.numerator)/eps.denominator>=mp.sqrt(mp.log(3000)/(2*m))


def test_new_streams_do_not_reuse_original_calibration_or_response_namespace():
    roots={tuple(calibration.seed_entropy(s)) for s in ('s1','s2')}
    assert len(roots)==2
    assert roots.isdisjoint({(20260921,3125,131072,2),(20260921,2300921),(20260921,2400921)})
    with pytest.raises(ValueError): calibration.seed_entropy('s0')


def fixture_records():
    public=SimpleNamespace(public_identity='s1-public')
    design={'prepared_identity':'s1-design','sample_size':3125,'regression_rank':6,
            'design_geometry_exact':[['1/2',0,0,0],['3/4',0,0,0]]}
    record={'status':'completed','scale_id':'s1','public_identity':'s1-public',
            'prepared_identity':'s1-design','conditional_content_exact':'2850/2999',
            'calibration_error_exact':'1/3000','marginal_coverage_lower_exact':'19/20',
            'critical_upper_exact':'7/2'}
    return public,design,record


def test_calibration_is_attached_to_new_geometry(monkeypatch):
    public,design,record=fixture_records()
    monkeypatch.setattr(calibration,'read',lambda path:{'status':'completed','calibrations':{'s1':record}})
    loaded=calibration.load_calibration(public,design,'s1')
    assert loaded['critical']==F(7,2) and loaded['h_exact']==['1/2','3/4']
    record['prepared_identity']='old-design'
    with pytest.raises(ValueError,match='geometry'):
        calibration.load_calibration(public,design,'s1')


def test_reuse_requires_old_rank_coverage_and_same_geometry():
    public=SimpleNamespace(public_identity='reference')
    design={'prepared_identity':'same-design'}
    source={'status':'completed','samples':131072,'order_statistic':125316,
            'public_identity':'reference','prepared_identity':'same-design','critical_upper_exact':'7/2'}
    proof={'status':'passed_reuse_for_s0_same_fixed_design','critical_upper_exact':'7/2',
           'conditional_content_exact':'2850/2999','hoeffding_failure_probability_interval':['0.00016','0.00017']}
    result=calibration.reuse_reference(public,design,source,proof)
    assert result['new_public_pivot_samples']==0 and result['reused_public_pivot_samples']==131072
    source['prepared_identity']='new-design'
    with pytest.raises(ValueError): calibration.reuse_reference(public,design,source,proof)
