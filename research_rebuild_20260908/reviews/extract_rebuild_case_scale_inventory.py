"""Read-only scale/budget inventory of executed reconstruction mechanisms.

No model, simulator, response log or probability integrator is imported/read.
This inventory is scoped to the named development outputs, not all historical
engineering cases or every smoke run in the project.
"""
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def read(relative):
    return json.loads((ROOT/relative).read_text(encoding='utf-8'))


def digest(relative):
    return hashlib.sha256((ROOT/relative).read_bytes()).hexdigest()


def coverage(budget,size):
    ratio=F(budget,size)
    return {'budget':budget,'exact_fraction_of_design_space':str(ratio),'percentage_display':f'{100*float(ratio):.6f}'}


def main():
    records=[]
    r0=read('outputs/r0_reference_revised/summary.json')
    assert r0['designs']==16 and r0['budget']==12 and r0['total_online_calls']==4800
    source=(ROOT/'research_v3/finite_reference.py').read_text(encoding='utf-8')
    assert 'product((-1.0, 1.0), repeat=4)' in source
    records.append({'case_id':'finite_reference_r0','evidence_role':'finite-family semantic and inference development',
        'decision_dimension':4,'levels_per_coordinate':[2,2,2,2],'design_space_size':16,
        'budgets':[coverage(12,16)],'hypothesis_count':r0['hypotheses'],'raw_output_dimension':r0['joint_output_dimension'],
        'runs':r0['total_runs'],'actual_online_calls':r0['total_online_calls'],
        'separately_charged_evaluation_calls':r0['total_independent_evaluation_trajectories'],
        'within_run_repetition':'one online response per complete design; independent terminal evaluation repeats are separately charged',
        'limitation':'The 400-run historical directory lacks contemporaneous environment/source snapshots; no retrospective provenance claim is added. Twenty-four hypotheses are not design coordinates or candidate levels.',
        'sources':['research_v3/finite_reference.py','outputs/r0_reference_revised/summary.json','reviews/final_delivery_consistency_review.md']})
    p=read('outputs/continuous_location_development/protocol.json')
    s=read('outputs/continuous_location_development/summary.json')
    assert len(p['public_problem']['means'])==len(p['public_problem']['objectives'])==16
    records.append({'case_id':'continuous_location_reference','evidence_role':'one unknown common location development',
        'decision_dimension':1,'dimension_interpretation':'one ordered integer index; no multidimensional physical decision is declared',
        'levels_per_coordinate':[16],'design_space_size':16,'budgets':[coverage(p['budget'],16)],
        'unknown_common_statistical_parameter_count':1,'runs':s['total_runs'],
        'actual_online_calls':s['total_online_calls'],'separately_charged_evaluation_calls':s['total_independent_evaluation_calls'],
        'within_run_repetition':'one online response per design; 64 independent evaluation responses per recommended design',
        'limitation':'Known heteroscedastic scales and deterministic objectives; observed source cases all have the same oracle portfolio. The unknown theta is a statistical parameter, not an additional decision dimension.',
        'sources':['research_v3/run_continuous_reference.py','outputs/continuous_location_development/protocol.json','outputs/continuous_location_development/summary.json']})
    for stage in ('fixed','sequential'):
        prefix=f'outputs/{stage}_development/'
        p,dictionary,progress=read(prefix+'protocol.json'),read(prefix+'public_dictionary.json'),read(prefix+'progress.json')
        keys=dictionary['domain_keys']
        assert len(keys)==289 and all(len(k)==2 for k in keys)
        levels=[len({k[j] for k in keys}) for j in range(2)]
        assert levels==[17,17]
        row_count=len(read(prefix+'all_results.json'))
        assert row_count==progress['completed_result_rows']
        if stage=='fixed':
            datasets=p['instances']*p['seeds']*len(p['families'])
            calls=datasets*max(p['budgets'])
            assert datasets==72 and calls==8640 and row_count==576
            dependence='72 datasets, each shared by four models and two nested budget prefixes; 576 rows are not 576 independently sampled datasets'
        else:
            calls=p['instances']*p['seeds']*len(p['families'])*3*sum(p['budgets'])
            assert calls==19440 and row_count==216
            dependence='216 policy/budget jobs; source instances and design-specific randomness couple comparisons; not 216 independent problem instances'
        feature_dimension=len(dictionary['features'][0])
        assert feature_dimension==16
        records.append({'case_id':f'{stage}_sparse_mechanism_development','evidence_role':'empirical unguaranteed development',
            'decision_dimension':2,'levels_per_coordinate':levels,'design_space_size':289,
            'feature_dictionary_dimension_including_intercept':feature_dimension,'budgets':[coverage(n,289) for n in p['budgets']],
            'mechanism_families':p['families'],'instances_per_family':p['instances'],'seeds_per_instance':p['seeds'],
            'result_rows':row_count,'actual_online_calls':calls,'separately_charged_evaluation_calls':0,
            'cost_source':'Saved protocol/job count and prior independent raw-log cost audit agree.',
            'within_run_repetition':'one response per distinct complete two-integer design',
            'dependence':dependence,'limitation':'Sixteen basis columns do not constitute sixteen decision dimensions. Known deterministic objectives; no statistical_delta guarantee in this protocol.',
            'sources':['research_v3/mechanisms.py',prefix+'protocol.json',prefix+'public_dictionary.json',prefix+'all_results.json',prefix+'progress.json',prefix+'results_report.md','reviews/final_delivery_consistency_review.md']})
    p=read('outputs/location_scale_development_additional_seeds/protocol.json')
    s=read('outputs/location_scale_development_summary/summary.json')
    controls=p['public_problem']['controls']
    assert len(controls)==32 and [len({k[j] for k in controls}) for j in range(2)]==[8,4]
    assert p['nested_budgets']==[12,24] and s['runs']==32 and s['nested_terminal_rows']==64
    assert s['online_trajectory_calls']==768
    records.append({'case_id':'continuous_location_scale_reference','evidence_role':'two common unknown parameters; bounded mechanism analysis',
        'decision_dimension':2,'levels_per_coordinate':[8,4],'design_space_size':32,
        'unknown_common_statistical_parameter_count':2,'executed_online_budgets':[coverage(12,32),coverage(24,32)],
        'analytical_only_budget_extensions':[coverage(32,32)],
        'runs':32,'nested_terminal_rows':64,'actual_online_calls':768,
        'distinct_design_specific_noise_scenarios':s['unique_design_specific_noise_scenarios'],
        'separately_charged_evaluation_calls':s['independent_evaluation_calls'],
        'within_run_repetition':'one response per design; the recorded online runs stop at 24',
        'dependence':'four fixed source worlds, two paired orders and four seeds; N12 is a prefix of N24; 64 terminal rows are not 64 independent runs',
        'limitation':'N32 is an analytically evaluated full-design-once budget, not an additional observed 32-response development panel. Observing every design once does not reveal true chance probabilities. Known m/s and deterministic objectives do not establish high-dimensional sparse optimization performance.',
        'sources':['research_v3/location_scale_problem.py','outputs/location_scale_smoke/protocol.json','outputs/location_scale_development_additional_seeds/protocol.json','outputs/location_scale_development_summary/summary.json','outputs/constructive_attainment_diagnostic/protocol.json','outputs/full_success_enclosure_derivation/protocol.json']})
    all_sources=sorted({p for row in records for p in row['sources']})
    return {'status':'passed','date':'2026-09-09','scope':'Named actually executed reconstruction mechanisms and their analytical budget extensions; legacy engineering inventory is separate.',
        'cases':records,'source_hashes':{p:digest(p) for p in all_sources},
        'new_simulation_calls':0,'observed_response_reads':0,'new_event_integrals':0,
        'interpretation':['Decision dimension, levels per coordinate, number of candidate designs, feature count, unknown statistical parameter count and output dimension are distinct.',
                          'N/|X| describes space coverage only; finite-sample risk identification also depends on noise, boundary margins and model assumptions.',
                          'These reconstructed mechanisms do not establish high-dimensional effectiveness or computational scalability.',
                          'No global project call total is formed; original R0, smoke, verification and reused datasets require separate accounting.']}


if __name__=='__main__':
    out=ROOT/'reviews/rebuild_case_scale_inventory.json'
    if out.exists():
        raise FileExistsError(out)
    result=main()
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':result['status'],'case_records':len(result['cases']),'output':str(out)},ensure_ascii=False))
