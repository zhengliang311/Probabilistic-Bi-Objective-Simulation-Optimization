"""Response-free continuous-intercept alternatives with disjoint answer sets."""
from fractions import Fraction as F
import json
import time

from .budget_hypervolume import optimal_hypervolume
from .gaussian_information_capacity import binary_kl_interval
from .medium_budget_problem import Z_LOW, Z_HIGH
from .multiple_answer_information import ROOT, PANEL, TARGETS, read, save, budget_boundary

OUTPUT=ROOT/'outputs/intercept_conflict_information'


def switch_cells(features,scales,slopes,lower,upper):
    """Open cells outside merged rigorous risk-zero intervals, in intercept order."""
    switches=[]
    for key,(phi,scale) in enumerate(zip(features,scales)):
        offset=sum((F(x)*F(b) for x,b in zip(phi[1:],slopes)),F(0))
        lo,hi=-offset-Z_HIGH*F(scale),-offset-Z_LOW*F(scale)
        if hi>=lower and lo<=upper:
            switches.append((lo,hi,key))
    groups=[]
    for lo,hi,key in sorted(switches):
        if groups and lo<=groups[-1]['upper']:
            groups[-1]['upper']=max(groups[-1]['upper'],hi)
            groups[-1]['keys'].append(key)
        else:
            groups.append({'lower':lo,'upper':hi,'keys':[key]})
    cells=[]
    previous=lower
    for group in groups:
        if previous<group['lower']:
            cells.append((previous,group['lower']))
        previous=max(previous,group['upper'])
    if previous<upper:
        cells.append((previous,upper))
    return groups,cells


def first_below(count,value,threshold):
    """Locate the first strictly low value of a nonincreasing sequence."""
    if not count or value(count-1)>=threshold:
        return None
    left,right=0,count-1
    while left<right:
        middle=(left+right)//2
        if value(middle)<threshold:
            right=middle
        else:
            left=middle+1
    return left


def evaluate(public,slopes,intercept):
    risks=[]
    for phi,scale in zip(public['features'],public['scales']):
        mean=intercept+sum((x*b for x,b in zip(phi[1:],slopes)),F(0))
        risks.append((mean+Z_LOW*scale,mean+Z_HIGH*scale))
    feasible=[key for key,(_,hi) in enumerate(risks) if hi<=0]
    uncertain=[key for key,(lo,hi) in enumerate(risks) if lo<=0<hi]
    lower,keys=optimal_hypervolume(public['objectives'],feasible,3)
    upper=lower if not uncertain else optimal_hypervolume(public['objectives'],feasible+uncertain,3)[0]
    return {'intercept_exact':str(intercept),'feasible_keys':feasible,'uncertain_keys':uncertain,
            'hypervolume_lower_exact':str(lower),'hypervolume_upper_exact':str(upper),
            'optimizer_keys':list(keys)}


