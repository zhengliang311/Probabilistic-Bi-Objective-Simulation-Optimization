"""Diagnose fixed portfolios using authenticated saved sufficient statistics.

No raw response decoding, fit, new variance search, simulation or recommendation.
Only arithmetic at the already saved variance coordinates is reconstructed.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import itertools
import json
import os
from pathlib import Path
import time

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'outputs/sampling_design_performance'
VALIDATION = 'audit/sampling_design_performance_delivery_validation.json'
VALIDATION_SHA = 'a2d73a5646c34542b4a185df64ba162fcd2b3ac58919b27264d11d22830dc0d0'
METHODS = ('existing_fixed_order', 'greedy_information_order')
BUDGETS = (60, 240, 960)
WITNESSES = ((20,1630,2765), (395,1646,2920), (521,1796,3070))
THETAS = (F(-1,20), F(1,10), F(1,5))
SLOPES = (F(3,50), F(-3,25), F(-1,10), F(-2,25), F(-3,50))
CODE_SOURCES = (
    'research_v3/acceptance_gap_diagnostic.py',
    'research_v3/run_acceptance_gap_diagnostic.py',
    'research_v3/tests/test_acceptance_gap_diagnostic.py',
    'research_v3/tests/test_acceptance_gap_diagnostic_runner.py',
    'research_v3/certified_numeric.py',
    'research_v3/regression_information.py',
    'research_v3/regression_lr_information.py',
    'research_v3/budget_hypervolume.py',
    'reviews/acceptance_gap_theory_contract.md',
    'reviews/acceptance_gap_theory_contract_check.json',
    'reviews/high_quality_acceptance_gap_diagnostic_candidate.md',
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_bound_json(root, name, expected_hash, ledger):
    """Refuse escaped paths and any raw-response parsing, including aliases."""
    root = Path(root).resolve()
    path = (root/name).resolve()
    if (not path.is_relative_to(root) or any(part.casefold() == 'raw' for part in path.parts)
            or path.suffix.lower() != '.json'):
        raise ValueError('Only in-workspace non-raw JSON inputs are permitted: '+str(name))
    data = path.read_bytes()
    actual = digest(data)
    if actual != expected_hash:
        raise ValueError('Input identity changed: '+str(name))
    relative = path.relative_to(root).as_posix()
    if relative in ledger and ledger[relative]['sha256'] != actual:
        raise ValueError('Input changed within one diagnosis')
    ledger[relative] = {'sha256':actual, 'bytes':len(data)}
    return json.loads(data)


def save(path, value):
    path = Path(path)
    data = (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode('utf-8')
    with path.open('xb') as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    return digest(data)


def check_panel(rows):
    fields = ('world_index','replication','method','budget')
    actual = [tuple(r[k] for k in fields) for r in rows]
    expected = set(itertools.product(range(3),range(64),METHODS,BUDGETS))
    if len(rows) != 1152 or len(set(actual)) != 1152 or set(actual) != expected:
        raise ValueError('Require all 1152 distinct, pre-existing recommendation identities')


def validate_public_mapping(public, old, geometry):
    """Check every public design and all three true-mean parameterizations."""
    problem = old['public_problem']
    controls = list(itertools.product(range(5),repeat=5))
    if ([tuple(x) for x in problem['controls']] != controls
            or public['capacity'] != 3 or problem['capacity'] != 3
            or list(map(F,public['variance_bounds'])) != [F(1,2),F(8,5)]
            or list(map(F,public['intercept_bounds'])) != [F(-7,10),F(-1,5)]):
        raise ValueError('Unexpected five-dimensional problem or parameter bounds')
    for field in ('features','offsets','scales','objectives'):
        if len(public[field]) != 3125:
            raise ValueError('Incomplete public design domain')
    for key, control in enumerate(controls):
        x = tuple(F(v,4) for v in control)
        if (tuple(map(F,public['features'][key])) != (F(1),)+x
                or F(public['offsets'][key]) != 0
                or F(public['scales'][key]) != F(problem['scales'][key])
                or tuple(map(F,public['objectives'][key])) != tuple(map(F,problem['objectives'][key]))):
            raise ValueError('Public feature/scale/objective mapping differs')
        mean = F(-1,2)+sum(a*b for a,b in zip(SLOPES,x))
        if mean != F(problem['means'][key]):
            raise ValueError('Old and current mean parameterizations differ')
    if len(geometry['worlds']) != 3:
        raise ValueError('Require all three existing true parameter settings')
    for w, truth in enumerate(geometry['worlds']):
        if (truth['world_index'] != w or F(truth['theta']) != THETAS[w]
                or F(truth['variance']) != 1 or truth['uncertain_keys']):
            raise ValueError('Unexpected or unresolved existing true geometry')


def check_view(row, rec, stats, prepared, public, calibration):
    for field in ('world_index','replication','method','budget'):
        if row[field] != rec[field] or row[field] != stats[field]:
            raise ValueError('Recommendation and statistics identity mismatch')
    for field in ('coefficient_estimate_intervals','sse_interval','public_identity',
                  'prepared_identity','raw_path','raw_sha256'):
        if rec[field] != stats[field]:
            raise ValueError('Saved statistic view mismatch: '+field)
    if (rec['statistics_path'] != row['statistics_path']
            or rec['statistics_sha256'] != row['statistics_sha256']
            or rec['prepared_identity'] != prepared['prepared_identity']
            or rec['public_identity'] != public['public_identity']
            or rec['budget'] != prepared['sample_size']
            or rec['regression_rank'] != 6 or rec['degrees'] != rec['budget']-6
            or F(rec['critical_upper_exact']) != F(calibration['c_upper'])
            or F(rec['risk_quantum_exact']) != F(1,10**12)
            or F(rec['optimization_tolerance_exact']) != F(1,10**8)):
        raise ValueError('Unexpected saved model, design, calibration or numerical rule')


def execute(output):
    from .acceptance_gap_diagnostic import validate_witness, diagnose_recommendation, summarize_diagnostics

    output = Path(output).resolve()
    if not output.is_relative_to(ROOT) or output.exists():
        raise ValueError('Use a new output directory inside this research workspace')
    started = time.monotonic()
    ledger = {}
    validation = read_bound_json(ROOT,VALIDATION,VALIDATION_SHA,ledger)
    if validation['status'] != 'passed':
        raise ValueError('Previous delivery verification was not completed')
    known = validation['previous_artifacts_preserved'] | validation['file_sha256']

    def old(name):
        return read_bound_json(ROOT,name,known[name],ledger)

    ready = old(SOURCE+'/ready.json')
    completed = old(SOURCE+'/complete.json')
    prior_audit = old('reviews/sampling_design_performance_output_independent_audit.json')
    rows = old(SOURCE+'/results.json')
    if (completed['status'] != 'completed' or prior_audit['status'] != 'passed'
            or prior_audit['audit_unresolved_count'] != 0
            or completed['results_sha256'] != known[SOURCE+'/results.json']
            or prior_audit['results_sha256'] != completed['results_sha256']):
        raise ValueError('Require the completed, independently audited original panel')
    check_panel(rows)
    public = old(SOURCE+'/public_model.json')
    prepared = old(SOURCE+'/prepared_designs.json')
    geometry = old(SOURCE+'/evaluation_inputs/geometry.json')
    calibration = old(SOURCE+'/calibration.json')
    old_protocol = old('outputs/medium_budget_development/protocol.json')
    validate_public_mapping(public, old_protocol, geometry)
    witnesses = [validate_witness(public,geometry['worlds'][w],WITNESSES[w],
        true_beta_exact=[str(THETAS[w]-F(1,2)),*map(str,SLOPES)],true_variance_exact='1') for w in range(3)]
    for name, expected in ready['new_source_hashes'].items():
        if digest((ROOT/name).read_bytes()) != expected:
            raise ValueError('Original inference source changed: '+name)
    source_hashes = {}
    design_rows, portfolios = [], []
    output.mkdir(parents=True,exist_ok=False)
    try:
        for name in CODE_SOURCES:
            path = ROOT/name
            data = path.read_bytes()
            if name in known and digest(data) != known[name]:
                raise ValueError('Historical dependency changed: '+name)
            destination = output/'source_snapshot'/name
            destination.parent.mkdir(parents=True,exist_ok=True)
            with destination.open('xb') as handle:
                handle.write(data)
            source_hashes[name] = digest(data)
        save(output/'started.json',{'started_at_utc':datetime.now(timezone.utc).isoformat(),
            'role':'post_hoc_fixed_portfolio_acceptance_diagnosis','source_hashes':source_hashes,
            'expected_rows':3456,'expected_portfolios':1152,'expected_cells':18,
            'new_scalar_responses':0,'new_recommendations':0,'new_variance_searches':0,
            'scope':'All existing exact variance coordinates for the three fixed witness designs; no raw response decoding.'})
        for index, row in enumerate(rows):
            world_prefix = f'{SOURCE}/worlds/world{row["world_index"]}/'
            inputs = {}
            for kind in ('recommendation','statistics'):
                relative = row[kind+'_path']
                directory = 'recommendations' if kind == 'recommendation' else 'statistics'
                path = (ROOT/world_prefix/relative).resolve()
                allowed = (ROOT/world_prefix/directory).resolve()
                if not path.is_relative_to(allowed):
                    raise ValueError('A saved view escaped its world and data type')
                name = path.relative_to(ROOT).as_posix()
                if row[kind+'_sha256'] != known[name]:
                    raise ValueError('Result and delivery identities disagree')
                inputs[kind] = read_bound_json(ROOT,name,known[name],ledger)
            design = prepared[row['method']][str(row['budget'])]
            check_view(row,inputs['recommendation'],inputs['statistics'],design,public,calibration[str(row['budget'])])
            result = diagnose_recommendation(public,design,inputs['recommendation'],row,
                                             witnesses[row['world_index']],point_reconstruction=True)
            source_record = {'recommendation_source':world_prefix+row['recommendation_path'],
                'recommendation_sha256':row['recommendation_sha256'],
                'statistics_source':world_prefix+row['statistics_path'],
                'statistics_sha256':row['statistics_sha256'],
                'prepared_identity':design['prepared_identity']}
            design_rows.extend(r | source_record for r in result['design_rows'])
            portfolios.append(result['portfolio_record'] | source_record)
            if (index+1)%192 == 0:
                print(json.dumps({'diagnosed_recommendations':index+1,'design_rows':len(design_rows)}),flush=True)
        summary = summarize_diagnostics(portfolios,design_rows)
        if len(design_rows) != 3456 or len(portfolios) != 1152:
            raise ValueError('Incomplete diagnosis')
        outputs = {name:save(output/name,record) for name,record in (
            ('witnesses.json',witnesses),('rows.json',design_rows),
            ('portfolios.json',portfolios),('summary.json',summary))}
        for name, expected in source_hashes.items():
            if digest((ROOT/name).read_bytes()) != expected:
                raise ValueError('Diagnostic source changed during execution')
        provenance = {'status':'completed','source_directory':SOURCE,'input_files':ledger,
            'source_hashes':source_hashes,'diagnostic_recommendations_read':1152,
            'statistics_records_read':1152,'design_rows':3456,'cells':18,
            'new_scalar_responses':0,'raw_response_values_parsed':0,'new_fits':0,
            'new_recommendations':0,'new_variance_searches':0,'new_independent_confirmation_samples':0,
            'input_bytes_read':sum(r['bytes'] for r in ledger.values()),
            'fixed_point_evaluation_scope':'Reconstruction at saved exact coordinates, counted in summary; not additional simulation or a new domain optimization.',
            'original_panel_role':'post-hoc explanation only; original recommendations and evaluations unchanged',
            'elapsed_seconds':time.monotonic()-started}
        outputs['provenance.json'] = save(output/'provenance.json',provenance)
        save(output/'complete.json',{'status':'completed','completed_at_utc':datetime.now(timezone.utc).isoformat(),
            'output_sha256':outputs,'source_hashes':source_hashes,'new_scalar_responses':0,
            'new_recommendations':0,'elapsed_seconds':time.monotonic()-started})
        print(json.dumps({'status':'completed','design_rows':3456,'portfolios':1152,
                          'elapsed_seconds':time.monotonic()-started}))
    except BaseException as error:
        save(output/'failure.json',{'status':'failed','exception_type':type(error).__name__,
            'message':str(error),'completed_portfolios':len(portfolios),'completed_design_rows':len(design_rows),
            'new_scalar_responses':0,'new_recommendations':0,'elapsed_seconds':time.monotonic()-started})
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=Path('outputs/acceptance_gap_diagnostic'))
    execute(parser.parse_args().output)


if __name__ == '__main__':
    main()
