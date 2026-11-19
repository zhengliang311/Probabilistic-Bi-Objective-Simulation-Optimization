"""Public-design geometry and conditional tolerance factors, without responses."""
from fractions import Fraction as F
import json
import math
import time

from .certified_numeric import Interval as I
from .multiple_answer_information import ROOT, PANEL, read, save
from .regression_information import _inverse, _validate_inverse, _design_geometry, Z_PLUS
from .split_validation_tolerance import calibrate_bin, lambda_bin

OUTPUT=ROOT/'outputs/split_validation_geometry'


def split_keys(features):
    selection,validation=[],[]
    for key,phi in enumerate(features):
        indices=[4*F(x) for x in phi[1:]]
        if len(indices)!=5 or any(x.denominator!=1 or not 0<=x<=4 for x in indices):
            raise ValueError('This split is defined on the five-variable, five-level public domain')
        (selection if sum(indices)%4==0 else validation).append(key)
    return selection,validation


def information_matrix(features,scales,keys):
    p=len(features[0])
    matrix=[[F(0)]*p for _ in range(p)]
    for key in keys:
        phi=features[key]
        weight=1/scales[key]**2
        for i in range(p):
            for j in range(i,p):
                matrix[i][j]+=phi[i]*phi[j]*weight
    for i in range(p):
        for j in range(i):
            matrix[i][j]=matrix[j][i]
    return tuple(map(tuple,matrix))


def prepare_scale(scale):
    public=read(PANEL/'public'/(scale+'.json.gz'))
    full=read(PANEL/'prepared'/(scale+'.json.gz'))
    features=tuple(tuple(map(F,row)) for row in public['features'])
    scales=tuple(map(F,public['scales']))
    selection,validation=split_keys(features)
    if (len(selection),len(validation))!=(782,2343):
        raise ValueError('Actual public design does not realize the prescribed 782/2343 split')
    m_full=tuple(tuple(map(F,row)) for row in full['precision_matrix_exact'])
    m_select=information_matrix(features,scales,selection)
    m_validate=tuple(tuple(a-b for a,b in zip(x,y)) for x,y in zip(m_full,m_select))
    inverses={}
    hs={}
    for name,matrix in (('selection',m_select),('validation',m_validate)):
        inverse=_inverse(matrix)
        _validate_inverse(matrix,inverse)
        inverses[name]=inverse
        hs[name]=tuple(row[0] for row in _design_geometry(features,inverse))
    hs['full']=tuple(F(row[0]) for row in full['design_geometry_exact'])
    squared=tuple(Z_PLUS**2*s*s/h for s,h in zip(scales,hs['validation']))
    bins=tuple(lambda_bin(value)[0] for value in squared)
    return {'scale_id':scale,'selection_keys':selection,'validation_keys':validation,
        'scales_exact':list(map(str,scales)),
        'selection_information_exact':[list(map(str,row)) for row in m_select],
        'validation_information_exact':[list(map(str,row)) for row in m_validate],
        'selection_inverse_exact':[list(map(str,row)) for row in inverses['selection']],
        'validation_inverse_exact':[list(map(str,row)) for row in inverses['validation']],
        'h_exact':{name:list(map(str,values)) for name,values in hs.items()},
        'lambda_squared_exact':list(map(str,squared)),'lambda_bin_indices':list(bins),
        'source_full_geometry':str((PANEL/'prepared'/(scale+'.json.gz')).relative_to(ROOT)),
        'selection_degrees':776,'validation_degrees':2337,'full_degrees':3119}


