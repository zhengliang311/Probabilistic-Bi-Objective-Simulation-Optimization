"""Independent arithmetic audit of the Gaussian information-capacity report.

No production mathematical module is imported. Gaussian KL and binary-KL
brackets are checked with exact rational range-reduced logarithm series;
160-digit mpmath is a separate numerical diagnostic for KL and probabilities.
"""
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations,product
from pathlib import Path
import argparse
import hashlib
import json

import mpmath as mp


def number(value):
    value=F(value)
    return mp.mpf(value.numerator)/value.denominator


@lru_cache(maxsize=None)
def reduced_log(value,degree=96):
    value=F(value)
    assert value>0
    if value==1:
        return F(0),F(0)
    power=0
    while value<1:
        value*=2
        power-=1
    while value>=2:
        value/=2
        power+=1
    def series(x):
        z=(x-1)/(x+1)
        total=2*sum((z**(2*k+1)/F(2*k+1) for k in range(degree+1)),F(0))
        error=2*abs(z)**(2*degree+3)/(F(2*degree+3)*(1-z*z))
        return total-error,total+error
    low,high=series(value)
    a,b=series(F(2))
    return (low+power*(a if power>=0 else b),high+power*(b if power>=0 else a))


def binary_bounds(p,q):
    p,q=F(p),F(q)
    assert 0<=p<=1 and 0<q<1
    low=high=F(0)
    for mass,reference in ((p,q),(1-p,1-q)):
        if mass:
            a,b=reduced_log(mass/reference)
            low+=mass*a
            high+=mass*b
    return max(F(0),low),max(F(0),high)


def exact_hv(objectives,keys):
    # Inclusion-exclusion is independent of the production sweep formula.
    return sum(((-1)**(size+1)*(1-max(objectives[k][0] for k in subset))*
                (1-max(objectives[k][1] for k in subset))
                for size in range(1,len(keys)+1) for subset in combinations(keys,size)),F(0))


def verify_capacity(record,scales):
    n=record['budget']
    theta0,v0=map(F,record['source_parameter'])
    theta1,v1=map(F,record['alternative_parameter'])
    assert record['kl_direction']=='source_to_alternative' and 0<=n<=len(scales)
    order=tuple(sorted(range(len(scales)),key=lambda key:(scales[key]**2,key)))
    w=sum((1/scales[key]**2 for key in order[:n]),F(0))
    coefficient=(theta0-theta1)**2/(2*v1)
    assert list(order[:n])==record['largest_information_design_keys']
    assert F(record['top_precision_sum_exact'])==w and F(record['location_term_coefficient_exact'])==coefficient
    loglow,loghigh=reduced_log(v1/v0)
    low=F(n,2)*(loglow+v0/v1-1)+coefficient*w
    high=F(n,2)*(loghigh+v0/v1-1)+coefficient*w
    reported_low,reported_high=map(F,record['capacity_interval'])
    assert reported_low<=max(F(0),low)<=max(F(0),high)<=reported_high
    reference=mp.mpf(n)/2*(mp.log(number(v1/v0))+number(v0/v1)-1)+number(coefficient*w)
    assert number(reported_low)<=reference<=number(reported_high)
    # Independently sum all design-wise raw Gaussian divergences and take top N.
    terms=[(mp.log(number(v1/v0))+number(v0/v1)-1)/2+number(coefficient/(scale**2)) for scale in scales]
    assert abs(sum(sorted(terms,reverse=True)[:n])-reference)<mp.mpf('1e-145')
    return reported_high,reference


def verify_inverse(record,capacity_upper,delta=F(1,20)):
    lower,upper=map(F,record['inverse_root_bracket'])
    assert delta<=lower<=upper<=1 and upper==F(record['success_probability_upper_exact'])
    assert record['nontrivial_bound']==(upper<1)
    if capacity_upper==0:
        assert lower==upper==delta
        return
    if upper<1:
        # This strictly proves the reported endpoint is above the root.
        assert binary_bounds(upper,delta)[0]>capacity_upper
    if lower>delta:
        assert binary_bounds(lower,delta)[1]<=capacity_upper
    if record['bisections'] and not record.get('arithmetic_comparison_unresolved',False):
        assert upper-lower==(1-delta)/2**record['bisections']


