"""Response-free crossed mean-gradient / relative-scale model preparation."""
from fractions import Fraction as F
import gzip
import json
from pathlib import Path
import time

from .budget_hypervolume import optimal_hypervolume
from .directional_pivot_numeric import prepare_geometry
from .medium_budget_problem import Z_LOW, Z_HIGH
from .regression_information import RegressionPublicProblem, prepare_design

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'outputs/full_domain_budget_performance/public_model.json'
OUTPUT = ROOT/'outputs/model_structure_panel'


def definition():
    gradients = []
    rows = [('g0', ['.06','-.12','-.10','-.08','-.06'], 'Original mean gradient'),
            ('g1', ['-.06','-.12','-.10','-.08','-.06'], 'Reverse mean effect of tradeoff variable a'),
            ('g2', ['.06','-.06','-.08','-.10','-.12'], 'Redistribute protective mean effects toward d and h')]
    for name, slopes, reason in rows:
        slopes = list(map(F, slopes))
        intercept = F(-11,20)-sum(slopes,F(0))/2
        gradients.append({'id':name, 'coefficients_exact':list(map(str,[intercept,*slopes])),
                          'rationale':reason})
    scales = [
        {'id':'s0', 'linear_exact':['0','-2/25','-3/50','-7/100','-1/25'],
         'quadratic_terms':[[0,0,'-1/25']], 'rationale':'Original relative standard deviation'},
        {'id':'s1', 'linear_exact':['1/10','-1/25','-3/100','-7/200','-1/50'],
         'quadratic_terms':[], 'rationale':'Noise increases along tradeoff variable a'},
        {'id':'s2', 'linear_exact':['0','-1/25','-3/100','-7/200','-1/50'],
         'quadratic_terms':[[1,2,'4/25'],[0,3,'3/25']],
         'rationale':'Relative noise includes r-b and a-d interactions'}]
    return {'variables':['a','r','b','d','h'], 'levels_exact':['0','1/4','1/2','3/4','1'],
            'candidate_count':3125, 'budget_per_method':3125, 'capacity':3,
            'source_public_model':SOURCE.relative_to(ROOT).as_posix(),
            'scale_formula':'81/200 + sum(linear_j*t_j) + sum(coefficient*t_i*t_j); t=x-1/2',
            'scale_is':'relative standard deviation, not variance',
            'mean_at_center_exact':'-11/20', 'scale_at_center_exact':'81/200',
            'true_variance_multiplier_exact':'1', 'gradients':gradients, 'scales':scales,
            'models':[{'id':g['id']+'_'+s['id'],'gradient_id':g['id'],'scale_id':s['id']}
                      for g in gradients for s in scales],
            'selection_rule':'All nine prespecified crossed combinations; no recommendation outcomes used',
            'role':'Synthetic extension within known relative-scale Gaussian linear regression'}


def relative_scale(features, specification):
    t = tuple(F(x)-F(1,2) for x in features[1:])
    return (F(81,200)+sum((F(b)*x for b,x in zip(specification['linear_exact'],t)),F(0))
            +sum((F(b)*t[i]*t[j] for i,j,b in specification['quadratic_terms']),F(0)))


def make_public(base, specification):
    fields = {name:base[name] for name in ('features','objectives','offsets',
                                          'intercept_bounds','variance_bounds','capacity')}
    fields['scales'] = tuple(relative_scale(phi,specification) for phi in base['features'])
    return RegressionPublicProblem(**fields)


def truth_summary(public, coefficients):
    """Truth stays in evaluation_inputs; no inference or response generation."""
    coefficients = tuple(map(F,coefficients))
    if not public.intercept_bounds[0] <= coefficients[0] <= public.intercept_bounds[1]:
        raise ValueError('True intercept is outside the public parameter interval')
    if not public.variance_bounds[0] <= 1 <= public.variance_bounds[1]:
        raise ValueError('True variance is outside the public parameter interval')
    means = tuple(sum((b*x for b,x in zip(coefficients,phi)),F(0)) for phi in public.features)
    risks = tuple((m+Z_LOW*s,m+Z_HIGH*s) for m,s in zip(means,public.scales))
    safe = [k for k,(_,hi) in enumerate(risks) if hi<=0]
    possible = [k for k,(lo,_) in enumerate(risks) if lo<=0]
    uncertain = sorted(set(possible)-set(safe))
    lower, keys = optimal_hypervolume(public.objectives,safe,public.capacity)
    upper = lower if safe==possible else optimal_hypervolume(public.objectives,possible,public.capacity)[0]
    distances = [F(0) if lo<=0<=hi else min(abs(lo),abs(hi)) for lo,hi in risks]
    frontier, best_second = [], F(2)
    for k in sorted(safe,key=lambda k:(*public.objectives[k],k)):
        if public.objectives[k][1]<best_second:
            frontier.append(k)
            best_second=public.objectives[k][1]
    bands = {}
    for width in (F(1,100),F(1,20)):
        bands[str(width)] = {
            'certain_count':sum(-width<=lo and hi<=width for lo,hi in risks),
            'possible_count':sum(lo<=width and hi>=-width for lo,hi in risks)}
    return {'feasible_keys':safe, 'possibly_feasible_keys':possible, 'uncertain_keys':uncertain,
            'feasible_count':len(safe), 'feasible_fraction_exact':str(F(len(safe),len(means))),
            'optimum_lower_exact':str(lower), 'optimum_upper_exact':str(upper),
            'optimizer_keys':list(keys), 'feasible_frontier_count':len(frontier),
            'z_interval':list(map(str,(Z_LOW,Z_HIGH))),
            'risk_range_outer_exact':[str(min(lo for lo,hi in risks)),str(max(hi for lo,hi in risks))],
            'minimum_absolute_risk_lower_exact':str(min(distances)),
            'near_zero_risk_bands':bands,
            'near_zero_scope':'Descriptive widths in response units, not success criteria',
            'reference_ready':not uncertain and lower==upper and lower>0,
            'true_variance_multiplier_exact':'1'}


