"""Independent exact-arithmetic audit; no CDF, quadrature, or sampler imports."""
from pathlib import Path
from fractions import Fraction as F
from itertools import combinations
from collections import Counter
import argparse
import ast
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
WORLD = ((F(-1,20),F(3,5)),(F(-1,20),F(7,5)),(F(1,5),F(3,5)),(F(1,5),F(7,5)))
NVALUES = (12,24,32)
RHOS = (F(1,2),F(4,5),F(9,10),F(1))
FULL = ROOT/'outputs/constructive_attainment_diagnostic'
INFO = ROOT/'outputs/gaussian_information_capacity_diagnostic'
DELTA = F(1,20)
ZPLUS = F(1281551565545,10**12)


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def display(value,upper=False):
    x=F(value)*10**9
    a=-(-x.numerator//x.denominator) if upper else x.numerator//x.denominator
    return f'{a//10**9}.{a%10**9:09d}'


def public_problem():
    means=[];scales=[];objectives=[]
    for i in range(8):
        for j in range(4):
            u,r=F(i,7),F(j,3)
            means.append(-F(31,50)-F(13,100)*r+F(3,50)*u)
            scales.append(F(53,100)-F(9,50)*u-F(2,25)*r)
            objectives.append((F(1,20)+F(3,4)*u+F(3,20)*r,F(1,20)+F(3,4)*(1-u)+F(3,20)*r))
    return means,scales,objectives


def hv(objectives,keys):
    value=F(0)
    for size in range(1,len(keys)+1):
        for subset in combinations(keys,size):
            rectangle=(1-max(objectives[k][0] for k in subset))*(1-max(objectives[k][1] for k in subset))
            value+=rectangle if size%2 else -rectangle
    return value


def preconditions():
    full_protocol=read(FULL/'protocol.json');info_protocol=read(INFO/'protocol.json')
    expected_worlds=[list(map(str,pair)) for pair in WORLD]
    domain={'theta_bounds':['-1/5','3/10'],'variance_multiplier_bounds':['1/2','8/5']}
    for p in (full_protocol,info_protocol):
        assert p['source_worlds']==expected_worlds and p['budgets']==list(NVALUES)
        assert F(p['beta'])==F(9,10) and p['capacity']==3
    assert info_protocol['public_domain']==domain
    assert {key:full_protocol[key] for key in domain}==domain
    assert tuple(map(F,full_protocol['relative_targets']))==RHOS
    assert tuple(map(F,info_protocol['relative_quality_targets']))==RHOS
    assert F(info_protocol['error_probability'])==F(full_protocol['single_look_joint_error_bound'])==DELTA
    assert F(full_protocol['single_look_one_sided_error'])==DELTA/2
    assert F(full_protocol['z_plus'])==ZPLUS
    for relative in ('research_v3/location_scale_problem.py','research_v3/continuous_quality_bounds.py'):
        assert full_protocol['source_hashes'][relative]==info_protocol['source_hashes'][relative]==sha(ROOT/relative)
    for relative in ('research_v3/fixed_look_attainment_decision.py','research_v3/attainment_distributions.py'):
        assert full_protocol['source_hashes'][relative]==sha(ROOT/relative)
    for name in ('point_quality.json','quality_success_bounds.json'):
        assert full_protocol['source_hashes']['outputs/gaussian_information_capacity_diagnostic/'+name]==sha(INFO/name)
    previous=read(ROOT/'reviews/constructive_attainment_output_independent_audit.json')
    assert previous['status']=='passed' and previous['quality_rows']==48 and previous['nonempty_rows']==12
    assert previous['observed_results_sha256']==sha(FULL/'results.json')
    assert previous['observed_protocol_sha256']==sha(FULL/'protocol.json')
    old_info=read(ROOT/'reviews/gaussian_information_capacity_output_independent_audit.json')
    assert old_info['all_singleton_quality_values_independently_enumerated']
    assert old_info['all_quality_witnesses_pass_strict_upper_less_than_target']
    assert old_info['all_48_quality_rows_and_12_common_rows_present_and_minimum_upper_candidates_checked']
    constants=read(FULL/'constants.json')
    for n in NVALUES:
        p=constants[str(n-1)]
        assert p['sample_size']==n and p['degrees_of_freedom']==n-1
        assert F(p['student_upper_critical'])>0 and F(p['chi_square_lower_critical'])>0
        assert F(p['student_cdf_interval'][0])>=F(39,40)
        assert F(p['chi_square_cdf_interval'][1])<=F(1,40)
        assert F(p['z_plus_cdf_interval'][0])>=F(9,10) and F(p['z_plus'])==ZPLUS
        assert F(p['fixed_look_joint_error_bound'])==DELTA and F(p['one_sided_error_allocation'])==DELTA/2
    means,scales,objectives=public_problem()
    order=sorted(range(32),key=lambda k:(scales[k]**2,k))
    assert order==full_protocol['sampling_order'] and len(set(order))==32
    portfolios=[(keys,hv(objectives,keys)) for d in range(4) for keys in combinations(range(32),d)]
    assert len(portfolios)==5489
    points=read(INFO/'point_quality.json')['source_worlds']
    assert [x['world'] for x in points]==list(range(4))
    h0={}
    for w,row in enumerate(points):
        assert row['parameter']==expected_worlds[w]
        quality=row['quality'];corners=quality['corner_bounds']
        assert quality['box_count']==1 and len(corners)==1
        corner=corners[0]
        assert (F(corner['theta']),F(corner['variance_multiplier']))==WORLD[w]
        proven=[];possible=[]
        assert len(corner['design_classifications'])==32
        for key,item in enumerate(corner['design_classifications']):
            assert item['key']==key
            low,high=map(F,item['probability_interval']);assert 0<=low<=high<=1
            if low>=F(9,10):proven.append(key)
            if high>=F(9,10):possible.append(key)
        assert proven==corner['proven_feasible_keys'] and possible==corner['possibly_feasible_keys']
        lo=max(value for keys,value in portfolios if set(keys)<=set(proven))
        hi=max(value for keys,value in portfolios if set(keys)<=set(possible))
        assert 0<lo==hi==F(quality['cover_optimum_lower_bound_exact'])==F(quality['quality_upper_bound_exact'])
        h0[w]=lo
    old_full=read(FULL/'results.json');info=read(INFO/'quality_success_bounds.json')
    assert len(old_full)==60
    nonempty=[x for x in old_full if x['kind']=='nonempty']
    coverage=[x for x in old_full if x['kind']=='quality']
    assert len(nonempty)==12 and {(x['world'],x['budget']) for x in nonempty}=={(w,n) for w in range(4) for n in NVALUES}
    expected=[(w,n,rho) for w in range(4) for n in NVALUES for rho in RHOS]
    maps=[]
    for records in (coverage,info):
        identities=[(row['world'],row['budget'],F(row['rho'])) for row in records]
        assert identities==expected
        maps.append(dict(zip(identities,records)))
    for world,n,rho in expected:
        row=maps[0][world,n,rho];other=maps[1][world,n,rho]
        assert row['source_parameter']==other['source_parameter']==expected_worlds[world]
        assert F(row['h0_upper_exact'])==F(other['source_optimum_lower_exact'])==h0[world]
        assert F(row['geometric_threshold_exact'])==F(other['geometric_threshold_exact'])==rho*h0[world]>0
        assert row['sampling_keys']==order[:n] and len(set(row['sampling_keys']))==n
        assert F(row['precision'])==sum((1/scales[k]**2 for k in order[:n]),F(0))
        low,high=map(F,row['coverage_event_probability_interval'])
        assert 0<=low<=high<=1 and high-low==F(row['integral_width_exact'])<=F(1,10**6)
        assert F(row['safe_event_success_lower'])==low
        assert F(row['information_success_upper'])==F(other['inversion']['success_probability_upper_exact'])
    return maps[0],maps[1],h0,expected


def audit(source,output):
    if output.exists():raise FileExistsError('Never replace an existing independent audit')
    if output.is_relative_to(source):raise ValueError('Independent audit must not modify the producer directory')
    full,info,h0,expected=preconditions()
    protocol=read(source/'protocol.json');manifest=read(source/'source_manifest.json')
    validation=read(source/'input_validation.json');completion=read(source/'completion.json')
    start=read(source/'execution_start.json')
    assert protocol['expected_rows']==48 and protocol['source_worlds']==[list(map(str,p)) for p in WORLD]
    assert protocol['budgets']==list(NVALUES) and tuple(map(F,protocol['rhos']))==RHOS
    assert F(protocol['delta_exact'])==DELTA and F(protocol['one_sided_error_exact'])==DELTA/2
    assert protocol['eta'] is None and not protocol['production_mathematics_imported']
    assert protocol['source_manifest_sha256']==sha(source/'source_manifest.json')
    assert protocol['input_validation_sha256']==sha(source/'input_validation.json')
    assert start['protocol_sha256']==sha(source/'protocol.json')
    assert start['input_validation_sha256']==sha(source/'input_validation.json')
    assert start['event']=='validated_inputs_protocol_and_sources_saved_before_endpoint_derivation'
    assert completion['event']=='all_48_results_saved'
    assert completion['results_sha256']==sha(source/'results.json')
    assert completion['summary_sha256']==sha(source/'summary.json')
    assert completion['report_sha256']==sha(source/'REPORT.md')
    assert validation['status']=='passed' and validation['historical_rows']==60
    assert validation['quality_rows']==48 and validation['excluded_nonempty_rows']==12
    assert {int(w):F(value) for w,value in validation['source_H0_exact'].items()}==h0
    means,scales,objectives=public_problem()
    assert tuple(map(F,validation['public_means']))==tuple(means)
    assert tuple(map(F,validation['public_scales']))==tuple(scales)
    assert tuple(tuple(map(F,x)) for x in validation['public_objectives'])==tuple(objectives)
    current={item['source_path']:item for item in manifest['current']}
    assert len(current)==len(manifest['current'])
    assert protocol['source_hashes']=={key:item['sha256'] for key,item in current.items()}
    for item in manifest['current']+manifest['historical']:
        path=(source/item['snapshot_path']).resolve()
        assert path.is_relative_to(source) and sha(path)==item['sha256']
    for relative,item in current.items():
        assert sha(ROOT/relative)==item['sha256']
    history_expected={(name,path):digest for name,directory in (
        ('constructive_attainment_diagnostic',FULL),('gaussian_information_capacity_diagnostic',INFO))
        for path,digest in read(directory/'protocol.json')['source_hashes'].items()}
    assert {(x['study'],x['source_path']):x['sha256'] for x in manifest['historical']}==history_expected
    assert len(manifest['historical'])==len(history_expected)==validation['historical_snapshot_records']
    producer=source/current['research_v3/derive_full_success_enclosures.py']['snapshot_path']
    imports=[]
    for node in ast.walk(ast.parse(producer.read_text(encoding='utf-8'))):
        if isinstance(node,ast.Import):imports.extend(alias.name for alias in node.names)
        elif isinstance(node,ast.ImportFrom):
            assert node.level==0;imports.append(node.module)
    assert set(imports)<={'__future__','argparse','collections','datetime','fractions','hashlib','json','pathlib','platform','sys','time'}
    zero_names=('new_CDF_evaluations','production_integration_calls','independent_quadrature_calls',
        'new_simulation_calls','observed_response_reads','replayed_response_calls','external_evaluation_calls','independent_confirmation_samples')
    for obj in (protocol,validation,start,completion):
        assert all(obj[name]==0 for name in zero_names)
    records=read(source/'results.json')
    assert [(x['world'],x['budget'],F(x['rho'])) for x in records]==expected
    details=[]
    for row,key in zip(records,expected):
        w,n,rho=key;old=full[key];old_info=info[key]
        assert row['source_parameter']==old['source_parameter']
        assert F(row['H0_exact'])==h0[w]
        assert F(row['geometric_threshold_exact'])==rho*h0[w]
        assert row['sampling_keys']==old['sampling_keys'] and F(row['precision_exact'])==F(old['precision'])
        low,high=map(F,old['coverage_event_probability_interval'])
        information=F(old_info['inversion']['success_probability_upper_exact'])
        assert tuple(map(F,row['coverage_event_interval']))==(low,high)
        assert F(row['delta_exact'])==DELTA and F(row['information_upper_exact'])==information
        candidates={'one':F(1),'coverage_plus_delta':high+DELTA,'information':information}
        upper=min(candidates.values())
        assert 0<=low<=upper<=1
        assert {key:F(value) for key,value in row['upper_candidates_exact'].items()}==candidates
        active=[key for key,value in candidates.items() if value==upper]
        assert row['active_upper_candidates']==active
        assert tuple(map(F,row['actual_safe_quality_success_interval']))==(low,upper)
        assert F(row['interval_width_exact'])==upper-low
        assert F(row['coverage_numerical_width_exact'])==high-low
        assert F(row['tightening_from_information_exact'])==information-upper
        assert row['display_9digits']=={'lower':display(low),'upper':display(upper,True)}
        assert F(row['display_9digits']['lower'])<=low<=upper<=F(row['display_9digits']['upper'])
        assert all(row[name]==0 for name in zero_names)
        refs={'coverage_results':'outputs/constructive_attainment_diagnostic/results.json',
            'coverage_results_sha256':sha(FULL/'results.json'),'coverage_integral_id':old['integral_id'],
            'coverage_integral_path':'outputs/constructive_attainment_diagnostic/'+old['integral_path'],
            'information_results':'outputs/gaussian_information_capacity_diagnostic/quality_success_bounds.json',
            'information_results_sha256':sha(INFO/'quality_success_bounds.json')}
        assert row['source_refs']==refs
        details.append({'world':w,'budget':n,'rho':str(rho),'interval_exact':[str(low),str(upper)],
            'active_upper_candidates':active,'width_exact':str(upper-low),
            'tightening_exact':str(information-upper),'display_9digits':row['display_9digits']})
    table=[]
    for line in (source/'REPORT.md').read_text(encoding='utf-8').splitlines():
        parts=[x.strip() for x in line.strip().strip('|').split('|')]
        if len(parts)==6 and parts[0].isdigit():table.append(parts)
    assert len(table)==48
    for shown,row in zip(table,details):
        assert shown==[str(row['world']),str(row['budget']),row['rho'],
            row['display_9digits']['lower'],row['display_9digits']['upper'],', '.join(row['active_upper_candidates'])]
    summary=read(source/'summary.json')
    low_values=[F(row['interval_exact'][0]) for row in details]
    up_values=[F(row['interval_exact'][1]) for row in details]
    widths=[F(row['width_exact']) for row in details]
    changes=[F(row['tightening_exact']) for row in details]
    active_counts=dict(Counter(name for row in details for name in row['active_upper_candidates']))
    checks={'rows':48,'preserved_historical_rows':60,'excluded_nonempty_rows':12,
        'strictly_tightened_information_rows':sum(value>0 for value in changes),
        'active_upper_candidate_counts_including_ties':active_counts,
        'tied_upper_candidate_rows':sum(len(row['active_upper_candidates'])>1 for row in details),
        'range_display_9digits':[display(min(low_values)),display(max(up_values),True)],
        'maximum_width_display_upper_9digits':display(max(widths),True),
        'maximum_tightening_display_lower_9digits':display(max(changes)),
        'results_sha256':sha(source/'results.json'),'protocol_sha256':sha(source/'protocol.json'),
        'all48_display_directions_exactly_verified':True,'new_statistical_samples':0}
    for key,value in checks.items():assert summary[key]==value,(key,summary[key],value)
    for key,value in {'minimum_lower_exact':min(low_values),'maximum_upper_exact':max(up_values),
            'minimum_width_exact':min(widths),'maximum_width_exact':max(widths),
            'minimum_tightening_exact':min(changes),'maximum_tightening_exact':max(changes)}.items():
        assert F(summary[key])==value
    assert all(summary[name]==0 for name in zero_names)
    result={'status':'passed','rows':48,'old_quality_rows':48,'old_nonempty_rows_preserved':12,
        'H0_exact':{str(w):str(value) for w,value in h0.items()},'complete_portfolios_checked':5489,
        'active_minimum_counts':active_counts,
        'strictly_tighter_than_information_rows':sum(F(row['tightening_exact'])>0 for row in details),
        'maximum_width_exact':str(max(F(row['width_exact']) for row in details)),
        'source':str(source),'source_results_sha256':sha(source/'results.json'),
        'old_source_hashes':{str(path.relative_to(ROOT)):sha(path) for path in (FULL/'results.json',FULL/'protocol.json',FULL/'constants.json',INFO/'point_quality.json',INFO/'quality_success_bounds.json',INFO/'protocol.json')},
        'audit_source_sha256':sha(Path(__file__)),'details':details,
        'current_source_snapshots_checked':len(current),'historical_source_snapshots_checked':len(history_expected),
        'report_rows_checked':48,'displayed_endpoints_checked':96,
        'new_CDF_calls':0,'new_integrals':0,'new_simulation_calls':0,'response_replays':0,
        'external_evaluation_calls':0,'independent_confirmation_samples':0,'production_modules_imported':False,
        'scope':'Actual success envelope for the stated fixed-look rule only; not a full output distribution or an all-algorithm upper bound.'}
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('x',encoding='utf-8') as handle:json.dump(result,handle,ensure_ascii=False,indent=2);handle.write('\n')
    print(json.dumps({key:value for key,value in result.items() if key!='details'},ensure_ascii=False,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=ROOT/'outputs/full_success_enclosure_derivation')
    parser.add_argument('--output',type=Path,default=ROOT/'reviews/full_success_enclosure_derivation_independent_audit.json')
    args=parser.parse_args()
    audit(args.source.resolve(),args.output.resolve())
