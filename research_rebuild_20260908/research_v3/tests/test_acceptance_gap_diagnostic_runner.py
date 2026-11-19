"""Input-boundary tests use synthetic metadata, never formal response streams."""
from copy import deepcopy
from fractions import Fraction as F
import itertools
from pathlib import Path
import time

import pytest

from research_v3.run_acceptance_gap_diagnostic import (
    read_bound_json, digest, check_panel, check_view, validate_public_mapping,
    METHODS, BUDGETS, SLOPES, THETAS)


@pytest.fixture
def tmp_path():
    # Keep synthetic inputs in this workspace; the OS pytest cache is inaccessible.
    path = Path(__file__).resolve().parents[2]/'audit/acceptance_gap_test_fixtures'/str(time.time_ns())
    path.mkdir(parents=True,exist_ok=False)
    return path


def test_bound_reader_rejects_changed_bytes(tmp_path):
    data = b'{"value":1}'
    (tmp_path/'input.json').write_bytes(data)
    ledger = {}
    assert read_bound_json(tmp_path,'input.json',digest(data),ledger) == {'value':1}
    (tmp_path/'input.json').write_bytes(b'{"value":2}')
    with pytest.raises(ValueError,match='identity changed'):
        read_bound_json(tmp_path,'input.json',digest(data),ledger)


@pytest.mark.parametrize('name',['raw/view.json','RAW/view.json','responses.jsonl','../escape.json'])
def test_bound_reader_rejects_raw_or_escaped_paths_before_open(tmp_path,name):
    with pytest.raises(ValueError,match='non-raw JSON'):
        read_bound_json(tmp_path,name,'unused',{})


def panel():
    return [dict(zip(('world_index','replication','method','budget'),key))
            for key in itertools.product(range(3),range(64),METHODS,BUDGETS)]


def test_panel_accepts_complete_identities():
    check_panel(panel())


@pytest.mark.parametrize('change',['missing','duplicate','foreign_method','foreign_budget'])
def test_panel_rejects_incomplete_or_changed_comparison(change):
    rows = panel()
    if change == 'missing': rows.pop()
    elif change == 'duplicate': rows[-1] = dict(rows[0])
    elif change == 'foreign_method': rows[0]['method'] = 'different_rule'
    else: rows[0]['budget'] = 120
    with pytest.raises(ValueError,match='1152 distinct'):
        check_panel(rows)


def view():
    row = dict(world_index=0,replication=1,method=METHODS[0],budget=60,
               statistics_path='statistics/view.json',statistics_sha256='stats_hash')
    rec = row | dict(coefficient_estimate_intervals=[['0','0']]*6,sse_interval=['54','54'],
        public_identity='public',prepared_identity='design',raw_path='raw/rep01.jsonl',
        raw_sha256='opaque_old_raw_digest',regression_rank=6,degrees=54,
        critical_upper_exact='15',risk_quantum_exact='1/1000000000000',
        optimization_tolerance_exact='1/100000000')
    stats = deepcopy(rec)
    prepared = dict(prepared_identity='design',sample_size=60)
    return row,rec,stats,prepared,{'public_identity':'public'},{'c_upper':'15'}


def test_view_accepts_exact_saved_statistics_without_raw_decoding():
    check_view(*view())


@pytest.mark.parametrize('field',['method','replication','budget','sse_interval',
                                 'coefficient_estimate_intervals','raw_sha256','prepared_identity'])
def test_view_rejects_statistic_or_sampling_identity_mismatch(field):
    args = view()
    args[2][field] = 'changed'
    with pytest.raises(ValueError,match='mismatch'):
        check_view(*args)


@pytest.mark.parametrize('field',['critical_upper_exact','risk_quantum_exact','optimization_tolerance_exact'])
def test_view_rejects_changed_inference_configuration(field):
    args = view()
    args[1][field] = '1'
    with pytest.raises(ValueError,match='numerical rule'):
        check_view(*args)


def mapping():
    controls = list(itertools.product(range(5),repeat=5))
    xs = [tuple(F(v,4) for v in row) for row in controls]
    public = dict(capacity=3,variance_bounds=['1/2','8/5'],intercept_bounds=['-7/10','-1/5'],
        features=[['1',*map(str,x)] for x in xs],offsets=['0']*3125,
        scales=['1/2']*3125,objectives=[['1/3','2/3']]*3125)
    old = {'public_problem':dict(controls=controls,capacity=3,scales=public['scales'],
        objectives=public['objectives'],means=[str(F(-1,2)+sum(a*b for a,b in zip(SLOPES,x))) for x in xs])}
    geometry = {'worlds':[dict(world_index=w,theta=str(t),variance='1',uncertain_keys=[])
                           for w,t in enumerate(THETAS)]}
    return public,old,geometry


def test_mapping_checks_entire_public_grid():
    validate_public_mapping(*mapping())


@pytest.mark.parametrize('change',['late_feature','late_mean','wrong_world','unknown_truth'])
def test_mapping_rejects_last_design_or_world_mismatch(change):
    public,old,geometry = mapping()
    if change == 'late_feature': public['features'][-1][-1] = '0'
    elif change == 'late_mean': old['public_problem']['means'][-1] = '0'
    elif change == 'wrong_world': geometry['worlds'][2]['theta'] = '0'
    else: geometry['worlds'][2]['uncertain_keys'] = [3000]
    with pytest.raises(ValueError):
        validate_public_mapping(public,old,geometry)