def factor_comparison(geometry,critical_full,calibrations):
    full=list(map(F,geometry['h_exact']['full']))
    validation=list(map(F,geometry['h_exact']['validation']))
    scales=list(map(F,geometry['scales_exact']))
    rows=[]
    ratios=[]
    variance_ratios=[]
    counts={'smaller':0,'equal':0,'larger':0}
    for key,(hf,hv,s,bin_index) in enumerate(zip(full,validation,scales,geometry['lambda_bin_indices'])):
        c=F(calibrations[bin_index]['critical_upper_exact'])
        ratio_squared=(c/critical_full)**2*hv/hf
        category='smaller' if ratio_squared<1 else 'larger' if ratio_squared>1 else 'equal'
        counts[category]+=1
        ratio=I.point(ratio_squared).sqrt()
        old=I.point(Z_PLUS*s)+critical_full*I.point(hf).sqrt()
        new=I.point(Z_PLUS*s)+c*I.point(hv).sqrt()
        rows.append({'key':key,'lambda_bin_index':bin_index,'centered_critical_exact':str(c),
            'full_factor_interval':[str(old.lo),str(old.hi)],
            'validation_factor_interval':[str(new.lo),str(new.hi)],
            'extra_allowance_ratio_interval':[str(ratio.lo),str(ratio.hi)],'comparison':category})
        ratios.append(ratio_squared)
        variance_ratios.append(hv/hf)
    low,high=min(ratios),max(ratios)
    return rows,{'scale_id':geometry['scale_id'],'candidate_count':len(rows),
        'selection_count':len(geometry['selection_keys']),'validation_count':len(geometry['validation_keys']),
        'validation_degrees':2337,'critical_full_exact':str(critical_full),
        'validation_to_full_prediction_variance_range':list(map(float,(min(variance_ratios),max(variance_ratios)))),
        'extra_allowance_comparison_counts':counts,
        'extra_allowance_ratio_range':[math.sqrt(float(low)),math.sqrt(float(high))],
        'extra_allowance_reduction_fraction_range':[1-math.sqrt(float(high)),1-math.sqrt(float(low))],
        'minimum_ratio_keys':[key for key,value in enumerate(ratios) if value==low],
        'maximum_ratio_keys':[key for key,value in enumerate(ratios) if value==high],
        'factor_comparison_is_exact':'Signs compare c_bin^2*h_validation with c_full^2*h_full in rational arithmetic',
        'comparison_scope':'Common fitted mean and each fitted global standard deviation set to one; deterministic additive factors only, not realized recommendations or performance.'}


def run():
    OUTPUT.mkdir(parents=True,exist_ok=False)
    started=time.perf_counter()
    save(OUTPUT/'protocol.json',{'scale_ids':['s0','s1','s2'],'selection_count':782,'validation_count':2343,
        'split_rule':'sum of the five integer level indices modulo 4 equals zero for selection',
        'budget_per_method':3125,'responses_per_design_maximum':1,'validation_degrees':2337,
        'physical_probability_exact':'9/10','safety_error_exact':'1/20','maximum_selected_count':3,
        'per_selected_point_error_exact':'1/60','cdf_target_exact':'59/60','lambda_bin_width_exact':'1',
        'lambda_bin_rule':'a=floor(sqrt(z_plus^2*s^2/h_validation)); shared centered critical for [a,a+1]',
        'critical_paddings_exact':['1/50','1/20','1/10'],'maximum_integration_cells_per_attempt':8192,
        'new_simulation_evaluations':0,'saved_response_records_read':0,'new_public_pivot_samples':0,
        'calibration_scope':'Deterministic probability enclosure; joint safety applies to at most three points chosen independently of validation data, not all 3125 points.'})
    geometries={}
    for scale in ('s0','s1','s2'):
        geometry=prepare_scale(scale)
        save(OUTPUT/(scale+'_geometry.json.gz'),geometry)
        geometries[scale]=geometry
        print(json.dumps({'geometry_completed':scale,'seconds':time.perf_counter()-started}),flush=True)
    bin_indices=sorted({index for g in geometries.values() for index in g['lambda_bin_indices']})
    calibrations={}
    for index in bin_indices:
        result=calibrate_bin(F(index),F(index+1),max_bins=8192)
        if not result['verified']:
            raise ArithmeticError('A centered tolerance constant lacks the required CDF lower bound')
        save(OUTPUT/('lambda_bin_'+str(index)+'.json'),result)
        calibrations[index]=result
        if len(calibrations)%8==0 or len(calibrations)==len(bin_indices):
            print(json.dumps({'calibrated_bins':len(calibrations),'total_bins':len(bin_indices),
                'seconds':time.perf_counter()-started}),flush=True)
    old=read(ROOT/'outputs/model_structure_calibration/summary.json')['calibrations']
    summaries=[]
    for scale,g in geometries.items():
        rows,summary=factor_comparison(g,F(old[scale]['critical_upper_exact']),calibrations)
        save(OUTPUT/(scale+'_factors.json.gz'),{'scale_id':scale,'rows':rows})
        summaries.append(summary)
    result={'status':'completed','scales':summaries,'calibrated_lambda_bins':bin_indices,
        'calibration_count':len(calibrations),'numerical_probability_method':'Uniform centered noncentral-t constants within deterministic lambda bins, monotone chi-square mixture enclosures with explicit tails',
        'new_simulation_evaluations':0,'saved_response_records_read':0,'new_public_pivot_samples':0,
        'new_statistical_fits':0,'new_recommendations':0,'seconds':time.perf_counter()-started,
        'scope':'Public geometry and deterministic tolerance factors only. Selection fit, deletion of unvalidated points and realized quality are not evaluated.'}
    save(OUTPUT/'summary.json',result)
    print(json.dumps({'status':'completed','scales':summaries,'seconds':result['seconds']}),flush=True)


if __name__=='__main__':
    run()