def audit(directory):
    protocol=json.loads((directory/'protocol.json').read_text(encoding='utf8'))
    means=[]
    scales=[]
    objectives=[]
    for i,j in product(range(8),range(4)):
        u,r=F(i,7),F(j,3)
        means.append(-F(31,50)-F(13,100)*r+F(3,50)*u)
        scales.append(F(53,100)-F(9,50)*u-F(2,25)*r)
        objectives.append((F(1,20)+F(3,4)*u+F(3,20)*r,F(1,20)+F(3,4)*(1-u)+F(3,20)*r))
    scales=tuple(scales)
    expected_worlds=tuple(product((F(-1,20),F(1,5)),(F(3,5),F(7,5))))
    assert tuple(tuple(map(F,row)) for row in protocol['source_worlds'])==expected_worlds
    assert protocol['budgets']==[12,24,32] and tuple(map(F,protocol['relative_quality_targets']))==(F(1,2),F(4,5),F(9,10),F(1))
    assert F(protocol['error_probability'])==F(1,20) and F(protocol['beta'])==F(9,10) and protocol['capacity']==3
    assert protocol['observed_response_files_read']==[]
    assert protocol['new_raw_calls']==protocol['external_evaluation_calls']==protocol['independent_confirmation_samples']==0
    catalog=[(F(0),0,())]
    for size in (1,2,3):
        for keys in combinations(range(32),size):
            catalog.append((exact_hv(objectives,keys),sum(1<<key for key in keys),keys))
    catalog.sort(key=lambda item:(-item[0],item[2]))
    @lru_cache(maxsize=None)
    def best_value(keys):
        allowed=sum(1<<key for key in keys)
        return next(value for value,mask,portfolio in catalog if mask&allowed==mask)
    probability_count=0
    minimum_chance_threshold_distance=mp.mpf(1)
    uncertainty_count=0
    maximum_cdf_width=mp.mpf(0)
    def verify_quality(record,parameter):
        nonlocal probability_count,minimum_chance_threshold_distance,uncertainty_count,maximum_cdf_width
        theta,variance=parameter
        assert record['box_count']==record['unique_lower_corners']==record['nondominated_lower_corners']==1
        assert record['capacity']==3 and F(record['beta'])==F(9,10)
        assert record['reference']==['1','1']
        assert len(record['corner_bounds'])==1
        corner=record['corner_bounds'][0]
        assert (F(corner['theta']),F(corner['variance_multiplier']))==parameter
        proven,possible,unknown=[],[],[]
        assert [row['key'] for row in corner['design_classifications']]==list(range(32))
        for row in corner['design_classifications']:
            key=row['key']
            p=mp.erfc(-number(-means[key]-theta)/(number(scales[key])*mp.sqrt(2*number(variance))))/2
            low,high=map(F,row['probability_interval'])
            assert 0<=low<=high<=1 and number(low)<=p<=number(high)
            probability_count+=1
            minimum_chance_threshold_distance=min(minimum_chance_threshold_distance,abs(p-mp.mpf(9)/10))
            maximum_cdf_width=max(maximum_cdf_width,number(high-low))
            if low>=F(9,10):
                label='proven_feasible'
                proven.append(key)
                possible.append(key)
            elif high<F(9,10):
                label='proven_infeasible'
            else:
                label='undetermined_included_in_upper'
                possible.append(key)
                unknown.append(key)
            assert row['classification']==label
        assert proven==corner['proven_feasible_keys'] and possible==corner['possibly_feasible_keys'] and unknown==corner['undetermined_keys']
        uncertainty_count+=len(unknown)
        low,high=best_value(tuple(proven)),best_value(tuple(possible))
        assert low==F(corner['optimum_lower_exact'])==F(record['cover_optimum_lower_bound_exact'])
        assert high==F(corner['optimum_upper_exact'])==F(record['quality_upper_bound_exact'])
        assert high-low==F(record['corner_classification_width_exact'])
        assert exact_hv(objectives,corner['lower_optimizer_keys'])==low
        assert exact_hv(objectives,corner['upper_optimizer_keys'])==high
        assert set(corner['lower_optimizer_keys'])<=set(proven) and set(corner['upper_optimizer_keys'])<=set(possible)
        assert len(corner['lower_optimizer_keys'])<=3 and len(corner['upper_optimizer_keys'])<=3
        return low,high
    points=json.loads((directory/'point_quality.json').read_text(encoding='utf8'))
    worlds={}
    alternatives={}
    for row in points['source_worlds']:
        index=row['world']
        parameter=tuple(map(F,row['parameter']))
        assert index not in worlds and parameter==expected_worlds[index]
        worlds[index]={'parameter':parameter,'quality':verify_quality(row['quality'],parameter)}
    assert set(worlds)==set(range(4))
    for row in points['alternatives']:
        index=row['candidate_index']
        i,j=row['grid_index']
        parameter=tuple(map(F,row['parameter']))
        assert index==9*i+j and 0<=i<=8 and 0<=j<=8
        assert parameter==(F(-1,5)+F(i,16),F(1,2)+F(11*j,80))
        assert index not in alternatives
        alternatives[index]={'parameter':parameter,'quality':verify_quality(row['quality'],parameter)}
    assert set(alternatives)==set(range(81))
    assert all(row['candidate_index']==index and tuple(map(F,row['parameter']))==alternatives[index]['parameter']
               for index,row in enumerate(protocol['alternative_grid'])) and len(protocol['alternative_grid'])==81
    assert alternatives[80]['parameter']==(F(3,10),F(8,5)) and alternatives[80]['quality'][1]==0
    capacity_rows=json.loads((directory/'capacity_candidates.json').read_text(encoding='utf8'))
    capacities={}
    maximum_capacity_width=mp.mpf(0)
    for row in capacity_rows:
        world,n,index=row['world'],row['budget'],row['candidate_index']
        identity=(world,n,index)
        assert identity not in capacities
        record=row['capacity']
        assert tuple(map(F,record['source_parameter']))==worlds[world]['parameter']
        assert tuple(map(F,record['alternative_parameter']))==alternatives[index]['parameter']
        assert n==record['budget']
        upper,reference=verify_capacity(record,scales)
        maximum_capacity_width=max(maximum_capacity_width,number(F(record['capacity_interval'][1])-F(record['capacity_interval'][0])))
        capacities[identity]={'record':record,'upper':upper,'reference':reference}
    assert set(capacities)==set(product(range(4),(12,24,32),range(81)))
    common=json.loads((directory/'common_bad_world_bounds.json').read_text(encoding='utf8'))
    common_ids=set()
    common_table=[]
    for row in common:
        world,n=row['world'],row['budget']
        assert (world,n) not in common_ids
        common_ids.add((world,n))
        capacity=capacities[world,n,80]
        assert row['capacity']==capacity['record']
        verify_inverse(row['inversion'],capacity['upper'])
        required=row['required_half_success_information']
        assert F(required['target_success'])==F(1,2)
        lo,hi=map(F,required['required_information_interval'])
        independent=binary_bounds(F(1,2),F(1,20))
        assert lo<=independent[0]<=independent[1]<=hi
        assert row['strict_half_probability_excluded']==(capacity['upper']<lo)
        assert F(row['strict_half_information_gap_lower_exact'])==lo-capacity['upper']
        common_table.append({'world':world,'budget':n,'capacity_upper':float(capacity['upper']),
            'success_probability_upper':float(F(row['inversion']['success_probability_upper_exact'])),
            'strict_half_probability_excluded':row['strict_half_probability_excluded']})
    assert common_ids==set(product(range(4),(12,24,32)))
    quality=json.loads((directory/'quality_success_bounds.json').read_text(encoding='utf8'))
    quality_ids=set()
    quality_table=[]
    selected_indices=set()
    for row in quality:
        world,n,rho=row['world'],row['budget'],F(row['rho'])
        identity=(world,n,rho)
        assert identity not in quality_ids
        quality_ids.add(identity)
        target=rho*worlds[world]['quality'][0]
        assert target==F(row['geometric_threshold_exact']) and target>0
        qualified=[index for index in range(81) if alternatives[index]['quality'][1]<target]
        assert qualified==row['qualified_candidate_indices']
        selected=row['selected_candidate_index']
        if qualified:
            best=min(qualified,key=lambda index:(capacities[world,n,index]['upper'],index))
            assert selected==best
            selected_indices.add(best)
            assert F(row['alternative_quality_upper_exact'])==alternatives[best]['quality'][1]<target
            assert row['capacity']==capacities[world,n,best]['record']
            verify_inverse(row['inversion'],capacities[world,n,best]['upper'])
        else:
            assert selected is None and F(row['inversion']['success_probability_upper_exact'])==1
        quality_table.append({'world':world,'budget':n,'rho':str(rho),'qualified_count':len(qualified),
            'selected_candidate_index':selected,'success_probability_upper':float(F(row['inversion']['success_probability_upper_exact']))})
    assert quality_ids==set(product(range(4),(12,24,32),(F(1,2),F(4,5),F(9,10),F(1))))
    for name,digest in protocol.get('source_hashes',{}).items():
        assert hashlib.sha256((directory/'source_snapshot'/name).read_bytes()).hexdigest()==digest
    summary=json.loads((directory/'summary.json').read_text(encoding='utf8'))
    assert summary['source_worlds']==4 and summary['alternative_worlds']==81
    assert summary['common_bad_world_rows']==12 and summary['quality_rows']==48 and summary['capacity_candidate_rows']==972
    assert summary['new_raw_calls']==summary['external_evaluation_calls']==summary['independent_confirmation_samples']==0
    assert summary['quality_nontrivial_upper_bounds']==sum(row['inversion']['nontrivial_bound'] for row in quality)
    assert summary['quality_rows_without_witness']==sum(row['selected_candidate_index'] is None for row in quality)
    assert summary['point_optimum_bounds_all_equal']==all(row['quality'][0]==row['quality'][1] for row in list(worlds.values())+list(alternatives.values()))
    events=json.loads((directory/'execution_events.json').read_text(encoding='utf8'))
    assert events[0]['event']=='protocol_saved_before_analytical_results'
    assert events[0]['protocol_sha256']==hashlib.sha256((directory/'protocol.json').read_bytes()).hexdigest()
    assert events[-1]['event']=='fixed_analytical_panel_saved'
    assert events[-1]['summary_sha256']==hashlib.sha256((directory/'summary.json').read_bytes()).hexdigest()
    return {'source_worlds':len(worlds),'alternative_parameter_points':len(alternatives),
        'point_probability_enclosures_checked':probability_count,'unknown_probability_classifications':uncertainty_count,
        'minimum_reference_probability_distance_from_point9':float(minimum_chance_threshold_distance),
        'maximum_probability_enclosure_width':float(maximum_cdf_width),'capacity_candidates':len(capacities),
        'maximum_KL_capacity_enclosure_width':float(maximum_capacity_width),
        'all_KL_intervals_contain_independent_rational_log_enclosures':True,
        'all_nontrivial_inverse_upper_endpoints_certified_by_independent_rational_log_series':True,
        'all_singleton_quality_values_independently_enumerated':True,'all_quality_witnesses_pass_strict_upper_less_than_target':True,
        'all_48_quality_rows_and_12_common_rows_present_and_minimum_upper_candidates_checked':True,
        'common_bad_world_rows':len(common),'quality_success_rows':len(quality),
        'distinct_selected_quality_witnesses':sorted(selected_indices),'common_bad_world_results':common_table,
        'quality_success_results':quality_table,'production_math_imported':False,'new_simulator_calls':0,
        'scope':'any common uniformly safe algorithm in the stated ideal Gaussian family, at most N primitive responses with no repeated design; finite witness search is not continuous optimality'}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    with mp.workdps(160):
        result=audit(args.directory)
    args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()
