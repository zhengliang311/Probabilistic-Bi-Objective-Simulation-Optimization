"""One full-domain radial calibration with explicit simulation and numerical costs."""
from datetime import datetime,timezone
from decimal import Decimal
from fractions import Fraction as F
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import sys
import time
import traceback

from .certified_numeric import pi_interval,_normal_density_factor
from .radial_quantile_numeric import RadialCDFEngine,BudgetExceeded
from .radial_quantile_geometry import build_full_domain_geometry
from .radial_quantile_control import prepare_calibration,invert_radial,PreparationIncomplete

ROOT=Path(__file__).resolve().parents[1]
OUTPUT=ROOT/'outputs/radial_quantile_calibration'
PUBLIC_NAMES=('outputs/full_domain_budget_performance/public_model.json',
              'outputs/full_domain_budget_performance/prepared_designs.json')
ZERO=dict(new_scalar_responses=0,old_response_values_parsed=0,new_statistical_fits=0,
          new_recommendations=0,new_performance_evaluations=0,random_generator_calls=0,
          simulation_evaluation_budget_used=0)
SOURCES=(
    'research_v3/run_radial_quantile_calibration.py','research_v3/radial_quantile_numeric.py',
    'research_v3/radial_quantile_geometry.py','research_v3/radial_quantile_control.py',
    'research_v3/certified_numeric.py','research_v3/regression_information.py',
    'reviews/radial_quantile_protocol.md','reviews/radial_quantile_theory_contract.md',
    'reviews/radial_quantile_audit_design_review.md',
    'reviews/reliable_quantile_inversion_next_candidate.md',
)
EVIDENCE=(
    'audit/radial_quantile_preservation_precheck.json',
    'reviews/radial_quantile_theory_contract_check.json',
    'reviews/radial_quantile_pre_execution_review.json',
    'audit/radial_quantile_pytest_result.json',
)


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))


def serial(value):
    if isinstance(value,(F,Decimal)):return str(value)
    if isinstance(value,dict):return {str(k):serial(v) for k,v in value.items()}
    if isinstance(value,(tuple,list)):return [serial(v) for v in value]
    return value


def save(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():raise FileExistsError(path)
    temp=path.with_suffix(path.suffix+'.tmp')
    with temp.open('x',encoding='utf-8') as stream:
        json.dump(serial(data),stream,ensure_ascii=False,indent=2,allow_nan=False)
        stream.flush();os.fsync(stream.fileno())
    os.replace(temp,path)


def load_authenticated_public(precheck):
    records=[]
    for name in PUBLIC_NAMES:
        if sha(ROOT/name)!=precheck['file_sha256'][name]:
            raise ValueError('Public input differs from protected historical record: '+name)
        records.append(read(ROOT/name))
    return records[0],records[1]['full_domain']['3125']


def execute(public,prepared,output):
    """Mathematical preparation shares the same engine and clock as all queries."""
    start=time.perf_counter()
    started_utc=datetime.now(timezone.utc).isoformat()
    engine=RadialCDFEngine(started=start,seconds=600,point_limit=8192)
    geometry=None;preparation={};inversion=None;objects=[]
    failure=None;reason=None
    try:
        pi_interval.cache_clear();_normal_density_factor.cache_clear()
        engine.check_budget('public_geometry')
        geometry=build_full_domain_geometry(public,prepared)
        geometry_seconds=time.perf_counter()-start
        print(json.dumps(dict(event='public_geometry_verified',rank=6,design_count=3125,
                              elapsed_seconds=geometry_seconds)),flush=True)
        engine.check_budget('calibration_preparation')
        initial=prepare_calibration(geometry,engine,preparation)
        preparation_seconds=time.perf_counter()-start
        print(json.dumps(dict(event='analytic_upper_and_initial_bracket_verified',
            c0_exact=preparation['c0_exact'],elapsed_seconds=preparation_seconds,
            point_attempts=engine.counts()['point_attempts'])),flush=True)
        inversion,objects=invert_radial(geometry,engine,initial,started=start)
        reason=inversion['stop_reason']
        failure=inversion['failure']
    except (BudgetExceeded,PreparationIncomplete) as exc:
        reason=exc.reason
        preparation.update(status='incomplete',stop_reason=reason,terminal_status='incomplete',
                           partial_record=deepcopy_record(getattr(exc,'partial_record',None)))
    except Exception as exc:
        reason='numerical_failure'
        failure=dict(exception_type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),
                     partial_record=deepcopy_record(getattr(exc,'partial_record',None)))
    compute_seconds=time.perf_counter()-start
    final_counts=deepcopy_record(engine.counts())
    c0=preparation.get('c0_exact')
    final=inversion['final_bracket'] if inversion is not None else preparation.get('initial_bracket')
    upper=final['upper_exact'] if final is not None else c0
    has_upper=bool(preparation.get('valid_upper_bound_preserved'))
    result=dict(status='failed_preserved' if failure else 'completed',stop_reason=reason,
        started_at_utc=started_utc,rank=6,sample_count=3125,degrees=3119,design_count=3125,
        control_variables=5,candidate_levels_per_variable=[5]*5,
        geometry_preparation_seconds=locals().get('geometry_seconds'),
        preparation_through_initial_bracket_seconds=locals().get('preparation_seconds'),
        compute_seconds=compute_seconds,deadline_overrun_seconds=max(0.,compute_seconds-600),
        valid_upper_bound_preserved=has_upper,final_upper_exact=upper,
        final_bracket=final,c0_exact=c0,
        radial_critical_precision_met=False if inversion is None else inversion['radial_critical_precision_met'],
        critical_bracket_width_exact=None if inversion is None else inversion['critical_bracket_width_exact'],
        upper_strictly_smaller_than_c0=upper is not None and c0 is not None and F(upper)<F(c0),
        upper_reduction_exact=None if upper is None or c0 is None else str(F(c0)-F(upper)),
        relative_upper_reduction_exact=None if upper is None or c0 is None else str((F(c0)-F(upper))/F(c0)),
        preparation_status=preparation.get('status','not_started'),
        query_count=0 if inversion is None else inversion['query_count'],
        successful_bisections=0 if inversion is None else inversion['successful_bisections'],
        cumulative_leaf_count=0 if inversion is None else inversion['cumulative_leaf_count'],
        final_engine_counts=final_counts,failure=failure,
        resource_limits=dict(uncached_scalar_point_attempts=8192,cumulative_leaves=65536,seconds=600),
        scope='One conservative radial calibration of the fixed full-domain public model, not finite-direction optimal calibration or simulation performance.',
        **ZERO)
    # No complete engine/partition state materialization occurs during the budget.
    output_start=time.perf_counter()
    if geometry is not None:save(output/'geometry.json',geometry)
    save(output/'preparation.json',preparation)
    save(output/'engine.json',engine.state())
    if inversion is not None:
        for query,partition in zip(inversion['query_records'],objects):
            target=output/'queries'/f"query{query['query_id']:03d}"
            save(target/'record.json',query)
            if partition is not None:
                state=partition.state()
                if query['final_summary'] is not None:state.update(deepcopy_record(query['final_summary']))
                state['query_summary_scope']='Summary frozen at query termination; complete state materialized after all calibration computation.'
                save(target/'partition.json',state)
        save(output/'inversion.json',inversion)
    save(output/'result.json',result)
    save(output/'costs.json',dict(compute_seconds=compute_seconds,
        deferred_state_conversion_and_writes_seconds=time.perf_counter()-output_start,
        mathematical_preparation_included_in_compute=True,
        output_timing_excludes_this_cost_file_and_hash_validation=True,
        state_materializations_during_calibration=0))
    return result


