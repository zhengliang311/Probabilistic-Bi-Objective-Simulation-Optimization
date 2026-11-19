"""Read saved completed outputs; independently recount and derive exact ratios.

No producer math, CDF, raw-response reader, sampler, or optimizer is imported.
"""
from fractions import Fraction as F
from pathlib import Path
import hashlib
import json


def main():
    root = Path(__file__).resolve().parents[1]
    source = root/'outputs/medium_budget_development'
    output = root/'reviews/medium_budget_interpretation_numeric_check.json'
    if output.exists():
        raise FileExistsError('Preserve earlier interpretation evidence')
    files = ('summary.json', 'results.json', 'geometry.json', 'information.json')
    contents = {name: json.loads((source/name).read_text(encoding='utf-8')) for name in files}
    summary, rows, geometry = contents['summary.json'], contents['results.json'], contents['geometry.json']
    assert len(rows) == 1152
    assert len({(r['world_index'],r['seed'],r['budget'],r['method']) for r in rows}) == 1152
    methods = ('student_chi_square_rectangle', 'endpoint_noncentral_t_band')
    rhos = ('1/2', '4/5', '9/10', '1')
    checked = []
    for cell in summary['cells']:
        group = [r for r in rows if all(r[k] == cell[k] for k in ('world_index','budget','method'))]
        assert len(group) == 64 and {r['seed'] for r in group} == set(range(64))
        for metric in ('unsafe', 'empty'):
            assert sum(r[metric] for r in group) == cell[metric]['count']
        h0 = F(geometry['worlds'][cell['world_index']]['optimum_lower_exact'])
        for rho in rhos:
            success = [(not r['unsafe']) and (not r['empty']) and F(r['feasible_hypervolume_exact']) >= F(rho)*h0 for r in group]
            assert all(s == r['safe_quality_success'][rho] for s,r in zip(success,group))
            assert sum(success) == cell['success'][rho]['count']
        checked.append({'world':cell['world_index'], 'budget':cell['budget'], 'method':cell['method'],
                        'success_counts_in_rho_order':[cell['success'][r]['count'] for r in rhos],
                        'unsafe':cell['unsafe']['count'], 'empty':cell['empty']['count']})
    for record in summary['paired_method_success']:
        group = {(r['method'],r['seed']):r for r in rows if r['world_index']==record['world_index'] and r['budget']==record['budget']}
        differences = [int(group[methods[1],s]['safe_quality_success'][record['rho']])-int(group[methods[0],s]['safe_quality_success'][record['rho']]) for s in range(64)]
        assert differences.count(1)==record['band_only_success']
        assert differences.count(-1)==record['rectangle_only_success']
        assert sum(differences)/64==record['paired_mean_difference']
    for record in summary['paired_budget_success']:
        group = {(r['budget'],r['seed']):r for r in rows if r['world_index']==record['world_index'] and r['method']==record['method']}
        differences = [int(group[record['high_budget'],s]['safe_quality_success'][record['rho']])-int(group[record['low_budget'],s]['safe_quality_success'][record['rho']]) for s in range(64)]
        assert differences.count(1)==record['improved_count']
        assert differences.count(-1)==record['worsened_count']
        assert sum(differences)/64==record['paired_mean_difference']
    geometry_ratios = []
    prior = F(geometry['prior']['optimum_lower_exact'])
    for world in geometry['worlds']:
        h0 = F(world['optimum_lower_exact'])
        margins = []
        for row in world['margin_restricted_optima']:
            assert row['optimum_lower_exact']==row['optimum_upper_exact'] and row['uncertain_count']==0
            ratio = F(row['optimum_lower_exact'])/h0
            margins.append({'quantile_margin_exact':row['additional_quantile_margin'],
                            'quality_ratio_exact':str(ratio), 'quality_ratio_approx':float(ratio)})
        assert prior/h0 == F(world['prior_relative_hypervolume_exact'])
        geometry_ratios.append({'world':world['world_index'], 'prior_quality_exact':str(prior/h0),
                                'prior_quality_approx':float(prior/h0), 'margin_quality':margins})
    record = {'status':'passed', 'source_hashes':{name:hashlib.sha256((source/name).read_bytes()).hexdigest() for name in files},
              'cells_independently_recounted':18, 'safe_quality_cells':72,
              'paired_method_records_checked':len(summary['paired_method_success']),
              'paired_budget_records_checked':len(summary['paired_budget_success']),
              'rho_order':list(rhos), 'counts':checked, 'public_geometry_ratios':geometry_ratios,
              'raw_responses_read':False, 'new_simulation_calls':0, 'new_probability_integrals':0,
              'new_cdf_evaluations':0, 'producer_modules_imported':False,
              'audit_source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    output.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':'passed','geometry_ratios':geometry_ratios},indent=2))


if __name__=='__main__':
    main()
