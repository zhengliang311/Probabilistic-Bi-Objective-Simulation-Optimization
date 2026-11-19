import json
from fractions import Fraction as F
from types import SimpleNamespace

import pytest

from research_v3 import run_reliable_quantile_inversion as r


def endpoint_fixture(tmp_path, *, lower=('94/100','949/1000'), upper=('951/1000','96/100')):
    prior = tmp_path/'prior'
    result = dict(status='completed', rank=1, design_count=9, sample_count=9,
                  control_variables=1, candidate_levels=9, residual_degrees_of_freedom=8,
                  critical_values_exact=['0','2','4','8','9'],
                  final_summary={'probability_bounds': [['0','1'],['0','1'],lower,upper,['0','1']]})
    r.save(prior/'rank1/result.json', result)
    r.save(prior/'rank1/geometry.json', {'rank':1})
    files = {name:r.sha(prior/name) for name in ('rank1/result.json','rank1/geometry.json')}
    r.save(prior/'complete.json', {'status':'completed','files':files})
    audit = tmp_path/'audit.json'
    r.save(audit, dict(status='passed_test_fixture', audit_mode='full',
                      source_complete_sha256=r.sha(prior/'complete.json'), output_sha256=files))
    return prior, audit


def test_authenticated_endpoints_and_exact_boundary(tmp_path):
    prior, audit = endpoint_fixture(tmp_path, upper=('19/20','96/100'))
    bracket, geometry, meta = r.initial_evidence(1, prior, audit)
    assert bracket['lower_exact'] == '4' and bracket['upper_exact'] == '8'
    assert F(bracket['upper_cdf_interval'][0]) == F(19,20)
    assert geometry == {'rank':1} and meta['old_endpoint_integrals_repeated'] == 0


def test_tampered_endpoint_rejected_before_parsing(tmp_path):
    prior, audit = endpoint_fixture(tmp_path)
    with (prior/'rank1/result.json').open('a') as stream:
        stream.write(' ')
    with pytest.raises(ValueError, match='identity mismatch'):
        r.initial_evidence(1, prior, audit)


def test_equal_lower_upper_cdf_cannot_prove_strict_lower_endpoint(tmp_path):
    prior, audit = endpoint_fixture(tmp_path, lower=('94/100','19/20'))
    with pytest.raises(ValueError, match='initial bracket'):
        r.initial_evidence(1, prior, audit)


def test_failed_controller_retained_before_remaining_geometry_stops(tmp_path, monkeypatch):
    geometry = SimpleNamespace(as_dict=lambda:{'rank':1})
    failure_record = dict(status='failed_preserved', compute_seconds=0.1,
                          stop_reason='numerical_failure', query_records=[],
                          final_bracket={'lower_exact':'4','upper_exact':'8'},
                          failure={'message':'injected root error'})
    monkeypatch.setattr(r, 'initial_evidence', lambda rank: ({}, {'rank':1}, {}))
    monkeypatch.setattr(r, 'clear_numerical_caches', lambda:None)
    monkeypatch.setattr(r, 'build_public_geometry', lambda rank:geometry)
    monkeypatch.setattr(r, 'invert_quantile', lambda *args, **kwargs:SimpleNamespace(record=failure_record, query_objects=()))
    output = tmp_path/'rank1'
    with pytest.raises(ArithmeticError, match='remaining formal geometries'):
        r.execute_geometry(1, output)
    assert r.read(output/'result.json')['final_bracket']['upper_exact'] == '8'
    assert r.read(output/'complete.json')['status'] == 'failed_preserved'
    assert r.read(output/'failure.json')['valid_record_already_saved']


def test_save_refuses_to_replace_existing_evidence(tmp_path):
    output = tmp_path/'record.json'
    r.save(output, {'a':'original'})
    with pytest.raises(FileExistsError):
        r.save(output, {'a':'replacement'})
    assert json.loads(output.read_text()) == {'a':'original'}