def deepcopy_record(value):
    from copy import deepcopy
    return deepcopy(value)


def run(output=OUTPUT):
    output=Path(output).resolve()
    if not output.is_relative_to(ROOT/'outputs') or output.exists():
        raise ValueError('Use a fresh output directory under the research outputs')
    before=time.perf_counter()
    sources={name:sha(ROOT/name) for name in SOURCES}
    evidence={name:sha(ROOT/name) for name in EVIDENCE}
    for name in EVIDENCE:
        if not read(ROOT/name)['status'].startswith('passed'):raise ValueError('Pre-execution evidence not passed: '+name)
    prereview=read(ROOT/EVIDENCE[2])
    for name,digest in sources.items():
        if prereview['source_hashes'].get(name)!=digest:raise ValueError('Source not reviewed at current contents: '+name)
    tests=read(ROOT/EVIDENCE[3])
    for name,digest in tests['source_hashes'].items():
        if sha(ROOT/name)!=digest:raise ValueError('Tested source changed: '+name)
    public,prepared=load_authenticated_public(read(ROOT/EVIDENCE[0]))
    public_hashes={name:sha(ROOT/name) for name in PUBLIC_NAMES}
    load_seconds=time.perf_counter()-before
    output.mkdir(parents=True,exist_ok=False)
    try:
        for name in SOURCES:
            destination=output/'source_snapshot'/name
            destination.parent.mkdir(parents=True,exist_ok=True)
            with destination.open('xb') as stream:stream.write((ROOT/name).read_bytes())
        save(output/'protocol.json',dict(study_role='full_domain_rank_six_conservative_radial_calibration',
            formal_executions=1,source_hashes=sources,pre_execution_evidence_hashes=evidence,
            public_input_hashes=public_hashes,source_and_public_loading_seconds=load_seconds,
            numerical_precision_digits=80,uncached_scalar_point_attempt_limit=8192,
            cumulative_leaf_limit=65536,seconds_limit=600,radial_truncation_exact='8',
            radial_critical_width_target_exact='1/100',quantile_width_target_exact='1/10000000000',
            maximum_successful_bisections=16,python=sys.version,platform=platform.platform(),
            processor=platform.processor(),**ZERO))
        result=execute(public,prepared,output)
        for name,digest in {**sources,**evidence,**public_hashes}.items():
            if sha(ROOT/name)!=digest:raise ValueError('Bound source changed during calculation: '+name)
        save(output/'summary.json',dict(result,formal_executions=1))
        files={path.relative_to(output).as_posix():sha(path) for path in sorted(output.rglob('*')) if path.is_file()}
        save(output/'complete.json',dict(status=result['status'],formal_executions=1,files=files,**ZERO))
        print(json.dumps({key:result[key] for key in ('status','stop_reason','valid_upper_bound_preserved',
            'radial_critical_precision_met','critical_bracket_width_exact','c0_exact','final_upper_exact',
            'query_count','cumulative_leaf_count','compute_seconds','final_engine_counts')},ensure_ascii=False),flush=True)
        if result['status']!='completed':raise ArithmeticError('Numerical failure preserved without automatic replay')
        return result
    except Exception as exc:
        save(output/'failure.json',dict(status='failed_preserved',exception_type=type(exc).__name__,
            message=str(exc),traceback=traceback.format_exc(),no_automatic_replay=True,**ZERO))
        raise


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=OUTPUT)
    run(parser.parse_args().output)