def path_analysis(public,gradient,truth):
    coefficients=tuple(map(F,gradient['coefficients_exact']))
    reference,slopes=coefficients[0],coefficients[1:]
    upper=F(public['intercept_bounds'][1])
    h_ref=F(truth['optimum_lower_exact'])
    threshold=F(9,10)*h_ref
    groups,cells=switch_cells(public['features'],public['scales'],slopes,reference,upper)
    queried={}
    def at(index):
        if index not in queried:
            record=evaluate(public,slopes,sum(cells[index])/2)
            if record['uncertain_keys']:
                raise ArithmeticError('An open switch cell has an unresolved risk sign')
            queried[index]=record
        return F(queried[index]['hypervolume_lower_exact'])
    chosen=first_below(len(cells),at,threshold)
    result={'model_id':truth['model_id'],'reference_coefficients_exact':list(map(str,coefficients)),
            'reference_hypervolume_exact':str(h_ref),'required_reference_quality_exact':str(threshold),
            'intercept_path_exact':[str(reference),str(upper)],'merged_switch_groups':len(groups),
            'certified_open_cells':len(cells),'first_conflict_cell_index':chosen}
    if chosen is None:
        endpoint=evaluate(public,slopes,upper)
        result.update(status='no_certified_conflict_witness',endpoint=endpoint,
            entire_path_has_common_answer=(not endpoint['uncertain_keys'] and F(endpoint['hypervolume_lower_exact'])>=threshold))
    else:
        at(chosen)
        alternative=queried[chosen]
        if chosen:
            at(chosen-1)
            previous=queried[chosen-1]
        else:
            previous={'intercept_exact':str(reference),'hypervolume_lower_exact':str(h_ref),
                      'hypervolume_upper_exact':str(h_ref),'source':'existing exact reference'}
        cell=cells[chosen]
        result.update(alternative=alternative,previous_cell=previous,
            alternative_cell_exact=list(map(str,cell)),
            transition_interval_exact=[str(cells[chosen-1][1] if chosen else reference),str(cell[0])])
        h_alt=F(alternative['hypervolume_lower_exact'])
        if h_alt==0:
            result['status']='first_conflict_has_zero_hypervolume_no_nontrivial_witness'
        else:
            if not set(alternative['feasible_keys'])<=set(truth['feasible_keys']):
                raise ArithmeticError('An increasing intercept did not give nested feasible sets')
            result['status']='nontrivial_disjoint_answer_witness'
            delta=F(alternative['intercept_exact'])-reference
            information=[delta**2/(2*s*s) for s in public['scales']]
            order=sorted(range(len(information)),key=lambda key:(-information[key],key))
            prefix=[F(0)]
            for key in order:
                prefix.append(prefix[-1]+information[key])
            result.update(intercept_difference_exact=str(delta),
                mean_difference_is_constant=True,descending_keys=order,
                top_budget_sums_exact=list(map(str,prefix)),
                full_budget_information_exact=str(prefix[-1]),sensitivity=[])
            for target in TARGETS:
                required=binary_kl_interval(target,1-target)
                result['sensitivity'].append({'target_joint_success_exact':str(target),
                    'required_information_interval_exact':list(map(str,required)),
                    **budget_boundary(prefix,required)})
    result['evaluated_cells']=[dict(cell_index=index,**record) for index,record in sorted(queried.items())]
    return result


def run():
    OUTPUT.mkdir(parents=True,exist_ok=False)
    start=time.perf_counter()
    definitions=read(PANEL/'model_definitions.json')
    public=read(PANEL/'public/s1.json.gz')
    for name in ('features','objectives'):
        public[name]=tuple(tuple(map(F,row)) for row in public[name])
    public['scales']=tuple(map(F,public['scales']))
    truths={t['gradient_id']:t for t in read(PANEL/'evaluation_inputs/truths.json')['worlds'] if t['scale_id']=='s1'}
    save(OUTPUT/'protocol.json',{'scale_id':'s1','true_variance_multiplier_exact':'1',
        'models':[g['id']+'_s1' for g in definitions['gradients']],
        'path':'Increase only the reference intercept to the existing public upper bound -1/5',
        'selection':'Midpoint of the first rigorously classified open switch cell with H below 0.9 H_ref',
        'quality_ratio_exact':'9/10','targets_exact':list(map(str,TARGETS)),
        'zero_hypervolume_policy':'Do not treat an empty or zero-quality problem as a nontrivial witness',
        'new_simulation_evaluations':0,'saved_response_records_read':0})
    paths=[]
    for gradient in definitions['gradients']:
        result=path_analysis(public,gradient,truths[gradient['id']])
        save(OUTPUT/(gradient['id']+'.json.gz'),result)
        compact={k:v for k,v in result.items() if k not in ('evaluated_cells','descending_keys','top_budget_sums_exact','alternative','previous_cell')}
        compact['evaluated_cell_count']=len(result['evaluated_cells'])
        if 'alternative' in result:
            compact['alternative_intercept_exact']=result['alternative']['intercept_exact']
            compact['alternative_hypervolume_exact']=result['alternative']['hypervolume_lower_exact']
        paths.append(compact)
        print(json.dumps({'model':result['model_id'],'status':result['status'],
            'necessary_budgets':[r['necessary_budget_lower_bound'] for r in result.get('sensitivity',[])]}),flush=True)
    summary={'status':'completed','paths':paths,'new_simulation_evaluations':0,
             'saved_response_records_read':0,'new_recommendations':0,'seconds':time.perf_counter()-start,
             'scope':'Necessary finite-budget information bounds for selected continuous-intercept alternatives; not a sufficient budget or globally closest alternatives.'}
    save(OUTPUT/'summary.json',summary)


if __name__=='__main__':
    run()