def save(path, record):
    path.parent.mkdir(parents=True,exist_ok=True)
    opener = gzip.open if path.suffix=='.gz' else open
    with opener(path,'xt',encoding='utf-8') as handle:
        json.dump(record,handle,ensure_ascii=False,allow_nan=False,separators=(',',':'))


def development_design(panel):
    return {'status':'specified_not_started', 'purpose':'Developmental comparison, not independent confirmation',
            'replications_per_model':32, 'models':len(panel['models']), 'budget_per_method':3125,
            'paired_runs':288, 'planned_new_simulation_evaluations':900000,
            'planned_new_recommendations':576,
            'observation_sharing':'Both methods share all 3125 observations within each pair',
            'root_entropy':[20260921,2400921],
            'stream_allocation':'Append model_index and replication to root entropy; PCG64',
            'methods':['directional_tolerance','joint_likelihood'], 'primary_quality_ratio':'9/10',
            'secondary_quality_ratios':['1/2','4/5','1'],
            'report':['all nine paired success differences','unsafe','empty','feasible hypervolume',
                      'all worsened pairs','numerical failures','actual calls','inference time'],
            'sample_size_rationale':'32 fixed replications per cell provide initial mechanism and execution evidence; no power claim',
            'maximum_binomial_standard_error':(0.25/32)**0.5,
            'analysis':'Descriptive paired effects and pointwise intervals; no confirmatory superiority claim',
            'stopping':'Fixed 32 in every cell; no outcome-based extension or cell removal',
            'prerequisites':['Three valid finite-direction calibrations','Shared-observation runner integration'],
            'planned_calibration':{'samples_per_structure':131072,'structures':3,
                'planned_new_public_pivot_samples':262144,'reused_public_pivot_samples':131072,
                'new_calibrations':['s1','s2'],
                'reused_calibration':{'s0':'outputs/directional_tolerance_calibration/result.json'},
                'reuse_justification':'outputs/model_structure_panel/reference_calibration_reuse.json',
                'total_calibration_error_exact':'1/1000',
                'per_structure_error_exact':'1/3000','conditional_content_exact':'2850/2999',
                'marginal_coverage_per_structure_exact':'19/20',
                'scope':'All three content statements hold with calibration probability at least 0.999; future-data coverage is pointwise by model, not joint across models'},
            'new_simulation_evaluations_so_far':0}


def run(output=OUTPUT):
    output = Path(output)
    output.mkdir(parents=True,exist_ok=False)
    start=time.perf_counter()
    panel=definition()
    save(output/'model_definitions.json',panel)
    base=json.loads(SOURCE.read_text(encoding='utf-8'))
    summaries,worlds=[],[]
    try:
        for specification in panel['scales']:
            tick=time.perf_counter()
            public=make_public(base,specification)
            if specification['id']=='s0' and public.scales!=tuple(map(F,base['scales'])):
                raise ArithmeticError('The reference scale formula differs from the original problem')
            design=prepare_design(public,tuple(range(3125)))
            hat=tuple(h/s**2 for h,s in zip(design.leverages,public.scales))
            if sum(hat,F(0))!=6 or any(not 0<v<=1 for v in hat):
                raise ArithmeticError('New scale geometry has an inconsistent hat diagonal')
            numeric=prepare_geometry(design.inverse_precision,public.features,design.leverages,public.scales,Z_HIGH)
            save(output/'public'/(specification['id']+'.json.gz'),public.as_dict())
            save(output/'prepared'/(specification['id']+'.json.gz'),design.as_dict())
            summaries.append({'scale_id':specification['id'],'rank':design.rank,'degrees':design.degrees,
                'scale_range_exact':list(map(str,(min(public.scales),max(public.scales)))),
                'scale_center_exact':str(public.scales[1562]),'hat_trace_exact':str(sum(hat,F(0))),
                'hat_range_approximate':list(map(float,(min(hat),max(hat)))),
                'directional_numeric_preparation':numeric.diagnostics,'seconds':time.perf_counter()-tick})
            for gradient in panel['gradients']:
                truth=truth_summary(public,gradient['coefficients_exact'])
                worlds.append(dict(model_id=gradient['id']+'_'+specification['id'],
                                   gradient_id=gradient['id'],scale_id=specification['id'],**truth))
            print(json.dumps({'scale_completed':specification['id'],'worlds_completed':len(worlds),
                              'seconds':time.perf_counter()-start}),flush=True)
        save(output/'evaluation_inputs/truths.json',{'worlds':worlds})
        save(output/'development_design.json',development_design(panel))
        compact=[{k:v for k,v in w.items() if k not in ('feasible_keys','possibly_feasible_keys')}
                 for w in worlds]
        summary={'status':'completed','models':compact,'geometry':summaries,
                 'all_references_ready':all(w['reference_ready'] for w in worlds),
                 'new_simulation_evaluations':0,'new_recommendations':0,'public_pivot_samples':0,
                 'seconds':time.perf_counter()-start,
                 'next_task':'Calibrate the three geometries, then integrate the fixed 900000-evaluation development comparison'}
        save(output/'summary.json',summary)
        print(json.dumps({'status':'completed','models':len(worlds),'all_references_ready':summary['all_references_ready'],
                          'seconds':summary['seconds'],'new_simulation_evaluations':0}),flush=True)
    except Exception as error:
        save(output/'failure.json',{'exception':type(error).__name__,'message':str(error),
                                    'completed_scale_count':len(summaries),'new_simulation_evaluations':0})
        raise


if __name__=='__main__':
    run()
