"""Calibrate the two new relative-scale geometries before response simulation."""
from fractions import Fraction as F
import gzip
import json
from math import ceil
from pathlib import Path
import time

import numpy as np
from threadpoolctl import threadpool_limits

from .certified_numeric import Interval as I
from .directional_pivot_numeric import prepare_geometry, pivot_bounds
from .regression_information import RegressionPublicProblem, load_prepared_design, Z_PLUS
from .run_directional_tolerance_calibration import select_order_bound

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT/'outputs/model_structure_panel'
OUTPUT = ROOT/'outputs/model_structure_calibration'
SAMPLES, BATCH = 131072, 128
ERROR, CONTENT = F(1,3000), F(2850,2999)


def read(path):
    path=Path(path)
    opener=gzip.open if path.suffix=='.gz' else open
    with opener(path,'rt',encoding='utf-8') as handle:
        return json.load(handle)


def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf-8') as handle:
        json.dump(value,handle,ensure_ascii=False,allow_nan=False,separators=(',',':'))


def tolerance_parameters():
    epsilon=F((I.point(1/ERROR).log()/(2*SAMPLES)).sqrt().hi)
    rank=ceil(SAMPLES*(CONTENT+epsilon))
    if not 1<=rank<=SAMPLES:
        raise ValueError('The fixed sample count cannot provide the requested tolerance content')
    return {'samples':SAMPLES,'order_statistic':rank,
            'calibration_error_exact':str(ERROR),'conditional_content_exact':str(CONTENT),
            'hoeffding_error_upper_exact':str(epsilon),
            'order_content_lower_exact':str(F(rank,SAMPLES)-epsilon),
            'marginal_coverage_lower_exact':str(CONTENT*(1-ERROR))}


def seed_entropy(scale_id):
    if scale_id not in ('s1','s2'):
        raise ValueError('Only s1 and s2 receive new calibration samples')
    return [20260921,2500921,int(scale_id[1])]


def context(scale_id):
    record=read(PANEL/'public'/(scale_id+'.json.gz'))
    public=RegressionPublicProblem(**{k:record[k] for k in (
        'features','scales','objectives','offsets','intercept_bounds','variance_bounds','capacity')})
    prepared_record=read(PANEL/'prepared'/(scale_id+'.json.gz'))
    design=load_prepared_design(public,prepared_record)
    if (design.rank!=6 or design.degrees!=3119 or design.sampling_keys!=tuple(range(3125))):
        raise ValueError('Require the prescribed full-domain rank-six observation design')
    return public,prepared_record,design


def reuse_reference(public,prepared_record,source,proof):
    if (source['status']!='completed' or source['samples']!=131072 or source['order_statistic']!=125316
            or proof['status']!='passed_reuse_for_s0_same_fixed_design'
            or source['public_identity']!=public.public_identity
            or source['prepared_identity']!=prepared_record['prepared_identity']
            or proof['critical_upper_exact']!=source['critical_upper_exact']
            or F(proof['conditional_content_exact'])!=CONTENT
            or F(proof['hoeffding_failure_probability_interval'][1])>ERROR):
        raise ValueError('The reference constant is not valid for this s0 fixed geometry')
    return {'status':'completed','scale_id':'s0','public_identity':public.public_identity,
            'prepared_identity':prepared_record['prepared_identity'],
            'critical_upper_exact':source['critical_upper_exact'],
            'samples':source['samples'],'order_statistic':source['order_statistic'],
            'conditional_content_exact':str(CONTENT),'calibration_error_exact':str(ERROR),
            'marginal_coverage_lower_exact':'19/20','reused':True,
            'source':'outputs/directional_tolerance_calibration/result.json',
            'reuse_proof':'outputs/model_structure_panel/reference_calibration_reuse.json',
            'new_public_pivot_samples':0,'reused_public_pivot_samples':131072,
            'new_simulation_evaluations':0}


def calibrate_scale(scale_id,parameters):
    directory=OUTPUT/scale_id
    directory.mkdir(exist_ok=False)
    started=time.perf_counter()
    completed=normal_count=chi_count=0
    try:
        public,record,design=context(scale_id)
        geometry=prepare_geometry(design.inverse_precision,public.features,design.leverages,public.scales,Z_PLUS)
        save(directory/'protocol.json',parameters|{
            'scale_id':scale_id,'seed_entropy':seed_entropy(scale_id),'batch_size':BATCH,
            'stream_allocation':'SeedSequence.spawn(2), then PCG64: Gaussian and chi-square',
            'rank':6,'degrees':3119,'candidate_count':3125,'numpy_version':np.__version__,
            'public_identity':public.public_identity,'prepared_identity':record['prepared_identity'],
            'selection':'Fixed one-based rank of reliable upper endpoints, without interpolation',
            'new_simulation_evaluations':0})
        save(directory/'geometry_summary.json',geometry.diagnostics)
        streams=np.random.SeedSequence(seed_entropy(scale_id)).spawn(2)
        normal,chi_square=(np.random.Generator(np.random.PCG64(s)) for s in streams)
        lower,upper=np.empty(SAMPLES),np.empty(SAMPLES)
        compute=time.perf_counter()
        with threadpool_limits(limits=1,user_api='blas'), (directory/'batches.jsonl').open('x',encoding='utf-8') as log:
            for first in range(0,SAMPLES,BATCH):
                size=min(BATCH,SAMPLES-first)
                z=normal.standard_normal((size,6)); normal_count+=6*size
                q=chi_square.chisquare(3119,size=size); chi_count+=size
                lo,hi=pivot_bounds(z,q,geometry)
                if not (np.isfinite(lo).all() and np.isfinite(hi).all() and np.all(lo<=hi)):
                    raise ArithmeticError('Invalid finite-direction sample enclosure')
                lower[first:first+size],upper[first:first+size]=lo,hi
                completed+=size
                log.write(json.dumps({'first':first,'size':size,'maximum_width':float(np.max(hi-lo))})+'\n')
                if completed%16384==0:
                    log.flush()
                    print(json.dumps({'scale_id':scale_id,'pivots_completed':completed,
                                      'seconds':time.perf_counter()-compute}),flush=True)
        selected=select_order_bound(lower,upper,parameters['order_statistic'])
        if F(selected['critical_upper_exact'])<=0:
            raise ArithmeticError('The selected constant does not support the positive-margin rule')
        np.savez_compressed(directory/'pivot_bounds.npz',lower=lower,upper=upper)
        result=parameters|selected|{
            'status':'completed','scale_id':scale_id,'reused':False,
            'public_identity':public.public_identity,'prepared_identity':record['prepared_identity'],
            'source':(directory/'result.json').relative_to(ROOT).as_posix(),
            'seed_entropy':seed_entropy(scale_id),'new_public_pivot_samples':completed,
            'reused_public_pivot_samples':0,'gaussian_coordinates_drawn':normal_count,
            'chi_square_variates_drawn':chi_count,'direction_projections_computed':completed*3125,
            'maximum_sample_enclosure_width':float(np.max(upper-lower)),
            'compute_seconds':time.perf_counter()-compute,'total_seconds':time.perf_counter()-started,
            'new_simulation_evaluations':0,'new_recommendations':0}
        save(directory/'result.json',result)
        return result
    except Exception as error:
        save(directory/'failure.json',{'exception':type(error).__name__,'message':str(error),
            'pivots_completed':completed,'gaussian_coordinates_drawn':normal_count,
            'chi_square_variates_drawn':chi_count,'new_simulation_evaluations':0})
        raise


def load_calibration(public,prepared_record,scale_id):
    summary=read(OUTPUT/'summary.json')
    if summary['status']!='completed':
        raise ValueError('All planned structure calibrations must be available')
    record=summary['calibrations'][scale_id]
    if (record['status']!='completed' or record['scale_id']!=scale_id
            or record['public_identity']!=public.public_identity
            or record['prepared_identity']!=prepared_record['prepared_identity']
            or F(record['conditional_content_exact'])!=CONTENT
            or F(record['calibration_error_exact'])!=ERROR
            or F(record['marginal_coverage_lower_exact'])!=F(19,20)
            or prepared_record['sample_size']!=3125 or prepared_record['regression_rank']!=6):
        raise ValueError('Calibration and observation geometry differ')
    critical=F(record['critical_upper_exact'])
    if critical<=0:
        raise ValueError('A positive calibrated constant is required')
    return {'critical':critical,'h_exact':[row[0] for row in prepared_record['design_geometry_exact']],
            'calibration_metadata':record}


def run():
    OUTPUT.mkdir(parents=True,exist_ok=False)
    started=time.perf_counter()
    parameters=tolerance_parameters()
    save(OUTPUT/'protocol.json',parameters|{
        'new_scales':['s1','s2'],'reused_scale':'s0',
        'planned_new_public_pivot_samples':2*SAMPLES,'reused_public_pivot_samples':SAMPLES,
        'total_calibration_error_exact':'1/1000','new_simulation_evaluations':0,
        'seed_entropies':{s:seed_entropy(s) for s in ('s1','s2')}})
    public,record,_=context('s0')
    calibrations={'s0':reuse_reference(public,record,
        read(ROOT/'outputs/directional_tolerance_calibration/result.json'),
        read(PANEL/'reference_calibration_reuse.json'))}
    save(OUTPUT/'reused_s0.json',calibrations['s0'])
    for scale_id in ('s1','s2'):
        calibrations[scale_id]=calibrate_scale(scale_id,parameters)
    summary={'status':'completed','calibrations':calibrations,'new_public_pivot_samples':2*SAMPLES,
             'reused_public_pivot_samples':SAMPLES,'new_simulation_evaluations':0,'new_recommendations':0,
             'total_seconds':time.perf_counter()-started,
             'coverage_scope':'All three content statements hold with calibration probability at least 0.999. '
                'Including calibration randomness gives at least 0.95 simultaneous-direction coverage for each future model separately; '
                'this is not joint future-data coverage across the nine models.',
             'limitations':'Ideal independent Gaussian and chi-square sampling assumed; numerical intervals cover machine inputs, not generator distribution error.'}
    save(OUTPUT/'summary.json',summary)
    print(json.dumps({'status':'completed','critical_values':{s:float(F(r['critical_upper_exact']))
        for s,r in calibrations.items()},'seconds':summary['total_seconds'],'new_simulation_evaluations':0}),flush=True)


if __name__=='__main__':
    run()
